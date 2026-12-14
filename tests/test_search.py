from __future__ import annotations

import pytest

from exile_mentor.data.search import search_game_data


def test_search_game_data_exact_title_boost(synthetic_conn) -> None:
    result = search_game_data(synthetic_conn, "Iron Ring")
    assert result["count"] >= 1
    top = result["results"][0]
    assert top["kind"] == "base_item"
    assert top["title"] == "Iron Ring"
    assert top["entity_key"] == "base_item:Metadata/Items/Rings/Ring1"
    assert top["lookup"] == {
        "tool": "get_entry",
        "query": "Metadata/Items/Rings/Ring1",
        "kind": "base_item",
    }
    assert top["snippet"]


def test_search_game_data_partial_and_kind_filter(synthetic_conn) -> None:
    partial = search_game_data(synthetic_conn, "Iron")
    assert any(r["kind"] == "base_item" and r["title"] == "Iron Ring" for r in partial["results"])

    gem_only = search_game_data(synthetic_conn, "Test", kind="gem")
    assert gem_only["results"]
    assert all(r["kind"] == "gem" for r in gem_only["results"])
    assert gem_only["results"][0]["title"] == "Test Skill"

    mods = search_game_data(synthetic_conn, "maximum life", kind="mod")
    assert any(r["id"] == "IncreasedLife1" for r in mods["results"])

    none_found = search_game_data(synthetic_conn, "zzzznotfound", kind="unique")
    assert none_found["count"] == 0
    assert none_found["results"] == []


def test_search_game_data_turkish_query_expansion(synthetic_conn) -> None:
    # "can" -> Life, "yüzük" -> Ring(s)
    result = search_game_data(synthetic_conn, "yüzükte can")
    english = [t.lower() for t in result["expansion"]["english_terms"]]
    assert "life" in english
    assert "ring" in english or "rings" in english
    kinds = {r["kind"] for r in result["results"]}
    assert "keyword" in kinds or "mod" in kinds
    assert result["glossary_matches"]
    assert any(g["en"] == "Life" or g.get("concept_id") == "life" for g in result["glossary_matches"])
    # The English expansion reaches entities that contain no Turkish text.
    assert any(r["title"] == "Iron Ring" or r["id"] in ("IncreasedLife1", "Life") for r in result["results"])


def test_search_game_data_keyword_and_class(synthetic_conn) -> None:
    kw = search_game_data(synthetic_conn, "health pool", kind="keyword")
    assert kw["results"] and kw["results"][0]["id"] == "Life"
    cls = search_game_data(synthetic_conn, "Rings", kind="item_class")
    assert cls["results"] and cls["results"][0]["title"] == "Rings"

    disabled = search_game_data(synthetic_conn, "yüzükte can", expand=False)
    assert disabled["expansion"]["english_terms"] == []
    assert disabled["glossary_matches"] == []


def test_search_game_data_validation(synthetic_conn) -> None:
    with pytest.raises(ValueError, match="empty"):
        search_game_data(synthetic_conn, "   ")
    with pytest.raises(ValueError, match="kind"):
        search_game_data(synthetic_conn, "x", kind="bogus")
    with pytest.raises(ValueError, match="limit"):
        search_game_data(synthetic_conn, "x", limit=0)
