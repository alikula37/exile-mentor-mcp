# ExileMentor Evaluation Report

- Generated: `2026-12-17T20:15:56Z`
- Package: `0.4.2` (git `3d637a6`)
- Data: game `1.0.0.4`, knowledge 267 docs / 1871 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `lexical_only`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 100.0% | 94.0–100.0 | 60 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.889 | 0.832–0.945 | 60 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.899 | 0.855–0.943 | 60 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 28 | 75.0% | 100.0% | 0.863 | 0.865 | 0.767 |
| lang=tr | 32 | 84.4% | 100.0% | 0.912 | 0.930 | 0.819 |
| category=damage | 9 | 77.8% | 100.0% | 0.889 | 0.918 | 0.807 |
| category=defence | 17 | 100.0% | 100.0% | 1.000 | 1.000 | 0.845 |
| category=endgame | 11 | 54.5% | 100.0% | 0.758 | 0.820 | 0.775 |
| category=items | 11 | 81.8% | 100.0% | 0.909 | 0.933 | 0.848 |
| category=multi | 12 | 75.0% | 100.0% | 0.836 | 0.785 | 0.684 |
| query_type=colloquial_tr | 10 | 100.0% | 100.0% | 1.000 | 1.000 | 0.845 |
| query_type=multi_concept | 12 | 75.0% | 100.0% | 0.836 | 0.785 | 0.684 |
| query_type=no_diacritics_tr | 8 | 87.5% | 100.0% | 0.938 | 0.954 | 0.849 |
| query_type=paraphrase | 12 | 83.3% | 100.0% | 0.917 | 0.939 | 0.823 |
| query_type=scenario | 10 | 70.0% | 100.0% | 0.833 | 0.876 | 0.793 |
| query_type=scenario_tr | 8 | 62.5% | 100.0% | 0.812 | 0.862 | 0.805 |
| source=open_ended_dev_v2 | 60 | 80.0% | 100.0% | 0.889 | 0.899 | 0.795 |

## Failures / error analysis

No failures on the evaluated gold set.

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

