"""Deterministic ingest of RePoE JSON exports into the SQLite data kernel."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from exile_mentor.config import Paths
from exile_mentor.data.fetch import DEFAULT_FILES, Manifest, load_manifest
from exile_mentor.data.schema import SCHEMA_SQL, SCHEMA_VERSION
from exile_mentor.textnorm import plain_mod_text


class BuildError(RuntimeError):
    """Raised when the database cannot be built from local raw data."""


@dataclass(frozen=True)
class BuildSummary:
    db_path: Path
    data_version: str
    built_at: str
    duration_s: float
    db_bytes: int
    counts: dict[str, int]


def _dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _load_raw(paths: Paths, name: str) -> Any:
    path = paths.raw_repoe / name
    if not path.exists():
        raise BuildError(f"Missing raw file {path}. Run `exile-mentor fetch-data` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _insert_item_classes(cur: sqlite3.Cursor, data: dict[str, Any]) -> int:
    rows = [
        (
            key,
            (value or {}).get("name") or key,
            (value or {}).get("category"),
            (value or {}).get("category_id"),
            _dumps((value or {}).get("influence_tags")),
        )
        for key, value in data.items()
    ]
    cur.executemany("INSERT INTO item_classes (id, name, category, category_id, influence_tags) VALUES (?,?,?,?,?)", rows)
    return len(rows)


def _insert_base_items(cur: sqlite3.Cursor, data: dict[str, Any]) -> int:
    rows = []
    for key, value in data.items():
        requirements = value.get("requirements")
        rows.append(
            (
                key,
                value.get("name") or "",
                value.get("item_class") or "Unknown",
                value.get("domain"),
                value.get("drop_level"),
                value.get("release_state"),
                value.get("inventory_width"),
                value.get("inventory_height"),
                value.get("inherits_from"),
                _dumps(value.get("tags") or []),
                _dumps(value.get("implicits") or []),
                _dumps(value.get("properties") or {}),
                _dumps(requirements) if requirements is not None else None,
            )
        )
    cur.executemany(
        """
        INSERT INTO base_items (id, name, item_class, domain, drop_level, release_state,
                                inventory_width, inventory_height, inherits_from, tags,
                                implicits, properties, requirements)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        rows,
    )
    return len(rows)


def _insert_mods(cur: sqlite3.Cursor, data: dict[str, Any]) -> dict[str, int]:
    mod_rows: list[tuple[Any, ...]] = []
    stat_rows: list[tuple[Any, ...]] = []
    weight_rows: list[tuple[Any, ...]] = []
    for mod_id, mod in data.items():
        mod_rows.append(
            (
                mod_id,
                mod.get("name") or "",
                mod.get("type"),
                mod.get("domain"),
                mod.get("generation_type"),
                mod.get("required_level"),
                mod.get("text") or "",
                _dumps(mod.get("groups") or []),
                _dumps(mod.get("adds_tags") or []),
                _dumps(mod.get("implicit_tags") or []),
                1 if mod.get("is_essence_only") else 0,
            )
        )
        for ord_, stat in enumerate(mod.get("stats") or []):
            stat_rows.append((mod_id, ord_, stat.get("id"), stat.get("min"), stat.get("max")))
        for spawn in mod.get("spawn_weights") or []:
            weight_rows.append((mod_id, spawn.get("tag"), spawn.get("weight")))
    cur.executemany(
        """
        INSERT INTO mods (id, name, type, domain, generation_type, required_level, text,
                          groups, adds_tags, implicit_tags, is_essence_only)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """,
        mod_rows,
    )
    cur.executemany("INSERT INTO mod_stats (mod_id, ord, stat_id, min, max) VALUES (?,?,?,?,?)", stat_rows)
    cur.executemany("INSERT OR REPLACE INTO mod_spawn_weights (mod_id, tag, weight) VALUES (?,?,?)", weight_rows)
    return {"mods": len(mod_rows), "mod_stats": len(stat_rows), "mod_spawn_weights": len(weight_rows)}


