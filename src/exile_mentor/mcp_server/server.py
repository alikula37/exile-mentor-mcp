"""ExileMentor MCP server (MCP Python SDK v2, ``MCPServer``).

Week 1 tool surface (4 tools):

* ``parse_item`` — clipboard item text -> structured, DB-enriched facts
* ``get_entry`` — look up one game-data record by id or name
* ``get_mod_pool`` — mods that can spawn on a base, with per-base tiers
* ``get_data_status`` — dataset version, freshness and interpretation notes

Tools are read-only and deterministic: no LLM key, no game-memory access and no
input automation. An MCP client's model composes the prose on top of the facts.
"""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from exile_mentor import __version__
from exile_mentor.config import Paths, resolve_paths
from exile_mentor.data.queries import (
    DataNotReadyError,
    connect,
)
from exile_mentor.data.queries import get_data_status as query_data_status
from exile_mentor.data.queries import get_entry as query_get_entry
from exile_mentor.data.queries import get_mod_pool as query_get_mod_pool
from exile_mentor.parser import parse_item_text
from exile_mentor.parser.enrich import enrich_item

SERVER_NAME = "exile-mentor"

INSTRUCTIONS = """\
ExileMentor is an evidence-first Path of Exile 2 (1.0, "Conquerors of Wraeclast") item and \
data companion backed by a local RePoE-derived SQLite data kernel. No LLM key is required and \
no network call is made by these tools.

How to use the tools together:
1. When the user pastes an item copied from the game (Ctrl+C), call `parse_item` with the raw \
text. It resolves the base type, matches each mod line to a mod record, attaches per-base tier \
(tier 1 = best roll tier spawnable on that base), family size, roll ranges and confidence, and \
flags unmatched lines with an explicit reason.
2. Use `get_mod_pool` to answer "what can roll on this base at this item level?" questions, \
optionally filtered by generation type, text substring or maximum tier.
3. Use `get_entry` to explain a single entity (base item, gem, keyword, unique identity, item \
class or mod) by id or name. Pass `kind` when the user names the type; otherwise `auto` tries \
ids first and returns other exact matches in `other_matches`.
4. Use `get_data_status` to report dataset version, fetch/build timestamps and counts whenever \
freshness matters.

Ground rules for answers:
- Report tiers only from `tier_annotated` (shown in the item text) or `match.tier` (computed from \
the data kernel). If they disagree or are missing, say so.
- Never invent roll ranges, prices or drop rates. If `match` is null, read `unmatched_reason` \
and `unmatched_reason_detail` before explaining the line; say the local dataset does not cover it.
- Cite the evidence you used (mod_id, base item id, `source.ref`, data_version).
- Reply in the user's language (Turkish or English)."""

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)

_NOT_READY_HINT = (
    "Local data kernel is not ready. Run `exile-mentor fetch-data` and `exile-mentor build-db` "
    "(or pass --data-dir to an existing data directory) and call the tool again."
)


def _require_conn(paths: Paths):
    try:
        return connect(paths)
    except DataNotReadyError as exc:
        raise ToolError(f"{_NOT_READY_HINT} Details: {exc}") from exc


