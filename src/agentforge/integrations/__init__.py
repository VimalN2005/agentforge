"""Soft-dependency integration adapters for external reliability tools."""

from agentforge.integrations.agentvcr import (
    DEFAULT_SIDE_EFFECT_TOOLS,
    AgentVCRReplayAdapter,
    SideEffectBlockedError,
    is_agentvcr_available,
)

__all__ = [
    "DEFAULT_SIDE_EFFECT_TOOLS",
    "AgentVCRReplayAdapter",
    "SideEffectBlockedError",
    "is_agentvcr_available",
]
