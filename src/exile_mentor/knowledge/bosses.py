"""Structured boss / encounter records extracted from PoE2 Wiki wikitext.

The wiki's ``MonsterBox`` infobox exposes reliable fields for most bosses/unique
monsters: location, level, damage types, resistances/weaknesses, modifiers and
quests. Encounter/phase/skills tables and lists live in the page body. Everything
here is deterministic extraction with **no guessing**: fields the wiki does not
state stay empty, and every record keeps the page title, URL, revision id and
timestamp plus the raw cleaned infobox fields for auditability.

The data is stored in ``knowledge.sqlite`` (tables ``bosses`` + ``bosses_fts``),
separate from the RePoE game-data kernel, because it derives from CC BY-NC-SA
wiki prose.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Sequence
from typing import Any
from urllib.parse import quote

from exile_mentor.knowledge.glossary import fold

WIKI_BASE_URL = "https://www.poe2wiki.net/wiki/"
WIKI_LICENSE = "CC BY-NC-SA 3.0"
WIKI_ATTRIBUTION = "PoE2 Wiki (poe2wiki.net) contributors"

_DAMAGE_TYPES: dict[str, str] = {
    "physical": "physical",
    "phys": "physical",
    "fire": "fire",
    "cold": "cold",
    "ice": "cold",
    "lightning": "lightning",
    "light": "lightning",
    "chaos": "chaos",
    "elemental": "elemental",
    "poison": "poison",
    "bleeding": "bleeding",
}

_SKIP_TEMPLATES = {
    "about",
    "main",
    "see also",
    "hatnote",
    "version history",
    "stub",
    "clear",
    "toc",
    "ref",
    "efn",
    "notelist",
    "reflist",
}


def slugify_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", fold(title or "").replace("'", "")).strip("_")


def wiki_page_url(title: str) -> str:
    return WIKI_BASE_URL + quote((title or "").replace(" ", "_"))


# --------------------------------------------------------------------------- wikitext helpers


def _strip_comments_refs(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text or "", flags=re.DOTALL)
    text = re.sub(r"<ref[^>/]*/>", "", text, flags=re.IGNORECASE)
    text = re.sub(r"<ref.*?</ref>", "", text, flags=re.DOTALL | re.IGNORECASE)
    return text


def _render_inline_template(body: str) -> str:
    parts = [part.strip() for part in body.split("|")]
    if not parts:
        return ""
    name = parts[0].strip().lower()
    args = parts[1:]
    positional = [a for a in args if "=" not in a]
    named = {a.split("=", 1)[0].strip().lower(): a.split("=", 1)[1].strip() for a in args if "=" in a}

    if name in _SKIP_TEMPLATES or name.startswith("#"):
        return ""
    if name in ("res",):
        dtype = _DAMAGE_TYPES.get(positional[0].lower(), positional[0].lower()) if positional else "unknown"
        tier = positional[1].lower() if len(positional) > 1 else ""
        if tier in ("strong", "weak"):
            return f"{dtype.title()} ({tier})"
        return dtype.title()
    if name == "moncat":
        return positional[0].title() if positional else ""
    if name in ("c", "color", "col", "font", "highlight"):
        return positional[-1] if positional else ""
    if name == "il":
        if "page" in named:
            return named["page"]
        return positional[0] if positional else ""
    if name in ("ql",):
        return positional[-1] if positional else ""
    if name in ("n/a", "na"):
        return "n/a"
    if name in ("yes", "no"):
        return name
    if name == "br":
        return "\n"
    if name in ("flatlist", "plainlist", "ubl", "unbulleted list"):
        return " ".join(positional)
    if positional:
        return positional[-1]
    if "text" in named:
        return named["text"]
    return ""


def clean_wiki_value(value: str) -> str:
    """Render common wiki templates/links/markup to readable plain text."""
    text = _strip_comments_refs(str(value or ""))
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(
        r"\[\[(?:File|Image|Category|Media)\s*:[^\]]*\]\]", "", text, flags=re.IGNORECASE
    )
    for _ in range(8):
        new = re.sub(r"\{\{([^{}]*)\}\}", lambda m: _render_inline_template(m.group(1)), text)
        if new == text:
            break
        text = new
    for _ in range(4):
        new = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", text)
        new = re.sub(r"\[\[([^\]]*)\]\]", r"\1", new)
        if new == text:
            break
        text = new
    text = re.sub(r"\[https?://[^\s\]]+\s+([^\]]+)\]", r"\1", text)
    text = re.sub(r"\[https?://[^\]]+\]", "", text)
    text = text.replace("'''", "").replace("''", "")
    text = re.sub(r"<[^>]+>", "", text)
    import html as _html

    text = _html.unescape(text).replace("\u00a0", " ")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line).strip()


def find_template(raw: str, name: str) -> str | None:
    """Return the inner body of the first balanced ``{{name ...}}`` template."""
    match = re.search(r"\{\{\s*" + re.escape(name) + r"\b", raw or "", flags=re.IGNORECASE)
    if not match:
        return None
    i = match.start()
    j = i
    depth = 0
    while j < len(raw) - 1:
        pair = raw[j : j + 2]
        if pair == "{{":
            depth += 1
            j += 2
            continue
        if pair == "}}":
            depth -= 1
            j += 2
            if depth == 0:
                return raw[i + 2 : j - 2]
            continue
        j += 1
    return None


def parse_template_fields(raw_body: str) -> dict[str, str]:
    """Parse top-level ``| key = value`` fields from a template body."""
    fields: dict[str, str] = {}
    current_key: str | None = None
    lines = (raw_body or "").splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"^\s*\|\s*([A-Za-z0-9_ ]+?)\s*=\s*(.*)$", line)
        if match:
            current_key = match.group(1).strip().lower()
            fields[current_key] = match.group(2).strip()
        elif index == 0 and current_key is None:
            stripped = line.strip()
            if stripped and not stripped.startswith("|"):
                continue
        elif current_key is not None:
            fields[current_key] = (fields[current_key] + "\n" + line.strip()).strip()
    return fields


def parse_monster_box(raw: str) -> dict[str, str]:
    body = find_template(raw, "MonsterBox")
    if body is None:
        return {}
    return parse_template_fields(body)


# --------------------------------------------------------------------------- structured fields


def _canonical_damage_type(token: str) -> str | None:
    cleaned = re.sub(r"\([^)]*\)", "", token or "").strip().lower()
    cleaned = re.sub(r"[^a-z ]+", " ", cleaned).strip()
    if not cleaned:
        return None
    first = cleaned.split()[0]
    return _DAMAGE_TYPES.get(first) or _DAMAGE_TYPES.get(cleaned)


def parse_damage_types(raw_value: str) -> list[str]:
    cleaned = clean_wiki_value(raw_value or "")
    result: list[str] = []
    for chunk in re.split(r"[,;/\n]|\band\b", cleaned):
        dtype = _canonical_damage_type(chunk)
        if dtype and dtype not in result:
            result.append(dtype)
    return result


_RES_MARKER_RE = re.compile(r"\{\{\s*res\s*\|([^}]+)\}\}", flags=re.IGNORECASE)
_PERCENT_RE = re.compile(r"([+-]?\d+(?:\.\d+)?\s*%)")


def _parse_resistance_segment(
    raw_segment: str, *, default_kind: str
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    markers = list(_RES_MARKER_RE.finditer(raw_segment))
    if markers:
        for index, marker in enumerate(markers):
            args = [part.strip() for part in marker.group(1).split("|") if part.strip()]
            if not args:
                continue
            dtype = _DAMAGE_TYPES.get(args[0].lower(), args[0].lower())
            tier = args[1].lower() if len(args) > 1 else ""
            tail_end = markers[index + 1].start() if index + 1 < len(markers) else len(raw_segment)
            tail_raw = raw_segment[marker.end() : tail_end]
            tail = clean_wiki_value(tail_raw).replace("\n", " ")
            value_match = _PERCENT_RE.search(tail)
            contexts = re.findall(r"\(([^()]*)\)", tail)
            kind = "weakness" if (default_kind == "weakness" or tier == "weak") else "resistance"
            entries.append(
                {
                    "damage_type": dtype,
                    "value": value_match.group(1).replace(" ", "") if value_match else None,
                    "kind": kind,
                    "strength": tier if tier in ("strong", "weak") else "normal",
                    "context": "; ".join(contexts) or None,
                }
            )
        return entries
    # Plain text values: "Fire, Cold, Lightning" or "30% fire resistance".
    cleaned = clean_wiki_value(raw_segment).replace("\n", " ")
    for part in re.split(r"[,;]", cleaned):
        value_match = _PERCENT_RE.search(part)
        contexts = re.findall(r"\(([^()]*)\)", part)
        dtype = None
        for token in re.findall(r"[A-Za-z]+", part):
            mapped = _DAMAGE_TYPES.get(token.lower())
            if mapped:
                dtype = mapped
                break
        if dtype is None:
            continue
        kind = "weakness" if default_kind == "weakness" else "resistance"
        entries.append(
            {
                "damage_type": dtype,
                "value": value_match.group(1).replace(" ", "") if value_match else None,
                "kind": kind,
                "strength": "normal",
                "context": "; ".join(contexts) or None,
            }
        )
    return entries


def parse_resistances(raw_resistance: str, raw_weakness: str = "") -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()
    for raw, default_kind in ((raw_resistance, "resistance"), (raw_weakness, "weakness")):
        if not raw or not str(raw).strip():
            continue
        text = _strip_comments_refs(str(raw))
        for segment in re.split(r"<br\s*/?>|\n", text, flags=re.IGNORECASE):
            if not segment.strip():
                continue
            for entry in _parse_resistance_segment(segment, default_kind=default_kind):
                key = (
                    entry["damage_type"],
                    entry["value"],
                    entry["kind"],
                    entry["strength"],
                    entry["context"],
                )
                if key not in seen:
                    seen.add(key)
                    entries.append(entry)
    return entries


def parse_enemy_types_and_modifiers(raw_modifier: str) -> tuple[list[str], list[str]]:
    raw = str(raw_modifier or "")
    enemy_types: list[str] = []
    for match in re.finditer(r"\{\{\s*moncat\s*\|([^}]+)\}\}", raw, flags=re.IGNORECASE):
        value = clean_wiki_value(match.group(1)).strip().title()
        if value and value not in enemy_types:
            enemy_types.append(value)
    without_moncat = re.sub(r"\{\{\s*moncat\s*\|[^}]+\}\}", "", raw, flags=re.IGNORECASE)
    modifiers: list[str] = []
    for line in clean_wiki_value(without_moncat).split("\n"):
        cleaned = line.strip(" -")
        if cleaned and cleaned.lower() not in {t.lower() for t in enemy_types}:
            if cleaned not in modifiers:
                modifiers.append(cleaned)
    return enemy_types, modifiers


def _split_lines(cleaned: str) -> list[str]:
    return [part.strip() for part in re.split(r"\n+", cleaned or "") if part.strip()]


def _tidy_cell(text: str) -> str:
    text = re.sub(r"(?m)^\s*[\*#:;]+\s*", "", str(text or ""))
    return " ".join(text.replace("|", " ").split())


# --------------------------------------------------------------------------- sections/tables

_HEADING_RE = re.compile(r"^\s*(={2,4})\s*([^=\n]+?)\s*\1\s*$", re.MULTILINE)


def split_sections(raw: str) -> list[tuple[int, str, str]]:
    """Split raw wikitext into ``(heading_level, title, body)``; lead has level 0."""
    matches = list(_HEADING_RE.finditer(raw or ""))
    sections: list[tuple[int, str, str]] = []
    if not matches:
        return [(0, "", raw or "")]
    lead = raw[: matches[0].start()].strip()
    if lead:
        sections.append((0, "", lead))
    for index, match in enumerate(matches):
        level = len(match.group(1)) - 1  # == -> 1, === -> 2
        title = match.group(2).strip()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(raw)
        body = raw[match.end() : end].strip()
        sections.append((level, title, body))
    return sections


def parse_wikitable(table_text: str) -> dict[str, list[Any]]:
    """Parse a simple MediaWiki table into headers and cleaned rows."""
    rows: list[list[str]] = []
    current_row: list[str] | None = None
    header_row: list[str] | None = None
    in_header = False

    def flush_row() -> None:
        nonlocal current_row, header_row, in_header
        if current_row:
            cleaned = [clean_wiki_value(cell) for cell in current_row]
            if in_header or header_row is None:
                if header_row is None and (in_header or any(cleaned)):
                    header_row = cleaned
                    in_header = False
            else:
                rows.append(cleaned)
        current_row = None

    lines = table_text.splitlines()
    # Drop the opening {| and closing |} markers if present.
    if lines and lines[0].lstrip().startswith("{|"):
        lines = lines[1:]
    if lines and lines[-1].lstrip().startswith("|}"):
        lines = lines[:-1]
    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.startswith("|-"):
            flush_row()
            continue
        if stripped.startswith("|+"):
            continue
        if stripped.startswith("!"):
            if not in_header and header_row is None:
                in_header = True
                current_row = []
            elif current_row is None:
                current_row = []
            parts = re.split(r"!!", stripped[1:])
            for part in parts:
                cleaned_part = re.sub(r"^[^|]*\|(?=[^|]*$)", "", part.strip()) if "|" in part else part.strip()
                current_row.append(cleaned_part.strip())
            continue
        if stripped.startswith("|"):
            if in_header:
                flush_row()
                in_header = False
            if current_row is None:
                current_row = []
            inner = stripped[1:]
            parts = re.split(r"\|\|", inner)
            for part in parts:
                # Strip optional cell attributes like style="..." |
                part = re.sub(r'^[^|]*="[^"]*"\s*\|\s*', "", part.strip())
                current_row.append(part.strip())
            continue
        if current_row:
            current_row[-1] = (current_row[-1] + "\n" + stripped).strip()
    flush_row()
    return {"headers": header_row or [], "rows": rows}


def parse_wikitables(body: str) -> list[dict[str, Any]]:
    tables: list[dict[str, Any]] = []
    index = 0
    lines = (body or "").splitlines()
    while index < len(lines):
        if lines[index].lstrip().startswith("{|"):
            depth = 1
            chunk = [lines[index]]
            index += 1
            while index < len(lines) and depth > 0:
                line = lines[index]
                if line.lstrip().startswith("{|"):
                    depth += 1
                elif line.lstrip().startswith("|}"):
                    depth -= 1
                chunk.append(line)
                index += 1
            tables.append(parse_wikitable("\n".join(chunk)))
        else:
            index += 1
    return tables


_ABILITY_SECTION_RE = re.compile(
    r"(skill|abilit|encounter|phase|mechanic|attack)", re.IGNORECASE
)
_PREP_SECTION_RE = re.compile(
    r"(strategy|preparation|recommended|tips|walkthrough|guide|how to)", re.IGNORECASE
)
_DROP_SECTION_RE = re.compile(r"(drop|reward)", re.IGNORECASE)


def _extract_abilities_from_table(table: dict[str, Any], section: str) -> list[dict[str, Any]]:
    headers = table.get("headers") or []
    rows = table.get("rows") or []
    if not headers and not rows:
        return []
    lowered = [h.lower() for h in headers]
    name_col = 0
    if any(h in ("skill", "skills", "ability", "abilities", "attack", "move") for h in lowered):
        name_col = next(
            i for i, h in enumerate(lowered) if h in ("skill", "skills", "ability", "abilities", "attack", "move")
        )
    elif len(headers) > 1:
        return []  # unknown table shape
    desc_col = next(
        (i for i, h in enumerate(lowered) if any(k in h for k in ("description", "effect", "detail"))),
        1 if len(headers) > 1 else None,
    )
    abilities: list[dict[str, Any]] = []
    for row in rows:
        if len(row) <= name_col:
            continue
        name = row[name_col].strip()
        if not name or name.lower() in ("n/a", "none", "-", "—"):
            continue
        details = {
            headers[i]: row[i]
            for i in range(len(row))
            if i < len(headers) and i != name_col and row[i].strip() and row[i].strip().lower() not in ("n/a", "-")
        }
        entry: dict[str, Any] = {
            "name": name[:160],
            "description": row[desc_col].strip() if desc_col is not None and len(row) > desc_col else "",
            "section": section,
        }
        if details:
            entry["details"] = details
        abilities.append(entry)
    return abilities


def extract_abilities(sections: Sequence[tuple[int, str, str]]) -> list[dict[str, Any]]:
    abilities: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add(entry: dict[str, Any]) -> None:
        key = (entry["name"].casefold(), entry["description"][:80].casefold())
        if key in seen:
            return
        seen.add(key)
        abilities.append(entry)

    for _level, title, body in sections:
        if not _ABILITY_SECTION_RE.search(title or ""):
            continue
        for table in parse_wikitables(body):
            for entry in _extract_abilities_from_table(table, title):
                add(entry)
        body_without_tables = re.sub(r"\{\|.*?\|\}", "", body, flags=re.DOTALL)
        for raw_line in body_without_tables.splitlines():
            bullet = re.match(r"^\s*\*+\s*(.+)$", raw_line)
            if not bullet:
                continue
            raw_text = bullet.group(1).strip()
            if len(raw_text) < 4:
                continue
            bold = re.search(r"'''([^']+)'''", raw_text)
            cleaned = clean_wiki_value(raw_text).replace("\n", " ").strip()
            if not cleaned:
                continue
            if bold:
                name = clean_wiki_value(bold.group(1))
                description = cleaned
            else:
                name = cleaned[:100]
                description = cleaned
            if name and len(name) <= 160:
                add({"name": name, "description": description, "section": title})
        if len(abilities) >= 60:
            break
    return abilities


def extract_bullets(body: str, *, limit: int = 20) -> list[str]:
    body_without_tables = re.sub(r"\{\|.*?\|\}", "", body or "", flags=re.DOTALL)
    items: list[str] = []
    for raw_line in body_without_tables.splitlines():
        bullet = re.match(r"^\s*\*+\s*(.+)$", raw_line)
        if not bullet:
            continue
        cleaned = clean_wiki_value(bullet.group(1)).replace("\n", " ").strip()
        if cleaned and len(cleaned) >= 4 and cleaned not in items:
            items.append(cleaned)
        if len(items) >= limit:
            break
    return items


def extract_lead_summary(raw: str, *, max_chars: int = 520) -> str:
    sections = split_sections(raw)
    lead = sections[0][2] if sections and sections[0][0] == 0 else ""
    cleaned = clean_wiki_value(lead)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    cut = cleaned[:max_chars]
    if ". " in cut:
        cut = cut.rsplit(". ", 1)[0] + "."
    return cut.strip()


def _extract_table_summaries(
    sections: Sequence[tuple[int, str, str]], *, limit: int = 30
) -> list[str]:
    rows_out: list[str] = []
    for _level, _title, body in sections:
        for table in parse_wikitables(body):
            headers = [str(h).strip() for h in (table.get("headers") or [])]
            for row in table.get("rows") or []:
                cells = [_tidy_cell(cell) for cell in row]
                if not any(cells):
                    continue
                if headers and len(cells) <= len(headers):
                    parts = [
                        f"{headers[index]}: {cells[index]}"
                        for index in range(len(cells))
                        if cells[index] and headers[index]
                    ]
                else:
                    parts = [cell for cell in cells if cell]
                line = " | ".join(parts)
                if line and len(line) <= 420 and line not in rows_out:
                    rows_out.append(line)
                if len(rows_out) >= limit:
                    return rows_out
    return rows_out


def extract_version_history_notes(raw: str) -> list[dict[str, str]]:
    """Extract patch-note entries from ``Version history table row`` templates.

    Keeps entries that talk about resistances/damage/ailments because those are the
    fields that go stale against a ``MonsterBox`` infobox.
    """
    notes: list[dict[str, str]] = []
    marker_re = re.compile(r"\{\{\s*Version history table row\b", flags=re.IGNORECASE)
    keyword_re = re.compile(
        r"resist|vulnerab|immun|weak|damage|element|ailment|freeze|stun|slow", flags=re.IGNORECASE
    )
    for match in marker_re.finditer(raw or ""):
        body = find_template(raw[match.start() :], "Version history table row")
        if not body:
            continue
        if "|" not in body:
            continue
        body = body.split("|", 1)[1]
        parts = body.split("|")
        if len(parts) < 2:
            continue
        version = parts[0].strip()
        content = "|".join(parts[1:])
        cleaned = " ".join(clean_wiki_value(content).split())
        if not cleaned or not keyword_re.search(cleaned):
            continue
        note = {"version": version, "note": cleaned[:700]}
        if note not in notes:
            notes.append(note)
        if len(notes) >= 8:
            break
    return notes


def _extract_tip_tables(sections: Sequence[tuple[int, str, str]]) -> list[str]:
    tips: list[str] = []
    for _level, _title, body in sections:
        for table in parse_wikitables(body):
            headers = table.get("headers") or []
            lowered = [str(h).lower() for h in headers]
            tip_col = next(
                (
                    index
                    for index, header in enumerate(lowered)
                    if any(word in header for word in ("tip", "strategy", "advice"))
                ),
                None,
            )
            if tip_col is None:
                continue
            boss_col = next(
                (
                    index
                    for index, header in enumerate(lowered)
                    if "boss" in header or "encounter" in header
                ),
                0 if len(headers) > 1 else None,
            )
            for row in table.get("rows") or []:
                if len(row) <= tip_col:
                    continue
                tip = _tidy_cell(str(row[tip_col]))
                if not tip:
                    continue
                boss = ""
                if boss_col is not None and len(row) > boss_col:
                    candidate = _tidy_cell(str(row[boss_col]))
                    if candidate and candidate.lower() not in ("n/a", "none", "-", "—"):
                        boss = candidate
                text = f"{boss}: {tip}" if boss else tip
                if text not in tips:
                    tips.append(text)
    return tips


def _extract_drop_tables(sections: Sequence[tuple[int, str, str]]) -> list[str]:
    items: list[str] = []
    for _level, title, body in sections:
        if not _DROP_SECTION_RE.search(title or ""):
            continue
        for table in parse_wikitables(body):
            headers = [str(h).lower() for h in (table.get("headers") or [])]
            col = next(
                (
                    index
                    for index, header in enumerate(headers)
                    if any(word in header for word in ("item", "name", "drop", "unique", "reward"))
                ),
                None,
            )
            if col is None:
                continue
            for row in table.get("rows") or []:
                if len(row) <= col:
                    continue
                value = _tidy_cell(str(row[col]))
                if (
                    value
                    and value.lower() not in ("n/a", "none", "-", "—", "sample size", "drop chance")
                    and len(value) <= 120
                    and value not in items
                ):
                    items.append(value)
    return items


# --------------------------------------------------------------------------- entity typing / extraction

_ACT_CAT_RE = re.compile(r"^act (\d+) unique monsters$", re.IGNORECASE)


def _category_names(categories: Sequence[str]) -> set[str]:
    return {str(c).replace("Category:", "").strip().lower() for c in categories if c}


def classify_page(title: str, categories: Sequence[str], page_types: dict[str, str] | None = None) -> str | None:
    cats = _category_names(categories)
    if page_types and title in page_types:
        return page_types[title]
    if "pinnacle bosses" in cats:
        return "pinnacle_boss"
    if "trial unique monsters" in cats:
        return "trial_boss"
    if any(_ACT_CAT_RE.match(cat) for cat in cats):
        return "act_boss"
    if "encounter unique monsters" in cats:
        return "encounter_boss"
    if "encounters" in cats:
        return "encounter"
    if re.match(r"^act \d+$", title or "", flags=re.IGNORECASE):
        return "act"
    if title in ("Pinnacle encounter", "Act boss"):
        return "overview"
    if "unique monsters" in cats:
        return "unique_monster"
    return None


def _act_from_categories(categories: Sequence[str]) -> str | None:
    for cat in _category_names(categories):
        match = _ACT_CAT_RE.match(cat)
        if match:
            return f"Act {match.group(1)}"
    return None


def extract_act_region(raw: str) -> str | None:
    """Extract the region mentioned in an Act page intro ("region of [[Ogham]]")."""
    cleaned = clean_wiki_value(split_sections(raw)[0][2] if split_sections(raw) else "")
    match = re.search(r"region of ([A-Z][A-Za-z' -]+)", cleaned)
    if match:
        return match.group(1).strip()
    match = re.search(r"taking place in ([A-Z][A-Za-z' -]+)", cleaned)
    return match.group(1).strip() if match else None


def extract_boss_records(
    raw_pages: Sequence[dict[str, Any]],
    *,
    catalog: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Extract structured boss/encounter/act records from raw wiki snapshot pages."""
    catalog = catalog or {}
    page_types = {str(k): str(v) for k, v in (catalog.get("page_types") or {}).items()}
    boss_titles = set(catalog.get("boss_pages") or [])

    act_regions: dict[str, str] = {}
    for page in raw_pages:
        if re.match(r"^act \d+$", str(page.get("title") or ""), flags=re.IGNORECASE):
            region = extract_act_region(str(page.get("raw") or ""))
            if region:
                act_regions[str(page["title"]).strip()] = region

    records: list[dict[str, Any]] = []
    for page in raw_pages:
        title = str(page.get("title") or "").strip()
        raw = str(page.get("raw") or "")
        categories = [str(c) for c in (page.get("categories") or [])]
        entity_type = classify_page(title, categories, page_types)
        if entity_type is None and title in boss_titles:
            entity_type = "boss"
        if entity_type is None:
            continue
        infobox_raw = parse_monster_box(raw)
        cleaned_fields = {
            key: clean_wiki_value(value).replace("\n", " / ").strip()
            for key, value in infobox_raw.items()
            if value and key not in ("image", "imagealt")
        }
        damage_types = parse_damage_types(infobox_raw.get("damage", ""))
        resistances = parse_resistances(
            infobox_raw.get("resistance", ""), infobox_raw.get("weakness", "")
        )
        enemy_types, modifiers = parse_enemy_types_and_modifiers(infobox_raw.get("modifier", ""))
        locations = _split_lines(clean_wiki_value(infobox_raw.get("location", "")))
        sections = split_sections(raw)
        abilities = extract_abilities(sections)
        phases = [
            heading.strip()
            for _level, heading, _body in sections
            if re.search(r"\bphase\b", heading or "", flags=re.IGNORECASE)
        ]
        recommended_preparation: list[str] = []
        drops: list[str] = []
        for _level, heading, body in sections:
            if _PREP_SECTION_RE.search(heading or ""):
                bullets = extract_bullets(body)
                if bullets:
                    recommended_preparation.extend(bullets)
                else:
                    cleaned_body = clean_wiki_value(body)
                    if cleaned_body:
                        recommended_preparation.append(cleaned_body[:600])
            if _DROP_SECTION_RE.search(heading or ""):
                drops.extend(extract_bullets(body))
        for tip_text in _extract_tip_tables(sections):
            if tip_text not in recommended_preparation:
                recommended_preparation.append(tip_text)
        for drop_item in _extract_drop_tables(sections):
            if drop_item not in drops:
                drops.append(drop_item)
        tables = (
            _extract_table_summaries(sections)
            if entity_type in ("trial", "overview", "encounter")
            else []
        )
        version_notes = extract_version_history_notes(raw)
        resistance_caveat = bool(
            resistances
            and any(
                re.search(r"resist|vulnerab|immun|weak", note["note"], flags=re.IGNORECASE)
                for note in version_notes
            )
        )
        summary = extract_lead_summary(raw)
        act = _act_from_categories(categories)
        if act is None and entity_type == "act" and re.match(r"^act \d+$", title, re.IGNORECASE):
            act = title
        lead_raw = sections[0][2] if sections and sections[0][0] == 0 else ""
        lead_text = clean_wiki_value(lead_raw)
        final_boss_match = re.search(
            r"final boss of (?:the )?(?:Act|act) (\d+)", lead_text
        ) or re.search(r"\[\[Act boss[^\]]*\]\].*?\[\[Act (\d+)\]\]", raw, re.IGNORECASE)
        if final_boss_match:
            act = f"Act {final_boss_match.group(1)}"
            is_final_act_boss = True
        else:
            is_final_act_boss = bool(re.search(r"\[\[Act boss", raw, re.IGNORECASE))
        region = act_regions.get(act or "") if act else None
        if region is None and locations and entity_type in ("pinnacle_boss", "act_boss"):
            region = None  # do not guess from a location name
        encounter = None
        if entity_type in ("pinnacle_boss", "encounter_boss", "trial_boss"):
            m_enc = re.search(
                r"(?:pinnacle boss|encounter boss|boss) of (?:the )?"
                r"([A-Z][A-Za-z' -]+?)(?= (?:map mechanic|mechanic|encounter|league)|\s*[.;,])",
                lead_text,
            ) or re.search(
                r"(?:pinnacle boss|encounter boss|boss) of (?:the )?\[\[([^\]|#]+)", lead_raw, re.IGNORECASE
            )
            if m_enc:
                encounter = m_enc.group(1).strip()
        source_url = wiki_page_url(title)
        record_id = slugify_title(title)
        missing_fields: list[str] = []
        if not damage_types:
            missing_fields.append("damage_types")
        if not resistances:
            missing_fields.append("resistances")
        if not abilities:
            missing_fields.append("abilities")
        if not phases:
            missing_fields.append("phases")
        if not recommended_preparation:
            missing_fields.append("recommended_preparation")
        records.append(
            {
                "id": record_id,
                "name": title,
                "page_title": title,
                "doc_id": f"poe2wiki:{page.get('pageid', title)}",
                "entity_type": entity_type,
                "act": act,
                "region": region,
                "encounter": encounter,
                "locations": locations,
                "damage_types": damage_types,
                "resistances": resistances,
                "enemy_types": enemy_types,
                "modifiers": modifiers,
                "abilities": abilities,
                "phases": phases,
                "recommended_preparation": recommended_preparation[:20],
                "drops": drops[:20],
                "tables": tables,
                "summary": summary,
                "categories": categories,
                "fields_raw": cleaned_fields,
                "is_final_act_boss": is_final_act_boss,
                "source": {
                    "title": title,
                    "url": source_url,
                    "revision_id": str(page.get("revid") or ""),
                    "revision_timestamp": str(page.get("timestamp") or ""),
                    "license": WIKI_LICENSE,
                    "attribution": WIKI_ATTRIBUTION,
                },
                "extraction": {
                    "method": "deterministic wikitext extraction",
                    "infobox_template": "MonsterBox" if infobox_raw else None,
                    "missing_structured_fields": missing_fields,
                    "resistance_field_may_be_stale": resistance_caveat,
                    "version_history_notes": version_notes,
                    "notes": [
                        "Empty fields mean the wiki page does not expose that value in a structured form; they are not guessed.",
                        "Version-history notes are quoted from the same wiki page; when present, check them against the infobox values (wiki infoboxes can lag behind patch notes).",
                    ],
                },
            }
        )
    records.sort(key=lambda item: (item["entity_type"], item["name"]))
    return records


