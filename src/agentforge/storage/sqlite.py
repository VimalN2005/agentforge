"""SQLite implementation of the AgentForge StorageBackend protocol."""

from __future__ import annotations

import threading
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from agentforge.models import (
    ErrorInfo,
    Event,
    EventType,
    Project,
    Run,
    RunStatus,
    TokenUsage,
    ToolCall,
)
from agentforge.storage.tables import Base, EventRow, ProjectRow, RunRow, ToolCallRow

DEFAULT_DB_PATH = ".agentforge/agentforge.db"


def _dump_optional(model: ErrorInfo | TokenUsage | None) -> dict | None:
    return model.model_dump(mode="json") if model is not None else None


def _row_to_project(row: ProjectRow) -> Project:
    return Project(
        id=row.id,
        name=row.name,
        description=row.description,
        created_at=row.created_at,
    )


def _row_to_run(row: RunRow) -> Run:
    return Run(
        id=row.id,
        project_id=row.project_id,
        name=row.name,
        schema_version=row.schema_version,
        status=RunStatus(row.status),
        input=row.input,
        output=row.output,
        error=ErrorInfo.model_validate(row.error) if row.error is not None else None,
        token_usage=TokenUsage.model_validate(row.token_usage) if row.token_usage is not None else None,
        duration_ms=row.duration_ms,
        started_at=row.started_at,
        ended_at=row.ended_at,
        metadata=row.metadata_json or {},
    )


def _row_to_event(row: EventRow) -> Event:
    return Event(
        id=row.id,
        run_id=row.run_id,
        parent_id=row.parent_id,
        schema_version=row.schema_version,
        type=EventType(row.type),
        name=row.name,
        timestamp=row.timestamp,
        duration_ms=row.duration_ms,
        payload=row.payload or {},
        token_usage=TokenUsage.model_validate(row.token_usage) if row.token_usage is not None else None,
        error=ErrorInfo.model_validate(row.error) if row.error is not None else None,
        metadata=row.metadata_json or {},
    )


def _row_to_tool_call(row: ToolCallRow) -> ToolCall:
    return ToolCall(
        id=row.id,
        run_id=row.run_id,
        event_id=row.event_id,
        tool_name=row.tool_name,
        input=row.input,
        output=row.output,
        status=RunStatus(row.status),
        attempt=row.attempt,
        duration_ms=row.duration_ms,
        error=ErrorInfo.model_validate(row.error) if row.error is not None else None,
        started_at=row.started_at,
        ended_at=row.ended_at,
        metadata=row.metadata_json or {},
    )


