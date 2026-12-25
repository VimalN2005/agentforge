# AgentForge

**AI Agent Reliability & Evaluation Platform**

AgentForge is an open-source reliability engineering platform for testing, replaying, evaluating, and monitoring AI agent executions.

AI agents can work well in demos yet behave unpredictably in production. AgentForge helps developers capture structured traces, reproduce failures deterministically, inject controlled faults, evaluate agent trajectories, and block regressions with automated CI quality gates.

## Core Design Rule: Integrate, Don't Duplicate

AgentForge does **not** reimplement existing reliability tools. It integrates them via soft-dependency adapters so every component remains independently usable:

- **AgentVCR** (`agentforge.integrations.agentvcr`) — execution recording & replay
- **RetryLab** (`agentforge.integrations.retrylab`) — controlled failure injection & retry testing
- **AgentForge Core** — trace model, evaluation engine, regression detection, analytics, CLI & CI quality gates

## Architecture Layers

1. **Layer 1 — Capture & Replay**: structured run/event capture, UTC timestamps, monotonic durations, playback & re-execution replay modes with side-effect blocking by default.
2. **Layer 2 — Reliability & Evaluation**: deterministic graders, trajectory metrics, optional LLM-as-a-Judge, controlled chaos scenarios, cost/latency/token analytics.
3. **Layer 3 — Developer Experience**: Typer/Rich CLI, JSON & HTML reports, Pytest plugin, GitHub Actions quality gate.

## MVP Scope (v0.1)

| Area | Included in v0.1 | Deferred to v0.2 |
| --- | --- | --- |
| Packaging | Single `agentforge` package (`src/` layout) | Multi-package split once boundaries settle |
| Replay | `playback` & `re_execute` modes | `what_if` counterfactual debugging |
| UI / DX | CLI + HTML & JSON reports + Pytest + GitHub Actions | Web dashboard |
| Storage | SQLite (local-first) | PostgreSQL adapter |

## Design Principles

- **Local-first by default** — zero external infrastructure required to start.
- **Framework-agnostic** — works with custom Python agents or framework adapters.
- **Safe by default** — secret redaction option, side-effect blocking in replay, isolated chaos execution.
- **Fail-open recording with visibility** — recording failures do not silently crash user agents, and dropped-event counters remain explicit.
- **Schema versioning** — traces carry an explicit `schema_version` so older traces stay readable.
- **Honest benchmarking** — only measured results with machine config and methodology are published.

## Project Status

**Day 1 / 30 — Pre-Alpha (`v0.1.0.dev0`)**. APIs are actively evolving.

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — system layers, adapter strategy, and evolution plan
- [CONTRIBUTING.md](CONTRIBUTING.md) — how to contribute and commit conventions
- [ADR 0001: Local-First Storage](docs/adr/0001-local-first-storage.md) — why SQLite comes before PostgreSQL

## License

MIT — see [LICENSE](LICENSE).
