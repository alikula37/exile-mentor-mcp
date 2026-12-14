from __future__ import annotations

from pathlib import Path

from exile_mentor.parser import parse_item_text
from exile_mentor.parser.enrich import enrich_item

FIXTURES = Path(__file__).parent / "fixtures" / "items"


def test_enrich_annotated_item_with_synthetic_kernel(synthetic_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Test Ring\n"
        "Iron Ring\n"
        "--------\n"
        "Requires: Level 20\n"
        "--------\n"
        "Item Level: 20\n"
        "--------\n"
        "{ Implicit Modifier }\n"
        "2(1-2) to something\n"
        "--------\n"
        "{ Prefix Modifier \"Healthy\" (Tier: 1) }\n"
        "15(10-19) to maximum Life\n"
        "{ Suffix Modifier \"of the Bear\" (Tier: 1) — Attribute }\n"
        "6(5-8) to Strength\n"
        "--------\n"
        "{ Crafted Prefix Modifier \"Mystery\" }\n"
        "99% increased Life\n"
        "--------\n"
        "10% increased Physical Damage (rune)\n"
    )
    doc = enrich_item(synthetic_conn, parse_item_text(text))

    assert doc["base"]["id"] == "Metadata/Items/Rings/Ring1"
    assert doc["base"]["name"] == "Iron Ring"
    assert doc["base"]["resolved_by"] == "name"
    assert doc["base"]["drop_level_ok"] is True

    mods = doc["mods"]
    assert [m["category"] for m in mods] == ["implicit", "explicit", "explicit", "crafted", "rune"]

    implicit = mods[0]
    assert implicit["match"]["mod_id"] == "ImplicitTest1"
    assert implicit["match"]["text"] == "+(1-2) to something"
    assert implicit["match_details"]["confidence"] == "high"
    assert implicit["match_details"]["roll_in_range"] is True

    life = mods[1]
    assert life["match"]["mod_id"] == "IncreasedLife1"
    assert life["match"]["tier"] == 1
    assert life["match"]["family_size"] == 1
    assert life["match"]["name"] == "Healthy"
    assert life["tier_annotated"] == 1
    assert life["match_details"]["tier_agrees_with_annotation"] is True
    assert life["match_details"]["affix_agrees"] is True
    assert life["rolls"] == [{"value": 15, "min": 10, "max": 19}]

    strength = mods[2]
    assert strength["match"]["mod_id"] == "Strength1"
    assert strength["match"]["generation_type"] == "suffix"
    assert strength["tags"] == ["Attribute"]

    crafted = mods[3]
    assert crafted["match"] is None
    assert crafted["unmatched_reason"] == "no_template_match"
    assert "normalised stat template" in crafted["unmatched_reason_detail"]

    rune = mods[4]
    assert rune["match"] is None
    assert rune["unmatched_reason"] == "rune"
    assert "Runes are socketables" in rune["unmatched_reason_detail"]

    enrichment = doc["enrichment"]
    assert enrichment["mods_total"] == 5
    assert enrichment["mods_matched"] == 3
    assert enrichment["annotated_tiers_checked"] == 2
    assert enrichment["annotated_tiers_agreeing"] == 2


def test_enrich_plain_item_detects_implicit_and_matches_values(synthetic_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Plain Ring\n"
        "Iron Ring\n"
        "--------\n"
        "Item Level: 30\n"
        "--------\n"
        "2 to something\n"
        "--------\n"
        "15 to maximum Life\n"
        "6 to Strength\n"
        "Cannot be Frozen\n"
    )
    doc = enrich_item(synthetic_conn, parse_item_text(text))
    mods = doc["mods"]
    assert [m["category"] for m in mods] == ["implicit", "explicit", "explicit", "explicit"]
    assert [m["match"]["mod_id"] if m["match"] else None for m in mods] == [
        "ImplicitTest1",
        "IncreasedLife1",
        "Strength1",
        None,
    ]
    assert mods[1]["match_details"]["confidence"] == "high"
    assert mods[1]["match_details"]["roll_in_range"] is True
    assert mods[3]["unmatched_reason"] == "no_template_match"
    assert doc["enrichment"]["mods_matched"] == 3


def test_enrich_low_confidence_when_values_out_of_range(synthetic_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Weird Ring\n"
        "Iron Ring\n"
        "--------\n"
        "Item Level: 30\n"
        "--------\n"
        "+999 to maximum Life\n"
    )
    doc = enrich_item(synthetic_conn, parse_item_text(text))
    mod = doc["mods"][0]
    assert mod["match"]["mod_id"] == "IncreasedLife1"
    assert mod["match_details"]["roll_in_range"] is False
    assert mod["match_details"]["confidence"] == "low_values_out_of_range"


def test_enrich_unresolved_base_marks_mods_with_reason(synthetic_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Lost Ring\n"
        "Nonexistent Base\n"
        "--------\n"
        "Item Level: 30\n"
        "--------\n"
        "+15 to maximum Life\n"
    )
    doc = enrich_item(synthetic_conn, parse_item_text(text))
    assert doc["base"] is None
    assert doc["enrichment"]["base_candidates"] == []
    assert doc["mods"][0]["match"] is None
    assert doc["mods"][0]["unmatched_reason"] == "base_not_resolved"


def test_enrich_turkish_item_resolves_base_and_matches_mods_via_tr_templates(synthetic_conn) -> None:
    # Synthetic kernel has an "Iron Ring" base whose Turkish name is "Demir Yüzüğü".
    # Its mod ids IncreasedLife1 / Strength1 exist in the real RePoE export and therefore
    # in the bundled Turkish template map ("Maksimum cana #", "Kuvvete #").
    text = (
        "Eşya Sınıfı: Yüzükler\n"
        "Nadirlik: Nadir\n"
        "Kader Döngüsü\n"
        "Demir Yüzüğü\n"
        "--------\n"
        "Gerektirdiği: Seviye 20\n"
        "--------\n"
        "Eşya Seviyesi: 20\n"
        "--------\n"
        "Maksimum cana +15\n"
        "--------\n"
        "Kuvvete +6\n"
        "Tanımsız bir satır +5\n"
    )
    item = parse_item_text(text, locale="auto")
    assert item.locale == "tr"
    doc = enrich_item(synthetic_conn, item)
    assert doc["base"]["name"] == "Iron Ring"
    assert doc["base"]["resolved_by"] == "tr_name"

    mods = doc["mods"]
    assert len(mods) == 3
    life = mods[0]
    assert life["match"]["mod_id"] == "IncreasedLife1"
    assert life["match"]["tier"] == 1
    assert life["match_details"]["matched_via"] == "tr_template"
    assert life["match_details"]["roll_in_range"] is True
    assert life["match_details"]["confidence"] == "high"
    assert "Zinde" in (life["match_details"].get("tr_affix") or "")

    strength = mods[1]
    assert strength["match"]["mod_id"] == "Strength1"
    assert strength["match_details"]["matched_via"] == "tr_template"

    unknown = mods[2]
    assert unknown["match"] is None
    assert unknown["unmatched_reason"] == "no_template_match"
    assert doc["enrichment"]["mods_matched"] == 2


def test_real_ring_fixture_parses_consistently() -> None:
    item = parse_item_text((FIXTURES / "rare_ring_plain_en.txt").read_text(encoding="utf-8"))
    assert item.item_class == "Rings"
    assert item.name == "Doom Loop"
    assert item.base_name == "Gold Ring"
    assert item.item_level == 80
    assert [m.text for m in item.mods][:2] == [
        "12% increased Rarity of Items found",
        "+130 to maximum Life",
    ]
