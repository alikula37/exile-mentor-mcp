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
    R[RePoE fork JSON<br/>1.0.0.3.3] --> F[fetch + manifest]
    F --> I[game DB ingest<br/>+ entity FTS]
    W[PoE2 Wiki API<br/>CC BY-NC-SA tier] --> C[knowledge build<br/>clean + chunk]
    G[glossary + concept cards<br/>MIT, bundled] --> C
    C --> K[knowledge.sqlite<br/>chunks + FTS5]
    C --> M2[E5 ONNX model<br/>downloaded once] --> E2[embeddings] --> L[(LanceDB<br/>vectors)]
  end
  subgraph Runtime["Runtime (local, no LLM key needed)"]
    T[Ctrl+C item text<br/>EN or TR] --> P[parse_item_text]
    P --> N[enrich_item]
    I --> Q[queries / entity search]
    Q --> N
    N --> X[explain_item / compare_items]
    G --> X
    K --> H[hybrid retrieval<br/>BM25 + dense + RRF]
    L --> H
    H --> X
    I --> M[MCP server<br/>9 tools · 3 resources · 3 prompts]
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
| Text normalisation | `exile_mentor.textnorm` | `[Key|Display]` markup stripping, `#` template normalisation |
| Fetch | `exile_mentor.data.fetch` | download RePoE JSON files, record version + SHA-256 manifest, reuse unchanged files |
| Store | `exile_mentor.data.schema`, `build` | SQLite schema v2, deterministic atomic ingest, unified entity FTS index |
| Query | `exile_mentor.data.queries` | entry lookup, mod pool, per-base tiers, data status (read-only connection) |
| Entity search | `exile_mentor.data.search` | FTS5 over 27.5k entities + Turkish→English glossary expansion + title boosts |
| Parser | `exile_mentor.parser.item_text`, `locales` | clipboard text → `ParsedItem` (plain + annotated, EN/TR labels, auto locale detection) |
| Enrichment | `exile_mentor.parser.enrich` | base resolution (incl. glossary translation), template + roll matching, tiers, confidence, unmatched reasons |
| Glossary | `exile_mentor.knowledge.glossary` | bundled EN↔TR terms + concept cards, Turkish-aware folding, suffix-tolerant matching, query expansion |
| TR entity names | `exile_mentor.knowledge.tr_names` | bundled poe2db `/tr/` names (base items, currencies, gems, uniques), slug alignment, suffix-tolerant TR lookup/query matching, individual gem-page fallback, harvest + TSV writer |
| TR mod templates | `exile_mentor.knowledge.tr_mods` | poe2db ModsView + implicit-card harvest, roll-range-validated alignment to RePoE mod ids, bundled TR template lookup used by enrichment |
| Corpus | `exile_mentor.knowledge.corpus` | PoE2 Wiki fetch, wikitext cleaner, chunker, glossary documents, `knowledge.sqlite` + vector build |
| Embeddings | `exile_mentor.knowledge.embedder` | model registry + download, ONNX E5 embedder (query/passage prefixes, mean pooling, L2 norm) |
| Vector store | `exile_mentor.knowledge.vector_store` | LanceDB table wrapper (cosine search, source filter) |
| Retrieval | `exile_mentor.knowledge.retrieval` | BM25 + dense + RRF hybrid search with explicit lexical-only degradation |
| Explanations | `exile_mentor.explain` | deterministic TR/EN line-by-line explanations, tier/roll/category labels, concept cards, profiles, focused evidence |
| Comparison | `exile_mentor.compare` | shared mod pairing, value/tier deltas, property diffs, explicit weapon-DPS formula |
| Profiles | `exile_mentor.profiles` | local JSON build profiles, TR/EN priority normalisation |
| MCP | `exile_mentor.mcp_server.server` | `MCPServer` (MCP Python SDK v2): 9 tools, 3 resources, 3 prompts |
| CLI | `exile_mentor.cli` | `info`, `fetch-data`, `build-db`, `parse-item`, `explain-item`, `build-knowledge`, `mcp` |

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

### `knowledge.sqlite`

| Table | Contents |
| --- | --- |
| `meta` | schema version, build time, counts, embedding model/error, mode (`hybrid` / `lexical_only`) |
| `documents` | doc_id, source (`poe2wiki` / `glossary`), title, url, license, attribution, revision id/timestamp, fetched_at, content sha256, chunk_count |
| `chunks` | chunk_id (`doc#NNN`), doc_id, ord, section (wiki heading), text, char_len |
| `chunks_fts` | FTS5 (unicode61, remove_diacritics 2) over title, section, text |

