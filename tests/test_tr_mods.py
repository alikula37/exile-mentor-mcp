from __future__ import annotations

import pytest

from exile_mentor.knowledge.tr_mods import (
    TR_MODS_PATH,
    TrModRow,
    extract_modsview,
    get_tr_mod_templates,
    load_tr_mod_templates,
    ranges_from_html,
    render_tr_html,
    template_lines_from_html,
    write_tr_mod_templates_tsv,
)


def test_render_and_template_helpers_handle_ndash_br_and_multiple_rolls() -> None:
    html = (
        "Maksimum cana <span class='mod-value'>+(10<span class=\"ndash\">\u2014</span>19)</span>"
    )
    assert render_tr_html(html) == "Maksimum cana +(10-19)"
    assert template_lines_from_html(html) == ["Maksimum cana #"]
    assert ranges_from_html(html) == [(10.0, 19.0)]

    percent = "Ate\u015f Direncine %<span class='mod-value'>(-40<span class=\"ndash\">\u2014</span>40)</span>"
    assert template_lines_from_html(percent) == ["Ate\u015f Direncine %#"]
    assert ranges_from_html(percent) == [(40.0, 40.0)]  # normalised sorted absolute range

    adds = (
        "Adds <span class='mod-value'>(1<span class=\"ndash\">\u2014</span>2)</span> to "
        "<span class='mod-value'>(4<span class=\"ndash\">\u2014</span>6)</span> Physical Damage"
    )
    assert template_lines_from_html(adds) == ["Adds # to # Physical Damage"]
    assert ranges_from_html(adds) == [(1.0, 2.0), (4.0, 6.0)]

    multi = (
        "Mana yenilenme h\u0131z\u0131nda %<span class='mod-value'>(8<span class=\"ndash\">\u2014</span>12)</span> art\u0131\u015f"
        "<br>%<span class='mod-value'>5</span> \u0131\u015f\u0131k yar\u0131\u00e7ap\u0131 art\u0131\u015f\u0131"
    )
    assert template_lines_from_html(multi) == [
        "Mana yenilenme h\u0131z\u0131nda %# art\u0131\u015f",
        "%# \u0131\u015f\u0131k yar\u0131\u00e7ap\u0131 art\u0131\u015f\u0131",
    ]
    assert ranges_from_html(multi) == [(8.0, 12.0), (5.0, 5.0)]
    assert ranges_from_html("no rolls here") == []


def test_extract_modsview_parses_embedded_json() -> None:
    html = (
        "<html><script>$(function(){ new ModsView({\"baseitem\":{\"href\":\"Rings\"},"
        "\"normal\":[{\"Name\":\"X\",\"Level\":\"1\"}],\"corrupted\":[]}); });</script></html>"
    )
    payload = extract_modsview(html)
    assert payload is not None
    assert payload["baseitem"]["href"] == "Rings"
    assert payload["normal"][0]["Name"] == "X"
    assert extract_modsview("<html>no payload</html>") is None


def test_bundled_tr_mod_templates_cover_core_mods() -> None:
    assert TR_MODS_PATH.exists()
    templates = get_tr_mod_templates()
    assert len(templates.templates) > 1600
    assert len(templates.by_mod_id) > 1500

    life = templates.template_for("IncreasedLife1")
    assert life is not None
    assert life.tr_template == "maksimum cana #"
    assert life.tr_display == "Maksimum cana #"
    assert life.tr_name == "Zinde"
    assert life.gen_type == "prefix"
    assert templates.template_for("IncreasedLife1").tr_display.startswith("Maksimum cana")

    strength = templates.template_for("Strength1")
    assert strength is not None and strength.tr_template == "kuvvete #"
    fire = templates.template_for("FireResist6")
    assert fire is not None and fire.tr_template == "ate\u015f direncine %#"
    regen = templates.template_for("LifeRegeneration4")
    assert regen is not None and regen.tr_template == "saniye ba\u015f\u0131na # can yenilenmesi"
    implicit = templates.template_for("RingImplicitItemFoundRarityIncrease1")
    assert implicit is not None
    assert implicit.tr_template == "bulunan e\u015fyalar i\u00e7in %# art\u0131r\u0131lm\u0131\u015f e\u015fya nadirli\u011fi"

    refs = templates.lookup("maksimum cana #")
    assert {ref.mod_id for ref in refs} >= {"IncreasedLife1", "IncreasedLife8"}
    assert "IncreasedLife1" in templates.mod_ids_for_template("maksimum cana #")
    assert templates.lookup("bilinmeyen bir sablon #") == []


def test_tr_mod_templates_write_and_load_roundtrip(tmp_path) -> None:
    rows = [
        TrModRow(
            mod_id="IncreasedLife1",
            line_index=0,
            line_count=1,
            gen_type="prefix",
            required_level=1,
            domain="item",
            tr_name="Zinde",
            tr_template="maksimum cana #",
            tr_display="Maksimum cana #",
            source_page="Rings",
        ),
        TrModRow(
            mod_id="MultiLineMod",
            line_index=0,
            line_count=2,
            gen_type="prefix",
            required_level=8,
            domain="item",
            tr_name="Test",
            tr_template="birinci sat\u0131r #",
            tr_display="Birinci sat\u0131r #",
            source_page="Rings",
        ),
        TrModRow(
            mod_id="MultiLineMod",
            line_index=1,
            line_count=2,
            gen_type="prefix",
            required_level=8,
            domain="item",
            tr_name="Test",
            tr_template="ikinci sat\u0131r #",
            tr_display="\u0130kinci sat\u0131r #",
            source_page="Rings",
        ),
    ]
    out = write_tr_mod_templates_tsv(rows, tmp_path / "mods.tsv")
    loaded = load_tr_mod_templates(out)
    assert len(loaded.templates) == 3
    assert loaded.template_for("MultiLineMod", 1).tr_template == "ikinci sat\u0131r #"
    assert loaded.template_for("MultiLineMod", 0).line_count == 2
    assert load_tr_mod_templates(tmp_path / "missing.tsv").templates == ()


@pytest.mark.parametrize("bad", [None, ""])
def test_template_for_missing_mod_returns_none(bad) -> None:
    assert get_tr_mod_templates().template_for(bad or "DoesNotExist") is None
