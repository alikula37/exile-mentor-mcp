from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

import httpx
import respx

from exile_mentor import install
from exile_mentor.config import resolve_paths
from exile_mentor.doctor import run_doctor
from exile_mentor.knowledge.corpus import build_knowledge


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
