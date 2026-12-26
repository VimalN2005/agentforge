"""Integration tests for the FastAPI trace viewer and ingestion API."""

from fastapi.testclient import TestClient

from agentforge.models import EventType, RunStatus
from agentforge.server import create_app
from agentforge.storage import SQLiteStorage


def test_health_and_full_trace_api_flow() -> None:
    storage = SQLiteStorage(":memory:")
    client = TestClient(create_app(storage=storage))
    try:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        proj = client.post("/projects", json={"name": "api-demo"}).json()
        assert client.get(f"/projects/{proj['id']}").status_code == 200

        r1 = client.post(
            "/runs",
            json={"project_id": proj["id"], "name": "run-ok", "status": RunStatus.COMPLETED.value},
        ).json()
        client.post(
            "/runs",
            json={"project_id": proj["id"], "name": "run-fail", "status": RunStatus.FAILED.value},
        )

        # Filtering and pagination
        completed = client.get("/runs", params={"project_id": proj["id"], "status": "COMPLETED"}).json()
        assert len(completed) == 1
        assert completed[0]["id"] == r1["id"]

        paged = client.get("/runs", params={"project_id": proj["id"], "limit": 1, "offset": 0}).json()
        assert len(paged) == 1

        # Idempotent event ingestion
        event_body = {
            "id": "evt_fixed_1",
            "run_id": r1["id"],
            "type": EventType.TOOL_STARTED.value,
            "name": "lookup",
            "payload": {"id": 42},
        }
        assert client.post("/events", json=event_body).status_code == 201
        assert client.post("/events", json=event_body).status_code == 201
        events = client.get(f"/runs/{r1['id']}/events").json()
        assert len(events) == 1
        assert events[0]["id"] == "evt_fixed_1"

        # Tool calls
        tc_resp = client.post(
            "/tool-calls",
            json={"run_id": r1["id"], "tool_name": "lookup", "status": "COMPLETED"},
        )
        assert tc_resp.status_code == 201
        tool_calls = client.get(f"/runs/{r1['id']}/tool-calls").json()
        assert len(tool_calls) == 1
        assert tool_calls[0]["tool_name"] == "lookup"

        # Missing resources return 404
        assert client.get("/runs/run_missing").status_code == 404
        assert client.get("/runs/run_missing/events").status_code == 404
        assert client.post("/events", json={**event_body, "run_id": "run_missing"}).status_code == 404
    finally:
        storage.close()


def test_optional_api_key_protects_endpoints_except_health() -> None:
    storage = SQLiteStorage(":memory:")
    client = TestClient(create_app(storage=storage, api_key="secret-token"))
    try:
        # Health stays open
        assert client.get("/health").status_code == 200

        # Missing or wrong API key rejected
        assert client.get("/runs").status_code == 401
        assert client.get("/runs", headers={"X-API-Key": "wrong"}).status_code == 401

        # Correct key succeeds
        ok = client.get("/runs", headers={"X-API-Key": "secret-token"})
        assert ok.status_code == 200
        assert ok.json() == []
    finally:
        storage.close()
