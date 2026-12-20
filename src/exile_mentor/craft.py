"""Deterministic, offline crafting-path suggestions from pasted item text (TR/EN).

The tool reuses the parser + enrichment kernel to find the item's base, item
level, current explicit mod groups and open Rare prefix/suffix slots. It then
loads the base/item-level spawn pool, removes mod groups already present on the
item and, when stored spawn weights are usable, computes single-attempt
probabilities for an Exalted Orb and the prefix-/suffix-only Omen variants.

It never calls the network, never invents weights, prices, costs or mechanics,
and reports explicitly when a probability cannot be established.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from typing import Any, Literal

from exile_mentor.data.queries import pool_tiers, stats_for
from exile_mentor.explain import normalize_explain_locale
from exile_mentor.knowledge.glossary import (
    expand_query,
    find_concepts,
    fold,
    glossary_lookup,
)
from exile_mentor.knowledge.tr_mods import get_tr_mod_templates
from exile_mentor.parser import parse_item_text
from exile_mentor.parser.enrich import enrich_item
from exile_mentor.textnorm import collapse_space, plain_mod_text

CraftingLocale = Literal["tr", "en"]

_TOP_FAMILY_LIMIT = 20
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_CAMEL_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")

CRAFTING_NOTES: dict[str, list[str]] = {
    "tr": [
        "Bu çıktı deterministik ve çevrimdışıdır; canlı piyasa fiyatı, maliyet, DPS veya düşüş oranı üretmez.",
        "Olasılıklar mod_spawn_weights tablosundaki, base etiketleriyle eşleşen ağırlıklardan hesaplanır; mevcut RePoE dışa aktarımında affix ağırlıkları 0/1 (tek tip) olduğu için bu oranlar gizli oyun ağırlıklarının kesin değeri olarak sunulmaz.",
        "Normal Exalted olasılığı hedef ağırlık / açık prefix+suffix toplam ağırlık; Omen oranları yalnızca ilgili tarafın açık havuz ağırlığına göredir. Beklenen deneme 1/p (geometrik) olarak raporlanır; süreçteki diğer currency veya meta etkileri hesaba katılmaz.",
        "Tier'lar base eşyaya göre hesaplanır: T1 o base'e çıkabilen en yüksek seviyeli moddur. T1–T2 aile listesi pazar değeri sıralaması değildir.",
        "Mevcut explicit prefix/suffix mod grupları havuzdan çıkarılır; implicit modlar explicit mod grubunu bloklamaz.",
    ],
    "en": [
        "This output is deterministic and offline; it does not produce live market prices, costs, DPS or drop rates.",
        "Probabilities are computed from mod_spawn_weights entries matching the base's tags; in the current RePoE export affix weights are uniform 0/1, so these ratios are not claimed to be exact hidden game weights.",
        "Normal Exalted probability is target weight / total open prefix+suffix weight; Omen probabilities use only that side's open pool. Expected attempts is reported as 1/p (geometric); other currency or meta effects during crafting are not modelled.",
        "Tiers are per base item: T1 is the highest required-level mod spawnable on that base. The T1–T2 family list is not a market-value ranking.",
        "Current explicit prefix/suffix mod groups are removed from the pool; implicit mods do not block an explicit mod group.",
    ],
}

REASON_TEXT: dict[str, dict[str, str]] = {
    "tr": {
        "base_not_resolved": "base türü yerel veri havuzunda çözülemedi",
        "item_level_missing": "eşyanın item level bilgisi yok",
        "not_rare": "açık 3+3 affix yuvası modeli yalnızca Rare eşyalar için hesaplanır",
        "no_open_affixes": "eşyada açık prefix/suffix yuvası yok; yeni mod eklenemez",
        "target_stat_not_provided": "hedef stat verilmedi",
        "target_not_found_in_pool": "hedef stat bu base ve eşya seviyesi havuzunda eşleşmedi",
        "target_blocked_by_existing_mod_group": "hedef mod grubu eşyada zaten mevcut olduğu için havuzdan çıkarıldı",
        "target_above_item_level": "hedef mod yalnızca bu eşya seviyesinin üzerinde çıkabiliyor",
        "target_not_in_open_pool": "hedef mod yalnızca dolu tarafta kalıyor; açık yuvalara eklenemez",
        "spawn_weights_missing": "açık havuzdaki bazı modlar için base etiketleriyle eşleşen spawn ağırlığı yok",
        "pool_weight_zero": "açık havuzun toplam spawn ağırlığı sıfır",
    },
    "en": {
        "base_not_resolved": "base type was not resolved in local data",
        "item_level_missing": "the item has no item level",
        "not_rare": "the open 3+3 affix-slot model is only calculated for Rare items",
        "no_open_affixes": "the item has no open prefix/suffix slots; no new mod can be added",
        "target_stat_not_provided": "no target stat was provided",
        "target_not_found_in_pool": "target stat did not match this base and item-level pool",
        "target_blocked_by_existing_mod_group": "target mod group is already on the item and was removed from the pool",
        "target_above_item_level": "target mod can only roll above this item level",
        "target_not_in_open_pool": "target mod only remains on a full side and cannot enter an open slot",
        "spawn_weights_missing": "some open-pool mods have no spawn weight matching the base tags",
        "pool_weight_zero": "the total spawn weight of the open pool is zero",
    },
}

OMEN_PREFIX = "Omen of Sinistral Exaltation"
OMEN_SUFFIX = "Omen of Dextral Exaltation"


def _tokens(text: str | None) -> list[str]:
    return _TOKEN_RE.findall(fold(text or ""))


def _haystack_tokens(text: str | None) -> list[str]:
    spaced = _CAMEL_RE.sub(" ", text or "")
    return _tokens(spaced)


def _contains_phrase(haystack: list[str], phrase: list[str]) -> bool:
    if not phrase or len(phrase) > len(haystack):
        return False
    span = len(phrase)
    return any(haystack[start : start + span] == phrase for start in range(len(haystack) - span + 1))


def _json_list(raw: str | None) -> list[Any]:
    if not raw:
        return []
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return value if isinstance(value, list) else []


def _target_phrases(target: str) -> list[str]:
    """Ordered target phrases, most specific first.

    When the query exactly matches a curated concept alias (for example ``can``
    or ``life`` -> Life), that concept's more specific aliases (``maximum life``,
    ``maksimum can``) are tried before the bare one-word term so generic
    life-leech/regeneration mods are not mistaken for maximum Life.
    """
    phrases: list[str] = []
    seen: set[str] = set()

    def add(value: str | None) -> None:
        if not value:
            return
        clean = collapse_space(value)
        phrase_tokens = _tokens(clean)
        if not phrase_tokens:
            return
        key = " ".join(phrase_tokens)
        if key in seen:
            return
        seen.add(key)
        phrases.append(clean)

    target_key = " ".join(_tokens(target))
    concept_aliases: list[str] = []
    for concept in find_concepts(target):
        names = [concept.en, concept.tr, *concept.aliases, concept.id]
        if not any(" ".join(_tokens(name)) == target_key for name in names if name):
            continue
        concept_aliases.extend(name for name in names if name)
    deduped_aliases: dict[str, str] = {}
    for alias in concept_aliases:
        key = " ".join(_tokens(alias))
        if key and key not in deduped_aliases:
            deduped_aliases[key] = collapse_space(alias)
    ordered_aliases = sorted(
        deduped_aliases.values(),
        key=lambda alias: (
            -len(_tokens(alias)),
            -len(collapse_space(alias)),
            alias,
        ),
    )
    for alias in ordered_aliases:
        add(alias)

    add(target)
    expansion = expand_query(target)
    for term in expansion.get("english_terms") or []:
        add(term)
    for hit in glossary_lookup(target):
        add(hit.get("en"))
        add(hit.get("tr"))
    return phrases


def _load_pool(conn: sqlite3.Connection, base_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT mp.generation_type, mp.mod_group, mp.mod_id, mp.req_level,
               COALESCE(m.name, '') AS name, COALESCE(m.text, '') AS text,
               COALESCE(m.type, '') AS mod_type
        FROM mod_pools mp
        LEFT JOIN mods m ON m.id = mp.mod_id
        WHERE mp.base_id = ? AND mp.generation_type IN ('prefix', 'suffix')
        ORDER BY mp.generation_type, mp.mod_group, mp.req_level DESC, mp.mod_id
        """,
        (base_id,),
    ).fetchall()
    pool: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for row in rows:
        key = (row["generation_type"], row["mod_id"])
        if key in seen:
            continue
        seen.add(key)
        pool.append(
            {
                "generation_type": row["generation_type"],
                "mod_group": row["mod_group"] or row["mod_type"],
                "mod_id": row["mod_id"],
                "req_level": int(row["req_level"]),
                "name": row["name"] or "",
                "text": row["text"] or "",
                "mod_type": row["mod_type"] or row["mod_group"] or "",
            }
        )
    return pool


