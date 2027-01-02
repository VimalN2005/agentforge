# AgentForge Roadmap

## v0.1 — Reliability Core & Developer Experience (In Progress)

Completed through Day 11:
- [x] Single-package architecture (`src/agentforge/`) with minimal core deps (`pydantic`, `sqlalchemy`)
- [x] Versioned trace schemas (`v1.0`) & `MigrationRegistry` (`0.9 -> 1.0`)
- [x] Extensible `runtime_checkable` protocols (`StorageBackend`, `Grader`, `FaultInjector`, `ReplayAdapter`)
- [x] Capture SDK (`AgentForge`, `RunRecorder`) with secret redaction, payload truncation guard, monotonic durations, and `fail_open`/`fail_closed` policy
- [x] Thread-safe local-first `SQLiteStorage` with idempotent event ingestion and pagination
- [x] Optional FastAPI trace viewer & ingestion API with constant-time `X-API-Key` auth
- [x] Replay diff engine & soft-dependency adapters (`AgentVCR`, `RetryLab`, `LangGraph`, `OpenTelemetry`)
- [x] Deterministic graders, trajectory graders, optional `LLMJudgeGrader`, and explicit reliability metrics (`CANCELLED` exclusion documented)
- [x] Controlled chaos engine with production blocklist and retry/recovery tracking
- [x] Regression comparator, CI quality gate, JSON & XSS-safe HTML reports
- [x] Typer + Rich CLI (`init`, `version`, `runs list`, `replay`, `report`, `evaluate`, `compare`, `chaos run`)
- [x] Pytest plugin, GitHub Actions matrix workflow, issue/PR templates, end-to-end demo & sample datasets
- [x] Reproducible benchmark script & honest methodology docs

Remaining for `v0.1.0` tag:
- [ ] File-backed SQLite benchmark comparison report (alongside `:memory:`)
- [ ] Docker packaging (`Dockerfile` + optional API compose)
- [ ] Good-first-issue backlog & architecture polish for external contributors
- [ ] Demo walkthrough video & `v0.1.0` release notes

## v0.2 — Deferred by Design

- Interactive web dashboard (run overview, trace timeline, tool-call inspection, regression view)
- `what_if` counterfactual replay mode
- PostgreSQL `StorageBackend` adapter
- Multi-package extraction (`agentforge-core`, `agentforge-eval`, `agentforge-chaos`) once boundaries settle
