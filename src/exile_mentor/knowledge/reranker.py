"""Optional offline ONNX cross-encoder reranker for the top RRF candidates.

The reranker re-scores ``(query, passage)`` pairs where the passage text is
prefixed with its page title and section, so a Turkish question can attend to
the English wiki page/section headings in the same cross-encoder pass.

It uses the optional ``[rag]`` dependencies only (``onnxruntime``, ``tokenizers``,
``numpy``) and caches quantized Hugging Face ONNX exports under
``<data_dir>/models/<model>/``. Nothing here imports PyTorch/transformers.

Model selection: ``EXILE_MENTOR_RERANKER_MODEL`` (default
``jina-reranker-v2-base-multilingual``; ``bge-reranker-v2-m3`` and the lighter
``gte-multilingual-reranker-base`` are also supported). If dependencies or
model files are missing the retrieval layer catches :class:`RerankerUnavailable`
and gracefully keeps the RRF ordering.

License note: ``jinaai/jina-reranker-v2-base-multilingual`` is published under
CC BY-NC 4.0 (Attribution-NonCommercial 4.0 International): it is suitable for
non-commercial use only and requires attribution to Jina AI. This project is a
non-commercial community project, so it is the default re-ranker. Commercial
deployments must pick ``bge-reranker-v2-m3`` or ``gte-multilingual-reranker-base``
(both Apache-2.0) instead.
"""

from __future__ import annotations

import json
import math
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from exile_mentor.config import Paths
from exile_mentor.knowledge.embedder import (
    HF_BASE,
    USER_AGENT,
    missing_rag_dependencies,
)

ENV_RERANKER_MODEL = "EXILE_MENTOR_RERANKER_MODEL"
DEFAULT_RERANKER_MODEL = "jina-reranker-v2-base-multilingual"
DEFAULT_MAX_LENGTH = 512
DEFAULT_BATCH_SIZE = 8
MODEL_FILENAME = "model_quantized.onnx"


@dataclass(frozen=True)
class RerankerSpec:
    name: str
    repo: str
    files: tuple[tuple[str, str], ...]  # (remote path, local filename)
    license: str


def _spec(name: str) -> RerankerSpec:
    key = " ".join(name.strip().lower().split())
    aliases = {
        "bge": "bge-reranker-v2-m3",
        "bge-reranker-v2-m3": "bge-reranker-v2-m3",
        "baai/bge-reranker-v2-m3": "bge-reranker-v2-m3",
        "onnx-community/bge-reranker-v2-m3-onnx": "bge-reranker-v2-m3",
        "gte": "gte-multilingual-reranker-base",
        "gte-reranker": "gte-multilingual-reranker-base",
        "gte-multilingual-reranker-base": "gte-multilingual-reranker-base",
        "alibaba-nlp/gte-multilingual-reranker-base": "gte-multilingual-reranker-base",
        "onnx-community/gte-multilingual-reranker-base": "gte-multilingual-reranker-base",
        "jina": "jina-reranker-v2-base-multilingual",
        "jina-reranker-v2": "jina-reranker-v2-base-multilingual",
        "jina-reranker-v2-base-multilingual": "jina-reranker-v2-base-multilingual",
        "jinaai/jina-reranker-v2-base-multilingual": "jina-reranker-v2-base-multilingual",
    }
    canonical = aliases.get(key, key)
    specs = {
        "bge-reranker-v2-m3": RerankerSpec(
            name="bge-reranker-v2-m3",
            repo="onnx-community/bge-reranker-v2-m3-ONNX",
            files=(
                ("tokenizer.json", "tokenizer.json"),
                ("config.json", "config.json"),
                ("onnx/model_quantized.onnx", MODEL_FILENAME),
            ),
            license="Apache-2.0 (BAAI/bge-reranker-v2-m3; onnx-community ONNX conversion)",
        ),
        "gte-multilingual-reranker-base": RerankerSpec(
            name="gte-multilingual-reranker-base",
            repo="onnx-community/gte-multilingual-reranker-base",
            files=(
                ("tokenizer.json", "tokenizer.json"),
                ("config.json", "config.json"),
                ("onnx/model_quantized.onnx", MODEL_FILENAME),
            ),
            license="Apache-2.0 (Alibaba-NLP/gte-multilingual-reranker-base; onnx-community ONNX conversion)",
        ),
        "jina-reranker-v2-base-multilingual": RerankerSpec(
            name="jina-reranker-v2-base-multilingual",
            repo="jinaai/jina-reranker-v2-base-multilingual",
            files=(
                ("tokenizer.json", "tokenizer.json"),
                ("config.json", "config.json"),
                ("onnx/model_quantized.onnx", MODEL_FILENAME),
            ),
            # Non-commercial only: CC BY-NC 4.0.
            license=(
                "CC BY-NC 4.0 (jinaai/jina-reranker-v2-base-multilingual) "
                "- non-commercial use only"
            ),
        ),
    }
    if canonical not in specs:
        raise ValueError(
            f"Unknown reranker model {name!r}. Supported: {', '.join(sorted(specs))}."
        )
    return specs[canonical]


