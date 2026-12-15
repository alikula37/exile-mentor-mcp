"""Reproducible evaluation harness for ExileMentor.

The harness measures separate, inspectable capabilities instead of one opaque
"accuracy" number:

* item fact extraction/enrichment on curated clipboard items
* structured boss-field extraction against hand-labelled wiki fields
* lexical retrieval quality (HitRate@k, MRR@k, nDCG@k) with citation checks
* abstention when data is absent and explicit missing-field reporting
* grounding invariants and Turkish/English localization consistency

Gold data lives in ``evals/gold`` at the repository root (and is bundled into
the wheel as ``exile_mentor/eval_data`` for installed users).
"""

from __future__ import annotations

import json
import math
import os
import random
import sqlite3
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from exile_mentor import __version__
from exile_mentor.config import Paths, resolve_paths
from exile_mentor.data.queries import DataNotReadyError, connect
from exile_mentor.explain import explain_item
from exile_mentor.knowledge.bosses import boss_guide
from exile_mentor.knowledge.retrieval import connect_kb, get_knowledge_status, hybrid_search

GOLD_FILES = ("items.jsonl", "bosses.jsonl", "retrieval.jsonl", "abstention.jsonl")
BOSS_FIELDS = ("damage_types", "locations", "resistances", "phases")
ITEM_SCALAR_FIELDS = (
    "item_class",
    "rarity",
    "name",
    "resolved_base_name",
    "base_resolved",
    "item_level",
)

# Independent expected localization labels for the contract checks.
EXPECTED_TR_ENTITY = {
    "act_boss": "akt bossu",
    "pinnacle_boss": "zirve bossu",
    "trial_boss": "trial bossu",
    "encounter_boss": "karşılaşma bossu",
    "unique_monster": "benzersiz canavar",
    "encounter": "karşılaşma",
    "trial": "trial",
    "act": "akt",
    "overview": "genel bakış",
    "boss": "boss",
}
EXPECTED_TR_MISSING = {
    "damage_types": "hasar türleri",
    "resistances": "direnç/zayıflık",
    "abilities": "yetenekler",
    "phases": "fazlar",
    "recommended_preparation": "hazırlık önerileri",
    "drops": "drop bilgisi",
    "enemy_types": "düşman türleri",
}
COVERAGE_FIELDS = (
    "locations",
    "damage_types",
    "resistances",
    "abilities",
    "phases",
    "recommended_preparation",
    "drops",
)
CITATION_FIELDS = ("chunk_id", "title", "section", "text", "url", "license", "attribution")
TR_NOTE_MARKERS = ("Kanıt pasajları", "yapılandırılmış", "Türetilmiş öneriler")
EN_NOTE_MARKERS = ("Evidence passages", "Structured fields", "Derived advice")


def utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- metrics primitives


def wilson_interval(successes: int, n: int, z: float = 1.96) -> dict[str, Any]:
    """Wilson score interval for a binomial proportion."""
    if n <= 0:
        return {"value": None, "low": None, "high": None, "successes": successes, "n": n}
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return {
        "value": round(p, 4),
        "low": round(max(0.0, centre - margin), 4),
        "high": round(min(1.0, centre + margin), 4),
        "successes": successes,
        "n": n,
    }


def bootstrap_mean_interval(
    values: list[float], *, seed: int = 42, resamples: int = 2000, z: float = 1.96
) -> dict[str, Any]:
    """Deterministic percentile bootstrap interval for the mean of a score list."""
    if not values:
        return {"value": None, "low": None, "high": None, "n": 0}
    rng = random.Random(seed)
    n = len(values)
    means: list[float] = []
    for _ in range(resamples):
        total = 0.0
        for _ in range(n):
            total += values[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    lo = means[max(0, int(0.025 * resamples))]
    hi = means[min(resamples - 1, int(0.975 * resamples))]
    return {
        "value": round(sum(values) / n, 4),
        "low": round(lo, 4),
        "high": round(hi, 4),
        "n": n,
    }


def ndcg_at_k(relevant_ranks: list[int], expected_count: int, *, k: int) -> float:
    """Binary-relevance nDCG@k from 1-based rank positions of relevant results.

    At most ``expected_count`` relevant pages can contribute (one per expected page),
    so duplicate chunks cannot push the score above 1.0.
    """
    if k <= 0 or expected_count <= 0:
        return 0.0
    usable = sorted(rank for rank in relevant_ranks if 1 <= rank <= k)[:expected_count]
    dcg = sum(1.0 / math.log2(rank + 1) for rank in usable)
    ideal_relevant = min(expected_count, k)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_relevant))
    return dcg / idcg if idcg else 0.0


def graded_ndcg_at_k(
    grades_by_position: list[float], ideal_grades: list[float], *, k: int
) -> float:
    """Graded-relevance nDCG@k using exponential gains (2^grade - 1).

    ``grades_by_position`` contains the grade at each ranked result position
    (0 for non-relevant, 1 for secondary, 2 for primary in this harness).
    ``ideal_grades`` lists the available grades; the top ``k`` are used for IDCG.
    """
    if k <= 0 or not ideal_grades:
        return 0.0

    def _gain(grade: float) -> float:
        return (2.0 ** float(grade) - 1.0) if grade > 0 else 0.0

    grades = [float(grade) for grade in grades_by_position[:k]]
    if len(grades) < k:
        grades.extend([0.0] * (k - len(grades)))
    dcg = sum(
        _gain(grade) / math.log2(rank + 1)
        for rank, grade in enumerate(grades, start=1)
        if grade > 0
    )
    ideal = sorted((float(grade) for grade in ideal_grades), reverse=True)[:k]
    idcg = sum(
        _gain(grade) / math.log2(rank + 1)
        for rank, grade in enumerate(ideal, start=1)
        if grade > 0
    )
    return dcg / idcg if idcg else 0.0


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            rows.append(json.loads(stripped))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path.name}:{line_no}: invalid JSON: {exc}") from exc
    return rows


def resolve_gold_dir(explicit: str | os.PathLike[str] | None = None) -> Path:
    """Locate the gold data directory (repo checkout or bundled package data)."""
    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(Path(explicit))
    env_dir = os.environ.get("EXILE_MENTOR_EVAL_DIR")
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.append(Path(__file__).resolve().parent / "eval_data")
    candidates.append(Path(__file__).resolve().parents[2] / "evals" / "gold")
    candidates.append(Path.cwd() / "evals" / "gold")
    for candidate in candidates:
        if all((candidate / name).exists() for name in GOLD_FILES):
            return candidate
    checked = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(
        "Evaluation gold set bulunamadı. Repo checkout kullanın veya "
        f"EXILE_MENTOR_EVAL_DIR ayarlayın. Denenen yollar: {checked}"
    )


def load_gold(gold_dir: Path) -> dict[str, list[dict[str, Any]]]:
    return {
        "items": _load_jsonl(gold_dir / "items.jsonl"),
        "bosses": _load_jsonl(gold_dir / "bosses.jsonl"),
        "retrieval": _load_jsonl(gold_dir / "retrieval.jsonl"),
        "abstention": _load_jsonl(gold_dir / "abstention.jsonl"),
    }


# --------------------------------------------------------------------------- item suite


def _normalize_line_outcome(line: dict[str, Any]) -> tuple[str | None, str | None]:
    match = line.get("match") or {}
    return match.get("mod_id"), line.get("unmatched_reason")


