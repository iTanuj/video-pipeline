"""Tests for studio.captions: chunking, symbol merging, line payload shape."""

from __future__ import annotations

import pytest

from studio import captions


def word(text: str, start: float, end: float) -> dict:
    return {"w": text, "s": start, "e": end}


def sentence(count: int, step: float = 0.5) -> list[dict]:
    """A run of plain words with no punctuation and no long pauses."""
    return [word(f"w{i}", i * step, i * step + step * 0.8) for i in range(count)]


# --- chunking --------------------------------------------------------------
def test_chunk_never_exceeds_max_words():
    lines = captions.chunk_words(sentence(23))
    assert lines
    assert max(len(line) for line in lines) <= captions.MAX_WORDS_PER_LINE


def test_chunk_never_exceeds_max_chars():
    # 1-char words: lines fill to exactly MAX_CHARS_PER_LINE characters.
    words = [word("a" * 8, i * 0.4, i * 0.4 + 0.3) for i in range(10)]
    lines = captions.chunk_words(words)
    for line in lines:
        assert len(captions._line_text(line)) <= captions.MAX_CHARS_PER_LINE


def test_chunk_covers_every_word_exactly_once():
    words = sentence(23)
    lines = captions.chunk_words(words)
    flat = [item["w"] for line in lines for item in line]
    assert flat == [item["w"] for item in words]


def test_chunk_breaks_on_long_pause_after_punctuation():
    words = [
        word("First,", 0.0, 0.4),
        word("then.", 0.45, 0.8),
        word("Later", 2.0, 2.4),  # 1.2 s pause after a full stop
    ]
    lines = captions.chunk_words(words)
    assert [len(line) for line in lines] == [2, 1]


def test_chunk_ignores_long_pause_without_punctuation():
    words = [
        word("and", 0.0, 0.4),
        word("then", 2.0, 2.4),
    ]
    lines = captions.chunk_words(words)
    assert [len(line) for line in lines] == [2]


def test_chunk_respects_custom_budgets():
    lines = captions.chunk_words(sentence(6), max_chars=40, max_words=3)
    assert [len(line) for line in lines] == [3, 3]


def test_chunk_drops_blank_words_and_bad_times():
    words = [
        word("keep", 0.0, 0.4),
        word("   ", 0.4, 0.6),
        {"w": "bad", "s": "nonsense", "e": 1.0},
        word("last", 1.0, 1.4),
    ]
    lines = captions.chunk_words(words)
    assert [item["w"] for line in lines for item in line] == ["keep", "last"]


def test_chunk_accepts_old_word_shape():
    old = [{"word": "from", "start": 0.0, "end": 0.3}, {"word": "v1", "start": 0.35, "end": 0.7}]
    lines = captions.chunk_words(old)
    flat = [item["w"] for line in lines for item in line]
    assert flat == ["from", "v1"]


# --- symbol merging --------------------------------------------------------
def test_symbol_only_token_merges_into_previous_word():
    words = [word("40", 0.0, 0.4), word("%", 0.4, 0.5), word("oxygen", 0.5, 0.9)]
    flat = [item for line in captions.chunk_words(words) for item in line]
    assert [item["w"] for item in flat] == ["40%", "oxygen"]
    # The merged word keeps the earlier start and the later end.
    assert flat[0]["s"] == pytest.approx(0.0)
    assert flat[0]["e"] == pytest.approx(0.5)


def test_percent_prefixed_token_merges_into_previous_word():
    words = [word("40", 0.0, 0.4), word("%of", 0.4, 0.5)]
    flat = [item for line in captions.chunk_words(words) for item in line]
    assert [item["w"] for item in flat] == ["40%of"]


def test_thousands_separator_merges_into_previous_word():
    # Whisper splits "4,000" into "4" and ",000"; it must not render as "4 ,000".
    words = [word("4", 0.0, 0.2), word(",000", 0.2, 0.6), word("metres", 0.6, 1.0)]
    flat = [item for line in captions.chunk_words(words) for item in line]
    assert [item["w"] for item in flat] == ["4,000", "metres"]
    assert flat[0]["s"] == pytest.approx(0.0)
    assert flat[0]["e"] == pytest.approx(0.6)


