"""Music arranger: crossfades, ducking, accents, and the no-hard-switch gate.

Offline: fixtures are ffmpeg-generated sines in tmp_path. The envelope maths is
checked directly; end-to-end `build_music` runs are verified with the same LUFS
and 50 ms step bounds the arranger enforces on itself.
"""

from __future__ import annotations

import subprocess

import numpy as np
import pytest
import soundfile as sf

from studio import music
from studio.media import FFMPEG

SR = music.SAMPLE_RATE

DUCK = {"under_voice_db": -11, "attack": 0.12, "release": 0.4}
WORDS = [
    {"s": 3.0, "e": 4.2},
    {"s": 4.4, "e": 5.0},
    {"s": 8.0, "e": 9.0},
]
ACCENTS = [
    {"at": 13.0, "type": "swell", "dur": 0.8},
    {"at": 20.0, "type": "drop", "dur": 0.6},
]
FOUR_SECTIONS = [
    {"track": "main", "from": 0.0, "to": 6.0, "level_db": -6, "src_offset": 0.0, "fade_in": 1.2},
    {"track": "main", "from": 6.0, "to": 12.0, "level_db": 0, "src_offset": 12.0},
    {"track": "dark", "from": 12.0, "to": 18.0, "level_db": -2, "lowpass_hz": 700},
    {"track": "main", "from": 18.0, "to": 24.0, "level_db": 0, "src_offset": 40.0, "fade_out": 2.0},
]


def _tone(path, hz, db, dur=40.0):
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-f", "lavfi",
         "-i", f"sine=frequency={hz}:duration={dur},volume={db}dB",
         "-ar", str(SR), "-ac", "2", str(path)],
        check=True, capture_output=True,
    )


@pytest.fixture(scope="module")
def tracks(tmp_path_factory):
    """A 40 s main bed and a 20 s dark alternate."""
    folder = tmp_path_factory.mktemp("music_src")
    main = folder / "main.flac"
    dark = folder / "dark.flac"
    _tone(main, 220, -12)
    _tone(dark, 110, -14, dur=20.0)
    return {"main": str(main), "dark": str(dark)}


def _plan(tracks_dict, sections, crossfade=1.5, **extra):
    plan = {"tracks": tracks_dict, "sections": sections, "crossfade": crossfade}
    plan.update(extra)
    return plan


def test_output_envelope_never_steps_more_than_3db_per_50ms(tracks, tmp_path):
    """Section switches + ducking + accents, and still no hard step anywhere."""
    plan = _plan(tracks, FOUR_SECTIONS, duck=DUCK, accents=ACCENTS)
    report = music.build_music(plan, 24.0, WORDS, tmp_path / "stem.wav")
    assert report["max_step_db_per_50ms"] < music.MAX_STEP_DB_PER_50MS
    assert report["chosen_offsets"] == [{"track": "dark", "from": 12.0}]
    assert report["measured_lufs"] == pytest.approx(
        music.TARGET_STEM_LUFS, abs=music.LUFS_TOLERANCE
    )
    # the same proof, computed directly on the reconstructed envelope
    envelope = music.build_gain_envelope(
        int(24.0 * SR), music.build_duck_spans(WORDS),
        DUCK["under_voice_db"], DUCK["attack"], DUCK["release"], ACCENTS,
    )
    assert music.max_gain_step_db(envelope) < music.MAX_STEP_DB_PER_50MS


def test_duplicate_track_overlap_raises_valueerror(tracks, tmp_path):
    overlapping = [
        {"track": "main", "from": 0.0, "to": 6.0, "src_offset": 0.0},
        {"track": "main", "from": 4.0, "to": 10.0, "src_offset": 12.0},
    ]
    # overlap beyond the crossfade window: rejected as an out-of-window overlap
    with pytest.raises(ValueError, match="outside the crossfade window"):
        music.validate_plan(_plan(tracks, overlapping, crossfade=0.5), 12.0)
    # even inside the crossfade window, one track never sounds twice at once
    with pytest.raises(ValueError, match="duplicate track"):
        music.validate_plan(_plan(tracks, overlapping, crossfade=2.0), 12.0)
    # the guard sits in the build path too, before any audio work
    with pytest.raises(ValueError):
        music.build_music(_plan(tracks, overlapping, crossfade=2.0), 12.0, [],
                          tmp_path / "unused.wav")


def test_duck_spans_merge_words_with_short_gaps():
    spans = music.build_duck_spans([
        {"s": 8.0, "e": 8.5}, {"s": 1.0, "e": 1.5}, {"s": 1.65, "e": 2.2},
    ])
    assert spans == [(1.0, 2.2), (8.0, 8.5)]


def test_ducking_envelope_dips_during_words_and_recovers_in_gaps():
    total = int(10.0 * SR)
    spans = music.build_duck_spans([
        {"s": 2.0, "e": 3.0}, {"s": 3.1, "e": 4.0}, {"s": 8.0, "e": 8.5},
    ])
    assert spans == [(2.0, 4.0), (8.0, 8.5)]
    envelope = music.build_gain_envelope(total, spans, DUCK["under_voice_db"],
                                         DUCK["attack"], DUCK["release"])
    target = 10 ** (DUCK["under_voice_db"] / 20.0)
    assert envelope[int(3.0 * SR)] == pytest.approx(target, rel=0.05)  # mid-speech
    assert envelope[int(6.0 * SR)] == pytest.approx(1.0, abs=1e-6)     # long gap: 0 dB
    assert envelope[int(9.5 * SR)] == pytest.approx(1.0, abs=1e-6)     # recovered
    assert music.max_gain_step_db(envelope) < music.MAX_STEP_DB_PER_50MS


