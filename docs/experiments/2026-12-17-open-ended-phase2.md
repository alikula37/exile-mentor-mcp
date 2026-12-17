# Open-ended retrieval phase 2 (v0.4.2, 2026-12-17)

Scope: model-free open-ended retrieval improvements only. No answer-eval, groundedness,
fact-layer, curated/template, or human-review changes in this round; no new model or
dependency was added. All labels remain project-authored/provisional (no human annotator).

## Evaluation discipline

- The original **72-query holdout** was inspected during v0.4.1 failure analysis, so it is
  reported here as a **legacy holdout** and is not a clean final test for phase 2.
- A new **60-query dev2 split** (`evals/dev/retrieval_open_ended_dev_v2.jsonl`,
  `source="open_ended_dev_v2"`, 28 EN / 32 TR, six query types) was authored for tuning.
- A new **48-query fresh holdout2** (`evals/holdout/retrieval_open_ended_holdout_v2.jsonl`,
  `source="open_ended_holdout_v2"`, 8 queries per query type) was authored before any phase-2
  code/data changes, baselined with the v0.4.1 code (`c0d88d1`) only as aggregate metrics, and
  evaluated once after freezing phase-2 changes. Its failures were not used for tuning.
- Existing 36-query dev1 split is kept as a regression/tuning check.
- Fresh build after adding 13 concept cards: **267 documents / 1,871 chunks** (198 wiki +
  69 glossary documents); the v0.4.1 baseline reports were measured on the earlier
  254-doc / 1,856-chunk corpus. Retrieval eval restricts `source="poe2wiki"`.

## Changes

