"""Versioned Pydantic data models for projects, runs, events, and tool calls."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from agentforge.models.config import CURRENT_SCHEMA_VERSION
from agentforge.models.enums import EventType, RunStatus


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:16]}"


def _ensure_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class TokenUsage(BaseModel):
    """Token consumption and optional cost reported by an LLM provider."""

    model_config = ConfigDict(extra="forbid")

    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)
    cost_usd: float | None = Field(default=None, ge=0.0)

    @model_validator(mode="after")
    def _populate_total_tokens(self) -> "TokenUsage":
        if self.total_tokens is None:
            self.total_tokens = self.prompt_tokens + self.completion_tokens
        return self


class ErrorInfo(BaseModel):
    """Structured error details attached to failed runs, events, or tool calls."""

    model_config = ConfigDict(extra="forbid")

    error_type: str = Field(..., min_length=1)
    message: str = Field(default="")
    traceback: str | None = None
    retryable: bool | None = None


class Project(BaseModel):
    """Logical container grouping related agent runs."""

    id: str = Field(default_factory=lambda: _new_id("proj"), min_length=1)
    name: str = Field(..., min_length=1)
    description: str | None = None
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("created_at")
    @classmethod
    def _normalize_created_at(cls, value: datetime) -> datetime:
        return _ensure_utc(value)  # type: ignore[return-value]


class Run(BaseModel):
    """A single top-level execution of an AI agent."""

    id: str = Field(default_factory=lambda: _new_id("run"), min_length=1)
    project_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    schema_version: str = Field(default=CURRENT_SCHEMA_VERSION, min_length=1)
    status: RunStatus = Field(default=RunStatus.PENDING)
    input: Any = None
    output: Any = None
    error: ErrorInfo | None = None
    token_usage: TokenUsage | None = None
    duration_ms: float | None = Field(default=None, ge=0.0)
    started_at: datetime = Field(default_factory=utc_now)
    ended_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("started_at", "ended_at")
    @classmethod
    def _normalize_timestamps(cls, value: datetime | None) -> datetime | None:
        return _ensure_utc(value)

    @model_validator(mode="after")
    def _validate_time_range(self) -> "Run":
        if self.ended_at is not None and self.ended_at < self.started_at:
            raise ValueError("ended_at must be greater than or equal to started_at")
        return self


class Event(BaseModel):
    """An atomic, timestamped occurrence inside an agent execution run."""

    id: str = Field(default_factory=lambda: _new_id("evt"), min_length=1)
    run_id: str = Field(..., min_length=1)
    parent_id: str | None = None
    schema_version: str = Field(default=CURRENT_SCHEMA_VERSION, min_length=1)
    type: EventType
    name: str | None = None
    timestamp: datetime = Field(default_factory=utc_now)
    duration_ms: float | None = Field(default=None, ge=0.0)
    payload: dict[str, Any] = Field(default_factory=dict)
    token_usage: TokenUsage | None = None
    error: ErrorInfo | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp")
    @classmethod
    def _normalize_timestamp(cls, value: datetime) -> datetime:
        return _ensure_utc(value)  # type: ignore[return-value]


class ToolCall(BaseModel):
    """Structured record of a single tool invocation within a run."""

    id: str = Field(default_factory=lambda: _new_id("call"), min_length=1)
    run_id: str = Field(..., min_length=1)
    event_id: str | None = None
    tool_name: str = Field(..., min_length=1)
    input: Any = None
    output: Any = None
    status: RunStatus = Field(default=RunStatus.RUNNING)
    attempt: int = Field(default=1, ge=1)
    duration_ms: float | None = Field(default=None, ge=0.0)
    error: ErrorInfo | None = None
    started_at: datetime = Field(default_factory=utc_now)
    ended_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("started_at", "ended_at")
    @classmethod
    def _normalize_timestamps(cls, value: datetime | None) -> datetime | None:
        return _ensure_utc(value)

    @model_validator(mode="after")
    def _validate_time_range(self) -> "ToolCall":
        if self.ended_at is not None and self.ended_at < self.started_at:
            raise ValueError("ended_at must be greater than or equal to started_at")
        return self
