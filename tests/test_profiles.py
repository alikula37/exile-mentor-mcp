from __future__ import annotations

import pytest

from exile_mentor.profiles import load_profiles, manage_profile, normalize_priorities


def test_normalize_priorities_maps_en_tr_and_unknowns() -> None:
    normalized, unmatched = normalize_priorities(["Can", "ateş direnci", "Fire Resistance", "spirit", "mana_regeneration"])
    assert normalized == ["life", "fire_resistance", "spirit", "mana_regeneration"]
    assert unmatched == ["mana_regeneration"]
    assert normalize_priorities(None) == ([], [])


def test_profile_set_get_list_delete(tmp_path) -> None:
    from exile_mentor.config import resolve_paths

    paths = resolve_paths(tmp_path)
    missing = manage_profile(paths, "get")
    assert missing["found"] is False
    assert "hint" in missing

    created = manage_profile(
        paths,
        "set",
        class_name="Sorceress",
        ascendancy="Stormweaver",
        level=82,
        main_skill="Spark",
        priorities=["Can", "ateş direnci", "lightning damage", "custom thing"],
        tags=["Spell", "Lightning"],
        notes="CI değil, hibrit ES/can",
    )
    profile = created["profile"]
    assert created["found"] is True
    assert profile["profile_id"] == "default"
    assert profile["class_name"] == "Sorceress"
    assert profile["level"] == 82
    assert profile["priorities"] == ["life", "fire_resistance", "lightning_damage", "custom_thing"]
    assert created["unmatched_priorities"] == ["custom thing"]
    assert profile["tags"] == ["spell", "lightning"]
    assert profile["created_at"] and profile["updated_at"]

    # Partial update keeps other fields
    updated = manage_profile(paths, "set", level=85, priorities=["energy shield"])
    assert updated["profile"]["class_name"] == "Sorceress"
    assert updated["profile"]["level"] == 85
    assert updated["profile"]["priorities"] == ["energy_shield"]
    assert updated["profile"]["main_skill"] == "Spark"

    manage_profile(paths, "set", profile_id="boss", class_name="Monk", main_skill="Tempest Flurry")
    fetched = manage_profile(paths, "get", profile_id="boss")
    assert fetched["found"] is True
    assert fetched["profile"]["class_name"] == "Monk"

    listed = manage_profile(paths, "list")
    assert listed["count"] == 2
    assert {p["profile_id"] for p in listed["profiles"]} == {"default", "boss"}

    deleted = manage_profile(paths, "delete", profile_id="boss")
    assert deleted["deleted"] is True
    assert manage_profile(paths, "delete", profile_id="boss")["deleted"] is False
    assert set(load_profiles(paths)) == {"default"}
    assert paths.profiles_path.exists()


def test_profile_validation(tmp_path) -> None:
    from exile_mentor.config import resolve_paths

    paths = resolve_paths(tmp_path)
    with pytest.raises(ValueError, match="action"):
        manage_profile(paths, "explode")
    with pytest.raises(ValueError, match="level"):
        manage_profile(paths, "set", level=0)
    with pytest.raises(ValueError, match="profile_id"):
        manage_profile(paths, "get", profile_id="bad/id")
