"""New QA checks: scene stillness, cue gaps, script matching, config loading.

Offline: fixtures are short ffmpeg renders in tmp_path. The stillness tests use
a frozen frame versus a moving one, which is exactly the distinction the check
exists to make.
"""

from __future__ import annotations

import json
import subprocess

import numpy as np
import pytest

from studio import qa
from studio.media import FFMPEG


def render(path, source: str, seconds: float = 2.0, audio: bool = False) -> None:
    args = [
        FFMPEG,
        "-y",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        source,
        "-t",
        str(seconds),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
    ]
    if audio:
        args.extend(["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}"])
        args.extend(["-c:a", "aac", "-shortest"])
    args.append(str(path))
    subprocess.run(args, check=True, capture_output=True, text=True)


@pytest.fixture(scope="module")
def frozen_video(tmp_path_factory):
    """A single still frame repeated: nothing moves at all."""
    path = tmp_path_factory.mktemp("stillness") / "frozen.mp4"
    render(path, "color=c=navy:size=1080x1920:rate=30")
    return path


@pytest.fixture(scope="module")
def moving_video(tmp_path_factory):
    """testsrc2 animates continuously, so nothing reads as dead air."""
    path = tmp_path_factory.mktemp("stillness") / "moving.mp4"
    render(path, "testsrc2=size=1080x1920:rate=30")
    return path


def timeline(start=0.0, end=2.0, sfx=(), scenes=2, duration=None):
    window = (end - start) / scenes
    return {
        "durationSeconds": duration if duration is not None else end,
        "scenes": [
            {"id": f"S{index + 1:02d}", "start": start + index * window, "end": start + (index + 1) * window, "props": {}}
            for index in range(scenes)
        ],
        "sfx": [{"src": "x", "at": at, "volume": 1.0} for at in sfx],
        "captions": [],
    }


# --- frame_diffs -------------------------------------------------------------


def test_frame_diffs_reports_zero_for_a_frozen_frame(frozen_video):
    diffs, fps = qa.frame_diffs(frozen_video)
    assert fps == 30.0
    assert diffs.size > 0
    assert diffs.max() < 1e-6


def test_frame_diffs_reports_motion(moving_video):
    diffs, _ = qa.frame_diffs(moving_video)
    assert diffs.size > 0
    assert diffs.mean() > 0.001


def test_frame_diffs_are_normalised(frozen_video):
    diffs, _ = qa.frame_diffs(frozen_video)
    assert 0.0 <= float(diffs.min()) and float(diffs.max()) <= 1.0


# --- scene_stillness ---------------------------------------------------------


def test_scene_stillness_flags_a_frozen_scene(frozen_video):
    scenes = qa.scene_stillness(frozen_video, timeline(scenes=2))
    assert len(scenes) == 2
    for scene in scenes:
        assert scene["still_fraction"] == pytest.approx(1.0)
        assert scene["frame_pairs"] > 0


def test_scene_stillness_passes_a_moving_scene(moving_video):
    scenes = qa.scene_stillness(moving_video, timeline(scenes=2))
    for scene in scenes:
        assert scene["still_fraction"] < 0.4


def test_scene_stillness_reports_scene_bounds(frozen_video):
    scenes = qa.scene_stillness(frozen_video, timeline(scenes=2))
    assert scenes[0]["scene_id"] == "S01"
    assert scenes[0]["start"] == 0.0
    assert scenes[1]["start"] == pytest.approx(1.0)


def test_scene_stillness_threshold_is_honoured(frozen_video):
    loose = qa.scene_stillness(frozen_video, timeline(), threshold=1.0)
    tight = qa.scene_stillness(frozen_video, timeline(), threshold=0.0)
    assert loose[0]["still_fraction"] >= tight[0]["still_fraction"]


def test_scene_stillness_ignores_a_one_frame_scene(frozen_video):
    """A scene shorter than a frame pair reports 0.0, never a false failure."""
    tiny = {
        "durationSeconds": 2.0,
        "scenes": [{"id": "S01", "start": 0.0, "end": 0.01, "props": {}}],
        "sfx": [],
        "captions": [],
    }
    scenes = qa.scene_stillness(frozen_video, tiny)
    assert scenes[0]["still_fraction"] == 0.0
    assert scenes[0]["frame_pairs"] == 0


# --- subject stillness (review N6) ------------------------------------------