# --- caption payload -------------------------------------------------------
def test_caption_lines_payload_shape():
    words = [word("hello", 0.0, 0.4), word("there", 0.5, 0.9)]
    payload = captions.caption_lines(words)
    assert len(payload) == 1
    line = payload[0]
    assert line["text"] == "hello there"
    assert line["start"] == pytest.approx(0.0)
    assert line["end"] == pytest.approx(0.9)
    assert line["words"] == [
        {"w": "hello", "s": 0.0, "e": 0.4},
        {"w": "there", "s": 0.5, "e": 0.9},
    ]
    # JSON-safe for the Remotion timeline.
    import json

    json.dumps(payload)


def test_caption_lines_spans_are_monotonic():
    payload = captions.caption_lines(sentence(12, step=0.4))
    for previous, current in zip(payload, payload[1:]):
        assert current["start"] >= previous["start"]


def test_caption_lines_covers_first_word_to_last_word():
    payload = captions.caption_lines([word("a", 0.0, 0.5), word("b", 1.2, 1.6)])
    assert payload[0]["start"] == pytest.approx(0.0)
    assert payload[-1]["end"] == pytest.approx(1.6)


def test_caption_lines_break_on_pause():
    words = [word("First,", 0.0, 0.4), word("then.", 0.45, 0.8), word("Later", 2.0, 2.4)]
    payload = captions.caption_lines(words)
    assert [line["text"] for line in payload] == ["First, then.", "Later"]


# --- phrase-preserving breaking -------------------------------------------
def run_words(text: str, step: float = 0.3) -> list[dict]:
    """Evenly spaced words for a sentence, as Whisper would leave them."""
    return [
        word(token, i * step, i * step + step * 0.85)
        for i, token in enumerate(text.split())
    ]


def texts(text: str) -> list[str]:
    return [line["text"] for line in captions.caption_lines(run_words(text))]


def test_break_prefers_clause_punctuation_over_char_budget():
    # The comma sits past the char budget; the comma still wins.
    lines = texts("The turbine spins, then it stops.")
    assert "spins," in lines[0]


def test_preposition_is_not_stranded_on_a_line():
    lines = texts("Your beam is full of it.")
    assert not any(line.endswith(" of") for line in lines)
    assert "Your beam is full" not in lines  # the pilot's bad break


def test_article_is_not_stranded_on_a_line():
    lines = texts("You are not a glimmer.")
    assert not any(line.endswith(" a") or line.endswith(" an") for line in lines)
    assert "You are not" in lines
    assert "a glimmer." in lines


def test_line_never_ends_on_a_function_word_when_moving_one_word_helps():
    for text in (
        "Your beam is full of it.",
        "You are not a glimmer.",
        "Most of the light is gone.",
        "It is in the way of everything.",
    ):
        for line in texts(text):
            last = captions._bare(line.split()[-1])
            assert last not in captions.FUNCTION_WORDS, (text, line)


def test_single_word_sentence_keeps_its_own_line():
    assert texts("Your beam is full of it. Most.") == ["Your beam", "is full of it.", "Most."]


def test_orphan_line_is_avoided_unless_it_is_a_sentence():
    lines = texts("You are not a glimmer.")
    for line in lines:
        if len(line.split()) == 1:
            assert line.rstrip("\"'").endswith((".", "!", "?")), line


def test_max_budgets_are_soft():
    # Every 4-word split here ends a line on a function word ("the", "in",
    # "is"), so the line runs one word long instead of making a bad break.
    lines = texts("It is in the way of everything.")
    assert max(len(line.split()) for line in lines) == captions.MAX_WORDS_PER_LINE + 1
    assert " ".join(lines) == "It is in the way of everything."
    for line in lines:
        assert captions._bare(line.split()[-1]) not in captions.FUNCTION_WORDS


def test_char_budget_tolerance_is_charged_not_forbidden():
    # One character over the budget is inside the safe area, so it is allowed
    # and priced. "Copies behind copies," (21 chars) beats "copies, each": the
    # shorter split ends on a determiner cut off from its noun.
    assert captions.CHAR_TOLERANCE == 1
    line = "Copies behind copies,"
    assert len(line) == captions.MAX_CHARS_PER_LINE + captions.CHAR_TOLERANCE
    assert texts(line) == [line]


def test_dangling_determiner_never_ends_a_line():
    # Issue 43: "copies, each" | "step dimmer." strands "each" from "step".
    lines = texts("Copies behind copies, each step dimmer.")
    assert lines == ["Copies behind copies,", "each step dimmer."]
    for line in lines:
        assert captions._bare(line.split()[-1]) not in captions.DETERMINERS
    for determiner in ("each", "every", "another", "either", "neither", "both"):
        for line in texts(f"one two three {determiner} five six seven eight nine."):
            assert captions._bare(line.split()[-1]) != determiner, line



