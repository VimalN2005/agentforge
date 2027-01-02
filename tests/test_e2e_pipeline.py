"""End-to-end CLI pipeline tests using the checked-in example files."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from agentforge.cli import app

runner = CliRunner()
EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def test_e2e_evaluate_compare_and_chaos_pipeline(tmp_path: Path) -> None:
    dataset = EXAMPLES_DIR / "sample_dataset.json"
    baseline = EXAMPLES_DIR / "baseline_metrics.json"
    scenario = EXAMPLES_DIR / "payment_timeout.json"
    current_metrics = tmp_path / "current_metrics.json"

    eval_res = runner.invoke(app, ["evaluate", str(dataset), "--output", str(current_metrics)])
    assert eval_res.exit_code == 0
    assert current_metrics.exists()

    cmp_ok = runner.invoke(
        app,
        ["compare", str(baseline), str(current_metrics), "--max-p95-latency-ms", "300"],
    )
    assert cmp_ok.exit_code == 0
    assert "QUALITY GATE PASSED" in cmp_ok.stdout

    # Degraded dataset triggers regression gate failure
    degraded_ds = tmp_path / "degraded.json"
    degraded_metrics = tmp_path / "degraded_metrics.json"
    degraded_ds.write_text(
        json.dumps([{"name": "order-delivered", "output": "wrong", "expected": "Order delivered"}]),
        encoding="utf-8",
    )
    runner.invoke(app, ["evaluate", str(degraded_ds), "--output", str(degraded_metrics)])
    cmp_fail = runner.invoke(app, ["compare", str(baseline), str(degraded_metrics)])
    assert cmp_fail.exit_code == 1
    assert "GATE FAIL" in cmp_fail.stdout

    chaos_res = runner.invoke(app, ["chaos", "run", str(scenario), "--env", "ci"])
    assert chaos_res.exit_code == 0
    assert "CHAOS SCENARIO RECOVERED" in chaos_res.stdout
