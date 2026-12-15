# Evaluation & accuracy measurement

ExileMentor is evidence-first, so “it works” is not enough: we need numbers that
show where it is right, where it ranks imperfectly, and where it abstains or says
“no structured data”. This document defines the evaluation harness, the gold
datasets, the metrics, how to reproduce them, and the limits of the current
baseline.

> **Scope:** the harness measures **server outputs** (structured facts, parsed
> item enrichment, boss fields, retrieval ranking, citations, localization).
> It does **not** measure whether an arbitrary MCP client LLM writes a faithful
> final paragraph from those outputs; that needs a separate answer-level
> rubric/human evaluation.

## Quick start

```powershell
# one-time data setup (checksum-verified data pack or local build)
exile-mentor setup

# summary table
exile-mentor eval

# full reproducible reports (JSON + Markdown)
exile-mentor eval --data-dir data `
  --out-json evals/results/baseline.json `
  --out-markdown docs/experiments/2026-12-15-baseline.md

# run only some suites and gate CI
exile-mentor eval --suite items,bosses,retrieval,abstention --fail-under 0.90
```

The gold data lives in [`evals/gold/`](../evals/gold) and is bundled into the
wheel as `exile_mentor/eval_data` so `exile-mentor eval` works from PyPI too.

## What is measured

| Suite | Gold set (current baseline) | What is checked | Headline metric |
| --- | --- | --- | --- |
| **Items** | 11 clipboard items (8 real fixtures EN/TR + 3 unknown cases) | item class, rarity, name, resolved base, item level, line count, per-line mod id / unmatched reason | item fact accuracy (micro), case exact match, base resolution accuracy, line accuracy |
| **Bosses** | 19 wiki boss/encounter records × 4 fields (76 record×field labels) | `damage_types`, `locations`, `resistances/weaknesses` (type, kind, value, context), `phases` against hand-labelled `MonsterBox`/section source | boss field exact match, value precision/recall/F1 |
| **Retrieval** | 57 queries (26 EN mechanics, 10 EN bosses, 10 TR mechanics, 7 TR bosses, 4 multi-concept) | top-5 lexical BM25 results with `source="poe2wiki"`, page-level relevance | HitRate@1, HitRate@5, MRR@5, nDCG@5, citation integrity |
| **Abstention** | 9 cases (2 unknown bosses, 3 unknown item/base/mod cases, 4 partial boss records) | explicit “not found” / missing-field reporting / no fabricated structured data / derived advice separated | case pass accuracy, check pass rate |
| **Grounding contracts** | 19 bosses × 6 checks | citations exist and resolve to KB chunks, license = CC BY-NC-SA 3.0, PoE2 Wiki URL/attribution, derived advice labelled + basis non-empty, `preparation` separation, `coverage` matches the stored record | grounding check pass rate |
| **Localization** | 19 bosses × 9 checks | TR/EN structured record and evidence chunk ids identical, Turkish entity/missing-field labels, no English summary labels in TR, localized notes and derived advice, English missing-field summary | localization check pass rate |

### Metric definitions

- **Item fact accuracy (micro):** correct assertions / all assertions. Each item
  contributes 6 scalar assertions (`item_class`, `rarity`, `name`,
  `resolved_base_name`, `base_resolved`, `item_level`), a line-count assertion,
  and for each parsed mod line two assertions (`mod_id`, `unmatched_reason`).
  `case exact` means every assertion for that item passed.
- **Boss field exact match:** a field passes only when the predicted set equals
  the hand-labelled set. Resistances are compared as
  `(damage_type, kind, value, context)` tuples, so `30%` vs `75%`, weakness vs
  resistance, and `Campaign` vs `Citadel` contexts matter. Value-level
  precision/recall/F1 aggregates TP/FP/FN over all set elements; empty expected
  fields correctly returned empty are reported separately.
- **Retrieval:** top-5 results are evaluated at wiki-page level (binary). Multiple
  chunks from the same page count once, at the first rank where that page appears.
  `Hit@1`/`Hit@5` are the fraction of queries with a relevant page at rank 1 /
  in the top 5; `MRR@5` is the mean reciprocal rank of the first relevant page;
  `nDCG@5` uses binary relevance with ideal DCG for the number of expected titles
  (capped at 5). Citation integrity checks every returned chunk for required
  fields, license, attribution, URL, and existence in `knowledge.sqlite`.
- **Abstention case pass:** a case passes only if all its checks pass (for
  example unknown boss → `found=false`, explicit hint not to invent mechanics,
  no fabricated boss/coverage/preparation, empty derived advice).
- **Composite eval score (project-defined):**
  `0.45 × factual accuracy + 0.35 × retrieval nDCG@5 + 0.20 × evidence/trust`,
  where factual accuracy = average(item fact accuracy, boss value F1),
  and evidence/trust = average(abstention case accuracy, grounding+citation pass
  rate, localization pass rate). **This weighting is a project choice, not an
  industry benchmark.** The component metrics — especially the retrieval
  ranking split and confidence intervals — are the primary reporting units.

### Uncertainty

