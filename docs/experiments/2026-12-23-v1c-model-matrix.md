# v1c corpus model matrix — Arctic v2, E5-small, GTE and Jina v2 (v0.6.0, 2026-12-23)

Scope: after the v1c corpus changes (wiki tables → Markdown for dense retrieval,
table rows stripped from FTS5, version/year self-query filter and source-conflict
prompt rule), measure the embedding × reranker combinations on the refreshed
2026-12-22 snapshot and pick the default pair for **v0.6.0**. No gold-set,
holdout or query tuning changes were made; earlier dated reports under
`docs/experiments/` are left unchanged.

## Setup

- Fresh temporary offline build from the bundled 2026-12-22 wiki snapshot
  (`build_knowledge(..., offline=True)`), **274 documents / 2,082 chunks /
  141 boss records** (205 wiki + 69 glossary documents; 210 raw wiki pages),
  data version `1.0.0.5.3`.
- Embedding models: `multilingual-e5-small` (E5, 384-dim, MIT/Apache-2.0) and
  `snowflake-arctic-embed-m-v2.0` (Arctic v2, 768-dim, Apache-2.0).
- Rerankers: none (plain hybrid RRF), `gte-multilingual-reranker-base` (GTE,
  Apache-2.0) and `jina-reranker-v2-base-multilingual` (Jina v2, **CC BY-NC 4.0,
  non-commercial use only**). Quantized ONNX on CPU, default project flow
  (top 25 RRF candidates reranked; final score
  `0.75 * rerank_score + 0.25 * min-max RRF score`).
- Evaluated sets, unchanged and not tuned on:
  - Holdout2 (`evals/holdout/retrieval_open_ended_holdout_v2.jsonl`, 48 queries);
  - Gold Retrieval (`evals/gold/retrieval.jsonl`, 201 queries).
- Lexical baseline: FTS5/BM25 only (`mode=lexical_only`).
- Metrics: Hit@5, MRR@5, nDCG@5; 95% intervals are Wilson (Hit@5) and
  deterministic percentile bootstrap (MRR/nDCG). “All” scope on Gold includes
  curated + template + open-ended queries.

## Holdout2 — 48 unseen hard queries

| Embedding | Reranker | Hit@5 (95% CI) | MRR@5 | nDCG@5 | graded nDCG@5 |
| --- | --- | --- | --- | --- | --- |
| — (lexical only) | — | 0.7708 (0.635–0.867) | 0.5323 | 0.5607 | 0.5748 |
| E5-small | GTE | **0.8542** (0.728–0.928) | 0.6257 | 0.6559 | 0.6660 |
| E5-small | Jina v2 | 0.8333 (0.704–0.913) | 0.6351 | 0.6626 | 0.6643 |
| Arctic v2 | — (RRF) | 0.8125 (0.681–0.898) | 0.5951 | 0.6257 | 0.6450 |
| Arctic v2 | GTE | **0.8542** (0.728–0.928) | 0.6378 | 0.6632 | 0.6768 |
| **Arctic v2** | **Jina v2** | **0.8542** (0.728–0.928) | **0.6562** | **0.6816** | **0.6905** |

## Gold — 201 broad queries

| Embedding | Reranker | Hit@5 (95% CI) | MRR@5 | nDCG@5 | graded nDCG@5 |
| --- | --- | --- | --- | --- | --- |
| — (lexical only) | — | 0.8905 (0.840–0.927) | 0.8532 | 0.8417 | 0.8243 |
| Arctic v2 | — (RRF) | 0.9353 (0.893–0.962) | 0.8798 | 0.8712 | 0.8561 |
| Arctic v2 | GTE | **0.9453** (0.905–0.969) | **0.8871** | **0.8802** | **0.8648** |
| **Arctic v2** | **Jina v2** | **0.9453** (0.905–0.969) | 0.8847 | 0.8801 | 0.8630 |

