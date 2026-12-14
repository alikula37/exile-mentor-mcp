"""Read-only query layer over the SQLite data kernel.

Every function returns plain dictionaries/lists so that both the MCP server and
tests can use them without ORM models. Lookups are deterministic: the same
input against the same database snapshot yields the same output.
"""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from typing import Any
from urllib.parse import quote

from exile_mentor.config import Paths
from exile_mentor.textnorm import collapse_space, normalize_template, plain_mod_text, strip_markup

COUNTED_TABLES = (
    "item_classes",
    "base_items",
    "mods",
    "mod_stats",
    "mod_spawn_weights",
    "base_pool_groups",
    "mod_pools",
    "uniques",
    "gems",
    "keywords",
)

GENERATION_TYPE_FILTERS: dict[str, tuple[str, ...]] = {
    "affix": ("prefix", "suffix"),
    "prefix": ("prefix",),
    "suffix": ("suffix",),
    "corrupted": ("corrupted",),
    "unique": ("unique",),
    "all": ("prefix", "suffix", "corrupted", "unique", "expedition_logbook"),
}

#: Leading words that some clipboard texts add to a base name (e.g. "Expert Composite Bow").
_TIER_PREFIXES = ("expert", "advanced", "grand", "masterwork", "exceptional", "fine")


class DataNotReadyError(RuntimeError):
    """Raised when the local SQLite data kernel has not been built yet."""


