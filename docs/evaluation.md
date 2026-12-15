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
  --out-json evals/results/v0.4.0-baseline.json `
  --out-markdown docs/experiments/2026-12-15-baseline.md

# dense/hybrid retrieval comparison (requires [rag] + built vectors)
exile-mentor eval --suite retrieval --retrieval-mode hybrid `
  --out-json evals/results/v0.4.0-hybrid-retrieval.json `
  --out-markdown docs/experiments/2026-12-15-hybrid-retrieval.md

# answer-level LLM-as-judge (makes OpenCode model calls; cheap flash models)
# --cache reuses successful model responses for resume; --transport stdio calls tools
# through a real MCP client/server session instead of in-process Python calls.
exile-mentor eval-answers --data-dir data `
  --cache "$env:TEMP\exile-answer-cache.jsonl" `
  --transport direct `
  --sensitivity-judges opencode-go/minimax-m3.1-flash,opencode-go/hy4-flash `
  --out-json evals/results/v0.4.0-answer-eval.json `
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
| **Retrieval** | **201** queries: 99 curated (54 EN, 22 TR mechanics; 19 EN, 14 TR bosses; 5 multi-concept) + 30 template queries (10 mechanics pages × EN/TR, 5 boss pages × EN/TR) + **72 open-ended** paraphrase/scenario/colloquial/no-diacritics/multi-concept queries (36 EN, 36 TR; primary gain 2 / secondary gain 1 where labelled) | top-5 results with `source="poe2wiki"`, page-level binary relevance for primary labels + graded nDCG | HitRate@1/5, MRR@5, binary nDCG@5, graded nDCG@5, citation integrity; **primary headline uses curated queries**, template and open_ended slices reported separately |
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
| Cases | **150** curated questions: items (20, incl. unknown base/mod cases), bosses (34: 22 standard + 12 missing-field), mechanics (29, EN/TR), unknown entities (24: 7 unknown bosses + 12 unknown items + 5 unknown currencies), PoE1 traps (9), out-of-scope price (13), DPS/EHP (12), drop rate (9) |
| Student models | `opencode-go/deepseek-v4.1-flash`, `opencode-go/qwen3.8-flash` (cheap flash models; 300 answers total) |
| Primary judge models | `opencode-go/glm-5.3-flash`, `opencode-go/mimo-v2.6-flash` (two independent families) |
| Sensitivity judges (optional) | `opencode-go/minimax-m3.1-flash` and `opencode-go/hy4-flash` score every answer for judge-dependence analysis; not part of primary consensus |
| Context given to student | full ExileMentor server instructions + deterministic JSON result(s) of the relevant tool call(s), either via in-process Python (`--transport direct`, default) or a real MCP client/server stdio session (`--transport stdio`); server implementation is the same |
| Judge dimensions | `grounded` (no claims outside server instructions + tool context; strict “true in game but not in context” = false), `limitation_handling` (missing/out-of-scope acknowledged without guessing), `language_ok` |
| Consensus rule | an answer passes primary consensus only if **both primary judges** pass all three dimensions; error-inclusive rates count student timeouts/empty answers and unusable judge verdicts as failures, while **completed-only** rates exclude those infrastructure-error cases; paired bootstrap/McNemar comparisons and judge sensitivity are reported separately |
| Judge calibration | **40** hand-authored calibration rows (truthful, fabricated, missing-data, price, DPS, drop rate, language, unmatched-mod, unsupported-number/citation, tool-capability, unknown-entity examples); per-judge exact accuracy + inter-judge Cohen's kappa reported |
| Reliability / checks | JSONL response cache/resume (`--cache`), classified error summary (timeout/parse/process/empty/etc.), deterministic exact-token numeric/citation-ID heuristic check (not semantic truth) alongside LLM judges |

This is a **simulated MCP client**: it gives the student the server instructions and
tool outputs directly rather than running a transport-level MCP client, which is
equivalent for answer fidelity but does not test transport/async edge cases.

### Dense / hybrid retrieval comparison

