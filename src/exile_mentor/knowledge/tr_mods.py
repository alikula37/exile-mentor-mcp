"""Turkish mod/stat templates harvested from poe2db's ModsView payloads.

Each poe2db ``/tr/`` class page embeds a ``new ModsView({...})`` JSON payload
that powers the page's "Modifiers Calc" tab. Its ``normal`` / ``corrupted`` /
``desecrated`` entries carry the official Turkish stat string (``str`` HTML with
``mod-value`` roll spans), the Turkish affix name and the RePoE-like metadata
(mod family list, generation type id, required level).

``harvest_tr_mod_templates`` aligns every entry with a RePoE mod record:

1. class-pool key match: (mod family, generation type, required level) inside
   the page's class pool from ``mod_pools``;
2. roll-range validation: the ``(min-max)`` / fixed values in the Turkish string
   must equal the candidate's display-scaled stat ranges (robust to family
   naming differences between poe2db and RePoE);
3. domain-scoped global key/range fallback (item / flask / misc / desecrated).

Ambiguous entries are skipped rather than guessed. The result is bundled as
``knowledge/data/tr_mod_templates.tsv`` and used by the item enrichment matcher
to resolve Turkish clipboard mod lines to RePoE mods (with tiers and ranges).
"""

from __future__ import annotations

import html as htmlmod
import json
import re
import sqlite3
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx

from exile_mentor.config import Paths
from exile_mentor.textnorm import collapse_space, normalize_template

POEDB_BASE_URL = "https://poe2db.tw/tr/"
USER_AGENT = "exile-mentor-mcp/0.1 (+https://github.com/alikula37/exile-mentor-mcp)"
TR_MODS_PATH = Path(__file__).parent / "data" / "tr_mod_templates.tsv"
TR_MODS_LICENSE = "CC BY-NC-SA 3.0 (poe2db.tw wiki pages; game strings (c) Grinding Gear Games)"
TR_MODS_ATTRIBUTION = "poe2db.tw /tr/ class pages (ModsView payloads; official Turkish localization strings)"

#: Pages that expose a "Modifiers Calc" tab (ModsView payload) on poe2db.
MODVIEW_PAGES: tuple[str, ...] = (
    "Claws", "Daggers", "Wands", "One_Hand_Swords", "One_Hand_Axes", "One_Hand_Maces",
    "Sceptres", "Spears", "Flails", "Bows", "Staves", "Two_Hand_Swords", "Two_Hand_Axes",
    "Two_Hand_Maces", "Quarterstaves", "Crossbows", "Traps", "Talismans", "Amulets", "Rings",
    "Belts", "Gloves_str", "Gloves_dex", "Gloves_int", "Gloves_str_dex", "Gloves_str_int",
    "Gloves_dex_int", "Boots_str", "Boots_dex", "Boots_int", "Boots_str_dex", "Boots_str_int",
    "Boots_dex_int", "Body_Armours_str", "Body_Armours_dex", "Body_Armours_int",
    "Body_Armours_str_dex", "Body_Armours_str_int", "Body_Armours_dex_int",
    "Body_Armours_str_dex_int", "Helmets_str", "Helmets_dex", "Helmets_int", "Helmets_str_dex",
    "Helmets_str_int", "Helmets_dex_int", "Quivers", "Tower_Shields", "Targes", "Bucklers",
    "Crest_Shields", "Foci", "Ruby", "Emerald", "Sapphire", "Diamond", "Time-Lost_Ruby",
    "Time-Lost_Emerald", "Time-Lost_Sapphire", "Time-Lost_Diamond", "Life_Flasks", "Mana_Flasks",
    "Charms",
)

_GEN_TYPE_IDS = {"1": "prefix", "2": "suffix", "5": "corrupted"}
_JEWEL_PAGES = {
    "Ruby", "Emerald", "Sapphire", "Diamond", "Time-Lost_Ruby", "Time-Lost_Emerald",
    "Time-Lost_Sapphire", "Time-Lost_Diamond",
}
_MODVALUE_RE = re.compile(r"<span class='mod-value'>(.*?)</span>", re.DOTALL)
_NDASH_RE = re.compile(r'<span class="ndash">[^<]*</span>')
_BR_RE = re.compile(r"<br\s*/?>|</div>\s*<div[^>]*>")
_ANY_TAG_RE = re.compile(r"<[^>]+>")
_STR_SPAN_RE = re.compile(r"^[+%]?\(?(-?\d+(?:\.\d+)?)\s*[-–—]\s*(-?\d+(?:\.\d+)?)\)?%?$")
_NUM_SPAN_RE = re.compile(r"^[+%]?(-?\d+(?:\.\d+)?)%?$")
_TOL = 0.011


