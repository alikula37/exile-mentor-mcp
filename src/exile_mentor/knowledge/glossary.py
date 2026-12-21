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


@dataclass(frozen=True)
class ConceptMatch:
    """A concept-card match produced by :func:`match_concept_cards`."""

    concept: Concept
    field: str
    matched_text: str
    matched_query: str
    score: float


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


# --------------------------------------------------------------------------- canonical query bridge

#: Canonical English terms that are too broad to spend one of the limited bridge
#: slots on. They are only used as a fallback when nothing more specific matched.
GENERIC_BRIDGE_TERMS = frozenset(
    fold(term).strip()
    for term in (
        "damage",
        "skill",
        "skills",
        "item",
        "items",
        "mechanic",
        "mechanics",
        "boss",
        "bosses",
        "guide",
        "strategy",
        "phase",
        "phases",
        "preparation",
        "weakness",
        "weaknesses",
        "encounter",
        "encounters",
        "objective",
        "enemy",
        "enemies",
        "monster",
        "monsters",
        "character",
        "class",
        "level",
        "experience",
        "quest",
        "reward",
        "rewards",
        "drop",
        "drops",
        "hit",
        "hits",
        "attack",
        "attacks",
        "spell",
        "spells",
        "ailment",
        "ailments",
        "resistance",
        "resistances",
        "defence",
        "defense",
        "offence",
        "offense",
        "effect",
        "effects",
        "buff",
        "buffs",
        "debuff",
        "debuffs",
        "resource",
        "resources",
        "support",
        "meta",
        "combo",
        "cooldown",
        "duration",
        "area of effect",
        "shield",
        "increased",
        "reduced",
        "more",
        "less",
        "added",
        "additional",
        "gain",
        "grants",
        "maximum",
        "minimum",
        "chance",
        "per",
        "while",
    )
)

#: Damage-type tags used to pull in sibling mechanics (e.g. Freeze -> Cold Damage,
#: Cold Resistance). Broad tags such as "defence" or "ailment" are not expanded.
_RELATED_DAMAGE_TAGS = frozenset({"physical", "fire", "cold", "lightning", "chaos"})

#: Broad concept tags that should not act as standalone matching signals.
_GENERIC_CONCEPT_TAGS = frozenset(
    {
        "defence",
        "defense",
        "item",
        "damage",
        "ailment",
        "resistance",
        "endgame",
        "elemental",
        "recovery",
        "encounter",
        "attack",
        "speed",
        "socket",
        "resource",
        "crafting",
        "augment",
        "loot",
        "attribute",
        "mechanic",
        "trial",
        "map",
        "passive",
    }
)

