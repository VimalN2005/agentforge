"""Unit tests for JSON and XSS-safe HTML report generation."""

import json

from agentforge.eval import ReliabilityMetrics
from agentforge.models import Event, EventType, Run, RunStatus
from agentforge.reporting import render_html_report, render_json_report


def test_render_json_report_contains_run_events_and_metrics() -> None:
    run = Run(project_id="p", name="demo", status=RunStatus.COMPLETED, output={"ok": True})
    events = [Event(run_id=run.id, type=EventType.RUN_STARTED, name="demo")]
    metrics = ReliabilityMetrics(total_runs=1, evaluated_runs=1, task_success_rate=1.0)

    raw = render_json_report(run, events, metrics=metrics)
    parsed = json.loads(raw)

    assert parsed["run"]["id"] == run.id
    assert len(parsed["events"]) == 1
    assert parsed["metrics"]["task_success_rate"] == 1.0


def test_render_html_report_escapes_untrusted_agent_output() -> None:
    xss_payload = "<script>alert('xss')</script>"
    run = Run(project_id="p", name="xss-test", output=xss_payload)
    events = [Event(run_id=run.id, type=EventType.TOOL_STARTED, name="<b>tool</b>")]

    html_out = render_html_report(run, events)

    assert "<script>" not in html_out
    assert "&lt;script&gt;" in html_out
    assert "<b>tool</b>" not in html_out
    assert "&lt;b&gt;tool&lt;/b&gt;" in html_out
