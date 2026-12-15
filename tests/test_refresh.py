from __future__ import annotations

import json
from pathlib import Path

import httpx
import respx

from exile_mentor import refresh
from exile_mentor.config import resolve_paths
from exile_mentor.knowledge.provenance import (
    GLOSSARY_ADDITIONS_MARKER,
    GLOSSARY_FILE,
    GLOSSARY_UPSTREAM_URL,
    MANIFEST_FILE,
    TR_MODS_FILE,
    TR_NAMES_FILE,
    WIKI_SNAPSHOT_FILE,
    build_sources_manifest,
    load_sources_manifest,
    write_sources_manifest,
)


def _write_bundle(directory: Path, *, data_version: str = "9.9.9", boss_pages: list[str] | None = None) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / TR_NAMES_FILE).write_text(
        "# comment\nbase_item\tiron_ring\tDemir Yüzüğü\t\tIron_Ring\n"
        "gem\ttest_skill\tTest Yeteneği\t\tTest_Skill\n"
        "unique\ttest_unique\tTest Eşyası\tDemir Yüzüğü\tTest_Unique\n",
        encoding="utf-8",
    )
    (directory / TR_MODS_FILE).write_text(
        "# comment\n"
        "IncreasedLife1\t0\t1\tprefix\t5\titem\tHealthy\t# to maximum life\t# azami can\tRings\n"
        "Strength1\t0\t1\tsuffix\t1\titem\tof the Bear\t# to strength\t# güç\tRings\n",
        encoding="utf-8",
    )
    (directory / GLOSSARY_FILE).write_text(
        "# header\n"
        "Life\tCan\tnitelik\n"
        f"{GLOSSARY_ADDITIONS_MARKER}\n"
        "Gold Ring\tAltın Yüzüğü\tesya\tlocal addition\n",
        encoding="utf-8",
    )
    (directory / "concepts.yaml").write_text(
        "concepts:\n"
        "  - id: life\n"
        "    en: Life\n"
        "    tr: Can\n"
        "    aliases: [life]\n"
        "    keyword_ids: [Life]\n"
        "    tags: [life]\n"
        "    summary_en: Health pool.\n"
        "    summary_tr: Can havuzu.\n",
        encoding="utf-8",
    )
    pages = [
        {
            "pageid": 10,
            "title": "Energy Shield",
            "revid": 100,
            "timestamp": "2026-12-01T00:00:00Z",
            "raw": "'''Energy Shield''' is a defence. " + "x" * 100,
            "categories": ["Category:Mechanics"],
        },
        {
            "pageid": 11,
            "title": "Test Boss",
            "revid": 200,
            "timestamp": "2026-12-02T00:00:00Z",
            "raw": "'''Test Boss''' is a boss. " + "y" * 100,
            "categories": ["Category:Bosses"],
        },
    ]
    snapshot = {
        "schema": 2,
        "captured_at": "2026-12-14T00:00:00Z",
        "pages": pages,
        "missing_pages": [],
        "catalog": {"core_pages": ["Energy Shield"], "boss_pages": boss_pages or ["Test Boss"]},
    }
    (directory / WIKI_SNAPSHOT_FILE).write_text(json.dumps(snapshot), encoding="utf-8")
    manifest = build_sources_manifest(
        data_dir=directory,
        repoe_data_version=data_version,
        poedb={"version": "1.0.0", "league": "Conquerors of Wraeclast"},
        glossary_upstream_sha256="abc123",
        generated_at="2026-12-14T00:00:00Z",
    )
    write_sources_manifest(manifest, directory / MANIFEST_FILE)
    return directory


