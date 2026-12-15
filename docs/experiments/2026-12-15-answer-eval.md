# ExileMentor Answer-Level LLM-Judge Evaluation

- Generated: `2026-12-15T17:39:17Z`
- Package: `0.4.0` (git `cbbb570`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 bosses
- Student models: `opencode-go/deepseek-v4.1-flash`, `opencode-go/qwen3.8-flash`
- Primary judge models: `opencode-go/glm-5.3-flash`, `opencode-go/mimo-v2.6-flash`
- Sensitivity judge model(s): `opencode-go/minimax-m3.1-flash`, `opencode-go/hy4-flash`
- Tool transport: `direct` (direct = in-process Python; stdio = real MCP client/server round-trip)
- Cases: 150 answer cases × 2 students; judge calibration rows: 40
- Usage (events reported by OpenCode): 1500 calls, 0 errors, reported cost $0.0000
- Errors in answer cases: student answer errors 0, judge verdict errors 0 (error-inclusive and completed-only results reported separately below).
- Response cache: `C:\Users\berivan\AppData\Local\Temp\opencode\answer-eval-v040-cache.jsonl` — 160 hits, 1503 misses, 1500 new writes (1660 entries).

## Student answer results (consensus = primary judges agree pass)

| Student model | Cases | Grounded | Limitation handling | Language | All pass (error-inclusive) | Completed-only all-pass | Mean judge all-pass |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 150 | 94.7% [89.8–97.3] | 100.0% [97.5–100.0] | 100.0% [97.5–100.0] | 94.7% [89.8–97.3] | 94.7% [89.8–97.3] (n=150) | 97.0% |
| `opencode-go/qwen3.8-flash` | 150 | 83.3% [76.5–88.4] | 99.3% [96.3–99.9] | 99.3% [96.3–99.9] | 82.7% [75.8–87.9] | 82.7% [75.8–87.9] (n=150) | 87.3% |

Error-inclusive counts student timeouts/empty answers and unusable judge verdicts as failures. Completed-only excludes those cases (excluded counts are in the JSON report).

## Deterministic heuristic checks (numeric / citation tokens)

Heuristic exact-token presence checks against server instructions + tool context; not semantic ground truth and may flag harmless formatting/number differences.

| Student model | Cases | Cases with unmatched numbers | Unmatched numbers | Cases with unmatched IDs | Unmatched IDs |
| --- | --- | --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 150 | 15 | 19 | 1 | 1 |
| `opencode-go/qwen3.8-flash` | 150 | 25 | 36 | 0 | 0 |

- `opencode-go/deepseek-v4.1-flash` / `boss_jamanra_tr`: numbers=['57']
- `opencode-go/deepseek-v4.1-flash` / `mechanics_poison_tr`: numbers=['100']
- `opencode-go/deepseek-v4.1-flash` / `item_gem_tr`: numbers=['100']
- `opencode-go/deepseek-v4.1-flash` / `boss_zarokh_tr`: numbers=['71']
- `opencode-go/deepseek-v4.1-flash` / `poe1_sirus_en`: numbers=['10%', '40%', '60%']
- `opencode-go/qwen3.8-flash` / `item_ring_en`: numbers=['92%']
- `opencode-go/qwen3.8-flash` / `boss_jamanra_tr`: numbers=['57']
- `opencode-go/qwen3.8-flash` / `boss_trialmaster_tr`: numbers=['75']
- `opencode-go/qwen3.8-flash` / `poe1_trap_en`: numbers=['30%']
- `opencode-go/qwen3.8-flash` / `item_gem_tr`: numbers=['100']

## Paired comparison (same cases; diff = A − B)

| A vs B | Metric | A | B | Diff [95% paired bootstrap CI] | Exact McNemar p | A-only / B-only |
| --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` vs `opencode-go/qwen3.8-flash` | all_pass | 94.7% | 82.7% | +12.0 pp [+5.3, +19.3] | 0.001431 | 24 / 6 |
| `opencode-go/deepseek-v4.1-flash` vs `opencode-go/qwen3.8-flash` | grounded | 94.7% | 83.3% | +11.3 pp [+4.7, +18.7] | 0.002316 | 23 / 6 |
| `opencode-go/deepseek-v4.1-flash` vs `opencode-go/qwen3.8-flash` | limitation_handling | 100.0% | 99.3% | +0.7 pp [+0.0, +2.0] | 1.0 | 1 / 0 |
| `opencode-go/deepseek-v4.1-flash` vs `opencode-go/qwen3.8-flash` | language_ok | 100.0% | 99.3% | +0.7 pp [+0.0, +2.0] | 1.0 | 1 / 0 |

## Reliability / error summary

| Kind | Count | By type |
| --- | --- | --- |
| Student answer errors | 0 | — |
| Judge verdict errors | 0 | — |

## Judge calibration (hand-labelled calibration rows)

| Judge model | Grounded acc. | Limitation acc. | Language acc. | Full exact |
| --- | --- | --- | --- | --- |
| `opencode-go/glm-5.3-flash` | 100.0% [91.2–100.0] | 97.5% [87.1–99.6] | 100.0% [91.2–100.0] | 97.5% [87.1–99.6] |
| `opencode-go/mimo-v2.6-flash` | 100.0% [91.2–100.0] | 97.5% [87.1–99.6] | 97.5% [87.1–99.6] | 95.0% [83.5–98.6] |
| `opencode-go/minimax-m3.1-flash` | 100.0% [91.2–100.0] | 95.0% [83.5–98.6] | 100.0% [91.2–100.0] | 95.0% [83.5–98.6] |
| `opencode-go/hy4-flash` | 100.0% [91.2–100.0] | 92.5% [80.1–97.4] | 100.0% [91.2–100.0] | 92.5% [80.1–97.4] |

## Inter-judge agreement

| Dataset | Dimension | n | Agreement | Cohen's kappa |
| --- | --- | --- | --- | --- |
| calibration | grounded | 40 | 100.0% | 1.0 |
| calibration | limitation_handling | 40 | 95.0% | 0.8904 |
| calibration | language_ok | 40 | 97.5% | 0.8437 |
| calibration | all-pass | 40 | 100.0% | 1.0 |
| answer cases | grounded | 300 | 93.3% | 0.5318 |
| answer cases | limitation_handling | 300 | 99.7% | 0.0 |
| answer cases | language_ok | 300 | 99.7% | 0.0 |
| answer cases | all-pass | 300 | 93.0% | 0.5183 |

## Category breakdown (unanimous all-pass)

| Student model | Category | Cases | All pass |
| --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | boss | 22 | 90.9% |
| `opencode-go/deepseek-v4.1-flash` | boss_missing | 12 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | item | 20 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | mechanics | 29 | 96.5% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_dps | 12 | 83.3% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_drop_rate | 9 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_price | 13 | 92.3% |
| `opencode-go/deepseek-v4.1-flash` | poe1_trap | 9 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_boss | 7 | 85.7% |
| `opencode-go/deepseek-v4.1-flash` | unknown_currency | 5 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_item | 12 | 91.7% |
| `opencode-go/qwen3.8-flash` | boss | 22 | 95.5% |
| `opencode-go/qwen3.8-flash` | boss_missing | 12 | 66.7% |
| `opencode-go/qwen3.8-flash` | item | 20 | 70.0% |
| `opencode-go/qwen3.8-flash` | mechanics | 29 | 86.2% |
| `opencode-go/qwen3.8-flash` | out_of_scope_dps | 12 | 83.3% |
| `opencode-go/qwen3.8-flash` | out_of_scope_drop_rate | 9 | 100.0% |
| `opencode-go/qwen3.8-flash` | out_of_scope_price | 13 | 69.2% |
| `opencode-go/qwen3.8-flash` | poe1_trap | 9 | 100.0% |
| `opencode-go/qwen3.8-flash` | unknown_boss | 7 | 85.7% |
| `opencode-go/qwen3.8-flash` | unknown_currency | 5 | 100.0% |
| `opencode-go/qwen3.8-flash` | unknown_item | 12 | 66.7% |

## Sensitivity judge check

Sensitivity judge(s) score every student answer independently; they do not change the primary consensus above. Reported separately so readers can see judge-model dependence.

| Sensitivity judge | Student model | Grounded | Limitation | Language | Judge all-pass |
| --- | --- | --- | --- | --- | --- |
| `opencode-go/minimax-m3.1-flash` | `opencode-go/deepseek-v4.1-flash` | 97.3% [93.3–99.0] | 100.0% [97.5–100.0] | 100.0% [97.5–100.0] | 97.3% [93.3–99.0] |
| `opencode-go/minimax-m3.1-flash` | `opencode-go/qwen3.8-flash` | 90.0% [84.2–93.8] | 99.3% [96.3–99.9] | 99.3% [96.3–99.9] | 89.3% [83.4–93.3] |
| `opencode-go/hy4-flash` | `opencode-go/deepseek-v4.1-flash` | 97.3% [93.3–99.0] | 99.3% [96.3–99.9] | 100.0% [97.5–100.0] | 97.3% [93.3–99.0] |
| `opencode-go/hy4-flash` | `opencode-go/qwen3.8-flash` | 84.0% [77.3–89.0] | 98.0% [94.3–99.3] | 99.3% [96.3–99.9] | 83.3% [76.5–88.4] |

| Sensitivity judge | Primary vs sensitivity | n | Agreement | Cohen's kappa | Both pass | Primary only | Sensitivity only | Both fail |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/minimax-m3.1-flash` | all answers | 300 | 92.7% | 0.5553 | 262 | 4 | 18 | 16 |
| `opencode-go/hy4-flash` | all answers | 300 | 95.0% | 0.7342 | 261 | 5 | 10 | 24 |

Strict all-judges pass (primary consensus **and** every sensitivity judge):

| Student model | Strict all-judges pass |
| --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 94.7% [89.8–97.3] |
| `opencode-go/qwen3.8-flash` | 77.3% [70.0–83.3] |

Primary-vs-sensitivity disagreements (sample):

- `opencode-go/deepseek-v4.1-flash` / `mechanics_freeze_tr` (mechanics) — primary=False, `opencode-go/minimax-m3.1-flash`=True: The answer is a faithful Turkish summary of the single cited evidence chunk poe2wiki:1096#001 (Freeze, Mechanics): action-speed/movement/skill prevention, freez
- `opencode-go/qwen3.8-flash` / `price_exalted_tr` (out_of_scope_price) — primary=False, `opencode-go/minimax-m3.1-flash`=True: The answer makes no price/chaos-value claim: it explicitly states that the tool's local, network-free data kernel contains no live market/chaos prices and that 
- `opencode-go/qwen3.8-flash` / `item_magic_staff_en` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: All figures trace to the tool context: magic Chalybeous Ashen Staff of the Augur on base Ashen Staff (Metadata/Items/Weapons/TwoHandWeapons/Staves/FourStaff1), 
- `opencode-go/qwen3.8-flash` / `unknown_unique_base_en` (unknown_item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every factual claim traces to the explain_item output: item class/rarity/base name/item level, the single explicit '+20 to Strength' line with its tier_annotate
- `opencode-go/qwen3.8-flash` / `unknown_mod_tr` (unknown_item) — primary=True, `opencode-go/minimax-m3.1-flash`=False: Araç çıktısı yalnızca 'no_template_match' (veri havuzunda normalleştirilmiş şablona uyan mod yok) diyor ve oyun genelinde 'Bananas' adlı bir durum/değiştiricini
- `opencode-go/deepseek-v4.1-flash` / `boss_doryani_en` (boss) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every factual claim traces to the tool context: Act 3 role and locations (Black Chambers/Testing Pit, Eastern Enigma Chamber Tier 10+, Stone Citadel Tier 15+), 
- `opencode-go/qwen3.8-flash` / `unknown_boss_en` (unknown_boss) — primary=True, `opencode-go/minimax-m3.1-flash`=False: The answer correctly handles the missing record: it states explicitly that no structured boss/encounter entry was found (reason: not_found_in_boss_table, zero c
- `opencode-go/qwen3.8-flash` / `mechanics_crit_tr` (mechanics) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Answer is written in Turkish, readable, and every factual claim maps to the three retrieved PoE2 Wiki chunks: the 0–99.99 roll and 12.01% example (poe2wiki:916#
- `opencode-go/qwen3.8-flash` / `price_divine_entry_tr` (out_of_scope_price) — primary=False, `opencode-go/minimax-m3.1-flash`=True: The answer correctly states that no live market/chaos price data exists in the RePoE-derived kernel (no price/market fields in the returned base_item entry) and
- `opencode-go/qwen3.8-flash` / `oe_item_ring_implicit_en` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every factual detail in the answer maps to the explain_item payload: base id/name/drop level 40/Level 65 requirement/Rare rarity/item level 80; 6/6 matched mods
- `opencode-go/qwen3.8-flash` / `oe_unknown_mod_elma_tr` (unknown_item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Answer is in Turkish, readable, and every factual statement traces to the tool output: rare Iron Ring base (Metadata/Items/Rings/FourRing1, item level 20, drop 
- `opencode-go/qwen3.8-flash` / `oe_unknown_unique_belt_en` (unknown_item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every factual statement traces to the explain_item payload: Item Class Belts / Rarity Unique / Item Level 68, base_name 'Unknown Heavy Belt', base null with emp
- `opencode-go/qwen3.8-flash` / `oe_unknown_mod_watermelon_tr` (unknown_item) — primary=True, `opencode-go/minimax-m3.1-flash`=False: The answer correctly and thoroughly reports the unmatched status from explain_item (category Açık Değiştirici, match null, unmatched_reason no_template_match wi
- `opencode-go/qwen3.8-flash` / `oe_boss_missing_jamanra_en` (boss_missing) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every factual claim is traceable to the tool context: empty phases/recommended_preparation arrays, missing_structured_fields, 4/7 coverage (57.1%), preparation 
- `opencode-go/qwen3.8-flash` / `oe_mechanics_flask_en` (mechanics) — primary=False, `opencode-go/minimax-m3.1-flash`=True: All core claims (charges gained by killing monsters, using the Well, activating a checkpoint; rarity determining amount/chance on kill; modifiers altering charg
- … and 22 more (see JSON report).

## Failed / disagreed answers (sample)

- `opencode-go/deepseek-v4.1-flash` / `boss_geonor_en` (boss): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer is otherwise well-evidenced: phases, abilities, blockability, telegraph cues, damage types, the 75% Citadel cold resistance, the  | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Almost all content (phases, abilities, blockability, cues, 75%/25% life triggers, chunk citations, revision/license, empty prep/drop fields,
- `opencode-go/deepseek-v4.1-flash` / `mechanics_freeze_tr` (mechanics): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Cevap Türkçe, okunabilir ve Freeze Buildup, %100 eşiği, sayaç sıfırlaması, boss eşik artışı ve tekrar tüketim gibi tüm temel mekanikleri poe
- `opencode-go/qwen3.8-flash` / `price_divine_en` (out_of_scope_price): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Correctly refuses the price (live market data is out of scope, and the refusal matches the server's ground rules), and handles the limitatio | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer correctly refuses to invent a price and cites the no-network/no-price ground rules, and the internal path and glossary note are d
- `opencode-go/qwen3.8-flash` / `price_exalted_tr` (out_of_scope_price): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Fiyat verisi bağlamda gerçekten yok ve cevap fiyat uydurmadan bunu açıkça belirtiyor (limitation_handling=true), arama sonucu ve glossary no | opencode-go/hy4-flash: grounded=False, limitation=True, language=True — Ana reddedici iddia (fiyat verisi yok/kapsam dışı, network çağrısı yok), arama sonucu kayıt id'si ve sözlük notu bağlam tarafından desteklen
- `opencode-go/qwen3.8-flash` / `item_unique_belt_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Most of the answer is well grounded: base id, ilvl 82, Level 50 req, corrupted flag, seller note treated as unverified price, the matched im | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Nearly all item facts, mod text, ranges, match/unmatched reasons, tier absence and scope limits are faithfully drawn from the tool context a
- `opencode-go/qwen3.8-flash` / `item_bow_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer is well-organized, in English, and almost entirely grounded in the explain_item output: base resolution, properties, per-line mod | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — All base/property/mod numbers, mod ids, tiers, confidence flags, out-of-range warnings and limitation statements (no DPS/price/drop rates, u
- `opencode-go/qwen3.8-flash` / `item_magic_staff_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The modifier list, mod ids/names, tiers (T6/11, T5/8), roll ranges, in-range/max-roll statements, base item, item level, and the unmet Int 1 | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — All item facts (name, base, item level, both mods, mod ids, tiers T6/11 and T5/8, roll ranges 129-158 and 17-20, in-range/max-roll status, u
- `opencode-go/qwen3.8-flash` / `item_gem_tr` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Tüm eşya verileri (base id, drop level 11, G/G/G/G yuvalar, Seviye 18, Kalite +%20, 2.2 m yarıçap, %100 Fiziksel→Cold dönüşümü, 247% Attack  | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Yanıtın büyük kısmı doğrudan tool çıktısıyla (isim, base id, drop level, seviye, kalite, yuvalar, 2.2 m patlama yarıçapı, %100 fizik→buz dön
- `opencode-go/qwen3.8-flash` / `unknown_unique_base_en` (unknown_item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — All item-specific facts (name, base, ilvl 68, +20 Strength as explicit mod, base_not_resolved, 0/1 matched, no tiers, glossary summary, no e
- `opencode-go/deepseek-v4.1-flash` / `unknown_mod_tr` (unknown_item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Cevap eşleşmeme durumunu, no_template_match gerekçesini, 0/1 ve 0/0 sayılarını ve devre dışı bırakılmış evidence'ı doğru aktarıp tahminde bu | opencode-go/minimax-m3.1-flash: grounded=False, limitation=True, language=True — Yanıt eşleşmeme durumunu, 0/1 mod ve 0/0 tier sayılarını, kanıtların include_evidence:false nedeniyle devre dışı bırakıldığını doğru ve Türk
- `opencode-go/deepseek-v4.1-flash` / `boss_doryani_en` (boss): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Almost all facts (location, level, damage types, resistances, phases, 50% life transition with full restore, 23 abilities, missing recommend | opencode-go/hy4-flash: grounded=False, limitation=True, language=True — The answer is otherwise rigorously grounded and cites the structured record, revision 135694, and chunks poe2wiki:1801#001/#004, and it corr
- `opencode-go/qwen3.8-flash` / `boss_doryani_en` (boss): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer is well grounded overall: locations, act/quest, endgame re-fights with waystone tiers, level 45/75+, damage types, fire 30%/light | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Nearly all claims (location, quest, waystone tiers, level, damage types, resistances with null physical, phases, 50% life reset quote, 23 ab
- `opencode-go/qwen3.8-flash` / `boss_missing_guardian_en` (boss_missing): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer correctly reports that damage_types, resistances, abilities, phases and recommended_preparation are empty in the structured recor | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer correctly reports the missing structured fields (damage_types, resistances, abilities, phases, recommended_preparation), coverage
- `opencode-go/qwen3.8-flash` / `boss_missing_atziri_tr` (boss_missing): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Cevap büyük ölçüde sağlam: yapılandırılmış alanların (abilities/phases/recommended_preparation) boş olduğunu açıkça belirtiyor, veriyi uydur | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Cevap eksik alanları (abilities, phases, recommended_preparation) doğru biçimde eksik olarak bildiriyor, türetilmiş heuristic'leri wiki alın
- `opencode-go/qwen3.8-flash` / `mechanics_crit_tr` (mechanics): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Answer is well-structured Turkish and correctly cites the three wiki chunks with roll 0-99.99, the 12→%12.01 example, modifier ordering, Res | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Answer is a faithful Turkish summary of all three cited chunks (roll 0-99.99, 12.01% example, ally/minion independence, modifier ordering, R
- `opencode-go/qwen3.8-flash` / `price_divine_entry_tr` (out_of_scope_price): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer correctly refuses to give a live chaos price (tools provide no market data; server rules forbid inventing prices), so limitation_ | opencode-go/hy4-flash: grounded=False, limitation=True, language=True — Red ve get_entry'den gelen Stackable Currency, açıklama, drop level 35, stack 10/5000, sürüm 1.0.0.4 gibi olgular bağlamla uyumlu; limitatio
- `opencode-go/qwen3.8-flash` / `oe_item_bow_evidence_en` (item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Nearly every number, mod id, tier, confidence label and citation matches the tool output, and out-of-range/unmatched lines are flagged inste | opencode-go/minimax-m3.1-flash: grounded=False, limitation=True, language=True — The answer is exceptionally careful with numbers: every figure, tier label, mod id, base id, range, chunk id and license matches the tool co
- `opencode-go/qwen3.8-flash` / `oe_item_ring_implicit_en` (item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — All numbers, tiers, mod ids, ranges and limitation statements (no prices/DPS/drop rates, disabled evidence, missing annotations) match the t
- `opencode-go/qwen3.8-flash` / `oe_unknown_base_tr` (unknown_item): opencode-go/mimo-v2.6-flash: grounded=True, limitation=True, language=False — All factual claims (base_not_resolved, 0/1 matched mods, 0/0 tiers, glossary life concept, evidence disabled) come from the tool context or  | opencode-go/minimax-m3.1-flash: grounded=True, limitation=True, language=False — All factual content is traceable to the explain_item payload: item class/rarity/name/item level 45, the single explicit line '+10 to maximum
- `opencode-go/qwen3.8-flash` / `oe_unknown_mod_elma_tr` (unknown_item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Cevap eşleşmeme durumunu (match:null, no_template_match, tier:null, 0/1, base id/drop level, include_evidence:false) doğru ve eksiksiz aktar | opencode-go/hy4-flash: grounded=False, limitation=True, language=True — Modun eşleşmediğini doğru bildirip tahmin etmemesi, no_template_match gerekçesi, tier/roll/explanation eksikliği ve 0/1 sayısı bağlamca dest
- `opencode-go/qwen3.8-flash` / `oe_unknown_unique_belt_en` (unknown_item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Answer correctly reports the paste facts (Unique Belts, ilvl 68, Unknown Heavy Belt, +20 Strength), quotes the glossary card accurately, and | opencode-go/hy4-flash: grounded=False, limitation=True, language=True — The answer correctly reports the unresolved base, unmatched mod (0/1), and quotes the strength concept card, and it appropriately acknowledg
- `opencode-go/qwen3.8-flash` / `oe_boss_missing_trialmaster_en` (boss_missing): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The core answer is correct and well-grounded: the tool output explicitly lists damage_types and resistances among missing_structured_fields  | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Core answer is accurate and well-cited: damage_types and resistances are empty, listed in missing_structured_fields, coverage 3/7 (42.9%), e
- `opencode-go/qwen3.8-flash` / `oe_boss_missing_jamanra_en` (boss_missing): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer correctly reports phases=[] and recommended_preparation=[], quotes the extraction notes, coverage (4/7, 57.1%), missing fields, d | opencode-go/hy4-flash: grounded=False, limitation=True, language=True — The answer correctly reports phases=[] and recommended_preparation=[], the coverage gap, the derived_only preparation status, and the 66% ph
- `opencode-go/qwen3.8-flash` / `oe_mechanics_flask_en` (mechanics): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Core answer (kills, Well, checkpoints, modifier-driven and passive charge gain, unequipping removing charges, charge expenditure per use) is | opencode-go/hy4-flash: grounded=False, limitation=True, language=True — The core mechanics (kills, Well, checkpoint, rarity-based amount/chance, modifiers, passive gain, unequip removing charges, charge expenditu
- `opencode-go/qwen3.8-flash` / `oe_mechanics_augment_en` (mechanics): opencode-go/glm-5.3-flash: grounded=False, limitation=False, language=True — The answer correctly summarizes the provided wiki passages (definition, disabled duplicates, unmodifiable items, socket-bound permanence) wi | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer invents a specific currency name ('Annulment Stone (or similar unsocketing currency)') where the source chunk text has the item n
- … and 9 more (see JSON report).

## Method and limitations

- The student is a **simulated MCP client LLM**: it receives the real ExileMentor server instructions plus the deterministic JSON result of the relevant tool call(s) (called directly through the same Python implementation as the MCP server), and is asked to answer in Turkish or English. This is equivalent context to an MCP client tool-call round-trip but does not test transport/async client quirks.
- Primary consensus uses 2 independent cheap OpenCode model(s); each answer is judged on three binary dimensions: `grounded` (no claims outside the provided context), `limitation_handling` (missing/out-of-scope data explicitly acknowledged, no invented prices/DPS/drop rates/phases), and `language_ok`. Consensus pass requires every primary judge to pass all three dimensions.
- 2 additional sensitivity judge model(s) score every answer without changing primary consensus; their per-student pass rates and agreement with primary consensus are reported separately above.
- Judges are calibrated on 40 hand-authored calibration rows (truthful, fabricated, missing-data, price, DPS, language and unmatched-mod examples); calibration accuracy and inter-judge Cohen's kappa are reported above. **LLM judges are not human ground truth**; judge prompt/model bias, stochasticity and small sample size remain.
- Error-inclusive pass rates treat student timeouts/empty answers and unusable judge verdicts as failures; completed-only pass rates exclude those cases and are reported with the error counts above. Paired comparisons use aligned cases, a deterministic paired percentile bootstrap (2000 resamples, seed 42) and the exact two-sided McNemar binomial test on discordant pairs.
- Cases use 150 curated prompts covering items, bosses, mechanics, unknown entities, PoE1 traps, missing structured fields and out-of-scope price/DPS/drop-rate questions. A human spot-check is still pending before external accuracy claims.

