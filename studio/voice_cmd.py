"""`studio voice` implementation: synthesis, cache, loudnorm, publish.

Kept out of cli.py so the voice stack (kokoro / whisper) stays off the import
path of every other subcommand.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path

from . import paths
from .media import FFMPEG
from .pronounce import unknown_names

LOUDNORM = "loudnorm=I=-16:TP=-1.5:LRA=7"


def _segments_from_script(script: dict) -> list[dict]:
    return [
        {
            "id": line["id"],
            "text": line.get("text", ""),
            "block": line.get("block"),
            "pause_before": line.get("pause_before"),
            "pause_after": line.get("pause_after"),
        }
        for line in script.get("lines", [])
    ]


def _voice_hash(script: dict, provider: str, voice: str, settings: dict | None = None) -> str:
    """Hash of everything that changes synthesis; the timing cache key."""
    import hashlib

    payload = json.dumps(
        {
            "provider": provider,
            "voice": voice,
            "settings": settings or {},
            "lines": [
                {k: line.get(k) for k in ("id", "text", "block", "pause_before", "pause_after")}
                for line in script.get("lines", [])
            ],
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _block_gap_report(timing: dict) -> list[str]:
    """One line per block gap: the silence between consecutive blocks."""
    blocks = timing.get("blocks") or []
    lines = []
    for left, right in zip(blocks, blocks[1:]):
        gap = right["start"] - left["end"]
        lines.append(f"  gap {left['id']} -> {right['id']}: {gap:.2f} s")
    if not lines:
        lines.append("  (single block, no gaps)")
    return lines


def run_voice(args, steps=None) -> int:
    """Synthesize, normalise and publish. `steps(name)` opens a task step (optional)."""
    phase = steps or (lambda name: nullcontext())
    slug = args.slug
    prod_dir = paths.PRODUCTIONS_DIR / slug
    audio_dir = prod_dir / "06_audio"
    script_path = args.script or prod_dir / "03_script.json"
    if not script_path.is_file():
        print(f"no script found: {script_path}", file=sys.stderr)
        return 1
    script = json.loads(script_path.read_text(encoding="utf-8"))

    voice_spec = script.get("voice") or {}
    provider_name = args.provider or voice_spec.get("provider", "kokoro")
    if provider_name == "own" and not args.audio:
        print("--audio PATH is required with --provider own", file=sys.stderr)
        return 1

    # provider settings from the script; CLI flags win
    settings = dict(voice_spec.get("settings") or {})
    # `voice.pronunciations` changes what the engine hears, so it belongs in the
    # settings (and therefore in the voice hash): edit the map, re-synthesise.
    pronunciations = voice_spec.get("pronunciations") or {}
    if provider_name in ("kokoro", "elevenlabs", "gemini"):
        settings["pronunciations"] = pronunciations
    if provider_name == "kokoro":
        settings.setdefault("voice", voice_spec.get("voice", "af_heart"))
        settings.setdefault("mode", "paragraph")
        if args.voice:
            settings["voice"] = args.voice
    elif provider_name == "elevenlabs":
        settings.setdefault("voice_id", voice_spec.get("voice", ""))
        if args.voice:
            settings["voice_id"] = args.voice
    elif provider_name == "gemini":
        # A script that names gemini carries its model voice; otherwise Kore.
        script_voice = voice_spec.get("voice", "Kore")
        settings.setdefault(
            "voice", script_voice if voice_spec.get("provider") == "gemini" else "Kore"
        )
        if args.voice:
            settings["voice"] = args.voice

    cache_key = _voice_hash(
        script,
        provider_name,
        str(settings.get("voice") or settings.get("voice_id") or ""),
        settings,
    )
    # A name misaki cannot say is spelled out letter by letter ("S. Vitko"): warn
    # before the synthesis, never block it, and warn on cached runs too.
    unknown = unknown_names(script)
    if unknown:
        print(f"WARN no pronunciation for: {', '.join(unknown)}")
    timing_path = audio_dir / "timing.json"
    if timing_path.is_file() and not args.force:
        cached = json.loads(timing_path.read_text(encoding="utf-8"))
        if cached.get("hash") == cache_key:
            with phase("use the cached recording"):
                print(f"voice: {slug}  (cached, hash {cache_key[:12]}; --force to re-synthesize)")
                print("\n".join(_block_gap_report(cached)))
                _publish(slug, audio_dir)
            return 0

    segments = _segments_from_script(script)
    audio_dir.mkdir(parents=True, exist_ok=True)

    from .voice import get_provider

    if provider_name == "own":
        provider = get_provider("own", audio=Path(args.audio))
    else:
        provider = get_provider(provider_name, **settings)

    with phase("synthesize the narration"):
        print(f"voice: {slug}  provider={provider_name} settings={settings}")
        result = provider.synthesize(segments, audio_dir)

        timing = {
            "hash": cache_key,
            "provider": provider_name,
            "duration": result.duration,
            "segment_times": {k: list(v) for k, v in result.segment_times.items()},
            "words": result.words,
            "blocks": result.blocks,
        }
        timing_path.write_text(json.dumps(timing, indent=1) + "\n", encoding="utf-8")

    # voice.wav sits next to timing.json inside 06_audio (provider already wrote it)
    with phase("normalise and publish the voice"):
        _loudnorm_and_publish(slug, audio_dir)

    print(f"  duration {result.duration:.2f} s | words {len(result.words)} | blocks {len(result.blocks)}")
    print("\n".join(_block_gap_report(timing)))
    return 0


def _loudnorm_and_publish(slug: str, audio_dir: Path) -> None:
    """Tier-0 loudness normalisation of the voice alone, then publish copies."""
    voice = audio_dir / "voice.wav"
    final = audio_dir / "voice_final.wav"
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(voice), "-af", LOUDNORM,
         "-ar", "48000", str(final)],
        check=True,
    )
    _publish(slug, audio_dir)


def _publish(slug: str, audio_dir: Path) -> None:
    """Copy the normalised voice into the render's public dir (idempotent)."""
    final = audio_dir / "voice_final.wav"
    if not final.is_file():
        return
    public = paths.RENDER_DIR / "public" / slug
    public.mkdir(parents=True, exist_ok=True)
    shutil.copy(final, public / "voice.wav")
    print(f"  published: {public / 'voice.wav'}")
