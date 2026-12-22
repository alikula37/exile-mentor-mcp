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

## Week 2.5 — Turkish entity names (done)

- [x] `fetch-tr-names` CLI: harvest poe2db `/tr/` class + unique pages (cached under `raw/poedb/`, 61 pages) → 4,322 rows: 2,339 base items, 271 currencies, 1,202 gems, 510 uniques (with Turkish base types)
- [x] Bundled `knowledge/data/tr_names.tsv` (attributed, CC BY-NC-SA 3.0 poe2db wiki pages; official TR localization strings)
- [x] Slug alignment against RePoE English names (`slugify`), coverage: base items 3,950/5,500 named base rows, gems 1,240/1,492, uniques 498/517
- [x] Integration: TR names in the entity FTS index (`alt_names`), `get_entry` Turkish lookup with `matched_tr_name`, `resolve_base` (`Demir Yüzüğü` → Iron Ring, `resolved_by: tr_name`), `expand_query` (`tr_name` matches), profile `main_skill` accepts Turkish gem names
- [x] Suffix-tolerant lookup and query matching (`Yüce Küre` → `Yüce Küresi` → Exalted Orb; `Altın Yüzük` → `Altın Yüzüğü` → Gold Ring)
- [x] 7 new tests (93 total)

## Week 2.6 — Turkish mod/stat templates + remaining-gap research (done)

- [x] `fetch-tr-mods` CLI: parse poe2db `/tr/` class-page `ModsView` payloads (63 pages) + base-item implicit cards (55 pages), cached under `raw/poedb/`
- [x] Roll-range-validated alignment to RePoE mod ids (pool key → global key → fuzzy family + roll ranges → domain-unique range; ambiguous entries skipped, never guessed)
- [x] Bundled `knowledge/data/tr_mod_templates.tsv`: **1,691 rows / 1,616 RePoE mod ids** (item prefix 537, suffix 389, corrupted 74, implicit 264, desecrated 169, flask 52, jewel/misc 206); 54 unresolved duplicate conflicts kept first-seen; translated variants preferred over untranslated English duplicates (current bundled file after the 2026-12-19 refresh: 1,701 rows / 1,626 mod ids aligned to RePoE `1.0.0.5.3`)
- [x] Enrichment integration: Turkish clipboard mod lines resolve to RePoE mods with per-base tiers and roll checks (`match_details.matched_via = "tr_template"`, `tr_affix`, `tr_display_template`); TR fixture ring now matches **6/6** (implicit rarity → `RingImplicitItemFoundRarityIncrease1`, life T1/8, mana T2/12, fire res T3/8, cold res T3/8, strength T5/8)
- [x] Individual `/tr/<Gem>` page fallback in `fetch-tr-names`: 129 non-placeholder uncovered gems resolved from page titles → gems 1,240 → **1,415/1,492 (94.8%)**; 4,451 total names
- [x] poe2db href preserved in `tr_names.tsv` (5th column) so external links keep working case (`The_Masters_Reach`)
- [x] `get_entry` external references for poe2db-only entities absent from RePoE (18 uniques): `found=false` + `external_matches` (TR name, English name, TR base, poe2db URL); `expand_query` still translates them
- [x] `NOTICE.md` + LICENSE clarification: code MIT; NC-derived data files separated and attributed
- [x] 10 new tests (103 total)
- [x] Bundled PoE2 Wiki snapshot (`knowledge/data/wiki_snapshot.json`, 68 pages, CC BY-NC-SA 3.0) + `build-knowledge --offline` for container builds; 1 new test (104 total)

## Week 3 — Evidence, packaging, distribution (in progress)

