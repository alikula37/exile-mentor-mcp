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
from datetime import datetime, timezone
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
from exile_mentor.knowledge.glossary import get_glossary
from exile_mentor.knowledge.vector_store import VectorStore, vector_dependencies_available

WIKI_API_URL = "https://www.poe2wiki.net/api.php"
WIKI_BASE_URL = "https://www.poe2wiki.net/wiki/"
WIKI_LICENSE = "CC BY-NC-SA 3.0"
WIKI_ATTRIBUTION = "PoE2 Wiki (poe2wiki.net) contributors"
USER_AGENT = "exile-mentor-mcp/0.1 (+https://github.com/alikula37/exile-mentor-mcp)"
KB_SCHEMA_VERSION = 1
#: Bundled wikitext snapshot used for offline builds (``build-knowledge --offline``).
WIKI_SNAPSHOT_PATH = Path(__file__).resolve().parent / "data" / "wiki_snapshot.json"

#: Curated mechanics and patch pages fetched from the PoE2 Wiki.
WIKI_PAGES: tuple[str, ...] = (
    "Path of Exile 2",
    "Damage",
    "Life",
    "Mana",
    "Energy Shield",
    "Spirit",
    "Armour",
    "Evasion",
    "Deflection",
    "Runic Ward",
    "Resistance",
    "Defences",
    "Critical hit",
    "Ailment",
    "Ignite",
    "Freeze",
    "Shock",
    "Poison",
    "Bleeding",
    "Stun",
    "Block",
    "Item",
    "Equipment",
    "Modifier",
    "Crafting",
    "Currency item",
    "Rarity",
    "Quality",
    "Flask",
    "Charm",
    "Waystone",
    "Atlas",
    "Endgame",
    "Ascendancy class",
    "Gem",
    "Passive Skill Tree",
    "Attack",
    "Spell",
    "Minion",
    "Totem",
    "Projectile",
    "Damage conversion",
    "Leech",
    "Recoup",
    "Reservation",
    "Thorns",
    "Presence",
    "Companion",
    "Shapeshift",
    "Trading",
    "Augment",
    "Rune",
    "Soul core",
    "Vendor",
    "Accuracy",
    "Gold",
    "Weapon",
    "Ring",
    "Amulet",
    "Belt",
    "Focus",
    "Jewel",
    "Attribute",
    "Strength",
    "Dexterity",
    "Intelligence",
    "Version 1.0.0",
    "Conquerors of Wraeclast",
)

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

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["kb_path"] = str(self.kb_path)
        return payload


# --------------------------------------------------------------------------- wikitext cleaning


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
    text = re.sub(r"\{\|.*?\|\}", "", text, flags=re.DOTALL)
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
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


def fetch_wiki_pages(
    titles: Sequence[str] = WIKI_PAGES,
    *,
    client: httpx.Client | None = None,
    raw_cache_dir: Path | None = None,
    progress: Callable[[str], None] | None = None,
    batch_size: int = 20,
) -> tuple[list[Document], list[str]]:
    """Fetch raw wikitext for ``titles`` and return cleaned documents + missing titles."""
    notify = progress or (lambda _msg: None)
    http, own = _wiki_client(client)
    documents: list[Document] = []
    missing: list[str] = []
    fetched_at = _now()
    try:
        for start in range(0, len(titles), batch_size):
            batch = list(titles[start : start + batch_size])
            notify(f"fetching wiki pages {start + 1}-{start + len(batch)} of {len(titles)}")
            response = http.get(
                WIKI_API_URL,
                params={
                    "action": "query",
                    "prop": "revisions",
                    "rvprop": "content|timestamp|ids",
                    "rvslots": "main",
                    "titles": "|".join(batch),
                    "redirects": "1",
                    "format": "json",
                    "formatversion": "2",
                },
            )
            response.raise_for_status()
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
                cleaned = clean_wikitext(raw_text)
                if len(cleaned) < 80:
                    continue
                if raw_cache_dir is not None:
                    raw_cache_dir.mkdir(parents=True, exist_ok=True)
                    cache_file = raw_cache_dir / f"{page.get('pageid', 'unknown')}.json"
                    cache_file.write_text(
                        json.dumps(
                            {
                                "pageid": page.get("pageid"),
                                "title": title,
                                "revid": revision.get("revid"),
                                "timestamp": revision.get("timestamp"),
                                "raw": raw_text,
                            },
                            ensure_ascii=False,
                        ),
                        encoding="utf-8",
                    )
                documents.append(
                    Document(
                        doc_id=f"poe2wiki:{page.get('pageid', title)}",
                        source="poe2wiki",
                        title=title,
                        url=wiki_page_url(title),
                        license=WIKI_LICENSE,
                        attribution=WIKI_ATTRIBUTION,
                        revision_id=str(revision.get("revid") or ""),
                        revision_timestamp=str(revision.get("timestamp") or ""),
                        fetched_at=fetched_at,
                        content_sha256=_sha256(cleaned),
                        text=cleaned,
                    )
                )
            missing.extend(t for t in batch if t not in returned_titles and t not in missing)
    finally:
        if own:
            http.close()
    return documents, missing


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


def chunk_documents(documents: Sequence[Document]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for doc in documents:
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
                )
            )
    return chunks


# --------------------------------------------------------------------------- build


def build_knowledge(
    paths: Paths,
    *,
    client: httpx.Client | None = None,
    progress: Callable[[str], None] | None = None,
    titles: Sequence[str] = WIKI_PAGES,
    embed: bool = True,
    model_name: str | None = None,
    fetch_wiki: bool = True,
    offline: bool = False,
) -> KnowledgeSummary:
    """Fetch wiki prose (or load the bundled snapshot), build ``knowledge.sqlite`` and vectors."""
    notify = progress or (lambda _msg: None)
    started = time.perf_counter()

    wiki_docs: list[Document] = []
    missing: list[str] = []
    if fetch_wiki and offline:
        wiki_docs = load_wiki_snapshot()
        notify(f"using bundled wiki snapshot: {len(wiki_docs)} pages")
    elif fetch_wiki:
        wiki_docs, missing = fetch_wiki_pages(
            titles, client=client, raw_cache_dir=paths.raw_wiki, progress=notify
        )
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
                (chunk.chunk_id, docs_by_id[chunk.doc_id].title, chunk.section, chunk.text)
                for chunk in chunks
            ],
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
                    embedder = load_embedder(paths, model, progress=notify)
                    notify(f"embedding {len(chunks)} chunks (this can take a while on CPU)")
                    passage_texts = []
                    for chunk in chunks:
                        doc = docs_by_id[chunk.doc_id]
                        header = f"{doc.title} — {chunk.section}" if chunk.section else doc.title
                        passage_texts.append(f"{header}\n{chunk.text}")
                    vectors = embedder.embed(passage_texts, kind="passage", batch_size=16)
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
    )
