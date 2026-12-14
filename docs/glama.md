# Glama listing and release runbook

Listing: <https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp>

## How the container works

Glama's release builder **generates its own container image** from the admin form (it clones the repository into `/app`, runs the build steps and wraps the CMD with `mcp-proxy --`). The repository `Dockerfile` is for local/self-hosted use and is not what Glama builds.

Both routes run the same commands at build time:

- `fetch-data` → RePoE `1.0.0.3.3` (cached under the data dir)
- `build-db` → SQLite data kernel + bundled Turkish names / mod templates
- `build-knowledge --no-embeddings` → PoE2 Wiki + glossary corpus in lexical FTS5 mode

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
| Python version | `3.12` |
| Base image | default (`debian:trixie-slim`) |
| Build steps | `["pip install --no-cache-dir .", "exile-mentor fetch-data && exile-mentor build-db && exile-mentor build-knowledge --no-embeddings"]` |
| CMD arguments | `["exile-mentor", "mcp"]` |
| Environment variables schema | default empty object (`{"properties":{},"required":[],"type":"object"}`) — no credentials or env vars required |
| Placeholder parameters | `{}` |
| Pinned commit SHA | empty (build current `main` HEAD after syncing the repository) |

The generated command is `mcp-proxy -- exile-mentor mcp`; the server speaks MCP over stdio and Glama supplies the Streamable HTTP gateway. Build steps and runtime share the same container user and default data dir, so the prebuilt databases persist into the runtime image.

## Release steps

1. Claim the listing (GitHub sign-in as a maintainer listed in `glama.json`; the admin pages become available as soon as the account matches).
2. Admin → Repository: **Sync Server**; wait until the repository page shows the current `main` commit (`headCommit`).
3. Admin → Dockerfile: fill the build spec above and click **Deploy** (build test).
4. When the test succeeds, **Make Release** → version (e.g. `0.1.0`) → **Create & Publish Release**.
5. Verify the Schema tab lists the 9 tools, the resources and prompts, and the TDQS evaluation is queued/completed.
6. Optionally click **Deploy Server** to host the server on Glama's gateway.

## Local tooling notes

- `glama.json` at the repository root names `alikula37` as maintainer (`https://glama.ai/mcp/schemas/server.json`).
- The listing thumbnail is `assets/icon.png` (rendered from `assets/icon.svg`).
- The server has 9 tools (within the 3–15 TDQS sweet spot), consistent `verb_noun` naming, read-only annotations on data tools and a destructive annotation on the local-profile tool.
