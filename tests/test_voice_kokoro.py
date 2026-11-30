"""Kokoro paragraph mode: block grouping, variable pauses, segment spans.

Offline: the TTS engine and the word aligner are both injected. A fake engine
returns a short tone whose length scales with the text, and a fake aligner
returns evenly spaced word timings, so every assertion is about the provider's
own arithmetic rather than a model.
"""

from __future__ import annotations

import numpy as np
import pytest

from studio.voice.base import (
    ONSET_TOLERANCE_SECONDS,
    SAMPLE_RATE,
    TRIM_PAD_SECONDS,
    VoiceResult,
    audio_onset,
    pause_after_text,
    read_audio,
)
from studio.voice.kokoro import KokoroProvider, group_blocks


class FakeTTS:
    """Minimal stand-in for KokoroTTS: 0.1 s per character of audio."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def generate(self, text: str, **kwargs):
        self.calls.append(text)
        seconds = max(0.2, 0.1 * len(text))
        audio = np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)

        class _Result:
            pass

        result = _Result()
        result.audio = audio
        return result


def fake_align(path, text):
    """Evenly spaced timings for every token in `text` (0.2 s words)."""
    tokens = str(text).split()
    return [
        {"w": token, "s": round(index * 0.2, 3), "e": round(index * 0.2 + 0.18, 3)}
        for index, token in enumerate(tokens)
    ]


def provider(mode: str = "paragraph") -> tuple[KokoroProvider, FakeTTS]:
    tts = FakeTTS()
    return KokoroProvider(mode=mode, tts=tts, align=fake_align), tts


def segments_with_blocks() -> list[dict]:
    return [
        {"id": "L01", "text": "One two three.", "block": "A"},
        {"id": "L02", "text": "Four five six.", "block": "A"},
        {"id": "L03", "text": "Seven eight nine!", "block": "B"},
        {"id": "L04", "text": "Ten eleven."},
        {"id": "L05", "text": "Twelve, thirteen.", "block": "C"},
    ]


def test_group_blocks_joins_consecutive_shared_keys():
    blocks = group_blocks(segments_with_blocks())
    assert blocks == [[0, 1], [2], [3], [4]]


def test_group_blocks_own_key_per_segment_when_absent():
    segments = [{"id": str(i), "text": "one two"} for i in range(3)]
    assert group_blocks(segments) == [[0], [1], [2]]


def test_group_blocks_does_not_join_across_a_gap():
    segments = [
        {"id": "a", "text": "one", "block": "X"},
        {"id": "b", "text": "two"},
        {"id": "c", "text": "three", "block": "X"},
    ]
    assert group_blocks(segments) == [[0], [1], [2]]


def test_empty_block_key_is_treated_as_absent():
    segments = [
        {"id": "a", "text": "one", "block": "  "},
        {"id": "b", "text": "two", "block": ""},
    ]
    assert group_blocks(segments) == [[0], [1]]


def test_paragraph_mode_makes_one_tts_call_per_block(tmp_path):
    provider_, tts = provider()
    provider_.synthesize(segments_with_blocks(), tmp_path)
    assert tts.calls == [
        "One two three. Four five six.",
        "Seven eight nine!",
        "Ten eleven.",
        "Twelve, thirteen.",
    ]


def test_line_mode_keeps_one_call_per_segment(tmp_path):
    provider_, tts = provider("line")
    provider_.synthesize(segments_with_blocks(), tmp_path)
    assert len(tts.calls) == 5
    assert tts.calls[0] == "One two three."


def test_bad_mode_is_rejected():
    with pytest.raises(ValueError):
        KokoroProvider(mode="sentence")


def test_pause_after_text_uses_punctuation():
    assert pause_after_text("the end.") == pytest.approx(0.4)
    assert pause_after_text("why?") == pytest.approx(0.45)
    assert pause_after_text("stop!") == pytest.approx(0.45)
    assert pause_after_text("lost…") == pytest.approx(0.5)
    assert pause_after_text("and, more,") == pytest.approx(0.25)
    assert pause_after_text("no punctuation") == pytest.approx(0.3)


def test_pause_override_wins_and_clamps():
    assert pause_after_text("the end.", override=1.5) == pytest.approx(1.5)
    assert pause_after_text("the end.", override=-2) == pytest.approx(0.0)


def test_pause_looks_through_trailing_quotes():
    assert pause_after_text('He said "go!".') == pytest.approx(0.4)
    assert pause_after_text("(done)") == pytest.approx(0.3)


def test_blocks_are_reported_in_programme_order(tmp_path):
    provider_, _ = provider()
    result = provider_.synthesize(segments_with_blocks(), tmp_path)
    assert [block["id"] for block in result.blocks] == ["A", "B", "block_2", "C"]
    assert result.blocks[0]["start"] == 0.0
    for earlier, later in zip(result.blocks, result.blocks[1:]):
        assert later["start"] >= earlier["end"]


def test_block_pause_follows_punctuation(tmp_path):
    """A comma block is followed by a shorter gap than a full-stop block."""
    provider_, _ = provider()
    segments = [
        {"id": "a", "text": "one,", "block": "X"},
        {"id": "b", "text": "two."},
    ]
    result = provider_.synthesize(segments, tmp_path)
    comma_gap = result.blocks[1]["start"] - result.blocks[0]["end"]
    assert comma_gap == pytest.approx(0.25, abs=1e-3)


def test_pause_before_overrides_the_previous_block(tmp_path):
    provider_, _ = provider()
    segments = [
        {"id": "a", "text": "one."},
        {"id": "b", "text": "two.", "pause_before": 0.9},
    ]
    result = provider_.synthesize(segments, tmp_path)
    gap = result.blocks[1]["start"] - result.blocks[0]["end"]
    assert gap == pytest.approx(0.9, abs=1e-3)


def test_pause_after_override_on_a_block(tmp_path):
    provider_, _ = provider()
    segments = [{"id": "a", "text": "one.", "pause_after": 1.2}, {"id": "b", "text": "two."}]
    result = provider_.synthesize(segments, tmp_path)
    assert result.blocks[1]["start"] - result.blocks[0]["end"] == pytest.approx(1.2, abs=1e-3)


def test_every_segment_id_has_a_span(tmp_path):
    provider_, _ = provider()
    segments = segments_with_blocks()
    result = provider_.synthesize(segments, tmp_path)
    assert set(result.segment_times) == {segment["id"] for segment in segments}


def test_segment_spans_are_monotonic_and_non_empty(tmp_path):
    provider_, _ = provider()
    result = provider_.synthesize(segments_with_blocks(), tmp_path)
    spans = [result.segment_times[segment["id"]] for segment in segments_with_blocks()]
    for start, end in spans:
        assert end >= start
    for earlier, later in zip(spans, spans[1:]):
        assert later[0] >= earlier[0]


def test_segment_spans_stay_inside_their_block(tmp_path):
    provider_, _ = provider()
    segments = segments_with_blocks()
    result = provider_.synthesize(segments, tmp_path)
    block_of = {"L01": 0, "L02": 0, "L03": 1, "L04": 2, "L05": 3}
    for segment in segments:
        start, end = result.segment_times[segment["id"]]
        block = result.blocks[block_of[segment["id"]]]
        assert block["start"] - 1e-6 <= start <= block["end"] + 1e-6
        assert block["start"] - 1e-6 <= end <= block["end"] + 1e-6


def test_words_cover_every_script_token_once(tmp_path):
    provider_, _ = provider()
    segments = segments_with_blocks()
    result = provider_.synthesize(segments, tmp_path)
    script_tokens = " ".join(segment["text"] for segment in segments).split()
    assert [word["w"] for word in result.words] == script_tokens


def test_words_are_monotonic(tmp_path):
    provider_, _ = provider()
    result = provider_.synthesize(segments_with_blocks(), tmp_path)
    starts = [word["s"] for word in result.words]
    assert starts == sorted(starts)
    for word in result.words:
        assert word["e"] >= word["s"]


def test_words_are_offset_by_their_block_start(tmp_path):
    """The second block's words sit after the first block plus its pause."""
    provider_, _ = provider()
    result = provider_.synthesize(segments_with_blocks(), tmp_path)
    block = result.blocks[1]
    words = [word for word in result.words if word["w"] in {"Seven", "eight", "nine!"}]
    assert words[0]["s"] >= block["start"]
    assert words[-1]["e"] <= block["end"]


