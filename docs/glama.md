# Glama listing and release runbook

Listing: <https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp>

## Current state (2026-12-14)

- Claimed as `alikula37`; categories Games & Gamification, RAG Systems, Search; thumbnail uploaded (`assets/icon.png`).
- Release **v0.1.3** published from build test `01a2766f-557e-78e0-9f34-d525d41b92f7` at commit `512fe8a` (1m 11.4s, status success) — Turkish localization for `get_boss_guide` (`summary_text`, missing-field labels, hints/notes follow `locale="tr"`; structured keys/source-language wiki passages stay for citation), plus updated instructions/prompts for client-side translation. Verified in Try in Browser sandbox: Tools (10), Resources (3), Prompts (4); `get_boss_guide("Jamanra, the Abomination", locale="tr")` returned `summary_text: "Jamanra, the Abomination (akt bossu) | akt: 2. Perde | konum: The Dreadnought | hasar türleri: yıldırım, fiziksel | direnç/zayıflık: ateş 30%; yıldırım 30%; fiziksel 30%; soğuk -30% (zayıflık) | yetenek kaydı: 14 | yapılandırılmış veri yok: fazlar, hazırlık önerileri (kanıt pasajlarına bakın) | kanıt: 5 pasaj"`.
- Previous releases: **v0.1.2** (`bf4ef7a`, 52.9s, test `01a2763f-cdb9-7ed1-9b3a-fd574400e3b1`) — boss/encounter expansion, `get_boss_guide` (10th tool), refresh/staleness system, section-aware retrieval; **v0.1.1** (`36d35ae`, first verified container); **v0.1.0** (auto-generated from Glama's inferred `uv sync` spec, superseded).
- Verified in **Try in Browser** (Glama MCP Inspector sandbox): v0.1.2 returned 10 tools / 3 resources / 4 prompts, `get_data_status` with 252 documents / 1,841 chunks / 133 structured boss records and `freshness`, and `get_boss_guide("Count Geonor")` with revision-cited evidence; v0.1.3 additionally verified Turkish-localized `get_boss_guide("Jamanra, the Abomination", locale="tr")` in the sandbox. Tool calls seed Glama's "recent usage" signal.
- Discovery score **92%**; TDQS **4.6/5** average across **10/10 tools graded A** (get_boss_guide 4.9, get_entry 4.9, get_mod_pool 4.7, search_game_data 4.7, parse_item 4.6, get_data_status 4.6, manage_build_profile 4.5, compare_items 4.3, search_knowledge 4.3, explain_item 4.2); Server Coherence A; License A.
- Hosted **Deploy** (public page button) goes to Glama's workspace subscription page, so hosting was not purchased; the release, listing and sandbox inspector work without it.
- After each release the repository is re-synced so Glama's README/headCommit reflect `main`; pinned commit SHAs are used in the build form to test a fresh push before the sync worker catches up.

## How the container works

Glama's release builder **generates its own container image** from the admin form: it starts from `debian:trixie-slim`, installs Node (for `mcp-proxy`), `uv` and the requested Python version, clones the repository into `/app`, runs the build steps and wraps the CMD with `mcp-proxy --`. The repository `Dockerfile` is for local/self-hosted use and is not what Glama builds.

Both routes run the same commands at build time:

- `fetch-data` → RePoE `1.0.0.3.3` (cached under the data dir)
- `build-db` → SQLite data kernel + bundled Turkish names / mod templates
- `build-knowledge --no-embeddings --offline` → PoE2 Wiki (from the bundled `wiki_snapshot.json`) + glossary corpus in lexical FTS5 mode. `--offline` avoids calling the PoE2 Wiki API during image builds; Glama's builder network receives HTTP 403 from `poe2wiki.net`.

The `[rag]` extra (LanceDB + ONNX `multilingual-e5-small`) is not installed in either container, so `search_knowledge` reports `mode="lexical_only"`, `explain_item` attaches BM25 evidence, and the image needs no ONNX model download, no API key and no outbound network at runtime.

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
5. Verify the Schema tab lists the 9 tools, resources and prompts; TDQS evaluation is queued after release.
6. Optionally click **Deploy Server** to host the server on Glama's gateway.

## Local tooling notes

- `glama.json` at the repository root names `alikula37` as maintainer (`https://glama.ai/mcp/schemas/server.json`).
- The listing thumbnail is `assets/icon.png` (rendered from `assets/icon.svg`).
- The server has 9 tools (within the 3–15 TDQS sweet spot), consistent `verb_noun` naming, read-only annotations on data tools and a destructive annotation on the local-profile tool.