def test_segment_boundary_is_a_hard_break():
    words = run_words("Your beam is full of it. You are not a glimmer.")
    # Segment 1 ends after "it."; segment 2 starts at "You".
    boundary = words[6]["s"]
    spans = [(0.0, boundary), (boundary, 10.0)]
    lines = captions.caption_lines(words, segment_bounds=spans)
    assert lines[0]["text"].endswith("it.") or "it." in [
        line["text"].split()[-1] for line in lines
    ]
    for previous, current in zip(lines, lines[1:]):
        assert previous["end"] <= current["start"] + 1e-9
    first_segment_text = " ".join(line["text"] for line in lines if line["start"] < boundary)
    second_segment_text = " ".join(line["text"] for line in lines if line["start"] >= boundary)
    assert first_segment_text.split()[-1] == "it."
    assert second_segment_text.split()[0] == "You"


def test_segment_bounds_never_mix_words_from_two_segments():
    words = run_words("One two. Three four.")
    spans = [(0.0, 0.3), (0.3, 10.0)]
    for line in captions.caption_lines(words, segment_bounds=spans):
        starts = [item["s"] for item in line["words"]]
        assert all(start < 0.3 for start in starts) or all(start >= 0.3 for start in starts)


def test_breaking_never_loses_or_reorders_words():
    text = (
        "Your beam is full of it. You are not a glimmer. "
        "Most of the light is gone, but the turbine spins."
    )
    flat = [token for line in texts(text) for token in line.split()]
    assert flat == text.split()


# --- landscape line shape --------------------------------------------------
# The landscape budget is 42 characters and 8 words. These tests pin the shapes
# that budget now forbids: a stranded short fragment, a line ending on a word
# that needs the next one, and a lopsided pair. Portrait never reaches them.
WIDE = {"max_chars": 42, "max_words": 8}


def texts_wide(text: str) -> list[str]:
    return [line["text"] for line in captions.caption_lines(run_words(text), **WIDE)]


def test_wide_budget_is_what_landscape_declares():
    from studio import formats

    assert WIDE["max_chars"] == formats.LANDSCAPE.caption_max_chars
    assert WIDE["max_words"] == formats.LANDSCAPE.caption_max_words


def test_wide_short_lines_are_whole_sentences():
    text = (
        "You lower a bull shark into river water and step back to watch. "
        "The river did not decide how salty the blood stays. "
        "They cross. Cold is. Not lost. Water gets in. The shark did."
    )
    lines = texts_wide(text)
    for line in lines:
        if len(line.split()) <= 3:
            assert line.endswith((".", "!", "?")), line
    assert {"They cross.", "Cold is.", "Not lost.", "Water gets in.", "The shark did."} <= set(
        lines
    )


def test_wide_line_never_ends_on_a_word_that_needs_the_next():
    text = (
        "The blood does not go the whole way down to the river's own saltiness. "
        "The salts come down with it, so the blood grows less salty than it was. "
        "The river did not decide how salty the blood stays. "
        "It keeps going past the end of your beam."
    )
    for line in texts_wide(text):
        last = line.split()[-1]
        if line.rstrip("\"'").endswith((".", "!", "?", "…")):
            continue
        bare = captions._bare(last)
        assert bare not in captions.NEVER_END_A_LINE, line
        assert bare not in captions.WIDE_NEEDS_NEXT, line
        assert not captions._is_possessive(last), line


def test_wide_keeps_a_short_sentence_that_fills_its_budget_on_one_line():
    line = "In river water the animal is heavier,"
    assert len(line) <= 42
    assert texts_wide(line) == [line]


def test_wide_pairs_are_balanced_and_long_enough():
    for text in (
        "The blood does not go the whole way down to the river's own saltiness.",
        "It keeps going past the end of your beam.",
        "A young bull shark can live in a river for years at a time.",
        "It is a row of tubes that runs from its head to its tail.",
    ):
        lines = texts_wide(text)
        for line in lines:
            assert len(line) <= 42, line
            assert captions._bare(line.split()[-1]) not in captions.NEVER_END_A_LINE, line
        if len(lines) == 2:
            assert abs(len(lines[0].split()) - len(lines[1].split())) <= 2, lines