def _load_weights(
    conn: sqlite3.Connection, mod_ids: list[str]
) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = defaultdict(dict)
    ids = sorted(set(mod_ids))
    for start in range(0, len(ids), 400):
        chunk = ids[start : start + 400]
        marks = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"SELECT mod_id, tag, weight FROM mod_spawn_weights WHERE mod_id IN ({marks})",
            chunk,
        ).fetchall()
        for row in rows:
            result[row["mod_id"]][row["tag"]] = int(row["weight"])
    return dict(result)


def _effective_weight(
    weights_by_tag: dict[str, int] | None, base_tags: list[str]
) -> int | None:
    if not weights_by_tag:
        return None
    for tag in base_tags:
        if tag in weights_by_tag:
            return weights_by_tag[tag]
    return None


def _mod_haystack(
    row: dict[str, Any],
    stats: dict[str, list[dict[str, Any]]],
    tr_templates: Any,
) -> list[str]:
    parts = [
        row["text"],
        row["name"],
        row["mod_group"],
        row["mod_type"],
        row["mod_id"],
        row["generation_type"],
    ]
    for stat in stats.get(row["mod_id"], []):
        if stat.get("id"):
            parts.append(str(stat["id"]))
    for template in tr_templates.by_mod_id.get(row["mod_id"], ()):
        parts.extend([template.tr_name, template.tr_display, template.tr_template])
    return _haystack_tokens(" ".join(parts))


