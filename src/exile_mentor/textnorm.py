"""Text normalisation shared by the data layer and the item parser.

RePoE mod texts use PoE markup of the form ``[Key|Display Text]`` (for example
``[Resistances|Fire Resistance]``) and numeric ranges such as ``+(160-179)``.
Clipboard item text shows the display text and concrete numbers, optionally
followed by the roll range in parentheses (``+33(31-35)``). Templates let us
compare the two without guessing.
"""

from __future__ import annotations

import re

_MARKUP_RE = re.compile(r"\[([^\]|]*)\|([^\]]*)\]")
_RANGE_RE = re.compile(
    r"[+-]?\(\s*-?\d+(?:\.\d+)?\s*-\s*-?\d+(?:\.\d+)?\s*\)"
)
_NUMBER_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")
_DASHES = str.maketrans({"\u2013": "-", "\u2014": "-", "\u2212": "-"})
_SPACE_RE = re.compile(r"\s+")


def strip_markup(text: str | None) -> str:
    """Turn RePoE markup into the display text shown in game."""
    if not text:
        return ""
    return _MARKUP_RE.sub(lambda m: m.group(2) or m.group(1), text)


def collapse_space(text: str) -> str:
    return _SPACE_RE.sub(" ", text).strip()


def normalize_template(text: str | None) -> str:
    """Reduce a stat line or RePoE mod text to a comparable ``#`` template.

    ``+(160-179) to maximum [Life|Life]`` and ``+33 to maximum Life`` both
    become ``# to maximum life``.
    """
    value = strip_markup(text).translate(_DASHES)
    value = _RANGE_RE.sub("#", value)
    value = _NUMBER_RE.sub("#", value)
    return collapse_space(value).lower()


def plain_mod_text(text: str | None) -> str:
    """Display text for a RePoE mod template (markup stripped, ranges kept)."""
    return collapse_space(strip_markup(text).translate(_DASHES))
