"""Evidence-first, deterministic item explanations (TR/EN).

``explain_item`` combines three local sources and never invents mechanics:

1. the parsed + enriched item (data kernel facts: base, mod matches, per-base
   tiers, roll ranges, confidence, explicit unmatched reasons);
2. curated bilingual concept cards and the EN<->TR glossary (MIT);
3. hybrid-retrieved PoE2 Wiki / glossary passages returned as *evidence* with
   citations and licenses (the caller's LLM can quote or summarise them).

The function is deterministic and works without any API key or network call.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from exile_mentor.config import Paths
from exile_mentor.knowledge.glossary import Concept, find_concepts, glossary_lookup
from exile_mentor.knowledge.retrieval import KnowledgeNotReadyError, connect_kb, hybrid_search
from exile_mentor.parser import parse_item_text
from exile_mentor.parser.enrich import enrich_item
from exile_mentor.profiles import get_profile

SUPPORTED_EXPLAIN_LOCALES = ("tr", "en")

CATEGORY_LABELS: dict[str, dict[str, str]] = {
    "tr": {
        "implicit": "Örtük (Implicit)",
        "explicit_prefix": "Ön Ek (Prefix)",
        "explicit_suffix": "Son Ek (Suffix)",
        "explicit": "Açık Değiştirici (Explicit)",
        "crafted_prefix": "İşlenmiş Ön Ek (Crafted Prefix)",
        "crafted_suffix": "İşlenmiş Son Ek (Crafted Suffix)",
        "crafted": "İşlenmiş (Crafted)",
        "fractured_prefix": "Kırılmış Ön Ek (Fractured Prefix)",
        "fractured_suffix": "Kırılmış Son Ek (Fractured Suffix)",
        "fractured": "Kırılmış (Fractured)",
        "desecrated_prefix": "Kirletilmiş Ön Ek (Desecrated Prefix)",
        "desecrated_suffix": "Kirletilmiş Son Ek (Desecrated Suffix)",
        "desecrated": "Kirletilmiş (Desecrated)",
        "rune": "Run",
        "enchant": "Büyüleme (Enchant)",
        "unique": "Eşsiz Değiştirici (Unique)",
        "enhancement": "Güçlendirme (Enhancement)",
    },
    "en": {
        "implicit": "Implicit",
        "explicit_prefix": "Prefix (explicit)",
        "explicit_suffix": "Suffix (explicit)",
        "explicit": "Explicit modifier",
        "crafted_prefix": "Crafted prefix",
        "crafted_suffix": "Crafted suffix",
        "crafted": "Crafted modifier",
        "fractured_prefix": "Fractured prefix",
        "fractured_suffix": "Fractured suffix",
        "fractured": "Fractured modifier",
        "desecrated_prefix": "Desecrated prefix",
        "desecrated_suffix": "Desecrated suffix",
        "desecrated": "Desecrated modifier",
        "rune": "Rune",
        "enchant": "Enchant",
        "unique": "Unique modifier",
        "enhancement": "Enhancement",
    },
}

CATEGORY_LABELS_FALLBACK = {
    "tr": "Değiştirici ({category})",
    "en": "Modifier ({category})",
}

PROPERTY_LABELS_TR: dict[str, str] = {
    "Quality": "Kalite",
    "Physical Damage": "Fiziksel Hasar",
    "Elemental Damage": "Elemental Hasar",
    "Fire Damage": "Ateş Hasarı",
    "Cold Damage": "Soğuk Hasarı",
    "Lightning Damage": "Yıldırım Hasarı",
    "Chaos Damage": "Kaos Hasarı",
    "Critical Hit Chance": "Kritik Vuruş Şansı",
    "Critical Damage Bonus": "Kritik Hasar Bonusu",
    "Attacks per Second": "Saniyedeki Saldırı Sayısı",
    "Reload Time": "Yeniden Doldurma Süresi",
    "Energy Shield": "Enerji Kalkanı",
    "Runic Ward": "Runik Koruma",
    "Armour": "Zırh",
    "Evasion Rating": "Kaçınma Değeri",
    "Spirit": "Ruh",
    "Level": "Seviye",
    "Attack Damage": "Saldırı Hasarı",
    "Reservation": "Rezervasyon",
    "Stack Size": "Yığın Boyutu",
    "Limited to": "Sınırlı",
    "Radius": "Yarıçap",
}

FLAG_LABELS = {
    "tr": {"corrupted": "Bozulmuş", "split": "Bölünmüş", "mirrored": "Yansıtılmış", "unidentified": "Tanımlanmamış"},
    "en": {"corrupted": "Corrupted", "split": "Split", "mirrored": "Mirrored", "unidentified": "Unidentified"},
}

REASON_SHORT = {
    "tr": {
        "no_template_match": "veri havuzunda eşleşen mod yok",
        "base_not_resolved": "base çözülemedi",
        "locale_mod_text_untranslated": "Türkçe mod metni henüz İngilizce şablonlarla eşlenmiyor",
        "rune": "run satırları RePoE mod kayıtlarına bağlı değil",
        "enchant": "büyüleme satırları kayıtlı değil",
        "unique": "eşsiz değiştiriciler eşya kaydına bağlı değil",
        "enhancement": "mücevher güçlendirmesi veri havuzunda yok",
        "unsupported_category": "kapsanmayan kategori",
    },
    "en": {
        "no_template_match": "no matching mod in the data pool",
        "base_not_resolved": "base not resolved",
        "locale_mod_text_untranslated": "Turkish mod text is not yet mapped to English templates",
        "rune": "rune lines are not linked to RePoE mod records",
        "enchant": "enchant lines are not linked",
        "unique": "unique modifiers are not linked to the item record",
        "enhancement": "jewel enhancement is not in the data pool",
        "unsupported_category": "unsupported category",
    },
}


def normalize_explain_locale(locale: str | None) -> str:
    value = (locale or "tr").strip().lower()
    if value.startswith("tr"):
        return "tr"
    if value.startswith("en"):
        return "en"
    raise ValueError(f"Unsupported explain locale {locale!r}. Expected 'tr' or 'en'.")


def category_label(category: str, generation_type: str | None, locale: str) -> str:
    labels = CATEGORY_LABELS[locale]
    key = category
    if category in ("explicit", "crafted", "fractured", "desecrated") and generation_type in ("prefix", "suffix"):
        key = f"{category}_{generation_type}"
    if key in labels:
        return labels[key]
    return CATEGORY_LABELS_FALLBACK[locale].format(category=category)


def _concept_public(concept: Concept, locale: str) -> dict[str, Any]:
    return {
        "id": concept.id,
        "en": concept.en,
        "tr": concept.tr,
        "summary": concept.summary_tr if locale == "tr" else concept.summary_en,
        "tags": list(concept.tags),
        "source": {
            "type": "glossary_concept",
            "ref": f"glossary:concept:{concept.id}",
            "license": "MIT",
        },
    }


def build_profile_context(
    conn: sqlite3.Connection, paths: Paths, profile_id: str | None
) -> tuple[dict[str, Any] | None, bool]:
    """Return (profile context, profile_missing)."""
    if not profile_id:
        return None, False
    profile = get_profile(paths, profile_id)
    if profile is None:
        return None, True
    priorities = {str(p) for p in profile.get("priorities") or []}
    tags = {str(t) for t in profile.get("tags") or []}
    skill_tags: list[str] = []
    main_skill = (profile.get("main_skill") or "").strip()
    if main_skill:
        from exile_mentor.knowledge.tr_names import lookup_tr_entity, slugify

        rows: list[Any] = []
        # Accept Turkish gem names too ("Zırh Patlaması" -> Armour Explosion).
        for tr_entry in lookup_tr_entity(main_skill):
            if tr_entry.kind != "gem":
                continue
            for gem_row in conn.execute("SELECT name, tags FROM gems ORDER BY id").fetchall():
                if slugify(gem_row["name"]) == tr_entry.slug:
                    rows.append(gem_row)
            if rows:
                break
        if not rows:
            rows = conn.execute(
                "SELECT name, tags FROM gems WHERE name = ? COLLATE NOCASE ORDER BY id LIMIT 1",
                (main_skill,),
            ).fetchall()
        if rows:
            try:
                skill_tags = [str(t) for t in json.loads(rows[0]["tags"] or "[]")]
            except json.JSONDecodeError:
                skill_tags = []
    effective_tags = sorted(tags | set(skill_tags))
    return (
        {
            "profile": profile,
            "priorities": priorities,
            "tags": set(effective_tags),
            "skill_tags": skill_tags,
        },
        False,
    )


def profile_fit_for_concepts(
    concepts: list[Concept], profile_ctx: dict[str, Any] | None
) -> dict[str, Any] | None:
    if profile_ctx is None:
        return None
    priority_hits = [
        {"id": concept.id, "en": concept.en, "tr": concept.tr}
        for concept in concepts
        if concept.id in profile_ctx["priorities"]
    ]
    tag_hits: list[str] = []
    for concept in concepts:
        for tag in concept.tags:
            if tag in profile_ctx["tags"] and tag not in tag_hits:
                tag_hits.append(tag)
    return {"priority_hits": priority_hits, "tag_hits": tag_hits}


def _tier_info(mod: dict[str, Any], locale: str) -> dict[str, Any] | None:
    annotated = mod.get("tier_annotated")
    match = mod.get("match") or {}
    computed = match.get("tier")
    family_size = match.get("family_size")
    if annotated is None and computed is None:
        return None
    agrees = (annotated == computed) if (annotated is not None and computed is not None) else None
    label = ""
    if computed is not None and family_size:
        if locale == "tr":
            suffix = " (bu base'deki en iyi tier)" if computed == 1 else ""
            label = f"T{computed}/{family_size}{suffix}"
            if annotated is not None and agrees is False:
                label += f" · item metninde T{annotated}"
            elif annotated is not None and agrees:
                label += " · item metniyle uyumlu"
        else:
            suffix = " (best tier on this base)" if computed == 1 else ""
            label = f"T{computed}/{family_size}{suffix}"
            if annotated is not None and agrees is False:
                label += f" · item text says T{annotated}"
            elif annotated is not None and agrees:
                label += " · agrees with item text"
    elif annotated is not None:
        label = f"T{annotated} (item text)" if locale == "en" else f"T{annotated} (item metni)"
    source = "annotated+data" if (annotated is not None and computed is not None) else ("annotated" if annotated is not None else "data")
    return {
        "annotated": annotated,
        "computed": computed,
        "family_size": family_size,
        "agrees": agrees,
        "label": label,
        "source": source,
    }


def _roll_info(mod: dict[str, Any], locale: str) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for roll in mod.get("rolls") or []:
        value, low, high = roll.get("value"), roll.get("min"), roll.get("max")
        position = None
        note = None
        if low is not None and high is not None and value is not None:
            if high == low:
                position = "fixed"
            elif value >= high:
                position = "max"
            elif value <= low:
                position = "min"
            else:
                position = "middle"
            note = {
                "tr": {
                    "max": "aralığın üst sınırında (max roll)",
                    "min": "aralığın alt sınırında (min roll)",
                    "middle": "aralığın ortasında",
                    "fixed": "sabit değer",
                },
                "en": {
                    "max": "at the top of its range (max roll)",
                    "min": "at the bottom of its range (min roll)",
                    "middle": "in the middle of its range",
                    "fixed": "fixed value",
                },
            }[locale][position]
        result.append(
            {
                "value": value,
                "min": low,
                "max": high,
                "range": f"{low}-{high}" if low is not None and high is not None else None,
                "position": position,
                "note": note,
            }
        )
    return result


def _compact_match(match: dict[str, Any] | None) -> dict[str, Any] | None:
    if not match:
        return None
    return {
        key: match.get(key)
        for key in ("mod_id", "name", "mod_group", "generation_type", "tier", "family_size", "required_level", "text", "stats", "line_index", "line_count", "full_text")
        if match.get(key) is not None
    }


def _explained_properties(doc: dict[str, Any], locale: str) -> list[dict[str, Any]]:
    explained: list[dict[str, Any]] = []
    for prop in doc.get("properties") or []:
        key = prop["key"]
        concepts = find_concepts(key)
        explained.append(
            {
                "key": key,
                "label": PROPERTY_LABELS_TR.get(key, key) if locale == "tr" else key,
                "value": prop["value"],
                "flags": prop.get("flags") or [],
                "numbers": prop.get("numbers") or [],
                "concepts": [_concept_public(c, locale) for c in concepts[:2]],
            }
        )
    return explained


def _compose_summary(
    locale: str,
    doc: dict[str, Any],
    lines: list[dict[str, Any]],
    profile_ctx: dict[str, Any] | None,
    evidence_ok: bool,
) -> str:
    base = doc.get("base")
    title_bits = [doc.get("name") or doc.get("base_name") or "?"]
    if doc.get("base_name") and doc.get("base_name") != doc.get("name"):
        title_bits.append(f"({doc['base_name']})")
    rarity = doc.get("rarity") or "?"
    cls = doc.get("item_class") or "?"
    out: list[str] = []
    if locale == "tr":
        out.append(f"**{' '.join(title_bits)}** — {rarity} {cls} · Eşya Seviyesi {doc.get('item_level')}")
        if base:
            out.append(
                f"Base: {base['name']} ({base.get('item_class_name') or base.get('item_class')}) · drop level {base.get('drop_level')}"
            )
        else:
            out.append("Base: yerel veride çözülemedi (mod eşleştirme base'e bağlı olduğu için sınırlı).")
        if doc.get("flags"):
            out.append("İşaretler: " + ", ".join(FLAG_LABELS["tr"].get(f, f) for f in doc["flags"]))
    else:
        out.append(f"**{' '.join(title_bits)}** — {rarity} {cls} · Item Level {doc.get('item_level')}")
        if base:
            out.append(
                f"Base: {base['name']} ({base.get('item_class_name') or base.get('item_class')}) · drop level {base.get('drop_level')}"
            )
        else:
            out.append("Base: not resolved in local data (mod matching is limited because it is pool-scoped).")
        if doc.get("flags"):
            out.append("Flags: " + ", ".join(FLAG_LABELS["en"].get(f, f) for f in doc["flags"]))

    for line in lines:
        parts = [f"- [{line['category_label']}] {line['text']}"]
        match = line.get("match")
        if match:
            name = f' "{match["name"]}"' if match.get("name") else ""
            parts.append(f"→ {match['mod_id']}{name}")
            tier = line.get("tier")
            if tier and tier.get("label"):
                parts.append(f"· {tier['label']}")
            elif match.get("required_level") is not None:
                parts.append(f"· req level {match['required_level']}")
        elif line.get("unmatched_reason"):
            reason = REASON_SHORT[locale].get(line["unmatched_reason"], line["unmatched_reason"])
            parts.append(f"→ ({reason})" if locale == "en" else f"→ (eşleşmedi: {reason})")
        out.append(" ".join(parts))
        if line.get("explanation"):
            out.append(f"    {line['explanation']}")
        fit = line.get("profile_fit")
        if fit and fit["priority_hits"]:
            names = ", ".join(h["tr"] if locale == "tr" else h["en"] for h in fit["priority_hits"])
            out.append(f"    Profil önceliği: {names}" if locale == "tr" else f"    Profile priority: {names}")
    enrichment = doc.get("enrichment") or {}
    total = enrichment.get("mods_total", len(lines))
    matched = enrichment.get("mods_matched", 0)
    if locale == "tr":
        out.append("")
        out.append(
            f"Eşleşen mod satırı: {matched}/{total}. "
            f"Annotasyonlu tier uyumu: {enrichment.get('annotated_tiers_agreeing', 0)}/{enrichment.get('annotated_tiers_checked', 0)}. "
            + ("Bilgi korpusu kanıtları eklendi." if evidence_ok else "Bilgi korpusu kanıtları yok (build-knowledge çalıştırılmadı).")
        )
    else:
        out.append("")
        out.append(
            f"Matched mod lines: {matched}/{total}. "
            f"Annotated tier agreement: {enrichment.get('annotated_tiers_agreeing', 0)}/{enrichment.get('annotated_tiers_checked', 0)}. "
            + ("Knowledge-corpus evidence attached." if evidence_ok else "No knowledge-corpus evidence (build-knowledge not built).")
        )
    return "\n".join(out)


def _knowledge_evidence(
    paths: Paths,
    doc: dict[str, Any],
    lines: list[dict[str, Any]],
    *,
    k: int,
) -> dict[str, Any]:
    """Retrieve focused evidence passages, one short query per primary concept.

    Keyword-salad queries over a whole item get dominated by long patch-note
    pages, so each primary concept (e.g. "Life", "Fire Resistance") is queried
    on its own and results are de-duplicated until ``k`` passages are collected.
    """
    concept_names: list[str] = []
    for line in lines:
        concepts = line.get("concepts") or []
        if not concepts:
            continue
        name = concepts[0].get("en")
        if name and name not in concept_names:
            concept_names.append(name)
    concept_names = concept_names[:4]
    base = doc.get("base") or {}
    fallback = base.get("name") or doc.get("base_name") or doc.get("item_class") or "item modifiers"
    queries = concept_names or [fallback]
    try:
        conn = connect_kb(paths)
    except KnowledgeNotReadyError as exc:
        return {"available": False, "query": " | ".join(queries), "queries": queries, "concepts": concept_names, "hint": str(exc), "results": []}
    collected: list[dict[str, Any]] = []
    seen: set[str] = set()
    modes: list[str] = []
    models: list[str | None] = []
    try:
        per_query = max(1, (k + len(queries) - 1) // len(queries))
        for query in queries:
            retrieved = hybrid_search(conn, paths, query, k=per_query)
            modes.append(retrieved["retrieval"]["mode"])
            models.append(retrieved["retrieval"]["embedding_model"])
            for result in retrieved["results"]:
                chunk_id = result["chunk_id"]
                if chunk_id in seen:
                    continue
                seen.add(chunk_id)
                collected.append(
                    {
                        "chunk_id": chunk_id,
                        "title": result["title"],
                        "section": result["section"],
                        "source": result["source"],
                        "url": result["url"],
                        "license": result["license"],
                        "attribution": result["attribution"],
                        "text": result["text"],
                        "rrf_score": result["rrf_score"],
                        "ranks": result["ranks"],
                        "for_concept": query,
                    }
                )
    except Exception as exc:  # noqa: BLE001 - evidence must never break explaining an item
        return {"available": False, "query": " | ".join(queries), "queries": queries, "concepts": concept_names, "hint": f"{type(exc).__name__}: {exc}", "results": []}
    finally:
        conn.close()
    collected.sort(key=lambda item: -item["rrf_score"])
    mode = "hybrid" if any(m == "hybrid" for m in modes) else "lexical_only"
    models = [m for m in models if m]
    return {
        "available": True,
        "query": " | ".join(queries),
        "queries": queries,
        "concepts": concept_names,
        "mode": mode,
        "embedding_model": models[0] if models else None,
        "results": collected[:k],
    }


def explain_item(
    conn: sqlite3.Connection,
    paths: Paths,
    item_text: str,
    *,
    locale: str = "tr",
    profile_id: str | None = None,
    include_evidence: bool = True,
    evidence_k: int = 4,
) -> dict[str, Any]:
    """Parse, enrich and explain a clipboard item with citations (TR or EN)."""
    if not (1 <= evidence_k <= 10):
        raise ValueError("evidence_k must be between 1 and 10.")
    out_locale = normalize_explain_locale(locale)
    parsed = parse_item_text(item_text, locale="auto")
    doc = enrich_item(conn, parsed)
    profile_ctx, profile_missing = build_profile_context(conn, paths, profile_id)

    lines: list[dict[str, Any]] = []
    for index, mod in enumerate(doc.get("mods") or []):
        concept_objs = find_concepts(mod.get("text") or "")
        concepts_public = [_concept_public(c, out_locale) for c in concept_objs]
        explanation = concepts_public[0]["summary"] if concepts_public else None
        evidence_refs: list[str] = []
        if mod.get("match"):
            evidence_refs.append(f"mods:{mod['match']['mod_id']}")
        evidence_refs.extend(c["source"]["ref"] for c in concepts_public)
        line = {
            "index": index,
            "text": mod.get("text"),
            "category": mod.get("category"),
            "generation_type": mod.get("generation_type"),
            "category_label": category_label(mod.get("category") or "explicit", mod.get("generation_type"), out_locale),
            "annotated": mod.get("annotated", False),
            "affix": mod.get("affix"),
            "tags": mod.get("tags") or [],
            "notes": mod.get("notes") or [],
            "tier": _tier_info(mod, out_locale),
            "rolls": _roll_info(mod, out_locale),
            "match": _compact_match(mod.get("match")),
            "match_details": mod.get("match_details"),
            "unmatched_reason": mod.get("unmatched_reason"),
            "unmatched_reason_detail": mod.get("unmatched_reason_detail"),
            "concepts": concepts_public,
            "explanation": explanation,
            "profile_fit": profile_fit_for_concepts(concept_objs, profile_ctx),
            "evidence_refs": evidence_refs,
        }
        lines.append(line)

    evidence = (
        _knowledge_evidence(paths, doc, lines, k=evidence_k)
        if include_evidence
        else {"available": False, "query": None, "hint": "evidence disabled by request", "results": []}
    )
    profile_summary = None
    if profile_ctx is not None:
        profile = profile_ctx["profile"]
        priority_hits = 0
        tag_hits = 0
        for line in lines:
            fit = line.get("profile_fit") or {}
            if fit.get("priority_hits"):
                priority_hits += 1
            if fit.get("tag_hits"):
                tag_hits += 1
        profile_summary = {
            "profile_id": profile.get("profile_id"),
            "class_name": profile.get("class_name"),
            "ascendancy": profile.get("ascendancy"),
            "main_skill": profile.get("main_skill"),
            "skill_tags": profile_ctx["skill_tags"],
            "priorities": sorted(profile_ctx["priorities"]),
            "lines_with_priority_hits": priority_hits,
            "lines_with_tag_hits": tag_hits,
            "note": "Profile notes are keyword/concept matches, not DPS or simulation results.",
        }

    summary_text = _compose_summary(out_locale, doc, lines, profile_ctx, bool(evidence.get("available")))
    base = doc.get("base")
    result: dict[str, Any] = {
        "locale": out_locale,
        "input_locale": parsed.locale,
        "item": {
            "item_class": doc.get("item_class"),
            "rarity": doc.get("rarity"),
            "name": doc.get("name"),
            "base_name": doc.get("base_name"),
            "content_kind": doc.get("content_kind"),
            "item_level": doc.get("item_level"),
            "sockets": doc.get("sockets"),
            "flags": doc.get("flags") or [],
            "note": doc.get("note"),
            "granted_skills": doc.get("granted_skills") or [],
            "requirements": doc.get("requirements") or [],
            "prose_sections": doc.get("prose_sections") or [],
        },
        "base": base,
        "properties": _explained_properties(doc, out_locale),
        "properties_misc": doc.get("properties_misc") or [],
        "lines": lines,
        "enrichment": doc.get("enrichment"),
        "profile": profile_summary,
        "profile_missing": profile_missing,
        "evidence": evidence,
        "summary_text": summary_text,
        "notes": [
            "Tiers are per base item: within a mod group, tier 1 is the highest required level spawnable on that base.",
            "Unmatched lines are flagged with a reason; nothing is guessed or back-filled.",
            "Evidence passages come from the local knowledge corpus; respect their licenses (poe2wiki CC BY-NC-SA 3.0, glossary MIT).",
            "No DPS, price or drop-rate numbers are produced by this tool.",
        ],
    }
    if out_locale == "tr":
        result["notes_tr"] = [
            "Tier'lar base eşyaya göre hesaplanır: bir mod grubunda T1, o base'e çıkabilen en yüksek seviyeli moddur.",
            "Eşleşmeyen satırlar nedeniyle birlikte işaretlenir; hiçbir değer tahminle doldurulmaz.",
            "Kanıt pasajları yerel bilgi korpusundan gelir (poe2wiki CC BY-NC-SA 3.0, sözlük MIT).",
            "Bu araç DPS, fiyat veya düşüş oranı üretmez.",
        ]
    return result


def glossary_for_term(term: str) -> list[dict[str, Any]]:
    """Small wrapper used by MCP resources/tests."""
    return glossary_lookup(term)