#: Tokens that are too generic to trigger a concept via its description text.
_SUMMARY_IGNORED_TOKENS = frozenset(
    {
        "about", "after", "against", "allow", "allows", "also", "amount", "another", "attack",
        "attacks", "based", "base", "because", "before", "being", "blow", "bonus", "bonuses",
        "boss", "bosses", "but", "can", "chance", "chances", "character", "characters", "damage",
        "damages", "deal", "deals", "dealt", "debuff", "debuffs", "defence", "defense", "does",
        "during", "each", "effect", "effects", "enemies", "enemy", "every", "first", "from",
        "gain", "gains", "give", "gives", "given", "grant", "grants", "have", "having", "heavy",
        "hit", "hits", "increased", "item", "items", "less", "make", "makes", "maximum", "mechanic",
        "mechanics", "minimum", "modifier", "modifiers", "monster", "monsters", "more", "next",
        "only", "other", "over", "per", "player", "players", "point", "points", "reduced",
        "resistance", "resistances", "second", "seconds", "skill", "skills", "spell", "spells",
        "such", "take", "taken", "takes", "target", "targets", "term", "terms", "text", "than",
        "that", "their", "them", "then", "there", "these", "they", "this", "time", "times", "use",
        "used", "uses", "value", "values", "what", "when", "where", "which", "while", "who", "why",
        "with", "word", "words", "your",
        # Turkish function words, question words and generic gameplay verbs/nouns
        "alinan", "alir", "artir", "artirmak", "asgari", "azalt", "azaltilmis", "azami", "beceri",
        "beceriler", "bir", "bu", "calis", "calisir", "canavar", "canavarlar", "cok", "daha",
        "aciklama", "aciklamasi", "deger", "diger", "dolayi", "dusman", "dusmanlar", "ek",
        "eklenmis", "esya", "esyalar",
        "etki", "etkiler", "fazla", "gecer", "gecmek", "gelen", "gerek", "gibi", "gore", "hangi",
        "harita", "haritada", "hasar", "hasari", "hasarina", "hasarlar", "hedef", "hedefler", "her",
        "icin", "iken", "ile", "ilk", "ise", "istiyor", "istiyorum", "kac", "kadar", "karakter",
        "karsi", "karsilik", "kelime", "kelimeler", "kendi", "kim", "korun", "korunurum", "kullan",
        "kullanilir", "kurtul",
        "kurtulurum", "lazim", "mekanik", "mekanikler", "mi", "midir", "miktar", "mu", "musun",
        "muyum", "nasil", "ne", "neden", "nedir", "nelerdir", "nerede", "nicin", "olan", "olarak",
        "olur", "once", "oyuncu", "patron", "puan", "saglar", "saldiri", "saldirilar", "saniye",
        "sans", "sebep", "sonra", "sure", "tum", "uzer", "uzerine", "verir", "verilen", "vurus",
        "vuruslar", "vuruslarim", "yapar", "yapilir", "yapmak", "yarar", "yenil", "yenilir",
        "yetenek", "yetenekler", "yetkinlik", "yuzden",
    }
)
_SUMMARY_IGNORED_PREFIXES = tuple(
    root
    for root in (
        "hasar", "vurus", "hedef", "dusman", "saldiri", "savun", "direnc", "beceri", "yetenek",
        "esya", "canavar", "mekanik", "karakter", "oyuncu", "patron",
        "nasil", "neden", "nicin", "kurtul", "korun", "yenil", "calis", "yapil", "yapar",
        "artir", "azalt", "istiy", "gecer", "odul", "harita", "karsi", "zaman", "sure",
    )
    if root
)


def _is_ignored_summary_token(token: str) -> bool:
    if token in _SUMMARY_IGNORED_TOKENS:
        return True
    return any(
        len(root) >= 4 and token.startswith(root) for root in _SUMMARY_IGNORED_PREFIXES
    )

_CAMEL_BOUNDARY_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
_TURKISH_QUERY_MARKERS = frozenset(
    {
        "ve", "ile", "bir", "bu", "da", "de", "mi", "mu", "ne", "icin", "gibi", "ama", "ya",
        "veya", "nasil", "neden", "nicin", "hangi", "kim", "nerede", "nereye", "kac", "cok",
        "daha", "olan", "olarak", "olur", "yani", "ise", "kadar", "karsi", "sonra",
        "once", "uzerine", "hakkinda", "nedir", "midir", "nelerdir", "yenilir",
        "kurtulurum", "korunurum", "calisir", "yapilir", "artar", "azalir", "verir", "yapar",
    }
)
_TURKISH_CHARS = frozenset("çğıöşüÇĞİÖŞÜı")
#: Short tokens that are also ordinary English words and must not count as a
#: Turkish signal on their own (e.g. English "once per second").
_ENGLISH_COMMON_WORDS = frozenset(
    _tokens(
        "a an the and or but if then than that this these those there here what when where which "
        "who why how is are was were be been being am do does did done have has had can could "
        "should would will shall may might must not no yes of in on at to for with from by as "
        "into over under about after before during while until again once only also very more "
        "less most some any all each every other another such same own so too just now up out "
        "off down get got give take make use used using per than then them they their it its "
        "i you your my me we our he she his her him one two three heavy blow past cannot frozen "
        "damage skill item items boss guide phase weakness enemy monster character class level "
        "quest reward drop hit attack spell ailment resistance defense defence offence offense "
        "effect buff debuff resource support meta combo cooldown duration area shield increased "
        "reduced added additional gain grants maximum minimum chance while fire cold lightning "
        "chaos physical poison bleed bleeding shock ignite freeze stun armour evasion energy life "
        "mana spirit shield block accuracy critical elemental change changes changing changed "
        "convert converts converted converting conversion run runs running element elements "
        "set sets salvo standard bot bots"
    )
)


