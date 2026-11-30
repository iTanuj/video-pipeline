"""Frame formats: the one place portrait and landscape sizes and limits live.

A storyboard may declare `"format": "landscape"`; without it a production is a
portrait Short, exactly as before. The timeline stores only width/height, never
the format name, so every consumer derives the format from those two numbers.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Format:
    """Frame size plus every limit that differs between portrait and landscape."""

    name: str
    width: int
    height: int
    duration_min: float
    duration_max: float
    caption_max_chars: int
    caption_max_words: int
    caption_min_words: int
    caption_low_threshold: int  # numeric caption y >= this is the "low" band
    still_sample: tuple[int, int]  # (w, h) for whole-frame stillness
    subject_sample: tuple[int, int]  # (w, h) for subject stillness
    thumb: tuple[int, int]  # contact-sheet cell size (w, h)
    sheet_columns: int

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height


PORTRAIT = Format(
    name="portrait",
    width=1080,
    height=1920,
    duration_min=20,
    duration_max=90,
    caption_max_chars=20,
    caption_max_words=4,
    caption_min_words=3,
    caption_low_threshold=1000,
    still_sample=(270, 480),
    subject_sample=(240, 426),
    thumb=(270, 480),
    sheet_columns=6,
)

LANDSCAPE = Format(
    name="landscape",
    width=1920,
    height=1080,
    duration_min=60,
    duration_max=600,
    # 60 px Lilita One inside the 240 px side margins: 42 characters is the
    # widest line that still renders on one row (proved by a still). The word
    # budget is 8 for the same reason: a sentence that needs all 8 stays whole
    # instead of being cut into a three-word fragment.
    caption_max_chars=42,
    caption_max_words=8,
    caption_min_words=3,
    caption_low_threshold=540,
    still_sample=(480, 270),
    subject_sample=(426, 240),
    thumb=(480, 270),
    sheet_columns=4,
)

FORMATS = {fmt.name: fmt for fmt in (PORTRAIT, LANDSCAPE)}
BY_SIZE = {fmt.size: fmt for fmt in (PORTRAIT, LANDSCAPE)}


def match(width: object, height: object) -> Format | None:
    """The format for a width/height pair, or None if it is not one of ours."""
    try:
        return BY_SIZE.get((int(width), int(height)))
    except (TypeError, ValueError):
        return None


def for_name(name: object) -> Format:
    """A declared format name; absent or unknown means portrait (the default)."""
    return FORMATS.get(str(name), PORTRAIT) if name is not None else PORTRAIT


def for_storyboard(storyboard: dict) -> Format:
    return for_name(storyboard.get("format"))


def for_timeline(timeline: dict) -> Format:
    """Portrait unless the timeline carries a known landscape frame size."""
    return match(timeline.get("width"), timeline.get("height")) or PORTRAIT
