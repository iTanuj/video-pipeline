"""Deliberate still holds (`qa.hold_reason`) and the narrow exemption they buy.

The user approved two intentional still moments in the long-form pilot: a
cold-killed shark beat and the end card. Those scenes may skip the two
stillness checks, but only on a landscape film, at most two scenes, each no
longer than the configured limit - and nothing else in the gate moves.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

import test_check_storyboard_longform as longform
from studio import formats, qa
from studio.media import FFMPEG
from studio.timeline import build_timeline
from test_timeline_build import SCRIPT, TIMING, eight, scene as timeline_scene

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "harness" / "schemas"
REASON = "the cold stops the three sharks: approved kill beat"
SHORT_REASON = "cold kill"


# --- fixtures ---------------------------------------------------------------


def render(path, source: str, size: str, seconds: float = 2.0) -> None:
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"{source}:size={size}:rate=30",
            "-t",
            str(seconds),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.fixture(scope="module")
def frozen_landscape(tmp_path_factory):
    """A 1920x1080 still frame: both stillness metrics read it as fully still."""
    path = tmp_path_factory.mktemp("hold") / "frozen_landscape.mp4"
    render(path, "color=c=navy", "1920x1080")
    return path


@pytest.fixture(scope="module")
def frozen_portrait(tmp_path_factory):
    path = tmp_path_factory.mktemp("hold") / "frozen_portrait.mp4"
    render(path, "color=c=navy", "1080x1920")
    return path


def timeline(scene_count: int = 2, *, width: int = 1920, height: int = 1080, duration: float = 2.0, holds=()):
    """Uniform scenes spanning `duration`; `holds` maps a scene index to a reason."""
    window = duration / scene_count
    scenes = []
    for index in range(scene_count):
        block: dict = {}
        if index in holds:
            block["hold_reason"] = holds[index]
        scenes.append(
            {
                "id": f"S{index + 1:02d}",
                "template": "T",
                "start": round(index * window, 3),
                "end": round((index + 1) * window, 3),
                "props": {},
                **({"qa": block} if block else {}),
            }
        )
    return {
        "width": width,
        "height": height,
        "durationSeconds": duration,
        "scenes": scenes,
        "sfx": [],
        "captions": [],
    }


def by_name(report: dict, name: str) -> dict:
    return next(item for item in report["checks"] if item["name"] == name)


# --- schema -----------------------------------------------------------------


def storyboard_with(*qa_blocks: dict) -> dict:
    scenes = []
    for index, block in enumerate(qa_blocks):
        scenes.append(
            {
                "id": f"S{index + 1:02d}",
                "line_ids": [f"L{index + 1:02d}"],
                "template": "diagram_plate",
                "props": {"setup": "wide_a"},
                "caption": "low",
                "qa": block,
            }
        )
    while len(scenes) < 8:
        index = len(scenes)
        scenes.append(
            {
                "id": f"S{index + 1:02d}",
                "line_ids": [f"L{index + 1:02d}"],
                "template": "diagram_plate",
                "props": {"setup": "wide_a"},
                "caption": "low",
                "qa": {"subject_rect": [10, 10, 100, 100]},
            }
        )
    return {
        "title": "t",
        "version": 2,
        "format": "landscape",
        "scenes": scenes,
    }


def validate_storyboard(sb: dict) -> list[str]:
    schema = json.loads((SCHEMA_DIR / "storyboard.schema.json").read_text())
    root = {"$ref": "#/definitions/v2", "definitions": schema["definitions"]}
    return [
        f"{'/'.join(map(str, e.path))}: {e.message}"
        for e in jsonschema.Draft7Validator(root).iter_errors(sb)
    ]


def test_storyboard_schema_accepts_a_hold_reason():
    errors = validate_storyboard(
        storyboard_with({"subject_rect": [10, 10, 100, 100], "hold_reason": REASON})
    )
    assert errors == []


def test_storyboard_schema_rejects_a_short_hold_reason():
    errors = validate_storyboard(
        storyboard_with(
            {"subject_rect": [10, 10, 100, 100], "hold_reason": SHORT_REASON}
        )
    )
    assert any("hold_reason" in message for message in errors)


def test_timeline_schema_accepts_a_hold_reason():
    schema = json.loads((SCHEMA_DIR / "timeline.schema.json").read_text())
    scene = {
        "id": "S01",
        "template": "T",
        "start": 0.0,
        "end": 10.0,
        "props": {},
        "caption": "low",
        "qa": {"subject_rect": [10, 10, 100, 100], "hold_reason": REASON},
    }
    extra = [
        {
            "id": f"S{index + 2:02d}",
            "template": "T",
            "start": float(index + 1) * 10.0,
            "end": float(index + 2) * 10.0,
            "props": {},
            "caption": "low",
            "qa": {"subject_rect": [10, 10, 100, 100]},
        }
        for index in range(7)
    ]
    document = {
        "version": 1,
        "fps": 30,
        "width": 1920,
        "height": 1080,
        "durationSeconds": 80.0,
        "scenes": [scene, *extra],
    }
    assert list(jsonschema.Draft7Validator(schema).iter_errors(document)) == []

    document["scenes"][0]["qa"]["hold_reason"] = SHORT_REASON
    assert list(jsonschema.Draft7Validator(schema).iter_errors(document))


# --- studio/timeline.py -----------------------------------------------------


def _storyboard(hold: str | None) -> dict:
    held = timeline_scene("S01", ["L01"])
    if hold is not None:
        held["qa"] = {"subject_rect": [10, 10, 100, 100], "hold_reason": hold}
    return {
        "version": 2,
        "title": "t",
        "scenes": eight(held, timeline_scene("S02", ["L02"])),
    }


def test_timeline_carries_the_hold_reason():
    built = build_timeline("test", copy.deepcopy(SCRIPT), _storyboard(REASON), copy.deepcopy(TIMING))
    assert built["scenes"][0]["qa"] == {
        "subject_rect": [10, 10, 100, 100],
        "hold_reason": REASON,
    }


def test_timeline_without_a_hold_is_unchanged():
    """Byte-identical output for every film that declares no hold."""
    before = build_timeline("test", copy.deepcopy(SCRIPT), _storyboard(None), copy.deepcopy(TIMING))
    after = build_timeline("test", copy.deepcopy(SCRIPT), _storyboard(None), copy.deepcopy(TIMING))
    assert json.dumps(before) == json.dumps(after)
    for scene in before["scenes"]:
        assert scene["qa"] == {"subject_rect": [10, 10, 100, 100]}
        assert "hold_reason" not in scene["qa"]


# --- qa.hold_exemptions -----------------------------------------------------


def test_no_holds_means_no_exemptions():
    honoured, problems = qa.hold_exemptions(timeline())
    assert honoured == {} and problems == []


def test_a_landscape_hold_is_honoured():
    honoured, problems = qa.hold_exemptions(timeline(holds={0: REASON}))
    assert honoured == {"S01": REASON}
    assert problems == []


def test_a_portrait_hold_is_rejected_with_a_reason():
    honoured, problems = qa.hold_exemptions(
        timeline(width=1080, height=1920, holds={0: REASON})
    )
    assert honoured == {}
    assert any("portrait" in problem for problem in problems)


def test_more_than_five_holds_are_rejected():
    honoured, problems = qa.hold_exemptions(
        timeline(7, holds={i: REASON for i in range(6)})
    )
    assert honoured == {}
    assert any("6 held scenes" in problem for problem in problems)


def test_a_long_hold_is_rejected():
    honoured, problems = qa.hold_exemptions(
        timeline(2, duration=18.0, holds={0: REASON})  # 9 s per scene
    )
    assert honoured == {}
    assert any("S01 held for 9.00 s" in problem for problem in problems)


def test_the_config_limits_are_the_defaults():
    cfg = qa.load_qa_config()
    assert cfg.picture("still_hold_max_scenes") == qa.STILL_HOLD_MAX_SCENES == 5
    assert cfg.picture("still_hold_max_seconds") == qa.STILL_HOLD_MAX_SECONDS == 8.5


# --- qa.final_gate ----------------------------------------------------------


def test_final_gate_excuses_held_scenes(frozen_landscape):
    held = timeline(holds={0: REASON, 1: REASON})
    report = qa.final_gate(frozen_landscape, held)

    for name, key in (("stillness", "worst_fraction"), ("subject_stillness", "worst_pct")):
        item = by_name(report, name)
        assert item["passed"], item
        assert item["value"]["worst"] is None
        assert item["value"][key] == 0.0
        exempt = {scene["scene_id"]: scene.get("exempt") for scene in item["value"]["scenes"]}
        assert exempt == {"S01": REASON, "S02": REASON}


def test_a_held_scene_does_not_hide_an_unheld_one(frozen_landscape):
    report = qa.final_gate(frozen_landscape, timeline(holds={0: REASON}))

    for name in ("stillness", "subject_stillness"):
        item = by_name(report, name)
        assert not item["passed"]
        assert item["value"]["worst"] == "S02"
        scenes = {scene["scene_id"]: scene for scene in item["value"]["scenes"]}
        assert scenes["S01"]["exempt"] == REASON
        assert "exempt" not in scenes["S02"]


def test_final_gate_rejects_a_portrait_hold(frozen_portrait):
    tl = timeline(width=1080, height=1920, holds={0: REASON, 1: REASON})
    report = qa.final_gate(frozen_portrait, tl)

    for name in ("stillness", "subject_stillness"):
        item = by_name(report, name)
        assert not item["passed"]
        assert "portrait" in item["threshold"]
        assert any("portrait" in problem for problem in item["value"]["hold_problems"])


def test_final_gate_rejects_six_holds(frozen_landscape):
    report = qa.final_gate(frozen_landscape, timeline(6, holds={i: REASON for i in range(6)}))

    for name in ("stillness", "subject_stillness"):
        item = by_name(report, name)
        assert not item["passed"]
        assert any("6 held scenes" in problem for problem in item["value"]["hold_problems"])


def test_final_gate_rejects_a_held_scene_over_the_limit(frozen_landscape):
    # A 9 s hold is over `still_hold_max_seconds`.
    tl = {
        "width": 1920,
        "height": 1080,
        "durationSeconds": 9.0,
        "scenes": [
            {
                "id": "S01",
                "template": "T",
                "start": 0.0,
                "end": 9.0,
                "props": {},
                "qa": {"hold_reason": REASON},
            }
        ],
    }
    report = qa.final_gate(frozen_landscape, tl)

    for name in ("stillness", "subject_stillness"):
        item = by_name(report, name)
        assert not item["passed"]
        assert any("held for 9.00 s" in problem for problem in item["value"]["hold_problems"])


def test_blackdetect_and_freezedetect_ignore_holds(frozen_landscape):
    """Only the two stillness checks know about holds."""
    report = qa.final_gate(frozen_landscape, timeline(holds={0: REASON, 1: REASON}))
    freeze = by_name(report, "freezedetect")
    assert "hold_reason" not in json.dumps(freeze["value"])


# --- scripts/check_storyboard.py --------------------------------------------


def test_check_storyboard_rejects_a_portrait_hold(tmp_path):
    sb = longform.film(format="portrait")
    sb["scenes"][3]["qa"]["hold_reason"] = REASON
    code, out = longform.run(tmp_path, sb)
    assert code == 1 and "FAIL still_hold: 1 scene(s)" in out
    assert "portrait" in out


def test_check_storyboard_rejects_six_holds(tmp_path):
    sb = longform.film()
    for index in (2, 5, 9, 13, 17, 19):
        sb["scenes"][index]["qa"]["hold_reason"] = REASON
    code, out = longform.run(tmp_path, sb)
    assert code == 1 and "FAIL still_hold: 6 scenes held (max 5)" in out


def test_check_storyboard_rejects_a_short_reason(tmp_path):
    sb = longform.film()
    sb["scenes"][7]["qa"]["hold_reason"] = SHORT_REASON
    code, out = longform.run(tmp_path, sb)
    assert code == 1 and "FAIL still_hold S08: hold_reason is 9 chars" in out


def test_check_storyboard_rejects_a_hold_over_the_time_limit(tmp_path):
    starts = [0.0, 8.8] + [11.8 + 3.0 * k for k in range(38)]
    sb = longform.film()
    sb["scenes"][0]["qa"]["hold_reason"] = REASON
    code, out = longform.run(tmp_path, sb, starts=starts)
    assert code == 1 and "FAIL still_hold S01: 8.80 s measured (> 8.5 s held)" in out


def test_check_storyboard_accepts_two_short_holds(tmp_path):
    sb = longform.film()
    for index in (11, 29):
        sb["scenes"][index]["qa"]["hold_reason"] = REASON
    code, out = longform.run(tmp_path, sb)
    assert code == 0, out
    assert "ACCEPT_OK" in out


# --- scripts/scene_stillness.py ---------------------------------------------


def _still_tool_run(tmp_path, tl: dict, measured=(90.0, 90.0)):
    timeline_path = tmp_path / "timeline.json"
    timeline_path.write_text(json.dumps(tl), encoding="utf-8")
    lines: list[str] = []
    code = sys.modules["scene_stillness"].run(
        timeline_path,
        tmp_path / "out",
        [],
        renderer=lambda *args: Path("clip.mp4"),
        measurer=lambda *args: measured,
        out=lines.append,
    )
    return code, "\n".join(lines)


@pytest.fixture(scope="module", name="scene_stillness")
def scene_stillness_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    import scene_stillness

    return scene_stillness


def test_scene_stillness_tool_reports_a_hold(scene_stillness, tmp_path):
    code, out = _still_tool_run(tmp_path, timeline(holds={0: REASON, 1: REASON}))
    assert code == 0
    assert "HOLD" in out and "FAIL" not in out
    assert out.count("HOLD by user approval") == 1


def test_scene_stillness_tool_still_fails_without_a_hold(scene_stillness, tmp_path):
    code, out = _still_tool_run(tmp_path, timeline())
    assert code == 1
    assert "FAIL" in out and "HOLD" not in out


def test_scene_stillness_tool_fails_a_rejected_hold(scene_stillness, tmp_path):
    portrait = timeline(width=1080, height=1920, holds={0: REASON, 1: REASON})
    code, out = _still_tool_run(tmp_path, portrait)
    assert code == 1
    assert "hold rejected: portrait" in out
    assert "FAIL" in out
