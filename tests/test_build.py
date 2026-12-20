from __future__ import annotations

import json
import sqlite3

import pytest

from exile_mentor.config import resolve_paths
from exile_mentor.data.build import BuildError, build_database
from exile_mentor.data.schema import SCHEMA_VERSION


def test_build_database_from_synthetic_raw(synthetic_paths) -> None:
    summary = build_database(synthetic_paths)
    assert summary.db_path.exists()
    assert summary.data_version == "9.9.9"
    assert summary.counts == {
        "item_classes": 1,
        "base_items": 1,
        "mods": 3,
        "mod_stats": 3,
        "mod_spawn_weights": 4,
        "base_pool_groups": 1,
        "mod_pools": 2,
        "uniques": 1,
        "gems": 1,
        "keywords": 1,
        "entity_fts": 8,
    }

    conn = sqlite3.connect(summary.db_path)
    meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
    assert meta["schema_version"] == str(SCHEMA_VERSION)
    assert meta["data_version"] == "9.9.9"

    row = conn.execute(
        "SELECT name, item_class, properties FROM base_items WHERE id = ?",
        ("Metadata/Items/Rings/Ring1",),
    ).fetchone()
    assert row[0] == "Iron Ring"
    assert row[1] == "Ring"
    assert json.loads(row[2]) == {"armour": None, "description": None}

    pools = conn.execute(
        "SELECT generation_type, mod_id, req_level FROM mod_pools ORDER BY generation_type"
    ).fetchall()
    assert pools == [("prefix", "IncreasedLife1", 5), ("suffix", "Strength1", 1)]

    mod = conn.execute(
        "SELECT name, text, is_essence_only FROM mods WHERE id = 'IncreasedLife1'"
    ).fetchone()
    assert mod == ("Healthy", "+(10-19) to maximum [Life|Life]", 0)
    stats = conn.execute(
        "SELECT stat_id, min, max FROM mod_stats WHERE mod_id = 'IncreasedLife1'"
    ).fetchall()
    assert stats == [("base_maximum_life", 10.0, 19.0)]
    conn.close()


def test_build_database_requires_manifest(tmp_path) -> None:
    paths = resolve_paths(tmp_path)
    with pytest.raises(BuildError, match="fetch-data"):
        build_database(paths)
