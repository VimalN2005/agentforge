"""Forward-compatible trace schema migration registry.

Allows older persisted trace dictionaries to be upgraded to
``CURRENT_SCHEMA_VERSION`` without breaking historical reads.
"""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from typing import Any

from agentforge.models.config import CURRENT_SCHEMA_VERSION

MigrationFn = Callable[[dict[str, Any]], dict[str, Any]]


class SchemaMigrationError(ValueError):
    """Raised when a trace dictionary cannot be migrated to the target version."""


class MigrationRegistry:
    """Directed step registry mapping ``from_version -> (to_version, fn)``."""

    def __init__(self) -> None:
        self._steps: dict[str, tuple[str, MigrationFn]] = {}

    def register(self, from_version: str, to_version: str, handler: MigrationFn) -> None:
        """Register a migration function between two schema versions."""
        if from_version == to_version:
            raise ValueError("from_version and to_version must differ")
        self._steps[from_version] = (to_version, handler)

    def migrate(
        self,
        data: dict[str, Any],
        *,
        target_version: str = CURRENT_SCHEMA_VERSION,
    ) -> dict[str, Any]:
        """Upgrade a trace payload dict to ``target_version`` without mutating input."""
        current_data = deepcopy(data)
        version = str(current_data.get("schema_version") or "0.9")
        visited: set[str] = set()

        while version != target_version:
            if version in visited:
                raise SchemaMigrationError(f"Circular migration path detected at version {version!r}")
            visited.add(version)
            step = self._steps.get(version)
            if step is None:
                raise SchemaMigrationError(
                    f"No migration registered from schema version {version!r} to {target_version!r}"
                )
            next_version, handler = step
            current_data = handler(current_data)
            current_data["schema_version"] = next_version
            version = next_version

        current_data["schema_version"] = target_version
        return current_data


def _migrate_0_9_to_1_0(data: dict[str, Any]) -> dict[str, Any]:
    """Compatibility migration for legacy pre-1.0 event/run dicts."""
    if "run_id" not in data and "trace_id" in data:
        data["run_id"] = data.pop("trace_id")
    if "metadata" not in data or data["metadata"] is None:
        data["metadata"] = {}
    return data


default_registry = MigrationRegistry()
default_registry.register("0.9", "1.0", _migrate_0_9_to_1_0)


def migrate_trace_dict(
    data: dict[str, Any],
    *,
    target_version: str = CURRENT_SCHEMA_VERSION,
) -> dict[str, Any]:
    """Migrate a trace dict using the default AgentForge migration registry."""
    return default_registry.migrate(data, target_version=target_version)
