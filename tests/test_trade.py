from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from exile_mentor.config import resolve_paths
from exile_mentor.craft import suggest_crafting_path
from exile_mentor.data.build import build_database
from exile_mentor.data.fetch import DEFAULT_FILES, FileRecord, Manifest
from exile_mentor.data.queries import connect
from exile_mentor.trade import evaluate_merchant_value, generate_trade_query

FIXTURES = Path(__file__).parent / "fixtures" / "items"


def _mod(
    mod_id: str,
    *,
    name: str,
    generation_type: str,
    group: str,
    required_level: int,
    text: str,
    stat_id: str,
    lo: float,
    hi: float,
    domain: str = "item",
    spawn_weights: list[dict] | None = None,
) -> dict:
    return {
        "adds_tags": [],
        "domain": domain,
        "generation_type": generation_type,
        "groups": [group],
        "implicit_tags": [],
        "is_essence_only": None,
        "name": name,
        "required_level": required_level,
        "spawn_weights": spawn_weights or [],
        "stats": [{"id": stat_id, "min": lo, "max": hi}],
        "text": text,
        "type": group,
    }


def _trade_mods() -> tuple[dict, dict, dict]:
    """Test-local kernel: Gold Ring plus T1-T5 families for the fixture rolls."""
    rarity_text = "(10-15)% increased Rarity of Items found"
    life_text = "+(130-139) to maximum [Life|Life]"
    mana_text = "+(150-159) to maximum [Mana|Mana]"
    fire_text = "+(31-35)% to [Fire Resistance|Fire Resistance]"
    cold_text = "+(31-35)% to [Cold Resistance|Cold Resistance]"
    strength_text = "+(15-18) to [Strength|Strength]"

    mods: dict[str, dict] = {
        "ImplicitTest1": {
            **_mod(
                "ImplicitTest1",
                name="",
                generation_type="unique",
                group="ImplicitTest",
                required_level=1,
                text="+(1-2) to something",
                stat_id="implicit_stat",
                lo=1,
                hi=2,
            ),
        }
    }
    pools: dict[str, dict[str, int]] = {"prefix": {}, "suffix": {}}

    def add(
        mod_id: str,
        *,
        name: str,
        generation_type: str,
        group: str,
        req_level: int,
        text: str,
        stat_id: str,
        lo: float,
        hi: float,
    ) -> None:
        mods[mod_id] = _mod(
            mod_id,
            name=name,
            generation_type=generation_type,
            group=group,
            required_level=req_level,
            text=text,
            stat_id=stat_id,
            lo=lo,
            hi=hi,
            spawn_weights=[{"tag": "default", "weight": 0}, {"tag": "ring", "weight": 1}],
        )
        pools[generation_type][mod_id] = req_level

    # Rarity prefix family: target is T2, with T1..T5 represented.
    add(
        "ItemFoundRarityIncreasePrefix1",
        name="Opulent",
        generation_type="prefix",
        group="TradeRarity",
        req_level=60,
        text=rarity_text,
        stat_id="base_item_found_rarity_+%",
        lo=10,
        hi=15,
    )
    for tier, (req_level, value) in enumerate([(80, 1), (40, 3), (20, 4), (1, 5)], start=1):
        # T1/T3/T4/T5 fillers get unique ranges so only the intended roll can match.
        add(
            f"RarityFiller{tier}",
            name=f"RarityFiller{tier}",
            generation_type="prefix",
            group="TradeRarity",
            req_level=req_level,
            text=rarity_text,
            stat_id="base_item_found_rarity_+%",
            lo=value,
            hi=value,
        )

    # Life prefix family: target T1.
    add(
        "IncreasedLife8",
        name="Robust",
        generation_type="prefix",
        group="TradeLife",
        req_level=80,
        text=life_text,
        stat_id="base_maximum_life",
        lo=130,
        hi=139,
    )
    add(
        "LifeFillerT2",
        name="LifeFillerT2",
        generation_type="prefix",
        group="TradeLife",
        req_level=65,
        text=life_text,
        stat_id="base_maximum_life",
        lo=2,
        hi=2,
    )

    # Mana prefix family: target T3.
    add(
        "IncreasedMana6",
        name="Aqua",
        generation_type="prefix",
        group="TradeMana",
        req_level=60,
        text=mana_text,
        stat_id="base_maximum_mana",
        lo=150,
        hi=159,
    )
    add(
        "ManaFillerT1",
        name="ManaFillerT1",
        generation_type="prefix",
        group="TradeMana",
        req_level=80,
        text=mana_text,
        stat_id="base_maximum_mana",
        lo=1,
        hi=1,
    )
    add(
        "ManaFillerT2",
        name="ManaFillerT2",
        generation_type="prefix",
        group="TradeMana",
        req_level=70,
        text=mana_text,
        stat_id="base_maximum_mana",
        lo=2,
        hi=2,
    )

    # Fire resistance suffix family: target T1.
    add(
        "FireResist6",
        name="of the Volcano",
        generation_type="suffix",
        group="TradeFireRes",
        req_level=80,
        text=fire_text,
        stat_id="base_fire_damage_resistance_%",
        lo=31,
        hi=35,
    )
    add(
        "FireFillerT2",
        name="FireFillerT2",
        generation_type="suffix",
        group="TradeFireRes",
        req_level=60,
        text=fire_text,
        stat_id="base_fire_damage_resistance_%",
        lo=2,
        hi=2,
    )

    # Cold resistance suffix family: target T4.
    add(
        "ColdResist6",
        name="of the Polar Bear",
        generation_type="suffix",
        group="TradeColdRes",
        req_level=20,
        text=cold_text,
        stat_id="base_cold_damage_resistance_%",
        lo=31,
        hi=35,
    )
    for tier, (req_level, value) in enumerate([(80, 1), (60, 2), (40, 3)], start=1):
        add(
            f"ColdFillerT{tier}",
            name=f"ColdFillerT{tier}",
            generation_type="suffix",
            group="TradeColdRes",
            req_level=req_level,
            text=cold_text,
            stat_id="base_cold_damage_resistance_%",
            lo=value,
            hi=value,
        )

    # Strength suffix family: target T5.
    add(
        "Strength5",
        name="of the Gorilla",
        generation_type="suffix",
        group="TradeStrength",
        req_level=1,
        text=strength_text,
        stat_id="additional_strength",
        lo=15,
        hi=18,
    )
    for tier, (req_level, value) in enumerate(
        [(80, 1), (60, 2), (40, 3), (20, 4)], start=1
    ):
        add(
            f"StrengthFillerT{tier}",
            name=f"StrengthFillerT{tier}",
            generation_type="suffix",
            group="TradeStrength",
            req_level=req_level,
            text=strength_text,
            stat_id="additional_strength",
            lo=value,
            hi=value,
        )

    movement_text = "20(20-30)% increased [Movement Speed|Movement Speed]"
    mods["MovementSpeed1"] = _mod(
        "MovementSpeed1",
        name="of the Cheetah",
        generation_type="suffix",
        group="MovementSpeed",
        required_level=1,
        text=movement_text,
        stat_id="base_movement_velocity_+%",
        lo=20,
        hi=30,
        spawn_weights=[{"tag": "default", "weight": 0}, {"tag": "dex_armour", "weight": 1}],
    )
    mods["MovementSpeed1"]["type"] = "MovementSpeed"

    base_items = {
        "Metadata/Items/Rings/GoldRing1": {
            "domain": "item",
            "drop_level": 5,
            "implicits": ["ImplicitTest1"],
            "inventory_height": 1,
            "inventory_width": 1,
            "inherits_from": "Metadata/Items/Rings/AbstractRing",
            "item_class": "Ring",
            "name": "Gold Ring",
            "properties": {"armour": None, "description": None},
            "release_state": "released",
            "tags": ["ring", "default"],
            "requirements": None,
        },
        "Metadata/Items/Armours/Boots/Boots1": {
            "domain": "item",
            "drop_level": 1,
            "implicits": [],
            "inventory_height": 2,
            "inventory_width": 2,
            "inherits_from": "Metadata/Items/Armours/Boots/AbstractBoots",
            "item_class": "Boots",
            "name": "Rawhide Boots",
            "properties": {"armour": None, "description": None},
            "release_state": "released",
            "tags": ["dex_armour", "ezomyte_basetype", "boots", "armour", "default"],
            "requirements": None,
        },
    }
    mods_by_base = {
        "Rings": {
            "ring,default": {
                "bases": ["Metadata/Items/Rings/GoldRing1"],
                "mods": {
                    "prefix": {
                        "TradeRarity": {
                            mod_id: req
                            for mod_id, req in pools["prefix"].items()
                            if mods[mod_id]["type"] == "TradeRarity"
                        },
                        "TradeLife": {
                            mod_id: req
                            for mod_id, req in pools["prefix"].items()
                            if mods[mod_id]["type"] == "TradeLife"
                        },
                        "TradeMana": {
                            mod_id: req
                            for mod_id, req in pools["prefix"].items()
                            if mods[mod_id]["type"] == "TradeMana"
                        },
                    },
                    "suffix": {
                        "TradeFireRes": {
                            mod_id: req
                            for mod_id, req in pools["suffix"].items()
                            if mods[mod_id]["type"] == "TradeFireRes"
                        },
                        "TradeColdRes": {
                            mod_id: req
                            for mod_id, req in pools["suffix"].items()
                            if mods[mod_id]["type"] == "TradeColdRes"
                        },
                        "TradeStrength": {
                            mod_id: req
                            for mod_id, req in pools["suffix"].items()
                            if mods[mod_id]["type"] == "TradeStrength"
                        },
                    },
                },
                "conditional_mods": None,
            }
        },
        "Boots": {
            "dex_armour,ezomyte_basetype,boots,armour,default": {
                "bases": ["Metadata/Items/Armours/Boots/Boots1"],
                "mods": {
                    "prefix": {},
                    "suffix": {"MovementSpeed": {"MovementSpeed1": 1}},
                },
                "conditional_mods": None,
            }
        },
    }
    return mods, base_items, mods_by_base


