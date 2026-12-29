"""Schemas for optional LLM-as-a-Judge evaluation metadata and outputs."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class JudgeConfig(BaseModel):
    """Configuration recorded alongside every LLM-judge evaluation."""

    model_config = ConfigDict(extra="forbid")

    model: str = Field(..., min_length=1)
    prompt_version: str = Field(default="1.0", min_length=1)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    criteria: list[str] = Field(
        default_factory=lambda: ["correctness", "relevance", "instruction_following", "tool_use_quality"]
    )


class JudgeVerdict(BaseModel):
    """Structured JSON verdict expected from an LLM judge callable."""

    model_config = ConfigDict(extra="forbid")

    score: float = Field(..., ge=0.0, le=1.0)
    passed: bool
    reason: str = Field(default="")
    criterion_scores: dict[str, float] = Field(default_factory=dict)