# A static grainy plate, wider than the frame so a slow pan has somewhere to go.
_GRAIN_PLATE = (
    "color=c=gray:s=1800x1920:r=30:d=2,"
    "format=gray,noise=alls=90:allf=u"
)
# A high-contrast target: the "subject". A moving square has to be different
# from a still one at the centre, or the test proves nothing.
_SUBJECT = (
    "color=c=white:s=620x620:r=30:d=2,"
    "drawbox=x=40:y=40:w=540:h=540:color=black:t=fill,"
    "drawbox=x=140:y=140:w=340:h=340:color=white:t=fill,"
    "drawbox=x=220:y=220:w=180:h=180:color=black:t=fill"
)


def render_subject(path, x_expr: str, seconds: float = 2.0) -> None:
    """Slow camera pan (40 px/s) with a subject square at `x_expr`.

    The pan is what the whole-frame metric cannot see through: every pixel
    changes, so `still_fraction` stays near zero even when the square is glued
    in place. Only a camera-compensated metric can tell the two apart.
    """
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            _GRAIN_PLATE,
            "-f",
            "lavfi",
            "-i",
            _SUBJECT,
            "-filter_complex",
            f"[0:v]crop=1080:1920:x='min(720,t*40)':y=0[bg];"
            f"[bg][1:v]overlay=x='{x_expr}':y=(H-620)/2:shortest=1",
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
def panning_still_subject(tmp_path_factory):
    path = tmp_path_factory.mktemp("subject") / "pan_still.mp4"
    render_subject(path, "20")
    return path


@pytest.fixture(scope="module")
def panning_moving_subject(tmp_path_factory):
    path = tmp_path_factory.mktemp("subject") / "pan_moving.mp4"
    render_subject(path, "20 + 200*sin(t*5)")
    return path


def test_whole_frame_stillness_is_fooled_by_a_pan(panning_still_subject):
    """The old metric is why N6 exists: a pan hides a frozen subject."""
    scenes = qa.scene_stillness(panning_still_subject, timeline(scenes=2))
    assert all(scene["still_fraction"] < 0.4 for scene in scenes)


def test_subject_stillness_catches_a_frozen_subject_under_a_pan(panning_still_subject):
    scenes = qa.scene_subject_stillness(panning_still_subject, timeline(scenes=2))
    assert len(scenes) == 2
    for scene in scenes:
        assert scene["subject_still_pct"] > 50.0
        assert scene["frame_pairs"] > 0


def test_subject_stillness_passes_a_moving_subject(panning_moving_subject):
    scenes = qa.scene_subject_stillness(panning_moving_subject, timeline(scenes=2))
    for scene in scenes:
        assert scene["subject_still_pct"] < 50.0


def test_subject_stillness_reports_a_percentage_and_its_region(panning_still_subject):
    scenes = qa.scene_subject_stillness(panning_still_subject, timeline())
    for scene in scenes:
        assert 0.0 <= scene["subject_still_pct"] <= 100.0
        assert scene["region"] == "centre"


def test_subject_stillness_uses_a_timeline_subject_rect(panning_still_subject):
    """A scene-level box narrows the region; the report says which was used."""
    tl = timeline(scenes=2)
    for scene in tl["scenes"]:
        scene["qa"] = {"subject_rect": [420, 650, 240, 620]}
    scenes = qa.scene_subject_stillness(panning_still_subject, tl)
    assert all(scene["region"] == "subject_rect" for scene in scenes)


def test_subject_bounds_centre_is_sixty_percent():
    left, top, right, bottom = qa.subject_bounds(None, 240, 426)
    assert (left, top) == (48, 85)
    assert (right - left) == pytest.approx(240 * 0.6, abs=2)
    assert (bottom - top) == pytest.approx(426 * 0.6, abs=2)


def test_subject_bounds_scales_a_1080x1920_rect():
    # A box covering the middle half of the frame in timeline coords.
    left, top, right, bottom = qa.subject_bounds([270, 480, 540, 960], 240, 426)
    assert (left, top) == (60, 106)
    assert (right - left) == pytest.approx(120, abs=1)
    assert (bottom - top) == pytest.approx(213, abs=1)


def test_subject_bounds_ignores_a_degenerate_rect():
    assert qa.subject_bounds([0, 0, 0, 10], 240, 426) == qa.subject_bounds(None, 240, 426)


def test_estimate_translation_recovers_a_known_shift():
    """Phase correlation is sub-pixel: a whole-pixel shift must come back whole."""
    rng = np.random.default_rng(0)
    base = rng.normal(128, 40, (120, 140)).astype(np.float32)
    dy, dx = qa.estimate_translation(base, np.roll(base, (3, -5), axis=(0, 1)))
    assert dy == pytest.approx(-3.0, abs=0.05)
    assert dx == pytest.approx(5.0, abs=0.05)


