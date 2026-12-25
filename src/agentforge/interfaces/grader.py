"""Grader contract and result schema for the evaluation engine."""

from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

from agentforge.models import Event, Run


class GraderResult(BaseModel):
    """Normalized output returned by any deterministic or LLM-judge grader."""

    model_config = ConfigDict(extra="forbid")

    grader_name: str = Field(..., min_length=1)
    score: float = Field(..., ge=0.0, le=1.0)
    passed: bool
    reason: str = Field(default="")
    metadata: dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class Grader(Protocol):
    """Protocol for evaluating a recorded agent run."""

    name: str

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        """Evaluate ``run`` (and optional trajectory ``events``) against ``expected``."""
        ...
