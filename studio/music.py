"""Reusable music arranger: builds the music stem from a declarative plan.

Replaces the per-video hard-coded gain-step script (`assets/music/build_music.py`)
whose `if(lt(t,…))` expressions switch levels instantly: mid-phrase entries at
full level, a hard cut to the dark alternate, the same track layered twice out
of sync for a "build", and no music under the end card.

The plan lives in the timeline as an additive `music_plan` key (see the module
docstring of this file for the full example). Pipeline:

1. validate the plan (overlap rules, accents, ranges);
2. per section: ffmpeg `atrim` from `src_offset`, optional `lowpass`, `volume`
   in dB, equal-power `afade` in/out, placed on the programme timeline;
3. mix the overlapping section stems (`amix`, no normalisation) — adjacent
   sections overlap only by the crossfade window, both sides use the qsin
   curve so the sum is constant-power;
4. phrase-aware entry: a section whose `src_offset` is null picks the offset
   in [0, 30] s whose 1-s RMS window of the source is lowest;
5. ducking + accents: voice word spans merge gaps < 0.25 s, the gain envelope
   moves with attack/release smoothing, accents add a dip to -24 dB or a
   +3 dB swell; the envelope is applied on decoded float32 samples;
6. normalise the finished stem to -20 LUFS (measured with ffmpeg ebur128),
   write 48 kHz stereo WAV, and verify the max instantaneous gain step is
   < 3 dB per 50 ms everywhere (a hard switch would trip it).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import numpy as np

from .media import FFMPEG, FFPROBE, run_ffmpeg

# --- constants ----------------------------------------------------------------
SAMPLE_RATE = 48_000
CHANNELS = 2
TARGET_STEM_LUFS = -20.0
LUFS_TOLERANCE = 1.0
CROSSFADE_DEFAULT = 1.5
MIN_FADE = 0.3          # never an instant edge, even at the very start/end
DUCK_MERGE_GAP = 0.25
DUCK_ATTACK_DEFAULT = 0.12
DUCK_RELEASE_DEFAULT = 0.4
ACCENT_DROP_DB = -24.0
ACCENT_SWELL_DB = 3.0
MAX_STEP_DB_PER_50MS = 3.0   # the no-hard-switch proof bound
STEP_WINDOW_MS = 50
LOWPOINT_SEARCH_MAX = 30.0
LOWPOINT_WINDOW = 1.0
LOWPOINT_STRIDE = 0.1

ACCENT_TYPES = ("drop", "swell")


# --- plan validation ------------------------------------------------------------
def validate_plan(plan: dict, duration: float) -> list[dict]:
    """Validate a music plan, returning normalised section dicts.

    Raises ValueError on unknown track names, bad ranges, sections that overlap
    outside the crossfade window, and two copies of one track sounding at once.
    """
    tracks: dict = plan.get("tracks") or {}
    sections = plan.get("sections") or []
    if not tracks:
        raise ValueError("music plan has no tracks")
    if not sections:
        raise ValueError("music plan has no sections")
    crossfade = float(plan.get("crossfade", CROSSFADE_DEFAULT))

    normalised: list[dict] = []
    for i, sec in enumerate(sections):
        name = sec.get("track")
        if name not in tracks:
            raise ValueError(f"section {i}: unknown track {name!r}")
        start = float(sec["from"])
        end = float(sec["to"])
        if not (0.0 <= start < end <= duration + 1e-6):
            raise ValueError(
                f"section {i} ({name}): bad range [{start}, {end}] for duration {duration}"
            )
        normalised.append(
            {
                "track": name,
                "from": start,
                "to": end,
                "level_db": float(sec.get("level_db", 0.0)),
                "src_offset": sec.get("src_offset"),
                "fade_in": sec.get("fade_in"),
                "fade_out": sec.get("fade_out"),
                "lowpass_hz": sec.get("lowpass_hz"),
            }
        )

    normalised.sort(key=lambda s: (s["from"], s["to"]))
    for a, b in zip(normalised, normalised[1:]):
        overlap = a["to"] - b["from"]
        if overlap > crossfade + 1e-6:
            raise ValueError(
                f"sections {a['track']}[{a['from']},{a['to']}] and "
                f"{b['track']}[{b['from']},{b['to']}] overlap by {overlap:.3f}s "
                f"outside the crossfade window ({crossfade}s)"
            )
        if a["track"] == b["track"] and overlap > 1e-6 and not _in_sync(a, b):
            raise ValueError(
                f"duplicate track {a['track']!r} sounding at once "
                f"(overlap {overlap:.3f}s outside a crossfade)"
            )
    return normalised


def _in_sync(a: dict, b: dict) -> bool:
    """Two sections of one track may overlap (a crossfade, e.g. into a
    lowpassed stretch) only when both read the same source moment at the same
    programme time: an in-sync crossfade, never the track layered twice."""
    if a.get("src_offset") is None or b.get("src_offset") is None:
        return False
    drift = (float(b["src_offset"]) - float(a["src_offset"])) - (b["from"] - a["from"])
    return abs(drift) <= 0.01


# --- audio helpers ----------------------------------------------------------------
def _probe_duration(path: Path) -> float:
    out = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def measure_lufs(path: Path) -> float:
    """Integrated LUFS of an audio file via ffmpeg ebur128."""
    log = run_ffmpeg(["-i", str(path), "-map", "0:a:0", "-af", "ebur128", "-f", "null", "-"])
    values = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", log)
    if not values:
        raise RuntimeError(f"ebur128 produced no measurement for {path}")
    return float(values[-1])


def _decode(path: Path, offset: float, length: float) -> np.ndarray:
    """Decode `length` seconds of `path` from `offset` as (n, 2) float64 samples."""
    args = [
        "-v", "error",
        "-ss", f"{max(offset, 0.0):.6f}",
        "-t", f"{length:.6f}",
        "-i", str(path),
        "-map", "0:a:0",
        "-ar", str(SAMPLE_RATE),
        "-ac", str(CHANNELS),
        "-f", "f32le",
        "-",
    ]
    proc = subprocess.run([FFMPEG, *args], capture_output=True, check=True)
    flat = np.frombuffer(proc.stdout, dtype=np.float32).astype(np.float64)
    if flat.size == 0:
        return np.zeros((0, CHANNELS), dtype=np.float64)
    return flat.reshape(-1, CHANNELS)


def _write_wav(path: Path, samples: np.ndarray) -> None:
    """Write (n, 2) float64 samples as 48 kHz stereo pcm_s16le WAV via ffmpeg."""
    import soundfile as sf

    sf.write(str(path), samples.astype(np.float32), SAMPLE_RATE, subtype="PCM_16")


def _rms_windows(mono: np.ndarray, win: int, stride: int) -> np.ndarray:
    n = (mono.size - win) // stride + 1
    if n <= 0:
        return np.array([])
    idx = np.arange(win)[None, :] + stride * np.arange(n)[:, None]
    return np.sqrt((mono[idx] ** 2).mean(axis=1))


def find_low_point(path: Path, search_max: float = LOWPOINT_SEARCH_MAX) -> float:
    """Offset in [0, search_max] whose 1-s RMS window of `path` is lowest."""
    total = _probe_duration(path)
    length = min(search_max, max(total, 0.0))
    samples = _decode(path, 0.0, length)
    if samples.shape[0] == 0:
        return 0.0
    mono = samples.mean(axis=1)
    win = int(LOWPOINT_WINDOW * SAMPLE_RATE)
    stride = int(LOWPOINT_STRIDE * SAMPLE_RATE)
    if mono.size <= win:
        return 0.0
    rms = _rms_windows(mono, win, stride)
    if rms.size == 0:
        return 0.0
    return float(np.argmin(rms) * LOWPOINT_STRIDE)


# --- section rendering ----------------------------------------------------------
def _section_fades(sec: dict, plan_crossfade: float, prev_sec: dict | None,
                   next_sec: dict | None) -> tuple[float, float]:
    """Fade durations for a section: explicit, else crossfade/2 when adjacent,
    else MIN_FADE. Never an instant edge."""
    half = plan_crossfade / 2.0

    def edge(explicit, adjacent):
        if explicit is not None:
            return float(explicit)
        return half if adjacent else MIN_FADE

    return (
        max(0.0, edge(sec.get("fade_in"), prev_sec is not None)),
        max(0.0, edge(sec.get("fade_out"), next_sec is not None)),
    )


def render_section(
    sec: dict,
    tracks: dict[str, str],
    crossfade: float,
    prev_sec: dict | None,
    next_sec: dict | None,
    duration: float,
) -> tuple[np.ndarray, int]:
    """Render one section to (n, 2) float64 samples placed at `sec["from"]`.

    Uses ffmpeg for trim / lowpass / volume / afade (qsin, equal-power), then
    decodes to numpy for exact envelope maths later.
    """
    src = Path(tracks[sec["track"]])
    if not src.is_file():
        raise FileNotFoundError(f"track file missing: {src}")
    start = float(sec["from"])
    end = float(sec["to"])
    length = end - start

    offset = sec.get("src_offset")
    if offset is None:
        offset = find_low_point(src)
    offset = max(0.0, float(offset))
    # keep the read inside the source file so a near-end section still decodes
    src_total = _probe_duration(src)
    if src_total > 0 and offset + length > src_total:
        offset = max(0.0, src_total - length)

    fade_in, fade_out = _section_fades(sec, crossfade, prev_sec, next_sec)

    filters = ["atrim=start=0", "asetpts=PTS-STARTPTS"]
    if sec.get("lowpass_hz"):
        filters.append(f"lowpass=f={float(sec['lowpass_hz']):.0f}")
    filters.append(f"volume={float(sec['level_db']):.4f}dB")
    if fade_in > 0:
        filters.append(f"afade=t=in:st=0:d={fade_in:.4f}:curve=qsin")
    if fade_out > 0:
        filters.append(f"afade=t=out:st={max(length - fade_out, 0.0):.4f}:d={fade_out:.4f}:curve=qsin")

    args = [
        "-v", "error",
        "-ss", f"{offset:.6f}",
        "-t", f"{length:.6f}",
        "-i", str(src),
        "-map", "0:a:0",
        "-af", ",".join(filters),
        "-ar", str(SAMPLE_RATE),
        "-ac", str(CHANNELS),
        "-f", "f32le",
        "-",
    ]
    proc = subprocess.run([FFMPEG, *args], capture_output=True, check=True)
    flat = np.frombuffer(proc.stdout, dtype=np.float32).astype(np.float64)
    n = min(flat.size // CHANNELS, int(round(length * SAMPLE_RATE)))
    if n == 0:
        raise RuntimeError(f"section {sec['track']}[{start},{end}] decoded to no audio")
    return flat[: n * CHANNELS].reshape(n, CHANNELS), int(round(start * SAMPLE_RATE))


def mix_sections(section_arrays: list[tuple[np.ndarray, int]], total_samples: int) -> np.ndarray:
    """Sum (samples, start_frame) pairs into one (total_samples, 2) buffer."""
    mix = np.zeros((total_samples, CHANNELS), dtype=np.float64)
    for samples, start in section_arrays:
        stop = min(start + samples.shape[0], total_samples)
        if stop <= start:
            continue
        mix[start:stop] += samples[: stop - start]
    return mix


# --- ducking envelope -----------------------------------------------------------
def build_duck_spans(voice_words: list[dict], merge_gap: float = DUCK_MERGE_GAP) -> list[tuple[float, float]]:
    """Merge word spans with gaps < merge_gap into speech spans."""
    spans: list[tuple[float, float]] = []
    for word in sorted(voice_words, key=lambda w: float(w.get("s", 0.0))):
        start = float(word.get("s", 0.0))
        end = float(word.get("e", start))
        if spans and start - spans[-1][1] < merge_gap:
            spans[-1] = (spans[-1][0], max(spans[-1][1], end))
        else:
            spans.append((start, end))
    return spans


def build_gain_envelope(
    total_samples: int,
    duck_spans: list[tuple[float, float]],
    under_voice_db: float,
    attack: float = DUCK_ATTACK_DEFAULT,
    release: float = DUCK_RELEASE_DEFAULT,
    accents: list[dict] | None = None,
) -> np.ndarray:
    """Per-sample linear gain envelope: `under_voice_db` during speech (with
    attack/release smoothing), 0 dB in gaps, plus accent dips/swells.

    Each speech span contributes a gain profile that ramps down over `attack`,
    holds at the duck target, and ramps back up over `release`; overlapping
    profiles combine by elementwise minimum. Ramps are linear in dB and are
    stretched to at least (depth dB) x (50 ms / 3 dB) so the envelope never
    moves faster than MAX_STEP_DB_PER_50MS anywhere.
    """
    envelope = np.ones(total_samples, dtype=np.float64)
    if under_voice_db != 0.0 and duck_spans:
        target = 10 ** (float(under_voice_db) / 20.0)
        depth_db = abs(float(under_voice_db))
        # The configured attack/release are floors; the no-hard-switch bound
        # stretches them: at most MAX_STEP_DB_PER_50MS dB may move per 50 ms,
        # so an 11 dB duck needs at least ~0.18 s of ramp.
        min_ramp = depth_db * (STEP_WINDOW_MS / 1000.0) / MAX_STEP_DB_PER_50MS
        at = max(1, int(round(max(attack, min_ramp) * SAMPLE_RATE)))
        rel = max(1, int(round(max(release, min_ramp) * SAMPLE_RATE)))
        for s0, s1 in duck_spans:
            i0 = max(0, int(round(s0 * SAMPLE_RATE)))
            i1 = min(total_samples, int(round(s1 * SAMPLE_RATE)))
            if i1 <= i0:
                continue
            # attack ramp into the span: linear in dB, so the per-50 ms step is
            # bounded by (duck depth dB) * (50 ms / attack)
            # Ramps keep their full length and slope; a span shorter than the
            # attack, or the film end inside the release, cuts the ramp off
            # instead of squeezing it (a squeezed ramp is a hard switch).
            d = min(at, i1 - i0)
            ramp_db = np.linspace(0.0, under_voice_db, at, endpoint=False)[:d]
            envelope[i0:i0 + d] = np.minimum(
                envelope[i0:i0 + d], 10 ** (ramp_db / 20.0)
            )
            if d == at:
                envelope[i0 + d:i1] = np.minimum(envelope[i0 + d:i1], target)
            # release ramp after the span: linear in dB, so the per-50 ms step
            # is bounded by (duck depth dB) * (50 ms / release)
            # A span shorter than the attack never reached full depth: start
            # the release at the depth reached, on the same slope.
            k = int(round(rel * (1.0 - d / at))) if d < at else 0
            r = min(rel - k, total_samples - i1)
            if r > 0:
                ramp_db = np.linspace(under_voice_db, 0.0, rel, endpoint=False)[k:k + r]
                envelope[i1:i1 + r] = np.minimum(
                    envelope[i1:i1 + r], 10 ** (ramp_db / 20.0)
                )
    for accent in accents or []:
        apply_accent(envelope, accent)
    return np.clip(envelope, 0.0, 4.0)


def apply_accent(envelope: np.ndarray, accent: dict) -> None:
    """Add one accent to the envelope in place, in the dB domain.

    A drop ramps down to ACCENT_DROP_DB, holds for `dur`, and ramps back;
    a swell rises by ACCENT_SWELL_DB over the same shape. Ramps are
    rate-limited below MAX_STEP_DB_PER_50MS per 50 ms (and the trailing ramp
    stretches if the underlying envelope moved while the accent held), so an
    accent never reads as a hard switch even on top of a duck.
    """
    kind = accent.get("type")
    if kind not in ACCENT_TYPES:
        raise ValueError(f"unknown accent type {kind!r} (want one of {ACCENT_TYPES})")
    at = float(accent["at"])
    dur = float(accent.get("dur", 0.5))
    if dur <= 0:
        raise ValueError(f"accent dur must be > 0, got {dur}")
    depth_db = ACCENT_DROP_DB if kind == "drop" else ACCENT_SWELL_DB
    # Ramp rate: 80% of the no-hard-switch bound, so the accent's own ramps
    # combined with an unfavourable underlying gradient (e.g. a duck release
    # rising through the accent's trailing ramp) stay under 3 dB per 50 ms.
    rate_db_per_s = 0.8 * MAX_STEP_DB_PER_50MS / (STEP_WINDOW_MS / 1000.0)
    ramp_s = abs(depth_db) / rate_db_per_s

    hold = max(1, int(round(dur * SAMPLE_RATE)))
    ramp = int(round(ramp_s * SAMPLE_RATE))
    i0 = max(0, int(round(at * SAMPLE_RATE)))
    i1 = i0 + hold
    if i1 > envelope.size:
        i1 = envelope.size
        hold = i1 - i0
    if hold <= 0:
        return

    db = 20.0 * np.log10(np.maximum(envelope, 1e-9))
    base_db = db.copy()
    # leading ramp toward the accent depth, hold, trailing ramp back to the
    # underlying envelope (not to 0 dB: the accent may end inside a duck).
    # The trail distance can exceed |depth_db| (duck moved while we held), so
    # stretch the trail ramp to keep the same dB-per-second rate.
    lead = min(ramp, i0)
    if lead > 0:
        start_db = db[i0 - lead]
        db[i0 - lead:i0] = np.linspace(start_db, start_db + depth_db, lead, endpoint=False)
        db[i0:i1] = start_db + depth_db
    else:
        db[i0:i1] += depth_db
    trail = min(ramp, envelope.size - i1)
    if trail > 0:
        end_db = db[i1 - 1]
        target_db = base_db[min(i1 + trail, envelope.size - 1)]
        distance = abs(target_db - end_db)
        trail_rate = distance / (trail / SAMPLE_RATE) if trail > 0 else 0.0
        max_rate = 0.95 * MAX_STEP_DB_PER_50MS / (STEP_WINDOW_MS / 1000.0)
        if trail_rate > max_rate:
            needed = int(np.ceil(distance / max_rate * SAMPLE_RATE))
            trail = min(needed, envelope.size - i1)
            if trail > 0:
                target_db = base_db[min(i1 + trail, envelope.size - 1)]
        db[i1:i1 + trail] = np.linspace(end_db, target_db, trail, endpoint=False)
    envelope[:] = 10 ** (db / 20.0)


# --- step check -------------------------------------------------------------------
def max_gain_step_db(envelope: np.ndarray, window_ms: int = STEP_WINDOW_MS) -> float:
    """Largest |gain change| in dB over any `window_ms` window of the envelope."""
    if envelope.size < 2:
        return 0.0
    win = max(1, int(round(SAMPLE_RATE * window_ms / 1000.0)))
    db = 20.0 * np.log10(np.maximum(envelope, 1e-9))
    if db.size <= win:
        return float(db.max() - db.min())
    local_max = np.max(np.lib.stride_tricks.sliding_window_view(db, win), axis=-1)
    local_min = np.min(np.lib.stride_tricks.sliding_window_view(db, win), axis=-1)
    return float(np.max(local_max - local_min))


# --- build ------------------------------------------------------------------------
def _word_spans_from_timeline(timeline: dict) -> list[dict]:
    """Flatten timeline captions' word timings into [{'s','e'}] dicts."""
    words: list[dict] = []
    for cue in timeline.get("captions") or []:
        for word in cue.get("words") or []:
            s = word.get("s")
            e = word.get("e")
            if s is not None and e is not None:
                words.append({"s": float(s), "e": float(e)})
    return words