1. **Strict version-topic detection**: generic uses of "version"/"update" (e.g. "a
   stronger version") no longer disable the `Version ...` page filter; real patch/version
   queries and Turkish latest-version/notes phrases still include version pages.
2. **Removed reverse glossary pollution**: English queries no longer get Turkish reverse
   translations injected into `english_terms` (e.g. "more" → "daha fazla"), which had
   polluted BM25/dense expansion.
3. **Dense query expansion**: the dense leg embeds the normalized query plus up to 8
   deduplicated English canonical terms from glossary/concept expansion (previously the raw
   query only); `retrieval.dense_query_expanded` records whether expansion was applied.
   RRF weights remain equal (exploratory weight changes reduced dev Hit@5).
4. **Concept/glossary coverage**: concept cards **55 → 68** (new: Accuracy, Deflection,
   Recoup, Modifier, Jewel, Soul core, Summoning Circle, Shrine, Strongbox, Abyss,
   Currency item, Augment, Damage conversion) and glossary **427 → 430 terms / 79 additions**
   with general English/Turkish aliases for paraphrases, encounters, items and morphology.
5. **Tests**: version-topic false positives, no reverse English→Turkish expansion, dense
   query expansion helper/integration, new dev/holdout split schema, title existence and
   leakage checks, and new colloquial mappings. Total tests **162 passed**, ruff clean.

## Results (Hit@5 / nDCG@5 / graded nDCG@5)

### Tuned dev splits (not clean final evidence)

| Split | Mode | Before (v0.4.1) | After (v0.4.2) |
| --- | --- | --- | --- |
| Dev1 36 (tuning/regression) | Lexical | 83.3% / 0.732 / 0.671 | **100.0% / 0.895 / 0.807** |
| Dev1 36 | Hybrid | 91.7% / 0.659 / 0.604 | **100.0% / 0.867 / 0.784** |
| Dev2 60 (new, tuning) | Lexical | 45.0% / 0.356 / 0.374 | **100.0% / 0.900 / 0.795** |
| Dev2 60 | Hybrid | 56.7% / 0.427 / 0.429 | **100.0% / 0.896 / 0.804** |

Dev performance is heavily tuned (aliases were derived from dev failures) and should not be
read as expected production accuracy; the fresh split below is the honest check.

### Legacy holdout 72 (already inspected in v0.4.1; historical comparison)

| Mode | Before (v0.4.1) | After (v0.4.2) |
| --- | --- | --- |
| Lexical | 59.7% / 0.474 / 0.440 | **77.8% / 0.637 / 0.583** (56/72) |
| Hybrid | 68.1% / 0.520 / 0.482 | **79.2% / 0.657 / 0.614** (57/72) |

### Fresh holdout2 48 (frozen before changes, evaluated once)

| Mode | Baseline (v0.4.1 `c0d88d1`) | After (v0.4.2 `3d637a6`) | Delta |
| --- | --- | --- | --- |
| Lexical | 66.7% [52.5–78.3] / 0.448 / 0.468 | **77.1% [63.5–86.7] / 0.552 / 0.551** (37/48) | +10.4 pp Hit@5 |
| Hybrid | 58.3% [44.3–71.2] / 0.393 / 0.413 | **72.9% [59.0–83.4] / 0.547 / 0.572** (35/48) | +14.6 pp Hit@5 |

Fresh holdout2 query-type Hit@5 (baseline → after):

| Query type | n | Lexical | Hybrid |
| --- | --- | --- | --- |
| paraphrase | 8 | 75.0% → 87.5% | 75.0% → **100.0%** |
| scenario | 8 | 75.0% → 87.5% | 75.0% → 75.0% |
| colloquial_tr | 8 | 37.5% → 62.5% | 50.0% → 50.0% |
| no_diacritics_tr | 8 | 75.0% → 75.0% | 50.0% → 75.0% |
| scenario_tr | 8 | 37.5% → 50.0% | 12.5% → 50.0% |
| multi_concept | 8 | 100.0% → 100.0% | 87.5% → 87.5% |

### Regression checks (default 201-query suite)

| Metric | v0.4.1 | v0.4.2 |
| --- | --- | --- |
| Curated 99 Hit@5 / nDCG (lexical) | 100% / 0.972 | 100% / **0.972** |
| Curated 99 Hit@5 / nDCG (hybrid) | 100% / 0.960 | 100% / **0.970** |
| Template 30 Hit@5 / nDCG (both) | 100% / 1.000 | 100% / 1.000 |
| Citation integrity (lexical / hybrid) | 100% / 100% | 100% (998/998) / 100% (1005/1005) |
| Composite server eval (lexical / hybrid) | ~0.929 | **0.9496 / 0.9518** |

Fact/item, boss, abstention, grounding and localization checks remain 100% (not reworked
in this round).

## Honest reading and failure analysis

- Fresh holdout2 improved substantially (+10.4 pp lexical, +14.6 pp hybrid Hit@5), and
  curated/template/citations did not regress. However absolute fresh performance is still
  only **73–77% Hit@5** — not solved.
- The dev→fresh gap is very large (100% tuned dev vs 73–77% fresh), showing that alias-heavy
  tuning on small provisional dev sets overfits wording. Further tuning needs fresh dev
  iterations and should not touch holdout2 again.
- Hybrid is **not consistently better** on fresh holdout2 after these changes
  (72.9% vs lexical 77.1% Hit@5); dense expansion helps English paraphrase (100% vs 87.5%)
  and no-diacritics, but dense candidates still hurt some Turkish colloquial/scenario
  queries. Lexical remains the safe default; hybrid advantages are category-dependent.
- Remaining fresh failures share a pattern: unseen paraphrase wording for encounter/topic
  pages (e.g. glowing monument → Shrine; special bench merge → Rune; sunak/dalga → Ritual),
  Turkish morphology/paraphrase (kalkanımı kaldırınca → Block; ıskaladığında → Accuracy;
  kıvılcım çakması → Shock; hasarın bir kısmını kesen → Deflection), and niche endgame
  pages (Simulacrum, Burning Monolith, Trialmaster). Lexical additionally missed Damage
  conversion and Spirit with unseen paraphrase. Labels are provisional; some misses are
  genuinely niche and could be improved with broader concept aliases or an optional
  cross-encoder reranker (separate decision, not added here).

Reports:
- `docs/experiments/2026-12-17-baseline.md` / `...-hybrid-retrieval.md`
- `docs/experiments/2026-12-17-open-ended-dev-{lexical,hybrid}.md`
- `docs/experiments/2026-12-17-open-ended-dev2-{lexical,hybrid}.md`
- `docs/experiments/2026-12-17-open-ended-holdout2-{lexical,hybrid}.md`
- JSON: `evals/results/v0.4.2-*.json`; pre-change baselines:
  `evals/results/v0.4.1-open-ended-{dev2,holdout2}-{lexical,hybrid}.json`.
