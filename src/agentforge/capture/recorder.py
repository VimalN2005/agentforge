"""Run lifecycle recorder with monotonic timing, redaction, and fail-open policy."""

from __future__ import annotations

import time
import traceback
from dataclasses import dataclass
from types import TracebackType
from typing import Any

from agentforge.capture.redaction import enforce_payload_limit, redact_data
from agentforge.interfaces import StorageBackend
from agentforge.models import (
    ErrorInfo,
    Event,
    EventType,
    RecordingConfig,
    RecordingErrorPolicy,
    Run,
    RunStatus,
    TokenUsage,
    ToolCall,
    utc_now,
)


@dataclass
class RecordingStats:
    """Explicit observability counters for the recorder itself."""

    persisted_events: int = 0
    dropped_events: int = 0
    last_error: str | None = None


class RunRecorder:
    """Context manager that captures structured events for a single agent run.

    Durations are computed with ``time.monotonic()`` while event timestamps use
    timezone-aware UTC datetimes. Recording/storage failures obey
    ``config.error_policy``: ``fail_open`` protects the user's agent while
    exposing dropped-event counts, whereas ``fail_closed`` raises immediately.
    """

    def __init__(
        self,
        *,
        project_id: str,
        name: str,
        storage: StorageBackend,
        config: RecordingConfig | None = None,
        stats: RecordingStats | None = None,
        input: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self._storage = storage
        self._config = config or RecordingConfig()
        self.stats = stats if stats is not None else RecordingStats()
        self._start_monotonic: float | None = None
        self._root_event_id: str | None = None
        self._finished = False

        safe_input = self._sanitize(input)
        self.run = Run(
            project_id=project_id,
            name=name,
            schema_version=self._config.schema_version,
            status=RunStatus.PENDING,
            input=safe_input,
            metadata=self._sanitize(metadata or {}),
        )

    def _sanitize(self, value: Any) -> Any:
        processed = redact_data(value) if self._config.redact_secrets else value
        return enforce_payload_limit(processed, self._config.max_payload_bytes)

    def _handle_storage_error(self, exc: Exception, *, is_event: bool = False) -> None:
        if is_event:
            self.stats.dropped_events += 1
        self.stats.last_error = f"{type(exc).__name__}: {exc}"
        if self._config.error_policy == RecordingErrorPolicy.FAIL_CLOSED:
            raise exc

    def _safe_save_run(self) -> None:
        try:
            self._storage.save_run(self.run)
        except Exception as exc:  # noqa: BLE001
            self._handle_storage_error(exc, is_event=False)

    def _safe_append_event(self, event: Event) -> Event:
        try:
            saved = self._storage.append_event(event)
            self.stats.persisted_events += 1
            return saved
        except Exception as exc:  # noqa: BLE001
            self._handle_storage_error(exc, is_event=True)
            return event

    def _safe_save_tool_call(self, tool_call: ToolCall) -> ToolCall:
        try:
            return self._storage.save_tool_call(tool_call)
        except Exception as exc:  # noqa: BLE001
            self._handle_storage_error(exc, is_event=False)
            return tool_call

    def start(self) -> RunRecorder:
        """Mark the run as RUNNING and emit ``RUN_STARTED``."""
        if self._start_monotonic is not None:
            return self
        self._start_monotonic = time.monotonic()
        self.run.status = RunStatus.RUNNING
        self.run.started_at = utc_now()
        self._safe_save_run()

        start_event = Event(
            run_id=self.run.id,
            schema_version=self._config.schema_version,
            type=EventType.RUN_STARTED,
            name=self.run.name,
            payload={"input": self.run.input},
        )
        self._root_event_id = start_event.id
        self._safe_append_event(start_event)
        return self

    def __enter__(self) -> RunRecorder:
        return self.start()

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool:
        if exc_val is not None:
            error = ErrorInfo(
                error_type=type(exc_val).__name__,
                message=str(exc_val),
                traceback="".join(traceback.format_exception(exc_type, exc_val, exc_tb)),
            )
            self.finish(status=RunStatus.FAILED, error=error)
            return False  # Never swallow the user's agent exception.
        self.finish(status=RunStatus.COMPLETED)
        return False

    def set_output(self, output: Any) -> None:
        """Set the final run output (redacted and size-guarded)."""
        self.run.output = self._sanitize(output)

    def set_token_usage(self, token_usage: TokenUsage) -> None:
        """Attach aggregate token usage and cost to the run."""
        self.run.token_usage = token_usage

    def record_event(
        self,
        event_type: EventType,
        *,
        name: str | None = None,
        parent_id: str | None = None,
        payload: dict[str, Any] | None = None,
        duration_ms: float | None = None,
        token_usage: TokenUsage | None = None,
        error: ErrorInfo | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Event:
        """Record a generic event within the active run."""
        event = Event(
            run_id=self.run.id,
            parent_id=parent_id if parent_id is not None else self._root_event_id,
            schema_version=self._config.schema_version,
            type=event_type,
            name=name,
            duration_ms=duration_ms,
            payload=self._sanitize(payload or {}),
            token_usage=token_usage,
            error=error,
            metadata=self._sanitize(metadata or {}),
        )
        return self._safe_append_event(event)

    def record_llm_call(
        self,
        *,
        name: str = "llm_call",
        prompt: Any = None,
        response: Any = None,
        token_usage: TokenUsage | None = None,
        duration_ms: float | None = None,
        parent_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[Event, Event]:
        """Record paired ``LLM_REQUEST`` and ``LLM_RESPONSE`` events."""
        req = self.record_event(
            EventType.LLM_REQUEST,
            name=name,
            parent_id=parent_id,
            payload={"prompt": prompt},
            metadata=metadata,
        )
        resp = self.record_event(
            EventType.LLM_RESPONSE,
            name=name,
            parent_id=req.id,
            payload={"response": response},
            duration_ms=duration_ms,
            token_usage=token_usage,
            metadata=metadata,
        )
        return req, resp

    def record_tool_call(
        self,
        tool_name: str,
        *,
        input: Any = None,
        output: Any = None,
        status: RunStatus = RunStatus.COMPLETED,
        attempt: int = 1,
        duration_ms: float | None = None,
        error: ErrorInfo | None = None,
        parent_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ToolCall:
        """Record a tool invocation along with its lifecycle events."""
        safe_input = self._sanitize(input)
        safe_output = self._sanitize(output)
        safe_meta = self._sanitize(metadata or {})

        started_event = self.record_event(
            EventType.TOOL_STARTED,
            name=tool_name,
            parent_id=parent_id,
            payload={"input": safe_input, "attempt": attempt},
            metadata=safe_meta,
        )
        end_type = EventType.TOOL_FAILED if status == RunStatus.FAILED else EventType.TOOL_COMPLETED
        self.record_event(
            end_type,
            name=tool_name,
            parent_id=started_event.id,
            payload={"output": safe_output, "attempt": attempt},
            duration_ms=duration_ms,
            error=error,
            metadata=safe_meta,
        )

        now = utc_now()
        tool_call = ToolCall(
            run_id=self.run.id,
            event_id=started_event.id,
            tool_name=tool_name,
            input=safe_input,
            output=safe_output,
            status=status,
            attempt=attempt,
            duration_ms=duration_ms,
            error=error,
            started_at=now,
            ended_at=now,
            metadata=safe_meta,
        )
        return self._safe_save_tool_call(tool_call)

    def record_retry(
        self,
        *,
        name: str,
        attempt: int,
        reason: str = "",
        parent_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Event:
        """Record a retry attempt event."""
        return self.record_event(
            EventType.RETRY,
            name=name,
            parent_id=parent_id,
            payload={"attempt": attempt, "reason": reason},
            metadata=metadata,
        )

    def finish(
        self,
        *,
        status: RunStatus = RunStatus.COMPLETED,
        error: ErrorInfo | None = None,
    ) -> Run:
        """Finalize the run with monotonic duration and terminal event."""
        if self._finished:
            return self.run
        self._finished = True

        self.run.status = status
        self.run.ended_at = utc_now()
        if self._start_monotonic is not None:
            self.run.duration_ms = round((time.monotonic() - self._start_monotonic) * 1000.0, 3)
        if error is not None:
            self.run.error = error

        self._safe_save_run()

        terminal_type = EventType.RUN_FAILED if status == RunStatus.FAILED else EventType.RUN_COMPLETED
        self._safe_append_event(
            Event(
                run_id=self.run.id,
                parent_id=self._root_event_id,
                schema_version=self._config.schema_version,
                type=terminal_type,
                name=self.run.name,
                duration_ms=self.run.duration_ms,
                payload={"output": self.run.output},
                token_usage=self.run.token_usage,
                error=self.run.error,
            )
        )
        return self.run
