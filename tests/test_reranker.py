from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from exile_mentor.knowledge import retrieval
from exile_mentor.knowledge.reranker import (
    DEFAULT_BATCH_SIZE,
    DEFAULT_MAX_LENGTH,
    RerankerUnavailable,
    _spec,
    build_reranker_query,
    format_passage_for_reranker,
    resolve_reranker_name,
    sigmoid,
)
from exile_mentor.knowledge.reranker import OnnxCrossEncoderReranker as Reranker
from exile_mentor.knowledge.retrieval import (
    _fuse_reranker_scores,
    connect_kb,
    hybrid_search,
)


class _FakeEncoding:
    def __init__(self, ids: list[int], mask: list[int], type_ids: list[int]) -> None:
        self.ids = ids
        self.attention_mask = mask
        self.type_ids = type_ids


class _FakeTokenizer:
    """Minimal pair tokenizer; records the exact (query, passage) pairs."""

    def __init__(self) -> None:
        self.pairs: list[tuple[str, str]] = []
        self.truncation_max_length: int | None = None
        self.padding_calls: list[dict[str, object]] = []
        self._pad_token_id = 1

    def token_to_id(self, token: str) -> int | None:
        return self._pad_token_id if token == "<pad>" else None

    def enable_truncation(self, max_length: int) -> None:
        self.truncation_max_length = max_length

    def enable_padding(self, **kwargs: object) -> None:
        self.padding_calls.append(kwargs)

    def encode_batch(self, pairs: list[tuple[str, str]]) -> list[_FakeEncoding]:
        self.pairs.extend(pairs)
        encodings: list[_FakeEncoding] = []
        for query, document in pairs:
            query_ids = [10 + (ord(ch) % 7) for ch in query[:4]]
            doc_ids = [20 + (ord(ch) % 7) for ch in document[:6]]
            ids = [0, *query_ids, 2, 2, *doc_ids, 2]
            type_ids = [0] * (len(query_ids) + 2) + [1] * (len(ids) - len(query_ids) - 2)
            encodings.append(
                _FakeEncoding(
                    ids=ids,
                    mask=[1] * len(ids),
                    type_ids=type_ids,
                )
            )
        return encodings


class _FakeSession:
    def __init__(self, logits_fn) -> None:
        self.logits_fn = logits_fn
        self.calls: list[dict[str, object]] = []

    def get_inputs(self) -> list[SimpleNamespace]:
        return [
            SimpleNamespace(name="input_ids"),
            SimpleNamespace(name="attention_mask"),
            SimpleNamespace(name="token_type_ids"),
        ]

    def run(self, _output_names, feeds):
        self.calls.append(feeds)
        batch = len(feeds["input_ids"])
        return [self.logits_fn(batch, len(self.calls))]


def test_format_passage_uses_page_and_section_frame() -> None:
    formatted = format_passage_for_reranker(
        "Energy Shield", "Recharge", "Recharge begins after 2 seconds."
    )
    assert formatted == (
        "[Sayfa: Energy Shield | Bölüm: Recharge] Recharge begins after 2 seconds."
    )
    assert format_passage_for_reranker(None, None, "bare text").startswith("[Sayfa:  | Bölüm: ]")


def test_build_reranker_query_appends_bridge_terms_only_when_present() -> None:
    assert (
        build_reranker_query("Zırh Kırma", ["Armour"])
        == "Zırh Kırma (Armour)"
    )
    assert (
        build_reranker_query("  buz   saldırısı  ", ["Freeze", "Cold Damage", "Freeze", " "])
        == "buz saldırısı (Freeze, Cold Damage)"
    )
    # Pure English queries have no bridge terms and stay raw.
    assert build_reranker_query("How does Energy Shield recharge work?", []) == (
        "How does Energy Shield recharge work?"
    )
    assert build_reranker_query("Zırh Kırma", None) == "Zırh Kırma"


