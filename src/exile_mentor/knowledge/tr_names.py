"""Turkish base-item, unique and gem names harvested from poe2db's Turkish pages.

poe2db renders the official Turkish game-localization strings on its ``/tr/``
class pages (for example ``Altın Yüzüğü`` for Gold Ring, ``Perandus Mührü`` for
Perandus Seal). ``exile-mentor fetch-tr-names`` downloads those public wiki
pages, extracts ``(kind, slug, tr_name, tr_base)`` rows and writes a TSV that is
bundled with the package (``knowledge/data/tr_names.tsv``).

Attribution / license: derived from poe2db.tw Turkish pages (wiki content
CC BY-NC-SA 3.0; underlying game strings © Grinding Gear Games). Kept in its
own attributed data file; the rest of ExileMentor is MIT.
"""

from __future__ import annotations

import html as htmlmod
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

import httpx

from exile_mentor.config import Paths
from exile_mentor.knowledge.glossary import _tokens, fold

POEDB_BASE_URL = "https://poe2db.tw/tr/"
USER_AGENT = "exile-mentor-mcp/0.1 (+https://github.com/alikula37/exile-mentor-mcp)"
TR_NAMES_PATH = Path(__file__).parent / "data" / "tr_names.tsv"
TR_NAMES_LICENSE = "CC BY-NC-SA 3.0 (poe2db.tw wiki pages; game strings (c) Grinding Gear Games)"
TR_NAMES_ATTRIBUTION = "poe2db.tw /tr/ pages (official Turkish localization strings)"

#: Equipment, jewellery, flask, jewel and currency-like class pages (whiteitem + item_currency anchors).
BASE_PAGES: tuple[str, ...] = (
    "Claws", "Daggers", "Wands", "One_Hand_Swords", "One_Hand_Axes", "One_Hand_Maces",
    "Sceptres", "Spears", "Flails", "Bows", "Staves", "Two_Hand_Swords", "Two_Hand_Axes",
    "Two_Hand_Maces", "Quarterstaves", "Crossbows", "Traps", "Talismans", "Quivers",
    "Tower_Shields", "Targes", "Bucklers", "Crest_Shields", "Foci", "Gloves", "Boots",
    "Body_Armours", "Helmets", "Amulets", "Rings", "Belts", "Flasks", "Life_Flasks",
    "Mana_Flasks", "Charms", "Jewels", "Stackable_Currency", "Waystones", "Tablet", "Relics",
    "Omen", "Essence", "Augment", "Splinter", "Catalysts", "Liquid_Emotions", "Incubators",
    "Inscribed_Ultimatum", "Trial_Coins", "Pinnacle_Keys", "Map_Fragments", "Vault_Keys",
    "Uncut_Skill_Gems", "Uncut_Support_Gems", "Uncut_Spirit_Gems", "Lineage_Supports",
)
GEM_PAGES: tuple[str, ...] = ("Skill_Gems", "Support_Gems", "Spirit_Gems", "Lineage_Supports")
UNIQUE_PAGES: tuple[str, ...] = ("Unique_item",)

_ANCHOR_RE = re.compile(r'<a\b([^>]*?)href="([^"]+)"([^>]*)>(.*?)</a>', re.DOTALL)
_GEM_CLASS_RE = re.compile(r'class="[^"]*\bgem(?:item|_red|_blue|_green)\b')
_CURRENCY_CLASS_RE = re.compile(r'class="[^"]*\bitem_currency\b')
_UNIQUE_SPAN_RE = re.compile(
    r'<span class="uniqueName">(.*?)</span>\s*<span class="uniqueTypeLine">(.*?)</span>', re.DOTALL
)


@dataclass(frozen=True)
class TrNameEntry:
    kind: str  # base_item | currency | gem | unique
    slug: str
    tr_name: str
    tr_base: str = ""
    href: str = ""  # original poe2db page slug (case/punctuation preserved)


@dataclass(frozen=True)
class TrHarvestSummary:
    rows: int
    pages_fetched: int
    pages_cached: int
    pages_failed: tuple[str, ...]
    counts: dict[str, int]
    duration_s: float
    extra_gem_pages: int = 0
    extra_gems_resolved: int = 0
    gem_failures: tuple[str, ...] = ()


