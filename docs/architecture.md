# Architecture

## Goal

ExileMentor is an MCP-native "item and mechanics mentor" for Path of Exile 2:

1. **Deterministic facts first** — parse clipboard text, match mods against datamined game data, compute tiers and ranges without an LLM.
2. **Evidence for every claim** — each explanation line references a data record (mod id, base item id, glossary concept, knowledge chunk, data version).
3. **Bilingual by design** — Turkish and English input, Turkish or English output; TR↔EN terminology, query expansion and cross-lingual embeddings.
4. **Explicit unknowns** — when data is missing, stale or out of scope, say so (`get_data_status`, `unmatched_reason`, `retrieval.mode`, `dense_error`).

## High-level flow

```mermaid
flowchart LR
  subgraph Offline["Offline builds (repeatable)"]
    R[RePoE fork JSON<br/>1.0.0.5.3] --> F[fetch + manifest]
    F --> I[game DB ingest<br/>+ entity FTS]
    W[PoE2 Wiki API<br/>CC BY-NC-SA tier] --> C[knowledge build<br/>clean + chunk]
    G[glossary + concept cards<br/>MIT, bundled] --> C
    C --> K[knowledge.sqlite<br/>chunks + FTS5]
    C --> M2[optional [rag]: E5/Arctic ONNX<br/>downloaded once] --> E2[embeddings] --> L[(LanceDB<br/>vectors)]
  end
  subgraph Runtime["Runtime (local, no LLM key needed)"]
    T[Ctrl+C item text<br/>EN or TR] --> P[parse_item_text]
    P --> N[enrich_item]
    I --> Q[queries / entity search]
    Q --> N
    N --> X[explain_item / generate_trade_query / evaluate_merchant_value / suggest_crafting_path / compare_items]
    G --> X
    K --> H[hybrid retrieval<br/>BM25 + dense + RRF]
    L --> H
    H --> X
    I --> M[MCP server<br/>13 tools · 3 resources · 4 prompts]
    Q --> M
    H --> M
    X --> M
  end
  M --> LLM[Any MCP client / LLM]
```

## Layers

| Layer | Module | Responsibility |
| --- | --- | --- |
| Config | `exile_mentor.config` | data directory resolution + paths (game DB, KB, vectors, models, profiles) |
| Setup/install | `exile_mentor.install` | GitHub data-pack discovery/download/checksum/extract, local build fallback, `setup --with-embeddings` hybrid upgrade (RAG extra check, model preload, knowledge rebuild), release data-pack export |
| Doctor | `exile_mentor.doctor` | Python/data/RAG/freshness checks with actionable fix hints (missing `[rag]`, lexical-only corpus or embedding-model mismatch) |
| Local UI | `exile_mentor.ui` | dependency-free threaded HTTP server + localhost web interface for items/bosses |
| Text normalisation | `exile_mentor.textnorm` | `[Key|Display]` markup stripping, `#` template normalisation |
| Fetch | `exile_mentor.data.fetch` | download RePoE JSON files, record version + SHA-256 manifest, reuse unchanged files |
| Store | `exile_mentor.data.schema`, `build` | SQLite schema v2, deterministic atomic ingest, unified entity FTS index |
| Query | `exile_mentor.data.queries` | entry lookup, mod pool, per-base tiers, data status (read-only connection) |
| Entity search | `exile_mentor.data.search` | FTS5 over 27.5k entities + Turkish→English glossary expansion + title boosts |
| Parser | `exile_mentor.parser.item_text`, `locales` | clipboard text → `ParsedItem` (plain + annotated, EN/TR labels, auto locale detection) |
| Enrichment | `exile_mentor.parser.enrich` | base resolution (incl. glossary translation), template + roll matching, tiers, confidence, unmatched reasons |
| Glossary | `exile_mentor.knowledge.glossary` | bundled EN↔TR terms (430) + concept cards (68), Turkish-aware folding, suffix-tolerant matching, query expansion |
| TR entity names | `exile_mentor.knowledge.tr_names` | bundled poe2db `/tr/` names (base items, currencies, gems, uniques), slug alignment, suffix-tolerant TR lookup/query matching, individual gem-page fallback, harvest + TSV writer |
| TR mod templates | `exile_mentor.knowledge.tr_mods` | poe2db ModsView + implicit-card harvest, roll-range-validated alignment to RePoE mod ids, bundled TR template lookup used by enrichment |
| Wiki catalog | `exile_mentor.knowledge.wiki_catalog` | core mechanics/patch page list + category discovery (pinnacle/trial/act/encounter bosses, encounters), Cargo `versions` latest-game-version probe, MediaWiki retry/backoff helper |
| Bosses | `exile_mentor.knowledge.bosses` | deterministic `MonsterBox`/skills/tips/drops/version-history extraction into structured records, `bosses`/`bosses_fts` insertion helpers, lookup + cited boss guide |
| Provenance | `exile_mentor.knowledge.provenance` | `sources_manifest.json` builder/loader: hashes, counts, RePoE/poe2db/glossary baselines, wiki revisions/catalog/game version |
| Refresh | `exile_mentor.refresh` | online/local staleness probes per layer, freshness cache, glossary merge/refresh, TR re-harvest orchestration, wiki snapshot refresh, KB rebuild, full `refresh_all` |
| Corpus | `exile_mentor.knowledge.corpus` | PoE2 Wiki fetch/snapshot, wikitext cleaner, chunker, glossary documents, boss extraction hook, `knowledge.sqlite` (v2 with boss tables) + vector build |
| Embeddings | `exile_mentor.knowledge.embedder` | model registry + download, ONNX E5 / Snowflake Arctic v2 embedders (model-specific query/passage prefixes and pooling) |
| Reranker | `exile_mentor.knowledge.reranker` | optional quantized ONNX cross-encoder reranker (`jina-reranker-v2-base-multilingual` default, CC BY-NC 4.0; `gte-multilingual-reranker-base` and `bge-reranker-v2-m3` Apache-2.0 alternatives), model cache + explicit RRF fallback |
| Vector store | `exile_mentor.knowledge.vector_store` | LanceDB table wrapper (cosine search, source filter) |
| Retrieval | `exile_mentor.knowledge.retrieval` | BM25 (section-aware boost/penalty) + dense (canonical bridge + capped glossary/concept expansion) + RRF + optional reranker; strict version-page filter, page-diversity rerank, glossary cap/terminology weighting and explicit lexical-only degradation |
| Explanations | `exile_mentor.explain` | deterministic TR/EN line-by-line explanations, tier/roll/category labels, concept cards, profiles, focused evidence |
| Comparison | `exile_mentor.compare` | shared mod pairing, value/tier deltas, property diffs, explicit weapon-DPS formula |
| Trade & crafting | `exile_mentor.trade`, `exile_mentor.craft` | deterministic offline trade query filters, Merchant-tab value score, and crafting-path/target odds from parsed item rolls + spawn pool/weights |
| Profiles | `exile_mentor.profiles` | local JSON build profiles, TR/EN priority normalisation |
| MCP | `exile_mentor.mcp_server.server` | `MCPServer` (MCP Python SDK v2): 13 tools, 3 resources, 4 prompts |
| CLI | `exile_mentor.cli` | `setup`, `doctor`, `ui`, `mcp-config`, `eval` (incl. open-ended/graded retrieval), `eval-answers` (`--cache`, `--transport stdio`, sensitivity judges), `data-pack`, `info`, `fetch-data`, `build-db`, `build-knowledge`, `refresh`, `fetch-tr-names`, `fetch-tr-mods`, `parse-item`, `explain-item`, `mcp` |
| Evaluation | `exile_mentor.eval` | server-output gold-set runner for item facts, boss fields, lexical/hybrid retrieval (HitRate/MRR/nDCG), abstention, grounding/citation and Turkish localization checks; JSON/Markdown reports with Wilson/bootstrap intervals |
| Answer evaluation | `exile_mentor.eval_answers` | LLM-as-judge harness via OpenCode CLI (301 curated cases, 50-row judge calibration, cheap student models, primary consensus + optional sensitivity judge(s), paired bootstrap/McNemar, completed-only error analysis, resumable JSONL cache, locale-tolerant deterministic numeric/citation-token checks, direct or real MCP stdio tool transport, JSON/Markdown reports) |

