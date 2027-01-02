"""Reproducible local benchmark suite for AgentForge capture and replay.

Run from the repository root:
    python benchmarks/run_benchmarks.py --db-mode memory
    python benchmarks/run_benchmarks.py --db-mode file
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import tempfile
import time
from pathlib import Path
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
    db_mode: str = "memory",
) -> dict[str, Any]:
    """Measure SDK capture throughput, SQLite latency, and playback throughput."""
    temp_dir: tempfile.TemporaryDirectory[str] | None = None
    if db_mode == "file":
        temp_dir = tempfile.TemporaryDirectory(prefix="agentforge_bench_")
        db_target: str | Path = Path(temp_dir.name) / "bench.db"
        db_label = "sqlite:///file"
    else:
        db_target = ":memory:"
        db_label = "sqlite:///:memory:"

    forge = AgentForge(project="bench", db_path=db_target)
    adapter = AgentVCRReplayAdapter()

    try:
        for i in range(warmup_runs):
            with forge.start_run(name=f"warmup-{i}", input={"i": i}) as rec:
                rec.record_event(EventType.LLM_REQUEST, name="planner", payload={"i": i})
                rec.set_output("ok")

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

        total_events = measured_runs * (events_per_run + 2)
        run_latencies_ms.sort()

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
                "database": db_label,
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
        if temp_dir is not None:
            temp_dir.cleanup()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run AgentForge local benchmarks.")
    parser.add_argument("--db-mode", choices=["memory", "file"], default="memory")
    parser.add_argument("--measured-runs", type=int, default=100)
    args = parser.parse_args()
    print(json.dumps(run_benchmarks(db_mode=args.db_mode, measured_runs=args.measured_runs), indent=2))
