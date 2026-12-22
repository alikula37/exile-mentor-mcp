from __future__ import annotations

import httpx
import pytest
import respx

from exile_mentor.config import resolve_paths
from exile_mentor.knowledge import corpus, retrieval
from exile_mentor.knowledge.corpus import WIKI_API_URL, build_knowledge
from exile_mentor.knowledge.retrieval import (
    KnowledgeNotReadyError,
    _diversify_fused,
    _is_version_page_title,
    _mentions_version_topic,
    build_fts_query,
    connect_kb,
    extract_version_query_terms,
    fts_search,
    get_knowledge_status,
    hybrid_search,
    rrf_fuse,
    version_page_allowed,
)

SAMPLE_WIKITEXT = """{{Keyword infobox|EnergyShield}}
'''Energy Shield''' (abbreviated '''ES''') is one of the three core [[Defence|defences]].
== Mechanics ==
Energy Shield absorbs damage before [[Life]].
* It recharges after a short delay without taking damage.
* [[Chaos damage|Chaos damage]] bypasses Energy Shield by default.
== Recharge ==
Recharge begins after 2 seconds without taking damage.
"""


class _FakeEmbedder:
    """Deterministic bag-of-words hashing embedder for tests (dim 16)."""

    dim = 16

    def embed(self, texts: list[str], *, kind: str = "passage", batch_size: int = 16):
        np = pytest.importorskip("numpy")
        rows = []
        for text in texts:
            vec = np.zeros(self.dim, dtype=np.float32)
            for token in text.lower().split():
                vec[sum(ord(ch) for ch in token) % self.dim] += 1.0
            norm = np.linalg.norm(vec)
            rows.append(vec / norm if norm else vec)
        return np.vstack(rows)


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


@pytest.fixture
def kb_lexical(tmp_path):
    paths = resolve_paths(tmp_path)
    with respx.mock:
        respx.get(WIKI_API_URL).mock(return_value=httpx.Response(200, json=_wiki_payload()))
        build_knowledge(paths, embed=False, titles=("Energy Shield", "Missing Page"))
    return paths


@pytest.fixture
def kb_hybrid(tmp_path, monkeypatch):
    try:
        import lancedb  # noqa: F401
    except Exception as exc:  # noqa: BLE001 - native DLL can be blocked by OS policy
        pytest.skip(f"LanceDB native library unavailable: {exc}")
    monkeypatch.setattr(corpus, "missing_rag_dependencies", lambda: [])
    monkeypatch.setattr(corpus, "vector_dependencies_available", lambda: True)
    monkeypatch.setattr(corpus, "load_embedder", lambda paths, model, progress=None: _FakeEmbedder())
    paths = resolve_paths(tmp_path)
    build_knowledge(paths, embed=True, fetch_wiki=False, model_name="multilingual-e5-small")
    return paths


def test_build_fts_query_uses_glossary_expansion() -> None:
    match, terms = build_fts_query("yüzükte can ve ateş direnci")
    assert match
    lowered = [t.lower() for t in terms]
    assert "life" in lowered
    assert "fire resistance" in lowered
    assert '"Life"' in match and '"Fire Resistance"' in match
    assert " OR " in match
    # stopwords-only or nonsense input yields no terms
    assert build_fts_query("ve ile bir")[0] == ""
    assert build_fts_query("zzzqqq")[0] != ""


def test_fts_search_and_source_filter(kb_lexical) -> None:
    conn = connect_kb(kb_lexical)
    try:
        hits = fts_search(conn, "recharges", limit=5)
        assert hits
        assert any(h["source"] == "poe2wiki" and "recharge" in h["text"].lower() for h in hits)
        wiki_only = fts_search(conn, "Energy Shield", limit=10, source="poe2wiki")
        assert wiki_only and all(h["source"] == "poe2wiki" for h in wiki_only)
        glossary_only = fts_search(conn, "Spirit", limit=10, source="glossary")
        assert glossary_only and all(h["source"] == "glossary" for h in glossary_only)
        assert glossary_only[0]["bm25_score"] <= 0
        # Turkish token hits glossary text
        tr_hits = fts_search(conn, "Ruh", limit=5, source="glossary")
        assert tr_hits
    finally:
        conn.close()


