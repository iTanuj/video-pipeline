"""The conductor: run pipeline stages in order, check them, stop at gates.

`run()` is the only mutating entry point besides `approve_gate()`. Everything it
knows comes from disk (the registry, `conductor.json`, `events.jsonl`, `usage.jsonl`,
`gates.json` and the files each stage writes), so a run can be resumed by a new
process, the web UI or the user at any point.
"""

from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path

from .. import gates as gate_module
from . import jobs, models, opus, registry, state, worker

GATE_MODES: tuple[str, ...] = registry.GATE_MODES
# `failed` is reserved: a stage that cannot proceed reports `needs_you` so the user
# sees it in the same place as an approval request.
STAGE_STATUSES: tuple[str, ...] = (
    "done",
    "pending",
    "running",
    "needs_you",
    "waiting_gate",
    "failed",
)
GATE_EVENTS: tuple[str, ...] = ("gate_approved", "gate_auto_approved")


# --- gates --------------------------------------------------------------------


def gate_mode(conf: dict, gate: registry.StageGate) -> str:
    """conductor.json overrides the registry for one production."""
    override = (conf.get("gates") or {}).get(gate.name)
    return str(override or gate.mode)


def gate_satisfied(
    root: Path,
    slug: str,
    stage_name: str,
    stage: registry.Stage,
    conf: dict,
    events: list[dict],
) -> bool:
    gate = stage.gate
    if gate is None:
        return True
    if gate_mode(conf, gate) == "off":
        return True
    if gate.name in gate_module.GATE_NAMES:
        if gate.name not in gate_module.current(root, slug):
            return False
        warnings = [
            issue
            for issue in gate_module.check(root, slug)
            if issue.gate == gate.name and issue.severity == "warning"
        ]
        return not warnings
    return any(
        row.get("stage") == stage_name and row.get("event") in GATE_EVENTS for row in events
    )


def _record_gate(
    root: Path,
    slug: str,
    stage_name: str,
    stage: registry.Stage,
    *,
    note: str,
    by: str,
    event: str,
) -> dict:
    """Hash-bound gate -> gates.json; conductor gate -> an event in events.jsonl."""
    gate = stage.gate
    if gate is None:
        raise ValueError(f"stage {stage_name!r} has no gate")
    if gate.name in gate_module.GATE_NAMES:
        file: Path | None = None
        if gate.file:
            candidate = Path(gate.file)
            file = (
                candidate
                if candidate.is_absolute()
                else state.production_dir(root, slug) / gate.file
            )
        row = gate_module.approve(root, slug, gate.name, file=file, decided_by=by, note=note)
        return {"gate": gate.name, "hash_bound": True, "row": row}
    state.append_event(root, slug, stage_name, event, model=by, detail=note)
    return {"gate": gate.name, "hash_bound": False, "row": {"decided_by": by, "note": note}}


def approve_gate(
    root: Path, slug: str, stage: str, note: str = "", by: str = "user"
) -> dict:
    """Record the user's (or a reviewer's) approval of one stage's gate."""
    pipeline = registry.load_pipeline(root)
    stage_def = pipeline.stages.get(stage)
    if stage_def is None:
        raise ValueError(f"unknown stage {stage!r}")
    return _record_gate(
        root, slug, stage, stage_def, note=note, by=by, event="gate_approved"
    )


# --- status -------------------------------------------------------------------


def _format(pipeline: registry.Pipeline, conf: dict) -> registry.Format:
    name = str(conf.get("format") or "long")
    spec = pipeline.formats.get(name)
    if spec is None:
        raise ValueError(
            f"unknown format {name!r}; have {', '.join(sorted(pipeline.formats))}"
        )
    return spec


def _last_event(events: list[dict], stage: str) -> dict | None:
    for row in reversed(events):
        if row.get("stage") == stage:
            return row
    return None


def _missing_writes(root: Path, slug: str, stage: registry.Stage) -> list[str]:
    prod = state.production_dir(root, slug)
    return [rel for rel in stage.writes if not (prod / rel).exists()]


def _gate_detail(stage: registry.Stage, conf: dict) -> str:
    gate = stage.gate
    return f"gate {gate.name} ({gate_mode(conf, gate)})" if gate else ""


