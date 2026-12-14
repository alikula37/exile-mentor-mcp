<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="ExileMentor MCP icon">
</p>

# ExileMentor MCP

[![ExileMentor MCP — MCP server quality and maintenance score on Glama](https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp/badges/card.svg)](https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp)

**Evidence-first, bilingual (Turkish / English) Path of Exile 2 item and mechanics mentor — as an MCP server + CLI.**

Paste an item copied from the game (`Ctrl+C`), and ExileMentor explains it line by line in plain Turkish or English: it resolves the base type, matches every mod to datamined game data, attaches per-base tier, family size, roll positions and roll ranges, explains the stats with curated concept cards, and attaches cited evidence passages. Built for Path of Exile 2 **1.0** (*Conquerors of Wraeclast*).

> Independent community project. Not affiliated with or endorsed by Grinding Gear Games. Path of Exile 2 is a trademark of Grinding Gear Games.

## Status

**Week 2 complete + container/Glama release v0.1.1** — 9 MCP tools, bilingual EN↔TR glossary + concept cards, **4,451 Turkish entity names** (base items, currencies, gems, uniques) and **1,691 Turkish mod/stat templates aligned to 1,616 RePoE mods**, so Turkish clipboard items now resolve bases *and* mod lines with tiers and roll ranges. PoE2 Wiki knowledge corpus (also bundled as an offline snapshot), hybrid retrieval (BM25 + multilingual-E5 ONNX embeddings + LanceDB + RRF), build profiles, resources and prompts. 104 tests, all core features run offline without any API key; the stdio container runs on Glama with the data kernel and lexical corpus prebuilt (no runtime network).

| Week | Scope | Status |
| --- | --- | --- |
| 1 | RePoE 1.0 ingest → SQLite, item parser, DB-backed enrichment, `parse_item`, `get_entry`, `get_mod_pool`, `get_data_status` | done |
| 2 | Bilingual glossary/concepts, TR clipboard labels, PoE2 Wiki corpus, hybrid retrieval, `search_game_data`, `search_knowledge`, `explain_item`, `compare_items`, `manage_build_profile`, MCP resources + prompts | done |
| 2.5 | Turkish entity names (`fetch-tr-names`): base items, currencies, gems (incl. 129 individual gem pages), uniques harvested from poe2db `/tr/` pages, bundled and wired into search, lookup, base resolution and profiles | done |
| 2.6 | Turkish mod/stat templates (`fetch-tr-mods`): poe2db ModsView + implicit-card harvest, roll-range-validated alignment to RePoE mods, bundled `tr_mod_templates.tsv`, integrated into enrichment for TR clipboard lines | done |
| 3 | Evaluation harness + gold set, Docker + Streamable HTTP packaging, Glama listing + release v0.1.1, web "Item Lab", PyPI release | in progress (container + Glama done; eval harness, Item Lab, PyPI next) |

See [docs/roadmap.md](docs/roadmap.md) and [docs/architecture.md](docs/architecture.md).

## MCP tools (9 tools)

