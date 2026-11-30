"""A file-backed task registry: one small JSON file per task under `.work/tasks/`.

Every job the studio starts (a script run, a coding worker, a conductor, an ad-hoc
agent) records what it did and, when it fails, *why* in words a person can act on:

    with tasks.task("Refresh channel numbers", kind="script", root=root) as t:
        with t.step("videos.list (16 ids)") as s:
            s.note("16 rows")

A failure is `{"reason", "code", "detail", "fix"}`. Code raises `TaskFailure` when it
knows the cause; anything else becomes `error.<ExceptionType>` with the traceback tail.
Writes are atomic (temp file in the same folder, then `os.replace`) and every stored
string passes `redact`, so a key can never land on disk.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

from . import paths
from .conductor.state import pid_alive, utc_now

TASKS_DIR = Path(".work") / "tasks"
KINDS: tuple[str, ...] = ("script", "worker", "conductor", "agent")
STATUSES: tuple[str, ...] = ("running", "done", "failed", "stale")
KEEP_TASKS = 200
MAX_AGE_DAYS = 14
TITLE_SLUG_LIMIT = 40
GENERIC_FIX = "Read the detail, fix the cause, run it again."
PROVIDER_FIX = "Run the job again, or on the other provider (OpenCode Go or Hive)."

# Strict on purpose: this is the only thing standing between a request value and a path.
ID_RE = re.compile(
    r"^(?P<stamp>\d{8}T\d{10})-(?:script|worker|conductor|agent)-(?P<slug>[a-z0-9][a-z0-9-]{0,39})$"
)

STALE_FAILURE: dict[str, str] = {
    "reason": "The process ended without reporting a result.",
    "code": "task.stale",
    "detail": "The task was still marked running but its pid is gone.",
    "fix": "Run the job again and read its log.",
}

_SECRET_NAME_PARTS = ("KEY", "TOKEN", "SECRET", "PASSCODE")
_KV_RE = re.compile(r"(?i)\b(key|access_token|refresh_token|client_secret)=([^&\s\"'<>]+)")
_JSON_RE = re.compile(
    r'(?i)("(?:key|access_token|refresh_token|client_secret)"\s*:\s*")([^"]*)(")'
)
_BEARER_RE = re.compile(r"(?i)(bearer\s+)\S+")
_GOOGLE_KEY_RE = re.compile(r"AIza[0-9A-Za-z_\-]{30,}")
_ACCESS_TOKEN_RE = re.compile(r"ya29\.[0-9A-Za-z_\-.]+")
_REFRESH_TOKEN_RE = re.compile(r"1//[0-9A-Za-z_\-.]+")
_CODE_RE = re.compile(r"(?i)\b(code_verifier|code)=([^&\s\"'<>]+)")


class TaskFailure(Exception):
    """Raised by code that knows the cause: reason, stable code, fix and detail."""

    def __init__(
        self,
        reason: str,
        *,
        code: str = "error.failed",
        fix: str = GENERIC_FIX,
        detail: str = "",
    ) -> None:
        super().__init__(reason)
        self.reason = str(reason)
        self.code = str(code)
        self.fix = str(fix)
        self.detail = str(detail)

    def record(self) -> dict[str, str]:
        return {
            "reason": self.reason,
            "code": self.code,
            "detail": self.detail,
            "fix": self.fix,
        }


def redact(text: Any) -> Any:
    """Replace secrets with `<redacted>`: env values, URL/JSON params, Bearer, Google tokens."""
    if not isinstance(text, str) or not text:
        return text
    out = text
    for name, value in os.environ.items():
        if len(value) < 8:
            continue
        if any(part in name.upper() for part in _SECRET_NAME_PARTS):
            out = out.replace(value, "<redacted>")
    out = _KV_RE.sub(r"\1=<redacted>", out)
    out = _JSON_RE.sub(r"\1<redacted>\3", out)
    out = _BEARER_RE.sub(r"\1<redacted>", out)
    out = _GOOGLE_KEY_RE.sub("<redacted>", out)
    out = _ACCESS_TOKEN_RE.sub("<redacted>", out)
    out = _REFRESH_TOKEN_RE.sub("<redacted>", out)
    out = _CODE_RE.sub(r"\1=<redacted>", out)
    return out


def _redact_data(value: Any) -> Any:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {key: _redact_data(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact_data(item) for item in value]
    return value


# --- paths and ids --------------------------------------------------------------


def root_of(root: Path | str | None = None) -> Path:
    return Path(root) if root is not None else paths.ROOT


def tasks_dir(root: Path | str | None = None) -> Path:
    return root_of(root) / TASKS_DIR


def validate_id(task_id: str) -> str:
    """Raise ValueError unless `task_id` matches the strict pattern; return it."""
    text = task_id if isinstance(task_id, str) else str(task_id or "")
    if not ID_RE.match(text):
        raise ValueError(f"invalid task id {text!r}")
    return text


def task_path(root: Path | str | None, task_id: str) -> Path:
    return tasks_dir(root) / f"{validate_id(task_id)}.json"


def _slug(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(title or "").lower()).strip("-")
    return slug[:TITLE_SLUG_LIMIT].strip("-") or "task"


def new_id(kind: str, title: str, *, offset: int = 0) -> str:
    if kind not in KINDS:
        raise ValueError(f"unknown task kind {kind!r}")
    now = dt.datetime.now(dt.UTC) + dt.timedelta(microseconds=100 * offset)
    stamp = now.strftime("%Y%m%dT%H%M%S") + f"{now.microsecond // 100:04d}"
    return f"{stamp}-{kind}-{_slug(title)}"


# --- storage --------------------------------------------------------------------


def _write(path: Path, data: dict) -> None:
    """Atomic write: temp file in the same folder, fsync, then os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(_redact_data(data), indent=2, ensure_ascii=False) + "\n"
    handle_fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".task-", suffix=".tmp")
    try:
        with os.fdopen(handle_fd, "w", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _read(path: Path) -> dict | None:
    """The task dict, or None for a corrupt or half-written file (never raises)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("id") != path.stem:
        return None
    if not isinstance(data.get("title"), str) or data.get("status") not in STATUSES:
        return None
    return _normalise(data)


def _normalise(data: dict) -> dict:
    steps = data.get("steps")
    return {
        "id": data["id"],
        "kind": data.get("kind") if data.get("kind") in KINDS else "agent",
        "title": data.get("title") or "",
        "status": data.get("status"),
        "pid": data.get("pid") if isinstance(data.get("pid"), int) else None,
        "started": data.get("started"),
        "ended": data.get("ended"),
        "log": data.get("log"),
        "meta": dict(data.get("meta") or {}) if isinstance(data.get("meta"), dict) else {},
        "steps": [step for step in steps if isinstance(step, dict)]
        if isinstance(steps, list)
        else [],
        "failure": data.get("failure") if isinstance(data.get("failure"), dict) else None,
    }


def _with_live_status(data: dict) -> dict:
    """Report a dead `running` task as stale. Read-only: no file is rewritten."""
    if data["status"] != "running" or not data["pid"]:
        return data
    if pid_alive(data["pid"]):
        return data
    reported = dict(data)
    reported["status"] = "stale"
    reported["failure"] = dict(STALE_FAILURE)
    return reported


def get(root: Path | str | None, task_id: str) -> dict | None:
    """One task by id, or None. A dead running task is reported as `stale`."""
    path = task_path(root, task_id)
    data = _read(path) if path.is_file() else None
    return _with_live_status(data) if data is not None else None


def list_tasks(
    root: Path | str | None = None, status: str | None = None, limit: int = 100
) -> list[dict]:
    """Newest first. Corrupt files are skipped; dead running tasks read as stale."""
    rows: list[dict] = []
    for path in tasks_dir(root).glob("*.json"):
        if not ID_RE.match(path.stem):
            continue
        data = _read(path)
        if data is None:
            continue
        rows.append(_with_live_status(data))
    rows.sort(key=lambda row: (str(row.get("started") or ""), row["id"]), reverse=True)
    if status is not None:
        rows = [row for row in rows if row["status"] == status]
    return rows[:limit] if limit and limit > 0 else rows


def prune(root: Path | str | None = None, keep: int = KEEP_TASKS, days: int = MAX_AGE_DAYS) -> int:
    """Drop finished tasks older than `days`, and anything past the newest `keep`.

    Live running tasks are never pruned. Returns how many files were removed.
    """
    cutoff = dt.datetime.now(dt.UTC) - dt.timedelta(days=days)
    removed = 0
    kept = 0
    for row in list_tasks(root, limit=0):
        if row["status"] == "running":
            continue
        started = _parse_time(row.get("started"))
        too_old = started is not None and started < cutoff
        if kept < keep and not too_old:
            kept += 1
            continue
        task_path(root, row["id"]).unlink(missing_ok=True)
        removed += 1
    return removed


def _parse_time(value: Any) -> dt.datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


# --- failure records ------------------------------------------------------------


def _tail(text: Any, lines: int = 40) -> str:
    body = text.decode("utf-8", "replace") if isinstance(text, bytes) else str(text or "")
    return "\n".join(body.splitlines()[-lines:])


def failure_record(exc: BaseException, tb: Any = None) -> dict[str, str]:
    """A `{reason, code, detail, fix}` record for any exception."""
    if isinstance(exc, TaskFailure):
        return exc.record()
    if isinstance(exc, KeyboardInterrupt):
        return {
            "reason": "Interrupted: the run was stopped before it reported a result.",
            "code": "error.interrupted",
            "detail": "KeyboardInterrupt",
            "fix": "Run it again.",
        }
    name = type(exc).__name__
    message = str(exc).strip().splitlines()
    record = {
        "reason": f"{name}: {message[0] if message else '(no message)'}"[:500],
        "code": f"error.{name}",
        "detail": _tail("".join(traceback.format_exception(type(exc), exc, tb)), 40),
        "fix": GENERIC_FIX,
    }
    if isinstance(exc, subprocess.CalledProcessError):
        command = exc.cmd if isinstance(exc.cmd, (list, tuple)) else [exc.cmd]
        argv = json.dumps([str(part) for part in command])
        output = _tail(exc.stderr if exc.stderr else exc.output, 40)
        record["detail"] = f"command: {argv}\nexit: {exc.returncode}\n{output}".strip()
        record["fix"] = "Read the command output, fix the cause, run it again."
    return record


# --- context API ----------------------------------------------------------------


class _Tracker:
    """Shared plumbing for a task and its steps: one dict, one file, one save."""

    def __init__(self, data: dict, path: Path) -> None:
        self.data = data
        self.path = path

    def _save(self) -> None:
        _write(self.path, self.data)


class Step(_Tracker):
    def __init__(self, owner: _Task, name: str) -> None:
        self.record: dict[str, Any] = {
            "name": str(name)[:200],
            "status": "running",
            "started": utc_now(),
            "ended": None,
            "detail": "",
            "failure": None,
        }
        super().__init__(owner.data, owner.path)
        owner.data["steps"].append(self.record)
        self._save()

    def note(self, detail: Any) -> None:
        self.record["detail"] = str(detail)[:4000]
        self._save()

    def __enter__(self) -> Step:
        return self

    def __exit__(self, exc_type: Any, exc: BaseException | None, tb: Any) -> bool:
        self.record["ended"] = utc_now()
        if exc is not None:
            record = failure_record(exc, tb)
            self.record["status"] = "failed"
            self.record["failure"] = record
            if not self.record["detail"]:
                self.record["detail"] = record["detail"][:4000]
            self.data["status"] = "failed"
            self.data["failure"] = record
            self.data["ended"] = self.record["ended"]
        else:
            self.record["status"] = "done"
        self._save()
        return False


class _Task(_Tracker):
    @property
    def id(self) -> str:
        return str(self.data["id"])

    def step(self, name: str) -> Step:
        return Step(self, name)

    def __enter__(self) -> _Task:
        return self

    def __exit__(self, exc_type: Any, exc: BaseException | None, tb: Any) -> bool:
        self.data["ended"] = utc_now()
        if exc is not None:
            self.data["status"] = "failed"
            self.data["failure"] = failure_record(exc, tb)
        else:
            # A step failure the caller handled itself still leaves the task failed.
            handled = next(
                (step for step in self.data["steps"] if step.get("status") == "failed"), None
            )
            if handled is not None:
                self.data["status"] = "failed"
                self.data["failure"] = self.data.get("failure") or handled.get("failure")
            else:
                self.data["status"] = "done"
        self._save()
        return False


def task(
    title: str,
    kind: str = "script",
    root: Path | str | None = None,
    meta: dict | None = None,
    pid: int | None = None,
    log: str | None = None,
) -> _Task:
    """Open a new running task (written immediately, pruned on start)."""
    base = root_of(root)
    prune(base)
    for offset in range(100):
        task_id = new_id(kind, title, offset=offset)
        path = base / TASKS_DIR / f"{task_id}.json"
        if not path.exists():
            break
    else:  # pragma: no cover - 100 tasks in the same 10ms
        raise RuntimeError("could not allocate a task id")
    data = {
        "id": task_id,
        "kind": kind,
        "title": str(title),
        "status": "running",
        "pid": int(pid) if pid else None,
        "started": utc_now(),
        "ended": None,
        "log": _stored_log(base, log),
        "meta": dict(meta or {}),
        "steps": [],
        "failure": None,
    }
    _write(path, data)
    return _Task(_normalise(data), path)


def _stored_log(base: Path, log: str | None) -> str | None:
    """Store the log relative to the root when it is inside it."""
    if not log:
        return None
    path = Path(log)
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except (ValueError, OSError):
        return str(path)


# --- CLI ------------------------------------------------------------------------


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m studio.tasks", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, help_text: str) -> argparse.ArgumentParser:
        child = sub.add_parser(name, help=help_text)
        child.add_argument("--root", default=None)
        return child

    start = add("start", "create a running task and print its id")
    start.add_argument("--kind", choices=KINDS, default="script")
    start.add_argument("--title", required=True)
    start.add_argument("--pid", type=int, default=None)
    start.add_argument("--log", default=None)
    start.add_argument("--meta", action="append", default=[], metavar="k=v")

    step = add("step", "record one step of an existing task")
    step.add_argument("id")
    step.add_argument("--name", required=True)
    step.add_argument("--status", choices=("done", "failed"), default="done")
    step.add_argument("--detail", default="")

    end = add("end", "close a task; a non-zero exit reads the log for a failure")
    end.add_argument("id")
    end.add_argument("--exit", dest="exit_code", type=int, required=True)
    end.add_argument("--log", default=None)

    fail = add("fail", "mark a task failed with a precise record")
    fail.add_argument("id")
    fail.add_argument("--reason", required=True)
    fail.add_argument("--code", default="error.failed")
    fail.add_argument("--fix", default=GENERIC_FIX)
    fail.add_argument("--detail", default="")

    listing = add("list", "list tasks, newest first")
    listing.add_argument("--status", choices=STATUSES, default=None)
    listing.add_argument("--json", action="store_true")

    why = add("why", "print the failure record of a task (or latest-failed)")
    why.add_argument("id")
    return parser


def _open(root: Path | str | None, task_id: str) -> tuple[dict, Path]:
    try:
        path = task_path(root, task_id)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    data = _read(path)
    if data is None:
        raise SystemExit(f"no task {task_id} under {tasks_dir(root)}")
    return data, path


def _meta(pairs: list[str]) -> dict[str, str]:
    values: dict[str, str] = {}
    for pair in pairs:
        if "=" not in pair:
            raise SystemExit(f"--meta needs k=v, got {pair!r}")
        key, value = pair.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def _record_failure(data: dict, record: dict) -> None:
    """Mark the task failed and blame the step it died on (running, else the last)."""
    data["status"] = "failed"
    data["failure"] = record
    data["ended"] = utc_now()
    steps = data.get("steps") or []
    blamed = [step for step in steps if step.get("status") == "running"] or steps[-1:]
    for step in blamed:
        step["status"] = "failed"
        step["ended"] = data["ended"]
        step["failure"] = step.get("failure") or record
        step["detail"] = step.get("detail") or str(record.get("reason") or "")[:4000]


def _finish(data: dict, status: str) -> None:
    data["status"] = status
    data["ended"] = utc_now()
    for step in data.get("steps") or []:
        if step.get("status") == "running":
            step["status"] = "done"
            step["ended"] = data["ended"]


def _cmd_start(args: argparse.Namespace) -> int:
    holder = task(
        args.title,
        kind=args.kind,
        root=args.root,
        meta=_meta(args.meta),
        pid=args.pid,
        log=args.log,
    )
    print(holder.id)
    return 0


def _cmd_step(args: argparse.Namespace) -> int:
    data, path = _open(args.root, args.id)
    record = {
        "name": str(args.name)[:200],
        "status": args.status,
        "started": utc_now(),
        "ended": utc_now(),
        "detail": str(args.detail)[:4000],
        "failure": None,
    }
    data["steps"].append(record)
    if args.status == "failed":
        record["failure"] = {
            "reason": args.detail or f"Step failed: {record['name']}",
            "code": "step.failed",
            "detail": str(args.detail),
            "fix": GENERIC_FIX,
        }
    _write(path, data)
    print(record["name"])
    return 0


def _cmd_end(args: argparse.Namespace) -> int:
    data, path = _open(args.root, args.id)
    if args.log:
        data["log"] = _stored_log(root_of(args.root), args.log)
    if args.exit_code == 0:
        _finish(data, "done")
    else:
        record = None
        log = args.log or data.get("log")
        if log:
            candidate = Path(log)
            if not candidate.is_absolute():
                candidate = root_of(args.root) / candidate
            if candidate.is_file():
                from .task_sources import log_failure

                record = log_failure(candidate)
        if record is None:
            record = {
                "reason": f"The job exited with code {args.exit_code} and no readable log.",
                "code": "worker.error",
                "detail": "",
                "fix": GENERIC_FIX,
            }
        _record_failure(data, record)
    _write(path, data)
    print(f"{data['id']} {data['status']}")
    return 0


def _cmd_fail(args: argparse.Namespace) -> int:
    data, path = _open(args.root, args.id)
    record = TaskFailure(
        args.reason, code=args.code, fix=args.fix, detail=args.detail
    ).record()
    _record_failure(data, record)
    _write(path, data)
    print(f"{data['id']} failed")
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    rows = list_tasks(args.root, status=args.status)
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0
    for row in rows:
        print(f"{row['status']:8} {row['id']}  {row['title']}")
    return 0


def _cmd_why(args: argparse.Namespace) -> int:
    if args.id == "latest-failed":
        failed = list_tasks(args.root, status="failed", limit=1)
        if not failed:
            print("no failed task")
            return 1
        data = failed[0]
    else:
        try:
            data = get(args.root, args.id)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        if data is None:
            raise SystemExit(f"no task {args.id} under {tasks_dir(args.root)}")
    failure = data.get("failure") or {}
    print(f"task {data['id']}  {data['title']}")
    print(f"status: {data['status']}")
    print(f"reason: {failure.get('reason') or '(no failure recorded)'}")
    print(f"code: {failure.get('code') or '-'}")
    print(f"fix: {failure.get('fix') or '-'}")
    step = next(
        (row for row in reversed(data["steps"]) if row.get("status") == "failed"), None
    )
    print(f"failed step: {step['name'] if step else '-'}")
    detail = failure.get("detail") or (step.get("detail") if step else "")
    if detail:
        print("detail:")
        for line in str(detail).splitlines()[-40:]:
            print(f"  {line}")
    return 0


COMMANDS = {
    "start": _cmd_start,
    "step": _cmd_step,
    "end": _cmd_end,
    "fail": _cmd_fail,
    "list": _cmd_list,
    "why": _cmd_why,
}


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    return COMMANDS[args.command](args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
