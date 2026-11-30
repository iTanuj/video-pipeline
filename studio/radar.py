"""`studio radar`: weekly Niche Radar run and digest display.

Thin wrapper over `tools/niche-radar/radar.py`: the tool owns the measurement, this
module only hands it the repo paths, forwards the flags and surfaces the digest.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TOOL = Path("tools") / "niche-radar" / "radar.py"
OUT_DIR = Path("research") / "niches"
CACHE_DIR = Path(".cache") / "niche-radar"


def command(
    root: Path,
    *,
    report_only: bool = False,
    niches: str | None = None,
    max_queries_per_niche: int | None = None,
    channels_per_niche: int | None = None,
    candidates_per_niche: int | None = None,
    window: str | None = None,
    python: str | None = None,
) -> list[str]:
    """The radar invocation for this repo. Same interpreter, repo-root cwd."""
    root = Path(root)
    cmd = [
        python or sys.executable,
        str(root / TOOL),
        "--out", str(root / OUT_DIR),
        "--cache", str(root / CACHE_DIR),
    ]
    if report_only:
        cmd.append("--report-only")
    if niches:
        cmd += ["--niches", niches]
    if max_queries_per_niche is not None:
        cmd += ["--max-queries-per-niche", str(max_queries_per_niche)]
    if channels_per_niche is not None:
        cmd += ["--channels-per-niche", str(channels_per_niche)]
    if candidates_per_niche is not None:
        cmd += ["--candidates-per-niche", str(candidates_per_niche)]
    if window:
        cmd += ["--window", window]
    return cmd


def newest_digest(root: Path) -> Path | None:
    """Newest `research/niches/radar-<date>.md`, by filename (the date is in the name)."""
    directory = Path(root) / OUT_DIR
    if not directory.is_dir():
        return None
    digests = sorted(directory.glob("radar-*.md"))
    return digests[-1] if digests else None


def table(markdown: str) -> str:
    """The digest's summary table (the first markdown table), without the rest."""
    rows: list[str] = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            rows.append(line.rstrip())
        elif rows:
            break
    return "\n".join(rows)


def run(root: Path, **flags) -> tuple[int, Path | None]:
    """Run the radar; returns (exit code, digest path)."""
    root = Path(root)
    completed = subprocess.run(
        command(root, **flags),
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    if completed.returncode != 0:
        if completed.stdout:
            sys.stderr.write(completed.stdout)
        return completed.returncode, None
    printed = completed.stdout.strip().splitlines()
    if printed:
        candidate = Path(printed[-1].strip())
        if not candidate.is_absolute():
            candidate = root / candidate
        if candidate.is_file():
            return 0, candidate
    return 0, newest_digest(root)
