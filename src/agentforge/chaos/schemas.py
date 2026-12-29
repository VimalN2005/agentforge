"""Pydantic schemas describing chaos fault scenarios and retry policies."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from agentforge.chaos.errors import FaultType


class RetryPolicy(BaseModel):
    """Retry budget used when running a controlled chaos experiment."""

    model_config = ConfigDict(extra="forbid")

    max_attempts: int = Field(default=3, ge=1, le=20)
    backoff_ms: float = Field(default=0.0, ge=0.0)


class ChaosScenario(BaseModel):
    """Declarative specification for injecting a controlled fault on a target."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    target: str = Field(..., min_length=1)
    fault_type: FaultType
    fail_attempts: list[int] = Field(
        default_factory=lambda: [1],
        description="1-based attempt numbers on which the fault should be injected.",
    )
    delay_ms: float = Field(default=0.0, ge=0.0)
    policy: RetryPolicy = Field(default_factory=RetryPolicy)
    allowed_environments: tuple[str, ...] = Field(default=("test", "local", "ci"))
    message: str = Field(default="")


class ChaosExperimentResult(BaseModel):
    """Structured outcome recorded after running a chaos experiment."""

    model_config = ConfigDict(extra="forbid")

    scenario_name: str
    target: str
    fault_type: FaultType
    total_attempts: int = Field(..., ge=1)
    retry_count: int = Field(..., ge=0)
    injected_faults: int = Field(..., ge=0)
    recovered: bool
    task_succeeded: bool
    added_latency_ms: float = Field(default=0.0, ge=0.0)
    final_error: str | None = None
