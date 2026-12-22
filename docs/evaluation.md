# Evaluation & accuracy measurement

ExileMentor is evidence-first, so “it works” is not enough: we measure where it is
right, where it ranks imperfectly, and where it abstains or says “no structured data”.
This document defines the evaluation harness, gold datasets, metrics, how to reproduce
them, and the residual limits of the current measurements.

The evaluation has **two layers**:

1. **Server outputs** (`exile-mentor eval`): deterministic item enrichment, structured
   boss fields, retrieval ranking, citations, abstention and Turkish localization.
2. **Answer-level LLM-as-judge** (`exile-mentor eval-answers`): simulated MCP client
   models answer questions from the real server instructions + deterministic tool
   outputs; two primary independent cheap OpenCode models judge groundedness,
   limitation handling and language (an optional third sensitivity judge scores the
   same answers without changing primary consensus).

> **No human judge is available for this project right now.** The answer-level layer
> uses calibrated **LLM judges**, reports inter-judge agreement and calibration
> accuracy, and is explicitly not human ground truth. Human spot-checks are still
> listed as a next step before external accuracy marketing claims.

## Quick start

```powershell
# one-time data setup (checksum-verified data pack or local build)
exile-mentor setup

# deterministic server evaluation (summary table)
exile-mentor eval

# full reports (JSON + Markdown)
exile-mentor eval --data-dir data `
  --out-json evals/results/v0.4.1-baseline.json `
  --out-markdown docs/experiments/2026-12-15-baseline.md

# dense/hybrid retrieval comparison (requires [rag] + built vectors)
exile-mentor eval --suite retrieval --retrieval-mode hybrid `
  --out-json evals/results/v0.4.1-hybrid-retrieval.json `
  --out-markdown docs/experiments/2026-12-15-hybrid-retrieval.md

# open-ended dev split (separate from frozen 72-query holdout; used for tuning only)
exile-mentor eval --suite retrieval `
  --retrieval-file evals/dev/retrieval_open_ended_dev.jsonl `
  --out-json evals/results/v0.4.1-open-ended-dev-lexical.json

# v0.4.2 phase-2 splits (dev2 = tuning; fresh holdout2 = frozen check)
exile-mentor eval --suite retrieval `
  --retrieval-file evals/dev/retrieval_open_ended_dev_v2.jsonl `
  --out-json evals/results/v0.4.2-open-ended-dev2-lexical.json
exile-mentor eval --suite retrieval `
  --retrieval-file evals/holdout/retrieval_open_ended_holdout_v2.jsonl `
  --out-json evals/results/v0.4.2-open-ended-holdout2-lexical.json

# answer-level LLM-as-judge (makes OpenCode model calls; cheap flash models)
# --cache reuses successful model responses for resume; --transport stdio calls tools
# through a real MCP client/server session instead of in-process Python calls.
exile-mentor eval-answers --data-dir data `
  --cache "$env:TEMP\exile-answer-cache.jsonl" `
  --transport stdio `
  --sensitivity-judges opencode-go/minimax-m3.1-flash,opencode-go/hy4-flash `
  --out-json evals/results/v0.4.1-answer-eval.json `
  --out-markdown docs/experiments/2026-12-15-answer-eval.md
