#!/usr/bin/env python3
"""Per-scene stillness check that matches the final QA gate.

Usage: scene_stillness.py <timeline.json> <outDir> [sceneId ...]

`studio qa` measures whole-frame and subject stillness on a full render, so a
worker fixing one scene must wait minutes to learn whether the fix landed.
`render/scripts/motion_check.mjs` is fast but only compares a scene's first and
last frame, which passes scenes the real gate fails.

This tool renders each requested scene's own frame range with Remotion
(composition `Short`, muted, default h264 so the frames match a normal render),
then measures both gate metrics by calling the functions in `studio/qa.py` on a
single-scene rebased timeline. Nothing is re-implemented: the numbers are the
gate's own.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from studio import qa  # noqa: E402

RENDER_DIR = ROOT / "render"
COMPOSITION = "Short"
DEFAULT_FPS = 30


@dataclass(frozen=True)
class Row:
    """One scene's gate metrics, in percent, with the gate's own limits."""

    scene_id: str
    template: str
    still_pct: float
    subject_pct: float
    still_max: float
    subject_max: float
    hold_reason: str | None = None

    @property
    def passed(self) -> bool:
        return self.still_pct <= self.still_max and self.subject_pct <= self.subject_max

    @property
    def held(self) -> bool:
        """A declared, approved hold that the gate will excuse."""
        return self.hold_reason is not None and not self.passed

    @property
    def verdict(self) -> str:
        if self.held:
            return "HOLD"
        return "PASS" if self.passed else "FAIL"


def frame_range(start: float, end: float, fps: float, total_frames: int) -> tuple[int, int]:
    """The inclusive frame range the gate counts for this scene.

    Mirrors `qa.scene_stillness`: pairs from `floor(start*fps)` to
    `ceil(end*fps)-1`, clipped to the composition, so rendering exactly these
    frames yields exactly the gate's frame pairs.
    """
    if total_frames <= 0:
        raise ValueError("composition has no frames")
    first = max(0, int(math.floor(start * fps)))
    last = min(total_frames - 1, int(math.ceil(end * fps)) - 1)
    if last < first:
        raise ValueError(f"empty frame range for {start}-{end}s at {fps}fps")
    return first, last


def rebase_timeline(timeline: dict, window: dict, frames: int, fps: float) -> dict:
    """A one-scene timeline whose scene spans the rendered clip.

    The clip starts at frame 0, so the scene's window moves to 0 and keeps the
    same frame count and `subject_rect`; `qa` then measures it unchanged.
    """
    scene: dict = {
        "id": window["scene_id"],
        "start": 0.0,
        "end": frames / fps,
    }
    if window.get("subject_rect"):
        scene["qa"] = {"subject_rect": list(window["subject_rect"])}
    clip = {"fps": fps, "durationSeconds": frames / fps, "scenes": [scene]}
    for key in ("width", "height"):
        if timeline.get(key):
            clip[key] = int(timeline[key])
    return clip


def remotion_command(timeline_path: Path, target: Path, first: int, last: int) -> list[str]:
    """`npx remotion render Short <out> --frames=a-b`, muted, normal codec."""
    binary = RENDER_DIR / "node_modules" / ".bin" / "remotion"
    launcher = [str(binary)] if binary.exists() else ["npx", "remotion"]
    return [
        *launcher,
        "render",
        COMPOSITION,
        str(target),
        f"--props={timeline_path}",
        f"--frames={first}-{last}",
        "--muted",
        "--codec=h264",
        "--log=error",
    ]


def render_clip(
    timeline_path: Path, out_dir: Path, scene_id: str, first: int, last: int
) -> Path:
    """Render one scene's frame range to `<outDir>/<sceneId>.mp4`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{scene_id}.mp4"
    subprocess.run(
        remotion_command(
            Path(timeline_path).resolve(), target.resolve(), first, last
        ),
        cwd=RENDER_DIR,
        check=True,
    )
    return target


