from __future__ import annotations

from exile_mentor.knowledge.glossary import (
    expand_query,
    find_concepts,
    fold,
    get_glossary,
    glossary_lookup,
    map_tr_item_class,
)
from exile_mentor.parser.locales import detect_locale


def test_glossary_bundles_terms_and_concepts() -> None:
    glossary = get_glossary()
    assert len(glossary.terms) >= 300
    assert len(glossary.concepts) >= 40
    by_en = {t.en.lower(): t for t in glossary.terms}
    assert by_en["life"].tr == "Can"
    assert by_en["spirit"].tr == "Ruh"
    assert by_en["energy shield"].tr == "Enerji Kalkanı"
    assert by_en["rarity"].tr == "Nadirlik"
    concept_ids = {c.id for c in glossary.concepts}
    assert {"life", "fire_resistance", "spirit", "ailment", "waystone"} <= concept_ids
    spirit = glossary.concept("spirit")
    assert spirit is not None
    assert "Ruh" in spirit.summary_tr and "Spirit" in spirit.summary_en


def test_fold_is_turkish_aware() -> None:
    assert fold("Eşya Sınıfı") == "esya sinifi"
    assert fold("Çeviklik") == "ceviklik"
    assert fold("Zekâ") == "zeka"
    assert fold("YÜZÜKLER") == "yuzukler"
    assert fold("Işık") == "isik"


def test_map_tr_item_class() -> None:
    assert map_tr_item_class("Yüzükler") == "Rings"
    assert map_tr_item_class("yüzük") == "Rings"
    assert map_tr_item_class("Altın Yüzüğü") is None  # not a class label
    assert map_tr_item_class("Bows") == "Bows"
    assert map_tr_item_class("Kemerler") == "Belts"
    assert map_tr_item_class("Gövde Zırhları") == "Body Armours"
    assert map_tr_item_class("Yetenek Taşları") == "Skill Gems"
    assert map_tr_item_class("bilinmeyen sınıf") is None


def test_expand_query_translates_turkish_with_suffix_tolerance() -> None:
    result = expand_query("yüzükte can ve ateş direnci")
    english = [e.lower() for e in result["english_terms"]]
    assert "life" in english
    assert "fire resistance" in english
    assert any(m["source"] == "glossary" for m in result["matches"])

    result2 = expand_query("Altın Yüzüğü")
    assert "Gold Ring" in result2["english_terms"]

    result3 = expand_query("energy shield")
    assert "Energy Shield" in result3["english_terms"]

    assert expand_query("zzzz bilinmeyen kelime")["english_terms"] == []


def test_find_concepts_detects_aliases_and_turkish_forms() -> None:
    ids = [c.id for c in find_concepts("+130 to maximum Life and +34% to Fire Resistance")]
    assert "life" in ids
    assert "fire_resistance" in ids

    ids_tr = [c.id for c in find_concepts("Maksimum cana +130, Ateş Direncine %34")]
    assert "life" in ids_tr
    assert "fire_resistance" in ids_tr

    ids2 = [c.id for c in find_concepts("Has 2 Charm Slots and 23% increased Stun Threshold")]
    assert "charm" in ids2
    assert "stun" in ids2

    # short aliases must not match inside unrelated words
    assert [c.id for c in find_concepts("Cannot be Frozen")] == ["freeze"]

    # specificity: the specific resistance card comes before the broader card
    fire_ids = [c.id for c in find_concepts("+34% to Fire Resistance")]
    assert fire_ids[0] == "fire_resistance"
    assert "resistance" in fire_ids


def test_glossary_lookup_both_directions() -> None:
    en_hits = glossary_lookup("Energy Shield")
    assert any(h["tr"] == "Enerji Kalkanı" for h in en_hits)
    assert any(h["kind"] == "concept" and h["concept_id"] == "energy_shield" for h in en_hits)

    tr_hits = glossary_lookup("Ruh")
    assert any(h["en"] == "Spirit" for h in tr_hits)

    assert glossary_lookup("") == []


def test_detect_locale() -> None:
    assert detect_locale("Eşya Sınıfı: Yüzükler\nNadirlik: Nadir\n") == "tr"
    from pathlib import Path

    fixture = Path(__file__).parent / "fixtures" / "items" / "rare_ring_plain_en.txt"
    assert detect_locale(fixture.read_text(encoding="utf-8")) == "en"
    assert detect_locale("") == "en"
