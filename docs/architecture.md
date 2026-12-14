# Architecture

## Goal

ExileMentor is an MCP-native "item and mechanics mentor" for Path of Exile 2:

1. **Deterministic facts first** — parse the clipboard text, match mods against datamined game data, compute tiers and ranges without an LLM.
2. **Evidence for every claim** — each explanation line references a data record (mod id, base item id, wiki page, patch version).
3. **Bilingual by design** — Turkish and English item text in, Turkish or English explanation out; TR↔EN name resolution.
4. **Explicit unknowns** — when data is missing or stale, say so (`get_data_status`, `unmatched_reason`).

## High-level flow

```mermaid
flowchart LR
  subgraph Offline["Offline data build (repeatable)"]
    R[RePoE fork JSON<br/>1.0.x export] --> F[fetch<br/>manifest + hashes]
    F --> I[SQLite ingest]
    W[PoE2 Wiki API<br/>CC BY-NC-SA tier] -.-> K[knowledge corpus<br/>Week 2]
    K -.-> V[FTS5 + embeddings]
  end
  subgraph Runtime["Runtime (local, no LLM key needed)"]
    T[Ctrl+C item text] --> P[parse_item_text]
    P --> E[enrich_item]
    I --> Q[query layer]
    Q --> E
    Q --> M[MCP server<br/>stdio / streamable HTTP]
    E --> M
    V -.-> S[hybrid retrieval<br/>Week 2] -.-> M
  end
  M --> L[Any MCP client / LLM]
```

## Layers

| Layer | Module | Responsibility |
| --- | --- | --- |
| Config | `exile_mentor.config` | data directory resolution (`--data-dir`, `EXILE_MENTOR_DATA_DIR`, OS default) |
| Text normalisation | `exile_mentor.textnorm` | `[Key|Display]` markup stripping, `#` template normalisation |
| Fetch | `exile_mentor.data.fetch` | download RePoE JSON files, record version + SHA-256 manifest, reuse unchanged files |
| Store | `exile_mentor.data.schema`, `build` | SQLite schema v1 and deterministic, atomic ingest |
| Query | `exile_mentor.data.queries` | entry lookup, mod pool, per-base tiers, data status (read-only connection) |
| Parser | `exile_mentor.parser.item_text` | clipboard item text → structured `ParsedItem` (plain + annotated, EN) |
| Enrichment | `exile_mentor.parser.enrich` | base resolution, mod matching, tiers/ranges, roll checks, confidence, unmatched reasons |
| MCP | `exile_mentor.mcp_server.server` | `MCPServer` (MCP Python SDK v2) with 4 read-only tools, structured output |
| CLI | `exile_mentor.cli` | `info`, `fetch-data`, `build-db`, `parse-item`, `mcp`; later `eval` |

## Data kernel (SQLite schema v1)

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
| `uniques` | unique identity/class/variants (RePoE `uniques.json`) |
| `gems` | skill/support/spirit gems with tags, grants, recommended supports |
| `keywords` | keyword terms and definitions |

Rebuild: `exile-mentor fetch-data && exile-mentor build-db` (~5–17 s, ~174 MB).

## Tier semantics

Tiers in Path of Exile 2 are **per base item**. Inside one spawnable mod group
(`generation_type` + `mod_group`) of a base's pool, tier 1 is the highest required
level spawnable on that base; `family_size` is the number of mods in that group
for that base. This matches the `(Tier: N)` labels in advanced item descriptions:
on the `Utility Belt` fixture, 4/4 annotated tiers and on the `Sacramental Robe`
fixture 7/7 agreed with the data kernel, including a `Tier: 4` chaos resistance
roll that is globally tier 6 but tier 4 among the six chaos tiers spawnable on
that belt.

Mods that exist in several bases can therefore have different tiers per base;
`get_entry(kind="mod")` returns `pool_tiers` (tier/family_size/base_count)
instead of one global tier.

## Mod matching (enrichment)

