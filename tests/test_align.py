"""Tests for studio.voice: monotonic fixes and segment-time fuzzy matching.

Offline: synthetic words only, no models, no audio.
"""

from __future__ import annotations

import pytest

from studio.voice import align_words  # noqa: F401 - import must not load models
from studio.voice.align import (
    force_monotonic,
    is_monotonic,
    segment_times_from_words,
    snap_to_script,
)


# --- monotonic fixes -------------------------------------------------------
def test_is_monotonic_accepts_sorted_words():
    words = [
        {"w": "a", "s": 0.0, "e": 0.2},
        {"w": "b", "s": 0.3, "e": 0.5},
    ]
    assert is_monotonic(words)


def test_is_monotonic_detects_regression():
    assert not is_monotonic(
        [{"w": "a", "s": 1.0, "e": 1.2}, {"w": "b", "s": 0.5, "e": 0.9}]
    )
    assert not is_monotonic([{"w": "a", "s": 1.0, "e": 0.8}])


def test_force_monotonic_clamps_regressions():
    fixed = force_monotonic(
        [
            {"w": "b", "s": 0.5, "e": 0.4},  # end before start
            {"w": "a", "s": 0.3, "e": 0.6},  # start before previous start
        ]
    )
    assert is_monotonic(fixed)
    assert fixed[0]["s"] == pytest.approx(0.5)
    assert fixed[1]["s"] == pytest.approx(0.5)


# --- segment_times_from_words ----------------------------------------------
SEGMENTS = [
    {"id": "s1", "text": "Imagine waking up as the last person on Earth."},
    {"id": "s2", "text": "Every street is silent."},
    {"id": "s3", "text": "The air hums with nothing."},
]

WORDS = [
    {"w": "Imagine", "s": 0.0, "e": 0.5},
    {"w": "waking", "s": 0.55, "e": 0.9},
    {"w": "up", "s": 0.95, "e": 1.1},
    {"w": "as", "s": 1.15, "e": 1.3},
    {"w": "the", "s": 1.35, "e": 1.45},
    {"w": "last", "s": 1.5, "e": 1.8},
    {"w": "person", "s": 1.85, "e": 2.2},
    {"w": "on", "s": 2.25, "e": 2.35},
    {"w": "earth.", "s": 2.4, "e": 2.8},
    {"w": "Every", "s": 3.2, "e": 3.5},
    {"w": "street", "s": 3.55, "e": 3.9},
    {"w": "is", "s": 3.95, "e": 4.05},
    {"w": "silent.", "s": 4.1, "e": 4.5},
    {"w": "The", "s": 4.9, "e": 5.0},
    {"w": "air", "s": 5.05, "e": 5.3},
    {"w": "hums", "s": 5.35, "e": 5.7},
    {"w": "with", "s": 5.75, "e": 5.9},
    {"w": "nothing.", "s": 5.95, "e": 6.3},
]


def test_segment_times_span_each_segment():
    times = segment_times_from_words(SEGMENTS, WORDS)
    assert set(times) == {"s1", "s2", "s3"}
    assert times["s1"][0] == pytest.approx(0.0)
    assert times["s1"][1] == pytest.approx(2.8)  # ends at "earth."
    assert times["s2"][0] == pytest.approx(3.2)  # starts at "Every"
    assert times["s2"][1] == pytest.approx(4.5)  # ends at "silent."
    assert times["s3"][0] == pytest.approx(4.9)
    assert times["s3"][1] == pytest.approx(6.3)


def test_segment_times_are_monotonic():
    times = segment_times_from_words(SEGMENTS, WORDS)
    spans = [times[key] for key in ("s1", "s2", "s3")]
    for previous, current in zip(spans, spans[1:]):
        assert current[0] >= previous[1] - 1e-9


def test_segment_times_tolerate_case_and_punctuation():
    # Whisper's transcript differs in case and punctuation from the script.
    words = [
        {"w": "HELLO,", "s": 0.0, "e": 0.4},
        {"w": "world!", "s": 0.5, "e": 0.9},
        {"w": "Goodnight", "s": 1.5, "e": 2.0},
        {"w": "moon", "s": 2.1, "e": 2.5},
    ]
    segments = [
        {"id": "a", "text": "Hello, World!"},
        {"id": "b", "text": "goodnight MOON"},
    ]
    times = segment_times_from_words(segments, words)
    assert times["a"] == (pytest.approx(0.0), pytest.approx(0.9))
    assert times["b"] == (pytest.approx(1.5), pytest.approx(2.5))