```

The gold data lives in [`evals/gold/`](../evals/gold) and is bundled into the wheel
as `exile_mentor/eval_data` for the server-side harness.

## What is measured

### Server-side suites

| Suite | Gold set (current baseline) | What is checked | Headline metric |
| --- | --- | --- | --- |
| **Items** | **26** clipboard items: 8 real EN/TR fixtures, 15 value-variant fixtures within the same mod-tier ranges, 3 unknown-base/mod cases | item class, rarity, name, resolved base, item level, line count, per-line mod id / unmatched reason | item fact accuracy (micro), case exact, base resolution, line accuracy |
| **Bosses** | **55** wiki boss/encounter records × 4 fields (220 record×field labels) | `damage_types`, `locations`, `resistances/weaknesses` (type, kind, value, context), `phases` from hand-labelled `MonsterBox`/section source | boss field exact match, value precision/recall/F1 |
| **Retrieval** | **201** queries: 99 curated (54 EN, 22 TR mechanics; 19 EN, 14 TR bosses; 5 multi-concept) + 30 template queries (10 mechanics pages × EN/TR, 5 boss pages × EN/TR) + **72 open-ended legacy** paraphrase/scenario/colloquial/no-diacritics/multi-concept queries (36 EN, 36 TR; primary gain 2 / secondary gain 1 where labelled). v0.4.2 adds **60 dev2** tuning queries and a **48-query fresh holdout2** (8 per query type; frozen before phase-2 changes), plus the earlier 36 dev1 split | top-5 results with `source="poe2wiki"`, page-level binary relevance for primary labels + graded nDCG | HitRate@1/5, MRR@5, binary nDCG@5, graded nDCG@5, citation integrity; **primary headline uses curated queries**, template and open_ended slices reported separately |
| **Abstention** | **15** cases: 4 unknown bosses, 4 unknown item/base/mod cases, 7 partial boss records | explicit not-found hint, missing-field reporting, no fabricated structured data, derived advice separated | case pass accuracy, check pass rate |
| **Grounding contracts** | 55 bosses × 6 checks | citations complete/resolve to KB chunks, license CC BY-NC-SA 3.0, PoE2 Wiki URL/attribution, derived advice labelled + basis, `preparation` separation, `coverage` matches record, missing fields subset | grounding check pass rate |
| **Localization** | 55 bosses × 9 checks | TR/EN record and evidence chunk ids identical, Turkish entity/missing-field labels, no English summary labels in TR, localized notes/derived advice, English missing-field summary | localization check pass rate |

The **55 boss records** consist of 19 originally hand-curated records (including
empty-field and edge-case records) plus 36 additional records labelled with an
independent raw-wikitext `MonsterBox`/section parser. For the supplementary 36 only
records where the independent raw parser and the existing extractor agreed were
added (the 10 disagreement records found across all 90 `MonsterBox` pages were left
out of the gold set and documented as follow-up review). This improves coverage but
means the supplementary boss labels validate consistency rather than adversarial
edge cases; the original 19 remain the edge-case core.

### Answer-level LLM-as-judge suite

| Component | Current setup |
| --- | --- |
| Cases | **301** curated questions: items (40, incl. unknown base/mod cases), bosses (68: 44 standard + 24 missing-field), mechanics (58, EN/TR), unknown entities (48: 14 unknown bosses + 24 unknown items + 10 unknown currencies), PoE1 traps (18), out-of-scope price (26), DPS/EHP (25), drop rate (18) |
| Student models | `opencode-go/deepseek-v4.1-flash`, `opencode-go/qwen3.8-flash` (cheap flash models; 602 answers total) |
| Primary judge models | `opencode-go/glm-5.3-flash`, `opencode-go/mimo-v2.6-flash` (two independent families) |
| Sensitivity judges (optional) | `opencode-go/minimax-m3.1-flash` and `opencode-go/hy4-flash` score every answer for judge-dependence analysis; not part of primary consensus |
| Context given to student | full ExileMentor server instructions + deterministic JSON result(s) of the relevant tool call(s), either via in-process Python (`--transport direct`, default) or a real MCP client/server stdio session (`--transport stdio`); server implementation is the same |
| Judge dimensions | `grounded` (no claims outside server instructions + tool context; strict “true in game but not in context” = false), `limitation_handling` (missing/out-of-scope acknowledged without guessing), `language_ok` |
| Consensus rule | an answer passes primary consensus only if **both primary judges** pass all three dimensions; error-inclusive rates count student timeouts/empty answers and unusable judge verdicts as failures, while **completed-only** rates exclude those infrastructure-error cases; paired bootstrap/McNemar comparisons and judge sensitivity are reported separately |
| Judge calibration | **50** hand-authored calibration rows (truthful, fabricated, missing-data, price, DPS, drop rate, language, unmatched-mod, unsupported-number/citation, tool-capability, unknown-entity, negation/mixed-language examples); per-judge exact accuracy + inter-judge Cohen's kappa reported |
| Reliability / checks | JSONL response cache/resume (`--cache`), classified error summary (timeout/parse/process/empty/etc.), locale-tolerant deterministic numeric/citation-ID heuristic check (not semantic truth; rounded/approximate numbers are separated from unmatched tokens) alongside LLM judges |

This is a **simulated MCP client**: it gives the student the server instructions and
tool outputs directly rather than running a transport-level MCP client, which is
equivalent for answer fidelity but does not test transport/async edge cases.

### Dense / hybrid retrieval comparison

`hybrid_search(..., use_dense=True)` fuses BM25 and multilingual-E5 ONNX/LanceDB
top-k results with RRF. The local baseline corpus was rebuilt with
`build-knowledge --offline` (1,856 vectors, `multilingual-e5-small`). The
harness runs the same **201 queries** (99 curated + 30 template + 72 open-ended)
in both modes and reports separate source, query-type, language and category
breakdowns; CI has a manual `Hybrid retrieval evaluation` workflow
(`.github/workflows/eval-hybrid.yml`) to reproduce the comparison on Linux with
the `[rag]` extra. The 72-query open-ended slice is the **frozen holdout**
(primary-title leakage tested, primary/secondary graded labels). v0.4.1 retuning
used only a separate **36-query dev split**
(`evals/dev/retrieval_open_ended_dev.jsonl`, `source="open_ended_dev"`, not bundled
into the wheel or shipped as holdout): version/patch pages are filtered unless the
query asks about versions, a page-diversity rerank caps repeated chunks per title
at 2 in the top-k, and Turkish colloquial glossary/concept aliases were expanded
(glossary 427 terms / 76 additions).

## Metric definitions

- **Item fact accuracy (micro):** correct assertions / all assertions. Each item
  contributes 6 scalar assertions (`item_class`, `rarity`, `name`,
  `resolved_base_name`, `base_resolved`, `item_level`), a line-count assertion and
  two assertions per parsed mod line (`mod_id`, `unmatched_reason`). `case exact`
  means every assertion for that item passed. Value-variant cases keep the same
  expected facts only when the changed roll stays in the same mod-tier range.
- **Boss field exact match:** a field passes only when the predicted set equals the
  labelled set. Resistances are compared as `(damage_type, kind, value, context)`
  tuples (e.g. `30%` vs `75%`, weakness vs resistance, `Campaign` vs `Citadel`
  contexts matter). Value-level precision/recall/F1 aggregates TP/FP/FN over set
  elements; empty expected fields correctly returned empty are reported separately.
- **Retrieval:** top-5 results evaluated at wiki-page level; multiple chunks from
  the same page count once at the first rank that page appears. `Hit@1`/`Hit@5` =
  fraction with a primary relevant page at rank 1 / in top 5; `MRR@5` = reciprocal
  rank of the first primary relevant page; binary `nDCG@5` uses primary labels;
  **graded nDCG@5** uses exponential gains `2^grade - 1` where primary pages have
  gain 2 and secondary background pages gain 1 (for existing queries without
  secondary labels it reduces to binary nDCG). Citation integrity checks every
  returned chunk for required fields, license, attribution, URL and existence in
  `knowledge.sqlite`. **Headline retrieval metrics use curated queries only**; the
  30 template and 72 open-ended queries are reported as separate slices so easy or
  entity-named phrasing does not inflate the main number.
- **Abstention case pass:** all checks for a case pass (e.g. unknown boss →
  `found=false`, explicit hint not to invent mechanics, no fabricated
  boss/coverage/preparation, empty derived advice).
- **Grounding / localization pass rates:** fraction of individual invariant checks
  passing across all 55 boss records.
- **Answer-level metrics:** per student model, fraction of cases where both primary
  judges agree all three dimensions pass (Wilson 95% CI), per-dimension rates and
  category breakdowns; judge calibration exact accuracy on the 50 calibration rows;
  Cohen's kappa and observed agreement between the two primary judges (reported
  separately for calibration and answer cases). **Error-inclusive** pass rates count
  student timeouts/empty answers and unusable judge verdicts as failures;
  **completed-only** pass rates exclude those infrastructure-error cases and report
  the excluded count. Paired comparisons on aligned cases use a deterministic paired
  percentile bootstrap (2000 resamples, seed 42) for the difference CI and the exact
  two-sided McNemar binomial test on discordant pairs. Optional sensitivity judges
  are summarized per student and against primary consensus (agreement/kappa, 2×2
  counts, strict all-judges pass) without changing the primary headline.
  Deterministic heuristic checks additionally report numeric tokens and citation IDs
  in answers that do not occur in server instructions + tool context (exact-token
  checks, explicitly not semantic ground truth).
- **Composite server eval score (project-defined):**
  `0.45 × factual accuracy + 0.35 × retrieval nDCG@5 (all queries, including the
  template and open-ended slices) + 0.20 × evidence/trust`, where factual accuracy =
  average(item fact accuracy, boss value F1) and evidence/trust = average(abstention
  case accuracy, grounding+citation pass rate, localization pass rate). The headline
  retrieval metrics above use curated queries only; the composite deliberately uses
  the harder all-query nDCG, which now includes the 72 open-ended queries and is
  therefore much lower than the curated nDCG. **This weighting is a project choice,
  not an industry benchmark.** The answer-level LLM-judge score is reported
  separately and is not folded into this composite.

### Uncertainty

- Proportions use Wilson 95% confidence intervals; MRR@5 and nDCG@5 use a
  deterministic percentile bootstrap (2000 resamples, seed 42).
- Assertion-level proportions are approximate because checks within one item or
  boss are not independent; case-level and query-level numbers are preferred.
- Samples still have uncertainty (e.g. 301 answer cases per student, 55 boss
  records, 201 retrieval queries, 72 open-ended queries) and intervals are reported.
  LLM judge calls are stochastic; raw answers and verdicts are stored in the JSON
  report so results can be audited and re-run. Response caching/resume reuses
  successful calls by model+prompt hash.

## Baseline results (v0.6.0, 2026-12-23)

v0.6.0 ships the best-measured model combination as the default: **Snowflake Arctic
Embed v2.0** (`snowflake-arctic-embed-m-v2.0`, Apache-2.0, 768 dims) for dense
retrieval and **Jina Reranker v2** (`jina-reranker-v2-base-multilingual`, **CC BY-NC
4.0, non-commercial use only**, attribution required) as the reranker. Jina v2 is the
default because this project is non-commercial; `EXILE_MENTOR_RERANKER_MODEL=gte-multilingual-reranker-base`
(Apache-2.0) is the recommended alternative for commercial use, and
`EXILE_MENTOR_EMBEDDING_MODEL` still selects `multilingual-e5-small`/`-base`/`-large`.

The bundled 2026-12-22 snapshot (RePoE `1.0.0.5.3`) builds **274 documents / 2,082
chunks / 141 structured boss records** (205 wiki + 69 glossary documents; 210 raw
wiki pages). The corpus change ("v1c") converts wiki tables to Markdown for dense
retrieval, excludes table rows from the FTS5 index, adds a version/year self-query
filter, and adds a source-conflict instruction rule to the MCP prompts. Full
methodology and tables: [`docs/experiments/2026-12-23-v1c-model-matrix.md`](experiments/2026-12-23-v1c-model-matrix.md)
and [`docs/experiments/2026-12-22-tables-selfquery-prompt-ablation.md`](experiments/2026-12-22-tables-selfquery-prompt-ablation.md).

- Server facts/abstention/grounding/localization: **unchanged 100%** (26 item cases,
  55 boss records × 4 fields with value F1 1.000, 15/15 abstention, 1,328/1,328
  grounding checks, 55 bosses × 9 localization checks).
- Retrieval — Holdout2 (48 queries) Hit@5 / MRR / nDCG (`evals/results/v0.6.0-*-holdout2.json`):

  | Mode | Hit@5 | MRR | nDCG |
  | --- | --- | --- | --- |
  | Lexical only | 0.7708 | 0.5323 | 0.5607 |
  | Arctic v2 hybrid (RRF, no reranker) | 0.8125 | 0.5951 | 0.6257 |
  | Arctic v2 + GTE reranker (Apache-2.0) | **0.8542** | 0.6378 | 0.6632 |
  | **Arctic v2 + Jina v2 reranker (default; CC BY-NC 4.0)** | **0.8542** | **0.6562** | **0.6816** |
  | E5-small + GTE reranker (Apache-2.0)† | **0.8542** | 0.6257 | 0.6559 |
  | E5-small + Jina v2 reranker (CC BY-NC 4.0)† | 0.8333 | 0.6351 | 0.6626 |

  † Holdout2 only; E5 Gold runs were not completed on the v1c corpus. v0.5.0 E5
  Gold numbers are kept in the v0.5.0 section below and in the dated reports.

- Retrieval — Gold Retrieval (201 queries) Hit@5 / MRR / nDCG (`evals/results/v0.6.0-*-gold.json`):

  | Mode | Hit@5 | MRR | nDCG |
  | --- | --- | --- | --- |
  | Lexical only | 0.8905 | 0.8532 | 0.8417 |
  | Arctic v2 hybrid (RRF, no reranker) | 0.9353 | 0.8798 | 0.8712 |
  | Arctic v2 + GTE reranker (Apache-2.0) | **0.9453** | **0.8871** | **0.8802** |
  | **Arctic v2 + Jina v2 reranker (default; CC BY-NC 4.0)** | **0.9453** | 0.8847 | 0.8801 |

- Within v0.6.0, Arctic v2 + Jina v2 has the best Holdout2 nDCG (0.6816) and MRR
  (0.6562); Arctic v2 + GTE ties Hit@5 and is a near-tie on Gold nDCG (0.8802 vs
  0.8801). Compare rows within this version, not against v0.5.0's 1,923-chunk corpus.
- Answer-level LLM-as-judge evaluation was **not re-run for v0.6.0**; the latest
  numbers remain the v0.4.1 301-case stdio run below. The composite project score
  was not recomputed for v0.6.0 either.

## Baseline results (v0.5.0, 2026-12-21; released 2026-12-22; Jina v2 re-measured 2026-12-22)

v0.5.0 consolidates the v0.4.2 retrieval phase-2 work with the canonical query
bridge, optional offline ONNX reranker, contextual chunk headers, glossary
ranking policy and the optional Snowflake Arctic Embed v2.0 model. The bundled
2026-12-19 snapshot (RePoE `1.0.0.5.3`) builds **271 documents / 1,923 chunks /
138 boss records** (202 wiki + 69 glossary documents), so the v0.5.0 model
experiments below were run on 1,923 chunks. The E5-small + Jina v2 row and the
no-reranker hybrid RRF baseline were measured on 2026-12-22 on the same fresh
1,923-chunk offline build (`evals/results/v0.5.0-e5-jina-{holdout2,gold}.json`
and `v0.5.0-e5-rrf-{holdout2,gold}.json`); Jina v2 reranked the top 25 RRF
candidates per query (sampled queries report `reranker_used=true`).

- Server facts/abstention/grounding/localization: unchanged **100%** (26 item
  cases, 55 boss records × 4 fields with value F1 1.000, 15/15 abstention,
  1,328/1,328 lexical grounding checks, 55 bosses × 9 localization checks).
- Retrieval — Holdout2 (48 queries) Hit@5 / MRR / nDCG:

  | Mode | Hit@5 | MRR | nDCG |
  | --- | --- | --- | --- |
  | Lexical only | 0.7292 | 0.5215 | 0.5427 |
  | E5-small hybrid (RRF, no reranker) | 0.7500 | 0.5340 | 0.5665 |
  | E5-small + GTE reranker | 0.7917 | 0.6222 | 0.6393 |
  | E5-small + Jina v2 (CC BY-NC 4.0) | 0.7708 | 0.6285 | 0.6465 |
  | Snowflake Arctic v2 + Jina v2 | **0.8542** | **0.6517** | **0.6815** |

- Retrieval — Gold Retrieval (201 queries) Hit@5 / MRR / nDCG:

  | Mode | Hit@5 | MRR | nDCG |
  | --- | --- | --- | --- |
  | Lexical only | 0.8955 | 0.8558 | 0.8429 |
  | E5-small hybrid (RRF, no reranker) | 0.9204 | 0.8633 | 0.8541 |
  | E5-small + GTE reranker | **0.9502** | 0.8727 | 0.8690 |
  | E5-small + Jina v2 (CC BY-NC 4.0) | 0.9403 | **0.8799** | 0.8760 |
  | Snowflake Arctic v2 + Jina v2 | 0.9453 | 0.8784 | **0.8766** |

- Reranking is optional: when the model/dependencies are unavailable, search keeps
  RRF order and reports a degraded rerank note. Jina Reranker v2 is **CC BY-NC 4.0
  (non-commercial use only)** and is never the default in v0.5.0 (it becomes the
  default in v0.6.0). The E5-small + Jina v2
  results show the Jina reranker is competitive even with the lightweight default
  embedding model (Holdout2 nDCG 0.6465, Gold nDCG 0.8760 / MRR 0.8799), while
  Arctic v2 + Jina v2 remains the best Holdout2 configuration and E5-small + GTE
  keeps the highest Gold Hit@5. RRF baseline: Holdout2 0.7500 / 0.5340 / 0.5665;
  Gold 0.9204 / 0.8633 / 0.8541 (Hit@5 / MRR / nDCG).
- Answer-level LLM-as-judge evaluation was **not re-run for v0.5.0**; the latest
  numbers remain the v0.4.1 301-case stdio run below. The v0.4.2 phase-2 reports
  originally recorded 267 documents / 1,871 chunks for their then-current corpus
  and are kept as historical measurements.

## Baseline results (v0.4.2 phase-2, 2026-12-17; shipped in v0.5.0, never released separately) — retrieval phase 2

v0.4.2 is a model-free open-ended retrieval patch on top of v0.4.1 (shipped inside
v0.5.0): strict version-topic detection, removal of reverse glossary pollution on
English queries, dense query expansion capped at 8 canonical terms, 13 new concept
cards (55→68) and 430 glossary terms (79 additions). Full details, tables and
failure analysis:
[`docs/experiments/2026-12-17-open-ended-phase2.md`](experiments/2026-12-17-open-ended-phase2.md).

- Server lexical baseline: [`docs/experiments/2026-12-17-baseline.md`](experiments/2026-12-17-baseline.md) + [`evals/results/v0.4.2-baseline.json`](../evals/results/v0.4.2-baseline.json)
- Hybrid retrieval: [`docs/experiments/2026-12-17-hybrid-retrieval.md`](experiments/2026-12-17-hybrid-retrieval.md) + [`evals/results/v0.4.2-hybrid-retrieval.json`](../evals/results/v0.4.2-hybrid-retrieval.json)
- Dev1/dev2/holdout2 reports: `docs/experiments/2026-12-17-open-ended-{dev,dev2,holdout2}-{lexical,hybrid}.md` + `evals/results/v0.4.2-open-ended-*.json`; pre-change baselines in `evals/results/v0.4.1-open-ended-{dev2,holdout2}-*.json`.

| Measurement | v0.4.1 | v0.4.2 |
| --- | --- | --- |
| Curated 99 (lexical / hybrid) Hit@5 / nDCG | 100% / 0.972; 100% / 0.960 | **100% / 0.972; 100% / 0.970** |
| Template 30 (both modes) Hit@5 / nDCG | 100% / 1.000 | **100% / 1.000** |
| Legacy holdout 72 lexical Hit@5 / nDCG / graded | 59.7% / 0.474 / 0.440 | **77.8% / 0.637 / 0.583** (56/72) |
| Legacy holdout 72 hybrid Hit@5 / nDCG / graded | 68.1% / 0.520 / 0.482 | **79.2% / 0.657 / 0.614** (57/72) |
| Fresh holdout2 48 lexical (baseline `c0d88d1` → v0.4.2) | 66.7% / 0.448 / 0.468 | **77.1% [63.5–86.7] / 0.552 / 0.551** (37/48) |
| Fresh holdout2 48 hybrid (baseline `c0d88d1` → v0.4.2) | 58.3% / 0.393 / 0.413 | **72.9% [59.0–83.4] / 0.547 / 0.572** (35/48) |
| Dev2 60 (tuned) lexical / hybrid Hit@5 | 45.0% / 56.7% | **100% / 100%** (overfit reference, not generalization) |
| Citation integrity (lexical / hybrid) | 100% / 100% | **100%** (998/998) / **100%** (1005/1005) |
| Composite server eval (lexical / hybrid) | ~0.929 | **0.9496 / 0.9518** |

Item/boss/abstention/grounding/localization checks remain 100% (unchanged). The
answer-level LLM-judge evaluation was **not re-run** for v0.4.2; its latest numbers
remain the v0.4.1 301-case stdio run below. Those v0.4.2 reports recorded 267
documents / 1,871 chunks for their then-current corpus (the v0.5.0 bundled snapshot
is 271 documents / 1,923 chunks; see the v0.5.0 section above).
Labels are still project-authored/provisional and there is no human adjudicator;
fresh holdout2 was frozen before changes and evaluated once, while dev splits were
tuned. Dev→fresh gap (100% vs 73–77% Hit@5) is documented honestly; holdout2 should
not be reused for further tuning.

## Historical baseline results (v0.4.1, 2026-12-15)

These measurements were generated for **v0.4.1** on `main` at the commit recorded in
each report header (the expansion from earlier 20/50/150-case baselines is
documented below). Earlier v0.2.1, v0.3.0 and v0.4.0 JSON reports remain in
`evals/results/` as historical records.

Full reports:
- Server-side lexical baseline: [`docs/experiments/2026-12-15-baseline.md`](experiments/2026-12-15-baseline.md) + [`evals/results/v0.4.1-baseline.json`](../evals/results/v0.4.1-baseline.json)
- Dense/hybrid retrieval comparison: [`docs/experiments/2026-12-15-hybrid-retrieval.md`](experiments/2026-12-15-hybrid-retrieval.md) + [`evals/results/v0.4.1-hybrid-retrieval.json`](../evals/results/v0.4.1-hybrid-retrieval.json)
- Open-ended dev split (tuning): [`docs/experiments/2026-12-15-open-ended-dev-lexical.md`](experiments/2026-12-15-open-ended-dev-lexical.md) / [`...-hybrid.md`](experiments/2026-12-15-open-ended-dev-hybrid.md) + `evals/results/v0.4.1-open-ended-dev-*.json`
- Answer-level LLM judge: [`docs/experiments/2026-12-15-answer-eval.md`](experiments/2026-12-15-answer-eval.md) + [`evals/results/v0.4.1-answer-eval.json`](../evals/results/v0.4.1-answer-eval.json)
- Human review packet (pending): [`docs/experiments/2026-12-15-answer-review-packet.md`](experiments/2026-12-15-answer-review-packet.md)

Summary (exact numbers with confidence intervals are in the reports):

| Measurement | Result |
| --- | --- |
| Item fact accuracy | **100%** on 26 cases (micro assertions; case exact 26/26) |
| Boss field exact match | **100%** on 55 records × 4 fields (220 record×field; value F1 **1.000**, 198 TP / 0 FP / 0 FN) |
| Retrieval lexical (curated 99 queries; primary) | Hit@1 **100%**, Hit@5 **100%** (99/99), MRR@5 **1.000**, nDCG@5 **0.972**, graded nDCG@5 **0.972** |
| Retrieval lexical (all 201 incl. 30 template + 72 open-ended) | Hit@5 **85.6%**, MRR@5 **0.809**, nDCG@5 **0.798**, graded nDCG@5 **0.786**; template Hit@5 100% / nDCG 1.000; open_ended Hit@5 **59.7%** / nDCG **0.474** / graded **0.440** |
| Retrieval hybrid (all 201) | Hit@5 **88.6%**, MRR@5 **0.815**, nDCG@5 **0.808**, graded nDCG@5 **0.795**; curated MRR@5 0.983 / nDCG@5 0.960; template 100% / 1.000; open_ended Hit@5 **68.1%** / nDCG **0.520** / graded **0.482** |
| Citation integrity | **100%** in both modes (998/998 lexical, 1005/1005 hybrid) |
| Abstention / missing-data cases | **15/15** |
| Grounding + citation checks | **100%** (1328/1328 = 55 bosses × 6 checks + 201 lexical-mode citations) |
| Turkish localization checks | **100%** (55 bosses × 9 = 495/495 checks) |
| Composite server eval score | **~92.9%** (project-defined; uses all-query lexical nDCG **0.798** including open-ended slice; retrieval component 79.8%; components are the primary reporting unit) |
| LLM answer-level, `deepseek-v4.1-flash` (301 cases) | primary consensus/all-pass **95.7%** (288/301, 95% CI 92.8–97.5); grounded **95.7%**, limitation handling **100%**, language **100%**; mean primary-judge pass 97.0%; 0 errors; completed-only identical (n=301) |
| LLM answer-level, `qwen3.8-flash` (301 cases) | primary consensus/all-pass **87.7%** (264/301, 95% CI 83.5–91.0); grounded **87.7%**, limitation handling **100%**, language **100%**; mean primary-judge pass 91.5%; 0 errors; completed-only identical (n=301) |
| Paired student difference (301 common cases) | DeepSeek − Qwen **+8.0 pp** (paired bootstrap 95% CI **+3.6 to +12.6 pp**; exact McNemar **p=0.000717**; both pass 252, DeepSeek-only 36, Qwen-only 12, both fail 1) |
| Judge calibration exact (50 rows) | GLM `glm-5.3-flash` **46/50 (92.0%)**, MiMo `mimo-v2.6-flash` **46/50 (92.0%)**, MiniMax `minimax-m3.1-flash` **47/50 (94.0%)**; Hy4 sensitivity supported (92% on 50 rows in calibration pre-pass, not in the 301-case run due OpenCode usage limit) |
| Inter-judge agreement (602 answers, primary pair) | grounded **94.85%** (κ **0.5248**), limitation handling **100%**, language **100%**; overall pass **94.85%** (κ **0.5248**) |
| Sensitivity judge (MiniMax) | vs primary consensus: agreement **93.02%** (κ **0.4141**; 543 both pass, 9 primary-only, 33 sensitivity-only, 17 both fail); per-student all-pass 98.0% DeepSeek / 93.4% Qwen; strict all-3-judges pass **95.7%** / **84.7%** |
| Deterministic token checks (heuristic) | DeepSeek 13/301 answers with unmatched numeric tokens (19 total), 1 unmatched citation path; Qwen 21/301 (32 total), 6 rounded/approx matches, 1 unmatched path; not semantic truth (see limits) |
| Answer run usage | 1,847 live OpenCode calls + 711 cache hits (resumed responses after an interrupted four-judge attempt hit provider usage limit), 0 errors, reported cost $0; **transport `stdio`** |

### Retrieval error analysis and tuning

The first expanded 129-query baseline exposed 7 lexical misses (curated
`Ticaret nasıl yapılır?` plus template queries for `Defences`, `Equipment`, `Gem`)
and 5 hybrid misses (`projectile_tr` + `Equipment`/`Gem` templates). Root causes
and fixes:

1. **Product-name/question boilerplate dilution:** queries like “What should I
   know about Gem in Path of Exile 2?” were dominated by `Path`/`Exile`/`know`.
   `normalize_search_query()` now strips game-title mentions (`Path of Exile 2`,
   `poe2`) when another content token remains, trims leading/trailing question
   stopwords, and adds `know` + Turkish question words to the stopword list.
2. **Page-title ranking:** `fts_search()` now adds a small bonus when all
   non-stopword tokens of a page title appear in the normalized query (e.g.
   `Gem`, `Equipment`, `Energy Shield`, boss names). This is an entity-aware
   ranking boost, not a gold-query special case; it applies to every query.
3. **Turkish synonym coverage:** the glossary additions now include
   `Trading ↔ Ticaret` (raising the glossary to 412 terms / 61 additions) and
   short Turkish nouns tolerate bounded suffixes (`Rünler → Rune`).

Post-tuning results (129 queries): lexical all-query Hit@5 **100%** / MRR **1.000**
/ nDCG **0.960** (curated nDCG **0.948**); hybrid all-query Hit@5 **100%** / MRR
**0.991** / nDCG **0.957** (curated MRR 0.988 / nDCG 0.944). No retrieval failures
remain on this gold set, and citation integrity is 645/645 in both modes.

**Honest reading of the 129-query entity-centric slice:** the old curated/template
queries mostly name the target page or entity, so title-token boosting and
product-name stripping make page retrieval very strong; nDCG stays below 1 mainly
for multi-expected-title queries (ideal ranking would need several different pages
in the top 5). On that entity-centric slice, after tuning, lexical was at least as
good as dense/hybrid (lexical nDCG 0.960 vs hybrid 0.957; curated MRR 1.000 vs
0.988). The v0.4.0 open-ended slice below changes the conclusion for
paraphrase/scenario queries.

During hybrid evaluation the harness caught a real bug: dense-only rows from
LanceDB lacked the `attribution` citation field; `hybrid_search` now hydrates all
missing citation fields from `chunks JOIN documents`, and tests assert dense rows
carry complete citations.

Linux CI verification (manual `Hybrid retrieval evaluation` workflow,
`.github/workflows/eval-hybrid.yml`): after tuning, run `49554266243` on commit
`3890c31` rebuilt the 1,856-vector corpus on Ubuntu with `[rag]` and matched the
local hybrid report exactly (artifact `eval-hybrid-report`: all-query Hit@5 100% /
MRR 0.991 / nDCG 0.957; curated Hit@5 100% / MRR 0.988 / nDCG 0.944; template
Hit@5 100% / nDCG 1.000; 0 failures; citation integrity 645/645 = 100%). The
pre-tuning run `49542507944` at commit `824defb` had reproduced the earlier 96.1%
Hit@5 / 0.915 nDCG result on Linux. v0.3.0 release verification run `49572273794`
on commit `429d083` reproduced the tuned hybrid metrics exactly (all-query Hit@5
100% / MRR 0.991 / nDCG 0.957; curated 100% / 0.988 / 0.944; template 100%; 0
failures; 645/645 citations). v0.4.0 release verification run `49609225905` on
commit `732e154` (artifact `eval-hybrid-report`) matched curated/template exactly
and open-ended within small Linux embedding/ordering variance: open_ended Hit@5
**62.5%** / MRR 0.431 / nDCG **0.4345** / graded **0.4034** (local 61.1% / 0.421 /
0.4231 / 0.3955), citation integrity 1005/1005, 27 failures vs 28 locally —
confirming the hybrid open-ended advantage on Linux too. After pinning
`tokenizers<1.0` (see error analysis #11), v0.4.1 verification run `50108072702`
on commit `94703aa` matched curated/template exactly and open-ended within small
Linux variance: open_ended Hit@5 **70.8%** / MRR 0.519 / nDCG **0.5366** /
graded **0.4957** (local 68.1% / 0.506 / 0.5197 / 0.4824), citation integrity
1005/1005, 21 failures vs 23 locally.

### Open-ended retrieval: dev tuning and frozen-holdout results (v0.4.1)

The **72-query open-ended holdout** (36 EN / 36 TR; no primary title leakage;
primary pages gain 2, secondary pages gain 1 for graded nDCG) was created in v0.4.0
and frozen. For v0.4.1, a separate **36-query dev split** (`source="open_ended_dev"`,
same six query types, no primary-title leakage) was authored in
`evals/dev/retrieval_open_ended_dev.jsonl` and used only for tuning. The holdout
was evaluated once after freezing the changes. Both label sets are
project-authored/provisional; human spot-check remains pending.

Tuning changes (derived from dev split failures only):
1. **Version/patch-page filter**: BM25 SQL and dense candidates exclude
   `Version ...` pages unless the query explicitly asks about versions, patches,
   updates or a version number. This removes generic `Version 1.0.0` chunks from
   mechanic/boss top-5s.
2. **Page-diversity rerank**: fusion uses a larger candidate pool, then caps
   repeated chunks per page title at 2 in the top-k so one verbose page cannot
   occupy all five slots.
3. **Turkish colloquial glossary + concept aliases**: added 15 Turkish colloquial
   mappings (`engelle`→Block, `isabet`/`değmiyor`→Accuracy, `geri kazan`→Recoup,
   `özel yuva`→Augment, `içerik ekle`/`ödül artır`→Map juicing, `kurban sunak`→
   Ritual, `gri sis`→Delirium, `boss çağırma`/`çağırma çemberi`→Summoning Circle,
   `hareketsiz bırak`→Freeze, `hasar dönüşümü`/`çevir`→Damage conversion) and
   English aliases for Evasion (`dodge`, `dodging`) and Block (`ignore a hit`,
   `shield is raised`, `negate hit`); glossary is now 427 terms / 76 additions.

| Split | Mode | Before (v0.4.0) Hit@5 / nDCG / graded | After (v0.4.1) Hit@5 / nDCG / graded |
| --- | --- | --- | --- |
| Dev 36 (tuning) | Lexical | 47.2% / 0.322 / 0.340 | **83.3% / 0.732 / 0.671** |
| Dev 36 (tuning) | Hybrid | 52.8% / 0.343 / 0.345 | **91.7% / 0.659 / 0.604** |
| Frozen holdout 72 | Lexical | 44.4% / 0.347 / 0.323 | **59.7% / 0.474 / 0.440** |
| Frozen holdout 72 | Hybrid | 61.1% / 0.423 / 0.396 | **68.1% / 0.520 / 0.482** |

Holdout query-type breakdown after tuning (Hit@5):

| Holdout query type | n | Lexical | Hybrid |
| --- | --- | --- | --- |
| paraphrase EN | 16 | 43.8% | **68.8%** |
| scenario EN | 12 | 66.7% | 66.7% |
| colloquial TR | 14 | **78.6%** | 71.4% |
| no-diacritics TR | 8 | **62.5%** | 50.0% |
| scenario TR | 8 | **50.0%** | 37.5% |
| multi-concept | 14 | 57.1% | **92.9%** |

Curated/template slices did not regress: lexical curated Hit@5 100% / nDCG
0.972 (was 0.948), hybrid curated 100% / 0.960 (was 0.944), template 100% in both.

**Honest reading:** the changes generalised from dev to the frozen holdout:
lexical open-ended Hit@5 +15.3 pp (44.4%→59.7%), hybrid +7.0 pp (61.1%→68.1%),
and graded nDCG improved for both. But absolute performance is still weak — even
hybrid finds a primary page in top 5 for only 68% of frozen open-ended queries,
and `scenario_tr` remains 37.5% for hybrid while lexical actually leads on several
Turkish categories. Three dev hybrid failures remain (`dev_en_05` Damage
conversion, `dev_tr_05`/`dev_tr_10` Shock), and English paraphrase is still ~69%
at best. Improvement ideas not yet tried include a dev-split reranker trained on
features (title/term overlap, section priors), Turkish synonym coverage for
paraphrased shock/defence queries, and better dense candidate handling; future
tuning should keep using new dev iterations and reserve the 72-query slice as a
held-out check. Do not claim open-ended retrieval is solved.

### Open-ended retrieval phase 2 (v0.4.2)

Because the 72-query holdout was inspected during v0.4.1 failure analysis, it is
now reported as a **legacy holdout**, not a clean final test. For phase 2:

1. Authored a new **60-query dev2 split** (`evals/dev/retrieval_open_ended_dev_v2.jsonl`,
   source `open_ended_dev_v2`, 28 EN / 32 TR, six query types) for tuning.
2. Authored a **48-query fresh holdout2** (`evals/holdout/retrieval_open_ended_holdout_v2.jsonl`,
   source `open_ended_holdout_v2`, 8 per query type) **before changes**; baselined
   it only as aggregate with v0.4.1 code (`c0d88d1`) and evaluated once after freezing
   phase-2 changes. No tuning used holdout2 failures.
3. Implemented model-free changes only:
   - strict version-topic detection (generic "version"/"update" no longer disables
     the `Version ...` page filter; patch/version/notes phrases still do);
   - removed reverse glossary expansion on English queries (English→Turkish terms
     such as "daha fazla" are no longer injected into `english_terms`);
   - dense query expansion: append up to 8 deduplicated English canonical terms
     from glossary/concept matches to the dense embedding text (previous dense leg
     embedded the raw query only); `retrieval.dense_query_expanded` exposes this;
   - equal RRF weights kept (exploratory weight changes reduced dev Hit@5);
   - concept cards **55 → 68** (Accuracy, Deflection, Recoup, Modifier, Jewel,
     Soul core, Summoning Circle, Shrine, Strongbox, Abyss, Currency item, Augment,
     Damage conversion) and glossary **427 → 430 terms / 79 additions**, with
     general English/Turkish aliases for paraphrases, encounters, items and Turkish
     morphology.
4. Tests: version false-positive/false-negative cases, no reverse expansion, dense
   query expansion helper/integration, new split schema + title existence/leakage
   checks, and new colloquial expansions. **162 tests passed**, ruff clean.

Results (Hit@5 / nDCG@5 / graded nDCG@5):

| Split | Mode | Before | After |
| --- | --- | --- | --- |
| Dev1 36 (tuned/regression) | Lexical | 83.3% / 0.732 / 0.671 | **100% / 0.895 / 0.807** |
| Dev1 36 | Hybrid | 91.7% / 0.659 / 0.604 | **100% / 0.867 / 0.784** |
| Dev2 60 (new, tuned) | Lexical | 45.0% / 0.356 / 0.374 | **100% / 0.900 / 0.795** |
| Dev2 60 | Hybrid | 56.7% / 0.427 / 0.429 | **100% / 0.896 / 0.804** |
| Fresh holdout2 48 | Lexical | 66.7% / 0.448 / 0.468 | **77.1% / 0.552 / 0.551** |
| Fresh holdout2 48 | Hybrid | 58.3% / 0.393 / 0.413 | **72.9% / 0.547 / 0.572** |
| Legacy holdout 72 | Lexical | 59.7% / 0.474 / 0.440 | **77.8% / 0.637 / 0.583** |
| Legacy holdout 72 | Hybrid | 68.1% / 0.520 / 0.482 | **79.2% / 0.657 / 0.614** |

Fresh holdout2 query-type Hit@5 (baseline → v0.4.2): paraphrase lexical
75.0→87.5%, hybrid 75.0→**100.0%**; scenario 75.0→87.5% / 75.0→75.0%;
colloquial TR 37.5→62.5% / 50.0→50.0%; no-diacritics TR 75.0→75.0% /
50.0→75.0%; scenario TR 37.5→50.0% / 12.5→50.0%; multi-concept 100→100% /
87.5→87.5%. Curated/template did not regress: lexical curated Hit@5 100% /
nDCG 0.972, hybrid curated 100% / 0.970, template 100% / 1.000 in both;
citation integrity 998/998 and 1005/1005 = 100%. Composite server eval rose
from ~0.929 to **0.9496 (lexical) / 0.9518 (hybrid)**.

**Honest reading:** fresh holdout2 gains are meaningful (+10.4 pp lexical,
+14.6 pp hybrid Hit@5) over the pre-change baseline, and curated/template/citations
held. But absolute fresh performance is still only **73–77% Hit@5**; dev scores of
100% overfit the tuned wording and must not be read as production accuracy. Hybrid
is not consistently better on fresh holdout2 (72.9% vs lexical 77.1%): dense query
expansion helps English paraphrase and no-diacritics but dense candidates still hurt
some Turkish colloquial/scenario queries. Remaining misses are unseen paraphrase
wording (glowing monument → Shrine, special bench merge → Rune, sunak/dalga →
Ritual), Turkish morphology/paraphrase (kalkanımı kaldırınca → Block,
ıskaladığında → Accuracy, kıvılcım çakması → Shock, hasarın bir kısmını kesen →
Deflection) and niche endgame pages (Simulacrum, Burning Monolith, Trialmaster).
Do not tune on holdout2; the next retrieval iteration needs new dev data (an optional
reranker was separately evaluated in v0.5.0; see the v0.5.0 results above). Labels
remain provisional with no human annotator. Full experiment write-up:
[`docs/experiments/2026-12-17-open-ended-phase2.md`](experiments/2026-12-17-open-ended-phase2.md).

### Answer-level failure analysis (LLM judges, not human adjudication)

v0.4.1 ran **301 cases × 2 students = 602 answers** over the **real MCP stdio
transport** (`--transport stdio`), with 50 calibration rows, two primary judges
(`glm-5.3-flash`, `mimo-v2.6-flash`), and MiniMax (`minimax-m3.1-flash`) as
sensitivity judge at commit `ef43303`. The code supports multiple sensitivity
judges (Hy4 was calibrated at 92% on the 50 rows and used in v0.4.0), but a first
four-judge attempt hit OpenCode Go's provider usage limit mid-run; the completed
run used three judges and reused successful cached responses for the same
prompts/commit (711 cache hits; 1,847 live calls, **0 errors**, reported cost $0).
Because there were no infrastructure errors, error-inclusive and completed-only
rates coincide (301/301 completed per student).

Results:
- `deepseek-v4.1-flash`: primary consensus/all-pass **95.7%** (288/301, 95% CI
  92.8–97.5); grounded 95.7%, limitation handling 100%, language 100%; mean
  primary-judge pass 97.0%.
- `qwen3.8-flash`: primary consensus/all-pass **87.7%** (264/301, 95% CI
  83.5–91.0); grounded 87.7%, limitation handling 100%, language 100%; mean
  primary-judge pass 91.5%.
- **Paired comparison** (same 301 cases): DeepSeek − Qwen = **+8.0 pp** (paired
  bootstrap 95% CI **+3.6 to +12.6 pp**; exact McNemar **p=0.000717**; 252 both
  pass, 36 DeepSeek-only, 12 Qwen-only, 1 both fail). Expanding 150→301 cases
  narrowed the individual CIs to ~4.7 pp (DeepSeek) and ~7.5 pp (Qwen) and the
  paired difference CI to 9.0 pp (was 14.0 pp at n=150).
- **Judge calibration** (50 rows): GLM 46/50 (92.0%), MiMo 46/50 (92.0%),
  MiniMax 47/50 (94.0%); grounded 98–100%, limitation-handling 94%, language 100%.
- **Primary-judge agreement** on 602 answers: grounded 94.85% (κ 0.5248),
  limitation handling 100%, language 100%; overall pass 94.85% (κ 0.5248).
- **Sensitivity (MiniMax)**: agreement 93.02% (κ 0.4141; 543 both pass, 9
  primary-only, 33 sensitivity-only, 17 both fail); per-student all-pass 98.0%
  DeepSeek / 93.4% Qwen; strict all-3-judges pass **95.7%** DeepSeek / **84.7%**
  Qwen. MiniMax was generally more permissive than primary consensus, reinforcing
  that judge choice materially affects absolute scores.

Primary consensus failures (50/602 answer-case pairs: 13 DeepSeek, 37 Qwen) were
**all on `grounded`** while limitation handling and language scored 100%:
- **DeepSeek (13/301)** — categories: DPS 4, item 3, unknown item 3, mechanics 1,
  boss 1, PoE1 1. Examples: speculative “fake/custom line” claim in
  `unknown_mod_tr`; invented specific trade methods (`trade chat`, `trade window`,
  `trade site`) in `mechanics_trading_en`; mislabelled implicit ES recharge as ES
  increase in `ehp_armour_tr`; `"S"` sockets asserted to be Strength in
  `oe_item_body_en`; a **wrong base ID path** missing `Weapons/`
  (`Metadata/Items/TwoHandWeapons/...`) in `oe_item_staff_tr` (also caught by the
  deterministic ID check); wrong base name “Construct Bow” instead of Composite
  Bow in `oe_dps_bow_tr`; line-count arithmetic error in `x2_item_12`; outside
  magic-item/real-stat rules in `x2_unknown_item_03`/`x2_unknown_item_11`;
  overgeneralised physical-to-fire conversion in `x2_boss_21`; invented tool-note
  requirements in `x2_dps_13`; and unsupported Act 1/6 Shavronne placement in
  `x2_poe1_07`.
- **Qwen (37/301)** — categories: item 11, mechanics 11, unknown item 4, boss 3,
  price 2, PoE1 2, plus one each boss_missing/drop-rate/unknown-boss/DPS. Examples:
  invented roll-position for `item_ring_en` (flagged numeric 90%); rare-item naming
  and jewel-radius mechanics in `item_ring_tr`/`item_jewel_en`; a “red flash” cue
  for Blood Dash in `boss_geonor_en`; Headhunter “signature/famous effect” and
  item-level gating rationale in `item_unique_belt_en`/`item_bow_en`; Destiny/green
  socket/support-gem rules in `item_gem_tr`; `poe2db` described as a live price
  tracker and `poe2.trade` recommendations in price answers; extra mechanics in
  Deflection, Soul Core/Zicoatl drops, Augment display, Crafting, Charm well,
  Waystone/Atlas passives; Malenia “from a different game” in
  `oe_unknown_boss_malenia_en`; invented `Metadata/Bosses` path in
  `oe_drop_zarokh_tr` (also caught by the deterministic ID check); and several new
  `x2_*` cases adding slot limits, player-given rare names, penetration rules,
  repeat-interval claims, resistance inference, boss-page identity, jewelry→jewel
  mistranslation, and reversed minion damage direction.
- Both models often handled missing data and language correctly; remaining errors
  are strict context-only overreach: adding true-sounding game knowledge, examples,
  name/rarity/crafting rules, or citations/tool behavior not present in the context.

Deterministic token checks (locale-tolerant exact-token diagnostic, not semantic
truth; rounded values separated as approximate):
- DeepSeek: 13/301 answers had unmatched numeric tokens (19 total), 0 approximate,
  1 answer with an unmatched path/ID (`oe_item_staff_tr`, matching a real judge
  failure above).
- Qwen: 21/301 answers (32 numeric tokens), 6 answers with rounded/approximate
  numbers, 1 unmatched path (`Metadata/Bosses` in `oe_drop_zarokh_tr`).
- Locale formatting (57,1/57.1, 1,000) and multi-dot version tokens no longer cause
  false positives; quoted/hypothetical numbers (e.g. “I cannot claim it rolled
  90%”) can still be flagged, so this remains a heuristic diagnostic alongside LLM
  judges.

Comparison with earlier baselines: v0.2.1 (20 cases, 2 judges) 90%/80%; v0.3.0
(50 cases, 3 judges) 96.0%/86.0%; v0.4.0 (150 cases, 3–4 judges, direct transport)
94.7%/82.7%, paired +12.0 pp [5.3, 19.3]. v0.4.1 doubles the case count to 301,
uses 50 calibration rows and real stdio transport, and shows smaller paired
difference (+8.0 pp) with tighter intervals; cross-version raw numbers are not
directly comparable because case mixtures, judge panels and transport modes differ.
Full answers, context hashes, deterministic checks and per-judge verdicts are in
`evals/results/v0.4.1-answer-eval.json`; the regenerated human spot-check packet is
`docs/experiments/2026-12-15-answer-review-packet.md`.
## Gold data rules and provenance

- **Items:** real clipboard fixtures already used by the parser/enrichment tests,
  plus value-variant fixtures (same mod/tier ranges, changed roll values) and
  explicit unknown-base/unknown-mod cases. Expected mod ids/unmatched reasons were
  curated against RePoE `1.0.0.4`; unknown rare bases must not resolve to a generic
  `Ring` via substring matching.
- **Bosses:** 19 hand-curated records including empty-field/edge records plus 36
  supplementary records from an independent raw-wikitext labels script (only
  records where the raw parser and extractor agreed were added; mismatching pages
  are documented as follow-up). Labels are transcribed from the bundled PoE2 Wiki
  snapshot `MonsterBox`/section headings, not copied from extractor output. Wiki
  weakness `Ice` is canonical `cold`; empty wiki damage/resistance fields are
  expected empty.
- **Retrieval:** 99 curated natural EN/TR questions, 30 template coverage queries
  (`source="template"`) and 72 open-ended paraphrase/scenario/colloquial/no-diacritics/
  multi-concept queries (`source="open_ended"`). Expected titles are existing KB
  wiki pages; open-ended rows carry `query_type`, primary `expected_titles` (gain 2)
  and optional `secondary_titles` (gain 1), are checked for primary-title leakage,
  and are project-authored/provisional (human spot-check pending).
- **Abstention:** explicitly includes non-existent entities (`Dumbledore the
  Wizard`, `Diablo`, PoE1 `The Shaper`/`Maven`), unknown/fuzzy item bases, unknown
  mods, and records where the wiki has no structured fields.
- **Answer cases:** 301 curated prompts covering items, bosses, mechanics, unknown
  entities, PoE1 traps, missing fields and out-of-scope price/DPS/EHP/drop-rate
  questions; deterministic tool outputs are generated from the same Python
  implementations as the MCP server (direct mode or real MCP stdio transport).
  Calibration rows (50) are project-authored examples with expected judge verdicts;
  they calibrate judges but are not human ground truth.

## Residual limitations (do not overclaim)

1. **No human adjudicator/annotator yet.** LLM judges are calibrated on 50
   project-authored rows and two primary independent families are used (plus
   optional sensitivity judge(s); v0.4.1 headline used MiniMax only because a
   four-judge attempt hit the provider usage limit), but they are still models
   with bias and stochasticity; answer-level, calibration and open-ended retrieval
   labels have not been human-verified.
2. **Small-to-medium N.** 26 items, 55 bosses, 201 default retrieval queries
   (including 72 legacy open-ended), plus 36 dev1, 60 dev2 and 48 fresh holdout2
   open-ended queries, 301 answer cases × 2 student models. Confidence intervals
   are reported; even with 301 paired cases, answer-level intervals remain material
   for differences.
3. **Only two cheap student models** (`deepseek-v4.1-flash`, `qwen3.8-flash`) and
   up to four cheap flash judge/sensitivity models (v0.4.1 run used two primary +
   MiniMax sensitivity); other MCP clients/models may behave differently.
4. **Simulated MCP client**: v0.4.1's full 301-case run built its contexts through
   a real MCP stdio client/server session (`--transport stdio`); `--transport
   direct` remains available. Transport tests also cover full-corpus stdio calls,
   concurrent calls, all 10 tools and a Streamable HTTP smoke test, but long
   multi-turn client sessions and other MCP clients are not yet evaluated.
5. **Retrieval gold has multiple regimes and label caveats.** On the 129
   entity-centric curated/template queries lexical and hybrid both score very high.
   On the **fresh 48-query holdout2** frozen before v0.4.2 changes, phase-2 reaches
   lexical Hit@5 **77.1%** / nDCG 0.552 and hybrid Hit@5 **72.9%** / nDCG 0.547
   (baseline 66.7% / 58.3%); on the previously inspected legacy 72-query holdout
   it reaches lexical 77.8% / hybrid 79.2%. Dev splits reach 100% after tuning,
   showing a large dev→fresh generalisation gap. Absolute open-ended performance
   remains weak (fresh Turkish scenario hybrid 50.0%, colloquial TR hybrid 50.0%),
   hybrid is not consistently better than lexical with the v0.4.2 model-free setup,
   and all open-ended gold labels are project-authored/provisional. Holdout2 was
   evaluated once for v0.4.2 and must not be reused for tuning; the v0.5.0 reranker
   measurements above are reported separately, and further tuning needs fresh dev data.
6. **No price/DPS tools exist by design**, so deterministic server scoring cannot
   measure price/DPS answers; answer-level LLM judge cases cover refusal/abstention
   for those questions instead.
7. **Metric dependence:** item/enrichment and boss expectations are tied to the bundled RePoE data (`1.0.0.5.3` in the current manifest; historical reports record earlier `1.0.0.x` versions) and wiki snapshot; reports record package commit, data
   version, knowledge counts and retrieval mode.
8. **Human spot-check pending:** `docs/experiments/2026-12-15-answer-review-packet.md`
   packages the 50 calibration rows, consensus failures and sensitivity-judge
   disagreements for a future human reviewer; until reviewed, answer-level and
   calibration numbers remain LLM-judge-only.

## Error analysis and eval-driven fixes

Running the evaluation surfaced and drove fixes for real defects (see commit
history / `CHANGELOG.md`):

1. Wiki weakness alias `Ice` was not canonicalized to `cold` (Mektul weakness was
   dropped).
2. Unknown rare/unique base names containing a generic base word (`Impossible
   Ring`) were fuzzily resolved to generic `Ring` and mods matched; rare/unique
   bases now reject fuzzy base matches.
3. Turkish short-noun suffix expansion (`Rünler` → `Rune`) was blocked; a bounded
   suffix set now handles short Turkish nouns without matching `Cannot` as `Can`.
4. Derived advice repeated resistance damage types for multi-entry resistances.
5. Empty lead-section labels in citations were counted as missing; lead sections
   legitimately have `""`.
6. Dense-only hybrid results lacked `attribution`; hybrid results now hydrate all
   missing citation fields from SQLite.
7. Retrieval tuning from expanded eval: query product-name/question boilerplate
   normalization, title-token match boost, and `Trading ↔ Ticaret` glossary
   synonym + short Turkish noun suffixes cleared all 7 lexical/5 hybrid misses
   (lexical curated nDCG@5 0.922 → 0.948; all-query 0.894 → 0.960).
8. LLM-judge prompts for long evidence contexts exceeded Windows' ~32k
   command-line limit (`WinError 206`) and caused judge parse errors; OpenCode
   prompts now go via stdin (regression test asserts the prompt is not in argv).
9. Deterministic token checks had locale/format false positives (57 vs 57.1,
   `5,000`, Turkish `%57,1`, version-like `1.0.0.4`). Number parsing is now
   locale-tolerant (`57,1` / `57.1`, `1,000`, `1.234,56`), version-like multi-dot
   tokens are skipped, and rounded values are separated into
   `approximate_numbers` instead of unmatched tokens. Quoted/hypothetical numbers
   can still be flagged; it remains a heuristic diagnostic, not semantic truth.
10. Open-ended retrieval exposed `Version 1.0.0` chunk pollution, repeated
    chunks from one page filling top-5, and missing Turkish colloquial mappings
    (block/accuracy/recoup/ritual/etc.). Added version-page filtering unless the
    query asks about versions/patches, a diversity rerank cap of 2 chunks per page
    title, colloquial glossary rows (glossary 427 terms / 76 additions) and
    concept aliases; dev Hit@5 rose 47→83% (lexical) / 53→92% (hybrid) and frozen
    holdout 44→60% / 61→68% while curated/template stayed 100%.
11. Fresh Linux `[rag]` installs pulled `tokenizers` 1.0.0, which removed the
    legacy `Tokenizer.enable_truncation`/`enable_padding`/`encode_batch` API, so
    `build-knowledge` dense builds failed in the hybrid workflow. Pinned
    `tokenizers>=0.19,<1.0` (and lock specifier); CI hybrid run `50108072702`
    succeeded and reported 0.4.1 open-ended hybrid Hit@5 70.8% / nDCG 0.5366.
12. Phase-2 open-ended work exposed: generic "version" wording (e.g. "stronger
    version") disabling the version-page filter; reverse glossary matching injecting
    Turkish terms into English queries; 13 missing core concept cards (Accuracy,
    Deflection, Recoup, Modifier, Jewel, Soul core, Summoning Circle, Shrine,
    Strongbox, Abyss, Currency item, Augment, Damage conversion) and Turkish
    morphology/colloquial gaps; and dense embedding of the unexpanded query. Fixed
    strict version-context detection, removed reverse English→Turkish glossary
    injection, appended capped canonical expansion terms to the dense query, added
    13 concept cards (68 total) and 3 glossary additions (430 terms / 79 additions),
    and authored fresh dev2 + holdout2 splits. Fresh holdout2 rose from 66.7% to
    77.1% (lexical) and 58.3% to 72.9% (hybrid) Hit@5; legacy 72 rose to 77.8% /
    79.2%; curated/template/citations stayed 100%.

## Next measurement improvements before external launch claims

- Have a human review the packet in `docs/experiments/2026-12-15-answer-review-packet.md`
  (50 calibration rows + consensus failures + passing sample; target 40–50 answers)
  and record human-vs-judge agreement/Cohen's kappa.
- Treat fresh holdout2 as frozen; iterate further only on new dev splits. v0.4.2's
  remaining misses point to unseen paraphrase wording and niche encounters. The
  optional cross-encoder reranker was implemented in v0.5.0 (not v0.4.2) and its
  model comparison on holdout2/gold is reported in the v0.5.0 section above; the
  reranker remains opt-in, with a CC BY-NC 4.0 caveat for Jina v2. Further iterations
  still need fresh dev queries and separate reporting of dev vs fresh-holdout gains;
  never reuse a previously inspected split as a clean final test.
- Add long/multi-turn live MCP stdio client sessions and other MCP client models;
  v0.4.1 already ran the full 301-case answer eval over `--transport stdio`.
- Add more student/judge models and repeated judge runs to quantify LLM-judge
  stochasticity; expand deterministic exact/claim checks beyond numeric/ID tokens.
- Keep CI evaluation jobs (`Evaluation baseline` and manual
  `Hybrid retrieval evaluation`) green and attach JSON/Markdown artifacts to runs.
  v0.4.2 shipped model-free open-ended phase-2 retrieval inside v0.5.0 (fresh
  holdout2 lexical Hit@5 77.1% / hybrid 72.9%, curated/template 100%, composite
  0.950/0.952); v0.5.0 adds opt-in reranker/model options (Holdout2 nDCG up to
  0.6815 with Arctic v2 + Jina v2; Gold Retrieval up to 0.8766), while answer eval
  remains the v0.4.1 301-case stdio run. Human spot-check and Glama v0.5.0
  verification remain follow-ups.
