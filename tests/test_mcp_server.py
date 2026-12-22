from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.mcpserver.exceptions import ToolError

from exile_mentor.mcp_server import create_server

FIXTURES = Path(__file__).parent / "fixtures" / "items"

EXPECTED_TOOLS = {
    "parse_item",
    "explain_item",
    "generate_trade_query",
    "evaluate_merchant_value",
    "suggest_crafting_path",
    "compare_items",
    "search_game_data",
    "search_knowledge",
    "get_entry",
    "get_boss_guide",
    "get_mod_pool",
    "manage_build_profile",
    "get_data_status",
}


def _ring_text() -> str:
    return (FIXTURES / "rare_ring_plain_en.txt").read_text(encoding="utf-8")


SYNTHETIC_ITEM = (
    "Item Class: Rings\n"
    "Rarity: Rare\n"
    "Test Ring\n"
    "Iron Ring\n"
    "--------\n"
    "Item Level: 20\n"
    "--------\n"
    "2 to something\n"
    "15 to maximum Life\n"
)


def test_server_exposes_week2_tools_annotations_and_schemas(synthetic_db_paths) -> None:
    import asyncio

    server = create_server(synthetic_db_paths)
    tools = asyncio.run(server.list_tools())
    by_name = {t.name: t for t in tools}
    assert set(by_name) == EXPECTED_TOOLS
    for name, tool in by_name.items():
        assert tool.annotations is not None
        assert tool.description and len(tool.description) > 80
        if name == "manage_build_profile":
            assert tool.annotations.read_only_hint is False
            assert tool.annotations.destructive_hint is True
        else:
            assert tool.annotations.read_only_hint is True
            assert tool.annotations.destructive_hint is False
    assert set(by_name["get_mod_pool"].input_schema["properties"]) == {
        "base",
        "item_level",
        "generation_type",
        "contains",
        "max_tier",
    }
    assert set(by_name["explain_item"].input_schema["properties"]) == {
        "item_text",
        "locale",
        "profile_id",
        "include_evidence",
        "evidence_k",
    }
    assert by_name["get_mod_pool"].input_schema["required"] == ["base"]
    assert by_name["explain_item"].input_schema["required"] == ["item_text"]
    assert set(by_name["generate_trade_query"].input_schema["properties"]) == {
        "item_text",
        "mode",
        "locale",
    }
    assert by_name["generate_trade_query"].input_schema["required"] == ["item_text"]
    assert set(by_name["evaluate_merchant_value"].input_schema["properties"]) == {
        "item_text",
        "locale",
    }
    assert by_name["evaluate_merchant_value"].input_schema["required"] == ["item_text"]
    assert set(by_name["suggest_crafting_path"].input_schema["properties"]) == {
        "item_text",
        "target_stat",
        "locale",
    }
    assert by_name["suggest_crafting_path"].input_schema["required"] == ["item_text"]
    assert set(by_name["get_boss_guide"].input_schema["properties"]) == {
        "boss",
        "locale",
        "evidence_k",
    }
    assert by_name["get_boss_guide"].input_schema["required"] == ["boss"]


def test_parse_item_tool_enriches_item(synthetic_db_paths) -> None:
    import asyncio

    server = create_server(synthetic_db_paths)
    result = asyncio.run(server.call_tool("parse_item", {"item_text": SYNTHETIC_ITEM}))
    assert result.is_error is False
    data = result.structured_content
    assert data["base"]["name"] == "Iron Ring"
    assert data["enrichment"]["available"] is True
    assert data["enrichment"]["mods_matched"] == 2
    assert [m["category"] for m in data["mods"]] == ["implicit", "explicit"]
    assert data["mods"][1]["match"]["mod_id"] == "IncreasedLife1"

    with pytest.raises(ToolError, match="Unsupported locale"):
        asyncio.run(server.call_tool("parse_item", {"item_text": SYNTHETIC_ITEM, "locale": "de"}))


