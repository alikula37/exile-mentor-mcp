# ExileMentor Evaluation Report

- Generated: `2026-12-15T12:44:45Z`
- Package: `0.2.1` (git `6192297`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 structured records, mode `hybrid`
- Retrieval mode measured: `hybrid`

## Headline

| Metric | Score | 95% interval | N | Notes |
| --- | --- | --- | --- | --- |
| Retrieval HitRate@5 (curated) | 99.0% | 94.5–99.8 | 99 queries | at least one expected page in top 5; all/template slice in breakdown |
| Retrieval MRR@5 (curated) | 0.958 | 0.924–0.985 | 99 queries | bootstrap CI |
| Retrieval nDCG@5 (curated) | 0.929 | 0.890–0.961 | 99 queries | binary relevance; all/template slice in breakdown |

## Retrieval breakdown

| Slice | Queries | Hit@1 | Hit@5 | MRR@5 | nDCG@5 |
| --- | --- | --- | --- | --- | --- |
| lang=en | 81 | 93.8% | 97.5% | 0.955 | 0.918 |
| lang=tr | 48 | 85.4% | 93.8% | 0.896 | 0.902 |
| category=boss | 49 | 98.0% | 100.0% | 0.986 | 0.988 |
| category=mechanics | 75 | 85.3% | 93.3% | 0.893 | 0.883 |
| category=multi | 5 | 100.0% | 100.0% | 1.000 | 0.598 |
| source=curated | 99 | 92.9% | 99.0% | 0.958 | 0.929 |
| source=template | 30 | 83.3% | 86.7% | 0.850 | 0.854 |

## Failures / error analysis

5 check(s) failed:

- `retrieval/projectile_tr` `hit_at_5`: expected `['Projectile']`, actual `['The Trialmaster', 'Xipocado, Royal Architect', 'Ketzuli, High Priest of the Sun', 'The Brambleghast', 'The Brambleghast']`
- `retrieval/tpl_mechanics_equipment_en` `hit_at_5`: expected `['Equipment']`, actual `['Path of Exile 2', 'Path of Exile 2', 'Rogue exile', 'Path of Exile 2', 'Attribute']`
- `retrieval/tpl_mechanics_equipment_tr` `hit_at_5`: expected `['Equipment']`, actual `['Path of Exile 2', 'Path of Exile 2', 'Distance', 'Path of Exile 2', 'Version 1.0.0']`
- `retrieval/tpl_mechanics_gem_en` `hit_at_5`: expected `['Gem']`, actual `['Path of Exile 2', 'Version 1.0.0', 'Version 1.0.0', 'Path of Exile 2', 'Version 1.0.0']`
- `retrieval/tpl_mechanics_gem_tr` `hit_at_5`: expected `['Gem']`, actual `['Path of Exile 2', 'Path of Exile 2', 'Path of Exile 2', 'Version 1.0.0', 'Path of Exile 2']`

## Method and limitations

- Gold sets live in `evals/gold/`: item fixtures with curated expected facts, hand-labelled wiki `MonsterBox` fields for bosses, wiki-page relevance labels for retrieval, and explicit unknown/missing-data cases.
- Gold sets mix curated fixtures, value-variant item cases within the same mod-tier ranges, hand-checked empty-field boss records, supplementary boss labels from an independent raw-wikitext MonsterBox/section parser (only independently agreeing records were added), and retrieval queries split into curated vs template sources. There is still no human adjudicator or double-annotator agreement.
- This server-side harness evaluates deterministic outputs (facts, citations, retrieval); end-to-end client-LLM prose is measured separately by the LLM-judge answer suite (`exile-mentor eval-answers`, documented in `docs/evaluation.md`).
- Use `--retrieval-mode lexical` (default/Glama mode) or `hybrid` (requires the `[rag]` extra and built vectors). The lexical baseline runs on 129 queries; the curated subset is the primary headline and the 30 template queries are reported separately in the breakdown.
- Confidence intervals: Wilson 95% for proportions, deterministic percentile bootstrap (2000 resamples) for MRR/nDCG. Assertion-level intervals are approximate because checks within one item are not statistically independent; case-level and query-level intervals are preferred for headline claims.

