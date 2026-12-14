# Roadmap

ExileMentor is built in three weekly milestones. Each milestone ends with a working, tested increment and a commit.

## Week 1 — Data kernel, item parser, core MCP tools (done)

- [x] Project bootstrap (package, CLI, config, docs)
- [x] RePoE fetch layer with manifest (version, hashes, timestamps)
- [x] SQLite schema + deterministic ingest (bases, mods, tiers, spawn pools, uniques, gems, keywords)
- [x] TR/EN clipboard item parser (plain + advanced annotated format; English parser + localized label tables prepared for TR)
- [x] Query layer: entry lookup, mod pool for a base + item level, per-base tier computation
- [x] DB-backed enrichment: base resolution, template + roll matching, confidence, explicit unmatched reasons
- [x] MCP server (stdio) with `parse_item`, `get_entry`, `get_mod_pool`, `get_data_status` (MCP Python SDK v2, read-only annotations, structured output)
- [x] Fixtures from real PoE2 clipboard text + tests (36 tests)
- [x] `parse-item` CLI for local demos

## Week 2 — Grounded explanations

- [ ] Turkish clipboard labels + curated TR↔EN terminology layer (item, mod, keyword names)
- [ ] Knowledge corpus (poe2wiki mechanics, curated TR/EN glossary, patch notes) in a separate attributed tier
- [ ] Hybrid retrieval: SQLite FTS5 (BM25) + LanceDB vectors (`intfloat/multilingual-e5-large`) + RRF, cross-lingual TR↔EN
- [ ] `search_game_data`, `search_knowledge`, `explain_item`, `compare_items`, `manage_build_profile`
- [ ] Evidence/citation binding: every explanation chunk carries a source reference; "no data" is explicit
- [ ] MCP resources + prompts (`item-coach`, `keep-or-sell`, `mechanic-tutor`)

## Week 3 — Evidence, packaging, distribution

- [ ] Evaluation harness (`exile-mentor eval`): TR/EN item fixtures, mechanics questions, PoE1-trap refusal set
- [ ] Retrieval & groundedness report in `docs/experiments/`
- [ ] Streamable HTTP packaging + Dockerfile (Glama "Try in Browser"/deploy compatible)
- [ ] Web "Item Lab": line-by-line breakdown, evidence panel, retrieval debug, eval dashboard
- [ ] Glama listing (claim + Dockerfile build spec + deploy), PyPI release, README TR/EN

## Known data gaps (honest limits of the current RePoE export)

- Rune, enchant and jewel "enhancement" lines are not linked to item mod records; they are parsed and flagged with an unmatched reason.
- Unique modifier lines are not linked to unique items in RePoE's `uniques.json`; `parse_item` keeps them with `unmatched_reason: "unique"`.
- Multi-line mods whose text line count differs from their stat count are skipped for matching rather than guessed.
- Some community clipboard fixtures come from a different game patch than the `1.0.0.3.3` export (base renames such as "Expert ..." prefixes, changed roll ranges); the parser still parses them and enrichment reports out-of-range matches as low confidence instead of hiding them.

## Later ideas (not committed)

- Official trade API comps / price snapshot tool
- Patch-aware "what changed for my build" coach
- Leveling / campaign coach