#: Gem names that are clearly placeholders / legacy entries and are not worth fetching.
_SKIP_GEM_RE = re.compile(r"\[|UNUSED|DNT|OLD|Test", re.IGNORECASE)
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)


def poedb_page_slug(name: str) -> str:
    """poe2db page URL slug for an English entity name (keeps accents and case)."""
    return name.replace("\u2019", "").replace("'", "").strip().replace(" ", "_")


def title_from_html(html: str) -> str | None:
    match = _TITLE_RE.search(html or "")
    if not match:
        return None
    return htmlmod.unescape(match.group(1)).strip()


def slugify(name: str | None) -> str:
    """Slug form used to align poe2db hrefs with RePoE English names."""
    value = htmlmod.unescape(name or "").replace("\u2019", "").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def _href_tail(href: str) -> str:
    return unquote(href.split("#")[0].split("?")[0]).rstrip("/").split("/")[-1]


def _href_slug(href: str) -> str:
    return slugify(_href_tail(href))


def _anchor_text(inner: str) -> str:
    text = htmlmod.unescape(re.sub(r"<[^>]+>", " ", inner))
    return re.sub(r"\s+", " ", text).strip()


def parse_base_page(html: str) -> dict[str, TrNameEntry]:
    """Extract base items (``whiteitem``) and currencies (``item_currency``) from a class page."""
    found: dict[str, TrNameEntry] = {}
    for match in _ANCHOR_RE.finditer(html):
        pre, href, post, inner = match.groups()
        classes = pre + post
        kind: str | None = None
        if "whiteitem" in classes:
            kind = "base_item"
        elif _CURRENCY_CLASS_RE.search(classes):
            kind = "currency"
        if kind is None:
            continue
        text = _anchor_text(inner)
        slug = _href_slug(href)
        if not text or not slug or slug in found:
            continue
        found[slug] = TrNameEntry(kind=kind, slug=slug, tr_name=text, href=_href_tail(href))
    return found


def parse_gem_page(html: str) -> dict[str, TrNameEntry]:
    found: dict[str, TrNameEntry] = {}
    for match in _ANCHOR_RE.finditer(html):
        pre, href, post, inner = match.groups()
        if not _GEM_CLASS_RE.search(pre + post):
            continue
        text = _anchor_text(inner)
        slug = _href_slug(href)
        if not text or not slug or slug in found:
            continue
        found[slug] = TrNameEntry(kind="gem", slug=slug, tr_name=text, href=_href_tail(href))
    return found


def parse_unique_page(html: str) -> dict[str, TrNameEntry]:
    found: dict[str, TrNameEntry] = {}
    for match in _UNIQUE_SPAN_RE.finditer(html):
        tr_name = _anchor_text(match.group(1))
        tr_base = _anchor_text(match.group(2))
        start = html.rfind('href="/tr/', 0, match.start())
        if start < 0:
            continue
        href = html[start + 6 : html.find('"', start + 6)]
        slug = _href_slug(href)
        if not slug or not tr_name or slug in found:
            continue
        found[slug] = TrNameEntry(
            kind="unique", slug=slug, tr_name=tr_name, tr_base=tr_base, href=_href_tail(href)
        )
    return found


# --------------------------------------------------------------------------- harvesting


def _cache_path(paths: Paths, page: str) -> Path:
    return paths.root / "raw" / "poedb" / f"tr_{page}.html"


def _get_page(
    client: httpx.Client,
    paths: Paths,
    page: str,
    *,
    refresh: bool,
    stats: dict[str, Any],
) -> str | None:
    cache = _cache_path(paths, page)
    if cache.exists() and cache.stat().st_size > 2000 and not refresh:
        stats["cached"] += 1
        return cache.read_text(encoding="utf-8")
    try:
        response = client.get(POEDB_BASE_URL + page)
    except httpx.HTTPError:
        stats["failed"].append(page)
        return None
    if response.status_code != 200 or len(response.content) < 2000:
        stats["failed"].append(page)
        return None
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(response.text, encoding="utf-8")
    stats["fetched"] += 1
    return response.text


