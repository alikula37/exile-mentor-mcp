# Architecture

## Goal

ExileMentor is an MCP-native "item and mechanics mentor" for Path of Exile 2:

1. **Deterministic facts first** — parse the clipboard text, match mods against datamined game data, compute tiers and ranges without an LLM.
2. **Evidence for every claim** — each explanation line references a data record (mod id, base item id, wiki page, patch version).
3. **Bilingual by design** — Turkish and English item text in, Turkish or English explanation out; TR↔EN name resolution.
4. **Explicit unknowns** — when data is missing or stale, say so (`get_data_status`).

## High-level flow

```mermaid
flowchart LR
  subgraph Offline["Offline data build (repeatable)"]
    R[RePoE fork JSON<br/>1.0.x export] --> F[fetch<br/>manifest + hashes]
    W[PoE2 Wiki API<br/>CC BY-NC-SA tier] --> K[knowledge corpus]
    F --> I[SQLite ingest]
    K --> V[FTS5 + embeddings]
  end
  subgraph Runtime["Runtime (local, no LLM key needed)"]
    T[Ctrl+C item text<br/>TR or EN] --> P[parse_item]
    I --> Q[query layer]
    V --> S[hybrid retrieval]
    P --> Q
    Q --> E[explain_item / compare_items]
    S --> E
    Q --> M[MCP server<br/>stdio or streamable HTTP]
    E --> M
  end
  M --> L[Any MCP client / LLM]
```

## Layers

| Layer | Module | Responsibility |
| --- | --- | --- |
| Config | `exile_mentor.config` | data directory resolution (`--data-dir`, `EXILE_MENTOR_DATA_DIR`, OS default) |
| Fetch | `exile_mentor.data.fetch` | download RePoE JSON files, record version + SHA-256 manifest |
| Store | `exile_mentor.data.schema`, `build` | SQLite schema and deterministic ingest |
| Query | `exile_mentor.data.queries` | entry lookup, mod pool, data status |
| Parser | `exile_mentor.parser` | clipboard item text → structured item (plain + advanced format, TR/EN) |
| MCP | `exile_mentor.mcp_server` | tool definitions, structured output, resources |
| CLI | `exile_mentor.cli` | `info`, `fetch-data`, `build-db`, `mcp`, later `eval` |

## Data sources and licensing

| Source | What | License / terms | Tier |
| --- | --- | --- | --- |
| RePoE fork (`repoe-fork/poe2`) | base items, mods, spawn weights, gems, uniques, keywords | datamined GGG game data; community export | derived facts, attributed |
| PoE2 Wiki (`poe2wiki.net`) | mechanics and item prose | CC BY-NC-SA 3.0 | separate attributed tier, non-commercial |
| Official trade API (`pathofexile2.com`) | public item/mod names, trade listings | GGG terms, rate-limited, read-only | optional, cached |
| poe2db.tw | reference links/citations only | no public API | link target only (no scraping) |

Rules:

- Raw downloads are never committed to git; they live in the local data directory.
- The SQLite database is a derived artifact, rebuilt by `exile-mentor build-db`.
- GGG ToS-safe: no game-memory reading, no input automation, no login tokens. Only public data and text the user copies from the game.

## Design decisions

- **No LLM in the core loop.** Parsing and lookups work offline with zero API keys; an LLM (the MCP client) composes prose on top of returned facts and evidence.
- **SQLite as the single local store.** Fast, portable, inspectable; FTS5 already available for Week 2 hybrid retrieval.
- **Tool surface stays small (≤10 tools).** Glama's TDQS penalizes bloated tool sets; each tool has one clear job.
- **Data freshness is visible.** The manifest stores the RePoE export version and fetch time; `get_data_status` reports it.