def test_compensated_diff_ignores_a_pure_translation():
    rng = np.random.default_rng(1)
    base = rng.normal(128, 40, (120, 140)).astype(np.float32)
    moved = np.roll(base, (2, -4), axis=(0, 1))
    bounds = qa.subject_bounds(None, 140, 120)
    assert qa.compensated_diff(base, moved, bounds) < 0.01


def test_final_gate_reports_subject_stillness(panning_still_subject, tmp_path):
    """The gate carries both metrics: the pan passes the old one, fails the new."""
    path = tmp_path / "strict.yaml"
    path.write_text("picture:\n  subject_still_max_pct: 20.0\n")
    report = qa.final_gate(
        panning_still_subject, timeline(scenes=2), config=qa.load_qa_config(path)
    )
    by_name = {item["name"]: item for item in report["checks"]}
    assert by_name["stillness"]["passed"] is True
    assert by_name["subject_stillness"]["passed"] is False
    assert "subject_stillness" in report["failed"]
    assert by_name["subject_stillness"]["value"]["worst_pct"] > 50.0


# --- cue_gaps ----------------------------------------------------------------

def test_cue_gaps_finds_a_silent_stretch():
    silence = timeline(start=0.0, end=12.0, sfx=[], scenes=2)
    gaps = qa.cue_gaps(silence, window=5.0)
    # Scenes at 0 and 6 leave 6 s between them, plus nothing after 12.
    assert gaps
    assert max(gap["duration"] for gap in gaps) >= 5.0


def test_cue_gaps_is_empty_when_cues_are_dense():
    dense = timeline(start=0.0, end=12.0, sfx=[1.0, 3.0, 6.0, 9.0, 11.5], scenes=2)
    assert qa.cue_gaps(dense, window=5.0) == []


def test_cue_gaps_scene_cuts_count_as_events():
    """Scene starts break a gap even with no SFX at all."""
    many = timeline(start=0.0, end=12.0, sfx=[], scenes=6)
    assert qa.cue_gaps(many, window=5.0) == []


def test_cue_gaps_window_is_configurable():
    sparse = timeline(start=0.0, end=12.0, sfx=[6.0], scenes=2)
    assert qa.cue_gaps(sparse, window=5.0) != []
    assert qa.cue_gaps(sparse, window=8.0) == []


def test_cue_gaps_handles_a_missing_duration():
    assert qa.cue_gaps({"scenes": [], "sfx": []}) == []


def test_cue_gaps_payload_shape():
    gaps = qa.cue_gaps(timeline(start=0.0, end=12.0, sfx=[], scenes=2), window=5.0)
    for gap in gaps:
        assert set(gap) == {"start", "end", "duration"}
        assert gap["duration"] == pytest.approx(gap["end"] - gap["start"], abs=1e-3)


# --- script_mismatches -------------------------------------------------------


def _timeline_with_captions(texts):
    return {"captions": [{"text": text, "start": 0.0, "end": 1.0} for text in texts]}


def test_script_mismatches_accepts_identical_text():
    script = {"lines": [{"text": "The deep just saw you."}]}
    assert qa.script_mismatches(_timeline_with_captions(["The deep", "just saw you."]), script) == []


def test_script_mismatches_ignores_punctuation_and_case():
    script = {"lines": [{"text": "Its dinner never sees it coming."}]}
    captions = _timeline_with_captions(["ITS DINNER", "never sees it coming"])
    assert qa.script_mismatches(captions, script) == []


def test_script_mismatches_reports_a_substituted_word():
    script = {"lines": [{"text": "The deep just saw you now."}]}
    mismatches = qa.script_mismatches(_timeline_with_captions(["The deep just saw you most."]), script)
    assert mismatches
    assert "first difference" in mismatches[0]


def test_script_mismatches_reports_dropped_words():
    script = {"lines": [{"text": "one two three four"}]}
    mismatches = qa.script_mismatches(_timeline_with_captions(["one two"]), script)
    assert any("missing" in item for item in mismatches)


def test_script_mismatches_reports_extra_words():
    script = {"lines": [{"text": "one two"}]}
    mismatches = qa.script_mismatches(_timeline_with_captions(["one two three"]), script)
    assert any("extra" in item for item in mismatches)


def test_script_mismatches_handles_an_empty_script():
    assert qa.script_mismatches(_timeline_with_captions(["anything"]), {"lines": []})


# --- config ------------------------------------------------------------------


def test_shipped_qa_config_loads():
    config = qa.load_qa_config()
    assert config.audio("loudness_lufs") == pytest.approx(-14.0)
    assert config.audio("loudness_tolerance_lu") == pytest.approx(1.0)
    assert config.audio("true_peak_dbtp") == pytest.approx(-1.0)
    assert config.picture("still_scene_max_fraction") == pytest.approx(0.40)
    assert config.cues("gap_seconds") == pytest.approx(5.0)
    assert config.video("width") == 1080