@dataclass(frozen=True)
class TrModRow:
    mod_id: str
    line_index: int
    line_count: int
    gen_type: str
    required_level: int
    domain: str
    tr_name: str
    tr_template: str  # normalised template used for lookup against parsed clipboard lines
    tr_display: str  # readable template with '#' placeholders
    source_page: str


@dataclass(frozen=True)
class TrModHarvestSummary:
    rows: int
    mod_ids: int
    pages: int
    pages_fetched: int
    pages_cached: int
    pages_failed: tuple[str, ...]
    entry_stats: dict[str, dict[str, int]]
    mapped_by_domain_gen: dict[str, int]
    conflicts: int
    duration_s: float


# --------------------------------------------------------------------------- HTML helpers


def _strip_ndash(value: str) -> str:
    return _NDASH_RE.sub("-", value)


def render_tr_html(value: str) -> str:
    """Render a poedb TR stat string to plain text (line breaks preserved)."""
    text = _strip_ndash(value)
    text = _BR_RE.sub("\n", text)
    text = _ANY_TAG_RE.sub("", text)
    return htmlmod.unescape(text).strip()


def template_lines_from_html(value: str) -> list[str]:
    """Return display templates (``#`` placeholders) one per stat line."""
    text = _strip_ndash(value)
    text = _BR_RE.sub("\n", text)
    span_cleaned = _MODVALUE_RE.sub("#", text)
    lines = [collapse_space(part) for part in render_tr_html(span_cleaned).split("\n")]
    return [line for line in lines if line]


def ranges_from_html(value: str) -> list[tuple[float, float] | None]:
    """Extract normalised (sorted absolute) roll ranges from ``mod-value`` spans."""
    text = _strip_ndash(value)
    ranges: list[tuple[float, float] | None] = []
    for span in _MODVALUE_RE.findall(text):
        inner = htmlmod.unescape(_ANY_TAG_RE.sub("", span)).replace(" ", "").replace("\u2212", "-")
        inner = inner.replace("\u2014", "-").replace("\u2013", "-")
        match = _STR_SPAN_RE.match(inner)
        if match:
            ranges.append(_normalise_range(float(match.group(1)), float(match.group(2))))
            continue
        match = _NUM_SPAN_RE.match(inner)
        if match:
            ranges.append(_normalise_range(float(match.group(1)), float(match.group(1))))
            continue
        ranges.append(None)
    return ranges


def _normalise_range(low: float, high: float) -> tuple[float, float]:
    a, b = sorted((abs(float(low)), abs(float(high))))
    return (round(a, 3), round(b, 3))


def extract_modsview(html: str) -> dict[str, Any] | None:
    """Parse the ``new ModsView({...})`` JSON payload embedded in a poedb class page."""
    marker = html.find("new ModsView(")
    if marker < 0:
        return None
    start = html.find("{", marker)
    if start < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(html[start:])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def _clean_affix_name(raw: Any) -> str:
    text = htmlmod.unescape(_ANY_TAG_RE.sub("", str(raw or "")))
    return collapse_space(text)


# --------------------------------------------------------------------------- alignment


def _class_group_for_page(page: str, known_groups: set[str]) -> str:
    candidate = page.replace("_", " ")
    if candidate in known_groups:
        return candidate
    if page.startswith("Body_Armours"):
        return "Body Armours"
    for prefix in ("Gloves", "Boots", "Helmets"):
        if page.startswith(prefix):
            return prefix
    if page in _JEWEL_PAGES:
        return "Jewels"
    return candidate


def _scale_for(stat_id: str | None) -> float:
    sid = (stat_id or "").lower()
    if sid.endswith("_permyriad"):
        return 100.0
    if sid.endswith("_per_minute"):
        return 60.0
    return 1.0


