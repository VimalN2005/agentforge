"""Reproducible local benchmark suite for AgentForge capture and replay.

Run from the repository root:
    python benchmarks/run_benchmarks.py
"""

from __future__ import annotations

import json
import math
import os
import platform
import time
from typing import Any

from agentforge import AgentForge
from agentforge.integrations import AgentVCRReplayAdapter
from agentforge.models import EventType, ReplayMode


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    rank = max(1, math.ceil((pct / 100.0) * len(sorted_values)))
    return round(sorted_values[min(rank - 1, len(sorted_values) - 1)], 4)


def run_benchmarks(
    *,
    warmup_runs: int = 10,
    measured_runs: int = 100,
    events_per_run: int = 5,
    replay_iterations: int = 200,
) -> dict[str, Any]:
    """Measure SDK capture throughput, SQLite latency, and playback throughput."""
    forge = AgentForge(project="bench", db_path=":memory:")
    adapter = AgentVCRReplayAdapter()

    try:
        # Warm-up runs (discarded)
        for i in range(warmup_runs):
            with forge.start_run(name=f"warmup-{i}", input={"i": i}) as rec:
                rec.record_event(EventType.LLM_REQUEST, name="planner", payload={"i": i})
                rec.set_output("ok")

        # Measured SDK capture + SQLite persistence
        run_latencies_ms: list[float] = []
        sample_run_id = ""
        capture_start = time.perf_counter()
        for i in range(measured_runs):
            t0 = time.perf_counter()
            with forge.start_run(name=f"run-{i}", input={"q": f"order {i}"}) as rec:
                for step in range(events_per_run):
                    rec.record_event(
                        EventType.TOOL_STARTED,
                        name=f"tool_{step}",
                        payload={"step": step},
                    )
                rec.set_output({"ok": True})
            run_latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            sample_run_id = rec.run.id
        capture_elapsed_s = time.perf_counter() - capture_start

        # RUN_STARTED + events_per_run + RUN_COMPLETED
        total_events = measured_runs * (events_per_run + 2)
        run_latencies_ms.sort()

        # Measured playback throughput
        sample_run = forge.get_run(sample_run_id)
        sample_events = forge.list_events(sample_run_id)
        assert sample_run is not None

        replay_start = time.perf_counter()
        for _ in range(replay_iterations):
            adapter.replay(sample_run, sample_events, mode=ReplayMode.PLAYBACK)
        replay_elapsed_s = time.perf_counter() - replay_start

        return {
            "environment": {
                "python_version": platform.python_version(),
                "os": platform.platform(),
                "cpu_count": os.cpu_count(),
                "database": "sqlite:///:memory:",
            },
            "parameters": {
                "warmup_runs": warmup_runs,
                "measured_runs": measured_runs,
                "events_per_run": events_per_run,
                "replay_iterations": replay_iterations,
            },
            "results": {
                "total_events_captured": total_events,
                "capture_elapsed_s": round(capture_elapsed_s, 4),
                "events_per_sec": round(total_events / max(capture_elapsed_s, 1e-9), 2),
                "run_capture_p50_ms": _percentile(run_latencies_ms, 50.0),
                "run_capture_p95_ms": _percentile(run_latencies_ms, 95.0),
                "replay_elapsed_s": round(replay_elapsed_s, 4),
                "replays_per_sec": round(replay_iterations / max(replay_elapsed_s, 1e-9), 2),
            },
        }
    finally:
        forge.close()


if __name__ == "__main__":
    print(json.dumps(run_benchmarks(), indent=2))
