"""FFmpeg/ffprobe helpers, ported from the v1 pipeline's checkpoint.py and qa.py.

Every media claim is re-measured here with real subprocesses rather than
trusting an earlier stage's word. Missing, zero-byte and truncated files all
answer None/False so callers simply re-render.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

_FFMPEG_FULL = Path("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg")
FFMPEG = (
    str(_FFMPEG_FULL)
    if _FFMPEG_FULL.is_file()
    else (shutil.which("ffmpeg") or "ffmpeg")
)
_FFPROBE_FULL = Path("/opt/homebrew/opt/ffmpeg-full/bin/ffprobe")
FFPROBE = (
    str(_FFPROBE_FULL)
    if _FFPROBE_FULL.is_file()
    else (shutil.which("ffprobe") or "ffprobe")
)

DEFAULT_TOLERANCE = 0.1


def probe(path: str | Path) -> dict | None:
    """Raw ffprobe JSON for a media file, or None when it is missing/unreadable."""
    target = Path(path)
    if not target.exists() or not target.is_file():
        return None
    try:
        proc = subprocess.run(
            [
                FFPROBE,
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(target),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def duration_of(path: str | Path) -> float | None:
    """Media duration in seconds from ffprobe, or None when unreadable."""
    data = probe(path)
    if not data:
        return None
    raw = (data.get("format") or {}).get("duration")
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def clip_ok(
    path: str | Path, expected_duration: float, tol: float = DEFAULT_TOLERANCE
) -> bool:
    """True when `path` is a readable media file within `tol` of `expected_duration`.

    Missing, zero-byte, text-instead-of-video and truncated files all answer
    False, so the caller simply re-renders.
    """
    try:
        expected = float(expected_duration)
    except (TypeError, ValueError):
        return False
    if expected <= 0:
        return False

    actual = duration_of(path)
    if actual is None:
        return False
    return abs(actual - expected) <= tol


def run_ffmpeg(args: list[str], timeout: int = 900) -> str:
    """Run ffmpeg and return its log stream (filters write their findings to stderr)."""
    proc = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.stderr or ""
