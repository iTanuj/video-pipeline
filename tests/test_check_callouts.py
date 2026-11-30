"""Callout accuracy check (scripts/check_callouts.py).

Each test builds a tiny production on disk: `03_script.json` for the narration,
`film/out/callouts.json` (or a Remotion `07_timeline.json`) for the labels, and
optionally `film/brief/words.json` or `06_audio/timing.json` for word times.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_callouts as tool  # noqa: E402

SALT_LINE = "The blood carries more salt than the river does."


def write_script(prod: Path, lines: dict[str, str]) -> None:
    prod.mkdir(parents=True, exist_ok=True)
    body = {"lines": [{"id": line_id, "text": text} for line_id, text in lines.items()]}
    (prod / "03_script.json").write_text(json.dumps(body), encoding="utf-8")


def write_callouts(prod: Path, callouts: list[dict]) -> None:
    path = prod / "film" / "out" / "callouts.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(callouts), encoding="utf-8")


def write_words(prod: Path, words: list[dict]) -> None:
    path = prod / "film" / "brief" / "words.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(words), encoding="utf-8")


def callout(line: str, text: str, start: float = 10.0) -> dict:
    return {"line": line, "text": text, "start": start, "end": start + 2.0}


def run_lines(
    tmp_path: Path,
    lines: dict[str, str],
    callouts: list[dict],
    words: list[dict] | None = None,
) -> tuple[int, str]:
    prod = tmp_path / "prod"
    write_script(prod, lines)
    write_callouts(prod, callouts)
    if words is not None:
        write_words(prod, words)
    printed: list[str] = []
    code = tool.run(prod, out=printed.append)
    return code, "\n".join(printed)


def word_times(
    line_id: str, text: str, start: float = 10.0, step: float = 0.4
) -> list[dict]:
    """Per-word brief entries for one line, 0.4 s apart."""
    return [
        {
            "w": word,
            "start": start + index * step,
            "end": start + 0.3 + index * step,
            "line": line_id,
        }
        for index, word in enumerate(text.split())
    ]


# --- order -------------------------------------------------------------------
def test_words_in_order_pass(tmp_path):
    code, text = run_lines(
        tmp_path, {"L04": SALT_LINE}, [callout("L04", "CARRIES MORE SALT")]
    )
    assert code == 0
    assert "FAIL" not in text
    assert 'CALLOUTS_OK 1 callouts from callouts.json' in text


def test_missing_word_fails(tmp_path):
    code, text = run_lines(tmp_path, {"L04": SALT_LINE}, [callout("L04", "MORE PHOSPHATE")])
    assert code == 1
    assert (
        'FAIL missing L04 "MORE PHOSPHATE": not in the line or its neighbours: phosphate'
        in text
    )


def test_reordered_words_warn_only(tmp_path):
    code, text = run_lines(
        tmp_path,
        {"L44": "Not the fresh water. A young bull shark can live in a river for years at a time."},
        [callout("L44", "YEARS IN A RIVER")],
    )
    assert code == 0
    assert "FAIL" not in text
    assert (
        'WARN order L44 "YEARS IN A RIVER": reordered; check it still says the same thing'
        in text
    )


def test_plural_label_matches_singular_line(tmp_path):
    code, text = run_lines(
        tmp_path, {"L44": "A bull shark patrols the river."}, [callout("L44", "SHARKS")]
    )
    assert code == 0
    assert "FAIL" not in text


def test_label_on_a_cut_may_match_the_line_before(tmp_path):
    lines = {
        "L01": SALT_LINE,
        "L02": "That keeps the water out of its tissue.",
    }
    code, text = run_lines(tmp_path, lines, [callout("L02", "MORE SALT")])
    assert code == 0
    assert "FAIL" not in text


# --- meaning_flip / missing ---------------------------------------------------
def test_half_the_urea_is_accurate(tmp_path):
    line = (
        "In the river the shark lowers the urea to about half of what it carries at sea."
    )
    code, text = run_lines(tmp_path, {"L16": line}, [callout("L16", "HALF THE UREA")])
    assert code == 0
    assert "FAIL" not in text
    assert 'WARN order L16 "HALF THE UREA"' in text


def test_label_word_the_line_lacks_fails_missing(tmp_path):
    line = (
        "In the river the shark lowers the urea to about half of what it carries at sea."
    )
    code, text = run_lines(tmp_path, {"L16": line}, [callout("L16", "HALF THE SALT")])
    assert code == 1
    assert 'FAIL missing L16 "HALF THE SALT": not in the line or its neighbours: salt' in text


def test_dropped_negation_fails(tmp_path):
    code, text = run_lines(
        tmp_path,
        {"L22": "Its liver never pays for the damage."},
        [callout("L22", "PAYS")],
    )
    assert code == 1
    assert 'FAIL meaning_flip L22 "PAYS": drops the negation "never"' in text


# --- number normalisation ----------------------------------------------------
@pytest.mark.parametrize(
    ("label", "line"),
    [
        ("1.5 BILLION", "Past one point five billion people live here."),
        ("$1.5B", "Past one point five billion people live here."),
        ("40%", "Forty percent longer odds than the rest."),
        ("8x BIGGER", "It grows eight times bigger than the river fish."),
        ("24 °C", "Twenty-four degrees Celsius is the suggested limit."),
        ("1,200", "One thousand two hundred kilometres of river."),
    ],
)
def test_numbers_compare_after_normalisation(tmp_path, label, line):
    code, text = run_lines(tmp_path, {"L01": line}, [callout("L01", label)])
    assert code == 0, text
    assert "FAIL" not in text


# --- warnings ----------------------------------------------------------------
def test_abstract_callout_warns(tmp_path):
    line = "The urea is made in one organ, and the organ is the shark's liver."
    code, text = run_lines(tmp_path, {"L07": line}, [callout("L07", "ONE ORGAN")])
    assert code == 0
    assert 'WARN vague L07 "ONE ORGAN": every content word is abstract' in text
    assert "CALLOUTS_OK 1 callouts" in text


def test_concrete_noun_callout_does_not_warn(tmp_path):
    line = "The kidney strips the salt out of the blood."
    code, text = run_lines(tmp_path, {"L07": line}, [callout("L07", "KIDNEY")])
    assert code == 0
    assert "WARN" not in text


def test_callout_far_before_the_line_warns(tmp_path):
    words = word_times("L04", SALT_LINE)
    code, text = run_lines(
        tmp_path,
        {"L04": SALT_LINE},
        [callout("L04", "CARRIES MORE SALT", start=8.0)],
        words=words,
    )
    assert code == 0
    assert 'WARN timing L04 "CARRIES MORE SALT": starts 2.00 s before' in text


def test_callout_inside_the_line_does_not_warn(tmp_path):
    words = word_times("L04", SALT_LINE)
    code, text = run_lines(
        tmp_path,
        {"L04": SALT_LINE},
        [callout("L04", "CARRIES MORE SALT", start=10.6)],
        words=words,
    )
    assert code == 0
    assert "WARN timing" not in text


def test_timing_is_skipped_without_word_times(tmp_path):
    code, text = run_lines(
        tmp_path, {"L04": SALT_LINE}, [callout("L04", "CARRIES MORE SALT", start=1.0)]
    )
    assert code == 0
    assert "WARN timing" not in text


# --- absent / timeline sources ----------------------------------------------
def test_absent_callouts_file_warns(tmp_path):
    prod = tmp_path / "prod"
    write_script(prod, {"L01": "One line only."})
    printed: list[str] = []
    assert tool.run(prod, out=printed.append) == 0
    assert printed == ["WARN no callouts.json"]


def test_remotion_timeline_callouts_and_scene_labels(tmp_path):
    prod = tmp_path / "prod"
    write_script(prod, {"L02": "A bull shark can live in fresh water."})
    timeline = {
        "width": 1920,
        "height": 1080,
        "fps": 30,
        "scenes": [
            {
                "id": "S01",
                "start": 4.0,
                "line_ids": ["L02"],
                "props": {"label": {"text": "FRESH WATER", "start": 0.5, "end": 2.5}},
            }
        ],
        "callouts": [{"text": "BULL SHARK", "start": 5.0, "end": 7.0}],
    }
    (prod / "07_timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    timing = {
        "segment_times": {"L02": [4.0, 8.0]},
        "words": [
            {"w": word, "s": 4.0 + i * 0.4, "e": 4.3 + i * 0.4}
            for i, word in enumerate("a bull shark can live in fresh water".split())
        ],
    }
    (prod / "06_audio").mkdir(parents=True)
    (prod / "06_audio" / "timing.json").write_text(json.dumps(timing), encoding="utf-8")

    printed: list[str] = []
    assert tool.run(prod, out=printed.append) == 0
    text = "\n".join(printed)
    assert "FAIL" not in text
    assert "CALLOUTS_OK 2 callouts from 07_timeline.json" in text


def test_explicit_callouts_path(tmp_path):
    prod = tmp_path / "prod"
    write_script(prod, {"L04": SALT_LINE})
    extra = tmp_path / "extra.json"
    extra.write_text(json.dumps([callout("L04", "RIVER")]), encoding="utf-8")
    printed: list[str] = []
    code = tool.run(prod, extra, out=printed.append)
    assert code == 0
    assert "from extra.json" in "\n".join(printed)
