"""Controlled chaos experiment runner measuring retries and recovery."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

from agentforge.chaos.errors import InjectedFaultError
from agentforge.chaos.safety import ensure_safe_chaos_environment
from agentforge.chaos.schemas import ChaosExperimentResult, ChaosScenario
from agentforge.interfaces import FaultContext, FaultInjector

T = TypeVar("T")


def run_chaos_experiment(
    scenario: ChaosScenario,
    operation: Callable[[int], T],
    *,
    injector: FaultInjector,
    environment: str = "test",
    run_id: str = "chaos_run",
) -> tuple[T | None, ChaosExperimentResult]:
    """Execute ``operation(attempt)`` under controlled fault injection and retries.

    Returns ``(result_or_none, ChaosExperimentResult)``. Always enforces the
    isolated environment safety guard before attempting injection.
    """
    ensure_safe_chaos_environment(environment, scenario.allowed_environments)

    start = time.monotonic()
    injected = 0
    last_error: str | None = None
    attempts_used = 0
    succeeded = False
    value: T | None = None

    for attempt in range(1, scenario.policy.max_attempts + 1):
        attempts_used = attempt
        context = FaultContext(
            run_id=run_id,
            target=scenario.target,
            attempt=attempt,
            environment=environment,
        )
        try:
            if injector.should_inject(context):
                injected += 1
                injector.inject(context)
            value = operation(attempt)
            succeeded = True
            last_error = None
            break
        except InjectedFaultError as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        except Exception as exc:  # noqa: BLE001
            last_error = f"{type(exc).__name__}: {exc}"

    elapsed_ms = round((time.monotonic() - start) * 1000.0, 3)
    report = ChaosExperimentResult(
        scenario_name=scenario.name,
        target=scenario.target,
        fault_type=scenario.fault_type,
        total_attempts=attempts_used,
        retry_count=max(0, attempts_used - 1),
        injected_faults=injected,
        recovered=succeeded and injected > 0,
        task_succeeded=succeeded,
        added_latency_ms=elapsed_ms,
        final_error=last_error,
    )
    return value, report
