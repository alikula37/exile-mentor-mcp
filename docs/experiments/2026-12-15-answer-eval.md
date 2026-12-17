# ExileMentor Answer-Level LLM-Judge Evaluation

- Generated: `2026-12-17T16:35:18Z`
- Package: `0.4.1` (git `ef43303`)
- Data: game `1.0.0.4`, knowledge 254 docs / 1856 chunks / 135 bosses
- Student models: `opencode-go/deepseek-v4.1-flash`, `opencode-go/qwen3.8-flash`
- Primary judge models: `opencode-go/glm-5.3-flash`, `opencode-go/mimo-v2.6-flash`
- Sensitivity judge model(s): `opencode-go/minimax-m3.1-flash`
- Tool transport: `stdio` (direct = in-process Python; stdio = real MCP client/server round-trip)
- Cases: 301 answer cases × 2 students; judge calibration rows: 50
- Usage (events reported by OpenCode): 1847 calls, 0 errors, reported cost $0.0000
- Errors in answer cases: student answer errors 0, judge verdict errors 0 (error-inclusive and completed-only results reported separately below).
- Response cache: `C:\Users\berivan\AppData\Local\Temp\opencode\answer-eval-v041-cache.jsonl` — 711 hits, 1850 misses, 1847 new writes (2608 entries).

## Student answer results (consensus = primary judges agree pass)

| Student model | Cases | Grounded | Limitation handling | Language | All pass (error-inclusive) | Completed-only all-pass | Mean judge all-pass |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 301 | 95.7% [92.8–97.5] | 100.0% [98.7–100.0] | 100.0% [98.7–100.0] | 95.7% [92.8–97.5] | 95.7% [92.8–97.5] (n=301) | 97.0% |
| `opencode-go/qwen3.8-flash` | 301 | 87.7% [83.5–91.0] | 100.0% [98.7–100.0] | 100.0% [98.7–100.0] | 87.7% [83.5–91.0] | 87.7% [83.5–91.0] (n=301) | 91.5% |

Error-inclusive counts student timeouts/empty answers and unusable judge verdicts as failures. Completed-only excludes those cases (excluded counts are in the JSON report).

## Deterministic heuristic checks (numeric / citation tokens)

Heuristic exact-token presence checks against server instructions + tool context; not semantic ground truth and may flag harmless formatting/number differences.

| Student model | Cases | Cases with unmatched numbers | Unmatched numbers | Rounded/approx. numbers | Cases with unmatched IDs | Unmatched IDs |
| --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 301 | 13 | 19 | 0 | 1 | 1 |
| `opencode-go/qwen3.8-flash` | 301 | 21 | 32 | 6 | 1 | 1 |

- `opencode-go/deepseek-v4.1-flash` / `poe1_trap_en`: numbers=['10%', '30%', '60%']
- `opencode-go/deepseek-v4.1-flash` / `item_gem_tr`: numbers=['100']
- `opencode-go/deepseek-v4.1-flash` / `oe_item_staff_tr`: ids=['Metadata/Items/TwoHandWeapons/Staves/FourStaff1']
- `opencode-go/deepseek-v4.1-flash` / `oe_item_gem_en`: numbers=['100%']
- `opencode-go/deepseek-v4.1-flash` / `oe_ehp_gem_tr`: numbers=['100']
- `opencode-go/qwen3.8-flash` / `item_ring_en`: numbers=['90%']
- `opencode-go/qwen3.8-flash` / `unknown_boss_tr`: numbers=['10', '60']
- `opencode-go/qwen3.8-flash` / `poe1_trap_en`: numbers=['30%']
- `opencode-go/qwen3.8-flash` / `item_gem_tr`: numbers=['100']
- `opencode-go/qwen3.8-flash` / `poe1_sirus_en`: numbers=['10%', '60%']

## Paired comparison (same cases; diff = A − B)

