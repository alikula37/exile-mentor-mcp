"""Guards for GitHub Pages sharing assets and meta tags."""

from __future__ import annotations

import json
import re
import struct
from pathlib import Path

from exile_mentor import __version__

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
INDEX = (SITE / "index.html").read_text(encoding="utf-8")


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a PNG"
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def test_social_cards_exist_with_expected_sizes() -> None:
    assert _png_size(SITE / "assets" / "og-card.png") == (1200, 630)
    assert _png_size(ROOT / "assets" / "social-preview.png") == (1200, 630)


def test_original_motif_assets_exist_and_are_referenced() -> None:
    expected = (
        "motif-atlas.svg",
        "motif-sigil.svg",
        "motif-flask.svg",
        "motif-corner.svg",
        "socket-amber.svg",
        "socket-azure.svg",
        "socket-jade.svg",
        "texture-grain.svg",
        "rag-pipeline.svg",
    )
    for name in expected:
        path = SITE / "assets" / "motifs" / name
        assert path.exists(), f"missing motif asset {name}"
        assert path.read_text(encoding="utf-8").lstrip().startswith("<svg"), name
        assert name in INDEX, f"{name} is not referenced by site/index.html"
    # both language panels carry the decorative hero atlas and three step sockets
    assert INDEX.count('class="hero-atlas"') == 2
    assert INDEX.count('class="n socket"') == 6
    assert INDEX.count('class="pack-flask"') == 2


def test_original_icon_assets_exist_and_key_placements() -> None:
    icons = (
        "scroll-item",
        "boss-skull",
        "book-lens",
        "trade-scales",
        "build-rune",
        "hourglass",
        "try-chest",
        "medal-gem",
        "gem-cluster",
        "quill-scroll",
        "chart-scroll",
        "shield-check",
        "lantern",
    )
    for name in icons:
        path = SITE / "assets" / "icons" / f"{name}.svg"
        assert path.exists(), f"missing icon asset {name}"
        assert path.read_text(encoding="utf-8").lstrip().startswith("<svg"), name
        assert f"assets/icons/{name}.svg" in INDEX, f"{name} is not referenced by site/index.html"
    # optional alternate mark stays in the kit (not rendered by default)
    assert (SITE / "assets" / "icons" / "anvil.svg").exists()
    # one collapsed Try hub per language, three nested panels each, six icon tool cards each
    assert INDEX.count('class="try-hub"') == 2
    assert INDEX.count('data-try-panel="items"') == 2
    assert INDEX.count('data-try-panel="bosses"') == 2
    assert INDEX.count('data-try-panel="tools"') == 2
    assert INDEX.count('class="ic-tile ic-tile--38"') == 12
    assert INDEX.count('class="score-h"') == 4
    assert "data-focus-demo" not in INDEX


def test_rag_showcase_is_always_open_with_pipeline_diagram() -> None:
    assert INDEX.count('class="rag-band reveal"') == 2
    assert INDEX.count('class="rag-visual" data-rag-diagram') == 2
    assert INDEX.count("assets/motifs/rag-pipeline.svg") == 2
    assert (SITE / "assets" / "motifs" / "rag-pipeline.svg").exists()
    # the hybrid-search showcase is directly visible: no <details> left in either install section
    en = INDEX.split('id="quickstart-en"', 1)[1].split('id="scoreboard-en"', 1)[0]
    tr = INDEX.split('id="quickstart-tr"', 1)[1].split('id="scoreboard-tr"', 1)[0]
    for block in (en, tr):
        assert "<details" not in block
        assert 'class="rag-band reveal"' in block
        assert "rag-pipeline.svg" in block
        assert "lic-rows" in block


def test_landing_opens_in_english_by_default() -> None:
    # no browser-language sniffing and no stored override: `/` always boots in English
    assert "navigator.language" not in INDEX
    assert "STORAGE_KEY" not in INDEX
    assert "localStorage" not in INDEX
    assert 'var initial = fromUrl ? normalize(fromUrl) : (hashTry ? hashTry.lang : "en");' in INDEX
    # Turkish stays reachable via the language switch and explicit links
    assert 'data-lang="tr"' in INDEX
    assert 'hreflang="tr" href="https://alikula37.github.io/exile-mentor-mcp/?lang=tr"' in INDEX


def test_index_html_has_social_meta_and_structured_data() -> None:
    assert (
        'property="og:image" content="https://alikula37.github.io/exile-mentor-mcp/assets/og-card.png'
        in INDEX
    )
    assert 'property="og:image:width" content="1200"' in INDEX
    assert 'property="og:image:height" content="630"' in INDEX
    assert 'name="twitter:card" content="summary_large_image"' in INDEX
    assert 'name="twitter:image"' in INDEX
    assert 'rel="canonical"' in INDEX
    assert 'hreflang="en"' in INDEX and 'hreflang="tr"' in INDEX
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', INDEX, re.S)
    assert len(blocks) == 1
    graph = json.loads(blocks[0])["@graph"]
    by_type = {node["@type"]: node for node in graph}
    assert {"WebSite", "SoftwareApplication", "FAQPage"} <= set(by_type)
    assert by_type["SoftwareApplication"]["softwareVersion"] == __version__
    assert f"v{__version__}" in INDEX
    assert len(by_type["FAQPage"]["mainEntity"]) == 6


def test_share_rows_cover_both_languages() -> None:
    assert INDEX.count("data-share-row>") == 2
    assert INDEX.count('class="share-btn" data-share="copy"') == 2
    assert INDEX.count('class="share-btn" data-share="x"') == 2
    assert INDEX.count('data-install-pill="pipx install exile-mentor-mcp"') == 2
