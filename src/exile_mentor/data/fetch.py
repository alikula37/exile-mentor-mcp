"""Download RePoE fork data files and record a verifiable manifest.

RePoE (https://github.com/repoe-fork/poe2) publishes datamined Path of Exile 2
data as static JSON on GitHub. Every fetch records the export version, source
URLs, byte sizes and SHA-256 hashes so that later stages can prove which data
snapshot a database was built from.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from exile_mentor.config import Paths

REPOE_REPO = "repoe-fork/poe2"
REPOE_REF = "master"
REPOE_RAW_BASE = f"https://raw.githubusercontent.com/{REPOE_REPO}/{REPOE_REF}"
REPOE_VERSION_URL = f"{REPOE_RAW_BASE}/version.txt"

#: Files required by the Week 1 data kernel (bases, mods, pools, uniques, gems, keywords).
DEFAULT_FILES: tuple[str, ...] = (
    "base_items.json",
    "item_classes.json",
    "mods.json",
    "mods_by_base.json",
    "uniques.json",
    "skill_gems.json",
    "keywords.json",
)

USER_AGENT = "exile-mentor-mcp (+https://github.com/alikula37/exile-mentor-mcp)"


@dataclass(frozen=True)
class FileRecord:
    url: str
    sha256: str
    bytes: int


@dataclass(frozen=True)
class Manifest:
    source: str
    repo: str
    ref: str
    version: str
    fetched_at: str
    files: dict[str, FileRecord] = field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_json(cls, payload: dict[str, Any]) -> Manifest:
        files = {
            name: FileRecord(url=rec["url"], sha256=rec["sha256"], bytes=rec["bytes"])
            for name, rec in payload.get("files", {}).items()
        }
        return cls(
            source=payload["source"],
            repo=payload["repo"],
            ref=payload["ref"],
            version=payload["version"],
            fetched_at=payload["fetched_at"],
            files=files,
        )


@dataclass(frozen=True)
class FetchResult:
    manifest: Manifest
    manifest_path: Path
    skipped: bool
    downloaded: tuple[str, ...]
    reused: tuple[str, ...]


def load_manifest(paths: Paths) -> Manifest | None:
    if not paths.manifest.exists():
        return None
    return Manifest.from_json(json.loads(paths.manifest.read_text(encoding="utf-8")))


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _download(client: httpx.Client, url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    digest = hashlib.sha256()
    size = 0
    with client.stream("GET", url) as response:
        response.raise_for_status()
        with tmp.open("wb") as handle:
            for chunk in response.iter_bytes(1 << 16):
                handle.write(chunk)
                digest.update(chunk)
                size += len(chunk)
    if size == 0:
        tmp.unlink(missing_ok=True)
        raise ValueError(f"Empty response for {url}")
    os.replace(tmp, dest)


def _fetch_text(client: httpx.Client, url: str) -> str:
    response = client.get(url)
    response.raise_for_status()
    return response.text.strip()


def fetch_repoe(
    paths: Paths,
    *,
    files: Sequence[str] = DEFAULT_FILES,
    force: bool = False,
    client: httpx.Client | None = None,
    progress: Callable[[str], None] | None = None,
) -> FetchResult:
    """Fetch RePoE files into ``paths.raw_repoe`` and write ``manifest.json``.

    Files whose hash already matches the existing manifest are reused without
    touching the network. Pass ``force=True`` to re-download everything.
    """
    notify = progress or (lambda _msg: None)
    own_client = client is None
    http = client or httpx.Client(
        timeout=httpx.Timeout(120.0, connect=30.0),
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )
    try:
        previous = load_manifest(paths)
        notify(f"Fetching RePoE version from {REPOE_VERSION_URL}")
        version = _fetch_text(http, REPOE_VERSION_URL)
        if not version or len(version) > 40 or "\n" in version:
            raise ValueError(f"Unexpected RePoE version payload: {version!r}")

        records: dict[str, FileRecord] = {}
        downloaded: list[str] = []
        reused: list[str] = []

        for name in files:
            url = f"{REPOE_RAW_BASE}/data/{name}"
            dest = paths.raw_repoe / name
            prev = previous.files.get(name) if previous else None
            if (
                not force
                and dest.exists()
                and previous is not None
                and previous.version == version
                and prev is not None
                and prev.url == url
                and _sha256_file(dest) == prev.sha256
            ):
                records[name] = prev
                reused.append(name)
                notify(f"reuse {name} ({prev.bytes} bytes)")
                continue
            notify(f"download {name}")
            _download(http, url, dest)
            size = dest.stat().st_size
            records[name] = FileRecord(url=url, sha256=_sha256_file(dest), bytes=size)
            downloaded.append(name)

        fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if previous is not None and not downloaded and not force and previous.version == version:
            fetched_at = previous.fetched_at
        manifest = Manifest(
            source="repoe",
            repo=REPOE_REPO,
            ref=REPOE_REF,
            version=version,
            fetched_at=fetched_at,
            files=records,
        )
        _atomic_write_bytes(
            paths.manifest,
            (json.dumps(manifest.to_json(), indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
        )
        return FetchResult(
            manifest=manifest,
            manifest_path=paths.manifest,
            skipped=not downloaded,
            downloaded=tuple(downloaded),
            reused=tuple(reused),
        )
    finally:
        if own_client:
            http.close()
