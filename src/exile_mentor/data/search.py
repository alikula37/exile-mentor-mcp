"""Unified search across structured game-data entities (FTS5 + TR->EN query expansion)."""

from __future__ import annotations

import re
import sqlite3
from typing import Any

from exile_mentor.knowledge.glossary import expand_query, fold, glossary_lookup

SEARCH_KINDS = ("auto", "all", "base_item", "unique", "gem", "keyword", "item_class", "mod")
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "of",
    "on", "or", "that", "the", "this", "to", "with", "ve", "ile", "bir", "bu", "da", "de",
    "mi", "ne", "icin", "gibi", "ama", "ya", "veya", "nedir", "nasil", "hangi",
}
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def _search_terms(query: str, english_terms: list[str]) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()

    def add(term: str) -> None:
        cleaned = " ".join(term.split()).strip()
        key = cleaned.casefold()
        if not cleaned or key in seen:
            return
        tokens = _TOKEN_RE.findall(cleaned)
        if not tokens:
            return
        if len(tokens) == 1 and (len(tokens[0]) < 2 or tokens[0].casefold() in _STOPWORDS):
            return
        seen.add(key)
        terms.append(cleaned)

    for token in _TOKEN_RE.findall(query or ""):
        if token.casefold() not in _STOPWORDS and len(token) >= 2:
            add(token)
    for english in english_terms:
        add(english)
        for token in _TOKEN_RE.findall(english):
            if token.casefold() not in _STOPWORDS and len(token) >= 2:
                add(token)
    return terms


def search_game_data(
    conn: sqlite3.Connection,
    query: str,
    *,
    kind: str = "auto",
    limit: int = 10,
    expand: bool = True,
) -> dict[str, Any]:
    """Search base items, uniques, gems, keywords, item classes and mods.

    Turkish queries are expanded to English with the bundled glossary before the
    FTS5 query is built. Results carry a ``lookup`` hint for :func:`get_entry`.
    """
    cleaned = (query or "").strip()
    if not cleaned:
        raise ValueError("query must not be empty")
    kind_key = (kind or "auto").strip().lower()
    if kind_key not in SEARCH_KINDS:
        raise ValueError(f"Unknown kind {kind!r}. Expected one of: {', '.join(SEARCH_KINDS)}.")
    if not (1 <= limit <= 50):
        raise ValueError("limit must be between 1 and 50.")

    expansion = (
        expand_query(cleaned)
        if expand
        else {"original": cleaned, "english_terms": [], "matches": []}
    )
    terms = _search_terms(cleaned, expansion["english_terms"])
    if not terms:
        return {
            "query": cleaned,
            "kind": kind_key,
            "expansion": expansion,
            "glossary_matches": [],
            "count": 0,
            "results": [],
            "notes": ["No searchable terms were extracted from the query."],
        }
    match = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
    sql = (
        "SELECT entity_key, kind, title, alt_names, body, "
        "       bm25(entity_fts, 0.0, 0.0, 10.0, 4.0, 1.0) AS bm25_score, "
        "       snippet(entity_fts, -1, '[', ']', ' … ', 16) AS snippet "
        "FROM entity_fts WHERE entity_fts MATCH ?"
    )
    params: list[Any] = [match]
    if kind_key not in ("auto", "all"):
        sql += " AND kind = ?"
        params.append(kind_key)
    sql += " ORDER BY bm25_score LIMIT ?"
    params.append(int(limit) * 4)
    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        rows = []

    folded_query = fold(cleaned)
    folded_terms = [fold(term) for term in [cleaned, *expansion["english_terms"]] if term.strip()]
    ranked: list[dict[str, Any]] = []
    for row in rows:
        title_folded = fold(row["title"] or "")
        boost = 0.0
        if title_folded == folded_query:
            boost += 50.0
        elif any(title_folded == term for term in folded_terms):
            boost += 30.0
        elif any(term and term in title_folded for term in folded_terms):
            boost += 8.0
        bm25_score = float(row["bm25_score"] or 0.0)
        score = -bm25_score + boost
        entity_key = row["entity_key"]
        entity_id = entity_key.split(":", 1)[1] if ":" in entity_key else entity_key
        ranked.append(
            {
                "entity_key": entity_key,
                "kind": row["kind"],
                "id": entity_id,
                "title": row["title"],
                "snippet": row["snippet"],
                "bm25_score": round(bm25_score, 4),
                "rank_score": round(score, 4),
                "lookup": {"tool": "get_entry", "query": entity_id, "kind": row["kind"]},
            }
        )
    ranked.sort(key=lambda item: (-item["rank_score"], item["kind"], item["title"] or "", item["entity_key"]))
    results = ranked[: int(limit)]

    glossary_matches = glossary_lookup(cleaned)[:6] if expand else []
    return {
        "query": cleaned,
        "kind": kind_key,
        "expansion": expansion,
        "glossary_matches": glossary_matches,
        "count": len(results),
        "results": results,
        "notes": [
            "Ranking combines SQLite FTS5 BM25 over entity names/bodies with exact-title boosts after glossary expansion.",
            "Each result carries a `lookup` hint: call get_entry with that query and kind for full fields.",
            "Use search_knowledge for mechanics prose; this tool only searches structured game-data entities.",
        ],
    }
