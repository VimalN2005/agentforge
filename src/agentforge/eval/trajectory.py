"""Trajectory graders evaluating tool selection, ordering, and call efficiency."""

from __future__ import annotations

from typing import Any

from agentforge.interfaces import GraderResult
from agentforge.models import Event, EventType, Run


def _invoked_tools(events: list[Event] | None) -> list[str]:
    if not events:
        return []
    return [
        event.name or "unknown_tool"
        for event in events
        if event.type == EventType.TOOL_STARTED
    ]


class ToolSelectionAccuracy:
    """Measures fraction of expected tool names actually selected during a run.

    Formula:
        ``|expected_set ∩ actual_set| / |expected_set|``

    Edge case: when ``expected`` is empty, returns ``1.0`` if no tools were
    invoked and ``0.0`` otherwise.
    """

    name = "tool_selection_accuracy"

    def __init__(self, expected_tools: list[str] | set[str] | None = None) -> None:
        self._default_expected = list(expected_tools) if expected_tools is not None else None

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        raw_expected = self._default_expected if expected is None else list(expected)
        actual_tools = _invoked_tools(events)
        expected_set = set(raw_expected or [])
        actual_set = set(actual_tools)

        if not expected_set:
            passed = not actual_set
            return GraderResult(
                grader_name=self.name,
                score=1.0 if passed else 0.0,
                passed=passed,
                reason="" if passed else f"unexpected tools invoked: {sorted(actual_set)}",
            )

        matched = expected_set & actual_set
        missing = sorted(expected_set - actual_set)
        score = round(len(matched) / len(expected_set), 4)
        passed = not missing
        return GraderResult(
            grader_name=self.name,
            score=score,
            passed=passed,
            reason="" if passed else f"missing expected tools: {missing}",
            metadata={"matched": sorted(matched), "missing": missing},
        )


class ToolSequenceMatch:
    """Checks exact ordered match of invoked tool names against expected order."""

    name = "tool_sequence_match"

    def __init__(self, expected_sequence: list[str] | None = None) -> None:
        self._default_expected = list(expected_sequence) if expected_sequence is not None else None

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        target = self._default_expected if expected is None else list(expected)
        if target is None:
            return GraderResult(
                grader_name=self.name,
                score=0.0,
                passed=False,
                reason="no expected tool sequence provided",
            )
        actual = _invoked_tools(events)
        matched = actual == target
        return GraderResult(
            grader_name=self.name,
            score=1.0 if matched else 0.0,
            passed=matched,
            reason="" if matched else f"expected sequence {target}, got {actual}",
            metadata={"expected": target, "actual": actual},
        )


class UnnecessaryToolCalls:
    """Scores tool-call efficiency by penalizing unexpected or redundant calls.

    Formula:
        ``1.0 - (unnecessary_count / total_calls)``

    where ``unnecessary_count`` counts calls not in ``allowed_tools`` plus
    duplicate invocations of an already-called tool (when ``allow_duplicates=False``).
    Edge case: ``total_calls == 0`` scores ``1.0``.
    """

    name = "unnecessary_tool_calls"

    def __init__(
        self,
        allowed_tools: list[str] | set[str] | None = None,
        *,
        allow_duplicates: bool = False,
    ) -> None:
        self._default_allowed = set(allowed_tools) if allowed_tools is not None else None
        self._allow_duplicates = allow_duplicates

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        allowed = self._default_allowed if expected is None else set(expected)
        actual = _invoked_tools(events)
        if not actual:
            return GraderResult(
                grader_name=self.name,
                score=1.0,
                passed=True,
                metadata={"unnecessary_count": 0, "total_calls": 0},
            )

        seen: set[str] = set()
        unnecessary: list[str] = []
        for tool in actual:
            not_allowed = allowed is not None and tool not in allowed
            duplicate = (not self._allow_duplicates) and tool in seen
            if not_allowed or duplicate:
                unnecessary.append(tool)
            seen.add(tool)

        score = round(max(0.0, 1.0 - (len(unnecessary) / len(actual))), 4)
        passed = not unnecessary
        return GraderResult(
            grader_name=self.name,
            score=score,
            passed=passed,
            reason="" if passed else f"unnecessary tool calls: {unnecessary}",
            metadata={"unnecessary_count": len(unnecessary), "total_calls": len(actual)},
        )
