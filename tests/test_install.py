from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

import httpx
import pytest
import respx

from exile_mentor import doctor, install
from exile_mentor.config import resolve_paths
from exile_mentor.doctor import run_doctor
from exile_mentor.knowledge import embedder as embedder_module
from exile_mentor.knowledge.corpus import KnowledgeSummary, build_knowledge


def _pack_bytes(paths) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.write(paths.db, arcname="exile_mentor.sqlite")
        archive.write(paths.kb_db, arcname="knowledge.sqlite")
        if paths.manifest.exists():
            archive.write(paths.manifest, arcname="repoe_manifest.json")
    return buffer.getvalue()


def test_latest_data_pack_asset_prefers_pack_and_checksum() -> None:
    with respx.mock:
        respx.get("https://api.github.com/repos/alikula37/exile-mentor-mcp/releases").mock(
            return_value=httpx.Response(
                200,
                json=[
                    {
                        "tag_name": "v0.1.9",
                        "html_url": "https://github.com/alikula37/exile-mentor-mcp/releases/tag/v0.1.9",
                        "assets": [
                            {
                                "name": "exile-mentor-data-0.1.9.zip",
                                "browser_download_url": "https://example.invalid/no-checksum.zip",
                            },
                        ],
                    },
                    {
                        "tag_name": "v0.2.0",
                        "html_url": "https://github.com/alikula37/exile-mentor-mcp/releases/tag/v0.2.0",
                        "assets": [
                            {
                                "name": "exile-mentor-data-0.2.0.zip",
                                "browser_download_url": "https://example.invalid/pack.zip",
                            },
                            {
                                "name": "exile-mentor-data-0.2.0.zip.sha256",
                                "browser_download_url": "https://example.invalid/pack.zip.sha256",
                            },
                        ],
                    },
                ],
            )
        )
        asset = install.latest_data_pack_asset()
    assert asset is not None
    assert asset.name == "exile-mentor-data-0.2.0.zip"
    assert asset.checksum_url == "https://example.invalid/pack.zip.sha256"
    assert asset.version == "0.2.0"


def test_latest_data_pack_asset_env_override(monkeypatch) -> None:
    monkeypatch.setenv(
        install.PACK_URL_ENV,
        "http://127.0.0.1:9999/exile-mentor-data-0.2.0.zip",
    )
    monkeypatch.delenv(install.PACK_SHA256_URL_ENV, raising=False)
    asset = install.latest_data_pack_asset()
    assert asset is not None
    assert asset.name == "exile-mentor-data-0.2.0.zip"
    assert asset.url == "http://127.0.0.1:9999/exile-mentor-data-0.2.0.zip"
    assert asset.checksum_url == "http://127.0.0.1:9999/exile-mentor-data-0.2.0.zip.sha256"
    assert asset.version == "0.2.0"


def test_download_data_pack_verifies_and_installs(synthetic_db_paths, tmp_path) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    payload = _pack_bytes(synthetic_db_paths)
    digest = hashlib.sha256(payload).hexdigest()
    target = resolve_paths(tmp_path / "target")
    with respx.mock:
        respx.get("https://example.invalid/pack.zip").mock(
            return_value=httpx.Response(200, content=payload)
        )
        respx.get("https://example.invalid/pack.zip.sha256").mock(
            return_value=httpx.Response(200, text=f"{digest}  pack.zip\n")
        )
        result = install.download_data_pack(
            target,
            asset=install.DataPackAsset(
                name="exile-mentor-data-0.2.0.zip",
                url="https://example.invalid/pack.zip",
                checksum_url="https://example.invalid/pack.zip.sha256",
                version="0.2.0",
                release_url=None,
            ),
        )
    assert result is not None
    assert result["sha256"] == digest
    assert target.db.exists() and target.kb_db.exists()
    assert target.manifest.exists()
    from exile_mentor.data.queries import connect

    conn = connect(target)
    conn.close()


def test_download_data_pack_rejects_bad_checksum(synthetic_db_paths, tmp_path) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    payload = _pack_bytes(synthetic_db_paths)
    target = resolve_paths(tmp_path / "target")
    with respx.mock:
        respx.get("https://example.invalid/pack.zip").mock(
            return_value=httpx.Response(200, content=payload)
        )
        respx.get("https://example.invalid/pack.zip.sha256").mock(
            return_value=httpx.Response(200, text="0" * 64 + "  pack.zip\n")
        )
        try:
            install.download_data_pack(
                target,
                asset=install.DataPackAsset(
                    name="pack.zip",
                    url="https://example.invalid/pack.zip",
                    checksum_url="https://example.invalid/pack.zip.sha256",
                    version="0.2.0",
                    release_url=None,
                ),
            )
        except ValueError as exc:
            assert "checksum" in str(exc)
        else:
            raise AssertionError("bad checksum should fail")