def connect(paths: Paths) -> sqlite3.Connection:
    """Open the data kernel read-only."""
    if not paths.db.exists():
        raise DataNotReadyError(
            f"Database not found at {paths.db}. Run `exile-mentor fetch-data` and "
            "`exile-mentor build-db` first."
        )
    conn = sqlite3.connect(f"{paths.db.as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _meta(conn: sqlite3.Connection) -> dict[str, str]:
    return dict(conn.execute("SELECT key, value FROM meta").fetchall())


def _json(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def _reference_url(page: str) -> str:
    return f"https://poe2db.tw/us/{quote(page.replace(' ', '_'))}"


def get_data_status(conn: sqlite3.Connection) -> dict[str, Any]:
    """Return dataset version, build time and row counts."""
    meta = _meta(conn)
    counts = {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in COUNTED_TABLES}
    return {
        "ready": True,
        "schema_version": int(meta.get("schema_version", "0")),
        "data_source": meta.get("data_source"),
        "data_version": meta.get("data_version"),
        "data_fetched_at": meta.get("data_fetched_at"),
        "built_at": meta.get("built_at"),
        "counts": counts,
        "notes": [
            "Facts are derived from the RePoE fork export (community datamine of GGG game data).",
            "Mod tiers are computed per base item: within each spawnable mod group (generation type + mod group), "
            "T1 is the highest required level available on that base. This matches in-game advanced item descriptions.",
            "Spawn weights in the current RePoE export are uniform for item affixes, so exact roll odds are not claimed.",
        ],
    }


# --------------------------------------------------------------------------- base resolution


def _base_dict(row: sqlite3.Row, match: str) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "item_class": row["item_class"],
        "item_class_name": row["item_class_name"] if "item_class_name" in row.keys() else None,
        "drop_level": row["drop_level"],
        "release_state": row["release_state"],
        "match": match,
    }


def _like_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def resolve_base(conn: sqlite3.Connection, query: str, limit: int = 8) -> list[dict[str, Any]]:
    """Resolve a free-form base name or id to candidate base items, best first."""
    q = collapse_space(query or "")
    if not q:
        return []
    select = (
        "SELECT b.id, b.name, b.item_class, c.name AS item_class_name, b.drop_level, b.release_state "
        "FROM base_items b LEFT JOIN item_classes c ON c.id = b.item_class "
    )
    found: list[tuple[int, int, dict[str, Any]]] = []
    seen: set[str] = set()

    def add(rows: list[sqlite3.Row], match: str, rank: int) -> None:
        for row in rows:
            if row["id"] in seen:
                continue
            seen.add(row["id"])
            found.append((rank, -(len(row["name"] or "")), _base_dict(row, match)))

    add(
        conn.execute(select + "WHERE b.id = ?", (q,)).fetchall(),
        "id",
        0,
    )
    add(
        conn.execute(select + "WHERE b.name = ? COLLATE NOCASE", (q,)).fetchall(),
        "name",
        1,
    )

    # "Expert Composite Bow" -> "Composite Bow"
    parts = q.split(" ", 1)
    if len(parts) == 2 and parts[0].lower() in _TIER_PREFIXES:
        add(
            conn.execute(select + "WHERE b.name = ? COLLATE NOCASE", (parts[1],)).fetchall(),
            "name_without_tier_prefix",
            2,
        )

    # Turkish entity names harvested from poe2db: "Altın Yüzüğü" -> Gold Ring, "Demir Yüzüğü" -> Iron Ring
    if not found:
        from exile_mentor.knowledge.tr_names import match_tr_names_in_query, slugify

        tr_entries = [
            entry
            for entry, _ in match_tr_names_in_query(q)
            if entry.kind in ("base_item", "currency", "gem")
        ]
        if tr_entries:
            slug_map = {entry.slug: entry for entry in tr_entries}
            for row in conn.execute(select).fetchall():
                if slugify(row["name"]) in slug_map:
                    add([row], "tr_name", 2)
                    if len(found) >= limit:
                        break

    # Glossary fallback ("Gold Ring" -> "Altın Yüzüğü" etc.)
    if not found:
        from exile_mentor.knowledge.glossary import expand_query

        for term in expand_query(q)["english_terms"]:
            add(
                conn.execute(select + "WHERE b.name = ? COLLATE NOCASE", (term,)).fetchall(),
                "glossary_translation",
                2,
            )

    # Magic item names embed the base name: "Chalybeous Ashen Staff of the Augur".
    if not found and len(q) > 3:
        rows = conn.execute(
            select
            + "WHERE ? LIKE '%' || b.name || '%' ESCAPE '\\' AND b.name <> '' "
            "ORDER BY LENGTH(b.name) DESC LIMIT ?",
            (q, limit),
        ).fetchall()
        for row in rows:
            name = row["name"]
            idx = q.lower().find(name.lower())
            before = q[idx - 1] if idx > 0 else " "
            after = q[idx + len(name)] if idx + len(name) < len(q) else " "
            if before.isalnum() or after.isalnum():
                continue
            if row["id"] not in seen:
                seen.add(row["id"])
                found.append((3, -len(name), _base_dict(row, "contained_in_query")))

    if not found:
        like = f"%{_like_escape(q)}%"
        rows = conn.execute(
            select + "WHERE b.name LIKE ? ESCAPE '\\' COLLATE NOCASE ORDER BY LENGTH(b.name) LIMIT ?",
            (like, limit),
        ).fetchall()
        add(rows, "partial", 4)

    found.sort(key=lambda item: (item[0], item[1], item[2]["name"]))
    return [entry for _, _, entry in found[:limit]]


# --------------------------------------------------------------------------- mod pools


def pool_tiers(conn: sqlite3.Connection, base_id: str) -> dict[str, tuple[int, int]]:
    """mod id -> (tier, family_size) within one base item's spawnable pool.

    Tiers follow the in-game advanced item description: inside each
    (generation type, mod group) family of a base, tier 1 is the highest
    required level that can spawn on that base.
    """
    rows = conn.execute(
        "SELECT mod_id, generation_type, mod_group, req_level FROM mod_pools "
        "WHERE base_id = ? AND generation_type IN ('prefix', 'suffix')",
        (base_id,),
    ).fetchall()
    groups: dict[tuple[str, str], list[tuple[int, str]]] = defaultdict(list)
    for row in rows:
        groups[(row["generation_type"], row["mod_group"])].append((row["req_level"], row["mod_id"]))
    tiers: dict[str, tuple[int, int]] = {}
    for items in groups.values():
        levels = sorted({level for level, _ in items}, reverse=True)
        rank = {level: index + 1 for index, level in enumerate(levels)}
        for level, mod_id in items:
            tiers[mod_id] = (rank[level], len(items))
    return tiers


def _mod_pool_tier_distribution(conn: sqlite3.Connection, mod_id: str) -> list[dict[str, int]]:
    """How a mod's per-base tier varies across the bases that can roll it."""
    rows = conn.execute(
        """
        WITH ranked AS (
            SELECT mod_id, base_id, generation_type, mod_group, req_level,
                   DENSE_RANK() OVER (
                       PARTITION BY base_id, generation_type, mod_group ORDER BY req_level DESC
                   ) AS tier,
                   COUNT(*) OVER (PARTITION BY base_id, generation_type, mod_group) AS family_size
            FROM mod_pools
            WHERE generation_type IN ('prefix', 'suffix')
        )
        SELECT tier, family_size, COUNT(*) AS base_count
        FROM ranked WHERE mod_id = ?
        GROUP BY tier, family_size
        ORDER BY tier, family_size
        """,
        (mod_id,),
    ).fetchall()
    return [
        {"tier": row["tier"], "family_size": row["family_size"], "base_count": row["base_count"]}
        for row in rows
    ]


def stats_for(conn: sqlite3.Connection, mod_ids: list[str]) -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {mod_id: [] for mod_id in mod_ids}
    for start in range(0, len(mod_ids), 400):
        chunk = mod_ids[start : start + 400]
        marks = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"SELECT mod_id, stat_id, min, max FROM mod_stats WHERE mod_id IN ({marks}) ORDER BY mod_id, ord",
            chunk,
        ).fetchall()
        for row in rows:
            result[row["mod_id"]].append({"id": row["stat_id"], "min": row["min"], "max": row["max"]})
    return result


