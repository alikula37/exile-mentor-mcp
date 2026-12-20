"""Deterministic, offline Trade/Merchant search-filter generation (TR/EN).

The function parses and enriches a pasted Path of Exile 2 item using the same
data kernel as ``parse_item`` / ``explain_item`` and turns the matched mod lines
into structured filter suggestions. It never calls the network, never produces
prices/DPS/drop rates, and reports every excluded line together with its reason.
"""

from __future__ import annotations

import re
import sqlite3
from typing import Any, Literal

from exile_mentor.explain import normalize_explain_locale
from exile_mentor.parser import parse_item_text
from exile_mentor.parser.enrich import enrich_item

SUPPORTED_TRADE_MODES = ("exact", "upgrade", "similar")
TradeMode = Literal["exact", "upgrade", "similar"]
TradeLocale = Literal["tr", "en"]

MODE_FACTORS: dict[str, float] = {
    "exact": 0.9,
    "upgrade": 1.1,
    "similar": 0.9,
}

MODE_LABELS: dict[str, dict[str, str]] = {
    "tr": {
        "exact": "birebir (mevcut roll'ün %90 alt sınırı)",
        "upgrade": "yükseltme (bir üst Tier ve mevcut roll'ün %110 alt sınırı)",
        "similar": "benzer (T1–T3 değerli modlar; implicit modlar tier bilgisi olmasa da korunur)",
    },
    "en": {
        "exact": "exact (90% of current rolls as lower bounds)",
        "upgrade": "upgrade (one tier higher and 110% of current rolls as lower bounds)",
        "similar": "similar (valuable T1–T3 mods; implicit mods are kept even without tier info)",
    },
}

DROP_REASON_TEXT: dict[str, dict[str, str]] = {
    "tr": {
        "unmatched_mod": "mod yerel veri havuzunda eşleşmedi",
        "no_roll_values": "mod satırında sayısal roll değeri yok",
        "no_stat_id": "eşleşen modda istatistik kimliği yok",
        "roll_stat_mismatch": "roll sayısı ile istatistik sayısı uyuşmuyor",
        "low_tier": "Tier 4 veya üzeri dolgu mod (similar modunda elendi)",
        "tier_unknown": "Tier bilgisi yok (similar modunda elendi)",
    },
    "en": {
        "unmatched_mod": "mod line did not match the local data pool",
        "no_roll_values": "mod line has no numeric roll value",
        "no_stat_id": "matched mod has no stat identifier",
        "roll_stat_mismatch": "number of rolls does not match number of stats",
        "low_tier": "Tier 4 or lower-value filler mod (dropped in similar mode)",
        "tier_unknown": "tier is unknown (dropped in similar mode)",
    },
}

NOTES: dict[str, list[str]] = {
    "tr": [
        "Bu çıktı deterministik ve çevrimdışı bir filtre önerisidir; fiyat, DPS veya düşüş oranı üretmez.",
        "stat_id yerel RePoE istatistik kimliğidir; resmi Trade/Merchant arayüzü farklı stat hash'leri kullanabilir, bu yüzden görünen etiket/stat metniyle eşleştirin.",
        "Tier'lar base eşyaya göre hesaplanır: T1, o base'e çıkabilen en yüksek seviyeli moddur.",
    ],
    "en": [
        "This is a deterministic, offline filter suggestion; it does not produce prices, DPS or drop rates.",
        "stat_id is the local RePoE stat identifier; the official Trade/Merchant UI may use different stat hashes, so match by the displayed label/stat text.",
        "Tiers are per base item: T1 is the highest required-level tier spawnable on that base.",
    ],
}


def normalize_trade_mode(mode: str | None) -> str:
    value = (mode or "").strip().lower()
    if value not in SUPPORTED_TRADE_MODES:
        raise ValueError(
            f"Unsupported trade mode {mode!r}. Expected one of: {', '.join(SUPPORTED_TRADE_MODES)}."
        )
    return value


