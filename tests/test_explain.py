from __future__ import annotations

import pytest

from exile_mentor.explain import explain_item
from exile_mentor.knowledge.corpus import build_knowledge
from exile_mentor.profiles import manage_profile

ITEM_TEXT = (
    "Item Class: Rings\n"
    "Rarity: Rare\n"
    "Test Ring\n"
    "Iron Ring\n"
    "--------\n"
    "Requires: Level 20\n"
    "--------\n"
    "Item Level: 20\n"
    "--------\n"
    "{ Implicit Modifier }\n"
    "2(1-2) to something\n"
    "--------\n"
    "{ Prefix Modifier \"Healthy\" (Tier: 1) }\n"
    "15(10-19) to maximum Life\n"
    "{ Suffix Modifier \"of the Bear\" (Tier: 1) — Attribute }\n"
    "6(5-8) to Strength\n"
    "--------\n"
    "{ Crafted Prefix Modifier \"Mystery\" }\n"
    "99% increased Life\n"
    "--------\n"
    "10% increased Physical Damage (rune)\n"
)


def test_explain_item_turkish_deterministic(synthetic_conn, synthetic_db_paths) -> None:
    result = explain_item(
        synthetic_conn, synthetic_db_paths, ITEM_TEXT, locale="tr", include_evidence=False
    )
    assert result["locale"] == "tr"
    assert result["input_locale"] == "en"
    assert result["item"]["name"] == "Test Ring"
    assert result["item"]["base_name"] == "Iron Ring"
    assert result["item"]["item_level"] == 20
    assert result["base"]["name"] == "Iron Ring"

    lines = result["lines"]
    assert [line["category_label"] for line in lines] == [
        "Örtük (Implicit)",
        "Ön Ek (Prefix)",
        "Son Ek (Suffix)",
        "İşlenmiş Ön Ek (Crafted Prefix)",
        "Run",
    ]

    life = lines[1]
    assert life["match"]["mod_id"] == "IncreasedLife1"
    assert life["tier"]["computed"] == 1
    assert life["tier"]["annotated"] == 1
    assert life["tier"]["agrees"] is True
    assert life["tier"]["label"] == "T1/1 (bu base'deki en iyi tier) · item metniyle uyumlu"
    assert life["rolls"] == [
        {
            "value": 15,
            "min": 10,
            "max": 19,
            "range": "10-19",
            "position": "middle",
            "note": "aralığın ortasında",
        }
    ]
    assert [c["id"] for c in life["concepts"]] == ["life"]
    assert "Can havuzundur" in life["explanation"]
    assert "mods:IncreasedLife1" in life["evidence_refs"]
    assert "glossary:concept:life" in life["evidence_refs"]

    implicit = lines[0]
    assert implicit["rolls"][0]["position"] == "max"
    assert implicit["rolls"][0]["note"] == "aralığın üst sınırında (max roll)"

    strength = lines[2]
    assert strength["tier"]["label"].startswith("T1/1")
    assert any(c["id"] == "strength" for c in strength["concepts"])

    crafted = lines[3]
    assert crafted["match"] is None
    assert crafted["unmatched_reason"] == "no_template_match"
    assert crafted["tier"] is None

    rune = lines[4]
    assert rune["unmatched_reason"] == "rune"
    assert rune["tier"] is None

    assert result["enrichment"]["mods_matched"] == 3
    assert result["enrichment"]["mods_total"] == 5
    assert result["evidence"]["available"] is False
    assert "disabled" in result["evidence"]["hint"]
    assert "**Test Ring (Iron Ring)**" in result["summary_text"]
    assert "Eşleşen mod satırı: 3/5." in result["summary_text"]
    assert "Profil" not in result["summary_text"]
    assert result["profile"] is None
    assert result["profile_missing"] is False
    assert result["notes_tr"]


def test_explain_item_english_locale(synthetic_conn, synthetic_db_paths) -> None:
    result = explain_item(
        synthetic_conn, synthetic_db_paths, ITEM_TEXT, locale="en", include_evidence=False
    )
    assert result["lines"][1]["category_label"] == "Prefix (explicit)"
    assert result["lines"][1]["tier"]["label"].startswith("T1/1 (best tier on this base)")
    assert "Your health pool" in result["lines"][1]["explanation"]
    assert result["lines"][1]["rolls"][0]["position"] == "middle"
    assert "Matched mod lines: 3/5." in result["summary_text"]


