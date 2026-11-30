"""Kokoro-mlx voice provider: TTS on Apple Silicon, per line or per paragraph.

Two synthesis modes:

- `mode="line"` speaks each script segment in its own Kokoro call and joins them
  with a fixed `PAUSE_SECONDS` of silence. Every pause is identical, which is
  what made the pilot's narration sound metronomic.
- `mode="paragraph"` speaks consecutive segments that share a `"block"` key in
  one call, so Kokoro keeps its own intonation across the sentence run, and the
  pause between blocks is chosen per block from the punctuation that ends it.

The kokoro import happens lazily inside `synthesize` so the rest of the studio
package (and every test) runs without the `kokoro` extra installed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from ..pronounce import spoken_text
from .align import align_words, snap_to_script
from .base import (
    SAMPLE_RATE,
    Segment,
    VoiceResult,
    align_to_onset,
    assign_segment_times,
    concatenate_segments,
    offset_segment_words,
    pause_after_text,
    seconds_from_samples,
    silence,
    trim_and_measure,
    write_wav,
)

MODES = ("line", "paragraph")
Aligner = Callable[[Path, str], list[dict]]


def _block_key(segment: Segment) -> str | None:
    """The segment's block key, or None when it must stand alone."""
    key = segment.get("block")
    if key is None:
        return None
    key = str(key).strip()
    return key or None


def group_blocks(segments: Sequence[Segment]) -> list[list[int]]:
    """Indices of segments grouped into synthesis blocks, in script order.

    Consecutive segments sharing a non-empty `"block"` key form one block; a
    segment without a key is its own block, even when its neighbours have none.
    """
    blocks: list[list[int]] = []
    previous_key: str | None = None
    for index, segment in enumerate(segments):
        key = _block_key(segment)
        if key is not None and previous_key == key:
            blocks[-1].append(index)
        else:
            blocks.append([index])
        previous_key = key
    return blocks


def _token_count(text: str) -> int:
    return len([token for token in str(text or "").split() if token.strip()])


