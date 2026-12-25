"""Storage backend contract for persisting AgentForge traces."""

from typing import Protocol, runtime_checkable

from agentforge.models import Event, Project, Run, RunStatus, ToolCall


@runtime_checkable
class StorageBackend(Protocol):
    """Protocol implemented by trace storage adapters (SQLite, PostgreSQL, etc.)."""

    def save_project(self, project: Project) -> Project:
        """Persist or update a project record."""
        ...

    def get_project(self, project_id: str) -> Project | None:
        """Return a project by ID, or ``None`` if not found."""
        ...

    def save_run(self, run: Run) -> Run:
        """Persist or update an agent run."""
        ...

    def get_run(self, run_id: str) -> Run | None:
        """Return a run by ID, or ``None`` if not found."""
        ...

    def list_runs(
        self,
        project_id: str | None = None,
        status: RunStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Run]:
        """List runs with optional filtering and pagination."""
        ...

    def append_event(self, event: Event) -> Event:
        """Persist a single event idempotently by ``event.id``."""
        ...

    def list_events(self, run_id: str) -> list[Event]:
        """Return ordered events belonging to ``run_id``."""
        ...

    def save_tool_call(self, tool_call: ToolCall) -> ToolCall:
        """Persist or update a structured tool call record."""
        ...

    def list_tool_calls(self, run_id: str) -> list[ToolCall]:
        """Return ordered tool calls belonging to ``run_id``."""
        ...