- [x] Evaluation harness (`exile-mentor eval`): 26 item cases, 55 boss records × 4 structured fields, 201 EN/TR retrieval queries (99 curated + 30 template + 72 open-ended with primary/secondary graded labels), 15 abstention cases, grounding/citation and localization contracts; CI `Evaluation baseline` job with `--fail-under 0.90` and report artifact
- [x] v0.4.1 baseline reports: `docs/experiments/2026-12-15-baseline.md`, `...-hybrid-retrieval.md`, `...-answer-eval.md`, `...-open-ended-dev-{lexical,hybrid}.md` + `docs/evaluation.md`: item/boss/abstention/grounding/localization 100%; lexical curated nDCG 0.972, hybrid 0.960, template 100%; frozen 72-query open-ended holdout lexical Hit@5 **59.7%** (nDCG 0.474, graded 0.440) and hybrid **68.1%** (nDCG 0.520, graded 0.482); 36-query dev split lexical 83.3% / hybrid 91.7%; composite **~92.9%**; citation integrity 100%.
- [x] LLM-judge answer-level evaluation via OpenCode (v0.4.1: **301 cases × 2 cheap students = 602 answers over real MCP stdio**, 2 primary independent judges + MiniMax sensitivity judge, 50 calibration rows): primary consensus **95.7% / 87.7%**, paired diff **+8.0 pp** (95% CI +3.6–12.6, McNemar p=0.000717); calibration 46/50, 46/50, 47/50; primary grounded agreement 94.85% (κ 0.525); MiniMax sensitivity agreement 93.0% (κ 0.414), strict all-3 pass 95.7% / 84.7%; all 50 primary failures groundedness-only; 1,847 live calls + 711 cache hits, 0 errors, reported cost $0. (v0.4.0 150-case baseline: 94.7%/82.7%, paired +12.0 pp, 40 calibration rows, Hy4 sensitivity also)
- [x] Dense/hybrid comparison on Linux-verifiable local build (1,856 vectors) + manual CI workflow `.github/workflows/eval-hybrid.yml`
- [x] Evaluation hardening (v0.4.2 retrieval phase-2): strict version-topic detection, removal of reverse English→Turkish glossary pollution, dense query expansion (query + capped canonical terms), 13 new concept cards (68 total) + 3 glossary additions (430 terms / 79 additions), 60-query dev2 and 48-query fresh holdout2 authored before changes; fresh holdout2 lexical Hit@5 66.7→77.1% / nDCG 0.448→0.552, hybrid 58.3→72.9% / nDCG 0.393→0.547; legacy 72 open-ended lexical 77.8% / hybrid 79.2%; curated/template 100%, citations 100%, composite 0.9496/0.9518; dev splits 100% (overfit reference, not generalization); 162 tests; answer eval not re-run (latest v0.4.1 301-case stdio)
- [x] Evaluation hardening (v0.4.1): dev-split open-ended retrieval tuning (version-page filter, page-diversity rerank cap 2, 15 Turkish colloquial glossary rows + concept aliases), 36-query dev split + `--retrieval-file`, frozen holdout evaluated after tuning; 301-case answer gold + 50 calibration rows + locale-tolerant/rounded-aware deterministic token checks; full 301-case answer eval over `--transport stdio`; regenerated 50-row human review packet
- [x] Evaluation hardening (v0.4.0): paired bootstrap/McNemar comparisons, error classification + completed-only metrics, resumable JSONL response cache, deterministic numeric/citation-token checks, open-ended retrieval slice (72 queries, graded labels, primary-title leakage test), real MCP stdio full-corpus/all-10-tools/concurrency/context-parity tests, Streamable HTTP smoke test, `eval-answers --transport stdio`, 150-case answer gold + 40-row calibration + second sensitivity judge (`hy4-flash`)
- [x] Evaluation hardening (v0.3.0): expanded answer gold set to 50 cases, optional third sensitivity judge, retrieval ranking + Turkish synonym tuning (`Ticaret → Trading`), stdin prompt transport for long judge contexts, human review packet generated
- [ ] Remaining evaluation gaps: human spot-check/adjudication + second human annotator agreement, further open-ended retrieval improvement only on new dev splits (fresh holdout2 kept frozen; the offline cross-encoder reranker is shipped in v0.6.0 with Arctic v2 + Jina v2 as default and measured on holdout2/gold, but answer-level LLM-judge eval and the composite score have not been re-run on v0.6.0), long/multi-turn live MCP client runs
- [x] Container packaging: repository `Dockerfile` (stdio) + Streamable HTTP transport; bundled offline PoE2 Wiki snapshot (`build-knowledge --offline`) so container builds need no wiki network
- [x] Glama listing claimed, build spec configured, release published; verified in Glama's Try in Browser sandbox (data kernel + lexical corpus ready)
- [x] **Refresh/staleness system for league changes**: `sources_manifest.json` provenance; `exile-mentor refresh --check` / `refresh` detects & updates RePoE kernel, poe2db TR names/mod templates (release/league + RePoE alignment + missing mod ids), upstream glossary hash, curated concept cards (review flag), wiki catalog/snapshot (page revisions, category-discovered boss/encounter pages, Cargo latest game version), knowledge corpus and boss data; `get_data_status.freshness`; MediaWiki retry/backoff for Cloudflare 429s
- [x] **Boss/encounter corpus + structured data**: wiki catalog expanded to 203 raw pages (refreshed 2026-12-15: 68 mechanics/patch + 135 boss/encounter/act pages; 198 wiki docs, 254 total docs, 1,856 chunks); `bosses`/`bosses_fts` tables in knowledge.sqlite with 135 structured records (damage types, resistances/weaknesses, enemy types, abilities, phases, preparation tips, drops, tables, version-history caveats, revision citations); `get_boss_guide` tool, `get_entry(kind="boss"|"encounter")` + auto fallback, `boss-coach` prompt, updated server instructions; `MonsterBox`/skill-table/tips/version-history extraction with no guessing (current 2026-12-19 snapshot: 207 raw pages → 202 wiki docs, 271 total docs / 1,923 chunks, 138 structured records)
- [x] **Retrieval tuning**: boss tables/skills/tips appended to citable documents; English/Turkish question stopwords; section-aware BM25 ranking (Encounter/Phase/Skills/Preparation boosted, Trivia/Videos/Lore downranked); boss/encounter vocabulary added to glossary (412 terms); query-normalization (product-name/question boilerplate stripping), page-title token-match boost, `Trading↔Ticaret` synonym and short Turkish noun suffixes improved lexical curated nDCG@5 from 0.922 → 0.948 and cleared template/synonym misses
- [x] **v0.2.0 onboarding**: `exile-mentor setup` (checksum-verified data pack / local fallback), `doctor`, `mcp-config`, dependency-free local `ui`, data pack export + release workflow; Python 3.11+ (3.10 EOL)
- [x] **Automation/trust**: CI matrix (3.11–3.13), RAG-extra CI, PyPI Trusted Publishing workflow, daily data freshness refresh workflow with auto-refresh PR + auto-merge request, Dependabot config + patched lockfile, pure-MIT LICENSE, SECURITY/CONTRIBUTING/CHANGELOG/issue templates
- [x] **Boss data honesty**: `coverage` + missing-field reporting, version-history caveats, clearly-labelled `derived_advice`, field-level metrics; not marketed as a complete strategy guide
- [ ] Optional auth token for hosted Streamable HTTP transport; Glama hosted "Deploy Server" needs a Glama workspace subscription (not purchased)
- [ ] Web "Item Lab" rich version (line-by-line breakdown, retrieval debug BM25 vs dense vs RRF, eval dashboard)
- [x] v0.2.0 PyPI publish + GitHub release/tag + checksum-verified data pack; v0.2.1 Glama build-fix patch; v0.3.0, v0.4.0 and v0.4.1 PyPI/GitHub releases + checksum-verified data packs (v0.4.1 Release run `50109081586` success; clean PyPI install + setup + doctor smoke-tested; CI `50108752565` and Linux hybrid `50108072702` success; tokenizers<1.0 pin verified)
- [x] **v0.5.0** PyPI/GitHub release published 2026-12-22 (Release run `51005118723`, CI run `51005091609`): 13 tools, canonical query bridge, optional offline ONNX reranker (BGE default / GTE / Jina v2), contextual chunk headers, glossary policy, Snowflake Arctic v2 embedding option, bundled snapshot refreshed 2026-12-19 (RePoE `1.0.0.5.3`, poe2db `1.0.0C`, wiki `1.0.0c`; 207 pages → 271 documents / 1,923 chunks / 138 boss records), data pack `exile-mentor-data-0.5.0.zip` (+`.sha256`, 18,553,995 bytes), lexical-only. `0.4.2` was never released separately; its phase-2 work shipped inside `0.5.0`.
- [x] **Setup/doctor hybrid fix (shipped in 0.6.0)**: `setup --with-embeddings` checks `[rag]` first, upgrades an existing lexical KB in place (`knowledge_rebuild`), rebuilds the lexical data-pack corpus with embeddings, preloads the model before replacing KB, and surfaces failures as errors/exit code 1; `doctor` gives actionable `info`/`warn` next commands; User-Agent strings use `__version__`.
- [x] **v0.6.0** PyPI/GitHub release 2026-12-23 (Release run `51178136228`, CI run `51178126720`, Pages run `51178126780`): default **Arctic v2 + Jina v2** (Jina CC BY-NC 4.0, non-commercial, credit required; GTE/BGE Apache-2.0 alternatives), v1c corpus (wiki tables → Markdown for dense retrieval, table rows excluded from FTS5), version/year self-query filter, source-conflict prompt rule, refreshed 2026-12-22 snapshot (RePoE `1.0.0.5.3`, poe2db `1.0.0C`, wiki `1.0.0c`; 210 pages → 274 documents / 2,082 chunks / 141 boss records), data pack `exile-mentor-data-0.6.0.zip` (+`.sha256`, 18,632,758 bytes), lexical-only; Holdout2 Arctic+Jina 85.42% Hit@5 · MRR 0.6562 · nDCG 0.6816, Gold 94.53% · 0.8847 · 0.8801.
- [ ] Glama v0.6.0 sync/build/release verification (manual admin step; PyPI/GitHub v0.6.0 is published) and maintainer confirmation that the container reports 13 tools + lexical 274 docs / 2,082 chunks / 141 bosses. (v0.5.0 Glama verification was likewise not completed.)
- [ ] LinkedIn beta launch after final Glama verification of the latest release (Auto-Release observed through 0.4.0), human spot-check of the answer review packet, and maintainer approval of the post

