"""`studio/learn.py`: retention CSV parsing, alignment and plain-language proposals."""

from __future__ import annotations

import pytest

from studio import learn

MMSS = """Audience retention
Channel: a test channel

Video position\tAudience retention
0:00\t100%
0:30\t61.2%
1:00\t48%
1:30\t45.5%
"""

SECONDS_FRACTION = """Video position (s),Audience retention
0,0.98
30,0.6
60,0.5
"""

PERCENT = """Moment,Retention
0%,100%
25%,80%
50%,70%
100%,40%
"""


def test_parses_mmss_positions_and_percent_retention() -> None:
    points, fraction = learn.parse_retention_csv(MMSS)
    assert fraction is False
    assert points == [(0.0, 100.0), (30.0, 61.2), (60.0, 48.0), (90.0, 45.5)]


def test_parses_second_positions_and_fraction_retention() -> None:
    points, fraction = learn.parse_retention_csv(SECONDS_FRACTION)
    assert fraction is False
    assert points == [(0.0, 98.0), (30.0, 60.0), (60.0, 50.0)]


def test_parses_percent_positions_as_fractions() -> None:
    points, fraction = learn.parse_retention_csv(PERCENT)
    assert fraction is True
    assert points == [(0.0, 100.0), (0.25, 80.0), (0.5, 70.0), (1.0, 40.0)]


def test_skips_preamble_and_repeated_headers() -> None:
    text = "Report\n\nVideo position\tAudience retention\n0:00\t100%\nVideo position\tAudience retention\n0:10\t90%\n"
    points, _ = learn.parse_retention_csv(text)
    assert points == [(0.0, 100.0), (10.0, 90.0)]


@pytest.mark.parametrize(
    "text",
    ["", "hello\nworld", "Position,Retention\none,two"],
)
def test_bad_file_raises_a_plain_value_error(text: str) -> None:
    with pytest.raises(ValueError) as caught:
        learn.parse_retention_csv(text)
    assert "retention" in str(caught.value).lower()


def test_mixed_position_units_are_refused() -> None:
    with pytest.raises(ValueError, match="mixes"):
        learn.parse_retention_csv("Position,Retention\n0:10,90%\n25%,80%\n")


LINES = [
    {"id": "L01", "text": "The hook", "start": 0.0, "end": 5.0},
    {"id": "L02", "text": "A long middle line", "start": 5.0, "end": 25.0},
    {"id": "L03", "text": "The quiet one", "start": 25.0, "end": 45.0},
    {"id": "L04", "text": "The ending", "start": 45.0, "end": 100.0},
]
CHAPTERS = [
    {"chapter": "A", "title": "Opening", "start": 0.0, "end": 45.0},
    {"chapter": "B", "title": "Ending", "start": 45.0, "end": 100.0},
]
CURVE = [(0.0, 100.0), (5.0, 90.0), (25.0, 55.0), (45.0, 50.0), (100.0, 40.0)]


def test_alignment_finds_the_steep_drop_inside_one_line() -> None:
    aligned = learn.align(CURVE, 100.0, LINES, CHAPTERS)
    rows = {row["id"]: row for row in aligned["lines"]}
    assert rows["L02"]["start_pct"] == 90.0
    assert rows["L02"]["end_pct"] == 55.0
    assert rows["L02"]["drop_pct"] == 35.0
    assert rows["L02"]["drop_per_s"] == 1.75
    assert aligned["drops"][0]["line"] == "L02"
    assert aligned["drops"][0]["drop_pct"] == 35.0
    assert aligned["hook_hold"] == 53.8  # retention at 30 s, between the two points
    chapters = {row["chapter"]: row for row in aligned["chapters"]}
    assert chapters["A"]["drop_pct"] == 50.0


def test_first_five_percent_is_ignored_for_drops() -> None:
    steep_hook = [(0.0, 100.0), (4.0, 40.0), (10.0, 40.0), (50.0, 40.0), (100.0, 40.0)]
    lines = [
        {"id": "L01", "text": "Hook", "start": 0.0, "end": 4.0},
        {"id": "L02", "text": "Middle", "start": 10.0, "end": 50.0},
    ]
    aligned = learn.align(steep_hook, 100.0, lines, [])
    assert [row["line"] for row in aligned["drops"]] == []
    # The hook's own numbers are still reported on the line row.
    assert {row["id"]: row for row in aligned["lines"]}["L01"]["drop_pct"] == 60.0


def test_fraction_positions_scale_with_duration() -> None:
    points, fraction = learn.parse_retention_csv(PERCENT)
    aligned = learn.align(points, 200.0, LINES, CHAPTERS, fraction=fraction)
    assert aligned["points"][1] == {"t": 50.0, "retention": 80.0}
    assert aligned["duration"] == 200.0


def test_proposals_name_the_line_and_claim_no_cause() -> None:
    aligned = learn.align(CURVE, 100.0, LINES, CHAPTERS)
    found = learn.proposals(aligned)
    assert len(found) == len(aligned["drops"])
    assert all("because" not in text.lower() for text in found)
    assert found[0].startswith("Viewers left fastest during L02")
    assert "'A long middle line'" in found[0]
    assert "35.0% in 20 s" in found[0]


def test_retention_at_reads_between_points() -> None:
    assert learn.retention_at(CURVE, 15.0) == pytest.approx(72.5)
    assert learn.retention_at([], 10.0) is None


def test_timing_lines_from_voice_timing() -> None:
    timing = {"duration": 12.0, "segment_times": {"L02": [4.0, 8.0], "L01": [0.0, 4.0]}}
    script = {"lines": [{"id": "L01", "text": "First"}, {"id": "L02", "text": "Second"}]}
    assert learn.timing_lines(timing, script) == [
        {"id": "L01", "text": "First", "start": 0.0, "end": 4.0},
        {"id": "L02", "text": "Second", "start": 4.0, "end": 8.0},
    ]