def test_build_sources_manifest_records_counts_hashes_and_preserves_baseline(tmp_path: Path) -> None:
    directory = _write_bundle(tmp_path)
    manifest = load_sources_manifest(directory / MANIFEST_FILE)
    assert manifest is not None
    assert manifest["schema_version"] == 1
    assert manifest["repoe_data_version_alignment"] == "9.9.9"
    assert manifest["poedb"] == {"version": "1.0.0", "league": "Conquerors of Wraeclast"}
    files = manifest["files"]
    assert files[TR_NAMES_FILE]["rows"] == 3
    assert files[TR_NAMES_FILE]["counts"] == {"base_item": 1, "gem": 1, "unique": 1}
    assert files[TR_MODS_FILE]["rows"] == 2
    assert files[TR_MODS_FILE]["mod_ids"] == 2
    assert files[GLOSSARY_FILE]["base_rows"] == 1
    assert files[GLOSSARY_FILE]["addition_rows"] == 1
    assert files[GLOSSARY_FILE]["upstream_sha256"] == "abc123"
    assert files["concepts.yaml"]["concepts"] == 1
    assert files[WIKI_SNAPSHOT_FILE]["pages"] == 2
    assert files[WIKI_SNAPSHOT_FILE]["revisions"]["Test Boss"]["revid"] == 200
    assert files[WIKI_SNAPSHOT_FILE]["catalog"]["boss_pages"] == ["Test Boss"]
    for name in (TR_NAMES_FILE, TR_MODS_FILE, GLOSSARY_FILE, "concepts.yaml", WIKI_SNAPSHOT_FILE):
        assert len(files[name]["sha256"]) == 64

    # Rebuilding without arguments keeps the previous baseline values.
    rebuilt = build_sources_manifest(data_dir=directory, previous=manifest)
    assert rebuilt["repoe_data_version_alignment"] == "9.9.9"
    assert rebuilt["poedb"] == manifest["poedb"]
    assert rebuilt["files"][GLOSSARY_FILE]["upstream_sha256"] == "abc123"


def test_merge_glossary_upstream_preserves_local_additions() -> None:
    current = (
        "# header line\n"
        "Life\tCan\tnitelik\n"
        "Old\tEski\tnitelik\n"
        f"{GLOSSARY_ADDITIONS_MARKER}\n"
        "Gold Ring\tAltın Yüzüğü\tesya\tlocal addition\n"
    )
    upstream = "# upstream header\nLife\tYaşam\tnitelik\nMana\tMana\tnitelik\n"
    merged = refresh.merge_glossary_upstream(upstream, current)
    assert "# header line" in merged
    assert "Life\tYaşam\tnitelik" in merged
    assert "Mana\tMana\tnitelik" in merged
    assert "Old\tEski" not in merged
    assert merged.index(GLOSSARY_ADDITIONS_MARKER) < merged.index("Gold Ring\tAltın Yüzüğü")
    base, additions = refresh.glossary_sections(merged)
    assert base == ["Life\tYaşam\tnitelik", "Mana\tMana\tnitelik"]
    assert additions == ["Gold Ring\tAltın Yüzüğü\tesya\tlocal addition"]


@respx.mock
def test_refresh_glossary_bundle_fetches_upstream_and_is_idempotent(tmp_path: Path) -> None:
    directory = _write_bundle(tmp_path)
    upstream = "# upstream\nLife\tYaşam\tnitelik\nMana\tMana\tnitelik\n"
    route = respx.get(GLOSSARY_UPSTREAM_URL).mock(
        return_value=httpx.Response(200, text=upstream)
    )
    first = refresh.refresh_glossary_bundle(directory)
    assert route.called
    assert first["changed"] is True and first["written"] is True
    assert first["base_rows"] == 2 and first["addition_rows"] == 1
    text = (directory / GLOSSARY_FILE).read_text(encoding="utf-8")
    assert "Life\tYaşam" in text and "Gold Ring\tAltın Yüzüğü" in text
    second = refresh.refresh_glossary_bundle(directory)
    assert second["changed"] is False and second["written"] is False


def test_parse_poedb_home_extracts_version_and_league() -> None:
    html = (
        '<a href="Conquerors_of_Wraeclast_league">Conquerors of Wraeclast Lig</a>'
        '<li><a href="/tr/Version_1.0.0">Version 1.0.0</a></li>'
    )
    release = refresh.parse_poedb_home(html)
    assert release["version"] == "1.0.0"
    assert release["league"] == "Conquerors of Wraeclast"
    assert release["league_slug"] == "Conquerors_of_Wraeclast"