E5-small Gold runs on the v1c corpus (E5 + GTE, E5 + Jina v2) were not completed
within the local run budget and are not reported here; the v0.5.0 E5 Gold rows
remain in `docs/experiments/2026-12-22-jina-v2-reranker.md` and
`docs/evaluation.md` as historical 1,923-chunk measurements.

## Deltas within the v1c corpus

- **Reranking helps both embeddings.** Holdout2 Hit@5: E5 RRF (not re-run here;
  v0.5.0 baseline kept for reference only) → E5 + GTE 0.8542 / Jina 0.8333;
  Arctic RRF 0.8125 → Arctic + GTE 0.8542 (+4.17 pp) / Arctic + Jina 0.8542
  (+4.17 pp). nDCG: Arctic RRF 0.6257 → GTE 0.6632 / Jina 0.6816 (+0.0559).
- **Arctic v2 + Jina v2 is the best overall on Holdout2** (Hit@5 tied at 0.8542,
  best MRR 0.6562 and nDCG 0.6816, best graded nDCG 0.6905).
- **Arctic v2 + GTE is the strongest Apache-2.0 alternative**: same Holdout2
  Hit@5, Gold Hit@5 tied at 0.9453 with the best MRR (0.8871) and nDCG (0.8802).
  The Gold nDCG gap to Arctic + Jina v2 is 0.0001 (a near tie).
- **Arctic v2 vs E5-small (Holdout2, same reranker):** with GTE, Hit@5 is tied
  at 0.8542 while Arctic is ahead on MRR (+0.0121) and nDCG (+0.0073); with Jina
  v2, Arctic is ahead on Hit@5 (+2.08 pp), MRR (+0.0211) and nDCG (+0.0190).
- **Tables + self-query carry into the default pair.** The v1c ablation
  (`docs/experiments/2026-12-22-tables-selfquery-prompt-ablation.md`) showed
  table rows in FTS5 hurting lexical, so v1c keeps them out of FTS5 while dense
  embeddings still see the Markdown tables; self-query and the conflict-prompt
  rule change no retrieval scores by themselves but improve version-specific
  answers in the prompt layer.

## Decision for v0.6.0

- `DEFAULT_EMBEDDING_MODEL = "snowflake-arctic-embed-m-v2.0"` (Apache-2.0).
- `DEFAULT_RERANKER_MODEL = "jina-reranker-v2-base-multilingual"` (**CC BY-NC
  4.0**, non-commercial use only; attribution to Jina AI required). The project
  and its published data are non-commercial, and the user explicitly accepted
  Jina v2 as the default.
- Commercial users: set
  `EXILE_MENTOR_RERANKER_MODEL=gte-multilingual-reranker-base` (Apache-2.0) or
  `bge-reranker-v2-m3`; E5-small/base/large remain selectable via
  `EXILE_MENTOR_EMBEDDING_MODEL`.
- Honest reading: Holdout2 Hit@5 is 85.4% for the top setups (41/48) — not
  solved. The Gold set is broader and easier. Compare rows within this corpus
  version, not against the v0.5.0 1,923-chunk rows.

## Artifacts

- Holdout2: `evals/results/v0.6.0-{lexical,arctic-rrf,arctic-gte,arctic-jina,e5-gte,e5-jina}-holdout2.json`
- Gold: `evals/results/v0.6.0-{lexical,arctic-rrf,arctic-gte,arctic-jina}-gold.json`
- Raw eval reports were produced before the version bump and therefore carry
  `exile_mentor_version: "0.5.0"` in their metadata; the corpus, config and
  metrics are the v0.6.0 ones (`data`: 274 documents / 2,082 chunks / 141 bosses).

## Reproduction notes

- Build the v1c corpus offline from the bundled snapshot, then run
  `exile-mentor eval --suite retrieval --retrieval-mode hybrid --retrieval-file ...`
  with `EXILE_MENTOR_EMBEDDING_MODEL` / `EXILE_MENTOR_RERANKER_MODEL` set and the
  reranker cached under the data directory's `models/` folder.
- The tiered model cache is local only; the data pack ships lexical-only.