## Game-data kernel (SQLite schema v2)

| Table | Contents |
| --- | --- |
| `meta` | schema version, data source, data version, fetch/build timestamps |
| `item_classes` | RePoE item classes (id, display name, category) |
| `base_items` | base items: name, class, drop level, tags, implicits (mod ids), properties, requirements |
| `mods` | mod records: affix name, type/group, domain, generation type, required level, markup text |
| `mod_stats` | per-mod stat ids with min/max values (raw RePoE units) |
| `mod_spawn_weights` | spawn weight per tag |
| `base_pool_groups` | which pool group / tag combo each base belongs to |
| `mod_pools` | (base, generation type, mod group, mod id) with required level threshold — 351k rows |
| `uniques`, `gems`, `keywords` | unique identities, skill/support/spirit gems, keyword definitions |
| `entity_fts` | FTS5 index over base items, uniques, gems, keywords, item classes and mods (27.5k rows) |

Rebuild: `exile-mentor fetch-data && exile-mentor build-db` (~16 s, ~182 MB).

## Tier semantics

Tiers are **per base item**. Inside one spawnable mod group (`generation_type` +
`mod_group`) of a base's pool, tier 1 is the highest required level spawnable on
that base; `family_size` is the number of mods in that group for that base. This
matches the `(Tier: N)` labels in advanced item descriptions: on the `Utility
Belt` fixture 4/4 annotated tiers and on the `Sacramental Robe` fixture 7/7
agreed with the data kernel, including a `Tier: 4` chaos resistance roll that is
globally tier 6 but tier 4 among the six chaos tiers spawnable on that belt.

`get_entry(kind="mod")` therefore returns `pool_tiers` (tier/family_size/base_count)
instead of one global tier.

## Mod matching (enrichment)

1. **Base resolution** — exact id, exact name, tier-prefix-stripped name, glossary translation (`Altın Yüzüğü` → `Gold Ring`), base name contained in a magic item name, then partial matches. Item class from the clipboard breaks ties.
2. **Template** — clipboard stat lines and RePoE mod texts are reduced to the same form: markup stripped, `(min-max)`/bare numbers replaced by `#`, lower-cased. Multi-line RePoE mods are indexed line by line only when the line count equals the stat count.
3. **Pool selection** — implicits from the base's `implicits`; explicit/fractured from the base pool; crafted from pool + global item mods; desecrated from pool + global `desecrated` domain. Plain lines matching a base implicit are re-categorised as implicit.
4. **Value checks** — clipboard rolls compared with stat ranges; RePoE internal units converted (`*_permyriad` → /100, `*_per_minute` → /60); negative "reduced" stats compared by absolute value.
5. **Scoring & confidence** — roll fit, affix agreement, annotated tier agreement, generation-type agreement, range agreement, family size → `high`, `medium`, `medium_ambiguous`, `low_values_out_of_range`, `low_affix_mismatch`.
6. **Unmatched** — always a machine-readable `unmatched_reason` (`no_template_match`, `locale_mod_text_untranslated`, `base_not_resolved`, `rune`, `enchant`, `unique`, `enhancement`, `unsupported_category`) plus a human detail.