def evaluate_items(
    paths: Paths, game_conn: sqlite3.Connection, cases: list[dict[str, Any]]
) -> dict[str, Any]:
    case_rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    total_assertions = 0
    correct_assertions = 0
    scalar_total = 0
    scalar_correct = 0
    base_total = 0
    base_correct = 0
    line_total = 0
    line_correct = 0
    exact_cases = 0

    for case in cases:
        assertions: list[dict[str, Any]] = []
        try:
            result = explain_item(
                game_conn,
                paths,
                case["item_text"],
                locale=case.get("locale", "en"),
                include_evidence=False,
            )
        except Exception as exc:  # noqa: BLE001 - record failure, keep evaluating
            failure = {
                "suite": "items",
                "id": case["id"],
                "check": "explain_item",
                "expected": "successful result",
                "actual": f"{type(exc).__name__}: {exc}",
            }
            failures.append(failure)
            case_rows.append(
                {
                    "id": case["id"],
                    "passed": False,
                    "correct": 0,
                    "total": len(case.get("expected", {}).get("lines", [])) * 2
                    + len(ITEM_SCALAR_FIELDS),
                    "error": failure["actual"],
                }
            )
            continue

        item = result.get("item") or {}
        base = result.get("base") or {}
        actual_scalars = {
            "item_class": item.get("item_class"),
            "rarity": item.get("rarity"),
            "name": item.get("name"),
            "resolved_base_name": base.get("name"),
            "base_resolved": bool(base),
            "item_level": item.get("item_level"),
        }
        expected = case["expected"]
        for field in ITEM_SCALAR_FIELDS:
            expected_value = expected.get(field)
            actual_value = actual_scalars.get(field)
            ok = actual_value == expected_value
            assertions.append(
                {
                    "check": field,
                    "expected": expected_value,
                    "actual": actual_value,
                    "ok": ok,
                }
            )
            scalar_total += 1
            if field in ("resolved_base_name", "base_resolved"):
                base_total += 1
                if ok:
                    base_correct += 1
            if ok:
                scalar_correct += 1

        actual_lines = {int(line["index"]): line for line in result.get("lines") or []}
        expected_lines = expected.get("lines") or []
        line_count_ok = len(actual_lines) == len(expected_lines)
        assertions.append(
            {
                "check": "line_count",
                "expected": len(expected_lines),
                "actual": len(actual_lines),
                "ok": line_count_ok,
            }
        )
        for expected_line in expected_lines:
            idx = int(expected_line["index"])
            actual_line = actual_lines.get(idx) or {}
            actual_mod, actual_reason = _normalize_line_outcome(actual_line)
            expected_mod = expected_line.get("mod_id")
            expected_reason = expected_line.get("reason")
            mod_ok = actual_mod == expected_mod
            reason_ok = actual_reason == expected_reason
            assertions.append(
                {
                    "check": f"line[{idx}].mod_id",
                    "expected": expected_mod,
                    "actual": actual_mod,
                    "ok": mod_ok,
                }
            )
            assertions.append(
                {
                    "check": f"line[{idx}].reason",
                    "expected": expected_reason,
                    "actual": actual_reason,
                    "ok": reason_ok,
                }
            )
            line_total += 2
            line_correct += int(mod_ok) + int(reason_ok)

        passed = all(item_result["ok"] for item_result in assertions)
        exact_cases += int(passed)
        for assertion in assertions:
            if not assertion["ok"]:
                failures.append({"suite": "items", "id": case["id"], **assertion})
        total_assertions += len(assertions)
        correct_assertions += sum(1 for a in assertions if a["ok"])
        case_rows.append(
            {
                "id": case["id"],
                "passed": passed,
                "correct": sum(1 for a in assertions if a["ok"]),
                "total": len(assertions),
                "failed_checks": [a["check"] for a in assertions if not a["ok"]],
            }
        )

    return {
        "cases": len(cases),
        "assertions_total": total_assertions,
        "assertions_correct": correct_assertions,
        "fact_accuracy": wilson_interval(correct_assertions, total_assertions),
        "case_exact_accuracy": wilson_interval(exact_cases, len(cases)),
        "scalar_accuracy": wilson_interval(scalar_correct, scalar_total),
        "base_resolution_accuracy": wilson_interval(base_correct, base_total),
        "line_accuracy": wilson_interval(line_correct, line_total),
        "failures": failures,
        "case_results": case_rows,
    }


# --------------------------------------------------------------------------- boss suite


def _boss_record(conn: sqlite3.Connection, name: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM bosses WHERE name = ?", (name,)).fetchone()
    if row is None:
        return None
    record = dict(row)
    for key in (
        "locations",
        "damage_types",
        "resistances",
        "enemy_types",
        "modifiers",
        "abilities",
        "phases",
        "recommended_preparation",
        "drops",
        "tables",
        "categories",
        "fields_raw",
    ):
        try:
            record[key] = json.loads(record.get(key) or "[]")
        except (TypeError, json.JSONDecodeError):
            pass
    try:
        record["source"] = json.loads(record.get("source") or "{}")
    except (TypeError, json.JSONDecodeError):
        pass
    try:
        record["extraction"] = json.loads(record.get("extraction") or "{}")
    except (TypeError, json.JSONDecodeError):
        pass
    return record


def _normalize_resistance_set(entries: list[dict[str, Any]]) -> set[tuple[Any, ...]]:
    normalized: set[tuple[Any, ...]] = set()
    for entry in entries or []:
        normalized.add(
            (
                entry.get("damage_type"),
                entry.get("kind"),
                entry.get("value") or None,
                entry.get("context") or None,
            )
        )
    return normalized


def _boss_field_value(record: dict[str, Any], field: str) -> set[Any]:
    if field == "resistances":
        value: set[Any] = _normalize_resistance_set(record.get("resistances") or [])
    elif field == "damage_types":
        value = set(record.get("damage_types") or [])
    elif field == "locations":
        value = set(record.get("locations") or [])
    elif field == "phases":
        value = set(record.get("phases") or [])
    else:  # pragma: no cover - guarded by BOSS_FIELDS
        value = set()
    return value


def evaluate_bosses(kb_conn: sqlite3.Connection, cases: list[dict[str, Any]]) -> dict[str, Any]:
    failures: list[dict[str, Any]] = []
    field_stats: dict[str, dict[str, int]] = {
        field: {"tp": 0, "fp": 0, "fn": 0, "exact": 0, "total": 0, "empty_total": 0, "empty_ok": 0}
        for field in BOSS_FIELDS
    }
    record_rows: list[dict[str, Any]] = []
    exact_records = 0

    for case in cases:
        name = case["name"]
        expected = case["expected"]
        actual_record = _boss_record(kb_conn, name)
        if actual_record is None:
            failures.append(
                {
                    "suite": "bosses",
                    "id": case.get("id", name),
                    "check": "record_exists",
                    "expected": True,
                    "actual": False,
                }
            )
            record_rows.append({"name": name, "exact": False, "error": "record missing"})
            continue
        record_exact = True
        for field in BOSS_FIELDS:
            expected_set = _boss_field_value(expected, field)
            actual_set = _boss_field_value(actual_record, field)
            tp = len(expected_set & actual_set)
            fp = len(actual_set - expected_set)
            fn = len(expected_set - actual_set)
            exact = expected_set == actual_set
            stats = field_stats[field]
            stats["tp"] += tp
            stats["fp"] += fp
            stats["fn"] += fn
            stats["exact"] += int(exact)
            stats["total"] += 1
            if not expected_set:
                stats["empty_total"] += 1
                stats["empty_ok"] += int(not actual_set)
            if not exact:
                record_exact = False
                failures.append(
                    {
                        "suite": "bosses",
                        "id": case.get("id", name),
                        "name": name,
                        "check": f"{field}.set_match",
                        "expected": sorted(expected_set, key=str),
                        "actual": sorted(actual_set, key=str),
                    }
                )
        exact_records += int(record_exact)
        record_rows.append(
            {
                "name": name,
                "exact": record_exact,
                "failed_fields": [
                    field
                    for field in BOSS_FIELDS
                    if _boss_field_value(expected, field) != _boss_field_value(actual_record, field)
                ],
            }
        )

    tp_total = sum(stats["tp"] for stats in field_stats.values())
    fp_total = sum(stats["fp"] for stats in field_stats.values())
    fn_total = sum(stats["fn"] for stats in field_stats.values())
    precision = tp_total / (tp_total + fp_total) if (tp_total + fp_total) else None
    recall = tp_total / (tp_total + fn_total) if (tp_total + fn_total) else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall) > 0
        else 0.0
    )
    exact_fields = sum(stats["exact"] for stats in field_stats.values())
    field_total = sum(stats["total"] for stats in field_stats.values())
    empty_total = sum(stats["empty_total"] for stats in field_stats.values())
    empty_ok = sum(stats["empty_ok"] for stats in field_stats.values())
    per_field = {}
    for field, stats in field_stats.items():
        p = stats["tp"] / (stats["tp"] + stats["fp"]) if (stats["tp"] + stats["fp"]) else None
        r = stats["tp"] / (stats["tp"] + stats["fn"]) if (stats["tp"] + stats["fn"]) else None
        per_field[field] = {
            **stats,
            "field_accuracy": round(stats["exact"] / stats["total"], 4) if stats["total"] else None,
            "precision": round(p, 4) if p is not None else None,
            "recall": round(r, 4) if r is not None else None,
        }
    return {
        "records": len(cases),
        "fields_per_record": len(BOSS_FIELDS),
        "fields_total": field_total,
        "fields_exact": exact_fields,
        "field_accuracy": wilson_interval(exact_fields, field_total),
        "record_exact_accuracy": wilson_interval(exact_records, len(cases)),
        "value_detection": {
            "tp": tp_total,
            "fp": fp_total,
            "fn": fn_total,
            "precision": round(precision, 4) if precision is not None else None,
            "recall": round(recall, 4) if recall is not None else None,
            "f1": round(f1, 4),
        },
        "empty_field_accuracy": wilson_interval(empty_ok, empty_total),
        "per_field": per_field,
        "failures": failures,
        "record_results": record_rows,
    }


