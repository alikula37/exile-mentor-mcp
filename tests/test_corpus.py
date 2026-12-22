from __future__ import annotations

import json
import sqlite3

import httpx
import pytest
import respx

from exile_mentor.config import resolve_paths
from exile_mentor.knowledge import corpus
from exile_mentor.knowledge.corpus import (
    WIKI_API_URL,
    Document,
    build_knowledge,
    chunk_documents,
    chunk_text,
    clean_wikitext,
    contextual_chunk_text,
    glossary_documents,
    load_wiki_snapshot,
)
from exile_mentor.knowledge.vector_store import VectorStore

SAMPLE_WIKITEXT = """[[File:Energy Shield orb.png|thumb|upright|Energy Shield on the life globe.]]
{{Keyword infobox|EnergyShield}}
'''Energy Shield''' (abbreviated '''ES''') is one of the three core [[Defence|defences]].
<ref>Some reference</ref>

== Mechanics ==
Energy Shield absorbs damage before [[Life]].
* It recharges after a short delay.
* [[Chaos damage|Chaos damage]] bypasses it by default.

=== Recharge ===
Recharge begins after 2 seconds without taking damage.<!-- comment -->

{| class="wikitable"
! Header !! Value
|-
| A || B
|}

See [https://example.com the official site] for details. __NOTOC__
"""


def test_clean_wikitext_removes_markup_and_keeps_prose() -> None:
    cleaned = clean_wikitext(SAMPLE_WIKITEXT)
    assert "Energy Shield (abbreviated ES) is one of the three core defences." in cleaned
    assert "## Mechanics" in cleaned
    assert "## Recharge" in cleaned
    assert "- It recharges after a short delay." in cleaned
    assert "Chaos damage bypasses it by default." in cleaned
    assert "See the official site for details." in cleaned
    assert "| Header | Value |" in cleaned
    assert "| A | B |" in cleaned
    for forbidden in ("File:", "{{", "}}", "<ref", "[[", "]]", "NOTOC", "{|", "Some reference"):
        assert forbidden not in cleaned


def test_clean_wikitext_converts_tables_and_drops_layout_tables() -> None:
    cleaned = clean_wikitext(
        '== Mechanics ==\n'
        '{| class="wikitable"\n! Skill !! Description\n|-\n| Slash || Deals damage.\n|}\n\n'
        "{| border=0\n|-\n| || ↕ ||\n|-\n| || ↓ ||\n|}\n"
    )
    assert "| Skill | Description |" in cleaned
    assert "| Slash | Deals damage. |" in cleaned
    assert "↕" not in cleaned and "↓" not in cleaned


def test_fts_chunk_text_drops_markdown_table_rows() -> None:
    from exile_mentor.knowledge.corpus import fts_chunk_text

    chunk = (
        "[Page: Crafting / Üretim | Section: Currency]\n"
        "Use currency orbs to change items.\n\n"
        "Table:\n| Currency | Effects |\n| --- | --- |\n| Orb of Alchemy | Upgrades an item to rare |\n"
    )
    indexed = fts_chunk_text(chunk, "")
    assert "[Page: Crafting" in indexed
    assert "Use currency orbs" in indexed
    assert "Orb of Alchemy" not in indexed
    assert "| ---" not in indexed
    assert "Table:" not in indexed


def test_chunk_text_sections_and_limits() -> None:
    cleaned = clean_wikitext(SAMPLE_WIKITEXT)
    chunks = chunk_text(cleaned, max_chars=120, overlap_chars=40)
    assert chunks, "expected at least one chunk"
    for _section, text in chunks:
        assert len(text) <= 160
        assert text.strip() == text
    assert any(section == "Mechanics" for section, _ in chunks)
    assert any("Recharge begins after 2 seconds" in text for _, text in chunks)
    # Deterministic
    assert chunk_text(cleaned, max_chars=120, overlap_chars=40) == chunks
    # Empty / whitespace input
    assert chunk_text("   \n\n  ") == []


def test_chunk_text_splits_overlong_paragraph() -> None:
    text = "word " * 300
    chunks = chunk_text(text.strip(), max_chars=200, overlap_chars=50)
    assert len(chunks) >= 2
    assert all(len(body) <= 220 for _, body in chunks)