def test_sigmoid_is_stable_and_bounded() -> None:
    assert sigmoid(0.0) == pytest.approx(0.5)
    assert sigmoid(2.0) == pytest.approx(1 / (1 + 2.718281828459045**-2))
    assert 0.0 <= sigmoid(-1000.0) < 1e-20
    assert 1.0 - 1e-12 < sigmoid(1000.0) <= 1.0


def test_mock_onnx_session_scores_pairs_in_batches_with_sigmoid() -> None:
    pytest.importorskip("numpy")
    tokenizer = _FakeTokenizer()
    # Two batches: first two docs get logits [0, ln(3)], last doc gets 2.0.
    session = _FakeSession(
        lambda batch, call: (
            [[0.0], [1.0986122886681098]]
            if call == 1 and batch == 2
            else [[2.0]]
        )
    )
    reranker = Reranker(
        Path("mock-reranker"),
        tokenizer=tokenizer,
        session=session,
        model_name="mock-reranker",
        max_length=DEFAULT_MAX_LENGTH,
        batch_size=2,
    )
    docs = [
        format_passage_for_reranker("Page A", "Mechanics", "Alpha passage"),
        format_passage_for_reranker("Page B", "Mechanics", "Beta passage"),
        format_passage_for_reranker("Page C", "Strategy", "Gamma passage"),
    ]
    scores = reranker.score("buz saldırısı", docs)

    assert len(scores) == 3
    assert scores[0] == pytest.approx(0.5, abs=1e-6)
    assert scores[1] == pytest.approx(0.75, abs=1e-6)
    assert scores[2] == pytest.approx(sigmoid(2.0), abs=1e-6)
    assert all(0.0 <= score <= 1.0 for score in scores)
    # max_length=512 / batch_size=8 are the defaults; this test used batch_size=2
    # to exercise multiple session calls for 3 documents.
    assert DEFAULT_MAX_LENGTH == 512
    assert DEFAULT_BATCH_SIZE == 8
    assert reranker.max_length == 512
    assert reranker.batch_size == 2
    assert len(session.calls) == 2
    assert len(tokenizer.pairs) == 3
    assert tokenizer.pairs[0][0] == "buz saldırısı"
    assert tokenizer.pairs[0][1].startswith("[Sayfa: Page A | Bölüm: Mechanics] Alpha")
    feeds = session.calls[0]
    assert set(feeds) == {"input_ids", "attention_mask", "token_type_ids"}
    assert feeds["input_ids"].shape[0] == 2
    assert feeds["attention_mask"].shape == feeds["input_ids"].shape
    assert feeds["token_type_ids"].shape == feeds["input_ids"].shape
    assert session.calls[1]["input_ids"].shape[0] == 1


def test_reranker_loads_from_files_and_configures_tokenizer(tmp_path, monkeypatch) -> None:
    pytest.importorskip("tokenizers")
    pytest.importorskip("onnxruntime")
    (tmp_path / "model_quantized.onnx").write_bytes(b"fake")
    tokenizer = _FakeTokenizer()
    seen_dirs: list[str] = []

    class _FakeTokenizerFactory:
        @staticmethod
        def from_file(path: str):
            seen_dirs.append(path)
            return tokenizer

    monkeypatch.setattr("tokenizers.Tokenizer", _FakeTokenizerFactory)
    monkeypatch.setattr(
        "onnxruntime.InferenceSession",
        lambda path, providers=None: _FakeSession(lambda batch, call: [[0.0]] * batch),
    )
    reranker = Reranker(tmp_path, model_name="mock")
    assert seen_dirs == [str(tmp_path / "tokenizer.json")]
    assert tokenizer.truncation_max_length == 512
    assert tokenizer.padding_calls and tokenizer.padding_calls[0]["pad_token"] == "<pad>"
    assert reranker.input_names == {"input_ids", "attention_mask", "token_type_ids"}


