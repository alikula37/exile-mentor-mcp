from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from exile_mentor.config import resolve_paths
from exile_mentor.knowledge.embedder import (
    DEFAULT_EMBEDDING_MODEL,
    E5OnnxEmbedder,
    _spec,
    model_dir,
    resolve_model_name,
)


class _FakeEncoding:
    def __init__(self, ids: list[int], mask: list[int], type_ids: list[int]) -> None:
        self.ids = ids
        self.attention_mask = mask
        self.type_ids = type_ids


class _FakeTokenizer:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def encode_batch(self, texts: list[str]) -> list[_FakeEncoding]:
        self.texts.extend(texts)
        encodings = []
        for text in texts:
            length = max(1, min(len(text), 2))
            ids = [1 + (ord(ch) % 5) for ch in text[:length]]
            encodings.append(
                _FakeEncoding(
                    ids=ids,
                    mask=[1] * len(ids),
                    type_ids=[0] * len(ids),
                )
            )
        return encodings


class _FakeSession:
    """Returns a per-token hidden state so pooling behaviour is observable."""

    def __init__(self, *, include_token_type_ids: bool = False) -> None:
        self.include_token_type_ids = include_token_type_ids
        self.calls: list[dict[str, object]] = []

    def get_inputs(self) -> list[SimpleNamespace]:
        inputs = [
            SimpleNamespace(name="input_ids"),
            SimpleNamespace(name="attention_mask"),
        ]
        if self.include_token_type_ids:
            inputs.append(SimpleNamespace(name="token_type_ids"))
        return inputs

    def run(self, _output_names, feeds):
        import numpy as np

        self.calls.append(feeds)
        ids = feeds["input_ids"]
        batch, length = ids.shape
        # First token gets [3, 4]; every later token gets [1, 0] so CLS pooling
        # and mean pooling produce visibly different directions.
        output = np.zeros((batch, length, 2), dtype=np.float32)
        output[:, 0, :] = [3.0, 4.0]
        if length > 1:
            output[:, 1:, :] = [1.0, 0.0]
        return [output]


def test_default_embedding_spec_is_arctic_v2() -> None:
    spec = _spec(DEFAULT_EMBEDDING_MODEL)
    assert spec.repo == "Snowflake/snowflake-arctic-embed-m-v2.0"
    assert spec.dim == 768
    assert spec.query_prefix == "query: "
    assert spec.passage_prefix == ""
    assert spec.pooling == "cls"


def test_e5_spec_keeps_prefixes_and_mean_pooling() -> None:
    spec = _spec("multilingual-e5-small")
    assert spec.repo == "Xenova/multilingual-e5-small"
    assert spec.dim == 384
    assert spec.query_prefix == "query: "
    assert spec.passage_prefix == "passage: "
    assert spec.pooling == "mean"


def test_snowflake_arctic_spec_uses_query_only_prefix_and_cls_pooling() -> None:
    spec = _spec("snowflake-arctic-embed-m-v2.0")
    assert spec.name == "snowflake-arctic-embed-m-v2.0"
    assert spec.repo == "Snowflake/snowflake-arctic-embed-m-v2.0"
    assert spec.dim == 768
    assert spec.query_prefix == "query: "
    assert spec.passage_prefix == ""
    assert spec.pooling == "cls"
    assert "Apache-2.0" in spec.license
    assert ("onnx/model_quantized.onnx", "model_quantized.onnx") in spec.files
    assert ("tokenizer.json", "tokenizer.json") in spec.files
    assert ("config.json", "config.json") in spec.files
    assert _spec("Snowflake/snowflake-arctic-embed-m-v2.0").name == spec.name
    assert _spec("arctic").name == spec.name


def test_embedding_model_env_override(monkeypatch) -> None:
    monkeypatch.setenv(
        "EXILE_MENTOR_EMBEDDING_MODEL", "snowflake-arctic-embed-m-v2.0"
    )
    assert resolve_model_name() == "snowflake-arctic-embed-m-v2.0"
    with pytest.raises(ValueError, match="Unknown embedding model"):
        resolve_model_name("no-such-model")


