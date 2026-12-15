# Security policy

## Supported versions

We support the latest released minor version (`0.2.x` during the public beta) with
security fixes. Older versions may receive fixes when practical.

## Reporting a vulnerability

Please **do not open a public issue** for a vulnerability that could expose users.
Use GitHub's private vulnerability reporting:

<https://github.com/alikula37/exile-mentor-mcp/security/advisories/new>

Include the affected version, platform, reproduction steps, and impact. We will
acknowledge reports as soon as possible and coordinate a fix/release.

## Scope and design

- All MCP data tools are read-only; only `manage_build_profile` writes a local
  `profiles.json` under the configured data directory.
- No game-memory reading, input automation, botting, or login-token handling.
- No network access from MCP tools at runtime. Network is used only by explicit CLI
  build/refresh commands and the optional MCP client.
- The local UI binds to `127.0.0.1` by default and has no authentication; do not expose
  it to untrusted networks without a reverse proxy/auth layer.
- Data licenses and third-party attribution are documented in `NOTICE.md`; code is MIT
  while bundled wiki/poe2db-derived data is CC BY-NC-SA 3.0 (non-commercial).

## Secrets

Never commit API keys, tokens, cookies, or user data. The release workflow publishes to
PyPI via OIDC Trusted Publishing (no long-lived PyPI token). Optional automation tokens
belong in GitHub repository secrets.
