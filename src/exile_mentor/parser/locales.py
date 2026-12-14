"""Locale label tables for Path of Exile 2 clipboard item text.

English labels are verified against real clipboard fixtures. Turkish labels are
compiled from official Turkish game strings visible on poe2db's Turkish pages
(for example ``Gerektirdiği: Seviye 40``, ``Altın Yüzüğü``, ``Maksimum cana``)
and the MIT-licensed community glossary ``poe2-turkce-yama``. They are matched
generously (several aliases per label) and should be validated against real
Turkish client captures when available.
"""

from __future__ import annotations

import re

from exile_mentor.knowledge.glossary import fold, map_tr_item_class


def _f(value: str) -> str:
    return fold(value).strip()


_HEADER_KEYS: dict[str, str] = {
    "item class": "item_class",
    "esya sinifi": "item_class",
    "esya sinif": "item_class",
    "rarity": "rarity",
    "nadirlik": "rarity",
}

_RARITY_LABELS: dict[str, str] = {
    "normal": "Normal",
    "rare": "Rare",
    "nadir": "Rare",
    "magic": "Magic",
    "buyulu": "Magic",
    "sihirli": "Magic",
    "unique": "Unique",
    "essiz": "Unique",
    "gem": "Gem",
    "tas": "Gem",
    "currency": "Currency",
    "para birimi": "Currency",
    "para": "Currency",
}

_REQ_STARTERS = ("requires:", "requirements:", "gerektirdigi:", "gereksinimler:", "gereksinim:")

_REQ_NAMES: dict[str, str] = {
    "level": "Level",
    "seviye": "Level",
    "str": "Str",
    "strength": "Str",
    "guc": "Str",
    "kuvvet": "Str",
    "dex": "Dex",
    "dexterity": "Dex",
    "ceviklik": "Dex",
    "int": "Int",
    "intelligence": "Int",
    "zeka": "Int",
}

_REQ_FLAGS: dict[str, str] = {
    "augmented": "augmented",
    "artirilmis": "augmented",
    "yukseltilmis": "augmented",
    "unmet": "unmet",
    "yetersiz": "unmet",
    "karsilanmamis": "unmet",
}

_PROPERTY_KEYS: dict[str, str] = {
    "quality": "Quality",
    "kalite": "Quality",
    "physical damage": "Physical Damage",
    "fiziksel hasar": "Physical Damage",
    "elemental damage": "Elemental Damage",
    "elemental hasar": "Elemental Damage",
    "fire damage": "Fire Damage",
    "ates hasari": "Fire Damage",
    "cold damage": "Cold Damage",
    "soguk hasari": "Cold Damage",
    "lightning damage": "Lightning Damage",
    "yildirim hasari": "Lightning Damage",
    "chaos damage": "Chaos Damage",
    "kaos hasari": "Chaos Damage",
    "critical hit chance": "Critical Hit Chance",
    "kritik vurus sansi": "Critical Hit Chance",
    "kritik sans": "Critical Hit Chance",
    "critical damage bonus": "Critical Damage Bonus",
    "kritik hasar bonusu": "Critical Damage Bonus",
    "attacks per second": "Attacks per Second",
    "saniyedeki saldiri sayisi": "Attacks per Second",
    "saniyede saldiri sayisi": "Attacks per Second",
    "reload time": "Reload Time",
    "yeniden doldurma suresi": "Reload Time",
    "energy shield": "Energy Shield",
    "enerji kalkani": "Energy Shield",
    "runic ward": "Runic Ward",
    "runik koruma": "Runic Ward",
    "armour": "Armour",
    "zirh": "Armour",
    "evasion rating": "Evasion Rating",
    "kacinma degeri": "Evasion Rating",
    "spirit": "Spirit",
    "ruh": "Spirit",
    "level": "Level",
    "seviye": "Level",
    "attack damage": "Attack Damage",
    "saldiri hasari": "Attack Damage",
    "reservation": "Reservation",
    "rezervasyon": "Reservation",
    "stack size": "Stack Size",
    "limited to": "Limited to",
    "radius": "Radius",
    "yaricap": "Radius",
    "waystone tier": "Waystone Tier",
    "yoltasi kademesi": "Waystone Tier",
    "item quantity": "Item Quantity",
    "item rarity": "Item Rarity",
    "monster level": "Monster Level",
    "charm slots": "Charm Slots",
    "flask slots": "Flask Slots",
}

_FLAG_WORDS: dict[str, str] = {
    "corrupted": "corrupted",
    "bozulmus": "corrupted",
    "split": "split",
    "bolunmus": "split",
    "mirrored": "mirrored",
    "yansitilmis": "mirrored",
    "unidentified": "unidentified",
    "tanimlanmamis": "unidentified",
    "fractured": "fractured",
    "kirilmis": "fractured",
    "sanctified": "sanctified",
    "kutsanmis": "sanctified",
}

