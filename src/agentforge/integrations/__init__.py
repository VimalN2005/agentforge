"""Soft-dependency integration adapters for external reliability tools."""

from agentforge.integrations.agentvcr import (
    DEFAULT_SIDE_EFFECT_TOOLS,
    AgentVCRReplayAdapter,
    SideEffectBlockedError,
    is_agentvcr_available,
)
from agentforge.integrations.retrylab import (
    RetryLabFaultInjector,
    is_retrylab_available,
)

__all__ = [
    "DEFAULT_SIDE_EFFECT_TOOLS",
    "AgentVCRReplayAdapter",
    "RetryLabFaultInjector",
    "SideEffectBlockedError",
    "is_agentvcr_available",
    "is_retrylab_available",
]