@lru_cache(maxsize=1)
def _english_vocabulary() -> frozenset[str]:
    """Tokens that confidently identify a query as English rather than Turkish."""
    glossary = get_glossary()
    vocab: set[str] = set(_ENGLISH_COMMON_WORDS)
    for term in glossary.terms:
        vocab.update(_tokens(term.en))
    for concept in glossary.concepts:
        vocab.update(_tokens(concept.en))
        vocab.update(_tokens(concept.id.replace("_", " ")))
        for keyword in concept.keyword_ids:
            vocab.update(_tokens(_humanize_keyword(keyword)))
        for tag in concept.tags:
            vocab.update(_tokens(tag))
        vocab.update(_tokens(concept.summary_en))
    return frozenset(vocab)


def _looks_turkish_token(token: str, lexicon: frozenset[str]) -> bool:
    if token in lexicon:
        return True
    # Tolerate Turkish suffixes on known Turkish roots (hasari -> hasar,
    # saldirisi -> saldiri), while keeping the suffix window short.
    return any(
        len(root) >= 4 and token.startswith(root) and len(token) - len(root) <= 4
        for root in lexicon
    )


@lru_cache(maxsize=1)
def _turkish_lexicon() -> frozenset[str]:
    """Known Turkish tokens, including tokens learned from mixed concept aliases."""
    glossary = get_glossary()
    english = _english_vocabulary()
    lexicon: set[str] = {
        token
        for token in _TURKISH_QUERY_MARKERS
        if token not in english
    }
    for term in glossary.terms:
        lexicon.update(
            token for token in _tokens(term.tr) if token not in english
        )
    for concept in glossary.concepts:
        lexicon.update(
            token for token in _tokens(concept.tr) if token not in english
        )
    # Mixed aliases such as "buz etkisi" or "saldirisindan" teach additional
    # Turkish word stems without needing a query-specific list. An alias is
    # treated as Turkish as a whole once any of its tokens is known Turkish, so
    # short Turkish words (``buz``) are learned from their phrases too.
    alias_token_groups = [
        [token for token in _tokens(alias) if token not in english]
        for concept in glossary.concepts
        for alias in concept.aliases
    ]
    changed = True
    while changed:
        changed = False
        known = frozenset(lexicon)
        for group in alias_token_groups:
            if not group:
                continue
            if any(_looks_turkish_token(token, known) for token in group):
                for token in group:
                    if token not in lexicon:
                        lexicon.add(token)
                        changed = True
    return frozenset(lexicon)


def is_turkish_or_mixed_query(query: str, *, tr_side_glossary_hits: bool = False) -> bool:
    """True for Turkish or mixed TR/EN queries; pure English skips the bridge."""
    text = query or ""
    if any(ch in _TURKISH_CHARS for ch in text):
        return True
    tokens = _tokens(text)
    if not tokens:
        return bool(tr_side_glossary_hits)
    english = _english_vocabulary()
    lexicon = _turkish_lexicon()
    for token in tokens:
        if len(token) < 2:
            continue
        if (
            token in _TURKISH_QUERY_MARKERS
            and token not in english
        ) or (
            token not in english and _looks_turkish_token(token, lexicon)
        ):
            return True
    return bool(tr_side_glossary_hits)


@dataclass(frozen=True)
class _PreparedConcept:
    concept: Concept
    keyword_phrases: tuple[tuple[str, tuple[str, ...]], ...]
    tag_tokens: tuple[tuple[str, tuple[str, ...]], ...]
    summary_tokens: frozenset[str]


def _humanize_keyword(keyword: str) -> str:
    """Turn a RePoE keyword id such as ``ColdDamage`` into ``Cold Damage``."""
    spaced = _CAMEL_BOUNDARY_RE.sub(" ", re.sub(r"[_\-]+", " ", keyword))
    return " ".join(spaced.split())