def test_contextual_chunk_text_format_and_turkish_concept_suffix() -> None:
    assert contextual_chunk_text("Unknown Boss", "Phase 2", "Boss body") == (
        "[Page: Unknown Boss | Section: Phase 2]\nBoss body"
    )
    doc = Document(
        doc_id="poe2wiki:test",
        source="poe2wiki",
        title="Energy Shield",
        url=None,
        license="CC BY-NC-SA 3.0",
        attribution="test",
        revision_id="1",
        revision_timestamp="",
        fetched_at="",
        content_sha256="",
        text="## Recharge\nRecharge begins after 2 seconds without taking damage.",
    )
    chunks = chunk_documents([doc])
    assert len(chunks) == 1
    # Raw quote stays intact; the search/index text gets page + Turkish title + section.
    assert chunks[0].text == "Recharge begins after 2 seconds without taking damage."
    assert chunks[0].search_text == (
        "[Page: Energy Shield / Enerji Kalkanı | Section: Recharge]\n"
        "Recharge begins after 2 seconds without taking damage."
    )


def test_glossary_documents_are_bilingual_and_attributed() -> None:
    docs = glossary_documents()
    assert len(docs) >= 40
    by_id = {d.doc_id: d for d in docs}
    spirit = by_id["glossary:concept:spirit"]
    assert spirit.source == "glossary"
    assert spirit.license == "MIT"
    assert "Spirit (Ruh)" in spirit.text
    assert "Ruh" in spirit.text and "English:" in spirit.text and "Turkish:" in spirit.text
    terms = by_id["glossary:terms"]
    assert "Life = Can" in terms.text
    assert "poe2-turkce-yama" in terms.attribution


def test_bundled_wiki_snapshot_builds_offline(tmp_path) -> None:
    docs = load_wiki_snapshot()
    assert len(docs) >= 60
    assert all(d.source == "poe2wiki" for d in docs)
    assert all(d.license == "CC BY-NC-SA 3.0" for d in docs)
    assert all(d.revision_id and d.revision_timestamp for d in docs)
    assert any(d.title == "Energy Shield" for d in docs)
    assert any(d.title == "Version 1.0.0" for d in docs)

    paths = resolve_paths(tmp_path)
    summary = build_knowledge(paths, embed=False, offline=True)
    assert summary.mode == "lexical_only"
    assert summary.wiki_documents == len(docs)
    assert summary.glossary_documents >= 40
    assert summary.documents == summary.wiki_documents + summary.glossary_documents
    assert summary.chunks > 500
    conn = sqlite3.connect(paths.kb_db)
    hits = conn.execute(
        "SELECT chunk_id, title FROM chunks_fts WHERE chunks_fts MATCH 'recharges' LIMIT 5"
    ).fetchall()
    conn.close()
    assert hits and any(h[1] == "Energy Shield" for h in hits)


def _wiki_payload() -> dict:
    return {
        "query": {
            "pages": [
                {
                    "pageid": 123,
                    "title": "Energy Shield",
                    "revisions": [
                        {
                            "revid": 456,
                            "timestamp": "2026-12-01T00:00:00Z",
                            "slots": {"main": {"content": SAMPLE_WIKITEXT}},
                        }
                    ],
                },
                {"title": "Missing Page", "missing": True},
            ]
        }
    }