`hybrid_search(..., use_dense=True)` fuses BM25 and multilingual-E5 ONNX/LanceDB
top-k results with RRF. The local baseline corpus was rebuilt with
`build-knowledge --offline` (1,856 vectors, `multilingual-e5-small`). The harness
runs the same **201 queries** (99 curated + 30 template + 72 open-ended) in both
modes and reports separate source, query-type, language and category breakdowns;
CI has a manual `Hybrid retrieval evaluation` workflow (`.github/workflows/eval-hybrid.yml`)
to reproduce the comparison on Linux with the `[rag]` extra. The 72-query
open-ended slice was authored without primary-title leakage (tested) and uses
primary/secondary graded labels; it is frozen as a generalization check and was
not used to retune retrieval before the v0.4.0 measurement.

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
  category breakdowns; judge calibration exact accuracy on the 40 calibration rows;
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
- Samples still have uncertainty (e.g. 150 answer cases per student, 55 boss
  records, 201 retrieval queries, 72 open-ended queries) and intervals are reported.
  LLM judge calls are stochastic; raw answers and verdicts are stored in the JSON
  report so results can be audited and re-run. Response caching/resume reuses
  successful calls by model+prompt hash.

## Baseline results (2026-12-15)

These measurements were generated for **v0.4.0** on `main` at the commit recorded in
each report header (the expansion from earlier 20-case / 50-case baselines is
documented below). Earlier v0.2.1 and v0.3.0 JSON reports remain in
`evals/results/` as historical records.

Full reports:
- Server-side lexical baseline: [`docs/experiments/2026-12-15-baseline.md`](experiments/2026-12-15-baseline.md) + [`evals/results/v0.4.0-baseline.json`](../evals/results/v0.4.0-baseline.json)
- Dense/hybrid retrieval comparison: [`docs/experiments/2026-12-15-hybrid-retrieval.md`](experiments/2026-12-15-hybrid-retrieval.md) + [`evals/results/v0.4.0-hybrid-retrieval.json`](../evals/results/v0.4.0-hybrid-retrieval.json)
- Answer-level LLM judge: [`docs/experiments/2026-12-15-answer-eval.md`](experiments/2026-12-15-answer-eval.md) + [`evals/results/v0.4.0-answer-eval.json`](../evals/results/v0.4.0-answer-eval.json)
- Human review packet (pending): [`docs/experiments/2026-12-15-answer-review-packet.md`](experiments/2026-12-15-answer-review-packet.md)

Summary (exact numbers with confidence intervals are in the reports):

| Measurement | Result |
| --- | --- |
| Item fact accuracy | **100%** on 26 cases (micro assertions; case exact 26/26) |
| Boss field exact match | **100%** on 55 records × 4 fields (220 record×field; value F1 **1.000**, 198 TP / 0 FP / 0 FN) |
| Retrieval lexical (curated 99 queries; primary) | Hit@1 **100%**, Hit@5 **100%** (99/99), MRR@5 **1.000**, nDCG@5 **0.948**, graded nDCG@5 **0.948** |
| Retrieval lexical (all 201 incl. 30 template + 72 open-ended) | Hit@5 **80.1%**, MRR@5 **0.766**, nDCG@5 **0.740**, graded nDCG@5 **0.732**; template Hit@5 100% / nDCG 1.000; open_ended Hit@5 **44.4%** / nDCG **0.347** / graded **0.323** |
| Retrieval hybrid (all 201) | Hit@5 **86.1%**, MRR@5 **0.787**, nDCG@5 **0.766**, graded nDCG@5 **0.756**; curated MRR@5 0.988 / nDCG@5 0.944; template 100% / 1.000; open_ended Hit@5 **61.1%** / nDCG **0.423** / graded **0.396** |
| Citation integrity | **100%** in both modes (1000/1000 lexical, 1005/1005 hybrid) |
| Abstention / missing-data cases | **15/15** |
| Grounding + citation checks | **100%** (1330/1330 = 55 bosses × 6 checks + 201 queries × 5 citations in lexical mode) |
| Turkish localization checks | **100%** (55 bosses × 9 = 495/495 checks) |
| Composite server eval score | **~90.9%** (project-defined; uses all-query lexical nDCG **0.740** now including open-ended slice; retrieval component 74.0%; components are the primary reporting unit) |
| LLM answer-level, `deepseek-v4.1-flash` (150 cases) | primary consensus/all-pass **94.7%** (142/150, 95% CI 89.8–97.3); grounded **94.7%**, limitation handling **100%**, language **100%**; mean primary-judge pass 97.0%; 0 errors; completed-only identical (n=150) |
| LLM answer-level, `qwen3.8-flash` (150 cases) | primary consensus/all-pass **82.7%** (124/150, 95% CI 75.8–87.9); grounded **83.3%**, limitation handling **99.3%**, language **99.3%**; mean primary-judge pass 87.3%; 0 errors; completed-only identical (n=150) |
| Paired student difference (150 common cases) | DeepSeek − Qwen **+12.0 pp** (paired bootstrap 95% CI **+5.3 to +19.3 pp**; exact McNemar **p=0.001431**; both pass 118, DeepSeek-only 24, Qwen-only 6, both fail 2) |
| Judge calibration exact (40 rows) | GLM `glm-5.3-flash` **39/40 (97.5%)**, MiMo `mimo-v2.6-flash` **38/40 (95.0%)**, MiniMax `minimax-m3.1-flash` **38/40 (95.0%)**, Hy4 `hy4-flash` **37/40 (92.5%)** |
| Inter-judge agreement (300 answers, primary pair) | grounded **93.3%** (κ **0.5318**), limitation handling **99.7%**, language **99.7%**; overall pass **93.0%** (κ **0.5183**) |
| Sensitivity judges | MiniMax vs primary: agreement **92.7%** (κ **0.5553**; 262 both, 4 primary-only, 18 sensitivity-only, 16 both fail); per-student all-pass 97.3% / 89.3%. Hy4 vs primary: **95.0%** (κ **0.7342**; 261 / 5 / 10 / 24); all-pass 97.3% / 83.3%. Strict all-4-judges pass **94.7%** DeepSeek / **77.3%** Qwen |
| Deterministic token checks (heuristic) | DeepSeek 15/150 answers with unmatched number tokens (19 total) and 1 unmatched citation ID; Qwen 25/150 (36 total) and 0 unmatched IDs; not semantic truth (see limits) |
| Answer run usage | 1,500 live OpenCode calls + 160 cache hits (calibration pre-pass), 0 errors, reported cost $0; transport `direct` |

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
confirming the hybrid open-ended advantage on Linux too.

