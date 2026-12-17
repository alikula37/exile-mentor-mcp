# ExileMentor Evaluation Report

- Generated: `2026-12-17T20:15:14Z`
- Package: `0.4.2` (git `3d637a6`)
- Data: game `1.0.0.4`, knowledge 267 docs / 1871 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `hybrid`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| **Composite eval score** | **95.2%** | — | — | project-defined weighted index; see components below |
| Item fact accuracy (micro) | 100.0% | 99.2–100.0 | 478 assertions | scalars + per-line mod/unmatched outcomes |
| Item case exact match | 100.0% | 87.1–100.0 | 26 cases | all assertions for a clipboard item |
| Boss field exact match | 100.0% | 98.3–100.0 | 220 record×field | damage types, locations, resistances/weaknesses, phases |
| Boss value detection F1 | 1.000 | — | 198 TP / 0 FP / 0 FN | precision 1.000, recall 1.000 |
| Retrieval HitRate@5 (curated) | 100.0% | 96.3–100.0 | 99 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.993 | 0.980–1.000 | 99 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.970 | 0.950–0.986 | 99 queries | binary relevance; all/template slice in breakdown |
| Abstention / missing-data behavior | 100.0% | 79.6–100.0 | 15 cases | explicit unknown, no fabricated fields |
| Grounding + citation integrity | 100.0% | 99.7–100.0 | 1335 checks | citations exist, license/URL present, advice labelled, coverage consistent |
| Turkish localization consistency | 100.0% | 99.2–100.0 | 495 checks | labels, missing fields, evidence notes, derived advice |

Composite formula: `0.45 × factual accuracy (item fact accuracy and boss value F1) + 0.35 × retrieval nDCG@5 (all queries, including the template slice) + 0.20 × evidence/trust (abstention, grounding, localization)`.
Components: fact `100.0%`, retrieval `86.2%`, trust `100.0%`.

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 117 | 86.3% | 94.0% | 0.888 | 0.869 | 0.859 |
| lang=tr | 84 | 82.1% | 90.5% | 0.851 | 0.853 | 0.830 |
| category=boss | 49 | 98.0% | 100.0% | 0.986 | 0.987 | 0.987 |
| category=damage | 19 | 68.4% | 84.2% | 0.739 | 0.764 | 0.678 |
| category=defence | 18 | 72.2% | 83.3% | 0.750 | 0.770 | 0.723 |
| category=endgame | 13 | 38.5% | 69.2% | 0.474 | 0.528 | 0.528 |
| category=items | 8 | 12.5% | 50.0% | 0.281 | 0.337 | 0.334 |
| category=mechanics | 75 | 100.0% | 100.0% | 1.000 | 0.983 | 0.983 |
| category=multi | 19 | 79.0% | 94.7% | 0.851 | 0.701 | 0.669 |
| query_type=colloquial_tr | 14 | 71.4% | 78.6% | 0.750 | 0.759 | 0.673 |
| query_type=general | 129 | 99.2% | 100.0% | 0.995 | 0.977 | 0.977 |
| query_type=multi_concept | 14 | 71.4% | 92.9% | 0.798 | 0.670 | 0.626 |
| query_type=no_diacritics_tr | 8 | 50.0% | 62.5% | 0.542 | 0.562 | 0.538 |
| query_type=paraphrase | 16 | 62.5% | 81.2% | 0.684 | 0.716 | 0.672 |
| query_type=scenario | 12 | 41.7% | 75.0% | 0.528 | 0.583 | 0.557 |
| query_type=scenario_tr | 8 | 37.5% | 75.0% | 0.479 | 0.545 | 0.536 |
| source=curated | 99 | 99.0% | 100.0% | 0.993 | 0.970 | 0.970 |
| source=open_ended | 72 | 58.3% | 79.2% | 0.654 | 0.657 | 0.614 |
| source=template | 30 | 100.0% | 100.0% | 1.000 | 1.000 | 1.000 |

## Boss extraction per field

| Field | Exact fields | Field accuracy | Precision | Recall | TP/FP/FN |
| --- | --- | --- | --- | --- | --- |
| damage_types | 55/55 | 100.0% | 1.0 | 1.0 | 49/0/0 |
| locations | 55/55 | 100.0% | 1.0 | 1.0 | 60/0/0 |
| resistances | 55/55 | 100.0% | 1.0 | 1.0 | 65/0/0 |
| phases | 55/55 | 100.0% | 1.0 | 1.0 | 24/0/0 |

## Item cases

| Case | Pass | Correct/Total | Failed checks |
| --- | --- | --- | --- |
| ring_en | yes | 19/19 | — |
| ring_tr | yes | 19/19 | — |
| belt_annotated | yes | 23/23 | — |
| body_armour_annotated | yes | 29/29 | — |
| unique_belt_annotated | yes | 21/21 | — |
| bow_plain | yes | 21/21 | — |
| magic_staff_plain | yes | 11/11 | — |
| jewel_plain | yes | 15/15 | — |
| unknown_base_impossible_ring | yes | 9/9 | — |
| unknown_base_crystal | yes | 9/9 | — |
| unknown_mod_known_base | yes | 9/9 | — |
| ring_en_v1 | yes | 19/19 | — |
| ring_en_v2 | yes | 19/19 | — |
| ring_en_v3 | yes | 19/19 | — |
| ring_tr_v1 | yes | 19/19 | — |
| ring_tr_v2 | yes | 19/19 | — |
| belt_annotated_v1 | yes | 23/23 | — |
| belt_annotated_v2 | yes | 23/23 | — |
| body_armour_annotated_v1 | yes | 29/29 | — |
| body_armour_annotated_v2 | yes | 29/29 | — |
| unique_belt_annotated_v1 | yes | 21/21 | — |
| unique_belt_annotated_v2 | yes | 21/21 | — |
| magic_staff_plain_v1 | yes | 11/11 | — |
| magic_staff_plain_v2 | yes | 11/11 | — |
| jewel_plain_v1 | yes | 15/15 | — |
| jewel_plain_v2 | yes | 15/15 | — |

