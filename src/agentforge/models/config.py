"""Configuration schemas for execution recording."""

from pydantic import BaseModel, ConfigDict, Field

from agentforge.models.enums import RecordingErrorPolicy

CURRENT_SCHEMA_VERSION = "1.0"


class RecordingConfig(BaseModel):
    """Runtime policy controlling how AgentForge captures traces."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = Field(
        default=CURRENT_SCHEMA_VERSION,
        min_length=1,
        description="Schema version stamped on captured runs and events.",
    )
    error_policy: RecordingErrorPolicy = Field(
        default=RecordingErrorPolicy.FAIL_OPEN,
        description=(
            "Whether recording/storage failures are surfaced via dropped-event "
            "counters (fail_open) or raised to the caller (fail_closed)."
        ),
    )
    redact_secrets: bool = Field(
        default=True,
        description="Enable secret redaction before persisting payloads.",
    )
    max_payload_bytes: int = Field(
        default=262_144,
        ge=1024,
        description="Maximum serialized size allowed per captured payload.",
    )