def enrich_boss_documents(wiki_docs: Sequence[Any], boss_records: Sequence[dict[str, Any]]) -> list[Any]:
    """Append structured combat profile/skills/preparation to matching wiki documents.

    Wiki skill tables are removed by the generic wikitext cleaner, so without this the
    ability descriptions would only exist in the structured JSON. Appending them as a
    normal ``## Skills`` section makes them retrievable/citable evidence while keeping
    the document's page/revision metadata.
    """
    import hashlib
    from dataclasses import replace

    by_doc = {record["doc_id"]: record for record in boss_records}
    enriched: list[Any] = []
    for doc in wiki_docs:
        record = by_doc.get(doc.doc_id)
        if not record:
            enriched.append(doc)
            continue
        parts: list[str] = []
        combat_lines: list[str] = []
        if record.get("damage_types"):
            combat_lines.append("Damage types: " + ", ".join(record["damage_types"]))
        if record.get("resistances"):
            combat_lines.append(
                "Resistances/weaknesses: "
                + "; ".join(_describe_resistance(entry) for entry in record["resistances"])
            )
        if record.get("enemy_types"):
            combat_lines.append("Enemy types: " + ", ".join(record["enemy_types"]))
        if combat_lines:
            parts.append("## Combat profile\n" + "\n".join(combat_lines))
        abilities = record.get("abilities") or []
        if abilities:
            lines: list[str] = []
            for ability in abilities[:40]:
                name = str(ability.get("name") or "").strip()
                description = " ".join(str(ability.get("description") or "").split())
                details = ability.get("details") or {}
                detail_text = "; ".join(
                    f"{key}: {' '.join(str(value).split())}"
                    for key, value in details.items()
                    if str(value).strip() and len(str(value)) <= 160
                )
                line = f"- {name}"
                if description and description != name:
                    line += f" — {description}"
                if detail_text:
                    line += f" ({detail_text})"
                lines.append(line)
            parts.append("## Skills\n" + "\n".join(lines))
        prep = record.get("recommended_preparation") or []
        if prep:
            parts.append(
                "## Preparation and tips\n"
                + "\n".join(f"- {' '.join(str(item).split())}" for item in prep[:12])
            )
        version_notes = (record.get("extraction") or {}).get("version_history_notes") or []
        if version_notes:
            parts.append(
                "## Version history notes\n"
                + "\n".join(
                    f"- {note.get('version') or '?'}: {' '.join(str(note.get('note') or '').split())}"
                    for note in version_notes[:6]
                )
            )
        tables = record.get("tables") or []
        if tables:
            parts.append("## Tables\n" + "\n".join(f"- {row}" for row in tables[:25]))
        extra = "\n\n".join(parts)
        if not extra:
            enriched.append(doc)
            continue
        text = (doc.text or "").rstrip() + "\n\n" + extra
        enriched.append(
            replace(doc, text=text, content_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest())
        )
    return enriched