def _drop(
    dropped: list[dict[str, Any]],
    *,
    locale: str,
    text: str | None,
    category: str | None,
    reason: str,
    detail: str | None = None,
) -> None:
    entry: dict[str, Any] = {
        "text": text or "",
        "category": category,
        "reason": reason,
        "reason_text": DROP_REASON_TEXT[locale][reason],
    }
    if detail:
        entry["detail"] = detail
    dropped.append(entry)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


_BARE_NUMBER_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")


def _number(token: str) -> int | float:
    return float(token) if "." in token else int(token)


def _roll_values(mod: dict[str, Any]) -> list[int | float] | None:
    """Return the concrete roll values from parsed rolls or bare clipboard numbers.

    Plain clipboard lines (``+130 to maximum Life``) carry their number in the
    text without the annotated ``(min-max)`` suffix, so ``rolls`` is empty for
    them. Fall back to the numbers in the line so plain TR/EN pastes work too.
    """
    rolls = mod.get("rolls") or []
    if rolls:
        values = [roll.get("value") for roll in rolls]
        if not all(_is_number(value) for value in values):
            return None
        return values
    numbers = _BARE_NUMBER_RE.findall(mod.get("text") or "")
    return [_number(token) for token in numbers] if numbers else None


def _compose_summary(
    *,
    locale: str,
    mode: str,
    base_type: str | None,
    base_resolved: bool,
    item_class: str | None,
    min_item_level: int | None,
    filters: list[dict[str, Any]],
    dropped: list[dict[str, Any]],
) -> str:
    level = "?" if min_item_level is None else str(min_item_level)
    lines: list[str] = []
    if locale == "tr":
        lines.append(f"Trade/Merchant filtresi — mod: {MODE_LABELS['tr'][mode]}")
        lines.append(
            f"Base: {base_type or '?'} · Sınıf: {item_class or '?'} · Minimum eşya seviyesi: {level}"
        )
        if not base_resolved:
            lines.append(
                "Uyarı: base türü yerel veride çözülemedi; mod filtreleri sınırlı veya boş olabilir."
            )
        if filters:
            lines.append(f"Filtreler ({len(filters)}):")
            for item in filters:
                tier = item.get("tier")
                tier_text = f"T{tier}" if tier is not None else "örtük/tier yok"
                category = " (implicit)" if item.get("category") == "implicit" else ""
                lines.append(
                    f"- {item['label']} → stat_id: {item['stat_id']} · alt sınır: "
                    f"{item['min_value']} · Tier: {tier_text}{category}"
                )
        else:
            lines.append("Uygulanabilir filtre yok (eşleşen sayısal mod bulunamadı).")
        if dropped:
            lines.append(f"Elenen modlar ({len(dropped)}):")
            for item in dropped:
                detail = f" [{item['detail']}]" if item.get("detail") else ""
                lines.append(
                    f"- {item['text'] or '(boş satır)'} — {item['reason_text']}{detail}"
                )
        else:
            lines.append("Elenen mod yok.")
        lines.append(
            "Not: stat_id yerel RePoE istatistik kimliğidir; Trade/Merchant ekranında "
            "görünen stat metnini/etiketi kullanın."
        )
    else:
        lines.append(f"Trade/Merchant filter — mode: {MODE_LABELS['en'][mode]}")
        lines.append(
            f"Base: {base_type or '?'} · Class: {item_class or '?'} · Minimum item level: {level}"
        )
        if not base_resolved:
            lines.append(
                "Warning: base type was not resolved in local data; mod filters may be limited or empty."
            )
        if filters:
            lines.append(f"Filters ({len(filters)}):")
            for item in filters:
                tier = item.get("tier")
                tier_text = f"T{tier}" if tier is not None else "implicit/no tier"
                category = " (implicit)" if item.get("category") == "implicit" else ""
                lines.append(
                    f"- {item['label']} → stat_id: {item['stat_id']} · min: "
                    f"{item['min_value']} · Tier: {tier_text}{category}"
                )
        else:
            lines.append("No applicable filters (no matched numeric mods).")
        if dropped:
            lines.append(f"Dropped mods ({len(dropped)}):")
            for item in dropped:
                detail = f" [{item['detail']}]" if item.get("detail") else ""
                lines.append(
                    f"- {item['text'] or '(empty line)'} — {item['reason_text']}{detail}"
                )
        else:
            lines.append("No dropped mods.")
        lines.append(
            "Note: stat_id is the local RePoE stat identifier; use the displayed stat "
            "text/label in the Trade/Merchant UI."
        )
    return "\n".join(lines)