def test_missing_config_falls_back_to_defaults(tmp_path):
    config = qa.load_qa_config(tmp_path / "absent.yaml")
    assert config.audio("loudness_lufs") == pytest.approx(-14.0)


def test_config_override_wins(tmp_path):
    path = tmp_path / "qa.yaml"
    path.write_text("audio:\n  loudness_lufs: -16.0\n  nonsense: 1\n")
    config = qa.load_qa_config(path)
    assert config.audio("loudness_lufs") == pytest.approx(-16.0)
    # Untouched keys keep their defaults, unknown keys are ignored.
    assert config.audio("true_peak_dbtp") == pytest.approx(-1.0)


def test_config_is_frozen():
    config = qa.load_qa_config()
    with pytest.raises(Exception):
        config.sections = {}


# --- gate integration --------------------------------------------------------


def test_final_gate_uses_config_thresholds(frozen_video, tmp_path):
    """The same file passes a loose stillness config and fails a strict one."""
    loose_path = tmp_path / "loose.yaml"
    loose_path.write_text("picture:\n  still_scene_max_fraction: 1.0\n")
    strict_path = tmp_path / "strict.yaml"
    strict_path.write_text("picture:\n  still_scene_max_fraction: 0.1\n")

    tl = timeline(scenes=2)
    loose = qa.final_gate(frozen_video, tl, config=qa.load_qa_config(loose_path))
    strict = qa.final_gate(frozen_video, tl, config=qa.load_qa_config(strict_path))

    assert "stillness" not in loose["failed"]
    assert "stillness" in strict["failed"]


def test_final_gate_reports_cue_gaps_as_warnings(moving_video, tmp_path):
    path = tmp_path / "qa.yaml"
    path.write_text("cues:\n  gap_seconds: 0.5\n")
    report = qa.final_gate(moving_video, timeline(scenes=2), config=qa.load_qa_config(path))
    gaps = next(item for item in report["checks"] if item["name"] == "cue_gaps")
    assert gaps["severity"] == "warning"
    if not gaps["passed"]:
        assert "cue_gaps" in report["warnings"]
        assert "cue_gaps" not in report["failed"]


def test_final_gate_script_check_only_runs_with_a_script(moving_video):
    tl = timeline(scenes=2)
    tl["captions"] = [{"text": "one two", "start": 0.0, "end": 1.0}]
    without = qa.final_gate(moving_video, tl)
    assert not any(item["name"] == "caption_text_matches_script" for item in without["checks"])

    with_script = qa.final_gate(moving_video, tl, {"lines": [{"text": "one two"}]})
    matched = next(
        item for item in with_script["checks"] if item["name"] == "caption_text_matches_script"
    )
    assert matched["passed"] is True


def test_final_gate_catches_a_script_mismatch(moving_video):
    tl = timeline(scenes=2)
    tl["captions"] = [{"text": "something else", "start": 0.0, "end": 1.0}]
    report = qa.final_gate(moving_video, tl, {"lines": [{"text": "one two"}]})
    assert "caption_text_matches_script" in report["failed"]


# --- run_qa ------------------------------------------------------------------


def test_run_qa_writes_report_and_contact_sheet(tmp_path, monkeypatch, moving_video):
    """run_qa reads a production folder and writes both artefacts."""
    slug = "unit-qa"
    production = tmp_path / "productions" / slug
    production.mkdir(parents=True)
    tl = timeline(scenes=2)
    (production / "07_timeline.json").write_text(json.dumps(tl), encoding="utf-8")
    (production / "03_script.json").write_text(json.dumps({"lines": []}), encoding="utf-8")
    (production / "renders").mkdir()
    target = production / "renders" / "final.mp4"
    target.write_bytes(moving_video.read_bytes())

    monkeypatch.setattr(qa.paths, "PRODUCTIONS_DIR", tmp_path / "productions")
    report = qa.run_qa(slug)

    assert report["slug"] == slug
    report_path = production / "qa" / "final_qa_report.json"
    assert report_path.exists()
    assert json.loads(report_path.read_text())["slug"] == slug
    assert (production / "qa" / "contact_sheet.png").exists()


def test_run_qa_requires_a_timeline(tmp_path, monkeypatch):
    monkeypatch.setattr(qa.paths, "PRODUCTIONS_DIR", tmp_path / "productions")
    with pytest.raises(FileNotFoundError):
        qa.run_qa("absent")
