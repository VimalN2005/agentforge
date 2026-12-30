"""CLI tests using Typer's CliRunner against temporary SQLite databases."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from agentforge import AgentForge, __version__
from agentforge.cli import app

runner = CliRunner()


def test_version_and_init_commands(tmp_path: Path) -> None:
    ver = runner.invoke(app, ["version"])
    assert ver.exit_code == 0
    assert __version__ in ver.stdout

    db_path = tmp_path / "agentforge.db"
    init_res = runner.invoke(app, ["init", "--db", str(db_path)])
    assert init_res.exit_code == 0
    assert db_path.exists()


def test_runs_list_replay_and_report_commands(tmp_path: Path) -> None:
    db_path = tmp_path / "cli_demo.db"
    forge = AgentForge(project="cli-demo", db_path=db_path)
    try:
        with forge.start_run(name="support-check", input={"q": "status?"}) as rec:
            rec.record_tool_call("lookup_order", input={"id": "42"}, output={"status": "delivered"})
            rec.set_output("Order delivered")
        run_id = rec.run.id
    finally:
        forge.close()

    listed = runner.invoke(app, ["runs", "list", "--db", str(db_path)])
    assert listed.exit_code == 0
    assert run_id in listed.stdout
    assert "support-check" in listed.stdout

    replayed = runner.invoke(app, ["replay", run_id, "--db", str(db_path)])
    assert replayed.exit_code == 0
    assert "playback" in replayed.stdout
    assert "lookup_order" in replayed.stdout
    assert "Side effects blocked: True" in replayed.stdout

    json_rep = runner.invoke(app, ["report", run_id, "--db", str(db_path), "--format", "json"])
    assert json_rep.exit_code == 0
    parsed = json.loads(json_rep.stdout)
    assert parsed["run"]["id"] == run_id

    html_out = tmp_path / "report.html"
    html_rep = runner.invoke(
        app,
        ["report", run_id, "--db", str(db_path), "--format", "html", "--output", str(html_out)],
    )
    assert html_rep.exit_code == 0
    assert html_out.exists()
    assert "AgentForge Run Report" in html_out.read_text(encoding="utf-8")


def test_cli_missing_run_and_bad_format_return_nonzero(tmp_path: Path) -> None:
    db_path = tmp_path / "empty.db"
    runner.invoke(app, ["init", "--db", str(db_path)])

    missing_replay = runner.invoke(app, ["replay", "run_does_not_exist", "--db", str(db_path)])
    assert missing_replay.exit_code == 1

    bad_fmt = runner.invoke(app, ["report", "run_x", "--db", str(db_path), "--format", "xml"])
    assert bad_fmt.exit_code == 2
