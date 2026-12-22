"""Friendly health checks for first-run users (``exile-mentor doctor``)."""

from __future__ import annotations

import os
import sys
from typing import Any

from exile_mentor.config import Paths, resolve_paths
from exile_mentor.data.fetch import load_manifest
from exile_mentor.data.queries import DataNotReadyError, connect, get_data_status
from exile_mentor.install import RAG_INSTALL_HINT, missing_rag_extra_dependencies
from exile_mentor.knowledge.retrieval import get_knowledge_status
from exile_mentor.refresh import local_staleness


def _rag_dependencies_ok() -> tuple[bool, str]:
    failures = missing_rag_extra_dependencies()
    if failures:
        return False, "lexical-only mod (yüklenemeyen: " + ", ".join(failures) + ")"
    return True, "dense RAG bağımlılıkları kurulu ve yüklendi"


def _check(name: str, status: str, detail: str, fix: str | None = None) -> dict[str, Any]:
    return {"name": name, "status": status, "detail": detail, "fix": fix}


def run_doctor(paths: Paths | None = None, *, data_dir: str | None = None) -> dict[str, Any]:
    resolved = paths or resolve_paths(data_dir)
    checks: list[dict[str, Any]] = []
    py = sys.version_info
    checks.append(
        _check(
            "python",
            "ok" if py >= (3, 11) else "error",
            f"{py.major}.{py.minor}.{py.micro} ({sys.executable})",
            "Python 3.11+ kurun." if py < (3, 11) else None,
        )
    )
    checks.append(
        _check(
            "data_dir",
            "ok" if resolved.root.exists() else "warn",
            str(resolved.root),
            None if resolved.root.exists() else "exile-mentor setup",
        )
    )
    env_dir = os.environ.get("EXILE_MENTOR_DATA_DIR")
    checks.append(
        _check(
            "env",
            "info",
            f"EXILE_MENTOR_DATA_DIR={env_dir}" if env_dir else "env override yok (varsayılan veri dizini)",
        )
    )
    manifest = load_manifest(resolved)
    checks.append(
        _check(
            "repoe_manifest",
            "ok" if manifest else "warn",
            f"RePoE {manifest.version} · {manifest.fetched_at}" if manifest else "RePoE manifest yok",
            None if manifest else "exile-mentor setup",
        )
    )
    db_status: dict[str, Any] | None = None
    if resolved.db.exists():
        try:
            conn = connect(resolved)
        except DataNotReadyError as exc:
            checks.append(_check("game_db", "error", str(exc), "exile-mentor setup"))
        else:
            try:
                db_status = get_data_status(conn)
            finally:
                conn.close()
            checks.append(
                _check(
                    "game_db",
                    "ok",
                    f"schema v{db_status['schema_version']} · data {db_status['data_version']} · "
                    f"{db_status['counts'].get('mods', 0)} mod · {db_status['counts'].get('base_items', 0)} base",
                )
            )
    else:
        checks.append(_check("game_db", "warn", "oyun verisi kernel'i yok", "exile-mentor setup"))
    kb = get_knowledge_status(resolved)
    if kb.get("ready"):
        checks.append(
            _check(
                "knowledge",
                "ok",
                f"{kb.get('documents')} doküman · {kb.get('chunks')} chunk · "
                f"boss {(kb.get('bosses') or {}).get('count', 0)} · mode {kb.get('mode')}",
            )
        )
    else:
        checks.append(
            _check(
                "knowledge",
                "warn",
                str(kb.get("hint") or "bilgi korpusu yok"),
                "exile-mentor setup",
            )
        )
    rag_ok, rag_detail = _rag_dependencies_ok()
    kb_ready = bool(kb.get("ready"))
    kb_hybrid = (
        kb_ready
        and kb.get("mode") == "hybrid"
        and int(kb.get("vectors") or 0) > 0
        and bool(kb.get("vector_index_present"))
    )
    if not rag_ok:
        rag_status = "info"
        rag_fix: str | None = (
            f"Dense RAG için: {RAG_INSTALL_HINT} "
            "(Windows Application Control native DLL'i engelleyebilir); ardından "
            "`exile-mentor setup --with-embeddings` veya mevcut veriyle "
            "`exile-mentor build-knowledge --offline`."
        )
    elif kb_ready and not kb_hybrid:
        rag_status = "warn"
        rag_detail = "dense RAG bağımlılıkları kurulu; knowledge korpusu lexical-only (vektör index yok)"
        rag_fix = (
            "Dense retrieval için: exile-mentor setup --with-embeddings "
            "(veya mevcut veriyle exile-mentor build-knowledge --offline)."
        )
    else:
        rag_status = "ok"
        rag_fix = None if kb_ready else "Dense retrieval için: exile-mentor setup --with-embeddings"
    checks.append(_check("rag_extra", rag_status, rag_detail, rag_fix))
    if resolved.db.exists() or resolved.kb_db.exists():
        try:
            local = local_staleness(resolved)
            stale_layers = local.get("stale_layers") or []
            if stale_layers:
                detail = f"yerel=stale · stale={stale_layers}"
            elif local.get("overall") == "unknown":
                detail = "yerel tutarlı (stale yok) · upstream kontrolü: exile-mentor refresh --check"
            else:
                detail = f"yerel={local.get('overall')} · stale=[]"
            checks.append(
                _check(
                    "freshness",
                    "ok" if local.get("overall") in ("fresh", "unknown") else "warn",
                    detail,
                    "exile-mentor refresh --check",
                )
            )
        except Exception as exc:  # noqa: BLE001
            checks.append(_check("freshness", "info", f"kontrol edilemedi: {type(exc).__name__}"))
    statuses = {item["status"] for item in checks}
    return {
        "ok": "error" not in statuses,
        "data_dir": str(resolved.root),
        "checks": checks,
        "hints": [item["fix"] for item in checks if item.get("fix")],
    }
