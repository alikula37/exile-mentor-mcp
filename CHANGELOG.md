# Changelog

All notable changes to ExileMentor MCP are documented here. Versioning follows
[Semantic Versioning](https://semver.org/).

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
