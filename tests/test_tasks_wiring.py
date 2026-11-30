"""The task registry, wired into the CLI, the web API, the commands and the worker.

Everything runs offline: task files are written directly, and the worker test uses a
stub `opencode` binary. A temp root keeps the real `.work/tasks` untouched.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio import cli, tasks
from studio.web import live
from studio.web.app import create_app

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "oc_worker.sh"

OLD_ID = "20261129T1000000000-script-older-task"
NEW_ID = "20261129T1100000000-script-newer-task"
LIVE_ID = "20261129T0900000000-worker-live-task"
WORKER_ID = "20261129T1200000000-worker-log-task"


def client(root: Path, passcode: str | None = None) -> TestClient:
    return TestClient(create_app(root, passcode=passcode))


def drop_task(
    root: Path,
    task_id: str,
    *,
    title: str = "Demo task",
    kind: str = "script",
    status: str = "done",
    started: str = "2026-11-29T12:00:00+00:00",
    ended: str | None = "2026-11-29T12:01:00+00:00",
    pid: int | None = None,
    log: str | None = None,
    meta: dict | None = None,
    steps: list | None = None,
    failure: dict | None = None,
) -> dict:
    """Write a task file the way the registry does (directly, so redaction can be tested)."""
    folder = root / ".work" / "tasks"
    folder.mkdir(parents=True, exist_ok=True)
    data = {
        "id": task_id,
        "kind": kind,
        "title": title,
        "status": status,
        "pid": pid,
        "started": started,
        "ended": ended,
        "log": log,
        "meta": meta or {},
        "steps": steps or [],
        "failure": failure,
    }
    (folder / f"{task_id}.json").write_text(json.dumps(data), encoding="utf-8")
    return data


# --- API ----------------------------------------------------------------------


def test_list_puts_running_first_then_newest(tmp_path: Path) -> None:
    drop_task(tmp_path, OLD_ID, title="Older", started="2026-11-29T10:00:00+00:00")
    drop_task(tmp_path, NEW_ID, title="Newer", started="2026-11-29T11:00:00+00:00")
    drop_task(
        tmp_path,
        LIVE_ID,
        title="Live worker",
        kind="worker",
        status="running",
        started="2026-11-29T09:00:00+00:00",
        ended=None,
        pid=os.getpid(),
    )
    with client(tmp_path) as http:
        body = http.get("/api/tasks").json()
        rows = body["tasks"]
        assert [row["id"] for row in rows] == [LIVE_ID, NEW_ID, OLD_ID]
        assert http.get("/api/tasks?status=running").json()["tasks"][0]["id"] == LIVE_ID
        assert len(http.get("/api/tasks?limit=1").json()["tasks"]) == 1
        assert http.get("/api/tasks?status=nonsense").status_code == 400


def test_detail_round_trip_and_unknown_ids(tmp_path: Path) -> None:
    drop_task(tmp_path, NEW_ID, title="Readable task")
    with client(tmp_path) as http:
        body = http.get(f"/api/tasks/{NEW_ID}").json()
        assert body["title"] == "Readable task"
        assert body["status"] == "done"
        assert http.get("/api/tasks/not-a-task").status_code == 404
        assert http.get("/api/tasks/..%2F..%2Fetc%2Fpasswd").status_code == 404
        assert http.get("/api/tasks/20261129T1200000000-script-nope").status_code == 404


def test_responses_are_redacted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEMO_API_KEY", "plainsecretvalue")
    drop_task(
        tmp_path,
        NEW_ID,
        title="ran with plainsecretvalue",
        failure={
            "reason": "auth failed for plainsecretvalue",
            "code": "provider.auth",
            "detail": "key=plainsecretvalue",
            "fix": "Set the key again.",
        },
        status="failed",
    )
    with client(tmp_path) as http:
        body = http.get(f"/api/tasks/{NEW_ID}").json()
    assert "plainsecretvalue" not in json.dumps(body)
    assert body["title"] == "ran with <redacted>"
    assert body["failure"]["detail"] == "key=<redacted>"


def test_worker_steps_only_come_from_the_log_folder(tmp_path: Path) -> None:
    logs = tmp_path / ".work" / "logs"
    logs.mkdir(parents=True)
    safe = logs / "job.log"
    safe.write_text("$ pytest -q\n6 passed\n", encoding="utf-8")
    outside = tmp_path / "somewhere.log"
    outside.write_text("$ rm -rf /\n", encoding="utf-8")

    drop_task(tmp_path, WORKER_ID, kind="worker", log=str(safe), title="Safe log")
    drop_task(
        tmp_path,
        LIVE_ID,
        kind="worker",
        log=str(outside),
        title="Outside log",
        status="running",
        ended=None,
        pid=os.getpid(),
    )
    with client(tmp_path) as http:
        safe_body = http.get(f"/api/tasks/{WORKER_ID}").json()
        unsafe_body = http.get(f"/api/tasks/{LIVE_ID}").json()
    assert safe_body["steps"][0]["name"] == "Running tests"
    assert safe_body["steps"][0]["command"] == "pytest -q"
    assert safe_body["steps"][0]["status"] == "done"
    assert safe_body["steps"][0]["detail"] == "6 passed"
    assert unsafe_body["steps"] == []


def test_stream_ticks_after_a_task_file_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live, "SCAN_SECONDS", 0.01)
    with client(tmp_path) as http:
        with http.stream("GET", "/api/tasks/stream") as response:
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("text/event-stream")
            lines = response.iter_lines()
            assert next(lines) == "event: tick"
            next(lines)  # the first tick's data line
            drop_task(tmp_path, NEW_ID)
            for line in lines:
                if line:
                    assert line == "event: tick"
                    break
            else:
                raise AssertionError("the stream did not tick after a task file changed")


# --- CLI ----------------------------------------------------------------------


def test_studio_task_round_trip(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    root = str(tmp_path)
    assert cli.main(
        ["task", "start", "--kind", "script", "--title", "demo job", "--root", root]
    ) == 0
    task_id = capsys.readouterr().out.strip()
    assert tasks.validate_id(task_id)

    assert cli.main(
        ["task", "step", task_id, "--name", "scan the niches", "--status", "done", "--root", root]
    ) == 0
    assert cli.main(["task", "end", task_id, "--exit", "0", "--root", root]) == 0

    row = tasks.get(tmp_path, task_id)
    assert row is not None
    assert row["status"] == "done"
    assert [step["name"] for step in row["steps"]] == ["scan the niches"]


def test_wrapped_command_failure_keeps_the_exit_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("STUDIO_ROOT", str(tmp_path))
    (tmp_path / "productions" / "demo").mkdir(parents=True)

    assert cli.main(["make", "a topic", "--style", "lt-scams", "--slug", "demo"]) == 1

    rows = tasks.list_tasks(tmp_path, limit=0)
    assert len(rows) == 1
    assert rows[0]["status"] == "failed"
    assert rows[0]["kind"] == "script"
    assert "already exists" in rows[0]["failure"]["reason"]


def test_broken_task_store_does_not_break_the_command(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    monkeypatch.setenv("STUDIO_ROOT", str(tmp_path))
    (tmp_path / "productions" / "demo").mkdir(parents=True)
    (tmp_path / ".work").mkdir()
    (tmp_path / ".work" / "tasks").write_text("not a folder", encoding="utf-8")

    assert cli.main(["make", "a topic", "--style", "lt-scams", "--slug", "demo"]) == 1
    assert "could not record" in capsys.readouterr().err


# --- scripts/oc_worker.sh -----------------------------------------------------


def run_worker(tmp_path: Path, stub_body: str, *, registry: Path) -> subprocess.CompletedProcess:
    # oc_worker.sh records into studio.tasks only when <repo>/.venv/bin/python exists, which
    # `scripts/setup.sh` creates. A clean checkout has no venv, so point it at this interpreter.
    worker_python = REPO / ".venv" / "bin" / "python"
    if not worker_python.exists():
        worker_python.parent.mkdir(parents=True, exist_ok=True)
        worker_python.symlink_to(sys.executable)
    stub = tmp_path / "fake_opencode"
    stub.write_text("#!/usr/bin/env bash\n" + stub_body + "\n", encoding="utf-8")
    stub.chmod(0o755)
    prompt = tmp_path / "job.md"
    prompt.write_text("do nothing\n", encoding="utf-8")
    env = dict(
        os.environ,
        OC_BIN=str(stub),
        OC_LOG_DIR=str(tmp_path / "logs"),
        OC_USAGE=str(tmp_path / "usage.jsonl"),
        OC_TASKS_ROOT=str(registry),
        OC_IDLE_SECONDS="30",
        OC_POLL_SECONDS="1",
    )
    env.pop("OC_NO_TASKS", None)
    return subprocess.run(
        ["bash", str(SCRIPT), "tasks_test", str(prompt), "stub/model"],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_worker_records_start_and_end(tmp_path: Path) -> None:
    registry = tmp_path / "registry"
    proc = run_worker(tmp_path, "echo working; exit 0", registry=registry)
    assert proc.returncode == 0, proc.stderr

    rows = tasks.list_tasks(registry, limit=0)
    assert len(rows) == 1
    row = rows[0]
    assert row["kind"] == "worker"
    assert row["status"] == "done"
    assert row["title"] == "tasks_test"
    assert row["meta"]["model"] == "stub/model"
    assert row["started"] and row["ended"]
    assert row["log"].endswith("tasks_test.log")


def test_worker_records_a_transport_failure(tmp_path: Path) -> None:
    registry = tmp_path / "registry"
    proc = run_worker(
        tmp_path, 'echo "Transport: connection reset"; exit 7', registry=registry
    )
    assert proc.returncode == 7
    assert (tmp_path / "logs" / "tasks_test.try1.log").is_file()

    rows = tasks.list_tasks(registry, limit=0)
    assert len(rows) == 1
    row = rows[0]
    assert row["status"] == "failed"
    assert row["failure"]["code"] == "provider.transport"
    assert row["started"] and row["ended"]