# --------------------------------------------------------------------------- lookup / guide


def _normalize_name(value: str) -> str:
    text = fold(value or "")
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    if text.startswith("the "):
        text = text[4:]
    return text


def _record_from_row(row: sqlite3.Row) -> dict[str, Any]:
    def loads(value: str, default: Any) -> Any:
        try:
            return json.loads(value) if value else default
        except json.JSONDecodeError:
            return default

    return {
        "id": row["id"],
        "name": row["name"],
        "page_title": row["page_title"],
        "entity_type": row["entity_type"],
        "act": row["act"],
        "region": row["region"],
        "encounter": row["encounter"] if "encounter" in row.keys() else None,
        "locations": loads(row["locations"], []),
        "damage_types": loads(row["damage_types"], []),
        "resistances": loads(row["resistances"], []),
        "enemy_types": loads(row["enemy_types"], []),
        "abilities": loads(row["abilities"], []),
        "phases": loads(row["phases"], []),
        "recommended_preparation": loads(row["recommended_preparation"], []),
        "drops": loads(row["drops"], []),
        "tables": loads(row["tables"], []) if "tables" in row.keys() else [],
        "summary": row["summary"],
        "categories": loads(row["categories"], []),
        "fields_raw": loads(row["fields_raw"], {}),
        "source": {
            "title": row["page_title"],
            "url": row["source_url"],
            "revision_id": row["revision_id"],
            "revision_timestamp": row["revision_timestamp"],
            "license": WIKI_LICENSE,
            "attribution": WIKI_ATTRIBUTION,
        },
        "extraction": loads(row["extraction"], {}),
    }


