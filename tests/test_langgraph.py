"""Unit tests for the soft-dependency LangGraph trace adapter."""

import pytest

from agentforge import AgentForge
from agentforge.integrations import LangGraphTraceAdapter, is_langgraph_available
from agentforge.models import EventType, RunStatus


class _FakeGraph:
    def invoke(self, state: dict) -> dict:
        return {"answer": f"echo:{state['question']}"}


def test_langgraph_adapter_invoke_and_trace_node() -> None:
    assert isinstance(is_langgraph_available(), bool)

    forge = AgentForge(project="langgraph-demo", db_path=":memory:")
    try:
        adapter = LangGraphTraceAdapter(forge)
        output, run = adapter.invoke(_FakeGraph(), {"question": "hi"}, run_name="support-graph")
        assert output == {"answer": "echo:hi"}
        assert run.status == RunStatus.COMPLETED
        assert run.metadata["framework"] == "langgraph"

        wrapped = adapter.trace_node("lookup", lambda s: {"order": s["id"]})
        assert wrapped({"id": "ORD-1"}) == {"order": "ORD-1"}

        failing = adapter.trace_node("broken", lambda _: (_ for _ in ()).throw(RuntimeError("boom")))
        with pytest.raises(RuntimeError, match="boom"):
            failing({"id": "ORD-2"})

        runs = forge.list_runs()
        assert len(runs) == 3
        failed_run = [r for r in runs if r.status == RunStatus.FAILED][0]
        event_types = [e.type for e in forge.list_events(failed_run.id)]
        assert EventType.TOOL_FAILED in event_types
    finally:
        forge.close()
