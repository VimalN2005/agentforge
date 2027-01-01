"""Concurrency tests verifying parallel run isolation on SQLiteStorage."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from agentforge import AgentForge
from agentforge.models import EventType, RunStatus


def test_parallel_runs_are_isolated_and_persist_all_events() -> None:
    forge = AgentForge(project="concurrency-demo", db_path=":memory:")
    workers = 8
    events_per_worker = 5

    def _worker(worker_id: int) -> str:
        with forge.start_run(name=f"worker-{worker_id}", input={"worker": worker_id}) as rec:
            for step in range(events_per_worker):
                rec.record_event(
                    EventType.TOOL_STARTED,
                    name=f"tool-{worker_id}-{step}",
                    payload={"worker": worker_id, "step": step},
                )
            rec.set_output({"worker": worker_id})
        return rec.run.id

    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            run_ids = list(pool.map(_worker, range(workers)))

        assert len(set(run_ids)) == workers

        for worker_id, run_id in enumerate(run_ids):
            run = forge.get_run(run_id)
            assert run is not None
            assert run.status == RunStatus.COMPLETED
            assert run.output == {"worker": worker_id}

            events = forge.list_events(run_id)
            # RUN_STARTED + events_per_worker + RUN_COMPLETED
            assert len(events) == events_per_worker + 2
            tool_names = [e.name for e in events if e.type == EventType.TOOL_STARTED]
            assert tool_names == [f"tool-{worker_id}-{step}" for step in range(events_per_worker)]
    finally:
        forge.close()
