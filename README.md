<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="ExileMentor MCP icon">
</p>

# ExileMentor MCP

[![ExileMentor MCP — MCP server quality and maintenance score on Glama](https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp/badges/card.svg)](https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp)

**Evidence-first, bilingual (Turkish / English) Path of Exile 2 item, boss and mechanics mentor — as an MCP server + CLI.**

Paste an item copied from the game (`Ctrl+C`), and ExileMentor explains it line by line in plain Turkish or English: it resolves the base type, matches every mod to datamined game data, attaches per-base tier, family size, roll positions and roll ranges, explains the stats with curated concept cards, and attaches cited evidence passages. Ask about a boss or encounter ("How do I beat Count Geonor?", "What are the Arbiter of Ash's resistances?") and it returns structured wiki facts (damage types, resistances/weaknesses, abilities, phases, locations, source revision) with cited strategy/mechanics passages. Built for Path of Exile 2 **1.0** (*Conquerors of Wraeclast*), with a refresh/staleness system designed for new leagues.

> Independent community project. Not affiliated with or endorsed by Grinding Gear Games. Path of Exile 2 is a trademark of Grinding Gear Games.

## Status

**v0.5.0 (2026-12-21)** - **13 MCP tools**, bilingual EN↔TR glossary (430 terms) + 68 concept cards, **4,451 Turkish entity names** and **1,691 Turkish mod/stat templates aligned to 1,616 RePoE mods** (aligned to RePoE `1.0.0.4`). The PoE2 Wiki corpus includes **boss/act/pinnacle/encounter pages** (203 raw pages in the bundled snapshot → 198 wiki documents, **135 structured boss/encounter/act records** with damage types, resistances/weaknesses, enemy types, abilities, phases, preparation tips, drops, version-history caveats and page revision citations; 267 total documents / 1,871 chunks after the 13 new concept cards), with field-level coverage/missing-data reporting, clearly-labelled derived advice and hybrid retrieval (BM25 with section-aware ranking + multilingual-E5 ONNX embeddings + LanceDB + RRF, canonical query bridge, contextual chunk headers, optional offline ONNX cross-encoder reranker, and optional Snowflake Arctic Embed v2.0 / Jina Reranker v2 models; strict version-page filtering, dense query expansion and page-diversity rerank). **One-command setup** (`exile-mentor setup` with checksum-verified data packs or local fallback), a dependency-free **local web UI** (`exile-mentor ui`), `doctor`, MCP config generation, a provenance manifest + `refresh --check`/`refresh` for new leagues, scheduled data-refresh PR automation, reproducible server eval + LLM-as-judge answer eval (`eval`, `eval-answers`; 301 answer cases / 50 calibration rows / paired stats / resumable cache / locale-tolerant deterministic token checks / optional sensitivity judges / full MCP stdio transport), open-ended retrieval gold (72 legacy holdout + 36 dev1 + 60 dev2 + 48 fresh holdout2 queries), CI matrix and release workflows. 217 tests (optional RAG tests may skip on restricted environments), all core features run offline without any API key; the stdio container runs on Glama with the data kernel and lexical corpus prebuilt (no runtime network).

| Week | Scope | Status |
| --- | --- | --- |
| 1 | RePoE 1.0 ingest → SQLite, item parser, DB-backed enrichment, `parse_item`, `get_entry`, `get_mod_pool`, `get_data_status` | done |
| 2 | Bilingual glossary/concepts, TR clipboard labels, PoE2 Wiki corpus, hybrid retrieval, `search_game_data`, `search_knowledge`, `explain_item`, `compare_items`, `manage_build_profile`, MCP resources + prompts | done |
| 2.5 | Turkish entity names (`fetch-tr-names`): base items, currencies, gems (incl. 129 individual gem pages), uniques harvested from poe2db `/tr/` pages, bundled and wired into search, lookup, base resolution and profiles | done |
| 2.6 | Turkish mod/stat templates (`fetch-tr-mods`): poe2db ModsView + implicit-card harvest, roll-range-validated alignment to RePoE mods, bundled `tr_mod_templates.tsv`, integrated into enrichment for TR clipboard lines | done |
| 3 | Evaluation harness + gold set, Docker + Streamable HTTP packaging, Glama listing + release, refresh/staleness system, boss/encounter corpus + structured data, retrieval tuning, local UI, PyPI release, CI/CD + auto-refresh automation | in progress (container + Glama + refresh + boss data + local UI + CI + PyPI releases + eval harness/answer judge + retrieval tuning + open-ended dev/holdout tuning + 301-case stdio eval + v0.5.0 release ready (13 MCP tools including Trade/Merchant/Craft + canonical query bridge + ONNX reranker + contextual chunking + Snowflake Arctic v2 / Jina v2 model options); v0.4.1 PyPI/GitHub release verified; v0.5.0 release pending; Glama auto-release verified through 0.4.0, 0.4.1 sync pending) |

See [docs/roadmap.md](docs/roadmap.md) and [docs/architecture.md](docs/architecture.md).

## MCP tools (13 tools)

