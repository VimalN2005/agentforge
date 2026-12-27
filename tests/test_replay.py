"""Unit and integration tests for replay diffing, AgentVCR adapter, and summaries."""

import pytest

from agentforge.integrations import (
    AgentVCRReplayAdapter,
    SideEffectBlockedError,
    is_agentvcr_available,
)
from agentforge.interfaces import ReplayAdapter
from agentforge.models import (
    ErrorInfo,
    Event,
    EventType,
    ReplayMode,
    Run,
    RunStatus,
    TokenUsage,
)
from agentforge.replay import compare_replay, summarize_runs


def test_compare_replay_detects_output_and_tool_differences() -> None:
    matched = compare_replay(
        original_output="ok",
        replayed_output="ok",
        original_tools=["lookup", "format"],
        replayed_tools=["lookup", "format"],
    )
    assert matched.matched is True
    assert matched.differences == []

    mismatch = compare_replay(
        original_output="delivered",
        replayed_output="pending",
        original_tools=["lookup"],
        replayed_tools=["lookup", "retry"],
    )
    assert mismatch.matched is False
    assert mismatch.output_matched is False
    assert mismatch.tool_sequence_matched is False
    assert len(mismatch.differences) == 2


def test_agentvcr_adapter_playback_is_deterministic_and_reports_failure_point() -> None:
    adapter = AgentVCRReplayAdapter()
    assert isinstance(adapter, ReplayAdapter)
    assert isinstance(is_agentvcr_available(), bool)

    run = Run(project_id="proj_1", name="demo", status=RunStatus.FAILED, output="fallback")
    events = [
        Event(run_id=run.id, type=EventType.TOOL_STARTED, name="lookup_order", payload={"input": {"id": 1}}),
        Event(
            run_id=run.id,
            type=EventType.TOOL_FAILED,
            name="lookup_order",
            error=ErrorInfo(error_type="TimeoutError", message="timed out"),
        ),
    ]

    result = adapter.replay(run, events, mode=ReplayMode.PLAYBACK)
    assert result.matched is True
    assert result.side_effects_blocked is True
    assert result.metadata["executed_external_calls"] == 0
    assert result.metadata["tool_sequence"] == ["lookup_order"]
    assert "TimeoutError" in result.metadata["failure_point"]


def test_agentvcr_adapter_re_execute_and_side_effect_blocking() -> None:
    called: list[tuple[str, object]] = []

    def executor(tool_name: str, tool_input: object) -> object:
        called.append((tool_name, tool_input))
        return "new-output"

    run = Run(project_id="proj_1", name="re-exec", output="old-output")
    events = [
        Event(run_id=run.id, type=EventType.TOOL_STARTED, name="lookup_order", payload={"input": {"id": 42}}),
    ]

    adapter = AgentVCRReplayAdapter(executor=executor)
    res = adapter.replay(run, events, mode=ReplayMode.RE_EXECUTE)
    assert called == [("lookup_order", {"id": 42})]
    assert res.matched is False
    assert res.replayed_output == "new-output"

    # Side-effecting tool is blocked by default
    danger_events = [
        Event(run_id=run.id, type=EventType.TOOL_STARTED, name="charge_payment", payload={"input": {"usd": 50}}),
    ]
    with pytest.raises(SideEffectBlockedError, match="charge_payment"):
        adapter.replay(run, danger_events, mode=ReplayMode.RE_EXECUTE, block_side_effects=True)

    # Explicitly allowing side effects executes the tool
    allowed = adapter.replay(run, danger_events, mode=ReplayMode.RE_EXECUTE, block_side_effects=False)
    assert allowed.side_effects_blocked is False
    assert allowed.metadata["executed_external_calls"] == 1


def test_agentvcr_adapter_requires_executor_for_re_execute() -> None:
    adapter = AgentVCRReplayAdapter()
    run = Run(project_id="proj_1", name="no-exec")
    with pytest.raises(ValueError, match="executor"):
        adapter.replay(run, [], mode=ReplayMode.RE_EXECUTE)


def test_summarize_runs_metrics_and_empty_edge_case() -> None:
    empty = summarize_runs([])
    assert empty.total_runs == 0
    assert empty.avg_duration_ms is None
    assert empty.p50_duration_ms is None
    assert empty.p95_duration_ms is None

    runs = [
        Run(
            project_id="p",
            name="r1",
            status=RunStatus.COMPLETED,
            duration_ms=100.0,
            token_usage=TokenUsage(prompt_tokens=10, completion_tokens=5, cost_usd=0.01),
        ),
        Run(
            project_id="p",
            name="r2",
            status=RunStatus.COMPLETED,
            duration_ms=200.0,
            token_usage=TokenUsage(prompt_tokens=20, completion_tokens=10, cost_usd=0.02),
        ),
        Run(
            project_id="p",
            name="r3",
            status=RunStatus.FAILED,
            duration_ms=500.0,
        ),
    ]
    summary = summarize_runs(runs)
    assert summary.total_runs == 3
    assert summary.completed_runs == 2
    assert summary.failed_runs == 1
    assert summary.total_tokens == 45
    assert summary.total_cost_usd == 0.03
    assert summary.p50_duration_ms == 200.0
    assert summary.p95_duration_ms == 500.0
