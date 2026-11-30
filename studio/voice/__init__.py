"""Voice providers: kokoro (local), elevenlabs (API), gemini (API), own (a recording)."""

from __future__ import annotations

from .align import align_words, segment_times_from_words, snap_to_script
from .base import (
    DEFAULT_PAUSE_AFTER,
    PAUSE_AFTER_PUNCTUATION,
    PAUSE_SAMPLES,
    PAUSE_SECONDS,
    SAMPLE_RATE,
    Segment,
    VoiceProvider,
    VoiceResult,
    pause_after_text,
    seconds_from_samples,
    silence,
)

__all__ = [
    "DEFAULT_PAUSE_AFTER",
    "PAUSE_AFTER_PUNCTUATION",
    "PAUSE_SAMPLES",
    "PAUSE_SECONDS",
    "SAMPLE_RATE",
    "Segment",
    "VoiceProvider",
    "VoiceResult",
    "align_words",
    "get_provider",
    "pause_after_text",
    "seconds_from_samples",
    "segment_times_from_words",
    "silence",
    "snap_to_script",
]


def get_provider(name: str, **kw) -> VoiceProvider:
    """Build a voice provider by name.

    - `kokoro`: local Kokoro-mlx TTS (`voice=`, `speed=`, `mode=`).
    - `elevenlabs`: ElevenLabs API (`voice_id=`, optional `model_id=`).
    - `gemini`: Gemini TTS on Google AI Studio (`voice=`, optional `model=`,
      `style=`, `max_chars=`, `cache_dir=`). Batched and cached: the free tier
      allows only a handful of requests a day.
    - `own`: a user-supplied recording (`audio=` path).
    """
    if name == "kokoro":
        from .kokoro import KokoroProvider

        return KokoroProvider(**kw)
    if name == "elevenlabs":
        from .elevenlabs import ElevenLabsProvider

        return ElevenLabsProvider(**kw)
    if name == "own":
        from .own_recording import OwnRecordingProvider

        return OwnRecordingProvider(**kw)
    if name == "gemini":
        from .gemini import GeminiProvider

        return GeminiProvider(**kw)
    raise ValueError(
        f"unknown voice provider: {name!r} (kokoro | elevenlabs | gemini | own)"
    )
