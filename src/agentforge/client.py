"""High-level Python SDK client for AgentForge execution capture."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agentforge.capture.recorder import RecordingStats, RunRecorder
from agentforge.interfaces import StorageBackend
from agentforge.models import (
    Event,
    Project,
    RecordingConfig,
    RecordingErrorPolicy,
    Run,
    RunStatus,
    ToolCall,
)
from agentforge.storage.sqlite import DEFAULT_DB_PATH, SQLiteStorage


class AgentForge:
    """Framework-agnostic entry point for capturing and inspecting agent runs."""

    def __init__(
        self,
        project: str = "default",
        *,
        storage: StorageBackend | None = None,
        db_path: str | Path = DEFAULT_DB_PATH,
        config: RecordingConfig | None = None,
    ) -> None:
        self._config = config or RecordingConfig()
        self._owns_storage = storage is None
        self._storage: StorageBackend = storage if storage is not None else SQLiteStorage(db_path=db_path)
        self.recording_stats = RecordingStats()
        self.project = self._init_project(project)

    def _init_project(self, name: str) -> Project:
        try:
            if isinstance(self._storage, SQLiteStorage):
                return self._storage.get_or_create_project(name)
            project = Project(name=name)
            return self._storage.save_project(project)
        except Exception as exc:  # noqa: BLE001
            self.recording_stats.last_error = f"{type(exc).__name__}: {exc}"
            if self._config.error_policy == RecordingErrorPolicy.FAIL_CLOSED:
                raise
            return Project(name=name)

    def start_run(
        self,
        name: str,
        *,
        input: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> RunRecorder:
        """Create a ``RunRecorder`` context manager bound to this project."""
        return RunRecorder(
            project_id=self.project.id,
            name=name,
            storage=self._storage,
            config=self._config,
            stats=self.recording_stats,
            input=input,
            metadata=metadata,
        )

    def get_run(self, run_id: str) -> Run | None:
        """Fetch a persisted run by ID."""
        return self._storage.get_run(run_id)

    def list_runs(
        self,
        *,
        status: RunStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Run]:
        """List runs belonging to this project."""
        return self._storage.list_runs(
            project_id=self.project.id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def list_events(self, run_id: str) -> list[Event]:
        """Return ordered events for ``run_id``."""
        return self._storage.list_events(run_id)

    def list_tool_calls(self, run_id: str) -> list[ToolCall]:
        """Return ordered tool calls for ``run_id``."""
        return self._storage.list_tool_calls(run_id)

    def close(self) -> None:
        """Release storage resources created by this client."""
        if self._owns_storage and isinstance(self._storage, SQLiteStorage):
            self._storage.close()
