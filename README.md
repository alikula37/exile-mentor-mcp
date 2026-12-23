<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="ExileMentor MCP icon">
</p>

<p align="center">
  <a href="README.md"><img alt="English README" src="https://img.shields.io/badge/English-README-2ea44f?style=for-the-badge"></a>
  <a href="README.tr.md"><img alt="Türkçe README" src="https://img.shields.io/badge/T%C3%BCrk%C3%A7e-README-cd3038?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="https://alikula37.github.io/exile-mentor-mcp/"><img alt="Interactive demo" src="https://img.shields.io/badge/%F0%9F%8C%90%20Demo-Try%20in%20your%20browser-e0aa4a?style=for-the-badge"></a>
  <a href="https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp"><img alt="Glama MCP server quality score" src="https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp/badges/card.svg" height="56"></a>
  <a href="https://alikula37.github.io/exile-mentor-mcp/"><b>Bilingual page — one-click English / Türkçe switch, in-browser demo and interactive score bars</b></a>
</p>

<h1 align="center">ExileMentor MCP</h1>

<p align="center"><b>Your AI app, now a Path of Exile 2 mentor.</b><br>
Paste an item. Ask about a boss. Get a source-cited answer — inside Claude Desktop or Cursor (MCP), in your terminal (CLI), or on its own local web page.<br>
One PyPI package · 13 MCP tools · one verified offline data pack · Turkish + English · no API key.</p>

> Independent community project. This product isn't affiliated with or endorsed by Grinding Gear Games in any way. Path of Exile and Path of Exile 2 are trademarks of Grinding Gear Games Limited.

## Try the browser demo (no install)

