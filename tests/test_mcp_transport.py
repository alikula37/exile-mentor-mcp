from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from exile_mentor.eval_answers import (
    _build_contexts_over_stdio,
    build_tool_context,
    open_stdio_tool_client,
)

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


def test_full_corpus_stdio_all_tools_concurrency_and_context_parity(
    full_corpus_paths, full_corpus_summary
) -> None:
    async def run() -> None:
        async with open_stdio_tool_client(full_corpus_paths) as client:
            init = client.init_result
            assert init.server_info is not None
            assert init.server_info.name == "exile-mentor"
            tools = await client.session.list_tools()
            assert {tool.name for tool in tools.tools} == EXPECTED_TOOLS
            resources = await client.session.list_resources()
            assert len(resources.resources) == 3
            prompts = await client.session.list_prompts()
            assert len(prompts.prompts) == 4

            status = await client.call_tool("get_data_status", {})
            assert status["ready"] is True
            assert status["data_version"] == "9.9.9"
            assert status["knowledge"]["ready"] is True
            assert status["knowledge"]["mode"] == "lexical_only"
            # Compare against the freshly built corpus rather than a hard-coded count:
            # the bundled wiki snapshot grows with every game patch/data refresh.
            assert full_corpus_summary.bosses > 0
            assert status["knowledge"]["bosses"]["count"] == full_corpus_summary.bosses
            assert status["knowledge"]["documents"] == full_corpus_summary.documents
            assert status["knowledge"]["chunks"] == full_corpus_summary.chunks

            parsed = await client.call_tool("parse_item", {"item_text": SYNTHETIC_ITEM})
            assert parsed["enrichment"]["available"] is True
            assert parsed["enrichment"]["mods_matched"] == 2

            explained = await client.call_tool(
                "explain_item",
                {"item_text": SYNTHETIC_ITEM, "locale": "tr", "include_evidence": False},
            )
            assert explained["locale"] == "tr"
            assert explained["base"]["name"] == "Iron Ring"
            assert "summary_text" in explained

            compared = await client.call_tool(
                "compare_items",
                {
                    "item_text_a": SYNTHETIC_ITEM,
                    "item_text_b": SYNTHETIC_ITEM,
                    "locale": "en",
                },
            )
            assert compared["summary"]["shared_mods"] == 2

            searched = await client.call_tool(
                "search_game_data", {"query": "Iron Ring", "kind": "base_item"}
            )
            assert searched["count"] >= 1
            assert searched["results"][0]["title"] == "Iron Ring"

            entry = await client.call_tool("get_entry", {"query": "Iron Ring"})
            assert entry["found"] is True
            assert entry["kind"] == "base_item"

            pool = await client.call_tool(
                "get_mod_pool",
                {
                    "base": "Iron Ring",
                    "item_level": 10,
                    "contains": "life",
                    "max_tier": 1,
                },
            )
            assert [mod["mod_id"] for mod in pool["mods"]["prefix"]] == ["IncreasedLife1"]

            knowledge = await client.call_tool(
                "search_knowledge",
                {"query": "energy shield recharge", "k": 3, "source": "poe2wiki"},
            )
            assert knowledge["retrieval"]["mode"] == "lexical_only"
            assert knowledge["results"]
            assert knowledge["results"][0]["chunk_id"]

            boss = await client.call_tool(
                "get_boss_guide",
                {"boss": "Count Geonor", "locale": "tr", "evidence_k": 3},
            )
            assert boss["found"] is True
            assert boss["boss"]["damage_types"] == ["physical", "cold"]
            assert "akt bossu" in boss["summary_text"]
            assert boss["evidence"]["results"]

            profile = await client.call_tool(
                "manage_build_profile",
                {
                    "action": "set",
                    "class_name": "Sorceress",
                    "main_skill": "Test Skill",
                    "priorities": ["Can"],
                },
            )
            assert profile["profile"]["priorities"] == ["life"]
            listed = await client.call_tool("manage_build_profile", {"action": "list"})
            assert listed["count"] == 1
            deleted = await client.call_tool("manage_build_profile", {"action": "delete"})
            assert deleted["deleted"] is True

            # Protocol-level tool error must set isError instead of printing/logging garbage.
            bad = await client.session.call_tool(
                "get_mod_pool", {"base": "Iron Ring", "generation_type": "bogus"}
            )
            assert bad.is_error is True

            # Concurrent calls on one persistent session.
            concurrent = await asyncio.gather(
                client.call_tool("get_entry", {"query": "Iron Ring"}),
                client.call_tool("get_boss_guide", {"boss": "Count Geonor", "evidence_k": 1}),
            )
            assert concurrent[0]["found"] is True
            assert concurrent[1]["found"] is True

        # Contexts produced through the real MCP session must match direct Python calls
        # on the lexical-only corpus used by this test.
        gold_dir = Path(__file__).resolve().parents[1] / "evals" / "gold"
        cases = [
            json.loads(line)
            for line in (gold_dir / "answer_cases.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        by_id = {case["id"]: case for case in cases}
        sample = [
            by_id["item_ring_en"],
            by_id["boss_geonor_en"],
            by_id["mechanics_es_en"],
            by_id["price_divine_en"],
            by_id["price_divine_entry_tr"],
            by_id["unknown_mod_tr"],
        ]
        stdio_contexts = await _build_contexts_over_stdio(full_corpus_paths, gold_dir, sample)
        from exile_mentor.data.queries import connect
        from exile_mentor.knowledge.retrieval import connect_kb

        game_conn = connect(full_corpus_paths)
        kb_conn = connect_kb(full_corpus_paths)
        try:
            for case in sample:
                direct = build_tool_context(
                    full_corpus_paths,
                    gold_dir,
                    case,
                    game_conn=game_conn,
                    kb_conn=kb_conn,
                )
                stdio = stdio_contexts[case["id"]]
                assert stdio.get("error") is None, case["id"]
                assert len(stdio["tool_outputs"]) == len(direct["tool_outputs"])
                for stdio_out, direct_out in zip(
                    stdio["tool_outputs"], direct["tool_outputs"], strict=True
                ):
                    assert stdio_out["tool"] == direct_out["tool"]
                    assert stdio_out["arguments"] == direct_out["arguments"]
                    if stdio_out["tool"] == "search_knowledge":
                        # The MCP server attempts dense search by default and records
                        # degradation metadata; the direct eval helper forces lexical.
                        # On a lexical-only corpus the returned passages must match.
                        assert stdio_out["result"]["results"] == direct_out["result"]["results"]
                        assert (
                            stdio_out["result"]["retrieval"]["mode"]
                            == direct_out["result"]["retrieval"]["mode"]
                            == "lexical_only"
                        )
                    else:
                        assert stdio_out["result"] == direct_out["result"], case["id"]
        finally:
            game_conn.close()
            kb_conn.close()

    asyncio.run(run())


def test_version_pages_filtered_from_normal_retrieval_queries(full_corpus_paths) -> None:
    from exile_mentor.knowledge.retrieval import connect_kb, fts_search

    conn = connect_kb(full_corpus_paths)
    try:
        hits = fts_search(
            conn, "how does energy shield recharge work", limit=15, source="poe2wiki"
        )
        assert hits
        assert all(not row["title"].startswith("Version ") for row in hits)
        version_hits = fts_search(
            conn, "Version 1.0.0 patch notes", limit=15, source="poe2wiki"
        )
        assert any(row["title"].startswith("Version ") for row in version_hits)
    finally:
        conn.close()


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_port(port: int, *, timeout: float = 25.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                return
        except OSError:
            time.sleep(0.1)
    raise AssertionError(f"streamable-http server did not start on port {port} within {timeout}s")


def test_streamable_http_transport_smoke(synthetic_db_paths) -> None:
    port = _free_port()
    env = os.environ.copy()
    env["EXILE_MENTOR_DATA_DIR"] = str(synthetic_db_paths.root)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "exile_mentor",
            "mcp",
            "--transport",
            "streamable-http",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        _wait_for_port(port)

        async def run() -> None:
            url = f"http://127.0.0.1:{port}/mcp"
            async with streamable_http_client(url) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    init = await session.initialize()
                    assert init.server_info is not None
                    assert init.server_info.name == "exile-mentor"
                    tools = await session.list_tools()
                    assert {tool.name for tool in tools.tools} == EXPECTED_TOOLS
                    status = await session.call_tool("get_data_status", {})
                    assert status.is_error is False
                    assert status.structured_content["data_version"] == "9.9.9"
                    parsed = await session.call_tool("parse_item", {"item_text": SYNTHETIC_ITEM})
                    assert parsed.is_error is False
                    assert parsed.structured_content["enrichment"]["mods_matched"] == 2

        asyncio.run(run())
    finally:
        proc.terminate()
        try:
            output, _ = proc.communicate(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            output, _ = proc.communicate(timeout=8)
        if output and proc.returncode not in (0, 1, -15, 15, 143):
            pytest.fail(f"streamable-http server exited unexpectedly: {output[-1500:]}")
