"""The Tier-3 film builder: a headless Claude Code run, budgeted per production.

Budget rows live in `productions/<slug>/usage.jsonl`, the same log `studio report`
reads. A `status: "started"` row with `tier: 3` is the spend; `done` rows carry the
token count. Rows written by hand before the conductor existed have no `kind`, so a
job name containing "film" counts as `film`.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

from . import registry, state


class BudgetRefused(Exception):
    """The opus budget is spent (or the caller did not confirm the spend)."""


def budget_used(root: Path, slug: str) -> dict[str, int]:
    """Started tier-3 runs per budget kind for one production."""
    path = state.usage_path(root, slug)
    used: dict[str, int] = {}
    if not path.is_file():
        return used
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        if row.get("tier") != 3 or row.get("status") != "started":
            continue
        kind = row.get("kind")
        if not kind:
            job = str(row.get("job") or "")
            if "film" not in job:
                continue
            kind = "film"
        used[str(kind)] = used.get(str(kind), 0) + 1
    return used


def prompt_text(root: Path, slug: str) -> str:
    """What the film builder is told. User notes are the correction request."""
    stage_file = Path(root) / "harness" / "stages" / "05L_film.md"
    brief = state.production_dir(root, slug) / "film" / "brief" / "BRIEF.md"
    text = f"Read {stage_file} and {brief} and build the film. Use the lemo-opuscar skill."
    notes = state.read_notes(root, slug)
    if notes:
        text += "\n\nNotes from the user (treat these as the work to do):"
        text += "".join(f"\n- {note.get('anchor')}: {note.get('text')}" for note in notes)
    return text


def _parse_stdout(stdout: str) -> dict:
    """`--output-format json` prints one JSON object; anything else is not exposed."""
    text = stdout.strip()
    if not text:
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def run_opus(
    root: Path,
    slug: str,
    stage: str,
    kind: str,
    *,
    confirm: bool,
    reason: str | None = None,
) -> dict:
    """Run the opus builder once. Raises BudgetRefused without spending anything."""
    root = Path(root)
    pipeline = registry.load_pipeline(root)
    limit = int(pipeline.opus.budget.get(kind, 0))
    used = budget_used(root, slug).get(kind, 0)
    job = f"cond_{slug}_{kind}"
    override = (reason or "").strip()

    if not confirm:
        state.append_event(
            root,
            slug,
            stage,
            "budget_refused",
            model="claude-opus (conductor)",
            detail=f"tier-3 {kind} run needs confirmation (--confirm-opus)",
        )
        raise BudgetRefused(f"{kind}: not confirmed")
    if used >= limit and not override:
        state.append_event(
            root,
            slug,
            stage,
            "budget_refused",
            model="claude-opus (conductor)",
            detail=f"{kind} budget spent ({used}/{limit}); pass a reason to override",
        )
        raise BudgetRefused(f"{kind}: {used}/{limit} already spent")

    usage_row = {
        "at": state.utc_now(),
        "job": job,
        "model": "claude-opus (conductor)",
        "tier": 3,
        "kind": kind,
        "reason": override or pipeline.opus.reason,
        "status": "started",
    }
    _append_usage(root, slug, usage_row)

    command = list(pipeline.opus.command)
    binary = os.environ.get("CLAUDE_BIN")
    if binary:
        command[0] = binary
    workdir = state.production_dir(root, slug) / "film"
    workdir.mkdir(parents=True, exist_ok=True)

    started = time.time()
    process = subprocess.run(
        command + [prompt_text(root, slug)],
        cwd=str(workdir),
        capture_output=True,
        text=True,
    )
    wall_s = round(time.time() - started, 1)

    payload = _parse_stdout(process.stdout)
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    tokens: int | str = "not exposed"
    if usage:
        total = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)
        tokens = total if total else "not exposed"
    done_row = {
        "at": state.utc_now(),
        "job": job,
        "model": "claude-opus (conductor)",
        "tier": 3,
        "kind": kind,
        "status": "done",
        "tokens": tokens,
        "turns": payload.get("num_turns"),
        "wall_s": wall_s,
        "exit": process.returncode,
    }
    _append_usage(root, slug, done_row)
    return {
        "job": job,
        "kind": kind,
        "tokens": tokens,
        "wall_s": wall_s,
        "exit": process.returncode,
        "stderr": process.stderr[-2000:],
    }


def _append_usage(root: Path, slug: str, row: dict) -> None:
    path = state.usage_path(root, slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


__all__ = ["BudgetRefused", "budget_used", "prompt_text", "run_opus"]
