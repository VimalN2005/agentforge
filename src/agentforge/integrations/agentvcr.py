"""Soft-dependency adapter for AgentVCR-compatible replay execution.

Core AgentForge never hard-imports ``agentvcr``. Callers can use deterministic
``playback`` mode out of the box or supply a tool ``executor`` for
``re_execute`` mode with external side-effect blocking enabled by default.
"""

from __future__ import annotations

import importlib.util
from collections.abc import Callable
from typing import Any

from agentforge.interfaces import ReplayResult
from agentforge.models import Event, EventType, ReplayMode, Run
from agentforge.replay.diff import compare_replay

ToolExecutor = Callable[[str, Any], Any]

DEFAULT_SIDE_EFFECT_TOOLS: frozenset[str] = frozenset(
    {
        "send_email",
        "charge_payment",
        "payment_tool",
        "delete_record",
        "db_write",
        "post_webhook",
    }
)


class SideEffectBlockedError(RuntimeError):
    """Raised when replay attempts to run a side-effecting tool while blocked."""


def is_agentvcr_available() -> bool:
    """Return ``True`` if the optional ``agentvcr`` package is importable."""
    return importlib.util.find_spec("agentvcr") is not None


def _extract_tool_sequence(events: list[Event]) -> list[str]:
    return [
        event.name or "unknown_tool"
        for event in events
        if event.type == EventType.TOOL_STARTED
    ]


def _extract_failure_point(events: list[Event]) -> str | None:
    for event in events:
        if event.type in (EventType.TOOL_FAILED, EventType.EXCEPTION, EventType.RUN_FAILED):
            label = event.name or event.type.value
            if event.error is not None:
                return f"{label}: {event.error.error_type}: {event.error.message}"
            return label
    return None


class AgentVCRReplayAdapter:
    """Replay adapter conforming to ``agentforge.interfaces.ReplayAdapter``.

    Modes supported in v0.1:
    - ``PLAYBACK``: returns recorded outputs without invoking external tools.
    - ``RE_EXECUTE``: invokes the provided ``executor`` for each recorded tool
      call, blocking ``side_effect_tools`` when ``block_side_effects=True``.
    """

    def __init__(
        self,
        *,
        executor: ToolExecutor | None = None,
        side_effect_tools: set[str] | frozenset[str] | None = None,
    ) -> None:
        self._executor = executor
        self._side_effect_tools = (
            frozenset(side_effect_tools)
            if side_effect_tools is not None
            else DEFAULT_SIDE_EFFECT_TOOLS
        )

    def replay(
        self,
        run: Run,
        events: list[Event],
        *,
        mode: ReplayMode = ReplayMode.PLAYBACK,
        block_side_effects: bool = True,
    ) -> ReplayResult:
        """Replay a recorded run using the requested mode and safety policy."""
        original_tools = _extract_tool_sequence(events)
        failure_point = _extract_failure_point(events)
        agentvcr_installed = is_agentvcr_available()

        if mode == ReplayMode.PLAYBACK:
            diff = compare_replay(
                original_output=run.output,
                replayed_output=run.output,
                original_tools=original_tools,
                replayed_tools=original_tools,
            )
            return ReplayResult(
                original_run_id=run.id,
                mode=mode,
                side_effects_blocked=block_side_effects,
                matched=diff.matched,
                original_output=run.output,
                replayed_output=run.output,
                differences=diff.differences,
                metadata={
                    "agentvcr_available": agentvcr_installed,
                    "tool_sequence": original_tools,
                    "failure_point": failure_point,
                    "executed_external_calls": 0,
                },
            )

        if self._executor is None:
            raise ValueError("re_execute mode requires an executor callable")

        replayed_tools: list[str] = []
        last_output: Any = None
        for event in events:
            if event.type != EventType.TOOL_STARTED:
                continue
            tool_name = event.name or "unknown_tool"
            if block_side_effects and tool_name in self._side_effect_tools:
                raise SideEffectBlockedError(
                    f"Blocked side-effecting tool {tool_name!r} during replay"
                )
            tool_input = event.payload.get("input")
            last_output = self._executor(tool_name, tool_input)
            replayed_tools.append(tool_name)

        replayed_output = last_output if replayed_tools else run.output
        diff = compare_replay(
            original_output=run.output,
            replayed_output=replayed_output,
            original_tools=original_tools,
            replayed_tools=replayed_tools,
        )
        return ReplayResult(
            original_run_id=run.id,
            mode=mode,
            side_effects_blocked=block_side_effects,
            matched=diff.matched,
            original_output=run.output,
            replayed_output=replayed_output,
            differences=diff.differences,
            metadata={
                "agentvcr_available": agentvcr_installed,
                "tool_sequence": replayed_tools,
                "failure_point": failure_point,
                "executed_external_calls": len(replayed_tools),
            },
        )