def test_segment_times_tolerate_thousands_separator_tokens():
    # Script says "4,000"; the transcript heard "4,000" as one token.
    words = [
        {"w": "over", "s": 0.0, "e": 0.3},
        {"w": "4,000", "s": 0.4, "e": 0.8},
        {"w": "metres", "s": 0.9, "e": 1.4},
    ]
    segments = [{"id": "x", "text": "Over 4,000 metres"}]
    times = segment_times_from_words(segments, words)
    assert times["x"] == (pytest.approx(0.0), pytest.approx(1.4))


def test_segment_times_tolerate_missing_words():
    # "street" was mumbled and never transcribed; the span still brackets s2.
    words = [w for w in WORDS if w["w"] != "street"]
    times = segment_times_from_words(SEGMENTS, words)
    assert times["s2"] == (pytest.approx(3.2), pytest.approx(4.5))


def test_segment_times_handle_count_mismatch_within_15_percent():
    # One script word in ten unheard: still within the old +-15% tolerance.
    text = " ".join(f"word{i}" for i in range(10))
    words = [
        {"w": f"word{i}", "s": i * 0.5, "e": i * 0.5 + 0.4} for i in range(9)
    ]
    times = segment_times_from_words([{"id": "seg", "text": text}], words)
    assert times["seg"] == (pytest.approx(0.0), pytest.approx(4.4))


def test_segment_times_zero_width_span_when_nothing_matches():
    words = [
        {"w": "known", "s": 0.0, "e": 0.5},
    ]
    segments = [
        {"id": "ok", "text": "known"},
        {"id": "ghost", "text": "zzz qqq"},
    ]
    times = segment_times_from_words(segments, words)
    assert times["ok"] == (pytest.approx(0.0), pytest.approx(0.5))
    # The unmatched segment collapses to the previous end, never regresses.
    assert times["ghost"] == (pytest.approx(0.5), pytest.approx(0.5))


def test_segment_times_empty_segments():
    assert segment_times_from_words([], WORDS) == {}


# --- snap_to_script --------------------------------------------------------
MISHEARD = [
    {"w": "It's", "s": 0.0, "e": 0.2},
    {"w": "dinner", "s": 0.2, "e": 0.5},
    {"w": "never", "s": 0.5, "e": 0.8},
    {"w": "sees", "s": 0.8, "e": 1.0},
    {"w": "it", "s": 1.0, "e": 1.1},
    {"w": "coming", "s": 1.1, "e": 1.5},
]


def test_snap_to_script_keeps_script_spelling():
    snapped = snap_to_script(MISHEARD, "Its dinner never sees it coming.")
    assert [word["w"] for word in snapped] == [
        "Its",
        "dinner",
        "never",
        "sees",
        "it",
        "coming.",
    ]
    # Punctuation and apostrophes are the script's, not the transcript's.
    assert "It's" not in [word["w"] for word in snapped]


def test_snap_to_script_times_come_from_the_transcript():
    snapped = snap_to_script(MISHEARD, "Its dinner never sees it coming.")
    assert len(snapped) == 6
    assert snapped[0]["s"] == pytest.approx(0.0)
    assert snapped[0]["e"] == pytest.approx(0.2)
    assert snapped[-1]["s"] == pytest.approx(1.1)
    assert snapped[-1]["e"] == pytest.approx(1.5)


def test_snap_to_script_output_is_monotonic_and_non_overlapping():
    snapped = snap_to_script(MISHEARD, "Its dinner never sees it coming.")
    assert is_monotonic(snapped)
    for previous, current in zip(snapped, snapped[1:]):
        assert current["s"] >= previous["e"] - 1e-9


