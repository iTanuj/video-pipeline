"""QA: contact sheet, scene frames and the machine-checked final gate.

Ported from the v1 pipeline's stages/qa.py, re-targeted at the Remotion
timeline (portrait 1080x1920 or landscape 1920x1080, 30 fps) instead of the beat
storyboard. The frame size comes from the timeline itself. The
final gate re-measures the finished file with FFmpeg rather than trusting
anything an earlier stage claimed. Every check is
{"name", "passed", "value", "threshold"}.

Checks that are advisory rather than blocking (cue spacing) carry
`"severity": "warning"` and never fail the gate on their own.

Freeze triage: Remotion scenes may deliberately hold a still frame, so a
freeze inside a scene's held tail is expected and reported, not blocking.
Scene stillness catches the other half of that problem: a scene whose content
barely changes is dead air even though nothing is technically frozen.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from . import formats, paths
from .media import FFPROBE, FFMPEG, run_ffmpeg

# --- thresholds ------------------------------------------------------------
WIDTH, HEIGHT, FPS = formats.PORTRAIT.width, formats.PORTRAIT.height, 30
DURATION_TOLERANCE = 1.0
BLACK_MIN_DURATION = 0.5
BLACK_PIX_TH = 0.10
FREEZE_NOISE = 0.003
FREEZE_MIN_DURATION = 1.0
FREEZE_UNEXPLAINED_MAX = 2.5  # unexplained freezes longer than this block
HOLD_TAIL_FRACTION = 0.35
HOLD_TAIL_MAX = 3.0
CAPTION_MIN_COVERAGE = 0.90

# Loudness: -14 LUFS integrated is the platform's normalisation target, so
# matching it in the file means no surprise gain change on upload.
LUFS_TARGET = -14.0
LUFS_TOLERANCE = 1.0
TRUE_PEAK_MAX = -1.0

# Scene stillness: consecutive frames are compared as downscaled grey images;
# a mean absolute luma difference under this is "nothing moved". At 8-bit
# precision, 0.6/255 is about two thirds of one code value.
STILL_FRAME_DELTA = 0.6 / 255.0
STILL_SCENE_MAX = 0.40  # a scene more still than this is dead air
STILL_SAMPLE_W, STILL_SAMPLE_H = formats.PORTRAIT.still_sample

# Deliberate holds: a long-form film may freeze a couple of scenes on purpose
# (a cold kill, an end card). The user approves those scenes by hand and the
# storyboard records `qa.hold_reason`; the two stillness checks below then
# report the scene's numbers without counting it. Thresholds do not move: the
# exemption is narrow (landscape only, a few short scenes) and any other check
# still sees the frozen frames.
STILL_HOLD_MAX_SCENES = 5
STILL_HOLD_MAX_SECONDS = 8.5

# Subject stillness: the whole-frame metric above is fooled by a slow camera
# zoom or drift over a grainy background, which changes every pixel while the
# subject sits frozen. So the second metric estimates the global translation
# between frames (phase correlation on blurred, downscaled grey frames), undoes
# it, then measures the difference inside the middle 60% of the frame - or a
# per-scene `qa.subject_rect` box. Grain is blurred away first: one pixel of
# residual misalignment on raw noise would swamp the comparison.
SUBJECT_SAMPLE_W, SUBJECT_SAMPLE_H = formats.PORTRAIT.subject_sample
SUBJECT_CENTRE_FRACTION = 0.60
SUBJECT_STILL_DELTA = 0.006  # compensated mean abs diff below this = subject held
SUBJECT_STILL_MAX = 50.0  # percent of a scene the subject may stay still

# Cue spacing: a stretch of video with no SFX and no scene cut feels empty.
CUE_GAP_SECONDS = 5.0

# --- config ----------------------------------------------------------------
QA_CONFIG_NAME = "qa.yaml"

# What the stillness checks ignore by default: burned-in caption strips and
# callout pills move while the picture underneath does not. Rectangles are
# [x, y, w, h] as fractions of the frame; a config/qa.yaml entry replaces these.
MOTION_MASK_BANDS: dict[str, list[list[float]]] = {
    "landscape": [[0.0, 0.80, 1.0, 0.20]],
    "portrait": [[0.0, 0.70, 1.0, 0.30]],
}

# Flat defaults, used when `config/qa.yaml` is missing so the module still runs.
CONFIG_DEFAULTS: dict[str, dict[str, Any]] = {
    "video": {
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "duration_tolerance_seconds": DURATION_TOLERANCE,
    },
    "picture": {
        "black_min_duration_seconds": BLACK_MIN_DURATION,
        "freeze_min_duration_seconds": FREEZE_MIN_DURATION,
        "freeze_max_unexplained_seconds": FREEZE_UNEXPLAINED_MAX,
        "hold_tail_fraction": HOLD_TAIL_FRACTION,
        "hold_tail_max_seconds": HOLD_TAIL_MAX,
        "still_frame_delta": STILL_FRAME_DELTA,
        "still_scene_max_fraction": STILL_SCENE_MAX,
        "still_hold_max_scenes": STILL_HOLD_MAX_SCENES,
        "still_hold_max_seconds": STILL_HOLD_MAX_SECONDS,
        "subject_still_delta": SUBJECT_STILL_DELTA,
        "subject_still_max_pct": SUBJECT_STILL_MAX,
        "subject_centre_fraction": SUBJECT_CENTRE_FRACTION,
        "motion_mask_enabled": True,
        "motion_mask_bands": MOTION_MASK_BANDS,
    },
    "audio": {
        "loudness_lufs": LUFS_TARGET,
        "loudness_tolerance_lu": LUFS_TOLERANCE,
        "true_peak_dbtp": TRUE_PEAK_MAX,
    },
    "captions": {"min_coverage": CAPTION_MIN_COVERAGE},
    "cues": {"gap_seconds": CUE_GAP_SECONDS},
}


@dataclass(frozen=True)
class QAConfig:
    """Resolved QA thresholds: `config/qa.yaml` merged over the flat defaults."""

    sections: dict[str, dict[str, Any]] = field(
        default_factory=lambda: {
            name: dict(values) for name, values in CONFIG_DEFAULTS.items()
        }
    )

    def video(self, key: str) -> Any:
        return self._get("video", key)

    def picture(self, key: str) -> Any:
        return self._get("picture", key)

    def audio(self, key: str) -> Any:
        return self._get("audio", key)

    def captions(self, key: str) -> Any:
        return self._get("captions", key)

    def cues(self, key: str) -> Any:
        return self._get("cues", key)

    def _get(self, section: str, key: str) -> Any:
        values = self.sections.get(section) or {}
        if key in values:
            return values[key]
        return CONFIG_DEFAULTS[section][key]


def load_qa_config(path: Path | None = None) -> QAConfig:
    """Read `config/qa.yaml`, falling back to the flat defaults when absent.

    Unknown keys are ignored rather than rejected: a stale config must not stop
    a QA run, and the defaults above are the floor every check silently gets.
    """
    config_path = Path(path) if path is not None else paths.CONFIG_DIR / QA_CONFIG_NAME
    sections = {name: dict(values) for name, values in CONFIG_DEFAULTS.items()}
    if not config_path.exists():
        return QAConfig(sections=sections)

    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    for section, defaults in CONFIG_DEFAULTS.items():
        supplied = raw.get(section)
        if not isinstance(supplied, dict):
            continue
        for key in defaults:
            if key in supplied and supplied[key] is not None:
                sections[section][key] = supplied[key]
    return QAConfig(sections=sections)


# --- contact sheet (vertical grid; 6 columns, rows grow with the scene count) --
THUMB_W, THUMB_H = formats.PORTRAIT.thumb
COLS = formats.PORTRAIT.sheet_columns
GAP = 12
MARGIN = 24

BLACK_RE = re.compile(
    r"black_start:\s*(?P<start>[\d.]+)\s+black_end:\s*(?P<end>[\d.]+)\s+"
    r"black_duration:\s*(?P<duration>[\d.]+)"
)
FREEZE_START_RE = re.compile(r"freeze_start:\s*(?P<start>[\d.]+)")
FREEZE_END_RE = re.compile(r"freeze_end:\s*(?P<end>[\d.]+)")
FREEZE_DURATION_RE = re.compile(r"freeze_duration:\s*(?P<duration>[\d.]+)")
LUFS_RE = re.compile(r"I:\s*(?P<value>-?[\d.]+)\s+LUFS")
PEAK_RE = re.compile(r"Peak:\s*(?P<value>-?[\d.]+)\s+dBFS")


# --- pure interval maths ---------------------------------------------------
def merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Union of [start, end) intervals, sorted and with overlaps collapsed."""
    cleaned = sorted((max(0.0, float(s)), float(e)) for s, e in intervals if float(e) > float(s))
    merged: list[tuple[float, float]] = []
    for start, end in cleaned:
        if merged and start <= merged[-1][1] + 1e-9:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def overlap_seconds(
    intervals: list[tuple[float, float]], covered: list[tuple[float, float]]
) -> float:
    """Total length of `intervals` that falls inside `covered`."""
    if not intervals or not covered:
        return 0.0
    total = 0.0
    for start, end in intervals:
        for cover_start, cover_end in covered:
            low = max(start, cover_start)
            high = min(end, cover_end)
            if high > low:
                total += high - low
    return total