def test_model_dir_uses_canonical_name(tmp_path) -> None:
    paths = resolve_paths(tmp_path)
    assert model_dir(paths, "arctic").name == "snowflake-arctic-embed-m-v2.0"


def test_snowflake_embed_applies_query_prefix_only_on_queries_and_cls_pooling() -> None:
    pytest.importorskip("numpy")
    spec = _spec("snowflake-arctic-embed-m-v2.0")
    tokenizer = _FakeTokenizer()
    session = _FakeSession()
    embedder = E5OnnxEmbedder(
        Path("mock-embedder"),
        spec.dim,
        query_prefix=spec.query_prefix,
        passage_prefix=spec.passage_prefix,
        pooling=spec.pooling,
        session=session,
        tokenizer=tokenizer,
    )

    passage_vecs = embedder.embed(["Passage text"], kind="passage")
    query_vecs = embedder.embed(["Sorgu metni"], kind="query")

    assert tokenizer.texts == ["Passage text", "query: Sorgu metni"]
    assert embedder.prefix_for("passage") == ""
    assert embedder.prefix_for("query") == "query: "
    # CLS pooling takes the first token vector [3, 4] -> unit [0.6, 0.8].
    assert passage_vecs.shape == (1, 2)
    assert passage_vecs[0] == pytest.approx([0.6, 0.8], abs=1e-5)
    assert query_vecs[0] == pytest.approx([0.6, 0.8], abs=1e-5)
    for feeds in session.calls:
        assert set(feeds) == {"input_ids", "attention_mask"}


def test_e5_embed_keeps_passage_prefix_and_mean_pooling() -> None:
    pytest.importorskip("numpy")
    spec = _spec("multilingual-e5-small")
    tokenizer = _FakeTokenizer()
    session = _FakeSession(include_token_type_ids=True)
    embedder = E5OnnxEmbedder(
        Path("mock-embedder"),
        spec.dim,
        query_prefix=spec.query_prefix,
        passage_prefix=spec.passage_prefix,
        pooling=spec.pooling,
        session=session,
        tokenizer=tokenizer,
    )

    embedder.embed(["abc", "de"], kind="passage")
    embedder.embed(["sorgu"], kind="query")

    assert tokenizer.texts == ["passage: abc", "passage: de", "query: sorgu"]
    # Mean of [3,4] and [1,0] -> [2,2] -> unit [0.7071, 0.7071].
    vectors = embedder.embed(["ab"], kind="passage")
    assert vectors[0] == pytest.approx([0.70710678, 0.70710678], abs=1e-5)
    assert set(session.calls[0]) == {"input_ids", "attention_mask", "token_type_ids"}


def test_embed_accepts_already_pooled_2d_output() -> None:
    np = pytest.importorskip("numpy")

    class _PooledSession:
        def get_inputs(self):
            return [SimpleNamespace(name="input_ids"), SimpleNamespace(name="attention_mask")]

        def run(self, _output_names, feeds):
            return [np.array([[0.0, 5.0]], dtype=np.float32)]

    embedder = E5OnnxEmbedder(
        Path("mock-embedder"),
        2,
        pooling="cls",
        session=_PooledSession(),
        tokenizer=_FakeTokenizer(),
    )
    vectors = embedder.embed(["x"], kind="passage")
    assert vectors.shape == (1, 2)
    assert vectors[0] == pytest.approx([0.0, 1.0], abs=1e-6)


def test_embed_empty_input_returns_empty_matrix() -> None:
    pytest.importorskip("numpy")
    embedder = E5OnnxEmbedder(
        Path("mock-embedder"),
        4,
        session=_FakeSession(),
        tokenizer=_FakeTokenizer(),
    )
    vectors = embedder.embed([], kind="query")
    assert vectors.shape == (0, 4)
