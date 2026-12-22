<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="ExileMentor MCP icon">
</p>

<p align="center">
  <a href="README.md"><img alt="English README" src="https://img.shields.io/badge/English-README-2ea44f?style=for-the-badge"></a>
  <a href="README.tr.md"><img alt="Türkçe README" src="https://img.shields.io/badge/T%C3%BCrk%C3%A7e-README-cd3038?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="https://alikula37.github.io/exile-mentor-mcp/"><img alt="Live demo" src="https://img.shields.io/badge/%F0%9F%8C%90%20Live%20demo-Open%20in%20browser-e0aa4a?style=for-the-badge"></a>
  <a href="https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp"><img alt="Glama MCP server quality score" src="https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp/badges/card.svg" height="56"></a>
  <a href="https://alikula37.github.io/exile-mentor-mcp/"><b>Bilingual page — one-click English / Türkçe switch, in-browser demo and live score bars</b></a>
</p>

<h1 align="center">ExileMentor MCP</h1>

<p align="center"><b>A measurable, scored RAG system for Path of Exile 2 — served as an MCP server + CLI.</b><br>
13 MCP tools · bilingual Turkish / English · frozen holdouts + gold sets · reproducible evals for every retrieval and model decision.</p>

> Independent community project. Not affiliated with or endorsed by Grinding Gear Games. Path of Exile 2 is a trademark of Grinding Gear Games.

## Try it in your browser (no install)