@respx.mock
def test_build_knowledge_lexical_only(tmp_path) -> None:
    route = respx.get(WIKI_API_URL).mock(return_value=httpx.Response(200, json=_wiki_payload()))
    paths = resolve_paths(tmp_path)
    summary = build_knowledge(paths, embed=False, titles=("Energy Shield", "Missing Page"))
    assert route.called
    assert summary.mode == "lexical_only"
    assert summary.wiki_documents == 1
    assert summary.glossary_documents >= 40
    assert summary.documents == 1 + summary.glossary_documents
    assert summary.chunks > 0
    assert summary.vectors == 0
    assert summary.embedding_error
    assert summary.kb_path == paths.kb_db

    conn = sqlite3.connect(paths.kb_db)
    conn.row_factory = sqlite3.Row
    meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
    assert meta["mode"] == "lexical_only"
    assert meta["wiki_document_count"] == "1"
    assert json.loads(meta["wiki_missing"]) == ["Missing Page"]
    doc = conn.execute("SELECT * FROM documents WHERE doc_id = 'poe2wiki:123'").fetchone()
    assert doc["source"] == "poe2wiki"
    assert doc["license"] == "CC BY-NC-SA 3.0"
    assert doc["revision_id"] == "456"
    assert doc["url"] == "https://www.poe2wiki.net/wiki/Energy_Shield"

    hits = conn.execute(
        "SELECT chunk_id, title FROM chunks_fts WHERE chunks_fts MATCH 'recharges' LIMIT 5"
    ).fetchall()
    assert hits and any("Energy Shield" == h["title"] for h in hits)
    tr_hits = conn.execute(
        "SELECT chunk_id FROM chunks_fts WHERE chunks_fts MATCH 'Ruh OR Enerji' LIMIT 5"
    ).fetchall()
    assert tr_hits
    raw_wiki_chunks = conn.execute(
        "SELECT text FROM chunks WHERE doc_id = 'poe2wiki:123'"
    ).fetchall()
    assert raw_wiki_chunks
    assert all(not row["text"].startswith("[Page:") for row in raw_wiki_chunks)
    fts_wiki_chunks = conn.execute(
        "SELECT text FROM chunks_fts WHERE chunk_id LIKE 'poe2wiki:123#%'"
    ).fetchall()
    assert fts_wiki_chunks
    assert all(
        row["text"].startswith("[Page: Energy Shield / Enerji Kalkanı | Section: ")
        for row in fts_wiki_chunks
    )
    assert conn.execute(
        "SELECT 1 FROM chunks_fts WHERE chunks_fts MATCH '\"Enerji Kalkanı\"' LIMIT 1"
    ).fetchone()
    conn.close()
    # raw wikitext cache was written
    assert list(paths.raw_wiki.glob("*.json"))


class _FakeEmbedder:
    dim = 8

    def embed(self, texts: list[str], *, kind: str = "passage", batch_size: int = 16):
        import numpy as np

        rows = []
        for text in texts:
            seed = sum(ord(ch) * (i + 1) for i, ch in enumerate(text[:200])) % 9973
            rng = np.random.default_rng(seed)
            vec = rng.normal(size=self.dim).astype("float32")
            vec /= np.linalg.norm(vec)
            rows.append(vec)
        return np.vstack(rows)


def test_build_knowledge_hybrid_with_fake_embedder(tmp_path, monkeypatch) -> None:
    try:
        import lancedb  # noqa: F401
    except Exception as exc:  # noqa: BLE001 - native DLL can be blocked by OS policy
        pytest.skip(f"LanceDB native library unavailable: {exc}")
    captured: dict[str, list[str]] = {}

    class _CapturingEmbedder(_FakeEmbedder):
        def embed(self, texts: list[str], *, kind: str = "passage", batch_size: int = 16):
            if kind == "passage":
                captured["texts"] = list(texts)
            return super().embed(texts, kind=kind, batch_size=batch_size)

    monkeypatch.setattr(corpus, "missing_rag_dependencies", lambda: [])
    monkeypatch.setattr(corpus, "vector_dependencies_available", lambda: True)
    monkeypatch.setattr(
        corpus, "load_embedder", lambda paths, model, progress=None: _CapturingEmbedder()
    )
    paths = resolve_paths(tmp_path)
    summary = build_knowledge(paths, embed=True, fetch_wiki=False, model_name="multilingual-e5-small")
    assert summary.mode == "hybrid"
    assert summary.vectors == summary.chunks
    assert summary.embedding_model == "multilingual-e5-small"
    assert summary.embedding_error is None
    # Vector embedding input uses the contextual header, not the raw quote text.
    assert captured["texts"] and len(captured["texts"]) == summary.chunks
    assert all(text.startswith("[Page: ") and " | Section: " in text for text in captured["texts"])
    assert any(text.startswith("[Page: Spirit / Ruh | Section: ") for text in captured["texts"])

    store = VectorStore(paths.vectors_dir)
    assert store.exists()
    embedder = _FakeEmbedder()
    query_vec = embedder.embed(["Spirit is reserved by auras"], kind="query")[0]
    results = store.search(query_vec, limit=3)
    assert len(results) == 3
    assert all("similarity" in r and "chunk_id" in r for r in results)
    filtered = store.search(query_vec, limit=3, source="glossary")
    assert filtered and all(r["source"] == "glossary" for r in filtered)


def test_vector_store_reports_missing_index(tmp_path) -> None:
    from exile_mentor.knowledge.vector_store import VectorStoreUnavailable

    store = VectorStore(tmp_path / "vectors")
    assert store.exists() is False
    try:
        store.search([0.1, 0.2], limit=1)
    except VectorStoreUnavailable as exc:
        assert "build-knowledge" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected VectorStoreUnavailable")