class SQLiteStorage:
    """Local-first SQLite backend conforming to ``StorageBackend``.

    Supports file-backed databases (default ``.agentforge/agentforge.db``) as
    well as ``":memory:"`` for isolated unit and integration tests.
    """

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self._db_path = str(db_path)
        self._lock = threading.RLock()
        self._engine: Engine = self._build_engine(self._db_path)
        self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)
        Base.metadata.create_all(self._engine)

    @staticmethod
    def _build_engine(db_path: str) -> Engine:
        if db_path == ":memory:":
            return create_engine(
                "sqlite:///:memory:",
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )
        resolved = Path(db_path)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        return create_engine(
            f"sqlite:///{resolved.as_posix()}",
            connect_args={"check_same_thread": False},
        )

    def close(self) -> None:
        """Dispose the underlying SQLAlchemy engine and connections."""
        self._engine.dispose()

    def _session(self) -> Session:
        return self._session_factory()

    def save_project(self, project: Project) -> Project:
        with self._session() as session:
            existing = session.get(ProjectRow, project.id)
            if existing is None:
                session.add(
                    ProjectRow(
                        id=project.id,
                        name=project.name,
                        description=project.description,
                        created_at=project.created_at,
                    )
                )
            else:
                existing.name = project.name
                existing.description = project.description
            session.commit()
        return project

    def get_project(self, project_id: str) -> Project | None:
        with self._session() as session:
            row = session.get(ProjectRow, project_id)
            return _row_to_project(row) if row is not None else None

    def get_or_create_project(self, name: str, description: str | None = None) -> Project:
        with self._session() as session:
            row = session.execute(select(ProjectRow).where(ProjectRow.name == name)).scalar_one_or_none()
            if row is not None:
                return _row_to_project(row)
            project = Project(name=name, description=description)
            session.add(
                ProjectRow(
                    id=project.id,
                    name=project.name,
                    description=project.description,
                    created_at=project.created_at,
                )
            )
            session.commit()
            return project

    def save_run(self, run: Run) -> Run:
        with self._lock, self._session() as session:
            row = session.get(RunRow, run.id)
            if row is None:
                session.add(
                    RunRow(
                        id=run.id,
                        project_id=run.project_id,
                        name=run.name,
                        schema_version=run.schema_version,
                        status=run.status.value,
                        input=run.input,
                        output=run.output,
                        error=_dump_optional(run.error),
                        token_usage=_dump_optional(run.token_usage),
                        duration_ms=run.duration_ms,
                        started_at=run.started_at,
                        ended_at=run.ended_at,
                        metadata_json=run.metadata,
                    )
                )
            else:
                row.name = run.name
                row.schema_version = run.schema_version
                row.status = run.status.value
                row.input = run.input
                row.output = run.output
                row.error = _dump_optional(run.error)
                row.token_usage = _dump_optional(run.token_usage)
                row.duration_ms = run.duration_ms
                row.started_at = run.started_at
                row.ended_at = run.ended_at
                row.metadata_json = run.metadata
            session.commit()
        return run

    def get_run(self, run_id: str) -> Run | None:
        with self._session() as session:
            row = session.get(RunRow, run_id)
            return _row_to_run(row) if row is not None else None

    def list_runs(
        self,
        project_id: str | None = None,
        status: RunStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Run]:
        stmt = select(RunRow)
        if project_id is not None:
            stmt = stmt.where(RunRow.project_id == project_id)
        if status is not None:
            stmt = stmt.where(RunRow.status == status.value)
        stmt = stmt.order_by(RunRow.started_at.desc()).limit(limit).offset(offset)
        with self._session() as session:
            rows = session.execute(stmt).scalars().all()
            return [_row_to_run(row) for row in rows]

    def append_event(self, event: Event) -> Event:
        """Persist an event idempotently by ``event.id``."""
        with self._lock, self._session() as session:
            existing = session.get(EventRow, event.id)
            if existing is not None:
                return _row_to_event(existing)
            session.add(
                EventRow(
                    id=event.id,
                    run_id=event.run_id,
                    parent_id=event.parent_id,
                    schema_version=event.schema_version,
                    type=event.type.value,
                    name=event.name,
                    timestamp=event.timestamp,
                    duration_ms=event.duration_ms,
                    payload=event.payload,
                    token_usage=_dump_optional(event.token_usage),
                    error=_dump_optional(event.error),
                    metadata_json=event.metadata,
                )
            )
            session.commit()
        return event

    def list_events(self, run_id: str) -> list[Event]:
        stmt = select(EventRow).where(EventRow.run_id == run_id).order_by(EventRow.timestamp.asc(), EventRow.id.asc())
        with self._session() as session:
            rows = session.execute(stmt).scalars().all()
            return [_row_to_event(row) for row in rows]

    def save_tool_call(self, tool_call: ToolCall) -> ToolCall:
        with self._lock, self._session() as session:
            row = session.get(ToolCallRow, tool_call.id)
            if row is None:
                session.add(
                    ToolCallRow(
                        id=tool_call.id,
                        run_id=tool_call.run_id,
                        event_id=tool_call.event_id,
                        tool_name=tool_call.tool_name,
                        input=tool_call.input,
                        output=tool_call.output,
                        status=tool_call.status.value,
                        attempt=tool_call.attempt,
                        duration_ms=tool_call.duration_ms,
                        error=_dump_optional(tool_call.error),
                        started_at=tool_call.started_at,
                        ended_at=tool_call.ended_at,
                        metadata_json=tool_call.metadata,
                    )
                )
            else:
                row.output = tool_call.output
                row.status = tool_call.status.value
                row.attempt = tool_call.attempt
                row.duration_ms = tool_call.duration_ms
                row.error = _dump_optional(tool_call.error)
                row.ended_at = tool_call.ended_at
                row.metadata_json = tool_call.metadata
            session.commit()
        return tool_call

    def list_tool_calls(self, run_id: str) -> list[ToolCall]:
        stmt = (
            select(ToolCallRow)
            .where(ToolCallRow.run_id == run_id)
            .order_by(ToolCallRow.started_at.asc(), ToolCallRow.id.asc())
        )
        with self._session() as session:
            rows = session.execute(stmt).scalars().all()
            return [_row_to_tool_call(row) for row in rows]
