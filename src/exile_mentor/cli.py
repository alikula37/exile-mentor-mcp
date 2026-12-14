"""Command line entry point for ExileMentor."""

from __future__ import annotations

from typing import Annotated

import typer
from rich.console import Console

from exile_mentor import __version__
from exile_mentor.config import resolve_paths

app = typer.Typer(
    name="exile-mentor",
    help="ExileMentor: evidence-first, bilingual Path of Exile 2 mentor (CLI + MCP server).",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()

DataDirOption = Annotated[
    str | None,
    typer.Option("--data-dir", envvar="EXILE_MENTOR_DATA_DIR", help="Data directory override."),
]


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"exile-mentor {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version_callback, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """ExileMentor command group."""


@app.command("info")
def info(data_dir: DataDirOption = None) -> None:
    """Show resolved data paths and whether local data exists."""
    paths = resolve_paths(data_dir)
    console.print(f"version   : {__version__}", soft_wrap=True)
    console.print(f"data dir  : {paths.root}", soft_wrap=True)
    console.print(f"raw repoe : {'yes' if paths.raw_repoe.exists() else 'no'}", soft_wrap=True)
    console.print(f"database  : {'yes' if paths.db.exists() else 'no'}", soft_wrap=True)
