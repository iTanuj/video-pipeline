"""Offline tests for hash-bound gate approvals (`studio/gates.py`, `studio gate`)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from studio import cli, gates, paths

ROOT = Path(__file__).resolve().parent.parent


def _production(tmp_path: Path) -> Path:
    prod = tmp_path / "productions" / "demo"
    prod.mkdir(parents=True)
    (prod / "03_script.json").write_text('{"v": 1}\n', encoding="utf-8")
    return prod


def _issues(tmp_path: Path, slug: str = "demo") -> list[gates.GateIssue]:
    return gates.check(tmp_path, slug)


def test_approve_then_check_clean(tmp_path: Path) -> None:
    prod = _production(tmp_path)
    row = gates.approve(tmp_path, "demo", "3_script")

    assert row["gate"] == "3_script"
    assert row["file"] == "03_script.json"
    assert row["decided_by"] == "user"
    assert row["sha256"] == gates.sha256_file(prod / "03_script.json")
    assert row["at"].endswith("Z")
    assert _issues(tmp_path) == []


def test_edited_file_is_changed(tmp_path: Path) -> None:
    prod = _production(tmp_path)
    gates.approve(tmp_path, "demo", "3_script")
    (prod / "03_script.json").write_text('{"v": 2}\n', encoding="utf-8")

    issues = _issues(tmp_path)
    assert [(issue.kind, issue.gate) for issue in issues] == [("changed", "3_script")]
    assert issues[0].severity == "warning"
    assert issues[0].approved_sha256 != issues[0].current_sha256
    assert "edited after approval" in gates.format_issues(issues)[0]


def test_deleted_file_is_missing(tmp_path: Path) -> None:
    prod = _production(tmp_path)
    gates.approve(tmp_path, "demo", "3_script")
    (prod / "03_script.json").unlink()

    issues = _issues(tmp_path)
    assert [(issue.kind, issue.gate) for issue in issues] == [("missing", "3_script")]
    assert "is gone" in gates.format_issues(issues)[0]


def test_second_approval_appends_and_becomes_current(tmp_path: Path) -> None:
    prod = _production(tmp_path)
    first = gates.approve(tmp_path, "demo", "3_script", note="first pass")
    (prod / "03_script.json").write_text('{"v": 2}\n', encoding="utf-8")
    second = gates.approve(tmp_path, "demo", "3_script", decided_by="user", note="after the fix")

    rows = gates.history(tmp_path, "demo")
    assert [row["note"] for row in rows] == ["first pass", "after the fix"]
    assert gates.current(tmp_path, "demo") == {"3_script": second}
    assert second["sha256"] != first["sha256"]
    assert _issues(tmp_path) == []


def test_unknown_gate_refused(tmp_path: Path) -> None:
    _production(tmp_path)
    with pytest.raises(ValueError, match="unknown gate"):
        gates.approve(tmp_path, "demo", "4_brief")
    assert not gates.gates_path(tmp_path, "demo").exists()


def test_missing_file_refused(tmp_path: Path) -> None:
    (tmp_path / "productions" / "demo").mkdir(parents=True)
    with pytest.raises(FileNotFoundError, match="no file to approve"):
        gates.approve(tmp_path, "demo", "3_script")
    assert not gates.gates_path(tmp_path, "demo").exists()


def test_explicit_gate_needs_a_file(tmp_path: Path) -> None:
    _production(tmp_path)
    with pytest.raises(ValueError, match="pass --file"):
        gates.approve(tmp_path, "demo", "8_preview")


def test_scout_gate_is_stored_relative_to_the_repo(tmp_path: Path) -> None:
    _production(tmp_path)
    premise = tmp_path / "productions" / "_scout" / "2026-11-24" / "00_premises.json"
    premise.parent.mkdir(parents=True)
    premise.write_text("[]\n", encoding="utf-8")

    row = gates.approve(tmp_path, "demo", "0_scout", file=premise)
    assert row["file"] == "productions/_scout/2026-11-24/00_premises.json"
    assert [issue.kind for issue in _issues(tmp_path) if issue.severity == "warning"] == []

    premise.write_text("[{}]\n", encoding="utf-8")
    warnings = [issue for issue in _issues(tmp_path) if issue.severity == "warning"]
    assert [(issue.kind, issue.gate) for issue in warnings] == [("changed", "0_scout")]


def test_atomic_write_leaves_no_temp_file(tmp_path: Path) -> None:
    prod = _production(tmp_path)
    gates.approve(tmp_path, "demo", "3_script")
    gates.approve(tmp_path, "demo", "3_script")

    names = sorted(path.name for path in prod.iterdir())
    assert names == ["03_script.json", "gates.json"]
    payload = json.loads((prod / "gates.json").read_text(encoding="utf-8"))
    assert len(payload["gates"]) == 2


def test_unapproved_is_info_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _production(tmp_path)
    issues = _issues(tmp_path)

    assert [(issue.kind, issue.gate) for issue in issues] == [("unapproved", "3_script")]
    assert issues[0].severity == "info"
    assert gates.format_issues(issues)[0].startswith("INFO 3_script")

    monkeypatch.setattr(paths, "ROOT", tmp_path)
    assert cli.main(["gate", "check", "demo"]) == 0


def test_no_gates_file_means_no_issues(tmp_path: Path) -> None:
    _production(tmp_path)
    assert [issue for issue in _issues(tmp_path) if issue.kind != "unapproved"] == []
    assert gates.current(tmp_path, "demo") == {}
    assert gates.emit_warnings(tmp_path, "demo", stream=_Sink()) == []


class _Sink:
    def __init__(self) -> None:
        self.text = ""

    def write(self, text: str) -> int:
        self.text += text
        return len(text)


def test_cli_approve_and_check_round_trip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    prod = _production(tmp_path)
    monkeypatch.setattr(paths, "ROOT", tmp_path)

    assert cli.main(["gate", "approve", "demo", "3_script", "--by", "user", "--note", "ok"]) == 0
    out = capsys.readouterr().out
    assert gates.sha256_file(prod / "03_script.json")[:12] in out
    assert cli.main(["gate", "check", "demo"]) == 0

    (prod / "03_script.json").write_text('{"v": 9}\n', encoding="utf-8")
    assert cli.main(["gate", "check", "demo"]) == 1
    assert "edited after approval" in capsys.readouterr().out

    assert cli.main(["gate", "approve", "demo", "3_script", "--note", "after edit"]) == 0
    assert cli.main(["gate", "list", "demo"]) == 0
    lines = [line.rstrip() for line in capsys.readouterr().out.splitlines()]
    assert lines[-1].endswith("current")  # the second approval is the live one
    assert not lines[-2].endswith("current")


def _load_checker(name: str):
    spec = importlib.util.spec_from_file_location(f"_checker_{name}", ROOT / "scripts" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("module_name", "filename", "gate"),
    (
        ("check_script", "03_script.json", "3_script"),
        ("check_storyboard", "05_storyboard.json", "5_storyboard"),
    ),
)
def test_consumers_warn_only_when_a_gate_changed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    module_name: str,
    filename: str,
    gate: str,
) -> None:
    prod = _production(tmp_path)
    (prod / filename).write_text('{"v": 1}\n', encoding="utf-8")
    module = _load_checker(module_name)
    monkeypatch.setattr(module, "ROOT", tmp_path)

    module.gate_warnings(prod)
    assert capsys.readouterr().err == ""  # no gates.json: exactly the old behaviour

    gates.approve(tmp_path, "demo", gate)
    module.gate_warnings(prod)
    assert capsys.readouterr().err == ""  # approved and untouched

    (prod / filename).write_text('{"v": 2}\n', encoding="utf-8")
    module.gate_warnings(prod)
    err = capsys.readouterr().err
    assert err.count("\n") == 1
    assert gate in err and "edited after approval" in err
