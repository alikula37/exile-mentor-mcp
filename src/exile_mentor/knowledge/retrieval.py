"""Hybrid retrieval over the knowledge corpus: SQLite FTS5 (BM25) + LanceDB vectors + RRF.

Design notes
------------
* Lexical leg: FTS5 ``bm25()`` over chunk title/section/text. Query tokens come
  from the original query plus English terms expanded from the bilingual
  glossary (so Turkish questions still hit English wiki prose lexically).
* Dense leg: multilingual E5 ONNX embeddings (query prefix ``"query: "``) and
  cosine search in LanceDB. The dense leg natively handles Turkish queries
  against English passages, so it is the main cross-lingual path.
* Fusion: Reciprocal Rank Fusion (``k=60``) over the ranked candidate lists.
  RRF uses ranks only, so BM25 and cosine scores never need calibration.
* Degradation is explicit: when embeddings or the vector index are unavailable
  the result says ``mode="lexical_only"`` and carries a ``dense_error``.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

from exile_mentor.config import Paths
from exile_mentor.knowledge.embedder import EmbeddingUnavailable, resolve_model_name
from exile_mentor.knowledge.glossary import (
    GENERIC_BRIDGE_TERMS,
    canonical_query_bridge,
    expand_query,
    fold,
)
from exile_mentor.knowledge.vector_store import VectorStore, VectorStoreUnavailable

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "of",
    "on", "or", "that", "the", "this", "to", "with",
    # English question/instruction words common in boss/mechanics prompts
    "how", "do", "does", "did", "i", "my", "me", "you", "your", "we", "can", "could",
    "should", "would", "will", "what", "which", "why", "when", "where", "who", "whom",
    "have", "has", "had", "was", "were", "about", "after", "before", "during", "into",
    "over", "under", "between", "through", "not", "no", "but", "if", "then", "than",
    "so", "just", "get", "need", "want", "use", "beat", "kill", "defeat", "fight",
    "please", "explain", "tell", "know", "there", "their", "them", "also",
    # Turkish stopwords (with and without diacritics for folded queries)
    "ve", "ile", "bir", "bu", "da", "de", "mi", "mı", "mu", "mü", "ne", "için", "icin",
    "gibi", "ama", "ya", "veya", "nasıl", "nasil", "neden", "niçin", "nicin", "hangi",
    "kim", "nerede", "nereye", "kaç", "kac", "çok", "cok", "daha", "şu", "su", "olan",
    "olarak", "olur", "yani", "geçerim", "gecerim", "geçilir", "gecilir", "yenilir",
    "öldürülür", "oldurulur", "keserim", "atılır", "atilir", "anlat", "açıkla", "acikla",
    "hakkında", "hakkind", "bilmeliyim", "nelerdir", "nedir", "midir", "mıdır",
}
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_GAME_TITLE_RE = re.compile(
    r"\b(?:path\s+of\s+exile(?:\s*(?:2|ii))?|poe\s*2)\b", re.IGNORECASE
)
_VERSION_TITLE_RE = re.compile(r"^\s*version\s+\d", re.IGNORECASE)
_VERSION_QUERY_RE = re.compile(
    r"\bchangelog\b"
    r"|\b(?:patch|update|release|version)\s+notes?\b"
    r"|\bversion\s+history\b"
    r"|\b(?:latest|current|recent|new)\s+(?:patch|update|version)\b"
    r"|\bwhat(?:'s|\s+is|\s+are)?\s+(?:changed|changes|new)\b[^?]*\b(?:patch|update|version|league)\b"
    r"|\b(?:changed|changes)\s+in\b[^?]*\b(?:patch|update|version)\b",
    re.IGNORECASE,
)
_VERSION_NUMBER_RE = re.compile(r"\b\d+\.\d+(?:\.\d+)*\b")
# Turkish context phrases (folded) that ask for patch/version notes rather than a
# generic "better version" of an item.
_VERSION_TR_CONTEXT_RE = re.compile(
    r"\b(?:surum|guncelleme)\s+(?:not|notu|notlar|notlari|gecmis|gecmisi|degisiklik|degisiklikleri|detay|bilgi)"
    r"|\b(?:not|notu|notlar|notlari|gecmis|gecmisi|degisiklik|degisiklikleri)\s+(?:surum|guncelleme)"
    r"|\b(?:son|yeni|guncel)\s+(?:surum|guncelleme)"
)


#: Lower weight for the canonical bridge leg so the original query always stays
#: dominant; the bridge acts as a supporting/tie-breaker signal for passages the
#: original query cannot match well (e.g. Turkish natural language against an
#: English corpus).
BRIDGE_WEIGHT = 0.35
ORIGINAL_WEIGHT = 1.0
#: Candidate pool kept after RRF fusion (before reranking / final top-k cut).
CANDIDATE_K = 25
TOP_CANDIDATES = 25
#: Final rerank ordering: cross-encoder score dominates, but a quarter of the
#: min-max normalised RRF score keeps exact top RRF matches from being pushed
#: down on short/direct term queries.
RERANK_SCORE_WEIGHT = 0.75
RRF_NORM_WEIGHT = 0.25
#: Final result policy: keep at most one glossary/concept document so detailed
#: Wiki mechanics passages are not crowded out, and down-weight the broad
#: EN-TR terminology list relative to focused concept cards/Wiki passages.
GLOSSARY_CAP = 1
TERMINOLOGY_DOC_ID = "glossary:terms"
TERMINOLOGY_TITLE = "Path of Exile 2 EN-TR terminology"
TERMINOLOGY_WEIGHT = 0.80


_VERSION_TOKEN_RE = re.compile(r"\b\d+\.\d+(?:\.\d+)*[a-z]?\b", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b20\d{2}\b")


def _is_version_page_title(title: str | None) -> bool:
    return bool(_VERSION_TITLE_RE.match(str(title or "")))


def extract_version_query_terms(query: str | None) -> set[str]:
    """Explicit game-version tokens or years mentioned by the user (self-query)."""
    text = str(query or "")
    tokens = {match.group(0).casefold() for match in _VERSION_TOKEN_RE.finditer(text)}
    tokens.update(match.group(0) for match in _YEAR_RE.finditer(text))
    return tokens


def version_page_allowed(
    title: str | None, query: str | None, *, include_version_docs: bool
) -> bool:
    """Version-page metadata filter: hide patch pages unless asked, then match the asked version."""
    if not _is_version_page_title(title):
        return True
    if not include_version_docs:
        return False
    terms = extract_version_query_terms(query)
    if not terms:
        return True
    lowered = str(title or "").casefold()
    return any(
        re.search(rf"(?<![0-9a-z]){re.escape(term)}(?![0-9a-z])", lowered) is not None
        for term in terms
    )


def _mentions_version_topic(query: str | None) -> bool:
    """True when the query asks about game versions, patches or update notes.

    Ordinary uses of "version" (e.g. "a stronger version of this item") must not
    disable the version-page filter, so generic words alone are not enough.
    """
    from exile_mentor.knowledge.glossary import fold

    text = str(query or "")
    if _VERSION_NUMBER_RE.search(text) or _VERSION_QUERY_RE.search(text):
        return True
    return bool(_VERSION_TR_CONTEXT_RE.search(fold(text)))


def normalize_search_query(query: str) -> str:
    """Remove common game-title boilerplate when the query has a real subject.

    Users often ask "How does X work in Path of Exile 2?". Keeping the product
    name as a search term makes the generic "Path of Exile 2" overview page
    outrank the actual subject page. Only strip the product name when another
    content token remains.
    """
    cleaned = " ".join((query or "").split()).strip()
    if not cleaned:
        return cleaned
    stripped = " ".join(_GAME_TITLE_RE.sub(" ", cleaned).split()).strip(" ?.,!:;'\"")
    matches = list(_TOKEN_RE.finditer(stripped))
    if not matches:
        return cleaned
    start = 0
    end = len(matches)
    while start < end and matches[start].group(0).casefold() in STOPWORDS:
        start += 1
    while end > start and matches[end - 1].group(0).casefold() in STOPWORDS:
        end -= 1
    if start >= end:
        return cleaned
    result = stripped[matches[start].start() : matches[end - 1].end()].strip(" ?.,!:;'\"")
    return result or cleaned
#: Downrank/upweight sections so short trivia/lore chunks do not outrank gameplay sections.
_SECTION_BOOSTS: tuple[tuple[str, float], ...] = (
    ("encounter", -3.0),
    ("phase", -3.0),
    ("preparation", -3.0),
    ("skills", -2.5),
    ("abilities", -2.5),
    ("mechanics", -2.0),
    ("strategy", -2.0),
    ("combat profile", -2.0),
    ("access", -1.5),
    ("drops", -0.5),
)
_SECTION_PENALTIES: tuple[tuple[str, float], ...] = (
    ("trivia", 4.0),
    ("videos", 4.0),
    ("gallery", 4.0),
    ("poem", 4.0),
    ("dialogue", 3.5),
    ("references", 3.0),
    ("see also", 3.0),
    ("lore", 1.5),
    ("version history", 1.0),
)


def section_adjustment(section: str | None) -> float:
    """Score adjustment added to SQLite's (negative-is-better) bm25 score."""
    lowered = (section or "").lower()
    for needle, delta in _SECTION_BOOSTS:
        if needle in lowered:
            return delta
    for needle, delta in _SECTION_PENALTIES:
        if needle in lowered:
            return delta
    return 0.0


