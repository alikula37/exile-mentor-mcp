# ExileMentor MCP

**Evidence-first, bilingual (Turkish / English) Path of Exile 2 item and mechanics mentor — as an MCP server + CLI.**

Paste an item copied from the game (`Ctrl+C`), and ExileMentor explains every line in plain language, resolves mod tiers and roll ranges against datamined game data, and backs every claim with a source. Built for Path of Exile 2 **1.0** (*Conquerors of Wraeclast*).

> Independent community project. Not affiliated with or endorsed by Grinding Gear Games. Path of Exile 2 is a trademark of Grinding Gear Games.

## Status

Under active development (Week 1 of the roadmap: data pipeline + item parser + core MCP tools).

## Roadmap

| Week | Scope | Status |
| --- | --- | --- |
| 1 | RePoE 1.0 ingest → SQLite, TR/EN item text parser, `parse_item`, `get_entry`, `get_mod_pool`, `get_data_status` | in progress |
| 2 | Hybrid retrieval (SQLite FTS5 + LanceDB + multilingual-e5 + RRF) over mechanics/wiki/glossary, `search_game_data`, `search_knowledge`, `explain_item`, `compare_items`, `manage_build_profile` | planned |
| 3 | Evaluation harness + gold set, Docker + Streamable HTTP, web "Item Lab", Glama listing, PyPI release | planned |

See [docs/roadmap.md](docs/roadmap.md) and [docs/architecture.md](docs/architecture.md).

## Quick start (development)

```powershell
uv sync --extra dev
uv run exile-mentor info
```

Local data (raw RePoE JSON + generated SQLite) is stored outside the repository:

- override with `--data-dir <path>` or `EXILE_MENTOR_DATA_DIR`
- default is the OS user-data directory (`%LOCALAPPDATA%\exile-mentor` on Windows)

## Data sources and licensing

- [RePoE fork for PoE 2](https://github.com/repoe-fork/poe2) — datamined game data (JSON exports).
- [PoE2 Wiki](https://www.poe2wiki.net/) — community wiki text, CC BY-NC-SA 3.0 (kept in a separate, attributed tier; added in Week 2).
- Official trade API (`pathofexile2.com`) — public read-only endpoints, rate-limit friendly (Week 2).

Game data and item names remain the intellectual property of Grinding Gear Games. This project is free and non-commercial.

## License

MIT — see [LICENSE](LICENSE).
