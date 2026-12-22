# Wiki tables, version self-query and conflict prompt — ablation (2026-12-22)

Follow-up to the Medium article "Naive RAG'tan Modern Mimariye Adım Adım Geçiş".
Three gaps were identified in ExileMentor and tested one at a time, combined,
and then tuned where the first table version hurt lexical retrieval.

## Setup

- Corpus: current bundled 2026-12-22 wiki snapshot, built offline with
  `multilingual-e5-small`; same engine database (`1.0.0.5.3` pack).
- Sets: Holdout2 (48 queries) and Gold Retrieval (201 queries), `source="poe2wiki"`.
- Modes: lexical (FTS5/BM25) and hybrid (BM25 + E5-small + RRF, **no reranker** —
  optional reranker models were not cached in this run).
- No gold/holdout/tuning changes. The same eval code was used for every variant.

## Variants

| Version | Change | Corpus |
| --- | --- | --- |
| **v0** | Baseline (tables stripped) | 274 docs / 1,935 chunks |
| **v1** | (a) wikitables → Markdown in prose corpus (max 40 rows) | 274 docs / 2,082 chunks (+147) |
| **v1b** | (a′) same, max **20 rows** per table | 274 docs / 2,073 chunks |
| **v1c** | (a″) max 40 rows, **Markdown table rows excluded from FTS5 text**, kept for dense embeddings | 274 docs / 2,082 chunks |
| **v2** | (b) explicit version/year self-query filter (on v1c) | same |
| **v2b** | (b) alone (on v0) | same as v0 |
| **v3** | (c) conflict-resolution rule in MCP `INSTRUCTIONS` + `mechanic-tutor` / `boss-coach` prompts | retrieval unchanged |

Implementation notes:

- (a) `clean_wikitext` replaces balanced `{| ... |}` blocks with small Markdown
  tables using the existing `parse_wikitables` parser. Layout tables (map diagrams,
  arrow-only cells), tables without at least two named columns, and rows beyond the
  cap are dropped/truncated. 50 pages contain 120 tables; Act 1-style map tables are
  dropped, data tables such as Crafting and Resistance are kept.
- (a″) `fts_chunk_text` removes `Table:` / `| … |` / `| --- |` lines before the FTS5
  insert; dense embeddings still use the full `search_text` with tables, and
  `chunks.text` keeps the Markdown table for quoted evidence.
- (b) `extract_version_query_terms` pulls explicit version tokens (e.g. `1.0.0c`)
  and years from the query; `version_page_allowed` hides `Version …` pages unless
  the query is version-related and, when a version is named, keeps only the
  matching version page (with token boundaries: `1.0.0` does not match `1.0.0c`).
- (c) Global instruction: if sources conflict, prefer the source tied to the newest
  game version or revision, name it, warn that older pages/summaries may lag, and
  never blend contradictory values. Same rule in `mechanic-tutor` and `boss-coach`.

## Results — Hit@5 / MRR / nDCG@5 (graded nDCG@5 in parentheses)

| Variant | Holdout2 lexical | Holdout2 hybrid | Gold lexical | Gold hybrid |
| --- | --- | --- | --- | --- |
| v0 baseline | 0.7500 / 0.5257 / 0.5508 (0.5645) | 0.7500 / 0.5483 / 0.5726 (0.5980) | 0.8955 / 0.8583 / 0.8452 (0.8257) | 0.9055 / 0.8496 / 0.8423 (0.8281) |
| v1 + tables | 0.7292 / 0.5205 / 0.5411 (0.5589) | 0.7917 / 0.5628 / 0.5921 (0.6148) | 0.8955 / 0.8521 / 0.8417 (0.8234) | 0.9055 / 0.8580 / 0.8496 (0.8370) |
| v1b 20-row cap | 0.7292 / 0.5205 / 0.5418 (0.5595) | 0.7708 / 0.5392 / 0.5731 (0.5998) | 0.8955 / 0.8550 / 0.8436 (0.8253) | 0.9104 / 0.8610 / 0.8535 (0.8408) |
| **v1c FTS strips table rows** | **0.7708 / 0.5323 / 0.5607 (0.5748)** | **0.7917 / 0.5767 / 0.6025 (0.6232)** | 0.8905 / 0.8532 / 0.8417 (0.8243) | **0.9104 / 0.8648 / 0.8556 (0.8422)** |
| v2 / v3 (+self-query, +prompt) | same as v1c | same as v1c | same as v1c | same as v1c |
| v2b self-query alone (on v0) | same as v0 | same as v0 | same as v0 | same as v0 |

## Deltas vs baseline (v0)

