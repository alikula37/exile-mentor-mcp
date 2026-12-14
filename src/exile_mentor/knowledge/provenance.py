"""Provenance for the bundled static knowledge layers.

ExileMentor ships a few bundled data files so a fresh install (and the offline
container image) works without network access:

* ``tr_names.tsv`` — Turkish entity names harvested from poe2db ``/tr/`` pages
* ``tr_mod_templates.tsv`` — Turkish mod/stat templates aligned to RePoE mod ids
* ``tr_en_glossary.tsv`` — EN<->TR terminology (upstream MIT glossary + additions)
* ``concepts.yaml`` — curated bilingual concept cards (MIT)
* ``wiki_snapshot.json`` — raw PoE2 Wiki wikitext for offline corpus builds

Nothing here is assumed to stay valid across leagues. ``sources_manifest.json``
records what each bundled file was built from (upstream release/version, hashes,
row counts, wiki revision ids) so :mod:`exile_mentor.refresh` can detect drift
and refresh the layers when a new league/patch lands.

This module only reads/derives metadata; it never touches the network.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

BUNDLED_DATA_DIR = Path(__file__).parent / "data"
SOURCES_MANIFEST_PATH = BUNDLED_DATA_DIR / "sources_manifest.json"

TR_NAMES_FILE = "tr_names.tsv"
TR_MODS_FILE = "tr_mod_templates.tsv"
GLOSSARY_FILE = "tr_en_glossary.tsv"
CONCEPTS_FILE = "concepts.yaml"
WIKI_SNAPSHOT_FILE = "wiki_snapshot.json"
MANIFEST_FILE = "sources_manifest.json"

SOURCES_MANIFEST_SCHEMA_VERSION = 1
GLOSSARY_ADDITIONS_MARKER = "# --- exile-mentor additions ---"
GLOSSARY_UPSTREAM_URL = (
    "https://raw.githubusercontent.com/EsintisiYeter/poe2-turkce-yama/main/sozluk.tsv"
)
#: Fallback ref used if GitHub's default branch differs; checked by refresh probes.
GLOSSARY_UPSTREAM_REPO = "EsintisiYeter/poe2-turkce-yama"
GLOSSARY_UPSTREAM_PATH = "sozluk.tsv"
POEDB_TR_HOME_URL = "https://poe2db.tw/tr/"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _tsv_rows(path: Path) -> list[list[str]]:
    rows: list[list[str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].strip() and parts[1].strip():
            rows.append([part.strip() for part in parts])
    return rows


def glossary_sections(text: str) -> tuple[list[str], list[str]]:
    """Split the bundled glossary TSV into base lines and ExileMentor addition lines.

    Returns raw non-comment data lines (tabs preserved) for each section. Base lines
    are copied from the upstream ``poe2-turkce-yama`` glossary; additions live after
    the ``# --- exile-mentor additions ---`` marker.
    """
    base: list[str] = []
    additions: list[str] = []
    target = base
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped == GLOSSARY_ADDITIONS_MARKER:
            target = additions
            continue
        if not stripped or stripped.startswith("#"):
            continue
        target.append(stripped)
    return base, additions


def _tr_names_info(path: Path) -> dict[str, Any]:
    rows = _tsv_rows(path)
    counts: dict[str, int] = {}
    for row in rows:
        kind = row[0]
        counts[kind] = counts.get(kind, 0) + 1
    return {"rows": len(rows), "counts": dict(sorted(counts.items()))}


def _tr_mods_info(path: Path) -> dict[str, Any]:
    mod_ids: set[str] = set()
    domain_gen: dict[str, int] = {}
    rows = 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 8:
            continue
        rows += 1
        mod_ids.add(parts[0])
        key = f"{parts[5]}:{parts[3]}"
        domain_gen[key] = domain_gen.get(key, 0) + 1
    return {
        "rows": rows,
        "mod_ids": len(mod_ids),
        "mapped_by_domain_gen": dict(sorted(domain_gen.items())),
    }


def _glossary_info(path: Path) -> dict[str, Any]:
    base, additions = glossary_sections(path.read_text(encoding="utf-8"))
    return {"rows": len(base) + len(additions), "base_rows": len(base), "addition_rows": len(additions)}


def _concepts_info(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    concepts = payload.get("concepts") or []
    return {"concepts": len(concepts)}


def _snapshot_info(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    pages = payload.get("pages") or []
    revisions: dict[str, dict[str, Any]] = {}
    for page in pages:
        title = str(page.get("title") or "")
        if not title:
            continue
        revisions[title] = {
            "pageid": page.get("pageid"),
            "revid": page.get("revid"),
            "timestamp": page.get("timestamp"),
        }
    catalog = payload.get("catalog") or {}
    boss_pages = list(catalog.get("boss_pages") or [])
    info: dict[str, Any] = {
        "pages": len(pages),
        "captured_at": payload.get("captured_at"),
        "revisions": revisions,
    }
    if catalog:
        info["catalog"] = {
            "boss_pages": boss_pages,
            "boss_page_count": len(boss_pages),
            "categories": catalog.get("categories") or {},
            "game_version": catalog.get("game_version"),
            "game_version_page": catalog.get("game_version_page"),
        }
    return info


def load_sources_manifest(path: Path | None = None) -> dict[str, Any] | None:
    target = path or (BUNDLED_DATA_DIR / MANIFEST_FILE)
    if not target.exists():
        return None
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def write_sources_manifest(manifest: dict[str, Any], path: Path | None = None) -> Path:
    target = path or SOURCES_MANIFEST_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return target


def build_sources_manifest(
    *,
    data_dir: Path | None = None,
    repoe_data_version: str | None = None,
    poedb: dict[str, Any] | None = None,
    glossary_upstream_sha256: str | None = None,
    generated_at: str | None = None,
    previous: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Derive a provenance manifest from the bundled data files.

    ``previous`` supplies values that cannot be deduced from local files
    (aligned RePoE version, last known poe2db release, upstream glossary hash)
    unless the corresponding explicit arguments are provided.
    """
    directory = data_dir or BUNDLED_DATA_DIR
    prev = previous if previous is not None else load_sources_manifest(directory / MANIFEST_FILE)
    prev_files = (prev or {}).get("files") or {}

    files: dict[str, dict[str, Any]] = {}
    for name, info_fn in (
        (TR_NAMES_FILE, _tr_names_info),
        (TR_MODS_FILE, _tr_mods_info),
        (GLOSSARY_FILE, _glossary_info),
        (CONCEPTS_FILE, _concepts_info),
        (WIKI_SNAPSHOT_FILE, _snapshot_info),
    ):
        path = directory / name
        if not path.exists():
            continue
        entry = {"sha256": sha256_file(path), **info_fn(path)}
        files[name] = entry

    resolved_repoe = repoe_data_version or (prev or {}).get("repoe_data_version_alignment")
    resolved_poedb = poedb if poedb is not None else (prev or {}).get("poedb")
    glossary_entry = files.get(GLOSSARY_FILE)
    if glossary_entry is not None:
        entry = prev_files.get(GLOSSARY_FILE) or {}
        upstream_sha = glossary_upstream_sha256 or entry.get("upstream_sha256")
        glossary_entry["upstream_url"] = GLOSSARY_UPSTREAM_URL
        if upstream_sha:
            glossary_entry["upstream_sha256"] = upstream_sha
    # TR files are aligned against the game data version they were harvested with.
    for name in (TR_NAMES_FILE, TR_MODS_FILE):
        if name in files:
            files[name]["repoe_data_version_alignment"] = (
                repoe_data_version
                or (prev_files.get(name) or {}).get("repoe_data_version_alignment")
                or resolved_repoe
            )
            files[name]["source_url"] = POEDB_TR_HOME_URL

    manifest: dict[str, Any] = {
        "schema_version": SOURCES_MANIFEST_SCHEMA_VERSION,
        "generated_at": generated_at or utc_now(),
        "repoe_data_version_alignment": resolved_repoe,
        "poedb": resolved_poedb,
        "files": files,
    }
    return manifest
