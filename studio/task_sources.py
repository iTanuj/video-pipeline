"""Read-only adapters that turn things the studio already writes into task rows.

Nothing here writes: worker logs (`.work/logs/<job>.log`), productions and their
conductor events are read exactly as they are. The rows match `studio.tasks`' shape so
the UI can render a worker, a conductor and an in-process task the same way.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import tasks
from .conductor import state

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
STEP_LIMIT = 15
NAME_LIMIT = 120
COMMAND_LIMIT = 400
DETAIL_LIMIT = 1500
DETAIL_LINES = 12

# Output that means the command that came before it failed.
_FAILURE_OUTPUT = (
    re.compile(r"\bTraceback \(most recent call last\)"),
    re.compile(r"\b\d+ failed\b"),
    re.compile(r"\berror TS\d+\b"),
)
_EXIT_CODE_RE = re.compile(r"\bExit code:?\s+(-?\d+)")
_ERROR_LINE_RE = re.compile(r"Error:")

# The opencode worker prints a `> build · <model>` header before almost every action.
_MODEL_LINE_RE = re.compile(r"^>\s*build\b")
# A leading `cd <dir> &&` only tells the reader where the worker stood.
_CD_RE = re.compile(r"^\s*cd\s+[^&;]+\s*(?:&&|;)\s*")
# A token that names a file: `a/b/c.py`, `scripts/run.sh.new`, `notes.md`.
_PATH_RE = re.compile(
    r"[\w.@+-]*(?:/[\w.@+-]+)+"
    r"|\b[\w-]+\.(?:py|pyi|tsx?|jsx?|mjs|cjs|md|json|ya?ml|toml|sh|css|html|txt|log|csv)\b"
)
_TOOL_MARKS = "→←✗"
_TOOL_NAMES = ("Read", "Edit", "Write")
_FILE_EXT_RE = re.compile(
    r"\.(?:py|pyi|tsx?|jsx?|mjs|cjs|md|json|ya?ml|toml|sh|css|html|txt|log|csv)$"
)

# What a person would say the command did; first match wins.
_LABELS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bpytest\b|\bpy\.test\b|\bnpm (?:run )?test\b|\btox\b"), "Running tests"),
    (re.compile(r"\bnpm run build\b|\bvite\b|\btsc\b|\bwebpack\b"), "Building the app"),
    (re.compile(r"\bplaywright\b|\.mjs\b"), "Taking screenshots"),
    (
        re.compile(r"\bwrite\b|\bpatch\b|\bcat\s*>>?|\bsed\s+-i\b|apply_patch"),
        "Editing {file}",
    ),
    (re.compile(r"\bcat\b|\bsed\s+-n\b|\bhead\b|\btail\b|\bless\b|\bwc\b"), "Reading {file}"),
    (re.compile(r"\bgrep\b|\brg\b|\bfind\b|\bls\b|\bglob\b"), "Searching the code"),
    (re.compile(r"\bcurl\b|check_[a-z_]*\.py|\bvalidate\b"), "Checking the result"),
)
COMMAND_LABEL = "Running a command"

# Last event per stage that means "this stage did not finish".
STAGE_FAILURE_EVENTS: tuple[str, ...] = (
    "needs_you",
    "accept_failed",
    "budget_refused",
    "gate_auto_rejected",
)
STAGE_DONE_EVENTS: tuple[str, ...] = (
    "finished",
    "gate_approved",
    "gate_auto_approved",
    "skipped",
)
CONDUCTOR_FIX = "Open the video page: retry, switch model, or add a note."
PROVIDER_FIX = tasks.PROVIDER_FIX


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", str(text or ""))


def _read_lines(log_path: Path | str) -> list[str]:
    path = Path(log_path)
    try:
        return strip_ansi(path.read_text(encoding="utf-8", errors="replace")).splitlines()
    except OSError:
        return []


def _block_failed(lines: list[str]) -> bool:
    body = "\n".join(lines)
    if any(pattern.search(body) for pattern in _FAILURE_OUTPUT):
        return True
    for match in _EXIT_CODE_RE.finditer(body):
        if int(match.group(1)) != 0:
            return True
    return False


def _one_line(text: str) -> str:
    return " ".join(str(text or "").split())


def _command_text(text: str) -> str:
    """A command as the reader sees it: one line, no leading `cd <dir> &&`."""
    return _one_line(_CD_RE.sub("", text[2:].strip()))


def _file_in(text: str) -> str:
    """The file a command works on, as a bare name: `cli.py`."""
    for token in _PATH_RE.findall(text):
        clean = token.strip("'\"`()[],;:")
        if _FILE_EXT_RE.search(clean) or ("/" in clean and "." in clean.rsplit("/", 1)[-1]):
            return clean.rsplit("/", 1)[-1]
    return ""


def _first_command(text: str) -> str:
    """The part of a command chain that says what it is: before `&&`, `;`, `|`."""
    return re.split(r"&&|;|\|", text, maxsplit=1)[0].strip()


def _label(text: str) -> str:
    """A short plain label for a command: "Running tests", "Editing cli.py".

    Only the first link of a chain decides, so `rm x && ls | tail` is not read as a
    file read. Later links are pipes and follow-up checks, not the point.
    """
    head = _first_command(text)
    lowered = head.lower()
    for pattern, label in _LABELS:
        if pattern.search(lowered):
            if "{file}" in label:
                name = _file_in(head)
                return label.format(file=name) if name else "Editing the code"
            return label
    return COMMAND_LABEL


def _detail(lines: list[str]) -> str:
    """The last few real output lines: no `> build` headers, no blank lines."""
    kept = [line.strip() for line in lines if line.strip()]
    kept = [line for line in kept if not _MODEL_LINE_RE.match(line)]
    return "\n".join(kept[-DETAIL_LINES:])[:DETAIL_LIMIT]


def _tool_or_command(bare: str) -> tuple[str, str] | None:
    """Classify one action line: ("tool", line) / ("command", text) / None.

    opencode writes `→ Read <file>`, `← Edit <file>`, `← Write <file>`, `✗ Edit <file>
    failed` and `✱ Grep "<pattern>" in <dir>`; a failed shell command comes out as
    `✗ <command>`. `⚙ execute {...}` carries a machine payload, so it is not a step.
    """
    mark, _, rest = bare.partition(" ")
    if mark == "$":
        return ("command", bare)
    if not rest:
        return None
    if mark in _TOOL_MARKS:
        tool = rest.split(" ", 1)[0]
        if tool in _TOOL_NAMES:
            return ("tool", bare)
        if mark == "✗":
            return ("failed-command", rest)
        return None
    if mark == "✱" and rest.split(" ", 1)[0] in ("Grep", "Glob"):
        return ("search", bare)
    if mark == "Write" and _FILE_EXT_RE.search(rest.split(" ", 1)[0]):
        return ("tool", f"← {bare}")
    return None


def _actions(lines: list[str]) -> list[tuple[str, str, int]]:
    """Every step start in a worker log: (kind, text, line index)."""
    found: list[tuple[str, str, int]] = []
    for index, line in enumerate(lines):
        kind = _tool_or_command(line.strip())
        if kind is not None:
            found.append((kind[0], kind[1], index))
    return found


def _tool_step(text: str) -> dict:
    """A step for one opencode tool line, e.g. `← Edit studio/cli.py`."""
    mark, _, rest = text.partition(" ")
    failed = mark == "✗"
    words = rest.split()
    tool = words[0]
    target = next((word for word in words[1:] if _FILE_EXT_RE.search(word)), "")
    name = target.rsplit("/", 1)[-1]
    if tool == "Read":
        label = f"Reading {name}" if name else "Reading the code"
    elif tool == "Edit":
        label = f"Editing {name}" if name else "Editing the code"
    elif tool == "Write":
        label = f"Writing {name}" if name else "Writing a file"
    else:
        label = COMMAND_LABEL
    return {
        "name": label,
        "command": _one_line(rest)[:COMMAND_LIMIT],
        "status": "failed" if failed else "done",
        "detail": "",
        "count": 1,
        "failure": None,
    }


def _search_step(text: str) -> dict:
    """A step for one opencode search line: `✱ Grep "<pattern>" in <dir> · 13 matches`."""
    rest = text.partition(" ")[2]
    pattern = ""
    match = re.search(r'"((?:[^"\\]|\\.)*)"', rest)
    if match:
        pattern = match.group(1)
    tool = rest.split(" ", 1)[0]
    what = f'Searched for "{pattern[:60]}"' if pattern else "Searched the code"
    if tool == "Glob":
        what = f"Listed {pattern[:60]}" if pattern else "Listed the files"
    return {
        "name": "Searching the code",
        "command": _one_line(rest)[:COMMAND_LIMIT],
        "status": "done",
        "detail": what,
        "count": 1,
        "failure": None,
    }


def _merge(steps: list[dict]) -> list[dict]:
    """Fold neighbouring steps with the same label into one, "(N times)"."""
    merged: list[dict] = []
    for step in steps:
        last = merged[-1] if merged else None
        if last is not None and last["name"] == step["name"]:
            last["count"] += 1
            last["command"] = step["command"]
            last["detail"] = step["detail"] or last["detail"]
            if step["status"] == "failed":
                last["status"] = "failed"
            continue
        merged.append(dict(step))
    for step in merged:
        if step["count"] > 1:
            step["name"] = f"{step['name']} ({step['count']} times)"[:NAME_LIMIT]
        step.pop("count", None)
    return merged


def worker_steps(
    log_path: Path | str, limit: int = STEP_LIMIT, *, running: bool = False
) -> list[dict]:
    """What an opencode worker did, as plain labels a non-technical reader can follow.

    Each step is `{name, command, status, detail, failure}`: `name` is a short label
    ("Running tests"), `command` the full shell command (capped), `detail` the last
    few lines it printed. Neighbouring steps with the same label are merged with
    "(N times)". A shell command is failed when its output shows a traceback, a
    pytest failure, a TypeScript error or a non-zero exit code; a tool line with `✗`
    is failed on its own. With `running`, the final step is reported as running.
    """
    lines = _read_lines(log_path)
    starts = _actions(lines)
    if not starts:
        return []
    steps: list[dict] = []
    for position, (kind, text, start) in enumerate(starts):
        end = starts[position + 1][2] if position + 1 < len(starts) else len(lines)
        body = lines[start + 1 : end]
        if kind == "tool":
            step = _tool_step(text)
            if step["status"] == "failed":
                step["detail"] = _detail(body)
        elif kind == "search":
            step = _search_step(text)
        else:
            command = _command_text(text if kind == "command" else f"$ {text}")
            step = {
                "name": _label(command),
                "command": command,
                "status": "failed"
                if kind == "failed-command" or _block_failed(body)
                else "done",
                "detail": _detail(body),
                "count": 1,
                "failure": None,
            }
        if running and position == len(starts) - 1:
            step["status"] = "running"
        step["command"] = step["command"][:COMMAND_LIMIT]
        steps.append(step)
    merged = _merge(steps)
    return merged[-limit:] if limit > 0 else merged


def _failure_code(text: str) -> str:
    lowered = text.lower()
    if any(marker in lowered for marker in ("econnreset", "transport", "kvtransfererror")):
        return "provider.transport"
    if "rate limit" in lowered or "429" in lowered:
        return "provider.rate_limit"
    return "worker.error"


def log_failure(log_path: Path | str) -> dict:
    """The failure record at the end of a worker log: its last `Error:` line.

    Transport drops and rate limits get their own code and the "run it again, or on the
    other provider" fix, because nothing in the code needs changing.
    """
    lines = _read_lines(log_path)
    error_line = ""
    for line in reversed(lines):
        if _ERROR_LINE_RE.search(line):
            error_line = line
            break
    if error_line:
        reason = _ERROR_LINE_RE.split(error_line, maxsplit=1)[-1].strip()
        reason = " ".join(reason.split()) or error_line.strip()
    else:
        tail = [line.strip() for line in lines if line.strip()]
        reason = tail[-1] if tail else "The job ended without writing a reason."
    code = _failure_code(error_line or reason)
    fix = PROVIDER_FIX if code.startswith("provider.") else tasks.GENERIC_FIX
    detail = "\n".join(lines[-40:])
    return {
        "reason": tasks.redact(reason[:500]),
        "code": code,
        "detail": tasks.redact(detail),
        "fix": fix,
    }


# --- conductor -------------------------------------------------------------------


def _read_conductor(root: Path, slug: str) -> dict:
    path = state.conductor_path(root, slug)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _stage_steps(events: list[dict]) -> list[dict]:
    """One step per stage; the latest event decides its status."""
    order: list[str] = []
    latest: dict[str, dict] = {}
    first_at: dict[str, Any] = {}
    for row in events:
        stage = str(row.get("stage") or "")
        if not stage:
            continue
        if stage not in latest:
            order.append(stage)
            first_at[stage] = row.get("at")
        latest[stage] = row
    steps: list[dict] = []
    for stage in order:
        row = latest[stage]
        event = str(row.get("event") or "")
        if event in STAGE_FAILURE_EVENTS:
            status = "failed"
        elif event in STAGE_DONE_EVENTS:
            status = "done"
        else:
            status = "running"
        detail = str(row.get("detail") or "")
        failure = None
        if status == "failed":
            failure = {
                "reason": detail.splitlines()[0][:300] if detail else f"Stage {stage} needs you.",
                "code": f"conductor.{event}",
                "detail": tasks.redact(detail),
                "fix": CONDUCTOR_FIX,
            }
        steps.append(
            {
                "name": stage,
                "status": status,
                "started": first_at[stage],
                "ended": row.get("at") if status != "running" else None,
                "detail": tasks.redact(detail),
                "failure": failure,
            }
        )
    return steps


def conductor_tasks(root: Path | str | None = None) -> list[dict]:
    """A task-shaped row per `productions/<slug>/` that has a conductor.json."""
    base = tasks.root_of(root)
    productions = base / "productions"
    if not productions.is_dir():
        return []
    rows: list[dict] = []
    for path in sorted(productions.iterdir()):
        if not path.is_dir() or not (path / state.CONDUCTOR_FILE).is_file():
            continue
        slug = path.name
        conf = _read_conductor(base, slug)
        events = state.read_events(base, slug)
        steps = _stage_steps(events)
        lock = state.read_lock(base, slug)
        alive = bool(lock) and state.pid_alive(lock.get("pid"))
        last = events[-1] if events else {}
        last_event = str(last.get("event") or "")
        failure = None
        if last_event in STAGE_FAILURE_EVENTS:
            detail = str(last.get("detail") or "")
            failure = {
                "reason": detail.splitlines()[0][:300]
                if detail
                else f"Stage {last.get('stage')} needs you.",
                "code": f"conductor.{last_event}",
                "detail": tasks.redact(detail),
                "fix": CONDUCTOR_FIX,
            }
        if alive:
            status = "running"
        elif failure is not None:
            status = "failed"
        else:
            status = "done"
        rows.append(
            {
                "id": f"conductor-{slug}",
                "kind": "conductor",
                "title": str(conf.get("topic") or slug),
                "status": status,
                "pid": lock.get("pid") if alive else None,
                "started": steps[0]["started"] if steps else conf.get("created"),
                "ended": steps[-1]["ended"] if steps else None,
                "log": None,
                "meta": {"slug": slug, "format": conf.get("format") or "long"},
                "steps": steps,
                "failure": failure if status == "failed" else None,
            }
        )
    rows.sort(key=lambda row: str(row.get("started") or ""), reverse=True)
    return rows