def _write_trade_kernel(paths) -> None:
    mods, base_items, mods_by_base = _trade_mods()
    payload = {
        "item_classes.json": {
            "Ring": {
                "name": "Rings",
                "category": "[Jewellery]",
                "category_id": "Jewellery",
                "influence_tags": None,
            },
            "Boots": {
                "name": "Boots",
                "category": "[Armour]",
                "category_id": "Armour",
                "influence_tags": None,
            },
        },
        "base_items.json": base_items,
        "mods.json": mods,
        "mods_by_base.json": mods_by_base,
        "uniques.json": {},
        "skill_gems.json": {},
        "keywords.json": {},
    }
    paths.raw_repoe.mkdir(parents=True, exist_ok=True)
    for name, data in payload.items():
        (paths.raw_repoe / name).write_text(json.dumps(data), encoding="utf-8")
    files = {
        name: FileRecord(url=f"https://example.invalid/{name}", sha256="0" * 64, bytes=1)
        for name in DEFAULT_FILES
    }
    manifest = Manifest(
        source="repoe",
        repo="repoe-fork/poe2",
        ref="master",
        version="9.9.9",
        fetched_at="2026-01-01T00:00:00Z",
        files=files,
    )
    paths.manifest.write_text(json.dumps(manifest.to_json()), encoding="utf-8")