Built by `exile-mentor build-knowledge`:
- **Wiki tier**: ~68 curated pages (68 fetched at build time) from `poe2wiki.net` via the MediaWiki API, cleaned from wikitext (templates, tables, refs, files removed; links flattened; headings → `## Section`), chunked per section (~900 chars, ~180 overlap, sentence-aware), raw wikitext cached under `raw/wiki/`.
- **Glossary tier**: one document per concept card (55) + one terminology list document, MIT licensed.
- **Vectors**: passages embedded as `"passage: " + title — section + text` with the default `multilingual-e5-small` (quantized ONNX, 384 dims, 118 MB) and written to LanceDB (`vectors/chunks.lance`).

### Hybrid search

1. **Query expansion** — `expand_query` maps Turkish words to English terms with the bundled glossary + concept aliases (suffix-tolerant), used for the BM25 leg and returned in results.
2. **BM25 leg** — FTS5 `bm25()` with weights (title 2.0, section 1.0, text 1.0) over quoted `OR` terms.
3. **Dense leg** — query embedded as `"query: "` with E5 ONNX, cosine search in LanceDB (optional source filter).
4. **Fusion** — Reciprocal Rank Fusion, `k=60`, ranks and contributions reported per result.
5. **Degradation** — missing RAG deps/index/model → `mode="lexical_only"` + `dense_error`, never a hard failure.

Model registry: `multilingual-e5-small` (default, 384d, 118 MB), `-base` (768d, 278 MB), `-large` (1024d, 562 MB) from `Xenova/*` ONNX exports; override with `EXILE_MENTOR_EMBEDDING_MODEL`. The embedder uses `onnxruntime` + `tokenizers` directly (no `fastembed`, which failed under Windows Application Control due to its `mmh3` dependency).

## Turkish entity names

`exile-mentor fetch-tr-names` downloads 61 public poe2db `/tr/` pages (class pages with `whiteitem` and `item_currency` anchors, gem pages with `gemitem`/`gem_red|blue|green` anchors, and `Unique_item` with `uniqueName`/`uniqueTypeLine` spans), caches the HTML under `raw/poedb/`, and writes `knowledge/data/tr_names.tsv`:

| kind | rows | examples |
| --- | --- | --- |
| `base_item` | 2,339 | `Gold Ring` → `Altın Yüzüğü`, `Iron Ring` → `Demir Yüzüğü` |
| `currency` | 271 | `Exalted Orb` → `Yüce Küresi`, `Chaos Orb` → `Kaos Küresi` |
| `gem` | 1,202 | `Armour Explosion` → `Zırh Patlaması`, `Herald of Ice` → `Buz Elçisi` |
| `unique` | 510 (+ TR base type) | `Perandus Seal` → `Perandus Mührü`, `Headhunter` → `Kelle Avcısı` |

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

Bundled file `knowledge/data/tr_mod_templates.tsv` (attributed, CC BY-NC-SA 3.0): 1,691 rows for 1,616 RePoE mod ids — item prefix 537 / suffix 389 / corrupted 74 / implicit 264, desecrated 169, flask 52 (20 prefix + 19 suffix + 13 implicit), misc-jewels 206. During enrichment, `_match_tr_template` looks up the parsed line's template, restricts candidates to the base pool (or desecrated/implicit pools), validates roll ranges with the existing scoring, and marks `match_details.matched_via = "tr_template"`, `tr_affix`, `tr_display_template`.

## Explanations and comparisons

