"""FastAPI application factory for viewing and ingesting AgentForge traces."""

from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, status

from agentforge import __version__
from agentforge.interfaces import StorageBackend
from agentforge.models import Event, Project, Run, RunStatus, ToolCall
from agentforge.server.auth import build_api_key_dependency
from agentforge.storage.sqlite import DEFAULT_DB_PATH, SQLiteStorage


def create_app(
    *,
    storage: StorageBackend | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
    api_key: str | None = None,
) -> FastAPI:
    """Create a FastAPI trace viewer and ingestion service.

    Parameters
    ----------
    storage:
        Optional custom ``StorageBackend`` implementation. Defaults to local
        ``SQLiteStorage`` at ``db_path``.
    db_path:
        Path for SQLite storage when ``storage`` is not supplied.
    api_key:
        Optional API key protecting all endpoints except ``/health``.
    """
    backend: StorageBackend = storage if storage is not None else SQLiteStorage(db_path=db_path)
    verify_auth = build_api_key_dependency(api_key)

    app = FastAPI(
        title="AgentForge Trace API",
        version=__version__,
        description="Local-first trace viewer and event ingestion API for AI agent executions.",
    )
    app.state.storage = backend

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.post(
        "/projects",
        response_model=Project,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(verify_auth)],
        tags=["projects"],
    )
    def create_project(project: Project) -> Project:
        return backend.save_project(project)

    @app.get(
        "/projects/{project_id}",
        response_model=Project,
        dependencies=[Depends(verify_auth)],
        tags=["projects"],
    )
    def get_project(project_id: str) -> Project:
        found = backend.get_project(project_id)
        if found is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        return found

    @app.post(
        "/runs",
        response_model=Run,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(verify_auth)],
        tags=["runs"],
    )
    def create_run(run: Run) -> Run:
        return backend.save_run(run)

    @app.get(
        "/runs",
        response_model=list[Run],
        dependencies=[Depends(verify_auth)],
        tags=["runs"],
    )
    def list_runs(
        project_id: str | None = Query(default=None),
        run_status: RunStatus | None = Query(default=None, alias="status"),
        limit: int = Query(default=50, ge=1, le=500),
        offset: int = Query(default=0, ge=0),
    ) -> list[Run]:
        return backend.list_runs(
            project_id=project_id,
            status=run_status,
            limit=limit,
            offset=offset,
        )

    @app.get(
        "/runs/{run_id}",
        response_model=Run,
        dependencies=[Depends(verify_auth)],
        tags=["runs"],
    )
    def get_run(run_id: str) -> Run:
        found = backend.get_run(run_id)
        if found is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
        return found

    @app.post(
        "/events",
        response_model=Event,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(verify_auth)],
        tags=["events"],
    )
    def ingest_event(event: Event) -> Event:
        if backend.get_run(event.run_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
        return backend.append_event(event)

    @app.get(
        "/runs/{run_id}/events",
        response_model=list[Event],
        dependencies=[Depends(verify_auth)],
        tags=["events"],
    )
    def list_run_events(run_id: str) -> list[Event]:
        if backend.get_run(run_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
        return backend.list_events(run_id)

    @app.post(
        "/tool-calls",
        response_model=ToolCall,
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(verify_auth)],
        tags=["tool-calls"],
    )
    def record_tool_call(tool_call: ToolCall) -> ToolCall:
        if backend.get_run(tool_call.run_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
        return backend.save_tool_call(tool_call)

    @app.get(
        "/runs/{run_id}/tool-calls",
        response_model=list[ToolCall],
        dependencies=[Depends(verify_auth)],
        tags=["tool-calls"],
    )
    def list_run_tool_calls(run_id: str) -> list[ToolCall]:
        if backend.get_run(run_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
        return backend.list_tool_calls(run_id)

    return app
