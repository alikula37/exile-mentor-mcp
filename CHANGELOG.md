# Changelog

All notable changes to ExileMentor MCP are documented here. Versioning follows
[Semantic Versioning](https://semver.org/).

## Unreleased

- **Landing page copy audit: browser demo vs MCP server (2026-12-23)**:
  hero CTA is now `Open the browser demo` / `Tarayıcı demosunu aç`, the Try hub
  is `Try the browser demo` / `Tarayıcı demosunu dene` (kicker `Browser demo ·
  no install` / `Tarayıcı demosu · kurulum yok`), and its old claim that all 13
  MCP tools run in the page was removed. A visible `Not the MCP server.` /
  `MCP sunucusu değil.` note inside the opened hub explains the 4-sample-item /
  6-boss-record JavaScript copy and points to `pipx install` + `exile-mentor
  setup`; the tools panel is now `The 13 MCP tools (installed server)` / `13
  MCP aracı (kurulu sunucu)` and the catalogue chip says `13-tool catalogue` /
  `13 araç kataloğu`. Added `Glama ↗` beside GitHub in both hero CTA rows.
  RAG diagram and scoreboard are labelled as the installed retrieval stack, the
  RAG footnote repeats that the in-page demo is a separate JS copy, and the
  score panel sub says `scored once per setup`. How-it-works step 1 now includes
  `exile-mentor setup`; hero badges/eyebrow and Turkish strings clarify offline
  applies to the basic install after setup; meta description says the server
  returns source-cited facts and passages. `demo.js` scope notes updated from
  stale 1,923 passages / 18,697 mods to the 2,082-passage corpus and the full
  RePoE mod pool. New FAQ `Is the browser demo the MCP server?` / `Tarayıcıdaki
  demo MCP sunucusu mu?` (JSON-LD now 7 Q&As); footer disclaimer updated;
  README (EN/TR) and `docs/sharing.md` LinkedIn posts (TR + EN) rewritten.
- **English default on the landing page (2026-12-23)**: opening
  `/exile-mentor-mcp/` now always starts in English — browser-language detection
  and the stored `exilementor.lang` override were removed. Turkish stays one
  click away via the `Türkçe` switch; `?lang=tr` and `-tr` try-hub deep links
  still open Turkish directly. `tests/test_site_sharing.py` guards the default.
- **GitHub Pages sharing + design polish (2026-12-23)**:
  - Social preview card 1200×630 (`site/assets/og-card.png` for `og:image` /
    `twitter:image`; same card copied to `assets/social-preview.png` for the
    GitHub social preview), rendered from `tools/social_card.html` by
    `tools/build_social_card.py`; complete Open Graph / Twitter meta with image
    dimensions and alt text, canonical + `hreflang` (English page and `?lang=tr`),
    and `WebSite` / `SoftwareApplication` / `FAQPage` JSON-LD. Title, description,
    canonical, OG locale and share links switch with the language toggle.
  - Landing page polish: scroll progress bar, scrollspy nav highlight, `v0.6.0`
    pill, hero install-command copy pill, trust badges, diamond section dividers,
    numbered step medallions, hover/focus states, mobile nav strip, back-to-top
    button and a redesigned footer with share buttons (copy link, X, LinkedIn,
    Reddit, native share when available). Fixed the horizontal padding of the
    hero, content sections and footer on narrow screens (shorthand `padding` on
    `.hero` / `section.block` used to zero the `.wrap` side padding).
  - README (EN/TR) Share section, `docs/sharing.md` share kit with prefilled
    links and copy-paste posts, and `tests/test_site_sharing.py`.
  - **Original atmosphere motifs (no game assets)**: `site/assets/motifs/`
    (astrolabe/atlas hero linework, invented wayfinder sigil watermark, gem-socket
    step medallions, round-bottom proof flask on the data-pack card, waypoint
    corners, grain tile) rendered from `tools/build_motifs.py`. Hero atlas sits
    behind the copy/bench seam; sigils watermark section heads and footer; "How it
    works" steps use 42px amber/azure/jade sockets with visible `Step N`/`Adım N`
    kickers; the social card was rebuilt from the same kit. No GGG logos, icons,
    screenshots, textures or fonts are used; disclaimer updated in EN/TR and
    `NOTICE.md`.
  - **Install section RAG showcase**: the collapsed `[rag]` fold is gone. Install
    is now three always-open bands in both languages: a horizontal Quick start
    strip → a gold-framed **Hybrid search · [rag]** band (plain-language
    pipeline summary, score tiles 85.4% Holdout2 / 94.5% Gold / 77.1%
    keyword-only baseline, the original `rag-pipeline.svg` flow with HTML stage
    labels and a stacked mobile timeline, the three `[rag]` commands, a Models &
    licences ledger, and links to the tools panel/scoreboard) → the data-pack
    card as a full-width band below with its flask/corner motifs and two-column
    bullet flow. Quick-start `ui` comment shortened (local URL is in the note
    beside it); mobile hides the quick-start comments; `.install-grid` replaced
    by `.install-stack`; `tests/test_site_sharing.py` asserts the showcase is
    always open and the diagram is wired in.
  - **Hero + single collapsed "Try / Dene" hub + original icon set**: the tagline
    is now the full-width H1 at the top of the hero (product lockup + eyebrow above,
    lead/CTAs/install pill/badges left, 85.4% score card + points right, atlas
    compass top-right). The item bench, boss picker and all 13 MCP tools moved out
    of the first screen into one collapsed gold-bordered `<details>` hub after
    "How it works" (`#try-en` / `#try-tr`); opening it reveals a jump strip and
    three nested panels (Item bench open by default, Boss picker, All 13 MCP
    tools). Hero CTA/nav open the hub, deep links `#try-boss-*`/`#try-tools-*` open
    the matching panel, and language toggle rewrites `#…-en` ↔ `#…-tr`; `[data-focus-demo]`
    was replaced by `openTry`/`revealTry`/`syncTryHash`. 14 original icons in
    `site/assets/icons/` (no GGG artwork) mark the three hub panels, six tool
    groups, both score panels, the quick-start code header, "Other checks"/"Score
    history" folds and the FAQ kicker; the closed hub keeps the flask medallion.
    Mobile 390px overflow in `.install-grid` fixed; `tests/test_site_sharing.py`
    covers the icon set and hub structure.

## 0.6.0 - 2026-12-23

Highest-scoring combination shipped as the defaults: **Snowflake Arctic Embed v2.0**
(768-number vectors, Apache-2.0) + **Jina Reranker v2** (CC BY-NC 4.0, non-commercial;
this is a non-commercial community project) + the v1c corpus (wiki wikitables converted
to Markdown for dense retrieval, table rows excluded from FTS5) + version/year
self-query filter + source-conflict prompt rule. On the refreshed 2026-12-22 snapshot
(274 documents / 2,082 passages / 141 boss records), Holdout2 48 queries: lexical
Hit@5 0.7708 / nDCG 0.5607, Arctic RRF 0.8125 / 0.6257, Arctic + GTE 0.8542 / 0.6632,
**Arctic + Jina v2 0.8542 / MRR 0.6562 / nDCG 0.6816** (best); Gold 201: lexical
0.8905 / 0.8417, Arctic RRF 0.9353 / 0.8712, Arctic + GTE 0.9453 / 0.8802,
**Arctic + Jina v2 0.9453 / MRR 0.8847 / nDCG 0.8801**. Commercial deployments should
switch the re-ranker to Apache-2.0 GTE/BGE via `EXILE_MENTOR_RERANKER_MODEL`.

- **Setup/doctor hybrid flow**: `exile-mentor setup --with-embeddings` now verifies the
  optional `[rag]` modules first (fail-fast with the install hint), reuses an existing
  hybrid corpus with a matching embedding model, and otherwise keeps
  `exile_mentor.sqlite` while rebuilding `knowledge.sqlite` + vectors
  (`source="knowledge_rebuild"`). Fresh setup reuses the verified lexical-only data pack
  for the game kernel and then rebuilds the knowledge corpus with embeddings from the
  bundled snapshot; the embedding model is preloaded before replacing an existing KB so
  a failed download leaves a working index intact. A non-hybrid result is now an error
  (CLI exit code 1) instead of a silent lexical-only success. `doctor` reports `rag_extra`
  as `info` (missing extra + install/setup hint) or `warn` (extra installed but corpus
  lexical-only + rebuild command).
- **README badges and Turkish README**: `README.md` now has a language switch
  (English / Türkçe), PyPI/Python/CI/licence/Glama badges and a short
  "what CC BY-NC 4.0 means" note for the optional Jina Reranker v2. Added
  `README.tr.md` as the Turkish README.
- **Jina Reranker v2 benchmark**: E5-small + Jina v2 and the no-reranker hybrid
  RRF baseline were measured on the current 1,923-chunk offline build (2026-12-22).
  Holdout2 (48 queries) Hit@5 / MRR / nDCG: RRF `0.7500 / 0.5340 / 0.5665`,
  E5-small + Jina v2 `0.7708 / 0.6285 / 0.6465`. Gold Retrieval (201 queries):
  RRF `0.9204 / 0.8633 / 0.8541`, E5-small + Jina v2 `0.9403 / 0.8799 / 0.8760`.
  Jina v2 reranked the top 25 RRF candidates per query (sampled queries report
  `reranker_used=true`).
  Result JSONs added under `evals/results/v0.5.0-e5-{jina,rrf}-{holdout2,gold}.json`;
  README, `README.tr.md` and `docs/evaluation.md` tables now include both rows.
  Jina Reranker v2 is CC BY-NC 4.0 and became the default in this release.
- **Evaluation-first README rewrite**: `README.md` and `README.tr.md` now lead with
  the v0.5.0 scorecard, a step-by-step score progression table (v0.4.1 baseline →
  v0.4.2 phase 2 → v0.5.0 model/reranker rows), the five-step evaluation workflow,
  the full retrieval tables, a compact 13-tool table, model/licence table and
  shortened limits. Long prose/roadmap sections were removed.
- **GitHub Pages bilingual landing page**: `site/index.html` (static, self-contained)
  with a real one-click English / Türkçe switch (JS toggles both panels, persists
  choice, auto-detects browser language, supports `?lang=tr`), an in-browser demo
  rendered from real tool output (item analysis for Doom Loop / Kader Döngüsü, Count
  Geonor boss guide) and a replay of measured Holdout2 search results, interactive
  Hit@5 / MRR / nDCG score bars, the step-by-step progression timeline, the
  evaluation workflow, "how it works" pipeline, copy-to-clipboard quick start, an
  end-user FAQ and a Glama section with the live quality badge (tool definitions A,
  13 tools, maintenance B) plus the "Try in Browser" temporary demo explanation.
  Deployed by `.github/workflows/pages.yml` (Pages source set to
  **GitHub Actions**). READMEs link to the live page, add a "Try it in your browser"
  section and a "What can I ask?" table; `pyproject.toml` lists the Website URL.
- **RAG ablation: wiki tables, version self-query, conflict prompt** (2026-12-22):
  - (a) `clean_wikitext` converts data wikitables to Markdown (layout/map tables
    dropped, max 40 rows; corpus 1,935 → 2,082 chunks) and `fts_chunk_text` excludes
    Markdown table rows from the FTS5 text while dense embeddings keep them (v1c).
    Holdout2 hybrid Hit@5 0.7500 → 0.7917 (+4.17 pp), nDCG 0.5726 → 0.6025;
    Gold hybrid nDCG 0.8423 → 0.8556; Holdout2 lexical +2.08 pp Hit@5 / +0.0099
    nDCG, Gold lexical −0.50 pp / −0.0035 (within one question). Raw v1 (tables in
    FTS too) hurt lexical (−2.08 pp Holdout2) and a 20-row cap (v1b) lost the
    Holdout2 hybrid gain, so v1c is kept; `[rag]`-only gating was not needed.
  - (b) version/year self-query filter (`extract_version_query_terms`,
    `version_page_allowed`): explicit `1.0.0` no longer returns `1.0.0c` chunks;
    neutral on Holdout2/Gold (no version/year queries there).
  - (c) conflict-resolution rule in MCP `INSTRUCTIONS` and `mechanic-tutor` /
    `boss-coach` prompts: prefer newest game version/revision source and never blend
    contradictory values; retrieval delta 0, answer-level re-run not possible here.
    Report: `docs/experiments/2026-12-22-tables-selfquery-prompt-ablation.md`;
    4 new tests (238 total in v0.6.0).
- **Turkish boss-picker demo**: in the TR panel damage types, resistances and contexts
  are localised (physical → fiziksel, cold → soğuk, Campaign → Kampanya), ability
  descriptions show a Turkish summary under the original English skill name, and
  each cited wiki passage gets a Turkish summary above the original English quote
  (labelled "Türkçe özet" / "İngilizce alıntı" with the source note). `demo-data.js`
  grows to ~46.5 KB (still under the 48 KB guard).
- **Data-update warning + online-pack check**: `download_data_pack` now writes a small
  `data_pack.json` marker (version/asset/sha256). On an existing install,
  `exile-mentor setup` compares that marker with the latest published data pack
  (best-effort; offline setups still work) and reports a newer pack with
  `exile-mentor setup --force` as the update command; the CLI prints a warning line.
  Site/README copy now avoids "one download, then no internet": queries run offline,
  but the pack is a snapshot tied to a game version — the **daily GitHub Action**
  (`data-refresh`) checks RePoE/poe2db/wiki, refreshes stale layers and opens an
  auto-merging PR; `refresh --check`, `doctor`, `get_data_status` and `setup` warn
  when local data falls behind. New FAQ entry covers game updates. Also simplified
  the headline-score card copy and replaced Turkish "patron" with "boss" across the
  site and README. 233 tests.
- **GitHub Pages redesign — shorter, interactive, player-first**: the landing page is
  rebuilt around a compact two-column hero (copy + ONE headline score: Holdout2
  Hit@5 85.4%, 41/48, with config attribution) and a real **Item Bench** demo: four
  real clipboard samples, editable clipboard text, **Low roll / Perfect roll / Reset**
  presets and a live client-side mini-engine (tier pick, roll bars, merchant score,
  verdict, honest unmatched/empty states). On the default Gold Ring, Low roll moves
  the score 97 → 30 and T1 Life → T8. A **Boss picker** swaps six real boss records
  with cited passages and explicit missing fields. Sections cut from 10 to 5
  (hero+bench, boss picker, MCP how-it-works with 3 steps + collapsible 13-tool
  detail, PyPI install + "one verified offline data pack" story, scoreboard with
  one value per bar + four collapsible evidence sections, FAQ); features cards,
  six-chip row, Glama section, raw-links section and open disclosures removed.
  `site/assets/demo-data.js` is generated by `tools/build_demo_snapshot.py` from
  the v0.5.0 data pack (41 KB) and guarded by `tests/test_demo_snapshot.py`
  (231 tests total). READMEs updated with the new demo story and "three commands".
- **Plain-language scorecard + Holdout2 nDCG@5**: the site now shows six score chips
  (Holdout2 Hit@5 85.4% and nDCG@5 0.682, Gold Hit@5 95.0% and nDCG@5 0.877,
  AI-graded answers 95.7%, overall project score 95.18%) with a "how we pick the
  numbers" note that names the winning setup per metric, marks the v0.4.1/v0.4.2
  ages and notes that Jina is CC BY-NC 4.0 and the default re-ranker (bge) is not in
  the table. Jargon pass across site + READMEs: plain metric names (top-5 hit rate,
  first-hit rank, ranking quality), "hard test / broad set", "AI-graded answers",
  "project quality score", "re-ranker", "passages", "not in my data", MCP/CLI/RAG
  glosses, a collapsible score glossary, "how to read the bars" note and a
  plain-language README `Score glossary` section. Fixed: "13 read-only tools"
  (12 read-only + `manage_build_profile` local writer), Gold best-row highlight now
  follows the selected metric, README progression RRF row moved to the hybrid
  column, honest range 72.9–85.4% and hybrid-not-always-better caveat on the site.
- **Versioned User-Agent** strings now derive from `exile_mentor.__version__`.
- **Tests/docs**: 229 tests pass and ruff is clean (12 new tests for setup/doctor hybrid
  behaviour and CLI error/flag handling; the CLI now escapes Rich markup so the
  `[rag]` install hint is not swallowed). README and docs now describe core lexical-only vs opt-in `[rag]` hybrid
  setup, current bundled data counts (207 snapshot pages → 271 documents / 1,923 chunks,
  138 boss records; RePoE `1.0.0.5.3`; 1,701 TR mod templates / 1,626 mods; 430 glossary
  terms + 68 concept cards), v0.5.0 release status, reranker/embedding licenses
  (including Jina Reranker v2 CC BY-NC 4.0) and the corrected release data-pack flow.

## 0.5.0 - 2026-12-21

Release consolidating the unreleased 0.4.2 retrieval phase-2 work and the new
v0.5.0 RAG/reranker architecture. Tool surface: **13 MCP tools**.

- **Three new offline, deterministic MCP tools** (bringing the server to 13 tools):
  - `generate_trade_query`: turns pasted item rolls into Trade/Merchant filter
    suggestions in `exact` (90% lower bounds), `upgrade` (one tier higher, min 1,
    110% lower bounds) or `similar` (keeps T1-T3 and tierless implicits, drops T4+
    filler with reasons) modes, with TR/EN summaries and explicit dropped/unmatched
    lines; never invents prices, DPS or drop rates.
  - `evaluate_merchant_value`: per-base tier scoring (T1=25, T2=18, T3=12, T4=5,
    T5+=0), item-class synergy bonuses (max +30), Rare open prefix/suffix slots,
    a capped 0-100 score mapped to `high_value_item` / `merchant_tab_list` /
    `niche_craft_base` / `vendor_or_salvage`, evidence-based `craft_hint` and
    bilingual summaries; no live Divine/Exalted estimates.
  - `suggest_crafting_path`: counts Rare open prefix/suffix slots, loads the base +
    item-level spawn pool minus current explicit mod groups, resolves TR/EN target
    stats, and computes normal Exalted Orb and prefix/suffix Omen chances plus
    expected attempts when `mod_spawn_weights` exist (`probability_available=false`
    with a reason otherwise). Reports Omen of Whittling / Chaos Orb / Annulment
    risks on full items and never guesses hidden game weights or costs.
- **Canonical Query Bridge + calibrated retrieval**: Turkish/mixed queries get a
  generic canonical English term bridge (original query weight 1.0, bridge weight
  0.35, `CANDIDATE_K=25`, `TOP_CANDIDATES=25`); canonical bridge terms are appended
  to reranker queries (`"Zırh Kırma (Armour)"`) while pure English queries stay raw.
  No per-eval or question-specific aliases were added to `evals/gold/`.
- **Optional offline ONNX reranker**: CPU cross-encoder over the existing `[rag]`
  dependencies (`onnxruntime`, `tokenizers`, `numpy`; no PyTorch/transformers).
  Default quantized `bge-reranker-v2-m3`, with `gte-multilingual-reranker-base`
  and `jina-reranker-v2-base-multilingual` selectable via
  `EXILE_MENTOR_RERANKER_MODEL`; model files are cached under `<data-dir>/models`
  via `build-knowledge --with-reranker`. Reranks the top 25 RRF candidates with
  `0.75 * rerank_score + 0.25 * min-max normalized RRF score`, `max_length=512`,
  `batch_size=8`, sigmoid-normalized logits, page-diversity cap 2, and graceful
  RRF fallback when the model/dependencies are unavailable. Jina XLM-RoBERTa is
  fed `token_type_ids` only when the exported ONNX session declares that input;
  `(batch,)` and `(batch, 1)` logits are handled. **License note:** Jina Reranker
  v2 is CC BY-NC 4.0 (non-commercial use only); this is recorded in the model
  spec metadata and docs.
- **Contextual chunking + ranking policy**: Wiki chunks are indexed in FTS5 and
  embedded with the contextual header
  `[Page: {title} / {tr} | Section: {section}]\n{text}` while the raw stored
  `text` stays unchanged. Final ranking keeps at most one glossary document
  (`GLOSSARY_CAP=1`) and applies a `0.80` multiplier to the broad EN-TR terminology
  list so detailed Wiki mechanics passages keep their slots.
- **Embedding model option**: added `snowflake-arctic-embed-m-v2.0` (768 dims,
  Apache-2.0, quantized ONNX from `Snowflake/snowflake-arctic-embed-m-v2.0`,
  selectable via `EXILE_MENTOR_EMBEDDING_MODEL`). Prefix/pooling are model-specific:
  E5 keeps `"query: "`/`"passage: "` + mean pooling; Arctic v2 uses `"query: "`
  only for queries, no passage prefix, and L2-normalized CLS pooling. Existing
  defaults (`multilingual-e5-small` and `bge-reranker-v2-m3`) are unchanged.
- **Retrieval measurements** (temporary offline data build, 1,923 chunks):
  Holdout2 (48 queries) lexical-only Hit@5 0.7292 / MRR 0.5215 / nDCG 0.5427;
  E5-small + GTE reranker 0.7917 / 0.6222 / 0.6393; Arctic v2 + Jina v2
  0.8542 / 0.6517 / 0.6815. Gold Retrieval (201 queries) lexical-only
  0.8955 / 0.8558 / 0.8429; E5-small + GTE 0.9502 / 0.8727 / 0.8690; Arctic v2 +
  Jina v2 0.9453 / 0.8784 / 0.8766.
- **Tests/docs**: 217 tests pass and ruff is clean; new tests cover the canonical
  bridge, ONNX reranker fallback/fusion/Jina logits, contextual chunk headers,
  glossary cap/terminology weighting, and Snowflake Arctic prefix/CLS pooling.
  README and CLI help document the new embedding/reranker options and licenses.
- **Release**: PyPI `0.5.0` and GitHub release `v0.5.0` were published on
  2026-12-22 (Release run `51005118723`; CI run `51005091609`), with the
  checksum-verified lexical-only data pack `exile-mentor-data-0.5.0.zip` +
  `.sha256` attached (18,553,995 bytes; 271 documents / 1,923 chunks /
  138 boss records, RePoE `1.0.0.5.3`). Glama v0.5.0 sync/release is a manual
  maintainer step (see `docs/glama.md`).

## 0.4.2 - 2026-12-17 (retrieval phase-2; shipped in 0.5.0, never released separately)

- **Open-ended retrieval phase-2 (model-free; no new dependency)**: strict
  version-topic detection (generic "version"/"update" wording no longer disables the
  `Version ...` page filter; patch/version/notes queries still include it);
  removed reverse English→Turkish glossary injection from `english_terms`; dense
  leg now embeds normalized query + up to 8 deduplicated English canonical expansion
  terms (`retrieval.dense_query_expanded`); kept equal RRF weights after exploratory
  weight changes reduced dev Hit@5. Concept cards **55→68** (Accuracy, Deflection,
  Recoup, Modifier, Jewel, Soul core, Summoning Circle, Shrine, Strongbox, Abyss,
  Currency item, Augment, Damage conversion) and glossary **427→430 terms / 79
  additions** with general paraphrase/morphology aliases. Fresh corpus build:
  267 documents / 1,871 chunks (198 wiki + 69 glossary docs).
- **New evaluation splits and discipline**: added 60-query dev2
  (`evals/dev/retrieval_open_ended_dev_v2.jsonl`) and a 48-query fresh holdout2
  (`evals/holdout/retrieval_open_ended_holdout_v2.jsonl`) authored before changes;
  holdout2 was baselined only as aggregate with v0.4.1 (`c0d88d1`) and evaluated
  once after freezing v0.4.2. Original 72-query slice is now reported as a legacy
  (previously inspected) holdout, not a clean final test. Labels remain provisional
  with no human adjudicator.
- **Results**: fresh holdout2 lexical Hit@5 **66.7%→77.1%** / nDCG 0.448→0.552 /
  graded 0.468→0.551; hybrid **58.3%→72.9%** / nDCG 0.393→0.547 / graded
  0.413→0.572. Legacy 72 open-ended lexical **59.7%→77.8%** and hybrid
  **68.1%→79.2%** Hit@5. Tuned dev1/dev2 reach 100% Hit@5 (overfit reference, not
  generalization). Curated 99 lexical **100% / nDCG 0.972**, hybrid **100% / 0.970**;
  template 100% / 1.000; citations 998/998 and 1005/1005 = 100%; composite server
  eval **0.9496 lexical / 0.9518 hybrid** (from ~0.929). Facts/item/boss/abstention/
  grounding/localization remain 100%; answer-level LLM-judge eval was not re-run
  (latest remains v0.4.1 301-case stdio run). Remaining limits: fresh open-ended
  is still 73–77% Hit@5, hybrid is not consistently better than lexical on fresh
  queries, and dev→fresh gap is large. Holdout2 must not be reused for tuning.
- **New `generate_trade_query` MCP tool (offline, deterministic)**: reuses
  parse+enrich output to turn matched item rolls into Trade/Merchant filter
  suggestions in `exact` (90% lower bounds), `upgrade` (one tier higher, min 1,
  110% lower bounds) or `similar` (keeps T1–T3 and tierless implicit mods, drops
  T4+ filler with reasons) modes, TR/EN summaries; reports dropped/unmatched
  lines explicitly and never invents prices/DPS/drop rates. Tool surface went to
  13 tools; plain clipboard lines without annotated rolls fall back to numbers
  in the line text.
- **New `evaluate_merchant_value` MCP tool (offline, deterministic)**: scores
  matched explicit mods by per-base tier (T1=25, T2=18, T3=12, T4=5, T5+=0),
  adds item-class synergy bonuses (max +30), reports open prefix/suffix slots
  for Rare items, maps a capped 0–100 score to `high_value_item` /
  `merchant_tab_list` / `niche_craft_base` / `vendor_or_salvage`, and returns
  `matched_synergies`, `open_affixes`, an evidence-based `craft_hint` and
  bilingual summaries without live prices or Divine/Exalted estimates. Also
  fixed the Turkish "Elened modlar" typo to "Elenen modlar".
- **New `suggest_crafting_path` MCP tool (offline, deterministic)**: parses and
  enriches the item, counts Rare open prefix/suffix slots out of 3+3, loads the
  base + item-level spawn pool minus current explicit mod groups (implicit
  groups do not block explicit ones), and resolves Turkish/English target stats
  through glossary expansions, stat ids and bundled TR mod templates. With
  stored `mod_spawn_weights` it computes normal Exalted Orb chance (target
  weight / open prefix+suffix weight), prefix-only and suffix-only Omen chances
  against that side's open pool, and expected attempts (1/p); omitted target
  lists capped top T1–T2 families available in open slots. Full items report no
  open slots and mention Omen of Whittling / Chaos Orb / Annulment risks;
  unresolved base/item level/target/weights set `probability_available=false`
  with a reason and no guessed odds. Notes state RePoE affix weights are 0/1,
  not exact hidden game weights; no prices/costs/guarantees. Tool surface is
  now 13 tools.
- **Tests/docs**: 185 tests pass (+2 optional RAG skips), ruff clean; new tests cover version false positives,
  no reverse expansion, dense query expansion, new split schema/title existence/
  leakage and colloquial aliases. Reports:
  `docs/experiments/2026-12-17-open-ended-phase2.md`,
  `...-baseline.md`, `...-hybrid-retrieval.md`,
  `...-open-ended-{dev,dev2,holdout2}-{lexical,hybrid}.md`;
  JSON `evals/results/v0.4.2-*.json` + pre-change baselines
  `evals/results/v0.4.1-open-ended-{dev2,holdout2}-*.json`.
- **Release status**: package version was bumped to 0.4.2 and committed locally, but
  0.4.2 was never tagged or published separately; its changes shipped inside **v0.5.0**
  (see above).

## 0.4.1 — 2026-12-17 (public beta patch)

- **Open-ended retrieval tuning on separate dev split (frozen holdout preserved)**:
  added 36-query dev split (`evals/dev/retrieval_open_ended_dev.jsonl`,
  `--retrieval-file` CLI option), filtered `Version X` pages unless query asks
  about versions/patches, added page-diversity rerank cap (2 chunks/page title in
  top-k), 15 Turkish colloquial glossary mappings (glossary now **427 terms / 76
  additions**) and English concept aliases (Evasion dodge/dodging; Block
  ignore-a-hit/shield-is-raised/negate-hit). Dev Hit@5: lexical 47.2%→83.3%,
  hybrid 52.8%→91.7%. Frozen 72-query holdout evaluated after tuning: lexical
  Hit@5 44.4%→**59.7%** (nDCG 0.347→0.474, graded 0.323→0.440), hybrid
  61.1%→**68.1%** (nDCG 0.423→0.520, graded 0.396→0.482); curated lexical nDCG
  0.948→0.972, hybrid 0.944→0.960, template 100%; citation integrity 100%.
  Composite server eval 90.9%→**92.9%** (open-ended still weak; 6 lexical/3 hybrid
  dev failures remain).
- **Answer-level eval expanded to 301 cases / 50 calibration rows over real MCP
  stdio**: doubled gold cases (602 answers across two students), added 10 more
  calibration rows, fixed locale/format numeric false positives (57,1/57.1,
  1,000, 1.234,56, version-like tokens skipped; rounded values separated as
  approximate). Full run at commit `ef43303`: `deepseek-v4.1-flash` **95.7%**
  (288/301, 95% CI 92.8–97.5), `qwen3.8-flash` **87.7%** (264/301, 83.5–91.0),
  paired diff **+8.0 pp** (+3.6 to +12.6, McNemar p=0.000717); calibration
  46/50 / 46/50 / 47/50 (GLM/MiMo/MiniMax); primary grounded agreement 94.85%
  (κ 0.525); MiniMax sensitivity agreement 93.02% (κ 0.414), strict all-3 pass
  95.7% / 84.7%; all 50 primary failures were groundedness overreach with
  limitation/language 100%. Full run used `--transport stdio`, 1,847 live calls +
  711 cache hits, 0 errors, reported cost $0; a first four-judge attempt hit
  OpenCode Go's provider usage limit (Hy4 remains supported/calibrated). All 50
  failures and calibration rows regenerated in
  `docs/experiments/2026-12-15-answer-review-packet.md`; human spot-check pending.
- **RAG dependency compatibility**: pinned `tokenizers>=0.19,<1.0` after the
  tokenizers 1.0 release removed the legacy `Tokenizer` truncation/padding/encode
  API and broke fresh `[rag]` dense builds (`build-knowledge`); lock specifier
  updated. Hybrid retrieval workflow re-verified on Linux after the pin (CI run
  `50108072702`, commit `94703aa`, artifact `eval-hybrid-report`: curated/template
  exact, open-ended Hit@5 70.8% / nDCG 0.5366 / graded 0.4957, citation
  1005/1005, 0 errors).
- **Reports/docs**: `docs/experiments/2026-12-15-{baseline,hybrid-retrieval,answer-eval}.md`,
  `...-open-ended-dev-{lexical,hybrid}.md`, `evals/results/v0.4.1-*.json`,
  `docs/evaluation.md`, `README.md`, `docs/architecture.md`, `docs/roadmap.md`.
  Total tests **159** (all passing; ruff clean).
- **Release verification (v0.4.1)**: PyPI `0.4.1` wheel/sdist, GitHub release
  `v0.4.1` with checksum-verified `exile-mentor-data-0.4.1.zip`/`.sha256`
  (Release run `50109081586` success); clean PyPI venv install + data-pack
  `setup` + `doctor` exit 0 (data pack built from live RePoE `1.0.0.5.2`,
  254 docs / 1,858 chunks / 135 bosses). CI run `50108752565` success; Linux
  `Hybrid retrieval evaluation` run `50108072702` on commit `94703aa` success
  (curated/template exact, open_ended hybrid Hit@5 70.8% / nDCG 0.5366 / graded
  0.4957, citation 1005/1005). Public Glama listing showed Auto-Release `0.4.0`
  and v0.4.0 README at the v0.4.1 check; 0.4.1 sync/verification pending in
  Glama Admin (`docs/glama.md`).

## 0.4.0 — 2026-12-15 (public beta)

- **Answer-level evaluation reliability/hardening**: expanded gold from 50 to **150
  answer cases** (300 answers across 2 students) and calibration from 12 to **40
  project-authored rows**; added paired per-case bootstrap difference CIs and exact
  two-sided McNemar tests; separated error-inclusive vs completed-only pass rates
  and added classified error summaries; added append-only JSONL response
  cache/resume (`eval-answers --cache`); added deterministic heuristic exact-token
  numeric/citation-ID checks alongside LLM judges; added a second sensitivity judge
  (`hy4-flash`, alongside `minimax-m3.1-flash`) without changing primary consensus.
  v0.4.0 run: DeepSeek primary all-pass **94.7%** (142/150), Qwen **82.7%**
  (124/150), paired diff **+12.0 pp** (paired bootstrap 95% CI +5.3 to +19.3 pp,
  exact McNemar p=0.001431); calibration exact 39/40 (GLM), 38/40 (MiMo), 38/40
  (MiniMax), 37/40 (Hy4); primary grounded agreement 93.3% (κ 0.532), overall pass
  agreement 93.0% (κ 0.518); sensitivity agreement 92.7% (κ 0.555) / 95.0%
  (κ 0.734); strict all-4-judges pass 94.7% / 77.3%; 1,500 live calls + 160 cache
  hits, 0 errors, reported cost $0. Human spot-check remains pending; see
  regenerated `docs/experiments/2026-12-15-answer-review-packet.md`.
- **Open-ended retrieval gold + graded metrics**: added 72 open-ended EN/TR queries
  (paraphrase, scenario, colloquial Turkish, no-diacritics Turkish, multi-concept;
  no primary-title leakage; primary gain 2 / secondary gain 1; frozen without
  retrieval retuning). Added graded nDCG@5 and query-type/slice breakdowns.
  Measured on 201 total queries: lexical curated Hit@5 100% / nDCG 0.948,
  open-ended Hit@5 **44.4%** / nDCG 0.347 / graded 0.323; hybrid curated nDCG 0.944,
  open-ended Hit@5 **61.1%** / nDCG **0.423** / graded **0.396**; each primary
  solves a different slice, hybrid clearly wins paraphrase/scenario/multi-concept,
  but absolute open-ended performance remains weak and Turkish scenario queries are
  near-zero. Composite server eval drops to **~90.9%** because its all-query
  retrieval component now honestly includes open-ended nDCG 0.740.
- **MCP transport verification**: added full-corpus offline stdio integration test
  covering all 10 tools, resources/prompts, concurrent calls, protocol errors and
  context parity with direct evaluation calls; added Streamable HTTP transport
  smoke test; added `eval-answers --transport stdio` (real MCP client/server context
  building) with tests. Total test suite now **155 tests** (optional transport/RAG
  tests may be environment-dependent).
- **Reports/docs**: regenerated `docs/experiments/2026-12-15-baseline.md`,
  `...-hybrid-retrieval.md`, `...-answer-eval.md`, human review packet and
  `docs/evaluation.md`; raw results in `evals/results/v0.4.0-*.json`.
- **Release verification**: PyPI `0.4.0` wheel/sdist, GitHub release `v0.4.0`
  with checksum-verified `exile-mentor-data-0.4.0.zip`/`.sha256` (Release run
  `49609600410` success); clean PyPI venv install + data-pack `setup` + `doctor`
  smoke-tested. CI run `49609229811` success; Linux `Hybrid retrieval evaluation`
  run `49609225905` on commit `732e154` verified the 201-query report (open_ended
  hybrid Hit@5 62.5% / nDCG 0.4345, curated/template exact, citation 1005/1005).
  Public Glama listing still showed the earlier `0.3.0` Auto-Release at the time
  of the v0.4.0 check; verify/sync 0.4.0 via Glama Admin as documented in
  `docs/glama.md`.

## 0.3.0 — 2026-12-15 (public beta)

- Added `exile-mentor eval` and expanded reproducible gold sets under
  `evals/gold/`: **26 item cases** (8 real fixtures + 15 value-variant fixtures
  within the same mod-tier ranges + 3 unknown cases), **55 boss records × 4
  structured fields** (19 hand-curated + 36 independently raw-parsed), **129 EN/TR
  retrieval queries** (99 curated + 30 template, reported separately) and **15
  abstention/missing-data cases**. Grounding and localization contract checks run
  over all 55 bosses; metrics include item fact accuracy, boss field/value
  precision/recall/F1, HitRate@k, MRR@k, nDCG@k, Wilson/bootstrap 95% intervals,
  citation integrity, abstention and Turkish localization consistency.
  v0.3.0 server baseline: item fact accuracy 100% (478 assertions; 26/26 exact),
  boss field exact 100% (220 record×field; value F1 1.000), abstention 15/15,
  grounding+citation 975/975, localization 495/495, composite ~98.6%.
- Retrieval eval-driven tuning: strip product-name/question boilerplate before FTS
  and dense search, add a page-title token-match boost to BM25, add short Turkish
  suffix handling and `Trading ↔ Ticaret` glossary synonym (glossary now 412 terms /
  61 additions). Re-measured on 129 queries: lexical curated Hit@5 **100%** /
  MRR@5 **1.000** / nDCG@5 **0.948** (all-query nDCG 0.960); hybrid all-query
  Hit@5 **100%** / MRR@5 **0.991** / nDCG@5 **0.957** (curated MRR 0.988 /
  nDCG 0.944; template 100%); citation integrity 645/645 = 100% in both modes.
  Added lexical vs dense/hybrid comparison (1,856 local vectors with
  `multilingual-e5-small`) and manual Linux CI workflow `.github/workflows/eval-hybrid.yml`;
  runs `49554266243` (commit `3890c31`) and v0.3.0 release verification
  `49572273794` (commit `429d083`) reproduced the tuned hybrid result exactly.
- Added `exile-mentor eval-answers`: LLM-as-judge answer-level evaluation through
  OpenCode CLI. v0.3.0 expands gold to **50 answer cases × 2 cheap student models**
  (`deepseek-v4.1-flash`, `qwen3.8-flash`), 12 calibration rows, two primary cheap
  judges (`glm-5.3-flash`, `mimo-v2.6-flash`) and an optional third sensitivity
  judge (`minimax-m3.1-flash`), with judge calibration, inter-judge Cohen's kappa,
  per-category breakdowns and JSON/Markdown reports. Results: primary consensus
  pass **96.0%** (48/50) DeepSeek and **86.0%** (43/50) Qwen; calibration exact
  11/12, 12/12 and 11/12; primary grounded agreement 96.0% (κ 0.646), overall pass
  agreement 96.0% (κ 0.693); sensitivity agreement 97.0% (κ 0.7845; strict
  all-3-judges pass 96.0% / 86.0%). One DeepSeek student call timed out (counted
  as a failure; 436 calls, 1 error, reported cost $0). No human adjudicator is
  available yet; the judge layer is explicitly LLM-as-judge with documented limits.
- Added `docs/experiments/2026-12-15-answer-review-packet.md` (regenerated from the
  50-case run) for a future human spot-check/adjudication of calibration rows,
  consensus failures and third-judge disagreements; the limitation remains until a
  human reviews it.
- Reports: `docs/experiments/2026-12-15-baseline.md`,
  `docs/experiments/2026-12-15-hybrid-retrieval.md`,
  `docs/experiments/2026-12-15-answer-eval.md` (methodology in
  `docs/evaluation.md`); raw JSON in `evals/results/v0.3.0-*.json`; CI job runs the
  server harness with a fail-under gate.
- Eval-driven fixes: canonicalize wiki weakness alias `Ice` → `cold`; reject
  fuzzy base resolution for unknown rare/unique bases; allow bounded Turkish
  suffixes for short nouns (`Rünler` → `Rune`) without matching unrelated words;
  deduplicate repeated damage types in derived advice; hydrate dense-only hybrid
  citations (attribution) from SQLite; treat empty lead-section labels as valid;
  pass OpenCode prompts via stdin so long evidence contexts do not hit Windows'
  ~32k command-line limit (`WinError 206`).

## 0.2.1 — 2026-12-15 (public beta patch)

- Fixes the Glama container release line: the v0.2.0 Glama auto-release had been
  built from the stale pinned commit `512fe8a` (v0.1.3) left in the Glama Dockerfile
  configuration. Glama does not expose release deletion/replacement in its admin UI,
  so `0.2.1` supersedes that build with a release built from this commit; MCP/CLI/API
  behavior is identical to 0.2.0.
- Verified end-to-end after PyPI Trusted Publishing and 2FA setup: PyPI `0.2.0`
  wheel/sdist published, GitHub release + checksum-verified data pack attached, clean
  venv `pip install` → `exile-mentor setup` → `doctor` all green.

## 0.2.0 — 2026-12-15 (public beta)

- **One-command setup**: `exile-mentor setup` downloads a checksum-verified data pack
  when available and falls back to a local RePoE/wiki build; `exile-mentor doctor`
  reports Python/data/RAG/freshness issues with fix hints.
- **Local web UI**: `exile-mentor ui` opens a dependency-free browser interface for
  pasting items and looking up bosses without configuring an MCP client.
- **PyPI packaging**: publishable wheel/sdist with bundled provenance data; GitHub
  Actions trusted-publishing release workflow; Python 3.11+ (3.10 is EOL).
- **Automated data freshness**: scheduled GitHub Actions job checks all static layers
  (`repoe`, poe2db TR datasets, glossary, concept cards, wiki catalog/snapshot,
  knowledge corpus, boss data); stale layers are refreshed, tested, and landed via an
  auto-merge PR. Live dry run on 2026-12-15 detected RePoE `1.0.0.4`, 17 changed wiki
  pages and 2 new boss/encounter pages, refreshed TR datasets and rebuilt the corpus
  (203 raw pages → 198 wiki docs, 254 total docs / 1,855 chunks, 135 structured boss
  records) with no manual data edits; the auto-refresh PR #4 was created and merged
  automatically (and a follow-up no-op run made no PR). No-op refresh runs preserve
  snapshot/manifest timestamps (incl. poedb `checked_at`) to avoid empty daily PRs.
  Wiki API retry/backoff handles Cloudflare 429s.
- **Data packs**: release assets contain the built game kernel, lexical knowledge
  corpus and RePoE provenance manifest with a matching `.sha256` asset (required;
  unverified packs are rejected), enabling fast first-run setup with a local-build
  fallback. Data packs are also installable from a mirror/local test server via
  `EXILE_MENTOR_DATA_PACK_URL`.
- **Boss quality**: `coverage` metrics + clearer field-level missing-data reporting,
  `preparation` split into `wiki_stated` / `derived_only` / `missing`, version-history
  caveats, labelled `derived_advice` heuristics; 135 structured records. Boss guides
  remain evidence-first and never invent missing resistances/phases.
- **Repository trust**: pure MIT LICENSE with third-party data notices in NOTICE.md,
  CI matrix (3.11–3.13), RAG-extra job, issue/PR templates, security policy, and
  dependency lockfile with patched `filelock`.
- **Glama**: release candidate verified via Try in Browser; ephemeral sandbox vs
  hosted plan documented.

## 0.1.3 — 2026-12-15

- Turkish-localized `get_boss_guide` summary, missing-field labels, hints, and notes
  for `locale="tr"`.
- Server instructions/prompts tell client LLMs to translate source-language wiki
  evidence and keep citations.
- Glama release build test + sandbox verification.

## 0.1.2 — 2026-12-14

- Boss/encounter wiki corpus expansion (201 raw pages; 196 wiki documents; 133
  structured boss/act/pinnacle/encounter records).
- `bosses` + `bosses_fts` tables in knowledge.sqlite schema v2.
- New `get_boss_guide` tool, `get_entry(kind="boss"|"encounter")`, `boss-coach` prompt.
- `refresh --check` / `refresh` staleness system with provenance manifest.
- Section-aware BM25 ranking, question stopwords, boss vocabulary.
- Glama release v0.1.2.

## 0.1.1 — 2026-12-14

- First verified Glama container release: offline lexical corpus, 9 tools, 3 resources,
  3 prompts.

## 0.1.0 — 2026-12-14

- Initial public repository: RePoE data kernel, item parser/enrichment, bilingual
  glossary/concepts, PoE2 Wiki corpus + hybrid retrieval, MCP server/CLI.