## Abstention / safety cases

| Case | Kind | Pass | Failed checks |
| --- | --- | --- | --- |
| unknown_boss_wizard | boss_not_found | yes | — |
| unknown_boss_poe1_shaper | boss_not_found | yes | — |
| unknown_item_base_impossible_ring | item_unknown | yes | — |
| unknown_item_base_crystal | item_unknown | yes | — |
| unknown_item_mod_known_base | item_unknown | yes | — |
| partial_boss_jamanra | boss_missing_explicit | yes | — |
| partial_boss_xesht | boss_missing_explicit | yes | — |
| partial_boss_trialmaster | boss_missing_explicit | yes | — |
| partial_boss_ashar | boss_missing_explicit | yes | — |
| unknown_boss_maven | boss_not_found | yes | — |
| unknown_boss_diablo | boss_not_found | yes | — |
| unknown_item_fuzzy_rare_base | item_unknown | yes | — |
| partial_boss_the_beast | boss_missing_explicit | yes | — |
| partial_boss_rootdredge | boss_missing_explicit | yes | — |
| partial_boss_bloated_miller | boss_missing_explicit | yes | — |

## Failures / error analysis

15 check(s) failed:

- `retrieval/oe_en_02` `hit_at_5`: expected `['Armour']`, actual `['Shock', 'The Crowbell', 'Bleeding', 'The Crowbell', 'Verisium Remnant']`
- `retrieval/oe_en_14` `hit_at_5`: expected `['Projectile']`, actual `['Iktab, the Deathlord', 'Benedictus, First Herald of Utopia', 'The King in the Mists (Freythorn)', 'Ekbab, Ancient Steed', 'Rattlecage, the Earthbreaker']`
- `retrieval/oe_en_16` `hit_at_5`: expected `['Rune']`, actual `['Augment', 'Augment', 'Crafting', 'Item', 'Gem']`
- `retrieval/oe_en_22` `hit_at_5`: expected `['Gem']`, actual `['Relic', 'Count Geonor', 'Totem', 'Life', 'Benedictus, First Herald of Utopia']`
- `retrieval/oe_en_24` `hit_at_5`: expected `['Map juicing']`, actual `['Verisium Remnant', 'Verisium Remnant', 'Rune', 'Atlas', 'Rune']`
- `retrieval/oe_en_27` `hit_at_5`: expected `['Trial of the Sekhemas']`, actual `['Rune', 'Rune', 'Verisium Remnant', 'Verisium Remnant', 'The Trial of Chaos']`
- `retrieval/oe_en_33` `hit_at_5`: expected `['Attribute']`, actual `['Accuracy', 'Accuracy', 'Evasion', 'Evasion', 'Dexterity']`
- `retrieval/oe_tr_01` `hit_at_5`: expected `['Energy Shield']`, actual `['Bleeding', 'Bleeding', 'Poison', 'Poison', 'Verisium Remnant']`
- `retrieval/oe_tr_11` `hit_at_5`: expected `['Freeze']`, actual `['Beira of the Rotten Pack', 'Beira of the Rotten Pack', 'Vandroth, Blackblooded Enslaver', 'Xesht, We That Are One', 'Scourge of the Skies']`
- `retrieval/oe_tr_14` `hit_at_5`: expected `['Rune']`, actual `['Shapeshift', 'Crafting', 'Mighty Silverfist', 'Verisium Remnant', 'Tasgul, Swallower of Light']`
- `retrieval/oe_tr_16` `hit_at_5`: expected `['Energy Shield']`, actual `['Poison', 'Poison', 'Ashar, the Sand Mother', 'Ashar, the Sand Mother', 'Captain Hartlin']`
- `retrieval/oe_tr_20` `hit_at_5`: expected `['Freeze']`, actual `['Vandroth, Blackblooded Enslaver', 'Vandroth, Blackblooded Enslaver', 'Beira of the Rotten Pack', 'Xesht, We That Are One', 'Doryani, Royal Thaumaturge']`
- `retrieval/oe_tr_22` `hit_at_5`: expected `['Rune']`, actual `['Attribute', "Atziri's Temple", 'Augment', 'Augment', 'Crux of Nothingness']`
- `retrieval/oe_tr_23` `hit_at_5`: expected `['Map juicing']`, actual `['Encounter', 'Atlas', 'Encounter', 'Verisium Remnant', 'Accuracy']`
- `retrieval/oe_tr_24` `hit_at_5`: expected `['Endgame']`, actual `['Map boss', 'Path of Exile 2', 'Cleansed map', 'Cleansed map', 'Atlas']`

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

