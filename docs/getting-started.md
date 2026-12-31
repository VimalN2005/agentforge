# Getting Started with AgentForge

## 1. Install

```bash
git clone https://github.com/VimalN2005/agentforge.git
cd agentforge
pip install -e ".[dev,cli,server]"
```

## 2. Run the End-to-End Demo

```bash
python examples/support_agent_demo.py
```

This runs a support agent workflow with:
- Structured execution capture into `.agentforge/demo.db`
- Controlled timeout fault injection (`RetryLabFaultInjector`) and retry recovery
- Safe deterministic playback (`AgentVCRReplayAdapter`, side effects blocked)
- `ExactMatch` grading and `QualityGatePolicy` check
- XSS-safe HTML report written to `reports/demo_report.html`

## 3. Inspect via CLI

```bash
agentforge runs list --db .agentforge/demo.db
agentforge replay <run_id> --db .agentforge/demo.db
agentforge report <run_id> --db .agentforge/demo.db --format html --output report.html
```

## 4. Enforce Regressions in CI

```bash
agentforge compare baseline.json current.json --min-success-rate 0.90 --max-p95-latency-ms 3000
```

Exits with code `0` when the quality gate passes and `1` when a threshold or regression is detected.

## 5. Use the Pytest Plugin

```python
import pytest
from agentforge.eval import QualityGatePolicy, compute_reliability_metrics
from agentforge.pytest_plugin import assert_quality_gate


@pytest.mark.agentforge
def test_agent_reliability(agentforge_forge):
    with agentforge_forge.start_run(name="check") as rec:
        rec.set_output("ok")
    metrics = compute_reliability_metrics(agentforge_forge.list_runs())
    assert_quality_gate(metrics, QualityGatePolicy(min_success_rate=1.0, max_failure_rate=0.0))
```