def test_parse_item_without_database_returns_parsed_facts_and_hint(tmp_path) -> None:
    import asyncio

    from exile_mentor.config import resolve_paths

    server = create_server(resolve_paths(tmp_path))
    result = asyncio.run(server.call_tool("parse_item", {"item_text": _ring_text()}))
    assert result.is_error is False
    data = result.structured_content
    assert data["name"] == "Doom Loop"
    assert data["base"] is None
    assert data["enrichment"]["available"] is False
    assert "build-db" in data["enrichment"]["hint"]
    assert len(data["mods"]) == 6

    status = asyncio.run(server.call_tool("get_data_status", {}))
    assert status.structured_content["ready"] is False
    assert "fetch-data" in status.structured_content["hint"]

    with pytest.raises(ToolError, match="build-db"):
        asyncio.run(server.call_tool("get_entry", {"query": "Iron Ring"}))


def test_explain_compare_and_profile_tools(synthetic_db_paths) -> None:
    import asyncio

    server = create_server(synthetic_db_paths)

    explained = asyncio.run(
        server.call_tool(
            "explain_item",
            {"item_text": SYNTHETIC_ITEM, "locale": "tr", "include_evidence": False},
        )
    )
    assert explained.is_error is False
    data = explained.structured_content
    assert data["locale"] == "tr"
    assert data["base"]["name"] == "Iron Ring"
    assert data["lines"][1]["category_label"] == "Açık Değiştirici (Explicit)"
    assert data["lines"][1]["tier"]["computed"] == 1
    assert "Can havuzundur" in data["lines"][1]["explanation"]
    assert data["evidence"]["available"] is False
    assert "summary_text" in data

    with pytest.raises(ToolError, match="Invalid explain_item argument"):
        asyncio.run(server.call_tool("explain_item", {"item_text": SYNTHETIC_ITEM, "locale": "de"}))

    trade = asyncio.run(
        server.call_tool(
            "generate_trade_query",
            {"item_text": SYNTHETIC_ITEM, "mode": "exact", "locale": "en"},
        )
    )
    assert trade.is_error is False
    trade_data = trade.structured_content
    assert trade_data["mode"] == "exact"
    assert trade_data["base_type"] == "Iron Ring"
    life = next(item for item in trade_data["filters"] if item["stat_id"] == "base_maximum_life")
    assert life["min_value"] == 13

    with pytest.raises(ToolError, match="Invalid generate_trade_query argument"):
        asyncio.run(
            server.call_tool(
                "generate_trade_query",
                {"item_text": SYNTHETIC_ITEM, "mode": "cheap"},
            )
        )

    merchant = asyncio.run(
        server.call_tool(
            "evaluate_merchant_value",
            {"item_text": SYNTHETIC_ITEM, "locale": "en"},
        )
    )
    assert merchant.is_error is False
    merchant_data = merchant.structured_content
    assert merchant_data["verdict"] == "niche_craft_base"
    assert merchant_data["open_affixes"] == {"open_prefixes": 2, "open_suffixes": 3}
    assert "Essence" in merchant_data["craft_hint"]

    with pytest.raises(ToolError, match="Invalid evaluate_merchant_value argument"):
        asyncio.run(
            server.call_tool(
                "evaluate_merchant_value",
                {"item_text": SYNTHETIC_ITEM, "locale": "de"},
            )
        )

    craft = asyncio.run(
        server.call_tool(
            "suggest_crafting_path",
            {"item_text": SYNTHETIC_ITEM, "target_stat": "strength", "locale": "en"},
        )
    )
    assert craft.is_error is False
    craft_data = craft.structured_content
    assert craft_data["base_type"] == "Iron Ring"
    assert craft_data["open_affixes"] == {"open_prefixes": 2, "open_suffixes": 3}
    assert craft_data["target_resolved"] is True
    assert craft_data["probability_available"] is True
    assert craft_data["probabilities"]["normal_exalted"]["chance_percent"] == pytest.approx(
        100.0
    )
    assert craft_data["probabilities"]["suffix_omen"]["chance_percent"] == pytest.approx(
        100.0
    )
    assert craft_data["probabilities"]["prefix_omen"]["available"] is False
    assert "Normal Exalted Orb" in craft_data["summary_text"]

    with pytest.raises(ToolError, match="Invalid suggest_crafting_path argument"):
        asyncio.run(
            server.call_tool(
                "suggest_crafting_path",
                {"item_text": SYNTHETIC_ITEM, "locale": "de"},
            )
        )

    profile = asyncio.run(
        server.call_tool(
            "manage_build_profile",
            {
                "action": "set",
                "class_name": "Sorceress",
                "main_skill": "Test Skill",
                "priorities": ["Can", "ateş direnci"],
            },
        )
    )
    assert profile.is_error is False
    assert profile.structured_content["profile"]["priorities"] == ["life", "fire_resistance"]

    personalized = asyncio.run(
        server.call_tool(
            "explain_item",
            {
                "item_text": SYNTHETIC_ITEM,
                "locale": "tr",
                "profile_id": "default",
                "include_evidence": False,
            },
        )
    )
    assert personalized.structured_content["profile"]["lines_with_priority_hits"] == 1
    assert personalized.structured_content["lines"][1]["profile_fit"]["priority_hits"][0]["id"] == "life"

    compared = asyncio.run(
        server.call_tool(
            "compare_items",
            {"item_text_a": SYNTHETIC_ITEM, "item_text_b": SYNTHETIC_ITEM, "locale": "en"},
        )
    )
    assert compared.is_error is False
    summary = compared.structured_content["summary"]
    assert summary["same_base"] is True
    assert summary["shared_mods"] == 2
    assert summary["mod_value_advantage"] == {"a": 0, "b": 0, "equal": 2}
    assert "Comparison:" in compared.structured_content["summary_text"]

    listed = asyncio.run(server.call_tool("manage_build_profile", {"action": "list"}))
    assert listed.structured_content["count"] == 1
    deleted = asyncio.run(server.call_tool("manage_build_profile", {"action": "delete"}))
    assert deleted.structured_content["deleted"] is True
    with pytest.raises(ToolError, match="Invalid manage_build_profile argument"):
        asyncio.run(server.call_tool("manage_build_profile", {"action": "explode"}))