def test_hybrid_search_degrades_to_lexical_without_embeddings(kb_lexical) -> None:
    conn = connect_kb(kb_lexical)
    try:
        result = hybrid_search(conn, kb_lexical, "energy shield recharges", k=4)
    finally:
        conn.close()
    assert result["retrieval"]["mode"] == "lexical_only"
    assert result["retrieval"]["dense_error"]
    assert result["results"]
    top = result["results"][0]
    assert set(top["ranks"]) == {"bm25"}
    assert top["rrf_score"] > 0
    assert top["license"] in ("CC BY-NC-SA 3.0", "MIT")
    assert top["attribution"]
    assert any("degraded" in note for note in result["notes"])


def test_hybrid_search_uses_both_legs_with_embedder(kb_hybrid, monkeypatch) -> None:
    monkeypatch.setattr(retrieval, "_get_embedder", lambda paths, model: _FakeEmbedder())
    conn = connect_kb(kb_hybrid)
    try:
        result = hybrid_search(conn, kb_hybrid, "Spirit is reserved by auras", k=5, source="glossary")
        assert result["retrieval"]["mode"] == "hybrid"
        assert result["retrieval"]["dense_error"] is None
        assert result["retrieval"]["embedding_model"] == "multilingual-e5-small"
        assert result["results"]
        assert all(r["source"] == "glossary" for r in result["results"])
        assert any("dense" in r["ranks"] for r in result["results"])
        # Dense-only rows must still carry all citation fields after hydrate.
        assert all(r.get("attribution") and r.get("license") and r.get("url") for r in result["results"])
    finally:
        conn.close()


def test_hybrid_search_empty_query_raises(kb_lexical) -> None:
    conn = connect_kb(kb_lexical)
    try:
        with pytest.raises(ValueError, match="empty"):
            hybrid_search(conn, kb_lexical, "   ")
    finally:
        conn.close()


def test_dense_query_text_appends_glossary_expansion_terms() -> None:
    from exile_mentor.knowledge.glossary import expand_query
    from exile_mentor.knowledge.retrieval import dense_query_text

    query = "Vuruşlarım hedefe değmiyor; bunu ne belirliyor?"
    expansion = expand_query(query)
    dense_query = dense_query_text(expansion, query)
    assert dense_query.startswith(query)
    assert "Accuracy" in dense_query
    # Single-term expansion is left untouched when there is nothing to add.
    assert dense_query_text({"matches": []}, query) == query


def test_hybrid_search_embeds_expanded_dense_query(kb_lexical, monkeypatch) -> None:
    captured: dict[str, str] = {}

    def fake_dense(paths, query, **kwargs):
        captured["query"] = query
        return []

    monkeypatch.setattr(retrieval, "dense_search", fake_dense)
    conn = connect_kb(kb_lexical)
    try:
        result = hybrid_search(conn, kb_lexical, "Vuruşlarım hedefe değmiyor", k=3)
    finally:
        conn.close()
    assert "Accuracy" in captured["query"]
    assert result["retrieval"]["dense_query_expanded"] is True


def test_hybrid_search_runs_dual_query_bridge(kb_lexical) -> None:
    conn = connect_kb(kb_lexical)
    try:
        result = hybrid_search(
            conn, kb_lexical, "bossun tek atan buz saldırısından nasıl kurtulurum", k=4
        )
    finally:
        conn.close()
    dual = result["retrieval"]["dual_query"]
    assert dual["enabled"] is True
    assert {"Freeze", "Cold Damage", "Cold Resistance"} <= set(dual["bridge_terms"])
    assert dual["original_weight"] > dual["bridge_weight"]
    assert dual["bridge_query"]
    assert dual["bm25_bridge_candidates"] > 0
    assert result["bridge"]["bridge_terms"] == dual["bridge_terms"]
    assert result["results"]
    # The public leg names stay stable for lexical-only degradation.
    assert all(set(item["ranks"]) <= {"bm25"} for item in result["results"])