def resolve_reranker_name(explicit: str | None = None) -> str:
    env_value = os.environ.get(ENV_RERANKER_MODEL)
    return _spec(explicit or env_value or DEFAULT_RERANKER_MODEL).name


class RerankerUnavailable(RuntimeError):
    """Raised when reranker dependencies, model files or the session cannot be used."""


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
    """Download tokenizer, config and the quantized ONNX reranker if missing."""
    import httpx

    notify = progress or (lambda _msg: None)
    spec = _spec(model_name or resolve_reranker_name())
    directory = model_dir(paths, spec.name)
    directory.mkdir(parents=True, exist_ok=True)
    for remote, local in spec.files:
        dest = directory / local
        if dest.exists() and dest.stat().st_size > 0:
            continue
        url = f"{HF_BASE}/{spec.repo}/resolve/main/{remote}"
        notify(f"downloading reranker {spec.name}/{local}")
        tmp = dest.with_suffix(dest.suffix + ".part")
        with httpx.Client(
            timeout=httpx.Timeout(600.0, connect=30.0),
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
        "files": [local for _, local in spec.files],
        "license": spec.license,
    }
    (directory / "model.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return directory


def format_passage_for_reranker(title: str | None, section: str | None, text: str | None) -> str:
    """Build the passage side of the cross-encoder pair.

    The title and section are kept in a simple bilingual-readable frame so the
    cross-encoder can match Turkish questions against English page headings.
    """
    clean_title = " ".join(str(title or "").split())
    clean_section = " ".join(str(section or "").split())
    clean_text = " ".join(str(text or "").split())
    header = f"[Sayfa: {clean_title} | Bölüm: {clean_section}]"
    return f"{header} {clean_text}".strip()


def build_reranker_query(query: str, bridge_terms: Sequence[str] | None) -> str:
    """Build the query side of the cross-encoder pair.

    Turkish/mixed queries that produced canonical English bridge terms get them
    appended in parentheses (``"Zırh Kırma (Armour)"``) so the multilingual
    cross-encoder can match English page headings directly. Pure English queries
    have no bridge terms and keep the raw query unchanged.
    """
    cleaned = " ".join(str(query or "").split()).strip()
    terms: list[str] = []
    seen: set[str] = set()
    for term in bridge_terms or []:
        value = " ".join(str(term or "").split()).strip()
        key = value.casefold()
        if not value or key in seen:
            continue
        seen.add(key)
        terms.append(value)
    if not terms:
        return cleaned
    suffix = f"({', '.join(terms)})"
    return f"{cleaned} {suffix}".strip()


def sigmoid(value: float) -> float:
    """Numerically stable logistic function mapping logits into [0, 1]."""
    clipped = max(min(float(value), 60.0), -60.0)
    return 1.0 / (1.0 + math.exp(-clipped))


class OnnxCrossEncoderReranker:
    """Minimal CPU cross-encoder reranker over ``onnxruntime`` + ``tokenizers``."""

    def __init__(
        self,
        directory: Path,
        *,
        model_name: str | None = None,
        max_length: int = DEFAULT_MAX_LENGTH,
        batch_size: int = DEFAULT_BATCH_SIZE,
        session: Any | None = None,
        tokenizer: Any | None = None,
    ) -> None:
        self.directory = Path(directory)
        self.model_name = model_name or self.directory.name
        self.max_length = int(max_length)
        self.batch_size = int(batch_size)
        if session is None or tokenizer is None:
            missing = missing_rag_dependencies()
            if missing:
                raise RerankerUnavailable(
                    "Missing RAG dependencies: "
                    + ", ".join(missing)
                    + ". Install with `pip install 'exile-mentor-mcp[rag]'`."
                )
        if tokenizer is None:
            from tokenizers import Tokenizer

            tokenizer = Tokenizer.from_file(str(self.directory / "tokenizer.json"))
            tokenizer.enable_truncation(max_length=self.max_length)
            self._configure_padding(tokenizer)
        if session is None:
            import onnxruntime as ort

            model_path = self.directory / MODEL_FILENAME
            if not model_path.exists():
                raise RerankerUnavailable(f"Reranker model file not found: {model_path}")
            session = ort.InferenceSession(
                str(model_path), providers=["CPUExecutionProvider"]
            )
        self.tokenizer = tokenizer
        self.session = session
        self.input_names = {item.name for item in self.session.get_inputs()}

    @staticmethod
    def _configure_padding(tokenizer: Any) -> None:
        pad_token = None
        pad_id = 0
        for candidate in ("<pad>", "[PAD]", "<|pad|>"):
            found = tokenizer.token_to_id(candidate)
            if found is not None:
                pad_token = candidate
                pad_id = int(found)
                break
        if pad_token is not None:
            tokenizer.enable_padding(pad_id=pad_id, pad_token=pad_token)
        else:
            tokenizer.enable_padding(pad_id=pad_id)

    def _configure_truncation(self, max_length: int) -> None:
        if hasattr(self.tokenizer, "enable_truncation"):
            self.tokenizer.enable_truncation(max_length=max_length)

    def _logits_from_output(self, output: Any) -> Any:
        import numpy as np

        array = np.asarray(output, dtype=np.float32)
        if array.ndim == 1:
            return array
        if array.ndim == 2:
            if array.shape[1] == 1:
                return array[:, 0]
            # Binary sequence-classification heads put the positive class last.
            return array[:, -1]
        if array.ndim >= 3:
            squeezed = np.squeeze(array, axis=1)
            if squeezed.ndim == 1:
                return squeezed
            return squeezed[:, -1]
        return array.reshape(-1)

    def score(
        self,
        query: str,
        documents: Sequence[str],
        *,
        batch_size: int | None = None,
        max_length: int | None = None,
    ) -> list[float]:
        """Return sigmoid-normalised relevance scores in ``[0, 1]`` for each document."""
        import numpy as np

        docs = [str(doc or "") for doc in documents]
        if not docs:
            return []
        effective_max_length = int(max_length or self.max_length)
        if effective_max_length != self.max_length:
            self.max_length = effective_max_length
            self._configure_truncation(effective_max_length)
        effective_batch = max(1, int(batch_size or self.batch_size))
        query_text = str(query or "")
        scores: list[float] = []
        for start in range(0, len(docs), effective_batch):
            batch_docs = docs[start : start + effective_batch]
            pairs = [(query_text, doc) for doc in batch_docs]
            encoded = self.tokenizer.encode_batch(pairs)
            ids = np.array([encoding.ids for encoding in encoded], dtype=np.int64)
            mask = np.array([encoding.attention_mask for encoding in encoded], dtype=np.int64)
            feeds: dict[str, Any] = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.input_names:
                type_ids = [
                    getattr(encoding, "type_ids", None) or [0] * len(encoding.ids)
                    for encoding in encoded
                ]
                feeds["token_type_ids"] = np.array(type_ids, dtype=np.int64)
            output = self.session.run(None, feeds)[0]
            logits = self._logits_from_output(output)
            for logit in np.asarray(logits).reshape(-1)[: len(batch_docs)]:
                scores.append(round(sigmoid(float(logit)), 6))
        return scores


# Backwards/forwards friendly alias used in docs and tests.
OnnxReranker = OnnxCrossEncoderReranker


def load_reranker(
    paths: Paths,
    model_name: str | None = None,
    *,
    progress: Callable[[str], None] | None = None,
    download: bool = True,
) -> OnnxCrossEncoderReranker:
    """Load the local ONNX reranker, optionally downloading missing files first.

    Retrieval calls this with ``download=False`` (via its cached loader) so a
    query never triggers a surprise model download; explicit download callers
    (CLI/setup/tests) can keep the default ``download=True``.
    """
    name = resolve_reranker_name(model_name)
    spec = _spec(name)
    if download:
        directory = ensure_model_files(paths, spec.name, progress=progress)
    else:
        directory = model_dir(paths, spec.name)
        if not model_files_present(paths, spec.name):
            raise RerankerUnavailable(
                f"Reranker model files for {spec.name} are missing under {directory}. "
                "Run `exile-mentor.ensure_model_files` (or load_reranker) once with network "
                "access to huggingface.co, or set EXILE_MENTOR_RERANKER_MODEL to a cached model."
            )
    return OnnxCrossEncoderReranker(directory, model_name=spec.name)


def reranker_status(paths: Paths, model_name: str | None = None) -> dict[str, Any]:
    try:
        name = resolve_reranker_name(model_name)
    except ValueError as exc:
        return {"available": False, "model": model_name, "error": str(exc)}
    missing = missing_rag_dependencies()
    present = model_files_present(paths, name)
    return {
        "available": present and not missing,
        "model": name,
        "model_dir": str(model_dir(paths, name)),
        "files_present": present,
        "missing_dependencies": missing,
    }
