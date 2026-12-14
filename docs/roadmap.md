# Roadmap

ExileMentor is built in three weekly milestones. Each milestone ends with a working, tested increment and a commit.

## Week 1 — Data kernel, item parser, core MCP tools

- [x] Project bootstrap (package, CLI, config, docs)
- [ ] RePoE fetch layer with manifest (version, hashes, timestamps)
- [ ] SQLite schema + deterministic ingest (bases, mods, tiers, spawn pools, uniques, gems, keywords)
- [ ] TR/EN clipboard item parser (plain + advanced annotated format)
- [ ] Query layer: entry lookup, mod pool for a base + item level
- [ ] MCP server (stdio) with `parse_item`, `get_entry`, `get_mod_pool`, `get_data_status`
- [ ] Fixtures from real PoE2 1.0 clipboard text + tests

## Week 2 — Grounded explanations

- [ ] Knowledge corpus (poe2wiki mechanics, curated TR/EN glossary, patch notes) in a separate attributed tier
- [ ] Hybrid retrieval: SQLite FTS5 (BM25) + LanceDB vectors (`intfloat/multilingual-e5-large`) + RRF, cross-lingual TR↔EN
- [ ] `search_game_data`, `search_knowledge`, `explain_item`, `compare_items`, `manage_build_profile`
- [ ] Evidence/citation binding: every explanation chunk carries a source reference; "no data" is explicit
- [ ] MCP resources + prompts (`item-coach`, `keep-or-sell`, `mechanic-tutor`)

## Week 3 — Evidence, packaging, distribution

- [ ] Evaluation harness (`exile-mentor eval`): TR/EN item fixtures, mechanics questions, PoE1-trap refusal set
- [ ] Retrieval & groundedness report in `docs/experiments/`
- [ ] Streamable HTTP transport + Dockerfile (Glama "Try in Browser"/deploy compatible)
- [ ] Web "Item Lab": line-by-line breakdown, evidence panel, retrieval debug, eval dashboard
- [ ] Glama listing (claim + Dockerfile build spec + deploy), PyPI release, README TR/EN

## Later ideas (not committed)

- Official trade API comps / price snapshot tool
- Patch-aware "what changed for my build" coach
- Leveling / campaign coach
