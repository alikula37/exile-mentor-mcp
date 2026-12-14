"""Deterministic parser for Path of Exile 2 clipboard item text (Ctrl+C).

Two clipboard layouts exist in the wild and both are supported:

* **Plain** — stat lines only, optional trailing hints such as ``(rune)`` or
  ``(enchant)``.
* **Annotated** (advanced item descriptions) — a ``{ Prefix Modifier "Jagged"
  (Tier: 1) — Damage, Physical }`` line precedes its stat lines, and rolls are
  written as ``value(min-max)``.

The parser never guesses about game balance. It extracts structure (item
header, properties, requirements, sockets, item level, flags, mod blocks,
prose) and normalises every mod line into a comparable ``#`` template so the
data layer can attach tiers and ranges.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from exile_mentor.textnorm import collapse_space, normalize_template

SEPARATOR_RE = re.compile(r"^-{8,}\s*$")
_HEADER_RE = re.compile(r"^(Item Class|Rarity):\s*(.*)$")
_KV_RE = re.compile(r"^(?P<key>[A-Z][A-Za-z0-9 /()'%.-]*?):\s*(?P<value>.*)$")
_TRAILING_TAG_RE = re.compile(
    r"\s+\((rune|enchant|implicit|crafted|fractured|desecrated)\)\s*$", re.IGNORECASE
)
_ROLL_RE = re.compile(
    r"(?<![\w.])([+-]?\d+(?:\.\d+)?)\((-?\d+(?:\.\d+)?)\s*-\s*(-?\d+(?:\.\d+)?)\)"
)
_PAREN_RE = re.compile(r"\(([^()]*)\)")
_ANNOTATION_SPLIT_RE = re.compile(r"\s+[—–]\s+|\s+-\s+")
_ANNOTATION_HEAD_RE = re.compile(
    r'^(?P<label>[A-Za-z ]+?)(?:\s+"(?P<affix>[^"]*)")?(?:\s+\(Tier:\s*(?P<tier>\d+)\))?$'
)
_REQ_A_RE = re.compile(r"^(Level|Str|Dex|Int)\s*:?\s*([+-]?\d+)(?:\s*\((augmented|unmet)\))?$")
_REQ_B_RE = re.compile(r"^(\d+)(?:\s*\((augmented|unmet)\))?\s*(Str|Dex|Int)$")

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
    "Attacks ",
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
    "Presence ",
    "Companions ",
    "Banner ",
    "Warcry ",
    "Meta ",
    "Persistent ",
    "Channelling ",
    "Fire ",
    "Cold ",
    "Lightning ",
    "Chaos ",
)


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


def _map_annotation_label(label: str) -> tuple[str, str | None]:
    low = label.strip().lower()
    generation_type: str | None = None
    if "prefix" in low:
        generation_type = "prefix"
    elif "suffix" in low:
        generation_type = "suffix"
    if low.startswith("implicit"):
        return "implicit", None
    if low.startswith("unique"):
        return "unique", None
    if low.startswith("enhancement"):
        return "enhancement", None
    if low.startswith("crafted"):
        return "crafted", generation_type
    if low.startswith("fractured"):
        return "fractured", generation_type
    if low.startswith("desecrated"):
        return "desecrated", generation_type
    if low.startswith("sanctified"):
        return "sanctified", generation_type
    if low in ("prefix modifier", "suffix modifier"):
        return "explicit", generation_type
    return re.sub(r"[^a-z0-9]+", "_", low).strip("_") or "explicit", generation_type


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
    head = _ANNOTATION_HEAD_RE.match(parts[0])
    if head:
        label = head.group("label") or ""
        affix = head.group("affix")
        tier = int(head.group("tier")) if head.group("tier") else None
    else:
        label, affix, tier = parts[0], None, None
    category, generation_type = _map_annotation_label(label)
    tags: list[str] = []
    notes: list[str] = []
    for part in parts[1:]:
        if re.search(r"\d", part) or "%" in part:
            notes.append(part)
        else:
            tags.extend(t.strip() for t in part.split(",") if t.strip())
    return _Annotation(category, generation_type, affix, tier, tags, notes)


def _looks_like_stat(line: str) -> bool:
    if _TRAILING_TAG_RE.search(line):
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
            category = tag_match.group(1).lower()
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


def _parse_property(line: str) -> ItemProperty:
    match = _KV_RE.match(line.strip())
    if not match:  # pragma: no cover - callers check _KV_RE first
        return ItemProperty(key="", value=line.strip(), raw=line.strip())
    key = match.group("key").strip()
    value = match.group("value").strip()
    flags = [f.strip().lower() for f in _PAREN_RE.findall(value) if f.strip()]
    value_wo_flags = _PAREN_RE.sub("", value).strip()
    numbers = [_num(n) for n in re.findall(r"\d+(?:\.\d+)?", value_wo_flags)]
    return ItemProperty(key=key, value=value_wo_flags, raw=line.strip(), flags=flags, numbers=numbers)


def _parse_requirements(lines: list[str]) -> list[Requirement]:
    chunks: list[str] = []
    for line in lines:
        body = re.sub(r"^(Requires|Requirements):\s*", "", line.strip()).strip()
        if not body:
            continue
        chunks.extend(part.strip() for part in body.split(",") if part.strip())
    result: list[Requirement] = []
    for chunk in chunks:
        match = _REQ_A_RE.match(chunk)
        if match:
            name, value, flag = match.group(1), int(match.group(2)), match.group(3)
        else:
            match = _REQ_B_RE.match(chunk)
            if match:
                name, value, flag = match.group(3), int(match.group(1)), match.group(2)
            else:
                flags = [f.lower() for f in _PAREN_RE.findall(chunk)]
                text = _PAREN_RE.sub("", chunk).strip()
                result.append(
                    Requirement(
                        name="Other",
                        value=None,
                        text=text,
                        augmented="augmented" in flags,
                        unmet="unmet" in flags,
                    )
                )
                continue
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
    """Parse Path of Exile 2 clipboard item text into a structured item."""
    normalized = text.replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")
    raw_lines = normalized.split("\n")

    blocks: list[list[str]] = [[]]
    for line in raw_lines:
        if SEPARATOR_RE.match(line.strip()):
            blocks.append([])
        else:
            blocks[-1].append(line.rstrip())

    header_lines = [line.strip() for line in blocks[0] if line.strip()]
    item_class: str | None = None
    rarity: str | None = None
    name_lines: list[str] = []
    for line in header_lines:
        match = _HEADER_RE.match(line)
        if match:
            if match.group(1) == "Item Class":
                item_class = match.group(2).strip()
            else:
                rarity = match.group(2).strip()
        else:
            name_lines.append(line)

    if rarity:
        rarity = rarity.title()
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

        if first.startswith("Requires:") or first == "Requirements:":
            requirements.extend(_parse_requirements(lines))
            continue
        if len(lines) == 1 and first.startswith("Item Level:"):
            level_match = re.search(r"\d+", first)
            if level_match:
                item_level = int(level_match.group(0))
            continue
        if len(lines) == 1 and first.startswith("Sockets:"):
            sockets = first.split(":", 1)[1].split()
            continue
        if len(lines) == 1 and first.startswith("Note:"):
            note = first.split(":", 1)[1].strip()
            continue
        if all(line.lower().rstrip(".") in FLAG_WORDS for line in lines):
            flags.extend(line.lower().rstrip(".") for line in lines)
            continue
        if all(line.startswith("Grants Skill:") for line in lines):
            granted_skills.extend(line.split(":", 1)[1].strip() for line in lines)
            continue
        if any(line.startswith("{") and line.endswith("}") for line in lines):
            if content_kind == "equipment":
                mods.extend(_parse_annotated_section(lines))
            else:
                prose_sections.append("\n".join(lines))
            continue

        kv_matches = [_KV_RE.match(line) for line in lines]
        known_keys = [
            m.group("key").strip()
            for m in kv_matches
            if m and m.group("key").strip() in KNOWN_PROPERTY_KEYS
        ]
        if known_keys:
            for line, kv in zip(lines, kv_matches, strict=True):
                if kv and kv.group("key").strip() in KNOWN_PROPERTY_KEYS:
                    properties.append(_parse_property(line))
                else:
                    properties_misc.append(line)
            continue
        if all(kv is not None for kv in kv_matches) and content_kind != "equipment":
            for line in lines:
                properties.append(_parse_property(line))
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
        locale=locale,
        raw_text=text,
    )
