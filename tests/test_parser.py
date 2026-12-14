from __future__ import annotations

from pathlib import Path

import pytest

from exile_mentor.parser import parse_item_text

FIXTURES = Path(__file__).parent / "fixtures" / "items"


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_rare_bow_plain_format() -> None:
    item = parse_item_text(_load("rare_bow_plain_en.txt"))
    assert item.item_class == "Bows"
    assert item.rarity == "Rare"
    assert item.name == "Brood Fletch"
    assert item.base_name == "Expert Composite Bow"
    assert item.content_kind == "equipment"
    assert item.item_level == 76
    assert item.sockets == ["S", "S"]
    assert item.properties_misc == []

    props = {p.key: p for p in item.properties}
    assert props["Quality"].value == "+14%"
    assert props["Quality"].flags == ["augmented"]
    assert props["Physical Damage"].numbers == [177, 289]
    assert props["Cold Damage"].numbers == [39, 75]
    assert props["Critical Hit Chance"].numbers == [5]
    assert props["Attacks per Second"].numbers == [1.2]

    reqs = {r.name: r for r in item.requirements}
    assert reqs["Level"].value == 72
    assert reqs["Dex"].value == 125
    assert reqs["Dex"].augmented is True

    rune = item.mods[0]
    assert rune.category == "rune"
    assert rune.text == "40% increased Physical Damage"
    assert rune.template == "#% increased physical damage"
    explicit = item.mods[1:]
    assert [m.category for m in explicit] == ["explicit"] * 6
    assert explicit[0].text == "73% increased Physical Damage"
    assert explicit[1].template == "adds # to # physical damage"
    assert explicit[5].text == "Leeches 4.02% of Physical Damage as Mana"
    assert explicit[5].template == "leeches #% of physical damage as mana"
    assert all(m.annotated is False for m in item.mods)


def test_rare_belt_annotated_format() -> None:
    item = parse_item_text(_load("rare_belt_annotated_en.txt"))
    assert item.name == "Gloom Lash"
    assert item.base_name == "Utility Belt"
    assert item.item_level == 81
    assert item.note == "~b/o 2 divine"
    assert [(r.name, r.value) for r in item.requirements] == [("Level", 59)]

    assert len(item.mods) == 8
    first = item.mods[0]
    assert (first.category, first.generation_type, first.annotated) == ("implicit", None, True)
    assert first.tags == []

    charm = item.mods[1]
    assert charm.category == "implicit"
    assert charm.tags == ["Charm"]
    assert charm.text == "Has 1 Charm Slot"
    assert [(r.value, r.min, r.max) for r in charm.rolls] == [(1, 1, 3)]
    assert charm.template == "has # charm slot"

    desecrated = item.mods[2]
    assert desecrated.category == "desecrated"
    assert desecrated.generation_type == "prefix"
    assert desecrated.affix == "Kurgal's"
    assert desecrated.tier == 1
    assert desecrated.tags == ["Mana", "Armour"]
    assert desecrated.text == "Gain 9% of Maximum Mana as Armour"

    thorns = item.mods[3]
    assert (thorns.affix, thorns.tier, thorns.generation_type) == ("Jagged", 1, "prefix")
    assert thorns.tags == ["Damage", "Physical"]
    assert [(r.value, r.min, r.max) for r in thorns.rolls] == [(136, 101, 151), (154, 152, 220)]
    assert thorns.text == "136 to 154 Physical Thorns damage"
    assert thorns.template == "# to # physical thorns damage"

    crafted = item.mods[4]
    assert crafted.category == "crafted"
    assert crafted.generation_type == "prefix"
    assert crafted.affix == "Verisium"
    assert crafted.tier is None
    assert crafted.notes == ["Unscalable Value"]
    assert crafted.rolls[0].value == 22

    suffix = item.mods[5]
    assert suffix.category == "explicit"
    assert suffix.generation_type == "suffix"
    assert suffix.affix == "of the Maelstrom"
    assert suffix.tier == 3
    assert suffix.tags == ["Elemental", "Lightning", "Resistance"]
    assert suffix.notes == ["22% Increased"]
    assert suffix.text == "+33% to Lightning Resistance"
    assert suffix.template == "#% to lightning resistance"