def _mod_summary(row: sqlite3.Row, stats: list[dict[str, Any]], tiers: dict[str, tuple[int, int]]) -> dict[str, Any]:
    tier, family_size = tiers.get(row["id"], (None, None))
    return {
        "mod_id": row["id"],
        "name": row["name"],
        "mod_group": row["type"],
        "generation_type": row["generation_type"],
        "tier": tier,
        "family_size": family_size,
        "required_level": row["required_level"],
        "text": plain_mod_text(row["text"]),
        "template": normalize_template(row["text"]),
        "stats": stats,
    }


def get_mod_pool(
    conn: sqlite3.Connection,
    base: str,
    *,
    item_level: int | None = None,
    generation_type: str = "affix",
    contains: str | None = None,
    max_tier: int | None = None,
) -> dict[str, Any]:
    """List the modifiers that can spawn on a base item, with family tiers.

    ``generation_type`` is one of ``affix`` (prefix + suffix), ``prefix``,
    ``suffix``, ``corrupted``, ``unique`` or ``all``. ``item_level`` filters to
    mods whose required level is at most the given item level. ``contains`` is a
    case-insensitive substring filter over mod text, affix name and mod group.
    """
    gen_key = (generation_type or "affix").lower()
    if gen_key not in GENERATION_TYPE_FILTERS:
        raise ValueError(
            f"Unknown generation_type {generation_type!r}. "
            f"Expected one of: {', '.join(GENERATION_TYPE_FILTERS)}."
        )
    if item_level is not None and not (1 <= item_level <= 100):
        raise ValueError("item_level must be between 1 and 100.")

    candidates = resolve_base(conn, base)
    if not candidates:
        return {"found": False, "query": base, "reason": "base_not_found"}
    chosen = candidates[0]
    base_row = conn.execute("SELECT * FROM base_items WHERE id = ?", (chosen["id"],)).fetchone()
    if base_row is None:  # pragma: no cover - guarded by resolve_base
        return {"found": False, "query": base, "reason": "base_not_found"}

    gen_types = GENERATION_TYPE_FILTERS[gen_key]
    marks = ",".join("?" for _ in gen_types)
    rows = conn.execute(
        f"""
        SELECT m.id, m.name, m.type, m.generation_type, m.required_level, m.text,
               mp.mod_group, mp.req_level
        FROM mod_pools mp
        JOIN mods m ON m.id = mp.mod_id
        WHERE mp.base_id = ? AND mp.generation_type IN ({marks})
        """,
        [base_row["id"], *gen_types],
    ).fetchall()
    tiers = pool_tiers(conn, base_row["id"])
    stats = stats_for(conn, [row["id"] for row in rows])
    needle = (contains or "").strip().lower()

    groups: dict[str, list[dict[str, Any]]] = {gen: [] for gen in gen_types}
    total_available = 0
    for row in rows:
        if item_level is not None and row["req_level"] > item_level:
            continue
        summary = _mod_summary(row, stats[row["id"]], tiers)
        summary["req_level"] = row["req_level"]
        if max_tier is not None and (summary["tier"] is None or summary["tier"] > max_tier):
            continue
        if needle:
            haystack = " ".join(
                [summary["text"], summary["name"] or "", summary["mod_group"] or "", summary["mod_id"]]
            ).lower()
            if needle not in haystack:
                continue
        groups[row["generation_type"]].append(summary)
        total_available += 1

    for entries in groups.values():
        entries.sort(key=lambda item: (item["tier"] if item["tier"] is not None else 999, item["mod_group"], item["mod_id"]))

    implicits: list[dict[str, Any]] = []
    for mod_id in _json(base_row["implicits"], []):
        imp = conn.execute("SELECT * FROM mods WHERE id = ?", (mod_id,)).fetchone()
        if imp is None:
            continue
        imp_stats = stats_for(conn, [mod_id])[mod_id]
        implicits.append(
            {
                "mod_id": imp["id"],
                "name": imp["name"],
                "text": plain_mod_text(imp["text"]),
                "template": normalize_template(imp["text"]),
                "stats": imp_stats,
            }
        )

    result: dict[str, Any] = {
        "found": True,
        "base": {
            "id": base_row["id"],
            "name": base_row["name"],
            "item_class": base_row["item_class"],
            "item_class_name": chosen.get("item_class_name"),
            "drop_level": base_row["drop_level"],
            "tags": _json(base_row["tags"], []),
        },
        "item_level": item_level,
        "generation_type": gen_key,
        "filters": {"contains": contains, "max_tier": max_tier},
        "mods": groups,
        "implicits": implicits,
        "summary": {
            "returned": total_available,
            "by_generation_type": {gen: len(entries) for gen, entries in groups.items()},
            "note": "Tiers are per base: within a mod group, tier 1 is the highest required level "
            "spawnable on this base (matches in-game advanced item descriptions).",
        },
    }
    if len(candidates) > 1:
        result["other_base_matches"] = candidates[1:5]
    return result


