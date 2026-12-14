from __future__ import annotations

import pytest

from exile_mentor.config import resolve_paths
from exile_mentor.data.queries import (
    DataNotReadyError,
    connect,
    get_data_status,
    get_entry,
    get_mod_pool,
    resolve_base,
)


def test_connect_reports_missing_database(tmp_path) -> None:
    with pytest.raises(DataNotReadyError, match="build-db"):
        connect(resolve_paths(tmp_path))


def test_data_status_reports_versions_and_counts(synthetic_conn) -> None:
    status = get_data_status(synthetic_conn)
    assert status["ready"] is True
    assert status["data_version"] == "9.9.9"
    assert status["data_fetched_at"] == "2026-01-01T00:00:00Z"
    assert status["counts"]["base_items"] == 1
    assert status["counts"]["mods"] == 3
    assert status["counts"]["mod_pools"] == 2


def test_resolve_base_exact_tier_prefix_and_containment(synthetic_conn) -> None:
    exact = resolve_base(synthetic_conn, "iron ring")
    assert exact[0]["id"] == "Metadata/Items/Rings/Ring1"
    assert exact[0]["match"] == "name"
    assert exact[0]["item_class_name"] == "Rings"

    by_id = resolve_base(synthetic_conn, "Metadata/Items/Rings/Ring1")
    assert by_id[0]["match"] == "id"

    tier = resolve_base(synthetic_conn, "Expert Iron Ring")
    assert tier[0]["id"] == "Metadata/Items/Rings/Ring1"
    assert tier[0]["match"] == "name_without_tier_prefix"

    magic = resolve_base(synthetic_conn, "Chalybeous Iron Ring of the Bear")
    assert magic[0]["id"] == "Metadata/Items/Rings/Ring1"
    assert magic[0]["match"] == "contained_in_query"

    partial = resolve_base(synthetic_conn, "iron")
    assert partial[0]["match"] == "partial"

    assert resolve_base(synthetic_conn, "definitely not an item") == []
    assert resolve_base(synthetic_conn, "   ") == []


def test_mod_pool_lists_tiers_and_applies_filters(synthetic_conn) -> None:
    pool = get_mod_pool(synthetic_conn, "Iron Ring")
    assert pool["found"] is True
    assert pool["base"]["name"] == "Iron Ring"
    assert pool["base"]["item_class_name"] == "Rings"
    assert [m["mod_id"] for m in pool["mods"]["prefix"]] == ["IncreasedLife1"]
    assert [m["mod_id"] for m in pool["mods"]["suffix"]] == ["Strength1"]
    prefix = pool["mods"]["prefix"][0]
    assert prefix["name"] == "Healthy"
    assert prefix["tier"] == 1
    assert prefix["family_size"] == 1
    assert prefix["text"] == "+(10-19) to maximum Life"
    assert prefix["stats"] == [{"id": "base_maximum_life", "min": 10.0, "max": 19.0}]
    assert [i["mod_id"] for i in pool["implicits"]] == ["ImplicitTest1"]
    assert pool["summary"]["returned"] == 2

    at_level_1 = get_mod_pool(synthetic_conn, "Iron Ring", item_level=1)
    assert at_level_1["mods"]["prefix"] == []
    assert [m["mod_id"] for m in at_level_1["mods"]["suffix"]] == ["Strength1"]

    life = get_mod_pool(synthetic_conn, "Iron Ring", contains="maximum life")
    assert [m["mod_id"] for m in life["mods"]["prefix"]] == ["IncreasedLife1"]
    assert life["mods"]["suffix"] == []

    suffix_only = get_mod_pool(synthetic_conn, "Iron Ring", generation_type="suffix")
    assert list(suffix_only["mods"].keys()) == ["suffix"]

    missing = get_mod_pool(synthetic_conn, "No Such Base")
    assert missing == {"found": False, "query": "No Such Base", "reason": "base_not_found"}

    with pytest.raises(ValueError, match="generation_type"):
        get_mod_pool(synthetic_conn, "Iron Ring", generation_type="bogus")
    with pytest.raises(ValueError, match="item_level"):
        get_mod_pool(synthetic_conn, "Iron Ring", item_level=0)


def test_get_entry_base_item_and_candidates(synthetic_conn) -> None:
    doc = get_entry(synthetic_conn, "Iron Ring")
    assert doc["found"] is True
    assert doc["kind"] == "base_item"
    entry = doc["entry"]
    assert entry["item_class_name"] == "Rings"
    assert entry["drop_level"] == 5
    assert entry["mod_pool_counts"] == {"prefix": 1, "suffix": 1}
    assert [m["mod_id"] for m in entry["implicits"]] == ["ImplicitTest1"]
    assert entry["implicits"][0]["text"] == "+(1-2) to something"
    assert doc["source"]["ref"].startswith("base_items:")
    assert doc["source"]["data_version"] == "9.9.9"
    assert doc["source"]["reference_url"] == "https://poe2db.tw/us/Iron_Ring"

    by_id = get_entry(synthetic_conn, "Metadata/Items/Rings/Ring1", kind="base_item")
    assert by_id["entry"]["name"] == "Iron Ring"

    missing = get_entry(synthetic_conn, "Iro")
    assert missing["found"] is False
    assert {"kind": "base_item", "id": "Metadata/Items/Rings/Ring1", "name": "Iron Ring", "detail": "Ring"} in missing["candidates"]


def test_get_entry_unique_gem_keyword_class_and_mod(synthetic_conn) -> None:
    unique = get_entry(synthetic_conn, "Test Amulet")
    assert unique["kind"] == "unique"
    assert unique["entry"]["id"] == "TestAmulet"
    assert unique["entry"]["item_class"] == "Amulet"
    assert len(unique["entry"]["variants"]) == 1

    gem = get_entry(synthetic_conn, "Test Skill")
    assert gem["kind"] == "gem"
    assert gem["entry"]["gem_type"] == "active"
    assert gem["entry"]["grants_skills"] == ["TestSkill"]

    keyword = get_entry(synthetic_conn, "life", kind="keyword")
    assert keyword["kind"] == "keyword"
    assert keyword["entry"]["term"] == "Life"
    assert keyword["entry"]["definition_plain"] == "Life is your health pool."

    item_class = get_entry(synthetic_conn, "Rings")
    assert item_class["kind"] == "item_class"
    assert item_class["entry"]["base_item_count"] == 1
    assert item_class["entry"]["examples"] == ["Iron Ring"]

    mod = get_entry(synthetic_conn, "IncreasedLife1", kind="mod")
    assert mod["kind"] == "mod"
    assert mod["entry"]["mod_id"] == "IncreasedLife1"
    assert mod["entry"]["tier"] is None
    assert mod["entry"]["pool_tiers"] == [{"tier": 1, "family_size": 1, "base_count": 1}]
    assert mod["entry"]["pool_base_count"] == 1
    assert mod["entry"]["spawn_weights"] == [{"tag": "ring", "weight": 100}, {"tag": "default", "weight": 0}]

    with pytest.raises(ValueError, match="kind"):
        get_entry(synthetic_conn, "x", kind="bogus")