def test_unique_belt_flags_prose_and_mod_categories() -> None:
    item = parse_item_text(_load("unique_belt_annotated_en.txt"))
    assert item.rarity == "Unique"
    assert item.name == "Headhunter"
    assert item.base_name == "Heavy Belt"
    assert item.flags == ["corrupted"]
    assert item.note == "~b/o 119 divine"
    assert len(item.prose_sections) == 1
    assert "Lavianga, Advisor to Kaom" in item.prose_sections[0]

    cats = [m.category for m in item.mods]
    assert cats == ["enchant", "implicit", "implicit", "unique", "unique", "unique", "unique"]
    unique_life = item.mods[5]
    assert unique_life.text == "+60 to maximum Life"
    assert unique_life.rolls[0].min == 40 and unique_life.rolls[0].max == 60
    assert unique_life.tags == ["Life"]
    assert item.mods[6].text.startswith("When you kill a Rare monster")


def test_body_armour_tier_prefixed_requirements_and_rune() -> None:
    item = parse_item_text(_load("rare_body_armour_annotated_en.txt"))
    assert item.name == "Pain Guardian"
    assert item.base_name == "Sacramental Robe"
    assert item.item_level == 79
    assert item.sockets == ["S", "S"]
    props = {p.key: p for p in item.properties}
    assert props["Energy Shield"].numbers == [600]
    assert props["Runic Ward"].numbers == [30]
    assert props["Quality"].flags == ["augmented"]

    reqs = {r.name: r for r in item.requirements}
    assert reqs["Level"].value == 75
    assert reqs["Int"].value == 84
    assert reqs["Int"].augmented is True

    assert [m.category for m in item.mods[:2]] == ["rune", "rune"]
    assert item.mods[0].text == "+25 to maximum Runic Ward"
    desecrated = [m for m in item.mods if m.category == "desecrated"]
    assert len(desecrated) == 2
    assert {m.text for m in desecrated} == {"42% increased Energy Shield", "+46 to maximum Life"}
    assert all(m.affix == "Pope's" and m.tier == 1 for m in desecrated)
    crafted = [m for m in item.mods if m.category == "crafted"]
    assert crafted[0].generation_type == "suffix"
    assert crafted[0].rolls[0].min == 40 and crafted[0].rolls[0].max == 50


def test_magic_staff_plain_has_single_name_line() -> None:
    item = parse_item_text(_load("magic_staff_plain_en.txt"))
    assert item.rarity == "Magic"
    assert item.name == "Chalybeous Ashen Staff of the Augur"
    assert item.base_name == item.name
    assert item.item_level == 60
    assert [(r.name, r.value, r.unmet) for r in item.requirements] == [
        ("Level", 58, False),
        ("Int", 133, True),
    ]
    assert [m.text for m in item.mods] == ["+148 to maximum Mana", "+20 to Intelligence"]


def test_gem_item_keeps_descriptions_as_prose() -> None:
    item = parse_item_text(_load("gem_herald_of_ice_en.txt"))
    assert item.content_kind == "gem"
    assert item.rarity == "Gem"
    assert item.name == "Herald of Ice"
    assert item.sockets == ["G", "G", "G", "G"]
    assert item.mods == []
    assert item.properties_misc == ["Buff, Attack, Persistent, AoE, Cold, Herald, Payoff"]
    props = {p.key: p for p in item.properties}
    assert props["Level"].numbers == [18]
    assert props["Quality"].numbers == [20]
    assert props["Reservation"].value == "30 Spirit"
    assert [(r.name, r.value) for r in item.requirements][:3] == [
        ("Level", 78),
        ("Dex", 97),
        ("Int", 97),
    ]
    assert item.requirements[3].name == "Other"
    assert item.requirements[3].text == "Any Martial Weapon"
    assert any("Explosion radius" in section for section in item.prose_sections)
    assert item.prose_sections[-1] == "Skills can be managed in the Skills Panel."


def test_jewel_plain_with_instruction_prose() -> None:
    item = parse_item_text(_load("rare_jewel_plain_en.txt"))
    assert item.name == "Soul Bliss"
    assert item.base_name == "Emerald"
    assert item.item_level == 26
    assert [m.text for m in item.mods] == [
        "3% increased Attack Speed",
        "Damage Penetrates 5% Lightning Resistance",
        "7% increased Magnitude of Ailments you inflict",
        "14% increased Pin Buildup",
    ]
    assert item.prose_sections == [
        "Place into an allocated Jewel Socket on the Passive Skill Tree. Right click to remove from the Socket."
    ]