def _status_of(
    root: Path,
    slug: str,
    stage_name: str,
    stage: registry.Stage,
    conf: dict,
    events: list[dict],
    lock: dict | None,
) -> tuple[str, str]:
    if lock and lock.get("stage") == stage_name and state.pid_alive(lock.get("pid")):
        return "running", f"pid {lock.get('pid')}"
    last = _last_event(events, stage_name)
    if last is not None and last.get("event") in ("needs_you", "budget_refused"):
        return "needs_you", str(last.get("detail") or last.get("event"))
    satisfied = gate_satisfied(root, slug, stage_name, stage, conf, events)
    if stage.writes:
        missing = _missing_writes(root, slug, stage)
        if not missing:
            if satisfied:
                return "done", "outputs present" + (
                    f"; {_gate_detail(stage, conf)} approved" if stage.gate else ""
                )
            return "waiting_gate", _gate_detail(stage, conf)
        if stage.gate and satisfied:
            # gate recorded but the outputs are gone or were never written
            return "pending", f"missing {', '.join(missing)}"
        return "pending", f"missing {', '.join(missing)}"
    # A stage that writes nothing is done when its gate clears (or it reported finish).
    if stage.gate:
        return (
            ("done", _gate_detail(stage, conf) + " approved")
            if satisfied
            else ("waiting_gate", _gate_detail(stage, conf))
        )
    if last is not None and last.get("event") == "finished":
        return "done", "no outputs; finished event recorded"
    return "pending", "not started"


def stage_status(root: Path, slug: str) -> list[dict]:
    """One row per stage of the production's format, in run order."""
    root = Path(root)
    pipeline = registry.load_pipeline(root)
    conf = state.read_conductor(root, slug)
    fmt = _format(pipeline, conf)
    events = state.read_events(root, slug)
    lock = state.read_lock(root, slug)
    rows: list[dict] = []
    for name in fmt.stages:
        stage = pipeline.stages[name]
        status, detail = _status_of(root, slug, name, stage, conf, events, lock)
        rows.append({"stage": name, "kind": stage.kind, "status": status, "detail": detail})
    return rows


# --- commands -----------------------------------------------------------------


def run_commands(root: Path, commands: list[str], subs: dict[str, str]) -> tuple[bool, str]:
    """Run commands with cwd=root (never shell=True). Returns (all_ok, combined output)."""
    output: list[str] = []
    for command in commands:
        expanded = registry.expand(command, subs)
        argv = shlex.split(expanded)
        if not argv:
            continue
        process = subprocess.run(
            argv, cwd=str(root), capture_output=True, text=True, check=False
        )
        if process.stdout.strip():
            output.append(process.stdout.strip())
        if process.stderr.strip():
            output.append(process.stderr.strip())
        if process.returncode != 0:
            output.append(f"$ {expanded}  (exit {process.returncode})")
            return False, "\n".join(output)[-4000:]
    return True, "\n".join(output)


# --- stage execution ----------------------------------------------------------


def _execute(
    root: Path,
    slug: str,
    stage_name: str,
    stage: registry.Stage,
    *,
    pipeline: registry.Pipeline,
    conf: dict,
    subs: dict[str, str],
    confirm_opus: bool,
    opus_reason: str | None,
    resume: bool,
) -> str | None:
    """Run one pending stage. Returns None on success, or the `stop:stage` string."""
    if stage.kind == "tier0":
        return _run_tier0(root, slug, stage_name, stage, subs)
    if stage.kind == "llm":
        return _run_llm(
            root, slug, stage_name, stage, pipeline=pipeline, conf=conf, resume=resume
        )
    return _run_opus_stage(
        root,
        slug,
        stage_name,
        stage,
        confirm_opus=confirm_opus,
        opus_reason=opus_reason,
    )


def _missing_kit(root: Path, stage: registry.Stage, subs: dict[str, str]) -> str | None:
    """A Shorts render command pointing at a style with no kit, or None."""
    for command in stage.run:
        for token in shlex.split(registry.expand(command, subs)):
            if not token.endswith("kit/render.sh"):
                continue
            path = Path(token) if Path(token).is_absolute() else root / token
            if not path.is_file():
                return f"This style has no Shorts kit: {path} is missing."
    return None


def _run_tier0(
    root: Path,
    slug: str,
    stage_name: str,
    stage: registry.Stage,
    subs: dict[str, str],
) -> str | None:
    no_kit = _missing_kit(root, stage, subs)
    if no_kit:
        state.append_event(root, slug, stage_name, "needs_you", detail=no_kit)
        return f"needs_you:{stage_name}"
    ok, output = run_commands(root, stage.run, subs)
    if not ok:
        state.append_event(root, slug, stage_name, "needs_you", detail=output[-1500:])
        return f"needs_you:{stage_name}"
    missing = _missing_writes(root, slug, stage)
    if missing:
        detail = f"command succeeded but wrote nothing: {', '.join(missing)}"
        state.append_event(root, slug, stage_name, "needs_you", detail=detail)
        return f"needs_you:{stage_name}"
    if stage.accept:
        accepted, accept_output = run_commands(root, stage.accept, subs)
        if not accepted:
            state.append_event(
                root, slug, stage_name, "accept_failed", detail=accept_output[-1500:]
            )
            state.append_event(
                root, slug, stage_name, "needs_you", detail=accept_output[-1500:]
            )
            return f"needs_you:{stage_name}"
    return None


