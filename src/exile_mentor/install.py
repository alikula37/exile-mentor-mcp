"""First-run setup helpers: data pack download + build fallback."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from exile_mentor.config import Paths
from exile_mentor.data.build import build_database
from exile_mentor.data.fetch import fetch_repoe
from exile_mentor.data.queries import DataNotReadyError, connect
from exile_mentor.knowledge.corpus import WIKI_SNAPSHOT_PATH, build_knowledge

USER_AGENT = "exile-mentor-mcp/0.2 (+https://github.com/alikula37/exile-mentor-mcp)"
REPO_API = "https://api.github.com/repos/alikula37/exile-mentor-mcp"
DATA_PACK_PREFIX = "exile-mentor-data-"
DATA_PACK_SUFFIX = ".zip"
PACK_URL_ENV = "EXILE_MENTOR_DATA_PACK_URL"
PACK_SHA256_URL_ENV = "EXILE_MENTOR_DATA_PACK_SHA256_URL"


@dataclass(frozen=True)
class DataPackAsset:
    name: str
    url: str
    checksum_url: str | None
    version: str | None
    release_url: str | None


def _http(client: httpx.Client | None = None) -> tuple[httpx.Client, bool]:
    if client is not None:
        return client, False
    return (
        httpx.Client(
            timeout=httpx.Timeout(120.0, connect=30.0),
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
        ),
        True,
    )


def latest_data_pack_asset(client: httpx.Client | None = None) -> DataPackAsset | None:
    """Find a published, checksum-paired ``exile-mentor-data-*.zip`` release asset.

    Set ``EXILE_MENTOR_DATA_PACK_URL`` (and optionally
    ``EXILE_MENTOR_DATA_PACK_SHA256_URL``) to use a mirror or local test server.
    """
    override = os.environ.get(PACK_URL_ENV, "").strip()
    if override:
        name = override.rstrip("/").rsplit("/", 1)[-1] or (DATA_PACK_PREFIX + "custom" + DATA_PACK_SUFFIX)
        checksum_override = os.environ.get(PACK_SHA256_URL_ENV, "").strip() or override + ".sha256"
        match = re.match(
            rf"^{re.escape(DATA_PACK_PREFIX)}(.+){re.escape(DATA_PACK_SUFFIX)}$", name
        )
        return DataPackAsset(
            name=name,
            url=override,
            checksum_url=checksum_override,
            version=match.group(1) if match else None,
            release_url=None,
        )
    http, own = _http(client)
    try:
        response = http.get(f"{REPO_API}/releases", params={"per_page": 20})
        response.raise_for_status()
        releases = response.json()
        if not isinstance(releases, list):
            return None
        for release in releases:
            if release.get("draft") or release.get("prerelease"):
                continue
            assets = release.get("assets") or []
            by_name = {str(asset.get("name")): asset for asset in assets}
            for name, asset in by_name.items():
                if not (name.startswith(DATA_PACK_PREFIX) and name.endswith(DATA_PACK_SUFFIX)):
                    continue
                checksum_asset = by_name.get(f"{name}.sha256")
                if checksum_asset is None:
                    continue
                return DataPackAsset(
                    name=name,
                    url=str(asset.get("browser_download_url")),
                    checksum_url=str(checksum_asset.get("browser_download_url")),
                    version=str(release.get("tag_name") or "").lstrip("v") or None,
                    release_url=str(release.get("html_url") or "") or None,
                )
        return None
    finally:
        if own:
            http.close()


def _download_bytes(url: str, *, client: httpx.Client, progress: Callable[[str], None]) -> bytes:
    progress(f"veri paketi indiriliyor: {url}")
    digest = hashlib.sha256()
    chunks: list[bytes] = []
    with client.stream("GET", url) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes(1 << 16):
            digest.update(chunk)
            chunks.append(chunk)
    return b"".join(chunks)


def download_data_pack(
    paths: Paths,
    *,
    client: httpx.Client | None = None,
    progress: Callable[[str], None] | None = None,
    asset: DataPackAsset | None = None,
) -> dict[str, Any] | None:
    """Download/verify/extract the latest data pack into ``paths.root``.

    Returns a summary, or ``None`` when no suitable release asset exists.
    """
    notify = progress or (lambda _msg: None)
    http, own = _http(client)
    try:
        selected = asset or latest_data_pack_asset(http)
        if selected is None:
            notify("yayınlanmış veri paketi bulunamadı; yerel build'e geçilecek")
            return None
        if not selected.checksum_url:
            raise ValueError("Veri paketi için .sha256 asset'i yok; bütünlük doğrulanamadı.")
        payload = _download_bytes(selected.url, client=http, progress=notify)
        checksum_text = _download_bytes(
            selected.checksum_url, client=http, progress=lambda _m: None
        ).decode("utf-8", "replace").strip()
        expected = checksum_text.split()[0] if checksum_text else ""
        actual = hashlib.sha256(payload).hexdigest()
        if not expected or expected != actual:
            raise ValueError("Veri paketi checksum doğrulaması başarısız.")
        notify("veri paketi checksum doğrulandı")
        paths.root.mkdir(parents=True, exist_ok=True)
        tmpdir = Path(tempfile.mkdtemp(prefix="exile-mentor-pack-", dir=str(paths.root)))
        try:
            zip_path = tmpdir / selected.name
            zip_path.write_bytes(payload)
            with zipfile.ZipFile(zip_path) as archive:
                names = set(archive.namelist())
                for required in ("exile_mentor.sqlite", "knowledge.sqlite"):
                    if required not in names:
                        raise ValueError(f"Veri paketinde {required} yok.")
                for name in names:
                    if Path(name).is_absolute() or ".." in Path(name).parts:
                        raise ValueError(f"Güvenli olmayan arşiv yolu: {name}")
                archive.extractall(tmpdir)
            for name in ("exile_mentor.sqlite", "knowledge.sqlite"):
                source = tmpdir / name
                if not source.exists():
                    raise ValueError(f"Veri paketinde {name} yok.")
                os.replace(source, paths.root / name)
            repoe_manifest = tmpdir / "repoe_manifest.json"
            if repoe_manifest.exists():
                paths.manifest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(repoe_manifest, paths.manifest)
            vectors = tmpdir / "vectors"
            if vectors.exists():
                target = paths.vectors_dir
                if target.exists():
                    shutil.rmtree(target, ignore_errors=True)
                shutil.copytree(vectors, target)
            # Validate the restored databases before reporting success.
            try:
                conn = connect(paths)
            except DataNotReadyError as exc:
                raise ValueError(f"Veri kernel'i doğrulanamadı: {exc}") from exc
            try:
                conn.execute("SELECT 1")
            finally:
                conn.close()
            notify("veri paketi kuruldu")
            return {
                "source": "data_pack",
                "asset": selected.name,
                "version": selected.version,
                "release_url": selected.release_url,
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
    finally:
        if own:
            http.close()


def build_data_locally(
    paths: Paths,
    *,
    progress: Callable[[str], None] | None = None,
    no_embeddings: bool = True,
    model_name: str | None = None,
) -> dict[str, Any]:
    """Fetch RePoE data and build the kernel + knowledge corpus from bundled sources."""
    notify = progress or (lambda _msg: None)
    notify("RePoE verisi çekiliyor")
    fetch_repoe(paths, force=False, progress=notify)
    notify("oyun verisi kernel'i oluşturuluyor")
    db = build_database(paths, progress=notify)
    notify("bilgi korpusu oluşturuluyor")
    kb = build_knowledge(
        paths,
        progress=notify,
        embed=not no_embeddings,
        model_name=model_name,
        offline=True,
        snapshot_path=WIKI_SNAPSHOT_PATH,
    )
    return {
        "source": "local_build",
        "data_version": db.data_version,
        "db_bytes": db.db_bytes,
        "knowledge": kb.to_dict(),
    }


def setup_data(
    paths: Paths,
    *,
    download: bool = True,
    force: bool = False,
    no_embeddings: bool = True,
    model_name: str | None = None,
    client: httpx.Client | None = None,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """One-stop data setup used by ``exile-mentor setup``."""
    notify = progress or (lambda _msg: None)
    paths.root.mkdir(parents=True, exist_ok=True)
    if not force and paths.db.exists() and paths.kb_db.exists():
        notify("veri zaten hazır")
        return {"source": "existing", "data_dir": str(paths.root), "ready": True}
    errors: list[str] = []
    if download:
        try:
            packed = download_data_pack(paths, client=client, progress=notify)
            if packed is not None:
                return {**packed, "data_dir": str(paths.root), "ready": True}
        except Exception as exc:  # noqa: BLE001 - fall back to local build
            errors.append(f"{type(exc).__name__}: {exc}")
            notify(f"veri paketi kurulamadı ({type(exc).__name__}); yerel build'e geçiliyor")
    built = build_data_locally(
        paths, progress=notify, no_embeddings=no_embeddings, model_name=model_name
    )
    return {
        **built,
        "data_dir": str(paths.root),
        "ready": True,
        "download_errors": errors,
    }


def export_data_pack(paths: Paths, out_dir: Path, *, version: str) -> dict[str, Any]:
    """Create a release-ready zip + sha256 checksum from a built data directory."""
    if not paths.db.exists() or not paths.kb_db.exists():
        raise RuntimeError("Data pack için exile_mentor.sqlite ve knowledge.sqlite gerekli.")
    out_dir.mkdir(parents=True, exist_ok=True)
    name = f"{DATA_PACK_PREFIX}{version}{DATA_PACK_SUFFIX}"
    target = out_dir / name
    manifest = {
        "name": name,
        "version": version,
        "data_version": None,
        "created_by": "exile-mentor data-pack",
    }
    try:
        conn = connect(paths)
    except DataNotReadyError:
        conn = None
    if conn is not None:
        try:
            row = conn.execute("SELECT value FROM meta WHERE key='data_version'").fetchone()
            manifest["data_version"] = row[0] if row else None
        finally:
            conn.close()
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.write(paths.db, arcname="exile_mentor.sqlite")
        archive.write(paths.kb_db, arcname="knowledge.sqlite")
        if paths.manifest.exists():
            archive.write(paths.manifest, arcname="repoe_manifest.json")
        if paths.vectors_dir.exists():
            for file in paths.vectors_dir.rglob("*"):
                if file.is_file():
                    archive.write(file, arcname=str(Path("vectors") / file.relative_to(paths.vectors_dir)))
        archive.writestr("DATA_PACK.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    checksum = out_dir / f"{name}.sha256"
    checksum.write_text(f"{digest}  {name}\n", encoding="utf-8")
    return {
        "path": str(target),
        "checksum_path": str(checksum),
        "sha256": digest,
        "bytes": target.stat().st_size,
        "manifest": manifest,
    }
