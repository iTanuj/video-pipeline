"""Worker prompt files: `.work/prompts/cond_<slug>_<stage>_<attempt>.md`.

`scripts/oc_worker.sh` cats the file into the OpenCode prompt, so everything the
worker must know lands here: the harness stage file, the production contract, the
verification commands, the user's notes and (on a retry) the previous failure.
"""

from __future__ import annotations

from pathlib import Path

from . import state
from .registry import Stage, expand, substitutions

PROMPT_DIR = Path(".work") / "prompts"


def prompt_path(root: Path, slug: str, stage: str, attempt: int | str) -> Path:
    return Path(root) / PROMPT_DIR / f"cond_{slug}_{stage}_{attempt}.md"


def _write_targets(root: Path, slug: str, stage: Stage) -> list[Path]:
    prod = state.production_dir(root, slug)
    targets: list[Path] = []
    for rel in stage.writes:
        path = Path(rel)
        targets.append(path if path.is_absolute() else prod / rel)
    return targets


def read_targets(root: Path, slug: str, stage: Stage) -> list[str]:
    """Absolute read paths: production-relative first, then repo-relative."""
    prod = state.production_dir(root, slug)
    out: list[str] = []
    for rel in stage.reads:
        path = Path(rel)
        if path.is_absolute():
            out.append(str(path))
            continue
        for candidate in (prod / rel, Path(root) / rel):
            if candidate.exists():
                out.append(str(candidate))
                break
        else:
            out.append(str(prod / rel))
    return out


def _render(
    root: Path,
    slug: str,
    stage: Stage,
    *,
    topic: str,
    style: str | None,
    writes: list[Path],
    instructions: str | None,
    correction_output: str | None,
    resume: bool,
) -> str:
    prod = state.production_dir(root, slug)
    subs = substitutions(root, slug, topic, style)
    lines: list[str] = []
    if stage.prompt:
        lines.append(
            f"Read and follow {Path(root) / stage.prompt} "
            "(its Acceptance section is mandatory)."
        )
        lines.append("")
    lines.append("<!-- conductor-writes: " + ";".join(str(path) for path in writes) + " -->")
    lines.append("")
    lines.append(f"## Topic\n{topic or '(not recorded)'}")
    if style:
        lines.append(f"\n## Style\n{style}")
    lines.append(f"\n## Production\n{prod}")
    if stage.task:
        lines.append(f"\n## Task\n{stage.task}")
    if instructions:
        lines.append(f"\n## What to do\n{instructions}")
    reads = read_targets(root, slug, stage)
    if reads:
        lines.append("\n## Reads\n" + "\n".join(f"- {path}" for path in reads))
    if stage.writes:
        lines.append("\n## Writes\n" + "\n".join(f"- {path}" for path in writes))
    if stage.accept:
        lines.append("\n## Verification (run all, paste final output)")
        lines.append("```sh")
        lines.extend(expand(command, subs) for command in stage.accept)
        lines.append("```")
    notes = state.read_notes(root, slug)
    if notes:
        lines.append("\n## User notes")
        lines.extend(
            f"- {note.get('anchor')}: {note.get('text')} "
            f"({note.get('by')}, {note.get('at')})"
            for note in notes
        )
    if resume:
        lines.append(
            "\nResume note: files from a previous attempt may exist; list files newer "
            "than this prompt, keep what is correct, finish the rest."
        )
    if correction_output:
        lines.append("\n## Correction")
        lines.append(
            "The previous attempt failed verification. Fix only what failed, keep what "
            "already passes, then run every command above again."
        )
        lines.append("```")
        lines.append(correction_output[-4000:])
        lines.append("```")
    return "\n".join(lines) + "\n"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def build_prompt(
    root: Path,
    slug: str,
    stage_name: str,
    stage: Stage,
    *,
    attempt: int | str,
    topic: str = "",
    style: str | None = None,
    correction_output: str | None = None,
    resume: bool = False,
) -> Path:
    """Write the worker prompt file for one attempt and return its path."""
    text = _render(
        root,
        slug,
        stage,
        topic=topic,
        style=style,
        writes=_write_targets(root, slug, stage),
        instructions=None,
        correction_output=correction_output,
        resume=resume,
    )
    return _write(prompt_path(root, slug, stage_name, attempt), text)


def build_review_prompt(
    root: Path,
    slug: str,
    stage_name: str,
    stage: Stage,
    *,
    gate_name: str,
    topic: str = "",
    style: str | None = None,
) -> Path:
    """The `mode: auto` gate job: judge the stage outputs, write a review JSON."""
    prod = state.production_dir(root, slug)
    review_path = prod / state.GATES_DIR / f"{gate_name}.json"
    outputs = [str(path) for path in _write_targets(root, slug, stage)] or [
        f"(this stage writes no files; judge the production at {prod})"
    ]
    instructions = (
        f"Review the outputs of stage '{stage_name}' for gate '{gate_name}':\n"
        + "\n".join(f"- {path}" for path in outputs)
        + f"\n\nWrite {review_path} as exactly one JSON object:\n"
        '  {"approve": true|false, "rationale": "one or two sentences"}\n'
        "Approve only if the outputs are complete, internally consistent and match the "
        "topic; otherwise do not approve and say what must change."
    )
    text = _render(
        root,
        slug,
        stage,
        topic=topic,
        style=style,
        writes=[review_path],
        instructions=instructions,
        correction_output=None,
        resume=False,
    )
    return _write(prompt_path(root, slug, stage_name, "review"), text)
