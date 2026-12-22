"""Build the compact demo snapshot used by the GitHub Pages browser mini-engine.

Usage:
    python tools/build_demo_snapshot.py --data-dir <dir with exile_mentor.sqlite + knowledge.sqlite> \
        --out site/assets/demo-data.js

The snapshot is generated from the real bundled data so the browser demo stays in
sync with the tool outputs. Only four sample items and six boss records are stored.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from exile_mentor.config import Paths, resolve_paths
from exile_mentor.data.queries import connect
from exile_mentor.explain import explain_item
from exile_mentor.knowledge.bosses import boss_guide
from exile_mentor.knowledge.retrieval import connect_kb
from exile_mentor.parser.enrich import _pool_index
from exile_mentor.trade import (
    _is_attribute_signal,
    _is_crit_signal,
    _is_defence_signal,
    _is_energy_shield_signal,
    _is_life_signal,
    _is_local_damage_signal,
    _is_resistance_signal,
    _is_skill_level_signal,
    _is_speed_signal,
    _is_spirit_signal,
    _mod_signals,
    evaluate_merchant_value,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "items"

SAMPLES = [
    ("ring-en", "rare_ring_plain_en.txt", "en"),
    ("ring-tr", "rare_ring_plain_tr.txt", "tr"),
    ("bow-en", "rare_bow_plain_en.txt", "en"),
    ("belt-en", "rare_belt_annotated_en.txt", "en"),
]

BOSS_NAMES = [
    "Count Geonor",
    "Jamanra, the Abomination",
    "Doryani, Royal Thaumaturge",
    "Tavakai, the Chieftain",
    "The Arbiter of Ash",
    "Zarokh, the Temporal",
]

# Turkish summaries for the demo's shown abilities and cited passages. The wiki
# source is English; skill names stay as in the game record, descriptions and
# quoted passages are summarised in Turkish (the original quote is shown too).
TR_BOSS: dict[str, dict[str, Any]] = {
    "Count Geonor": {
        "abilities": {
            "Slash Combo": "Geonor ilerlerken art arda kesme ve saplama vuruşları yapar.",
            "Freezing Thrust": "Kılıcında kısa süre enerji toplar, ardından arenada düz bir çizgide mermi fırlatır. Soğuk hasar verir ve yüksek donma biriktirir.",
            "Impaling Charge": "Kılıcını gösterip ileri atılır. İsabet ederse karakteri sersemletir ve arenanın kenarına fırlatır; ıskalarsa ardından Frost Cleave yapar.",
            "Frost Cleave": "Kaçırılan Impaling Charge sonrası kullanılır: Geonor dönerek arkasındaki çok geniş yarım daireye savurur. Soğuk hasar verir.",
        },
        "evidence": [
            "Arenaya girince Crazed Guards saldırır. Onlar yenildikten sonra Oriana, Count Geonor'a karakteri öldürmesini emreder. Geonor arenanın ortasına atlayıp yere vurur ve dövüş başlar.",
            "Canı %75'e inince Geonor kılıcı Agnar'ı yere saplar ve kurt formuna geçer. Kurt formunda saldırır ve Court Werewolves çağırır; Agnar'ın çevresindeki buz runeleri, içine giren karakteri dondurur.",
        ],
    },
    "Jamanra, the Abomination": {
        "abilities": {
            "Sword Projectile": "Oyuncuya fırlatmak için bir kılıç çağırır.",
            "Arc": "Turuncu yıldırım huzmeleri fırlatır.",
            "Lightning Tendrils": "İleri doğru iki yıldırım huzmesi yollar, sonra geriye doğru süpürür.",
            "Lightning Pillar Explosion": "Yıldırımla patlayan iki sütun çağırır.",
        },
        "evidence": [
            "Canı %66'ya inince Dreadnought'u keser, oyuncuyu yeni bir arenaya ışınlar ve 2. faza geçer.",
            "Yetenekler: Sword Projectile (kılıç fırlatma), Arc (turuncu yıldırım huzmeleri), Lightning Tendrils (ileri iki huzme, geriye süpürme), Lightning Pillar Explosion (yıldırımla patlayan iki sütun).",
        ],
    },
    "Doryani, Royal Thaumaturge": {
        "abilities": {
            "Flamethrower": "Sağ eldiveninden önündeki alana alev püskürtür.",
            "Fireball": "Sağ eldiveninden, çarpınca birkaç havan topuna ayrılan bir ateş topu fırlatır.",
            "Flameblast": "Sağ eldiveninden enerji toplar; maksimum boyuta ulaşınca patlayan turuncu bir daire oluşturur.",
            "Arc": "Sol eldiveninden oyuncuya hızlı bir yıldırım huzmesi yollar.",
        },
        "evidence": [
            "Canı %50'ye inince 2. faza geçer, Doryani's Triumph adlı dev mekanik yengeci çağırır ve canını tamamen doldurur.",
            "Yetenekler: Flamethrower (alev püskürtme), Fireball (patlayınca havan toplarına ayrılan ateş topu), Flameblast (patlayan turuncu daire), Arc (hızlı yıldırım huzmesi).",
        ],
    },
    "Tavakai, the Chieftain": {
        "abilities": {
            "Hook Throw": "Kancasını ileri fırlatır; bir süre havada kaldıktan sonra geri çeker.",
            "Tukohama Slam": "Ataların ruhunu çağırıp geniş bir alana yere vurur.",
            "Rolling Slam": "Hareket ederken hızla art arda üç kez yere vurur.",
            "Melee Combo": "Precursor silahı ve baltasıyla ileri yürürken önündeki alana savurur.",
        },
        "evidence": [
            "1. faz: Hook Throw (kancayı fırlatıp geri çekme), Tukohama Slam (geniş alana yere vurma), Rolling Slam (hareket ederken üç hızlı yere vurma).",
            "Canı %50'ye inince Tavakai, the Fallen'a dönüşür, canını doldurur ve taştan ikincil dairesel arenaya kaçar. Melee Combo ve Corrupted Barrage (geniş kırmızı enerji yağmuru) kullanır.",
        ],
    },
    "The Arbiter of Ash": {
        "abilities": {
            "Beam": "Uzun bir ateş huzmesi kanalize eder.",
            "Flaming Gales": "Arenayı kırmızı sisle kaplar; ortada bir şerit bırakır. Silahıyla işaret ettiğinde kırmızı sisli alanlar alevli rüzgârlara dönüşür; farklı yönlerde birkaç kez tekrarlar.",
            "Falling Flame Seed": "Gökten sırayla ateş tohumları düşer ve bir halka oluşturur; kısa süre sonra halkanın dışındaki alan ateşle patlar.",
            "Falling Flame Seed Combo": "Hızla ışınlanır; gökten sırayla düşen birkaç ateş tohumu halkalar oluşturur, halkaların dışı ateşle patlar.",
        },
        "evidence": [
            "1. faz: Beam (uzun ateş huzmesi), Flaming Gales (kırmızı sisle kaplanan alanlarda alevli rüzgâr), Falling Flame Seed (gökten düşen, halka oluşturan ve dışını ateşle patlatan tohumlar).",
            "1. faz: Sword Combo (hareket ederken 2-3 kılıç savurması), Sword Slash (havaya uçup ileri şok dalgası oluşturan iniş), Flying Slam (geniş alana yere çakılma), Bullet Hell (yavaş hareket eden ve düzenli olarak küçük mermiler saçan ateş küreleri).",
        ],
    },
    "Zarokh, the Temporal": {
        "abilities": {
            "Temporal Trap": "Yere birkaç tuzak kurar; basan karakter 2 saniye boyunca Frozen debuff'ının farklı bir sürümüne maruz kalır.",
            "Explosive Rods": "Arenada yay şeklinde hareket eden birkaç çubuk çarpışınca patlar; dodge roll ile patlatılırsa Honour hasarı vermez.",
            "Orb Projectile": "İleri doğru yavaş hareket eden küre mermileri saçar; arenadaki sekiz ayna da dönem dönem bunları fırlatabilir.",
            "Slowing Orb": "Çevresinde geniş bir baloncuk taşıyan yavaş bir küre fırlatır; baloncuğun içinde hareket hızını yavaşlatır.",
        },
        "evidence": [
            "Yetenekler: Temporal Trap (yere tuzaklar; basan 2 sn boyunca farklı bir Frozen etkisi alır), Explosive Rods (yay çizerek uçan ve çarpışınca patlayan çubuklar), Orb Projectile (yavaş küre mermileri; aynalar da fırlatabilir).",
            "Yetenekler: Lightning Tendrils (arenanın ortasından dönerek yıldırım konisi), Clock Phase (Zarokh kaybolur, ortada bir saat oluşur; dokununca 6 kum saati çıkar ve bir tur dolmadan toplanmalıdır).",
        ],
    },
}

RANGE_JS = re.compile(r"\(\s*-?\d+(?:\.\d+)?\s*-\s*-?\d+(?:\.\d+)?\s*\)")
NUMBER_JS = re.compile(r"[+-]?\d+(?:\.\d+)?")
RUNE_RE = re.compile(r"\(rune\)\s*$")


def js_template(text: str, locale: str) -> str:
    value = RANGE_JS.sub("", text or "")
    value = NUMBER_JS.sub("#", value)
    value = re.sub(r"\s+", " ", value).strip().lower()
    if locale == "tr":
        # Python's lower() already matches JS toLocaleLowerCase('tr') for these lines;
        # dotless/dotted i handling is kept explicit for safety.
        value = value.replace("İ", "i").replace("I", "ı")
    return value


def _float_or_int(value: Any) -> Any:
    if value is None:
        return None
    value = float(value)
    return int(value) if value.is_integer() else round(value, 4)


def _family_flags(match: dict[str, Any]) -> list[str]:
    signals = _mod_signals({"match": match})
    flags: list[str] = []
    if _is_life_signal(signals):
        flags.append("life")
    if _is_energy_shield_signal(signals):
        flags.append("es")
    if _is_spirit_signal(signals):
        flags.append("spirit")
    if _is_resistance_signal(signals):
        flags.append("res")
    if _is_attribute_signal(signals):
        flags.append("attr")
    if _is_speed_signal(signals):
        flags.append("speed")
    if _is_skill_level_signal(signals):
        flags.append("skill")
    if _is_defence_signal(signals):
        flags.append("defence")
    if _is_local_damage_signal(signals):
        flags.append("local_dmg")
    if _is_crit_signal(signals):
        flags.append("crit")
    return flags


def _tier_rows(
    index: dict[str, list[Any]], mod_group: str
) -> list[dict[str, Any]]:
    by_mod: dict[str, list[Any]] = {}
    for cands in index.values():
        for cand in cands:
            if cand.mod_group != mod_group:
                continue
            by_mod.setdefault(cand.mod_id, []).append(cand)
    rows: list[dict[str, Any]] = []
    for mod_id, cands in by_mod.items():
        cands.sort(key=lambda c: (c.line_index or 0, c.mod_id))
        tier = cands[0].tier
        family_size = cands[0].family_size
        stats = []
        for c in cands:
            if not c.stats:
                continue
            stats.append(
                [_float_or_int(c.stats[0].get("min")), _float_or_int(c.stats[0].get("max"))]
            )
        rows.append(
            {
                "t": tier,
                "fs": family_size,
                "req": cands[0].required_level,
                "id": mod_id,
                "name": cands[0].name,
                "gen": cands[0].generation_type,
                "stats": stats,
            }
        )
    rows.sort(key=lambda r: (r["t"] is None, r["t"] if r["t"] is not None else 99, r["req"]))
    return rows


def _replace_numbers(line: str, values: list[Any]) -> str:
    matches = list(NUMBER_JS.finditer(line))
    if len(matches) != len(values):
        return line
    out: list[str] = []
    pos = 0
    for m, value in zip(matches, values, strict=True):
        out.append(line[pos : m.start()])
        token = m.group(0)
        text = str(value)
        if token.startswith("+") and value >= 0:
            text = "+" + text
        out.append(text)
        pos = m.end()
    out.append(line[pos:])
    return "".join(out)


def _build_samples(conn: sqlite3.Connection, paths: Paths) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    families: dict[str, Any] = {}
    samples: list[dict[str, Any]] = []
    pool_cache: dict[str, dict[str, list[Any]]] = {}

    for sample_id, fixture, input_locale in SAMPLES:
        text = (FIXTURES / fixture).read_text(encoding="utf-8")
        exp_en = explain_item(conn, paths, text, locale="en", include_evidence=False)
        exp_tr = explain_item(conn, paths, text, locale="tr", include_evidence=False)
        base = exp_en.get("base") or {}
        base_id = base.get("id")
        item_class = base.get("item_class") or ""
        if "Ring" in item_class:
            kind = "jewellery"
        elif "Bow" in item_class or "Weapon" in base.get("item_class_name", ""):
            kind = "weapon"
        else:
            kind = "other"
        if base_id not in pool_cache:
            pool_cache[base_id] = _pool_index(conn, base_id, ("prefix", "suffix"))
        pool_index = pool_cache[base_id]

        lookup: dict[str, str] = {}
        unmatched: dict[str, str] = {}
        matched_count = 0
        total = 0
        for en_line, tr_line in zip(exp_en.get("lines", []), exp_tr.get("lines", []), strict=True):
            raw_text = en_line.get("text") or ""
            if not raw_text:
                continue
            total += 1
            tpl = js_template(raw_text, input_locale)
            match = en_line.get("match")
            reason = en_line.get("unmatched_reason")
            if en_line.get("category") == "rune" or reason == "rune":
                unmatched[tpl] = "rune"
                continue
            if not match:
                if reason:
                    unmatched[tpl] = "no_match"
                else:
                    unmatched[tpl] = "no_match"
                continue
            matched_count += 1
            mod_group = match.get("mod_group") or match.get("mod_id")
            lookup[tpl] = mod_group
            if mod_group in families:
                continue
            cat_en = en_line.get("category_label") or ""
            cat_tr = tr_line.get("category_label") or cat_en
            concepts = en_line.get("concepts") or []
            ref = ""
            if concepts and isinstance(concepts[0], dict):
                ref = ((concepts[0].get("source") or {}).get("ref")) or ""
            explanation_en = en_line.get("explanation") or ""
            explanation_tr = tr_line.get("explanation") or explanation_en
            tier_info = en_line.get("tier") or {}
            computed_tier = tier_info.get("computed")
            gen = match.get("generation_type")
            is_implicit = en_line.get("category") == "implicit"
            tiers: dict[str, list[dict[str, Any]]] = {}
            rows = [] if is_implicit else _tier_rows(pool_index, mod_group)
            if rows:
                tiers[base_id] = rows
            else:
                stats = []
                for st in match.get("stats") or []:
                    stats.append([_float_or_int(st.get("min")), _float_or_int(st.get("max"))])
                tiers[base_id] = [
                    {
                        "t": computed_tier,
                        "fs": tier_info.get("family_size"),
                        "req": match.get("required_level"),
                        "id": match.get("mod_id"),
                        "name": match.get("name") or "",
                        "gen": gen,
                        "stats": stats,
                    }
                ]
            families[mod_group] = {
                "cat": {"en": cat_en, "tr": cat_tr},
                "affix": gen if gen in ("prefix", "suffix") else None,
                "points": (not is_implicit) and gen in ("prefix", "suffix"),
                "fixed": bool(is_implicit) or computed_tier is None and not rows,
                "flags": _family_flags(match),
                "explain": {"en": explanation_en, "tr": explanation_tr},
                "ref": ref,
                "tiers": tiers,
            }

        # presets for the plain ring samples
        presets: dict[str, str] | None = None
        if sample_id in ("ring-en", "ring-tr"):
            presets = {}
            for preset in ("low", "high"):
                out_lines: list[str] = []
                for raw in text.splitlines():
                    line_tpl = js_template(raw, input_locale)
                    fam_id = lookup.get(line_tpl)
                    fam = families.get(fam_id) if fam_id else None
                    if fam and fam.get("points") and not fam.get("fixed"):
                        candidates = fam["tiers"][base_id]
                        # points only appear when computed tier exists
                        target = candidates[-1] if preset == "low" else candidates[0]
                        values = []
                        for stat in target["stats"]:
                            values.append(stat[0] if preset == "low" else stat[1])
                        out_lines.append(_replace_numbers(raw, values))
                    else:
                        out_lines.append(raw)
                presets[preset] = "\n".join(out_lines) + ("\n" if text.endswith("\n") else "")

        expected_low = evaluate_merchant_value(conn, presets["low"], locale="en") if presets else None
        expected_high = evaluate_merchant_value(conn, presets["high"], locale="en") if presets else None

        samples.append(
            {
                "id": sample_id,
                "inputLocale": input_locale,
                "baseId": base_id,
                "familyKind": kind,
                "base": {
                    "en": base.get("name") or "",
                    "tr": (exp_tr.get("base") or {}).get("name") or base.get("name") or "",
                },
                "class": {
                    "en": base.get("item_class_name") or base.get("item_class") or "",
                    "tr": (exp_tr.get("base") or {}).get("item_class_name") or base.get("item_class_name") or "",
                },
                "text": text,
                "presets": presets,
                "expected": {
                    "score": int(evaluate_merchant_value(conn, text, locale="en")["score"]),
                    "verdict": evaluate_merchant_value(conn, text, locale="en")["verdict"],
                    "matched": matched_count,
                    "total": total,
                },
                "presetExpected": (
                    {
                        "low": {
                            "score": int(expected_low["score"]),
                            "verdict": expected_low["verdict"],
                        },
                        "high": {
                            "score": int(expected_high["score"]),
                            "verdict": expected_high["verdict"],
                        },
                    }
                    if expected_low and expected_high
                    else None
                ),
                "lookup": lookup,
                "unmatched": unmatched,
            }
        )
    return samples, families


def _build_bosses(kb_conn: sqlite3.Connection, paths: Paths) -> list[dict[str, Any]]:
    bosses: list[dict[str, Any]] = []
    for name in BOSS_NAMES:
        result = boss_guide(kb_conn, paths, name, locale="en", evidence_k=2)
        if not result.get("found"):
            raise RuntimeError(f"Boss not found in bundled data: {name}")
        boss = result["boss"] or {}
        source = boss.get("source") or {}
        abilities = boss.get("abilities") or []
        shown_abilities = []
        for ability in abilities[:4]:
            if isinstance(ability, dict):
                shown_abilities.append(
                    {
                        "name": ability.get("name") or "",
                        "desc": (ability.get("description") or "")[:220],
                    }
                )
        resistances = []
        for res in boss.get("resistances") or []:
            resistances.append(
                {
                    "dmg": res.get("damage_type") or "",
                    "value": res.get("value"),
                    "strength": res.get("strength") or "normal",
                    "context": res.get("context") or "",
                }
            )
        evidence = []
        for ev in ((result.get("evidence") or {}).get("results") or [])[:2]:
            text = (ev.get("text") or "").strip()
            if len(text) > 480:
                cut = text[:480]
                dot = cut.rfind(". ")
                text = (cut[: dot + 1] if dot > 280 else cut.rstrip() + "…")
            evidence.append(
                {
                    "title": ev.get("title") or boss.get("page_title") or name,
                    "section": ev.get("section") or "",
                    "text": text,
                    "url": ev.get("url") or source.get("url") or "",
                }
            )
        bosses.append(
            {
                "id": boss.get("id") or name,
                "name": boss.get("name") or name,
                "type": boss.get("entity_type") or "",
                "act": boss.get("act") or "",
                "region": boss.get("region") or "",
                "encounter": boss.get("encounter") or "",
                "locations": [str(x) for x in (boss.get("locations") or [])][:4],
                "damageTypes": [str(x) for x in (boss.get("damage_types") or [])],
                "resistances": resistances,
                "phases": [str(x) for x in (boss.get("phases") or [])],
                "abilities": {"total": len(abilities), "shown": shown_abilities},
                "missing": list(result.get("missing_structured_fields") or []),
                "evidence": evidence,
                "trAbilities": (TR_BOSS.get(name) or {}).get("abilities", {}),
                "trEvidence": [
                    summary
                    for summary in ((TR_BOSS.get(name) or {}).get("evidence") or [])[: len(evidence)]
                ],
                "source": {
                    "url": source.get("url") or "",
                    "revisionId": str(source.get("revision_id") or ""),
                    "revisionTimestamp": source.get("revision_timestamp") or "",
                    "license": source.get("license") or "CC BY-NC-SA 3.0",
                    "attribution": source.get("attribution") or "",
                },
            }
        )
    return bosses


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--out", default=str(REPO_ROOT / "site" / "assets" / "demo-data.js"))
    args = parser.parse_args()

    paths = resolve_paths(args.data_dir)
    conn = connect(paths)
    try:
        samples, families = _build_samples(conn, paths)
    finally:
        conn.close()
    kb_conn = connect_kb(paths)
    try:
        bosses = _build_bosses(kb_conn, paths)
    finally:
        kb_conn.close()

    meta = {
        "dataVersion": "0.6.0",
        "generatedFrom": "bundled 2026-12-22 snapshot (RePoE 1.0.0.5.3 / knowledge 274 docs, 2,082 passages, 141 bosses)",
        "counts": {"samples": len(samples), "families": len(families), "bosses": len(bosses)},
    }
    payload = {"meta": meta, "samples": samples, "families": families, "bosses": bosses}
    js = "window.EXILE_DEMO_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(js, encoding="utf-8")
    print(f"wrote {out} ({len(js.encode('utf-8'))} bytes)")
    print("samples:", [(s["id"], s["expected"], s["presetExpected"]) for s in samples])
    print("bosses:", [(b["name"], len(b["evidence"]), b["missing"]) for b in bosses])


if __name__ == "__main__":
    main()