## Known data gaps

- **TR mod text**: Turkish clipboard mod lines are resolved through the bundled TR template map (`tr_mod_templates.tsv`) with the same roll-range validation as English lines. The current bundled map (aligned to RePoE `1.0.0.5.3`) has **1,701 rows / 1,626 RePoE mod ids**; the earlier 1,188/1,833 (64.8%) active class-pool percentage came from the 1.0.0.4-era harvest and has not been re-measured for this snapshot. Ambiguous harvest entries are skipped rather than guessed; residual mismatches are jewel mods, complex multi-stat families, and mods present on only one side. Unmatched lines report `no_template_match`.
- **poe2db-only uniques (18)**: present on poe2db `/tr/` but absent from RePoE's `uniques.json` (e.g. The Master's Reach, Caged Mammoth, Vow of Noama, Horns of Bynden). `get_entry` returns `external_matches` (TR/EN name, TR base type, poe2db URL) instead of pretending they exist locally; no stats are available for them locally.
- **Gem coverage**: the bundled `tr_names.tsv` has 1,337 gem names (4,459 total: 2,339 base items, 271 currencies, 1,337 gems, 512 uniques); gems absent from poe2db's gem index pages are resolved from individual `/tr/<Gem>` pages, while DNT/UNUSED/OLD placeholder gems and other legacy/unreleased entries remain uncovered on purpose. A fresh DB-level coverage percentage was not re-measured for the 1.0.0.5.3 refresh.
- **Licensing**: `tr_names.tsv` and `tr_mod_templates.tsv` derive from poe2db `/tr/` pages and `wiki_snapshot.json` from PoE2 Wiki (CC BY-NC-SA 3.0; game strings © GGG) and are kept separate from MIT code/data; see `NOTICE.md`. Refresh commands regenerate the TR files; the wiki snapshot is regenerated from the raw cache after a live `build-knowledge` run.
- **Offline knowledge snapshot / staleness**: container builds use the bundled **2026-12-22 snapshot** (210 raw wiki pages: 68 core mechanics/patch pages + 141 boss/encounter/act catalog pages + the current `Version 1.0.0c` page; 205 wiki documents + 69 glossary documents = **274 documents / 2,082 chunks**; **141 structured boss records**; RePoE alignment `1.0.0.5.3`, poe2db `1.0.0C`). The scheduled refresh workflow was exercised live on 2026-12-15 and automatically picked up RePoE `1.0.0.4`, 17 changed wiki pages, 2 new boss/encounter pages and updated TR datasets; a post-2026-12-22 new-league automation run has not happened yet. `refresh --check` compares every layer with upstream; `refresh` rebuilds from live sources; MCP tools stay offline. The Glama/release data pack ships lexical-only (`--no-embeddings`); dense hybrid retrieval is available locally / custom images with `[rag]` (`setup --with-embeddings` or `build-knowledge --offline`, default Arctic v2 embedder + Jina v2 reranker).
- **Boss data caveats**: wiki MonsterBox infoboxes can be stale vs version history (e.g. Arbiter of Ash / Xesht resistance changes) — such notes are quoted and flagged (`resistance_field_may_be_stale`), not silently trusted. Damage/resistance fields exist on only part of boss pages; preparation tips come only from explicit wiki tips tables/sections and are otherwise reported missing. 5 short prose-only stub pages are kept in the snapshot for identity/boss tables but skipped as corpus documents. Wiki API calls are paced/retried (Cloudflare 429s occurred during development).
- Rune, enchant and jewel "enhancement" lines are not linked to item mod records; unique modifier lines are not linked to unique items in RePoE's `uniques.json`.
- Multi-line mods whose text line count differs from their stat count are skipped for matching rather than guessed.
- Some community clipboard fixtures come from an older game patch than the current `1.0.0.5.3` export (reports record earlier `1.0.0.x` versions; base renames such as "Expert ..." prefixes, changed roll ranges); the parser still parses them and enrichment reports out-of-range matches as low confidence instead of hiding them.
- Official trade API returned only an HTML shell from this environment, so no price/comps tool was added.

## Later ideas (not committed)

- Official trade API comps / price snapshot tool (when a reachable endpoint or community price feed is chosen)
- Patch-aware "what changed for my build" coach
- Leveling / campaign coach
- Larger embedding model as default with quantized fallback
