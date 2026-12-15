from __future__ import annotations

import threading
from pathlib import Path

import httpx
import pytest

from exile_mentor.config import resolve_paths
from exile_mentor.knowledge.corpus import build_knowledge
from exile_mentor.ui import make_server

ITEM = (
    "Item Class: Rings\n"
    "Rarity: Rare\n"
    "Test Ring\n"
    "Iron Ring\n"
    "--------\n"
    "Item Level: 20\n"
    "--------\n"
    "15 to maximum Life\n"
)


@pytest.fixture
def ui_server(synthetic_db_paths):
    from tests.test_bosses import _write_snapshot

    snapshot = _write_snapshot(Path(synthetic_db_paths.root) / "snapshot.json")
    build_knowledge(synthetic_db_paths, embed=False, offline=True, snapshot_path=snapshot)
    server = make_server(synthetic_db_paths, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def test_ui_serves_page_and_status(ui_server) -> None:
    r = httpx.get(ui_server + "/", timeout=10)
    assert r.status_code == 200
    assert "ExileMentor" in r.text and "Eşya Açıkla" in r.text
    health = httpx.get(ui_server + "/health", timeout=10)
    assert health.json() == {"ok": True}
    status = httpx.get(ui_server + "/api/status", timeout=10).json()
    assert status["ready"] is True
    assert status["data_version"] == "9.9.9"
    assert status["knowledge"]["bosses"]["count"] == 6
    assert "freshness" in status


def test_ui_item_and_boss_post(ui_server) -> None:
    item = httpx.post(
        ui_server + "/api/item",
        json={"item_text": ITEM, "locale": "tr", "evidence_k": 2},
        timeout=20,
    )
    assert item.status_code == 200, item.text
    item_data = item.json()
    assert item_data["base"]["name"] == "Iron Ring"
    assert item_data["summary_text"]

    boss = httpx.post(
        ui_server + "/api/boss",
        json={"boss": "Count Geonor", "locale": "tr", "evidence_k": 3},
        timeout=20,
    )
    assert boss.status_code == 200, boss.text
    boss_data = boss.json()
    assert boss_data["found"] is True
    assert "(akt bossu)" in boss_data["summary_text"]
    assert boss_data["evidence"]["results"]


def test_ui_errors_are_actionable(ui_server) -> None:
    bad = httpx.post(ui_server + "/api/item", json={"item_text": ""}, timeout=10)
    assert bad.status_code == 400
    assert bad.json()["error"] == "invalid_request"

    bad_boss = httpx.post(ui_server + "/api/boss", json={"boss": ""}, timeout=10)
    assert bad_boss.status_code == 400

    missing = httpx.post(
        ui_server + "/api/boss", json={"boss": "Nope"}, timeout=10
    )
    assert missing.status_code == 200
    assert missing.json()["found"] is False


def test_ui_without_data_gives_setup_hint(tmp_path) -> None:
    paths = resolve_paths(tmp_path / "empty")
    server = make_server(paths, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        item = httpx.post(base + "/api/item", json={"item_text": ITEM}, timeout=10)
        assert item.status_code == 409
        assert "setup" in item.json()["hint"]
        boss = httpx.post(base + "/api/boss", json={"boss": "Count Geonor"}, timeout=10)
        assert boss.status_code == 409
        status = httpx.get(base + "/api/status", timeout=10).json()
        assert status["ready"] is False
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