def generate_trade_query(
    conn: sqlite3.Connection,
    item_text: str,
    *,
    mode: TradeMode | str = "similar",
    locale: TradeLocale | str = "tr",
) -> dict[str, Any]:
    """Generate deterministic Trade/Merchant filter suggestions from clipboard item text."""
    trade_mode = normalize_trade_mode(mode)
    out_locale = normalize_explain_locale(locale)
    parsed = parse_item_text(item_text, locale="auto")
    doc = enrich_item(conn, parsed)

    base = doc.get("base")
    base_resolved = base is not None
    base_type = (base or {}).get("name") or doc.get("base_name")
    item_class = (
        doc.get("item_class")
        or (base or {}).get("item_class_name")
        or (base or {}).get("item_class")
    )
    min_item_level = doc.get("item_level")

    filters: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    factor = MODE_FACTORS[trade_mode]

    for mod in doc.get("mods") or []:
        text = mod.get("text")
        category = mod.get("category")
        match = mod.get("match")
        if not match:
            _drop(
                dropped,
                locale=out_locale,
                text=text,
                category=category,
                reason="unmatched_mod",
                detail=mod.get("unmatched_reason"),
            )
            continue

        current_tier = match.get("tier")
        target_tier: int | None
        if trade_mode == "upgrade":
            target_tier = max(1, int(current_tier) - 1) if isinstance(current_tier, int) else None
        elif trade_mode == "similar":
            if current_tier is None:
                # Implicit mods often have no per-base spawn tier; keep them in similar mode.
                if category != "implicit":
                    _drop(
                        dropped,
                        locale=out_locale,
                        text=text,
                        category=category,
                        reason="tier_unknown",
                    )
                    continue
                target_tier = None
            elif int(current_tier) >= 4:
                _drop(
                    dropped,
                    locale=out_locale,
                    text=text,
                    category=category,
                    reason="low_tier",
                    detail=f"tier={current_tier}",
                )
                continue
            else:
                target_tier = int(current_tier)
        else:
            target_tier = int(current_tier) if isinstance(current_tier, int) else None

        stats = match.get("stats") or []
        values = _roll_values(mod)
        if not stats or any(not stat.get("id") for stat in stats):
            _drop(
                dropped,
                locale=out_locale,
                text=text,
                category=category,
                reason="no_stat_id",
            )
            continue
        if not values:
            _drop(
                dropped,
                locale=out_locale,
                text=text,
                category=category,
                reason="no_roll_values",
            )
            continue
        if len(stats) != len(values):
            _drop(
                dropped,
                locale=out_locale,
                text=text,
                category=category,
                reason="roll_stat_mismatch",
                detail=f"stats={len(stats)}, rolls={len(values)}",
            )
            continue

        label = text or match.get("text") or match.get("name") or match.get("mod_id") or ""
        for stat, raw_value in zip(stats, values, strict=True):
            value = float(raw_value)
            filters.append(
                {
                    "stat_id": stat["id"],
                    "label": label,
                    "tier": target_tier,
                    "min_value": int(value * factor),
                    "mod_id": match.get("mod_id"),
                    "category": category,
                    "generation_type": match.get("generation_type"),
                    "current_value": raw_value,
                    "source_tier": current_tier,
                }
            )

    summary_text = _compose_summary(
        locale=out_locale,
        mode=trade_mode,
        base_type=base_type,
        base_resolved=base_resolved,
        item_class=item_class,
        min_item_level=min_item_level,
        filters=filters,
        dropped=dropped,
    )
    return {
        "locale": out_locale,
        "input_locale": parsed.locale,
        "mode": trade_mode,
        "base_type": base_type,
        "base_resolved": base_resolved,
        "item_class": item_class,
        "min_item_level": min_item_level,
        "filters": filters,
        "dropped_mods": dropped,
        "summary_text": summary_text,
        "notes": list(NOTES[out_locale]),
    }