## Knowledge corpus and retrieval

### `knowledge.sqlite` (schema v2)

| Table | Contents |
| --- | --- |
| `meta` | schema version (2), build time, counts (including `boss_count`), wiki source/snapshot sha256, embedding model/error, mode (`hybrid` / `lexical_only`) |
| `documents` | doc_id, source (`poe2wiki` / `glossary`), title, url, license, attribution, revision id/timestamp, fetched_at, content sha256, chunk_count |
| `chunks` | chunk_id (`doc#NNN`), doc_id, ord, section (wiki heading), text, char_len |
| `chunks_fts` | FTS5 (unicode61, remove_diacritics 2) over title, section, text |
| `bosses` | structured boss/encounter/act records: id, name, page_title, doc_id, entity_type (`act_boss`, `pinnacle_boss`, `trial_boss`, `encounter_boss`, `encounter`, `trial`, `act`, `overview`, `unique_monster`), act, region, encounter, locations, damage_types, resistances/weaknesses, enemy_types, modifiers, abilities, phases, recommended_preparation, drops, tables, summary, categories, fields_raw, source url/revision/timestamp, extraction notes (missing fields, version-history caveats) |
| `bosses_fts` | FTS5 over name, entity_type, act, region, locations, damage_types, enemy_types, summary |

Built by `exile-mentor build-knowledge`:
- **Wiki tier**: 68 curated mechanics/patch pages plus the discovered boss/act/pinnacle/encounter catalog (141 catalog pages in the bundled snapshot) from `poe2wiki.net` via the MediaWiki API. Live builds discover pages from categories (`Pinnacle bosses`, `Trial unique monsters`, `Act N unique monsters`, `Encounter unique monsters`, `Encounters`), add curated trial/arena seeds and the latest Cargo `versions` page; offline builds load `wiki_snapshot.json` (210 raw pages, captured 2026-12-22: 68 core + 141 catalog + the current `Version 1.0.0c` page; 5 short prose stubs kept for identity/boss tables but skipped as corpus documents → 205 wiki documents). Wikitext is cleaned (templates/refs/files handled; headings → `## Section`; wikitables converted to Markdown tables up to 40 rows, layout tables dropped) and chunked per section (~900 chars, ~180 overlap, sentence-aware); the FTS5 index excludes Markdown table rows so BM25 does not match pipe noise while dense embeddings keep the tables. Raw wikitext is cached under `raw/wiki/`. Boss pages get extra `## Combat profile`, `## Skills`, `## Preparation and tips`, `## Version history notes`, and `## Tables` sections appended from deterministic extraction so skill-table prose and tips are retrievable/citable.
- **Glossary tier**: one document per concept card (68) + one terminology list document (430 terms), MIT licensed; with the 205 wiki documents the bundled corpus is **274 documents / 2,082 chunks**.
- **Structured bosses**: `exile_mentor.knowledge.bosses.extract_boss_records` parses `MonsterBox` fields (location, level, damage, resistance/weakness incl. `{{res|...}}` forms, modifier/moncat), skill/ability tables and bullets, trial `Useful tips` tables, drops tables/bullets, encounter/phase headings, and `Version history table row` entries into `bosses` + `bosses_fts` (141 records in the bundled snapshot: 6 act, 57 act_boss, 26 encounter, 28 encounter_boss, 4 overview, 11 pinnacle_boss, 2 trial, 7 trial_boss). Fields the wiki doesn't state stay empty and are listed in `extraction.missing_structured_fields`; version-history notes mentioning resistance/damage changes set `resistance_field_may_be_stale` and are surfaced as caveats in `get_boss_guide` instead of silently trusting stale infobox values.
- **Vectors (optional, `[rag]`)**: passages are indexed and embedded with a contextual header `[Page: {title} / {Türkçe kavram} | Section: {section}]\n{text}` while the quoted raw `text` stays unchanged. The default `snowflake-arctic-embed-m-v2.0` (quantized ONNX, 768 dims, Apache-2.0, no passage prefix, L2-normalized CLS pooling) is used; optional `multilingual-e5-small` (384 dims, 118 MB, `"passage: "` + mean pooling) / `-base` / `-large` remain selectable. Vectors are written to LanceDB (`vectors/chunks.lance`). Rebuilding without vectors removes a stale index so it cannot point at old chunk ids.

### Hybrid search