def _run_llm(
    root: Path,
    slug: str,
    stage_name: str,
    stage: registry.Stage,
    *,
    pipeline: registry.Pipeline,
    conf: dict,
    resume: bool,
) -> str | None:
    """Attempt 1 on the role's first model, correction on the same model, then the reviewer."""
    if not stage.role:
        raise ValueError(f"stage {stage_name!r}: kind llm needs a role")
    chain = models.opencode_ids(stage.role, root)
    reviewers = models.opencode_ids(pipeline.reviewer_role, root)
    topic = str(conf.get("topic") or "")
    style = conf.get("style")
    model = chain[0]
    index = 0
    rung = 1
    attempt = 0
    correction: str | None = None
    failure = ""
    while True:
        attempt += 1
        prompt = jobs.build_prompt(
            root,
            slug,
            stage_name,
            stage,
            attempt=attempt,
            topic=topic,
            style=style,
            correction_output=correction,
            resume=resume and attempt == 1,
        )
        exit_code = worker.run_llm(
            root, slug, stage_name, attempt, model, prompt=prompt
        )
        log = worker.log_text(root, worker.job_name(slug, stage_name, attempt))
        if exit_code == 0:
            missing = _missing_writes(root, slug, stage)
            if missing:
                failure = f"the run did not write: {', '.join(missing)}"
            else:
                accepted, accept_output = run_commands(
                    root, stage.accept, _subs(root, slug, conf)
                )
                if accepted:
                    return None
                failure = accept_output or "verification failed"
            state.append_event(
                root,
                slug,
                stage_name,
                "accept_failed",
                attempt=attempt,
                model=model,
                detail=failure[-1500:],
            )
            correction = failure
        else:
            if rung == 1 and worker.is_transport_failure(exit_code, log):
                index += 1
                if index < len(chain):
                    nxt = chain[index]
                    state.append_event(
                        root,
                        slug,
                        stage_name,
                        "provider_fallback",
                        attempt=attempt,
                        model=nxt,
                        detail=f"{model} failed in transport (exit {exit_code}); trying {nxt}",
                    )
                    model = nxt
                    continue
            failure = log[-1500:] or f"oc_worker exited {exit_code}"
            correction = failure
        if rung == 1:
            rung = 2
            state.append_event(
                root,
                slug,
                stage_name,
                "correction",
                attempt=attempt + 1,
                model=model,
                detail=failure[-1000:],
            )
            continue
        if rung == 2:
            rung = 3
            model = reviewers[0] if reviewers else model
            state.append_event(
                root,
                slug,
                stage_name,
                "reviewer",
                attempt=attempt + 1,
                model=model,
                detail=failure[-1000:],
            )
            continue
        state.append_event(
            root,
            slug,
            stage_name,
            "needs_you",
            attempt=attempt,
            model=model,
            detail=failure[-1500:],
        )
        return f"needs_you:{stage_name}"


def _run_opus_stage(
    root: Path,
    slug: str,
    stage_name: str,
    stage: registry.Stage,
    *,
    confirm_opus: bool,
    opus_reason: str | None,
) -> str | None:
    if not stage.budget_kind:
        raise ValueError(f"stage {stage_name!r}: kind opus needs budget_kind")
    try:
        result = opus.run_opus(
            root,
            slug,
            stage_name,
            stage.budget_kind,
            confirm=confirm_opus,
            reason=opus_reason,
        )
    except opus.BudgetRefused:
        return f"needs_you:{stage_name}"
    if result["exit"] != 0:
        detail = f"opus run exited {result['exit']}: {result.get('stderr') or ''}"
        state.append_event(root, slug, stage_name, "needs_you", detail=detail)
        return f"needs_you:{stage_name}"
    missing = _missing_writes(root, slug, stage)
    if missing:
        detail = f"opus run finished but wrote nothing: {', '.join(missing)}"
        state.append_event(root, slug, stage_name, "needs_you", detail=detail)
        return f"needs_you:{stage_name}"
    return None


def _subs(root: Path, slug: str, conf: dict) -> dict[str, str]:
    return registry.substitutions(
        root, slug, str(conf.get("topic") or ""), conf.get("style")
    )


# --- the gate review job ------------------------------------------------------


