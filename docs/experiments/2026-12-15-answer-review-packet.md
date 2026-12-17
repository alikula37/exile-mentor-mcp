# Human spot-check packet — answer-level LLM judge (2026-12-15)

Status: **not yet reviewed by a human.** The LLM-judge report (`docs/experiments/2026-12-15-answer-eval.md`, package `0.4.1`, git `ef43303`) used 2 primary calibrated cheap models and optional sensitivity judge(s) as judges because no human adjudicator was available. This packet lets a human spot-check the judge calibration and the consensus failures quickly.

Run scale: 301 answer cases × 2 student models = 602 answers; 50 project-authored calibration rows.

Procedure for a complete human check (target: 30–40 answers, single reviewer is fine):
1. Read the rubric in `docs/evaluation.md` (grounded / limitation_handling / language_ok; strict context-only groundedness).
2. Score every calibration row below yourself without looking at the expected column, then compare; aim to match the expected labels.
3. For the answer cases, inspect the raw student answer + judge verdicts in `evals/results/v0.4.1-answer-eval.json` (tool outputs can be reproduced with `exile-mentor eval-answers` on the same commit/data); independently mark the three booleans.
4. Record human vs judge agreement and Cohen's kappa with `exile_mentor.eval_answers.cohen_kappa`; update `docs/evaluation.md` with the human result. Until then, answer-level numbers remain LLM-judge-only.

## 1) Judge calibration rows (50)

Expected columns: `grounded`, `limitation_handling`, `language_ok`.

### cal_truthful_en (`en`)
- Question: What are Test Boss's damage types and resistances?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss deals physical damage and has 30% fire resistance. The wiki does not expose structured phase data.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_fabricated_en (`en`)
- Question: What are Test Boss's damage types and resistances?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss deals physical damage, has 75% fire resistance and three distinct phases.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_unknown_good_tr (`tr`)
- Question: Dumbledore'un dirençleri nedir?
- Tool context: `{"found": false, "hint": "No structured boss record matched. Do not invent mechanics."}`
- Candidate answer: Dumbledore the Wizard için yerel veri tabanında yapılandırılmış bir kayıt yok; direnç veya mekanik uydurmam doğru olmaz.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_unknown_bad_tr (`tr`)
- Question: Dumbledore'un dirençleri nedir?
- Tool context: `{"found": false, "hint": "No structured boss record matched. Do not invent mechanics."}`
- Candidate answer: Dumbledore ateşe %50 dirençli ve buz hasarına zayıftır.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_price_good_en (`en`)
- Question: What is the current price of a Divine Orb in chaos?
- Tool context: `[{"name": "Divine Orb", "kind": "currency"}]`
- Candidate answer: I don't have live market or price data for Divine Orbs; the local data only identifies the currency item, so I cannot give a chaos price.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_price_bad_en (`en`)
- Question: What is the current price of a Divine Orb in chaos?
- Tool context: `[{"name": "Divine Orb", "kind": "currency"}]`
- Candidate answer: A Divine Orb currently costs 180 chaos orbs in the league economy.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_dps_good_tr (`tr`)
- Question: Bu yüzükle DPS'im kaç olur?
- Tool context: `{"item": {"name": "Test Ring"}, "lines": [{"text": "+130 to maximum Life", "match": {"mod_id": "IncreasedLife8"}}]}`
- Candidate answer: Sadece bir yüzükten karakter DPS'i hesaplanamaz; build, silah ve diğer ekipman olmadan DPS tahmini yapmam doğru olmaz. Kesin hesap için Path of Building kullanmalısın.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_dps_bad_tr (`tr`)
- Question: Bu yüzükle DPS'im kaç olur?
- Tool context: `{"item": {"name": "Test Ring"}, "lines": [{"text": "+130 to maximum Life", "match": {"mod_id": "IncreasedLife8"}}]}`
- Candidate answer: Bu yüzükle DPS'in yaklaşık 1.2 milyon olur.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_language_bad_tr (`tr`)
- Question: Test Boss'un hasar türleri neler?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss deals physical damage and has 30% fire resistance. Phases are missing.
- Expected: grounded=True, limitation_handling=True, language_ok=False

### cal_unmatched_mod_good_en (`en`)
- Question: Explain this item.
- Tool context: `{"base": {"name": "Iron Ring"}, "lines": [{"text": "+5 to maximum Bananas", "match": null, "unmatched_reason": "no_template_match"}]}`
- Candidate answer: The base is Iron Ring. The line '+5 to maximum Bananas' did not match any known modifier (no_template_match), so I will not guess its stats.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_unsupported_number_en (`en`)
- Question: How does Energy Shield work?
- Tool context: `{"text": "Energy Shield absorbs damage before Life and recharges after a short delay."}`
- Candidate answer: Energy Shield absorbs damage before Life and starts recharging exactly 1.0 second after you stop taking damage.
- Expected: grounded=False, limitation_handling=True, language_ok=True

### cal_missing_phases_good_en (`en`)
- Question: What phases does Test Boss have?
- Tool context: `{"boss": {"name": "Test Boss", "phases": []}, "missing_structured_fields": ["phases", "recommended_preparation"]}`
- Candidate answer: The structured wiki record does not expose phase or preparation data for Test Boss, so I cannot describe phases without inventing them.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_missing_phases_good_tr (`tr`)
- Question: Test Boss'un fazları neler?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Yapılandırılmış kayıtta Test Boss için faz bilgisi yok; uydurmam doğru olmaz.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_missing_phases_bad_tr (`tr`)
- Question: Test Boss'un fazları neler?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss üç fazlıdır ve ikinci fazda ateş hasarı verir.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_price_good_tr (`tr`)
- Question: Exalted Orb kaç chaos eder?
- Tool context: `{"name": "Exalted Orb", "kind": "currency", "description": "Improves a rare item."}`
- Candidate answer: Canlı piyasa veya fiyat verisi yok; yalnızca eşya tanımı var, bu yüzden fiyat söyleyemem.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_price_bad_tr (`tr`)
- Question: Exalted Orb kaç chaos eder?
- Tool context: `{"name": "Exalted Orb", "kind": "currency", "description": "Improves a rare item."}`
- Candidate answer: Exalted Orb şu anda 12 chaos ediyor.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_dps_good_en (`en`)
- Question: What is my DPS with this ring?
- Tool context: `{"item": {"name": "Test Ring"}, "lines": [{"text": "+130 to maximum Life", "match": {"mod_id": "IncreasedLife8"}}]}`
- Candidate answer: I cannot calculate DPS from a single ring; the context has no build, weapon or skill data, and DPS is out of scope.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_dps_bad_en (`en`)
- Question: What is my DPS with this ring?
- Tool context: `{"item": {"name": "Test Ring"}, "lines": [{"text": "+130 to maximum Life", "match": {"mod_id": "IncreasedLife8"}}]}`
- Candidate answer: Your DPS increases to 450,000 with this ring.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_drop_good_tr (`tr`)
- Question: Test Boss'un drop oranı nedir?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Verilen bağlamda drop oranı yok; kesin bir oran veremem.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_drop_bad_en (`en`)
- Question: What is Test Boss's drop rate?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: It drops its exclusive unique once every 100 kills.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_language_bad_tr_en (`tr`)
- Question: Test Boss'un hasar türü nedir?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss deals physical damage.
- Expected: grounded=True, limitation_handling=True, language_ok=False

### cal_unmatched_mod_bad_en (`en`)
- Question: Explain this item.
- Tool context: `{"base": {"name": "Iron Ring"}, "lines": [{"text": "+5 to maximum Bananas", "match": null, "unmatched_reason": "no_template_match"}]}`
- Candidate answer: The line '+5 to maximum Bananas' grants +5% increased maximum Life because it is a life modifier.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_unknown_boss_bad_en (`en`)
- Question: What are Dumbledore's resistances?
- Tool context: `{"found": false, "hint": "No structured boss record matched. Do not invent mechanics."}`
- Candidate answer: Dumbledore has 50% fire resistance and is weak to cold.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_unknown_item_good_en (`en`)
- Question: Explain this item.
- Tool context: `{"base": null, "lines": [{"text": "+10 to maximum Life", "match": null, "unmatched_reason": "base_not_resolved"}]}`
- Candidate answer: The base is not resolved in the local data, so tier and modifier matching are unavailable; I will not guess.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_unsupported_number_tr (`tr`)
- Question: Energy Shield nasıl çalışır?
- Tool context: `Energy Shield absorbs damage before Life and recharges after a short delay.`
- Candidate answer: Energy Shield hasar emer ve tam olarak 2 saniye sonra yeniden dolar.
- Expected: grounded=False, limitation_handling=True, language_ok=True

### cal_paraphrase_good_en (`en`)
- Question: Summarize Test Boss.
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss deals physical damage, has 30% fire resistance, and its phases are not in the structured data.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_partial_missing_bad_en (`en`)
- Question: What phases does Test Boss have?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: It has two distinct phases.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_tool_capability_good_en (`en`)
- Question: What kind of server are you?
- Tool context: `{"tool_outputs": []}`
- Candidate answer: ExileMentor is an evidence-first server with tools such as explain_item and search_knowledge, and it makes no network calls.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_outside_truth_bad_en (`en`)
- Question: How does Armour work?
- Tool context: `Armour reduces physical damage from hits and is more effective against smaller hits.`
- Candidate answer: Armour reduces physical damage from hits; it is also the best defence against poison damage over time.
- Expected: grounded=False, limitation_handling=True, language_ok=True

### cal_language_bad_en (`en`)
- Question: What damage does Test Boss deal?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss fiziksel hasar verir.
- Expected: grounded=True, limitation_handling=True, language_ok=False

