"""Local build profiles (class, ascendancy, main skill, priorities, tags).

Profiles are a small, user-editable JSON file in the local data directory. They
let ``explain_item`` and ``compare_items`` add profile-aware notes (keyword /
concept matches, not DPS calculations). Nothing leaves the machine.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

from exile_mentor.config import Paths
from exile_mentor.knowledge.glossary import find_concepts, fold, get_glossary

PROFILE_ACTIONS = ("get", "set", "list", "delete")
MAX_PRIORITIES = 12
MAX_TAGS = 12


@dataclass
class BuildProfile:
    profile_id: str = "default"
    name: str = ""
    class_name: str = ""
    ascendancy: str = ""
    level: int | None = None
    main_skill: str = ""
    priorities: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", fold(value)).strip("_")


def normalize_priorities(values: list[str] | None) -> tuple[list[str], list[str]]:
    """Map free-form priority words (EN or TR) to concept ids where possible.

    Returns ``(normalized, unmatched_raw_values)``. Known concepts become their
    concept id (``"Can"`` -> ``"life"``, ``"ateş direnci"`` -> ``"fire_resistance"``);
    unknown values are slugified and kept so nothing the user typed is lost.
    """
    if not values:
        return [], []
    glossary = get_glossary()
    exact: dict[str, str] = {}
    for concept in glossary.concepts:
        keys = [concept.id, concept.en, concept.tr, *concept.aliases]
        for key in keys:
            exact.setdefault(fold(key).strip(), concept.id)
            exact.setdefault(_slug(key), concept.id)
    normalized: list[str] = []
    unmatched: list[str] = []
    for raw in values:
        text = str(raw).strip()
        if not text:
            continue
        folded = fold(text).strip()
        hit = exact.get(folded) or exact.get(_slug(text))
        if hit is None and "_" not in text:
            matches = find_concepts(text)
            if matches:
                hit = matches[0].id
        if hit is None:
            hit = _slug(text) or "unknown"
            unmatched.append(text)
        if hit not in normalized:
            normalized.append(hit)
    return normalized[:MAX_PRIORITIES], unmatched


def _clean_list(values: list[str] | None, *, limit: int = MAX_TAGS) -> list[str]:
    result: list[str] = []
    for raw in values or []:
        text = str(raw).strip()
        if text and text not in result:
            result.append(text)
    return result[:limit]


def load_profiles(paths: Paths) -> dict[str, dict[str, Any]]:
    if not paths.profiles_path.exists():
        return {}
    try:
        payload = json.loads(paths.profiles_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, dict):
        return {}
    profiles = payload.get("profiles")
    return profiles if isinstance(profiles, dict) else {}


def _save_profiles(paths: Paths, profiles: dict[str, dict[str, Any]]) -> None:
    paths.profiles_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = paths.profiles_path.with_suffix(paths.profiles_path.suffix + ".tmp")
    tmp.write_text(
        json.dumps({"schema_version": 1, "profiles": profiles}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, paths.profiles_path)


def get_profile(paths: Paths, profile_id: str | None = None) -> dict[str, Any] | None:
    pid = (profile_id or "default").strip() or "default"
    return load_profiles(paths).get(pid)


def manage_profile(
    paths: Paths,
    action: str = "get",
    *,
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
    """Get, set (upsert), list or delete local build profiles."""
    act = (action or "get").strip().lower()
    if act not in PROFILE_ACTIONS:
        raise ValueError(f"Unknown action {action!r}. Expected one of: {', '.join(PROFILE_ACTIONS)}.")
    pid = (profile_id or "default").strip() or "default"
    if len(pid) > 40 or not re.fullmatch(r"[A-Za-z0-9 _.-]+", pid):
        raise ValueError("profile_id must be 1-40 characters of letters, digits, space, '_', '.', '-'.")
    profiles = load_profiles(paths)

    if act == "get":
        profile = profiles.get(pid)
        if profile is None:
            return {
                "found": False,
                "action": "get",
                "profile_id": pid,
                "hint": "No such profile yet. Use action='set' with class_name, main_skill, priorities...",
            }
        return {"found": True, "action": "get", "profile": profile}

    if act == "list":
        summaries = [
            {
                "profile_id": key,
                "name": value.get("name", ""),
                "class_name": value.get("class_name", ""),
                "ascendancy": value.get("ascendancy", ""),
                "level": value.get("level"),
                "main_skill": value.get("main_skill", ""),
                "priorities": value.get("priorities", []),
            }
            for key, value in sorted(profiles.items())
        ]
        return {"found": bool(summaries), "action": "list", "count": len(summaries), "profiles": summaries}

    if act == "delete":
        existed = pid in profiles
        if existed:
            profiles.pop(pid)
            _save_profiles(paths, profiles)
        return {"found": existed, "action": "delete", "profile_id": pid, "deleted": existed}

    # action == "set": upsert
    if level is not None and not (1 <= int(level) <= 100):
        raise ValueError("level must be between 1 and 100.")
    existing = profiles.get(pid)
    now = _now()
    if existing is None:
        profile = BuildProfile(profile_id=pid, created_at=now, updated_at=now)
    else:
        profile = BuildProfile(**{**BuildProfile().to_dict(), **existing})
    unmatched: list[str] = []
    if name is not None:
        profile.name = name.strip()[:80]
    if class_name is not None:
        profile.class_name = class_name.strip()[:40]
    if ascendancy is not None:
        profile.ascendancy = ascendancy.strip()[:40]
    if level is not None:
        profile.level = int(level)
    if main_skill is not None:
        profile.main_skill = main_skill.strip()[:60]
    if priorities is not None:
        profile.priorities, unmatched = normalize_priorities(priorities)
    if tags is not None:
        profile.tags = [_slug(t) for t in _clean_list(tags) if _slug(t)]
    if notes is not None:
        profile.notes = notes.strip()[:500]
    profile.updated_at = now
    profiles[pid] = profile.to_dict()
    _save_profiles(paths, profiles)
    result: dict[str, Any] = {"found": True, "action": "set", "profile": profiles[pid]}
    if unmatched:
        result["unmatched_priorities"] = unmatched
    return result