@pytest.fixture
def trade_conn(tmp_path):
    paths = resolve_paths(tmp_path)
    _write_trade_kernel(paths)
    build_database(paths)
    conn = connect(paths)
    yield conn
    conn.close()


EN_TEXT = (FIXTURES / "rare_ring_plain_en.txt").read_text(encoding="utf-8")
TR_TEXT = (FIXTURES / "rare_ring_plain_tr.txt").read_text(encoding="utf-8")


def test_exact_mode_keeps_all_rolls_with_90_percent_minimums(trade_conn) -> None:
    result = generate_trade_query(trade_conn, EN_TEXT, mode="exact", locale="en")

    assert result["mode"] == "exact"
    assert result["locale"] == "en"
    assert result["input_locale"] == "en"
    assert result["base_type"] == "Gold Ring"
    assert result["base_resolved"] is True
    assert result["item_class"] == "Rings"
    assert result["min_item_level"] == 80
    assert result["dropped_mods"] == []

    by_stat = {item["stat_id"]: item for item in result["filters"]}
    assert set(by_stat) == {
        "base_item_found_rarity_+%",
        "base_maximum_life",
        "base_maximum_mana",
        "base_fire_damage_resistance_%",
        "base_cold_damage_resistance_%",
        "additional_strength",
    }
    assert by_stat["base_item_found_rarity_+%"]["min_value"] == 10
    assert by_stat["base_item_found_rarity_+%"]["tier"] == 2
    assert by_stat["base_maximum_life"]["min_value"] == 117
    assert by_stat["base_maximum_life"]["tier"] == 1
    assert by_stat["base_maximum_mana"]["min_value"] == 135
    assert by_stat["base_maximum_mana"]["tier"] == 3
    assert by_stat["base_fire_damage_resistance_%"]["min_value"] == 30
    assert by_stat["base_fire_damage_resistance_%"]["tier"] == 1
    assert by_stat["base_cold_damage_resistance_%"]["min_value"] == 29
    assert by_stat["base_cold_damage_resistance_%"]["tier"] == 4
    assert by_stat["additional_strength"]["min_value"] == 15
    assert by_stat["additional_strength"]["tier"] == 5

    life = by_stat["base_maximum_life"]
    assert life["label"] == "+130 to maximum Life"
    assert life["mod_id"] == "IncreasedLife8"
    assert life["category"] == "explicit"
    assert life["current_value"] == 130
    assert life["source_tier"] == 1
    assert "exact" in result["summary_text"]
    assert "Filters (6)" in result["summary_text"]