def _matched_rows(
    rows: list[dict[str, Any]],
    phrases: list[str],
    *,
    stats: dict[str, list[dict[str, Any]]],
    tr_templates: Any,
) -> tuple[str | None, list[dict[str, Any]]]:
    if not rows or not phrases:
        return None, []
    haystacks = {
        (row["generation_type"], row["mod_id"]): _mod_haystack(row, stats, tr_templates)
        for row in rows
    }
    for phrase in phrases:
        phrase_tokens = _tokens(phrase)
        if not phrase_tokens:
            continue
        found = [
            row
            for row in rows
            if _contains_phrase(
                haystacks[(row["generation_type"], row["mod_id"])], phrase_tokens
            )
        ]
        if found:
            return phrase, found
    return None, []


def _family_entries(rows: list[dict[str, Any]], tiers: dict[str, tuple[int, int]]) -> list[dict[str, Any]]:
    families: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in rows:
        tier_info = tiers.get(row["mod_id"])
        if tier_info is None:
            continue
        tier, family_size = tier_info
        if not isinstance(tier, int) or tier is None:
            continue
        key = (row["generation_type"], row["mod_group"])
        entry = {
            "generation_type": row["generation_type"],
            "mod_group": row["mod_group"],
            "mod_id": row["mod_id"],
            "name": row["name"],
            "tier": tier,
            "family_size": family_size,
            "required_level": row["req_level"],
            "text": plain_mod_text(row["text"]),
        }
        existing = families.get(key)
        if existing is None or (
            entry["tier"], entry["required_level"], entry["mod_id"]
        ) < (
            existing["tier"],
            existing["required_level"],
            existing["mod_id"],
        ):
            families[key] = entry
    return sorted(
        families.values(),
        key=lambda item: (
            item["tier"],
            item["generation_type"],
            item["mod_group"],
            item["mod_id"],
        ),
    )


def _top_t1_t2_families(
    rows: list[dict[str, Any]], tiers: dict[str, tuple[int, int]]
) -> tuple[list[dict[str, Any]], bool]:
    ordered = [
        entry for entry in _family_entries(rows, tiers) if entry["tier"] <= 2
    ]
    return ordered[:_TOP_FAMILY_LIMIT], len(ordered) > _TOP_FAMILY_LIMIT


def _format_number(value: float) -> str:
    rounded = round(value, 4)
    if rounded == int(rounded):
        return str(int(rounded))
    return f"{rounded:.4f}".rstrip("0").rstrip(".")


def _prob_entry(
    *,
    available: bool,
    target_weight: int,
    pool_weight: int,
    reason: str | None = None,
) -> dict[str, Any]:
    if available and pool_weight > 0 and target_weight > 0:
        chance = target_weight / pool_weight * 100.0
        expected = pool_weight / target_weight
        payload: dict[str, Any] = {
            "available": True,
            "chance_percent": round(chance, 6),
            "expected_attempts": round(expected, 4),
            "target_weight": target_weight,
            "pool_weight": pool_weight,
        }
        if reason:
            payload["reason"] = reason
        return payload
    payload = {
        "available": False,
        "chance_percent": 0.0,
        "expected_attempts": None,
        "target_weight": target_weight,
        "pool_weight": pool_weight,
    }
    if reason:
        payload["reason"] = reason
    return payload