def caption_coverage(
    word_intervals: list[tuple[float, float]],
    dialogue_intervals: list[tuple[float, float]],
) -> float:
    """Fraction of spoken time covered by on-screen captions, in [0, 1]."""
    spoken = merge_intervals(word_intervals)
    if not spoken:
        return 1.0
    total = sum(end - start for start, end in spoken)
    if total <= 0:
        return 1.0
    covered = overlap_seconds(spoken, merge_intervals(dialogue_intervals))
    return max(0.0, min(1.0, covered / total))


def _normalised_words(text: str) -> list[str]:
    """Comparison form: lowercase alphanumerics only, so punctuation is free."""
    return ["".join(char for char in token.lower() if char.isalnum()) for token in str(text).split() if token.strip()]


def script_mismatches(timeline: dict, script: dict) -> list[str]:
    """Caption text vs script text, word for word, on a normalised basis.

    Punctuation and capitalisation are ignored: captions may drop a comma to
    fit a line, but they may never substitute, reorder or drop a word. Returns
    human-readable mismatches; empty means the two agree.
    """
    caption_text = " ".join(str(line.get("text") or "") for line in (timeline.get("captions") or []))
    script_text = " ".join(str(line.get("text") or "") for line in (script.get("lines") or []))
    heard = _normalised_words(caption_text)
    wanted = _normalised_words(script_text)

    if heard == wanted:
        return []
    if not wanted:
        return ["script has no lines to compare against"]

    mismatches: list[str] = []
    for index in range(min(len(heard), len(wanted))):
        if heard[index] != wanted[index]:
            mismatches.append(
                f"first difference at word {index + 1}: caption {heard[index]!r} "
                f"vs script {wanted[index]!r}"
            )
            break
    if len(heard) != len(wanted):
        missing = wanted[len(heard):] if len(wanted) > len(heard) else []
        extra = heard[len(wanted):] if len(heard) > len(wanted) else []
        if missing:
            mismatches.append(f"missing from captions: {' '.join(missing[:12])}")
        if extra:
            mismatches.append(f"extra in captions: {' '.join(extra[:12])}")
    return mismatches


# --- scene windows ---------------------------------------------------------
def _subject_rect(scene: dict) -> list[float] | None:
    """Per-scene subject box in the timeline's frame pixels, if it gives one."""
    qa_block = scene.get("qa")
    candidate = None
    if isinstance(qa_block, dict):
        candidate = qa_block.get("subject_rect")
    if candidate is None:
        candidate = scene.get("subject_rect")
    if not isinstance(candidate, (list, tuple)) or len(candidate) != 4:
        return None
    try:
        rect = [float(value) for value in candidate]
    except (TypeError, ValueError):
        return None
    if rect[2] <= 0 or rect[3] <= 0:
        return None
    return rect


def _hold_reason(scene: dict) -> str | None:
    """The user-approved reason this scene may stay still, if it gives one."""
    qa_block = scene.get("qa")
    candidate = qa_block.get("hold_reason") if isinstance(qa_block, dict) else None
    if not isinstance(candidate, str):
        return None
    reason = candidate.strip()
    return reason or None


def _mask_rects(scene: dict) -> list[list[float]]:
    """Per-scene boxes the stillness checks ignore, in timeline frame pixels.

    A callout pill is drawn on the film, not in the scene art: without this the
    pill's own slide-in counts as motion. Each rect is [x, y, w, h]; malformed
    entries are dropped rather than failing the whole scene.
    """
    qa_block = scene.get("qa")
    candidate = None
    if isinstance(qa_block, dict):
        candidate = qa_block.get("mask_rects")
    if candidate is None:
        candidate = scene.get("mask_rects")
    if not isinstance(candidate, (list, tuple)):
        return []
    rects: list[list[float]] = []
    for raw in candidate:
        if not isinstance(raw, (list, tuple)) or len(raw) != 4:
            continue
        try:
            rect = [float(value) for value in raw]
        except (TypeError, ValueError):
            continue
        if rect[2] > 0 and rect[3] > 0:
            rects.append(rect)
    return rects


def scene_windows(timeline: dict) -> list[dict]:
    """Absolute (id, start, end) windows from a Remotion timeline dict."""
    windows: list[dict] = []
    for index, scene in enumerate(timeline.get("scenes") or []):
        try:
            start = float(scene.get("start", 0.0))
            end = float(scene.get("end", 0.0))
        except (TypeError, ValueError):
            continue
        if end <= start:
            continue
        windows.append(
            {
                "scene_id": str(scene.get("id") or f"scene_{index}"),
                "start": start,
                "end": end,
                "duration": end - start,
                "subject_rect": _subject_rect(scene),
                "hold_reason": _hold_reason(scene),
                "mask_rects": _mask_rects(scene),
            }
        )
    return windows


def hold_tail(duration: float) -> float:
    """Length of a scene's deliberately held last-frame tail."""
    return min(HOLD_TAIL_MAX, max(0.0, HOLD_TAIL_FRACTION * duration))


