"""Deterministic parser for Path of Exile 2 clipboard item text (Ctrl+C).

Two clipboard layouts exist in the wild and both are supported:

* **Plain** — stat lines only, optional trailing hints such as ``(rune)`` or
  ``(enchant)``.
* **Annotated** (advanced item descriptions) — a ``{ Prefix Modifier "Jagged"
  (Tier: 1) — Damage, Physical }`` line precedes its stat lines, and rolls are
  written as ``value(min-max)``.

English and Turkish labels are recognized (see :mod:`exile_mentor.parser.locales`).
The parser never guesses about game balance. It extracts structure (item
header, properties, requirements, sockets, item level, flags, mod blocks,
prose), stores canonical English keys for the structural fields, and normalises
every mod line into a comparable ``#`` template so the data layer can attach
tiers and ranges.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from exile_mentor.parser.locales import (
    canonical_flag_word,
    canonical_header_key,
    canonical_item_class,
    canonical_property_key,
    canonical_rarity,
    canonical_requirement_flag,
    canonical_requirement_name,
    canonical_trailing_tag,
    detect_locale,
    is_requirements_starter,
    map_annotation_label,
    parse_granted_skill_line,
    parse_item_level_line,
    parse_note_line,
    parse_sockets_line,
    strip_requirements_starter,
)
from exile_mentor.textnorm import collapse_space, normalize_template

SEPARATOR_RE = re.compile(r"^-{8,}\s*$")
_KV_RE = re.compile(r"^(?P<key>[^:{}]{1,60}?):\s*(?P<value>.*)$")
_TRAILING_TAG_RE = re.compile(r"\s+\(([^()]+)\)\s*$")
_ROLL_RE = re.compile(
    r"(?<![\w.])([+-]?\d+(?:\.\d+)?)\((-?\d+(?:\.\d+)?)\s*[-–—]\s*(-?\d+(?:\.\d+)?)\)"
)
_PAREN_RE = re.compile(r"\(([^()]*)\)")
_ANNOTATION_SPLIT_RE = re.compile(r"\s+[—–]\s+|\s+-\s+")
_TIER_RE = re.compile(r"\(\s*(?:Tier|Kadem|Basamak|Seviye)\s*:\s*(\d+)\s*\)", re.IGNORECASE)
_QUOTED_RE = re.compile(r'"([^"]*)"')
_REQ_A_RE = re.compile(
    r"^(?P<name>[^\W\d_]+)\s*:?\s*(?P<value>[+-]?\d+)(?:\s*\((?P<flag>[^()]+)\))?$",
    re.UNICODE,
)
_REQ_B_RE = re.compile(
    r"^(?P<value>\d+)(?:\s*\((?P<flag>[^()]+)\))?\s*(?P<name>[^\W\d_]+)$",
    re.UNICODE,
)
FLAG_WORDS = {"corrupted", "split", "mirrored", "unidentified", "fractured", "sanctified"}

PLAIN_MOD_TAGS = ("rune", "enchant", "implicit", "crafted", "fractured", "desecrated")

KNOWN_PROPERTY_KEYS = {
    "Quality",
    "Physical Damage",
    "Elemental Damage",
    "Fire Damage",
    "Cold Damage",
    "Lightning Damage",
    "Chaos Damage",
    "Critical Hit Chance",
    "Critical Damage Bonus",
    "Attacks per Second",
    "Reload Time",
    "Energy Shield",
    "Runic Ward",
    "Armour",
    "Evasion Rating",
    "Spirit",
    "Level",
    "Attack Damage",
    "Reservation",
    "Stack Size",
    "Limited to",
    "Radius",
    "Waystone Tier",
    "Item Quantity",
    "Item Rarity",
    "Monster Level",
    "Charm Slots",
    "Flask Slots",
    "Requires",
    "Sockets",
    "Item Level",
    "Note",
}

STAT_PREFIXES = (
    "Cannot ",
    "Has ",
    "Grants ",
    "Allocates ",
    "Enemies ",
    "Enemy ",
    "You ",
    "Your ",
    "Skills ",
    "Skill ",
    "Nearby ",
    "Minions ",
    "Minion ",
    "Totems ",
    "Totem ",
    "Allies ",
    "Ally ",
    "While ",
    "When ",
    "Every ",
    "Gain ",
    "Gains ",
    "Lose ",
    "Life ",
    "Mana ",
    "Spirit ",
    "Stun ",
    "Hits ",
    "Hit ",
    "Attack ",
    "Attacks ",
    "Spells ",
    "Spell ",
    "Projectiles ",
    "Projectile ",
    "Curse ",
    "Curses ",
    "Immune ",
    "Unaffected ",
    "Corpses ",
    "Remnants ",
    "Charms ",
    "Damage ",
    "Base ",
    "Trigger ",
    "Exert ",
    "Warcries ",
    "Banners ",
    "Companions ",
    "Companion ",
    "Presence ",
    "Aura ",
    "Offering ",
    "Chaining ",
    "Piercing ",
    "Leeches ",
    "Leech ",
    "Regenerate ",
    "Recover ",
    "Reserve ",
    "Reserves ",
    "Converted ",
    "Convert ",
    "Added ",
    "Adds ",
    "Combat ",
    "Killing ",
    "Ignite ",
    "Freeze ",
    "Shock ",
    "Poison ",
    "Bleed ",
    "Bleeding ",
    "Critical ",
    "Elemental ",
    "Physical ",
    "Fire ",
    "Cold ",
    "Lightning ",
    "Chaos ",
    "Global ",
    "Local ",
    "Supported ",
    "Socketed ",
    "Movement ",
    "Modifiers ",
    "Rolling ",
    "Travel ",
    "Dodge ",
    "Perfect ",
    "Combo ",
    "Pin ",
    "Heavy ",
    "Daze ",
    "Surrounded ",
    "Empowered ",
    "Exposure ",
    "Withered ",
    "Blind ",
    "Maim ",
    "Hinder ",
    "Intimidate ",
    "Crush ",
    "Break ",
    "Aftershock ",
    "Shapeshift ",
    "Shapeshifting ",
    "Banner ",
    "Warcry ",
    "Meta ",
    "Persistent ",
    "Channelling ",
)

SUPPORTED_LOCALES = ("en", "tr")


def _num(value: str | float | int) -> int | float:
    number = float(value)
    return int(number) if number.is_integer() else number


@dataclass
class RollValue:
    value: int | float
    min: int | float | None = None
    max: int | float | None = None


@dataclass
class ItemMod:
    category: str
    generation_type: str | None
    text: str
    template: str
    raw_text: str
    affix: str | None = None
    tier: int | None = None
    tags: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    rolls: list[RollValue] = field(default_factory=list)
    annotated: bool = False


@dataclass
class ItemProperty:
    key: str
    value: str
    raw: str
    flags: list[str] = field(default_factory=list)
    numbers: list[int | float] = field(default_factory=list)


@dataclass
class Requirement:
    name: str
    value: int | None
    text: str
    augmented: bool = False
    unmet: bool = False


@dataclass
class ParsedItem:
    item_class: str | None
    rarity: str | None
    name: str | None
    base_name: str | None
    name_lines: list[str]
    content_kind: str
    properties: list[ItemProperty]
    properties_misc: list[str]
    requirements: list[Requirement]
    sockets: list[str] | None
    item_level: int | None
    mods: list[ItemMod]
    flags: list[str]
    note: str | None
    granted_skills: list[str]
    prose_sections: list[str]
    locale: str
    raw_text: str

    def to_dict(self) -> dict[str, Any]:
        from dataclasses import asdict

        return asdict(self)


# --------------------------------------------------------------------------- helpers


def _extract_rolls(line: str) -> tuple[str, list[RollValue]]:
    rolls: list[RollValue] = []

    def repl(match: re.Match[str]) -> str:
        rolls.append(
            RollValue(
                value=_num(match.group(1)),
                min=_num(match.group(2)),
                max=_num(match.group(3)),
            )
        )
        return match.group(1)

    cleaned = _ROLL_RE.sub(repl, line)
    cleaned = cleaned.replace("()", "")
    return cleaned, rolls


def _split_notes(line: str) -> tuple[str, list[str]]:
    parts = _ANNOTATION_SPLIT_RE.split(line, maxsplit=1)
    if len(parts) == 1:
        return line.strip(), []
    return parts[0].strip(), [p.strip() for p in re.split(r"\s+[—–]\s+|\s+-\s+", parts[1]) if p.strip()]


@dataclass
class _Annotation:
    category: str
    generation_type: str | None
    affix: str | None
    tier: int | None
    tags: list[str]
    notes: list[str]


def _parse_annotation(line: str) -> _Annotation | None:
    inner = line.strip()
    if not (inner.startswith("{") and inner.endswith("}")):
        return None
    inner = inner[1:-1].strip()
    parts = [p.strip() for p in _ANNOTATION_SPLIT_RE.split(inner) if p.strip()]
    if not parts:
        return None
    head = parts[0]
    affix_match = _QUOTED_RE.search(head)
    affix = affix_match.group(1) if affix_match else None
    tier_match = _TIER_RE.search(head)
    tier = int(tier_match.group(1)) if tier_match else None
    label = _TIER_RE.sub("", _QUOTED_RE.sub("", head)).strip()
    category, generation_type = map_annotation_label(label)
    tags: list[str] = []
    notes: list[str] = []
    for part in parts[1:]:
        if re.search(r"\d", part) or "%" in part:
            notes.append(part)
        else:
            tags.extend(t.strip() for t in part.split(",") if t.strip())
    return _Annotation(category, generation_type, affix, tier, tags, notes)


def _looks_like_stat(line: str) -> bool:
    tag_match = _TRAILING_TAG_RE.search(line)
    if tag_match and canonical_trailing_tag(tag_match.group(1)):
        return True
    if re.search(r"\d", line):
        return True
    return line.startswith(STAT_PREFIXES)


def _parse_annotated_section(lines: list[str]) -> list[ItemMod]:
    mods: list[ItemMod] = []
    current: _Annotation | None = None
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("{") and stripped.endswith("}"):
            current = _parse_annotation(stripped)
            continue
        stat_part, line_notes = _split_notes(stripped)
        cleaned, rolls = _extract_rolls(stat_part)
        text = collapse_space(cleaned)
        annotation = current or _Annotation("explicit", None, None, None, [], [])
        mods.append(
            ItemMod(
                category=annotation.category,
                generation_type=annotation.generation_type,
                text=text,
                template=normalize_template(text),
                raw_text=stripped,
                affix=annotation.affix,
                tier=annotation.tier,
                tags=list(annotation.tags),
                notes=line_notes + list(annotation.notes),
                rolls=rolls,
                annotated=True,
            )
        )
    return mods


def _parse_plain_mod_section(lines: list[str]) -> list[ItemMod]:
    mods: list[ItemMod] = []
    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            continue
        category = "explicit"
        body = stripped
        tag_match = _TRAILING_TAG_RE.search(stripped)
        if tag_match:
            canonical_tag = canonical_trailing_tag(tag_match.group(1))
            if canonical_tag:
                category = canonical_tag
                body = stripped[: tag_match.start()].rstrip()
        stat_part, notes = _split_notes(body)
        cleaned, rolls = _extract_rolls(stat_part)
        text = collapse_space(cleaned)
        mods.append(
            ItemMod(
                category=category,
                generation_type=None,
                text=text,
                template=normalize_template(text),
                raw_text=stripped,
                notes=notes,
                rolls=rolls,
                annotated=False,
            )
        )
    return mods


def _parse_property(line: str, canonical_key: str | None = None) -> ItemProperty:
    match = _KV_RE.match(line.strip())
    if not match:  # pragma: no cover - callers check _KV_RE first
        return ItemProperty(key="", value=line.strip(), raw=line.strip())
    key = canonical_key or canonical_property_key(match.group("key")) or match.group("key").strip()
    value = match.group("value").strip()
    flags = [f.strip().lower() for f in _PAREN_RE.findall(value) if f.strip()]
    value_wo_flags = _PAREN_RE.sub("", value).strip()
    numbers = [_num(n) for n in re.findall(r"\d+(?:\.\d+)?", value_wo_flags)]
    return ItemProperty(key=key, value=value_wo_flags, raw=line.strip(), flags=flags, numbers=numbers)


def _parse_requirements(lines: list[str]) -> list[Requirement]:
    chunks: list[str] = []
    for line in lines:
        body = strip_requirements_starter(line) if is_requirements_starter(line) else line.strip()
        if not body:
            continue
        chunks.extend(part.strip() for part in body.split(",") if part.strip())
    result: list[Requirement] = []
    for chunk in chunks:
        match = _REQ_A_RE.match(chunk)
        if match and canonical_requirement_name(match.group("name")):
            name = canonical_requirement_name(match.group("name")) or "Other"
            value: int | None = int(match.group("value"))
            raw_flag = match.group("flag")
        else:
            match_b = _REQ_B_RE.match(chunk)
            if match_b and canonical_requirement_name(match_b.group("name")):
                name = canonical_requirement_name(match_b.group("name")) or "Other"
                value = int(match_b.group("value"))
                raw_flag = match_b.group("flag")
            else:
                flags = [f.lower() for f in _PAREN_RE.findall(chunk)]
                text = _PAREN_RE.sub("", chunk).strip()
                flag_canon = [canonical_requirement_flag(f) for f in flags]
                result.append(
                    Requirement(
                        name="Other",
                        value=None,
                        text=text,
                        augmented="augmented" in flag_canon,
                        unmet="unmet" in flag_canon,
                    )
                )
                continue
        flag = canonical_requirement_flag(raw_flag)
        result.append(
            Requirement(
                name=name,
                value=value,
                text=chunk,
                augmented=flag == "augmented",
                unmet=flag == "unmet",
            )
        )
    return result


# --------------------------------------------------------------------------- main entry


def parse_item_text(text: str, locale: str = "en") -> ParsedItem:
    """Parse Path of Exile 2 clipboard item text into a structured item.

    ``locale`` is ``en``, ``tr`` or ``auto`` (detect from header labels).
    """
    normalized = text.replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")
    resolved_locale = detect_locale(normalized) if locale in ("auto", "") else locale.lower()
    if resolved_locale not in SUPPORTED_LOCALES:
        raise ValueError(
            f"Unsupported locale {locale!r}. Expected one of: auto, {', '.join(SUPPORTED_LOCALES)}."
        )
    raw_lines = normalized.split("\n")

    blocks: list[list[str]] = [[]]
    for line in raw_lines:
        if SEPARATOR_RE.match(line.strip()):
            blocks.append([])
        else:
            blocks[-1].append(line.rstrip())

    header_lines = [line.strip() for line in blocks[0] if line.strip()]
    item_class_raw: str | None = None
    rarity: str | None = None
    name_lines: list[str] = []
    for line in header_lines:
        header_kind = None
        header_value = ""
        if ":" in line:
            raw_key, raw_value = line.split(":", 1)
            header_kind = canonical_header_key(raw_key)
            header_value = raw_value.strip()
        if header_kind == "item_class":
            item_class_raw = header_value
        elif header_kind == "rarity":
            rarity = canonical_rarity(header_value) or header_value.title() or None
        else:
            name_lines.append(line)
    item_class = canonical_item_class(item_class_raw) if item_class_raw else None

    if rarity in ("Rare", "Unique"):
        if len(name_lines) >= 2:
            name, base_name = name_lines[0], name_lines[1]
        elif name_lines:
            name, base_name = name_lines[0], None
        else:
            name = base_name = None
    elif rarity == "Magic":
        name = name_lines[0] if name_lines else None
        base_name = name
    elif rarity == "Normal":
        name = None
        base_name = name_lines[0] if name_lines else None
    else:
        name = name_lines[0] if name_lines else None
        base_name = name_lines[0] if name_lines else None

    cls_low = (item_class or "").lower()
    if rarity == "Currency":
        content_kind = "currency"
    elif rarity == "Gem" or "gem" in cls_low:
        content_kind = "gem"
    else:
        content_kind = "equipment"

    properties: list[ItemProperty] = []
    properties_misc: list[str] = []
    requirements: list[Requirement] = []
    sockets: list[str] | None = None
    item_level: int | None = None
    mods: list[ItemMod] = []
    flags: list[str] = []
    note: str | None = None
    granted_skills: list[str] = []
    prose_sections: list[str] = []

    for block in blocks[1:]:
        lines = [line.strip() for line in block if line.strip()]
        if not lines:
            continue
        first = lines[0]

        if is_requirements_starter(first):
            requirements.extend(_parse_requirements(lines))
            continue
        if len(lines) == 1:
            level = parse_item_level_line(first)
            if level is not None:
                item_level = level
                continue
            socket_tokens = parse_sockets_line(first)
            if socket_tokens is not None:
                sockets = socket_tokens
                continue
            note_value = parse_note_line(first)
            if note_value is not None:
                note = note_value
                continue
        flag_words = [canonical_flag_word(line) for line in lines]
        if all(word in FLAG_WORDS for word in flag_words):
            flags.extend(word for word in flag_words if word is not None)
            continue
        granted = [parse_granted_skill_line(line) for line in lines]
        if all(skill is not None for skill in granted):
            granted_skills.extend(skill for skill in granted if skill is not None)
            continue
        if any(line.startswith("{") and line.endswith("}") for line in lines):
            if content_kind == "equipment":
                mods.extend(_parse_annotated_section(lines))
            else:
                prose_sections.append("\n".join(lines))
            continue

        kv_matches = [_KV_RE.match(line) for line in lines]
        canonical_keys = [
            canonical_property_key(m.group("key")) if m else None for m in kv_matches
        ]
        known = [key for key in canonical_keys if key in KNOWN_PROPERTY_KEYS]
        if known:
            for line, key in zip(lines, canonical_keys, strict=True):
                if key in KNOWN_PROPERTY_KEYS:
                    properties.append(_parse_property(line, key))
                else:
                    properties_misc.append(line)
            continue
        if all(kv is not None for kv in kv_matches) and content_kind != "equipment":
            for line, key in zip(lines, canonical_keys, strict=True):
                properties.append(_parse_property(line, key))
            continue

        if content_kind == "equipment":
            stat_like = sum(1 for line in lines if _looks_like_stat(line))
            if stat_like * 2 >= len(lines):
                mods.extend(_parse_plain_mod_section(lines))
                continue
        prose_sections.append("\n".join(lines))

    return ParsedItem(
        item_class=item_class,
        rarity=rarity,
        name=name,
        base_name=base_name,
        name_lines=name_lines,
        content_kind=content_kind,
        properties=properties,
        properties_misc=properties_misc,
        requirements=requirements,
        sockets=sockets,
        item_level=item_level,
        mods=mods,
        flags=flags,
        note=note,
        granted_skills=granted_skills,
        prose_sections=prose_sections,
        locale=resolved_locale,
        raw_text=text,
    )
