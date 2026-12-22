"""Staleness detection and refresh for ExileMentor's knowledge/data layers.

Path of Exile 2 changes every league (~3 months). Static snapshots are fine as an
offline/bootstrap cache only if we can tell when they drifted and rebuild them
from the upstream sources. This module checks every layer against its upstream
(RePoE export, poe2db TR pages, GitHub TR glossary, PoE2 Wiki revisions/catalog)
and can refresh the bundled files plus derived SQLite databases.

Layers:
    repoe_kernel      RePoE export version + local manifest/database consistency
    tr_entity_names   bundled poe2db TR names vs RePoE release/mod ids
    tr_mod_templates  bundled poe2db TR mod templates vs RePoE release/mod ids
    glossary          bundled EN<->TR glossary vs upstream sozluk.tsv hash
    concept_cards     curated concepts vs keyword ids in the current data kernel
    wiki_catalog      tracked wiki page list vs live wiki + boss/encounter discovery
    wiki_snapshot     bundled raw wikitext snapshot vs live wiki revisions
    knowledge_corpus  knowledge.sqlite vs bundled snapshot/glossary
    boss_data         structured boss/encounter records vs snapshot revisions

Statuses: ``fresh``, ``stale``, ``missing``, ``needs_review``, ``unknown``.
``get_data_status`` runs the local-only check (no network) and merges the last
saved online check; the CLI runs the online check and refresh.
"""

from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

import httpx

from exile_mentor import __version__
from exile_mentor.config import Paths
from exile_mentor.data.fetch import (
    REPOE_VERSION_URL,
    FetchResult,
    Manifest,
    fetch_repoe,
    load_manifest,
)
from exile_mentor.knowledge.provenance import (
    BUNDLED_DATA_DIR,
    CONCEPTS_FILE,
    GLOSSARY_ADDITIONS_MARKER,
    GLOSSARY_FILE,
    GLOSSARY_UPSTREAM_URL,
    MANIFEST_FILE,
    POEDB_TR_HOME_URL,
    TR_MODS_FILE,
    TR_NAMES_FILE,
    WIKI_SNAPSHOT_FILE,
    build_sources_manifest,
    glossary_sections,
    load_sources_manifest,
    sha256_file,
    sha256_text,
    utc_now,
    write_sources_manifest,
)

USER_AGENT = f"exile-mentor-mcp/{__version__} (+https://github.com/alikula37/exile-mentor-mcp)"
WIKI_API_URL = "https://www.poe2wiki.net/api.php"

STALE_STATUSES = ("stale", "missing", "needs_review")


# --------------------------------------------------------------------------- HTTP probes


def _client(client: httpx.Client | None) -> tuple[httpx.Client, bool]:
    if client is not None:
        return client, False
    return (
        httpx.Client(
            timeout=httpx.Timeout(60.0, connect=30.0),
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        ),
        True,
    )


def probe_repoe_version(client: httpx.Client | None = None) -> dict[str, Any]:
    http, own = _client(client)
    try:
        response = http.get(REPOE_VERSION_URL)
        response.raise_for_status()
        version = response.text.strip()
        if not version or len(version) > 40 or "\n" in version:
            raise ValueError(f"Unexpected RePoE version payload: {version!r}")
        return {"version": version, "url": REPOE_VERSION_URL}
    finally:
        if own:
            http.close()


_POEDB_VERSION_RE = re.compile(r'href="/tr/Version_([0-9][^"]*)"[^>]*>\s*Version\s+([^<]+?)\s*</a>')
_POEDB_LEAGUE_RE = re.compile(r'href="([A-Za-z0-9_\-]+)_league"[^>]*>([^<]+)</a>')


def parse_poedb_home(html: str) -> dict[str, Any]:
    """Extract the current version/league shown on poe2db's Turkish home page."""
    version_match = _POEDB_VERSION_RE.search(html or "")
    league_match = _POEDB_LEAGUE_RE.search(html or "")
    version = version_match.group(2).strip() if version_match else None
    league_raw = league_match.group(2).strip() if league_match else None
    league = re.sub(r"\s+(Lig|League)$", "", league_raw) if league_raw else None
    league_slug = league_match.group(1) if league_match else None
    return {
        "version": version,
        "league": league,
        "league_slug": league_slug,
        "homepage_url": POEDB_TR_HOME_URL,
    }


def probe_poedb_release(client: httpx.Client | None = None) -> dict[str, Any]:
    http, own = _client(client)
    try:
        response = http.get(POEDB_TR_HOME_URL)
        response.raise_for_status()
        release = parse_poedb_home(response.text)
        if not release.get("version") and not release.get("league"):
            raise ValueError("Could not parse poe2db release markers from the /tr/ home page")
        release["checked_at"] = utc_now()
        return release
    finally:
        if own:
            http.close()


def fetch_glossary_upstream(client: httpx.Client | None = None) -> tuple[str, dict[str, Any]]:
    http, own = _client(client)
    try:
        response = http.get(GLOSSARY_UPSTREAM_URL)
        response.raise_for_status()
        body = response.text
        base, _ = glossary_sections(body)
        return body, {
            "url": GLOSSARY_UPSTREAM_URL,
            "sha256": sha256_text(body),
            "bytes": len(response.content),
            "rows": len(base),
        }
    finally:
        if own:
            http.close()


def probe_glossary_upstream(client: httpx.Client | None = None) -> dict[str, Any]:
    _body, info = fetch_glossary_upstream(client)
    return info


def probe_wiki_revisions(
    titles: list[str] | tuple[str, ...],
    client: httpx.Client | None = None,
    *,
    batch_size: int = 20,
    request_delay: float = 0.0,
) -> dict[str, Any]:
    """Latest revision ids/timestamps for ``titles`` via the MediaWiki API."""
    from exile_mentor.knowledge.wiki_catalog import wiki_api_get

    http, own = _client(client)
    unique_titles = list(dict.fromkeys(t for t in titles if t))
    pages: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    normalized: dict[str, str] = {}
    redirects: dict[str, str] = {}
    try:
        for start in range(0, len(unique_titles), batch_size):
            if request_delay > 0 and start > 0:
                time.sleep(request_delay)
            batch = unique_titles[start : start + batch_size]
            response = wiki_api_get(
                http,
                WIKI_API_URL,
                params={
                    "action": "query",
                    "prop": "revisions",
                    "rvprop": "ids|timestamp",
                    "titles": "|".join(batch),
                    "redirects": "1",
                    "format": "json",
                    "formatversion": "2",
                },
            )
            payload = response.json()
            query = payload.get("query") or {}
            for item in query.get("normalized") or []:
                normalized[str(item.get("from"))] = str(item.get("to"))
            for item in query.get("redirects") or []:
                redirects[str(item.get("from"))] = str(item.get("to"))
            for page in query.get("pages") or []:
                title = str(page.get("title") or "")
                if page.get("missing") or not page.get("revisions"):
                    if title:
                        missing.append(title)
                    continue
                revision = page["revisions"][0]
                pages[title] = {
                    "pageid": page.get("pageid"),
                    "revid": revision.get("revid"),
                    "timestamp": revision.get("timestamp"),
                }
            # Map each requested title to its resolved title for easy comparison.
            for page in query.get("pages") or []:
                title = str(page.get("title") or "")
                for original in batch:
                    resolved = normalized.get(original, original)
                    seen = set()
                    while resolved in redirects and resolved not in seen:
                        seen.add(resolved)
                        resolved = redirects[resolved]
                    if resolved == title and title not in pages and title not in missing:
                        missing.append(title)
        return {
            "pages": pages,
            "missing": sorted(set(missing)),
            "normalized": normalized,
            "redirects": redirects,
        }
    finally:
        if own:
            http.close()