def _boss_table_available(conn: sqlite3.Connection) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='bosses'"
    ).fetchone()
    return row is not None


def lookup_boss(
    conn: sqlite3.Connection, query: str, *, kind: str = "boss"
) -> dict[str, Any]:
    """Look up a structured boss/encounter/act record in ``knowledge.sqlite``."""
    q = (query or "").strip()
    if not q:
        return {"found": False, "query": query, "reason": "empty_query", "candidates": []}
    if not _boss_table_available(conn):
        return {
            "found": False,
            "query": query,
            "reason": "boss_table_missing",
            "candidates": [],
            "hint": "Rebuild the knowledge corpus with `exile-mentor build-knowledge` (schema v2 adds boss tables).",
        }
    rows = conn.execute("SELECT * FROM bosses ORDER BY name").fetchall()
    wanted_type = "encounter" if kind == "encounter" else None
    target = _normalize_name(q)
    target_slug = slugify_title(q)
    exact: list[sqlite3.Row] = []
    candidates: list[tuple[int, sqlite3.Row]] = []
    for row in rows:
        if wanted_type and row["entity_type"] != wanted_type and (
            kind == "encounter" and row["entity_type"] not in ("encounter", "overview")
        ):
            continue
        names = {_normalize_name(row["name"]), _normalize_name(row["page_title"]), row["id"]}
        if target in names or target_slug == row["id"]:
            exact.append(row)
            continue
        score = 0
        for name in names:
            if target and (target in name or name in target):
                score = max(score, 60)
            else:
                qt = set(target.split())
                nt = set(name.split())
                if qt and nt:
                    overlap = len(qt & nt) / len(qt | nt)
                    if overlap >= 0.5:
                        score = max(score, int(overlap * 50))
        if score:
            candidates.append((score, row))
    if exact:
        row = exact[0]
        record = _record_from_row(row)
        result: dict[str, Any] = {
            "found": True,
            "kind": "boss",
            "entry": record,
            "source": {
                "dataset": "poe2wiki",
                "ref": f"wiki:{record['page_title']}",
                "url": record["source"]["url"],
                "revision_id": record["source"]["revision_id"],
                "revision_timestamp": record["source"]["revision_timestamp"],
                "license": WIKI_LICENSE,
                "attribution": WIKI_ATTRIBUTION,
            },
        }
        others = [
            {"kind": "boss", "id": r["id"], "name": r["name"], "entity_type": r["entity_type"]}
            for r in rows
            if r["id"] != row["id"]
            and (_normalize_name(r["name"]) == target or slugify_title(r["name"]) == target_slug)
        ]
        if len(exact) > 1 or others:
            other_rows = exact[1:] if len(exact) > 1 else []
            result["other_matches"] = [
                {"kind": "boss", "id": r["id"], "name": r["name"], "entity_type": r["entity_type"]}
                for r in other_rows
            ] + others
        return result
    candidates.sort(key=lambda pair: (-pair[0], pair[1]["name"]))
    return {
        "found": False,
        "query": query,
        "kind": "boss" if kind != "encounter" else "encounter",
        "candidates": [
            {
                "kind": "boss",
                "id": row["id"],
                "name": row["name"],
                "entity_type": row["entity_type"],
                "act": row["act"],
            }
            for _score, row in candidates[:15]
        ],
    }


