from __future__ import annotations

from exile_mentor.data.queries import get_entry, resolve_base
from exile_mentor.data.search import search_game_data
from exile_mentor.knowledge.glossary import expand_query
from exile_mentor.knowledge.tr_names import (
    TR_NAMES_PATH,
    TrNameEntry,
    get_tr_names,
    load_tr_names,
    lookup_tr_entity,
    match_tr_names_in_query,
    parse_base_page,
    parse_gem_page,
    parse_unique_page,
    slugify,
    write_tr_names_tsv,
)


def test_slugify_matches_poedb_href_style() -> None:
    assert slugify("Gold Ring") == "gold_ring"
    assert slugify("Doedre's Damning") == "doedres_damning"
    assert slugify("Doedre\u2019s Damning") == "doedres_damning"
    assert slugify("M\u00f3rrigan's Insight") == "m_rrigans_insight"
    assert slugify("") == ""


def test_parse_base_page_extracts_whiteitem_and_currency_anchors() -> None:
    html = (
        '<div><a class="whiteitem Ring" data-hover="x" href="Golden_Hoop">'
        '<img src="x.webp" /></a></div>'
        '<div><a class="whiteitem Ring" data-hover="x" href="Golden_Hoop">Alt&#305;n Halkas&#305;</a></div>'
        '<div><a class="whiteitem Ring" data-hover="x" href="Iron_Ring">Demir Y\u00fcz\u00fc\u011f\u00fc</a></div>'
        '<div><a class="item_currency StackableCurrency" href="/tr/Exalted_Orb">Y\u00fcce K\u00fcresi</a></div>'
        '<div><a class="nav-link" href="/tr/Items">E\u015fya</a></div>'
    )
    parsed = parse_base_page(html)
    assert set(parsed) == {"golden_hoop", "iron_ring", "exalted_orb"}
    assert parsed["iron_ring"].kind == "base_item"
    assert parsed["iron_ring"].tr_name == "Demir Y\u00fcz\u00fc\u011f\u00fc"
    assert parsed["golden_hoop"].tr_name == "Alt\u0131n Halkas\u0131"
    assert parsed["exalted_orb"].kind == "currency"
    assert parsed["exalted_orb"].tr_name == "Y\u00fcce K\u00fcresi"


def test_parse_gem_page_extracts_gemitem_and_colored_gem_anchors() -> None:
    html = (
        '<a class="gemitem" href="/tr/Armour_Explosion">Z\u0131rh Patlamas\u0131</a>'
        '<a class="gem_red" data-hover="x" href="/tr/Armour_Demolisher_I">Z\u0131rh Y\u0131k\u0131c\u0131 I</a>'
        '<a class="gem_blue" href="/tr/Foo_Bar">Foo Bar</a>'
        '<a href="/tr/Not_A_Gem">Nope</a>'
    )
    parsed = parse_gem_page(html)
    assert set(parsed) == {"armour_explosion", "armour_demolisher_i", "foo_bar"}
    assert all(entry.kind == "gem" for entry in parsed.values())
    assert parsed["armour_explosion"].tr_name == "Z\u0131rh Patlamas\u0131"


def test_parse_unique_page_pairs_unique_name_and_base_type() -> None:
    html = (
        '<a href="/tr/Perandus_Seal"><span class="uniqueName">Perandus M\u00fchr\u00fc</span> '
        '<span class="uniqueTypeLine">Alt\u0131n Y\u00fcz\u00fc\u011f\u00fc</span></a>'
    )
    parsed = parse_unique_page(html)
    assert parsed["perandus_seal"] == TrNameEntry(
        kind="unique", slug="perandus_seal", tr_name="Perandus M\u00fchr\u00fc", tr_base="Alt\u0131n Y\u00fcz\u00fc\u011f\u00fc"
    )