1. **Query expansion & stopwords** — `expand_query` maps Turkish words to English terms with the bundled glossary (incl. boss/encounter vocabulary such as `direnç`, `zayıflık`, `faz`, `hazırlık`, `mekanik`) + concept aliases (suffix-tolerant), used for the BM25 leg and returned in results. English/Turkish question words (`how`, `do`, `beat`, `nasıl`, `yenilir`, ...) are removed from BM25 terms so a boss-name question doesn't match trivia noise.
2. **BM25 leg** — FTS5 `bm25()` with weights (title 2.0, section 1.0, text 1.0) over quoted `OR` terms, then section-aware re-ranking: Encounter/Phase/Preparation/Skills/Abilities/Mechanics/Combat profile/Strategy/Access sections get a negative score adjustment (boost); Trivia/Videos/Gallery/Poem/Dialogue/References/Lore/Version history get a positive penalty so short trivial chunks don't outrank gameplay sections. Raw `bm25_score` and adjusted `bm25_rank_score` are both reported.
3. **Dense leg** — the normalized query plus a generic canonical English bridge (original weight 1.0, bridge weight 0.35) and up to 8 deduplicated canonical expansion terms is embedded with the configured model (E5 `"query: "` or Arctic v2) and searched by cosine similarity in LanceDB (optional source filter); `retrieval.dense_query_expanded` exposes the expansion.
4. **Fusion & ranking** — Reciprocal Rank Fusion, `k=60`, ranks and contributions reported per result. Final ranking keeps at most one glossary document (`glossary_cap=1`) and applies a `0.80` multiplier to the broad EN–TR terminology list, then applies the page-diversity cap and the strict version-page filter unless the query asks about versions/patches.
5. **Optional reranker** — when enabled and its model is cached, the top 25 RRF candidates are re-scored by the quantized ONNX cross-encoder; final score = `0.75 * rerank_score + 0.25 * min-max normalized RRF score`, page-diversity cap 2. Turkish/mixed queries append canonical bridge terms to the reranker query; pure English queries stay raw. Missing model/dependencies keep the RRF order and report a degraded rerank note.
6. **Degradation** — missing RAG deps/index/model → `mode="lexical_only"` + `dense_error`, never a hard failure; the core install deliberately stops here.

Model registry: `snowflake-arctic-embed-m-v2.0` (default, 768d, Apache-2.0, query-only prefix + CLS pooling) plus `multilingual-e5-small` (384d, 118 MB), `-base` (768d, 278 MB), `-large` (1024d, 562 MB) from `Xenova/*` ONNX exports; override with `EXILE_MENTOR_EMBEDDING_MODEL`. Reranker registry: `jina-reranker-v2-base-multilingual` (default; **CC BY-NC 4.0, non-commercial only**, credit to Jina AI required; shipped as default because this project is non-commercial), `gte-multilingual-reranker-base` (Apache-2.0, recommended alternative for commercial use) and `bge-reranker-v2-m3` (Apache-2.0); override with `EXILE_MENTOR_RERANKER_MODEL`. The embedder uses `onnxruntime` + `tokenizers` directly (no `fastembed`, which failed under Windows Application Control due to its `mmh3` dependency).

## Turkish entity names

`exile-mentor fetch-tr-names` downloads 61 public poe2db `/tr/` pages (class pages with `whiteitem` and `item_currency` anchors, gem pages with `gemitem`/`gem_red|blue|green` anchors, and `Unique_item` with `uniqueName`/`uniqueTypeLine` spans), caches the HTML under `raw/poedb/`, and writes `knowledge/data/tr_names.tsv`:

| kind | rows | examples |
| --- | --- | --- |
| `base_item` | 2,339 | `Gold Ring` → `Altın Yüzüğü`, `Iron Ring` → `Demir Yüzüğü` |
| `currency` | 271 | `Exalted Orb` → `Yüce Küresi`, `Chaos Orb` → `Kaos Küresi` |
| `gem` | 1,337 | `Armour Explosion` → `Zırh Patlaması`, `Herald of Ice` → `Buz Elçisi` |
| `unique` | 512 (+ TR base type) | `Perandus Seal` → `Perandus Mührü`, `Headhunter` → `Kelle Avcısı` |

Alignment: the poe2db href slug (last path segment) and the RePoE English name are both normalised with `slugify()` (lower-case ASCII alnum runs joined by `_`, apostrophes dropped) and compared. This avoids reconstructing English names from slugs (lossy for apostrophes) when matching real records.

Integration points:
- `entity_fts.alt_names` includes the TR name for base items, gems and uniques at `build-db` time, so Turkish queries hit FTS directly;
- `resolve_base` matches TR names by slug (`resolved_by: "tr_name"`) for base/currency/gem names;
- `get_entry` accepts Turkish names (base, currency, unique, gem) and returns `matched_tr_name`;
- `expand_query` adds TR-name matches with `source: "tr_name"` so English wiki/BM25 search also benefits;
- profile `main_skill` accepts a Turkish gem name and resolves its gem tags;
- lookups are suffix-tolerant in both directions on the last word (`Yüce Küre` ↔ `Yüce Küresi`, `Altın Yüzük` ↔ `Altın Yüzüğü`).

## Turkish mod/stat templates

`exile-mentor fetch-tr-mods` parses the `new ModsView({...})` JSON payload embedded in 63 poe2db `/tr/` class pages (the "Modifiers Calc" data) plus the `implicitMod` cards on 55 base-item class pages, then aligns every entry to a RePoE mod id:

1. **Pool key** — family name (`ModFamilyList`) + generation type (`1=prefix, 2=suffix, 5=corrupted`) + required level inside the page's class pool from `mod_pools`.
2. **Global key** — same key across the whole domain (item / flask / misc-jewels / desecrated) for shared mods and RePoE pool lag.
3. **Fuzzy family + roll-range** — camel-case token overlap or substring family names (e.g. `CriticalStrikeMultiplier` ↔ `SpellCriticalStrikeMultiplier`, `PhysicalDamage` ↔ `LocalAddedPhysicalDamage`) validated against display-scaled stat ranges; only accepted when unique.
4. **Unique range** — exact roll-range match unique across the whole (domain, generation type, level) scope; family name can narrow multiple range matches.
5. **Implicits** — implicit cards are paired with `base_items.implicits` by order when counts agree (range-validated), otherwise by unique range match; granted-skill divs are ignored.

