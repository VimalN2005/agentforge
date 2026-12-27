"""Aggregate reliability, latency, token, and cost summaries over runs."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field

from agentforge.models import Run, RunStatus


class TraceSummary(BaseModel):
    """Summary statistics computed strictly from recorded ``Run`` records."""

    model_config = ConfigDict(extra="forbid")

    total_runs: int = Field(default=0, ge=0)
    completed_runs: int = Field(default=0, ge=0)
    failed_runs: int = Field(default=0, ge=0)
    cancelled_runs: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    total_cost_usd: float = Field(default=0.0, ge=0.0)
    avg_duration_ms: float | None = Field(default=None, ge=0.0)
    p50_duration_ms: float | None = Field(default=None, ge=0.0)
    p95_duration_ms: float | None = Field(default=None, ge=0.0)


def _nearest_rank_percentile(sorted_values: list[float], percentile: float) -> float | None:
    if not sorted_values:
        return None
    rank = max(1, math.ceil((percentile / 100.0) * len(sorted_values)))
    index = min(rank - 1, len(sorted_values) - 1)
    return round(sorted_values[index], 3)


def summarize_runs(runs: list[Run]) -> TraceSummary:
    """Compute aggregate status, token, cost, and latency metrics over ``runs``.

    Returns ``None`` for latency fields when no runs carry ``duration_ms``.
    """
    completed = sum(1 for r in runs if r.status == RunStatus.COMPLETED)
    failed = sum(1 for r in runs if r.status == RunStatus.FAILED)
    cancelled = sum(1 for r in runs if r.status == RunStatus.CANCELLED)

    total_tokens = 0
    total_cost = 0.0
    durations: list[float] = []

    for run in runs:
        if run.token_usage is not None:
            total_tokens += run.token_usage.total_tokens or 0
            if run.token_usage.cost_usd is not None:
                total_cost += run.token_usage.cost_usd
        if run.duration_ms is not None:
            durations.append(run.duration_ms)

    durations.sort()
    avg_duration = round(sum(durations) / len(durations), 3) if durations else None

    return TraceSummary(
        total_runs=len(runs),
        completed_runs=completed,
        failed_runs=failed,
        cancelled_runs=cancelled,
        total_tokens=total_tokens,
        total_cost_usd=round(total_cost, 6),
        avg_duration_ms=avg_duration,
        p50_duration_ms=_nearest_rank_percentile(durations, 50.0),
        p95_duration_ms=_nearest_rank_percentile(durations, 95.0),
    )
