# ExileMentor Evaluation Report

- Generated: `2026-12-17T20:16:18Z`
- Package: `0.4.2` (git `3d637a6`)
- Data: game `1.0.0.4`, knowledge 267 docs / 1871 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `hybrid`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 72.9% | 59.0–83.4 | 48 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.518 | 0.409–0.642 | 48 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.546 | 0.445–0.662 | 48 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 20 | 45.0% | 90.0% | 0.603 | 0.649 | 0.664 |
| lang=tr | 28 | 39.3% | 60.7% | 0.458 | 0.473 | 0.505 |
| category=damage | 8 | 62.5% | 75.0% | 0.656 | 0.679 | 0.605 |
| category=defence | 12 | 50.0% | 75.0% | 0.565 | 0.610 | 0.613 |
| category=endgame | 14 | 14.3% | 57.1% | 0.281 | 0.352 | 0.445 |
| category=items | 6 | 33.3% | 83.3% | 0.514 | 0.594 | 0.645 |
| category=multi | 8 | 62.5% | 87.5% | 0.729 | 0.625 | 0.639 |
| query_type=colloquial_tr | 8 | 37.5% | 50.0% | 0.417 | 0.438 | 0.399 |
| query_type=multi_concept | 8 | 62.5% | 87.5% | 0.729 | 0.625 | 0.639 |
| query_type=no_diacritics_tr | 8 | 50.0% | 75.0% | 0.594 | 0.633 | 0.662 |
| query_type=paraphrase | 8 | 75.0% | 100.0% | 0.823 | 0.866 | 0.819 |
| query_type=scenario | 8 | 0.0% | 75.0% | 0.248 | 0.371 | 0.465 |
| query_type=scenario_tr | 8 | 25.0% | 50.0% | 0.300 | 0.347 | 0.442 |
| source=open_ended_holdout_v2 | 48 | 41.7% | 72.9% | 0.518 | 0.546 | 0.571 |

## Failures / error analysis

14 check(s) failed:

- `retrieval/ho2_en_13` `hit_at_5`: expected `['Shrine']`, actual `['Encounter', 'Encounter', 'Jamanra, the Abomination', 'Expedition', 'Expedition']`
- `retrieval/ho2_en_14` `hit_at_5`: expected `['Rune']`, actual `['Augment', 'Augment', 'Crafting', 'Item', 'Path of Exile 2']`
- `retrieval/ho2_tr_02` `hit_at_5`: expected `['Block']`, actual `['Verisium Remnant', 'Evasion', 'Energy Shield', 'Critical hit', 'Critical hit']`
- `retrieval/ho2_tr_03` `hit_at_5`: expected `['Accuracy']`, actual `['Attribute', 'Trial of the Sekhemas', 'Torvian, Hand of the Saviour', 'The Trial of Chaos', 'Trial of the Sekhemas']`
- `retrieval/ho2_tr_05` `hybrid_mode`: expected `hybrid`, actual `lexical_only`
- `retrieval/ho2_tr_05` `hit_at_5`: expected `['Shock']`, actual `['Xesht, We That Are One', 'Thorns', 'Block', 'Ignite', 'Viper Napuatzi']`
- `retrieval/ho2_tr_07` `hit_at_5`: expected `['Ritual']`, actual `['Encounter', 'Encounter', 'Pinnacle encounter', 'Simulacrum', 'Expedition']`
- `retrieval/ho2_tr_10` `hit_at_5`: expected `['Armour']`, actual `['Spell', 'Ignagduk, the Bog Witch', 'Spell', 'The Brambleghast', 'Azarian, the Forsaken Son']`
- `retrieval/ho2_tr_15` `hit_at_5`: expected `['Deflection']`, actual `["Asinia, the Praetor's Consort", 'Evasion', 'Accuracy', 'Crux of Nothingness', 'Poison']`
- `retrieval/ho2_tr_20` `hit_at_5`: expected `['Simulacrum']`, actual `['Distance', 'Map boss', 'Shrine', 'Cleansed map', 'Trial of the Sekhemas']`
- `retrieval/ho2_tr_21` `hit_at_5`: expected `['The Burning Monolith']`, actual `['Pinnacle encounter', 'Map boss', 'Map boss', 'Azarian, the Forsaken Son', 'Crux of Nothingness']`
- `retrieval/ho2_tr_22` `hit_at_5`: expected `['The Trialmaster']`, actual `['Pinnacle encounter', 'The Arbiter of Divinity', 'Azarian, the Forsaken Son', 'Map boss', 'Azarian, the Forsaken Son']`
- `retrieval/ho2_tr_24` `hit_at_5`: expected `['Ritual']`, actual `['Encounter', 'Difficulty', 'Verisium Remnant', "Asinia, the Praetor's Consort", 'Encounter']`
- `retrieval/ho2_tr_28` `hit_at_5`: expected `['Attack', 'Spell']`, actual `['The Crowbell', 'Thorns', 'Attribute', 'Weapon', 'Thorns']`

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

