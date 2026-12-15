# Contributing

Thanks for helping ExileMentor! This is an evidence-first community project: never
invent game mechanics, ranges, prices, or boss data. If a source does not state a
value, the right answer is an explicit "missing/unknown".

## Development setup

Requirements: Python **3.11+**, network access for the initial data build, and ideally
Git.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
exile-mentor setup --build-only
exile-mentor doctor
```

The optional hybrid RAG stack (`lancedb`, `onnxruntime`, `tokenizers`, `numpy`,
`pyarrow`) is installed with `pip install -e ".[dev,rag]"`. The core runs offline in
lexical-only mode without it.

## Checks

```bash
ruff check src tests
pytest -q
```

Please add tests for behavior changes. For data changes, run
`exile-mentor refresh --check` and include the updated `sources_manifest.json` /
snapshot revisions in your PR.

## Data rules

- RePoE game data is the fact source for items/mods/gems.
- PoE2 Wiki is the source for mechanics/boss prose; always keep page title, URL,
  revision id/timestamp, license, and chunk ids in outputs.
- Curated concept cards are MIT; bundled TR datasets and wiki snapshot are
  CC BY-NC-SA 3.0 and must stay attributed/non-commercial.
- Do not scrape game memory, automate input, or handle account tokens.
- Respect poe2db/wiki rate limits and robots.txt (`/marked` and history paths are never
  requested).

## Pull requests

- Keep changes focused; describe what changed and why.
- Include tests and update `README.md`/`docs/` when user-facing behavior changes.
- For new boss/encounter coverage, include extraction tests and a sample structured
  record with source revision.
- By contributing you agree your code contributions are licensed under the MIT License
  and data contributions follow the source licenses documented in `NOTICE.md`.