1. **Base resolution** — exact id, exact name, tier-prefix-stripped name
   ("Expert Composite Bow" → "Composite Bow"), base name contained in a magic
   item name ("Chalybeous Ashen Staff of the Augur" → "Ashen Staff"), then
   partial matches. Item class from the clipboard breaks ties.
2. **Template** — clipboard stat lines and RePoE mod texts are reduced to the
   same form: markup stripped, `(min-max)`/bare numbers replaced by `#`,
   lower-cased. Multi-line RePoE mods are indexed line by line only when the
   line count equals the stat count (otherwise skipped, never guessed).
3. **Pool selection** — implicits from the base's `implicits`; explicit and
   fractured lines from the base pool (prefix/suffix); crafted lines from the
   pool plus global item prefix/suffix mods; desecrated lines from the pool plus
   the global `desecrated` domain. Plain (unannotated) lines that match a base
   implicit are re-categorised as implicit.
4. **Value checks** — clipboard rolls (annotated `value(min-max)` or bare
   numbers) are compared with the stat ranges. RePoE internal units are
   converted for display and comparison (`*_permyriad` → /100, `*_per_minute`
   → /60) and negative "reduced" stats are compared by absolute value.
5. **Scoring & confidence** — candidates are ranked by roll fit, affix-name
   agreement, annotated tier agreement, generation-type agreement, range
   agreement and family size. Confidence is `high`, `medium`, `medium_ambiguous`,
   `low_values_out_of_range` or `low_affix_mismatch`; ambiguity lists
   `alternatives`.
6. **Unmatched** — always returns a machine-readable `unmatched_reason`
   (`no_template_match`, `base_not_resolved`, `rune`, `enchant`, `unique`,
   `enhancement`, `unsupported_category`) plus a human-readable detail.

## MCP tool surface

Week 1 exposes 4 read-only tools (target ≤10 total): `parse_item`, `get_entry`,
`get_mod_pool`, `get_data_status`. Names follow a consistent `verb_noun` pattern,
every description states when to use and when not to use the tool, arguments are
documented in the docstring (used as tool description), and tools return
structured JSON (SDK `structuredContent` + text fallback). Invalid arguments
surface as `ToolError` messages the model can correct. No network or LLM key is
required.

## Data sources and licensing

| Source | What | License / terms | Tier |
| --- | --- | --- | --- |
| RePoE fork (`repoe-fork/poe2`) | base items, mods, spawn pools, gems, uniques, keywords | datamined GGG game data; community export | derived facts, attributed |
| PoE2 Wiki (`poe2wiki.net`) | mechanics and item prose | CC BY-NC-SA 3.0 | separate attributed tier, non-commercial (Week 2) |
| Official trade API (`pathofexile2.com`) | public item/mod names, trade listings | GGG terms, rate-limited, read-only | optional, cached (Week 2/3) |
| poe2db.tw | reference links/citations only | no public API | link target only (no scraping) |

Rules:

- Raw downloads are never committed to git; they live in the local data directory.
- The SQLite database is a derived artifact, rebuilt by `exile-mentor build-db`.
- GGG ToS-safe: no game-memory reading, no input automation, no login tokens. Only public data and text the user copies from the game.

## Design decisions

- **No LLM in the core loop.** Parsing, matching and lookups work offline with zero API keys; an LLM (the MCP client) composes prose on top of returned facts and evidence.
- **SQLite as the single local store.** Fast, portable, inspectable; FTS5 already available for Week 2 hybrid retrieval.
- **MCP Python SDK v2 (`MCPServer`).** `mcp>=2.0` renamed `FastMCP` to `MCPServer`; the server uses that API with `ToolAnnotations` and `ToolError`.
- **Tool surface stays small (≤10 tools).** Glama's TDQS penalizes bloated tool sets; each tool has one clear job.
- **Data freshness is visible.** The manifest stores the RePoE export version and fetch time; `get_data_status` reports it.
