"""Word-level caption chunking, ported from the v1 pipeline's captions.py.

Input words are `{"w": str, "s": float, "e": float}` (word, start, end in
seconds, monotonic) — the same shape the Remotion timeline's `captions` field
consumes. This module only groups words into lines; Remotion renders them.

Breaking rules, in order of preference: after sentence punctuation, after
clause punctuation, before a conjunction, at a pause of >= 0.25 s. A line never
ends on a function word, a preposition, a modal/auxiliary verb, a demonstrative
or a possessive pronoun, never breaks between a subject pronoun and its verb,
never stands alone unless that word is a whole sentence, and never exceeds
`MAX_CHARS_PER_LINE` — that budget is hard because 82 px Lilita One text wraps
to a second line on an 880 px frame past it.

Three words is the minimum a line should carry. That budget is soft: a sentence
that is only two words long stays whole, and when the character budget and the
word minimum disagree the character budget wins, because a wrapped caption is
worse than a short one.

Pure functions. No ffmpeg, no filesystem reads.
"""

from __future__ import annotations

from typing import Any, Sequence

# --- layout constants -----------------------------------------------------
# 82 px Lilita One on an 880 px-wide safe area fits 20 characters on one line.
# Past that the renderer wraps, which is the "make." alone bug from the pilot.
MAX_CHARS_PER_LINE = 20
# The budget is hard for a line of two or more words, but it is charged rather
# than forbidden at +1: 21 characters still sits inside the 880 px safe area,
# and taking it beats the alternative break, which strands a two-word remnant.
# Anything longer wraps to a second rendered line, which is the bug this
# budget exists to prevent.
CHAR_TOLERANCE = 1
MAX_WORDS_PER_LINE = 4
MIN_WORDS_PER_LINE = 3
GAP_BREAK_SECONDS = 0.4  # a clause pause this long ends a line
PAUSE_BREAK_SECONDS = 0.25  # a pause this long is a preferred break point
MIN_WORD_SECONDS = 0.08  # zero-length tokens still need a visible slice
SOFT_WORD_OVERFLOW = 1  # a line may run one word long to avoid a bad break
SHORT_TAIL_MAX_CHARS = 7  # a sentence's last <=2 words may not ride alone

# --- lexical classes ------------------------------------------------------
SENTENCE_END = ".!?…"
CLAUSE_END = ",;:—–"

CONJUNCTIONS = frozenset(
    {
        "and",
        "but",
        "or",
        "so",
        "yet",
        "because",
        "while",
        "when",
        "if",
        "then",
    }
)
PREPOSITIONS = frozenset(
    {
        "of",
        "to",
        "in",
        "on",
        "at",
        "for",
        "with",
        "from",
        "by",
        "into",
        "over",
        "under",
        "about",
        "through",
        "after",
        "before",
        "between",
        "during",
        "without",
    }
)
# Words that must not be stranded at the end of a caption line.
FUNCTION_WORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "of",
        "to",
        "in",
        "on",
        "at",
        "is",
        "are",
        "was",
        "were",
        "your",
        "my",
        "its",
        "their",
        "our",
        "his",
        "her",
        "and",
        "but",
        "or",
    }
)
# Modal and auxiliary verbs: a line that ends on one of these is a dangling
# helper ("and eyes that can" | "see it."), which reads as a stutter.
MODAL_AUXILIARY = frozenset(
    {
        "can",
        "could",
        "will",
        "would",
        "shall",
        "should",
        "must",
        "may",
        "might",
        "do",
        "does",
        "did",
        "has",
        "have",
        "had",
        "be",
        "been",
        "am",
        "can't",
        "cannot",
        "won't",
        "don't",
        "doesn't",
        "didn't",
        "isn't",
        "aren't",
        "wasn't",
        "weren't",
    }
)
# Demonstratives and object pronouns also read as a stutter at a line end
# ("Nothing you" | "can see" | "is looking back.").
DANGLING_WORDS = frozenset({"that", "you", "this", "which", "who"})
# Quantifying determiners want to LEAD their noun, so a line may not end on one
# either: "copies, each" | "step dimmer." detaches the determiner from the word
# it modifies. They are priced like a function word but are not in
# FUNCTION_WORDS, because a line that STARTS on "each" is the good break.
DETERMINERS = frozenset({"each", "every", "another", "either", "neither", "both"})
# Negations read badly as a line end ("...never" | "sees it coming."), but
# "You are not" is a legitimate line, so they are priced below a hard block.
NEGATIONS = frozenset({"never", "not", "no"})
# Subject pronouns and the verbs they govern. Splitting between the pair
# ("Nothing you" | "can see") leaves the verb without its subject.
SUBJECT_PRONOUNS = frozenset(
    {"i", "you", "he", "she", "it", "we", "they", "nothing", "something", "everything"}
)

