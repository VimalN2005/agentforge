"""Unit tests for versioned AgentForge trace models and config schemas."""

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from agentforge.models import (
    CURRENT_SCHEMA_VERSION,
    ErrorInfo,
    Event,
    EventType,
    Project,
    RecordingConfig,
    RecordingErrorPolicy,
    ReplayMode,
    Run,
    RunStatus,
    TokenUsage,
    ToolCall,
)


def test_project_defaults_and_utc_normalization() -> None:
    naive = datetime(2026, 12, 25, 9, 0, 0)
    project = Project(name="support-agent", created_at=naive)

    assert project.id.startswith("proj_")
    assert project.created_at.tzinfo == timezone.utc
    assert project.created_at == naive.replace(tzinfo=timezone.utc)


def test_run_converts_non_utc_timestamps_and_sets_schema_version() -> None:
    ist = timezone(timedelta(hours=5, minutes=30))
    started = datetime(2026, 12, 25, 14, 30, 0, tzinfo=ist)
    ended = datetime(2026, 12, 25, 14, 30, 5, tzinfo=ist)

    run = Run(
        project_id="proj_123",
        name="customer-support",
        started_at=started,
        ended_at=ended,
        status=RunStatus.COMPLETED,
        duration_ms=5000.0,
    )

    assert run.id.startswith("run_")
    assert run.schema_version == CURRENT_SCHEMA_VERSION
    assert run.started_at.tzinfo == timezone.utc
    assert run.started_at.hour == 9
    assert run.ended_at is not None
    assert run.ended_at.tzinfo == timezone.utc


def test_run_rejects_ended_before_started() -> None:
    started = datetime(2026, 12, 25, 10, 0, 0, tzinfo=timezone.utc)
    ended = started - timedelta(seconds=1)

    with pytest.raises(ValidationError, match="ended_at"):
        Run(project_id="proj_123", name="bad-run", started_at=started, ended_at=ended)


def test_event_parent_child_and_json_round_trip() -> None:
    parent = Event(run_id="run_1", type=EventType.RUN_STARTED)
    child = Event(
        run_id="run_1",
        parent_id=parent.id,
        type=EventType.TOOL_STARTED,
        name="lookup_order",
        payload={"order_id": "ORD-42"},
    )

    restored = Event.model_validate_json(child.model_dump_json())

    assert restored.id == child.id
    assert restored.parent_id == parent.id
    assert restored.type == EventType.TOOL_STARTED
    assert restored.schema_version == CURRENT_SCHEMA_VERSION


def test_tool_call_attempt_and_time_validation() -> None:
    started = datetime(2026, 12, 25, 10, 0, 0, tzinfo=timezone.utc)
    call = ToolCall(
        run_id="run_1",
        tool_name="payment_tool",
        attempt=2,
        status=RunStatus.FAILED,
        error=ErrorInfo(error_type="TimeoutError", message="timed out", retryable=True),
        started_at=started,
        ended_at=started + timedelta(seconds=3),
        duration_ms=3000.0,
    )

    assert call.id.startswith("call_")
    assert call.error is not None and call.error.retryable is True

    with pytest.raises(ValidationError):
        ToolCall(run_id="run_1", tool_name="payment_tool", attempt=0)

    with pytest.raises(ValidationError, match="ended_at"):
        ToolCall(
            run_id="run_1",
            tool_name="payment_tool",
            started_at=started,
            ended_at=started - timedelta(milliseconds=1),
        )


def test_token_usage_auto_total_and_non_negative_bounds() -> None:
    usage = TokenUsage(prompt_tokens=120, completion_tokens=80, cost_usd=0.004)
    assert usage.total_tokens == 200

    with pytest.raises(ValidationError):
        TokenUsage(prompt_tokens=-1)

    with pytest.raises(ValidationError):
        TokenUsage(cost_usd=-0.01)


def test_recording_config_defaults_and_strict_fields() -> None:
    cfg = RecordingConfig()
    assert cfg.error_policy == RecordingErrorPolicy.FAIL_OPEN
    assert cfg.redact_secrets is True
    assert cfg.schema_version == CURRENT_SCHEMA_VERSION

    with pytest.raises(ValidationError):
        RecordingConfig(unknown_flag=True)  # type: ignore[call-arg]


def test_replay_mode_v01_scope() -> None:
    assert {mode.value for mode in ReplayMode} == {"playback", "re_execute"}