def test_currency_item_has_no_mods() -> None:
    text = (
        "Item Class: Uncut Spirit Gems\n"
        "Rarity: Currency\n"
        "Uncut Spirit Gem (Level 16)\n"
        "--------\n"
        "Creates a Persistent Buff Skill Gem or Level an existing gem to Level 16\n"
        "--------\n"
        "Right Click to engrave a Persistent Buff Skill Gem.\n"
    )
    item = parse_item_text(text)
    assert item.content_kind == "currency"
    assert item.name == "Uncut Spirit Gem (Level 16)"
    assert item.mods == []
    assert len(item.prose_sections) == 2


def test_crlf_and_empty_input_are_tolerated() -> None:
    item = parse_item_text("")
    assert item.item_class is None and item.mods == [] and item.name is None

    crlf = _load("magic_staff_plain_en.txt").replace("\n", "\r\n")
    assert parse_item_text(crlf).mods[0].text == "+148 to maximum Mana"


def test_unknown_annotation_label_is_kept_not_dropped() -> None:
    text = (
        "Item Class: Rings\n"
        "Rarity: Rare\n"
        "Test Ring\n"
        "Iron Ring\n"
        "--------\n"
        "Item Level: 80\n"
        "--------\n"
        "{ Weird Modifier \"Foo\" (Tier: 2) — Tag }\n"
        "+10 to maximum Life\n"
    )
    item = parse_item_text(text)
    mod = item.mods[0]
    assert mod.category == "weird_modifier"
    assert mod.affix == "Foo"
    assert mod.tier == 2
    assert mod.tags == ["Tag"]


@pytest.mark.parametrize("text", ["", "\n\n", "just some random text"])
def test_garbage_input_does_not_raise(text: str) -> None:
    item = parse_item_text(text)
    assert item.raw_text == text


def test_turkish_clipboard_structure_and_locale_detection() -> None:
    item = parse_item_text(_load("rare_ring_plain_tr.txt"), locale="auto")
    assert item.locale == "tr"
    assert item.item_class == "Rings"
    assert item.rarity == "Rare"
    assert item.name == "Kader Döngüsü"
    assert item.base_name == "Altın Yüzüğü"
    assert item.content_kind == "equipment"
    assert item.item_level == 80
    assert [(r.name, r.value, r.text) for r in item.requirements] == [("Level", 65, "Seviye 65")]
    assert [m.text for m in item.mods] == [
        "Bulunan eşyalar için %12 artırılmış eşya nadirliği",
        "Maksimum cana +130",
        "Maksimum manaya +150",
        "Ateş Direncine %34",
        "Soğuk Direncine %33",
        "Kuvvete +17",
    ]
    assert all(m.category == "explicit" for m in item.mods)


def test_turkish_annotated_and_flags() -> None:
    text = (
        "Eşya Sınıfı: Kemerler\n"
        "Nadirlik: Eşsiz\n"
        "Avcı\n"
        "Ağır Kemer\n"
        "--------\n"
        "Gerektirdiği: Seviye 50\n"
        "--------\n"
        "Eşya Seviyesi: 82\n"
        "--------\n"
        "Kalite: +20% (artırılmış)\n"
        "--------\n"
        "{ Ön Ek Değiştiricisi \"Sağlam\" (Tier: 2) — Yaşam }\n"
        "+40(35-45) azami Can\n"
        "--------\n"
        "Bozulmuş\n"
        "--------\n"
        "Not: ~fiyat 2 divine\n"
    )
    item = parse_item_text(text, locale="tr")
    assert item.rarity == "Unique"
    assert item.item_class == "Belts"
    assert item.name == "Avcı"
    assert item.base_name == "Ağır Kemer"
    assert item.item_level == 82
    assert item.flags == ["corrupted"]
    assert item.note == "~fiyat 2 divine"
    props = {p.key: p for p in item.properties}
    assert props["Quality"].value == "+20%"
    mod = item.mods[0]
    assert mod.category == "explicit"
    assert mod.generation_type == "prefix"
    assert mod.affix == "Sağlam"
    assert mod.tier == 2
    assert mod.tags == ["Yaşam"]
    assert mod.rolls[0].value == 40 and mod.rolls[0].min == 35 and mod.rolls[0].max == 45


def test_unsupported_locale_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported locale"):
        parse_item_text("x", locale="de")