def test_search_game_data_and_search_knowledge_tools(synthetic_db_paths) -> None:
    import asyncio

    from exile_mentor.knowledge.corpus import build_knowledge

    server = create_server(synthetic_db_paths)
    found = asyncio.run(server.call_tool("search_game_data", {"query": "yüzükte can"}))
    assert found.is_error is False
    data = found.structured_content
    assert "life" in [t.lower() for t in data["expansion"]["english_terms"]]
    assert data["count"] >= 1
    assert any(r["title"] == "Iron Ring" for r in data["results"])

    with pytest.raises(ToolError, match="Invalid search_game_data argument"):
        asyncio.run(server.call_tool("search_game_data", {"query": "x", "kind": "bogus"}))

    with pytest.raises(ToolError, match="build-knowledge"):
        asyncio.run(server.call_tool("search_knowledge", {"query": "energy shield"}))

    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    knowledge = asyncio.run(server.call_tool("search_knowledge", {"query": "Spirit", "k": 3}))
    assert knowledge.is_error is False
    result = knowledge.structured_content
    assert result["retrieval"]["mode"] == "lexical_only"
    assert 1 <= len(result["results"]) <= 3
    assert result["results"][0]["license"] in ("MIT", "CC BY-NC-SA 3.0")

    with pytest.raises(ToolError, match="k must be"):
        asyncio.run(server.call_tool("search_knowledge", {"query": "spirit", "k": 0}))
    with pytest.raises(ToolError, match="source must be"):
        asyncio.run(server.call_tool("search_knowledge", {"query": "spirit", "source": "bogus"}))

    status = asyncio.run(server.call_tool("get_data_status", {}))
    assert status.structured_content["knowledge"]["ready"] is True
    assert status.structured_content["knowledge"]["mode"] == "lexical_only"
    assert status.structured_content["knowledge"]["bosses"]["count"] == 0
    assert "freshness" in status.structured_content
    assert "layers" in status.structured_content["freshness"]


