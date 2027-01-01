# Benchmark Methodology

AgentForge follows a strict **honest benchmarking policy**: never publish fabricated, rounded-up, or environment-free numbers.

## Running the Benchmark Suite

```bash
python benchmarks/run_benchmarks.py
```

## What Is Measured

1. **SDK Capture + SQLite Persistence**
   - Warm-up phase (`warmup_runs`, default `10`) discarded to exclude first-call overhead.
   - Measured phase (`measured_runs`, default `100` runs × `5` tool events + `RUN_STARTED` + `RUN_COMPLETED`).
   - Reports total events, elapsed seconds, `events_per_sec`, `run_capture_p50_ms`, and `run_capture_p95_ms`.
2. **Deterministic Playback Throughput**
   - Replays a recorded run `replay_iterations` times (default `200`) using `AgentVCRReplayAdapter` in `playback` mode.
   - Reports `replay_elapsed_s` and `replays_per_sec`.

## Required Metadata When Publishing Results

Every published benchmark report must include:
- Python version, OS/platform, CPU count, and database mode (`:memory:` vs file-backed SQLite)
- `warmup_runs`, `measured_runs`, `events_per_run`, and `replay_iterations`
- Raw JSON output from `benchmarks/run_benchmarks.py`

## Known Limitations

- In-memory SQLite (`sqlite:///:memory:`) measures CPU/ORM/serialization overhead, not disk fsync latency.
- Single-process throughput does not represent multi-process write contention.
