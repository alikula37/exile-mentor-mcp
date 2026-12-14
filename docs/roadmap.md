# Roadmap

ExileMentor is built in three weekly milestones. Each milestone ends with a working, tested increment and a commit.

## Week 1 — Data kernel, item parser, core MCP tools (done)

- [x] Project bootstrap (package, CLI, config, docs)
- [x] RePoE fetch layer with manifest (version, hashes, timestamps)
- [x] SQLite schema + deterministic ingest (bases, mods, tiers, spawn pools, uniques, gems, keywords)
- [x] Clipboard item parser (plain + advanced annotated format)
- [x] Query layer: entry lookup, mod pool for a base + item level, per-base tier computation
- [x] DB-backed enrichment: base resolution, template + roll matching, confidence, explicit unmatched reasons
- [x] MCP server (stdio) with `parse_item`, `get_entry`, `get_mod_pool`, `get_data_status`
- [x] Fixtures from real PoE2 clipboard text + tests
- [x] `parse-item` CLI for local demos

## Week 2 — Grounded explanations (done)

- [x] Turkish clipboard labels (official strings visible on poe2db /tr/ + community glossary) and `locale="auto"` detection
- [x] Bundled EN↔TR terminology glossary (392 terms: 351 source terms + 41 additions/class labels, MIT) and 55 curated bilingual concept cards
- [x] Turkish-aware suffix-tolerant matching + TR→EN query expansion (`yüzükte can` → Life + Ring)
- [x] Knowledge corpus: 68 curated PoE2 Wiki pages (mechanics + `Version 1.0.0` patch notes, CC BY-NC-SA 3.0) + 56 glossary documents (MIT) in a separate `knowledge.sqlite` with FTS5
- [x] Local ONNX E5 embedder (no fastembed; works around Windows DLL blocks) + LanceDB vector index
- [x] Hybrid retrieval: BM25 + dense + RRF (`k=60`), explicit `lexical_only` degradation when dense is unavailable
- [x] Unified entity FTS index in the game-data kernel (27.5k entities) + `search_game_data`
- [x] `explain_item` (deterministic TR/EN line-by-line explanation, tiers, roll positions, concept cards, profile fits, per-concept cited evidence)
- [x] `compare_items` (shared mod pairing, value/tier deltas, property diffs, explicit weapon-DPS formula)
- [x] `manage_build_profile` (local JSON profiles; TR/EN priority normalisation)
- [x] MCP resources (`data/status`, `glossary/tr-en`, `knowledge/sources`) and prompts (`item-coach`, `compare-two-items`, `mechanic-tutor`)
- [x] `build-knowledge` and `explain-item` CLI commands, docs update (86 tests)

## Week 3 — Evidence, packaging, distribution (next)

- [ ] Evaluation harness (`exile-mentor eval`): TR/EN item fixtures, mechanics questions, PoE1-trap refusal set
- [ ] Retrieval & groundedness report in `docs/experiments/` (HitRate@k, MRR/nDCG on a small human-labelled gold set, tier agreement rate, unmatched-reason audit)
- [ ] Streamable HTTP packaging + Dockerfile (Glama "Try in Browser"/deploy compatible), optional auth token
- [ ] Web "Item Lab": line-by-line breakdown, evidence panel, retrieval debug (BM25 vs dense vs RRF), eval dashboard
- [ ] Glama listing (claim + Dockerfile build spec + deploy), PyPI release, README TR/EN
- [ ] Optional: claim the Glama listing, dependabot triage for the `rag` extra

## Known data gaps

- **TR mod text**: Turkish clipboard mod lines are parsed and the base resolves via glossary aliases, but Turkish mod lines are not mapped to English RePoE templates yet; they are flagged `locale_mod_text_untranslated`. English clipboard text (or an English annotated capture) is needed for tier matching.
- **TR base/unique/gem names**: only common base/class aliases are bundled (e.g. `Altın Yüzüğü` → `Gold Ring`, class labels); there is no official bulk TR name export in the current sources.
- Rune, enchant and jewel "enhancement" lines are not linked to item mod records; unique modifier lines are not linked to unique items in RePoE's `uniques.json`.
- Multi-line mods whose text line count differs from their stat count are skipped for matching rather than guessed.
- Some community clipboard fixtures come from a different game patch than the `1.0.0.3.3` export (base renames such as "Expert ..." prefixes, changed roll ranges); the parser still parses them and enrichment reports out-of-range matches as low confidence instead of hiding them.
- Official trade API returned only an HTML shell from this environment, so no price/comps tool was added.

## Later ideas (not committed)

- Official trade API comps / price snapshot tool (when a reachable endpoint or community price feed is chosen)
- Patch-aware "what changed for my build" coach
- Leveling / campaign coach
- Larger embedding model as default with quantized fallback