def _prepared_concepts() -> tuple[_PreparedConcept, ...]:
    prepared: list[_PreparedConcept] = []
    for concept in get_glossary().concepts:
        keywords: list[tuple[str, tuple[str, ...]]] = []
        seen_keywords: set[str] = set()
        for keyword in concept.keyword_ids:
            phrase = _humanize_keyword(keyword)
            tokens = tuple(_tokens(phrase))
            key = fold(phrase).strip()
            if not tokens or not key or key in seen_keywords:
                continue
            seen_keywords.add(key)
            keywords.append((phrase, tokens))
        tags: list[tuple[str, tuple[str, ...]]] = []
        for tag in concept.tags:
            tag_tokens = tuple(_tokens(tag))
            if (
                tag_tokens
                and tag not in _GENERIC_CONCEPT_TAGS
                and not all(
                    token in _SUMMARY_IGNORED_TOKENS or fold(token) in GENERIC_BRIDGE_TERMS
                    for token in tag_tokens
                )
            ):
                tags.append((tag, tag_tokens))
        summary_tokens = frozenset(
            token
            for token in _tokens(f"{concept.summary_en} {concept.summary_tr}")
            if len(token) >= 4 and not _is_ignored_summary_token(token)
        )
        prepared.append(
            _PreparedConcept(
                concept=concept,
                keyword_phrases=tuple(keywords),
                tag_tokens=tuple(tags),
                summary_tokens=summary_tokens,
            )
        )
    return tuple(prepared)


def _summary_token_matches(query_token: str, field_token: str) -> bool:
    """Forgiving Turkish stem/root match used only for description-field hits."""
    if query_token == field_token:
        return True
    if len(field_token) >= 4 and query_token.startswith(field_token):
        return True
    if len(query_token) >= 4 and field_token.startswith(query_token):
        return True
    tail = field_token[-1]
    softened = field_token[:-1] + _SOFTENING[tail] if tail in _SOFTENING else None
    if softened and query_token.startswith(softened):
        return True
    if len(query_token) >= 5 and len(field_token) >= 5:
        limit = min(len(query_token), len(field_token))
        common = 0
        while common < limit and query_token[common] == field_token[common]:
            common += 1
        if common >= max(5, limit - 2):
            return True
    return False


def _strong_concept_matches(
    tokens: list[str], entry: _PreparedConcept
) -> list[tuple[tuple[int, int, int, int], str, str, float]]:
    """Alias/title/keyword/tag matches for one concept: (rank, field, text, score)."""
    concept = entry.concept
    matches: list[tuple[tuple[int, int, int, int], str, str, float]] = []
    seen_fields: set[tuple[str, str]] = set()
    field_candidates: list[tuple[str, str, float]] = []
    for alias in (concept.id, concept.tr, concept.en, *concept.aliases):
        field_candidates.append(("alias", alias, 1.0))
    for phrase, _tokens_phrase in entry.keyword_phrases:
        field_candidates.append(("keyword", phrase, 0.9))
    for tag, _tag_tokens in entry.tag_tokens:
        field_candidates.append(("tag", tag, 0.55))
    for field, text_value, base_score in field_candidates:
        key = (field, fold(text_value).strip())
        if key in seen_fields:
            continue
        seen_fields.add(key)
        if field == "keyword" and key[1] in GENERIC_BRIDGE_TERMS:
            continue
        value_tokens = _tokens(text_value)
        hits = _alias_matches(tokens, value_tokens)
        if not hits:
            continue
        span = len(value_tokens)
        rank = (
            -span,
            -len(" ".join(value_tokens)),
            hits[0],
            -int(round(base_score * 100)),
        )
        score = (
            base_score
            + 0.03 * span
            + min(len(" ".join(value_tokens)), 24) * 0.002
        )
        matches.append((rank, field, text_value, round(score, 4)))
    matches.sort(key=lambda item: item[0])
    return matches