# --------------------------------------------------------------------------- merchant value

MOD_TIER_POINTS: dict[int, int] = {1: 25, 2: 18, 3: 12, 4: 5}

SYNERGY_MAX_POINTS = 30

SYNERGY_TEXT: dict[str, dict[str, str]] = {
    "tr": {
        "boots_movement_speed": "Çizmeler: Hareket Hızı sinerjisi",
        "boots_defence": "Çizmeler: Can veya Enerji Kalkanı sinerjisi",
        "boots_resistance": "Çizmeler: Direnç sinerjisi",
        "jewellery_primary": "Yüzük/Kolye: Can, Enerji Kalkanı veya Ruh sinerjisi",
        "jewellery_secondary": (
            "Yüzük/Kolye: Direnç, özellik, saldırı/büyü hızı veya +Beceri seviyesi sinerjisi"
        ),
        "armour_defence": "Zırh: Savunma, Can veya Enerji Kalkanı sinerjisi",
        "armour_first_resistance": "Zırh: Yüksek tier direnç sinerjisi",
        "armour_second_resistance": "Zırh: İkinci yüksek tier direnç sinerjisi",
        "weapon_damage": "Silah: Yerel fiziksel/elemental hasar sinerjisi",
        "weapon_speed": "Silah: Saldırı veya büyü hızı sinerjisi",
        "weapon_crit_or_skill": "Silah: Kritik veya +Beceri seviyesi sinerjisi",
        "other_two_top_tiers": "Diğer sınıf: En az iki T1–T2 mod sinerjisi",
    },
    "en": {
        "boots_movement_speed": "Boots: Movement Speed synergy",
        "boots_defence": "Boots: Life or Energy Shield synergy",
        "boots_resistance": "Boots: Resistance synergy",
        "jewellery_primary": "Ring/Amulet: Life, Energy Shield or Spirit synergy",
        "jewellery_secondary": (
            "Ring/Amulet: Resistance, attribute, attack/cast speed or +Skill Level synergy"
        ),
        "armour_defence": "Armour: Defence, Life or Energy Shield synergy",
        "armour_first_resistance": "Armour: High-tier resistance synergy",
        "armour_second_resistance": "Armour: Second high-tier resistance synergy",
        "weapon_damage": "Weapon: Local physical/elemental damage synergy",
        "weapon_speed": "Weapon: Attack or cast speed synergy",
        "weapon_crit_or_skill": "Weapon: Critical or +Skill Level synergy",
        "other_two_top_tiers": "Other class: At least two T1-T2 mods synergy",
    },
}

VERDICT_LABELS: dict[str, dict[str, str]] = {
    "tr": {
        "high_value_item": "yüksek değerli eşya (yüksek skor ve en az iki T1–T2 mod)",
        "merchant_tab_list": "Merchant tab'a konabilir (sağlam, orta-yüksek skor)",
        "niche_craft_base": "niş craft tabanı (T1 mod ve açık yuva var)",
        "vendor_or_salvage": "vendor/salvage (düşük skor)",
    },
    "en": {
        "high_value_item": "high-value item (high score and at least two T1-T2 mods)",
        "merchant_tab_list": "worth listing on the Merchant tab (solid mid/high score)",
        "niche_craft_base": "niche craft base (has a T1 mod and an open affix)",
        "vendor_or_salvage": "vendor or salvage (low score)",
    },
}