def create_server(paths: Paths | None = None) -> MCPServer:
    """Build the ExileMentor MCP server bound to a data directory."""
    data_paths = paths or resolve_paths()
    server = MCPServer(
        name=SERVER_NAME,
        version=__version__,
        instructions=INSTRUCTIONS,
    )

    @server.tool(annotations=_READ_ONLY)
    def parse_item(item_text: str, locale: str = "auto") -> dict[str, Any]:
        """Parse Path of Exile 2 clipboard item text and attach data-kernel facts.

        Use this when the user pastes an item copied from the game (Ctrl+C) or asks what the
        lines of a specific item mean. Accepts plain or annotated (advanced item description)
        clipboard layouts in English or Turkish; structural labels are normalised to canonical
        English keys. Deterministic and offline: it resolves the base type, matches every mod
        line to a RePoE mod record (template + value range check), attaches per-base tier,
        family size, required level, roll ranges and a confidence label, and returns an explicit
        reason for lines that cannot be matched (runes, enchants, unique modifiers, Turkish mod
        text not yet mapped to English templates, or lines missing from the dataset). Not for
        listing every mod a base can roll: use get_mod_pool for that.

        Args:
            item_text: Raw clipboard text captured with Ctrl+C in Path of Exile 2.
            locale: "auto" (default, detects from header labels), "en" or "tr".

        Returns:
            Structured item: item_class, rarity, name, base_name, content_kind (equipment, gem
            or currency), properties, requirements, sockets, item_level, flags, note,
            granted_skills, prose_sections, mods[] (each with category, generation_type, text,
            template, rolls, match, match_details, unmatched_reason), base (resolved base item
            or null) and enrichment (counts summary). Source refs point at RePoE records.
        """
        normalized_locale = locale.strip().lower()
        if normalized_locale in ("en-us", "en-gb"):
            normalized_locale = "en"
        if normalized_locale not in ("auto", "en", "tr"):
            raise ToolError(
                f"Unsupported locale {locale!r}: expected 'auto', 'en' or 'tr'."
            )
        parsed = parse_item_text(item_text, locale=normalized_locale)
        try:
            conn = connect(data_paths)
        except DataNotReadyError as exc:
            result = parsed.to_dict()
            result["base"] = None
            result["enrichment"] = {
                "available": False,
                "hint": _NOT_READY_HINT,
                "detail": str(exc),
                "base_candidates": [],
                "mods_total": len(parsed.mods),
                "mods_matched": 0,
                "annotated_tiers_checked": 0,
                "annotated_tiers_agreeing": 0,
            }
            return result
        try:
            return enrich_item(conn, parsed)
        finally:
            conn.close()

    @server.tool(annotations=_READ_ONLY)
    def get_entry(query: str, kind: str = "auto") -> dict[str, Any]:
        """Look up one Path of Exile 2 game-data record by id or name.

        Use this for "what is X?" questions about a single entity: a base item (e.g. "Gold
        Ring"), a unique item identity ("Headhunter"), a skill or support gem ("Herald of
        Ice", kind="gem"), a keyword ("Life"), an item class ("Rings") or a mod ("IncreasedLife8",
        kind="mod"). With kind="auto" the lookup tries exact ids first, then exact names in the
        order base item, unique, gem, keyword, item class, mod; the first exact match wins and
        any other exact matches are listed in other_matches. When nothing matches exactly, near
        matches are returned in candidates together with found=false.

        Args:
            query: Record id (e.g. "Metadata/Items/Rings/FourRing10") or display name.
            kind: One of auto, base_item, unique, gem, keyword, item_class, mod.

        Returns:
            found, kind, entry (kind-specific fields; base items include resolved implicits and
            mod-pool counts, gems include resolved recommended supports), and source (dataset,
            ref, data_version, poe2db reference_url). Not found: found=false plus candidates.
        """
        conn = _require_conn(data_paths)
        try:
            return query_get_entry(conn, query, kind=kind)
        except ValueError as exc:
            raise ToolError(f"Invalid get_entry argument: {exc}") from exc
        finally:
            conn.close()

    @server.tool(annotations=_READ_ONLY)
    def get_mod_pool(
        base: str,
        item_level: int | None = None,
        generation_type: str = "affix",
        contains: str | None = None,
        max_tier: int | None = None,
    ) -> dict[str, Any]:
        """List the modifiers that can spawn on a base item, with per-base tiers and ranges.

        Use this for "what can roll on X?", "what is the best life roll on rings?" or "which
        tiers of fire resistance are available at item level 80?" questions. Tiers are computed
        per base exactly like in-game advanced item descriptions: within a mod group, tier 1 is
        the highest required level spawnable on that base, and family_size is the number of
        tiers in that group on that base. Implicits of the base are returned separately.
        Not for explaining a specific item the user owns: use parse_item for that.

        Args:
            base: Base item name or id (e.g. "Gold Ring", "Utility Belt", "Sacramental Robe").
                Partial and tier-prefixed names are resolved by the data kernel.
            item_level: Optional item level 1-100; keeps only mods whose required level is at
                most this value.
            generation_type: affix (prefix + suffix, default), prefix, suffix, corrupted,
                unique or all.
            contains: Optional case-insensitive substring filter on mod text, affix name, mod
                group or mod id (e.g. "life", "fire resistance", "of the Titan").
            max_tier: Optional maximum tier number to keep (1 = only best tier).

        Returns:
            found, base (id, name, item class, drop level, tags), item_level, mods grouped by
            generation type (each: mod_id, name, mod_group, generation_type, tier, family_size,
            required_level, req_level, text, template, stats), implicits[] and summary.
        """
        conn = _require_conn(data_paths)
        try:
            return query_get_mod_pool(
                conn,
                base,
                item_level=item_level,
                generation_type=generation_type,
                contains=contains,
                max_tier=max_tier,
            )
        except ValueError as exc:
            raise ToolError(f"Invalid get_mod_pool argument: {exc}") from exc
        finally:
            conn.close()

    @server.tool(annotations=_READ_ONLY)
    def get_data_status() -> dict[str, Any]:
        """Report data-kernel readiness, dataset version, timestamps, counts and notes.

        Use this when the user asks which game patch or data version answers are based on,
        whether the data is fresh, or before claiming that a mechanic may have changed in a
        newer patch. Read-only and instant; also works when the database has not been built
        yet (returns ready=false with setup instructions).

        Returns:
            ready, schema_version, data_source, data_version, data_fetched_at, built_at,
            counts per table, and notes explaining how tiers and spawn odds are derived. When
            the database is missing: ready=false with a hint.
        """
        try:
            conn = connect(data_paths)
        except DataNotReadyError as exc:
            return {"ready": False, "hint": _NOT_READY_HINT, "detail": str(exc)}
        try:
            status = query_data_status(conn)
        finally:
            conn.close()
        status["server_version"] = __version__
        return status

    return server