Word = dict[str, Any]  # {"w": str, "s": float, "e": float}
CaptionLine = dict[str, Any]  # {"text", "start", "end", "words": [...]}

# Break costs. Lower is better; a break is only taken when a line must end.
COST_ENDING_ON_FUNCTION = 1000.0
COST_ENDING_ON_MODAL = 1000.0  # "...that can" | "see it."
COST_ENDING_ON_PREPOSITION = 900.0  # "built for" | "the faintest light."
COST_ENDING_ON_DANGLING = 1000.0  # "Nothing you" | "can see"
COST_ENDING_ON_NEGATION = 800.0  # "...never" | "sees it coming."
COST_SPLIT_PRONOUN_VERB = 800.0  # "Nothing you" | "can see" (pair <= 12 chars)
# A preposition phrase cut down to two words is the pilot's "is full" | "of it."
# Reading it costs more than a two-word line, so it is priced accordingly.
COST_STRANDED_PREPOSITION = 900.0
# A two-word line costs more than ending on a negation: "Its dinner never" |
# "sees it coming." beats "Its dinner" | "never sees" | "it coming.".
COST_SHORT_LINE = 850.0
# A two-word tail behind a full-length head is a runt ("...never sees" |
# "it coming."): the object is orphaned from its verb.
COST_RUNT_TAIL = 90.0
# The last word of a sentence may not ride alone on its own line
# ("four words of setup" | "light."), which the orphan penalty below catches
# only when the tail happens to be one word long.
COST_SHORT_SENTENCE_TAIL = 2_000.0
# A one-word line is only acceptable when that word is a whole sentence, so
# the orphan penalty also outranks every other signal.
COST_ORPHAN = 1200.0
COST_OVERFLOW_WORD = 40.0
COST_OVERFLOW_CHAR = 6.0
COST_STARTING_ON_FUNCTION = 25.0
BONUS_CONJUNCTION = 35.0
BONUS_PREPOSITION = 20.0
BONUS_CLAUSE_PUNCTUATION = 45.0
BONUS_PAUSE = 20.0

# Words a line may not end on even after splitting, so the split is undone and
# the neighbouring line absorbs it. Negations stay out of this set: "You are
# not" is a legitimate short line, so they are only priced (`COST_ENDING_ON_
# NEGATION`), never merged away.
NEVER_END_A_LINE = (
    FUNCTION_WORDS | PREPOSITIONS | MODAL_AUXILIARY | DANGLING_WORDS | DETERMINERS
)
# A merge may exceed the basic word budget, but not without bound.
MERGE_MAX_EXTRA_WORDS = 2
PRONOUN_VERB_PAIR_MAX_CHARS = 12