# --------------------------------------------------------------------------- entries


def _entry_base_item(conn: sqlite3.Connection, row: sqlite3.Row, data_version: str | None) -> dict[str, Any]:
    cls = conn.execute("SELECT * FROM item_classes WHERE id = ?", (row["item_class"],)).fetchone()
    imp_ids = _json(row["implicits"], [])
    stats = stats_for(conn, imp_ids)
    implicits = []
    for mod_id in imp_ids:
        imp = conn.execute("SELECT * FROM mods WHERE id = ?", (mod_id,)).fetchone()
        if imp is not None:
            implicits.append(_mod_summary(imp, stats[mod_id], {}))
    props = _json(row["properties"], {})
    pool_counts = {
        r["generation_type"]: r["n"]
        for r in conn.execute(
            "SELECT generation_type, COUNT(*) AS n FROM mod_pools WHERE base_id = ? GROUP BY generation_type",
            (row["id"],),
        ).fetchall()
    }
    pool_group = conn.execute(
        "SELECT item_class_group, tag_combo FROM base_pool_groups WHERE base_id = ? LIMIT 1", (row["id"],)
    ).fetchone()
    return {
        "kind": "base_item",
        "entry": {
            "id": row["id"],
            "name": row["name"],
            "item_class": row["item_class"],
            "item_class_name": cls["name"] if cls else None,
            "category": cls["category"] if cls else None,
            "domain": row["domain"],
            "drop_level": row["drop_level"],
            "release_state": row["release_state"],
            "inventory_size": [row["inventory_width"], row["inventory_height"]],
            "tags": _json(row["tags"], []),
            "properties": props,
            "requirements": _json(row["requirements"], None),
            "implicits": implicits,
            "pool_group": pool_group["item_class_group"] if pool_group else None,
            "mod_pool_counts": pool_counts,
        },
        "source": {
            "dataset": "RePoE fork",
            "ref": f"base_items:{row['id']}",
            "data_version": data_version,
            "reference_url": _reference_url(row["name"]) if row["name"] else None,
        },
    }


