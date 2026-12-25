"""Integration tests for the local-first SQLiteStorage backend."""

from agentforge.interfaces import StorageBackend
from agentforge.models import Event, EventType, Project, Run, RunStatus, ToolCall
from agentforge.storage import SQLiteStorage


def test_sqlite_storage_conforms_to_protocol() -> None:
    storage = SQLiteStorage(":memory:")
    try:
        assert isinstance(storage, StorageBackend)
    finally:
        storage.close()


def test_project_run_and_filtering_pagination() -> None:
    storage = SQLiteStorage(":memory:")
    try:
        proj = storage.get_or_create_project("support-agent")
        same_proj = storage.get_or_create_project("support-agent")
        assert same_proj.id == proj.id

        r1 = storage.save_run(Run(project_id=proj.id, name="r1", status=RunStatus.COMPLETED))
        r2 = storage.save_run(Run(project_id=proj.id, name="r2", status=RunStatus.FAILED))
        storage.save_run(Run(project_id=proj.id, name="r3", status=RunStatus.COMPLETED))

        assert storage.get_run(r1.id) is not None
        assert len(storage.list_runs(project_id=proj.id, status=RunStatus.COMPLETED)) == 2
        assert len(storage.list_runs(project_id=proj.id, status=RunStatus.FAILED)) == 1
        assert storage.list_runs(project_id=proj.id, status=RunStatus.FAILED)[0].id == r2.id
        assert len(storage.list_runs(project_id=proj.id, limit=2, offset=0)) == 2
        assert len(storage.list_runs(project_id=proj.id, limit=2, offset=2)) == 1
    finally:
        storage.close()


def test_append_event_is_idempotent_by_event_id() -> None:
    storage = SQLiteStorage(":memory:")
    try:
        proj = storage.save_project(Project(name="idempotent-demo"))
        run = storage.save_run(Run(project_id=proj.id, name="demo"))

        evt = Event(run_id=run.id, type=EventType.RUN_STARTED, payload={"step": 1})
        storage.append_event(evt)
        storage.append_event(evt)  # Duplicate delivery

        events = storage.list_events(run.id)
        assert len(events) == 1
        assert events[0].id == evt.id
    finally:
        storage.close()


def test_tool_calls_round_trip() -> None:
    storage = SQLiteStorage(":memory:")
    try:
        proj = storage.save_project(Project(name="tool-demo"))
        run = storage.save_run(Run(project_id=proj.id, name="demo"))
        call = ToolCall(
            run_id=run.id,
            tool_name="lookup_order",
            input={"order_id": "ORD-1"},
            output={"status": "delivered"},
            status=RunStatus.COMPLETED,
            duration_ms=42.5,
        )
        storage.save_tool_call(call)

        calls = storage.list_tool_calls(run.id)
        assert len(calls) == 1
        assert calls[0].tool_name == "lookup_order"
        assert calls[0].output == {"status": "delivered"}
    finally:
        storage.close()
