# Contributor Issue Backlog

Curated starter and advanced issues designed to onboard open-source contributors without requiring core refactors.

## Good First Issues

### 1. Add `TimeoutGrader`
- **Difficulty**: Good first issue
- **Module**: `src/agentforge/eval/graders.py`
- **Goal**: Score `1.0` when `run.duration_ms <= max_ms`, else `0.0`.
- **Acceptance Criteria**: conforms to `Grader` protocol, handles `duration_ms=None` cleanly, unit tests added.

### 2. Add `JsonSchemaGrader`
- **Difficulty**: Good first issue
- **Module**: `src/agentforge/eval/graders.py`
- **Goal**: Validate `run.output` against a JSON Schema dict (soft dependency on `jsonschema`).
- **Acceptance Criteria**: clear error reason listing schema violation path, unit tests added.

### 3. Add `agentforge runs show <run_id>` CLI command
- **Difficulty**: Good first issue
- **Module**: `src/agentforge/cli/app.py`
- **Goal**: Print full run metadata, error details, and ordered event tree in Rich format.
- **Acceptance Criteria**: `CliRunner` test for both found and missing run IDs.

## Medium

### 4. Add SQLite WAL mode toggle
- **Difficulty**: Medium
- **Module**: `src/agentforge/storage/sqlite.py`
- **Goal**: Enable optional `PRAGMA journal_mode=WAL` for file-backed SQLite databases and document benchmark impact.

### 5. Add multi-grader support to `agentforge evaluate`
- **Difficulty**: Medium
- **Module**: `src/agentforge/cli/app.py`
- **Goal**: Allow dataset cases to specify `grader: exact_match | contains_text | required_fields`.

## Advanced

### 6. Implement PostgreSQL `StorageBackend` adapter
- **Difficulty**: Advanced
- **Module**: `src/agentforge/storage/postgres.py`
- **Goal**: Satisfy the full `StorageBackend` protocol using SQLAlchemy + Alembic migrations without changing core SDK code.

### 7. Implement `what_if` counterfactual replay (v0.2)
- **Difficulty**: Advanced
- **Module**: `src/agentforge/integrations/agentvcr.py`
- **Goal**: Allow overriding a selected tool response during replay and diff the resulting trajectory against the original run.