[**Open the live demo →**](https://alikula37.github.io/exile-mentor-mcp/) — switch between English and Türkçe with one click:

- **Item analysis** — paste a real rare ring and see each mod matched to RePoE with tier, roll range and a plain-language explanation.
- **Boss guide** — a structured boss record with resistances, phases, cited wiki passages and explicit "missing data" flags.
- **Wiki search** — replay real Holdout2 queries and their top-5 retrieval pages.
- **Score bars** — toggle Hit@5 / MRR / nDCG, compare all model configurations, and follow the v0.4.1 → v0.5.0 score progression.
- **Glama** — the listing's live quality badge (tool definitions rated A, 13 tools, maintenance B) and a temporary **Try in Browser** MCP Inspector sandbox from the released container ([glama.ai listing](https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp)). It is a debug UI, not a chatbot or a permanent hosted endpoint.

## Scorecard (v0.5.0)

| Layer | Latest measured score | Dataset / method |
| --- | --- | --- |
| **Retrieval — Holdout2** | **Hit@5 85.4% · MRR 0.652 · nDCG 0.682** (best: Arctic v2 + Jina v2) | 48 frozen queries, 1,923-chunk offline build, 2026-12-22 |
| **Retrieval — Holdout2 default** | Hit@5 79.2% · MRR 0.622 · nDCG 0.639 (E5-small + GTE) | same build |
| **Retrieval — Gold** | **Hit@5 95.0%** (E5-small + GTE) · **nDCG 0.877** (Arctic v2 + Jina v2) | 201 queries: 99 curated + 30 template + 72 legacy open-ended |
| **Server facts / trust** | **100%** item facts (26) · boss field exact + F1 1.000 (55 × 4) · abstention 15/15 · grounding 1,328/1,328 · localization 55 × 9 | deterministic `exile-mentor eval` |
| **Answer-level (LLM-as-judge)** | **95.7%** DeepSeek student · **87.7%** Qwen student | v0.4.1 301 cases × 2 models over real MCP stdio; not re-run in v0.5.0 |
| **Composite server score** | **94.96%** lexical / **95.18%** hybrid | project-defined weights; see [docs/evaluation.md](docs/evaluation.md) |

The reranker is optional; when the model or dependencies are unavailable, search keeps RRF order and reports a degraded note. **Jina Reranker v2 is CC BY-NC 4.0 (non-commercial use only) and is never the default.**

## Step-by-step score progression

Every release is an experiment: record a baseline, change one thing, tune on dev splits, evaluate the frozen holdout once, publish the receipts. Scores below are **Holdout2 Hit@5** unless noted (48 open-ended queries, project-authored provisional labels; no human annotator).

| Step | Change | Holdout2 lexical | Holdout2 hybrid | Other measured effect |
| --- | --- | --- | --- | --- |
| **v0.4.1 baseline** | First frozen Holdout2 baseline (`c0d88d1`), 254 docs / 1,856 chunks | 66.7% · nDCG 0.448 | 58.3% · nDCG 0.393 | Composite server score ~92.9% |
| **v0.4.2 phase 2** | Model-free: strict version-topic filter, no reverse glossary pollution, dense query expansion (≤ 8 terms), 13 new concept cards (55→68), glossary 430 terms | **77.1%** · nDCG 0.552 (**+10.4 pp**) | **72.9%** · nDCG 0.547 (**+14.6 pp**) | Composite 94.96% / 95.18%; legacy 72 lexical 59.7→77.8%, hybrid 68.1→79.2% |
| **v0.5.0 RRF** | Fresh 1,923-chunk build: E5-small hybrid without reranker | 75.00% · nDCG 0.5665 | — | Gold 201: Hit@5 92.04% · nDCG 0.8541 |
| **v0.5.0 + GTE reranker** | Optional offline ONNX cross-encoder over top-25 RRF candidates | 79.17% · nDCG 0.6393 | — | Gold **Hit@5 95.02%** · nDCG 0.8690 |
| **v0.5.0 E5-small + Jina v2** | Same reranker slot, Jina Reranker v2 (CC BY-NC 4.0) | 77.08% · nDCG 0.6465 | — | Gold 94.03% · **MRR 0.8799** · nDCG 0.8760 |
| **v0.5.0 Arctic v2 + Jina v2** | Optional Snowflake Arctic Embed v2.0 (768-dim) + Jina v2 | **85.42%** · MRR 0.6517 · **nDCG 0.6815** | — | Gold 94.53% · nDCG **0.8766** |

> **Honest reading:** Holdout2 Hit@5 is still 73–85%, not solved. Tuned dev splits reach 100% and are overfit references, not production accuracy. Holdout2 was frozen before changes and evaluated once per change set; the v0.5.0 rows use the newer 1,923-chunk corpus, so compare within a row group, not across corpus versions. Full history: [docs/experiments/2026-12-17-open-ended-phase2.md](docs/experiments/2026-12-17-open-ended-phase2.md) and [docs/experiments/2026-12-22-jina-v2-reranker.md](docs/experiments/2026-12-22-jina-v2-reranker.md).

### How we build and score it

1. **Author gold & splits** — 201-query gold set (99 curated + 30 template + 72 legacy open-ended), dev1 36 and dev2 60 for tuning, fresh Holdout2 48 frozen before any change.
2. **Baseline first** — record lexical and hybrid metrics on dev splits, plus an aggregate Holdout2 baseline for model-free changes.
3. **Change one thing, tune on dev** — aliases, concept cards, query bridge, reranker or embedding model, one variable at a time; tuning never sees Holdout2.
4. **Frozen holdout + regressions** — evaluate Holdout2 once after freezing; curated/template metrics, citation integrity, item/boss facts, abstention and grounding must not regress.
5. **Publish with receipts** — every run writes JSON to [`evals/results/`](evals/results) and a dated report to [`docs/experiments/`](docs/experiments); CI reproduces the baseline on Linux.

## Latest retrieval scores (v0.5.0)

Temporary offline build: **271 documents / 1,923 chunks / 138 boss records** (202 wiki + 69 glossary documents), embedding `multilingual-e5-small` unless noted. Format: Hit@5 / MRR / nDCG.

**Holdout2 (48 queries)**

| Mode | Hit@5 | MRR | nDCG |
| --- | --- | --- | --- |
| Lexical only | 0.7292 | 0.5215 | 0.5427 |
| E5-small hybrid (RRF, no reranker) | 0.7500 | 0.5340 | 0.5665 |
| E5-small + GTE reranker | 0.7917 | 0.6222 | 0.6393 |
| E5-small + Jina v2 (CC BY-NC 4.0) | 0.7708 | 0.6285 | 0.6465 |
| Snowflake Arctic v2 + Jina v2 | **0.8542** | **0.6517** | **0.6815** |

**Gold Retrieval (201 queries)**

| Mode | Hit@5 | MRR | nDCG |
| --- | --- | --- | --- |
| Lexical only | 0.8955 | 0.8558 | 0.8429 |
| E5-small hybrid (RRF, no reranker) | 0.9204 | 0.8633 | 0.8541 |
| E5-small + GTE reranker | **0.9502** | 0.8727 | 0.8690 |
| E5-small + Jina v2 (CC BY-NC 4.0) | 0.9403 | **0.8799** | 0.8760 |
| Snowflake Arctic v2 + Jina v2 | 0.9453 | 0.8784 | **0.8766** |

Result JSONs: `evals/results/v0.5.0-e5-jina-{holdout2,gold}.json` and `v0.5.0-e5-rrf-{holdout2,gold}.json`. Answer-level evaluation was not re-run for v0.5.0; the latest is the v0.4.1 301-case stdio run (DeepSeek 95.7%, Qwen 87.7%, paired difference +8.0 pp, p=0.000717).

## What it does

Evidence-first, bilingual (Turkish / English) Path of Exile 2 item, boss and mechanics mentor. Paste an item copied from the game (`Ctrl+C`) and ExileMentor explains it line by line: resolves the base type, matches every mod to datamined game data with tier, roll ranges and **cited evidence passages**; ask about a boss or encounter and it returns structured wiki facts with source revision citations. Built for Path of Exile 2 **1.0** (*Conquerors of Wraeclast*), with a refresh/staleness system for new leagues.

**Bundled data:** 271 documents / 1,923 chunks / 138 boss records · 4,451 Turkish entity names · 1,701 Turkish mod/stat templates aligned to 1,626 RePoE mods · 430-term glossary + 68 concept cards · RePoE `1.0.0.5.3`, poe2db `1.0.0C`, wiki snapshot 2026-12-19 (207 raw pages → 202 wiki docs).

### What can I ask?

| You paste / ask | Tool | You get back |
| --- | --- | --- |
| An item copied in game (`Ctrl+C`, EN or TR) | `explain_item` | Line-by-line mods with tier, roll range, concept explanation and cited evidence |
| "How do I beat Count Geonor? What are his resistances?" | `get_boss_guide` | Structured boss facts + cited wiki passages; missing fields flagged, never guessed |
| "Why does my shield recharge only after I stop taking hits?" | `search_knowledge` | Ranked wiki/glossary evidence with page, section and licence |
| "Which trade filters should I search for this ring?" | `generate_trade_query` | Offline filters with stat id, tier and minimum value (no live prices) |
| "Which mods can roll on a Gold Ring at item level 80?" | `get_mod_pool` | Tiered mod pool for that base, with roll ranges and required levels |
| "Which patch is this data from?" | `get_data_status` | Dataset version, timestamps, counts and freshness of every layer |

### MCP tools (13)

| Tool | What it does |
| --- | --- |
| `explain_item` | Bilingual line-by-line item explanation: base, per-base tier, roll ranges, concept cards, profile fits, unmatched reasons, cited evidence. English and Turkish clipboard items. |
| `get_boss_guide` | Structured boss/encounter/act record (damage types, resistances/weaknesses, abilities, phases, locations, preparation, drops, version caveats) + cited passages. Missing fields are never guessed. |
| `generate_trade_query` | Offline Trade/Merchant filters from item text: `exact`, `upgrade` or `similar` mode with stat ids, tiers, min values and dropped mods. |
| `evaluate_merchant_value` | Offline Merchant-tab value score (0–100) from per-base tiers, synergy rules and open affixes; verdict + craft hint. No live prices. |
| `suggest_crafting_path` | Offline crafting path from open prefix/suffix slots and spawn pools; resolves Turkish or English `target_stat`; reports probabilities only when weights exist. |
| `compare_items` | Two-item comparison: shared mods with value/tier deltas, unique lines, property diffs, explicit weapon physical DPS. |
| `parse_item` | Raw clipboard text → structured item, resolved base, mod matches with tier/family size/roll ranges and explicit `unmatched_reason`. |
| `search_game_data` | FTS5 search over base items, uniques, gems, keywords, item classes and mods; Turkish queries match directly and expand via glossary + name maps. |
| `search_knowledge` | Hybrid BM25 + dense retrieval (RRF) over wiki mechanics, bosses and glossary: section-aware ranking, canonical query bridge, contextual chunk headers, optional reranker; explicit `lexical_only` degradation. |
| `get_entry` | Look up one record by id, English or Turkish name (base item, unique, gem, keyword, class, mod, boss). Never guesses: returns candidates instead. |
| `get_mod_pool` | Mods that can spawn on a base item by generation type, with tiers, required level, roll ranges and stats; filters for item level, generation, `contains`, max tier. |
| `manage_build_profile` | Local build profiles (class, ascendancy, level, main skill, priorities, tags) accepting Turkish or English; feeds item notes. |
| `get_data_status` | Dataset version, timestamps, row counts, knowledge-corpus status and a freshness summary of all static layers. |

Plus MCP resources (`exile-mentor://data/status`, `exile-mentor://glossary/tr-en`, `exile-mentor://knowledge/sources`) and prompts (`item-coach`, `compare-two-items`, `mechanic-tutor`, `boss-coach`). All data tools are annotated read-only and return structured JSON.

## Quick start

Requires **Python 3.11+**; network only for the first data setup.

```powershell
pipx install exile-mentor-mcp    # or: pip install --user exile-mentor-mcp
exile-mentor setup               # checksum-verified data pack, or local RePoE/wiki build fallback
exile-mentor mcp-config          # copy/paste JSON for Claude Desktop, Cursor, etc.
exile-mentor ui                  # local web UI at http://127.0.0.1:8766/
exile-mentor doctor              # one-screen health check with fix hints
```

`setup` prefers a checksum-verified GitHub Release data pack (game kernel + lexical corpus) and falls back to downloading RePoE JSON and building locally from the bundled wiki snapshot. The UI is dependency-free, binds to localhost and never sends item text to a model or network. The server contains no LLM: deterministic facts, boss records, citations and localized summaries come from ExileMentor; the MCP client's model writes the conversational answer.

**Core install vs hybrid retrieval.** The core install is **lexical-only by design** (FTS5/BM25, no model download, no API key, `mode="lexical_only"`). Hybrid retrieval adds ONNX dense embeddings, LanceDB vectors, RRF fusion and the optional reranker through the opt-in `[rag]` extra:

```powershell
pip install "exile-mentor-mcp[rag]"        # or: pipx install "exile-mentor-mcp[rag]"
exile-mentor setup --with-embeddings       # verified data pack + dense knowledge rebuild
exile-mentor doctor                        # rag_extra: ok, knowledge: mode hybrid
exile-mentor eval --suite retrieval --retrieval-mode hybrid
```

`setup --with-embeddings` checks `[rag]` first (non-zero exit + install hint if missing), keeps `exile_mentor.sqlite`, reuses a matching hybrid corpus, rebuilds `knowledge.sqlite` + `vectors/` otherwise, and preloads the embedding model before replacing an existing index. Manual equivalent: `exile-mentor build-knowledge --offline`; add `--with-reranker` to cache the default quantized `bge-reranker-v2-m3`.

## Models & licenses

| Model | Role | License |
| --- | --- | --- |
| `multilingual-e5-small` (build: `-base` / `-large`) | default embedding, 118 MB quantized ONNX, 384 dims | MIT / Apache-2.0 (ONNX export) |
| `snowflake-arctic-embed-m-v2.0` | optional embedding, 768 dims | Apache-2.0 |
| `bge-reranker-v2-m3` | **default** reranker | Apache-2.0 |
| `gte-multilingual-reranker-base` | optional reranker | Apache-2.0 |
| `jina-reranker-v2-base-multilingual` | optional reranker | **CC BY-NC 4.0 — non-commercial use only** |

Selection is opt-in via `EXILE_MENTOR_EMBEDDING_MODEL` / `EXILE_MENTOR_RERANKER_MODEL` (or `--model`); defaults stay `multilingual-e5-small` + `bge-reranker-v2-m3`. Jina Reranker v2 requires Jina AI attribution, is not OSI open source, and needs a separate licence for commercial use — use BGE or GTE instead. Data licences: RePoE datamined GGG data; PoE2 Wiki and poe2db `/tr/` datasets CC BY-NC-SA 3.0 (attributed, separate files); code MIT. Full table: [NOTICE.md](NOTICE.md).

## Honest limits

- **Labels are project-authored/provisional**; no human judge is available. Answer-level scores use calibrated LLM judges (v0.4.1, not re-run in v0.5.0).
- **Holdout2 is still hard**: 73–85% Hit@5; Turkish colloquial/scenario queries and niche endgame pages are the main misses. Tuned dev splits hitting 100% are overfit references.
- **Hybrid is not always better**: on fresh Holdout2, lexical beat un-reranked hybrid (77.1% vs 72.9%); rerankers change that, but lexical remains the safe default.
- **Boss data is partial by wiki nature**: 138 structured records; per-field coverage is reported and missing fields are explicit (e.g. preparation 3/138, phases 14/138 in the 2026-12-19 snapshot). Infobox lag is surfaced as version-history caveats.
- **Turkish coverage gaps**: 4,451 names (base 2,339, currency 271, gems 1,332, uniques 509); DNT/legacy/quest entries are skipped; 18 poe2db uniques are external matches only. 1,701 mod templates align to 1,626 RePoE mods; ambiguous entries are skipped, unmatched lines report `no_template_match`.
- **No prices, DPS/EHP simulation or drop rates**: trade/merchant/craft tools are deterministic heuristics from item text; use Path of Building for full calculations.
- **First run needs network** for the data pack (wheels exclude the ~182 MB kernel); hybrid needs a one-time model download from Hugging Face. Glama container ships lexical-only.

## Docs & data

- [docs/evaluation.md](docs/evaluation.md) — methodology, metric definitions, full baseline history and limits
- [docs/experiments/](docs/experiments) — dated experiment reports (historical, never rewritten)
- [evals/results/](evals/results) — raw JSON for every run; [evals/gold/](evals/gold) — gold sets
- [docs/architecture.md](docs/architecture.md) · [docs/roadmap.md](docs/roadmap.md) · [docs/release.md](docs/release.md) · [docs/glama.md](docs/glama.md) · [CHANGELOG.md](CHANGELOG.md)
- [NOTICE.md](NOTICE.md) — data and model licences
- CI: `.github/workflows/ci.yml` (Python 3.11–3.13, `[rag]` job, package/data verification; 229 tests) · Pages: `.github/workflows/pages.yml` (this bilingual page) · Release: `.github/workflows/release.yml` (PyPI Trusted Publishing on `v*` tags) · Data freshness: `.github/workflows/data-refresh.yml` (daily check + auto-merge PR)

**v0.5.0** was published on PyPI/GitHub on 2026-12-22 with `exile-mentor-data-0.5.0.zip` (+ `.sha256`, 18,553,995 bytes); Glama v0.5.0 sync is a manual step in [docs/glama.md](docs/glama.md). Code is **MIT** — see [LICENSE](LICENSE).