def test_output_wav_length_matches_duration(tmp_path):
    provider_, _ = provider()
    result = provider_.synthesize(segments_with_blocks(), tmp_path)
    assert result.wav.exists()
    from studio.voice.base import read_audio

    audio, rate = read_audio(result.wav)
    assert rate == SAMPLE_RATE
    assert len(audio) / rate == pytest.approx(result.duration, abs=0.01)


def test_raw_words_are_populated(tmp_path):
    provider_, _ = provider()
    result = provider_.synthesize(segments_with_blocks(), tmp_path)
    assert result.raw_words


def test_line_mode_reports_no_blocks(tmp_path):
    provider_, _ = provider("line")
    result = provider_.synthesize(segments_with_blocks(), tmp_path)
    assert result.blocks == []
    assert isinstance(result, VoiceResult)


def test_long_single_segment_block_keeps_all_words(tmp_path):
    provider_, _ = provider()
    text = " ".join(["word"] * 40)
    result = provider_.synthesize([{"id": "L1", "text": text, "block": "A"}], tmp_path)
    assert len(result.words) == 40
    assert len(result.blocks) == 1


# --- leading-silence trimming (review N1) -----------------------------------
LEAD_PAD_SECONDS = 0.35
TAIL_PAD_SECONDS = 0.4


