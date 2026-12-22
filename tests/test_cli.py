from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from exile_mentor import __version__
from exile_mentor.cli import app

FIXTURES = Path(__file__).parent / "fixtures" / "items"


def test_version() -> None:
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_info_reports_paths(tmp_path) -> None:
    result = CliRunner().invoke(app, ["info", "--data-dir", str(tmp_path)])
    assert result.exit_code == 0
    assert str(tmp_path) in result.output
    assert "database  : no" in result.output


def test_refresh_check_offline_json_and_fail_on_stale(synthetic_db_paths) -> None:
    # The CLI checks the bundled package data; the synthetic DB version (9.9.9) differs from
    # the real package manifest, so layers are reported stale.
    result = CliRunner().invoke(
        app,
        [
            "refresh",
            "--check",
            "--offline",
            "--json",
            "--data-dir",
            str(synthetic_db_paths.root),
        ],
    )
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["online"] is False
    assert set(report["layers"]) >= {
        "repoe_kernel",
        "tr_entity_names",
        "tr_mod_templates",
        "glossary",
        "concept_cards",
        "wiki_catalog",
        "wiki_snapshot",
        "knowledge_corpus",
        "boss_data",
    }
    assert report["overall"] in ("fresh", "stale", "unknown")

    strict = CliRunner().invoke(
        app,
        [
            "refresh",
            "--check",
            "--offline",
            "--json",
            "--fail-on-stale",
            "--data-dir",
            str(synthetic_db_paths.root),
        ],
    )
    strict_report = json.loads(strict.stdout)
    if strict_report["stale_layers"]:
        assert strict.exit_code == 1
    else:
        assert strict.exit_code == 0


def test_parse_item_json_with_synthetic_kernel(synthetic_db_paths, tmp_path) -> None:
    item_file = tmp_path / "ring.txt"
    item_file.write_text(
        "Item Class: Rings\nRarity: Rare\nTest Ring\nIron Ring\n--------\n"
        "Item Level: 20\n--------\n15 to maximum Life\n",
        encoding="utf-8",
    )
    result = CliRunner().invoke(
        app,
        ["parse-item", str(item_file), "--json", "--data-dir", str(synthetic_db_paths.root)],
    )
    assert result.exit_code == 0, result.output
    doc = json.loads(result.stdout)
    assert doc["base"]["name"] == "Iron Ring"
    assert doc["mods"][0]["match"]["mod_id"] == "IncreasedLife1"
    assert doc["enrichment"]["mods_matched"] == 1


def test_parse_item_human_output_mentions_matches(synthetic_db_paths) -> None:
    result = CliRunner().invoke(
        app,
        [
            "parse-item",
            str(FIXTURES / "rare_ring_plain_en.txt"),
            "--data-dir",
            str(synthetic_db_paths.root),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Doom Loop" in result.output
    assert "Gold Ring" in result.output or "not resolved" in result.output


def test_parse_item_without_kernel_shows_parse_only(tmp_path) -> None:
    result = CliRunner().invoke(
        app,
        ["parse-item", str(FIXTURES / "rare_ring_plain_en.txt"), "--data-dir", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    assert "parse-only" in result.output
    assert "+130 to maximum Life" in result.output


def test_explain_item_cli_json_and_human(synthetic_db_paths) -> None:
    item_file = synthetic_db_paths.root / "ring.txt"
    item_file.write_text(
        "Item Class: Rings\nRarity: Rare\nTest Ring\nIron Ring\n--------\n"
        "Item Level: 20\n--------\n15 to maximum Life\n",
        encoding="utf-8",
    )
    json_result = CliRunner().invoke(
        app,
        [
            "explain-item",
            str(item_file),
            "--json",
            "--locale",
            "tr",
            "--no-evidence",
            "--data-dir",
            str(synthetic_db_paths.root),
        ],
    )
    assert json_result.exit_code == 0, json_result.output
    doc = json.loads(json_result.stdout)
    assert doc["locale"] == "tr"
    assert doc["base"]["name"] == "Iron Ring"
    assert "Can havuzundur" in doc["lines"][0]["explanation"]

    human = CliRunner().invoke(
        app,
        ["explain-item", str(item_file), "--no-evidence", "--data-dir", str(synthetic_db_paths.root)],
    )
    assert human.exit_code == 0, human.output
    assert "Test Ring (Iron Ring)" in human.output
    assert "Açık Değiştirici (Explicit)" in human.output

    bad = CliRunner().invoke(
        app,
        ["explain-item", str(item_file), "--locale", "de", "--data-dir", str(synthetic_db_paths.root)],
    )
    assert bad.exit_code == 1
    assert "Unsupported explain locale" in bad.output


def test_parse_item_json_without_kernel_marks_unavailable(tmp_path) -> None:
    result = CliRunner().invoke(
        app,
        ["parse-item", str(FIXTURES / "rare_ring_plain_en.txt"), "--json", "--data-dir", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    doc = json.loads(result.stdout)
    assert doc["base"] is None
    assert doc["enrichment"] == {"available": False}


def test_setup_with_embeddings_error_exits_nonzero(monkeypatch, tmp_path) -> None:
    import exile_mentor.install as install

    def fail(*_args, **_kwargs):
        raise RuntimeError("Dense RAG icin eksik bagimliliklar: lancedb. Kurun: pip install 'exile-mentor-mcp[rag]'")

    monkeypatch.setattr(install, "setup_data", fail)
    result = CliRunner().invoke(
        app,
        ["setup", "--with-embeddings", "--data-dir", str(tmp_path)],
    )
    assert result.exit_code == 1
    assert "exile-mentor-mcp[rag]" in result.output


def test_setup_reports_knowledge_rebuild_and_forwards_flags(monkeypatch, tmp_path) -> None:
    import exile_mentor.install as install

    captured: dict = {}

    def fake_setup(paths, **kwargs):
        captured["paths"] = paths
        captured.update(kwargs)
        return {
            "source": "knowledge_rebuild",
            "data_dir": str(paths.root),
            "ready": True,
            "knowledge": {
                "documents": 271,
                "chunks": 1923,
                "bosses": {"count": 138},
                "mode": "hybrid",
            },
        }

    monkeypatch.setattr(install, "setup_data", fake_setup)
    result = CliRunner().invoke(
        app,
        [
            "setup",
            "--with-embeddings",
            "--model",
            "multilingual-e5-base",
            "--data-dir",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    assert captured["no_embeddings"] is False
    assert captured["model_name"] == "multilingual-e5-base"
    assert "knowledge korpusu embeddinglerle" in result.output
    assert "271" in result.output and "1923" in result.output and "138" in result.output
    assert "mode hybrid" in result.output
