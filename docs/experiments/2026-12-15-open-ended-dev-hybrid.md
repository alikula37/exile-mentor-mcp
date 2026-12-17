# ExileMentor Evaluation Report

- Generated: `2026-12-15T18:26:22Z`
- Package: `0.4.1` (git `ef43303`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `hybrid`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 91.7% | 78.2–97.1 | 36 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.620 | 0.515–0.726 | 36 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.659 | 0.567–0.747 | 36 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 18 | 38.9% | 94.4% | 0.624 | 0.632 | 0.594 |
| lang=tr | 18 | 38.9% | 88.9% | 0.616 | 0.685 | 0.614 |
| category=damage | 9 | 44.4% | 66.7% | 0.556 | 0.585 | 0.483 |
| category=defence | 10 | 40.0% | 100.0% | 0.645 | 0.734 | 0.701 |
| category=endgame | 9 | 11.1% | 100.0% | 0.518 | 0.643 | 0.599 |
| category=items | 2 | 50.0% | 100.0% | 0.600 | 0.694 | 0.573 |
| category=multi | 6 | 66.7% | 100.0% | 0.833 | 0.655 | 0.641 |
| query_type=colloquial_tr | 7 | 42.9% | 85.7% | 0.607 | 0.670 | 0.579 |
| query_type=multi_concept | 6 | 66.7% | 100.0% | 0.833 | 0.655 | 0.641 |
| query_type=no_diacritics_tr | 5 | 60.0% | 80.0% | 0.700 | 0.726 | 0.600 |
| query_type=paraphrase | 8 | 50.0% | 87.5% | 0.629 | 0.690 | 0.585 |
| query_type=scenario | 6 | 0.0% | 100.0% | 0.450 | 0.590 | 0.616 |
| query_type=scenario_tr | 4 | 0.0% | 100.0% | 0.458 | 0.598 | 0.618 |
| source=open_ended_dev | 36 | 38.9% | 91.7% | 0.620 | 0.659 | 0.604 |

## Failures / error analysis

3 check(s) failed:

- `retrieval/dev_en_05` `hit_at_5`: expected `['Damage conversion']`, actual `['Crafting', 'The Trial of Chaos', 'Resistance', 'Azmerian wisp', 'Trial of the Sekhemas']`
- `retrieval/dev_tr_05` `hit_at_5`: expected `['Shock']`, actual `['Trial of the Sekhemas', 'Zicoatl, Warden of the Core', 'Armour', 'Xesht, We That Are One', 'Tavakai, the Chieftain']`
- `retrieval/dev_tr_10` `hit_at_5`: expected `['Shock']`, actual `['Benedictus, First Herald of Utopia', 'Delirium', 'Benedictus, First Herald of Utopia', 'Delirium', 'Trial of the Sekhemas']`

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

