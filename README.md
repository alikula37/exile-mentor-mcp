# ExileMentor MCP

**Evidence-first, bilingual (Turkish / English) Path of Exile 2 item and mechanics mentor — as an MCP server + CLI.**

Paste an item copied from the game (`Ctrl+C`), and ExileMentor explains it line by line in plain Turkish or English: it resolves the base type, matches every mod to datamined game data, attaches per-base tier, family size, roll positions and roll ranges, explains the stats with curated concept cards, and attaches cited evidence passages. Built for Path of Exile 2 **1.0** (*Conquerors of Wraeclast*).

> Independent community project. Not affiliated with or endorsed by Grinding Gear Games. Path of Exile 2 is a trademark of Grinding Gear Games.

## Status

**Week 2 complete** — 9 MCP tools, bilingual EN↔TR glossary + concept cards, PoE2 Wiki knowledge corpus, hybrid retrieval (BM25 + multilingual-E5 ONNX embeddings + LanceDB + RRF), build profiles, resources and prompts. 86 tests, all core features run offline without any API key.

| Week | Scope | Status |
| --- | --- | --- |
| 1 | RePoE 1.0 ingest → SQLite, item parser, DB-backed enrichment, `parse_item`, `get_entry`, `get_mod_pool`, `get_data_status` | done |
| 2 | Bilingual glossary/concepts, TR clipboard labels, PoE2 Wiki corpus, hybrid retrieval, `search_game_data`, `search_knowledge`, `explain_item`, `compare_items`, `manage_build_profile`, MCP resources + prompts | done |
| 3 | Evaluation harness + gold set, Docker + Streamable HTTP packaging, web "Item Lab", Glama listing, PyPI release | next |

See [docs/roadmap.md](docs/roadmap.md) and [docs/architecture.md](docs/architecture.md).

## MCP tools (9 tools)

| Tool | What it does |
| --- | --- |
| `explain_item` | **Primary tool.** Bilingual line-by-line explanation of a pasted item: category labels (Ön Ek / Son Ek / Örtük …), per-base tier with in-text tier agreement, roll positions, concept cards, profile fits, unmatched reasons, and cited evidence passages. Returns structured JSON plus a ready-to-read `summary_text`. |
| `compare_items` | Deterministic two-item comparison: shared mod lines paired by mod group + template with value/tier deltas, lines only in A or B, property diffs, and weapon physical DPS computed only from explicit properties (not a PoB simulation). |
| `parse_item` | Raw `Ctrl+C` item text (plain or annotated, English or Turkish labels) → structured item, resolved base, mod matches with tier/family size, roll ranges, confidence, and explicit `unmatched_reason`. |
| `search_game_data` | One FTS5 search over base items, uniques, gems, keywords, item classes and mods. Turkish queries are expanded to English with the bundled glossary (`"yüzükte can"` → Life + Ring). |
| `search_knowledge` | Hybrid BM25 + dense retrieval (Reciprocal Rank Fusion) over PoE2 Wiki mechanics/patch notes and glossary documents. Returns cited evidence passages with licenses; degrades explicitly to `lexical_only` when dense retrieval is unavailable. |
| `get_entry` | Look up one record by id or name (base item, unique, gem, keyword, item class, mod). Returns `other_matches` / `candidates` instead of guessing. |
| `get_mod_pool` | Mods that can spawn on a base item, grouped by generation type, with per-base tiers, required level, roll ranges and stats. Filters: `item_level`, `generation_type`, `contains`, `max_tier`. |
| `manage_build_profile` | Local build profiles (class, ascendancy, level, main skill, priorities, tags). Priorities accept Turkish or English (`"Can"` → `life`, `"ateş direnci"` → `fire_resistance`); profiles feed profile-aware notes in `explain_item` / `compare_items`. |
| `get_data_status` | Dataset version, fetch/build timestamps, row counts, knowledge-corpus status and interpretation notes. |

Plus MCP **resources** (`exile-mentor://data/status`, `exile-mentor://glossary/tr-en`, `exile-mentor://knowledge/sources`) and **prompts** (`item-coach`, `compare-two-items`, `mechanic-tutor`).

All data tools are annotated read-only and return structured JSON. Tiers follow in-game advanced item descriptions: within a mod group, **tier 1 is the highest required level spawnable on that base** (annotated tiers agreed with the data kernel 4/4 on the test belt and 7/7 on the test body armour).

Example (`explain-item` CLI, real 1.0 data snapshot `1.0.0.3.3`, Turkish output):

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

## Quick start (development)

```powershell
uv sync --extra dev --extra rag
uv run exile-mentor info
```

