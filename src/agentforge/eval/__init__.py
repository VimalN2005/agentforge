"""Evaluation engine: deterministic graders, trajectory checks, and metrics."""

from agentforge.eval.graders import ContainsText, ExactMatch, JsonValid, RequiredFields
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
    "ReliabilityMetrics",
    "RequiredFields",
    "ToolSelectionAccuracy",
    "ToolSequenceMatch",
    "UnnecessaryToolCalls",
    "compute_reliability_metrics",
]