- **`explain_item`**: parse (auto locale) → enrich → per line: localized category label, tier info (annotated vs computed, agreement, T#/N), roll positions (min/middle/max/fixed), RePoE match/detail, concept cards ranked by alias specificity, profile fit, evidence refs; properties with localized labels + concepts; focused per-concept evidence retrieval (one short query per primary concept, deduplicated to `evidence_k`); deterministic `summary_text`.
- **`compare_items`**: mod lines keyed by `(mod_group, template)` when matched, else `(template, category)`; shared lines get paired values, deltas, tier comparison (`tier_better`), profile fits; unique lines listed separately; property deltas from explicit numeric properties; weapon physical DPS = `avg(physical min, max) * attacks per second` only when both properties exist. Explicitly not a PoB simulation.
- **Profiles**: stored in `<data>/profiles.json`; priorities normalised to concept ids with TR/EN matching; main-skill gem tags (from `gems.tags`) join profile tags for keyword notes.

## MCP tool surface (9 tools)

| Tool | Read-only | Purpose |
| --- | --- | --- |
| `parse_item` | yes | structured parse + enrichment |
| `explain_item` | yes | bilingual line-by-line explanation + evidence |
| `compare_items` | yes | deterministic comparison |
| `search_game_data` | yes | entity FTS search with TR expansion |
| `search_knowledge` | yes | hybrid evidence retrieval |
| `get_entry` | yes | single-record lookup |
| `get_mod_pool` | yes | spawnable mods + per-base tiers |
| `manage_build_profile` | no (destructive, local only) | local build profiles |
| `get_data_status` | yes | dataset + knowledge freshness/status |

Names follow `verb_noun`; every description states when to use and when not to; arguments are documented in docstrings (used as descriptions); tools return structured JSON (`structuredContent` + text fallback); invalid arguments surface as `ToolError` messages. Resources: `exile-mentor://data/status`, `exile-mentor://glossary/tr-en`, `exile-mentor://knowledge/sources`. Prompts: `item-coach`, `compare-two-items`, `mechanic-tutor`.

## Data sources and licensing

| Source | What | License / terms | Tier |
| --- | --- | --- | --- |
| RePoE fork (`repoe-fork/poe2`) | base items, mods, spawn pools, gems, uniques, keywords | datamined GGG game data; community export (`1.0.0.3.3`) | derived facts, attributed |
| PoE2 Wiki (`poe2wiki.net`) | mechanics prose + `Version 1.0.0` patch notes | CC BY-NC-SA 3.0 | separate attributed tier, non-commercial |
| `poe2-turkce-yama` `sozluk.tsv` | base EN→TR glossary terms | MIT | bundled, attributed |
| ExileMentor concepts/additions | 55 concept cards, 41 added terms/class labels | MIT | bundled |
| `Xenova/multilingual-e5-*` ONNX | local embeddings | MIT model / Apache-2.0 export | downloaded at build time |
| poe2db.tw /tr/ | TR entity names (4,451 rows in `tr_names.tsv`, incl. 129 individual gem pages) and TR mod/stat templates (1,691 rows / 1,616 RePoE mods in `tr_mod_templates.tsv`); official TR strings for locale labels; reference URLs | wiki CC BY-NC-SA 3.0, attributed, separate data files (not MIT, see NOTICE.md); robots.txt respected (`/marked`, history paths never requested) | harvested by explicit `fetch-tr-names` / `fetch-tr-mods`, cached under `raw/poedb/` |

Rules:

- Raw downloads and derived databases are never committed to git; they live in the local data directory.
- GGG ToS-safe: no game-memory reading, no input automation, no login tokens. Only public data and text the user copies from the game.
- Network use is limited to explicit build commands (`fetch-data`, `build-knowledge` model download) and the optional MCP client side; every MCP tool runs offline.

## Design decisions

- **No LLM in the core loop.** Parsing, matching, retrieval and explanation prose templates run offline with zero API keys; the MCP client's LLM composes conversational answers on top of returned facts/evidence.
- **Two local databases.** Facts (`exile_mentor.sqlite`) and prose (`knowledge.sqlite`) stay separate so they keep different licenses and rebuild cadences.
- **Optional RAG extra with honest degradation.** Core install stays light; `exile-mentor-mcp[rag]` adds LanceDB/onnxruntime/tokenizers; without it retrieval reports `lexical_only` and `explain_item` still works.
- **Own ONNX E5 embedder.** Avoids `fastembed`'s `mmh3` DLL which Windows Application Control blocked on the dev machine, and keeps the model registry explicit (small/base/large).
- **MCP Python SDK v2 (`MCPServer`).** `mcp>=2.0`; `ToolAnnotations` and `ToolError` used for accurate hints and actionable errors.
- **Tool surface stays small (9 tools, target ≤10).** Glama's TDQS penalizes bloated tool sets; each tool has one clear job.
- **Data freshness is visible.** Manifest + knowledge meta + `get_data_status`.
