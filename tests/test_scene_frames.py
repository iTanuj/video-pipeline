"""Neighbouring scenes must share a frame boundary: a rounded length leaves 1-frame black gaps."""
from pathlib import Path

SHORT = Path(__file__).resolve().parents[1] / "render" / "src" / "compositions" / "Short.tsx"


def test_landscape_scene_length_is_end_frame_minus_start_frame():
    src = SHORT.read_text()
    assert "from={Math.round(scene.start * fps)}" in src
    assert "Math.round(scene.end * fps) - Math.round(scene.start * fps)" in src
    assert "isLandscape(timeline.width, timeline.height)" in src