| Tool | What it does |
| --- | --- |
| `explain_item` | **Primary item tool.** Bilingual line-by-line explanation of a pasted item: category labels (Ön Ek / Son Ek / Örtük …), per-base tier with in-text tier agreement, roll positions, concept cards, profile fits, unmatched reasons, and cited evidence passages. Works for English **and Turkish** clipboard items: Turkish mod lines are resolved through the bundled TR template map (e.g. `Maksimum cana +130` → `IncreasedLife8` T1/8, `Ateş Direncine %34` → `FireResist6` T3/8). Returns structured JSON plus a ready-to-read `summary_text`. |
| `get_boss_guide` | **Primary boss/encounter tool.** Structured wiki record for a boss/encounter/act (entity type, act/region, locations, damage types, resistances/weaknesses, enemy types, abilities, phases, preparation tips, drops, version-history caveats, page revision/license) plus cited evidence passages from that boss page (Encounter/Phase/Skills/Preparation sections first) and hybrid retrieval hits. Empty structured fields are reported as missing, never guessed. Works for Turkish or English output (`locale="tr"` default). |
| `generate_trade_query` | Deterministic, offline Trade/Merchant search filters from pasted item text: `mode` = `exact` (90% of current rolls as lower bounds), `upgrade` (one tier higher, minimum 1, 110% lower bounds) or `similar` (keeps T1–T3 mods, drops T4+ filler with reasons, preserves tierless implicit mods). Reports `base_type`, `item_class`, `min_item_level`, `filters` (`stat_id`, `label`, `tier`, `min_value`) and `dropped_mods`; never calls the network or invents prices/DPS/drop rates. |
| `evaluate_merchant_value` | Deterministic, offline Merchant-tab value score from pasted item text: matched explicit mods score by per-base tier (T1=25, T2=18, T3=12, T4=5, T5+=0), item-class synergy rules add at most +30, and Rare items report open prefix/suffix slots out of 3+3. Returns `score` (0–100), `verdict` (`high_value_item` / `merchant_tab_list` / `niche_craft_base` / `vendor_or_salvage`), `matched_synergies`, `open_affixes`, evidence-based `craft_hint` (Essence/Exalted Orb/Omen options without odds or cost claims), bilingual `summary_text` and notes; never estimates live prices/Divine/Exalted values. |
| `suggest_crafting_path` | Deterministic, offline crafting path from pasted item text: counts Rare open prefix/suffix slots out of 3+3, loads the base + item-level spawn pool minus current explicit mod groups, and resolves Turkish or English `target_stat` (e.g. `can`, `ateş direnci`, `hareket hızı`, `life`, `fire resistance`). When stored `mod_spawn_weights` exist it reports normal Exalted Orb chance (target weight / open prefix+suffix weight), prefix-only and suffix-only Omen chances against that side's open pool, and expected attempts (1/p); when `target_stat` is omitted it lists top T1–T2 mod families available in open slots. On a full item reports that no new mod can be added and mentions Omen of Whittling / Chaos Orb / Annulment risks. Unresolved base/item level/target/weights set `probability_available=false` with an explicit reason; never invents prices, costs or exact hidden game odds (stored RePoE weights are 0/1). |
| `compare_items` | Deterministic two-item comparison: shared mod lines paired by mod group + template with value/tier deltas, lines only in A or B, property diffs, and weapon physical DPS computed only from explicit properties (not a PoB simulation). |
| `parse_item` | Raw `Ctrl+C` item text (plain or annotated, English or Turkish labels) → structured item, resolved base, mod matches with tier/family size, roll ranges, confidence (`match_details.matched_via = "tr_template"` for Turkish lines), and explicit `unmatched_reason`. |
| `search_game_data` | One FTS5 search over base items, uniques, gems, keywords, item classes and mods. Turkish queries match directly against bundled Turkish names (`"Demir Yüzüğü"` → Iron Ring, `"Zırh Patlaması"` → Armour Explosion) and are expanded to English via the glossary + name map (`"yüzükte can"` → Life + Ring). |
| `search_knowledge` | Hybrid BM25 + dense retrieval (Reciprocal Rank Fusion) over PoE2 Wiki mechanics/patch notes, **boss/act/pinnacle/encounter pages**, and glossary documents. BM25 ranking is section-aware (Encounter/Phase/Skills/Abilities/Mechanics/Preparation boosted, Trivia/Videos/Lore downranked), question stopwords are stripped and Turkish terms expanded; dense queries use capped canonical expansion terms, version-page filtering is strict about patch/version context, and results use a page-diversity rerank. Returns cited evidence passages with licenses; degrades explicitly to `lexical_only` when dense retrieval is unavailable. |
| `get_entry` | Look up one record by id, English name or Turkish name (base item, unique, gem, keyword, item class, mod, **boss/encounter/act** via `kind="boss"`/`"encounter"` or auto fallback). Turkish lookup is suffix-tolerant (`"Yüce Küre"` → `Yüce Küresi` → Exalted Orb, `"Zırh Patlaması"` → Armour Explosion) and reports `matched_tr_name`. Returns `other_matches` / `candidates` instead of guessing. |
| `get_mod_pool` | Mods that can spawn on a base item, grouped by generation type, with per-base tiers, required level, roll ranges and stats. Filters: `item_level`, `generation_type`, `contains`, `max_tier`. |
| `manage_build_profile` | Local build profiles (class, ascendancy, level, main skill, priorities, tags). Priorities accept Turkish or English (`"Can"` → `life`, `"ateş direnci"` → `fire_resistance`); profiles feed profile-aware notes in `explain_item` / `compare_items`. |
| `get_data_status` | Dataset version, fetch/build timestamps, row counts, knowledge-corpus status (including boss counts/mode), interpretation notes, and a **freshness** summary of all static layers (local consistency + last saved online check). |

