from __future__ import annotations

import json
from pathlib import Path

from exile_mentor.knowledge.bosses import (
    boss_guide,
    clean_wiki_value,
    extract_boss_records,
    lookup_boss,
    parse_damage_types,
    parse_monster_box,
    parse_resistances,
    parse_wikitables,
)
from exile_mentor.knowledge.corpus import build_knowledge
from exile_mentor.knowledge.retrieval import connect_kb, get_knowledge_status

COUNT_GEONOR_WIKITEXT = """{{MonsterBox
| name = Count Geonor
| rarity = Unique
| image = Count Geonor.png
| level = 15<br>75+ (Endgame)
| location = [[The Iron Manor]]<br>[[Western Enigma Chamber]]<br>[[The Iron Citadel]]
| resistance = {{res|cold}}30% (Campaign)<br>{{res|cold|strong}}75% (Citadel)
| weakness = 
| damage = Physical, Cold
| modifier = {{c|mod|100% increased Freeze Buildup}} (Citadel)
| quest = {{ql|The Mad Wolf of Ogham}}
}}

'''Count Geonor''' is a unique [[monster]] located in [[Ogham Manor]]. He is the [[Act boss|final boss]] of [[Act 1]].

==Encounter==
Entering the arena, guards attack. Once defeated, the fight begins.

===Phase 1A===
{| class="wikitable"
! Skill !! Description !! Cues !! Blockable
|-
| Slash Combo
| Geonor makes various combinations of slashing and thrusting strikes while advancing.
| {{n/a}}
| {{yes}}
|-
| Freezing Thrust
| Geonor gathers energy in his sword before unleashing a projectile that deals cold damage.
| Red flash
| {{no}}
|}

===Phase 2===
* '''Wolf Form''' - Geonor transforms and charges across the arena.

==Strategy==
* Bring cold resistance and a source of freeze avoidance.
* Stay close during the freezing thrust wind-up.

==Drops==
* [[The Eternal Flame]]
"""

JAMANRA_WIKITEXT = """{{MonsterBox
| name = Jamanra, the Abomination
| rarity = Unique
| level = 31<br>79+ (Endgame)
| location = [[The Dreadnought]]
| resistance = {{res|fire}}30%<br>{{res|light}}30%<br>{{res|phys}}30%
| weakness = {{res|cold|weak}}-30%
| damage = Lightning, Physical
| quest = 
}}
'''Jamanra, the Abomination''' is a unique monster located in [[The Dreadnought]]. He is the [[Act boss|final boss]] of [[Act 2]] and is re-encountered in the endgame at [[The Copper Citadel]].
==Encounter==
Jamanra attacks with lightning spears and raises sandstorms across the arena during the second phase of the fight.
"""

XESHT_WIKITEXT = """{{MonsterBox
| name = Xesht, We That Are One
| rarity = Unique
| level = 79 (quest)<br>82
| location = [[Twisted Domain]]
| resistance = Fire, Cold, Lightning
| damage = Physical, Chaos
| modifier = {{moncat|demon}}[[Demon]]
| metadata_id = Metadata/Monsters/Breach/BreachOverseerBoss/ItThatReturned
}}
'''Xesht, We That Are One''' is the [[pinnacle boss]] of the [[Breach]] [[map mechanic]].

==Skills==
* "{{c|quest|Faith belies truth.}}" - '''Hand Beam''' - Channels a ball of energy tracking the player slowly.
* "{{c|quest|Run.}}" - '''Clap Cleave''' - Dives into the ground and slices in either direction.
"""

ACT1_WIKITEXT = """'''Act One''' is [[Path of Exile 2]]'s first storyline [[act]], taking place in the region of [[Ogham]]. The player character escapes execution and makes their way through Ogham to confront [[Count Geonor]].
==Progression==
The player travels through the Riverbank, Clearfell, the Grelwood and the Grim Tangle before reaching Ogham Manor.
"""

BREACH_WIKITEXT = """'''Breach''' is an [[encounter]] mechanic. It opens a breach into the Twisted Domain, where players fight waves of monsters from the Breach and eventually a powerful boss.
==Mechanics==
* Breaches spawn monsters in waves and eventually open a path to a pinnacle boss encounter.
"""

ENCOUNTER_NEST_WIKITEXT = """{{MonsterBox
| name = The Trialmaster
| rarity = Unique
| level = 80
| location = [[Trial of Chaos]]
| resistance = Fire, Cold, Lightning
| weakness = 
| damage = Physical, Chaos
}}
'''The Trialmaster''' is the boss of the [[Trial of Chaos]]. He is a pinnacle boss fought after completing the trials and offers powerful rewards.
"""


