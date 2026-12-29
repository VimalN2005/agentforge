"""Unit and integration tests for chaos safety, RetryLab adapter, and recovery."""

import pytest

from agentforge.chaos import (
    ChaosScenario,
    FaultType,
    RetryPolicy,
    UnsafeChaosEnvironmentError,
    ensure_safe_chaos_environment,
    run_chaos_experiment,
)
from agentforge.integrations import RetryLabFaultInjector, is_retrylab_available
from agentforge.interfaces import FaultInjector


def test_chaos_safety_blocks_production_and_unknown_environments() -> None:
    ensure_safe_chaos_environment("test")
    ensure_safe_chaos_environment("ci")

    with pytest.raises(UnsafeChaosEnvironmentError):
        ensure_safe_chaos_environment("production")

    with pytest.raises(UnsafeChaosEnvironmentError):
        ensure_safe_chaos_environment("staging")


def test_retrylab_adapter_conforms_to_protocol_and_recovers_after_retry() -> None:
    assert isinstance(is_retrylab_available(), bool)

    scenario = ChaosScenario(
        name="payment-timeout",
        target="payment_tool",
        fault_type=FaultType.TIMEOUT,
        fail_attempts=[1, 2],
        policy=RetryPolicy(max_attempts=3),
    )
    injector = RetryLabFaultInjector(scenario)
    assert isinstance(injector, FaultInjector)

    value, report = run_chaos_experiment(
        scenario,
        lambda attempt: f"paid-on-attempt-{attempt}",
        injector=injector,
        environment="test",
    )

    assert value == "paid-on-attempt-3"
    assert report.task_succeeded is True
    assert report.recovered is True
    assert report.total_attempts == 3
    assert report.retry_count == 2
    assert report.injected_faults == 2
    assert report.final_error is None


def test_chaos_experiment_reports_unrecovered_failure() -> None:
    scenario = ChaosScenario(
        name="rate-limit-exhausted",
        target="llm_api",
        fault_type=FaultType.HTTP_429,
        fail_attempts=[1, 2],
        policy=RetryPolicy(max_attempts=2),
    )
    injector = RetryLabFaultInjector(scenario)

    value, report = run_chaos_experiment(
        scenario,
        lambda _: "ok",
        injector=injector,
        environment="ci",
    )

    assert value is None
    assert report.task_succeeded is False
    assert report.recovered is False
    assert report.injected_faults == 2
    assert report.final_error is not None
    assert "429" in report.final_error or "http_429" in report.final_error
