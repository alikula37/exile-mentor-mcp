# Glama listing and release runbook

Listing: <https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp>

## Current state (2026-12-14)

- Claimed as `alikula37`; categories Games & Gamification, RAG Systems, Search; thumbnail uploaded (`assets/icon.png`).
- Release **v0.1.1** published from build test `01a275f6-b3a8-759a-8216-430fbaf6af7b` at commit `36d35ae` (25.4s, status success). An earlier auto-generated v0.1.0 (from Glama's inferred `uv sync` spec) is superseded by v0.1.1.
- Verified in **Try in Browser** (Glama MCP Inspector sandbox): the instance listed Tools (9), Resources (3), Prompts (3), and executing `get_data_status` returned `ready=true`, data `1.0.0.3.3`, knowledge `lexical_only` with 124 documents / 1,015 chunks. This also seeds Glama's "recent usage" signal.
- Discovery score 83%; Server Coherence A (Disambiguation 4/5, Naming Consistency 5/5, Tool Count 5/5, Completeness 4/5); Tool Definition Quality A (avg 4.5/5); License A; Maintenance B. TDQS per-tool ratings are queued.
- Hosted **Deploy** (public page button) goes to Glama's workspace subscription page, so hosting was not purchased; the release, listing and sandbox inspector work without it.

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