# --------------------------------------------------------------------------- local state


def _read_sqlite_meta(path: Path) -> dict[str, str] | None:
    if not path.exists():
        return None
    try:
        conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    except sqlite3.Error:
        return None
    try:
        return {str(k): str(v) for k, v in conn.execute("SELECT key, value FROM meta").fetchall()}
    except sqlite3.Error:
        return None
    finally:
        conn.close()


def _read_kb_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    try:
        conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
    except sqlite3.Error:
        return {"exists": False}
    try:
        meta = {str(row["key"]): str(row["value"]) for row in conn.execute("SELECT key, value FROM meta")}
        wiki_docs: dict[str, dict[str, Any]] = {}
        try:
            for row in conn.execute(
                "SELECT title, revision_id, revision_timestamp, content_sha256, doc_id FROM documents "
                "WHERE source = 'poe2wiki'"
            ):
                wiki_docs[str(row["title"])] = {
                    "revision_id": row["revision_id"],
                    "revision_timestamp": row["revision_timestamp"],
                    "content_sha256": row["content_sha256"],
                    "doc_id": row["doc_id"],
                }
        except sqlite3.Error:
            pass
        tables = {
            str(row[0])
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")
        }
        glossary_docs = 0
        try:
            glossary_docs = int(
                conn.execute("SELECT COUNT(*) FROM documents WHERE source = 'glossary'").fetchone()[0]
            )
        except sqlite3.Error:
            pass
        boss_count = 0
        if "bosses" in tables:
            try:
                boss_count = int(conn.execute("SELECT COUNT(*) FROM bosses").fetchone()[0])
            except sqlite3.Error:
                boss_count = 0
        return {
            "exists": True,
            "meta": meta,
            "wiki_docs": wiki_docs,
            "glossary_docs": glossary_docs,
            "boss_count": boss_count,
            "tables": tables,
        }
    finally:
        conn.close()


