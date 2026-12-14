"""Local ONNX embeddings for hybrid retrieval (E5 family, no API key).

The default model is the quantized multilingual E5 small model (118 MB, 384
dimensions) exported to ONNX by Xenova. It is downloaded once into the local
data directory and runs on CPU through ``onnxruntime`` + ``tokenizers``.

E5 convention: passages are embedded with the ``"passage: "`` prefix and queries
with ``"query: "``; vectors are mean-pooled over token embeddings and L2
normalised.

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
DEFAULT_EMBEDDING_MODEL = "multilingual-e5-small"
HF_BASE = "https://huggingface.co"
USER_AGENT = "exile-mentor-mcp (+https://github.com/alikula37/exile-mentor-mcp)"


@dataclass(frozen=True)
class ModelSpec:
    name: str
    repo: str
    dim: int
    files: tuple[tuple[str, str], ...]  # (remote path, local filename)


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
    }
    canonical = aliases.get(key, key)
    dims = {
        "multilingual-e5-small": 384,
        "multilingual-e5-base": 768,
        "multilingual-e5-large": 1024,
    }
    if canonical not in dims:
        raise ValueError(
            f"Unknown embedding model {name!r}. Supported: {', '.join(sorted(dims))}."
        )
    files = (
        ("tokenizer.json", "tokenizer.json"),
        ("config.json", "config.json"),
        ("onnx/model_quantized.onnx", "model_quantized.onnx"),
    )
    return ModelSpec(
        name=canonical,
        repo=f"Xenova/{canonical}",
        dim=dims[canonical],
        files=files,
    )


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
        "license": "MIT (intfloat/multilingual-e5) / Apache-2.0 (Xenova ONNX export)",
    }
    (directory / "model.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return directory


class E5OnnxEmbedder:
    """Minimal E5 embedder running the quantized ONNX model on CPU."""

    def __init__(self, directory: Path, dim: int, *, max_length: int = 512) -> None:
        missing = missing_rag_dependencies()
        if missing:
            raise EmbeddingUnavailable(
                "Missing RAG dependencies: "
                + ", ".join(missing)
                + ". Install with `pip install 'exile-mentor-mcp[rag]'`."
            )
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.dim = dim
        self.max_length = max_length
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=max_length)
        self.tokenizer.enable_padding(pad_id=0, pad_token="<pad>")
        self.session = ort.InferenceSession(
            str(directory / "model_quantized.onnx"), providers=["CPUExecutionProvider"]
        )
        self.input_names = {i.name for i in self.session.get_inputs()}

    def embed(self, texts: list[str], *, kind: str = "passage", batch_size: int = 16) -> Any:
        import numpy as np

        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        prefix = "query: " if kind == "query" else "passage: "
        vectors: list[Any] = []
        for start in range(0, len(texts), batch_size):
            batch = [prefix + text for text in texts[start : start + batch_size]]
            encoded = self.tokenizer.encode_batch(batch)
            ids = np.array([e.ids for e in encoded], dtype=np.int64)
            mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
            feeds: dict[str, Any] = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.input_names:
                feeds["token_type_ids"] = np.zeros_like(ids)
            output = self.session.run(None, feeds)[0]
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
    return E5OnnxEmbedder(directory, spec.dim)
