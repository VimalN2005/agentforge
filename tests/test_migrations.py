"""Unit tests for trace schema version migrations."""

import pytest

from agentforge.models import (
    CURRENT_SCHEMA_VERSION,
    MigrationRegistry,
    SchemaMigrationError,
    migrate_trace_dict,
)


def test_default_migration_upgrades_legacy_0_9_payload() -> None:
    legacy = {"trace_id": "run_legacy_1", "type": "RUN_STARTED"}
    migrated = migrate_trace_dict(legacy)

    assert migrated["run_id"] == "run_legacy_1"
    assert "trace_id" not in migrated
    assert migrated["metadata"] == {}
    assert migrated["schema_version"] == CURRENT_SCHEMA_VERSION
    # Original input must not be mutated.
    assert "trace_id" in legacy


def test_migration_is_idempotent_at_target_version() -> None:
    current = {"schema_version": CURRENT_SCHEMA_VERSION, "run_id": "run_1", "metadata": {"env": "test"}}
    assert migrate_trace_dict(current) == current


def test_chained_multi_hop_migration() -> None:
    registry = MigrationRegistry()
    registry.register("1.0", "1.1", lambda d: {**d, "tags": []})
    registry.register("1.1", "2.0", lambda d: {**d, "v2": True})

    upgraded = registry.migrate({"schema_version": "1.0", "id": "run_1"}, target_version="2.0")
    assert upgraded == {"schema_version": "2.0", "id": "run_1", "tags": [], "v2": True}


def test_unknown_schema_version_raises_migration_error() -> None:
    with pytest.raises(SchemaMigrationError, match="No migration registered"):
        migrate_trace_dict({"schema_version": "99.0"})


def test_circular_migration_path_raises_error() -> None:
    registry = MigrationRegistry()
    registry.register("1.0", "1.1", lambda d: d)
    registry.register("1.1", "1.0", lambda d: d)

    with pytest.raises(SchemaMigrationError, match="Circular migration"):
        registry.migrate({"schema_version": "1.0"}, target_version="2.0")
