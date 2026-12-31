"""CLI tests for the baseline vs current regression compare command."""

from pathlib import Path

from typer.testing import CliRunner

from agentforge.cli import app
from agentforge.eval import ReliabilityMetrics

runner = CliRunner()


def test_compare_command_passes_and_fails_quality_gate(tmp_path: Path) -> None:
    baseline = tmp_path / "baseline.json"
    improved = tmp_path / "improved.json"
    regressed = tmp_path / "regressed.json"

    baseline.write_text(
        ReliabilityMetrics(task_success_rate=0.92, failure_rate=0.04, p95_latency_ms=2000.0).model_dump_json(),
        encoding="utf-8",
    )
    improved.write_text(
        ReliabilityMetrics(task_success_rate=0.95, failure_rate=0.02, p95_latency_ms=1500.0).model_dump_json(),
        encoding="utf-8",
    )
    regressed.write_text(
        ReliabilityMetrics(task_success_rate=0.78, failure_rate=0.15, p95_latency_ms=3400.0).model_dump_json(),
        encoding="utf-8",
    )

    ok = runner.invoke(
        app,
        ["compare", str(baseline), str(improved), "--max-p95-latency-ms", "2500"],
    )
    assert ok.exit_code == 0
    assert "QUALITY GATE PASSED" in ok.stdout

    fail = runner.invoke(
        app,
        ["compare", str(baseline), str(regressed), "--max-p95-latency-ms", "3000"],
    )
    assert fail.exit_code == 1
    assert "GATE FAIL" in fail.stdout
    assert "REGRESSED" in fail.stdout