# --- wide (landscape) lines ----------------------------------------------
# The landscape frame has room for 42 characters, which changes the problem:
# a break that strands a three-word fragment or leaves a function word hanging
# can almost always be fixed by moving one word, so those shapes become hard
# penalties instead of prices. Portrait never reaches any of this: its budget
# is 20 characters and 4 words, below the threshold below.
WIDE_MIN_MAX_WORDS = MAX_WORDS_PER_LINE + 2  # 6: no portrait call asks for this
WIDE_SHORT_LINE_WORDS = 3  # a line this short must be a sentence or a clause
WIDE_BALANCE_COST = 12.0  # per word of length difference inside a pair
WIDE_COST_NEEDS_NEXT = 5_000.0  # a break that hangs a word on the next line
WIDE_COST_SHORT_LINE = 5_000.0  # a fragment too short to read as a line
# A short line is worse as a tail than as an opener ("...the end" | "of your
# beam." reads as a stray fragment; "and it keeps going" | "past the end."
# reads as a sentence), so a stranded last line costs more than a short one.
WIDE_COST_SHORT_TAIL = WIDE_COST_SHORT_LINE * 1.5
# Words the portrait table does not know need their next word: comparatives
# ("less salty than"), degree adverbs ("more", "very"), particles ("way down",
# "past the end") and quantifiers ("all of it"). A line may not end on one.
WIDE_NEEDS_NEXT = frozenset(
    {
        "than",
        "how",
        "less",
        "least",
        "more",
        "most",
        "very",
        "as",
        "too",
        "such",
        "much",
        "many",
        "all",
        "some",
        "any",
        "just",
        "only",
        "still",
        "even",
        "also",
        "down",
        "up",
        "out",
        "off",
        "away",
        "back",
        "past",
        "across",
        "along",
        "against",
        "around",
        "below",
        "above",
        "inside",
        "outside",
        "toward",
        "towards",
        "like",
        "near",
        "since",
        "until",
        "upon",
        "within",
        "without",
        "between",
        "during",
    }
)


def _normalize_words(words: Sequence[dict[str, Any]]) -> list[Word]:
    """Validate, clamp, sort and de-symbolise raw word records.

    Accepts both the new `{"w","s","e"}` shape and the old `{"word","start","end"}`
    shape so v1 fixtures keep working.
    """
    cleaned: list[Word] = []
    for raw in words:
        text = str(raw.get("w") or raw.get("word", "")).strip()
        if not text:
            continue
        try:
            start = max(0.0, float(raw.get("s", raw.get("start", 0.0))))
            end = float(raw.get("e", raw.get("end", start)))
        except (TypeError, ValueError):
            continue
        if end <= start:
            end = start + MIN_WORD_SECONDS
        cleaned.append({"w": text, "s": start, "e": max(end, start)})
    cleaned.sort(key=lambda item: (item["s"], item["e"]))
    return _merge_symbol_tokens(cleaned)


def _is_symbol_token(text: str) -> bool:
    """True for tokens that should never stand alone on screen.

    Whisper sometimes emits a bare `%`, `$`, `-` or `°` as its own word, which
    would render as "40 %". Anything with no letter or digit belongs to the word
    before it, and so does a token that opens with `%` ("%of", "%.").
    Thousands separators split the same way ("4" + ",000" renders as
    "4 ,000"), so a leading `,` or `.` followed by a digit also merges.
    """
    if text.startswith("%"):
        return True
    if len(text) > 1 and text[0] in ",." and text[1].isdigit():
        return True
    return not any(char.isalnum() for char in text)


def _merge_symbol_tokens(words: list[Word]) -> list[Word]:
    """Fold symbol-only tokens into the preceding word, widening its span."""
    merged: list[Word] = []
    for word in words:
        if merged and _is_symbol_token(word["w"]):
            previous = merged[-1]
            previous["w"] = f"{previous['w']}{word['w']}"
            previous["s"] = min(previous["s"], word["s"])
            previous["e"] = max(previous["e"], word["e"])
            continue
        merged.append(word)
    return merged


# --- lexical helpers -------------------------------------------------------
def _bare(token: str) -> str:
    """Lowercase token with surrounding punctuation removed ("'And," -> "and")."""
    return token.strip("\"'“”‘’()[]…—–,.;:!?").lower()


def _ends_word_with(word: str, marks: str) -> bool:
    stripped = word.rstrip("\"'“”‘’)]")
    return stripped[-1:] in marks


def _ends_with_pause(word: str) -> bool:
    return _ends_word_with(word, SENTENCE_END + CLAUSE_END)


def _ends_sentence(word: str) -> bool:
    return _ends_word_with(word, SENTENCE_END)


def _line_text(line: Sequence[Word]) -> str:
    return " ".join(word["w"] for word in line)


def _pause_before(chunk: Sequence[Word], index: int) -> float:
    if index <= 0:
        return 0.0
    return chunk[index]["s"] - chunk[index - 1]["e"]


def _is_never_end(token: str) -> bool:
    """Would ending a line on this word read as a stutter?"""
    return _bare(token) in NEVER_END_A_LINE