class KnowledgeNotReadyError(RuntimeError):
    """Raised when the knowledge corpus has not been built yet."""


def connect_kb(paths: Paths) -> sqlite3.Connection:
    if not paths.kb_db.exists():
        raise KnowledgeNotReadyError(
            f"Knowledge corpus not found at {paths.kb_db}. Run `exile-mentor build-knowledge` first."
        )
    conn = sqlite3.connect(f"{paths.kb_db.as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _kb_meta(conn: sqlite3.Connection) -> dict[str, str]:
    return dict(conn.execute("SELECT key, value FROM meta").fetchall())


@lru_cache(maxsize=4)
def _cached_embedder(
    model_dir: str,
    dim: int,
    query_prefix: str = "query: ",
    passage_prefix: str = "passage: ",
    pooling: str = "mean",
) -> Any:
    from exile_mentor.knowledge.embedder import E5OnnxEmbedder

    return E5OnnxEmbedder(
        Path(model_dir),
        dim,
        query_prefix=query_prefix,
        passage_prefix=passage_prefix,
        pooling=pooling,
    )


def _get_embedder(paths: Paths, model_name: str) -> Any:
    from exile_mentor.knowledge.embedder import _spec, model_dir, model_files_present

    spec = _spec(model_name)
    directory = model_dir(paths, spec.name)
    if not model_files_present(paths, spec.name):
        raise EmbeddingUnavailable(
            f"Embedding model files for {spec.name} are missing. Run `exile-mentor build-knowledge` once "
            "with model downloads enabled (needs network access to huggingface.co)."
        )
    return _cached_embedder(
        str(directory),
        spec.dim,
        spec.query_prefix,
        spec.passage_prefix,
        spec.pooling,
    )


@lru_cache(maxsize=4)
def _cached_reranker(model_dir: str, model_name: str) -> Any:
    from exile_mentor.knowledge.reranker import OnnxCrossEncoderReranker

    return OnnxCrossEncoderReranker(Path(model_dir), model_name=model_name)


def _get_reranker(paths: Paths, model_name: str | None = None) -> Any:
    """Load the local ONNX reranker without downloading during a query."""
    from exile_mentor.knowledge.reranker import (
        RerankerUnavailable,
        _spec,
        model_dir,
        model_files_present,
        resolve_reranker_name,
    )

    try:
        name = resolve_reranker_name(model_name)
        spec = _spec(name)
    except ValueError as exc:
        raise RerankerUnavailable(str(exc)) from exc
    directory = model_dir(paths, spec.name)
    if not model_files_present(paths, spec.name):
        raise RerankerUnavailable(
            f"Reranker model files for {spec.name} are missing under {directory}. "
            "Download them once (ensure_model_files / load_reranker) or disable the reranker."
        )
    return _cached_reranker(str(directory), spec.name)


def get_knowledge_status(paths: Paths) -> dict[str, Any]:
    """Status of the knowledge corpus, documents by source, and vector index."""
    if not paths.kb_db.exists():
        return {"ready": False, "hint": "Run `exile-mentor build-knowledge` to build the knowledge corpus."}
    conn = connect_kb(paths)
    try:
        meta = _kb_meta(conn)
        by_source = {
            row["source"]: {"documents": row["docs"], "chunks": row["chunks"]}
            for row in conn.execute(
                "SELECT d.source AS source, COUNT(DISTINCT d.doc_id) AS docs, COUNT(c.chunk_id) AS chunks "
                "FROM documents d LEFT JOIN chunks c ON c.doc_id = d.doc_id GROUP BY d.source ORDER BY d.source"
            ).fetchall()
        }
        licenses = [
            dict(row)
            for row in conn.execute(
                "SELECT source, license, attribution, COUNT(*) AS documents FROM documents "
                "GROUP BY source, license, attribution ORDER BY source"
            ).fetchall()
        ]
        boss_tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('bosses', 'bosses_fts')"
            ).fetchall()
        }
        boss_count = 0
        boss_by_type: dict[str, int] = {}
        boss_coverage: dict[str, int] = {}
        if "bosses" in boss_tables:
            boss_count = int(conn.execute("SELECT COUNT(*) FROM bosses").fetchone()[0])
            boss_by_type = {
                str(row[0]): int(row[1])
                for row in conn.execute(
                    "SELECT entity_type, COUNT(*) FROM bosses GROUP BY entity_type ORDER BY entity_type"
                ).fetchall()
            }
            for field in (
                "locations",
                "damage_types",
                "resistances",
                "abilities",
                "phases",
                "recommended_preparation",
                "drops",
            ):
                boss_coverage[field] = int(
                    conn.execute(
                        f"SELECT COUNT(*) FROM bosses WHERE {field} <> '[]' AND {field} <> ''"
                    ).fetchone()[0]
                )
            boss_coverage["total"] = boss_count
    finally:
        conn.close()
    store = VectorStore(paths.vectors_dir)
    vectors_ready = store.exists()
    return {
        "ready": True,
        "schema_version": int(meta.get("schema_version", "0")),
        "built_at": meta.get("built_at"),
        "mode": meta.get("mode"),
        "embedding_model": meta.get("embedding_model") or None,
        "embedding_error": meta.get("embedding_error") or None,
        "documents": int(meta.get("document_count", "0")),
        "chunks": int(meta.get("chunk_count", "0")),
        "wiki_documents": int(meta.get("wiki_document_count", "0")),
        "glossary_documents": int(meta.get("glossary_document_count", "0")),
        "vectors": int(meta.get("vector_count", "0")),
        "vector_index_present": vectors_ready,
        "bosses": {
            "count": boss_count,
            "by_type": boss_by_type,
            "coverage": boss_coverage,
        },
        "wiki_source": meta.get("wiki_source") or None,
        "by_source": by_source,
        "licenses": licenses,
    }


