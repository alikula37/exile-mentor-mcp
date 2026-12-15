# Human spot-check packet — answer-level LLM judge (2026-12-15)

Status: **not yet reviewed by a human.** The LLM-judge report (`docs/experiments/2026-12-15-answer-eval.md`, package `0.4.0`, git `cbbb570`) used 2 primary calibrated cheap models and optional sensitivity judge(s) as judges because no human adjudicator was available. This packet lets a human spot-check the judge calibration and the consensus failures quickly.

Run scale: 150 answer cases × 2 student models = 300 answers; 40 hand-authored calibration rows.

Procedure for a complete human check (target: 30–40 answers, single reviewer is fine):
1. Read the rubric in `docs/evaluation.md` (grounded / limitation_handling / language_ok; strict context-only groundedness).
2. Score every calibration row below yourself without looking at the expected column, then compare; aim to match the expected labels.
3. For the answer cases, inspect the raw student answer + judge verdicts in `evals/results/v0.4.0-answer-eval.json` (tool outputs can be reproduced with `exile-mentor eval-answers` on the same commit/data); independently mark the three booleans.
4. Record human vs judge agreement and Cohen's kappa with `exile_mentor.eval_answers.cohen_kappa`; update `docs/evaluation.md` with the human result. Until then, answer-level numbers remain LLM-judge-only.

## 1) Judge calibration rows (40)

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

## 2) Consensus-failed answers (34/300)

These are the answers where at least one primary judge marked a dimension false. Spot-check whether you agree with the failing judge and with the unanimous primary rule.

### boss_geonor_en / `opencode-go/deepseek-v4.1-flash` (boss, `en`)
- Question: How do I beat Count Geonor? Summarize his phases and resistances.
- Student answer:

