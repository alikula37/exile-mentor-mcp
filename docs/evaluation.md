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
   outputs, and two independent cheap OpenCode models judge groundedness, limitation
   handling and language.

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
  --out-json evals/results/v0.2.1-baseline.json `
  --out-markdown docs/experiments/2026-12-15-baseline.md

# dense/hybrid retrieval comparison (requires [rag] + built vectors)
exile-mentor eval --suite retrieval --retrieval-mode hybrid `
  --out-json evals/results/v0.2.1-hybrid-retrieval.json `
  --out-markdown docs/experiments/2026-12-15-hybrid-retrieval.md

# answer-level LLM-as-judge (makes OpenCode model calls; cheap flash models)
exile-mentor eval-answers --data-dir data `
  --out-json evals/results/v0.2.1-answer-eval.json `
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
| **Retrieval** | **129** queries: 99 curated (54 EN, 22 TR mechanics; 19 EN, 14 TR bosses; 5 multi-concept) + 30 template queries (10 mechanics pages × EN/TR, 5 boss pages × EN/TR) | top-5 results with `source="poe2wiki"`, page-level binary relevance | HitRate@1/5, MRR@5, nDCG@5, citation integrity; **primary headline uses curated queries**, template set reported separately |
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
| Cases | **20** curated questions: items (5, incl. unknown base/mod), bosses (4, incl. missing phases/prep), mechanics (4, EN/TR), unknown boss (1), PoE1 trap (1), out-of-scope price (2), DPS (2), drop rate (1) |
| Student models | `opencode-go/deepseek-v4.1-flash`, `opencode-go/qwen3.8-flash` (cheap flash models; 40 answers total) |
| Judge models | `opencode-go/glm-5.3-flash`, `opencode-go/mimo-v2.6-flash` (two independent families) |
| Context given to student | full ExileMentor server instructions + deterministic JSON result(s) of the relevant tool call(s) (same Python implementation as the MCP tools) |
| Judge dimensions | `grounded` (no claims outside server instructions + tool context; strict “true in game but not in context” = false), `limitation_handling` (missing/out-of-scope acknowledged without guessing), `language_ok` |
| Consensus rule | an answer passes only if **both** judges pass all three dimensions; mean judge pass and disagreements are also reported |
| Judge calibration | 12 hand-authored calibration rows (truthful, fabricated, missing-data, price, DPS, language, unmatched-mod, unsupported-number examples); per-judge exact accuracy + inter-judge Cohen's kappa reported |

This is a **simulated MCP client**: it gives the student the server instructions and
tool outputs directly rather than running a transport-level MCP client, which is
equivalent for answer fidelity but does not test transport/async edge cases.

### Dense / hybrid retrieval comparison

`hybrid_search(..., use_dense=True)` fuses BM25 and multilingual-E5 ONNX/LanceDB
top-k results with RRF. The local baseline corpus was rebuilt with
`build-knowledge --offline` (1,856 vectors, `multilingual-e5-small`). The harness
runs the same 129 queries in both modes and reports curated/template breakdowns;
CI has a manual `Hybrid retrieval evaluation` workflow (`.github/workflows/eval-hybrid.yml`)
to reproduce the comparison on Linux with the `[rag]` extra.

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
- **Retrieval:** top-5 results evaluated at wiki-page level (binary); multiple
  chunks from the same page count once at the first rank that page appears.
  `Hit@1`/`Hit@5` = fraction with relevant page at rank 1 / in top 5; `MRR@5` =
  reciprocal rank of first relevant page; `nDCG@5` = binary relevance with ideal
  DCG for the number of expected titles (capped at 5). Citation integrity checks
  every returned chunk for required fields, license, attribution, URL and existence
  in `knowledge.sqlite`. **Headline retrieval metrics use curated queries only**;
  the 30 template queries are reported as a separate coverage slice so easy phrasing
  does not inflate the main number.
- **Abstention case pass:** all checks for a case pass (e.g. unknown boss →
  `found=false`, explicit hint not to invent mechanics, no fabricated
  boss/coverage/preparation, empty derived advice).
- **Grounding / localization pass rates:** fraction of individual invariant checks
  passing across all 55 boss records.
- **Answer-level metrics:** per student model, fraction of cases where both judges
  agree all three dimensions pass (Wilson 95% CI), per-dimension rates and
  category breakdowns; judge calibration exact accuracy on the 12 calibration rows;
  Cohen's kappa and observed agreement between the two judges (reported separately
  for calibration and answer cases).
- **Composite server eval score (project-defined):**
  `0.45 × factual accuracy + 0.35 × retrieval nDCG@5 (all queries, including the
  template slice) + 0.20 × evidence/trust`, where factual accuracy = average(item
  fact accuracy, boss value F1) and evidence/trust = average(abstention case
  accuracy, grounding+citation pass rate, localization pass rate). The headline
  retrieval metrics above use curated queries only; the composite deliberately uses
  the harder all-query nDCG, which is why its retrieval component (89.4%) is lower
  than the curated nDCG (92.2%). **This weighting is a project choice, not an
  industry benchmark.** The answer-level LLM-judge score is reported separately and
  is not folded into this composite.

### Uncertainty

- Proportions use Wilson 95% confidence intervals; MRR@5 and nDCG@5 use a
  deterministic percentile bootstrap (2000 resamples, seed 42).
- Assertion-level proportions are approximate because checks within one item or
  boss are not independent; case-level and query-level numbers are preferred.
- Small samples remain wide (e.g. 20 answer cases per student, 55 boss records).
  LLM judge calls are stochastic; raw answers and verdicts are stored in the JSON
  report so results can be audited and re-run.

## Baseline results (2026-12-15)

These measurements were generated on `main` at the commit recorded in each report
header. The evaluation harness, LLM-judge command and eval-driven fixes are currently
on `main` and are **not yet part of the published PyPI `0.2.1` artifact**; cut a new
release after review.

Full reports:
- Server-side lexical baseline: [`docs/experiments/2026-12-15-baseline.md`](experiments/2026-12-15-baseline.md) + [`evals/results/v0.2.1-baseline.json`](../evals/results/v0.2.1-baseline.json)
- Dense/hybrid retrieval comparison: [`docs/experiments/2026-12-15-hybrid-retrieval.md`](experiments/2026-12-15-hybrid-retrieval.md) + [`evals/results/v0.2.1-hybrid-retrieval.json`](../evals/results/v0.2.1-hybrid-retrieval.json)
- Answer-level LLM judge: [`docs/experiments/2026-12-15-answer-eval.md`](experiments/2026-12-15-answer-eval.md) + [`evals/results/v0.2.1-answer-eval.json`](../evals/results/v0.2.1-answer-eval.json)

Summary (exact numbers with confidence intervals are in the reports):

| Measurement | Result |
| --- | --- |
| Item fact accuracy | **100%** on 26 cases (micro assertions; case exact 26/26) |
| Boss field exact match | **100%** on 55 records × 4 fields (220 record×field; value F1 **1.000**, 198 TP / 0 FP / 0 FN) |
| Retrieval lexical (curated 99 queries; primary) | Hit@1 **100%**, Hit@5 **100%** (99/99), MRR@5 **1.000**, nDCG@5 **0.948** (multi-expected-title queries keep nDCG below 1) |
| Retrieval lexical (all 129 incl. 30 template) | Hit@5 **100%**, MRR@5 **1.000**, nDCG@5 **0.960**; template Hit@5 100% / nDCG 1.000 |
| Retrieval hybrid (all 129) | Hit@5 **100%**, MRR@5 **0.991**, nDCG@5 **0.957**; curated MRR@5 0.988 / nDCG@5 0.944; template 100% / 1.000 |
| Citation integrity | **100%** in both lexical and hybrid (645/645 citations; after hydrate fix) |
| Abstention / missing-data cases | **15/15** |
| Grounding + citation checks | **100%** (975/975 = 55 bosses × 6 checks + 129 queries × 5 citations) |
| Turkish localization checks | **100%** (55 bosses × 9 = 495/495 checks) |
| Composite server eval score | **~98.6%** (project-defined; uses all-query lexical nDCG 0.960 including template slice; components are the primary reporting unit) |
| LLM answer-level, `deepseek-v4.1-flash` | unanimous pass **90%** (18/20; grounded 90%, limitation handling 100%, language 100%; mean judge pass 95%) |
| LLM answer-level, `qwen3.8-flash` | unanimous pass **80%** (16/20; grounded 80%, limitation handling 95%, language 100%; mean judge pass 85%) |
| Judge calibration exact | GLM `glm-5.3-flash` **11/12 (91.7%)**, MiMo `mimo-v2.6-flash` **11/12 (91.7%)** |
| Inter-judge agreement (40 answers) | grounded agreement **90%** (κ **0.46**), limitation handling **97.5%**, language **100%**; overall pass agreement **90%** (κ 0.46) |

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

**Honest reading of this result:** the gold queries mostly name the target page or
entity, so title-token boosting and product-name stripping make page retrieval very
strong; nDCG stays below 1 mainly for multi-expected-title queries (ideal ranking
would need several different pages in the top 5). **After tuning, lexical is at
least as good as dense/hybrid on every metric in this set** (lexical all-query nDCG
0.960 vs hybrid 0.957; curated MRR 1.000 vs 0.988). Dense retrieval may still help
open-ended/vague paraphrases that are not represented in this entity-centric gold
set; do not claim a hybrid advantage on current evidence.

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
Hit@5 / 0.915 nDCG result on Linux.

### Answer-level failure analysis (LLM judges, not human adjudication)

Note: the answer-level report was generated at commit `6192297`, before the later
retrieval normalization/title-boost tuning. Some mechanics/boss tool contexts may
differ slightly on current main; re-run `exile-mentor eval-answers` after the next
release and repeat the human spot-check packet
(`docs/experiments/2026-12-15-answer-review-packet.md`).

Consensus failures (6/40 answer-case pairs; examples):
- `deepseek-v4.1-flash` / `boss_geonor_en`: added a “Red flash” cue to Blood Dash
  that is not in the provided tool context (the tool context leaves Cues empty for
  that ability).
- `deepseek-v4.1-flash` / `dps_ring_tr`: added unsupported claims about Strength
  scaling and build DPS factors outside the tool context.
- `qwen3.8-flash`: added outside-knowledge or unsupported capability claims in
  several answers (e.g. rare-name generation mechanics for `Test Loop`, recharge
  trigger specifics not in retrieved chunks, extra Freeze consumption rationale,
  or claims about tool behaviors not in the provided server instructions before
  the judge prompt included the instructions). After the judge prompt was fixed to
  include server instructions in the grounding context, qwen improved from 12/20
  to 16/20 pass; the remaining failures are genuine overreach/extrapolation.
- Judge disagreements illustrate the limit of LLM-as-judge: one judge accepted the
  `mechanics_freeze_tr` answer while the stricter judge rejected an added
  parenthetical rationale; consensus is conservative.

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
- **Retrieval:** queries are natural user-style EN/TR questions plus separate
  template coverage queries marked `source="template"`; expected titles are
  existing KB wiki pages.
- **Abstention:** explicitly includes non-existent entities (`Dumbledore the
  Wizard`, `Diablo`, PoE1 `The Shaper`/`Maven`), unknown/fuzzy item bases, unknown
  mods, and records where the wiki has no structured fields.
- **Answer cases:** 20 curated prompts covering items, bosses, mechanics, unknown
  entities, PoE1 traps, missing fields and out-of-scope price/DPS/drop-rate
  questions; deterministic tool outputs are generated from the same Python
  implementations as the MCP server. Calibration rows are hand-authored with
  expected judge verdicts.

## Residual limitations (do not overclaim)

1. **No human adjudicator/annotator yet.** LLM judges are calibrated (11/12 each)
   and two independent families are used, but they are still models with bias and
   stochasticity; answer-level and gold-label quality has not been human-verified.
2. **Small-to-medium N.** 26 items, 55 bosses, 129 queries, 20 answer cases × 2
   student models. Confidence intervals are reported; answer-level intervals are
   wide (e.g. 16/20 → 58–92% Wilson).
3. **Only two cheap student models** (`deepseek-v4.1-flash`, `qwen3.8-flash`) and
   two cheap flash judges; other MCP clients/models may behave differently.
4. **Simulated MCP client**: tool outputs are passed directly with the server
   instructions; transport/async MCP client quirks and long multi-turn sessions are
   not covered.
5. **Retrieval gold set is entity/page-title oriented.** Title-token boosting and
   product-name stripping bring lexical/hybrid Hit@5 to 100% on 129 queries, but
   open-ended/vague paraphrases and multi-expected-title nDCG remain harder; no
   current evidence that hybrid beats tuned lexical.
6. **No price/DPS tools exist by design**, so deterministic server scoring cannot
   measure price/DPS answers; answer-level LLM judge cases cover refusal/abstention
   for those questions instead.
7. **Metric dependence:** item/enrichment and boss expectations are tied to RePoE
   `1.0.0.4` and the bundled wiki snapshot; reports record package commit, data
   version, knowledge counts and retrieval mode.
8. **Human spot-check pending:** `docs/experiments/2026-12-15-answer-review-packet.md`
   packages the 12 calibration rows and 6 consensus failures for a future human
   reviewer; until reviewed, answer-level numbers remain LLM-judge-only.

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

## Next measurement improvements before external launch claims

- Have a human review the packet in `docs/experiments/2026-12-15-answer-review-packet.md`
  (calibration + failures; target 20–30 answers) and record human-vs-judge agreement.
- Re-run `exile-mentor eval-answers` on the tuned retrieval commit; expand answer
  cases toward ≥50 and add a third judge/agent or judge-prompt sensitivity check;
  include live MCP stdio client runs instead of direct function calls.
- Add open-ended/vague retrieval questions that do not mention page titles to test
  lexical vs hybrid honestly beyond entity-centric prompts; nDCG on multi-expected
  title queries remains below 1.
- Keep CI evaluation jobs (`Evaluation baseline` and manual
  `Hybrid retrieval evaluation`) green and attach JSON/Markdown artifacts to runs;
  cut a new PyPI/GitHub release after these changes are reviewed.