Plus MCP **resources** (`exile-mentor://data/status`, `exile-mentor://glossary/tr-en`, `exile-mentor://knowledge/sources`) and **prompts** (`item-coach`, `compare-two-items`, `mechanic-tutor`, `boss-coach`). The server instructions and prompts explicitly tell the client LLM to call `get_boss_guide`/`search_knowledge` for boss questions, cite evidence, and say when data is missing instead of inventing mechanics.

All data tools are annotated read-only and return structured JSON. Tiers follow in-game advanced item descriptions: within a mod group, **tier 1 is the highest required level spawnable on that base** (annotated tiers agreed with the data kernel 4/4 on the test belt and 7/7 on the test body armour).

Example (`explain-item` CLI, real 1.0 data snapshot `1.0.0.4`, Turkish output):

```
**Doom Loop (Gold Ring)** — Rare Rings · Eşya Seviyesi 80
Base: Gold Ring (Rings) · drop level 40
- [Örtük (Implicit)] 12% increased Rarity of Items found → RingImplicitItemFoundRarityIncrease1 · req level 50
    "Artırılmış Nadirlik" düşen eşyaların Normal yerine Büyülü, Nadir veya Eşsiz gelme şansını yükseltir; ...
- [Açık Değiştirici (Explicit)] +130 to maximum Life → IncreasedLife8 "Virile" · T1/8 (bu base'deki en iyi tier)
    Can havuzundur; 0'a düştüğünde karakterin ölür. ...
- [Açık Değiştirici (Explicit)] +34% to Fire Resistance → FireResist6 "of the Volcano" · T3/8
    Vuruşlardan ve yakma etkilerinden alınan ateş hasarını azaltır.
...
Eşleşen mod satırı: 6/6. Bilgi korpusu kanıtları eklendi.
```

## Quick start (v0.5.0)

Requirements: **Python 3.11+** (3.10 is EOL) and network access only for the first data setup.

### Non-technical: local web UI

```powershell
pipx install exile-mentor-mcp    # or: pip install --user exile-mentor-mcp
exile-mentor setup               # verified data pack, or local RePoE/wiki build fallback
exile-mentor ui                  # opens http://127.0.0.1:8766/
exile-mentor doctor              # one-screen health check with fix hints
```

`setup` first looks for a checksum-verified GitHub Release data pack (game kernel + lexical knowledge corpus). If none is available it downloads RePoE JSON and builds the kernel/corpus locally from the bundled wiki snapshot. The local UI is dependency-free, binds to localhost and never sends your item text to a model or network service.

### MCP client

```powershell
exile-mentor mcp-config          # copy/paste JSON for Claude Desktop, Cursor, etc.
```

The server itself does not contain an LLM: deterministic facts, structured boss records, citations and localized summaries come from ExileMentor; the MCP client's model writes the conversational answer. See [Connect an MCP client](#connect-an-mcp-client) below.

### Glama Try in Browser (temporary demo)

Try the released container from the Glama listing. This opens a **temporary MCP Inspector sandbox** (debug UI, raw tool JSON) and expires automatically; it is not a chatbot and does not provide a permanent hosted endpoint. Natural-language answers require connecting the server to an MCP client. Hosted deployment on Glama requires a workspace subscription.