def _boss_chunks(conn: sqlite3.Connection, record: dict[str, Any], *, limit: int = 4) -> list[dict[str, Any]]:
    row = conn.execute(
        "SELECT doc_id FROM documents WHERE source='poe2wiki' AND title = ?",
        (record["page_title"],),
    ).fetchone()
    if row is None:
        return []
    doc_id = row["doc_id"]
    chunks = conn.execute(
        "SELECT c.chunk_id, c.doc_id, c.section, c.text, d.title, d.source, d.url, d.license, d.attribution "
        "FROM chunks c JOIN documents d ON d.doc_id = c.doc_id WHERE c.doc_id = ? ORDER BY c.ord",
        (doc_id,),
    ).fetchall()
    priority_prefixes = (
        "encounter",
        "phase",
        "skills",
        "abilities",
        "mechanics",
        "preparation",
        "strategy",
        "combat profile",
        "tables",
        "drops",
        "rewards",
        "lore",
    )
    scored: list[tuple[int, int, dict[str, Any]]] = []
    for row in chunks:
        section = (row["section"] or "").lower().strip()
        rank = next(
            (index for index, prefix in enumerate(priority_prefixes) if section.startswith(prefix)),
            len(priority_prefixes) + 1,
        )
        # Non-gameplay sections ("Atlas passive skill points", "Trivia", "Videos", ...) go last.
        scored.append((rank, int(row["chunk_id"].split("#")[-1]) if "#" in row["chunk_id"] else 0, dict(row)))
    scored.sort(key=lambda item: (item[0], item[1]))
    results = []
    for _rank, _ord, item in scored[:limit]:
        item["retrieval"] = "boss_document"
        results.append(item)
    return results


