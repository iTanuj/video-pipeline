"""Own-recording voice provider: the user recorded the narration themselves.

The recording is converted to the 24 kHz mono master with ffmpeg, aligned as a
whole file, and segment boundaries are recovered by matching the script's
segments against the transcript (sequential fuzzy word matching).

Captions must print the script, not the transcript, so each segment's words are
re-timed with `snap_to_script` against that segment's own text.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from ..media import FFMPEG
from .align import align_words, segment_times_from_words, snap_to_script
from .base import SAMPLE_RATE, Segment, VoiceResult, read_audio, write_wav


def _snap_segments(
    segments: list[Segment], words: list[dict]
) -> list[dict]:
    """Script-spelled words per segment, in programme order.

    The whole-file transcript is sliced at each segment's measured span with
    `segment_times_from_words` and snapped to that segment's own text. A word
    belongs to the segment containing its start, so nothing is counted twice.
    A segment with no matched words still gets its script tokens, anchored at
    that segment's measured position rather than at zero.
    """
    times = segment_times_from_words(segments, words)
    snapped: list[dict] = []
    previous_end = 0.0
    for index, segment in enumerate(segments):
        seg_id = str(segment.get("id", index))
        start, end = times.get(seg_id, (previous_end, previous_end))
        chunk = [
            word for word in words if start - 1e-9 <= word["s"] < end + 1e-9
        ]
        seg_words = snap_to_script(chunk, str(segment.get("text", "")))
        if not chunk:
            # Nothing heard here: the interpolation starts at 0, so move it to
            # where the segment actually sits.
            for word in seg_words:
                word["s"] = round(word["s"] + start, 3)
                word["e"] = round(word["e"] + start, 3)
        snapped.extend(seg_words)
        previous_end = end
    return snapped


class OwnRecordingProvider:
    name = "own"

    def __init__(self, audio: Path) -> None:
        self.audio = Path(audio)
        if not self.audio.is_file():
            raise FileNotFoundError(f"recording not found: {self.audio}")

    def synthesize(self, segments: list[Segment], out_dir: Path) -> VoiceResult:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        wav_path = out_dir / "voice.wav"
        proc = subprocess.run(
            [
                FFMPEG,
                "-y",
                "-v",
                "error",
                "-i",
                str(self.audio),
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
            raise RuntimeError(f"ffmpeg failed converting {self.audio}:\n{proc.stderr[-1500:]}")

        raw_words = align_words(wav_path)

        audio, rate = read_audio(wav_path)
        if rate != SAMPLE_RATE:
            raise RuntimeError(f"converted wav is {rate} Hz, expected {SAMPLE_RATE} Hz")

        segment_times = segment_times_from_words(segments, raw_words)
        return VoiceResult(
            wav=wav_path,
            words=_snap_segments(segments, raw_words),
            duration=audio.shape[0] / SAMPLE_RATE,
            segment_times=segment_times,
            raw_words=raw_words,
        )
