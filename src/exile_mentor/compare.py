"""Deterministic side-by-side item comparison (no DPS/EHP simulation).

The comparison pairs mod lines by matched mod group + normalised template (or by
template + category for unmatched lines), reports value and tier differences,
and computes a weapon physical DPS delta only when both items expose physical
damage and attacks-per-second properties. Everything else is labelled as a plain
value delta so it is never mistaken for a Path of Building simulation.
"""

from __future__ import annotations

import re
import sqlite3
from typing import Any

from exile_mentor.config import Paths
from exile_mentor.explain import (
    _compact_match,
    _tier_info,
    build_profile_context,
    category_label,
    normalize_explain_locale,
    profile_fit_for_concepts,
)
from exile_mentor.knowledge.glossary import find_concepts
from exile_mentor.parser import parse_item_text
from exile_mentor.parser.enrich import enrich_item

_NUMBER_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")


def _localized(locale: str, tr: str, en: str) -> str:
    return tr if locale == "tr" else en


def _parse_and_enrich(conn: sqlite3.Connection, text: str) -> dict[str, Any]:
    return enrich_item(conn, parse_item_text(text, locale="auto"))


def _line_values(mod: dict[str, Any]) -> list[float]:
    rolls = mod.get("rolls") or []
    if rolls:
        return [float(r["value"]) for r in rolls if r.get("value") is not None]
    values = []
    for match in _NUMBER_RE.findall(mod.get("text") or ""):
        try:
            values.append(float(match))
        except ValueError:
            continue
    return values


def _mod_key(mod: dict[str, Any]) -> tuple[str, ...]:
    match = mod.get("match") or {}
    group = match.get("mod_group")
    if group:
        return ("group", str(group), str(mod.get("template")))
    return ("template", str(mod.get("template")), str(mod.get("category")))


def _classify_tier(mod: dict[str, Any]) -> int | None:
    tier = _tier_info(mod, "en") or {}
    return tier.get("computed") if tier.get("computed") is not None else tier.get("annotated")


def _mod_brief(conn: sqlite3.Connection, mod: dict[str, Any], locale: str, profile_ctx: dict[str, Any] | None) -> dict[str, Any]:
    concepts = find_concepts(mod.get("text") or "")
    tier = _tier_info(mod, locale)
    return {
        "text": mod.get("text"),
        "category": mod.get("category"),
        "generation_type": mod.get("generation_type"),
        "category_label": category_label(mod.get("category") or "explicit", mod.get("generation_type"), locale),
        "tier": tier,
        "tier_number": _classify_tier(mod),
        "values": _line_values(mod),
        "match": _compact_match(mod.get("match")),
        "unmatched_reason": mod.get("unmatched_reason"),
        "profile_fit": profile_fit_for_concepts(concepts, profile_ctx),
    }


