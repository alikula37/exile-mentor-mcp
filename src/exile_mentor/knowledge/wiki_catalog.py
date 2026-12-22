"""PoE2 Wiki page catalog: core mechanics pages + boss/encounter discovery.

The wiki corpus is not a fixed list frozen forever. Mechanics pages are curated,
while boss/act/encounter pages are discovered from MediaWiki categories so a new
league's bosses show up on the next refresh without editing code.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from exile_mentor import __version__

USER_AGENT = f"exile-mentor-mcp/{__version__} (+https://github.com/alikula37/exile-mentor-mcp)"
WIKI_API_URL = "https://www.poe2wiki.net/api.php"


def wiki_api_get(
    http: httpx.Client,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    tries: int = 5,
    base_delay: float = 3.0,
) -> httpx.Response:
    """GET JSON from the MediaWiki API with backoff for rate limits / transient errors."""
    response: httpx.Response | None = None
    for attempt in range(tries):
        response = http.get(url, params=params)
        body = (response.text or "").lstrip()
        if response.status_code == 200 and body.startswith(("{", "[")):
            return response
        retryable = response.status_code in (429, 500, 502, 503, 504) or (
            response.status_code == 200 and not body.startswith(("{", "["))
        )
        if retryable and attempt < tries - 1:
            retry_after = response.headers.get("retry-after")
            delay = base_delay * (2**attempt)
            if retry_after:
                try:
                    delay = max(delay, float(retry_after))
                except ValueError:
                    pass
            time.sleep(min(delay, 30.0))
            continue
        break
    assert response is not None
    response.raise_for_status()
    return response

#: Curated mechanics + patch-notes pages (matched to the RePoE 1.0.0.5.3 era).
CORE_WIKI_PAGES: tuple[str, ...] = (
    "Path of Exile 2",
    "Damage",
    "Life",
    "Mana",
    "Energy Shield",
    "Spirit",
    "Armour",
    "Evasion",
    "Deflection",
    "Runic Ward",
    "Resistance",
    "Defences",
    "Critical hit",
    "Ailment",
    "Ignite",
    "Freeze",
    "Shock",
    "Poison",
    "Bleeding",
    "Stun",
    "Block",
    "Item",
    "Equipment",
    "Modifier",
    "Crafting",
    "Currency item",
    "Rarity",
    "Quality",
    "Flask",
    "Charm",
    "Waystone",
    "Atlas",
    "Endgame",
    "Ascendancy class",
    "Gem",
    "Passive Skill Tree",
    "Attack",
    "Spell",
    "Minion",
    "Totem",
    "Projectile",
    "Damage conversion",
    "Leech",
    "Recoup",
    "Reservation",
    "Thorns",
    "Distance",
    "Companion",
    "Shapeshift",
    "Trading",
    "Augment",
    "Rune",
    "Soul core",
    "Vendor",
    "Accuracy",
    "Gold",
    "Weapon",
    "Ring",
    "Amulet",
    "Belt",
    "Focus",
    "Jewel",
    "Attribute",
    "Strength",
    "Dexterity",
    "Intelligence",
    "Version 1.0.0",
    "Conquerors of Wraeclast",
)

#: Boss/act/arena/encounter pages not reachable through the discovery categories.
BOSS_ENCOUNTER_SEED_PAGES: tuple[str, ...] = (
    "Act 1",
    "Act 2",
    "Act 3",
    "Act 4",
    "Act 5",
    "Act 6",
    "Act boss",
    "Pinnacle encounter",
    "Trial of the Sekhemas",
    "The Trial of Chaos",
    "Ascension trials",
    "Inscribed Ultimatum",
    "Relic",
    "The Burning Monolith",
    "Twisted Domain",
    "Crux of Nothingness",
    "Atziri's Temple",
    "The Genesis Tree",
    "Simulacrum",
    "Map boss",
)

#: Entity types for the seed pages above (unknown seeds default to "encounter").
SEED_PAGE_TYPES: dict[str, str] = {
    "Act 1": "act",
    "Act 2": "act",
    "Act 3": "act",
    "Act 4": "act",
    "Act 5": "act",
    "Act 6": "act",
    "Act boss": "overview",
    "Pinnacle encounter": "overview",
    "Map boss": "overview",
    "Trial of the Sekhemas": "trial",
    "The Trial of Chaos": "trial",
    "Ascension trials": "overview",
    "Inscribed Ultimatum": "encounter",
    "Relic": "encounter",
    "The Burning Monolith": "encounter",
    "Twisted Domain": "encounter",
    "Crux of Nothingness": "encounter",
    "Atziri's Temple": "encounter",
    "The Genesis Tree": "encounter",
    "Simulacrum": "encounter",
}

#: MediaWiki categories mapped to entity types for discovery. Order matters:
#: pages in multiple categories get the first matching entity type.
BOSS_ENCOUNTER_CATEGORIES: dict[str, str] = {
    "Category:Pinnacle bosses": "pinnacle_boss",
    "Category:Trial unique monsters": "trial_boss",
    "Category:Act 1 unique monsters": "act_boss",
    "Category:Act 2 unique monsters": "act_boss",
    "Category:Act 3 unique monsters": "act_boss",
    "Category:Act 4 unique monsters": "act_boss",
    "Category:Act 5 unique monsters": "act_boss",
    "Category:Act 6 unique monsters": "act_boss",
    "Category:Encounter unique monsters": "encounter_boss",
    "Category:Encounters": "encounter",
}


def catalog_titles() -> tuple[str, ...]:
    """Titles that are expected to exist in the wiki snapshot (seed/curated list)."""
    return tuple(dict.fromkeys((*CORE_WIKI_PAGES, *BOSS_ENCOUNTER_SEED_PAGES)))


def discover_boss_encounter_pages(
    client: httpx.Client | None = None, *, request_delay: float = 0.0
) -> dict[str, Any]:
    """Discover boss/encounter pages from configured MediaWiki categories."""
    own = client is None
    http = client or httpx.Client(
        timeout=httpx.Timeout(60.0, connect=30.0),
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )
    by_category: dict[str, list[str]] = {}
    page_types: dict[str, str] = {
        title: SEED_PAGE_TYPES.get(title, "encounter") for title in BOSS_ENCOUNTER_SEED_PAGES
    }
    try:
        for category, entity_type in BOSS_ENCOUNTER_CATEGORIES.items():
            if request_delay > 0:
                time.sleep(request_delay)
            titles: list[str] = []
            params: dict[str, Any] = {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": category,
                "cmnamespace": "0",
                "cmlimit": "500",
                "format": "json",
                "formatversion": "2",
            }
            while True:
                response = wiki_api_get(http, WIKI_API_URL, params=params)
                payload = response.json()
                members = (payload.get("query") or {}).get("categorymembers") or []
                for member in members:
                    title = str(member.get("title") or "")
                    if title and title not in titles:
                        titles.append(title)
                        page_types.setdefault(title, entity_type)
                cont = payload.get("continue") or {}
                if "cmcontinue" not in cont:
                    break
                params = {**params, "cmcontinue": cont["cmcontinue"]}
            by_category[category] = titles
        discovered = list(dict.fromkeys((*BOSS_ENCOUNTER_SEED_PAGES, *page_types.keys())))
        return {
            "categories": BOSS_ENCOUNTER_CATEGORIES,
            "by_category": by_category,
            "page_types": page_types,
            "boss_pages": discovered,
        }
    finally:
        if own:
            http.close()


def probe_wiki_catalog(
    client: httpx.Client | None = None, *, request_delay: float = 0.0
) -> dict[str, Any]:
    return discover_boss_encounter_pages(client=client, request_delay=request_delay)


def probe_wiki_latest_version(client: httpx.Client | None = None) -> dict[str, Any]:
    """Latest game version from the wiki's Cargo ``versions`` table."""
    own = client is None
    http = client or httpx.Client(
        timeout=httpx.Timeout(60.0, connect=30.0),
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )
    try:
        response = wiki_api_get(
            http,
            WIKI_API_URL,
            params={
                "action": "cargoquery",
                "tables": "versions",
                "fields": "version,release_date",
                "order_by": "release_date DESC",
                "limit": "1",
                "format": "json",
            },
        )
        payload = response.json()
        rows = payload.get("cargoquery") or []
        if not rows:
            raise ValueError("Cargo versions query returned no rows")
        row = rows[0].get("title") or {}
        version = str(row.get("version") or "").strip()
        if not version:
            raise ValueError("Cargo versions row has no version field")
        return {
            "version": version,
            "release_date": row.get("release_date"),
            "page_title": f"Version {version}",
            "source": "poe2wiki Cargo versions table",
        }
    finally:
        if own:
            http.close()