def measure_clip(
    clip: Path,
    timeline: dict,
    window: dict,
    frames: int,
    fps: float,
    config: qa.QAConfig,
) -> tuple[float, float]:
    """(still %, subject-still %) from the gate's own measurement functions."""
    clip_timeline = rebase_timeline(timeline, window, frames, fps)
    still = qa.scene_stillness(
        clip, clip_timeline, threshold=float(config.picture("still_frame_delta"))
    )[0]
    subject = qa.scene_subject_stillness(
        clip,
        clip_timeline,
        threshold=float(config.picture("subject_still_delta")),
        centre_fraction=float(config.picture("subject_centre_fraction")),
    )[0]
    return still["still_fraction"] * 100.0, subject["subject_still_pct"]


def format_table(rows: list[Row]) -> str:
    """Fixed-width table: scene, template, both percentages, PASS/FAIL."""
    still_max = rows[0].still_max if rows else 40.0
    subject_max = rows[0].subject_max if rows else 50.0
    header = f"{'scene':<6} {'template':<20} {'still%':>7} {'subject%':>9}  verdict"
    lines = [
        header,
        f"{'':<6} {'':<20} {f'<={still_max:.1f}':>7} {f'<={subject_max:.1f}':>9}",
        "-" * len(header),
    ]
    for row in rows:
        lines.append(
            f"{row.scene_id:<6} {row.template[:20]:<20} "
            f"{row.still_pct:>7.1f} {row.subject_pct:>9.1f}  "
            f"{row.verdict}"
        )
    return "\n".join(lines)


def run(
    timeline_path: Path,
    out_dir: Path,
    scene_ids: list[str],
    *,
    config: qa.QAConfig | None = None,
    renderer=render_clip,
    measurer=measure_clip,
    out=print,
) -> int:
    """Render and measure the requested scenes; returns the process exit code."""
    cfg = config if config is not None else qa.load_qa_config()
    timeline = json.loads(Path(timeline_path).read_text(encoding="utf-8"))
    fps = float(timeline.get("fps") or DEFAULT_FPS)
    duration = float(timeline.get("durationSeconds") or 0.0)
    total_frames = max(1, int(round(duration * fps)))
    windows = qa.scene_windows(timeline)
    if not windows:
        out("timeline has no scenes")
        return 2

    if scene_ids:
        known = {window["scene_id"] for window in windows}
        unknown = [scene_id for scene_id in scene_ids if scene_id not in known]
        if unknown:
            out(f"unknown scene id(s): {', '.join(unknown)}")
            return 2
        wanted = set(scene_ids)
        windows = [window for window in windows if window["scene_id"] in wanted]

    templates = {
        str(scene.get("id")): str(scene.get("template") or "?")
        for scene in timeline.get("scenes") or []
    }
    still_max = float(cfg.picture("still_scene_max_fraction")) * 100.0
    subject_max = float(cfg.picture("subject_still_max_pct"))
    honoured, hold_problems = qa.hold_exemptions(
        timeline,
        max_scenes=int(cfg.picture("still_hold_max_scenes")),
        max_seconds=float(cfg.picture("still_hold_max_seconds")),
    )
    for problem in hold_problems:
        out(f"hold rejected: {problem}")

    rows: list[Row] = []
    for window in windows:
        scene_id = window["scene_id"]
        first, last = frame_range(window["start"], window["end"], fps, total_frames)
        clip = renderer(Path(timeline_path), Path(out_dir), scene_id, first, last)
        still_pct, subject_pct = measurer(
            clip, timeline, window, last - first + 1, fps, cfg
        )
        rows.append(
            Row(
                scene_id,
                templates.get(scene_id, "?"),
                still_pct,
                subject_pct,
                still_max,
                subject_max,
                honoured.get(scene_id),
            )
        )

    out(format_table(rows))
    failed = [row.scene_id for row in rows if not row.passed and not row.held]
    if failed:
        out(f"{len(failed)}/{len(rows)} scenes FAIL the gate: {', '.join(failed)}")
        return 1
    held = [row.scene_id for row in rows if row.held]
    if held:
        out(f"{len(held)}/{len(rows)} scenes HOLD by user approval: {', '.join(held)}")
        out(f"the other {len(rows) - len(held)} scenes PASS the gate")
        return 0
    out(f"all {len(rows)} scenes PASS the gate")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("timeline", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("scenes", nargs="*", metavar="sceneId")
    args = parser.parse_args(argv)
    return run(args.timeline, args.out_dir, args.scenes)


if __name__ == "__main__":
    sys.exit(main())