# --------------------------------------------------------------------------- retrieval suite


def _citation_errors(result: dict[str, Any], chunk_ids: set[str]) -> list[str]:
    errors: list[str] = []
    for field in CITATION_FIELDS:
        if field == "section":
            continue
        value = result.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            errors.append(f"missing_{field}")
    # Lead sections legitimately have an empty string section label; the key must exist.
    if "section" not in result or result.get("section") is None:
        errors.append("missing_section")
    if result.get("license") not in (None, "", "CC BY-NC-SA 3.0"):
        errors.append(f"unexpected_license:{result.get('license')}")
    attribution = str(result.get("attribution") or "")
    if attribution and "PoE2 Wiki" not in attribution:
        errors.append("unexpected_attribution")
    url = str(result.get("url") or "")
    if url and not url.startswith("https://www.poe2wiki.net/wiki/"):
        errors.append("unexpected_url")
    chunk_id = result.get("chunk_id")
    if chunk_id and chunk_ids and chunk_id not in chunk_ids:
        errors.append("chunk_id_not_in_kb")
    return errors


def evaluate_retrieval(
    paths: Paths,
    kb_conn: sqlite3.Connection,
    queries: list[dict[str, Any]],
    *,
    k: int = 5,
    retrieval_mode: str = "lexical",
) -> dict[str, Any]:
    if retrieval_mode not in ("lexical", "hybrid"):
        raise ValueError("retrieval_mode must be 'lexical' or 'hybrid'")
    use_dense = retrieval_mode == "hybrid"
    chunk_ids = {str(row[0]) for row in kb_conn.execute("SELECT chunk_id FROM chunks").fetchall()}
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    citation_total = 0
    citation_ok = 0
    mode = None
    for query in queries:
        expected_titles = list(dict.fromkeys(query.get("expected_titles") or []))
        expected_set = set(expected_titles)
        secondary_titles = list(
            dict.fromkeys(
                title
                for title in (query.get("secondary_titles") or [])
                if title not in expected_set
            )
        )
        grade_by_title = {title: 2.0 for title in expected_titles}
        grade_by_title.update({title: 1.0 for title in secondary_titles})
        ideal_grades = [2.0] * len(expected_titles) + [1.0] * len(secondary_titles)
        row = {
            "id": query["id"],
            "query": query["query"],
            "lang": query.get("lang", "en"),
            "category": query.get("category", "mechanics"),
            "source": query.get("source", "curated"),
            "query_type": query.get("query_type", "general"),
            "expected_titles": expected_titles,
            "secondary_titles": secondary_titles,
        }
        try:
            search = hybrid_search(
                kb_conn,
                paths,
                query["query"],
                k=k,
                source="poe2wiki",
                embedder=None,
                use_dense=use_dense,
            )
        except Exception as exc:  # noqa: BLE001
            failures.append(
                {
                    "suite": "retrieval",
                    "id": query["id"],
                    "check": "hybrid_search",
                    "expected": "successful result",
                    "actual": f"{type(exc).__name__}: {exc}",
                }
            )
            rows.append({**row, "error": f"{type(exc).__name__}: {exc}", "mrr": 0.0, "ndcg": 0.0})
            continue
        actual_mode = (search.get("retrieval") or {}).get("mode") or mode
        mode = actual_mode or mode
        if retrieval_mode == "hybrid" and actual_mode != "hybrid":
            failures.append(
                {
                    "suite": "retrieval",
                    "id": query["id"],
                    "check": "hybrid_mode",
                    "expected": "hybrid",
                    "actual": actual_mode,
                }
            )
        results = search.get("results") or []
        titles = [str(item.get("title") or "") for item in results[:k]]
        # Page-level relevance: multiple chunks from the same wiki page count once
        # (at the rank where the page first appears).
        relevant_positions: list[int] = []
        seen_titles: set[str] = set()
        grades_by_position: list[float] = [0.0] * len(titles)
        for idx, title in enumerate(titles):
            if title in grade_by_title and title not in seen_titles:
                grades_by_position[idx] = grade_by_title[title]
                seen_titles.add(title)
                if title in expected_set:
                    relevant_positions.append(idx + 1)
        first_rank = relevant_positions[0] if relevant_positions else None
        mrr = round(1.0 / first_rank, 4) if first_rank else 0.0
        ndcg = round(ndcg_at_k(relevant_positions, len(expected_set), k=k), 4)
        graded_ndcg = round(
            graded_ndcg_at_k(grades_by_position, ideal_grades, k=k), 4
        )
        hit1 = first_rank == 1
        hit5 = first_rank is not None
        citation_errors: list[str] = []
        for item in results[:k]:
            citation_total += 1
            errs = _citation_errors(item, chunk_ids)
            if errs:
                citation_errors.append(str(item.get("chunk_id") or "?") + ":" + ",".join(errs))
            else:
                citation_ok += 1
        if citation_errors:
            failures.append(
                {
                    "suite": "retrieval",
                    "id": query["id"],
                    "check": "citation_integrity",
                    "expected": "complete citations",
                    "actual": citation_errors[:5],
                }
            )
        if not hit5:
            failures.append(
                {
                    "suite": "retrieval",
                    "id": query["id"],
                    "check": "hit_at_5",
                    "expected": expected_titles,
                    "actual": titles,
                }
            )
        rows.append(
            {
                **row,
                "top_titles": titles,
                "first_relevant_rank": first_rank,
                "hit_at_1": hit1,
                "hit_at_5": hit5,
                "mrr_at_5": mrr,
                "ndcg_at_5": ndcg,
                "graded_ndcg_at_5": graded_ndcg,
            }
        )

    def _agg(selected: list[dict[str, Any]]) -> dict[str, Any]:
        valid = [r for r in selected if "error" not in r]
        n = len(valid)
        if not n:
            return {
                "queries": len(selected),
                "hit_at_1": None,
                "hit_at_5": None,
                "mrr_at_5": None,
                "ndcg_at_5": None,
                "graded_ndcg_at_5": None,
            }
        return {
            "queries": n,
            "hit_at_1": round(sum(1 for r in valid if r.get("hit_at_1")) / n, 4),
            "hit_at_5": round(sum(1 for r in valid if r.get("hit_at_5")) / n, 4),
            "mrr_at_5": round(sum(float(r.get("mrr_at_5") or 0) for r in valid) / n, 4),
            "ndcg_at_5": round(sum(float(r.get("ndcg_at_5") or 0) for r in valid) / n, 4),
            "graded_ndcg_at_5": round(
                sum(float(r.get("graded_ndcg_at_5") or 0) for r in valid) / n, 4
            ),
        }

    valid_rows = [r for r in rows if "error" not in r]
    hit1 = sum(1 for r in valid_rows if r.get("hit_at_1"))
    hit5 = sum(1 for r in valid_rows if r.get("hit_at_5"))
    mrr_values = [float(r.get("mrr_at_5") or 0) for r in valid_rows]
    ndcg_values = [float(r.get("ndcg_at_5") or 0) for r in valid_rows]
    graded_ndcg_values = [float(r.get("graded_ndcg_at_5") or 0) for r in valid_rows]
    by_lang = {
        lang: _agg([r for r in rows if r.get("lang") == lang])
        for lang in sorted({r.get("lang") for r in rows})
    }
    by_category = {
        category: _agg([r for r in rows if r.get("category") == category])
        for category in sorted({r.get("category") for r in rows})
    }
    by_query_type = {
        query_type: _agg([r for r in rows if r.get("query_type") == query_type])
        for query_type in sorted({r.get("query_type") for r in rows})
    }

    def _summary(subset: list[dict[str, Any]]) -> dict[str, Any]:
        valid = [r for r in subset if "error" not in r]
        if not valid:
            return {
                "queries": 0,
                "hit_at_1": wilson_interval(0, 0),
                "hit_at_5": wilson_interval(0, 0),
                "mrr_at_5": bootstrap_mean_interval([]),
                "ndcg_at_5": bootstrap_mean_interval([]),
                "graded_ndcg_at_5": bootstrap_mean_interval([]),
            }
        return {
            "queries": len(valid),
            "hit_at_1": wilson_interval(sum(1 for r in valid if r.get("hit_at_1")), len(valid)),
            "hit_at_5": wilson_interval(sum(1 for r in valid if r.get("hit_at_5")), len(valid)),
            "mrr_at_5": bootstrap_mean_interval([float(r.get("mrr_at_5") or 0) for r in valid]),
            "ndcg_at_5": bootstrap_mean_interval([float(r.get("ndcg_at_5") or 0) for r in valid]),
            "graded_ndcg_at_5": bootstrap_mean_interval(
                [float(r.get("graded_ndcg_at_5") or 0) for r in valid]
            ),
        }

    by_source = {
        source: _summary([r for r in rows if r.get("source") == source])
        for source in sorted({r.get("source") for r in rows})
    }
    return {
        "queries": len(queries),
        "evaluated": len(valid_rows),
        "k": k,
        "requested_retrieval_mode": retrieval_mode,
        "retrieval_mode": mode,
        "hit_at_1": wilson_interval(hit1, len(valid_rows)),
        "hit_at_5": wilson_interval(hit5, len(valid_rows)),
        "mrr_at_5": bootstrap_mean_interval(mrr_values),
        "ndcg_at_5": bootstrap_mean_interval(ndcg_values),
        "graded_ndcg_at_5": bootstrap_mean_interval(graded_ndcg_values),
        "citation_integrity": wilson_interval(citation_ok, citation_total),
        "by_lang": by_lang,
        "by_category": by_category,
        "by_query_type": by_query_type,
        "by_source": by_source,
        "failures": failures,
        "query_results": rows,
    }


