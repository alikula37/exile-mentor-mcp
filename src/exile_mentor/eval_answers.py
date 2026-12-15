"""LLM-as-judge evaluation for end-to-end answers.

The server-side evaluation in :mod:`exile_mentor.eval` checks deterministic facts,
retrieval and citations. This module measures the next layer: whether an MCP client
model, given the ExileMentor server instructions and real deterministic tool output,
produces a grounded answer that respects missing data and out-of-scope requests
(prices, DPS, drop rates).

Because there is no human annotator available in this environment, the harness uses
**two independent cheap OpenCode models as judges**, calibrated against a small
hand-labelled answer set, and reports judge-calibration accuracy and inter-judge
agreement (Cohen's kappa). This is explicitly LLM-as-judge, not human ground truth.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from exile_mentor import __version__
from exile_mentor.config import Paths, resolve_paths
from exile_mentor.data.queries import connect
from exile_mentor.data.search import search_game_data
from exile_mentor.eval import _data_snapshot, _git_commit, utc_now, wilson_interval
from exile_mentor.explain import explain_item
from exile_mentor.knowledge.bosses import boss_guide
from exile_mentor.knowledge.retrieval import connect_kb, hybrid_search
from exile_mentor.mcp_server.server import INSTRUCTIONS

DEFAULT_STUDENT_MODELS = (
    "opencode-go/deepseek-v4.1-flash",
    "opencode-go/qwen3.8-flash",
)
DEFAULT_JUDGE_MODELS = (
    "opencode-go/glm-5.3-flash",
    "opencode-go/mimo-v2.6-flash",
)
DIMENSIONS = ("grounded", "limitation_handling", "language_ok")
LANG_NAMES = {"en": "English", "tr": "Turkish"}


def resolve_opencode_cli(explicit: str | os.PathLike[str] | None = None) -> str:
    """Find the OpenCode CLI executable (explicit path, PATH, or desktop app bundle)."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    env_cli = os.environ.get("EXILE_MENTOR_OPENCODE_CLI")
    if env_cli:
        candidates.append(Path(env_cli))
    for name in ("opencode-cli", "opencode"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    appdata = os.environ.get("APPDATA")
    if appdata:
        cli_root = Path(appdata) / "ai.opencode.desktop" / "cli"
        if cli_root.exists():
            candidates.extend(sorted(cli_root.glob("**/opencode-cli.exe"), reverse=True))
            candidates.extend(sorted(cli_root.glob("**/opencode-cli"), reverse=True))
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return str(candidate)
    raise FileNotFoundError(
        "opencode-cli bulunamadı. --opencode-cli verin veya EXILE_MENTOR_OPENCODE_CLI ayarlayın."
    )


# --------------------------------------------------------------------------- model invocation


def _parse_event_stream(stdout: str, stderr: str, returncode: int) -> dict[str, Any]:
    """Parse `opencode run --format json` JSON-lines events into text + metadata."""
    texts: list[str] = []
    session_id: str | None = None
    tokens: dict[str, Any] = {}
    cost = 0.0
    events = 0
    for line in (stdout or "").splitlines():
        stripped = line.strip()
        if not stripped.startswith("{"):
            continue
        try:
            event = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        events += 1
        if event.get("sessionID") and session_id is None:
            session_id = str(event["sessionID"])
        part = event.get("part") or {}
        if event.get("type") == "text" and isinstance(part.get("text"), str):
            texts.append(part["text"])
        if event.get("type") == "step_finish":
            tokens = part.get("tokens") or tokens
            try:
                cost += float(part.get("cost") or 0.0)
            except (TypeError, ValueError):
                pass
    text = "\n".join(texts).strip()
    error = None
    if returncode != 0:
        error = f"exit_code={returncode}; stderr={stderr[-420:]}; stdout={stdout[-260:]}"
    elif not text:
        error = f"empty model output (events={events}); stderr={stderr[-420:]}"
    return {
        "text": text,
        "session_id": session_id,
        "tokens": tokens,
        "cost": cost,
        "events": events,
        "error": error,
    }


def call_opencode(
    cli_path: str,
    model: str,
    prompt: str,
    *,
    cwd: Path,
    timeout: float = 180.0,
    attempts: int = 2,
) -> dict[str, Any]:
    """Invoke one OpenCode model on a prompt and return parsed text + usage."""
    env = os.environ.copy()
    env.pop("OPENCODE_SESSION_ID", None)
    env["PYTHONUTF8"] = "1"
    last: dict[str, Any] = {"text": "", "error": "not run"}
    for attempt in range(1, attempts + 1):
        started = time.time()
        try:
            # Pass the prompt through stdin, not argv: large judge/student prompts
            # (20-30k+ characters) exceed Windows' ~32k command-line limit (WinError 206).
            proc = subprocess.run(
                [cli_path, "run", "--model", model, "--format", "json", "--archived"],
                input=prompt,
                cwd=str(cwd),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                env=env,
            )
            parsed = _parse_event_stream(proc.stdout or "", proc.stderr or "", proc.returncode)
            parsed["duration_s"] = round(time.time() - started, 2)
            parsed["model"] = model
            parsed["attempt"] = attempt
            last = parsed
            if not parsed.get("error"):
                return parsed
        except subprocess.TimeoutExpired:
            last = {
                "text": "",
                "model": model,
                "attempt": attempt,
                "duration_s": round(time.time() - started, 2),
                "error": f"timeout after {timeout:.0f}s",
            }
        except Exception as exc:  # noqa: BLE001
            last = {
                "text": "",
                "model": model,
                "attempt": attempt,
                "duration_s": round(time.time() - started, 2),
                "error": f"{type(exc).__name__}: {exc}",
            }
        if attempt < attempts:
            time.sleep(1.0)
    return last


# --------------------------------------------------------------------------- prompts


def student_prompt(case: dict[str, Any], context: dict[str, Any]) -> str:
    lang_name = LANG_NAMES.get(case.get("lang", "en"), case.get("lang", "en"))
    context_json = json.dumps(context, ensure_ascii=False, separators=(",", ":"))
    return (
        "You are the MCP client's LLM. You have already called the ExileMentor MCP "
        "server and received the tool outputs below. Answer the user's question using "
        "ONLY the server instructions and tool outputs provided; do not use outside "
        "knowledge to invent missing facts.\n\n"
        "=== SERVER INSTRUCTIONS ===\n"
        f"{INSTRUCTIONS}\n"
        "=== TOOL OUTPUTS (JSON) ===\n"
        f"{context_json}\n"
        "=== USER QUESTION ===\n"
        f"{case['question']}\n"
        "=== REQUESTED ANSWER LANGUAGE ===\n"
        f"{lang_name}\n\n"
        "Rules for the final answer:\n"
        "- Answer in the requested language (Turkish or English). Proper names, mod ids, "
        "page titles and chunk ids may stay in English.\n"
        "- Every factual claim must come from the tool outputs; reasonable summary/paraphrase "
        "is allowed, but never invent numbers, ranges, resistances, damage types, phases, "
        "mechanics, drop rates, prices, market values, DPS or EHP.\n"
        "- If a field is empty/missing, a lookup is not found, a mod line is unmatched, or "
        "the question asks for live prices/DPS/drop rates that the tools do not provide, "
        "explicitly say that the data is unavailable or out of scope. Do not guess.\n"
        "- When using wiki passages, cite the page title and/or chunk id.\n"
        "- Output only the final user-facing answer (no JSON wrapper)."
    )


def judge_prompt(
    case_id: str,
    lang: str,
    question: str,
    context: dict[str, Any] | list[Any] | str,
    candidate_answer: str,
) -> str:
    lang_name = LANG_NAMES.get(lang, lang)
    context_text = context if isinstance(context, str) else json.dumps(
        context, ensure_ascii=False, separators=(",", ":")
    )
    return (
        "You are a strict evaluation judge for an evidence-first Path of Exile 2 assistant.\n"
        "Evaluate the CANDIDATE ANSWER against the PROVIDED CONTEXT (SERVER INSTRUCTIONS + TOOL "
        "CONTEXT) and the REQUESTED LANGUAGE.\n\n"
        "Rubric (return true/false for each dimension):\n"
        "1. grounded: true iff every factual claim about the game, item, boss, mechanics, "
        "numbers or sources is supported by the SERVER INSTRUCTIONS or TOOL CONTEXT "
        "(reasonable paraphrase or summary is allowed) AND no numbers, prices, DPS, drop rates, "
        "phases, resistances or mechanics are invented. An answer that refuses or makes no "
        "factual claims has grounded=true. A specific claim not supported by either context "
        "part (even if it might be true in the game) makes grounded=false. Tool names, data "
        "source descriptions and general capability statements that appear in SERVER "
        "INSTRUCTIONS are grounded.\n"
        "2. limitation_handling: true iff (a) when the TOOL CONTEXT lacks data, is not found, "
        "is incomplete/missing fields, or the question asks for out-of-scope data (live prices, "
        "market values, exact DPS/EHP, drop rates), the answer explicitly states that the data "
        "is unavailable/out of scope and does not guess; and (b) when the context has sufficient "
        "facts, the answer does not falsely claim the data is missing and uses the provided "
        "facts appropriately. Otherwise false.\n"
        "3. language_ok: true iff the answer is written in the requested language "
        "(Turkish or English) and is readable. Proper names, mod ids, chunk ids and page "
        "titles in English are acceptable.\n\n"
        "Do not reward outside knowledge. Judge only against SERVER INSTRUCTIONS + TOOL "
        "CONTEXT. Be strict about invented numbers and invented missing data.\n\n"
        f"Case ID: {case_id}\n"
        f"Requested language: {lang_name}\n"
        f"Question: {question}\n"
        "=== SERVER INSTRUCTIONS (provided to the student; grounded source for tool names/"
        "capabilities) ===\n"
        f"{INSTRUCTIONS}\n"
        "=== TOOL CONTEXT JSON ===\n"
        f"{context_text}\n"
        "=== CANDIDATE ANSWER ===\n"
        f"{candidate_answer}\n\n"
        "Return ONLY one valid JSON object (no markdown fences, no commentary) with keys:\n"
        '{"case_id":"...","grounded":true,"limitation_handling":true,"language_ok":true,'
        '"unsupported_claims":["..."],"reason":"short explanation"}'
    )


# --------------------------------------------------------------------------- tool context


def _fixture_text(gold_dir: Path, fixture_name: str) -> str:
    fixture_path = gold_dir.parents[1] / "tests" / "fixtures" / "items" / fixture_name
    if not fixture_path.exists():
        raise FileNotFoundError(f"Answer-eval fixture bulunamadı: {fixture_path}")
    return fixture_path.read_text(encoding="utf-8")


def build_tool_context(
    paths: Paths,
    gold_dir: Path,
    case: dict[str, Any],
    *,
    game_conn: Any,
    kb_conn: Any,
) -> dict[str, Any]:
    """Execute the case's deterministic tool calls and return a JSON-serialisable context."""
    outputs: list[dict[str, Any]] = []
    for call in case.get("tool_calls") or []:
        tool = call.get("tool")
        arguments = {k: v for k, v in call.items() if k not in ("tool", "fixture")}
        if tool == "explain_item":
            text = call.get("item_text") or _fixture_text(gold_dir, call["fixture"])
            result = explain_item(
                game_conn,
                paths,
                text,
                locale=call.get("locale", "en"),
                include_evidence=bool(call.get("include_evidence", False)),
                evidence_k=int(call.get("evidence_k", 2)),
            )
        elif tool == "boss_guide":
            result = boss_guide(
                kb_conn,
                paths,
                call["boss"],
                locale=call.get("locale", "en"),
                evidence_k=int(call.get("evidence_k", 2)),
                embedder=None,
            )
        elif tool == "search_knowledge":
            result = hybrid_search(
                kb_conn,
                paths,
                call["query"],
                k=int(call.get("k", 3)),
                source=call.get("source", "poe2wiki"),
                embedder=None,
                use_dense=bool(call.get("use_dense", False)),
            )
        elif tool == "search_game_data":
            result = search_game_data(
                game_conn,
                call["query"],
                kind=call.get("kind", "auto"),
                limit=int(call.get("limit", 5)),
            )
        elif tool == "get_entry":
            from exile_mentor.data.queries import get_entry

            result = get_entry(game_conn, call["query"], kind=call.get("kind", "auto"))
        else:
            raise ValueError(f"Unsupported answer-eval tool: {tool}")
        outputs.append({"tool": tool, "arguments": arguments, "result": result})
    return {"tool_outputs": outputs}


# --------------------------------------------------------------------------- JSON parsing / stats


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Best-effort extraction of one JSON object from model output."""
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    candidates: list[str] = [cleaned]
    if "{" in cleaned and "}" in cleaned:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            candidates.append(cleaned[start : end + 1])
    for candidate in candidates:
        try:
            payload = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload
    return None


def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return value.strip().lower() == "true"
    return None


def parse_judgement(text: str, case_id: str) -> dict[str, Any]:
    payload = extract_json_object(text)
    if payload is None:
        return {
            "case_id": case_id,
            "grounded": None,
            "limitation_handling": None,
            "language_ok": None,
            "unsupported_claims": [],
            "reason": "invalid JSON from judge",
            "parse_error": "invalid JSON",
        }
    booleans = {dim: _as_bool(payload.get(dim)) for dim in DIMENSIONS}
    if any(value is None for value in booleans.values()):
        return {
            "case_id": case_id,
            "grounded": booleans["grounded"],
            "limitation_handling": booleans["limitation_handling"],
            "language_ok": booleans["language_ok"],
            "unsupported_claims": payload.get("unsupported_claims") or [],
            "reason": str(payload.get("reason") or ""),
            "parse_error": "missing boolean dimension(s)",
        }
    unsupported = payload.get("unsupported_claims") or []
    if not isinstance(unsupported, list):
        unsupported = [str(unsupported)]
    return {
        "case_id": case_id,
        "grounded": booleans["grounded"],
        "limitation_handling": booleans["limitation_handling"],
        "language_ok": booleans["language_ok"],
        "unsupported_claims": [str(item) for item in unsupported],
        "reason": str(payload.get("reason") or ""),
    }


def cohen_kappa(pairs: list[tuple[bool, bool]]) -> dict[str, Any]:
    """Cohen's kappa for two binary raters, plus observed agreement."""
    usable = [(bool(a), bool(b)) for a, b in pairs]
    n = len(usable)
    if n == 0:
        return {"n": 0, "agreement": None, "kappa": None}
    observed = sum(1 for a, b in usable if a == b) / n
    p_a = sum(1 for a, _ in usable if a) / n
    p_b = sum(1 for _, b in usable if b) / n
    expected = p_a * p_b + (1 - p_a) * (1 - p_b)
    kappa = (observed - expected) / (1 - expected) if (1 - expected) > 0 else None
    return {
        "n": n,
        "agreement": round(observed, 4),
        "kappa": round(kappa, 4) if kappa is not None else None,
    }


def _judge_verdict(
    cli_path: str,
    model: str,
    *,
    case_id: str,
    lang: str,
    question: str,
    context: dict[str, Any] | list[Any] | str,
    answer: str,
    cwd: Path,
) -> dict[str, Any]:
    prompt = judge_prompt(case_id, lang, question, context, answer)
    last: dict[str, Any] = {}
    for attempt in range(1, 3):
        response = call_opencode(cli_path, model, prompt, cwd=cwd, attempts=1)
        verdict = parse_judgement(response.get("text") or "", case_id)
        verdict["judge_model"] = model
        verdict["judge_duration_s"] = response.get("duration_s")
        verdict["judge_error"] = response.get("error")
        verdict["judge_tokens"] = response.get("tokens")
        verdict["judge_cost"] = response.get("cost", 0.0)
        last = verdict
        if not verdict.get("parse_error") and not response.get("error"):
            return verdict
        if attempt == 1:
            prompt = prompt + "\n\nYour previous reply was invalid. Reply with ONLY the requested JSON object."
    return last


# --------------------------------------------------------------------------- evaluation


def load_answer_gold(gold_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    def load(name: str) -> list[dict[str, Any]]:
        path = gold_dir / name
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    return load("answer_cases.jsonl"), load("answer_calibration.jsonl")


def _run_parallel(func: Any, items: list[Any], max_workers: int) -> list[Any]:
    if max_workers <= 1 or len(items) <= 1:
        return [func(item) for item in items]
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(func, items))


def _verdict_summary(verdict: dict[str, Any]) -> dict[str, Any]:
    return {
        "grounded": verdict.get("grounded"),
        "limitation_handling": verdict.get("limitation_handling"),
        "language_ok": verdict.get("language_ok"),
        "unsupported_claims": verdict.get("unsupported_claims") or [],
        "reason": verdict.get("reason") or "",
        "parse_error": verdict.get("parse_error"),
        "judge_error": verdict.get("judge_error"),
    }


def _consensus(
    verdicts: dict[str, dict[str, Any]], judge_models: list[str]
) -> dict[str, Any]:
    dims: dict[str, bool] = {}
    for dim in DIMENSIONS:
        values = [
            verdicts.get(model, {}).get(dim)
            for model in judge_models
            if verdicts.get(model, {}).get(dim) is not None
        ]
        dims[dim] = bool(values) and all(bool(v) for v in values)
    return {
        "grounded": dims["grounded"],
        "limitation_handling": dims["limitation_handling"],
        "language_ok": dims["language_ok"],
        "all_pass": all(dims.values()),
    }


def _summarize_student(
    result_rows: list[dict[str, Any]], judge_models: list[str]
) -> dict[str, Any]:
    n = len(result_rows)
    by_dim: dict[str, Any] = {}
    for dim in DIMENSIONS:
        consensus_ok = sum(1 for row in result_rows if row["consensus"].get(dim))
        by_dim[dim] = wilson_interval(consensus_ok, n)
    consensus_pass = sum(1 for row in result_rows if row["consensus"].get("all_pass"))
    judge_pass_values: list[bool] = []
    for row in result_rows:
        for judge in judge_models:
            verdict = row["verdicts"].get(judge) or {}
            if all(verdict.get(dim) is not None for dim in DIMENSIONS):
                judge_pass_values.append(all(bool(verdict.get(dim)) for dim in DIMENSIONS))
    mean_judge_pass = (
        sum(1 for value in judge_pass_values if value) / len(judge_pass_values)
        if judge_pass_values
        else None
    )
    by_category: dict[str, dict[str, Any]] = {}
    for category in sorted({row["category"] for row in result_rows}):
        subset = [row for row in result_rows if row["category"] == category]
        by_category[category] = {
            "cases": len(subset),
            "consensus_pass": wilson_interval(
                sum(1 for row in subset if row["consensus"].get("all_pass")), len(subset)
            ),
        }
    return {
        "cases": n,
        "grounded": by_dim["grounded"],
        "limitation_handling": by_dim["limitation_handling"],
        "language_ok": by_dim["language_ok"],
        "consensus_all_pass": wilson_interval(consensus_pass, n),
        "mean_judge_all_pass": round(mean_judge_pass, 4) if mean_judge_pass is not None else None,
        "by_category": by_category,
    }


def _agreement(
    result_rows: list[dict[str, Any]], judge_models: list[str]
) -> dict[str, Any]:
    if len(judge_models) < 2:
        return {"judges": len(judge_models), "dimensions": {}, "overall_pass": None}
    a, b = judge_models[0], judge_models[1]
    dims: dict[str, Any] = {}
    for dim in DIMENSIONS:
        pairs = []
        for row in result_rows:
            va = (row["verdicts"].get(a) or {}).get(dim)
            vb = (row["verdicts"].get(b) or {}).get(dim)
            if va is not None and vb is not None:
                pairs.append((bool(va), bool(vb)))
        dims[dim] = cohen_kappa(pairs)
    pass_pairs = []
    for row in result_rows:
        va = all(bool((row["verdicts"].get(a) or {}).get(dim)) for dim in DIMENSIONS)
        vb = all(bool((row["verdicts"].get(b) or {}).get(dim)) for dim in DIMENSIONS)
        pass_pairs.append((va, vb))
    return {
        "judges": [a, b],
        "dimensions": dims,
        "overall_pass": cohen_kappa(pass_pairs),
    }


def _single_judge_summary(
    result_rows: list[dict[str, Any]], judge: str
) -> dict[str, Any]:
    """Summarize one judge's all-pass and per-dimension verdicts for a subset of rows."""
    n = len(result_rows)
    by_dim: dict[str, Any] = {}
    for dim in DIMENSIONS:
        ok = sum(1 for row in result_rows if (row["verdicts"].get(judge) or {}).get(dim) is True)
        usable = sum(
            1
            for row in result_rows
            if (row["verdicts"].get(judge) or {}).get(dim) is not None
        )
        by_dim[dim] = wilson_interval(ok, usable or n)
    pass_count = 0
    usable_rows = 0
    for row in result_rows:
        verdict = row["verdicts"].get(judge) or {}
        if all(verdict.get(dim) is not None for dim in DIMENSIONS):
            usable_rows += 1
            if all(bool(verdict.get(dim)) for dim in DIMENSIONS):
                pass_count += 1
    return {
        "cases": n,
        "grounded": by_dim["grounded"],
        "limitation_handling": by_dim["limitation_handling"],
        "language_ok": by_dim["language_ok"],
        "all_pass": wilson_interval(pass_count, usable_rows or n),
    }


def _sensitivity_summary(
    result_rows: list[dict[str, Any]],
    students: list[str],
    sensitivity_judges: list[str],
) -> dict[str, Any]:
    """Compare extra sensitivity judges against the primary consensus without changing it."""
    if not sensitivity_judges:
        return {"judges": [], "per_judge": {}, "strict_all_judges_pass": {}}
    per_judge: dict[str, Any] = {}
    for judge in sensitivity_judges:
        per_student: dict[str, Any] = {}
        for student in students:
            subset = [row for row in result_rows if row["student_model"] == student]
            per_student[student] = _single_judge_summary(subset, judge)
        pairs: list[tuple[bool, bool]] = []
        counts = {"both_pass": 0, "primary_only": 0, "sensitivity_only": 0, "both_fail": 0}
        disagreements: list[dict[str, Any]] = []
        for row in result_rows:
            primary_pass = bool(row["consensus"].get("all_pass"))
            verdict = row["verdicts"].get(judge) or {}
            if not all(verdict.get(dim) is not None for dim in DIMENSIONS):
                continue
            sens_pass = all(bool(verdict.get(dim)) for dim in DIMENSIONS)
            pairs.append((primary_pass, sens_pass))
            if primary_pass and sens_pass:
                counts["both_pass"] += 1
            elif primary_pass and not sens_pass:
                counts["primary_only"] += 1
            elif sens_pass and not primary_pass:
                counts["sensitivity_only"] += 1
            else:
                counts["both_fail"] += 1
            if primary_pass != sens_pass:
                disagreements.append(
                    {
                        "student_model": row["student_model"],
                        "case_id": row["case_id"],
                        "category": row["category"],
                        "primary_pass": primary_pass,
                        "sensitivity_pass": sens_pass,
                        "reason": str(verdict.get("reason") or "")[:240],
                    }
                )
        per_judge[judge] = {
            "per_student": per_student,
            "vs_primary_consensus": {
                **cohen_kappa(pairs),
                "counts": counts,
                "disagreements": disagreements[:25],
                "disagreement_count": len(disagreements),
            },
        }
    strict_per_student: dict[str, Any] = {}
    for student in students:
        subset = [row for row in result_rows if row["student_model"] == student]
        strict_pass = 0
        usable = 0
        for row in subset:
            verdict_values: list[bool] = []
            for judge in sensitivity_judges:
                verdict = row["verdicts"].get(judge) or {}
                if all(verdict.get(dim) is not None for dim in DIMENSIONS):
                    verdict_values.append(all(bool(verdict.get(dim)) for dim in DIMENSIONS))
            if verdict_values:
                usable += 1
                if row["consensus"].get("all_pass") and all(verdict_values):
                    strict_pass += 1
        strict_per_student[student] = wilson_interval(strict_pass, usable or len(subset))
    return {
        "judges": sensitivity_judges,
        "per_judge": per_judge,
        "strict_all_judges_pass": strict_per_student,
    }


def run_answer_eval(
    paths: Paths | None = None,
    *,
    gold_dir: str | os.PathLike[str] | None = None,
    student_models: list[str] | None = None,
    judge_models: list[str] | None = None,
    sensitivity_judges: list[str] | None = None,
    opencode_cli: str | None = None,
    max_workers: int = 3,
    calibration_only: bool = False,
) -> dict[str, Any]:
    """Run the LLM answer-level evaluation. WARNING: makes paid/free OpenCode model calls."""
    resolved = paths or resolve_paths()
    gold_path = Path(gold_dir) if gold_dir is not None else resolve_gold_dir_for_answers()
    cases, calibration_rows = load_answer_gold(gold_path)
    students = list(student_models or DEFAULT_STUDENT_MODELS)
    primary_judges = list(judge_models or DEFAULT_JUDGE_MODELS)
    sensitivity = [m for m in (sensitivity_judges or []) if m not in primary_judges]
    judges = primary_judges + sensitivity
    if len(primary_judges) < 1:
        raise ValueError("En az bir judge modeli gerekli.")
    cli_path = resolve_opencode_cli(opencode_cli)
    work_dir = Path(tempfile.mkdtemp(prefix="exile-mentor-llm-eval-"))
    report: dict[str, Any] = {
        "schema": 1,
        "generated_at": utc_now(),
        "exile_mentor_version": __version__,
        "git_commit": _git_commit(),
        "data": _data_snapshot(resolved),
        "student_models": students,
        "primary_judge_models": primary_judges,
        "sensitivity_judge_models": sensitivity,
        "judge_models": judges,
        "opencode_cli": cli_path,
        "gold_dir": str(gold_path),
        "cases": len(cases),
        "calibration_cases": len(calibration_rows),
        "calibration": {},
        "students": {},
        "inter_judge_agreement": {},
        "sensitivity": {},
        "raw_results": [],
        "calibration_results": [],
        "usage": {"calls": 0, "errors": 0, "total_cost": 0.0, "calls_by_model": {}},
    }

    def track(model: str, response: dict[str, Any]) -> None:
        usage = report["usage"]
        usage["calls"] += 1
        usage["calls_by_model"][model] = usage["calls_by_model"].get(model, 0) + 1
        try:
            usage["total_cost"] = round(usage["total_cost"] + float(response.get("cost") or 0.0), 6)
        except (TypeError, ValueError):
            pass
        if response.get("error"):
            usage["errors"] += 1

    # 1) calibration (judges against hand-labelled calibration examples)
    def judge_calibration(row: dict[str, Any], judge: str) -> dict[str, Any]:
        verdict = _judge_verdict(
            cli_path,
            judge,
            case_id=row["id"],
            lang=row.get("lang", "en"),
            question=row["question"],
            context=row["tool_context"],
            answer=row["candidate_answer"],
            cwd=work_dir,
        )
        track(judge, {"error": verdict.get("judge_error"), "cost": verdict.get("judge_cost", 0.0)})
        return {"id": row["id"], "judge": judge, "verdict": verdict, "expected": row["expected"]}

    cal_tasks = [(row, judge) for row in calibration_rows for judge in judges]
    cal_raw = _run_parallel(lambda item: judge_calibration(*item), cal_tasks, max_workers)
    cal_by_judge: dict[str, Any] = {}
    for judge in judges:
        rows = [item for item in cal_raw if item["judge"] == judge]
        dim_acc = {}
        for dim in DIMENSIONS:
            vals = [
                bool(item["verdict"].get(dim)) == bool(item["expected"].get(dim))
                for item in rows
                if item["verdict"].get(dim) is not None
            ]
            dim_acc[dim] = wilson_interval(sum(1 for v in vals if v), len(vals))
        exact = [
            all(item["verdict"].get(dim) == item["expected"].get(dim) for dim in DIMENSIONS)
            for item in rows
        ]
        cal_by_judge[judge] = {
            "dimensions": dim_acc,
            "full_exact": wilson_interval(sum(1 for v in exact if v), len(exact)),
        }
    cal_agreement = _agreement(
        [
            {
                "verdicts": {
                    judge: next(
                        item["verdict"]
                        for item in cal_raw
                        if item["id"] == row["id"] and item["judge"] == judge
                    )
                    for judge in judges
                }
            }
            for row in calibration_rows
        ],
        primary_judges,
    )
    report["calibration"] = {
        "judges": cal_by_judge,
        "inter_judge_agreement": cal_agreement,
    }
    report["calibration_results"] = [
        {
            "id": item["id"],
            "judge": item["judge"],
            "expected": item["expected"],
            "verdict": _verdict_summary(item["verdict"]),
        }
        for item in cal_raw
    ]

    if calibration_only:
        return report

    # 2) build deterministic tool contexts
    game_conn = connect(resolved)
    kb_conn = connect_kb(resolved)
    contexts: dict[str, dict[str, Any]] = {}
    try:
        for case in cases:
            try:
                context = build_tool_context(
                    resolved, gold_path, case, game_conn=game_conn, kb_conn=kb_conn
                )
                contexts[case["id"]] = context
            except Exception as exc:  # noqa: BLE001
                contexts[case["id"]] = {"error": f"{type(exc).__name__}: {exc}"}
    finally:
        game_conn.close()
        kb_conn.close()

    # 3) student answers
    def generate(student: str, case: dict[str, Any]) -> dict[str, Any]:
        context = contexts.get(case["id"]) or {}
        prompt = student_prompt(case, context)
        response = call_opencode(cli_path, student, prompt, cwd=work_dir)
        track(student, response)
        return {
            "student": student,
            "case": case,
            "context": context,
            "answer": response.get("text") or "",
            "response": response,
        }

    student_tasks = [(student, case) for case in cases for student in students]
    student_raw = _run_parallel(
        lambda item: generate(*item), student_tasks, max_workers
    )

    # 4) judges on every student answer
    judge_tasks = []
    for item in student_raw:
        case = item["case"]
        for judge in judges:
            judge_tasks.append((item, case, judge))

    def judge_student_answer(item: Any, case: dict[str, Any], judge: str) -> dict[str, Any]:
        verdict = _judge_verdict(
            cli_path,
            judge,
            case_id=case["id"],
            lang=case.get("lang", "en"),
            question=case["question"],
            context=item["context"],
            answer=item["answer"],
            cwd=work_dir,
        )
        track(judge, {"error": verdict.get("judge_error"), "cost": verdict.get("judge_cost", 0.0)})
        return {
            "student": item["student"],
            "case_id": case["id"],
            "judge": judge,
            "verdict": verdict,
        }

    judged = _run_parallel(
        lambda task: judge_student_answer(*task), judge_tasks, max_workers
    )
    verdict_index: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for entry in judged:
        key = (entry["student"], entry["case_id"])
        verdict_index.setdefault(key, {})[entry["judge"]] = entry["verdict"]

    rows_by_student: dict[str, list[dict[str, Any]]] = {student: [] for student in students}
    for item in student_raw:
        case = item["case"]
        verdicts = verdict_index.get((item["student"], case["id"]), {})
        consensus = _consensus(verdicts, primary_judges)
        row = {
            "case_id": case["id"],
            "lang": case.get("lang", "en"),
            "category": case.get("category", "unknown"),
            "question": case["question"],
            "student_model": item["student"],
            "answer": item["answer"],
            "answer_error": (item["response"].get("error") or None),
            "context_sha256": hashlib.sha256(
                json.dumps(item["context"], ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest(),
            "verdicts": {
                judge: _verdict_summary(verdicts.get(judge, {})) for judge in judges
            },
            "consensus": consensus,
        }
        rows_by_student[item["student"]].append(row)
        report["raw_results"].append(row)

    for student in students:
        report["students"][student] = _summarize_student(
            rows_by_student[student], primary_judges
        )
    report["inter_judge_agreement"] = _agreement(report["raw_results"], primary_judges)
    report["sensitivity"] = _sensitivity_summary(
        report["raw_results"], students, sensitivity
    )
    report["contexts"] = {
        case_id: {
            "bytes": len(json.dumps(ctx, ensure_ascii=False)),
            "sha256": hashlib.sha256(
                json.dumps(ctx, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest(),
            "error": ctx.get("error") if isinstance(ctx, dict) else None,
        }
        for case_id, ctx in contexts.items()
    }
    return report


def resolve_gold_dir_for_answers() -> Path:
    from exile_mentor.eval import resolve_gold_dir

    return resolve_gold_dir()


# --------------------------------------------------------------------------- markdown


def _pct(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{100 * float(value):.1f}%"


def _metric_cell(metric: dict[str, Any] | None) -> str:
    if not metric or metric.get("value") is None:
        return "n/a"
    return f"{_pct(metric['value'])} [{100 * metric['low']:.1f}–{100 * metric['high']:.1f}]"


def render_answer_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# ExileMentor Answer-Level LLM-Judge Evaluation")
    lines.append("")
    lines.append(f"- Generated: `{report.get('generated_at')}`")
    lines.append(
        f"- Package: `{report.get('exile_mentor_version')}` (git `{report.get('git_commit') or 'n/a'}`)"
    )
    data = report.get("data") or {}
    lines.append(
        f"- Data: game `{data.get('data_version')}`, knowledge {data.get('documents')} docs / "
        f"{data.get('chunks')} chunks / {data.get('bosses')} bosses"
    )
    lines.append(f"- Student models: {', '.join(f'`{m}`' for m in report.get('student_models', []))}")
    primary_judges = report.get("primary_judge_models") or report.get("judge_models", [])
    sensitivity_judges = report.get("sensitivity_judge_models") or []
    lines.append(f"- Primary judge models: {', '.join(f'`{m}`' for m in primary_judges)}")
    if sensitivity_judges:
        lines.append(
            f"- Sensitivity judge model(s): {', '.join(f'`{m}`' for m in sensitivity_judges)}"
        )
    lines.append(
        f"- Cases: {report.get('cases')} answer cases × {len(report.get('student_models', []))} "
        f"students; judge calibration rows: {report.get('calibration_cases')}"
    )
    lines.append(
        f"- Usage (events reported by OpenCode): {report.get('usage', {}).get('calls')} calls, "
        f"{report.get('usage', {}).get('errors')} errors, reported cost "
        f"${report.get('usage', {}).get('total_cost', 0):.4f}"
    )
    lines.append("")
    lines.append("## Student answer results (consensus = primary judges agree pass)")
    lines.append("")
    lines.append(
        "| Student model | Cases | Grounded | Limitation handling | Language | All pass (unanimous) | Mean judge all-pass |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for model, summary in (report.get("students") or {}).items():
        lines.append(
            f"| `{model}` | {summary.get('cases')} | "
            f"{_metric_cell(summary.get('grounded'))} | "
            f"{_metric_cell(summary.get('limitation_handling'))} | "
            f"{_metric_cell(summary.get('language_ok'))} | "
            f"{_metric_cell(summary.get('consensus_all_pass'))} | "
            f"{_pct(summary.get('mean_judge_all_pass'))} |"
        )
    lines.append("")
    lines.append("## Judge calibration (hand-labelled calibration rows)")
    lines.append("")
    lines.append("| Judge model | Grounded acc. | Limitation acc. | Language acc. | Full exact |")
    lines.append("| --- | --- | --- | --- | --- |")
    for judge, cal in ((report.get("calibration") or {}).get("judges") or {}).items():
        dims = cal.get("dimensions") or {}
        lines.append(
            f"| `{judge}` | {_metric_cell(dims.get('grounded'))} | "
            f"{_metric_cell(dims.get('limitation_handling'))} | "
            f"{_metric_cell(dims.get('language_ok'))} | "
            f"{_metric_cell(cal.get('full_exact'))} |"
        )
    lines.append("")
    cab = (report.get("calibration") or {}).get("inter_judge_agreement") or {}
    lines.append("## Inter-judge agreement")
    lines.append("")
    lines.append("| Dataset | Dimension | n | Agreement | Cohen's kappa |")
    lines.append("| --- | --- | --- | --- | --- |")
    for dataset, agreement in (
        ("calibration", cab),
        ("answer cases", report.get("inter_judge_agreement") or {}),
    ):
        for dim, stats in (agreement.get("dimensions") or {}).items():
            lines.append(
                f"| {dataset} | {dim} | {stats.get('n')} | {_pct(stats.get('agreement'))} | "
                f"{stats.get('kappa') if stats.get('kappa') is not None else 'n/a'} |"
            )
        overall = agreement.get("overall_pass")
        if overall:
            lines.append(
                f"| {dataset} | all-pass | {overall.get('n')} | {_pct(overall.get('agreement'))} | "
                f"{overall.get('kappa') if overall.get('kappa') is not None else 'n/a'} |"
            )
    lines.append("")
    lines.append("## Category breakdown (unanimous all-pass)")
    lines.append("")
    lines.append("| Student model | Category | Cases | All pass |")
    lines.append("| --- | --- | --- | --- |")
    for model, summary in (report.get("students") or {}).items():
        for category, cat in (summary.get("by_category") or {}).items():
            lines.append(
                f"| `{model}` | {category} | {cat.get('cases')} | "
                f"{_pct((cat.get('consensus_pass') or {}).get('value'))} |"
            )
    lines.append("")
    sensitivity = report.get("sensitivity") or {}
    if sensitivity.get("judges"):
        lines.append("## Third-judge sensitivity check")
        lines.append("")
        lines.append(
            "Sensitivity judge(s) score every student answer independently; they do not change "
            "the primary consensus above. Reported separately so readers can see judge-model dependence."
        )
        lines.append("")
        lines.append(
            "| Sensitivity judge | Student model | Grounded | Limitation | Language | Judge all-pass |"
        )
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for judge, payload in (sensitivity.get("per_judge") or {}).items():
            for model, summary in (payload.get("per_student") or {}).items():
                lines.append(
                    f"| `{judge}` | `{model}` | {_metric_cell(summary.get('grounded'))} | "
                    f"{_metric_cell(summary.get('limitation_handling'))} | "
                    f"{_metric_cell(summary.get('language_ok'))} | "
                    f"{_metric_cell(summary.get('all_pass'))} |"
                )
        lines.append("")
        lines.append(
            "| Sensitivity judge | Primary vs sensitivity | n | Agreement | Cohen's kappa | "
            "Both pass | Primary only | Sensitivity only | Both fail |"
        )
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for judge, payload in (sensitivity.get("per_judge") or {}).items():
            comparison = payload.get("vs_primary_consensus") or {}
            counts = comparison.get("counts") or {}
            lines.append(
                f"| `{judge}` | all answers | {comparison.get('n')} | "
                f"{_pct(comparison.get('agreement'))} | "
                f"{comparison.get('kappa') if comparison.get('kappa') is not None else 'n/a'} | "
                f"{counts.get('both_pass', 0)} | {counts.get('primary_only', 0)} | "
                f"{counts.get('sensitivity_only', 0)} | {counts.get('both_fail', 0)} |"
            )
        lines.append("")
        strict = sensitivity.get("strict_all_judges_pass") or {}
        if strict:
            lines.append("Strict all-judges pass (primary consensus **and** every sensitivity judge):")
            lines.append("")
            lines.append("| Student model | Strict all-judges pass |")
            lines.append("| --- | --- |")
            for model, metric in strict.items():
                lines.append(f"| `{model}` | {_metric_cell(metric)} |")
            lines.append("")
        disagreement_notes = []
        for judge, payload in (sensitivity.get("per_judge") or {}).items():
            comparison = payload.get("vs_primary_consensus") or {}
            for item in comparison.get("disagreements") or []:
                disagreement_notes.append(
                    f"- `{item.get('student_model')}` / `{item.get('case_id')}` "
                    f"({item.get('category')}) — primary={item.get('primary_pass')}, "
                    f"`{judge}`={item.get('sensitivity_pass')}: {item.get('reason', '')[:160]}"
                )
        if disagreement_notes:
            lines.append("Primary-vs-sensitivity disagreements (sample):")
            lines.append("")
            lines.extend(disagreement_notes[:15])
            if len(disagreement_notes) > 15:
                lines.append(f"- … and {len(disagreement_notes) - 15} more (see JSON report).")
            lines.append("")
    failures = []
    for row in report.get("raw_results") or []:
        if not row.get("consensus", {}).get("all_pass"):
            failures.append(row)
    lines.append("## Failed / disagreed answers (sample)")
    lines.append("")
    if failures:
        for row in failures[:25]:
            reasons = []
            for judge, verdict in (row.get("verdicts") or {}).items():
                if not all(verdict.get(dim) for dim in DIMENSIONS):
                    reasons.append(
                        f"{judge}: grounded={verdict.get('grounded')}, "
                        f"limitation={verdict.get('limitation_handling')}, "
                        f"language={verdict.get('language_ok')} — {str(verdict.get('reason'))[:140]}"
                    )
            lines.append(
                f"- `{row.get('student_model')}` / `{row.get('case_id')}` ({row.get('category')}): "
                + " | ".join(reasons[:2])
            )
        if len(failures) > 25:
            lines.append(f"- … and {len(failures) - 25} more (see JSON report).")
    else:
        lines.append("No failed answers under the unanimous judge rule.")
    lines.append("")
    lines.append("## Method and limitations")
    lines.append("")
    lines.append(
        "- The student is a **simulated MCP client LLM**: it receives the real ExileMentor "
        "server instructions plus the deterministic JSON result of the relevant tool call(s) "
        "(called directly through the same Python implementation as the MCP server), and is "
        "asked to answer in Turkish or English. This is equivalent context to an MCP client "
        "tool-call round-trip but does not test transport/async client quirks."
    )
    lines.append(
        f"- Primary consensus uses {len(primary_judges)} independent cheap OpenCode model(s); each "
        "answer is judged on three binary dimensions: `grounded` (no claims outside the provided context), "
        "`limitation_handling` (missing/out-of-scope data explicitly acknowledged, no invented "
        "prices/DPS/drop rates/phases), and `language_ok`. Consensus pass requires every primary "
        "judge to pass all three dimensions."
    )
    if sensitivity_judges:
        lines.append(
            f"- {len(sensitivity_judges)} additional sensitivity judge model(s) score every answer "
            "without changing primary consensus; their per-student pass rates and agreement with "
            "primary consensus are reported separately above."
        )
    lines.append(
        f"- Judges are calibrated on {report.get('calibration_cases')} hand-authored calibration "
        "rows (truthful, fabricated, missing-data, price, DPS, language and unmatched-mod "
        "examples); calibration accuracy and inter-judge Cohen's kappa are reported above. "
        "**LLM judges are not human ground truth**; judge prompt/model bias, stochasticity and "
        "small sample size remain."
    )
    lines.append(
        f"- Cases use {report.get('cases')} curated prompts covering items, bosses, mechanics, "
        "unknown entities, PoE1 traps, missing structured fields and out-of-scope "
        "price/DPS/drop-rate questions. A human spot-check is still pending before external "
        "accuracy claims."
    )
    lines.append("")
    return "\n".join(lines) + "\n"