def test_glossary_policy_caps_glossary_and_downweights_terminology() -> None:
    candidates = [
        {
            "chunk_id": "wiki1",
            "source": "poe2wiki",
            "title": "Energy Shield",
            "final_score": 0.90,
        },
        {
            "chunk_id": "concept",
            "source": "glossary",
            "doc_id": "glossary:concept:energy_shield",
            "title": "Energy Shield / Enerji Kalkanı",
            "final_score": 0.88,
        },
        {
            "chunk_id": "terms",
            "source": "glossary",
            "doc_id": "glossary:terms",
            "title": "Path of Exile 2 EN-TR terminology",
            "final_score": 0.92,
        },
        {
            "chunk_id": "glossary2",
            "source": "glossary",
            "doc_id": "glossary:concept:spirit",
            "title": "Spirit / Ruh",
            "final_score": 0.80,
        },
        {
            "chunk_id": "wiki2",
            "source": "poe2wiki",
            "title": "Mechanics",
            "final_score": 0.50,
        },
    ]
    kept = retrieval._apply_glossary_policy(candidates, glossary_cap=1)
    # Terminology .92 * 0.80 = .736, below the focused concept card (.88), so
    # the concept card wins the single glossary slot; the other glossary entries
    # are dropped and both Wiki passages stay.
    assert [row["chunk_id"] for row in kept] == ["wiki1", "concept", "wiki2"]
    terms = next(row for row in candidates if row["chunk_id"] == "terms")
    assert terms["final_score"] == pytest.approx(0.736)
    assert terms["terminology_weight"] == pytest.approx(0.80)

    # RRF-only fallback applies the same multiplier to rrf_score before capping.
    fallback = [
        {
            "chunk_id": "terms",
            "source": "glossary",
            "doc_id": "glossary:terms",
            "title": "Path of Exile 2 EN-TR terminology",
            "rrf_score": 0.020,
        },
        {
            "chunk_id": "concept",
            "source": "glossary",
            "doc_id": "glossary:concept:energy_shield",
            "title": "Energy Shield / Enerji Kalkanı",
            "rrf_score": 0.019,
        },
        {
            "chunk_id": "wiki",
            "source": "poe2wiki",
            "title": "Energy Shield",
            "rrf_score": 0.018,
        },
    ]
    kept_fallback = retrieval._apply_glossary_policy(fallback, glossary_cap=1)
    assert [row["chunk_id"] for row in kept_fallback] == ["concept", "wiki"]
    terms_fallback = next(row for row in fallback if row["chunk_id"] == "terms")
    assert terms_fallback["rrf_score"] == pytest.approx(0.016)


def test_hybrid_search_keeps_wiki_passages_with_glossary_cap_one(full_corpus_paths) -> None:
    conn = connect_kb(full_corpus_paths)
    try:
        result = hybrid_search(
            conn,
            full_corpus_paths,
            "energy shield absorbs damage",
            k=5,
            use_reranker=False,
        )
    finally:
        conn.close()
    results = result["results"]
    assert result["retrieval"]["glossary_cap"] == 1
    assert result["retrieval"]["terminology_weight"] == pytest.approx(0.80)
    assert len([item for item in results if item["source"] == "glossary"]) <= 1
    assert any(item["source"] == "poe2wiki" for item in results)


def test_rrf_fuse_orders_by_fused_score_and_keeps_provenance() -> None:
    bm25 = [
        {"chunk_id": "a", "text": "A", "title": "T1", "source": "poe2wiki", "bm25_score": -5.0},
        {"chunk_id": "b", "text": "B", "title": "T2", "source": "poe2wiki", "bm25_score": -4.0},
    ]
    dense = [
        {"chunk_id": "b", "text": "B", "title": "T2", "source": "poe2wiki", "similarity": 0.9},
        {"chunk_id": "c", "text": "C", "title": "T3", "source": "glossary", "similarity": 0.8},
    ]
    fused = rrf_fuse({"bm25": bm25, "dense": dense}, k=60, top_k=3)
    # b appears in both lists -> highest fused score
    assert [r["chunk_id"] for r in fused] == ["b", "a", "c"]
    assert fused[0]["ranks"] == {"bm25": 2, "dense": 1}
    assert fused[0]["rrf_score"] == pytest.approx(1 / 62 + 1 / 61, abs=1e-6)
    assert fused[0]["scores"] == {"bm25": -4.0, "dense_similarity": 0.9}
    assert fused[2]["source"] == "glossary"
    # weight support
    weighted = rrf_fuse({"bm25": bm25, "dense": dense}, k=60, weights={"dense": 2.0}, top_k=3)
    assert weighted[0]["chunk_id"] == "b"