def _is_possessive(token: str) -> bool:
    """True for "river's": a possessive must stay on the line of its noun."""
    return _bare(token).endswith(("'s", "’s"))


def _wide(max_words: int) -> bool:
    """Is this call asking for landscape lines (a budget portrait never uses)?"""
    return max_words >= WIDE_MIN_MAX_WORDS


def _needs_next_word(token: str) -> bool:
    """True when ending a line on `token` would strand it from its phrase."""
    if _ends_sentence(token):
        return False  # "...than it was." closes a sentence, so the line may end
    bare = _bare(token)
    return (
        _is_never_end(token)
        or _is_possessive(token)
        or bare in WIDE_NEEDS_NEXT
        or bare in CONJUNCTIONS
    )


def _sentence_tail_is_short(sentence: Sequence[Word]) -> bool:
    """True when only the last word, or the last two, can cover a sentence end.

    The pilot's "built for the faintest | light." and "never sees | it
    coming." both leave a short, semantically empty remnant behind a full line.
    Length is measured on the rendered token, punctuation included: "light."
    and "coming." qualify, "glimmer." does not.
    """
    return len(sentence) >= 2 and len(sentence[-1]["w"]) <= SHORT_TAIL_MAX_CHARS


def _splits_pronoun_from_verb(chunk: Sequence[Word], split: int) -> bool:
    """Is `split` between a subject pronoun and the verb that follows it?"""
    left = _bare(chunk[split - 1]["w"])
    right = _bare(chunk[split]["w"])
    if left not in SUBJECT_PRONOUNS:
        return False
    if len(left) + len(right) > PRONOUN_VERB_PAIR_MAX_CHARS:
        return False
    return right not in PREPOSITIONS and right not in FUNCTION_WORDS


def _may_stand_short(line: Sequence[Word], whole_chunk: bool) -> bool:
    """Is a line of `WIDE_SHORT_LINE_WORDS` words or fewer acceptable?

    Only a whole sentence: a hard chunk is a sentence or a script segment, so a
    chunk that fits on one short line is whole by construction ("They cross.",
    "Cold is.", "Not lost."). Every other three-word line is a fragment the
    next word belongs to, so it is merged or the pair is rebalanced.
    """
    return len(line) > WIDE_SHORT_LINE_WORDS or whole_chunk