### Development

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows
pip install -e ".[dev]"
exile-mentor setup --build-only
ruff check src tests
pytest -q
```

The optional `rag` extra installs the dense-retrieval stack (`lancedb`, `onnxruntime`, `tokenizers`, `numpy`, `pyarrow`) and the offline ONNX cross-encoder reranker. Core/UI work without it in explicitly-degraded `lexical_only` mode. On Windows machines with Application Control policies that block a native DLL, tests skip the optional hybrid cases and `doctor` reports the missing module. Wiki chunks are indexed in FTS5 and embedded with a contextual `[Page: {title} / {Türkçe kavram} | Section: {section}]` header while the raw quoted `text` stays unchanged; final ranking keeps at most one glossary document (`glossary_cap=1`) and applies a `0.80` multiplier to the broad EN-TR terminology list so detailed Wiki mechanics passages keep their slots. The reranker re-scores the top 25 RRF candidates with a weighted final score (`0.75 * rerank_score + 0.25 * min-max normalized RRF score`) and appends canonical bridge terms to Turkish/mixed reranker queries. It defaults to quantized `bge-reranker-v2-m3` (override with `EXILE_MENTOR_RERANKER_MODEL=gte-multilingual-reranker-base`, `jina-reranker-v2-base-multilingual` or `bge-reranker-v2-m3`; note that Jina Reranker v2 is CC BY-NC 4.0, non-commercial only) and is cached under `<data-dir>/models/` via `build-knowledge --with-reranker` (or automatically on the first explicit `load_reranker` call). If the model or dependencies are missing, search keeps the RRF order and reports a degraded rerank note.

Local data (raw downloads, SQLite databases, vectors, embedding model, profiles) stays in the local data directory:

- override with `--data-dir <path>` or `EXILE_MENTOR_DATA_DIR`
- default is the OS user-data directory (`%LOCALAPPDATA%\exile-mentor` on Windows)

### Accuracy & evaluation

The repository includes a reproducible evaluation harness (`exile-mentor eval`)
with curated gold sets in `evals/gold/`, a methodology in
[docs/evaluation.md](docs/evaluation.md), and measured reports in
[docs/experiments/](docs/experiments/). It reports item fact accuracy, boss
structured-field accuracy/F1, retrieval HitRate/MRR/nDCG, abstention behaviour,
citation/grounding checks and Turkish localization consistency with
Wilson/bootstrap confidence intervals. The harness measures server outputs
(facts, citations, retrieval), not an arbitrary MCP client's final prose; the
limitations and expansion plan are documented in `docs/evaluation.md`.

**Current baseline** (v0.5.0, 2026-12-21; answer eval remains
the v0.4.1 301-case run):

- **Server facts/abstention:** item fact accuracy **100%** (26 cases), boss field
  exact match **100%** (55 records × 4 fields, value F1 1.000), abstention **15/15**,
  grounding/citation checks **100%** (1,328/1,328 lexical), Turkish localization
  checks **100%** (55 bosses × 9).
- **Retrieval (201 default queries = 99 curated + 30 template + 72 legacy
  open-ended; separate dev1 36, dev2 60 and fresh holdout2 48 splits):** v0.4.2
  phase-2 improvements (strict version-topic filter, no reverse glossary
  pollution, dense query expansion, 68 concept cards / 430 glossary terms) raised
  fresh holdout2 lexical **Hit@5 66.7%→77.1% / nDCG 0.448→0.552 / graded
  0.468→0.551** and hybrid **58.3%→72.9% / 0.393→0.547 / 0.413→0.572**; legacy
  72-query open-ended rose lexical **59.7%→77.8%** and hybrid **68.1%→79.2%**
  Hit@5. Curated lexical stays **Hit@5 100% / MRR 1.000 / nDCG 0.972**, hybrid
  curated nDCG 0.970, template 100% / 1.000; citation integrity 100% in both
  modes (998/998 and 1005/1005). Dev splits reach 100% Hit@5 after tuning, so
  they are overfit references, not production accuracy.
- **v0.5.0 reranker/model measurements (temporary offline build, 1,923 chunks):**
  Holdout2 (48 queries) Hit@5 / MRR / nDCG: lexical-only **0.7292 / 0.5215 /
  0.5427**; E5-small + GTE reranker **0.7917 / 0.6222 / 0.6393**; Snowflake
  Arctic v2 + Jina v2 **0.8542 / 0.6517 / 0.6815**. Gold Retrieval (201 queries):
  lexical-only **0.8955 / 0.8558 / 0.8429**; E5-small + GTE **0.9502 / 0.8727 /
  0.8690**; Arctic v2 + Jina v2 **0.9453 / 0.8784 / 0.8766**. Reranker is
  optional; when unavailable, search keeps RRF ordering with a degraded note.
  Jina Reranker v2 is CC BY-NC 4.0 (non-commercial use only).
- **Answer-level LLM-as-judge (v0.4.1; not re-run in v0.5.0; 301 cases × 2 cheap
  student models = 602 answers, real MCP stdio transport, 2 primary judges +
  MiniMax sensitivity judge, 50 calibration rows, 0 errors, reported cost $0):**
  primary consensus pass **95.7%** (288/301) for `deepseek-v4.1-flash` and
  **87.7%** (264/301) for `qwen3.8-flash`; paired difference **+8.0 pp** (95% CI
  +3.6 to +12.6 pp; exact McNemar **p=0.000717**); all failures were strict
  context-only groundedness overreach (limitation/language 100%); judge
  calibration exact 46/50, 46/50, 47/50; primary grounded agreement 94.85%
  (κ 0.525); MiniMax sensitivity agreement 93.0% (κ 0.414), strict all-3-judges
  pass 95.7% / 84.7%. Deterministic locale-tolerant token checks flagged
  unmatched numbers/IDs in 13/301 DeepSeek and 21/301 Qwen answers (including
  one wrong base-ID path each).
- **Composite server eval score:** **94.96% lexical / 95.18% hybrid**
  (project-defined weights; all-query nDCG 0.856/0.862 includes the legacy
  open-ended slice; retrieval component 85.6%/86.2%; curated/template slices
  remain near ceiling).

These are reproducible baseline numbers, not an external benchmark: there is still
no human adjudicator; fresh open-ended retrieval is improved but still weak in
absolute terms (73–77% Hit@5; Turkish scenario 50% hybrid) and its labels are
provisional; hybrid is not consistently better than lexical on fresh queries
(72.9% vs 77.1%); dev→fresh gap shows alias tuning overfits wording; individual
answer-level CIs are still ~4.7–7.5 pp wide at n=301; judges are LLM models
(calibrated but fallible and model-sensitive); and deterministic token checks are
heuristics rather than semantic truth. The v0.4.1 301-case run used 3 judges
(Hy4 remains supported) and reused successful cached responses after an
interrupted four-judge attempt hit OpenCode Go's usage limit. See
[`docs/evaluation.md`](docs/evaluation.md),
[`docs/experiments/2026-12-17-open-ended-phase2.md`](docs/experiments/2026-12-17-open-ended-phase2.md),
[`docs/experiments/2026-12-17-baseline.md`](docs/experiments/2026-12-17-baseline.md),
[`docs/experiments/2026-12-17-hybrid-retrieval.md`](docs/experiments/2026-12-17-hybrid-retrieval.md)
and [`docs/experiments/2026-12-15-answer-eval.md`](docs/experiments/2026-12-15-answer-eval.md)
before citing them.

### Manual data builds (advanced)

```powershell
exile-mentor fetch-data        # RePoE JSON files + manifest (version, SHA-256, timestamps)
exile-mentor build-db          # SQLite game-data kernel (~16 s, ~182 MB; indexes bundled TR names too)
exile-mentor build-knowledge   # PoE2 Wiki pages + glossary -> chunks, FTS5, embeddings, LanceDB
exile-mentor data-pack --out dist --version 0.4.1   # release-ready zip + sha256
```

The Turkish datasets ship bundled: `knowledge/data/tr_names.tsv` (4,451 entity names) and `knowledge/data/tr_mod_templates.tsv` (1,691 mod/stat templates for 1,616 RePoE mods). To refresh them from poe2db's Turkish pages (cached under `raw/poedb/`):

```powershell
exile-mentor fetch-tr-names --refresh --out src/exile_mentor/knowledge/data/tr_names.tsv
exile-mentor fetch-tr-mods  --refresh --out src/exile_mentor/knowledge/data/tr_mod_templates.tsv
```

`build-knowledge` fetches 68 curated PoE2 Wiki mechanics/patch pages **plus the live boss/act/pinnacle/encounter catalog** (MediaWiki categories + Cargo `versions` discovery, currently 135 boss/encounter/act pages and the latest `Version X` page; 203 raw pages in the bundled snapshot), adds 69 bilingual glossary/concept documents (68 concept cards + terminology list), extracts structured boss records, chunks everything (198 wiki documents + 69 glossary documents = 267 documents / 1,871 chunks), and builds the vector index. The default embedding model is `multilingual-e5-small` (quantized ONNX, 118 MB, 384 dims) downloaded once from Hugging Face into the data directory; set `EXILE_MENTOR_EMBEDDING_MODEL=multilingual-e5-base` or `-large` for higher quality (278 MB / 562 MB). For offline or container builds, `build-knowledge --no-embeddings --offline` (or `--offline` with embeddings) builds the corpus and boss tables from the bundled `knowledge/data/wiki_snapshot.json` instead of calling the wiki API.

### Refresh & staleness (new league readiness)

Nothing about the game is assumed to stay constant across leagues. A provenance manifest (`knowledge/data/sources_manifest.json`) records what each bundled layer was built from (RePoE version, poe2db release, upstream glossary hash, file hashes, wiki page revisions/catalog/game version), and `get_data_status` always reports a local freshness summary. Check and refresh explicitly:

```powershell
exile-mentor refresh --check          # compare every layer with upstream (RePoE, poe2db, glossary, PoE2 Wiki/Cargo)
exile-mentor refresh --check --json   # machine-readable report (use --fail-on-stale in CI)
exile-mentor refresh                  # fetch/rebuild stale layers + provenance manifest + freshness cache
exile-mentor refresh --no-embeddings  # refresh without the optional dense RAG stack (lexical-only corpus)
exile-mentor refresh --offline        # rebuild derived DB/KB from local cache/bundled snapshot, no network
```

Layers checked: `repoe_kernel` (upstream version vs manifest/DB), `tr_entity_names` and `tr_mod_templates` (poe2db `/tr/` release version/league + RePoE alignment + missing mod ids), `glossary` (upstream `sozluk.tsv` hash vs bundled additions), `concept_cards` (curated cards flagged `needs_review` when the RePoE release changes), `wiki_catalog` (core/category catalog, new boss pages, Cargo latest game version), `wiki_snapshot` (per-page revision ids vs live wiki), `knowledge_corpus` (KB vs snapshot/glossary/boss tables) and `boss_data` (boss page revisions/new bosses). Statuses are `fresh`, `stale`, `missing`, `needs_review` or `unknown` (upstream not checked offline). `refresh` updates the bundled files in the writable package by default; `--no-bundled-update` writes them under `<data-dir>/bundle` instead. Wiki API calls use retry/backoff and pacing for Cloudflare 429s; the container still builds offline from the bundled snapshot.

### Try it from the CLI

```powershell
exile-mentor parse-item tests/fixtures/items/rare_ring_plain_en.txt
exile-mentor explain-item tests/fixtures/items/rare_ring_plain_en.txt --locale tr
exile-mentor explain-item tests/fixtures/items/rare_ring_plain_tr.txt --locale tr --no-evidence
exile-mentor explain-item tests/fixtures/items/rare_ring_plain_en.txt --locale en --json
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

