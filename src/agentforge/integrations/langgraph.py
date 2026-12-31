"""Soft-dependency adapter for tracing LangGraph node and tool executions.

Core AgentForge never hard-imports ``langgraph``. Wrap any graph/node callable
with ``LangGraphTraceAdapter`` to capture structured runs and tool events using
the standard ``AgentForge`` SDK.
"""

from __future__ import annotations

import importlib.util
from collections.abc import Callable
from typing import Any

from agentforge.client import AgentForge
from agentforge.models import ErrorInfo, EventType, Run, RunStatus


def is_langgraph_available() -> bool:
    """Return ``True`` if the optional ``langgraph`` package is importable."""
    return importlib.util.find_spec("langgraph") is not None


class LangGraphTraceAdapter:
    """Framework-agnostic wrapper capturing LangGraph ``invoke()`` runs."""

    def __init__(self, forge: AgentForge) -> None:
        self._forge = forge

    def invoke(
        self,
        graph: Any,
        input_state: Any,
        *,
        run_name: str = "langgraph-run",
        metadata: dict[str, Any] | None = None,
    ) -> tuple[Any, Run]:
        """Invoke a LangGraph-compatible object (with ``.invoke(state)``) and trace it."""
        merged_meta = {
            "framework": "langgraph",
            "langgraph_available": is_langgraph_available(),
            **(metadata or {}),
        }
        with self._forge.start_run(name=run_name, input=input_state, metadata=merged_meta) as rec:
            output = graph.invoke(input_state)
            rec.set_output(output)
        return output, rec.run

    def trace_node(
        self,
        node_name: str,
        node_fn: Callable[[Any], Any],
    ) -> Callable[[Any], Any]:
        """Return a wrapped node callable that records start/end events."""

        def _wrapped(state: Any) -> Any:
            with self._forge.start_run(
                name=node_name,
                input=state,
                metadata={"framework": "langgraph", "node": node_name},
            ) as rec:
                rec.record_event(EventType.TOOL_STARTED, name=node_name, payload={"input": state})
                try:
                    result = node_fn(state)
                except Exception as exc:
                    rec.record_event(
                        EventType.TOOL_FAILED,
                        name=node_name,
                        error=ErrorInfo(error_type=type(exc).__name__, message=str(exc)),
                    )
                    raise
                rec.record_event(EventType.TOOL_COMPLETED, name=node_name, payload={"output": result})
                rec.set_output(result)
                return result

        return _wrapped