class _KernelIndex:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.mods: dict[str, dict[str, Any]] = {}
        self.stats: dict[str, list[tuple[str, float, float]]] = defaultdict(list)
        self.pool: dict[tuple[str, str, int], set[str]] = defaultdict(set)
        self.global_by_domain: dict[tuple[str, str, str, int], set[str]] = defaultdict(set)
        self.domain_level: dict[tuple[str, str, int], set[str]] = defaultdict(set)
        for row in conn.execute(
            "SELECT id, type, domain, generation_type, required_level, text FROM mods"
        ):
            self.mods[row["id"]] = {
                "type": row["type"],
                "domain": row["domain"],
                "generation_type": row["generation_type"],
                "required_level": row["required_level"],
                "text": row["text"] or "",
            }
        for row in conn.execute(
            "SELECT mod_id, ord, stat_id, min, max FROM mod_stats ORDER BY mod_id, ord"
        ):
            scale = _scale_for(row["stat_id"])
            self.stats[row["mod_id"]].append(
                (row["stat_id"], float(row["min"]) / scale, float(row["max"]) / scale)
            )
        for row in conn.execute(
            "SELECT DISTINCT item_class_group, mod_id, generation_type, req_level FROM mod_pools "
            "WHERE generation_type IN ('prefix', 'suffix', 'corrupted')"
        ):
            self.pool[(row["item_class_group"], row["generation_type"], int(row["req_level"]))].add(row["mod_id"])
        for mod_id, info in self.mods.items():
            key = (info["domain"], info["type"], info["generation_type"], int(info["required_level"] or 0))
            self.global_by_domain[key].add(mod_id)
            self.domain_level[(info["domain"], info["generation_type"], int(info["required_level"] or 0))].add(mod_id)

    def display_ranges(self, mod_id: str) -> list[tuple[float, float]]:
        return [_normalise_range(low, high) for _, low, high in self.stats.get(mod_id, [])]

    def english_template(self, mod_id: str, line_index: int = 0) -> str | None:
        """Normalised English template for a mod (or one line of a multi-line mod)."""
        from exile_mentor.textnorm import plain_mod_text

        raw = self.mods.get(mod_id, {}).get("text") or ""
        lines = [line.strip() for line in raw.split("\n") if line.strip()]
        if not lines:
            return None
        if len(lines) > 1 and 0 <= line_index < len(lines):
            raw = lines[line_index]
        return normalize_template(plain_mod_text(raw))

    def range_matches(self, tr_ranges: list[tuple[float, float] | None], mod_id: str) -> bool:
        if not tr_ranges or any(item is None for item in tr_ranges):
            return False
        display = self.display_ranges(mod_id)
        if len(display) != len(tr_ranges):
            return False
        for expected, actual in zip(tr_ranges, display, strict=True):
            assert expected is not None
            if abs(expected[0] - actual[0]) > _TOL or abs(expected[1] - actual[1]) > _TOL:
                return False
        return True


def _name_tokens(name: str) -> set[str]:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name or "")
    spaced = re.sub(r"[^A-Za-z0-9]+", " ", spaced)
    return {part.lower() for part in spaced.split() if part}


def _family_score(family: str, mod_type: str) -> float:
    """Similarity between a poe2db ModFamily name and a RePoE mod type (0 = unrelated)."""
    a = re.sub(r"[^a-z0-9]+", "", (family or "").lower())
    b = re.sub(r"[^a-z0-9]+", "", (mod_type or "").lower())
    if not a or not b:
        return 0.0
    if a == b:
        return 2.0
    shorter, longer = (a, b) if len(a) <= len(b) else (b, a)
    if len(shorter) >= 8 and shorter in longer:
        return 1.5
    ta, tb = _name_tokens(family), _name_tokens(mod_type)
    if not ta or not tb:
        return 0.0
    overlap = len(ta & tb) / len(ta | tb)
    return overlap if overlap >= 0.5 else 0.0


def _best_family_score(families: list[str], mod_type: str) -> float:
    return max((_family_score(f, mod_type) for f in families), default=0.0)


def _domain_family(page_group: str, page: str) -> str:
    if page in _JEWEL_PAGES:
        return "misc"
    if page_group in ("Life Flasks", "Mana Flasks"):
        return "flask"
    return "item"


