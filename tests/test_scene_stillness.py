"""Per-scene stillness tool (scripts/scene_stillness.py): pure logic + one real clip.

The tool must report the gate's own numbers, so the maths lives in studio.qa;
these tests cover the parts this script adds: which frames a scene owns, the
rebased single-scene timeline, the table and the PASS/FAIL thresholds.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import scene_stillness as tool  # noqa: E402

from studio import qa  # noqa: E402
from studio.media import FFMPEG  # noqa: E402


def test_frame_range_matches_the_gate_window():
    """S02 holds frames 40-164, which is the gate's 124 compared pairs."""
    first, last = tool.frame_range(1.36, 5.49, 30.0, 7732)
    assert (first, last) == (40, 164)
    assert last - first == 124


def test_frame_range_clips_to_the_composition():
    assert tool.frame_range(0.0, 100.0, 30.0, 90) == (0, 89)
    assert tool.frame_range(2.5, 3.0, 30.0, 90) == (75, 89)


def test_frame_range_rejects_an_empty_window():
    with pytest.raises(ValueError):
        tool.frame_range(2.0, 2.0, 30.0, 90)


def test_rebase_timeline_is_a_single_scene_from_zero():
    timeline = {"width": 1920, "height": 1080, "fps": 30}
    window = {"scene_id": "S02", "start": 1.36, "end": 5.49, "subject_rect": [780, 520, 420, 300]}
    rebased = tool.rebase_timeline(timeline, window, 125, 30.0)

    assert rebased["width"] == 1920 and rebased["height"] == 1080
    assert rebased["durationSeconds"] == pytest.approx(125 / 30.0)
    scene = rebased["scenes"][0]
    assert (scene["id"], scene["start"], scene["end"]) == ("S02", 0.0, pytest.approx(125 / 30.0))
    assert scene["qa"]["subject_rect"] == [780, 520, 420, 300]


def test_rebase_timeline_omits_a_missing_subject_rect():
    rebased = tool.rebase_timeline({"fps": 30}, {"scene_id": "S01", "start": 0, "end": 1}, 30, 30.0)
    assert "qa" not in rebased["scenes"][0]


def test_row_thresholds_are_inclusive():
    def row(still, subject):
        return tool.Row("S01", "T", still, subject, 40.0, 50.0)

    assert row(40.0, 50.0).passed
    assert not row(40.1, 50.0).passed
    assert not row(40.0, 50.1).passed


def test_format_table_shows_values_limits_and_verdicts():
    rows = [
        tool.Row("S02", "WideRiverBank", 90.3, 98.4, 40.0, 50.0),
        tool.Row("S04", "WideGillWall", 0.0, 19.8, 40.0, 50.0),
        tool.Row("S36", "WideColdWater", 90.3, 98.4, 40.0, 50.0, "the cold stops them"),
    ]
    table = tool.format_table(rows)
    assert "S02" in table and "WideRiverBank" in table
    assert "90.3" in table and "98.4" in table
    assert "<=40.0" in table and "<=50.0" in table
    assert "FAIL" in table and "PASS" in table and "HOLD" in table


def test_a_hold_verdict_is_not_a_pass_or_a_fail():
    """A held scene keeps its numbers but reads HOLD, so it never counts as FAIL."""
    row = tool.Row("S36", "WideColdWater", 100.0, 100.0, 40.0, 50.0, "approved")
    assert row.held and not row.passed
    assert row.verdict == "HOLD"
    clean = tool.Row("S04", "WideGillWall", 0.0, 10.0, 40.0, 50.0, "approved")
    assert clean.verdict == "PASS"  # a hold under the limits needs no excuse


def _timeline(scene_ids=("S01", "S02")):
    scenes = []
    for index, scene_id in enumerate(scene_ids):
        scenes.append(
            {
                "id": scene_id,
                "template": f"T{scene_id}",
                "start": index * 1.0,
                "end": (index + 1) * 1.0,
                "props": {},
            }
        )
    return {"width": 1920, "height": 1080, "fps": 30, "durationSeconds": 2.0, "scenes": scenes}


def test_run_measures_only_the_requested_scenes_and_fails_above_the_limit(tmp_path):
    timeline_path = tmp_path / "timeline.json"
    timeline_path.write_text(json.dumps(_timeline()), encoding="utf-8")
    rendered, measured = [], []
    lines = []

    def fake_render(path, out_dir, scene_id, first, last):
        rendered.append((scene_id, first, last, Path(out_dir)))
        return Path(out_dir) / f"{scene_id}.mp4"

    def fake_measure(clip, timeline, window, frames, fps, cfg):
        measured.append((window["scene_id"], frames))
        return (90.0, 20.0) if window["scene_id"] == "S02" else (10.0, 20.0)

    code = tool.run(
        timeline_path,
        tmp_path / "out",
        ["S02"],
        renderer=fake_render,
        measurer=fake_measure,
        out=lines.append,
    )

    assert code == 1
    assert [item[0] for item in rendered] == ["S02"]
    assert [item[0] for item in measured] == ["S02"]
    assert rendered[0][3] == tmp_path / "out"
    assert any("FAIL" in line for line in lines)


def test_run_passes_a_clean_scene(tmp_path):
    timeline_path = tmp_path / "timeline.json"
    timeline_path.write_text(json.dumps(_timeline()), encoding="utf-8")

    code = tool.run(
        timeline_path,
        tmp_path / "out",
        ["S01"],
        renderer=lambda *args: Path("clip.mp4"),
        measurer=lambda *args: (0.0, 10.0),
        out=lambda *_: None,
    )
    assert code == 0


def test_run_rejects_an_unknown_scene(tmp_path):
    timeline_path = tmp_path / "timeline.json"
    timeline_path.write_text(json.dumps(_timeline()), encoding="utf-8")
    lines = []

    code = tool.run(
        timeline_path, tmp_path / "out", ["S99"], out=lines.append
    )
    assert code == 2
    assert any("S99" in line for line in lines)


def _render_frozen_clip(path: Path, seconds: float = 1.5) -> None:
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=navy:size=1080x1920:rate=30",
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


def test_measure_clip_uses_the_gate_functions_on_the_rendered_clip(tmp_path):
    clip = tmp_path / "S01.mp4"
    _render_frozen_clip(clip)
    timeline = {"width": 1080, "height": 1920, "fps": 30, "durationSeconds": 1.0}
    window = {"scene_id": "S01", "start": 0.0, "end": 1.0, "subject_rect": None}

    still_pct, subject_pct = tool.measure_clip(clip, timeline, window, 30, 30.0, qa.load_qa_config())

    assert still_pct == pytest.approx(100.0)
    assert subject_pct == pytest.approx(100.0)