def test_upgrade_mode_lowers_tier_and_raises_values(trade_conn) -> None:
    result = generate_trade_query(trade_conn, EN_TEXT, mode="upgrade", locale="tr")

    assert result["mode"] == "upgrade"
    assert result["locale"] == "tr"
    assert result["dropped_mods"] == []

    by_stat = {item["stat_id"]: item for item in result["filters"]}
    # Tier 1 can never be pushed below 1 in upgrade mode.
    assert by_stat["base_maximum_life"]["tier"] == 1
    assert by_stat["base_maximum_life"]["min_value"] == int(130 * 1.1)
    assert by_stat["base_item_found_rarity_+%"]["tier"] == 1
    assert by_stat["base_item_found_rarity_+%"]["min_value"] == int(12 * 1.1)
    assert by_stat["base_maximum_mana"]["tier"] == 2
    assert by_stat["base_maximum_mana"]["min_value"] == int(150 * 1.1)
    assert by_stat["base_fire_damage_resistance_%"]["tier"] == 1
    assert by_stat["base_fire_damage_resistance_%"]["min_value"] == int(34 * 1.1)
    assert by_stat["base_cold_damage_resistance_%"]["tier"] == 3
    assert by_stat["base_cold_damage_resistance_%"]["min_value"] == int(33 * 1.1)
    assert by_stat["additional_strength"]["tier"] == 4
    assert by_stat["additional_strength"]["min_value"] == int(17 * 1.1)
    assert "yükseltme" in result["summary_text"]


def test_similar_mode_turkish_drops_t4_and_t5_with_reasons(trade_conn) -> None:
    result = generate_trade_query(trade_conn, TR_TEXT, mode="similar", locale="tr")

    assert result["mode"] == "similar"
    assert result["locale"] == "tr"
    assert result["input_locale"] == "tr"
    assert result["base_type"] == "Gold Ring"
    assert result["item_class"] == "Rings"
    assert result["min_item_level"] == 80

    by_stat = {item["stat_id"]: item for item in result["filters"]}
    assert set(by_stat) == {
        "base_item_found_rarity_+%",
        "base_maximum_life",
        "base_maximum_mana",
        "base_fire_damage_resistance_%",
    }
    assert by_stat["base_item_found_rarity_+%"]["tier"] == 2
    assert by_stat["base_maximum_life"]["tier"] == 1
    assert by_stat["base_maximum_mana"]["tier"] == 3
    assert by_stat["base_fire_damage_resistance_%"]["tier"] == 1
    assert by_stat["base_maximum_life"]["label"] == "Maksimum cana +130"
    assert by_stat["base_maximum_life"]["min_value"] == 117

    dropped = {item["text"]: item for item in result["dropped_mods"]}
    assert set(dropped) == {
        "Soğuk Direncine %33",
        "Kuvvete +17",
    }
    assert dropped["Soğuk Direncine %33"]["reason"] == "low_tier"
    assert dropped["Soğuk Direncine %33"]["detail"] == "tier=4"
    assert dropped["Soğuk Direncine %33"]["reason_text"] == (
        "Tier 4 veya üzeri dolgu mod (similar modunda elendi)"
    )
    assert dropped["Kuvvete +17"]["reason"] == "low_tier"
    assert dropped["Kuvvete +17"]["detail"] == "tier=5"
    assert "benzer" in result["summary_text"]
    assert "Elenen modlar (2)" in result["summary_text"]
    assert "Tier 4 veya üzeri dolgu mod" in result["summary_text"]


def test_similar_mode_keeps_tierless_implicit_and_drops_t4_explicit(trade_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Implicit Test\n"
        "Gold Ring\n"
        "--------\n"
        "Item Level: 80\n"
        "--------\n"
        "{ Implicit Modifier }\n"
        "2(1-2) to something\n"
        "--------\n"
        '{ Prefix Modifier "RarityFillerT4" (Tier: 4) }\n'
        "4(4-4)% increased Rarity of Items found\n"
    )
    result = generate_trade_query(trade_conn, text, mode="similar", locale="en")

    assert len(result["filters"]) == 1
    implicit = result["filters"][0]
    assert implicit["stat_id"] == "implicit_stat"
    assert implicit["label"] == "2 to something"
    assert implicit["category"] == "implicit"
    assert implicit["tier"] is None
    assert implicit["min_value"] == 1
    assert implicit["mod_id"] == "ImplicitTest1"

    assert len(result["dropped_mods"]) == 1
    assert result["dropped_mods"][0]["reason"] == "low_tier"
    assert result["dropped_mods"][0]["detail"] == "tier=4"
    assert "implicit/no tier" in result["summary_text"]