@respx.mock
def test_probe_wiki_revisions_batches_and_resolves_redirects() -> None:
    seen_params: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        params = dict(request.url.params)
        seen_params.append(params)
        return httpx.Response(
            200,
            json={
                "query": {
                    "normalized": [{"from": "energy shield", "to": "Energy Shield"}],
                    "redirects": [{"from": "ES", "to": "Energy Shield"}],
                    "pages": [
                        {
                            "pageid": 1,
                            "title": "Energy Shield",
                            "revisions": [{"revid": 456, "timestamp": "2026-12-01T00:00:00Z"}],
                        },
                        {"title": "Missing Page", "missing": True},
                    ],
                }
            },
        )

    respx.get(refresh.WIKI_API_URL).mock(side_effect=handler)
    result = refresh.probe_wiki_revisions(["Energy Shield", "ES", "Missing Page"])
    assert result["pages"]["Energy Shield"]["revid"] == 456
    assert "Missing Page" in result["missing"]
    assert seen_params and seen_params[0]["prop"] == "revisions"


def test_local_staleness_detects_version_drift_and_missing_manifest(tmp_path: Path, monkeypatch) -> None:
    from exile_mentor.knowledge import wiki_catalog

    bundle = _write_bundle(tmp_path / "bundle")
    monkeypatch.setattr(wiki_catalog, "catalog_titles", lambda: ("Energy Shield", "Test Boss"))

    # Build a synthetic game DB whose data version differs from the bundle alignment (9.9.9).
    from tests.conftest import write_synthetic_raw

    paths = resolve_paths(tmp_path / "data")
    write_synthetic_raw(paths)
    from exile_mentor.data.build import build_database

    build_database(paths)
    report = refresh.local_staleness(paths, bundled_dir=bundle)
    assert report["online"] is False
    assert report["layers"]["repoe_kernel"]["status"] == "fresh"
    assert report["layers"]["tr_entity_names"]["status"] == "fresh"
    assert report["layers"]["tr_mod_templates"]["status"] == "fresh"
    assert report["layers"]["glossary"]["status"] == "fresh"
    assert report["layers"]["concept_cards"]["status"] == "fresh"
    assert report["layers"]["wiki_catalog"]["status"] == "fresh"
    assert report["layers"]["wiki_snapshot"]["status"] == "fresh"
    # No knowledge.sqlite yet.
    assert report["layers"]["knowledge_corpus"]["status"] == "missing"
    assert report["layers"]["boss_data"]["status"] == "missing"
    assert "knowledge_corpus" in report["stale_layers"]

    # New RePoE release in the manifest makes TR alignment stale.
    manifest = load_sources_manifest(bundle / MANIFEST_FILE)
    assert manifest is not None
    manifest["files"][TR_MODS_FILE]["repoe_data_version_alignment"] = "1.0.0.3.3"
    write_sources_manifest(manifest, bundle / MANIFEST_FILE)
    stale = refresh.local_staleness(paths, bundled_dir=bundle)
    assert stale["layers"]["tr_mod_templates"]["status"] == "stale"
    assert any("aligned_to_older_repoe" in r for r in stale["layers"]["tr_mod_templates"]["reasons"])

    # Missing manifest is reported as stale, not a crash.
    (bundle / MANIFEST_FILE).unlink()
    missing = refresh.local_staleness(paths, bundled_dir=bundle)
    assert missing["layers"]["tr_entity_names"]["status"] == "stale"
    assert "sources_manifest_missing" in missing["layers"]["tr_entity_names"]["reasons"]


