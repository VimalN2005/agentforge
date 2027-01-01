"""Typer + Rich command-line interface for AgentForge."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich import box
from rich.console import Console
from rich.table import Table

from agentforge import __version__
from agentforge.chaos import (
    ChaosScenario,
    UnsafeChaosEnvironmentError,
    run_chaos_experiment,
)
from agentforge.eval import (
    ExactMatch,
    QualityGatePolicy,
    ReliabilityMetrics,
    compare_metrics,
    compute_reliability_metrics,
    evaluate_quality_gate,
)
from agentforge.integrations import AgentVCRReplayAdapter, RetryLabFaultInjector
from agentforge.models import ReplayMode, Run, RunStatus
from agentforge.reporting import render_html_report, render_json_report
from agentforge.storage import DEFAULT_DB_PATH, SQLiteStorage

app = typer.Typer(
    name="agentforge",
    help="AI Agent Reliability & Evaluation Platform CLI.",
    no_args_is_help=True,
)
runs_app = typer.Typer(help="Inspect recorded agent runs.")
chaos_app = typer.Typer(help="Run controlled chaos scenarios in isolated environments.")
app.add_typer(runs_app, name="runs")
app.add_typer(chaos_app, name="chaos")

console = Console()


@app.command("version")
def version_cmd() -> None:
    """Print the installed AgentForge version."""
    console.print(f"agentforge {__version__}")


@app.command("init")
def init_cmd(
    db: Path = typer.Option(Path(DEFAULT_DB_PATH), "--db", help="Path to local SQLite database."),
) -> None:
    """Initialize a local AgentForge SQLite trace database."""
    storage = SQLiteStorage(db_path=db)
    try:
        storage.get_or_create_project("default")
    finally:
        storage.close()
    console.print(f"Initialized AgentForge database at [bold]{db}[/bold]")


@runs_app.command("list")
def list_runs_cmd(
    db: Path = typer.Option(Path(DEFAULT_DB_PATH), "--db", help="Path to local SQLite database."),
    status: Optional[RunStatus] = typer.Option(None, "--status", help="Filter by run status."),
    limit: int = typer.Option(20, "--limit", min=1, max=500, help="Maximum runs to display."),
) -> None:
    """List recorded runs from the local trace database."""
    storage = SQLiteStorage(db_path=db)
    try:
        runs = storage.list_runs(status=status, limit=limit)
    finally:
        storage.close()

    if not runs:
        console.print("No runs found.")
        return

    table = Table(title="AgentForge Runs", box=box.SIMPLE, pad_edge=False)
    table.add_column("Run ID", style="cyan", no_wrap=True)
    table.add_column("Name", no_wrap=True)
    table.add_column("Status", style="bold", no_wrap=True)
    table.add_column("ms", justify="right", no_wrap=True)
    table.add_column("Started (UTC)", no_wrap=True)

    for run in runs:
        duration = f"{run.duration_ms:.1f}" if run.duration_ms is not None else "-"
        table.add_row(
            run.id,
            run.name,
            run.status.value,
            duration,
            run.started_at.strftime("%Y-%m-%d %H:%M:%S"),
        )
    console.print(table)


@app.command("replay")
def replay_cmd(
    run_id: str = typer.Argument(..., help="ID of the recorded run to replay."),
    db: Path = typer.Option(Path(DEFAULT_DB_PATH), "--db", help="Path to local SQLite database."),
) -> None:
    """Replay a recorded run in safe deterministic playback mode."""
    storage = SQLiteStorage(db_path=db)
    try:
        run = storage.get_run(run_id)
        if run is None:
            console.print(f"[red]Run not found:[/red] {run_id}")
            raise typer.Exit(code=1)
        events = storage.list_events(run_id)
    finally:
        storage.close()

    result = AgentVCRReplayAdapter().replay(
        run,
        events,
        mode=ReplayMode.PLAYBACK,
        block_side_effects=True,
    )
    console.print(f"Replay Run: [bold]{result.original_run_id}[/bold] ({result.mode.value})")
    console.print(f"Matched: {result.matched} | Side effects blocked: {result.side_effects_blocked}")
    console.print(f"Tools: {result.metadata.get('tool_sequence', [])}")
    if result.metadata.get("failure_point"):
        console.print(f"Failure point: [red]{result.metadata['failure_point']}[/red]")
    console.print(f"Output: {result.replayed_output!r}")


@app.command("report")
def report_cmd(
    run_id: str = typer.Argument(..., help="ID of the recorded run to report."),
    db: Path = typer.Option(Path(DEFAULT_DB_PATH), "--db", help="Path to local SQLite database."),
    fmt: str = typer.Option("json", "--format", "-f", help="Report format: json or html."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Optional output file path."),
) -> None:
    """Generate a JSON or XSS-safe HTML report for a recorded run."""
    normalized = fmt.strip().lower()
    if normalized not in {"json", "html"}:
        console.print(f"[red]Unsupported format:[/red] {fmt!r} (use 'json' or 'html')")
        raise typer.Exit(code=2)

    storage = SQLiteStorage(db_path=db)
    try:
        run = storage.get_run(run_id)
        if run is None:
            console.print(f"[red]Run not found:[/red] {run_id}")
            raise typer.Exit(code=1)
        events = storage.list_events(run_id)
    finally:
        storage.close()

    rendered = (
        render_html_report(run, events) if normalized == "html" else render_json_report(run, events)
    )
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
        console.print(f"Wrote {normalized.upper()} report to [bold]{output}[/bold]")
    else:
        typer.echo(rendered)


@app.command("compare")
def compare_cmd(
    baseline: Path = typer.Argument(..., exists=True, readable=True, help="Baseline metrics JSON file."),
    current: Path = typer.Argument(..., exists=True, readable=True, help="Current metrics JSON file."),
    min_success_rate: float = typer.Option(0.90, "--min-success-rate", min=0.0, max=1.0),
    max_failure_rate: float = typer.Option(0.05, "--max-failure-rate", min=0.0, max=1.0),
    max_p95_latency_ms: Optional[float] = typer.Option(None, "--max-p95-latency-ms", min=0.0),
    fail_on_regression: bool = typer.Option(True, "--fail-on-regression/--no-fail-on-regression"),
) -> None:
    """Compare baseline vs current reliability metrics JSON and enforce quality gate."""
    base_metrics = ReliabilityMetrics.model_validate_json(baseline.read_text(encoding="utf-8"))
    curr_metrics = ReliabilityMetrics.model_validate_json(current.read_text(encoding="utf-8"))

    regression = compare_metrics(base_metrics, curr_metrics)
    policy = QualityGatePolicy(
        min_success_rate=min_success_rate,
        max_failure_rate=max_failure_rate,
        max_p95_latency_ms=max_p95_latency_ms,
        fail_on_regression=fail_on_regression,
    )
    gate = evaluate_quality_gate(curr_metrics, policy, regression=regression)

    table = Table(title="Baseline vs Current", box=box.SIMPLE, pad_edge=False)
    table.add_column("Metric", no_wrap=True)
    table.add_column("Baseline", justify="right", no_wrap=True)
    table.add_column("Current", justify="right", no_wrap=True)
    table.add_column("Delta", justify="right", no_wrap=True)
    table.add_column("Status", no_wrap=True)

    for d in regression.deltas:
        if d.baseline is None and d.current is None:
            continue
        status = "[red]REGRESSED[/red]" if d.regressed else "[green]OK[/green]"
        table.add_row(
            d.metric,
            "-" if d.baseline is None else str(d.baseline),
            "-" if d.current is None else str(d.current),
            "-" if d.delta is None else f"{d.delta:+.4f}",
            status,
        )
    console.print(table)

    if not gate.passed:
        for violation in gate.violations:
            console.print(f"[red]GATE FAIL:[/red] {violation}")
        raise typer.Exit(code=1)
    console.print("[green]QUALITY GATE PASSED[/green]")


@chaos_app.command("run")
def chaos_run_cmd(
    scenario_file: Path = typer.Argument(..., exists=True, readable=True, help="ChaosScenario JSON file."),
    environment: str = typer.Option("test", "--env", help="Execution environment label (never prod)."),
) -> None:
    """Execute a JSON chaos scenario using the RetryLab adapter in an isolated env."""
    scenario = ChaosScenario.model_validate_json(scenario_file.read_text(encoding="utf-8"))
    injector = RetryLabFaultInjector(scenario)
    try:
        _, report = run_chaos_experiment(
            scenario,
            lambda attempt: {"status": "ok", "attempt": attempt},
            injector=injector,
            environment=environment,
        )
    except UnsafeChaosEnvironmentError as exc:
        console.print(f"[red]BLOCKED:[/red] {exc}")
        raise typer.Exit(code=2)

    console.print(f"Scenario: [bold]{report.scenario_name}[/bold] ({report.fault_type.value})")
    console.print(
        f"Attempts: {report.total_attempts} | Retries: {report.retry_count} | "
        f"Faults: {report.injected_faults} | Recovered: {report.recovered}"
    )
    if not report.task_succeeded:
        console.print(f"[red]FAILED:[/red] {report.final_error}")
        raise typer.Exit(code=1)
    console.print("[green]CHAOS SCENARIO RECOVERED[/green]")


@app.command("evaluate")
def evaluate_cmd(
    dataset: Path = typer.Argument(..., exists=True, readable=True, help="JSON list of {name, output, expected} items."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Write ReliabilityMetrics JSON to path."),
) -> None:
    """Evaluate a JSON dataset using ExactMatch and emit reliability metrics."""
    raw_items = json.loads(dataset.read_text(encoding="utf-8"))
    if not isinstance(raw_items, list):
        console.print("[red]Dataset must be a JSON array of evaluation cases.[/red]")
        raise typer.Exit(code=2)

    grader = ExactMatch()
    evaluated_runs: list[Run] = []

    table = Table(title="Evaluation Results", box=box.SIMPLE, pad_edge=False)
    table.add_column("Case", no_wrap=True)
    table.add_column("Score", justify="right", no_wrap=True)
    table.add_column("Result", no_wrap=True)

    for idx, item in enumerate(raw_items):
        name = str(item.get("name", f"case-{idx + 1}"))
        run = Run(
            project_id="eval",
            name=name,
            output=item.get("output"),
            duration_ms=item.get("duration_ms"),
            status=RunStatus.PENDING,
        )
        res = grader.evaluate(run, expected=item.get("expected"))
        run.status = RunStatus.COMPLETED if res.passed else RunStatus.FAILED
        evaluated_runs.append(run)
        label = "[green]PASS[/green]" if res.passed else "[red]FAIL[/red]"
        table.add_row(name, f"{res.score:.2f}", label)

    console.print(table)
    metrics = compute_reliability_metrics(evaluated_runs)
    console.print(
        f"Evaluated: {metrics.evaluated_runs} | Success rate: {metrics.task_success_rate} | "
        f"Failure rate: {metrics.failure_rate}"
    )

    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(metrics.model_dump_json(indent=2), encoding="utf-8")
        console.print(f"Wrote metrics JSON to [bold]{output}[/bold]")
