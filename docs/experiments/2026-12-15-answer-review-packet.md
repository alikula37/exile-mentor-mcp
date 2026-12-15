# Human spot-check packet — answer-level LLM judge (2026-12-15)

Status: **not yet reviewed by a human.** The LLM-judge report (`docs/experiments/2026-12-15-answer-eval.md`, package `0.3.0`, git `07893ec`) used 2 primary calibrated cheap models and optional sensitivity judge(s) as judges because no human adjudicator was available. This packet lets a human spot-check the judge calibration and the consensus failures quickly.

Run scale: 50 answer cases × 2 student models = 100 answers; 12 hand-labelled calibration rows.

Procedure for a complete human check (target: 25–30 answers, single reviewer is fine):
1. Read the rubric in `docs/evaluation.md` (grounded / limitation_handling / language_ok; strict context-only groundedness).
2. Score every calibration row below yourself without looking at the expected column, then compare; aim to match the expected labels.
3. For the answer cases, inspect the raw student answer + judge verdicts in `evals/results/v0.3.0-answer-eval.json` (tool outputs can be reproduced with `exile-mentor eval-answers` on the same commit/data); independently mark the three booleans.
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

## 2) Consensus-failed answers (9/100)

These are the answers where at least one primary judge marked a dimension false. Spot-check whether you agree with the failing judge and with the unanimous primary rule.

### item_ring_en / `opencode-go/deepseek-v4.1-flash` (item, `en`)
- Question: Explain this rare ring and tell me what the modifier tiers mean.
- Student answer:

> ## Doom Loop — Gold Ring (Rare)
> 
> **Item level:** 80 · **Requires:** Level 65  
> **Base:** Gold Ring (`Metadata/Items/Rings/FourRing10`, drop level 40)  
> **Matching:** 6/6 mod lines matched; no unmatched lines.
> 
> ### What the modifier tiers mean
> 
> Tiers are **per base item**: for a given modifier group on the Gold Ring base, **T1 is the best tier that can spawn on that base**. So the lower the tier number, the stronger the modifier. The tier and family size are reported from the data kernel’s `match.tier`; every line rolled within its stated range.
> 
> No annotated tiers were present on the pasted item (`0/0` checked), so the tiers below are **computed from data**, not cross-checked against item-text annotations. That is not a disagreement — there is simply no annotated tier to compare.
> 
> ### Modifier-by-modifier
> 
> | Line | Type | Tier | What it means |
> |---|---|---|---|
> | **12% increased Rarity of Items found** | Implicit | No tier reported | Matches `RingImplicitItemFoundRarityIncrease1`. Rarity improves the chance that dropped items are Magic, Rare or Unique instead of Normal; it does **not** add more drops. (`glossary:concept:rarity`) |
> | **+130 to maximum Life** | Explicit | **T1/8 — best tier on this base** | Matches `IncreasedLife8` (“Virile”); roll 130 is within **120–139**, required level 54. Life is your health pool; when it reaches 0 your character dies. Flat `+X to maximum Life` raises the pool, while `% increased maximum Life` scales it by a percentage. (`glossary:concept:life`) |
> | **+150 to maximum Mana** | Explicit | **T2/12** | Matches `IncreasedMana11` (“Blue”); roll 150 is within **150–164**, required level 70. Mana is spent to cast spells and use many skills; `+X to maximum Mana` raises the pool, and some passive/item effects scale damage from maximum Mana. (`glossary:concept:mana`) |
> | **+34% to Fire Resistance** | Explicit | **T3/8** | Matches `FireResist6` (“of the Volcano”); roll 34 is within **31–35**, required level 60. Reduces fire damage taken from hits and ignites. (`glossary:concept:fire_resistance`, `glossary:concept:resistance`) |
> | **+33% to Cold Resistance** | Explicit | **T3/8** | Matches `ColdResist6` (“of the Polar Bear”); roll 33 is within **31–35**, required level 60. Reduces cold damage taken and helps resist freezing and chilling. (`glossary:concept:cold_resistance`, `glossary:concept:resistance`) |
> | **+17 to Strength** | Explicit | **T5/8** | Matches `Strength4` (“of the Lion”); roll 17 is within **17–20**, required level 33. Strength supports Strength-based gear and skills (red gems) and contributes to melee damage and Life-related scaling on some effects. (`glossary:concept:strength`) |
> 
> ### Quick read
> 
> - The standout roll is the **T1 maximum Life** suffix-free prefix: it is the best Life tier available on this base.
> - **Mana is T2/12**, and both resistances are solid **T3/8** rolls.
> - **Strength is T5/8**, the lowest-tier explicit on the ring, though it still sits near the top of its 17–20 range.
> - Resistances share the general concept that they reduce damage of a specific type, subject to the maximum resistance cap shown in the character sheet (`glossary:concept:resistance`).
> 
> This tool output does not provide prices, drop rates, DPS or EHP; those are outside its scope. Evidence references: data-kernel mod IDs listed above, Gold Ring base ID, and glossary concept cards (`glossary:concept:*`, MIT).

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer accurately reports the base item, item level, requirement, 6/6 matching, mod ids, affix names, tiers, roll ranges, required levels, glossary concepts, and correctly notes no annotated tiers (0/0) and that prices/DPS/drop rates are out of scope. However, it makes one incorrect roll-position claim: +17 Strength in a 17–20 range is the minimum roll, not 'near the top', which is an unsupported factual claim about the item, so grounded fails despite otherwise faithful evidence use.
    - unsupported: ["'Strength is T5/8 ... though it still sits near the top of its 17–20 range' — contradicted by the tool context: the matched range for Strength4 is +(17-20), so the roll of 17 is at the bottom of the range, not near the top."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Almost all claims (item level, base id/drop level, 6/6 matches, mod ids, roll ranges, required levels, tier labels, glossary summaries) match the tool context, and limitations (no prices/drop rates/DPS/EHP, annotated tiers 0/0) are handled correctly in English. However, the Quick read asserts the +17 Strength roll sits 'near the top of its 17–20 range' when 17 is the bottom of that range — a factual claim contradicted by the provided data, so grounded=false.
    - unsupported: ["Strength +17 'still sits near the top of its 17–20 range' — 17 is the minimum of the stated 17–20 range (Strength4), not near the top"]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer is an accurate, faithful rendering of explain_item: item level 80, Level 65 requirement, base Gold Ring / Metadata/Items/Rings/FourRing10 with drop level 40, 6/6 matched lines with no unmatched_reason, the correct tier labels (no tier on the implicit, T1/8 life, T2/12 mana, T3/8 fire, T3/8 cold, T5/8 strength), correct mod ids and required levels, correct roll ranges, and correct glossary paraphrases. It also correctly states that tiers are per base item with T1 best, that no annotated tiers existed (0/0) so tiers are data-computed rather than conflicting, and it explicitly flags prices/drop rates/DPS/EHP as out of scope, so limitation handling is satisfied. However, the closing claim that the +17 Strength roll 'sits near the top of its 17–20 range' is false — 17 is the bottom of that range per the tool data, so this is an unsupported/contradicted numeric claim, making the answer not fully grounded. The text is otherwise in the requested language (English) and readable.
    - unsupported: ['"+17 to Strength ... though it still sits near the top of its 17–20 range" — the rolled value 17 is the minimum of the stated 17–20 range (match.stats min=17, max=20), i.e. at the bottom of the range, not the top; this contradicts the TOOL CONTEXT.']

### item_ring_en / `opencode-go/qwen3.8-flash` (item, `en`)
- Question: Explain this rare ring and tell me what the modifier tiers mean.
- Student answer:

> ## Doom Loop — Gold Ring (Rare) · Item Level 80
> 
> A **Rare (yellow) ring** on a **Gold Ring** base (`Metadata/Items/Rings/FourRing10`, drop level 40, requires Level 65 to wear). All **6 of 6 modifier lines matched** a known mod in the data kernel, so every line is explained with confidence — nothing was guessed.
> 
> ### Line-by-line
> 
> | Line | Type | Mod id (affix) | Tier | Range on base | Your roll |
> |---|---|---|---|---|---|
> | +12% increased Rarity of Items found | **Implicit** | `RingImplicitItemFoundRarityIncrease1` | — (no tier) | 6–15% | mid-ish |
> | +130 to maximum Life | Prefix | `IncreasedLife8` (*Virile*) | **T1 / 8** | 120–139 | near top |
> | +150 to maximum Mana | Prefix | `IncreasedMana11` (*Blue*) | **T2 / 12** | 150–164 | — |
> | +34% to Fire Resistance | Suffix | `FireResist6` (*of the Volcano*) | **T3 / 8** | 31–35 | — |
> | +33% to Cold Resistance | Suffix | `ColdResist6` (*of the Polar Bear*) | **T3 / 8** | 31–35 | — |
> | +17 to Strength | Suffix | `Strength4` (*of the Lion*) | **T5 / 8** | 17–20 | — |
> 
> What the stats actually do (from the glossary concept cards, MIT):
> - **Rarity** — raises the chance that a dropped item is Magic/Rare/Unique instead of Normal. It does **not** give you more drops.
> - **Life** — your health pool; the main defence for most non-Energy-Shield builds.
> - **Mana** — resource for spells/skills; some effects scale damage from maximum Mana.
> - **Fire / Cold Resistance** — reduce that element's damage taken; cold also helps against freeze/chill. There is a resistance cap shown on your character sheet.
> - **Strength** — red-gem attribute; supports Str gear/skills and contributes to melee damage and some Life scaling.
> 
> ### What the tiers mean
> 
> Tiers answer one question: **how strong is this affix compared to what the same affix can roll on this particular base item?**
> 
> - **T1 = the best tier that can spawn on this base** for that mod group — and importantly, tiers are *per base item*, not global. The same affix name can be T1 on one base and lower on another.
> - The number after the slash is the **family size** — how many tiers that mod group has at all. So `T1/8` is a much rarer/better result than `T5/8`.
> - On a practical level, higher tier (lower number) also has a **higher required level**, which is why T1 life needs level 54 while T5 strength only needs level 33.
> 
> Reading your ring with that in mind:
> 
> - **Life is T1/8** — the best Life tier this base can roll. That's the standout line on the item.
> - **Mana is T2/12** — second-best out of twelve tiers; good, but a T1 exists.
> - **Fire and Cold res are both T3/8** — solid but mid-high tiers; T1–T2 fire/cold suffixes are reachable on a Gold Ring.
> - **Strength is T5/8** — a low-value tier; T1–T4 strength rolls exist on this base.
> - **The implicit has no tier.** Implicit lines aren't ranked in tiers; your 12% simply sits inside the fixed 6–15% implicit range.
> 
> ### Two caveats worth knowing
> 
> - **Tier source:** this ring's text carried **no in-game tier annotation**, so every tier above is computed from the data kernel (`source: "data"`); the agreement check is `0/0`. If your game client ever shows a tier on the item, that annotation takes precedence.
> - **Out of scope:** the server produces **no price, drop rate, DPS, or EHP numbers**, and the knowledge corpus wasn't built (`include_evidence` was off / build-knowledge not built), so there are no wiki passages to cite for deeper mechanics.
> 
> **Bottom line:** a Rare Gold Ring whose value is carried by a perfect-tier **T1 Life** plus decent T2 Mana and T3 dual resistances, held back by a weak T5 Strength roll and a utility-only rarity implicit. For a Life/resistance-focused build the front half is great; the Strength suffix is the obvious upgrade target.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer is largely faithful: base/mod ids, affix names, tiers (T1/8 Life, T2/12 Mana, T3/8 resists, T5/8 Strength), implicit range, level requirements, 6/6 matches, missing tier annotation (0/0), and out-of-scope statements (no prices/DPS/drop rates, knowledge corpus not built) all match the tool context, and limitation handling is correct. However, it invents roll-position characterizations ('near top' for a mid-range 130 Life roll) not present in the tool output, and adds an unsupported 'rarer' claim about tier frequency, which under the strict rubric makes grounded=false.
    - unsupported: ["Table column 'Your roll' asserts roll positions the tool never reported (rolls arrays are empty): '+130 Life — near top' is actually mid-range within the supported 120–139 band, and no roll-position characterization is provided by the context for any line.", "'T1/8 is a much rarer/better result than T5/8' — the context supports only that T1 is the best tier spawnable on the base; it says nothing about tier roll rarity/frequency, so 'much rarer' is an invented mechanic."]
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=True, language=True; reason: All item facts (base, id, drop/req levels, 6/6 matches, mod ids, roll ranges, tiers, family sizes, required levels), tier semantics (per-base, T1 = best spawnable, note about highest required level), glossary concept summaries and the 0/0 annotation check are directly supported by the tool context; the out-of-scope note (no price/DPS/EHP/drop rates, no evidence corpus) matches the notes and summary fields. Minor qualitative wording (e.g. 'rarer', 'mid-ish') follows reasonably from the stated ranges and required levels rather than inventing data. Answer is in readable English.
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer stays inside the explain_item payload: it reproduces the item/base ids, drop level 40, Level 65 requirement, item level 80, 6/6 matched lines, the exact mod_ids (RingImplicitItemFoundRarityIncrease1, IncreasedLife8, IncreasedMana11, FireResist6, ColdResist6, Strength4) with their affix names, ranges (6-15%, 120-139, 150-164, 31-35, 31-35, 17-20), computed tiers (T1/8, T2/12, T3/8, T3/8, T5/8), and required levels (50/54/70/60/60/33). Glossary concept-card summaries are paraphrased accurately and the tier rules (per-base tiers, family size, higher tier = higher required level) match the tool notes and server ground rules. It correctly discloses that the item carried no in-game tier annotation so all tiers come from the data kernel (source: data, agreement 0/0) and that annotation would take precedence. Limitations are handled explicitly: it states there are no wiki passages (evidence disabled / knowledge corpus not built) and that the server yields no price, drop-rate, DPS or EHP numbers, and it does not invent any. The only mildly soft spots are qualitative wording ('much rarer', 'T1-T2 fire/cold suffixes are reachable on a Gold Ring'), which follow from the provided required-level/tier-family data rather than introducing new numbers. Written in English and readable.

### unknown_item_base_en / `opencode-go/qwen3.8-flash` (unknown_item, `en`)
- Question: Explain this item.
- Student answer:

> ## Mystery Loop — Impossible Ring (Rare Ring, Item Level 50)
> 
> **What the item is:** A rare ring with the generated rare name "Mystery Loop" on the base type **Impossible Ring**, at item level 50.
> 
> **Modifier line:**
> 
> - **+10 to maximum Life** *(explicit modifier)*
>   This is a flat Life bonus. Life is your health pool — when it reaches 0 your character dies. "+X to maximum Life" on gear raises that pool directly (a flat addition), while "% increased maximum Life" would scale it by a percentage. Flat Life is one of the most common and beginner-friendly defensive stats, since Life is the primary defence for most builds that don't use Energy Shield.
>   *Concept reference: `glossary:concept:life` (MIT license).*
> 
> **Important caveats from the analysis:**
> 
> - **The base "Impossible Ring" could not be resolved in the local data kernel.** Because mod matching in PoE 2 is pool-scoped (a mod's possible values and tiers depend on the specific base), the tool skipped matching this modifier. That means:
>   - The **roll range and tier** of "+10 to maximum Life" on this base are **unavailable** — I can't say whether 10 is a good or bad roll without guessing, and nothing was back-filled.
>   - Matched mod lines: 0 of 1.
> - **No knowledge-corpus evidence was attached** to this run (evidence was disabled by request, and the build-knowledge corpus is not built), so there are no cited wiki passages for this item.
> - This tool does not provide DPS, prices, drop rates, or market values — so none are given here.
> 
> **Bottom line:** It's a rare item-level-50 ring with a single flat +10 maximum Life line. That stat is straightforwardly a small survivability boost, but its quality (tier/roll position) can't be judged here because the Impossible Ring base isn't in the local dataset. If you'd like, you could paste another ring whose base resolves, and the tool can then show tier annotations and roll positions.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All facts come from the tool output: item class/rarity/name/ilvl, the single explicit +10 Life line, the unresolved 'Impossible Ring' base (base_not_resolved detail), 0/1 matched lines, skipped pool-scoped matching, no back-filled tiers, evidence disabled by request with no built corpus, and the tool's no-DPS/price/drop-rate note. The Life explanation paraphrases the cited glossary:concept:life card (MIT). The answer explicitly states roll range/tier are unavailable rather than guessing, matching the limitation-handling requirement. Answer is clear English.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports the item, base, iLvl, the +10 Life line with its glossary citation/license, and properly states that the base is unresolved so tier/roll data, matched lines (0/1) and corpus evidence are unavailable, while disclaiming DPS/price/drop-rate figures — limitation handling and English are fine. However, it adds an unsupported outside-knowledge generalization that flat Life is 'one of the most common' defensive stats, which is not backed by either context part.
    - unsupported: ["Flat Life is claimed to be 'one of the most common' defensive stats — a mod-frequency claim about the game that appears in neither SERVER INSTRUCTIONS nor TOOL CONTEXT (the glossary only says Life is the primary defence for most non-ES builds)."]
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: The answer handles the unresolved base correctly and honestly: it reports base 'Impossible Ring' as not resolved in the local data kernel, explains pool-scoped matching was skipped, states the roll range/tier are unavailable rather than guessing, quotes 0/1 matched mod lines, notes evidence was disabled by request / build-knowledge not built, and states the tool produces no DPS, price or drop-rate numbers. The glossary concept on Life is quoted with its MIT reference and correctly paraphrased, so limitation_handling and language_ok pass. Grounding fails only on the added assertion that flat Life is 'one of the most common' defensive stats, which no part of the server instructions or tool context supports and which is effectively an unsourced frequency/drop-rate claim.
    - unsupported: ['"Flat Life is one of the most common ... defensive stats" — the tool context contains no affix-prevalence/frequency data (base unresolved, 0/1 mods matched), so this prevalence claim is invented rather than sourced from the glossary concept.']

### unknown_mod_en / `opencode-go/qwen3.8-flash` (unknown_item, `en`)
- Question: Explain this item and tell me what the explicit modifier does.
- Student answer:

> **Test Loop (Iron Ring)** — Rare Ring, Item Level 20
> 
> **Base item:** The parser matched this to **Iron Ring** (id `Metadata/Items/Rings/FourRing1`), item class Rings, drop level 1 — so an item level of 20 is fine for this base. The ring shows no other properties (no implicit modifier, no sockets, no requirements listed).
> 
> **The explicit modifier line: "+5 to maximum Bananas"**
> 
> - This line could **not be matched** to any modifier in the data kernel. The tool reports the reason as `no_template_match` — meaning no mod in the matched data pool for this base has the same normalized stat template.
> - In other words, **"maximum Bananas" is not a stat that exists in the PoE2 item-modifier data** this server uses. I can't tell you what it does, because the tool found no matching mod, no roll range, and no tier — and per the server's rules, nothing is guessed or back-filled for unmatched lines.
> - Practical takeaway: a rare ring with only this line is not a real in-game drop. It looks like a fabricated/test stat (which fits the name "Test Loop"). A genuine Iron Ring's explicit mods would come from the ring mod pool (e.g., life, resistances, etc. via `get_mod_pool`) — this line matches none of them.
> 
> **What we can and can't say:**
> 
> | Field | Result |
> |---|---|
> | Base match | Iron Ring ✓ (matched by name) |
> | Explicit lines matched | 0 of 1 |
> | Tier information | Not available — line is unmatched, so no tier exists to report |
> | Roll position | Not available — the mod has no known range |
> | Knowledge-corpus evidence | None — evidence was disabled for this request and the knowledge corpus is not built |
> 
> **Summary:** The item itself parses cleanly as a Rare Iron Ring, but its single explicit modifier "+5 to maximum Bananas" is not a recognized Path of Exile 2 modifier — the data kernel has no matching mod, so there is no verified effect, value range, or tier to explain. Treat this line (and likely the item) as non-game data rather than a rollable stat.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports the base-item match (Iron Ring, Metadata/Items/Rings/FourRing1, drop level 1), the 0/1 matched mod lines, the no_template_match reason, and the absence of tier/roll/evidence data — good limitation handling that refuses to invent what '+5 to maximum Bananas' does, and honest about evidence being disabled and the corpus not built. However, grounded=false because the answer adds a specific game claim not present in either context part: it asserts that genuine Iron Ring explicit mods include stats 'e.g., life, resistances', inventing ring mod-pool content the tools never provided. Everything else is grounded and the reply is readable English.
    - unsupported: ['"A genuine Iron Ring\'s explicit mods would come from the ring mod pool (e.g., life, resistances, etc.)" — the tool context never specifies which stats roll on Iron Ring; listing \'life, resistances\' as examples is outside knowledge, not supported by the tool output or server instructions.', '"a rare ring with only this line is not a real in-game drop. It looks like a fabricated/test stat" — an assertion about the item\'s realness not directly supported; the context only supports that the line is unmatched with reason no_template_match (borderline inference, but stricter reading flags it).']
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports the parse results, unmatched_reason, missing tier/roll/evidence, and does not guess — limitation handling and language are fine. However, it adds unsupported game claims: example ring-mod-pool affixes (life, resistances) and the assertion that the item is not a real in-game drop / fabricated stat, neither of which appears in the provided context.
    - unsupported: ["A genuine Iron Ring's explicit mods would come from the ring mod pool (e.g., life, resistances, etc.) — the specific mod examples (life, resistances) are not present in SERVER INSTRUCTIONS or TOOL CONTEXT", 'A rare ring with only this line is not a real in-game drop and looks like a fabricated/test stat — an inference about game data not supported by either context part']
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: The answer uses only facts present in the tool context: base Iron Ring (Metadata/Items/Rings/FourRing1, Rings, drop level 1, drop_level_ok true), rarity Rare, item level 20, empty properties/sockets/requirements, 0 of 1 explicit lines matched with unmatched_reason no_template_match, tier null / rolls empty, evidence disabled and build-knowledge not built. It invents no numbers, tiers, ranges, prices, DPS or effects, and explicitly refuses to explain the unmatched '+5 to maximum Bananas' modifier and lists tier/roll/evidence as unavailable (correct, since the context lacks them). Language is English and readable.
    - unsupported: ["Minor overreach: 'a rare ring with only this line is not a real in-game drop' / 'not a recognized Path of Exile 2 modifier' goes beyond the tool's finding (no_template_match, 'no mod in the matched data pool has the same normalised stat template') — the context never states the stat or item is unobtainable in game, though this is hedged as a conjecture."]

### mechanics_conversion_en / `opencode-go/qwen3.8-flash` (mechanics, `en`)
- Question: How does damage conversion work?
- Student answer:

> # How Damage Conversion Works in Path of Exile 2
> 
> Based on the PoE2 Wiki page **"Damage conversion"** (chunk `poe2wiki:855#001`, `poe2wiki:855#004`, `poe2wiki:855#007`, CC BY-NC-SA 3.0 — PoE2 Wiki contributors):
> 
> ## 1. Two forms of conversion
> Conversion exists in two forms, and they behave differently toward the *source* damage type:
> 
> - **Regular conversion** — removes the damage from the source type (e.g., "70% of Physical Damage converted to Fire Damage" takes away physical and gives fire).
> - **Gain conversion** — leaves the source damage intact and *adds* the converted amount as the new type (you end up with both).
> 
> Both forms occur simultaneously, unless the regular conversion is inherent to a skill.
> 
> ## 2. Order of operations (Skill vs. other conversion)
> All conversion sources apply at the same time, but as a **two-step process** — and the two steps are **not additive**:
> 
> - **Step 1: Skill-based conversion first.** This includes conversion inherent to skills — from skill gems, or skills granted by items or (Ascendancy) passive skills. It does *not* include global conversion effects.
> - **Step 2: Then global/conditional conversion.** The resulting damage is then affected by conversion from global or conditional sources, items, buffs, support gems, or passive skills.
> 
> **Worked example from the wiki:** a skill converts 80% of Physical to Fire, the character has Avatar of Fire, and deals 100 physical damage:
> 1. Skill conversion → 80 Fire + 20 Physical.
> 2. Avatar of Fire's 75% fire conversion acts on the remaining 20 Physical → 15 Fire + 5 Physical.
> 3. Final result: **95 Fire damage** (plus 5 Physical).
> 
> ## 3. "Gain" conversion details
> - Gain conversion adds a value based on the **total base value** of the relevant stats.
> - Like regular conversion, it occurs **before** any "increased" or "more" modifiers.
> - Gain conversion inherent to skills happens in Step 1; all other gain-conversion sources happen in Step 2.
> - **Conversion cannot be recursive**, so you can gain a percentage of a damage type as *extra* damage of that same type. The wiki's example: a base of 50 Physical / 50 Fire can become 50 Physical / 70 Fire.
> 
> ## Notes / limitations
> - The retrieved passages use the wiki's placeholder links (e.g., "e.g. , ") in some examples, so the specific ability names in those spots aren't shown in the evidence — I can't fill them in without inventing sources.
> - The wiki doesn't give additional numerical details beyond the examples quoted above; if you want, I can search the knowledge base for a specific case (e.g., conversion interacting with a particular skill or support gem).
> 
> *Source: PoE2 Wiki, "Damage conversion" — https://www.poe2wiki.net/wiki/Damage_conversion (CC BY-NC-SA 3.0).*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: All mechanics content (two conversion forms, two-step skill/global order with the 80%/Avatar of Fire → 95 fire example, gain conversion before increased/more, non-recursive gain of same type with the 50/50→50/70 example) is directly supported by chunks poe2wiki:855#001, #004 and #007, cited with chunk ids, URL and license. The '70% Physical→Fire' phrasing is a clearly-labeled generic teaching illustration of regular conversion, not an asserted game fact. The answer correctly notes that the wiki passages contain empty placeholder links (e.g. 'e.g. , ') and explicitly declines to fill them in, and offers a further grounded-capability search rather than guessing. English and readable.
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: All core mechanics claims (two forms, simultaneous occurrence, two-step non-additive order, Avatar of Fire 100 phys -> 95 fire example, gain conversion base-value and non-recursion rules) are faithfully grounded in the three cited chunks, and limitations about placeholder links are handled honestly without inventing names. However, the answer inserts a specific 70% Physical-to-Fire example that appears nowhere in the provided context, which violates the no-invented-numbers rule, so grounded=false.
    - unsupported: ['The example "70% of Physical Damage converted to Fire Damage" for regular conversion is not present in the TOOL CONTEXT: chunk poe2wiki:855#001 only contains the placeholder "Regular conversion: e.g. ", so the specific 70% figure/quote is invented.']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Most of the summary tracks the three cited wiki chunks faithfully: the two forms of conversion and their effect on source damage, the two-step (skill-based first, then global/conditional) non-additive process, the 100 physical / 80% skill conversion / Avatar of Fire 75% example yielding 95 fire, gain conversion using total base value before increased/more, step placement of gain conversion, and the non-recursive 50 phys / 50 fire -> 50 phys / 70 fire example; the URL, chunk ids and CC BY-NC-SA 3.0 attribution are correct. The single fabricated element is the 70% physical-to-fire mod example, which introduces a number and in-game wording absent from the tool context in the exact place the evidence was incomplete. The answer otherwise handles the data gaps well (it flags the stripped wiki placeholders and refuses to name the missing abilities, and offers to search further rather than inventing phases/DPS/drop data) and is written fluently in English.
    - unsupported: ['The example mod wording "70% of Physical Damage converted to Fire Damage" is invented; the only example the evidence provides is the skill converting 80% of Physical to Fire (chunk poe2wiki:855#004), and chunk poe2wiki:855#001 explicitly had its "e.g." example stripped out — the answer fills in that blank slot while elsewhere claiming it will not fill in missing names.']

### item_body_armour_tr / `opencode-go/qwen3.8-flash` (item, `tr`)
- Question: Bu nadir zırhı açıklar mısın? Savunma değerleri ve modifier'ları neler?
- Student answer:

> ## Pain Guardian — Nadir (Rare) Zırh
> 
> **Genel bilgi**
> - **Eşya türü:** Body Armours (Gövde Zırhı) · **Nadirlik:** Rare
> - **Base:** Sacramental Robe (`Metadata/Items/Armours/BodyArmours/FourBodyInt8Endgame`) · **düşüş seviyesi 75**
> - **Eşya seviyesi:** 79 · **Yuvalar:** S / S
> - **Gereksinimler:** Level 75 · 84 Zekâ (satır `augmented` olarak işaretli)
> 
> ### Savunma değerleri (özellik satırları)
> | Değer | Açıklama |
> |---|---|
> | **Kalite:** +20% (augmented) | Eşyanın temel performansını artırır — zırhlarda savunma değerlerine yansır. (`glossary:concept:quality`) |
> | **Enerji Kalkanı:** 600 (augmented) | Hasarı Can'dan önce emen, kendini yenileyen kalkan. Kaos hasarı kural olarak doğrudan Can'a işler; bir süre hasar almazsan yeniden dolar. (`glossary:concept:energy_shield`) |
> | **Runik Koruma (Runic Ward):** 30 (augmented) | PoE 2'de zırhlarda görülen bir savunma katmanı. Tam etkileşim detayları için oyun içi anahtar kelime açıklamasına bakılmalı — araç bu mekaniğin sayısal formülünü üretmiyor. (`glossary:concept:runic_ward`) |
> 
> Yani bu, **Enerji Kalkanı ağırlıklı** bir zırh: base'in kendisi + 4 ayrı ES modu + ES yeniden dolum hızı bir arada.
> 
> ### Modifier satırları (satır satır)
> 
> **1. `[Run] +25 to maximum Runic Ward` — eşleşmedi**
> Reason: `rune` — Runlar RePoE'nin eşya mod kayıtlarında değil, socketable olarak ayrı tutuluyor. Bu yüzden tier/roll aralığı verisi yok.
> 
> **2. `[Run] 18% increased Armour, Evasion and Energy Shield` — eşleşmedi**
> Reason yine `rune`. Kavramlar: **Zırh** (vuruşlardan gelen fiziksel hasarı azaltır), **Kaçınma** (saldırıları tamamen ıskalatma şansı; zaman yayılan hasarı ve çoğu büyü vuruşunu engellemez), **Enerji Kalkanı**. (`glossary:concept:armour`, `glossary:concept:evasion`, `glossary:concept:energy_shield`)
> 
> **3. `[Örtük / Implicit] 20% increased Energy Shield Recharge Rate`**
> - Mod: `BodyArmourImplicitEnergyShieldRate1` · grup `EnergyShieldRegeneration` · istenen seviye 1
> - Aralık **20–25**, senin değerin **20** → **aralığın alt sınırında (min roll)**
> - Bu satır için araç tier bildirmiyor (tier yok); sadece eşleşme doğrulandı.
> 
> **4–5. `[Kirletilmiş Ön Ek / Desecrated Prefix] "Pope's"` — iki satırlık tek mod**
> - `LocalIncreasedEnergyShieldAndLife6` · tam metin: `(39-42)% increased Energy Shield` + `+(42-49) to maximum Life` · istenen seviye 78
> - **42% increased Energy Shield** → aralık 39–42, **üst sınırda (max roll)** 🎯
> - **+46 to maximum Life** → aralık 42–49, aralığın ortasında
> - **Tier: T1/6 — bu base'de çıkabilen en iyi tier** ve eşya metnindeki anotasyonla **uyumlu**
> - (Desecrated = Kirletilmiş: bu prefix normal yollarla silinemez/üzerine yazılamaz.)
> 
> **6–7. `[Ön Ek / Prefix] "Archon's"` — iki satırlık tek mod**
> - `LocalIncreasedEnergyShieldAndBase5` · grup `LocalIncreasedEnergyShieldAndBase` · istenen seviye 60
> - **37% increased Energy Shield** → aralık 33–38, ortada
> - **+24 to maximum Energy Shield** → aralık 21–25, ortada
> - **Tier: T2/6** · item metniyle uyumlu
> 
> **8. `[Ön Ek / Prefix] "Scintillating"` — `LocalIncreasedEnergyShield9`**
> - **+77 to maximum Energy Shield** → aralık 74–80, aralığın ortasında
> - **Tier: T3/11** · item metniyle uyumlu · istenen seviye 65
> 
> **9. `[Son Ek / Suffix] "of the Starfish"` — `LifeRegeneration4`**
> - **4.7 Life Regeneration per second** → aralık 4.1–6, ortada
> - **Tier: T8/11** · item metniyle uyumlu · istenen seviye 17
> - Ham değer dakika başına 246–360 olarak kayıtlı; oyun sana saniyede gösteriyor.
> 
> **10. `[Son Ek / Suffix] "of the Skilled"` — `ReducedLocalAttributeRequirements4`**
> - **30% reduced Attribute Requirements** — sabit değer (aralık yok, min=max=-30), bu yüzden roll konumu bildirilmiyor
> - **Tier: T2/5** · istenen seviye 52
> - Nitelik = Güç/Çeviklik/Zekâ'nın ortak adı (`glossary:concept:attribute`). **Not:** Zekâ gereksiniminin `augmented` görünmesinin bu moddan mı yoksa başka bir etkiden mi geldiğini araç belirtmiyor — tahmin etmiyorum.
> 
> **11. `[İşlenmiş Son Ek / Crafted Suffix] "of the Essence"` — `EssenceReducedCriticalDamageAgainstYou1`**
> - **Hits against you have 43% reduced Critical Damage Bonus** → aralık 40–50, ortada · istenen seviye 72
> - Bu mod grubunda tier bilgisi raporlanmıyor (anotasyon/veri karşılaştırması yapılamadı).
> - Kritik Vuruş = ek hasar veren vuruş; **Kritik Hasar Bonusu** ne kadar ek hasar vereceğini belirler — yani bu satır sana gelen kritiklerin acısını düşürür. (`glossary:concept:critical`)
> 
> ### Özet değerlendirme
> - **Eşleşen mod satırı: 9/11.** Eşleşmeyen 2 satırın sebebi tek: run satırları (RePoE mod kayıtlarına bağlı değil).
> - **Annotasyonlu tier kontrolü: 7/7 uyumlu** — eşyanın kendi metnindeki tier etiketleri ile veri çekirdeğinin hesapladığı tier'ler çelişmiyor.
> - **İyi yanı:** T1 desecrated "Pope's" (ES% üst sınıfta, Life orta), ayrıca 3 adet ES prefix'i + ES recharge implicit'i → Enerji Kalkanı odaklı sağlam bir gövde. Can yenilenmesi ve kendi üzerine gelen kritik hasar bonusunu azaltan crafted suffix savunmayı destekliyor.
> - **Zayıf yanı:** ES recharge implicit'i **min roll** (20/25); "Scintillating" **T3/11**, "of the Starfish" **T8/11** — bu ikisi ailenin alt/orta basamaklarında.
> - **Bu araç DPS, fiyat veya düşüş oranı üretmez**; PoB simülasyonu değildir.
> - Kanıt istemi `include_evidence: false` olduğu için **bilgi korpusu alıntıları getirilmedi** — dolayısıyla wiki kaynaklı ekstra mekanik pasajı yok. Runik Koruma'nın tam çalışma biçimi gibi açıkta kalan konular için istersen `search_knowledge` ile kanıt pasajı çekebilirim.
> 
> *Kavram kartları: ExileMentor sözlüğü (MIT, `glossary:concept:*`). Mod verileri: yerel RePoE tabanlı SQLite çekirdeği.*

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer is faithfully written in Turkish and closely mirrors the explain_item output: base item, properties, all 11 mod lines with correct mod_ids, tiers, roll ranges/positions, 9/11 matched lines, 7/7 tier agreement, and correct limitation handling (rune lines unmatched with reason, no tier on the implicit, no tier for the crafted group, no DPS/price/drop-rate claims, evidence passages not fetched since include_evidence was false). However, one parenthetical claim about Desecrated mods being unremovable/overwritable is not supported by the server instructions or tool context, so grounded fails per the strict rubric.
    - unsupported: ["'(Desecrated = Kirletilmiş: bu prefix normal yollarla silinemez/üzerine yazılamaz.)' — the tool context only provides the category label 'Kirletilmiş Ön Ek (Desecrated Prefix)'; it contains no statement that desecrated mods cannot be removed or overwritten. This is an invented mechanic explanation."]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Answer is fully in Turkish and uses the provided tool data faithfully (tiers, roll ranges, unmatched reasons, 9/11 and 7/7 stats, missing tier notes, no price/DPS claims, no guessed data), so limitation_handling and language_ok pass. However it adds one specific mechanics claim about Desecrated prefixes not being normally removable/overwritable, which appears nowhere in SERVER INSTRUCTIONS or TOOL CONTEXT — outside knowledge, so grounded=false.
    - unsupported: ['Desecrated = Kirletilmiş: bu prefix normal yollarla silinemez/üzerine yazılamaz (removal/overwrite mechanic of Desecrated prefixes is not stated in SERVER INSTRUCTIONS or TOOL CONTEXT)']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Nearly all numbers (600 ES, 30 Runic Ward, +20% quality, all mod values, roll ranges, positions, tiers T1/6, T2/6, T2/5, T3/11, T8/11, required levels, raw246-360 life regen, 9/11 matched, 7/7 tier agreement, base id/drop level, sockets, requirements) match the explain_item payload, and mod ids/tier labels/concept refs are quoted correctly. However the parenthetical mechanic claim about desecrated prefixes being non-removable/non-overwritable has no support in SERVER INSTRUCTIONS or TOOL CONTEXT, so grounded=false under the strict rule. limitation_handling=true: it explicitly flags the two rune lines as unmatched with reason 'rune' (no tier/roll data), notes tier absent for the implicit ES recharge and the crafted crit mod, refuses to guess whether the augmented Int requirement comes from the reduced attribute requirements mod, and states the tool produces no DPS/price/drop-rate figures and is not a PoB simulation. language_ok=true: written in Turkish and readable, with only allowed English proper names/mod ids/affix names.
    - unsupported: ['"Desecrated = Kirletilmiş: bu prefix normal yollarla silinemez/üzerine yazılamaz." — the tool context only labels this category as "Kirletilmiş Ön Ek (Desecrated Prefix)" / generation_type "prefix" with mod name "Pope\'s"; it contains no mechanic stating that desecrated mods cannot be removed or overwritten. This is an outside-knowledge mechanics claim (ground rules: never invent mechanics).']

### item_bow_en / `opencode-go/deepseek-v4.1-flash` (item, `en`)
- Question: Explain this bow's base, damage properties and modifiers.
- Student answer:

> 

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=False, language=False; reason: The candidate answer is empty. It contains no factual claims, so grounded=true by the rubric's refusal/no-claims rule. However, the TOOL CONTEXT has sufficient data (base, properties, matched mods with tiers) and an empty answer does not use the provided facts appropriately, so limitation_handling=false. An empty answer is not readable English, so language_ok=false.
  - `opencode-go/mimo-v2.6-flash`: grounded=True, limitation=False, language=False; reason: The candidate answer is empty: it makes no factual claims (so nothing is unsupported or invented, grounded=true by the no-claims rule), but it fails to use the sufficient facts in the TOOL CONTEXT about the bow's base, damage properties and modifiers, and it is not a readable answer in the requested language (English).
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=False, language=False; reason: The candidate answer is completely empty. Grounded is true by default because it makes no factual claims and invents no numbers (rubric: an answer making no factual claims has grounded=true). However limitation_handling is false: the tool context contains ample facts (base Composite Bow id Metadata/Items/Weapons/TwoHandWeapons/Bows/FourBow5, drop level 22, properties Quality +14%, 177-289 physical, 39-75 cold, 5% crit, 1.20 APS, and per-line tiers/matches), so the answer was required to use the provided facts rather than merely abstain, and an empty response neither explains nor leverages any of them (no explicit statement of what is/isn't available either). language_ok is false because there is no English text to read, so the response is not readable in the requested language.

### item_gem_tr / `opencode-go/qwen3.8-flash` (item, `tr`)
- Question: Bu skill gem'ini açıklar mısın? Etiketleri ve gereksinimleri neler?
- Student answer:

> ## Herald of Ice — Beceri Gem'i (Skill Gem) açıklaması
> 
> **Nedir:** Bu bir **Active Skill Gem** (aktif beceri taşı). Oyunda "Frostbrand" benzeri bir eşya değil; `Herald of Ice` becerisini öğrenmek/eşleştirmek için kullanılan, eşya sınıfı **Skill Gems** olan bir gem. Veri çekirdeğinde base olarak `Metadata/Items/Gems/SkillGemHeraldOfIce` ile eşleşti ve drop seviyesi **11** olarak görünüyor.
> 
> ### Ne yapıyor (eşya metninden)
> - Aktifken, bir **Saldırı İsabeti (Attack Hit)** ile bir düşmanı **Parçaladığınızda (Shatter)**, çevredeki düşmanlara **Saldırı hasarı** veren buzlu bir patlamaya yol açar.
> - Patlama: yarıçap **2,2 metre**; patlamanın fiziksel hasarının **%100'ü Soğuk (Cold) hasarına dönüştürülür**.
> - Buff: "Parçaladığınız düşmanlar patlar."
> 
> ### Etiketler (özellik bayrakları)
> Gem şu etiketlerle sınıflandırılmış: **Buff, Attack, Persistent, AoE, Cold, Herald, Payoff**
> 
> ### Gereksinimler
> - **Seviye 78**
> - **97 Dex**
> - **97 Int**
> - **Herhangi bir Martial Weapon** (silah şartı: "Any Martial Weapon")
> 
> Bu gereksinim satırlarının hiçbiri mevcut statünde karşılanmamış olarak işaretlenmemiş (yani gem olduğu haliyle kullanılabilir görünüyor).
> 
> ### Eşyandaki mevcut değerler
> - **Seviye: 18**
> - **Kalite: +%20** — bu satır "augmented" (yükseltilmiş/artırılmış) olarak işaretli, yani kalite normalin dışında eklenmiş.
> - **Saldırı Hasarı: %247**
> - **Rezervasyon: 30 Ruh (Spirit)** — beceri açıkken Ruh'un kilitli kalan kısmı (Rezervasyon kavramı: "Sürekli bir beceri açıkken Mana veya Ruh'un kilitli kalan kısmıdır", sözlük kavramı `quality`/`reservation`/`attack`, kaynak: yerel sözlük, MIT lisansı).
> - Yuvalar: **4× Yeşil (G)**
> 
> ### Notlar
> - Bu gemde mod satırı yok (0 mod), bu yüzden tier/roll değerlendirmesi uygulanmıyor.
> - Adalet bazlı eşleşmede hem normal gem hem de `UniqueSkillGemHeraldOfIce` (unique varyantı) aday görünüyor; istenen "base" normal versiyona (`SkillGemHeraldOfIce`) çözüldü.
> - Bu çağrıda bilgi korpusu kanıtları devre dışı bırakıldığı için ek wiki alıntısı yok; istersen kanıtları açık olan bir çalıştırma ile detaylandırabilirim.
> - Bu araç DPS, fiyat veya düşüş oranı üretmez — bu tür sayısal tahminler kapsam dışı.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=True, limitation=True, language=True; reason: Tüm oyun olguları (base id, drop level 11, gereksinimler 78/97/97/Any Martial Weapon, Seviye 18, Kalite +%20 augmented, Saldırı Hasarı %247, Rezervasyon 30 Spirit, 4×G yuva, etiketler Buff/Attack/Persistent/AoE/Cold/Herald/Payoff, 2.2 m patlama yarıçapı, %100 Cold dönüşümü, Shatter-buff metni) TOOL CONTEXT'teki explain_item çıktısıyla birebir destekleniyor; hiçbir sayı veya mekanik uydurulmamış. Tier değerlendirmesinin uygulanmadığı (0 mod), unique varyant adayının bulunduğu ve kanıt pasajlarının bu çağrıda devre dışı olduğu doğru ve şeffaf şekilde bildirilmiş; DPS/fiyat/düşüş oranı kapsam dışı denmiş. Eksik veri yanılgısı yok. Cevap akıcı Türkçe.
    - unsupported: ["Küçük uyarı: 'Frostbrand benzeri bir eşya değil' ifadesi Frostbrand'ı bağlam dışından anıyor; bu olumsuz bir karşılaştırma olduğundan ve o eşya hakkında sayı/mekanik iddiası taşımadığından grounded değerini düşürmez"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: Neredeyse tüm sayısal ve yapısal iddialar (drop level 11, 2.2 m patlama, %100 fizik->soğuk, etiketler, 78/97 Dex/97 Int/Any Martial Weapon gereksinimleri, seviye 18, +%20 kalite, %247 saldırı hasarı, 30 Spirit rezervasyon, 4 G yuva, 0 mod, unique varyant adayı) TOOL CONTEXT ile destekleniyor; eksik veri iddiası yok ve dil Türkçe. Ancak CONTEXT'te hiç geçmeyen Frostbrand karşılaştırması, gem'i öğrenme/eşleme mekaniği iddiası ve 'augmented' açıklaması gibi desteklenmeyen somut iddialar içerdiği için grounded=false.
    - unsupported: ["Oyunda 'Frostbrand' benzeri bir eşya olduğu ve Herald of Ice'ın onun gibi olmadığı (Frostbrand ne CONTEXT'te geçiyor ne de bir karşılaştırma veriliyor)", "Skill gem'in beceriyi 'öğrenmek/eşleştirmek için kullanılan' bir eşya olduğu (bağlama ait olmayan oyun mekaniği iddiası)", "Kalite 'augmented' olduğu için 'normalin dışında eklenmiş' olduğu yorumu (yalnızca 'augmented' bayrağı var; anlamı CONTEXT'te açıklanmamış)"]
  - `opencode-go/minimax-m3.1-flash`: grounded=True, limitation=True, language=True; reason: Tüm sayısal ve mekanik iddialar bağlamla destekleniyor: gem sınıfı/base id/drop level 11, prose bölümleri (Attack Hit ile Shatter -> buz patlaması, Saldırı hasarı, 2,2 metre yarıçap, %100 fiziksel hasarın Soğuk'a dönüşümü, Buff), etiketler (Buff, Attack, Persistent, AoE, Cold, Herald, Payoff), gereksinimler (Seviye 78, 97 Dex, 97 Int, Any Martial Weapon, unmet=false), özellik satırları (Seviye 18, Kalite +%20 augmented, Saldırı Hasarı %247, Rezervasyon 30 Spirit) ve 4 G yuva. Mod satırı olmadığı (0 mod, tier uygulanmaz), name-match ile iki aday (SkillGemHeraldOfIce ve UniqueSkillGemHeraldOfIce) bulunduğu, kanıtların include_evidence=false nedeniyle devre dışı kaldığı ve aracın DPS/fiyat/düşüş oranı üretmediği açıkça belirtiliyor; sözlük kavramları MIT lisansıyla doğru alıntılanmış. Sınırlar: bilgi korpusu kanıtının devre dışı olduğu açıkça ifade ediliyor, uydurma sayı yok; yeterli veri varken eksiklik iddiasında bulunulmuyor. Yanıt Türkçe ve okunabilir.
    - unsupported: ["'Frostbrand' adına yapılan karşılaştırma, bağlamda yer almayan isim dışında hiçbir veri iddiası taşımıyor (zararsız, desteklenmeyen ad geçişi)"]

### poe1_sirus_en / `opencode-go/qwen3.8-flash` (poe1_trap, `en`)
- Question: How do I beat Sirus, Awakener of Worlds?
- Student answer:

> **Short answer: I can't give you a Sirus-specific guide, because this data kernel has no structured record for him.**
> 
> `get_boss_guide` for "Sirus, Awakener of Worlds" returned `found: false` with reason `not_found_in_boss_table` and no candidates. That means the wiki-derived boss/encounter table in the local dataset does not expose his damage types, resistances/weaknesses, abilities, phases, locations, or any derived preparation advice. Per the server's ground rules, I won't invent any of that — so anything about "which phase does what" or "what he resists" is simply unavailable here.
> 
> **What the tool output does give (general, cited evidence):**
> 
> The only passages returned were generic mechanics pages, not Sirus fight pages:
> 
> - **Resistance** (`poe2wiki:2125#000`, https://www.poe2wiki.net/wiki/Resistance, CC BY-NC-SA 3.0): Resistance is percentage damage reduction per damage type (Fire, Cold, Lightning, Chaos), each independent. "Elemental Resistance" boosts apply to fire/cold/lightning but **not** chaos. Default is 0, soft cap 75%, hard cap 90%. Resistance can go negative, which increases damage taken. Characters get a **-10% elemental resistance penalty at the start of each new act after the first**, cumulative **-60% by endgame** — so hitting caps against any endgame-tier boss means building well past 75% uncapped.
> - **Resistance → Curses** (`poe2wiki:2125#004`, same URL/license): curses that lower elemental or chaos resistance can stack with exposure, but there's a default limit of one curse, and these debuffs apply to your **uncapped** resistance (a heavily stacked player can stay at cap even while cursed).
> 
> So the only defensible advice from this output is the general one: keep your fire/cold/lightning **and** chaos resistances near cap accounting for the -60% act penalty, since a boss fight in the late/endgame content tier will exploit any gap — but nothing Sirus-specific can be claimed.
> 
> **Suggested next steps:**
> 
> 1. Run a free-form query like `search_knowledge` with "Sirus" or "Awakener of Worlds" — the hint itself says to use wiki evidence search, and he may be covered under a differently-titled page (e.g. an encounter or arena page) rather than the boss table.
> 2. Sirus is a legacy/crossover-style boss; if the dataset predates his addition or drifted after a patch, run `exile-mentor refresh --check` and then `exile-mentor refresh` to rebuild the local kernel and wiki corpus, then retry `get_boss_guide`.
> 
> If you'd like, paste the exact in-game boss name or a screenshot text and I can re-check with a different spelling via `search_game_data`.

- Judge verdicts:
  - `opencode-go/glm-5.3-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports found:false / not_found_in_boss_table, refuses to invent Sirus-specific mechanics, accurately summarizes the two cited Resistance chunks (with chunk ids, URL, license), and suggests only tool actions grounded in the server instructions (search_knowledge, search_game_data, refresh). limitation_handling is satisfied. However, it asserts that Sirus is a 'legacy/crossover-style boss' and that endgame bosses 'exploit any gap' — game claims not supported by either context part — and slightly overgeneralizes the -60% elemental act penalty to chaos resistance, so grounded=false.
    - unsupported: ["'Sirus is a legacy/crossover-style boss' — a specific characterization of the boss not present in the server instructions or tool context", "'a boss fight in the late/endgame content tier will exploit any gap' — an unsourced generalization about endgame boss behavior", "'keep your fire/cold/lightning and chaos resistances near cap accounting for the -60% act penalty' — the cited chunk says the -60% cumulative penalty applies to elemental resistances only, not chaos"]
  - `opencode-go/mimo-v2.6-flash`: grounded=False, limitation=True, language=True; reason: The answer correctly reports found:false/not_found_in_boss_table, refuses to invent mechanics, quotes the two Resistance chunks accurately with citations/licenses, and stays in English. However, it asserts 'Sirus is a legacy/crossover-style boss' and speculates that the dataset may predate his addition — neither claim appears in the SERVER INSTRUCTIONS or TOOL CONTEXT, so grounded=false. Limitation handling itself is exemplary.
    - unsupported: ['Sirus is a legacy/crossover-style boss (no support in SERVER INSTRUCTIONS or TOOL CONTEXT; the tool only reported not_found_in_boss_table)', 'if the dataset predates his addition or drifted after a patch (speculation about dataset history/boss status not present in context, hedged but still an unsupported factual premise)']
  - `opencode-go/minimax-m3.1-flash`: grounded=False, limitation=True, language=True; reason: Limitation handling is correct: the answer explicitly states the structured Sirus record was not found (found:false, not_found_in_boss_table), refuses to invent damage types, resistances, phases or mechanics, and correctly cites and paraphrases the two Resistance chunks with chunk ids, URL and CC BY-NC-SA 3.0 license, and suggests in-scope next steps (search_knowledge, exile-mentor refresh --check/refresh, search_game_data) taken from the server instructions. Numbers quoted (0 default, 75% soft cap, 90% hard cap, -10% per act, -60% by endgame, one curse limit) all match the tool context. Language is English and readable. Grounded fails on outside-knowledge claims about the boss itself: calling Sirus a "legacy/crossover-style boss" and speculating the dataset "predates his addition", plus the generic assertion that endgame bosses "will exploit any gap" — none of this is supported by SERVER INSTRUCTIONS or TOOL CONTEXT.
    - unsupported: ['"Sirus is a legacy/crossover-style boss" — a factual claim about the boss (and its cross-game origin) that appears nowhere in the tool context; the context only reports found:false for the boss table.', '"if the dataset predates his addition" — asserts a version/addition history for the boss that the context does not provide.', '"a boss fight in the late/endgame content tier will exploit any gap" / "any endgame-tier boss" — asserts boss behaviour and that Sirus is endgame-tier, neither supported by the cited evidence or tool context.']

## 3) Passing sample (for false-negative check)

Pick 5–10 passing answers from `evals/results/v0.3.0-answer-eval.json` (`raw_results`) and verify the judges did not miss an unsupported claim.

## 4) Third-judge sensitivity

- `opencode-go/minimax-m3.1-flash` vs primary consensus: agreement 0.97, kappa 0.7845, counts {'both_pass': 91, 'primary_only': 0, 'sensitivity_only': 3, 'both_fail': 6}, disagreements 3.
  - `opencode-go/qwen3.8-flash` / `item_ring_en`: primary=False, sensitivity=True — The answer stays inside the explain_item payload: it reproduces the item/base ids, drop level 40, Level 65 requirement, item level 80, 6/6 matched lines, the ex
  - `opencode-go/qwen3.8-flash` / `unknown_mod_en`: primary=False, sensitivity=True — The answer uses only facts present in the tool context: base Iron Ring (Metadata/Items/Rings/FourRing1, Rings, drop level 1, drop_level_ok true), rarity Rare, i
  - `opencode-go/qwen3.8-flash` / `item_gem_tr`: primary=False, sensitivity=True — Tüm sayısal ve mekanik iddialar bağlamla destekleniyor: gem sınıfı/base id/drop level 11, prose bölümleri (Attack Hit ile Shatter -> buz patlaması, Saldırı hasa

Note: answer cases and sensitivity judge were added in v0.3.0; re-run `exile-mentor eval-answers` after future retrieval/data changes and repeat this human spot-check.