MERCHANT_NOTES: dict[str, list[str]] = {
    "tr": [
        "Bu değerlendirme deterministik ve çevrimdışıdır; canlı piyasa fiyatı, Divine/Exalted değeri veya satış süresi tahmini üretmez.",
        "Puan yalnızca eşleşen explicit modların per-base Tier değerleri, generation_type bilgisi ve stat_id/anahtar kelime sinerji kurallarından hesaplanır.",
        "Tier'lar base eşyaya göre hesaplanır: T1, o base'e çıkabilen en yüksek seviyeli moddur.",
    ],
    "en": [
        "This evaluation is deterministic and offline; it does not produce live market prices, Divine/Exalted values or time-to-sell estimates.",
        "The score is computed only from matched explicit mods' per-base tiers, generation_type data and stat_id/keyword synergy rules.",
        "Tiers are per base item: T1 is the highest required-level tier spawnable on that base.",
    ],
}

CRAFT_HINT_TEMPLATES: dict[str, str] = {
    "tr": (
        "Craft önerisi: {open_text} açık ve en az bir T1 mod mevcut. Mevcut T1 modları "
        "koruyarak açık yuvalar için Essence, Exalted Orb veya Omen seçenekleri "
        "değerlendirilebilir; bu araç başarı oranı, maliyet veya piyasa değeri hesaplamaz."
    ),
    "en": (
        "Craft hint: there are {open_text} open and at least one T1 mod. While keeping "
        "existing T1 mods, Essence, Exalted Orb or Omen options can be considered for the "
        "open affixes; this tool does not compute success rates, cost or market value."
    ),
}


def _affix_generation(mod: dict[str, Any]) -> str | None:
    match = mod.get("match") or {}
    generation = match.get("generation_type") or mod.get("generation_type")
    return generation if generation in ("prefix", "suffix") else None


def _mod_signals(mod: dict[str, Any]) -> list[str]:
    match = mod.get("match") or {}
    signals: list[str] = []
    for stat in match.get("stats") or []:
        sid = str(stat.get("id") or "").strip().lower()
        if sid:
            signals.append(sid)
    for key in ("mod_group", "mod_id"):
        value = str(match.get(key) or "").strip().lower()
        if value:
            signals.append(value)
    return signals


def _any_signal(signals: list[str], *needles: str) -> bool:
    return any(needle in signal for signal in signals for needle in needles)


def _is_life_signal(signals: list[str]) -> bool:
    return any(
        ("leech" not in signal)
        and (
            "maximum_life" in signal
            or "increasedlife" in signal
            or signal.endswith("life")
            or "_life_" in signal
        )
        for signal in signals
    )


def _is_energy_shield_signal(signals: list[str]) -> bool:
    return _any_signal(signals, "energy_shield", "energyshield")


def _is_spirit_signal(signals: list[str]) -> bool:
    return _any_signal(signals, "spirit")


def _is_resistance_signal(signals: list[str]) -> bool:
    return _any_signal(signals, "resistance", "resist")


def _is_attribute_signal(signals: list[str]) -> bool:
    return _any_signal(signals, "strength", "dexterity", "intelligence", "attribute")


def _is_speed_signal(signals: list[str]) -> bool:
    return _any_signal(signals, "attack_speed", "cast_speed", "attackspeed", "castspeed")


def _is_skill_level_signal(signals: list[str]) -> bool:
    return _any_signal(signals, "skill_level", "level_of", "all_skill")


def _is_defence_signal(signals: list[str]) -> bool:
    return _is_life_signal(signals) or _is_energy_shield_signal(signals) or _any_signal(
        signals, "armour", "armor", "evasion", "ward"
    )


def _is_local_damage_signal(signals: list[str]) -> bool:
    return any(
        "local" in signal
        and any(word in signal for word in ("damage", "physical", "elemental"))
        for signal in signals
    )


