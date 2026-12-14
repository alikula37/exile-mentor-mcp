# ExileMentor MCP

**Evidence-first, bilingual (Turkish / English) Path of Exile 2 item and mechanics mentor — as an MCP server + CLI.**

Paste an item copied from the game (`Ctrl+C`), and ExileMentor parses every line, resolves the base type, matches each mod to datamined game data, and attaches per-base tier, family size, roll ranges and a source reference. Built for Path of Exile 2 **1.0** (*Conquerors of Wraeclast*).

> Independent community project. Not affiliated with or endorsed by Grinding Gear Games. Path of Exile 2 is a trademark of Grinding Gear Games.

## Status

**Week 1 complete** — data kernel, item parser, DB-backed enrichment, and the first 4 MCP tools (36 tests, 100% offline, no LLM key needed).

| Week | Scope | Status |
| --- | --- | --- |
| 1 | RePoE 1.0 ingest → SQLite, TR/EN item text parser, `parse_item`, `get_entry`, `get_mod_pool`, `get_data_status` | done |
| 2 | Hybrid retrieval (SQLite FTS5 + LanceDB + multilingual-e5 + RRF) over mechanics/wiki/glossary, `search_game_data`, `search_knowledge`, `explain_item`, `compare_items`, `manage_build_profile` | next |
| 3 | Evaluation harness + gold set, Docker + Streamable HTTP, web "Item Lab", Glama listing, PyPI release | planned |

See [docs/roadmap.md](docs/roadmap.md) and [docs/architecture.md](docs/architecture.md).

## MCP tools (Week 1)

| Tool | What it does |
| --- | --- |
| `parse_item` | Raw `Ctrl+C` item text (plain or annotated advanced format) → structured item, resolved base, mod matches with per-base tier/family size, roll ranges, confidence, and explicit `unmatched_reason` for lines the dataset cannot cover (runes, enchants, unique mods). |
| `get_entry` | Look up one record by id or name: base item, unique identity, gem, keyword, item class or mod. Returns `other_matches` / `candidates` instead of guessing. |
| `get_mod_pool` | Mods that can spawn on a base item, grouped by generation type, with per-base tiers, required level, roll ranges and stats. Filters: `item_level`, `generation_type`, `contains`, `max_tier`. |
| `get_data_status` | Dataset version, fetch/build timestamps, row counts and interpretation notes. |

All tools are annotated read-only and return structured JSON. Tiers follow in-game advanced item descriptions: within a mod group, **tier 1 is the highest required level spawnable on that base** (verified against annotated clipboard text: annotated tiers agreed with the data kernel 4/4 on the test belt and 7/7 on the test body armour).

Example (`parse-item` CLI, real 1.0 data snapshot `1.0.0.3.3`):

```
Rare · Doom Loop (Gold Ring)
base: Gold Ring [Rings] drop level 40 (resolved by name)
explicit  +130 to maximum Life   -> IncreasedLife8 (Virile)       data T1/8   high
explicit  +150 to maximum Mana   -> IncreasedMana11 (Blue)        data T2/12  high
explicit  +34% to Fire Resistance -> FireResist6 (of the Volcano) data T3/8   high
explicit  +33% to Cold Resistance -> ColdResist6 (of the Polar Bear) data T3/8 high
explicit  +17 to Strength        -> Strength4 (of the Lion)       data T5/8   high
matched 6/6 mod lines
```

## Quick start (development)

```powershell
uv sync --extra dev
uv run exile-mentor info
```

> On Windows machines with Application Control policies that block `uv`'s venv launcher, create the venv with `python -m venv .venv` and install with `uv pip install -e ".[dev]" --python .venv\Scripts\python.exe`.

Local data (raw RePoE JSON + generated SQLite) is stored outside the repository:

- override with `--data-dir <path>` or `EXILE_MENTOR_DATA_DIR`
- default is the OS user-data directory (`%LOCALAPPDATA%\exile-mentor` on Windows)

### Build the data kernel

```powershell
exile-mentor fetch-data     # downloads RePoE JSON files + writes manifest (version, SHA-256, timestamps)
exile-mentor build-db       # deterministic SQLite ingest (~5-17 s, ~174 MB)
exile-mentor info           # shows resolved paths
```

### Try the parser from the CLI

```powershell
exile-mentor parse-item tests/fixtures/items/rare_ring_plain_en.txt
exile-mentor parse-item tests/fixtures/items/rare_belt_annotated_en.txt --json
```

### Connect an MCP client

```json
{
  "mcpServers": {
    "exile-mentor": {
      "command": "uv",
      "args": ["--directory", "C:/path/to/exile-mentor-mcp", "run", "exile-mentor", "mcp"],
      "env": { "EXILE_MENTOR_DATA_DIR": "C:/path/to/exile-mentor-data" }
    }
  }
}
```

Run the server manually with `exile-mentor mcp` (stdio). A Streamable HTTP transport is wired (`exile-mentor mcp --transport streamable-http --port 8765`) and will be packaged with Docker in Week 3.

## Repository layout

```
src/exile_mentor/
  config.py            data directory resolution
  textnorm.py          PoE markup + template normalisation
  cli.py               info, fetch-data, build-db, parse-item, mcp
  data/
    fetch.py           RePoE fetch + manifest
    schema.py          SQLite schema (v1)
    build.py           deterministic ingest
    queries.py         entries, mod pools, tiers, status
  parser/
    item_text.py       clipboard parser (plain + annotated)
    enrich.py          base resolution + mod matching + confidence
  mcp_server/
    server.py          MCPServer (MCP SDK v2) with 4 read-only tools
tests/                 36 tests + real clipboard fixtures
docs/                  architecture, roadmap
```

## Data sources and licensing

- [RePoE fork for PoE 2](https://github.com/repoe-fork/poe2) — datamined game data (JSON exports, currently `1.0.0.3.3`).
- [PoE2 Wiki](https://www.poe2wiki.net/) — community wiki text, CC BY-NC-SA 3.0 (kept in a separate, attributed tier; added in Week 2).
- Official trade API (`pathofexile2.com`) — public read-only endpoints, rate-limit friendly (Week 2/3).

Game data and item names remain the intellectual property of Grinding Gear Games. This project is free and non-commercial and never reads game memory, automates input or asks for login tokens.

## License

MIT — see [LICENSE](LICENSE).