class KokoroProvider:
    name = "kokoro"

    def __init__(
        self,
        voice: str = "af_heart",
        speed: float = 1.0,
        mode: str = "line",
        tts: object | None = None,
        align: Aligner | None = None,
        pronunciations: dict | None = None,
    ) -> None:
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
        self.voice = voice
        self.speed = speed
        self.mode = mode
        # Spoken-text overrides (studio/pronounce.py): applied to what Kokoro
        # hears, never to the script text the captions and aligner use.
        self.pronunciations = pronunciations or {}
        # Test seam: an object with `generate(text, voice=, speed=, sample_rate=)`
        # returning `{"audio": samples}`. Production passes nothing and loads
        # kokoro-mlx lazily, which keeps the model out of the import path.
        self._tts = tts
        # Test seam for the second half of the same problem: word alignment runs
        # faster-whisper, so tests inject deterministic timings instead.
        self._align: Aligner = align if align is not None else align_words

    # --- entry point -------------------------------------------------------
    def synthesize(self, segments: list[Segment], out_dir: Path) -> VoiceResult:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        tts = self._engine()
        if self.mode == "paragraph":
            return self._synthesize_paragraphs(segments, out_dir, tts)
        return self._synthesize_lines(segments, out_dir, tts)

    def _engine(self):
        if self._tts is not None:
            return self._tts
        from kokoro_mlx import KokoroTTS

        return KokoroTTS.from_pretrained()

    def _speak(self, tts, text: str) -> np.ndarray:
        result = tts.generate(
            spoken_text(text, self.pronunciations, self.name),
            voice=self.voice,
            speed=self.speed,
            sample_rate=SAMPLE_RATE,
        )
        return np.asarray(result.audio, dtype=np.float32).reshape(-1)

    # --- mode: one call per line (v1 behaviour) ----------------------------
    def _synthesize_lines(
        self, segments: list[Segment], out_dir: Path, tts
    ) -> VoiceResult:
        seg_audio: list[np.ndarray] = []
        per_seg_words: list[list[dict]] = []
        per_seg_raw: list[list[dict]] = []
        for index, segment in enumerate(segments):
            text = str(segment.get("text", ""))
            spoken = self._speak(tts, text)
            audio, onset = trim_and_measure(spoken)
            seg_path = out_dir / f"seg_{index:03d}.wav"
            write_wav(seg_path, audio)
            seg_audio.append(audio)
            raw = align_to_onset(self._align(seg_path, text), onset)
            per_seg_raw.append(raw)
            # Whisper supplies the clock; the script supplies the words.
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

        return VoiceResult(
            wav=wav_path,
            words=offset_segment_words(per_seg_words, spans),
            duration=master.shape[0] / SAMPLE_RATE,
            segment_times=segment_times,
            raw_words=offset_segment_words(per_seg_raw, spans),
        )

    # --- mode: one call per paragraph block --------------------------------
    def _synthesize_paragraphs(
        self, segments: list[Segment], out_dir: Path, tts
    ) -> VoiceResult:
        blocks = group_blocks(segments)
        chunks: list[np.ndarray] = []
        block_infos: list[dict] = []
        per_seg_words: list[list[dict]] = [[] for _ in segments]
        segment_times: dict[str, tuple[float, float]] = {}
        raw_words: list[dict] = []
        cursor = 0  # samples written so far, master time

        for block_index, indices in enumerate(blocks):
            texts = [str(segments[index].get("text", "")) for index in indices]
            text = " ".join(part for part in texts if part.strip())
            spoken = self._speak(tts, text)
            audio, onset = trim_and_measure(spoken)
            chunk_path = out_dir / f"block_{block_index:03d}.wav"
            write_wav(chunk_path, audio)

            offset = cursor / SAMPLE_RATE
            raw = align_to_onset(self._align(chunk_path, text), onset)
            snapped = snap_to_script(raw, text)
            raw_words.extend(
                {
                    "w": word["w"],
                    "s": round(offset + float(word["s"]), 3),
                    "e": round(offset + float(word["e"]), 3),
                }
                for word in raw
            )
            self._split_block_words(
                segments, indices, snapped, offset, per_seg_words, segment_times
            )

            block_infos.append(
                {
                    "id": _block_key(segments[indices[0]]) or f"block_{block_index}",
                    "start": seconds_from_samples(cursor),
                    "end": seconds_from_samples(cursor + len(audio)),
                }
            )
            chunks.append(audio)
            cursor += len(audio)
            gap = self._gap_after(blocks, block_index, segments, texts)
            chunks.append(silence(gap))
            cursor += int(round(gap * SAMPLE_RATE))

        master = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
        wav_path = write_wav(out_dir / "voice.wav", master)

        words = [word for entries in per_seg_words for word in entries]
        return VoiceResult(
            wav=wav_path,
            words=words,
            duration=master.shape[0] / SAMPLE_RATE,
            segment_times=segment_times,
            raw_words=raw_words,
            blocks=block_infos,
        )

    def _split_block_words(
        self,
        segments: Sequence[Segment],
        indices: Sequence[int],
        snapped: list[dict],
        offset: float,
        per_seg_words: list[list[dict]],
        segment_times: dict[str, tuple[float, float]],
    ) -> None:
        """Distribute a block's snapped words onto its segments, in order.

        `snap_to_script` returns one word per script token of the block, and the
        block's text is the segments' texts joined by spaces, so each segment
        takes the next `len(text.split())` words. A segment's span is its first
        word's start to its last word's end: the pause after a sentence belongs
        to no segment, so the timeline can start the next visual there.
        """
        cursor = 0
        previous_end = offset
        for index in indices:
            text = str(segments[index].get("text", ""))
            count = _token_count(text)
            slice_ = snapped[cursor : cursor + count]
            cursor += count

            words = [
                {
                    "w": word["w"],
                    "s": round(offset + float(word["s"]), 3),
                    "e": round(offset + float(word["e"]), 3),
                }
                for word in slice_
            ]
            per_seg_words[index] = words

            if words:
                span = (words[0]["s"], words[-1]["e"])
            else:
                span = (round(previous_end, 3), round(previous_end, 3))
            segment_times[str(segments[index].get("id", index))] = span
            previous_end = span[1]

    def _gap_after(
        self,
        blocks: Sequence[Sequence[int]],
        block_index: int,
        segments: Sequence[Segment],
        texts: Sequence[str],
    ) -> float:
        """Silence after block `block_index`.

        A `pause_before` on the first segment of the *next* block wins, because
        it is the more specific instruction; otherwise the pause follows the
        punctuation that ends this block, with this block's `pause_after` on its
        final segment as the override.
        """
        if block_index + 1 < len(blocks):
            following = segments[blocks[block_index + 1][0]]
            override_before = following.get("pause_before")
            if override_before is not None:
                return max(0.0, float(override_before))

        last_index = blocks[block_index][-1]
        override_after = segments[last_index].get("pause_after")
        return pause_after_text(texts[-1] if texts else "", override_after)
