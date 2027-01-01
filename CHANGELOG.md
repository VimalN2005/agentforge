# Changelog

All notable changes to AgentForge are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased] — `0.1.0.dev0`

### Added
- **Models & Migrations**: versioned Pydantic trace schemas (`Project`, `Run`, `Event`, `ToolCall`, `TokenUsage`, `ErrorInfo`) and forward-compatible `MigrationRegistry` (`0.9 -> 1.0`).
- **Interfaces**: `runtime_checkable` contracts for `StorageBackend`, `Grader`, `FaultInjector`, and `ReplayAdapter`.
- **Capture SDK**: `AgentForge` client, `RunRecorder` context manager with monotonic durations, secret redaction, payload truncation guard, and `fail_open`/`fail_closed` recording policy.
- **Storage**: local-first `SQLiteStorage` via SQLAlchemy 2.x with indexed tables, filtering, pagination, and idempotent event ingestion.
- **Server**: optional FastAPI trace viewer & ingestion API with constant-time `X-API-Key` authentication.
- **Replay & Integrations**: replay diff engine, trace summary helper, and soft-dependency adapters for `AgentVCR`, `RetryLab`, `LangGraph`, and `OpenTelemetry`.
- **Evaluation & Quality Gate**: deterministic graders, trajectory graders, optional `LLMJudgeGrader`, explicit reliability metrics (`CANCELLED` exclusion documented), baseline regression comparator, and CI quality gate.
- **Chaos Engine**: `ChaosScenario` schemas, isolated environment safety guard, and experiment runner.
- **Reporting, CLI & CI**: JSON & XSS-safe HTML report generators, Typer/Rich CLI (`init`, `version`, `runs list`, `replay`, `report`, `compare`, `chaos run`, `evaluate`), Pytest plugin, end-to-end demo script, and GitHub Actions matrix workflow.
- **Docs & ADRs**: `ARCHITECTURE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `docs/adr/0001`, `docs/adr/0002`, and design guides.
