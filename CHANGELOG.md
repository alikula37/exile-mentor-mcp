# Changelog

All notable changes to ExileMentor MCP are documented here. Versioning follows
[Semantic Versioning](https://semver.org/).

## Unreleased — evaluation harness, LLM judge & hybrid retrieval baseline

- Added `exile-mentor eval` and expanded reproducible gold sets under
  `evals/gold/`: **26 item cases** (8 real fixtures + 15 value-variant fixtures
  within the same mod-tier ranges + 3 unknown cases), **55 boss records × 4
  structured fields** (19 hand-curated + 36 independently raw-parsed), **129 EN/TR
  retrieval queries** (99 curated + 30 template, reported separately) and **15
  abstention/missing-data cases**. Grounding and localization contract checks run
  over all 55 bosses; metrics include item fact accuracy, boss field/value
  precision/recall/F1, HitRate@k, MRR@k, nDCG@k, Wilson/bootstrap 95% intervals,
  citation integrity, abstention and Turkish localization consistency.
- Added `exile-mentor eval-answers`: LLM-as-judge answer-level evaluation through
  OpenCode CLI with two cheap student models (`deepseek-v4.1-flash`,
  `qwen3.8-flash`), two independent cheap judges (`glm-5.3-flash`,
  `mimo-v2.6-flash`), 20 answer cases (items/bosses/mechanics/unknown/PoE1
  trap/price/DPS/drop-rate), 12 calibration rows, judge calibration accuracy and
  inter-judge Cohen's kappa. Baselines: student unanimous pass 90% / 80%; judge
  calibration 11/12 each; grounded agreement 90% (κ 0.46). No human adjudicator is
  available yet; the judge layer is explicitly LLM-as-judge with documented limits.
- Added lexical vs dense/hybrid retrieval comparison (129 queries, local 1,856
  vectors with `multilingual-e5-small`): lexical curated Hit@5 99.0% / MRR 0.961 /
  nDCG 0.922; hybrid all-query Hit@5 96.1% / nDCG 0.912, curated nDCG 0.930;
  citation integrity 100% in both modes after hydrating missing dense-row
  citation fields. Added manual Linux CI workflow `.github/workflows/eval-hybrid.yml`
  and verified it end-to-end on GitHub Actions (artifact `eval-hybrid-report`: all-query
  Hit@5 96.1% / MRR 0.937 / nDCG 0.915; curated nDCG 0.933; template Hit@5 86.7%)
  before the retrieval query-normalization/title-boost pass documented below.
- Retrieval eval-driven tuning: strip product-name/question boilerplate before FTS and
  dense search, add a page-title token-match boost to BM25, add short Turkish suffix
  handling and `Trading ↔ Ticaret` glossary synonym. Re-measured on 129 queries:
  lexical curated Hit@5 100% / MRR 1.000 / nDCG 0.948 (all-query nDCG 0.960),
  hybrid all-query Hit@5 100% / MRR 0.991 / nDCG 0.957 (curated nDCG 0.944),
  citation integrity 100% in both modes; all prior template/synonym misses cleared.
  Linux CI `Hybrid retrieval evaluation` run `49554266243` (commit `3890c31`)
  reproduced the tuned hybrid report exactly (all nDCG 0.957, curated 0.944,
  0 failures, 645/645 citations).
- Added `docs/experiments/2026-12-15-answer-review-packet.md` for a future human
  spot-check/adjudication (LLM-judge limitation remains until a human reviews it).
- Reports: `docs/experiments/2026-12-15-baseline.md`,
  `docs/experiments/2026-12-15-hybrid-retrieval.md`,
  `docs/experiments/2026-12-15-answer-eval.md` (methodology in
  `docs/evaluation.md`); CI job runs the server harness with a fail-under gate.
- Eval-driven fixes: canonicalize wiki weakness alias `Ice` → `cold`; reject
  fuzzy base resolution for unknown rare/unique bases; allow bounded Turkish
  suffixes for short nouns (`Rünler` → `Rune`) without matching unrelated words;
  deduplicate repeated damage types in derived advice; hydrate dense-only hybrid
  citations (attribution) from SQLite; treat empty lead-section labels as valid.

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