def _review_gate(
    root: Path,
    slug: str,
    stage_name: str,
    stage: registry.Stage,
    *,
    pipeline: registry.Pipeline,
    conf: dict,
) -> tuple[bool, str, str]:
    """Ask the tier-2 reviewer to judge the outputs. Returns (approve, rationale, model)."""
    role = pipeline.reviewer_role
    chain = models.opencode_ids(role, root)
    model = chain[0]
    gate_name = stage.gate.name if stage.gate else stage_name
    prompt = jobs.build_review_prompt(
        root,
        slug,
        stage_name,
        stage,
        gate_name=gate_name,
        topic=str(conf.get("topic") or ""),
        style=conf.get("style"),
    )
    exit_code = worker.run_llm(root, slug, stage_name, "review", model, prompt=prompt)
    review_path = state.production_dir(root, slug) / state.GATES_DIR / f"{gate_name}.json"
    if exit_code != 0 or not review_path.is_file():
        return False, f"reviewer failed (exit {exit_code})", model
    try:
        data = json.loads(review_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False, "reviewer wrote no valid JSON", model
    if not isinstance(data, dict):
        return False, "reviewer wrote no JSON object", model
    return bool(data.get("approve")), str(data.get("rationale") or ""), model


# --- the loop -----------------------------------------------------------------


def _guard_lock(root: Path, slug: str) -> str | None:
    """Refuse a live lock; clear a stale one and return its stage name."""
    lock = state.read_lock(root, slug)
    if not lock:
        return None
    pid = lock.get("pid")
    stage = str(lock.get("stage") or "")
    if state.pid_alive(pid):
        raise RuntimeError(
            f"already running: pid {pid} on stage {stage!r} "
            f"(lock {state.lock_path(root, slug)})"
        )
    state.append_event(
        root, slug, stage, "recovered", detail=f"stale lock from dead pid {pid}"
    )
    state.clear_lock(root, slug)
    return stage


def run(
    root: Path,
    slug: str,
    *,
    until: str | None = None,
    confirm_opus: bool = False,
    opus_reason: str | None = None,
    max_stages: int | None = None,
) -> str:
    """Advance the production as far as it can go without a human.

    Returns `finished`, `waiting_gate:<stage>`, `needs_you:<stage>`, `running:<stage>`
    or `stopped:<stage>` (the `until`/`max_stages` limit).
    """
    root = Path(root)
    pipeline = registry.load_pipeline(root)
    conf = state.read_conductor(root, slug)
    fmt = _format(pipeline, conf)
    if until is not None and until not in fmt.stages:
        raise ValueError(f"unknown stage {until!r} for format {conf.get('format')!r}")
    limit_index = fmt.stages.index(until) if until is not None else len(fmt.stages) - 1

    recovered_stage = _guard_lock(root, slug)
    subs = _subs(root, slug, conf)
    executed = 0
    for index, stage_name in enumerate(fmt.stages):
        stage = pipeline.stages[stage_name]
        events = state.read_events(root, slug)
        lock = state.read_lock(root, slug)
        status, _detail = _status_of(root, slug, stage_name, stage, conf, events, lock)
        if status == "done":
            continue
        if index > limit_index:
            return f"stopped:{stage_name}"
        if status == "running":
            return f"running:{stage_name}"
        if status == "waiting_gate":
            return f"waiting_gate:{stage_name}"
        if max_stages is not None and executed >= max_stages:
            return f"stopped:{stage_name}"
        executed += 1
        state.append_event(
            root, slug, stage_name, "started", attempt=1, detail=f"was {status}"
        )
        stop = _execute(
            root,
            slug,
            stage_name,
            stage,
            pipeline=pipeline,
            conf=conf,
            subs=subs,
            confirm_opus=confirm_opus,
            opus_reason=opus_reason,
            resume=stage_name == recovered_stage,
        )
        if stop is not None:
            return stop
        state.append_event(root, slug, stage_name, "finished")

        gate = stage.gate
        if gate is None:
            continue
        mode = gate_mode(conf, gate)
        if mode == "off":
            continue
        if mode == "human":
            state.append_event(
                root, slug, stage_name, "gate_waiting", detail=_gate_detail(stage, conf)
            )
            return f"waiting_gate:{stage_name}"
        approve, rationale, model = _review_gate(
            root, slug, stage_name, stage, pipeline=pipeline, conf=conf
        )
        if approve:
            _record_gate(
                root,
                slug,
                stage_name,
                stage,
                note=rationale,
                by=f"reviewer:{model}",
                event="gate_auto_approved",
            )
            continue
        state.append_event(
            root,
            slug,
            stage_name,
            "gate_auto_rejected",
            model=model,
            detail=rationale or "reviewer did not approve",
        )
        return f"waiting_gate:{stage_name}"
    return "finished"