- Proportions use **Wilson 95% confidence intervals**.
- MRR@5 and nDCG@5 use a deterministic percentile bootstrap (2000 resamples,
  seed 42).
- Assertion-level proportions are approximate because checks within one item or
  one boss are not statistically independent; case-level and query-level numbers
  are preferred for headline claims.
- Report the package version/commit, data version, knowledge corpus counts and
  retrieval mode with every result (the report header does this automatically).

## Gold data rules and provenance

- **Items:** real clipboard fixtures already used by the parser/enrichment test
  suite, plus explicit unknown-base and unknown-mod cases. Expected mod ids and
  unmatched reasons were curated against RePoE `1.0.0.4` mod text/stat ranges;
  unknown rare bases must not be guessed from a substring (e.g. “Impossible
  Ring” must not resolve to generic “Ring”).
- **Bosses:** 19 records from the bundled PoE2 Wiki snapshot, stratified across
  act bosses, pinnacle bosses, trial bosses and encounters, including records
  with empty wiki fields. Labels were transcribed from the wiki `MonsterBox`
  and section headings, not copied from extractor output; e.g. wiki weakness
  `Ice` is labelled canonical `cold`, and empty damage/resistance fields are
  expected empty.
- **Retrieval:** queries are natural user-style questions in English and
  Turkish; expected titles are existing KB wiki page titles. There is no
  keyword/title leakage requirement — some queries deliberately use Turkish
  nouns with suffixes (`Rünler`, `Eşya`) and multi-concept phrasing.
- **Abstention:** explicitly includes questions about entities that do not exist
  in the local PoE2 data (`Dumbledore the Wizard`, PoE1 `The Shaper`) and
  records where the wiki has no structured fields.

### Current limitations (be honest when citing scores)

1. **Single-annotator gold set, small N.** The sets are curated by the
   maintainer; there is no second independent annotator or inter-annotator
   agreement yet. Treat the numbers as an internal reproducible baseline, not a
   universal accuracy claim.
2. **Retrieval is measured in `lexical_only` mode** when LanceDB vectors are not
   available (this is also what the Glama container runs). Dense/hybrid numbers
   need the `[rag]` extra and a built vector index; compare modes before making
   hybrid claims.
3. **Server-side only.** The harness verifies facts, citations and retrieval; it
   does not grade client-LLM prose. For LinkedIn/public claims, add a blind
   answer-level rubric (supported claims / unsupported claims / abstention) on a
   sample of end-to-end MCP answers.
4. **No price/DPS evaluation.** Those are intentionally out of scope in the
   product; out-of-scope refusal behaviour still needs a human/LLM-judge rubric.
5. **Metric dependence.** Item/enrichment expected ids are tied to RePoE
   `1.0.0.4` and the bundled data snapshot; reports include data/knowledge
   versions and must be regenerated after a data refresh.

## Error analysis and eval-driven fixes

Running the first baseline surfaced real defects that were fixed in the same
iteration (see `CHANGELOG.md` / commit history):

1. Wiki weakness alias `Ice` was not canonicalized to `cold`, dropping Mektul,
   the Forgemaster's weakness field.
2. Unknown rare/unique base names containing a generic base word (`Impossible
   Ring`) were fuzzily resolved to generic `Ring` and then matched modifiers;
   rare/unique bases now reject fuzzy `contained_in_query`/`partial` matches and
   return `base_not_resolved`.
3. Turkish short-noun suffix expansion (`Rünler` → `Rune`) was blocked by a
   minimum-prefix guard; short Turkish nouns now accept a bounded suffix set
   without matching unrelated words (`Cannot` must not match `Can`).
4. Derived advice repeated resistance damage types when a boss had multiple
   entries for the same type (e.g. Count Geonor's cold resistance in two
   contexts); duplicates are now removed in the heuristic restatement.
5. Empty lead-section labels in retrieval citations are valid and no longer
   counted as missing-section failures.

## Next measurement improvements before public launch claims

- Add a second annotator (blind re-labelling of a subset; report agreement) and
  expand to ≥25 items, ≥50 boss records, ≥100 retrieval queries.
- Add an end-to-end answer rubric (claim-level groundedness + hallucination +
  abstention) on real MCP client conversations, including PoE1 trap questions.
- Measure dense/hybrid retrieval on Linux/CI with the `[rag]` extra and compare
  against the lexical baseline.
- Keep the CI evaluation job (`Evaluation baseline`, fail-under gate) green and
  attach the JSON/Markdown artifact to each run.

## Baseline report

See [`docs/experiments/2026-12-15-baseline.md`](experiments/2026-12-15-baseline.md)
for the current measured scores, confidence intervals, breakdowns and failure
analysis. Raw gold data: [`evals/gold/`](../evals/gold); raw JSON:
[`evals/results/`](../evals/results).

The baseline was generated on `main` at the commit recorded in the report header
(after the fixes above) with the knowledge corpus rebuilt from the current source
(254 documents / 1,856 chunks). The harness and fixes are not yet part of the
published PyPI `0.2.1` artifact; cut a new release once the baseline is reviewed.
CI runs the same harness from current source (`setup --build-only`) and fails
below the 0.90 composite gate, uploading the JSON/Markdown report as an artifact.