def test_unresolved_base_reports_empty_filters_and_reasons(trade_conn) -> None:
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
    result = generate_trade_query(trade_conn, text, mode="similar", locale="en")

    assert result["base_type"] == "Nonexistent Base"
    assert result["base_resolved"] is False
    assert result["filters"] == []
    assert result["dropped_mods"][0]["reason"] == "unmatched_mod"
    assert result["dropped_mods"][0]["detail"] == "base_not_resolved"
    assert "No applicable filters" in result["summary_text"]
    assert "not resolved" in result["summary_text"]


def test_invalid_mode_and_locale_raise(trade_conn) -> None:
    with pytest.raises(ValueError, match="Unsupported trade mode"):
        generate_trade_query(trade_conn, EN_TEXT, mode="cheap")
    with pytest.raises(ValueError, match="Unsupported explain locale"):
        generate_trade_query(trade_conn, EN_TEXT, locale="de")


def test_trade_query_notes_disclaim_official_hashes_and_prices(trade_conn) -> None:
    result = generate_trade_query(trade_conn, EN_TEXT, mode="similar", locale="en")
    notes = " ".join(result["notes"])
    assert "RePoE stat identifier" in notes
    assert "does not produce prices, DPS or drop rates" in notes


def test_evaluate_merchant_value_high_value_item(trade_conn) -> None:
    result = evaluate_merchant_value(trade_conn, EN_TEXT, locale="en")

    assert result["base_type"] == "Gold Ring"
    assert result["item_class"] == "Rings"
    assert result["item_level"] == 80
    assert result["rarity"] == "Rare"
    assert result["score"] == 100
    assert result["verdict"] == "high_value_item"
    assert result["score_breakdown"]["mod_quality"] == 85
    assert result["score_breakdown"]["synergy"] == 30
    assert result["score_breakdown"]["t1_t2_mods"] == 3
    assert [entry["id"] for entry in result["matched_synergies"]] == [
        "jewellery_primary",
        "jewellery_secondary",
    ]
    assert all(entry["points"] == 15 for entry in result["matched_synergies"])
    assert result["open_affixes"] == {"open_prefixes": 0, "open_suffixes": 0}
    assert result["craft_hint"] is None
    assert "Score: 100/100" in result["summary_text"]
    assert "high_value_item" in result["summary_text"]
    assert any("does not produce live market prices" in note for note in result["notes"])


def test_evaluate_merchant_value_merchant_tab_list(trade_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Merchant Test\n"
        "Gold Ring\n"
        "--------\n"
        "Item Level: 80\n"
        "--------\n"
        '{ Prefix Modifier "Opulent" (Tier: 2) }\n'
        "12(10-15)% increased Rarity of Items found\n"
        '{ Prefix Modifier "Aqua" (Tier: 3) }\n'
        "150(150-159) to maximum Mana\n"
        "--------\n"
        '{ Suffix Modifier "of the Volcano" (Tier: 1) }\n'
        "34(31-35)% to Fire Resistance\n"
    )
    result = evaluate_merchant_value(trade_conn, text, locale="en")

    assert result["score"] == 70
    assert result["score_breakdown"]["mod_quality"] == 55
    assert result["score_breakdown"]["synergy"] == 15
    assert result["verdict"] == "merchant_tab_list"
    assert [entry["id"] for entry in result["matched_synergies"]] == ["jewellery_secondary"]
    assert result["open_affixes"] == {"open_prefixes": 1, "open_suffixes": 2}
    assert result["craft_hint"] is not None
    assert "1 prefix and 2 suffix open" in result["craft_hint"]
    assert "Essence" in result["craft_hint"]
    assert "Omen" in result["craft_hint"]
    assert "Craft hint:" in result["summary_text"]


def test_evaluate_merchant_value_niche_craft_base(trade_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Craft Base\n"
        "Gold Ring\n"
        "--------\n"
        "Item Level: 80\n"
        "--------\n"
        '{ Prefix Modifier "Robust" (Tier: 1) }\n'
        "130(130-139) to maximum Life\n"
        '{ Prefix Modifier "RarityFillerT4" (Tier: 4) }\n'
        "4(4-4)% increased Rarity of Items found\n"
    )
    result = evaluate_merchant_value(trade_conn, text, locale="tr")

    assert result["score"] == 45
    assert result["score_breakdown"]["mod_quality"] == 30
    assert result["score_breakdown"]["synergy"] == 15
    assert result["verdict"] == "niche_craft_base"
    assert result["open_affixes"] == {"open_prefixes": 1, "open_suffixes": 3}
    assert result["craft_hint"] is not None
    assert "1 prefix ve 3 suffix" in result["craft_hint"]
    assert "Craft önerisi:" in result["summary_text"]
    assert "Merchant değer değerlendirmesi" in result["summary_text"]
    assert "niş craft tabanı" in result["summary_text"]
    assert any("canlı piyasa fiyatı" in note for note in result["notes"])


