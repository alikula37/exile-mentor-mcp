# ExileMentor Evaluation Report

- Generated: `2026-12-15T18:25:50Z`
- Package: `0.4.1` (git `ef43303`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `hybrid`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 100.0% | 96.3–100.0 | 99 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.983 | 0.961–1.000 | 99 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.960 | 0.936–0.981 | 99 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 | Graded nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| lang=en | 117 | 79.5% | 91.5% | 0.841 | 0.826 | 0.818 |
| lang=tr | 84 | 72.6% | 84.5% | 0.779 | 0.783 | 0.763 |
| category=boss | 49 | 98.0% | 100.0% | 0.986 | 0.987 | 0.987 |
| category=damage | 19 | 36.8% | 79.0% | 0.524 | 0.590 | 0.523 |
| category=defence | 18 | 38.9% | 61.1% | 0.472 | 0.507 | 0.486 |
| category=endgame | 13 | 30.8% | 53.8% | 0.397 | 0.433 | 0.426 |
| category=items | 8 | 25.0% | 37.5% | 0.312 | 0.329 | 0.266 |
| category=mechanics | 75 | 97.3% | 100.0% | 0.987 | 0.974 | 0.974 |
| category=multi | 19 | 68.4% | 94.7% | 0.807 | 0.656 | 0.633 |
| query_type=colloquial_tr | 14 | 42.9% | 71.4% | 0.542 | 0.585 | 0.522 |
| query_type=general | 129 | 97.7% | 100.0% | 0.987 | 0.969 | 0.969 |
| query_type=multi_concept | 14 | 57.1% | 92.9% | 0.738 | 0.630 | 0.599 |
| query_type=no_diacritics_tr | 8 | 37.5% | 50.0% | 0.417 | 0.438 | 0.396 |
| query_type=paraphrase | 16 | 31.2% | 68.8% | 0.455 | 0.513 | 0.467 |
| query_type=scenario | 12 | 33.3% | 66.7% | 0.451 | 0.505 | 0.495 |
| query_type=scenario_tr | 8 | 25.0% | 37.5% | 0.312 | 0.329 | 0.307 |
| source=curated | 99 | 97.0% | 100.0% | 0.983 | 0.960 | 0.960 |
| source=open_ended | 72 | 38.9% | 68.1% | 0.506 | 0.520 | 0.482 |
| source=template | 30 | 100.0% | 100.0% | 1.000 | 1.000 | 1.000 |

## Failures / error analysis

23 check(s) failed:

- `retrieval/oe_en_01` `hit_at_5`: expected `['Energy Shield']`, actual `['Breach', 'The King in the Mists', 'Encounter', 'The Rotten Druid', 'Kabala, Constrictor Queen']`
- `retrieval/oe_en_02` `hit_at_5`: expected `['Armour']`, actual `['Shock', 'The Crowbell', 'Bleeding', 'The Crowbell', 'Verisium Remnant']`
- `retrieval/oe_en_05` `hit_at_5`: expected `['Deflection']`, actual `['Armour', 'Evasion', 'Resistance', 'Evasion', 'Mighty Silverfist']`
- `retrieval/oe_en_14` `hit_at_5`: expected `['Projectile']`, actual `['Iktab, the Deathlord', 'Benedictus, First Herald of Utopia', 'The King in the Mists (Freythorn)', 'Ekbab, Ancient Steed', 'Rattlecage, the Earthbreaker']`
- `retrieval/oe_en_16` `hit_at_5`: expected `['Rune']`, actual `['Version 1.0.0', 'Version 1.0.0', 'Benedictus, First Herald of Utopia', 'Verisium Remnant', 'Crafting']`
- `retrieval/oe_en_18` `hit_at_5`: expected `['Energy Shield']`, actual `['Bleeding', 'Benedictus, First Herald of Utopia', 'Benedictus, First Herald of Utopia', 'Life', 'Trial of the Sekhemas']`
- `retrieval/oe_en_22` `hit_at_5`: expected `['Gem']`, actual `['Relic', 'Count Geonor', 'Life', 'Totem', 'Benedictus, First Herald of Utopia']`
- `retrieval/oe_en_23` `hit_at_5`: expected `['Modifier']`, actual `['Rarity', 'Crafting', 'Waystone', 'Rarity', 'Strongbox']`
- `retrieval/oe_en_27` `hit_at_5`: expected `['Trial of the Sekhemas']`, actual `['Rune', 'Rune', 'Verisium Remnant', 'Difficulty', 'Zarokh, the Temporal']`
- `retrieval/oe_en_33` `hit_at_5`: expected `['Attribute']`, actual `['Evasion', 'Accuracy', 'Soul core', 'Intelligence', 'Poison']`
- `retrieval/oe_tr_01` `hit_at_5`: expected `['Energy Shield']`, actual `['Poison', 'Bleeding', 'Bleeding', 'Viper Napuatzi', 'Poison']`
- `retrieval/oe_tr_04` `hit_at_5`: expected `['Deflection']`, actual `['Shock', 'Evasion', 'Ailment', 'Critical hit', 'Evasion']`
- `retrieval/oe_tr_10` `hit_at_5`: expected `['Shock']`, actual `['Benedictus, First Herald of Utopia', 'The Trial of Chaos', 'Benedictus, First Herald of Utopia', 'Trial of the Sekhemas', 'The Trial of Chaos']`
- `retrieval/oe_tr_14` `hit_at_5`: expected `['Rune']`, actual `['Shapeshift', 'Crafting', 'Mighty Silverfist', 'Verisium Remnant', 'Tasgul, Swallower of Light']`
- `retrieval/oe_tr_16` `hit_at_5`: expected `['Energy Shield']`, actual `['Poison', 'Captain Hartlin', 'Poison', 'Freeze', 'Rootdredge']`
- `retrieval/oe_tr_19` `hit_at_5`: expected `['Shock']`, actual `['Verisium Remnant', 'Benedictus, First Herald of Utopia', 'Attribute', 'Benedictus, First Herald of Utopia', 'Poison']`
- `retrieval/oe_tr_20` `hit_at_5`: expected `['Freeze']`, actual `['Xesht, We That Are One', 'Twisted Domain', 'Shock', 'Damage', 'Benedictus, First Herald of Utopia']`
- `retrieval/oe_tr_22` `hit_at_5`: expected `['Rune']`, actual `['Strength', 'The Trial of Chaos', 'Strength', 'Distance', 'Crux of Nothingness']`
- `retrieval/oe_tr_23` `hit_at_5`: expected `['Map juicing']`, actual `['Encounter', "Atziri's Temple", 'Encounter', "Atziri's Temple", 'Vessel of Kulemak']`
- `retrieval/oe_tr_24` `hit_at_5`: expected `['Endgame']`, actual `['Map boss', 'Path of Exile 2', 'Trial of the Sekhemas', 'Cleansed map', 'Vessel of Kulemak']`
- `retrieval/oe_tr_25` `hit_at_5`: expected `['Waystone']`, actual `['Gem', "Atziri's Temple", 'Gem', 'Trading', 'The Trial of Chaos']`
- `retrieval/oe_tr_29` `hit_at_5`: expected `['Expedition']`, actual `['Verisium Remnant', 'Encounter', 'Difficulty', 'Pinnacle encounter', 'Verisium Remnant']`
- `retrieval/oe_tr_30` `hit_at_5`: expected `['Essence (encounter)']`, actual `['Freeze', 'Twisted Domain', 'Freeze', "Atziri's Temple", 'Expedition']`

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). Retrieval gold includes curated entity/mechanics queries, template queries and an open-ended paraphrase/scenario slice; the curated subset remains the primary headline and template/open_ended sources are reported separately in the breakdown. Open-ended queries may carry primary (gain 2) and secondary (gain 1) page labels; graded nDCG@5 uses exponential gains (2^grade - 1).
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

