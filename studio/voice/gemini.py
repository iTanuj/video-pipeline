"""Gemini TTS voice provider (Google AI Studio), batched for quota frugality.

The free tier's daily request cap is small and unpublished (reports put it
between roughly 10 and 100 requests a day), so this provider spends as few
requests as it can: whole script blocks are packed into one request up to
`max_chars`, and every request's audio is cached so a re-run costs nothing. It
never falls back to another provider: a 429 raises `GeminiQuotaError` and stops.

Gemini returns no word timestamps, so timing comes from the same faster-whisper
alignment the own-recording provider uses: synthesize the master wav, align it
as a whole, recover segment boundaries by matching the script against the
transcript, then snap each segment to its script spelling.

The API key is read from `GOOGLE_AI_STUDIO_API_KEY` and travels only in the
`x-goog-api-key` header; it is redacted out of every error message.
"""

from __future__ import annotations

import base64
import hashlib
import io
import os
import re
from pathlib import Path

import httpx
import numpy as np
import soundfile as sf

from ..pronounce import spoken_text
from .align import align_words, resample_to, segment_times_from_words
from .base import (
    SAMPLE_RATE,
    Segment,
    VoiceResult,
    concatenate_segments,
    read_audio,
    trim_and_measure,
    write_wav,
)
from .kokoro import _block_key, group_blocks
from .own_recording import _snap_segments

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = "gemini-3.8-flash-tts"
DEFAULT_VOICE = "Kore"
DEFAULT_STYLE = (
    "Warm, conversational, unhurried storyteller, like explaining something "
    "interesting to a friend."
)
DEFAULT_MAX_CHARS = 2400
REQUEST_TIMEOUT_SECONDS = 300.0
FALLBACK_SAMPLE_RATE = 24_000
QUOTA_MESSAGE = (
    "Gemini TTS daily quota reached (resets at midnight Pacific time). "
    "Use --provider kokoro, or try again tomorrow."
)

_RATE_IN_MIME = re.compile(r"rate=(\d+)")


class GeminiError(RuntimeError):
    pass


class GeminiQuotaError(GeminiError):
    """The daily free-tier cap is spent. Never retried, never routed elsewhere."""


def _redact(text: str, key: str) -> str:
    """Strip the API key out of anything that might be printed."""
    return text.replace(key, "***") if key else text


def plan_requests(segments: list[Segment], max_chars: int) -> list[list[str]]:
    """Group script blocks into request payloads, never splitting a block.

    A block is the smallest unit Gemini speaks in one go, so consecutive blocks
    are packed until adding the next one would exceed `max_chars`. A block
    longer than `max_chars` on its own still gets a request of its own.
    """
    requests: list[list[str]] = []
    current: list[str] = []
    size = 0
    for indices in group_blocks(segments):
        block = " ".join(
            text
            for text in (str(segments[index].get("text", "")) for index in indices)
            if text.strip()
        )
        if not block:
            continue
        addition = len(block) + (2 if current else 0)  # the blank line between blocks
        if current and size + addition > max_chars:
            requests.append(current)
            current = []
            size = 0
            addition = len(block)
        current.append(block)
        size += addition
    if current:
        requests.append(current)
    return requests


def _decode_audio(data: bytes, mime_type: str) -> np.ndarray:
    """Response audio bytes -> mono float32 at `SAMPLE_RATE`.

    A RIFF payload is a real wav; anything else is headerless signed 16-bit
    little-endian mono PCM at the rate named in the mime type.
    """
    if data[:4] == b"RIFF":
        audio, rate = sf.read(io.BytesIO(data), dtype="float32", always_2d=False)
    else:
        match = _RATE_IN_MIME.search(mime_type or "")
        rate = int(match.group(1)) if match else FALLBACK_SAMPLE_RATE
        samples = np.frombuffer(data[: len(data) - len(data) % 2], dtype="<i2")
        audio = samples.astype(np.float32) / 32_768.0
    array = np.asarray(audio, dtype=np.float32)
    if array.ndim > 1:
        array = array.mean(axis=1)
    return resample_to(array, int(rate), SAMPLE_RATE)


def _audio_from_payload(payload: dict) -> tuple[bytes, str]:
    """First inline audio part of a generateContent response, plus its mime."""
    for candidate in payload.get("candidates") or []:
        content = candidate.get("content") or {}
        for part in content.get("parts") or []:
            inline = part.get("inlineData") or part.get("inline_data") or {}
            encoded = inline.get("data")
            if not encoded:
                continue
            mime = str(inline.get("mimeType") or inline.get("mime_type") or "")
            try:
                return base64.b64decode(encoded), mime
            except (TypeError, ValueError):
                raise GeminiError("gemini response audio is not valid base64") from None
    raise GeminiError(
        "gemini response has no audio (candidates[0].content.parts[].inlineData.data)"
    )


