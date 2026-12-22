# Release checklist (v0.6.x+)

This runbook covers the one-time PyPI/GitHub setup and the tag-driven release
pipeline. The pipeline is `.github/workflows/release.yml`.

## One-time setup

### PyPI Trusted Publishing (required before the first tag)

The release workflow uses OIDC Trusted Publishing (no long-lived PyPI token).
Sign in to <https://pypi.org/> as `alikula` and open
**Your projects → Publishing → Add a new pending publisher** (or
<https://pypi.org/manage/account/publishing/>) with:

| Field | Value |
| --- | --- |
| PyPI Project Name | `exile-mentor-mcp` |
| Owner | `alikula37` |
| Repository name | `exile-mentor-mcp` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

The GitHub repository already has an environment named `pypi` whose deployment
policy only allows `v*` tags. If you rename either the workflow or the
environment, update both sides.

> `pypi.org/project/exile-mentor-mcp` does not need to exist beforehand; a
> pending publisher lets the first release create it. After the first release,
> the publisher appears under the project's Publishing settings.

### GitHub repository settings

These were configured for the beta repo; verify them if the repository is
recreated or transferred:

- **Settings → Actions → General**: Workflow permissions = Read repository
  contents; enable **Allow GitHub Actions to create and approve pull requests**
  (needed by `data-refresh.yml` via `GITHUB_TOKEN`).
- **Settings → General**: enable **Allow auto-merge**.
- Branch protection on `main` requires the six CI status checks (`Tests (Python
  3.11)`, `Tests (Python 3.12)`, `Tests (Python 3.13)`, `Optional RAG tests`,
  `Evaluation baseline`, `Package + bundled data`) before a PR can merge; admins
  can still push directly (`enforce_admins=false`). Auto-refresh PRs therefore
  wait for green CI before auto-merge, and branch deletion happens after checks
  complete.
- Labels `automated` and `data` exist for auto-refresh PRs.
- Optional but recommended: add an `AUTOMATION_PAT` repository secret with a
  fine-grained token (contents + pull-requests write) so PRs created on
  `automation/data-refresh` reliably trigger CI and auto-merge can queue against
  protected `main`. With only `GITHUB_TOKEN`, the workflow still refreshes, runs
  lint/tests locally, and opens the PR; if GitHub does not start PR checks for
  token-created branches, auto-merge stays pending until the token secret is
  added or a maintainer merges manually.

## Pre-release verification

1. Bump the version consistently in `pyproject.toml`, `src/exile_mentor/__init__.py`
   and `CHANGELOG.md`.
2. Run locally:

   ```bash
   ruff check src tests
   pytest -q
   python -m build
   ```

3. Verify the wheel contains bundled data and MIT metadata, and the sdist contains
   `LICENSE`, `NOTICE.md`, `CHANGELOG.md` and docs.
4. Optional clean-environment smoke test: install the wheel into a fresh venv,
   run `exile-mentor setup` against a local data pack (`EXILE_MENTOR_DATA_PACK_URL`)
   and `--build-only`, then `doctor`, `mcp-config` and the `ui` endpoints.
5. Confirm `git status` is clean and CI on `main` is green.

## Create the release

```bash
git tag -a v0.6.0 -m "v0.6.0"   # v0.6.0 was tagged 2026-12-23; v0.5.0 was tagged 2026-12-21
git push origin v0.6.0
```

The tag triggers three independent jobs (after `verify`):

| Job | What it does |
| --- | --- |
| `verify` | Checks tag == package version, runs `ruff` + `pytest` with `.[dev]` (core/lexical; optional RAG cases skip cleanly), builds wheel + sdist, verifies bundled data/license metadata, uploads `dist`. |
| `publish-pypi` | Needs `verify`; publishes `dist/` to PyPI via `pypa/gh-action-pypi-publish` using the `pypi` environment (OIDC). |
| `data-pack` | Needs `verify` only; installs the built wheel, runs `fetch-data → build-db → build-knowledge --no-embeddings --offline`, exports `exile-mentor-data-<version>.zip` + `.sha256`, verifies the checksum, creates the GitHub release and attaches the assets. The published data pack is lexical-only. |

`data-pack` and `publish-pypi` run in parallel after `verify`; neither depends on the
other. If PyPI publishing fails (for example the pending publisher is missing), the
GitHub release and data pack can still be created. After fixing the PyPI publisher,
re-run the failed `publish-pypi` job from the same tag run.

The optional RAG test suite runs separately in CI (`Optional RAG tests`, installed with
`.[dev,rag]`); the release `verify` job intentionally keeps the core install so a
missing optional model stack cannot block a release.

## Post-release verification

- PyPI JSON shows `0.6.0`: <https://pypi.org/pypi/exile-mentor-mcp/json>
- GitHub release `v0.6.0` lists `exile-mentor-data-0.6.0.zip` and
  `exile-mentor-data-0.6.0.zip.sha256` (verified 2026-12-23: Release run
  `51178136228`, CI run `51178126720`, Pages run `51178126780`; asset size
  18,632,758 bytes, sha256 `6d367fc5…7dd2`; wheel 830,441 bytes, sdist 2,808,148
  bytes; v0.5.0 was verified 2026-12-22 with Release run `51005118723`, CI run
  `51005091609` and asset size 18,553,995 bytes):
  <https://github.com/alikula37/exile-mentor-mcp/releases>
- Clean install test (core, lexical-only):

  ```powershell
  pipx install exile-mentor-mcp
  exile-mentor setup
  exile-mentor doctor
  exile-mentor ui
  exile-mentor mcp-config
  ```

- Clean hybrid install test (optional RAG):

  ```powershell
  pip install "exile-mentor-mcp[rag]"
  exile-mentor setup --with-embeddings
  exile-mentor doctor     # rag_extra ok, knowledge hybrid, mode hybrid
  ```

- GitHub social preview: upload `assets/social-preview.png` (1200×630, rendered
  from `tools/social_card.html` by `tools/build_social_card.py`) in the repository
  **Settings → Social preview**; the live page's `og:image` / `twitter:image` is
  `site/assets/og-card.png` (1200×630). Details and copy-paste posts:
  [`docs/sharing.md`](sharing.md).
- Then sync/build/release the Glama container following
  [`docs/glama.md`](glama.md) (Glama Auto-Release builds on GitHub releases; make sure
  the Glama Dockerfile's Pinned commit SHA is current or cleared first). PyPI/GitHub
  v0.6.0 is published; Glama v0.6.0 sync/build/release is still a manual verification
  step unless the listing confirms it.
- Only after PyPI, the GitHub release/data pack, and the Glama release are verified,
  publish the LinkedIn beta post.

## Automated data refresh

`.github/workflows/data-refresh.yml` runs daily at 04:17 UTC (and on manual
`workflow_dispatch`). It runs `exile-mentor refresh --check --json`; when any
layer is stale it runs `exile-mentor refresh --no-embeddings` (RePoE, poe2db TR
datasets, glossary, wiki catalog/snapshot, knowledge corpus, boss records),
runs `ruff` + `pytest`, opens/updates the `automation/data-refresh` PR and
enables auto-merge (squash, delete branch) after required CI checks pass.

No-op refreshes preserve the snapshot `captured_at` and manifest `generated_at`
so unchanged upstream data does not create a daily timestamp-only PR. Historical
live example: on 2026-12-15 the workflow picked up RePoE `1.0.0.4`, 17 changed
wiki pages and 2 new boss/encounter pages automatically. The bundled manifest is
currently based on the 2026-12-22 refresh (RePoE `1.0.0.5.3`, poe2db `1.0.0C`,
wiki snapshot 210 pages / game `1.0.0c`, 274 documents / 2,082 chunks / 141 boss
records); a post-snapshot new-league automation run has not happened yet.

If the workflow fails, run the equivalent locally against a fresh data dir:

```powershell
$env:EXILE_MENTOR_DATA_DIR = "$env:TEMP\exile-data"
exile-mentor refresh --check --json
exile-mentor refresh --no-embeddings
ruff check src tests
pytest -q
```

Then commit the refreshed `src/exile_mentor/knowledge/data/` files.

## Bilingual landing page (GitHub Pages)

`site/index.html` is a static page with a real one-click English / Türkçe button
(JavaScript toggles both language panels in place and remembers the choice;
`?lang=tr` / `?lang=en` also work). It leads with one headline score and a live
in-browser **Item Bench** (editable clipboard samples, Low/Perfect roll presets,
tiers, roll bars and offline value score) plus a six-boss picker. The interactive
demo data lives in `site/assets/demo-data.js` (generated, ~41 KB) and is guarded by
`tests/test_demo_snapshot.py`.

Regenerate the demo snapshot whenever the bundled data changes (the generator needs
a data dir with `exile_mentor.sqlite` + `knowledge.sqlite` such as the extracted
`exile-mentor-data-0.5.0.zip` pack):

```powershell
python tools/build_demo_snapshot.py --data-dir <data-dir>
```

`.github/workflows/pages.yml` deploys the `site/` folder on pushes to `main` that
touch `site/**` (or via `workflow_dispatch`). One-time setup: **Settings → Pages
→ Build and deployment → Source: GitHub Actions**. The published URL is
`https://alikula37.github.io/exile-mentor-mcp/`.

## Version/tag notes

- The `verify` job rejects tags that do not match `pyproject.toml` version.
- PyPI does not allow re-uploading an existing filename/version; if a release
  is broken before being used, prefer a new version (e.g. `0.5.1`) over
  force-moving tags. `0.4.2` was never released separately; its retrieval
  changes shipped inside `0.5.0`.
- Data-pack assets are attached to the GitHub release created from the tag;
  `exile-mentor setup` selects the newest non-draft, non-prerelease release
  that has both `exile-mentor-data-*.zip` and its `.sha256`.