@respx.mock
def test_online_check_detects_upstream_drift(tmp_path: Path, monkeypatch) -> None:
    from exile_mentor.knowledge import wiki_catalog

    bundle = _write_bundle(tmp_path / "bundle")
    monkeypatch.setattr(wiki_catalog, "catalog_titles", lambda: ("Energy Shield", "Test Boss"))
    monkeypatch.setattr(
        wiki_catalog,
        "probe_wiki_catalog",
        lambda client=None, **kwargs: {
            "boss_pages": ["Test Boss", "New League Boss"],
            "by_category": {},
        },
    )

    paths = resolve_paths(tmp_path / "data")
    from exile_mentor.data.build import build_database
    from tests.conftest import write_synthetic_raw

    write_synthetic_raw(paths)
    build_database(paths)

    respx.get(refresh.REPOE_VERSION_URL).mock(return_value=httpx.Response(200, text="9.9.10"))
    respx.get(refresh.POEDB_TR_HOME_URL).mock(
        return_value=httpx.Response(
            200,
            text=(
                '<a href="New_League_league">New League Lig</a>'
                '<a href="/tr/Version_1.0.1">Version 1.0.1</a>'
            ),
        )
    )
    respx.get(GLOSSARY_UPSTREAM_URL).mock(
        return_value=httpx.Response(200, text="# upstream\nLife\tYaşam\tnitelik\n")
    )

    def wiki_handler(request: httpx.Request) -> httpx.Response:
        requested = set(request.url.params.get("titles", "").split("|"))
        pages = []
        if "Energy Shield" in requested:
            pages.append(
                {
                    "pageid": 10,
                    "title": "Energy Shield",
                    "revisions": [{"revid": 100, "timestamp": "2026-12-01T00:00:00Z"}],
                }
            )
        if "Test Boss" in requested:
            pages.append(
                {
                    "pageid": 11,
                    "title": "Test Boss",
                    "revisions": [{"revid": 201, "timestamp": "2026-12-20T00:00:00Z"}],
                }
            )
        return httpx.Response(200, json={"query": {"pages": pages}})

    respx.get(refresh.WIKI_API_URL).mock(side_effect=wiki_handler)
    report = refresh.check_staleness(paths, online=True, bundled_dir=bundle)
    layers = report["layers"]
    assert report["online"] is True
    assert layers["repoe_kernel"]["status"] == "stale"
    assert any("upstream_repoe_version_changed" in r for r in layers["repoe_kernel"]["reasons"])
    assert layers["tr_entity_names"]["status"] == "stale"
    assert any("poedb_version_changed" in r for r in layers["tr_entity_names"]["reasons"])
    assert layers["glossary"]["status"] == "stale"
    assert layers["wiki_catalog"]["status"] == "stale"
    assert layers["wiki_catalog"]["details"]["new_catalog_pages"] == ["New League Boss"]
    assert layers["wiki_snapshot"]["status"] == "stale"
    assert layers["wiki_snapshot"]["details"]["changed_pages"][0]["title"] == "Test Boss"
    assert layers["boss_data"]["status"] in ("stale", "missing")
    assert "boss_data" in report["stale_layers"]
    assert "repoe_kernel" in report["stale_layers"]
    assert "concept_cards" in report["stale_layers"]  # upstream release changed -> review


def test_refresh_all_offline_rebuilds_kb_and_manifest_without_network(
    tmp_path: Path, monkeypatch, synthetic_db_paths
) -> None:
    from exile_mentor.knowledge import wiki_catalog

    monkeypatch.setattr(wiki_catalog, "catalog_titles", lambda: ("Energy Shield", "Test Boss"))
    bundle = _write_bundle(tmp_path / "bundle")
    result = refresh.refresh_all(
        synthetic_db_paths,
        online=False,
        update_bundled=True,
        bundled_dir=bundle,
        embed=False,
    )
    assert result["online"] is False
    assert result["actions"]["repoe_kernel"]["db_rebuilt"] is False
    assert result["actions"]["tr_layers"]["skipped"].startswith("offline")
    wiki_action = result["actions"]["wiki_and_knowledge"]
    assert wiki_action["updated"] is False
    assert wiki_action["knowledge"]["bosses"] == 1
    assert wiki_action["knowledge"]["wiki_documents"] == 2
    assert (bundle / MANIFEST_FILE).exists()
    manifest = load_sources_manifest(bundle / MANIFEST_FILE)
    assert manifest is not None
    assert manifest["repoe_data_version_alignment"] == "9.9.9"
    assert manifest["files"][WIKI_SNAPSHOT_FILE]["sha256"] == refresh.sha256_file(
        bundle / WIKI_SNAPSHOT_FILE
    )
    report = result["report"]
    assert report["online"] is False
    assert report["stale_layers"] == []
    assert report["layers"]["knowledge_corpus"]["status"] == "fresh"
    assert report["layers"]["boss_data"]["status"] == "fresh"
    first_generated = manifest["generated_at"]
    again = refresh.refresh_all(
        synthetic_db_paths,
        online=False,
        update_bundled=True,
        bundled_dir=bundle,
        embed=False,
    )
    unchanged = load_sources_manifest(bundle / MANIFEST_FILE)
    assert unchanged is not None
    assert unchanged["generated_at"] == first_generated
    assert again["actions"]["wiki_and_knowledge"]["updated"] is False