# --------------------------------------------------------------------------- query building


def query_terms(query: str) -> list[str]:
    """Extract search tokens/phrases from raw + glossary-expanded query."""
    terms: list[str] = []
    seen: set[str] = set()
    normalized = normalize_search_query(query)

    def add(term: str) -> None:
        cleaned = " ".join(term.split()).strip()
        key = cleaned.casefold()
        if not cleaned or key in seen:
            return
        tokens = _TOKEN_RE.findall(cleaned)
        if not tokens:
            return
        if len(tokens) == 1 and (len(tokens[0]) < 2 or tokens[0].casefold() in STOPWORDS):
            return
        seen.add(key)
        terms.append(cleaned)

    for token in _TOKEN_RE.findall(normalized):
        if token.casefold() not in STOPWORDS and len(token) >= 2:
            add(token)
    expansion = expand_query(normalized)
    for term in expansion["english_terms"]:
        add(term)
        for token in _TOKEN_RE.findall(term):
            if token.casefold() not in STOPWORDS and len(token) >= 2:
                add(token)
    return terms


def build_fts_query(query: str) -> tuple[str, list[str]]:
    """Build a safe FTS5 MATCH expression from a free-form query."""
    terms = query_terms(query)
    if not terms:
        return "", []
    # Prefer phrases (multi-word terms) and individual tokens, OR-ed together.
    escaped = ['"' + term.replace('"', '""') + '"' for term in terms]
    return " OR ".join(escaped), terms


