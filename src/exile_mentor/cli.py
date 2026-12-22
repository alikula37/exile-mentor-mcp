"""Command line entry point for ExileMentor."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.markup import escape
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


@app.command("setup")
def setup_command(
    data_dir: DataDirOption = None,
    force: Annotated[bool, typer.Option("--force", help="Reinstall data even if DB/KB already exist.")] = False,
    build_only: Annotated[
        bool,
        typer.Option("--build-only", help="Skip the GitHub data-pack download and build from source."),
    ] = False,
    with_embeddings: Annotated[
        bool,
        typer.Option("--with-embeddings", help="Build the optional dense RAG vectors (requires the [rag] extra)."),
    ] = False,
    model: Annotated[
        str | None,
        typer.Option("--model", help="Embedding model when --with-embeddings is used."),
    ] = None,
) -> None:
    """One-command data setup for first-time users."""
    from exile_mentor.install import setup_data

    paths = resolve_paths(data_dir)
    try:
        result = setup_data(
            paths,
            download=not build_only,
            force=force,
            no_embeddings=not with_embeddings,
            model_name=model,
            progress=lambda msg: console.print(f"  {msg}", soft_wrap=True),
        )
    except RuntimeError as exc:
        console.print(f"[red]hata[/red] · {escape(str(exc))}", soft_wrap=True)
        raise typer.Exit(code=1) from None
    console.print("")
    data_dir_text = escape(str(result.get("data_dir")))
    console.print(f"[green]hazır[/green] · veri dizini: {data_dir_text}", soft_wrap=True)
    if result.get("source") == "data_pack":
        console.print(
            f"kaynak      : veri paketi {escape(str(result.get('asset')))} (sha256 doğrulandı)",
            soft_wrap=True,
        )
    elif result.get("source") == "knowledge_rebuild":
        console.print(
            "kaynak      : mevcut oyun verisi + knowledge korpusu embeddinglerle yeniden kuruldu",
            soft_wrap=True,
        )
    elif result.get("source") == "existing":
        console.print("kaynak      : mevcut veri (değiştirilmedi)", soft_wrap=True)
    update = result.get("update")
    if update:
        detail = f"yeni veri paketi mevcut: {update.get('latest')} (kurulu: {update.get('installed')})"
        hint = f"güncellemek için: {update.get('hint')}"
        console.print(f"[yellow]uyarı[/yellow]       : {escape(detail)} — {escape(hint)}", soft_wrap=True)
    kb = result.get("knowledge") or {}
    if kb:
        bosses = kb.get("bosses")
        if isinstance(bosses, dict):
            bosses = bosses.get("count", 0)
        console.print(
            f"bilgi       : {kb.get('documents')} doküman · {kb.get('chunks')} chunk · "
            f"{bosses} boss · mode {kb.get('mode')}",
            soft_wrap=True,
        )
    console.print("")
    console.print("Sonraki adım:", soft_wrap=True)
    console.print("  exile-mentor doctor", soft_wrap=True)
    console.print("  exile-mentor ui          # tarayıcıda yerel arayüz", soft_wrap=True)
    console.print("  exile-mentor mcp-config  # MCP istemcisi için JSON", soft_wrap=True)


@app.command("doctor")
def doctor_command(
    data_dir: DataDirOption = None,
    as_json: Annotated[bool, typer.Option("--json", help="Print checks as JSON.")] = False,
) -> None:
    """Check Python, data directories, DB/KB, optional RAG deps and freshness."""
    from exile_mentor.doctor import run_doctor

    paths = resolve_paths(data_dir)
    report = run_doctor(paths)
    if as_json:
        typer.echo(json.dumps(report, ensure_ascii=False, indent=2))
        raise typer.Exit(code=0 if report["ok"] else 1)
    table = Table(title="ExileMentor doctor")
    table.add_column("Kontrol")
    table.add_column("Durum")
    table.add_column("Detay")
    for item in report["checks"]:
        style = {"ok": "green", "warn": "yellow", "error": "red"}.get(item["status"], "dim")
        table.add_row(item["name"], f"[{style}]{item['status']}[/{style}]", item["detail"])
    console.print(table)
    if report.get("hints"):
        console.print("Öneriler:", soft_wrap=True)
        for hint in report["hints"]:
            console.print(f"  - {hint}", soft_wrap=True)
    if not report["ok"]:
        raise typer.Exit(code=1)


@app.command("eval")
def eval_command(
    data_dir: DataDirOption = None,
    gold_dir: Annotated[
        str | None,
        typer.Option("--gold-dir", help="Gold dataset directory (default: evals/gold or bundled data)."),
    ] = None,
    suite: Annotated[
        str | None,
        typer.Option("--suite", help="Comma-separated suites: items,bosses,retrieval,abstention."),
    ] = None,
    retrieval_file: Annotated[
        Path | None,
        typer.Option(
            "--retrieval-file",
            help="Optional alternate retrieval JSONL (e.g. evals/dev/retrieval_open_ended_dev.jsonl).",
        ),
    ] = None,
    out_json: Annotated[
        Path | None, typer.Option("--out-json", help="Write the full JSON report to this path.")
    ] = None,
    out_markdown: Annotated[
        Path | None, typer.Option("--out-markdown", help="Write the Markdown report to this path.")
    ] = None,
    retrieval_mode: Annotated[
        str,
        typer.Option(
            "--retrieval-mode",
            help="Retrieval mode for the retrieval suite: lexical (default/CI baseline) or hybrid (needs built vectors + [rag]).",
        ),
    ] = "lexical",
    fail_under: Annotated[
        float | None,
        typer.Option("--fail-under", help="Exit 1 if composite eval score is below this fraction (0–1)."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Print the full report as JSON.")] = False,
) -> None:
    """Measure item/boss/retrieval accuracy and grounding on the gold set."""
    from exile_mentor.eval import render_markdown, run_evaluation

    paths = resolve_paths(data_dir)
    suites = [part.strip() for part in suite.split(",") if part.strip()] if suite else None
    if retrieval_mode not in ("lexical", "hybrid"):
        raise typer.BadParameter("--retrieval-mode must be 'lexical' or 'hybrid'")
    report = run_evaluation(
        paths,
        gold_dir=gold_dir,
        suites=suites,
        retrieval_mode=retrieval_mode,
        retrieval_file=retrieval_file,
    )
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if out_markdown is not None:
        out_markdown.parent.mkdir(parents=True, exist_ok=True)
        out_markdown.write_text(render_markdown(report), encoding="utf-8")
    if as_json:
        typer.echo(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        head = report.get("headline") or {}
        table = Table(title="ExileMentor eval")
        table.add_column("Metrik")
        table.add_column("Skor")
        rows: list[tuple[str, str]] = []
        if "composite" in head:
            rows.append(("composite (project index)", f"{100 * head['composite']['value']:.1f}%"))
        for label, key in (
            ("item fact accuracy", "item_fact_accuracy"),
            ("item case exact", "item_case_exact_accuracy"),
            ("boss field exact", "boss_field_accuracy"),
            ("retrieval HitRate@5", "retrieval_hit_rate_at_5"),
            ("abstention cases", "abstention_case_accuracy"),
            ("grounding + citation checks", "grounding_citation_pass_rate"),
            ("localization checks", "localization_pass_rate"),
        ):
            metric = head.get(key)
            if metric:
                rows.append((label, f"{100 * metric['value']:.1f}% ({metric['n']})"))
        for key, label in (
            ("retrieval_mrr_at_5", "retrieval MRR@5"),
            ("retrieval_ndcg_at_5", "retrieval nDCG@5"),
        ):
            metric = head.get(key)
            if metric:
                rows.append((label, f"{metric['value']:.3f}"))
        if "boss_value_detection" in head:
            rows.append(("boss value F1", f"{head['boss_value_detection']['f1']:.3f}"))
        for label, value in rows:
            table.add_row(label, value)
        console.print(table)
        if report.get("failures"):
            console.print(f"Uyarı: {len(report['failures'])} kontrol başarısız (detay JSON/Markdown raporda).")
        if out_json:
            console.print(f"JSON      : {out_json}", soft_wrap=True)
        if out_markdown:
            console.print(f"Markdown  : {out_markdown}", soft_wrap=True)
    if fail_under is not None:
        composite = (report.get("headline") or {}).get("composite")
        if not composite:
            raise typer.Exit(code=1)
        if composite["value"] < fail_under:
            console.print(
                f"[red]composite {composite['value']:.4f} < fail-under {fail_under:.4f}[/red]",
                soft_wrap=True,
            )
            raise typer.Exit(code=1)


@app.command("eval-answers")
def eval_answers_command(
    data_dir: DataDirOption = None,
    gold_dir: Annotated[
        str | None,
        typer.Option("--gold-dir", help="Gold dataset directory (default: evals/gold)."),
    ] = None,
    student_models: Annotated[
        str | None,
        typer.Option("--student-models", help="Comma-separated OpenCode models simulating the MCP client LLM."),
    ] = None,
    judge_models: Annotated[
        str | None,
        typer.Option("--judge-models", help="Comma-separated OpenCode models acting as primary judges."),
    ] = None,
    sensitivity_judges: Annotated[
        str | None,
        typer.Option(
            "--sensitivity-judges",
            help="Comma-separated extra judge model(s) for sensitivity analysis (not in primary consensus).",
        ),
    ] = None,
    opencode_cli: Annotated[
        str | None,
        typer.Option("--opencode-cli", help="Path to opencode-cli executable."),
    ] = None,
    cache_path: Annotated[
        Path | None,
        typer.Option(
            "--cache",
            help="JSONL response cache/resume file (successful OpenCode calls are reused).",
        ),
    ] = None,
    transport: Annotated[
        str,
        typer.Option(
            "--transport",
            help="Tool context transport: direct (in-process, default) or stdio (real MCP client/server).",
        ),
    ] = "direct",
    max_workers: Annotated[
        int, typer.Option("--max-workers", help="Parallel OpenCode calls (default 3).")
    ] = 3,
    calibration_only: Annotated[
        bool,
        typer.Option("--calibration-only", help="Only validate judges on the calibration rows."),
    ] = False,
    out_json: Annotated[
        Path | None, typer.Option("--out-json", help="Write the full JSON report to this path.")
    ] = None,
    out_markdown: Annotated[
        Path | None, typer.Option("--out-markdown", help="Write the Markdown report to this path.")
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Print the full report as JSON.")] = False,
) -> None:
    """Run LLM-as-judge answer evaluation through OpenCode models (makes model calls)."""
    from exile_mentor.eval_answers import (
        DEFAULT_JUDGE_MODELS,
        DEFAULT_STUDENT_MODELS,
        render_answer_markdown,
        run_answer_eval,
    )

    paths = resolve_paths(data_dir)
    students = (
        [part.strip() for part in student_models.split(",") if part.strip()]
        if student_models
        else list(DEFAULT_STUDENT_MODELS)
    )
    judges = (
        [part.strip() for part in judge_models.split(",") if part.strip()]
        if judge_models
        else list(DEFAULT_JUDGE_MODELS)
    )
    sensitivity = (
        [part.strip() for part in sensitivity_judges.split(",") if part.strip()]
        if sensitivity_judges
        else None
    )
    report = run_answer_eval(
        paths,
        gold_dir=gold_dir,
        student_models=students,
        judge_models=judges,
        sensitivity_judges=sensitivity,
        opencode_cli=opencode_cli,
        max_workers=max_workers,
        calibration_only=calibration_only,
        cache_path=cache_path,
        transport=transport,
    )
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if out_markdown is not None:
        out_markdown.parent.mkdir(parents=True, exist_ok=True)
        out_markdown.write_text(render_answer_markdown(report), encoding="utf-8")
    if as_json:
        typer.echo(json.dumps(report, ensure_ascii=False, indent=2))
        return
    table = Table(title="ExileMentor answer-level LLM judge")
    table.add_column("Model / judge")
    table.add_column("Skor")
    for judge, cal in ((report.get("calibration") or {}).get("judges") or {}).items():
        exact = (cal.get("full_exact") or {}).get("value")
        table.add_row(
            f"judge: {judge}",
            f"calibration exact {100 * exact:.1f}%" if exact is not None else "n/a",
        )
    for model, summary in (report.get("students") or {}).items():
        pass_rate = (summary.get("consensus_all_pass") or {}).get("value")
        completed = (summary.get("completed_only") or {}).get("all_pass") or {}
        completed_rate = completed.get("value")
        detail = (
            f"consensus pass {100 * pass_rate:.1f}% ({summary.get('cases')})"
            if pass_rate is not None
            else "n/a"
        )
        if completed_rate is not None:
            detail += (
                f"; completed-only {100 * completed_rate:.1f}% "
                f"({completed.get('successes')}/{completed.get('n')})"
            )
        table.add_row(f"student: {model}", detail)
    sensitivity_report = report.get("sensitivity") or {}
    for judge, payload in (sensitivity_report.get("per_judge") or {}).items():
        comparison = payload.get("vs_primary_consensus") or {}
        table.add_row(
            f"sensitivity: {judge}",
            f"agreement {100 * comparison['agreement']:.1f}% (kappa {comparison.get('kappa')})"
            if comparison.get("agreement") is not None
            else "n/a",
        )
    console.print(table)
    if out_json:
        console.print(f"JSON      : {out_json}", soft_wrap=True)
    if out_markdown:
        console.print(f"Markdown  : {out_markdown}", soft_wrap=True)


@app.command("ui")
def ui_command(
    data_dir: DataDirOption = None,
    host: Annotated[str, typer.Option("--host", help="Bind host (localhost only by default).")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", help="HTTP port.")] = 8766,
    no_browser: Annotated[bool, typer.Option("--no-browser", help="Do not open the browser.")] = False,
) -> None:
    """Run the local, dependency-free web UI."""
    from exile_mentor.ui import run_ui

    paths = resolve_paths(data_dir)
    console.print("ExileMentor local UI başlatılıyor…", soft_wrap=True)
    if not paths.db.exists() or not paths.kb_db.exists():
        console.print(
            "[yellow]uyarı: veri eksik görünüyor; önce `exile-mentor setup` çalıştırın.[/yellow]",
            soft_wrap=True,
        )
    run_ui(paths, host=host, port=port, open_browser=not no_browser, progress=lambda msg: console.print(msg, soft_wrap=True))


@app.command("mcp-config")
def mcp_config_command(data_dir: DataDirOption = None) -> None:
    """Print a ready-to-paste MCP client configuration."""
    paths = resolve_paths(data_dir)
    command = shutil.which("exile-mentor") or "exile-mentor"
    config = {
        "mcpServers": {
            "exile-mentor": {
                "command": command,
                "args": ["mcp"],
                "env": {"EXILE_MENTOR_DATA_DIR": str(paths.root)},
            }
        }
    }
    typer.echo(json.dumps(config, ensure_ascii=False, indent=2))
    console.print("", soft_wrap=True)
    console.print("Bu JSON'u MCP istemcinizin (Claude Desktop/Cursor vb.) config dosyasına ekleyin.", soft_wrap=True)


@app.command("data-pack")
def data_pack_command(
    data_dir: DataDirOption = None,
    out: Annotated[Path, typer.Option("--out", help="Output directory for the zip + sha256.")] = Path("dist"),
    version: Annotated[str, typer.Option("--version", help="Data pack/package version string.")] = "0.2.0",
) -> None:
    """Create a release-ready data pack zip from built local data (maintainer/CI use)."""
    from exile_mentor.install import export_data_pack

    paths = resolve_paths(data_dir)
    result = export_data_pack(paths, out, version=version)
    console.print(f"data pack   : {result['path']}", soft_wrap=True)
    console.print(f"checksum    : {result['checksum_path']}", soft_wrap=True)
    console.print(f"sha256      : {result['sha256']}", soft_wrap=True)
    console.print(f"size        : {result['bytes'] / (1024 * 1024):.1f} MB", soft_wrap=True)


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
        typer.Option(
            "--model",
            help=(
                "Embedding model: snowflake-arctic-embed-m-v2.0 (default), "
                "multilingual-e5-small, -base, or -large."
            ),
        ),
    ] = None,
    with_reranker: Annotated[
        bool,
        typer.Option(
            "--with-reranker",
            help="Also download/cache the optional offline ONNX cross-encoder reranker model.",
        ),
    ] = False,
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
    if with_reranker:
        from exile_mentor.knowledge.reranker import ensure_model_files, resolve_reranker_name

        try:
            reranker_name = resolve_reranker_name()
            reranker_dir = ensure_model_files(
                paths, reranker_name, progress=lambda msg: console.print(f"  {msg}", soft_wrap=True)
            )
            console.print(
                f"reranker     : {reranker_name} cached at {reranker_dir}", soft_wrap=True
            )
        except Exception as exc:  # noqa: BLE001 - model download is optional, build still succeeded
            console.print(f"reranker     : not cached ({type(exc).__name__}: {exc})", soft_wrap=True)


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
        typer.Option(
            "--model",
            help=(
                "Embedding model: snowflake-arctic-embed-m-v2.0 (default), "
                "multilingual-e5-small, -base, or -large."
            ),
        ),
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