def _property_map(doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for prop in doc.get("properties") or []:
        result.setdefault(prop["key"], prop)
    return result


def _weapon_dps(doc: dict[str, Any], props: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    physical = props.get("Physical Damage")
    aps = props.get("Attacks per Second")
    if not physical or not aps:
        return None
    numbers = physical.get("numbers") or []
    if len(numbers) < 2:
        return None
    try:
        average = (float(numbers[0]) + float(numbers[1])) / 2.0
        attacks_per_second = float(aps.get("numbers", [None])[0])
    except (TypeError, ValueError):
        return None
    if attacks_per_second is None:
        return None
    return {
        "average_hit": round(average, 2),
        "attacks_per_second": attacks_per_second,
        "dps": round(average * attacks_per_second, 2),
        "formula": "average physical hit * attacks per second",
    }


def _property_deltas(doc_a: dict[str, Any], doc_b: dict[str, Any], locale: str) -> list[dict[str, Any]]:
    props_a = _property_map(doc_a)
    props_b = _property_map(doc_b)
    keys: list[str] = []
    for key in [*props_a.keys(), *props_b.keys()]:
        if key not in keys:
            keys.append(key)
    deltas: list[dict[str, Any]] = []
    from exile_mentor.explain import PROPERTY_LABELS_TR

    for key in keys:
        prop_a = props_a.get(key)
        prop_b = props_b.get(key)
        numbers_a = list(prop_a.get("numbers") or []) if prop_a else []
        numbers_b = list(prop_b.get("numbers") or []) if prop_b else []
        delta: list[float] | None = None
        if prop_a is not None and prop_b is not None and len(numbers_a) == len(numbers_b):
            delta = [round(float(b) - float(a), 4) for a, b in zip(numbers_a, numbers_b, strict=True)]
        entry: dict[str, Any] = {
            "key": key,
            "label": PROPERTY_LABELS_TR.get(key, key) if locale == "tr" else key,
            "a": {"value": prop_a.get("value"), "flags": prop_a.get("flags") or [], "numbers": numbers_a} if prop_a else None,
            "b": {"value": prop_b.get("value"), "flags": prop_b.get("flags") or [], "numbers": numbers_b} if prop_b else None,
            "delta_numbers": delta,
        }
        deltas.append(entry)
    return deltas


def _compose_summary_text(locale: str, result: dict[str, Any]) -> str:
    item_a = result["item_a"]
    item_b = result["item_b"]
    summary = result["summary"]
    if locale == "tr":
        lines = [
            f"**Karşılaştırma:** A = {item_a['label']} · B = {item_b['label']}",
            f"Aynı base: {'evet' if summary['same_base'] else 'hayır'} · aynı sınıf: {'evet' if summary['same_item_class'] else 'hayır'}"
            + (f" · eşya seviyesi farkı: {summary['item_level_delta']:+d}" if summary.get("item_level_delta") is not None else ""),
            f"Ortak mod grubu: {summary['shared_mods']} · sadece A: {summary['only_in_a']} · sadece B: {summary['only_in_b']}",
        ]
        advantage = summary["mod_value_advantage"]
        lines.append(
            f"Ortak satırlarda değer avantajı: A {advantage['a']} · B {advantage['b']} · eşit {advantage['equal']}"
        )
        tier = summary["tier_advantage"]
        lines.append(
            f"Tier avantajı: A {tier['a']} · B {tier['b']} · eşit {tier['equal']} · bilinmiyor {tier['unknown']}"
        )
        if summary.get("weapon_dps"):
            dps = summary["weapon_dps"]
            lines.append(
                f"Silah fiziksel DPS (hesaplanan, PoB değil): A {dps['a']} · B {dps['b']} · fark {dps['delta']:+}"
            )
        lines.extend(summary["verdict_lines"])
        lines.append("")
        lines.append("Not: Bu karşılaştırma düz değer farkları ve tier sıralamasıdır; DPS/EHP simülasyonu değildir. Tam hesap için Path of Building kullan.")
        return "\n".join(lines)
    lines = [
        f"**Comparison:** A = {item_a['label']} · B = {item_b['label']}",
        f"Same base: {'yes' if summary['same_base'] else 'no'} · same class: {'yes' if summary['same_item_class'] else 'no'}"
        + (f" · item level delta: {summary['item_level_delta']:+d}" if summary.get("item_level_delta") is not None else ""),
        f"Shared mod groups: {summary['shared_mods']} · only A: {summary['only_in_a']} · only B: {summary['only_in_b']}",
    ]
    advantage = summary["mod_value_advantage"]
    lines.append(f"Value advantage on shared lines: A {advantage['a']} · B {advantage['b']} · equal {advantage['equal']}")
    tier = summary["tier_advantage"]
    lines.append(f"Tier advantage: A {tier['a']} · B {tier['b']} · equal {tier['equal']} · unknown {tier['unknown']}")
    if summary.get("weapon_dps"):
        dps = summary["weapon_dps"]
        lines.append(f"Weapon physical DPS (computed, not PoB): A {dps['a']} · B {dps['b']} · delta {dps['delta']:+}")
    lines.extend(summary["verdict_lines"])
    lines.append("")
    lines.append("Note: this is a plain value/tier comparison, not a DPS/EHP simulation. Use Path of Building for full calculations.")
    return "\n".join(lines)


def compare_items(
    conn: sqlite3.Connection,
    paths: Paths,
    item_text_a: str,
    item_text_b: str,
    *,
    locale: str = "tr",
    profile_id: str | None = None,
) -> dict[str, Any]:
    """Compare two clipboard items deterministically and bilingually."""
    out_locale = normalize_explain_locale(locale)
    doc_a = _parse_and_enrich(conn, item_text_a)
    doc_b = _parse_and_enrich(conn, item_text_b)
    profile_ctx, profile_missing = build_profile_context(conn, paths, profile_id)

    keyed_a: dict[tuple[str, ...], dict[str, Any]] = {}
    for mod in doc_a.get("mods") or []:
        keyed_a.setdefault(_mod_key(mod), mod)
    keyed_b: dict[tuple[str, ...], dict[str, Any]] = {}
    for mod in doc_b.get("mods") or []:
        keyed_b.setdefault(_mod_key(mod), mod)

    shared_mods: list[dict[str, Any]] = []
    only_in_a: list[dict[str, Any]] = []
    only_in_b: list[dict[str, Any]] = []
    advantage = {"a": 0, "b": 0, "equal": 0}
    tier_advantage = {"a": 0, "b": 0, "equal": 0, "unknown": 0}

    ordered_keys: list[tuple[str, ...]] = []
    for key in [*keyed_a.keys(), *keyed_b.keys()]:
        if key not in ordered_keys:
            ordered_keys.append(key)
    for key in ordered_keys:
        if key in keyed_a and key in keyed_b:
            mod_a = keyed_a[key]
            mod_b = keyed_b[key]
            values_a = _line_values(mod_a)
            values_b = _line_values(mod_b)
            delta: list[float] | None = None
            if values_a and values_b and len(values_a) == len(values_b):
                delta = [round(b - a, 4) for a, b in zip(values_a, values_b, strict=True)]
            delta_primary = round(sum(delta) / len(delta), 4) if delta else None
            tier_a = _classify_tier(mod_a)
            tier_b = _classify_tier(mod_b)
            tier_better = None
            if tier_a is not None and tier_b is not None:
                if tier_a < tier_b:
                    tier_better = "a"
                elif tier_b < tier_a:
                    tier_better = "b"
                else:
                    tier_better = "equal"
                tier_advantage[tier_better] += 1
            else:
                tier_advantage["unknown"] += 1
            if delta_primary is not None:
                if delta_primary > 0:
                    advantage["b"] += 1
                elif delta_primary < 0:
                    advantage["a"] += 1
                else:
                    advantage["equal"] += 1
            concepts = find_concepts((mod_a.get("text") or "") + " " + (mod_b.get("text") or ""))
            shared_mods.append(
                {
                    "key": list(key),
                    "category_label": category_label(
                        (mod_a.get("category") or mod_b.get("category") or "explicit"),
                        mod_a.get("generation_type") or mod_b.get("generation_type"),
                        out_locale,
                    ),
                    "a": _mod_brief(conn, mod_a, out_locale, profile_ctx),
                    "b": _mod_brief(conn, mod_b, out_locale, profile_ctx),
                    "values_a": values_a,
                    "values_b": values_b,
                    "delta_values": delta,
                    "delta_primary": delta_primary,
                    "tier_a": tier_a,
                    "tier_b": tier_b,
                    "tier_better": tier_better,
                    "profile_fit": profile_fit_for_concepts(concepts, profile_ctx),
                }
            )
        elif key in keyed_a:
            only_in_a.append(_mod_brief(conn, keyed_a[key], out_locale, profile_ctx))
        else:
            only_in_b.append(_mod_brief(conn, keyed_b[key], out_locale, profile_ctx))

    base_a = doc_a.get("base") or {}
    base_b = doc_b.get("base") or {}
    item_level_a = doc_a.get("item_level")
    item_level_b = doc_b.get("item_level")
    item_level_delta = (
        int(item_level_b) - int(item_level_a)
        if item_level_a is not None and item_level_b is not None
        else None
    )
    props_a = _property_map(doc_a)
    props_b = _property_map(doc_b)
    dps_a = _weapon_dps(doc_a, props_a)
    dps_b = _weapon_dps(doc_b, props_b)
    weapon_dps = None
    if dps_a and dps_b:
        weapon_dps = {
            "a": dps_a["dps"],
            "b": dps_b["dps"],
            "delta": round(dps_b["dps"] - dps_a["dps"], 2),
            "formula": "average physical hit * attacks per second (deterministic; not a PoB DPS simulation)",
        }

    verdict_lines: list[str] = []
    if out_locale == "tr":
        if advantage["b"] or advantage["a"]:
            lead = "B" if advantage["b"] > advantage["a"] else ("A" if advantage["a"] > advantage["b"] else "İkisi de")
            verdict_lines.append(
                f"Ortak mod satırlarında daha yüksek değer çoğunlukla {lead} tarafında "
                f"(A {advantage['a']} / B {advantage['b']} / eşit {advantage['equal']})."
            )
        if only_in_a:
            verdict_lines.append(f"A'da {len(only_in_a)} ek mod satırı var, B'de {len(only_in_b)}.")
        elif only_in_b:
            verdict_lines.append(f"B'de {len(only_in_b)} ek mod satırı var.")
        if tier_advantage["a"] or tier_advantage["b"]:
            tier_lead = "A" if tier_advantage["a"] > tier_advantage["b"] else ("B" if tier_advantage["b"] > tier_advantage["a"] else "eşit")
            verdict_lines.append(f"Daha iyi tier sayısı: A {tier_advantage['a']} · B {tier_advantage['b']} (tier sıralaması: {tier_lead}).")
    else:
        if advantage["b"] or advantage["a"]:
            lead = "B" if advantage["b"] > advantage["a"] else ("A" if advantage["a"] > advantage["b"] else "both")
            verdict_lines.append(
                f"Higher values on shared lines mostly favour {lead} "
                f"(A {advantage['a']} / B {advantage['b']} / equal {advantage['equal']})."
            )
        if only_in_a:
            verdict_lines.append(f"A has {len(only_in_a)} extra mod lines; B has {len(only_in_b)}.")
        elif only_in_b:
            verdict_lines.append(f"B has {len(only_in_b)} extra mod lines.")
        if tier_advantage["a"] or tier_advantage["b"]:
            tier_lead = "A" if tier_advantage["a"] > tier_advantage["b"] else ("B" if tier_advantage["b"] > tier_advantage["a"] else "equal")
            verdict_lines.append(f"Better-tier lines: A {tier_advantage['a']} · B {tier_advantage['b']} (tier lead: {tier_lead}).")

    summary = {
        "same_base": bool(base_a and base_b and base_a.get("id") == base_b.get("id")),
        "same_item_class": doc_a.get("item_class") == doc_b.get("item_class"),
        "item_level_delta": item_level_delta,
        "shared_mods": len(shared_mods),
        "only_in_a": len(only_in_a),
        "only_in_b": len(only_in_b),
        "mod_value_advantage": advantage,
        "tier_advantage": tier_advantage,
        "weapon_dps": weapon_dps,
        "verdict_lines": verdict_lines,
    }

    def _item_summary(doc: dict[str, Any]) -> dict[str, Any]:
        base = doc.get("base") or {}
        return {
            "name": doc.get("name"),
            "base_name": doc.get("base_name"),
            "base": base or None,
            "item_class": doc.get("item_class"),
            "rarity": doc.get("rarity"),
            "item_level": doc.get("item_level"),
            "flags": doc.get("flags") or [],
            "sockets": doc.get("sockets"),
            "label": doc.get("name") or doc.get("base_name") or doc.get("item_class") or "?",
            "mods_matched": doc.get("enrichment", {}).get("mods_matched"),
            "mods_total": doc.get("enrichment", {}).get("mods_total"),
        }

    profile_summary = None
    if profile_ctx is not None:
        profile = profile_ctx["profile"]
        profile_summary = {
            "profile_id": profile.get("profile_id"),
            "class_name": profile.get("class_name"),
            "main_skill": profile.get("main_skill"),
            "priorities": sorted(profile_ctx["priorities"]),
            "skill_tags": profile_ctx["skill_tags"],
            "note": "Profile notes are keyword/concept matches, not DPS or simulation results.",
        }

    result: dict[str, Any] = {
        "locale": out_locale,
        "item_a": _item_summary(doc_a),
        "item_b": _item_summary(doc_b),
        "property_deltas": _property_deltas(doc_a, doc_b, out_locale),
        "shared_mods": shared_mods,
        "only_in_a": only_in_a,
        "only_in_b": only_in_b,
        "summary": summary,
        "profile": profile_summary,
        "profile_missing": profile_missing,
        "notes": [
            "Mod lines are paired by matched mod group + normalised template (or template + category when unmatched).",
            "Value deltas are plain paired-number differences; tier advantage treats a lower tier number as better.",
            "Weapon DPS is computed only from Physical Damage and Attacks per Second properties and is not a PoB simulation.",
            "This tool does not compare skill interactions, trigger rates, ailments or defensive layers numerically.",
        ],
    }
    result["summary_text"] = _compose_summary_text(out_locale, result)
    return result
