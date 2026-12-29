"""Soft-dependency adapter for RetryLab-compatible controlled fault injection.

Core AgentForge never hard-imports ``retrylab``. Use ``is_retrylab_available()``
to check optional installation status.
"""

from __future__ import annotations

import importlib.util
import time

from agentforge.chaos.errors import FaultType, InjectedFaultError
from agentforge.chaos.safety import ensure_safe_chaos_environment
from agentforge.chaos.schemas import ChaosScenario
from agentforge.interfaces import FaultContext


def is_retrylab_available() -> bool:
    """Return ``True`` if the optional ``retrylab`` package is importable."""
    return importlib.util.find_spec("retrylab") is not None


class RetryLabFaultInjector:
    """Controlled fault injector conforming to ``agentforge.interfaces.FaultInjector``."""

    def __init__(self, scenario: ChaosScenario, *, sleep_enabled: bool = False) -> None:
        self.scenario = scenario
        self._sleep_enabled = sleep_enabled
        self.injected_count = 0

    def should_inject(self, context: FaultContext) -> bool:
        ensure_safe_chaos_environment(context.environment, self.scenario.allowed_environments)
        if context.target != self.scenario.target:
            return False
        return context.attempt in self.scenario.fail_attempts

    def inject(self, context: FaultContext) -> None:
        ensure_safe_chaos_environment(context.environment, self.scenario.allowed_environments)
        if self._sleep_enabled and self.scenario.delay_ms > 0:
            time.sleep(self.scenario.delay_ms / 1000.0)

        self.injected_count += 1
        ft = self.scenario.fault_type
        detail = self.scenario.message or f"Injected {ft.value} on {context.target} (attempt {context.attempt})"

        if ft == FaultType.HTTP_429:
            raise InjectedFaultError(ft, detail, status_code=429)
        if ft == FaultType.HTTP_500:
            raise InjectedFaultError(ft, detail, status_code=500)
        if ft == FaultType.TIMEOUT:
            raise InjectedFaultError(ft, detail, status_code=504)
        if ft == FaultType.CONNECTION_ERROR:
            raise InjectedFaultError(ft, detail)
        if ft == FaultType.MALFORMED_OUTPUT:
            raise InjectedFaultError(ft, detail)
        raise InjectedFaultError(ft, detail)