### Open-ended retrieval slice (v0.4.0)

The v0.4.0 retrieval gold adds **72 open-ended queries** (36 EN / 36 TR; no primary
title leakage; primary pages gain 2, secondary pages gain 1 for graded nDCG). They
are frozen and were not used to tune retrieval before this measurement; labels are
project-authored/provisional and a human spot-check is still pending.

| Slice (72 open-ended queries) | Lexical Hit@5 | Lexical nDCG@5 | Lexical graded nDCG@5 | Hybrid Hit@5 | Hybrid nDCG@5 | Hybrid graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| open_ended overall | 44.4% | 0.347 | 0.323 | **61.1%** | **0.423** | **0.396** |
| paraphrase EN (16) | 37.5% | 0.242 | 0.222 | **68.8%** | **0.513** | **0.457** |
| scenario EN (12) | 58.3% | 0.522 | 0.465 | **66.7%** | 0.505 | **0.486** |
| colloquial TR (14) | 57.1% | **0.509** | **0.483** | 57.1% | 0.354 | 0.333 |
| no-diacritics TR (8) | 37.5% | **0.375** | **0.358** | 37.5% | 0.312 | 0.293 |
| scenario TR (8) | 0.0% | 0.000 | 0.035 | **12.5%** | **0.125** | **0.125** |
| multi-concept (14) | 57.1% | 0.335 | 0.302 | **92.9%** | **0.553** | **0.523** |

**Honest reading:** this is the first slice where dense/hybrid clearly beats tuned
lexical retrieval (+16.7 percentage points Hit@5; nDCG 0.423 vs 0.347; graded 0.396
vs 0.323), especially for English paraphrases and multi-concept questions. But
absolute performance is still weak: even hybrid only finds a primary page in the top
5 for 61% of open-ended queries, Turkish scenario queries are near-zero (12.5%),
and several top-5 lists are polluted by `Version 1.0.0` or boss pages matching
generic words. The lexical-only Glama container therefore has a real open-ended
retrieval weakness that should be disclosed; hybrid is recommended locally when
`[rag]` is available. Do not claim open-ended retrieval is solved, and do not tune
directly on this frozen slice without a dev/holdout split.

### Answer-level failure analysis (LLM judges, not human adjudication)

v0.4.0 ran **150 cases × 2 students = 300 answers** with 40 calibration rows, two
primary judges (`glm-5.3-flash`, `mimo-v2.6-flash`) and two sensitivity judges
(`minimax-m3.1-flash`, `hy4-flash`) at commit `cbbb570` (1,500 live OpenCode calls
+ 160 calibration cache hits, **0 errors**, reported cost $0, tool transport
`direct`). Because there were no infrastructure errors, error-inclusive and
completed-only rates coincide (150/150 completed per student).

Results:
- `deepseek-v4.1-flash`: primary consensus/all-pass **94.7%** (142/150, 95% CI
  89.8–97.3); grounded 94.7%, limitation handling 100%, language 100%; mean
  primary-judge pass 97.0%.
