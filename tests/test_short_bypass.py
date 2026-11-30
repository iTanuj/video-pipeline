"""`studio make` must build the format it was asked for, never a long video by accident.

The bug: picking "Short" in the Make form passed the lane check as a Short and then
built a long video (with the budgeted Opus film run), because the lane format was
guessed from `--from-short` instead of from `--format`.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio import cli
from studio.conductor import engine
from studio.web import runner
from studio.web.app import SHORTS_NOT_AUTOMATED, create_app

REPO = Path(__file__).resolve().parents[1]

LANE = """
name: The What If Club
lane:
  id: whatif-science
  promise: "What if ... : science what-ifs"
  primary_format: short
  premise_voice: second-person
  long_form:
    rule: expand-a-winner
    beat: median
    stats_file: research/channel-audit/public/videos.json
    stats_max_age_days: 7
  reach_risk_terms: [poison]
  film_styles: []
"""

PIPELINE = """
formats:
  long:
    stages: [research, script]
stages:
  research:
    kind: tier0
    run: []
    writes: []
  script:
    kind: tier0
    run: []
    writes: ["03_script.json"]
    gate: {name: 3_script, mode: human}
opus:
  command: ["claude", "-p"]
  budget: {film: 1, film_correction: 1}
  reason: "test: one film run per production"
reviewer_role: reviewer
"""

PIPELINE_WITH_SHORT = PIPELINE.replace(
    "  long:\n    stages: [research, script]",
    "  long:\n    stages: [research, script]\n  short:\n    stages: [research, script]",
)

APPROVALS = """# Style approvals

| style | approved by | at | STYLE.md sha256 | styleframe sha256 | note |
|---|---|---|---|---|---|
| lt-scams | user | 2026-11-26 | 979bad3d16a4 | fcb7752d02c5 | approved |
"""


def _root(tmp_path: Path, *, pipeline: str = PIPELINE) -> Path:
    """A temp repo root: the lane, the pipeline, the routing and the style list."""
    config = tmp_path / "config"
    config.mkdir(parents=True, exist_ok=True)
    (config / "channel.yaml").write_text(LANE, encoding="utf-8")
    (config / "pipeline.yaml").write_text(pipeline, encoding="utf-8")
    shutil.copyfile(REPO / "config" / "models.yaml", config / "models.yaml")
    return tmp_path


def _stats(root: Path, rows: list[dict]) -> None:
    path = root / "research" / "channel-audit" / "public" / "videos.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows), encoding="utf-8")


def _shorts(*rows: tuple[str, int]) -> list[dict]:
    return [
        {"id": vid, "tab": "short", "title": f"Short {vid}", "view_count": views}
        for vid, views in rows
    ]


# --- the command line --------------------------------------------------------


def test_long_without_a_winner_fails_the_lane_and_creates_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _root(tmp_path)
    _stats(root, _shorts(("s1", 1000), ("s2", 100)))
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    code = cli.main(
        ["make", "What if you could taste colours", "--style", "lt-scams",
         "--subject", "taste", "--format", "long"]
    )
    err = capsys.readouterr().err
    assert code == 2
    assert "L1 FAIL" in err
    assert "Not creating anything" in err
    assert not (root / "productions").exists()


def test_a_short_is_refused_when_no_short_format_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _root(tmp_path)
    _stats(root, _shorts(("s1", 1000), ("s2", 100)))
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    code = cli.main(
        ["make", "What if you could taste colours", "--style", "lt-scams",
         "--subject", "taste", "--format", "short"]
    )
    err = capsys.readouterr().err
    assert code == 2
    assert SHORTS_NOT_AUTOMATED in err
    assert not (root / "productions").exists()


def test_long_from_a_winner_is_created(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _root(tmp_path)
    _stats(root, _shorts(("s1", 1000), ("s2", 100)))
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    calls: list[dict] = []

    def fake_run(_root: Path, slug: str, **kwargs) -> str:
        calls.append({"slug": slug, **kwargs})
        return "waiting_gate:script"

    # The launch itself (the conductor run) is what the existing make tests stub out.
    monkeypatch.setattr(engine, "run", fake_run)
    code = cli.main(
        ["make", "What if you could taste colours", "--style", "lt-scams",
         "--subject", "taste", "--from-short", "s1", "--format", "long",
         "--until", "research"]
    )
    capsys.readouterr()
    assert code == 0
    prod = root / "productions" / "what-if-you-could-taste-colours"
    assert prod.is_dir()
    assert json.loads((prod / "conductor.json").read_text())["format"] == "long"
    assert [row["slug"] for row in calls] == ["what-if-you-could-taste-colours"]


# --- the browser API ---------------------------------------------------------


@pytest.fixture()
def api_root(tmp_path: Path) -> Path:
    root = _root(tmp_path)
    studio_bin = root / ".venv" / "bin" / "studio"
    studio_bin.parent.mkdir(parents=True)
    studio_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    studio_bin.chmod(0o755)
    style_dir = root / "harness" / "style" / "lt-scams"
    style_dir.mkdir(parents=True)
    (style_dir / "STYLE.md").write_text("# STYLE\n\nPaper cut.\n", encoding="utf-8")
    (style_dir / "styleframe.jpg").write_bytes(b"jpg")
    (root / "harness" / "style" / "APPROVALS.md").write_text(APPROVALS, encoding="utf-8")
    _stats(root, _shorts(("s1", 1000), ("s2", 100)))
    return root


@pytest.fixture()
def launched(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake_launch(args: list[str], log_path: Path, root: Path | None = None) -> int:
        calls.append(list(args))
        return 4242

    monkeypatch.setattr(runner, "launch", fake_launch)
    return calls


def test_formats_route_lists_the_pipeline_formats(api_root: Path) -> None:
    with TestClient(create_app(api_root)) as http:
        response = http.get("/api/pipeline/formats")
    assert response.status_code == 200
    assert response.json() == ["long"]


def test_make_sends_the_long_format_and_a_winner(
    api_root: Path, launched: list[list[str]]
) -> None:
    with TestClient(create_app(api_root)) as http:
        response = http.post(
            "/api/make",
            json={
                "topic": "What if you could taste colours",
                "style": "lt-scams",
                "subject": "taste",
                "format": "long",
                "from_short": "s1",
            },
        )
    assert response.status_code == 202
    assert ["--format", "long"] == launched[-1][
        launched[-1].index("--format"): launched[-1].index("--format") + 2
    ]


def test_make_refuses_a_short_when_none_is_automated(
    api_root: Path, launched: list[list[str]]
) -> None:
    with TestClient(create_app(api_root)) as http:
        response = http.post(
            "/api/make",
            json={
                "topic": "What if you could taste colours",
                "style": "lt-scams",
                "subject": "taste",
                "format": "short",
            },
        )
    assert response.status_code == 422
    assert SHORTS_NOT_AUTOMATED in response.json()["detail"]
    assert launched == []


def test_formats_route_reports_a_short_format(tmp_path: Path) -> None:
    root = _root(tmp_path, pipeline=PIPELINE_WITH_SHORT)
    with TestClient(create_app(root)) as http:
        assert http.get("/api/pipeline/formats").json() == ["long", "short"]
