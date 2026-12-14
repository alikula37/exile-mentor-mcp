"""Command line entry point for ExileMentor."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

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
    console.print(f"knowledge : {'yes' if paths.kb_db.exists() else 'no'}", soft_wrap=True)
    console.print(f"vectors   : {'yes' if paths.vectors_dir.exists() else 'no'}", soft_wrap=True)
    console.print(f"profiles  : {'yes' if paths.profiles_path.exists() else 'no'}", soft_wrap=True)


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


@app.command("build-knowledge")
def build_knowledge_command(
    data_dir: DataDirOption = None,
    no_embeddings: Annotated[
        bool, typer.Option("--no-embeddings", help="Skip dense embeddings (lexical FTS5 only).")
    ] = False,
    no_wiki: Annotated[
        bool, typer.Option("--no-wiki", help="Skip fetching PoE2 Wiki pages (glossary docs only).")
    ] = False,
    offline: Annotated[
        bool,
        typer.Option(
            "--offline",
            help="Use the bundled PoE2 Wiki snapshot instead of calling the wiki API (container/offline builds).",
        ),
    ] = False,
    model: Annotated[
        str | None,
        typer.Option("--model", help="Embedding model: multilingual-e5-small (default), -base or -large."),
    ] = None,
) -> None:
    """Build the knowledge corpus: PoE2 Wiki pages + glossary -> chunks, FTS5 and vectors."""
    from exile_mentor.knowledge.corpus import build_knowledge

    paths = resolve_paths(data_dir)
    summary = build_knowledge(
        paths,
        progress=lambda msg: console.print(f"  {msg}", soft_wrap=True),
        embed=not no_embeddings,
        model_name=model,
        fetch_wiki=not no_wiki,
        offline=offline,
    )
    console.print(f"knowledge    : {summary.kb_path}", soft_wrap=True)
    console.print(
        f"documents    : {summary.documents} (wiki {summary.wiki_documents}, glossary {summary.glossary_documents})",
        soft_wrap=True,
    )
    console.print(f"chunks       : {summary.chunks}  vectors: {summary.vectors}  mode: {summary.mode}", soft_wrap=True)
    if summary.bosses:
        console.print(f"bosses       : {summary.bosses} structured boss/encounter/act records", soft_wrap=True)
    if summary.embedding_model:
        console.print(f"embedding    : {summary.embedding_model}", soft_wrap=True)
    if summary.embedding_error:
        console.print(f"note         : {summary.embedding_error}", soft_wrap=True)
    console.print(
        f"built in     : {summary.duration_s}s  size: {summary.kb_bytes / (1024 * 1024):.1f} MB",
        soft_wrap=True,
    )


@app.command("refresh")
def refresh_command(
    data_dir: DataDirOption = None,
    check: Annotated[
        bool,
        typer.Option("--check", help="Only check staleness; do not modify local data or bundled files."),
    ] = False,
    offline: Annotated[
        bool,
        typer.Option("--offline", help="Do not call upstream sources (local consistency/rebuild only)."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print the structured report as JSON.")] = False,
    no_bundled_update: Annotated[
        bool,
        typer.Option(
            "--no-bundled-update",
            help="Write refreshed bundled artifacts under <data-dir>/bundle instead of updating the installed package files.",
        ),
    ] = False,
    skip_poedb: Annotated[
        bool,
        typer.Option("--skip-poedb", help="Skip refreshing Turkish names/mod templates from poe2db."),
    ] = False,
    skip_wiki: Annotated[
        bool,
        typer.Option("--skip-wiki", help="Skip refreshing the PoE2 Wiki snapshot and knowledge corpus."),
    ] = False,
    no_embeddings: Annotated[
        bool, typer.Option("--no-embeddings", help="Skip dense embeddings when rebuilding the knowledge corpus.")
    ] = False,
    model: Annotated[
        str | None,
        typer.Option("--model", help="Embedding model: multilingual-e5-small (default), -base or -large."),
    ] = None,
    fail_on_stale: Annotated[
        bool,
        typer.Option("--fail-on-stale", help="With --check, exit with code 1 when any layer is stale."),
    ] = False,
) -> None:
    """Detect stale static layers and refresh them from upstream sources.

    Checks/refreshes the RePoE data kernel, poe2db Turkish names and mod templates,
    the upstream TR glossary, curated concept cards, the PoE2 Wiki page catalog and
    snapshot, the knowledge corpus and structured boss/encounter data. Run
    `refresh --check` after a new league/patch to see what drifted, then `refresh`
    to fetch/rebuild it.
    """
    from exile_mentor.refresh import (
        check_staleness,
        refresh_all,
        save_freshness_cache,
    )

    paths = resolve_paths(data_dir)
    if check:
        report = check_staleness(paths, online=not offline)
        save_freshness_cache(paths, report)
        if as_json:
            typer.echo(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            console.print(
                f"refresh check ({'online' if report['online'] else 'local only'}): overall = {report['overall']}",
                soft_wrap=True,
            )
            table = Table(title="Layer staleness")
            table.add_column("Layer")
            table.add_column("Status")
            table.add_column("Reasons")
            for name, layer in report["layers"].items():
                table.add_row(name, layer["status"], ", ".join(layer["reasons"]) or "-")
            console.print(table)
            if report["stale_layers"]:
                console.print(
                    "stale layers: " + ", ".join(report["stale_layers"]) + "  "
                    "-> run `exile-mentor refresh`",
                    soft_wrap=True,
                )
        if fail_on_stale and report["overall"] == "stale":
            raise typer.Exit(code=1)
        return

    try:
        result = refresh_all(
            paths,
            online=not offline,
            update_bundled=not no_bundled_update,
            skip_poedb=skip_poedb,
            skip_wiki=skip_wiki,
            embed=not no_embeddings,
            model_name=model,
            progress=lambda msg: None if as_json else console.print(f"  {msg}", soft_wrap=True),
        )
    except Exception as exc:  # noqa: BLE001
        if as_json:
            typer.echo(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        else:
            console.print(f"[red]error:[/red] {exc}", soft_wrap=True)
        raise typer.Exit(code=1) from exc
    if as_json:
        typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
        return
    console.print(f"refresh finished at {result['finished_at']}", soft_wrap=True)
    for warning in result.get("warnings") or []:
        console.print(f"  warning: {warning}", soft_wrap=True)
    final = result.get("report") or {}
    console.print(
        f"final check  : overall = {final.get('overall')}  stale layers: {final.get('stale_layers') or []}",
        soft_wrap=True,
    )
    if final.get("stale_layers"):
        raise typer.Exit(code=1)


@app.command("parse-item")
def parse_item_command(
    file: Annotated[str, typer.Argument(help="Clipboard text file, or '-' to read from stdin.")],
    data_dir: DataDirOption = None,
    as_json: Annotated[bool, typer.Option("--json", help="Print the full structured JSON.")] = False,
) -> None:
    """Parse a Path of Exile 2 clipboard item and show matched data-kernel facts."""
    from exile_mentor.data.queries import connect
    from exile_mentor.parser import parse_item_text
    from exile_mentor.parser.enrich import enrich_item

    if file == "-":
        text = sys.stdin.read()
    else:
        text = Path(file).read_text(encoding="utf-8")
    parsed = parse_item_text(text)
    paths = resolve_paths(data_dir)
    doc: dict | None = None
    if paths.db.exists():
        conn = connect(paths)
        try:
            doc = enrich_item(conn, parsed)
        finally:
            conn.close()

    if as_json:
        payload = doc if doc is not None else {**parsed.to_dict(), "base": None, "enrichment": {"available": False}}
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    if doc is None:
        console.print("[yellow]data kernel not built[/yellow] — showing parse-only output (run build-db).", soft_wrap=True)
        console.print(f"{parsed.rarity or '?'} {parsed.name or parsed.base_name or '?'} | ilvl {parsed.item_level}", soft_wrap=True)
        for mod in parsed.mods:
            console.print(f"  [{mod.category}] {mod.text}", soft_wrap=True)
        return

    base = doc["base"]
    header = f"{doc['rarity'] or '?'} · {doc['name'] or doc['base_name'] or '?'}"
    if doc.get("base_name") and doc.get("name") != doc.get("base_name"):
        header += f" ({doc['base_name']})"
    console.print(header, soft_wrap=True)
    if base:
        console.print(
            f"base: {base['name']} [{base['item_class_name'] or base['item_class']}] "
            f"drop level {base['drop_level']} (resolved by {base['resolved_by']})",
            soft_wrap=True,
        )
    else:
        console.print("base: [yellow]not resolved in local data[/yellow]", soft_wrap=True)
    console.print(
        f"item level: {doc['item_level']}  sockets: {doc['sockets']}  flags: {doc['flags']}",
        soft_wrap=True,
    )

    table = Table(title="Mods", show_lines=False)
    table.add_column("Category")
    table.add_column("Text")
    table.add_column("Matched mod")
    table.add_column("Tier")
    table.add_column("Confidence")
    for mod in doc["mods"]:
        match = mod["match"]
        if match:
            tier = f"T{mod['tier_annotated']}" if mod["tier_annotated"] is not None else ""
            if match["tier"] is not None:
                tier += f" (data T{match['tier']}/{match['family_size']})"
            table.add_row(
                mod["category"],
                mod["text"],
                f"{match['mod_id']} ({match['name']})" if match["name"] else match["mod_id"],
                tier.strip(),
                mod["match_details"]["confidence"],
            )
        else:
            table.add_row(mod["category"], mod["text"], "—", "", mod["unmatched_reason"] or "unmatched")
    console.print(table)
    enrichment = doc["enrichment"]
    console.print(
        f"matched {enrichment['mods_matched']}/{enrichment['mods_total']} mod lines; "
        f"annotated tiers agreeing with data: {enrichment['annotated_tiers_agreeing']}/"
        f"{enrichment['annotated_tiers_checked']}",
        soft_wrap=True,
    )


@app.command("explain-item")
def explain_item_command(
    file: Annotated[str, typer.Argument(help="Clipboard text file, or '-' to read from stdin.")],
    locale: Annotated[str, typer.Option("--locale", help="Explanation language: tr (default) or en.")] = "tr",
    profile_id: Annotated[str | None, typer.Option("--profile", help="Optional build profile id.")] = None,
    no_evidence: Annotated[bool, typer.Option("--no-evidence", help="Skip knowledge-corpus evidence.")] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print the full structured JSON.")] = False,
    data_dir: DataDirOption = None,
) -> None:
    """Explain a clipboard item line by line (bilingual, with tiers and evidence)."""
    from exile_mentor.data.queries import DataNotReadyError, connect
    from exile_mentor.explain import explain_item

    text = sys.stdin.read() if file == "-" else Path(file).read_text(encoding="utf-8")
    paths = resolve_paths(data_dir)
    try:
        conn = connect(paths)
    except DataNotReadyError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    try:
        doc = explain_item(
            conn,
            paths,
            text,
            locale=locale,
            profile_id=profile_id,
            include_evidence=not no_evidence,
        )
    except ValueError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    finally:
        conn.close()
    if as_json:
        typer.echo(json.dumps(doc, ensure_ascii=False, indent=2))
        return
    typer.echo(doc["summary_text"])
    evidence = doc.get("evidence") or {}
    if evidence.get("available") and evidence.get("results"):
        typer.echo("")
        typer.echo("Kanıt / Evidence:" if locale.startswith("tr") else "Evidence:")
        for item in evidence["results"]:
            snippet = " ".join((item.get("text") or "").split())[:180]
            typer.echo(
                f"  [{item.get('source')}] {item.get('title')} :: {item.get('section')} "
                f"({item.get('license')}) — {snippet}"
            )


@app.command("fetch-tr-names")
def fetch_tr_names_command(
    data_dir: DataDirOption = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output TSV path (default: <data-dir>/tr_names.tsv)."),
    ] = None,
    refresh: Annotated[
        bool, typer.Option("--refresh", help="Re-download cached poe2db /tr/ pages.")
    ] = False,
) -> None:
    """Harvest Turkish base-item, currency, gem and unique names from poe2db /tr/ pages."""
    from exile_mentor.data.queries import DataNotReadyError, connect
    from exile_mentor.knowledge.tr_names import harvest_tr_names, write_tr_names_tsv

    paths = resolve_paths(data_dir)
    conn = None
    try:
        conn = connect(paths)
    except DataNotReadyError:
        conn = None
    try:
        entries, summary = harvest_tr_names(
            paths,
            refresh=refresh,
            conn=conn,
            progress=lambda msg: console.print(f"  {msg}", soft_wrap=True),
        )
    finally:
        if conn is not None:
            conn.close()
    target = out or (paths.root / "tr_names.tsv")
    write_tr_names_tsv(entries, target)
    console.print(f"rows       : {summary.rows}  {summary.counts}", soft_wrap=True)
    console.print(
        f"pages      : fetched {summary.pages_fetched}, cached {summary.pages_cached}, "
        f"failed {len(summary.pages_failed)} {list(summary.pages_failed)}",
        soft_wrap=True,
    )
    if summary.extra_gem_pages:
        console.print(
            f"gem pages  : {summary.extra_gems_resolved}/{summary.extra_gem_pages} resolved individually "
            f"(failures: {len(summary.gem_failures)} {list(summary.gem_failures)[:5]})",
            soft_wrap=True,
        )
    console.print(f"written    : {target}", soft_wrap=True)


@app.command("fetch-tr-mods")
def fetch_tr_mods_command(
    data_dir: DataDirOption = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output TSV path (default: <data-dir>/tr_mod_templates.tsv)."),
    ] = None,
    refresh: Annotated[
        bool, typer.Option("--refresh", help="Re-download cached poe2db /tr/ class pages.")
    ] = False,
) -> None:
    """Harvest Turkish mod/stat templates from poe2db ModsView payloads and align them to RePoE mod ids."""
    from exile_mentor.data.queries import connect
    from exile_mentor.knowledge.tr_mods import harvest_tr_mod_templates, write_tr_mod_templates_tsv

    paths = resolve_paths(data_dir)
    conn = connect(paths)
    try:
        rows, summary = harvest_tr_mod_templates(
            paths,
            conn,
            refresh=refresh,
            progress=lambda msg: console.print(f"  {msg}", soft_wrap=True),
        )
    finally:
        conn.close()
    target = out or (paths.root / "tr_mod_templates.tsv")
    write_tr_mod_templates_tsv(rows, target)
    console.print(
        f"rows       : {summary.rows} across {summary.mod_ids} RePoE mod ids "
        f"(conflicts: {summary.conflicts})",
        soft_wrap=True,
    )
    console.print(
        f"pages      : {summary.pages} total, fetched {summary.pages_fetched}, cached {summary.pages_cached}, "
        f"failed {len(summary.pages_failed)} {list(summary.pages_failed)}",
        soft_wrap=True,
    )
    for group, values in summary.entry_stats.items():
        console.print(f"  {group:<12} {values}", soft_wrap=True)
    console.print(f"by domain  : {summary.mapped_by_domain_gen}", soft_wrap=True)
    console.print(f"written    : {target}", soft_wrap=True)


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