def _page(title: str, raw: str, *, pageid: int, revid: int, categories: list[str]) -> dict:
    return {
        "pageid": pageid,
        "title": title,
        "revid": revid,
        "timestamp": "2026-12-14T00:00:00Z",
        "raw": raw,
        "categories": categories,
    }


def _synthetic_pages() -> list[dict]:
    return [
        _page(
            "Count Geonor",
            COUNT_GEONOR_WIKITEXT,
            pageid=101,
            revid=1001,
            categories=["Category:Act 1 unique monsters", "Category:Unique monsters"],
        ),
        _page(
            "Jamanra, the Abomination",
            JAMANRA_WIKITEXT,
            pageid=102,
            revid=1002,
            categories=["Category:Act 2 unique monsters", "Category:Unique monsters"],
        ),
        _page(
            "Xesht, We That Are One",
            XESHT_WIKITEXT,
            pageid=103,
            revid=1003,
            categories=[
                "Category:Pinnacle bosses",
                "Category:Encounter unique monsters",
                "Category:Breach",
            ],
        ),
        _page("Act 1", ACT1_WIKITEXT, pageid=104, revid=1004, categories=["Category:Act 1"]),
        _page("Breach", BREACH_WIKITEXT, pageid=105, revid=1005, categories=["Category:Encounters"]),
        _page(
            "The Trialmaster",
            ENCOUNTER_NEST_WIKITEXT,
            pageid=106,
            revid=1006,
            categories=["Category:Trial unique monsters", "Category:Pinnacle bosses"],
        ),
    ]


def test_clean_wiki_value_handles_templates_links_and_html() -> None:
    raw = "{{c|mod|100% increased Freeze Buildup}} (Citadel)<br>[[The Iron Citadel|Citadel]] {{il|Ancient Crisis Fragment}}"
    assert clean_wiki_value(raw) == "100% increased Freeze Buildup (Citadel)\nCitadel Ancient Crisis Fragment"
    assert clean_wiki_value("{{moncat|demon}}[[Demon]]") == "DemonDemon"
    assert clean_wiki_value("{{res|cold|strong}}") == "Cold (strong)"
    assert clean_wiki_value("{{about|the boss|other uses}}text") == "text"


def test_parse_monster_box_and_resistances() -> None:
    fields = parse_monster_box(COUNT_GEONOR_WIKITEXT)
    assert fields["name"] == "Count Geonor"
    assert parse_damage_types(fields["damage"]) == ["physical", "cold"]
    res = parse_resistances(fields["resistance"], fields["weakness"])
    assert res == [
        {
            "damage_type": "cold",
            "value": "30%",
            "kind": "resistance",
            "strength": "normal",
            "context": "Campaign",
        },
        {
            "damage_type": "cold",
            "value": "75%",
            "kind": "resistance",
            "strength": "strong",
            "context": "Citadel",
        },
    ]
    jamanra = parse_monster_box(JAMANRA_WIKITEXT)
    res_j = parse_resistances(jamanra["resistance"], jamanra["weakness"])
    assert {entry["damage_type"] for entry in res_j} == {"fire", "lightning", "physical", "cold"}
    weak = [entry for entry in res_j if entry["kind"] == "weakness"]
    assert weak == [
        {
            "damage_type": "cold",
            "value": "-30%",
            "kind": "weakness",
            "strength": "weak",
            "context": None,
        }
    ]
    xesht = parse_monster_box(XESHT_WIKITEXT)
    res_x = parse_resistances(xesht["resistance"], xesht.get("weakness", ""))
    assert [(e["damage_type"], e["value"]) for e in res_x] == [
        ("fire", None),
        ("cold", None),
        ("lightning", None),
    ]


def test_parse_wikitables_extracts_headers_and_rows() -> None:
    body = COUNT_GEONOR_WIKITEXT.split("===Phase 1A===")[1].split("===Phase 2===")[0]
    tables = parse_wikitables(body)
    assert len(tables) == 1
    table = tables[0]
    assert table["headers"] == ["Skill", "Description", "Cues", "Blockable"]
    assert table["rows"][0][0] == "Slash Combo"
    assert table["rows"][1][0] == "Freezing Thrust"
    assert table["rows"][1][2] == "Red flash"