Run the server manually with `exile-mentor mcp` (stdio). Streamable HTTP transport is also available (`exile-mentor mcp --transport streamable-http --port 8765`).

### Docker & Glama

Listed on Glama: <https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp> — claimed; Auto-Releases `0.2.2`, `0.3.0` and `0.4.0` have been observed there; v0.4.1 is released on PyPI/GitHub and Glama sync/verification is pending (maintainer file: [glama.json](glama.json); build spec and release runbook: [docs/glama.md](docs/glama.md)). Discovery score 92%; TDQS 4.6/5 across 10/10 tools graded A.

```powershell
docker build -t exile-mentor-mcp .
docker run --rm -i exile-mentor-mcp          # stdio MCP server; Glama adds the HTTP gateway
```

The image prebuilds the RePoE data kernel and a lexical (FTS5) knowledge corpus from the bundled PoE2 Wiki snapshot (`--offline`) at build time, so all 10 tools, 3 resources and 4 prompts work inside the container without network access or API keys. The v0.2.1 container release was built and introspected successfully from commit `43b67db` (254 documents / 1,855 chunks / 135 structured boss records, RePoE `1.0.0.4`); in Glama's sandbox (Try in Browser) the earlier v0.1.3 container was verified with 10 tools, 3 resources, 4 prompts; `get_data_status` returned `ready=true`, data `1.0.0.3.3`, knowledge `lexical_only` (252 documents, 1,841 chunks, 133 structured boss records); `get_boss_guide("Jamanra, the Abomination", locale="tr")` returned the Turkish-localized summary (akt bossu, 2. Perde, yıldırım/fiziksel, soğuk -%30 zayıflık, eksik alanlar) plus cited wiki evidence with revision ids. PyPI/GitHub **v0.4.1** was published on 2026-12-17 with dev-tuned open-ended retrieval, 301-case stdio answer eval, 50 calibration rows and the `tokenizers<1.0` RAG pin; the release data pack was rebuilt from live RePoE `1.0.0.5.2` (254 docs / 1,858 chunks / 135 bosses). Glama Auto-Release is enabled with the pinned commit cleared; the public listing showed Auto-Release `0.4.0` at the time of the v0.4.1 check, so run Admin → Sync Server and verify v0.4.1's build test/Try in Browser (steps in [docs/glama.md](docs/glama.md)). The working tree also prepares **v0.5.0** (release pending on PyPI/GitHub/Glama). Structured API keys and source-language wiki passages stay English for citation; client LLMs translate them using the server instructions/prompts.