def hold_exemptions(
    timeline: dict,
    windows: list[dict] | None = None,
    *,
    max_scenes: int = STILL_HOLD_MAX_SCENES,
    max_seconds: float = STILL_HOLD_MAX_SECONDS,
) -> tuple[dict[str, str], list[str]]:
    """Scenes whose deliberate stillness is excused, mapped to the reason.

    Returns `(honoured, problems)`. A hold is honoured only when the film is
    landscape, at most `max_scenes` scenes carry `qa.hold_reason`, and every
    held scene is no longer than `max_seconds`. When any of that fails nothing
    is excused and `problems` says why, so both stillness checks fail with a
    readable cause instead of silently relaxing.
    """
    rows = windows if windows is not None else scene_windows(timeline)
    held = [(row["scene_id"], row["duration"], row["hold_reason"]) for row in rows if row.get("hold_reason")]
    if not held:
        return {}, []

    problems: list[str] = []
    if formats.for_timeline(timeline).name != "landscape":
        problems.append("portrait timeline: holds are only honoured on a landscape film")
    if len(held) > max_scenes:
        problems.append(f"{len(held)} held scenes (max {max_scenes})")
    for scene_id, duration, _ in held:
        if duration > max_seconds:
            problems.append(
                f"{scene_id} held for {duration:.2f} s (max {max_seconds:.1f} s)"
            )
    if problems:
        return {}, problems
    return {scene_id: reason for scene_id, _, reason in held}, []


def _mark_holds(rows: list[dict], honoured: dict[str, str]) -> None:
    """Tag each held scene with the reason it is excused."""
    for row in rows:
        reason = honoured.get(row["scene_id"])
        if reason is not None:
            row["exempt"] = reason


def _judged(rows: list[dict]) -> list[dict]:
    """The rows that count towards pass/worst: every scene without an exemption."""
    return [row for row in rows if "exempt" not in row]


def _still_payload(
    worst: dict | None,
    value_key: str,
    worst_key: str,
    default: float,
    scenes: list[dict],
    problems: list[str],
) -> dict:
    """The check payload, keeping the keys `studio qa` already prints."""
    payload = {
        "worst": worst["scene_id"] if worst else None,
        worst_key: worst[value_key] if worst else default,
        "scenes": scenes,
    }
    if problems:
        payload["hold_problems"] = problems
    return payload


def _hold_note(problems: list[str]) -> str:
    """Suffix for the threshold text when a declared hold was not honoured."""
    if not problems:
        return ""
    return "; hold rejected: " + "; ".join(problems)


def _mask_payload(mask: MotionMask) -> dict:
    """What the stillness payload records about masking, so a reader can see it."""
    payload: dict[str, Any] = {"masked": bool(mask), "mask_bands": mask.bands}
    rects = sum(len(items) for items in mask.scene_rects.values())
    if rects:
        payload["mask_scene_rects"] = rects
    return payload


def _halved(size: int, factor: int = 2) -> int:
    """What `_box_reduce` leaves of one dimension: the subject sample's size."""
    return (size - size % factor) // factor


def freeze_is_ignorable(
    freeze_start: float,
    freeze_end: float,
    scenes: list[dict],
    epsilon: float = 0.05,
) -> tuple[bool, str]:
    """Should this freeze be excused? Returns (ignored, reason).

    A scene may hold its final frame for up to `hold_tail` of its duration;
    freezes that start inside that tail are expected (Remotion scenes often end
    on a still), anything else blocks.
    """
    for scene in scenes:
        start = float(scene.get("start", 0.0))
        end = float(scene.get("end", 0.0))
        if not (start - epsilon <= freeze_start < end):
            continue
        label = f"scene {scene.get('scene_id')}"
        tail_start = end - hold_tail(end - start)
        if freeze_start >= tail_start - epsilon and freeze_end <= end + epsilon:
            return True, f"{label} held tail ({tail_start:.2f}-{end:.2f}s)"
        return False, f"{label} mid-scene ({start:.2f}-{end:.2f}s)"
    return False, "outside every scene window"


def triage_freezes(
    freezes: list[dict], scenes: list[dict]
) -> tuple[list[dict], list[dict]]:
    """Split detected freezes into (blocking, ignored) with a reason on each."""
    blocking: list[dict] = []
    ignored: list[dict] = []
    for freeze in freezes:
        reason_ignored, reason = freeze_is_ignorable(
            float(freeze["start"]), float(freeze["end"]), scenes
        )
        item = dict(freeze, reason=reason)
        (ignored if reason_ignored else blocking).append(item)
    return blocking, ignored


# --- detectors -------------------------------------------------------------
def detect_black(path: Path) -> list[dict]:
    output = run_ffmpeg(
        [
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-vf",
            f"blackdetect=d={BLACK_MIN_DURATION}:pix_th={BLACK_PIX_TH}",
            "-an",
            "-f",
            "null",
            "-",
        ]
    )
    segments: list[dict] = []
    for match in BLACK_RE.finditer(output):
        segments.append(
            {
                "start": float(match.group("start")),
                "end": float(match.group("end")),
                "duration": float(match.group("duration")),
            }
        )
    return segments


def detect_freezes(path: Path) -> list[dict]:
    output = run_ffmpeg(
        [
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-vf",
            f"freezedetect=n={FREEZE_NOISE}:d={FREEZE_MIN_DURATION}",
            "-an",
            "-f",
            "null",
            "-",
        ]
    )
    segments: list[dict] = []
    current: dict | None = None
    for line in output.splitlines():
        start_match = FREEZE_START_RE.search(line)
        if start_match:
            current = {"start": float(start_match.group("start"))}
            continue
        if current is None:
            continue
        duration_match = FREEZE_DURATION_RE.search(line)
        if duration_match:
            current["duration"] = float(duration_match.group("duration"))
            continue
        end_match = FREEZE_END_RE.search(line)
        if end_match:
            current["end"] = float(end_match.group("end"))
            current.setdefault("duration", current["end"] - current["start"])
            segments.append(current)
            current = None
    return segments


def measure_loudness(path: Path) -> dict:
    output = run_ffmpeg(
        [
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ]
    )
    integrated = None
    true_peak = None
    for match in LUFS_RE.finditer(output):
        integrated = float(match.group("value"))
    for match in PEAK_RE.finditer(output):
        true_peak = float(match.group("value"))
    return {"integrated_lufs": integrated, "true_peak_dbtp": true_peak}


# --- motion mask -----------------------------------------------------------
def _clamp_rect(
    x: float, y: float, w: float, h: float, width: int, height: int
) -> tuple[int, int, int, int]:
    """(left, top, right, bottom) inside a `width`x`height` frame, at least 1 px."""
    left = max(0, min(width - 1, int(round(x))))
    top = max(0, min(height - 1, int(round(y))))
    right = max(left + 1, min(width, int(round(x + w))))
    bottom = max(top + 1, min(height, int(round(y + h))))
    return left, top, right, bottom


def motion_mask_bands(config: QAConfig | None, fmt: formats.Format) -> list[list[float]]:
    """The caption-band rectangles for `fmt`, as [x, y, w, h] frame fractions."""
    cfg = config if config is not None else load_qa_config()
    raw = cfg.picture("motion_mask_bands")
    bands = raw.get(fmt.name) if isinstance(raw, dict) else None
    found: list[list[float]] = []
    for band in bands or []:
        if isinstance(band, (list, tuple)) and len(band) == 4:
            found.append([float(value) for value in band])
    return found