def _is_crit_signal(signals: list[str]) -> bool:
    return _any_signal(signals, "critical", "crit_chance")


def _item_family(item_class: str | None) -> str:
    cls = (item_class or "").strip().lower()
    if "boot" in cls or "çizme" in cls:
        return "boots"
    if any(word in cls for word in ("ring", "amulet", "yüzük", "kolye")):
        return "jewellery"
    if any(
        word in cls
        for word in (
            "body armour",
            "body armor",
            "helmet",
            "glove",
            "başlık",
            "miğfer",
            "eldiven",
            "zırh",
        )
    ):
        return "armour"
    if any(
        word in cls
        for word in (
            "weapon",
            "bow",
            "wand",
            "sceptre",
            "staff",
            "mace",
            "sword",
            "axe",
            "spear",
            "crossbow",
            "quarterstaff",
            "dagger",
            "claw",
            "focus",
            "foci",
            "quiver",
            "yay",
            "asa",
            "kılıç",
            "balta",
            "mızrak",
            "sadık",
        )
    ):
        return "weapon"
    return "other"


def _merchant_synergies(
    *,
    item_class: str | None,
    explicit_mods: list[dict[str, Any]],
    all_signals: list[str],
    locale: str,
) -> tuple[list[dict[str, Any]], int]:
    family = _item_family(item_class)
    entries: list[dict[str, Any]] = []

    def add(synergy_id: str, points: int) -> None:
        entries.append(
            {
                "id": synergy_id,
                "description": SYNERGY_TEXT[locale][synergy_id],
                "points": points,
            }
        )

    life = _is_life_signal(all_signals)
    energy_shield = _is_energy_shield_signal(all_signals)
    resistance = _is_resistance_signal(all_signals)
    speed = _is_speed_signal(all_signals)
    skill_level = _is_skill_level_signal(all_signals)
    top_tier_mods = [
        mod for mod in explicit_mods if isinstance(mod["tier"], int) and mod["tier"] <= 2
    ]

    if family == "boots":
        if _any_signal(all_signals, "movement_speed", "movement_velocity", "movementspeed"):
            add("boots_movement_speed", 10)
        if life or energy_shield:
            add("boots_defence", 10)
        if resistance:
            add("boots_resistance", 10)
    elif family == "jewellery":
        if life or energy_shield or _is_spirit_signal(all_signals):
            add("jewellery_primary", 15)
        if (
            resistance
            or _is_attribute_signal(all_signals)
            or speed
            or skill_level
        ):
            add("jewellery_secondary", 15)
    elif family == "armour":
        if _is_defence_signal(all_signals):
            add("armour_defence", 15)
        high_res_mods = sum(
            1
            for mod in explicit_mods
            if isinstance(mod["tier"], int)
            and mod["tier"] <= 2
            and _is_resistance_signal(mod["signals"])
        )
        if high_res_mods >= 1:
            add("armour_first_resistance", 10)
        if high_res_mods >= 2:
            add("armour_second_resistance", 5)
    elif family == "weapon":
        if _is_local_damage_signal(all_signals):
            add("weapon_damage", 10)
        if speed:
            add("weapon_speed", 10)
        if _is_crit_signal(all_signals) or skill_level:
            add("weapon_crit_or_skill", 10)
    elif len(top_tier_mods) >= 2:
        add("other_two_top_tiers", 10)

    return entries, min(SYNERGY_MAX_POINTS, sum(entry["points"] for entry in entries))


def _open_affixes(
    *,
    is_rare: bool,
    mods: list[dict[str, Any]],
) -> dict[str, int] | None:
    if not is_rare:
        return None
    prefixes = sum(1 for mod in mods if _affix_generation(mod) == "prefix")
    suffixes = sum(1 for mod in mods if _affix_generation(mod) == "suffix")
    return {
        "open_prefixes": max(0, 3 - prefixes),
        "open_suffixes": max(0, 3 - suffixes),
    }


