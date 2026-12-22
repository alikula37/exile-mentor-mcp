# Wiki tables, version self-query and conflict prompt — ablation (2026-12-22)

Follow-up to the Medium article "Naive RAG'tan Modern Mimariye Adım Adım Geçiş".
Three gaps were identified in ExileMentor and tested one at a time and combined.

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
| **v0** | Baseline (current `main`) | 274 docs / 1,935 chunks (tables stripped) |
| **v1** | (a) wikitables → Markdown in prose corpus | 274 docs / 2,082 chunks (+147) |
| **v2** | (b) explicit version/year self-query filter (on top of a) | same as v1 |
| **v2b** | (b) alone (no tables) | same as v0 |
| **v3** | (c) conflict-resolution rule in MCP `INSTRUCTIONS` + `mechanic-tutor` / `boss-coach` prompts | same as v2 for retrieval |

Implementation notes:

- (a) `clean_wikitext` now replaces balanced `{| ... |}` blocks with small Markdown
  tables using the existing `parse_wikitables` parser. Layout tables (map diagrams,
  arrow-only cells), tables without at least two named columns, and rows beyond the
  first 40 are dropped/truncated. 50 pages contain 120 tables; map-layout tables
  such as Act 1 are dropped, data tables such as Crafting and Resistance are kept.
- (b) `extract_version_query_terms` pulls explicit version tokens (e.g. `1.0.0c`)
  and years from the query; `version_page_allowed` hides `Version …` pages unless
  the query is version-related and, when a version is named, keeps only the
  matching version page. Non-version pages are never filtered. Version pages in the
  corpus: `Version 1.0.0` and `Version 1.0.0c`.
- (c) Global instruction: if sources conflict, prefer the source tied to the newest
  game version or revision, name it, warn that older pages/summaries may lag, and
  never blend contradictory values. Same rule added to the `mechanic-tutor` and
  `boss-coach` prompts. No retrieval code involved.

## Results — Hit@5 / MRR / nDCG@5 (graded nDCG@5 in parentheses)

| Variant | Holdout2 lexical | Holdout2 hybrid | Gold lexical | Gold hybrid |
| --- | --- | --- | --- | --- |
| v0 baseline | 0.7500 / 0.5257 / 0.5508 (0.5645) | 0.7500 / 0.5483 / 0.5726 (0.5980) | 0.8955 / 0.8583 / 0.8452 (0.8257) | 0.9055 / 0.8496 / 0.8423 (0.8281) |
| v1 + tables | 0.7292 / 0.5205 / 0.5411 (0.5589) | **0.7917** / 0.5628 / **0.5921** (0.6148) | 0.8955 / 0.8521 / 0.8417 (0.8234) | 0.9055 / **0.8580** / **0.8496** (0.8370) |
| v2 + self-query (on v1) | same as v1 | same as v1 | same as v1 | same as v1 |
| v2b self-query alone (on v0) | same as v0 | same as v0 | same as v0 | same as v0 |
| v3 + all three | same as v2 | same as v2 | same as v2 | same as v2 |

### Deltas vs baseline

| Variant | Holdout2 lexical | Holdout2 hybrid | Gold lexical | Gold hybrid |
| --- | --- | --- | --- | --- |
| v1 tables | Hit@5 **−2.08 pp**; MRR −0.0052; nDCG −0.0097 | Hit@5 **+4.17 pp** (37→38/48); MRR +0.0145; nDCG **+0.0195** | Hit@5 0; MRR −0.0062; nDCG −0.0035 | Hit@5 0; MRR +0.0084; nDCG **+0.0073** |
| v2b self-query alone | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| v3 all | same as v1 (c has no retrieval effect) | same as v1 | same as v1 | same as v1 |

Hit@1: tables change Holdout2 hybrid 0.4375 → 0.4375, Gold hybrid 0.8209 → 0.8259
(+0.50 pp); lexical unchanged on Holdout2 and −1.00 pp on Gold.

## Why the table change helps hybrid and slightly hurts lexical

- **Hybrid gains** come from pages whose answers live in tables: `Ailment` (which
  ailments exist, associated damage types), `Modifier` (prefix/suffix limit),
  `Ascension trials` / `The Trial of Chaos`, `Crafting` / `Currency item`, `Quality`.
  Example flips on Holdout2 hybrid: `ho2_tr_12` (ailment names) MRR 0.33 → 1.0,
  `ho2_en_10` (prefix/suffix limit) 0.20 → 0.50, `ho2_tr_10` 1.0 → 0.33 (one loss).
  On Gold hybrid 18 queries changed rank, mostly upward (e.g. `oe_en_28` 0.63 → 1.0,
  `oe_tr_35` nDCG 0.18 → 0.53).
- **Lexical regression** is collateral from keyword-dense table rows. Large tables
  such as The Trial of Chaos boons/afflictions or item-quality tables repeat words
  like armour, evasion, energy shield, currency and ailment; BM25 rewards those rows
  and they push focused mechanics pages down. Examples: Holdout2 lexical
  `ho2_tr_14` (Spirit) MRR 0.20 → 0, `ho2_en_14` (Rune) 0.25 → 0; Gold
  `multi_defences` nDCG 0.558 → 0.246 because a Trial of Chaos table chunk ranks
  above the Defences page. There are gains too (`ho2_tr_12` 0 → 0.387,
  `ho2_en_10` 0.25 → 0.33), but they do not outweigh the losses for BM25.
- **Self-query** is neutral on the published sets because none of the 48 Holdout2
  or 201 Gold queries name a version or year. A focused manual check shows the new
  filter works: hybrid search for "What changed in Version 1.0.0?" now returns only
  `Version 1.0.0` chunks (no `Version 1.0.0c`); "1.0.0c" returns only `Version 1.0.0c`;
  generic "patch notes" still allows both; "2026 update" matches no version page.
- **Conflict prompt** cannot move retrieval metrics by construction. The answer-level
  LLM-as-judge run was not repeated here (no judge model access in this environment);
  the rule is covered by unit assertions on `INSTRUCTIONS`, `mechanic-tutor` and
  `boss-coach`.

## Reading and recommendation

- Tables are a clear win for hybrid retrieval (+4.17 pp Hit@5 on Holdout2, +0.73
  nDCG on Gold) and a small loss for lexical-only retrieval (−2.08 pp Hit@5 on
  Holdout2, −0.35 nDCG on Gold).
- The shipped default core install is lexical-only, so keeping table conversion
  unconditionally trades a small default-loss for a larger hybrid gain. Next tuning
  options (not applied here): keep tables only when `[rag]` vectors are built, drop
  or trim very large reference tables (> 20 rows), or keep table rows out of the
  lexical FTS text while indexing them for dense retrieval.
- Self-query is a small, safe metadata improvement with no benchmark footprint
  today; keep it for explicit version/year questions.
- Conflict rule is a generation-side guard; its effect must be measured with
  `exile-mentor eval-answers` when judge models are available.

## Reproduce

- Experiment data dirs and result JSONs were kept outside the repository
  (`%TEMP%/opencode/exile-exp-v0`, `exile-exp-v1`, `exp-results/`).
- Tests: `tests/test_corpus.py` (table conversion + layout-table drop),
  `tests/test_retrieval.py` (version self-query filter),
  `tests/test_mcp_server.py` (conflict rule in instructions/prompts).
