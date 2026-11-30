"""Live pipeline state for the browser: the `/pipeline` payload and its SSE stream.

Everything here reads the files the conductor writes, so the dashboard never has to
hold state of its own. A production made before the conductor has no `conductor.json`;
reporting on it must not create one, hence `legacy` and read-only helpers only.
"""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import AsyncIterator, Awaitable, Callable

from studio.conductor import engine, opus, registry, state

# Changing any of these means the page should refresh.
WATCHED: tuple[str, ...] = (
    state.EVENTS_FILE,
    "gates.json",
    state.NOTES_FILE,
    state.LOCK_FILE,
    "usage.jsonl",
)

# The Tasks tab watches the registry and the worker logs, plus every production's
# event log and conductor lock (both change as a video build advances).
TASK_DIRS: tuple[str, ...] = (".work/tasks", ".work/logs")
TASK_PRODUCTION_FILES: tuple[str, ...] = (state.EVENTS_FILE, state.LOCK_FILE)

SCAN_SECONDS = 2.0
MAX_SECONDS = 30 * 60


def pipeline_payload(root: Path, slug: str) -> dict:
    """Stages, run state, Opus budget and the last 50 events for one production."""
    root = Path(root)
    pipeline = registry.load_pipeline(root)
    stages = engine.stage_status(root, slug)
    return {
        "legacy": not state.conductor_path(root, slug).is_file(),
        "running": any(row.get("status") == "running" for row in stages),
        "stages": stages,
        "budget": {
            "used": opus.budget_used(root, slug),
            "limits": dict(pipeline.opus.budget),
        },
        "events": state.read_events(root, slug)[-50:],
    }


def newest_mtime(root: Path, slug: str) -> float:
    """Newest mtime among the files the conductor appends to; 0.0 when none exist."""
    prod = state.production_dir(root, slug)
    newest = 0.0
    for name in WATCHED:
        try:
            newest = max(newest, (prod / name).stat().st_mtime)
        except OSError:
            continue
    return newest


def updates_loop_end() -> float:
    """When this stream must stop even if nothing changed (30 minutes)."""
    return time.monotonic() + MAX_SECONDS


async def updates(
    root: Path,
    slug: str,
    stop: Callable[[], Awaitable[bool]] | None = None,
) -> AsyncIterator[str]:
    """SSE frames: one `update` now, then one whenever a watched file changes.

    `stop` is the client-disconnect probe, so a browser tab that goes away does not
    leave a thread reading files for half an hour.
    """
    deadline = updates_loop_end()
    last: float | None = None
    while True:
        if stop is not None and await stop():
            return
        stamp = newest_mtime(root, slug)
        if stamp != last:
            last = stamp
            payload = json.dumps(pipeline_payload(root, slug))
            yield f"event: update\ndata: {payload}\n\n"
        if time.monotonic() >= deadline:
            return
        await asyncio.sleep(SCAN_SECONDS)


def newest_task_mtime(root: Path) -> float:
    """Newest mtime under `.work/tasks`, `.work/logs`, or a production's events/lock."""
    root = Path(root)
    newest = 0.0
    for folder in TASK_DIRS:
        try:
            entries = list((root / folder).iterdir())
        except OSError:
            continue
        for path in entries:
            try:
                newest = max(newest, path.stat().st_mtime)
            except OSError:
                continue
    try:
        productions = list((root / "productions").iterdir())
    except OSError:
        productions = []
    for prod in productions:
        for name in TASK_PRODUCTION_FILES:
            try:
                newest = max(newest, (prod / name).stat().st_mtime)
            except OSError:
                continue
    return newest


async def task_updates(
    root: Path,
    stop: Callable[[], Awaitable[bool]] | None = None,
) -> AsyncIterator[str]:
    """SSE frames: one `tick` now, then one whenever a task file changes.

    A tick carries no data beyond its stamp: the page refetches `/api/tasks`, which is
    the only place that knows how a task should be worded.
    """
    deadline = updates_loop_end()
    last: float | None = None
    while True:
        if stop is not None and await stop():
            return
        stamp = newest_task_mtime(root)
        if stamp != last:
            last = stamp
            yield f"event: tick\ndata: {json.dumps({'at': stamp})}\n\n"
        if time.monotonic() >= deadline:
            return
        await asyncio.sleep(SCAN_SECONDS)


__all__ = [
    "MAX_SECONDS",
    "SCAN_SECONDS",
    "TASK_DIRS",
    "WATCHED",
    "newest_mtime",
    "newest_task_mtime",
    "pipeline_payload",
    "task_updates",
    "updates",
]