def _compose_merchant_summary(
    *,
    locale: str,
    base_type: str | None,
    item_class: str | None,
    item_level: int | None,
    score: int,
    mod_quality: int,
    synergy_points: int,
    verdict: str,
    synergies: list[dict[str, Any]],
    open_affixes: dict[str, int] | None,
    craft_hint: str | None,
) -> str:
    level = "?" if item_level is None else str(item_level)
    lines: list[str] = []
    if locale == "tr":
        lines.append("Merchant değer değerlendirmesi — deterministik ve çevrimdışı")
        lines.append(
            f"Base: {base_type or '?'} · Sınıf: {item_class or '?'} · Eşya seviyesi: {level}"
        )
        lines.append(
            f"Puan: {score}/100 (mod kalitesi: {mod_quality}, sinerji: {synergy_points})"
        )
        lines.append(f"Karar: {verdict} — {VERDICT_LABELS['tr'][verdict]}")
        if synergies:
            lines.append(f"Sinerjiler ({len(synergies)}):")
            for entry in synergies:
                lines.append(f"- {entry['description']} (+{entry['points']} puan)")
        else:
            lines.append("Sinerji bonusu yok.")
        if open_affixes is None:
            lines.append("Açık yuvalar: yalnızca Rare eşyalar için hesaplanır.")
        else:
            lines.append(
                "Açık yuvalar: "
                f"{open_affixes['open_prefixes']} prefix, {open_affixes['open_suffixes']} suffix"
            )
        if craft_hint:
            lines.append(craft_hint)
        else:
            lines.append(
                "Craft önerisi: yok (açık prefix/suffix yuvası ve en az bir T1 mod gerekli)."
            )
        lines.append("Not: canlı piyasa fiyatı veya Divine/Exalted değeri üretilmez.")
    else:
        lines.append("Merchant value evaluation — deterministic and offline")
        lines.append(
            f"Base: {base_type or '?'} · Class: {item_class or '?'} · Item level: {level}"
        )
        lines.append(
            f"Score: {score}/100 (mod quality: {mod_quality}, synergy: {synergy_points})"
        )
        lines.append(f"Verdict: {verdict} — {VERDICT_LABELS['en'][verdict]}")
        if synergies:
            lines.append(f"Synergies ({len(synergies)}):")
            for entry in synergies:
                lines.append(f"- {entry['description']} (+{entry['points']} points)")
        else:
            lines.append("No synergy bonus.")
        if open_affixes is None:
            lines.append("Open affixes: only calculated for Rare items.")
        else:
            lines.append(
                "Open affixes: "
                f"{open_affixes['open_prefixes']} prefix, {open_affixes['open_suffixes']} suffix"
            )
        if craft_hint:
            lines.append(craft_hint)
        else:
            lines.append(
                "Craft hint: none (requires an open prefix/suffix and at least one T1 mod)."
            )
        lines.append("Note: no live market price or Divine/Exalted value is produced.")
    return "\n".join(lines)


def _craft_hint(
    *,
    locale: str,
    open_affixes: dict[str, int] | None,
    t1_count: int,
) -> str | None:
    if not open_affixes or t1_count < 1:
        return None
    open_prefixes = open_affixes["open_prefixes"]
    open_suffixes = open_affixes["open_suffixes"]
    if open_prefixes <= 0 and open_suffixes <= 0:
        return None
    if locale == "tr":
        parts = []
        if open_prefixes:
            parts.append(f"{open_prefixes} prefix")
        if open_suffixes:
            parts.append(f"{open_suffixes} suffix")
        open_text = " ve ".join(parts)
    else:
        parts = []
        if open_prefixes:
            parts.append(f"{open_prefixes} prefix")
        if open_suffixes:
            parts.append(f"{open_suffixes} suffix")
        open_text = " and ".join(parts)
    return CRAFT_HINT_TEMPLATES[locale].format(open_text=open_text)