def test_download_data_pack_requires_checksum(synthetic_db_paths, tmp_path) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    target = resolve_paths(tmp_path / "target")
    try:
        install.download_data_pack(
            target,
            asset=install.DataPackAsset(
                name="pack.zip",
                url="https://example.invalid/pack.zip",
                checksum_url=None,
                version=None,
                release_url=None,
            ),
        )
    except ValueError as exc:
        assert "sha256" in str(exc)
    else:
        raise AssertionError("missing checksum should fail")
    assert not target.db.exists()


def test_export_data_pack_contains_databases_and_checksum(synthetic_db_paths, tmp_path) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    result = install.export_data_pack(synthetic_db_paths, tmp_path / "dist", version="0.2.0")
    pack = Path(result["path"])
    assert pack.exists()
    with zipfile.ZipFile(pack) as archive:
        assert {
            "exile_mentor.sqlite",
            "knowledge.sqlite",
            "repoe_manifest.json",
            "DATA_PACK.json",
        } <= set(archive.namelist())
        manifest = json.loads(archive.read("DATA_PACK.json"))
        assert manifest["data_version"] == "9.9.9"
    checksum = Path(result["checksum_path"]).read_text(encoding="utf-8")
    assert result["sha256"] in checksum


def test_setup_falls_back_to_local_build(monkeypatch, tmp_path) -> None:
    target = resolve_paths(tmp_path / "target")
    called = {}

    def fake_build(paths, **kwargs):
        called["paths"] = paths
        return {"source": "local_build", "data_version": "9.9.9", "knowledge": {"documents": 1}}

    monkeypatch.setattr(install, "build_data_locally", fake_build)
    result = install.setup_data(target, download=False)
    assert result["ready"] is True
    assert result["source"] == "local_build"
    assert called["paths"] == target


def test_doctor_reports_checks(synthetic_db_paths) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    report = run_doctor(synthetic_db_paths)
    assert report["data_dir"] == str(synthetic_db_paths.root)
    names = {item["name"] for item in report["checks"]}
    assert {"python", "game_db", "knowledge", "freshness"} <= names
    assert any(item["name"] == "knowledge" and item["status"] == "ok" for item in report["checks"])


def _hybrid_summary(*, mode: str = "hybrid", error: str | None = None) -> KnowledgeSummary:
    hybrid = mode == "hybrid"
    return KnowledgeSummary(
        kb_path=Path("knowledge.sqlite"),
        built_at="2026-01-01T00:00:00Z",
        duration_s=0.0,
        kb_bytes=1,
        documents=1,
        chunks=1,
        wiki_documents=0,
        glossary_documents=1,
        vectors=1 if hybrid else 0,
        embedding_model="multilingual-e5-small" if hybrid else None,
        embedding_error=error,
        mode=mode,
        bosses=0,
    )


def _check(report: dict, name: str) -> dict:
    return next(item for item in report["checks"] if item["name"] == name)