def _entry_unique(conn: sqlite3.Connection, row: sqlite3.Row, data_version: str | None) -> dict[str, Any]:
    variants = conn.execute(
        "SELECT key, is_alternate_art FROM uniques WHERE id = ? ORDER BY key", (row["id"],)
    ).fetchall()
    return {
        "kind": "unique",
        "entry": {
            "key": row["key"],
            "id": row["id"],
            "name": row["name"],
            "item_class": row["item_class"],
            "is_alternate_art": bool(row["is_alternate_art"]),
            "visual_id": row["visual_id"],
            "variants": [{"key": v["key"], "is_alternate_art": bool(v["is_alternate_art"])} for v in variants],
        },
        "source": {
            "dataset": "RePoE fork",
            "ref": f"uniques:{row['key']}",
            "data_version": data_version,
            "reference_url": _reference_url(row["name"]),
            "note": "RePoE's uniques export lists identity/class only; unique mod lines are not linked to unique items in this export.",
        },
    }


def _entry_gem(conn: sqlite3.Connection, row: sqlite3.Row, data_version: str | None) -> dict[str, Any]:
    supports = _json(row["recommended_supports"], [])
    names: dict[str, str] = {}
    if supports:
        for start in range(0, len(supports), 400):
            chunk = supports[start : start + 400]
            marks = ",".join("?" for _ in chunk)
            for gem in conn.execute(f"SELECT id, name FROM gems WHERE id IN ({marks})", chunk).fetchall():
                names[gem["id"]] = gem["name"]
    return {
        "kind": "gem",
        "entry": {
            "id": row["id"],
            "name": row["name"],
            "gem_type": row["gem_type"],
            "color": row["color"],
            "crafting_level": row["crafting_level"],
            "release_state": row["release_state"],
            "tags": _json(row["tags"], []),
            "grants_skills": _json(row["grants_skills"], []),
            "recommended_supports": [{"id": sid, "name": names.get(sid)} for sid in supports],
            "support_name": row["support_name"],
            "support_text": row["support_text"],
            "skill_name": row["skill_name"],
            "requirement_weights": _json(row["requirement_weights"], {}),
        },
        "source": {
            "dataset": "RePoE fork",
            "ref": f"gems:{row['id']}",
            "data_version": data_version,
            "reference_url": _reference_url(row["name"]),
        },
    }


def _entry_keyword(conn: sqlite3.Connection, row: sqlite3.Row, data_version: str | None) -> dict[str, Any]:
    return {
        "kind": "keyword",
        "entry": {
            "id": row["id"],
            "term": row["term"],
            "definition": row["definition"],
            "definition_plain": strip_markup(row["definition"]).replace("\r\n", "\n").strip(),
        },
        "source": {
            "dataset": "RePoE fork",
            "ref": f"keywords:{row['id']}",
            "data_version": data_version,
            "reference_url": _reference_url(row["term"]) if row["term"] else None,
        },
    }


