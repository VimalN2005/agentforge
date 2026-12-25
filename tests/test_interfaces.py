"""Unit tests for AgentForge extension protocol contracts."""

from typing import Any

import pytest
from pydantic import ValidationError

from agentforge.interfaces import (
    FaultContext,
    FaultInjector,
    Grader,
    GraderResult,
    ReplayAdapter,
    ReplayResult,
    StorageBackend,
)
from agentforge.models import Event, Project, ReplayMode, Run, RunStatus, ToolCall


class _DummyStorage:
    def save_project(self, project: Project) -> Project:
        return project

    def get_project(self, project_id: str) -> Project | None:
        return None

    def save_run(self, run: Run) -> Run:
        return run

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
        return event

    def list_events(self, run_id: str) -> list[Event]:
        return []

    def save_tool_call(self, tool_call: ToolCall) -> ToolCall:
        return tool_call

    def list_tool_calls(self, run_id: str) -> list[ToolCall]:
        return []


class _DummyGrader:
    name = "exact_match"

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        matched = run.output == expected
        return GraderResult(
            grader_name=self.name,
            score=1.0 if matched else 0.0,
            passed=matched,
        )


class _DummyFaultInjector:
    def should_inject(self, context: FaultContext) -> bool:
        return context.environment == "test"

    def inject(self, context: FaultContext) -> None:
        raise TimeoutError(f"Injected timeout on {context.target}")


class _DummyReplayAdapter:
    def replay(
        self,
        run: Run,
        events: list[Event],
        *,
        mode: ReplayMode = ReplayMode.PLAYBACK,
        block_side_effects: bool = True,
    ) -> ReplayResult:
        return ReplayResult(
            original_run_id=run.id,
            mode=mode,
            side_effects_blocked=block_side_effects,
            matched=True,
            original_output=run.output,
            replayed_output=run.output,
        )


def test_protocols_are_runtime_checkable() -> None:
    assert isinstance(_DummyStorage(), StorageBackend)
    assert isinstance(_DummyGrader(), Grader)
    assert isinstance(_DummyFaultInjector(), FaultInjector)
    assert isinstance(_DummyReplayAdapter(), ReplayAdapter)


def test_grader_result_score_bounds() -> None:
    ok = GraderResult(grader_name="exact_match", score=0.75, passed=True)
    assert ok.score == 0.75

    with pytest.raises(ValidationError):
        GraderResult(grader_name="exact_match", score=1.5, passed=True)

    with pytest.raises(ValidationError):
        GraderResult(grader_name="exact_match", score=-0.1, passed=False)


def test_replay_result_blocks_side_effects_by_default() -> None:
    run = Run(project_id="proj_1", name="demo", output="ok")
    result = _DummyReplayAdapter().replay(run, [])
    assert result.side_effects_blocked is True
    assert result.mode == ReplayMode.PLAYBACK
    assert result.matched is True