| Tool | What it does |
| --- | --- |
| `explain_item` | **Primary tool.** Bilingual line-by-line explanation of a pasted item: category labels (Ön Ek / Son Ek / Örtük …), per-base tier with in-text tier agreement, roll positions, concept cards, profile fits, unmatched reasons, and cited evidence passages. Works for English **and Turkish** clipboard items: Turkish mod lines are resolved through the bundled TR template map (e.g. `Maksimum cana +130` → `IncreasedLife8` T1/8, `Ateş Direncine %34` → `FireResist6` T3/8). Returns structured JSON plus a ready-to-read `summary_text`. |
| `compare_items` | Deterministic two-item comparison: shared mod lines paired by mod group + template with value/tier deltas, lines only in A or B, property diffs, and weapon physical DPS computed only from explicit properties (not a PoB simulation). |
| `parse_item` | Raw `Ctrl+C` item text (plain or annotated, English or Turkish labels) → structured item, resolved base, mod matches with tier/family size, roll ranges, confidence (`match_details.matched_via = "tr_template"` for Turkish lines), and explicit `unmatched_reason`. |
| `search_game_data` | One FTS5 search over base items, uniques, gems, keywords, item classes and mods. Turkish queries match directly against bundled Turkish names (`"Demir Yüzüğü"` → Iron Ring, `"Zırh Patlaması"` → Armour Explosion) and are expanded to English via the glossary + name map (`"yüzükte can"` → Life + Ring). |
| `search_knowledge` | Hybrid BM25 + dense retrieval (Reciprocal Rank Fusion) over PoE2 Wiki mechanics/patch notes and glossary documents. Returns cited evidence passages with licenses; degrades explicitly to `lexical_only` when dense retrieval is unavailable. |
| `get_entry` | Look up one record by id, English name or Turkish name (base item, unique, gem, keyword, item class, mod). Turkish lookup is suffix-tolerant (`"Yüce Küre"` → `Yüce Küresi` → Exalted Orb, `"Zırh Patlaması"` → Armour Explosion) and reports `matched_tr_name`. Returns `other_matches` / `candidates` instead of guessing. |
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
exile-mentor build-db          # SQLite game-data kernel (~16 s, ~182 MB; indexes bundled TR names too)
exile-mentor build-knowledge   # PoE2 Wiki pages + glossary -> chunks, FTS5, embeddings, LanceDB
```

The Turkish datasets ship bundled: `knowledge/data/tr_names.tsv` (4,451 entity names) and `knowledge/data/tr_mod_templates.tsv` (1,691 mod/stat templates for 1,616 RePoE mods). To refresh them from poe2db's Turkish pages (cached under `raw/poedb/`):

```powershell
exile-mentor fetch-tr-names --refresh --out src/exile_mentor/knowledge/data/tr_names.tsv
exile-mentor fetch-tr-mods  --refresh --out src/exile_mentor/knowledge/data/tr_mod_templates.tsv
```

`build-knowledge` fetches ~68 curated PoE2 Wiki pages (mechanics + `Version 1.0.0` patch notes), adds 56 bilingual glossary/concept documents, chunks them (~1000 chunks), and builds the vector index. The default embedding model is `multilingual-e5-small` (quantized ONNX, 118 MB, 384 dims) downloaded once from Hugging Face into the data directory; set `EXILE_MENTOR_EMBEDDING_MODEL=multilingual-e5-base` or `-large` for higher quality (278 MB / 562 MB). For offline or container builds, `build-knowledge --no-embeddings --offline` (or `--offline` with embeddings) builds the same 68 wiki documents from the bundled `knowledge/data/wiki_snapshot.json` instead of calling the wiki API.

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

Listed on Glama: <https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp> — claimed, with release **v0.1.1** published on 2026-12-14 (maintainer file: [glama.json](glama.json); build spec and release runbook: [docs/glama.md](docs/glama.md)).

```powershell
docker build -t exile-mentor-mcp .
docker run --rm -i exile-mentor-mcp          # stdio MCP server; Glama adds the HTTP gateway
```

The image prebuilds the RePoE data kernel and a lexical (FTS5) knowledge corpus from the bundled PoE2 Wiki snapshot (`--offline`) at build time, so all 9 tools, resources and prompts work inside the container without network access or API keys. In Glama's sandbox (Try in Browser) the released v0.1.1 container was verified with 9 tools, 3 resources, 3 prompts, and `get_data_status` returning `ready=true`, data `1.0.0.3.3`, knowledge `lexical_only` (124 documents, 1,015 chunks).

Hosted deployment ("Deploy" on the public page) links to Glama's workspace subscription settings; publishing the Glama release and the sandbox inspector do not require a paid plan.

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
    tr_names.py          poe2db /tr/ harvest, slug alignment, TR name lookup + query matching
    tr_mods.py           poe2db ModsView + implicit harvest, roll-range alignment to RePoE mods, TR template lookup
    data/                tr_en_glossary.tsv, concepts.yaml, tr_names.tsv, tr_mod_templates.tsv, wiki_snapshot.json (bundled, attributed; see NOTICE.md)
  mcp_server/
    server.py            MCPServer (MCP SDK v2): 9 tools, 3 resources, 3 prompts
tests/                   103 tests + real clipboard fixtures (EN annotated/plain, TR)
docs/                    architecture, roadmap
```

