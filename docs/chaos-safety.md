# Chaos Safety Guidelines

Controlled fault injection in AgentForge exists strictly to validate agent resilience in **isolated test, local, and CI environments**.

## Built-in Protections

- **Production blocklist**: `prod`, `production`, and `live` unconditionally raise `UnsafeChaosEnvironmentError`.
- **Allowlist enforcement**: every `ChaosScenario` specifies `allowed_environments` (default `("test", "local", "ci")`).
- **No silent side effects**: pair chaos runs with `AgentVCRReplayAdapter` when replaying historical tool calls.
- **Explicit reporting**: `ChaosExperimentResult` records `total_attempts`, `retry_count`, `injected_faults`, `recovered`, `task_succeeded`, `added_latency_ms`, and `final_error`.

## Supported Fault Types

`timeout` · `http_429` · `http_500` · `connection_error` · `malformed_output` · `intermittent`
