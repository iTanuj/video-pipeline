#!/usr/bin/env python3
"""Tile 6 evenly spaced frames per scene into one labelled sheet, one row per scene.

Usage: scene_strip.py <clipDir> <out.png> <sceneId> [sceneId ...]

Reads `<clipDir>/<sceneId>.mp4`, the clips `scene_stillness.py` writes. A motion
score can pass a scene that looks broken (OPEN_ISSUES #49), so every re-staged
scene is accepted on this sheet, opened by a person or by `scripts/look_check.sh`,
not on its number. One image per job keeps image tokens low.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FF = shutil.which("ffmpeg", path="/opt/homebrew/opt/ffmpeg-full/bin") or "ffmpeg"
FP = shutil.which("ffprobe", path="/opt/homebrew/opt/ffmpeg-full/bin") or "ffprobe"
PER_ROW = 6
CELL_W, CELL_H = 320, 180


def frame_count(clip: Path) -> int:
    out = subprocess.run(
        [FP, "-v", "error", "-select_streams", "v:0", "-count_packets",
         "-show_entries", "stream=nb_read_packets", "-of", "json", str(clip)],
        capture_output=True, text=True, check=True,
    ).stdout
    return int(json.loads(out)["streams"][0]["nb_read_packets"])


def picks(n: int, k: int = PER_ROW) -> list[int]:
    """k evenly spaced frame indices from first to last."""
    if n <= 1:
        return [0] * k
    return [round(i * (n - 1) / (k - 1)) for i in range(k)]


def row(clip: Path, label: str, out: Path) -> None:
    sel = "+".join(f"eq(n\\,{i})" for i in picks(frame_count(clip)))
    vf = (
        f"select='{sel}',scale={CELL_W}:{CELL_H},tile={PER_ROW}x1:padding=4:color=white,"
        f"drawtext=text='{label}':fontcolor=white:fontsize=22:x=6:y=6:box=1:boxcolor=black@0.7"
    )
    subprocess.run([FF, "-y", "-v", "error", "-i", str(clip), "-vf", vf, "-frames:v", "1",
                    "-fps_mode", "passthrough", str(out)], check=True)


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__.strip().splitlines()[2])
        return 2
    clip_dir, out, ids = Path(argv[0]), Path(argv[1]), argv[2:]
    missing = [s for s in ids if not (clip_dir / f"{s}.mp4").exists()]
    if missing:
        print(f"missing clips: {', '.join(missing)} (run scene_stillness.py first)")
        return 2
    tmp = Path(tempfile.mkdtemp())
    for i, sid in enumerate(ids):
        row(clip_dir / f"{sid}.mp4", sid, tmp / f"r_{i:03d}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([FF, "-y", "-v", "error", "-framerate", "1", "-i", str(tmp / "r_%03d.png"),
                    "-vf", f"tile=1x{len(ids)}:padding=6:color=red", "-frames:v", "1", str(out)],
                   check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