def _recommended_actions(
    *,
    locale: str,
    base_resolved: bool,
    base_type: str | None,
    item_level: int | None,
    is_rare: bool,
    open_affixes: dict[str, int] | None,
    probability_available: bool,
    unavailable_reason: str | None,
    target_input: str | None,
    target_resolved: bool,
    target_match_phrase: str | None,
    probabilities: dict[str, Any],
    top_families: list[dict[str, Any]],
) -> list[str]:
    actions: list[str] = []
    tr = locale == "tr"
    if not base_resolved:
        actions.append(
            f"Base türü ('{base_type or '?'}') yerel veride çözülemedi; önce doğru base adıyla parse_item/explain_item çalıştırın."
            if tr
            else f"Base type ('{base_type or '?'}') was not resolved in local data; first parse with the exact base name via parse_item/explain_item."
        )
        return actions
    if item_level is None:
        actions.append(
            "Eşyanın item level satırı yok; havuzu ve olasılıkları hesaplamak için item level gerekli."
            if tr
            else "The item has no item level line; item level is required to filter the pool and compute probabilities."
        )
        return actions
    if not is_rare:
        actions.append(
            "Bu araç yalnızca Rare eşyanın 3 prefix + 3 suffix yuvasını modelliyor; Magic/Normal eşya için açık yuva ve olasılık raporlanmaz."
            if tr
            else "This tool models only the Rare 3 prefix + 3 suffix slots; open slots and probabilities are not reported for Magic/Normal items."
        )
        return actions
    open_total = 0
    if open_affixes is not None:
        open_total = open_affixes["open_prefixes"] + open_affixes["open_suffixes"]
    if open_total <= 0:
        actions.append(
            "Açık prefix/suffix yuvası yok: Exalted Orb ile yeni mod eklenemez. Mevcut modlardan birini kaldırmayı düşünürken Omen of Whittling veya Chaos Orb / Annulment riskleri değerlendirilebilir; bu araç sonuç, maliyet veya garanti vermez."
            if tr
            else "There are no open prefix/suffix slots, so no new mod can be added with an Exalted Orb. If considering removing an existing mod, evaluate Omen of Whittling or Chaos Orb / Annulment risks; this tool does not guarantee outcomes or costs."
        )
        return actions
    if target_input is None:
        if top_families:
            names = ", ".join(
                f"{entry['generation_type']}:{entry['mod_group']} (T{entry['tier']})"
                for entry in top_families[:5]
            )
            actions.append(
                f"Hedef belirtilmedi; açık yuvalara uygun T1–T2 aileleri listelendi ({names}). Olasılık için target_stat verin (örn. 'can', 'ateş direnci')."
                if tr
                else f"No target given; T1–T2 families available in open slots are listed ({names}). Provide target_stat (e.g. 'life', 'fire resistance') for probabilities."
            )
        else:
            actions.append(
                "Hedef belirtilmedi ve bu eşya seviyesinde açık yuvalara uygun T1–T2 aile bulunamadı; olasılık için target_stat verin."
                if tr
                else "No target given and no T1–T2 family is available in the open slots at this item level; provide target_stat for probabilities."
            )
        return actions
    if not target_resolved:
        detail = REASON_TEXT[locale].get(unavailable_reason or "", "")
        actions.append(
            f"'{target_input}' hedefi açık havuzda çözülemedi: {detail}. Farklı bir terim deneyin veya havuz özetini inceleyin."
            if tr
            else f"Target '{target_input}' was not resolved in the open pool: {detail}. Try another term or inspect pool_summary."
        )
        return actions
    if probability_available:
        normal = probabilities["normal_exalted"]
        if tr:
            actions.append(
                f"Normal Exalted Orb: %{_format_number(normal['chance_percent'])} başarı şansı, beklenen ~{_format_number(normal['expected_attempts'])} deneme (eşleşen terim: {target_match_phrase})."
            )
        else:
            actions.append(
                f"Normal Exalted Orb: {_format_number(normal['chance_percent'])}% chance, ~{_format_number(normal['expected_attempts'])} expected attempts (matched phrase: {target_match_phrase})."
            )
        for side_key, side_name, omen_name in (
            ("prefix_omen", "prefix", OMEN_PREFIX),
            ("suffix_omen", "suffix", OMEN_SUFFIX),
        ):
            side = probabilities[side_key]
            if side.get("available"):
                if tr:
                    actions.append(
                        f"{omen_name} ({side_name}-only): %{_format_number(side['chance_percent'])} başarı şansı, beklenen ~{_format_number(side['expected_attempts'])} deneme; yalnızca açık {side_name} havuzu kullanıldı."
                    )
                else:
                    actions.append(
                        f"{omen_name} ({side_name}-only): {_format_number(side['chance_percent'])}% chance, ~{_format_number(side['expected_attempts'])} expected attempts; only the open {side_name} pool was used."
                    )
            elif target_resolved:
                if tr:
                    actions.append(
                        f"{omen_name} ({side_name}-only): bu hedef için hesaplanamadı ({side.get('reason', 'uygun açık havuz yok')})."
                    )
                else:
                    actions.append(
                        f"{omen_name} ({side_name}-only): not applicable for this target ({side.get('reason', 'no suitable open pool')})."
                    )
        return actions
    detail = REASON_TEXT[locale].get(unavailable_reason or "", "")
    actions.append(
        f"Olasılık hesaplanamadı: {detail}. Ağırlık veya hedef verisi tamamlanmadan oran/deneme sayısı tahmin edilmez."
        if tr
        else f"Probability was not calculated: {detail}. No odds or attempt count are guessed without complete weight/target data."
    )
    return actions


