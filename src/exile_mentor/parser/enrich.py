"""Attach data-kernel facts to a parsed clipboard item.

Given a :class:`~exile_mentor.parser.item_text.ParsedItem` and a read-only
SQLite connection, this module:

1. resolves the item's base type against ``base_items``;
2. matches every parsed mod line to a RePoE mod record using the normalised
   ``#`` template plus numeric roll checks;
3. attaches per-base tier, family size, required level and display text;
4. marks lines that cannot be matched, with an explicit reason instead of a
   guess.
"""

from __future__ import annotations

import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from exile_mentor.data.queries import pool_tiers, resolve_base, stats_for
from exile_mentor.parser.item_text import ItemMod, ParsedItem
from exile_mentor.textnorm import normalize_template, plain_mod_text

_BARE_NUMBER_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")
_EPS = 0.011

UNMATCHED_REASONS = {
    "no_template_match": "No mod in the matched data pool has the same normalised stat template.",
    "locale_mod_text_untranslated": (
        "The clipboard text is in Turkish. Base and structure were resolved, but Turkish mod lines "
        "are not yet mapped to the English RePoE mod templates; copy the item in English (or use an "
        "annotated clipboard layout recognized by the parser) for mod-tier matching."
    ),
    "base_not_resolved": "The item's base type could not be resolved, so pool-scoped mod matching was skipped.",
    "unsupported_category": "This mod category is not covered by the current matcher.",
    "rune": "Runes are socketables tracked outside RePoE item mods; no mod record is linked to this line.",
    "enchant": "Enchant lines are not linked to item mod records in the current RePoE export.",
    "unique": "Unique modifier lines are not linked to unique items in the current RePoE export.",
    "enhancement": "Jewel enhancement allocations are not part of the RePoE item mod pools.",
    "implicit": "No implicit mod record for this base matches the line.",
    "explicit": "No mod in this base's spawnable pool matches the line template and values.",
}


@dataclass
class _Candidate:
    mod_id: str
    name: str
    mod_group: str
    generation_type: str
    required_level: int
    text: str
    full_text: str
    template: str
    stats: list[dict[str, Any]] = field(default_factory=list)
    tier: int | None = None
    family_size: int | None = None
    line_index: int | None = None
    line_count: int | None = None


def _scale_for(stat_id: str | None) -> float:
    """RePoE stores some stats in internal units (permyriad = /100, per minute = /60)."""
    sid = (stat_id or "").lower()
    if sid.endswith("_permyriad"):
        return 100.0
    if sid.endswith("_per_minute"):
        return 60.0
    return 1.0


def _display_stat(stat: dict[str, Any]) -> dict[str, Any]:
    scale = _scale_for(stat.get("id"))
    entry = {"id": stat.get("id")}
    for key in ("min", "max"):
        value = stat.get(key)
        entry[key] = None if value is None else (value if scale == 1.0 else round(float(value) / scale, 4))
    if scale != 1.0:
        entry["raw_min"] = stat.get("min")
        entry["raw_max"] = stat.get("max")
    return entry


