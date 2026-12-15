# ExileMentor Evaluation Report

- Generated: `2026-12-15T17:40:21Z`
- Package: `0.4.0` (git `cbbb570`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `hybrid`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 100.0% | 96.3–100.0 | 99 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.988 | 0.970–1.000 | 99 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.944 | 0.915–0.972 | 99 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 117 | 79.5% | 91.5% | 0.841 | 0.805 | 0.795 |
| lang=tr | 84 | 66.7% | 78.6% | 0.712 | 0.711 | 0.702 |
| category=boss | 49 | 98.0% | 100.0% | 0.986 | 0.979 | 0.979 |
| category=damage | 19 | 31.6% | 79.0% | 0.477 | 0.554 | 0.492 |
| category=defence | 18 | 22.2% | 44.4% | 0.306 | 0.340 | 0.340 |
| category=endgame | 13 | 23.1% | 38.5% | 0.282 | 0.308 | 0.305 |
| category=items | 8 | 12.5% | 37.5% | 0.219 | 0.258 | 0.214 |
| category=mechanics | 75 | 98.7% | 100.0% | 0.993 | 0.971 | 0.971 |
| category=multi | 19 | 68.4% | 94.7% | 0.807 | 0.548 | 0.526 |
| query_type=colloquial_tr | 14 | 14.3% | 57.1% | 0.282 | 0.353 | 0.333 |
| query_type=general | 129 | 98.5% | 100.0% | 0.991 | 0.957 | 0.957 |
| query_type=multi_concept | 14 | 57.1% | 92.9% | 0.738 | 0.553 | 0.523 |
| query_type=no_diacritics_tr | 8 | 25.0% | 37.5% | 0.292 | 0.312 | 0.293 |
| query_type=paraphrase | 16 | 31.2% | 68.8% | 0.455 | 0.513 | 0.457 |
| query_type=scenario | 12 | 33.3% | 66.7% | 0.451 | 0.505 | 0.486 |
| query_type=scenario_tr | 8 | 12.5% | 12.5% | 0.125 | 0.125 | 0.125 |
| source=curated | 99 | 98.0% | 100.0% | 0.988 | 0.944 | 0.944 |
| source=open_ended | 72 | 30.6% | 61.1% | 0.421 | 0.423 | 0.396 |
| source=template | 30 | 100.0% | 100.0% | 1.000 | 1.000 | 1.000 |

## Failures / error analysis

28 check(s) failed:

- `retrieval/oe_en_01` `hit_at_5`: expected `['Energy Shield']`, actual `['Breach', 'The King in the Mists', 'Encounter', 'Kabala, Constrictor Queen', 'Version 1.0.0']`
- `retrieval/oe_en_02` `hit_at_5`: expected `['Armour']`, actual `['Shock', 'The Crowbell', 'Bleeding', 'The Crowbell', 'Version 1.0.0']`
- `retrieval/oe_en_05` `hit_at_5`: expected `['Deflection']`, actual `['Armour', 'Krutog, Lord of Kin', 'Version 1.0.0', 'Block', 'Resistance']`
- `retrieval/oe_en_14` `hit_at_5`: expected `['Projectile']`, actual `['Iktab, the Deathlord', 'Benedictus, First Herald of Utopia', 'Rattlecage, the Earthbreaker', 'Lachlann of Endless Lament', 'Lachlann of Endless Lament']`
- `retrieval/oe_en_16` `hit_at_5`: expected `['Rune']`, actual `['Version 1.0.0', 'Version 1.0.0', 'Version 1.0.0', 'Version 1.0.0', 'Benedictus, First Herald of Utopia']`
- `retrieval/oe_en_18` `hit_at_5`: expected `['Energy Shield']`, actual `['Bleeding', 'Benedictus, First Herald of Utopia', 'Benedictus, First Herald of Utopia', 'Life', 'Benedictus, First Herald of Utopia']`
- `retrieval/oe_en_22` `hit_at_5`: expected `['Gem']`, actual `['Relic', 'Count Geonor', 'Version 1.0.0', 'Life', 'Version 1.0.0']`
- `retrieval/oe_en_23` `hit_at_5`: expected `['Modifier']`, actual `['Rarity', 'Crafting', 'Waystone', 'Rarity', 'Version 1.0.0']`
- `retrieval/oe_en_27` `hit_at_5`: expected `['Trial of the Sekhemas']`, actual `['Rune', 'Rune', 'Verisium Remnant', 'Rune', 'Difficulty']`
- `retrieval/oe_en_33` `hit_at_5`: expected `['Attribute']`, actual `['Evasion', 'Intelligence', 'Poison', 'Accuracy', 'Version 1.0.0']`
- `retrieval/oe_tr_01` `hit_at_5`: expected `['Energy Shield']`, actual `['Poison', 'Bleeding', 'Bleeding', 'Bleeding', 'Version 1.0.0']`
- `retrieval/oe_tr_03` `hit_at_5`: expected `['Block']`, actual `['Lachlann of Endless Lament', 'The Arbiter of Ash', 'Zicoatl, Warden of the Core', 'Energy Shield', 'Version 1.0.0']`
- `retrieval/oe_tr_04` `hit_at_5`: expected `['Deflection']`, actual `['Shock', 'Evasion', 'Ailment', 'Critical hit', 'Evasion']`
- `retrieval/oe_tr_05` `hit_at_5`: expected `['Recoup']`, actual `['Version 1.0.0', 'Damage conversion', 'Ekbab, Ancient Steed', 'Zicoatl, Warden of the Core', 'Minion']`
- `retrieval/oe_tr_10` `hit_at_5`: expected `['Shock']`, actual `['Version 1.0.0', 'Benedictus, First Herald of Utopia', 'Version 1.0.0', 'Benedictus, First Herald of Utopia', 'Version 1.0.0']`
- `retrieval/oe_tr_14` `hit_at_5`: expected `['Rune']`, actual `['Version 1.0.0', 'Shapeshift', 'Version 1.0.0', 'Version 1.0.0', 'Version 1.0.0']`
- `retrieval/oe_tr_16` `hit_at_5`: expected `['Energy Shield']`, actual `['Poison', 'Captain Hartlin', 'Poison', 'Poison', 'Freeze']`
- `retrieval/oe_tr_17` `hit_at_5`: expected `['Block']`, actual `['Mektul, the Forgemaster', 'Path of Exile 2', 'Mektul, the Forgemaster', 'Scourge of the Skies', 'Thorns']`
- `retrieval/oe_tr_19` `hit_at_5`: expected `['Shock']`, actual `['Benedictus, First Herald of Utopia', 'Attribute', 'Benedictus, First Herald of Utopia', 'Poison', 'Benedictus, First Herald of Utopia']`
- `retrieval/oe_tr_20` `hit_at_5`: expected `['Freeze']`, actual `['Xesht, We That Are One', 'Twisted Domain', 'Shock', 'Damage', 'Count Geonor']`
- `retrieval/oe_tr_22` `hit_at_5`: expected `['Rune']`, actual `['Strength', 'The Trial of Chaos', 'Strength', 'Distance', 'Strength']`
- `retrieval/oe_tr_23` `hit_at_5`: expected `['Map juicing']`, actual `["Atziri's Temple", 'Encounter', "Atziri's Temple", 'Encounter', 'Vessel of Kulemak']`
- `retrieval/oe_tr_24` `hit_at_5`: expected `['Endgame']`, actual `['Map boss', 'Path of Exile 2', 'Trial of the Sekhemas', 'Cleansed map', 'Version 1.0.0']`
- `retrieval/oe_tr_25` `hit_at_5`: expected `['Waystone']`, actual `['Gem', "Atziri's Temple", 'Gem', 'Trading', 'Gem']`
- `retrieval/oe_tr_28` `hit_at_5`: expected `['Delirium']`, actual `['Twisted Domain', 'The Brambleghast', 'Freeze', 'Version 1.0.0', 'Version 1.0.0']`
- `retrieval/oe_tr_29` `hit_at_5`: expected `['Expedition']`, actual `['Verisium Remnant', 'Encounter', 'Difficulty', 'Pinnacle encounter', 'Verisium Remnant']`
- `retrieval/oe_tr_30` `hit_at_5`: expected `['Essence (encounter)']`, actual `['Freeze', 'Twisted Domain', 'Freeze', 'Version 1.0.0', 'Freeze']`
- `retrieval/oe_tr_27` `hit_at_5`: expected `['Ritual']`, actual `['Vessel of Kulemak', "Atziri's Temple", 'The Trial of Chaos', 'Zicoatl, Warden of the Core', 'Version 1.0.0']`

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

