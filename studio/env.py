"""`.env` loading without a third-party dependency."""

from __future__ import annotations

import os
from pathlib import Path

from . import paths


def load_env(path: Path | None = None) -> None:
    """Load KEY=VALUE lines from `.env` into os.environ.

    Existing environment variables always win, so shell overrides work.
    Blank values (`KEY=`) are skipped rather than written empty. Values are
    never logged.
    """
    env_path = Path(path) if path is not None else paths.ROOT / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if not key or not value:
            continue
        if key in os.environ:
            continue
        os.environ[key] = value
