"""Optional LLM-as-a-Judge grader with strict JSON verdict validation."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from agentforge.eval.judge_schema import JudgeConfig, JudgeVerdict
from agentforge.interfaces import GraderResult
from agentforge.models import Event, Run

JudgeCallable = Callable[[str], str | dict[str, Any]]


class LLMJudgeGrader:
    """Evaluates an agent run using a caller-supplied LLM judge callable.

    Core AgentForge never hard-depends on any LLM provider SDK. All judge
    metadata (model, prompt version, temperature, criteria) is attached to the
    returned ``GraderResult`` because LLM judges are not absolute ground truth.
    """

    name = "llm_judge"

    def __init__(self, config: JudgeConfig, judge_fn: JudgeCallable) -> None:
        self._config = config
        self._judge_fn = judge_fn

    def _build_prompt(self, run: Run, events: list[Event] | None, expected: Any) -> str:
        payload = {
            "criteria": self._config.criteria,
            "input": run.input,
            "output": run.output,
            "expected": expected,
            "tool_calls": [e.name for e in (events or []) if e.type.value == "TOOL_STARTED"],
        }
        return json.dumps(payload, default=str, ensure_ascii=False)

    def _parse_verdict(self, raw: str | dict[str, Any]) -> JudgeVerdict:
        if isinstance(raw, str):
            raw = json.loads(raw)
        return JudgeVerdict.model_validate(raw)

    def evaluate(
        self,
        run: Run,
        events: list[Event] | None = None,
        expected: Any = None,
    ) -> GraderResult:
        prompt = self._build_prompt(run, events, expected)
        metadata = {
            "judge_model": self._config.model,
            "prompt_version": self._config.prompt_version,
            "temperature": self._config.temperature,
            "criteria": list(self._config.criteria),
        }
        try:
            verdict = self._parse_verdict(self._judge_fn(prompt))
        except (json.JSONDecodeError, ValidationError, TypeError, ValueError) as exc:
            return GraderResult(
                grader_name=self.name,
                score=0.0,
                passed=False,
                reason=f"invalid judge response: {exc}",
                metadata=metadata,
            )

        return GraderResult(
            grader_name=self.name,
            score=verdict.score,
            passed=verdict.passed,
            reason=verdict.reason,
            metadata={**metadata, "criterion_scores": verdict.criterion_scores},
        )
