# Evaluation Design & Metric Formulas

Every grader in AgentForge implements the [`Grader`](../src/agentforge/interfaces/grader.py) protocol and returns a normalized `GraderResult` with `score ∈ [0.0, 1.0]`.

## Deterministic Graders (`agentforge.eval.graders`)

| Grader | Formula / Rule | Edge Case |
| --- | --- | --- |
| `ExactMatch` | `1.0` if normalized `run.output == expected`, else `0.0` | Optional `case_sensitive` and `strip_whitespace` flags |
| `ContainsText` | `matched_phrases / total_phrases` | Empty phrase list returns `1.0`; `None` required returns `0.0` |
| `RequiredFields` | `present_non_null_fields / total_required_fields` | Non-dict output returns `0.0` |
| `JsonValid` | `1.0` if dict/list or parseable JSON string, else `0.0` | Invalid syntax returns `0.0` with parser message |

## Trajectory Graders (`agentforge.eval.trajectory`)

| Grader | Formula | Edge Case |
| --- | --- | --- |
| `ToolSelectionAccuracy` | `|expected_set ∩ actual_set| / |expected_set|` | Empty `expected_set`: `1.0` if no tools called, else `0.0` |
| `ToolSequenceMatch` | `1.0` if ordered `actual == expected`, else `0.0` | Missing expected sequence returns `0.0` |
| `UnnecessaryToolCalls` | `1.0 - (unnecessary_calls / total_calls)` | Zero tool calls returns `1.0`; flags disallowed and duplicate calls |

## Reliability Metrics (`agentforge.eval.metrics`)

Let `A` be the set of **active (non-`CANCELLED`)** runs. `CANCELLED` runs are explicitly counted in `excluded_cancelled_runs` and excluded from rate denominators.

| Metric | Formula | `None` Condition |
| --- | --- | --- |
| `task_success_rate` | `|{r ∈ A : r.status == COMPLETED}| / |A|` | `|A| == 0` |
| `failure_rate` | `|{r ∈ A : r.status == FAILED}| / |A|` | `|A| == 0` |
| `tool_success_rate` | `completed_calls / (completed_calls + failed_calls)` | No terminal tool calls |
| `retry_recovery_rate` | `|{r ∈ R : r.status == COMPLETED}| / |R|` where `R` are active runs with ≥ 1 `RETRY` event | `|R| == 0` |
| `cost_per_successful_task` | `sum(r.cost_usd for r ∈ A) / |{r ∈ A : r.status == COMPLETED}|` | Zero completed runs |
| `p50_latency_ms` / `p95_latency_ms` | Nearest-rank percentile over non-null `duration_ms` in `A` | No duration values recorded |

## Planned Additions

- Optional **LLM-as-a-Judge** grader storing model name, prompt version, temperature, and JSON-validated output schema (never treated as absolute ground truth).