@dataclass(frozen=True)
class MotionMask:
    """Pixels a stillness check ignores, built once for one sampled clip.

    `bands` are the format's caption strips in frame fractions; `scene_rects`
    are the per-scene `qa.mask_rects` (callout pills) already scaled from
    timeline frame pixels to this sample's pixels. An empty mask is falsey, so
    with masking off (or nothing to mask) the checks report exactly what they
    did before masks existed.
    """

    bands: list[list[float]] = field(default_factory=list)
    scene_rects: dict[str, list[tuple[int, int, int, int]]] = field(default_factory=dict)
    width: int = 0
    height: int = 0
    windows: list[dict] = field(default_factory=list)

    def __bool__(self) -> bool:
        return bool(self.bands or self.scene_rects)

    def rects_at(self, seconds: float) -> list[tuple[int, int, int, int]]:
        """Every masked box at `seconds`: the bands plus that scene's pills."""
        rects = [
            _clamp_rect(
                band[0] * self.width,
                band[1] * self.height,
                band[2] * self.width,
                band[3] * self.height,
                self.width,
                self.height,
            )
            for band in self.bands
        ]
        for window in self.windows:
            if window["start"] <= seconds < window["end"]:
                rects.extend(self.scene_rects.get(window["scene_id"], []))
                break
        return rects

    def boolean(self, seconds: float) -> np.ndarray | None:
        """A bool frame, True where pixels are ignored, or None if nothing is."""
        rects = self.rects_at(seconds)
        if not rects:
            return None
        mask = np.zeros((self.height, self.width), dtype=bool)
        for left, top, right, bottom in rects:
            mask[top:bottom, left:right] = True
        return mask if mask.any() else None


def _burns_in_captions(timeline: dict) -> bool:
    """Does this film draw caption text over the picture?

    The caption band is masked only when it holds burned-in captions. With
    `captionStyle: none` the words ship as a CC sidecar (or as callouts), so the
    band is scene art and must keep counting as motion. Callout pills are masked
    per scene either way.
    """
    if timeline.get("captionStyle") == "none":
        return False
    return any(
        isinstance(line, dict) and line.get("text")
        for line in timeline.get("captions") or []
    )


def build_motion_mask(
    timeline: dict,
    config: QAConfig | None = None,
    width: int = STILL_SAMPLE_W,
    height: int = STILL_SAMPLE_H,
) -> MotionMask:
    """The mask for a clip sampled at `width`x`height`; empty when disabled."""
    cfg = config if config is not None else load_qa_config()
    if not bool(cfg.picture("motion_mask_enabled")):
        return MotionMask(width=width, height=height)
    fmt = formats.for_timeline(timeline)
    windows = scene_windows(timeline)
    scale_x, scale_y = width / fmt.width, height / fmt.height
    scene_rects: dict[str, list[tuple[int, int, int, int]]] = {}
    for window in windows:
        rects = [
            _clamp_rect(
                x * scale_x, y * scale_y, w * scale_x, h * scale_y, width, height
            )
            for x, y, w, h in window.get("mask_rects") or []
        ]
        if rects:
            scene_rects[window["scene_id"]] = rects
    bands = motion_mask_bands(cfg, fmt) if _burns_in_captions(timeline) else []
    return MotionMask(
        bands=bands,
        scene_rects=scene_rects,
        width=width,
        height=height,
        windows=windows,
    )


def _constant_on_mask(frame: np.ndarray, mask: np.ndarray | None) -> np.ndarray:
    """The frame with masked pixels set to one value, so they cannot differ."""
    if mask is None:
        return frame
    return np.where(mask, 0.0, frame)


def pixel_diff(
    previous: np.ndarray, current: np.ndarray, mask: np.ndarray | None = None
) -> float:
    """Mean absolute luma difference of two frames, over unmasked pixels only.

    Masked pixels are set equal in both frames, so they add nothing to the sum,
    and they are dropped from the divisor, so a band covering much of a small
    sample cannot dilute the difference measured on the rest of the picture.
    """
    if mask is None:
        return float(np.abs(current - previous).mean()) / 255.0
    delta = np.abs(current.astype(np.float32) - previous.astype(np.float32))
    kept = int(delta.size - int(mask.sum()))
    if kept <= 0:
        return 0.0
    return float(delta[~mask].sum()) / kept / 255.0


