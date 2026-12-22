"""Guards for the GitHub Pages demo snapshot (site/assets/demo-data.js)."""

from __future__ import annotations

import json
import re
from pathlib import Path

SNAPSHOT = Path(__file__).resolve().parents[1] / "site" / "assets" / "demo-data.js"
PREFIX = "window.EXILE_DEMO_DATA = "


def _load() -> dict:
    text = SNAPSHOT.read_text(encoding="utf-8")
    assert text.startswith(PREFIX), "demo-data.js must assign window.EXILE_DEMO_DATA"
    return json.loads(text[len(PREFIX) :].rstrip().rstrip(";"))


def test_demo_snapshot_size_and_samples() -> None:
    text = SNAPSHOT.read_text(encoding="utf-8")
    assert len(text.encode("utf-8")) <= 48 * 1024
    data = _load()
    samples = {s["id"]: s for s in data["samples"]}
    assert list(samples) == ["ring-en", "ring-tr", "bow-en", "belt-en"]
    assert samples["ring-en"]["expected"] == {
        "score": 97,
        "verdict": "high_value_item",
        "matched": 6,
        "total": 6,
    }
    assert samples["ring-tr"]["expected"] == samples["ring-en"]["expected"]
    assert samples["bow-en"]["expected"] == {
        "score": 100,
        "verdict": "high_value_item",
        "matched": 5,
        "total": 7,
    }
    assert samples["belt-en"]["expected"] == {
        "score": 47,
        "verdict": "vendor_or_salvage",
        "matched": 7,
        "total": 8,
    }


def test_demo_snapshot_presets_and_bosses() -> None:
    data = _load()
    ring = next(s for s in data["samples"] if s["id"] == "ring-en")
    assert ring["presetExpected"] == {
        "low": {"score": 30, "verdict": "vendor_or_salvage"},
        "high": {"score": 100, "verdict": "high_value_item"},
    }
    low = ring["presets"]["low"]
    assert "+10 to maximum Life" in low
    assert "+130 to maximum Life" not in low
    assert "(rune)" not in ring["text"] and "(rune)" in next(
        s for s in data["samples"] if s["id"] == "bow-en"
    )["text"]

    names = [b["name"] for b in data["bosses"]]
    assert names == [
        "Count Geonor",
        "Jamanra, the Abomination",
        "Doryani, Royal Thaumaturge",
        "Tavakai, the Chieftain",
        "The Arbiter of Ash",
        "Zarokh, the Temporal",
    ]
    geonor = data["bosses"][0]
    assert geonor["source"]["revisionId"] == "135700"
    assert "recommended_preparation" in geonor["missing"]
    assert geonor["damageTypes"] == ["physical", "cold"]
    assert len(geonor["evidence"]) == 2
    assert all(re.match(r"^[a-z_]+$", b["id"]) for b in data["bosses"])
    assert all(b["trAbilities"] and len(b["trEvidence"]) == 2 for b in data["bosses"])
