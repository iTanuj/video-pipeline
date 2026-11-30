"""Offline tests for the task registry (`studio/tasks.py`, `studio/task_sources.py`).

No network, no model, no real production: the fixture folder under `tests/fixtures/tasks`
holds two small worker logs, one ECONNRESET ending, and two fixture productions.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from studio import task_sources, tasks

REPO = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "tasks"


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    return tmp_path


def read(root: Path, task_id: str) -> dict:
    return json.loads((root / ".work" / "tasks" / f"{task_id}.json").read_text())


# --- the context API -----------------------------------------------------------


def test_task_and_step_record_success(root: Path) -> None:
    with tasks.task("Refresh channel numbers", kind="script", root=root) as t:
        task_id = t.id
        with t.step("videos.list (16 ids)") as s:
            s.note("16 rows")

    stored = read(root, task_id)
    assert stored["status"] == "done"
    assert stored["kind"] == "script"
    assert stored["failure"] is None
    assert stored["ended"] >= stored["started"]
    (step,) = stored["steps"]
    assert step["name"] == "videos.list (16 ids)"
    assert step["status"] == "done"
    assert step["detail"] == "16 rows"
    assert step["failure"] is None
    assert tasks.get(root, task_id)["status"] == "done"


def test_id_shape_and_strict_validation(root: Path) -> None:
    with tasks.task("A title with punctuation: 41 beats!", kind="worker", root=root) as t:
        task_id = t.id
    assert tasks.ID_RE.match(task_id)
    kind, slug = task_id.split("-", 1)[1].split("-", 1)
    assert kind == "worker"
    assert slug == "a-title-with-punctuation-41-beats"
    assert len(slug) <= 40
    assert tasks.task_path(root, task_id).is_file()

    for bad in ("../x", "20260101T0000000000-script-ok/../../x", "conductor-foo", ""):
        with pytest.raises(ValueError):
            tasks.task_path(root, bad)
    with pytest.raises(ValueError):
        tasks.get(root, "../x")


def test_exception_becomes_failure_record_and_is_reraised(root: Path) -> None:
    with pytest.raises(RuntimeError, match="boom"):
        with tasks.task("Break on purpose", root=root) as t:
            task_id = t.id
            with t.step("raise"):
                raise RuntimeError("boom\nsecond line ignored")

    stored = read(root, task_id)
    assert stored["status"] == "failed"
    failure = stored["failure"]
    assert failure["reason"] == "RuntimeError: boom"
    assert failure["code"] == "error.RuntimeError"
    assert failure["fix"] == "Read the detail, fix the cause, run it again."
    assert "Traceback (most recent call last)" in failure["detail"]
    (step,) = stored["steps"]
    assert step["status"] == "failed"
    assert step["failure"]["code"] == "error.RuntimeError"


def test_handled_step_failure_still_leaves_the_task_failed(root: Path) -> None:
    with tasks.task("Two steps, one optional", root=root) as t:
        task_id = t.id
        try:
            with t.step("optional probe"):
                raise tasks.TaskFailure("The probe is offline.", code="probe.offline",
                                        fix="Ignore it or fix the probe.")
        except tasks.TaskFailure:
            pass
        with t.step("the real work") as s:
            s.note("finished anyway")

    stored = read(root, task_id)
    assert stored["status"] == "failed"
    assert stored["failure"]["code"] == "probe.offline"
    assert [step["status"] for step in stored["steps"]] == ["failed", "done"]


def test_log_path_is_stored_relative_to_the_root(root: Path) -> None:
    inside = root / ".work" / "logs" / "job.log"
    holder = tasks.task("With log", kind="worker", root=root, log=str(inside))
    assert read(root, holder.id)["log"] == ".work/logs/job.log"
    outside = tasks.task("Outside", kind="worker", root=root, log="/var/log/elsewhere.log")
    assert read(root, outside.id)["log"] == "/var/log/elsewhere.log"


def test_task_failure_carries_its_own_record(root: Path) -> None:
    with pytest.raises(tasks.TaskFailure):
        with tasks.task("Quota", root=root) as t:
            task_id = t.id
            raise tasks.TaskFailure(
                "YouTube refused the upload: daily quota exceeded.",
                code="youtube.quotaExceeded",
                fix="Wait for the quota window to reset, then re-run the upload.",
                detail="quotaExceeded (403)",
            )
    failure = read(root, task_id)["failure"]
    assert failure == {
        "reason": "YouTube refused the upload: daily quota exceeded.",
        "code": "youtube.quotaExceeded",
        "detail": "quotaExceeded (403)",
        "fix": "Wait for the quota window to reset, then re-run the upload.",
    }


def test_called_process_error_detail_has_command_and_output(root: Path) -> None:
    error = subprocess.CalledProcessError(
        returncode=2,
        cmd=["ffmpeg", "-i", "in.mp4", "out.mp4"],
        stderr="\n".join(f"line {n}" for n in range(60)),
    )
    with pytest.raises(subprocess.CalledProcessError):
        with tasks.task("Render", root=root) as t:
            task_id = t.id
            raise error

    failure = read(root, task_id)["failure"]
    assert failure["code"] == "error.CalledProcessError"
    assert '["ffmpeg", "-i", "in.mp4", "out.mp4"]' in failure["detail"]
    assert "exit: 2" in failure["detail"]
    assert "line 59" in failure["detail"]
    assert "line 1\n" not in failure["detail"]


def test_keyboard_interrupt_is_failed_not_caught(root: Path) -> None:
    with pytest.raises(KeyboardInterrupt):
        with tasks.task("Long run", root=root) as t:
            task_id = t.id
            raise KeyboardInterrupt
    failure = read(root, task_id)["failure"]
    assert failure["code"] == "error.interrupted"


# --- redaction ------------------------------------------------------------------


def test_redaction_leaves_no_secret_bytes_on_disk(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HIVEAI_API_KEY", "hive-super-secret-value-123")
    monkeypatch.setenv("TINY", "abc")  # too short to redact
    google = "AIza" + "B" * 35
    bearer = "Bearer sk-live-abcdefghijklmnop"
    with pytest.raises(tasks.TaskFailure):
        with tasks.task(
            f"Upload with key {google}", root=root, meta={"url": f"http://x/y?key={google}"}
        ) as t:
            task_id = t.id
            with t.step(f"curl {bearer}") as s:
                s.note(f"token hive-super-secret-value-123 tiny=abc at ?access_token=abc123")
            raise tasks.TaskFailure(
                f"Rejected: {bearer}",
                code="api.unauthorized",
                fix="Set a new key.",
                detail=f'{{"client_secret": "zzz", "key": "{google}"}} url ?key={google}',
            )

    raw = (root / ".work" / "tasks" / f"{task_id}.json").read_bytes()
    for secret in ("hive-super-secret-value-123", google, "sk-live-abcdefghijklmnop", "abc123"):
        assert secret.encode() not in raw
    assert b"<redacted>" in raw
    stored = json.loads(raw)
    assert stored["steps"][0]["failure"] is None
    assert stored["meta"]["url"] == "http://x/y?key=<redacted>"
    assert "tiny=abc" in stored["steps"][0]["detail"]  # short env value is not a secret


def test_redact_helpers_directly() -> None:
    assert tasks.redact("?refresh_token=abc&x=1") == "?refresh_token=<redacted>&x=1"
    assert tasks.redact("AIza" + "c" * 30) == "<redacted>"
    assert tasks.redact('{"client_secret": "zzz", "keep": 1}') == (
        '{"client_secret": "<redacted>", "keep": 1}'
    )
    assert tasks.redact("nothing here") == "nothing here"
    assert tasks.redact(None) is None


def test_redact_covers_google_oauth_token_and_code_shapes() -> None:
    access = "ya29.a0AfH6SMBxxxx-yyyy_zzzz.123"
    refresh = "1//0gRefreshToken-with_dots.and-dashes"
    code = "4/0AX4XfWh-code-value"
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    text = (
        f"access {access} refresh {refresh} "
        f"callback ?state=st&code={code}&scope=x "
        f"POST code_verifier={verifier}&grant_type=authorization_code"
    )

    out = tasks.redact(text)

    for secret in (access, refresh, code, verifier):
        assert secret not in out
    assert out.count("<redacted>") == 4
    assert "state=st" in out
    assert "grant_type=authorization_code" in out


def test_a_google_token_in_a_task_record_never_reaches_disk(root: Path) -> None:
    access = "ya29." + "A" * 40
    refresh = "1//" + "B" * 40
    code = "4/" + "C" * 40
    with pytest.raises(tasks.TaskFailure):
        with tasks.task(f"Auth {access}", root=root) as t:
            task_id = t.id
            with t.step(f"exchange code={code}") as s:
                s.note(f"token {access} refresh {refresh}")
            raise tasks.TaskFailure(
                "Bad authorization code", detail=f"?code={code}&code_verifier={'D' * 43}"
            )

    raw = (root / ".work" / "tasks" / f"{task_id}.json").read_bytes()
    for secret in (access, refresh, code, "D" * 43):
        assert secret.encode() not in raw
    assert b"<redacted>" in raw


# --- reading, stale, prune ------------------------------------------------------


def test_dead_pid_reads_as_stale_without_rewriting(root: Path) -> None:
    dead = _dead_pid()
    with tasks.task("Worker that died", kind="worker", root=root, pid=dead) as t:
        task_id = t.id
    _force_status(root, task_id, "running")  # the process never came back to close it

    listed = tasks.list_tasks(root, status="stale")
    assert [row["id"] for row in listed] == [task_id]
    assert listed[0]["failure"]["code"] == "task.stale"
    assert listed[0]["failure"]["reason"] == "The process ended without reporting a result."

    assert read(root, task_id)["status"] == "running"  # file untouched
    assert tasks.list_tasks(root, status="running") == []


def test_live_pid_stays_running(root: Path) -> None:
    with tasks.task("Live", kind="worker", root=root, pid=os.getpid()) as t:
        task_id = t.id
    _force_status(root, task_id, "running")
    assert tasks.get(root, task_id)["status"] == "running"
    assert tasks.list_tasks(root, status="stale") == []


def test_corrupt_and_half_written_files_are_skipped(root: Path) -> None:
    folder = root / ".work" / "tasks"
    folder.mkdir(parents=True)
    (folder / "20260101T0000000000-script-broken.json").write_text('{"id": "2026', encoding="utf-8")
    (folder / "not-a-task-id.json").write_text("{}", encoding="utf-8")

    with tasks.task("Good", root=root) as t:
        task_id = t.id

    rows = tasks.list_tasks(root)
    assert [row["id"] for row in rows] == [task_id]
    assert tasks.get(root, "20260101T0000000000-script-broken") is None


def test_prune_keeps_newest_and_never_running(root: Path) -> None:
    folder = root / ".work" / "tasks"
    folder.mkdir(parents=True)
    now = dt.datetime.now(dt.UTC)

    def stamp(days: float) -> str:
        return (now - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

    ancient = "20200101T0000000000-script-ancient"
    _write_task(folder, ancient, "done", started=stamp(30))
    fresh = "20261231T0000000000-script-fresh"
    _write_task(folder, fresh, "done", started=stamp(10))
    stuck = "20200102T0000000000-worker-stuck"
    _write_task(folder, stuck, "running", started=stamp(400), pid=os.getpid())

    assert tasks.prune(root, keep=200, days=14) == 1
    assert {path.stem for path in folder.glob("*.json")} == {fresh, stuck}

    for index in range(5):
        _write_task(
            folder,
            f"2027010{index}T0000000000-agent-bulk-{index}",
            "done",
            started=stamp(6 - index),
        )
    tasks.prune(root, keep=2, days=36500)
    kept = {path.stem for path in folder.glob("*.json")}
    assert stuck in kept
    assert len(kept) == 3, kept  # the live running task plus the newest two
    assert fresh not in kept


def test_list_is_newest_first_and_limits(root: Path) -> None:
    for index in range(3):
        folder = root / ".work" / "tasks"
        folder.mkdir(parents=True, exist_ok=True)
        _write_task(
            folder,
            f"2026030{index}T0000000000-agent-run-{index}",
            "done",
            started=f"2026-03-0{index + 1}T00:00:00Z",
        )
    rows = tasks.list_tasks(root, limit=2)
    assert [row["id"] for row in rows] == [
        "20260302T0000000000-agent-run-2",
        "20260301T0000000000-agent-run-1",
    ]


# --- worker log adapters --------------------------------------------------------


def test_worker_steps_labels_a_command_in_plain_words() -> None:
    steps = task_sources.worker_steps(FIXTURES / "worker_ok.log")
    assert [step["name"] for step in steps] == ["Running tests", "Checking the result"]
    assert [step["status"] for step in steps] == ["done", "done"]
    assert steps[0]["command"] == ".venv/bin/pytest tests/test_gates.py -q"
    assert "5 passed" in steps[0]["detail"]


def test_worker_steps_keeps_output_out_of_the_name() -> None:
    steps = task_sources.worker_steps(FIXTURES / "worker_failed_step.log")
    assert [step["name"] for step in steps] == [
        "Running tests",
        "Building the app",
        "Running a command",
    ]
    assert [step["status"] for step in steps] == ["failed", "failed", "done"]
    for step in steps:
        assert "\n" not in step["name"]
        assert "error TS2322" not in step["name"]
    assert "error TS2322" in steps[1]["detail"]


def test_worker_steps_detail_is_the_tail_only(tmp_path: Path) -> None:
    steps = task_sources.worker_steps(FIXTURES / "worker_failed_step.log")
    detail = steps[1]["detail"]
    assert detail.endswith("Exit code: 2")
    assert len(detail) <= task_sources.DETAIL_LIMIT

    long_log = tmp_path / "long.log"
    long_log.write_text(
        "$ echo many\n" + "\n".join(f"line {n}" for n in range(40)) + "\n", encoding="utf-8"
    )
    (step,) = task_sources.worker_steps(long_log)
    assert step["detail"].splitlines() == [f"line {n}" for n in range(28, 40)]


def test_worker_steps_strips_a_leading_cd() -> None:
    steps = task_sources.worker_steps(FIXTURES / "worker_tools.log")
    build = next(step for step in steps if step["name"] == "Building the app")
    assert build["command"].startswith("npx tsc --noEmit")


def test_worker_steps_reads_opencode_tool_lines() -> None:
    steps = task_sources.worker_steps(FIXTURES / "worker_tools.log")
    assert [step["name"] for step in steps] == [
        "Reading tasks.py",
        "Reading task_sources.py",
        "Searching the code",
        "Editing task_sources.py (2 times)",
        "Writing test_tasks.py",
        "Running tests",
        "Editing check_script.py (2 times)",
        "Building the app",
        "Checking the result",
        "Running a command",
    ]
    assert [step["status"] for step in steps] == [
        "done",
        "done",
        "done",
        "done",
        "done",
        "done",
        "failed",
        "failed",
        "done",
        "done",
    ]
    assert steps[0]["command"] == "Read studio/tasks.py"
    assert steps[6]["detail"].startswith("Error: No changes to apply")


def test_worker_steps_merges_only_neighbours_with_the_same_label() -> None:
    steps = task_sources.worker_steps(FIXTURES / "worker_tools.log")
    assert "Running tests" in [step["name"] for step in steps]
    edits = [step["name"] for step in steps if step["name"].startswith("Editing")]
    assert edits == ["Editing task_sources.py (2 times)", "Editing check_script.py (2 times)"]


def test_worker_steps_limit_and_running_tail() -> None:
    steps = task_sources.worker_steps(FIXTURES / "worker_ok.log", limit=1, running=True)
    assert len(steps) == 1
    assert steps[0]["status"] == "running"
    assert steps[0]["name"] == "Checking the result"
    assert len(steps[0]["name"]) <= task_sources.NAME_LIMIT
    assert len(steps[0]["command"]) <= task_sources.COMMAND_LIMIT


def test_worker_steps_caps_a_long_command(tmp_path: Path) -> None:
    log = tmp_path / "long-command.log"
    log.write_text("$ echo " + "x" * 900 + "\nxx\n", encoding="utf-8")
    (step,) = task_sources.worker_steps(log)
    assert len(step["command"]) == task_sources.COMMAND_LIMIT
    assert step["detail"] == "xx"


def test_worker_steps_missing_log_is_empty() -> None:
    assert task_sources.worker_steps(FIXTURES / "nope.log") == []


def test_log_failure_maps_a_transport_drop() -> None:
    failure = task_sources.log_failure(FIXTURES / "worker_econnreset.log")
    assert failure["code"] == "provider.transport"
    assert failure["reason"].startswith("Transport: ECONNRESET")
    assert failure["fix"] == (
        "Run the job again, or on the other provider (OpenCode Go or Hive)."
    )
    assert "\x1b" not in failure["reason"]


def test_log_failure_maps_rate_limit_and_unknown(tmp_path: Path) -> None:
    limited = tmp_path / "limited.log"
    limited.write_text("starting\nError: 429 rate limit reached for this key\n", encoding="utf-8")
    assert task_sources.log_failure(limited)["code"] == "provider.rate_limit"

    unknown = tmp_path / "unknown.log"
    unknown.write_text("starting\nError: something else broke\n", encoding="utf-8")
    failure = task_sources.log_failure(unknown)
    assert failure["code"] == "worker.error"
    assert failure["reason"] == "something else broke"
    assert failure["fix"] == tasks.GENERIC_FIX


# --- conductor adapter ----------------------------------------------------------


def test_conductor_tasks_builds_steps_and_failures() -> None:
    rows = task_sources.conductor_tasks(FIXTURES)
    by_slug = {row["meta"]["slug"]: row for row in rows}
    assert set(by_slug) == {"orbit-cable", "quiet-harbour"}

    failed = by_slug["orbit-cable"]
    assert failed["id"] == "conductor-orbit-cable"
    assert failed["kind"] == "conductor"
    assert failed["status"] == "failed"
    assert [step["status"] for step in failed["steps"]] == ["done", "failed"]
    assert failed["failure"]["code"] == "conductor.needs_you"
    assert "50-60" in failed["failure"]["reason"]
    assert failed["failure"]["fix"] == (
        "Open the video page: retry, switch model, or add a note."
    )

    done = by_slug["quiet-harbour"]
    assert done["status"] == "done"
    assert done["failure"] is None
    assert [step["name"] for step in done["steps"]] == ["01_research", "03_script"]
    assert done["steps"][1]["status"] == "done"


def test_conductor_task_with_a_live_lock_is_running(tmp_path: Path) -> None:
    prod = tmp_path / "productions" / "orbit-cable"
    prod.mkdir(parents=True)
    for name in ("conductor.json", "events.jsonl"):
        (prod / name).write_bytes((FIXTURES / "productions" / "orbit-cable" / name).read_bytes())
    (prod / ".conductor.lock").write_text(
        json.dumps({"pid": os.getpid(), "stage": "03_script", "started": "2026-11-27T10:00:00Z"}),
        encoding="utf-8",
    )
    (tmp_path / "productions" / "no-conductor").mkdir()  # skipped: no conductor.json

    (row,) = task_sources.conductor_tasks(tmp_path)
    assert row["status"] == "running"
    assert row["failure"] is None
    assert row["pid"] == os.getpid()


# --- CLI ------------------------------------------------------------------------


def test_cli_start_end_why_round_trip(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    log = root / ".work" / "logs" / "job.log"
    log.parent.mkdir(parents=True)
    log.write_text((FIXTURES / "worker_econnreset.log").read_text(encoding="utf-8"), encoding="utf-8")

    assert tasks.main(["start", "--root", str(root), "--kind", "worker", "--title", "Fetch numbers",
                       "--pid", "999999", "--log", str(log), "--meta", "job=fetch"]) == 0
    task_id = capsys.readouterr().out.strip()
    assert tasks.ID_RE.match(task_id)

    assert tasks.main(["step", task_id, "--root", str(root), "--name", "videos.list",
                       "--detail", "16 rows"]) == 0
    capsys.readouterr()
    assert tasks.main(["end", task_id, "--root", str(root), "--exit", "1"]) == 0
    capsys.readouterr()

    assert tasks.main(["why", task_id, "--root", str(root)]) == 0
    shown = capsys.readouterr().out
    assert "code: provider.transport" in shown
    assert "reason: Transport: ECONNRESET" in shown
    assert "failed step: videos.list" in shown
    assert "Run the job again, or on the other provider" in shown

    assert tasks.main(["list", "--root", str(root), "--status", "failed", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [row["status"] for row in rows] == ["failed"]
    assert rows[0]["log"] == ".work/logs/job.log"

    assert tasks.main(["why", "latest-failed", "--root", str(root)]) == 0
    assert task_id in capsys.readouterr().out


def test_cli_exit_zero_is_done_and_fail_command(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert tasks.main(["start", "--root", str(root), "--title", "Green run"]) == 0
    ok_id = capsys.readouterr().out.strip()
    assert tasks.main(["end", ok_id, "--root", str(root), "--exit", "0"]) == 0
    capsys.readouterr()
    assert tasks.get(root, ok_id)["status"] == "done"

    assert tasks.main(["start", "--root", str(root), "--kind", "agent", "--title", "Odd job"]) == 0
    bad_id = capsys.readouterr().out.strip()
    assert tasks.main(["fail", bad_id, "--root", str(root), "--reason", "The key was rejected.",
                       "--code", "api.unauthorized", "--fix", "Rotate the key.",
                       "--detail", "401"]) == 0
    capsys.readouterr()
    failure = tasks.get(root, bad_id)["failure"]
    assert failure == {"reason": "The key was rejected.", "code": "api.unauthorized",
                       "detail": "401", "fix": "Rotate the key."}


def test_cli_rejects_an_escaping_id(root: Path) -> None:
    with pytest.raises(SystemExit):
        tasks.main(["step", "../x", "--root", str(root), "--name", "nope"])
    with pytest.raises(SystemExit):
        tasks.main(["why", "../../etc/passwd", "--root", str(root)])


def test_module_entry_point_runs(root: Path) -> None:
    env = dict(os.environ, PYTHONPATH=str(REPO))
    result = subprocess.run(
        [sys.executable, "-m", "studio.tasks", "start", "--root", str(root),
         "--kind", "worker", "--title", "Module run"],
        cwd=str(REPO), capture_output=True, text=True, env=env, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert tasks.ID_RE.match(result.stdout.strip())


# --- helpers --------------------------------------------------------------------


def _dead_pid() -> int:
    """A pid that has certainly exited: a finished child of this process."""
    child = subprocess.run([sys.executable, "-c", "pass"], check=False)
    _ = child
    process = subprocess.Popen([sys.executable, "-c", "pass"])
    process.wait()
    return int(process.pid)


def _force_status(root: Path, task_id: str, status: str) -> None:
    """Rewrite a task's status: what an externally started worker leaves behind."""
    path = root / ".work" / "tasks" / f"{task_id}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["status"] = status
    data["ended"] = None
    path.write_text(json.dumps(data), encoding="utf-8")


def _write_task(
    folder: Path,
    task_id: str,
    status: str,
    *,
    started: str,
    pid: int | None = None,
) -> None:
    data = {
        "id": task_id,
        "kind": task_id.split("-", 1)[1],
        "title": task_id.split("-", 2)[-1],
        "status": status,
        "pid": pid,
        "started": started,
        "ended": started if status != "running" else None,
        "log": None,
        "meta": {},
        "steps": [],
        "failure": None,
    }
    (folder / f"{task_id}.json").write_text(json.dumps(data), encoding="utf-8")