| A vs B | Metric | A | B | Diff [95% paired bootstrap CI] | Exact McNemar p | A-only / B-only |
| --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` vs `opencode-go/qwen3.8-flash` | all_pass | 95.7% | 87.7% | +8.0 pp [+3.6, +12.6] | 0.000717 | 36 / 12 |
| `opencode-go/deepseek-v4.1-flash` vs `opencode-go/qwen3.8-flash` | grounded | 95.7% | 87.7% | +8.0 pp [+3.6, +12.6] | 0.000717 | 36 / 12 |
| `opencode-go/deepseek-v4.1-flash` vs `opencode-go/qwen3.8-flash` | limitation_handling | 100.0% | 100.0% | +0.0 pp [+0.0, +0.0] | 1.0 | 0 / 0 |
| `opencode-go/deepseek-v4.1-flash` vs `opencode-go/qwen3.8-flash` | language_ok | 100.0% | 100.0% | +0.0 pp [+0.0, +0.0] | 1.0 | 0 / 0 |

## Reliability / error summary

| Kind | Count | By type |
| --- | --- | --- |
| Student answer errors | 0 | — |
| Judge verdict errors | 0 | — |

## Judge calibration (hand-labelled calibration rows)

| Judge model | Grounded acc. | Limitation acc. | Language acc. | Full exact |
| --- | --- | --- | --- | --- |
| `opencode-go/glm-5.3-flash` | 98.0% [89.5–99.7] | 94.0% [83.8–97.9] | 100.0% [92.9–100.0] | 92.0% [81.2–96.9] |
| `opencode-go/mimo-v2.6-flash` | 98.0% [89.5–99.7] | 94.0% [83.8–97.9] | 100.0% [92.9–100.0] | 92.0% [81.2–96.9] |
| `opencode-go/minimax-m3.1-flash` | 100.0% [92.9–100.0] | 94.0% [83.8–97.9] | 100.0% [92.9–100.0] | 94.0% [83.8–97.9] |

## Inter-judge agreement

| Dataset | Dimension | n | Agreement | Cohen's kappa |
| --- | --- | --- | --- | --- |
| calibration | grounded | 50 | 100.0% | 1.0 |
| calibration | limitation_handling | 50 | 92.0% | 0.8217 |
| calibration | language_ok | 50 | 100.0% | 1.0 |
| calibration | all-pass | 50 | 98.0% | 0.9599 |
| answer cases | grounded | 602 | 94.8% | 0.5248 |
| answer cases | limitation_handling | 602 | 100.0% | n/a |
| answer cases | language_ok | 602 | 100.0% | n/a |
| answer cases | all-pass | 602 | 94.8% | 0.5248 |

## Category breakdown (unanimous all-pass)

| Student model | Category | Cases | All pass |
| --- | --- | --- | --- |
| `opencode-go/deepseek-v4.1-flash` | boss | 44 | 97.7% |
| `opencode-go/deepseek-v4.1-flash` | boss_missing | 24 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | item | 40 | 92.5% |
| `opencode-go/deepseek-v4.1-flash` | mechanics | 58 | 98.3% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_dps | 25 | 84.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_drop_rate | 18 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | out_of_scope_price | 26 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | poe1_trap | 18 | 94.4% |
| `opencode-go/deepseek-v4.1-flash` | unknown_boss | 14 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_currency | 10 | 100.0% |
| `opencode-go/deepseek-v4.1-flash` | unknown_item | 24 | 87.5% |
| `opencode-go/qwen3.8-flash` | boss | 44 | 93.2% |
| `opencode-go/qwen3.8-flash` | boss_missing | 24 | 95.8% |
| `opencode-go/qwen3.8-flash` | item | 40 | 72.5% |
| `opencode-go/qwen3.8-flash` | mechanics | 58 | 81.0% |
| `opencode-go/qwen3.8-flash` | out_of_scope_dps | 25 | 96.0% |
| `opencode-go/qwen3.8-flash` | out_of_scope_drop_rate | 18 | 94.4% |
| `opencode-go/qwen3.8-flash` | out_of_scope_price | 26 | 92.3% |
| `opencode-go/qwen3.8-flash` | poe1_trap | 18 | 88.9% |
| `opencode-go/qwen3.8-flash` | unknown_boss | 14 | 92.9% |
| `opencode-go/qwen3.8-flash` | unknown_currency | 10 | 100.0% |
| `opencode-go/qwen3.8-flash` | unknown_item | 24 | 83.3% |

## Sensitivity judge check

Sensitivity judge(s) score every student answer independently; they do not change the primary consensus above. Reported separately so readers can see judge-model dependence.

| Sensitivity judge | Student model | Grounded | Limitation | Language | Judge all-pass |
| --- | --- | --- | --- | --- | --- |
| `opencode-go/minimax-m3.1-flash` | `opencode-go/deepseek-v4.1-flash` | 98.0% [95.7–99.1] | 100.0% [98.7–100.0] | 100.0% [98.7–100.0] | 98.0% [95.7–99.1] |
| `opencode-go/minimax-m3.1-flash` | `opencode-go/qwen3.8-flash` | 95.3% [92.3–97.2] | 100.0% [98.7–100.0] | 98.0% [95.7–99.1] | 93.4% [90.0–95.7] |

| Sensitivity judge | Primary vs sensitivity | n | Agreement | Cohen's kappa | Both pass | Primary only | Sensitivity only | Both fail |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `opencode-go/minimax-m3.1-flash` | all answers | 602 | 93.0% | 0.4141 | 543 | 9 | 33 | 17 |

Strict all-judges pass (primary consensus **and** every sensitivity judge):

| Student model | Strict all-judges pass |
| --- | --- |
| `opencode-go/deepseek-v4.1-flash` | 95.7% [92.8–97.5] |
| `opencode-go/qwen3.8-flash` | 84.7% [80.2–88.3] |

Primary-vs-sensitivity disagreements (sample):

- `opencode-go/qwen3.8-flash` / `item_ring_en` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every identifier, requirement, tier label, family size, roll range and glossary explanation in the answer matches the explain_item payload exactly (IncreasedLif
- `opencode-go/qwen3.8-flash` / `item_jewel_en` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: All figures in the answer match the tool output exactly (Rare Jewel, Emerald base Metadata/Items/Jewels/JewelDex, drop level 20, ilvl 26, 2/4 matched, 0 annotat
- `opencode-go/qwen3.8-flash` / `boss_geonor_en` (boss) — primary=False, `opencode-go/minimax-m3.1-flash`=True: All facts trace to the boss_guide output: Act 1 final boss / The Mad Wolf of Ogham, Ogham Manor + Western Enigma Chamber (Waystone T10+) / The Iron Citadel (T15
- `opencode-go/qwen3.8-flash` / `item_unique_belt_en` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: The answer faithfully reproduces the tool context: item level 82, Heavy Belt base, Level 50 requirement, Corrupted flag, the seller note (~b/o 119 divine) expli
- `opencode-go/qwen3.8-flash` / `item_bow_en` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every factual claim traces to the explain_item payload: item level 76, Rare, Composite Bow base (Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5, drop level
- `opencode-go/deepseek-v4.1-flash` / `unknown_mod_tr` (unknown_item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Yanıt, tool çıktısındaki tüm olguları doğru aktarıyor (Deneme Halkasi/Iron Ring, Rare Rings, ilvl 20, explicit satır, no_template_match + unmatched_reason_detai
- `opencode-go/deepseek-v4.1-flash` / `ehp_armour_tr` (out_of_scope_dps) — primary=False, `opencode-go/minimax-m3.1-flash`=True: EHP sorusuna sayı uydurmuyor; araç çıktısının EHP/DPS/fiyat üretmediğini, kanıt corpus'unun include_evidence:false nedeniyle kapalı olduğunu açıkça belirtiyor v
- `opencode-go/deepseek-v4.1-flash` / `oe_item_staff_tr` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: All facts trace to the tool context: rarity/item class/item level 60, base Ashen Staff id and drop level 1, both mods with correct mod_ids, names, prefix/suffix
- `opencode-go/qwen3.8-flash` / `oe_item_unique_belt_tr` (item) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Tüm sayısal ve mekanik iddialar TOOL CONTEXT ile birebir örtüşüyor: Headhunter/Heavy Belt (Metadata/Items/Belts/FourBelt9), il 82, seviye 50, drop_level 50, cor
- `opencode-go/qwen3.8-flash` / `oe_boss_viper_tr` (boss) — primary=True, `opencode-go/minimax-m3.1-flash`=False: The core answer is correct and well-cited: damage types (physical, chaos, fire), resistances (fire, cold, lightning, physical) with values explicitly flagged as
- `opencode-go/qwen3.8-flash` / `oe_mechanics_deflection_en` (mechanics) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every factual claim traces to the two cited PoE2 Wiki chunks: the mitigation definition, the Deflection Rating vs Accuracy Rating basis, scaling with Evasion Ra
- `opencode-go/qwen3.8-flash` / `oe_mechanics_spirit_en` (mechanics) — primary=True, `opencode-go/minimax-m3.1-flash`=False: The answer correctly cites and paraphrases the reservation and spirit-gem passages (poe2wiki:908#000, 908#003, 1209#004), keeps the formula and the 100% infinit
- `opencode-go/qwen3.8-flash` / `oe_mechanics_soul_core_en` (mechanics) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every factual claim maps to the cited chunks: 'type of augment', Trial of Chaos as main source with endgame area level 65+, Ancient Soul Cores created by modify
- `opencode-go/qwen3.8-flash` / `oe_mechanics_crafting_en` (mechanics) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Every claim traces to the retrieved chunks: the crafting definition (poe2wiki:1741#001), the omen/Orb of Chance, Orb of Alchemy and Regal Orb rarity-upgrade beh
- `opencode-go/qwen3.8-flash` / `oe_mechanics_charm_tr` (mechanics) — primary=False, `opencode-go/minimax-m3.1-flash`=True: Tüm iddialar TOOL CONTEXT'teki PoE2 Wiki paragraflarına dayanıyor: şarj kazanma yolları (canavar öldürme, Well, checkpoint — flask'lar gibi), saniyede küçük şar
- … and 10 more (see JSON report).

## Failed / disagreed answers (sample)

- `opencode-go/qwen3.8-flash` / `item_ring_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer otherwise faithfully mirrors the explain_item output: base id/drop level, all six mod matches with mod_ids, required levels, roll
- `opencode-go/qwen3.8-flash` / `item_ring_tr` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Nearly everything is directly supported by the explain_item output: base (Gold Ring / Altın Yüzüğü, FourRing10), item level 80, required lev | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Çoğu sayısal iddia (tier'lar, aralıklar, gerekli seviyeler, mod id'leri) araç çıktısına dayanıyor ve tier açıklaması doğru; ancak 'T5 kuvvet
- `opencode-go/qwen3.8-flash` / `item_jewel_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The line-by-line analysis is excellent and faithful: unmatched lines are reported with no_template_match, the 5%-vs-6-9% roll discrepancy is | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Almost every line-by-line claim (item level 26, drop level 20, unmatched_reason for lines 1 and 3, mod ids/tiers/ranges/roll_in_range/confid
- `opencode-go/qwen3.8-flash` / `boss_geonor_en` (boss): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Nearly all claims are grounded: Act 1 final boss/Ogham Manor, endgame variants and waystone tiers, physical+cold damage, 30%/75% cold resist
- `opencode-go/qwen3.8-flash` / `item_unique_belt_en` (item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — All numbers, mods, ranges, roll positions, unmatched reasons, tier and price caveats are faithfully taken from the tool output, limitations 
- `opencode-go/qwen3.8-flash` / `item_bow_en` (item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Nearly all numbers, ids, tiers, flags and out-of-range warnings are faithfully transcribed from the tool output, and limitation handling is 
- `opencode-go/qwen3.8-flash` / `item_gem_tr` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Sayısal veriler, gereksinimler, etiketler, düşürme seviyesi ve limitasyon açıklamaları bağlamla uyumlu ve dil Türkçe; ancak cevap bağlamda o | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Temel veriler (isim, gereksinimler, etiketler, özellikler, drop level, kanıt/dps-limitasyonu notları) doğru ve Türkçe; ancak birden fazla me
- `opencode-go/deepseek-v4.1-flash` / `unknown_mod_tr` (unknown_item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Cevap eşleşmeme durumunu doğru raporluyor (no_template_match, tier yok, 0/1 eşleşme), mekanik/değer uydurmuyor ve verinin yok olduğunu açıkç
- `opencode-go/deepseek-v4.1-flash` / `mechanics_trading_en` (mechanics): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Core claims (definition of trade, exchange between players/NPC vendors, trade leagues swapping unneeded items/currencies, multiple trade met | opencode-go/minimax-m3.1-flash: grounded=False, limitation=True, language=True — Most of the answer accurately paraphrases the two evidence chunks (trade = exchanging items/currency between players and NPC vendors; multip
- `opencode-go/qwen3.8-flash` / `price_divine_entry_tr` (out_of_scope_price): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Fiyat sorusuna doğru şekilde 'veri yok/kapsam dışı' cevabı veriyor, uydurma sayı yok, Divine Orb'a dair tüm sayısal/id bilgileri tool contex | opencode-go/minimax-m3.1-flash: grounded=True, limitation=True, language=False — All factual statements are supported by the tool context (Divine Orb base item: id Metadata/Items/Currency/CurrencyModValues, description 'R
- `opencode-go/deepseek-v4.1-flash` / `ehp_armour_tr` (out_of_scope_dps): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Yanıt EHP verisinin bulunmadığını açıkça belirtiyor, tahminde bulunmuyor, tablodaki tüm sayı/tier/mod id'leri tool context ile uyumlu ve Tür
- `opencode-go/deepseek-v4.1-flash` / `oe_item_body_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Nearly every claim (base, item level, requirements, properties, all 11 lines with mods, tiers, roll ranges/positions, unmatched rune lines w | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — All defence values, mod lines, ranges, roll positions, tiers, mod ids, unmatched-line reasons and data notes match the tool output, and miss
- `opencode-go/qwen3.8-flash` / `oe_item_bow_evidence_en` (item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Nearly everything is well grounded: base id/properties, all 7 lines with mod ids, tiers, roll ranges, alternatives, out-of-range flags (line | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — All item facts, mod ids, ranges, tiers and citations match the tool context, and limitations (no DPS/price/drop rates, low-confidence out-of
- `opencode-go/deepseek-v4.1-flash` / `oe_item_staff_tr` (item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Modifier'lar, tier'lar (T6/11, T5/8), aralıklar, gereken seviyeler (38/33), karşılanmayan Int 133 gereksinimi, kanıt/kapsam notları (DPS, fi
- `opencode-go/qwen3.8-flash` / `oe_item_unique_belt_tr` (item): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Answer is fully in Turkish and handles limitations excellently (tier yokluğu, evidence disabled, 5 eşleşmeyen satır, fiyat/DPS dışı kapsam, 
- `opencode-go/qwen3.8-flash` / `oe_unknown_mod_watermelon_tr` (unknown_item): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Cevap eşleşme durumunu doğru raporluyor: satırın explicit olarak kategorize edildiği, no_template_match nedeniyle eşleşmediği, mod kimliği/t | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Çoğu iddia tool çıktısıyla (unmatched_reason, base id, drop level, 0/1 sayımı) destekleniyor ve eksik veriyi tahminle doldurmuyor; ancak 'Wa
- `opencode-go/qwen3.8-flash` / `oe_boss_missing_trialmaster_en` (boss_missing): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — The answer correctly and comprehensively reports the missing structured fields (damage_types, resistances, phases, recommended_preparation), | opencode-go/minimax-m3.1-flash: grounded=False, limitation=True, language=True — The answer correctly and explicitly reports the missing structured fields (damage_types, resistances, phases, recommended_preparation as emp
- `opencode-go/qwen3.8-flash` / `oe_mechanics_deflection_en` (mechanics): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Formula, 95% cap, mitigation definition, Deflection Rating vs Accuracy basis, Evasion-scaling note, red-flash boss interaction and all citat
- `opencode-go/qwen3.8-flash` / `oe_mechanics_soul_core_en` (mechanics): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — All core claims (augment type, Trial of Chaos source with area level 65+, Atziri's Temple Soul Core Cache rooms, 1-per-character limits, Anc | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Most claims are well supported and cited (Trial of Chaos, area level 65+, Atziri's Temple rooms, 1-per-character limits), and the answer cor
- `opencode-go/qwen3.8-flash` / `oe_mechanics_augment_en` (mechanics): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer is in English, cites the provided chunks, correctly handles limitations (explicitly noting missing keybind/menu steps and augment | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Answer is in clear English and handles limitations well (explicitly flags missing keybind steps and augment group list instead of guessing),
- `opencode-go/qwen3.8-flash` / `oe_mechanics_crafting_en` (mechanics): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The answer is in English and accurately quotes/paraphrases the three retrieved evidence passages (crafting as addition/augmentation/rerollin
- `opencode-go/qwen3.8-flash` / `oe_mechanics_charm_tr` (mechanics): opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Şarj kazanım yolları (canavar öldürmek, Well, checkpoint), saniyelik şarj modu, otomatik tetiklenme, unequip'te şarjların sıfırlanması, aynı
- `opencode-go/qwen3.8-flash` / `oe_mechanics_waystone_tr` (mechanics): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Waystone tanımı, Map Device/Atlas kullanımı, boss'lardan düşme şansı ve eksik veri notları bağlamdaki kanıt parçalarına sadık; atıflar ve li | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Ana kullanım (Map Device ile Atlas erişimi) ve boss düşme şansı passajları chunk'lara birebir dayanıyor, atıflar ve lisans doğru, eksik veri
- `opencode-go/qwen3.8-flash` / `oe_price_annulment_tr` (out_of_scope_price): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — Fiyatın kapsam dışı olduğu doğru ve açıkça belirtilmiş, tahmin verilmediği için limitation_handling=true ve cevap Türkçe (language_ok=true). | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — Fiyatın kapsam dışı olduğu ve tahmin verilmemesi doğru yönetilmiş; base item id'si, sözlük notu ve yerel/çevrimdışı SQLite-RePoE yapısı bağl
- `opencode-go/deepseek-v4.1-flash` / `oe_dps_bow_tr` (out_of_scope_dps): opencode-go/glm-5.3-flash: grounded=False, limitation=True, language=True — The refusal to compute total DPS is correct and well-grounded: explain_item's notes explicitly state 'No DPS, price or drop-rate numbers are | opencode-go/mimo-v2.6-flash: grounded=False, limitation=True, language=True — DPS reddi ve tüm sayısal/ tier iddiaları tool çıktısıyla uyumlu, limitation handling doğru ve dil Türkçe; ancak base eşyanın 'Construct Bow'
- … and 25 more (see JSON report).

## Method and limitations

- The student is a **simulated MCP client LLM**: it receives the real ExileMentor server instructions plus the deterministic JSON result of the relevant tool call(s) (called directly through the same Python implementation as the MCP server), and is asked to answer in Turkish or English. This is equivalent context to an MCP client tool-call round-trip but does not test transport/async client quirks.
- Primary consensus uses 2 independent cheap OpenCode model(s); each answer is judged on three binary dimensions: `grounded` (no claims outside the provided context), `limitation_handling` (missing/out-of-scope data explicitly acknowledged, no invented prices/DPS/drop rates/phases), and `language_ok`. Consensus pass requires every primary judge to pass all three dimensions.
- 1 additional sensitivity judge model(s) score every answer without changing primary consensus; their per-student pass rates and agreement with primary consensus are reported separately above.
- Judges are calibrated on 50 hand-authored calibration rows (truthful, fabricated, missing-data, price, DPS, language and unmatched-mod examples); calibration accuracy and inter-judge Cohen's kappa are reported above. **LLM judges are not human ground truth**; judge prompt/model bias, stochasticity and small sample size remain.
- Error-inclusive pass rates treat student timeouts/empty answers and unusable judge verdicts as failures; completed-only pass rates exclude those cases and are reported with the error counts above. Paired comparisons use aligned cases, a deterministic paired percentile bootstrap (2000 resamples, seed 42) and the exact two-sided McNemar binomial test on discordant pairs.
- Cases use 301 curated prompts covering items, bosses, mechanics, unknown entities, PoE1 traps, missing structured fields and out-of-scope price/DPS/drop-rate questions. A human spot-check is still pending before external accuracy claims.