def test_version_topic_detection_and_diversity_cap() -> None:
    assert _is_version_page_title("Version 1.0.0")
    assert not _is_version_page_title("Energy Shield")
    assert _mentions_version_topic("What changed in version 1.0.0?")
    assert _mentions_version_topic("1.0.0 patch notes")
    assert _mentions_version_topic("Sürüm notları neler?")
    assert _mentions_version_topic("Son sürümde ne değişti?")
    assert _mentions_version_topic("What changed in the latest patch?")
    assert not _mentions_version_topic("How does Energy Shield recharge work?")


def test_version_self_query_filter_matches_explicit_version() -> None:
    query = "What changed in Version 1.0.0?"
    assert extract_version_query_terms(query) == {"1.0.0"}
    assert version_page_allowed("Version 1.0.0", query, include_version_docs=True)
    assert not version_page_allowed("Version 1.0.0c", query, include_version_docs=True)
    suffix_query = "What changed in patch 1.0.0c?"
    assert version_page_allowed("Version 1.0.0c", suffix_query, include_version_docs=True)
    assert not version_page_allowed("Version 1.0.0", suffix_query, include_version_docs=True)
    generic = "How does Energy Shield recharge work?"
    assert not version_page_allowed("Version 1.0.0", generic, include_version_docs=False)
    assert version_page_allowed("Energy Shield", generic, include_version_docs=False)
    assert not _mentions_version_topic(
        "How can I combine three lesser socketable stones into a stronger version?"
    )
    assert not _mentions_version_topic("This update makes my build stronger")
    assert not _mentions_version_topic("Bu güncelleme buildimi güçlendiriyor")

    candidates = [
        {"chunk_id": "a1", "title": "A"},
        {"chunk_id": "a2", "title": "A"},
        {"chunk_id": "a3", "title": "A"},
        {"chunk_id": "b1", "title": "B"},
        {"chunk_id": "c1", "title": "C"},
    ]
    diversified = _diversify_fused(candidates, k=4, cap=2)
    assert [row["chunk_id"] for row in diversified] == ["a1", "a2", "b1", "c1"]
    # If there are not enough other pages, overflow fills remaining slots.
    small = _diversify_fused(candidates[:3], k=3, cap=2)
    assert [row["chunk_id"] for row in small] == ["a1", "a2", "a3"]


def test_query_terms_ignore_question_words_and_section_adjustment_boosts_play_sections() -> None:
    from exile_mentor.knowledge.retrieval import query_terms, section_adjustment

    terms = [t.casefold() for t in query_terms("How do I beat Count Geonor?")]
    assert "count" in terms and "geonor" in terms
    for stop in ("how", "do", "i", "beat"):
        assert stop not in terms
    tr_terms = [t.casefold() for t in query_terms("Count Geonor nasıl yenilir?")]
    assert "count" in tr_terms and "geonor" in tr_terms
    assert "nasıl" not in tr_terms and "yenilir" not in tr_terms

    assert section_adjustment("Encounter") < 0
    assert section_adjustment("Phase 1A") < 0
    assert section_adjustment("Skills") < 0
    assert section_adjustment("Preparation and tips") < 0
    assert section_adjustment("Trivia") > 0
    assert section_adjustment("Videos") > 0
    assert section_adjustment("Lore") > 0
    assert section_adjustment("") == 0.0


def test_knowledge_status_and_missing_corpus(tmp_path, kb_lexical) -> None:
    missing = get_knowledge_status(resolve_paths(tmp_path / "nothing"))
    assert missing["ready"] is False
    assert "build-knowledge" in missing["hint"]
    with pytest.raises(KnowledgeNotReadyError, match="build-knowledge"):
        connect_kb(resolve_paths(tmp_path / "nothing"))

    status = get_knowledge_status(kb_lexical)
    assert status["ready"] is True
    assert status["mode"] == "lexical_only"
    assert status["wiki_documents"] == 1
    assert status["by_source"]["poe2wiki"]["documents"] == 1
    assert status["by_source"]["glossary"]["documents"] >= 40
    licenses = {row["source"]: row["license"] for row in status["licenses"]}
    assert licenses == {"glossary": "MIT", "poe2wiki": "CC BY-NC-SA 3.0"}