def test_evaluate_merchant_value_vendor_or_salvage(trade_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Vendor Test\n"
        "Gold Ring\n"
        "--------\n"
        "Item Level: 80\n"
        "--------\n"
        '{ Prefix Modifier "RarityFillerT4" (Tier: 4) }\n'
        "4(4-4)% increased Rarity of Items found\n"
        '{ Suffix Modifier "StrengthFillerT4" (Tier: 4) }\n'
        "4(4-4) to Strength\n"
    )
    result = evaluate_merchant_value(trade_conn, text, locale="en")

    assert result["score"] == 25
    assert result["score_breakdown"]["mod_quality"] == 10
    assert result["score_breakdown"]["synergy"] == 15
    assert result["verdict"] == "vendor_or_salvage"
    assert result["open_affixes"] == {"open_prefixes": 2, "open_suffixes": 2}
    assert result["craft_hint"] is None
    assert "Craft hint: none" in result["summary_text"]
    assert "vendor_or_salvage" in result["summary_text"]


def test_evaluate_merchant_value_non_rare_does_not_report_open_affixes(trade_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Magic\n"
        "Magic Test Ring\n"
        "Gold Ring\n"
        "--------\n"
        "Item Level: 80\n"
        "--------\n"
        "130(130-139) to maximum Life\n"
    )
    result = evaluate_merchant_value(trade_conn, text, locale="en")
    assert result["open_affixes"] is None
    assert result["craft_hint"] is None
    assert "only calculated for Rare items" in result["summary_text"]


def test_evaluate_merchant_value_invalid_locale_raises(trade_conn) -> None:
    with pytest.raises(ValueError, match="Unsupported explain locale"):
        evaluate_merchant_value(trade_conn, EN_TEXT, locale="de")


STRENGTH_SUFFIX_RING = (
    "Item Class: Rings\n"
    "Rarity: Rare\n"
    "Craft Test\n"
    "Gold Ring\n"
    "--------\n"
    "Item Level: 80\n"
    "--------\n"
    '{ Suffix Modifier "StrengthFillerT4" (Tier: 4) }\n'
    "4(4-4) to Strength\n"
)

LIFE_PREFIX_RING = (
    "Item Class: Rings\n"
    "Rarity: Rare\n"
    "Life Test\n"
    "Gold Ring\n"
    "--------\n"
    "Item Level: 80\n"
    "--------\n"
    '{ Prefix Modifier "Robust" (Tier: 1) }\n'
    "130(130-139) to maximum Life\n"
)


def _rare_ring_no_mods(item_level: int = 80) -> str:
    return (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Empty Test\n"
        "Gold Ring\n"
        "--------\n"
        f"Item Level: {item_level}\n"
        "--------\n"
    )


def _rare_boots_no_mods(item_level: int = 40) -> str:
    return (
        "Item Class: Boots\n"
        "Rarity: Rare\n"
        "Boot Test\n"
        "Rawhide Boots\n"
        "--------\n"
        f"Item Level: {item_level}\n"
        "--------\n"
    )


def _mutate_trade_db(conn, sql: str, params: tuple = ()) -> None:
    db_path = conn.execute("PRAGMA database_list").fetchone()[2]
    writer = sqlite3.connect(db_path)
    try:
        writer.execute(sql, params)
        writer.commit()
    finally:
        writer.close()