def _entry_item_class(conn: sqlite3.Connection, row: sqlite3.Row, data_version: str | None) -> dict[str, Any]:
    count = conn.execute("SELECT COUNT(*) FROM base_items WHERE item_class = ?", (row["id"],)).fetchone()[0]
    examples = [
        r["name"]
        for r in conn.execute(
            "SELECT name FROM base_items WHERE item_class = ? AND name <> '' ORDER BY drop_level, name LIMIT 6",
            (row["id"],),
        ).fetchall()
    ]
    return {
        "kind": "item_class",
        "entry": {
            "id": row["id"],
            "name": row["name"],
            "category": row["category"],
            "category_id": row["category_id"],
            "influence_tags": _json(row["influence_tags"], None),
            "base_item_count": count,
            "examples": examples,
        },
        "source": {"dataset": "RePoE fork", "ref": f"item_classes:{row['id']}", "data_version": data_version},
    }


def _entry_mod(conn: sqlite3.Connection, row: sqlite3.Row, data_version: str | None) -> dict[str, Any]:
    stats = stats_for(conn, [row["id"]])[row["id"]]
    weights = [
        {"tag": r["tag"], "weight": r["weight"]}
        for r in conn.execute(
            "SELECT tag, weight FROM mod_spawn_weights WHERE mod_id = ? ORDER BY weight DESC, tag", (row["id"],)
        ).fetchall()
    ]
    pool_bases = conn.execute(
        "SELECT COUNT(DISTINCT base_id) FROM mod_pools WHERE mod_id = ?", (row["id"],)
    ).fetchone()[0]
    summary = _mod_summary(row, stats, {})
    summary["domain"] = row["domain"]
    summary["groups"] = _json(row["groups"], [])
    summary["adds_tags"] = _json(row["adds_tags"], [])
    summary["implicit_tags"] = _json(row["implicit_tags"], [])
    summary["is_essence_only"] = bool(row["is_essence_only"])
    summary["spawn_weights"] = weights
    summary["pool_base_count"] = pool_bases
    summary["pool_tiers"] = _mod_pool_tier_distribution(conn, row["id"])
    return {
        "kind": "mod",
        "entry": summary,
        "source": {"dataset": "RePoE fork", "ref": f"mods:{row['id']}", "data_version": data_version},
    }


def _collect_candidates(conn: sqlite3.Connection, query: str, limit: int = 10) -> list[dict[str, Any]]:
    like = f"%{_like_escape(query)}%"
    out: list[dict[str, Any]] = []
    rows = conn.execute(
        "SELECT id, name, item_class FROM base_items WHERE name LIKE ? ESCAPE '\\' COLLATE NOCASE AND name <> '' "
        "ORDER BY LENGTH(name), name LIMIT ?",
        (like, limit),
    ).fetchall()
    out += [{"kind": "base_item", "id": r["id"], "name": r["name"], "detail": r["item_class"]} for r in rows]
    rows = conn.execute(
        "SELECT key, id, name, item_class FROM uniques WHERE name LIKE ? ESCAPE '\\' COLLATE NOCASE "
        "ORDER BY LENGTH(name), name LIMIT ?",
        (like, limit),
    ).fetchall()
    out += [
        {"kind": "unique", "id": r["key"], "name": r["name"], "detail": r["item_class"]} for r in rows
    ]
    rows = conn.execute(
        "SELECT id, name, gem_type FROM gems WHERE name LIKE ? ESCAPE '\\' COLLATE NOCASE "
        "ORDER BY LENGTH(name), name LIMIT ?",
        (like, limit),
    ).fetchall()
    out += [{"kind": "gem", "id": r["id"], "name": r["name"], "detail": r["gem_type"]} for r in rows]
    rows = conn.execute(
        "SELECT id, term FROM keywords WHERE (term LIKE ? ESCAPE '\\' COLLATE NOCASE OR id LIKE ? ESCAPE '\\' COLLATE NOCASE) "
        "AND term <> '' ORDER BY LENGTH(term), term LIMIT ?",
        (like, like, limit),
    ).fetchall()
    out += [{"kind": "keyword", "id": r["id"], "name": r["term"], "detail": "keyword"} for r in rows]
    rows = conn.execute(
        "SELECT id, name FROM item_classes WHERE (name LIKE ? ESCAPE '\\' COLLATE NOCASE OR id LIKE ? ESCAPE '\\' COLLATE NOCASE) "
        "ORDER BY LENGTH(name), name LIMIT ?",
        (like, like, limit),
    ).fetchall()
    out += [{"kind": "item_class", "id": r["id"], "name": r["name"], "detail": "item class"} for r in rows]
    return out


