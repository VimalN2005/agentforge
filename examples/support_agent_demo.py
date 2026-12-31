"""End-to-end AgentForge demo: capture, chaos, retry recovery, replay, and HTML report.

Run from the repository root:
    python examples/support_agent_demo.py
"""

from __future__ import annotations

from pathlib import Path

from agentforge import AgentForge
from agentforge.chaos import ChaosScenario, FaultType, RetryPolicy, run_chaos_experiment
from agentforge.eval import (
    ExactMatch,
    QualityGatePolicy,
    compute_reliability_metrics,
    evaluate_quality_gate,
)
from agentforge.integrations import AgentVCRReplayAdapter, RetryLabFaultInjector
from agentforge.models import ReplayMode, TokenUsage
from agentforge.reporting import render_html_report


def main() -> None:
    db_path = Path(".agentforge/demo.db")
    report_path = Path("reports/demo_report.html")
    forge = AgentForge(project="support-agent-demo", db_path=db_path)

    scenario = ChaosScenario(
        name="order-lookup-timeout",
        target="lookup_order",
        fault_type=FaultType.TIMEOUT,
        fail_attempts=[1],
        policy=RetryPolicy(max_attempts=3),
    )
    injector = RetryLabFaultInjector(scenario)

    try:
        with forge.start_run(name="customer-support", input={"question": "Where is my order?"}) as rec:
            result, chaos = run_chaos_experiment(
                scenario,
                lambda attempt: {"order_id": "ORD-42", "status": "Order delivered", "attempt": attempt},
                injector=injector,
                environment="local",
                run_id=rec.run.id,
            )
            if chaos.retry_count > 0:
                rec.record_retry(name="lookup_order", attempt=chaos.total_attempts, reason="recovered from timeout")
            rec.record_tool_call(
                "lookup_order",
                input={"order_id": "ORD-42"},
                output=result,
                attempt=chaos.total_attempts,
                duration_ms=chaos.added_latency_ms,
            )
            rec.set_token_usage(TokenUsage(prompt_tokens=45, completion_tokens=18, cost_usd=0.002))
            rec.set_output(result["status"] if result else "Lookup failed")

        events = forge.list_events(rec.run.id)
        replay = AgentVCRReplayAdapter().replay(rec.run, events, mode=ReplayMode.PLAYBACK)
        grader = ExactMatch("Order delivered").evaluate(rec.run)
        metrics = compute_reliability_metrics([rec.run], events=events)
        gate = evaluate_quality_gate(metrics, QualityGatePolicy(min_success_rate=1.0, max_failure_rate=0.0))

        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(render_html_report(rec.run, events, metrics=metrics), encoding="utf-8")

        print(f"Run ID: {rec.run.id}")
        print(f"Chaos recovered: {chaos.recovered} (attempts={chaos.total_attempts})")
        print(f"Replay matched: {replay.matched} (side_effects_blocked={replay.side_effects_blocked})")
        print(f"ExactMatch score: {grader.score} (passed={grader.passed})")
        print(f"Quality gate passed: {gate.passed}")
        print(f"HTML report written to: {report_path}")
    finally:
        forge.close()


if __name__ == "__main__":
    main()
