"""Recently deleted videos: move a production aside, bring it back, remove it for good.

Pure filesystem work (no FastAPI imports). `studio/web/app.py` turns a `TrashError`
into the matching HTTP status.

A delete is a single `os.rename` within `productions/`, so the folder is never copied
and a half-moved video cannot exist. Each delete lands in
`productions/_trash/<slug>__<UTC stamp>/`; a second delete of the same slug in the
same second gets a `-2` suffix.
"""

from __future__ import annotations

import datetime as dt
import os
import re
import shutil
from pathlib import Path

from studio.conductor import state
from studio.web import data

TRASH = "_trash"
STAMP = "%Y%m%dT%H%M%SZ"
# `<slug>__20261128T101500Z`, optionally `-2` for a repeat within the same second.
ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*__\d{8}T\d{6}Z(-\d+)?$")
_STAMP_PATTERN = re.compile(r"__(\d{8}T\d{6}Z)")


class TrashError(Exception):
    """A refused move, restore or purge: carries the status the API should answer."""

    def __init__(self, status: int, detail: str) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail


def trash_dir(root: Path) -> Path:
    return Path(root) / "productions" / TRASH


def _size(path: Path) -> int:
    total = 0
    for item in path.rglob("*"):
        try:
            if item.is_file() and not item.is_symlink():
                total += item.stat().st_size
        except OSError:
            continue
    return total


def _deleted_at(name: str, folder: Path) -> str:
    match = _STAMP_PATTERN.search(name)
    if match is None:
        try:
            moment = dt.datetime.fromtimestamp(folder.stat().st_mtime, dt.UTC)
        except OSError:
            moment = dt.datetime.now(dt.UTC)
        return moment.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    stamp = dt.datetime.strptime(match.group(1), STAMP).replace(tzinfo=dt.UTC)
    return stamp.isoformat().replace("+00:00", "Z")


def _slug_of(trash_id: str) -> str:
    return trash_id.split("__", 1)[0]


def row(entry: Path) -> dict:
    """One trash folder as the Home screen needs it."""
    return {
        "id": entry.name,
        "slug": _slug_of(entry.name),
        "title": data.production_title(entry),
        "deleted_at": _deleted_at(entry.name, entry),
        "size_bytes": _size(entry),
    }


def entries(root: Path) -> list[dict]:
    """Every trash folder, newest first."""
    base = trash_dir(root)
    if not base.is_dir():
        return []
    rows = [
        row(entry)
        for entry in base.iterdir()
        if entry.is_dir() and not entry.is_symlink() and ID_PATTERN.match(entry.name)
    ]
    rows.sort(key=lambda item: (item["deleted_at"], item["id"]), reverse=True)
    return rows


def _entry(root: Path, trash_id: str) -> Path:
    """The trash folder `trash_id` names; refuses anything that is not one of ours."""
    if not ID_PATTERN.match(trash_id):
        raise TrashError(404, "That is not a recently deleted video.")
    base = trash_dir(root)
    entry = base / trash_id
    if entry.parent.resolve() != base.resolve() or entry.is_symlink():
        # A link could point anywhere; a deeper path could escape productions/_trash.
        raise TrashError(403, "That recently deleted video cannot be touched.")
    if not entry.is_dir():
        raise TrashError(404, "That recently deleted video is gone.")
    return entry


def _live_lock(root: Path, slug: str) -> bool:
    lock = state.read_lock(root, slug)
    return bool(lock) and state.pid_alive(lock.get("pid"))


def delete(root: Path, slug: str, now: dt.datetime | None = None) -> dict:
    """Move `productions/<slug>` into the trash. One atomic rename, nothing copied."""
    root = Path(root)
    if not data.valid_slug(slug):
        raise TrashError(404, f"No video named {slug!r}.")
    prod = root / "productions" / slug
    if prod.is_symlink():
        raise TrashError(403, "This video is a link, so it cannot be moved.")
    if not prod.is_dir():
        raise TrashError(404, f"No video named {slug!r}.")
    reason = data.protected_productions(root).get(slug)
    if reason:
        raise TrashError(403, reason)
    if _live_lock(root, slug):
        raise TrashError(409, "This video is being worked on right now.")

    base = trash_dir(root)
    base.mkdir(parents=True, exist_ok=True)
    moment = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    stem = f"{slug}__{moment.strftime(STAMP)}"
    name, suffix = stem, 2
    while (base / name).exists() or (base / name).is_symlink():
        name = f"{stem}-{suffix}"
        suffix += 1

    target = base / name
    os.rename(prod, target)
    return row(target)


def restore(root: Path, trash_id: str) -> dict:
    """Rename a trash folder back to `productions/<slug>`."""
    root = Path(root)
    entry = _entry(root, trash_id)
    slug = _slug_of(trash_id)
    if not data.valid_slug(slug):
        raise TrashError(400, "That is not a recently deleted video.")
    target = root / "productions" / slug
    if target.exists() or target.is_symlink():
        raise TrashError(409, f"A video named {slug!r} is back already.")
    os.rename(entry, target)
    return {"id": trash_id, "slug": slug, "restored": True}


def purge(root: Path, trash_id: str, confirm: str) -> dict:
    """Remove ONE trash folder for good; `confirm` must be the slug, typed exactly."""
    root = Path(root)
    entry = _entry(root, trash_id)
    slug = _slug_of(trash_id)
    if confirm.strip() != slug:
        raise TrashError(400, f"Type {slug} to confirm.")
    shutil.rmtree(entry)
    return {"id": trash_id, "slug": slug, "removed": True}


__all__ = [
    "ID_PATTERN",
    "TRASH",
    "TrashError",
    "delete",
    "entries",
    "purge",
    "restore",
    "row",
    "trash_dir",
]
