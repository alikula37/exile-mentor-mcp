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

from exile_mentor import __version__
from exile_mentor.config import Paths
from exile_mentor.data.build import build_database
from exile_mentor.data.fetch import fetch_repoe
from exile_mentor.data.queries import DataNotReadyError, connect
from exile_mentor.knowledge.corpus import WIKI_SNAPSHOT_PATH, build_knowledge
from exile_mentor.knowledge.retrieval import get_knowledge_status

USER_AGENT = f"exile-mentor-mcp/{__version__} (+https://github.com/alikula37/exile-mentor-mcp)"
RAG_EXTRA_MODULES = ("lancedb", "numpy", "onnxruntime", "pyarrow", "tokenizers")
RAG_INSTALL_HINT = "pip install 'exile-mentor-mcp[rag]'"
REPO_API = "https://api.github.com/repos/alikula37/exile-mentor-mcp"
DATA_PACK_PREFIX = "exile-mentor-data-"
DATA_PACK_SUFFIX = ".zip"
PACK_URL_ENV = "EXILE_MENTOR_DATA_PACK_URL"
PACK_SHA256_URL_ENV = "EXILE_MENTOR_DATA_PACK_SHA256_URL"
DATA_PACK_MARKER_FILE = "data_pack.json"


def _pack_version_key(version: str | None) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version or "")[:3])


def installed_data_pack(paths: Paths) -> dict[str, Any] | None:
    """Return the marker written when a release data pack was installed."""
    marker = paths.root / DATA_PACK_MARKER_FILE
    if not marker.exists():
        return None
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and data.get("version") else None


def data_pack_update_available(
    paths: Paths, *, client: httpx.Client | None = None
) -> dict[str, Any] | None:
    """Compare the installed data-pack version with the latest published pack."""
    installed = installed_data_pack(paths)
    if not installed:
        return None
    latest = latest_data_pack_asset(client)
    if latest is None or not latest.version:
        return None
    if _pack_version_key(latest.version) <= _pack_version_key(str(installed.get("version"))):
        return None
    return {
        "installed": installed.get("version"),
        "latest": latest.version,
        "asset": latest.name,
        "release_url": latest.release_url,
        "hint": "exile-mentor setup --force",
    }


