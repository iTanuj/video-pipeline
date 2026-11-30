#!/usr/bin/env python3
"""Prove this machine can build a video, with no model API calls and no network.

It synthesizes the captions of the crayon kit's demo scene list with the local Kokoro
voice, lays each line down at its beat start, renders the picture with the kit's own
render.sh, and writes the SRT and the thumbnail beside it. Everything it writes is
media, so the whole run is repeatable and free.

Usage: scripts/smoke.py [out_dir]
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio import media, package, paths, tasks  # noqa: E402
from studio.voice import SAMPLE_RATE, get_provider  # noqa: E402
from studio.voice.base import read_audio, write_wav  # noqa: E402

STYLE = ROOT / "harness" / "style" / "wi-crayon"
KIT = STYLE / "kit"
DEMO = KIT / "demo" / "scenes.json"
FADE_SECONDS = 0.01


def _no_align(wav: Path, text: str | None = None) -> list[dict]:
    """The smoke test only needs the audio, so it skips Whisper word timing."""
    return []


def fit_line(provider, text: str, available: float, work: Path) -> tuple[np.ndarray, float]:
    """Speak `text` in at most `available` seconds: speed it up, never let it overlap."""
    speed = 1.0
    audio = np.zeros(0, dtype=np.float32)
    for _ in range(4):
        provider.speed = round(speed, 3)
        result = provider.synthesize([{"id": "line", "text": text}], work)
        audio, rate = read_audio(result.wav)
        duration = len(audio) / rate
        if duration <= available - 0.02:
            return audio, duration
        speed = speed * (duration / max(available - 0.05, 0.2)) * 1.04
    keep = max(1, int((available - 0.02) * SAMPLE_RATE))
    fade = max(1, int(FADE_SECONDS * SAMPLE_RATE))
    audio = audio[:keep].copy()
    audio[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return audio, len(audio) / SAMPLE_RATE


def build_voice(beats: list[dict], work: Path) -> tuple[Path, list[dict]]:
    """One voice track with every caption at its beat start, plus the cue list."""
    from kokoro_mlx import KokoroTTS

    total = max(float(beat["t_end"]) for beat in beats)
    master = np.zeros(int(round(total * SAMPLE_RATE)), dtype=np.float32)
    provider = get_provider("kokoro", tts=KokoroTTS.from_pretrained(), align=_no_align)
    cues = []
    for index, beat in enumerate(beats):
        start = float(beat["t_start"])
        end = float(beat["t_end"])
        text = str(beat["caption"]).strip()
        audio, spoken = fit_line(provider, text, end - start, work / f"line_{index:02d}")
        at = int(round(start * SAMPLE_RATE))
        master[at : at + len(audio)] += audio
        cues.append({"text": text, "start": start, "end": start + max(spoken, 0.1)})
        print(f"  {start:5.1f}-{start + spoken:5.1f}s  {text}")
    voice = write_wav(work / "voice.wav", master)
    return voice, cues


def render(voice: Path, out_dir: Path) -> Path:
    video = out_dir / "video.mp4"
    env = dict(os.environ)
    env.setdefault("LIB", str(Path.home() / "lemo-opuscar"))
    proc = subprocess.run(
        ["sh", str(KIT / "render.sh"), str(DEMO), str(video), "--audio", str(voice)],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        raise tasks.TaskFailure(
            "the kit renderer failed",
            code="smoke.render",
            fix="Run the same render.sh command by hand; it prints the failing step.",
            detail=(proc.stderr or proc.stdout)[-2000:],
        )
    return video


def verify(video: Path, expected: float) -> str:
    data = media.probe(video)
    if not data:
        raise tasks.TaskFailure("the render is not readable", code="smoke.probe",
                               fix="Check that ffmpeg can open the file.")
    streams = data.get("streams") or []
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    width, height = int(video_stream.get("width", 0)), int(video_stream.get("height", 0))
    duration = float((data.get("format") or {}).get("duration") or 0.0)
    problems = []
    if (width, height) != (1080, 1920):
        problems.append(f"size {width}x{height}, expected 1080x1920")
    if not has_audio:
        problems.append("no audio stream")
    if abs(duration - expected) > 1.0:
        problems.append(f"duration {duration:.2f}s, expected {expected:.2f}s +/- 1s")
    line = (f"{video.name}: {width}x{height}, audio={'yes' if has_audio else 'no'}, "
            f"duration={duration:.2f}s (scenes {expected:.2f}s)")
    if problems:
        raise tasks.TaskFailure("the render does not match the scene list", code="smoke.verify",
                                detail="; ".join(problems), fix="Read the detail and fix the renderer.")
    return line


def run(out_dir: Path) -> int:
    with tasks.task("Smoke test: video, SRT, thumbnail", kind="script", root=ROOT,
                    meta={"out": str(out_dir)}) as job:
        with job.step("read the demo scene list") as step:
            scenes = json.loads(DEMO.read_text(encoding="utf-8"))
            beats = scenes["beats"]
            step.note(f"{len(beats)} beats, {beats[-1]['t_end']}s")

        work = Path(tempfile.mkdtemp(prefix="studio-smoke-work-"))
        try:
            with job.step("speak the captions locally (Kokoro)") as step:
                print("voice:")
                voice, cues = build_voice(beats, work)
                step.note(f"{voice}")

            with job.step("render the picture (kit render.sh --audio)") as step:
                print("render:")
                video = render(voice, out_dir)
                step.note(str(video))

            with job.step("write captions.srt and thumbnail.jpg") as step:
                package.write_srt(cues, out_dir / "captions.srt")
                cover = out_dir / "cover.jpg"
                if not cover.is_file():
                    raise tasks.TaskFailure(
                        "the renderer left no cover.jpg",
                        code="smoke.cover",
                        fix="Check that render.sh still writes cover.jpg next to the video.",
                    )
                shutil.copyfile(cover, out_dir / "thumbnail.jpg")
                step.note("captions.srt, thumbnail.jpg")

            with job.step("ffprobe the render") as step:
                line = verify(video, float(beats[-1]["t_end"]))
                step.note(line)
                print(line)
        finally:
            shutil.rmtree(work, ignore_errors=True)

    print()
    print(f"out: {out_dir}")
    for name in ("video.mp4", "captions.srt", "thumbnail.jpg"):
        size = (out_dir / name).stat().st_size
        print(f"  {name:<14} {size / 1024:,.0f} KB")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    # Never build a path from free text: one optional argument, resolved, created here.
    out_dir = Path(args[0]).expanduser() if args else Path(tempfile.mkdtemp(prefix="studio-smoke-"))
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        return run(out_dir)
    except tasks.TaskFailure as exc:
        print(f"failed: {exc.reason}")
        if exc.detail:
            print(exc.detail)
        if exc.fix:
            print(f"fix: {exc.fix}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
