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
        assert query.get("source", "curated") in ("curated", "template")
    assert len(gold["retrieval"]) >= 100
    assert sum(1 for row in gold["retrieval"] if row.get("source", "curated") == "curated") >= 90
    assert any(case["kind"] == "boss_not_found" for case in gold["abstention"])
    assert any(case["kind"] == "boss_missing_explicit" for case in gold["abstention"])


def test_glossary_suffix_expansion_for_short_nouns() -> None:
    expansion = expand_query("Rünler ne işe yarar?")
    assert any(match["en"].lower() == "rune" for match in expansion["matches"])
    trading = expand_query("Ticaret nasıl yapılır?")
    assert any(match["en"].lower() == "trading" for match in trading["matches"])


def test_search_query_normalization_strips_game_title_boilerplate() -> None:
    from exile_mentor.knowledge.retrieval import normalize_search_query

    assert normalize_search_query("What should I know about Gem in Path of Exile 2?") == "Gem"
    assert (
        normalize_search_query("Path of Exile 2'de Equipment hakkında ne bilmeliyim?")
        == "Equipment"
    )
    assert (
        normalize_search_query("How does Energy Shield recharge work?")
        == "Energy Shield recharge work"
    )
    assert normalize_search_query("Atziri's Temple nerede?") == "Atziri's Temple"
    # Do not strip when the query is only the game/product name.
    assert normalize_search_query("Path of Exile 2") == "Path of Exile 2"
    assert normalize_search_query("poe2") == "poe2"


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


def test_answer_gold_sets_are_well_formed() -> None:
    from exile_mentor.eval_answers import DIMENSIONS, load_answer_gold

    cases, calibration = load_answer_gold(resolve_gold_dir())
    assert len(cases) >= 50
    assert len(calibration) >= 12
    assert len({row["id"] for row in cases}) == len(cases)
    assert len({row["id"] for row in calibration}) == len(calibration)
    categories = {row["category"] for row in cases}
    assert {
        "item",
        "boss",
        "boss_missing",
        "mechanics",
        "unknown_boss",
        "unknown_item",
        "unknown_currency",
        "out_of_scope_price",
        "out_of_scope_dps",
        "out_of_scope_drop_rate",
        "poe1_trap",
    } <= categories
    for case in cases:
        assert case["question"].strip()
        assert case["lang"] in ("en", "tr")
        assert case.get("tool_calls")
    for row in calibration:
        assert set(row["expected"]) == set(DIMENSIONS)
        assert all(isinstance(value, bool) for value in row["expected"].values())
        assert row["candidate_answer"].strip()


def test_answer_judgement_parsing_and_kappa() -> None:
    from exile_mentor.eval_answers import (
        cohen_kappa,
        extract_json_object,
        judge_prompt,
        parse_judgement,
        student_prompt,
    )

    payload = parse_judgement(
        '```json\n{"case_id":"x","grounded":true,"limitation_handling":"false",'
        '"language_ok":true,"unsupported_claims":["invented number"],"reason":"ok"}\n```',
        "x",
    )
    assert payload["grounded"] is True
    assert payload["limitation_handling"] is False
    assert payload["language_ok"] is True
    assert payload["unsupported_claims"] == ["invented number"]
    assert "parse_error" not in payload
    invalid = parse_judgement("not json at all", "y")
    assert invalid["parse_error"]
    assert extract_json_object("prefix {\"a\": 1} suffix") == {"a": 1}

    kappa = cohen_kappa([(True, True), (True, True), (True, False), (False, False)])
    assert kappa["n"] == 4
    assert kappa["agreement"] == 0.75
    assert kappa["kappa"] is not None
    assert cohen_kappa([])["kappa"] is None

    case = {"id": "c1", "lang": "tr", "question": "Soru?"}
    student = student_prompt(case, {"tool_outputs": []})
    assert "SERVER INSTRUCTIONS" in student and "Turkish" in student
    judge = judge_prompt("c1", "tr", "Soru?", {"tool_outputs": []}, "Cevap")
    assert "SERVER INSTRUCTIONS" in judge and "limitation_handling" in judge


def test_call_opencode_sends_prompt_on_stdin(monkeypatch, tmp_path) -> None:
    from exile_mentor import eval_answers

    captured: dict = {}

    class FakeProc:
        returncode = 0
        stderr = ""
        stdout = (
            '{"type":"step_start","sessionID":"ses_test"}\n'
            '{"type":"text","part":{"text":"OK"}}\n'
            '{"type":"step_finish","part":{"cost":0,"tokens":{"input":1,"output":1}}}\n'
        )

    def fake_run(cmd, **kwargs):  # noqa: ANN001
        captured["cmd"] = cmd
        captured["kwargs"] = kwargs
        return FakeProc()

    monkeypatch.setattr(eval_answers.subprocess, "run", fake_run)
    prompt = "LONG PROMPT " * 5000
    response = eval_answers.call_opencode("opencode-cli", "model-x", prompt, cwd=tmp_path)
    assert response["text"] == "OK"
    assert response["error"] is None
    assert captured["kwargs"]["input"] == prompt
    assert prompt not in " ".join(captured["cmd"])


def test_answer_sensitivity_summary_keeps_primary_consensus() -> None:
    from exile_mentor.eval_answers import _sensitivity_summary

    def verdict(grounded: bool) -> dict:
        return {
            "grounded": grounded,
            "limitation_handling": True,
            "language_ok": True,
        }

    rows = [
        {
            "student_model": "student-a",
            "case_id": "both-pass",
            "category": "item",
            "verdicts": {"j1": verdict(True), "j2": verdict(True), "j3": verdict(True)},
            "consensus": {"all_pass": True},
        },
        {
            "student_model": "student-a",
            "case_id": "primary-only",
            "category": "item",
            "verdicts": {"j1": verdict(True), "j2": verdict(True), "j3": verdict(False)},
            "consensus": {"all_pass": True},
        },
        {
            "student_model": "student-a",
            "case_id": "sensitivity-only",
            "category": "boss",
            "verdicts": {"j1": verdict(False), "j2": verdict(True), "j3": verdict(True)},
            "consensus": {"all_pass": False},
        },
    ]
    summary = _sensitivity_summary(rows, ["student-a"], ["j3"])
    judge = summary["per_judge"]["j3"]
    assert judge["per_student"]["student-a"]["all_pass"]["value"] == pytest.approx(2 / 3, abs=1e-3)
    counts = judge["vs_primary_consensus"]["counts"]
    assert counts == {"both_pass": 1, "primary_only": 1, "sensitivity_only": 1, "both_fail": 0}
    assert judge["vs_primary_consensus"]["disagreement_count"] == 2
    assert summary["strict_all_judges_pass"]["student-a"]["value"] == pytest.approx(
        1 / 3, abs=1e-3
    )
    assert _sensitivity_summary(rows, ["student-a"], [])["judges"] == []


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