| Variant | Holdout2 lexical | Holdout2 hybrid | Gold lexical | Gold hybrid |
| --- | --- | --- | --- | --- |
| v1 tables | Hit@5 **−2.08 pp**; nDCG −0.0097 | Hit@5 **+4.17 pp**; nDCG **+0.0195** | Hit@5 0; nDCG −0.0035 | Hit@5 0; nDCG **+0.0073** |
| v1b 20 rows | Hit@5 −2.08 pp; nDCG −0.0090 | Hit@5 +2.08 pp; nDCG +0.0005 | Hit@5 0; nDCG −0.0016 | Hit@5 +0.49 pp; nDCG +0.0112 |
| **v1c FTS strips rows** | Hit@5 **+2.08 pp**; nDCG **+0.0099** | Hit@5 **+4.17 pp**; nDCG **+0.0299**, MRR +0.0284, Hit@1 +2.08 pp | Hit@5 **−0.50 pp**; nDCG −0.0035 | Hit@5 **+0.49 pp**; nDCG **+0.0133**, MRR +0.0152, Hit@1 +1.49 pp |
| v2b self-query alone | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| v3 + all three (v1c base) | same as v1c | same as v1c | same as v1c | same as v1c |

## Why the table change helps hybrid and how the tuning recovered lexical

- **Hybrid gains** come from pages whose answers live in tables: `Ailment` (which
  ailments exist, associated damage types), `Modifier` (prefix/suffix limit),
  `Ascension trials` / `The Trial of Chaos`, `Crafting` / `Currency item`, `Quality`.
  Example flips on Holdout2 hybrid (v1c): `ho2_tr_12` (ailment names) MRR 0.33 → 1.0,
  `ho2_en_10` (prefix/suffix limit) 0.20 → 0.50, `ho2_tr_10` 1.0 → 0.33 (one loss).
  On Gold hybrid 18 queries changed rank, mostly upward (`oe_en_28` 0.63 → 1.0,
  `oe_tr_35` nDCG 0.18 → 0.53).
- **v1 lexical regression** was collateral from keyword-dense table rows: large
  tables (The Trial of Chaos boons/afflictions, item quality) repeat “armour,
  evasion, energy shield, currency, ailment”; BM25 rewarded those rows and pushed
  focused mechanics pages down (`multi_defences` nDCG 0.558 → 0.246, `ho2_tr_14`
  Spirit MRR 0.20 → 0, `ho2_en_14` Rune 0.25 → 0).
- **v1b (20-row cap)** trimmed only 9 chunks (three huge tables) and was a mixed
  trade: Gold hybrid improved over v1 (nDCG 0.8496 → 0.8535) but Holdout2 hybrid
  dropped back to 0.7708 and lexical stayed below baseline. It did not address the
  cause (rows competing in BM25).
- **v1c (FTS exact-match leg ignores table rows, dense leg still embeds them)** fixed
  the trade-off: lexical no longer sees keyword-dense table rows, while dense
  retrieval and the cited `chunks.text` keep them. Holdout2 lexical rose above
  baseline (+2.08 pp Hit@5, +0.0099 nDCG) — likely because table blocks still split
  and anchor chunks/pages and table-only chunks match through their page/section
  header. Gold lexical is −0.50 pp Hit@5 (1 question; 0.8955 → 0.8905) and −0.0035
  nDCG, within one-query noise. Hybrid is the best of every variant on both sets.
- **Self-query** is neutral on published sets because none of the 48 Holdout2 or
  201 Gold queries names a version or year. Manual check: "What changed in Version
  1.0.0?" returns only `Version 1.0.0` chunks (no `Version 1.0.0c`); "1.0.0c"
  returns only `Version 1.0.0c`; generic "patch notes" still allows both; "2026
  update" matches no version page.
- **Conflict prompt** cannot move retrieval metrics by construction. The
  answer-level LLM-as-judge run was not repeated (no judge model access here); the
  rule is covered by unit assertions on `INSTRUCTIONS`, `mechanic-tutor` and
  `boss-coach`.

## Chosen configuration

Keep **v1c + self-query + conflict prompt**:
- table conversion stays on for all builds (max 40 rows; layout tables dropped),
  FTS5 excludes Markdown table rows, dense keeps them;
- no `[rag]`-only gating: v1c already keeps the default lexical install at or above
  baseline on Holdout2 and within one question on Gold, while avoiding two
  incompatible corpus dialects. A 20-row cap is not used (it lost the Holdout2
  hybrid gain).

## Reproduce

- Experiment data dirs and result JSONs were kept outside the repository
  (`%TEMP%/opencode/exile-exp-v0`, `-v1`, `-v1b`, `-v1c`, `exp-results/`).
- Tests: `tests/test_corpus.py` (table conversion, layout-table drop, FTS table-row
  stripping), `tests/test_retrieval.py` (version self-query filter),
  `tests/test_mcp_server.py` (conflict rule in instructions/prompts).