def test_suggest_crafting_path_turkish_target_uses_weights_and_side_omens(trade_conn) -> None:
    _mutate_trade_db(
        trade_conn,
        "UPDATE mod_spawn_weights SET weight = 5 WHERE mod_id = 'IncreasedLife8' AND tag = 'ring'",
    )
    _mutate_trade_db(
        trade_conn,
        "UPDATE mod_spawn_weights SET weight = 3 WHERE mod_id = 'LifeFillerT2' AND tag = 'ring'",
    )
    result = suggest_crafting_path(
        trade_conn, STRENGTH_SUFFIX_RING, target_stat="can", locale="tr"
    )

    assert result["locale"] == "tr"
    assert result["base_type"] == "Gold Ring"
    assert result["item_level"] == 80
    assert result["open_affixes"] == {"open_prefixes": 3, "open_suffixes": 2}
    assert result["probability_available"] is True
    assert result["probability_unavailable_reason"] is None
    assert result["target_resolved"] is True
    assert result["target_resolution"]["matched_phrase"] == "maximum life"
    assert result["pool_summary"]["blocked_mod_groups"] == ["TradeStrength"]
    assert result["pool_summary"]["prefix_weight"] == 16
    assert result["pool_summary"]["suffix_weight"] == 6
    assert result["pool_summary"]["open_pool_weight"] == 22
    assert result["pool_summary"]["target_weight"] == 8
    assert result["pool_summary"]["open_prefix_pool_mods"] == 10
    assert result["pool_summary"]["open_suffix_pool_mods"] == 6

    normal = result["probabilities"]["normal_exalted"]
    assert normal["chance_percent"] == pytest.approx(8 / 22 * 100, rel=1e-6)
    assert normal["expected_attempts"] == pytest.approx(2.75, rel=1e-6)
    assert normal["target_weight"] == 8
    assert normal["pool_weight"] == 22

    prefix = result["probabilities"]["prefix_omen"]
    assert prefix["available"] is True
    assert prefix["chance_percent"] == pytest.approx(50.0)
    assert prefix["expected_attempts"] == pytest.approx(2.0)
    assert prefix["pool_weight"] == 16

    suffix = result["probabilities"]["suffix_omen"]
    assert suffix["available"] is False
    assert suffix["chance_percent"] == 0.0
    assert suffix["expected_attempts"] is None
    assert suffix["pool_weight"] == 6

    actions = " ".join(result["recommended_actions"])
    assert "Exalted Orb" in actions
    assert "Sinistral Exaltation" in actions
    assert "Dextral Exaltation" in actions
    assert "Craft yolu değerlendirmesi" in result["summary_text"]
    assert "Normal Exalted Orb" in result["summary_text"]
    assert any("0/1" in note and "RePoE" in note for note in result["notes"])


def test_suggest_crafting_path_english_target_and_side_pool_probability(trade_conn) -> None:
    result = suggest_crafting_path(
        trade_conn, STRENGTH_SUFFIX_RING, target_stat="fire resistance", locale="en"
    )

    assert result["probability_available"] is True
    assert result["target_resolved"] is True
    assert result["target_resolution"]["matched_phrase"] == "Fire Resistance"
    assert result["pool_summary"]["open_pool_weight"] == 16
    assert result["pool_summary"]["target_weight"] == 2
    assert result["pool_summary"]["prefix_weight"] == 10
    assert result["pool_summary"]["suffix_weight"] == 6

    normal = result["probabilities"]["normal_exalted"]
    assert normal["chance_percent"] == pytest.approx(12.5)
    assert normal["expected_attempts"] == pytest.approx(8.0)
    prefix = result["probabilities"]["prefix_omen"]
    assert prefix["available"] is False
    assert prefix["reason"] == "target_not_in_prefix_pool"
    suffix = result["probabilities"]["suffix_omen"]
    assert suffix["available"] is True
    assert suffix["chance_percent"] == pytest.approx(2 / 6 * 100, rel=1e-6)
    assert suffix["expected_attempts"] == pytest.approx(3.0)
    assert suffix["pool_weight"] == 6
    assert "fire resistance" in result["summary_text"]
    assert "Normal Exalted Orb chance" in result["summary_text"]


def test_suggest_crafting_path_turkish_movement_speed_resolves_on_boots(trade_conn) -> None:
    result = suggest_crafting_path(
        trade_conn, _rare_boots_no_mods(), target_stat="hareket hızı", locale="tr"
    )

    assert result["base_type"] == "Rawhide Boots"
    assert result["open_affixes"] == {"open_prefixes": 3, "open_suffixes": 3}
    assert result["target_resolved"] is True
    assert result["target_resolution"]["matched_phrase"] == "Movement Speed"
    assert result["probability_available"] is True
    assert result["pool_summary"]["target_weight"] == 1
    assert result["pool_summary"]["prefix_weight"] == 0
    assert result["pool_summary"]["suffix_weight"] == 1
    normal = result["probabilities"]["normal_exalted"]
    assert normal["chance_percent"] == pytest.approx(100.0)
    assert normal["expected_attempts"] == pytest.approx(1.0)
    assert result["probabilities"]["prefix_omen"]["available"] is False
    assert result["probabilities"]["prefix_omen"]["reason"] == "prefix_pool_weight_zero"
    assert result["probabilities"]["suffix_omen"]["available"] is True


