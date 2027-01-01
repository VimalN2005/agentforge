"""Soft-dependency OpenTelemetry exporter for AgentForge traces.

Core AgentForge never hard-imports ``opentelemetry``. ``export_run_to_otel_spans``
produces OpenTelemetry-compatible span dictionaries unconditionally, and
``is_otel_available()`` lets callers detect whether the optional SDK is installed.
"""

from __future__ import annotations

import importlib.util
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from agentforge.models import Event, EventType, Run, RunStatus


def is_otel_available() -> bool:
    """Return ``True`` if the optional ``opentelemetry`` package is importable."""
    return importlib.util.find_spec("opentelemetry") is not None


class OTelSpanRecord(BaseModel):
    """Portable OpenTelemetry-compatible span representation of a run or event."""

    model_config = ConfigDict(extra="forbid")

    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    name: str
    status: str
    duration_ms: float | None = Field(default=None, ge=0.0)
    attributes: dict[str, Any] = Field(default_factory=dict)


def _event_status(event: Event) -> str:
    if event.type in (EventType.TOOL_FAILED, EventType.EXCEPTION, EventType.RUN_FAILED):
        return "ERROR"
    if event.error is not None:
        return "ERROR"
    return "OK"


def export_run_to_otel_spans(run: Run, events: list[Event]) -> list[OTelSpanRecord]:
    """Convert an AgentForge ``Run`` and its ``Event`` list to OTel-compatible spans."""
    root_status = "ERROR" if run.status == RunStatus.FAILED else "OK"
    spans: list[OTelSpanRecord] = [
        OTelSpanRecord(
            trace_id=run.id,
            span_id=run.id,
            parent_span_id=None,
            name=f"agentforge.run.{run.name}",
            status=root_status,
            duration_ms=run.duration_ms,
            attributes={
                "agentforge.project_id": run.project_id,
                "agentforge.schema_version": run.schema_version,
                "agentforge.run_status": run.status.value,
                "agentforge.tokens": run.token_usage.total_tokens if run.token_usage else 0,
                "agentforge.cost_usd": run.token_usage.cost_usd if run.token_usage and run.token_usage.cost_usd is not None else 0.0,
            },
        )
    ]

    for event in events:
        attrs: dict[str, Any] = {
            "agentforge.event_type": event.type.value,
            "agentforge.schema_version": event.schema_version,
        }
        if event.error is not None:
            attrs["exception.type"] = event.error.error_type
            attrs["exception.message"] = event.error.message
        if event.token_usage is not None:
            attrs["gen_ai.usage.total_tokens"] = event.token_usage.total_tokens

        spans.append(
            OTelSpanRecord(
                trace_id=run.id,
                span_id=event.id,
                parent_span_id=event.parent_id or run.id,
                name=event.name or event.type.value.lower(),
                status=_event_status(event),
                duration_ms=event.duration_ms,
                attributes=attrs,
            )
        )

    return spans