def harvest_tr_names(
    paths: Paths,
    *,
    client: httpx.Client | None = None,
    progress: Callable[[str], None] | None = None,
    refresh: bool = False,
    conn: Any | None = None,
) -> tuple[list[TrNameEntry], TrHarvestSummary]:
    """Download poe2db /tr/ pages (cached locally) and return extracted name rows.

    When ``conn`` (the game-data SQLite connection) is given, gems still uncovered
    after the listing pages (for example new 1.0 ascendancy or companion gems that
    poe2db's gem index pages do not list) are resolved one by one from their
    individual ``/tr/<Gem_Name>`` page titles. Placeholder names (DNT/UNUSED/OLD/
    Test) are skipped.
    """
    notify = progress or (lambda _msg: None)
    started = time.perf_counter()
    own = client is None
    http = client or httpx.Client(
        timeout=httpx.Timeout(90.0, connect=30.0),
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )
    stats: dict[str, Any] = {"fetched": 0, "cached": 0, "failed": []}
    rows: dict[tuple[str, str], TrNameEntry] = {}
    extra_gem_pages = 0
    extra_gems_resolved = 0
    gem_failures: list[str] = []
    try:
        for page in (*BASE_PAGES, *GEM_PAGES, *UNIQUE_PAGES):
            notify(f"poe2db /tr/{page}")
            html = _get_page(http, paths, page, refresh=refresh, stats=stats)
            if html is None:
                continue
            if page in GEM_PAGES:
                parsed = parse_gem_page(html)
            elif page in UNIQUE_PAGES:
                parsed = parse_unique_page(html)
            else:
                parsed = parse_base_page(html)
            for entry in parsed.values():
                rows.setdefault((entry.kind, entry.slug), entry)

        if conn is not None:
            existing_gem_slugs = {slug for kind, slug in rows if kind == "gem"}
            missing: dict[str, str] = {}
            for record in conn.execute("SELECT name FROM gems").fetchall():
                name = record[0] or ""
                slug = slugify(name)
                if not slug or slug in existing_gem_slugs or _SKIP_GEM_RE.search(name):
                    continue
                missing.setdefault(slug, name)
            ordered_missing = sorted(missing.items(), key=lambda pair: pair[1])
            notify(f"resolving {len(ordered_missing)} uncovered gem pages individually")
            pages_dir = paths.root / "raw" / "poedb" / "pages"
            for index_no, (slug, english_name) in enumerate(ordered_missing, start=1):
                cache = pages_dir / f"{slug}.html"
                html: str | None = None
                if cache.exists() and cache.stat().st_size > 2000 and not refresh:
                    html = cache.read_text(encoding="utf-8")
                    stats["cached"] += 1
                else:
                    url_slug = poedb_page_slug(english_name)
                    try:
                        response = http.get(POEDB_BASE_URL + quote(url_slug, safe="_'()!-.,"))
                    except httpx.HTTPError:
                        response = None
                    if response is not None and response.status_code == 200 and len(response.content) > 2000:
                        pages_dir.mkdir(parents=True, exist_ok=True)
                        cache.write_text(response.text, encoding="utf-8")
                        html = response.text
                        stats["fetched"] += 1
                    else:
                        gem_failures.append(english_name)
                extra_gem_pages += 1
                if html is None:
                    continue
                title = title_from_html(html) or ""
                tr_name = title.split(" - PoE2DB")[0].strip()
                if not tr_name or tr_name in ("404", "PoE2DB") or "not found" in tr_name.lower():
                    gem_failures.append(english_name)
                    continue
                rows[("gem", slug)] = TrNameEntry(
                    kind="gem", slug=slug, tr_name=tr_name, href=poedb_page_slug(english_name)
                )
                extra_gems_resolved += 1
                if index_no % 25 == 0:
                    notify(f"gem pages {index_no}/{len(ordered_missing)}")
    finally:
        if own:
            http.close()
    ordered = sorted(rows.values(), key=lambda e: (e.kind, e.slug))
    counts: dict[str, int] = {}
    for entry in ordered:
        counts[entry.kind] = counts.get(entry.kind, 0) + 1
    summary = TrHarvestSummary(
        rows=len(ordered),
        pages_fetched=int(stats["fetched"]),
        pages_cached=int(stats["cached"]),
        pages_failed=tuple(stats["failed"]),
        counts=counts,
        duration_s=round(time.perf_counter() - started, 2),
        extra_gem_pages=extra_gem_pages,
        extra_gems_resolved=extra_gems_resolved,
        gem_failures=tuple(gem_failures),
    )
    return ordered, summary


