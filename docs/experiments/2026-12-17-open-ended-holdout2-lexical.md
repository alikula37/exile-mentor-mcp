# ExileMentor Evaluation Report

- Generated: `2026-12-17T20:16:12Z`
- Package: `0.4.2` (git `3d637a6`)
- Data: game `1.0.0.4`, knowledge 267 docs / 1871 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `lexical_only`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 77.1% | 63.5–86.7 | 48 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.529 | 0.423–0.652 | 48 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.552 | 0.455–0.661 | 48 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 20 | 50.0% | 90.0% | 0.629 | 0.657 | 0.645 |
| lang=tr | 28 | 35.7% | 67.9% | 0.458 | 0.476 | 0.484 |
| category=damage | 8 | 50.0% | 62.5% | 0.562 | 0.579 | 0.499 |
| category=defence | 12 | 33.3% | 75.0% | 0.458 | 0.530 | 0.548 |
| category=endgame | 14 | 28.6% | 64.3% | 0.395 | 0.456 | 0.487 |
| category=items | 6 | 33.3% | 100.0% | 0.555 | 0.665 | 0.684 |
| category=multi | 8 | 75.0% | 100.0% | 0.817 | 0.640 | 0.620 |
| query_type=colloquial_tr | 8 | 25.0% | 62.5% | 0.375 | 0.438 | 0.383 |
| query_type=multi_concept | 8 | 75.0% | 100.0% | 0.817 | 0.640 | 0.620 |
| query_type=no_diacritics_tr | 8 | 50.0% | 75.0% | 0.604 | 0.641 | 0.683 |
| query_type=paraphrase | 8 | 50.0% | 87.5% | 0.635 | 0.695 | 0.641 |
| query_type=scenario | 8 | 25.0% | 87.5% | 0.438 | 0.544 | 0.605 |
| query_type=scenario_tr | 8 | 25.0% | 50.0% | 0.306 | 0.352 | 0.373 |
| source=open_ended_holdout_v2 | 48 | 41.7% | 77.1% | 0.529 | 0.552 | 0.551 |

## Failures / error analysis

11 check(s) failed:

- `retrieval/ho2_en_03` `hit_at_5`: expected `['Damage conversion']`, actual `['Weapon', 'Benedictus, First Herald of Utopia', 'Benedictus, First Herald of Utopia', 'Armour', 'The Bodach']`
- `retrieval/ho2_en_13` `hit_at_5`: expected `['Shrine']`, actual `['Encounter', 'Encounter', 'Delirium', 'Ritual', 'Breach']`
- `retrieval/ho2_tr_02` `hit_at_5`: expected `['Block']`, actual `['Torvian, Hand of the Saviour', 'Verisium Remnant', 'Evasion', 'Poison', 'Bleeding']`
- `retrieval/ho2_tr_03` `hit_at_5`: expected `['Accuracy']`, actual `['Trial of the Sekhemas', 'The Trial of Chaos', 'Trial of the Sekhemas', 'The Trial of Chaos', 'Mektul, the Forgemaster']`
- `retrieval/ho2_tr_05` `hit_at_5`: expected `['Shock']`, actual `['Xesht, We That Are One', 'Thorns', 'Block', 'Ignite', 'Viper Napuatzi']`
- `retrieval/ho2_tr_14` `hit_at_5`: expected `['Spirit']`, actual `['Reservation', 'Minion', 'Minion', 'Reservation', 'Gem']`
- `retrieval/ho2_tr_15` `hit_at_5`: expected `['Deflection']`, actual `['Evasion', 'Accuracy', 'Critical hit', 'Critical hit', 'Poison']`
- `retrieval/ho2_tr_20` `hit_at_5`: expected `['Simulacrum']`, actual `['Map boss', 'Cleansed map', 'Cleansed map', 'Map boss', 'Atlas']`
- `retrieval/ho2_tr_21` `hit_at_5`: expected `['The Burning Monolith']`, actual `['Azarian, the Forsaken Son', 'Azarian, the Forsaken Son', 'Map boss', 'Captain Hartlin', 'Map boss']`
- `retrieval/ho2_tr_23` `hit_at_5`: expected `['Expedition']`, actual `['Encounter', 'Encounter', 'Verisium Remnant', 'Verisium Remnant', 'Blackjaw, the Remnant']`
- `retrieval/ho2_tr_24` `hit_at_5`: expected `['Ritual']`, actual `['Encounter', 'Verisium Remnant', 'Encounter', 'Simulacrum', 'Simulacrum']`

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