def _break_cost(
    chunk: Sequence[Word],
    split: int,
    max_chars: int,
    max_words: int,
    wide: bool = False,
) -> float:
    """Cost of breaking `chunk` after `split` words (0 < split < len(chunk))."""
    head = chunk[:split]
    tail = chunk[split:]
    cost = 0.0

    head_text = _line_text(head)
    # The character budget is hard up to `CHAR_TOLERANCE`: a caption that wraps
    # to two lines is worse than any break this cost function can produce, but
    # one character over still sits inside the safe area and is cheaper than
    # the break it replaces. A single word longer than the budget has nowhere
    # else to go, so it is always allowed.
    if len(head) > 1 and len(head_text) > max_chars + CHAR_TOLERANCE:
        return float("inf")
    # Landscape has a proven 42-character ceiling, so the tolerance above is
    # not available there: the extra character could wrap the row.
    if wide and len(head) > 1 and len(head_text) > max_chars:
        return float("inf")

    overflow_words = max(0, len(head) - max_words)
    if overflow_words > SOFT_WORD_OVERFLOW:
        return float("inf")
    cost += COST_OVERFLOW_WORD * overflow_words
    cost += COST_OVERFLOW_CHAR * max(0, len(head_text) - max_chars)

    last = head[-1]["w"]
    bare_last = _bare(last)
    if bare_last in FUNCTION_WORDS:
        cost += COST_ENDING_ON_FUNCTION
    elif bare_last in MODAL_AUXILIARY:
        cost += COST_ENDING_ON_MODAL
    elif bare_last in DANGLING_WORDS:
        cost += COST_ENDING_ON_DANGLING
    elif bare_last in PREPOSITIONS:
        cost += COST_ENDING_ON_PREPOSITION
    elif bare_last in NEGATIONS:
        cost += COST_ENDING_ON_NEGATION
    elif bare_last in DETERMINERS:
        # "copies, each" | "step dimmer.": the determiner is cut off from its noun
        cost += COST_ENDING_ON_FUNCTION
    if _ends_with_pause(last):
        cost -= BONUS_CLAUSE_PUNCTUATION

    lead = _bare(tail[0]["w"])
    if lead in CONJUNCTIONS:
        cost -= BONUS_CONJUNCTION
    elif lead in PREPOSITIONS:
        # A preposition may open a line only when its phrase can stand alone;
        # a stranded "of it." is exactly the pilot bug.
        if len(tail) <= 2:
            cost += COST_STRANDED_PREPOSITION
        else:
            cost -= BONUS_PREPOSITION
    elif lead in FUNCTION_WORDS:
        cost += COST_STARTING_ON_FUNCTION

    if _splits_pronoun_from_verb(chunk, split):
        # Wide lines read "it," as a clause end, so the word after it is not
        # the verb of "it": ("with it," | "so the blood ...") is a good break.
        if not (wide and _ends_with_pause(last)):
            cost += COST_SPLIT_PRONOUN_VERB

    if _pause_before(chunk, split) >= PAUSE_BREAK_SECONDS:
        cost -= BONUS_PAUSE

    if len(head) < MIN_WORDS_PER_LINE and not _ends_sentence(last):
        cost += COST_SHORT_LINE
    if len(head) == 1 and not _ends_sentence(head[0]["w"]):
        cost += COST_ORPHAN
    if len(tail) == 1 and not _ends_sentence(tail[0]["w"]):
        cost += COST_ORPHAN
    # A full-length head followed by a one- or two-word remnant leaves the
    # object of the sentence on its own line.
    if len(head) >= 3 and len(tail) <= 2 and not _ends_sentence(last):
        if len(tail) == 1 or _sentence_tail_is_short(tail):
            cost += COST_RUNT_TAIL

    if wide:
        # `head` is never the whole chunk here: a short head is a fragment.
        if len(head) <= WIDE_SHORT_LINE_WORDS:
            cost += WIDE_COST_SHORT_LINE
        if _needs_next_word(last):
            cost += WIDE_COST_NEEDS_NEXT
        cost += WIDE_BALANCE_COST * abs(len(head) - len(tail))

    return cost


def _fallback_split(
    chunk: Sequence[Word], max_chars: int, max_words: int, wide: bool = False
) -> int:
    """Longest head that fits the hard character budget when every break is bad."""
    upper = min(len(chunk) - 1, max_words + SOFT_WORD_OVERFLOW)
    stranded: int | None = None
    for split in range(upper, 0, -1):
        if len(_line_text(chunk[:split])) <= max_chars:
            if wide and len(chunk) - split <= WIDE_SHORT_LINE_WORDS:
                stranded = stranded or split
                continue
            return split
    return stranded or 1


def _terminal_cost(
    chunk: Sequence[Word],
    line: Sequence[Word],
    wide: bool = False,
) -> float:
    """Penalty for the last line of a chunk, which no break cost covers.

    A trailing one-word fragment ("...animals" | "make.") has no break after it
    to be priced, so the splitter would happily leave it stranded. The one
    exception is a chunk that is itself a single word: "Most." is a whole
    sentence and belongs on its own line.
    """
    if not line:
        return 0.0
    if wide:
        cost = 0.0
        if not _may_stand_short(line, len(line) == len(chunk)):
            cost += WIDE_COST_SHORT_TAIL
        if _needs_next_word(line[-1]["w"]):
            cost += WIDE_COST_NEEDS_NEXT
        return cost
    if len(line) == len(chunk):
        return 0.0
    if len(line) == 1:
        return COST_ORPHAN
    if len(line) < MIN_WORDS_PER_LINE and not _ends_sentence(line[-1]["w"]):
        return COST_SHORT_LINE
    return 0.0


