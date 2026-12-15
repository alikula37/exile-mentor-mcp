"""ExileMentor MCP server (MCP Python SDK v2, ``MCPServer``).

Week 2 tool surface (9 tools):

* ``parse_item`` — clipboard item text -> structured, DB-enriched facts
* ``explain_item`` — bilingual, evidence-first line-by-line explanation
* ``compare_items`` — deterministic two-item value/tier comparison
* ``search_game_data`` — TR/EN search over structured game-data entities
* ``search_knowledge`` — hybrid (BM25 + dense + RRF) mechanics evidence search
* ``get_entry`` — look up one game-data record by id or name
* ``get_mod_pool`` — mods that can spawn on a base, with per-base tiers
* ``manage_build_profile`` — local class/skill/priority profiles
* ``get_data_status`` — dataset version, freshness and interpretation notes

Data tools are read-only and deterministic: no LLM key, no game-memory access and
no input automation. An MCP client's model composes the prose on top of the facts.
"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from exile_mentor import __version__
from exile_mentor.compare import compare_items as build_item_comparison
from exile_mentor.config import Paths, resolve_paths
from exile_mentor.data.queries import (
    DataNotReadyError,
    connect,
)
from exile_mentor.data.queries import get_data_status as query_data_status
from exile_mentor.data.queries import get_entry as query_get_entry
from exile_mentor.data.queries import get_mod_pool as query_get_mod_pool
from exile_mentor.data.search import search_game_data as query_search_game_data
from exile_mentor.explain import explain_item as build_item_explanation
from exile_mentor.knowledge.bosses import boss_guide as build_boss_guide
from exile_mentor.knowledge.bosses import lookup_boss
from exile_mentor.knowledge.glossary import get_glossary
from exile_mentor.knowledge.retrieval import (
    KnowledgeNotReadyError,
    connect_kb,
    get_knowledge_status,
    hybrid_search,
)
from exile_mentor.parser import parse_item_text
from exile_mentor.parser.enrich import enrich_item
from exile_mentor.profiles import manage_profile
from exile_mentor.refresh import freshness_for_status

SERVER_NAME = "exile-mentor"

INSTRUCTIONS = """\
ExileMentor is an evidence-first, bilingual (Turkish/English) Path of Exile 2 (1.0, \
"Conquerors of Wraeclast") item, boss and mechanics mentor. It is backed by a local RePoE-derived \
SQLite data kernel plus a local knowledge corpus (PoE2 Wiki prose including boss/act/pinnacle/\
encounter pages, structured wiki boss records + curated TR/EN glossary). No LLM key is required \
and the tools make no network calls.

How to use the tools together:
1. Item pasted from the game (Ctrl+C): call `explain_item` (best default) for a deterministic, \
line-by-line explanation with tiers, roll positions, concept cards and cited evidence. Use \
`parse_item` when the caller needs only the structured parse/enrichment payload.
2. "What can roll on X?" / "what is T1 life on rings?": `get_mod_pool` with optional \
item_level, generation_type, contains and max_tier filters.
3. One entity (base item, unique, gem, keyword, item class, mod, boss/encounter): `get_entry` \
accepts ids, English names and bundled Turkish names (e.g. "Altın Yüzüğü", "Zırh Patlaması", \
"Kelle Avcısı"). Pass `kind` to disambiguate; use kind="boss" (or "encounter") for structured \
boss/encounter/act records extracted from PoE2 Wiki pages.
4. Free-form Turkish or English search over names: `search_game_data` matches bundled Turkish \
entity names directly (4,451 names for base items, currencies, gems, uniques) and expands other \
Turkish terms to English via the glossary; returns a `lookup` hint for `get_entry`.
5. Boss / encounter questions ("how do I beat X?", resistances, damage types, phases, prep): \
call `get_boss_guide` first. It returns the structured wiki record (damage types, resistances/\
weaknesses, abilities, phases, locations, source revision) plus cited encounters/mechanics \
passages. For follow-up mechanics questions call `search_knowledge`; quote or summarise the \
passages and keep chunk ids/URLs/licenses. If a structured field is empty, say the wiki does \
not expose it and rely on cited evidence; never invent mechanics, resistances or phases.
6. Mechanics questions / "why is this stat good?": `search_knowledge` returns evidence passages \
with citations and licenses; quote or summarise them and keep the citations.
7. Two items: `compare_items` pairs mod groups, reports value/tier deltas and computes weapon \
physical DPS only from explicit properties; it is not a PoB simulation.
8. Build context: `manage_build_profile` (action get/set/list/delete) stores class, ascendancy, \
main skill, priorities and tags locally. Pass profile_id to explain_item/compare_items for \
profile-aware notes.
9. Freshness: `get_data_status` reports dataset version, counts, knowledge-corpus status and a \
`freshness` summary of static layers. Static data can drift after a new league/patch: run \
`exile-mentor refresh --check` to detect it and `exile-mentor refresh` to refresh/rebuild.

