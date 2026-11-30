"""Launch a long `studio` command without blocking the web request.

The child gets its own session (`start_new_session=True`) so it keeps running when
the request ends, writes to one log file, and inherits `STUDIO_ROOT` so it works on
the same repo the dashboard serves. The argument list is always explicit: no
`shell=True`, so a topic or slug can never be read as a command.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from studio import paths


def log_path(root: Path, slug: str) -> Path:
    """Where a production's conductor output goes: `.work/logs/conductor_<slug>.log`."""
    return Path(root) / ".work" / "logs" / f"conductor_{slug}.log"


def studio_bin(root: Path) -> str:
    return str(Path(root) / ".venv" / "bin" / "studio")


def launch(args: list[str], log_path: Path, root: Path | None = None) -> int:
    """Start `args` detached, stdout+stderr appended to `log_path`. Returns the PID."""
    root = Path(root) if root is not None else paths.ROOT
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["STUDIO_ROOT"] = str(root)
    with log_path.open("ab") as log:
        process = subprocess.Popen(  # noqa: S603 - fixed binary, explicit argv
            list(args),
            cwd=str(root),
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=env,
        )
    return int(process.pid)


__all__ = ["launch", "log_path", "studio_bin"]
