# Changelog

All notable changes to ExileMentor MCP are documented here. Versioning follows
[Semantic Versioning](https://semver.org/).

## 0.2.0 — public beta (in progress)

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
  auto-merge PR. Wiki API retry/backoff handles Cloudflare 429s.
- **Data packs**: release assets contain the built game kernel + lexical knowledge
  corpus with `SHA256SUMS`, enabling fast first-run setup.
- **Boss quality**: clearer field-level missing-data reporting, version-history
  caveats, derived advice labeling, and coverage metrics; boss guides remain
  evidence-first and never invent missing resistances/phases.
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