def suggest_crafting_path(
    conn: sqlite3.Connection,
    item_text: str,
    *,
    target_stat: str | None = None,
    locale: CraftingLocale | str = "tr",
) -> dict[str, Any]:
    """Suggest a deterministic, offline crafting path for a pasted item."""
    out_locale = normalize_explain_locale(locale)
    parsed = parse_item_text(item_text, locale="auto")
    doc = enrich_item(conn, parsed)

    base = doc.get("base")
    base_resolved = base is not None
    base_type = (base or {}).get("name") or doc.get("base_name")
    base_id = (base or {}).get("id")
    item_class = (
        doc.get("item_class")
        or (base or {}).get("item_class_name")
        or (base or {}).get("item_class")
    )
    item_level = doc.get("item_level")
    is_rare = str(doc.get("rarity") or parsed.rarity or "").strip().lower() == "rare"

    explicit_prefixes = 0
    explicit_suffixes = 0
    blocked_groups: set[str] = set()
    for mod in doc.get("mods") or []:
        if mod.get("category") == "implicit":
            continue
        match = mod.get("match") or {}
        generation = match.get("generation_type") or mod.get("generation_type")
        if generation not in ("prefix", "suffix"):
            continue
        if generation == "prefix":
            explicit_prefixes += 1
        else:
            explicit_suffixes += 1
        group = match.get("mod_group")
        if group:
            blocked_groups.add(str(group))

    open_affixes: dict[str, int] | None = None
    if is_rare:
        open_affixes = {
            "open_prefixes": max(0, 3 - explicit_prefixes),
            "open_suffixes": max(0, 3 - explicit_suffixes),
        }

    clean_target = collapse_space(target_stat) if target_stat is not None else ""
    target_input = clean_target or None
    target_resolved = False
    target_match_phrase: str | None = None
    target_resolution: dict[str, Any] = {
        "input": target_input,
        "matched_phrase": None,
        "matched_families": [],
        "matched_mod_count": 0,
        "reason": None,
    }

    pool: list[dict[str, Any]] = []
    tiers: dict[str, tuple[int, int]] = {}
    base_tags: list[str] = []
    if base_resolved and base_id:
        base_row = conn.execute("SELECT tags FROM base_items WHERE id = ?", (base_id,)).fetchone()
        if base_row is not None:
            base_tags = [str(tag) for tag in _json_list(base_row["tags"])]
        pool = _load_pool(conn, base_id)
        tiers = pool_tiers(conn, base_id)

    eligible: list[dict[str, Any]] = []
    if item_level is not None:
        eligible = [row for row in pool if row["req_level"] <= int(item_level)]
    pool_mod_ids = sorted({row["mod_id"] for row in pool})
    eligible_mod_ids = sorted({row["mod_id"] for row in eligible})
    stats = stats_for(conn, pool_mod_ids) if pool_mod_ids else {}
    weights = _load_weights(conn, eligible_mod_ids) if eligible_mod_ids else {}

    eligible_nonblocked = [row for row in eligible if row["mod_group"] not in blocked_groups]
    blocked_rows = [row for row in eligible if row["mod_group"] in blocked_groups]
    above_level_rows = (
        [row for row in pool if row["req_level"] > int(item_level)]
        if item_level is not None
        else []
    )

    open_prefixes = open_affixes["open_prefixes"] if open_affixes else 0
    open_suffixes = open_affixes["open_suffixes"] if open_affixes else 0
    open_total = open_prefixes + open_suffixes
    open_pool = [
        row
        for row in eligible_nonblocked
        if (row["generation_type"] == "prefix" and open_prefixes > 0)
        or (row["generation_type"] == "suffix" and open_suffixes > 0)
    ]

    # Weight map only for rows that can occupy an open slot.
    row_weights: dict[tuple[str, str], int | None] = {}
    missing_weight_ids: list[str] = []
    for row in open_pool:
        weight = _effective_weight(weights.get(row["mod_id"]), base_tags)
        row_weights[(row["generation_type"], row["mod_id"])] = weight
        if weight is None and row["mod_id"] not in missing_weight_ids:
            missing_weight_ids.append(row["mod_id"])

    prefix_weight = sum(
        weight
        for (generation, _mod_id), weight in row_weights.items()
        if generation == "prefix" and weight is not None
    )
    suffix_weight = sum(
        weight
        for (generation, _mod_id), weight in row_weights.items()
        if generation == "suffix" and weight is not None
    )
    open_weight = prefix_weight + suffix_weight

    # Target matching: choose the most specific phrase that exists anywhere in the
    # base pool, then classify where it can actually roll (open vs blocked/above level).
    target_matched_rows: list[dict[str, Any]] = []
    if target_input is not None and pool:
        tr_templates = get_tr_mod_templates()
        phrases = _target_phrases(target_input)
        target_resolution["phrases"] = phrases
        matched_pool_phrase, matched_pool_rows = _matched_rows(
            pool, phrases, stats=stats, tr_templates=tr_templates
        )
        if matched_pool_phrase is not None:
            target_match_phrase = matched_pool_phrase
            target_resolution["matched_phrase"] = matched_pool_phrase
            matched_keys = {
                (row["generation_type"], row["mod_id"]) for row in matched_pool_rows
            }
            target_matched_rows = [
                row
                for row in eligible_nonblocked
                if (row["generation_type"], row["mod_id"]) in matched_keys
            ]
            if target_matched_rows:
                target_resolved = True
                target_resolution["matched_mod_count"] = len(target_matched_rows)
                family_entries = _family_entries(target_matched_rows, tiers)
                target_resolution["matched_families"] = [
                    {
                        "generation_type": entry["generation_type"],
                        "mod_group": entry["mod_group"],
                        "mod_id": entry["mod_id"],
                        "name": entry["name"],
                        "tier": entry["tier"],
                        "family_size": entry["family_size"],
                        "required_level": entry["required_level"],
                        "text": entry["text"],
                    }
                    for entry in family_entries
                ]
            else:
                blocked_matches = [
                    row
                    for row in blocked_rows
                    if (row["generation_type"], row["mod_id"]) in matched_keys
                ]
                above_matches = [
                    row
                    for row in above_level_rows
                    if (row["generation_type"], row["mod_id"]) in matched_keys
                ]
                if blocked_matches:
                    target_resolution["reason"] = "target_blocked_by_existing_mod_group"
                    target_resolution["blocked_groups"] = sorted(
                        {row["mod_group"] for row in blocked_matches}
                    )
                elif above_matches:
                    target_resolution["reason"] = "target_above_item_level"
                    target_resolution["above_item_level_required"] = min(
                        row["req_level"] for row in above_matches
                    )
                else:
                    target_resolution["reason"] = "target_not_found_in_pool"
        else:
            target_resolution["reason"] = "target_not_found_in_pool"

    top_families: list[dict[str, Any]] = []
    top_families_truncated = False
    if target_input is None and open_pool:
        top_families, top_families_truncated = _top_t1_t2_families(open_pool, tiers)

    # Decide whether a probability can be established.
    unavailable_reason: str | None = None
    if not base_resolved:
        unavailable_reason = "base_not_resolved"
    elif item_level is None:
        unavailable_reason = "item_level_missing"
    elif not is_rare:
        unavailable_reason = "not_rare"
    elif open_total <= 0:
        unavailable_reason = "no_open_affixes"
    elif target_input is None:
        unavailable_reason = "target_stat_not_provided"
    elif not target_resolved:
        unavailable_reason = target_resolution.get("reason") or "target_not_found_in_pool"
    elif missing_weight_ids:
        unavailable_reason = "spawn_weights_missing"
    elif open_weight <= 0:
        unavailable_reason = "pool_weight_zero"
    else:
        matched_keys = {(row["generation_type"], row["mod_id"]) for row in target_matched_rows}
        open_target_rows = [
            row
            for row in open_pool
            if (row["generation_type"], row["mod_id"]) in matched_keys
        ]
        target_weight = sum(
            row_weights[(row["generation_type"], row["mod_id"])] or 0
            for row in open_target_rows
        )
        if target_weight <= 0:
            unavailable_reason = "target_not_in_open_pool"

    probabilities: dict[str, Any] = {}
    probability_available = unavailable_reason is None
    target_weight_value: int | None = None
    if probability_available:
        matched_keys = {(row["generation_type"], row["mod_id"]) for row in target_matched_rows}
        open_target_rows = [
            row for row in open_pool if (row["generation_type"], row["mod_id"]) in matched_keys
        ]
        target_weight_value = sum(
            row_weights[(row["generation_type"], row["mod_id"])] or 0
            for row in open_target_rows
        )
        target_prefix_weight = sum(
            row_weights[(row["generation_type"], row["mod_id"])] or 0
            for row in open_target_rows
            if row["generation_type"] == "prefix"
        )
        target_suffix_weight = sum(
            row_weights[(row["generation_type"], row["mod_id"])] or 0
            for row in open_target_rows
            if row["generation_type"] == "suffix"
        )
        probabilities = {
            "normal_exalted": _prob_entry(
                available=True,
                target_weight=target_weight_value,
                pool_weight=open_weight,
            ),
            "prefix_omen": _prob_entry(
                available=open_prefixes > 0 and prefix_weight > 0 and target_prefix_weight > 0,
                target_weight=target_prefix_weight,
                pool_weight=prefix_weight,
                reason=(
                    None
                    if open_prefixes > 0 and prefix_weight > 0 and target_prefix_weight > 0
                    else (
                        "no_open_prefix"
                        if open_prefixes <= 0
                        else (
                            "prefix_pool_weight_zero"
                            if prefix_weight <= 0
                            else "target_not_in_prefix_pool"
                        )
                    )
                ),
            ),
            "suffix_omen": _prob_entry(
                available=open_suffixes > 0 and suffix_weight > 0 and target_suffix_weight > 0,
                target_weight=target_suffix_weight,
                pool_weight=suffix_weight,
                reason=(
                    None
                    if open_suffixes > 0 and suffix_weight > 0 and target_suffix_weight > 0
                    else (
                        "no_open_suffix"
                        if open_suffixes <= 0
                        else (
                            "suffix_pool_weight_zero"
                            if suffix_weight <= 0
                            else "target_not_in_suffix_pool"
                        )
                    )
                ),
            ),
        }

    pool_summary: dict[str, Any] = {
        "total_pool_mods": len(pool),
        "eligible_mods": len(eligible),
        "excluded_by_item_level": len(pool) - len(eligible) if item_level is not None else len(pool),
        "excluded_by_existing_groups": len(eligible) - len(eligible_nonblocked),
        "eligible_prefixes": sum(1 for row in eligible_nonblocked if row["generation_type"] == "prefix"),
        "eligible_suffixes": sum(1 for row in eligible_nonblocked if row["generation_type"] == "suffix"),
        "open_prefix_pool_mods": sum(
            1 for row in open_pool if row["generation_type"] == "prefix"
        ),
        "open_suffix_pool_mods": sum(
            1 for row in open_pool if row["generation_type"] == "suffix"
        ),
        "blocked_mod_groups": sorted(blocked_groups),
        "weights_available": not missing_weight_ids and bool(open_pool),
        "missing_weight_mod_ids": sorted(missing_weight_ids),
        "prefix_weight": prefix_weight if not missing_weight_ids else None,
        "suffix_weight": suffix_weight if not missing_weight_ids else None,
        "open_pool_weight": open_weight if not missing_weight_ids and open_pool else None,
        "target_weight": target_weight_value,
        "top_t1_t2_families": top_families,
        "top_t1_t2_truncated": top_families_truncated,
    }

    recommended_actions = _recommended_actions(
        locale=out_locale,
        base_resolved=base_resolved,
        base_type=base_type,
        item_level=item_level,
        is_rare=is_rare,
        open_affixes=open_affixes,
        probability_available=probability_available,
        unavailable_reason=unavailable_reason,
        target_input=target_input,
        target_resolved=target_resolved,
        target_match_phrase=target_match_phrase,
        probabilities=probabilities,
        top_families=top_families,
    )

    summary_lines: list[str] = []
    if out_locale == "tr":
        summary_lines.append("Craft yolu değerlendirmesi — deterministik ve çevrimdışı")
        summary_lines.append(
            f"Base: {base_type or '?'} · Sınıf: {item_class or '?'} · Eşya seviyesi: {item_level if item_level is not None else '?'}"
        )
        if open_affixes is None:
            summary_lines.append("Açık yuvalar: yalnızca Rare eşyalar için hesaplanır.")
        else:
            summary_lines.append(
                f"Açık yuvalar: {open_affixes['open_prefixes']} prefix, {open_affixes['open_suffixes']} suffix"
            )
        if target_input is None:
            summary_lines.append("Hedef stat verilmedi.")
            if top_families:
                summary_lines.append(f"Açık yuvalardaki T1–T2 aileler ({len(top_families)}):")
                for entry in top_families:
                    summary_lines.append(
                        f"- {entry['generation_type']} · {entry['mod_group']} · T{entry['tier']} · {entry['text']}"
                    )
            elif open_affixes is not None and open_affixes["open_prefixes"] + open_affixes["open_suffixes"] > 0:
                summary_lines.append("Bu eşya seviyesinde açık yuvalara uygun T1–T2 aile yok.")
        elif target_resolved:
            summary_lines.append(
                f"Hedef: '{target_input}' → eşleşen terim: {target_match_phrase} ({target_resolution.get('matched_mod_count', 0)} mod)"
            )
            if target_resolution.get("matched_families"):
                summary_lines.append("Eşleşen aileler:")
                for entry in target_resolution["matched_families"][:10]:
                    summary_lines.append(
                        f"- {entry['generation_type']} · {entry['mod_group']} · T{entry['tier']} · {entry['text']}"
                    )
        else:
            detail = REASON_TEXT[out_locale].get(
                unavailable_reason or "", "hedef çözülemedi"
            )
            summary_lines.append(f"Hedef: '{target_input}' çözülemedi — {detail}.")
        if probability_available:
            normal = probabilities["normal_exalted"]
            summary_lines.append(
                f"Normal Exalted Orb şansı: %{_format_number(normal['chance_percent'])} · beklenen ~{_format_number(normal['expected_attempts'])} deneme (hedef ağırlık {normal['target_weight']} / havuz ağırlık {normal['pool_weight']})"
            )
            for side_key, side_label in (
                ("prefix_omen", "Prefix-only Omen"),
                ("suffix_omen", "Suffix-only Omen"),
            ):
                side = probabilities[side_key]
                if side.get("available"):
                    summary_lines.append(
                        f"{side_label}: %{_format_number(side['chance_percent'])} · beklenen ~{_format_number(side['expected_attempts'])} deneme ({side['target_weight']} / {side['pool_weight']})"
                    )
                else:
                    summary_lines.append(
                        f"{side_label}: uygulanamaz ({side.get('reason', 'uygun değil')})"
                    )
        elif unavailable_reason:
            detail = REASON_TEXT[out_locale].get(unavailable_reason, unavailable_reason)
            summary_lines.append(f"Olasılık hesaplanmadı: {detail}.")
        summary_lines.append("Öneriler:")
        for action in recommended_actions:
            summary_lines.append(f"- {action}")
        summary_lines.append(
            "Not: RePoE dışa aktarımındaki affix ağırlıkları tek tip 0/1'dir; oranlar gizli oyun ağırlığı veya fiyat/maliyet iddiası değildir."
        )
    else:
        summary_lines.append("Crafting path evaluation — deterministic and offline")
        summary_lines.append(
            f"Base: {base_type or '?'} · Class: {item_class or '?'} · Item level: {item_level if item_level is not None else '?'}"
        )
        if open_affixes is None:
            summary_lines.append("Open affixes: only calculated for Rare items.")
        else:
            summary_lines.append(
                f"Open affixes: {open_affixes['open_prefixes']} prefix, {open_affixes['open_suffixes']} suffix"
            )
        if target_input is None:
            summary_lines.append("No target stat provided.")
            if top_families:
                summary_lines.append(f"T1–T2 families in open slots ({len(top_families)}):")
                for entry in top_families:
                    summary_lines.append(
                        f"- {entry['generation_type']} · {entry['mod_group']} · T{entry['tier']} · {entry['text']}"
                    )
            elif open_affixes is not None and open_affixes["open_prefixes"] + open_affixes["open_suffixes"] > 0:
                summary_lines.append("No T1–T2 family is available in the open slots at this item level.")
        elif target_resolved:
            summary_lines.append(
                f"Target: '{target_input}' → matched phrase: {target_match_phrase} ({target_resolution.get('matched_mod_count', 0)} mods)"
            )
            if target_resolution.get("matched_families"):
                summary_lines.append("Matched families:")
                for entry in target_resolution["matched_families"][:10]:
                    summary_lines.append(
                        f"- {entry['generation_type']} · {entry['mod_group']} · T{entry['tier']} · {entry['text']}"
                    )
        else:
            detail = REASON_TEXT[out_locale].get(
                unavailable_reason or "", "target could not be resolved"
            )
            summary_lines.append(f"Target: '{target_input}' not resolved — {detail}.")
        if probability_available:
            normal = probabilities["normal_exalted"]
            summary_lines.append(
                f"Normal Exalted Orb chance: {_format_number(normal['chance_percent'])}% · ~{_format_number(normal['expected_attempts'])} expected attempts (target weight {normal['target_weight']} / pool weight {normal['pool_weight']})"
            )
            for side_key, side_label in (
                ("prefix_omen", "Prefix-only Omen"),
                ("suffix_omen", "Suffix-only Omen"),
            ):
                side = probabilities[side_key]
                if side.get("available"):
                    summary_lines.append(
                        f"{side_label}: {_format_number(side['chance_percent'])}% · ~{_format_number(side['expected_attempts'])} expected attempts ({side['target_weight']} / {side['pool_weight']})"
                    )
                else:
                    summary_lines.append(
                        f"{side_label}: not applicable ({side.get('reason', 'unavailable')})"
                    )
        elif unavailable_reason:
            detail = REASON_TEXT[out_locale].get(unavailable_reason, unavailable_reason)
            summary_lines.append(f"Probability not calculated: {detail}.")
        summary_lines.append("Recommended actions:")
        for action in recommended_actions:
            summary_lines.append(f"- {action}")
        summary_lines.append(
            "Note: affix weights in the current RePoE export are uniform 0/1; these ratios are not claims of hidden game weights, prices or costs."
        )

    return {
        "locale": out_locale,
        "input_locale": parsed.locale,
        "base_type": base_type,
        "base_resolved": base_resolved,
        "base_id": base_id,
        "item_class": item_class,
        "item_level": item_level,
        "rarity": doc.get("rarity") or parsed.rarity,
        "open_affixes": open_affixes,
        "probability_available": probability_available,
        "probability_unavailable_reason": unavailable_reason,
        "probability_unavailable_detail": (
            REASON_TEXT[out_locale].get(unavailable_reason)
            if unavailable_reason is not None
            else None
        ),
        "target_stat": target_input,
        "target_resolved": target_resolved,
        "target_resolution": target_resolution,
        "pool_summary": pool_summary,
        "probabilities": probabilities,
        "recommended_actions": recommended_actions,
        "summary_text": "\n".join(summary_lines),
        "notes": list(CRAFTING_NOTES[out_locale]),
    }