def _align_entry(
    index: _KernelIndex,
    entry: dict[str, Any],
    *,
    group_name: str,
    page_group: str,
    page: str,
) -> tuple[str | None, str]:
    """Align one ModsView entry to a RePoE mod id. Returns (mod_id, method).

    Safety rule: a roll-range-only match is accepted only when it is unique
    across the whole domain at that (generation type, required level); range
    matches restricted to one page's pool are not trusted on their own because
    poe2db and RePoE pools can differ slightly and another mod family may share
    the same ranges. Ambiguous entries are skipped instead of guessed.
    """
    gen = _GEN_TYPE_IDS.get(str(entry.get("ModGenerationTypeID")))
    if gen is None:
        return None, "unsupported_gen"
    level = int(entry.get("Level") or 0)
    families = [str(f) for f in (entry.get("ModFamilyList") or [])]
    tr_ranges = ranges_from_html(str(entry.get("str") or ""))
    is_desecrated = group_name == "desecrated"
    domain = "desecrated" if is_desecrated else _domain_family(page_group, page)

    has_ranges = bool(tr_ranges) and all(item is not None for item in tr_ranges)

    def ranges_ok(mod_id: str) -> bool:
        # Text-only mods (no roll spans) cannot be range-validated; numeric mods must match.
        return True if not has_ranges else index.range_matches(tr_ranges, mod_id)

    def pick_by_family(scope: set[str], suffix: str) -> tuple[str | None, str]:
        """Try exact then fuzzy family-name matches inside a candidate scope."""
        if not families:
            return None, ""
        exact = {m for m in scope if index.mods[m]["type"] in families}
        exact_ok = {m for m in exact if ranges_ok(m)}
        if len(exact_ok) == 1:
            return next(iter(exact_ok)), f"{suffix}_key"
        if has_ranges and len(exact_ok) > 1:
            narrowed = {m for m in exact_ok if index.range_matches(tr_ranges, m)}
            if len(narrowed) == 1:
                return next(iter(narrowed)), f"{suffix}_key_range"
        if has_ranges and not exact_ok:
            fuzzy = {
                m
                for m in scope
                if _best_family_score(families, index.mods[m]["type"]) >= 1.0
                and index.range_matches(tr_ranges, m)
            }
            if len(fuzzy) == 1:
                return next(iter(fuzzy)), f"{suffix}_fuzzy_range"
        return None, ""

    # 1) family match inside the page's class pool
    pool_base: set[str] = set()
    if not is_desecrated:
        pool_base = set(index.pool.get((page_group, gen, level), set()))
        if domain in ("misc", "flask"):
            pool_base |= index.domain_level.get((domain, gen, level), set())
        found, method = pick_by_family(pool_base, "pool")
        if found:
            return found, method

    # 2) family match across the whole domain (covers pool lag / shared mods)
    domain_scope = index.domain_level.get((domain, gen, level), set())
    found, method = pick_by_family(domain_scope, "global")
    if found:
        return found, method

    # 3) range-only match, accepted only when unique across the whole domain scope
    if has_ranges:
        global_range = {m for m in domain_scope if index.range_matches(tr_ranges, m)}
        if len(global_range) == 1:
            return next(iter(global_range)), "global_range"
        if len(global_range) > 1:
            fam_narrowed = {m for m in global_range if index.mods[m]["type"] in families}
            if len(fam_narrowed) == 1:
                return next(iter(fam_narrowed)), "global_range_family"
            return None, "ambiguous"
    return None, "unmatched"


# --------------------------------------------------------------------------- harvesting


def _cache_path(paths: Paths, page: str) -> Path:
    return paths.root / "raw" / "poedb" / f"tr_{page}.html"


def _base_implicit_index(conn: sqlite3.Connection) -> dict[str, list[str]]:
    """slugify(base name) -> RePoE implicit mod ids for named base items."""
    from exile_mentor.knowledge.tr_names import slugify

    result: dict[str, list[str]] = {}
    for row in conn.execute("SELECT name, implicits FROM base_items WHERE name <> '' ORDER BY id"):
        slug = slugify(row["name"])
        if not slug or slug in result:
            continue
        try:
            implicit_ids = json.loads(row["implicits"] or "[]")
        except json.JSONDecodeError:
            implicit_ids = []
        if implicit_ids:
            result[slug] = [str(item) for item in implicit_ids]
    return result