def _fts_search_match(
    conn: sqlite3.Connection,
    match: str,
    terms: list[str],
    *,
    limit: int = 20,
    source: str | None = None,
    query: str = "",
) -> list[dict[str, Any]]:
    """Run a pre-built FTS5 MATCH expression and rescore its rows."""
    if not match:
        return []
    sql = (
        "SELECT c.chunk_id, c.doc_id, c.ord, c.section, c.text, d.title, d.source, d.url, d.license, "
        "d.attribution, bm25(chunks_fts, 0.0, 2.0, 1.0, 1.0) AS bm25_score "
        "FROM chunks_fts JOIN chunks c ON c.chunk_id = chunks_fts.chunk_id "
        "JOIN documents d ON d.doc_id = c.doc_id WHERE chunks_fts MATCH ?"
    )
    params: list[Any] = [match]
    if source:
        sql += " AND d.source = ?"
        params.append(source)
    # Patch/version notes pages contain many generic chunks and otherwise pollute
    # mechanic/boss queries. They are excluded unless the query explicitly asks
    # about a version, patch or update; when it names a version/year, only the
    # matching version page(s) stay eligible (self-query metadata filter).
    include_version_docs = _mentions_version_topic(query)
    if not include_version_docs:
        sql += " AND d.title NOT LIKE 'Version %'"
    else:
        version_terms = sorted(extract_version_query_terms(query))
        if version_terms:
            clauses = " OR ".join("d.title LIKE ?" for _ in version_terms)
            sql += f" AND (d.title NOT LIKE 'Version %' OR {clauses})"
            params.extend(f"%{term}%" for term in version_terms)
    sql += " ORDER BY bm25_score LIMIT ?"
    params.append(max(int(limit) * 4, 40))
    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        return []
    rows = [
        row
        for row in rows
        if version_page_allowed(
            row["title"], query, include_version_docs=include_version_docs
        )
    ]
    query_token_set = {
        token.casefold()
        for term in terms
        for token in _TOKEN_RE.findall(term)
        if len(token) >= 2 and token.casefold() not in STOPWORDS
    }
    rescored: list[tuple[float, dict[str, Any]]] = []
    for row in rows:
        item = dict(row)
        adjustment = section_adjustment(item.get("section"))
        title_tokens = {
            token.casefold()
            for token in _TOKEN_RE.findall(str(item.get("title") or ""))
            if len(token) >= 2 and token.casefold() not in STOPWORDS
        }
        title_bonus = -4.0 if title_tokens and title_tokens <= query_token_set else 0.0
        item["title_match_bonus"] = title_bonus
        item["bm25_rank_score"] = round(float(item["bm25_score"]) + adjustment + title_bonus, 4)
        item["matched_terms"] = terms[:12]
        rescored.append((float(item["bm25_rank_score"]), item))
    rescored.sort(key=lambda pair: (pair[0], pair[1]["chunk_id"]))
    return [item for _score, item in rescored[:limit]]


def fts_search(
    conn: sqlite3.Connection,
    query: str,
    *,
    limit: int = 20,
    source: str | None = None,
) -> list[dict[str, Any]]:
    """BM25 search over knowledge chunks. Returns rows ordered best-first."""
    match, terms = build_fts_query(query)
    return _fts_search_match(conn, match, terms, limit=limit, source=source, query=query)


def build_bridge_fts_query(terms: Sequence[str]) -> tuple[str, list[str]]:
    """Build a focused FTS5 MATCH expression from canonical bridge terms.

    Full phrases are always kept. Individual tokens are only added when they are
    specific (not a generic word such as ``damage`` or ``resistance``), which
    prevents a bridge phrase like "Cold Damage" from pulling in every page that
    merely mentions damage.
    """
    collected: list[str] = []
    seen: set[str] = set()

    def add(value: str) -> None:
        cleaned = " ".join(str(value).split()).strip()
        key = cleaned.casefold()
        if not cleaned or key in seen:
            return
        tokens = _TOKEN_RE.findall(cleaned)
        if not tokens:
            return
        if len(tokens) == 1 and (len(tokens[0]) < 2 or tokens[0].casefold() in STOPWORDS):
            return
        seen.add(key)
        collected.append(cleaned)

    for term in terms:
        add(term)
        tokens = _TOKEN_RE.findall(str(term))
        if len(tokens) <= 1:
            continue
        for token in tokens:
            lowered = token.casefold()
            if (
                len(token) >= 3
                and lowered not in STOPWORDS
                and fold(token).strip() not in GENERIC_BRIDGE_TERMS
            ):
                add(token)
    if not collected:
        return "", []
    escaped = ['"' + term.replace('"', '""') + '"' for term in collected]
    return " OR ".join(escaped), collected