def test_reranker_model_specs_and_env_override(monkeypatch) -> None:
    assert resolve_reranker_name() == "jina-reranker-v2-base-multilingual"
    assert resolve_reranker_name() in {
        "jina-reranker-v2-base-multilingual",
        "bge-reranker-v2-m3",
        "gte-multilingual-reranker-base",
    }
    assert _spec("BAAI/bge-reranker-v2-m3").repo == "onnx-community/bge-reranker-v2-m3-ONNX"
    assert _spec("gte").repo == "onnx-community/gte-multilingual-reranker-base"
    monkeypatch.setenv("EXILE_MENTOR_RERANKER_MODEL", "gte-multilingual-reranker-base")
    assert resolve_reranker_name() == "gte-multilingual-reranker-base"
    with pytest.raises(ValueError, match="Unknown reranker model"):
        resolve_reranker_name("no-such-model")


def test_jina_reranker_model_spec_license_and_env_override(monkeypatch) -> None:
    spec = _spec("jina-reranker-v2-base-multilingual")
    assert spec.name == "jina-reranker-v2-base-multilingual"
    assert spec.repo == "jinaai/jina-reranker-v2-base-multilingual"
    assert "CC BY-NC 4.0" in spec.license
    assert "non-commercial" in spec.license.lower()
    assert ("onnx/model_quantized.onnx", "model_quantized.onnx") in spec.files
    assert ("tokenizer.json", "tokenizer.json") in spec.files
    assert ("config.json", "config.json") in spec.files
    assert _spec("jinaai/jina-reranker-v2-base-multilingual").name == spec.name
    assert _spec("jina").name == spec.name
    monkeypatch.setenv(
        "EXILE_MENTOR_RERANKER_MODEL", "jina-reranker-v2-base-multilingual"
    )
    assert resolve_reranker_name() == "jina-reranker-v2-base-multilingual"


@pytest.mark.parametrize("shape", ["batch", "batch_1"])
def test_mock_onnx_session_without_token_type_ids_accepts_jina_logit_shapes(shape) -> None:
    np = pytest.importorskip("numpy")

    class _NoTypeIdsSession:
        """Mimics the Jina XLM-RoBERTa export: no token_type_ids input."""

        def __init__(self) -> None:
            self.calls: list[dict[str, object]] = []

        def get_inputs(self) -> list[SimpleNamespace]:
            return [
                SimpleNamespace(name="input_ids"),
                SimpleNamespace(name="attention_mask"),
            ]

        def run(self, _output_names, feeds):
            self.calls.append(feeds)
            batch = len(feeds["input_ids"])
            values = np.array([0.0, 1.0986122886681098][:batch], dtype=np.float32)
            if shape == "batch_1":
                return [values.reshape(-1, 1)]
            return [values]

    tokenizer = _FakeTokenizer()
    session = _NoTypeIdsSession()
    reranker = Reranker(
        Path("mock-jina"),
        tokenizer=tokenizer,
        session=session,
        model_name="jina-reranker-v2-base-multilingual",
        batch_size=2,
    )
    docs = [
        format_passage_for_reranker("Page A", "Mechanics", "Alpha passage"),
        format_passage_for_reranker("Page B", "Mechanics", "Beta passage"),
    ]
    scores = reranker.score("buz saldırısı", docs)

    assert scores == [pytest.approx(0.5, abs=1e-6), pytest.approx(0.75, abs=1e-6)]
    assert len(session.calls) == 1
    assert set(session.calls[0]) == {"input_ids", "attention_mask"}
    assert reranker.input_names == {"input_ids", "attention_mask"}


