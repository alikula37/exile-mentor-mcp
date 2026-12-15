"""Bilingual (EN<->TR) terminology: glossary terms and curated concept cards.

Two bundled data files back this module:

* ``data/tr_en_glossary.tsv`` — term pairs. Base terms derive from the
  MIT-licensed community translation glossary ``poe2-turkce-yama``; terms after
  the "exile-mentor additions" marker and all TR item-class labels are original.
* ``data/concepts.yaml`` — curated concept cards with short plain-language
  explanations in English and Turkish, aliases and RePoE keyword ids.

Matching is Turkish-aware and deliberately forgiving: text is folded (Turkish
characters mapped to ASCII, case removed) and common suffixes are tolerated
with prefix rules (``yüzükte``, ``yüzüğü``, ``yüzükler`` all match ``yüzük``).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

DATA_DIR = Path(__file__).parent / "data"
TERMS_PATH = DATA_DIR / "tr_en_glossary.tsv"
CONCEPTS_PATH = DATA_DIR / "concepts.yaml"

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_SOFTENING = {"k": "g", "p": "b", "t": "d", "c": "c"}


def fold(text: str) -> str:
    """Fold text for Turkish-aware matching (case + diacritics + dotless i)."""
    if not text:
        return ""
    lowered = text.replace("İ", "i").replace("I", "i").lower().replace("ı", "i")
    decomposed = unicodedata.normalize("NFKD", lowered)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.replace("’", "'").replace("‘", "'")


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(fold(text))


@dataclass(frozen=True)
class Term:
    en: str
    tr: str
    category: str = ""
    note: str = ""


@dataclass(frozen=True)
class Concept:
    id: str
    en: str
    tr: str
    aliases: tuple[str, ...]
    keyword_ids: tuple[str, ...]
    tags: tuple[str, ...]
    summary_en: str
    summary_tr: str


@dataclass(frozen=True)
class Glossary:
    terms: tuple[Term, ...]
    concepts: tuple[Concept, ...]
    tr_item_classes: dict[str, str]  # folded Turkish class label -> English item class name

    def concept(self, concept_id: str) -> Concept | None:
        for concept in self.concepts:
            if concept.id == concept_id:
                return concept
        return None


def _load_terms(path: Path) -> tuple[Term, ...]:
    terms: list[Term] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 2 or not parts[0].strip() or not parts[1].strip():
            continue
        en = parts[0].strip()
        tr = parts[1].strip()
        category = parts[2].strip() if len(parts) > 2 else ""
        note = parts[3].strip() if len(parts) > 3 else ""
        terms.append(Term(en=en, tr=tr, category=category, note=note))
    return tuple(terms)


def _load_concepts(path: Path) -> tuple[tuple[Concept, ...], dict[str, str]]:
    payload: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    concepts: list[Concept] = []
    for item in payload.get("concepts") or []:
        concepts.append(
            Concept(
                id=item["id"],
                en=item["en"],
                tr=item["tr"],
                aliases=tuple(item.get("aliases") or ()),
                keyword_ids=tuple(str(k) for k in (item.get("keyword_ids") or ())),
                tags=tuple(item.get("tags") or ()),
                summary_en=" ".join(str(item.get("summary_en") or "").split()),
                summary_tr=" ".join(str(item.get("summary_tr") or "").split()),
            )
        )
    class_map: dict[str, str] = {}
    for entry in payload.get("tr_item_classes") or []:
        en = entry["en"]
        for alias in [en, *(entry.get("tr") or [])]:
            key = fold(alias).strip()
            if key:
                class_map.setdefault(key, en)
    return tuple(concepts), class_map


@lru_cache(maxsize=1)
def get_glossary() -> Glossary:
    terms = _load_terms(TERMS_PATH)
    concepts, class_map = _load_concepts(CONCEPTS_PATH)
    # Index glossary terms into the class map for classes without a concept-card entry.
    for term in terms:
        key = fold(term.tr).strip()
        if term.category == "esya-sinifi" and term.en and key:
            class_map.setdefault(key, term.en)
    return Glossary(terms=terms, concepts=concepts, tr_item_classes=class_map)


def map_tr_item_class(label: str) -> str | None:
    """Map a (Turkish) item-class label to the canonical English class name."""
    glossary = get_glossary()
    key = fold(label).strip(" .:")
    if not key:
        return None
    if key in glossary.tr_item_classes:
        return glossary.tr_item_classes[key]
    # tolerate plural/suffix differences such as "yüzükler" vs "yüzük"
    for alias, en in sorted(glossary.tr_item_classes.items(), key=lambda kv: -len(kv[0])):
        if len(alias) >= 4 and key.startswith(alias):
            return en
    return None


#: Folded Turkish suffixes allowed after short (3-letter) nouns such as "rün" -> "rünler".
_SHORT_NOUN_SUFFIXES = frozenset(
    {
        "",
        "a",
        "e",
        "i",
        "u",
        "in",
        "un",
        "nin",
        "nun",
        "da",
        "de",
        "ta",
        "te",
        "dan",
        "den",
        "tan",
        "ten",
        "ca",
        "ce",
        "la",
        "le",
        "ya",
        "ye",
        "yi",
        "yu",
        "lar",
        "ler",
    }
)


def _alias_token_matches(token: str, alias_token: str, *, last: bool, min_prefix: int) -> bool:
    if token == alias_token:
        return True
    if not last:
        return False
    if len(alias_token) < min_prefix:
        if len(alias_token) == 3 and token.startswith(alias_token):
            return token[len(alias_token) :] in _SHORT_NOUN_SUFFIXES
        return False
    if token.startswith(alias_token):
        return True
    tail = alias_token[-1]
    if tail in _SOFTENING and token.startswith(alias_token[:-1] + _SOFTENING[tail]):
        return True
    return False


def _alias_matches(tokens: list[str], alias_tokens: list[str]) -> list[int]:
    """Return start indices where ``alias_tokens`` matches ``tokens`` (suffix tolerant)."""
    if not alias_tokens or len(alias_tokens) > len(tokens):
        return []
    hits: list[int] = []
    span = len(alias_tokens)
    # Multi-word aliases may tolerate suffixes on shorter last words ("maksimum can" -> "maksimum cana").
    min_prefix = 3 if span > 1 else 4
    for start in range(len(tokens) - span + 1):
        window = tokens[start : start + span]
        ok = True
        for idx, (token, alias_token) in enumerate(zip(window, alias_tokens, strict=True)):
            if not _alias_token_matches(
                token, alias_token, last=idx == span - 1, min_prefix=min_prefix
            ):
                ok = False
                break
        if ok:
            hits.append(start)
    return hits


def find_concepts(text: str) -> list[Concept]:
    """Return concept cards whose aliases appear in ``text``, most specific first.

    Ranking prefers alias matches over single-word matches, longer (more tokens,
    more characters) aliases, then earlier position. So "+34% to Fire Resistance"
    yields ``fire_resistance`` first, ahead of the broader ``resistance`` card.
    """
    glossary = get_glossary()
    tokens = _tokens(text or "")
    if not tokens:
        return []
    found: list[tuple[tuple[int, int, int], Concept]] = []
    for concept in glossary.concepts:
        best: tuple[int, int, int] | None = None
        for alias in (concept.id, concept.tr, concept.en, *concept.aliases):
            alias_tokens = _tokens(alias)
            hits = _alias_matches(tokens, alias_tokens)
            if not hits:
                continue
            rank = (-len(alias_tokens), -len(" ".join(alias_tokens)), hits[0])
            if best is None or rank < best:
                best = rank
        if best is not None:
            found.append((best, concept))
    found.sort(key=lambda pair: (pair[0], -len(pair[1].en)))
    return [concept for _, concept in found]


def _glossary_hits(query: str) -> list[Term]:
    glossary = get_glossary()
    tokens = _tokens(query or "")
    if not tokens:
        return []
    scored: list[tuple[int, int, Term]] = []
    for term in glossary.terms:
        tr_tokens = _tokens(term.tr)
        if not tr_tokens or tr_tokens == _tokens(term.en):
            continue  # untranslated terms add nothing to expansion
        hits = _alias_matches(tokens, tr_tokens)
        if hits:
            scored.append((len(tr_tokens), len(term.tr), term))
        # Also match aliases by concept-like Turkish tokens from the EN side if the user typed English.
        en_tokens = _tokens(term.en)
        if en_tokens and en_tokens != tr_tokens:
            en_hits = _alias_matches(tokens, en_tokens)
            if en_hits:
                scored.append((-1, len(term.en), Term(en=term.tr, tr=term.en, category=term.category, note=term.note)))
    scored.sort(key=lambda item: (-item[0], -item[1]))
    return [term for _, _, term in scored]


def expand_query(query: str) -> dict[str, Any]:
    """Translate/expand a (possibly Turkish) query into English search terms.

    Returns ``original``, ``english_terms`` (deduped, ordered) and ``matches``
    describing where each term came from. Best-effort: unmatched words stay in
    the original query and the multilingual embedding leg of retrieval still
    sees the untouched query.
    """
    english: list[str] = []
    matches: list[dict[str, str]] = []
    seen_en: set[str] = set()

    def add(en: str, source: str, tr: str) -> None:
        key = fold(en).strip()
        if not key or key in seen_en:
            return
        seen_en.add(key)
        english.append(en)
        matches.append({"en": en, "source": source, "tr": tr})

    # Longer Turkish glossary terms first so "ateş direnci" wins over "ateş".
    for term in _glossary_hits(query):
        add(term.en, "glossary", term.tr)
    for concept in find_concepts(query):
        add(concept.en, "concept", concept.tr)
    # Turkish entity names (base items, uniques, gems) matched against poe2db names.
    from exile_mentor.knowledge.tr_names import match_tr_names_in_query

    for entry, english_name in match_tr_names_in_query(query):
        add(english_name, "tr_name", entry.tr_name)
    return {"original": query, "english_terms": english, "matches": matches}


def glossary_lookup(term: str) -> list[dict[str, str]]:
    """Look up glossary and concept entries for a term in either language."""
    folded = fold(term).strip()
    if not folded:
        return []
    glossary = get_glossary()
    results: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in glossary.terms:
        en_f, tr_f = fold(item.en).strip(), fold(item.tr).strip()
        if folded in (en_f, tr_f) or (len(folded) >= 3 and (en_f.startswith(folded) or tr_f.startswith(folded))):
            key = (item.en, item.tr)
            if key not in seen:
                seen.add(key)
                results.append(
                    {"en": item.en, "tr": item.tr, "category": item.category, "note": item.note, "kind": "term"}
                )
    for concept in find_concepts(term):
        results.append(
            {
                "en": concept.en,
                "tr": concept.tr,
                "kind": "concept",
                "concept_id": concept.id,
                "summary_en": concept.summary_en,
                "summary_tr": concept.summary_tr,
            }
        )
    return results
