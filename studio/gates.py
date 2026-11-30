"""Hash-bound gate approvals (`studio gate`): an approval records the SHA-256 of the exact
bytes the user approved, so an edit afterwards is visible instead of silently inheriting
the approval. Warnings only: nothing here blocks a stage.

    approve(root, slug, gate, ...)  append a decision row to productions/<slug>/gates.json
    current(root, slug)             latest row per gate
    check(root, slug)               changed / missing / unapproved issues
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

# Gates that guard one fixed file under productions/<slug>/ (stored slug-relative).
GUARDED_FILES: dict[str, str] = {
    "2_concept": "02_concepts.json",
    "3_script": "03_script.json",
    "5_storyboard": "05_storyboard.json",
}
# Gates whose file is passed explicitly: a scout premise set (repo-relative; not per
# production) and a specific render (stored relative to the production, or the repo).
EXPLICIT_GATES: tuple[str, ...] = ("0_scout", "8_preview")
GATE_NAMES: tuple[str, ...] = (
    "0_scout",
    "2_concept",
    "3_script",
    "5_storyboard",
    "8_preview",
)
GATES_FILENAME = "gates.json"


@dataclass(frozen=True)
class GateIssue:
    """One difference between an approval and the file on disk."""

    kind: str  # changed | missing | unapproved
    gate: str
    file: str
    approved_sha256: str = ""
    current_sha256: str = ""

    @property
    def severity(self) -> str:
        return "info" if self.kind == "unapproved" else "warning"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def production_dir(root: Path, slug: str) -> Path:
    return root / "productions" / slug


def gates_path(root: Path, slug: str) -> Path:
    return production_dir(root, slug) / GATES_FILENAME


def _utc_now() -> str:
    now = dt.datetime.now(dt.UTC).replace(microsecond=0)
    return now.isoformat().replace("+00:00", "Z")


def _load(root: Path, slug: str) -> list[dict]:
    path = gates_path(root, slug)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("gates") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected {{\"gates\": [...]}}")
    return [row for row in rows if isinstance(row, dict)]


def _atomic_write(path: Path, rows: list[dict]) -> None:
    payload = json.dumps({"gates": rows}, indent=2) + "\n"
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".gates-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _stored(path: Path, base: Path, root: Path) -> str:
    """Store the path relative to the production (guarded) or the repo (explicit gates)."""
    resolved = path.resolve()
    for candidate in (base, root):
        try:
            return resolved.relative_to(candidate.resolve()).as_posix()
        except ValueError:
            continue
    return str(resolved)


def _entry_path(root: Path, slug: str, gate: str, stored: str) -> Path:
    """Resolve a recorded path back to a file (production-relative first, then repo-relative)."""
    entry = Path(stored)
    if entry.is_absolute():
        return entry
    prod = production_dir(root, slug)
    options = [prod / entry, root / entry] if gate in GUARDED_FILES else [root / entry, prod / entry]
    for option in options:
        if option.is_file():
            return option
    return options[0]


def approve(
    root: Path,
    slug: str,
    gate: str,
    file: str | Path | None = None,
    decided_by: str = "user",
    note: str = "",
) -> dict:
    """Record the SHA-256 of the bytes the user approved. Appends; never rewrites history."""
    if gate not in GATE_NAMES:
        raise ValueError(f"unknown gate {gate!r}; expected one of {', '.join(GATE_NAMES)}")
    prod = production_dir(root, slug)
    base = prod if gate in GUARDED_FILES else root
    if file is None:
        if gate in EXPLICIT_GATES:
            raise ValueError(f"gate {gate} has no fixed file; pass --file PATH")
        path = prod / GUARDED_FILES[gate]
    else:
        path = Path(file)
        if not path.is_absolute():
            path = Path.cwd() / path
    if not path.is_file():
        raise FileNotFoundError(f"no file to approve: {path}")

    row = {
        "gate": gate,
        "file": _stored(path, base, root),
        "sha256": sha256_file(path),
        "decided_by": decided_by,
        "at": _utc_now(),
        "note": note,
    }
    rows = _load(root, slug)
    rows.append(row)
    prod.mkdir(parents=True, exist_ok=True)
    _atomic_write(gates_path(root, slug), rows)
    return row


def history(root: Path, slug: str) -> list[dict]:
    """Every recorded row, oldest first (the approval history)."""
    return _load(root, slug)


def current(root: Path, slug: str) -> dict[str, dict]:
    """Latest row per gate; a later approval of the same gate supersedes the earlier one."""
    latest: dict[str, dict] = {}
    for row in _load(root, slug):
        gate = row.get("gate")
        if gate in GATE_NAMES:
            latest[gate] = row
    return {gate: latest[gate] for gate in GATE_NAMES if gate in latest}


def check(root: Path, slug: str) -> list[GateIssue]:
    """Compare each approval to the file on disk. `unapproved` is INFO: old productions have none."""
    latest = current(root, slug)
    issues: list[GateIssue] = []
    for gate in GATE_NAMES:
        row = latest.get(gate)
        if row is None:
            name = GUARDED_FILES.get(gate)
            if name and (production_dir(root, slug) / name).is_file():
                issues.append(GateIssue(kind="unapproved", gate=gate, file=name))
            continue
        path = _entry_path(root, slug, gate, str(row.get("file", "")))
        approved = str(row.get("sha256", ""))
        if not path.is_file():
            issues.append(
                GateIssue(kind="missing", gate=gate, file=str(row.get("file", "")), approved_sha256=approved)
            )
            continue
        digest = sha256_file(path)
        if digest != approved:
            issues.append(
                GateIssue(
                    kind="changed",
                    gate=gate,
                    file=str(row.get("file", "")),
                    approved_sha256=approved,
                    current_sha256=digest,
                )
            )
    return issues


def format_issues(issues: list[GateIssue]) -> list[str]:
    lines: list[str] = []
    for issue in issues:
        if issue.kind == "changed":
            lines.append(
                f"WARN {issue.gate}: the approved file was edited after approval "
                f"({issue.file}; approved {issue.approved_sha256[:12]}, now {issue.current_sha256[:12]})"
            )
        elif issue.kind == "missing":
            lines.append(
                f"WARN {issue.gate}: the approved file is gone "
                f"({issue.file}; approved {issue.approved_sha256[:12]})"
            )
        else:
            lines.append(f"INFO {issue.gate}: {issue.file} exists but is not approved")
    return lines


def emit_warnings(root: Path, slug: str, stream: TextIO | None = None) -> list[GateIssue]:
    """Print changed/missing approvals to stderr (WARN only; never blocks). Silent with no gates.json."""
    issues = [issue for issue in check(root, slug) if issue.severity == "warning"]
    out = stream or sys.stderr
    for line in format_issues(issues):
        print(line, file=out)
    return issues