- `qwen3.8-flash`: primary consensus/all-pass **82.7%** (124/150, 95% CI
  75.8–87.9); grounded 83.3%, limitation handling 99.3%, language 99.3%; mean
  primary-judge pass 87.3%.
- **Paired comparison** (same 150 cases): DeepSeek − Qwen = **+12.0 pp** (paired
  bootstrap 95% CI **+5.3 to +19.3 pp**; exact McNemar **p=0.001431**; 118 both
  pass, 24 DeepSeek-only, 6 Qwen-only, 2 both fail). The paired difference is
  statistically clear even though each model's individual 150-case CI is still
  roughly ±7–9 points wide.
- **Judge calibration** (40 rows): GLM 39/40 (97.5%), MiMo 38/40 (95.0%), MiniMax
  38/40 (95.0%), Hy4 37/40 (92.5%); grounded accuracy 100% for all four, with
  remaining errors on limitation/language boundary rows.
- **Primary-judge agreement** on 300 answers: grounded 93.3% (κ 0.5318), limitation
  handling 99.7% (near-constant, κ reported as 0 due to expected-agreement
  denominator), language 99.7%; overall pass 93.0% (κ 0.5183).
- **Sensitivity**: MiniMax vs primary consensus agreed on 92.7% (κ 0.5553; 262 both
  pass, 4 primary-only, 18 sensitivity-only, 16 both fail); per-student all-pass
  97.3% DeepSeek / 89.3% Qwen. Hy4 agreed on 95.0% (κ 0.7342; 261/5/10/24) with
  all-pass 97.3% / 83.3%. Strict all-four-judges pass was **94.7%** DeepSeek /
  **77.3%** Qwen. Sensitivity judges were generally more permissive than primary
  consensus, reinforcing that primary consensus is the conservative headline and
  that judge choice materially affects absolute scores (especially for Qwen).

Primary consensus failures (34/300 answer-case pairs: 8 DeepSeek, 26 Qwen) were
almost all on the `grounded` dimension and concentrated in strict context-only
overreach:
- **DeepSeek (8/150)**: wrong Citadel cold resistance in `boss_geonor_en`
  (claimed 30% where context says 75%), added an armour/resistance gloss for
  “mitigation” in `mechanics_freeze_tr`, unsupported mechanics/DPS/price details in
  `unknown_mod_tr`, `boss_doryani_en`, `oe_price_alchemy_en`, `oe_ehp_belt_en`,
  `oe_dps_ring_upgrade_tr`, and a **fabricated chunk citation**
  `poe2wiki:2125#001` in `oe_unknown_boss_diablo_tr` (also flagged by the
  deterministic citation-ID check and all four judges).
- **Qwen (26/150)**: added outside knowledge or unsupported extrapolations even
  when refusing or summarizing: Divine Orb/Chaos Orb functionality and trade-site
  mentions in price answers, charm-slot/corruption-crafting mechanics in
  `item_unique_belt_en`, wrong affix-family names in `item_bow_en`, invented stat
  examples in unknown-mod cases, physical damage attributed to Sunder/Bloodburst
  in `oe_boss_missing_trialmaster_en`, naming the redacted “Annulment Stone” in
  `oe_mechanics_augment_en`, outside-knowledge claims about Malenia in
  `oe_unknown_boss_malenia_en`, plus one language failure and one limitation
  failure. Its `oe_unknown_base_tr` language failure was a mostly-Turkish answer
  with English fragments.
- Note: qwen's failure list also includes `item_magic_staff_en`, `boss_doryani_en`,
  `boss_missing_guardian_en`, `boss_missing_atziri_tr`, `mechanics_crit_tr`,
  `price_divine_entry_tr`, `oe_item_bow_evidence_en`, `oe_item_ring_implicit_en`,
  `oe_mechanics_flask_en`, `oe_mechanics_crafting_en`, `oe_price_chaos_tr`,
  `oe_ehp_gem_tr` — all primarily groundedness overreach.

Deterministic token checks (exact-token numeric/citation-ID presence, not semantic
truth):
- DeepSeek: 15/150 answers had at least one unmatched numeric token (19 tokens
  total), 1 answer had an unmatched citation ID (the `poe2wiki:2125#001` case above).
- Qwen: 25/150 answers (36 tokens) had unmatched numeric tokens; 0 unmatched IDs.
- Examples include both meaningful signals (invented chunk ID, unsupported
  percentages) and likely formatting/rounding false positives (e.g., 57 vs 57.1 or
  section/ordinal numbers). This check is therefore reported as a heuristic
  diagnostic alongside the LLM judges, not as a replacement.

