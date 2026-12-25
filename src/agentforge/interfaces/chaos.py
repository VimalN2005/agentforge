"""Fault injection contract for controlled chaos testing (e.g. RetryLab adapter)."""

from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field


class FaultContext(BaseModel):
    """Execution context passed to a fault injector before a target invocation."""

    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(..., min_length=1)
    target: str = Field(..., min_length=1)
    attempt: int = Field(default=1, ge=1)
    environment: str = Field(
        default="test",
        description="Execution environment label; chaos must stay isolated to test/staging.",
    )
    metadata: dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class FaultInjector(Protocol):
    """Protocol for injecting controlled faults during isolated chaos experiments."""

    def should_inject(self, context: FaultContext) -> bool:
        """Return ``True`` if a fault should be injected for ``context``."""
        ...

    def inject(self, context: FaultContext) -> None:
        """Apply or raise the configured fault for ``context``."""
        ...
