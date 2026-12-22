# Jina Reranker v2 and RRF baseline (v0.5.0, 2026-12-22)

Scope: measure the optional `jina-reranker-v2-base-multilingual` cross-encoder
on the current v0.5.0 corpus and record the no-reranker hybrid RRF baseline.
No code, corpus, gold-set, holdout or tuning changes were made. Earlier dated
reports under `docs/experiments/` are left unchanged.

## Setup

- Fresh temporary offline build from the bundled 2026-12-19 wiki snapshot
  (`build_knowledge(..., offline=True)`), **271 documents / 1,923 chunks /
  138 boss records** (202 wiki + 69 glossary documents), embedding model
  `multilingual-e5-small`.
- Reranker: `jina-reranker-v2-base-multilingual` via
  `EXILE_MENTOR_RERANKER_MODEL`, quantized ONNX on CPU, default project flow
  (top 25 RRF candidates reranked; final score
  `0.75 * rerank_score + 0.25 * min-max RRF score`). Sampled queries report
  `reranker_used=true` and `reranker_model=jina-reranker-v2-base-multilingual`.
- Baseline: the same build with `use_reranker=False` (plain hybrid RRF).
- Evaluated sets, unchanged and not tuned on: Holdout2
  (`evals/holdout/retrieval_open_ended_holdout_v2.jsonl`, 48 queries) and
  Gold Retrieval (`evals/gold/retrieval.jsonl`, 201 queries).
- License: Jina Reranker v2 weights are **CC BY-NC 4.0 (non-commercial use
  only)**. The model stays optional and is never the default.

## Results

Holdout2 (48 queries), Hit@5 / MRR / nDCG:

| Mode | Hit@5 | MRR | nDCG |
| --- | --- | --- | --- |
| Lexical only | 0.7292 | 0.5215 | 0.5427 |
| E5-small hybrid (RRF, no reranker) | 0.7500 | 0.5340 | 0.5665 |
| E5-small + GTE reranker | 0.7917 | 0.6222 | 0.6393 |
| E5-small + Jina v2 (CC BY-NC 4.0) | 0.7708 | 0.6285 | 0.6465 |
| Snowflake Arctic v2 + Jina v2 | **0.8542** | **0.6517** | **0.6815** |

Gold Retrieval (201 queries), Hit@5 / MRR / nDCG:

| Mode | Hit@5 | MRR | nDCG |
| --- | --- | --- | --- |
| Lexical only | 0.8955 | 0.8558 | 0.8429 |
| E5-small hybrid (RRF, no reranker) | 0.9204 | 0.8633 | 0.8541 |
| E5-small + GTE reranker | **0.9502** | 0.8727 | 0.8690 |
| E5-small + Jina v2 (CC BY-NC 4.0) | 0.9403 | **0.8799** | 0.8760 |
| Snowflake Arctic v2 + Jina v2 | 0.9453 | 0.8784 | **0.8766** |

Lexical-only, E5-small + GTE and Arctic v2 + Jina v2 rows are the v0.5.0
measurements from 2026-12-21 on the same 1,923-chunk corpus.

## Artifacts

- `evals/results/v0.5.0-e5-jina-holdout2.json`
- `evals/results/v0.5.0-e5-jina-gold.json`
- `evals/results/v0.5.0-e5-rrf-holdout2.json`
- `evals/results/v0.5.0-e5-rrf-gold.json`

Run durations on the local CPU: E5-small + Jina v2 139 s (Holdout2) / 458 s
(Gold); RRF baseline 17 s / 42 s.
