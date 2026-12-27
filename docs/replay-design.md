# Replay Design

AgentForge separates **deterministic playback** from **live re-execution** so engineers can safely reproduce failures without triggering real-world side effects.

## Supported Modes (v0.1)

| Mode | External Tool Calls | Determinism | Purpose |
| --- | --- | --- | --- |
| `playback` (default) | Never executed (`0` calls) | Deterministic | Inspect recorded output, tool sequence, and failure point |
| `re_execute` | Executed via caller-supplied `executor` | Non-deterministic if external state/LLM changes | Verify updated tool or prompt behavior against recorded inputs |

> **Scope note:** `what_if` counterfactual replay (editing intermediate events mid-run) is intentionally deferred to **v0.2**.

## Soft-Dependency AgentVCR Adapter

[`AgentVCRReplayAdapter`](../src/agentforge/integrations/agentvcr.py) implements the [`ReplayAdapter`](../src/agentforge/interfaces/replay.py) protocol without hard-importing `agentvcr`. Callers can inspect whether the optional package is present via `is_agentvcr_available()`.

## Safety Guarantees

- **`block_side_effects=True` by default**: during `re_execute` mode, tools such as `send_email`, `charge_payment`, `payment_tool`, `delete_record`, `db_write`, and `post_webhook` raise `SideEffectBlockedError` unless explicitly allowed.
- **Explicit failure point**: playback reports the first `TOOL_FAILED`, `EXCEPTION`, or `RUN_FAILED` event in `result.metadata["failure_point"]`.
- **Structured diffs**: [`compare_replay()`](../src/agentforge/replay/diff.py) compares both final output and exact tool call ordering.
