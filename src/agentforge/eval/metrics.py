"""Reliability metrics engine with explicit, documented denominator rules."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field

from agentforge.models import Event, EventType, Run, RunStatus, ToolCall


class ReliabilityMetrics(BaseModel):
    """Aggregate reliability, latency, and cost metrics for an evaluation set."""

    model_config = ConfigDict(extra="forbid")

    total_runs: int = Field(default=0, ge=0)
    evaluated_runs: int = Field(default=0, ge=0)
    excluded_cancelled_runs: int = Field(default=0, ge=0)
    task_success_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    failure_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    tool_success_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    retry_recovery_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    p50_latency_ms: float | None = Field(default=None, ge=0.0)
    p95_latency_ms: float | None = Field(default=None, ge=0.0)
    cost_per_successful_task: float | None = Field(default=None, ge=0.0)
    total_tokens: int = Field(default=0, ge=0)
    total_cost_usd: float = Field(default=0.0, ge=0.0)


def _nearest_rank(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    rank = max(1, math.ceil((percentile / 100.0) * len(values)))
    return round(values[min(rank - 1, len(values) - 1)], 3)


def compute_reliability_metrics(
    runs: list[Run],
    *,
    events: list[Event] | None = None,
    tool_calls: list[ToolCall] | None = None,
) -> ReliabilityMetrics:
    """Compute reliability metrics over ``runs`` with explicit edge-case handling.

    Denominator rules:
    - ``CANCELLED`` runs are excluded from ``task_success_rate`` and ``failure_rate``.
    - ``tool_success_rate`` uses terminal tool calls (``COMPLETED`` + ``FAILED``).
    - ``retry_recovery_rate`` uses runs that emitted at least one ``RETRY`` event.
    - ``cost_per_successful_task`` divides total cost across evaluated runs by
      the count of ``COMPLETED`` runs (returns ``None`` if zero completed).
    """
    cancelled = [r for r in runs if r.status == RunStatus.CANCELLED]
    active_runs = [r for r in runs if r.status != RunStatus.CANCELLED]

    completed_runs = [r for r in active_runs if r.status == RunStatus.COMPLETED]
    failed_runs = [r for r in active_runs if r.status == RunStatus.FAILED]

    evaluated_count = len(active_runs)
    task_success_rate = (
        round(len(completed_runs) / evaluated_count, 4) if evaluated_count > 0 else None
    )
    failure_rate = (
        round(len(failed_runs) / evaluated_count, 4) if evaluated_count > 0 else None
    )

    total_tokens = 0
    total_cost = 0.0
    durations: list[float] = []
    for run in active_runs:
        if run.token_usage is not None:
            total_tokens += run.token_usage.total_tokens or 0
            if run.token_usage.cost_usd is not None:
                total_cost += run.token_usage.cost_usd
        if run.duration_ms is not None:
            durations.append(run.duration_ms)

    durations.sort()
    cost_per_success = (
        round(total_cost / len(completed_runs), 6) if completed_runs else None
    )

    # Tool success rate from explicit tool_calls when provided, else terminal tool events.
    tool_success_rate: float | None = None
    if tool_calls is not None:
        ok_calls = sum(1 for c in tool_calls if c.status == RunStatus.COMPLETED)
        fail_calls = sum(1 for c in tool_calls if c.status == RunStatus.FAILED)
        total_terminal = ok_calls + fail_calls
        if total_terminal > 0:
            tool_success_rate = round(ok_calls / total_terminal, 4)
    elif events is not None:
        ok_events = sum(1 for e in events if e.type == EventType.TOOL_COMPLETED)
        fail_events = sum(1 for e in events if e.type == EventType.TOOL_FAILED)
        total_terminal = ok_events + fail_events
        if total_terminal > 0:
            tool_success_rate = round(ok_events / total_terminal, 4)

    # Retry recovery rate over active runs that recorded at least one RETRY event.
    retry_recovery_rate: float | None = None
    if events is not None:
        retried_run_ids = {e.run_id for e in events if e.type == EventType.RETRY}
        retried_active = [r for r in active_runs if r.id in retried_run_ids]
        if retried_active:
            recovered = sum(1 for r in retried_active if r.status == RunStatus.COMPLETED)
            retry_recovery_rate = round(recovered / len(retried_active), 4)

    return ReliabilityMetrics(
        total_runs=len(runs),
        evaluated_runs=evaluated_count,
        excluded_cancelled_runs=len(cancelled),
        task_success_rate=task_success_rate,
        failure_rate=failure_rate,
        tool_success_rate=tool_success_rate,
        retry_recovery_rate=retry_recovery_rate,
        p50_latency_ms=_nearest_rank(durations, 50.0),
        p95_latency_ms=_nearest_rank(durations, 95.0),
        cost_per_successful_task=cost_per_success,
        total_tokens=total_tokens,
        total_cost_usd=round(total_cost, 6),
    )