def _insert_mod_pools(cur: sqlite3.Cursor, data: dict[str, Any]) -> dict[str, int]:
    group_rows: list[tuple[str, str, str]] = []
    pool_rows: list[tuple[str, str, str, str, str, str, int]] = []
    for class_group, combos in data.items():
        for tag_combo, payload in (combos or {}).items():
            payload = payload or {}
            bases: list[str] = payload.get("bases") or []
            for base_id in bases:
                group_rows.append((base_id, class_group, tag_combo))
            flat_mods: list[tuple[str, str, str, int]] = []
            for generation_type, groups in (payload.get("mods") or {}).items():
                for mod_group, mod_map in (groups or {}).items():
                    for mod_id, req_level in (mod_map or {}).items():
                        # RePoE's per-base pool maps mod id -> required level.
                        flat_mods.append((generation_type, mod_group, mod_id, int(req_level)))
            for base_id in bases:
                for generation_type, mod_group, mod_id, req_level in flat_mods:
                    pool_rows.append(
                        (base_id, class_group, tag_combo, generation_type, mod_group, mod_id, req_level)
                    )
    cur.executemany(
        "INSERT OR REPLACE INTO base_pool_groups (base_id, item_class_group, tag_combo) VALUES (?,?,?)",
        group_rows,
    )
    cur.executemany(
        """
        INSERT OR REPLACE INTO mod_pools (base_id, item_class_group, tag_combo, generation_type,
                                          mod_group, mod_id, req_level)
        VALUES (?,?,?,?,?,?,?)
        """,
        pool_rows,
    )
    return {"base_pool_groups": len(group_rows), "mod_pools": len(pool_rows)}


def _insert_uniques(cur: sqlite3.Cursor, data: dict[str, Any]) -> int:
    rows = []
    for key, value in data.items():
        rows.append(
            (
                str(key),
                value.get("id") or "",
                value.get("name") or "",
                value.get("item_class") or "Unknown",
                value.get("inventory_width"),
                value.get("inventory_height"),
                1 if value.get("is_alternate_art") else 0,
                (value.get("visual_identity") or {}).get("id"),
                value.get("base_version"),
                value.get("renamed_version"),
            )
        )
    cur.executemany(
        """
        INSERT INTO uniques (key, id, name, item_class, inventory_width, inventory_height,
                             is_alternate_art, visual_id, base_version, renamed_version)
        VALUES (?,?,?,?,?,?,?,?,?,?)
        """,
        rows,
    )
    return len(rows)


