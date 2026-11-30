"""Caption-masked motion checks (studio/qa.py `build_motion_mask`).

The task OPEN_ISSUES row 56 records: burned-in caption highlights and callout
pills move even when the picture underneath is frozen, so a static scene used to
pass the stillness gates on the overlay's motion alone. These tests render tiny
clips where only an overlay moves, and check the mask makes the frame pair read
as still while real motion elsewhere still counts.
"""

from __future__ import annotations

import subprocess

import numpy as np
import pytest

from studio import qa
from studio.media import FFMPEG

SECONDS = 1.2


def render(tmp_path, name: str, graph: str) -> object:
    path = tmp_path / name
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            graph,
            "-t",
            str(SECONDS),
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
    return path


def flicker_box(y: int, height: int = 100) -> str:
    """Navy frame with a white box that toggles on every frame."""
    return (
        "color=c=navy:size=1920x1080:rate=30,"
        f"drawbox=x=0:y={y}:w=1920:h={height}:color=white:t=fill:"
        r"enable='lt(mod(t*30\,2)\,1)'"
    )


@pytest.fixture(scope="module")
def caption_clip(tmp_path_factory):
    """Static art; only a box inside the bottom caption band moves."""
    return render(tmp_path_factory.mktemp("mask"), "caption.mp4", flicker_box(920))


@pytest.fixture(scope="module")
def top_motion_clip(tmp_path_factory):
    """The same overlay, but well above the caption band."""
    return render(tmp_path_factory.mktemp("mask"), "top.mp4", flicker_box(100))


@pytest.fixture(scope="module")
def pill_clip(tmp_path_factory):
    """Static art; a callout-sized pill blinks in the middle of the frame."""
    return render(
        tmp_path_factory.mktemp("mask"), "pill.mp4", flicker_box(400, height=140)
    )


def config(enabled: bool = True) -> qa.QAConfig:
    """The repo's thresholds, with masking switched on or off."""
    return qa.QAConfig(sections={"picture": {"motion_mask_enabled": enabled}})


def timeline(*, captions: bool = True, style: str | None = None, scenes=None) -> dict:
    body: dict = {
        "fps": 30,
        "width": 1920,
        "height": 1080,
        "durationSeconds": SECONDS,
        "scenes": scenes
        or [
            {"id": "S01", "start": 0.0, "end": SECONDS / 2, "props": {}},
            {"id": "S02", "start": SECONDS / 2, "end": SECONDS, "props": {}},
        ],
        "sfx": [],
        "captions": [],
    }
    if captions:
        body["captions"] = [
            {"text": "words", "start": 0.0, "end": SECONDS, "words": []}
        ]
    if style is not None:
        body["captionStyle"] = style
    return body


def stillest(rows) -> float:
    return max(row["still_fraction"] for row in rows)


# --- the row 56 bug ----------------------------------------------------------
def test_caption_flicker_reads_as_motion_without_the_mask(caption_clip):
    rows = qa.scene_stillness(
        caption_clip, timeline(), config=config(enabled=False)
    )
    assert stillest(rows) < 0.4


def test_caption_flicker_is_still_once_the_band_is_masked(caption_clip):
    rows = qa.scene_stillness(caption_clip, timeline(), config=config())
    assert stillest(rows) > 0.9


def test_caption_style_none_leaves_the_band_as_scene_art(caption_clip):
    rows = qa.scene_stillness(
        caption_clip, timeline(style="none"), config=config()
    )
    assert stillest(rows) < 0.4


# --- the mask must not hide real motion --------------------------------------
def test_motion_outside_the_band_is_still_detected(top_motion_clip):
    rows = qa.scene_stillness(top_motion_clip, timeline(), config=config())
    assert stillest(rows) < 0.4


def test_per_scene_mask_rects_hide_a_callout_pill(pill_clip):
    def scenes(masked: bool) -> list[dict]:
        extra = {"mask_rects": [[0, 380, 1920, 180]]} if masked else {}
        return [
            {"id": "S01", "start": 0.0, "end": SECONDS / 2, "props": {}, "qa": extra},
            {"id": "S02", "start": SECONDS / 2, "end": SECONDS, "props": {}, "qa": extra},
        ]

    hidden = qa.scene_stillness(
        pill_clip, timeline(scenes=scenes(True)), config=config()
    )
    shown = qa.scene_stillness(
        pill_clip, timeline(scenes=scenes(False)), config=config()
    )
    assert stillest(hidden) > 0.9
    assert stillest(shown) < 0.4

    hidden_subject = qa.scene_subject_stillness(
        pill_clip, timeline(scenes=scenes(True)), config=config()
    )
    shown_subject = qa.scene_subject_stillness(
        pill_clip, timeline(scenes=scenes(False)), config=config()
    )
    assert min(row["subject_still_pct"] for row in hidden_subject) > 90.0
    assert min(row["subject_still_pct"] for row in shown_subject) < 50.0


# --- normalisation -----------------------------------------------------------
def test_masked_pixels_are_dropped_from_the_divisor():
    previous = np.zeros((4, 4))
    current = np.zeros((4, 4))
    current[0:2, :] = 10.0  # visible rows move a little
    current[2:4, :] = 200.0  # masked rows move a lot
    mask = np.zeros((4, 4), dtype=bool)
    mask[2:4, :] = True
    assert qa.pixel_diff(previous, current, mask) == pytest.approx(10.0 / 255.0)


def test_band_motion_does_not_dilute_the_visible_delta():
    previous = np.zeros((4, 4))
    noisy = np.zeros((4, 4))
    noisy[0:2, :] = 10.0
    quiet = noisy.copy()
    mask = np.zeros((4, 4), dtype=bool)
    mask[2:4, :] = True
    noisy[2:4, :] = 200.0
    assert qa.pixel_diff(previous, noisy, mask) == qa.pixel_diff(previous, quiet, mask)


# --- the off switch is exact -------------------------------------------------
def test_masking_disabled_reproduces_the_old_numbers(caption_clip):
    plain, fps = qa.frame_diffs(caption_clip, 480, 270)
    off = qa.build_motion_mask(timeline(), config(False), 480, 270)
    assert not off
    masked, masked_fps = qa.frame_diffs(caption_clip, 480, 270, mask=off)
    assert masked_fps == fps
    assert np.array_equal(plain, masked)

    # The per-scene fraction is the old one too: still pairs over frame count.
    rows = qa.scene_stillness(caption_clip, timeline(), config=config(False))
    pairs = plain  # one scene boundary at half the clip
    first = rows[0]
    expected = round(
        float((pairs[: first["frame_pairs"]] < qa.STILL_FRAME_DELTA).mean()), 4
    )
    assert first["still_fraction"] == expected


def test_payload_names_the_bands_and_the_scene_rects():
    mask = qa.build_motion_mask(
        timeline(
            scenes=[
                {
                    "id": "S01",
                    "start": 0.0,
                    "end": SECONDS,
                    "props": {},
                    "qa": {"mask_rects": [[0, 380, 1920, 180]]},
                }
            ]
        ),
        config(),
        480,
        270,
    )
    payload = qa._mask_payload(mask)
    assert payload["masked"] is True
    assert payload["mask_bands"] == [[0.0, 0.8, 1.0, 0.2]]
    assert payload["mask_scene_rects"] == 1
