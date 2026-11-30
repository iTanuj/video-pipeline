"""Production state for the conductor: conductor.json, events.jsonl, notes.jsonl, the lock.

The filesystem is the source of truth. Every write is append-only except
conductor.json (written once by `studio make`) and the lock (owned by the child).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path

CONDUCTOR_FILE = "conductor.json"
EVENTS_FILE = "events.jsonl"
NOTES_FILE = "notes.jsonl"
LOCK_FILE = ".conductor.lock"
GATES_DIR = "gate_reviews"

# Every event the conductor may append. "recovered" exists for a stale lock.
EVENT_TYPES: tuple[str, ...] = (
    "started",
    "finished",
    "accept_failed",
    "correction",
    "reviewer",
    "needs_you",
    "gate_waiting",
    "gate_approved",
    "gate_auto_approved",
    "gate_auto_rejected",
    "provider_fallback",
    "budget_refused",
    "skipped",
    "recovered",
)


def utc_now() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def production_dir(root: Path, slug: str) -> Path:
    return Path(root) / "productions" / slug


def conductor_path(root: Path, slug: str) -> Path:
    return production_dir(root, slug) / CONDUCTOR_FILE


def events_path(root: Path, slug: str) -> Path:
    return production_dir(root, slug) / EVENTS_FILE


def notes_path(root: Path, slug: str) -> Path:
    return production_dir(root, slug) / NOTES_FILE


def lock_path(root: Path, slug: str) -> Path:
    return production_dir(root, slug) / LOCK_FILE


def usage_path(root: Path, slug: str) -> Path:
    return production_dir(root, slug) / "usage.jsonl"


def slugify(topic: str, limit: int = 48) -> str:
    """Lowercase, a-z0-9 and single dashes, at most `limit` chars."""
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")[:limit].strip("-")
    return slug or "production"


def write_conductor(
    root: Path,
    slug: str,
    *,
    topic: str,
    format: str = "long",  # noqa: A002 - matches the conductor.json field name
    style: str | None = None,
    gates: dict[str, str] | None = None,
) -> dict:
    """Create (or overwrite) productions/<slug>/conductor.json."""
    prod = production_dir(root, slug)
    prod.mkdir(parents=True, exist_ok=True)
    data = {
        "slug": slug,
        "topic": topic,
        "format": format,
        "style": style,
        "gates": dict(gates or {}),
        "created": utc_now(),
    }
    conductor_path(root, slug).write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf-8"
    )
    return data


def read_conductor(root: Path, slug: str) -> dict:
    """The production's conductor.json; a defaults dict when it does not exist yet.

    Reading never writes: `studio conductor status` reports on productions that
    predate the conductor (the lottery pilot, for example).
    """
    path = conductor_path(root, slug)
    data: dict = {}
    if path.is_file():
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            data = loaded
    return {
        "slug": slug,
        "topic": str(data.get("topic") or ""),
        "format": str(data.get("format") or "long"),
        "style": data.get("style"),
        "gates": dict(data.get("gates") or {}),
        "created": data.get("created"),
    }


def append_event(
    root: Path,
    slug: str,
    stage: str,
    event: str,
    *,
    attempt: int | str | None = None,
    model: str | None = None,
    detail: str = "",
) -> dict:
    """Append one row to events.jsonl. Unknown event names are a programming error."""
    if event not in EVENT_TYPES:
        raise ValueError(f"unknown conductor event {event!r}")
    row = {
        "at": utc_now(),
        "stage": stage,
        "event": event,
        "attempt": attempt,
        "model": model,
        "detail": " ".join(str(detail or "").split())[:2000],
    }
    path = events_path(root, slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def read_events(root: Path, slug: str) -> list[dict]:
    path = events_path(root, slug)
    if not path.is_file():
        return []
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def add_note(root: Path, slug: str, anchor: str, text: str, by: str = "user") -> dict:
    """Add a note anchored to a script line / cue / timestamp ("L14", "C3", "t=83.2")."""
    row = {"at": utc_now(), "anchor": str(anchor), "text": str(text), "by": by}
    path = notes_path(root, slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def read_notes(root: Path, slug: str) -> list[dict]:
    path = notes_path(root, slug)
    if not path.is_file():
        return []
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def write_lock(root: Path, slug: str, pid: int, stage: str) -> None:
    path = lock_path(root, slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"pid": int(pid), "stage": stage, "started": utc_now()}
    path.write_text(json.dumps(payload) + "\n", encoding="utf-8")


def read_lock(root: Path, slug: str) -> dict | None:
    path = lock_path(root, slug)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def clear_lock(root: Path, slug: str) -> None:
    lock_path(root, slug).unlink(missing_ok=True)


def pid_alive(pid: object) -> bool:
    """True when `pid` names a live process. PermissionError means it exists."""
    try:
        value = int(pid)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False
    if value <= 0:
        return False
    try:
        os.kill(value, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True