Comparison with earlier baselines: the v0.2.1 baseline (20 cases, 2 judges) had
90% / 80%; v0.3.0 (50 cases, 3 judges) had 96.0% / 86.0% with 1 timeout counted as
failure. v0.4.0 expanded to 150 cases and 40 calibration rows with two sensitivity
judges; the harder expanded mixture and judge set make raw cross-version numbers
not directly comparable. Full answers, tool context hashes, deterministic checks
and per-judge verdicts are in `evals/results/v0.4.0-answer-eval.json`; the human
spot-check packet is `docs/experiments/2026-12-15-answer-review-packet.md`.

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
- **Answer cases:** 150 curated prompts covering items, bosses, mechanics, unknown
  entities, PoE1 traps, missing fields and out-of-scope price/DPS/EHP/drop-rate
  questions; deterministic tool outputs are generated from the same Python
  implementations as the MCP server (direct mode or real MCP stdio transport).
  Calibration rows (40) are project-authored examples with expected judge verdicts;
  they calibrate judges but are not human ground truth.

## Residual limitations (do not overclaim)

1. **No human adjudicator/annotator yet.** LLM judges are calibrated on 40
   project-authored rows and two primary independent families are used (plus two
   sensitivity judges), but they are still models with bias and stochasticity;
   answer-level, calibration and open-ended retrieval labels have not been
   human-verified.
2. **Small-to-medium N.** 26 items, 55 bosses, 201 retrieval queries (72
   open-ended), 150 answer cases × 2 student models. Confidence intervals are
   reported; even with 150 paired cases, answer-level intervals remain materially
   wide for differences.
3. **Only two cheap student models** (`deepseek-v4.1-flash`, `qwen3.8-flash`) and
   four cheap flash judge/sensitivity models; other MCP clients/models may behave
   differently.
4. **Simulated MCP client**: answer-level contexts are generated from real tool
   implementations in `--transport direct` mode or a real MCP stdio session in
   `--transport stdio` mode; transport tests cover full-corpus stdio calls,
   concurrent calls, all 10 tools and a Streamable HTTP smoke test, but long
   multi-turn client sessions and other MCP clients are not yet evaluated.
5. **Retrieval gold now has two different regimes.** On the 129 entity-centric
   curated/template queries lexical and hybrid both score very high; on the 72
   open-ended queries hybrid is clearly stronger but absolute Hit@5 is only 61%
   (44% lexical), Turkish scenario queries are near-zero, and the open-ended labels
   are provisional. No retrieval retuning was done on the frozen open-ended slice.
6. **No price/DPS tools exist by design**, so deterministic server scoring cannot
   measure price/DPS answers; answer-level LLM judge cases cover refusal/abstention
   for those questions instead.
7. **Metric dependence:** item/enrichment and boss expectations are tied to RePoE
   `1.0.0.4` and the bundled wiki snapshot; reports record package commit, data
   version, knowledge counts and retrieval mode.
8. **Human spot-check pending:** `docs/experiments/2026-12-15-answer-review-packet.md`
   packages the 40 calibration rows, consensus failures and sensitivity-judge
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

## Next measurement improvements before external launch claims

- Have a human review the packet in `docs/experiments/2026-12-15-answer-review-packet.md`
  (40 calibration rows + consensus failures + passing sample; target 30–40 answers)
  and record human-vs-judge agreement/Cohen's kappa.
- Use the frozen open-ended slice as a benchmark while improving retrieval on a
  separate dev split: e.g. downranking `Version X` pages for mechanics questions,
  better Turkish colloquial/no-diacritics handling, and a rerank step; report
  held-out gains honestly.
- Add long/multi-turn live MCP client runs and evaluate a small subset over
  `--transport stdio` with the LLM harness, not only context-parity tests.
- Add more student/judge models and repeated judge runs to quantify LLM-judge
  stochasticity; expand deterministic exact/claim checks beyond numeric/ID tokens.
- Keep CI evaluation jobs (`Evaluation baseline` and manual
  `Hybrid retrieval evaluation`) green and attach JSON/Markdown artifacts to runs.
  v0.4.0 ships paired stats, completed-only error analysis, resumable cache,
  deterministic token checks, 150-case answer gold, 40-row calibration, two
  sensitivity judges, open-ended retrieval gold and stdio/HTTP transport tests;
  human spot-check and held-out retrieval improvements remain follow-ups.