def test_refresh_wiki_snapshot_is_noop_when_unchanged(tmp_path: Path, monkeypatch) -> None:
    from exile_mentor.knowledge import corpus, wiki_catalog

    bundle = tmp_path / "bundle"
    bundle.mkdir()
    raw_page = {
        "pageid": 1,
        "title": "Test Boss",
        "revid": 10,
        "timestamp": "2026-01-01T00:00:00Z",
        "raw": "{{MonsterBox|name=Test Boss}}\n'''Test Boss''' is a boss.",
        "categories": ["Category:Pinnacle bosses"],
    }
    catalog = {
        "core_pages": list(wiki_catalog.CORE_WIKI_PAGES),
        "boss_pages": ["Test Boss"],
        "categories": {},
        "by_category": {},
        "page_types": {"Test Boss": "pinnacle_boss"},
        "game_version": "1.0.0",
        "game_version_page": "Version 1.0.0",
        "game_version_release_date": None,
    }
    snapshot = corpus.build_wiki_snapshot(
        [raw_page],
        missing=[],
        catalog=catalog,
        captured_at="2026-01-01T00:00:00Z",
    )
    corpus.write_wiki_snapshot(snapshot, bundle / WIKI_SNAPSHOT_FILE)
    monkeypatch.setattr(wiki_catalog, "catalog_titles", lambda: ("Test Boss",))
    monkeypatch.setattr(
        wiki_catalog,
        "discover_boss_encounter_pages",
        lambda client=None, request_delay=0.0: {
            "boss_pages": ["Test Boss"],
            "page_types": {"Test Boss": "pinnacle_boss"},
            "categories": {},
            "by_category": {},
        },
    )
    monkeypatch.setattr(
        wiki_catalog,
        "probe_wiki_latest_version",
        lambda client=None: {
            "page_title": "Version 1.0.0",
            "version": "1.0.0",
            "release_date": None,
        },
    )
    monkeypatch.setattr(corpus, "fetch_wiki_raw_pages", lambda *args, **kwargs: ([raw_page], []))
    paths = resolve_paths(tmp_path / "data")
    result = refresh.refresh_wiki_snapshot(paths, bundle)
    assert result["updated"] is False
    assert result["captured_at"] == "2026-01-01T00:00:00Z"
    changed_page = {**raw_page, "revid": 11, "raw": raw_page["raw"] + "\nChanged."}
    monkeypatch.setattr(corpus, "fetch_wiki_raw_pages", lambda *args, **kwargs: ([changed_page], []))
    changed = refresh.refresh_wiki_snapshot(paths, bundle)
    assert changed["updated"] is True
    assert changed["captured_at"] != "2026-01-01T00:00:00Z"


def test_freshness_cache_and_status_summary(tmp_path: Path, monkeypatch) -> None:
    from exile_mentor.knowledge import wiki_catalog

    monkeypatch.setattr(wiki_catalog, "catalog_titles", lambda: ("Energy Shield", "Test Boss"))
    bundle = _write_bundle(tmp_path / "bundle")
    paths = resolve_paths(tmp_path / "data")

    local = refresh.local_staleness(paths, bundled_dir=bundle)
    refresh.save_freshness_cache(paths, local)
    summary = refresh.freshness_for_status(paths, bundled_dir=bundle)
    assert summary["checked"] == "local_only"
    assert summary["upstream_checked"] is False
    assert "knowledge_corpus" in summary["stale_layers"]
    assert summary["last_online_check"]["checked_at"] == local["checked_at"]
    assert "exile-mentor refresh --check" in summary["hint"]