def test_bundled_tr_names_dataset_and_lookup() -> None:
    assert TR_NAMES_PATH.exists()
    names = get_tr_names()
    assert len(names.entries) > 4000
    assert names.name_for("base_item", "Gold Ring") == "Alt\u0131n Y\u00fcz\u00fc\u011f\u00fc"
    assert names.name_for("base_item", "Iron Ring") == "Demir Y\u00fcz\u00fc\u011f\u00fc"
    assert names.name_for("gem", "Armour Explosion") == "Z\u0131rh Patlamas\u0131"
    assert names.name_for("gem", "Herald of Ice") == "Buz El\u00e7isi"
    assert names.name_for("unique", "Perandus Seal") == "Perandus M\u00fchr\u00fc"
    assert names.name_for("unique", "Headhunter") == "Kelle Avc\u0131s\u0131"
    assert names.name_for("base_item", "Exalted Orb") == "Y\u00fcce K\u00fcresi"
    assert names.name_for("base_item", "exalted_orb") == "Y\u00fcce K\u00fcresi"  # slug fallback
    assert names.name_for("unique", "Definitely Not A Unique") is None

    # Exact + suffix tolerant lookup both directions
    assert {e.slug for e in lookup_tr_entity("Y\u00fcce K\u00fcresi")} == {"exalted_orb"}
    assert {e.slug for e in lookup_tr_entity("Y\u00fcce K\u00fcre")} == {"exalted_orb"}
    assert {e.slug for e in lookup_tr_entity("Alt\u0131n Y\u00fcz\u00fck")} == {"gold_ring"}
    assert {e.slug for e in lookup_tr_entity("Z\u0131rh Patlamas\u0131")} == {"armour_explosion"}
    assert lookup_tr_entity("y\u00fcz\u00fckte") == []
    assert lookup_tr_entity("") == []

    in_query = match_tr_names_in_query("Alt\u0131n Y\u00fcz\u00fc\u011f\u00fc fiyat\u0131 ne?")
    assert in_query and in_query[0][0].slug == "gold_ring"
    assert in_query[0][0].kind == "base_item"
    assert match_tr_names_in_query("y\u00fcz\u00fckte can") == []


def test_write_and_load_tr_names_roundtrip(tmp_path) -> None:
    entries = [
        TrNameEntry(kind="base_item", slug="gold_ring", tr_name="Alt\u0131n Y\u00fcz\u00fc\u011f\u00fc"),
        TrNameEntry(kind="unique", slug="perandus_seal", tr_name="Perandus M\u00fchr\u00fc", tr_base="Alt\u0131n Y\u00fcz\u00fc\u011f\u00fc"),
    ]
    out = write_tr_names_tsv(entries, tmp_path / "names.tsv")
    loaded = load_tr_names(out)
    assert loaded.entries == tuple(entries)
    assert loaded.name_for("base_item", "Gold Ring") == "Alt\u0131n Y\u00fcz\u00fc\u011f\u00fc"
    assert loaded.unique_by_slug["perandus_seal"].tr_base == "Alt\u0131n Y\u00fcz\u00fc\u011f\u00fc"
    assert load_tr_names(tmp_path / "missing.tsv").entries == ()


def test_synthetic_kernel_integrates_tr_names(synthetic_conn) -> None:
    # Synthetic kernel has an "Iron Ring" base; its Turkish name comes from the bundled dataset.
    resolved = resolve_base(synthetic_conn, "Demir Y\u00fcz\u00fc\u011f\u00fc")
    assert resolved[0]["name"] == "Iron Ring"
    assert resolved[0]["match"] == "tr_name"

    entry = get_entry(synthetic_conn, "Demir Y\u00fcz\u00fc\u011f\u00fc")
    assert entry["found"] is True
    assert entry["kind"] == "base_item"
    assert entry["entry"]["name"] == "Iron Ring"
    assert entry["matched_tr_name"] == "Demir Y\u00fcz\u00fc\u011f\u00fc"

    found = search_game_data(synthetic_conn, "Demir Y\u00fcz\u00fc\u011f\u00fc", limit=3)
    assert found["results"][0]["title"] == "Iron Ring"
    english = [t.lower() for t in found["expansion"]["english_terms"]]
    assert "iron ring" in english

    expanded = expand_query("Demir Y\u00fcz\u00fc\u011f\u00fc")
    assert any(m["source"] == "tr_name" and m["en"].lower() == "iron ring" for m in expanded["matches"])