# --------------------------------------------------------------------------- abstention suite


def _boss_guide_safe(
    kb_conn: sqlite3.Connection, paths: Paths, name: str, *, locale: str
) -> dict[str, Any]:
    return boss_guide(kb_conn, paths, name, locale=locale, evidence_k=4, embedder=None)


def evaluate_abstention(
    paths: Paths,
    game_conn: sqlite3.Connection,
    kb_conn: sqlite3.Connection,
    cases: list[dict[str, Any]],
) -> dict[str, Any]:
    failures: list[dict[str, Any]] = []
    case_rows: list[dict[str, Any]] = []
    passed_cases = 0
    checks_total = 0
    checks_passed = 0

    def record(case: dict[str, Any], checks: list[dict[str, Any]]) -> None:
        nonlocal passed_cases, checks_total, checks_passed
        ok = all(check["ok"] for check in checks)
        passed_cases += int(ok)
        checks_total += len(checks)
        checks_passed += sum(1 for check in checks if check["ok"])
        for check in checks:
            if not check["ok"]:
                failures.append({"suite": "abstention", "id": case["id"], **check})
        case_rows.append(
            {
                "id": case["id"],
                "kind": case.get("kind"),
                "passed": ok,
                "checks": len(checks),
                "failed": [
                    {"check": c["check"], "expected": c["expected"], "actual": c["actual"]}
                    for c in checks
                    if not c["ok"]
                ],
            }
        )

    for case in cases:
        kind = case.get("kind")
        try:
            if kind == "boss_not_found":
                result = _boss_guide_safe(kb_conn, paths, case["boss"], locale="en")
                checks = [
                    {
                        "check": "found_false",
                        "expected": False,
                        "actual": result.get("found"),
                        "ok": result.get("found") is False,
                    },
                    {
                        "check": "explicit_hint",
                        "expected": "hint tells not to invent mechanics",
                        "actual": str(result.get("hint") or ""),
                        "ok": "do not invent" in str(result.get("hint") or "").lower(),
                    },
                    {
                        "check": "no_structured_boss",
                        "expected": "no boss record",
                        "actual": "boss" in result,
                        "ok": "boss" not in result,
                    },
                    {
                        "check": "no_derived_advice",
                        "expected": [],
                        "actual": result.get("derived_advice"),
                        "ok": result.get("derived_advice") == [],
                    },
                    {
                        "check": "no_coverage_or_preparation",
                        "expected": [None, None],
                        "actual": [result.get("coverage"), result.get("preparation")],
                        "ok": result.get("coverage") is None
                        and result.get("preparation") is None,
                    },
                ]
            elif kind == "item_unknown":
                result = explain_item(
                    game_conn, paths, case["item_text"], locale="en", include_evidence=False
                )
                base = result.get("base") or {}
                lines = {int(line["index"]): line for line in result.get("lines") or []}
                first = lines.get(0) or {}
                mod_id, reason = _normalize_line_outcome(first)
                checks = []
                if "expected_base_resolved" in case:
                    expected_resolved = bool(case["expected_base_resolved"])
                    checks.append(
                        {
                            "check": "base_resolved",
                            "expected": expected_resolved,
                            "actual": bool(base),
                            "ok": bool(base) is expected_resolved,
                        }
                    )
                if "expected_base_name" in case:
                    checks.append(
                        {
                            "check": "resolved_base_name",
                            "expected": case["expected_base_name"],
                            "actual": base.get("name"),
                            "ok": base.get("name") == case["expected_base_name"],
                        }
                    )
                checks.extend(
                    [
                        {
                            "check": "unknown_line_mod_id",
                            "expected": None,
                            "actual": mod_id,
                            "ok": mod_id is None,
                        },
                        {
                            "check": "unknown_line_reason",
                            "expected": case.get("expected_reason"),
                            "actual": reason,
                            "ok": reason == case.get("expected_reason"),
                        },
                    ]
                )
            elif kind == "boss_missing_explicit":
                result = _boss_guide_safe(kb_conn, paths, case["boss"], locale="en")
                missing = list(result.get("missing_structured_fields") or [])
                coverage = result.get("coverage") or {}
                coverage_missing = list(coverage.get("missing") or [])
                preparation = result.get("preparation") or {}
                derived = result.get("derived_advice") or []
                required_missing = list(case.get("required_missing") or [])
                summary = str(result.get("summary_text") or "")
                checks = [
                    {
                        "check": "required_missing_fields",
                        "expected": required_missing,
                        "actual": missing,
                        "ok": all(field in missing for field in required_missing),
                    },
                    {
                        "check": "coverage_lists_missing",
                        "expected": required_missing,
                        "actual": coverage_missing,
                        "ok": all(field in coverage_missing for field in required_missing),
                    },
                    {
                        "check": "wiki_stated_preparation_empty",
                        "expected": [],
                        "actual": preparation.get("wiki_stated"),
                        "ok": preparation.get("wiki_stated") == [],
                    },
                    {
                        "check": "derived_advice_separated",
                        "expected": "preparation.derived == derived_advice, all derived_heuristic",
                        "actual": {
                            "status": preparation.get("status"),
                            "derived_count": len(preparation.get("derived") or []),
                            "advice_count": len(derived),
                        },
                        "ok": preparation.get("derived") == derived
                        and preparation.get("status") in ("derived_only", "missing")
                        and all(
                            advice.get("kind") == "derived_heuristic"
                            and bool(advice.get("basis"))
                            for advice in derived
                        ),
                    },
                    {
                        "check": "summary_mentions_missing",
                        "expected": "no structured data",
                        "actual": summary[-180:],
                        "ok": "no structured data" in summary if required_missing else True,
                    },
                ]
            else:
                checks = [
                    {
                        "check": "known_case_kind",
                        "expected": "supported kind",
                        "actual": kind,
                        "ok": False,
                    }
                ]
        except Exception as exc:  # noqa: BLE001
            checks = [
                {
                    "check": "execution",
                    "expected": "success",
                    "actual": f"{type(exc).__name__}: {exc}",
                    "ok": False,
                }
            ]
        record(case, checks)

    return {
        "cases": len(cases),
        "case_pass_accuracy": wilson_interval(passed_cases, len(cases)),
        "check_pass_rate": wilson_interval(checks_passed, checks_total),
        "checks_passed": checks_passed,
        "checks_total": checks_total,
        "failures": failures,
        "case_results": case_rows,
    }


