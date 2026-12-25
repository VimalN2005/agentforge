"""Replay adapter contract for deterministic playback and re-execution."""

from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

from agentforge.models import Event, ReplayMode, Run


class ReplayResult(BaseModel):
    """Summary returned after replaying a recorded agent run."""

    model_config = ConfigDict(extra="forbid")

    original_run_id: str = Field(..., min_length=1)
    mode: ReplayMode
    side_effects_blocked: bool = True
    matched: bool
    original_output: Any = None
    replayed_output: Any = None
    differences: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class ReplayAdapter(Protocol):
    """Protocol implemented by replay engines such as the AgentVCR adapter."""

    def replay(
        self,
        run: Run,
        events: list[Event],
        *,
        mode: ReplayMode = ReplayMode.PLAYBACK,
        block_side_effects: bool = True,
    ) -> ReplayResult:
        """Replay a recorded run under the requested ``mode``.

        Implementations must block external side effects when
        ``block_side_effects=True`` (the safe default).
        """
        ...
