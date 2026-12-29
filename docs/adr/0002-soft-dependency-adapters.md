# ADR 0002: Soft-Dependency Adapters for AgentVCR and RetryLab

- **Status**: Accepted
- **Date**: 2026-12-29

## Context

AgentForge integrates with existing reliability tools (`AgentVCR` for replay and `RetryLab` for fault injection). Hard-depending on both would increase install footprint, couple release cycles, and violate the rule that every component remain independently usable.

## Decision

1. Keep AgentForge core dependencies minimal (`pydantic`, `sqlalchemy`).
2. Define `runtime_checkable` contracts in `agentforge.interfaces` (`ReplayAdapter`, `FaultInjector`).
3. Implement optional integrations in `agentforge.integrations.agentvcr` and `agentforge.integrations.retrylab` using `importlib.util.find_spec(...)` checks rather than top-level hard imports.

## Consequences

- **Positive**: zero coupling between repositories; users install only what they need.
- **Negative**: adapter translation code must be maintained when external tool APIs evolve.