- `rag` extra installs the optional dense-retrieval stack (`lancedb`, `onnxruntime`, `tokenizers`, `numpy`, `pyarrow`). Without it everything still works in lexical-only mode and says so.
- On Windows machines with Application Control policies that block `uv`'s venv launcher, create the venv with `python -m venv .venv` and install with `uv pip install -e ".[dev,rag]" --python .venv\Scripts\python.exe`.

Local data (raw downloads, SQLite databases, vectors, embedding model, profiles) stays in the local data directory:

- override with `--data-dir <path>` or `EXILE_MENTOR_DATA_DIR`
- default is the OS user-data directory (`%LOCALAPPDATA%\exile-mentor` on Windows)

### Build the data kernel and the knowledge corpus

```powershell
exile-mentor fetch-data        # RePoE JSON files + manifest (version, SHA-256, timestamps)
exile-mentor build-db          # SQLite game-data kernel (~16 s, ~182 MB)
exile-mentor build-knowledge   # PoE2 Wiki pages + glossary -> chunks, FTS5, embeddings, LanceDB
```

`build-knowledge` fetches ~68 curated PoE2 Wiki pages (mechanics + `Version 1.0.0` patch notes), adds 56 bilingual glossary/concept documents, chunks them (~1000 chunks), and builds the vector index. The default embedding model is `multilingual-e5-small` (quantized ONNX, 118 MB, 384 dims) downloaded once from Hugging Face into the data directory; set `EXILE_MENTOR_EMBEDDING_MODEL=multilingual-e5-base` or `-large` for higher quality (278 MB / 562 MB).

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

Run the server manually with `exile-mentor mcp` (stdio). Streamable HTTP transport is wired (`exile-mentor mcp --transport streamable-http --port 8765`) and will be packaged with Docker in Week 3.

## Repository layout

```
src/exile_mentor/
  config.py              data directory resolution (game DB, knowledge DB, vectors, models, profiles)
  textnorm.py            PoE markup + template normalisation
  explain.py             deterministic bilingual item explanations + cited evidence
  compare.py             deterministic two-item comparison
  profiles.py            local build profiles
  cli.py                 info, fetch-data, build-db, parse-item, explain-item, build-knowledge, mcp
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
    corpus.py            PoE2 Wiki fetch, wikitext cleaner, chunker, FTS5 + vector build
    embedder.py          ONNX E5 embedder with model download + manifest
    vector_store.py      LanceDB wrapper
    retrieval.py         BM25 + dense + RRF hybrid retrieval with explicit degradation
    data/                tr_en_glossary.tsv, concepts.yaml (bundled, attributed)
  mcp_server/
    server.py            MCPServer (MCP SDK v2): 9 tools, 3 resources, 3 prompts
tests/                   86 tests + real clipboard fixtures (EN annotated/plain, TR)
docs/                    architecture, roadmap
```

## Data sources and licensing

| Source | Used for | License / terms |
| --- | --- | --- |
| [RePoE fork for PoE 2](https://github.com/repoe-fork/poe2) | base items, mods, spawn pools, gems, uniques, keywords (`1.0.0.3.3`) | datamined GGG game data, attributed |
| [PoE2 Wiki](https://www.poe2wiki.net/) | mechanics pages + `Version 1.0.0` patch notes | CC BY-NC-SA 3.0, attributed, separate tier, non-commercial |
| [poe2-turkce-yama](https://github.com/EsintisiYeter/poe2-turkce-yama) `sozluk.tsv` | base EN→TR terminology (351 base terms) | MIT |
| ExileMentor concept cards & additions | 55 bilingual concept cards + 41 added terms/class labels (392 terms total) | MIT |
| [Xenova/multilingual-e5-*](https://huggingface.co/Xenova/multilingual-e5-small) | local ONNX embeddings downloaded at build time | MIT (model) / Apache-2.0 (ONNX export) |

Game data and item names remain the intellectual property of Grinding Gear Games. This project is free and non-commercial and never reads game memory, automates input or asks for login tokens.

### Known limits (honest)

- **Turkish clipboard mod text** parses structurally and its base resolves through glossary aliases (`Altın Yüzüğü` → `Gold Ring`), but Turkish mod lines are not yet mapped to English RePoE templates, so mod-tier matching needs the English clipboard text. Unmatched lines say so explicitly (`locale_mod_text_untranslated`).
- Rune, enchant, unique-modifier and jewel-enhancement lines are not linked to item mod records in RePoE; they are parsed and flagged with a reason.
- Profile notes are keyword/concept matches, not DPS/EHP simulation. Use Path of Building for full calculations.
- Default embedding model is the small quantized E5 (fast, 118 MB); switch via `EXILE_MENTOR_EMBEDDING_MODEL` for higher retrieval quality.

## License

MIT — see [LICENSE](LICENSE).
