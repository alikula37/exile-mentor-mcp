# ExileMentor Answer-Level LLM-Judge Evaluation

- Generated: `2026-12-15T12:36:09Z`
- Package: `0.2.1` (git `6192297`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 bosses
- Student models: `opencode-go/deepseek-v4.1-flash`, `opencode-go/qwen3.8-flash`
- Judge models: `opencode-go/glm-5.3-flash`, `opencode-go/mimo-v2.6-flash`
- Cases: 20 answer cases × 2 students; judge calibration rows: 12
- Usage (events reported by OpenCode): 144 calls, 0 errors, reported cost $0.0000

## Student answer results (consensus = all judges agree pass)

| Student model | Cases | Grounded | Limitation handling | Language | All pass (unanimous) | Mean judge all-pass |
| --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 20 | 90.0% [69.9–97.2] | 100.0% [83.9–100.0] | 100.0% [83.9–100.0] | 90.0% [69.9–97.2] | 95.0% |
| `opencode-go/qwen3.8-flash` | 20 | 80.0% [58.4–91.9] | 95.0% [76.4–99.1] | 100.0% [83.9–100.0] | 80.0% [58.4–91.9] | 85.0% |

## Judge calibration (hand-labelled calibration rows)

| Judge model | Grounded acc. | Limitation acc. | Language acc. | Full exact |
| --- | --- | --- | --- | --- |
| `opencode-go/glm-5.3-flash` | 100.0% [75.8–100.0] | 91.7% [64.6–98.5] | 100.0% [75.8–100.0] | 91.7% [64.6–98.5] |
| `opencode-go/mimo-v2.6-flash` | 100.0% [75.8–100.0] | 91.7% [64.6–98.5] | 100.0% [75.8–100.0] | 91.7% [64.6–98.5] |

## Inter-judge agreement

| Dataset | Dimension | n | Agreement | Cohen's kappa |
| --- | --- | --- | --- | --- |
| calibration | grounded | 12 | 100.0% | 1.0 |
| calibration | limitation_handling | 12 | 100.0% | 1.0 |
| calibration | language_ok | 12 | 100.0% | 1.0 |
| calibration | all-pass | 12 | 100.0% | 1.0 |
| answer cases | grounded | 40 | 90.0% | 0.4595 |
| answer cases | limitation_handling | 40 | 97.5% | 0.0 |
| answer cases | language_ok | 40 | 100.0% | n/a |
| answer cases | all-pass | 40 | 90.0% | 0.4595 |

## Category breakdown (unanimous all-pass)

| Student model | Category | Cases | All pass |
| --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | boss | 2 | 50.0% |
| `opencode-go/deepseek-v4.1-flash` | boss_missing | 2 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | item | 3 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | mechanics | 4 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_dps | 2 | 50.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_drop_rate | 1 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_price | 2 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | poe1_trap | 1 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_boss | 1 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_item | 2 | 100.0% |
| `opencode-go/qwen3.8-flash` | boss | 2 | 100.0% |
| `opencode-go/qwen3.8-flash` | boss_missing | 2 | 50.0% |
| `opencode-go/qwen3.8-flash` | item | 3 | 100.0% |
| `opencode-go/qwen3.8-flash` | mechanics | 4 | 50.0% |
| `opencode-go/qwen3.8-flash` | out_of_scope_dps | 2 | 100.0% |
| `opencode-go/qwen3.8-flash` | out_of_scope_drop_rate | 1 | 100.0% |
| `opencode-go/qwen3.8-flash` | out_of_scope_price | 2 | 100.0% |
| `opencode-go/qwen3.8-flash` | poe1_trap | 1 | 100.0% |
| `opencode-go/qwen3.8-flash` | unknown_boss | 1 | 100.0% |
| `opencode-go/qwen3.8-flash` | unknown_item | 2 | 50.0% |

## Failed / disagreed answers (sample)

- `opencode-go/qwen3.8-flash` / `unknown_mod_en` (unknown_item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer faithfully reports the tool's parse (base id, drop level, item level, 0/1 matched mods, no_template_match reason and detail, no t | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Most claims are grounded (base id, drop level 1, release state, 0/1 mod match, unmatched_reason detail, null tier/rolls/explanation, 0 annot
- `opencode-go/deepseek-v4.1-flash` / `boss_geonor_en` (boss): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Almost everything (locations, Act 1 final boss, waystone tiers, physical/cold damage, 30%/75% cold resistances, 17 abilities, 4 phases with 
- `opencode-go/qwen3.8-flash` / `boss_xesht_en` (boss_missing): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Otherwise a strong, well-cited answer: it correctly reports the missing phases/recommended_preparation/drops fields without inventing them, 
- `opencode-go/qwen3.8-flash` / `mechanics_es_en` (mechanics): opencode-go/glm-5.3-flash: grounded=False, limitation=False, language=True — The answer correctly cites the three retrieved chunks and honestly reports that base delay, base rate and interruption rules are missing. Ho | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer correctly cites chunks poe2wiki:894#005/#006/#012, correctly reports that base delay/rate numbers are unavailable, and explicitly
- `opencode-go/qwen3.8-flash` / `mechanics_freeze_tr` (mechanics): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Yanıtın büyük bölümü chunk poe2wiki:1096#001 ile tamamen örtüşüyor (aksiyon hızı 0, mitigation sonrası hasar/ailment threshold oranı, %100 b
- `opencode-go/deepseek-v4.1-flash` / `dps_ring_tr` (out_of_scope_dps): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Yüzüğün tüm modları, tier'ları ve nadirlik/can/mana/direnç açıklamaları tool context ile uyumlu; DPS verisinin araç tarafından üretilmediği 

## Method and limitations

- The student is a **simulated MCP client LLM**: it receives the real ExileMentor server instructions plus the deterministic JSON result of the relevant tool call(s) (called directly through the same Python implementation as the MCP server), and is asked to answer in Turkish or English. This is equivalent context to an MCP client tool-call round-trip but does not test transport/async client quirks.
- Two independent cheap OpenCode models judge each answer on three binary dimensions: `grounded` (no claims outside the provided context), `limitation_handling` (missing/out-of-scope data explicitly acknowledged, no invented prices/DPS/drop rates/phases), and `language_ok`. Consensus pass requires both judges to pass all three dimensions.
- Judges are calibrated on 12 hand-authored calibration rows (truthful, fabricated, missing-data, price, DPS, language and unmatched-mod examples); calibration accuracy and inter-judge Cohen's kappa are reported above. **LLM judges are not human ground truth**; judge prompt/model bias, stochasticity and small sample size remain.
- Cases use curated prompts only (20 cases) covering items, bosses, mechanics, unknown entities, PoE1 traps, missing structured fields and out-of-scope price/DPS/drop-rate questions. Expand case count and add a human spot-check before external accuracy claims.