Hosted deployment ("Deploy" on the public page) links to Glama's workspace subscription settings; publishing the Glama release and the sandbox inspector do not require a paid plan.

## Repository layout

```
src/exile_mentor/
  config.py              data directory resolution (game DB, knowledge DB, vectors, models, profiles)
  textnorm.py            PoE markup + template normalisation
  explain.py             deterministic bilingual item explanations + cited evidence
  compare.py             deterministic two-item comparison
  profiles.py            local build profiles
  cli.py                 setup, doctor, ui, mcp-config, eval, eval-answers, data-pack, info, fetch-data, build-db, build-knowledge, refresh, fetch-tr-*, parse-item, explain-item, mcp
  eval.py                reproducible server-side evaluation harness (items/bosses/retrieval/abstention/contracts)
  eval_answers.py        LLM-as-judge answer-level evaluation (OpenCode cheap student/judge models, calibration, kappa)
  install.py             data-pack download/verify/extract + local build fallback + data-pack export
  doctor.py              first-run health checks and actionable fix hints
  ui.py                  dependency-free localhost web UI (item + boss, offline)
  refresh.py             staleness checks + refresh orchestration (RePoE, poe2db, glossary, wiki, KB, boss data)
  data/
    fetch.py             RePoE fetch + manifest
    schema.py            SQLite schema v2 (game data + entity FTS index)
    build.py             deterministic ingest
    queries.py           entries, mod pools, per-base tiers, status
    search.py            unified entity search + Turkish query expansion
  parser/
    item_text.py         clipboard parser (plain + annotated, EN/TR labels)
    locales.py           locale label tables (EN verified, TR from official strings + community glossary)
    enrich.py            base resolution + mod matching + confidence + unmatched reasons
  knowledge/
    glossary.py          EN<->TR glossary + concept cards + suffix-tolerant matching
    corpus.py            PoE2 Wiki fetch/snapshot, wikitext cleaner, chunker, FTS5 + boss extraction hook, vector build
    wiki_catalog.py      core wiki pages + category/Cargo discovery (bosses, encounters, version), MediaWiki retry helper
    bosses.py            MonsterBox/skills/tips/version-history extraction, boss lookup + boss guide
    provenance.py        sources manifest builder (hashes, counts, wiki revisions, poe2db/glossary baselines)
    embedder.py          ONNX E5 embedder with model download + manifest
    vector_store.py      LanceDB wrapper
    retrieval.py         BM25 (section-aware) + dense + RRF hybrid retrieval with explicit degradation
    tr_names.py          poe2db /tr/ harvest, slug alignment, TR name lookup + query matching
    tr_mods.py           poe2db ModsView + implicit harvest, roll-range alignment to RePoE mods, TR template lookup
    data/                tr_en_glossary.tsv, concepts.yaml, tr_names.tsv, tr_mod_templates.tsv, wiki_snapshot.json, sources_manifest.json (bundled, attributed; see NOTICE.md)
  mcp_server/
    server.py            MCPServer (MCP SDK v2): 13 tools, 3 resources, 4 prompts
tests/                   185 tests + real clipboard fixtures (EN annotated/plain, TR)
evals/gold/              evaluation gold sets (items, bosses, retrieval, abstention)
evals/results/           generated evaluation JSON baselines
docs/                    architecture, roadmap, glama runbook
.github/                 CI matrix, PyPI release, scheduled data refresh, Dependabot, issue/PR templates
CHANGELOG.md             release notes
SECURITY.md              private vulnerability reporting and scope
CONTRIBUTING.md          development/data/licensing rules
```