def build_music(
    plan: dict,
    duration: float,
    voice_words: list[dict],
    out_path: Path,
) -> dict:
    """Build the music stem for `plan` over `duration` seconds.

    Writes a 48 kHz stereo WAV to `out_path`, normalised to -20 LUFS, and
    returns a report dict: sections rendered, measured LUFS, the max
    instantaneous gain step (must stay < 3 dB per 50 ms), and the chosen
    phrase-aware src offsets.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    duration = float(duration)
    if duration <= 0:
        raise ValueError(f"duration must be > 0, got {duration}")

    sections = validate_plan(plan, duration)
    raw_tracks = plan.get("tracks") or {}
    tracks = {name: Path(v) for name, v in raw_tracks.items()}
    crossfade = float(plan.get("crossfade", CROSSFADE_DEFAULT))
    duck_cfg = plan.get("duck") or {}
    under_voice_db = float(duck_cfg.get("under_voice_db", 0.0))
    attack = float(duck_cfg.get("attack", DUCK_ATTACK_DEFAULT))
    release = float(duck_cfg.get("release", DUCK_RELEASE_DEFAULT))
    accents = plan.get("accents") or []

    total_samples = int(round(duration * SAMPLE_RATE))

    # 1) render + mix the sections (crossfade handled by afade qsin on both sides)
    rendered: list[tuple[np.ndarray, int]] = []
    for i, sec in enumerate(sections):
        prev_sec = sections[i - 1] if i > 0 else None
        next_sec = sections[i + 1] if i + 1 < len(sections) else None
        rendered.append(render_section(sec, tracks, crossfade, prev_sec, next_sec, duration))
    mix = mix_sections(rendered, total_samples)

    # 2) ducking + accents on one continuous gain envelope
    duck_spans = build_duck_spans(voice_words)
    envelope = build_gain_envelope(total_samples, duck_spans, under_voice_db, attack, release, accents)

    step = max_gain_step_db(envelope)
    if step >= MAX_STEP_DB_PER_50MS:
        raise AssertionError(
            f"gain envelope moves {step:.2f} dB within 50 ms somewhere; "
            f"the plan produces a hard switch (limit {MAX_STEP_DB_PER_50MS} dB)"
        )
    stem = mix * envelope[:, None]

    # 3) normalise to the stem target and write
    tmp = out_path.with_name(out_path.stem + ".tmp.wav")
    _write_wav(tmp, stem)
    lufs = measure_lufs(tmp)
    norm_gain_db = 0.0
    if np.isfinite(lufs):
        gain = 10 ** ((TARGET_STEM_LUFS - lufs) / 20.0)
        stem = stem * gain
        norm_gain_db = 20 * np.log10(max(gain, 1e-9))
        _write_wav(tmp, stem)
        lufs = measure_lufs(tmp)
    tmp.replace(out_path)

    return {
        "out_path": out_path,
        "sections": [
            {"track": s["track"], "from": s["from"], "to": s["to"],
             "level_db": s["level_db"], "lowpass_hz": s["lowpass_hz"]}
            for s in sections
        ],
        "chosen_offsets": [
            {"track": s["track"], "from": s["from"]}
            for s in sections if s.get("src_offset") is None
        ],
        "measured_lufs": lufs,
        "normalise_gain_db": norm_gain_db,
        "max_step_db_per_50ms": step,
    }