def test_hybrid_search_uses_reranker_on_wide_candidate_pool(full_corpus_paths) -> None:
    captured: dict[str, list[str]] = {}

    class _FakeReranker:
        model_name = "mock-reranker"

        def score(self, query: str, documents: list[str]) -> list[float]:
            captured["query"] = [query]
            captured["documents"] = list(documents)
            # Only the last RRF candidate gets a top rerank score (1.0); every
            # other candidate gets 0.0. Even with the 0.25 RRF term the last
            # candidate stays on top (0.75 > 0.25).
            return [1.0 if index == len(documents) - 1 else 0.0 for index in range(len(documents))]

    raw_query = "bossun tek atan buz saldırısından nasıl kurtulurum"
    paths = full_corpus_paths
    conn = connect_kb(paths)
    try:
        baseline = hybrid_search(
            conn,
            paths,
            raw_query,
            k=5,
            use_reranker=False,
        )
        reranked = hybrid_search(
            conn,
            paths,
            raw_query,
            k=5,
            reranker=_FakeReranker(),
        )
    finally:
        conn.close()

    assert baseline["retrieval"]["reranker_used"] is False
    assert baseline["retrieval"]["reranker_model"] is None
    assert baseline["retrieval"]["candidate_k"] == 25
    assert baseline["retrieval"]["top_candidates"] == 25
    assert all(item["rerank_score"] is None for item in baseline["results"])

    bridge_terms = reranked["bridge"]["bridge_terms"]
    assert "Freeze" in bridge_terms
    expected_query = build_reranker_query(raw_query, bridge_terms)
    assert reranked["retrieval"]["reranker_used"] is True
    assert reranked["retrieval"]["reranker_model"] == "mock-reranker"
    assert reranked["retrieval"]["reranker_error"] is None
    assert reranked["retrieval"]["reranker_query"] == expected_query
    assert reranked["retrieval"]["rerank_score_weight"] == pytest.approx(0.75)
    assert reranked["retrieval"]["rrf_norm_weight"] == pytest.approx(0.25)
    assert reranked["retrieval"]["rerank_candidates"] <= 25
    assert reranked["retrieval"]["rerank_candidates"] > 5
    assert len(captured["documents"]) == reranked["retrieval"]["rerank_candidates"]
    assert captured["query"] == [expected_query]
    assert all(doc.startswith("[Sayfa: ") and " | Bölüm: " in doc for doc in captured["documents"])

    top = reranked["results"][0]
    assert top["rerank_score"] == pytest.approx(1.0)
    assert top["final_score"] == pytest.approx(
        0.75 * top["rerank_score"] + 0.25 * top["rrf_norm_score"], abs=1e-6
    )
    assert format_passage_for_reranker(top["title"], top["section"], top["text"]) == (
        captured["documents"][-1]
    )
    assert all(isinstance(item["rerank_score"], float) for item in reranked["results"])
    assert all(
        "final_score" in item and "rrf_norm_score" in item for item in reranked["results"]
    )
    # Results follow the fused final_score order.
    final_scores = [item["final_score"] for item in reranked["results"]]
    assert final_scores == sorted(final_scores, reverse=True)
    # Page diversity still caps repeated chunks from one page after reranking.
    titles = [item["title"] for item in reranked["results"]]
    assert max(titles.count(title) for title in titles) <= 2 or len(set(titles)) < 3


def test_hybrid_search_reranker_query_stays_raw_for_pure_english(full_corpus_paths) -> None:
    captured: list[str] = []

    class _FakeReranker:
        model_name = "mock-reranker"

        def score(self, query: str, documents: list[str]) -> list[float]:
            captured.append(query)
            return [0.5] * len(documents)

    raw_query = "How does Energy Shield recharge work?"
    paths = full_corpus_paths
    conn = connect_kb(paths)
    try:
        result = hybrid_search(
            conn,
            paths,
            raw_query,
            k=3,
            reranker=_FakeReranker(),
        )
    finally:
        conn.close()
    assert result["bridge"]["bridge_terms"] == []
    assert result["retrieval"]["reranker_used"] is True
    assert result["retrieval"]["reranker_query"] == raw_query
    assert captured == [raw_query]