def test_get_entry_and_mod_pool_tools(synthetic_db_paths) -> None:
    import asyncio

    server = create_server(synthetic_db_paths)

    entry = asyncio.run(server.call_tool("get_entry", {"query": "Iron Ring"}))
    assert entry.is_error is False
    assert entry.structured_content["kind"] == "base_item"
    assert entry.structured_content["entry"]["name"] == "Iron Ring"

    missing = asyncio.run(server.call_tool("get_entry", {"query": "Iro"}))
    assert missing.structured_content["found"] is False
    assert missing.structured_content["candidates"]

    with pytest.raises(ToolError, match="Invalid get_entry argument"):
        asyncio.run(server.call_tool("get_entry", {"query": "Iron Ring", "kind": "bogus"}))

    pool = asyncio.run(
        server.call_tool(
            "get_mod_pool",
            {"base": "Iron Ring", "item_level": 10, "contains": "life", "max_tier": 1},
        )
    )
    assert pool.is_error is False
    data = pool.structured_content
    assert [m["mod_id"] for m in data["mods"]["prefix"]] == ["IncreasedLife1"]
    assert data["mods"]["suffix"] == []
    assert data["summary"]["returned"] == 1

    with pytest.raises(ToolError, match="Invalid get_mod_pool argument"):
        asyncio.run(server.call_tool("get_mod_pool", {"base": "Iron Ring", "generation_type": "bogus"}))


def test_boss_guide_and_get_entry_boss_tools(synthetic_db_paths, tmp_path) -> None:
    import asyncio

    from exile_mentor.knowledge.corpus import build_knowledge
    from tests.test_bosses import _write_snapshot

    snapshot = _write_snapshot(tmp_path / "snapshot.json")
    build_knowledge(synthetic_db_paths, embed=False, offline=True, snapshot_path=snapshot)
    server = create_server(synthetic_db_paths)

    guide = asyncio.run(
        server.call_tool(
            "get_boss_guide", {"boss": "Count Geonor", "locale": "tr", "evidence_k": 3}
        )
    )
    assert guide.is_error is False
    data = guide.structured_content
    assert data["found"] is True
    assert data["boss"]["act"] == "Act 1"
    assert data["boss"]["damage_types"] == ["physical", "cold"]
    assert data["evidence"]["results"]
    assert data["summary_text"]

    entry = asyncio.run(
        server.call_tool("get_entry", {"query": "Count Geonor", "kind": "boss"})
    )
    assert entry.is_error is False
    assert entry.structured_content["found"] is True
    assert entry.structured_content["kind"] == "boss"
    assert entry.structured_content["entry"]["name"] == "Count Geonor"
    assert entry.structured_content["source"]["license"] == "CC BY-NC-SA 3.0"

    # kind="auto" falls back to the boss table when no game-data entry matches.
    auto = asyncio.run(server.call_tool("get_entry", {"query": "Xesht, We That Are One"}))
    assert auto.is_error is False
    assert auto.structured_content["kind"] == "boss"
    assert auto.structured_content["entry"]["encounter"] == "Breach"

    unknown = asyncio.run(
        server.call_tool("get_boss_guide", {"boss": "Totally Unknown Boss", "locale": "en"})
    )
    assert unknown.is_error is False
    assert unknown.structured_content["found"] is False
    assert "hint" in unknown.structured_content

    with pytest.raises(ToolError, match="locale"):
        asyncio.run(server.call_tool("get_boss_guide", {"boss": "Count Geonor", "locale": "de"}))
    with pytest.raises(ToolError, match="evidence_k"):
        asyncio.run(server.call_tool("get_boss_guide", {"boss": "Count Geonor", "evidence_k": 99}))