def test_extract_boss_records_fields_types_and_citations() -> None:
    pages = _synthetic_pages()
    records = extract_boss_records(
        pages,
        catalog={
            "boss_pages": ["Count Geonor", "Xesht, We That Are One"],
            "page_types": {"Xesht, We That Are One": "pinnacle_boss"},
        },
    )
    by_id = {record["id"]: record for record in records}
    assert set(by_id) == {
        "count_geonor",
        "jamanra_the_abomination",
        "xesht_we_that_are_one",
        "act_1",
        "breach",
        "the_trialmaster",
    }
    geonor = by_id["count_geonor"]
    assert geonor["entity_type"] == "act_boss"
    assert geonor["act"] == "Act 1"
    assert geonor["region"] == "Ogham"
    assert geonor["is_final_act_boss"] is True
    assert geonor["locations"] == ["The Iron Manor", "Western Enigma Chamber", "The Iron Citadel"]
    assert geonor["damage_types"] == ["physical", "cold"]
    assert len(geonor["resistances"]) == 2
    assert [a["name"] for a in geonor["abilities"]] == [
        "Slash Combo",
        "Freezing Thrust",
        "Wolf Form",
    ]
    assert geonor["phases"] == ["Phase 1A", "Phase 2"]
    assert "Bring cold resistance" in geonor["recommended_preparation"][0]
    assert geonor["drops"] == ["The Eternal Flame"]
    assert geonor["source"]["url"].endswith("/Count_Geonor")
    assert geonor["source"]["revision_id"] == "1001"
    assert geonor["source"]["license"] == "CC BY-NC-SA 3.0"
    assert "Count Geonor" in geonor["summary"]

    xesht = by_id["xesht_we_that_are_one"]
    assert xesht["entity_type"] == "pinnacle_boss"
    assert xesht["encounter"] == "Breach"
    assert xesht["damage_types"] == ["physical", "chaos"]
    assert xesht["enemy_types"] == ["Demon"]
    assert [a["name"] for a in xesht["abilities"]] == ["Hand Beam", "Clap Cleave"]

    assert by_id["act_1"]["entity_type"] == "act"
    assert by_id["act_1"]["region"] == "Ogham"
    assert by_id["breach"]["entity_type"] == "encounter"
    assert by_id["the_trialmaster"]["entity_type"] == "pinnacle_boss"  # page_types/catalog priority
    assert "abilities" in xesht["extraction"]["missing_structured_fields"] or xesht["abilities"]


def test_version_history_caveats_and_tips_tables_are_extracted() -> None:
    raw = """{{MonsterBox
| name = Test Pinnacle
| rarity = Unique
| level = 82
| location = [[Test Arena]]
| resistance = {{res|fire|strong}}75%
| weakness =
| damage = Physical, Fire
}}
'''Test Pinnacle''' is the [[pinnacle boss]] of the [[Test Encounter]] mechanic.

==Skills==
* '''Big Slam''' - Slams the arena.

==Version history==
{{Version history table row|0.5.5|
* Test Pinnacle no longer has all elemental resistances; it now has fire resistance and cold vulnerability.}}
{{Version history table row|0.5.4|
* Reduced the damage of Big Slam.}}
"""
    pages = [
        _page(
            "Test Pinnacle",
            raw,
            pageid=901,
            revid=9901,
            categories=["Category:Pinnacle bosses", "Category:Encounter unique monsters"],
        )
    ]
    records = extract_boss_records(pages, catalog={"page_types": {"Test Pinnacle": "pinnacle_boss"}})
    record = records[0]
    assert record["encounter"] == "Test Encounter"
    notes = record["extraction"]["version_history_notes"]
    assert [note["version"] for note in notes] == ["0.5.5", "0.5.4"]
    assert "fire resistance" in notes[0]["note"]
    assert record["extraction"]["resistance_field_may_be_stale"] is True

    trial_raw = """'''Test Trial''' is an [[Ascension Trial]] in [[Act 2]] with several floors and bosses that players must defeat to earn their ascendancy points.
==Bosses==
{| class="wikitable"
! Boss name !! Floor name !! Useful tips
|-
| [[Boss One]] || First Floor || * Dodge the opening slam and stay behind the boss.
|-
| [[Boss Two]] || Final Floor || * Kill both bosses evenly so neither heals to full.
|}
"""
    trial_pages = [_page("Test Trial", trial_raw, pageid=902, revid=9902, categories=[])]
    trial_records = extract_boss_records(
        trial_pages, catalog={"page_types": {"Test Trial": "trial"}, "boss_pages": ["Test Trial"]}
    )
    prep = trial_records[0]["recommended_preparation"]
    assert len(prep) == 2
    assert prep[0].startswith("Boss One:") and "Dodge" in prep[0]
    assert "Boss Two:" in prep[1]