def _is_granted_skill_div(div_html: str) -> bool:
    text = render_tr_html(div_html).strip()
    return text.startswith("Yetenek Kazandırır") or text.startswith("Grants Skill")


def _pair_implicit_divs(
    index: _KernelIndex, implicit_ids: list[str], divs: list[str]
) -> list[tuple[str, str]]:
    """Pair implicit HTML divs with RePoE implicit mod ids using roll-range validation."""
    divs = [div for div in divs if not _is_granted_skill_div(div)]
    if not divs:
        return []
    if len(divs) == len(implicit_ids):
        pairs = list(zip(implicit_ids, divs, strict=True))
        valid: list[tuple[str, str]] = []
        for mod_id, div in pairs:
            ranges = ranges_from_html(div)
            has_ranges = bool(ranges) and all(item is not None for item in ranges)
            if mod_id not in index.mods or (has_ranges and not index.range_matches(ranges, mod_id)):
                continue
            valid.append((mod_id, div))
        return valid
    # Counts differ (e.g., extra hidden/granted entries): require unique range match per div.
    paired: list[tuple[str, str]] = []
    used: set[str] = set()
    for div in divs:
        ranges = ranges_from_html(div)
        has_ranges = bool(ranges) and all(item is not None for item in ranges)
        if not has_ranges:
            continue
        candidates = [
            mod_id
            for mod_id in implicit_ids
            if mod_id not in used and mod_id in index.mods and index.range_matches(ranges, mod_id)
        ]
        if len(candidates) == 1:
            paired.append((candidates[0], div))
            used.add(candidates[0])
    return paired


def _load_page_html(
    http: httpx.Client,
    paths: Paths,
    page: str,
    *,
    refresh: bool,
    fetched_pages: set[str],
    cached_pages: set[str],
    failed_pages: set[str],
) -> str | None:
    cache = _cache_path(paths, page)
    if cache.exists() and cache.stat().st_size > 2000 and not refresh:
        cached_pages.add(page)
        return cache.read_text(encoding="utf-8")
    try:
        response = http.get(POEDB_BASE_URL + page)
    except httpx.HTTPError:
        failed_pages.add(page)
        return None
    if response.status_code != 200 or len(response.content) <= 2000:
        failed_pages.add(page)
        return None
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(response.text, encoding="utf-8")
    fetched_pages.add(page)
    return response.text