def _read_snapshot(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _snapshot_revisions(snapshot: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    revisions: dict[str, dict[str, Any]] = {}
    for page in (snapshot or {}).get("pages") or []:
        title = str(page.get("title") or "")
        if title:
            revisions[title] = {
                "pageid": page.get("pageid"),
                "revid": page.get("revid"),
                "timestamp": page.get("timestamp"),
            }
    return revisions


def _db_release_state(paths: Paths) -> dict[str, Any]:
    manifest = load_manifest(paths)
    db_meta = _read_sqlite_meta(paths.db)
    db_keywords: set[str] = set()
    db_keyword_terms: set[str] = set()
    db_mods: set[str] = set()
    if paths.db.exists():
        try:
            conn = sqlite3.connect(f"{paths.db.as_uri()}?mode=ro", uri=True)
            try:
                db_keywords = {str(row[0]) for row in conn.execute("SELECT id FROM keywords")}
                db_keyword_terms = {
                    str(row[0])
                    for row in conn.execute("SELECT term FROM keywords WHERE term <> ''")
                }
                db_mods = {str(row[0]) for row in conn.execute("SELECT id FROM mods")}
            finally:
                conn.close()
        except sqlite3.Error:
            pass
    return {
        "manifest": manifest,
        "manifest_version": manifest.version if manifest else None,
        "manifest_fetched_at": manifest.fetched_at if manifest else None,
        "db_meta": db_meta,
        "db_version": (db_meta or {}).get("data_version"),
        "db_built_at": (db_meta or {}).get("built_at"),
        "db_keywords": db_keywords,
        "db_keyword_terms": db_keyword_terms,
        "db_mods": db_mods,
    }


def _tr_mod_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    mod_ids: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if parts and parts[0].strip():
            mod_ids.add(parts[0].strip())
    return mod_ids


def _concept_keyword_ids(path: Path) -> tuple[list[str], dict[str, list[str]]]:
    if not path.exists():
        return [], {}
    import yaml

    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:  # noqa: BLE001 - corrupted yaml is reported as staleness
        return [], {}
    by_concept: dict[str, list[str]] = {}
    all_ids: list[str] = []
    for item in payload.get("concepts") or []:
        cid = str(item.get("id") or "?")
        ids = [str(k) for k in (item.get("keyword_ids") or [])]
        by_concept[cid] = ids
        all_ids.extend(ids)
    return all_ids, by_concept


def _packaged_file_state(manifest: dict[str, Any] | None, bundle_dir: Path) -> dict[str, Any]:
    manifest_files = (manifest or {}).get("files") or {}
    current_hashes: dict[str, str | None] = {}
    mismatches: list[str] = []
    for name in (TR_NAMES_FILE, TR_MODS_FILE, GLOSSARY_FILE, CONCEPTS_FILE, WIKI_SNAPSHOT_FILE):
        path = bundle_dir / name
        actual = sha256_file(path) if path.exists() else None
        current_hashes[name] = actual
        expected = (manifest_files.get(name) or {}).get("sha256")
        if expected is not None and actual != expected:
            mismatches.append(name)
    return {"hashes": current_hashes, "mismatches": mismatches, "manifest_present": manifest is not None}


def _layer(
    label: str,
    status: str,
    reasons: list[str],
    details: dict[str, Any],
    *,
    upstream_checked: bool = False,
    action: str | None = None,
) -> dict[str, Any]:
    return {
        "label": label,
        "status": status,
        "upstream_checked": upstream_checked,
        "reasons": reasons,
        "details": details,
        "action": action,
    }


def _merge_status(base: str, extra: str) -> str:
    order = {"missing": 4, "stale": 3, "needs_review": 2, "unknown": 1, "fresh": 0}
    return base if order.get(base, 0) >= order.get(extra, 0) else extra


def _check_repoe_layer(
    paths: Paths,
    state: dict[str, Any],
    *,
    online: bool,
    upstream: dict[str, Any] | None,
    probe_error: str | None,
) -> dict[str, Any]:
    manifest: Manifest | None = state["manifest"]
    reasons: list[str] = []
    status = "fresh"
    local: dict[str, Any] = {
        "manifest_version": state["manifest_version"],
        "manifest_fetched_at": state["manifest_fetched_at"],
        "db_version": state["db_version"],
        "db_built_at": state["db_built_at"],
        "db_present": paths.db.exists(),
    }
    if manifest is None or not paths.db.exists():
        status = "missing"
        reasons.append("repoe_manifest_missing" if manifest is None else "game_db_missing")
    else:
        if state["db_version"] != manifest.version:
            status = _merge_status(status, "stale")
            reasons.append("db_data_version_differs_from_manifest")
        if state["db_built_at"] and manifest.fetched_at and state["db_built_at"] < manifest.fetched_at:
            status = _merge_status(status, "stale")
            reasons.append("db_built_before_latest_manifest_fetch")
    upstream_info: dict[str, Any] | None = None
    if online:
        if upstream is not None:
            upstream_info = upstream
            local["upstream_version"] = upstream.get("version")
            if manifest is not None and upstream.get("version") != manifest.version:
                status = _merge_status(status, "stale")
                reasons.append(
                    f"upstream_repoe_version_changed:{manifest.version}->{upstream.get('version')}"
                )
        elif probe_error:
            status = _merge_status(status, "unknown")
            reasons.append(f"repoe_probe_failed:{probe_error}")
    return _layer(
        "RePoE game-data kernel",
        status,
        reasons,
        {"local": local, "upstream": upstream_info},
        upstream_checked=online and upstream is not None,
        action="exile-mentor refresh" if status in STALE_STATUSES else None,
    )


def _check_tr_layer(
    *,
    layer_name: str,
    label: str,
    file_name: str,
    paths: Paths,
    bundle_dir: Path,
    state: dict[str, Any],
    sources_manifest: dict[str, Any] | None,
    packaged: dict[str, Any],
    online: bool,
    poedb_upstream: dict[str, Any] | None,
    probe_error: str | None,
    missing_mod_ids: list[str] | None = None,
    extra_details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    reasons: list[str] = []
    status = "fresh"
    path = bundle_dir / file_name
    if not path.exists():
        status = "missing"
        reasons.append("bundled_file_missing")
    if sources_manifest is None:
        status = _merge_status(status, "stale")
        reasons.append("sources_manifest_missing")
    elif file_name in packaged["mismatches"]:
        status = _merge_status(status, "stale")
        reasons.append("bundled_file_hash_differs_from_manifest")
    files = (sources_manifest or {}).get("files") or {}
    entry = files.get(file_name) or {}
    aligned = entry.get("repoe_data_version_alignment") or (sources_manifest or {}).get(
        "repoe_data_version_alignment"
    )
    local: dict[str, Any] = {
        "file": file_name,
        "sha256": packaged["hashes"].get(file_name),
        "repoe_data_version_alignment": aligned,
        "db_version": state["db_version"],
    }
    if extra_details:
        local.update(extra_details)
    if missing_mod_ids is not None:
        local["missing_mod_ids"] = len(missing_mod_ids)
        local["missing_mod_ids_sample"] = missing_mod_ids[:10]
    if aligned and state["db_version"] and aligned != state["db_version"]:
        status = _merge_status(status, "stale")
        reasons.append(f"aligned_to_older_repoe:{aligned}!={state['db_version']}")
    if missing_mod_ids:
        status = _merge_status(status, "stale")
        reasons.append("aligned_mod_ids_missing_from_db")

    upstream_info: dict[str, Any] | None = None
    if online:
        if poedb_upstream is not None:
            upstream_info = poedb_upstream
            baseline = (sources_manifest or {}).get("poedb") or {}
            local["baseline_poedb"] = baseline
            if baseline.get("version") and poedb_upstream.get("version") != baseline.get("version"):
                status = _merge_status(status, "stale")
                reasons.append(
                    f"poedb_version_changed:{baseline.get('version')}->{poedb_upstream.get('version')}"
                )
            elif baseline.get("league") and poedb_upstream.get("league") != baseline.get("league"):
                status = _merge_status(status, "stale")
                reasons.append(
                    f"poedb_league_changed:{baseline.get('league')}->{poedb_upstream.get('league')}"
                )
            if not baseline:
                status = _merge_status(status, "unknown")
                reasons.append("no_poedb_baseline_in_manifest")
        elif probe_error:
            status = _merge_status(status, "unknown")
            reasons.append(f"poedb_probe_failed:{probe_error}")
    return _layer(
        label,
        status,
        reasons,
        {"local": local, "upstream": upstream_info},
        upstream_checked=online and poedb_upstream is not None,
        action="exile-mentor refresh" if status in STALE_STATUSES else None,
    )


def _check_glossary_layer(
    bundle_dir: Path,
    state: dict[str, Any],
    sources_manifest: dict[str, Any] | None,
    packaged: dict[str, Any],
    *,
    online: bool,
    upstream: dict[str, Any] | None,
    probe_error: str | None,
) -> dict[str, Any]:
    reasons: list[str] = []
    status = "fresh"
    path = bundle_dir / GLOSSARY_FILE
    if not path.exists():
        status = "missing"
        reasons.append("bundled_file_missing")
    if sources_manifest is None:
        status = _merge_status(status, "stale")
        reasons.append("sources_manifest_missing")
    elif GLOSSARY_FILE in packaged["mismatches"]:
        status = _merge_status(status, "stale")
        reasons.append("bundled_file_hash_differs_from_manifest")
    entry = ((sources_manifest or {}).get("files") or {}).get(GLOSSARY_FILE) or {}
    local = {
        "file": GLOSSARY_FILE,
        "sha256": packaged["hashes"].get(GLOSSARY_FILE),
        "upstream_sha256": entry.get("upstream_sha256"),
        "upstream_url": entry.get("upstream_url"),
    }
    upstream_info: dict[str, Any] | None = None
    if online:
        if upstream is not None:
            upstream_info = upstream
            baseline = entry.get("upstream_sha256")
            local["upstream_latest_sha256"] = upstream.get("sha256")
            if not baseline:
                status = _merge_status(status, "unknown")
                reasons.append("no_upstream_glossary_baseline_in_manifest")
            elif upstream.get("sha256") != baseline:
                status = _merge_status(status, "stale")
                reasons.append("upstream_glossary_changed")
        elif probe_error:
            status = _merge_status(status, "unknown")
            reasons.append(f"glossary_probe_failed:{probe_error}")
    return _layer(
        "EN<->TR glossary (upstream MIT + additions)",
        status,
        reasons,
        {"local": local, "upstream": upstream_info},
        upstream_checked=online and upstream is not None,
        action="exile-mentor refresh" if status in STALE_STATUSES else None,
    )


def _check_concepts_layer(
    paths: Paths,
    bundle_dir: Path,
    state: dict[str, Any],
    sources_manifest: dict[str, Any] | None,
    packaged: dict[str, Any],
    *,
    online: bool,
    upstream_repoe: dict[str, Any] | None,
) -> dict[str, Any]:
    reasons: list[str] = []
    status = "fresh"
    path = bundle_dir / CONCEPTS_FILE
    if not path.exists():
        status = "missing"
        reasons.append("bundled_file_missing")
    if sources_manifest is None:
        status = _merge_status(status, "stale")
        reasons.append("sources_manifest_missing")
    elif CONCEPTS_FILE in packaged["mismatches"]:
        status = _merge_status(status, "stale")
        reasons.append("bundled_file_hash_differs_from_manifest")
    keyword_ids, by_concept = _concept_keyword_ids(path)
    db_keywords: set[str] = state.get("db_keywords") or set()
    db_keyword_terms: set[str] = state.get("db_keyword_terms") or set()
    missing_refs: dict[str, list[str]] = {}
    if db_keywords:
        for cid, ids in by_concept.items():
            missing = [
                kid
                for kid in ids
                if kid not in db_keywords and kid.casefold() not in {
                    term.casefold() for term in db_keyword_terms
                }
            ]
            if missing:
                missing_refs[cid] = missing
        # Unresolved refs are reported for transparency, but only a RePoE release change
        # marks the curated cards as needing review (they are deliberately patch-agnostic).
    aligned = (sources_manifest or {}).get("repoe_data_version_alignment")
    if aligned and state["db_version"] and aligned != state["db_version"]:
        status = _merge_status(status, "needs_review")
        reasons.append(f"curated_cards_need_review_after_repoe_change:{aligned}!={state['db_version']}")
    if online and upstream_repoe and state["manifest_version"]:
        if upstream_repoe.get("version") != state["manifest_version"]:
            status = _merge_status(status, "needs_review")
            reasons.append("curated_cards_need_review_for_new_repoe_release")
    details = {
        "local": {
            "file": CONCEPTS_FILE,
            "sha256": packaged["hashes"].get(CONCEPTS_FILE),
            "concepts": len(by_concept),
            "keyword_refs": len(keyword_ids),
            "missing_keyword_ids": missing_refs,
            "repoe_data_version_alignment": aligned,
        }
    }
    return _layer(
        "Curated concept cards",
        status,
        reasons,
        details,
        upstream_checked=online and upstream_repoe is not None,
        action="Review concepts.yaml and re-run exile-mentor refresh" if status in STALE_STATUSES else None,
    )


def _run_wiki_catalog_probe(client: httpx.Client) -> dict[str, Any]:
    from exile_mentor.knowledge.wiki_catalog import probe_wiki_catalog

    return probe_wiki_catalog(client=client, request_delay=0.5)


# --------------------------------------------------------------------------- staleness report


def local_staleness(paths: Paths, *, bundled_dir: Path | None = None) -> dict[str, Any]:
    """Local-only consistency check (no network); suitable for MCP tools."""
    return check_staleness(paths, online=False, bundled_dir=bundled_dir)


def check_staleness(
    paths: Paths,
    *,
    online: bool = True,
    client: httpx.Client | None = None,
    bundled_dir: Path | None = None,
) -> dict[str, Any]:
    """Check every bundled/derived layer against local state and (optionally) upstream."""
    http, own = _client(client)
    try:
        return _check_staleness_with_client(
            paths, online=online, http=http, bundle_dir=bundled_dir or BUNDLED_DATA_DIR
        )
    finally:
        if own:
            http.close()


def _check_staleness_with_client(
    paths: Paths, *, online: bool, http: httpx.Client, bundle_dir: Path
) -> dict[str, Any]:
    checked_at = utc_now()
    state = _db_release_state(paths)
    kb_state = _read_kb_state(paths.kb_db)
    sources_manifest = load_sources_manifest(bundle_dir / MANIFEST_FILE)
    packaged = _packaged_file_state(sources_manifest, bundle_dir)
    snapshot_path = bundle_dir / WIKI_SNAPSHOT_FILE
    snapshot = _read_snapshot(snapshot_path)
    snapshot_revisions = _snapshot_revisions(snapshot)

    probe_errors: dict[str, str] = {}
    repo_upstream: dict[str, Any] | None = None
    poedb_upstream: dict[str, Any] | None = None
    glossary_upstream: dict[str, Any] | None = None
    wiki_revisions: dict[str, Any] | None = None
    catalog_probe: dict[str, Any] | None = None
    wiki_latest_version: dict[str, Any] | None = None

    if online:
        try:
            repo_upstream = probe_repoe_version(http)
        except Exception as exc:  # noqa: BLE001
            probe_errors["repoe"] = f"{type(exc).__name__}: {exc}"
        try:
            poedb_upstream = probe_poedb_release(http)
        except Exception as exc:  # noqa: BLE001
            probe_errors["poedb"] = f"{type(exc).__name__}: {exc}"
        try:
            glossary_upstream = probe_glossary_upstream(http)
        except Exception as exc:  # noqa: BLE001
            probe_errors["glossary"] = f"{type(exc).__name__}: {exc}"
        try:
            from exile_mentor.knowledge.wiki_catalog import catalog_titles

            titles = list(dict.fromkeys([*snapshot_revisions.keys(), *catalog_titles()]))
            wiki_revisions = probe_wiki_revisions(titles, client=http, request_delay=0.5)
        except Exception as exc:  # noqa: BLE001
            probe_errors["wiki"] = f"{type(exc).__name__}: {exc}"
        try:
            catalog_probe = _run_wiki_catalog_probe(http)
        except Exception as exc:  # noqa: BLE001
            probe_errors["wiki_catalog"] = f"{type(exc).__name__}: {exc}"
        try:
            from exile_mentor.knowledge.wiki_catalog import probe_wiki_latest_version

            wiki_latest_version = probe_wiki_latest_version(http)
        except Exception as exc:  # noqa: BLE001
            probe_errors["wiki_version"] = f"{type(exc).__name__}: {exc}"

    layers: dict[str, dict[str, Any]] = {}
    layers["repoe_kernel"] = _check_repoe_layer(
        paths,
        state,
        online=online,
        upstream=repo_upstream,
        probe_error=probe_errors.get("repoe"),
    )

    bundled_mod_ids = _tr_mod_ids(bundle_dir / TR_MODS_FILE)
    missing_mod_ids = sorted(bundled_mod_ids - (state["db_mods"] or set())) if state["db_mods"] else []
    layers["tr_entity_names"] = _check_tr_layer(
        layer_name="tr_entity_names",
        label="Turkish entity names (poe2db /tr/)",
        file_name=TR_NAMES_FILE,
        paths=paths,
        bundle_dir=bundle_dir,
        state=state,
        sources_manifest=sources_manifest,
        packaged=packaged,
        online=online,
        poedb_upstream=poedb_upstream,
        probe_error=probe_errors.get("poedb"),
    )
    layers["tr_mod_templates"] = _check_tr_layer(
        layer_name="tr_mod_templates",
        label="Turkish mod/stat templates (poe2db ModsView)",
        file_name=TR_MODS_FILE,
        paths=paths,
        bundle_dir=bundle_dir,
        state=state,
        sources_manifest=sources_manifest,
        packaged=packaged,
        online=online,
        poedb_upstream=poedb_upstream,
        probe_error=probe_errors.get("poedb"),
        missing_mod_ids=missing_mod_ids,
    )
    layers["glossary"] = _check_glossary_layer(
        bundle_dir,
        state,
        sources_manifest,
        packaged,
        online=online,
        upstream=glossary_upstream,
        probe_error=probe_errors.get("glossary"),
    )
    layers["concept_cards"] = _check_concepts_layer(
        paths,
        bundle_dir,
        state,
        sources_manifest,
        packaged,
        online=online,
        upstream_repoe=repo_upstream,
    )

    from exile_mentor.knowledge.wiki_catalog import catalog_titles

    known_missing = set((snapshot or {}).get("missing_pages") or [])
    expected_titles = set(catalog_titles()) - known_missing
    snapshot_titles = set(snapshot_revisions.keys())
    catalog_details: dict[str, Any] = {
        "snapshot_pages": len(snapshot_titles),
        "expected_pages": len(expected_titles),
        "missing_from_snapshot": sorted(expected_titles - snapshot_titles),
        "known_missing_when_snapshotted": sorted(known_missing),
        "new_catalog_pages": [],
        "by_category": {},
    }
    catalog_reasons: list[str] = []
    catalog_status = "fresh"
    if snapshot is None:
        catalog_status = "missing"
        catalog_reasons.append("wiki_snapshot_missing")
    if expected_titles - snapshot_titles:
        catalog_status = _merge_status(catalog_status, "stale")
        catalog_reasons.append("tracked_pages_missing_from_snapshot")
    snapshot_game_version = ((snapshot or {}).get("catalog") or {}).get("game_version")
    catalog_details["snapshot_game_version"] = snapshot_game_version
    if online:
        if catalog_probe is not None:
            catalog_details["by_category"] = catalog_probe.get("by_category") or {}
            discovered_pages = set(catalog_probe.get("boss_pages") or [])
            if wiki_latest_version and wiki_latest_version.get("page_title"):
                discovered_pages.add(str(wiki_latest_version["page_title"]))
            new_pages = sorted(discovered_pages - snapshot_titles)
            catalog_details["new_catalog_pages"] = new_pages
            catalog_details["boss_pages_live"] = len(catalog_probe.get("boss_pages") or [])
            if new_pages:
                catalog_status = _merge_status(catalog_status, "stale")
                catalog_reasons.append("new_boss_encounter_pages_available")
            if wiki_latest_version:
                catalog_details["latest_game_version"] = wiki_latest_version
                latest = wiki_latest_version.get("version")
                if snapshot_game_version and latest != snapshot_game_version:
                    catalog_status = _merge_status(catalog_status, "stale")
                    catalog_reasons.append(
                        f"wiki_game_version_changed:{snapshot_game_version}->{latest}"
                    )
                elif not snapshot_game_version and latest:
                    catalog_details.setdefault("notes", []).append(
                        "snapshot has no recorded game_version baseline"
                    )
        elif probe_errors.get("wiki_catalog"):
            catalog_status = _merge_status(catalog_status, "unknown")
            catalog_reasons.append(f"wiki_catalog_probe_failed:{probe_errors['wiki_catalog']}")
        if probe_errors.get("wiki_version") and wiki_latest_version is None:
            catalog_details["wiki_version_probe_error"] = probe_errors["wiki_version"]
    layers["wiki_catalog"] = _layer(
        "Wiki page catalog (mechanics + bosses/encounters)",
        catalog_status,
        catalog_reasons,
        catalog_details,
        upstream_checked=online and catalog_probe is not None,
        action="exile-mentor refresh" if catalog_status in STALE_STATUSES else None,
    )

    # --- snapshot vs live revisions
    changed_pages: list[dict[str, Any]] = []
    missing_live_pages: list[str] = []
    snapshot_details: dict[str, Any] = {
        "file": WIKI_SNAPSHOT_FILE,
        "pages": len(snapshot_revisions),
        "captured_at": (snapshot or {}).get("captured_at"),
        "sha256": packaged["hashes"].get(WIKI_SNAPSHOT_FILE),
        "manifest_sha256": ((sources_manifest or {}).get("files") or {}).get(WIKI_SNAPSHOT_FILE, {}).get("sha256"),
    }
    snapshot_reasons: list[str] = []
    snapshot_status = "fresh"
    if snapshot is None:
        snapshot_status = "missing"
        snapshot_reasons.append("wiki_snapshot_missing")
    elif sources_manifest is None:
        snapshot_status = _merge_status(snapshot_status, "stale")
        snapshot_reasons.append("sources_manifest_missing")
    elif WIKI_SNAPSHOT_FILE in packaged["mismatches"]:
        snapshot_status = _merge_status(snapshot_status, "stale")
        snapshot_reasons.append("bundled_file_hash_differs_from_manifest")

    if online:
        if wiki_revisions is not None:
            live_pages = wiki_revisions.get("pages") or {}
            api_missing = set(wiki_revisions.get("missing") or [])
            missing_live_pages = sorted(set(snapshot_revisions) & api_missing)
            for title, local_rev in snapshot_revisions.items():
                live = live_pages.get(title)
                if live is None:
                    continue
                if str(local_rev.get("revid")) != str(live.get("revid")):
                    changed_pages.append(
                        {
                            "title": title,
                            "snapshot_revid": local_rev.get("revid"),
                            "live_revid": live.get("revid"),
                            "live_timestamp": live.get("timestamp"),
                        }
                    )
            snapshot_details["changed_pages"] = changed_pages[:50]
            snapshot_details["changed_count"] = len(changed_pages)
            snapshot_details["live_missing_pages"] = missing_live_pages
            if changed_pages:
                snapshot_status = _merge_status(snapshot_status, "stale")
                snapshot_reasons.append(f"{len(changed_pages)}_wiki_pages_changed_online")
            if missing_live_pages:
                snapshot_status = _merge_status(snapshot_status, "stale")
                snapshot_reasons.append("snapshot_pages_missing_from_live_wiki")
        elif probe_errors.get("wiki"):
            snapshot_status = _merge_status(snapshot_status, "unknown")
            snapshot_reasons.append(f"wiki_probe_failed:{probe_errors['wiki']}")
    layers["wiki_snapshot"] = _layer(
        "Container wiki snapshot (raw wikitext)",
        snapshot_status,
        snapshot_reasons,
        snapshot_details,
        upstream_checked=online and wiki_revisions is not None,
        action="exile-mentor refresh" if snapshot_status in STALE_STATUSES else None,
    )

    # --- knowledge corpus consistency
    corpus_reasons: list[str] = []
    corpus_status = "fresh"
    kb_meta = kb_state.get("meta") or {}
    kb_wiki_docs = kb_state.get("wiki_docs") or {}
    corpus_details: dict[str, Any] = {
        "kb_present": bool(kb_state.get("exists")),
        "built_at": kb_meta.get("built_at"),
        "documents": kb_meta.get("document_count"),
        "chunks": kb_meta.get("chunk_count"),
        "wiki_documents": len(kb_wiki_docs),
        "glossary_documents": kb_state.get("glossary_docs"),
        "mode": kb_meta.get("mode"),
        "embedding_model": kb_meta.get("embedding_model") or None,
        "boss_count": kb_state.get("boss_count", 0),
        "wiki_source": kb_meta.get("wiki_source"),
        "snapshot_sha256_in_kb": kb_meta.get("wiki_snapshot_sha256"),
        "bundled_snapshot_sha256": packaged["hashes"].get(WIKI_SNAPSHOT_FILE),
    }
    if not kb_state.get("exists"):
        corpus_status = "missing"
        corpus_reasons.append("knowledge_db_missing")
    else:
        if packaged["hashes"].get(WIKI_SNAPSHOT_FILE) and kb_meta.get("wiki_snapshot_sha256"):
            if kb_meta.get("wiki_snapshot_sha256") != packaged["hashes"].get(WIKI_SNAPSHOT_FILE):
                corpus_status = _merge_status(corpus_status, "stale")
                corpus_reasons.append("knowledge_db_built_from_different_snapshot")
        from exile_mentor.knowledge.corpus import clean_wikitext

        # Short stub pages remain in the snapshot for catalog/boss identity but are
        # intentionally skipped as corpus documents (clean text < 80 chars).
        doc_eligible_titles = {
            str(page.get("title") or "")
            for page in (snapshot or {}).get("pages") or []
            if len(clean_wikitext(str(page.get("raw") or ""))) >= 80
        }
        mismatched_docs = [
            title
            for title, rev in snapshot_revisions.items()
            if title in kb_wiki_docs
            and rev.get("revid") is not None
            and str(kb_wiki_docs[title].get("revision_id")) != str(rev.get("revid"))
        ]
        missing_docs = [title for title in sorted(doc_eligible_titles) if title not in kb_wiki_docs]
        extra_docs = [title for title in kb_wiki_docs if title not in doc_eligible_titles]
        corpus_details["wiki_docs_revision_mismatch"] = mismatched_docs[:20]
        corpus_details["wiki_docs_missing"] = missing_docs[:20]
        corpus_details["wiki_docs_extra"] = extra_docs[:20]
        if mismatched_docs or missing_docs or extra_docs:
            corpus_status = _merge_status(corpus_status, "stale")
            corpus_reasons.append("knowledge_db_wiki_docs_out_of_sync_with_snapshot")
        if snapshot_status == "stale":
            corpus_status = _merge_status(corpus_status, "stale")
            corpus_reasons.append("wiki_sources_changed_rebuild_recommended")
        if not kb_meta.get("wiki_source"):
            pass  # older builds simply do not record the snapshot link
    layers["knowledge_corpus"] = _layer(
        "Knowledge corpus (knowledge.sqlite + vectors)",
        corpus_status,
        corpus_reasons,
        corpus_details,
        upstream_checked=online and wiki_revisions is not None,
        action="exile-mentor refresh" if corpus_status in STALE_STATUSES else None,
    )

    # --- structured boss/encounter data
    boss_reasons: list[str] = []
    boss_status = "fresh"
    boss_titles = set((snapshot or {}).get("catalog", {}).get("boss_pages") or [])
    boss_details: dict[str, Any] = {
        "boss_rows": kb_state.get("boss_count", 0),
        "snapshot_boss_pages": len(boss_titles),
        "boss_tables_present": "bosses" in (kb_state.get("tables") or set()),
    }
    if not kb_state.get("exists"):
        boss_status = "missing"
        boss_reasons.append("knowledge_db_missing")
    elif "bosses" not in (kb_state.get("tables") or set()) or not kb_state.get("boss_count"):
        boss_status = _merge_status(boss_status, "stale")
        boss_reasons.append("boss_tables_missing_or_empty")
    if snapshot is not None and not boss_titles:
        boss_status = _merge_status(boss_status, "stale")
        boss_reasons.append("no_boss_pages_in_snapshot_catalog")
    if online and wiki_revisions is not None and boss_titles:
        changed_boss = sorted(
            item["title"] for item in changed_pages if item["title"] in boss_titles
        )
        new_boss = sorted(set(catalog_details.get("new_catalog_pages") or []))
        boss_details["changed_boss_pages_online"] = changed_boss
        boss_details["new_boss_pages_online"] = new_boss
        if changed_boss or new_boss:
            boss_status = _merge_status(boss_status, "stale")
            boss_reasons.append("boss_source_pages_changed_or_new")
    layers["boss_data"] = _layer(
        "Boss / encounter structured data",
        boss_status,
        boss_reasons,
        boss_details,
        upstream_checked=online and wiki_revisions is not None,
        action="exile-mentor refresh" if boss_status in STALE_STATUSES else None,
    )

    stale_layers = [name for name, layer in layers.items() if layer["status"] in STALE_STATUSES]
    unknown_layers = [name for name, layer in layers.items() if layer["status"] == "unknown"]
    if stale_layers:
        overall = "stale"
    elif online and not unknown_layers:
        overall = "fresh"
    elif not online and all(layer["status"] == "fresh" for layer in layers.values()):
        overall = "unknown"  # local consistency verified, upstream not checked
    else:
        overall = "unknown"
    return {
        "checked_at": checked_at,
        "online": online,
        "overall": overall,
        "stale_layers": stale_layers,
        "unknown_layers": unknown_layers,
        "probe_errors": probe_errors,
        "layers": layers,
        "actions_recommended": [
            layer["action"] for name, layer in layers.items() if name in stale_layers and layer.get("action")
        ],
    }


# --------------------------------------------------------------------------- freshness cache


def freshness_cache_path(paths: Paths) -> Path:
    return paths.root / "freshness.json"


def load_freshness_cache(paths: Paths) -> dict[str, Any] | None:
    path = freshness_cache_path(paths)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def save_freshness_cache(paths: Paths, report: dict[str, Any]) -> Path:
    path = freshness_cache_path(paths)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "saved_at": utc_now(),
        "checked_at": report.get("checked_at"),
        "online": report.get("online"),
        "overall": report.get("overall"),
        "stale_layers": report.get("stale_layers", []),
        "layers": {
            name: {
                "status": layer.get("status"),
                "reasons": layer.get("reasons", []),
                "upstream_checked": layer.get("upstream_checked", False),
            }
            for name, layer in (report.get("layers") or {}).items()
        },
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def freshness_for_status(paths: Paths, *, bundled_dir: Path | None = None) -> dict[str, Any]:
    """Compact freshness summary for ``get_data_status`` (never touches the network)."""
    local = local_staleness(paths, bundled_dir=bundled_dir)
    cached = load_freshness_cache(paths)
    summary: dict[str, Any] = {
        "checked": "local_only",
        "upstream_checked": False,
        "overall": local["overall"],
        "stale_layers": local["stale_layers"],
        "layers": {
            name: {
                "status": layer["status"],
                "reasons": layer["reasons"],
            }
            for name, layer in local["layers"].items()
        },
        "hint": "Run `exile-mentor refresh --check` for an online upstream check, or `exile-mentor refresh` to update stale layers.",
    }
    if cached:
        summary["last_online_check"] = {
            "checked_at": cached.get("checked_at"),
            "overall": cached.get("overall"),
            "stale_layers": cached.get("stale_layers", []),
            "layers": cached.get("layers", {}),
        }
    return summary


# --------------------------------------------------------------------------- glossary merge/refresh


def merge_glossary_upstream(upstream_text: str, current_text: str) -> str:
    """Replace base terms with the upstream glossary while preserving local additions."""
    upstream_base, _ = glossary_sections(upstream_text)
    _, current_additions = glossary_sections(current_text)
    header_lines: list[str] = []
    for line in current_text.splitlines():
        if line.strip() == GLOSSARY_ADDITIONS_MARKER:
            break
        if line.startswith("#") or not line.strip():
            header_lines.append(line)
        else:
            break
    if not header_lines:
        header_lines = [
            "# ExileMentor EN<->TR Path of Exile 2 terminology glossary.",
            "# Columns (tab-separated): english<TAB>turkish<TAB>category<TAB>note",
            "# Base terms derived from the MIT-licensed community translation glossary",
            f"# \"poe2-turkce-yama\" ({GLOSSARY_UPSTREAM_URL.rsplit('/', 1)[0]},",
            "# sozluk.tsv, MIT License, Copyright (c) 2026 poe2-turkce-yama contributors).",
            "# Lines after the \"exile-mentor additions\" marker are original additions by",
            "# the ExileMentor project (also MIT). Terms are a translation aid, not",
            "# official Grinding Gear Games localization.",
        ]
    lines = [*header_lines, *upstream_base, "", GLOSSARY_ADDITIONS_MARKER, *current_additions]
    return "\n".join(lines) + "\n"


def refresh_tr_bundle(
    paths: Paths,
    bundle_dir: Path,
    *,
    client: httpx.Client | None = None,
    progress: Any | None = None,
) -> dict[str, Any]:
    """Re-harvest poe2db /tr/ names + mod templates and write them to ``bundle_dir``."""
    from exile_mentor.data.queries import connect
    from exile_mentor.knowledge.tr_mods import harvest_tr_mod_templates, write_tr_mod_templates_tsv
    from exile_mentor.knowledge.tr_names import harvest_tr_names, write_tr_names_tsv

    notify = progress or (lambda _msg: None)
    conn = connect(paths)
    try:
        entries, names_summary = harvest_tr_names(
            paths, client=client, progress=notify, refresh=True, conn=conn
        )
        names_path = write_tr_names_tsv(entries, bundle_dir / TR_NAMES_FILE)
        rows, mods_summary = harvest_tr_mod_templates(
            paths, conn, client=client, progress=notify, refresh=True
        )
        mods_path = write_tr_mod_templates_tsv(rows, bundle_dir / TR_MODS_FILE)
    finally:
        conn.close()
    return {
        "tr_names": {
            "file": str(names_path),
            "rows": names_summary.rows,
            "counts": names_summary.counts,
            "pages_fetched": names_summary.pages_fetched,
            "pages_failed": list(names_summary.pages_failed),
        },
        "tr_mod_templates": {
            "file": str(mods_path),
            "rows": mods_summary.rows,
            "mod_ids": mods_summary.mod_ids,
            "pages_fetched": mods_summary.pages_fetched,
            "pages_failed": list(mods_summary.pages_failed),
            "conflicts": mods_summary.conflicts,
        },
    }


def refresh_wiki_snapshot(
    paths: Paths,
    bundle_dir: Path,
    *,
    client: httpx.Client | None = None,
    progress: Any | None = None,
) -> dict[str, Any]:
    """Discover boss/encounter pages, fetch live wikitext and rebuild the bundled snapshot."""
    from exile_mentor.knowledge.corpus import (
        build_wiki_snapshot,
        fetch_wiki_raw_pages,
        write_wiki_snapshot,
    )
    from exile_mentor.knowledge.wiki_catalog import (
        CORE_WIKI_PAGES,
        catalog_titles,
        discover_boss_encounter_pages,
    )

    notify = progress or (lambda _msg: None)
    snapshot_path = bundle_dir / WIKI_SNAPSHOT_FILE
    existing = _read_snapshot(snapshot_path) or {}
    existing_titles = list(_snapshot_revisions(existing)) + list(existing.get("missing_pages") or [])
    previous_catalog = existing.get("catalog") or {}
    discovery = discover_boss_encounter_pages(client=client, request_delay=1.0)
    latest_version: dict[str, Any] | None = None
    try:
        from exile_mentor.knowledge.wiki_catalog import probe_wiki_latest_version

        latest_version = probe_wiki_latest_version(client=client)
    except Exception as exc:  # noqa: BLE001 - version discovery is best-effort
        notify(f"latest wiki game version probe failed ({type(exc).__name__}); continuing")
    boss_pages = list(
        dict.fromkeys([*(discovery.get("boss_pages") or []), *(previous_catalog.get("boss_pages") or [])])
    )
    version_title = latest_version.get("page_title") if latest_version else None
    titles = list(dict.fromkeys([*catalog_titles(), *existing_titles, *boss_pages, *([version_title] if version_title else [])]))
    notify(f"fetching {len(titles)} wiki pages (core + bosses/encounters)")
    raw_pages, missing = fetch_wiki_raw_pages(
        titles, client=client, raw_cache_dir=paths.raw_wiki, progress=notify, request_delay=1.0
    )
    catalog = {
        "core_pages": list(CORE_WIKI_PAGES),
        "boss_pages": boss_pages,
        "categories": discovery.get("categories") or {},
        "by_category": discovery.get("by_category") or {},
        "page_types": discovery.get("page_types") or {},
        "game_version": (latest_version or {}).get("version"),
        "game_version_page": version_title,
        "game_version_release_date": (latest_version or {}).get("release_date"),
    }
    candidate = build_wiki_snapshot(
        raw_pages,
        missing=missing,
        catalog=catalog,
        captured_at=str(existing.get("captured_at") or "") or None,
    )
    unchanged = bool(existing) and candidate == existing
    if unchanged:
        snapshot = existing
    else:
        if existing and existing.get("captured_at"):
            candidate["captured_at"] = utc_now()
        snapshot = candidate
        write_wiki_snapshot(snapshot, snapshot_path)
    return {
        "file": str(snapshot_path),
        "pages": len(raw_pages),
        "missing_pages": list(missing),
        "boss_pages": len(boss_pages),
        "captured_at": snapshot.get("captured_at"),
        "categories": discovery.get("by_category") or {},
        "updated": not unchanged,
    }


def refresh_glossary_bundle(
    bundle_dir: Path | None = None,
    *,
    client: httpx.Client | None = None,
    write: bool = True,
) -> dict[str, Any]:
    """Fetch upstream ``sozluk.tsv`` and merge it with local ExileMentor additions."""
    directory = bundle_dir or BUNDLED_DATA_DIR
    target = directory / GLOSSARY_FILE
    current_text = target.read_text(encoding="utf-8")
    upstream_text, upstream_info = fetch_glossary_upstream(client)
    merged = merge_glossary_upstream(upstream_text, current_text)
    before_sha = sha256_text(current_text)
    after_sha = sha256_text(merged)
    if write and merged != current_text:
        target.write_text(merged, encoding="utf-8", newline="\n")
    base, additions = glossary_sections(merged)
    return {
        "file": str(target),
        "changed": merged != current_text,
        "written": bool(write and merged != current_text),
        "rows": len(base) + len(additions),
        "base_rows": len(base),
        "addition_rows": len(additions),
        "before_sha256": before_sha,
        "after_sha256": after_sha,
        "upstream": upstream_info,
    }


# --------------------------------------------------------------------------- full refresh


def refresh_all(
    paths: Paths,
    *,
    online: bool = True,
    update_bundled: bool = True,
    skip_poedb: bool = False,
    skip_wiki: bool = False,
    embed: bool = True,
    model_name: str | None = None,
    bundled_dir: Path | None = None,
    client: httpx.Client | None = None,
    progress: Any | None = None,
) -> dict[str, Any]:
    """Bring every layer up to date and rebuild the derived databases.

    With ``online=True`` it fetches the latest RePoE export, poe2db TR pages,
    upstream glossary, live wiki revisions/catalog and rebuilds the snapshot,
    knowledge corpus and boss tables. With ``online=False`` it only rebuilds
    derived artifacts from the local caches/bundled files (no network).
    """
    import shutil

    from exile_mentor.data.build import build_database
    from exile_mentor.data.queries import connect
    from exile_mentor.knowledge.corpus import build_knowledge
    from exile_mentor.knowledge.tr_mods import harvest_tr_mod_templates, write_tr_mod_templates_tsv
    from exile_mentor.knowledge.tr_names import harvest_tr_names, write_tr_names_tsv

    notify = progress or (lambda _msg: None)
    http, own_http = _client(client)
    report: dict[str, Any] = {
        "started_at": utc_now(),
        "online": online,
        "update_bundled": update_bundled,
        "actions": {},
        "warnings": [],
    }
    try:
        source_bundle = bundled_dir or BUNDLED_DATA_DIR
        if update_bundled:
            bundle_dir = source_bundle
        else:
            bundle_dir = paths.root / "bundle"
            bundle_dir.mkdir(parents=True, exist_ok=True)
            for item in source_bundle.iterdir():
                if item.is_file():
                    shutil.copy2(item, bundle_dir / item.name)
        report["bundle_dir"] = str(bundle_dir)

        # 1) RePoE data kernel -------------------------------------------------
        notify("RePoE: fetching data kernel")
        fetch_result: FetchResult | None = None
        if online:
            fetch_result = fetch_repoe(paths, client=http, progress=notify)
        manifest = load_manifest(paths)
        if manifest is None:
            raise RuntimeError(
                "RePoE raw data manifest is missing; run `exile-mentor fetch-data` first or run refresh online."
            )
        repo_action: dict[str, Any] = {
            "version": manifest.version,
            "fetched_at": manifest.fetched_at,
            "downloaded": list(fetch_result.downloaded) if fetch_result else [],
        }
        db_meta = _read_sqlite_meta(paths.db)
        db_needs_build = (
            db_meta is None
            or db_meta.get("data_version") != manifest.version
            or (db_meta.get("built_at") or "") < manifest.fetched_at
            or bool(fetch_result and fetch_result.downloaded)
        )
        if db_needs_build:
            notify("RePoE: rebuilding game-data kernel")
            build_summary = build_database(paths, progress=notify)
            repo_action["db_rebuilt"] = True
            repo_action["counts"] = build_summary.counts
        else:
            repo_action["db_rebuilt"] = False
        report["actions"]["repoe_kernel"] = repo_action

        # 2) Glossary ----------------------------------------------------------
        glossary_action: dict[str, Any] = {"updated": False}
        glossary_upstream_sha = None
        if online:
            notify("glossary: checking upstream sozluk.tsv")
            try:
                glossary_action = refresh_glossary_bundle(bundle_dir, client=http, write=True)
                glossary_upstream_sha = glossary_action["upstream"]["sha256"]
                glossary_action["updated"] = bool(glossary_action.get("changed"))
            except Exception as exc:  # noqa: BLE001 - keep refreshing other layers
                glossary_action = {"updated": False, "error": f"{type(exc).__name__}: {exc}"}
                report["warnings"].append(f"glossary refresh failed: {exc}")
        else:
            report["warnings"].append("offline refresh: upstream glossary not checked")
        report["actions"]["glossary"] = glossary_action

        # 3) Turkish entity names / mod templates (poe2db) ---------------------
        tr_action: dict[str, Any] = {"updated": False}
        if skip_poedb:
            tr_action["skipped"] = "requested"
        elif not online:
            tr_action["skipped"] = "offline (poe2db harvest requires network)"
        else:
            notify("poe2db: refreshing Turkish names and mod templates")
            conn = connect(paths)
            try:
                entries, names_summary = harvest_tr_names(
                    paths, client=http, progress=notify, refresh=True, conn=conn
                )
                names_path = write_tr_names_tsv(entries, bundle_dir / TR_NAMES_FILE)
                rows, mods_summary = harvest_tr_mod_templates(
                    paths, conn, client=http, progress=notify, refresh=True
                )
                mods_path = write_tr_mod_templates_tsv(rows, bundle_dir / TR_MODS_FILE)
                tr_action = {
                    "updated": True,
                    "tr_names": {
                        "file": str(names_path),
                        "rows": names_summary.rows,
                        "counts": names_summary.counts,
                        "pages_fetched": names_summary.pages_fetched,
                        "pages_failed": list(names_summary.pages_failed),
                    },
                    "tr_mod_templates": {
                        "file": str(mods_path),
                        "rows": mods_summary.rows,
                        "mod_ids": mods_summary.mod_ids,
                        "pages_fetched": mods_summary.pages_fetched,
                        "pages_failed": list(mods_summary.pages_failed),
                        "conflicts": mods_summary.conflicts,
                    },
                }
            finally:
                conn.close()
        report["actions"]["tr_layers"] = tr_action

        # 4) Wiki snapshot + knowledge corpus + boss data ----------------------
        poedb_release = None
        if online:
            try:
                poedb_release = probe_poedb_release(http)
            except Exception as exc:  # noqa: BLE001
                report["warnings"].append(f"poedb release probe failed: {exc}")

        wiki_action: dict[str, Any] = {"updated": False}
        snapshot_path = bundle_dir / WIKI_SNAPSHOT_FILE
        if not skip_wiki:
            if online:
                notify("wiki: refreshing snapshot (core + bosses/encounters)")
                try:
                    wiki_action = refresh_wiki_snapshot(
                        paths, bundle_dir, client=http, progress=notify
                    )
                except Exception as exc:  # noqa: BLE001 - rebuild from the existing snapshot
                    wiki_action = {"updated": False, "error": f"{type(exc).__name__}: {exc}"}
                    report["warnings"].append(
                        f"wiki snapshot refresh failed ({exc}); rebuilding from the existing snapshot"
                    )
            if not snapshot_path.exists():
                raise RuntimeError(
                    f"wiki snapshot missing at {snapshot_path}; run refresh online first."
                )
            notify("knowledge: rebuilding corpus from snapshot")
            kb_summary = build_knowledge(
                paths,
                progress=notify,
                embed=embed,
                model_name=model_name,
                offline=True,
                snapshot_path=snapshot_path,
            )
            wiki_action.setdefault("file", str(snapshot_path))
            wiki_action["knowledge"] = kb_summary.to_dict()
        else:
            wiki_action["skipped"] = "requested"
        report["actions"]["wiki_and_knowledge"] = wiki_action

        # 5) Provenance manifest ----------------------------------------------
        previous = load_sources_manifest(bundle_dir / MANIFEST_FILE)
        previous_poedb = (previous or {}).get("poedb")
        tr_fully_refreshed = bool(
            tr_action.get("updated")
            and not (tr_action.get("tr_names") or {}).get("pages_failed")
            and not (tr_action.get("tr_mod_templates") or {}).get("pages_failed")
        )
        # Only advance the poe2db release baseline when the TR datasets were actually
        # re-harvested; skipping poe2db must not hide an upstream league change.
        poedb_baseline = (
            poedb_release if (tr_fully_refreshed and poedb_release) else previous_poedb
        )
        sources_manifest = build_sources_manifest(
            data_dir=bundle_dir,
            repoe_data_version=manifest.version,
            poedb=poedb_baseline,
            glossary_upstream_sha256=glossary_upstream_sha,
            generated_at=(previous or {}).get("generated_at"),
            previous=previous,
        )
        if previous:
            def _stable_manifest(manifest_data: dict[str, Any]) -> dict[str, Any]:
                stable = {
                    key: value
                    for key, value in manifest_data.items()
                    if key != "generated_at"
                }
                if isinstance(stable.get("poedb"), dict):
                    stable["poedb"] = {
                        key: value
                        for key, value in stable["poedb"].items()
                        if key != "checked_at"
                    }
                return stable

            if _stable_manifest(previous) == _stable_manifest(sources_manifest):
                sources_manifest["generated_at"] = (
                    previous.get("generated_at") or sources_manifest.get("generated_at")
                )
                if previous.get("poedb") and sources_manifest.get("poedb"):
                    sources_manifest["poedb"] = previous["poedb"]
            else:
                sources_manifest["generated_at"] = utc_now()
        elif not sources_manifest.get("generated_at"):
            sources_manifest["generated_at"] = utc_now()
        write_sources_manifest(sources_manifest, bundle_dir / MANIFEST_FILE)
        report["actions"]["sources_manifest"] = {
            "file": str(bundle_dir / MANIFEST_FILE),
            "generated_at": sources_manifest["generated_at"],
            "files": sorted((sources_manifest.get("files") or {}).keys()),
        }

        # 6) Final staleness report -------------------------------------------
        notify("refresh: running final staleness check")
        final_report = check_staleness(
            paths, online=online, client=http, bundled_dir=bundle_dir
        )
        save_freshness_cache(paths, final_report)
        report["report"] = final_report
        report["finished_at"] = utc_now()
        return report
    finally:
        if own_http:
            http.close()