def test_ducking_lands_in_the_rendered_stem(tracks, tmp_path):
    plan = _plan(tracks, [
        {"track": "main", "from": 0.0, "to": 12.0, "level_db": 0, "src_offset": 0.0},
    ], duck=DUCK)
    out = tmp_path / "duck.wav"
    music.build_music(plan, 12.0, [{"s": 4.0, "e": 7.0}], out)

    def rms_db(t0, t1):
        data, _ = sf.read(str(out), start=int(t0 * SR), frames=int((t1 - t0) * SR))
        return 20 * np.log10(max(float(np.sqrt(np.mean(data ** 2))), 1e-12))

    gap_db = rms_db(1.0, 3.5)   # long gap, envelope at 0 dB
    span_db = rms_db(5.0, 6.5)  # mid-span, envelope at under_voice_db
    assert span_db - gap_db == pytest.approx(DUCK["under_voice_db"], abs=1.0)


def test_drop_accent_depth_and_duration():
    envelope = music.build_gain_envelope(
        int(6.0 * SR), [], 0.0, accents=[{"at": 2.0, "type": "drop", "dur": 0.6}])
    db = 20 * np.log10(np.maximum(envelope, 1e-9))
    held = db[int(2.1 * SR):int(2.5 * SR)]
    assert held.max() == pytest.approx(music.ACCENT_DROP_DB, abs=0.5)  # -24 dB floor
    assert db[int(1.0 * SR)] == pytest.approx(0.0, abs=0.1)  # untouched before lead-in
    assert db[int(3.5 * SR)] == pytest.approx(0.0, abs=0.1)  # recovered after trail-out
    window = db[int(1.0 * SR):int(4.0 * SR)]
    at_floor = float(np.count_nonzero(np.abs(window - music.ACCENT_DROP_DB) < 1.0)) / SR
    assert at_floor == pytest.approx(0.6, abs=0.1)  # held for the accent dur


def test_swell_accent_peaks_3db_above_the_bed():
    envelope = music.build_gain_envelope(
        int(4.0 * SR), [], 0.0, accents=[{"at": 1.0, "type": "swell", "dur": 1.0}])
    db = 20 * np.log10(envelope)
    assert db[int(1.2 * SR):int(1.8 * SR)].max() == pytest.approx(
        music.ACCENT_SWELL_DB, abs=0.2)
    assert db[int(0.5 * SR)] == pytest.approx(0.0, abs=0.1)
    assert db[int(3.0 * SR)] == pytest.approx(0.0, abs=0.1)


def test_low_point_offset_picks_the_quiet_region(tmp_path):
    path = tmp_path / "loud_first.flac"
    expr = (
        "0.5*sin(2*PI*440*t)*lt(t\\,5)"
        "+0.005*sin(2*PI*220*t)*between(t\\,5\\,15)"
        "+0.5*sin(2*PI*440*t)*gte(t\\,15)"
    )
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-f", "lavfi",
         "-i", f"aevalsrc={expr}|{expr}:d=30:s={SR}", "-ac", "2", str(path)],
        check=True, capture_output=True,
    )
    offset = music.find_low_point(path)
    # a fully quiet 1-s window starts anywhere in [5, 14]; the loud head is avoided
    assert 5.0 - 1e-6 <= offset <= 14.0 + 1e-6


def test_duck_ending_at_film_end_does_not_squeeze_release():
    """The last word ends 60 ms before the film end: the release is cut off,
    not compressed into 60 ms (that was an 8 dB hard switch)."""
    from studio.music import SAMPLE_RATE, build_gain_envelope, max_gain_step_db

    total = int(10.0 * SAMPLE_RATE)
    env = build_gain_envelope(total, [(2.0, 9.94)], -10.0)
    assert max_gain_step_db(env) < 3.0


def test_span_shorter_than_attack_does_not_squeeze_attack():
    from studio.music import SAMPLE_RATE, build_gain_envelope, max_gain_step_db

    total = int(5.0 * SAMPLE_RATE)
    env = build_gain_envelope(total, [(1.0, 1.03)], -12.0, attack=0.2)
    assert max_gain_step_db(env) < 3.0


def test_same_track_in_sync_crossfade_is_allowed(tracks, tmp_path):
    """Crossfading a track into a lowpassed copy of itself, reading the same
    source moment, is one continuous piece of music, not a layering."""
    in_sync = [
        {"track": "main", "from": 0.0, "to": 6.75, "src_offset": 0.0, "fade_out": 1.5},
        {"track": "main", "from": 5.25, "to": 12.0, "src_offset": 5.25,
         "lowpass_hz": 700, "fade_in": 1.5},
    ]
    music.validate_plan(_plan(tracks, in_sync, crossfade=1.5), 12.0)
    drifted = [dict(in_sync[0]), dict(in_sync[1], src_offset=9.0)]
    with pytest.raises(ValueError, match="duplicate track"):
        music.validate_plan(_plan(tracks, drifted, crossfade=1.5), 12.0)