def match_concept_cards(text: str) -> list[ConceptMatch]:
    """Match concept cards across title, aliases, keywords, tags and descriptions.

    Strong fields (title/aliases/keywords/tags) are scanned first. Description
    tokens are only used as a secondary signal, and tokens that already matched a
    strong field are excluded so generic words do not pull in unrelated cards.
    """
    query_tokens = _tokens(text or "")
    if not query_tokens:
        return []
    prepared = _prepared_concepts()
    strong_by_concept: dict[str, tuple[tuple[int, int, int, int], str, str, float]] = {}
    strong_query_tokens: set[str] = set()
    for entry in prepared:
        matches = _strong_concept_matches(query_tokens, entry)
        if not matches:
            continue
        best = matches[0]
        strong_by_concept[entry.concept.id] = best
        _, _, matched_text, _ = best
        value_tokens = _tokens(matched_text)
        for start in _alias_matches(query_tokens, value_tokens):
            strong_query_tokens.update(query_tokens[start : start + len(value_tokens)])
    # Description-field pass: only unmatched, non-generic tokens. A token that
    # matches descriptions of more than three concepts is too common to be a
    # useful cross-lingual signal and is discarded.
    candidate_tokens = [
        token
        for token in query_tokens
        if len(token) >= 4
        and token not in strong_query_tokens
        and not _is_ignored_summary_token(token)
        and not token.isdigit()
    ]
    summary_by_concept: dict[str, tuple[int, str, str, int]] = {}
    if candidate_tokens:
        token_hits: dict[str, list[tuple[int, int, str, str]]] = {
            token: [] for token in candidate_tokens
        }
        for index, entry in enumerate(prepared):
            for token in candidate_tokens:
                best_field = ""
                for field_token in entry.summary_tokens:
                    if token == field_token or _summary_token_matches(token, field_token):
                        if len(field_token) > len(best_field):
                            best_field = field_token
                if best_field:
                    token_hits[token].append(
                        (index, len(best_field), best_field, entry.concept.id)
                    )
        for token, hits in token_hits.items():
            if not hits or len({hit[3] for hit in hits}) > 3:
                continue
            # Keep at most two most-specific concepts for each description token.
            for index, length, field_token, concept_id in sorted(
                hits, key=lambda hit: (-hit[1], hit[0])
            )[:2]:
                previous = summary_by_concept.get(concept_id)
                if previous is None or length > previous[0]:
                    summary_by_concept[concept_id] = (length, field_token, token, index)

    results: list[tuple[tuple[float, int, str], ConceptMatch]] = []
    for index, entry in enumerate(prepared):
        concept = entry.concept
        strong = strong_by_concept.get(concept.id)
        if strong is not None:
            _, field, matched_text, score = strong
            # Recover the query token(s) covered by the alias match for provenance.
            matched_query = matched_text
            value_tokens = _tokens(matched_text)
            if value_tokens:
                for start in _alias_matches(query_tokens, value_tokens)[:1]:
                    matched_query = " ".join(query_tokens[start : start + len(value_tokens)])
            results.append(
                (
                    (-score, index, concept.id),
                    ConceptMatch(
                        concept=concept,
                        field=field,
                        matched_text=matched_text,
                        matched_query=matched_query,
                        score=score,
                    ),
                )
            )
            continue
        summary = summary_by_concept.get(concept.id)
        if summary is None:
            continue
        length, field_token, matched_query, _ = summary
        score = 0.35 + min(length, 12) * 0.005
        results.append(
            (
                (-score, index, concept.id),
                ConceptMatch(
                    concept=concept,
                    field="summary",
                    matched_text=field_token,
                    matched_query=matched_query,
                    score=round(score, 4),
                ),
            )
        )
    results.sort(key=lambda pair: pair[0])
    return [match for _, match in results]


def _bridge_glossary_matches(
    query: str, *, exclude_tokens: frozenset[str] | None = None
) -> list[dict[str, Any]]:
    """Find glossary terms matching either the Turkish or English side of a query."""
    glossary = get_glossary()
    tokens = _tokens(query or "")
    if not tokens:
        return []
    excluded = exclude_tokens or frozenset()
    scored: list[tuple[int, int, int, dict[str, Any]]] = []
    seen: set[str] = set()
    for term in glossary.terms:
        key = fold(term.en).strip()
        if not key or key in seen:
            continue
        best: tuple[int, int, str] | None = None
        for side, value in (("tr", term.tr), ("en", term.en)):
            value_tokens = _tokens(value)
            if not value_tokens:
                continue
            hits = [
                hit
                for hit in _alias_matches(tokens, value_tokens)
                if any(
                    token not in _SUMMARY_IGNORED_TOKENS and token not in excluded
                    for token in tokens[hit : hit + len(value_tokens)]
                )
            ]
            if not hits:
                continue
            rank = (-len(value_tokens), -len(" ".join(value_tokens)), hits[0])
            if best is None or rank < (best[0], best[1], best[2]):
                best = (len(value_tokens), len(value), side)
        if best is None:
            continue
        seen.add(key)
        span, length, side = best
        scored.append(
            (
                -span,
                -length,
                term.tr,
                {
                    "en": term.en,
                    "tr": term.tr,
                    "category": term.category,
                    "side": side,
                },
            )
        )
    scored.sort(key=lambda item: (item[0], item[1], item[3]["en"].casefold()))
    return [item[3] for item in scored]