def evaluate_merchant_value(
    conn: sqlite3.Connection,
    item_text: str,
    *,
    locale: TradeLocale | str = "tr",
) -> dict[str, Any]:
    """Score whether an item has a Merchant-tab-worthy mod combination (offline)."""
    out_locale = normalize_explain_locale(locale)
    parsed = parse_item_text(item_text, locale="auto")
    doc = enrich_item(conn, parsed)

    base = doc.get("base")
    base_resolved = base is not None
    base_type = (base or {}).get("name") or doc.get("base_name")
    item_class = (
        doc.get("item_class")
        or (base or {}).get("item_class_name")
        or (base or {}).get("item_class")
    )
    item_level = doc.get("item_level")
    is_rare = str(doc.get("rarity") or parsed.rarity or "").strip().lower() == "rare"

    mod_quality = 0
    explicit_mods: list[dict[str, Any]] = []
    all_signals: list[str] = []
    for mod in doc.get("mods") or []:
        match = mod.get("match")
        if not match:
            continue
        signals = _mod_signals(mod)
        all_signals.extend(signals)
        if mod.get("category") == "implicit":
            continue
        if match.get("generation_type") not in ("prefix", "suffix"):
            continue
        tier = match.get("tier")
        tier_value = int(tier) if isinstance(tier, int) and not isinstance(tier, bool) else None
        explicit_mods.append(
            {
                "tier": tier_value,
                "signals": signals,
                "generation_type": match.get("generation_type"),
            }
        )
        if tier_value is not None:
            mod_quality += MOD_TIER_POINTS.get(tier_value, 0)

    t1_count = sum(1 for mod in explicit_mods if mod["tier"] == 1)
    t1_t2_count = sum(
        1 for mod in explicit_mods if mod["tier"] is not None and mod["tier"] <= 2
    )

    synergies, synergy_points = _merchant_synergies(
        item_class=item_class,
        explicit_mods=explicit_mods,
        all_signals=all_signals,
        locale=out_locale,
    )
    score = min(100, max(0, mod_quality + synergy_points))
    open_affixes = _open_affixes(is_rare=is_rare, mods=doc.get("mods") or [])
    open_total = (
        open_affixes["open_prefixes"] + open_affixes["open_suffixes"]
        if open_affixes is not None
        else 0
    )

    if score >= 75 and t1_t2_count >= 2:
        verdict = "high_value_item"
    elif score >= 50:
        verdict = "merchant_tab_list"
    elif score >= 30 and t1_count >= 1 and open_total > 0:
        verdict = "niche_craft_base"
    else:
        verdict = "vendor_or_salvage"

    craft_hint = _craft_hint(
        locale=out_locale,
        open_affixes=open_affixes,
        t1_count=t1_count,
    )
    summary_text = _compose_merchant_summary(
        locale=out_locale,
        base_type=base_type,
        item_class=item_class,
        item_level=item_level,
        score=score,
        mod_quality=mod_quality,
        synergy_points=synergy_points,
        verdict=verdict,
        synergies=synergies,
        open_affixes=open_affixes,
        craft_hint=craft_hint,
    )
    return {
        "locale": out_locale,
        "input_locale": parsed.locale,
        "base_type": base_type,
        "base_resolved": base_resolved,
        "item_class": item_class,
        "item_level": item_level,
        "rarity": doc.get("rarity") or parsed.rarity,
        "score": score,
        "verdict": verdict,
        "score_breakdown": {
            "mod_quality": mod_quality,
            "synergy": synergy_points,
            "total": score,
            "scored_explicit_mods": len(explicit_mods),
            "t1_mods": t1_count,
            "t1_t2_mods": t1_t2_count,
        },
        "matched_synergies": synergies,
        "open_affixes": open_affixes,
        "craft_hint": craft_hint,
        "summary_text": summary_text,
        "notes": list(MERCHANT_NOTES[out_locale]),
    }
