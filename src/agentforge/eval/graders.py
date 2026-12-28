"""Deterministic output graders conforming to the AgentForge Grader protocol."""

from __future__ import annotations

import json
from typing import Any

from agentforge.interfaces import GraderResult
from agentforge.models import Event, Run


class ExactMatch:
    """Scores ``1.0`` when ``run.output`` equals ``expected``."""

    name = "exact_match"

    def __init__(
        self,
        expected: Any = None,
        *,
        case_sensitive: bool = True,
        strip_whitespace: bool = True,
    ) -> None:
        self._default_expected = expected
        self._case_sensitive = case_sensitive
        self._strip_whitespace = strip_whitespace

    def _normalize(self, value: Any) -> Any:
        if isinstance(value, str):
            text = value.strip() if self._strip_whitespace else value
            return text if self._case_sensitive else text.lower()
        return value

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        target = self._default_expected if expected is None else expected
        actual_norm = self._normalize(run.output)
        target_norm = self._normalize(target)
        matched = actual_norm == target_norm
        return GraderResult(
            grader_name=self.name,
            score=1.0 if matched else 0.0,
            passed=matched,
            reason="" if matched else f"expected {target!r}, got {run.output!r}",
        )


class ContainsText:
    """Checks that required substrings appear in stringified ``run.output``."""

    name = "contains_text"

    def __init__(
        self,
        required: str | list[str] | None = None,
        *,
        case_sensitive: bool = False,
    ) -> None:
        self._default_required = required
        self._case_sensitive = case_sensitive

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        raw_required = self._default_required if expected is None else expected
        if raw_required is None:
            return GraderResult(
                grader_name=self.name,
                score=0.0,
                passed=False,
                reason="no required text provided",
            )

        phrases = [raw_required] if isinstance(raw_required, str) else list(raw_required)
        if not phrases:
            return GraderResult(grader_name=self.name, score=1.0, passed=True, reason="no phrases required")

        output_text = "" if run.output is None else str(run.output)
        haystack = output_text if self._case_sensitive else output_text.lower()
        missing = [
            p for p in phrases if (p if self._case_sensitive else p.lower()) not in haystack
        ]
        score = round((len(phrases) - len(missing)) / len(phrases), 4)
        passed = not missing
        return GraderResult(
            grader_name=self.name,
            score=score,
            passed=passed,
            reason="" if passed else f"missing phrases: {missing}",
            metadata={"missing": missing},
        )


class RequiredFields:
    """Validates that a dict ``run.output`` contains all required non-None fields."""

    name = "required_fields"

    def __init__(self, fields: list[str] | tuple[str, ...] | None = None) -> None:
        self._default_fields = list(fields) if fields is not None else None

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        raw_fields = self._default_fields if expected is None else list(expected)
        if not raw_fields:
            return GraderResult(grader_name=self.name, score=1.0, passed=True, reason="no fields required")
        if not isinstance(run.output, dict):
            return GraderResult(
                grader_name=self.name,
                score=0.0,
                passed=False,
                reason=f"expected dict output, got {type(run.output).__name__}",
            )

        missing = [f for f in raw_fields if f not in run.output or run.output[f] is None]
        score = round((len(raw_fields) - len(missing)) / len(raw_fields), 4)
        passed = not missing
        return GraderResult(
            grader_name=self.name,
            score=score,
            passed=passed,
            reason="" if passed else f"missing fields: {missing}",
            metadata={"missing": missing},
        )


class JsonValid:
    """Checks that ``run.output`` is valid JSON (or already a dict/list)."""

    name = "json_valid"

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        if isinstance(run.output, (dict, list)):
            return GraderResult(grader_name=self.name, score=1.0, passed=True)
        if not isinstance(run.output, str):
            return GraderResult(
                grader_name=self.name,
                score=0.0,
                passed=False,
                reason=f"output type {type(run.output).__name__} is not valid JSON text",
            )
        try:
            json.loads(run.output)
        except json.JSONDecodeError as exc:
            return GraderResult(
                grader_name=self.name,
                score=0.0,
                passed=False,
                reason=f"invalid JSON: {exc.msg}",
            )
        return GraderResult(grader_name=self.name, score=1.0, passed=True)