def canonical_query_bridge(query: str, *, max_terms: int = 8) -> dict[str, Any]:
    """Build an English canonical bridge query from Turkish/mixed natural language.

    Layer 1 matches glossary terms and all fields of the curated concept cards.
    Layer 2 collects canonical English concept names, related damage/ailment
    mechanics (through shared damage-type tags) and card keyword terms. Generic
    filler terms are dropped unless nothing more specific matched, and the result
    is capped to a few high-signal terms for dual-query retrieval.
    """
    text = " ".join((query or "").split()).strip()
    empty: dict[str, Any] = {
        "query": text,
        "bridge_terms": [],
        "bridge_query": "",
        "concepts": [],
        "related_concepts": [],
        "glossary_terms": [],
        "keyword_terms": [],
    }
    if not text:
        return empty
    glossary = get_glossary()
    concept_matches = match_concept_cards(text)
    query_tokens = _tokens(text)
    strong_alias_tokens: set[str] = set()
    for match in concept_matches:
        if match.field == "summary":
            continue
        value_tokens = _tokens(match.matched_text)
        for start in _alias_matches(query_tokens, value_tokens):
            strong_alias_tokens.update(query_tokens[start : start + len(value_tokens)])
    glossary_matches = _bridge_glossary_matches(
        text, exclude_tokens=frozenset(strong_alias_tokens)
    )
    has_strong_concept = any(match.field != "summary" for match in concept_matches)
    # Pure English queries already match the English corpus directly; a bridge is
    # only built for Turkish or mixed TR/EN queries.
    if not is_turkish_or_mixed_query(
        text,
        tr_side_glossary_hits=any(item["side"] == "tr" for item in glossary_matches),
    ):
        return {**empty, "query": text}

    candidates: dict[str, dict[str, Any]] = {}

    def add(term: str, priority: float, order: int, source: str, **extra: Any) -> None:
        cleaned = " ".join(str(term).split()).strip()
        key = fold(cleaned).strip()
        if not key:
            return
        existing = candidates.get(key)
        if existing is not None and existing["priority"] >= priority:
            return
        candidates[key] = {
            "term": cleaned,
            "key": key,
            "priority": priority,
            "order": order,
            "source": source,
            **extra,
        }

    order = 0
    related_entries: list[dict[str, Any]] = []
    keyword_entries: list[dict[str, Any]] = []
    prepared_by_id = _prepared_concepts_by_id()
    for match_index, match in enumerate(concept_matches):
        concept = match.concept
        is_strong = match.field != "summary"
        if is_strong:
            add(concept.en, 100.0 + match.score, order, "concept", concept_id=concept.id)
        else:
            # Description-only matches are useful secondary signals, never leaders.
            add(
                concept.en,
                30.0 + match.score,
                order,
                "concept_summary",
                concept_id=concept.id,
            )
        order += 1
        if not is_strong:
            continue
        # Sibling mechanics through shared damage-type tags. Damage/resistance
        # cards already name the exact mechanic (e.g. Cold Resistance), so
        # expanding them to their whole damage family only adds noise. Ailments
        # (Freeze, Shock, Ignite, Poison, Bleeding) do expand to the family.
        if not concept.id.endswith(("_damage", "_resistance")):
            for tag in concept.tags:
                if tag not in _RELATED_DAMAGE_TAGS:
                    continue
                for sibling_index, sibling in enumerate(glossary.concepts):
                    if sibling.id == concept.id or tag not in sibling.tags:
                        continue
                    add(
                        sibling.en,
                        80.0 + match.score - sibling_index * 0.001,
                        order,
                        "related",
                        concept_id=sibling.id,
                        from_concept=concept.id,
                        tag=tag,
                    )
                    order += 1
                    related_entries.append(
                        {
                            "id": sibling.id,
                            "canonical_en": sibling.en,
                            "from": concept.id,
                            "tag": tag,
                        }
                    )
        # Card keyword terms (after canonical and related terms).
        for phrase, _phrase_tokens in prepared_by_id.get(concept.id, ()):
            if fold(phrase).strip() == fold(concept.en).strip():
                continue
            add(
                phrase,
                45.0 + match.score - match_index * 0.001,
                order,
                "keyword",
                concept_id=concept.id,
            )
            order += 1
            keyword_entries.append({"term": phrase, "concept_id": concept.id})
    for term_index, glossary_match in enumerate(glossary_matches):
        add(
            glossary_match["en"],
            60.0 - term_index * 0.01,
            order,
            "glossary",
            tr=glossary_match["tr"],
        )
        order += 1
        # A translated damage-type word (e.g. "ateş" -> Fire, "soğuk" -> Cold)
        # also bridges to its family of mechanics.
        damage_tag = fold(glossary_match["en"]).strip()
        if damage_tag not in _RELATED_DAMAGE_TAGS or has_strong_concept:
            continue
        for sibling_index, sibling in enumerate(glossary.concepts):
            if damage_tag not in sibling.tags:
                continue
            add(
                sibling.en,
                75.0 - term_index * 0.01 - sibling_index * 0.001,
                order,
                "related",
                concept_id=sibling.id,
                from_concept=damage_tag,
                tag=damage_tag,
            )
            order += 1
            related_entries.append(
                {
                    "id": sibling.id,
                    "canonical_en": sibling.en,
                    "from": damage_tag,
                    "tag": damage_tag,
                }
            )

    ordered = sorted(candidates.values(), key=lambda item: (-item["priority"], item["order"]))
    has_reliable_signal = any(
        item["source"] != "concept_summary" and item["key"] not in GENERIC_BRIDGE_TERMS
        for item in ordered
    )
    specific = [
        item
        for item in ordered
        if item["key"] not in GENERIC_BRIDGE_TERMS
        and not (has_reliable_signal and item["source"] == "concept_summary")
    ]
    if specific:
        selected_terms: list[dict[str, Any]] = []
        accepted_token_sets: list[frozenset[str]] = []
        summary_count = 0
        for item in specific:
            if item["source"] == "concept_summary":
                if summary_count >= 2:
                    continue
            item_tokens = frozenset(_tokens(item["term"]))
            # Drop a shorter duplicate of an already selected term ("Chaos" after
            # "Chaos Damage", "Energy" after "Energy Shield", "Movement" after
            # "Movement Speed").
            if item_tokens and any(
                item_tokens < accepted for accepted in accepted_token_sets
            ):
                continue
            if item["source"] == "concept_summary":
                summary_count += 1
            selected_terms.append(item)
            accepted_token_sets.append(item_tokens)
            if len(selected_terms) >= max_terms:
                break
        selected = selected_terms
    else:
        # Fall back to a single generic term only when nothing specific matched.
        selected = ordered[: min(1, max_terms)]
    bridge_terms = [item["term"] for item in selected]

    concepts_payload = [
        {
            "id": match.concept.id,
            "canonical_en": match.concept.en,
            "matched_tr": match.concept.tr,
            "field": match.field,
            "matched_text": match.matched_text,
            "matched_query": match.matched_query,
            "tags": list(match.concept.tags),
            "score": match.score,
        }
        for match in concept_matches[:12]
    ]
    return {
        "query": text,
        "bridge_terms": bridge_terms,
        "bridge_query": " ".join(bridge_terms),
        "concepts": concepts_payload,
        "related_concepts": related_entries[:12],
        "glossary_terms": glossary_matches[:12],
        "keyword_terms": keyword_entries[:12],
    }


@lru_cache(maxsize=1)
def _prepared_concepts_by_id() -> dict[str, tuple[tuple[str, tuple[str, ...]], ...]]:
    return {entry.concept.id: entry.keyword_phrases for entry in _prepared_concepts()}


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
