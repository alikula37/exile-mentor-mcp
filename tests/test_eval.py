from __future__ import annotations

import pytest

from exile_mentor.eval import (
    bootstrap_mean_interval,
    load_gold,
    ndcg_at_k,
    resolve_gold_dir,
    wilson_interval,
)
from exile_mentor.knowledge.bosses import _derived_advice, parse_resistances
from exile_mentor.knowledge.glossary import expand_query
from exile_mentor.parser import parse_item_text
from exile_mentor.parser.enrich import enrich_item


def test_ndcg_at_k_bounds_and_known_values() -> None:
    assert ndcg_at_k([1], 1, k=5) == pytest.approx(1.0)
    assert ndcg_at_k([3], 1, k=5) == pytest.approx(0.5)
    assert ndcg_at_k([], 1, k=5) == 0.0
    assert ndcg_at_k([1, 2], 2, k=5) == pytest.approx(1.0)
    # An expected page can only contribute once; duplicate chunks cannot inflate nDCG.
    assert 0.0 <= ndcg_at_k([1, 2], 1, k=5) <= 1.0
    assert ndcg_at_k([1], 1, k=5) <= 1.0


def test_wilson_interval_bounds() -> None:
    interval = wilson_interval(8, 10)
    assert interval["value"] == 0.8
    assert interval["successes"] == 8 and interval["n"] == 10
    assert 0.0 <= interval["low"] < interval["value"] < interval["high"] <= 1.0
    empty = wilson_interval(0, 0)
    assert empty["value"] is None and empty["n"] == 0


def test_bootstrap_mean_interval_is_deterministic_and_bounded() -> None:
    values = [0.0, 0.5, 1.0, 1.0, 0.25]
    first = bootstrap_mean_interval(values, resamples=500, seed=7)
    second = bootstrap_mean_interval(values, resamples=500, seed=7)
    assert first == second
    assert first["n"] == len(values)
    assert first["low"] <= first["value"] <= first["high"]


def test_gold_sets_are_well_formed() -> None:
    gold_dir = resolve_gold_dir()
    gold = load_gold(gold_dir)
    assert len(gold["items"]) >= 10
    assert len(gold["bosses"]) >= 15
    assert len(gold["retrieval"]) >= 40
    assert len(gold["abstention"]) >= 8
    for suite, rows in gold.items():
        ids = [row["id"] for row in rows]
        assert len(ids) == len(set(ids)), f"duplicate ids in {suite}"
    for item in gold["items"]:
        expected = item["expected"]
        assert expected["item_class"] and expected["rarity"] and expected["name"]
        indexes = [line["index"] for line in expected["lines"]]
        assert indexes == list(range(len(indexes)))
    for boss in gold["bosses"]:
        assert set(boss["expected"]) == {
            "damage_types",
            "locations",
            "resistances",
            "phases",
        }
    for query in gold["retrieval"]:
        assert query["query"].strip()
        assert query["expected_titles"]
        assert query["lang"] in ("en", "tr", "mixed")
    assert any(case["kind"] == "boss_not_found" for case in gold["abstention"])
    assert any(case["kind"] == "boss_missing_explicit" for case in gold["abstention"])


def test_glossary_suffix_expansion_for_short_nouns() -> None:
    expansion = expand_query("Rünler ne işe yarar?")
    assert any(match["en"].lower() == "rune" for match in expansion["matches"])


def test_rare_unknown_base_is_not_fuzzily_resolved(synthetic_conn) -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Test Rare Ring\n"
        "Mysterious Iron Ring\n"
        "--------\n"
        "Item Level: 20\n"
        "--------\n"
        "15 to maximum Life\n"
    )
    doc = enrich_item(synthetic_conn, parse_item_text(text))
    assert doc["base"] is None
    assert doc["mods"][0]["unmatched_reason"] == "base_not_resolved"
    assert doc["mods"][0]["match"] is None


def test_boss_ice_weakness_alias() -> None:
    parsed = parse_resistances("", "Ice")
    assert parsed == [
        {
            "damage_type": "cold",
            "value": None,
            "kind": "weakness",
            "strength": "normal",
            "context": None,
        }
    ]


def test_derived_advice_deduplicates_damage_types() -> None:
    advice = _derived_advice(
        {
            "damage_types": ["physical"],
            "resistances": [
                {"damage_type": "cold", "kind": "resistance"},
                {"damage_type": "cold", "kind": "resistance", "context": "Citadel"},
            ],
        },
        "en",
    )
    resisted = [item["text"] for item in advice if "resistances" in item["basis"]]
    assert resisted and "cold, cold" not in resisted[0]
