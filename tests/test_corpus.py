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
    build_knowledge,
    chunk_text,
    clean_wikitext,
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
    for forbidden in ("File:", "{{", "}}", "<ref", "[[", "]]", "NOTOC", "{|", "Header", "Some reference"):
        assert forbidden not in cleaned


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
    monkeypatch.setattr(corpus, "missing_rag_dependencies", lambda: [])
    monkeypatch.setattr(corpus, "vector_dependencies_available", lambda: True)
    monkeypatch.setattr(corpus, "load_embedder", lambda paths, model, progress=None: _FakeEmbedder())
    paths = resolve_paths(tmp_path)
    summary = build_knowledge(paths, embed=True, fetch_wiki=False, model_name="multilingual-e5-small")
    assert summary.mode == "hybrid"
    assert summary.vectors == summary.chunks
    assert summary.embedding_model == "multilingual-e5-small"
    assert summary.embedding_error is None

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
