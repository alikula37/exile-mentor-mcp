from __future__ import annotations

import json
import sqlite3

import pytest

from exile_mentor.config import resolve_paths
from exile_mentor.data.build import BuildError, build_database
from exile_mentor.data.fetch import DEFAULT_FILES, FileRecord, Manifest
from exile_mentor.data.schema import SCHEMA_VERSION

SYNTHETIC = {
    "item_classes.json": {
        "Ring": {"name": "Rings", "category": "[Jewellery]", "category_id": "Jewellery", "influence_tags": None}
    },
    "base_items.json": {
        "Metadata/Items/Rings/Ring1": {
            "domain": "item",
            "drop_level": 5,
            "implicits": ["ImplicitTest1"],
            "inventory_height": 1,
            "inventory_width": 1,
            "inherits_from": "Metadata/Items/Rings/AbstractRing",
            "item_class": "Ring",
            "name": "Iron Ring",
            "properties": {"armour": None, "description": None},
            "release_state": "released",
            "tags": ["ring", "default"],
            "requirements": None,
        }
    },
    "mods.json": {
        "IncreasedLife1": {
            "adds_tags": [],
            "domain": "item",
            "generation_type": "prefix",
            "groups": ["IncreasedLife"],
            "implicit_tags": ["life"],
            "is_essence_only": None,
            "name": "Healthy",
            "required_level": 5,
            "spawn_weights": [{"tag": "ring", "weight": 100}, {"tag": "default", "weight": 0}],
            "stats": [{"id": "base_maximum_life", "min": 10, "max": 19}],
            "text": "+(10-19) to maximum [Life|Life]",
            "type": "IncreasedLife",
        },
        "Strength1": {
            "adds_tags": [],
            "domain": "item",
            "generation_type": "suffix",
            "groups": ["Strength"],
            "implicit_tags": [],
            "is_essence_only": None,
            "name": "of the Bear",
            "required_level": 1,
            "spawn_weights": [],
            "stats": [{"id": "additional_strength", "min": 5, "max": 8}],
            "text": "+(5-8) to [Strength|Strength]",
            "type": "Strength",
        },
        "ImplicitTest1": {
            "adds_tags": [],
            "domain": "item",
            "generation_type": "unique",
            "groups": ["ImplicitTest"],
            "implicit_tags": [],
            "is_essence_only": None,
            "name": "",
            "required_level": 1,
            "spawn_weights": [],
            "stats": [{"id": "implicit_stat", "min": 1, "max": 2}],
            "text": "+(1-2) to something",
            "type": "ImplicitTest",
        },
    },
    "mods_by_base.json": {
        "Rings": {
            "ring,default": {
                "bases": ["Metadata/Items/Rings/Ring1"],
                "mods": {
                    "prefix": {"IncreasedLife": {"IncreasedLife1": 100}},
                    "suffix": {"Strength": {"Strength1": 50}},
                },
                "conditional_mods": None,
            }
        }
    },
    "uniques.json": {
        "1": {
            "id": "TestAmulet",
            "inventory_height": 1,
            "inventory_width": 1,
            "is_alternate_art": False,
            "item_class": "Amulet",
            "name": "Test Amulet",
            "renamed_version": None,
            "base_version": None,
            "visual_identity": {"dds_file": "x.dds", "id": "TestAmuletVisual"},
        }
    },
    "skill_gems.json": {
        "Metadata/Items/Gem/SkillGemTest": {
            "base_item": {"display_name": "Test Skill", "id": "Metadata/Items/Gem/SkillGemTest", "release_state": "released"},
            "color": "b",
            "crafting_level": 0,
            "gem_type": "active",
            "grants_skills": ["TestSkill"],
            "recommended_supports": [],
            "requirement_weights": {"intelligence": 100},
            "skill_name": None,
            "support_name": None,
            "support_text": None,
            "tags": ["spell"],
        }
    },
    "keywords.json": {"Life": {"definition": "Life is your health pool.", "term": "Life"}},
}


def _write_raw(paths) -> None:
    paths.raw_repoe.mkdir(parents=True, exist_ok=True)
    for name, payload in SYNTHETIC.items():
        (paths.raw_repoe / name).write_text(json.dumps(payload), encoding="utf-8")
    files = {
        name: FileRecord(url=f"https://example.invalid/{name}", sha256="0" * 64, bytes=1)
        for name in DEFAULT_FILES
    }
    manifest = Manifest(
        source="repoe",
        repo="repoe-fork/poe2",
        ref="master",
        version="9.9.9",
        fetched_at="2026-01-01T00:00:00Z",
        files=files,
    )
    paths.manifest.write_text(json.dumps(manifest.to_json()), encoding="utf-8")


def test_build_database_from_synthetic_raw(tmp_path) -> None:
    paths = resolve_paths(tmp_path)
    _write_raw(paths)

    summary = build_database(paths)
    assert summary.db_path.exists()
    assert summary.data_version == "9.9.9"
    assert summary.counts == {
        "item_classes": 1,
        "base_items": 1,
        "mods": 3,
        "mod_stats": 3,
        "mod_spawn_weights": 2,
        "base_pool_groups": 1,
        "mod_pools": 2,
        "uniques": 1,
        "gems": 1,
        "keywords": 1,
    }

    conn = sqlite3.connect(paths.db)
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
        "SELECT generation_type, mod_id, weight FROM mod_pools ORDER BY generation_type"
    ).fetchall()
    assert pools == [("prefix", "IncreasedLife1", 100), ("suffix", "Strength1", 50)]

    mod = conn.execute("SELECT name, text, is_essence_only FROM mods WHERE id = 'IncreasedLife1'").fetchone()
    assert mod == ("Healthy", "+(10-19) to maximum [Life|Life]", 0)
    stats = conn.execute("SELECT stat_id, min, max FROM mod_stats WHERE mod_id = 'IncreasedLife1'").fetchall()
    assert stats == [("base_maximum_life", 10.0, 19.0)]
    conn.close()


def test_build_database_requires_manifest(tmp_path) -> None:
    paths = resolve_paths(tmp_path)
    with pytest.raises(BuildError, match="fetch-data"):
        build_database(paths)