## Data sources and licensing

| Source | Used for | License / terms |
| --- | --- | --- |
| [RePoE fork for PoE 2](https://github.com/repoe-fork/poe2) | base items, mods, spawn pools, gems, uniques, keywords (`1.0.0.4`) | datamined GGG game data, attributed |
| [PoE2 Wiki](https://www.poe2wiki.net/) | mechanics + `Version 1.0.0` patch notes + **boss/act/pinnacle/encounter pages** (68 mechanics pages + 135 boss/encounter/act catalog pages; 203 raw snapshot pages → 198 corpus documents) and structured boss/encounter/act records extracted from wikitext (`MonsterBox`, skill/ability tables, preparation tips, version history notes); `Version history` caveats are surfaced beside infobox values | CC BY-NC-SA 3.0 (wiki content), attributed, separate tier, non-commercial |
| [poe2db.tw](https://poe2db.tw/tr/) `/tr/` pages | Turkish names for base items (2,339), currencies (271), gems (1,332) and uniques (509, with Turkish base types) — 4,451 rows; 1,691 Turkish mod/stat templates aligned to 1,616 RePoE mods (ModsView payloads + implicit cards) | CC BY-NC-SA 3.0, attributed, separate data files; game strings © GGG. See [NOTICE.md](NOTICE.md). |
| [poe2-turkce-yama](https://github.com/EsintisiYeter/poe2-turkce-yama) `sozluk.tsv` | base EN→TR terminology (351 base terms) | MIT |
| ExileMentor concept cards & additions | 55 bilingual concept cards + 76 added terms/class/boss-vocabulary/colloquial labels (**427 terms total**) | MIT |
| [Xenova/multilingual-e5-*](https://huggingface.co/Xenova/multilingual-e5-small) | local ONNX embeddings downloaded at build time | MIT (model) / Apache-2.0 (ONNX export) |
| [Snowflake/snowflake-arctic-embed-m-v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v2.0) | optional 768-dim quantized ONNX embedding model (`EXILE_MENTOR_EMBEDDING_MODEL=snowflake-arctic-embed-m-v2.0`) | Apache-2.0 |
| [jinaai/jina-reranker-v2-base-multilingual](https://huggingface.co/jinaai/jina-reranker-v2-base-multilingual) | optional quantized ONNX cross-encoder reranker (`EXILE_MENTOR_RERANKER_MODEL=jina-reranker-v2-base-multilingual`) | **CC BY-NC 4.0 (non-commercial use only)** |

Game data and item names remain the intellectual property of Grinding Gear Games. This project is free and non-commercial and never reads game memory, automates input or asks for login tokens.

### Known limits (honest)

- **Turkish names coverage** (bundled `tr_names.tsv`, 4,451 rows mapped to RePoE entities by href slug): base items 4,125/5,500 named base rows, gems 1,416/1,492 (94.9%), uniques 498/517. Remaining gaps: 74 DNT/UNUSED/OLD placeholder gems (skipped on purpose), other legacy/unreleased entries, quest/hidden items, and 18 poe2db uniques absent from RePoE's `uniques.json` (e.g. "Üstadın Eli" / The Master's Reach, "Caged Mammoth", "Vow of Noama"). For those 18, `get_entry` returns `found=false` plus `external_matches` with the English name, Turkish name, Turkish base type and a poe2db page URL (external reference only, no stats), while `expand_query` still translates the Turkish name for wiki/search queries.
- **Turkish mod/stat templates coverage** (bundled `tr_mod_templates.tsv`, 1,691 rows / 1,616 RePoE mod ids, 54 unresolved duplicate-template conflicts kept first-seen): 1,188 of 1,833 active class-pool mods (64.8%) in the harvested class pages are mapped, plus implicit/corrupted/desecrated/flask/jewel mods. Harvested entries with 916 ambiguous normal + 399 unmatched entries are skipped rather than guessed. Main residual gaps: jewel mods where RePoE `1.0.0.4` stat ranges differ from current poe2db values, some complex multi-stat families, and mods that exist on poe2db but not in RePoE (or vice versa). Unmatched Turkish lines now report `no_template_match` honestly. English clipboard items remain the most complete path.
- poe2db `/tr/` pages are read-only public wiki pages (`robots.txt` allows them; `/marked` and history paths are never requested); HTML is cached under `raw/poedb/` and only derived names/templates are bundled, with attribution and CC BY-NC-SA 3.0 terms — see [NOTICE.md](NOTICE.md) (these two data files are not MIT).
- Rune, enchant, unique-modifier and jewel-enhancement lines are not linked to item mod records in RePoE; they are parsed and flagged with a reason.
- **Boss/encounter data limits**: structured fields are extracted deterministically from current wiki wikitext — damage types are present on ~1/3 of boss pages, resistances on ~half, and wiki infoboxes can lag behind patch notes (e.g. Arbiter of Ash / Xesht version-history resistance changes are detected and surfaced as caveats rather than silently trusted). "Recommended preparation" is only filled from explicit wiki tips tables (`Useful tips` on trial pages / tips sections); otherwise it is reported missing and the answer must lean on cited mechanics/encounter passages. Structured boss data covers 135 boss/encounter/act records; 5 short prose-only stubs are kept in the snapshot for identity but skipped as corpus documents.
- **Staleness & hosted container**: freshness is verified by `exile-mentor refresh --check` (online) and recorded in `freshness.json`; MCP tools stay offline and read the built databases/snapshot. The Glama container ships the lexical-only corpus (`--no-embeddings`); dense hybrid retrieval (`[rag]` extra: ONNX E5 + LanceDB) is available locally/with a custom image but adds image size and build CPU time. Wiki API calls are paced/retried for Cloudflare 429s. Scheduled GitHub Actions check/refresh automation is included and was verified live on 2026-12-15 (detected RePoE `1.0.0.4`, 17 changed and 2 new wiki pages, refreshed TR datasets, rebuilt 254 documents / 1,855 chunks / 135 boss records with no manual edits); new-league data quality still benefits from a maintainer glance at the generated PR.
- **First-run data**: PyPI wheels intentionally do not contain the ~182 MB game-data kernel. `exile-mentor setup` downloads a checksum-verified data pack or builds locally; first run therefore needs network and may take a little while. The local UI binds to `127.0.0.1` only and has no authentication — do not expose it to the internet without an auth/reverse proxy.
- **Boss guide scope**: 135 structured records with field-level coverage; missing damage/resistance/preparation fields are explicit. Derived advice is labelled and is not wiki copy. It is not a complete strategy guide and does not simulate your character.
- Profile notes are keyword/concept matches, not DPS/EHP simulation. Use Path of Building for full calculations.
- Default embedding model is the small quantized E5 (fast, 118 MB); switch via `EXILE_MENTOR_EMBEDDING_MODEL` (e.g. `multilingual-e5-base`/`-large` or `snowflake-arctic-embed-m-v2.0`) for higher retrieval quality.

## License

Code is **MIT** — see [LICENSE](LICENSE). Bundled game/wiki-derived data has its own
licenses: PoE2 Wiki + poe2db Turkish datasets are **CC BY-NC-SA 3.0** (non-commercial,
attributed; see [NOTICE.md](NOTICE.md)). Independent community project, not affiliated
with or endorsed by Grinding Gear Games.

## Automation & releases

- CI: `.github/workflows/ci.yml` (Python 3.11–3.13, RAG-extra job, wheel/data verification)
- PyPI: `.github/workflows/release.yml` on `v*` tags via Trusted Publishing. The
  one-time pending-publisher steps, tag procedure and post-release checks are in
  [docs/release.md](docs/release.md) (project `exile-mentor-mcp`, repo
  `alikula37/exile-mentor-mcp`, workflow `release.yml`, environment `pypi`).
- Data freshness: `.github/workflows/data-refresh.yml` checks all layers daily, refreshes
  stale data, validates it, opens an auto-refresh PR and enables auto-merge after the
  required CI checks pass. The repo has auto-merge + `main` branch protection configured;
  adding an `AUTOMATION_PAT` secret makes PR-triggered CI/auto-merge reliable when using
  `GITHUB_TOKEN` alone. The workflow was verified live on 2026-12-15 (auto-refresh PR #4
  created and merged automatically).
- Glama releases remain a short manual step because Glama currently has no public release
  API; the runbook is in [docs/glama.md](docs/glama.md).