_TRAILING_TAGS: dict[str, str] = {
    "rune": "rune",
    "run": "rune",
    "enchant": "enchant",
    "buyuleme": "enchant",
    "enchantment": "enchant",
    "implicit": "implicit",
    "ortuk": "implicit",
    "crafted": "crafted",
    "islenmis": "crafted",
    "fractured": "fractured",
    "kirilmis": "fractured",
    "desecrated": "desecrated",
    "kirletilmis": "desecrated",
}

_GRANTED_SKILL_PREFIXES = (
    "grants skill:",
    "beceri verir:",
    "beceri kazandirir:",
    "beceri ogretir:",
)

_ITEM_LEVEL_KEYS = ("item level", "esya seviyesi")
_SOCKET_KEYS = ("sockets", "yuvalar", "yuva")
_NOTE_KEYS = ("note", "not")


def canonical_header_key(raw_key: str) -> str | None:
    return _HEADER_KEYS.get(_f(raw_key))


def canonical_rarity(raw_value: str) -> str | None:
    return _RARITY_LABELS.get(_f(raw_value))


def canonical_item_class(raw_value: str) -> str:
    mapped = map_tr_item_class(raw_value)
    return mapped or raw_value.strip()


def canonical_property_key(raw_key: str) -> str | None:
    """Return canonical English property key if the key is recognized in EN or TR."""
    return _PROPERTY_KEYS.get(_f(raw_key))


def canonical_requirement_name(raw_name: str) -> str | None:
    return _REQ_NAMES.get(_f(raw_name))


def canonical_requirement_flag(raw_flag: str | None) -> str | None:
    if not raw_flag:
        return None
    return _REQ_FLAGS.get(_f(raw_flag))


def canonical_flag_word(raw_word: str) -> str | None:
    return _FLAG_WORDS.get(_f(raw_word.rstrip(".")))


def canonical_trailing_tag(raw_tag: str) -> str | None:
    return _TRAILING_TAGS.get(_f(raw_tag))


def is_requirements_starter(line: str) -> bool:
    folded = _f(line)
    return any(folded.startswith(starter.rstrip(":")) for starter in _REQ_STARTERS)


def strip_requirements_starter(line: str) -> str:
    stripped = line.strip()
    if ":" in stripped:
        return stripped.split(":", 1)[1].strip()
    return stripped


def parse_item_level_line(line: str) -> int | None:
    stripped = line.strip()
    if ":" not in stripped:
        return None
    key, value = stripped.split(":", 1)
    if _f(key) not in _ITEM_LEVEL_KEYS:
        return None
    match = re.search(r"\d+", value)
    return int(match.group(0)) if match else None


def parse_sockets_line(line: str) -> list[str] | None:
    stripped = line.strip()
    if ":" not in stripped:
        return None
    key, value = stripped.split(":", 1)
    if _f(key) not in _SOCKET_KEYS:
        return None
    return value.split()


def parse_note_line(line: str) -> str | None:
    stripped = line.strip()
    if ":" not in stripped:
        return None
    key, value = stripped.split(":", 1)
    if _f(key) not in _NOTE_KEYS:
        return None
    return value.strip()


def parse_granted_skill_line(line: str) -> str | None:
    folded = _f(line)
    for prefix in _GRANTED_SKILL_PREFIXES:
        if folded.startswith(prefix):
            # The prefixes are pure ASCII, so stripping the same length from the
            # original line is safe even when its first letters carry diacritics.
            return line.strip()[len(prefix) :].strip()
    return None


def map_annotation_label(label: str) -> tuple[str, str | None]:
    """Map an annotation label (EN or TR) to (category, generation_type)."""
    folded = _f(label)
    generation_type: str | None = None
    if "prefix" in folded or "on ek" in folded or "onek" in folded:
        generation_type = "prefix"
    elif "suffix" in folded or "son ek" in folded or "sonek" in folded:
        generation_type = "suffix"
    if folded.startswith("implicit") or "ortuk" in folded:
        return "implicit", None
    if folded.startswith("unique") or "essiz" in folded:
        return "unique", None
    if folded.startswith("enhancement") or "guclendirme" in folded:
        return "enhancement", None
    if folded.startswith("enchant") or "buyuleme" in folded:
        return "enchant", None
    if folded.startswith("crafted") or "islenmis" in folded:
        return "crafted", generation_type
    if folded.startswith("fractured") or "kirilmis" in folded:
        return "fractured", generation_type
    if folded.startswith("desecrated") or "kirletilmis" in folded:
        return "desecrated", generation_type
    if folded.startswith("sanctified") or "kutsanmis" in folded:
        return "sanctified", generation_type
    if folded in ("prefix modifier", "suffix modifier") or "on ek degistiricisi" in folded or "son ek degistiricisi" in folded:
        return "explicit", generation_type
    return re.sub(r"[^a-z0-9]+", "_", folded).strip("_") or "explicit", generation_type


def detect_locale(text: str) -> str:
    """Guess the clipboard locale from header labels."""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if ":" in line:
            key = _f(line.split(":", 1)[0])
            if key in ("esya sinifi", "esya sinif", "nadirlik"):
                return "tr"
    return "en"
