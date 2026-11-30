"""Tests for studio.qa: interval maths, freeze triage, and the final gate.

Offline: QA fixtures are tiny ffmpeg renders (testsrc + sine) in tmp_path.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from studio import qa
from studio.media import FFMPEG

TIMELINE = {
    "version": 1,
    "fps": 30,
    "width": 1080,
    "height": 1920,
    "durationSeconds": 6,
    "scenes": [
        {"id": "intro", "template": "placeholder", "start": 0, "end": 3, "props": {}},
        {"id": "outro", "template": "placeholder", "start": 3, "end": 6, "props": {}},
    ],
}

# Same timeline but scoped to the 3 s fixture, so every gate can pass.
TIMELINE_MATCHING_DURATION = {
    "version": 1,
    "fps": 30,
    "width": 1080,
    "height": 1920,
    "durationSeconds": 3,
    "scenes": [
        {"id": "intro", "template": "placeholder", "start": 0, "end": 1.5, "props": {}},
        {"id": "outro", "template": "placeholder", "start": 1.5, "end": 3, "props": {}},
    ],
}


@pytest.fixture(scope="module")
def vertical_video(tmp_path_factory) -> Path:
    """3 s 1080x1920 testsrc2 + sine at the target loudness, h264 yuv420p + aac.

    testsrc2 rather than testsrc: testsrc is a static colour-bar chart, so the
    stillness check would (correctly) fail it as dead air. testsrc2 animates,
    which is what a clean fixture has to look like.
    The sine is pre-amplified so the measured integrated loudness lands inside
    the -14±1 LUFS gate without a second pass.
    """
    directory = tmp_path_factory.mktemp("qa_fixture")
    video = directory / "final_video.mp4"
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=1080x1920:rate=30:duration=3",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=3,volume=8dB",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(video),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return video


# --- interval maths --------------------------------------------------------
def test_merge_intervals_collapses_overlap():
    assert qa.merge_intervals([(0, 2), (1, 3), (5, 6)]) == [(0, 3), (5, 6)]


def test_merge_intervals_drops_empty_and_sorts():
    assert qa.merge_intervals([(3, 3), (2, 1), (5, 7), (0, 1)]) == [(0, 1), (5, 7)]


# --- caption coverage ------------------------------------------------------
def test_coverage_full_when_captions_span_speech():
    words = [(0.0, 1.0), (1.0, 2.0), (2.5, 3.5)]
    caption = [(0.0, 2.0), (2.5, 3.5)]
    assert qa.caption_coverage(words, caption) == pytest.approx(1.0)


def test_coverage_counts_only_spoken_time():
    # Silence between 2.0 and 3.0 must not penalise the score.
    words = [(0.0, 1.0), (3.0, 4.0)]
    caption = [(0.0, 1.0), (3.0, 4.0)]
    assert qa.caption_coverage(words, caption) == pytest.approx(1.0)


def test_coverage_misses_a_gap():
    assert qa.caption_coverage([(0.0, 4.0)], [(0.0, 2.0)]) == pytest.approx(0.5)


def test_coverage_is_zero_without_captions():
    assert qa.caption_coverage([(0.0, 1.0)], []) == pytest.approx(0.0)


def test_coverage_without_words_is_vacuous():
    assert qa.caption_coverage([], []) == pytest.approx(1.0)


def test_coverage_threshold_boundary():
    words = [(0.0, 20.0)]
    # 95% covered: above the 90% gate but worth pinning the exact value.
    caption = [(0.0, 19.0)]
    assert qa.caption_coverage(words, caption) == pytest.approx(0.95)
    assert qa.caption_coverage(words, caption) >= qa.CAPTION_MIN_COVERAGE
    # 85% covered: below the gate.
    caption = [(0.0, 17.0)]
    assert qa.caption_coverage(words, caption) < qa.CAPTION_MIN_COVERAGE


# --- freeze triage ---------------------------------------------------------
SCENES = [
    {"scene_id": "a", "start": 0.0, "end": 10.0, "duration": 10.0},
    {"scene_id": "b", "start": 10.0, "end": 18.0, "duration": 8.0},
]


def test_freeze_in_held_tail_is_ignored():
    # Scene a holds its last frame from 8.0s; a 1.2s freeze at 8.6s is expected.
    ignored, reason = qa.freeze_is_ignorable(8.6, 9.8, SCENES)
    assert ignored is True
    assert "scene a" in reason


def test_freeze_mid_scene_blocks():
    ignored, reason = qa.freeze_is_ignorable(2.0, 3.5, SCENES)
    assert ignored is False
    assert "mid-scene" in reason


def test_freeze_spanning_past_scene_end_blocks():
    # Starts inside the tail but runs past the scene: not a legitimate hold.
    ignored, _reason = qa.freeze_is_ignorable(9.2, 11.0, SCENES)
    assert ignored is False


def test_freeze_outside_every_scene_blocks():
    ignored, reason = qa.freeze_is_ignorable(100.0, 102.0, SCENES)
    assert ignored is False
    assert "outside" in reason


def test_triage_splits_blocking_from_ignored():
    freezes = [
        {"start": 2.0, "end": 3.5},
        {"start": 8.6, "end": 9.8},
    ]
    blocking, ignored = qa.triage_freezes(freezes, SCENES)
    assert [segment["start"] for segment in blocking] == [2.0]
    assert [segment["start"] for segment in ignored] == [8.6]


def test_freeze_payload_is_json_safe():
    blocking, ignored = qa.triage_freezes([{"start": 2.0, "end": 3.5}], SCENES)
    payload = qa.freeze_payload(blocking + ignored)
    assert payload[0]["start"] == 2.0
    assert isinstance(payload[0]["reason"], str)
    assert json.loads(json.dumps(payload)) == payload


def test_hold_tail_is_fractional_and_capped():
    assert qa.hold_tail(10.0) == pytest.approx(3.0)  # capped
    assert qa.hold_tail(4.0) == pytest.approx(1.4)
    assert qa.hold_tail(0.0) == 0.0


# --- scene windows ---------------------------------------------------------
def test_scene_windows_derived_from_timeline():
    windows = qa.scene_windows(TIMELINE)
    assert [w["scene_id"] for w in windows] == ["intro", "outro"]
    assert windows[1]["start"] == 3.0 and windows[1]["end"] == 6.0


# --- detectors on real fixtures --------------------------------------------
def test_probe_streams_finds_video_and_audio(vertical_video):
    info = qa.probe_streams(vertical_video)
    kinds = {stream.get("codec_type") for stream in info["streams"]}
    assert "video" in kinds and "audio" in kinds
    assert info["duration"] == pytest.approx(3.0, abs=0.2)


def test_detect_black_clean_on_testsrc(vertical_video):
    assert qa.detect_black(vertical_video) == []


def test_detect_freezes_clean_on_testsrc(vertical_video):
    # testsrc2 animates a rolling counter; nothing freezes for >= 1 s.
    assert qa.detect_freezes(vertical_video) == []


def test_measure_loudness_on_sine(vertical_video):
    loudness = qa.measure_loudness(vertical_video)
    assert loudness["integrated_lufs"] is not None
    assert loudness["true_peak_dbtp"] is not None


def test_scene_frames_extract_midpoints(vertical_video, tmp_path):
    frames_dir = tmp_path / "frames"
    frames = qa.scene_frames(vertical_video, TIMELINE_MATCHING_DURATION, out_dir=frames_dir)
    assert [path.name for path in frames] == ["intro.png", "outro.png"]
    for path in frames:
        assert path.stat().st_size > 0


def test_contact_sheet_builds_grid(vertical_video, tmp_path):
    target = tmp_path / "contact_sheet.png"
    result = qa.contact_sheet(
        vertical_video, TIMELINE_MATCHING_DURATION, out_path=target
    )
    assert result == target
    assert target.stat().st_size > 0
    # Tile of 2 scenes (1 row x 2 cols) of 270x480 thumbs: 600 px wide total.
    probe = qa.probe_streams(target)
    video = qa._video_stream(probe["streams"])
    assert video and int(video["width"]) >= 2 * qa.THUMB_W
    assert video and int(video["height"]) >= qa.THUMB_H


# --- contact sheet layout --------------------------------------------------
def test_sheet_layout_six_columns_and_growing_rows():
    assert qa.sheet_layout(19) == (6, 4)  # the pilot's 19-scene video
    assert qa.sheet_layout(12) == (6, 2)
    assert qa.sheet_layout(13) == (6, 3)
    assert qa.sheet_layout(6) == (6, 1)
    assert qa.sheet_layout(7) == (6, 2)


def test_sheet_layout_fits_every_scene():
    for count in range(1, 40):
        columns, rows = qa.sheet_layout(count)
        assert columns * rows >= count
        assert columns <= qa.COLS


def test_sheet_layout_small_and_empty_counts():
    assert qa.sheet_layout(2) == (2, 1)
    assert qa.sheet_layout(0) == (qa.COLS, 0)
    with pytest.raises(ValueError):
        qa.sheet_layout(-1)


def test_sheet_layout_custom_columns():
    assert qa.sheet_layout(19, columns=4) == (4, 5)
    with pytest.raises(ValueError):
        qa.sheet_layout(3, columns=0)


def test_contact_sheet_includes_all_nineteen_scenes(vertical_video, tmp_path):
    """A 19-scene video must not lose scenes past the old 12-slot cap."""
    scenes = [
        {
            "id": f"scene_{index}",
            "template": "placeholder",
            "start": index * (3 / 19),
            "end": (index + 1) * (3 / 19),
            "props": {},
        }
        for index in range(19)
    ]
    timeline = dict(TIMELINE_MATCHING_DURATION, scenes=scenes)
    target = tmp_path / "contact_sheet_19.png"
    qa.contact_sheet(vertical_video, timeline, out_path=target)
    assert target.stat().st_size > 0

    columns, rows = qa.sheet_layout(19)
    assert (columns, rows) == (6, 4)
    probe = qa.probe_streams(target)
    video = qa._video_stream(probe["streams"])
    assert video
    expected_width = 2 * qa.MARGIN + columns * qa.THUMB_W + (columns - 1) * qa.GAP
    expected_height = 2 * qa.MARGIN + rows * qa.THUMB_H + (rows - 1) * qa.GAP
    assert int(video["width"]) == pytest.approx(expected_width, abs=2)
    assert int(video["height"]) == pytest.approx(expected_height, abs=2)


# --- check shape -----------------------------------------------------------
def test_check_shape():
    item = qa.check("duration", True, 30.0, "20-60s")
    assert item == {
        "name": "duration",
        "passed": True,
        "value": 30.0,
        "threshold": "20-60s",
    }


# --- final gate ------------------------------------------------------------
def test_final_gate_flags_short_duration(vertical_video):
    timeline = dict(TIMELINE, durationSeconds=120)
    report = qa.final_gate(vertical_video, timeline)
    names = {item["name"] for item in report["checks"]}
    assert {"duration", "resolution", "fps", "audio_present", "blackdetect",
            "freezedetect", "loudness_integrated", "true_peak",
            "caption_coverage"} <= names
    duration_check = next(item for item in report["checks"] if item["name"] == "duration")
    assert duration_check["passed"] is False
    assert report["passed"] is False


def test_final_gate_captions_gate(vertical_video):
    timeline = dict(
        TIMELINE_MATCHING_DURATION,
        captions=[
            {
                "text": "hello there",
                "start": 0.0,
                "end": 1.0,
                "words": [{"w": "hello", "s": 0.0, "e": 0.5}, {"w": "there", "s": 0.5, "e": 1.0}],
            }
        ],
    )
    report = qa.final_gate(vertical_video, timeline)
    # The fixture carries no word timestamps outside the captions, so spoken
    # time == covered time and the coverage gate passes vacuously.
    coverage = next(item for item in report["checks"] if item["name"] == "caption_coverage")
    assert coverage["value"] == pytest.approx(1.0)
    assert coverage["passed"] is True


def test_final_gate_missing_video(tmp_path):
    with pytest.raises(FileNotFoundError):
        qa.final_gate(tmp_path / "absent.mp4", TIMELINE)


def test_final_gate_report_is_json_safe(vertical_video):
    report = qa.final_gate(vertical_video, TIMELINE_MATCHING_DURATION)
    round_tripped = json.loads(json.dumps(report))
    assert round_tripped == json.loads(json.dumps(round_tripped))
    assert report["passed"] is True  # clean fixture passes every gate
