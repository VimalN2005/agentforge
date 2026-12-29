"""CI quality gate policy and evaluator for blocking agent regressions."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from agentforge.eval.metrics import ReliabilityMetrics
from agentforge.eval.regression import RegressionReport


class QualityGatePolicy(BaseModel):
    """Thresholds enforced before allowing an agent change through CI."""

    model_config = ConfigDict(extra="forbid")

    min_success_rate: float = Field(default=0.90, ge=0.0, le=1.0)
    max_failure_rate: float = Field(default=0.05, ge=0.0, le=1.0)
    max_p95_latency_ms: float | None = Field(default=None, ge=0.0)
    fail_on_regression: bool = True


class QualityGateResult(BaseModel):
    """Result returned by evaluating a policy against current metrics."""

    model_config = ConfigDict(extra="forbid")

    passed: bool
    violations: list[str] = Field(default_factory=list)


def evaluate_quality_gate(
    metrics: ReliabilityMetrics,
    policy: QualityGatePolicy,
    *,
    regression: RegressionReport | None = None,
) -> QualityGateResult:
    """Evaluate ``policy`` thresholds and optional regression report."""
    violations: list[str] = []

    if metrics.task_success_rate is not None and metrics.task_success_rate < policy.min_success_rate:
        violations.append(
            f"task_success_rate {metrics.task_success_rate:.4f} < min_success_rate {policy.min_success_rate:.4f}"
        )

    if metrics.failure_rate is not None and metrics.failure_rate > policy.max_failure_rate:
        violations.append(
            f"failure_rate {metrics.failure_rate:.4f} > max_failure_rate {policy.max_failure_rate:.4f}"
        )

    if (
        policy.max_p95_latency_ms is not None
        and metrics.p95_latency_ms is not None
        and metrics.p95_latency_ms > policy.max_p95_latency_ms
    ):
        violations.append(
            f"p95_latency_ms {metrics.p95_latency_ms:.3f} > max_p95_latency_ms {policy.max_p95_latency_ms:.3f}"
        )

    if policy.fail_on_regression and regression is not None and regression.has_regression:
        regressed_names = [d.metric for d in regression.deltas if d.regressed]
        violations.append(f"regression detected in: {', '.join(regressed_names)}")

    return QualityGateResult(passed=not violations, violations=violations)