Ground rules for answers:
- Report tiers only from `tier_annotated` (item text) or `match.tier` (data kernel). If they \
disagree or are missing, say so. Tiers are per base item (T1 = best tier spawnable on that base).
- Never invent roll ranges, prices, drop rates, DPS, EHP, boss resistances, damage types, phases \
or mechanics. If `match` is null, read `unmatched_reason`/`unmatched_reason_detail` first. \
Profile notes are keyword matches, not simulations. Weapon DPS is a simple deterministic formula \
and is labelled as such. If boss evidence is missing, say so explicitly.
- Cite evidence: mod_id, base item id, glossary concept refs, knowledge chunk ids/urls/licenses, \
boss wiki revision ids. Respect licenses: poe2wiki prose and structured boss data are \
CC BY-NC-SA 3.0, glossary/concept cards are MIT.
- Evidence passages and structured canonical values are quoted in the source language (English \
PoE2 Wiki). Translate/summarise them in the user's language in your reply; the server's own \
deterministic summary/hint/notes fields already follow the requested `locale`.
- Reply in the user's language (Turkish or English) and keep explanations beginner-friendly."""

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
        English keys and Turkish mod lines are resolved through the bundled Turkish mod/stat
        template map (poe2db ModsView + implicit cards, aligned to RePoE mod ids), with the same
        roll-range validation as English lines (match_details.matched_via = "tr_template",
        tr_affix, tr_display_template). Deterministic and offline: it resolves the base type
        (including Turkish entity names), matches every mod line to a RePoE mod record, attaches
        per-base tier, family size, required level, roll ranges and a confidence label, and
        returns an explicit reason for lines that cannot be matched (runes, enchants, unique
        modifiers, or lines missing from the dataset). Not for listing every mod a base can
        roll: use get_mod_pool for that.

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
        """Look up one Path of Exile 2 game-data or boss/encounter record by id or name.

        Use this for "what is X?" questions about a single entity: a base item (e.g. "Gold
        Ring" or "Altın Yüzüğü"), a unique item identity ("Headhunter" or "Kelle Avcısı"), a
        skill or support gem ("Herald of Ice" or "Buz Elçisi", kind="gem"), a keyword ("Life"),
        an item class ("Rings"), a mod ("IncreasedLife8", kind="mod"), or a boss/encounter/act
        record extracted from the PoE2 Wiki ("Count Geonor", "The Arbiter of Ash", "Xesht, We
        That Are One", "Pinnacle encounter"; kind="boss" or kind="encounter"). With kind="auto"
        the lookup tries exact ids first, then exact English names, then bundled Turkish entity
        names (poe2db /tr/ names, suffix-tolerant: "Yüce Küre" finds "Yüce Küresi" -> Exalted
        Orb), and finally boss/encounter records when no game-data entry matched. Boss records
        are structured wiki facts (entity type, act, region, locations, damage types,
        resistances/weaknesses, enemy types, abilities, phases, preparation, drops, summary)
        with page title, revision id, timestamp and URL. The first exact match wins and other
        exact matches are listed in other_matches. When nothing matches, near matches are
        returned in candidates together with found=false.

        Args:
            query: Record id (e.g. "Metadata/Items/Rings/FourRing10"), English display name,
                bundled Turkish name, or a boss/encounter/act page name.
            kind: One of auto, base_item, unique, gem, keyword, item_class, mod, boss,
                encounter. "boss" includes act/pinnacle/encounter/unique-monster boss records;
                "encounter" filters to encounter/overview pages.

        Returns:
            found, kind, entry (kind-specific fields; base items include resolved implicits and
            mod-pool counts, gems include resolved recommended supports, bosses include the
            structured fields and extraction notes), source (dataset, ref, data_version,
            poe2db reference_url or wiki URL/revision_id/license/attribution) and, for Turkish
            lookups, matched_tr_name. Not found: found=false plus candidates. For "how do I
            beat X?" questions use get_boss_guide instead (adds cited evidence passages).
        """
        kind_norm = (kind or "auto").strip().lower()
        if kind_norm in ("boss", "encounter"):
            try:
                kb_conn = connect_kb(data_paths)
            except KnowledgeNotReadyError as exc:
                raise ToolError(
                    f"{exc} Build the knowledge corpus with `exile-mentor build-knowledge` "
                    "to look up bosses and encounters."
                ) from exc
            try:
                return lookup_boss(kb_conn, query, kind=kind_norm)
            finally:
                kb_conn.close()
        conn = _require_conn(data_paths)
        try:
            result = query_get_entry(conn, query, kind=kind)
        except ValueError as exc:
            raise ToolError(f"Invalid get_entry argument: {exc}") from exc
        finally:
            conn.close()
        if result.get("found") or kind_norm != "auto":
            return result
        # Auto fallback: boss/encounter structured records live in knowledge.sqlite.
        try:
            kb_conn = connect_kb(data_paths)
        except KnowledgeNotReadyError:
            return result
        try:
            boss_result = lookup_boss(kb_conn, query, kind="boss")
        finally:
            kb_conn.close()
        if boss_result.get("found"):
            return boss_result
        if boss_result.get("candidates"):
            result = dict(result)
            result["boss_candidates"] = boss_result["candidates"][:10]
        return result

    @server.tool(annotations=_READ_ONLY)
    def get_boss_guide(boss: str, locale: str = "tr", evidence_k: int = 5) -> dict[str, Any]:
        """Structured boss/encounter facts plus cited wiki evidence for "how do I beat X?".

        Use this for boss, act-boss, pinnacle-boss or encounter questions: "how do I beat
        Count Geonor?", "what damage does Xesht deal?", "what are the Arbiter's resistances
        and phases?", "how do I prepare for the Trialmaster?". It looks up the structured
        PoE2 Wiki record (entity type, act, region, locations, damage types, resistances/
        weaknesses, enemy types, abilities, phases, recommended preparation, drops, summary)
        and attaches cited passages from that boss page (Encounter/Phase/Skills/Mechanics
        sections first) plus hybrid retrieval hits. Everything is deterministic and offline;
        empty structured fields are reported as missing instead of guessed. Not for general
        mechanics without a boss/encounter name: use search_knowledge. Not for item stats:
        use explain_item/get_mod_pool.

        Args:
            boss: Boss, encounter or act name (e.g. "Count Geonor", "The Arbiter of Ash",
                "Xesht, We That Are One", "Trial of the Sekhemas", "Breach"). Exact name,
                id or close candidates are matched; Turkish names are not translated for boss
                pages (use English page names).
            locale: Output language for summary_text, hints and notes, "tr" (default) or
                "en". Structured field keys/canonical values follow the English wiki data;
                evidence passages are quoted in their source language (English) for citation.
            evidence_k: Number of cited evidence passages to return (1-10, default 5).

        Returns:
            found, query, locale, boss (structured record with source page/revision/license,
            fields_raw, extraction notes), missing_structured_fields[], coverage (fields
            present/missing), preparation (status wiki_stated/derived_only/missing,
            wiki_stated[] and derived[] separated), derived_advice[] (clearly labelled
            heuristics from structured fields, not wiki quotes), evidence (available, mode, dense_error, query,
            source_language, results[] with chunk_id/title/section/text/url/license/
            attribution, notes) and a ready-to-read localized summary_text. When the boss is
            not found: found=false with candidates and wiki evidence for the query when
            available, plus an explicit hint not to invent mechanics.
        """
        lang = locale.strip().lower()
        if lang in ("tr-tr", "tr"):
            lang = "tr"
        elif lang in ("en-us", "en-gb", "en"):
            lang = "en"
        if lang not in ("tr", "en"):
            raise ToolError(f"Unsupported boss guide locale {locale!r}: expected 'tr' or 'en'.")
        if not (1 <= evidence_k <= 10):
            raise ToolError("evidence_k must be between 1 and 10.")
        try:
            kb_conn = connect_kb(data_paths)
        except KnowledgeNotReadyError as exc:
            raise ToolError(
                f"{exc} Build the knowledge corpus with `exile-mentor build-knowledge` "
                "to use get_boss_guide."
            ) from exc
        try:
            return build_boss_guide(
                kb_conn, data_paths, boss, locale=lang, evidence_k=evidence_k
            )
        except ValueError as exc:
            raise ToolError(f"Invalid get_boss_guide argument: {exc}") from exc
        finally:
            kb_conn.close()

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
            counts per table, knowledge-corpus status (documents, chunks, vectors, mode,
            licenses), a `freshness` summary of the bundled static layers (local consistency
            plus the last saved online check when present), and notes explaining how tiers
            and spawn odds are derived. When the database is missing: ready=false with a hint.
            Run the CLI `exile-mentor refresh --check` for an upstream staleness check and
            `exile-mentor refresh` to update stale layers after a new league/patch.
        """
        freshness = freshness_for_status(data_paths)
        try:
            conn = connect(data_paths)
        except DataNotReadyError as exc:
            return {
                "ready": False,
                "hint": _NOT_READY_HINT,
                "detail": str(exc),
                "knowledge": get_knowledge_status(data_paths),
                "freshness": freshness,
            }
        try:
            status = query_data_status(conn)
        finally:
            conn.close()
        status["server_version"] = __version__
        status["knowledge"] = get_knowledge_status(data_paths)
        status["freshness"] = freshness
        return status

    @server.tool(annotations=_READ_ONLY)
    def explain_item(
        item_text: str,
        locale: str = "tr",
        profile_id: str | None = None,
        include_evidence: bool = True,
        evidence_k: int = 4,
    ) -> dict[str, Any]:
        """Explain a Path of Exile 2 clipboard item line by line, with evidence (TR/EN).

        This is the primary tool when a user pastes an item and asks what it does, whether it
        is good, or what its lines mean. Works for English and Turkish clipboard items: Turkish
        base names resolve through bundled Turkish entity names and Turkish mod lines resolve
        through bundled Turkish mod/stat templates (e.g. "Maksimum cana +130" -> IncreasedLife8
        T1/8). It combines the deterministic parser/enrichment (base resolution, mod matches,
        per-base tiers, roll positions, unmatched reasons) with curated bilingual concept cards,
        the EN<->TR glossary and hybrid-retrieved PoE2 Wiki/glossary evidence passages. Every
        line carries match, tier, roll, concept and citation fields, and a ready-to-read
        localized `summary_text`. Never invents mechanics, prices or DPS.

        Args:
            item_text: Raw clipboard text (Ctrl+C) in English or Turkish; locale auto-detected.
            locale: Output language, "tr" (default) or "en".
            profile_id: Optional local build profile id; adds keyword/concept profile fits.
            include_evidence: Attach knowledge-corpus evidence passages (default true).
            evidence_k: Number of evidence passages to retrieve (1-10, default 4).

        Returns:
            locale, input_locale, item, base, properties, lines[] (text, category_label, tier,
            rolls, match, concepts, explanation, profile_fit, unmatched_reason), enrichment,
            profile, evidence (available/query/mode/results with licenses), summary_text, notes.
        """
        conn = _require_conn(data_paths)
        try:
            return build_item_explanation(
                conn,
                data_paths,
                item_text,
                locale=locale,
                profile_id=profile_id,
                include_evidence=include_evidence,
                evidence_k=evidence_k,
            )
        except ValueError as exc:
            raise ToolError(f"Invalid explain_item argument: {exc}") from exc
        finally:
            conn.close()

    @server.tool(annotations=_READ_ONLY)
    def compare_items(
        item_text_a: str,
        item_text_b: str,
        locale: str = "tr",
        profile_id: str | None = None,
    ) -> dict[str, Any]:
        """Compare two Path of Exile 2 clipboard items deterministically (TR/EN).

        Use when the user asks "is this better than my current item?" and pastes two items.
        Pairs mod lines by matched mod group + normalised template, reports per-line value and
        tier deltas, lists lines that exist only in A or only in B, diffs explicit item
        properties, and computes weapon physical DPS only when both items expose Physical Damage
        and Attacks per Second. It is explicitly NOT a Path of Building DPS/EHP simulation.

        Args:
            item_text_a: Clipboard text for item A (the baseline).
            item_text_b: Clipboard text for item B (the candidate).
            locale: Output language, "tr" (default) or "en".
            profile_id: Optional local build profile id for keyword/concept profile notes.

        Returns:
            item_a/item_b summaries, property_deltas, shared_mods[] (values, deltas, tiers,
            tier_better, profile_fit), only_in_a[], only_in_b[], summary (same base/class,
            advantage counts, weapon_dps, verdict_lines), profile, summary_text and notes.
        """
        conn = _require_conn(data_paths)
        try:
            return build_item_comparison(
                conn,
                data_paths,
                item_text_a,
                item_text_b,
                locale=locale,
                profile_id=profile_id,
            )
        except ValueError as exc:
            raise ToolError(f"Invalid compare_items argument: {exc}") from exc
        finally:
            conn.close()

    @server.tool(annotations=_READ_ONLY)
    def search_game_data(
        query: str,
        kind: str = "auto",
        limit: int = 10,
        expand: bool = True,
    ) -> dict[str, Any]:
        """Search structured Path of Exile 2 game data with Turkish-aware query expansion.

        Searches base items, unique identities, gems, keywords, item classes and mods in one
        FTS5 index. Bundled Turkish entity names are indexed alongside English names (e.g.
        "Demir Yüzüğü" finds Iron Ring, "Zırh Patlaması" finds Armour Explosion) and other
        Turkish words are expanded to English with the bundled glossary (e.g. "yüzükte can" ->
        Life + Ring), so English-only game data is reachable from Turkish. Results carry a
        `lookup` hint for the get_entry tool. Use search_knowledge for mechanics prose instead.

        Args:
            query: Free-form English or Turkish search text.
            kind: auto/all or one of base_item, unique, gem, keyword, item_class, mod.
            limit: Maximum results (1-50, default 10).
            expand: Expand Turkish terms to English (default true).

        Returns:
            query, kind, expansion (english_terms + matches), glossary_matches, count,
            results[] (entity_key, kind, id, title, snippet, bm25_score, rank_score, lookup),
            and notes.
        """
        conn = _require_conn(data_paths)
        try:
            return query_search_game_data(conn, query, kind=kind, limit=limit, expand=expand)
        except ValueError as exc:
            raise ToolError(f"Invalid search_game_data argument: {exc}") from exc
        finally:
            conn.close()

    @server.tool(annotations=_READ_ONLY)
    def search_knowledge(query: str, k: int = 8, source: str | None = None) -> dict[str, Any]:
        """Search Path of Exile 2 mechanics, boss and encounter evidence with hybrid retrieval.

        Runs BM25 (SQLite FTS5, with section-aware ranking: Encounter/Phase/Skills/Abilities/
        Mechanics/Preparation sections are boosted and Trivia/Videos/Gallery/Lore downranked)
        and dense multilingual E5/LanceDB retrieval over the local knowledge corpus (PoE2 Wiki
        mechanics + patch notes + boss/act/pinnacle/encounter pages + curated TR/EN glossary),
        fuses them with Reciprocal Rank Fusion and returns cited evidence passages. Turkish
        question words are stripped and Turkish terms are expanded to English via the glossary;
        for "how do I beat X?" questions prefer get_boss_guide first, then use this tool for
        follow-up mechanics/phases/preparation passages. If dense retrieval is unavailable the
        result is explicitly marked mode="lexical_only".

        Args:
            query: English or Turkish mechanics/boss question.
            k: Number of fused passages to return (1-20, default 8).
            source: Optional filter: "poe2wiki" (includes boss/encounter pages) or "glossary".

        Returns:
            query, expansion, retrieval (mode, embedding_model, dense_error, candidate counts,
            rrf_k, source_filter), results[] (chunk_id, title, section, source, url, license,
            attribution, text, rrf_score, ranks, scores), and notes. Quote or cite the passage
            ids/urls and respect licenses.
        """
        if not (1 <= k <= 20):
            raise ToolError("k must be between 1 and 20.")
        if source is not None and source not in ("poe2wiki", "glossary"):
            raise ToolError("source must be 'poe2wiki', 'glossary' or omitted.")
        try:
            conn = connect_kb(data_paths)
        except KnowledgeNotReadyError as exc:
            raise ToolError(
                f"{exc} Install the optional RAG extra with `pip install 'exile-mentor-mcp[rag]'` "
                "if you also want dense retrieval."
            ) from exc
        try:
            return hybrid_search(conn, data_paths, query, k=k, source=source)
        except ValueError as exc:
            raise ToolError(f"Invalid search_knowledge argument: {exc}") from exc
        finally:
            conn.close()

    @server.tool(
        annotations=ToolAnnotations(
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        )
    )
    def manage_build_profile(
        action: str = "get",
        profile_id: str | None = None,
        name: str | None = None,
        class_name: str | None = None,
        ascendancy: str | None = None,
        level: int | None = None,
        main_skill: str | None = None,
        priorities: list[str] | None = None,
        tags: list[str] | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        """Get, set, list or delete a local build profile (class, skill, priorities, tags).

        Profiles live only on this machine (data directory profiles.json) and let explain_item
        and compare_items add profile-aware keyword/concept notes. Priorities accept Turkish or
        English words and are normalized to concept ids ("Can"/"life" -> "life",
        "ateş direnci" -> "fire_resistance"). This tool writes local data; the delete action
        removes a profile permanently.

        Args:
            action: get, set, list or delete.
            profile_id: Profile id (default "default"); 1-40 safe characters.
            name: Display name.
            class_name: Character class, e.g. Sorceress.
            ascendancy: Ascendancy, e.g. Stormweaver.
            level: Character level 1-100.
            main_skill: Main skill gem name in English or Turkish (e.g. "Arc" or a bundled TR
                gem name such as "Zırh Patlaması"); its gem tags are used for profile notes.
            priorities: Priority concepts in EN or TR (e.g. ["life", "ateş direnci"]).
            tags: Extra preference tags (e.g. ["spell", "lightning"]).
            notes: Free-form note (max 500 chars).

        Returns:
            found, action, and either profile (get/set), profiles+count (list) or deleted flag.
            Unknown priority words are kept as slugs and reported in unmatched_priorities.
        """
        try:
            return manage_profile(
                data_paths,
                action=action,
                profile_id=profile_id,
                name=name,
                class_name=class_name,
                ascendancy=ascendancy,
                level=level,
                main_skill=main_skill,
                priorities=priorities,
                tags=tags,
                notes=notes,
            )
        except ValueError as exc:
            raise ToolError(f"Invalid manage_build_profile argument: {exc}") from exc

    # ------------------------------------------------------------------ resources

    @server.resource(
        "exile-mentor://data/status",
        name="Data status",
        description="Game-data kernel + knowledge corpus status, versions, counts and licenses.",
        mime_type="application/json",
    )
    def data_status_resource() -> str:
        payload: dict[str, Any] = {
            "server_version": __version__,
            "game_data": {"ready": False, "hint": _NOT_READY_HINT},
            "knowledge": get_knowledge_status(data_paths),
            "freshness": freshness_for_status(data_paths),
        }
        try:
            conn = connect(data_paths)
        except DataNotReadyError as exc:
            payload["game_data"] = {"ready": False, "hint": _NOT_READY_HINT, "detail": str(exc)}
        else:
            try:
                payload["game_data"] = query_data_status(conn)
            finally:
                conn.close()
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @server.resource(
        "exile-mentor://glossary/tr-en",
        name="TR-EN glossary",
        description="Bundled Path of Exile 2 English-Turkish terminology (MIT; base terms from poe2-turkce-yama).",
        mime_type="application/json",
    )
    def glossary_resource() -> str:
        glossary = get_glossary()
        payload = {
            "license": "MIT",
            "attribution": "ExileMentor; base terms from poe2-turkce-yama contributors (MIT)",
            "term_count": len(glossary.terms),
            "concept_count": len(glossary.concepts),
            "terms": [
                {"en": term.en, "tr": term.tr, "category": term.category, "note": term.note}
                for term in glossary.terms
            ],
            "concepts": [
                {
                    "id": concept.id,
                    "en": concept.en,
                    "tr": concept.tr,
                    "summary_en": concept.summary_en,
                    "summary_tr": concept.summary_tr,
                    "tags": list(concept.tags),
                }
                for concept in glossary.concepts
            ],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @server.resource(
        "exile-mentor://knowledge/sources",
        name="Knowledge sources",
        description="Knowledge-corpus, Turkish name/mod data and glossary sources, counts and licenses.",
        mime_type="application/json",
    )
    def knowledge_sources_resource() -> str:
        from exile_mentor.knowledge.tr_mods import (
            TR_MODS_ATTRIBUTION,
            TR_MODS_LICENSE,
            get_tr_mod_templates,
        )
        from exile_mentor.knowledge.tr_names import (
            TR_NAMES_ATTRIBUTION,
            TR_NAMES_LICENSE,
            get_tr_names,
        )

        tr_names = get_tr_names()
        tr_mods = get_tr_mod_templates()
        counts: dict[str, int] = {}
        for entry in tr_names.entries:
            counts[entry.kind] = counts.get(entry.kind, 0) + 1
        payload = get_knowledge_status(data_paths)
        payload["tr_names"] = {
            "rows": len(tr_names.entries),
            "by_kind": counts,
            "license": TR_NAMES_LICENSE,
            "attribution": TR_NAMES_ATTRIBUTION,
            "file": "exile_mentor/knowledge/data/tr_names.tsv",
        }
        payload["tr_mod_templates"] = {
            "rows": len(tr_mods.templates),
            "mod_ids": len(tr_mods.by_mod_id),
            "license": TR_MODS_LICENSE,
            "attribution": TR_MODS_ATTRIBUTION,
            "file": "exile_mentor/knowledge/data/tr_mod_templates.tsv",
        }
        payload["freshness"] = freshness_for_status(data_paths)
        payload["notes"] = [
            "Bundled static layers (TR names/mod templates, glossary, concept cards, wiki snapshot) carry a provenance manifest (knowledge/data/sources_manifest.json).",
            "Run `exile-mentor refresh --check` to compare every layer with upstream RePoE/poe2db/glossary/PoE2 Wiki, and `exile-mentor refresh` to refresh/rebuild them.",
            "Structured boss/encounter/act records are extracted from the wiki snapshot into knowledge.sqlite (table bosses) with page revision citations.",
        ]
        return json.dumps(payload, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------ prompts

    @server.prompt(
        name="item-coach",
        description="Guided workflow to explain a pasted item, then suggest what to check next.",
    )
    def item_coach_prompt(item_text: str, locale: str = "tr") -> str:
        language = "Turkish" if locale.lower().startswith("tr") else "English"
        return (
            f"You are ExileMentor, a patient Path of Exile 2 mentor. Reply in {language}.\n"
            "1) Call explain_item with the item text below and locale="
            f"'{locale}'.\n2) Summarise the item in plain language: what it is, its base, flags, "
            "and each mod line with its category, tier (per-base T#/N) and roll position.\n"
            "3) Highlight only evidence-backed points; for unmatched lines read unmatched_reason "
            "and say what is missing instead of guessing.\n4) Use the evidence passages as "
            "citations; keep URLs and licenses.\n5) Finish with 2-3 concrete next checks (e.g. "
            "compare with get_mod_pool, search_knowledge for a mechanic, or compare_items).\n\n"
            f"ITEM:\n{item_text}"
        )

    @server.prompt(
        name="compare-two-items",
        description="Guided workflow to compare two items and explain the deltas without inventing DPS.",
    )
    def compare_prompt(item_text_a: str, item_text_b: str, locale: str = "tr") -> str:
        language = "Turkish" if locale.lower().startswith("tr") else "English"
        return (
            f"You are ExileMentor. Reply in {language}.\n"
            "1) Call compare_items with both item texts and locale="
            f"'{locale}'.\n2) Explain shared lines with value/tier deltas and list lines that "
            "exist only in A or B.\n3) Explain property deltas and, if present, the computed "
            "weapon DPS (state that it is a simple formula, not a PoB simulation).\n4) Do not "
            "invent DPS/EHP/price numbers; recommend Path of Building for full simulation.\n\n"
            f"ITEM A:\n{item_text_a}\n\nITEM B:\n{item_text_b}"
        )

    @server.prompt(
        name="mechanic-tutor",
        description="Evidence-first mechanics/boss explanation workflow using search_knowledge, get_entry and get_boss_guide.",
    )
    def mechanic_tutor_prompt(question: str, locale: str = "tr") -> str:
        language = "Turkish" if locale.lower().startswith("tr") else "English"
        return (
            f"You are ExileMentor. Reply in {language}.\n"
            f"Question: {question}\n"
            "1) If the question names a boss, encounter or act, call get_boss_guide first "
            "(structured wiki facts + cited passages), then get_entry(kind='boss') when you "
            "need the raw record. Otherwise call search_knowledge for the question (and for a "
            "Turkish paraphrase if needed).\n"
            "2) If a named item/skill/keyword appears, call search_game_data and get_entry to "
            "verify names, tags and keyword definitions.\n3) Answer only from the returned "
            "structured fields and evidence passages; quote chunk titles/URLs/revision ids and "
            "keep licenses. If a structured field is empty or evidence is missing, say so "
            "explicitly instead of guessing mechanics, resistances or phases.\n4) Keep the "
            "answer beginner-friendly and under ~300 words."
        )

    @server.prompt(
        name="boss-coach",
        description="Evidence-first boss/encounter coaching workflow using get_boss_guide, get_entry and search_knowledge.",
    )
    def boss_coach_prompt(boss: str, locale: str = "tr") -> str:
        language = "Turkish" if locale.lower().startswith("tr") else "English"
        return (
            f"You are ExileMentor. Reply in {language}.\n"
            f"Boss/encounter: {boss}\n"
            "1) Call get_boss_guide(boss=..., locale=..., evidence_k=5).\n"
            "2) If needed, call get_entry(kind='boss', query=...) for the raw structured record "
            "(damage types, resistances/weaknesses, enemy types, abilities, phases, locations).\n"
            "3) For follow-up mechanics or preparation questions, call search_knowledge with the "
            "boss name plus the topic (e.g. 'Count Geonor freeze phases', 'Xesht hand beam', "
            "'Trial of the Sekhemas honour resistance') and use only returned passages.\n"
            "4) Present: (a) structured facts that exist, (b) missing structured fields, "
            "(c) mechanics/preparation checklist grounded in the evidence passages. Translate the "
            "English evidence passages into the reply language; cite chunk "
            "ids/URLs/revision ids and keep licenses (wiki CC BY-NC-SA 3.0).\n"
            "5) Never invent damage types, resistances, phase names, abilities, drop rates or "
            "boss mechanics. If there is no evidence, say so and suggest what data is missing."
        )

    return server
