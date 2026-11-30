"""faster-whisper word alignment, ported from the v1 audio engine.

Word timestamps come from the audio itself (`small.en`, CPU int8), and segment
boundaries are recovered by matching the script against the transcript. Audio
is decoded with soundfile and resampled in-process, which sidesteps
faster-whisper's PyAV decoder (broken with av>=19).

Whisper is only a clock: its transcript can misspell, merge or split words
("It's" for "Its"), so captions must never print what it heard. `snap_to_script`
re-times the script's own tokens against the heard words and returns the
script's spelling and punctuation for every token.
"""

from __future__ import annotations

import difflib
import logging
from pathlib import Path

import numpy as np

from .base import read_audio

log = logging.getLogger("voice.align")

WHISPER_MODEL = "small.en"
WORD_COUNT_TOLERANCE = 0.15  # ±15% transcript-vs-script mismatch tolerated
DEFAULT_TOKEN_SECONDS = 0.3  # cadence used when nothing at all was transcribed


def resample_to(audio: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    """Resample mono float32 audio. Polyphase when scipy is present, else linear."""
    if source_rate == target_rate or audio.size == 0:
        return audio.astype(np.float32, copy=False)

    try:
        from math import gcd

        from scipy.signal import resample_poly

        divisor = gcd(int(source_rate), int(target_rate))
        resampled = resample_poly(
            audio, int(target_rate) // divisor, int(source_rate) // divisor
        )
        return np.asarray(resampled, dtype=np.float32)
    except ImportError:
        count = int(round(audio.size * target_rate / source_rate))
        source_positions = np.arange(audio.size, dtype=np.float64)
        target_positions = np.linspace(0.0, audio.size - 1, count, dtype=np.float64)
        return np.interp(target_positions, source_positions, audio).astype(np.float32)


def is_monotonic(words: list[dict]) -> bool:
    """True when start times never go backwards and each end >= its start."""
    previous = -1.0
    for word in words:
        if word["s"] < previous - 1e-9 or word["e"] < word["s"] - 1e-9:
            return False
        previous = word["s"]
    return True


def force_monotonic(words: list[dict]) -> list[dict]:
    """Clamp word times so starts never regress and ends never precede starts."""
    fixed: list[dict] = []
    previous_start = -1.0
    for word in words:
        start = max(float(word["s"]), previous_start)
        end = max(float(word["e"]), start)
        fixed.append({"w": word["w"], "s": round(start, 3), "e": round(end, 3)})
        previous_start = start
    return fixed


def _load_model():
    from faster_whisper import WhisperModel

    return WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")


def align_words(wav: Path, text: str | None = None) -> list[dict]:
    """Transcribe `wav` with word timestamps; returns `{"w","s","e"}` words.

    `text` is optional and only used for the ±15% word-count sanity warning the
    v1 engine logged when the transcript disagreed with the script.
    """
    model = _load_model()
    audio, rate = read_audio(Path(wav))
    # faster-whisper wants 16 kHz; decode ourselves and pass samples straight in.
    samples = resample_to(audio, rate, model.feature_extractor.sampling_rate)

    segments, _info = model.transcribe(
        samples,
        word_timestamps=True,
        vad_filter=False,
        condition_on_previous_text=False,
    )
    words: list[dict] = []
    for segment in segments:
        for word in getattr(segment, "words", None) or []:
            token = word.word.strip()
            if not token:
                continue
            words.append(
                {"w": token, "s": round(float(word.start), 3), "e": round(float(word.end), 3)}
            )

    words = force_monotonic(words)

    if text:
        spoken = len([chunk for chunk in text.split() if chunk.strip()])
        heard = len(words)
        if spoken and abs(heard - spoken) / spoken > WORD_COUNT_TOLERANCE:
            log.warning(
                "transcript has %d words vs %d in script (%.0f%% off) - possible "
                "pronunciation failure",
                heard,
                spoken,
                abs(heard - spoken) / spoken * 100,
            )
    return words


def _normalise(token: str) -> str:
    """Lowercase and strip everything that is not a letter or digit."""
    return "".join(char for char in token.lower() if char.isalnum())


def _tokens_match(heard: str, wanted: str) -> bool:
    """Fuzzy token equality: exact, or one contains the other ("4,000" ~ "4000")."""
    if not heard or not wanted:
        return False
    return heard == wanted or heard in wanted or wanted in heard


def _match_key(token: str, index: int) -> str:
    """Normalised token, or a unique sentinel when it normalises to nothing.

    Punctuation-only tokens ("—", "…") normalise to "", and two empty strings
    would otherwise look like a perfect match to SequenceMatcher.
    """
    key = _normalise(token)
    return key or f"\x00{index}"


def _heard_words(words: list[dict]) -> list[dict]:
    """Sanitised, monotonic transcript words; entries without text are dropped."""
    cleaned: list[dict] = []
    for word in words or []:
        token = str(word.get("w", "")).strip()
        if not token:
            continue
        try:
            start = max(0.0, float(word.get("s", 0.0)))
            end = max(start, float(word.get("e", start)))
        except (TypeError, ValueError):
            continue
        cleaned.append({"w": token, "s": start, "e": end})
    return force_monotonic(cleaned)


def _fill_missing_times(
    slots: list[tuple[float, float] | None],
    heard: list[dict],
) -> list[tuple[float, float]]:
    """Interpolate a span for every script token the alignment never matched.

    A run of unmatched tokens between two matches splits the gap between them
    evenly. A run at either edge walks outwards from its only neighbour at
    `DEFAULT_TOKEN_SECONDS` per token, and a script that matched nothing at all
    is spread from the first heard word.
    """
    filled: list[tuple[float, float]] = [
        slot if slot is not None else (0.0, 0.0) for slot in slots
    ]
    anchor = heard[0]["s"] if heard else 0.0
    index = 0
    while index < len(slots):
        if slots[index] is not None:
            index += 1
            continue

        run_start = index
        while index < len(slots) and slots[index] is None:
            index += 1
        run_end = index
        count = run_end - run_start

        left_end = slots[run_start - 1][1] if run_start > 0 else None
        right_start = slots[run_end][0] if run_end < len(slots) else None

        if left_end is not None and right_start is not None and right_start > left_end:
            step = (right_start - left_end) / count
            times = [(left_end + step * k, left_end + step * (k + 1)) for k in range(count)]
        elif left_end is not None:
            times = [
                (left_end + DEFAULT_TOKEN_SECONDS * k, left_end + DEFAULT_TOKEN_SECONDS * (k + 1))
                for k in range(count)
            ]
        elif right_start is not None:
            times = [
                (
                    max(0.0, right_start - DEFAULT_TOKEN_SECONDS * (count - k)),
                    max(0.0, right_start - DEFAULT_TOKEN_SECONDS * (count - k - 1)),
                )
                for k in range(count)
            ]
        else:
            times = [
                (anchor + DEFAULT_TOKEN_SECONDS * k, anchor + DEFAULT_TOKEN_SECONDS * (k + 1))
                for k in range(count)
            ]

        for offset, span in enumerate(times):
            filled[run_start + offset] = span

    monotonic: list[tuple[float, float]] = []
    previous_end = 0.0
    for start, end in filled:
        start = max(float(start), previous_end)
        end = max(float(end), start)
        monotonic.append((start, end))
        previous_end = end
    return monotonic


def snap_to_script(words: list[dict], script_text: str) -> list[dict]:
    """Return one {"w","s","e"} per SCRIPT token (script spelling/punctuation kept),
    timed from the Whisper words via sequence alignment (difflib.SequenceMatcher on
    normalised tokens: lowercase, strip punctuation/apostrophes). Script tokens with no
    match get interpolated times between their matched neighbours (evenly split the gap).
    Output is monotonic, non-overlapping, covers every script token in order.
    """
    tokens = [token for token in str(script_text or "").split() if token.strip()]
    if not tokens:
        return []

    heard = _heard_words(words)
    script_keys = [_match_key(token, index) for index, token in enumerate(tokens)]
    heard_keys = [_match_key(word["w"], index) for index, word in enumerate(heard)]

    slots: list[tuple[float, float] | None] = [None] * len(tokens)
    matcher = difflib.SequenceMatcher(None, script_keys, heard_keys, autojunk=False)
    for script_at, heard_at, size in matcher.get_matching_blocks():
        for offset in range(size):
            if script_at + offset < len(tokens):
                time = heard[heard_at + offset]
                slots[script_at + offset] = (time["s"], time["e"])

    snapped = _fill_missing_times(slots, heard)
    return [
        {"w": token, "s": round(start, 3), "e": round(end, 3)}
        for token, (start, end) in zip(tokens, snapped)
    ]


def segment_times_from_words(
    segments: list[dict], words: list[dict]
) -> dict[str, tuple[float, float]]:
    """Map each segment id to its (start, end) span by sequential fuzzy matching.

    Segments are matched in order against the word stream: words that belong to
    a segment but never surface in the transcript (misspoken, mumbled) are
    tolerated, and extra transcript words between matches are skipped. When a
    segment matches fewer than 85% of its script words the mismatch is logged,
    mirroring the v1 engine's ±15% warning. A segment that matches nothing gets
    a zero-width span at the previous segment's end so the timeline never
    regresses.
    """
    ordered = sorted(words, key=lambda word: (word["s"], word["e"]))
    times: dict[str, tuple[float, float]] = {}
    cursor = 0
    previous_end = 0.0

    for index, segment in enumerate(segments):
        seg_id = str(segment.get("id", index))
        tokens = [_normalise(token) for token in str(segment.get("text", "")).split()]
        tokens = [token for token in tokens if token]

        if not tokens:
            times[seg_id] = (previous_end, previous_end)
            continue

        start: float | None = None
        end: float | None = None
        matched = 0
        # Look-ahead window: how many transcript tokens ahead one script token
        # may search before it is declared missing (mumbled / untranscribed).
        lookahead = len(tokens) + 5
        for token in tokens:
            probe_end = min(len(ordered), cursor + lookahead)
            for probe_index in range(cursor, probe_end):
                heard = _normalise(ordered[probe_index]["w"])
                if not _tokens_match(heard, token):
                    continue
                if start is None:
                    start = ordered[probe_index]["s"]
                end = ordered[probe_index]["e"]
                matched += 1
                cursor = probe_index + 1
                break

        if start is None or end is None:
            log.warning("segment %s: none of its words matched the transcript", seg_id)
            times[seg_id] = (previous_end, previous_end)
            continue

        if matched < 0.85 * len(tokens):
            log.warning(
                "segment %s: matched %d of %d script words (%.0f%%) - boundary may "
                "drift",
                seg_id,
                matched,
                len(tokens),
                100.0 * matched / len(tokens),
            )

        times[seg_id] = (start, end)
        previous_end = end

    return times
