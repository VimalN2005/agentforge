# Contributing to AgentForge

Thank you for contributing! AgentForge is designed to be modular and contributor-friendly.

## Local Setup

```bash
git clone <repo-url>
cd agentforge
pip install -e ".[dev]"
pytest
```

## Architecture Guidelines

- Keep core dependencies minimal (`pydantic`, `sqlalchemy`). External integrations (AgentVCR, RetryLab, LangGraph, OpenTelemetry) belong behind optional adapter interfaces.
- Never silently swallow errors in recording or storage code — expose status and counters explicitly.
- Preserve backward compatibility for trace schemas by bumping `schema_version` when making structural changes and documenting migrations.
- Write focused unit tests for every schema, contract, grader, and edge case.

## Commit Convention

Use Conventional Commits:

- `feat(scope): ...` — new capability
- `fix(scope): ...` — bug fix
- `docs: ...` — documentation or ADR updates
- `test(scope): ...` — tests
- `chore: ...` — tooling, packaging, housekeeping

## Extension Points

- New storage backend: implement `agentforge.interfaces.StorageBackend`
- New grader: implement `agentforge.interfaces.Grader`
- New fault injector: implement `agentforge.interfaces.FaultInjector`
- New replay engine: implement `agentforge.interfaces.ReplayAdapter`