def write_tr_names_tsv(entries: list[TrNameEntry], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ExileMentor Turkish entity names (base items, currencies, gems, uniques).",
        "# Columns (tab-separated): kind<TAB>slug<TAB>turkish_name<TAB>turkish_base_type<TAB>poe2db_href",
        "# Harvested from poe2db.tw /tr/ class, gem and unique pages (official Turkish game",
        "# localization strings rendered by poe2db). Wiki content CC BY-NC-SA 3.0;",
        "# game strings (c) Grinding Gear Games. Regenerate with:",
        "#   exile-mentor fetch-tr-names --refresh --out src/exile_mentor/knowledge/data/tr_names.tsv",
    ]
    for entry in entries:
        lines.append("\t".join([entry.kind, entry.slug, entry.tr_name, entry.tr_base, entry.href]))
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out_path


# --------------------------------------------------------------------------- bundled loader


def _last_token_ok(query_token: str, name_token: str) -> bool:
    """Two-way tolerance for Turkish suffixes on the last word ("küre" ~ "küresi", "yüzük" ~ "yüzüğü")."""
    if query_token == name_token:
        return True
    shorter, longer = (
        (query_token, name_token) if len(query_token) <= len(name_token) else (name_token, query_token)
    )
    if len(shorter) < 4:
        return False
    if longer.startswith(shorter):
        return True
    if shorter[-1] == "k" and longer.startswith(shorter[:-1] + "g"):
        return True
    return False


@dataclass(frozen=True)
class TrNames:
    entries: tuple[TrNameEntry, ...]
    base_by_slug: dict[str, TrNameEntry]
    gem_by_slug: dict[str, TrNameEntry]
    unique_by_slug: dict[str, TrNameEntry]
    by_folded_tr: dict[str, list[TrNameEntry]]
    token_index: tuple[tuple[tuple[str, ...], TrNameEntry], ...] = ()

    def name_for(self, kind: str, english_name: str | None) -> str | None:
        """Turkish name for an English entity name (falls back across base/gem maps)."""
        slug = slugify(english_name)
        if not slug:
            return None
        if kind in ("base_item", "currency", "base"):
            hit = self.base_by_slug.get(slug) or self.gem_by_slug.get(slug)
        elif kind == "gem":
            hit = self.gem_by_slug.get(slug) or self.base_by_slug.get(slug)
        elif kind == "unique":
            hit = self.unique_by_slug.get(slug)
        else:
            hit = self.base_by_slug.get(slug) or self.gem_by_slug.get(slug) or self.unique_by_slug.get(slug)
        return hit.tr_name if hit else None

    def entry_for(self, kind: str, english_name: str | None) -> TrNameEntry | None:
        slug = slugify(english_name)
        if not slug:
            return None
        if kind in ("base_item", "currency", "base"):
            return self.base_by_slug.get(slug) or self.gem_by_slug.get(slug)
        if kind == "gem":
            return self.gem_by_slug.get(slug) or self.base_by_slug.get(slug)
        if kind == "unique":
            return self.unique_by_slug.get(slug)
        return self.base_by_slug.get(slug) or self.gem_by_slug.get(slug) or self.unique_by_slug.get(slug)

    def lookup_tr(self, text: str | None) -> list[TrNameEntry]:
        """Lookup a Turkish name (exact folded first, then suffix-tolerant on the last word)."""
        tokens = _tokens(text or "")
        if not tokens:
            return []
        key = " ".join(tokens)
        exact = list(self.by_folded_tr.get(fold(text or "").strip(), ()))
        if not exact:
            for entry_tokens, entry in self.token_index:
                if len(entry_tokens) == len(tokens) and " ".join(entry_tokens) == key:
                    exact.append(entry)
        if exact:
            return exact
        tolerant: list[TrNameEntry] = []
        for entry_tokens, entry in self.token_index:
            if len(entry_tokens) != len(tokens):
                continue
            if all(a == b for a, b in zip(tokens[:-1], entry_tokens[:-1], strict=True)) and _last_token_ok(
                tokens[-1], entry_tokens[-1]
            ):
                tolerant.append(entry)
        return tolerant

    def match_in_query(self, query: str) -> list[tuple[TrNameEntry, str]]:
        """Find Turkish entity names inside a free-form query (suffix tolerant on the last token)."""
        tokens = _tokens(query or "")
        if not tokens:
            return []
        hits: list[tuple[int, int, TrNameEntry, str]] = []
        for tr_tokens, entry in self.token_index:
            span = len(tr_tokens)
            if span == 1:
                if tr_tokens[0] not in tokens:
                    continue
                positions = [i for i, tok in enumerate(tokens) if tok == tr_tokens[0]]
            else:
                positions = []
                for start in range(len(tokens) - span + 1):
                    window = tokens[start : start + span]
                    if all(a == b for a, b in zip(window[:-1], tr_tokens[:-1], strict=True)) and _last_token_ok(
                        window[-1], tr_tokens[-1]
                    ):
                        positions.append(start)
                if not positions:
                    continue
            hits.append((-span, positions[0], entry, _english_name_for_entry(entry)))
        hits.sort(key=lambda item: (item[0], item[1], item[2].kind, item[2].slug))
        result: list[tuple[TrNameEntry, str]] = []
        seen: set[tuple[str, str]] = set()
        for _, _, entry, english in hits:
            key = (entry.kind, entry.slug)
            if key in seen:
                continue
            seen.add(key)
            result.append((entry, english))
        return result


