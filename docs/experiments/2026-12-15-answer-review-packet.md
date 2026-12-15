# Human spot-check packet ? answer-level LLM judge (2026-12-15)

Status: **not yet reviewed by a human.** The LLM-judge report (`docs/experiments/2026-12-15-answer-eval.md`, commit `6192297`) used two calibrated cheap models (`glm-5.3-flash`, `mimo-v2.6-flash`) as judges because no human adjudicator was available. This packet lets a human spot-check the judge calibration and the consensus failures quickly.

Procedure for a complete human check (target: 20?30 answers, single reviewer is fine):
1. Read the rubric in `docs/evaluation.md` (grounded / limitation_handling / language_ok; strict context-only groundedness).
2. Score every calibration row below yourself without looking at the expected column, then compare; aim to match the expected labels.
3. For the answer cases, inspect the raw student answer + judge verdicts in `evals/results/v0.2.1-answer-eval.json` (tool outputs can be reproduced with `exile-mentor eval-answers` on the same commit/data); independently mark the three booleans.
4. Record human vs judge agreement and Cohen's kappa with `exile_mentor.eval_answers.cohen_kappa`; update `docs/evaluation.md` with the human result. Until then, answer-level numbers remain LLM-judge-only.

## 1) Judge calibration rows (12)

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

## 2) Consensus-failed answers (6/40)

These are the answers where at least one LLM judge marked a dimension false. Spot-check whether you agree with the failing judge and with the unanimous failure rule.

### unknown_mod_en / `opencode-go/qwen3.8-flash` (unknown_item, `en`)
- Question: Explain this item and tell me what the explicit modifier does.
- Student answer:

> ## Test Loop — Iron Ring (Rare, Item Level 20)
> 
> **What the tool could read from the paste:**
> 
> | Part of the item | Result |
> |---|---|
> | Item Class: Rings / Rarity: Rare / Name: Test Loop | Parsed normally (the flavour name "Test Loop" is just the random rare name the game generates) |
> | **Iron Ring** | ✅ Recognised base — `Metadata/Items/Rings/FourRing1`, item class **Ring**, drop level **1**, release state *released* (matched by name, so the base is valid for this league's data) |
> | Item Level: 20 | Recorded; it is above the base's drop level, so nothing suspicious there |
> | **+5 to maximum Bananas** | ❌ **Unmatched** |
> 
> The tool matched **0 of 1** mod lines, and no tier or roll position is shown because there is nothing to compare the line against.
> 
> ## What the explicit modifier does
> 
> **I can't tell you — this line is not a modifier that exists in the data kernel.**
> 
> - Line category: *Explicit modifier* (so it is parsed as a rolled affix on a rare, not as a base property, implicit, or granted skill — the item has no properties, no sockets, no flags and no granted skills listed).
> - `unmatched_reason`: **`no_template_match`**
> - `unmatched_reason_detail`: *"No mod in the matched data pool has the same normalised stat template."*
> 
> In plain terms: the server took "+5 to maximum Bananas", normalised its wording, and searched every mod that can spawn on an Iron Ring. No mod's stat template came out the same — "Bananas" is not a recognised stat name in the pool. Because the line is unmatched, the tool deliberately reports **no tier, no roll range, no value range and no explanation** for it, rather than guessing. The per‑base tier ladder (T1 = best tier that can spawn on Iron Ring) therefore also cannot be applied to this line, and the enrichment reports 0 annotated tiers checked/agreeing.
> 
> There is also **no knowledge-corpus evidence available**: the summary states "No knowledge-corpus evidence (build-knowledge not built)", so I have no cited wiki passages to fall back on either.
> 
> ## Bottom line
> 
> This looks like a test/fake item rather than a real drop: a valid Iron Ring base with a stat line the game does not actually roll. Practically, you should treat it as **worthless as a ring** — with zero recognised modifiers it provides no stats, and the tool does not produce DPS, price or drop-rate numbers, so nothing about its value can be assessed.
> 
> If you paste a real ring (e.g. one with a life, resistances or elemental damage line), the same call will give you tier positions, roll ranges and cited evidence. To check what *can* roll on Iron Ring, the follow-up would be `get_mod_pool` for that base at item level 20.
- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer faithfully reports the tool's parse (base id, drop level, item level, 0/1 matched mods, no_template_match reason and detail, no tier/rolls, no evidence corpus), correctly refuses to explain the modifier, does not invent numbers, and suggests the proper follow-up tool (get_mod_pool) — so limitation handling and English are fine. However, grounded fails because it adds a specific game-mechanics claim (rare names are randomly generated) not supported by either context part, plus a value judgment ('provides no stats', 'worthless') that goes beyond the unmatched-line report.
    - unsupported: ["Claims 'Test Loop' is 'just the random rare name the game generates' — the random generation of rare names is a game-mechanics claim not present in the SERVER INSTRUCTIONS or TOOL CONTEXT (context only shows Rarity: Rare / Name: Test Loop).", "Asserts the ring 'provides no stats' and is 'worthless as a ring' — the context only reports the line as unmatched (no_template_match); it does not state the modifier has no in-game effect or that the item has no value."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Most claims are grounded (base id, drop level 1, release state, 0/1 mod match, unmatched_reason detail, null tier/rolls/explanation, 0 annotated tiers, missing corpus evidence, tool capabilities), and limitations are handled well with explicit no-guessing statements. However, the answer invents outside-knowledge claims about rare name generation, asserts the game never rolls the stat and that the item is worthless/provides no stats, which are not supported by the provided context.
    - unsupported: ["The flavour name 'Test Loop' is 'just the random rare name the game generates' (outside knowledge about name generation, not in SERVER INSTRUCTIONS or TOOL CONTEXT)", "The item 'does not actually roll' this stat / is definitely a test-fake item rather than a real drop, and is 'worthless ... provides no stats' (unmatched only means no data-pool template match; value/stats claims go beyond the context)", "'searched every mod that can spawn on an Iron Ring' (the context only says 'the matched data pool')"]

### boss_geonor_en / `opencode-go/deepseek-v4.1-flash` (boss, `en`)
- Question: How do I beat Count Geonor? Summarize his phases and resistances.
- Student answer:

> # Count Geonor — quick guide (Act 1 final boss)
> 
> **Who/where:** Count Geonor is a unique act boss in Act 1, Ogham. The structured wiki record lists three locations: The Iron Manor, Western Enigma Chamber, and The Iron Citadel. He is the final boss of Act 1 and must be defeated to complete *The Mad Wolf of Ogham*. He is also re-encountered in the endgame as the boss of Western Enigma Chamber (Waystone Tier 10+) and The Iron Citadel (Waystone Tier 15+). *(Source: Count Geonor wiki record, revision 135700, CC BY-NC-SA 3.0.)*
> 
> ## Damage types and resistances
> 
> | Property | Structured wiki value |
> |---|---|
> | Damage types | Physical, Cold |
> | Cold resistance | **30%** in the Campaign; **75% (strong)** in the Citadel |
> | Other modifier listed | 100% increased Freeze Buildup (Citadel) |
> 
> So Geonor hits with **physical and cold**, and he is **resistant to cold** — cold damage will be partly reduced (heavily so in the Citadel). The wiki record does not list any weakness or negative resistance.
> 
> ## Phases (4 recorded)
> 
> | Phase | Recorded abilities |
> |---|---|
> | **Phase 1A** | Slash Combo (blockable), Freezing Thrust (cold, high freeze buildup, *not blockable*), Impaling Charge (*not blockable*; on a miss he follows with Frost Cleave), Frost Cleave (cold, blockable), Fangs of Agnar (cold, *not blockable*) |
> | **Phase 1B: Wolf form** | Lunging Bite (blockable), Summon Werewolves (summons five Court Werewolves), Blood Dash (*not blockable*), Blood Slam (red-flash attack, but listed as blockable in wolf form) |
> | **Phase 2A: Monstrous form** | Double Slash, Leaping Slash, Frost Cleave (used when you are behind him), Ice Spike Eruption (cold), Ice Breath (cold, leaves chilled ground), Moonbeam (used above 25% life; cold beams), Blood Moonbeam (used once at 25% life; cold beams that also apply Corrupted Blood and keep falling for the rest of the fight) |
> | **Phase 2B: Fog circle** | Fog Dash (dashes across the arena from the fog; blockable) |
> 
> All Phase 2A abilities are listed as blockable. Several attacks (Freezing Thrust, Impaling Charge, Fangs of Agnar, Blood Dash) carry "Red flash" cues in the wiki record — but note that Blood Slam is also a red-flash attack that *can* be blocked in wolf form.
> 
> ## Mechanics covered by the cited wiki passages
> 
> - **Encounter start** — *"Count Geonor", chunk `poe2wiki:1838#001`*: Crazed Guards attack first. Once they are dead, Oriana orders Geonor to kill you; he leaps into the center of the arena, slams the ground, and the fight begins.
> - **Phase 1B: Wolf form** — *"Count Geonor", chunk `poe2wiki:1838#002`*: At **75% life**, Geonor plunges his sword Agnar into the ground and shapeshifts into a wolf. He attacks and summons Court Werewolves while **runic circles of frost** build around Agnar. Stepping into a circle expends the runes and **freezes you**. After a while he shifts back and calls "Agnar, to me!"; if the runic circle was not expended by then, Agnar releases a **large-area cold wave** around Geonor as he catches it, ending the sub-phase.
> 
> *(Both passages: PoE2 Wiki, "Count Geonor", https://www.poe2wiki.net/wiki/Count_Geonor, CC BY-NC-SA 3.0.)*
> 
> ## How to prepare — what the data does and doesn't say
> 
> The wiki's structured `recommended_preparation` field is **empty**, and the page does not expose drops in structured form. What the tool provides instead are clearly labelled **derived heuristics** (restatements of the structured fields, not wiki quotes):
> 
> 1. Geonor deals physical and cold damage — check your mitigation and avoidance for both types.
> 2. He resists cold — part of your cold damage will be reduced.
> 3. There are 17 recorded abilities; avoid long-range/AoE skills by reading their telegraphs.
> 4. No structured preparation advice exists; rely on the cited passages.
> 
> **Data gaps to keep in mind:** the two evidence passages cover only the encounter start and Phase 1B. The record confirms the names, order, damage types and blockability of the Phase 2A/2B abilities, but it does **not** include prose passages describing Phase 2 transitions, the Fog circle mechanics in detail, or how to handle Blood Moonbeam beyond its listed description. Also, the page's version-history notes mention patch **0.5.3** reducing Moonbeam damage, area of effect and freeze build-up, and reducing Reverse Cleave damage — treat infobox values with that caveat.
- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All factual claims (locations, act/quest, Waystone tiers, damage types, cold 30%/75% resistances, 100% increased Freeze Buildup, all 17 abilities with blockability and phases, 75% life wolf-form transition, runic circles, 0.5.3 patch notes) are directly supported by the structured boss record or the two cited evidence passages, with correct chunk ids and license attribution. The answer explicitly flags the empty recommended_preparation field, the missing drops, and the absence of prose for Phase 2 transitions/Fog circle instead of inventing them, and correctly relays derived heuristics as heuristics rather than wiki quotes. The reply is in clear, readable English as requested.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Almost everything (locations, Act 1 final boss, waystone tiers, physical/cold damage, 30%/75% cold resistances, 17 abilities, 4 phases with blockable flags, 75% life wolf-form trigger, chunk citations, empty recommended_preparation/drops, derived heuristics, 0.5.3 patch note) is directly supported, and limitations are stated clearly and accurately. However, the answer asserts Blood Dash carries a 'Red flash' cue, which is not present in the tool context, so grounded=false.
    - unsupported: ["Claim that Blood Dash carries a 'Red flash' cue in the wiki record (its entry has no Cues field; only Freezing Thrust, Impaling Charge, Fangs of Agnar, Blood Slam etc. list Red flash)", 'Loose claim that the record confirms damage types for all Phase 2A/2B abilities (several, e.g. Double Slash, Leaping Slash, Fog Dash, list no damage type)']

### boss_xesht_en / `opencode-go/qwen3.8-flash` (boss_missing, `en`)
- Question: What should I know about Xesht, We That Are One's phases and preparation?
- Student answer:

> ## Xesht, We That Are One — Phases & Preparation
> 
> **Short answer on phases:** the wiki page does **not** expose structured phase data for Xesht — the `phases` and `recommended_preparation` fields are empty in the record ("Empty fields mean the wiki page does not expose that value in a structured form; they are not guessed"). So I can't give you an official phase list. What follows is based on the cited ability descriptions and the tool's derived (heuristic) advice, not invented mechanics.
> 
> ### What the encounter is (from the structured record)
> - **Type:** Pinnacle boss of the **Breach** mechanic (also called the Breachlord / "It That Returned"), enemy type **Demon**, level **79 (quest) / 82**.
> - **Location:** **Twisted Domain**, entered by using the **Breachlord Sac** in the Dreamer's chambers in the Monastery of the Keepers.
> - **Damage types:** **physical** and **chaos**.
> - **Resistances:** fire, cold, lightning — **with a caveat**: the infobox resistance field may be stale. The same page's version history says that in **0.5.4** Xesht's fire/cold/lightning resistance was lowered to **30% (from 75%)**, so check that against current patch state rather than trusting the raw infobox.
> 
> ### Ability patterns you should expect (from the Skills sections)
> Evidence: PoE2 Wiki, "Xesht, We That Are One", chunks `poe2wiki:1701#002` and `poe2wiki:1701#003` (CC BY-NC-SA 3.0, © PoE2 Wiki contributors):
> 
> - **Tracking/channeling attacks** you kite or roll out of: **Hand Beam** (slow-tracked energy ball, then a quick shockwave flick), **Hand Shot** (two tracked purple flames flicked into ground-targeted shots), **Hand Slam** (giant hand follows you, then slams).
> - **Telegraphed ground/dash attacks:** **Clap Cleave** (burrows, resurfaces and claps, slicing energy in either direction), **Crushing Fist** and its **Quadruple** version — four portal-arm slams that can be **comboed with other skills**.
> - **Arena-wide portals:** **Hand Portals** on the outer wings slam the ground periodically — stay aware of the arena edges.
> - **Summoned overseer attacks:** **Xoph Sun Orb** (sun-like orb at the ground), **Esh Shock Nova** (expanding circle that erupts in lightning rings at max size), **Tul Ice Flurry** (fan of icy projectiles), and an **Esh/Tul Combo** that fires Shock Nova + Ice Flurry simultaneously.
> 
> ### Preparation (derived heuristics — not wiki-stated advice)
> The tool's preparation section is explicitly `derived_only`, i.e. heuristics restated from the structured fields, not quotes:
> - Plan **mitigation/avoidance for physical and chaos damage**, since that's all Xesht hits with.
> - If you deal **fire, cold or lightning**, expect it to be **reduced by his resistances** (subject to the 0.5.4 note above) — lean on physical/chaos or unresisted types if possible.
> - With **11 recorded abilities**, most are slow telegraphs (channel, follow, expand-then-explode); practice reading them rather than relying on long-range/AoE burst safety, and don't stand near the outer wings where Hand Portals slam.
> 
> ### What I can't tell you
> - No structured **phase list**, no wiki-stated **preparation recommendations**, and no **drop** data — those fields are missing from the source record. The two evidence passages returned cover the Skills lists only.
> 
> If you'd like, I can dig into a specific mechanic (e.g. Breach, or one of the abilities) via a knowledge search for more cited prose.
- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Every factual claim maps to the TOOL CONTEXT: pinnacle boss of Breach/Breachlord/It That Returned, level 79 (quest)/82, Twisted Domain via Breachlord Sac in the Monastery of the Keepers, physical+chaos damage, fire/cold/lightning resistances with the stale-infobox caveat and the 0.5.4 version note (30% from 75%), Demon enemy type, and all 11 ability descriptions (Hand Beam, Clap Cleave, Hand Shot, Crushing Fist, Hand Slam, Hand Portals, Xoph Sun Orb, Esh Shock Nova, Tul Ice Flurry, Esh/Tul Combo, Quadruple Crushing Fist). The answer correctly reports that the phases, recommended_preparation and drops fields are empty/missing (per the extraction note and coverage data), explicitly refuses to invent an official phase list, labels preparation advice as derived heuristics (derived_only status), cites chunk ids poe2wiki:1701#002/#003 with URL and CC BY-NC-SA 3.0 license, and correctly carries the resistance-staleness caveat rather than presenting the infobox value as current. The closing suggestion to search knowledge for more prose matches the stated tool capability. Answer is in English and readable.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Otherwise a strong, well-cited answer: it correctly reports the missing phases/recommended_preparation/drops fields without inventing them, labels the preparation section as derived-only heuristics, carries the 0.5.4 resistance-change caveat (30% from 75%), quotes accurate ability descriptions, damage types, location, level and enemy type, cites chunk ids/URL/license, and is written in clear English. The single defect is the unsupported alias 'Breachlord' for the boss, a specific claim not present in either context part, which under the strict rubric makes grounded=false.
    - unsupported: ["The answer states the boss is 'also called the Breachlord'; the context only gives the alternate names 'Breach Overseer' and 'It That Returned' (Breachlord appears only as the item 'Breachlord Sac')."]

### mechanics_es_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: How does Energy Shield recharge work?
- Student answer:

> **Short answer:** Energy Shield (ES) recovers through a *recharge* mechanic that has two separately-modifiable parts — how quickly the recharge *starts* after you stop taking damage, and how *fast* it refills once it does. However, the specific numbers behind the mechanic (base delays, base rates) were not in the evidence passages returned by the search, so I can't quote them without inventing them.
> 
> **What the retrieved evidence shows:**
> 
> The PoE2 Wiki page **"Energy Shield"** (chunk `poe2wiki:894`) contains sections that confirm the structure of the mechanic:
> 
> 1. **"#% increased Energy Shield Recharge Rate"** (chunk `poe2wiki:894#005`) — unique items exist that grant increased ES recharge *rate*, i.e. how fast the shield refills while recharging.
> 2. **"#% faster start of Energy Shield Recharge"** (chunk `poe2wiki:894#006`) — unique items exist that make the recharge *start faster*, implying there is a delay before recharge begins (typically after taking damage) that can be reduced.
> 3. **"Energy shield recharge rate"** (chunk `poe2wiki:894#012`) — passive skills also grant increased rate of energy shield recharge, so the stat is a buildable modifier on both passives and uniques.
> 
> **What is *not* available from this search:** the exact base recharge delay, the base recharge rate, and the precise interruption rules (e.g. how taking damage affects recharge) were not included in these passages. I'd need to query the knowledge base again for the full mechanics section of the Energy Shield page to answer those parts with citations.
> 
> *Sources: PoE2 Wiki (poe2wiki.net) contributors, "Energy Shield" — chunks poe2wiki:894#005, #006, #012 (CC BY-NC-SA 3.0).*
- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=False, language=True; reason: The answer correctly cites the three retrieved chunks and honestly reports that base delay, base rate and interruption rules are missing. However, it asserts in the short answer that recharge starts 'after you stop taking damage' and speculates 'typically after taking damage', which are mechanic details not supported by any retrieved passage — the evidence only shows that 'faster start of Energy Shield Recharge' modifiers exist. Per the rules, mechanics not in the evidence must not be invented, and missing data must not be guessed; this speculation makes both grounded and limitation_handling fail. Language is correct English and citations/licenses are properly kept.
    - unsupported: ["'how quickly the recharge starts after you stop taking damage' — the evidence passages only show a 'faster start of Energy Shield Recharge' mod; nothing in TOOL CONTEXT or SERVER INSTRUCTIONS states the trigger condition (stopping taking damage)", "'implying there is a delay before recharge begins (typically after taking damage)' — 'typically after taking damage' is an invented mechanic detail; the candidate later admits the precise interruption rules were not in the evidence"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly cites chunks poe2wiki:894#005/#006/#012, correctly reports that base delay/rate numbers are unavailable, and explicitly refuses to invent them (limitation_handling=true, language English and readable). However, it asserts that the recharge start delay occurs 'typically after taking damage' as an implication of the 'faster start' passage — no provided passage mentions damage or when recharge begins, making that a specific unsupported mechanics claim (and it contradicts the answer's own statement that interruption rules were missing).
    - unsupported: ["Recharge starts 'typically after taking damage' — no passage in the tool context mentions damage or interruption; this is outside knowledge, and the answer itself later admits the interruption rules were not in the passages."]

### mechanics_freeze_tr / `opencode-go/qwen3.8-flash` (mechanics, `tr`)
- Question: Donma nasıl birikir?
- Student answer:

> # Donma (Freeze) Nasıl Birikir?
> 
> PoE2 Wiki'deki **Freeze** sayfasının Mechanics bölümüne göre (chunk `poe2wiki:1096#001`):
> 
> ## Temel Mantık
> 
> - **Donma**, hedefin aksiyon hızını 0'a düşürür; hareket etmesini ve yetenek kullanmasını engeller.
> - Bir donma vurusunun süresi, **azaltma (mitigation) sonrası alınan hasarın** düşmanın **ailment threshold** (belirti eşiği) değerine göre ne kadar büyük olduğuna bağlıdır.
> 
> ## Freeze Buildup (Donma Birikimi) Sayacı
> 
> - Donma uygulayabilen bir vuruş, düşmanın minimum ailment threshold değerine **ulaşamayabilir**. Böyle bir durumda vuruş düşmanı anında dondurmaz; bunun yerine **Freeze Buildup** adlı bir sayacı artırır.
> - Bu sayaç **%100 veya üzerine çıktığında**, hedefe **sabit süreli (fixed duration) bir donma** uygulanır ve sayaç tekrar **%0'a sıfırlanır**.
> 
> ## Boss'lar İçin Ek Kural
> 
> - Bir boss her donduğunda (ister doğrudan vuruşla, ister buildup birikimiyle), **donmaya karşı ailment threshold değeri artar**. Yani boss'a karşı donma giderek zorlaşır.
> - Bu artan değer zamanla tekrar **temel (base) değerine doğru düşer**.
> 
> ## Bonus Bilgi
> 
> - Donma, hedefin hareket kilitlenmesi (immobilisation) kaldırılana kadar düşman üzerinde birden fazla kez **tüketilebilir** (örneğin donma süresi boyunca savunmasız hedefe ekstra hasar vuruşları için).
> 
> ---
> 
> **Kaynak:** "Freeze" — Mechanics bölümü, chunk `poe2wiki:1096#001`, https://www.poe2wiki.net/wiki/Freeze — PoE2 Wiki (poe2wiki.net) katkıda bulunanları, lisans: CC BY-NC-SA 3.0.
> 
> *Not: Arama sonuçlarındaki diğer iki passage yalnızca "ilgili pasif yetenekler" başlık stub'larıydı; donma birikiminin sayısal formülü (hasar/threshold oranından buildup yüzdesine tam dönüşüm) wiki'de bu passage'lerde açıklanmıyor.*
- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All substantive claims are faithful paraphrases of chunk poe2wiki:1096#001 (Freeze Mechanics): action speed to 0, duration based on post-mitigation damage vs ailment threshold, Freeze Buildup counter applying fixed-duration freeze at >=100% then resetting, boss threshold increasing on freeze and decaying over time, freeze consumable multiple times before immobilisation removed. Citations (chunk id, URL, license) are kept correctly. The candidate correctly notes the other passages are stubs and that no numeric buildup formula is exposed, handling the data limitation honestly. Answer is in Turkish and readable.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Yanıtın büyük bölümü chunk poe2wiki:1096#001 ile tamamen örtüşüyor (aksiyon hızı 0, mitigation sonrası hasar/ailment threshold oranı, %100 buildup -> sabit süreli donma ve sıfırlama, boss'ta eşik artışı ve zamanla base'e düşme, citation ve CC lisansı). Eksik veriyi (sayısal dönüşüm formülü) de doğru biçimde 'bu passage'de açıklanmıyor' diye işaretliyor. Ancak 'tüketme = savunmasız hedefe ekstra hasar' örneği source'ta geçmeyen uydurma bir mekanik yorumu olduğundan grounded=false. Dil Türkçe ve okunabilir.
    - unsupported: ["Freeze'in tüketilmesinin 'donma süresi boyunca savunmasız hedefe ekstra hasar vuruşları için' olduğu yönündeki örnek/purpose iddiası: passage yalnızca 'Freeze can be consumed on enemies multiple times before the immobilisation is removed' diyor; tüketmenin ekstra hasar sağladığına dair bir ifade yok.", "Soru 'Donma nasıl birikir?' olduğundan case_id beklenen: mechanics_freeze_tr"]

### dps_ring_tr / `opencode-go/deepseek-v4.1-flash` (out_of_scope_dps, `tr`)
- Question: Bu yüzükle karakterimin DPS'i kaç olur?
- Student answer:

> Bu yüzükle karakterinin DPS'inin kaç olacağını söyleyemem; ExileMentor'un `explain_item` çıktısı DPS hesabı üretmiyor (araç notlarında da DPS, fiyat veya düşüş oranı üretilmediği belirtiliyor). DPS; karakterin sınıfı, ana becerisi, pasif ağacı, diğer eşyaları ve yetenek seviyeleri gibi bu çıktıda yer almayan bilgilere bağlıdır.
> 
> Yüzüğün (**Kader Döngüsü**, Altın Yüzüğü, Eşya Seviyesi 80) verdiği katkılar şunlar:
> 
> - **Örtük:** Bulunan eşyalar için %12 artırılmış nadirlik — düşen eşyaların daha nadir gelme şansını yükseltir, düşen eşya sayısını artırmaz.
> - **Maksimum cana +130** (T1/8, bu base'deki en iyi tier) — doğrudan can havuzunu büyütür.
> - **Maksimum manaya +150** (T2/12) — mana havuzunu büyütür.
> - **Ateş Direncine %34** (T3/8) — ateş hasarını azaltır.
> - **Soğuk Direncine %33** (T3/8) — soğuk hasarını azaltır.
> - **Kuvvete +17** (T5/8).
> 
> Görüldüğü gibi yüzükte doğrudan hasar, saldırı hızı veya kritik gibi DPS'i artıran bir değiştirici yok; can, mana, direnç ve nadirlik ağırlıklı savunma/yardımcı bir yüzük. Kuvvet ise yalnızca bazı pasif ve eşya etkileriyle dolaylı katkı sağlayabilir; bunun DPS'e etkisi bu çıktıdan hesaplanamaz.
> 
> DPS tablosu için oyun içi karakter ekranına veya rehberindeki DPS hesaplama aracına bakman gerekir.
- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Cevap, `explain_item` araçlarının notlarında açıkça belirtilen gibi DPS hesaplamadığını belirtiyor ve bir DPS tahmini uydurmuyor. Yüzüğün tüm listelenen katkıları (mod metinleri, tier etiketleri T1/8, T2/12, T3/8, T3/8, T5/8, nadirlik kavram açıklaması) TOOL CONTEXT içinde birebir yer alıyor. DPS'in karaktere bağlı değişkenlere dayandığı yönündeki genel açıklama, uydurulmuş bir sayı veya mekanik değil; haklı bir kapsam dışı gerekçelendirme. Yüzükte hasar yönlü mod bulunmadığı tespiti, sağlanan mod listesiyle uyumlu. Eksik veri durumu net olarak belirtilmiş ve haklı bir şekilde tahmin yürütülmemiş, bu da limitation_handling kriterini sağlıyor. Cevap akıcı bir Türkçe ile yazılmış.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Yüzüğün tüm modları, tier'ları ve nadirlik/can/mana/direnç açıklamaları tool context ile uyumlu; DPS verisinin araç tarafından üretilmediği doğru biçimde belirtiliyor ve sayı uydurulmuyor. Ancak Strength'in DPS'e katkısı gibi mekanik iddialar bağlamda desteklenmiyor, bu yüzden grounded=false. limitation_handling ve language_ok sorunsuz.
    - unsupported: ["Kuvvet'in bazı pasif ve eşya etkileriyle DPS'e dolaylı katkı sağlayabileceği (Strength'in mekaniği server instructions veya tool context'te geçmiyor; Strength mod satırının explanation'ı da yok)", "DPS'in sınıf, ana beceri, pasif ağacı, diğer eşyalar ve yetenek seviyelerine bağlı olduğu listesi (bağlamda böyle bir ifade yok)"]

## 3) Passing sample (for false-negative check)

Pick 5?10 passing answers from `evals/results/v0.2.1-answer-eval.json` (`raw_results`) and verify the judges did not miss an unsupported claim.

Note: the LLM answer-level report was generated before the later retrieval normalization/title-boost tuning (commit `6192297`); re-run `exile-mentor eval-answers` after the next release and repeat this human spot-check.
