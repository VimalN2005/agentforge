"""Unit tests for the soft-dependency OpenTelemetry trace exporter."""

from agentforge.integrations import export_run_to_otel_spans, is_otel_available
from agentforge.models import ErrorInfo, Event, EventType, Run, RunStatus, TokenUsage


def test_export_run_to_otel_spans_preserves_hierarchy_and_errors() -> None:
    assert isinstance(is_otel_available(), bool)

    run = Run(
        project_id="proj_1",
        name="support",
        status=RunStatus.FAILED,
        duration_ms=250.0,
        token_usage=TokenUsage(prompt_tokens=30, completion_tokens=10, cost_usd=0.003),
    )
    events = [
        Event(
            run_id=run.id,
            type=EventType.TOOL_FAILED,
            name="payment_tool",
            duration_ms=120.0,
            error=ErrorInfo(error_type="TimeoutError", message="timed out"),
        ),
    ]

    spans = export_run_to_otel_spans(run, events)
    assert len(spans) == 2

    root, child = spans
    assert root.trace_id == run.id
    assert root.span_id == run.id
    assert root.parent_span_id is None
    assert root.status == "ERROR"
    assert root.attributes["agentforge.tokens"] == 40
    assert root.attributes["agentforge.cost_usd"] == 0.003

    assert child.trace_id == run.id
    assert child.parent_span_id == run.id
    assert child.status == "ERROR"
    assert child.attributes["exception.type"] == "TimeoutError"
