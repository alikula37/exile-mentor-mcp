"""Knowledge corpus: PoE2 Wiki pages + curated glossary documents -> chunks + FTS5 + vectors.

Two separate tiers are stored in ``knowledge.sqlite``:

* ``source='poe2wiki'`` — mechanics and patch-notes prose from the community
  PoE2 Wiki (CC BY-NC-SA 3.0, attributed, non-commercial).
* ``source='glossary'`` — ExileMentor's own bilingual concept cards and
  terminology list (MIT), built from the bundled data files.

The database is separate from the game-data kernel (``exile_mentor.sqlite``) so
that facts and prose keep different licenses and rebuild cadences.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sqlite3
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from exile_mentor.config import Paths
from exile_mentor.knowledge.embedder import (
    EmbeddingUnavailable,
    load_embedder,
    missing_rag_dependencies,
    resolve_model_name,
)
from exile_mentor.knowledge.glossary import fold, get_glossary
from exile_mentor.knowledge.vector_store import VectorStore, vector_dependencies_available
from exile_mentor.knowledge.wiki_catalog import CORE_WIKI_PAGES

WIKI_API_URL = "https://www.poe2wiki.net/api.php"
WIKI_BASE_URL = "https://www.poe2wiki.net/wiki/"
WIKI_LICENSE = "CC BY-NC-SA 3.0"
WIKI_ATTRIBUTION = "PoE2 Wiki (poe2wiki.net) contributors"
USER_AGENT = "exile-mentor-mcp/0.1 (+https://github.com/alikula37/exile-mentor-mcp)"
KB_SCHEMA_VERSION = 2
#: Curated mechanics + patch-notes pages (boss/encounter pages are catalogued separately).
WIKI_PAGES: tuple[str, ...] = CORE_WIKI_PAGES
#: Bundled wikitext snapshot used for offline builds (``build-knowledge --offline``).
WIKI_SNAPSHOT_PATH = Path(__file__).resolve().parent / "data" / "wiki_snapshot.json"

KB_SCHEMA_SQL = """
CREATE TABLE meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE documents (
    doc_id              TEXT PRIMARY KEY,
    source              TEXT NOT NULL,
    title               TEXT NOT NULL,
    url                 TEXT,
    license             TEXT NOT NULL,
    attribution         TEXT NOT NULL,
    revision_id         TEXT,
    revision_timestamp  TEXT,
    fetched_at          TEXT NOT NULL,
    content_sha256      TEXT NOT NULL,
    chunk_count         INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE chunks (
    chunk_id    TEXT PRIMARY KEY,
    doc_id      TEXT NOT NULL,
    ord         INTEGER NOT NULL,
    section     TEXT NOT NULL DEFAULT '',
    text        TEXT NOT NULL,
    char_len    INTEGER NOT NULL
);
CREATE INDEX idx_chunks_doc ON chunks(doc_id);

CREATE VIRTUAL TABLE chunks_fts USING fts5(
    chunk_id UNINDEXED,
    title,
    section,
    text,
    tokenize = 'unicode61 remove_diacritics 2'
);

CREATE TABLE bosses (
    id                    TEXT PRIMARY KEY,
    name                  TEXT NOT NULL,
    page_title            TEXT NOT NULL,
    doc_id                TEXT,
    entity_type           TEXT NOT NULL DEFAULT '',
    act                   TEXT,
    region                TEXT,
    encounter             TEXT,
    locations             TEXT NOT NULL DEFAULT '[]',
    damage_types          TEXT NOT NULL DEFAULT '[]',
    resistances           TEXT NOT NULL DEFAULT '[]',
    enemy_types           TEXT NOT NULL DEFAULT '[]',
    modifiers             TEXT NOT NULL DEFAULT '[]',
    abilities             TEXT NOT NULL DEFAULT '[]',
    phases                TEXT NOT NULL DEFAULT '[]',
    recommended_preparation TEXT NOT NULL DEFAULT '[]',
    drops                 TEXT NOT NULL DEFAULT '[]',
    tables                TEXT NOT NULL DEFAULT '[]',
    summary               TEXT NOT NULL DEFAULT '',
    categories            TEXT NOT NULL DEFAULT '[]',
    fields_raw            TEXT NOT NULL DEFAULT '{}',
    is_final_act_boss     INTEGER NOT NULL DEFAULT 0,
    source_url            TEXT,
    revision_id           TEXT,
    revision_timestamp    TEXT,
    extraction            TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX idx_bosses_entity_type ON bosses(entity_type);

CREATE VIRTUAL TABLE bosses_fts USING fts5(
    id UNINDEXED,
    name,
    entity_type,
    act,
    region,
    locations,
    damage_types,
    enemy_types,
    summary,
    tokenize = 'unicode61 remove_diacritics 2'
);
"""


@dataclass(frozen=True)
class Document:
    doc_id: str
    source: str
    title: str
    url: str | None
    license: str
    attribution: str
    revision_id: str | None
    revision_timestamp: str | None
    fetched_at: str
    content_sha256: str
    text: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    ord: int
    section: str
    text: str
    search_text: str = ""


@dataclass(frozen=True)
class KnowledgeSummary:
    kb_path: Path
    built_at: str
    duration_s: float
    kb_bytes: int
    documents: int
    chunks: int
    wiki_documents: int
    glossary_documents: int
    vectors: int
    embedding_model: str | None
    embedding_error: str | None
    mode: str  # "hybrid" or "lexical_only"
    bosses: int = 0

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["kb_path"] = str(self.kb_path)
        return payload


# --------------------------------------------------------------------------- wikitext cleaning


_WIKITABLE_MAX_ROWS = 40
_TABLE_ARROWS = ("↕", "↔", "↓", "↑", "⇑", "⇓")


def _table_cell(text: str) -> str:
    value = " ".join(str(text or "").split())
    return value.replace("|", "\\|")


def _table_to_markdown(block_lines: Sequence[str]) -> str:
    """Convert one wikitext table into a small Markdown table (or drop layout tables)."""
    from exile_mentor.knowledge.bosses import parse_wikitable

    raw = "\n".join(block_lines)
    parsed = parse_wikitable(raw)
    headers = [_table_cell(h) for h in (parsed.get("headers") or [])]
    rows = [[_table_cell(c) for c in row] for row in (parsed.get("rows") or [])]
    nonempty_headers = [h for h in headers if h]
    if len(nonempty_headers) < 2 or not rows:
        return ""
    sample_cells = [*headers, *[cell for row in rows[:10] for cell in row]]
    nonzero = [c for c in sample_cells if c]
    if not nonzero:
        return ""
    arrowish = sum(
        1
        for c in nonzero
        if all(ch.isspace() or ch in _TABLE_ARROWS or ch in "|-" for ch in c)
    )
    if arrowish / len(nonzero) > 0.15:
        return ""
    width = max([len(headers), *[len(row) for row in rows]])
    headers = headers + [""] * (width - len(headers))
    truncated = len(rows) > _WIKITABLE_MAX_ROWS
    rows = rows[:_WIKITABLE_MAX_ROWS]
    out = ["", "Table:", "| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * width) + " |"]
    for row in rows:
        padded = (row + [""] * width)[:width]
        if any(cell for cell in padded):
            out.append("| " + " | ".join(padded) + " |")
    if truncated:
        out.append("| " + " | ".join(["... more rows in source table"] + [""] * (width - 1)) + " |")
    out.append("")
    return "\n".join(out)


def _replace_wikitables(raw: str) -> str:
    """Replace each balanced ``{| ... |}`` block with Markdown (or nothing)."""
    lines = raw.split("\n")
    out: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.lstrip().startswith("{|"):
            depth = 0
            block: list[str] = []
            while index < len(lines):
                current = lines[index]
                if current.lstrip().startswith("{|"):
                    depth += 1
                elif current.lstrip().startswith("|}"):
                    depth -= 1
                block.append(current)
                index += 1
                if depth <= 0:
                    break
            markdown = _table_to_markdown(block)
            if markdown:
                out.append(markdown)
            continue
        out.append(line)
        index += 1
    return "\n".join(out)


def _strip_nested(text: str, pattern: str) -> str:
    compiled = re.compile(pattern, re.DOTALL)
    previous = None
    while previous != text:
        previous = text
        text = compiled.sub("", text)
    return text


def clean_wikitext(raw: str) -> str:
    """Convert MediaWiki wikitext into readable plain text with ``## `` headings."""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"<ref[^>/]*/>", "", text, flags=re.IGNORECASE)
    text = re.sub(r"<ref.*?</ref>", "", text, flags=re.DOTALL | re.IGNORECASE)
    text = _replace_wikitables(text)
    text = _strip_nested(text, r"\{\{[^{}]*\}\}")
    text = re.sub(r"\[\[(?:File|Image|Category|Media)\s*:[^\]]*\]\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://[^\s\]]+\s+([^\]]+)\]", r"\1", text)
    text = re.sub(r"\[https?://[^\]]+\]", "", text)
    text = text.replace("'''", "").replace("''", "")
    text = re.sub(r"__(?:TOC|NOTOC|NOEDITSECTION|FORCETOC)__", "", text, flags=re.IGNORECASE)

    lines: list[str] = []
    for line in text.split("\n"):
        heading = re.match(r"^\s*(={2,6})\s*(.*?)\s*\1\s*$", line)
        if heading:
            lines.append("")
            lines.append(f"## {heading.group(2).strip()}")
            continue
        bullet = re.match(r"^\s*[*#:;]+\s*(.*)$", line)
        if bullet:
            if bullet.group(1).strip():
                lines.append(f"- {bullet.group(1).strip()}")
            continue
        lines.append(line)
    text = "\n".join(lines)

    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\u00a0", " ")
    cleaned_lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    text = "\n".join(cleaned_lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# --------------------------------------------------------------------------- chunking


def _split_units(body: str, max_chars: int) -> list[str]:
    units: list[str] = []
    for paragraph in re.split(r"\n+", body):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if paragraph.startswith("- "):
            candidates = [paragraph]
        else:
            candidates = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", paragraph) if s.strip()]
        for candidate in candidates:
            if len(candidate) <= max_chars:
                units.append(candidate)
            else:
                words = candidate.split()
                piece: list[str] = []
                size = 0
                for word in words:
                    if size + len(word) + 1 > max_chars and piece:
                        units.append(" ".join(piece))
                        piece, size = [], 0
                    piece.append(word)
                    size += len(word) + 1
                if piece:
                    units.append(" ".join(piece))
    return units


def chunk_text(
    text: str, *, max_chars: int = 900, overlap_chars: int = 180
) -> list[tuple[str, str]]:
    """Split cleaned text into ``(section, chunk_text)`` pairs."""
    sections: list[tuple[str, str]] = []
    current_section = ""
    buffer_lines: list[str] = []

    def flush_section() -> None:
        nonlocal buffer_lines
        body = "\n".join(buffer_lines).strip()
        if body:
            sections.append((current_section, body))
        buffer_lines = []

    for line in text.split("\n"):
        if line.startswith("## "):
            flush_section()
            current_section = line[3:].strip()
        else:
            buffer_lines.append(line)
    flush_section()

    chunks: list[tuple[str, str]] = []
    for section, body in sections:
        units = _split_units(body, max_chars)
        if not units:
            continue
        buffer: list[str] = []
        size = 0
        for unit in units:
            added = len(unit) + (1 if buffer else 0)
            if buffer and size + added > max_chars:
                chunks.append((section, " ".join(buffer)))
                overlap: list[str] = []
                overlap_size = 0
                for previous_unit in reversed(buffer):
                    extra = len(previous_unit) + (1 if overlap else 0)
                    if overlap_size + extra > overlap_chars:
                        break
                    overlap.insert(0, previous_unit)
                    overlap_size += extra
                if len(overlap) == len(buffer):
                    overlap = overlap[-1:] if len(buffer) > 1 else []
                buffer = list(overlap)
                size = sum(len(item) for item in buffer) + max(0, len(buffer) - 1)
            buffer.append(unit)
            size += len(unit) + (1 if len(buffer) > 1 else 0)
        if buffer:
            chunks.append((section, " ".join(buffer)))
    return chunks


# --------------------------------------------------------------------------- wiki fetching


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def wiki_page_url(title: str) -> str:
    return WIKI_BASE_URL + quote(title.replace(" ", "_"))


def _wiki_client(client: httpx.Client | None) -> tuple[httpx.Client, bool]:
    if client is not None:
        return client, False
    return (
        httpx.Client(
            timeout=httpx.Timeout(60.0, connect=30.0),
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        ),
        True,
    )


def _wiki_documents_from_raw(
    raw_pages: Sequence[dict[str, Any]], *, fetched_at: str | None = None
) -> list[Document]:
    timestamp = fetched_at or _now()
    documents: list[Document] = []
    for page in raw_pages:
        title = str(page.get("title") or "")
        raw_text = str(page.get("raw") or "")
        cleaned = clean_wikitext(raw_text)
        if not title or len(cleaned) < 80:
            continue
        documents.append(
            Document(
                doc_id=f"poe2wiki:{page.get('pageid', title)}",
                source="poe2wiki",
                title=title,
                url=wiki_page_url(title),
                license=WIKI_LICENSE,
                attribution=WIKI_ATTRIBUTION,
                revision_id=str(page.get("revid") or ""),
                revision_timestamp=str(page.get("timestamp") or ""),
                fetched_at=timestamp,
                content_sha256=_sha256(cleaned),
                text=cleaned,
            )
        )
    return documents


def fetch_wiki_raw_pages(
    titles: Sequence[str] = WIKI_PAGES,
    *,
    client: httpx.Client | None = None,
    raw_cache_dir: Path | None = None,
    progress: Callable[[str], None] | None = None,
    batch_size: int = 20,
    request_delay: float = 0.0,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Fetch raw wikitext + categories for ``titles`` (used by corpus and snapshot builds)."""
    import time as _time

    notify = progress or (lambda _msg: None)
    http, own = _wiki_client(client)
    raw_pages: list[dict[str, Any]] = []
    missing: list[str] = []
    try:
        for start in range(0, len(titles), batch_size):
            if request_delay > 0 and start > 0:
                _time.sleep(request_delay)
            batch = list(titles[start : start + batch_size])
            notify(f"fetching wiki pages {start + 1}-{start + len(batch)} of {len(titles)}")
            from exile_mentor.knowledge.wiki_catalog import wiki_api_get

            response = wiki_api_get(
                http,
                WIKI_API_URL,
                params={
                    "action": "query",
                    "prop": "revisions|categories",
                    "cllimit": "max",
                    "rvprop": "content|timestamp|ids",
                    "rvslots": "main",
                    "titles": "|".join(batch),
                    "redirects": "1",
                    "format": "json",
                    "formatversion": "2",
                },
            )
            payload = response.json()
            pages = payload.get("query", {}).get("pages", [])
            returned_titles: set[str] = set()
            for page in pages:
                title = page.get("title") or ""
                if "missing" in page or not page.get("revisions"):
                    missing.append(title)
                    continue
                returned_titles.add(title)
                revision = page["revisions"][0]
                raw_text = revision.get("slots", {}).get("main", {}).get("content", "")
                categories = [
                    str(item.get("title") or "")
                    for item in (page.get("categories") or [])
                    if item.get("title")
                ]
                record = {
                    "pageid": page.get("pageid"),
                    "title": title,
                    "revid": revision.get("revid"),
                    "timestamp": revision.get("timestamp"),
                    "raw": raw_text,
                    "categories": categories,
                }
                # Keep short/stub pages in the snapshot (they still identify bosses/encounters
                # and redirects); corpus documents are filtered by cleaned-length later.
                if raw_cache_dir is not None:
                    raw_cache_dir.mkdir(parents=True, exist_ok=True)
                    cache_file = raw_cache_dir / f"{page.get('pageid', 'unknown')}.json"
                    cache_file.write_text(
                        json.dumps(
                            {
                                "pageid": record["pageid"],
                                "title": record["title"],
                                "revid": record["revid"],
                                "timestamp": record["timestamp"],
                                "raw": raw_text,
                                "categories": categories,
                            },
                            ensure_ascii=False,
                        ),
                        encoding="utf-8",
                    )
                raw_pages.append(record)
            missing.extend(t for t in batch if t not in returned_titles and t not in missing)
    finally:
        if own:
            http.close()
    return raw_pages, missing


def fetch_wiki_pages(
    titles: Sequence[str] = WIKI_PAGES,
    *,
    client: httpx.Client | None = None,
    raw_cache_dir: Path | None = None,
    progress: Callable[[str], None] | None = None,
    batch_size: int = 20,
) -> tuple[list[Document], list[str]]:
    """Fetch raw wikitext for ``titles`` and return cleaned documents + missing titles."""
    fetched_at = _now()
    raw_pages, missing = fetch_wiki_raw_pages(
        titles,
        client=client,
        raw_cache_dir=raw_cache_dir,
        progress=progress,
        batch_size=batch_size,
    )
    return _wiki_documents_from_raw(raw_pages, fetched_at=fetched_at), missing


def build_wiki_snapshot(
    raw_pages: Sequence[dict[str, Any]],
    *,
    missing: Sequence[str] = (),
    catalog: dict[str, Any] | None = None,
    captured_at: str | None = None,
) -> dict[str, Any]:
    """Build the JSON snapshot stored in ``knowledge/data/wiki_snapshot.json``."""
    pages = []
    for page in sorted(raw_pages, key=lambda item: str(item.get("title") or "")):
        pages.append(
            {
                "pageid": page.get("pageid"),
                "title": page.get("title"),
                "revid": page.get("revid"),
                "timestamp": page.get("timestamp"),
                "raw": page.get("raw"),
                "categories": list(page.get("categories") or []),
            }
        )
    payload: dict[str, Any] = {
        "schema": 2,
        "source": WIKI_BASE_URL,
        "license": WIKI_LICENSE,
        "attribution": WIKI_ATTRIBUTION,
        "captured_at": captured_at or _now(),
        "pages": pages,
        "missing_pages": sorted(set(missing)),
    }
    if catalog is not None:
        payload["catalog"] = catalog
    return payload


def write_wiki_snapshot(snapshot: dict[str, Any], path: Path | None = None) -> Path:
    target = path or WIKI_SNAPSHOT_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
        newline="\n",
    )
    return target


def load_wiki_snapshot(path: Path | None = None) -> list[Document]:
    """Load the bundled PoE2 Wiki wikitext snapshot as cleaned documents (no network).

    The snapshot has the same shape as the raw cache written by :func:`fetch_wiki_pages`
    and is refreshed with ``fetch-wiki`` / a live ``build-knowledge`` run followed by
    regenerating ``knowledge/data/wiki_snapshot.json``.
    """
    snapshot_path = path or WIKI_SNAPSHOT_PATH
    payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    captured_at = str(payload.get("captured_at") or _now())
    documents: list[Document] = []
    for page in payload.get("pages", []):
        title = str(page.get("title") or "")
        raw_text = str(page.get("raw") or "")
        if not title or not raw_text:
            continue
        cleaned = clean_wikitext(raw_text)
        if len(cleaned) < 80:
            continue
        documents.append(
            Document(
                doc_id=f"poe2wiki:{page.get('pageid', title)}",
                source="poe2wiki",
                title=title,
                url=wiki_page_url(title),
                license=WIKI_LICENSE,
                attribution=WIKI_ATTRIBUTION,
                revision_id=str(page.get("revid") or ""),
                revision_timestamp=str(page.get("timestamp") or ""),
                fetched_at=captured_at,
                content_sha256=_sha256(cleaned),
                text=cleaned,
            )
        )
    return documents


def glossary_documents() -> list[Document]:
    """Build MIT-licensed glossary/concept documents from the bundled data files."""
    glossary = get_glossary()
    fetched_at = _now()
    docs: list[Document] = []
    for concept in glossary.concepts:
        lines = [
            f"{concept.en} ({concept.tr})",
            f"English: {concept.summary_en}",
            f"Turkish: {concept.summary_tr}",
            f"Also written as: {', '.join(concept.aliases)}",
            f"Tags: {', '.join(concept.tags)}",
        ]
        if concept.keyword_ids:
            lines.append(f"RePoE keyword ids: {', '.join(concept.keyword_ids)}")
        text = "\n".join(lines)
        docs.append(
            Document(
                doc_id=f"glossary:concept:{concept.id}",
                source="glossary",
                title=f"{concept.en} / {concept.tr}",
                url="https://github.com/alikula37/exile-mentor-mcp/blob/main/src/exile_mentor/knowledge/data/concepts.yaml",
                license="MIT",
                attribution="ExileMentor curated concept cards",
                revision_id=None,
                revision_timestamp=None,
                fetched_at=fetched_at,
                content_sha256=_sha256(text),
                text=text,
            )
        )
    term_lines = ["Path of Exile 2 English-Turkish terminology glossary (EN = TR [category]).", ""]
    for term in glossary.terms:
        if term.category == "esya-sinifi":
            continue
        note = f" ({term.note})" if term.note else ""
        term_lines.append(f"{term.en} = {term.tr} [{term.category}]{note}.")
    list_text = "\n".join(term_lines)
    docs.append(
        Document(
            doc_id="glossary:terms",
            source="glossary",
            title="Path of Exile 2 EN-TR terminology",
            url="https://github.com/alikula37/exile-mentor-mcp/blob/main/src/exile_mentor/knowledge/data/tr_en_glossary.tsv",
            license="MIT",
            attribution="ExileMentor; base terms from poe2-turkce-yama contributors (MIT)",
            revision_id=None,
            revision_timestamp=None,
            fetched_at=fetched_at,
            content_sha256=_sha256(list_text),
            text=list_text,
        )
    )
    return docs


def contextual_chunk_text(
    title: str,
    section: str,
    text: str,
    *,
    tr_title: str | None = None,
) -> str:
    """Build the searchable/indexed text for a chunk without touching raw quotes.

    The raw ``chunks.text`` stays exactly as extracted; FTS5 and dense embeddings
    receive this context header so child paragraphs carry their page, optional
    Turkish concept title and section into lexical/vector matching.
    """
    clean_title = str(title or "").strip()
    clean_section = str(section or "").strip()
    tr_suffix = f" / {tr_title.strip()}" if tr_title and tr_title.strip() else ""
    return f"[Page: {clean_title}{tr_suffix} | Section: {clean_section}]\n{text}"


def _concept_turkish_titles() -> dict[str, str]:
    """Map folded concept-card English titles to their Turkish display names."""
    return {
        fold(concept.en).strip(): concept.tr
        for concept in get_glossary().concepts
        if concept.en and concept.tr
    }


def fts_chunk_text(search_text: str, raw_text: str) -> str:
    """Text indexed by FTS5: keep contextual headers and prose, drop Markdown table rows."""
    value = search_text or raw_text
    lines = [
        line
        for line in value.splitlines()
        if line.strip() != "Table:"
        and not line.startswith("| ")
        and not line.startswith("| ---")
    ]
    return "\n".join(lines).strip()


def chunk_documents(documents: Sequence[Document]) -> list[Chunk]:
    concept_titles = _concept_turkish_titles()
    chunks: list[Chunk] = []
    for doc in documents:
        tr_title = concept_titles.get(fold(doc.title).strip())
        pieces = chunk_text(doc.text)
        if not pieces and doc.text.strip():
            pieces = [("", doc.text.strip())]
        for ord_, (section, text) in enumerate(pieces):
            chunks.append(
                Chunk(
                    chunk_id=f"{doc.doc_id}#{ord_:03d}",
                    doc_id=doc.doc_id,
                    ord=ord_,
                    section=section,
                    text=text,
                    search_text=contextual_chunk_text(
                        doc.title, section, text, tr_title=tr_title
                    ),
                )
            )
    return chunks


# --------------------------------------------------------------------------- build


def build_knowledge(
    paths: Paths,
    *,
    client: httpx.Client | None = None,
    progress: Callable[[str], None] | None = None,
    titles: Sequence[str] | None = None,
    embed: bool = True,
    model_name: str | None = None,
    fetch_wiki: bool = True,
    offline: bool = False,
    snapshot_path: Path | None = None,
    embedder: Any | None = None,
) -> KnowledgeSummary:
    """Fetch wiki prose (or load the bundled snapshot), build ``knowledge.sqlite`` and vectors."""
    from exile_mentor.knowledge.bosses import enrich_boss_documents, extract_boss_records
    from exile_mentor.knowledge.wiki_catalog import catalog_titles, discover_boss_encounter_pages

    notify = progress or (lambda _msg: None)
    started = time.perf_counter()

    wiki_docs: list[Document] = []
    missing: list[str] = []
    wiki_source = "none"
    snapshot_sha256 = ""
    boss_records: list[dict[str, Any]] = []
    if fetch_wiki and offline:
        resolved_snapshot = snapshot_path or WIKI_SNAPSHOT_PATH
        wiki_docs = load_wiki_snapshot(resolved_snapshot)
        wiki_source = "bundled_snapshot"
        if resolved_snapshot.exists():
            raw_bytes = resolved_snapshot.read_bytes()
            snapshot_sha256 = hashlib.sha256(raw_bytes).hexdigest()
            snapshot_payload = json.loads(raw_bytes.decode("utf-8"))
            boss_records = extract_boss_records(
                snapshot_payload.get("pages") or [],
                catalog=snapshot_payload.get("catalog") or {},
            )
        notify(f"using bundled wiki snapshot: {len(wiki_docs)} pages")
    elif fetch_wiki:
        wiki_source = "live"
        resolved_titles = list(titles) if titles is not None else list(catalog_titles())
        catalog: dict[str, Any] = {}
        if titles is None:
            try:
                catalog = discover_boss_encounter_pages(client=client)
                resolved_titles = list(
                    dict.fromkeys((*resolved_titles, *(catalog.get("boss_pages") or [])))
                )
                notify(
                    f"discovered {len(catalog.get('boss_pages') or [])} boss/encounter pages "
                    f"from {len(catalog.get('categories') or {})} wiki categories"
                )
            except Exception as exc:  # noqa: BLE001 - discovery is best-effort; core pages still build
                notify(f"boss/encounter catalog discovery failed ({type(exc).__name__}); using core pages")
        fetched_at = _now()
        raw_pages, missing = fetch_wiki_raw_pages(
            resolved_titles, client=client, raw_cache_dir=paths.raw_wiki, progress=notify
        )
        wiki_docs = _wiki_documents_from_raw(raw_pages, fetched_at=fetched_at)
        boss_records = extract_boss_records(raw_pages, catalog=catalog)
    wiki_docs = enrich_boss_documents(wiki_docs, boss_records)
    local_docs = glossary_documents()
    documents = [*wiki_docs, *local_docs]
    if not documents:
        raise RuntimeError("No knowledge documents available to build the corpus.")
    chunks = chunk_documents(documents)

    paths.kb_db.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = paths.kb_db.with_suffix(paths.kb_db.suffix + ".tmp")
    tmp_path.unlink(missing_ok=True)
    built_at = _now()

    embedding_model: str | None = None
    embedding_error: str | None = None
    vector_count = 0

    conn = sqlite3.connect(tmp_path)
    try:
        conn.executescript("PRAGMA journal_mode = OFF; PRAGMA synchronous = OFF;")
        conn.executescript(KB_SCHEMA_SQL)
        cur = conn.cursor()
        docs_by_id = {doc.doc_id: doc for doc in documents}
        chunk_counts: dict[str, int] = {}
        for chunk in chunks:
            chunk_counts[chunk.doc_id] = chunk_counts.get(chunk.doc_id, 0) + 1
        cur.executemany(
            """
            INSERT INTO documents (doc_id, source, title, url, license, attribution, revision_id,
                                   revision_timestamp, fetched_at, content_sha256, chunk_count)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
            [
                (
                    doc.doc_id,
                    doc.source,
                    doc.title,
                    doc.url,
                    doc.license,
                    doc.attribution,
                    doc.revision_id,
                    doc.revision_timestamp,
                    doc.fetched_at,
                    doc.content_sha256,
                    chunk_counts.get(doc.doc_id, 0),
                )
                for doc in documents
            ],
        )
        cur.executemany(
            "INSERT INTO chunks (chunk_id, doc_id, ord, section, text, char_len) VALUES (?,?,?,?,?,?)",
            [
                (chunk.chunk_id, chunk.doc_id, chunk.ord, chunk.section, chunk.text, len(chunk.text))
                for chunk in chunks
            ],
        )
        cur.executemany(
            "INSERT INTO chunks_fts (chunk_id, title, section, text) VALUES (?,?,?,?)",
            [
                (
                    chunk.chunk_id,
                    docs_by_id[chunk.doc_id].title,
                    chunk.section,
                    fts_chunk_text(chunk.search_text or chunk.text, chunk.text),
                )
                for chunk in chunks
            ],
        )

        # Structured boss/encounter records (extracted from wiki wikitext)
        import json as _json

        for record in boss_records:
            cur.execute(
                """
                INSERT OR REPLACE INTO bosses (
                    id, name, page_title, doc_id, entity_type, act, region, encounter, locations,
                    damage_types, resistances, enemy_types, modifiers, abilities, phases,
                    recommended_preparation, drops, tables, summary, categories, fields_raw,
                    is_final_act_boss, source_url, revision_id, revision_timestamp, extraction
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    record["id"],
                    record["name"],
                    record["page_title"],
                    record["doc_id"],
                    record["entity_type"],
                    record["act"],
                    record["region"],
                    record.get("encounter"),
                    _json.dumps(record["locations"], ensure_ascii=False),
                    _json.dumps(record["damage_types"], ensure_ascii=False),
                    _json.dumps(record["resistances"], ensure_ascii=False),
                    _json.dumps(record["enemy_types"], ensure_ascii=False),
                    _json.dumps(record["modifiers"], ensure_ascii=False),
                    _json.dumps(record["abilities"], ensure_ascii=False),
                    _json.dumps(record["phases"], ensure_ascii=False),
                    _json.dumps(record["recommended_preparation"], ensure_ascii=False),
                    _json.dumps(record["drops"], ensure_ascii=False),
                    _json.dumps(record.get("tables") or [], ensure_ascii=False),
                    record["summary"],
                    _json.dumps(record["categories"], ensure_ascii=False),
                    _json.dumps(record["fields_raw"], ensure_ascii=False),
                    1 if record.get("is_final_act_boss") else 0,
                    record["source"]["url"],
                    record["source"]["revision_id"],
                    record["source"]["revision_timestamp"],
                    _json.dumps(record["extraction"], ensure_ascii=False),
                ),
            )
            cur.execute(
                "INSERT INTO bosses_fts (id, name, entity_type, act, region, locations, damage_types, enemy_types, summary) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    record["id"],
                    record["name"],
                    record["entity_type"],
                    record["act"] or "",
                    record["region"] or "",
                    " ".join(record["locations"]),
                    " ".join(record["damage_types"]),
                    " ".join(record["enemy_types"]),
                    record["summary"],
                ),
            )

        # Dense vectors (optional RAG extra)
        if embed:
            deps_missing = missing_rag_dependencies()
            if deps_missing:
                embedding_error = (
                    "RAG dependencies missing: "
                    + ", ".join(deps_missing)
                    + ". Install with `pip install 'exile-mentor-mcp[rag]'`."
                )
            elif not vector_dependencies_available():
                embedding_error = (
                    "LanceDB/pyarrow missing. Install with `pip install 'exile-mentor-mcp[rag]'`."
                )
            else:
                try:
                    model = model_name or resolve_model_name()
                    notify(f"loading embedding model {model}")
                    embedder_obj = embedder or load_embedder(paths, model, progress=notify)
                    notify(f"embedding {len(chunks)} chunks (this can take a while on CPU)")
                    passage_texts = [
                        chunk.search_text or chunk.text
                        for chunk in chunks
                    ]
                    vectors = embedder_obj.embed(
                        passage_texts, kind="passage", batch_size=16
                    )
                    rows = [
                        {
                            "chunk_id": chunk.chunk_id,
                            "doc_id": chunk.doc_id,
                            "title": docs_by_id[chunk.doc_id].title,
                            "source": docs_by_id[chunk.doc_id].source,
                            "url": docs_by_id[chunk.doc_id].url or "",
                            "license": docs_by_id[chunk.doc_id].license,
                            "section": chunk.section,
                            "text": chunk.text,
                        }
                        for chunk in chunks
                    ]
                    notify("writing LanceDB vector table")
                    vector_count = VectorStore(paths.vectors_dir).write(rows, vectors)
                    embedding_model = model
                except (EmbeddingUnavailable, ValueError, OSError, httpx.HTTPError) as exc:
                    embedding_error = f"{type(exc).__name__}: {exc}"
                    vector_count = 0
        else:
            embedding_error = "embeddings skipped by request (embed=False)"

        meta_rows = [
            ("schema_version", str(KB_SCHEMA_VERSION)),
            ("built_at", built_at),
            ("document_count", str(len(documents))),
            ("chunk_count", str(len(chunks))),
            ("wiki_document_count", str(len(wiki_docs))),
            ("glossary_document_count", str(len(local_docs))),
            ("wiki_missing", json.dumps(missing, ensure_ascii=False)),
            ("wiki_source", wiki_source),
            ("wiki_snapshot_sha256", snapshot_sha256),
            ("boss_count", str(len(boss_records))),
            ("embedding_model", embedding_model or ""),
            ("embedding_error", embedding_error or ""),
            ("vector_count", str(vector_count)),
            ("mode", "hybrid" if vector_count else "lexical_only"),
        ]
        cur.executemany("INSERT INTO meta (key, value) VALUES (?,?)", meta_rows)
        conn.commit()
    except Exception:
        conn.close()
        tmp_path.unlink(missing_ok=True)
        raise
    conn.close()
    os.replace(tmp_path, paths.kb_db)
    if vector_count == 0 and paths.vectors_dir.exists():
        # A vector index from a previous corpus build would point at stale/missing chunk ids.
        import shutil

        shutil.rmtree(paths.vectors_dir, ignore_errors=True)

    duration = time.perf_counter() - started
    return KnowledgeSummary(
        kb_path=paths.kb_db,
        built_at=built_at,
        duration_s=round(duration, 2),
        kb_bytes=paths.kb_db.stat().st_size,
        documents=len(documents),
        chunks=len(chunks),
        wiki_documents=len(wiki_docs),
        glossary_documents=len(local_docs),
        vectors=vector_count,
        embedding_model=embedding_model,
        embedding_error=embedding_error,
        mode="hybrid" if vector_count else "lexical_only",
        bosses=len(boss_records),
    )
