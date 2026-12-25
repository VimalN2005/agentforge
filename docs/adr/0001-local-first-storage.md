# ADR 0001: Local-First Storage with SQLite

- **Status**: Accepted
- **Date**: 2026-12-25

## Context

AgentForge needs persistent storage for runs, nested events, tool calls, evaluations, and regression baselines. Developers adopting a reliability tool during local debugging or CI runs should not have to provision a database server or Redis just to capture their first trace.

At the same time, larger teams and hosted deployments will eventually need concurrent multi-writer persistence with PostgreSQL.

## Decision

1. Define a storage-agnostic `StorageBackend` interface (`src/agentforge/interfaces/storage.py`).
2. Ship **SQLite** (via SQLAlchemy 2.x) as the default v0.1 backend, stored locally (e.g. `.agentforge/agentforge.db` or `:memory:` for tests).
3. Design tables, indexes (`project_id`, `run_id`, `timestamp`), and Pydantic schemas so a **PostgreSQL** adapter can be added later without changing the core SDK or evaluation engine.
4. Keep **Redis** out of the MVP until distributed workers or concurrent ingestion benchmarks demonstrate a concrete need.

## Alternatives Considered

- **PostgreSQL-only from day one**: adds Docker/setup friction for first-time contributors and local Pytest workflows.
- **Flat JSON/JSONL files only**: simple to inspect, but poor queryability for filtering, pagination, and baseline comparisons across hundreds of runs.
- **Custom embedded store**: unnecessary maintenance burden compared to SQLite + SQLAlchemy.

## Consequences

- **Positive**: zero-config local DX, fast deterministic unit/integration tests, clean migration path via SQLAlchemy + Alembic.
- **Negative**: SQLite has limited concurrent write throughput under heavy multi-process ingestion; this will be documented in benchmarks and addressed by the PostgreSQL adapter when needed.
