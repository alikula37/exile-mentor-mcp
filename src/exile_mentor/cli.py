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


@app.command("fetch-data")
def fetch_data(
    data_dir: DataDirOption = None,
    force: Annotated[bool, typer.Option("--force", help="Re-download files even if cached.")] = False,
) -> None:
    """Download RePoE game data files and write a verifiable manifest."""
    from exile_mentor.data.fetch import fetch_repoe

    paths = resolve_paths(data_dir)
    result = fetch_repoe(paths, force=force, progress=lambda msg: console.print(f"  {msg}", soft_wrap=True))
    manifest = result.manifest
    console.print(f"RePoE export : {manifest.version}", soft_wrap=True)
    console.print(f"fetched at   : {manifest.fetched_at}", soft_wrap=True)
    console.print(f"downloaded   : {len(result.downloaded)}  reused: {len(result.reused)}", soft_wrap=True)
    console.print(f"manifest     : {result.manifest_path}", soft_wrap=True)


@app.command("build-db")
def build_db(data_dir: DataDirOption = None) -> None:
    """Build the local SQLite data kernel from fetched RePoE files."""
    from exile_mentor.data.build import BuildError, build_database

    paths = resolve_paths(data_dir)
    try:
        summary = build_database(
            paths, progress=lambda msg: console.print(f"  {msg}", soft_wrap=True)
        )
    except BuildError as exc:
        console.print(f"[red]error:[/red] {exc}", soft_wrap=True)
        raise typer.Exit(code=1) from exc
    console.print(f"database     : {summary.db_path}", soft_wrap=True)
    console.print(f"data version : {summary.data_version}", soft_wrap=True)
    console.print(
        f"built in     : {summary.duration_s}s  size: {summary.db_bytes / (1024 * 1024):.1f} MB",
        soft_wrap=True,
    )
    for table, count in summary.counts.items():
        console.print(f"  {table:<18} {count:>8}", soft_wrap=True)


@app.command("mcp")
def mcp_command(
    data_dir: DataDirOption = None,
    transport: Annotated[
        str,
        typer.Option("--transport", help="Transport: stdio (default) or streamable-http."),
    ] = "stdio",
    host: Annotated[str, typer.Option("--host", help="Bind host for streamable-http.")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", help="Bind port for streamable-http.")] = 8765,
) -> None:
    """Run the ExileMentor MCP server (stdio by default)."""
    from exile_mentor.mcp_server import create_server

    if transport not in ("stdio", "streamable-http"):
        console.print("[red]error:[/red] --transport must be 'stdio' or 'streamable-http'.", soft_wrap=True)
        raise typer.Exit(code=2)
    paths = resolve_paths(data_dir)
    if transport == "streamable-http":
        console.print(f"ExileMentor MCP (streamable-http) on http://{host}:{port}/mcp", soft_wrap=True)
    server = create_server(paths)
    if transport == "stdio":
        server.run("stdio")
    else:
        server.run("streamable-http", host=host, port=port)
