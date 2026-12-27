"""Deterministic comparison helpers for original vs replayed executions."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ReplayDiff(BaseModel):
    """Structured difference report between an original and replayed run."""

    model_config = ConfigDict(extra="forbid")

    output_matched: bool
    tool_sequence_matched: bool
    original_tools: list[str] = Field(default_factory=list)
    replayed_tools: list[str] = Field(default_factory=list)
    differences: list[str] = Field(default_factory=list)

    @property
    def matched(self) -> bool:
        return self.output_matched and self.tool_sequence_matched


def compare_replay(
    *,
    original_output: Any,
    replayed_output: Any,
    original_tools: list[str],
    replayed_tools: list[str],
) -> ReplayDiff:
    """Compare original and replayed outputs and tool call sequences."""
    differences: list[str] = []

    output_matched = original_output == replayed_output
    if not output_matched:
        differences.append(
            f"output mismatch: original={original_output!r} replayed={replayed_output!r}"
        )

    tool_sequence_matched = original_tools == replayed_tools
    if not tool_sequence_matched:
        differences.append(
            f"tool sequence mismatch: original={original_tools} replayed={replayed_tools}"
        )

    return ReplayDiff(
        output_matched=output_matched,
        tool_sequence_matched=tool_sequence_matched,
        original_tools=list(original_tools),
        replayed_tools=list(replayed_tools),
        differences=differences,
    )