Anything ambiguous or unmatched is skipped and counted (normal: 916 ambiguous / 399 unmatched of 8,959 entries; overall 1,416 unambiguous mappings). The Turkish stat HTML is rendered to a `#` template (`Span.mods-value` → `#`, `ndash` → `-`, `<br>` → line split) and normalised with the same `normalize_template` used by the parser, so `Maksimum cana +130` → `maksimum cana #` matches `IncreasedLife1/8`. When the same mod appears both untranslated (English) and translated on different pages, the translated variant wins (54 genuine conflicts kept first-seen).

Bundled file `knowledge/data/tr_mod_templates.tsv` (attributed, CC BY-NC-SA 3.0): **1,701 rows for 1,626 RePoE mod ids** (aligned to RePoE `1.0.0.5.3`; domain/generation breakdown in `sources_manifest.json`: item prefix 537 / suffix 399 / corrupted 74 / unique 264, desecrated prefix 68 / suffix 101, flask prefix 20 / suffix 19 / unique 13, misc prefix 84 / suffix 111 / corrupted 10 / unique 1). During enrichment, `_match_tr_template` looks up the parsed line's template, restricts candidates to the base pool (or desecrated/implicit pools), validates roll ranges with the existing scoring, and marks `match_details.matched_via = "tr_template"`, `tr_affix`, `tr_display_template`.

## Boss / encounter corpus and structured data

- **Discovery** (`knowledge/wiki_catalog.py`): core 68-page list + curated seeds (Acts 1–6, `Act boss`, `Pinnacle encounter`, `Map boss`, `Trial of the Sekhemas`, `The Trial of Chaos`, `Ascension trials`, `Inscribed Ultimatum`, `Relic`, `The Burning Monolith`, `Twisted Domain`, `Crux of Nothingness`, `Atziri's Temple`, `The Genesis Tree`, `Simulacrum`) + live category discovery (`Pinnacle bosses`, `Trial unique monsters`, `Act 1–6 unique monsters`, `Encounter unique monsters`, `Encounters`) + Cargo `versions` latest game version page. Current bundled snapshot (captured 2026-12-22): **210 raw pages, 141 boss/encounter/act catalog entries, game version `1.0.0c`**.
- **Extraction** (`knowledge/bosses.py`): `MonsterBox` infobox fields (name, level, locations, damage types, resistances via `{{res|type[|strong|weak]}}N%` + plain lists, weakness, modifier/enemy types `{{moncat|...}}`, quest), skill/ability wikitables (`Skill/Description/Cues/Blockable`) and bold bullet abilities, phases from `Phase` headings, `Useful tips` trial tables, drops tables/bullets, short intro summary, and `Version history table row` notes that mention resistance/damage changes. Missing fields are explicit; no guessing.
- **Guide** (`get_boss_guide`): looks up the structured record, attaches boss-document chunks ordered by section priority (Encounter/Phase/Skills/Abilities/Mechanics/Preparation first), fills remaining slots with hybrid retrieval hits, reports `missing_structured_fields`, `coverage` (per-field present/missing metrics), `preparation` (`status=wiki_stated|derived_only|missing`, with `wiki_stated` and `derived` separated), labelled `derived_advice` heuristics, and version-history caveats, and generates a deterministic localized `summary_text` (`tr`/`en`). `get_entry(kind="boss"|"encounter")` and `kind="auto"` fallback return the raw structured record; `boss-coach` prompt plus server instructions route the client LLM to cite passages and never invent mechanics/resistances/phases.
- **Known caveat**: wiki `MonsterBox` resistance values can lag behind patch notes (e.g. Arbiter of Ash, Xesht). The extractor quotes relevant version-history notes and sets `resistance_field_may_be_stale`; the guide summary warns to read the cited passages before treating the infobox value as current.

## First-run setup, data packs and local UI

The wheel is intentionally small: it contains code + bundled attribution/provenance files
(TR datasets, glossary, concept cards, wiki snapshot, sources manifest) but **not** the
~182 MB game-data kernel. The core install is lexical-only; dense retrieval is opt-in
with the `[rag]` extra. `exile-mentor setup`:

1. creates the data directory;
2. looks for a GitHub Release data pack (`exile-mentor-data-*.zip`) and verifies its
   `.sha256` asset (refusing packs without one), then extracts `exile_mentor.sqlite`,
   `knowledge.sqlite`, `raw/manifest.json` (RePoE provenance) and optional `vectors/`
   into the data dir and validates the kernel;
3. falls back to `fetch-data → build-db → build-knowledge --offline` if no pack/checksum
   is available;
4. prints next steps (`doctor`, `ui`, `mcp-config`).

`exile-mentor setup --with-embeddings` produces a hybrid corpus:

- it first checks the `[rag]` modules (`lancedb`, `numpy`, `onnxruntime`, `pyarrow`,
  `tokenizers`) and fails fast with the `pip install 'exile-mentor-mcp[rag]'` hint;
- if `exile_mentor.sqlite` and `knowledge.sqlite` already exist, the game kernel is kept.
  A hybrid corpus with the same embedding model is reused (`source="existing"`);
  a lexical-only corpus or a different model triggers `source="knowledge_rebuild"`
  (model is preloaded before `knowledge.sqlite` is replaced, so a failed download
  leaves an existing hybrid index intact);