def missing_rag_extra_dependencies() -> list[str]:
    """Return optional ``[rag]`` modules that cannot be imported in this environment."""
    missing: list[str] = []
    for module in RAG_EXTRA_MODULES:
        try:
            __import__(module)
        except Exception:  # noqa: BLE001 - native DLL/policy failures matter here
            missing.append(module)
    return missing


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
            digest = hashlib.sha256(payload).hexdigest()
            installed_at = {"version": selected.version, "asset": selected.name, "sha256": digest}
            (paths.root / DATA_PACK_MARKER_FILE).write_text(
                json.dumps(installed_at, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            notify("veri paketi kuruldu")
            return {
                "source": "data_pack",
                "asset": selected.name,
                "version": selected.version,
                "release_url": selected.release_url,
                "sha256": digest,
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
    embedder: Any | None = None,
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
        embedder=embedder,
    )
    return {
        "source": "local_build",
        "data_version": db.data_version,
        "db_bytes": db.db_bytes,
        "knowledge": kb.to_dict(),
    }


def _build_hybrid_knowledge(
    paths: Paths,
    *,
    model_name: str | None,
    progress: Callable[[str], None],
    embedder: Any | None = None,
) -> dict[str, Any]:
    """Load the embedding model first, then rebuild the KB offline with dense vectors.

    Loading the model before touching ``knowledge.sqlite`` keeps an existing hybrid
    index intact when the optional dependencies or model download are unavailable.
    """
    from exile_mentor.knowledge.embedder import load_embedder, resolve_model_name

    model = resolve_model_name(model_name)
    try:
        embedder_obj = embedder or load_embedder(paths, model, progress=progress)
    except Exception as exc:  # noqa: BLE001 - surface a clear setup failure
        raise RuntimeError(
            f"Dense embedding modeli hazırlanamadı ({model}): {type(exc).__name__}: {exc}. "
            f"Gerekli bağımlılıklar için: {RAG_INSTALL_HINT}; model indirmesi için ağ erişimi gerekir."
        ) from exc
    kb = build_knowledge(
        paths,
        progress=progress,
        embed=True,
        model_name=model,
        offline=True,
        snapshot_path=WIKI_SNAPSHOT_PATH,
        embedder=embedder_obj,
    )
    payload = kb.to_dict()
    if kb.mode != "hybrid" or kb.vectors <= 0:
        raise RuntimeError(
            "Dense embedding üretilemedi"
            + (f": {kb.embedding_error}" if kb.embedding_error else ".")
            + f" Gerekli bağımlılıklar için: {RAG_INSTALL_HINT}"
        )
    return payload


def setup_data(
    paths: Paths,
    *,
    download: bool = True,
    force: bool = False,
    no_embeddings: bool = True,
    model_name: str | None = None,
    client: httpx.Client | None = None,
    progress: Callable[[str], None] | None = None,
    embedder: Any | None = None,
) -> dict[str, Any]:
    """One-stop data setup used by ``exile-mentor setup``.

    The published data packs are lexical-only. With ``no_embeddings=False`` the
    setup verifies the ``[rag]`` extra first, keeps existing game data when it is
    already present, and (re)builds the knowledge corpus with dense vectors from
    the bundled snapshot. A downloaded data pack is still reused for the game
    kernel, then its knowledge corpus is upgraded in place.
    """
    from exile_mentor.knowledge.embedder import resolve_model_name

    notify = progress or (lambda _msg: None)
    paths.root.mkdir(parents=True, exist_ok=True)
    want_embeddings = not no_embeddings
    if want_embeddings:
        missing = missing_rag_extra_dependencies()
        if missing:
            raise RuntimeError(
                "Dense RAG için eksik bağımlılıklar: "
                + ", ".join(missing)
                + f". Kurun: {RAG_INSTALL_HINT}"
            )
    def _update_notice() -> dict[str, Any] | None:
        if not download:
            return None
        try:
            update = data_pack_update_available(paths, client=client)
        except Exception:  # noqa: BLE001 - offline setup must still work
            return None
        if update:
            notify(
                f"yeni veri paketi mevcut: {update['latest']} (kurulu: {update['installed']}); "
                f"güncellemek için: {update['hint']}"
            )
        return update

    if not force and paths.db.exists() and paths.kb_db.exists():
        if not want_embeddings:
            notify("veri zaten hazır")
            result = {"source": "existing", "data_dir": str(paths.root), "ready": True}
            update = _update_notice()
            if update:
                result["update"] = update
            return result
        status = get_knowledge_status(paths)
        model = resolve_model_name(model_name)
        satisfied = (
            bool(status.get("ready"))
            and status.get("mode") == "hybrid"
            and int(status.get("vectors") or 0) > 0
            and bool(status.get("vector_index_present"))
            and status.get("embedding_model") == model
        )
        if satisfied:
            notify(f"veri zaten hazır (hybrid, {model})")
            result = {
                "source": "existing",
                "data_dir": str(paths.root),
                "ready": True,
                "knowledge": status,
            }
            update = _update_notice()
            if update:
                result["update"] = update
            return result
        notify("mevcut oyun verisi korunuyor; knowledge korpusu embeddinglerle yeniden kuruluyor")
        knowledge = _build_hybrid_knowledge(
            paths, model_name=model_name, progress=notify, embedder=embedder
        )
        result = {
            "source": "knowledge_rebuild",
            "data_dir": str(paths.root),
            "ready": True,
            "knowledge": knowledge,
        }
        update = _update_notice()
        if update:
            result["update"] = update
        return result
    errors: list[str] = []
    packed: dict[str, Any] | None = None
    if download:
        try:
            packed = download_data_pack(paths, client=client, progress=notify)
        except Exception as exc:  # noqa: BLE001 - fall back to local build
            errors.append(f"{type(exc).__name__}: {exc}")
            notify(f"veri paketi kurulamadı ({type(exc).__name__}); yerel build'e geçiliyor")
    if packed is not None:
        if want_embeddings:
            notify("veri paketi lexical-only; knowledge korpusu embeddinglerle yeniden kuruluyor")
            packed = {
                **packed,
                "knowledge": _build_hybrid_knowledge(
                    paths, model_name=model_name, progress=notify, embedder=embedder
                ),
            }
        return {**packed, "data_dir": str(paths.root), "ready": True}
    built = build_data_locally(
        paths,
        progress=notify,
        no_embeddings=no_embeddings,
        model_name=model_name,
        embedder=embedder,
    )
    if want_embeddings:
        knowledge = built.get("knowledge") or {}
        if knowledge.get("mode") != "hybrid" or int(knowledge.get("vectors") or 0) <= 0:
            detail = knowledge.get("embedding_error") or "bilinmeyen hata"
            raise RuntimeError(
                f"Dense embedding üretilemedi: {detail}. Gerekli bağımlılıklar için: {RAG_INSTALL_HINT}"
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
