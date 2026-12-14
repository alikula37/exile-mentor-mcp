"""SQLite schema for the ExileMentor data kernel.

The schema stores *structured facts* derived from RePoE JSON exports. Text for
retrieval (wiki, glossary, patch notes) lives in a separate database built in
Week 2 so that game facts and prose keep different licenses and freshness.
"""

from __future__ import annotations

SCHEMA_VERSION = 2

SCHEMA_SQL = """
CREATE TABLE meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE item_classes (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    category        TEXT,
    category_id     TEXT,
    influence_tags  TEXT
);

CREATE TABLE base_items (
    id               TEXT PRIMARY KEY,
    name             TEXT NOT NULL,
    item_class       TEXT NOT NULL,
    domain           TEXT,
    drop_level       INTEGER,
    release_state    TEXT,
    inventory_width  INTEGER,
    inventory_height INTEGER,
    inherits_from    TEXT,
    tags             TEXT NOT NULL DEFAULT '[]',
    implicits        TEXT NOT NULL DEFAULT '[]',
    properties       TEXT NOT NULL DEFAULT '{}',
    requirements     TEXT
);
CREATE INDEX idx_base_items_name  ON base_items(name COLLATE NOCASE);
CREATE INDEX idx_base_items_class ON base_items(item_class);

CREATE TABLE mods (
    id               TEXT PRIMARY KEY,
    name             TEXT NOT NULL DEFAULT '',
    type             TEXT,
    domain           TEXT,
    generation_type  TEXT,
    required_level   INTEGER,
    text             TEXT NOT NULL DEFAULT '',
    groups           TEXT NOT NULL DEFAULT '[]',
    adds_tags        TEXT NOT NULL DEFAULT '[]',
    implicit_tags    TEXT NOT NULL DEFAULT '[]',
    is_essence_only  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_mods_generation ON mods(generation_type, domain);
CREATE INDEX idx_mods_type       ON mods(type);

CREATE TABLE mod_stats (
    mod_id  TEXT NOT NULL,
    ord     INTEGER NOT NULL,
    stat_id TEXT NOT NULL,
    min     REAL,
    max     REAL,
    PRIMARY KEY (mod_id, ord)
);

CREATE TABLE mod_spawn_weights (
    mod_id TEXT NOT NULL,
    tag    TEXT NOT NULL,
    weight INTEGER NOT NULL,
    PRIMARY KEY (mod_id, tag)
);

CREATE TABLE base_pool_groups (
    base_id          TEXT NOT NULL,
    item_class_group TEXT NOT NULL,
    tag_combo        TEXT NOT NULL,
    PRIMARY KEY (base_id, tag_combo)
);

CREATE TABLE mod_pools (
    base_id          TEXT NOT NULL,
    item_class_group TEXT NOT NULL,
    tag_combo        TEXT NOT NULL,
    generation_type  TEXT NOT NULL,
    mod_group        TEXT NOT NULL,
    mod_id           TEXT NOT NULL,
    req_level        INTEGER NOT NULL,
    PRIMARY KEY (base_id, tag_combo, generation_type, mod_group, mod_id)
);
CREATE INDEX idx_mod_pools_mod ON mod_pools(mod_id);

CREATE TABLE uniques (
    key               TEXT PRIMARY KEY,
    id                TEXT NOT NULL,
    name              TEXT NOT NULL,
    item_class        TEXT NOT NULL,
    inventory_width   INTEGER,
    inventory_height  INTEGER,
    is_alternate_art  INTEGER NOT NULL DEFAULT 0,
    visual_id         TEXT,
    base_version      TEXT,
    renamed_version   TEXT
);
CREATE INDEX idx_uniques_id   ON uniques(id);
CREATE INDEX idx_uniques_name ON uniques(name COLLATE NOCASE);

CREATE TABLE gems (
    id                    TEXT PRIMARY KEY,
    name                  TEXT NOT NULL,
    gem_type              TEXT,
    color                 TEXT,
    crafting_level        INTEGER,
    release_state         TEXT,
    skill_name            TEXT,
    support_name          TEXT,
    support_text          TEXT,
    grants_skills         TEXT NOT NULL DEFAULT '[]',
    recommended_supports  TEXT NOT NULL DEFAULT '[]',
    tags                  TEXT NOT NULL DEFAULT '[]',
    requirement_weights   TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX idx_gems_name ON gems(name COLLATE NOCASE);
CREATE INDEX idx_gems_type ON gems(gem_type);

CREATE TABLE keywords (
    id         TEXT PRIMARY KEY,
    term       TEXT NOT NULL DEFAULT '',
    definition TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_keywords_term ON keywords(term COLLATE NOCASE);

CREATE VIRTUAL TABLE entity_fts USING fts5(
    entity_key UNINDEXED,
    kind UNINDEXED,
    title,
    alt_names,
    body,
    tokenize = 'unicode61 remove_diacritics 2'
);
"""