def _insert_gems(cur: sqlite3.Cursor, data: dict[str, Any]) -> int:
    rows = []
    for key, value in data.items():
        base_item = value.get("base_item") or {}
        rows.append(
            (
                key,
                base_item.get("display_name") or key,
                value.get("gem_type"),
                value.get("color"),
                value.get("crafting_level"),
                base_item.get("release_state"),
                value.get("skill_name"),
                value.get("support_name"),
                value.get("support_text"),
                _dumps(value.get("grants_skills") or []),
                _dumps(value.get("recommended_supports") or []),
                _dumps(value.get("tags") or []),
                _dumps(value.get("requirement_weights") or {}),
            )
        )
    cur.executemany(
        """
        INSERT INTO gems (id, name, gem_type, color, crafting_level, release_state, skill_name,
                          support_name, support_text, grants_skills, recommended_supports, tags,
                          requirement_weights)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        rows,
    )
    return len(rows)


def _insert_keywords(cur: sqlite3.Cursor, data: dict[str, Any]) -> int:
    rows = [(key, (value or {}).get("term") or "", (value or {}).get("definition") or "") for key, value in data.items()]
    cur.executemany("INSERT INTO keywords (id, term, definition) VALUES (?,?,?)", rows)
    return len(rows)


def _insert_entity_fts(cur: sqlite3.Cursor) -> int:
    """Populate the unified entity search index from the tables just ingested."""
    from exile_mentor.knowledge.tr_names import get_tr_names

    tr_names = get_tr_names()
    rows: list[tuple[str, str, str, str, str]] = []

    base_rows = cur.execute(
        "SELECT b.id, b.name, b.item_class, COALESCE(c.name, '') AS class_name, b.properties, b.tags "
        "FROM base_items b LEFT JOIN item_classes c ON c.id = b.item_class WHERE b.name <> ''"
    ).fetchall()
    for row in base_rows:
        props = _safe_json(row[4], {})
        description = props.get("description") or ""
        alt = f"{row[3]} {row[2]} {row[5] or ''} {tr_names.name_for('base_item', row[1]) or ''}".strip()
        rows.append((f"base_item:{row[0]}", "base_item", row[1], alt, description))

    unique_rows = cur.execute("SELECT key, id, name, item_class FROM uniques").fetchall()
    for row in unique_rows:
        tr_name = tr_names.name_for("unique", row[2]) or ""
        alt = f"{row[1]} {row[3]} {tr_name}".strip()
        rows.append((f"unique:{row[0]}", "unique", row[2], alt, f"Unique {row[3]}"))

    gem_rows = cur.execute(
        "SELECT id, name, gem_type, tags, grants_skills, COALESCE(support_text, '') FROM gems"
    ).fetchall()
    for row in gem_rows:
        tr_name = tr_names.name_for("gem", row[1]) or ""
        alt = f"{row[2] or ''} {row[3] or ''} {tr_name}".strip()
        body = f"{row[4] or ''} {row[5] or ''}".strip()
        rows.append((f"gem:{row[0]}", "gem", row[1], alt, body))

    class_rows = cur.execute("SELECT id, name, COALESCE(category, '') FROM item_classes").fetchall()
    for row in class_rows:
        rows.append((f"item_class:{row[0]}", "item_class", row[1], row[0], row[2]))

    keyword_rows = cur.execute("SELECT id, term, definition FROM keywords").fetchall()
    for row in keyword_rows:
        rows.append((f"keyword:{row[0]}", "keyword", row[1] or row[0], row[0], plain_mod_text(row[2])))

    mod_rows = cur.execute("SELECT id, name, type, text FROM mods").fetchall()
    for row in mod_rows:
        title = row[1] or row[2] or row[0]
        rows.append((f"mod:{row[0]}", "mod", title, f"{row[2] or ''} {row[0]}", plain_mod_text(row[3])))

    cur.executemany(
        "INSERT INTO entity_fts (entity_key, kind, title, alt_names, body) VALUES (?,?,?,?,?)",
        rows,
    )
    return len(rows)


def _safe_json(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def build_database(
    paths: Paths,
    *,
    progress: Callable[[str], None] | None = None,
) -> BuildSummary:
    """Build the SQLite data kernel atomically from local RePoE raw files."""
    notify = progress or (lambda _msg: None)
    started = time.perf_counter()
    manifest: Manifest | None = load_manifest(paths)
    if manifest is None:
        raise BuildError(f"Missing manifest at {paths.manifest}. Run `exile-mentor fetch-data` first.")
    missing = [name for name in DEFAULT_FILES if name not in manifest.files]
    if missing:
        raise BuildError(f"Manifest is missing required files: {', '.join(missing)}. Run `exile-mentor fetch-data`.")

    paths.db.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = paths.db.with_suffix(paths.db.suffix + ".tmp")
    tmp_path.unlink(missing_ok=True)

    conn = sqlite3.connect(tmp_path)
    counts: dict[str, int] = {}
    try:
        conn.executescript("PRAGMA journal_mode = OFF; PRAGMA synchronous = OFF;")
        conn.executescript(SCHEMA_SQL)
        cur = conn.cursor()

        notify("ingesting item classes and base items")
        counts["item_classes"] = _insert_item_classes(cur, _load_raw(paths, "item_classes.json"))
        counts["base_items"] = _insert_base_items(cur, _load_raw(paths, "base_items.json"))

        notify("ingesting mods, stats, spawn weights")
        counts.update(_insert_mods(cur, _load_raw(paths, "mods.json")))

        notify("ingesting mod pools per base")
        counts.update(_insert_mod_pools(cur, _load_raw(paths, "mods_by_base.json")))

        notify("ingesting uniques, gems, keywords")
        counts["uniques"] = _insert_uniques(cur, _load_raw(paths, "uniques.json"))
        counts["gems"] = _insert_gems(cur, _load_raw(paths, "skill_gems.json"))
        counts["keywords"] = _insert_keywords(cur, _load_raw(paths, "keywords.json"))

        notify("building unified entity search index")
        counts["entity_fts"] = _insert_entity_fts(cur)

        built_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        meta_rows = [
            ("schema_version", str(SCHEMA_VERSION)),
            ("data_source", manifest.repo),
            ("data_version", manifest.version),
            ("data_fetched_at", manifest.fetched_at),
            ("built_at", built_at),
            ("tool", "exile-mentor"),
        ]
        cur.executemany("INSERT INTO meta (key, value) VALUES (?,?)", meta_rows)
        conn.commit()
    except Exception:
        conn.close()
        tmp_path.unlink(missing_ok=True)
        raise
    conn.close()

    os.replace(tmp_path, paths.db)
    duration = time.perf_counter() - started
    return BuildSummary(
        db_path=paths.db,
        data_version=manifest.version,
        built_at=built_at,
        duration_s=round(duration, 2),
        db_bytes=paths.db.stat().st_size,
        counts=counts,
    )
