"""ElevenLabs voice provider: per-segment TTS with character alignment.

Reads `ELEVENLABS_API_KEY` from the environment (never hardcoded, never
logged). Each segment is one `with-timestamps` call; the returned mp3 bytes are
converted to wav and the character alignment becomes word timings. The
pause/concat/segment-time bookkeeping is shared with the kokoro provider via
`base.concatenate_segments` / `base.assign_segment_times`.
"""

from __future__ import annotations

import base64
import os
import subprocess
from pathlib import Path

import httpx

from ..media import FFMPEG
from ..pronounce import spoken_text
from .align import snap_to_script
from .base import (
    SAMPLE_RATE,
    Segment,
    VoiceResult,
    align_to_onset,
    assign_segment_times,
    concatenate_segments,
    offset_segment_words,
    read_audio,
    seconds_from_samples,
    trim_and_measure,
    write_wav,
)

API_BASE = "https://api.elevenlabs.io/v1"


class ElevenLabsError(RuntimeError):
    pass


def _decode_mp3_to_wav(mp3_bytes: bytes, wav_path: Path) -> Path:
    tmp_mp3 = wav_path.with_suffix(".tmp.mp3")
    tmp_mp3.write_bytes(mp3_bytes)
    try:
        proc = subprocess.run(
            [
                FFMPEG,
                "-y",
                "-v",
                "error",
                "-i",
                str(tmp_mp3),
                "-ac",
                "1",
                "-ar",
                str(SAMPLE_RATE),
                str(wav_path),
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise ElevenLabsError(f"ffmpeg failed decoding segment mp3:\n{proc.stderr[-1500:]}")
    finally:
        tmp_mp3.unlink(missing_ok=True)
    return wav_path


def _words_from_alignment(
    alignment: dict, offset_seconds: float
) -> list[dict]:
    """Character alignment -> word records offset into master time.

    ElevenLabs returns per-character start/end in seconds plus the joined
    string; words are re-split on whitespace and keep their own slices so the
    renderer can highlight the spoken word.
    """
    characters = alignment.get("characters") or []
    starts = alignment.get("character_start_times_seconds") or []
    ends = alignment.get("character_end_times_seconds") or []

    words: list[dict] = []
    index = 0
    total = len(characters)
    while index < total:
        while index < total and not characters[index].strip():
            index += 1
        if index >= total:
            break
        word_start = float(starts[index])
        token_chars: list[str] = []
        while index < total and characters[index].strip():
            token_chars.append(str(characters[index]))
            word_end = float(ends[index])
            index += 1
        words.append(
            {
                "w": "".join(token_chars).strip(),
                "s": round(offset_seconds + word_start, 3),
                "e": round(offset_seconds + word_end, 3),
            }
        )
    return words


class ElevenLabsProvider:
    name = "elevenlabs"

    def __init__(
        self,
        voice_id: str,
        model_id: str = "eleven_multilingual_v2",
        pronunciations: dict | None = None,
    ) -> None:
        self.voice_id = voice_id
        self.model_id = model_id
        # Spoken-text overrides (studio/pronounce.py): the API hears the `say`
        # spelling; `snap_to_script` still renders the script's own tokens.
        self.pronunciations = pronunciations or {}

    def _api_key(self) -> str:
        key = os.environ.get("ELEVENLABS_API_KEY", "")
        if not key:
            raise ElevenLabsError(
                "ELEVENLABS_API_KEY is not set; export it or add it to .env "
                "(studio.env.load_env) before using the elevenlabs provider"
            )
        return key

    def _synthesize_segment(self, text: str, out_path: Path) -> tuple[Path, list[dict]]:
        key = self._api_key()
        response = httpx.post(
            f"{API_BASE}/text-to-speech/{self.voice_id}/with-timestamps",
            headers={"xi-api-key": key},
            json={
                "text": text,
                "model_id": self.model_id,
                "output_format": "mp3_44100_128",
            },
            timeout=120.0,
        )
        if response.status_code != 200:
            raise ElevenLabsError(
                f"elevenlabs request failed ({response.status_code}): "
                f"{response.text[:300]}"
            )
        payload = response.json()
        audio_base64 = payload.get("audio_base64")
        if not audio_base64:
            raise ElevenLabsError("elevenlabs response has no audio_base64")

        wav_path = _decode_mp3_to_wav(base64.b64decode(audio_base64), out_path)
        alignment = payload.get("alignment") or {}
        return wav_path, alignment

    def synthesize(self, segments: list[Segment], out_dir: Path) -> VoiceResult:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        seg_audio: list = []
        per_seg_words: list[list[dict]] = []
        per_seg_raw: list[list[dict]] = []
        for index, segment in enumerate(segments):
            text = str(segment.get("text", ""))
            seg_path, alignment = self._synthesize_segment(
                spoken_text(text, self.pronunciations, self.name),
                out_dir / f"seg_{index:03d}.wav",
            )
            audio, rate = read_audio(seg_path)
            if rate != SAMPLE_RATE:
                raise ElevenLabsError(
                    f"segment {index} decoded to {rate} Hz, expected {SAMPLE_RATE} Hz"
                )
            # Same leading-silence problem as Kokoro: the API pads each clip.
            audio, onset = trim_and_measure(audio)
            seg_audio.append(audio)
            raw = _words_from_alignment(alignment, offset_seconds=0.0)
            raw = align_to_onset(raw, onset)
            per_seg_raw.append(raw)
            # The alignment is only a clock: render the script's own tokens.
            per_seg_words.append(snap_to_script(raw, text))

        master = concatenate_segments(seg_audio)
        wav_path = write_wav(out_dir / "voice.wav", master)

        spans, _total = assign_segment_times([len(audio) for audio in seg_audio])
        segment_times = {
            str(segments[index].get("id", index)): (
                seconds_from_samples(spans[index][0]),
                seconds_from_samples(spans[index][1]),
            )
            for index in range(len(seg_audio))
        }

        words = offset_segment_words(per_seg_words, spans)
        raw_words = offset_segment_words(per_seg_raw, spans)

        return VoiceResult(
            wav=wav_path,
            words=words,
            duration=master.shape[0] / SAMPLE_RATE,
            segment_times=segment_times,
            raw_words=raw_words,
        )