def _tone(seconds: float, amplitude: float = 0.3) -> np.ndarray:
    times = np.arange(int(round(seconds * SAMPLE_RATE))) / SAMPLE_RATE
    return (amplitude * np.sin(2 * np.pi * 220.0 * times)).astype(np.float32)


class PaddedTTS:
    """A TTS that pads every utterance the way Kokoro does: silence either side."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def generate(self, text: str, **kwargs):
        self.calls.append(text)
        speech = _tone(max(0.3, 0.08 * len(text)))
        pad_lead = np.zeros(int(LEAD_PAD_SECONDS * SAMPLE_RATE), dtype=np.float32)
        pad_tail = np.zeros(int(TAIL_PAD_SECONDS * SAMPLE_RATE), dtype=np.float32)
        audio = np.concatenate([pad_lead, speech, pad_tail])

        class _Result:
            pass

        result = _Result()
        result.audio = audio
        return result


def padded_align(path, text):
    """An aligner that measured the *untrimmed* file: every word is 0.35 s late."""
    tokens = str(text).split()
    return [
        {
            "w": token,
            "s": round(LEAD_PAD_SECONDS + index * 0.2, 3),
            "e": round(LEAD_PAD_SECONDS + index * 0.2 + 0.18, 3),
        }
        for index, token in enumerate(tokens)
    ]


def padded_provider() -> tuple[KokoroProvider, PaddedTTS]:
    tts = PaddedTTS()
    return KokoroProvider(mode="paragraph", tts=tts, align=padded_align), tts


def test_leading_silence_is_trimmed_before_concatenation(tmp_path):
    provider_, _ = padded_provider()
    result = provider_.synthesize([{"id": "L1", "text": "One two three.", "block": "A"}], tmp_path)
    audio, rate = read_audio(result.wav)
    onset = audio_onset(audio)
    assert onset is not None
    # 1.12 s of speech + 2 x 30 ms pad, then the one join pause after the block.
    spoken = 1.12 + 2 * TRIM_PAD_SECONDS
    expected = spoken + pause_after_text("One two three.")
    assert len(audio) / rate == pytest.approx(expected, abs=0.02)
    assert onset == pytest.approx(TRIM_PAD_SECONDS, abs=0.02)


def test_first_word_lands_on_the_audio_onset(tmp_path):
    """The drift the review measured: words 0.35 s ahead of the voice."""
    provider_, _ = padded_provider()
    result = provider_.synthesize([{"id": "L1", "text": "One two three.", "block": "A"}], tmp_path)
    audio, _rate = read_audio(result.wav)
    onset = audio_onset(audio)
    assert onset is not None
    assert result.words[0]["s"] - onset == pytest.approx(0.0, abs=ONSET_TOLERANCE_SECONDS)


def test_trailing_silence_does_not_widen_the_block_join(tmp_path):
    provider_, _ = padded_provider()
    segments = [
        {"id": "a", "text": "one two.", "block": "A"},
        {"id": "b", "text": "three four.", "block": "B"},
    ]
    result = provider_.synthesize(segments, tmp_path)
    gap = result.blocks[1]["start"] - result.blocks[0]["end"]
    assert gap == pytest.approx(pause_after_text("one two."), abs=1e-3)


def test_silent_engine_output_is_left_alone(tmp_path):
    """A fixture with no audible frame at all must not be trimmed to nothing."""
    provider_, _ = provider()
    result = provider_.synthesize(segments_with_blocks(), tmp_path)
    assert result.duration > 0
    assert result.words


def test_aligner_disagreeing_with_the_audio_raises(tmp_path):
    tts = PaddedTTS()
    provider_ = KokoroProvider(mode="paragraph", tts=tts, align=lambda path, text: [
        {"w": token, "s": 3.0 + index, "e": 3.1 + index}
        for index, token in enumerate(str(text).split())
    ])
    with pytest.raises(RuntimeError, match="disagree"):
        provider_.synthesize([{"id": "L1", "text": "one two", "block": "A"}], tmp_path)