def dense_search(
    paths: Paths,
    query: str,
    *,
    limit: int = 20,
    source: str | None = None,
    embedder: Any | None = None,
    model_name: str | None = None,
) -> list[dict[str, Any]]:
    """Cosine search in LanceDB. Raises EmbeddingUnavailable/VectorStoreUnavailable."""
    store = VectorStore(paths.vectors_dir)
    if not store.exists():
        raise VectorStoreUnavailable("Vector index not found.")
    worker = embedder or _get_embedder(paths, model_name or resolve_model_name())
    vector = worker.embed([query], kind="query")[0]
    return store.search(vector, limit=limit, source=source)


# --------------------------------------------------------------------------- fusion


def rrf_fuse(
    ranked_lists: dict[str, Sequence[dict[str, Any]]],
    *,
    k: int = 60,
    weights: dict[str, float] | None = None,
    top_k: int = 8,
) -> list[dict[str, Any]]:
    """Reciprocal Rank Fusion over named ranked lists of chunk dicts."""
    weights = weights or {}
    merged: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = {}
    for leg, rows in ranked_lists.items():
        weight = float(weights.get(leg, 1.0))
        for rank, row in enumerate(rows, start=1):
            chunk_id = row["chunk_id"]
            contribution = weight / (k + rank)
            scores[chunk_id] = scores.get(chunk_id, 0.0) + contribution
            if chunk_id not in merged:
                merged[chunk_id] = {
                    "chunk_id": chunk_id,
                    "doc_id": row.get("doc_id"),
                    "title": row.get("title"),
                    "section": row.get("section") or "",
                    "source": row.get("source"),
                    "url": row.get("url"),
                    "license": row.get("license"),
                    "attribution": row.get("attribution"),
                    "text": row.get("text"),
                    "ranks": {},
                    "scores": {},
                    "contributions": {},
                }
            entry = merged[chunk_id]
            entry["ranks"][leg] = rank
            entry["contributions"][leg] = round(contribution, 6)
            if leg == "bm25":
                entry["scores"]["bm25"] = round(float(row.get("bm25_score", 0.0)), 4)
            elif leg == "dense":
                entry["scores"]["dense_similarity"] = round(float(row.get("similarity", 0.0)), 4)
            # Prefer richer text/metadata from either leg
            for field in ("doc_id", "title", "source", "url", "license", "attribution", "text"):
                if not entry.get(field) and row.get(field):
                    entry[field] = row.get(field)
    ordered = sorted(
        merged.values(),
        key=lambda item: (-round(scores[item["chunk_id"]], 12), item["chunk_id"]),
    )
    results: list[dict[str, Any]] = []
    for entry in ordered[:top_k]:
        entry["rrf_score"] = round(scores[entry["chunk_id"]], 6)
        results.append(entry)
    return results


def _primary_top_confident(primary: Sequence[dict[str, Any]]) -> bool:
    """Whether the primary (original-query) top hit is a clearly strong match.

    An exact title match (``title_match_bonus < 0``) or a clear BM25/cosine lead
    over the primary runner-up means the original query already found its page;
    the bridge must then only support/cross-rank below it instead of displacing it.
    """
    if not primary:
        return False
    if len(primary) == 1:
        return True
    top = primary[0]
    if float(top.get("title_match_bonus") or 0.0) < 0.0:
        return True
    first = top.get("bm25_rank_score")
    second = primary[1].get("bm25_rank_score")
    if first is not None and second is not None and float(second) - float(first) >= 1.5:
        return True
    first_sim = top.get("similarity")
    second_sim = primary[1].get("similarity")
    if first_sim is not None and second_sim is not None and float(first_sim) - float(second_sim) >= 0.05:
        return True
    return False


def _rrf_merge_lists(
    primary: Sequence[dict[str, Any]],
    secondary: Sequence[dict[str, Any]],
    *,
    primary_weight: float = ORIGINAL_WEIGHT,
    secondary_weight: float = BRIDGE_WEIGHT,
    k: int = 60,
    top_k: int = 20,
) -> list[dict[str, Any]]:
    """Fuse two ranked lists for the same leg, preserving original row fields.

    The bridge has a lower weight and never displaces a confident original top
    hit; when the original query is weak or unmatched the bridge can promote
    better passages and fill the wider candidate pool.
    """
    if not secondary:
        return list(primary[:top_k])
    if not primary:
        return list(secondary[:top_k])
    guard_top = _primary_top_confident(primary)
    fused = rrf_fuse(
        {"primary": primary, "secondary": secondary},
        k=k,
        weights={"primary": primary_weight, "secondary": secondary_weight},
        top_k=top_k,
    )
    by_chunk: dict[str, dict[str, Any]] = {}
    for row in secondary:
        by_chunk[str(row["chunk_id"])] = row
    for row in primary:
        by_chunk[str(row["chunk_id"])] = row
    merged: list[dict[str, Any]] = []
    for entry in fused:
        chunk_id = str(entry["chunk_id"])
        base = dict(by_chunk.get(chunk_id, entry))
        base["dual_rrf_score"] = entry["rrf_score"]
        base["dual_ranks"] = entry["ranks"]
        base["dual_contributions"] = entry["contributions"]
        merged.append(base)
    if guard_top:
        top_chunk = str(primary[0]["chunk_id"])
        for index, item in enumerate(merged):
            if str(item.get("chunk_id")) == top_chunk:
                if index:
                    merged.insert(0, merged.pop(index))
                break
    return merged