def test_setup_with_embeddings_fails_fast_without_rag_extra(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(
        install, "missing_rag_extra_dependencies", lambda: ["lancedb", "onnxruntime"]
    )

    def fail(*_args, **_kwargs):
        raise AssertionError("setup must not download or build when the RAG extra is missing")

    monkeypatch.setattr(install, "download_data_pack", fail)
    monkeypatch.setattr(install, "build_data_locally", fail)
    with pytest.raises(RuntimeError, match=r"exile-mentor-mcp\[rag\]"):
        install.setup_data(resolve_paths(tmp_path / "target"), no_embeddings=False)


def test_setup_with_embeddings_rebuilds_existing_lexical_knowledge(
    monkeypatch, synthetic_db_paths
) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    monkeypatch.setattr(install, "missing_rag_extra_dependencies", lambda: [])

    def unexpected_download(*_args, **_kwargs):
        raise AssertionError("existing game data must be kept; no data pack download expected")

    monkeypatch.setattr(install, "download_data_pack", unexpected_download)
    called: dict = {}

    def fake_hybrid(paths, *, model_name, progress, embedder=None):
        called.update(paths=paths, model_name=model_name, embedder=embedder)
        return _hybrid_summary().to_dict()

    monkeypatch.setattr(install, "_build_hybrid_knowledge", fake_hybrid)
    result = install.setup_data(
        synthetic_db_paths, no_embeddings=False, model_name="multilingual-e5-base"
    )
    assert result["source"] == "knowledge_rebuild"
    assert result["ready"] is True
    assert result["knowledge"]["mode"] == "hybrid"
    assert called["paths"] == synthetic_db_paths
    assert called["model_name"] == "multilingual-e5-base"


def test_setup_with_embeddings_keeps_existing_hybrid_knowledge(
    monkeypatch, synthetic_db_paths
) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    monkeypatch.setattr(install, "missing_rag_extra_dependencies", lambda: [])
    monkeypatch.setattr(
        install,
        "get_knowledge_status",
        lambda _paths: {
            "ready": True,
            "mode": "hybrid",
            "vectors": 3,
            "vector_index_present": True,
            "embedding_model": "snowflake-arctic-embed-m-v2.0",
            "documents": 1,
            "chunks": 3,
            "bosses": {"count": 0},
        },
    )

    def unexpected_rebuild(*_args, **_kwargs):
        raise AssertionError("an existing hybrid corpus with the same model must be reused")

    monkeypatch.setattr(install, "_build_hybrid_knowledge", unexpected_rebuild)
    result = install.setup_data(synthetic_db_paths, no_embeddings=False)
    assert result["source"] == "existing"
    assert result["ready"] is True


def test_installed_data_pack_reports_newer_release(monkeypatch, synthetic_db_paths) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    root = synthetic_db_paths.root
    (root / install.DATA_PACK_MARKER_FILE).write_text(
        json.dumps({"version": "0.4.0", "asset": "exile-mentor-data-0.4.0.zip"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        install,
        "latest_data_pack_asset",
        lambda _client=None: install.DataPackAsset(
            name="exile-mentor-data-0.5.0.zip",
            url="https://example.test/pack.zip",
            checksum_url="https://example.test/pack.zip.sha256",
            version="0.5.0",
            release_url="https://example.test/release",
        ),
    )
    messages: list[str] = []
    result = install.setup_data(
        synthetic_db_paths, download=True, progress=messages.append
    )
    assert result["source"] == "existing"
    assert result["update"]["installed"] == "0.4.0"
    assert result["update"]["latest"] == "0.5.0"
    assert result["update"]["hint"] == "exile-mentor setup --force"
    assert any("yeni veri paketi mevcut" in message for message in messages)


def test_installed_data_pack_current_release_has_no_update(monkeypatch, synthetic_db_paths) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    root = synthetic_db_paths.root
    (root / install.DATA_PACK_MARKER_FILE).write_text(
        json.dumps({"version": "0.5.0", "asset": "exile-mentor-data-0.5.0.zip"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        install,
        "latest_data_pack_asset",
        lambda _client=None: install.DataPackAsset(
            name="exile-mentor-data-0.5.0.zip",
            url="https://example.test/pack.zip",
            checksum_url="https://example.test/pack.zip.sha256",
            version="0.5.0",
            release_url="https://example.test/release",
        ),
    )
    result = install.setup_data(synthetic_db_paths, download=True)
    assert result["source"] == "existing"
    assert "update" not in result


def test_setup_with_embeddings_upgrades_data_pack_knowledge(monkeypatch, tmp_path) -> None:
    target = resolve_paths(tmp_path / "target")
    monkeypatch.setattr(install, "missing_rag_extra_dependencies", lambda: [])
    called: dict = {}

    def fake_pack(paths, **_kwargs):
        called["pack"] = paths
        return {
            "source": "data_pack",
            "asset": "exile-mentor-data-0.5.0.zip",
            "version": "0.5.0",
        }

    def fake_hybrid(paths, *, model_name, progress, embedder=None):
        called["hybrid"] = paths
        return _hybrid_summary().to_dict()

    def unexpected_local(*_args, **_kwargs):
        raise AssertionError("a verified data pack should be reused for the game kernel")

    monkeypatch.setattr(install, "download_data_pack", fake_pack)
    monkeypatch.setattr(install, "_build_hybrid_knowledge", fake_hybrid)
    monkeypatch.setattr(install, "build_data_locally", unexpected_local)
    result = install.setup_data(target, download=True, no_embeddings=False)
    assert result["source"] == "data_pack"
    assert result["asset"] == "exile-mentor-data-0.5.0.zip"
    assert result["knowledge"]["mode"] == "hybrid"
    assert called == {"pack": target, "hybrid": target}


def test_setup_with_embeddings_forwards_flags_to_local_build(monkeypatch, tmp_path) -> None:
    target = resolve_paths(tmp_path / "target")
    monkeypatch.setattr(install, "missing_rag_extra_dependencies", lambda: [])
    called: dict = {}

    def fake_build(paths, **kwargs):
        called.update(kwargs)
        return {
            "source": "local_build",
            "data_version": "9.9.9",
            "knowledge": _hybrid_summary().to_dict(),
        }

    monkeypatch.setattr(install, "build_data_locally", fake_build)
    result = install.setup_data(
        target, download=False, no_embeddings=False, model_name="multilingual-e5-small"
    )
    assert result["ready"] is True
    assert called["no_embeddings"] is False
    assert called["model_name"] == "multilingual-e5-small"


def test_setup_with_embeddings_rejects_lexical_local_build(monkeypatch, tmp_path) -> None:
    target = resolve_paths(tmp_path / "target")
    monkeypatch.setattr(install, "missing_rag_extra_dependencies", lambda: [])

    def fake_build(paths, **kwargs):
        return {
            "source": "local_build",
            "knowledge": _hybrid_summary(mode="lexical_only", error="model boom").to_dict(),
        }

    monkeypatch.setattr(install, "build_data_locally", fake_build)
    with pytest.raises(RuntimeError, match="model boom"):
        install.setup_data(target, download=False, no_embeddings=False)


def test_build_hybrid_knowledge_preloads_model_and_passes_embedder(monkeypatch, tmp_path) -> None:
    paths = resolve_paths(tmp_path / "data")
    sentinel = object()
    monkeypatch.delenv("EXILE_MENTOR_EMBEDDING_MODEL", raising=False)
    monkeypatch.setattr(
        embedder_module,
        "load_embedder",
        lambda _paths, _model, progress=None: sentinel,
    )
    captured: dict = {}

    def fake_build(_paths, **kwargs):
        captured.update(kwargs)
        return _hybrid_summary()

    monkeypatch.setattr(install, "build_knowledge", fake_build)
    result = install._build_hybrid_knowledge(
        paths, model_name=None, progress=lambda _msg: None
    )
    assert result["mode"] == "hybrid"
    assert captured["embedder"] is sentinel
    assert captured["embed"] is True
    assert captured["offline"] is True


def test_build_hybrid_knowledge_does_not_touch_kb_when_model_preload_fails(
    monkeypatch, tmp_path
) -> None:
    paths = resolve_paths(tmp_path / "data")
    monkeypatch.delenv("EXILE_MENTOR_EMBEDDING_MODEL", raising=False)

    def fail_load(*_args, **_kwargs):
        raise RuntimeError("model download blocked")

    def unexpected_build(*_args, **_kwargs):
        raise AssertionError("the existing knowledge.sqlite must not be replaced on preload failure")

    monkeypatch.setattr(embedder_module, "load_embedder", fail_load)
    monkeypatch.setattr(install, "build_knowledge", unexpected_build)
    with pytest.raises(RuntimeError, match="model download blocked"):
        install._build_hybrid_knowledge(paths, model_name=None, progress=lambda _msg: None)


def test_doctor_rag_hint_when_extra_missing(monkeypatch, synthetic_db_paths) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    monkeypatch.setattr(doctor, "missing_rag_extra_dependencies", lambda: ["lancedb"])
    report = run_doctor(synthetic_db_paths)
    rag = _check(report, "rag_extra")
    assert rag["status"] == "info"
    assert "exile-mentor-mcp[rag]" in rag["fix"]
    assert "setup --with-embeddings" in rag["fix"]
    assert any("build-knowledge --offline" in hint for hint in report["hints"])


def test_doctor_flags_lexical_knowledge_when_rag_extra_installed(
    monkeypatch, synthetic_db_paths
) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    monkeypatch.setattr(doctor, "missing_rag_extra_dependencies", lambda: [])
    report = run_doctor(synthetic_db_paths)
    rag = _check(report, "rag_extra")
    assert rag["status"] == "warn"
    assert "lexical-only" in rag["detail"]
    assert "setup --with-embeddings" in rag["fix"]
    assert "build-knowledge --offline" in rag["fix"]
    assert report["ok"] is True
