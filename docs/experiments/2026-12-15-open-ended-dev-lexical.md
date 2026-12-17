# ExileMentor Evaluation Report

- Generated: `2026-12-15T18:26:15Z`
- Package: `0.4.1` (git `ef43303`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `lexical_only`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 83.3% | 68.1–92.1 | 36 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.725 | 0.583–0.854 | 36 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.732 | 0.600–0.854 | 36 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 18 | 50.0% | 77.8% | 0.588 | 0.601 | 0.554 |
| lang=tr | 18 | 83.3% | 88.9% | 0.861 | 0.864 | 0.788 |
| category=damage | 9 | 66.7% | 66.7% | 0.667 | 0.667 | 0.581 |
| category=defence | 10 | 80.0% | 90.0% | 0.850 | 0.863 | 0.772 |
| category=endgame | 9 | 55.6% | 100.0% | 0.694 | 0.769 | 0.740 |
| category=items | 2 | 50.0% | 50.0% | 0.500 | 0.500 | 0.413 |
| category=multi | 6 | 66.7% | 83.3% | 0.722 | 0.635 | 0.622 |
| query_type=colloquial_tr | 7 | 71.4% | 85.7% | 0.786 | 0.804 | 0.723 |
| query_type=multi_concept | 6 | 66.7% | 83.3% | 0.722 | 0.635 | 0.622 |
| query_type=no_diacritics_tr | 5 | 80.0% | 80.0% | 0.800 | 0.800 | 0.689 |
| query_type=paraphrase | 8 | 62.5% | 75.0% | 0.656 | 0.679 | 0.578 |
| query_type=scenario | 6 | 33.3% | 83.3% | 0.500 | 0.582 | 0.561 |
| query_type=scenario_tr | 4 | 100.0% | 100.0% | 1.000 | 1.000 | 0.986 |
| source=open_ended_dev | 36 | 66.7% | 83.3% | 0.725 | 0.732 | 0.671 |

## Failures / error analysis

6 check(s) failed:

- `retrieval/dev_en_05` `hit_at_5`: expected `['Damage conversion']`, actual `['The Trial of Chaos', 'Azmerian wisp', 'Trial of the Sekhemas', 'Xyclucian, the Chimera', 'Crafting']`
- `retrieval/dev_en_07` `hit_at_5`: expected `['Augment']`, actual `['Expedition', 'Atziri, the Red Queen', 'Doryani, Royal Thaumaturge', 'Equipment', 'The Genesis Tree']`
- `retrieval/dev_en_11` `hit_at_5`: expected `['Recoup']`, actual `['Leech', 'Zarokh, the Temporal', 'Zarokh, the Temporal', 'Lumerius, the Saviour', 'Xipocado, Royal Architect']`
- `retrieval/dev_en_16` `hit_at_5`: expected `['Leech', 'Recoup']`, actual `['The Aberration', 'Benedictus, First Herald of Utopia', 'The Crowbell', 'The Crowbell', 'The Bloated Miller']`
- `retrieval/dev_tr_05` `hit_at_5`: expected `['Shock']`, actual `['Trial of the Sekhemas', 'Xesht, We That Are One', 'Tavakai, the Chieftain', 'The Arbiter of Divinity', 'Zarokh, the Temporal']`
- `retrieval/dev_tr_10` `hit_at_5`: expected `['Shock']`, actual `['Benedictus, First Herald of Utopia', 'Benedictus, First Herald of Utopia', 'Damage', 'Vessel of Kulemak', 'Trial of the Sekhemas']`

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