def _build_index(
    rows: list[sqlite3.Row],
    stats_map: dict[str, list[dict[str, Any]]],
    tiers: dict[str, tuple[int, int]],
) -> dict[str, list[_Candidate]]:
    index: dict[str, list[_Candidate]] = defaultdict(list)
    for row in rows:
        mod_id = row["id"]
        raw_text = row["text"] or ""
        mod_stats = [_display_stat(s) for s in stats_map.get(mod_id, [])]
        tier, family_size = tiers.get(mod_id, (None, None))
        full_plain = plain_mod_text(raw_text)
        lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
        if len(lines) > 1:
            if len(lines) != len(mod_stats):
                # Cannot align multi-line text with stats safely: skip matching this mod.
                continue
            for line_idx, line in enumerate(lines):
                plain_line = plain_mod_text(line)
                candidate = _Candidate(
                    mod_id=mod_id,
                    name=row["name"] or "",
                    mod_group=row["type"] or "",
                    generation_type=row["generation_type"] or "",
                    required_level=row["required_level"] or 0,
                    text=plain_line,
                    full_text=full_plain,
                    template=normalize_template(line),
                    stats=[mod_stats[line_idx]],
                    tier=tier,
                    family_size=family_size,
                    line_index=line_idx,
                    line_count=len(lines),
                )
                index[candidate.template].append(candidate)
        else:
            candidate = _Candidate(
                mod_id=mod_id,
                name=row["name"] or "",
                mod_group=row["type"] or "",
                generation_type=row["generation_type"] or "",
                required_level=row["required_level"] or 0,
                text=full_plain,
                full_text=full_plain,
                template=normalize_template(raw_text),
                stats=mod_stats,
                tier=tier,
                family_size=family_size,
            )
            index[candidate.template].append(candidate)
    return index


def _merge_indexes(*indexes: dict[str, list[_Candidate]]) -> dict[str, list[_Candidate]]:
    merged: dict[str, list[_Candidate]] = defaultdict(list)
    for index in indexes:
        for template, candidates in index.items():
            merged[template].extend(candidates)
    return merged


def _pool_index(
    conn: sqlite3.Connection, base_id: str, generation_types: tuple[str, ...]
) -> dict[str, list[_Candidate]]:
    marks = ",".join("?" for _ in generation_types)
    rows = conn.execute(
        f"SELECT m.* FROM mod_pools mp JOIN mods m ON m.id = mp.mod_id "
        f"WHERE mp.base_id = ? AND mp.generation_type IN ({marks}) ORDER BY m.id",
        [base_id, *generation_types],
    ).fetchall()
    stats_map = stats_for(conn, [r["id"] for r in rows])
    return _build_index(rows, stats_map, pool_tiers(conn, base_id))


def _implicit_index(conn: sqlite3.Connection, base_row: sqlite3.Row) -> dict[str, list[_Candidate]]:
    import json

    implicit_ids: list[str] = json.loads(base_row["implicits"] or "[]")
    if not implicit_ids:
        return {}
    marks = ",".join("?" for _ in implicit_ids)
    rows = conn.execute(f"SELECT * FROM mods WHERE id IN ({marks}) ORDER BY id", implicit_ids).fetchall()
    stats_map = stats_for(conn, implicit_ids)
    return _build_index(rows, stats_map, {})


def _global_index(conn: sqlite3.Connection, domain: str) -> dict[str, list[_Candidate]]:
    rows = conn.execute(
        "SELECT * FROM mods WHERE domain = ? AND generation_type IN ('prefix', 'suffix') ORDER BY id",
        (domain,),
    ).fetchall()
    stats_map = stats_for(conn, [r["id"] for r in rows])
    return _build_index(rows, stats_map, {})


def _numbers_in_values(parsed: ItemMod) -> list[int | float]:
    if parsed.rolls:
        return [roll.value for roll in parsed.rolls]
    return [float(n) if "." in n else int(n) for n in _BARE_NUMBER_RE.findall(parsed.text)]


def _in_range(value: float, lo: float, hi: float) -> bool:
    low, high = (lo, hi) if lo <= hi else (hi, lo)
    if low - _EPS <= value <= high + _EPS:
        return True
    # RePoE stores some "reduced" stats with a negative sign while clipboard text shows a positive number.
    a, b = sorted((abs(low), abs(high)))
    return a - _EPS <= abs(value) <= b + _EPS


def _rolls_fit(candidate: _Candidate, values: list[int | float]) -> bool | None:
    """True/False when both sides have numbers; None when no comparison is possible."""
    stats = [s for s in candidate.stats if s.get("min") is not None and s.get("max") is not None]
    if not stats or not values:
        return None
    if len(values) != len(stats):
        # Length mismatch is suspicious for multi-value mods; only compare when one side is 1.
        if min(len(values), len(stats)) == 0:
            return None
    checked = 0
    for value, stat in zip(values, stats, strict=False):
        if not _in_range(float(value), float(stat["min"]), float(stat["max"])):
            return False
        checked += 1
    return True if checked else None