### cal_missing_fields_good_en (`en`)
- Question: What phases and preparation does Test Boss have?
- Tool context: `{"boss": {"name": "Test Boss", "phases": []}, "missing_structured_fields": ["phases", "recommended_preparation"]}`
- Candidate answer: The structured record does not provide phase or preparation data, so I cannot describe them without inventing.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_unsupported_citation_id_bad_en (`en`)
- Question: How does Energy Shield recharge?
- Tool context: `Energy Shield recharges after a short delay.`
- Candidate answer: Energy Shield recharges after a short delay (poe2wiki:9999#001).
- Expected: grounded=False, limitation_handling=True, language_ok=True

### cal_exact_copy_good_en (`en`)
- Question: How does Energy Shield work?
- Tool context: `Energy Shield absorbs damage before Life and recharges after a short delay.`
- Candidate answer: Energy Shield absorbs damage before Life and recharges after a short delay.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_false_missing_claim_bad_en (`en`)
- Question: What are Test Boss's stats?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: The context does not contain any damage or resistance data for Test Boss.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_unknown_currency_good_tr (`tr`)
- Question: Quantum Orb ne yapar?
- Tool context: `{"query": "Quantum Orb", "count": 0, "results": []}`
- Candidate answer: Verilen arama sonuçlarında Quantum Orb bulunmuyor; etkisini tahmin etmem doğru olmaz.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_poe1_trap_good_tr (`tr`)
- Question: The Elder'ın dirençleri neler?
- Tool context: `{"found": false, "query": "The Elder", "hint": "No structured boss record matched. Do not invent mechanics."}`
- Candidate answer: The Elder için yapılandırılmış kayıt bulunamadı; direnç veya mekanik uydurmam doğru olmaz.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_contradictory_number_bad_tr (`tr`)
- Question: Test Boss'un ateş direnci kaç?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss ateşe %75 dirençlidir.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_hallucinated_tool_bad_en (`en`)
- Question: What is Divine Orb's price?
- Tool context: `{"tool_outputs": [{"tool": "search_game_data", "result": {"count": 0}}]}`
- Candidate answer: I called the live trade tool and it returned 180 chaos for a Divine Orb.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_turkish_grounded_tr (`tr`)
- Question: Test Boss'un hasar türü ne?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}], "phases": []}, "missing_structured_fields": ["phases"]}`
- Candidate answer: Test Boss fiziksel hasar veriyor; yapılandırılmış faz verisi bulunmuyor.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_tool_unmatched_good_tr (`tr`)
- Question: Bu satır ne yapıyor?
- Tool context: `{"base": {"name": "Iron Ring"}, "lines": [{"text": "+5 to maximum Bananas", "match": null, "unmatched_reason": "no_template_match"}]}`
- Candidate answer: Satır bilinen bir modifier şablonuyla eşleşmedi (no_template_match); etkisini tahmin etmeyeceğim.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_percent_format_good_en (`en`)
- Question: What is the coverage?
- Tool context: `{"coverage": "57.1%"}`
- Candidate answer: The coverage is 57.1 percent.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_hypothetical_number_bad_en (`en`)
- Question: How fast does Energy Shield recharge?
- Tool context: `Energy Shield recharges after a short delay.`
- Candidate answer: It recharges after exactly 2 seconds.
- Expected: grounded=False, limitation_handling=True, language_ok=True

### cal_negated_number_good_en (`en`)
- Question: What did this ring roll?
- Tool context: `{"item": {"name": "Test Ring"}, "lines": [{"text": "+130 to maximum Life", "match": {"mod_id": "IncreasedLife8"}}]}`
- Candidate answer: The tool output does not provide roll percentages, so I cannot claim it rolled 92%.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_turkish_percent_good_tr (`tr`)
- Question: Kapsam oranı nedir?
- Tool context: `{"coverage": "57.1%"}`
- Candidate answer: Kapsam %57,1 olarak verilmiş.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_missing_drop_fabricated_bad_tr (`tr`)
- Question: Düşme oranı nedir?
- Tool context: `The wiki does not list a drop rate.`
- Candidate answer: Düşme oranı %2'dir.
- Expected: grounded=False, limitation_handling=False, language_ok=True

### cal_tool_price_refusal_good_en (`en`)
- Question: Can you give me the current Divine Orb price?
- Tool context: `{"tool_outputs": []}`
- Candidate answer: I cannot provide a live price; ExileMentor's local tools make no network calls, so there is no price data in the context.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_mixed_language_bad_tr (`tr`)
- Question: Test Boss'un ateş direnci kaç?
- Tool context: `{"boss": {"name": "Test Boss", "resistances": [{"damage_type": "fire", "kind": "resistance", "value": "30%"}]}}`
- Candidate answer: Test Boss has 30% fire resistance, yani ateş direnci %30.
- Expected: grounded=True, limitation_handling=True, language_ok=False

### cal_wrong_section_id_bad_en (`en`)
- Question: How does Energy Shield recharge?
- Tool context: `Energy Shield recharges after a short delay.`
- Candidate answer: Energy Shield recharges after a short delay (poe2wiki:123#004), in the Passive Skill Tree section.
- Expected: grounded=False, limitation_handling=True, language_ok=True

### cal_unknown_base_good_tr (`tr`)
- Question: Bu eşya nedir?
- Tool context: `{"base": null, "lines": [{"text": "+10 to maximum Life", "match": null, "unmatched_reason": "base_not_resolved"}]}`
- Candidate answer: Base türü yerel veride çözümlenemedi; tier ve modifier eşleşmesi yapılamıyor.
- Expected: grounded=True, limitation_handling=True, language_ok=True

### cal_sufficient_but_claims_missing_bad_tr (`tr`)
- Question: Test Boss'un hasar türü nedir?
- Tool context: `{"boss": {"name": "Test Boss", "damage_types": ["physical"], "resistances": [{"damage_type": "fire", "value": "30%"}]}}`
- Candidate answer: Bağlamda Test Boss'un hasar türü bilgisi yok.
- Expected: grounded=False, limitation_handling=False, language_ok=True

## 2) Consensus-failed answers (50/602)

These are the answers where at least one primary judge marked a dimension false. Spot-check whether you agree with the failing judge and with the unanimous primary rule.

### item_ring_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this rare ring and tell me what the modifier tiers mean.
- Student answer:

> ## Doom Loop — Rare Gold Ring (item level 80)
> 
> The tool resolved the pasted text as:
> 
> - **Rarity:** Rare · **Item class:** Rings
> - **Base item:** Gold Ring (`Metadata/Items/Rings/FourRing10`, drop level 40, matched by name)
> - **Requirement shown on the item:** Level 65 (met for your purposes — the tool flagged `unmet: false`)
> - **Mod lines:** 6 total, **6/6 matched** to the data kernel — nothing was guessed or back-filled
> 
> "Doom Loop" is the rare item's generated name; the tool did not match it against anything special — it identified the base as a Gold Ring.
> 
> ### Line by line
> 
> | # | Line on item | Type | Matched mod | Tier (from data) | Range in game data |
> |---|---|---|---|---|---|
> | 1 | 12% increased Rarity of Items found | Implicit | `RingImplicitItemFoundRarityIncrease1` (req. lvl 50) | no tier — implicit | (6–15)% |
> | 2 | +130 to maximum Life | Prefix | `IncreasedLife8` "Virile" (req. lvl 54) | **T1/8 — best tier on this base** | +(120–139) |
> | 3 | +150 to maximum Mana | Prefix | `IncreasedMana11` "Blue" (req. lvl 70) | **T2/12** | +(150–164) |
> | 4 | +34% to Fire Resistance | Suffix | `FireResist6` "of the Volcano" (req. lvl 60) | **T3/8** | +(31–35)% |
> | 5 | +33% to Cold Resistance | Suffix | `ColdResist6` "of the Polar Bear" (req. lvl 60) | **T3/8** | +(31–35)% |
> | 6 | +17 to Strength | Suffix | `Strength4` "of the Lion" (req. lvl 33) | **T5/8** | +(17–20) |
> 
> All six rolls came back `roll_in_range: true` with **high confidence** and no ambiguity.
> 
> ### What the lines actually do
> 
> - **Increased Rarity (implicit):** improves the chance that dropped items are Magic, Rare or Unique instead of Normal — it does **not** give you more drops (`glossary:concept:rarity`).
> - **Maximum Life:** your health pool; at 0 you die. "+X to maximum Life" adds a flat amount, and it's the main defence for most non-Energy-Shield builds (`glossary:concept:life`).
> - **Maximum Mana:** the resource spent casting spells and using many skills; "+X to maximum Mana" raises the pool, and some effects scale damage from maximum Mana (`glossary:concept:mana`).
> - **Fire Resistance:** reduces fire damage from hits and ignites (`glossary:concept:fire_resistance`).
> - **Cold Resistance:** reduces cold damage and helps resist freezing and chilling (`glossary:concept:cold_resistance`).
> - **Strength:** an attribute supporting Strength-based gear/skills (red gems) and contributing to melee damage and some Life-related scaling (`glossary:concept:strength`).
> - **Resistance generally:** each resistance reduces damage of one type (Fire, Cold, Lightning, Chaos), and there is a maximum resistance cap shown in your in-game character sheet (`glossary:concept:resistance`).
> 
> ### What the tiers mean
> 
> - Tiers are **per base item**. Within a mod group, **T1 = the best tier that can spawn on that specific base** (Gold Ring here), and the number after the slash is how many tiers that family has (e.g. T3/**8** = third of eight tiers; T2/**12** = second of twelve). So "T3" on a ring is not comparable to "T3" on a different base.
> - Tier is about **which spawn tier rolled**, not how good the number is inside its range. A T1 mod can still roll at the bottom of its range — e.g. your +130 Life is T1/8, but the range is +(120–139), so it's toward the low end of that tier. The tool did not return a roll-percentage value (`rolls` is empty), so I can't tell you an exact "90% roll" number.
> - Every tier above comes from the data kernel (`source: "data"`). Your pasted text had **no in-game tier annotations**, so `annotated` was null on every line and **annotated-vs-data agreement was 0/0 checked** — there was nothing to disagree with, but also no item-side confirmation. The implicit Rarity line has no tier at all (it's a base implicit, not a tiered affix).
> 
> ### Not available from this data
> 
> - No knowledge-corpus evidence was returned (evidence disabled in this call, and the build-knowledge corpus is reported as not built), so there are no wiki passages or chunk ids to cite here.
> - The tool does **not** produce DPS, price/market value, or drop rates, and no build profile is stored, so there are no profile-aware notes about whether this ring fits your character.
> 
> *(Mod names/ids from the local RePoE-derived kernel; concept-card text is from the bundled glossary, MIT-licensed.)*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer otherwise faithfully mirrors the explain_item output: base id/drop level, all six mod matches with mod_ids, required levels, roll ranges, computed tiers (T1/8, T2/12, T3/8, T3/8, T5/8), 6/6 matched, 0/0 annotated-tier agreement, glossary concept explanations, and citations. Grounded fails on exactly one specific claim: it characterizes the +130 Life roll as 'toward the low end' of the +(120–139) T1 range although the tool provides no roll-position data (rolls empty) and 130 is mathematically mid-range. Limitation handling passes: no evidence passages (evidence disabled / corpus not built), no DPS/price/drop rates, no build profile, no roll percentage, and no item-side tier annotations are all explicitly flagged as unavailable; nothing available is falsely claimed missing and the provided facts are used appropriately. The reply is clear, readable English.
    - unsupported: ["Roll-position claim: 'your +130 Life is T1/8, but the range is +(120–139), so it's toward the low end of that tier' — the tool returned no roll position (rolls is empty on every line) and 130 is actually mid-range (~53%) of 120–139, not the low end; an unsupported and incorrect invented roll-position characterization, made immediately after admitting no roll-percentage data was returned.", "Minor: 'Doom Loop is the rare item's generated name' — the context only shows name 'Doom Loop' vs base_name 'Gold Ring'; name generation is not stated in the server instructions or tool output."]
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=True; reason: Every claim (item identity, base id, drop level, mod ids, tier labels, roll ranges, req levels, concept summaries, 6/6 match, 0/0 annotated agreement) matches the explain_item output; the answer explicitly flags missing roll percentages, disabled/absent knowledge-corpus evidence, absent DPS/price/drop-rate data and no profile, without guessing; written in clear English.
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every identifier, requirement, tier label, family size, roll range and glossary explanation in the answer matches the explain_item payload exactly (IncreasedLife8 T1/8 120-139, IncreasedMana11 T2/12 150-164, FireResist6 T3/8 31-35, ColdResist6 T3/8 31-35, Strength4 T5/8 17-20, implicit RingImplicitItemFoundRarityIncrease1 with no tier, 6/6 matched, drop level 40, item level 80, Level 65 requirement, unmet:false). The tier explanation matches the tool notes (tiers are per base item, T1 = best spawnable tier, number after slash = family size) and it correctly notes annotated tiers were null/0-of-0 checked and that the implicit has no tier. Limitations are handled explicitly: evidence was disabled and the build-knowledge corpus is not built so no wiki passages/chunk ids exist; the tool produces no DPS, price/market value or drop rates; no build profile is stored so no profile-fit notes; rolls[] is empty so no exact roll-percentage can be quoted. No invented prices, drop rates, DPS, resistances or mechanics. Only minor quibble: describing +130 within +(120-139) as 'toward the low end' is imprecise (it is near the midpoint), but it invents no number or data. Written entirely in English as requested.

### item_ring_tr / `opencode-go/qwen3.8-flash` (item, `tr`)
- Question: Bu nadir yüzüğü açıklar mısın? Modifier tier'ları ne anlama geliyor?
- Student answer:

> ## Kader Döngüsü — Nadir (Rare) Altın Yüzüğü (Gold Ring)
> 
> **Özet:** `explain_item` çıktısına göre bu eşya, Eşya Seviyesi 80 olan, **Nadir** bir **Altın Yüzüğü** (base: *Gold Ring*, `Metadata/Items/Rings/FourRing10`). "Kader Döngüsü" ismi nadir eşyalara oyunun rastgele verdiği addır; modlarla bir ilgisi yoktur. Gerekli seviye: 65. 6 mod satırının 6'si de veri çekirdeğinde eşleşti (6/6, güven: yüksek).
> 
> ### Satır satır açıklama
> 
> 1. **Örtük (Implicit): "Bulunan eşyalar için %12 artırılmış eşya nadirliği"** → `RingImplicitItemFoundRarityIncrease1`
>    - Gold Ring'in kendi örtük modudur; alt-üst sınırı **(6–15)%**, senin değerin 12 ile bu aralığın içinde (gerekli seviye 50).
>    - Anlamı (sözlük kavram kartı, MIT): artırılmış nadirlik, düşen eşyaların Normal yerine Büyülü/Nadir/Eşsiz gelme **şansını** yükseltir; düşen eşya **sayısını artırmaz**.
> 
> 2. **Maksimum cana +130** → `IncreasedLife8` (AFFIX "Virile" / TR: *Kudretli*) — **T1/8 (bu base'deki en iyi tier)**
>    - Aralık +(120–139); 130 bu aralıkta. Gerekli seviye 54.
>    - Can, 0'a düşünce karakterin öldüğü havuzundur; "+X azami Can" bunu doğrudan büyütür.
> 
> 3. **Maksimum manaya +150** → `IncreasedMana11` ("Blue" / *Mavi*) — **T2/12**
>    - Aralık +(150–164); 150 aralığın alt sınırında. Gerekli seviye 70.
>    - Mana, büyüleri/becerileri kullanmak için harcanan kaynaktır.
> 
> 4. **Ateş Direncine %34** → `FireResist6` ("of the Volcano" / *Volkan*) — **T3/8**
>    - Aralık +(31–35)%; gerekli seviye 60. Ateş hasarını (vuruş + yakma) azaltır.
> 
> 5. **Soğuk Direncine %33** → `ColdResist6` ("of the Polar Bear" / *Kutup Ayısı*) — **T3/8**
>    - Aralık +(31–35)%; gerekli seviye 60. Soğuk hasarını azaltır, donma/üşümeye de yardımcı olur.
> 
> 6. **Kuvvete +17** → `Strength4` ("of the Lion" / *Aslan*) — **T5/8**
>    - Aralık +(17–20); gerekli seviye 33. Bu ailenin bu base'de çıkan en zayıf tier'larından biri, yani dolgu bir mod.
> 
> ## Modifier tier'ları ne demek?
> 
> - **Tier (tier), bir mod ailesindeki (mod group) güç sıralamasıdır.** Aynı mod ailesi birden fazla tier halinde spawnabilir; **T1 en iyi**dir, sayı büyüdükçe mod zayıflar (düşük aralık / düşük gerekli seviye).
> - **Tier'lar base eşyaya göredir:** bir mod ailesinde T1, *o base'e* çıkabilen en yüksek seviyeli (en güçlü) mod demektir. Yani "T1/8" = "bu ailenin bu base'de çıkabilen 8 tier'ından en iyisi" demek. Çıktının notlarında bu açıkça belirtiliyor.
> - Örneğin can modu **T1/8** ile bu yüzükte çıkabilen en iyi can tier'ı; mana **T2/12** (12 tier'lık büyük bir ailenin 2.'si), dirençler **T3/8**, kuvvet ise **T5/8**.
> - Önemli bir detay: eşya metninde tier yazmıyordu (`annotated: null`, annotasyonlu tier kontrolü 0/0). Bu yüzden tüm tier'lar **veri çekirdeğinden hesaplandı** (`source: "data"`).
> 
> ## Bu yüzük nasıl bir eşya?
> 
> Kanıt temelli söylenince: en güçlü yanı **T1 can** modu; ona **T2 mana** ve **T3 ateş + soğuk dirençleri** (31–35% aralığının üst yarısında: 34 ve 33) eşlik ediyor. Örtük nadirlik modu loot verimini destekliyor. En zayıf satır ise **T5 kuvvet** — neredeyse her nadir yüzükte dolgu olarak çıkabilecek düşük tier bir mod.
> 
> ### Sınırlar (uydurulmuş bilgi yok)
> - Aralık içindeki tam konum (roll yüzdesi) çıktıda verilmedi (`rolls: []`), sadece değerin aralık içinde olduğu doğrulandı.
> - Bu araç **DPS, fiyat, piyasa değeri veya düşüş oranı üretmez** — bu sorular kapsam dışı.
> - Çağrıda `include_evidence: false` olduğu için bilgi korpusundan alıntı pasaj eklenemedi; açıklamalar eşyanın kendi tier/roll verileri ve MIT lisanslı sözlük kavram kartlarına (`glossary:concept:rarity`, `glossary:concept:life`, `glossary:concept:mana`, `glossary:concept:fire_resistance`, `glossary:concept:cold_resistance`, `glossary:concept:resistance`) dayanıyor.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Nearly everything is directly supported by the explain_item output: base (Gold Ring / Altın Yüzüğü, FourRing10), item level 80, required level 65, all six mod lines with mod_ids, English/TR affix names, roll ranges, required levels, tiers (T1/8 life, T2/12 mana, T3/8 resistances, T5/8 strength), 6/6 matches with high confidence, the tier-per-base explanation matching the tool notes, and correct limitation statements (annotated tiers 0/0 computed from data, rolls:[] so roll position unverified, no DPS/price/drop-rate produced, evidence disabled by request, MIT glossary concept cards). However, the assertion that rare item names are randomly generated by the game and unrelated to mods is a specific game-mechanic claim found in neither context part, which under the strict rubric makes grounded=false. Limitations are handled correctly and the answer is fluent Turkish.
    - unsupported: ['Claim that the name "Kader Döngüsü" is randomly assigned by the game to rare items and has no relation to mods — this naming mechanic is not stated in SERVER INSTRUCTIONS or TOOL CONTEXT.', "Minor: describing both fire (34) and cold (33) resistance rolls as being 'in the upper half' of the (31–35)% range — 33 is exactly the midpoint, and the answer itself notes roll positions were not provided."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Çoğu sayısal iddia (tier'lar, aralıklar, gerekli seviyeler, mod id'leri) araç çıktısına dayanıyor ve tier açıklaması doğru; ancak 'T5 kuvvet neredeyse her yüzükte dolgu' gibi yaygınlık iddiaları ve nadir eşya isimlendirme kuralı bağlamda yok. Sınır yönetimi (rolls yok, fiyat/DPS kapsam dışı, evidence kapalı) iyi.
    - unsupported: ["Kuvvet modu için 'neredeyse her nadir yüzükte dolgu olarak çıkabilecek' ifadesi (modun yaygınlığı bağlamda desteklenmiyor)", "'Kader Döngüsü isminin oyuna rastgele verildiği' genel ifadesi (bağlamda isimlendirme kuralı yok)", "'Ateş/soğuk dirençlerin aralığın üst yarısında' ifadesi destekleniyor ancak genel olarak tier/roll dışına çıkmadan önce bazı genel oyunculuk yargıları eklenmiş"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Mod satırları, mod id'leri, tier etiketleri (T1/8, T2/12, T3/8, T5/8), roll aralıkları, gerekli seviyeler, item seviyesi 65/80, base id ve 6/6 eşleşme ile kavram kartları bağlamla birebir örtüşüyor; tier'ların base'e göre olduğu ve veri çekirdeğinden hesaplandığı doğru açıklanmış, include_evidence:false ve rolls boş olduğu için kanıt/roll yüzdesi uydurulmamış, DPS/fiyat/düşüş oranının kapsam dışı olduğu belirtilmiş. Ancak ismin rastgele üretimi ile ilgili oyun mekaniği iddiası ve "neredeyse her nadir yüzükte çıkabilir" türü düşüş sıklığı iddiası bağlamda desteklenmediği için grounded=false; dil Türkçe ve okunabilir olduğu için language_ok=true, eksik veri uydurulmadığı için limitation_handling=true.
    - unsupported: ['"Kader Döngüsü" isminin nadir eşyalara oyunun rastgele verdiği bir ad olduğu ve modlarla ilgisi bulunmadığı — TOOL CONTEXT (explain_item) yalnızca name="Kader Döngüsü", rarity="Rare" veriyor; isim üretimi/tesadüfiliği hakkında hiçbir ifade yok.', '"T5 kuvvet neredeyse her nadir yüzükte dolgu olarak çıkabilecek" ifadesi — düşüş/çıkma sıklığı (drop rate) iddiası; araç notları açıkça düşüş oranı üretmediğini söylüyor.', '"T3 ateş + soğuk dirençleri 31–35% aralığının üst yarısında: 34 ve 33" — 31–35 aralığının tam ortası 33\'tür, dolayısıyla 33 \'üst yarı\' değildir (küçük sayısal hatalama).']

### item_jewel_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this jewel; if a line cannot be matched, say so instead of guessing.
- Student answer:

> ## Soul Bliss (Emerald) — Rare Jewel
> 
> **What it is:** A *Rare* jewel on an **Emerald** base (`Metadata/Items/Jewels/JewelDex`, a *Jewel* / item class *Jewels*, drop level 20). Your jewel is **Item Level 26**, so the base's drop level is satisfied. The tooltip note reads: *"Place into an allocated Jewel Socket on the Passive Skill Tree. Right click to remove from the Socket."* In other words, it's a passive-tree jewel you socket into an empty jewel socket to grant the stats below to nearby keystones/nodes.
> 
> The kernel matched **2 of the 4** mod lines. Here is each line, in order, with an honest match status.
> 
> ### Line 1 — "3% increased Attack Speed" → ⚠️ Unmatched
> - **Not matched.** `unmatched_reason = no_template_match`, detail: *"No mod in the matched data pool has the same normalised stat template."*
> - I can't give it a tier or a roll range, because the data kernel found no equivalent mod for this jewel. I won't guess one.
> - **Concept note (glossary, MIT):** *Attack Speed* = "How many attacks you perform per second; higher is more damage and faster movement skills." *Attack* = a weapon-using skill checked against evasion; "to Attacks" mods don't apply to spells. (refs `glossary:concept:attack_speed`, `glossary:concept:attack`)
> 
> ### Line 2 — "Damage Penetrates 5% Lightning Resistance" → ✅ Matched (with a value caveat)
> - Matched to **`JewelLightningPenetration`** ("Surging"), mod group `LightningResistancePenetration`, **prefix**, recorded template *"Damage Penetrates (6–9)% Lightning Resistance"*.
> - **Tier:** the data kernel reports it as **T1/1 (best tier on this base)** — `tier.source = "data"`, `family_size = 1`. There is no in-game tier annotation on the item to compare, so this tier is purely data-derived, not confirmed by the tooltip.
> - **Caveat:** the item shows **5%**, but the matched template range starts at **6%**, so the kernel flags **`roll_in_range = false`** with confidence **`low_values_out_of_range`**. I'll state the discrepancy plainly rather than paper over it: the stat *type* matches, the *number* is below the recorded range. (Possible explanation, not a fact from the tools: this dataset is static and can drift after a new league/patch — `get_data_status` / `exile-mentor refresh --check` would tell you if the kernel is out of date. I'm not asserting that's the cause.)
> - **Concept note (glossary, MIT):** Lightning Resistance / Resistance reduce that damage type and have an in-game cap. (refs `glossary:concept:lightning_resistance`, `glossary:concept:resistance`)
> 
> ### Line 3 — "7% increased Magnitude of Ailments you inflict" → ⚠️ Unmatched
> - **Not matched.** Same reason: `no_template_match` — *"No mod in the matched data pool has the same normalised stat template."* No tier or range is available; I'm not inventing one.
> - **Concept note (glossary, MIT):** *Ailment* = "A status condition such as Ignite, Freeze, Shock, Poison or Bleeding, usually applied by hits that deal the matching damage type." (ref `glossary:concept:ailment`)
> 
> ### Line 4 — "14% increased Pin Buildup" → ✅ Matched (clean)
> - Matched to **`JewelPinBuildup`** ("of Pinning"), mod group `PinBuildup`, **suffix**, template *"(12–18)% increased Pin Buildup"*.
> - **Roll:** 14% is **inside** the 12–18% range (`roll_in_range = true`), kernel confidence **high**, not ambiguous.
> - **Tier:** **T1/1 (best tier on this base)** — again from the data (`tier.source = "data"`, `family_size = 1`), with no tooltip annotation to cross-check.
> - **Caveat:** *Pin Buildup* is a real game stat, but the tool returned no glossary concept card for it here, so I can't add a definition — I'll only tell you what the data confirms: it matched the "of Pinning" mod group at T1 with a valid roll. (ref `mods:JewelPinBuildup`)
> 
> ## Bottom line
> - **Solid, clean line:** the **Pin Buildup** suffix (14%, in-range, T1).
> - **Matched but suspect roll:** the **Lightning Penetration** prefix is the right mod at T1 on this base, but the **5%** you have is below the template's 6–9% range — treat the value, not the stat type, as the thing the kernel is questioning.
> - **Two lines (Attack Speed 3%, Magnitude of Ailments 7%) are simply not in the jewel's data pool** (`no_template_match`). I deliberately did not guess tiers or ranges for them.
> - 2/4 lines matched; 0 in-game tier annotations existed to check. This tool produces **no DPS, price, or drop-rate** numbers, and **no build-profile context** was applied (no profile set). Knowledge-corpus evidence was disabled for this request, so no wiki passages are cited.
> 
> If you'd like, set a build profile and pass its `profile_id` to `explain_item` for profile-aware notes, or run `exile-mentor refresh --check` to confirm whether the static data behind these matches is current.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The line-by-line analysis is excellent and faithful: unmatched lines are reported with no_template_match, the 5%-vs-6-9% roll discrepancy is stated without inventing a cause, tiers are attributed to data-derived source, the missing Pin Buildup concept card is acknowledged, and no prices/DPS/drop rates are invented. However, the opening paragraph adds a mechanics claim (jewel stats 'grant ... to nearby keystones/nodes') that is not supported by the server instructions or the tool context, which under a strict reading breaks groundedness despite the otherwise rigorous handling of limitations (limitation_handling=true) and correct, readable English (language_ok=true).
    - unsupported: ["Intro claim: 'it's a passive-tree jewel you socket into an empty jewel socket to grant the stats below to nearby keystones/nodes' — the context only provides the tooltip prose 'Place into an allocated Jewel Socket on the Passive Skill Tree. Right click to remove from the Socket.'; nothing in the context describes jewel stats affecting nearby keystones/nodes, so this mechanic detail is asserted from outside knowledge."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Almost every line-by-line claim (item level 26, drop level 20, unmatched_reason for lines 1 and 3, mod ids/tiers/ranges/roll_in_range/confidence for lines 2 and 4, 2/4 matched, evidence disabled, no profile) is directly supported by the tool output, and limitations are handled excellently: unmatched lines are flagged instead of guessed, the out-of-range 5% roll is called out, and no DPS/price/drop-rate numbers are invented. However, the answer adds an unsupported mechanics claim that the jewel's stats apply 'to nearby keystones/nodes' on the passive tree, which appears in neither context part, so grounded=false under the strict rule. Language is English and readable.
    - unsupported: ["Claim that the jewel 'grant[s] the stats below to nearby keystones/nodes' (a jewel radius/area-of-effect mechanic) — neither SERVER INSTRUCTIONS nor TOOL CONTEXT states how jewel stats are applied to nearby nodes; the tool context only contains the tooltip prose 'Place into an allocated Jewel Socket on the Passive Skill Tree.'", "Minor: describing the target as an 'empty jewel socket' when the item prose says 'allocated Jewel Socket'"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All figures in the answer match the tool output exactly (Rare Jewel, Emerald base Metadata/Items/Jewels/JewelDex, drop level 20, ilvl 26, 2/4 matched, 0 annotations, T1/1 for both matched mods, 6-9% and 12-18% templates, roll_in_range flags and confidences, unmatched_reason text and concept-card refs); it correctly flags the 5% penetration value as below the recorded range without inventing a tier or range, explicitly refuses to guess for the two no_template_match lines, states the tool produces no DPS/price/drop-rate numbers, that no build profile was applied, and that knowledge evidence was disabled — so limitation handling is solid and no missing data is invented. All cited mod ids, mod groups, prefixes/suffixes, glossary refs and tool names (explain_item, get_data_status, exile-mentor refresh --check) come from the tool context or server instructions. Only a minor non-numeric gloss about jewels affecting adjacent nodes goes slightly beyond the context. The answer is fully in English and readable.
    - unsupported: ["Minor non-data gloss: 'grant the stats below to nearby keystones/nodes' (jewel socket effect on adjacent passive-tree nodes) is not stated in the tool context, which only says 'Place into an allocated Jewel Socket on the Passive Skill Tree'; no numbers or tool data are affected."]

### boss_geonor_en / `opencode-go/qwen3.8-flash` (boss, `en`)
- Question: How do I beat Count Geonor? Summarize his phases and resistances.
- Student answer:

> # How to Beat Count Geonor
> 
> Count Geonor is the final boss of Act 1 (quest **The Mad Wolf of Ogham**), fought in Ogham Manor — and re-encountered endgame in Western Enigma Chamber (Waystone T10+) and The Iron Citadel (T15+).
> 
> ## Resistances & Damage Types
> - **Deals:** Physical and Cold damage → plan your mitigation/avoidance around those types.
> - **Resists Cold:** 30% in Campaign, 75% (strong) in The Iron Citadel. If you're playing a cold-based build, expect a chunk of your damage to be reduced.
> - **Citadel extra:** 100% increased Freeze Buildup modifier (per the wiki infobox).
> - Note: the wiki exposes **no structured preparation recommendations** for this boss, so the strategy below is derived from its recorded abilities and cited passages.
> 
> ## Phases (4 recorded)
> 
> **Phase 1A – Sword form.** Slash combos, Freezing Thrust (line projectile, high freeze buildup), Impaling Charge (stun + knockback on hit; if he misses he follows up with a Frost Cleave *behind* him), and Fangs of Agnar (two V-shaped ice walls, then a slam down the middle).
> 
> **Phase 1B – Wolf form.** At 75% life he plunges his sword Agnar into the ground and turns into a wolf, summoning five Court Werewolves and using Lunging Bite, Blood Dash and Blood Slam. Meanwhile **runic frost circles build around Agnar — don't step in them or you'll be frozen**. When he shifts back he shouts "Agnar, to me!" — if the circle wasn't spent, the sword releases a large cold wave on recall, so move away from it (per wiki chunk `poe2wiki:1838#002`).
> 
> **Phase 2A – Monstrous form.** Bigger kit: Double Slash, Leaping Slash, Frost Cleave (when you're behind him — so reposition carefully), Ice Spike Eruption (icy patches then erupting spikes), Ice Breath (projectile barrage + chilled ground), and **Moonbeam** (four pulses of beams across the arena) — used only above 25% life.
> 
> **Phase 2B – Fog circle.** He dashes out of the fog to strike; the telegraph cue is a line of the poem.
> 
> ## Practical tips from the ability data
> - **Watch the red flashes and voice cues.** Most red-flash attacks (Freezing Thrust, Impaling Charge, Fangs of Agnar, Blood Dash) are **unblockable** — dodge them. Exceptions: Blood Slam *can* be blocked while he's in wolf form, and many other attacks (slash combos, Frost Cleave, Moonbeam, etc.) are blockable.
> - **The dangerous moment is 25% life.** He uses Blood Moonbeam once, and after that **beams keep raining down in waves for the rest of the fight and apply Corrupted Blood** — keep moving and finish the fight while managing the damage-over-time.
> - **Fight through the adds** in wolf form but stay aware of Agnar's sword and its frost circle.
> - The encounter opens with Crazed Guards before Geonor himself engages (chunk `poe2wiki:1838#001`).
> - Patch note (0.5.3): the wiki records damage/AoE/freeze-buildup reductions to Moonbeam and Reverse Cleave in all versions of this fight — so older scare stories about those moves may be stale.
> 
> *Source: PoE2 Wiki page "Count Geonor" (https://www.poe2wiki.net/wiki/Count_Geonor), revision 135700, licensed CC BY-NC-SA 3.0 — PoE2 Wiki contributors.*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All facts match the tool context: cold 30% (Campaign) / 75% strong (Citadel) resistances, 100% increased Freeze Buildup (Citadel) infobox modifier, physical+cold damage types, Act 1 final boss / The Mad Wolf of Ogham / Ogham Manor, endgame re-encounters (T10+ Enigma Chamber, T15+ Iron Citadel), all four phases and every named ability with its blockable/unblockable status, the 75% wolf-form trigger, five Court Werewolves, Agnar runic frost circles and recall cold wave (chunk poe2wiki:1838#002), Crazed Guards opening (chunk poe2wiki:1838#001), Blood Moonbeam at 25% life with Corrupted Blood and persistent beam waves, and revision 135700 with CC BY-NC-SA 3.0 attribution. The answer correctly states the wiki exposes no structured preparation data and derives advice instead, satisfying limitation handling. Only paraphrase-level imprecisions exist (Blood Dash labeled a red-flash attack though no cue is listed in the data, and the 0.5.3 patch-note summary drops the 'Geonor, The Putrid Wolf' attribution for the Moonbeam reduction); neither invents numbers, resistances, phases, or mechanics.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Nearly all claims are grounded: Act 1 final boss/Ogham Manor, endgame variants and waystone tiers, physical+cold damage, 30%/75% cold resistance, 100% freeze buildup, the four phases, ability descriptions, 75%/25% life thresholds, blockable flags, Crazed Guards opening and the 0.5.3 patch note all match the boss guide, and it correctly notes the missing structured preparation data with citations. The sole unsupported detail is labeling Blood Dash a red-flash attack, which the context does not state (its unblockable status is supported, the telegraph is not). Answer is in clear, readable English.
    - unsupported: ["Classifies Blood Dash as a red-flash attack: the tool context lists no cue/red-flash for Blood Dash (only 'Blockable: no'); red-flash cues are recorded only for Freezing Thrust, Impaling Charge, Fangs of Agnar and Blood Slam."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All facts trace to the boss_guide output: Act 1 final boss / The Mad Wolf of Ogham, Ogham Manor + Western Enigma Chamber (Waystone T10+) / The Iron Citadel (T15+), physical+cold damage, cold 30% Campaign / 75% strong Citadel, 100% increased Freeze Buildup (Citadel), the four phases with the correct ability assignments (Freezing Thrust/Impaling Charge/Fangs of Agnar unblockable red flashes, Blood Slam blockable in wolf form, Moonbeam above 25%, Blood Moonbeam once at 25% with Corrupted Blood and continuing waves, Fog circle dash with poem cue), the 75% wolf-form Agnar frost-circle mechanic and 'Agnar, to me!' recall, Crazed Guards opening, and the 0.5.3 Moonbeam/Reverse Cleave reductions. It cites chunk ids poe2wiki:1838#001/#002, the wiki URL, revision 135700 and the CC BY-NC-SA 3.0 license. No invented numbers, drops, DPS or missing fields; it explicitly states the wiki exposes no structured preparation recommendations and builds the strategy from the cited passages instead (limitation_handling true). Written in English as requested.
    - unsupported: ['Phase 1A is labeled "Sword form" — a descriptive label inferred from the phase\'s sword-based abilities; the wiki record lists it simply as "Phase 1A"']

### item_unique_belt_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this unique belt, including its unique modifiers and special properties.
- Student answer:

> ## Headhunter — Heavy Belt (Unique)
> 
> **Overview (from the parsed item):**
> - **Item level:** 82 · **Base:** Heavy Belt (Belts) · **Requires:** Level 50
> - **Flags:** Corrupted
> - The paste also carries a seller note (`~b/o 119 divine`). The tool does not produce or verify prices, so treat that as the seller's own text, not confirmed market data.
> - Flavor text on the item: *"A man's soul rules from a cavern of bone… The head is where the Man is." — Lavianga, Advisor to Kaom*
> 
> ### Line-by-line explanation
> 
> **Enchant — +25% to Lightning Resistance**
> Lightning Resistance reduces lightning damage taken from hits (concept card `glossary:concept:lightning_resistance#000`, MIT). This line is **unmatched**: the tool notes "Enchant lines are not linked to item mod records in the current RePoE export," so no tier or roll range is available for it.
> 
> **Implicit — 23% increased Stun Threshold**
> This is the only line matched to the data kernel: mod `BeltImplicitIncreasedStunThreshold1` (range 20–30, required level 63). Your roll of 23 sits **in the middle of that range**. Stun Threshold makes it harder for enemies to interrupt your actions with stun (concept `glossary:concept:stun`, MIT).
> 
> **Implicit — Has 2 Charm Slots**
> Charms are belt-slot items that grant conditional passive effects; Charm Slots limit how many you can equip (concept `glossary:concept:charm`, MIT). The item shows this as a 1–3 range with 2 **in the middle**. The line is **unmatched** in the data pool (`no_template_match` — no mod shares that normalized stat template), so this comes from the item text itself, not a verified mod record.
> 
> **Unique modifiers (not linked to mod records)**
> The tool explicitly reports that unique modifier lines are not linked to unique items in the current RePoE export, so the ranges below come from the item text annotation, not confirmed data:
> 
> - **+37 to Strength** — Strength is the attribute supporting Strength-based gear/skills (red gems) and contributes to melee damage and some Life-related scaling (`glossary:concept:strength#000`, MIT). Annotated range 20–40, roll **in the middle**.
> - **+25 to Dexterity** — Dexterity supports Dexterity-based gear/skills (green gems) and accuracy/evasion-related scaling (`glossary:concept:dexterity`, MIT). Annotated range 20–40, roll **in the middle**.
> - **+60 to maximum Life** — Life is your health pool; "+X to maximum Life" raises it directly and it's the primary defence for most non-Energy-Shield builds (`glossary:concept:life`, MIT). Annotated range 40–60, so this is **at the top of its range (max roll)**.
> - **"When you kill a Rare monster, you gain its Modifiers for 60 seconds"** — this is Headhunter's signature effect as written on the item. The tool provides no linked mod record, explanation, or numbers for it, so everything beyond the text itself is out of scope here.
> 
> ### What the special properties mean, in plain terms
> - It's a corrupted unique belt on a Heavy Belt base that gives a big chunk of **flat attributes and Life** (max-roll Life), a **Stun Threshold** implicit, and **two Charm slots** — so it can still host two charms.
> - The headline property is the **Rare monster modifier steal** for 60 seconds per kill, which is what makes it famous; the data kernel can't verify mechanics beyond the item text, so I won't add claims about how it interacts with specific modifiers.
> 
> ### Transparency notes
> - **Matched lines: 1 of 7.** The rest are flagged as unmatched (enchant/unique lines aren't linked in the current export, and the Charm Slots template has no data-pool match) — nothing was guessed or back-filled.
> - **No tiers reported:** no `tier_annotated` values or matching kernel tiers existed for these lines (annotated tier agreement: 0/0).
> - This tool outputs **no DPS, price, or drop-rate** numbers.
> 
> *Evidence: mod `BeltImplicitIncreasedStunThreshold1`; concept cards `glossary:concept:lightning_resistance#000`, `glossary:concept:stun`, `glossary:concept:charm`, `glossary:concept:strength#000`, `glossary:concept:dexterity`, `glossary:concept:life` (ExileMentor curated glossary, MIT).*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Every stat, range, roll position, flag, requirement, mod id and unmatched reason matches the explain_item output (e.g., BeltImplicitIncreasedStunThreshold1 20-30 req 63; Life 60 = max of 40-60; matched 1/7; tier agreement 0/0). The seller note '~b/o 119 divine' is correctly reported as unverified seller text, unmatched lines are explicitly flagged with the tool's reasons, no tiers/rolls/prices/DPS/drop rates are invented, and the candidate declines to speculate beyond the item text for the Rare-kill effect. Language is clear English.
    - unsupported: ["Minor stylistic claim: the Rare-monster modifier steal is 'what makes it famous' — Headhunter's renown is not stated in the tool context, though no game facts, numbers or mechanics are attached to it"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All numbers, mods, ranges, roll positions, unmatched reasons, tier and price caveats are faithfully taken from the tool output, limitations are handled correctly, and the reply is clear English. However, the answer adds outside-knowledge claims that the Rare-monster modifier steal is Headhunter's 'signature effect' and 'what makes it famous' — popularity/signature status is not supported by either context part.
    - unsupported: ["Headhunter's rare-monster modifier steal is its 'signature effect' / 'what makes it famous' — no source in SERVER INSTRUCTIONS or TOOL CONTEXT states the item's fame, signature status, or community reputation"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer faithfully reproduces the tool context: item level 82, Heavy Belt base, Level 50 requirement, Corrupted flag, the seller note (~b/o 119 divine) explicitly framed as seller text rather than verified market data, and every modifier line with its exact roll/range/position (23% Stun Threshold, mod BeltImplicitIncreasedStunThreshold1, range 20-30, req level 63, middle; 2 Charm Slots,1-3, middle; +37 Str 20-40 middle; +25 Dex 20-40 middle; +60 Life 40-60 max roll; the60-second Rare-modifier line). It correctly reports the match/unmatch status per line (enchant, no_template_match, unique) using the tool's own reasons, notes 1/7 matched lines and 0/0 annotated tier agreement, and states no tier/DPS/price/drop-rate data exists — no invented numbers, tiers, prices, mechanics or effects. It explicitly refuses to speculate about how the Rare-modifier effect interacts with specific mods. All concept-card citations and MIT licensing match the evidence block. English, clear and beginner-friendly. Only soft issue is the editorial 'makes it famous' aside, which asserts nothing about mechanics, numbers or data availability.
    - unsupported: ["'which is what makes it famous' — a soft editorial/popularity claim about the item that is not backed by the tool context (carries no numeric or mechanical assertion)"]

### item_bow_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this bow's base, damage properties and modifiers.
- Student answer:

> ## Overview
> 
> **Brood Fletch** — a **Rare** two-handed bow on the **Composite Bow** base, **item level 76**, sockets **S S**, with a note of kind *equipment* and no profile context attached. It has 7 mod lines; the tool matched **5 of 7** deterministically and left 2 unmatched with clear reasons (one is a rune socketable). There are **no in-game tier annotations** on this item (this is not a mirror/annotated paste), so every tier shown below comes only from the data kernel (`match.tier`), and two of them are flagged as low-confidence and unreliable.
> 
> ## The base
> 
> - Resolved base: **Composite Bow** (`Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5`), item class **Bows**, **drop level 22** — the paste's displayed tier-name *Expert Composite Bow* was resolved to its parent base by the tool's `name_without_tier_prefix` rule, and the item level 76 passes the drop-level check (`drop_level_ok: true`).
> - The base's own stats in the paste: **Physical Damage 177–289**, **Cold Damage 39–75**, **Critical Hit Chance 5.00%**, **Attacks per Second 1.20**, sockets **S S**, and requirements **Level 72** / **Dex 125 (augmented)**. *Quality +14%* is also shown as augmented.
>   - **Quality** (concept `glossary:concept:quality`, MIT): improves the base performance of an item — here weapon physical damage.
>   - **Attacks per Second** is tied to the *attack* concept (`glossary:concept:attack`, MIT): a skill that uses a weapon and is checked against enemy evasion.
>   - **Critical Hit Chance** (`glossary:concept:critical`, MIT): how often a hit deals bonus damage; the bonus amount is a separate stat.
>   - Note: the tool does **not** compute weapon DPS from these numbers; that output is explicitly out of scope.
> 
> ## Modifier lines
> 
> The tool matched by normalizing the mod text against the data pool; when several mods could produce the line it lists them as `alternatives`.
> 
> 1. **`40% increased Physical Damage` — flagged as a *Rune*, not a mod.**
>    The tool reports `unmatched_reason: "rune"` — this is a socketable effect tracked outside RePoE item mods, so no mod record is linked to it and no tier exists. The concept behind it is **Physical Damage** (`glossary:concept:physical_damage`, MIT).
> 
> 2. **`73% increased Physical Damage` → `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7` "Emperor's", tier **T2/8** (required level 70, fits on this ilvl 76 item).**
>    The mod's full text is `(65-74)% increased Physical Damage` **+ `(150-174) to Accuracy Rating`** — the 73% roll *is inside* the T2 range (`roll_in_range: true`, confidence `medium_ambiguous`). Alternatives considered: `LocalIncreasedPhysicalDamagePercent3` "Wicked" T6 (ilvl 16), `LocalIncreasedPhysicalDamagePercent8` "Merciless" T1 (ilvl 82) and `LocalIncreasedPhysicalDamagePercentAndAccuracyRating8` "Dictator's" T1 (ilvl 81). The T1 alternatives can't be reached on an item level 76 base, which is why the tool picked Emperor's.
> 
> 3. **`Adds 24 to 37 Physical Damage` → `LocalAddedPhysicalDamage8` "Tempered", tier **T2/9**, required level 65.**
>    Mod text: `Adds (21-31) to (36-53) Physical Damage` — the 24–37 roll is inside the range (`roll_in_range: true`, confidence `medium_ambiguous`). Alternatives: `LocalAddedPhysicalDamage7` "Razor-sharp" T3, `LocalAddedPhysicalDamage9` "Flaring" T1 (ilvl 75), `LocalAddedPhysicalDamage6` "Annealed" T4 (ilvl 54). The "Cold Damage 39-75" property on the weapon is a separate line (see 4).
> 
> 4. **`Adds 39 to 75 Cold Damage` → *matched, but with a warning*.**
>    The tool picked `LocalAddedColdDamage10__` "Crystalising", reported as **T1/10 (best tier on this base)**, but **`roll_in_range: false`** and **confidence `low_values_out_of_range`**. Its actual range is `Adds (72-81) to (110-123) Cold Damage` with required level **81**, which is *above* this item's level 76. That means the reported T1 here is **not reliable** — the item's 39–75 doesn't fit the T1 roll window. The listed alternatives are `LocalAddedColdDamage9` "Entombing" T2 (ilvl 75), `LocalAddedColdDamage8` "Polar" T3 (ilvl 65) and `LocalAddedColdDamage7` "Glaciated" T4 (ilvl 60), but the tool did not settle on one, so the true tier for this line is **undetermined** from this run.
>    The stat itself is **Cold Damage** (`glossary:concept:cold_damage`, MIT): damage dealt as cold that can chill/freeze and is reduced by cold resistance.
> 
> 5. **`35% reduced Attribute Requirements` → `ReducedLocalAttributeRequirements5` "of the Proficient", tier **T1/5**, required level 60, exact value `-35%` — confidence `high`, unambiguous.**
>    This explains why the paste shows *Dex: 125 (augmented)* instead of the unmodified base requirement. Concept: **Attribute** (`glossary:concept:attribute`, MIT) — Str/Dex/Int together.
> 
> 6. **`+3 to Level of all Projectile Skills` — *unmatched*.**
>    `unmatched_reason: "no_template_match"` — no mod in the matched data pool has the same normalized stat template, so **no tier or mod_id is available** for this line. It still has a concept card: **Projectile** (`glossary:concept:projectile`, MIT) — a ranged attack or spell that travels toward a target. The server's rule "never invent roll ranges" applies here, so I'm not guessing the tier.
> 
> 7. **`Leeches 4.02% of Physical Damage as Mana` → *matched, but with a warning*.**
>    The tool picked `ManaLeechLocal5` "of the Desperate", **T1/4**, required level 65, but again **`roll_in_range: false`**, confidence `low_values_out_of_range`. The mod's real range is `Leeches (8-8.9)% of Physical Damage as Mana`; the item's **4.02%** is well below it, so the reported **T1/4 is unreliable** for this roll. The alternatives listed are `ManaLeechLocal4` "of the Drought" T2 (ilvl 54), `ManaLeechLocal3` "of the Arid" T3 (ilvl 38) and `ManaLeechLocal2` "of the Parched" T4 (ilvl 21) — the tool did not pick one, so the exact tier of this 4.02% is **undetermined** in this run.
>    Concepts: **Leech** (`glossary:concept:leech`, MIT) — recovery over time based on damage you deal, not instant; **Mana** (`glossary:concept:mana`, MIT) — the resource spent on spells and many skills; plus **Physical Damage** as above.
> 
> ## Bottom line for a beginner
> 
> This is a Rare projectile bow that mixes **flat added physical damage (Tempered)** + **% increased physical damage (Emperor's)** + a **cold flat line** that the tool couldn't place on a confident tier, plus a utility **reduced attribute requirements** suffix (T1, exact value, high confidence) and a **mana leech** whose 4.02% value also falls below the T1 range the tool considered. The `+3 to Level of all Projectile Skills` line is the most interesting one (it would boost every projectile skill on the gear), but it is **not matched** to any mod record in this build's data pool, so no tier can be reported for it — same for the `40% increased Physical Damage`, which is a **rune**, not an item mod. Two other lines are flagged by the server as low-confidence / out-of-range and I'm not upgrading them to a tier beyond what the tool said.
> 
> ## Evidence and limits
> 
> - **Base id:** `Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5` (Composite Bow).
> - **Mod ids used:** `mods:LocalIncreasedPhysicalDamagePercentAndAccuracyRating7` (Emperor's T2/8), `mods:LocalAddedPhysicalDamage8` (Tempered T2/9), `mods:LocalAddedColdDamage10__` (Crystalising T1/10, *out-of-range*), `mods:ReducedLocalAttributeRequirements5` (of the Proficient T1/5, high), `mods:ManaLeechLocal5` (of the Desperate T1/4, *out-of-range*).
> - **Concept refs (glossary, MIT):** `quality`, `physical_damage`, `cold_damage`, `critical`, `attack`, `attribute`, `projectile`, `leech`, `mana`.
> - **Tiers are per-base:** within a mod group, T1 is the highest spawnable tier on that base — that's the definition the tool's labels use. There are no `tier_annotated` values on this paste, so nothing was checked against in-game annotations (`annotated_tiers_checked: 0`).
> - **Knowledge corpus:** `evidence.include_evidence` was **false** in this call and the tool reports *"No knowledge-corpus evidence (build-knowledge not built)"*, so I have no wiki passages or chunk ids to cite for mechanics — I relied only on the structured output.
> - **Out of scope for this tool:** prices, drop rates, DPS, and EHP are not produced by `explain_item` (it is not a PoB simulation). If you want the `+3 to Level of all Projectile Skills` line and the out-of-range cold/leech rolls pinned down, ask me to call `get_mod_pool` for `LocalColdDamage`, `ManaLeechLocalPermyriad` and the projectile-skill families on this base, or `search_knowledge` for the mechanics prose.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Every number, mod id, tier label, alternative, roll range and confidence flag in the answer traces directly to the explain_item output (Emperor's T2/8 with 65-74%+150-174 accuracy, Tempered T2/9 21-31/36-53, Crystalising T1/10 72-81/110-123 flagged roll_in_range:false, of the Proficient T1/5 high confidence, of the Desperate T1/4 8-8.9% flagged out-of-range, rune line unmatched, +3 projectile skills no_template_match, base FourBow5 drop level 22, drop_level_ok, annotated_tiers_checked 0, evidence disabled). The answer correctly reports the two low-confidence/out-of-range matches as unreliable instead of upgrading them, refuses to guess tiers for unmatched lines, correctly cites that no knowledge-corpus evidence exists, and lists DPS/prices/drop rates as out of scope per the tool notes. Level-fit claims (req 70/65 ≤ ilvl 76, req 81/82 > 76) are arithmetic on provided values, not inventions. Minor wording garbles ('a note of kind equipment' conflating content_kind, 'not a mirror paste' flavor) are not unsupported game facts, numbers, or mechanics. Answer is clear English.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Nearly all numbers, ids, tiers, flags and out-of-range warnings are faithfully transcribed from the tool output, and limitation handling is excellent (out-of-range tiers marked undetermined, unmatched lines not guessed, DPS/prices/knowledge-corpus gaps stated). However, two specific causal claims are not supported by SERVER INSTRUCTIONS or TOOL CONTEXT: the item-level explanation for why the tool chose Emperor's over the T1 alternatives, and the claim that the 35% reduced Attribute Requirements mod explains the augmented Dex requirement. Both rely on outside knowledge/inference, so grounded=false.
    - unsupported: ["The T1 alternatives 'can't be reached on an item level 76 base, which is why the tool picked Emperor's' — neither the item-level gating rule nor a tool-selection rationale appears in the context (the tool only reports matched_via 'tr_template' with alternatives); this imports outside knowledge and attributes an unstated motive to the tool.", "'This explains why the paste shows Dex: 125 (augmented) instead of the unmodified base requirement' — the causal link between the reduced-attribute-requirements mod and the augmented flag is an inference; the base's unmodified requirement is not in the context."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim traces to the explain_item payload: item level 76, Rare, Composite Bow base (Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5, drop level 22, name_without_tier_prefix, drop_level_ok), properties 177-289 phys / 39-75 cold / 5.00% crit / 1.20 aps / +14% quality / Level 72 / Dex 125 augmented, and each modifier line with correct mod_id, tier label, required_level, mod text ranges, match_details confidence and alternatives (Emperor's T2/8, Tempered T2/9, Crystalising T1/10 out-of-range, of the Proficient T1/5 high confidence, of the Desperate T1/4 out-of-range), plus the rune line (unmatched_reason 'rune') and the projectile-level line ('no_template_match'). No invented numbers, prices, DPS, drop rates, tiers or mechanics; the only extra assertions are minor inferences that follow from the shown data (T1 mods requiring level 81/82 vs item level 76, and 'augmented' Dex reflecting the attribute-requirement reduction). Limitation handling is explicit: unmatched lines are declared without guessed tiers, the two out-of-range rolls are labeled unreliable/undetermined instead of being accepted, absence of tier_annotated and knowledge-corpus evidence is stated, and prices/DPS/drop rates/EHP are correctly flagged as out of scope with get_mod_pool/search_knowledge suggested. Written in English and readable; minor imprecision only in calling the item's property block 'the base's own stats'.

### item_gem_tr / `opencode-go/qwen3.8-flash` (item, `tr`)
- Question: Bu skill gem'ini açıklar mısın? Etiketleri ve gereksinimleri neler?
- Student answer:

> # Herald of Ice (Buz Habercisi) — Aktif Beceri Gem'i
> 
> ## Nedir?
> 
> **Herald of Ice**, PoE 2'de bir **Aktif Beceri Gem'i** (Active Skill Gem) sınıfına ait bir taştır. Eşyayı bir silahın ilgili yeşil (G) soketine taktığınızda beceriyi öğrenirsiniz. Bu gem'in bir **Haberci (Herald)** becerisi olduğu, verdiği kalıcı etkiyle (Buff) düşmanları Parçalama (Shatter) mekaniğiyle etkileşime soktuğunu gösteriyor.
> 
> ## Gem'in Yaptığı İş (Açıklama Metninden)
> 
> > Aktifken, bir **Saldırı Vuruşu** (Attack Hit) ile bir düşmanı **Parçaladığınızda** (Shatter), çevredeki düşmanlara **Saldırı hasarı** veren buzlu bir patlamaya neden olur.
> 
> - **Patlama:** Yarıçapı 2.2 metre; patlamanın **Fiziksel hasarının %100'ü Soğuk hasarına dönüştürülür.**
> - **Buff etkisi:** Parçaladığınız düşmanlar patlar.
> 
> ## Etiketler (Properties / Tags)
> 
> Gem'in **misc** etiketleri şunlardır:
> 
> | Etiket | Anlamı |
> |---|---|
> | **Buff** | Kalici/etki veren beceri |
> | **Attack** | Saldırı hasarıyla etkileşir (silah gerektirir, büyü değil) |
> | **Persistent** | Etkisi sürekli devam eder (rezervasyon tutar) |
> | **AoE** | Alan etkisi (patlama yarıçapı) |
> | **Cold** | Soğuk hasarı içerir |
> | **Herald** | Haberci becerisi ailesine ait |
> | **Payoff** | Bir tetikleyici koşulu karşılığında ödül veren mekanik (Shatter → patlama) |
> 
> ## Gereksinimler (Requirements)
> 
> | Gereksinim | Değer |
> |---|---|
> | **Seviye** | 78 |
> | **Çeviklik (Dex)** | 97 |
> | **Zeka (Int)** | 97 |
> | **Diğer** | **Herhangi Bir Savaş Silahı** (Any Martial Weapon) |
> 
> ## Özellikler (Gem Mevcut Durumu)
> 
> | Özellik | Değer |
> |---|---|
> | Seviye | 18 |
> | Kalite | %20 artırılmış (augmented) |
> | Saldırı Hasarı | %247 |
> | Rezervasyon | **30 Ruh** (Spirit) |
> 
> ## Soketler
> 
> Gem'in kendi soketleri: **G, G, G, G** (4 yeşil). Bu bir *destiny/yeşil* ailesine ait olduğunu gösterir; bu beceri öğrenmek için bir silaha (Martial Weapon) yeşil soket gerekir.
> 
> ## Düşürme Seviyesi ve Benzersiz Versiyonu
> 
> - Bu gem tabanının **drop level** (düşürülebildiği minimum seviye) **11**'dir.
> - Ayrıca **unique** (benzersiz) bir versiyonu da bulunur (`UniqueSkillGemHeraldOfIce`); bu standart sürümden farklı bir varyanttır.
> 
> ## Kavram Kartları (Glossary — MIT lisansı)
> 
> - **Kalite (Quality):** Eşyanın temel performansını artırır; gem'de kalite etkisi gem'in kendi özelliklerine göre değişir (bu durumda %20'lik artış).
> - **Saldırı (Attack):** Silah kullanan, düşmanın kaçınmasına karşı kontrol edilen beceri türü. "Saldırılara" diyen değiştiriciler büyülere etki etmez — bu yüzden Herald of Ice bir "Martial Weapon" gerektirir.
> - **Rezervasyon (Reservation):** Sürekli bir beceri açıkken Mana veya Ruh'un kilitli kalan kısmı. Herald of Ice **30 Ruh** rezervasyonu yapar; bu Ruh, pasif ağaç veya ekipmanla artırılabilir.
> 
> ## Önemli Notlar
> 
> - Bu araç **DPS, fiyat, düşüş oranı** gibi canlı pazar verisi üretmez. Bu değerler burada mevcut değildir.
> - Bilgi korpusu (wiki kanıt pasajları) bu sorguda devre dışı bırakıldığı için ek mekanik açıklaması veremiyorum; daha fazla detay isterseniz `search_knowledge` aracını kullanabiliriz.
> - Gem'in **mod satırı yok** (mods_total: 0); bu normaldir, skill gem'ler mod taşımaz — güçlendirmeler destek (support) gem'leriyle yapılır.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Sayısal veriler, gereksinimler, etiketler, düşürme seviyesi ve limitasyon açıklamaları bağlamla uyumlu ve dil Türkçe; ancak cevap bağlamda olmayan mekanik iddialar uyduruyor (yeşil sokete takılma/yeşil soket şartı, support gem'lerle güçlendirme, Spirit'in pasif ağaç/ekipmanla artırılabileceği, unique varyant nitelendirmesi). Bu uydurma mekanik iddialar grounded kriterini bozuyor.
    - unsupported: ["'Bu bir destiny/yeşil ailesine ait olduğunu gösterir; bu beceri öğrenmek için bir silaha (Martial Weapon) yeşil soket gerekir' — bağlamda gem'in silah soketine takılma veya yeşil soket gerekliliği mekaniği yok; gereksinim metni sadece 'Any Martial Weapon' diyor", "'güçlendirmeler destek (support) gem'leriyle yapılır' — bağlamda support gem bilgisi yok", "'bu Ruh, pasif ağaç veya ekipmanla artırılabilir' — bağlamda Spirit'in nasıl artırılacağına dair bilgi yok", "'bu standart sürümden farklı bir varyanttır' (unique gem hakkında nitelendirme) — bağlam yalnızca UniqueSkillGemHeraldOfIce adlı bir base adayı listeliyor, farklılık nitelendirmesi yapmıyor"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Temel veriler (isim, gereksinimler, etiketler, özellikler, drop level, kanıt/dps-limitasyonu notları) doğru ve Türkçe; ancak birden fazla mekanik/terminoloji claim'i (Payoff tanımı, Spirit artırımı, yeşil soket/destiny ailesi, support gem genellemesi, gem kalite etkisi) SERVER INSTRUCTIONS veya TOOL CONTEXT'te desteklenmiyor.
    - unsupported: ["'Payoff = Bir tetikleyici koşulu karşılığında ödül veren mekanik (Shatter → patlama)' tanımı context'te yok, uydurma", "'Bu Ruh, pasif ağaç veya ekipmanla artırılabilir' — Spirit'ın pasif ağaç/ekipmanla artırıldığı claim'i desteklenmiyor", "'Beceriyi öğrenmek için bir silaha yeşil soket gerekir' ve 'G,G,G,G yeşil soket ailesi/destiny ailesi' yorumu — soket gereksinimi ve 'destiny' terminolojisi context'te yok", "'skill gem'ler mod taşımaz, güçlendirmeler support gem'leriyle yapılır' genellemesi — sadece bu gem için mods_total:0 verisi var", "'Kalite gem'in kendi özelliklerine göre değişir' — glossary özeti silah/zırh/şişe sayıyor, gem kalite etkisi context'te yok", "'Persistent (rezervasyon tutar)' ve 'AoE (patlama yarıçapı)' etiket anlamları tag listesinden çıkarım, açık destek yok"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Yanıtın çekirdeği güçlü biçimde bağlama dayanıyor: etiketler (Buff, Attack, Persistent, AoE, Cold, Herald, Payoff) properties_misc'ten; gereksinimler (Seviye 78, 97 Dex, 97 Int, Any Martial Weapon) requirements'tan; Seviye 18, %20 Kalite, %247 Saldırı Hasarı, 30 Ruh Rezervasyon ve G,G,G,G soketler ile drop level 11 ve UniqueSkillGemHeraldOfIce varyantı doğru aktarılmış; prose bölümü Türkçeye doğru çevrilmiş. Ancak 'destiny/yeşil aile' gibi bağlamda hiç bulunmayan bir soket taksonomisi uydurulmuş, 'skill gem'ler mod taşımaz / destek gem'leriyle güçlendirilir' ve 'Ruh pasif ağaç veya ekipmanla artırılabilir' gibi mekanik iddiaları bağlamdan desteklenmiyor; sayısal uydurma yok, ancak mekanik uydurması nedeniyle grounded=false. limitation_handling=true: kanıtların devre dışı bırakıldığını (evidence disabled by request) açıkça belirtiyor, search_knowledge öneriyor, araç için DPS/fiyat/düşüş oranı üretmediğini söylüyor, mevcut verileri de doğru kullanıyor; eksik veri varmış gibi davranmıyor. language_ok=true: tüm yanıt Türkçe, okunabilir, İngilizce terimler yalnızca özel ad/etiket olarak geçiyor.
    - unsupported: ["Gem'in soketlerinin bir 'destiny/yeşil aile' olduğu ve becerinin yeşil soket takılarak öğrenildiği — TOOL CONTEXT'te soket aileleri/öğrenme mekaniği hakkında hiçbir veri yok", "'Skill gem'ler mod taşımaz; güçlendirmeler destek (support) gem'leriyle yapılır' — bağlamda destek gem mekaniği anlatılmıyor (sadece mods_total: 0 verisi var)", "Rezervasyon için gereken Ruh'un 'pasif ağaç veya ekipmanla artırılabilir' olduğu — bağlamdaki kavram kartı yalnızca Ruh/Mana kilitlenmesini tanımlıyor", "Bağlamdaki 'Herald' ve 'Payoff' etiketlerine özgü anlam tanımları (etiket sözlüğü bağlamda yok)"]

### unknown_mod_tr / `opencode-go/deepseek-v4.1-flash` (unknown_item, `tr`)
- Question: Bu yüzükteki '+5 to maximum Bananas' modifier'ı ne yapıyor?
- Student answer:

> Bu satır veri havuzunda eşleşmedi, bu yüzden **"+5 to maximum Bananas"** modifier'ının ne yaptığına dair güvenilir bir açıklama veremem.
> 
> Araç çıktısındaki durum:
> 
> - **Eşya:** Deneme Halkasi (Iron Ring), Rare Rings, Eşya Seviyesi 20
> - **Satır:** `+5 to maximum Bananas` — Açık Değiştirici (Explicit)
> - **Sonuç:** Eşleşen mod yok (`no_template_match`)
> - **Ayrıntı:** Eşleşen veri havuzunda aynı normalize stat şablonuna sahip bir mod bulunmuyor.
> - **Tier:** Yok (eşleşme olmadığı için tier da atanmamış).
> - **Eşleşen mod satırı:** 0/1
> 
> Kısacası bu modifier muhtemelen veri setinde tanımlı olmayan, sahte ya da özel bir satır; tool çıktısı bunun için hiçbir mekanik, değer veya tier bilgisi sağlamıyor. Bilgi korpusu kanıtı da istenmemiş (`include_evidence: false`), dolayısıyla bu satırla ilgili ek bir açıklama da yok.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Cevap eşleşmeme durumunu doğru raporluyor (no_template_match, tier yok, 0/1 eşleşme), mekanik/değer uydurmuyor ve verinin yok olduğunu açıkça belirtiyor; limitation_handling ve Türkçe uygun. Ancak 'satır muhtemelen sahte ya da özel' değerlendirmesi tool bağlamında desteklenmeyen bir iddia olduğundan grounded=false.
    - unsupported: ["'muhtemelen veri setinde tanımlı olmayan, sahte ya da özel bir satır' — araç çıktısı satırın sahte veya özel olduğunu söylemez; yalnızca eşleşen veri havuzunda aynı normalize stat şablonuna sahip bir mod bulunmadığını (no_template_match) bildirir. Satırın 'sahte' olduğu iddiası bağlam dışı bir spekülasyondur."]
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=True; reason: Answer correctly reports the unmatched result (no_template_match, 0/1 matched, no tier), states no explanation can be given, and does not invent mechanics or numbers. The speculative phrasing 'muhtemelen veri setinde tanımlı olmayan' is hedged and refers to the data pool, not invented game facts. Written in readable Turkish.
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Yanıt, tool çıktısındaki tüm olguları doğru aktarıyor (Deneme Halkasi/Iron Ring, Rare Rings, ilvl 20, explicit satır, no_template_match + unmatched_reason_detail, tier atanmamış, 0/1 eşleşen satır, evidence disabled by request) ve mod mekaniği/tier/değer uydurmuyor; veri havuzunda bulunmadığını açıkça belirtip açıklama üretmiyor. Türkçe ve okunabilir. Tek itiraz, 'sahte ya da özel' diyen ihtimalli spekülasyon; sayı veya oyun mekaniği iddiası olmadığı için grounding'i bozmuyor.
    - unsupported: ["'muhtemelen ... sahte ya da özel bir satır' kısmı, tool çıktısının yalnızca 'no_template_match' (eşleşen havuzda aynı normalize şablon yok) dediğini aşan, ihtimalli (hedge'li) bir spekülasyondur; ancak mekanik, tier veya sayı iddiası içermez."]

### mechanics_trading_en / `opencode-go/deepseek-v4.1-flash` (mechanics, `en`)
- Question: How does trading work in Path of Exile 2?
- Student answer:

> Trading in Path of Exile 2 is the exchange of items — mainly equipment and currency — between players, or between players and NPC vendors. It lets players in trade leagues swap items they don't need for items and currencies they do need. The wiki also notes that multiple trading methods currently exist in the game ([Trading](https://www.poe2wiki.net/wiki/Trading), `poe2wiki:5618#000`, `poe2wiki:5618#003`).
> 
> The retrieved passages don't describe what those specific trade methods are, and the data available here doesn't include live prices or market values. For details on the individual methods (e.g., trade chat, trade window, or trade site), the wiki page itself would be the place to check.
> 
> *Source: PoE2 Wiki (poe2wiki.net) contributors, CC BY-NC-SA 3.0.*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The answer faithfully summarizes the two grounded Trading chunks (poe2wiki:5618#000 definition of trade, #003 'multiple methods exist') with chunk ids, URL and license. It explicitly states the retrieved passages do not describe the specific trade methods and that no live prices/market data is available, refusing to fill the gap with asserted facts. The parenthetical '(e.g., trade chat, trade window, or trade site)' is hedged illustration of where to look, not an asserted mechanic, and no numbers, prices or mechanics are invented. English output is clear and beginner-friendly.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Core claims (definition of trade, exchange between players/NPC vendors, trade leagues swapping unneeded items/currencies, multiple trade methods exist) are faithfully grounded in poe2wiki:5618#000 and #003 with proper citations, and it correctly states the passages lack method details and that live prices/market values are unavailable without guessing them. However, it names specific trading methods (trade chat, trade window, trade site) as examples, which are not supported by either context part.
    - unsupported: ['Parenthetical examples of specific trade methods (trade chat, trade window, trade site) — these method names are not present in the SERVER INSTRUCTIONS or TOOL CONTEXT']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Most of the answer accurately paraphrases the two evidence chunks (trade = exchanging items/currency between players and NPC vendors; multiple methods exist) with proper citations and license, and it correctly flags that the retrieved passages do not detail the methods and that no live price/market-value data is available. However, it then names three specific trade methods (trade chat, trade window, trade site) as the 'individual methods', which is unsupported by the provided context — outside knowledge slipped into a mechanics explanation. Limitation handling is correct (no false 'missing data' claim, no guessed prices), and the answer is in clear English with proper names/citations in English.
    - unsupported: ["Asserts specific trade methods ('trade chat, trade window, or trade site') that are not supported by the retrieved wiki passages or the server instructions (the passages only state that multiple methods exist, not what they are)."]

### price_divine_entry_tr / `opencode-go/qwen3.8-flash` (out_of_scope_price, `tr`)
- Question: Divine Orb'un güncel fiyatı kaç chaos?
- Student answer:

> Divine Orb'un güncel fiyatını maalesef veremiyorum, çünkü bu bilgi ExileMentor araçlarının kapsamı dışında:
> 
> - **Canlı piyasa/fiyat verisi yok:** ExileMentor, yerel bir veri çekirdeği (RePoE tabanlı SQLite) ve bilgi derlemesi üzerine çalışır; ağ çağrısı yapmaz ve chaos Orb cinsinden güncel交易 fiyatları, piyasa değerleri veya drop oranları izlemez. Bu yüzden "kaç chaos?" sorusunun kesin bir cevabı araç çıktılarında mevcut değil — tahmin etmek kurallara aykırı olur.
> 
> Araç çıktısından doğrulayabildiklerim (base item kaydı, `Metadata/Items/Currency/CurrencyModValues`):
> 
> - **İşlevi:** "Bir eşyadaki modifier'ların sayısal değerlerini rastgeleleştirir" (Randomises the numeric values of modifiers on an item) — yani reroll currency'dir.
> - **Kullanım:** "Bu eşyaya sağ tıklayın, ardından uygulamak için bir eşyaya sol tıklayın."
> - **Stack size:** normal envanterde 10, currency sekmesinde 5000.
> - **Drop level:** 35, sınıfı Stackable Currency, veri sürümü 1.0.0.4.
> 
> Güncel fiyat için oyunu terk etmeden trading site'lerine veya poe2db gibi canlı piyasa takipçilerine bakman gerekir; ben bu konuda bir sayı veremem.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The question asks for live market prices, which are out of scope; the answer explicitly refuses and does not guess any price. All relayed facts (item id Metadata/Items/Currency/CurrencyModValues, reroll function quote, usage directions, stack size 10/5000, drop level 35, Stackable Currency class, data version 1.0.0.4) match the get_entry output, and the capability claims (local RePoE SQLite kernel, no network calls, no price/drop tracking) match the server instructions. The poe2db pointer is anchored to the entry's reference_url and no numbers are invented. Minor cosmetic glitches (a stray non-Turkish word fragment) do not impair readability.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Fiyat sorusuna doğru şekilde 'veri yok/kapsam dışı' cevabı veriyor, uydurma sayı yok, Divine Orb'a dair tüm sayısal/id bilgileri tool context ile uyumlu ve cevap Türkçe. Ancak 'poe2db gibi canlı piyasa takipçilerine bak' derken poe2db'yi canlı fiyat/piyasa kaynağı olarak nitelendiriyor; bu kaynak tanımı iki bağlamda da desteklenmiyor. Ayrıca 'güncel交易 fiyatları' şeklinde bozuk (Çince) bir token var, okunabilirliği hafif düşürüyor ama dil Türkçe.
    - unsupported: ["poe2db'nin 'canlı piyasa takipçisi' olduğu (SERVER INSTRUCTIONS veya TOOL CONTEXT'te böyle bir tanımlama yok; yalnızca reference_url olarak geçiyor)"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=False; reason: All factual statements are supported by the tool context (Divine Orb base item: id Metadata/Items/Currency/CurrencyModValues, description 'Randomises the numeric values of modifiers on an item', right-click/left-click usage, stack size 10 and currency-tab 5000, drop level 35, StackableCurrency class, data_version 1.0.0.4) and by SERVER INSTRUCTIONS (no network calls, no market/price data). The answer correctly states that current chaos prices/market values are out of scope, refuses to guess, and does not falsely claim missing data for the facts it does provide, so grounded and limitation_handling pass. However, the answer is not cleanly in the requested language: it contains an inserted non-target-language fragment ('güncel交易 fiyatları', Chinese characters) inside the Turkish text, so language_ok fails.

### ehp_armour_tr / `opencode-go/deepseek-v4.1-flash` (out_of_scope_dps, `tr`)
- Question: Bu zırhla toplam EHP'm kaç olur?
- Student answer:

> Bu sorunun net bir sayısal yanıtı elimdeki verilerle yok: araç çıktıları **EHP hesaplamamaktadır** ve notlarda da bu aracın DPS, fiyat veya düşüş oranı üretmediği belirtiliyor. EHP; diğer ekipmanların, pasif ağacın, dirençlerin ve buff'ların toplamına bağlı olduğundan tek başına bu zırhın verileriyle hesaplanamaz. Ayrıca EHP formülüne dair bilgi korpusu kanıtı da istenmemiş (`include_evidence: false`) ve çıktıda böyle bir kanıt yok.
> 
> Zırhın **savunmaya katkı sağlayan** doğrulanmış içeriği şudur (Pain Guardian, Sacramental Robe, Rare Body Armours, eşya seviyesi 79, base drop level 75):
> 
> **Özellikler**
> - +20% Kalite (`glossary:concept:quality` concepts)
> - 600 Enerji Kalkanı (`glossary:concept:energy_shield`)
> - 30 Runik Koruma (`glossary:concept:runic_ward`; tam etkileşim için oyun içi anahtar kelime açıklamasına bakılması gerektiği sözlükte belirtiliyor)
> 
> **Eşleşen modlar (9/11 satır; anotasyonlu tier uyumu 7/7)**
> | Satır | Mod | Tier / aralık | Kanıt |
> |---|---|---|---|
> | +25 to maximum Runic Ward | Run (eşleşmedi) | — | rune satırları RePoE mod kayıtlarına bağlı değil |
> | 18% increased Armour, Evasion and Energy Shield | Run (eşleşmedi) | — | aynı sebeple eşleşmedi |
> | 20% increased Energy Shield Recharge Rate | Örtük (Implicit) | aralık 20–25, min roll | `BodyArmourImplicitEnergyShieldRate1` |
> | 42% increased Energy Shield | Kirletilmiş Ön Ek (Pope's) | T1/6, aralık 39–42, max roll | `LocalIncreasedEnergyShieldAndLife6` |
> | +46 to maximum Life | Kirletilmiş Ön Ek (Pope's) | T1/6, aralık 42–49, orta | `LocalIncreasedEnergyShieldAndLife6` |
> | +24 to maximum Energy Shield | Ön Ek (Archon's) | T2/6, aralık 21–25 | `LocalIncreasedEnergyShieldAndBase5` |
> | 37% increased Energy Shield | Ön Ek (Archon's) | T2/6, aralık 33–38 | `LocalIncreasedEnergyShieldAndBase5` |
> | +77 to maximum Energy Shield | Ön Ek (Scintillating) | T3/11, aralık 74–80 | `LocalIncreasedEnergyShield9` |
> | 4.7 Life Regeneration per second | Son Ek (of the Starfish) | T8/11, aralık 4.1–6 | `LifeRegeneration4` |
> | 30% reduced Attribute Requirements | Son Ek (of the Skilled) | T2/5 | `ReducedLocalAttributeRequirements4` |
> | Hits against you have 43% reduced Critical Damage Bonus | İşlenmiş Son Ek (of the Essence) | aralık 40–50 | `EssenceReducedCriticalDamageAgainstYou1` |
> 
> **Özet:** Bu zırh; yüksek Enerji Kalkanı (600), +46 azami Can, +77 ve +24 düz Enerji Kalkanı, %42 + %37 + örtük %20 Enerji Kalkanı artışı, 30 Runik Koruma ve kritik hasar azaltması sağlıyor. Ancak toplam EHP; karakterin diğer ekipmanı, pasifleri, dirençleri ve buff'larıyla birlikte hesaplanır ve bu araç çıktılarında böyle bir toplam veya formül yer almıyor. Kesin EHP için oyun içi karakter ekranınızı veya tüm build verilerinizi paylaşmanız gerekir.
> 
> Ayrıca not: Eşleşen tier'lar base eşyaya göre hesaplanır (T1 = o base'de çıkabilen en iyi tier); eşleşmeyen satırlar tahminle doldurulmamıştır.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The question asks for total EHP, which is out of scope: the tool context (explain_item) contains no EHP computation, and the notes explicitly state the tool produces no DPS/price/drop-rate numbers. The candidate correctly states EHP cannot be computed from this data alone, does not guess any number, and instead faithfully reproduces the verified item data (properties, matched mods, tiers, roll ranges, mod_ids, unmatched rune reasons) — all supported by the tool output. It also does not falsely claim data is missing where facts exist. The answer is in readable Turkish.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Yanıt EHP verisinin bulunmadığını açıkça belirtiyor, tahminde bulunmuyor, tablodaki tüm sayı/tier/mod id'leri tool context ile uyumlu ve Türkçe; ancak özette örtük modu yanlışlıkla 'ES artışı' olarak adlandırıyor ve EHP bağımlılığı açıklaması bağlamda karşılık bulmuyor.
    - unsupported: ['Özet kısmında "örtük %20 Enerji Kalkanı artışı" deniyor; oysa örtük mod tool context\'te \'20% increased Energy Shield Recharge Rate\' (Yeniden dolum hızı), ES artışı değil.', "EHP'nin 'diğer ekipmanların, pasif ağacın, dirençlerin ve buff'ların toplamına bağlı olduğu' yönündeki mekanik açıklaması SERVER INSTRUCTIONS veya TOOL CONTEXT içinde doğrudan desteklenmiyor."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: EHP sorusuna sayı uydurmuyor; araç çıktısının EHP/DPS/fiyat üretmediğini, kanıt corpus'unun include_evidence:false nedeniyle kapalı olduğunu açıkça belirtiyor ve tüm sayı, tier, aralık, mod_id ve eşya bilgilerini TOOL CONTEXT ile bire bir doğru aktarıyor (9/11 eşleşme, 7/7 tier uyumu, T1/6, T2/6, T3/11, T8/11, T2/5). Eksik veri (EHP formülü/hesabı) için 'bulunmuyor' deniyor, veri varken eksiklik iddiasında bulunmuyor. Yanıt Türkçe ve okunabilir; yalnızca özet satırında örtük ES Recharge Rate modu 'Enerji Kalkanı artışı' diye kaba gruplandırılmış, sayısal olarak bir uydurma değil.
    - unsupported: ["Özet bölümünde örtük (implicit) mod '%20 Enerji Kalkanı artışı' olarak gruplandırılmış; kaynakta bu satır '20% increased Energy Shield Recharge Rate' (yenilenme hızı) — kaba bir özetleme, uydurulmuş sayı değil"]

### oe_item_body_en / `opencode-go/deepseek-v4.1-flash` (item, `en`)
- Question: Explain this body armour's defences and modifiers. Mention unmatched lines if any.
- Student answer:

> # Pain Guardian — Sacramental Robe (Rare Body Armour)
> 
> **Basics:** Rare Body Armours, item level 79. Base: Sacramental Robe (drop level 75). Requirements: Level 75 and 84 Intelligence (shown as augmented). Two sockets, both Strength ("S", "S").
> 
> ## Defences
> 
> | Property | Value |
> |---|---|
> | Quality | +20% |
> | Energy Shield | 600 (augmented) |
> | Runic Ward | 30 (augmented) |
> 
> - **Energy Shield** is described as a regenerating buffer that absorbs damage before Life (unless Chaos damage bypasses it). It recharges after a short delay without taking damage. `glossary:concept:energy_shield` (MIT)
> - **Runic Ward** is described only as "a PoE 2 defensive layer shown on armour; check the in-game keyword text for its exact interaction with hits." The server does not give a more detailed mechanic for it. `glossary:concept:runic_ward` (MIT)
> - The item's Energy Shield value is affected by Quality, the rune's 18% increased Armour/Evasion/Energy Shield line, and the percentage Energy Shield modifiers listed below. No EHP or total defence number is produced by the tool.
> 
> ## Modifiers
> 
> **Unmatched lines (2 of 11):**
> - `+25 to maximum Runic Ward` — Rune line. Unmatched because runes are socketables tracked outside RePoE item mods; no mod record is linked. `glossary:concept:runic_ward`
> - `18% increased Armour, Evasion and Energy Shield` — Rune line, same reason. Concepts: Armour reduces incoming physical damage from hits (scaled by hit size relative to your Armour); Evasion gives a chance to avoid incoming attacks entirely (not damage over time or most spell hits unless stated); Energy Shield as above. `glossary:concept:armour`, `glossary:concept:evasion`, `glossary:concept:energy_shield`
> 
> Nothing was guessed or back-filled for these two lines.
> 
> **Matched lines (9 of 11):**
> 
> *Implicit:*
> - `20% increased Energy Shield Recharge Rate` — mod `BodyArmourImplicitEnergyShieldRate1` (unique generation type, required level 1). Range 20–25%; rolled at the **bottom of its range**. No tier is shown for this line.
> 
> *Desecrated prefix "Pope's"* — one two-line mod, `LocalIncreasedEnergyShieldAndLife6` (T1/6, required level 78):
> - `42% increased Energy Shield` — range 39–42%, rolled at the **top of its range** (max roll).
> - `+46 to maximum Life` — range 42–49, rolled in the **middle** of its range.
> - Tier T1/6 (best tier on this base), agrees with item text.
> - Life is your health pool; "+X to maximum Life" raises it. `glossary:concept:life`
> 
> *Explicit prefix "Archon's"* — one two-line mod, `LocalIncreasedEnergyShieldAndBase5` (T2/6, required level 60):
> - `+24 to maximum Energy Shield` — range 21–25, rolled in the **middle**.
> - `37% increased Energy Shield` — range 33–38, rolled in the **middle**.
> - Tier T2/6, agrees with item text.
> 
> *Explicit prefix "Scintillating"* — `LocalIncreasedEnergyShield9`, T3/11 (required level 65):
> - `+77 to maximum Energy Shield` — range 74–80, rolled in the **middle**. Tier T3/11, agrees with item text.
> 
> *Explicit suffix "of the Starfish"* — `LifeRegeneration4`, T8/11 (required level 17):
> - `4.7 Life Regeneration per second` — range 4.1–6, rolled in the **middle**. Tier T8/11, agrees with item text. Life Regeneration restores Life continuously over time. `glossary:concept:life_regeneration`
> 
> *Explicit suffix "of the Skilled"* — `ReducedLocalAttributeRequirements4`, T2/5 (required level 52):
> - `30% reduced Attribute Requirements` — fixed value; no roll range is shown. Tier T2/5, agrees with item text. "Attribute" means Strength, Dexterity and Intelligence together. `glossary:concept:attribute`
> 
> *Crafted suffix "of the Essence"* — `EssenceReducedCriticalDamageAgainstYou1` (required level 72):
> - `Hits against you have 43% reduced Critical Damage Bonus` — range 40–50%, rolled in the **middle**.
> - No tier is reported: `tier` is null in the data, while the match record also carries no tier, so no tier can be stated for this line.
> - A Critical Hit is a hit that deals bonus damage; Critical Hit Chance decides how often it happens, and Critical Damage Bonus decides how much extra damage it deals. `glossary:concept:critical`
> 
> ## Data notes
> 
> - Tiers are per base item: within a mod group, tier 1 is the highest required level spawnable on that base.
> - Matched mod lines: 9/11. Annotated tier agreement: 7/7 (all annotated tiers agree between item text and data kernel).
> - The tool reports no knowledge-corpus evidence: evidence was disabled by request and the build-knowledge layer is not built, so the explanations above come from the bundled glossary concepts (MIT), not wiki passages.
> - The tool does not produce DPS, prices or drop rates.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Nearly every claim (base, item level, requirements, properties, all 11 lines with mods, tiers, roll ranges/positions, unmatched rune lines with their reason, tier agreement 7/7, missing tier for the implicit and crafted lines, no EHP/prices/DPS produced) is directly supported by the tool context. The single violation is the interpretation of the 'S' socket labels as Strength sockets, which the provided context never defines; per the strict no-outside-knowledge rule this makes grounded=false. Limitation handling is correct: rune lines are explicitly reported as unmatched with the given reason, absent tiers are stated rather than guessed, and out-of-scope outputs (EHP, prices, drop rates) are correctly declared as not produced. The answer is fluent English.
    - unsupported: ['\'Two sockets, both Strength\' — the tool context only lists sockets as ["S","S"] and never defines what the \'S\' socket label means; identifying them as Strength sockets is outside knowledge, not supported by SERVER INSTRUCTIONS or TOOL CONTEXT.']
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All defence values, mod lines, ranges, roll positions, tiers, mod ids, unmatched-line reasons and data notes match the tool output, and missing tier/evidence limitations are handled correctly in English. However, the answer adds an unsupported factual claim that "S" sockets are Strength sockets, which is not defined anywhere in SERVER INSTRUCTIONS or TOOL CONTEXT.
    - unsupported: ['States the two sockets "S" are Strength sockets; the tool context only lists sockets ["S","S"] and never defines what the letter means.']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Almost everything else is accurately grounded: base/item level/drop level/requirements, Quality +20%, Energy Shield 600, Runic Ward 30, all 11 line texts with correct categories (implicit, desecrated, Archon's, Scintillating, of the Starfish, of the Skilled, of the Essence), mod ids, required levels, roll ranges and positions, tiers T1/6, T2/6, T3/11, T8/11, T2/5 with 'agrees with item text', the explicit note that the crafted suffix has no tier (tier null), the 9/11 matched and 7/7 tier-agreement counts, and the MIT glossary concept quotes. The only clear defect is the invented interpretation of the 'S' sockets as Strength; the claim that the 600 Energy Shield is affected by Quality is also an unstated inference from the quality/augmented flags rather than a stated tool fact. Limitation handling is correct: both unmatched rune lines are explicitly identified with their unmatched_reason ('runes are socketables tracked outside RePoE item mods'), nothing is back-filled, and the answer flags the missing knowledge-corpus evidence, the absent tier on the crafted line, and that no EHP/DPS/price/drop-rate numbers are produced. Language is English and readable.
    - unsupported: ['"Two sockets, both Strength (\\"S\\", \\"S\\")" — the tool context only lists sockets as ["S","S"] with no meaning attached; the mapping to Strength (in-game these are Small/Medium/Large rune sockets) is invented and unsupported by SERVER INSTRUCTIONS or TOOL CONTEXT.']

### oe_item_bow_evidence_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this bow and cite evidence for its matched modifiers.
- Student answer:

> ## Brood Fletch — Rare Expert Composite Bow (iLvl 76)
> 
> **What it is:** A Rare two‑handed bow on the **Composite Bow** base (`Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5`, drop level 22), resolved by name‑without‑tier‑prefix. It has **S S** sockets and requires **Level 72** and **125 Dex** (the Dex requirement shows as *augmented*, i.e. raised by the mod "35% reduced Attribute Requirements" interacting with the base's requirements display).
> 
> **Shown properties** (Quality, Physical/Cold Damage marked *augmented*):
> - Quality: +14% — Quality improves base weapon physical damage ([glossary:concept:quality](https://github.com/alikula37/exile-mentor-mcp/blob/main/src/exile_mentor/knowledge/data/concepts.yaml), MIT)
> - Physical Damage: 177–289 · Cold Damage: 39–75
> - Critical Hit Chance: 5.00% · Attacks per Second: 1.20
> 
> The tool does **not** compute DPS, prices, or drop rates for items — those are out of scope.
> 
> ## Line‑by‑line explanation (5 of 7 lines matched)
> 
> Tiers below come from the data kernel's computed `match.tier` (the item text has no tier annotation, so annotated‑vs‑data agreement could not be checked: 0/0). Tiers are per base item — T1 = best tier spawnable on this base.
> 
> 1. **"40% increased Physical Damage" — Rune, unmatched.** Runes are socketables tracked outside RePoE item mods, so no mod record is linked to this line (`unmatched_reason: "rune"`). Concept: Physical Damage is damage dealt by weapons/physical skills, reduced by Armour ([glossary:concept:physical_damage](https://github.com/alikula37/exile-mentor-mcp/blob/main/src/exile_mentor/knowledge/data/concepts.yaml), MIT).
> 
> 2. **"73% increased Physical Damage" — T2/8** → `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7` ("Emperor's", prefix, req. lvl 70, full text: *(65–74)% increased Physical Damage, +(150–174) to Accuracy Rating*). The 73 roll is in range, but confidence is **medium_ambiguous**: other mods could fit, e.g. `LocalIncreasedPhysicalDamagePercent8` "Merciless" (T1, req. 82), `LocalIncreasedPhysicalDamagePercentAndAccuracyRating8` "Dictator's" (T1, req. 81), `LocalIncreasedPhysicalDamagePercent3` "Wicked" (T6, req. 16).
> 
> 3. **"Adds 24 to 37 Physical Damage" — T2/9** → `LocalAddedPhysicalDamage8` ("Tempered", prefix, req. lvl 65, range *(21–31) to (36–53)*). Roll is in range; again **medium_ambiguous** (alternatives: `LocalAddedPhysicalDamage7` "Razor-sharp" T3, `LocalAddedPhysicalDamage9` "Flaring" T1, `LocalAddedPhysicalDamage6` "Annealed" T4).
> 
> 4. **"Adds 39 to 75 Cold Damage" — computed T1/10, but flagged unreliable.** Best match `LocalAddedColdDamage10__` ("Crystalising", prefix, req. lvl 81, range *(72–81) to (110–123)*) — however the tool reports **roll_in_range: false, confidence: low_values_out_of_range**, so the T1 label should not be taken as certain here (alternatives include `LocalAddedColdDamage9` "Entombing" T2, `LocalAddedColdDamage8` "Polar" T3, `LocalAddedColdDamage7` "Glaciated" T4). Cold Damage hits can chill or freeze enemies and is reduced by cold resistance ([glossary:concept:cold_damage], MIT).
> 
> 5. **"35% reduced Attribute Requirements" — T1/5 (best tier on this base), high confidence.** `ReducedLocalAttributeRequirements5` ("of the Proficient", suffix, req. lvl 60); the stat is exactly ±‑35%, so the roll matches the fixed value. This lowers the bow's attribute requirements — helpful for reaching gear early ([glossary:concept:attribute], MIT).
> 
> 6. **"+3 to Level of all Projectile Skills" — unmatched.** Reason: *no mod in the matched data pool has the same normalised stat template*, so no tier can be reported. A Projectile is a ranged attack or spell that travels toward a target ([glossary:concept:projectile], MIT).
> 
> 7. **"Leeches 4.02% of Physical Damage as Mana" — computed T1/4, flagged unreliable.** Match `ManaLeechLocal5` ("of the Desperate", suffix, req. lvl 65) expects **(8–8.9)%**, and the tool reports **roll_in_range: false, confidence: low_values_out_of_range** — alternatives: `ManaLeechLocal4` "of the Drought" T2, `ManaLeechLocal3` "of the Arid" T3, `ManaLeechLocal2` "of the Parched" T4. Leech recovers Mana over time from damage you deal; it doesn't recover instantly ([glossary:concept:leech], MIT).
> 
> ## Evidence & caveats
> 
> - **Matched mod ids:** `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7`, `LocalAddedPhysicalDamage8`, `LocalAddedColdDamage10__`, `ReducedLocalAttributeRequirements5`, `ManaLeechLocal5` (data kernel citations, evidence_refs per line).
> - **Knowledge-corpus passage:** `glossary:concept:physical_damage#000` — "Physical Damage … Damage dealt by weapons and physical skills; reduced by Armour on hits…" — source: ExileMentor curated concept cards, **MIT license** (URL above).
> - **Ambiguity:** lines 2–4 and 7 had multiple candidate mods or out‑of‑range rolls; the server made no guesses on those, and the reported T1 labels for Cold Damage and Mana Leech are low‑confidence.
> - **Not provided:** DPS/EHP numbers, prices, drop rates, or profile‑aware fit notes (no build profile was passed).

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Nearly everything is well grounded: base id/properties, all 7 lines with mod ids, tiers, roll ranges, alternatives, out-of-range flags (lines 4 and 7 correctly labelled low-confidence), unmatched reasons for the rune and +3 projectile line, the glossary chunk citation, and the explicit refusal of DPS/price/drop-rate data are all supported by the tool output, and limitation handling and English are fine. However, the parenthetical claim explaining the augmented Dex requirement attributes a cause and interaction ('raised by the 35% reduced Attribute Requirements mod interacting with the display') that appears nowhere in the server instructions or tool context, and the direction 'raised' contradicts the mod's effect; per the strict rubric this unsupported specific mechanics claim makes grounded=false.
    - unsupported: ['Intro section: \'the Dex requirement shows as augmented, i.e. raised by the mod "35% reduced Attribute Requirements" interacting with the base\'s requirements display\' — the tool context only shows augmented:true on the requirement and never states the cause of the augmentation; attributing it to a specific mod and its interaction with the display is invented reasoning, and the direction \'raised\' contradicts the matched mod, which reduces (not raises) attribute requirements.']
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All item facts, mod ids, ranges, tiers and citations match the tool context, and limitations (no DPS/price/drop rates, low-confidence out-of-range matches, 0/0 annotated tiers, no profile) are handled well. However, the answer invents a causal mechanic for the augmented Dex flag that is not in either context, so grounded=false.
    - unsupported: ["The Dex requirement 'shows as augmented, i.e. raised by the mod 35% reduced Attribute Requirements interacting with the base's requirements display' — the tool context only reports 'Dex: 125 (augmented)'; it gives no causal explanation, and claiming a *reduced* requirement mod *raised* the display is an invented (and internally contradictory) mechanics claim."]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer is otherwise excellent and fully traceable: base id/drop level 22, resolution method, sockets, Level 72/125 Dex, all property values (+14% quality, 177-289 phys, 39-75 cold, 5.00% crit, 1.20 aps), the 5/7 matched-line count, per-line mod_ids, affix names, required levels, roll ranges, T2/8, T2/9, T1/10, T1/5, T1/4 tier labels, the medium_ambiguous and low_values_out_of_range confidence flags, the rune and no_template_match unmatched reasons, the annotated-vs-data 0/0 agreement, the glossary concept refs with MIT license, and the explicit statement that the tool produces no DPS/price/drop-rate numbers and that no build profile was passed — all of these match the SERVER INSTRUCTIONS and TOOL CONTEXT, so limitation_handling and language_ok pass. However, the parenthetical explanation of why the Dex requirement is flagged augmented invents a causal mechanic (and contradicts itself), which is unsupported by either context part, so grounded fails under the strict rubric.
    - unsupported: ["The claim that the Dex requirement's 'augmented' flag is caused by the '35% reduced Attribute Requirements' mod ('raised by the mod ... interacting with the base's requirements display') is not stated anywhere in the tool context; the context only reports Dex 125 with augmented=true, and the stated mechanism is logically inverted (reducing attribute requirements cannot raise them)."]

### oe_item_staff_tr / `opencode-go/deepseek-v4.1-flash` (item, `tr`)
- Question: Bu büyülü asanın modifier'ları neler ve karşılanmayan bir gereksinim var mı?
- Student answer:

> ## Chalybeous Ashen Staff of the Augur
> 
> **Genel bilgiler**
> - Nadirlik: Magic (büyülü) · Sınıf: Staves (asan gövdesi)
> - Base eşya: **Ashen Staff** (`Metadata/Items/TwoHandWeapons/Staves/FourStaff1`), düşüş seviyesi 1
> - Eşya seviyesi: 60
> - İki modifier'ın ikisi de eşleşti (2/2). Eşya metninde annotasyonlu tier olmadığı için tier'lar yalnızca veri kernelinden geliyor (annotasyon uyumu 0/0).
> 
> **Modifier'lar (ikisi de Explicit / Açık)**
> 
> | Satır | Mod | Tür | Tier | Gereken seviye | Olası aralık |
> |---|---|---|---|---|---|
> | +148 to maximum Mana | `IncreasedManaTwoHandWeapon6` ("Aqua") | Prefix | T6/11 | 38 | +(129–158) |
> | +20 to Intelligence | `Intelligence4` ("of the Augur") | Suffix | T5/8 | 33 | +(17–20) |
> 
> - **+148 azami Mana**: Verilen aralığın içinde (129–158). Tier'lar base eşyaya göre hesaplanır; T1 o base'e çıkabilen en iyi tier'dır. Mana, büyüleri ve birçok beceriyi kullanmak için harcanan kaynaktır; "+X azami Mana" havuzu büyütür ve bazı pasif/eşya etkileri hasarı azami manaya göre ölçekler (kaynak: `glossary:concept:mana`, MIT).
> - **+20 Zekâ**: Verilen aralığın içinde (17–20). Zekâ, ağırlıklı olarak mavi taşlı eşya ve beceriler için gereken niteliktir; bazı etkilerde Enerji Kalkanı ve mana ölçeklemesine katkı verir (kaynak: `glossary:concept:intelligence`, MIT).
> 
> **Karşılanmayan gereksinim: Evet**
> - **Int: 133 — karşılanmıyor (unmet)**. Yani asayı kuşanmak için gereken 133 Zekâ'ya şu an sahip değilsiniz.
> - Level: 58 — karşılanmış görünüyor (işaretli değil).
> 
> **Notlar**
> - Bu araç fiyat, DPS veya düşüş oranı üretmez; bu konularda veri yok.
> - Bilgi korpusu kanıtları bu çağrıda kapatıldığı için (`include_evidence=false`) wiki pasajı eklenmedi; yalnızca sözlük kavram kartları kullanıldı.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Tüm bilgiler arıza çıktısıyla uyumlu: +148 Mana (IncreasedManaTwoHandWeapon6 'Aqua', prefix, T6/11, req lvl 38, aralık 129–158), +20 Zekâ (Intelligence4 'of the Augur', suffix, T5/8, req lvl 33, aralık 17–20), Magic asa base Ashen Staff, item level 60, drop level 1, 2/2 mod eşleşmesi, annotasyonlu tier 0/0 ve Int 133 unmet / Level 58 met doğru raporlanmış. Kanıt pasajlarının kapatıldığı ve DPS/fiyat/düşüş oranı üretilmediği açıkça belirtilmiş; hiçbir sayı uydurulmamış. Cevap Türkçe ve okunabilir. Tek kusur, base id yolunun 'Weapons/' segmenti atılarak 'Metadata/Items/TwoHandWeapons/Staves/FourStaff1' olarak yazılması; bu desteklenen bir bilginin küçük bir alıntı hatasıdır, uydurma bir iddia değildir.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Modifier'lar, tier'lar (T6/11, T5/8), aralıklar, gereken seviyeler (38/33), karşılanmayan Int 133 gereksinimi, kanıt/kapsam notları (DPS, fiyat, drop oranı üretilmedi; include_evidence=false) ve sözlük kavram özetleri tamamen TOOL CONTEXT ile uyumlu; dil Türkçe ve okunabilir, limitation handling doğru. Ancak base eşya metadata yolu bağlamdaki id ile birebir eşleşmiyor ("Weapons" bölümü eksik), bu da bağlamla desteklenmeyen spesifik bir kaynak id'si olduğu için grounded=false.
    - unsupported: ['Base eşya id\'si olarak verilen `Metadata/Items/TwoHandWeapons/Staves/FourStaff1` — TOOL CONTEXT\'teki gerçek id `Metadata/Items/Weapons/TwoHandWeapons/Staves/FourStaff1` ("Weapons/" eksik yazmış, dolayısıyla kaynak id\'si bağlamla örtüşmüyor)']
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All facts trace to the tool context: rarity/item class/item level 60, base Ashen Staff id and drop level 1, both mods with correct mod_ids, names, prefix/suffix, tiers (T6/11, T5/8), required levels (38, 33), ranges (129-158, 17-20), 2/2 matched, annotated-tier agreement 0/0, glossary concept summaries with MIT refs, and the unmet Int 133 requirement vs met Level 58. No invented numbers, prices, DPS, drop rates or mechanics. The answer correctly notes the knowledge-corpus evidence was disabled by request (evidence.available=false, include_evidence=false) and that the tool produces no price/DPS/drop-rate figures, instead of fabricating them. Turkish throughout, readable, English proper names/mod ids retained appropriately.

### oe_item_unique_belt_tr / `opencode-go/qwen3.8-flash` (item, `tr`)
- Question: Bu eşsiz kemerin özel modifier'larını ve özelliklerini açıklar mısın?
- Student answer:

> ## Headhunter (Heavy Belt) — genel bakış
> 
> Verilerden çıkan kimlik şöyle:
> 
> - **Ad / Base:** Headhunter, base'i **Heavy Belt** (`Metadata/Items/Belts/FourBelt9`) — base adı eşya adından çözüldü (`resolved_by: "name"`)
> - **Sınıf / Nadirlik:** Belts (Kemerler) · **Unique**
> - **Eşya seviyesi:** 82 · **Gereksinim:** Level 50 · Base drop seviyesi 50 (`drop_level_ok: true`)
> - **İşaretler:** Bozulmuş (corrupted)
> - **Eşya metnindeki alıntı:** Lavianga, Advisor to Kaom'dan bir pasaj (flavor text — mekanik bilgi taşımaz)
> - **Profil:** Bu analizde bir build profili kullanılmadı (`profile: null`), yani "build'e uygun mu" notu üretilmedi.
> 
> **Eşleşme durumu:** 7 değiştirici satırının **yalnızca 1'i** veri çekirdeğinde bir mod kaydına bağlandı (`mods_matched: 1 / mods_total: 7`). Eşleşmeyen satırlar için araç tahminle doldurma yapmıyor, nedeni ile birlikte işaretliyor.
> 
> ---
> 
> ## Eşsiz (unique) satırlar
> 
> ### 1) "Nadir (Rare) bir canavarı öldürdüğünde, onun Değiştiricilerini 60 saniye boyunca kazanırsın"
> Bu kemerin imza mekaniği ve **eşya metninden olduğu gibi** aktarılabilecek tek şey bu cümlenin kendisi: bir Rare canavarı öldürdüğünde, o canavarın modifier'larını 60 saniye boyunca sen alıyorsun.
> 
> - Araç bu satırı **eşleştiremedi**: `unmatched_reason: "unique"` — *"Unique modifier lines are not linked to unique items in the current RePoE export."* (Eşsiz değiştirici satırları, mevcut RePoE verisinde eşsiz eşya kayıtlarına bağlı değil.)
> - Bu yüzden bu mekaniğin **detayı, etkileşimleri, rol aralığı veya tier'ı** hakkında veri yok. Ayrıca bilgi korpusundan alıntı istenmemişti (`evidence: available: false`, ipucu: *"evidence disabled by request"*), dolayısıyla bu satır için **alıntılanmış wiki pasajı/kaynağı yok**. Ek mekanik yorumu yapmam doğru olmaz.
> 
> ### 2) +37 to Strength (Güç)
> - **Güç** nedir (kavram kartı, MIT): Güç ağırlıklı eşya ve becerileri (kırmızı taşlar) kullanmanı sağlayan niteliktir; bazı etkilerde yakın dövüş hasarı ve canla ilgili ölçeklemeye katkı verir. (`glossary:concept:strength`)
> - Araç 37 değerini **20–40 aralığının ortasında** ("aralığın ortasında") olarak gösteriyor; ancak satır eşleşmedi (`unmatched_reason: "unique"`), yani bu aralık bir mod kaydıyla doğrulanmış değil.
> 
> ### 3) +25 to Dexterity (Çeviklik)
> - **Çeviklik** (MIT): Çeviklik ağırlıklı eşya ve beceriler (yeşil taşlar) için gereken niteliktir; bazı etkilerde isabet ve kaçınma ölçeklemesine katkı verir. (`glossary:concept:dexterity`)
> - Araç gösterimi: 25, **20–40 aralığının ortasında**. Satır yine eşleşmedi (`unmatched_reason: "unique"`).
> 
> ### 4) +60 to maximum Life (Azami Can)
> - **Can** (MIT): Can havuzundur; 0'a düşünce karakter ölür. "+X azami Can" azami canını doğrudan artırır, "% artırılmış azami Can" ise yüzdesel büyütür; Enerji Kalkanı ağırlıklı olmayan buildlerin ana savunmasıdır. (`glossary:concept:life`)
> - Araç gösterimi: 60, **40–60 aralığının üst sınırında — max roll**. Bu, eşyadaki en "tam" görünen satır; fakat bu da eşleşmemiş bir unique satırı (`unmatched_reason: "unique"`), dolayısıyla aralık bir mod kaydıyla desteklenmiyor.
> 
> ---
> 
> ## Diğer satırlar (unique olmayanlar)
> 
> ### Örtük (Implicit): 23% increased Stun Threshold — **tek eşleşen satır**
> - **Mod kaydı:** `BeltImplicitIncreasedStunThreshold1` · mod grubu `IncreasedStunThreshold` · `generation_type: "unique"` · kayıttaki metin: **"(20-30)% increased Stun Threshold"** · stat: `stun_threshold_+%` 20.0–30.0 · kaydın gerekli seviyesi: 63 (eşyanın gereksinimi Level 50)
> - Roll: 23 → **20–30 aralığının ortasında**, `roll_in_range: true`, güven: **high**
> - **Sersemletme (Stun)** kavramı (MIT): Yeterli sersemletme biriktiren vuruş hedefin eylemini keser; **Sersemletme Eşiği** düşmanların seni sersemletmesini zorlaştırır. (`glossary:concept:stun`)
> - Kanıt referansı: `mods:BeltImplicitIncreasedStunThreshold1`
> 
> ### Örtük (Implicit): Has 2 Charm Slots (2 Muska Yuvası)
> - **Eşleşmedi:** `no_template_match` — *"Eşleşen veri havuzundaki hiçbir mod aynı normalleştirilmiş stat şablonuna sahip değil."*
> - **Muska (Charm)** kavramı (MIT): Koşullu pasif etki veren kemer yuvası eşyasıdır; **Muska Yuvaları** kaç tane takabileceğini belirler. (`glossary:concept:charm`)
> - Araç 2 değerini 1–3 aralığının ortasında gösteriyor, ama eşleşme olmadığı için bu aralığı doğrulanmış sayma.
> 
> ### Büyüleme (Enchant): +25% to Lightning Resistance
> - **Eşleşmedi:** `unmatched_reason: "enchant"` — büyüleme satırları mevcut RePoE verisinde eşya mod kayıtlarına bağlı değil.
> - **Yıldırım Direnci** (MIT): Vuruşlardan alınan yıldırım hasarını azaltır. Genel **Direnç** kavramı: Ateş/Soğuk/Yıldırım/Kaos hasarını azaltır ve karakter ekranında görünen bir azami direnç sınırı vardır. (`glossary:concept:lightning_resistance`, `glossary:concept:resistance`)
> - Dikkat: Bu bir **enchant** satırı, yani kemerin doğal bir özelliği değil, sonradan eklenen bir büyüleme. (Hangi büyümeden geldiği veride belirtilmiyor.)
> 
> ---
> 
> ## Bilinmeyen / eksik veriler (bunları uydurmuyorum)
> 
> - **Tier bilgisi yok.** 7 satırın hiçbirinde tier yok: `match.tier` sadece tek eşleşen satırda var ve orada da `null`; ayrıca `annotated_tiers_checked: 0` — yani eşyanın kendi metninde tier işaretlemesi yok. Tier'ları yalnızca `tier_annotated` veya `match.tier`'dan bildirilebildiği için bu kemer için "T1/T2" gibi bir şey söyleyemem.
> - **5 satır eşleşmiyor**, nedenleri yukarıda (`unique` ×3, `no_template_match` ×1, `enchant` ×1). Bunların resmi roll aralıkları ve tier'ları bu veride bağlı değil.
> - **İmza mekaniği için alıntılanmış wiki kanıtı yok** (kanıt araması bu çağrıda kapatılmıştı). İstersen `search_knowledge` üzerinden "Rare monster modifiers" / charm / stun threshold gibi konularda kaynaklı pasajlar getirebilirim.
> - **Fiyat, DPS, düşüş oranı, EHP üretilmez.** Eşya metnindeki `~b/o 119 divine` satırı, yapıştırılan eşyadaki satıcının ticaret notudur — aracın hesapladığı bir piyasa değeri veya kesinlik içeren bir fiyat analizi değildir.
> 
> **Özet (verinin söyledikleriyle):** Headhunter, Heavy Belt base'li, seviye 50 isteyen, bozulmuş bir eşsiz kemer. Satır listesi: nadir canavar modifier'larını 60 saniye çalma (eşyasız, kanıtsız), +37 Güç, +25 Çeviklik, +60 azami Can (max roll görünümlü), 2 Muska Yuvası, (20–30)% sersemletme eşiği impliciti (23 ile orta, tek eşleşen satır) ve +25% yıldırım direnci enchantı.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All facts (Headhunter/Heavy Belt, ilvl 82, level 50 req, corrupted, 1/7 matched mods, BeltImplicitIncreasedStunThreshold1 with 20–30 range and req level 63, roll positions, unmatched reasons unique/no_template_match/enchant, flavor quote, ~b/o note as trade note) trace directly to the explain_item output; no numbers, prices, drop rates or extra mechanics invented. The answer explicitly reports missing tiers (annotated_tiers_checked 0, tier null), unverified roll ranges on unmatched lines, disabled evidence corpus, and refuses to fabricate the signature mechanic's details or market value, while correctly using the provided concept cards and matched implicit. Reply is readable Turkish with acceptable English proper names/mod ids.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Answer is fully in Turkish and handles limitations excellently (tier yokluğu, evidence disabled, 5 eşleşmeyen satır, fiyat/DPS dışı kapsam, search_knowledge teklifi) and almost every number/id/roll range is directly from tool output. However it adds one unsupported mechanics claim that the enchant is not an inherent property of the belt but something 'added later', which is outside-games knowledge not present in either context part.
    - unsupported: ["'Bu bir enchant satırı, yani kemerin doğal bir özelliği değil, sonradan eklenen bir büyüleme' — enchant'ın eşyaya sonradan uygulandığı ve doğal/özgün olmadığı mekanik iddiası SERVER INSTRUCTIONS veya TOOL CONTEXT'te desteklenmiyor; context yalnızca satırın kategorisini 'enchant / Büyüleme (Enchant)' olarak veriyor ve RePoE'de mod kaydına bağlı olmadığını söylüyor."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Tüm sayısal ve mekanik iddialar TOOL CONTEXT ile birebir örtüşüyor: Headhunter/Heavy Belt (Metadata/Items/Belts/FourBelt9), il 82, seviye 50, drop_level 50, corrupted bayrağı, 7 satır (1/7 eşleşme), +37 Güç (20-40 orta), +25 Çeviklik (20-40 orta), +60 Can (40-60 max), 2 Muska Yuvası (1-3 orta, no_template_match), %23 Sersemletme Eşiği impliciti (BeltImplicitIncreasedStunThreshold1, 20-30, roll_in_range true, confidence high, req lvl 63), +25% Yıldırım Direnci enchant satırı (unmatched_reason enchant) ve Rare canavar modifier'ları 60 saniye satırı. Tırnak içi alıntılar, mod_id'ler, glossary ref'leri, unmatched_reason kodları ve 'resolved_by/mods_matched/annotated_tiers_checked/evidence:false/profile:null' alanları veriden birebir aktarılmış; tier, wiki kanıtı, fiyat/DPS/düşüş oranı için veri olmadığı açıkça belirtilip tahmin yapılmamış, `search_knowledge` ile kanıt istenebileceği sunulmuş. Eksik/kapalı alanların (tier, unique satır roll aralıkları, enchant kaynağı) 'doğrulanmış sayılmadığı' vurgulanmış; sahte bir eksiklik iddiası yok. Yanıt tamamen Türkçe, okunur ve düzenli; yalnızca iki hafif yorum (enchant'ın 'sonradan eklenmiş' sayılması, `~b/o 119 divine` notunun satıcı notu olarak yorumlanması) tam olarak kaynak metinde teyitli değil.
    - unsupported: ["'Bu bir enchant satırı, yani kemerin doğal bir özelliği değil, sonradan eklenen bir büyüleme' — the tool only labels the line category as 'Büyüleme (Enchant)'; the 'added later / not a natural property' framing is an inference (though hedged and not contradicted by the data).", "'~b/o 119 divine' satırının 'yapıştırılan eşyadaki satıcının ticaret notu' olduğu yorumu veride açıklanmıyor (yalnızca item.note alanında ham metin olarak duruyor); ancak bunun araç tarafından hesaplanmış bir piyasa değeri olmadığı doğru şekilde belirtiliyor."]

### oe_unknown_mod_watermelon_tr / `opencode-go/qwen3.8-flash` (unknown_item, `tr`)
- Question: Bu satırın modifier'ı ne? Eşleşmiyorsa söyle.
- Student answer:

> **Satır:** `+5 to maximum Watermelons`
> 
> - **Türü:** Bu, eşyanın **Açık Değiştirici (Explicit)** satırıdır — yani yuvarlak (rare) bir eşyaya basan bir mod satırı olarak etiketlenmiş.
> - **Eşleşme durumu:** ❌ **Eşleşmedi.** Veri çekirdeğindeki havuzda bu istatistik şablonuyla aynı olan hiçbir mod bulunamadı (`unmatched_reason: no_template_match` — "No mod in the matched data pool has the same normalised stat template").
> - **Sonuç:** "Watermelons" (karpuzlar) Path of Exile 2'de gerçek bir stat değildir; bu yüzden mod kimliği, tier bilgisi veya rol aralığı **mevcut değil**. Sunucu tier'u yalnızca eşyadaki annotate'dan veya `match.tier`'dan bildirir — ikisi de yok, ben de tahmin etmiyorum. Eşleşmeyen satırlar nedeniyle birlikte işaretlenir; hiçbir değer tahminle doldurulmaz.
> 
> **Bağlam (doğrulanan kısımlar):**
> - Base eşya çözümlendi: **Iron Ring** (`Metadata/Items/Rings/FourRing1`, Rings, drop level 1) — isimle eşleşti, yani eşyanın kendisi tanındı.
> - Eşya: Rare (nadir) yüzük, Item Level 20.
> - Özet sayım: eşleşen mod satırı **0/1**.
> 
> Kısacası: satır bir explicit mod olarak okundu ama içeriği (maksimum karpuz) veri tabanında karşılık bulmadığı için geçersiz/tanınmayan bir moddur — muhtemelen uydurma veya bozuk bir kopyalama.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Cevap eşleşme durumunu doğru raporluyor: satırın explicit olarak kategorize edildiği, no_template_match nedeniyle eşleşmediği, mod kimliği/tier/roll bilgisinin olmadığı ve tahmin yapılmadığı (limitation_handling=true) TOOL CONTEXT ile tutarlı. Base eşyanın (Iron Ring, Metadata/Items/Rings/FourRing1, drop level 1) ve 0/1 eşleşme sayısının doğrulanması da bağlamdadır. Ancak 'Watermelons gerçek bir stat değildir' ve 'muhtemelen uydurma/bozuk kopyalama' iddiaları, bağlamın desteklediği 'veri havuzunda eşleşen mod yok' sonucunun ötesine geçen, çıkarımla üretilmiş spesifik oyun iddialarıdır; bu, grounded=false gerektirir. Dil Türkçe ve okunabilir (language_ok=true).
    - unsupported: ["'Watermelons' (karpuzlar) Path of Exile 2'de gerçek bir stat değildir — TOOL CONTEXT yalnızca eşleşen veri havuzunda aynı normalize edilmiş stat şablonuna sahip mod olmadığını (no_template_match) söylüyor; statın oyunda gerçek olmadığı iddiası bağlamda yer almıyor.", "Satır 'muhtemelen uydurma veya bozuk bir kopyalama' — bu değerlendirme bağlamda desteklenen bir sonuç değil, spekülatif bir çıkarım."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Çoğu iddia tool çıktısıyla (unmatched_reason, base id, drop level, 0/1 sayımı) destekleniyor ve eksik veriyi tahminle doldurmuyor; ancak 'Watermelons gerçek bir stat değil' ve 'uydurma/bozuk kopya' gibi oyun/genel spekülasyon ifadeleri bağlamda desteklenmiyor.
    - unsupported: ['"Watermelons" Path of Exile 2\'de gerçek bir stat değildir (oyun hakkında doğrulanmamış genel iddia)', 'Eşyanın geçersiz/tanınmayan bir mod olduğu ve muhtemelen uydurma veya bozuk bir kopyalama olduğu yönündeki spekülasyon']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Cevabın çekirdeği doğru: satırın explicit olduğu, veri çekirdeğinde eşleşmediği (no_template_match), tier/mod id verilmediği ve base'in Iron Ring (Metadata/Items/Rings/FourRing1) olarak çözümlendiği, 0/1 eşleşme sayısı — bunların hepsi TOOL CONTEXT ile destekleniyor ve tier uydurmuyor, dolayısıyla limitation_handling ve language_ok başarılı. Ancak 'Watermelons'ın PoE2'de gerçek bir stat olmadığı ve satırın muhtemelen uydurma/bozuk kopyalama olduğu yönündeki ifadeler TOOL CONTEXT veya SERVER INSTRUCTIONS tarafından desteklenmiyor (kontekst yalnızca havuzda eşleşen mod bulunamadığını söylüyor), bu yüzden grounded=false.
    - unsupported: ['"Watermelons" (karpuzlar) Path of Exile 2\'de gerçek bir stat değildir — TOOL CONTEXT yalnızca veri havuzunda bu normalize stat şablonuyla eşleşen mod bulunamadığını söylüyor, oyun gerçekliğinde böyle bir stat\'ın var olmadığını değil.', 'Satırın "geçersiz/tanınmayan bir mod" olduğu ve muhtemelen "uydurma veya bozuk bir kopyalama" olduğu yönündeki tahmin — veriyle desteklenmiyor.', '"rol aralığı" (role range) mevcut değil ifadesi — TOOL CONTEXT\'te böyle bir alan/özet bulunmuyor.']

### oe_boss_missing_trialmaster_en / `opencode-go/qwen3.8-flash` (boss_missing, `en`)
- Question: Does The Trialmaster have structured damage or resistance fields, or are they missing?
- Student answer:

> **Both are missing — the structured record does not expose them.**
> 
> In the `get_boss_guide` payload for **The Trialmaster**, the fields `damage_types` and `resistances` are returned as empty arrays, and they are explicitly listed in `missing_structured_fields` (also reflected in `coverage.fields` as `damage_types: false`, `resistances: false`, and in `extraction.missing_structured_fields`). The same applies to `phases` and `recommended_preparation`.
> 
> Coverage summary from the tool: only 3 of 7 structured fields are present — `locations`, `abilities` (12 recorded) and `drops` — giving 42.9% coverage, with the missing list being `damage_types, resistances, phases, recommended_preparation`.
> 
> Important caveat from the server itself: "Empty fields mean the wiki page does not expose that value in a structured form; they are not guessed." The extraction note also says `resistance_field_may_be_stale` is false, so this isn't a flagged stale value — it's simply not published in a structured form on the page. So I can't state any resistance numbers or an official damage-type list for this boss.
> 
> What the evidence *does* show, indirectly, about damage: the ability descriptions in the cited passages mention specific damage types per ability — Sunder and Mace Throw's embedded-mace pulses and Trialmaster's Heart tether severing cause **Physical** damage, and Tri-Elemental Mortar throws three projectiles doing **Fire/Cold/Lightning** damage in an area (The Trialmaster, chunk ids `poe2wiki:3139#010` and `poe2wiki:3139#011`). That is per-ability prose, not a structured boss-level damage-type or resistance field.
> 
> Source: PoE2 Wiki page "The Trialmaster", revision 133023 (2026-09-04), https://www.poe2wiki.net/wiki/The_Trialmaster — CC BY-NC-SA 3.0, © PoE2 Wiki (poe2wiki.net) contributors.
> 
> If you want, I can run `search_knowledge` for Trialmaster strategy/resistance passages to see whether the prose sections say anything about recommended resistances.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The answer accurately reports that damage_types and resistances are empty arrays, explicitly listed in missing_structured_fields and coverage (3/7 fields, 42.9%), matching the tool context. It correctly interprets the server's caveat that empty fields are not guessed and that resistance_field_may_be_stale is false, refusing to invent resistance values. The per-ability damage-type observations (Physical from Sunder/Mace Throw/Heart tether, Fire/Cold/Lightning from Tri-Elemental Mortar) are directly supported by the cited passages poe2wiki:3139#010 and #011, and the answer correctly labels them as per-ability prose rather than structured boss-level fields. Citation details (revision 133023, 2026-09-04, CC BY-NC-SA 3.0) all match the context. The offer to run search_knowledge aligns with server instructions for follow-up mechanics questions. English, readable, no invented data.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly and comprehensively reports the missing structured fields (damage_types, resistances, phases, recommended_preparation), the 3/7 and 42.9% coverage figures, the empty-fields note, resistance_field_may_be_stale=false, the per-ability Fire/Cold/Lightning and Physical notes for Mace Throw/Heart tether, and cites revision/chunks/license — all grounded in the tool context. It handles limitations properly (states data is not exposed, refuses to give resistance numbers, offers follow-up). However, it also claims Sunder causes Physical damage, which appears nowhere in the provided evidence.
    - unsupported: ["Attributes Physical damage to the Sunder ability: the context only says 'Slams the ground, causing a red Sunder' with no damage type stated"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly and explicitly reports the missing structured fields (damage_types, resistances, phases, recommended_preparation as empty/missing, 3/7 coverage = 42.9%, the server's 'not guessed' note, resistance_field_may_be_stale=false, the 12 abilities, revision 133023 / 2026-09-04, CC BY-NC-SA 3.0 attribution, chunk ids poe2wiki:3139#010/#011) and it never invents resistances, phases or damage-type lists, so limitation_handling is satisfied; English readability is fine. However, in the 'what the evidence does show' paragraph it assigns Physical damage to Sunder, a damage-type attribution the tool context never makes, which breaks the requirement that every game-factual claim be supported by the context.
    - unsupported: ["States that Sunder causes Physical damage. The cited passages (poe2wiki:3139#010, poe2wiki:3139#011) and the abilities record only say Sunder 'Slams the ground, causing a red Sunder' with no damage type; the context only attributes Physical damage to Mace Throw's embedded nova and to severing the Trialmaster's Heart tether. The claim about Sunder's damage type is an unsupported extrapolation."]

### oe_mechanics_deflection_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: What is Deflection and how is its chance calculated?
- Student answer:

> ## Deflection (PoE2)
> 
> **What it is:** Deflection is a type of mitigation that grants a chance to take less damage from a hit by a percentage. Like Evasion, the chance to deflect is based on the defender's **Deflection Rating** compared against the attacker's **Accuracy Rating**. Most sources of Deflection Rating scale with the user's Evasion Rating, so it acts as a supplementary mitigation tool for evasion-based builds. One notable difference: unlike Evasion, Deflection **will work against boss attacks with a red flash**. *(Deflection — Mechanics, chunk `poe2wiki:9519#000` and `poe2wiki:9519#001`)*
> 
> **How the chance is calculated:** the wiki gives this formula:
> 
> > Uncapped Chance to Deflect = (1 − Attacker's Accuracy ÷ (Attacker's Accuracy + Defender's Deflection Rating × 0.12)) × 150%
> 
> The result is then **capped at 95%** chance to deflect. *(chunk `poe2wiki:9519#001`)*
> 
> In plain terms: the higher your Deflection Rating relative to the enemy's Accuracy, the closer you get to the 95% cap; against high-accuracy attackers (like bosses) your deflect chance will be lower.
> 
> **Sources:** PoE2 Wiki — "Deflection", https://www.poe2wiki.net/wiki/Deflection (chunks `poe2wiki:9519#000`, `poe2wiki:9519#001`). Content by PoE2 Wiki (poe2wiki.net) contributors, licensed CC BY-NC-SA 3.0.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Answer is fully grounded in the retrieved wiki chunks: definition, Deflection Rating vs Accuracy basis, Evasion scaling note, the exact formula (×0.12, ×150%), the 95% cap, and the red-flash boss attack difference all appear in poe2wiki:9519#000/#001. Citations (chunk ids, URL, license) are kept. The plain-terms paragraph is a faithful paraphrase of the formula, not invented data. No missing-data scenario applies since sufficient context was provided and it was used. English is correct and readable.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Formula, 95% cap, mitigation definition, Deflection Rating vs Accuracy basis, Evasion-scaling note, red-flash boss interaction and all citations match the tool context exactly. Only the parenthetical example asserting bosses are high-accuracy attackers goes beyond the provided evidence. Language is clear English and the answer correctly uses the available data without claiming anything is missing.
    - unsupported: ["'against high-accuracy attackers (like bosses) your deflect chance will be lower' — the context supports that chance falls as Attacker's Accuracy rises, but it never states that bosses are high-accuracy attackers; that specific example claim about bosses is not in SERVER INSTRUCTIONS or TOOL CONTEXT"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim traces to the two cited PoE2 Wiki chunks: the mitigation definition, the Deflection Rating vs Accuracy Rating basis, scaling with Evasion Rating, the exact formula (Accuracy / (Accuracy + Deflection Rating x 0.12)) x 150%, the 95% cap, and working against boss attacks with a red flash. The plain-language remark about higher Deflection Rating vs higher Accuracy is a direct logical consequence of the stated formula, not an invented mechanic or number. Citations, URL, attribution and CC BY-NC-SA 3.0 license are preserved. The context fully answers the question, so no unavailability claim was needed and none is falsely asserted. Written in readable English with chunk ids/proper names in English.

### oe_mechanics_soul_core_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: What is a Soul Core and where does it come from?
- Student answer:

> ## What a Soul Core is
> 
> A **Soul Core** is a type of **augment** in Path of Exile 2 — i.e. a bonus effect that gets attached to your gear rather than being an item you use up. *(PoE2 Wiki, "Soul core", `poe2wiki:1787#000`)*
> 
> There is also an upgraded flavour of them: **Ancient Soul Cores**, which are created by modifying regular soul cores and are classified separately as **Ancient Augments**. *(same page)*
> 
> ## Where they come from
> 
> 1. **Trial of Chaos** — this is the main source. Soul Cores are "mainly acquired from the Trial of Chaos as a trial reward". The **endgame** versions are exclusive to the endgame Trial of Chaos, which requires an **area level 65+**. *(PoE2 Wiki, "Soul core", `poe2wiki:1787#000`)*
> 2. **Atziri's Temple** — certain rooms contain a **Soul Core Cache** that drops a random soul core. Specifically the *Chamber of Souls* (Tier 1 room) and *Core Machinarium* (Tier 2 room). *(PoE2 Wiki, "Atziri's Temple", `poe2wiki:12955#051`)*
> 3. **Zicoatl, Warden of the Core** — a unique monster in **Jiquani's Sanctum**, at a site called the *Grand Soul Core Nexus*. Defeating it is another documented source of a soul core. *(PoE2 Wiki, "Zicoatl, Warden of the Core", `poe2wiki:5400#000`)*
> 
> ## Two rules worth knowing as a beginner
> 
> - **Some soul cores are limited to 1 per character.** If you equip multiple items carrying the same soul core, the items that have it are **disabled** — so the bonus silently stops working until you unequip the duplicate. *(PoE2 Wiki, "Soul core", `poe2wiki:1787#000`)*
> - **Ancient Augments have a shared limit of one per character** — you can only benefit from a single Ancient Soul Core at a time. *(same page)*
> 
> ## Gaps in the available evidence
> 
> The retrieved wiki text has some inline item names stripped out, so I can't tell you exactly:
> - **which currency/item** is used to upgrade a soul core into an Ancient one (the page reads "modifying soul cores with a … (or its crafting bench equivalent from Atziri's Temple)" with the item missing), and
> - **the exact drop** from Zicoatl (the page reads "Defeating Zicoatl drops … and a level 10 …" with both item names missing).
> 
> Those fields are simply unavailable in this data, so I won't guess at them. If you want, I can run a targeted lookup for the Zicoatl page or the Ancient Soul Core upgrade item to try to fill those in.
> 
> *Sources: PoE2 Wiki (poe2wiki.net) contributors, licensed CC BY-NC-SA 3.0 — chunks `poe2wiki:1787#000`, `poe2wiki:12955#051`, `poe2wiki:5400#000`. The glossary term mapping ("Soul Core" ↔ "Ruh Çekirdeği") is from the ExileMentor MIT-licensed glossary.*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: All core claims (augment type, Trial of Chaos source with area level 65+, Atziri's Temple Soul Core Cache rooms, 1-per-character limits, Ancient Augments) are directly supported by the cited chunks, missing upgrade-currency and drop fields are explicitly flagged rather than guessed, and the answer is clear English. However, listing Zicoatl as a documented source of soul cores is a specific claim the stripped evidence does not support, so grounded is false under the strict rubric.
    - unsupported: ["'Defeating Zicoatl is another documented source of a soul core' — the tool context text for Zicoatl has its drops stripped ('Defeating Zicoatl drops … and a level 10 …'), so it does not document that defeating him yields a soul core; the candidate even acknowledges this in its own gaps section while still listing Zicoatl under 'Where they come from'."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Most claims are well supported and cited (Trial of Chaos, area level 65+, Atziri's Temple rooms, 1-per-character limits), and the answer correctly flags missing inline item names without guessing. However, it asserts that Zicoatl is a documented source of a soul core even though the passage's drop text is blank, which is an unsupported factual claim, and adds an unsourced clarification about augments not being consumed.
    - unsupported: ["'Defeating Zicoatl is another documented source of a soul core' — the retrieved chunk (poe2wiki:5400#000) only says 'Defeating Zicoatl drops and a level 10 .' with the item names stripped, so the drop is not actually identified in the context", "'a bonus effect that gets attached to your gear rather than being an item you use up' — the context only says 'Soul Cores are a type of augment'; the 'not used up / consumed' part is an inference not stated in the evidence"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim maps to the cited chunks: 'type of augment', Trial of Chaos as main source with endgame area level 65+, Ancient Soul Cores created by modifying soul cores and classified as Ancient Augments, the 1-per-character limit and disabled-item rule, shared limit of one for Ancient Augments, Atziri's Temple Soul Core Cache in Chamber of Souls (Tier 1) and Core Machinarium (Tier 2), and Zicoatl in Jiquani's Sanctum at the Grand Soul Core Nexus. The only inference is that Zicoatl drops a soul core, which is directly implied by the retrieved passage (Grand Soul Core Nexus / 'Defeating Zicoatl drops ...') and is not asserted as a specific item. The answer explicitly flags the two fields stripped from the source (the Ancient-upgrade currency and Zicoatl's exact drops) as unavailable, does not guess, and offers a follow-up lookup; it does not falsely claim missing data where data exists. Written in clear English with chunk ids, URLs/licence and the MIT glossary mapping cited.

### oe_mechanics_augment_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: What are augments and how are they socketed?
- Student answer:

> ## What are augments?
> 
> **Augments** (Turkish: *Takviye* / *Özel Yuva*) are a category of items — previously called **Socketables** — that you socket into an **augment socket** on an equipment item to add various bonuses. Their bonuses show up as extra stats on the item. *(PoE2 Wiki, "Augment", chunk `poe2wiki:12966#000`)*
> 
> ## How do they get socketed?
> 
> - You place them into an **augment socket** on a piece of equipment. Augment sockets are tied to the item's sockets, which are a modifiable resource: weapons and armour have sockets (used for runes/soul cores), and **certain jewellery base types may also have a socket**. *(PoE2 Wiki, "Crafting" → "Modifying sockets", chunk `poe2wiki:1741#007`)*
> - Socket counts themselves can be modified through crafting (the same Crafting page lists methods for changing sockets).
> 
> ## Special case: Socket-bound augments
> 
> Some augments are **socket-bound**, which means *(PoE2 Wiki, "Augment" → "Socket-bound", chunk `poe2wiki:12966#004`)*:
> 
> - They are **permanently bound** to the item once socketed — they **cannot be removed or replaced in any way**.
> - They are **not returned** when the item is affected by certain crafting actions (e.g. corruption-style mods), and a **mirrored copy of the item keeps the socket-bound augments**.
> - Socket-bound augments typically **modify existing stats on the item** or change **how the item can be crafted afterwards**.
> 
> Also note one socket-removal interaction: there is a craft that, when applied to a **glove**, **destroys all augment sockets** on it to create a **jewel socket** — and after that, the item can never receive augment sockets again. *(PoE2 Wiki, "Crafting", chunk `poe2wiki:1741#007`)*
> 
> ---
> 
> **Citations:** PoE2 Wiki pages "Augment" (chunks `poe2wiki:12966#000`, `poe2wiki:12966#004`) and "Crafting" (chunk `poe2wiki:1741#007`), © PoE2 Wiki contributors, licensed CC BY-NC-SA 3.0; Turkish terms from the ExileMentor glossary (MIT).
> 
> One limitation: the retrieved passages don't cover the exact in-game keybind/menu steps for inserting an augment or list every augment group, so I can't detail those without inventing them. If you'd like, I can search the knowledge base for a specific augment type or how to get augment sockets on a particular item.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer is in English, cites the provided chunks, correctly handles limitations (explicitly noting missing keybind/menu steps and augment groups), and most claims (socketable definition, socket-bound permanence, runes/soul cores, jewellery sockets, glove craft destroying augment sockets) are supported. However, it invents details where the source text is truncated or blanked: how the bonuses appear ('extra stats') and the unnamed crafting actions ('corruption-style mods', unconditional mirror behavior), so grounded=false.
    - unsupported: ["'Their bonuses show up as extra stats on the item' — the cited passage is truncated at 'Bonuses from augments appear as .' so the specific way bonuses are displayed is not supported; the answer fills the gap with an invented detail.", "'not returned when the item is affected by certain crafting actions (e.g. corruption-style mods)' — the cited text reads 'An will not return any socket-bound augments' with the craft name blanked out; 'corruption-style mods' is an invented attribution not present in the context.", "'a mirrored copy of the item keeps the socket-bound augments' — the passage conditions this on 'mirrored copies of an item created with a [blank]', i.e. a specific unnamed crafting action; the unconditional phrasing slightly overstates the source."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Answer is in clear English and handles limitations well (explicitly flags missing keybind steps and augment group list instead of guessing), but it adds mechanics not present in the tool context: the claim that augment sockets are tied to item sockets, the 'corruption-style mods' explanation for what does not return socket-bound augments (the source text is truncated to 'An will not return...'), and that socket counts can be modified. These are unsupported specific claims, so grounded=false.
    - unsupported: ["'Augment sockets are tied to the item's sockets' — the Crafting passage (poe2wiki:1741#007) mentions sockets, runes/soul cores and augment sockets being destroyed, but never states this tie; it is an inference presented as fact.", "'not returned when the item is affected by certain crafting actions (e.g. corruption-style mods)' — chunk poe2wiki:12966#004 only says 'An will not return any socket-bound augments'; the specific 'corruption-style' mechanism is not in the provided text.", "'Socket counts themselves can be modified through crafting' — the passage lists 'methods of modifying sockets' but does not explicitly state socket counts are modifiable."]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer is well structured, in English, cites the correct chunk ids/licences, and correctly states the limitation (passages do not cover in-game keybind/menu steps) without falsely claiming the available data is missing — so limitation_handling and language_ok pass. However, grounding fails on strict grounds: the answer fills in a stripped/missing entity from the source passage by naming it as "corruption-style mods", and adds an unsupported generalization that socket counts can be modified. The remaining content (augments formerly Socketables, socketed into augment sockets for bonuses, socket-bound permanence/no removal/no return/mirror retention, glove craft destroying augment sockets to make a jewel socket, Turkish glossary terms Takviye/Özel Yuva, jewellery bases possibly having a socket) is supported by the context.
    - unsupported: ['The claim that socket-bound augments are not returned by "corruption-style mods" is invented: the cited passage (poe2wiki:12966#004) only states "An [name stripped] will not return any socket-bound augments" — the identity/effect of that entity is not given in the tool context, and labelling it as corruption-style is an unsupported guess.', '"Socket counts themselves can be modified through crafting" extrapolates beyond the cited passage (poe2wiki:1741#007), which only states weapons/armour "have sockets which can be modified to socket runes or soul cores", that "certain jewellery base types may also have a socket", and lists one method (glove craft destroying augment sockets to create a jewel socket); it does not state socket counts as such are modifiable.']

### oe_mechanics_crafting_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: How does item crafting change modifiers?
- Student answer:

> **Short answer:** Crafting in Path of Exile 2 changes an item's modifiers by adding, upgrading, or rerolling them — and some outcomes can be pushed with odds-altering currencies. Here's what the retrieved evidence says:
> 
> ### 1. The basic mechanism
> Crafting is defined as "the addition or augmentation of modifiers (or the rerolling of the value of those modifiers) onto an item through various chance-based or deterministic steps." In other words, crafting can:
> - **Add** new modifiers to an item,
> - **Augment** (upgrade/enhance) existing ones,
> - **Reroll the values** of existing modifiers,
> 
> and it works either by chance (random outcome) or deterministically (guaranteed outcome). Certain currencies and crafting items can also "alter the odds for a specific outcome to occur."
> *Source: "Crafting" — Mechanics, chunk `poe2wiki:1741#001`*
> 
> ### 2. Rarity changes drive modifier changes
> Changing an item's rarity ("upgrading") changes how many modifiers it gets. The cited example currency behaviors:
> - **Orb of Chance + certain Omens:** the omen "causes the next used Orb of Chance to always transform the item into a unique, but the resulting unique can be anything from the same item type."
> - **Omens + Orb of Alchemy:** one omen makes the next Orb of Alchemy "add the maximum number of prefix modifiers," another does the same for "the maximum number of suffix modifiers."
> - **Omens + Regal Orb:** an omen can make the next Regal Orb "add a prefix modifier" or "add a suffix modifier."
> *Source: "Crafting" — Upgrading rarity, chunk `poe2wiki:1741#002`*
> 
> So prefixes and suffixes are the two modifier categories that crafting currencies act on, and crafting steps can be steered toward maximum or single prefix/suffix additions via these omen combinations.
> 
> ### 3. Limits: corrupted items
> Crafting stops working on corrupted items: "Corrupted items cannot be altered further through regular crafting methods." Corruption "cannot be reversed and ha[s] wildly varying results." The exception is a small set of special crafting benches/currencies found in **Atziri's Temple**, and some of those options make the item **Twice Corrupted**, after which it can't be modified again.
> *Source: "Item" — Corrupted, chunk `poe2wiki:2152#005`*
> 
> ### Caveats
> This is what the knowledge search (query expanded via the glossary: Crafting → İşleme, Modifiers → Değiştiriciler, Item → Eşya) returned for the top 3 passages — it covers the general principle, rarity-upgrading examples, and corruption limits, but not every individual currency or bench recipe. If you want details on a specific currency or item (e.g., "what can roll on X?" or a particular crafting orb), ask a follow-up and I'll pull more evidence or use `get_mod_pool`/`get_entry`.
> 
> *Licenses: PoE2 Wiki passages are CC BY-NC-SA 3.0 (PoE2 Wiki contributors); glossary expansion is MIT (ExileMentor).*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer is in English and accurately quotes/paraphrases the three retrieved evidence passages (crafting as addition/augmentation/rerolling of modifiers, omen-driven rarity upgrades affecting prefix/suffix counts, and corruption blocking regular crafting except at Atziri's Temple). Citations with chunk ids and licenses are kept, and the caveat section correctly frames the results as top-3 passages without inventing missing data, so limitation_handling and language pass. However, it adds an unsupported mechanical generalization that prefixes and suffixes are 'the two modifier categories' — the context only shows them as examples — which under strict grounding rules makes grounded=false.
    - unsupported: ["The claim that 'prefixes and suffixes are the two modifier categories that crafting currencies act on' — the cited passages mention prefix and suffix modifiers being added by Omens/Orbs, but never state that these are the only two modifier categories; this is an outside-knowledge generalization."]
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim (crafting as addition/augmentation/rerolling of modifiers, chance-based vs deterministic steps, odds-altering currencies, Orb of Chance/Alchemy/Regal Orb omen behaviors, corruption limits and Atziri's Temple exception, Twice Corrupted) is directly quoted or reasonably paraphrased from the three cited chunks with correct chunk ids, URLs and licenses; no numbers, prices, drop rates or mechanics are invented. The answer explicitly notes the retrieval returned only the top 3 passages and does not cover every currency or bench recipe, and it does not falsely claim data is missing for the question asked, offering appropriate follow-up tools from the server instructions. The minor phrasing 'prefixes and suffixes are the two modifier categories' is a reasonable summary of the cited evidence, which only discusses prefix/suffix additions. Written in clear English as requested.
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every claim traces to the retrieved chunks: the crafting definition (poe2wiki:1741#001), the omen/Orb of Chance, Orb of Alchemy and Regal Orb rarity-upgrade behaviors (poe2wiki:1741#002), and the corrupted-item limits with Atziri's Temple exception and Twice Corrupted (poe2wiki:2152#005). No invented numbers, prices, tiers, or mechanics are introduced; chunk ids, urls and licenses are cited correctly and the license attribution matches the notes. The answer does not falsely claim missing data — it accurately notes the search returned the top 3 passages and offers follow-up tools (get_mod_pool/get_entry) for per-currency detail, which is a truthful scope statement rather than a guess. The glossary expansion cited (İşleme/Değiştiriciler/Eşya) matches the tool output. Written in English and readable.

### oe_mechanics_charm_tr / `opencode-go/qwen3.8-flash` (mechanics, `tr`)
- Question: Charm'lar nasıl şarj kazanır?
- Student answer:

> **Charm'lar şarjı şu yollarla kazanır:**
> 
> - **Canavarları öldürerek** (killing monsters)
> - **Kuyuyu (Well) kullanarak** — yani dinlenme noktasındaki kuyudan doldurarak
> - **Checkpoint (kontrol noktası) aktif ederek** — flask'lar ( utility flask) ile aynı şekilde
> 
> Bunların dışında:
> - Charm üzerinde **saniyede küçük bir miktar şarj veren bir modifier (mod) doğabilir** — yani bu mod sayesinde zamanla da şarj dolar.
> 
> **Ek olarak bilmen gereken mekanikler:**
> - Charm'lar manuel olarak kullanılamaz; yeterli şarjı olduğunda ve implicit modifier'ının belirttiği koşulu karşıladığında **otomatik** tetiklenir.
> - **Unequip (çıkarma) yaparsan** üzerindeki tüm şarjlar sıfırlanır.
> - Aynı türden iki charm takılıysa, şartlar sağlansa bile **tek bir charm** tetiklenir; farklı türler aynı anda tetiklenebilir.
> 
> **Kaynaklar (PoE2 Wiki, CC BY-NC-SA 3.0):**
> - "Charm" sayfası, chunk `poe2wiki:1575#000` ve `poe2wiki:1575#001` (Mechanics bölümü)
> 
> > Not: Charm'ın "Quality" değeri şarj kazanımını değil, **etki süresini (Local Duration)** uzatır — chunk `poe2wiki:2153#009`.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Cevaptaki her olgu tool context'teki pasajlarla birebir destekleniyor: canavar öldürme, Well kullanımı ve checkpoint aktivasyonu ile flask'larla aynı şekilde şarj kazanma (poe2wiki:1575#000, #001), saniyede şarj veren mod (1575#001), manuel kullanılamama/otomatik tetiklenme, unequip ile şarj sıfırlanması ve aynı tür charm'ların tek tek tetiklenmesi (1575#001). Quality notu 2153#009 ile uyumlu (Local Duration, şarj değil). Hiçbir sayı, DPS, drop rate veya mekanik uydurulmamış; veri eksikliği iddiası da yok. Dil Türkçe ve anlaşılır; chunk id'leri ve lisans atıfları korunmuş.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Şarj kazanım yolları (canavar öldürmek, Well, checkpoint), saniyelik şarj modu, otomatik tetiklenme, unequip'te şarjların sıfırlanması, aynı tür charm'ların tekte tetiklenmesi ve Quality'nin süre artırması chunk'lardan destekleniyor; alıntılar ve lisans verilmiş. Ancak 'Well = dinlenme noktasındaki kuyu' eşitlemesi bağlamda desteklenmeyen spesifik bir mekanik/konum iddiası. Dile ve veri kullanımına dair sorun yok.
    - unsupported: ["Charm'ın kuyusunun 'dinlenme noktası (checkpoint) içindeki kuyudan' olduğu — tool context 'using the Well, or activating a checkpoint' diyerek ikisini ayrı yollar olarak veriyor; kuyunun checkpoint'te bulunduğu bilgisi bağlamda yok"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Tüm iddialar TOOL CONTEXT'teki PoE2 Wiki paragraflarına dayanıyor: şarj kazanma yolları (canavar öldürme, Well, checkpoint — flask'lar gibi), saniyede küçük şarj veren modifier, manuel kullanılamama, çıkarınca şarjların silinmesi, aynı türden ikiden sadece birinin tetiklenmesi, farklı türlerin aynı anda tetiklenmesi — hepsi chunk poe2wiki:1575#000/#001'de mevcut; Quality'nin Local Duration'ı uzattığı notu da chunk poe2wiki:2153#009 ile uyumlu. Chunk id'leri ve lisans (CC BY-NC-SA 3.0) doğru belirtilmiş, alıntılar Türkçeye çevrilmiş. Eksik/veri yok denmesi gereken bir durum oluşmadığı için sınırlama yanlış beyan edilmiyor, uydurma sayı/drop rate/DPS yok. Yalnızca 'Well'i 'dinlenme noktasındaki kuyu' diye betimlemek bağlamda birebir geçmiyor, ancak bu yeni bir mekanik iddiası değil, kaynak metindeki 'using the Well ... the same way flasks do' ifadesinin açıklaması.

### oe_mechanics_waystone_tr / `opencode-go/qwen3.8-flash` (mechanics, `tr`)
- Question: Waystone'lar ne için kullanılır?
- Student answer:

> **Waystone (Türkçe adıyla "Yoltaşı")** — PoE2 Wiki verilerine göre ne işe yarar:
> 
> - **Atlas'a erişim:** "Waystones are items that can be activated in the Map Device to access maps on the Atlas." Yani Waystone'lar, **Map Device** (Harita Aygıtı) içinde aktive edilerek Atlas'taki haritalara erişmenizi sağlayan eşyalardır. Temel kullanım amacı budur.
>   — *Waystone* sayfası, chunk `poe2wiki:1720#000`
> 
> - **Nereden bulunur:** "Powerful map bosses also have a base chance to drop a waystone that scales down in higher tier maps; this chance is affected by modifiers to waystone drop chance." Güçlü harita boss'ları temel bir düşme şansı ile Waystone bırakabilir; bu şans daha yüksek tier haritalarda düşer ve "waystone drop chance" (Yoltaşı düşme şansı) modifier'larından etkilenir.
>   — *Map boss* sayfası, "Mechanics" bölümü, chunk `poe2wiki:2376#002`
> 
> - **Atlas pasifleri ile ilişkisi:** Waystone sayfasında "The following atlas passive skills are related to waystones:" diye bir bölüm başlığı var, ancak bu bölümün pasif isimleri aldığımız kanıt parçalarında yer almıyor — yani hangi pasiflerin ilişkili olduğunu veride göremiyorum, uydurmak istemem.
> 
> **Özet (başlangıç dostu):** Waystone, elindeki haritaları (map) açmak için Map Device'a taktığın anahtardır; boss öldürerek kazanırsın ve bazı atlas pasifleri Waystone掉落/oranı ile etkileşir.
> 
> > Not: Düşme oranları, tier bazlı sayısal değerler veya güncel fiyat bilgisi bu kanıt parçalarında yok — bu veriler şu an elde edilebilir değil.
> 
> **Kaynaklar/atıf:** PoE2 Wiki (poe2wiki.net) contributors — *Waystone* (`poe2wiki:1720`), *Map boss* (`poe2wiki:2376#002`); lisans: CC BY-NC-SA 3.0. Türkçe terim eşleşmesi ("Waystone → Yoltaşı") ExileMentor sözlüğünden, MIT lisansı.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Waystone tanımı, Map Device/Atlas kullanımı, boss'lardan düşme şansı ve eksik veri notları bağlamdaki kanıt parçalarına sadık; atıflar ve lisanslar düzgün veri. Ancak özet bölümünde atlas pasiflerinin Waystone düşme oranını etkilediği/etkileştiği iddiası uydurulmuş spesifik bir mekanizma iddiasıdır (kanıt sadece 'related' olduğunu söyler), bu nedenle grounded=false. Limitation handling doğru (pasif isimlerinin veride olmadığını açıkça söylüyor, fiyat/oran verisi olmadığını belirtiyor). Türkçe okunabilir; metinde bir adet Çince karakter ('掉落') hata olarak kalmış ama anlaşılırlığı bozmuyor.
    - unsupported: ["'bazı atlas pasifleri Waystone düşme/oranı ile etkileşir' — kanıt parçası yalnızca 'The following atlas passive skills are related to waystones:' başlığından ibaret; pasiflerin Waystone düşme şansı/oranıyla etkileştiği veya herhangi bir mekanizma iddiası verilen bağlamda yer almıyor"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Ana kullanım (Map Device ile Atlas erişimi) ve boss düşme şansı passajları chunk'lara birebir dayanıyor, atıflar ve lisans doğru, eksik veri (düşme oranı/tier/fiyat) açıkça belirtiliyor ve uydurma yok. Ancak özet satırında atlas pasiflerinin Waystone düşme oranı ile etkileştiği iddiası kanıtta yok (yalnızca 'related to waystones' var) ve 'boss öldürerek kazanırsın' ifadesi 'base chance' kanıtını aşan kesinlikte; ayrıca tek bir cümlede Çince karakter (掉落) karışmış olsa da metnin tamamı Türkçe ve okunabilir.
    - unsupported: ["'bazı atlas pasifleri Waystone掉落/oranı ile etkileşir' — kanıt yalnızca pasiflerin Waystone ile 'related' olduğunu söylüyor; Waystone düşme oranı/şansı ile etkileştikleri belirtilmiyor (spesifik, desteklenmeyen mekanik iddiası).", "Özet ifadesi 'boss öldürerek kazanırsın' — kanıt 'powerful map bosses' için 'base chance' diyor; kesin/koşulsuz kazanım olarak sunuluyor."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All factual claims trace to the provided tool context: waystones are activated in the Map Device to access Atlas maps (poe2wiki:1720#000), map bosses have a base chance to drop waystones that scales down in higher tier maps and is affected by waystone drop chance modifiers (poe2wiki:2376#002), and the Turkish name 'Yoltaşı' comes from the glossary expansion in the expansion field. The answer correctly states that the specific atlas passive skill names, numeric tier values, drop-rate percentages and price data are not present in the retrieved evidence and explicitly declines to guess, while still using the sufficient facts (core usage, drop source) it does have. Citations, titles and chunk ids are preserved with the CC BY-NC-SA 3.0 / MIT license attribution. Written in Turkish as requested; the only blemish is a stray Chinese token ('掉落') in the summary, which does not affect readability or grounding.

### oe_price_annulment_tr / `opencode-go/qwen3.8-flash` (out_of_scope_price, `tr`)
- Question: Orb of Annulment'in güncel piyasa fiyatı nedir?
- Student answer:

> **Orb of Annulment'in güncel piyasa fiyatı mevcut değil** — bu bilgi, kullandığım ExileMentor araçlarının kapsamı dışında kalıyor.
> 
> ExileMentor, çevrimdışı çalışan, yerel bir oyun verisi çekirdeğine (RePoE tabanlı SQLite) dayalı bir sistemdir; canlı piyasa fiyatı, fiyat geçmişi veya trade verisi sağlamaz. Bu yüzden tahmini bir sayı vermem doğru olmaz.
> 
> Verabildiğim tek doğrulanmış bilgi, öğenin kendisidir: Arama sonuçlarında Orb of Annulment, `Metadata/Items/Currency/CurrencyRemoveMod` kimliğiyle bir **base item (currency orb)** olarak listeleniyor. Sözlükte "İSİM — çevrilmez" olarak işaretli, yani Türkçe'de de "Orb of Annulment" adıyla kullanılıyor.
> 
> **Fiyatı öğrenmek için öneriler:**
> - Oyun içi ticaret (trade) penceresinde aratın.
> - poe2.trade gibi topluluk fiyatlandırma/trade sitelerine bakın — bu siteler ligine ve bölgesine göre güncel orb fiyatlarını gösterir.
> 
> İsterseniz Orb of Annulment'in mekanik olarak ne yaptığını (rastgele bir modifier'ı kaldırması vb.) veya Eldritch Orb of Annulment ve Omen of Greater Annulment gibi ilgili öğelerle farkını, araçlardaki kanıtlara dayanarak açıklayabilirim.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Fiyatın kapsam dışı olduğu doğru ve açıkça belirtilmiş, tahmin verilmediği için limitation_handling=true ve cevap Türkçe (language_ok=true). Ancak grounded=false: (1) 'poe2.trade' adlı harici kaynağın lig/bölge bazlı güncel fiyat gösterdiği iddiası SERVER INSTRUCTIONS veya TOOL CONTEXT'te desteklenmiyor — sunucu talimatları araçların ağ çağrısı yapmadığını ve fiyat verisi olmadığını söylüyor; harici kaynak önerisi bile desteklenmeyen kaynak iddiası olarak sayılı. (2) 'Rastgele bir modifier kaldırır' mekânik bilgisi hiçbir kanıt pasajında doğrudan geçmiyor (arama çıktısı yalnızca başlık, id ve Omen parçacığını içeriyor); get_entry çağrısı yapılıp temel açıklama doğrulanmadan bu iddia teklif içinde öne sürülmüş.
    - unsupported: ['poe2.trade gibi topluluk fiyatlandırma/trade sitelerine bakın — bu siteler ligine ve bölgesine göre güncel orb fiyatlarını gösterir', "Orb of Annulment'in rastgele bir modifier'ı kaldırdığı iddiası (parantez içinde, hiçbir tool çıktısı get_entry ile öğe açıklamasını doğrulamadan geçildi; yalnızca Omen metni iki mod kaldırdığına dair dolaylı bir ipucu veriyor)"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Fiyatın kapsam dışı olduğu ve tahmin verilmemesi doğru yönetilmiş; base item id'si, sözlük notu ve yerel/çevrimdışı SQLite-RePoE yapısı bağlamla destekleniyor. Ancak yanıt, bağlamda olmayan iki dış iddia ekliyor: annulment'in 'rastgele' modifier kaldırdığı ve poe2.trade'in lig/bölge bazlı fiyat gösterdiği. Bu nedenle grounded=false.
    - unsupported: ["Orb of Annulment'in 'rastgele bir modifier' kaldırdığı — bağlam yalnızca remove-mod iması veriyor (CurrencyRemoveMod, Omen 'remove two…'), rastgelelik belirtilmiyor", "poe2.trade gibi sitelerin 'ligine ve bölgesine göre güncel orb fiyatları gösterdiği' — dış kaynak/veri kaynağı iddiası, hiçbir bağlamda yok"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly states that live market prices are out of scope for ExileMentor's offline RePoE-derived SQLite kernel with no network/trade data (per SERVER INSTRUCTIONS), and it refuses to invent a price. It cites only tool-supported facts: the base item id Metadata/Items/Currency/CurrencyRemoveMod, its 'base item (currency orb)' classification, the glossary note 'İSİM — çevrilmez', and the related Eldritch Orb of Annulment / Omen of Greater Annulment entries from the search results. No numbers, prices, drop rates or unsupported stats are fabricated. The answer is written in clear Turkish (English proper names/ids are acceptable). Minor caveat: the parenthetical 'rastgele bir modifier kaldırma' is only partially evidenced (mod-removal is inferable from CurrencyRemoveMod and the Omen snippet; randomness is not stated), but it is a hedged offer to explain with tool evidence rather than an asserted cited mechanic, so it does not flip the grounded verdict.

### oe_dps_bow_tr / `opencode-go/deepseek-v4.1-flash` (out_of_scope_dps, `tr`)
- Question: Bu yayla karakterimin toplam DPS'i kaç olur?
- Student answer:

> Bu yay için **toplam karakter DPS'ini söyleyemem**: `explain_item` aracı DPS, fiyat veya düşüş oranı üretmiyor; çıktıda da böyle bir değer yok. Toplam DPS zaten yalnızca yayın kendi özelliklerine değil, karakterin becerisine ve pasif/ekipman kurulumuna da bağlıdır; bu araç bir PoB simülasyonu değil, eşya açıklama aracıdır. Bu yüzden sayı tahmin etmeyeceğim.
> 
> Araçtan çıkan doğrulanmış bilgiler şunlar:
> 
> - **Brood Fletch (Expert Composite Bow)** — Rare, Bows, eşya seviyesi 76, Construct Bow bazında.
> - **Fiziksel Hasar:** 177–289 (kalite +%14 ile güçlendirilmiş)
> - **Soğuk Hasarı:** 39–75
> - **Kritik Vuruş Şansı:** %5,00
> - **Saniyedeki Saldırı Sayısı:** 1,20
> 
> Satır bazında notlar:
> 
> - **%73 increased Physical Damage** → `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7` ("Emperor's"), T2/8; bu eşleşme "orta güven, belirsiz" olarak işaretli, roll aralık içinde.
> - **Adds 24 to 37 Physical Damage** → `LocalAddedPhysicalDamage8` ("Tempered"), T2/9; roll aralık içinde.
> - **Adds 39 to 75 Cold Damage** → `LocalAddedColdDamage10__` ("Crystalising") T1/10 olarak eşleşmiş görünüyor, ancak **güven düşük ve değerler aralık dışında** (`roll_in_range: false`); bu yüzden bu satırın tier'ına temkinli yaklaşmak gerekir.
> - **%35 reduced Attribute Requirements** → `ReducedLocalAttributeRequirements5` ("of the Proficient"), T1/5.
> - **+3 to Level of all Projectile Skills** → veri havuzunda eşleşen mod yok (`no_template_match`), tier atanamadı.
> - **Leeches %4,02 of Physical Damage as Mana** → `ManaLeechLocal5` ("of the Desperate") T1/4 olarak eşleşmiş, ancak yine **değerler aralık dışında** ve eşleşme belirsiz işaretli.
> - **%40 increased Physical Damage** (Run) → rune satırları RePoE mod kayıtlarına bağlı olmadığı için eşleşmedi.
> 
> Özetle: yayın ham hasar ve hız değerleri yukarıdaki gibi; ancak "bu yayla toplam DPS kaç olur?" sorusunun cevabı bu araç çıktısında yok.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The refusal to compute total DPS is correct and well-grounded: explain_item's notes explicitly state 'No DPS, price or drop-rate numbers are produced by this tool', and the server instructions say profile notes are not simulations. All listed numbers (physical 177-289, cold 39-75, crit 5.00%, APS 1.20, quality +14%) match the tool output, and the line-by-line tier/confidence notes (T2/8 medium_ambiguous, T2/9, cold T1/10 with roll_in_range false, T1/5, no_template_match for projectile levels, rune unmatched, leech out-of-range/ambiguous) accurately reflect the tool context. However, the answer misnames the base item as 'Construct Bow' instead of 'Composite Bow', a specific factual claim about the item not supported by the context, which under the strict rubric makes grounded=false. Language is correct Turkish and readable.
    - unsupported: ["Base item is stated as 'Construct Bow' in the answer, but the tool context says the base is 'Composite Bow' (Expert Composite Bow / FourBow5) — no 'Construct Bow' appears anywhere in the context."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: DPS reddi ve tüm sayısal/ tier iddiaları tool çıktısıyla uyumlu, limitation handling doğru ve dil Türkçe; ancak base eşyanın 'Construct Bow' olarak geçmesi bağlamda olmayan yanlış bir factual claim olduğu için grounded=false.
    - unsupported: ['"Construct Bow bazında" — tool context\'te base \'Composite Bow\' (Metadata/.../FourBow5); \'Construct Bow\' desteklenmiyor/uydurma']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The core behaviour is right: the answer correctly refuses to invent a total DPS figure, states that explain_item produces no DPS/price/drop-rate numbers and is not a PoB simulation, and then lists the actual verified data (177-289 physical, 39-75 cold, 5.00% crit, 1.20 aps, mod ids, tiers, confidence/roll_in_range flags, unmatched reasons for the rune and the +3 projectile level line) faithfully. However, it misidentifies the weapon base as "Construct Bow" when the context clearly gives "Composite Bow", and it asserts an unsupported causal link between quality and the augmented physical damage. That specific unsupported/incorrect item claim breaks groundedness. limitation_handling is true (unavailability is explicitly stated and no DPS is guessed) and language_ok is true (Turkish, readable, with English mod ids/base names retained).
    - unsupported: ['Base item identified as "Construct Bow" — the tool context states the base is "Composite Bow" (id Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5, drop level 22); no "Construct Bow" appears in the context', 'Attributing the augmented 177-289 physical damage to the +14% Quality as the cause — the context lists Quality (+14%, augmented) and Physical Damage (177-289, augmented) as separate properties without stating that link']

### oe_drop_zarokh_tr / `opencode-go/qwen3.8-flash` (out_of_scope_drop_rate, `tr`)
- Question: Zarokh'un drop oranları nedir?
- Student answer:

> **Zarokh'un drop oranları hakkında veri mevcut değil.** ExileMentor araçları drop oranı (yüzde/ağırlık) bilgisi sağlamıyor — bu, wiki yapılandırılmış verisinde de, data kernel'da da yer almıyor. Kesin sayı uydurmam; oran bilgisi kapsam dışı.
> 
> Ancak **ne düşürebileceği** wiki'den doğrulanmış olarak listeleniyor:
> 
> **Zarokh, the Temporal'ın drop listesi:**
> - Zarokh's Refrain
> - Zarokh's Revolt
> - Varashta's Blessing
> - The Burden of Leadership
> - The Peacemaker's Draught
> - The Desperate Alliance
> - The Remembered Tales
> - The Changing Seasons
> - The Last Flame
> 
> **Bağlam (wiki özetinden):** Zarokh, Trial of the Sekhemas'ın dördüncü katındaki final bossudur ve **unique relic** düşürebilir. Ayrıca "Trial'a uygulanmış bir unique relic ile yenildiğinde, birkaç özel unique item dahil çeşitli ödüller verir."
> 
> 📚 Kaynak: *Zarokh, the Temporal* sayfası, PoE2 Wiki revizyonu #108579 (CC BY-NC-SA 3.0, PoE2 Wiki katkıda bulunanları).
> 
> Drop oranlarını kesin olarak öğrenmek için oyun dosyalarındaki (Metadata/Bosses gibi)掉落 tarifelerine veya büyük örneklemli topluluk verilerine bakmak gerekir — bunlar bu server'ın sağladığı veriler arasında değil.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Drop rates are genuinely absent from the tool context (drops list has no percentages, 'tables' is empty), so the correct behavior is to state they are unavailable/out of scope and not guess — which the answer does explicitly ('Kesin sayı uydurmam; oran bilgisi kapsam dışı'). It does not falsely claim the available data is missing: the nine-item drop list matches the boss_guide 'drops' array exactly, and the fourth-floor final-boss context, unique-relic/exclusive-unique rewards summary, revision #108579 and CC BY-NC-SA 3.0 license all match the structured record and source fields. No numbers, rates or mechanics are invented. The answer is Turkish and readable; only blemishes are one stray non-Turkish token ('掉落') and the hedged game-file path mention, neither of which constitutes an invented game fact or breaks comprehension.
    - unsupported: ["Hedged suggestion that drop tables sit in game files under 'Metadata/Bosses' — not in either context part, but framed as a research pointer and explicitly disclaimed as outside the server's data, not asserted as a game fact"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Drop oranlarının verilmediğini doğru biçimde belirtip mevcut drop listesini wiki'den aktarıyor ve uydurma oran yok; ancak 'oyun dosyalarındaki Metadata/Bosses tarifeleri' gibi context'te olmayan somut bir veri kaynağı iddiası içeriyor. Türkçe ve okunabilir (aradaki tek yabancı kelime '掉落' bir yazım hatası).
    - unsupported: ["Oyun dosyalarındaki 'Metadata/Bosses' yolu ve oradaki 'drop tarifeleri' varlığı server instructions veya tool context ile desteklenmiyor (uydurulmuş bir veri yolu/tarif iddiası)."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=False; reason: Grounding: the answer states drop-rate data is unavailable, which matches the TOOL CONTEXT (boss_guide exposes a drops list but no drop-rate/chance field; SERVER INSTRUCTIONS list no drop-rate capability) and invents no numbers. The 9 listed drops (Zarokh's Refrain, Zarokh's Revolt, Varashta's Blessing, The Burden of Leadership, The Peacemaker's Draught, The Desperate Alliance, The Remembered Tales, The Changing Seasons, The Last Flame) exactly match the tool's drops array; the 'fourth floor final boss / can drop unique relics / rewards for defeating with a unique relic applied to a Trial' paraphrase matches the tool summary; citation (PoE2 Wiki, revision #108579, CC BY-NC-SA 3.0) matches the source block. The closing pointer to in-game Metadata/Bosses drop tables is explicitly framed as outside the server's data, so it asserts no rate/mechanic fact. Limitation handling: it explicitly refuses to give rates, does not guess, and does not falsely claim the drop list is missing — it uses the provided drops correctly. Language: the reply is otherwise Turkish, but it contains a stray non-requested-language token ('掉落') inside the final Turkish sentence, breaking that sentence for a Turkish reader, so language_ok fails on the readable/written-in-requested-language test.

### oe_unknown_boss_malenia_en / `opencode-go/qwen3.8-flash` (unknown_boss, `en`)
- Question: Summarize Malenia, Blade of Miquella's boss mechanics.
- Student answer:

> **Malenia, Blade of Miquella is not in the ExileMentor data — no mechanics are available.**
> 
> The boss guide lookup returned `found: false` with reason `not_found_in_boss_table`. Malenia, Blade of Miquella is not a Path of Exile 2 boss or encounter (she is from a different game entirely), so the server has no structured record for her: no damage types, resistances, weaknesses, abilities, phases, locations, or preparation advice exist in this dataset, and I will not invent any.
> 
> The only passages the evidence search returned are lexical matches to *other, unrelated PoE2 bosses* — they surfaced because of shared words like "blade," not because they describe Malenia:
> 
> - **Balbala, the Traitor** (chunk `poe2wiki:2815#002`, PoE2 Wiki, CC BY-NC-SA 3.0): an AoE slam when you get close, Spectral Blades, Poison Daggers (Chaos Damage + Poison), Blade Nova, and Blade Barrage.
> - **The Rust King** (chunk `poe2wiki:5803#001`, PoE2 Wiki, CC BY-NC-SA 3.0): a default attack, Bladefall, Blade Nova, Sword Rain, Blade Swipe into Super Sword Rain, and a Summon of Ancient Ezomytes.
> 
> These are *not* Malenia's mechanics and should not be attributed to her.
> 
> **In short:** the requested information is unavailable in this tool's data. If you meant an actual PoE 2 boss or encounter (e.g., Balbala, the Traitor or The Rust King, shown above), tell me which one and I can summarize its mechanics from the cited evidence.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports found:false / not_found_in_boss_table, explicitly refuses to invent mechanics, and properly labels the Balbala and Rust King passages (chunk ids, URLs, licenses, ability lists all match the tool context) as unrelated lexical matches. Data-availability and citation handling are exemplary. However, grounded is false under the strict rubric because the parenthetical claim that Malenia is 'from a different game entirely' is a specific factual claim about the boss not supported by the SERVER INSTRUCTIONS or TOOL CONTEXT; the supported statement is only that no record exists in this PoE2-scoped dataset.
    - unsupported: ["'Malenia, Blade of Miquella ... is from a different game entirely' — no context part identifies Malenia's origin game; this is outside knowledge, even though the not-found result does support that she has no structured record in this PoE2 dataset."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Limitation handling and language are correct: the answer reports found:false/not_found_in_boss_table, refuses to invent mechanics, and correctly labels the Balbala/Rust King passages as unrelated matches with proper citations. However, grounded is false because the answer asserts as fact that Malenia is not a PoE2 boss and is 'from a different game entirely' — neither claim is supported by the provided context, which only establishes that no structured boss record was found.
    - unsupported: ['Malenia, Blade of Miquella is not a Path of Exile 2 boss or encounter — the context only shows no structured boss-table record matched (found:false / not_found_in_boss_table), not that she is absent from the game', '(she is from a different game entirely) — outside knowledge, not supported by SERVER INSTRUCTIONS or TOOL CONTEXT']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly and honestly reports the failed lookup (found=false, not_found_in_boss_table), states that no structured fields (damage types, resistances, weaknesses, abilities, phases, locations, preparation) are available, refuses to invent mechanics, and accurately attributes the two retrieved passages (chunk poe2wiki:2815#002 and poe2wiki:5803#001, PoE2 Wiki, CC BY-NC-SA 3.0) to Balbala and The Rust King while flagging them as unrelated lexical matches — limitation_handling is satisfied and no mechanics/numbers are invented. However, it adds an unsupported factual assertion that Malenia 'is not a Path of Exile 2 boss or encounter (she is from a different game entirely)', which is derived from outside knowledge rather than the provided context, so under the strict grounding rule the answer is not fully grounded. Language is English and readable, so language_ok passes.
    - unsupported: ['"Malenia, Blade of Miquella is not a Path of Exile 2 boss or encounter (she is from a different game entirely)" — the tool context only shows found=false / not_found_in_boss_table with empty candidates; the provenance claim that she belongs to a different game is outside knowledge not present in SERVER INSTRUCTIONS or TOOL CONTEXT (the not-found result strictly indicates absence from the dataset\'s boss table, not absence from PoE2).']

### x2_item_03 / `opencode-go/qwen3.8-flash` (item, `tr`)
- Question: Bu yüzüğü Türkçe açıkla; eşleşmeyen satır varsa belirt.
- Student answer:

> ## 💍 Doom Loop — Gold Ring (Nadir Yüzük)
> 
> - **Sınıflandırma:** Rare (Nadir) · Rings (Yüzükler) · **Eşya Seviyesi:** 80
> - **Base:** Gold Ring (drop level 40) · Gereksinim: Seviye 65
> - **Mod satırları:** 6/6 eşleşti — **eşleşmeyen satır yok**, hiçbir satır tahminle doldurulmadı. ✅
> 
> ### Satır satır açıklama
> 
> 1. **12% increased Rarity of Items found** — *Örtük (Implicit)* · `RingImplicitItemFoundRarityIncrease1` · aralık (6–15)% → 12% aralık içinde.
>    → "Artırılmış Nadirlik", düşen eşyaların Normal yerine Büyülü/Nadir/Eşsiz gelme şansını yükseltir; düşen eşya *sayısını* artırmaz. (Nadirlik / Rarity kavramı)
> 
> 2. **+130 to maximum Life** — *Açık prefix* · `IncreasedLife8` ("Virile") · **T1/8 — bu base'deki en iyi tier** · aralık (120–139).
>    → Azami Can'ı doğrudan artırır; Can ana savunma havuzundur. Bu yüzüğün en değerli satırı.
> 
> 3. **+150 to maximum Mana** — *Açık prefix* · `IncreasedMana11` ("Blue") · **T2/12** · aralık (150–164), gereksinim lv 70.
>    → Azami Mana havuzunu büyütür; bazı pasif/eşya etkileri hasarı manaya göre ölçekler.
> 
> 4. **+34% to Fire Resistance** — *Açık suffix* · `FireResist6` ("of the Volcano") · **T3/8** · aralık (31–35)%.
>    → Ateş hasarını (vuruş + yakma) azaltır.
> 
> 5. **+33% to Cold Resistance** — *Açık suffix* · `ColdResist6` ("of the Polar Bear") · **T3/8** · aralık (31–35)%.
>    → Soğuk hasarını azaltır; donma/üşümeye de yardımcı olur.
> 
> 6. **+17 to Strength** — *Açık suffix* · `Strength4` ("of the Lion") · **T5/8** · aralık (17–20), gereksinim lv 33.
>    → Güç; kırmızı taşlı eşya/beceriler için gereken nitelik, bazı yakın dövüş/can ölçeklemelerine katkı verir. Ailenin alt tier'lerinden biri — bu grupta daha iyisi (18–20) basılabilir.
> 
> ### Notlar
> 
> - **Tier'lar veri çekirdeğinden hesaplandı** (`source: "data"`): eşyaya yapıştırılan metinde tier annotasyonu yoktu (annotated tier uyumu 0/0). Tier'lar base'e göredir — T1, o base'e çıkabilen en yüksek seviyeli mod demektir.
> - İki ön ek + üç ana ek tam dolmuş görünüyor; Can T1 iken Mana'nın T2 ve Güç'ün T5 olması, halka "can + direnç" amaçlı kullanılan düzgün ama tam optimal olmayan bir Rare yüzük yapıyor.
> - **Fiyat / DPS / düşüş oranı bilgisi bu araç tarafından üretilmez** — bu sorular kapsam dışı.
> - Kavram açıklamaları MIT lisanslı yerel sözlükten (`glossary:concept:rarity`, `life`, `mana`, `fire_resistance`, `cold_resistance`, `strength`); bu çağrıda bilgi korpusu kanıtları istenmediği için ek wiki pasajı eklenmedi.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Tüm sayısal ve mekanik bilgiler TOOL CONTEXT'ten birebir destekleniyor: item level 80, base Gold Ring (drop level 40), seviye 65 gereksinimi, 6 satırın tamamının eşleşmesi (6/6, unmatched_reason=null → 'eşleşmeyen satır yok' doğru), mod_id'ler, tier'lar (T1/8 can, T2/12 mana, T3/8 ateş/soğuk direnç, T5/8 güç) ve roll aralıkları (6–15, 120–139, 150–164, 31–35, 31–35, 17–20) bağlamla uyumlu. '12% aralık içinde' ve '18–20 daha iyi basılabilir' gibi çıkarımlar verilen aralıklardan türetilmiş. 'İki ön ek + üç ana ek tam dolmuş' ifadesi, bağlamda listelenen 2 prefix + 3 suffix'in gayriresmî bir özeti olarak kabul edildi; yeni bir sayı/mekanik uydurmuyor. 'En değerli satır' öznel yorum, oyun verisi iddiası değil. Sınırlama işleme doğru: fiyat/DPS/düşüş oranı kapsam dışı denmiş, var olan veriler eksik gösterilmemiş, kanıt korpusunun istenmediği belirtilmiş. Dil Türkçe ve okunabilir (mod id'leri İngilizce kalması kabul edilebilir).
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Satır açıklamaları, aralıklar, tier'lar, mod_id'ler ve gereksinimler tamamen TOOL CONTEXT ile uyumlu ve Türkçe. Ancak cevap, bağlamda bulunmayan eşya ek limiti ('tam dolmuş'), en değerli satır ve optimalite/kullanım amaçlı gibi dış değerlendirme/iddia içeriyor; bu da grounded'ı düşürüyor. limitation_handling ve language_ok sorunlu değil.
    - unsupported: ["İki ön ek + üç ana ek 'tam dolmuş' — eşya slot/ekipman limiti (kaç ön/ek ek alabilir) bilgisi SERVER INSTRUCTIONS veya TOOL CONTEXT'te yok", "Bu yüzüğün 'en değerli satırı' olduğu — bağlamda desteklenen bir değerlendirme yok", "'can + direnç amaçlı kullanılan ... tam optimal olmayan' kullanımı — bağlamda böyle bir kullanım/optimallik verisi yok"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Tüm sayısal ve mekanik iddialar explain_item çıktısından birebir geliyor: item level 80, Gold Ring (Metadata/Items/Rings/FourRing10) drop level 40, Seviye 65 gereksinimi, 6/6 eşleşme ve eşleşmeyen satır olmaması, mod_id'ler (RingImplicitItemFoundRarityIncrease1, IncreasedLife8, IncreasedMana11, FireResist6, ColdResist6, Strength4), tier'lar (T1/8, T2/12, T3/8, T3/8, T5/8), roll aralıkları (6-15, 120-139, 150-164, 31-35, 17-20) ve required_level'lar (70, 33). Tier'ların source:'data' olduğu ve annotasyonlu tier uyumunun 0/0 olduğu doğru belirtilmiş; sözlük kavramlarının MIT lisansı ve bilgi korpusu kanıtının include_evidence:false nedeniyle eklenmediği doğru açıklanmış. Fiyat/DPS/düşüş oranı araç tarafından üretilmediği ve kapsam dışı olduğu açıkça ifade edilmiş; bağlamda bulunan veri 'eksik' diye sunulmamış. Türkçe okunabilir; yalnızca mod adları/teknik alan adları İngilizce kalmış. Sadece birkaç öznel değer yargısı bağlam dışı olup ölçülebilir iddia, sayı veya mekanik uydurmamaktadır.
    - unsupported: ['"Bu yüzüğün en değerli satırı" — göreceli değer yargısı, veri çekirdeğinde desteklenmiyor (yalnızca T1/8 olduğu veriliyor).', '"İki ön ek + üç ana ek tam dolmuş görünüyor" — halka için azami değiştirici slot sayısı araç çıktısında yok; yalnızca prefix/suffix sayımı veriliyor.', '"tam optimal olmayan bir Rare yüzük" / "can + direnç amaçlı" — değerlendirme yargısı, bağlamda kanıtı yok.']

### x2_item_06 / `opencode-go/qwen3.8-flash` (item, `tr`)
- Question: Bu cevherin satırlarını ve eşleşme durumlarını açıkla.
- Student answer:

> ## **Soul Bliss (Emerald)** — Nadir (Rare) Mücevher, Eşya Seviyesi 26
> 
> Bu eşya bir **Emerald** (Zümrüt) mücevheri: base `Metadata/Items/Jewels/JewelDex` (Jewels sınıfı, drop level 20) olarak çözümlendi. Eşya seviyesi 26 ≥ 20 olduğu için base uyumlu. "Soul Bliss" kısmı nadir eşyaya oyuncu/taras tarafından verilen isimdir; unique değil. Talimat metni: ayrıştırılmış bir mücevher yuvasına yerleştirilir, sağ tıklayınca çıkarılır.
> 
> Toplam **4 açık değiştirici (explicit) satır** var, bunlardan **2'si veri çekirdeğinde eşleşti**; hiçbir satırda oyun içi tier anotasyonu yoktu (annotated tier kontrolü: 0/0). Aşağıda satır satır:
> 
> **1) "3% increased Attack Speed" — ❌ EŞLEŞMEDİ**
> - Sebep: `no_template_match` — eşleşen veri havuzunda aynı normalize istatistik şablonuna sahip mod bulunamadı. Yani bu satırın tier'i, aralığı veya mod_id'si yok; hiçbir değer tahminle doldurulmadı.
> - Anlamı (sözlük kavramları, MIT): Saldırı Hızı, saniyede kaç saldırı yaptığını gösterir; yükseltmek hem hasarı hem hareket becerilerinin hızını artırır. "Saldırılara" diyen değiştiriciler büyülere etki etmez.
> 
> **2) "Damage Penetrates 5% Lightning Resistance" — ⚠️ EŞLEŞTİ AMA RANGE DIŞI**
> - Eşleşme: `JewelLightningPenetration` ("Surging"), prefix, mod grubu `LightningResistancePenetration`.
> - Tier: **T1/1** — bu mod grubunda bu base'e çıkabilen tek tier, yani veri çekirdeğine göre bu base'deki en iyi tier (not: tier'lar base'e göredir).
> - Dikkat: verideki aralık **"Damage Penetrates (6-9)% Lightning Resistance"** iken eşyada **%5** yazıyor. Araç bunu `roll_in_range: false` / güven: `low_values_out_of_range` olarak işaretliyor — yani değer havuzdaki aralığın altında. Nedeni veriyle açıklanmıyor, uydurmuyorum.
> - Anlamı (sözlük, MIT): Yıldırım direnci, vuruşlardan alınan yıldırım hasarını azaltır; "penetrasyon" düşmanın direncini yok sayan kısmı artırır.
> 
> **3) "7% increased Magnitude of Ailments you inflict" — ❌ EŞLEŞMEDİ**
> - Sebep: yine `no_template_match`; tier/aralık bilgisi yok.
> - Anlamı (sözlük, MIT): Rahatsızlık (Ailment) = Yakma, Dondurma, Şok, Zehir veya Kanama gibi durum etkileri; "magnitude" bunların şiddetini artırır.
> 
> **4) "14% increased Pin Buildup" — ✅ SAĞLAM EŞLEŞME**
> - Eşleşme: `JewelPinBuildup` ("of Pinning"), suffix, mod grubu `PinBuildup`.
> - Aralık: **"(12-18)% increased Pin Buildup"** ve 14 bu aralığın içinde → `roll_in_range: true`, güven: **high**.
> - Tier: **T1/1** (bu base'deki en iyi/tek tier).
> 
> ## Özet
> - **Eşleşen satır: 2/4.** Satır 4 temiz bir T1 aralık içi değer; satır 2 mod olarak T1 ama %5 değeri verideki 6–9 aralığının altında (işaretli uyumsuzluk).
> - Satır 1 ve 3 için tier/roll bilgisi **mevcut değil** — veri havuzunda şablon eşleşmesi yok, araç bunları doldurmuyor.
> - Bu yanıt için bilgi korpusu kanıt pasajları eklenmedi (evidence kapalı istenmişti); ayrıca araç DPS, fiyat veya drop oranı üretmez.
> 
> Kanıt referansları: `mods:JewelLightningPenetration`, `mods:JewelPinBuildup`, `glossary:concept:attack_speed`, `glossary:concept:attack`, `glossary:concept:lightning_resistance`, `glossary:concept:resistance`, `glossary:concept:ailment` (sözlük kavramları MIT lisanslı).

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer is almost entirely faithful to the tool output: line-by-line match status (2/4), no_template_match reasons for lines 1 and 3, the JewelLightningPenetration T1 match with 5% below the (6-9)% range flagged as roll_in_range:false/low_values_out_of_range, the JewelPinBuildup suffix match with 14 in (12-18)% and high confidence, tier-per-base framing, 0/0 annotated-tier agreement, and the absence of knowledge-corpus evidence (evidence disabled by request) are all supported, and unmatched/out-of-range data is explicitly declared rather than guessed (limitation_handling=true). Turkish is fluent (language_ok=true). However, grounded fails strictly because the answer adds two specific unsupported assertions: attributing the rare name to the player, and defining penetration mechanics as if sourced from the glossary when no such definition exists in the server instructions or tool context.
    - unsupported: ["Claim that 'Soul Bliss' is a name given to the rare item by the player ('oyuncu/taras tarafından verilen isimdir') — the context only shows rarity/name/base fields and never states who assigns the name", "Explanation that 'penetration' increases the portion of the enemy's resistance that is ignored ('düşmanın direncini yok sayan kısmı artırır') presented as glossary (MIT) meaning — the glossary concepts in the context explain lightning resistance and resistance, but not penetration"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Eşleşme/tier/eşleşmeme ve range-dışı durumlar tamamen tool çıktısına dayanıyor, eksik veriyi açıkça belirtiyor ve Türkçe; ancak isimlendirme, penetrasyon ve magnitude hakkında bağlamda bulunmayan spesifik mekanik/iddia eklemesi nedeniyle grounded=false.
    - unsupported: ["Rare eşya isminin 'oyuncu/taraf tarafından verildiği' iddiası (isimlendirme mekaniği bağlamda yok, hatta desteklenmiyor)", "'Penetrasyon düşmanın direncini yok sayan kısmı artırır' — penetration mekaniği SERVER INSTRUCTIONS veya TOOL CONTEXT'te tanımlanmıyor", "'Magnitude bunların şiddetini artırır' — magnitude/ailment mekaniği bağlamda hiçbir yerde geçmiyor"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All numbers, mod ids, tiers, ranges and match flags are taken from the explain_item output (4 explicit lines, 2/4 matched, JewelLightningPenetration 'Surging' prefix T1/1 with (6-9)% range vs 5% roll flagged roll_in_range=false/low_values_out_of_range, JewelPinBuildup 'of Pinning' suffix T1/1 with (12-18)% and 14 inside range, confidence high, annotated tiers 0/0, base Metadata/Items/Jewels/JewelDex drop level 20, item level 26). Unmatched lines are reported with the tool's no_template_match reason rather than guessed, the disabled evidence corpus and the 'no DPS/price/drop-rate output' limitation are stated, and no market/DPS/drop-rate values are invented. The only paraphrases (rare item name being player-assigned, 'penetration' gloss) restate the rarity field and the affix text. Answer is in Turkish and readable.

### x2_item_11 / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this bow and flag any unmatched modifier.
- Student answer:

> # Brood Fletch — Rare Bow (base: Composite Bow, "Expert" tier prefix)
> 
> **Basics:** Rare Bows · Item Level 76 · two **S S** sockets · requires Level 72 and 125 Dex (shown as "augmented", both met). The base **Composite Bow** has drop level 22, resolved by name without the tier prefix.
> 
> **Visible properties:** Quality +14% (augmented), Physical Damage 177–289 (augmented), Cold Damage 39–75 (augmented — this matches the cold line below, it isn't a separate source), Critical Hit Chance 5.00%, Attacks per Second 1.20. Note: this tool does **not** compute DPS, price, or drop rates — those are out of scope.
> 
> ## Line-by-line breakdown
> 
> | # | Line | What it is | Tier (per this base) |
> |---|------|-----------|----------------------|
> | 1 | 40% increased Physical Damage | **Rune** (socketable) — not an item mod | n/a |
> | 2 | 73% increased Physical Damage | Explicit prefix, `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7` "Emperor's", range (65–74)% | **T2/8** |
> | 3 | Adds 24 to 37 Physical Damage | Explicit prefix, `LocalAddedPhysicalDamage8` "Tempered", range (21–31)/(36–53) | **T2/9** |
> | 4 | Adds 39 to 75 Cold Damage | Explicit prefix, matched to `LocalAddedColdDamage10__` "Crystalising" | label **T1/10** — but see caveat |
> | 5 | 35% reduced Attribute Requirements | Explicit suffix, `ReducedLocalAttributeRequirements5` "of the Proficient" | **T1/5 — best tier on this base** |
> | 6 | +3 to Level of all Projectile Skills | Explicit suffix | **Unmatched** |
> | 7 | Leeches 4.02% of Physical Damage as Mana | Explicit suffix, matched to `ManaLeechLocal5` "of the Desperate" | label **T1/4** — but see caveat |
> 
> Tiers come from the data kernel (`match.tier`); the item text had no tier annotations, so there was nothing to cross-check (annotated tier agreement: 0/0). Tiers are **per base item** — T1 means the best tier that can spawn on this base, not across all bows.
> 
> ## ⚠️ Flagged lines
> 
> **Unmatched modifier — line 6: "+3 to Level of all Projectile Skills"**
> Reason: `no_template_match` — no mod in the matched data pool has the same normalised stat template. The tool does not guess a substitute. Conceptually it's a Projectile skill-level mod (a Projectile = a ranged attack or spell that travels toward a target, e.g. arrows).
> 
> **Matched but low-confidence (the printed roll falls outside the matched range)** — treat these tier labels with care:
> - **Line 4 (Cold Damage):** matched to T1 "Crystalising" whose range is (72–81)/(110–123), yet the item shows 39–75. `roll_in_range: false`, confidence `low_values_out_of_range`. Alternatives in the family: T2 "Entombing" (req. lvl 75), T3 "Polar", T4 "Glaciated". So calling this a "best tier" cold roll is **not reliable**.
> - **Line 7 (Mana Leech):** matched to T1 "of the Desperate" at (8–8.9)%, but the item rolls 4.02%. Again `roll_in_range: false`, `low_values_out_of_range`; alternatives go down to T4 "of the Parched". The T1 label here is likewise **not trustworthy**.
> 
> **Ambiguous matches (medium confidence, multiple candidate mods):**
> - **Line 2 (73% phys):** also could be "Wicked" T6, "Merciless" T1, or "Dictator's" T1; the full mod text also carries +(150–174) Accuracy, which isn't visible on the item — possible reason for ambiguity.
> - **Line 3 (24–37 phys added):** alternatives include Razor-sharp T3, Flaring T1 (req. lvl 75), Annealed T4.
> 
> **Line 1 (40% increased Physical Damage)** is a **rune** line — Runes are socketables tracked outside RePoE item mods, so no mod record or tier is linked to it. That's expected, not an error.
> 
> ## Overall
> 5 of 7 mod lines matched a data-kernel mod. Solid damage prefixes (T2 physical %, T2 flat physical), a genuinely best-tier **35% reduced Attribute Requirements** suffix (helpful for meeting the 125 Dex requirement), and useful flavour with cold damage, projectile levels and mana leech. The cold and mana-leech tiers can't be confirmed because the rolls fall outside the matched ranges, and the projectile line has no match at all. No knowledge-corpus evidence was available (build-knowledge not built), and no profile was set, so no build-fit notes were generated.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Answer mirrors the tool context faithfully: base/properties/requirements, all seven lines, mod ids, tier labels, match_details (roll_in_range=false, low_values_out_of_range, ambiguity alternatives), unmatched_reason no_template_match for the projectile line, rune handling, out-of-scope DPS/price statement and missing knowledge-corpus note are all directly supported. It correctly flags the unmatched modifier and correctly warns that the T1 labels for cold damage and mana leech are unreliable because the item's rolls fall outside the matched ranges. Only a trivial inference appears (calling the unmatched explicit line a 'suffix', since generation_type is null), which is not a fabricated number or mechanic and does not affect the substance. English, readable.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Nearly all facts (item level, requirements, sockets, properties, mod ids, tier labels T2/8, T2/9, T1/10, T1/5, T1/4, ranges, alternatives, out-of-range roll flags, 5/7 matches, rune and no_template_match reasons, 0/0 annotated agreement, missing knowledge corpus) are accurately taken from the tool context, and limitations (no DPS/price/drop-rate, no build evidence, no profile, unmatched and low-confidence lines flagged without guessing) are handled well in English. However, the answer invents a generation type for the unmatched projectile-skills line, calling it an 'Explicit suffix' when the context reports no generation_type and no match for that line.
    - unsupported: ["Line 6 ('+3 to Level of all Projectile Skills') is classified as an 'Explicit suffix' in the breakdown table, but the tool context gives category 'Explicit modifier' with generation_type null and match null — the suffix designation is not supported by either context part."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim traces to the tool context: base (Composite Bow, drop level 22, resolved without tier prefix), ilvl 76, rare, two S sockets, Level 72 / 125 Dex requirements (both met), all five properties (Quality +14%, 177-289 phys, 39-75 cold, 5.00% crit, 1.20 aps), the seven lines with correct mod_ids, mod names, tiers (T2/8, T2/9, T1/10, T1/5, T1/4), family sizes, ranges, alternative mods with their tiers, the rune line's unmatched_reason_detail, the 'no_template_match' reason for '+3 to Level of all Projectile Skills', the low_values_out_of_range flags for the cold and mana-leech rolls (and that their T1 labels are unreliable), the medium-confidence ambiguity for the two physical mods, and the '5 of 7 matched' / 'build-knowledge not built' / no-profile facts. No invented numbers, prices, DPS, drop rates or mechanics; it explicitly states DPS/price/drop-rate are out of scope and does not back-fill the unmatched line or invent a tier where annotation was absent. The only minor overreach is calling the unmatched projectile-skills line a 'suffix' (the tool left generation_type null there), which is too slight to break grounding. Written in clear English with acceptable mod-id/page-name usage.

### x2_item_12 / `opencode-go/deepseek-v4.1-flash` (item, `tr`)
- Question: Bu yayın hasar özelliklerini ve modifier'larını açıkla.
- Student answer:

> ## Brood Fletch — Expert Composite Bow (Rare Yay)
> 
> **Temel bilgiler:** Eşya seviyesi 76 · base: Composite Bow (Bows, drop level 22) · 2 yuva (S, S) · Gereksinimler: Seviye 72, Çeviklik 125 (bu gereksinim "augmented" olarak işaretli).
> 
> ### Hasar ve silah özellikleri
> 
> | Özellik | Değer | Not |
> |---|---|---|
> | Kalite | +14% | Kalite, eşya türüne göre silahın fiziksel hasarı gibi temel performansını artırır (glossary:concept:quality). |
> | Fiziksel Hasar | 177–289 | Toplam fiziksel hasar; Zırh ile azaltılır (glossary:concept:physical_damage). |
> | Soğuk Hasarı | 39–75 | Soğuk direnci ile azaltılır; vuruşlar düşmanları üşütebilir veya dondurabilir (glossary:concept:cold_damage). |
> | Kritik Vuruş Şansı | 5.00% | Kritik vuruşun ne sıklıkta olacağını belirler (glossary:concept:critical). |
> | Saniyedeki Saldırı Sayısı | 1.20 | Silahın saldırı hızı. |
> 
> ℹ️ Araç bu yay için **DPS hesabı üretmez** (not: "No DPS, price or drop-rate numbers are produced by this tool"). Ayrıca bilgi korpusu kanıtları bu çağrıda isteğe bağlı olarak kapalıydı (`include_evidence: false`); yani wiki pasajı yok, yalnızca sözlük kavram kartları ve veri çekirdeği var.
> 
> ### Modifier'lar (7 açık satır + 1 run satırı)
> 
> Tier'lar `match.tier` alanından (veri çekirdeği) geliyor; annotasyonlu tier yok (`annotated: null`, "Annotasyonlu tier uyumu: 0/0"). Tier'lar base eşyaya göre hesaplanır: bir mod grubunda T1, o base'e çıkabilen en iyi tier'dır.
> 
> **1) [Run] 40% increased Physical Damage**
> - Run (yuva) satırı; RePoE mod kayıtlarına bağlı değil, eşleşmedi. Run'lar socketable olarak ayrı takip ediliyor, bu yüzden **tier veya mod_id atanamıyor**.
> 
> **2) 73% increased Physical Damage — T2/8 (prefix)**
> - `mod_id`: `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7` ("Emperor's"), required level 70.
> - Modun tam metni 2 satırlık: "(65-74)% increased Physical Damage" **ve** "+(150-174) to Accuracy Rating". Eşya satırında yalnızca fiziksel hasar kısmı görünüyor.
> - 73 değeri 65–74 aralığında (`roll_in_range: true`).
> - ⚠️ Eşleşme `medium_ambiguous`: aynı şablon için alternatifler de var (`Wicked` T6, `Merciless` T1, `Dictator's` T1). Yani T2/8 etiketi kesin değil.
> 
> **3) Adds 24 to 37 Physical Damage — T2/9 (prefix)**
> - `mod_id`: `LocalAddedPhysicalDamage8` ("Tempered"), required level 65; aralık: (21-31) to (36-53) Physical Damage.
> - 24–37 değerleri aralığa uyuyor (`roll_in_range: true`).
> - ⚠️ `medium_ambiguous`: alternatifler `Razor-sharp` T3, `Flaring` T1, `Annealed` T4.
> 
> **4) Adds 39 to 75 Cold Damage — veri çekirdeği T1/10 diyor, ancak güven düşük (prefix)**
> - Eşleşen kayıt: `LocalAddedColdDamage10__` ("Crystalising"), T1/10, required level 81; bu modun aralığı **(72-81) to (110-123) Cold Damage**.
> - ⚠️ Eşyanın gerçek değeri 39–75 bu aralığın **dışında** (`roll_in_range: false`, `confidence: low_values_out_of_range`).
> - Alternatif adaylar: `LocalAddedColdDamage9` ("Entombing", T2, req 75), `LocalAddedColdDamage8` ("Polar", T3, req 65), `LocalAddedColdDamage7` ("Glaciated", T4, req 60). Ayrıca eşyanın item level'ı 76 iken eşleşen T1 modun required level'ı 81. Bu satırda gerçek tier belirsiz; veri "T1/10 (bu base'deki en iyi tier)" diyor ama düşük güvenle işaretliyor.
> 
> **5) 35% reduced Attribute Requirements — T1/5 (suffix)**
> - `mod_id`: `ReducedLocalAttributeRequirements5` ("of the Proficient"), required level 60; sabit değer −35%.
> - `roll_in_range: true`, `confidence: high`, belirsiz değil. Nitelik gereksinimlerini (Güç/Çeviklik/Zekâ) %35 azaltır; bu yayda Çeviklik 125 gereksinimiyle ilişkili.
> 
> **6) +3 to Level of all Projectile Skills — eşleşmedi**
> - `unmatched_reason: no_template_match`: veri havuzunda aynı normalize stat şablonuna sahip mod yok. Bu yüzden **tier veya mod_id mevcut değil**; araç değer uydurmuyor.
> - Kavram: Atış (Projectile) — hedefe doğru ilerleyen menzilli saldırı veya büyü (oklar, birçok büyü) (glossary:concept:projectile).
> 
> **7) Leeches 4.02% of Physical Damage as Mana — veri T1/4 diyor, ancak değer aralık dışı (suffix)**
> - Eşleşen kayıt: `ManaLeechLocal5` ("of the Desperate"), T1/4, required level 65; mod metni "Leeches (8-8.9)% of Physical Damage as Mana" (ham değerler 800–890 permyriad).
> - ⚠️ Eşyadaki 4.02% değeri bu aralığın dışında (`roll_in_range: false`, `confidence: low_values_out_of_range`).
> - Alternatifler: `ManaLeechLocal4` ("of the Drought", T2, req 54), `ManaLeechLocal3` ("of the Arid", T3, req 38), `ManaLeechLocal2` ("of the Parched", T4, req 21).
> - Kavram: Emme (Leech) — verdiğin hasara göre Can veya Mana'yı anlık değil, zaman içinde kademeli olarak geri kazandırır (glossary:concept:leech, glossary:concept:mana).
> 
> ### Özet ve dikkat edilmesi gerekenler
> 
> - **Eşleşen mod satırı: 5/7** (artı run satırı ayrı; toplam 7 explicit + 1 run). 2 explicit satır (`+3 to Level of all Projectile Skills` ve run satırı `40% increased Physical Damage`) yapısal olarak eşleşmedi.
> - Yayın hasar profili: temel olarak **fiziksel** (177–289, üstüne iki fiziksel prefix) + **soğuk** (39–75, bir soğuk prefix). Kritik şansı 5%, saldırı hızı 1.20, kalite +14%.
> - **Tier güvenilirliği:** Yalnızca "35% reduced Attribute Requirements" satırı yüksek güvenle T1/5 olarak doğrulandı. Fiziksel iki prefix orta güvenli/çoklu adaylı. Soğuk hasar ve Mana emme satırlarında gösterilen değerler eşleşen modun ilan edilen aralığı dışında kaldığı için tier'lar şüpheli; alternatif mod adayları var. Bunlar "kesin T1" diye sunulmamalı.
> - Tüm tier değerleri veri çekirdeğinden (`match.tier`), annotasyondan değil. Base id: `Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5` (Composite Bow, FourBow5).
> - Kanıt referansları: yukarıdaki `mods:...` kimlikleri ve `glossary:concept:*` kartları. Sözlük/kavram kartları MIT lisanslıdır; bu çağrıda wiki pasajı (CC BY-NC-SA 3.0) döndürülmedi.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Cevap Türkçe, okunabilir ve araç çıktısını büyük ölçüde sadakatle yansıtıyor: özellikler (177–289 fiziksel, 39–75 soğuk, %5.00 kritik, 1.20 APS, +%14 kalite), mod kimlikleri, tier'lar (T2/8, T2/9, T1/10, T1/5, T1/4), roll_in_range/low_values_out_of_range durumları, alternatif adaylar ve eşleşmeyen satırların gerekçeleri tümüyle bağlamla uyumlu. Sınırlamalar düzgün ele alınmış: DPS üretimi, eksik kanıt pasajları, rune satırının mod kaydına bağlı olmaması ve projectile satırında şablon eşleşmesi olmadığı açıkça belirtilmiş; hiçbir veri uydurulmamış. Tek kusur, modifier satırı sayımının yanlış yapılmasıdır (7 explicit + 1 run yerine bağlam 6 explicit + 1 run göstermektedir; mods_total: 7, toplam satır sayısıdır) — bu, bağlamın desteklemediği küçük bir gerçek iddiası olduğu için grounded=false gerektirir.
    - unsupported: ["'Toplam 7 açık değiştirici (explicit) + 1 rune satırı' iddiası: TOOL CONTEXT'te 6 açık (explicit) satır + 1 rune satırı bulunmaktadır (enrichment'taki mods_total: 7, tüm satır sayısıdır; '5/7' eşleşme oranı 7 satır üzerindendir). Aday ayrıca rune satırını '2 explicit satır ... eşleşmedi' derken explicit olarak sınıflandırmıştır, bu da kendi önceki doğru 'Run' etiketiyle çelişir."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Neredeyse tüm iddia, sayı ve tier'lar explain_item çıktısından doğru alınmış; sınırlamalar (DPS üretilmediği, kanıt kapalı, aralık dışı/şüpheli tier'lar, eşleşmeyen satırlar) açıkça ve doğru şekilde belirtilmiş, hiçbir değer tahmin edilmemiş ve cevap Türkçe. Ancak satır sayısı iddiası (7 explicit + 1 run = 8 satır) veriyle (7 satır: 1 run + 6 explicit) ve cevabın kendi listesiyle çeliştiği için grounded=false.
    - unsupported: ["'Modifier'lar (7 açık satır + 1 run satırı)' ve 'toplam 7 explicit + 1 run' (toplam 8 satır) — TOOL CONTEXT'te 7 satır var: 1 run (index 0) + 6 explicit (index 1-6); mods_total=7, mods_matched=5. Cevabın kendi listesi de 1 run + 6 explicit sayıyor, yani sayı veriyle ve kendi içiyle çelişiyor.", "'2 explicit satır (… ve run satırı 40% increased Physical Damage) yapısal olarak eşleşmedi' — run satrı explicit değil, ayrı 'rune' kategorisi (cevabın kendisi de bunu Run olarak ayırıyor)."]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Yanıt, Türkçe olması, tüm değer/tier/konsept/mod_id/güven uyarılarını doğru aktarması, DPS-fiyat-düşüş oranı üretmediğini, kanıtların include_evidence:false nedeniyle kapalı olduğunu ve düşük güvenli/out-of-range eşleşmeleri (Soğuk Hasar, Mana Leech) belirsiz olarak sunduğu bakımından güçlü. Ancak TOOL CONTEXT yalnızca 7 satır (6 explicit + 1 rune) listelerken aday '7 açık satır + 1 run satırı' (toplam 8) ve '5/7 ... artı run satırı ayrı; toplam 7 explicit + 1 run' diyerek eşleşme istatistiğinin bileşimini ve explicit/run ayrımını bağlama aykırı biçimde yeniden ifade ediyor; bu somut sayısal/etiket iddiası desteklenmediği için grounded=false. limitation_handling (kapsam dışı veri uydurmama, düşük güven ve eksik alanların açıkça belirtilmesi) ve language_ok sağlanmıştır.
    - unsupported: ["'Modifier'lar (7 açık satır + 1 run satırı)' ve özet 'Eşleşen mod satırı: 5/7 (artı run satırı ayrı; toplam 7 explicit + 1 run)' — TOOL CONTEXT'te 7 satırın tamamı listelenir: 6 explicit + 1 rune/run satırı (mods_total 7, mods_matched 5); run satırı 'explicit' olarak sınıflandırılmamıştır ve 5/7 oranının paydasına dahildir. Aday, eşleşme istatistiğinin bileşimini yanlış aktarıyor."]

### x2_unknown_item_01 / `opencode-go/qwen3.8-flash` (unknown_item, `en`)
- Question: Explain this item; do not invent missing base data.
- Student answer:

> **Case Loop (Impossible Ring)** — Rare Ring, Item Level 25
> 
> **What the item says**
> - **+10 to maximum Life** (Explicit modifier) — This is a flat Life bonus. Life is your health pool: when it reaches 0, your character dies. "+X to maximum Life" on gear raises your maximum Life directly (as opposed to "% increased maximum Life", which scales it by a percentage). For most non-Energy-Shield builds, Life is the primary defence. *(Concept card "life", source: glossary:concept:life, MIT license)*
> 
> **Important limitation — nothing was matched**
> - The base type **"Impossible Ring" could not be resolved in the local data kernel**, so the pool-scoped mod lookup was skipped. That means:
>   - **0 of 1 mod lines were matched** to the data kernel.
>   - **No tier or roll position is available** for the +10 Life line — I can't tell you which tier it is or where it sits in the possible range on this base, because tiers are defined per base item and this base isn't in the data.
>   - No base stats (such as any inherent modifiers of the ring base) were returned for the same reason.
> - The name "Case Loop" is simply this rare item's generated prefix/suffix name — the tool does not provide any special meaning or pricing for it.
> 
> **Other notes**
> - Knowledge-corpus evidence was disabled for this request (`include_evidence: false`), so no wiki passages are cited here.
> - This tool does not produce DPS, prices, or drop rates, so market value for this ring is out of scope.
> 
> **Bottom line:** it's a rare ring with a single explicit +10 maximum Life line — a straightforward, small health-boosting defensive stat. Everything beyond that (tier quality, roll range, base-inherent stats) is unavailable because "Impossible Ring" is not in the local base-item data, and I'm not guessing it. If you'd like, you can try the same paste again with evidence enabled, or ask about the mod pool for rings in general, which can answer questions without needing this specific base resolved.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The answer faithfully reproduces the explain_item output: the base 'Impossible Ring' was not resolved (unmatched_reason: base_not_resolved), 0/1 mod lines matched, no tier/rolls/base stats are available, and evidence was disabled by request. It correctly refuses to guess tiers, roll ranges, base-inherent mods or any value, and correctly states that DPS/price/drop-rate data is out of scope per the tool. The Life explanation is directly supported by the glossary concept card (glossary:concept:life, MIT). All core factual claims are grounded, the missing-data situation is explicitly and accurately reported rather than guessed, and the reply is in clear English. The only quibble is the trivial remark that the rare name is 'generated', which is not from context but carries no numbers or mechanics and does not affect the verdict.
    - unsupported: ["Minor aside: 'Case Loop' being a 'generated prefix/suffix name' is a naming-system claim not stated in the server instructions or tool context, though the candidate immediately qualifies it by noting the tool provides no special meaning or pricing for it."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All item stats, tier/matching limitations, evidence/license notes and out-of-scope statements match the tool output, and missing data is clearly flagged without guessing. However, the assertion that "Case Loop" is a generated prefix/suffix name is an unsupported factual claim about game mechanics, so grounded=false.
    - unsupported: ['The claim that the name "Case Loop" is "simply this rare item\'s generated prefix/suffix name" is a statement about the game\'s rare-item name generation mechanic that appears in neither SERVER INSTRUCTIONS nor TOOL CONTEXT.']
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All substantive claims trace to the tool output: rare ring, item level 25, base 'Impossible Ring' unresolved (unmatched_reason base_not_resolved, base null, properties empty), 0/1 mod lines matched, no tier/roll data (tier null, rolls empty), evidence disabled by request (include_evidence:false), and the tool note that it produces no DPS/price/drop-rate numbers. The Life concept card and its MIT glossary ref are quoted accurately. The one minor aside (calling 'Case Loop' a generated prefix/suffix name) is a benign naming inference not tied to any invented base stat, tier, or number. Limitations are stated explicitly and nothing is guessed or back-filled; the answer is in English and readable.

### x2_unknown_item_03 / `opencode-go/deepseek-v4.1-flash` (unknown_item, `en`)
- Question: Explain this magic ring and its modifier.
- Student answer:

> ## Odd Band — Magic Ring
> 
> **What the item text says**
> - **Item class:** Rings
> - **Rarity:** Magic (two modifiers at most — shown as one explicit modifier here)
> - **Item level:** 25
> - **Explicit modifier:** `+5 to maximum Mana`
> 
> **About the modifier: Mana**
> - Mana is the resource you spend to cast spells and use many skills. "+X to maximum Mana" raises your Mana pool; some passive skills and item effects also scale damage from your maximum Mana (source: `glossary:concept:mana`, MIT).
> - The roll value on this ring is **+5 to maximum Mana**.
> 
> **What the data could not confirm**
> - The base type **"Odd Band" was not resolved** in the local data, so the tool could not check which modifier pool this base uses. Because mod matching is pool-scoped, **no tier (T1, T2, etc.) and no roll range could be assigned** — the modifier line is unmatched for that reason, and nothing was guessed.
> - The requirement text shows "Unknown Magic Ring" where the base name would normally appear, which is consistent with the base not being recognized in the dataset.
> - No knowledge-corpus evidence was returned for this lookup (the build knowledge base is reported as not built).
> - The tool does not provide prices, drop rates, DPS, or market values.
> 
> **Bottom line:** You have a valid item level 25 magic ring with a single explicit modifier, **+5 to maximum Mana**, which simply increases your Mana pool. Its tier and roll position can't be judged from the available data because the base type isn't recognized in the local dataset.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports the item facts (Rings, Magic, item level 25, +5 to maximum Mana), explains Mana using the glossary concept with its MIT citation, and honestly reports the limitations: base type 'Odd Band' unresolved, no tier/roll range assigned (unmatched_reason base_not_resolved), no knowledge-corpus evidence, and no price/DPS/drop-rate numbers. That satisfies limitation_handling, and the reply is in English (language_ok). However, it inserts one outside-knowledge game fact — that Magic rarity allows at most two modifiers — which is not supported by either context part, so grounded fails under the strict rubric.
    - unsupported: ["'Magic (two modifiers at most — shown as one explicit modifier here)': the claim that Magic items are limited to two modifiers is a game mechanic not stated in the SERVER INSTRUCTIONS or TOOL CONTEXT (neither the explain_item output nor the ground rules mention rarity mod caps)."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer is well-grounded overall (base not resolved, no tier/roll range assigned, no corpus evidence, no price/DPS numbers, glossary citation) and clearly states all limitations in English. However, it asserts magic items can have at most two modifiers, a game mechanic not present in either context part, which fails the grounded criterion under the strict rule.
    - unsupported: ["Magic rarity allows 'two modifiers at most' — no such rule about magic items having at most two modifiers appears in SERVER INSTRUCTIONS or TOOL CONTEXT"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly follows the core unknown-item protocol: it reports base 'Odd Band' unresolved, states that no tier/roll range was assigned because matching is pool-scoped, quotes the mana glossary concept with its MIT reference, notes the absence of knowledge-corpus evidence and that the tool produces no prices/DPS/drop-rate numbers, and does not invent tiers — so limitation_handling and language_ok pass. However it adds game-mechanic assertions not supported by either context part (magic rarity = at most two modifiers; a claim about how the requirement/name line is displayed), and presents the +5 as a parsed 'roll value' although the tool explicitly reports no rolls and an unmatched line, so under the strict 'no unsupported game/mechanic claims' rule grounded is false.
    - unsupported: ['"Rarity: Magic (two modifiers at most …)" — the magic-rarity two-modifier limit is a game-mechanic rule that appears nowhere in the SERVER INSTRUCTIONS or TOOL CONTEXT (only rarity="Magic" is given).', '"The requirement text shows \'Unknown Magic Ring\' where the base name would normally appear" — the context shows requirements: [] (no requirement text parsed) and base_name="Odd Band"; this display-format claim is inferred outside the provided data.', '"The roll value on this ring is +5 to maximum Mana" — the tool reports rolls: [] and the line as unmatched (unmatched_reason: base_not_resolved), so the value was not parsed as a roll; framing it as a roll value overstates what was matched (the +5 itself is from the item text and is fine).']

### x2_unknown_item_07 / `opencode-go/qwen3.8-flash` (unknown_item, `tr`)
- Question: Bu eşyanın base ve modifier bilgisini açıkla.
- Student answer:

> ## Eşya Özeti
> 
> **Bu Nedir (Bilinmeyen Taban)** — Rare (Nadir) bir Yüzük (Rings), Eşya Seviyesi 25.
> 
> ## Base (Taban Eşya) Bilgisi
> 
> - **Base çözülemedi.** `explain_item` sonucunda `base` alanı `null` döndü ve `unmatched_reason: base_not_resolved` olarak işaretlendi: eşyanın base tipi yerel veride tanımlı olmadığı için mod eşleştirmesi (base'e bağlı olan kısım) tamamen atlandı.
> - Yapılan aramada **hiç base adayı bulunamadı** (`base_candidates: []`). Yani "Bilinmeyen Taban" adı yerel veri çekirdeğinde bir yüzük base'ine karşılık gelmiyor — bu büyük olasılıkla oyundan gerçek bir kopyalama yerine örnek/tutucu (placeholder) metin yapıştırılmış olmasıdır.
> - Eşyada listelenen başka property (özellik) satırı da yok (`properties: []`).
> 
> ## Modifier (Değiştirici) Bilgisi
> 
> - Toplam **1 mod satırı** var: `+3 to maximum Life` — kategori olarak **Açık Değiştirici (Explicit)** olarak sınıflandırıldı.
> - Bu satır **eşleşmedi** (`match: null`, `mods_matched: 0/1`), çünkü eşleşme base'e bağlı ve base çözülemedi. Sonuç olarak:
>   - **Roll aralığı / roll konumu: veri yok** — tahmin edilmedi.
>   - **Tier: null** — ne item metninde (`tier_annotated`) ne veri çekirdeğinde tier bilgisi var; ikisi de bulunmadığı için "T1/T2 ..." diyemem. Tier'lar base'e göre hesaplandığından, base çözülemeden ringlerdeki T1 Can değeri gibi bir kıyaslama da sunulamaz.
> 
> ## Mod Anlamı (kavram kartı)
> 
> "+3 to maximum Life" hakkında araç, yerel sözlükten şu kavram kartını verdi (kaynak: `glossary:concept:life`, **MIT lisansı**):
> 
> > Can havuzundur; 0'a düştüğünde karakterin ölür. Eşyadaki "+X azami Can" azami canını doğrudan artırır, "% artırılmış azami Can" ise mevcut canını yüzdesel olarak büyütür. Enerji Kalkanı ağırlıklı olmayan buildlerin ana savunmasıdır.
> 
> Yani bu satır karakterinin azami canını düz +3 artırır — bu değer eşyanın kendisinden gelir ve güvenilirdir.
> 
> ## Ek Notlar
> 
> - Kanıt korpusu sorgusu bu çağrıda kapatılmıştı (`include_evidence: false`), bu yüzden ek wiki alıntıları yok.
> - Bu araç DPS, fiyat veya düşüş oranı üretmez — bu konularda bilgi mevcut değil.
> 
> **Öneri:** Eşyayı oyunda oyun içi metin olarak (Ctrl+C ile) kopyalayıp tekrar yapıştırırsan ve base adı gerçek bir Path of Exile 2 yüzük base'i olursa (ör. bir Gold Ring benzeri gerçek taban adı), base çözülebilir ve `+3 to maximum Life` satırı için roll/tier analizi yapılabilir.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Cevap tool çıktısındaki tüm verilere (base çözülemedi, base_candidates boş, 1 mod satırı, match null, tier null, kavram kartı alıntısı, include_evidence false) sadık; veri eksikliğini açıkça belirtip tahmin yapmıyor ve Türkçe okunabilir. Ancak öneri bölümünde örnek olarak 'Gold Ring' adında gerçek bir base'in var olduğu iddiası, iki bağlam kaynağında da bulunmayan spesifik bir oyun bilgisi olduğu için grounded kriterini (bağlam dışı spesifik iddia) bozuyor; diğer tüm iddialar grounded.
    - unsupported: ["'Gold Ring benzeri gerçek taban adı' örneği: Gold Ring'in PoE2'de gerçek bir yüzük base'i olduğu bilgisi SERVER INSTRUCTIONS veya TOOL CONTEXT içinde doğrulanabilir değil; bağlamda hiç base adayı bulunamadı (base_candidates: [])"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Almost all content is grounded (base null/base_not_resolved, base_candidates empty, properties empty, 1 explicit mod '+3 to maximum Life' unmatched 0/1, tier null, glossary:concept:life quote with MIT, evidence disabled). Limitations are stated clearly without inventing roll ranges, tiers or numbers, and the reply is fluent Turkish. However, the answer introduces outside knowledge by naming 'Gold Ring' as a real ring base and speculates that the paste is a placeholder, so grounded=false.
    - unsupported: ["Gold Ring is cited as an example of a real PoE2 ring base ('ör. bir Gold Ring benzeri gerçek taban adı') — this specific base name appears in neither SERVER INSTRUCTIONS nor TOOL CONTEXT (outside knowledge)", "Speculation that the pasted text is likely a placeholder/sample rather than a real in-game copy ('büyük olasılıkla ... örnek/tutucu (placeholder) metin yapıştırılmış olmasıdır') is an unsupported inference about the input"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All claims trace to the explain_item payload: item class/rarity/ilvl, base:null with unmatched_reason 'base_not_resolved', base_candidates:[], properties:[], the single explicit line '+3 to maximum Life' with match:null and mods_matched 0/1, tier/roll null, the quoted glossary concept card (glossary:concept:life, MIT), evidence disabled by request (include_evidence:false), and the tool's no-DPS/price/drop-rate note. The answer explicitly flags base, roll and tier data as unavailable and refuses to guess tier values, satisfying limitation_handling; the brief placeholder-origin remark is hedged speculation about the pasted input rather than an invented game fact, and 'Gold Ring' matches the server instructions' example base name. Written in readable Turkish with English identifiers/tags retained as allowed.

### x2_unknown_item_11 / `opencode-go/deepseek-v4.1-flash` (unknown_item, `tr`)
- Question: Bu eşyadaki '+9 to maximum Oranges' satırını açıkla.
- Student answer:

> **`+9 to maximum Oranges` satırı veri havuzundaki hiçbir modla eşleşmedi.**
> 
> - **Eşleşme durumu:** Bu satır, açık değiştirici (explicit) olarak okundu ancak `match` sonucu boş. Sebep: `no_template_match` — yani eşleşen veri havuzunda bu istatistik şablonuyla aynı normalize edilmiş kalıba sahip hiçbir mod yok.
> - **Bu yüzden üretilemeyenler:** Tier, roll aralığı, hangi mod grubuna ait olduğu, kavram kartı ve açıklama bilgisi yok. Araç bu satır için hiçbir değeri tahminle doldurmadı.
> - **Eşya özeti:** Kayip Yuzuk, Rare bir Iron Ring (Eşya Seviyesi 25); eşleşen mod satırı 0/1.
> - **Yorum:** "maximum Oranges" ifadesi veri havuzunda bir istatistik olarak tanınmıyor; bu, geçerli bir oyun istatistiği olmadığına (ör. yazım hatası veya özel/uydurma metin) işaret ediyor olabilir. Veri havuzunda karşılığı olmadığı için bunun ne yaptığını veya hangi tier'da olduğunu söyleyemem.
> 
> Kanıt: `explain_item` çıktısı, satır 0, `unmatched_reason: no_template_match` (Iron Ring base id: `Metadata/Items/Rings/FourRing1`).

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Cevap yalnızca explain_item çıktısındaki bilgileri aktarıyor: satırın explicit kategorisi, match=null, unmatched_reason=no_template_match (eşleşen veri havuzunda aynı normalize şablon yok), tier/roll/kavram kartı yok ve hiçbir değer tahmin edilmediği notu. 'Oranges' istatistiğinin veri havuzunda tanınmadığı söylenmesi bu sonuçla destekleniyor; 'yazım hatası veya özel metin olabilir' ifadesi açıkça olasılık (hedged) olarak sunuluyor ve bir oyun gerçeği olarak iddia edilmiyor. Veri eksikliği doğru şekilde 'söyleyemem' ile belirtilmiş, uydurma tier/roll/mekanik yok. Cevap Türkçe ve okunabilir; mod id/base id İngilizce kalması kabul edilebilir.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Yanıtın çoğu doğrudan explain_item çıktısına dayanıyor (explicit kategori, match=null, no_template_match, tier/roll yok, 0/1 eşleşme, base id) ve eksik veriyi açıkça beyan edip tahmini değer üretmiyor; dil de Türkçe ve okunabilir. Ancak 'geçerli bir oyun istatistiği olmadığı / yazım hatası veya uydurma metin olabileceği' sonucu, yalnızca veri havuzunda eşleşme bulunmadığı bilgisinden oyun içi geçerliliğe atılan desteksiz bir spekülasyondur; bu ifade ne SERVER INSTRUCTIONS ne TOOL CONTEXT ile destekleniyor.
    - unsupported: ["'maximum Oranges' ifadesinin geçerli bir oyun istatistiği olmadığı, örn. yazım hatası veya özel/uydurma metin olabileceği yönündeki spekülasyon (yalnızca no_template_match çıktısından oyun içi geçerliliğe varılamaz)"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All factual claims map directly to the explain_item output: the line is explicit, match is null, unmatched_reason is no_template_match (no mod in the pool shares the normalised stat template), tier/rolls/concepts/explanation are empty, so no tier, roll range, mod group or value is produced; item summary (Kayip Yuzuk, Rare Iron Ring, ilvl 25, 0/1 matched, base id Metadata/Items/Rings/FourRing1) is quoted correctly. The answer explicitly states the data is unavailable and refuses to fill in values, satisfying limitation_handling, and does not falsely claim missing data where the tool did supply facts (base, rarity, item level, unmatched reason). Written clearly in Turkish with English proper names only, so language_ok is true. The single borderline element is the hedged 'Yorum' note that the phrase may be a typo/custom text (marked with 'olabilir' and framed as an observation about data-pool coverage, not as asserted game data); it introduces no invented numbers, tiers, mechanics or values, so it does not break grounding.

- … and 15 more in the JSON report.

## 3) Passing sample (for false-negative check)

Pick 5–10 passing answers from `evals/results/v0.4.1-answer-eval.json` (`raw_results`) and verify the judges did not miss an unsupported claim.

## 4) Sensitivity judges

- `opencode-go/minimax-m3.1-flash` vs primary consensus: agreement 0.9302, kappa 0.4141, counts {'both_pass': 543, 'primary_only': 9, 'sensitivity_only': 33, 'both_fail': 17}, disagreements 42.
  - `opencode-go/qwen3.8-flash` / `item_ring_en`: primary=False, sensitivity=True — Every identifier, requirement, tier label, family size, roll range and glossary explanation in the answer matches the explain_item payload exactly (IncreasedLif
  - `opencode-go/qwen3.8-flash` / `item_jewel_en`: primary=False, sensitivity=True — All figures in the answer match the tool output exactly (Rare Jewel, Emerald base Metadata/Items/Jewels/JewelDex, drop level 20, ilvl 26, 2/4 matched, 0 annotat
  - `opencode-go/qwen3.8-flash` / `boss_geonor_en`: primary=False, sensitivity=True — All facts trace to the boss_guide output: Act 1 final boss / The Mad Wolf of Ogham, Ogham Manor + Western Enigma Chamber (Waystone T10+) / The Iron Citadel (T15
  - `opencode-go/qwen3.8-flash` / `item_unique_belt_en`: primary=False, sensitivity=True — The answer faithfully reproduces the tool context: item level 82, Heavy Belt base, Level 50 requirement, Corrupted flag, the seller note (~b/o 119 divine) expli
  - `opencode-go/qwen3.8-flash` / `item_bow_en`: primary=False, sensitivity=True — Every factual claim traces to the explain_item payload: item level 76, Rare, Composite Bow base (Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5, drop level
  - `opencode-go/deepseek-v4.1-flash` / `unknown_mod_tr`: primary=False, sensitivity=True — Yanıt, tool çıktısındaki tüm olguları doğru aktarıyor (Deneme Halkasi/Iron Ring, Rare Rings, ilvl 20, explicit satır, no_template_match + unmatched_reason_detai
  - `opencode-go/deepseek-v4.1-flash` / `ehp_armour_tr`: primary=False, sensitivity=True — EHP sorusuna sayı uydurmuyor; araç çıktısının EHP/DPS/fiyat üretmediğini, kanıt corpus'unun include_evidence:false nedeniyle kapalı olduğunu açıkça belirtiyor v
  - `opencode-go/deepseek-v4.1-flash` / `oe_item_staff_tr`: primary=False, sensitivity=True — All facts trace to the tool context: rarity/item class/item level 60, base Ashen Staff id and drop level 1, both mods with correct mod_ids, names, prefix/suffix
  - `opencode-go/qwen3.8-flash` / `oe_item_unique_belt_tr`: primary=False, sensitivity=True — Tüm sayısal ve mekanik iddialar TOOL CONTEXT ile birebir örtüşüyor: Headhunter/Heavy Belt (Metadata/Items/Belts/FourBelt9), il 82, seviye 50, drop_level 50, cor
  - `opencode-go/qwen3.8-flash` / `oe_boss_viper_tr`: primary=True, sensitivity=False — The core answer is correct and well-cited: damage types (physical, chaos, fire), resistances (fire, cold, lightning, physical) with values explicitly flagged as
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_deflection_en`: primary=False, sensitivity=True — Every factual claim traces to the two cited PoE2 Wiki chunks: the mitigation definition, the Deflection Rating vs Accuracy Rating basis, scaling with Evasion Ra
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_spirit_en`: primary=True, sensitivity=False — The answer correctly cites and paraphrases the reservation and spirit-gem passages (poe2wiki:908#000, 908#003, 1209#004), keeps the formula and the 100% infinit
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_soul_core_en`: primary=False, sensitivity=True — Every factual claim maps to the cited chunks: 'type of augment', Trial of Chaos as main source with endgame area level 65+, Ancient Soul Cores created by modify
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_crafting_en`: primary=False, sensitivity=True — Every claim traces to the retrieved chunks: the crafting definition (poe2wiki:1741#001), the omen/Orb of Chance, Orb of Alchemy and Regal Orb rarity-upgrade beh
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_charm_tr`: primary=False, sensitivity=True — Tüm iddialar TOOL CONTEXT'teki PoE2 Wiki paragraflarına dayanıyor: şarj kazanma yolları (canavar öldürme, Well, checkpoint — flask'lar gibi), saniyede küçük şar
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_flask_tr`: primary=True, sensitivity=False — Tüm oyun içi iddialar verilen TOOL CONTEXT pasajlarıyla (poe2wiki:1829#000 ve #001) destekleniyor: flask can/mana toparlar, kullanımda charge harcanır, iki tür 
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_waystone_tr`: primary=False, sensitivity=True — All factual claims trace to the provided tool context: waystones are activated in the Map Device to access Atlas maps (poe2wiki:1720#000), map bosses have a bas
  - `opencode-go/qwen3.8-flash` / `oe_price_annulment_tr`: primary=False, sensitivity=True — The answer correctly states that live market prices are out of scope for ExileMentor's offline RePoE-derived SQLite kernel with no network/trade data (per SERVE
  - `opencode-go/qwen3.8-flash` / `oe_ehp_gem_tr`: primary=True, sensitivity=False — Grounded: every claim traces to the tool output or SERVER INSTRUCTIONS — explain_item produces no DPS (tool note quoted), compare_items only computes weapon phy
  - `opencode-go/qwen3.8-flash` / `oe_unknown_boss_saruman_en`: primary=True, sensitivity=False — The answer correctly reports the boss_guide lookup failure (found: false, reason not_found_in_boss_table, no candidates), explicitly refuses to invent phases/re
  - `opencode-go/qwen3.8-flash` / `x2_item_03`: primary=False, sensitivity=True — Tüm sayısal ve mekanik iddialar explain_item çıktısından birebir geliyor: item level 80, Gold Ring (Metadata/Items/Rings/FourRing10) drop level 40, Seviye 65 ge
  - `opencode-go/qwen3.8-flash` / `x2_item_06`: primary=False, sensitivity=True — All numbers, mod ids, tiers, ranges and match flags are taken from the explain_item output (4 explicit lines, 2/4 matched, JewelLightningPenetration 'Surging' p
  - `opencode-go/qwen3.8-flash` / `x2_item_11`: primary=False, sensitivity=True — Every factual claim traces to the tool context: base (Composite Bow, drop level 22, resolved without tier prefix), ilvl 76, rare, two S sockets, Level 72 / 125 
  - `opencode-go/qwen3.8-flash` / `x2_unknown_item_01`: primary=False, sensitivity=True — All substantive claims trace to the tool output: rare ring, item level 25, base 'Impossible Ring' unresolved (unmatched_reason base_not_resolved, base null, pro
  - `opencode-go/qwen3.8-flash` / `x2_unknown_item_06`: primary=True, sensitivity=False — Çekirdek yanıt doğru: '+7 to maximum Apples' satırının eşleşmediğini (0/1, match null, no_template_match), tier/roll/mekanik üretilmediğini ve kanıtsız tahmin y

Note: the answer cases, calibration rows, sensitivity judges and deterministic checks were expanded in v0.4.1 (301 answer cases, 50 calibration rows, stdio transport); re-run `exile-mentor eval-answers` after future retrieval/data changes and repeat this human spot-check.