def frame_diffs(
    video: Path,
    sample_w: int = STILL_SAMPLE_W,
    sample_h: int = STILL_SAMPLE_H,
    mask: MotionMask | None = None,
) -> tuple[np.ndarray, float]:
    """Mean absolute luma difference between each consecutive frame pair.

    Frames are decoded once through an ffmpeg rawvideo pipe, downscaled to
    `sample_w`x`sample_h` grey, and compared as they arrive: only one frame is
    held at a time, so a 60 s short costs a few megabytes rather than a few
    hundred. Returns (diffs normalised to 0-1, frame rate); `diffs[i]` is the
    difference between frame `i` and frame `i+1`. `mask` drops burned-in
    captions and callout pills from every pair.
    """
    info = probe_streams(Path(video))
    stream = _video_stream(info["streams"])
    fps = _fps_of(stream) if stream else None
    if not fps:
        raise RuntimeError(f"could not read the frame rate of {video}")

    frame_bytes = sample_w * sample_h
    proc = subprocess.Popen(
        [
            FFMPEG,
            "-v",
            "error",
            "-i",
            str(video),
            "-map",
            "0:v:0",
            "-vf",
            f"scale={sample_w}:{sample_h},format=gray",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdout is not None

    diffs: list[float] = []
    previous: np.ndarray | None = None
    index = 0
    try:
        while True:
            block = proc.stdout.read(frame_bytes)
            if len(block) < frame_bytes:
                break
            frame = np.frombuffer(block, dtype=np.uint8).astype(np.int16)
            if previous is not None:
                # Normalised to 0-1 so thresholds read like every other signal
                # threshold in this module (0.15 of full scale, not 38 code values).
                frame_mask = mask.boolean(index / fps) if mask else None
                if frame_mask is not None:
                    frame_mask = frame_mask.ravel()
                diffs.append(pixel_diff(previous, frame, frame_mask))
            previous = frame
            index += 1
    finally:
        proc.stdout.close()
        stderr = proc.stderr.read() if proc.stderr else b""
        if proc.stderr:
            proc.stderr.close()
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(
            f"ffmpeg stills decode failed:\n{stderr[-1500:].decode(errors='replace')}"
        )
    if previous is None:
        raise RuntimeError(f"no frames decoded from {video}")
    return np.asarray(diffs, dtype=np.float64), float(fps)


def scene_stillness(
    video: Path,
    timeline: dict,
    threshold: float = STILL_FRAME_DELTA,
    *,
    config: QAConfig | None = None,
) -> list[dict]:
    """Fraction of each scene during which nothing on screen changes.

    A frame pair is "still" when the mean absolute difference of its two
    downscaled grey frames, normalised to 0-1, is below `threshold`. The result
    is per scene: {"scene_id", "start", "end", "still_fraction",
    "frame_pairs"}. A scene with fewer than two sampled frames reports 0.0, so
    a one-frame sliver can never fail the gate.

    This is the check `freezedetect` cannot make: a slow drift or a looping
    animation technically moves every pixel, yet reads as a static image.
    Caption bands and callout pills are masked out (see `build_motion_mask`).
    """
    fmt = formats.for_timeline(timeline)
    mask = build_motion_mask(timeline, config, *fmt.still_sample)
    diffs, fps = frame_diffs(video, *fmt.still_sample, mask=mask)

    scenes: list[dict] = []
    for window in scene_windows(timeline):
        first = max(0, int(math.floor(window["start"] * fps)))
        last = min(len(diffs) + 1, int(math.ceil(window["end"] * fps)))
        # Pairs whose *earlier* frame sits inside the window.
        pairs = diffs[first : max(first, last - 1)]
        fraction = float((pairs < threshold).mean()) if pairs.size else 0.0
        scenes.append(
            {
                "scene_id": window["scene_id"],
                "start": round(window["start"], 3),
                "end": round(window["end"], 3),
                "still_fraction": round(fraction, 4),
                "frame_pairs": int(pairs.size),
            }
        )
    return scenes


def _box_reduce(frame: np.ndarray, factor: int = 2) -> np.ndarray:
    """2x2 (or nxn) box average: cheap low-pass that kills grain, keeps shapes."""
    height, width = frame.shape
    height -= height % factor
    width -= width % factor
    if height <= 0 or width <= 0:
        return frame.astype(np.float32)
    trimmed = frame[:height, :width].astype(np.float32)
    return trimmed.reshape(height // factor, factor, width // factor, factor).mean(axis=(1, 3))


def _parabolic_peak(values: np.ndarray, index: int) -> float:
    """Sub-sample offset of a correlation peak from its two neighbours."""
    left = float(values[(index - 1) % values.size])
    centre = float(values[index])
    right = float(values[(index + 1) % values.size])
    denominator = left - 2.0 * centre + right
    if abs(denominator) < 1e-12:
        return 0.0
    return float(np.clip(0.5 * (left - right) / denominator, -0.5, 0.5))


def estimate_translation(previous: np.ndarray, current: np.ndarray) -> tuple[float, float]:
    """Sub-pixel global (dy, dx) between two frames, by phase correlation.

    Pure numpy FFT: window both frames against their mean, cross-power the
    spectra, and read the inverse transform's peak plus a parabolic fit of its
    neighbours. Sub-pixel matters: a slow drift moves the picture by a fraction
    of a sample per frame, and rounding that to a whole pixel leaves a residual
    that looks exactly like subject motion.
    """
    shape = previous.shape
    window = np.outer(np.hanning(shape[0]), np.hanning(shape[1])).astype(np.float32)
    left = (previous - previous.mean()) * window
    right = (current - current.mean()) * window
    cross = np.fft.rfft2(left) * np.conj(np.fft.rfft2(right))
    magnitude = np.abs(cross)
    cross = cross / np.maximum(magnitude, 1e-9)
    correlation = np.fft.irfft2(cross, s=shape)
    peak_y, peak_x = np.unravel_index(int(np.argmax(correlation)), shape)
    dy = float(peak_y) - shape[0] if peak_y > shape[0] // 2 else float(peak_y)
    dx = float(peak_x) - shape[1] if peak_x > shape[1] // 2 else float(peak_x)
    dy += _parabolic_peak(correlation[:, int(peak_x)], int(peak_y))
    dx += _parabolic_peak(correlation[int(peak_y), :], int(peak_x))
    return dy, dx


def shift_frame(frame: np.ndarray, dy: float, dx: float) -> np.ndarray:
    """Translate a frame by a fractional (dy, dx) with an FFT phase ramp."""
    if abs(dy) < 1e-6 and abs(dx) < 1e-6:
        return frame.astype(np.float32)
    height, width = frame.shape
    rows = np.fft.fftfreq(height)[:, None]
    columns = np.fft.fftfreq(width)[None, :]
    ramp = np.exp(-2j * np.pi * (rows * dy + columns * dx))
    return np.fft.ifft2(np.fft.fft2(frame.astype(np.float32)) * ramp).real


def subject_bounds(
    rect: list[float] | None,
    width: int,
    height: int,
    centre_fraction: float = SUBJECT_CENTRE_FRACTION,
    *,
    frame_width: int = WIDTH,
    frame_height: int = HEIGHT,
) -> tuple[int, int, int, int]:
    """(left, top, right, bottom) of the region that must contain the subject.

    `rect` is in timeline frame pixels, so it is scaled by the sampled frame's
    size over the timeline's size (`frame_width` x `frame_height`).
    """
    if rect is not None:
        x, y, w, h = rect
        if w <= 0 or h <= 0:
            rect = None
    if rect is not None:
        x, y, w, h = rect
        scale_x, scale_y = width / frame_width, height / frame_height
        left = max(0, min(width - 1, int(round(x * scale_x))))
        top = max(0, min(height - 1, int(round(y * scale_y))))
        right = max(left + 1, min(width, int(round((x + w) * scale_x))))
        bottom = max(top + 1, min(height, int(round((y + h) * scale_y))))
        return left, top, right, bottom
    margin = max(0.0, min(0.49, (1.0 - centre_fraction) / 2.0))
    left = int(round(width * margin))
    top = int(round(height * margin))
    return left, top, max(left + 1, width - left), max(top + 1, height - top)


def compensated_diff(
    previous: np.ndarray,
    current: np.ndarray,
    bounds: tuple[int, int, int, int],
    *,
    mask: np.ndarray | None = None,
) -> float:
    """Mean abs diff inside `bounds` after undoing the global camera motion.

    The shift's sign is decided on the *whole* frame (phase correlation is
    ambiguous about direction), then applied unchanged to the subject region.
    Choosing per region would let the wrong direction win inside the box and
    read as stillness. `mask` pixels are held constant in both frames before
    the translation is estimated, and dropped from the average, so a caption
    strip or callout pill cannot supply the motion the gate is looking for.
    """
    masked_previous = _constant_on_mask(previous, mask)
    masked_current = _constant_on_mask(current, mask)
    dy, dx = estimate_translation(masked_previous, masked_current)
    best: tuple[float, np.ndarray] | None = None
    for sign in (1.0, -1.0):
        aligned = shift_frame(masked_previous, dy * sign, dx * sign)
        residual = float(np.abs(aligned - masked_current).mean())
        if best is None or residual < best[0]:
            best = (residual, aligned)
    aligned = best[1] if best is not None else masked_previous.astype(np.float32)
    left, top, right, bottom = bounds
    delta = np.abs(
        aligned[top:bottom, left:right] - masked_current[top:bottom, left:right]
    )
    if mask is None:
        return float(delta.mean()) / 255.0
    region = mask[top:bottom, left:right]
    kept = int(delta.size - int(region.sum()))
    if kept <= 0:
        return 0.0
    return float(delta[~region].sum()) / kept / 255.0


def _scene_rect_at(windows: list[dict], seconds: float) -> list[float] | None:
    for window in windows:
        if window["start"] <= seconds < window["end"]:
            return window.get("subject_rect")
    return windows[-1].get("subject_rect") if windows else None


def subject_diffs(
    video: Path,
    timeline: dict,
    *,
    centre_fraction: float = SUBJECT_CENTRE_FRACTION,
    sample_w: int | None = None,
    sample_h: int | None = None,
    config: QAConfig | None = None,
) -> tuple[np.ndarray, float]:
    """Per frame pair, the subject-region difference with camera motion undone.

    Streamed like `frame_diffs`: one reduced frame is held at a time. Each pair
    is (a) phase-correlated to find the global translation, (b) rolled back by
    it, then (c) compared only inside the middle `centre_fraction` of the frame,
    or inside that scene's `qa.subject_rect`. Background drift therefore stops
    counting as motion, while a frozen subject inside a moving shot still reads
    as still. Caption bands and callout pills are masked out. The sample
    defaults to the timeline's format size.
    """
    video = Path(video)
    fmt = formats.for_timeline(timeline)
    sample_w = fmt.subject_sample[0] if sample_w is None else sample_w
    sample_h = fmt.subject_sample[1] if sample_h is None else sample_h
    info = probe_streams(video)
    stream = _video_stream(info["streams"])
    fps = _fps_of(stream) if stream else None
    if not fps:
        raise RuntimeError(f"could not read the frame rate of {video}")
    windows = scene_windows(timeline)

    frame_bytes = sample_w * sample_h
    proc = subprocess.Popen(
        [
            FFMPEG,
            "-v",
            "error",
            "-i",
            str(video),
            "-map",
            "0:v:0",
            "-vf",
            f"scale={sample_w}:{sample_h},format=gray",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdout is not None

    diffs: list[float] = []
    previous: np.ndarray | None = None
    mask: MotionMask | None = None
    index = 0
    try:
        while True:
            block = proc.stdout.read(frame_bytes)
            if len(block) < frame_bytes:
                break
            frame = _box_reduce(
                np.frombuffer(block, dtype=np.uint8).reshape(sample_h, sample_w)
            )
            if mask is None:
                mask = build_motion_mask(timeline, config, *frame.shape[::-1])
            if previous is not None:
                height, width = frame.shape
                bounds = subject_bounds(
                    _scene_rect_at(windows, index / fps),
                    width,
                    height,
                    centre_fraction,
                    frame_width=fmt.width,
                    frame_height=fmt.height,
                )
                frame_mask = mask.boolean(index / fps) if mask else None
                diffs.append(
                    compensated_diff(previous, frame, bounds, mask=frame_mask)
                )
            previous = frame
            index += 1
    finally:
        proc.stdout.close()
        stderr = proc.stderr.read() if proc.stderr else b""
        if proc.stderr:
            proc.stderr.close()
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(
            f"ffmpeg subject decode failed:\n{stderr[-1500:].decode(errors='replace')}"
        )
    if previous is None:
        raise RuntimeError(f"no frames decoded from {video}")
    return np.asarray(diffs, dtype=np.float64), float(fps)


def scene_subject_stillness(
    video: Path,
    timeline: dict,
    *,
    threshold: float = SUBJECT_STILL_DELTA,
    centre_fraction: float = SUBJECT_CENTRE_FRACTION,
    config: QAConfig | None = None,
) -> list[dict]:
    """Percent of each scene during which the *subject* does not move.

    The whole-frame `scene_stillness` above is fooled by a slow zoom or drift of
    a grainy background: every pixel changes, so a frozen subject passes. This
    metric removes the global translation first, so only the subject's own
    motion is measured. Commas matter: `subject_still_pct` is 0-100, unlike
    `still_fraction`, because the review reports it as a percentage.
    """
    diffs, fps = subject_diffs(
        video, timeline, centre_fraction=centre_fraction, config=config
    )

    scenes: list[dict] = []
    for window in scene_windows(timeline):
        first = max(0, int(math.floor(window["start"] * fps)))
        last = min(len(diffs) + 1, int(math.ceil(window["end"] * fps)))
        pairs = diffs[first : max(first, last - 1)]
        still = float((pairs < threshold).mean()) if pairs.size else 0.0
        scenes.append(
            {
                "scene_id": window["scene_id"],
                "start": round(window["start"], 3),
                "end": round(window["end"], 3),
                "subject_still_pct": round(still * 100.0, 2),
                "frame_pairs": int(pairs.size),
                "region": "subject_rect" if window.get("subject_rect") else "centre",
            }
        )
    return scenes


def cue_gaps(timeline: dict, window: float = CUE_GAP_SECONDS) -> list[dict]:
    """Windows of `window` seconds or longer with no SFX cue and no scene cut.

    Silence is not the problem: a 6 s stretch with nothing but a held shot and
    no sound design reads as a lull. Every timeline cue time and every scene
    boundary counts as an event; the gaps between consecutive events longer
    than `window` are reported as {"start", "end", "duration"}.
    """
    events: list[float] = []
    for cue in timeline.get("sfx") or []:
        try:
            events.append(float(cue.get("at", 0.0)))
        except (TypeError, ValueError):
            continue
    for scene in timeline.get("scenes") or []:
        try:
            events.append(float(scene.get("start", 0.0)))
        except (TypeError, ValueError):
            continue

    duration = float(timeline.get("durationSeconds") or 0.0)
    if duration <= 0:
        return []

    edges = sorted({round(value, 6) for value in events if 0.0 <= value <= duration})
    if not edges or edges[0] > 0.0:
        edges.insert(0, 0.0)
    if edges[-1] < duration:
        edges.append(duration)

    gaps: list[dict] = []
    for start, end in zip(edges, edges[1:]):
        if end - start >= window - 1e-9:
            gaps.append(
                {
                    "start": round(start, 3),
                    "end": round(end, 3),
                    "duration": round(end - start, 3),
                }
            )
    return gaps


def probe_streams(path: Path) -> dict:
    proc = subprocess.run(
        [
            FFPROBE,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_streams",
            "-show_format",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        return {"streams": [], "duration": None}
    data = json.loads(proc.stdout or "{}")
    try:
        duration = float((data.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        duration = None
    return {"streams": data.get("streams") or [], "duration": duration}


# --- checks ----------------------------------------------------------------
def check(name: str, passed: bool, value, threshold, *, severity: str = "error") -> dict:
    """One gate result. `severity="warning"` reports without blocking the gate.

    The `severity` key is only present on advisory checks, so blocking checks
    keep the plain `{"name","passed","value","threshold"}` shape.
    """
    item = {"name": name, "passed": bool(passed), "value": value, "threshold": threshold}
    if severity != "error":
        item["severity"] = severity
    return item


def freeze_payload(segments: list[dict]) -> list[dict]:
    """Rounded, JSON-safe view of freeze segments (value may carry a reason)."""
    return [
        {
            "start": round(float(segment["start"]), 3),
            "end": round(float(segment["end"]), 3),
            "reason": segment.get("reason", ""),
        }
        for segment in segments
    ]


def _video_stream(streams: list[dict]) -> dict | None:
    return next((s for s in streams if s.get("codec_type") == "video"), None)


def _audio_stream(streams: list[dict]) -> dict | None:
    return next((s for s in streams if s.get("codec_type") == "audio"), None)


def _fps_of(video: dict) -> float | None:
    rate = str(video.get("r_frame_rate") or "")
    match = re.fullmatch(r"(\d+)/(\d+)", rate)
    if match:
        denominator = int(match.group(2))
        return int(match.group(1)) / denominator if denominator else None
    try:
        return float(rate)
    except ValueError:
        return None


# --- scene frames ----------------------------------------------------------
def scene_frames(video: Path, timeline: dict, out_dir: Path | None = None) -> list[Path]:
    """Extract the midpoint frame of every timeline scene to qa/frames/<id>.png."""
    video = Path(video)
    frames_dir = Path(out_dir) if out_dir else video.parent / "qa" / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    paths: list[Path] = []
    for window in scene_windows(timeline):
        midpoint = (window["start"] + window["end"]) / 2.0
        target = frames_dir / f"{window['scene_id']}.png"
        proc = subprocess.run(
            [
                FFMPEG,
                "-y",
                "-v",
                "error",
                "-ss",
                f"{midpoint:.3f}",
                "-i",
                str(video),
                "-frames:v",
                "1",
                str(target),
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and target.exists() and target.stat().st_size > 0:
            paths.append(target)
    return paths


def sheet_layout(count: int, columns: int = COLS) -> tuple[int, int]:
    """Grid shape for `count` thumbs: (columns, rows), every thumb included.

    Columns are fixed at `columns` and rows grow with the scene count, so a
    19-scene video becomes 6x4 instead of being silently truncated to 12.
    """
    if count < 0:
        raise ValueError("count must not be negative")
    if columns < 1:
        raise ValueError("columns must be at least 1")
    if count == 0:
        return columns, 0
    return min(columns, count), math.ceil(count / min(columns, count))


def contact_sheet(video: Path, timeline: dict, out_path: Path | None = None) -> Path:
    """Tile scene midpoint frames into a grid of thumbs sized by the format.

    Portrait uses 270x480 thumbs in 6 columns, landscape 480x270 in 4 columns.
    Rows grow with the scene count (`sheet_layout`), so no scene is dropped.
    Timestamp labels are burned into each thumb so a reviewer can map a frame
    back to its position without opening the video.
    """
    video = Path(video)
    fmt = formats.for_timeline(timeline)
    thumb_w, thumb_h = fmt.thumb
    columns = fmt.sheet_columns
    frames = scene_frames(video, timeline)
    if not frames:
        raise FileNotFoundError(f"no scene frames could be extracted from {video}")

    target = Path(out_path) if out_path else video.parent / "qa" / "contact_sheet.png"
    target.parent.mkdir(parents=True, exist_ok=True)

    by_id = {path.stem: path for path in frames}
    windows = [w for w in scene_windows(timeline) if w["scene_id"] in by_id]
    if not windows:
        raise FileNotFoundError("no timeline scenes matched the extracted frames")

    work = target.parent / ".contact_tmp"
    work.mkdir(parents=True, exist_ok=True)
    pattern = "cell_%03d.png"

    for index, window in enumerate(windows, start=1):
        label = f"{window['start']:.1f}-{window['end']:.1f}s"
        drawtext = (
            f"drawtext=text='{label}':fontcolor=white:fontsize=28:"
            "x=10:y=10:box=1:boxcolor=black@0.6:boxborderw=8"
        )
        proc = subprocess.run(
            [
                FFMPEG,
                "-y",
                "-v",
                "error",
                "-i",
                str(by_id[window["scene_id"]]),
                "-vf",
                f"scale={thumb_w}:{thumb_h}:force_original_aspect_ratio=decrease,"
                f"pad={thumb_w}:{thumb_h}:(ow-iw)/2:(oh-ih)/2:color=0x0B0E14,"
                f"{drawtext}",
                str(work / (pattern % index)),
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg thumbnail failed:\n{proc.stderr[-1500:]}")

    columns, rows = sheet_layout(len(windows), columns)
    proc = subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-framerate",
            "1",
            "-i",
            str(work / pattern),
            "-vf",
            f"tile={columns}x{rows}:margin={MARGIN}:padding={GAP}:color=0x0B0E14",
            "-frames:v",
            "1",
            str(target),
        ],
        capture_output=True,
        text=True,
    )
    for leftover in work.glob("*.png"):
        leftover.unlink(missing_ok=True)
    try:
        work.rmdir()
    except OSError:
        pass
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg contact sheet failed:\n{proc.stderr[-1500:]}")
    return target


# --- final gate ------------------------------------------------------------
def frame_size(timeline: dict, config: QAConfig | None = None) -> tuple[int, int]:
    """Expected render size: the timeline's own frame size, else config/qa.yaml."""
    cfg = config if config is not None else load_qa_config()
    return (
        int(timeline.get("width") or cfg.video("width")),
        int(timeline.get("height") or cfg.video("height")),
    )


def _production_dir(video: Path) -> Path:
    """The production folder a rendered video belongs to.

    `renders/final.mp4` lives one level below the production folder, which is
    the folder that carries `10_package/` and `07_timeline.json`.
    """
    for parent in (video.parent, *video.parent.parents):
        if (parent / "10_package").is_dir() or (parent / "07_timeline.json").exists():
            return parent
    return video.parent.parent


def cc_captions_path(video: Path) -> Path:
    """Where the CC sidecar lives: `<production>/10_package/captions.srt`."""
    return _production_dir(Path(video)) / "10_package" / "captions.srt"


def final_gate(
    video: Path,
    timeline: dict,
    script: dict | None = None,
    *,
    config: QAConfig | None = None,
) -> dict:
    """Run every final check on the rendered video against the timeline.

    `script` is optional; when given, the caption text is also compared against
    it word for word. Thresholds come from `config/qa.yaml` via `QAConfig`,
    falling back to the module constants. Checks with `severity="warning"`
    (cue spacing) are reported but never fail the gate.
    """
    video = Path(video)
    if not video.exists():
        raise FileNotFoundError(f"missing final video: {video}")

    cfg = config if config is not None else load_qa_config()
    # The timeline is the source of truth for the frame size; config is the
    # fallback for a timeline that predates width/height.
    width, height = frame_size(timeline, cfg)
    fps_target = cfg.video("fps")
    duration_tolerance = float(cfg.video("duration_tolerance_seconds"))
    black_min = float(cfg.picture("black_min_duration_seconds"))
    freeze_max = float(cfg.picture("freeze_max_unexplained_seconds"))
    hold_max = float(cfg.picture("hold_tail_max_seconds"))
    still_delta = float(cfg.picture("still_frame_delta"))
    still_max = float(cfg.picture("still_scene_max_fraction"))
    subject_delta = float(cfg.picture("subject_still_delta"))
    subject_max = float(cfg.picture("subject_still_max_pct"))
    subject_centre = float(cfg.picture("subject_centre_fraction"))
    lufs_target = float(cfg.audio("loudness_lufs"))
    lufs_tolerance = float(cfg.audio("loudness_tolerance_lu"))
    peak_max = float(cfg.audio("true_peak_dbtp"))
    min_coverage = float(cfg.captions("min_coverage"))
    cue_window = float(cfg.cues("gap_seconds"))
    hold_max_scenes = int(cfg.picture("still_hold_max_scenes"))
    hold_max_seconds = float(cfg.picture("still_hold_max_seconds"))
    honoured, hold_problems = hold_exemptions(
        timeline, max_scenes=hold_max_scenes, max_seconds=hold_max_seconds
    )

    checks: list[dict] = []
    info = probe_streams(video)
    duration = info["duration"]

    expected = float(timeline.get("durationSeconds") or 0.0)
    checks.append(
        check(
            "duration",
            duration is not None
            and expected > 0
            and abs(duration - expected) <= duration_tolerance,
            round(duration, 3) if duration is not None else None,
            f"within {duration_tolerance:.1f}s of timeline ({expected:.1f}s)",
        )
    )

    stream = _video_stream(info["streams"])
    resolution_ok = bool(stream) and (stream.get("width"), stream.get("height")) == (
        width,
        height,
    )
    checks.append(
        check(
            "resolution",
            resolution_ok,
            f"{stream.get('width')}x{stream.get('height')}" if stream else None,
            f"{width}x{height}",
        )
    )

    fps = _fps_of(stream) if stream else None
    checks.append(
        check(
            "fps",
            fps is not None and abs(fps - fps_target) < 0.01,
            fps,
            fps_target,
        )
    )

    audio = _audio_stream(info["streams"])
    checks.append(
        check("audio_present", audio is not None, bool(audio), "at least one audio stream")
    )

    black = detect_black(video)
    worst_black = max((segment["duration"] for segment in black), default=0.0)
    checks.append(
        check(
            "blackdetect",
            worst_black <= black_min,
            [  # keep the full list for the report
                {key: round(value, 3) for key, value in segment.items()}
                for segment in black
            ],
            f"no black segment > {black_min}s at pix_th={BLACK_PIX_TH}",
        )
    )

    freezes = detect_freezes(video)
    blocking, ignored = triage_freezes(freezes, scene_windows(timeline))
    worst_unexplained = max(
        (
            float(segment["end"]) - float(segment["start"])
            for segment in blocking
        ),
        default=0.0,
    )
    checks.append(
        check(
            "freezedetect",
            worst_unexplained <= freeze_max,
            {
                "blocking": freeze_payload(blocking),
                "ignored": freeze_payload(ignored),
            },
            f"no unexplained freeze > {freeze_max}s "
            f"(holds up to {hold_max:.0f}s of scene tail excused)",
        )
    )

    loudness = measure_loudness(video)
    integrated = loudness["integrated_lufs"]
    peak = loudness["true_peak_dbtp"]
    checks.append(
        check(
            "loudness_integrated",
            integrated is not None
            and lufs_target - lufs_tolerance <= integrated <= lufs_target + lufs_tolerance,
            integrated,
            f"{lufs_target - lufs_tolerance:.0f} to {lufs_target + lufs_tolerance:.0f} LUFS",
        )
    )
    checks.append(
        check(
            "true_peak",
            peak is not None and peak <= peak_max,
            peak,
            f"<= {peak_max:.1f} dBTP",
        )
    )

    captions = timeline.get("captions") or []
    word_intervals = [
        (float(word["s"]), float(word["e"]))
        for line in captions
        for word in (line.get("words") or [])
        if float(word.get("e", 0.0)) > float(word.get("s", 0.0))
    ]
    dialogue_intervals = [
        (float(line.get("start", 0.0)), float(line.get("end", 0.0)))
        for line in captions
        if float(line.get("end", 0.0)) > float(line.get("start", 0.0))
    ]
    coverage = caption_coverage(word_intervals, dialogue_intervals)
    if timeline.get("captionStyle") == "none":
        # Callouts are keywords, not captions: the spoken words go out as a CC
        # sidecar instead, so coverage is satisfied by that file existing.
        cc = cc_captions_path(video)
        delivered = "captions delivered as CC: 10_package/captions.srt"
        checks.append(
            check(
                "caption_coverage",
                cc.exists(),
                delivered if cc.exists() else "captionStyle none needs 10_package/captions.srt",
                "captionStyle none delivers captions as CC: 10_package/captions.srt",
            )
        )
    else:
        checks.append(
            check(
                "caption_coverage",
                coverage >= min_coverage,
                round(coverage, 4),
                f">= {min_coverage:.2f} of spoken time, from "
                f"{len(word_intervals)} words / {len(dialogue_intervals)} caption lines",
            )
        )

    stillness = scene_stillness(video, timeline, threshold=still_delta, config=cfg)
    _mark_holds(stillness, honoured)
    judged = _judged(stillness)
    stillest = max(judged, key=lambda scene: scene["still_fraction"], default=None)
    fmt = formats.for_timeline(timeline)
    still_payload = _still_payload(
        stillest,
        "still_fraction",
        "worst_fraction",
        0.0,
        stillness,
        hold_problems,
    )
    still_payload.update(
        _mask_payload(build_motion_mask(timeline, cfg, *fmt.still_sample))
    )
    checks.append(
        check(
            "stillness",
            not hold_problems
            and (stillest is None or stillest["still_fraction"] <= still_max),
            still_payload,
            f"no scene more than {still_max:.0%} still "
            f"(frame delta < {still_delta:.4f}){_hold_note(hold_problems)}",
        )
    )

    scene_subject = scene_subject_stillness(
        video,
        timeline,
        threshold=subject_delta,
        centre_fraction=subject_centre,
        config=cfg,
    )
    _mark_holds(scene_subject, honoured)
    judged_subject = _judged(scene_subject)
    stillest_subject = max(
        judged_subject, key=lambda scene: scene["subject_still_pct"], default=None
    )
    subject_payload = _still_payload(
        stillest_subject,
        "subject_still_pct",
        "worst_pct",
        0.0,
        scene_subject,
        hold_problems,
    )
    subject_payload.update(
        _mask_payload(
            build_motion_mask(
                timeline,
                cfg,
                _halved(fmt.subject_sample[0]),
                _halved(fmt.subject_sample[1]),
            )
        )
    )
    checks.append(
        check(
            "subject_stillness",
            not hold_problems
            and (
                stillest_subject is None
                or stillest_subject["subject_still_pct"] <= subject_max
            ),
            subject_payload,
            f"no scene with the subject still for more than {subject_max:.0f}% of it "
            f"(camera motion compensated, diff < {subject_delta:.3f})"
            f"{_hold_note(hold_problems)}",
        )
    )

    gaps = cue_gaps(timeline, window=cue_window)
    checks.append(
        check(
            "cue_gaps",
            not gaps,
            gaps,
            f"no window >= {cue_window:.1f}s without an SFX cue or scene cut",
            severity="warning",
        )
    )

    if script is not None:
        mismatches = script_mismatches(timeline, script)
        checks.append(
            check(
                "caption_text_matches_script",
                not mismatches,
                mismatches or "captions match the script word for word",
                "caption text equals the script after normalisation",
            )
        )

    report = {
        "video": str(video),
        "passed": all(
            item["passed"] for item in checks if item.get("severity") != "warning"
        ),
        "checks": checks,
        "failed": [
            item["name"]
            for item in checks
            if not item["passed"] and item.get("severity") != "warning"
        ],
        "warnings": [
            item["name"]
            for item in checks
            if not item["passed"] and item.get("severity") == "warning"
        ],
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    return report


def run_qa(
    slug: str,
    video: Path | str | None = None,
    *,
    config: QAConfig | None = None,
) -> dict:
    """Run the final gate on one production and write its QA artefacts.

    Reads `productions/<slug>/07_timeline.json` (and `03_script.json` when it
    exists, so captions are checked against the words actually scripted).
    Writes `qa/final_qa_report.json` plus `qa/contact_sheet.png` and returns
    the report. `video` defaults to the production's `renders/final.mp4`.
    """
    out_dir = paths.PRODUCTIONS_DIR / slug
    timeline_path = out_dir / "07_timeline.json"
    if not timeline_path.exists():
        raise FileNotFoundError(f"missing timeline: {timeline_path}")
    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))

    script_path = out_dir / "03_script.json"
    script = (
        json.loads(script_path.read_text(encoding="utf-8"))
        if script_path.exists()
        else None
    )

    target = Path(video) if video is not None else out_dir / "renders" / "final.mp4"

    qa_dir = out_dir / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)

    report = final_gate(target, timeline, script, config=config)
    report["slug"] = slug
    (qa_dir / "final_qa_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    contact_sheet(target, timeline, qa_dir / "contact_sheet.png")
    return report