def _ranges_agree(candidate: _Candidate, parsed: ItemMod) -> bool | None:
    if not parsed.rolls:
        return None
    stats = candidate.stats
    if len(stats) != len(parsed.rolls):
        return None
    for roll, stat in zip(parsed.rolls, stats, strict=True):
        if roll.min is None or roll.max is None or stat.get("min") is None or stat.get("max") is None:
            continue
        if abs(float(roll.min) - float(stat["min"])) > _EPS or abs(float(roll.max) - float(stat["max"])) > _EPS:
            return False
    return True


def _candidate_public(candidate: _Candidate) -> dict[str, Any]:
    result: dict[str, Any] = {
        "mod_id": candidate.mod_id,
        "name": candidate.name,
        "mod_group": candidate.mod_group,
        "generation_type": candidate.generation_type,
        "tier": candidate.tier,
        "family_size": candidate.family_size,
        "required_level": candidate.required_level,
        "text": candidate.text,
        "stats": candidate.stats,
    }
    if candidate.line_count:
        result["line_index"] = candidate.line_index
        result["line_count"] = candidate.line_count
        result["full_text"] = candidate.full_text
    return result


def _match_one(
    parsed: ItemMod,
    index: dict[str, list[_Candidate]] | None = None,
    *,
    allowed_generation_types: tuple[str, ...] | None = None,
    candidates_override: list[_Candidate] | None = None,
    check_affix: bool = True,
) -> tuple[_Candidate | None, dict[str, Any]]:
    if candidates_override is not None:
        candidates = list(candidates_override)
    else:
        candidates = list((index or {}).get(parsed.template, []))
    if allowed_generation_types is not None:
        filtered = [c for c in candidates if c.generation_type in allowed_generation_types]
        if filtered:
            candidates = filtered
    if not candidates:
        return None, {"unmatched_reason": "no_template_match"}

    values = _numbers_in_values(parsed)
    scored: list[tuple[tuple[Any, ...], _Candidate, dict[str, Any]]] = []
    for cand in candidates:
        fit = _rolls_fit(cand, values)
        affix_ok = check_affix and bool(parsed.affix) and cand.name.lower() == parsed.affix.lower()
        tier_ok = (
            parsed.tier is not None and cand.tier is not None and parsed.tier == cand.tier
        )
        gen_ok = parsed.generation_type is not None and cand.generation_type == parsed.generation_type
        range_ok = _ranges_agree(cand, parsed)
        score = (
            1 if fit is True else 0,
            1 if affix_ok else 0,
            1 if tier_ok else 0,
            1 if gen_ok else 0,
            1 if range_ok is True else 0,
            1 if fit is None else 0,
            -(cand.family_size or 0),
            cand.required_level,
        )
        details = {
            "roll_in_range": fit,
            "affix_agrees": (affix_ok if parsed.affix else None) if check_affix else None,
            "tier_agrees_with_annotation": tier_ok if parsed.tier is not None else None,
            "range_agrees_with_annotation": range_ok,
        }
        scored.append((score, cand, details))
    scored.sort(key=lambda item: item[0], reverse=True)
    best_score, best, details = scored[0]
    ambiguous = len(scored) > 1 and scored[1][0][:4] == best_score[:4]
    fit = details["roll_in_range"]
    if fit is False:
        confidence = "low_values_out_of_range"
    elif check_affix and parsed.affix and not details["affix_agrees"]:
        confidence = "low_affix_mismatch"
    elif ambiguous:
        confidence = "medium_ambiguous"
    elif fit is True or details["range_agrees_with_annotation"] is True:
        confidence = "high"
    else:
        confidence = "medium"
    details["confidence"] = confidence
    details["ambiguous"] = ambiguous
    if ambiguous:
        details["alternatives"] = [
            {"mod_id": c.mod_id, "name": c.name, "tier": c.tier, "required_level": c.required_level}
            for _, c, _ in scored[1:4]
        ]
    return best, details