def _write_snapshot(path: Path) -> Path:
    snapshot = {
        "schema": 2,
        "captured_at": "2026-12-14T00:00:00Z",
        "pages": _synthetic_pages(),
        "missing_pages": [],
        "catalog": {
            "boss_pages": [
                "Count Geonor",
                "Jamanra, the Abomination",
                "Xesht, We That Are One",
                "The Trialmaster",
            ],
            "page_types": {"The Trialmaster": "pinnacle_boss"},
        },
    }
    path.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
    return path


def test_build_knowledge_offline_populates_boss_tables_and_lookup(synthetic_db_paths, tmp_path) -> None:
    snapshot = _write_snapshot(tmp_path / "snapshot.json")
    summary = build_knowledge(
        synthetic_db_paths, embed=False, offline=True, snapshot_path=snapshot
    )
    assert summary.mode == "lexical_only"
    assert summary.wiki_documents == 6
    assert summary.bosses == 6
    status = get_knowledge_status(synthetic_db_paths)
    assert status["bosses"]["count"] == 6
    assert status["bosses"]["by_type"]["act_boss"] == 2
    assert status["bosses"]["by_type"]["pinnacle_boss"] == 2
    assert status["wiki_source"] == "bundled_snapshot"

    conn = connect_kb(synthetic_db_paths)
    try:
        found = lookup_boss(conn, "Count Geonor")
        assert found["found"] is True
        assert found["kind"] == "boss"
        assert found["entry"]["damage_types"] == ["physical", "cold"]
        assert found["entry"]["abilities"][0]["name"] == "Slash Combo"
        assert found["source"]["revision_id"] == "1001"
        assert found["source"]["license"] == "CC BY-NC-SA 3.0"

        case_insensitive = lookup_boss(conn, "  count geonor  ")
        assert case_insensitive["found"] is True
        # Leading "the" tolerance: "Arbiter..."-style titles work both ways.
        trial = lookup_boss(conn, "Trialmaster")
        assert trial["found"] is True
        assert trial["entry"]["name"] == "The Trialmaster"
        miss = lookup_boss(conn, "Totally Unknown Boss")
        assert miss["found"] is False
        partial = lookup_boss(conn, "Geonor")
        assert partial["found"] is True or partial["candidates"]

        guide = boss_guide(conn, synthetic_db_paths, "Count Geonor", locale="tr", evidence_k=5)
        assert guide["found"] is True
        assert guide["locale"] == "tr"
        assert guide["boss"]["name"] == "Count Geonor"
        assert guide["evidence"]["mode"] == "lexical_only"
        assert guide["evidence"]["results"]
        boss_passages = [
            r for r in guide["evidence"]["results"] if r.get("retrieval") == "boss_document"
        ]
        assert boss_passages and all(r["title"] == "Count Geonor" for r in boss_passages)
        assert any(
            "Freezing Thrust" in r["text"] or "cold resistance" in r["text"]
            for r in boss_passages
        )
        assert guide["evidence"]["results"][0]["source"] == "poe2wiki"
        assert "Count Geonor" in guide["summary_text"]
        assert "(akt bossu)" in guide["summary_text"]
        assert "akt: 1. Perde" in guide["summary_text"]
        assert "hasar türleri: fiziksel, soğuk" in guide["summary_text"]
        assert "direnç/zayıflık: soğuk 30% [Campaign]; soğuk 75% (güçlü) [Citadel]" in guide["summary_text"]
        assert "kanıt:" in guide["summary_text"]
        assert any("kaynak dilinde" in n for n in guide["evidence"]["notes"])
        assert guide["evidence"]["source_language"] == "en"

        guide_en = boss_guide(conn, synthetic_db_paths, "Xesht, We That Are One", locale="en", evidence_k=2)
        assert guide_en["found"] is True
        assert "damage types: physical, chaos" in guide_en["summary_text"]
        assert guide_en["boss"]["encounter"] == "Breach"
        assert guide_en["coverage"]["fields"]["damage_types"] is True
        assert guide_en["coverage"]["missing"]
        assert guide_en["derived_advice"]
        assert all(item["kind"] == "derived_heuristic" for item in guide_en["derived_advice"])
        assert any("damage" in item["text"].lower() for item in guide_en["derived_advice"])
        assert guide_en["preparation"]["status"] in ("wiki_stated", "derived_only")
        assert guide_en["preparation"]["derived"] == guide_en["derived_advice"]
        assert isinstance(guide_en["preparation"]["wiki_stated"], list)

        missing = boss_guide(conn, synthetic_db_paths, "Totally Unknown Boss", locale="en", evidence_k=2)
        assert missing["found"] is False
        assert "do not invent" in missing["hint"].lower() or "No structured boss" in missing["hint"]
    finally:
        conn.close()
