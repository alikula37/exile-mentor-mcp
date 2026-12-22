# syntax=docker/dockerfile:1
# ExileMentor MCP — stdio container image for Glama inspection / releases and local use.
# The server speaks MCP over stdio in the foreground (no TTY, no inbound port);
# Glama supplies its Streamable HTTP gateway when deployed.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    EXILE_MENTOR_DATA_DIR=/data

WORKDIR /app

COPY pyproject.toml README.md LICENSE NOTICE.md ./
COPY src ./src

# Core install only (no [rag] extra): no ONNX model download, lexical knowledge mode.
# Data kernel (the RePoE export current at build time; 1.0.0.5.3 for the
# 2026-12-19 manifest) and the lexical wiki + glossary corpus are prebuilt so
# every tool works offline inside the container.
RUN pip install . \
    && useradd --create-home --uid 10001 mentor \
    && mkdir -p /data \
    && chown -R mentor:mentor /data \
    && su mentor -s /bin/sh -c "exile-mentor fetch-data && exile-mentor build-db && exile-mentor build-knowledge --no-embeddings --offline"

USER mentor

CMD ["exile-mentor", "mcp"]
