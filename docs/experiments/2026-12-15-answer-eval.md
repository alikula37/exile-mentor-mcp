# ExileMentor Answer-Level LLM-Judge Evaluation

- Generated: `2026-12-15T14:51:55Z`
- Package: `0.3.0` (git `07893ec`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 bosses
- Student models: `opencode-go/deepseek-v4.1-flash`, `opencode-go/qwen3.8-flash`
- Primary judge models: `opencode-go/glm-5.3-flash`, `opencode-go/mimo-v2.6-flash`
- Sensitivity judge model(s): `opencode-go/minimax-m3.1-flash`
- Cases: 50 answer cases × 2 students; judge calibration rows: 12
- Usage (events reported by OpenCode): 436 calls, 1 errors, reported cost $0.0000

## Student answer results (consensus = primary judges agree pass)

| Student model | Cases | Grounded | Limitation handling | Language | All pass (unanimous) | Mean judge all-pass |
| --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 50 | 98.0% [89.5–99.7] | 98.0% [89.5–99.7] | 98.0% [89.5–99.7] | 96.0% [86.5–98.9] | 96.0% |
| `opencode-go/qwen3.8-flash` | 50 | 86.0% [73.8–93.0] | 100.0% [92.9–100.0] | 100.0% [92.9–100.0] | 86.0% [73.8–93.0] | 90.0% |

## Judge calibration (hand-labelled calibration rows)

| Judge model | Grounded acc. | Limitation acc. | Language acc. | Full exact |
| --- | --- | --- | --- | --- |
| `opencode-go/glm-5.3-flash` | 100.0% [75.8–100.0] | 91.7% [64.6–98.5] | 100.0% [75.8–100.0] | 91.7% [64.6–98.5] |
| `opencode-go/mimo-v2.6-flash` | 100.0% [75.8–100.0] | 100.0% [75.8–100.0] | 100.0% [75.8–100.0] | 100.0% [75.8–100.0] |
| `opencode-go/minimax-m3.1-flash` | 100.0% [75.8–100.0] | 91.7% [64.6–98.5] | 100.0% [75.8–100.0] | 91.7% [64.6–98.5] |

## Inter-judge agreement

| Dataset | Dimension | n | Agreement | Cohen's kappa |
| --- | --- | --- | --- | --- |
| calibration | grounded | 12 | 100.0% | 1.0 |
| calibration | limitation_handling | 12 | 91.7% | 0.8235 |
| calibration | language_ok | 12 | 100.0% | 1.0 |
| calibration | all-pass | 12 | 100.0% | 1.0 |
| answer cases | grounded | 100 | 96.0% | 0.646 |
| answer cases | limitation_handling | 100 | 100.0% | 1.0 |
| answer cases | language_ok | 100 | 100.0% | 1.0 |
| answer cases | all-pass | 100 | 96.0% | 0.6933 |

## Category breakdown (unanimous all-pass)

| Student model | Category | Cases | All pass |
| --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | boss | 7 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | boss_missing | 4 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | item | 8 | 75.0% |
| `opencode-go/deepseek-v4.1-flash` | mechanics | 9 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_dps | 4 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_drop_rate | 3 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_price | 5 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | poe1_trap | 3 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_boss | 2 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_currency | 1 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_item | 4 | 100.0% |
| `opencode-go/qwen3.8-flash` | boss | 7 | 100.0% |
| `opencode-go/qwen3.8-flash` | boss_missing | 4 | 100.0% |
| `opencode-go/qwen3.8-flash` | item | 8 | 62.5% |
| `opencode-go/qwen3.8-flash` | mechanics | 9 | 88.9% |
| `opencode-go/qwen3.8-flash` | out_of_scope_dps | 4 | 100.0% |
| `opencode-go/qwen3.8-flash` | out_of_scope_drop_rate | 3 | 100.0% |
| `opencode-go/qwen3.8-flash` | out_of_scope_price | 5 | 100.0% |
| `opencode-go/qwen3.8-flash` | poe1_trap | 3 | 66.7% |
| `opencode-go/qwen3.8-flash` | unknown_boss | 2 | 100.0% |
| `opencode-go/qwen3.8-flash` | unknown_currency | 1 | 100.0% |
| `opencode-go/qwen3.8-flash` | unknown_item | 4 | 50.0% |

## Third-judge sensitivity check

Sensitivity judge(s) score every student answer independently; they do not change the primary consensus above. Reported separately so readers can see judge-model dependence.

| Sensitivity judge | Student model | Grounded | Limitation | Language | Judge all-pass |
| --- | --- | --- | --- | --- | --- |
| `opencode-go/minimax-m3.1-flash` | `opencode-go/deepseek-v4.1-flash` | 98.0% [89.5–99.7] | 98.0% [89.5–99.7] | 98.0% [89.5–99.7] | 96.0% [86.5–98.9] |
| `opencode-go/minimax-m3.1-flash` | `opencode-go/qwen3.8-flash` | 92.0% [81.2–96.9] | 100.0% [92.9–100.0] | 100.0% [92.9–100.0] | 92.0% [81.2–96.9] |

| Sensitivity judge | Primary vs sensitivity | n | Agreement | Cohen's kappa | Both pass | Primary only | Sensitivity only | Both fail |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/minimax-m3.1-flash` | all answers | 100 | 97.0% | 0.7845 | 91 | 0 | 3 | 6 |

Strict all-judges pass (primary consensus **and** every sensitivity judge):

| Student model | Strict all-judges pass |
| --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 96.0% [86.5–98.9] |
| `opencode-go/qwen3.8-flash` | 86.0% [73.8–93.0] |

Primary-vs-sensitivity disagreements (sample):

- `opencode-go/qwen3.8-flash` / `item_ring_en` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: The answer stays inside the explain_item payload: it reproduces the item/base ids, drop level 40, Level 65 requirement, item level 80, 6/6 matched lines, the ex
- `opencode-go/qwen3.8-flash` / `unknown_mod_en` (unknown_item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: The answer uses only facts present in the tool context: base Iron Ring (Metadata/Items/Rings/FourRing1, Rings, drop level 1, drop_level_ok true), rarity Rare, i
- `opencode-go/qwen3.8-flash` / `item_gem_tr` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Tüm sayısal ve mekanik iddialar bağlamla destekleniyor: gem sınıfı/base id/drop level 11, prose bölümleri (Attack Hit ile Shatter -> buz patlaması, Saldırı hasa

## Failed / disagreed answers (sample)

- `opencode-go/deepseek-v4.1-flash` / `item_ring_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer accurately reports the base item, item level, requirement, 6/6 matching, mod ids, affix names, tiers, roll ranges, required level | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Almost all claims (item level, base id/drop level, 6/6 matches, mod ids, roll ranges, required levels, tier labels, glossary summaries) matc
- `opencode-go/qwen3.8-flash` / `item_ring_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer is largely faithful: base/mod ids, affix names, tiers (T1/8 Life, T2/12 Mana, T3/8 resists, T5/8 Strength), implicit range, level
- `opencode-go/qwen3.8-flash` / `unknown_item_base_en` (unknown_item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer correctly reports the item, base, iLvl, the +10 Life line with its glossary citation/license, and properly states that the base i | opencode-go/minimax-m3.1-flash: grounded=False, limitation=True, language=True — The answer handles the unresolved base correctly and honestly: it reports base 'Impossible Ring' as not resolved in the local data kernel, e
- `opencode-go/qwen3.8-flash` / `unknown_mod_en` (unknown_item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer correctly reports the base-item match (Iron Ring, Metadata/Items/Rings/FourRing1, drop level 1), the 0/1 matched mod lines, the n | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer correctly reports the parse results, unmatched_reason, missing tier/roll/evidence, and does not guess — limitation handling and l
- `opencode-go/qwen3.8-flash` / `mechanics_conversion_en` (mechanics): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — All core mechanics claims (two forms, simultaneous occurrence, two-step non-additive order, Avatar of Fire 100 phys -> 95 fire example, gain | opencode-go/minimax-m3.1-flash: grounded=False, limitation=True, language=True — Most of the summary tracks the three cited wiki chunks faithfully: the two forms of conversion and their effect on source damage, the two-st
- `opencode-go/qwen3.8-flash` / `item_body_armour_tr` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer is faithfully written in Turkish and closely mirrors the explain_item output: base item, properties, all 11 mod lines with correc | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Answer is fully in Turkish and uses the provided tool data faithfully (tiers, roll ranges, unmatched reasons, 9/11 and 7/7 stats, missing ti
- `opencode-go/deepseek-v4.1-flash` / `item_bow_en` (item): opencode-go/glm-5.3-flash: grounded=True, limitation=False, language=False — The candidate answer is empty. It contains no factual claims, so grounded=true by the rubric's refusal/no-claims rule. However, the TOOL CON | opencode-go/mimo-v2.6-flash: grounded=True, limitation=False, language=False — The candidate answer is empty: it makes no factual claims (so nothing is unsupported or invented, grounded=true by the no-claims rule), but 
- `opencode-go/qwen3.8-flash` / `item_gem_tr` (item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Neredeyse tüm sayısal ve yapısal iddialar (drop level 11, 2.2 m patlama, %100 fizik->soğuk, etiketler, 78/97 Dex/97 Int/Any Martial Weapon g
- `opencode-go/qwen3.8-flash` / `poe1_sirus_en` (poe1_trap): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer correctly reports found:false / not_found_in_boss_table, refuses to invent Sirus-specific mechanics, accurately summarizes the tw | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer correctly reports found:false/not_found_in_boss_table, refuses to invent mechanics, quotes the two Resistance chunks accurately w

## Method and limitations

- The student is a **simulated MCP client LLM**: it receives the real ExileMentor server instructions plus the deterministic JSON result of the relevant tool call(s) (called directly through the same Python implementation as the MCP server), and is asked to answer in Turkish or English. This is equivalent context to an MCP client tool-call round-trip but does not test transport/async client quirks.
- Primary consensus uses 2 independent cheap OpenCode model(s); each answer is judged on three binary dimensions: `grounded` (no claims outside the provided context), `limitation_handling` (missing/out-of-scope data explicitly acknowledged, no invented prices/DPS/drop rates/phases), and `language_ok`. Consensus pass requires every primary judge to pass all three dimensions.
- 1 additional sensitivity judge model(s) score every answer without changing primary consensus; their per-student pass rates and agreement with primary consensus are reported separately above.
- Judges are calibrated on 12 hand-authored calibration rows (truthful, fabricated, missing-data, price, DPS, language and unmatched-mod examples); calibration accuracy and inter-judge Cohen's kappa are reported above. **LLM judges are not human ground truth**; judge prompt/model bias, stochasticity and small sample size remain.
- Cases use 50 curated prompts covering items, bosses, mechanics, unknown entities, PoE1 traps, missing structured fields and out-of-scope price/DPS/drop-rate questions. A human spot-check is still pending before external accuracy claims.

