"""Pluggable voice providers: synthesize segments into one wav + word timings.

Every provider returns a `VoiceResult` carrying:
- `wav`: the concatenated 24 kHz master voice track,
- `words`: `{"w","s","e"}` word timings in absolute programme seconds,
- `duration`: master length in seconds,
- `segment_times`: start/end per segment id, measured from the audio itself.

Providers that synthesize per segment share the pause/concat logic in
`concatenate_segments`; timing comes from exact sample counts (the v1
invariant: visuals and audio agree to the millisecond without reconciliation).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np
import soundfile as sf

SAMPLE_RATE = 24_000
PAUSE_SECONDS = 0.35
PAUSE_SAMPLES = int(round(PAUSE_SECONDS * SAMPLE_RATE))

# Kokoro (and every other neural TTS) emits silence before the first phoneme and
# after the last one. Left in, the paragraph blocks measured in the pilot opened
# with 0.28-0.39 s of nothing: captions and scene cuts ran 0.3 s ahead of the
# voice at every block, and block joins came out about a second long because
# Kokoro's tail stacked on top of the inserted pause. Trimming both edges before
# alignment and concatenation leaves the inserted pause as the only gap.
TRIM_FRAME_SECONDS = 0.01
TRIM_THRESHOLD_DBFS = -40.0
TRIM_PAD_SECONDS = 0.03
# A block's first word must land on the block's audible onset. Beyond this, the
# word times and the audio have drifted apart and the highlight reads early.
ONSET_TOLERANCE_SECONDS = 0.08
# Past this the audio and the aligner disagree about what file they are looking
# at; no amount of nudging fixes that.
ONSET_HARD_LIMIT_SECONDS = 1.0

# Silence after a block, keyed by the last character of its text. Speaking a
# paragraph in one Kokoro call is the only way to get natural intonation, so the
# pause between blocks has to be inserted by hand. Now that each block is
# trimmed, this pause *is* the join, so the values are the whole gap: a
# sentence break lands near 0.4 s, a comma well under the 0.4 s caption chunker
# breaks on, and a deliberate dash or ellipsis beat gets the longest beat.
PAUSE_AFTER_PUNCTUATION: dict[str, float] = {
    ".": 0.4,
    "?": 0.45,
    "!": 0.45,
    "…": 0.5,
    "—": 0.5,
    "–": 0.5,
    ",": 0.25,
    ";": 0.3,
    ":": 0.3,
}
DEFAULT_PAUSE_AFTER = 0.3

Segment = dict  # {"id": str, "text": str, "block"?: str, "pause_after"?: float}


def pause_after_text(text: str, override: float | None = None) -> float:
    """Seconds of silence to leave after a block of speech.

    `override` (a segment's `pause_after`) wins outright; otherwise the pause
    follows the final character of the text, falling back to 0.3 s when the
    block does not end on punctuation at all.
    """
    if override is not None:
        return max(0.0, float(override))
    stripped = str(text or "").rstrip("\"'“”‘’)]")
    if not stripped:
        return DEFAULT_PAUSE_AFTER
    return PAUSE_AFTER_PUNCTUATION.get(stripped[-1], DEFAULT_PAUSE_AFTER)


def silence(seconds: float) -> np.ndarray:
    """Zero-filled mono block of `seconds` at the master sample rate."""
    return np.zeros(max(0, int(round(float(seconds) * SAMPLE_RATE))), dtype=np.float32)


def _frame_energy_db(audio: np.ndarray, hop: int) -> np.ndarray:
    """Per-frame RMS level in dBFS for non-overlapping `hop`-sample frames."""
    frames = len(audio) // hop
    if frames == 0:
        return np.zeros(0, dtype=np.float64)
    trimmed = audio[: frames * hop].astype(np.float64).reshape(frames, hop)
    rms = np.sqrt((trimmed**2).mean(axis=1))
    return 20.0 * np.log10(np.maximum(rms, 1e-9))


def audio_onset(
    audio: np.ndarray, threshold_dbfs: float = TRIM_THRESHOLD_DBFS
) -> float | None:
    """Seconds from the start of `audio` to its first audible frame.

    `None` when nothing crosses the threshold (a silent fixture, an empty clip).
    """
    samples = np.asarray(audio, dtype=np.float32).reshape(-1)
    if samples.size == 0:
        return None
    hop = max(1, int(round(TRIM_FRAME_SECONDS * SAMPLE_RATE)))
    loud = np.flatnonzero(_frame_energy_db(samples, hop) > threshold_dbfs)
    if loud.size == 0:
        return None
    return float(loud[0]) * hop / SAMPLE_RATE


def trim_silence(
    audio: np.ndarray,
    *,
    threshold_dbfs: float = TRIM_THRESHOLD_DBFS,
    pad_seconds: float = TRIM_PAD_SECONDS,
) -> tuple[np.ndarray, int]:
    """Cut leading and trailing silence, keeping `pad_seconds` of air.

    Returns `(trimmed_audio, leading_samples_removed)`. The removed count is what
    a caller needs to shift word times onto the trimmed audio: a word the
    aligner placed at 0.35 s because the file opened with 0.35 s of silence
    actually starts at 0.0 s once that silence is gone.

    Audio with no frame above the threshold at all — a pure-tone-free fixture, a
    silent engine stub — is returned untouched. Trimming it would produce an
    empty block, and there is nothing to align either way.
    """
    samples = np.asarray(audio, dtype=np.float32).reshape(-1)
    if samples.size == 0:
        return samples, 0

    hop = max(1, int(round(TRIM_FRAME_SECONDS * SAMPLE_RATE)))
    levels = _frame_energy_db(samples, hop)
    loud = np.flatnonzero(levels > threshold_dbfs)
    if loud.size == 0:
        return samples, 0

    pad = max(0, int(round(pad_seconds * SAMPLE_RATE)))
    start = max(0, int(loud[0]) * hop - pad)
    end = min(len(samples), (int(loud[-1]) + 1) * hop + pad)
    if end <= start:
        return samples, 0
    return samples[start:end], start


def trim_and_measure(audio: np.ndarray) -> tuple[np.ndarray, float | None]:
    """Trimmed audio plus where its speech starts, relative to the trim.

    `None` onset means nothing crossed the threshold — a silent engine stub —
    in which case there is no drift to correct.
    """
    trimmed, _removed = trim_silence(audio)
    return trimmed, audio_onset(trimmed)


def align_to_onset(words: list[dict], onset: float | None) -> list[dict]:
    """Slide word times onto the audio's audible onset.

    Kokoro (and ElevenLabs) open every utterance with 0.28-0.39 s of silence. An
    aligner that measures that file puts the first word at 0.35 s, but once the
    silence is trimmed the voice starts at 0.0 s — and karaoke highlighting that
    trusts the untrimmed clock runs 0.3 s ahead of the voice at every block.

    A drift within `ONSET_TOLERANCE_SECONDS` is left alone (alignment jitter is
    normal). A drift past `ONSET_HARD_LIMIT_SECONDS` means the aligner and the
    audio are not talking about the same file, so it raises rather than shipping
    a silently broken caption track.
    """
    if onset is None or not words:
        return words
    drift = onset - float(words[0]["s"])
    if abs(drift) <= ONSET_TOLERANCE_SECONDS:
        return words
    if abs(drift) > ONSET_HARD_LIMIT_SECONDS:
        raise RuntimeError(
            f"first word is {drift:+.3f} s from the audio onset "
            f"({float(words[0]['s']):.3f} s vs {onset:.3f} s): "
            "the aligner and the audio disagree about this file"
        )
    return [
        {
            "w": word["w"],
            "s": round(max(0.0, float(word["s"]) + drift), 3),
            "e": round(max(0.0, float(word["e"]) + drift), 3),
        }
        for word in words
    ]



@dataclass
class VoiceResult:
    wav: Path
    words: list[dict]  # each {"w": str, "s": float, "e": float}, monotonic
    duration: float
    segment_times: dict[str, tuple[float, float]] = field(default_factory=dict)
    # What the transcriber actually heard, before `align.snap_to_script` replaced
    # it with the script's own spelling. Kept for diagnostics only: captions must
    # render `words`, never these.
    raw_words: list[dict] = field(default_factory=list)
    # Synthesis blocks in programme order: {"id", "start", "end"}. A provider
    # that speaks several segments in one call reports the whole utterance here,
    # so a caller can see where the natural pauses between paragraphs fall.
    # Per-segment providers leave this empty.
    blocks: list[dict] = field(default_factory=list)


class VoiceProvider(Protocol):
    name: str

    def synthesize(self, segments: list[Segment], out_dir: Path) -> VoiceResult: ...


def read_audio(path: Path) -> tuple[np.ndarray, int]:
    """Mono float32 samples + sample rate of a wav file."""
    audio, rate = sf.read(str(path), dtype="float32", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    return audio.astype(np.float32), int(rate)


def write_wav(path: Path, audio: np.ndarray, rate: int = SAMPLE_RATE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.asarray(audio, dtype=np.float32), rate, subtype="PCM_16")
    return path


def assign_segment_times(samples: list[int]) -> tuple[dict[int, tuple[int, int]], int]:
    """Cumulative (start_sample, end_sample) per segment, pauses included.

    Port of the v1 `assign_beat_timings` arithmetic: positions advance by
    speech + pause, so segment i+1 starts exactly one speech length + one pause
    after segment i, and the sums always agree with the master length.
    """
    spans: dict[int, tuple[int, int]] = {}
    cursor = 0
    for index, count in enumerate(samples):
        start = cursor
        cursor += count + PAUSE_SAMPLES
        spans[index] = (start, cursor)
    return spans, cursor


def concatenate_segments(
    seg_audio: list[np.ndarray],
) -> np.ndarray:
    """Concatenate segment audio with a fixed pause after each segment."""
    silence = np.zeros(PAUSE_SAMPLES, dtype=np.float32)
    chunks: list[np.ndarray] = []
    for audio in seg_audio:
        chunks.append(np.asarray(audio, dtype=np.float32).reshape(-1))
        chunks.append(silence)
    return np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)


def seconds_from_samples(samples: int) -> float:
    return round(samples * 1000 / SAMPLE_RATE) / 1000.0


def offset_segment_words(
    per_segment_words: list[list[dict]],
    spans: dict[int, tuple[int, int]],
) -> list[dict]:
    """Shift per-segment word times into master time, preserving segment order.

    Each segment's words are already ordered (they follow the script), so the
    result is a flat list in programme order. No global sort: sorting by start
    time could swap two zero-length tokens and scramble the script's wording.
    """
    offset_words: list[dict] = []
    for index, words in enumerate(per_segment_words):
        offset = spans[index][0] / SAMPLE_RATE
        for word in words:
            offset_words.append(
                {
                    "w": word["w"],
                    "s": round(offset + float(word["s"]), 3),
                    "e": round(offset + float(word["e"]), 3),
                }
            )
    return offset_words
