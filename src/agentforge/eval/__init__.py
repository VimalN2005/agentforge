"""Evaluation engine: deterministic graders, trajectory checks, and metrics."""

from agentforge.eval.graders import ContainsText, ExactMatch, JsonValid, RequiredFields
from agentforge.eval.judge import LLMJudgeGrader
from agentforge.eval.judge_schema import JudgeConfig, JudgeVerdict
from agentforge.eval.metrics import ReliabilityMetrics, compute_reliability_metrics
from agentforge.eval.trajectory import (
    ToolSelectionAccuracy,
    ToolSequenceMatch,
    UnnecessaryToolCalls,
)

__all__ = [
    "ContainsText",
    "ExactMatch",
    "JsonValid",
    "JudgeConfig",
    "JudgeVerdict",
    "LLMJudgeGrader",
    "ReliabilityMetrics",
    "RequiredFields",
    "ToolSelectionAccuracy",
    "ToolSequenceMatch",
    "UnnecessaryToolCalls",
    "compute_reliability_metrics",
]