def test_stdio_server_roundtrip_including_resources_and_prompts(synthetic_db_paths) -> None:
    import asyncio

    async def run() -> None:
        env = dict(os.environ)
        env["EXILE_MENTOR_DATA_DIR"] = str(synthetic_db_paths.root)
        env["PYTHONIOENCODING"] = "utf-8"
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "exile_mentor", "mcp"],
            env=env,
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                assert init.server_info is not None
                assert init.server_info.name == "exile-mentor"
                tools = await session.list_tools()
                assert {t.name for t in tools.tools} == EXPECTED_TOOLS

                status = await session.call_tool("get_data_status", {})
                assert status.is_error is False
                assert status.structured_content["data_version"] == "9.9.9"
                assert status.structured_content["knowledge"]["ready"] is False

                parsed = await session.call_tool("parse_item", {"item_text": _ring_text()})
                assert parsed.is_error is False
                assert parsed.structured_content["name"] == "Doom Loop"
                assert parsed.structured_content["base"] is None

                explained = await session.call_tool(
                    "explain_item",
                    {"item_text": SYNTHETIC_ITEM, "locale": "en", "include_evidence": False},
                )
                assert explained.is_error is False
                assert explained.structured_content["summary_text"].startswith("**Test Ring (Iron Ring)**")

                bad = await session.call_tool("get_mod_pool", {"base": "Iron Ring", "generation_type": "bogus"})
                assert bad.is_error is True
                assert "Invalid get_mod_pool argument" in bad.content[0].text

                resources = await session.list_resources()
                uris = {str(r.uri) for r in resources.resources}
                assert uris == {
                    "exile-mentor://data/status",
                    "exile-mentor://glossary/tr-en",
                    "exile-mentor://knowledge/sources",
                }
                glossary = await session.read_resource("exile-mentor://glossary/tr-en")
                assert "Energy Shield" in glossary.contents[0].text
                data_status = await session.read_resource("exile-mentor://data/status")
                assert '"ready": true' in data_status.contents[0].text

                prompts = await session.list_prompts()
                assert {p.name for p in prompts.prompts} == {
                    "item-coach",
                    "compare-two-items",
                    "mechanic-tutor",
                    "boss-coach",
                }
                prompt = await session.get_prompt(
                    "item-coach", {"item_text": SYNTHETIC_ITEM, "locale": "tr"}
                )
                assert "explain_item" in prompt.messages[0].content.text
                assert "Turkish" in prompt.messages[0].content.text
                boss_prompt = await session.get_prompt(
                    "boss-coach", {"boss": "Count Geonor", "locale": "tr"}
                )
                boss_text = boss_prompt.messages[0].content.text
                assert "get_boss_guide" in boss_text
                assert "search_knowledge" in boss_text
                assert "Never invent" in boss_text or "invent" in boss_text
                assert "If two sources conflict" in boss_text

    asyncio.run(run())


def test_server_instructions_include_source_conflict_rule() -> None:
    from exile_mentor.mcp_server.server import INSTRUCTIONS

    assert "If sources conflict" in INSTRUCTIONS
    assert "prefer the source tied to the newest game version or revision" in INSTRUCTIONS


@pytest.mark.parametrize("transport", ["bogus"])
def test_cli_rejects_unknown_transport(tmp_path, transport: str) -> None:
    from typer.testing import CliRunner

    from exile_mentor.cli import app

    result = CliRunner().invoke(app, ["mcp", "--data-dir", str(tmp_path), "--transport", transport])
    assert result.exit_code == 2
    assert "stdio" in result.output