class GeminiProvider:
    name = "gemini"

    def __init__(
        self,
        voice: str = DEFAULT_VOICE,
        model: str = DEFAULT_MODEL,
        style: str = DEFAULT_STYLE,
        max_chars: int = DEFAULT_MAX_CHARS,
        cache_dir: Path | None = None,
        pronunciations: dict | None = None,
    ) -> None:
        self.voice = voice
        self.model = model
        self.style = style
        self.max_chars = int(max_chars)
        self.cache_dir = Path(cache_dir) if cache_dir is not None else None
        # Spoken-text overrides (studio/pronounce.py): Gemini hears the `say`
        # spelling, while the aligner and captions keep the script's own words.
        self.pronunciations = pronunciations or {}

    # --- request plumbing --------------------------------------------------
    def _api_key(self) -> str:
        key = os.environ.get("GOOGLE_AI_STUDIO_API_KEY", "")
        if not key:
            raise GeminiError(
                "GOOGLE_AI_STUDIO_API_KEY is not set; export it or add it to .env "
                "(studio.env.load_env) before using the gemini provider"
            )
        return key

    def _body(self, text: str) -> dict:
        return {
            "contents": [{"parts": [{"text": f"{self.style}\n\n{text}"}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": self.voice}}
                },
            },
        }

    def _send(self, text: str, key: str) -> tuple[bytes, str]:
        """One generateContent call: one retry on 500/503 or a transport error."""
        url = f"{API_BASE}/{self.model}:generateContent"
        headers = {"x-goog-api-key": key}
        body = self._body(text)
        last_error = "no response"
        for attempt in range(2):
            try:
                response = httpx.post(
                    url, headers=headers, json=body, timeout=REQUEST_TIMEOUT_SECONDS
                )
            except httpx.HTTPError as exc:
                last_error = _redact(f"{type(exc).__name__}: {exc}", key)
                if attempt == 0:
                    continue
                raise GeminiError(f"gemini tts transport error: {last_error}") from None

            if response.status_code == 429:
                # The cap resets daily; a retry only burns another request.
                raise GeminiQuotaError(QUOTA_MESSAGE)
            if response.status_code in (500, 503) and attempt == 0:
                last_error = _redact(response.text[:300], key)
                continue
            if response.status_code != 200:
                raise GeminiError(
                    f"gemini tts failed ({response.status_code}): "
                    f"{_redact(response.text[:300], key)}"
                )
            try:
                payload = response.json()
            except ValueError:
                raise GeminiError("gemini tts returned a non-JSON body") from None
            return _audio_from_payload(payload)
        raise GeminiError(f"gemini tts failed after one retry: {last_error}")

    def _cache_path(self, cache_dir: Path, text: str) -> Path:
        digest = hashlib.sha256(
            "|".join((self.model, self.voice, self.style, text)).encode("utf-8")
        ).hexdigest()
        return cache_dir / f"{digest}.wav"

    # --- entry point -------------------------------------------------------
    def synthesize(self, segments: list[Segment], out_dir: Path) -> VoiceResult:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        requests = plan_requests(segments, self.max_chars)
        if not requests:
            wav_path = write_wav(out_dir / "voice.wav", np.zeros(0, dtype=np.float32))
            return VoiceResult(wav=wav_path, words=[], duration=0.0)

        cache_dir = self.cache_dir or out_dir / ".gemini_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)

        chunks: list[np.ndarray] = []
        key: str | None = None
        for number, blocks in enumerate(requests, start=1):
            text = spoken_text("\n\n".join(blocks), self.pronunciations, self.name)
            cached = self._cache_path(cache_dir, text)
            label = f"gemini: request {number}/{len(requests)} ({len(text)} chars)"
            if cached.is_file():
                audio, rate = read_audio(cached)
                audio = resample_to(audio, rate, SAMPLE_RATE)
                print(f"{label} cached")
            else:
                if key is None:  # read late so a fully cached run needs no key
                    key = self._api_key()
                data, mime = self._send(text, key)
                audio = _decode_audio(data, mime)
                write_wav(cached, audio)
                print(f"{label} sent")
            audio, _onset = trim_and_measure(audio)
            chunks.append(audio)

        master = concatenate_segments(chunks)
        wav_path = write_wav(out_dir / "voice.wav", master)

        # Gemini gives no timestamps: whisper is the clock, the script the words.
        raw_words = align_words(wav_path)
        segment_times = segment_times_from_words(segments, raw_words)
        return VoiceResult(
            wav=wav_path,
            words=_snap_segments(segments, raw_words),
            duration=master.shape[0] / SAMPLE_RATE,
            segment_times=segment_times,
            raw_words=raw_words,
            blocks=_block_spans(segments, segment_times),
        )


def _block_spans(
    segments: list[Segment], segment_times: dict[str, tuple[float, float]]
) -> list[dict]:
    """One {id, start, end} per script block, measured from the aligned words.

    Requests may pack several blocks, so the natural pause Gemini puts between
    paragraphs shows up here as the gap between consecutive block spans, which
    is what `voice_cmd._block_gap_report` reports.
    """
    spans: list[dict] = []
    for block_index, indices in enumerate(group_blocks(segments)):
        first = str(segments[indices[0]].get("id", indices[0]))
        last = str(segments[indices[-1]].get("id", indices[-1]))
        start = float(segment_times.get(first, (0.0, 0.0))[0])
        end = max(start, float(segment_times.get(last, (start, start))[1]))
        spans.append(
            {
                "id": _block_key(segments[indices[0]]) or f"block_{block_index}",
                "start": round(start, 3),
                "end": round(end, 3),
            }
        )
    return spans
