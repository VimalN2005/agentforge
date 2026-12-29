"""Baseline vs current reliability regression detection."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from agentforge.eval.metrics import ReliabilityMetrics


class MetricDelta(BaseModel):
    """Numeric change for a single tracked reliability metric."""

    model_config = ConfigDict(extra="forbid")

    metric: str
    baseline: float | None = None
    current: float | None = None
    delta: float | None = None
    regressed: bool = False


class RegressionReport(BaseModel):
    """Structured comparison between baseline and current ``ReliabilityMetrics``."""

    model_config = ConfigDict(extra="forbid")

    has_regression: bool
    deltas: list[MetricDelta] = Field(default_factory=list)


def _compute_delta(
    metric: str,
    baseline: float | None,
    current: float | None,
    *,
    higher_is_better: bool,
) -> MetricDelta:
    if baseline is None or current is None:
        return MetricDelta(metric=metric, baseline=baseline, current=current)
    delta = round(current - baseline, 6)
    regressed = (delta < 0) if higher_is_better else (delta > 0)
    return MetricDelta(
        metric=metric,
        baseline=baseline,
        current=current,
        delta=delta,
        regressed=regressed,
    )


def compare_metrics(
    baseline: ReliabilityMetrics,
    current: ReliabilityMetrics,
) -> RegressionReport:
    """Compare baseline and current metrics and flag regressions explicitly."""
    deltas = [
        _compute_delta("task_success_rate", baseline.task_success_rate, current.task_success_rate, higher_is_better=True),
        _compute_delta("tool_success_rate", baseline.tool_success_rate, current.tool_success_rate, higher_is_better=True),
        _compute_delta("retry_recovery_rate", baseline.retry_recovery_rate, current.retry_recovery_rate, higher_is_better=True),
        _compute_delta("failure_rate", baseline.failure_rate, current.failure_rate, higher_is_better=False),
        _compute_delta("p95_latency_ms", baseline.p95_latency_ms, current.p95_latency_ms, higher_is_better=False),
        _compute_delta("cost_per_successful_task", baseline.cost_per_successful_task, current.cost_per_successful_task, higher_is_better=False),
    ]
    return RegressionReport(
        has_regression=any(d.regressed for d in deltas),
        deltas=deltas,
    )