_DAMAGE_TYPE_TR = {
    "physical": "fiziksel",
    "fire": "ateş",
    "cold": "soğuk",
    "lightning": "yıldırım",
    "chaos": "kaos",
    "elemental": "elemental",
    "poison": "zehir",
    "bleeding": "kanama",
}
_ENTITY_TYPE_TR = {
    "act_boss": "akt bossu",
    "pinnacle_boss": "zirve bossu",
    "trial_boss": "trial bossu",
    "encounter_boss": "karşılaşma bossu",
    "unique_monster": "benzersiz canavar",
    "encounter": "karşılaşma",
    "trial": "trial",
    "act": "akt",
    "overview": "genel bakış",
    "boss": "boss",
}
_MISSING_FIELD_TR = {
    "damage_types": "hasar türleri",
    "resistances": "direnç/zayıflık",
    "abilities": "yetenekler",
    "phases": "fazlar",
    "recommended_preparation": "hazırlık önerileri",
    "drops": "drop bilgisi",
    "enemy_types": "düşman türleri",
}
_STRENGTH_TR = {"strong": "güçlü", "weak": "zayıf"}


def _describe_resistance(entry: dict[str, Any], lang: str = "en") -> str:
    dtype = str(entry.get("damage_type") or "?")
    if lang == "tr":
        dtype = _DAMAGE_TYPE_TR.get(dtype, dtype)
    value = entry.get("value")
    kind = entry.get("kind") or "resistance"
    strength = entry.get("strength")
    context = entry.get("context")
    parts = [dtype]
    if value:
        parts.append(str(value))
    if kind == "weakness":
        parts.append("(zayıflık)" if lang == "tr" else "(weakness)")
    elif strength and strength != "normal":
        if lang == "tr":
            parts.append(f"({_STRENGTH_TR.get(str(strength), str(strength))})")
        else:
            parts.append(f"({strength})")
    if context:
        parts.append(f"[{context}]")
    return " ".join(parts)


