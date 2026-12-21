from __future__ import annotations

from exile_mentor.knowledge.glossary import (
    GENERIC_BRIDGE_TERMS,
    canonical_query_bridge,
    fold,
    match_concept_cards,
)
from exile_mentor.knowledge.retrieval import (
    BRIDGE_WEIGHT,
    ORIGINAL_WEIGHT,
    _rrf_merge_lists,
    build_bridge_fts_query,
)


def _terms(query: str) -> list[str]:
    return canonical_query_bridge(query)["bridge_terms"]


def test_bridge_maps_turkish_natural_questions_to_english_mechanics() -> None:
    freeze_terms = _terms("bossun tek atan buz saldırısından nasıl kurtulurum")
    assert "Freeze" in freeze_terms
    assert "Cold Damage" in freeze_terms
    assert "Cold Resistance" in freeze_terms
    # Generic filler words must not spend bridge slots.
    assert "Attack" not in freeze_terms
    assert "Boss" not in freeze_terms
    assert "Mechanic" not in freeze_terms

    assert "Armour" in _terms("zırh kırılması mekaniği nasıl çalışır")

    fire_terms = _terms("ateşe karşı nasıl korunurum")
    assert "Fire Resistance" in fire_terms
    assert "Fire Damage" in fire_terms
    assert "Damage" not in fire_terms
    assert "Resistance" not in fire_terms

    stun_terms = _terms("sersemlemekten nasıl kurtulurum")
    assert "Stun" in stun_terms
    assert "Stun Threshold" in stun_terms

    assert "Freeze" in _terms("donmadan nasıl korunurum")
    # A direct damage-type lookup stays focused on that mechanic instead of
    # pulling in the whole damage family.
    lightning_terms = _terms("yıldırım hasarı nasıl artar")
    assert lightning_terms == ["Lightning Damage"]


def test_bridge_scans_keywords_and_descriptions_with_fold_tolerance() -> None:
    stun = [match for match in match_concept_cards("sersemlemekten nasıl kurtulurum")]
    assert stun and stun[0].concept.id == "stun"
    assert stun[0].field == "alias"

    # "emen" only appears in the Energy Shield description, not in its aliases.
    matches = match_concept_cards("hasarı can'dan önce emen kalkan")
    energy = next((match for match in matches if match.concept.id == "energy_shield"), None)
    assert energy is not None
    assert energy.field == "summary"

    # Keyword ids (e.g. StunThreshold -> Stun Threshold) are extracted from cards.
    assert "Stun Threshold" in _terms("sersemlemekten nasıl kurtulurum")
    # Turkish suffix/case folding still finds the canonical card.
    assert "Armour" in _terms("ZIRHLARIN hasarı nasıl azaltır")


def test_bridge_noise_control_drops_generic_terms_and_caps_output() -> None:
    bridge = canonical_query_bridge(
        "buz hasarı beceri eşya direnç mekanik patron rehber aşama zayıflık"
    )
    terms = bridge["bridge_terms"]
    assert 0 < len(terms) <= 8
    assert len({fold(term) for term in terms}) == len(terms)
    assert "Freeze" in terms
    for generic in ("Damage", "Skill", "Item", "Boss", "Guide", "Phase", "Weakness"):
        assert generic not in terms
    assert all(fold(term) not in GENERIC_BRIDGE_TERMS for term in terms)

    # A generic-only query falls back to at most one term instead of a noisy list.
    fallback = canonical_query_bridge("spell")
    assert len(fallback["bridge_terms"]) <= 1

    # Empty / unknown queries stay empty and never invent terms.
    assert canonical_query_bridge("")["bridge_terms"] == []
    assert canonical_query_bridge("zzzz bilinmeyen kelime")["bridge_terms"] == []

    # Pure English queries already match the English corpus directly and must
    # not be expanded through the Turkish->English bridge.
    for english_query in (
        "How does Energy Shield recharge work?",
        "Why does a heavy blow get past my armor?",
        "cannot be frozen",
        "chaos damage bypasses energy shield",
    ):
        bridge = canonical_query_bridge(english_query)
        assert bridge["bridge_terms"] == []
        assert bridge["concepts"] == []

    # Diacritic-free Turkish input is still recognised as Turkish.
    for turkish_query in ("buz hasari", "buyu", "zirh kirilmasi", "sersemleme nasil gecer"):
        assert canonical_query_bridge(turkish_query)["bridge_terms"]


def test_bridge_fts_query_keeps_phrases_and_drops_generic_tokens() -> None:
    match, terms = build_bridge_fts_query(["Freeze", "Cold Damage", "Cold Resistance"])
    assert '"Freeze"' in match
    assert '"Cold Damage"' in match
    assert '"Cold Resistance"' in match
    # "damage" and "resistance" are generic; "Cold" is a useful specific token.
    assert '"damage"' not in match.lower()
    assert '"resistance"' not in match.lower()
    assert '"Cold"' in match
    assert "damage" not in [term.lower() for term in terms]
    assert "resistance" not in [term.lower() for term in terms]
    assert build_bridge_fts_query([]) == ("", [])


def test_weighted_rrf_merge_prefers_original_but_lifts_bridge_matches() -> None:
    original = [
        {"chunk_id": "a", "bm25_score": -5.0},
        {"chunk_id": "b", "bm25_score": -4.0},
    ]
    bridge = [
        {"chunk_id": "c", "bm25_score": -6.0},
        {"chunk_id": "b", "bm25_score": -3.0},
    ]
    merged = _rrf_merge_lists(
        original, bridge, primary_weight=1.0, secondary_weight=0.8, k=60, top_k=3
    )
    # "b" appears in both lists (and the bridge lifts it to the top); "a" keeps
    # higher weight than bridge-only "c".
    assert [row["chunk_id"] for row in merged] == ["b", "a", "c"]
    assert merged[0]["dual_ranks"] == {"primary": 2, "secondary": 2}
    assert merged[1]["dual_ranks"] == {"primary": 1}
    assert merged[2]["dual_ranks"] == {"secondary": 1}
    # No bridge list: the original ranking is returned unchanged.
    assert [row["chunk_id"] for row in _rrf_merge_lists(original, [], top_k=3)] == ["a", "b"]


def test_bridge_weight_calibration_and_confident_top_guard() -> None:
    assert 0.35 <= BRIDGE_WEIGHT <= 0.40
    assert ORIGINAL_WEIGHT > BRIDGE_WEIGHT

    # When the original query has a confident exact-title top hit, a bridge
    # overlap may not displace it.
    primary = [
        {"chunk_id": "top", "title_match_bonus": -4.0, "bm25_score": -12.0, "text": "T"},
        {"chunk_id": "weak", "title_match_bonus": 0.0, "bm25_score": -5.0, "text": "W"},
    ]
    bridge = [
        {"chunk_id": "weak", "bm25_score": -20.0, "text": "W"},
        {"chunk_id": "other", "bm25_score": -10.0, "text": "O"},
    ]
    merged = _rrf_merge_lists(primary, bridge, k=60, top_k=3)
    assert merged[0]["chunk_id"] == "top"
    assert {row["chunk_id"] for row in merged} == {"top", "weak", "other"}
