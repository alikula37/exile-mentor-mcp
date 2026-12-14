from __future__ import annotations

import json

import httpx
import respx

from exile_mentor.config import resolve_paths
from exile_mentor.data.fetch import (
    DEFAULT_FILES,
    REPOE_RAW_BASE,
    REPOE_VERSION_URL,
    fetch_repoe,
    load_manifest,
)


def _routes() -> dict[str, bytes]:
    payloads = {REPOE_VERSION_URL: b"1.0.0.3.3\n"}
    for name in DEFAULT_FILES:
        payloads[f"{REPOE_RAW_BASE}/data/{name}"] = json.dumps({"file": name}).encode("utf-8")
    return payloads


@respx.mock
def test_fetch_writes_manifest_and_reuses_files(tmp_path) -> None:
    payloads = _routes()
    for url, body in payloads.items():
        respx.get(url).mock(return_value=httpx.Response(200, content=body))

    paths = resolve_paths(tmp_path)
    result = fetch_repoe(paths)
    assert result.manifest.version == "1.0.0.3.3"
    assert result.skipped is False
    assert result.downloaded == DEFAULT_FILES
    assert result.manifest_path == paths.manifest
    assert (paths.raw_repoe / "mods.json").read_text(encoding="utf-8") == '{"file": "mods.json"}'

    stored = load_manifest(paths)
    assert stored is not None
    assert stored.version == "1.0.0.3.3"
    assert stored.files["base_items.json"].bytes == len(payloads[f"{REPOE_RAW_BASE}/data/base_items.json"])
    assert len(stored.files["base_items.json"].sha256) == 64

    # Second call: only the tiny version file is requested; data files are reused.
    second = fetch_repoe(paths)
    assert second.skipped is True
    assert second.downloaded == ()
    assert second.reused == DEFAULT_FILES
    assert second.manifest.fetched_at == result.manifest.fetched_at


@respx.mock
def test_fetch_force_redownloads_and_detects_changed_version(tmp_path) -> None:
    payloads = _routes()
    for url, body in payloads.items():
        respx.get(url).mock(return_value=httpx.Response(200, content=body))
    paths = resolve_paths(tmp_path)
    first = fetch_repoe(paths)

    forced = fetch_repoe(paths, force=True)
    assert forced.skipped is False
    assert forced.downloaded == DEFAULT_FILES

    # Version bump invalidates cached files even without --force.
    respx.get(REPOE_VERSION_URL).mock(
        return_value=httpx.Response(200, content=b"1.0.0.4.0\n")
    )
    newer = fetch_repoe(paths)
    assert newer.manifest.version == "1.0.0.4.0"
    assert newer.downloaded == DEFAULT_FILES
    assert newer.manifest.fetched_at >= first.manifest.fetched_at