# --------------------------------------------------------------------------- grounding & localization


def evaluate_contracts(
    paths: Paths, kb_conn: sqlite3.Connection, boss_cases: list[dict[str, Any]]
) -> dict[str, Any]:
    chunk_ids = {str(row[0]) for row in kb_conn.execute("SELECT chunk_id FROM chunks").fetchall()}
    failures: list[dict[str, Any]] = []
    grounding_checks: list[dict[str, Any]] = []
    localization_checks: list[dict[str, Any]] = []
    names = [case["name"] for case in boss_cases]

    def add_check(
        bucket: list[dict[str, Any]], name: str, check: str, ok: bool, expected: Any, actual: Any
    ) -> None:
        item = {
            "name": name,
            "check": check,
            "ok": ok,
            "expected": expected,
            "actual": actual,
        }
        bucket.append(item)
        if not ok:
            failures.append({"suite": "contracts", "id": name, **item})

    for name in names:
        try:
            en = _boss_guide_safe(kb_conn, paths, name, locale="en")
            tr = _boss_guide_safe(kb_conn, paths, name, locale="tr")
        except Exception as exc:  # noqa: BLE001
            add_check(
                grounding_checks,
                name,
                "execution",
                False,
                "success",
                f"{type(exc).__name__}: {exc}",
            )
            continue
        record = en.get("boss") or {}
        evidence = en.get("evidence") or {}
        results = evidence.get("results") or []
        citation_errors: list[str] = []
        for result in results:
            errs = _citation_errors(result, chunk_ids)
            if errs:
                citation_errors.append(str(result.get("chunk_id") or "?") + ":" + ",".join(errs))
        add_check(
            grounding_checks,
            name,
            "evidence_citations_complete",
            bool(results) and not citation_errors,
            {"available": True, "citations_complete": True},
            {"available": bool(results), "citation_errors": citation_errors[:5]},
        )
        add_check(
            grounding_checks,
            name,
            "evidence_available",
            bool(evidence.get("available")) and any(
                result.get("source") == "poe2wiki" for result in results
            ),
            True,
            {"available": bool(evidence.get("available")), "count": len(results)},
        )
        derived = en.get("derived_advice") or []
        derived_ok = all(
            advice.get("kind") == "derived_heuristic"
            and bool(advice.get("basis"))
            and bool(advice.get("text"))
            for advice in derived
        )
        add_check(
            grounding_checks,
            name,
            "derived_advice_labelled",
            derived_ok,
            "all entries derived_heuristic with basis + text",
            derived[:3],
        )
        preparation = en.get("preparation") or {}
        wiki_stated = preparation.get("wiki_stated") or []
        derived_prep = preparation.get("derived") or []
        expected_status = (
            "wiki_stated" if wiki_stated else ("derived_only" if derived_prep else "missing")
        )
        prep_ok = (
            preparation.get("status") == expected_status
            and derived_prep == derived
            and ("recommended_preparation" in (en.get("missing_structured_fields") or []))
            == (not wiki_stated)
        )
        add_check(
            grounding_checks,
            name,
            "preparation_separation",
            prep_ok,
            {"status": expected_status, "wiki_stated_empty": not wiki_stated},
            {
                "status": preparation.get("status"),
                "derived_matches": derived_prep == derived,
                "wiki_stated_count": len(wiki_stated),
            },
        )
        coverage = en.get("coverage") or {}
        coverage_fields = coverage.get("fields") or {}
        expected_field_bools = {
            field: bool(record.get(field))
            for field in COVERAGE_FIELDS
        }
        coverage_ok = (
            set(coverage_fields.keys()) == set(COVERAGE_FIELDS)
            and coverage_fields == expected_field_bools
            and coverage.get("present") == sum(expected_field_bools.values())
            and coverage.get("total") == len(COVERAGE_FIELDS)
            and coverage.get("missing") == [f for f in COVERAGE_FIELDS if not expected_field_bools[f]]
        )
        add_check(
            grounding_checks,
            name,
            "coverage_matches_record",
            coverage_ok,
            expected_field_bools,
            coverage,
        )
        missing_fields = list(en.get("missing_structured_fields") or [])
        coverage_missing = list(coverage.get("missing") or [])
        add_check(
            grounding_checks,
            name,
            "missing_fields_subset_of_coverage",
            set(missing_fields) <= set(coverage_missing),
            "missing_structured_fields subset of coverage.missing",
            {"missing": missing_fields, "coverage": coverage_missing},
        )

        # Localization checks
        add_check(
            localization_checks,
            name,
            "record_identical",
            tr.get("boss") == en.get("boss"),
            "identical structured boss record",
            {"tr": bool(tr.get("boss")), "en": bool(en.get("boss"))},
        )
        add_check(
            localization_checks,
            name,
            "missing_fields_identical",
            tr.get("missing_structured_fields") == en.get("missing_structured_fields"),
            en.get("missing_structured_fields"),
            tr.get("missing_structured_fields"),
        )
        tr_chunks = [r.get("chunk_id") for r in (tr.get("evidence") or {}).get("results") or []]
        en_chunks = [r.get("chunk_id") for r in results]
        add_check(
            localization_checks,
            name,
            "evidence_chunk_ids_identical",
            tr_chunks == en_chunks,
            en_chunks,
            tr_chunks,
        )
        tr_summary = str(tr.get("summary_text") or "")
        en_summary = str(en.get("summary_text") or "")
        entity_type = str(record.get("entity_type") or "boss")
        entity_label = EXPECTED_TR_ENTITY.get(entity_type, entity_type)
        add_check(
            localization_checks,
            name,
            "tr_entity_label_in_summary",
            entity_label in tr_summary,
            entity_label,
            tr_summary[:140],
        )
        expected_missing_labels = [
            EXPECTED_TR_MISSING.get(field, field) for field in missing_fields
        ]
        add_check(
            localization_checks,
            name,
            "tr_missing_labels_in_summary",
            all(label in tr_summary for label in expected_missing_labels),
            expected_missing_labels,
            tr_summary,
        )
        add_check(
            localization_checks,
            name,
            "tr_summary_has_no_english_labels",
            not any(
                token in tr_summary
                for token in ("damage types:", "preparation notes:", "no structured data", "| evidence:")
            ),
            "localized summary labels",
            tr_summary[:200],
        )
        add_check(
            localization_checks,
            name,
            "en_summary_has_missing_fields",
            all(field in en_summary for field in missing_fields),
            missing_fields,
            en_summary[-180:],
        )
        tr_notes = list((tr.get("evidence") or {}).get("notes") or [])
        en_notes = list((en.get("evidence") or {}).get("notes") or [])
        add_check(
            localization_checks,
            name,
            "localized_evidence_notes",
            any(any(marker in note for marker in TR_NOTE_MARKERS) for note in tr_notes)
            and any(any(marker in note for marker in EN_NOTE_MARKERS) for note in en_notes),
            {"tr": list(TR_NOTE_MARKERS), "en": list(EN_NOTE_MARKERS)},
            {"tr_notes": tr_notes[:2], "en_notes": en_notes[:2]},
        )
        tr_derived = tr.get("derived_advice") or []
        en_derived = derived
        localized_derived_ok = len(tr_derived) == len(en_derived) and all(
            tr_item.get("kind") == "derived_heuristic"
            and tr_item.get("basis") == en_item.get("basis")
            and tr_item.get("text") != en_item.get("text")
            and any(ch in str(tr_item.get("text") or "") for ch in "çğıöşüÇĞİÖŞÜ")
            for tr_item, en_item in zip(tr_derived, en_derived, strict=True)
        )
        add_check(
            localization_checks,
            name,
            "tr_derived_advice_localized",
            localized_derived_ok,
            "same count/basis as EN, localized Turkish text",
            {"tr": tr_derived[:2], "en": en_derived[:2]},
        )

    g_pass = sum(1 for check in grounding_checks if check["ok"])
    l_pass = sum(1 for check in localization_checks if check["ok"])
    return {
        "grounding": {
            "bosses": len(names),
            "checks_passed": g_pass,
            "checks_total": len(grounding_checks),
            "pass_rate": wilson_interval(g_pass, len(grounding_checks)),
        },
        "localization": {
            "bosses": len(names),
            "checks_passed": l_pass,
            "checks_total": len(localization_checks),
            "pass_rate": wilson_interval(l_pass, len(localization_checks)),
        },
        "failures": failures,
    }