- a fresh setup reuses the verified data pack (which is lexical-only) and rebuilds
  its knowledge corpus with embeddings from the bundled wiki snapshot;
- if the local-build fallback is needed, `no_embeddings=False` and the model name are
  forwarded and a non-hybrid result is treated as an error (CLI exit code 1).

`exile-mentor build-knowledge --offline` is the manual equivalent: it rebuilds
`knowledge.sqlite` from the bundled snapshot and embeds all chunks when `[rag]` is
installed (otherwise it records `embedding_error` and stays lexical-only).
`build-knowledge --with-reranker` additionally caches the optional cross-encoder
(default `jina-reranker-v2-base-multilingual`, CC BY-NC 4.0). `doctor` reports `rag_extra: info` when dependencies
are missing, `warn` when they are installed but the corpus is still lexical-only, and
suggests the matching next command.

`exile-mentor ui` runs a stdlib `ThreadingHTTPServer` bound to `127.0.0.1` by default,
serving an inline HTML/JS interface with `/api/item`, `/api/boss`, `/api/status` and
`/health`. Item/boss requests use the same deterministic engine and evidence; there is no
LLM or outbound request. The UI returns a clear `409 + hint` when data is missing.
`exile-mentor mcp-config` prints a ready-to-paste `mcpServers` JSON block.

The release workflow's `data-pack` job is independent of `publish-pypi` (both need
`verify`) and builds `exile-mentor-data-<version>.zip` + `.sha256` from
`fetch-data → build-db → build-knowledge --no-embeddings --offline`, attaching them to
the GitHub release. The data pack contains the lexical knowledge corpus (no dense
vectors) so setup is fast and deterministic; users who want dense retrieval install
`[rag]` and run `setup --with-embeddings` or `build-knowledge --offline`.

## Automation and releases

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| `.github/workflows/ci.yml` | push/PR | Python 3.11–3.13 test matrix, optional RAG job, ruff, wheel + bundled-data verification |
| `.github/workflows/release.yml` | `v*` tag | tag/version check, tests, build, PyPI Trusted Publishing, GitHub release + data pack assets |
| `.github/workflows/data-refresh.yml` | daily schedule / manual | `refresh --check`; if stale, refresh all layers (no embeddings), run ruff/tests, open auto-refresh PR, request/direct auto-merge |

The scheduled refresh is the league-change mechanism: it compares RePoE/poedb/glossary/
wiki/Cargo versions and revisions, rebuilds the bundled snapshot/TR/glossary/manifest and
KB, then lands the update through a PR. `AUTOMATION_PAT` (with repo permission) is
recommended if branch protection/required checks must trigger; otherwise the workflow
runs its checks locally and may use `GITHUB_TOKEN` with repo auto-merge enabled.
Glama releases remain a manual step because no public release API is currently available.

## Refresh & staleness (league readiness)

`sources_manifest.json` records provenance for the bundled static layers. `exile_mentor.refresh` checks each layer locally and (online) against upstream:

| Layer | Local check | Online probe / upstream | Refresh action |
| --- | --- | --- | --- |
| `repoe_kernel` | manifest present; DB version vs manifest; DB built after fetch | `raw.githubusercontent.com/repoe-fork/poe2/master/version.txt` | `fetch_repoe` + rebuild `build-db` if version/hash changed |
| `tr_entity_names`, `tr_mod_templates` | manifest hash; aligned RePoE version vs DB; TR mod ids still present in DB `mods` | poe2db `/tr/` home parses `Version X` + `<League>_league`; compared with manifest `poedb` baseline | re-harvest `harvest_tr_names` / `harvest_tr_mod_templates` (refresh=True) + write TSVs + advance poedb baseline only when fully refreshed |
| `glossary` | bundled file hash vs manifest | upstream `poe2-turkce-yama/sozluk.tsv` sha256 vs manifest `upstream_sha256` | fetch upstream, replace base terms, preserve `# --- exile-mentor additions ---` |
| `concept_cards` | hash; unresolved keyword refs reported; RePoE alignment vs DB | upstream RePoE version change | flagged `needs_review` for manual review (curated cards are patch-agnostic; not auto-rewritten) |
| `wiki_catalog` | tracked core/seed titles present in snapshot (known missing excluded) | category discovery (new boss/encounter pages) + Cargo `versions` latest game version vs snapshot `catalog.game_version` | `refresh_wiki_snapshot` re-discovers and adds new pages + latest `Version X` page |
| `wiki_snapshot` | snapshot hash vs manifest; stub-vs-document handling | per-page latest `revid`/timestamp via MediaWiki API (`revisions`), batched with retry/pacing | re-fetch all core/catalog pages with categories into `wiki_snapshot.json` (schema 2) |
| `knowledge_corpus` | KB meta vs snapshot sha/revisions/doc eligibility; mode/vectors | inherits wiki staleness | rebuild `build_knowledge(offline=True, snapshot_path=...)` (+ embeddings if `[rag]` available; stale vectors removed when lexical-only) |
| `boss_data` | `bosses` table presence/count vs snapshot catalog | boss pages changed/new online | rebuilt as part of `build_knowledge` from refreshed snapshot |

Statuses: `fresh`, `stale`, `missing`, `needs_review`, `unknown` (upstream not checked). `refresh --check` writes `freshness.json` (cache) and exits with code 1 with `--fail-on-stale`; `get_data_status` always returns a local-only freshness summary plus the last saved online check. Wiki API calls go through `wiki_api_get` (429/5xx/HTML-challenge retry with exponential backoff and `Retry-After`, plus pacing between batches).