def _fuse_reranker_scores(
    candidates: Sequence[dict[str, Any]],
    rerank_scores: Sequence[float],
    *,
    rerank_weight: float = RERANK_SCORE_WEIGHT,
    rrf_weight: float = RRF_NORM_WEIGHT,
) -> list[dict[str, Any]]:
    """Combine cross-encoder scores with min-max normalised RRF scores.

    ``final_score = rerank_weight * rerank_score + rrf_weight * rrf_norm_score``.
    The list is returned sorted by ``final_score`` descending, preserving the
    original candidate order on ties. Entries are updated in place with
    ``rerank_score``, ``rrf_norm_score`` and ``final_score``.
    """
    if len(rerank_scores) != len(candidates):
        raise ValueError(
            f"reranker returned {len(rerank_scores)} scores for {len(candidates)} candidates"
        )
    rrf_values = [float(entry.get("rrf_score") or 0.0) for entry in candidates]
    low = min(rrf_values) if rrf_values else 0.0
    high = max(rrf_values) if rrf_values else 0.0
    span = high - low
    indexed: list[tuple[int, dict[str, Any]]] = []
    for index, (entry, rerank_score, rrf_value) in enumerate(
        zip(candidates, rerank_scores, rrf_values, strict=True)
    ):
        rrf_normalized = (rrf_value - low) / span if span > 0 else 0.0
        final_score = rerank_weight * float(rerank_score) + rrf_weight * rrf_normalized
        entry["rerank_score"] = round(float(rerank_score), 6)
        entry["rrf_norm_score"] = round(rrf_normalized, 6)
        entry["final_score"] = round(final_score, 6)
        indexed.append((index, entry))
    indexed.sort(key=lambda pair: (-float(pair[1]["final_score"]), pair[0]))
    return [entry for _, entry in indexed]


def _is_terminology_entry(entry: dict[str, Any]) -> bool:
    if str(entry.get("source") or "") != "glossary":
        return False
    doc_id = str(entry.get("doc_id") or "").strip()
    title = str(entry.get("title") or "").strip().casefold()
    return doc_id == TERMINOLOGY_DOC_ID or title == TERMINOLOGY_TITLE.casefold()


def _apply_glossary_policy(
    candidates: Sequence[dict[str, Any]],
    *,
    glossary_cap: int = GLOSSARY_CAP,
    terminology_weight: float = TERMINOLOGY_WEIGHT,
) -> list[dict[str, Any]]:
    """Down-weight the broad terminology list and cap glossary documents.

    Orders by the active ranking score (``final_score`` after reranking,
    otherwise ``rrf_score``), applies ``terminology_weight`` to the general
    EN-TR terminology document, then keeps at most ``glossary_cap`` entries with
    ``source == "glossary"`` so Wiki mechanics passages keep their slots.
    """
    scored: list[tuple[float, int, dict[str, Any]]] = []
    for index, entry in enumerate(candidates):
        final_score = entry.get("final_score")
        rrf_score = entry.get("rrf_score")
        if final_score is not None:
            score = float(final_score)
        else:
            score = float(rrf_score or 0.0)
        if _is_terminology_entry(entry):
            score *= float(terminology_weight)
            entry["terminology_weight"] = float(terminology_weight)
            if final_score is not None:
                entry["final_score"] = round(score, 6)
            elif rrf_score is not None:
                entry["rrf_score"] = round(score, 6)
        scored.append((score, index, entry))
    scored.sort(key=lambda item: (-item[0], item[1]))
    cap = max(0, int(glossary_cap))
    kept: list[dict[str, Any]] = []
    glossary_seen = 0
    for _score, _index, entry in scored:
        if str(entry.get("source") or "") == "glossary":
            if glossary_seen >= cap:
                continue
            glossary_seen += 1
        kept.append(entry)
    return kept


def _diversify_fused(
    candidates: list[dict[str, Any]], *, k: int, cap: int = 2
) -> list[dict[str, Any]]:
    """Keep at most ``cap`` chunks per page title in the top ``k`` fused results."""
    selected: list[dict[str, Any]] = []
    overflow: list[dict[str, Any]] = []
    title_counts: dict[str, int] = {}
    for entry in candidates:
        title_key = str(
            entry.get("title") or entry.get("doc_id") or entry.get("chunk_id") or ""
        )
        if title_counts.get(title_key, 0) < cap:
            selected.append(entry)
            title_counts[title_key] = title_counts.get(title_key, 0) + 1
        else:
            overflow.append(entry)
    return (selected + overflow)[:k]


def dense_query_text(expansion: dict[str, Any], search_query: str, *, max_terms: int = 8) -> str:
    """Build the text embedded by the dense leg.

    The raw query alone misses Turkish/English glossary and concept links on
    paraphrased questions. Append a small, deduplicated set of English canonical
    terms while keeping the original wording first. Terms are capped to avoid
    diluting the E5 query embedding with long expansions.
    """
    terms: list[str] = []
    seen: set[str] = set()
    for match in expansion.get("matches") or []:
        term = str(match.get("en") or "").strip()
        key = term.casefold()
        if not term or key in seen:
            continue
        seen.add(key)
        terms.append(term)
        if len(terms) >= max_terms:
            break
    if not terms:
        return search_query
    return f"{search_query} {' '.join(terms)}".strip()


