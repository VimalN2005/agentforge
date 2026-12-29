"""Unit tests for the optional LLM-as-a-Judge grader."""

import json

from agentforge.eval import JudgeConfig, LLMJudgeGrader
from agentforge.interfaces import Grader
from agentforge.models import Run


def test_llm_judge_valid_json_verdict_and_metadata() -> None:
    cfg = JudgeConfig(model="gpt-test", prompt_version="2.1", temperature=0.0)

    def fake_judge(prompt: str) -> str:
        assert "Where is my order?" in prompt
        return json.dumps(
            {
                "score": 0.9,
                "passed": True,
                "reason": "accurate and concise",
                "criterion_scores": {"correctness": 0.95},
            }
        )

    grader = LLMJudgeGrader(config=cfg, judge_fn=fake_judge)
    assert isinstance(grader, Grader)

    run = Run(project_id="p", name="support", input="Where is my order?", output="Delivered")
    result = grader.evaluate(run, expected="Delivered")

    assert result.passed is True
    assert result.score == 0.9
    assert result.metadata["judge_model"] == "gpt-test"
    assert result.metadata["prompt_version"] == "2.1"
    assert result.metadata["criterion_scores"] == {"correctness": 0.95}


def test_llm_judge_handles_malformed_response_safely() -> None:
    cfg = JudgeConfig(model="gpt-test")
    grader = LLMJudgeGrader(config=cfg, judge_fn=lambda _: "not-json")
    run = Run(project_id="p", name="bad", output="hi")

    result = grader.evaluate(run)
    assert result.passed is False
    assert result.score == 0.0
    assert "invalid judge response" in result.reason
