# Architecture

AgentForge is organized as a **single Python package** (`src/agentforge/`) during v0.1 so module boundaries can stabilize before extracting separate packages (`agentforge-core`, `agentforge-eval`, `agentforge-chaos`, etc.).

## Layered Design

```text
User's AI Agent (custom Python / LangGraph adapter)
        │
        ▼
  AgentForge SDK (capture runs, steps, tool calls, timings, errors)
        │
        ▼
  Execution Collector (validate versioned Pydantic schemas -> persist)
        │
        ▼
  StorageBackend (SQLite first; PostgreSQL later)
   ├── ReplayAdapter     -> agentforge.integrations.agentvcr (soft dep)
   ├── FaultInjector     -> agentforge.integrations.retrylab (soft dep)
   ├── Grader            -> deterministic graders, trajectory, optional LLM judge
   └── Regression / Gate -> baseline vs current -> JSON/HTML reports & CI exit code
```

## Key Architectural Decisions

### 1. Single Package First
Early multi-package monorepos slow down iteration and add packaging overhead. AgentForge starts as `agentforge` with clean internal subpackages:

- `agentforge.models` — versioned Pydantic trace schemas, enums, recording policies
- `agentforge.interfaces` — abstract contracts (`StorageBackend`, `Grader`, `FaultInjector`, `ReplayAdapter`)
- `agentforge.capture` *(upcoming)* — recorder, context management, redaction
- `agentforge.storage` *(upcoming)* — SQLite backend & migrations
- `agentforge.eval` *(upcoming)* — deterministic graders, trajectory metrics, regression
- `agentforge.integrations` *(upcoming)* — soft-dependency adapters for AgentVCR, RetryLab, LangGraph, OpenTelemetry
- `agentforge.cli` *(upcoming)* — Typer + Rich commands

### 2. Soft-Dependency Adapter Pattern
`AgentVCR` and `RetryLab` are **optional integrations**, not hard runtime dependencies. Core AgentForge depends only on `pydantic` and `sqlalchemy`. Adapters translate between AgentForge's versioned trace schema and external tool APIs.

### 3. Framework-Agnostic Core
The core never imports LangGraph, CrewAI, or any specific LLM SDK. Users can instrument any Python agent directly with generic lifecycle APIs.

### 4. MVP Boundaries (v0.1 vs v0.2)
- **Replay**: `playback` (recorded outputs, side effects blocked) and `re_execute` (live execution of allowed steps) are in v0.1. `what_if` counterfactual replay is deferred to v0.2.
- **UI**: CLI + HTML/JSON reports are in v0.1. A web dashboard is deferred to v0.2.

### 5. Safety & Resilience Semantics
- **Recording failure policy**: defaults to `fail_open` so storage outages do not crash the user's agent, while exposing dropped-event counts explicitly.
- **Replay safety**: `block_side_effects=True` by default during playback.
- **Schema versioning**: every `Run` and `Event` includes `schema_version` (currently `"1.0"`) for forward-compatible migrations.

## Architecture Decision Records

- [0001 — Local-First Storage with SQLite](docs/adr/0001-local-first-storage.md)
