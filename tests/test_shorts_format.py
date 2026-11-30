"""The `short` format: the crayon kit Short, end to end and offline.

A Short is researched and scripted like any other video, then a cheap model turns
the timed script into `scenes/scenes.json` for the style's kit, and the kit renders
it at Tier 0. No Opus, no music, no film stage. Every check here is deterministic;
the renderer is a fake script, so the real one never runs.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio import cli
from studio.conductor import engine, models, registry, state
from studio.web.app import create_app

REPO = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "shorts"
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))

import check_scenes_sync  # noqa: E402  (the scripts under test)
import check_script  # noqa: E402
import check_voice  # noqa: E402

from studio import package  # noqa: E402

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

STAGE_PROMPT = "# Stub stage\n\nWrite the files listed below.\n\n## Acceptance\n- the listed files exist.\n"

SHORT_PIPELINE = """
formats:
  short:
    stages: [scenes, render_short]
stages:
  scenes:
    kind: llm
    role: storyboarder
    prompt: harness/stages/05S_scenes.md
    writes: ["scenes/scenes.json"]
  render_short:
    kind: tier0
    run: ["sh harness/style/wi-crayon/kit/render.sh {prod}/scenes/scenes.json {prod}/renders/short.mp4"]
    writes: ["renders/short.mp4"]
opus:
  command: ["claude", "-p"]
  budget: {film: 1, film_correction: 1}
  reason: "test: one film run per production"
reviewer_role: reviewer
"""

FAKE_RENDER = """#!/bin/sh
set -e
mkdir -p "$(dirname "$2")"
printf 'fake video\\n' > "$2"
printf 'fake cover\\n' > "$(dirname "$2")/cover.jpg"
printf '[]\\n' > "$(dirname "$2")/callouts.json"
"""


def _root(tmp_path: Path, *, pipeline: str | None = None, kit: bool = True) -> Path:
    """A temp repo root with the lane, a pipeline, the routing and the crayon kit."""
    root = tmp_path / "repo"
    (root / "config").mkdir(parents=True)
    (root / "scripts").mkdir()
    (root / "harness" / "stages").mkdir(parents=True)
    (root / "config" / "channel.yaml").write_text(LANE, encoding="utf-8")
    shutil.copyfile(REPO / "config" / "models.yaml", root / "config" / "models.yaml")
    source = Path(pipeline) if pipeline else REPO / "config" / "pipeline.yaml"
    shutil.copyfile(source, root / "config" / "pipeline.yaml")
    (root / "harness" / "stages" / "05S_scenes.md").write_text(STAGE_PROMPT, encoding="utf-8")
    if kit:
        kit_dir = root / "harness" / "style" / "wi-crayon" / "kit"
        kit_dir.mkdir(parents=True)
        render = kit_dir / "render.sh"
        render.write_text(FAKE_RENDER, encoding="utf-8")
        render.chmod(0o755)
    style_dir = root / "harness" / "style" / "lt-scams"
    style_dir.mkdir(parents=True)
    (style_dir / "STYLE.md").write_text("# STYLE\n\nPaper cut.\n", encoding="utf-8")
    return root


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = _root(tmp_path)
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    return root


@pytest.fixture()
def outcome(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Record the conductor call instead of running a model."""
    calls: list[str] = []

    def fake_run(root: Path, slug: str, **kwargs) -> str:
        calls.append(slug)
        return "waiting_gate:script_short"

    monkeypatch.setattr(engine, "run", fake_run)
    return calls


# --- the registry ------------------------------------------------------------


def test_the_repo_pipeline_has_a_short_format() -> None:
    pipeline = registry.load_pipeline(REPO)
    assert "short" in pipeline.formats
    assert pipeline.formats["short"].stages == [
        "research",
        "research_factcheck",
        "script_short",
        "script_factcheck",
        "voice",
        "scenes",
        "render_short",
        "qa_short",
        "package",
    ]


def test_the_short_format_uses_no_opus_and_no_music() -> None:
    pipeline = registry.load_pipeline(REPO)
    stages = {name: pipeline.stages[name] for name in pipeline.formats["short"].stages}
    assert not [stage for stage in stages.values() if stage.kind == "opus"]
    assert "music_pick" not in stages
    assert "film" not in stages
    assert stages["render_short"].gate is not None
    assert stages["render_short"].gate.name == "8_preview"


# --- studio make --format short ----------------------------------------------


