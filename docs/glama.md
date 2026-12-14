# Glama listing and release runbook

Listing: <https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp>

## How the container works

- `Dockerfile` builds a stdio MCP server image: `CMD ["exile-mentor", "mcp"]`.
- During the image build it runs `fetch-data`, `build-db` (RePoE `1.0.0.3.3` + bundled Turkish names/mod templates) and `build-knowledge --no-embeddings` (PoE2 Wiki + glossary corpus in lexical FTS5 mode). The `[rag]` extra is not installed in the image, so `search_knowledge` reports `mode="lexical_only"` and `explain_item` attaches BM25 evidence without ONNX/LanceDB.
- Local run (stdio):

```powershell
docker build -t exile-mentor-mcp .
docker run --rm -i exile-mentor-mcp
```

## Glama build spec (Admin → Dockerfile)

- Build steps: `["pip install ."]` — already performed inside the `Dockerfile`, so when Glama builds from the `Dockerfile` leave the steps empty or repeat only lightweight checks.
- CMD arguments: `["exile-mentor", "mcp"]`
- Environment variables schema: none required (`EXILE_MENTOR_DATA_DIR=/data` is set in the image; optional `EXILE_MENTOR_EMBEDDING_MODEL` only applies to the `[rag]` extra).
- No TTY, no inbound port — Glama supplies the Streamable HTTP gateway.

## Release steps

1. Claim the listing (GitHub sign-in as a maintainer listed in `glama.json`).
2. Admin → Dockerfile: configure the build spec above and click **Deploy** (build test).
3. When the test succeeds, **Make Release** → version (e.g. `0.1.0`) → **Create & Publish Release**.
4. Verify the Schema tab lists the 9 tools, the resources and prompts, and the TDQS score.

## Local tooling notes

- `glama.json` at the repository root names `alikula37` as maintainer (`https://glama.ai/mcp/schemas/server.json`).
- The server has 9 tools (within the 3–15 TDQS sweet spot), consistent `verb_noun` naming, read-only annotations on data tools and a destructive annotation on the local-profile tool.