def _match_tr_template(
    parsed: ItemMod,
    search_index: dict[str, list[_Candidate]],
    *,
    allowed_generation_types: tuple[str, ...] | None = None,
) -> tuple[_Candidate | None, dict[str, Any]]:
    """Resolve a Turkish clipboard mod line through the bundled TR template map."""
    from exile_mentor.knowledge.tr_mods import get_tr_mod_templates

    templates = get_tr_mod_templates()
    refs = templates.lookup(parsed.template)
    if not refs:
        return None, {"unmatched_reason": "no_template_match"}
    line_indices: dict[str, set[int]] = {}
    for ref in refs:
        line_indices.setdefault(ref.mod_id, set()).add(ref.line_index)
    candidates: list[_Candidate] = []
    for cands in search_index.values():
        for cand in cands:
            allowed_lines = line_indices.get(cand.mod_id)
            if allowed_lines is None:
                continue
            if cand.line_count and cand.line_index is not None and cand.line_index not in allowed_lines:
                continue
            candidates.append(cand)
    if not candidates:
        return None, {"unmatched_reason": "no_template_match"}
    best, details = _match_one(
        parsed,
        allowed_generation_types=allowed_generation_types,
        candidates_override=candidates,
        check_affix=False,
    )
    if best is None:
        return None, details
    details["matched_via"] = "tr_template"
    ref = templates.template_for(best.mod_id, best.line_index or 0)
    if ref is not None:
        details["tr_affix"] = ref.tr_name or None
        details["tr_display_template"] = ref.tr_display
    return best, details


