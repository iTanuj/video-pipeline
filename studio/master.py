"""Two-pass loudness mastering for the finished short.

Remotion sums music, voice and SFX with no idea what the platform will do to
them on upload, so the render lands wherever the mix happens to land. This
stage normalises the file to the platform target (-14 LUFS integrated, true
peak at or below -1 dBTP) using FFmpeg's `loudnorm` filter in its two-pass
form: pass one measures, pass two applies those exact measured values with
`linear=true`, so dynamics are scaled rather than squashed. The video stream is
copied, never re-encoded.

Why two passes: single-pass `loudnorm` is dynamic, which pumps on speech. Two
passes with `linear=true` applies one static gain, which is inaudible.

Why a limiter on both sides: `linear=true` applies one gain to the whole file,
so a single transient decides where the peak lands. On the pilot's mix that put
the true peak at -0.5 dBTP while the loudness was still on target. A limiter
set to -1.5 dBFS catches the transient *before* the gain is applied, and a
second one after it catches the intersample overshoot AAC encoding adds. The
limiter only touches samples that would otherwise clip: for a normal mix the
chain is a gain and two no-ops.

The result is then measured again, and if the true peak is still too high the
target loudness is dropped 0.5 LU and the pass is repeated (at most three
times). Quiet is recoverable on upload; a clipped peak is not.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

from .media import run_ffmpeg

TARGET_LUFS = -14.0
TRUE_PEAK = -1.0
# Loudness range target: 11 LU is the usual streaming default and keeps the
# measurement stable on a 60 s short.
TARGET_LRA = 11.0

# The limiter ceiling sits half a decibel under the true-peak gate: `alimiter`
# works on sample peaks, the gate on intersample peaks, and AAC adds a little
# of its own on top.
LIMITER_CEILING_DB = -1.5
LIMITER_ATTACK_MS = 5
LIMITER_RELEASE_MS = 50
# Each retry trades 0.5 LU of loudness for headroom.
TP_RETRY_STEP_LU = 0.5
MAX_ATTEMPTS = 3

_LOUDNORM_JSON = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)
_EBUR128_I = re.compile(r"I:\s*(?P<value>-?[\d.]+)\s+LUFS")
_EBUR128_PEAK = re.compile(r"Peak:\s*(?P<value>-?[\d.]+)\s+dBFS")


@dataclass(frozen=True)
class MasterReport:
    """What the master pass actually produced, for the log and the CLI."""

    path: Path
    target_lufs: float
    integrated_lufs: float | None
    true_peak_dbtp: float | None
    attempts: int

    def as_dict(self) -> dict:
        return {
            "path": str(self.path),
            "target_lufs": round(self.target_lufs, 2),
            "integrated_lufs": self.integrated_lufs,
            "true_peak_dbtp": self.true_peak_dbtp,
            "attempts": self.attempts,
        }


def _limiter(ceiling_db: float = LIMITER_CEILING_DB) -> str:
    """`alimiter` at a linear ceiling, with level detection left running.

    `level=disabled` keeps the limiter from auto-renormalising the result: it
    subtracts gain, it never adds any. `level_in`/`level_out` stay at 1.
    """
    ceiling = 10.0 ** (ceiling_db / 20.0)
    return (
        f"alimiter=limit={ceiling:.6f}"
        f":attack={LIMITER_ATTACK_MS}:release={LIMITER_RELEASE_MS}"
        ":level=disabled"
    )


def _measure_args(source: Path, target_lufs: float, tp: float) -> list[str]:
    return [
        "-v",
        "info",
        "-i",
        str(source),
        "-map",
        "0:a:0",
        "-af",
        f"loudnorm=I={target_lufs}:TP={tp}:LRA={TARGET_LRA}:print_format=json",
        "-f",
        "null",
        "-",
    ]


def measure(source: Path, target_lufs: float = TARGET_LUFS, tp: float = TRUE_PEAK) -> dict:
    """First pass: the loudnorm statistics block FFmpeg prints to stderr."""
    log = run_ffmpeg(_measure_args(source, target_lufs, tp))
    match = _LOUDNORM_JSON.search(log)
    if not match:
        raise RuntimeError(
            "loudnorm produced no measurement block; is there an audio stream?\n"
            + log[-1500:]
        )
    try:
        stats = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"could not parse loudnorm statistics: {exc}") from exc

    required = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
    missing = [key for key in required if key not in stats]
    if missing:
        raise RuntimeError(f"loudnorm statistics missing {missing}: {stats}")
    return stats


def achieved(source: Path | str) -> dict:
    """Measure a finished file the way the QA gate does: ebur128, true peak on."""
    log = run_ffmpeg(
        [
            "-i",
            str(source),
            "-map",
            "0:a:0",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ]
    )
    integrated = [float(m.group("value")) for m in _EBUR128_I.finditer(log)]
    peaks = [float(m.group("value")) for m in _EBUR128_PEAK.finditer(log)]
    return {
        "integrated_lufs": integrated[-1] if integrated else None,
        "true_peak_dbtp": peaks[-1] if peaks else None,
    }


def apply_args(
    source: Path,
    destination: Path,
    stats: dict,
    target_lufs: float = TARGET_LUFS,
    tp: float = TRUE_PEAK,
) -> list[str]:
    """Second pass: limit, then apply the measured values as a single gain.

    The limiter runs before `loudnorm` so the measured peak cannot push the
    linear gain into a clip, and once more after it to catch the overshoot the
    encoder adds. Nothing else about the mix changes.
    """
    ceiling = min(LIMITER_CEILING_DB, tp - 0.5)
    filter_spec = (
        f"{_limiter(ceiling)},"
        f"loudnorm=I={target_lufs}:TP={tp}:LRA={TARGET_LRA}"
        f":measured_I={stats['input_i']}"
        f":measured_TP={stats['input_tp']}"
        f":measured_LRA={stats['input_lra']}"
        f":measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}"
        ":linear=true:print_format=summary,"
        f"{_limiter(ceiling)}"
    )
    return [
        "-y",
        "-v",
        "info",
        "-i",
        str(source),
        "-map",
        "0:v:0",
        "-map",
        "0:a:0",
        "-c:v",
        "copy",
        "-af",
        filter_spec,
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-movflags",
        "+faststart",
        str(destination),
    ]


def _run_pass(source: Path, destination: Path, stats: dict, target: float, tp: float) -> None:
    log = run_ffmpeg(apply_args(source, destination, stats, target, tp))
    if not destination.exists() or destination.stat().st_size == 0:
        raise RuntimeError(f"mastering produced no output:\n{log[-1500:]}")


def master_run(
    video_in: Path | str,
    video_out: Path | str,
    target_lufs: float = TARGET_LUFS,
    tp: float = TRUE_PEAK,
) -> MasterReport:
    """Master `video_in` to `video_out`, lowering the target until the peak holds.

    Raises RuntimeError if three attempts still leave the true peak above `tp`;
    silently shipping a clipped master is worse than stopping.
    """
    source = Path(video_in)
    destination = Path(video_out)
    if not source.exists():
        raise FileNotFoundError(f"missing input video: {source}")
    if not math.isfinite(float(target_lufs)) or not math.isfinite(float(tp)):
        raise ValueError("target_lufs and tp must be finite numbers")
    destination.parent.mkdir(parents=True, exist_ok=True)

    stats = measure(source, target_lufs, tp)
    target = float(target_lufs)
    result = {"integrated_lufs": None, "true_peak_dbtp": None}
    for attempt in range(1, MAX_ATTEMPTS + 1):
        _run_pass(source, destination, stats, target, tp)
        result = achieved(destination)
        peak = result["true_peak_dbtp"]
        if peak is None or peak <= tp:
            break
        if attempt == MAX_ATTEMPTS:
            raise RuntimeError(
                f"true peak still {peak:.2f} dBTP after {attempt} attempts "
                f"(ceiling {tp:.1f}); the mix needs attention upstream"
            )
        target -= TP_RETRY_STEP_LU

    return MasterReport(
        path=destination,
        target_lufs=target,
        integrated_lufs=result["integrated_lufs"],
        true_peak_dbtp=result["true_peak_dbtp"],
        attempts=attempt,
    )


def master(
    video_in: Path | str,
    video_out: Path | str,
    target_lufs: float = TARGET_LUFS,
    tp: float = TRUE_PEAK,
) -> Path:
    """Path-returning wrapper around `master_run`, for callers that only want the file."""
    return master_run(video_in, video_out, target_lufs, tp).path
