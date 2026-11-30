"""scripts/oc_worker.sh stops a silent run, retries once, and leaves a chatty run alone.

A stub stands in for `opencode`, so nothing calls a model.
"""
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "oc_worker.sh"


def _run(tmp_path: Path, stub_body: str) -> tuple[subprocess.CompletedProcess, Path, Path]:
    stub = tmp_path / "fake_opencode"
    stub.write_text("#!/usr/bin/env bash\n" + stub_body + "\n")
    stub.chmod(0o755)
    prompt = tmp_path / "job.md"
    prompt.write_text("do nothing\n")
    logs, usage = tmp_path / "logs", tmp_path / "usage.jsonl"
    env = dict(
        os.environ,
        OC_BIN=str(stub),
        OC_NO_TASKS="1",  # tests must not appear in the app's Tasks tab
        OC_LOG_DIR=str(logs),
        OC_USAGE=str(usage),
        OC_IDLE_SECONDS="2",
        OC_POLL_SECONDS="1",
    )
    proc = subprocess.run(
        ["bash", str(SCRIPT), "wd_test", str(prompt), "stub/model"],
        env=env, capture_output=True, text=True, timeout=60,
    )
    return proc, logs, usage


def test_silent_run_is_stopped_and_retried_once(tmp_path):
    proc, logs, usage = _run(tmp_path, "echo started; sleep 30")
    assert proc.returncode == 124
    assert "WATCHDOG: " in (logs / "wd_test.try1.log").read_text()
    assert "WATCHDOG: " in (logs / "wd_test.log").read_text()
    row = json.loads(usage.read_text().splitlines()[-1])
    assert row["exit"] == 124 and row["seconds"] < 30


def test_run_that_keeps_writing_is_not_stopped(tmp_path):
    proc, logs, _ = _run(tmp_path, "for i in 1 2 3 4 5; do echo tick $i; sleep 1; done; exit 0")
    assert proc.returncode == 0
    assert "WATCHDOG" not in (logs / "wd_test.log").read_text()
    assert not (logs / "wd_test.try1.log").exists()


def test_quality_failure_is_not_retried(tmp_path):
    proc, logs, _ = _run(tmp_path, "echo failed; exit 3")
    assert proc.returncode == 3
    assert not (logs / "wd_test.try1.log").exists()
