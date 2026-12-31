"""Soft-dependency integration adapters for external reliability tools."""

from agentforge.integrations.agentvcr import (
    DEFAULT_SIDE_EFFECT_TOOLS,
    AgentVCRReplayAdapter,
    SideEffectBlockedError,
    is_agentvcr_available,
)
from agentforge.integrations.langgraph import (
    LangGraphTraceAdapter,
    is_langgraph_available,
)
from agentforge.integrations.retrylab import (
    RetryLabFaultInjector,
    is_retrylab_available,
)

__all__ = [
    "DEFAULT_SIDE_EFFECT_TOOLS",
    "AgentVCRReplayAdapter",
    "LangGraphTraceAdapter",
    "RetryLabFaultInjector",
    "SideEffectBlockedError",
    "is_agentvcr_available",
    "is_langgraph_available",
    "is_retrylab_available",
]