def _localized_act(value: str | None, lang: str) -> str | None:
    if not value:
        return None
    if lang == "tr":
        match = re.match(r"^Act (\d+)$", value, flags=re.IGNORECASE)
        if match:
            return f"{match.group(1)}. Perde"
    return value


def _localized_label(mapping: dict[str, str], value: Any, lang: str) -> str:
    text = str(value or "")
    if lang == "tr":
        return mapping.get(text, text)
    return text


def _coverage(record: dict[str, Any]) -> dict[str, Any]:
    fields = {
        "locations": bool(record.get("locations")),
        "damage_types": bool(record.get("damage_types")),
        "resistances": bool(record.get("resistances")),
        "abilities": bool(record.get("abilities")),
        "phases": bool(record.get("phases")),
        "recommended_preparation": bool(record.get("recommended_preparation")),
        "drops": bool(record.get("drops")),
    }
    present = sum(1 for value in fields.values() if value)
    return {
        "fields": fields,
        "present": present,
        "total": len(fields),
        "percent": round(100 * present / len(fields), 1),
        "missing": [name for name, value in fields.items() if not value],
    }


def _derived_advice(record: dict[str, Any], lang: str) -> list[dict[str, Any]]:
    """Small deterministic, clearly-labelled heuristics derived from structured fields.

    These are not quoted wiki advice; they only restate the implications of damage
    types/resistances/ability names and never invent numeric thresholds or drops.
    """
    advice: list[dict[str, Any]] = []

    def add(text: str, basis: list[str]) -> None:
        advice.append({"kind": "derived_heuristic", "text": text, "basis": basis})

    damage = [
        _DAMAGE_TYPE_TR.get(item, item) if lang == "tr" else item
        for item in (record.get("damage_types") or [])
    ]
    weak = list(
        dict.fromkeys(
            _DAMAGE_TYPE_TR.get(item["damage_type"], item["damage_type"])
            if lang == "tr"
            else item["damage_type"]
            for item in (record.get("resistances") or [])
            if item.get("kind") == "weakness"
        )
    )
    resisted = list(
        dict.fromkeys(
            _DAMAGE_TYPE_TR.get(item["damage_type"], item["damage_type"])
            if lang == "tr"
            else item["damage_type"]
            for item in (record.get("resistances") or [])
            if item.get("kind") == "resistance"
        )
    )
    if damage:
        joined = ", ".join(damage)
        if lang == "tr":
            add(
                f"Boss'un hasar türleri: {joined}. Savunmada bu türleri (direnç/azaltma/kaçınma) kontrol et.",
                ["damage_types"],
            )
        else:
            add(f"The boss deals {joined} damage; check your mitigation and avoidance plan for those types.", ["damage_types"])
    if resisted:
        joined = ", ".join(resisted)
        if lang == "tr":
            add(f"Boss {joined} hasarına dirençli; bu türlerdeki hasar azalır.", ["resistances"])
        else:
            add(f"The boss resists {joined}; part of that damage type will be reduced.", ["resistances"])
    if weak:
        joined = ", ".join(weak)
        if lang == "tr":
            add(f"Boss'un {joined} zayıflığı var; bu türde hasar vermek avantajlı olabilir.", ["resistances"])
        else:
            add(f"The boss is weak to {joined}; damage of that type may be advantageous.", ["resistances"])
    abilities = record.get("abilities") or []
    if abilities:
        if lang == "tr":
            add(f"{len(abilities)} kayıtlı yetenek var; uzun menzilli/alan yeteneklerini telegraph üzerinden kaçın.", ["abilities"])
        else:
            add(f"There are {len(abilities)} recorded abilities; avoid long-range/AoE skills by reading their telegraphs.", ["abilities"])
    if not record.get("recommended_preparation"):
        if lang == "tr":
            add("Wiki bu boss için yapılandırılmış hazırlık önerisi vermiyor; aşağıdaki atıflı pasajları kullan.", ["recommended_preparation"])
        else:
            add("The wiki exposes no structured preparation advice for this boss; use the cited passages below.", ["recommended_preparation"])
    return advice


