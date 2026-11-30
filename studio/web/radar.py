"""Niche Radar for the browser: snapshots on disk, the scan launcher and its status.

The radar tool (`tools/niche-radar/radar.py`, driven by `studio radar --run`) owns the
measurement and writes `research/niches/radar-<date>.json`. This module only reads those
files, and records the scan's PID so a second click cannot start a second scan.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from studio.conductor import state
from studio.web import data, runner

SNAPSHOT_DIR = Path("research") / "niches"
PID_REL = Path(".work") / "radar.pid"
LOG_REL = Path(".work") / "logs" / "radar.log"
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATE_IN_NAME = re.compile(r"^radar-(\d{4}-\d{2}-\d{2})\.json$")
STATUS_LINES = 20


def dates(root: Path) -> list[str]:
    """Snapshot dates, newest first, from `radar-<date>.json` file names."""
    directory = Path(root) / SNAPSHOT_DIR
    if not directory.is_dir():
        return []
    found: list[str] = []
    for path in directory.iterdir():
        match = _DATE_IN_NAME.match(path.name)
        if match and path.is_file():
            found.append(match.group(1))
    return sorted(found, reverse=True)


def load(root: Path, day: str) -> dict | None:
    """One snapshot, or None when the date is malformed, unsafe or not on disk."""
    if not DATE_PATTERN.match(day):
        return None
    path = Path(root) / SNAPSHOT_DIR / f"radar-{day}.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def snapshots(root: Path) -> dict:
    """`{"dates": [...], "snapshot": <newest snapshot or null>}` for the first page load."""
    found = dates(root)
    return {"dates": found, "snapshot": load(root, found[0]) if found else None}


def log_path(root: Path) -> Path:
    return Path(root) / LOG_REL


def read_pid(root: Path) -> int | None:
    """The recorded scan PID, or None when the file is missing or not a number."""
    try:
        value = int((Path(root) / PID_REL).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    return value if value > 0 else None


def running(root: Path) -> bool:
    """A recorded PID that is still alive counts as a scan in progress; a stale one does not."""
    pid = read_pid(root)
    return pid is not None and state.pid_alive(pid)


def start(root: Path) -> int:
    """Launch `studio radar --run` detached and record its PID. No shell, explicit argv."""
    root = Path(root)
    binary = runner.studio_bin(root)
    if not Path(binary).is_file():
        raise FileNotFoundError(binary)
    pid = runner.launch([binary, "radar", "--run"], log_path(root), root)
    pid_file = root / PID_REL
    pid_file.parent.mkdir(parents=True, exist_ok=True)
    pid_file.write_text(f"{pid}\n", encoding="utf-8")
    return pid


def status(root: Path) -> dict:
    """Whether a scan is running, plus the last lines of its log with secrets masked."""
    return {
        "running": running(root),
        "log_tail": data.tail_log(log_path(root), STATUS_LINES),
    }


__all__ = [
    "DATE_PATTERN",
    "LOG_REL",
    "PID_REL",
    "SNAPSHOT_DIR",
    "STATUS_LINES",
    "dates",
    "load",
    "log_path",
    "read_pid",
    "running",
    "snapshots",
    "start",
    "status",
]
