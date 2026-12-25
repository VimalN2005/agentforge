"""Integration tests for AgentForge SDK client and RunRecorder."""

import pytest

from agentforge import AgentForge
from agentforge.capture.redaction import REDACTED
from agentforge.models import (
    Event,
    EventType,
    Project,
    RecordingConfig,
    RecordingErrorPolicy,
    Run,
    RunStatus,
    TokenUsage,
    ToolCall,
)


class _FailingStorage:
    """Storage double that fails on every write to test recording error policy."""

    def save_project(self, project: Project) -> Project:
        return project

    def get_project(self, project_id: str) -> Project | None:
        return None

    def save_run(self, run: Run) -> Run:
        raise RuntimeError("database unavailable")

    def get_run(self, run_id: str) -> Run | None:
        return None

    def list_runs(
        self,
        project_id: str | None = None,
        status: RunStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Run]:
        return []

    def append_event(self, event: Event) -> Event:
        raise RuntimeError("database unavailable")

    def list_events(self, run_id: str) -> list[Event]:
        return []

    def save_tool_call(self, tool_call: ToolCall) -> ToolCall:
        raise RuntimeError("database unavailable")

    def list_tool_calls(self, run_id: str) -> list[ToolCall]:
        return []


def test_sdk_captures_full_run_with_redaction_and_parent_links() -> None:
    forge = AgentForge(project="support-agent", db_path=":memory:")
    try:
        with forge.start_run(
            name="order-lookup",
            input={"question": "Where is my order?", "api_key": "secret-123"},
        ) as recorder:
            recorder.record_llm_call(
                name="planner",
                prompt="Plan lookup",
                response="Call lookup_order",
                token_usage=TokenUsage(prompt_tokens=20, completion_tokens=10, cost_usd=0.001),
                duration_ms=150.0,
            )
            recorder.record_tool_call(
                "lookup_order",
                input={"order_id": "ORD-42"},
                output={"status": "delivered"},
                duration_ms=35.0,
            )
            recorder.record_retry(name="lookup_order", attempt=2, reason="transient timeout")
            recorder.set_output({"answer": "Order delivered"})

        stored = forge.get_run(recorder.run.id)
        assert stored is not None
        assert stored.status == RunStatus.COMPLETED
        assert stored.duration_ms is not None and stored.duration_ms >= 0.0
        assert stored.input["api_key"] == REDACTED
        assert stored.output == {"answer": "Order delivered"}

        events = forge.list_events(recorder.run.id)
        types = [e.type for e in events]
        assert types[0] == EventType.RUN_STARTED
        assert EventType.LLM_REQUEST in types
        assert EventType.LLM_RESPONSE in types
        assert EventType.TOOL_STARTED in types
        assert EventType.TOOL_COMPLETED in types
        assert EventType.RETRY in types
        assert types[-1] == EventType.RUN_COMPLETED

        # Every non-root event links back to a parent.
        assert all(e.parent_id is not None for e in events[1:])
        assert len(forge.list_tool_calls(recorder.run.id)) == 1
        assert forge.recording_stats.persisted_events == len(events)
        assert forge.recording_stats.dropped_events == 0
    finally:
        forge.close()


def test_sdk_records_failure_and_propagates_agent_exception() -> None:
    forge = AgentForge(project="support-agent", db_path=":memory:")
    try:
        with pytest.raises(ValueError, match="bad tool output"):
            with forge.start_run(name="failing-run") as recorder:
                raise ValueError("bad tool output")

        stored = forge.get_run(recorder.run.id)
        assert stored is not None
        assert stored.status == RunStatus.FAILED
        assert stored.error is not None
        assert stored.error.error_type == "ValueError"
        assert stored.error.message == "bad tool output"
        assert forge.list_events(recorder.run.id)[-1].type == EventType.RUN_FAILED
    finally:
        forge.close()


def test_fail_open_does_not_crash_agent_and_tracks_dropped_events() -> None:
    forge = AgentForge(
        project="resilient-agent",
        storage=_FailingStorage(),
        config=RecordingConfig(error_policy=RecordingErrorPolicy.FAIL_OPEN),
    )

    with forge.start_run(name="outage-run") as recorder:
        recorder.record_tool_call("search", input={"q": "hi"}, output={"ok": True})
        recorder.set_output("still succeeded")

    assert recorder.run.status == RunStatus.COMPLETED
    assert recorder.run.output == "still succeeded"
    assert forge.recording_stats.dropped_events > 0
    assert forge.recording_stats.last_error is not None
    assert "RuntimeError" in forge.recording_stats.last_error


def test_fail_closed_raises_on_storage_error() -> None:
    forge = AgentForge(
        project="strict-agent",
        storage=_FailingStorage(),
        config=RecordingConfig(error_policy=RecordingErrorPolicy.FAIL_CLOSED),
    )

    with pytest.raises(RuntimeError, match="database unavailable"):
        with forge.start_run(name="strict-run"):
            pass