def boss_guide(
    conn: sqlite3.Connection,
    paths: Any,
    boss: str,
    *,
    locale: str = "tr",
    evidence_k: int = 5,
    embedder: Any | None = None,
) -> dict[str, Any]:
    """Structured boss record + cited wiki evidence for "how do I beat X?" questions."""
    from exile_mentor.knowledge.retrieval import hybrid_search

    lang = locale.strip().lower()
    if lang not in ("tr", "en"):
        raise ValueError("Unsupported boss guide locale: expected 'tr' or 'en'.")
    if not (1 <= evidence_k <= 10):
        raise ValueError("evidence_k must be between 1 and 10.")
    lookup = lookup_boss(conn, boss, kind="boss")
    query_text = " ".join(
        part for part in (
            boss,
            "" if lookup.get("found") else "",
            "encounter mechanics strategy damage resistance",
        ) if part
    ).strip()
    try:
        hybrid = hybrid_search(conn, paths, query_text, k=evidence_k, source="poe2wiki", embedder=embedder)
    except Exception as exc:  # noqa: BLE001
        hybrid = {
            "retrieval": {"mode": "unavailable", "dense_error": f"{type(exc).__name__}: {exc}"},
            "results": [],
            "notes": ["Hybrid retrieval failed."],
        }
    passages: list[dict[str, Any]] = []
    if lookup.get("found"):
        record = lookup["entry"]
        passages.extend(_boss_chunks(conn, record, limit=min(4, evidence_k)))
    seen = {p["chunk_id"] for p in passages}
    for item in hybrid.get("results") or []:
        if item["chunk_id"] in seen:
            continue
        passages.append(item)
        seen.add(item["chunk_id"])
        if len(passages) >= evidence_k:
            break
    passages = passages[:evidence_k]

    if not lookup.get("found"):
        result: dict[str, Any] = {
            "found": False,
            "query": boss,
            "locale": lang,
            "candidates": lookup.get("candidates") or [],
            "reason": lookup.get("reason") or "not_found_in_boss_table",
            "evidence": {
                "available": bool(passages),
                "mode": (hybrid.get("retrieval") or {}).get("mode"),
                "dense_error": (hybrid.get("retrieval") or {}).get("dense_error"),
                "results": passages,
                "notes": hybrid.get("notes") or [],
            },
            "hint": (
                "Yapılandırılmış boss/karşılaşma kaydı eşleşmedi. Wiki kanıtı için search_knowledge "
                "kullanın; mekanikleri uydurmayın."
                if lang == "tr"
                else "No structured boss/encounter record matched. Use search_knowledge for wiki evidence; do not invent mechanics."
            ),
        }
        result["evidence"]["notes"] = (
            [
                "Yapılandırılmış alanlar wiki MonsterBox/bölümlerinden çıkarıldı; boş alanlar tahmin edilmedi.",
                "Kanıt pasajları PoE2 Wiki'den kaynak dilinde (İngilizce) alıntıdır; cevabı kullanıcının diline çevirerek özetleyin, chunk id/URL ve lisansları koruyun.",
                "Türetilmiş öneriler yalnızca yapılandırılmış alanlardan çıkarılan heuristic'lerdir; wiki alıntısı değildir.",
            ]
            if lang == "tr"
            else [
                "Structured fields come from the wiki MonsterBox/sections; empty fields are not guessed.",
                "Evidence passages are quoted in their source language (English PoE2 Wiki); translate/summarise them in the user's language and keep chunk ids/URLs/licenses.",
                "Derived advice is a heuristic restatement of structured fields, not a wiki quote.",
            ]
        )
        result["coverage"] = None
        result["derived_advice"] = []
        result["preparation"] = None
        return result

    record = lookup["entry"]
    missing_fields = (record.get("extraction") or {}).get("missing_structured_fields") or []
    evidence_available = bool(passages) and any(
        p.get("source") == "poe2wiki" for p in passages
    )
    damage_types = record.get("damage_types") or []
    damage = ", ".join(
        _localized_label(_DAMAGE_TYPE_TR, item, lang) for item in damage_types
    )
    resistances = "; ".join(
        _describe_resistance(r, lang) for r in (record.get("resistances") or [])
    )
    locations = ", ".join(record.get("locations") or [])
    abilities = record.get("abilities") or []
    phases = record.get("phases") or []
    prep = record.get("recommended_preparation") or []
    if lang == "tr":
        entity_label = _localized_label(_ENTITY_TYPE_TR, record.get("entity_type") or "boss", lang)
        parts = [f"{record['name']} ({entity_label})"]
        if record.get("act"):
            parts.append(f"akt: {_localized_act(record['act'], lang)}")
        if record.get("region"):
            parts.append(f"bölge: {record['region']}")
        if record.get("encounter"):
            parts.append(f"karşılaşma: {record['encounter']}")
        if locations:
            parts.append(f"konum: {locations}")
        if damage:
            parts.append(f"hasar türleri: {damage}")
        if resistances:
            parts.append(f"direnç/zayıflık: {resistances}")
        if abilities:
            parts.append(f"yetenek kaydı: {len(abilities)}")
        if phases:
            parts.append(f"fazlar: {', '.join(phases)}")
        if prep:
            parts.append(f"hazırlık notu: {len(prep)}")
        summary_text = " | ".join(parts)
        if missing_fields:
            missing_tr = ", ".join(_localized_label(_MISSING_FIELD_TR, field, lang) for field in missing_fields)
            summary_text += f" | yapılandırılmış veri yok: {missing_tr} (kanıt pasajlarına bakın)"
        extraction = record.get("extraction") or {}
        if extraction.get("resistance_field_may_be_stale"):
            versions = ", ".join(
                str(note.get("version")) for note in (extraction.get("version_history_notes") or [])[:3]
            )
            summary_text += (
                f" | dikkat: sürüm geçmişi direnç değişikliklerinden söz ediyor ({versions}); "
                "infobox değerini güncel kabul etmeden önce kanıt pasajlarını okuyun"
            )
        summary_text += (
            f" | kanıt: {len(passages)} pasaj" if passages else " | kanıt bulunamadı"
        )
    else:
        parts = [f"{record['name']} ({record.get('entity_type') or 'boss'})"]
        if record.get("act"):
            parts.append(f"act: {record['act']}")
        if record.get("region"):
            parts.append(f"region: {record['region']}")
        if record.get("encounter"):
            parts.append(f"encounter: {record['encounter']}")
        if locations:
            parts.append(f"location: {locations}")
        if damage:
            parts.append(f"damage types: {damage}")
        if resistances:
            parts.append(f"resistances/weaknesses: {resistances}")
        if abilities:
            parts.append(f"recorded abilities: {len(abilities)}")
        if phases:
            parts.append(f"phases: {', '.join(phases)}")
        if prep:
            parts.append(f"preparation notes: {len(prep)}")
        summary_text = " | ".join(parts)
        if missing_fields:
            summary_text += f" | no structured data: {', '.join(missing_fields)} (see evidence passages)"
        extraction = record.get("extraction") or {}
        if extraction.get("resistance_field_may_be_stale"):
            versions = ", ".join(
                str(note.get("version")) for note in (extraction.get("version_history_notes") or [])[:3]
            )
            summary_text += (
                f" | caveat: version history mentions resistance changes ({versions}); "
                "read the cited passages before treating the infobox value as current"
            )
        summary_text += (
            f" | evidence: {len(passages)} passages" if passages else " | no evidence passages found"
        )
    coverage = _coverage(record)
    derived_advice = _derived_advice(record, lang)
    preparation = {
        "status": "wiki_stated" if prep else ("derived_only" if derived_advice else "missing"),
        "wiki_stated": prep,
        "derived": derived_advice,
    }
    return {
        "found": True,
        "query": boss,
        "locale": lang,
        "boss": record,
        "missing_structured_fields": missing_fields,
        "coverage": coverage,
        "preparation": preparation,
        "derived_advice": derived_advice,
        "evidence": {
            "available": evidence_available,
            "mode": (hybrid.get("retrieval") or {}).get("mode"),
            "dense_error": (hybrid.get("retrieval") or {}).get("dense_error"),
            "query": query_text,
            "results": passages,
            "source_language": "en",
            "notes": (
                [
                    "Yapılandırılmış alanlar wiki MonsterBox/bölümlerinden çıkarıldı; boş alanlar tahmin edilmedi.",
                    "Faz mekanikleri ve hazırlık için atıflı pasajları kullanın; chunk id/URL ve lisansları koruyun.",
                    "Kanıt pasajları PoE2 Wiki'den kaynak dilinde (İngilizce) alıntıdır; cevabı kullanıcının diline çevirerek özetleyin.",
                    "Türetilmiş öneriler wiki alıntısı değil, yapılandırılmış alanlardan çıkarılan heuristic'lerdir.",
                ]
                if lang == "tr"
                else [
                    "Structured fields come from the wiki MonsterBox/sections; empty fields are not guessed.",
                    "Use the cited passages for phase mechanics and preparation advice; cite chunk ids/URLs and keep licenses.",
                    "Evidence passages are quoted in their source language (English PoE2 Wiki); translate/summarise them in the user's language.",
                    "Derived advice is a heuristic restatement of structured fields, not a wiki quote.",
                ]
            ),
        },
        "summary_text": summary_text,
    }
