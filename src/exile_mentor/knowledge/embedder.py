"""Local ONNX embeddings for hybrid retrieval (multilingual, no API key).

The default model is the quantized Snowflake Arctic Embed m v2.0 model (768
dimensions, Apache-2.0). It is downloaded once into the local data directory and
runs on CPU through ``onnxruntime`` + ``tokenizers``. The lighter E5 models
(``multilingual-e5-small`` 118 MB / 384 dims, ``-base``, ``-large``) remain
selectable with ``EXILE_MENTOR_EMBEDDING_MODEL`` / ``--model``.

Prefix/pooling conventions are model-specific and live on :class:`ModelSpec`:

* E5 models embed passages with ``"passage: "`` and queries with ``"query: "``;
  vectors are mean-pooled over token embeddings and L2 normalised.
* Snowflake Arctic Embed v2.0 uses ``"query: "`` only on queries and takes the
  passage text raw (no prefix); vectors are CLS-pooled (first token) and L2
  normalised (768 dimensions).

Optional dependencies (installed with ``exile-mentor-mcp[rag]``):
``onnxruntime``, ``tokenizers``, ``httpx`` (already a core dependency), ``numpy``.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from exile_mentor.config import Paths

ENV_EMBEDDING_MODEL = "EXILE_MENTOR_EMBEDDING_MODEL"
DEFAULT_EMBEDDING_MODEL = "snowflake-arctic-embed-m-v2.0"
HF_BASE = "https://huggingface.co"
USER_AGENT = "exile-mentor-mcp (+https://github.com/alikula37/exile-mentor-mcp)"


@dataclass(frozen=True)
class ModelSpec:
    name: str
    repo: str
    dim: int
    files: tuple[tuple[str, str], ...]  # (remote path, local filename)
    query_prefix: str = "query: "
    passage_prefix: str = "passage: "
    pooling: str = "mean"  # "mean" (E5) or "cls" (Snowflake Arctic Embed v2.0)
    license: str = ""


_E5_FILES = (
    ("tokenizer.json", "tokenizer.json"),
    ("config.json", "config.json"),
    ("onnx/model_quantized.onnx", "model_quantized.onnx"),
)
_E5_LICENSE = (
    "MIT (intfloat/multilingual-e5) / Apache-2.0 (Xenova ONNX export)"
)
_MODEL_SPECS: dict[str, ModelSpec] = {
    "multilingual-e5-small": ModelSpec(
        name="multilingual-e5-small",
        repo="Xenova/multilingual-e5-small",
        dim=384,
        files=_E5_FILES,
        license=_E5_LICENSE,
    ),
    "multilingual-e5-base": ModelSpec(
        name="multilingual-e5-base",
        repo="Xenova/multilingual-e5-base",
        dim=768,
        files=_E5_FILES,
        license=_E5_LICENSE,
    ),
    "multilingual-e5-large": ModelSpec(
        name="multilingual-e5-large",
        repo="Xenova/multilingual-e5-large",
        dim=1024,
        files=_E5_FILES,
        license=_E5_LICENSE,
    ),
    "snowflake-arctic-embed-m-v2.0": ModelSpec(
        name="snowflake-arctic-embed-m-v2.0",
        repo="Snowflake/snowflake-arctic-embed-m-v2.0",
        dim=768,
        files=_E5_FILES,
        query_prefix="query: ",
        passage_prefix="",
        pooling="cls",
        license="Apache-2.0 (Snowflake/snowflake-arctic-embed-m-v2.0)",
    ),
}


def _spec(name: str) -> ModelSpec:
    key = name.strip().lower()
    aliases = {
        "small": "multilingual-e5-small",
        "base": "multilingual-e5-base",
        "large": "multilingual-e5-large",
        "intfloat/multilingual-e5-small": "multilingual-e5-small",
        "intfloat/multilingual-e5-base": "multilingual-e5-base",
        "intfloat/multilingual-e5-large": "multilingual-e5-large",
        "xenova/multilingual-e5-small": "multilingual-e5-small",
        "xenova/multilingual-e5-base": "multilingual-e5-base",
        "xenova/multilingual-e5-large": "multilingual-e5-large",
        "arctic": "snowflake-arctic-embed-m-v2.0",
        "snowflake": "snowflake-arctic-embed-m-v2.0",
        "snowflake-arctic-embed-m-v2": "snowflake-arctic-embed-m-v2.0",
        "snowflake-arctic-embed-m-v2.0": "snowflake-arctic-embed-m-v2.0",
        "snowflake/snowflake-arctic-embed-m-v2.0": "snowflake-arctic-embed-m-v2.0",
    }
    canonical = aliases.get(key, key)
    if canonical not in _MODEL_SPECS:
        raise ValueError(
            f"Unknown embedding model {name!r}. Supported: {', '.join(sorted(_MODEL_SPECS))}."
        )
    return _MODEL_SPECS[canonical]


def resolve_model_name(explicit: str | None = None) -> str:
    import os

    return _spec(explicit or os.environ.get(ENV_EMBEDDING_MODEL) or DEFAULT_EMBEDDING_MODEL).name


class EmbeddingUnavailable(RuntimeError):
    """Raised when embedding dependencies, model files or the model itself cannot be used."""


def missing_rag_dependencies() -> list[str]:
    missing: list[str] = []
    for module in ("numpy", "onnxruntime", "tokenizers"):
        try:
            __import__(module)
        except Exception:  # noqa: BLE001 - any import error means unavailable
            missing.append(module)
    return missing


def rag_available() -> bool:
    return not missing_rag_dependencies()


def model_dir(paths: Paths, model_name: str) -> Path:
    return paths.models_dir / _spec(model_name).name


def model_files_present(paths: Paths, model_name: str) -> bool:
    directory = model_dir(paths, model_name)
    return all((directory / local).exists() for _, local in _spec(model_name).files)


def ensure_model_files(
    paths: Paths,
    model_name: str | None = None,
    *,
    progress: Callable[[str], None] | None = None,
) -> Path:
    """Download tokenizer, config and the quantized ONNX model if missing."""
    import httpx

    notify = progress or (lambda _msg: None)
    spec = _spec(model_name or resolve_model_name())
    directory = model_dir(paths, spec.name)
    directory.mkdir(parents=True, exist_ok=True)
    for remote, local in spec.files:
        dest = directory / local
        if dest.exists() and dest.stat().st_size > 0:
            continue
        url = f"{HF_BASE}/{spec.repo}/resolve/main/{remote}"
        notify(f"downloading {spec.name}/{local}")
        tmp = dest.with_suffix(dest.suffix + ".part")
        with httpx.Client(
            timeout=httpx.Timeout(300.0, connect=30.0),
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        ) as client:
            with client.stream("GET", url) as response:
                response.raise_for_status()
                with tmp.open("wb") as handle:
                    for chunk in response.iter_bytes(1 << 20):
                        handle.write(chunk)
        tmp.replace(dest)
    meta = {
        "model": spec.name,
        "repo": spec.repo,
        "dim": spec.dim,
        "query_prefix": spec.query_prefix,
        "passage_prefix": spec.passage_prefix,
        "pooling": spec.pooling,
        "license": spec.license,
    }
    (directory / "model.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return directory


class E5OnnxEmbedder:
    """Minimal multilingual ONNX embedder running quantized models on CPU.

    Despite the historical class name, prefix and pooling behaviour are passed
    per model so E5 and Snowflake Arctic Embed v2.0 share the same inference
    loop.
    """

    def __init__(
        self,
        directory: Path,
        dim: int,
        *,
        max_length: int = 512,
        query_prefix: str = "query: ",
        passage_prefix: str = "passage: ",
        pooling: str = "mean",
        session: Any | None = None,
        tokenizer: Any | None = None,
    ) -> None:
        if session is None or tokenizer is None:
            missing = missing_rag_dependencies()
            if missing:
                raise EmbeddingUnavailable(
                    "Missing RAG dependencies: "
                    + ", ".join(missing)
                    + ". Install with `pip install 'exile-mentor-mcp[rag]'`."
                )
        if pooling not in ("mean", "cls"):
            raise ValueError(f"Unsupported embedding pooling {pooling!r}.")
        self.dim = dim
        self.max_length = max_length
        self.query_prefix = query_prefix
        self.passage_prefix = passage_prefix
        self.pooling = pooling
        if tokenizer is None:
            from tokenizers import Tokenizer

            tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
            tokenizer.enable_truncation(max_length=max_length)
            tokenizer.enable_padding(pad_id=0, pad_token="<pad>")
        if session is None:
            import onnxruntime as ort

            model_path = directory / "model_quantized.onnx"
            if not model_path.exists():
                raise EmbeddingUnavailable(f"Embedding model file not found: {model_path}")
            session = ort.InferenceSession(
                str(model_path), providers=["CPUExecutionProvider"]
            )
        self.tokenizer = tokenizer
        self.session = session
        self.input_names = {i.name for i in self.session.get_inputs()}

    def prefix_for(self, kind: str) -> str:
        return self.query_prefix if kind == "query" else self.passage_prefix

    def embed(self, texts: list[str], *, kind: str = "passage", batch_size: int = 16) -> Any:
        import numpy as np

        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        prefix = self.prefix_for(kind)
        vectors: list[Any] = []
        for start in range(0, len(texts), batch_size):
            batch = [prefix + text for text in texts[start : start + batch_size]]
            encoded = self.tokenizer.encode_batch(batch)
            ids = np.array([e.ids for e in encoded], dtype=np.int64)
            mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
            feeds: dict[str, Any] = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.input_names:
                type_ids = [
                    getattr(encoding, "type_ids", None) or [0] * len(encoding.ids)
                    for encoding in encoded
                ]
                feeds["token_type_ids"] = np.array(type_ids, dtype=np.int64)
            output = np.asarray(self.session.run(None, feeds)[0], dtype=np.float32)
            if output.ndim == 2:
                # Model already emits one pooled vector per input.
                pooled = output
            elif self.pooling == "cls":
                # CLS pooling uses the first token ([CLS]/<s>) of the last hidden state.
                pooled = output[:, 0, :]
            else:
                mask_f = mask[..., None].astype(np.float32)
                pooled = (output * mask_f).sum(axis=1) / np.clip(mask_f.sum(axis=1), 1e-9, None)
            norms = np.linalg.norm(pooled, axis=1, keepdims=True)
            vectors.append((pooled / np.clip(norms, 1e-12, None)).astype(np.float32))
        return np.concatenate(vectors, axis=0)


def load_embedder(
    paths: Paths,
    model_name: str | None = None,
    *,
    progress: Callable[[str], None] | None = None,
) -> E5OnnxEmbedder:
    name = model_name or resolve_model_name()
    spec = _spec(name)
    directory = ensure_model_files(paths, spec.name, progress=progress)
    return E5OnnxEmbedder(
        directory,
        spec.dim,
        query_prefix=spec.query_prefix,
        passage_prefix=spec.passage_prefix,
        pooling=spec.pooling,
    )
