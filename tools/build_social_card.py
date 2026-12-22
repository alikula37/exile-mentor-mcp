"""Render the social preview cards from ``tools/social_card.html``.

Outputs (both PNG, 1.91:1):
  * ``site/assets/og-card.png``      — 1200x630, used by Open Graph / Twitter meta tags
  * ``assets/social-preview.png``    — 1280x640, for GitHub Settings -> Social preview

Uses an installed Chrome or Edge in headless mode (no extra Python dependency).
Run from the repository root::

    python tools/build_social_card.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "social_card.html"
TARGETS = (
    (ROOT / "site" / "assets" / "og-card.png", 1200, 630),
    (ROOT / "assets" / "social-preview.png", 1280, 640),
)

CANDIDATES = (
    os.environ.get("CHROME_PATH", ""),
    shutil.which("chrome") or "",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("msedge") or "",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)


def find_browser() -> str:
    for candidate in CANDIDATES:
        if candidate and Path(candidate).exists():
            return candidate
    raise SystemExit(
        "Chrome or Edge was not found. Set CHROME_PATH to a Chromium-based browser executable."
    )


def render(browser: str, out: Path, width: int, height: int) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    url = SOURCE.as_uri()
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--window-size={width},{height}",
        f"--screenshot={out}",
        "--virtual-time-budget=3000",
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0 or not out.exists():
        sys.stderr.write(result.stdout + "\n" + result.stderr + "\n")
        raise SystemExit(f"failed to render {out} (exit {result.returncode})")
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size} bytes, {width}x{height})")


def main() -> None:
    browser = find_browser()
    for out, width, height in TARGETS:
        render(browser, out, width, height)


if __name__ == "__main__":
    main()