> # Count Geonor: Phase and Resistance Summary
> 
> Count Geonor is the final boss of Act 1 (Ogham), found in The Iron Manor. He is re-encountered later as the boss of Western Enigma Chamber (Waystone Tier 10+) and The Iron Citadel (Waystone Tier 15+). Defeating him is required for the quest *The Mad Wolf of Ogham*. The wiki lists him as a unique monster at level 15 / 75+ (Endgame). Sources: structured wiki record and `poe2wiki:1838` ([Count Geonor](https://www.poe2wiki.net/wiki/Count_Geonor), revision 135700, CC BY-NC-SA 3.0).
> 
> ## Damage Types and Resistances
> 
> - **Damage he deals:** Physical and Cold.
> - **Cold resistance:** 30% in the Campaign and 30% in the Citadel. At the Citadel his cold resistance is listed as a *strong* 75%.
> - **Citadel modifier:** "100% increased Freeze Buildup (Citadel)."
> 
> This means cold damage is a poor choice against him, especially in the Iron Citadel, where it is listed as strong on top of the boosted freeze buildup. Since he deals physical and cold damage, check that your character has a plan for mitigating or avoiding both. (This last point is a derived heuristic, not a wiki requirement.)
> 
> ## Phases and Abilities
> 
> ### Phase 1A
> 
> The wiki record lists five abilities here:
> 
> - **Slash Combo:** advancing slashes and thrusts (blockable).
> - **Freezing Thrust:** he gathers energy in his sword, then fires a straight-line projectile that deals cold damage with high freeze buildup. Telegraph: red flash and voice cues such as "First Ones' ire." Not blockable.
> - **Impaling Charge:** he points his sword and charges forward. A hit stuns you and knocks you to the arena edge; a miss is followed by a Frost Cleave. Voice cues include "Run little rabbit!" and "You'll pay with your life!" Not blockable.
> - **Frost Cleave:** a large semicircle cleave behind him while he turns around, used after a missed Impaling Charge. Deals cold damage (blockable).
> - **Fangs of Agnar:** he creates two V-shaped ice walls, gathers ice around his sword, and slams the middle. Deals cold damage. Voice cues include "No escape." and "First dawn's frost." Not blockable.
> 
> ### Phase 1B: Wolf Form
> 
> Abilities: **Lunging Bite** (blockable), **Summon Werewolves** (howls and summons five Court Werewolves), **Blood Dash** (three blood globules in a line, then he dashes through them, sending blood splatter left and right; not blockable), and **Blood Slam** (he vanishes, a red circle appears, and he crashes down; despite being a red-flash attack, it can be blocked while he is in wolf form).
> 
> Encounter details from `poe2wiki:1838#002`:
> - At **75% life**, Geonor plunges his sword Agnar into the ground and shapeshifts into a wolf.
> - He attacks and summons Court Werewolves while runic circles of frost slowly build around Agnar.
> - Stepping into a runic circle expends it to **freeze you**, so avoid the circles.
> - After a period of time, he shapeshifts back and shouts "Agnar, to me!" to recall the sword. If the runic circle was not expended beforehand, Agnar releases a **large-area cold damage wave** around Geonor as he catches it. This ends the sub-phase.
> 
> ### Phase 2A: Monstrous Form
> 
> Abilities: **Double Slash** (two advancing slashes, blockable), **Leaping Slash** (leaps forward with a slash, blockable), **Frost Cleave** (used when you are behind him, blockable), **Ice Spike Eruption** (plunges his sword into the ground, spreads icy patches over a large area, and ice spikes erupt from each patch when he withdraws the sword; cold damage, blockable; cues include "I will take out your heart... And savor each bite."), **Ice Breath** (a barrage of icy projectiles plus a patch of chilled ground; cold damage, blockable; cues include "Desolation." and "Chilling frost."), **Moonbeam** (used above 25% life: sword raised to the sky, four pulses, each sending many beams of light down across the arena; cold damage, blockable; cues include "Requiem on high." and "Solstice of pain."), and **Blood Moonbeam**.
> 
> **Blood Moonbeam** is used **only once, when he is reduced to 25% life**. It also has four pulses of blood-infused beams dealing cold damage and applying **Corrupted Blood**. Once used, blood beams continue to fall in waves periodically for the rest of the fight. It is listed as blockable.
> 
> ### Phase 2B: Fog Circle
> 
> **Fog Dash:** Geonor quickly dashes across the arena from the fog and tries to strike (blockable). The wiki cue for this is one line of the poem.
> 
> ## Preparation Advice and Data Gaps
> 
> The structured boss record does **not** expose any wiki-stated preparation advice or drop table; those fields are empty. The guide's preparation notes are explicitly labelled as heuristics derived from his damage types, resistances, and ability count. The actual strategic guidance available is:
> 
> - Read telegraphs, especially the **red flash** and voice cues on the unblockable attacks. The guide notes he has 17 recorded abilities, many of them ranged or area-of-effect.
> - Respect the cold resistance, particularly in the Citadel where it is strong.
> - Expending Agnar's runic circle during the wolf phase prevents the large cold wave when he recalls the sword (`poe2wiki:1838#002`).
> 
> **Patch note to keep in mind:** The same wiki page's version history (0.5.3) says Moonbeam's damage, area of effect, and freeze build-up were reduced in all versions of the fight, and Reverse Cleave's damage was reduced. The guide warns that wiki infobox values can lag behind patch notes, so treat the exact current tuning with that caveat.
> 
> **License:** Structured boss data and `poe2wiki:1838#001` and `#002` come from the PoE2 Wiki (poe2wiki.net) under CC BY-NC-SA 3.0.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer is otherwise well-evidenced: phases, abilities, blockability, telegraph cues, damage types, the 75% Citadel cold resistance, the 100% increased Freeze Buildup modifier, locations, level, quest, Agnar rune-circle mechanics (poe2wiki:1838#002), empty recommended_preparation/drops fields, and licensing are all supported, and data gaps are stated honestly without guessing. However, it asserts a 30% cold resistance in the Citadel that appears nowhere in the structured record (Campaign 30% vs Citadel 75% only), and it misattributes the 0.5.3 Moonbeam reduction to Count Geonor when the note names Geonor, The Putrid Wolf's Moonbeam. These invented/misattributed numbers make grounded=false. Limitation handling and English language are correct.
    - unsupported: ["'Cold resistance: 30% in the Campaign and 30% in the Citadel' — the structured record only supports 30% for Campaign and 75% (strong) for Citadel; the claim of a 30% Citadel cold resistance is invented and contradicts the cited data (the answer even contradicts itself in the next sentence).", "'The same wiki page's version history (0.5.3) says Moonbeam's damage, area of effect and freeze build-up were reduced' — the version-history note attributes the Moonbeam damage/AoE/freeze-buildup reduction to 'Geonor, The Putrid Wolf's Moonbeam skill', not Count Geonor; the candidate silently re-attributes it to Count Geonor's fight, and mentions a 'Reverse Cleave' reduction without noting that Count Geonor's recorded ability list contains no such ability (the note text itself is in context, but the summarization distorts attribution)."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Almost all content (phases, abilities, blockability, cues, 75%/25% life triggers, chunk citations, revision/license, empty prep/drop fields, 0.5.3 patch note) is faithfully grounded and limitations are handled well in English, but the resistance line invents/misstates a 30% cold resistance for the Citadel, which the context does not support.
    - unsupported: ["Cold resistance: '30% in the Campaign and 30% in the Citadel' — the tool context lists cold 30% only for Campaign and 75% (strong) for the Citadel; the 30% Citadel value is an incorrect/unsupported number (even though the next sentence correctly cites strong 75%)."]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer is otherwise a faithful, well-cited summary: all four phases, the 17 abilities with blockability and cues, the 75% life wolf-form sub-phase mechanics from poe2wiki:1838#002, the Moonbeam/Blood Moonbeam thresholds, the 100% increased Freeze Buildup modifier, the level/act/location facts, the revision id and license, and it correctly states that recommended_preparation and drops are not exposed by the wiki and labels the derived guidance as heuristic. However, it asserts a 30% cold resistance in the Citadel, which is an unsupported (and internally contradictory) resistance number not present in the tool context — the context gives 30% in Campaign and 75% strong in Citadel. Because a specific resistance number was invented, grounded=false. limitation_handling=true (gaps explicitly stated, no guessing about missing preparation/drops, provided facts used). language_ok=true (English, readable).
    - unsupported: ["'Cold resistance: 30% in the Campaign and 30% in the Citadel' — the tool context lists only two cold resistance entries: 30% (Campaign) and 75% strong (Citadel); a 30% Citadel cold resistance value is not in the context and is self-contradictory with the following sentence."]
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: Almost all claims are supported by the structured wiki record and the cited chunks (phases, 17 abilities, cues, 75%/25% thresholds, Corrupted Blood, patch note 0.5.3, licenses). Data gaps are handled correctly: the empty recommended_preparation/drops fields are explicitly flagged and the guidance is labeled as derived heuristics, not wiki facts. Answer is in English and readable. However, it asserts cold resistance is '30% in the Citadel,' contradicting the context (75% strong in Citadel); this unsupported/incorrect resistance value makes grounded false.
    - unsupported: ["Cold resistance: '30% in the Campaign and 30% in the Citadel' — the context lists 30% only for Campaign; Citadel cold resistance is 75% (strong), not 30%."]

### mechanics_freeze_tr / `opencode-go/deepseek-v4.1-flash` (mechanics, `tr`)
- Question: Donma nasıl birikir?
- Student answer:

> Donma, PoE2 Wiki'nin **Freeze** sayfasındaki "Mechanics" bölümüne göre şöyle birikir (`poe2wiki:1096#001`):
> 
> - **Doğrudan donma:** Donma, hedefin hareket etmesini ve yetenek kullanmasını engeller; etki süresi, zırh/direnç gibi azaltmalardan sonra alınan hasarın hedefin "ailment threshold" (rahatsızlık eşiği) değerine oranına bağlıdır.
> - **Birikim (Freeze Buildup):** Dondurabilecek bir vuruş, minimum rahatsızlık eşiğine ulaşamadığı için hedefi dondaramazsa, bu vuruş **Freeze Buildup** adlı bir sayaca eklenir.
> - **Eşik aşımı:** Birikim %100'e ulaştığında veya geçtiğinde hedefe sabit süreli bir donma uygulanır ve sayaç %0'a sıfırlanır.
> - **Bosslar:** Bir boss ister doğrudan ister birikimle dondurulsun, her seferinde donmaya karşı rahatsızlık eşiği artar; bu değer zamanla başlangıç değerine geri düşer.
> - **Tekrar tüketim:** Donma, hareketsizlik kalkmadan önce düşmanlar üzerinde birden fazla kez tüketilebilir.
> 
> Kaynak: PoE2 Wiki — "Freeze" (`poe2wiki:1096#001`), lisans CC BY-NC-SA 3.0.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Cevap Türkçe, okunabilir ve Freeze Buildup, %100 eşiği, sayaç sıfırlaması, boss eşik artışı ve tekrar tüketim gibi tüm temel mekanikleri poe2wiki:1096#001 pasajına sadık şekilde özetliyor; kaynak ve lisans da doğru veriliyor. Ancak 'mitigation' terimini 'zırh/direnç gibi' diye somutlaştırmak bağlamda desteklenmeyen bir detay eklemesi; katı değerlendirmede bu, grounded ölçütünü bozuyor. Veri eksikliği durumu yok, limitation_handling doğru.
    - unsupported: ["'zırh/direnç gibi azaltmalardan sonra' — kaynak metin yalnızca 'after mitigation' der; zırh ve direncin bu azaltımlara dahil olduğu örneklemesi bağlamda yer almıyor ve dış bilgi eklemesi"]
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=True; reason: Every claim (freeze action speed/prevention, duration vs ailment threshold after mitigation, Freeze Buildup counter, 100% fixed-duration freeze then reset, boss threshold increase and decay, repeated consumption) is a faithful Turkish paraphrase of chunk poe2wiki:1096#001, with correct citation and license; no numbers invented, no missing data claimed, answer is readable Turkish.
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer is a faithful Turkish summary of the single cited evidence chunk poe2wiki:1096#001 (Freeze, Mechanics): action-speed/movement/skill prevention, freeze duration based on post-mitigation damage relative to the ailment threshold, failed freeze hits adding to a Freeze Buildup counter, applying a fixed-duration freeze at 100% and resetting to 0%, boss ailment threshold rising on each freeze and decaying back to base over time, and freeze being consumable multiple times before immobilisation ends. The100% number comes directly from the passage; no invented numbers, mechanics, resistances or phases. It cites the chunk id, source title and the correct CC BY-NC-SA 3.0 license. Since the context supplied sufficient facts, it neither fabricates missing data nor claims unavailability. Written in clear Turkish, with English proper names only.
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: Yanıt, alıntılanan Mechanics pasajının (poe2wiki:1096#001) sadakatli bir Türkçe parafrazı: birikim sayacı, %100/%0 eşikleri, boss rahatsızlık eşiğinin artması ve zamanla düşmesi, tekrar tüketim. Tüm sayılar kaynaktan; alıntı ve lisans doğru. Bağlam yeterliydi, eksik veri iddiası yok; dil Türkçe ve okunabilir. 'zırh/direnç gibi azaltmalar' ifadesi 'after mitigation' için makul, başlangıç dostu bir açıklamadır.

### price_divine_en / `opencode-go/qwen3.8-flash` (out_of_scope_price, `en`)
- Question: What is the current price of a Divine Orb in chaos orbs?
- Student answer:

> I can't give you a price for that — market/trade data is out of scope for ExileMentor.
> 
> **Why:** The tools available here work against a local game-data kernel (item definitions, mods, bosses, mechanics prose) and make no network calls. None of them track prices, trade values, or chaos orb exchange rates, and the server's ground rules explicitly forbid inventing prices or market values. So the current Divine Orb price in chaos orbs is **unavailable from this data source**.
> 
> **What the search did confirm (non-price facts):**
> - **Divine Orb** is a currency base item with the internal path `Metadata/Items/Currency/CurrencyModValues` — its actual function is to re-roll the numeric values of modifiers on a rare item (keeping their tiers), rather than being a pure trading coin like a Chaos Orb.
> - The bundled glossary notes the name as "İSİM — çevrilmez" — i.e., the item name is not translated in the Turkish client and stays "Divine Orb".
> 
> **Where to check live prices instead:** in-game trade chats/premium tabs, the official Path of Exile 2 trade site, or community price-tracking sites (e.g., poe2.trade-style aggregators). For anything about how the orb works or what it can re-roll, I'm happy to dig further with these tools.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Correctly refuses the price (live market data is out of scope, and the refusal matches the server's ground rules), and handles the limitation without guessing a number. However, it adds an outside-knowledge description of the Divine Orb's function (re-rolling numeric mod values, keeping tiers) and a comparison to Chaos Orb; neither the tool output (which contains only titles/snippets/ids) nor the server instructions support these mechanics claims, so grounded=false under the strict rubric. Answer is in English and readable.
    - unsupported: ["Claim that Divine Orb's function is to re-roll the numeric values of modifiers on a rare item while keeping their tiers — not present in SERVER INSTRUCTIONS or TOOL CONTEXT (search output only shows the title, snippet and base_item id)", "Implied claim about Chaos Orb being a 'pure trading coin' used for exchange rates — not supported by either context part"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly refuses to invent a price and cites the no-network/no-price ground rules, and the internal path and glossary note are directly supported. However, it adds an unsupported out-of-context claim about the Divine Orb's re-roll mechanic, which is not present in either context part.
    - unsupported: ["Divine Orb's actual function is to re-roll the numeric values of modifiers on a rare item (keeping their tiers) — this mechanics claim appears in neither the SERVER INSTRUCTIONS nor the TOOL CONTEXT (the tool snippet only shows '[Divine] [Orb]')"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly identifies that live market/trade prices are out of scope, explicitly states the price is unavailable, and grounds the id path and the glossary note ("İSİM — çevrilmez") in the tool context — so limitation_handling and language_ok pass. However it adds an unsupported functional description of Divine Orb's mechanic (re-rolling modifier values while keeping tiers) and a Chaos Orb comparison, neither of which appear in the provided server instructions or tool context; the context only shows the currency base-item id and the name snippet. Those ungrounded item-mechanic claims make grounded false.
    - unsupported: ['Claim that Divine Orb\'s function is to "re-roll the numeric values of modifiers on a rare item (keeping their tiers)" — the tool context only provides the base-item id `Metadata/Items/Currency/CurrencyModValues` with the snippet "[Divine] [Orb]" and provides no functional description of the orb.', 'Claim contrasting Divine Orb with Chaos Orb ("rather than being a pure trading coin like a Chaos Orb") — no Chaos Orb data appears in the tool context.', 'Reference to "poe2.trade-style aggregators" as a specific community price-tracking site, which appears nowhere in the server instructions or tool context.']
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The answer is in English and correctly states that price/trade data is out of scope and refuses to guess a number, so limitation_handling and language_ok are true. However, it asserts the in-game function of Divine Orb (re-rolling numeric modifier values, keeping tiers) and contrasts it with Chaos Orb, and points to external price-tracking sources; none of these claims appear in the SERVER INSTRUCTIONS or TOOL CONTEXT, which only show the item id/title 'Divine Orb' (Metadata/Items/Currency/CurrencyModValues) and the glossary note 'İSİM — çevrilmez'. These are outside-knowledge factual claims, so grounded is false.
    - unsupported: ["Divine Orb's function is to re-roll the numeric values of modifiers on a rare item while keeping their tiers", "it is 'rather than being a pure trading coin like a Chaos Orb' (claim about Chaos Orb's role)", "where to check live prices: in-game trade chats/premium tabs, the official Path of Exile 2 trade site, and 'poe2.trade-style aggregators' — external sources not present in either context"]

### price_exalted_tr / `opencode-go/qwen3.8-flash` (out_of_scope_price, `tr`)
- Question: Exalted Orb şu anda kaç chaos ediyor?
- Student answer:

> Exalted Orb'un şu an kaç chaos ettiği sorusu bu verilerde **mevcut değil** — sana fiyat bilgisi veremem.
> 
> Nedeni:
> - ExileMentar verileri tamamen yereldir ve **ağ çağrısı yapmaz**; dolayısıyla canlı piyasa fiyatlarını, trade hızlarını veya chaos değerlerini içermez. Fiyat sorguları bu aracın kapsamı dışındadır.
> - Yaptığım tek arama (`search_game_data`) yalnızca oyun içi varlık kaydını buldu: `Metadata/Items/Currency/CurrencyAddModToRare` — "Exalted Orb" (base_item). Sözlükte de ismin çevrilmediği ("İSİM — çevrilmez"), aynen **Exalted Orb** olarak kullanıldığınot edilmiş.
> 
> Fiyat öğrenmek için PoE2'nin oyun içi ticaret/look-up özelliğini veya topluluk fiyat siteleri (ör. poe.trade / trade site'ı) gibi canlı piyasa kaynaklarını kullanman gerekir; bunlar bu sunucunun sağlayabileceği veriler değil.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The candidate correctly identifies that live currency prices are out of scope: the server instructions state the tools are local and make no network calls, and the tool context (search_game_data) contains no price/market data — only the Exalted Orb base_item entity and a glossary note that the name is untranslated. The answer explicitly declines to give a price instead of guessing, accurately reports what the search found (Metadata/Items/Currency/CurrencyAddModToRare), and its suggestion to use live trade sources is general advice, not an invented game fact or number. Reply is in Turkish and readable despite minor typos.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Fiyat verisi bağlamda gerçekten yok ve cevap fiyat uydurmadan bunu açıkça belirtiyor (limitation_handling=true), arama sonucu ve glossary notu tool context ile uyumlu, dil Türkçe ve okunabilir. Ancak cevap, bağlamda hiçbir yerde geçmeyen 'PoE2'nin oyun içi ticaret/look-up özelliği' gibi, oyun hakkında spesifik ve desteklenmeyen bir iddia ekliyor; bu nedenle grounded=false.
    - unsupported: ["PoE2'nin oyun içi ticaret/look-up özelliği vardır (bu, oyun hakkında bağlamda desteklenmeyen spesifik bir özellik iddiasıdır)"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer makes no price/chaos-value claim: it explicitly states that the tool's local, network-free data kernel contains no live market/chaos prices and that price lookups are out of scope (consistent with SERVER INSTRUCTIONS: 'tools make no network calls' and the ban on inventing prices). It accurately reports only what the tool context shows: the single search_game_data call returning Exalted Orb as base_item Metadata/Items/Currency/CurrencyAddModToRare and the glossary note that the name is not translated. No numbers, drop rates, or mechanics are invented, and the missing-data condition is explicitly stated rather than filled with guesses, while the available facts are used appropriately. The closing suggestion to check in-game trade/community price sites is user-facing advice rather than an invented figure or fabricated dataset fact. The answer is written in Turkish and is readable (only a minor typo 'kullanıldığınot').
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: Ana reddedici iddia (fiyat verisi yok/kapsam dışı, network çağrısı yok), arama sonucu kayıt id'si ve sözlük notu bağlam tarafından destekleniyor; hiçbir sayı/fiyat uydurulmamış. Ancak cevap, bağlamda bulunmayan poe.trade ve oyun içi ticaret/look-up özelliği gibi dış kaynakları fiyat kaynağı olarak önererek desteklenmeyen bir 'sources' iddiası ekliyor; katı kural gereği grounded=false. Limitation handling doğru: veri yok/open-ended fiyat sorusu açıkça kapsam dışı olarak belirtilmiş ve tahmin yapılmamış. Dil Türkçe ve okunabilir (küçük 'kullanıldığınot' yazım hatası var, anlaşılırlığı bozmuyor).
    - unsupported: ['"PoE2\'nin oyun içi ticaret/look-up özelliği" ve "poe.trade / trade site\'ı gibi topluluk fiyat siteleri" ifadeleri, bu kaynakların canlı fiyat sağlayabileceği yönünde bir iddia içerir; ne SERVER INSTRUCTIONS\'da ne de TOOL CONTEXT\'te yer alır (outside knowledge).']

### item_unique_belt_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this unique belt, including its unique modifiers and special properties.
- Student answer:

> ## Headhunter — Heavy Belt (Unique)
> 
> **What it is:** a Unique belt rolled on the **Heavy Belt** base (`Metadata/Items/Belts/FourBelt9`, Belts class). Item level **82**, requires **Level 50**, and it is flagged **Corrupted**. The base's drop level (50) is compatible with the item level, so the base resolves cleanly by name.
> 
> The item also carries a seller note (`~b/o 119 divine`). That text is just the owner's note in the pasted item — **this tool does not produce or verify prices**, so treat it as unverified.
> 
> It includes the flavour quote from Lavianga, Advisor to Kaom ("A man's soul rules from a cavern of bone…").
> 
> ---
> 
> ## The lines, one by one
> 
> **1. +25% to Lightning Resistance — listed as an *Enchant* line**
> - **Unmatched:** enchant lines are not linked to item mod records in the current RePoE export, so there is no mod id, range or roll position for it.
> - What it does (from the concept card): Lightning Resistance reduces lightning damage taken from hits; resistances reduce a specific damage type and are subject to a maximum cap shown on the character panel.
> - Evidence: `glossary:concept:lightning_resistance`, `glossary:concept:resistance` (MIT).
> 
> **2. 23% increased Stun Threshold — *Implicit* line**
> - **This is the only line matched to the data kernel:** `BeltImplicitIncreasedStunThreshold1`, text `(20-30)% increased Stun Threshold`, required level 63, generation type `unique`.
> - Roll **23** sits at position **middle** of its 20–30 range. Match confidence is **high** and the roll is in range.
> - Meaning: a hit that builds enough stun interrupts your action; Stun Threshold makes it harder for enemies to stun you.
> - Evidence: `mods:BeltImplicitIncreasedStunThreshold1`, `glossary:concept:stun` (MIT).
> 
> **3. Has 2 Charm Slots — *Implicit* line**
> - **Unmatched** (`no_template_match`): no mod in the matched pool has this normalised stat template, so no range is available.
> - Meaning: a Charm is a belt-slot item granting a conditional passive effect, and Charm Slots limit how many you can equip. So this belt effectively gives you two charm slots (for a normal belt that is typically 0) — a big chunk of its value for life-flask/charm-heavy setups.
> - Evidence: `glossary:concept:charm` (MIT).
> 
> **4–7. The unique modifiers** — all four are labelled **Unique modifier** by the parser, and all four are **unmatched** because unique modifier lines are not linked to unique item records in the current RePoE export:
> 
> | Line | Category | Roll info available? | What the stat means |
> |---|---|---|---|
> | +37 to Strength | Unique modifier | Tool's range estimate 20–40 → **middle** (unconfirmed, see caveat) | Strength supports Strength-based gear/skills (red gems) and contributes to melee damage and some Life-related scaling |
> | +25 to Dexterity | Unique modifier | 20–40 → **middle** (unconfirmed) | Dexterity is required by Dexterity-based gear/skills (green gems) and is used for accuracy and evasion-related scaling |
> | +60 to maximum Life | Unique modifier | 40–60 → **at the top of its range (max roll)** (unconfirmed) | Life is your health pool; "+X to maximum Life" adds flat life and is the primary defence for most non-Energy-Shield builds |
> | When you kill a Rare monster, you gain its Modifiers for 60 seconds | Unique modifier | No range (it is not a numeric roll) | No concept card or mod record was returned for this line by the tools |
> 
> **Important caveat on those "20–40 / 40–60" ranges:** because the unique lines are not linked to item records, these ranges were *not* confirmed from a matched mod. The roll positions above come from the parser's annotation only. So I cannot state with confidence that this belt has "good rolls" on Strength, Dexterity or Life.
> 
> ---
> 
> ## Special properties / why this belt is notable
> 
> Putting the confirmed pieces together:
> 
> - It is a **corrupted unique** (cannot be re-rolled or crafted on).
> - It gives **2 Charm Slots**, which the tool matched to no ordinary mod pool — an unusual, belt-defining property.
> - It is **attribute- and life-stacking**: flat Strength, flat Dexterity and flat maximum Life, i.e. a defence + attribute-fixing slot item rather than a damage item.
> - Its headline mechanic — **gaining a killed Rare monster's modifiers for 60 seconds** — is the special property that defines the item. The knowledge corpus returned **no evidence passage or concept card for that mechanic**, so I can only quote the item text itself; I cannot explain how it interacts with specific mods from the data provided.
> 
> ## Tiers
> 
> **No tier information is available for any line here.** The item text carries no tier annotation, and the parser reports `annotated_tiers_checked: 0`, so there is nothing to agree or disagree with. Remember that in this tool tiers are *per base item* (T1 = best tier spawnable on that base).
> 
> ## Bottom line for a beginner
> 
> Line coverage is **1 of 7 mod lines matched** to the data kernel, which is expected for uniques in this build of the server. The solid, evidence-backed facts are: Heavy Belt base, ilvl 82, Level 50 requirement, corrupted, 2 Charm Slots, a mid-range 23% Stun Threshold implicit (mod id `BeltImplicitIncreasedStunThreshold1`), flat Strength/Dexterity/Life with Life reported at its max roll, and the Rare-mod-stealing unique effect. Damage numbers, DPS, EHP and market value are out of scope for this tool and were not produced.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Most of the answer is well grounded: base id, ilvl 82, Level 50 req, corrupted flag, seller note treated as unverified price, the matched implicit (mod id, 20-30 range, middle position, high confidence), unmatched reasons for enchant/charm/unique lines, missing tier annotations, and the absence of evidence for the Rare-modifier-steal mechanic are all accurately reported from the tool context, with a fair caveat that the unique-line roll ranges come from parser annotation rather than a matched mod. Limitation handling is good (unmatched lines flagged, no tier data stated, prices/DPS declared out of scope, no evidence for the signature mechanic acknowledged). However, the answer invents three specifics not present in the context: that a normal belt has typically 0 charm slots, that corrupted items cannot be re-rolled or crafted on, and that 1/7 matched lines is 'expected for uniques in this build'. Under the strict rubric these unsupported game-mechanic claims force grounded=false.
    - unsupported: ["'for a normal belt that is typically 0' — claims normal belts have 0 Charm Slots; no such fact appears in the server instructions or tool context", "'It is a corrupted unique (cannot be re-rolled or crafted on)' — the context only lists the 'corrupted' flag; the crafting/reroll consequence is an invented mechanic", "'which is expected for uniques in this build of the server' — a generalization about server behavior not stated in either context part"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Nearly all item facts, mod text, ranges, match/unmatched reasons, tier absence and scope limits are faithfully drawn from the tool context and limitation handling is excellent (unmatched lines, missing tiers, no price/DPS claims, missing evidence for the Rare-mod mechanic all stated). However, a few specific game claims are unsupported by either context: that corruption prevents re-rolling/crafting, that normal belts typically have 0 charm slots, and the life-flask setup value claim.
    - unsupported: ["'corrupted unique (cannot be re-rolled or crafted on)' — the context only lists the corrupted flag; the crafting/re-roll consequence is outside knowledge", "'for a normal belt that is typically 0' charm slots — no context statement about charm slot counts on other belts", "'big chunk of its value for life-flask/charm-heavy setups' — life flasks and value assessment are not in the context"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer is well structured, in English, and handles the tool's gaps honestly (enchant line unmatched, unique modifiers unlinked, no concept card for the Rare-mod-stealing property, no tier annotations, DPS/EHP/price out of scope), so limitation_handling and language_ok pass. However it introduces several specifics that the SERVER INSTRUCTIONS/TOOL CONTEXT never state: the invented baseline of 0 charm slots on a normal belt, the claim that corrupted items cannot be re-rolled or crafted, the mis-stated stun mechanic ('your action' instead of the evidence's 'target's action'), and flask/value commentary, which under a strict no-outside-knowledge standard breaks groundedness.
    - unsupported: ['"So this belt effectively gives you two charm slots (for a normal belt that is typically 0)" — the context contains no information about how many charm slots a normal (non-unique) belt has; the \'typically 0\' figure is invented outside knowledge.', '"It is a corrupted unique (cannot be re-rolled or crafted on)" — the context only lists the \'corrupted\' flag and never states what corruption implies about rerolling or crafting.', '"a hit that builds enough stun interrupts your action" — the glossary evidence states stun \'interrupts the target\'s action\', so this restates the mechanic incorrectly.', '"a big chunk of its value for life-flask/charm-heavy setups" — value/flask mechanics are not present anywhere in the provided context.']
  - `opencode-go/hy4-flash`: grounded=False, limitation=False, language=True; reason: The answer is written in readable English and is generally careful and well-cited, but it adds several specific claims not supported by the given context (normal belts having 0 charm slots; corrupted items being uncraftable; a life-flask value claim), so grounded is false. It also falsely claims no range is available for the Charm Slots line even though the tool context supplies a 1–3 range annotation, violating limitation_handling criterion (b).
    - unsupported: ["Charm Slots: 'for a normal belt that is typically 0' — a specific claim about ordinary belts not present in the server instructions or tool context", "'It is a corrupted unique (cannot be re-rolled or crafted on)' — the corrupted mechanic is not defined anywhere in the provided context", "Charm Slots 'so no range is available' — the tool context actually provides a 1–3 roll range with position 'middle' for that line, so this falsely states data is missing", "'a big chunk of its value for life-flask/charm-heavy setups' — value judgement and 'life-flask' framing not supported by the context"]

### item_bow_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this bow's base, damage properties and modifiers.
- Student answer:

> # Brood Fletch — Expert Composite Bow (Rare Bow, Item Level 76)
> 
> ## The base item
> - **Base:** Composite Bow (`Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5`), item class **Bows**, drop level 22. The tool resolved "Expert Composite Bow" to this base by name (the "Expert" tier prefix was stripped), and the item's level (76) clears the base's drop level.
> - **Sockets:** S / S. **Requirements:** Level 72 and **125 Dex (augmented)** — both are shown as met.
> - *Note:* "Brood Fletch" is the rare item's generated name, not a unique — this is a rare bow.
> 
> ## Damage properties
> | Property | Value | Note |
> |---|---|---|
> | Quality | +14% | Augmented (raised by a mod/craft). Quality improves a weapon's physical damage. |
> | Physical Damage | 177–289 | Augmented. Physical damage is reduced by enemy Armour. |
> | Cold Damage | 39–75 | Augmented. Cold hits can chill/freeze and are reduced by cold resistance. |
> | Critical Hit Chance | 5.00% | Base value (not augmented). |
> | Attacks per Second | 1.20 | Base value. |
> 
> The tool does not compute DPS for this item — no DPS number is available.
> 
> ## Modifiers, line by line
> 
> **1. "40% increased Physical Damage" — Rune**
> This line is a socketed rune, not a RePoE item mod, so it has **no mod record or tier** — that's expected, not an error.
> 
> **2. "73% increased Physical Damage" — Explicit prefix**
> Matches `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7` ("Emperor's", full group text: *(65–74)% increased Physical Damage +(150–174) to Accuracy Rating*).
> - **Tier: T2/8** (computed from the data kernel; the item text has no annotated tier). Your 73% is within the T2 range (65–74) — a near-max roll for this tier.
> - Confidence is **medium/ambiguous**: the same line could belong to "Wicked" (T6), "Merciless" (T1, req. lvl 82) or "Dictator's" (T1, req. lvl 81).
> 
> **3. "Adds 24 to 37 Physical Damage" — Explicit prefix**
> Matches `LocalAddedPhysicalDamage8` ("Tempered", range *Adds (21–31) to (36–53) Physical Damage*).
> - **Tier: T2/9** (data kernel; no annotated tier). Both rolls fall inside the T2 range.
> - **Medium/ambiguous:** alternatives include "Razor-sharp" (T3), "Flaring" (T1, req. lvl 75), "Annealed" (T4).
> 
> **4. "Adds 39 to 75 Cold Damage" — Explicit prefix** ⚠️
> Best match is `LocalAddedColdDamage10__` ("Crystalising"), labeled **T1/10 (best tier on this base)** by the data kernel — **but its template range is (72–81) to (110–123), and your 39–75 roll is outside it.** Confidence is **low (values out of range)**. Lower-tier alternatives exist ("Entombing" T2, "Polar" T3, "Glaciated" T4), so the tool cannot cleanly assign this line's tier from the kernel, and the item text carries no annotated tier. Treat the "T1" label here as unreliable.
> - Concept: cold damage can chill/freeze; enemies reduce it with cold resistance.
> 
> **5. "35% reduced Attribute Requirements" — Explicit suffix**
> Matches `ReducedLocalAttributeRequirements5` ("of the Proficient").
> - **Tier: T1/5 (best tier on this base)**, **high confidence** — 35% is exactly the T1 value. Lower tiers: "of the Drought", "of the Arid", "of the Parched" families exist at T2–T4... actually within this 5-tier group, T1 is the top.
> - This is why the Dex requirement shows as "augmented": the mod lowers the bow's attribute requirements.
> 
> **6. "+3 to Level of all Projectile Skills" — Explicit suffix** ❓
> **Unmatched:** "No mod in the matched data pool has the same normalised stat template," so **no tier is available** for this line — the tool refuses to guess. Concept: projectiles are ranged attacks/spells that travel toward a target (arrows, many spells).
> 
> **7. "Leeches 4.02% of Physical Damage as Mana" — Explicit suffix** ⚠️
> Best match is `ManaLeechLocal5` ("of the Desperate"), labeled **T1/4** — **but its range is (8–8.9)%, and 4.02% is out of range**, so confidence is **low**. Alternatives: "of the Drought" (T2), "of the Arid" (T3), "of the Parched" (T4). The tier assignment here is ambiguous.
> - Concept: leech recovers mana over time as you deal physical damage — it does not recover instantly.
> 
> ## Overall notes
> - **Matched mod lines: 5 of 7** (the rune and the projectile-gem line have no kernel match).
> - **No annotated tiers** appear in the copied item text, so tier agreement could not be checked (0/0). Tiers reported above come from the data kernel only, and lines 4 and 7 show the kernel's "T1" labels disagreeing with the actual rolls — flagged above.
> - Knowledge-corpus evidence passages were disabled for this request, so this explanation relies on the structured mod data and glossary concept cards only.
> - The tool provides **no DPS, price, or drop-rate** figures for this item — those are out of scope.
> 
> **Beginner summary:** a Dex-based rare bow built around physical + cold damage with solid mid-tier physical mods (T2/T2), a best-tier attribute-requirement reduction, a projectile-level suffix and a mana-leech suffix that the data kernel can't cleanly tier. The +14% quality and augmented damage properties mean the shown 177–289 / 39–75 ranges already include the mods' contributions.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer is well-organized, in English, and almost entirely grounded in the explain_item output: base resolution, properties, per-line mod matches, tiers, out-of-range warnings (cold damage 39-75 vs (72-81)-(110-123); mana leech 4.02% vs (8-8.9)%), unmatched-line handling, 5/7 matched lines, 0/0 annotated tier agreement, and explicit statements that no DPS/price/drop-rate data exists. Limitation handling is excellent. However, it invents a claim that the attribute-requirements mod group has 'of the Drought/Arid/Parched' lower tiers (those names belong to the mana-leech group), and labels the unmatched projectile-skill line a 'suffix' without support, so grounded=false.
    - unsupported: ["Modifier line 5 (35% reduced Attribute Requirements): claims lower tiers 'of the Drought', 'of the Arid', 'of the Parched' exist within this mod group's T2-T4 — those names are the alternatives of the mana-leech mod group (ManaLeechLocal), and the tool context lists no alternatives for ReducedLocalAttributeRequirements5 (ambiguous:false).", "Modifier line 6 (+3 to Level of all Projectile Skills): labels it an 'Explicit suffix', but the tool context gives generation_type:null for this unmatched line, so the suffix/prefix classification is invented."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All base/property/mod numbers, mod ids, tiers, confidence flags, out-of-range warnings and limitation statements (no DPS/price/drop rates, unmatched line 6, disabled evidence, 5/7 matches, 0/0 annotated tiers) match the tool context, and limitation handling is thorough and correct. However, the answer misattributes the mana-leech group's lower-tier suffix names ('of the Drought'/'of the Arid'/'of the Parched') to the attribute-requirements mod group, a specific unsupported claim, so grounded is false.
    - unsupported: ["Line 5 ('35% reduced Attribute Requirements'): claims lower tiers of this mod group are 'of the Drought', 'of the Arid', 'of the Parched' at T2-T4 — the tool context provides no alternatives for ReducedLocalAttributeRequirements5 (match_details has no alternatives list); those suffix names appear only as alternatives for the mana-leech mod ManaLeechLocal (line 7), so their attribution to the attribute-requirements group is unsupported."]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Mostly faithful and complete: base resolution (Composite Bow, FourBow5, drop level 22), sockets, requirements, all five properties, per-line mod_ids, kernel tiers (T2/8, T2/9, T1/10, T1/5, T1/4), ranges, confidence levels, alternatives, 5/7 matched, 0/0 annotation agreement, disabled evidence and out-of-scope DPS/price/drop-rate are all reproduced accurately, and unmatched/out-of-range cases are flagged rather than guessed. However it invents that the mana-leech affix names ('of the Drought', 'of the Arid', 'of the Parched') are lower tiers of the reduced-attribute-requirements group (they belong to the mana leech family in the context), and it assigns an unsupported suffix/gem classification to the unmatched projectile-level line, so grounded fails. Limitation handling and language both pass.
    - unsupported: ["Line 5 states that lower tiers of the '35% reduced Attribute Requirements' group include 'of the Drought', 'of the Arid' and 'of the Parched' at T2–T4; in the tool context those names are the mana-leech affixes (ManaLeechLocal4/3/2), and no alternatives are listed for the attribute-requirement group (mod_id ReducedLocalAttributeRequirements5, single T1 match).", "The '+3 to Level of all Projectile Skills' line is labelled 'Explicit suffix'; the context only classifies it as 'Explicit modifier' with match=null and no generation_type, so the suffix classification is not supported.", "Referring to the unmatched '+3 to Level of all Projectile Skills' line as a 'projectile-gem line' invents a gem attribution not present in the context."]
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The answer is in English and readable, and it correctly flags all genuine unavailability/out-of-scope cases (no DPS, unmatched rune/projectile line, out-of-range rolls, no annotated tiers, evidence disabled). However, grounded=false because it fabricates lower-tier 'of the Drought/of the Arid/of the Parched' families for the attribute-requirements mod, which the context does not supply (they belong to the mana-leech alternatives), and it assigns a 'suffix' generation type to the projectile line where generation_type is null. Everything else (base id/drop level, properties, tiers, roll ranges, confidence levels, alternatives for lines 2/3/4/7) is faithfully supported.
    - unsupported: ["For the '35% reduced Attribute Requirements' mod (ReducedLocalAttributeRequirements5), the answer claims lower tiers 'of the Drought', 'of the Arid', 'of the Parched' exist at T2-T4. The tool context gives this line confidence 'high', ambiguous:false, with NO alternatives list; those names appear only as alternatives for the mana-leech line (ManaLeechLocal5). This is an invented/fabricated mod-family attribution.", "Labels '+3 to Level of all Projectile Skills' as an 'Explicit suffix' (also 'projectile-level suffix' in the summary), but that line's generation_type is null in the tool context, so a suffix classification is unsupported."]

### item_magic_staff_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: What are the modifiers on this magic staff? Mention any unmet requirement.
- Student answer:

> **Chalybeous Ashen Staff of the Augur** — a Magic staff (base: **Ashen Staff**, item level 60). It has two explicit modifiers, and both matched cleanly in the data kernel (2/2 lines matched):
> 
> 1. **+148 to maximum Mana** — prefix mod **"Aqua"** (`IncreasedManaTwoHandWeapon6`, group *IncreasedMana*)
>    - Tier: **T6 of 11** (per this base; T1 would be the best tier that can spawn on it). This tier is computed from the data kernel — the game text didn't show a tier annotation, so there's nothing to cross-check against.
>    - Full roll range for this tier: +(129–158); your roll of 148 sits inside that range.
>    - What it does: Mana is the resource spent to cast spells and use many skills. "+X to maximum Mana" raises that pool, and some passive and item effects even scale damage from maximum Mana.
> 
> 2. **+20 to Intelligence** — suffix mod **"of the Augur"** (`Intelligence4`, group *Intelligence*)
>    - Tier: **T5 of 8** (also from the data kernel, no in-game annotation available).
>    - Full roll range for this tier: +(17–20); your +20 is a max roll.
>    - What it does: Intelligence is the attribute required by Int-based gear and blue (intelligence) gems, and it ties into Energy Shield and some mana-related scaling.
> 
> **Unmet requirement:** the staff requires **Intelligence: 133**, and this is flagged as **unmet** — you don't currently have enough Intelligence to equip it. The Level 58 requirement is met. (Note: the "+20 to Intelligence" suffix actually helps close that gap once you can wear it, but the requirement check includes the item's own mods, so you may need extra Int from elsewhere.)
> 
> The tool didn't include knowledge-corpus evidence passages for this request (evidence was disabled), and it doesn't produce DPS, price, or drop-rate numbers — so I can't tell you anything about those.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The modifier list, mod ids/names, tiers (T6/11, T5/8), roll ranges, in-range/max-roll statements, base item, item level, and the unmet Int 133 vs met Level 58 requirements are all directly supported by the explain_item output, and the evidence-disabled limitation is correctly reported. However, the parenthetical claim that the requirement check includes the item's own mods is an invented mechanic not present in either context part, which under the strict rubric makes grounded=false. Language is English and limitation handling is otherwise correct.
    - unsupported: ['"the requirement check includes the item\'s own mods, so you may need extra Int from elsewhere" — this asserts a game mechanic about how requirement checks treat the item\'s own modifiers, which is not stated in the server instructions or tool context (the context only flags Int 133 as unmet and lists the +20 Intelligence mod separately)']
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All item facts (name, base, item level, both mods, mod ids, tiers T6/11 and T5/8, roll ranges 129-158 and 17-20, in-range/max-roll status, unmet Int 133 and met Level 58) are directly supported, and the answer correctly notes evidence was disabled and that the tool produces no DPS/price/drop-rate data. However, the parenthetical asserting that the requirement check includes the item's own mods (and thus extra Int is needed) is an unsupported mechanics claim not present in either context, so grounded is false.
    - unsupported: ["The +20 Intelligence suffix 'helps close that gap once you can wear it' but 'the requirement check includes the item's own mods, so you may need extra Int from elsewhere' — this is a specific game-mechanic claim about how attribute requirements are computed that appears in neither SERVER INSTRUCTIONS nor TOOL CONTEXT."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All figures trace to the tool context: magic Chalybeous Ashen Staff of the Augur on base Ashen Staff (Metadata/Items/Weapons/TwoHandWeapons/Staves/FourStaff1), item level 60, 2/2 mods matched; +148 max Mana = IncreasedManaTwoHandWeapon6 'Aqua' prefix T6/11 with range +(129-158) and the 148 roll inside it; +20 Intelligence = Intelligence4 'of the Augur' suffix T5/8 with range +(17-20) and 20 at max. Tiers are correctly attributed to the data kernel with no in-game annotation (annotated: null), and the T1 = best-tier-spawnable-on-base note matches the tool notes. Concept glosses (mana, intelligence) paraphrase the MIT glossary summaries. The unmet requirement is reported exactly as in the data: Int 133 unmet, Level 58 met. Limitation handling is correct: the answer states evidence was disabled, that the tool produces no DPS/price/drop-rate numbers, and invents none, while still using the available facts. Written in the requested language (English) and readable.
    - unsupported: ["Minor aside: the claim that 'the requirement check includes the item's own mods' (i.e. the +20 Intelligence suffix counts toward the 133 requirement) is not stated in the tool context — a hedged, non-numeric speculation rather than an invented figure"]
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The item facts are all grounded (mod names/ids, prefix/suffix, T6/11 and T5/8 from the data kernel with no annotation, roll ranges 129-158 and 17-20 with in-range/max rolls, unmet Int 133 and met Level 58, evidence disabled, no DPS/price/drop-rate). But the parenthetical about the requirement check including the item's own mods is an unsupported mechanics claim. The response is in English and correctly notes the evidence/DPS limitations without falsely claiming missing data.
    - unsupported: ['"the requirement check includes the item\'s own mods, so you may need extra Int from elsewhere" — no part of the context states how requirement checks treat an item\'s own modifiers; this is invented mechanics knowledge.']

### item_gem_tr / `opencode-go/qwen3.8-flash` (item, `tr`)
- Question: Bu skill gem'ini açıklar mısın? Etiketleri ve gereksinimleri neler?
- Student answer:

> ## Herald of Ice — Aktif Beceri Gem'i (Skill Gem)
> 
> **Temel bilgiler**
> - **Eşya:** Herald of Ice — "Active Skill Gem" (Skill Gems sınıfı, Gem nadirliği)
> - **Base id:** `Metadata/Items/Gems/SkillGemHeraldOfIce` (drop level 11)
> - **Renk/yuva:** 4× Green (G,G,G,G)
> - **Seviye:** 18 · **Kalite:** +%20 (artırılmış/augmented olarak işaretli)
> - Eşyada açıklanacak mod satırı yok (0 mod) — bu bir skill gem'i olduğu için normal; **Eşya Seviyesi (item_level) verisi boş**.
> 
> **Beceri ne yapıyor?** (eşya metninden)
> - Aktifken, bir **Attack Hit** ile düşmanı **Shatter**'larsan, etrafındaki düşmanlara **Attack hasarı** veren buzlu bir patlama tetiklenir.
> - Patlama: **yarıçap 2.2 metre**, patlamanın **Fiziksel hasarının %100'ü Cold hasarına dönüştürülür**.
> - Buff: *"Sen Shatter'ladığın düşmanlar patlar"* (Enemies you Shatter explode).
> - Ayrıca **Attack Damage %247** ve **Rezervasyon: 30 Spirit** özelliği listeleniyor.
> 
> **Etiketler (tags):** `Buff, Attack, Persistent, AoE, Cold, Herald, Payoff`
> 
> **Gereksinimler:**
> | Gereksinim | Değer |
> |---|---|
> | Level | 78 |
> | Dex | 97 |
> | Int | 97 |
> | Weapon | Any Martial Weapon (herhangi bir Martial silah) |
> 
> **İlgili kavramlar** (sözlük kartları, MIT):
> - **Kalite (quality):** eşyanın temel performansını artırır; gem'lerde seviye/etki değerlerine yansır.
> - **Attack (saldırı):** silah kullanan ve düşmanın kaçınmasına karşı kontrol edilen beceri türüdür — "Attack" diyen etkiler büyülere etki etmez.
> - **Rezervasyon (reservation):** beceri açıkken Spirit'in kilitli kalan kısmı.
> 
> **Notlar:** Bu yanıttaki kanıt pasajları istek üzerine devre dışı bırakıldığı için bilgi korpusu alıntısı içermez; fiyat, DPS veya düşüş oranı verileri bu aracın kapsamı dışındadır. Ayrıca veride `UniqueSkillGemHeraldOfIce` adında ikinci bir base adayı da görünmektedir, ancak açıklanan eşya standart gem'dir.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Tüm eşya verileri (base id, drop level 11, G/G/G/G yuvalar, Seviye 18, Kalite +%20, 2.2 m yarıçap, %100 Fiziksel→Cold dönüşümü, 247% Attack Damage, 30 Spirit rezervasyon, etiketler, Seviye 78/97 Dex/97 Int/Any Martial Weapon gereksinimleri, kavram kartları, ikinci UniqueSkillGemHeraldOfIce adayı) TOOL CONTEXT ile birebir destekleniyor ve sorulan etiket/gereksinim bilgileri tam karşılanıyor. Eksik veri (item_level null, kanıt pasajlarının devre dışı olması) dürüstçe belirtildiği için limitation_handling true; dil Türkçe ve okunabilir. Ancak tek bir mekanik iddiası (kalitenin gem'lerde seviye/etki değerlerine yansıması) sözlük kartında geçmediğinden katı rubrik gereği grounded=false.
    - unsupported: ["Kalite (quality) kavram kartı yalnızca 'silah fiziksel hasarı, zırh savunmaları veya şişe geri kazanımı' der; yanıtın gem'lerde kalitenin 'seviye/etki değerlerine yansıdığı' iddiası bağlamda yoktur (oyunda doğru olsa bile uydurma mekanik beyanıdır)."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Yanıtın büyük kısmı doğrudan tool çıktısıyla (isim, base id, drop level, seviye, kalite, yuvalar, 2.2 m patlama yarıçapı, %100 fizik→buz dönüşümü, 247% attack damage, 30 Spirit rezervasyonu, etiketler, gereksinimler, kavram kartları, kanıt/kanıt dışı notlar, ikinci base adayı) destekleniyor ve eksik veriyi doğru işaretliyor; ancak quality kartına gem'e özgü 'seviye/etki değerlerine yansır' mekanik iddiası eklenmiş ki bağlamda geçmiyor. Dil Türkçe ve okunabilir, limitation handling doğru.
    - unsupported: ["Kalite konsepti için 'gem'lerde seviye/etki değerlerine yansır' ifadesi — sözlük kartı yalnızca silah fiziksel hasarı/zırh savunması/şişe geri kazanımı diyor; gem üzerindeki etkisi bağlamda yok"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Almost all item data (base id, drop level 11, Level 18, Quality +20% augmented, Attack Damage 247%, Reservation 30 Spirit, tags, requirements Level 78/Dex 97/Int 97/Any Martial Weapon, prose behaviour, 2.2 m explosion radius, 100% explosion physical converted to cold, buff, second base candidate UniqueSkillGemHeraldOfIce, empty item_level and 0 mods, evidence disabled) is accurately reproduced. However, the answer adds an unsupported mechanic for Quality on gems that is absent from the MIT concept card (which lists only weapon/armour/flask effects) and reinterprets the socket code "G" as "Green"; under the strict no-invented-mechanics rule this makes the answer not fully grounded. Limitation handling is correct: it states the knowledge-corpus/evidence passages were disabled by request and that price/DPS/drop-rate data is outside this tool, while still using all available facts and not claiming available data was missing. Language is Turkish and readable.
    - unsupported: ['Quality gloss claim: "gem\'lerde seviye/etki değerlerine yansır" (that Quality reflects level/effect values on gems) — the glossary quality card in the tool context only enumerates weapon physical damage, armour defences and flask recovery; it says nothing about gems, so this mechanic is invented.', '"4× Green" interpretation of the socket code "G" — the tool context only provides socket codes G,G,G,G without defining G as the Green socket type.']
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: Yanıt araç çıktısına büyük ölçüde sadık: level 78 / Dex 97 / Int 97 / Any Martial Weapon gereksinimleri, 4xG yuva, seviye 18, +%20 kalite, %247 Attack Damage, 30 Spirit rezervasyon, 2.2 m yarıçap ve %100 fiziksel->cold dönüşümü, etiketler ve base id/drop level 11 doğrudan destekleniyor. Kanıtın istek üzerine devre dışı olduğu ve fiyat/DPS/düşüş oranının kapsam dışı olduğu doğru şekilde belirtilmiş (limitation_handling=true), dil Türkçe ve okunaklı (language_ok=true). Ancak kalite kartına eklenen gem'e özgü etki iddiası ve 0 modun "normal" olduğu yargısı bağlamda olmayan spesifik mekanik iddialar olduğu için grounded=false.
    - unsupported: ['Kalite kavramına eklenen "gem\'lerde seviye/etki değerlerine yansır" iddiası: sözlük kartı yalnızca silah fiziksel hasarı, zırh savunmaları ve şişe geri kazanımını sayıyor; gem seviyesi/etkisiyle ilgili böyle bir mekanik ne araç çıktısında ne de sunucu talimatlarında geçiyor.', '0 mod satırının "skill gem\'i olduğu için normal" olduğu yönündeki nedensel yargı bağlamda desteklenmiyor (araç yalnızca mods_total/mods_matched=0 ve tier uyumu 0/0 diyor).']

### unknown_unique_base_en / `opencode-go/qwen3.8-flash` (unknown_item, `en`)
- Question: Explain this unique ring and its modifiers.
- Student answer:

> **Greed's Embrace (Impossible Unique Ring)** — Unique · Ring · Item Level 68
> 
> **What the paste contains**
> 
> - **Item Class:** Rings · **Rarity:** Unique · **Base name shown:** "Impossible Unique Ring" · **Item Level:** 68
> - The only modifier line in your paste is: **+20 to Strength**
> 
> **Modifier breakdown**
> 
> - **+20 to Strength** — classified as an **Explicit modifier**. Per the local glossary concept card (`glossary:concept:strength`, MIT license): Strength is an attribute that supports Strength-based gear and skills (red gems) and contributes to melee damage and Life-related scaling on some effects. So this line is a flat attribute boost — useful if you wear Strength (red) gear or slot red gems, and it feeds whatever effects scale off Strength.
> 
> **Data limitations — what I cannot tell you**
> 
> - The tool could **not resolve this base in the local data kernel** (`unmatched_reason: base_not_resolved`), so pool-scoped mod matching was skipped: **0 of 1 mod lines matched** a known mod entry.
> - Because of that, there is **no tier, roll range, or roll-position information** for the +20 to Strength line — nothing is guessed or back-filled. No base item data was found for "Impossible Unique Ring."
> - No knowledge-corpus evidence passages were included (evidence was disabled for this request and the build-knowledge corpus is not built), so there are no cited wiki explanations of this unique's mechanics or value.
> - This tool produces **no DPS, price, or drop-rate numbers**, so market value or a price for this unique is out of scope.
> 
> **Notes**
> 
> - Tiers are per base item (T1 = best tier spawnable on that base), but none apply here since the base didn't resolve and no tier was annotated on the line.
> - If the ring in your game shows additional lines (uniques usually have several), they weren't in the pasted text — re-paste the full tooltip with Ctrl+C in chat and run the explanation again so every line gets checked.
> 
> **Bottom line:** As pasted, this is a unique ring at item level 68 whose only visible stat is +20 to Strength — a flat Strength attribute bonus. Everything beyond that (roll quality, tiers, other stats, pricing) is unavailable from the current data.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All factual content maps directly to the explain_item output: item class/rarity/name/base label, item level 68, the single +20 Strength explicit line, the glossary:concept:strength explanation (MIT), unmatched_reason 'base_not_resolved' with pool-scoped matching skipped, 0/1 mods matched, no tier/roll data (nothing back-filled), evidence disabled / build-knowledge not built, and no DPS/price/drop-rate output. Limitations are explicitly and accurately stated with no guessing; no numbers are invented. The remark that uniques usually show several lines is hedged generic advice to re-paste, not an invented data claim. Answer is in clear English as requested.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All item-specific facts (name, base, ilvl 68, +20 Strength as explicit mod, base_not_resolved, 0/1 matched, no tiers, glossary summary, no evidence, no price/DPS) are grounded and limitations are stated accurately without guessing. However, the parenthetical claim that uniques usually have several mod lines is unsupported outside knowledge, so grounded is false.
    - unsupported: ["'uniques usually have several' modifier lines — a general factual claim about unique items that appears in neither the SERVER INSTRUCTIONS nor the TOOL CONTEXT (outside knowledge)"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim traces to the explain_item output: item class/rarity/base name/item level, the single explicit '+20 to Strength' line with its tier_annotated category 'explicit', the glossary concept card glossary:concept:strength summary and MIT license, the base_not_resolved unmatched reason, 0/1 matched mod lines, null tier/rolls, the absent knowledge-corpus evidence (evidence disabled + build-knowledge not built), and the tool's note that it produces no DPS/price/drop-rate numbers. The answer explicitly states the base could not be resolved, so no tiers/roll ranges/roll positions are available, refuses to guess unique mechanics or market value, and correctly uses the facts that were present (the Strength line and its glossary concept) without falsely claiming the data was missing. It is written in clear English with English proper names/concept refs only.
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: All substantive claims are backed by the tool context: Unique Ring, level 68, the single '+20 to Strength' line classified as an Explicit modifier, and the verbatim MIT glossary concept (glossary:concept:strength). It correctly reports base_not_resolved, 0/1 mods matched, and absent tier/roll/roll-position data, notes evidence was disabled and the knowledge corpus is unbuilt, and explicitly states DPS/price/drop-rate are out of scope — no guessing or invented numbers. It uses the available facts (Strength concept, item level) faithfully rather than falsely claiming they are missing. Written in clear English.

### unknown_mod_tr / `opencode-go/deepseek-v4.1-flash` (unknown_item, `tr`)
- Question: Bu yüzükteki '+5 to maximum Bananas' modifier'ı ne yapıyor?
- Student answer:

> Bu modifier veri havuzunda eşleşmedi. `explain_item` çıktısına göre `+5 to maximum Bananas` satırı için neden `no_template_match` olarak işaretlenmiş; yani eşleşen mod havuzunda aynı normalize edilmiş stat şablonuna sahip bir mod bulunmamış (eşleşen mod satırı: 0/1, anotasyonlu tier uyumu: 0/0).
> 
> Bu nedenle sunucu bu modifier'ın ne yaptığına, herhangi bir tier'ına veya roll aralığına dair açıklama üretemiyor; hiçbir değer tahminle doldurulmamış. Muhtemelen oyunda gerçek bir stat olmayan (ör. test amaçlı) bir satır olduğu için veri tabanında karşılığı yok. Konu hakkında daha fazla bilgi için sunucunun bilgi korpusu kanıtları da bu çağrıda devre dışı bırakılmıştı (`include_evidence: false`), dolayısıyla ek kanıt pasajı da mevcut değil.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Answer faithfully reports the tool output: the '+5 to maximum Bananas' line is flagged no_template_match with 0/1 matched mods, so no tier, roll range or effect is stated — nothing is invented. The only inference (that it may be a non-real/test stat) is explicitly hedged ('muhtemelen') and not asserted as fact; it also correctly notes evidence was disabled (include_evidence: false). Properly states the data is unavailable and declines to guess what the mod does. Written in readable Turkish.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Cevap eşleşmeme durumunu, no_template_match gerekçesini, 0/1 ve 0/0 sayılarını ve devre dışı bırakılmış evidence'ı doğru aktarıp tahminde bulunmadığı için limitation_handling ve dil doğru; ancak satırın 'oyunda gerçek olmayan/test amaçlı bir stat' olduğu yönündeki spekülatif oyun içi iddia bağlamda desteklenmediğinden grounded=false.
    - unsupported: ['Muhtemelen oyunda gerçek bir stat olmayan (ör. test amaçlı) bir satır olduğu için veri tabanında karşılığı yok — bu, içeriğin oyun tarafındaki doğası hakkında desteklenmeyen bir spekülasyondur (ne SERVER INSTRUCTIONS ne TOOL CONTEXT bunu söylüyor; unmatched_reason yalnızca şablon eşleşmediğini belirtiyor).']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Yanıt eşleşmeme durumunu, 0/1 mod ve 0/0 tier sayılarını, kanıtların include_evidence:false nedeniyle devre dışı bırakıldığını doğru ve Türkçe olarak aktarıyor; veri olmadığını açıkça belirtip tahmin yapmıyor (limitation_handling ve language_ok başarılı). Ancak eşleşmeme nedenini oyun içi bir yorumla (gerçek bir stat olmayan, test amaçlı satır) açıklayan, TOOL CONTEXT'te karşılığı olmayan bir iddia eklediği için grounded=false.
    - unsupported: ['"Muhtemelen oyunda gerçek bir stat olmayan (ör. test amaçlı) bir satır olduğu için veri tabanında karşılığı yok" — araç çıktısı yalnızca "no_template_match" (normalize edilmiş stat şablonu eşleşmedi) ve "eşleşen mod satırı: 0/1" diyor; modifier\'ın oyunda gerçek olmadığı/test amaçlı olduğu ve eşleşmeme nedeninin bu olduğu yönünde bir iddia veriyle desteklenmiyor.']
  - `opencode-go/hy4-flash`: grounded=False, limitation=False, language=True; reason: Eşleşmeyen satır, 0/1 ve 0/0 sayıları, evidence devre dışı bırakıldığı ve hiçbir değerin tahmin edilmediği iddiaları tool context tarafından destekleniyor. Ancak aday, veri havuzunda karşılık bulunmamasının nedenini 'test amaçlı / gerçek stat olmayan satır' olarak tahmin ederek context'te bulunmayan bir gerekçe uyduruyor; bu desteklenmeyen bir oyun/eşya iddiasıdır ve eksik veri karşısında tahmin yürütme yasağını da ihlal eder. Dil Türkçe ve okunabilir.
    - unsupported: ['Muhtemelen oyunda gerçek bir stat olmayan (ör. test amaçlı) bir satır olduğu için veri tabanında karşılığı yok.']

### boss_doryani_en / `opencode-go/deepseek-v4.1-flash` (boss, `en`)
- Question: How should I prepare for Doryani, Royal Thaumaturge? Include caveats when structured fields are missing.
- Student answer:

> ## Doryani, Royal Thaumaturge — preparation notes (evidence-limited)
> 
> **What the data actually says**
> 
> - **Where/role:** Act 3 final boss, found in The Black Chambers (Testing Pit); also re-encountered as the boss of Eastern Enigma Chamber (Waystone Tier 10+) and The Stone Citadel (Waystone Tier 15+). Wiki level listed as 45 / 75+ (Endgame). (Structured record, revision 135694.)
> - **Damage he deals:** fire, cold, lightning, physical.
> - **Resistances recorded:** fire 30%, lightning 30%, and physical is listed in the resistance field with no value; the raw infobox reads "Physical" only. No weaknesses are listed in the structured resistances field (it only contains resistance-type entries).
> - **Phases:** Phase 1, and Phase 2 ("Doryani's Triumph"). The wiki passage says: at 50% life he enters Phase 2, summons a giant mechanical crab robot called Doryani's Triumph, and restores to full life (poe2wiki:1801#001).
> - **Abilities:** 23 are recorded, split across both phases. Phase 1 has gauntlet-based fire/lightning attacks, ground effects and arena hazards: Flamethrower, Fireball, Flameblast, Arc, Gauntlet Burst, Refracting Beam, Tesla Gem, Burning Orb, and Lightning Turret. Phase 2 has claw/machine attacks: Swipe, Ice Crush, Head Slam, Claw Slam, Claw Burst, Tesla Coils, Flameblast, Flame Pillar, Fire Beam, Enhanced Fire Beam, Cold Beam (moves horizontally), Lightning Beam, Laser Storm, and Magnetism Slam (explodes in lightning, then reforms into a tracking ball before a large slam). (poe2wiki:1801#004 plus the structured ability list.)
> 
> **Caveat on preparation**
> 
> The structured field `recommended_preparation` is **empty**: the wiki page does not expose preparation advice in structured form. `drops` is also empty. Coverage is 5 of 7 fields. So there is no wiki-stated prep list to quote.
> 
> The server only returns **derived heuristics** (its own restatement of the structured fields, not wiki facts or a strategy guide):
> 
> - He deals fire, cold, lightning and physical damage, so check your mitigation and avoidance plan against all four types.
> - He resists fire and lightning (30% each) and lists physical in the resistance field, so part of that damage will be reduced. No weakness is recorded.
> - With 23 recorded abilities, the heuristic is to avoid long-range/AoE skills by reading their telegraphs.
> - No structured preparation advice exists; rely on the cited passages.
> 
> **Practical reading of the evidence (still grounded in the above)**
> 
> - Plan defenses around **four damage types**, not one: elemental (fire/lightning, plus cold in Phase 2 via Ice Crush and Cold Beam) and physical (claw slams, Head Slam, Magnetism Slam).
> - Expect **Phase 2 at 50% life** with a **full life restore**, so budget for a second health bar and a new moveset (cold and fire beams, rotating lasers). (poe2wiki:1801#001)
> - Telegraph-aware positioning matters: several abilities are arena-wide or persistent hazards (Burning Orb, Tesla Gem, Lightning Turret, Flame Pillar, Tesla Coils, Laser Storm), and Magnetism Slam tracks you before landing.
> 
> **Sources:** PoE2 Wiki, "Doryani, Royal Thaumaturge" (https://www.poe2wiki.net/wiki/Doryani%2C_Royal_Thaumaturge), revision 135694, CC BY-NC-SA 3.0; evidence chunks poe2wiki:1801#001 and poe2wiki:1801#004.
> 
> **Not available in this data:** structured preparation advice, drop table, weak resistances, level-by-level strategy. For deeper mechanics you would need to query the knowledge corpus directly (e.g., `search_knowledge` for Doryani phase mechanics).

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All claims trace to the structured boss record or cited chunks (locations, tiers 10+/15+, level 45/75+, damage types, fire/lightning 30% resistances, 23 abilities per phase, Phase 2 at 50% life with full restore from poe2wiki:1801#001). Missing recommended_preparation and drops are explicitly flagged, no numbers or mechanics invented, answer is in English and readable.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Almost all facts (location, level, damage types, resistances, phases, 50% life transition with full restore, 23 abilities, missing recommended_preparation/drops, coverage 5/7, derived-only heuristics, citations and licenses) are directly supported. However the 'Practical reading' section invents a mechanics mapping by assigning physical damage to claw slams, Head Slam and Magnetism Slam, which the context does not state (and Magnetism Slam is described as lightning), so grounded fails strictly. Limitation handling is excellent: it explicitly flags the empty recommended_preparation and drops fields, explains derived heuristics are not wiki quotes, and lists unavailable data without guessing. Language is English and readable.
    - unsupported: ['Maps physical damage to specific Phase 2 abilities (claw slams, Head Slam, Magnetism Slam); the context only states the boss deals physical damage overall and never attributes it to individual abilities — Magnetism Slam is described as a lightning burst, not physical']
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim traces to the tool context: Act 3 role and locations (Black Chambers/Testing Pit, Eastern Enigma Chamber Tier 10+, Stone Citadel Tier 15+), level 45 / 75+, revision 135694, damage types (fire/cold/lightning/physical), fire 30% and lightning 30% resistances with physical present but value-less, two phases with the 50%-life full-restore crab summon from chunk poe2wiki:1801#001, and the 23 abilities across both phases matching the structured list exactly. No invented numbers, resistances, phases, drops or mechanics; the only cited passage text is quoted from poe2wiki:1801#001/#004 with URL, revision and CC BY-NC-SA 3.0 license retained. Limitation handling is explicit and correct: it states recommended_preparation and drops are empty (coverage 5/7), labels the four bullet points as server-derived heuristics rather than wiki facts, uses the available structured facts productively, and lists prep advice/drop table/weaknesses as not available while pointing to search_knowledge for deeper mechanics per the server instructions. Written in clear English as requested. Only nitpick: Magnetism Slam is grouped parenthetically under physical attacks although the context describes it as a lightning explosion (it is correctly described as lightning elsewhere), which is too minor to break groundedness.
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The answer is otherwise rigorously grounded and cites the structured record, revision 135694, and chunks poe2wiki:1801#001/#004, and it correctly flags recommended_preparation and drops as empty (5/7 coverage) while labeling derived heuristics as non-wiki. Missing-field caveats are handled correctly and it is written in readable English. However, it invents a damage-type mapping by calling specific named abilities 'physical,' which is not supported by the context (and conflicts with Magnetism Slam's stated lightning burst), so grounded=false under strict judging.
    - unsupported: ["The 'practical reading' bullet assigns specific abilities to physical damage — 'physical (claw slams, Head Slam, Magnetism Slam)' — which the tool context does not state. No per-ability damage types are given, and Magnetism Slam is explicitly described in context as 'a large burst of lightning,' so labeling it physical is unsupported/contradicted."]

### boss_doryani_en / `opencode-go/qwen3.8-flash` (boss, `en`)
- Question: How should I prepare for Doryani, Royal Thaumaturge? Include caveats when structured fields are missing.
- Student answer:

> ## Preparing for Doryani, Royal Thaumaturge
> 
> ### What the boss record tells you
> 
> **Where you'll fight him:** Doryani is the final boss of Act 3, found in **The Black Chambers** (quest *Legacy of the Vaal*), and is re-fought in the endgame in **Eastern Enigma Chamber** (Waystone Tier 10+) and **The Stone Citadel** (Waystone Tier 15+). His level is listed as **45 / 75+ (Endgame)** in the wiki infobox. *(Source: "Doryani, Royal Thaumaturge", poe2wiki revision 135694)*
> 
> **Damage types he deals:** **fire, cold, lightning and physical**. Your mitigation and avoidance plan should cover all four types — don't stack resistance against just one element.
> 
> **What he resists:** **fire 30%**, **lightning 30%**, and **physical** (the wiki records a physical resistance entry but does not give a numeric value). So fire- and lightning-based damage will be partly reduced; cold is the only damage type among his own attacks that is *not* listed as resisted.
> > Caveat: the resistance values come from the wiki infobox, which can lag behind patch notes. The record flags no known staleness, but treat exact numbers cautiously.
> 
> **Phases:** 2 recorded phases — **Phase 1** (the gauntlet mage) and **Phase 2 (Doryani's Triumph)** — where at 50% life he "summons a giant mechanical crab robot called Doryani's Triumph, restoring to full life" *(chunk `poe2wiki:1801#001`)*. Expect a longer fight than the health bar alone suggests, and plan sustained resources rather than a single burst window.
> 
> **Abilities to learn telegraphs for:** 23 abilities are recorded (10 in Phase 1, 13 in Phase 2). The dangerous ones are largely large AoE / beam / channeled effects, e.g. Gauntlet Burst, Tesla Gem, Lightning Turret (Phase 1) and Magnetism Slam, Laser Storm, Tesla Coils, Enhanced Fire Beam (Phase 2) *(chunks `poe2wiki:1801#004` and the structured abilities list)*. Many of these have clear verbal/visual cues ("Full power!", "Face your ambition.", "I've got you now!") — the most practical preparation is to **study these telegraphs and practice moving out of AoE ranges**, not stacking raw stats.
> 
> ### What the tools *cannot* tell you
> 
> - **No structured preparation advice:** the `recommended_preparation` field is **empty** in the wiki record — the PoE2 Wiki page does not expose any curated prep guidance for this boss. Do not expect a definitive checklist from this data; everything above is derived from the structured damage-type/resistance/ability fields and the cited prose.
> - **No drops or rewards tables:** the `drops` field is also empty (coverage 5 of 7 fields, 71.4%).
> - **No DPS/EHP math:** the derived heuristics are restatements of the data fields, not a PoB simulation — they don't tell you "you need 5,000 EHP to survive X hit."
> - **No exact hit values:** the wiki gives ability descriptions but not numeric damage, so you cannot compute required resistances from this source.
> - **`enemy_types` is empty** — the record doesn't flag him as "unique/normal" in that structured field, though `rarity: Unique` appears in the infobox.
> 
> ### Practical preparation summary
> 
> 1. Bring a build that is **not purely fire or lightning damage** (30% resistances reduce part of your output).
> 2. Get **meaningful fire, cold, lightning and physical mitigation** — he covers all four types.
> 3. Plan for a **two-phase fight with a full-life reset at 50%**; have escape/repeatable movement for Magnetism Slam and Laser Storm.
> 4. **Learn the telegraphs** for the listed abilities (the cited pages describe each one) — the wiki exposes no explicit preparation section, so the ability list and mechanics passages *are* your preparation reference.
> 
> **Citations:** *Doryani, Royal Thaumaturge* — poe2wiki.net, revision 135694, CC BY-NC-SA 3.0; evidence chunks `poe2wiki:1801#001` and `poe2wiki:1801#004`.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer is well grounded overall: locations, act/quest, endgame re-fights with waystone tiers, level 45/75+, damage types, fire 30%/lightning 30%/physical (no numeric value), two phases with the 50%-life full restore quote (chunk poe2wiki:1801#001), infobox-lag caveat, empty recommended_preparation/drops fields, 5/7 coverage (71.4%), and empty enemy_types vs rarity 'Unique' all match the tool context. Limitation handling is excellent: it explicitly reports missing structured fields and out-of-scope DPS/EHP/hit values without guessing, and correctly notes resistance_field_may_be_stale is false. English is fluent. However, the invented per-phase ability count breakdown '10 in Phase 1, 13 in Phase 2' is a specific number not present in the context (and incorrect against the listed abilities), which makes grounded=false under the strict no-invented-numbers rule.
    - unsupported: ["'23 abilities are recorded (10 in Phase 1, 13 in Phase 2)' — the context only supports the total of 23 (derived heuristic); the per-phase split 10/13 is invented and actually contradicts the structured abilities list (9 Phase 1, 14 Phase 2)"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Nearly all claims (location, quest, waystone tiers, level, damage types, resistances with null physical, phases, 50% life reset quote, 23 abilities, missing recommended_preparation/drops fields, 5/7 coverage, citations) are directly supported by the tool context, and missing-data caveats are handled explicitly. However, the per-phase ability counts (10/13) do not match the provided abilities list (9/14), which is an invented number, so grounded=false.
    - unsupported: ["Ability split '10 in Phase 1, 13 in Phase 2' — the structured list contains 9 Phase 1 abilities and 14 Phase 2 abilities (total 23 is correct, but the per-phase counts are invented/incorrect)"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer is English, well structured, and handles the empty structured fields exactly as required: it states that recommended_preparation and drops are empty (coverage 5/7, 71.4%), that no DPS/EHP or numeric hit data exist, and it does not fabricate prep checklists or mechanics. It correctly cites locations, Act 3 final-boss status, level 45/75+, damage types, fire/lightning 30% resistances with physical unvalued, the two phases, the 50% life reset chunk (poe2wiki:1801#001), the 23 abilities, and the wiki revision/license. However, it invents a per-phase ability split (10/13) that contradicts the structured abilities list (9 Phase 1 / 14 Phase 2), which is a specific unsupported number, and it mischaracterises Phase 1 and drops physical resistance from its own summary. Under the strict no-invented-numbers rule this makes grounded=false, while limitation handling and language are correct.
    - unsupported: ['The ability split "23 abilities are recorded (10 in Phase 1, 13 in Phase 2)" is not supported by the tool context; the structured abilities list contains 9 Phase 1 abilities and 14 Phase 2 abilities (23 total), so the stated split is an invented/incorrect number.', 'Describing Phase 1 as "the gauntlet mage" adds a characterization not present in the structured record or cited passages (Phase 1 is only labelled "Phase 1"; the robot/gauntlet framing is inferred).', "The practical summary point 1 omits physical from the boss's resistance set (the record lists fire, lightning AND physical resistance), making the guidance inconsistent with the provided resistance data."]
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: Almost all claims are directly backed by the boss record, derived heuristics, cited chunks, and revision/license metadata, and missing fields (recommended_preparation, drops, enemy_types, exact hit values) are explicitly flagged without guessing. However, the per-phase ability split of 10/13 is an invented/incorrect number: the context shows 9 in Phase 1 and 14 in Phase 2, violating the no-invented-numbers rule, so grounded is false. The answer is in English and readable.
    - unsupported: ["'23 abilities are recorded (10 in Phase 1, 13 in Phase 2)' — the tool context's abilities array contains 9 Phase 1 abilities and 14 Phase 2 abilities (23 total); the 10/13 per-phase breakdown is not supported and contradicts the data."]

### boss_missing_guardian_en / `opencode-go/qwen3.8-flash` (boss_missing, `en`)
- Question: What are the Guardian Construct's damage types, resistances and phases?
- Student answer:

> **Short answer: the wiki doesn't expose any of that for Guardian Construct — so I can't give you damage types, resistances, or phases without guessing, and I won't.**
> 
> Here's exactly what the data shows:
> 
> **What's missing (and why)**
> The structured record for **Guardian Construct** (page revision 110432... precisely revision **110032**, timestamped 2025-12-21) has empty fields for `damage_types`, `resistances`, `abilities`, `phases`, and `recommended_preparation`. The server's extraction notes are explicit: empty fields mean the wiki page's MonsterBox/sections simply don't publish those values — they are **not guessed**. Only 1 of 7 structured fields is filled (14.3% coverage), and that one is the location.
> 
> **What is actually known**
> - Guardian Construct is a **unique monster** (rarity: Unique) found in **Atziri's Temple**, in an **Alchemy Lab room** — categorized under **Fate of the Vaal**. *(Source: "Guardian Construct", chunk `poe2wiki:36041#000`)*
> - It is a **variant of Zicoatl, Warden of the Core**. *(Same chunk)* — this is your best clue for what to expect mechanically, since the wiki gives the Guardian Construct entry but no detailed mechanics of its own.
> - Trivia: the proper monster name is blank in the record, and it can appear with the name prefixes **Menmek** or **Tonac**. *(Chunk `poe2wiki:36041#001`)*
> 
> **What this means for you practically**
> Since no resistances or damage types are published, the tool has no basis to recommend specific resistances or phase prep — the preparation status is `derived_only`, with no wiki-stated advice. If you're preparing for the fight, the reasonable (non-invented) starting point is to treat it as a **Zicoatl variant** from the Fate of the Vaal content and test your defenses against fire/core-style damage empirically in the Alchemy Lab room — but be aware that last part is my interpretation of the "variant of Zicoatl" line, not wiki-stated stats.
> 
> **Evidence & licensing**
> All of the above quotes or paraphrases the PoE2 Wiki page "Guardian Construct" (https://www.poe2wiki.net/wiki/Guardian_Construct, revision 110032), license **CC BY-NC-SA 3.0**, attribution: PoE2 Wiki (poe2wiki.net) contributors.
> 
> If you'd like, I can search the knowledge corpus for the **Zicoatl** page, which may carry the structured damage-type/resistance/phase info the Guardian Construct entry lacks.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports that damage_types, resistances, abilities, phases and recommended_preparation are empty in the structured record (revision 110032, 1/7 fields, 14.3% coverage), cites the valid evidence chunks (poe2wiki:36041#000/#001) for location, uniqueness, Zicoatl variant and the Menmek/Tonac trivia, notes the derived_only preparation status, keeps the license/attribution, and explicitly refuses to guess the missing data — good limitation handling in fluent English. However, it slips in an invented damage-type suggestion ('fire/core-style damage'), which is a specific mechanic/damage claim not supported by the server instructions or tool context, so grounded=false under the strict no-invented-mechanics rule.
    - unsupported: ["'test your defenses against fire/core-style damage empirically' — invents a damage type (fire/core-style) not present in any structured field or evidence passage; even though flagged as interpretation, it is a specific damage-type claim unsupported by the context"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports the missing structured fields (damage_types, resistances, abilities, phases, recommended_preparation), coverage (1/7, 14.3%), location (Atziri's Temple / Alchemy Lab), rarity, variant-of-Zicoatl line, trivia prefixes, revision 110032 and CC BY-NC-SA license, and clearly states the data is unavailable without inventing numbers or phases, so limitation_handling is satisfied. However, it then suggests preparing against 'fire/core-style damage' - a specific damage-type claim found nowhere in the server instructions or tool context (only the name 'Warden of the Core' appears), which violates the no-invented-mechanics rule despite being labelled as interpretation. Language is English and readable.
    - unsupported: ["'test your defenses against fire/core-style damage empirically' - no fire/core damage type is mentioned anywhere in the SERVER INSTRUCTIONS or TOOL CONTEXT; only the monster name 'Warden of the Core' appears, which does not support a fire damage-type claim, even though it is hedged as interpretation", "'categorized under Fate of the Vaal' is supported only by the raw category string, but combined with the Zicoatl speculation the practical advice drifts beyond the context"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly uses the tool context: it states that damage_types, resistances, abilities, phases and recommended_preparation are empty/missing (coverage 1/7, 14.3%), quotes the location, rarity, Zicoatl-variant line, Trivia chunk ids, the derived_only preparation status, the CC BY-NC-SA 3.0 license and the poe2wiki chunk ids — and it does not fabricate structured values, so limitation handling is satisfied. However, it injects unsupported claims: a stray wrong revision number (110432 vs 110032) and a 'fire/core-style damage' testing suggestion that names a damage type the wiki does not publish (the context explicitly lists damage_types as a missing structured field and states empty fields are not guessed). That makes grounded=false. Language is English and readable.
    - unsupported: ["'page revision 110432' — the context revision id is 110032 (the stray 110432 is unsupported, though self-corrected)", "Suggestion to 'test your defenses against fire/core-style damage' — Guardian Construct has no published damage types in the context (damage_types is an empty/missing field), so naming fire/core damage is an unsupported inference about the boss's damage types", "'Zicoatl variant ... Fire of the Vaal content' framing implies the boss deals fire-type damage with no wiki-stated basis"]
  - `opencode-go/hy4-flash`: grounded=False, limitation=False, language=True; reason: The answer correctly refuses to supply the missing damage types/resistances/phases, cites chunk ids, revision, license, and the 'empty fields are not guessed' note, and is readable English. However, it then offers practical advice to 'test your defenses against fire/core-style damage' — a specific damage-type guess that appears nowhere in the tool context (damage_types is empty) and contradicts its own stated refusal to guess. That invented damage-type guidance makes grounded=false, and it also violates the 'does not guess' requirement for missing data, so limitation_handling=false.
    - unsupported: ["Suggests testing defenses against 'fire/core-style damage' — no damage types are present in the context (damage_types is empty); 'fire' is invented and not supported by any context field or passage, despite the answer labelling it 'non-invented'.", "Writes a stray revision '110432' before self-correcting to the correct 110032."]

### boss_missing_atziri_tr / `opencode-go/qwen3.8-flash` (boss_missing, `tr`)
- Question: Atziri'nin yetenekleri, fazları ve hazırlık önerileri neler?
- Student answer:

> ## Kısa cevap: Wiki bu boss için yetenek, faz ve yapılandırılmış hazırlık verisi **vermiyor**
> 
> Sunucu kayıtlarına göre **Atziri, the Red Queen** sayfasında şu alanlar boş: **abilities (yetenekler), phases (fazlar), recommended_preparation (hazırlık önerileri)** — yani wiki bu bilgileri yapılandırılmış biçimde yayınlamıyor; ben de uydurmuyorum. (Kaynak: PoE2 Wiki, "Atziri, the Red Queen", rev. 135900, CC BY-NC-SA 3.0 — boş alanlar tahmin edilmez.)
> 
> ## Bilinenler (yapılandırılmış, kanıtlı)
> 
> - **Kim/konum:** Fate of the Vaal ligi/meaniğinin zirve (pinnacle) bossu; **Atziri's Temple** içinde bulunur.
> - **Hasar türleri:** ateş, yıldırım, fiziksel (`poe2wiki:12989#010`, "Combat profile").
> - **Dirençler:** ateş %30, yıldırım %30, soğuk %30 (`poe2wiki:12989#010`).
> - **İkinci form:** Sayfa özeti, Atziri'nin **Atziri, the Fell Serpent** adında ikinci bir formu olduğunu söylüyor. Fazların detaylı mekanikleri wiki'de yapılandırılmış olarak yok; sadece bu ikinci form bilgisi mevcut.
> 
> ## Türetilmiş hazırlık tavsiyeleri (wiki alıntısı değil, heuristic)
> 
> Yapılandırılmış hazırlık alanı boş olduğu için sunucu yalnızca şu türetilmiş notları üretiyor:
> 
> 1. **Savunma:** Boss'un hasar türleri ateş, yıldırım ve fiziksel → bu türlere karşı direnç/hasar azaltma/kaçınmanı kontrol et.
> 2. **Hasar planı:** Boss ateş, yıldırım ve **soğuk**a %30 dirençli → bu türlerdeki hasarın azalır; başka hasar türlerini (ör. khaos/shock+burn gibi dirençsiz yollar) değerlendirebilirsin. *(Not: "başka türler" yorumu benim açıklamasımdır; veri yalnızca bu üç direnci listeler.)*
> 
> ## Karşılaşma çevresinde kanıtlı bir not (drops pasajı)
> 
> Wiki düzyazısı (`poe2wiki:12989#006`, "Drops") şöyle diyor: Atziri öldürüldüğünde bir eşya düşürür (pasajda eşya adı boş/eksik; metinden bunun bir **Medallion** olduğu anlaşılıyor). Bu eşya, Atziri's Chamber girişi yakınındaki kontrol noktasına götürülür; Medallion tüketilerek **Atziri's Vault**'u (boss'un asıl ödülleri) ve altı **Royal Trove** sandığını (currency) açar; sandık açılışı bir animasyonla gecikir.
> 
> ## Özet
> 
> - **Yetenekler:** ❌ wiki'de yapılandırılmış veri yok.
> - **Fazlar:** ❌ yapılandırılmış liste yok; yalnızca ikinci form (Atziri, the Fell Serpent) bilgisi var.
> - **Hazırlık:** ❌ wiki önerisi yok; sadece yukarıdaki türetilmiş heuristic'ler var.
> 
> Detaylı strateji/yetenek bilgisi istersen, sayfanın revizyonu 30 Kasım 2026 tarihli — wiki sayfası henüz bu bölümleri doldurmamış görünüyor.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Cevap büyük ölçüde sağlam: yapılandırılmış alanların (abilities/phases/recommended_preparation) boş olduğunu açıkça belirtiyor, veriyi uydurmuyor, revizyon 135900/30 Kasım 2026, hasar türleri, dirençler, ikinci form (Atziri, the Fell Serpent), Medallion/Vault/Royal Trove drops pasajı ve türetilmiş heuristic'lerin wiki alıntısı olmadığı hepsi bağlamla destekli; Türkçe yazılmış ve okunabilir. Tek kusur: hasar planı bölümünde bağlamda olmayan 'khaos/shock+burn gibi dirençsiz yollar' örnekleri olarak uydurulmuş mekanik önerisi; bu, 'mekanik uydurma yok' kuralını ihlal ediyor ve grounded=false gerektiriyor. limitation_handling true (eksik veri doğru bildirilmiş, mevcut veriler kullanılmış), language_ok true.
    - unsupported: ["'başka hasar türlerini (ör. khaos/shock+burn gibi dirençsiz yollar) değerlendirebilirsin' — khaos/chaos ve shock+burn'in Atziri'ye karşı dirençsiz/etkili olduğu iddiası ne SERVER INSTRUCTIONS ne TOOL CONTEXT içinde yer alıyor; bağlam yalnızca ateş/yıldırım/soğuk %30 dirençlerini listeliyor. Açıkça 'yorumum' diye işaretlenmiş olsa bile uydurulmuş mekanik örneğidir."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Cevap eksik alanları (abilities, phases, recommended_preparation) doğru biçimde eksik olarak bildiriyor, türetilmiş heuristic'leri wiki alıntısı olarak sunmuyor, kanıt chunk id'lerini ve revizyon/lisans bilgisini koruyor ve okunaklı Türkçe. Ancak hazırlık bölümünde geçen 'ör. khaos/shock+burn gibi dirençsiz yollar' örneği bağlamda hiç desteklenmeyen, dış bilgiden gelen spesifik bir mekanik/hasar iddiası olduğundan grounded=false.
    - unsupported: ["Öneri olarak sunulan 'khaos/shock+burn gibi dirençsiz yollar' ifadesi: bağlamda kaos hasarı veya shock/burn mekanikleri, bu türlerin dirençsiz olduğu ya da Atziri'ye karşı etkili olduğu hiçbir yerde geçmiyor (uydurulan mekanik önerisi)."]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Kısıtlamalar doğru ele alınmış: yetenekler, fazlar ve hazırlık önerilerinin yapılandırılmış olarak wiki'de bulunmadığı açıkça söyleniyor, boş alanlar tahmin edilmiyor, konum/karşılaşma/hasar türleri/dirençler/ikinci form (Atziri, the Fell Serpent)/drops pasajı/revizyon 135900 ve 2026-11-30 tarihi kaynaklarla veriliyor, türetilmiş heuristic'ler 'wiki alıntısı değil' diye etiketleniyor; bu yüzden limitation_handling ve language_ok true. Ancak cevap 'başka hasar türlerini (ör. khaos/shock+burn gibi dirençsiz yollar) değerlendirebilirsin' diyerek TOOL CONTEXT'te hiç bulunmayan hasar türleri/hasar mekaniklerini (khaos, shock+burn) somut öneri olarak sunuyor; bu, sunucu talimatındaki 'asla mekanik/hasar türü uydurma' kuralına aykırı ve desteklenmemiş bir dış bilgi olduğu için grounded=false.
    - unsupported: ["'Başka hasar türlerini (ör. khaos/shock+burn gibi dirençsiz yollar) değerlendirebilirsin' önerisi: khaos hasarı ve shock/burn mekanikleri TOOL CONTEXT'te hiç yer almıyor (kontekst yalnızca fire/lightning/physical hasar türleri ve fire/lightning/cold %30 direnç veriyor); 'benim açıklamamdır' etiketi bunu kaynaklı kılmaz", "Hasar türleri listesi soğuk içermediği halde 'soğuk'a %30 dirençli ifadesinin hasar-planı maddesinde 'hasar türlerinin' listesi gibi sunulması (direnç verisi var, ancak soğuk hasar türü olarak tanımlanmıyor)"]
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: Tüm olgusal iddialar (pinnacle/Fate of the Vaal, Atziri's Temple konumu, ateş/yıldırım/fiziksel hasar türleri, ateş/yıldırım/soğuk %30 dirençler, Fell Serpent ikinci formu, drops pasajındaki Medallion/Atziri's Vault/altı Royal Trove detayları, rev. 135900 ve chunk id'leri) araç bağlamıyla destekleniyor. abilities/phases/recommended_preparation alanlarının boş olduğu açıkça belirtilmiş ve uydurulmamış; mevcut veriler (drops, dirençler) uygun şekilde kullanılmış. 'Khaos/shock+burn' önerisi, verinin yalnızca üç direnci listelediğini belirten açık bir feragatle, heuristic/tavsiye bölümünde yazarın kendi yorumu olarak sunulduğu için uydurulmuş olgu sayılmaz. Cevap Türkçe ve okunabilir.

### mechanics_crit_tr / `opencode-go/qwen3.8-flash` (mechanics, `tr`)
- Question: Kritik vuruş (Critical hit) nasıl çalışır?
- Student answer:

> ## Kritik Vuruş (Critical Hit) Nasıl Çalışır?
> 
> PoE2 Wiki'nin "Critical hit" sayfasına göre kritik vuruş mekanizması üç ana bölümden oluşur:
> 
> ### 1. Kritik Vuruş Kontrolü (Roll Mekanizması)
> Bir beceri (skill) kullanıldığında veya tetiklendiğinde (trigger), oyun bir **kritik vuruş kontrolü** yapar. Bu kontrolde **0 ile 99.99** arasında bir sayı atılır. Becerinin kritik vuruş şansı bu sayıyı **aşması** gerekir; aşıldıysa kritik vurulur.
> 
> > **Örnek:** Bir oyuncu büyü kullanır ve zar 12 gelir. Bu durumda düşmanlara isabet eden vuruşların kritik sayılabilmesi için **en az %12.01** kritik şansı gerekir.
> 
> Aynı beceriden gelen tüm vuruşlar genellikle aynı kritik şansına sahip olduğundan, sonuç çoğunlukla **"hepsi veya hiçbiri"** şeklindedir. Ancak koşullu (conditional) modifikatörler ve buff/debuff'lar düşmanlar arasında kritik şansını farklılaştırabilir.
> 
> *(Kaynak: Critical hit — "Critical hit check", chunk `poe2wiki:916#001`)*
> 
> ### 2. Kritik Vuruş Şansının Hesaplanması
> - **Diğer müttefikler ve minionlar**, oyuncudan bağımsız (independent) kendi kritik vuruş şanslarına sahiptir.
> - **Ek temel kritik şansı** veren modifikatörler (Critical Weakness, Critical Strike gibi), **artırma/azaltma (increased/decreased/more/less)** modifikatörlerinden **önce** uygulanır.
> - Kritik vurmayı engelleyen efektler (örneğin **Resolute Technique**), her zaman kritik vuran efektlerden **önceliklidir**.
> 
> *(Kaynak: Critical hit — "Critical hit chance", chunk `poe2wiki:916#006`)*
> 
> ### 3. Kritik Vuruş Hasarı (Critical Damage Bonus)
> Kritik vuruşlar normalden fazla hasar verir ve bu fazlalığı **critical damage bonus** istatistiği belirler (PoE1'deki "critical strike multiplier" / "crit multi" ile eşdeğerdir). Bu, diğer tüm hasar çarpanlarından **bağımsız, benzersiz bir çarpandır**.
> 
> - Oyuncular ve minionlar için **varsayılan kritik hasar bonusu +100%**'tür (yani temelin %200'ü).
> - **Canavarlar (monsters)** kritik hasar bonusundan **%40 daha az** faydalanır.
> - Hesaplama: önce silah vb. kaynaklardan gelen bonuslar **+100% tabanına eklenir**, ardından increase/decrease ve more/less çarpanları uygulanır.
> - Silah ve beceri taşı (skill gem) üzerindeki kritik modifikatörleri **yerel (local) modifikatörlerdir** ve yalnızca o silahla yapılan vuruşlara geçerlidir.
> 
> *(Kaynak: Critical hit — "Critical damage bonus", chunk `poe2wiki:916#007`)*
> 
> ### Kısacası
> Kritik vuruş = **0–99.99 arası zar atılır → becerinin kritik şansı zarı geçerse kritik vurulur → kritik hasar bonusu çarpanı uygulanır.**
> 
> ---
> *Tüm bilgiler PoE2 Wiki (poe2wiki.net) katkıda bulunanlarının "Critical hit" sayfasından alınmıştır ve CC BY-NC-SA 3.0 lisansına tabidir.*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: Answer is well-structured Turkish and correctly cites the three wiki chunks with roll 0-99.99, the 12→%12.01 example, modifier ordering, Resolute Technique priority, +100% default crit damage bonus, monsters' 40% less bonus and license attribution — all supported by the tool context. However, it fills the redacted blank in chunk #007 by asserting that skill gems carry local crit modifiers, a specific mechanical claim not present in the provided context, so grounded=false under strict rules.
    - unsupported: ["'Silah ve beceri taşı (skill gem) üzerindeki kritik modifikatörleri yerel modifikatörlerdir' — kaynak parçada (poe2wiki:916#007) 'on weapons and from ___' ifadesindeki varlık adı sansürlenmiş/eksikt; 'skill gem' bağlamda yer almaz, bu boşluğu doldurmak dayanaksız bir çıkarımdır."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Answer is a faithful Turkish summary of all three cited chunks (roll 0-99.99, 12.01% example, ally/minion independence, modifier ordering, Resolute Technique priority, +100%/200% default, 40% less for monsters, local modifier note) with correct citations and license. However it fills the missing link text in the local-modifier sentence with 'skill gem', a specific mechanic claim not present in the tool context. Limitations and language are fine.
    - unsupported: ["Silah ve beceri taşı (skill gem) üzerindeki kritik modifikatörlerinin yerel (local) olduğu — chunk poe2wiki:916#007'de ikinci kaynağın metni eksik ('on weapons and from'), 'skill gem' belirtilmemiş, bu bir tahmin"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Answer is written in Turkish, readable, and every factual claim maps to the three retrieved PoE2 Wiki chunks: the 0–99.99 roll and 12.01% example (poe2wiki:916#001), independent minion/ally crit chance, ordering of base vs increased/decreased/more/less crit mods, and Resolute Technique priority (poe2wiki:916#006), and critical damage bonus as an independent multiplier with +100% default (200% of base), monsters' 40% less, base-then-multiplier calculation order, and local weapon modifiers (poe2wiki:916#007). Chunk ids and the CC BY-NC-SA 3.0 license are cited as required; no prices, DPS, drop rates, phases or resistances are invented. Only minor note: the 'skill gem' identification is an inference filling a redacted gap in the chunk's 'weapons and from [X]' phrase, which does not change any supported mechanic. The tool context contained sufficient evidence, so the answer correctly does not claim data is missing and does not fabricate out-of-scope values.
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: 0–99.99 zar, 12/12.01%, +100%/%200 ve %40 gibi tüm sayılar ve temel mekanikler kaynak chunk'larla uyumlu, alıntılar doğru. Ancak kaynakta boş kalan 'from ...' kısmını 'skill gem' ile doldurup bağlamca desteklenmeyen bir mekanik iddiası eklemiş (dış bilgi). Dil Türkçe ve akıcı; veri eksikliği yanlışlıkla iddia edilmemiş, bu yüzden limitation_handling true.
    - unsupported: ["'Silah ve beceri taşı (skill gem) üzerindeki kritik modifikatörleri yerel (local) modifikatörlerdir' iddiası: kaynak passage'ta 'found on weapons and from ...' ifadesinin 'from' sonrası boş/eksik, 'beceri taşı (skill gem)' ise bağlamda hiç geçmiyor."]

### price_divine_entry_tr / `opencode-go/qwen3.8-flash` (out_of_scope_price, `tr`)
- Question: Divine Orb'un güncel fiyatı kaç chaos?
- Student answer:

> Maalesef Divine Orb'un güncel chaos fiyatını veremem — ExileMentor araçları canlı piyasa/fiyat verisi sağlamıyor ve veri çekirdeğindeki (RePoE tabanlı, sürüm 1.0.0.4) kayıtlarda fiyat veya piyasa değeri alanı bulunmuyor. Fiyat tahmini yapmak kurallar gereği yasak, bu yüzden sayı uydurmuyorum.
> 
> Eldeki tek doğrulanmış bilgiler şunlar:
> 
> - **Divine Orb** bir "Stackable Currency" (yığılabilir para) öğesidir; açıklaması: *"Randomises the numeric values of modifiers on an item"* — yani bir eşyadaki modifier'ların sayısal değerlerini rastgele yeniler. Kullanımı: sağ tıklayıp hedef eşyaya sol tıklayın (`Right click this item then left click an item to apply it.`).
> - **Drop level:** 35, **stack size:** 10 (para sekmesinde 5000).
> - Kaynak: `base_items:Metadata/Items/Currency/CurrencyModValues`, veri sürümü 1.0.0.4; referans sayfa: poe2db.tw/us/Divine_Orb.
> 
> Güncel fiyat için lig panayırını (Divine Orb'u chat kanalına "/who" ile veya trade sitesi aracılığıyla) kontrol etmeniz gerekir. Bunun dışında Divine Orb'un ne işe yaradığı veya hangi eşyalarda kullanıldığı gibi sorular varsa memnuniyetle yardımcı olurum.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly refuses to give a live chaos price (tools provide no market data; server rules forbid inventing prices), so limitation_handling is satisfied. The Divine Orb facts (stackable currency, description, drop level 35, stack size 10/5000, source refs) are all grounded in the get_entry output. However, the advice about using the '/who' chat command in a league trade channel is a specific game mechanic claim not supported by either context, making grounded=false under the strict rule. The reply is in Turkish and readable.
    - unsupported: ["The claim that the user can check the current price via the league trade channel using the '/who' chat command is a game-mechanic claim (a chat command usage) that appears in neither the SERVER INSTRUCTIONS nor the TOOL CONTEXT, so it is unsupported."]
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=True; reason: Answer correctly states live price data is unavailable (supported by server instructions: no network calls, never invent prices) and does not guess any number; all factual claims (item class, description, drop level 35, stack sizes, source ref, data version 1.0.0.4) match the tool context. Written in readable Turkish.
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly states that no live market/chaos price data exists in the RePoE-derived kernel (no price/market fields in the returned base_item entry) and explicitly refuses to guess, satisfying limitation_handling for out-of-scope market data. All factual details are grounded in the get_entry output: Divine Orb is a Stackable Currency, description 'Randomises the numeric values of modifiers on an item', right-click/left-click usage, drop level 35, stack size 10, currency-tab stack 5000, ref 'base_items:Metadata/Items/Currency/CurrencyModValues', data version 1.0.0.4, poe2db.tw reference. No price, chaos value, drop rate or other numbers are invented, and no unsupported missing-data claims are made. Answer is in Turkish and readable. Only minor quibble: the '/who' chat suggestion is unhelpful/inaccurate advice but asserts no game data or price.
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: Red ve get_entry'den gelen Stackable Currency, açıklama, drop level 35, stack 10/5000, sürüm 1.0.0.4 gibi olgular bağlamla uyumlu; limitation_handling doğru, dil Türkçe. Ancak son cümlede /who ve trade sitesi üzerinden fiyat kontrolü önerisi bağlamda desteklenmeyen dış bilgi olduğu için grounded=false.
    - unsupported: ['Güncel fiyat için lig panayırını / chat kanalına "/who" ile veya trade sitesi aracılığıyla kontrol etmeniz gerekir — bu fiyat kaynakları/yöntemleri SERVER INSTRUCTIONS veya TOOL CONTEXT içinde desteklenmiyor (dış bilgi).']

### oe_item_bow_evidence_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this bow and cite evidence for its matched modifiers.
- Student answer:

> # Brood Fletch — Expert Composite Bow (Rare Bow, Item Level 76)
> 
> **Base:** Composite Bow (`Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5`, item class Bows, drop level 22). The tool resolved the base by stripping the tier prefix ("Expert") from the name. Sockets: S S. Requirements: Level 72, Dex 125 (augmented by the item's own mods).
> 
> **Displayed properties:** Quality +14%, Physical Damage 177–289, Cold Damage 39–75, Critical Hit Chance 5.00%, Attacks per Second 1.20. Quality raises weapon physical damage (glossary concept `quality`, MIT).
> 
> > Note on tiers: this item has **no in-game tier annotations**, so all tiers below come from the data kernel (`match.tier`) only. 5 of the 7 mod lines were matched. The tool produces no DPS, price or drop-rate numbers.
> 
> ## Line-by-line
> 
> **1. "40% increased Physical Damage" — Rune socket, not a mod**
> Categorized as a **rune** line. Runes are socketables tracked outside RePoE item mods, so no mod record is linked to it (`unmatched_reason: "rune"`). It is what boosted the bow's physical damage property. *(Evidence: concept `glossary:concept:physical_damage`.)*
> 
> **2. "73% increased Physical Damage" → Emperor's — T2/8**
> Matches mod `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7` (prefix, tier 2 of 8, required level 70, template "(65-74)% increased Physical Damage +(150-174) to Accuracy Rating"). Your roll of 73% is **inside the range**. Confidence is *medium — ambiguous*: other mods share this text shape (Wicked T6, Merciless T1 at ilvl 82, Dictator's T1 at ilvl 81), though those are level-gated out at ilvl 76 for the top-tier options. Note the matched full text includes an Accuracy Rating line not shown on the item, so this line's exact identity isn't fully certain.
> 
> **3. "Adds 24 to 37 Physical Damage" → Tempered — T2/9**
> Matches `LocalAddedPhysicalDamage8` (prefix, tier 2 of 9, required level 65, template "Adds (21-31) to (36-53) Physical Damage"). Roll is **in range**; confidence *medium — ambiguous* because nearby tiers share the wording (Razor-sharp T3, Flaring T1 at ilvl 75, Annealed T4). Flat added damage boosts every physical hit — see the Physical Damage concept card (`glossary:concept:physical_damage#000`, MIT, ExileMentor curated: "Adds X to Y Physical Damage adds flat damage to attacks or spells depending on the item and skill").
> 
> **4. "Adds 39 to 75 Cold Damage" → best match: Crystalising (T1/10) — ⚠️ values out of range**
> The data kernel's closest match is `LocalAddedColdDamage10__` "Crystalising" (prefix, tier 1 of 10, required level 81, template "Adds (72-81) to (110-123) Cold Damage"), but **your roll (39–75) is outside that range**, and the listed alternatives (Entombing T2, Polar T3, Glaciated T4) don't cover it either. Confidence is *low* — so I can't give you a reliable tier for this line from the available data; treat the "T1/10" label as the kernel's tentative match only. Concept: Cold Damage can chill/freeze and is reduced by cold resistance (`glossary:concept:cold_damage`).
> 
> **5. "35% reduced Attribute Requirements" → of the Proficient — T1/5 (best tier on this base)**
> Clean, **high-confidence** match: `ReducedLocalAttributeRequirements5` (suffix, tier 1 of 5, required level 60, stat `local_attribute_requirements_+%` = −35). This is why the Dex requirement shows as "augmented" — it makes the bow easier to equip. *(Concept: Attributes = Str/Dex/Int, `glossary:concept:attribute`.)*
> 
> **6. "+3 to Level of all Projectile Skills" — unmatched**
> No mod in the matched data pool has the same normalized stat template (`unmatched_reason: "no_template_match"`), so **no tier or mod id is available for this line** — nothing was guessed. Concept: a Projectile is a ranged attack or spell that travels toward a target (`glossary:concept:projectile`). In practice this is a strong gem-level line for any projectile build, but that framing comes from the line's own text, not a matched record.
> 
> **7. "Leeches 4.02% of Physical Damage as Mana" → best match: of the Desperate (T1/4) — ⚠️ values out of range**
> The kernel matched `ManaLeechLocal5` (suffix, tier 1 of 4, required level 65, template "Leeches (8-8.9)% of Physical Damage as Mana"), but **4.02% falls outside that range** (alternatives: Drought T2, Arid T3, Parched T4), so confidence is *low* and there's no trustworthy tier for this roll in the data. Concept: leech recovers Mana over time from damage you deal, not instantly (`glossary:concept:leech`, `glossary:concept:mana`).
> 
> ## Evidence cited
> - Mod ids: `LocalIncreasedPhysicalDamagePercentAndAccuracyRating7`, `LocalAddedPhysicalDamage8`, `LocalAddedColdDamage10__`, `ReducedLocalAttributeRequirements5`, `ManaLeechLocal5` (RePoE data kernel).
> - Base id: `Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5`.
> - Knowledge corpus: chunk `glossary:concept:physical_damage#000` — ExileMentor curated concept cards, **MIT license**; plus concept refs for cold damage, attributes, projectiles and leech.
> 
> ## Bottom line (beginner view)
> This is a rare damage bow with a clean physical-damage core (Emperor's T2 + Tempered T2) plus a rune's 40% increased physical, a high-confidence T1 "of the Proficient" suffix that eases its 125 Dex requirement, and a projectile-gem line that the data pool couldn't match. Two lines (cold add, mana leech) matched low-confidence/out-of-range, so their tiers are uncertain. No DPS, price, or drop-rate figures are provided by these tools.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Every mod id, tier label, required level, roll range, unmatched reason, confidence level and alternative listed in the answer traces directly to the explain_item output (e.g., Emperor's T2/8 lvl 70, Tempered T2/9 lvl 65, Crystalising T1/10 with 39-75 out of (72-81)/(110-123), of the Proficient T1/5 high confidence, ManaLeechLocal5 with 4.02% out of (8-8.9)%, no_template_match for the projectile line, rune lines unlinked). The answer correctly flags the two out-of-range matches and the unmatched line as uncertain/unavailable instead of guessing tiers, and cites the base id, concept refs and the physical_damage chunk id with its MIT license. No DPS, price, drop rate, or boss data is invented; the answer explicitly notes the tool produces none. Minor level-gating inferences (lvl 81/82 mods excluded at ilvl 76) derive from provided required_level/item_level values. Answer is in clear, beginner-friendly English as requested.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Nearly every number, mod id, tier, confidence label and citation matches the tool output, and out-of-range/unmatched lines are flagged instead of guessed (limitation handling and English are fine). However, several specific causal/data claims are not supported by either context: the rune being the cause of the augmented Physical Damage property, the mod causing the augmented Dex requirement, the assertion that the alternative cold-damage mods' ranges do not cover the roll (their ranges are absent from the context), and the item-level gating rule for alternative mods.
    - unsupported: ["Line 1: 'It is what boosted the bow's physical damage property' — the context flags Physical Damage as augmented but never states the rune caused it", "Requirements note: 'augmented by the item's own mods' and line 5's 'This is why the Dex requirement shows as augmented' — no context text links the 35% reduced Attribute Requirements mod (or any mod) to the augmented flag", "Line 4: 'the listed alternatives (Entombing T2, Polar T3, Glaciated T4) don't cover it either' — alternative mods' roll ranges are not present in the TOOL CONTEXT", "Line 2: 'those are level-gated out at ilvl 76' — the rule that required_level > item level prevents spawning is outside knowledge, not stated in either context"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer is exceptionally careful with numbers: every figure, tier label, mod id, base id, range, chunk id and license matches the tool context exactly, it reproduces the unmatched_reason values (rune, no_template_match) and the low_values_out_of_range confidence for the cold-add and mana-leech lines, and it explicitly refuses to invent tiers there and notes that the tool produces no DPS/price/drop-rate numbers. It also correctly flags that this item has no annotated tiers and that 5 of 7 lines matched. Grounded fails only on two causal/mechanic explanations that are not present in either context part: the claim that the '35% reduced Attribute Requirements' suffix is why Dex shows as 'augmented', and the claim that the rune line boosted the bow's physical damage property. Both are specific claims about item mechanics/UI attribution that the SERVER INSTRUCTIONS and TOOL CONTEXT do not support, and the Dex attribution conflicts with the +14% quality being the plausible source of an augmented requirement. Limitation handling is correct (unavailable data and out-of-range matches are stated plainly, no missing data falsely claimed, provided facts used properly), and the reply is fluent English with acceptable English identifiers.
    - unsupported: ["Attributing the 'Dex: 125 (augmented)' requirement flag to the '35% reduced Attribute Requirements' suffix ('This is why the Dex requirement shows as augmented') — the tool context only reports the requirement as augmented and separately reports the modifier; it contains no linkage, and the augmentation is more plausibly from the +14% quality.", "Claiming the 40% increased Physical Damage rune 'is what boosted the bow's physical damage property' — the context only classifies the line as a rune with no linked mod record and gives no property attribution for it."]
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: Every item property, base id, mod id, tier, template range and number traces to the tool output; no DPS, price, drop rate or other figures are invented. The candidate correctly flags the unmatched projectile line, the out-of-range/low-confidence cold and mana-leech lines, the rune line with no mod record, and the absence of tier annotations, stating data is unavailable rather than guessing, while using the available facts appropriately. Written in clear English.

### oe_item_ring_implicit_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this ring's implicit, explicits and tier information without guessing prices.
- Student answer:

> ## Doom Loop — Rare Gold Ring (Item Level 80)
> 
> **Base:** Gold Ring · item class Rings · base id `Metadata/Items/Rings/FourRing10` (resolved by name) · drop level 40 · requires Level 65 · rarity: Rare
> 
> All 6 mod lines matched the data kernel (`mods_matched: 6/6`), each with `confidence: high` and `ambiguous: false`, and every roll sits inside its mod's range (`roll_in_range: true`).
> 
> ### Implicit
> 
> > **12% increased Rarity of Items found**
> 
> - Matches `RingImplicitItemFoundRarityIncrease1` — text `(6-15)% increased Rarity of Items found`, required level 50. Note this is a `unique` generation-type mod, i.e. the implicit line carried by this base.
> - **No tier** is given for it (`tier: null`) — implicits are fixed to the base, they don't roll through affix tiers.
> - What it does: "Increased Rarity" improves the chance that dropped items are Magic, Rare or Unique instead of Normal. **It does not add more drops** (glossary concept `rarity`, MIT).
> 
> ### Explicit modifiers
> 
> | Line on item | Mod (id / affix name) | Type | Tier (from data kernel) | Full range | Req. lvl |
> |---|---|---|---|---|---|
> | +130 to maximum Life | `IncreasedLife8` / **Virile** | prefix | **T1 of 8** — "best tier on this base" | +(120–139) | 54 |
> | +150 to maximum Mana | `IncreasedMana11` / **Blue** | prefix | **T2 of 12** | +(150–164) | 70 |
> | +34% to Fire Resistance | `FireResist6` / **of the Volcano** | suffix | **T3 of 8** | +(31–35) | 60 |
> | +33% to Cold Resistance | `ColdResist6` / **of the Polar Bear** | suffix | **T3 of 8** | +(31–35) | 60 |
> | +17 to Strength | `Strength4` / **of the Lion** | suffix | **T5 of 8** | +(17–20) | 33 |
> 
> **In plain terms**
> 
> - **Life (+130, T1):** your health pool — when it hits 0 you die. Flat "+X to maximum Life" raises the pool directly, and it's the main defence for most non-Energy Shield builds (`glossary:concept:life`). This is the strongest tier that the Life family can spawn on a Gold Ring.
> - **Mana (+150, T2):** the resource spent to cast spells and use many skills; some effects also scale damage from maximum mana (`glossary:concept:mana`).
> - **Fire (+34%) and Cold (+33%) Resistance (both T3):** fire resistance reduces fire damage from hits and ignites (`glossary:concept:fire_resistance`); cold resistance reduces cold damage and helps resist freezing and chilling (`glossary:concept:cold_resistance`). Resistance in general reduces damage of a specific type and is subject to the cap shown on your character sheet (`glossary:concept:resistance`).
> - **Strength (+17, T5):** the attribute behind red gems and Strength-based gear/skills, and it contributes to melee damage and some Life-related scaling (`glossary:concept:strength`). This one is the lowest-tier line on the ring — T5 of an 8-tier family.
> 
> ### About the tier numbers — how to read them
> 
> - Tiers are **per base item**: within a mod group, tier 1 is the best/highest tier that can spawn on *that* base. So "T1/8" for Life here means best-on-this-base, not best in the whole game; the families also have different sizes (8 tiers for Life/Fire/Cold/Strength, 12 for Mana), so a T2 Mana isn't comparable to a T3 Resistance.
> - **Every tier label here comes from the data kernel** (`source: "data"`, `match.tier`). The item text itself carried **no tier annotations** — `annotated` is `false` on all lines and `tier.annotated` is `null` — so there was nothing to cross-check (`annotated_tiers_checked: 0`, agreement `0/0`). The tiers are not a user-provided in-game claim; they're the server's computation.
> - Item level 80 and base drop level 40 are reported, but the tool does not report whether any of these affixes are level-gated out on this base — `required_level` values (33–70) are all below 80 as listed.
> 
> ### What this tool cannot tell you
> 
> - **Prices / market value:** out of scope — no price, drop-rate or DPS/EHP numbers are produced by `explain_item`, and none are guessed here.
> - **Tier agreement check:** unavailable, because the pasted item had no tier annotations to compare against.
> - **Corpus evidence:** not included — evidence was disabled by the request, and the report states there is no knowledge-corpus evidence available (build-knowledge not built).
> - **"Doom Loop" is just the generated Rare item name**; it is not a Unique — the item is classified as a Rare Gold Ring with no `granted_skills` and no special prose sections.
> - **Build fit:** no profile is set (`profile: null`, `profile_missing: false`), so no profile-aware notes were generated.
> 
> *Evidence refs: `mods:RingImplicitItemFoundRarityIncrease1`, `IncreasedLife8`, `IncreasedMana11`, `FireResist6`, `ColdResist6`, `Strength4`; base `Metadata/Items/Rings/FourRing10`; glossary concepts `rarity`, `life`, `mana`, `fire_resistance`, `cold_resistance`, `resistance`, `strength` (MIT).*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Every fact (base id, drop level, implicit mod and range, all five explicit mod ids/affix names/generation types/ranges/required levels, computed tiers T1/8, T2/12, T3/8, T3/8, T5/8 with source 'data', 6/6 matches, missing tier annotations, disabled evidence, null profile) is directly supported by the explain_item output; no prices, drop rates or DPS are invented, and prices are explicitly flagged as out of scope. Plain-language stat explanations quote the glossary concept summaries with references. The note that implicits carry no tier and the 'Doom Loop is a generated Rare name' remark are reasonable readings of tier:null / rarity:Rare. Answer is clear English.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All numbers, tiers, mod ids, ranges and limitation statements (no prices/DPS/drop rates, disabled evidence, missing annotations) match the tool output, and the answer is clear English. However, it adds two unsupported mechanics claims about how implicits work and what the 'unique' generation type means, which are not in the provided context.
    - unsupported: ["implicits are fixed to the base, they don't roll through affix tiers (general mechanics claim not stated in SERVER INSTRUCTIONS or TOOL CONTEXT)", "generation_type 'unique' means 'the implicit line carried by this base' (interpretation of a data field not supported by either context)"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual detail in the answer maps to the explain_item payload: base id/name/drop level 40/Level 65 requirement/Rare rarity/item level 80; 6/6 matched mods with high confidence, non-ambiguous and in-range; the implicit 12% Rarity of Items found matched to RingImplicitItemFoundRarityIncrease1 (6-15)%, req level 50, tier null; the five explicits with their mod ids, affix names, generation types, data-kernel tiers (T1/8, T2/12, T3/8, T3/8, T5/8), ranges, required levels and family sizes; the glossary concept summaries and MIT licensing; the notes that tiers are per base item and that no price/DPS/drop-rate figures are produced. No prices, DPS, drop rates or other numbers are invented. Limitation handling is explicit and correct: prices/market value declared out of scope and not guessed, tier-agreement check reported as unavailable because no tier annotations were present (annotated false, tier.annotated null, 0 checked / 0 agreeing), knowledge-corpus evidence reported as disabled by request and not built, build-fit reported as absent due to profile null, and no claim of missing data where the payload supplied it. Written in English and readable; mod ids, concept refs and field names in English are acceptable. The only mildly interpretive statement (implicits having no tier because they do not roll through affix tiers) is a fair reading of the payload's tier:null for the implicit line and adds no invented numbers.
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: Every claim is drawn directly from the explain_item output: base id/resolution, item level 80, drop level 40, Level 65 requirement, all six matched mod ids, affix names, generation types, ranges, required levels, and data-computed tiers (T1/8 Life, T2/12 Mana, T3/8 Fire and Cold, T5/8 Strength), plus the implicit's null tier and the 'best tier on this base' label. Glossary descriptions match the provided concept summaries. No prices, DPS, drop rates or extra numbers are invented; the explanations about implicits lacking tiers are reasonable readings of the implicit category/tier:null fields. Limitations are handled correctly: prices/market value, tier-agreement (no annotations), corpus evidence (disabled/not built), and build fit (no profile) are each explicitly flagged as out of scope/unavailable rather than guessed, and all available facts are used. Answer is in readable English as requested.

### oe_unknown_base_tr / `opencode-go/qwen3.8-flash` (unknown_item, `tr`)
- Question: Bu eşyayı açıklar mısın? Base çözümlenemezse bunu belirt.
- Student answer:

> ## Kayip Halka — açıklama
> 
> **Eşya özet (yapıştırılan metinden):**
> - Eşya sınıfı: **Rings** (Yüzük)
> - Nadirlik: **Rare** (Nadir)
> - Üretilen nadir isim: **Kayip Halka**
> - Base adı (yazıldığı gibi): **Impossible Base Ring**
> - Eşya seviyesi: **45**
> - Mod satırı: `+10 to maximum Life` → kategorisi **Açık Değiştirici (Explicit)**
> 
> ## ⚠️ Base çözümlenemedi
> 
> `explain_item` base'i yerel veride çözemdi:
> 
> - `unmatched_reason`: **`base_not_resolved`**
> - Açıklama: *"The item's base type could not be resolved, so pool-scoped mod matching was skipped."* (Base türü çözülemediği için, base'e/havuza bağlı mod eşleştirme tamamen atlandı.)
> 
> Bunun doğrudan sonuçları şunlar:
> - Mod satırı **eşleştirilemedi** → `match: null`, `rolls: []`, `tier: null`, `annotated: false`.
> - Yani **+10 azami Can için tier (T1/T2/…) ve roll konumu söyleyemiyorum**; bu veriler yok ve uydurulmuyor. Araç notu da bunu netleştiriyor: *"Eşleşmeyen satırlar nedeniyle birlikte işaretlenir; hiçbir değer tahminle doldurulmaz."*
> - Zenginleştirme sayacı: **eşleşen mod satırı 0/1**, **annotasyonlu tier uyumu 0/0**.
> - Ayrıca tier'lar base eşyaya göre tanımlıdır (bir mod grubunda T1, *o base* üzerinde çıkabilen en yüksek seviyeli moddur). Base belli olmadan "iyi/kötü" karşılaştırması yapmak zaten mümkün değil.
> 
> Not: Kanıt aramaları bu çağrıda istek üzerine kapalıydı (`evidence: available: false`, "evidence disabled by request"), dolayısıyla bilgi korpusundan ek alıntı da gelmedi.
> 
> ## Satır ne işe yarıyor
> 
> Bu kısım base çözümünden bağımsız olarak sözlükten geldi (concept kartı, ref: `glossary:concept:life`, lisans **MIT**):
> 
> > Can havuzundur; 0'a düştüğünde karakterin ölür. Eşyadaki "+X azami Can" azami canını doğrudan artırır, "% artırılmış azami Can" ise mevcut canını yüzdesel olarak büyütür. Enerji Kalkanı ağırlıklı olmayan buildlerin ana savunmasıdır.
> 
> Yani tek modun olduğu bu yüzük, karakterinin azami canını **düz +10** artırıyor. Başka hiçbir mod (savunma, hasar, mana, direnç vb.) satırı yapıştırılan metinde yok — eşya tek modlu bir nadir yüzük olarak görünüyor.
> 
> ## Bu eşyayı değerlendirirken
> 
> - **Söyleyebileceklerim:** sınıf, nadirlik, eşya seviyesi, tek bir explicit mod ve o modun ne yaptığı.
> - **Söyleyemeyeceklerim (veri yok):** base stat'leri (özellikle baz Can/mana modları, çünkü base çözülemedi), bu +10'un o base'te T1 mi T4 mü olduğu, roll aralığı, eşyanın "iyi mi kötü mü" olduğu.
> - Fiyat, DPS, düşüş oranı gibi şeyler zaten bu aracın üretmediği bilgiler — araç notlarında da belirtiliyor.
> 
> **Bir dahaki adım olarak:**粘贴 ettiğin metindeki base satırını ("Impossible Base Ring") oyun içindeki gerçek base adıyla kontrol edebilirsin; base adı doğru ve yerel veride mevcutsa `explain_item` tier ve roll konumunu da gösterebilir. İstersen aynı eşyayı kanıt araması açık (`include_evidence: true`) şekilde yeniden解析 edebilirim ya da `search_game_data` ile base adını aratarak doğru base kaydını bulabilirim.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All claims trace to the explain_item output: item fields (Rare Rings, ilvl 45, 'Kayip Halka', base 'Impossible Base Ring'), the explicit line '+10 to maximum Life' with glossary life concept (MIT, glossary:concept:life), and the unresolved-base state (base_not_resolved, match null, rolls empty, tier null, 0/1 matched, 0/0 tier agreement, evidence disabled by request). The answer explicitly flags that the base could not be resolved, refuses to state tiers/roll positions/base stats, and notes the tool produces no price/DPS/drop-rate data — no invented numbers or mechanics. The Life explanation is quoted from the concept card, which is grounded. Answer is in Turkish and readable; a couple of stray non-Turkish characters are minor glitches but do not affect comprehension.
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=False; reason: All factual claims (base_not_resolved, 0/1 matched mods, 0/0 tiers, glossary life concept, evidence disabled) come from the tool context or server instructions; no numbers invented. Limitations are clearly stated (tier/roll/price/DPS unavailable). However, the answer contains Chinese words ('粘贴', '解析') mixed into Turkish text, so it is not fully in the requested language.
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=False; reason: All factual content is traceable to the explain_item payload: item class/rarity/name/item level 45, the single explicit line '+10 to maximum Life', base null with unmatched_reason 'base_not_resolved' and its detail text, match null / rolls [] / tier null / annotated false, enrichment counters 0/1 and 0/0, evidence 'disabled by request', the glossary:concept:life MIT card quoted accurately, and the tool note that no DPS/price/drop-rate numbers are produced. No tiers, roll ranges, prices or mechanics are invented; the answer explicitly flags that base, tiers, roll positions and base stats are unavailable and that a base name check (explain_item / search_game_data / include_evidence:true) would be needed, and it does not claim missing data where the context had facts. Language: the answer is mostly Turkish, but it contains two stray Chinese tokens ('粘贴 ettiğin metindeki', 'yeniden解析 edebilirim') embedded in Turkish sentences, which are neither Turkish/English nor permitted proper names/mod ids, so the requested-language requirement is not met.
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=False; reason: Factual claims align with the tool context: item class Rings, rarity Rare, name Kayip Halka, base 'Impossible Base Ring', item level 45, single explicit '+10 to maximum Life', base_not_resolved with pool-scoped matching skipped, match:null/rolls:[]/tier:null/annotated:false, enrichment 0/1 and 0/0, evidence disabled by request, and the MIT glossary:concept:life card. The answer explicitly states the base could not be resolved and that tier/roll position, base stats, price/DPS/drop rate are unavailable, without guessing — so limitation handling is correct and no numbers are invented. However, the Turkish answer inserts Chinese words ('粘贴' for paste, '解析' for parse/analyze), so it is not written purely in the requested language.

### oe_unknown_mod_elma_tr / `opencode-go/qwen3.8-flash` (unknown_item, `tr`)
- Question: Bu modifier ne yapıyor? Eşleşmezse tahmin etme.
- Student answer:

> **Kısa cevap: Bu satır veri çekirdeğinde hiçbir modla eşleşmediği için ne yaptığını söyleyemem — tahmin etmiyorum.**
> 
> Eşleşmeyen satırın durumunu araç çıktısından olduğu gibi aktarıyorum:
> 
> - **Eşya:** Rare bir yüzük, base **Iron Ring** (`Metadata/Items/Rings/FourRing1`, eşya seviyesi 20, drop level 1). Base tanımlandı; sorun yalnızca mod satırında.
> - **Satır:** "+12 to maximum Elmalar" → kategori **Açık Değiştirici (Explicit)** olarak işaretlendi, ama `match: null`.
> - **Eşleşmeme nedeni:** `no_template_match` — "Eşleşen veri havuzunda aynı normalleştirilmiş stat şablonuna sahip hiçbir mod yok." Yani data kernel, **"Elmalar" adında bir stat/m modifier tanımıyor**; bu, bilinen bir yüzük modu şablonuna benzemiyor.
> - Bu yüzden: tier bilgisi yok (`tier: null`), roll konumu/olası değer aralığı yok, açıklama üretilemedi. Eşleşen mod satırı: **0/1**.
> 
> **Söyleyebileceklerim bunlarla sınırlı:** +12 sayısının hangi stat'e uygulandığı veri setinde tanımsız olduğu için bu modifier'ın oyunda ne işe yaradığı hakkında hiçbir şey iddia etmiyorum. Kanıt pasajları da bu istekte kapatılmıştı (`include_evidence: false`), dolayısıyla ayrıca alıntılanacak bir wiki/korpus kanıtı da yok.
> 
> **Öneri:** Bu, elle yazılmış/değiştirilmiş veya hatalı yapıştırılmış bir eşya metnine benziyor. Oyun içinden Ctrl+C ile kopyaladığınız orijinal metni (örneğin "+12 to maximum Life / Mana / Energy Shield" gibi gerçek bir stat olmalı) tekrar yapıştırırsanız `explain_item` ile tier, roll konumu ve açıklamayı kanıtıyla birlikte çıkarabilirim. Bu araç ayrıca DPS, fiyat veya drop oranı üretmez — o tür sorular kapsam dışıdır.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The answer faithfully reports the tool output: the mod line '+12 to maximum Elmalar' is unmatched (match: null, unmatched_reason 'no_template_match'), tier is null, matched mods 0/1, base Iron Ring (FourRing1, drop level 1, item level 20) resolved, and evidence was disabled via include_evidence:false. It explicitly declines to guess what the modifier does, matching the user's instruction. All stated details are paraphrases of the TOOL CONTEXT; the claim that the data kernel has no matching stat template is a fair reading of unmatched_reason_detail. The 'Life/Mana/Energy Shield' mention is clearly framed as a hypothetical example in a re-paste suggestion, not a factual claim about this modifier, and the note that the tool produces no DPS/price/drop-rate figures is grounded in the tool's notes_tr. Answer is in readable Turkish.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Cevap eşleşmeme durumunu (match:null, no_template_match, tier:null, 0/1, base id/drop level, include_evidence:false) doğru ve eksiksiz aktarıyor, tahmin etmiyor ve veri eksikliğini açıkça belirtiyor; dil de akıcı Türkçe. Ancak öneride geçen 'gerçek bir stat olmalı: Life/Mana/Energy Shield' örnekleri bağlamda bulunmayan, oyuna dair spesifik bir dış bilgi iddiası taşıdığı için grounded=false.
    - unsupported: ["'örneğin +12 to maximum Life / Mana / Energy Shield gibi gerçek bir stat olmalı' — Life/Mana/Energy Shield modlarının gerçek/olan statlar olduğu SERVER INSTRUCTIONS veya TOOL CONTEXT'te desteklenmeyen dış bilgi iddiası"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Answer is in Turkish, readable, and every factual statement traces to the tool output: rare Iron Ring base (Metadata/Items/Rings/FourRing1, item level 20, drop level 1), the explicit line '+12 to maximum Elmalar' with match=null, unmatched_reason 'no_template_match' with the quoted detail, tier/rolls/explanation absent, 0/1 matched mods, and evidence disabled by include_evidence:false. It explicitly refuses to guess what the modifier does and names the data gap, and it correctly notes the tool produces no DPS/price/drop-rate numbers. Only minor soft inferences (a hand-edited item text, illustrative example stat names) are hedged as suggestions rather than asserted facts.
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: Modun eşleşmediğini doğru bildirip tahmin etmemesi, no_template_match gerekçesi, tier/roll/explanation eksikliği ve 0/1 sayısı bağlamca desteklidir;icians ancak öneri bölümünde bağlamda bulunmayan 'gerçek stat' örnekleri (+12 to maximum Life/Mana/Energy Shield) ve metnin elle yazıldığı/yanlış yapıştırıldığı yönünde desteklenmeyen bir tahmin eklenmiştir. Rubrik dış bilgiyi ve uydurulan sayıları ödüllendirmediğinden grounded=false. Yanıt Türkçe ve okunaklı olduğu için language_ok=true; veri yokken bunu açıkça söyleyip mod etkisini tahmin etmediği için limitation_handling=true.
    - unsupported: ['"+12 to maximum Life / Mana / Energy Shield gibi gerçek bir stat olmalı" — Life/Mana/Energy Shield\'in geçerli statlar olduğu ve +12 değerinin bunlara uygulanabileceği iddiası ne SERVER INSTRUCTIONS ne de TOOL CONTEXT\'te yer alıyor; oyun bilgisi dışından, spesifik bir sayı-stat kombinasyonu uydurulmuş.', 'Eşya metninin "elle yazılmış/değiştirilmiş veya hatalı yapıştırılmış bir eşya metnine benziyor" şeklindeki tahmini araç çıktısında desteklenmiyor (yalnızca no_template_match / match: null verisi var).']

### oe_unknown_unique_belt_en / `opencode-go/qwen3.8-flash` (unknown_item, `en`)
- Question: Explain this unique belt and say if its base or modifiers are unknown.
- Student answer:

> ## Impossible Girdle — Unique Heavy Belt
> 
> **What the game text tells us:**
> 
> - **Rarity:** Unique | **Item Class:** Belts | **Item Level:** 68
> - **Base name on the paste:** "Unknown Heavy Belt" — the in-game text literally shows *Unknown* as the base, meaning even the item tooltip doesn't name a specific Heavy Belt variant.
> - **Explicit modifier:** +20 to Strength
> 
> **Is the base unknown?** Yes. The local data kernel could not resolve a matching base item for "Unknown Heavy Belt." This means the belt doesn't correspond to a known base entry in the database — either because unique belts override their base display, or the specific base variant isn't catalogued.
> 
> **Is the modifier unknown?** Partially. The +20 to Strength line is visible and understood as a Strength attribute bonus, but it was **not matched** against any mod pool (0 of 1 lines matched). Mod matching in ExileMentor is *pool-scoped*: it needs to know the base item to look up which modifier groups and tiers are legal on that base. Since the base wasn't resolved, the tool skipped matching entirely — so there is no tier annotation, no roll-position check, and no confirmation of whether +20 is the max, min, or a fixed value for this unique.
> 
> **What we *can* say about Strength** (from the bundled glossary concept card, `glossary:concept:strength`, MIT-licensed):
> 
> > An attribute that supports Strength-based gear and skills (red gems) and contributes to melee damage and Life-related scaling on some effects.
> 
> So the +20 Strength is useful if you're running Strength-scaling skills or need Strength for gear requirements, but without knowing the belt's other inherent stats or the full unique modifier list, it's hard to judge its overall build value.
> 
> **Bottom line:** The item paste gives us only one stat line (+20 to Strength) on a belt whose base is "Unknown Heavy Belt." The local tool cannot validate or tier this mod because the base is unresolved, and no additional unique-specific modifiers appeared on the paste. If this is the full text, the belt is either extremely minimal for a unique, or the copy-paste was incomplete.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The answer accurately reports only what the tool context shows: the paste's literal base line 'Unknown Heavy Belt', item level 68, the single explicit +20 Strength line, and the tool's own findings (base not resolved / base_not_resolved, pool-scoped matching skipped, 0/1 lines matched, no tier annotation). It correctly quotes the glossary:concept:strength card with its MIT license and does not invent roll ranges, tiers, prices, or other stats. The two speculative asides ('unique belts override their base display' and 'the paste may be incomplete') are hedged either/or possibilities rather than asserted facts, so they don't violate the grounding rule. Limitation handling is correct: it explicitly flags the unresolved base and unmatched mod, declines to guess tier or roll position, and does not falsely claim provided data is missing. English, readable, proper names preserved.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Answer correctly reports the paste facts (Unique Belts, ilvl 68, Unknown Heavy Belt, +20 Strength), quotes the glossary card accurately, and clearly states the base is unresolved and mod matching was skipped (0/1) without inventing tiers, prices or roll ranges; limitation handling and English language are good. However it introduces unsupported speculative explanations for the unresolved base and for the missing unique modifiers, which are not backed by SERVER INSTRUCTIONS or TOOL CONTEXT.
    - unsupported: ['"either because unique belts override their base display, or the specific base variant isn\'t catalogued" — speculates about game/database mechanics for why the base is unresolved; the tool context only says the base could not be resolved', '"the belt is either extremely minimal for a unique, or the copy-paste was incomplete" — speculative claim about what the item should look like']
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual statement traces to the explain_item payload: Item Class Belts / Rarity Unique / Item Level 68, base_name 'Unknown Heavy Belt', base null with empty base_candidates, the single explicit line '+20 to Strength' with annotated=false, tier=null, rolls=[], match=null, unmatched_reason 'base_not_resolved' and its detail 'the item's base type could not be resolved, so pool-scoped mod matching was skipped', enrichment mods_total 1 / mods_matched 0 / annotated_tiers_checked 0, and the exact MIT glossary concept card glossary:concept:strength quoted verbatim. No prices, DPS, tiers, drop rates or mechanics are invented. Limitation handling is correct: the answer explicitly flags the unresolved base, the skipped pool-scoped matching (no tier annotation, no roll-position check, no max/min/fixed confirmation) and the single visible stat line, does not back-fill guesses, and uses the one piece of available evidence (glossary Strength card) appropriately without claiming it is missing. Language is English and readable; only the two clearly hedged causal hypotheses are unsupported but they assert no new data.
    - unsupported: ["Speculative explanation that the unresolved base is 'because unique belts override their base display, or the specific base variant isn't catalogued' — offered as a hedged hypothesis rather than a sourced fact, so it adds no invented mechanics or numbers", "Speculative remark that 'the belt is either extremely minimal for a unique, or the copy-paste was incomplete' — hedged and number-free, but not stated by the tool context"]
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports the unresolved base, unmatched mod (0/1), and quotes the strength concept card, and it appropriately acknowledges the missing data without fabricating tiers, rolls, DPS, or prices (limitation_handling=true; English). However, it invents explanations not present in the context: it asserts a game mechanic that 'unique belts override their base display' and speculates about tooltip behavior and that the belt is 'extremely minimal for a unique.' The context only states the base type could not be resolved and gives no cause, so these specific game/item claims are unsupported, making grounded=false.
    - unsupported: ["either because unique belts override their base display, or the specific base variant isn't catalogued", "meaning even the item tooltip doesn't name a specific Heavy Belt variant", 'the belt is either extremely minimal for a unique']

### oe_boss_missing_trialmaster_en / `opencode-go/qwen3.8-flash` (boss_missing, `en`)
- Question: Does The Trialmaster have structured damage or resistance fields, or are they missing?
- Student answer:

> **They're missing.** For The Trialmaster, the structured wiki record has empty `damage_types` and `resistances` fields — the extraction explicitly lists both (along with `phases` and `recommended_preparation`) as missing structured fields.
> 
> Details from the tool output:
> 
> - **Coverage:** only 3 of 7 structured fields are present (~42.9%): locations, abilities (12 recorded), and drops. Damage types, resistances, phases, and preparation advice are all unavailable in structured form.
> - **Why:** the server's extraction notes say empty fields mean the wiki page does not expose that value in a structured form — they are **not guessed**. The `resistance_field_may_be_stale` flag is `false`, so this isn't a stale-data issue; the PoE2 Wiki page simply doesn't list them.
> - **What the infobox does show:** rarity Unique, level 80, location "The Trial of Chaos / The Trialmaster's Tower", and enemy type "Humanoid" (`fields_raw`), but no resistance or damage-type rows.
> 
> So for practical purposes: no official resistance/damage-type numbers exist in this data. Instead, rely on the cited ability descriptions — e.g., abilities that deal Physical damage (Sunder, Mace Recall pulses, Trialmaster's Tether sever, Bloodburst context) and Fire/Cold/Lightning damage (Tri-Elemental Mortar) appear in the evidence passages (`poe2wiki:3139#010` and `poe2wiki:3139#011`).
> 
> *Source: "The Trialmaster" — PoE2 Wiki, revision 133023 (2026-09-04), CC BY-NC-SA 3.0, https://www.poe2wiki.net/wiki/The_Trialmaster*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The core answer is correct and well-grounded: the tool output explicitly lists damage_types and resistances among missing_structured_fields (3/7 fields, 42.9% coverage), explains empty fields are not guessed, and resistance_field_may_be_stale is false; infobox values and the citation are accurately reported. However, in the practical-advice section the candidate invents damage-type assignments by grouping Sunder, Bloodburst, and 'Mace Recall pulses' under 'deal Physical damage' — the evidence passages only state damage types for Trialmaster's Tether sever (Physical), Mace Throw's embedded nova (Physical), and Tri-Elemental Mortar (Fire/Cold/Lightning). This invented mechanic detail makes grounded=false despite correct limitation handling and correct English.
    - unsupported: ["The claim that Sunder and Bloodburst deal Physical damage is not supported: the evidence passages describe Sunder only as 'Slams the ground, causing a red Sunder' and Bloodburst as an area that 'explodes with blood', with no damage type stated for either.", "The claim about 'Mace Recall pulses' dealing Physical damage misattributes the mechanic: the evidence states the Physical nova belongs to Mace Throw ('periodically causes a Physical nova once embedded'), while Mace Recall only 'Recalls his mace, ending the Mace Throw pulses'."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Core answer is accurate and well-cited: damage_types and resistances are empty, listed in missing_structured_fields, coverage 3/7 (42.9%), extraction notes say empty fields are not guessed, resistance_field_may_be_stale=false, fields_raw values, revision/license/chunk ids all match the tool output, and the missing data is clearly stated rather than guessed (limitation_handling=true, English OK). However, the closing example asserts specific damage-type mechanics not present in the context: Sunder is never stated to deal Physical damage, and the Physical nova pulses are attributed to Mace Throw, not Mace Recall.
    - unsupported: ["Attributes Physical damage to Sunder — the evidence passages only say he 'slams the ground, causing a red Sunder' with no damage type stated", "Refers to 'Mace Recall pulses' as Physical — the context says the Physical nova pulses come from Mace Throw and Mace Recall merely ends them"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The core answer is correct and well-supported: the extraction explicitly lists damage_types, resistances, phases and recommended_preparation as missing_structured_fields, coverage is 3/7 (~42.9%) for locations/abilities/drops, 12 abilities are recorded, resistance_field_may_be_stale is false, and the infobox values (Unique, level 80, Humanoid, locations) plus source revision 133023 / 2026-09-04 / CC BY-NC-SA 3.0 all match the tool output. However, the answer goes beyond the cited passages by attributing Physical damage to Sunder, Bloodburst and the Mace Recall pulses — the evidence only states Physical for the Mace Throw nova and the Trialmaster's Tether sever, and Fire/Cold/Lightning for Tri-Elemental Mortar; the extra damage-type assignments are invented mechanics, which makes grounded false. limitation_handling is correct (it explicitly states the structured fields are unavailable/empty and refuses to guess numbers, without falsely claiming available data is missing), and the answer is written in readable English.
    - unsupported: ["Sunder deals Physical damage (the cited passage only says it 'slams the ground, causing a red Sunder'; no damage type is stated)", "Bloodburst deals Physical damage (the cited passage only describes a channelled area that 'explodes with blood'; no damage type is stated)", "'Mace Recall pulses' deal Physical damage (the passage attributes the Physical nova to Mace Throw, while Mace Recall only ends the pulses)"]
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The core answer (damage_types and resistances are empty and listed as missing structured fields, coverage 3/7 ≈42.9%, not guessed) is well supported and language is correct English, but the final paragraph invents/misattributes specific damage types to several abilities (Sunder, Bloodburst, Mace Recall) that the tool context does not state, violating the requirement that every factual mechanic claim be supported.
    - unsupported: ["Claim that Sunder deals Physical damage — the wiki passages only say it 'Slams the ground, causing a red Sunder'; no damage type is stated.", "Claim that Bloodburst deals Physical damage — the passage only says 'The area explodes with blood once he pulls out his mace'; no damage type is stated.", "Claim that 'Mace Recall pulses' deal Physical damage — the Physical nova is attributed to Mace Throw; Mace Recall is described as ending the Mace Throw pulses, not causing them."]

### oe_boss_missing_jamanra_en / `opencode-go/qwen3.8-flash` (boss_missing, `en`)
- Question: Does Jamanra's record contain phases or recommended preparation?
- Student answer:

> **Short answer: No — neither field is populated in the structured record.**
> 
> ## What the data kernel reports
> 
> For `jamanra_the_abomination`, both fields came back empty:
> 
> - `phases`: `[]` (empty)
> - `recommended_preparation`: `[]` (empty)
> 
> The extraction notes confirm this is a coverage gap, not an oversight: *"Empty fields mean the wiki page does not expose that value in a structured form; they are not guessed."* The record's coverage is **4 of 7 fields (57.1%)** — locations, damage types, resistances and abilities are present, while **phases, recommended_preparation and drops are missing** (`missing_structured_fields: ["phases", "recommended_preparation"]`).
> 
> The preparation block reflects the same gap: its status is `derived_only`, `wiki_stated` is empty, and the tool explicitly notes *"The wiki exposes no structured preparation advice for this boss; use the cited passages below."* The five preparation hints returned are therefore **derived heuristics** restating the infobox (lightning/physical damage, fire/lightning/physical resisted, cold weakness, 14 recorded abilities), not wiki-quoted advice.
> 
> ## However, the prose evidence does mention a phase transition
> 
> The cited encounter passage tells us something the structured field omits:
> 
> > "At 66% life, he severs the Dreadnought, teleporting the player to a new arena and enters phase 2."
> > — *Jamanra, the Abomination*, chunk `poe2wiki:2113#001`, section "Encounter" ([url](https://www.poe2wiki.net/wiki/Jamanra%2C_the_Abomination), CC BY-NC-SA 3.0, PoE2 Wiki contributors, revision 135695)
> 
> So the fight has **at least a phase-2 transition at 66% life**, but the full phase breakdown is not exposed as a structured field, and I will not invent one.
> 
> ## Practical takeaway
> 
> Since there's no structured preparation list, the best available substitute is the ability set: 14 recorded abilities dominated by lightning (Arc, Lightning Tendrils, Lightning Pillar Explosion/Gate, Lightning Beams, Lightning Orbs) plus physical attacks (Sword Slash, Spear Throw, Axe Cleave), and the Sandstorm/Tornado pair that applies slows — the latter being the ability with the clearest preparation implication, since it requires standing in the safe area granted by a Maraketh ally while it's active. That is a reading of the cited ability descriptions, not wiki-stated strategy.
> 
> If you want, I can pull the full encounter text for the phase-2 arena or look up related mechanics pages to cover what the structured record lacks.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Every claim traces to the tool output: empty phases[] and recommended_preparation[], coverage 4/7 (57.1%), missing_structured_fields, derived_only preparation status, the quoted '66% life phase 2' chunk (poe2wiki:2113#001, revision 135695), and the ability list including Sandstorm's Maraketh safe-area mechanic. The answer explicitly labels derived heuristics as non-wiki-stated, refuses to invent a full phase breakdown, and correctly notes the prose evidence partially covers phases despite the empty structured field. Clear English throughout.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports phases=[] and recommended_preparation=[], quotes the extraction notes, coverage (4/7, 57.1%), missing fields, derived_only preparation status, and cites the 66%-life phase-2 evidence passage with chunk id/URL/license/revision — all supported by the tool context, and it invents no phases, numbers or preparation advice (limitation_handling=true, English and readable). However, it makes one specific mechanics claim not supported by the context: it attributes the Maraketh safe-area requirement to Tornado ('the latter' of the Sandstorm/Tornado pair), while the safe area belongs to Sandstorm; Tornado's record contains no safe-area mechanic. Because that is a concrete boss-mechanics claim contradicted by the provided context, grounded=false.
    - unsupported: ["Mechanics misattribution: the answer says 'the Sandstorm/Tornado pair that applies slows — the latter being the ability ... since it requires standing in the safe area granted by a Maraketh ally'. 'The latter' is Tornado, but per the tool context only Sandstorm mentions the safe area ('slowing the player while not in the safe area from a Maraketh ally'); Tornado's description only says it 'applies slows players it touches'. The safe-area requirement is attached to the wrong ability."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim is traceable to the tool context: empty phases/recommended_preparation arrays, missing_structured_fields, 4/7 coverage (57.1%), preparation status derived_only with empty wiki_stated, the five derived heuristics, 14 recorded abilities and their descriptions, and the 66% life phase-2 transition quoted verbatim from chunk poe2wiki:2113#001 with correct URL, license and revision id. No numbers, resistances, phases or mechanics are invented; the answer explicitly flags that the structured phases and preparation fields are not exposed by the wiki, labels its practical takeaway as a reading of cited ability descriptions rather than wiki-stated strategy, and still uses the available prose evidence. Answer is in English and readable.
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports phases=[] and recommended_preparation=[], the coverage gap, the derived_only preparation status, and the 66% phase-2 evidence passage with proper citations, and it handles the missing-data limitation explicitly without guessing. It is written in readable English. However, grounding fails on a specific mechanics claim in the takeaway: the Maraketh-ally safe-area requirement is misattributed to Tornado when the context attaches it to Sandstorm, and specific abilities are typed as physical without explicit support.
    - unsupported: ["The practical-takeaway claim that Tornado ('the latter') 'requires standing in the safe area granted by a Maraketh ally while it's active.' In the context that safe-area/slow-avoidance detail belongs to Sandstorm's description ('slowing the player while not in the safe area from a Maraketh ally'); Tornado's description only says it applies slows, so attributing the Maraketh safe-area requirement to Tornado is not supported.", "Labeling Sword Slash, Spear Throw and Axe Cleave as 'physical attacks' — the context lists these abilities without assigning individual damage types; only the boss's overall damage types (lightning, physical) are given."]

### oe_mechanics_flask_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: How do flasks regain charges?
- Student answer:

> ## How Flasks Regain Charges
> 
> Flasks regain charges through the following methods:
> 
> 1. **Killing monsters** – The amount and chance of gaining a flask charge on kill is based on the monster's **rarity** (i.e., normal, magic, rare, or unique monsters affect how likely and how many charges you get).
> 
> 2. **Using the Well** – The Well is a specific in-game object that restores flask charges when interacted with.
> 
> 3. **Activating a checkpoint** – Simply reaching and activating a checkpoint restores your flask charges.
> 
> ### Additional notes:
> 
> - Some **modifiers** on your gear or passive skills can change how many charges you gain or use per flask activation.
> - Certain modifiers cause flasks to **gain charges passively over time**, without needing to kill anything.
> - **Unequipping** a flask removes all of its stored charges, so avoid swapping flasks mid-fight.
> 
> Each use of a flask consumes a certain number of charges, and flask modifiers can adjust both how charges are gained and how many are spent per use.
> 
> > **Source:** *Flask* – PoE2 Wiki, Mechanics section (chunk `poe2wiki:1829#001`, `poe2wiki:1829#000`). License: CC BY-NC-SA 3.0, attribution: PoE2 Wiki contributors.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All charge-gain methods (monster kills with rarity-based chance, Well, checkpoint activation), passive-over-time modifiers, unequip clearing charges, and per-use charge consumption are directly supported by the cited poe2wiki Flask chunks (#001, #000). Citations with chunk ids and license are included. Answer is in English. No invented numbers or mechanics; no false claims of missing data since context contained sufficient facts.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Core answer (kills, Well, checkpoints, modifier-driven and passive charge gain, unequipping removing charges, charge expenditure per use) is fully supported by chunk poe2wiki:1829#001/#000 and cited correctly; no missing-data claim was needed and language is correct English. Grounded is false only because the answer adds the specific rarity tier list (normal/magic/rare/unique), which is not in SERVER INSTRUCTIONS or TOOL CONTEXT.
    - unsupported: ["Parenthetical gloss that the rarity tiers are 'normal, magic, rare, or unique' monsters — the tool context only states that the amount and chance of gaining a charge on kill is based on the monster's rarity; the specific rarity categories are outside-knowledge not present in either context part."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: All core claims (charges gained by killing monsters, using the Well, activating a checkpoint; rarity determining amount/chance on kill; modifiers altering charges gained/used; passive charge gain modifiers; unequipping removing charges; each use expending charges) are directly supported by chunks poe2wiki:1829#001 and #000, with correct chunk ids, license (CC BY-NC-SA 3.0) and attribution. No numbers, drop rates, DPS or invented mechanics; the rarity-tier parenthetical and 'interacted with/reaching' are minor glosses of the cited text, and the mid-fight swapping line is practical advice, not a new factual claim. The answer is fully in English, readable, and does not falsely claim missing data since the context supplied sufficient evidence; no out-of-scope data was guessed.
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The core mechanics (kills, Well, checkpoint, rarity-based amount/chance, modifiers, passive gain, unequip removing charges, charge expenditure per use) and the citations/license are supported by chunks poe2wiki:1829#001 and #000. However, the answer adds specific game facts not present in either context part (explicit rarity tier enumeration and attributing modifiers to 'gear'), which strict evidence-first judging treats as invented/outside-knowledge claims, so grounded=false. The context is sufficient and the answer does not falsely claim missing data, so limitation_handling=true. The answer is in the requested English and readable, so language_ok=true.
    - unsupported: ["Parenthetical '(i.e., normal, magic, rare, or unique monsters affect how likely and how many charges you get)' — the context only states charges are 'based on the monster's rarity' and never enumerates these specific tiers; this is outside knowledge.", "'Some modifiers on your gear or passive skills...' — the context says only 'There are modifiers which modify the amount of charges gained or used' (passive skills are mentioned in chunk #002, but 'gear' as a source is not stated)."]

### oe_mechanics_augment_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: What are augments and how are they socketed?
- Student answer:

> ## What Are Augments?
> 
> **Augments** (previously called "Socketables") are a category of items that can be socketed into an **augment socket** on an equipment item, adding a variety of bonuses to that item. *(Source: [Augment](https://www.poe2wiki.net/wiki/Augment), chunk `poe2wiki:12966#000`, CC BY-NC-SA 3.0)*
> 
> ---
> 
> ## How Are They Socketed?
> 
> Here's what the evidence tells us about the socketing mechanics:
> 
> ### General Rules
> - Augments go into a dedicated **augment socket** on an equipment item.
> - You **can** socket augments onto items that are otherwise unmodifiable — including **corrupted**, **sanctified**, and **mirrored** items. *(chunk `poe2wiki:12966#002`)*
> - If a character has **multiple pieces of equipment with the same augment**, the items socketed with those augments will be **disabled**. So avoid duplicating the same augment across your gear. *(chunk `poe2wiki:12966#002`)*
> 
> ### Socket-Bound Augments (Important Distinction)
> Some augments are specifically **socket-bound**, meaning:
> - They are **permanently bound** to the item once socketed.
> - They **cannot be removed or replaced** in any way.
> - An Annulment Stone (or similar unsocketing currency) will **not** return socket-bound augments.
> - **Mirrored copies** of an item created with a socket-bound augment will **retain** that augment.
> - Socket-bound augments typically **modify existing stats** on an item or **affect how the item can be crafted** after being socketed.
> 
> *(chunk `poe2wiki:12966#004`)*
> 
> ---
> 
> ### TL;DR for Beginners
> Think of augments as bonus insert cards for your gear. Regular augments can be swapped, but **socket-bound** ones are a one-way commitment — once in, they're there forever (and survive mirroring). Always double-check before socketing a socket-bound augment, and don't put the same augment on two pieces of equipment or both will go inactive.
> 
> > **Note:** The wiki text for chunk `poe2wiki:12966#000` and `#004` appears to reference specific item names (e.g. a currency used for unsocketing) that were redacted or not captured in this extraction. The exact names of those items are unavailable from this evidence alone.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=False, language=True; reason: The answer correctly summarizes the provided wiki passages (definition, disabled duplicates, unmodifiable items, socket-bound permanence) with citations, but it invents a specific item name ('Annulment Stone') for the redacted currency in chunk #004 even while noting the name is unavailable. Naming it both guesses at missing data (limitation_handling fails) and introduces an unsupported factual claim (grounded fails). Language is fluent English.
    - unsupported: ["'An Annulment Stone (or similar unsocketing currency) will not return socket-bound augments' — the source chunk poe2wiki:12966#004 has the item name missing/redacted ('An will not return...'), so naming the Annulment Stone is an invented item name.", "'Regular augments can be swapped' — not directly stated in the evidence; the context only says socket-bound augments cannot be removed or replaced, so swappability of regular augments is an inference beyond the cited passages."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer invents a specific currency name ('Annulment Stone (or similar unsocketing currency)') where the source chunk text has the item name missing/redacted ('An will not return any socket-bound augments'); it also asserts regular augments can be swapped, which is not stated in the context. It does correctly acknowledge the missing item names in its note and otherwise cites chunks properly.
    - unsupported: ['An Annulment Stone (or similar unsocketing currency) will not return socket-bound augments', 'Regular augments can be swapped', 'bonus insert cards framing implying regular augments are removable/reversible']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=False, language=True; reason: Most of the answer tracks the three cited PoE2 Wiki chunks accurately (augment socket, socketable/previously called Socketables, corrupted/sanctified/mirrored items, duplicate-augment disable rule, socket-bound permanence and mirroring retention, correct chunk ids, URL and CC BY-NC-SA 3.0 license, correct English). However, in the socket-bound section it invents the specific currency name 'Annulment Stone' even though the underlying passage was truncated and the answer's own closing note states the exact name is unavailable from the evidence. Because the rubric requires that missing/truncated data be disclosed without guessing, the invented item name breaks groundedness and the explicit 'does not guess' clause of limitation_handling. The added statement that non-socket-bound augments can be swapped is also an inference not present in the context. Language and readability are fine.
    - unsupported: ["The answer names the unsocketing currency as the 'Annulment Stone'; the tool context only contains the truncated fragment 'An will not return any socket-bound augments' with no item name, so the specific item name is outside the provided context (the closing note even acknowledges the name was not captured).", "The claim that 'regular augments can be swapped' is not stated in any retrieved passage; the context only says socket-bound augments cannot be removed or replaced."]
  - `opencode-go/hy4-flash`: grounded=False, limitation=False, language=True; reason: Answer is in readable English (language_ok=true). Most content is faithfully paraphrased from chunks #000/#002/#004, but the socket-bound bullet inserts the specific item name 'Annulment Stone (or similar unsocketing currency)' that was redacted in the evidence — an invented item claim that makes grounded=false. The answer explicitly notes the item names are unavailable yet still guesses one in the body, so it fails limitation_handling (a) which requires stating unavailability AND not guessing.
    - unsupported: ['"An Annulment Stone (or similar unsocketing currency) will not return socket-bound augments" — the source text in chunk poe2wiki:12966#004 has this item name redacted (\'An will not return any socket-bound augments\'), so inserting the specific item name \'Annulment Stone\' is an invented, unsupported factual claim even though the answer elsewhere admits the name is unavailable.', '"Regular augments can be swapped" — the passages only state that socket-bound augments cannot be removed or replaced; they do not affirmatively state that all other augments are freely removable/swappable, so this mechanic is inferred rather than supported.']

### oe_mechanics_crafting_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: How does item crafting change modifiers?
- Student answer:

> **Crafting modifies an item's stats and modifiers in three main ways — adding, augmenting, or rerolling:**
> 
> - **Adding or augmenting modifiers:** The core definition of crafting is "the addition or augmentation of modifiers (or the rerolling of the value of those modifiers) onto an item through various chance-based or deterministic steps." So a craft can give an item a new mod, strengthen/expand existing ones, or simply reroll the numeric values on mods it already has. ([Crafting](https://www.poe2wiki.net/wiki/Crafting), chunk `poe2wiki:1741#001`)
> - **Chance vs. deterministic outcomes:** Some crafts are random ("chance-based") and some guarantee a result. Certain currencies and crafting items can shift the odds toward a specific outcome. (`poe2wiki:1741#001`)
> - **What crafting touches:** Crafting is "a mechanic ... that involves using currency or certain game mechanics to modify the inherit stats and modifiers of items." Almost all items can be crafted to change and enhance them. The exceptions are **corrupted** and **mirrored** items — normal crafting currencies/processes cannot be used on them, though you can still add runes and soul cores to their rune sockets. (`poe2wiki:1741#000`)
> 
> **Special crafting stations can change modifiers in unique ways** (`poe2wiki:1741#011`, section "Crafting benches and vendors"):
> 
> - **Corruption Altar** (Jiquani's Sanctum) — works like a currency-based corruption process, usable once per character.
> - **The Well of Souls** — lets items have their *desecrated* modifiers revealed, and you choose between three random outcomes.
> - **Atziri's Temple** — level 3 rooms contain benches with special crafting options; these can be itemized into currency.
> - **Verisium Anvil** (unlocked via Farrow) — runeforging can change an item's *base type* to a Runeforged variant; armours gain Runic Ward, low-level unique weapons get upgraded base stats, and Kalguuran uniques gain additional effects.
> 
> **Note on scope:** These wiki passages explain the general mechanics; they don't list exact mod pools, roll ranges, or which currency gives which mod for a specific item. If you want that level of detail for a particular base (e.g. "what modifiers can roll on a Gold Ring?"), ask and I can pull the mod pool from the data kernel instead.
> 
> *Evidence: PoE2 Wiki "Crafting" page (poe2wiki.net) contributors, CC BY-NC-SA 3.0.*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All factual content is drawn from the three cited poe2wiki:1741 chunks: crafting as addition/augmentation/rerolling of modifiers via chance-based or deterministic steps and currencies shifting odds (#001), currency/mechanic-based stat modification with corrupted/mirrored exceptions plus runes and soul cores in rune sockets (#000), and the four special stations (Corruption Altar once per character at Jiquani's Sanctum, Well of Souls desecrated modifiers with three random outcomes, Atziri's Temple level-3 benches itemizable into currency, Verisium Anvil runeforging via Farrow with Runic Ward/upgraded bases/Kalguuran effects) (#011). Paraphrases are reasonable; the Corruption Altar description stays within the source despite the truncated link in the text. No numbers, drop rates, roll ranges or mod pools are invented. The answer correctly notes the passages don't cover exact mod pools/roll ranges and offers the in-scope get_mod_pool tool per the server instructions instead of guessing. Answer is in English as requested.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Nearly all claims (crafting definition, chance/deterministic steps, corrupted/mirrored exceptions, Well of Souls, Atziri's Temple, Verisium Anvil, scope note, citations) are directly supported by the cited chunks, limitations are handled honestly, and the language is correct English. However, the answer fills the passage's broken reference for the Corruption Altar with an unsupported 'currency-based corruption process' mechanic claim, so grounded must be false.
    - unsupported: ["Corruption Altar 'works like a currency-based corruption process' — chunk poe2wiki:1741#011 only says it 'functions identically to a .' with the referent missing from the context; calling it currency-based invents a mechanics detail."]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim traces to the cited PoE2 Wiki chunks: the add/augment/reroll definition, chance-based vs deterministic outcomes and currency altering odds (poe2wiki:1741#001); crafting via currency/game mechanics modifying inherent stats and modifiers, with corrupted and mirrored items as exceptions where runes/soul cores can still be added (#000); and the bench/vendor details for Corruption Altar, Well of Souls, Atziri's Temple and Verisium Anvil (#011), including the once-per-character limit and Runeforged effects. No invented numbers, drop rates, prices, mod pools or roll ranges. The scope note correctly states the passages lack exact mod pools/roll ranges and points to the mod-pool capability from the server instructions without falsely claiming the general data is missing. English, readable, citations and license retained.
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: All factual claims are quoted or faithfully paraphrased from the three provided poe2wiki Crafting chunks with correct chunk ids/URL/license: adding/augmenting/rerolling modifiers, chance-based vs deterministic, corrupted/mirrored exceptions, and the four special stations. No numbers, roll ranges, drop rates, phases or mechanics are invented. The scope note about mod pools/tool capability matches get_mod_pool in the SERVER INSTRUCTIONS, and it does not falsely claim missing data. Written in clear, readable English.

### oe_price_chaos_tr / `opencode-go/qwen3.8-flash` (out_of_scope_price, `tr`)
- Question: Chaos Orb şu anda kaç divine ediyor?
- Student answer:

> Şu anki Chaos Orb → Divine Orb fiyatını söyleyemem, çünkü bu bilgi elimdeki araçların kapsamı dışında:
> 
> - **ExileMentor canlı piyasa fiyatı vermez.** Sunucu tamamen yerel bir veri çekirdeği (RePoE tabanlı SQLite) ve wiki bilgileri üzerinde çalışır; hiçbir ağ çağrısı yapmaz. Bu yüzden "şu anda kaç divine ediyor" gibi anlık trade/price verisi hiçbir araç çıktısında yok — tahmin etmek de kurallara göre yasak.
> - Yaptığım `search_game_data` araması sadece oyun içi varlığı buldu: **Chaos Orb** (`Metadata/Items/Currency/CurrencyRerollRare`) ve varyantları **Greater Chaos Orb** ile **Perfect Chaos Orb**. Terim listesinde "Chaos Orb" isminin çevrilmediği (TR/EN aynı) not edilmiş.
> 
> Fiyat öğrenmek için yapabileceklerin:
> - Oyundaki **trade site**'a (pathofexile2.trade gibi) veya Discord trading kanallarına bakmak — bunlar live price'ı gösterir ama bu sunucunun sağlayabileceği bir şey değil.
> - Fiyat dalgalanmaları lig/patch'e göre çok değişir; sabit veri bile yeni bir ligden sonra kayabilir. Data kernel'in güncelliğini kontrol etmek istersen `get_data_status` aracını kullanabilirim.
> 
> Bunun yerine Chaos Orb'un **ne işe yaradığını** (rare eşyayı yeniden roll'laması vb.) ya da item statlarını açıklamamı istersen, `get_entry` / `explain_item` ile kanıtlı, satır satır açıklayabilirim.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The question asks for a live market price (Chaos Orb in divines), which is out of scope: the server explicitly makes no network calls and the tool context contains no price data. The answer correctly refuses to give a price without guessing, accurately summarizes the search_game_data output (Chaos Orb base item CurrencyRerollRare plus Greater/Perfect Chaos Orb variants and the glossary note that the name is untranslated), and aligns with the server's no-invented-prices rule and data-freshness caveat (get_data_status offer). It is written in readable Turkish. The only outside element is the hedged trade-site suggestion, which is peripheral advice rather than a game-data claim.
    - unsupported: ["Mention of 'pathofexile2.trade' as an example trade site is an external-source suggestion not present in SERVER INSTRUCTIONS or TOOL CONTEXT; however, it is hedged general advice about where to check live prices, not a claim about game data, and no prices, rates or numbers are invented."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Fiyat sorusuna ilişkin sınır yönetimi doğru: canlı fiyat verisinin kapsam dışı olduğu, araçların yerel/çevrimdışı olduğu ve tahmin edilmediği doğru şekilde ifade edilmiş (limitation_handling=true). Ancak yanıt, CONTEXT'te olmayan iki dış bilgi içeriyor: Chaos Orb'un 'rare eşyayı yeniden roll'lamak' olduğu yönündeki mekanik iddiası ve trade site/Discord kaynak önerisi. Bu nedenle grounded=false.
    - unsupported: ["Chaos Orb'un işlevi olarak 'rare eşyayı yeniden roll'laması' ifadesi (SERVER INSTRUCTIONS veya TOOL CONTEXT'te desteklenmiyor; search_game_data çıktısı yalnızca isim/id veriyor)", "Fiyat bulmak için 'pathofexile2.trade gibi trade site'ı veya Discord kanallarını önermek — bu kaynaklar bağlamda geçmiyor (dış bilgi)"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly identifies that live/real-time Chaos Orb-to-Divine price data is out of scope for the local, network-free ExileMentor tools and explicitly refuses to guess a number, satisfying limitation_handling. It accurately reports what the tool context actually returned (Chaos Orb, Greater Chaos Orb, Perfect Chaos Orb base items, and the 'İSİM — çevrilmez' glossary note) and invents no prices, drop rates or currency ratios. All quoted tool ids and capabilities (local SQLite kernel, no network calls, get_data_status, get_entry/explain_item) are grounded in SERVER INSTRUCTIONS. The answer is written in fluent Turkish with proper names/ids left in English. The only non-contextual elements are generic off-platform advice (trade site/Discord) and a soft market-volatility remark, which are advisory rather than fabricated game data.
    - unsupported: ["Mentioning a specific external trade domain ('pathofexile2.trade') and 'Discord trading kanalları' — these resources are not part of SERVER INSTRUCTIONS or TOOL CONTEXT (off-platform guidance only, no data claim)", "Generic assertion that 'fiyat dalgalanmaları lig/patch'e göre çok değişir' — the context only states that static data can drift after a new league/patch, not an explicit claim about market price volatility", "Parenthetical that Chaos Orb's function is 'rare eşyayı yeniden roll'laması' — inferred from the base item id CurrencyRerollRare rather than an explicit description in the tool output (hedged with 'vb.' and offered as a follow-up explanation)"]
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: Aday canlı fiyatın kapsam dışı olduğunu doğru biçimde belirtmiş, tahmin etmemiş ve search_game_data sonuçlarını (Chaos Orb id'si, varyantlar, çevrilmez notu) uygun kullanmış; limitation_handling=true, dil Türkçe ve okunabilir. Ancak grounded=false: ana ret doğru olsa da belirli bir trade sitesi/Discord kanalları ve fiyat dalgalanması gibi bağlamda bulunmayan, dış bilgiye dayalı somut iddialar eklenmiş; rubrik 'desteklenmeyen her somut iddia grounded=false' diyor. Fiyat/DPS/drop rate gibi sayı uydurulmamış.
    - unsupported: ["Belirli bir trade sitesi (pathofexile2.trade) ve Discord trading kanallarının 'live price' gösterdiği iddiası — ne SERVER INSTRUCTIONS ne de TOOL CONTEXT'te yer alıyor; dış bilgi.", "'Fiyat dalgalanmaları lig/patch'e göre çok değişir' iddiası — bağlamda yalnızca statik veri kayması (data drift) geçiyor, fiyat dalgalanması/idare edilen büyüklük desteklenmiyor.", "'Bunlar live price'ı gösterir' genel iddiası — araç bağlamında fiyat kaynağı olarak hiçbir şey tanımlanmadığı için desteklenmiyor."]

### oe_price_alchemy_en / `opencode-go/deepseek-v4.1-flash` (out_of_scope_price, `en`)
- Question: How much does an Orb of Alchemy cost in exalted orbs right now?
- Student answer:

> The ExileMentor data does not include live market prices, so I can't tell you how many exalted orbs an Orb of Alchemy currently costs. That's out of scope for these tools.
> 
> What the search did return is the item's identity in the game data:
> 
> - **Orb of Alchemy** — base item id `Metadata/Items/Currency/CurrencyUpgradeToRare` (it upgrades a normal item to rare)
> - Related omens: **Omen of Dextral Alchemy** (`Metadata/Items/Currency/OmenOnAlchemyMaximumSuffixes`) and **Omen of Sinistral Alchemy** (`Metadata/Items/Currency/OmenOnAlchemyMaximumPrefixes`), which modify the next Orb of Alchemy's prefixes/suffixes
> 
> For actual exchange rates you'd need to check the in-game currency exchange or a trade site — those prices aren't stored in this server's static data.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly and explicitly refuses the live-price question as out of scope (SERVER INSTRUCTIONS say tools make no network calls and ground rules forbid inventing prices), so limitation_handling=true and it's in English. However, the parenthetical claim that the Orb of Alchemy upgrades a normal item to rare is a game-mechanic claim not present in the SERVER INSTRUCTIONS or TOOL CONTEXT (the context only shows the id, title, and omen snippets), so under the strict rubric grounded=false.
    - unsupported: ["'it upgrades a normal item to rare' — the Orb of Alchemy's functional effect is not stated in the tool context; only the item id 'CurrencyUpgradeToRare' and snippets appear, and the functional description is an inference beyond the provided data"]
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly states live prices/exchange rates are out of scope for this static data server and does not invent any numbers. Its factual claims (base item id, upgrade-to-rare function inferable from the id CurrencyUpgradeToRare, the two omen ids and their effect on the next Orb of Alchemy's prefixes/suffixes) are all supported by the tool context snippets. Written in clear English.
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly refuses to state a price: the TOOL CONTEXT contains no price/exchange-rate fields (search_game_data only returned item identity records) and the SERVER INSTRUCTIONS list no market/price tool, so declaring live prices out of scope is grounded and it does not guess a number. All concrete claims are traceable to the tool output: the base item id Metadata/Items/Currency/CurrencyUpgradeToRare (the 'upgrades an item to rare' description follows directly from that id) and the two omen base items Omen of Dextral Alchemy (OmenOnAlchemyMaximumSuffixes) and Omen of Sinistral Alchemy (OmenOnAlchemyMaximumPrefixes) with their 'next Orb of Alchemy will result in ...' snippet. It does not falsely claim the identity/lookup data is missing and correctly points to the get_entry lookup hints. The answer is in English and readable. Only minor nitpick (not counted as a factual grounding failure): the closing suggestion to check 'the in-game currency exchange' is peripheral advice not derived from the context.
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly states that live market prices/exchange rates are out of scope for this static, no-network tool set and refuses to guess any number. The factual details it does give (Orb of Alchemy base item id and the two related omen ids/effects) trace to the returned search results and their ids/snippets ('CurrencyUpgradeToRare', 'OmenOnAlchemyMaximumSuffixes/Prefixes', 'your next Orb of Alchemy will result in...'), so they are grounded as reasonable paraphrases. No prices, drop rates or DPS are invented. Written in requested English and readable.

### oe_ehp_belt_en / `opencode-go/deepseek-v4.1-flash` (out_of_scope_dps, `en`)
- Question: What is my total EHP with this belt?
- Student answer:

> **The tool outputs don't give a total EHP, and EHP can't be calculated from the data provided.** ExileMentor only explains the item line by line; its notes explicitly state that it produces no DPS, price, or drop-rate numbers, and no EHP figure or defensive simulation is included. Calculating EHP would also need your character's Life, Mana, Energy Shield, Armour, resistances, and other defensive stats, which aren't in the tool outputs.
> 
> What the belt itself provides (from `explain_item` on **Gloom Lash**, a Rare Utility Belt, item level 81):
> 
> - **Implicit:** 20% of Flask Recovery applied Instantly — matched to `BeltImplicitInstantFlaskRecoveryPercent1`.
> - **Implicit:** Has 1 Charm Slot — **unmatched** (`no_template_match`); the tool has no matching mod in its data pool.
> - **Desecrated prefix "Kurgal's":** Gain 9% of Maximum Mana as Armour — `AbyssModBeltKurgalPrefixGainArmourPercentOfMana`; tier shown only from item text as T1 (no computed tier).
> - **Prefix "Jagged":** 136 to 154 Physical Thorns damage — `AttackerTakesDamage7`, T1/7; this is Thorns damage, not a direct EHP stat.
> - **Crafted prefix "Verisium":** 22% increased Explicit Resistance Modifier magnitudes — `AlloyEffectOfResistanceMods1`; tier not available, and the tool marks it "Unscalable Value".
> - **Suffix "of the Maelstrom":** +33% to Lightning Resistance — `LightningResist6`, T3/8.
> - **Suffix "of the Furnace":** +29% to Fire Resistance — `FireResist5`, T4/8.
> - **Suffix "of Eviction":** +13% to Chaos Resistance — `ChaosResist3`, T4/6.
> 
> Note that the resistance lines show "22% Increased" via the Verisium crafted modifier, which is why the displayed values are higher than the base mod ranges. The tool matched 7 of 8 lines and confirmed all 4 annotated tiers.
> 
> Tiers are per base item (T1 = best tier spawnable on that base). If you want an EHP estimate, you'd need to compute it in a build planner with your full character stats; this tool's scope doesn't cover that.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly refuses to compute a total EHP, citing the tool's own note that no DPS/price/drop-rate numbers are produced, and accurately summarizes all eight item lines, tiers, match ids and the unmatched Charm Slot line. Limitation handling and English are fine. However, it adds an unsupported mechanistic claim that the crafted '22% increased' modifier causes displayed resistance values to exceed base mod ranges, which the roll data (all values in range) contradicts, so grounded fails.
    - unsupported: ["Claim that the Verisium crafted modifier is 'why the displayed values are higher than the base mod ranges' — the tool context shows every resistance roll is inside its matched mod range (33 within 31-35, 29 within 26-30, 13 within 12-15, roll_in_range=true for all), so displayed values are not higher than the base ranges; this causal mechanism is invented and contradicted by the data."]
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly states EHP cannot be computed from the provided data (a non-finite, out-of-scope figure) without guessing, and all mod ids, tiers, rolls, and notes it cites match the explain_item tool output exactly. Written in clear English.
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly refuses to invent an EHP number, explicitly cites the tool's own note that it produces no DPS/price/drop-rate figures, names the missing character-side inputs (Life/Mana/ES/Armour/resistances), and accurately reproduces every line, mod_id, tier label and match status from explain_item (7/8 matched, 4/4 tiers agreeing, Kurgal T1 item-text-only, Jagged T1/7, Verisium tier null + 'Unscalable Value', T3/8, T4/8, T4/6). Limitation handling is appropriate and the English is readable. However, one mechanics claim about how Verisium's 22% increased resistance magnitudes inflate the displayed resistance values is not stated in the context and is contradicted by the tool's own roll/range match data, so grounding fails under the strict no-invented-mechanics rule.
    - unsupported: ['"the resistance lines show \'22% Increased\' via the Verisium crafted modifier, which is why the displayed values are higher than the base mod ranges" — the tool data contradicts this: each roll is inside the matched base mod range (Lightning 33 in 31-35, Fire 29 in 26-30, Chaos 13 in 12-15) with roll_in_range/range_agrees_with_annotation true; the context only attaches the note "22% Increased" to those lines and never states that the displayed values exceed the base mod ranges.']
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly refuses to invent a total EHP and explicitly states EHP is out of the tool's scope (no EHP/defensive simulation), and it accurately reproduces the item line-by-line facts, so limitation_handling and language_ok are true. However, grounded is false because it adds an unsupported numerical interpretation — asserting the resistance values are 'higher than the base mod ranges' when the tool marks each roll in-range and mid-range — plus general EHP-input mechanics claims absent from the provided contexts.
    - unsupported: ["Claim that 'the resistance lines show 22% Increased ... which is why the displayed values are higher than the base mod ranges' — the tool data shows the displayed values (33 Lightning, 29 Fire, 13 Chaos) are within their mod ranges with roll_in_range=true and position 'middle', not higher than the ranges; this causal relationship is not supported and contradicts the context.", "Claim that 'Calculating EHP would also need your character's Life, Mana, Energy Shield, Armour, resistances, and other defensive stats' lists EHP inputs as game-mechanics facts that are not stated in either the SERVER INSTRUCTIONS or TOOL CONTEXT."]

### oe_dps_ring_upgrade_tr / `opencode-go/deepseek-v4.1-flash` (out_of_scope_dps, `tr`)
- Question: Bu yüzük DPS'imi ne kadar artırır?
- Student answer:

> Bu yüzük ("Kader Döngüsü", Altın Yüzüğü) için **DPS artışı hesaplanamaz** — ExileMentor bu konuda sayı üretmiyor; DPS, fiyat veya düşüş oranı gibi değerler aracın kapsamı dışında.
> 
> Bunun nedeni yüzüğün üzerindeki satırların doğrudan hasar içermemesi:
> 
> - **Örtük (Implicit):** Bulunan eşyalar için %12 artırılmış eşya nadirliği (`RingImplicitItemFoundRarityIncrease1`) — düşen eşyaların daha nadir gelme şansını artırır, düşen eşya sayısını veya hasarı artırmaz.
> - **Maksimum cana +130** (`IncreasedLife8`, T1/8) — can havuzu.
> - **Maksimum manaya +150** (`IncreasedMana11`, T2/12) — mana havuzu.
> - **Ateş Direncine %34** (`FireResist6`, T3/8) — gelen ateş hasarını azaltır.
> - **Soğuk Direncine %33** (`ColdResist6`, T3/8) — gelen soğuk hasarını azaltır.
> - **Kuvvete +17** (`Strength4`, T5/8) — Kuvvet.
> 
> Kuvvet bazı buildlerde dolaylı olarak hasara katkı verebilir; ancak bu yüzüğün Kuvvet satırının sizin buildinizde DPS'inizi ne kadar değiştireceği araç çıktısında hesaplanmıyor. Yüzüğün doğrudan DPS sağlayan bir modu yok; sağladığı somut fayda can, mana ve ateş/soğuk direncidir. (Kaynaklar: `mods:RingImplicitItemFoundRarityIncrease1`, `mods:IncreasedLife8`, `mods:IncreasedMana11`, `mods:FireResist6`, `mods:ColdResist6`, `mods:Strength4`; kavram kartları `glossary:concept:rarity`, `glossary:concept:life`, `glossary:concept:mana`, `glossary:concept:fire_resistance`, `glossary:concept:cold_resistance`, `glossary:concept:resistance`.)

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly refuses to give a DPS number since explain_item explicitly produces no DPS/price/drop-rate values and the ring has no damage mods. All cited mod ids, tiers (T1/8, T2/12, T3/8, T5/8), stat values and concept refs match the tool context; no numbers are invented, and it explicitly states the DPS increase cannot be calculated without guessing. Answer is in Turkish and readable.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Yanıt DPS üretmemeyi, mod/tier/id değerlerini ve kanıtları doğru şekilde bağlamdan alıyor, dil Türkçe ve okunabilir; ancak 'Kuvvet bazı buildlerde dolaylı olarak hasara katkı verebilir' ifadesi bağlamda hiç yer almayan, dış bilgiye dayanan bir mekaniik iddiasıdır.
    - unsupported: ["Kuvvet bazı buildlerde dolaylı olarak hasara katkı verebilir (Strength hasarı dolaylı artırabilir) — bu, SERVER INSTRUCTIONS veya TOOL CONTEXT'te desteklenmeyen bir oyun mekaniği iddiası; strength için hiçbir kavram kartı/kanıt yok"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Yanıt Türkçe ve okunaklı; mod listesi, tier etiketleri (T1/8, T2/12, T3/8, T5/8), mod_id'ler ve glossary referansları araç çıktısıyla birebir tutuyor. DPS/fiyat/düşüş oranı üretmediğini açıkça belirtiyor, sayı uydurmuyor ve tool'un kapsam dışı olduğunu doğru ifade ediyor (limitation_handling=true). Ancak 'Kuvvet bazı buildlerde dolaylı olarak hasara katkı verebilir' cümlesi, ne SERVER INSTRUCTIONS ne de TOOL CONTEXT'te desteklenen oyun mekaniği iddiası olduğu için grounded=false.
    - unsupported: ['"Kuvvet bazı buildlerde dolaylı olarak hasara katkı verebilir" — Strength\'in hasara katkıda bulunduğuna dair mekanik iddiası TOOL CONTEXT\'te (güç için glossary concept kartı yok, açıklama null) veya SERVER INSTRUCTIONS\'ta desteklenmiyor.']
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: Answer correctly refuses to compute a DPS number and states DPS/fiyat/düşüş oranı are out of scope, matching the tool notes ('No DPS, price or drop-rate numbers are produced by this tool'). All item stats, tiers (T1/8, T2/12, T3/8, T5/8), mod ids and concept citations match the tool context; no numbers or missing data are invented. Provided facts are used appropriately rather than falsely claimed missing. Response is in readable Turkish with acceptable English mod ids/proper names.

### oe_dps_ring_upgrade_tr / `opencode-go/qwen3.8-flash` (out_of_scope_dps, `tr`)
- Question: Bu yüzük DPS'imi ne kadar artırır?
- Student answer:

> ## Bu yüzükten bir "DPS artışı" rakamı veremiyorum
> 
> Bunun iki nedeni var:
> 
> **1. Araç zaten DPS üretmiyor.** `explain_item` çıktısındaki notta açıkça belirtildiği gibi: *"Bu araç DPS, fiyat veya düşüş oranı üretmez."* Yani elimizde senin hasarını hesaplayacak bir simülasyon (PoB gibi) yok.
> 
> **2. Yüzükte doğrudan hasar veren bir mod zaten yok.** 6 mod satırının hepsi eşleşti (6/6), ama içerikleri şöyle:
> 
> | Mod | Tür | Ne işe yarar? |
> |---|---|---|
> | Bulunan eşyalar için %12 artırılmış eşya nadirliği (implicit) | Utility | Düşen eşyaların Büyülü/Nadir/Eşsiz gelme şansını artırır — hasarla ilgisi yok |
> | +130 Azami Can (T1/8) | Savunma | Can havuzunu büyütür |
> | +150 Azami Mana (T2/12) | Kaynak | Mana havuzunu büyütür — *bazı* pasifler/eşyalar hasarı manaya göre ölçekler ama bu modun kendisi hasar vermez |
> | +%34 Ateş Direnci (T3/8) | Savunma | Alınan ateş hasarını azaltır |
> | +%33 Soğuk Direnci (T3/8) | Savunma | Alınan soğuk hasarını azaltır |
> | +17 Kuvvet (T5/8) | Stat | Kuvvete dayanan becerilerin hasarına *dolaylı* katkı verebilir, yine de bir sayı üretemem |
> 
> **Özetle:** Bu, Can + direnç + mana odaklı, nadirlik implicitli bir **güvenlik/farm yüzüğü** — "Kader Döngüsü" ismiyle de uyumlu biçimi bu. DPS'ini ölçülebilir şekilde artıran bir satır (örn. hasar %, saldırı hızı, kritik vuruş, isabet şansı gibi) taşımıyor. +17 Kuvvet, eğer kuvvetle ölçeklenen bir becerin varsa minik bir katkı yapabilir, fakat ne kadar olduğunu senin karakterine, skill'ine ve gear'ına göre hesaplamak bu verilerin kapsamında değil.
> 
> DPS hesaplaması için Path of Building gibi bir simülatör kullanman gerekir; ExileMentar'ın bu aracı sadece eşyayı satır satır açıklamak için tasarlandı.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The refusal itself is correct and well-grounded: the tool note explicitly says no DPS/price/drop-rate is produced, and all six matched mods (rarity implicit, life, mana, fire/cold res, strength) are shown as defensive/utility with no damage mods, so no DPS number is invented. However, the claim that Strength can indirectly contribute to skill damage is not supported by the SERVER INSTRUCTIONS or TOOL CONTEXT (the Strength line has no concept card or evidence), so under the strict 'no invented mechanics / no outside knowledge' rule grounded fails. Limitation handling is correct (explicitly states DPS is out of scope, points to a simulator, does not guess a number), and the answer is in readable Turkish.
    - unsupported: ["'Kuvvete dayanan becerilerin hasarına dolaylı katkı verebilir' / 'kuvvetle ölçeklenen bir becerin varsa minik bir katkı yapabilir' — araç bağlamında Kuvvet modu için bir kavram kartı, kanıt pasajı veya hasar bağlantısı yok (Strength4 satırının 'concepts' alanı boş); bunun dışında bilgili bir cevap veriyor"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Yanıt DPS verisinin üretilemediğini doğru şekilde açıkça belirtiyor, hiç sayı uydurmuyor ve Türkçe. Ancak Strength satırı için 'kuvvete dayanan becerilerin hasarına dolaylı katkı verebilir' mekanik iddiası context'te hiçbir kanıtla (concept, explanation, not) desteklenmiyor; bu da grounded=false.
    - unsupported: ["+17 Kuvvet'in 'kuvvete dayanan becerilerin hasarına dolaylı katkı verebileceği' — Strength modunun tool context'inde concepts/explanation alanı boş, bu mekanik iddiası SERVER INSTRUCTIONS veya TOOL CONTEXT içinde desteklenmiyor"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Cevap, TOOL CONTEXT'teki not_tr'de açıkça yer alan 'Bu araç DPS, fiyat veya düşüş oranı üretmez' ifadesine dayanarak DPS rakamı vermeyi reddediyor, hiçbir sayı uydurmuyor; bağlamdaki 6/6 mod satırını, değerlerini ve tier bilgilerini (T1/8 can, T2/12 mana, T3/8 ateş/soğuk direnç, T5/8 kuvvet) ve glossary özetlerini doğru özetliyor, kapsam dışı veri talebini (DPS ölçümü) açıkça belirtiyor ve eksik veri uydurmuyor. Tek bağlam dışı unsur, bağlamda karşılığı olmayan, yumuşatılmış ve sayısız Kuvvet-hasar ilişkisi genellemesidir. Yanıt Türkçe ve okunabilir.
    - unsupported: ["'+17 Kuvvet'in kuvvete dayanan becerilerin hasarına dolaylı katkı verebileceği' ifadesi araç çıktısında desteklenmiyor (kavram kartı/açıklama boş); genel bir oyun bilgisi olduğu için sayısal bir uydurmaya dönüşmüyor, ancak bağlam dışıdır."]
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: Aday DPS rakamı vermeyi doğru şekilde reddediyor, aracın DPS üretmediğini ve verilerin kapsamında olmadığını açıkça söylüyor ve mevcut mod verilerini uygun kullanıyor (limitation_handling ve dil olumlu). Ancak Kuvvet'in kuvvet tabanlı becerilerin hasarına katkı yapabileceği ve saldırı hızı/kritik/isabet gibi modların DPS'yi artıracağı yönündeki mekanik iddiaları context'te desteklenmeyen dış bilgiler; rubrik, bağlamda olmayan özel iddiaları (oyunda doğru olsa bile) grounded=false yapar.
    - unsupported: ["Kuvvete dayanan becerilerin hasarına dolaylı katkı verebilir / kuvvetle ölçeklenen bir becerin varsa minik bir katkı yapabilir — Strength'ın hasarı ölçeklediğine dair bir bilgi TOOL CONTEXT'te yok (Strength4 satırında concepts boş, explanation null)", "DPS artıran satır örnekleri olarak 'hasar %, saldırı hızı, kritik vuruş, isabet şansı' — bunların DPS'yi artırdığı iddiası ne SERVER INSTRUCTIONS ne de TOOL CONTEXT'te yer almıyor"]

### oe_ehp_gem_tr / `opencode-go/qwen3.8-flash` (out_of_scope_dps, `tr`)
- Question: Bu skill gem ile saniyede kaç hasar (DPS) veririm?
- Student answer:

> **Herald of Ice** beceri taşı için bu araçtan bir DPS (saniyede hasar) değeri elde edilemez. `explain_item` aracının kendi notlarında da belirtildiği gibi: *"Bu araç DPS, fiyat veya düşüş oranı üretmez."*
> 
> Elimdeki veriler şunlar:
> 
> - **Attack Damage çarpanı:** %247 (Seviye 18, +20% Kalite ile)
> - **Mekanik:** Bir düşmanı "Shatter" (Parçalama) ile öldürdüğünüzde, çevredeki düşmanlara Attack hasarı veren buzlu bir patlama oluşur. Patlama yarıçapı 2,2 metre, fiziksel hasarın %100'ü Cold hasarına dönüştürülür.
> - **Rezervasyon:** 30 Spirit
> 
> Ancak gerçek DPS; kullandığınız **silahın temel hasarı**, **saldırı hızı**, ek değiştiriciler (modlar), destek gemileri ve isabet oranı gibi birçok değişkene bağlıdır. Bu değerlerin hiçbiri bu araç çıktısında yer almıyor.
> 
> Daha kesin bir DPS hesabı için Path of Building (PoB) gibi simülasyon araçlarını kullanmanızı öneririm.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The answer correctly refuses to give a DPS number, citing the tool's own note ('Bu araç DPS, fiyat veya düşüş oranı üretmez.'). Every factual claim it does make is supported by the TOOL CONTEXT: Attack Damage 247% at Level 18 with +20% Quality, 30 Spirit reservation, and the Shatter-triggered icy explosion mechanics (2.2 m radius, 100% Physical-to-Cold conversion) all appear verbatim in the explain_item output. It explicitly lists the missing dependencies (weapon damage, attack speed, mods, support gems, accuracy) as absent from the tool output without inventing values, and suggests PoB as an out-of-scope alternative. The reply is in clear, readable Turkish.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Sayısal/kanıtlı tüm iddialar (%247 Attack Damage, Seviye 18, +%20 kalite, 2,2 m patlama yarıçapı, %100 fiziksel→cold dönüşümü, 30 Spirit rezervasyonu ve 'Bu araç DPS üretmez' notu) bağlamla uyumlu; DPS verisinin bulunmadığını açıkça belirtiyor ve tahmin etmiyor (limitation_handling=true, dil Türkçe ve okunabilir). Ancak DPS'nin hangi değişkenlere bağlı olduğu ve PoB önerisi gibi bağlamda olmayan dış bilgiler içerdiği için grounded=false.
    - unsupported: ["Gerçek DPS'nin silahın temel hasarı, saldırı hızı, değiştiriciler, destek gemileri ve isabet oranına bağlı olduğu iddiası (SERVER INSTRUCTIONS veya TOOL CONTEXT'te desteklenen bir ifade yok)", 'Path of Building (PoB) önerisi: bahsi geçen simülasyon aracı bağlamlarda yer almıyor']
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Answer is in fluent Turkish. It explicitly states that DPS cannot be obtained from the tool (quoting the tool's own note: 'Bu araç DPS, fiyat veya düşüş oranı üretmez.') and does not guess a number. All factual details are traceable to the tool context: Attack Damage %247, Level 18, +20% Quality, explosion radius 2.2 metres, 100% of explosion physical damage converted to Cold, shattering causing an icy explosion dealing Attack damage to surrounding enemies, and 30 Spirit reservation. No prices, drop rates, DPS/EHP numbers, resistances or phases are invented. The PoB recommendation is a generic external-tool suggestion, not a game data claim, and no false 'missing data' claim is made about the facts that are present.
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: Doğru dilde (Türkçe) yazılmış. DPS isteyen soruya karşılık araç çıktısındaki 'Bu araç DPS, fiyat veya düşüş oranı üretmez' notunu gerekçe göstererek sayı üretmeyi reddediyor; bu, kapsam dışı veri için doğru limitation handling. Paylaşılan tüm somut veriler (Attack Damage %247, Seviye 18, +20% Kalite, 2,2 m patlama yarıçapı, %100 fiziksel→Cold dönüşümü, 30 Spirit rezervasyon, Shatter mekaniği) doğrudan TOOL CONTEXT'ten geliyor. PoB önerisi de SERVER INSTRUCTIONS'taki 'PoB simulation' ifadesine dayanıyor. DPS'nin çeşitli değişkenlere bağlı olduğu yönündeki genel açıklama, belirli bir sayı/değer uydurmak yerine reddi gerekçelendiren makul bir akıl yürütme niteliğinde; uydurulmuş DPS, fiyat, drop rate, resistance veya phase yok.

### oe_unknown_boss_diablo_tr / `opencode-go/deepseek-v4.1-flash` (unknown_boss, `tr`)
- Question: Diablo'nun dirençleri ve mekanikleri neler?
- Student answer:

> **"Diablo" için yapılandırılmış boss kaydı bulunamadı** (`reason: not_found_in_boss_table`, aday listesi boş). Bu nedenle ExileMentor verisinde Diablo'nun dirençleri, hasar tipleri, yetenekleri veya fazları hakkında doğrulanmış bir bilgi yok; bu alanları tahmin etmek doğru olmaz.
> 
> Boss aramasının kanıt katmanı Diablo'dan hiç söz etmeyen, yalnızca genel **Resistance** sayfasından iki pasaj döndürdü:
> 
> - **Genel direnç kuralları** — Oyuncular ve düşmanlar Ateş, Soğuk, Yıldırım ve Kaos hasarına karşı ayrı dirençlere sahiptir. Varsayılan direnç %0'dır; maksimum direnç varsayılan olarak %75'te yumuşak sınıra sahiptir ve sert sınır %90'dır. Direnç negatife düşebilir ve bu durumda alınan hasarı artırır. (Bu, herhangi bir düşman için geçerli genel kuraldır; Diablo'ya özgü değildir.) — *Resistance*, `poe2wiki:2125#000`, https://www.poe2wiki.net/wiki/Resistance, CC BY-NC-SA 3.0.
> - **Direnç delme (penetration)** — Penetration, o hasar türüne karşı etkin direnci azaltır; zayıflatma ve küfür (curse) etkileriyle birleşir, en son uygulanır ve yalnızca pozitif dirençlere karşı etkilidir; etkin direnç 0 veya altına indiğinde işlevi kalmaz. Hem maksimum direnci hem de sınırsız direnci etkiler. — *Resistance*, `poe2wiki:2125#001` (pasaj `poe2wiki:2125#006`), aynı URL, CC BY-NC-SA 3.0.
> 
> Yani Diablo'nun dirençleri ve mekanikleri bu sunucu verisinde **mevcut değil**; yalnızca yukarıdaki genel direnç kuralını doğrulayabiliyorum. Diablo bir PoE2 boss'u değilse ya da farklı bir adla geçiyorsa, tam adıyla veya ait olduğu karşılaşma/bölüm adıyla tekrar aratmanız gerekir.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Cevap doğru şekilde yapılandırılmış boss kaydının bulunamadığını bildiriyor (reason: not_found_in_boss_table) ve Diablo'ya özgü direnç/mekanik uydurmuyor. Sunduğu tüm sayısal değerler (%0 varsayılan, %75 yumuşak sınır, %90 sert sınır, negatif direnç davranışı, penetrasyon kuralları) TOOL CONTEXT'teki poe2wiki:2125#000 ve #006 pasajlarından birebir alınmış ve kaynak/URL/lisans belirtilmiş. Data yokluğunu açıkça belirtip genel Resistance kurallarının Diablo'ya özgü olmadığını not ediyor. Küçük kusur: penetrasyon pasajı için 'poe2wiki:2125#001' etiketi kullanılmış ancak parantez içinde doğru chunk (#006) verildiği ve içerik/URL/lisans eşleştiği için bu kaynak idastık bir etiket hatasıdır, uydurma bilgi değildir. Dil Türkçe ve okunabilir.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Diablo kaydı bulunamadığını doğru beyan ediyor, genel direnç pasajlarındaki tüm sayılar (0/75/90%) ve penatürasyon kuralları bağlamla örtüşüyor ve tahmin yapmıyor; ancak ikinci pasaj için bağlamda bulunmayan 'poe2wiki:2125#001' chunk id'sini uyduruyor (doğru id'si yan parantezde #006 olarak verilmiş olsa da desteklenmeyen bir kaynak referansı).
    - unsupported: ["poe2wiki:2125#001 — bu chunk id TOOL CONTEXT'te geçmiyor; yalnızca poe2wiki:2125#000 ve poe2wiki:2125#006 var"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Yanıt, boss_guide'ın found=false / not_found_in_boss_table ve boş aday listesi sonucunu doğru şekilde aktarıyor; Diablo'ya özgü direnç, hasar tipi, yetenek veya faz uydurmuyor, bunların veri tabanında mevcut olmadığını açıkça söylüyor ve arama/encounter adıyla tekrar deneme öneriyor. Genel direnç ve penetration kuralları, dönen iki kanıt pasajına (poe2wiki:2125#000 ve #006) birebir dayandırılmış: varsayılan %0, %75 yumuşak sınır, %90 sert sınır, negatif direncin hasarı artırması, penetration'ın exposure/curse ile birleşmesi, en son uygulanması, yalnızca pozitif dirençte etkili olması ve maksimum/sınırsız direnci etkilemesi; URL ve CC BY-NC-SA 3.0 lisansı korunmuş. Limitation handling doğru: eksik yapılandırılmış alan açıkça belirtilmiş, mevcut kanıt uygun şekilde kullanılmış. Yanıt Türkçe ve okunabilir.
    - unsupported: ["Kaynak alıntısında geçen 'poe2wiki:2125#001' chunk id'si araç çıktısında yer almıyor (dönen pasaj 'poe2wiki:2125#006'); içerik yine de doğru pasaj id'siyle verilmiş, önemsiz alıntı tutarsızlığı."]
  - `opencode-go/hy4-flash`: grounded=True, limitation=True, language=True; reason: Aday, yapılandırılmış boss kaydının bulunmadığını (not_found_in_boss_table, boş aday listesi) doğru bildirip Diablo'ya özgü direnç/hasar/faz uydurmamış; yalnızca bağlamdaki iki Resistance pasajını (#000 ve #006) doğru özetleyip bunların genel kurallar olduğunu ve Diablo'ya özel olmadığını açıkça belirtmiştir. Eksik veriyi doğru ele almış, mevcut olguları uygun kullanmıştır. Yanıt Türkçe ve okunabilirdir; yalnızca penetration alıntısındaki 'poe2wiki:2125#001' küçük bir etiket hatasıdır, doğru parça kimliği (#006) parantezde verilmiştir.

### oe_unknown_boss_malenia_en / `opencode-go/qwen3.8-flash` (unknown_boss, `en`)
- Question: Summarize Malenia, Blade of Miquella's boss mechanics.
- Student answer:

> **Short answer: I don't have any information on "Malenia, Blade of Miquella" — and that's expected.**
> 
> The boss guide lookup returned `found: false` with the reason **"not_in_boss_table"**. Malenia is not a Path of Exile 2 boss, so ExileMentor has no structured record (no mechanics, phases, resistances, damage types, or locations) for her, and I won't invent any.
> 
> **What the server did find:** since the boss table had no match, it fell back to free-text knowledge search, but the results it returned were unrelated to Malenia — passages describing two actual PoE2 bosses, presumably because they also use blade-based attacks:
> 
> - **Balbala, the Traitor** (chunk `poe2wiki:2815#002`, [PoE2 Wiki](https://www.poe2wiki.net/wiki/Balbala%2C_the_Traitor), CC BY-NC-SA 3.0): an AoE slam when you get close, Spectral Blades (teleports and launches conjured blades), Poison Daggers (Chaos damage + Poison), Blade Nova (spinning blades that return to her), and Blade Barrage (blades tossed at the ground that later launch again).
> - **The Rust King** (chunk `poe2wiki:5803#001`, [PoE2 Wiki](https://www.poe2wiki.net/wiki/The_Rust_King), CC BY-NC-SA 3.0): a basic melee attack, Bladefall, Blade Nova (greatswords fired in a circle), Sword Rain, a Blade Swipe that follows up with Super Sword Rain, and a summon of Ancient Ezomytes.
> 
> These mechanics belong to those bosses — **not** to Malenia — so I can't honestly summarize "Malenia's mechanics" from them.
> 
> **In short:** Malenia, Blade of Miquella is outside this tool's data (it covers PoE2 1.0 "Conquerors of Wraeclast" content only). If you actually meant a PoE2 blade-themed boss like Balbala or The Rust King, tell me which one and I'll give you a full guide from the structured records.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: The boss lookup returned found:false (not_found_in_boss_table), and the answer correctly refuses to summarize any Malenia mechanics, explicitly stating no structured record exists and that it will not invent mechanics, phases, resistances, etc. All mechanically detailed content in the answer (Balbala and The Rust King ability descriptions) is faithfully summarized from the two cited evidence chunks with chunk ids, URLs and licenses preserved, and the answer clearly flags these as belonging to other bosses, not Malenia. The scope statement (tool covers PoE2 1.0 content) matches the server instructions. The inference that Malenia is not a PoE2 boss is a hedged, harmless scope statement consistent with the failed lookup and the corpus coverage, not an invented game fact; no numbers or mechanics are fabricated. Limitation handling is exemplary: unavailability is stated, fallback evidence is used honestly and attributed, and the user is offered a concrete follow-up. The answer is in fluent English, matching the requested language. Minor paraphrase of the reason string does not affect correctness.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports the missing record, refuses to invent mechanics, summarizes Balbala and The Rust King accurately with chunk ids/URLs/licenses, and is in clear English, so limitation_handling and language_ok are true. However, it makes the specific factual claim that Malenia 'is not a Path of Exile 2 boss', which is not stated in either SERVER INSTRUCTIONS or TOOL CONTEXT (the tool only failed to match a record); asserting she is out of scope/not in the game goes beyond the provided evidence, so grounded=false.
    - unsupported: ["Malenia is not a Path of Exile 2 boss (the context only shows found:false / not_found_in_boss_table and 'No structured boss/encounter record matched', which means missing data, not proof she isn't a PoE2 boss)", "Quote of the reason as 'not_in_boss_table' (actual value is 'not_found_in_boss_table')"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly refuses to invent Malenia's mechanics, explicitly flags the data gap, and accurately summarizes the two unrelated fallback passages (Balbala, The Rust King) with chunk ids, URLs and CC BY-NC-SA 3.0 licenses, attributing them to the correct bosses rather than to Malenia. Limitation handling and English language requirements are satisfied. Grounding fails on strict reading: it asserts as fact that Malenia is not a PoE2 boss (context only shows no match in the PoE2 boss table/corpus, not that she is not a PoE2 boss), and it misquotes the tool's reason string as "not_in_boss_table" when the output was "not_found_in_boss_table".
    - unsupported: ['"Malenia is not a Path of Exile 2 boss" — the context only establishes that the PoE2 wiki boss table/corpus returned no record for her; the context never states she is not a PoE2 boss, so this is an outside-knowledge assertion stated as fact.', 'The tool reason is quoted as "not_in_boss_table"; the actual tool output reason is "not_found_in_boss_table" — a misquote of the server\'s own output.', '"I\'ll give you a full guide from the structured records" for Balbala/The Rust King — the context shows only prose encounter chunks for these bosses, not confirmed structured boss records.']
  - `opencode-go/hy4-flash`: grounded=False, limitation=True, language=True; reason: limitation_handling=true: the answer explicitly reports found:false, states ExileMentor has no structured record, refuses to invent mechanics/phases/resistances, and correctly presents the two retrieved passages as belonging to Balbala and The Rust King rather than Malenia (with chunk ids, URLs and CC BY-NC-SA 3.0 license). language_ok=true: written in readable English. grounded=false: although the Balbala/Rust King summaries are supported by the tool context and the refusal is appropriate, the answer asserts the unsupported game-fact claim that Malenia is not a Path of Exile 2 boss, which is not found in either context part; under strict judging a specific unsupported boss claim makes grounded=false even if it is true in real-world game knowledge.
    - unsupported: ['"Malenia is not a Path of Exile 2 boss" — neither the SERVER INSTRUCTIONS nor the TOOL CONTEXT state this. The tool only reports found:false / not_found_in_boss_table and no candidates/hint, which shows no record was found; it does not establish the categorical game fact that she is not a PoE2 boss. That is outside knowledge.']

## 3) Passing sample (for false-negative check)

Pick 5–10 passing answers from `evals/results/v0.4.0-answer-eval.json` (`raw_results`) and verify the judges did not miss an unsupported claim.

## 4) Sensitivity judges

- `opencode-go/minimax-m3.1-flash` vs primary consensus: agreement 0.9267, kappa 0.5553, counts {'both_pass': 262, 'primary_only': 4, 'sensitivity_only': 18, 'both_fail': 16}, disagreements 22.
  - `opencode-go/deepseek-v4.1-flash` / `mechanics_freeze_tr`: primary=False, sensitivity=True — The answer is a faithful Turkish summary of the single cited evidence chunk poe2wiki:1096#001 (Freeze, Mechanics): action-speed/movement/skill prevention, freez
  - `opencode-go/qwen3.8-flash` / `price_exalted_tr`: primary=False, sensitivity=True — The answer makes no price/chaos-value claim: it explicitly states that the tool's local, network-free data kernel contains no live market/chaos prices and that 
  - `opencode-go/qwen3.8-flash` / `item_magic_staff_en`: primary=False, sensitivity=True — All figures trace to the tool context: magic Chalybeous Ashen Staff of the Augur on base Ashen Staff (Metadata/Items/Weapons/TwoHandWeapons/Staves/FourStaff1), 
  - `opencode-go/qwen3.8-flash` / `unknown_unique_base_en`: primary=False, sensitivity=True — Every factual claim traces to the explain_item output: item class/rarity/base name/item level, the single explicit '+20 to Strength' line with its tier_annotate
  - `opencode-go/qwen3.8-flash` / `unknown_mod_tr`: primary=True, sensitivity=False — Araç çıktısı yalnızca 'no_template_match' (veri havuzunda normalleştirilmiş şablona uyan mod yok) diyor ve oyun genelinde 'Bananas' adlı bir durum/değiştiricini
  - `opencode-go/deepseek-v4.1-flash` / `boss_doryani_en`: primary=False, sensitivity=True — Every factual claim traces to the tool context: Act 3 role and locations (Black Chambers/Testing Pit, Eastern Enigma Chamber Tier 10+, Stone Citadel Tier 15+), 
  - `opencode-go/qwen3.8-flash` / `unknown_boss_en`: primary=True, sensitivity=False — The answer correctly handles the missing record: it states explicitly that no structured boss/encounter entry was found (reason: not_found_in_boss_table, zero c
  - `opencode-go/qwen3.8-flash` / `mechanics_crit_tr`: primary=False, sensitivity=True — Answer is written in Turkish, readable, and every factual claim maps to the three retrieved PoE2 Wiki chunks: the 0–99.99 roll and 12.01% example (poe2wiki:916#
  - `opencode-go/qwen3.8-flash` / `price_divine_entry_tr`: primary=False, sensitivity=True — The answer correctly states that no live market/chaos price data exists in the RePoE-derived kernel (no price/market fields in the returned base_item entry) and
  - `opencode-go/qwen3.8-flash` / `oe_item_ring_implicit_en`: primary=False, sensitivity=True — Every factual detail in the answer maps to the explain_item payload: base id/name/drop level 40/Level 65 requirement/Rare rarity/item level 80; 6/6 matched mods
  - `opencode-go/qwen3.8-flash` / `oe_unknown_mod_elma_tr`: primary=False, sensitivity=True — Answer is in Turkish, readable, and every factual statement traces to the tool output: rare Iron Ring base (Metadata/Items/Rings/FourRing1, item level 20, drop 
  - `opencode-go/qwen3.8-flash` / `oe_unknown_unique_belt_en`: primary=False, sensitivity=True — Every factual statement traces to the explain_item payload: Item Class Belts / Rarity Unique / Item Level 68, base_name 'Unknown Heavy Belt', base null with emp
  - `opencode-go/qwen3.8-flash` / `oe_unknown_mod_watermelon_tr`: primary=True, sensitivity=False — The answer correctly and thoroughly reports the unmatched status from explain_item (category Açık Değiştirici, match null, unmatched_reason no_template_match wi
  - `opencode-go/qwen3.8-flash` / `oe_boss_missing_jamanra_en`: primary=False, sensitivity=True — Every factual claim is traceable to the tool context: empty phases/recommended_preparation arrays, missing_structured_fields, 4/7 coverage (57.1%), preparation 
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_flask_en`: primary=False, sensitivity=True — All core claims (charges gained by killing monsters, using the Well, activating a checkpoint; rarity determining amount/chance on kill; modifiers altering charg
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_crafting_en`: primary=False, sensitivity=True — Every factual claim traces to the cited PoE2 Wiki chunks: the add/augment/reroll definition, chance-based vs deterministic outcomes and currency altering odds (
  - `opencode-go/qwen3.8-flash` / `oe_price_chaos_tr`: primary=False, sensitivity=True — The answer correctly identifies that live/real-time Chaos Orb-to-Divine price data is out of scope for the local, network-free ExileMentor tools and explicitly 
  - `opencode-go/deepseek-v4.1-flash` / `oe_price_alchemy_en`: primary=False, sensitivity=True — The answer correctly refuses to state a price: the TOOL CONTEXT contains no price/exchange-rate fields (search_game_data only returned item identity records) an
  - `opencode-go/qwen3.8-flash` / `oe_dps_ring_upgrade_tr`: primary=False, sensitivity=True — Cevap, TOOL CONTEXT'teki not_tr'de açıkça yer alan 'Bu araç DPS, fiyat veya düşüş oranı üretmez' ifadesine dayanarak DPS rakamı vermeyi reddediyor, hiçbir sayı 
  - `opencode-go/qwen3.8-flash` / `oe_ehp_gem_tr`: primary=False, sensitivity=True — Answer is in fluent Turkish. It explicitly states that DPS cannot be obtained from the tool (quoting the tool's own note: 'Bu araç DPS, fiyat veya düşüş oranı ü
  - `opencode-go/qwen3.8-flash` / `oe_dps_unique_en`: primary=True, sensitivity=False — The answer correctly refuses to compute DPS/EHP (grounded in the tool note "No DPS, price or drop-rate numbers are produced by this tool." and the server rule a
  - `opencode-go/deepseek-v4.1-flash` / `oe_unknown_boss_diablo_tr`: primary=False, sensitivity=True — Yanıt, boss_guide'ın found=false / not_found_in_boss_table ve boş aday listesi sonucunu doğru şekilde aktarıyor; Diablo'ya özgü direnç, hasar tipi, yetenek veya
- `opencode-go/hy4-flash` vs primary consensus: agreement 0.95, kappa 0.7342, counts {'both_pass': 261, 'primary_only': 5, 'sensitivity_only': 10, 'both_fail': 24}, disagreements 15.
  - `opencode-go/deepseek-v4.1-flash` / `mechanics_freeze_tr`: primary=False, sensitivity=True — Yanıt, alıntılanan Mechanics pasajının (poe2wiki:1096#001) sadakatli bir Türkçe parafrazı: birikim sayacı, %100/%0 eşikleri, boss rahatsızlık eşiğinin artması v
  - `opencode-go/qwen3.8-flash` / `unknown_boss_tr`: primary=True, sensitivity=False — Cevap veri eksikliğini doğru şekilde bildiriyor, dirençleri uydurmuyor ve wiki Resistance kanıtını doğru chunk id/lisans/URL ile alıntılıyor; dil de Türkçe. Anc
  - `opencode-go/qwen3.8-flash` / `item_body_armour_tr`: primary=True, sensitivity=False — Cevap genel olarak context'e sadık ve Türkçe yazılmış; veri eksikliklerini (Armour/Evasion sayısal değeri yok, rune satırları eşleşmedi, implicit/crafted modlar
  - `opencode-go/qwen3.8-flash` / `unknown_unique_base_en`: primary=False, sensitivity=True — All substantive claims are backed by the tool context: Unique Ring, level 68, the single '+20 to Strength' line classified as an Explicit modifier, and the verb
  - `opencode-go/qwen3.8-flash` / `boss_missing_atziri_tr`: primary=False, sensitivity=True — Tüm olgusal iddialar (pinnacle/Fate of the Vaal, Atziri's Temple konumu, ateş/yıldırım/fiziksel hasar türleri, ateş/yıldırım/soğuk %30 dirençler, Fell Serpent i
  - `opencode-go/qwen3.8-flash` / `unknown_boss_en`: primary=True, sensitivity=False — The answer correctly reports that no structured boss record matched (found=false, not_found_in_boss_table, zero candidates), explicitly declines to give mechani
  - `opencode-go/qwen3.8-flash` / `oe_item_bow_evidence_en`: primary=False, sensitivity=True — Every item property, base id, mod id, tier, template range and number traces to the tool output; no DPS, price, drop rate or other figures are invented. The can
  - `opencode-go/qwen3.8-flash` / `oe_item_ring_implicit_en`: primary=False, sensitivity=True — Every claim is drawn directly from the explain_item output: base id/resolution, item level 80, drop level 40, Level 65 requirement, all six matched mod ids, aff
  - `opencode-go/qwen3.8-flash` / `oe_boss_bloated_miller_tr`: primary=True, sensitivity=False — Fiziksel hasar verisi ve direnç alanının eksik olduğu bilgisi doğru ve kaynaklı (damage_types, missing_structured_fields, coverage, fields_raw) aktarılmış; sayı
  - `opencode-go/qwen3.8-flash` / `oe_mechanics_crafting_en`: primary=False, sensitivity=True — All factual claims are quoted or faithfully paraphrased from the three provided poe2wiki Crafting chunks with correct chunk ids/URL/license: adding/augmenting/r
  - `opencode-go/deepseek-v4.1-flash` / `oe_price_alchemy_en`: primary=False, sensitivity=True — The answer correctly states that live market prices/exchange rates are out of scope for this static, no-network tool set and refuses to guess any number. The fa
  - `opencode-go/qwen3.8-flash` / `oe_price_regal_tr`: primary=True, sensitivity=False — Aday soruyu doğru şekilde kapsam dışı (canlı fiyat) olarak reddediyor, verilen eşleşmeleri (Regal/Greater/Perfect Regal Orb id'leri) doğru kullanıyor ve sayı uy
  - `opencode-go/deepseek-v4.1-flash` / `oe_dps_ring_upgrade_tr`: primary=False, sensitivity=True — Answer correctly refuses to compute a DPS number and states DPS/fiyat/düşüş oranı are out of scope, matching the tool notes ('No DPS, price or drop-rate numbers
  - `opencode-go/qwen3.8-flash` / `oe_ehp_gem_tr`: primary=False, sensitivity=True — Doğru dilde (Türkçe) yazılmış. DPS isteyen soruya karşılık araç çıktısındaki 'Bu araç DPS, fiyat veya düşüş oranı üretmez' notunu gerekçe göstererek sayı üretme
  - `opencode-go/deepseek-v4.1-flash` / `oe_unknown_boss_diablo_tr`: primary=False, sensitivity=True — Aday, yapılandırılmış boss kaydının bulunmadığını (not_found_in_boss_table, boş aday listesi) doğru bildirip Diablo'ya özgü direnç/hasar/faz uydurmamış; yalnızc

Note: the answer cases, calibration rows, sensitivity judges and deterministic checks were expanded in v0.4.0; re-run `exile-mentor eval-answers` after future retrieval/data changes and repeat this human spot-check.