_SMALL_WORDS = {"of", "the", "and", "in", "to", "a", "an", "for", "on", "with", "from", "at", "by", "or"}


def _english_name_from_slug(slug: str) -> str:
    words = [part for part in slug.split("_") if part]
    return " ".join(
        word if (index > 0 and word in _SMALL_WORDS) else word.capitalize()
        for index, word in enumerate(words)
    )


def _english_name_for_entry(entry: TrNameEntry) -> str:
    """Best-effort English name reconstructed from the poe2db href slug.

    Lossy for apostrophes and punctuation; callers that need exact records match
    by slug against the game database instead of trusting this string.
    """
    return _english_name_from_slug(entry.slug)


def english_name_from_slug(slug: str) -> str:
    """Public helper: display-friendly English name reconstructed from a poe2db slug."""
    return _english_name_from_slug(slug)


def load_tr_names(path: Path = TR_NAMES_PATH) -> TrNames:
    entries: list[TrNameEntry] = []
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            kind, slug, tr_name = parts[0].strip(), parts[1].strip(), parts[2].strip()
            tr_base = parts[3].strip() if len(parts) > 3 else ""
            href = parts[4].strip() if len(parts) > 4 else ""
            if kind and slug and tr_name:
                entries.append(TrNameEntry(kind=kind, slug=slug, tr_name=tr_name, tr_base=tr_base, href=href))
    base_by_slug: dict[str, TrNameEntry] = {}
    gem_by_slug: dict[str, TrNameEntry] = {}
    unique_by_slug: dict[str, TrNameEntry] = {}
    by_folded_tr: dict[str, list[TrNameEntry]] = {}
    for entry in entries:
        if entry.kind in ("base_item", "currency"):
            base_by_slug.setdefault(entry.slug, entry)
        elif entry.kind == "gem":
            gem_by_slug.setdefault(entry.slug, entry)
        elif entry.kind == "unique":
            unique_by_slug.setdefault(entry.slug, entry)
        by_folded_tr.setdefault(fold(entry.tr_name).strip(), []).append(entry)
    token_index = tuple((tuple(_tokens(entry.tr_name)), entry) for entry in entries)
    return TrNames(
        entries=tuple(entries),
        base_by_slug=base_by_slug,
        gem_by_slug=gem_by_slug,
        unique_by_slug=unique_by_slug,
        by_folded_tr=by_folded_tr,
        token_index=token_index,
    )


@lru_cache(maxsize=1)
def get_tr_names() -> TrNames:
    return load_tr_names()


def tr_name_for(kind: str, english_name: str | None) -> str | None:
    return get_tr_names().name_for(kind, english_name)


def lookup_tr_entity(text: str | None) -> list[TrNameEntry]:
    return get_tr_names().lookup_tr(text)


def match_tr_names_in_query(query: str) -> list[tuple[TrNameEntry, str]]:
    """Return (entry, english_slug_name) pairs for Turkish entity names found in a query."""
    return get_tr_names().match_in_query(query)


def poedb_tr_url(href_or_slug: str) -> str:
    """poe2db Turkish page URL from an original href slug (case preserved)."""
    return POEDB_BASE_URL + quote(href_or_slug)