def _best_partition(
    chunk: Sequence[Word],
    start: int,
    max_chars: int,
    max_words: int,
    memo: dict[int, tuple[float, list[list[Word]]]],
    wide: bool = False,
) -> tuple[float, list[list[Word]]]:
    """Cheapest way to lay out `chunk[start:]` as caption lines.

    A greedy splitter cannot recover from a locally cheap break that leaves an
    unreadable remnant three words later ("Down here, light" | "is something
    animals" | "make."). Looking at the whole remainder fixes that at the cost
    of a memo dict; captions are short enough that this stays trivial.
    """
    remaining = chunk[start:]
    if not remaining:
        return 0.0, []
    if start in memo:
        return memo[start]

    text = _line_text(remaining)
    # Wide lines may run one word over the budget, exactly like a break may
    # (`SOFT_WORD_OVERFLOW`): a whole sentence that closes two characters
    # before the character ceiling reads better on one line than cut in two.
    word_cap = max_words + (SOFT_WORD_OVERFLOW if wide else 0)
    fits = len(remaining) <= word_cap and (
        len(text) <= max_chars if wide else len(text) <= max_chars + CHAR_TOLERANCE
    )
    if fits:
        cost = _terminal_cost(chunk, remaining, wide)
        cost += COST_OVERFLOW_CHAR * max(0, len(text) - max_chars)
        memo[start] = (cost, [list(remaining)])
        return memo[start]

    upper = min(len(remaining) - 1, max_words + SOFT_WORD_OVERFLOW)
    best_cost = float("inf")
    best_lines: list[list[Word]] = []
    for take in range(1, upper + 1):
        head_cost = _break_cost(remaining, take, max_chars, max_words, wide)
        if head_cost == float("inf"):
            continue
        tail_cost, tail_lines = _best_partition(
            chunk, start + take, max_chars, max_words, memo, wide
        )
        total = head_cost + tail_cost
        # `<=` keeps the longest first line among equal costs.
        if total <= best_cost:
            best_cost = total
            best_lines = [list(remaining[:take])] + tail_lines

    if best_cost == float("inf"):
        take = _fallback_split(remaining, max_chars, max_words, wide)
        tail_cost, tail_lines = _best_partition(
            chunk, start + take, max_chars, max_words, memo, wide
        )
        best_cost = tail_cost
        best_lines = [list(remaining[:take])] + tail_lines

    memo[start] = (best_cost, best_lines)
    return memo[start]


def _split_chunk(
    chunk: list[Word], max_chars: int, max_words: int
) -> list[list[Word]]:
    """Break one hard chunk into lines, only as far as the budgets require."""
    if len(chunk) <= 1:
        return [chunk] if chunk else []
    wide = _wide(max_words)
    return _best_partition(chunk, 0, max_chars, max_words, {}, wide)[1]


def _can_absorb(
    head: Sequence[Word], tail: Sequence[Word], max_chars: int, max_words: int
) -> bool:
    """Is every word of `tail` allowed onto `head`'s line, given the budgets?

    The word budget may stretch by `MERGE_MAX_EXTRA_WORDS` to avoid a stutter,
    but the character budget never does: it is what keeps the caption on one
    rendered line.
    """
    if len(head) + len(tail) > max_words + MERGE_MAX_EXTRA_WORDS:
        return False
    return len(_line_text(list(head) + list(tail))) <= max_chars


def _merge_bad_breaks(
    lines: list[list[Word]], max_chars: int, max_words: int, wide: bool = False
) -> list[list[Word]]:
    """Fold a line into its predecessor when the break before it is unusable.

    The splitter prices bad breaks but cannot always avoid them, and the pilot
    showed what that costs: "light." and "you." flashing alone on screen. A
    line that is a single non-sentence word, or a two-word remnant behind a
    full-length one, is absorbed by the previous line — exceeding the word
    budget rather than shipping a stutter. A break that ends on a
    function/preposition/modal/dangling word is also undone when the following
    line is too short to carry itself.

    Wide (landscape) lines add two reasons to fold: a line of three words or
    fewer that is not a whole sentence ("to its tail."), and a break that hangs
    a possessive or a comparative from its phrase ("the river's" | "own salt").

    Callers pass one hard chunk at a time: a sentence end or a segment
    boundary is never merged across.
    """
    if len(lines) <= 1:
        return lines

    merged: list[list[Word]] = [list(lines[0])]
    for line in lines[1:]:
        head = merged[-1]
        orphan = len(line) == 1 and not _ends_sentence(line[0]["w"])
        runt = (
            not _ends_sentence(head[-1]["w"])
            and len(head) >= 3
            and len(line) <= 2
            and (len(line) == 1 or _sentence_tail_is_short(line))
        )
        stutter = len(line) < MIN_WORDS_PER_LINE and _is_never_end(head[-1]["w"])
        if wide:
            short = len(line) <= WIDE_SHORT_LINE_WORDS
            hanging = _needs_next_word(head[-1]["w"])
            if (short or hanging) and _can_absorb(head, line, max_chars, max_words):
                head.extend(line)
                continue
        if (orphan or runt or stutter) and _can_absorb(head, line, max_chars, max_words):
            head.extend(line)
            continue
        merged.append(list(line))
    return merged


