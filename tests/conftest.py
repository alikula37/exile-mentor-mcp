from __future__ import annotations

import json
from typing import Any

import pytest

from exile_mentor.config import resolve_paths
from exile_mentor.data.build import build_database
from exile_mentor.data.fetch import DEFAULT_FILES, FileRecord, Manifest
from exile_mentor.data.queries import connect
from exile_mentor.knowledge.corpus import KnowledgeSummary

SYNTHETIC = {
    "item_classes.json": {
        "Ring": {
            "name": "Rings",
            "category": "[Jewellery]",
            "category_id": "Jewellery",
            "influence_tags": None,
        }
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
            "spawn_weights": [{"tag": "ring", "weight": 1}, {"tag": "default", "weight": 0}],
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
                    "prefix": {"IncreasedLife": {"IncreasedLife1": 5}},
                    "suffix": {"Strength": {"Strength1": 1}},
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
            "base_item": {
                "display_name": "Test Skill",
                "id": "Metadata/Items/Gem/SkillGemTest",
                "release_state": "released",
            },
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


def write_synthetic_raw(paths) -> None:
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


@pytest.fixture
def synthetic_paths(tmp_path):
    paths = resolve_paths(tmp_path)
    write_synthetic_raw(paths)
    return paths


@pytest.fixture
def synthetic_db_paths(synthetic_paths):
    build_database(synthetic_paths)
    return synthetic_paths


@pytest.fixture(scope="module")
def full_corpus_bundle(tmp_path_factory) -> tuple[Any, KnowledgeSummary]:
    """Synthetic game kernel + bundled full offline wiki/glossary corpus (lexical only)."""
    from exile_mentor.knowledge.corpus import build_knowledge

    paths = resolve_paths(tmp_path_factory.mktemp("full-corpus"))
    write_synthetic_raw(paths)
    build_database(paths)
    summary = build_knowledge(paths, embed=False, offline=True)
    return paths, summary


@pytest.fixture(scope="module")
def full_corpus_paths(full_corpus_bundle):
    return full_corpus_bundle[0]


@pytest.fixture(scope="module")
def full_corpus_summary(full_corpus_bundle) -> KnowledgeSummary:
    return full_corpus_bundle[1]


@pytest.fixture
def synthetic_conn(synthetic_db_paths):
    conn = connect(synthetic_db_paths)
    yield conn
    conn.close()
