from __future__ import annotations

from typer.testing import CliRunner

from exile_mentor import __version__
from exile_mentor.cli import app


def test_version() -> None:
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_info_reports_paths(tmp_path) -> None:
    result = CliRunner().invoke(app, ["info", "--data-dir", str(tmp_path)])
    assert result.exit_code == 0
    assert str(tmp_path) in result.output
    assert "database  : no" in result.output