## Data sources and licensing

| Source | Used for | License / terms |
| --- | --- | --- |
| [RePoE fork for PoE 2](https://github.com/repoe-fork/poe2) | base items, mods, spawn pools, gems, uniques, keywords (`1.0.0.3.3`) | datamined GGG game data, attributed |
| [PoE2 Wiki](https://www.poe2wiki.net/) | mechanics pages + `Version 1.0.0` patch notes | CC BY-NC-SA 3.0, attributed, separate tier, non-commercial |
| [poe2db.tw](https://poe2db.tw/tr/) `/tr/` pages | Turkish names for base items (2,339), currencies (271), gems (1,331, incl. 129 individual gem pages) and uniques (510, with Turkish base types) — 4,451 rows; 1,691 Turkish mod/stat templates aligned to 1,616 RePoE mods (ModsView payloads + implicit cards) | CC BY-NC-SA 3.0, attributed, separate data files; game strings © GGG. See [NOTICE.md](NOTICE.md). |
| [poe2-turkce-yama](https://github.com/EsintisiYeter/poe2-turkce-yama) `sozluk.tsv` | base EN→TR terminology (351 base terms) | MIT |
| ExileMentor concept cards & additions | 55 bilingual concept cards + 41 added terms/class labels (392 terms total) | MIT |
| [Xenova/multilingual-e5-*](https://huggingface.co/Xenova/multilingual-e5-small) | local ONNX embeddings downloaded at build time | MIT (model) / Apache-2.0 (ONNX export) |

Game data and item names remain the intellectual property of Grinding Gear Games. This project is free and non-commercial and never reads game memory, automates input or asks for login tokens.

### Known limits (honest)

- **Turkish names coverage** (bundled `tr_names.tsv`, 4,451 rows mapped to RePoE entities by href slug): base items 4,125/5,500 named base rows, gems 1,415/1,492 (94.8%), uniques 498/517. Remaining gaps: 74 DNT/UNUSED/OLD placeholder gems (skipped on purpose), other legacy/unreleased entries, quest/hidden items, and 18 poe2db uniques absent from RePoE's `uniques.json` (e.g. "Üstadın Eli" / The Master's Reach, "Caged Mammoth", "Vow of Noama"). For those 18, `get_entry` returns `found=false` plus `external_matches` with the English name, Turkish name, Turkish base type and a poe2db page URL (external reference only, no stats), while `expand_query` still translates the Turkish name for wiki/search queries.
- **Turkish mod/stat templates coverage** (bundled `tr_mod_templates.tsv`, 1,691 rows / 1,616 RePoE mod ids, 54 unresolved duplicate-template conflicts kept first-seen): 1,188 of 1,833 active class-pool mods (64.8%) in the harvested class pages are mapped, plus implicit/corrupted/desecrated/flask/jewel mods. Harvested entries with 916 ambiguous normal + 399 unmatched entries are skipped rather than guessed. Main residual gaps: jewel mods where RePoE `1.0.0.3.3` stat ranges differ from current poe2db values, some complex multi-stat families, and mods that exist on poe2db but not in RePoE (or vice versa). Unmatched Turkish lines now report `no_template_match` honestly. English clipboard items remain the most complete path.
- poe2db `/tr/` pages are read-only public wiki pages (`robots.txt` allows them; `/marked` and history paths are never requested); HTML is cached under `raw/poedb/` and only derived names/templates are bundled, with attribution and CC BY-NC-SA 3.0 terms — see [NOTICE.md](NOTICE.md) (these two data files are not MIT).
- Rune, enchant, unique-modifier and jewel-enhancement lines are not linked to item mod records in RePoE; they are parsed and flagged with a reason.
- Profile notes are keyword/concept matches, not DPS/EHP simulation. Use Path of Building for full calculations.
- Default embedding model is the small quantized E5 (fast, 118 MB); switch via `EXILE_MENTOR_EMBEDDING_MODEL` for higher retrieval quality.

## License

MIT — see [LICENSE](LICENSE).
