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


def _ring_text() -> str:
    return (FIXTURES / "rare_ring_plain_en.txt").read_text(encoding="utf-8")


def test_server_exposes_week1_tools_with_readonly_annotations(synthetic_db_paths) -> None:
    import asyncio

    server = create_server(synthetic_db_paths)
    tools = asyncio.run(server.list_tools())
    by_name = {t.name: t for t in tools}
    assert set(by_name) == {"parse_item", "get_entry", "get_mod_pool", "get_data_status"}
    for tool in tools:
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False
        assert tool.description and len(tool.description) > 80
    assert set(by_name["get_mod_pool"].input_schema["properties"]) == {
        "base",
        "item_level",
        "generation_type",
        "contains",
        "max_tier",
    }
    assert by_name["get_mod_pool"].input_schema["required"] == ["base"]


def test_parse_item_tool_enriches_item(synthetic_db_paths) -> None:
    import asyncio

    server = create_server(synthetic_db_paths)
    text = (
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
    result = asyncio.run(server.call_tool("parse_item", {"item_text": text}))
    assert result.is_error is False
    data = result.structured_content
    assert data["base"]["name"] == "Iron Ring"
    assert data["enrichment"]["available"] is True
    assert data["enrichment"]["mods_matched"] == 2
    assert [m["category"] for m in data["mods"]] == ["implicit", "explicit"]
    assert data["mods"][1]["match"]["mod_id"] == "IncreasedLife1"

    with pytest.raises(ToolError, match="Unsupported locale"):
        asyncio.run(server.call_tool("parse_item", {"item_text": text, "locale": "de"}))


def test_parse_item_without_database_returns_parsed_facts_and_hint(tmp_path) -> None:
    import asyncio

    from exile_mentor.config import resolve_paths

    server = create_server(resolve_paths(tmp_path))
    text = _ring_text()
    result = asyncio.run(server.call_tool("parse_item", {"item_text": text}))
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


def test_stdio_server_roundtrip_with_real_cli(synthetic_db_paths) -> None:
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
                assert {t.name for t in tools.tools} == {
                    "parse_item",
                    "get_entry",
                    "get_mod_pool",
                    "get_data_status",
                }
                status = await session.call_tool("get_data_status", {})
                assert status.is_error is False
                assert status.structured_content["data_version"] == "9.9.9"

                parsed = await session.call_tool("parse_item", {"item_text": _ring_text()})
                assert parsed.is_error is False
                assert parsed.structured_content["name"] == "Doom Loop"
                # Gold Ring does not exist in the tiny synthetic kernel, so base stays unresolved.
                assert parsed.structured_content["base"] is None

                bad = await session.call_tool("get_mod_pool", {"base": "Iron Ring", "generation_type": "bogus"})
                assert bad.is_error is True
                assert "Invalid get_mod_pool argument" in bad.content[0].text

    asyncio.run(run())


@pytest.mark.parametrize("transport", ["bogus"])
def test_cli_rejects_unknown_transport(tmp_path, transport: str) -> None:
    from typer.testing import CliRunner

    from exile_mentor.cli import app

    result = CliRunner().invoke(app, ["mcp", "--data-dir", str(tmp_path), "--transport", transport])
    assert result.exit_code == 2
    assert "stdio" in result.output
