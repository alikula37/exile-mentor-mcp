from __future__ import annotations

import pytest

from exile_mentor.compare import _weapon_dps, compare_items
from exile_mentor.profiles import manage_profile

ITEM_A = (
    "Item Class: Rings\n"
    "Rarity: Rare\n"
    "Ring A\n"
    "Iron Ring\n"
    "--------\n"
    "Quality: +10% (augmented)\n"
    "--------\n"
    "Item Level: 20\n"
    "--------\n"
    "{ Implicit Modifier }\n"
    "2(1-2) to something\n"
    "--------\n"
    "{ Prefix Modifier \"Healthy\" (Tier: 1) }\n"
    "15(10-19) to maximum Life\n"
    "{ Suffix Modifier \"of the Bear\" (Tier: 1) }\n"
    "6(5-8) to Strength\n"
    "--------\n"
    "{ Crafted Prefix Modifier \"Mystery\" }\n"
    "99% increased Life\n"
)

ITEM_B = (
    "Item Class: Rings\n"
    "Rarity: Rare\n"
    "Ring B\n"
    "Iron Ring\n"
    "--------\n"
    "Quality: +20% (augmented)\n"
    "--------\n"
    "Item Level: 20\n"
    "--------\n"
    "{ Implicit Modifier }\n"
    "1(1-2) to something\n"
    "--------\n"
    "{ Prefix Modifier \"Healthy\" (Tier: 1) }\n"
    "12(10-19) to maximum Life\n"
    "{ Suffix Modifier \"of the Bear\" (Tier: 1) }\n"
    "8(5-8) to Strength\n"
    "--------\n"
    "Cannot be Frozen\n"
)


def test_compare_items_shared_and_unique_lines(synthetic_conn, synthetic_db_paths) -> None:
    result = compare_items(
        synthetic_conn, synthetic_db_paths, ITEM_A, ITEM_B, locale="tr"
    )
    summary = result["summary"]
    assert summary["same_base"] is True
    assert summary["same_item_class"] is True
    assert summary["item_level_delta"] == 0
    assert summary["shared_mods"] == 3
    assert summary["only_in_a"] == 1
    assert summary["only_in_b"] == 1
    assert summary["weapon_dps"] is None
    assert summary["mod_value_advantage"] == {"a": 2, "b": 1, "equal": 0}
    assert summary["tier_advantage"] == {"a": 0, "b": 0, "equal": 2, "unknown": 1}

    life = next(m for m in result["shared_mods"] if (m["a"].get("match") or {}).get("mod_id") == "IncreasedLife1")
    assert life["values_a"] == [15.0]
    assert life["values_b"] == [12.0]
    assert life["delta_primary"] == -3.0
    assert life["tier_better"] == "equal"
    assert life["category_label"] == "Ön Ek (Prefix)"

    strength = next(m for m in result["shared_mods"] if (m["a"].get("match") or {}).get("mod_id") == "Strength1")
    assert strength["delta_primary"] == 2.0

    assert result["only_in_a"][0]["text"] == "99% increased Life"
    assert result["only_in_a"][0]["unmatched_reason"] == "no_template_match"
    assert result["only_in_b"][0]["text"] == "Cannot be Frozen"

    quality = next(p for p in result["property_deltas"] if p["key"] == "Quality")
    assert quality["label"] == "Kalite"
    assert quality["delta_numbers"] == [10.0]

    assert "Karşılaştırma" in result["summary_text"]
    assert "Ortak mod grubu: 3" in result["summary_text"]
    assert "DPS/EHP simülasyonu değildir" in result["summary_text"]
    assert result["profile"] is None


def test_compare_items_english_and_profile(synthetic_conn, synthetic_db_paths) -> None:
    manage_profile(synthetic_db_paths, "set", main_skill="Test Skill", priorities=["life"], tags=["spell"])
    result = compare_items(
        synthetic_conn,
        synthetic_db_paths,
        ITEM_A,
        ITEM_B,
        locale="en",
        profile_id="default",
    )
    assert result["profile"]["profile_id"] == "default"
    assert result["profile"]["skill_tags"] == ["spell"]
    life = next(m for m in result["shared_mods"] if (m["a"].get("match") or {}).get("mod_id") == "IncreasedLife1")
    assert life["profile_fit"]["priority_hits"][0]["id"] == "life"
    assert "Comparison:" in result["summary_text"]
    assert "Value advantage" in result["summary_text"]
    assert "not a DPS/EHP simulation" in result["summary_text"]


def test_compare_items_different_base_and_missing_profile(synthetic_conn, synthetic_db_paths) -> None:
    other = ITEM_B.replace("Iron Ring", "Gold Ring").replace("Item Level: 20", "Item Level: 30")
    result = compare_items(
        synthetic_conn,
        synthetic_db_paths,
        ITEM_A,
        other,
        locale="tr",
        profile_id="missing",
    )
    assert result["summary"]["same_base"] is False
    assert result["item_b"]["base"] is None
    assert result["summary"]["item_level_delta"] == 10
    assert result["profile_missing"] is True


def test_weapon_dps_formula() -> None:
    props = {
        "Physical Damage": {"numbers": [100, 200], "value": "100-200"},
        "Attacks per Second": {"numbers": [1.5], "value": "1.50"},
    }
    dps = _weapon_dps({}, props)
    assert dps is not None
    assert dps["average_hit"] == 150.0
    assert dps["dps"] == 225.0
    assert _weapon_dps({}, {"Physical Damage": {"numbers": [100, 200]}}) is None
    assert _weapon_dps({}, {"Attacks per Second": {"numbers": [1.5]}}) is None


def test_compare_validation(synthetic_conn, synthetic_db_paths) -> None:
    with pytest.raises(ValueError, match="locale"):
        compare_items(synthetic_conn, synthetic_db_paths, ITEM_A, ITEM_B, locale="de")
