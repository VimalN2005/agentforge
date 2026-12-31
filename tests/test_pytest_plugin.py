"""Tests for the AgentForge pytest plugin fixture and quality gate assertion."""

import pytest

from agentforge.eval import QualityGatePolicy, ReliabilityMetrics, compute_reliability_metrics
from agentforge.pytest_plugin import assert_quality_gate


@pytest.mark.agentforge
def test_agentforge_forge_fixture_captures_and_passes_gate(agentforge_forge) -> None:
    with agentforge_forge.start_run(name="plugin-demo", input={"q": "ping"}) as rec:
        rec.record_tool_call("echo", input={"msg": "ping"}, output={"msg": "pong"})
        rec.set_output("pong")

    runs = agentforge_forge.list_runs()
    assert len(runs) == 1
    metrics = compute_reliability_metrics(runs)
    result = assert_quality_gate(metrics, QualityGatePolicy(min_success_rate=1.0, max_failure_rate=0.0))
    assert result.passed is True


def test_assert_quality_gate_raises_on_violation() -> None:
    bad = ReliabilityMetrics(task_success_rate=0.5, failure_rate=0.5)
    with pytest.raises(AssertionError, match="AgentForge quality gate failed"):
        assert_quality_gate(bad, QualityGatePolicy(min_success_rate=0.9, max_failure_rate=0.05))