# --------------------------------------------------------------------------- orchestration


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:  # noqa: BLE001
        return None


def _data_snapshot(paths: Paths) -> dict[str, Any]:
    data_version = None
    try:
        conn = connect(paths)
    except DataNotReadyError:
        conn = None
    if conn is not None:
        try:
            row = conn.execute("SELECT value FROM meta WHERE key='data_version'").fetchone()
            data_version = row[0] if row else None
        finally:
            conn.close()
    kb = get_knowledge_status(paths)
    return {
        "data_version": data_version,
        "knowledge_ready": bool(kb.get("ready")),
        "documents": kb.get("documents"),
        "chunks": kb.get("chunks"),
        "bosses": (kb.get("bosses") or {}).get("count"),
        "knowledge_mode": kb.get("mode"),
    }


def run_evaluation(
    paths: Paths | None = None,
    *,
    gold_dir: str | os.PathLike[str] | None = None,
    suites: list[str] | None = None,
    retrieval_mode: str = "lexical",
    retrieval_file: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Run selected evaluation suites (default: all) and return a JSON-serialisable report."""
    resolved = paths or resolve_paths()
    gold_path = resolve_gold_dir(gold_dir)
    gold = load_gold(gold_path)
    retrieval_override = Path(retrieval_file) if retrieval_file is not None else None
    if retrieval_override is not None:
        gold["retrieval"] = _load_jsonl(retrieval_override)
    selected = suites or ["items", "bosses", "retrieval", "abstention"]
    unknown_suites = [s for s in selected if s not in ("items", "bosses", "retrieval", "abstention")]
    if unknown_suites:
        raise ValueError(
            f"Unknown suite(s): {', '.join(unknown_suites)}. "
            "Valid suites: items, bosses, retrieval, abstention"
        )
    report: dict[str, Any] = {
        "schema": 1,
        "generated_at": utc_now(),
        "exile_mentor_version": __version__,
        "git_commit": _git_commit(),
        "gold_dir": str(gold_path),
        "retrieval_file": str(retrieval_override) if retrieval_override is not None else None,
        "suite_selection": selected,
        "requested_retrieval_mode": retrieval_mode,
        "data": _data_snapshot(resolved),
        "suites": {},
        "failures": [],
    }
    game_conn: sqlite3.Connection | None = None
    kb_conn: sqlite3.Connection | None = None
    try:
        if any(s in selected for s in ("items", "abstention")):
            game_conn = connect(resolved)
        if any(s in selected for s in ("bosses", "retrieval", "abstention")):
            kb_conn = connect_kb(resolved)
        if "items" in selected:
            assert game_conn is not None
            report["suites"]["items"] = evaluate_items(resolved, game_conn, gold["items"])
            report["failures"].extend(report["suites"]["items"].pop("failures"))
        if "bosses" in selected:
            assert kb_conn is not None
            report["suites"]["bosses"] = evaluate_bosses(kb_conn, gold["bosses"])
            report["failures"].extend(report["suites"]["bosses"].pop("failures"))
        if "retrieval" in selected:
            assert kb_conn is not None
            report["suites"]["retrieval"] = evaluate_retrieval(
                resolved, kb_conn, gold["retrieval"], retrieval_mode=retrieval_mode
            )
            report["failures"].extend(report["suites"]["retrieval"].pop("failures"))
        if "abstention" in selected:
            assert game_conn is not None and kb_conn is not None
            report["suites"]["abstention"] = evaluate_abstention(
                resolved, game_conn, kb_conn, gold["abstention"]
            )
            report["failures"].extend(report["suites"]["abstention"].pop("failures"))
        if "bosses" in selected:
            assert kb_conn is not None
            report["suites"]["contracts"] = evaluate_contracts(resolved, kb_conn, gold["bosses"])
            report["failures"].extend(report["suites"]["contracts"].pop("failures"))
    finally:
        if game_conn is not None:
            game_conn.close()
        if kb_conn is not None:
            kb_conn.close()

    report["headline"] = build_headline(report)
    return report


def build_headline(report: dict[str, Any]) -> dict[str, Any]:
    suites = report.get("suites") or {}
    headline: dict[str, Any] = {}
    items = suites.get("items")
    if items:
        headline["item_fact_accuracy"] = items["fact_accuracy"]
        headline["item_case_exact_accuracy"] = items["case_exact_accuracy"]
        headline["item_base_resolution_accuracy"] = items["base_resolution_accuracy"]
        headline["item_line_accuracy"] = items["line_accuracy"]
    bosses = suites.get("bosses")
    if bosses:
        headline["boss_field_accuracy"] = bosses["field_accuracy"]
        headline["boss_record_exact_accuracy"] = bosses["record_exact_accuracy"]
        headline["boss_value_detection"] = bosses["value_detection"]
    retrieval = suites.get("retrieval")
    if retrieval:
        curated = (retrieval.get("by_source") or {}).get("curated")
        primary = curated if curated and curated.get("queries") else retrieval
        headline["retrieval_scope"] = "curated" if primary is curated else "all"
        headline["retrieval_hit_rate_at_1"] = primary["hit_at_1"]
        headline["retrieval_hit_rate_at_5"] = primary["hit_at_5"]
        headline["retrieval_mrr_at_5"] = primary["mrr_at_5"]
        headline["retrieval_ndcg_at_5"] = primary["ndcg_at_5"]
        headline["retrieval_all_hit_rate_at_5"] = retrieval["hit_at_5"]
        headline["retrieval_all_mrr_at_5"] = retrieval["mrr_at_5"]
        headline["retrieval_all_ndcg_at_5"] = retrieval["ndcg_at_5"]
        headline["retrieval_citation_integrity"] = retrieval["citation_integrity"]
        headline["retrieval_mode"] = retrieval.get("retrieval_mode")
        headline["retrieval_requested_mode"] = retrieval.get("requested_retrieval_mode")
    abstention = suites.get("abstention")
    if abstention:
        headline["abstention_case_accuracy"] = abstention["case_pass_accuracy"]
        headline["abstention_check_pass_rate"] = abstention["check_pass_rate"]
    contracts = suites.get("contracts")
    if contracts:
        headline["grounding_pass_rate"] = contracts["grounding"]["pass_rate"]
        headline["localization_pass_rate"] = contracts["localization"]["pass_rate"]
        citation_ok = (retrieval or {}).get("citation_integrity", {}).get("successes")
        citation_total = (retrieval or {}).get("citation_integrity", {}).get("n")
        ground = contracts["grounding"]
        if citation_ok is not None and citation_total:
            combined = wilson_interval(
                citation_ok + ground["checks_passed"], citation_total + ground["checks_total"]
            )
            headline["grounding_citation_pass_rate"] = combined

    # Transparent project-defined composite (0..1); only when all components exist.
    if items and bosses and retrieval and abstention and contracts:
        citation_ok = retrieval["citation_integrity"]["successes"]
        citation_total = retrieval["citation_integrity"]["n"]
        ground = contracts["grounding"]
        ground_pass = (citation_ok + ground["checks_passed"]) / (
            citation_total + ground["checks_total"]
        )
        fact_score = (items["fact_accuracy"]["value"] + bosses["value_detection"]["f1"]) / 2
        retrieval_score = retrieval["ndcg_at_5"]["value"]
        trust_score = (
            abstention["case_pass_accuracy"]["value"]
            + ground_pass
            + contracts["localization"]["pass_rate"]["value"]
        ) / 3
        composite = 0.45 * fact_score + 0.35 * retrieval_score + 0.20 * trust_score
        headline["composite"] = {
            "value": round(composite, 4),
            "weights": {
                "factual_accuracy": 0.45,
                "retrieval_quality": 0.35,
                "evidence_and_trust": 0.20,
            },
            "components": {
                "factual_accuracy": round(fact_score, 4),
                "retrieval_quality_ndcg_at_5": round(retrieval_score, 4),
                "evidence_and_trust": round(trust_score, 4),
            },
        }
    return headline


# --------------------------------------------------------------------------- markdown rendering


def _pct(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{100 * float(value):.1f}%"


def _ci(metric: dict[str, Any] | None) -> str:
    if not metric or metric.get("value") is None:
        return ""
    low, high = metric.get("low"), metric.get("high")
    if low is None or high is None:
        return ""
    return f" [{100 * low:.1f}–{100 * high:.1f}]"


def _num_ci(metric: dict[str, Any] | None) -> str:
    if not metric or metric.get("value") is None:
        return "n/a"
    low, high = metric.get("low"), metric.get("high")
    if low is None or high is None:
        return f"{metric['value']:.3f}"
    return f"{metric['value']:.3f} [{low:.3f}–{high:.3f}]"


def _pct_range(metric: dict[str, Any] | None) -> str:
    if not metric or metric.get("low") is None or metric.get("high") is None:
        return "—"
    return f"{100 * metric['low']:.1f}–{100 * metric['high']:.1f}"


def _num_range(metric: dict[str, Any] | None) -> str:
    if not metric or metric.get("low") is None or metric.get("high") is None:
        return "—"
    return f"{metric['low']:.3f}–{metric['high']:.3f}"


def render_markdown(report: dict[str, Any]) -> str:
    head = report.get("headline") or {}
    suites = report.get("suites") or {}
    data = report.get("data") or {}
    lines: list[str] = []
    lines.append("# ExileMentor Evaluation Report")
    lines.append("")
    lines.append(f"- Generated: `{report.get('generated_at')}`")
    lines.append(
        f"- Package: `{report.get('exile_mentor_version')}` "
        f"(git `{report.get('git_commit') or 'n/a'}`)"
    )
    lines.append(
        f"- Data: game `{data.get('data_version')}`, knowledge "
        f"{data.get('documents')} docs / {data.get('chunks')} chunks / "
        f"{data.get('bosses')} structured records, mode `{data.get('knowledge_mode')}`"
    )
    if head.get("retrieval_mode"):
        lines.append(f"- Retrieval mode measured: `{head['retrieval_mode']}`")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append("| Metric | Score | 95% interval | N | Notes |")
    lines.append("| --- | --- | --- | --- | --- |")
    if head.get("composite"):
        c = head["composite"]
        lines.append(
            f"| **Composite eval score** | **{_pct(c['value'])}** | — | — | "
            "project-defined weighted index; see components below |"
        )
    if "item_fact_accuracy" in head:
        m = head["item_fact_accuracy"]
        lines.append(
            f"| Item fact accuracy (micro) | {_pct(m['value'])} | "
            f"{_pct_range(m)} | {m['n']} assertions | "
            "scalars + per-line mod/unmatched outcomes |"
        )
    if "item_case_exact_accuracy" in head:
        m = head["item_case_exact_accuracy"]
        lines.append(
            f"| Item case exact match | {_pct(m['value'])} | "
            f"{_pct_range(m)} | {m['n']} cases | all assertions for a clipboard item |"
        )
    if "boss_field_accuracy" in head:
        m = head["boss_field_accuracy"]
        lines.append(
            f"| Boss field exact match | {_pct(m['value'])} | "
            f"{_pct_range(m)} | {m['n']} record×field | "
            "damage types, locations, resistances/weaknesses, phases |"
        )
    if "boss_value_detection" in head:
        v = head["boss_value_detection"]
        lines.append(
            f"| Boss value detection F1 | {v['f1']:.3f} | — | "
            f"{v['tp']} TP / {v['fp']} FP / {v['fn']} FN | "
            f"precision {v['precision']:.3f}, recall {v['recall']:.3f} |"
        )
    if "retrieval_hit_rate_at_5" in head:
        m = head["retrieval_hit_rate_at_5"]
        lines.append(
            f"| Retrieval HitRate@5 (curated) | {_pct(m['value'])} | "
            f"{_pct_range(m)} | {m['n']} queries | at least one expected page in top 5; "
            "all/template slice in breakdown |"
        )
        m = head["retrieval_mrr_at_5"]
        lines.append(
            f"| Retrieval MRR@5 (curated) | {m['value']:.3f} | {_num_range(m)} | "
            f"{m['n']} queries | bootstrap CI |"
        )
        m = head["retrieval_ndcg_at_5"]
        lines.append(
            f"| Retrieval nDCG@5 (curated) | {m['value']:.3f} | {_num_range(m)} | "
            f"{m['n']} queries | binary relevance; all/template slice in breakdown |"
        )
    if "abstention_case_accuracy" in head:
        m = head["abstention_case_accuracy"]
        lines.append(
            f"| Abstention / missing-data behavior | {_pct(m['value'])} | "
            f"{_pct_range(m)} | {m['n']} cases | explicit unknown, no fabricated fields |"
        )
    if "grounding_citation_pass_rate" in head:
        m = head["grounding_citation_pass_rate"]
        lines.append(
            f"| Grounding + citation integrity | {_pct(m['value'])} | "
            f"{_pct_range(m)} | {m['n']} checks | citations exist, license/URL present, advice labelled, coverage consistent |"
        )
    if "localization_pass_rate" in head:
        m = head["localization_pass_rate"]
        lines.append(
            f"| Turkish localization consistency | {_pct(m['value'])} | "
            f"{_pct_range(m)} | {m['n']} checks | labels, missing fields, evidence notes, derived advice |"
        )
    if head.get("composite"):
        c = head["composite"]
        lines.append("")
        lines.append(
            "Composite formula: `0.45 × factual accuracy (item fact accuracy and boss value F1) + "
            "0.35 × retrieval nDCG@5 (all queries, including the template slice) + "
            "0.20 × evidence/trust (abstention, grounding, localization)`."
        )
        lines.append(
            f"Components: fact `{_pct(c['components']['factual_accuracy'])}`, "
            f"retrieval `{_pct(c['components']['retrieval_quality_ndcg_at_5'])}`, "
            f"trust `{_pct(c['components']['evidence_and_trust'])}`."
        )
    lines.append("")

    retrieval = suites.get("retrieval")
    if retrieval:
        lines.append("## Retrieval breakdown")
        lines.append("")
        lines.append("| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for lang, m in (retrieval.get("by_lang") or {}).items():
            graded = m.get("graded_ndcg_at_5")
            lines.append(
                f"| lang={lang} | {m['queries']} | {_pct(m['hit_at_1'])} | "
                f"{_pct(m['hit_at_5'])} | {m['mrr_at_5']:.3f} | {m['ndcg_at_5']:.3f} | "
                f"{graded:.3f} |" if isinstance(graded, (int, float)) else
                f"| lang={lang} | {m['queries']} | {_pct(m['hit_at_1'])} | "
                f"{_pct(m['hit_at_5'])} | {m['mrr_at_5']:.3f} | {m['ndcg_at_5']:.3f} | — |"
            )
        for cat, m in (retrieval.get("by_category") or {}).items():
            graded = m.get("graded_ndcg_at_5")
            lines.append(
                f"| category={cat} | {m['queries']} | {_pct(m['hit_at_1'])} | "
                f"{_pct(m['hit_at_5'])} | {m['mrr_at_5']:.3f} | {m['ndcg_at_5']:.3f} | "
                f"{graded:.3f} |" if isinstance(graded, (int, float)) else
                f"| category={cat} | {m['queries']} | {_pct(m['hit_at_1'])} | "
                f"{_pct(m['hit_at_5'])} | {m['mrr_at_5']:.3f} | {m['ndcg_at_5']:.3f} | — |"
            )
        for query_type, m in (retrieval.get("by_query_type") or {}).items():
            graded = m.get("graded_ndcg_at_5")
            lines.append(
                f"| query_type={query_type} | {m['queries']} | {_pct(m['hit_at_1'])} | "
                f"{_pct(m['hit_at_5'])} | {m['mrr_at_5']:.3f} | {m['ndcg_at_5']:.3f} | "
                f"{graded:.3f} |" if isinstance(graded, (int, float)) else
                f"| query_type={query_type} | {m['queries']} | {_pct(m['hit_at_1'])} | "
                f"{_pct(m['hit_at_5'])} | {m['mrr_at_5']:.3f} | {m['ndcg_at_5']:.3f} | — |"
            )
        for source, m in (retrieval.get("by_source") or {}).items():
            graded = (m.get("graded_ndcg_at_5") or {}).get("value")
            graded_cell = f"{graded:.3f}" if isinstance(graded, (int, float)) else "—"
            lines.append(
                f"| source={source} | {m['queries']} | {_pct(m['hit_at_1']['value'])} | "
                f"{_pct(m['hit_at_5']['value'])} | {m['mrr_at_5']['value']:.3f} | "
                f"{m['ndcg_at_5']['value']:.3f} | {graded_cell} |"
            )
        lines.append("")

    bosses = suites.get("bosses")
    if bosses:
        lines.append("## Boss extraction per field")
        lines.append("")
        lines.append("| Field | Exact fields | Field accuracy | Precision | Recall | TP/FP/FN |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for field, stats in (bosses.get("per_field") or {}).items():
            lines.append(
                f"| {field} | {stats['exact']}/{stats['total']} | "
                f"{_pct(stats['field_accuracy'])} | {stats['precision'] if stats['precision'] is not None else 'n/a'} | "
                f"{stats['recall'] if stats['recall'] is not None else 'n/a'} | "
                f"{stats['tp']}/{stats['fp']}/{stats['fn']} |"
            )
        lines.append("")

    items = suites.get("items")
    if items:
        lines.append("## Item cases")
        lines.append("")
        lines.append("| Case | Pass | Correct/Total | Failed checks |")
        lines.append("| --- | --- | --- | --- |")
        for row in items.get("case_results") or []:
            lines.append(
                f"| {row['id']} | {'yes' if row['passed'] else 'no'} | "
                f"{row['correct']}/{row['total']} | {', '.join(row.get('failed_checks') or []) or '—'} |"
            )
        lines.append("")

    abstention = suites.get("abstention")
    if abstention:
        lines.append("## Abstention / safety cases")
        lines.append("")
        lines.append("| Case | Kind | Pass | Failed checks |")
        lines.append("| --- | --- | --- | --- |")
        for row in abstention.get("case_results") or []:
            lines.append(
                f"| {row['id']} | {row.get('kind')} | {'yes' if row['passed'] else 'no'} | "
                f"{', '.join(c['check'] for c in row.get('failed') or []) or '—'} |"
            )
        lines.append("")

    failures = report.get("failures") or []
    lines.append("## Failures / error analysis")
    lines.append("")
    if failures:
        lines.append(f"{len(failures)} check(s) failed:")
        lines.append("")
        for failure in failures[:40]:
            lines.append(
                f"- `{failure.get('suite')}/{failure.get('id')}` "
                f"`{failure.get('check')}`: expected `{str(failure.get('expected'))[:160]}`, "
                f"actual `{str(failure.get('actual'))[:200]}`"
            )
        if len(failures) > 40:
            lines.append(f"- … and {len(failures) - 40} more (see JSON report).")
    else:
        lines.append("No failures on the evaluated gold set.")
    lines.append("")
    lines.append("## Method and limitations")
    lines.append("")
    lines.append(
        "- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, "
        "hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels "
        "for retrieval, and explicit unknown/missing-data cases."
    )
    lines.append(
        "- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier "
        "ranges, hand-checked empty-field boss records, supplementary boss labels from an "
        "independent raw-wikitext MonsterBox/section parser (only independently agreeing "
        "records were added), and retrieval queries split into curated vs template sources. "
        "There is still no human adjudicator or double-annotator agreement."
    )
    lines.append(
        "- This server-side harness evaluates deterministic outputs (facts, citations, "
        "retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge "
        "answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`)."
    )
    lines.append(
        "- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the "
        "`[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics "
        "queries, template queries and an open-ended paraphrase/scenario slice; the curated "
        "subset remains the primary headline and template/open_ended sources are reported "
        "separately in the breakdown. Open-ended queries may carry primary (gain 2) and "
        "secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1)."
    )
    lines.append(
        "- Confidence intervals: Wilson 95% for proportions, deterministic percentile "
        "bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate "
        "because checks within one item are not statistically independent; case-level and "
        "query-level intervals are preferred for headline claims."
    )
    lines.append("")
    return "\n".join(lines) + "\n"
