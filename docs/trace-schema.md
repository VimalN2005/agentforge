# Trace Schema Reference (`v1.0`)

AgentForge represents every agent execution as a structured, versioned trace composed of four core entities defined in [`src/agentforge/models/trace.py`](../src/agentforge/models/trace.py).

## Entities

| Entity | Key Fields | Purpose |
| --- | --- | --- |
| `Project` | `id`, `name`, `description`, `created_at` | Logical container grouping related runs |
| `Run` | `id`, `project_id`, `name`, `schema_version`, `status`, `input`, `output`, `error`, `token_usage`, `duration_ms`, `started_at`, `ended_at`, `metadata` | Top-level agent execution |
| `Event` | `id`, `run_id`, `parent_id`, `schema_version`, `type`, `name`, `timestamp`, `duration_ms`, `payload`, `token_usage`, `error`, `metadata` | Atomic occurrence inside a run |
| `ToolCall` | `id`, `run_id`, `event_id`, `tool_name`, `input`, `output`, `status`, `attempt`, `duration_ms`, `error`, `started_at`, `ended_at`, `metadata` | Structured record of a tool invocation |

## Run Statuses

`PENDING` · `RUNNING` · `COMPLETED` · `FAILED` · `CANCELLED`

## Event Types

`RUN_STARTED` · `LLM_REQUEST` · `LLM_RESPONSE` · `TOOL_STARTED` · `TOOL_COMPLETED` · `TOOL_FAILED` · `RETRY` · `EXCEPTION` · `RUN_COMPLETED` · `RUN_FAILED`

## Invariants

- **UTC timestamps**: naive timestamps are assumed UTC; non-UTC aware timestamps are converted to UTC.
- **Monotonic durations**: `RunRecorder` calculates `duration_ms` via `time.monotonic()` to avoid wall-clock skew.
- **Idempotent ingestion**: `StorageBackend.append_event()` and `POST /events` deduplicate by `event.id`.
- **Parent-child nesting**: non-root events link via `parent_id` to form a replayable execution tree.
- **Non-negative metrics**: `prompt_tokens`, `completion_tokens`, `total_tokens`, `cost_usd`, and `duration_ms` are validated `>= 0`.

## Versioning & Migration Strategy

Every `Run` and `Event` carries an explicit `schema_version` (`CURRENT_SCHEMA_VERSION = "1.0"`). When schemas evolve:

1. Bump `CURRENT_SCHEMA_VERSION` in `src/agentforge/models/config.py`.
2. Register a forward step in [`src/agentforge/models/migrations.py`](../src/agentforge/models/migrations.py) using `default_registry.register(old, new, fn)`.
3. Upgrade legacy payloads on read with `migrate_trace_dict(raw_dict)` so historical traces remain readable.

The built-in compatibility migration `"0.9" -> "1.0"` normalizes legacy `trace_id` keys to `run_id` and initializes missing `metadata` dictionaries.
