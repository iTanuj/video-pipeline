"""Run one cheap-model worker through `scripts/oc_worker.sh` (tier 1 by default).

Environment is passed straight through, so the caller (or a test) controls
OC_BIN, OC_LOG_DIR, OC_USAGE and OC_IDLE_SECONDS exactly as the script documents.
While the child runs, `productions/<slug>/.conductor.lock` names it, which is how
`stage_status` reports a live stage and how a second `run` refuses to start.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import jobs, state

# The patterns scripts/oc_worker.sh treats as a provider transport error.
TRANSPORT_MARKERS: tuple[str, ...] = (
    "Transport: ",
    "ECONNRESET",
    "socket connection was closed",
    "Invalid or expired token",
    "WATCHDOG:",
)


def job_name(slug: str, stage: str, attempt: int | str) -> str:
    return f"cond_{slug}_{stage}_{attempt}"


def log_dir(root: Path) -> Path:
    override = os.environ.get("OC_LOG_DIR")
    return Path(override) if override else Path(root) / ".work" / "logs"


def log_path(root: Path, job: str) -> Path:
    return log_dir(root) / f"{job}.log"


def log_text(root: Path, job: str) -> str:
    """The job's log (its first attempt too, which oc_worker renames to .try1.log)."""
    chunks = []
    for path in (log_path(root, job), log_dir(root) / f"{job}.try1.log"):
        if path.is_file():
            chunks.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(chunks)


def is_transport_failure(exit_code: int, log: str) -> bool:
    """True for a watchdog stop (124) or a provider transport marker in the log."""
    if exit_code == 124:
        return True
    return any(marker in log for marker in TRANSPORT_MARKERS)


def run_llm(
    root: Path,
    slug: str,
    stage: str,
    attempt: int | str,
    model: str,
    *,
    prompt: Path | None = None,
) -> int:
    """Run the worker for one attempt; returns oc_worker.sh's exit code."""
    root = Path(root)
    prompt_file = Path(prompt) if prompt is not None else jobs.prompt_path(root, slug, stage, attempt)
    job = job_name(slug, stage, attempt)
    command = [
        str(root / "scripts" / "oc_worker.sh"),
        job,
        str(prompt_file),
        model,
    ]
    process = subprocess.Popen(
        command,
        cwd=str(root),
        env=dict(os.environ),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    state.write_lock(root, slug, process.pid, stage)
    try:
        process.communicate()
    finally:
        state.clear_lock(root, slug)
    return process.returncode
