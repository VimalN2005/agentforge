"""Unit tests for baseline regression detection and CI quality gate."""

from agentforge.eval import (
    QualityGatePolicy,
    ReliabilityMetrics,
    compare_metrics,
    evaluate_quality_gate,
)


def test_compare_metrics_detects_regressions_and_improvements() -> None:
    baseline = ReliabilityMetrics(
        task_success_rate=0.92,
        failure_rate=0.05,
        p95_latency_ms=2100.0,
        cost_per_successful_task=0.01,
    )
    current = ReliabilityMetrics(
        task_success_rate=0.78,
        failure_rate=0.15,
        p95_latency_ms=3400.0,
        cost_per_successful_task=0.02,
    )

    report = compare_metrics(baseline, current)
    assert report.has_regression is True
    regressed = {d.metric for d in report.deltas if d.regressed}
    assert regressed == {
        "task_success_rate",
        "failure_rate",
        "p95_latency_ms",
        "cost_per_successful_task",
    }

    improved = ReliabilityMetrics(
        task_success_rate=0.95,
        failure_rate=0.02,
        p95_latency_ms=1500.0,
        cost_per_successful_task=0.008,
    )
    assert compare_metrics(baseline, improved).has_regression is False


def test_quality_gate_blocks_threshold_and_regression_violations() -> None:
    policy = QualityGatePolicy(
        min_success_rate=0.90,
        max_failure_rate=0.05,
        max_p95_latency_ms=3000.0,
        fail_on_regression=True,
    )
    baseline = ReliabilityMetrics(task_success_rate=0.95, failure_rate=0.02, p95_latency_ms=2000.0)
    current = ReliabilityMetrics(task_success_rate=0.80, failure_rate=0.20, p95_latency_ms=3500.0)
    regression = compare_metrics(baseline, current)

    result = evaluate_quality_gate(current, policy, regression=regression)
    assert result.passed is False
    assert len(result.violations) == 4

    ok = evaluate_quality_gate(baseline, policy)
    assert ok.passed is True
    assert ok.violations == []
