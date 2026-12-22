# Glama listing and release runbook

Listing: <https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp>

## Current state (2026-12-23)

- Latest public PyPI/GitHub release is **v0.6.0** (tag 2026-12-23): default **Snowflake Arctic Embed v2.0** (`snowflake-arctic-embed-m-v2.0`, Apache-2.0, 768 dims) + **Jina Reranker v2** (`jina-reranker-v2-base-multilingual`, **CC BY-NC 4.0, non-commercial use only**; shipped default because the project is non-commercial; `gte-multilingual-reranker-base` / `bge-reranker-v2-m3` are the Apache-2.0 alternatives), v1c corpus (wikitables → Markdown for dense retrieval, table rows excluded from FTS5, max 40 rows), version/year self-query filter, source-conflict prompt rule, refreshed 2026-12-22 wiki snapshot (210 raw pages → 205 wiki docs), and the 13 MCP tools from v0.5.0. Holdout2: Arctic v2 + Jina v2 85.42% Hit@5 · MRR 0.6562 · nDCG 0.6816; Arctic v2 + GTE 85.42% · 0.6378 · 0.6632. Gold: Arctic v2 + GTE 94.53% · MRR 0.8871 · nDCG 0.8802; Arctic v2 + Jina v2 94.53% · 0.8847 · 0.8801. Release run `51178136228`, CI run `51178126720` and Pages run `51178126780` succeeded; PyPI `0.6.0` has the wheel + sdist, and checksum-verified data pack `exile-mentor-data-0.6.0.zip` (+ `.sha256`, 18,632,758 bytes) is attached to the GitHub release, built lexical-only from RePoE `1.0.0.5.3` + the 2026-12-22 wiki snapshot (210 raw pages → 274 documents / 2,082 chunks / 141 structured boss records).
- **Glama v0.6.0 sync/build/release is not yet verified.** Auto-Release is enabled with **Pinned commit SHA cleared**; the next maintainer step is Admin → Sync Server, then build/verify the release commit and Try in Browser (checklist below). Do not claim Glama serves v0.6.0 until that build test shows the v0.6.0 commit and the Schema tab lists 13 tools.
- **v0.5.0** (PyPI/GitHub 2026-12-22, Release run `51005118723`, CI run `51005091609`; data pack `exile-mentor-data-0.5.0.zip`, 18,553,995 bytes, 207 raw pages → 271 documents / 1,923 chunks / 138 bosses, RePoE `1.0.0.5.3`, 2026-12-19 snapshot) remains available on PyPI/GitHub; Glama build/release was not confirmed for it after Auto-Release `0.4.0`.
- **v0.4.1** (PyPI/GitHub 2026-12-17, Release run `50109081586`; clean install + data-pack setup + doctor smoke-tested; CI `50108752565`, Linux hybrid verification `50108072702`) remains available on PyPI/GitHub, with Glama build/release likewise not confirmed after Auto-Release `0.4.0`.
- Previous releases: **v0.4.0** published PyPI/GitHub 2026-12-15 (Release run `49609600410`; last observed as Auto-Release `0.4.0` on the public listing); **v0.3.0** published 2026-12-15 (Release run `49572479904`; observed as Auto-Release `0.3.0`); **v0.2.1** published 2026-12-15 from build test `01a27953-8d15-7d5e-aefb-3af2a463a609` at commit `43b67dbd7b0a40cdbd76192792d446b178fd6c83` (39.2s, success; 254 documents / 1,855 chunks / 135 boss records, RePoE `1.0.0.4`); Dockerfile **Pinned commit SHA** cleared so Auto-Releases use the latest synchronized commit. Earlier Auto-Release `0.2.2` was also observed.
- Claimed as `alikula37`; categories Games & Gamification, RAG Systems, Search; thumbnail uploaded (`assets/icon.png`).
- Release **v0.1.3** published from build test `01a2766f-557e-78e0-9f34-d525d41b92f7` at commit `512fe8a` (1m 11.4s, status success) — Turkish localization for `get_boss_guide` (`summary_text`, missing-field labels, hints/notes follow `locale="tr"`; structured keys/source-language wiki passages stay for citation), plus updated instructions/prompts for client-side translation. Verified in Try in Browser sandbox: Tools (10), Resources (3), Prompts (4); `get_boss_guide("Jamanra, the Abomination", locale="tr")` returned `summary_text: "Jamanra, the Abomination (akt bossu) | akt: 2. Perde | konum: The Dreadnought | hasar türleri: yıldırım, fiziksel | direnç/zayıflık: ateş 30%; yıldırım 30%; fiziksel 30%; soğuk -30% (zayıflık) | yetenek kaydı: 14 | yapılandırılmış veri yok: fazlar, hazırlık önerileri (kanıt pasajlarına bakın) | kanıt: 5 pasaj"`.
- Previous releases: **v0.1.2** (`bf4ef7a`, 52.9s, test `01a2763f-cdb9-7ed1-9b3a-fd574400e3b1`) — boss/encounter expansion, `get_boss_guide` (10th tool), refresh/staleness system, section-aware retrieval; **v0.1.1** (`36d35ae`, first verified container); **v0.1.0** (auto-generated from Glama's inferred `uv sync` spec, superseded).
- Verified in **Try in Browser** (Glama MCP Inspector sandbox): v0.1.2 returned 10 tools / 3 resources / 4 prompts, `get_data_status` with 252 documents / 1,841 chunks / 133 structured boss records and `freshness`, and `get_boss_guide("Count Geonor")` with revision-cited evidence; v0.1.3 additionally verified Turkish-localized `get_boss_guide("Jamanra, the Abomination", locale="tr")` in the sandbox. Tool calls seed Glama's "recent usage" signal.
- Discovery score **92%**; the last TDQS check (v0.4.1, 10 tools) averaged **4.6/5** with **10/10 tools graded A** (get_boss_guide 4.9, get_entry 4.9, get_mod_pool 4.7, search_game_data 4.7, parse_item 4.6, get_data_status 4.6, manage_build_profile 4.5, compare_items 4.3, search_knowledge 4.3, explain_item 4.2); Server Coherence A; License A. TDQS for the 13-tool v0.5.0 surface (including `generate_trade_query`, `evaluate_merchant_value`, `suggest_crafting_path`) has not been re-run.
- Hosted **Deploy** (public page button) goes to Glama's workspace subscription page, so hosting was not purchased; the release, listing and sandbox inspector work without it.
- After each release the repository is re-synced so Glama's README/headCommit reflect `main`; pinned commit SHAs are used in the build form to test a fresh push before the sync worker catches up.
- Glama hosting remains an ephemeral Try in Browser demo (no paid workspace plan); the local UI (`exile-mentor ui`) is the non-technical local entry point and PyPI is the distribution channel.

## How the container works

Glama's release builder **generates its own container image** from the admin form: it starts from `debian:trixie-slim`, installs Node (for `mcp-proxy`), `uv` and the requested Python version, clones the repository into `/app`, runs the build steps and wraps the CMD with `mcp-proxy --`. The repository `Dockerfile` is for local/self-hosted use and is not what Glama builds.

Both routes run the same commands at build time:

- `fetch-data` → the RePoE export current at build time (the bundled manifest was refreshed against `1.0.0.5.3` on 2026-12-22; later builds follow `master`)
- `build-db` → SQLite data kernel + bundled Turkish names / mod templates
- `build-knowledge --no-embeddings --offline` → the lexical-only PoE2 Wiki (from the bundled `wiki_snapshot.json`) + glossary corpus in FTS5 mode. `--offline` avoids calling the PoE2 Wiki API during image builds; Glama's builder network receives HTTP 403 from `poe2wiki.net`. With the bundled 2026-12-22 snapshot this is 274 documents / 2,082 chunks / 141 structured boss records; the Glama container intentionally does not run dense embedding or reranker models.

The `[rag]` extra (LanceDB + ONNX embedders) is not installed in either container, so `search_knowledge` reports `mode="lexical_only"`, `explain_item` attaches BM25 evidence, and the image needs no ONNX model download, no API key and no outbound network at runtime.

Local run (stdio):

```powershell
docker build -t exile-mentor-mcp .
docker run --rm -i exile-mentor-mcp
```

## Glama build spec (Admin → Dockerfile)

Glama's form fields map to:

| Field | Value |
| --- | --- |
| Base image | `debian:trixie-slim` |
| Node.js version | `24` (only runs `mcp-proxy`) |
| Python version | `3.12` (Glama's `uv`-installed Python is PEP 668 externally managed and its `bin/` is not on `PATH`, hence the explicit venv and absolute paths) |
| Build steps | `["uv venv /opt/venv --python /usr/local/bin/python && uv pip install --python /opt/venv/bin/python --no-cache-dir .", "/opt/venv/bin/exile-mentor fetch-data && /opt/venv/bin/exile-mentor build-db && /opt/venv/bin/exile-mentor build-knowledge --no-embeddings --offline"]` |
| CMD arguments | `["/opt/venv/bin/exile-mentor", "mcp"]` — Glama generates `CMD ["mcp-proxy","--","/opt/venv/bin/exile-mentor","mcp"]` |
| Environment variables JSON schema | the two optional variables (`EXILE_MENTOR_DATA_DIR`, `EXILE_MENTOR_EMBEDDING_MODEL`), `required: []` — no credentials needed |
| Placeholder parameters | `{}` — **do not** accept Glama's inferred `{"EXILE_MENTOR_DATA_DIR": "/app"}`: build steps and runtime must share the same default data dir (`/root/.local/share/exile-mentor`), which `/app` does not point to |
| Pinned commit SHA | empty to build the latest synced `main` HEAD, or a specific commit SHA to test a fresh push before syncing |
| Diagnostic files | empty |

The server speaks MCP over stdio; `mcp-proxy` exposes it to Glama's test harness and gateway. Build steps and runtime run as the same user, so the prebuilt databases persist into the runtime image.

## Release steps

1. Claim the listing (GitHub sign-in as a maintainer listed in `glama.json`; the admin pages become available as soon as the account matches).
2. Admin → Repository: **Sync Server**; the sync worker picks up requests within a few minutes and fills `headCommit`. Pushing commits also triggers rescans.
3. Admin → Dockerfile: fill the build spec above and click **Build** (or **Build & Release**). The build test builds the container image, starts the server and introspects it.
4. When the test succeeds, **Make Release** → version (bump it if a previous auto-generated release exists) → **Create & Publish Release**.
5. Verify the Schema tab lists the **13 tools**, 3 resources and 4 prompts; TDQS evaluation is queued after release.
6. Optionally click **Deploy Server** to host the server on Glama's gateway.

### v0.6.0 release checklist (manual, after GitHub tag + PyPI)

1. Confirm PyPI `0.6.0` and GitHub release `v0.6.0` have the wheel/sdist plus `exile-mentor-data-0.6.0.zip` and `.sha256`; confirm Actions CI is green. (All verified 2026-12-23: Release run `51178136228`, CI run `51178126720`, Pages run `51178126780`; data pack 18,632,758 bytes, sha256 `6d367fc518e656c2a8006d50dac66a6b3c9bfe725d35dd686325b8c2beac7dd2`.)
2. Glama Admin → Repository: **Sync Server** (or wait for the push rescan) so `headCommit` points at the v0.6.0 tag commit / current `main`.
3. Admin → Dockerfile: keep the same build spec (Python 3.12, `pip install .`, `fetch-data`, `build-db`, `build-knowledge --no-embeddings --offline`). **Keep Pinned commit SHA cleared** so Auto-Release builds the release commit; run **Build** on the new commit to verify it, then **Make Release** → version `0.6.0` (or let Auto-Release publish it) and confirm the release's "View build test" points at the new commit.
4. Verify in **Try in Browser**: Tools (**13**), Resources (3), Prompts (4); `get_data_status` reports the built RePoE version (expected `1.0.0.5.3` for this snapshot), knowledge `lexical_only` (274 documents / 2,082 chunks / 141 bosses); `get_boss_guide("Jamanra, the Abomination", locale="tr")` returns the Turkish summary plus `coverage`, `preparation` (`wiki_stated`/`derived_only`/`missing`) and labelled `derived_advice` alongside cited evidence. Note the sandbox is ephemeral and only exposes raw tool JSON.
5. Update this file and the README status line with the new release/build-test id/date; optionally re-run TDQS for all 13 tools.

### v0.5.0 release checklist (historical, completed 2026-12-22)

1. Confirm PyPI `0.5.0` and GitHub release `v0.5.0` have the wheel/sdist plus `exile-mentor-data-0.5.0.zip` and `.sha256`; confirm Actions CI is green. (All verified 2026-12-22: Release run `51005118723`, CI run `51005091609`.)
2. Glama Admin → Repository: **Sync Server** (or wait for the push rescan) so `headCommit` points at the v0.5.0 tag commit / current `main`.
3. Admin → Dockerfile: keep the same build spec (Python 3.12, `pip install .`, `fetch-data`, `build-db`, `build-knowledge --no-embeddings --offline`). **Keep Pinned commit SHA cleared** so Auto-Release builds the release commit (the 0.2.0 incident was caused by a stale pin); run **Build** on the new commit to verify it, then **Make Release** → version `0.5.0` (or let Auto-Release publish it) and confirm the release's "View build test" points at the new commit.
4. Verify in **Try in Browser**: Tools (**13**), Resources (3), Prompts (4); `get_data_status` reports the built RePoE version (expected `1.0.0.5.3` for this snapshot), knowledge `lexical_only` (271 documents / 1,923 chunks / 138 bosses); `get_boss_guide("Jamanra, the Abomination", locale="tr")` returns the Turkish summary plus `coverage`, `preparation` (`wiki_stated`/`derived_only`/`missing`) and labelled `derived_advice` alongside cited evidence. Note the sandbox is ephemeral and only exposes raw tool JSON.
5. Update this file and the README status line with the new release/build-test id/date; optionally re-run TDQS for all 13 tools.

## Local tooling notes

- `glama.json` at the repository root names `alikula37` as maintainer (`https://glama.ai/mcp/schemas/server.json`).
- The listing thumbnail is `assets/icon.png` (rendered from `assets/icon.svg`).
- The server has **13 tools** (within the 3–15 TDQS sweet spot), consistent `verb_noun` naming, read-only annotations on data tools and a destructive annotation on the local-profile tool. The three v0.5.0 tools (`generate_trade_query`, `evaluate_merchant_value`, `suggest_crafting_path`) are offline and deterministic, with no price/DPS claims.
- `exile-mentor setup` uses the GitHub release data pack (`exile-mentor-data-*.zip` + matching `.sha256`); the Glama container keeps building from source with the bundled snapshot so it does not depend on a data-pack asset.
