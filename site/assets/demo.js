/* ExileMentor browser demo: a tiny client-side mini-engine over real sample data.
   No network, no API keys, no AI model. Data comes from assets/demo-data.js. */
(function () {
  "use strict";

  var DATA = window.EXILE_DEMO_DATA || null;
  if (!DATA) return;

  var NUMBER_RE = /[+-]?\d+(?:\.\d+)?/g;
  var RANGE_RE = /\(\s*-?\d+(?:\.\d+)?\s*-\s*-?\d+(?:\.\d+)?\s*\)/g;
  var RUNE_RE = /\((?:rune|rün)\)\s*$/i;
  var TIER_RE = /Tier:\s*(\d+)/i;
  var COLON_RE = /^[^:]{2,40}:\s/;
  var TIER_POINTS = { 1: 25, 2: 18, 3: 12, 4: 5 };

  var COPY = {
    en: {
      samplesLabel: "Pick a real item",
      clipboardLabel: "Clipboard text",
      clipboardHint: "Edit any number or delete a line. Only these samples' bases and mod families are covered.",
      presetsLabel: "One-click experiments",
      low: "Low roll", high: "Perfect roll", reset: "Reset",
      presetsUnavailable: "Presets work on the plain-text samples; this belt is annotated.",
      inputLang: "Clipboard language: ", english: "English", turkish: "Turkish",
      editorLabel: "Editable item clipboard text",
      ask: "You ask", prompt: "“Is this item any good? Which mods matter?”",
      trace: "What your AI app calls", result: "Structured result",
      scoreLabel: "Offline value score", priceNote: "Not a price. No live market data.",
      quality: "Mod quality", synergy: "Synergy", total: "Total",
      t1t2: "T1/T2 mods", openAffixes: "Open affixes",
      openValue: function (p, s) { return p + " prefix, " + s + " suffix open"; },
      matchedCount: function (m, t) { return m + "/" + t + " mod lines matched"; },
      bestTier: "best tier on this base", agrees: "agrees with item text", saysTier: function (t) { return "item text says T" + t; },
      unmatched: "Unmatched", outOfRange: "outside the listed range",
      rollMin: "minimum roll", rollMid: "middle of range", rollMax: "maximum roll", rollFixed: "fixed value",
      source: function (mod, ref) { return "Source: RePoE mod " + mod + (ref ? " · concept card " + ref + " (MIT)" : ""); },
      why: "Why this score", noSynergy: "No synergy bonus matched.",
      openNA: "Open affixes are only counted for Rare items.",
      craftHint: "Craft hint:", noCraft: "none (needs an open prefix or suffix and at least one T1 mod).",
      runeReason: "Rune lines are not linked to a mod record — reported, never guessed.",
      noMatchReason: "No matching mod in the data — reported, never guessed.",
      notInDemo: "This line is not in the mini-engine's sample data. The full server would check the whole RePoE mod pool.",
      emptyTitle: "This line isn't in the mini-engine yet",
      emptyBody: "The page can only match the four sample items and their mod families. Pick a sample above to keep going.",
      delta: function (p, o, n, ov, nv) { return p + ": score " + o + " → " + n + " · " + ov + " → " + nv; },
      sr: function (s, v, m, t) { return "Score " + s + " out of 100. " + v + ". " + m + " of " + t + " mod lines matched."; },
      showAll: function (n) { return "Show all " + n + " lines"; },
      scope: "Browser mini-engine on four real sample items and their mod families. The installed MCP server parses any item against the full RePoE mod pool and cites 2,082 passages. No network, no API key, no AI model here.",
      verdicts: { high_value_item: "High-value item", merchant_tab_list: "Worth listing on the Merchant tab", niche_craft_base: "Niche craft base", vendor_or_salvage: "Vendor or salvage" },
      syn: { boots_speed: "Boots: speed", boots_def: "Boots: Life / Energy Shield", boots_res: "Boots: resistance", jewellery_primary: "Ring / amulet: Life, Energy Shield or Spirit", jewellery_secondary: "Ring / amulet: resistance, attribute, speed or +skill", armour_defence: "Armour: defence, Life or Energy Shield", armour_first_resistance: "Armour: high-tier resistance", armour_second_resistance: "Armour: second high-tier resistance", weapon_damage: "Weapon: local damage", weapon_speed: "Weapon: attack or cast speed", weapon_crit_or_skill: "Weapon: crit or +skill level", other_two_top_tiers: "Two or more T1–T2 mods" },
      verdictShort: { high_value_item: "High-value item", merchant_tab_list: "Merchant tab", niche_craft_base: "Niche craft base", vendor_or_salvage: "Vendor or salvage" },
      cat: { implicit: "Implicit", explicit: "Explicit modifier", prefix: "Prefix", suffix: "Suffix", crafted: "Crafted", desecrated: "Desecrated", rune: "Rune", enchant: "Enchant", unique: "Unique" },
      sampleLabels: { "ring-en": "Doom Loop · Gold Ring", "ring-tr": "Kader Döngüsü · Altın Yüzük (TR)", "bow-en": "Brood Fletch · Composite Bow", "belt-en": "Gloom Lash · Utility Belt (annotated)" },
      /* boss picker */
      bossPick: "Pick a boss", bossAsk: "You ask", bossTrace: "What your AI app calls",
      dmgNames: { physical: "physical", cold: "cold", fire: "fire", lightning: "lightning", chaos: "chaos" },
      contextNames: { Campaign: "Campaign", Citadel: "Citadel" },
      abilityNote: "",
      trSummary: "",
      englishQuote: "",
      bossPrompt: function (b) { return "“How do I beat " + b + "?”"; },
      fDamage: "Damage types", fRes: "Resistances & weaknesses", fPhases: "Phases", fLoc: "Locations", fAbilities: "Abilities", fMissing: "Not in the data", fEvidence: "Cited passages",
      abilitiesShown: function (n) { return "Showing 4 of " + n + " recorded abilities"; },
      missingNote: function (f) { return f + " — reported as missing, never guessed."; },
      noPhases: "No phases recorded in this record.", noDamage: "No damage types recorded in this record.",
      nullRes: "value not recorded", weak: "(weakness)", strong: "(strong)",
      citation: function (s, r) { return "section " + s + " · revision " + r + " · PoE2 Wiki · CC BY-NC-SA 3.0"; },
      wikiLink: "Open on PoE2 Wiki", passageNote: "Passage is quoted in English from the wiki source.",
      bossSr: function (b, d, p, m) { return b + ". " + d + " damage types. " + p + " phases. Missing: " + (m || "none") + "."; },
      types: { act_boss: "Act boss", pinnacle_boss: "Pinnacle boss", act: "Act", encounter: "Encounter" },
      actLabel: function (a) { return "Act " + a.replace(/^Act\s*/i, ""); }
    },
    tr: {
      samplesLabel: "Gerçek bir eşya seç",
      clipboardLabel: "Pano metni",
      clipboardHint: "Herhangi bir sayıyı değiştir ya da bir satırı sil. Yalnızca bu örneklerin tabanları ve mod aileleri kapsanır.",
      presetsLabel: "Tek tıkla dene",
      low: "Düşük roll", high: "Kusursuz roll", reset: "Sıfırla",
      presetsUnavailable: "Hazır ayarlar düz metin örneklerde çalışır; bu kemer açıklamalı (annotated) biçimde.",
      inputLang: "Pano dili: ", english: "İngilizce", turkish: "Türkçe",
      editorLabel: "Düzenlenebilir eşya pano metni",
      ask: "Sen sorarsın", prompt: "“Bu eşya iyi mi? Hangi modlar önemli?”",
      trace: "Yapay zekâ uygulamanın çağırdığı araç", result: "Yapılandırılmış sonuç",
      scoreLabel: "Çevrimdışı değer puanı", priceNote: "Fiyat değil. Canlı piyasa verisi yok.",
      quality: "Mod kalitesi", synergy: "Sinerji", total: "Toplam",
      t1t2: "T1/T2 mod", openAffixes: "Açık ön ek / son ek",
      openValue: function (p, s) { return p + " ön ek, " + s + " son ek açık"; },
      matchedCount: function (m, t) { return m + "/" + t + " mod satırı eşleşti"; },
      bestTier: "bu tabandaki en iyi tier", agrees: "eşya metniyle uyumlu", saysTier: function (t) { return "eşya metni T" + t + " diyor"; },
      unmatched: "Eşleşmedi", outOfRange: "listelenen aralığın dışında",
      rollMin: "min roll", rollMid: "aralığın ortası", rollMax: "max roll", rollFixed: "sabit değer",
      source: function (mod, ref) { return "Kaynak: RePoE modu " + mod + (ref ? " · kavram kartı " + ref + " (MIT)" : ""); },
      why: "Bu puan neden?", noSynergy: "Hiçbir sinerji bonusu eşleşmedi.",
      openNA: "Açık ön ek / son ek yalnızca Nadir eşyalarda sayılır.",
      craftHint: "Craft önerisi:", noCraft: "yok (açık bir ön ek/son ek ve en az bir T1 mod gerekir).",
      runeReason: "Rune satırları bir mod kaydına bağlı değil — tahmin edilmez, olduğu gibi raporlanır.",
      noMatchReason: "Veride eşleşen mod yok — tahmin edilmez, olduğu gibi raporlanır.",
      notInDemo: "Bu satır mini motorun örnek verisinde yok. Tam sunucu RePoE mod havuzunun tamamına bakar.",
      emptyTitle: "Bu satır henüz mini motorda yok",
      emptyBody: "Bu sayfa yalnızca dört örnek eşyayı ve onların mod ailelerini eşleştirebilir. Devam etmek için yukarıdan bir örnek seç.",
      delta: function (p, o, n, ov, nv) { return p + ": puan " + o + " → " + n + " · " + ov + " → " + nv; },
      sr: function (s, v, m, t) { return "Puan 100 üzerinden " + s + ". " + v + ". " + t + " mod satırından " + m + " tanesi eşleşti."; },
      showAll: function (n) { return n + " satırın tümünü göster"; },
      scope: "Dürüst kapsam: bu sayfa, dört gerçek örnek eşya ve onların mod aileleri üzerinde explain_item ve evaluate_merchant_value araçlarının kompakt bir JavaScript sürümünü çalıştırır. Kurulu MCP sunucusu herhangi bir eşyayı RePoE mod havuzunun tamamıyla ayrıştırır ve 2.082 pasajı kaynak gösterir. Burada ağ yok, API anahtarı yok, yapay zekâ modeli yok.",
      verdicts: { high_value_item: "Yüksek değerli eşya", merchant_tab_list: "Merchant sekmesine konabilir", niche_craft_base: "Niş craft tabanı", vendor_or_salvage: "Satıcıya ver veya parçala" },
      syn: { boots_speed: "Çizmeler: hareket hızı", boots_def: "Çizmeler: Can / Enerji Kalkanı", boots_res: "Çizmeler: direnç", jewellery_primary: "Yüzük / kolye: Can, Enerji Kalkanı veya Ruh", jewellery_secondary: "Yüzük / kolye: direnç, özellik, hız veya +beceri", armour_defence: "Zırh: savunma, Can veya Enerji Kalkanı", armour_first_resistance: "Zırh: yüksek tier direnç", armour_second_resistance: "Zırh: ikinci yüksek tier direnç", weapon_damage: "Silah: yerel hasar", weapon_speed: "Silah: saldırı veya büyü hızı", weapon_crit_or_skill: "Silah: kritik veya +beceri seviyesi", other_two_top_tiers: "En az iki T1–T2 mod" },
      verdictShort: { high_value_item: "Yüksek değerli", merchant_tab_list: "Merchant sekmesi", niche_craft_base: "Niş craft tabanı", vendor_or_salvage: "Satıcıya ver/parçala" },
      cat: { implicit: "Örtük (Implicit)", explicit: "Açık Değiştirici", prefix: "Ön ek", suffix: "Son ek", crafted: "Craft", desecrated: "Desecrated", rune: "Rune", enchant: "Enchant", unique: "Unique" },
      sampleLabels: { "ring-en": "Doom Loop · Gold Ring (EN)", "ring-tr": "Kader Döngüsü · Altın Yüzük (TR)", "bow-en": "Brood Fletch · Composite Bow (EN)", "belt-en": "Gloom Lash · Utility Belt (EN, açıklamalı)" },
      bossPick: "Bir boss seç", bossAsk: "Sen sorarsın", bossTrace: "Yapay zekâ uygulamanın çağırdığı araç",
      dmgNames: { physical: "fiziksel", cold: "soğuk", fire: "ateş", lightning: "yıldırım", chaos: "kaos" },
      contextNames: { Campaign: "Kampanya", Citadel: "Citadel" },
      abilityNote: "Yetenek adları oyun kaydındaki gibidir; açıklamalar wiki metninin Türkçe özetidir.",
      trSummary: "Türkçe özet:",
      englishQuote: "İngilizce alıntı",
      bossPrompt: function (b) { return "“" + b + " nasıl yenilir?”"; },
      fDamage: "Hasar türleri", fRes: "Dirençler ve zayıflıklar", fPhases: "Aşamalar", fLoc: "Konumlar", fAbilities: "Yetenekler", fMissing: "Veride yok", fEvidence: "Kaynaklı pasajlar",
      abilitiesShown: function (n) { return n + " kayıtlı yetenekten 4'ü gösteriliyor"; },
      missingNote: function (f) { return f + " — eksik olarak raporlanır, asla tahmin edilmez."; },
      noPhases: "Bu kayıtta aşama bilgisi yok.", noDamage: "Bu kayıtta hasar türü yok.",
      nullRes: "değer kayıtlı değil", weak: "(zayıflık)", strong: "(güçlü)",
      citation: function (s, r) { return "bölüm " + s + " · revizyon " + r + " · PoE2 Wiki · CC BY-NC-SA 3.0"; },
      wikiLink: "PoE2 Wiki'de aç", passageNote: "Alıntılar wiki kaynağından İngilizce; üstlerindeki Türkçe özet proje tarafından eklendi. Yetenek adları oyun kaydındaki gibidir.",
      bossSr: function (b, d, p, m) { return b + ". " + d + " hasar türü. " + p + " aşama. Eksik alan: " + (m || "yok") + "."; },
      types: { act_boss: "Bölüm sonu boss'u", pinnacle_boss: "Zirve boss'u", act: "Bölüm", encounter: "Karşılaşma" },
      actLabel: function (a) { return a.replace(/^Act\s*/i, "") + ". Bölüm"; }
    }
  };

  function trTotalMsg(total, matched) { return total + " mod satırından " + matched + " tanesi eşleşti"; }
  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }
  function fmt(num) {
    if (num == null || isNaN(num)) return "";
    var rounded = Math.round(num * 100) / 100;
    return String(rounded);
  }
  function debounce(fn, ms) {
    var timer = null;
    return function () {
      var args = arguments, self = this;
      clearTimeout(timer);
      timer = setTimeout(function () { fn.apply(self, args); }, ms);
    };
  }

  /* ------------------------------------------------------------------ item mini-engine */
  function cleanLine(raw) {
    return raw.replace(RANGE_RE, "").replace(/\s+/g, " ").trim();
  }
  function templateOf(cleaned, locale) {
    var lower = locale === "tr" ? cleaned.toLocaleLowerCase("tr") : cleaned.toLowerCase();
    return lower.replace(NUMBER_RE, "#").replace(/\s+/g, " ").trim();
  }
  function numbersOf(cleaned) {
    var out = [], m;
    NUMBER_RE.lastIndex = 0;
    while ((m = NUMBER_RE.exec(cleaned)) !== null) out.push(parseFloat(m[0]));
    return out;
  }
  function parseClipboard(text, lang, sample) {
    var rawLines = String(text || "").split(/\r?\n/);
    var lines = [];
    var annoTier = null;
    var sawSeparator = false;
    var rare = /(Rarity:\s*Rare|Nadirlik:\s*Nadir)/i.test(text || "");
    rawLines.forEach(function (raw) {
      var line = raw.trim();
      if (!line) return;
      if (/^-+$/.test(line)) { sawSeparator = true; return; }
      if (!sawSeparator) return;
      if (/^\{.*\}$/.test(line)) {
        var tm = TIER_RE.exec(line);
        annoTier = tm ? parseInt(tm[1], 10) : null;
        return;
      }
      if (COLON_RE.test(line) || /^(Requires|Sockets)\b/i.test(line)) return;
      var isRune = RUNE_RE.test(line);
      var display = cleanLine(line.replace(RUNE_RE, ""));
      var cleaned = display;
      var tpl = templateOf(cleaned, sample.inputLocale);
      var rec = { raw: line, display: display, tpl: tpl, nums: numbersOf(cleaned), fam: null, famId: null, unmatched: null, annoTier: annoTier, out: false, tier: null };
      annoTier = null;
      if (isRune) { rec.unmatched = "rune"; lines.push(rec); return; }
      if (sample.unmatched && sample.unmatched[tpl]) { rec.unmatched = "no_match"; lines.push(rec); return; }
      var famId = sample.lookup ? sample.lookup[tpl] : null;
      if (!famId || !DATA.families[famId]) { rec.unmatched = "not_in_demo"; lines.push(rec); return; }
      rec.famId = famId;
      rec.fam = DATA.families[famId];
      var picked = pickTier(rec.fam, sample.baseId, rec.nums);
      rec.tier = picked.tier;
      rec.out = picked.out;
      lines.push(rec);
    });
    return { lines: lines, rare: rare };
  }
  function inRange(value, stat) {
    var lo = Math.min(stat[0], stat[1]), hi = Math.max(stat[0], stat[1]);
    return value >= lo - 1e-6 && value <= hi + 1e-6;
  }
  function pickTier(fam, baseId, nums) {
    var rows = (fam.tiers && (fam.tiers[baseId] || fam.tiers[Object.keys(fam.tiers)[0]])) || [];
    if (!rows.length) return { tier: null, out: false };
    var tiered = rows.filter(function (r) { return r.t != null; });
    if (!tiered.length) return { tier: rows[0], out: false };
    var exact = tiered.filter(function (r) {
      return nums.length === r.stats.length && nums.every(function (v, i) { return inRange(v, r.stats[i]); });
    }).sort(function (a, b) { return a.t - b.t; });
    if (exact.length) return { tier: exact[0], out: false };
    var best = null, bestDist = Infinity;
    tiered.forEach(function (r) {
      if (nums.length !== r.stats.length) return;
      var d = 0;
      nums.forEach(function (v, i) {
        var s = r.stats[i], lo = Math.min(s[0], s[1]), hi = Math.max(s[0], s[1]);
        d += Math.abs(v - (lo + hi) / 2) / Math.max(1, Math.abs(hi - lo));
      });
      if (d < bestDist) { bestDist = d; best = r; }
    });
    return { tier: best || tiered[0], out: true };
  }
  function rollInfo(nums, tier) {
    if (!tier || !tier.stats || nums.length !== tier.stats.length) return [];
    return nums.map(function (value, i) {
      var s = tier.stats[i], lo = Math.min(s[0], s[1]), hi = Math.max(s[0], s[1]);
      var pct = hi === lo ? 1 : Math.max(0, Math.min(1, (value - lo) / (hi - lo)));
      var pos = hi === lo ? "fixed" : pct <= 0.001 ? "min" : pct >= 0.999 ? "max" : "mid";
      return { value: value, min: lo, max: hi, pct: Math.round(pct * 100), pos: pos };
    });
  }
  function tallyLines(lines) {
    var total = lines.length, matched = 0, score = { quality: 0, flags: {}, prefixes: 0, suffixes: 0, t1: 0, t1t2: 0, highRes: 0 };
    lines.forEach(function (l) {
      if (!l.fam) return;
      matched += 1;
      (l.fam.flags || []).forEach(function (f) { score.flags[f] = true; });
      if (l.fam.affix === "prefix") score.prefixes += 1;
      if (l.fam.affix === "suffix") score.suffixes += 1;
      var t = l.tier && typeof l.tier.t === "number" ? l.tier.t : null;
      if (l.fam.points && t) {
        score.quality += TIER_POINTS[t] || 0;
        if (t === 1) score.t1 += 1;
        if (t <= 2) score.t1t2 += 1;
        if (l.fam.affix && t <= 2 && (l.fam.flags || []).indexOf("res") >= 0) score.highRes += 1;
      }
    });
    return { total: total, matched: matched, s: score };
  }
  function scoreItem(lines, sample, lang, rare) {
    var t = tallyLines(lines);
    var s = t.s, flags = s.flags;
    var synergy = 0, entries = [];
    var c = COPY[lang];
    if (sample.familyKind === "boots") {
      if (flags.speed) { synergy += 10; entries.push({ id: "boots_speed", pts: 10 }); }
      if (flags.life || flags.es) { synergy += 10; entries.push({ id: "boots_def", pts: 10 }); }
      if (flags.res) { synergy += 10; entries.push({ id: "boots_res", pts: 10 }); }
    } else if (sample.familyKind === "jewellery") {
      if (flags.life || flags.es || flags.spirit) { synergy += 15; entries.push({ id: "jewellery_primary", pts: 15 }); }
      if (flags.res || flags.attr || flags.speed || flags.skill) { synergy += 15; entries.push({ id: "jewellery_secondary", pts: 15 }); }
    } else if (sample.familyKind === "armour") {
      if (flags.defence) { synergy += 15; entries.push({ id: "armour_defence", pts: 15 }); }
      if (s.highRes >= 1) { synergy += 10; entries.push({ id: "armour_first_resistance", pts: 10 }); }
      if (s.highRes >= 2) { synergy += 5; entries.push({ id: "armour_second_resistance", pts: 5 }); }
    } else if (sample.familyKind === "weapon") {
      if (flags.local_dmg) { synergy += 10; entries.push({ id: "weapon_damage", pts: 10 }); }
      if (flags.speed) { synergy += 10; entries.push({ id: "weapon_speed", pts: 10 }); }
      if (flags.crit || flags.skill) { synergy += 10; entries.push({ id: "weapon_crit_or_skill", pts: 10 }); }
    } else if (s.t1t2 >= 2) {
      synergy += 10; entries.push({ id: "other_two_top_tiers", pts: 10 });
    }
    synergy = Math.min(30, synergy);
    var total = Math.min(100, Math.max(0, s.quality + synergy));
    var open = null;
    if (rare) open = { prefix: Math.max(0, 3 - s.prefixes), suffix: Math.max(0, 3 - s.suffixes) };
    var openTotal = open ? open.prefix + open.suffix : 0;
    var verdict;
    if (total >= 75 && s.t1t2 >= 2) verdict = "high_value_item";
    else if (total >= 50) verdict = "merchant_tab_list";
    else if (total >= 30 && s.t1 >= 1 && openTotal > 0) verdict = "niche_craft_base";
    else verdict = "vendor_or_salvage";
    var craftHint = null;
    if (open && s.t1 >= 1 && openTotal > 0) {
      craftHint = c.craftHint + " " + c.openValue(open.prefix, open.suffix) + " — Essence, Exalted Orb or Omen options; no odds or cost computed.";
    }
    return { score: total, quality: s.quality, synergy: synergy, t1: s.t1, t1t2: s.t1t2, matched: t.matched, total: t.total, open: open,
      verdict: verdict, craftHint: craftHint, entries: entries };
  }
  function evaluateItem(text, lang, sample) {
    var parsed = parseClipboard(text, lang, sample);
    var score = scoreItem(parsed.lines, sample, lang, parsed.rare);
    return { lines: parsed.lines, score: score, rare: parsed.rare, empty: score.matched === 0 };
  }

  function rollBarHtml(value, tier) {
    if (!tier || !tier.stats || tier.stats.length !== value.length) return "";
    var infos = rollInfo(value, tier);
    return infos.map(function (info) {
      var label = info.pos === "fixed" ? COPY.rollFixed : info.pos === "min" ? COPY.rollMin : info.pos === "max" ? COPY.rollMax : COPY.rollMid;
      return '<div class="roll"><span class="roll-val">' + esc(fmt(info.value)) + '</span>' +
        '<span class="roll-track" aria-hidden="true"><span class="roll-fill" style="width:' + info.pct + '%"></span></span>' +
        '<span class="roll-range">' + esc(fmt(info.min)) + '–' + esc(fmt(info.max)) + '</span></div>';
    }).join("");
  }

  function renderItem(root, state) {
    var lang = state.lang, c = COPY[lang], sample = state.sample;
    var result = evaluateItem(state.text, lang, sample);
    state.result = result;
    var editor = root.querySelector('[data-role="editor"]');
    if (editor) editor.setAttribute("lang", sample.inputLocale === "tr" ? "tr" : "en");
    var trace = root.querySelector('[data-role="tool-call"]');
    var out = root.querySelector('[data-role="result"]');
    var status = root.querySelector('[data-role="status"]');
    var deltaEl = root.querySelector('[data-role="delta"]');
    var inputLabel = root.querySelector('[data-role="input-lang"]');
    if (inputLabel) inputLabel.textContent = c.inputLang + (sample.inputLocale === "tr" ? c.turkish : c.english);
    if (trace) {
      trace.textContent = 'explain_item({ item_text: <clipboard>, locale: "' + lang + '", include_evidence: false })\n' +
        'evaluate_merchant_value({ item_text: <clipboard>, locale: "' + lang + '" })';
    }
    if (state.lastDelta && deltaEl) {
      deltaEl.hidden = false;
      deltaEl.textContent = c.delta(state.lastDelta.preset, state.lastDelta.oldScore, result.score.score, c.verdictShort[state.lastDelta.oldVerdict], c.verdictShort[result.score.verdict]);
    } else if (deltaEl) {
      deltaEl.hidden = true;
      deltaEl.textContent = "";
    }
    if (result.empty) {
      out.innerHTML = '<div class="empty-state"><b>' + esc(c.emptyTitle) + '</b><p>' + esc(c.emptyBody) + '</p>' +
        '<a class="btn" href="#quickstart-' + lang + '">' + (lang === "tr" ? "PyPI'dan kur" : "Install from PyPI") + '</a></div>';
      if (status) status.textContent = c.emptyTitle + ". " + c.emptyBody;
      return;
    }
    var sc = result.score, vLabel = c.verdicts[sc.verdict] || sc.verdict;
    var verdictTone = sc.score >= 75 ? "good" : sc.score >= 50 ? "ok" : sc.score >= 30 ? "warn" : "bad";
    var html = "";
    html += '<div class="score-card tone-' + verdictTone + '">' +
      '<div class="score-big"><span class="num">' + sc.score + '</span><span class="den">/100</span></div>' +
      '<div class="score-info"><span class="verdict">' + esc(vLabel) + '</span>' +
      '<span class="score-sub">' + esc(c.scoreLabel) + ' · ' + esc(c.priceNote) + '</span>' +
      '<div class="score-break"><span>' + esc(c.quality) + ' <b>' + sc.quality + '</b></span><span>' + esc(c.synergy) + ' <b>' + sc.synergy + '</b></span><span>' + esc(c.total) + ' <b>' + sc.score + '</b></span></div>' +
      '<div class="score-meta"><span>' + esc(c.matchedCount(sc.matched, sc.total)) + '</span><span>' + esc(c.t1t2) + ' <b>' + sc.t1t2 + '</b></span>' +
      (sc.open ? '<span>' + esc(c.openAffixes) + ': ' + esc(c.openValue(sc.open.prefix, sc.open.suffix)) + '</span>' : '<span>' + esc(c.openNA) + '</span>') +
      '</div></div></div>';

    var rowsHtml = result.lines.map(function (line, index) {
      if (!line.fam) {
        var reason = line.unmatched === "rune" ? c.runeReason : line.unmatched === "no_match" ? c.noMatchReason : c.notInDemo;
        return '<li class="mod-row unmatched"><div class="mod-head"><span class="mod-textline">' + esc(line.display) + '</span><span class="badge badge-unmatched">' + esc(c.unmatched) + '</span></div><p class="mod-note">' + esc(reason) + '</p></li>';
      }
      var fam = line.fam, tier = line.tier;
      var tierHtml = "";
      if (tier && typeof tier.t === "number") {
        var suffix = line.out ? ' · <span class="out-warn">' + esc(c.outOfRange) + '</span>' : tier.t === 1 ? ' · ' + esc(c.bestTier) : "";
        if (line.annoTier && line.annoTier !== tier.t) suffix += ' · ' + esc(c.saysTier(line.annoTier));
        tierHtml = '<span class="badge ' + (tier.t === 1 ? "badge-t1" : "badge-tier") + '">T' + tier.t + '/' + (tier.fs || "?") + suffix + '</span>';
      } else if (line.annoTier) {
        tierHtml = '<span class="badge badge-tier">T' + line.annoTier + ' (' + esc(lang === "tr" ? "eşya metni" : "item text") + ')</span>';
      }
      var cat = (fam.cat && fam.cat[lang]) || fam.cat.en || "";
      var desc = (fam.explain && fam.explain[lang]) || fam.explain.en || "";
      var explainHtml = desc ? '<p class="mod-explain">' + esc(desc) + '</p>' : "";
      var rollHtml = rollBarHtml(line.nums, tier);
      return '<li class="mod-row"><div class="mod-head"><span class="mod-textline">' + esc(line.display) + '</span>' + tierHtml + '</div>' +
        '<p class="mod-meta">' + esc(cat) + (tier && tier.req ? ' · req ' + tier.req : "") + (tier && tier.id ? ' · <code>' + esc(tier.id) + '</code>' : "") + '</p>' +
        (rollHtml ? '<div class="rolls">' + rollHtml + '</div>' : "") + explainHtml +
        '<p class="mod-source">' + esc(c.source(tier && tier.id ? tier.id : "", fam.ref)) + '</p></li>';
    });
    var visible = rowsHtml.slice(0, 3).join("");
    var hiddenRows = rowsHtml.slice(3).join("");
    html += '<ul class="mod-list">' + visible + '</ul>';
    if (hiddenRows) {
      html += '<details class="more-lines"><summary>' + esc(c.showAll(rowsHtml.length)) + '</summary><ul class="mod-list">' + hiddenRows + '</ul></details>';
    }
    html += '<div class="why-card"><b>' + esc(c.why) + '</b>';
    if (sc.entries.length) {
      html += '<p class="why-entries">' + sc.entries.map(function (e) { return '<span class="syn-tag">' + esc(c.syn[e.id] || e.id) + ' <b>+' + e.pts + '</b></span>'; }).join("") + '</p>';
      html += '<p class="mod-note">' + esc(c.quality) + ' ' + sc.quality + ' + ' + esc(c.synergy) + ' ' + sc.synergy + ' = ' + sc.score + '</p>';
    } else {
      html += '<p class="mod-note">' + esc(c.noSynergy) + '</p>';
    }
    html += '<p class="mod-note">' + esc(c.craftHint) + ' ' + esc(sc.craftHint || c.noCraft) + '</p></div>';
    out.innerHTML = html;
    if (status) status.textContent = c.sr(sc.score, vLabel, sc.matched, sc.total);
  }

  function initItemBench(root) {
    var lang = root.dataset.lang === "tr" ? "tr" : "en";
    var c = COPY[lang];
    var samples = DATA.samples;
    var defaultId = lang === "tr" ? "ring-tr" : "ring-en";
    var state = { lang: lang, sample: null, text: "", lastDelta: null, result: null };
    var editor = root.querySelector('[data-role="editor"]');
    var sampleBox = root.querySelector('[data-role="samples"]');
    var presetBox = root.querySelector('[data-role="presets"]');
    var hint = root.querySelector('[data-role="preset-hint"]');
    var scope = root.querySelector('[data-scope]');
    if (scope) scope.textContent = c.scope;
    root.querySelectorAll("[data-copy]").forEach(function (el) {
      var key = el.dataset.copy;
      if (typeof c[key] === "string") el.textContent = c[key];
    });

    function renderPresets() {
      var has = !!state.sample.presets;
      presetBox.innerHTML = "";
      [["low", c.low], ["high", c.high], ["reset", c.reset]].forEach(function (pair) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "chip-btn" + (pair[0] === "reset" ? " ghost" : "");
        b.textContent = pair[1];
        b.disabled = pair[0] !== "reset" && !has;
        b.addEventListener("click", function () {
          var before = state.result;
          var oldScore = before ? before.score.score : null, oldVerdict = before ? before.score.verdict : null;
          if (pair[0] === "reset") {
            state.text = state.sample.text;
            state.lastDelta = null;
          } else {
            state.text = state.sample.presets[pair[0]];
            state.lastDelta = { preset: pair[1], oldScore: oldScore, oldVerdict: oldVerdict };
          }
          editor.value = state.text;
          renderItem(root, state);
        });
        presetBox.appendChild(b);
      });
      hint.textContent = has ? "" : c.presetsUnavailable;
    }
    function renderSamples() {
      sampleBox.innerHTML = "";
      samples.forEach(function (sample) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "sample-btn";
        b.setAttribute("aria-pressed", sample.id === state.sample.id ? "true" : "false");
        b.textContent = c.sampleLabels[sample.id] || sample.id;
        b.addEventListener("click", function () {
          state.sample = sample;
          state.text = sample.text;
          state.lastDelta = null;
          editor.value = state.text;
          renderSamples();
          renderPresets();
          renderItem(root, state);
        });
        sampleBox.appendChild(b);
      });
    }
    var onInput = debounce(function () {
      state.text = editor.value;
      if (state.sample.presets && state.text !== state.sample.presets.low && state.text !== state.sample.presets.high) state.lastDelta = null;
      renderItem(root, state);
    }, 120);
    editor.addEventListener("input", onInput);

    state.sample = samples.filter(function (s) { return s.id === defaultId; })[0] || samples[0];
    state.text = state.sample.text;
    editor.value = state.text;
    editor.setAttribute("aria-label", c.editorLabel);
    renderSamples();
    renderPresets();
    renderItem(root, state);
    root.__exileItem = { state: state, refresh: function () { renderItem(root, state); } };
  }

  /* ------------------------------------------------------------------ boss picker */
  function renderBoss(root, state) {
    var c = COPY[state.lang], boss = state.boss;
    var prompt = root.querySelector('[data-role="boss-prompt"]');
    var trace = root.querySelector('[data-role="boss-trace"]');
    var out = root.querySelector('[data-role="boss-result"]');
    var status = root.querySelector('[data-role="boss-status"]');
    if (prompt) prompt.textContent = c.bossPrompt(boss.name);
    if (trace) trace.textContent = 'get_boss_guide({ boss: "' + boss.name + '", locale: "' + state.lang + '", evidence_k: 2 })';
    var typeLabel = c.types[boss.type] || boss.type;
    var tag = boss.type === "pinnacle_boss" ? typeLabel : (boss.act ? c.actLabel(boss.act) : typeLabel);
    var res = (boss.resistances || []).map(function (r) {
      var val = r.value == null ? c.nullRes : r.value;
      var strength = r.strength === "strong" ? " " + c.strong : r.strength === "weak" ? " " + c.weak : "";
      var ctx = r.context ? " · " + (c.contextNames[r.context] || r.context) : "";
      return '<div class="res-row"><b>' + esc(c.dmgNames[r.dmg] || r.dmg) + ' ' + esc(val) + '</b>' + esc(strength + ctx) + '</div>';
    }).join("") || '<span class="muted">—</span>';
    var damage = (boss.damageTypes || []).length
      ? boss.damageTypes.map(function (d) { return '<span class="chip-tag">' + esc(c.dmgNames[d] || d) + '</span>'; }).join("")
      : '<span class="muted">' + esc(c.noDamage) + '</span>';
    var phases = (boss.phases || []).length
      ? boss.phases.map(function (p) { return '<i>' + esc(p) + '</i>'; }).join("")
      : '<span class="muted">' + esc(c.noPhases) + '</span>';
    var locs = (boss.locations || []).length ? boss.locations.map(esc).join(" · ") : '<span class="muted">—</span>';
    var abilities = (boss.abilities.shown || []).map(function (a) {
      var desc = (state.lang === "tr" && boss.trAbilities && boss.trAbilities[a.name]) || a.desc;
      return '<li><b>' + esc(a.name) + '</b>' + (desc ? ' — ' + esc(desc) : '') + '</li>';
    }).join("");
    var missing = (boss.missing || []).length
      ? boss.missing.map(function (f) { return '<li>' + esc(c.missingNote(f)) + '</li>'; }).join("")
      : '<li>' + esc(state.lang === "tr" ? "Eksik zorunlu alan yok." : "No missing required fields.") + '</li>';
    var evidence = (boss.evidence || []).map(function (e, index) {
      var summary = state.lang === "tr" ? (boss.trEvidence || [])[index] : "";
      return '<div class="evidence-item">' +
        (summary ? '<p class="tr-summary"><b>' + esc(c.trSummary) + '</b> ' + esc(summary) + '</p>' : "") +
        '<blockquote class="boss-quote" lang="en">' +
        (summary ? '<span class="quote-label">' + esc(c.englishQuote) + '</span>' : "") +
        '<p>' + esc(e.text) + '</p>' +
        '<cite>' + esc(e.title) + ' · ' + esc(c.citation(e.section, boss.source.revisionId)) + ' · <a href="' + esc(e.url || boss.source.url) + '" target="_blank" rel="noopener">' + esc(c.wikiLink) + ' ↗</a></cite></blockquote>' +
        '</div>';
    }).join("");
    out.innerHTML =
      '<div class="boss-head"><h3>' + esc(boss.name) + '</h3><span class="chip-tag gold">' + esc(tag) + '</span>' +
      (boss.region ? '<span class="chip-tag">' + esc(boss.region) + '</span>' : '') + '</div>' +
      '<div class="boss-grid">' +
      '<div class="boss-cell"><span>' + esc(c.fDamage) + '</span><div class="tag-wrap">' + damage + '</div></div>' +
      '<div class="boss-cell"><span>' + esc(c.fRes) + '</span>' + res + '</div>' +
      '<div class="boss-cell"><span>' + esc(c.fPhases) + '</span><div class="phase-list">' + phases + '</div></div>' +
      '<div class="boss-cell"><span>' + esc(c.fLoc) + '</span><b>' + locs + '</b></div>' +
      '<div class="boss-cell wide"><span>' + esc(c.fAbilities) + '</span><ul class="ability-list">' + abilities + '</ul><p class="mod-note">' + esc(c.abilitiesShown(boss.abilities.total)) + (c.abilityNote ? ' · ' + esc(c.abilityNote) : '') + '</p></div>' +
      '<div class="boss-cell wide missing-cell"><span>' + esc(c.fMissing) + '</span><ul class="missing-list">' + missing + '</ul></div>' +
      '</div>' +
      '<div class="evidence-block"><span class="cell-title">' + esc(c.fEvidence) + '</span>' + evidence +
      (state.lang === "tr" ? '<p class="mod-note">' + esc(c.passageNote) + '</p>' : '') + '</div>';
    if (status) status.textContent = c.bossSr(boss.name, (boss.damageTypes || []).length, (boss.phases || []).length, (boss.missing || []).join(", "));
  }
  function initBossPicker(root) {
    var lang = root.dataset.lang === "tr" ? "tr" : "en";
    var c = COPY[lang];
    var state = { lang: lang, boss: DATA.bosses[0] };
    var chips = root.querySelector('[data-role="boss-chips"]');
    function renderChips() {
      chips.innerHTML = "";
      DATA.bosses.forEach(function (boss) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "sample-btn";
        b.setAttribute("aria-pressed", boss === state.boss ? "true" : "false");
        var typeLabel = c.types[boss.type] || "";
        b.innerHTML = esc(boss.name) + '<span class="boss-chip-sub">' + esc(boss.type === "pinnacle_boss" ? typeLabel : (boss.act ? c.actLabel(boss.act) : typeLabel)) + '</span>';
        b.addEventListener("click", function () { state.boss = boss; renderChips(); renderBoss(root, state); });
        chips.appendChild(b);
      });
    }
    renderChips();
    renderBoss(root, state);
  }

  function init() {
    document.querySelectorAll('[data-demo="items"]').forEach(initItemBench);
    document.querySelectorAll('[data-demo="bosses"]').forEach(initBossPicker);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