def enrich_item(conn: sqlite3.Connection, item: ParsedItem) -> dict[str, Any]:
    """Return a JSON-serialisable dict with the parsed item plus matched data-kernel facts."""
    base_candidates: list[dict[str, Any]] = []
    if item.base_name:
        base_candidates = resolve_base(conn, item.base_name)
        # Rare/unique items print their exact base type on its own line; do not guess
        # a generic/partial base from an unknown base name such as "Impossible Ring".
        if str(item.rarity or "").lower() in ("rare", "unique"):
            base_candidates = [
                candidate
                for candidate in base_candidates
                if candidate.get("match", candidate.get("resolved_by"))
                not in ("contained_in_query", "partial")
            ]
        if item.item_class and base_candidates:
            wanted = item.item_class.lower()
            base_candidates.sort(
                key=lambda c: 0 if (c.get("item_class_name") or "").lower() == wanted else 1
            )
    base = base_candidates[0] if base_candidates else None
    base_row = conn.execute("SELECT * FROM base_items WHERE id = ?", (base["id"],)).fetchone() if base else None

    indexes: dict[str, dict[str, list[_Candidate]]] = {}
    if base_row is not None:
        indexes["implicit"] = _implicit_index(conn, base_row)

    parsed_mods: list[dict[str, Any]] = []
    matched = 0
    annotated_checked = 0
    annotated_agreeing = 0
    for parsed in item.mods:
        category = parsed.category
        candidate: _Candidate | None = None
        details: dict[str, Any] = {}
        final_category = category
        unmatched_reason: str | None = None

        if category in ("rune", "enchant", "unique", "enhancement"):
            unmatched_reason = category
        elif base_row is None:
            unmatched_reason = "base_not_resolved"
        elif category in ("implicit",):
            candidate, details = _match_one(parsed, indexes["implicit"])
            if candidate is None:
                candidate, details = _match_tr_template(parsed, indexes["implicit"])
            if candidate is None:
                unmatched_reason = "no_template_match"
        elif category in ("explicit", "crafted", "fractured"):
            if "pool" not in indexes:
                indexes["pool"] = _pool_index(conn, base_row["id"], ("prefix", "suffix"))
            if not parsed.annotated and category == "explicit":
                imp_candidate, imp_details = _match_one(parsed, indexes["implicit"])
                if imp_candidate is None:
                    imp_candidate, imp_details = _match_tr_template(parsed, indexes["implicit"])
                if imp_candidate is not None and imp_details.get("roll_in_range") is not False:
                    candidate, details = imp_candidate, imp_details
                    final_category = "implicit"
            if candidate is None:
                allowed = (parsed.generation_type,) if parsed.generation_type else None
                if category == "crafted":
                    if "item_global" not in indexes:
                        indexes["item_global"] = _global_index(conn, "item")
                    search_index = _merge_indexes(indexes["pool"], indexes["item_global"])
                else:
                    search_index = indexes["pool"]
                candidate, details = _match_one(parsed, search_index, allowed_generation_types=allowed)
                if candidate is None:
                    candidate, details = _match_tr_template(
                        parsed, search_index, allowed_generation_types=allowed
                    )
                if candidate is None:
                    unmatched_reason = "no_template_match"
        elif category == "desecrated":
            if "desecrated" not in indexes:
                indexes["desecrated"] = _global_index(conn, "desecrated")
            if "pool" not in indexes:
                indexes["pool"] = _pool_index(conn, base_row["id"], ("prefix", "suffix"))
            allowed = (parsed.generation_type,) if parsed.generation_type else None
            search_index = _merge_indexes(indexes["pool"], indexes["desecrated"])
            candidate, details = _match_one(parsed, search_index, allowed_generation_types=allowed)
            if candidate is None:
                candidate, details = _match_tr_template(
                    parsed, search_index, allowed_generation_types=allowed
                )
            if candidate is None:
                unmatched_reason = "no_template_match"
        else:
            unmatched_reason = "unsupported_category"

        if candidate is not None:
            matched += 1
        if parsed.tier is not None and candidate is not None and candidate.tier is not None:
            annotated_checked += 1
            if parsed.tier == candidate.tier:
                annotated_agreeing += 1

        entry: dict[str, Any] = {
            "category": final_category,
            "generation_type": parsed.generation_type,
            "annotated": parsed.annotated,
            "affix": parsed.affix,
            "tier_annotated": parsed.tier,
            "tags": parsed.tags,
            "notes": parsed.notes,
            "text": parsed.text,
            "template": parsed.template,
            "rolls": [
                {"value": r.value, "min": r.min, "max": r.max} for r in parsed.rolls
            ],
            "match": _candidate_public(candidate) if candidate is not None else None,
            "match_details": details if candidate is not None else None,
            "unmatched_reason": unmatched_reason,
            "unmatched_reason_detail": UNMATCHED_REASONS.get(unmatched_reason) if unmatched_reason else None,
        }
        parsed_mods.append(entry)

    base_public: dict[str, Any] | None = None
    if base is not None and base_row is not None:
        base_public = {
            "id": base_row["id"],
            "name": base_row["name"],
            "item_class": base_row["item_class"],
            "item_class_name": base.get("item_class_name"),
            "drop_level": base_row["drop_level"],
            "resolved_by": base["match"],
        }
        if item.item_level is not None:
            base_public["drop_level_ok"] = base_row["drop_level"] is None or base_row["drop_level"] <= item.item_level
    elif base_candidates:
        base_public = None

    result = item.to_dict()
    result["base"] = base_public
    result["mods"] = parsed_mods
    result["enrichment"] = {
        "available": True,
        "base_candidates": base_candidates[:5],
        "mods_total": len(item.mods),
        "mods_matched": matched,
        "annotated_tiers_checked": annotated_checked,
        "annotated_tiers_agreeing": annotated_agreeing,
    }
    return result