def test_suggest_crafting_path_without_target_lists_top_t1_t2_families(trade_conn) -> None:
    result = suggest_crafting_path(trade_conn, _rare_ring_no_mods(), locale="en")

    assert result["target_resolved"] is False
    assert result["probability_available"] is False
    assert result["probability_unavailable_reason"] == "target_stat_not_provided"
    assert result["probabilities"] == {}
    families = result["pool_summary"]["top_t1_t2_families"]
    assert {entry["mod_group"] for entry in families} == {
        "TradeRarity",
        "TradeLife",
        "TradeMana",
        "TradeFireRes",
        "TradeColdRes",
        "TradeStrength",
    }
    assert all(entry["tier"] <= 2 for entry in families)
    assert all(entry["generation_type"] in ("prefix", "suffix") for entry in families)
    assert "T1–T2 families" in result["summary_text"]
    assert any("target_stat" in action for action in result["recommended_actions"])


def test_suggest_crafting_path_full_item_reports_no_open_affixes(trade_conn) -> None:
    result = suggest_crafting_path(trade_conn, EN_TEXT, target_stat="life", locale="tr")

    assert result["open_affixes"] == {"open_prefixes": 0, "open_suffixes": 0}
    assert result["probability_available"] is False
    assert result["probability_unavailable_reason"] == "no_open_affixes"
    assert result["probabilities"] == {}
    actions = " ".join(result["recommended_actions"])
    assert "yeni mod eklenemez" in actions
    assert "Omen of Whittling" in actions
    assert "Chaos Orb" in actions
    assert "Annulment" in actions
    assert "açık prefix/suffix yuvası yok" in result["summary_text"].lower()


def test_suggest_crafting_path_target_blocked_by_existing_group(trade_conn) -> None:
    result = suggest_crafting_path(trade_conn, LIFE_PREFIX_RING, target_stat="can", locale="en")

    assert result["open_affixes"] == {"open_prefixes": 2, "open_suffixes": 3}
    assert result["target_resolved"] is False
    assert result["target_resolution"]["reason"] == "target_blocked_by_existing_mod_group"
    assert result["target_resolution"]["blocked_groups"] == ["TradeLife"]
    assert result["probability_available"] is False
    assert result["probability_unavailable_reason"] == "target_blocked_by_existing_mod_group"
    assert "already on the item" in " ".join(result["recommended_actions"])


def test_suggest_crafting_path_target_above_item_level(trade_conn) -> None:
    result = suggest_crafting_path(
        trade_conn, _rare_ring_no_mods(item_level=10), target_stat="life", locale="en"
    )

    assert result["target_resolved"] is False
    assert result["target_resolution"]["reason"] == "target_above_item_level"
    assert result["target_resolution"]["above_item_level_required"] == 65
    assert result["probability_available"] is False
    assert result["probability_unavailable_reason"] == "target_above_item_level"
    assert result["probabilities"] == {}


def test_suggest_crafting_path_missing_weights_disables_probability(trade_conn) -> None:
    _mutate_trade_db(trade_conn, "DELETE FROM mod_spawn_weights WHERE mod_id = 'FireResist6'")
    result = suggest_crafting_path(
        trade_conn, _rare_ring_no_mods(), target_stat="life", locale="en"
    )

    assert result["target_resolved"] is True
    assert result["probability_available"] is False
    assert result["probability_unavailable_reason"] == "spawn_weights_missing"
    assert result["probabilities"] == {}
    assert result["pool_summary"]["missing_weight_mod_ids"] == ["FireResist6"]
    assert result["pool_summary"]["weights_available"] is False
    assert "spawn weight" in " ".join(result["recommended_actions"])


def test_suggest_crafting_path_unresolved_base_and_non_rare(trade_conn) -> None:
    unresolved = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Lost Ring\n"
        "Nonexistent Base\n"
        "--------\n"
        "Item Level: 80\n"
        "--------\n"
    )
    result = suggest_crafting_path(trade_conn, unresolved, target_stat="life", locale="en")
    assert result["base_resolved"] is False
    assert result["probability_available"] is False
    assert result["probability_unavailable_reason"] == "base_not_resolved"
    assert result["probabilities"] == {}
    assert "not resolved" in " ".join(result["recommended_actions"])

    magic = (
        "Item Class: Rings\n"
        "Rarity: Magic\n"
        "Magic Gold Ring\n"
        "--------\n"
        "Item Level: 80\n"
        "--------\n"
        "130(130-139) to maximum Life\n"
    )
    non_rare = suggest_crafting_path(trade_conn, magic, target_stat="life", locale="en")
    assert non_rare["open_affixes"] is None
    assert non_rare["probability_available"] is False
    assert non_rare["probability_unavailable_reason"] == "not_rare"
    assert "Rare" in " ".join(non_rare["recommended_actions"])


def test_suggest_crafting_path_invalid_locale_raises(trade_conn) -> None:
    with pytest.raises(ValueError, match="Unsupported explain locale"):
        suggest_crafting_path(trade_conn, STRENGTH_SUFFIX_RING, locale="de")