def _hard_breaks(
    words: list[Word],
    gap_break: float,
    segment_bounds: Sequence[tuple[float, float]] | None,
) -> list[list[Word]]:
    """Split words where a caption line may never continue.

    Three things end a chunk: a sentence-ending punctuation mark, a clause pause
    longer than `gap_break`, and a script segment boundary (a hard break by
    definition — a line never spans two segments).
    """
    if not words:
        return []

    spans = list(segment_bounds or [])
    chunks: list[list[Word]] = []
    current: list[Word] = []
    previous_span: int | None = None

    for index, word in enumerate(words):
        span = _span_index(spans, word["s"]) if spans else None
        if current and (span != previous_span):
            chunks.append(current)
            current = []
        current.append(word)
        previous_span = span

        ends_sentence = _ends_sentence(word["w"])
        next_gap = (
            words[index + 1]["s"] - word["e"] if index + 1 < len(words) else 0.0
        )
        clause_pause = _ends_with_pause(word["w"]) and next_gap > gap_break
        if ends_sentence or clause_pause:
            chunks.append(current)
            current = []

    if current:
        chunks.append(current)
    return chunks


def _span_index(spans: Sequence[tuple[float, float]], start: float) -> int:
    """Index of the segment span containing `start` (-1 before the first span).

    Spans are matched by their start only, latest first, so a word landing
    exactly on a shared boundary belongs to the segment that starts there
    rather than to the one that ends there.
    """
    for index in range(len(spans) - 1, -1, -1):
        if start >= spans[index][0] - 1e-9:
            return index
    return -1


def chunk_words(
    words: Sequence[dict[str, Any]],
    max_chars: int = MAX_CHARS_PER_LINE,
    max_words: int = MAX_WORDS_PER_LINE,
    gap_break: float = GAP_BREAK_SECONDS,
    segment_bounds: Sequence[tuple[float, float]] | None = None,
) -> list[list[Word]]:
    """Group words into caption lines that keep phrases intact.

    `max_chars` is hard: a line never exceeds it unless it is a single word
    longer than the budget. `max_words` is soft: a line may run one word long
    rather than end on a function word or start the next line with a stranded
    preposition. `segment_bounds` is an optional list of `(start, end)`
    script-segment spans; words in different spans never share a line.
    """
    if max_words < 1:
        raise ValueError("max_words must be at least 1")
    if max_chars < 1:
        raise ValueError("max_chars must be at least 1")

    lines: list[list[Word]] = []
    wide = _wide(max_words)
    for chunk in _hard_breaks(_normalize_words(words), gap_break, segment_bounds):
        lines.extend(
            _merge_bad_breaks(
                _split_chunk(chunk, max_chars, max_words), max_chars, max_words, wide
            )
        )
    return lines


def caption_lines(
    words: Sequence[dict[str, Any]],
    max_chars: int = MAX_CHARS_PER_LINE,
    max_words: int = MAX_WORDS_PER_LINE,
    segment_bounds: Sequence[tuple[float, float]] | None = None,
) -> list[CaptionLine]:
    """Build the `captions` payload for the Remotion timeline.

    Each line is `{"text", "start", "end", "words": [...]}` with absolute
    programme times in seconds. `words` keeps the per-word `{"w","s","e"}`
    slices so the renderer can do karaoke-style highlighting.
    """
    return [
        {
            "text": _line_text(line),
            "start": line[0]["s"],
            "end": line[-1]["e"],
            "words": [dict(word) for word in line],
        }
        for line in chunk_words(
            words,
            max_chars=max_chars,
            max_words=max_words,
            segment_bounds=segment_bounds,
        )
    ]
