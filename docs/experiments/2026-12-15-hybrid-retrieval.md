# ExileMentor Evaluation Report

- Generated: `2026-12-15T14:28:24Z`
- Package: `0.3.0` (git `eb2b914`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `hybrid`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 100.0% | 96.3–100.0 | 99 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.988 | 0.970–1.000 | 99 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.944 | 0.915–0.972 | 99 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 |
| --- | --- | --- | --- | --- | --- |
| lang=en | 81 | 98.8% | 100.0% | 0.992 | 0.939 |
| lang=tr | 48 | 97.9% | 100.0% | 0.990 | 0.988 |
| category=boss | 49 | 98.0% | 100.0% | 0.986 | 0.979 |
| category=mechanics | 75 | 98.7% | 100.0% | 0.993 | 0.971 |
| category=multi | 5 | 100.0% | 100.0% | 1.000 | 0.534 |
| source=curated | 99 | 98.0% | 100.0% | 0.988 | 0.944 |
| source=template | 30 | 100.0% | 100.0% | 1.000 | 1.000 |

## Failures / error analysis

No failures on the evaluated gold set.

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). The lexical baseline runs on 129 queries; the curated subset is the primary headline and the 30 template queries are reported separately in the breakdown.
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