def test_snap_to_script_interpolates_a_missing_word():
    # Whisper dropped "never": it must still appear, with a time between its
    # neighbours, and the whole run must stay monotonic.
    heard = [word for word in MISHEARD if word["w"] != "never"]
    snapped = snap_to_script(heard, "Its dinner never sees it coming.")
    assert [word["w"] for word in snapped] == [
        "Its",
        "dinner",
        "never",
        "sees",
        "it",
        "coming.",
    ]
    interpolated = snapped[2]
    assert snapped[1]["e"] - 1e-6 <= interpolated["s"] <= snapped[3]["s"] + 1e-6
    assert interpolated["e"] > interpolated["s"]
    assert is_monotonic(snapped)


def test_snap_to_script_handles_a_split_whisper_token():
    # Whisper wrote "it's" as two tokens; the script has one "Its".
    heard = [
        {"w": "It", "s": 0.0, "e": 0.1},
        {"w": "'s", "s": 0.1, "e": 0.2},
        {"w": "dinner.", "s": 0.2, "e": 0.6},
    ]
    snapped = snap_to_script(heard, "Its dinner.")
    assert [word["w"] for word in snapped] == ["Its", "dinner."]
    assert is_monotonic(snapped)


def test_snap_to_script_covers_every_script_token_in_order():
    script = "The turbine spins at three thousand, six hundred and eighty two metres."
    snapped = snap_to_script(MISHEARD, script)
    assert [word["w"] for word in snapped] == script.split()


def test_snap_to_script_with_no_transcript_still_times_the_script():
    snapped = snap_to_script([], "Its dinner never sees it.")
    assert [word["w"] for word in snapped] == "Its dinner never sees it.".split()
    assert is_monotonic(snapped)


def test_snap_to_script_empty_script():
    assert snap_to_script(MISHEARD, "") == []
    assert snap_to_script(MISHEARD, "   ") == []


# --- VoiceResult wiring ----------------------------------------------------
def test_voice_result_raw_words_defaults_to_empty():
    from pathlib import Path

    from studio.voice.base import VoiceResult

    result = VoiceResult(wav=Path("voice.wav"), words=[], duration=0.0)
    assert result.raw_words == []


def test_offset_segment_words_keeps_script_order():
    from studio.voice.base import SAMPLE_RATE, offset_segment_words

    per_segment = [
        [{"w": "first", "s": 0.0, "e": 0.2}, {"w": "second", "s": 0.2, "e": 0.4}],
        [{"w": "third", "s": 0.0, "e": 0.3}],
    ]
    spans = {0: (0, int(0.5 * SAMPLE_RATE)), 1: (int(1.0 * SAMPLE_RATE), 0)}
    words = offset_segment_words(per_segment, spans)
    assert [word["w"] for word in words] == ["first", "second", "third"]
    assert words[2]["s"] == pytest.approx(1.0)
    assert words[2]["e"] == pytest.approx(1.3)


def test_snap_segments_prints_script_and_keeps_each_segment_apart():
    from studio.voice.own_recording import _snap_segments

    segments = [
        {"id": "s1", "text": "Imagine waking up as the last person on Earth."},
        {"id": "s2", "text": "Every street is silent."},
    ]
    heard = [
        {"w": "Imagine", "s": 0.0, "e": 0.5},
        {"w": "waking", "s": 0.55, "e": 0.9},
        {"w": "up", "s": 0.95, "e": 1.1},
        {"w": "as", "s": 1.15, "e": 1.3},
        {"w": "the", "s": 1.35, "e": 1.45},
        {"w": "last", "s": 1.5, "e": 1.8},
        {"w": "person", "s": 1.85, "e": 2.2},
        {"w": "on", "s": 2.25, "e": 2.35},
        {"w": "earth.", "s": 2.4, "e": 2.8},
        {"w": "Every", "s": 3.2, "e": 3.5},
        {"w": "street", "s": 3.55, "e": 3.9},
        {"w": "is", "s": 3.95, "e": 4.05},
        {"w": "silent.", "s": 4.1, "e": 4.5},
    ]
    snapped = _snap_segments(segments, heard)
    assert [word["w"] for word in snapped] == (
        "Imagine waking up as the last person on Earth. "
        "Every street is silent."
    ).split()
    assert is_monotonic(snapped)