## Explanations and comparisons

- **`explain_item`**: parse (auto locale) → enrich → per line: localized category label, tier info (annotated vs computed, agreement, T#/N), roll positions (min/middle/max/fixed), RePoE match/detail, concept cards ranked by alias specificity, profile fit, evidence refs; properties with localized labels + concepts; focused per-concept evidence retrieval (one short query per primary concept, deduplicated to `evidence_k`); deterministic `summary_text`.
- **`compare_items`**: mod lines keyed by `(mod_group, template)` when matched, else `(template, category)`; shared lines get paired values, deltas, tier comparison (`tier_better`), profile fits; unique lines listed separately; property deltas from explicit numeric properties; weapon physical DPS = `avg(physical min, max) * attacks per second` only when both properties exist. Explicitly not a PoB simulation.
- **`generate_trade_query`**: deterministic, offline Trade/Merchant filter suggestions from the same parse+enrich output. `exact` uses 90% of each current roll as `min_value`; `upgrade` uses 110% and reports one tier higher (`max(1, tier - 1)`); `similar` keeps T1–T3 mods (and tierless implicit mods) while dropping T4+ filler with reasons. Outputs base/class/ilvl, `filters` (`stat_id`, `label`, `tier`, `min_value`) and `dropped_mods`; `stat_id` is the local RePoE identifier, not an official Trade hash, and no prices/DPS/drop rates are produced.
- **`evaluate_merchant_value`**: deterministic, offline Merchant-tab score from the same parse+enrich output. Matched non-implicit prefix/suffix mods score by per-base tier (T1=25, T2=18, T3=12, T4=5, T5+=0); item-class synergy rules add at most +30 (boots, rings/amulets, body armour/helmets/gloves, weapons/focus/quiver, or two T1–T2 mods for other classes). Rare items report open prefixes/suffixes out of 3+3; the capped 0–100 score maps to `high_value_item`, `merchant_tab_list`, `niche_craft_base` or `vendor_or_salvage`, with `matched_synergies`, an evidence-based `craft_hint` (Essence/Exalted Orb/Omen options, no odds/cost claims) and bilingual summary. No live prices or Divine/Exalted estimates.
- **`suggest_crafting_path`**: parse + enrich → Rare open prefixes/suffixes (3+3 model) → base and item-level prefix/suffix pool from `mod_pools`/`mods` minus explicit mod groups already present (implicit groups do not block explicit groups) → resolve `target_stat` in TR/EN through glossary expansions + RePoE stat ids/text + bundled Turkish mod templates. Effective spawn weight uses the first matching tag in `base_items.tags` order; normal Exalted chance = target weight / open prefix+suffix weight, Omen chances use only the relevant side's open pool, expected attempts = 1/p. Without `target_stat`, lists capped top T1–T2 families available in open slots. Missing base/item level/weights/target sets `probability_available=false` with an explicit reason, empty `probabilities`, and notes that stored RePoE affix weights are uniform 0/1. Full items report no open slots and mention Omen of Whittling / Chaos Orb / Annulment risks; no prices, costs or guarantees.
- **Profiles**: stored in `<data>/profiles.json`; priorities normalised to concept ids with TR/EN matching; main-skill gem tags (from `gems.tags`) join profile tags for keyword notes.

## MCP tool surface (13 tools)

| Tool | Read-only | Purpose |
| --- | --- | --- |
| `parse_item` | yes | structured parse + enrichment |
| `explain_item` | yes | bilingual line-by-line explanation + evidence |
| `generate_trade_query` | yes | deterministic offline Trade/Merchant filter suggestions |
| `evaluate_merchant_value` | yes | deterministic offline Merchant-tab value score/verdict |
| `suggest_crafting_path` | yes | deterministic offline crafting path, open-slot families and target odds |
| `get_boss_guide` | yes | structured boss/encounter facts + cited passages + preparation checklist |
| `compare_items` | yes | deterministic comparison |
| `search_game_data` | yes | entity FTS search with TR expansion |
| `search_knowledge` | yes | hybrid evidence retrieval (section-aware BM25) |
| `get_entry` | yes | single-record lookup (game data + boss/encounter/act via `kind="boss"`/`"encounter"` or auto fallback) |
| `get_mod_pool` | yes | spawnable mods + per-base tiers |
| `manage_build_profile` | no (destructive, local only) | local build profiles |
| `get_data_status` | yes | dataset + knowledge + layer freshness summary/status |

Names follow `verb_noun`; every description states when to use and when not to; arguments are documented in docstrings (used as descriptions); tools return structured JSON (`structuredContent` + text fallback); invalid arguments surface as `ToolError` messages. Resources: `exile-mentor://data/status`, `exile-mentor://glossary/tr-en`, `exile-mentor://knowledge/sources`. Prompts: `item-coach`, `compare-two-items`, `mechanic-tutor`, `boss-coach`. Server `INSTRUCTIONS` explicitly route boss/encounter questions to `get_boss_guide` + `search_knowledge`, require citations (chunk ids/URLs/license/revision ids), and forbid inventing resistances/damage types/phases/mechanics when data is missing.

## Data sources and licensing

| Source | What | License / terms | Tier |
| --- | --- | --- | --- |
| RePoE fork (`repoe-fork/poe2`) | base items, mods, spawn pools, gems, uniques, keywords | datamined GGG game data; community export (`1.0.0.5.3` in the bundled manifest) | derived facts, attributed |
| PoE2 Wiki (`poe2wiki.net`) | mechanics prose + `Version 1.0.0c` patch notes + 210-page bundled snapshot (68 core + 141 boss/act/pinnacle/encounter catalog + current version page) → 205 wiki documents + **141 structured boss records** extracted from wikitext (incl. Cargo `versions` discovery for latest game version) | CC BY-NC-SA 3.0 | separate attributed tier, non-commercial; revision ids/timestamps/license stored per document and per boss record |
| `poe2-turkce-yama` `sozluk.tsv` | base EN→TR glossary terms (351) | MIT | bundled, attributed |
| ExileMentor concepts/additions | 68 concept cards, 79 added terms/class/boss/colloquial labels (430 terms total) | MIT | bundled |
| `Xenova/multilingual-e5-*` ONNX | optional local embeddings (`multilingual-e5-small` / `-base` / `-large`) | MIT model / Apache-2.0 export | downloaded at build time; optional |
| `Snowflake/snowflake-arctic-embed-m-v2.0` ONNX | **default** 768-dim embedding model (`EXILE_MENTOR_EMBEDDING_MODEL=snowflake-arctic-embed-m-v2.0`) | Apache-2.0 | downloaded at build time; optional |
| `jinaai/jina-reranker-v2-base-multilingual` ONNX | **default** optional cross-encoder reranker (`EXILE_MENTOR_RERANKER_MODEL=jina-reranker-v2-base-multilingual`) | **CC BY-NC 4.0 (non-commercial use only, attribution required)** | downloaded at build time; optional; shipped default because the project is non-commercial |
| `Alibaba-NLP/gte-multilingual-reranker-base` ONNX | optional cross-encoder reranker (`EXILE_MENTOR_RERANKER_MODEL=gte-multilingual-reranker-base`); Apache-2.0 alternative for commercial use | Apache-2.0 | downloaded at build time; optional |
| `BAAI/bge-reranker-v2-m3` ONNX | optional cross-encoder reranker (`EXILE_MENTOR_RERANKER_MODEL=bge-reranker-v2-m3`); Apache-2.0 alternative for commercial use | Apache-2.0 | downloaded at build time; optional |
| poe2db.tw /tr/ | TR entity names (4,459 rows in `tr_names.tsv`; base items 2,339, currencies 271, gems 1,337, uniques 512) and TR mod/stat templates (1,701 rows / 1,626 RePoE mods in `tr_mod_templates.tsv`); official TR strings for locale labels; reference URLs | wiki CC BY-NC-SA 3.0, attributed, separate data files (not MIT, see NOTICE.md); robots.txt respected (`/marked`, history paths never requested) | harvested by explicit `fetch-tr-names` / `fetch-tr-mods`, cached under `raw/poedb/` |

Rules:

- Raw downloads and derived databases are never committed to git; they live in the local data directory.
- GGG ToS-safe: no game-memory reading, no input automation, no login tokens. Only public data and text the user copies from the game.
- Network use is limited to explicit build/refresh commands (`fetch-data`, `build-knowledge`, `refresh`, `fetch-tr-*`, model download) and the optional MCP client side; every MCP tool runs offline. `get_data_status` only reads local state/cached `freshness.json`.
- No static layer is treated as permanent: `sources_manifest.json` + `refresh --check` detect drift on all bundled layers and `refresh` fetches/rebuilds them; container images rebuild from the refreshed snapshot/KB via the Glama build spec.

## Design decisions

- **No LLM in the core loop.** Parsing, matching, retrieval and explanation prose templates run offline with zero API keys; the MCP client's LLM composes conversational answers on top of returned facts/evidence.
- **Two local databases.** Facts (`exile_mentor.sqlite`) and prose (`knowledge.sqlite`) stay separate so they keep different licenses and rebuild cadences.
- **Optional RAG extra with honest degradation.** Core install ships lexical-only and stays light; `exile-mentor-mcp[rag]` adds LanceDB/onnxruntime/tokenizers for ONNX E5/Arctic embeddings and optional BGE/GTE/Jina reranking. Without it retrieval reports `lexical_only` and `explain_item` still works; `setup --with-embeddings` verifies the extra before touching data and `doctor` prints the next command.
- **Two user entry points.** MCP for AI clients, and a dependency-free localhost UI for non-technical users. Both read the same deterministic engine; neither requires an API key.
- **Data packs for onboarding.** PyPI wheels stay small; first-run setup downloads a checksum-verified kernel+KB pack (or builds locally from bundled provenance sources). Release automation attaches the pack to GitHub Releases.
- **Own ONNX E5 embedder.** Avoids `fastembed`'s `mmh3` DLL which Windows Application Control blocked on the dev machine, and keeps the model registry explicit (small/base/large).
- **MCP Python SDK v2 (`MCPServer`).** `mcp>=2.0`; `ToolAnnotations` and `ToolError` used for accurate hints and actionable errors.
- **Tool surface stays small (13 tools, within Glama's 3–15 TDQS sweet spot).** Each tool has one clear job; boss guidance was added as `get_boss_guide` instead of overloading item tools, trade filters/value scoring as `generate_trade_query`/`evaluate_merchant_value`, and crafting-path advice as `suggest_crafting_path` instead of overloading `explain_item`.
- **Data freshness is visible and refreshable.** Provenance manifest + knowledge meta + `get_data_status.freshness` + `exile-mentor refresh --check` / `refresh` with per-layer statuses; mesh/wiki calls retry with backoff for rate limits.