def test_make_a_short_records_the_short_format(
    repo: Path, outcome: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.main(
        [
            "make",
            "What if you could breathe underwater",
            "--style",
            "wi-crayon",
            "--subject",
            "water",
            "--format",
            "short",
        ]
    )
    assert code == 0
    assert outcome == ["what-if-you-could-breathe-underwater"]
    prod = repo / "productions" / outcome[0]
    assert json.loads((prod / "conductor.json").read_text())["format"] == "short"
    captured = capsys.readouterr()
    assert "L3 PASS" in captured.err


def test_make_a_short_needs_a_style_with_a_kit(
    repo: Path, outcome: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.main(
        [
            "make",
            "What if you could taste colours",
            "--style",
            "lt-scams",
            "--subject",
            "taste",
            "--format",
            "short",
        ]
    )
    assert code == 2
    assert "can't make Shorts yet" in capsys.readouterr().err
    assert outcome == []
    assert not (repo / "productions").exists()


# --- scripts/check_scenes_sync.py --------------------------------------------


def _short_prod(tmp_path: Path) -> Path:
    """A production built from the kit's demo scene list and matching fake timing."""
    prod = tmp_path / "prod"
    (prod / "scenes").mkdir(parents=True)
    (prod / "06_audio").mkdir()
    shutil.copyfile(FIXTURES / "scenes.json", prod / "scenes" / "scenes.json")
    shutil.copyfile(FIXTURES / "script.json", prod / "03_script.json")
    shutil.copyfile(FIXTURES / "timing.json", prod / "06_audio" / "timing.json")
    return prod


def test_scenes_sync_passes_on_the_demo_scene_list(tmp_path: Path) -> None:
    prod = _short_prod(tmp_path)
    assert check_scenes_sync.check(prod) == []


def test_scenes_sync_fails_when_a_caption_is_not_in_the_script(tmp_path: Path) -> None:
    prod = _short_prod(tmp_path)
    path = prod / "scenes" / "scenes.json"
    scenes = json.loads(path.read_text())
    scenes["beats"][0]["caption"] = "Picture it. You swim away."
    path.write_text(json.dumps(scenes))
    failures = check_scenes_sync.check(prod)
    assert any("is not part of the line" in failure for failure in failures)


def test_scenes_sync_fails_when_a_beat_is_outside_its_line(tmp_path: Path) -> None:
    prod = _short_prod(tmp_path)
    path = prod / "scenes" / "scenes.json"
    scenes = json.loads(path.read_text())
    scenes["beats"][1]["t_end"] = 6.2
    path.write_text(json.dumps(scenes))
    failures = check_scenes_sync.check(prod)
    assert any("is outside the line" in failure for failure in failures)


def test_scenes_sync_fails_when_the_audio_is_not_covered(tmp_path: Path) -> None:
    prod = _short_prod(tmp_path)
    path = prod / "scenes" / "scenes.json"
    scenes = json.loads(path.read_text())
    scenes["beats"][-1]["t_end"] = 23.0
    path.write_text(json.dumps(scenes))
    failures = check_scenes_sync.check(prod)
    assert any("the beats end at" in failure for failure in failures)


def test_scenes_sync_cli_reports_sync_ok(tmp_path: Path) -> None:
    prod = _short_prod(tmp_path)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_scenes_sync.py"), str(prod)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("SYNC_OK")


def test_scenes_sync_help_exits_zero() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_scenes_sync.py"), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "usage: check_scenes_sync.py" in result.stdout


# --- the browser API ---------------------------------------------------------


def test_the_api_reports_the_short_format(tmp_path: Path) -> None:
    root = _root(tmp_path)
    with TestClient(create_app(root)) as http:
        assert http.get("/api/pipeline/formats").json() == ["long", "short"]


# --- the script and voice checks know the Short rules ------------------------


def test_check_script_short_rules() -> None:
    """`--format short` keeps every rule and adds the 45-60 s own."""
    errs: list[str] = []
    warns: list[str] = []
    check_script.short_checks(
        {
            "target_seconds": 52,
            "lines": [{"text": "What if you could breathe underwater?"}, {"text": "Would you try it?"}],
        },
        errs,
        warns,
    )
    assert (errs, warns) == ([], [])


def test_check_script_short_rejects_a_long_target_and_no_question() -> None:
    errs: list[str] = []
    warns: list[str] = []
    check_script.short_checks(
        {"target_seconds": 210, "lines": [{"text": "Picture it."}, {"text": "That is all."}]},
        errs,
        warns,
    )
    assert any("target_seconds 210" in err for err in errs)
    assert any("first line" in err for err in errs)
    assert any("last line" in err for err in errs)


def test_check_voice_short_needs_a_question_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from studio import llm

    monkeypatch.setattr(llm, "_append_log", lambda entry, production: None)
    prod = tmp_path / "prod"
    prod.mkdir()
    last = "Would you swap your lungs for gills?"
    script = {
        "title": "Breathe",
        "lines": [{"id": "L01", "text": "Breathe under water."}, {"id": "L02", "text": last}],
    }
    (prod / "03_script.json").write_text(json.dumps(script), encoding="utf-8")
    reply = json.dumps(
        {"verdict": "PASS", "protagonist": "a swimmer", "robotic": [], "stop_listening": None}
    )

    def run(*flags: str) -> int:
        return check_voice.main(
            [str(prod), *flags],
            transport=lambda spec, payload: (reply, {}),
            guide="GUIDE",
        )

    assert run("--format", "short") == 0
    script["lines"][1]["text"] = "Swap your lungs for gills."
    (prod / "03_script.json").write_text(json.dumps(script), encoding="utf-8")
    assert run("--format", "short") == 1
    assert run() == 0


# --- the package adapter -----------------------------------------------------


def test_short_stage_builds_a_portrait_timeline(tmp_path: Path) -> None:
    prod = _short_prod(tmp_path)
    film = package.short_stage(prod)
    assert (film["width"], film["height"]) == (1080, 1920)
    assert film["duration"] == 26.0
    assert film["captions"][0] == {"start": 0.0, "end": 2.6, "text": "Picture it. You dive in."}
    assert film["music_plan"] == {"tracks": {}}


def test_ensure_short_timeline_writes_the_qa_timeline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _short_prod(tmp_path)
    (tmp_path / "prod").rename(tmp_path / "demo")
    monkeypatch.setattr(package.paths, "PRODUCTIONS_DIR", tmp_path)
    assert package.ensure_short_timeline("demo") is True
    timeline = json.loads((tmp_path / "demo" / "07_timeline.json").read_text())
    assert (timeline["width"], timeline["height"]) == (1080, 1920)
    assert timeline["captions"][-1]["text"] == "Would you swap your lungs for gills?"
    assert package.ensure_short_timeline("demo") is False


def test_install_cover_fills_the_thumbnail_slot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    prod = _short_prod(tmp_path)
    (prod / "renders").mkdir()
    (prod / "renders" / "cover.jpg").write_bytes(b"cover")
    (tmp_path / "prod").rename(tmp_path / "demo")
    monkeypatch.setattr(package.paths, "PRODUCTIONS_DIR", tmp_path)
    target = package.install_cover("demo", tmp_path / "demo" / "10_package")
    assert target is not None
    assert target.name == "thumbnail.png"
    assert target.read_bytes() == b"cover"


# --- the conductor reaches render_short --------------------------------------


def test_the_conductor_reaches_render_short(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pipeline = tmp_path / "short.yaml"
    pipeline.write_text(SHORT_PIPELINE, encoding="utf-8")
    root = _root(tmp_path, pipeline=pipeline)
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    worker = root / "scripts" / "oc_worker.sh"
    shutil.copyfile(REPO / "scripts" / "oc_worker.sh", worker)
    worker.chmod(0o755)
    monkeypatch.setenv("OC_BIN", str(REPO / "tests" / "fixtures" / "conductor" / "fake_opencode.py"))
    monkeypatch.setenv("OC_LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("OC_USAGE", str(tmp_path / "usage.jsonl"))
    monkeypatch.setenv("OC_IDLE_SECONDS", "120")
    monkeypatch.setenv("OC_POLL_SECONDS", "1")
    monkeypatch.setenv("FAKE_REVIEWER_ID", models.opencode_ids("reviewer", REPO)[0])
    monkeypatch.delenv("FAKE_OC_MODE", raising=False)

    slug = "what-if-you-could-breathe-underwater"
    state.write_conductor(root, slug, topic="Test Short", style="wi-crayon", format="short")
    assert engine.run(root, slug, until="render_short") == "finished"

    prod = root / "productions" / slug
    assert (prod / "scenes" / "scenes.json").is_file()
    assert (prod / "renders" / "short.mp4").read_text() == "fake video\n"
    assert (prod / "renders" / "cover.jpg").is_file()