def test_explain_item_with_profile_notes(synthetic_conn, synthetic_db_paths) -> None:
    manage_profile(
        synthetic_db_paths,
        "set",
        class_name="Sorceress",
        main_skill="Test Skill",
        priorities=["Can", "ateş direnci"],
        tags=["spell"],
    )
    result = explain_item(
        synthetic_conn,
        synthetic_db_paths,
        ITEM_TEXT,
        locale="tr",
        profile_id="default",
        include_evidence=False,
    )
    profile = result["profile"]
    assert profile["profile_id"] == "default"
    assert profile["priorities"] == ["fire_resistance", "life"]
    assert profile["skill_tags"] == ["spell"]
    # Both the matched "+15 to maximum Life" line and the unmatched crafted
    # "99% increased Life" line mention the prioritized Life concept.
    assert profile["lines_with_priority_hits"] == 2
    assert result["lines"][1]["profile_fit"]["priority_hits"][0]["id"] == "life"
    assert result["lines"][3]["profile_fit"]["priority_hits"][0]["id"] == "life"
    assert "Profil önceliği: Can" in result["summary_text"]

    # Attribute/skill-tag lines do not match unless tags intersect
    assert result["lines"][2]["profile_fit"]["priority_hits"] == []

    missing = explain_item(
        synthetic_conn,
        synthetic_db_paths,
        ITEM_TEXT,
        locale="en",
        profile_id="does-not-exist",
        include_evidence=False,
    )
    assert missing["profile"] is None
    assert missing["profile_missing"] is True


def test_explain_item_attaches_knowledge_evidence(synthetic_conn, synthetic_db_paths) -> None:
    build_knowledge(synthetic_db_paths, embed=False, fetch_wiki=False)
    result = explain_item(
        synthetic_conn, synthetic_db_paths, ITEM_TEXT, locale="tr", evidence_k=3
    )
    evidence = result["evidence"]
    assert evidence["available"] is True
    assert evidence["mode"] == "lexical_only"
    assert evidence["results"]
    assert len(evidence["results"]) <= 3
    assert all(r["chunk_id"] and r["license"] and r["attribution"] for r in evidence["results"])
    assert any(r["source"] == "glossary" for r in evidence["results"])
    assert "Bilgi korpusu kanıtları eklendi." in result["summary_text"]
    assert evidence["concepts"][0] == "Life"
    assert evidence["queries"][0] == "Life"
    assert all("for_concept" in r for r in evidence["results"])


def test_explain_item_validation(synthetic_conn, synthetic_db_paths) -> None:
    with pytest.raises(ValueError, match="locale"):
        explain_item(synthetic_conn, synthetic_db_paths, ITEM_TEXT, locale="de", include_evidence=False)
    with pytest.raises(ValueError, match="evidence_k"):
        explain_item(synthetic_conn, synthetic_db_paths, ITEM_TEXT, evidence_k=0)


def test_explain_turkish_clipboard_item_end_to_end(synthetic_conn, synthetic_db_paths) -> None:
    text = (
        "Eşya Sınıfı: Yüzükler\n"
        "Nadirlik: Nadir\n"
        "Kader Döngüsü\n"
        "Demir Yüzüğü\n"
        "--------\n"
        "Gerektirdiği: Seviye 20\n"
        "--------\n"
        "Eşya Seviyesi: 20\n"
        "--------\n"
        "Maksimum cana +15\n"
        "Kuvvete +6\n"
    )
    result = explain_item(
        synthetic_conn, synthetic_db_paths, text, locale="tr", include_evidence=False
    )
    assert result["input_locale"] == "tr"
    assert result["locale"] == "tr"
    assert result["base"]["name"] == "Iron Ring"
    assert result["base"]["resolved_by"] == "tr_name"
    life, strength = result["lines"]
    assert life["match"]["mod_id"] == "IncreasedLife1"
    assert life["match_details"]["matched_via"] == "tr_template"
    assert life["tier"]["computed"] == 1
    assert life["tier"]["label"] == "T1/1 (bu base'deki en iyi tier)"
    assert [c["id"] for c in life["concepts"]] == ["life"]
    assert "Can havuzundur" in life["explanation"]
    assert strength["match"]["mod_id"] == "Strength1"
    assert "Eşleşen mod satırı: 2/2." in result["summary_text"]
    # Turkish line concept matching still works on the parsed text itself
    assert result["enrichment"]["mods_matched"] == 2
