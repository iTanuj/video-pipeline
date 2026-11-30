"""QA: captionStyle "none" delivers the words as a CC sidecar, not burned in.

The callout look makes `caption_coverage` meaningless (captions are keywords,
not the spoken text), so the gate passes only when the production ships
`10_package/captions.srt` next to its renders/ folder.
"""

from __future__ import annotations

import subprocess

import pytest

from studio import qa
from studio.media import FFMPEG


@pytest.fixture(scope="module")
def production_video(tmp_path_factory):
    """A real 2 s clip at productions/<slug>/renders/final.mp4."""
    prod = tmp_path_factory.mktemp("prod") / "10_package"
    prod.mkdir(parents=True)
    root = prod.parent
    renders = root / "renders"
    renders.mkdir()
    video = renders / "final.mp4"
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-f", "lavfi",
         "-i", "color=c=navy:size=1920x1080:rate=30",
         "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video)],
        check=True, capture_output=True, text=True,
    )
    return video


def timeline(style: str | None, captions: list[dict] | None = None) -> dict:
    block = {
        "durationSeconds": 2.0,
        "scenes": [{"id": "S01", "start": 0.0, "end": 2.0, "props": {}}],
        "sfx": [{"src": "x", "at": 1.0, "volume": 1.0}],
        "captions": captions or [],
        "width": 1920,
        "height": 1080,
    }
    if style is not None:
        block["captionStyle"] = style
    return block


def coverage_check(report: dict) -> dict:
    return next(item for item in report["checks"] if item["name"] == "caption_coverage")


def test_none_passes_when_the_cc_sidecar_exists(production_video):
    srt = production_video.parent.parent / "10_package" / "captions.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:02,000\nHello.\n", encoding="utf-8")
    try:
        report = qa.final_gate(production_video, timeline("none"))
        item = coverage_check(report)
        assert item["passed"]
        assert item["value"] == "captions delivered as CC: 10_package/captions.srt"
    finally:
        srt.unlink()


def test_none_fails_without_the_cc_sidecar(production_video):
    report = qa.final_gate(production_video, timeline("none"))
    item = coverage_check(report)
    assert not item["passed"]
    assert item["value"] == "captionStyle none needs 10_package/captions.srt"
    assert "caption_coverage" in report["failed"]


def test_other_styles_still_measure_coverage(production_video):
    # Spoken words with no caption line covering them: coverage is 0.
    spoken = [{"text": "Hello.", "start": 0.0, "end": 0.0,
               "words": [{"w": "Hello.", "s": 0.0, "e": 1.0}]}]
    report = qa.final_gate(production_video, timeline("doc", spoken))
    item = coverage_check(report)
    assert not item["passed"]
    assert item["value"] == 0.0
    assert "spoken time" in item["threshold"]