def test_fuse_reranker_scores_uses_075_rerank_and_025_normalized_rrf() -> None:
    candidates = [
        {"chunk_id": "a", "rrf_score": 0.10, "title": "A"},
        {"chunk_id": "b", "rrf_score": 0.06, "title": "B"},
        {"chunk_id": "c", "rrf_score": 0.02, "title": "C"},
    ]
    fused = _fuse_reranker_scores(candidates, [0.80, 0.90, 0.10])
    # rrf_norm: a=1.0, b=0.5, c=0.0
    # final: a=0.75*0.80+0.25*1.0=0.85, b=0.75*0.90+0.25*0.5=0.80, c=0.075
    # The RRF top hit stays first even though its reranker score is lower.
    assert [row["chunk_id"] for row in fused] == ["a", "b", "c"]
    assert [row["rrf_norm_score"] for row in fused] == [1.0, 0.5, 0.0]
    assert fused[0]["final_score"] == pytest.approx(0.85)
    assert fused[1]["final_score"] == pytest.approx(0.80)
    assert fused[2]["final_score"] == pytest.approx(0.075)
    for row in fused:
        assert row["final_score"] == pytest.approx(
            0.75 * row["rerank_score"] + 0.25 * row["rrf_norm_score"], abs=1e-6
        )
    # Degenerate RRF pool (all equal) yields rrf_norm 0 and orders by rerank.
    equal = [
        {"chunk_id": "x", "rrf_score": 0.05},
        {"chunk_id": "y", "rrf_score": 0.05},
    ]
    fused_equal = _fuse_reranker_scores(equal, [0.2, 0.8])
    assert [row["chunk_id"] for row in fused_equal] == ["y", "x"]
    assert all(row["rrf_norm_score"] == 0.0 for row in fused_equal)
    with pytest.raises(ValueError, match="reranker returned"):
        _fuse_reranker_scores(candidates, [0.5])


def test_hybrid_search_falls_back_gracefully_without_reranker_model(
    full_corpus_paths, monkeypatch
) -> None:
    def _missing(paths, model_name=None):
        raise RerankerUnavailable("model files missing")

    monkeypatch.setattr(retrieval, "_get_reranker", _missing)
    paths = full_corpus_paths
    conn = connect_kb(paths)
    try:
        result = hybrid_search(
            conn,
            paths,
            "How does Energy Shield recharge work?",
            k=5,
        )
        explicit_off = hybrid_search(
            conn,
            paths,
            "How does Energy Shield recharge work?",
            k=5,
            use_reranker=False,
        )
    finally:
        conn.close()

    assert result["retrieval"]["reranker_used"] is False
    assert result["retrieval"]["reranker_model"] is None
    assert "RerankerUnavailable" in (result["retrieval"]["reranker_error"] or "")
    assert result["retrieval"]["rerank_candidates"] == 0
    assert all(item["rerank_score"] is None for item in result["results"])
    assert any("degraded rerank" in note for note in result["notes"])
    # Same RRF ordering as an explicitly disabled reranker.
    assert [item["chunk_id"] for item in result["results"]] == [
        item["chunk_id"] for item in explicit_off["results"]
    ]
    assert explicit_off["retrieval"]["reranker_used"] is False
    assert explicit_off["retrieval"]["reranker_error"] is None
    assert not any("degraded rerank" in note for note in explicit_off["notes"])


def test_hybrid_search_falls_back_when_reranker_score_raises(full_corpus_paths) -> None:
    class _BrokenReranker:
        model_name = "broken"

        def score(self, query: str, documents: list[str]) -> list[float]:
            raise RuntimeError("onnx boom")

    paths = full_corpus_paths
    conn = connect_kb(paths)
    try:
        baseline = hybrid_search(conn, paths, "recharge", k=4, use_reranker=False)
        broken = hybrid_search(conn, paths, "recharge", k=4, reranker=_BrokenReranker())
    finally:
        conn.close()

    assert broken["retrieval"]["reranker_used"] is False
    assert broken["retrieval"]["reranker_model"] is None
    assert "RuntimeError: onnx boom" in (broken["retrieval"]["reranker_error"] or "")
    assert [item["chunk_id"] for item in broken["results"]] == [
        item["chunk_id"] for item in baseline["results"]
    ]
    assert all(item["rerank_score"] is None for item in broken["results"])
