"""LanceDB wrapper for the local dense-vector index (optional RAG extra)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

TABLE_NAME = "chunks"


class VectorStoreUnavailable(RuntimeError):
    """Raised when LanceDB is not installed or the vector index has not been built."""


def vector_dependencies_available() -> bool:
    try:
        import lancedb  # noqa: F401
        import numpy  # noqa: F401
        import pyarrow  # noqa: F401

        return True
    except Exception:  # noqa: BLE001 - any import failure means the extra is unavailable
        return False


class VectorStore:
    """Small read/write wrapper around a single LanceDB table named ``chunks``."""

    def __init__(self, directory: Path, table_name: str = TABLE_NAME) -> None:
        self.directory = directory
        self.table_name = table_name

    def _connect(self) -> Any:
        try:
            import lancedb
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreUnavailable(
                "LanceDB is not installed. Install the optional extra: "
                "`pip install 'exile-mentor-mcp[rag]'`."
            ) from exc
        self.directory.mkdir(parents=True, exist_ok=True)
        return lancedb.connect(str(self.directory))

    def exists(self) -> bool:
        if not self.directory.exists():
            return False
        try:
            db = self._connect()
        except VectorStoreUnavailable:
            return False
        try:
            return bool(db.table_exists(self.table_name))
        except Exception:  # noqa: BLE001 - older/newer API differences
            return (self.directory / f"{self.table_name}.lance").exists()

    def write(self, rows: list[dict[str, Any]], vectors: Any) -> int:
        """Replace the table with ``rows`` + L2-normalised float32 ``vectors``."""
        import numpy as np
        import pyarrow as pa

        if len(rows) != len(vectors):
            raise ValueError("rows and vectors must have the same length")
        if not rows:
            raise ValueError("Cannot write an empty vector table")
        matrix = np.asarray(vectors, dtype=np.float32)
        dim = int(matrix.shape[1])
        columns = ["chunk_id", "doc_id", "title", "source", "url", "license", "section", "text"]
        fields = [pa.field(name, pa.string()) for name in columns]
        fields.append(pa.field("vector", pa.list_(pa.float32(), dim)))
        arrays = [pa.array([str(row.get(name) or "") for row in rows], type=pa.string()) for name in columns]
        flat = pa.array(matrix.reshape(-1), type=pa.float32())
        arrays.append(pa.FixedSizeListArray.from_arrays(flat, dim))
        table = pa.Table.from_arrays(arrays, schema=pa.schema(fields))
        db = self._connect()
        db.create_table(self.table_name, data=table, mode="overwrite")
        return len(rows)

    def search(
        self,
        query_vector: Any,
        *,
        limit: int = 8,
        source: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return the nearest chunks by cosine similarity (``similarity`` in [0, 1]-ish)."""
        if not self.exists():
            raise VectorStoreUnavailable(
                "Vector index not found. Run `exile-mentor build-knowledge` with the RAG extra installed."
            )
        import numpy as np

        db = self._connect()
        table = db.open_table(self.table_name)
        query = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        search = table.search(query.tolist()).distance_type("cosine").limit(int(limit))
        if source:
            escaped = source.replace("'", "''")
            search = search.where(f"source = '{escaped}'", prefilter=True)
        rows = search.to_list()
        results: list[dict[str, Any]] = []
        for row in rows:
            distance = float(row.get("_distance", 1.0))
            row = dict(row)
            row.pop("_distance", None)
            row["similarity"] = round(1.0 - distance, 6)
            results.append(row)
        return results
