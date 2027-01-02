<div align="center">

# AgentForge

**Open-Source Reliability & Evaluation Platform for AI Agents**

*Capture traces. Replay failures. Inject controlled faults. Block regressions in CI.*

[![Status](https://img.shields.io/badge/status-pre--alpha%20(v0.1.0.dev0)-orange.svg)](#roadmap)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Schema](https://img.shields.io/badge/trace%20schema-v1.0-blue.svg)](src/agentforge/models/trace.py)
[![Storage](https://img.shields.io/badge/storage-local--first%20(SQLite)-003B57.svg)](docs/adr/0001-local-first-storage.md)

[Architecture](ARCHITECTURE.md) • [Quick Start](#quick-start) • [MVP Scope](#scope-v01-vs-v02) • [Extension Points](#extending-agentforge) • [Roadmap](#30-day-roadmap) • [Contributing](CONTRIBUTING.md)

</div>

---

## Why AgentForge?

AI agents look reliable in demos and break unpredictably in production — silent tool failures, retries that loop forever, schema drift, latency spikes, and subtle prompt regressions.

**AgentForge** brings production reliability engineering to AI agents through one core rule:

> **Integrate, don't duplicate.** Every component stays independently usable and connects through clean, soft-dependency adapter interfaces.

| Component | Responsibility | Integration Strategy |
| --- | --- | --- |
| **AgentForge Core** | Versioned traces, evaluation engine, trajectory metrics, regression detection, CLI & CI quality gates | Core package (`pydantic` + `sqlalchemy` only) |
| **AgentVCR** | Execution recording & deterministic replay | Soft-dependency adapter (`ReplayAdapter`) |
| **RetryLab** | Controlled fault injection & retry testing | Soft-dependency adapter (`FaultInjector`) |

---

## Architecture

AgentForge uses a **3-layer, framework-agnostic architecture** and ships as a single Python package (`src/agentforge/`) during v0.1 so module boundaries stabilize before extracting sub-packages.

```mermaid
flowchart LR
    A["User's AI Agent<br/>(Custom Python / LangGraph)"] --> B["AgentForge SDK<br/>(Capture & Redaction)"]
    B --> C["Execution Collector<br/>(Versioned Pydantic Schemas)"]
    C --> D[("StorageBackend<br/>SQLite first / Postgres later")]
    D --> E["ReplayAdapter<br/>(AgentVCR)"]
    D --> F["FaultInjector<br/>(RetryLab)"]
    D --> G["Evaluation Engine<br/>(Graders + Trajectory)"]
    G --> H["Regression & CI Gate<br/>(CLI / JSON / HTML / Pytest)"]
```

### Layers

1. **Layer 1 — Capture & Replay**: structured run/event/tool-call traces, parent-child `parent_id` links, UTC timestamps, monotonic durations, and `playback` / `re_execute` replay with side-effect blocking enabled by default.
2. **Layer 2 — Reliability & Evaluation**: deterministic graders, explicit trajectory metrics (with documented formulas & edge cases), optional LLM-as-a-Judge, isolated chaos experiments, and cost/latency/token analytics.
3. **Layer 3 — Developer Experience**: Typer + Rich CLI, machine-readable JSON & safe HTML reports, Pytest plugin, and GitHub Actions regression gates.

See [ARCHITECTURE.md](ARCHITECTURE.md) and [ADR 0001: Local-First Storage](docs/adr/0001-local-first-storage.md) for design rationale and trade-offs.

---

## Scope: v0.1 vs v0.2

Deliberately scoped to ship a rock-solid end-to-end reliability loop before adding UI or speculative complexity.

| Capability | v0.1 (MVP) | v0.2 (Planned) |
| --- | --- | --- |
| **Packaging** | Single `agentforge` package (`src/` layout) | Extract `agentforge-core`, `agentforge-eval`, `agentforge-chaos` once boundaries settle |
| **Storage** | SQLite via SQLAlchemy 2.x (local-first) | PostgreSQL backend adapter |
| **Replay** | `playback` & `re_execute` modes | `what_if` counterfactual debugging |
| **Evaluation** | Deterministic graders, trajectory metrics, optional LLM judge | Expanded benchmark suites & judge calibration |
| **Chaos** | Timeout, HTTP 429/500, connection & malformed output faults (isolated test env) | Distributed fault orchestration |
| **DX & Reporting** | CLI + JSON/HTML reports + Pytest plugin + GitHub Actions | Interactive web dashboard |

---

## Quick Start

### Development Setup (Available Today — Day 1)

```bash
git clone https://github.com/VimalN2005/agentforge.git
cd agentforge
pip install -e ".[dev]"
pytest
```

### Validate a Trace Model Today

```python
from agentforge.models import Event, EventType, Project, Run, RunStatus

project = Project(name="support-agent")
run = Run(
    project_id=project.id,
    name="order-lookup",
    status=RunStatus.COMPLETED,
    input={"question": "Where is my order?"},
    output={"answer": "Order delivered"},
    duration_ms=412.5,
)
event = Event(
    run_id=run.id,
    type=EventType.TOOL_STARTED,
    name="lookup_order",
    payload={"order_id": "ORD-42"},
)

print(run.schema_version, run.started_at.tzinfo, event.id)
```

### Target SDK Experience (Available Today)

```python
from agentforge import AgentForge

forge = AgentForge(project="support-agent")

with forge.start_run(
    name="customer-support",
    input={"question": "Where is my order?"},
) as run:
    run.record_tool_call("lookup_order", input={"id": "ORD-42"}, output={"status": "delivered"})
    run.set_output("Order delivered")
```

### CLI Quick Start

```bash
pip install -e ".[cli]"
agentforge init
agentforge runs list
agentforge replay <run_id>
agentforge report <run_id> --format html --output report.html
```

---

## Safety & Production Design

| Risk | Built-in Guarantee |
| --- | --- |
| **API keys & PII in traces** | `redact_secrets=True` by default in `RecordingConfig` |
| **Side effects during replay** | `block_side_effects=True` by default on `ReplayAdapter.replay()` |
| **Recorder / DB outage** | `RecordingErrorPolicy.FAIL_OPEN` default avoids crashing user agents while surfacing dropped-event counts |
| **Schema drift over time** | Every `Run` and `Event` carries an explicit `schema_version` (`"1.0"`) |
| **Unbounded payloads** | Configurable `max_payload_bytes` guard |
| **Unsafe chaos testing** | `FaultContext.environment` restricts fault injection to isolated test/staging runs |

---

## Extending AgentForge

All core extension points are `runtime_checkable` Python `Protocol` contracts — contributors can add integrations without modifying core logic:

| Contract | Module | Purpose |
| --- | --- | --- |
| `StorageBackend` | [`agentforge.interfaces.storage`](src/agentforge/interfaces/storage.py) | Add SQLite, PostgreSQL, or custom persistence |
| `Grader` | [`agentforge.interfaces.grader`](src/agentforge/interfaces/grader.py) | Add deterministic, trajectory, or LLM-judge graders |
| `FaultInjector` | [`agentforge.interfaces.chaos`](src/agentforge/interfaces/chaos.py) | Plug in RetryLab or custom fault injectors |
| `ReplayAdapter` | [`agentforge.interfaces.replay`](src/agentforge/interfaces/replay.py) | Plug in AgentVCR or custom replay engines |

---

## 30-Day Roadmap

Built iteratively in focused daily milestones (**5 commits/day**):

- [x] **Day 1** — Repository scaffolding, architecture & ADR 0001, versioned Pydantic trace schemas, extensible `Protocol` contracts, unit tests
- [x] **Day 2** — Secret redaction & payload size guard, local-first SQLite `StorageBackend`, `RunRecorder` (`fail_open`/`fail_closed`), `AgentForge` SDK client, tests
- [x] **Day 3** — Schema version migration registry, FastAPI trace viewer & ingestion API (`X-API-Key` optional auth), trace schema docs, tests
- [x] **Day 4** — Replay diff engine, `AgentVCR` soft-dependency adapter (`playback` & `re_execute`, side-effect blocking), trace summaries, replay docs
- [x] **Day 5** — Deterministic & trajectory graders, reliability metrics engine with documented formulas & `CANCELLED` exclusion, eval docs
- [x] **Day 6** — Optional LLM-as-a-Judge grader, controlled chaos engine & `RetryLab` soft-dependency adapter, safety guards & ADR 0002, regression comparator, CI quality gate, JSON & XSS-safe HTML reports
- [x] **Day 7** — Typer + Rich CLI (`init`, `runs list`, `replay`, `report`, `version`), console entry point, GitHub Actions CI matrix workflow, CLI tests
- [x] **Day 8** — Pytest plugin (`agentforge_forge` fixture & `assert_quality_gate`), `LangGraph` soft-dependency adapter, end-to-end support agent demo, CLI `compare` quality gate command, getting-started guide
- [x] **Day 9** — OpenTelemetry soft-dependency exporter, CLI `chaos run` & `evaluate` commands, integration tests
- [x] **Day 10** — `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, reproducible benchmark suite, benchmark methodology docs, SQLite concurrency isolation test
- [x] **Day 11** — GitHub issue/PR templates, runnable sample dataset/baseline/chaos JSON files, end-to-end `evaluate → compare → chaos` pipeline test, `ROADMAP.md`
- [x] **Day 12** — Docker packaging (`Dockerfile`, `docker-compose.yml`), file-backed benchmark mode (`--db-mode file`), contributor issue backlog
- [ ] **Days 13–30** — Demo walkthrough video, final security review, `v0.1.0` release

---

## Honest Benchmarking Policy

AgentForge never publishes fabricated or estimated performance claims. When benchmarks land, every report will include:

- Hardware & OS configuration, Python version, and database config
- Dataset size, iteration count, and warm-up procedure
- Raw benchmark output alongside limitations and bottlenecks

---

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — system design, layering, and adapter strategy
- [CONTRIBUTING.md](CONTRIBUTING.md) — development workflow, commit style, and extension points
- [SECURITY.md](SECURITY.md) — vulnerability reporting and safety boundaries
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — community expectations
- [ROADMAP.md](ROADMAP.md) — v0.1 completion criteria and v0.2 deferred scope
- [CHANGELOG.md](CHANGELOG.md) — release history and unreleased changes
- [docs/getting-started.md](docs/getting-started.md) — end-to-end quickstart guide
- [docs/trace-schema.md](docs/trace-schema.md) — versioned trace entities, invariants, and migration rules
- [docs/replay-design.md](docs/replay-design.md) — playback vs re-execution and side-effect blocking
- [docs/evaluation-design.md](docs/evaluation-design.md) — grader rules, metric formulas, and edge cases
- [docs/chaos-safety.md](docs/chaos-safety.md) — isolated environment guards for fault injection
- [docs/benchmark-methodology.md](docs/benchmark-methodology.md) — honest benchmarking rules and limitations
- [docs/contributor-issues.md](docs/contributor-issues.md) — good-first-issue and advanced backlog
- [docs/adr/0001-local-first-storage.md](docs/adr/0001-local-first-storage.md) — why SQLite comes before PostgreSQL
- [docs/adr/0002-soft-dependency-adapters.md](docs/adr/0002-soft-dependency-adapters.md) — soft-dependency adapters for AgentVCR & RetryLab

## Contributing

Contributions are welcome! Check [CONTRIBUTING.md](CONTRIBUTING.md) for local setup, Conventional Commit conventions, and extension points. Open issues with clear acceptance criteria are added as modules stabilize.

## License

Released under the [MIT License](LICENSE).