def get_entry(conn: sqlite3.Connection, query: str, kind: str = "auto") -> dict[str, Any]:
    """Look up one game-data record by id or name.

    ``kind`` is ``auto``, ``base_item``, ``unique``, ``gem``, ``keyword``,
    ``item_class`` or ``mod``. With ``auto``, ids are tried first, then names in
    that same order; the first exact match wins and any other exact matches are
    listed under ``other_matches``. When nothing matches exactly, near matches
    are returned under ``candidates``.
    """
    q = collapse_space(query or "")
    allowed = {"auto", "base_item", "unique", "gem", "keyword", "item_class", "mod"}
    if kind not in allowed:
        raise ValueError(f"Unknown kind {kind!r}. Expected one of: {', '.join(sorted(allowed))}.")
    if not q:
        return {"found": False, "query": query, "reason": "empty_query", "candidates": []}

    data_version = _meta(conn).get("data_version")
    kinds = [k for k in ("base_item", "unique", "gem", "keyword", "item_class", "mod") if kind in ("auto", k)]
    matches: list[dict[str, Any]] = []

    def add_match(doc: dict[str, Any]) -> None:
        matches.append(doc)

    # 1) exact ids
    if "base_item" in kinds:
        row = conn.execute("SELECT * FROM base_items WHERE id = ?", (q,)).fetchone()
        if row is not None:
            add_match(_entry_base_item(conn, row, data_version))
    if "unique" in kinds:
        row = conn.execute("SELECT * FROM uniques WHERE key = ?", (q,)).fetchone()
        if row is not None:
            add_match(_entry_unique(conn, row, data_version))
    if "gem" in kinds:
        row = conn.execute("SELECT * FROM gems WHERE id = ?", (q,)).fetchone()
        if row is not None:
            add_match(_entry_gem(conn, row, data_version))
    if "keyword" in kinds:
        row = conn.execute("SELECT * FROM keywords WHERE id = ? COLLATE NOCASE", (q,)).fetchone()
        if row is not None:
            add_match(_entry_keyword(conn, row, data_version))
    if "mod" in kinds:
        row = conn.execute("SELECT * FROM mods WHERE id = ? COLLATE NOCASE", (q,)).fetchone()
        if row is not None:
            add_match(_entry_mod(conn, row, data_version))

    # 2) exact names (only when no id matched or the requested kind is narrower)
    if not matches:
        if "base_item" in kinds:
            for row in conn.execute(
                "SELECT * FROM base_items WHERE name = ? COLLATE NOCASE ORDER BY id", (q,)
            ).fetchall():
                add_match(_entry_base_item(conn, row, data_version))
        if "unique" in kinds:
            for row in conn.execute(
                "SELECT * FROM uniques WHERE name = ? COLLATE NOCASE OR id = ? COLLATE NOCASE ORDER BY key",
                (q, q),
            ).fetchall():
                add_match(_entry_unique(conn, row, data_version))
        if "gem" in kinds:
            for row in conn.execute(
                "SELECT * FROM gems WHERE name = ? COLLATE NOCASE ORDER BY id", (q,)
            ).fetchall():
                add_match(_entry_gem(conn, row, data_version))
        if "keyword" in kinds:
            for row in conn.execute(
                "SELECT * FROM keywords WHERE term = ? COLLATE NOCASE ORDER BY id", (q,)
            ).fetchall():
                add_match(_entry_keyword(conn, row, data_version))
        if "item_class" in kinds:
            for row in conn.execute(
                "SELECT * FROM item_classes WHERE name = ? COLLATE NOCASE OR id = ? COLLATE NOCASE ORDER BY id",
                (q, q),
            ).fetchall():
                add_match(_entry_item_class(conn, row, data_version))

    # 3) Turkish entity names (poe2db /tr/): "Perandus Mührü", "Zırh Patlaması", "Demir Yüzüğü"
    matched_tr_name: str | None = None
    external_matches: list[dict[str, Any]] = []
    if not matches:
        from exile_mentor.knowledge.tr_names import (
            english_name_from_slug,
            lookup_tr_entity,
            poedb_tr_url,
            slugify,
        )

        tr_entries = lookup_tr_entity(q)
        for entry in tr_entries:
            found_for_entry = False
            if entry.kind in ("base_item", "currency") and "base_item" in kinds:
                for row in conn.execute("SELECT * FROM base_items WHERE name <> ''").fetchall():
                    if slugify(row["name"]) == entry.slug:
                        add_match(_entry_base_item(conn, row, data_version))
                        matched_tr_name = entry.tr_name
                        found_for_entry = True
                        break
            elif entry.kind == "unique" and "unique" in kinds:
                for row in conn.execute("SELECT * FROM uniques").fetchall():
                    if slugify(row["name"]) == entry.slug:
                        add_match(_entry_unique(conn, row, data_version))
                        matched_tr_name = entry.tr_name
                        found_for_entry = True
                        break
            elif entry.kind == "gem" and "gem" in kinds:
                for row in conn.execute("SELECT * FROM gems").fetchall():
                    if slugify(row["name"]) == entry.slug:
                        add_match(_entry_gem(conn, row, data_version))
                        matched_tr_name = entry.tr_name
                        found_for_entry = True
            if matches and found_for_entry:
                break
            if not found_for_entry:
                # Name is known from poe2db /tr/ but the entity is absent from the local
                # RePoE snapshot (for example 18 newer uniques). Return an honest external pointer.
                external_matches.append(
                    {
                        "kind": entry.kind,
                        "name_tr": entry.tr_name,
                        "name_en": english_name_from_slug(entry.slug),
                        "tr_base": entry.tr_base or None,
                        "poedb_url": poedb_tr_url(entry.href or entry.slug),
                        "note": "Not present in the local RePoE snapshot; external poe2db reference only (no stats).",
                    }
                )

    if matches:
        first = matches[0]
        result = {"found": True, **first}
        if matched_tr_name:
            result["matched_tr_name"] = matched_tr_name
        if external_matches:
            result["external_matches"] = external_matches[:5]
        if len(matches) > 1:
            result["other_matches"] = [
                {"kind": m["kind"], "ref": m["source"]["ref"], "name": m["entry"].get("name")} for m in matches[1:8]
            ]
        return result

    candidates = _collect_candidates(conn, q)
    if kind == "mod":
        like = f"%{_like_escape(q)}%"
        rows = conn.execute(
            "SELECT id, name, text FROM mods WHERE id LIKE ? ESCAPE '\\' COLLATE NOCASE OR name LIKE ? ESCAPE '\\' COLLATE NOCASE "
            "OR text LIKE ? ESCAPE '\\' COLLATE NOCASE LIMIT 10",
            (like, like, like),
        ).fetchall()
        candidates += [
            {"kind": "mod", "id": r["id"], "name": r["name"] or r["id"], "detail": plain_mod_text(r["text"])[:120]}
            for r in rows
        ]
    result = {"found": False, "query": query, "kind": kind, "candidates": candidates[:25]}
    if external_matches:
        result["external_matches"] = external_matches[:5]
    return result
