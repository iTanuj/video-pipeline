"""Landscape plumbing: one format source of truth across schema, builder, captions and QA."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

from studio import captions, formats, qa
from studio.media import FFMPEG
from studio.timeline import build_timeline, build_timeline_from_paths

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "harness" / "schemas"
CHAM = ROOT / "productions" / "chameleon-mirror-box"


def _schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


def _timeline_dict(width: int, height: int, duration: float) -> dict:
    step = duration / 8
    return {
        "version": 1,
        "fps": 30,
        "width": width,
        "height": height,
        "durationSeconds": duration,
        "scenes": [
            {
                "id": f"S{index + 1:02d}",
                "template": "placeholder",
                "start": round(index * step, 3),
                "end": round((index + 1) * step, 3),
                "props": {},
            }
            for index in range(8)
        ],
    }


# --- one source of truth ----------------------------------------------------


def test_formats_are_the_two_frame_pairs():
    assert formats.PORTRAIT.size == (1080, 1920)
    assert formats.LANDSCAPE.size == (1920, 1080)
    assert formats.for_name(None) is formats.PORTRAIT
    assert formats.for_name("landscape") is formats.LANDSCAPE
    assert formats.match(1080, 1920) is formats.PORTRAIT
    assert formats.match(1920, 1080) is formats.LANDSCAPE
    assert formats.match(1920, 1920) is None


# --- storyboard schema ------------------------------------------------------


def _storyboard(fmt: str | None) -> dict:
    storyboard = {
        "version": 2,
        "title": "t",
        "scenes": [
            {
                "id": f"S{index + 1:02d}",
                "line_ids": [f"L{index + 1:02d}"],
                "template": "placeholder",
                "caption": "low",
                "qa": {"subject_rect": [10, 10, 100, 100]},
            }
            for index in range(8)
        ],
    }
    if fmt is not None:
        storyboard["format"] = fmt
    return storyboard


def test_storyboard_accepts_both_formats_and_absence():
    schema = _schema("storyboard.schema.json")
    jsonschema.validate(_storyboard(None), schema)
    jsonschema.validate(_storyboard("portrait"), schema)
    jsonschema.validate(_storyboard("landscape"), schema)


def test_storyboard_rejects_an_unknown_format():
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(_storyboard("vertical"), _schema("storyboard.schema.json"))


# --- timeline schema: frame pairs and duration per format -------------------


def test_timeline_schema_accepts_the_two_pairs():
    schema = _schema("timeline.schema.json")
    jsonschema.validate(_timeline_dict(1080, 1920, 20), schema)
    jsonschema.validate(_timeline_dict(1920, 1080, 60), schema)


@pytest.mark.parametrize("width,height", [(1920, 1920), (1080, 1080), (1080, 1080)])
def test_timeline_schema_rejects_non_pairs(width, height):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            _timeline_dict(width, height, 60), _schema("timeline.schema.json")
        )


@pytest.mark.parametrize("duration", [19, 91])
def test_portrait_duration_limits(duration):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            _timeline_dict(1080, 1920, duration), _schema("timeline.schema.json")
        )


@pytest.mark.parametrize("duration", [59, 601])
def test_landscape_duration_limits(duration):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            _timeline_dict(1920, 1080, duration), _schema("timeline.schema.json")
        )


def test_landscape_allows_six_hundred_seconds():
    jsonschema.validate(
        _timeline_dict(1920, 1080, 600), _schema("timeline.schema.json")
    )


# --- builder ----------------------------------------------------------------


def _script_and_timing(seconds: float) -> tuple[dict, dict]:
    span = seconds / 8
    lines, spans, words = [], {}, []
    for index in range(8):
        line_id = f"L{index + 1:02d}"
        start = index * span
        lines.append({"id": line_id, "text": "one two three four", "block": "A"})
        spans[line_id] = [round(start, 3), round(start + span, 3)]
        for offset, word in enumerate(("one", "two", "three", "four")):
            word_start = round(start + span * 0.1 + offset * span * 0.15, 3)
            words.append(
                {"w": word, "s": word_start, "e": round(word_start + span * 0.1, 3)}
            )
    timing = {
        "duration": seconds,
        "segment_times": spans,
        "words": words,
        "blocks": [{"id": "A", "start": 0.0, "end": seconds}],
    }
    return {"title": "t", "lines": lines}, timing


def test_builder_portrait_is_the_default():
    script, timing = _script_and_timing(20)
    built = build_timeline("t", script, _storyboard(None), timing)
    assert (built["width"], built["height"]) == (1080, 1920)


def test_builder_landscape_uses_the_landscape_frame():
    script, timing = _script_and_timing(60)
    built = build_timeline("t", script, _storyboard("landscape"), timing)
    assert (built["width"], built["height"]) == (1920, 1080)


# --- captions ---------------------------------------------------------------

LONG = "the river runs cold and fast through the wide delta at night"


def _word_timings(text: str) -> list[dict]:
    words, t = [], 0.0
    for word in text.split():
        words.append({"w": word, "s": round(t, 2), "e": round(t + 0.2, 2)})
        t += 0.22
    return words


def test_landscape_chunks_longer_lines_than_portrait():
    words = _word_timings(LONG)
    landscape = captions.chunk_words(
        words,
        max_chars=formats.LANDSCAPE.caption_max_chars,
        max_words=formats.LANDSCAPE.caption_max_words,
    )
    portrait = captions.chunk_words(
        words,
        max_chars=formats.PORTRAIT.caption_max_chars,
        max_words=formats.PORTRAIT.caption_max_words,
    )
    landscape_text = [" ".join(word["w"] for word in line) for line in landscape]
    portrait_text = [" ".join(word["w"] for word in line) for line in portrait]

    assert all(len(text) <= 35 for text in landscape_text)
    assert any(len(line) > 4 for line in landscape)
    assert all(len(text) <= 21 for text in portrait_text)
    assert all(len(line) <= 4 for line in portrait)


@pytest.mark.skipif(
    not (CHAM / "07_timeline.json").is_file(),
    reason="chameleon production fixtures not present",
)
def test_chameleon_portrait_captions_are_unchanged():
    built = build_timeline_from_paths(
        "chameleon-mirror-box",
        CHAM / "03_script.json",
        CHAM / "05_storyboard.json",
        CHAM / "06_audio" / "timing.json",
        None,
    )
    shipped = json.loads((CHAM / "07_timeline.json").read_text(encoding="utf-8"))
    assert built["captions"] == shipped["captions"]


# --- QA ---------------------------------------------------------------------


def _render(path: Path, size: str, seconds: float = 2.0) -> None:
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color=c=navy:size={size}:rate=30",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=440:duration={seconds}",
            "-t",
            str(seconds),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def _qa_timeline(width: int | None, height: int | None) -> dict:
    base = {
        "durationSeconds": 2.0,
        "scenes": [
            {"id": "S01", "start": 0.0, "end": 1.0, "props": {}},
            {"id": "S02", "start": 1.0, "end": 2.0, "props": {}},
        ],
        "sfx": [{"src": "x", "at": 1.0, "volume": 1.0}],
        "captions": [],
    }
    if width is not None:
        base["width"] = width
    if height is not None:
        base["height"] = height
    return base


def test_frame_size_comes_from_the_timeline_then_config(tmp_path):
    assert qa.frame_size(_qa_timeline(1920, 1080)) == (1920, 1080)
    cfg_path = tmp_path / "qa.yaml"
    cfg_path.write_text("video:\n  width: 1920\n  height: 1080\n")
    assert qa.frame_size(_qa_timeline(None, None), qa.load_qa_config(cfg_path)) == (
        1920,
        1080,
    )


def test_qa_size_check_follows_the_timeline_orientation(tmp_path):
    landscape = tmp_path / "landscape.mp4"
    portrait = tmp_path / "portrait.mp4"
    _render(landscape, "1920x1080")
    _render(portrait, "1080x1920")

    def resolution(video: Path, timeline: dict) -> bool:
        report = qa.final_gate(video, timeline)
        return next(item for item in report["checks"] if item["name"] == "resolution")[
            "passed"
        ]

    assert resolution(landscape, _qa_timeline(1920, 1080)) is True
    assert resolution(portrait, _qa_timeline(1920, 1080)) is False
    assert resolution(landscape, _qa_timeline(1080, 1920)) is False


def test_landscape_contact_sheet_layout(tmp_path):
    video = tmp_path / "landscape.mp4"
    _render(video, "1920x1080")
    scenes = [
        {
            "id": f"S{index + 1:02d}",
            "template": "placeholder",
            "start": index * 0.25,
            "end": (index + 1) * 0.25,
            "props": {},
        }
        for index in range(8)
    ]
    timeline = dict(_qa_timeline(1920, 1080), scenes=scenes)
    target = tmp_path / "sheet.png"
    qa.contact_sheet(video, timeline, out_path=target)

    columns, rows = qa.sheet_layout(len(scenes), formats.LANDSCAPE.sheet_columns)
    assert (columns, rows) == (4, 2)
    thumb_w, thumb_h = formats.LANDSCAPE.thumb
    probe = qa.probe_streams(target)
    stream = qa._video_stream(probe["streams"])
    assert stream
    assert int(stream["width"]) == pytest.approx(
        2 * qa.MARGIN + columns * thumb_w + (columns - 1) * qa.GAP, abs=2
    )
    assert int(stream["height"]) == pytest.approx(
        2 * qa.MARGIN + rows * thumb_h + (rows - 1) * qa.GAP, abs=2
    )


# --- storyboard caption zone ------------------------------------------------

sys.path.insert(0, str(ROOT / "scripts"))
import check_storyboard as check  # noqa: E402


def test_caption_zone_threshold_follows_the_format():
    assert check.caption_zone(540, formats.LANDSCAPE.caption_low_threshold) == "low"
    assert check.caption_zone(539, formats.LANDSCAPE.caption_low_threshold) == "high"
    assert check.caption_zone(1000, formats.PORTRAIT.caption_low_threshold) == "low"
    assert check.caption_zone(999, formats.PORTRAIT.caption_low_threshold) == "high"
    assert check.caption_zone("high", 540) == "high"
