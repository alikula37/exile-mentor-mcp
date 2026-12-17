# ExileMentor Evaluation Report

- Generated: `2026-12-17T20:15:45Z`
- Package: `0.4.2` (git `3d637a6`)
- Data: game `1.0.0.4`, knowledge 267 docs / 1871 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `lexical_only`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 100.0% | 90.4–100.0 | 36 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.891 | 0.806–0.965 | 36 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.895 | 0.828–0.953 | 36 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 18 | 72.2% | 100.0% | 0.810 | 0.815 | 0.734 |
| lang=tr | 18 | 94.4% | 100.0% | 0.972 | 0.975 | 0.880 |
| category=damage | 9 | 100.0% | 100.0% | 1.000 | 1.000 | 0.857 |
| category=defence | 10 | 90.0% | 100.0% | 0.950 | 0.963 | 0.854 |
| category=endgame | 9 | 55.6% | 100.0% | 0.694 | 0.769 | 0.740 |
| category=items | 2 | 100.0% | 100.0% | 1.000 | 1.000 | 0.826 |
| category=multi | 6 | 83.3% | 100.0% | 0.889 | 0.776 | 0.748 |
| query_type=colloquial_tr | 7 | 85.7% | 100.0% | 0.929 | 0.947 | 0.841 |
| query_type=multi_concept | 6 | 83.3% | 100.0% | 0.889 | 0.776 | 0.748 |
| query_type=no_diacritics_tr | 5 | 100.0% | 100.0% | 1.000 | 1.000 | 0.854 |
| query_type=paraphrase | 8 | 87.5% | 100.0% | 0.906 | 0.929 | 0.785 |
| query_type=scenario | 6 | 50.0% | 100.0% | 0.667 | 0.749 | 0.699 |
| query_type=scenario_tr | 4 | 100.0% | 100.0% | 1.000 | 1.000 | 0.986 |
| source=open_ended_dev | 36 | 83.3% | 100.0% | 0.891 | 0.895 | 0.807 |

## Failures / error analysis

No failures on the evaluated gold set.

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

