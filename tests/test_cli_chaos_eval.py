"""CLI tests for chaos run and evaluate commands."""

import json
from pathlib import Path

from typer.testing import CliRunner

from agentforge.cli import app

runner = CliRunner()


def test_chaos_run_command_recovers_and_blocks_production(tmp_path: Path) -> None:
    scenario_path = tmp_path / "scenario.json"
    scenario_path.write_text(
        json.dumps(
            {
                "name": "payment-timeout",
                "target": "payment_tool",
                "fault_type": "timeout",
                "fail_attempts": [1],
                "policy": {"max_attempts": 3},
            }
        ),
        encoding="utf-8",
    )

    ok = runner.invoke(app, ["chaos", "run", str(scenario_path), "--env", "test"])
    assert ok.exit_code == 0
    assert "CHAOS SCENARIO RECOVERED" in ok.stdout

    blocked = runner.invoke(app, ["chaos", "run", str(scenario_path), "--env", "production"])
    assert blocked.exit_code == 2
    assert "BLOCKED" in blocked.stdout


def test_evaluate_command_scores_dataset_and_writes_metrics(tmp_path: Path) -> None:
    dataset = tmp_path / "dataset.json"
    out_metrics = tmp_path / "metrics.json"
    dataset.write_text(
        json.dumps(
            [
                {"name": "c1", "output": "delivered", "expected": "delivered", "duration_ms": 100.0},
                {"name": "c2", "output": "pending", "expected": "delivered", "duration_ms": 200.0},
            ]
        ),
        encoding="utf-8",
    )

    res = runner.invoke(app, ["evaluate", str(dataset), "--output", str(out_metrics)])
    assert res.exit_code == 0
    assert "PASS" in res.stdout
    assert "FAIL" in res.stdout
    assert out_metrics.exists()

    parsed = json.loads(out_metrics.read_text(encoding="utf-8"))
    assert parsed["evaluated_runs"] == 2
    assert parsed["task_success_rate"] == 0.5
    assert parsed["failure_rate"] == 0.5
