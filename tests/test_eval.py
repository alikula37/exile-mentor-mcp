from __future__ import annotations

import pytest

from exile_mentor.eval import (
    bootstrap_mean_interval,
    graded_ndcg_at_k,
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


def test_graded_ndcg_at_k_values() -> None:
    assert graded_ndcg_at_k([2, 1], [2, 1], k=5) == pytest.approx(1.0)
    assert graded_ndcg_at_k([], [2], k=5) == 0.0
    assert graded_ndcg_at_k([0, 0], [2, 1], k=5) == 0.0
    assert graded_ndcg_at_k([2], [], k=5) == 0.0
    primary_first = graded_ndcg_at_k([2, 0], [2, 1], k=5)
    secondary_first = graded_ndcg_at_k([1, 0], [2, 1], k=5)
    assert 0.0 < secondary_first < primary_first < 1.0
    assert graded_ndcg_at_k([0, 2, 1], [2, 1], k=5) < 1.0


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
        assert query.get("source", "curated") in ("curated", "template", "open_ended")
    assert len(gold["retrieval"]) >= 100
    assert sum(1 for row in gold["retrieval"] if row.get("source", "curated") == "curated") >= 90
    open_ended = [row for row in gold["retrieval"] if row.get("source") == "open_ended"]
    assert len(open_ended) >= 60
    assert {row["lang"] for row in open_ended} == {"en", "tr"}
    assert any(row.get("secondary_titles") for row in open_ended)
    assert any(len(row["expected_titles"]) >= 2 for row in open_ended)
    for row in open_ended:
        assert row.get("query_type")
        assert not set(row["expected_titles"]) & set(row.get("secondary_titles") or [])
        query_cf = row["query"].casefold()
        for title in row["expected_titles"]:
            assert title.casefold() not in query_cf, f"{row['id']} leaks {title!r}"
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
    assert len(cases) >= 300
    assert len(calibration) >= 50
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


def test_answer_error_classification_and_completed_only() -> None:
    from exile_mentor.eval_answers import (
        _error_summary,
        _summarize_student,
        classify_error,
    )

    assert classify_error(None) is None
    assert classify_error("timeout after 180s") == "timeout"
    assert classify_error("exit_code=1; stderr=x") == "process_error"
    assert classify_error("invalid JSON from judge") == "invalid_json"
    assert (
        classify_error("FileNotFoundError: [WinError 206] Dosya adı veya uzantısı çok uzun")
        == "argv_too_long"
    )
    assert classify_error("empty model output (events=0)") == "empty_output"

    pass_verdict = {
        "grounded": True,
        "limitation_handling": True,
        "language_ok": True,
        "parse_error": None,
        "judge_error": None,
    }
    rows = [
        {
            "student_model": "s",
            "case_id": "ok",
            "answer_error": None,
            "verdicts": {"j1": pass_verdict, "j2": pass_verdict},
            "consensus": {"grounded": True, "limitation_handling": True, "language_ok": True, "all_pass": True},
        },
        {
            "student_model": "s",
            "case_id": "timeout",
            "answer_error": "timeout after 180s",
            "answer_error_type": "timeout",
            "answer_duration_s": 360.0,
            "verdicts": {"j1": pass_verdict, "j2": pass_verdict},
            "consensus": {"grounded": False, "limitation_handling": False, "language_ok": False, "all_pass": False},
        },
        {
            "student_model": "s",
            "case_id": "judge_missing",
            "answer_error": None,
            "verdicts": {"j1": {**pass_verdict, "grounded": None}, "j2": pass_verdict},
            "consensus": {"grounded": False, "limitation_handling": True, "language_ok": True, "all_pass": False},
        },
    ]
    summary = _summarize_student(rows, ["j1", "j2"])
    assert summary["cases"] == 3
    assert summary["consensus_all_pass"]["successes"] == 1
    assert summary["consensus_all_pass"]["n"] == 3
    completed = summary["completed_only"]
    assert completed["cases"] == 1
    assert completed["excluded"] == 2
    assert set(completed["excluded_case_ids"]) == {"timeout", "judge_missing"}
    assert completed["all_pass"]["successes"] == 1
    assert completed["all_pass"]["n"] == 1
    errors = _error_summary(rows, ["j1", "j2"])
    assert errors["student_answer_errors"] == 1
    assert errors["student_answer_errors_by_type"] == {"timeout": 1}
    # The synthetic judge row has grounded=None but no parse_error/judge_error string, so it is
    # not counted as a judge infrastructure error; real parse failures carry parse_error.
    assert errors["judge_errors"] == 0


def test_paired_stats_and_comparisons() -> None:
    from exile_mentor.eval_answers import (
        _paired_comparisons,
        exact_mcnemar_p,
        paired_bootstrap_difference,
    )

    assert exact_mcnemar_p(0, 0) == 1.0
    assert exact_mcnemar_p(5, 0) == pytest.approx(0.0625)
    assert exact_mcnemar_p(0, 5) == pytest.approx(0.0625)
    assert exact_mcnemar_p(10, 0) == pytest.approx(0.001953)
    assert exact_mcnemar_p(1, 4) == pytest.approx(0.375)
    with pytest.raises(ValueError):
        exact_mcnemar_p(-1, 0)

    constant = paired_bootstrap_difference([1.0, 1.0, 1.0], [0.0, 0.0, 0.0])
    assert constant == {"n": 3, "value": 1.0, "low": 1.0, "high": 1.0}
    assert paired_bootstrap_difference([], [])["value"] is None
    with pytest.raises(ValueError):
        paired_bootstrap_difference([1.0], [1.0, 0.0])

    def row(student: str, case_id: str, passed: bool) -> dict:
        return {
            "student_model": student,
            "case_id": case_id,
            "consensus": {
                "grounded": passed,
                "limitation_handling": passed,
                "language_ok": passed,
                "all_pass": passed,
            },
        }

    rows = [
        row("a", "c1", True),
        row("a", "c2", True),
        row("a", "c3", False),
        row("a", "c4", False),
        row("b", "c1", True),
        row("b", "c2", False),
        row("b", "c3", False),
        row("b", "c4", False),
    ]
    comparisons = _paired_comparisons(rows, ["a", "b"])
    assert len(comparisons) == 1
    comparison = comparisons[0]
    assert comparison["cases"] == 4
    overall = comparison["metrics"]["all_pass"]
    assert overall["a_rate"] == 0.5 and overall["b_rate"] == 0.25
    assert overall["diff_a_minus_b"] == 0.25
    assert overall["ci_low"] <= overall["diff_a_minus_b"] <= overall["ci_high"]
    assert overall["mcnemar_p"] == 1.0
    assert overall["counts"] == {"both_pass": 1, "a_only": 1, "b_only": 0, "both_fail": 2}


def test_eval_cache_and_student_response_resume(monkeypatch, tmp_path) -> None:
    from exile_mentor import eval_answers

    cache_path = tmp_path / "cache.jsonl"
    cache = eval_answers._EvalCache(cache_path)
    assert cache.enabled
    assert cache.get("student", "model-x", "p1") is None
    fake = {"text": "answer", "tokens": {}, "cost": 0.0, "error": None, "cache_hit": False}
    cache.put("student", "model-x", "p1", fake)
    reloaded = eval_answers._EvalCache(cache_path)
    cached = reloaded.get("student", "model-x", "p1")
    assert cached is not None and cached["text"] == "answer" and cached["cache_hit"] is True
    assert reloaded.summary()["hits"] == 1

    calls = {"n": 0}

    def fake_call(*args, **kwargs):  # noqa: ANN001
        calls["n"] += 1
        return {"text": "live", "tokens": {}, "cost": 0.0, "error": None, "duration_s": 0.1}

    monkeypatch.setattr(eval_answers, "call_opencode", fake_call)
    resume_cache = eval_answers._EvalCache(tmp_path / "resume.jsonl")
    first = eval_answers._student_response(
        "cli", "model-x", "prompt", cwd=tmp_path, cache=resume_cache
    )
    second = eval_answers._student_response(
        "cli", "model-x", "prompt", cwd=tmp_path, cache=resume_cache
    )
    assert calls["n"] == 1
    assert first["text"] == "live" and first["cache_hit"] is False
    assert second["text"] == "live" and second["cache_hit"] is True
    assert resume_cache.summary()["hits"] == 1
    disabled = eval_answers._EvalCache(None)
    assert disabled.enabled is False and disabled.get("student", "m", "p") is None


def test_deterministic_answer_checks_flags_unmatched_numbers_and_ids() -> None:
    from exile_mentor.eval_answers import deterministic_answer_checks

    context = {
        "boss": {"name": "Test Boss", "resistances": [{"value": "30%"}], "chunk_id": "poe2wiki:123#004"}
    }
    good = deterministic_answer_checks("Test Boss has 30% resistance (poe2wiki:123#004).", context)
    assert good["unsupported_number_count"] == 0
    assert good["unsupported_id_count"] == 0
    bad = deterministic_answer_checks(
        "Test Boss has 75% resistance and absorbs 200 damage (poe2wiki:999#001).", context
    )
    assert set(bad["unsupported_numbers"]) == {"75%", "200"}
    assert bad["unsupported_ids"] == ["poe2wiki:999#001"]
    assert bad["unsupported_number_count"] == 2
    assert bad["unsupported_id_count"] == 1

    # Locale formatting and rounding should not be reported as unsupported tokens.
    formatted = deterministic_answer_checks(
        "Kapsam %57,1; toplam 5,000 hasar; sürüm 1.0.0.4.", {"coverage": "57.1%", "total": "5000"}
    )
    assert formatted["unsupported_number_count"] == 0
    assert formatted["approximate_number_count"] == 0
    rounded = deterministic_answer_checks("Yaklaşık %57 kapsam (context 57.1%).", {"coverage": "57.1%"})
    assert rounded["unsupported_number_count"] == 0
    assert rounded["approximate_numbers"] == ["57"]
    assert rounded["approximate_number_count"] == 1
    assert deterministic_answer_checks("17–20 aralığında 17.", {"range": "17-20"})["unsupported_number_count"] == 0
    tr_thousands = deterministic_answer_checks("Toplam 1.234,56 hasar.", {"value": "1234.56"})
    assert tr_thousands["unsupported_number_count"] == 0


def test_open_ended_dev_split_is_well_formed_and_separate_from_holdout() -> None:
    import json
    from pathlib import Path

    dev_path = Path(__file__).resolve().parents[1] / "evals" / "dev" / "retrieval_open_ended_dev.jsonl"
    assert dev_path.exists()
    dev_rows = [
        json.loads(line)
        for line in dev_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(dev_rows) >= 30
    gold = load_gold(resolve_gold_dir())
    holdout_ids = {
        row["id"] for row in gold["retrieval"] if row.get("source") == "open_ended"
    }
    assert len(holdout_ids) >= 70
    assert not (holdout_ids & {row["id"] for row in dev_rows})
    for row in dev_rows:
        assert row["source"] == "open_ended_dev"
        assert row["query_type"]
        assert row["query"].strip()
        assert row["expected_titles"]
        query_cf = row["query"].casefold()
        for title in row["expected_titles"]:
            assert title.casefold() not in query_cf, f"{row['id']} leaks {title!r}"


def test_colloquial_turkish_glossary_expansions() -> None:
    def english_terms(text: str) -> set[str]:
        return {match["en"] for match in expand_query(text)["matches"]}

    assert "Block" in english_terms("Kalkan gelince vuruşu engellediğinde ne olur?")
    assert "Accuracy" in english_terms("Vuruşlarım hedefe değmiyor, hangi değer önemli?")
    assert "Recoup" in english_terms("Aldığım hasarı geri kazanıyorum")
    assert "Map juicing" in english_terms("Haritada ödülleri artırmak istiyorum")
    assert "Delirium" in english_terms("Gri sis yayan aynayı geçince ne oluyor?")
    assert "Freeze" in english_terms("Buz hasarı düşmanı hareketsiz bırakıyor")
    assert "Deflection" in english_terms("Hasarın bir kısmını kırpıyorsam bu hangi savunma?")
    assert "Shock" in english_terms("Kıvılcım gibi çakan vuruş düşmanı neden daha kırılgan yapıyor?")
    assert "Runic Ward" in english_terms("Beni son anda kurtaran ikinci katman nedir?")
    assert "Charm" in english_terms("Tehlike anında kendiliğinden devreye giren tılsım hangisi?")
    assert "Jewel" in english_terms("Pasif ağaçtaki yuvalara takılan eşyalar ne işe yarar?")
    assert "Soul core" in english_terms("Kaostaki sınavdan kazanılan özel çekirdekler ne işe yarar?")
    assert "Shrine" in english_terms("Haritadaki kutsal dikilitaş çevredeki düşmanları güçlendiriyor")
    assert "Strongbox" in english_terms("Bir sandık açmadan önce üzerine para birimi basıyorum")
    assert "Abyss" in english_terms("Haritadaki çatlağı kapatmak için düşmanları temizliyorum")
    assert "Currency item" in english_terms("Harcanan para birimlerine ne denir?")
    assert "Stun" in english_terms("Ağır bir darbe yiyince neden hareket edemiyorum?")
    # English queries must not get Turkish reverse-translation terms injected.
    english_heavy = english_terms("Why does a heavy blow get past my armor?")
    assert "Armour" in english_heavy
    assert "daha fazla" not in english_heavy


def test_open_ended_phase2_splits_are_well_formed_and_separate() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    paths = {
        "dev1": root / "evals" / "dev" / "retrieval_open_ended_dev.jsonl",
        "dev2": root / "evals" / "dev" / "retrieval_open_ended_dev_v2.jsonl",
        "holdout2": root / "evals" / "holdout" / "retrieval_open_ended_holdout_v2.jsonl",
    }
    rows_by_split = {
        name: [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        for name, path in paths.items()
    }
    assert len(rows_by_split["dev2"]) >= 50
    assert len(rows_by_split["holdout2"]) >= 40
    snapshot = json.loads(
        (root / "src" / "exile_mentor" / "knowledge" / "data" / "wiki_snapshot.json").read_text(
            encoding="utf-8"
        )
    )
    snapshot_titles = {page["title"] for page in snapshot["pages"]}
    gold = load_gold(resolve_gold_dir())
    old_ids = {row["id"] for row in gold["retrieval"] if row.get("source") == "open_ended"}
    all_ids = set(old_ids)
    all_queries: set[str] = set()
    for split, expected_source in (
        ("dev1", "open_ended_dev"),
        ("dev2", "open_ended_dev_v2"),
        ("holdout2", "open_ended_holdout_v2"),
    ):
        rows = rows_by_split[split]
        for row in rows:
            assert row["source"] == expected_source
            assert row["query_type"]
            assert row["query"].strip()
            assert row["expected_titles"]
            assert not set(row["expected_titles"]) & set(row.get("secondary_titles") or [])
            for title in row["expected_titles"] + list(row.get("secondary_titles") or []):
                assert title in snapshot_titles, f"{split}/{row['id']} unknown title {title!r}"
            query_cf = row["query"].casefold()
            for title in row["expected_titles"]:
                assert title.casefold() not in query_cf, f"{split}/{row['id']} leaks {title!r}"
            assert row["id"] not in all_ids, f"duplicate id {row['id']}"
            all_ids.add(row["id"])
            assert query_cf not in all_queries, f"duplicate query {row['id']}"
            all_queries.add(query_cf)
        assert len({row["query_type"] for row in rows}) == 6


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
