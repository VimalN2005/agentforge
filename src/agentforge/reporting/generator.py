"""JSON and XSS-safe HTML report generators for AgentForge runs."""

from __future__ import annotations

import html
import json
from typing import Any

from agentforge.eval.metrics import ReliabilityMetrics
from agentforge.models import Event, Run


def render_json_report(
    run: Run,
    events: list[Event],
    *,
    metrics: ReliabilityMetrics | None = None,
) -> str:
    """Serialize a run, its ordered events, and optional metrics as JSON."""
    payload: dict[str, Any] = {
        "run": run.model_dump(mode="json"),
        "events": [event.model_dump(mode="json") for event in events],
        "metrics": metrics.model_dump(mode="json") if metrics is not None else None,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_html_report(
    run: Run,
    events: list[Event],
    *,
    metrics: ReliabilityMetrics | None = None,
) -> str:
    """Render a self-contained HTML report with strict escaping of untrusted data."""
    esc = html.escape
    run_name = esc(run.name)
    run_id = esc(run.id)
    run_status = esc(run.status.value)
    run_input = esc(json.dumps(run.input, default=str, ensure_ascii=False))
    run_output = esc(json.dumps(run.output, default=str, ensure_ascii=False))

    rows: list[str] = []
    for event in events:
        rows.append(
            "<tr>"
            f"<td>{esc(event.type.value)}</td>"
            f"<td>{esc(event.name or '')}</td>"
            f"<td>{esc(event.timestamp.isoformat())}</td>"
            f"<td>{esc(str(event.duration_ms) if event.duration_ms is not None else '')}</td>"
            "</tr>"
        )
    events_html = "\n".join(rows)

    metrics_html = ""
    if metrics is not None:
        metrics_html = (
            "<section><h2>Reliability Metrics</h2>"
            f"<pre>{esc(metrics.model_dump_json(indent=2))}</pre>"
            "</section>"
        )

    return (
        "<!DOCTYPE html>"
        "<html lang='en'><head><meta charset='utf-8'>"
        f"<title>AgentForge Report — {run_name}</title>"
        "<style>"
        "body{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;}"
        "table{border-collapse:collapse;width:100%;}th,td{border:1px solid #ddd;padding:6px 8px;text-align:left;}"
        "pre{background:#f6f8fa;padding:12px;overflow:auto;border-radius:6px;}"
        "</style></head><body>"
        f"<h1>AgentForge Run Report: {run_name}</h1>"
        f"<p><strong>Run ID:</strong> {run_id} &nbsp;|&nbsp; <strong>Status:</strong> {run_status}</p>"
        f"<section><h2>Input</h2><pre>{run_input}</pre></section>"
        f"<section><h2>Output</h2><pre>{run_output}</pre></section>"
        f"{metrics_html}"
        "<section><h2>Events</h2><table><thead>"
        "<tr><th>Type</th><th>Name</th><th>Timestamp (UTC)</th><th>Duration (ms)</th></tr>"
        f"</thead><tbody>{events_html}</tbody></table></section>"
        "</body></html>"
    )