def harvest_tr_mod_templates(
    paths: Paths,
    conn: sqlite3.Connection,
    *,
    client: httpx.Client | None = None,
    progress: Callable[[str], None] | None = None,
    refresh: bool = False,
    pages: tuple[str, ...] = MODVIEW_PAGES,
) -> tuple[list[TrModRow], TrModHarvestSummary]:
    """Download/read poe2db class pages, align ModsView + implicit entries to RePoE mods."""
    from exile_mentor.knowledge.tr_names import BASE_PAGES, slugify

    notify = progress or (lambda _msg: None)
    started = time.perf_counter()
    own = client is None
    http = client or httpx.Client(
        timeout=httpx.Timeout(90.0, connect=30.0),
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )
    index = _KernelIndex(conn)
    known_groups = {group for group, *_ in index.pool}
    rows: dict[tuple[str, int], TrModRow] = {}
    conflicts = 0
    stats: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    fetched_pages: set[str] = set()
    cached_pages: set[str] = set()
    failed_pages: set[str] = set()

    def store_row(row: TrModRow) -> None:
        nonlocal conflicts
        key = (row.mod_id, row.line_index)
        existing = rows.get(key)
        if existing is None:
            rows[key] = row
            return
        if existing.tr_template == row.tr_template and existing.tr_name == row.tr_name:
            return
        # poe2db mixes untranslated English strings with Turkish strings for the same mod
        # depending on the page; always prefer the translated variant.
        english_template = index.english_template(row.mod_id, row.line_index)
        old_is_english = existing.tr_template == english_template
        new_is_english = row.tr_template == english_template
        if old_is_english and not new_is_english:
            rows[key] = row
        elif new_is_english and not old_is_english:
            return
        else:
            conflicts += 1

    def store_lines(
        page: str, mod_id: str, info: dict[str, Any], tr_name: str, line_templates: list[str]
    ) -> int:
        line_count = len(line_templates)
        stored = 0
        for line_index, display in enumerate(line_templates):
            template = normalize_template(display)
            template = re.sub(r"#+", "#", template)
            store_row(
                TrModRow(
                    mod_id=mod_id,
                    line_index=line_index,
                    line_count=line_count,
                    gen_type=info["generation_type"],
                    required_level=int(info["required_level"] or 0),
                    domain=info["domain"],
                    tr_name=tr_name,
                    tr_template=template,
                    tr_display=display,
                    source_page=page,
                )
            )
            stored += 1
        return stored

    try:
        # 1) prefix / suffix / corrupted / desecrated mods from ModsView payloads
        for page in pages:
            notify(f"poe2db ModsView /tr/{page}")
            html = _load_page_html(
                http, paths, page, refresh=refresh,
                fetched_pages=fetched_pages, cached_pages=cached_pages, failed_pages=failed_pages,
            )
            if html is None:
                continue
            payload = extract_modsview(html)
            if payload is None:
                stats["_page"]["no_modsview"] += 1
                continue
            page_group = _class_group_for_page(page, known_groups)
            for group_name in ("normal", "corrupted", "desecrated"):
                for entry in payload.get(group_name) or []:
                    stats[group_name]["entries"] += 1
                    mod_id, method = _align_entry(
                        index, entry, group_name=group_name, page_group=page_group, page=page
                    )
                    stats[group_name][method] += 1
                    if mod_id is None:
                        continue
                    line_templates = template_lines_from_html(str(entry.get("str") or ""))
                    if not line_templates:
                        stats[group_name]["no_template"] += 1
                        continue
                    stats_list = index.stats.get(mod_id, [])
                    if len(line_templates) > 1 and len(line_templates) != len(stats_list):
                        stats[group_name]["multiline_mismatch"] += 1
                        continue
                    info = index.mods[mod_id]
                    tr_name = _clean_affix_name(entry.get("Name"))
                    store_lines(page, mod_id, info, tr_name, line_templates)

        # 2) base-item implicit mods from the implicitMod cards on class pages
        base_implicit = _base_implicit_index(conn)
        card_re = re.compile(r'<a class="whiteitem[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.DOTALL)
        for page in dict.fromkeys((*BASE_PAGES, *pages)):
            if page not in BASE_PAGES:
                continue  # implicit cards live on the main class pages
            notify(f"implicit templates /tr/{page}")
            html = _load_page_html(
                http, paths, page, refresh=refresh,
                fetched_pages=fetched_pages, cached_pages=cached_pages, failed_pages=failed_pages,
            )
            if html is None:
                continue
            for match in card_re.finditer(html):
                if not _ANY_TAG_RE.sub("", match.group(2)).strip():
                    continue
                slug = slugify(match.group(1).split("/")[-1])
                implicit_ids = base_implicit.get(slug)
                if not implicit_ids:
                    continue
                segment = html[match.end() : match.end() + 1400]
                next_card = segment.find('<div class="col">')
                if next_card > 0:
                    segment = segment[:next_card]
                divs = re.findall(r'<div class="implicitMod">(.*?)</div>', segment, re.DOTALL)
                if not divs:
                    continue
                stats["implicit"]["cards_with_implicit"] += 1
                pairs = _pair_implicit_divs(index, implicit_ids, divs)
                stats["implicit"]["paired_cards_mods"] += len(pairs)
                for mod_id, div in pairs:
                    line_templates = template_lines_from_html(div)
                    if not line_templates:
                        continue
                    if len(line_templates) > 1 and len(line_templates) != len(index.stats.get(mod_id, [])):
                        stats["implicit"]["multiline_mismatch"] += 1
                        continue
                    store_lines(page, mod_id, index.mods[mod_id], "", line_templates)
                    stats["implicit"]["rows_stored"] += len(line_templates)
    finally:
        if own:
            http.close()
    ordered = sorted(rows.values(), key=lambda r: (r.mod_id, r.line_index))
    by_domain_gen: dict[str, int] = defaultdict(int)
    for row in ordered:
        by_domain_gen[f"{row.domain}:{row.gen_type}"] += 1
    summary = TrModHarvestSummary(
        rows=len(ordered),
        mod_ids=len({row.mod_id for row in ordered}),
        pages=len(fetched_pages | cached_pages | failed_pages),
        pages_fetched=len(fetched_pages),
        pages_cached=len(cached_pages),
        pages_failed=tuple(sorted(failed_pages)),
        entry_stats={group: dict(values) for group, values in stats.items()},
        mapped_by_domain_gen=dict(sorted(by_domain_gen.items())),
        conflicts=conflicts,
        duration_s=round(time.perf_counter() - started, 2),
    )
    return ordered, summary


def write_tr_mod_templates_tsv(rows: list[TrModRow], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ExileMentor Turkish mod/stat templates aligned to RePoE mod ids.",
        "# Columns (tab-separated): mod_id<TAB>line_index<TAB>line_count<TAB>gen_type<TAB>required_level<TAB>domain<TAB>tr_name<TAB>tr_template<TAB>tr_display<TAB>source_page",
        "# tr_template is the normalised lookup template (numbers replaced by '#'); tr_display keeps the readable '#' form.",
        "# Harvested from poe2db.tw /tr/ class pages (ModsView payloads containing official Turkish",
        "# localization strings). Wiki content CC BY-NC-SA 3.0; game strings (c) Grinding Gear Games.",
        "# Regenerate with:",
        "#   exile-mentor fetch-tr-mods --refresh --out src/exile_mentor/knowledge/data/tr_mod_templates.tsv",
    ]
    for row in rows:
        lines.append(
            "\t".join(
                [
                    row.mod_id,
                    str(row.line_index),
                    str(row.line_count),
                    row.gen_type,
                    str(row.required_level),
                    row.domain,
                    row.tr_name,
                    row.tr_template,
                    row.tr_display,
                    row.source_page,
                ]
            )
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out_path


# --------------------------------------------------------------------------- bundled loader


@dataclass(frozen=True)
class TrModTemplate:
    mod_id: str
    line_index: int
    line_count: int
    gen_type: str
    required_level: int
    domain: str
    tr_name: str
    tr_template: str
    tr_display: str
    source_page: str


class TrModTemplates:
    def __init__(self, templates: tuple[TrModTemplate, ...]) -> None:
        self.templates = templates
        self.by_template: dict[str, list[TrModTemplate]] = defaultdict(list)
        self.by_mod_id: dict[str, list[TrModTemplate]] = defaultdict(list)
        for template in templates:
            self.by_template[template.tr_template].append(template)
            self.by_mod_id[template.mod_id].append(template)
        # Prefer entries whose sample page is a common class when templates collide
        self.by_template = {key: list(value) for key, value in self.by_template.items()}
        self.by_mod_id = {key: list(value) for key, value in self.by_mod_id.items()}

    def lookup(self, parsed_template: str) -> list[TrModTemplate]:
        return list(self.by_template.get(parsed_template, ()))

    def mod_ids_for_template(self, parsed_template: str) -> set[str]:
        return {item.mod_id for item in self.by_template.get(parsed_template, ())}

    def template_for(self, mod_id: str, line_index: int = 0) -> TrModTemplate | None:
        for item in self.by_mod_id.get(mod_id, ()):
            if item.line_index == line_index:
                return item
        items = self.by_mod_id.get(mod_id)
        return items[0] if items else None


def load_tr_mod_templates(path: Path = TR_MODS_PATH) -> TrModTemplates:
    templates: list[TrModTemplate] = []
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 9:
                continue
            mod_id, line_index, line_count, gen_type, req_level, domain, tr_name, tr_template, tr_display = parts[:9]
            source_page = parts[9] if len(parts) > 9 else ""
            if not mod_id or not tr_template:
                continue
            templates.append(
                TrModTemplate(
                    mod_id=mod_id,
                    line_index=int(line_index or 0),
                    line_count=int(line_count or 1),
                    gen_type=gen_type,
                    required_level=int(req_level or 0),
                    domain=domain,
                    tr_name=tr_name,
                    tr_template=tr_template,
                    tr_display=tr_display,
                    source_page=source_page,
                )
            )
    return TrModTemplates(tuple(templates))


@lru_cache(maxsize=1)
def get_tr_mod_templates() -> TrModTemplates:
    return load_tr_mod_templates()