def hybrid_search(
    conn: sqlite3.Connection,
    paths: Paths,
    query: str,
    *,
    k: int = 8,
    source: str | None = None,
    candidate_limit: int = CANDIDATE_K,
    rrf_k: int = 60,
    embedder: Any | None = None,
    model_name: str | None = None,
    use_dense: bool = True,
    top_candidates: int = TOP_CANDIDATES,
    reranker: Any | None = None,
    use_reranker: bool = True,
    glossary_cap: int = GLOSSARY_CAP,
) -> dict[str, Any]:
    """Run dual-query BM25 + dense retrieval, RRF fusion and optional reranking.

    Query 1 is the original query with basic glossary expansion (weight 1.0).
    Query 2 is the canonical English bridge query built from concept cards and
    glossary terms (weight 0.35). Each query runs through both BM25 and, when
    available, dense retrieval; the two ranked lists per leg are fused with RRF
    before the final BM25+dense RRF fusion. The best 25 candidates are kept for
    the optional offline cross-encoder reranker, then the final k results are
    capped per page for diversity. Degrades explicitly to BM25 and to plain RRF
    when the reranker dependencies/model are unavailable.
    """
    cleaned = (query or "").strip()
    if not cleaned:
        raise ValueError("query must not be empty")
    search_query = normalize_search_query(cleaned)
    meta = _kb_meta(conn)
    expansion = expand_query(search_query)
    bridge = canonical_query_bridge(search_query)
    bridge_terms = [str(term) for term in (bridge.get("bridge_terms") or []) if str(term).strip()]
    bridge_query = " ".join(bridge_terms)
    pool_size = max(int(candidate_limit), int(top_candidates))

    bm25_original = fts_search(conn, search_query, limit=pool_size, source=source)
    bm25_bridge_rows: list[dict[str, Any]] = []
    if bridge_terms:
        bridge_match, bridge_match_terms = build_bridge_fts_query(bridge_terms)
        bm25_bridge_rows = _fts_search_match(
            conn,
            bridge_match,
            bridge_match_terms,
            limit=pool_size,
            source=source,
            query=search_query,
        )
        bm25_rows = _rrf_merge_lists(
            bm25_original,
            bm25_bridge_rows,
            primary_weight=ORIGINAL_WEIGHT,
            secondary_weight=BRIDGE_WEIGHT,
            k=rrf_k,
            top_k=pool_size,
        )
    else:
        bm25_rows = bm25_original

    dense_query = dense_query_text(expansion, search_query)
    dense_rows: list[dict[str, Any]] = []
    dense_bridge_rows: list[dict[str, Any]] = []
    dense_error: str | None = None
    model = model_name or (meta.get("embedding_model") or None) or resolve_model_name()
    include_version_docs = _mentions_version_topic(search_query)
    if use_dense:
        try:
            dense_limit = pool_size if include_version_docs else pool_size * 2
            # Run the canonical bridge query first and the original expanded query
            # last, so diagnostics (and test fakes) observe the original query.
            if bridge_terms:
                raw_bridge = dense_search(
                    paths,
                    bridge_query,
                    limit=dense_limit,
                    source=source,
                    embedder=embedder,
                    model_name=model,
                )
                if not include_version_docs:
                    raw_bridge = [
                        row for row in raw_bridge if not _is_version_page_title(row.get("title"))
                    ][:pool_size]
                else:
                    raw_bridge = [
                        row
                        for row in raw_bridge
                        if version_page_allowed(
                            row.get("title"), search_query, include_version_docs=True
                        )
                    ][:pool_size]
                dense_bridge_rows = raw_bridge
            raw_original = dense_search(
                paths,
                dense_query,
                limit=dense_limit,
                source=source,
                embedder=embedder,
                model_name=model,
            )
            if not include_version_docs:
                raw_original = [
                    row for row in raw_original if not _is_version_page_title(row.get("title"))
                ][:pool_size]
            else:
                raw_original = [
                    row
                    for row in raw_original
                    if version_page_allowed(
                        row.get("title"), search_query, include_version_docs=True
                    )
                ][:pool_size]
            dense_rows = _rrf_merge_lists(
                raw_original,
                dense_bridge_rows,
                primary_weight=ORIGINAL_WEIGHT,
                secondary_weight=BRIDGE_WEIGHT,
                k=rrf_k,
                top_k=pool_size,
            )
        except (EmbeddingUnavailable, VectorStoreUnavailable, ValueError, OSError) as exc:
            dense_error = f"{type(exc).__name__}: {exc}"
            dense_rows = []
        except Exception as exc:  # noqa: BLE001 - onnxruntime/lancedb runtime failures
            dense_error = f"{type(exc).__name__}: {exc}"
            dense_rows = []

    # Rerank/diversify: fuse the full candidate pool (top 25 by default), hydrate
    # citation fields, optionally re-score with the cross-encoder, then cap
    # repeated chunks per page in the final top-k so a single verbose page cannot
    # occupy all slots.
    candidates = rrf_fuse(
        {"bm25": bm25_rows, "dense": dense_rows}, k=rrf_k, top_k=max(pool_size, k * 4)
    )
    # Dense rows come from the LanceDB projection, which does not store every
    # citation field (e.g. attribution). Hydrate missing fields from the SQLite
    # chunks table so hybrid-only results remain fully citable and the reranker
    # gets complete title/section/text values.
    missing_ids = sorted(
        {
            str(entry.get("chunk_id"))
            for entry in candidates
            if entry.get("chunk_id") and not entry.get("attribution")
        }
    )
    if missing_ids:
        placeholders = ",".join("?" for _ in missing_ids)
        metadata = {
            str(row["chunk_id"]): row
            for row in conn.execute(
                "SELECT c.chunk_id, c.doc_id, d.title, d.source, d.url, d.license, "
                "d.attribution, c.section, c.text "
                "FROM chunks c JOIN documents d ON d.doc_id = c.doc_id "
                f"WHERE c.chunk_id IN ({placeholders})",
                missing_ids,
            ).fetchall()
        }
        for entry in candidates:
            row = metadata.get(str(entry.get("chunk_id")))
            if row is None:
                continue
            for field in (
                "doc_id",
                "title",
                "source",
                "url",
                "license",
                "attribution",
                "section",
                "text",
            ):
                if field not in entry or (field != "section" and not entry.get(field)):
                    entry[field] = row[field]

    diversity_cap = 2
    reranker_used = False
    reranker_model: str | None = None
    reranker_error: str | None = None
    reranker_query: str | None = None
    rerank_candidates = 0
    reranker_obj: Any | None = reranker
    if reranker_obj is None and use_reranker and candidates:
        try:
            reranker_obj = _get_reranker(paths)
        except Exception as exc:  # noqa: BLE001 - optional model/deps must never break search
            reranker_error = f"{type(exc).__name__}: {exc}"
    if reranker_obj is not None and use_reranker and candidates:
        try:
            from exile_mentor.knowledge.reranker import (
                build_reranker_query,
                format_passage_for_reranker,
            )

            documents = [
                format_passage_for_reranker(entry.get("title"), entry.get("section"), entry.get("text"))
                for entry in candidates
            ]
            reranker_query = build_reranker_query(cleaned, bridge_terms)
            scores = list(reranker_obj.score(reranker_query, documents))
            candidates = _fuse_reranker_scores(candidates, scores)
            reranker_used = True
            reranker_model = (
                getattr(reranker_obj, "model_name", None)
                or getattr(reranker_obj, "name", None)
                or "custom"
            )
            rerank_candidates = len(candidates)
        except Exception as exc:  # noqa: BLE001 - onnxruntime/tokenizers/runtime failures
            reranker_error = f"{type(exc).__name__}: {exc}"
            reranker_used = False
            reranker_model = None
            reranker_query = None
            rerank_candidates = 0
    if not reranker_used:
        for entry in candidates:
            entry["rerank_score"] = None

    # Glossary/concept documents are useful terminology anchors, but only one may
    # survive into the final list; the broad EN-TR terminology page is also
    # down-weighted so detailed Wiki mechanics passages keep their slots.
    candidates = _apply_glossary_policy(candidates, glossary_cap=glossary_cap)
    fused = _diversify_fused(candidates, k=k, cap=diversity_cap)
    mode = "hybrid" if dense_rows else "lexical_only"
    notes = [
        "Results are evidence passages with citations, not asserted facts.",
        "poe2wiki passages are CC BY-NC-SA 3.0; glossary passages are MIT (ExileMentor).",
        "Evidence passages are quoted in their source language (English PoE2 Wiki / bilingual glossary); translate or summarise them in the user's language and keep citations.",
    ]
    if dense_error:
        notes.append("Dense retrieval was unavailable for this query; results are BM25-only (degraded mode).")
    if use_reranker and reranker_error:
        notes.append(
            "Cross-encoder reranker was unavailable for this query; results keep the RRF ordering (degraded rerank)."
        )
    return {
        "query": cleaned,
        "expansion": expansion,
        "bridge": bridge,
        "retrieval": {
            "mode": mode,
            "embedding_model": model if dense_rows else None,
            "dense_error": dense_error,
            "bm25_candidates": len(bm25_rows),
            "dense_candidates": len(dense_rows),
            "dense_query_expanded": dense_query != search_query,
            "dual_query": {
                "enabled": bool(bridge_terms),
                "original_weight": ORIGINAL_WEIGHT,
                "bridge_weight": BRIDGE_WEIGHT,
                "bridge_terms": bridge_terms,
                "bridge_query": bridge_query,
                "bm25_original_candidates": len(bm25_original),
                "bm25_bridge_candidates": len(bm25_bridge_rows),
                "dense_bridge_candidates": len(dense_bridge_rows),
            },
            "candidate_limit": pool_size,
            "candidate_k": pool_size,
            "top_candidates": max(int(top_candidates), k),
            "rrf_k": rrf_k,
            "reranker_used": reranker_used,
            "reranker_model": reranker_model,
            "reranker_error": reranker_error,
            "reranker_query": reranker_query,
            "rerank_candidates": rerank_candidates,
            "rerank_score_weight": RERANK_SCORE_WEIGHT,
            "rrf_norm_weight": RRF_NORM_WEIGHT,
            "glossary_cap": max(0, int(glossary_cap)),
            "terminology_weight": TERMINOLOGY_WEIGHT,
            "diversity_cap_per_title": diversity_cap,
            "source_filter": source,
        },
        "results": fused,
        "notes": notes,
    }