[**Open the interactive page →**](https://alikula37.github.io/exile-mentor-mcp/) — one click switches between English and Türkçe. The Item Bench and Boss picker are a browser demo, not the MCP server; the real 13-tool MCP server needs the install below.

- **One Try box (browser demo):** the item bench and boss picker are a small JavaScript copy running in your browser on four sample items and six boss records; the 13-tool catalogue sits beside them. Open it when you want to play — the first screen stays text-first: the tagline spans the top, with the 85.4% score card beside it.
- **The Item Bench — really interactive:** pick one of four real clipboard items, edit any number, or press **Low roll / Perfect roll**. Every matched mod, tier, roll range and the offline value score re-renders instantly (`explain_item` + `evaluate_merchant_value` in a tiny in-page engine — no server, no API key, no AI model). On the default Gold Ring, *Low roll* takes the score from 97 to 30 and flips T1 Life to T8.
- **Boss picker:** switch between six real boss records and see damage types, resistances, phases, cited wiki passages and explicit "not in the data" fields.
- **Full scoreboard:** one headline score in the hero, then every tested setup with a Hit@5 / MRR / nDCG@5 switch — and the deeper evidence, progression and method in collapsible sections.
- **Glama:** the listing is linked in the footer; Glama's own "Try in browser" page is a temporary developer test page (raw tool output), not a chatbot.

### Three commands to your first answer

```powershell
pipx install exile-mentor-mcp   # 1 · install the PyPI package (Python 3.11+)
exile-mentor setup              # 2 · download + verify the offline data pack (~19 MB)
exile-mentor mcp-config         # 3 · paste the printed block into Claude Desktop / Cursor
# no AI app?  exile-mentor ui   → local web page at http://127.0.0.1:8766/
```

## Scorecard (v0.6.0)

| What is measured | Latest score | How it is measured |
| --- | --- | --- |
| **Search — Holdout2 (hard test)** | **Hit@5 85.4% · MRR 0.656 · nDCG@5 0.682** — default combination: Arctic v2 + Jina v2 | 48 hard, open-ended questions locked before tuning; 274-document / 2,082-passage build; 2026-12-23 |
| **Search — Holdout2, Apache-2.0 alternative** | Hit@5 85.4% · MRR 0.638 · nDCG@5 0.663 (Arctic v2 + GTE re-ranker) | same build; use this instead of Jina for commercial deployments |
| **Search — Gold (broad set)** | **Hit@5 94.5% · MRR 0.887 · nDCG@5 0.880** (Arctic v2 + GTE; Arctic v2 + Jina v2: MRR 0.885, nDCG 0.880) | 201 questions: 99 hand-written + 30 template-generated + 72 open-ended; many easier, so higher than Holdout2 |
| **Automated checks** | **100%** item facts (26 cases) · boss fields exact, value F1 1.000 (55 bosses × 4 fields) · says "not in my data" instead of guessing (abstention) 15/15 · every claim tied to a cited source (grounding) 1,328/1,328 checks · Turkish output 55 × 9 checks | repeatable run of `exile-mentor eval` |
| **AI-graded answers (LLM-as-judge)** | **95.7%** DeepSeek answers · **87.7%** Qwen answers | v0.4.1: 301 questions × 2 AI models answering through a real local MCP connection (stdio), graded by separate AI judges; **not re-run in v0.6.0** |
| **Overall project score (our own formula)** | **94.96%** keyword-only search / **95.18%** keyword + meaning search | v0.4.2 inputs, **not recomputed for v0.6.0**; project-chosen weights (45% facts, 35% search quality across all 201 questions, 20% trust checks) — not an industry benchmark; see [docs/evaluation.md](docs/evaluation.md) |

**How we pick the numbers:** every search figure is measured on the same 274-document / 2,082-passage build (v0.6.0, 2026-12-23). The shipped defaults are **Snowflake Arctic Embed v2.0** (Apache-2.0, 768-number vectors) and **Jina Reranker v2** (CC BY-NC 4.0, non-commercial use only; this is a non-commercial community project). Holdout2 is the harder 48-question test, so its scores are lower than the broader 201-question Gold set — both are shown. The Apache-2.0 alternative **Arctic v2 + GTE** matches the default on Hit@5 and is nearly equal on Gold nDCG; for commercial use switch via `EXILE_MENTOR_RERANKER_MODEL=gte-multilingual-reranker-base`. All answer keys are written by the project, not an outside panel.

## Step-by-step score progression

Every release is an experiment: record a starting score, change one thing, tune on practice questions, score the locked hard test once, publish the raw results. Scores are **Holdout2 Hit@5** unless noted, and the two modes are keyword-only search vs keyword + meaning search (hybrid).

| Step | Change | Holdout2 keyword-only | Holdout2 keyword + meaning | Other measured effect |
| --- | --- | --- | --- | --- |
| **v0.4.1 — starting point** | First locked Holdout2 baseline (`c0d88d1`), 254 documents / 1,856 passages | 66.7% · nDCG 0.448 | 58.3% · nDCG 0.393 | Overall project score ~92.9% |
| **v0.4.2 — second tuning round** | No new AI model: stricter game-version/topic filtering, no stray glossary matches, up to 8 extra related search terms, 13 new short explainer cards (55→68), 430-term English↔Turkish glossary | **77.1%** · nDCG 0.552 (**+10.4 points**) | **72.9%** · nDCG 0.547 (**+14.6 points**) | Overall 94.96% / 95.18%; legacy 72 open-ended 59.7→77.8% keyword, 68.1→79.2% hybrid |
| **v0.5.0 — keyword search only** | 1,923-passage build; keyword search (FTS5/BM25) | 72.92% · nDCG 0.5427 | — | Gold 201: Hit@5 89.55% · nDCG 0.8429 |
| **v0.5.0 — E5-small keyword + meaning (RRF)** | Meaning-based search added, no re-ranker | — | 75.00% · nDCG 0.5665 | Gold: 92.04% · nDCG 0.8541 |
| **v0.5.0 — E5-small + GTE re-ranker** | Offline re-ranker over the top 25 candidates | — | 79.17% · nDCG 0.6393 | Gold **Hit@5 95.02%** · nDCG 0.8690 |
| **v0.5.0 — E5-small + Jina v2 re-ranker** | Same slot, Jina Reranker v2 (CC BY-NC 4.0) | — | 77.08% · nDCG 0.6465 | Gold 94.03% · **MRR 0.8799** · nDCG 0.8760 |
| **v0.5.0 — Arctic v2 + Jina v2 re-ranker** | Snowflake Arctic v2 (768-number vectors) + Jina v2 | — | 85.42% · MRR 0.6517 · nDCG 0.6815 | Gold 94.53% · nDCG 0.8766 |
| **v0.6.0 — keyword search only** | Refreshed 2026-12-22 snapshot (274 docs / 2,082 passages); wikitables → Markdown for dense retrieval, table rows excluded from FTS5; version/year self-query filter; source-conflict prompt rule | 77.08% · nDCG 0.5607 | — | Gold 201: Hit@5 89.05% · nDCG 0.8417 |
| **v0.6.0 — Arctic v2 keyword + meaning (RRF)** | Default embedding Arctic v2 (Apache-2.0), no re-ranker | — | 81.25% · nDCG 0.6257 | Gold: 93.53% · nDCG 0.8712 |
| **v0.6.0 — Arctic v2 + GTE re-ranker** | Apache-2.0 alternative | — | 85.42% · MRR 0.6378 · nDCG 0.6632 | Gold Hit@5 94.53% · MRR 0.8871 · nDCG 0.8802 |
| **v0.6.0 — Arctic v2 + Jina v2 re-ranker** | **Shipped default combination** (Jina CC BY-NC 4.0; non-commercial project) | — | **85.42%** · MRR **0.6562** · **nDCG 0.6816** | Gold 94.53% · MRR 0.8847 · nDCG 0.8801 |

> **Reading the numbers:** Holdout2: the right page lands in the top 5 for **77.1–85.4%** of questions across the v0.6.0 setups (best 85.4%). Practice sets were tuned to 100%, so they measure memorisation. Holdout2 was locked before tuning and scored once per change set; v0.6.0 uses a larger corpus, so compare within a version. Hybrid search is not always better: on v0.6.0 Arctic RRF beats keyword-only (81.25% vs 77.08%). Answer keys are written by the project team, not independent reviewers. Full history: [docs/experiments/2026-12-17-open-ended-phase2.md](docs/experiments/2026-12-17-open-ended-phase2.md), [docs/experiments/2026-12-22-jina-v2-reranker.md](docs/experiments/2026-12-22-jina-v2-reranker.md), [docs/experiments/2026-12-22-tables-selfquery-prompt-ablation.md](docs/experiments/2026-12-22-tables-selfquery-prompt-ablation.md) and [docs/experiments/2026-12-23-v1c-model-matrix.md](docs/experiments/2026-12-23-v1c-model-matrix.md).

### How we build and score it

1. **Write the test sets** — the hard test: 48 hard open-ended questions locked before tuning; the broad set: 201 questions (99 hand-picked, 30 templated, 72 open-ended); two practice sets (36 + 60) used only for tuning.
2. **Measure before changing** — record keyword-only and hybrid scores on the practice sets and, when no models change, on the 48-question hard test.
3. **Change one thing, tune on practice** — synonyms, short mechanics explainers, question rewriting, a re-ranker or a new meaning-search model, one at a time. Tuning only ever sees the practice sets, never the locked test.
4. **Check the locked test once, then check nothing broke** — score Holdout2 once after the change; straightforward-question scores, citations, item/boss facts, "not in my data" answers and source checks must not go down.
5. **Publish every result** — every run saves raw JSON to [`evals/results/`](evals/results) and a dated report to [`docs/experiments/`](docs/experiments); the automated build check (CI) re-runs the baseline on Linux.

## Score glossary (plain language)

- **Hit@5 (top-5 hit rate)** — share of questions where a right wiki page appears in the top 5 results. 85.4% on Holdout2 = 41 of 48 questions.
- **MRR (first-hit rank)** — how close to #1 the first right page lands: 1.0 = always first; 0.65 ≈ usually around 2nd.
- **nDCG@5 (ranking quality)** — a 0-to-1 score for how well the whole top 5 is ordered: right pages nearer the top score closer to 1.0; stricter than Hit@5.
- **Holdout2 (hard test) vs Gold set (broad test)** — Holdout2 is 48 questions locked before any tuning and scored once per change; Gold is 201 project-written questions (many easier), used to catch regressions. "Gold" is just the set's name — it is not a perfect, human-verified gold standard.
- **Keyword search, hybrid search, embeddings, re-ranker, RRF** — keyword search matches the words you typed and needs no AI model. Hybrid search adds embeddings (a model that turns text into number lists so search can match meaning) and can use a re-ranker (an optional second model that re-orders the best 25 candidates). RRF is the formula that merges both result lists.
- **Abstention and grounding** — saying "this data is missing" instead of guessing, and tying every statement to a cited source page. Both are checked automatically.
- **AI-graded answers (LLM-as-judge)** — two AI models (DeepSeek, Qwen) answered 301 typical questions and separate AI judges graded the replies; 95.7% is DeepSeek's pass rate from v0.4.1 (not re-run for v0.6.0). The overall project score is the project's own mix of facts, search quality and trust checks — a project yardstick, not an industry benchmark.
- **MCP and MCP client; CLI; RAG** — MCP is a standard way for AI chat apps (Claude Desktop, Cursor, etc.) to call outside tools; the "MCP client" is simply the AI chat app you already use, and it writes the conversational reply. CLI = command-line tool. RAG = looking things up before answering instead of relying on the model's memory.

## Latest search scores (v0.6.0)

Current offline data build: **274 source documents / 2,082 text passages ("chunks") / 141 boss records** (205 wiki + 69 glossary documents; wikitables converted to Markdown for dense retrieval and excluded from FTS5). Default embedding model **`snowflake-arctic-embed-m-v2.0`** (Apache-2.0, 768-number vectors), default re-ranker **`jina-reranker-v2-base-multilingual`** (CC BY-NC 4.0, non-commercial use; this project is non-commercial). Columns: Hit@5 (top-5 hit rate) / MRR (first-hit rank) / nDCG@5 (ranking quality).

**Holdout2 — 48 locked unseen questions**

| Setup | Hit@5 | MRR | nDCG@5 |
| --- | --- | --- | --- |
| Keyword search only | 0.7708 | 0.5323 | 0.5607 |
| Arctic v2 keyword + meaning search (RRF, no re-ranker) | 0.8125 | 0.5951 | 0.6257 |
| Arctic v2 + GTE re-ranker (Apache-2.0 alternative) | 0.8542 | 0.6378 | 0.6632 |
| **Arctic v2 + Jina v2 re-ranker (default; CC BY-NC 4.0)** | **0.8542** | **0.6562** | **0.6816** |

**Gold set — 201 broad questions**

| Setup | Hit@5 | MRR | nDCG@5 |
| --- | --- | --- | --- |
| Keyword search only | 0.8905 | 0.8532 | 0.8417 |
| Arctic v2 keyword + meaning search (RRF, no re-ranker) | 0.9353 | 0.8798 | 0.8712 |
| Arctic v2 + GTE re-ranker (Apache-2.0 alternative) | **0.9453** | **0.8871** | **0.8802** |
| **Arctic v2 + Jina v2 re-ranker (default; CC BY-NC 4.0)** | **0.9453** | 0.8847 | 0.8801 |

Raw results: `evals/results/v0.6.0-{lexical,arctic-rrf,arctic-gte,arctic-jina}-{holdout2,gold}.json` plus partial Holdout2 rows `v0.6.0-e5-{gte,jina}-holdout2.json` (the v0.5.0 E5-small + re-ranker Gold numbers are kept in the dated reports). The AI-graded answer test was not re-run for v0.6.0; the latest is the v0.4.1 run — DeepSeek 95.7%, Qwen 87.7%, an 8.0-point gap that is statistically significant (p = 0.0007) — over a real local MCP connection.

## What it does

Evidence-first, bilingual (Turkish / English) Path of Exile 2 item, boss and mechanics mentor. Paste an item copied from the game (`Ctrl+C`) and ExileMentor explains it line by line: finds the base type, matches every mod to datamined game data with tier, roll ranges and **cited evidence passages**; ask about a boss or encounter and it returns structured wiki facts with source revision citations. Built for Path of Exile 2 **1.0** (*Conquerors of Wraeclast*), with a freshness tracker for new leagues.

**Bundled data:** 274 source documents / 2,082 passages / 141 boss records · 4,459 Turkish names (base items, currency, gems, uniques) · 1,701 Turkish mod/stat templates aligned to 1,626 RePoE mods · 430-term English↔Turkish glossary + 68 short explainer cards · RePoE `1.0.0.5.3`, poe2db `1.0.0C`, wiki snapshot 2026-12-22 (210 raw wiki pages → 205 wiki documents).

### What can I ask?

| You paste / ask | Tool | You get back |
| --- | --- | --- |
| An item copied in game (`Ctrl+C`, EN or TR) | `explain_item` | Line-by-line mods with tier, roll range, explanation and cited evidence |
| "How do I beat Count Geonor? What are his resistances?" | `get_boss_guide` | Boss facts + cited wiki passages; missing fields flagged, never guessed |
| "Why does my shield recharge only after I stop taking hits?" | `search_knowledge` | Ranked wiki/glossary evidence with page, section and licence |
| "Which trade filters should I search for this ring?" | `generate_trade_query` | Offline filters with stat id, tier and minimum value (no live prices) |
| "Which mods can roll on a Gold Ring at item level 80?" | `get_mod_pool` | Tiered mod pool for that base, with roll ranges and required levels |
| "Which patch is this data from?" | `get_data_status` | Dataset version, timestamps, counts and freshness of every layer |

### MCP tools (13)

| Tool | What it does |
| --- | --- |
| `explain_item` | Bilingual line-by-line item explanation: base, per-base tier, roll ranges, explainer cards, profile matches, why a line could not be matched, cited evidence. English and Turkish clipboard items. |
| `get_boss_guide` | Boss/encounter/act record (damage types, resistances/weaknesses, abilities, phases, locations, preparation, drops, version notes) + cited passages. Missing fields are never guessed. |
| `generate_trade_query` | Offline Trade/Merchant filters from item text: `exact`, `upgrade` or `similar` mode with stat ids, tiers, min values and dropped mods. |
| `evaluate_merchant_value` | Offline Merchant-tab value score (0–100) from per-base tiers, synergy rules and open affixes; verdict + craft hint. No live prices. |
| `suggest_crafting_path` | Offline crafting path from open prefix/suffix slots and spawn pools; resolves Turkish or English `target_stat`; reports probabilities only when weights exist. |
| `compare_items` | Two-item comparison: shared mods with value/tier deltas, unique lines, property diffs, explicit weapon physical DPS. |
| `parse_item` | Raw clipboard text → structured item, resolved base, mod matches with tier/family size/roll ranges and an explicit reason when a line is unmatched. |
| `search_game_data` | Full-text search (SQLite FTS5) over base items, uniques, gems, keywords, item classes and mods; Turkish queries match directly and expand via glossary + name maps. |
| `search_knowledge` | Keyword search (BM25) combined with meaning-based search (embeddings, merged with RRF) over wiki mechanics, bosses and glossary; ranks the best-matching section first, normalises queries through a synonym bridge, gives each passage a heading with its page title and can re-order the top candidates with an optional re-ranker; clearly falls back to keyword-only search (`lexical_only`) when the optional extras are missing. |
| `get_entry` | Look up one record by id, English or Turkish name (base item, unique, gem, keyword, class, mod, boss). Never guesses: returns candidates instead. |
| `get_mod_pool` | Mods that can spawn on a base item by generation type, with tiers, required level, roll ranges and stats; filters for item level, generation, `contains`, max tier. |
| `manage_build_profile` | Saves your own build profiles locally (class, ascendancy, level, main skill, priorities, tags; Turkish or English); the only tool that writes to disk, and only on your machine. |
| `get_data_status` | Dataset version, timestamps, row counts, search-collection status and a freshness summary of all static layers. |

Plus MCP resources (`exile-mentor://data/status`, `exile-mentor://glossary/tr-en`, `exile-mentor://knowledge/sources`) and ready-made prompt templates (`item-coach`, `compare-two-items`, `mechanic-tutor`, `boss-coach`) your AI app can offer as shortcuts. 12 tools only look things up; `manage_build_profile` is the one local writer.

## Quick start

Requires **Python 3.11+**; the internet is only needed for the first data setup.

```powershell
pipx install exile-mentor-mcp    # or: pip install --user exile-mentor-mcp
exile-mentor setup               # downloads and checks the data pack, or builds it locally from raw data
exile-mentor mcp-config          # prints a ready-to-paste settings block for Claude Desktop, Cursor, etc.
exile-mentor ui                  # local web page at http://127.0.0.1:8766/
exile-mentor doctor              # checks everything works, with fix hints
```

`setup` first looks for a checked data pack on GitHub Releases (core game data + keyword-search text) and falls back to building it locally from raw RePoE JSON and the bundled wiki snapshot. The local page only listens on your own computer (localhost) and never sends item text over the network. The server has no AI model of its own: exact facts, boss records, citations and localized summaries come from ExileMentor; the AI chat app you connect writes the conversational reply.

**Basic install vs hybrid search.** The basic install searches by keywords only (SQLite FTS5 / BM25): no AI model download, no API key, `mode="lexical_only"`. Hybrid search adds meaning-based search (ONNX embeddings), a local vector database (LanceDB), rank merging (RRF) and the optional re-ranker through the extra install `[rag]` (the live page shows this as an always-open Hybrid search band under Quick start, with the pipeline diagram, scores, commands and licences):

```powershell
pip install "exile-mentor-mcp[rag]"        # or: pipx install "exile-mentor-mcp[rag]"
exile-mentor setup --with-embeddings       # checked data pack + rebuilds the search collection with meaning vectors
exile-mentor doctor                        # rag_extra: ok, knowledge: mode hybrid
exile-mentor eval --suite retrieval --retrieval-mode hybrid
```

In plain terms, `setup --with-embeddings` checks the `[rag]` pieces first (non-zero exit + install hint if missing), keeps `exile_mentor.sqlite`, reuses a matching hybrid collection, rebuilds `knowledge.sqlite` + `vectors/` otherwise, and loads the meaning-search model before replacing an existing index. Manual equivalent: `exile-mentor build-knowledge --offline`; add `--with-reranker` to cache the default `jina-reranker-v2-base-multilingual` re-ranker (or set `EXILE_MENTOR_RERANKER_MODEL` to `gte`/`bge` for Apache-2.0).

**When the game updates.** The data pack is a snapshot tied to a game version (v0.6.0: RePoE `1.0.0.5.3`, wiki snapshot 2026-12-22). The project's **daily GitHub Action** (`.github/workflows/data-refresh.yml`, 04:17 UTC) checks RePoE, poe2db and the wiki; when a layer is stale it refreshes it, runs the tests and opens a pull request that merges after checks pass — the next release publishes a fresh data pack. Your install warns you when it falls behind: `exile-mentor refresh --check` (online upstream check), `doctor` and the MCP tool `get_data_status` (freshness/staleness), and `exile-mentor setup` tells you when a newer data pack exists (run `exile-mentor setup --force` to install it). Queries keep working offline in the meantime.

## Models & licences

| Model | Role | Licence (plain terms) |
| --- | --- | --- |
| `snowflake-arctic-embed-m-v2.0` | **default** meaning-search model, 768-number vectors (Apache-2.0) | Apache-2.0 — free to reuse with credit |
| `multilingual-e5-small` (also `-base` / `-large`) | optional meaning-search model, 118 MB compact ONNX, 384-number vectors | MIT model / Apache-2.0 ONNX export — free to reuse with credit |
| `jina-reranker-v2-base-multilingual` | **default** optional re-ranker | **CC BY-NC 4.0 — non-commercial use only, credit to Jina AI required** |
| `gte-multilingual-reranker-base` | optional Apache-2.0 re-ranker (recommended for commercial use) | Apache-2.0 — free to reuse with credit |
| `bge-reranker-v2-m3` | optional Apache-2.0 re-ranker | Apache-2.0 — free to reuse with credit |

Out of the box hybrid search uses `snowflake-arctic-embed-m-v2.0` + `jina-reranker-v2-base-multilingual`; choose another with `EXILE_MENTOR_EMBEDDING_MODEL` / `EXILE_MENTOR_RERANKER_MODEL` (or `--model`). Jina Reranker v2 is **CC BY-NC 4.0 (non-commercial use only; credit to Jina AI required, not an OSI open-source licence)** and is the default because this is a non-commercial community project; **commercial deployments must set `EXILE_MENTOR_RERANKER_MODEL=gte-multilingual-reranker-base` or `bge-reranker-v2-m3`** (both Apache-2.0) and get a separate licence from Jina AI for any commercial use of Jina v2. Licences in plain terms: code is MIT (free to reuse with credit); PoE2 Wiki and poe2db `/tr/` data are CC BY-NC-SA 3.0 (non-commercial, share-alike, attribution, separate files); RePoE data is datamined from the game (GGG). Full table: [NOTICE.md](NOTICE.md).

## Limits and caveats

- **Answer keys are written by the project team**, not independent human reviewers; no human judge is available. AI-graded answers use AI judges checked against pre-graded examples (v0.4.1, not re-run for v0.6.0).
- **Holdout2 is still hard**: the right page is in the top 5 for 77.1–85.4% of questions across the v0.6.0 setups; Turkish colloquial/scenario questions and niche endgame pages are the main misses. Practice sets scoring 100% only show overfitting (memorisation).
- **Hybrid search is not always better**: without a re-ranker, keyword-only beat hybrid on Holdout2 (77.1% vs 72.9%); re-rankers change that, but keyword-only remains the safe default.
- **Boss data is partial by wiki nature**: 141 records; per-field coverage is reported and missing fields are explicit (preparation and phases are filled for only a minority of records in the 2026-12-22 snapshot). The wiki's summary boxes can lag behind the page text, shown as version notes.
- **Turkish coverage gaps**: 4,459 names (base 2,339, currency 271, gems 1,337, uniques 512); DNT/legacy/quest entries are skipped; 18 poe2db uniques are external matches only. 1,701 mod templates align to 1,626 RePoE mods; ambiguous entries are skipped, unmatched lines report `no_template_match`.
- **No prices, DPS/EHP simulation or drop rates**: trade/vendor/crafting helpers follow fixed rules based on item text and datamined mod pools; use Path of Building for full calculations.
- **First run needs internet** for the data pack (the Python packages leave out the ~182 MB core data); hybrid search needs a one-time download of the search model from Hugging Face. The Glama container ships keyword-only.

## Share

[**X / Twitter**](https://twitter.com/intent/tweet?text=ExileMentor%20MCP%20%E2%80%94%20source-cited%20Path%20of%20Exile%202%20answers%20for%20your%20AI%20app.%20One%20install%2C%20one%20verified%20offline%20data%20pack%2C%2013%20MCP%20tools.&url=https%3A//alikula37.github.io/exile-mentor-mcp/) · [**LinkedIn**](https://www.linkedin.com/sharing/share-offsite/?url=https%3A//alikula37.github.io/exile-mentor-mcp/) · [**Reddit**](https://www.reddit.com/submit?url=https%3A//alikula37.github.io/exile-mentor-mcp/&title=ExileMentor%20MCP%20%E2%80%94%20Your%20AI%20app%2C%20now%20a%20Path%20of%20Exile%202%20mentor) · [**Copy-ready posts & social preview kit**](docs/sharing.md)

<a href="https://alikula37.github.io/exile-mentor-mcp/"><img src="assets/social-preview.png" alt="ExileMentor MCP — Your AI app, now a Path of Exile 2 mentor. Holdout2 Hit@5 85.4%; 274 docs, 2,082 passages, 141 bosses." width="720"></a>

## Docs & data

- [docs/evaluation.md](docs/evaluation.md) — methodology, metric definitions, full baseline history and limits
- [docs/experiments/](docs/experiments) — dated experiment reports (historical, never rewritten)
- [evals/results/](evals/results) — raw results (JSON) for every run; [evals/gold/](evals/gold) — reference question sets
- [docs/sharing.md](docs/sharing.md) — share kit: social preview card, prefilled links, copy-paste posts (EN/TR) and the manual GitHub social-preview step
- [docs/architecture.md](docs/architecture.md) · [docs/roadmap.md](docs/roadmap.md) · [docs/release.md](docs/release.md) · [docs/glama.md](docs/glama.md) · [CHANGELOG.md](CHANGELOG.md)
- [NOTICE.md](NOTICE.md) — data and model licences
- CI: `.github/workflows/ci.yml` (Python 3.11–3.13, `[rag]` job, package/data verification; 246 tests) · Pages: `.github/workflows/pages.yml` (this bilingual page) · Release: `.github/workflows/release.yml` (PyPI Trusted Publishing on `v*` tags) · Data freshness: `.github/workflows/data-refresh.yml` (daily check + auto-merge PR)

**v0.5.0** was published on PyPI/GitHub on 2026-12-22 with `exile-mentor-data-0.5.0.zip` (+ `.sha256`, 18,553,995 bytes). **v0.6.0** was published on PyPI/GitHub on 2026-12-23 (Release run `51178136228`, CI run `51178126720`, Pages run `51178126780`): `exile-mentor-data-0.6.0.zip` (+ `.sha256`, 18,632,758 bytes, sha256 `6d367fc5…7dd2`). It packages the highest-scoring combination (Arctic v2 + Jina v2 defaults, v1c table-aware corpus, version self-query, conflict prompt); Glama sync for the latest release remains a manual step in [docs/glama.md](docs/glama.md). Code is **MIT** — see [LICENSE](LICENSE).
