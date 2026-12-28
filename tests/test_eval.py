"""Unit tests for deterministic graders, trajectory graders, and reliability metrics."""

from agentforge.eval import (
    ContainsText,
    ExactMatch,
    JsonValid,
    RequiredFields,
    ToolSelectionAccuracy,
    ToolSequenceMatch,
    UnnecessaryToolCalls,
    compute_reliability_metrics,
)
from agentforge.interfaces import Grader
from agentforge.models import Event, EventType, Run, RunStatus, TokenUsage, ToolCall


def test_all_graders_conform_to_protocol() -> None:
    graders = [
        ExactMatch("ok"),
        ContainsText("ok"),
        RequiredFields(["id"]),
        JsonValid(),
        ToolSelectionAccuracy(["lookup"]),
        ToolSequenceMatch(["lookup"]),
        UnnecessaryToolCalls(["lookup"]),
    ]
    for grader in graders:
        assert isinstance(grader, Grader)


def test_deterministic_graders() -> None:
    run = Run(project_id="p", name="r", output="  Order Delivered  ")
    assert ExactMatch("order delivered", case_sensitive=False).evaluate(run).score == 1.0
    assert ExactMatch("order delivered", case_sensitive=True).evaluate(run).score == 0.0

    contains = ContainsText(["order", "missing"])
    res = contains.evaluate(run)
    assert res.passed is False
    assert res.score == 0.5
    assert res.metadata["missing"] == ["missing"]

    dict_run = Run(project_id="p", name="r2", output={"id": "ORD-1", "status": None})
    rf = RequiredFields(["id", "status"]).evaluate(dict_run)
    assert rf.passed is False
    assert rf.score == 0.5

    assert JsonValid().evaluate(dict_run).passed is True
    assert JsonValid().evaluate(Run(project_id="p", name="r3", output='{"ok": true}')).passed is True
    assert JsonValid().evaluate(Run(project_id="p", name="r4", output="{bad")).passed is False


def test_trajectory_graders_and_edge_cases() -> None:
    run = Run(project_id="p", name="traj")
    events = [
        Event(run_id=run.id, type=EventType.TOOL_STARTED, name="search"),
        Event(run_id=run.id, type=EventType.TOOL_STARTED, name="search"),
        Event(run_id=run.id, type=EventType.TOOL_STARTED, name="summarize"),
    ]

    sel = ToolSelectionAccuracy(["search", "fetch"]).evaluate(run, events=events)
    assert sel.score == 0.5
    assert sel.passed is False
    assert sel.metadata["missing"] == ["fetch"]

    empty_sel = ToolSelectionAccuracy([]).evaluate(run, events=[])
    assert empty_sel.score == 1.0

    seq = ToolSequenceMatch(["search", "search", "summarize"]).evaluate(run, events=events)
    assert seq.passed is True
    assert ToolSequenceMatch(["summarize", "search"]).evaluate(run, events=events).passed is False

    waste = UnnecessaryToolCalls(["search", "summarize"]).evaluate(run, events=events)
    assert waste.passed is False
    assert waste.metadata["unnecessary_count"] == 1
    assert waste.score == round(2 / 3, 4)
    assert UnnecessaryToolCalls(["search"]).evaluate(run, events=[]).score == 1.0


def test_reliability_metrics_formulas_and_cancelled_exclusion() -> None:
    r_ok = Run(
        project_id="p",
        name="ok",
        status=RunStatus.COMPLETED,
        duration_ms=100.0,
        token_usage=TokenUsage(prompt_tokens=10, completion_tokens=10, cost_usd=0.02),
    )
    r_retry_ok = Run(
        project_id="p",
        name="retry_ok",
        status=RunStatus.COMPLETED,
        duration_ms=300.0,
        token_usage=TokenUsage(prompt_tokens=10, completion_tokens=10, cost_usd=0.04),
    )
    r_fail = Run(
        project_id="p",
        name="fail",
        status=RunStatus.FAILED,
        duration_ms=500.0,
        token_usage=TokenUsage(prompt_tokens=10, completion_tokens=0, cost_usd=0.02),
    )
    r_cancelled = Run(project_id="p", name="cancel", status=RunStatus.CANCELLED)

    events = [
        Event(run_id=r_retry_ok.id, type=EventType.RETRY, name="lookup"),
        Event(run_id=r_fail.id, type=EventType.RETRY, name="lookup"),
    ]
    calls = [
        ToolCall(run_id=r_ok.id, tool_name="t1", status=RunStatus.COMPLETED),
        ToolCall(run_id=r_ok.id, tool_name="t2", status=RunStatus.COMPLETED),
        ToolCall(run_id=r_fail.id, tool_name="t1", status=RunStatus.FAILED),
    ]

    metrics = compute_reliability_metrics(
        [r_ok, r_retry_ok, r_fail, r_cancelled],
        events=events,
        tool_calls=calls,
    )

    assert metrics.total_runs == 4
    assert metrics.evaluated_runs == 3
    assert metrics.excluded_cancelled_runs == 1
    assert metrics.task_success_rate == round(2 / 3, 4)
    assert metrics.failure_rate == round(1 / 3, 4)
    assert metrics.tool_success_rate == round(2 / 3, 4)
    assert metrics.retry_recovery_rate == 0.5
    assert metrics.cost_per_successful_task == 0.04
    assert metrics.p50_latency_ms == 300.0
    assert metrics.p95_latency_ms == 500.0


def test_reliability_metrics_empty_edge_case() -> None:
    metrics = compute_reliability_metrics([])
    assert metrics.task_success_rate is None
    assert metrics.failure_rate is None
    assert metrics.tool_success_rate is None
    assert metrics.retry_recovery_rate is None
    assert metrics.cost_per_successful_task is None
