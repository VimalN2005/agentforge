"""Pytest plugin providing local-first AgentForge fixtures and gate helpers."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from agentforge.client import AgentForge
from agentforge.eval import (
    QualityGatePolicy,
    QualityGateResult,
    ReliabilityMetrics,
    RegressionReport,
    evaluate_quality_gate,
)
from agentforge.models import RecordingConfig


def pytest_configure(config: pytest.Config) -> None:
    """Register the ``agentforge`` marker for reliability evaluation tests."""
    config.addinivalue_line(
        "markers",
        "agentforge: mark test as an AgentForge reliability or evaluation check.",
    )


@pytest.fixture
def agentforge_forge(tmp_path: Path) -> Iterator[AgentForge]:
    """Provide an isolated SQLite-backed ``AgentForge`` client per test."""
    db_path = tmp_path / "agentforge_test.db"
    forge = AgentForge(
        project="pytest",
        db_path=db_path,
        config=RecordingConfig(),
    )
    try:
        yield forge
    finally:
        forge.close()


def assert_quality_gate(
    metrics: ReliabilityMetrics,
    policy: QualityGatePolicy | None = None,
    *,
    regression: RegressionReport | None = None,
) -> QualityGateResult:
    """Assert that ``metrics`` satisfy ``policy`` or fail the test clearly."""
    active_policy = policy or QualityGatePolicy()
    result = evaluate_quality_gate(metrics, active_policy, regression=regression)
    if not result.passed:
        details = "; ".join(result.violations)
        raise AssertionError(f"AgentForge quality gate failed: {details}")
    return result
