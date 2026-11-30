#!/usr/bin/env python3
"""Callout accuracy check (OPEN_ISSUES row 55).

A callout is a word label, keyword or number card burned into the picture and
tied to one narration line. This checks the text, never the placement. Rules:

- missing (FAIL): every content word of the label occurs somewhere in its line
  or one of its neighbours. This is the "the label says something the narration
  did not" error. The line before and after are also tried, so a label that
  lands on a cut is not punished for the anchor being one scene off.
- meaning_flip (FAIL): the sentence the label quotes carries a negation
  ("never", "not", "no", "n't", "without", "none") and the label drops it.
  Quantifiers are not judged: "HALF THE UREA" on "half of what it carries at
  sea" is accurate.
- order (WARN): every content word is present but in a different order. A
  headline may reorder for grammar ("YEARS IN A RIVER" on "in a river for
  years"); a human decides whether it still says the same thing.
- vague (WARN): every content word is abstract ("one", "organ", "part", "way")
  or there are none. "KIDNEY" and "BULL SHARK" are good labels; "ONE ORGAN" is
  not. WARN only, because no check can tell a weak label from a short one.
- timing (WARN): the label starts more than 1.0 s before its line's first word
  or after its last word. Skipped when the production has no word timing.

Checks report, never propose: a label is a creative choice, so the tool prints
what does not match and leaves the wording to a human.

Numbers compare by value, not spelling: "1.5 billion" == "one point five
billion" == "$1.5B", "40%" == "forty percent", "8x" == "eight times".

Callouts come from `film/out/callouts.json` (list of `{"line", "text",
"start", "end"}`), or, for a Remotion production with no such file, from the
timeline: its top-level `callouts` list and any scene prop named `callout`,
`callouts` or `label` (a prop's times are scene-relative).

Usage: check_callouts.py <production-dir> [--callouts PATH]
Exit: 0 clean or warnings only, 1 any FAIL, 2 nothing to check.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

TIMING_TOLERANCE = 1.0

# --- number words ------------------------------------------------------------
NUMBER_WORDS: dict[str, float] = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
SCALES: dict[str, float] = {
    "hundred": 100.0,
    "thousand": 1e3,
    "million": 1e6,
    "billion": 1e9,
    "trillion": 1e12,
}
DIGITS: dict[str, str] = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
}
SUFFIX_SCALES = {"b": "billion", "bn": "billion", "m": "million", "k": "thousand"}
UNIT_MARKS = {"%": "percent", "×": "times", "*": "times"}

# A label built only from these says nothing a viewer can picture. Concrete
# nouns ("kidney", "bull shark") are left alone: they are what a label is for.
ABSTRACT_WORDS = {
    "thing", "part", "stuff", "load", "setting", "strength", "factor", "effect",
    "level", "amount", "way", "system", "process", "one", "organ",
    "#1",  # "one" once number normalisation has run
}

# Words a label may drop without changing the claim.
STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "so", "that", "this", "these", "those",
    "it", "its", "is", "are", "was", "were", "be", "been", "being", "of", "to",
    "in", "on", "at", "for", "from", "with", "as", "by", "there", "their",
    "they", "you", "your", "we", "our", "he", "she", "his", "her", "them",
    "does", "do", "did", "has", "have", "had", "will", "would", "can", "could",
}
# Words that reverse a claim. Quantifiers ("less", "fewer", "half") are not
# here: they cannot be judged without knowing what they count.
NEGATIONS = {
    "not", "no", "never", "n't", "without", "nothing", "none",
    "cannot", "neither", "nor", "wasnt", "werent", "isnt", "arent", "dont",
    "doesnt", "didnt", "cant", "wont", "couldnt", "wouldnt", "shouldnt",
    "havent", "hasnt",
}

_NUMERIC = re.compile(r"^\$?(\d[\d,]*(?:\.\d+)?)([a-z]*)$")


# --- text normalisation ------------------------------------------------------
def _numeric_literal(token: str) -> float | None:
    """The value of a digit token ("1,500", "1.5"), or None."""
    cleaned = token.replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _tokens_for(raw: str) -> list[str]:
    """Split one raw token into comparison tokens (numbers left as digits)."""
    token = raw.strip().lower()
    if not token:
        return []
    marks = [stand_in for mark, stand_in in UNIT_MARKS.items() if token.endswith(mark)]
    for mark in UNIT_MARKS:
        token = token.removesuffix(mark)
    match = _NUMERIC.match(token)
    if match:
        digits = match.group(1).replace(",", "")
        out = [digits]
        suffix = match.group(2)
        scale = SUFFIX_SCALES.get(suffix)
        if scale:
            out.append(scale)
        elif suffix == "x":
            marks.append("times")
        return out + marks
    word = "".join(char for char in token if char.isalnum())
    return ([word] if word else []) + marks


def _is_number_token(token: str) -> bool:
    return token in NUMBER_WORDS or token in SCALES or token in DIGITS or _numeric_literal(token) is not None


def _run_value(tokens: list[str]) -> float | None:
    """Value of a run of number words and digits ("three hundred", "one point five")."""
    total = 0.0
    current = 0.0
    seen = False
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "point":
            digits = ""
            index += 1
            while index < len(tokens) and tokens[index] in DIGITS:
                digits += DIGITS[tokens[index]]
                index += 1
            if digits:
                current += float(f"0.{digits}")
                seen = True
            continue
        literal = _numeric_literal(token)
        if literal is not None:
            current += literal
            seen = True
        elif token in SCALES:
            scale = SCALES[token]
            if scale >= 1000:
                total += (current if seen else 1.0) * scale
                current = 0.0
            else:
                current = (current if seen else 1.0) * scale
            seen = True
        elif token in DIGITS:
            current += float(DIGITS[token])
            seen = True
        elif token in NUMBER_WORDS:
            current += NUMBER_WORDS[token]
            seen = True
        elif token == "and" and seen:
            pass
        else:
            return None
        index += 1
    return total + current if seen else None


def _collapse_numbers(tokens: list[str]) -> list[str]:
    """Merge each run of number tokens into one canonical "#<value>" token."""
    out: list[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if not _is_number_token(token):
            out.append(token)
            index += 1
            continue
        end = index + 1
        while end < len(tokens):
            following = tokens[end]
            if _is_number_token(following) or following == "point":
                end += 1
                continue
            if (
                following == "and"
                and end + 1 < len(tokens)
                and _is_number_token(tokens[end + 1])
            ):
                end += 1
                continue
            break
        value = _run_value(tokens[index:end])
        if value is None:
            out.append(token)
            index += 1
            continue
        out.append(f"#{value:g}")
        index = end
    return out


def _fold(token: str) -> str:
    """Fold a simple plural onto its singular: "sharks" -> "shark", "fishes" -> "fish"."""
    if token.startswith("#") or len(token) <= 3:
        return token
    if token.endswith("es") and token[:-2].endswith(("s", "x", "z", "ch", "sh")):
        return token[:-2]
    if token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def tokens(text: object) -> list[str]:
    """Comparison tokens: lowercase words, folded plurals, canonical numbers."""
    prepared = (
        str(text or "")
        .lower()
        .replace("_", " ")
        .replace("-", " ")
        .replace("°c", " celsius ")
        .replace("°f", " fahrenheit ")
        .replace("℃", " celsius ")
    )
    raw: list[str] = []
    for chunk in prepared.split():
        raw.extend(_tokens_for(chunk))
    return [_fold(token) for token in _collapse_numbers(raw)]


def content_tokens(text: object) -> list[str]:
    """Tokens that must be shown: everything but the grammar glue."""
    return [token for token in tokens(text) if token not in STOPWORDS]


def match_in_order(wanted: list[str], haystack: list[str]) -> list[int] | None:
    """Positions of `wanted` as an in-order subsequence of `haystack`, or None."""
    positions: list[int] = []
    cursor = 0
    for token in wanted:
        while cursor < len(haystack) and haystack[cursor] != token:
            cursor += 1
        if cursor >= len(haystack):
            return None
        positions.append(cursor)
        cursor += 1
    return positions


# --- data --------------------------------------------------------------------
@dataclass(frozen=True)
class Callout:
    text: str
    line: str | None = None
    start: float | None = None
    end: float | None = None
    source: str = "callouts.json"


@dataclass(frozen=True)
class Issue:
    severity: str  # "FAIL" or "WARN"
    rule: str
    line: str
    text: str
    reason: str

    def __str__(self) -> str:
        return f'{self.severity} {self.rule} {self.line} "{self.text}": {self.reason}'


@dataclass(frozen=True)
class LineData:
    """Narration lines: text, span and first/last word time, in script order."""

    texts: dict[str, str]
    spans: dict[str, tuple[float, float]]
    word_spans: dict[str, tuple[float, float]]
    order: list[str]

    def at(self, seconds: float | None) -> str | None:
        """The line a moment falls inside, else the nearest earlier line."""
        if seconds is None or not self.spans:
            return None
        for line_id in self.order:
            start, end = self.spans[line_id]
            if start <= seconds < end:
                return line_id
        before = [
            line_id for line_id in self.order if self.spans[line_id][0] <= seconds
        ]
        return before[-1] if before else self.order[0]


def _read_json(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _to_float(value: object) -> float | None:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _coerce_callout(
    item: object, source: str, offset: float = 0.0, line: str | None = None
) -> Callout | None:
    if isinstance(item, str):
        text = item.strip()
        return Callout(text=text, line=line, source=source) if text else None
    if not isinstance(item, dict):
        return None
    text = str(item.get("text") or item.get("label") or "").strip()
    if not text:
        return None
    start = _to_float(item.get("start"))
    end = _to_float(item.get("end"))
    anchor = str(item.get("line") or line or "").strip() or None
    return Callout(
        text=text,
        line=anchor,
        start=None if start is None else start + offset,
        end=None if end is None else end + offset,
        source=source,
    )


def load_callouts(prod: Path, path: Path | str | None = None) -> tuple[list[Callout], str]:
    """Callouts plus the file they came from ("" when there are none)."""
    prod = Path(prod)
    explicit = Path(path) if path is not None else prod / "film" / "out" / "callouts.json"
    listed = _read_json(explicit)
    if isinstance(listed, list):
        found = [_coerce_callout(item, explicit.name) for item in listed]
        return [call for call in found if call], str(explicit)

    timeline_path = prod / "07_timeline.json"
    timeline = _read_json(timeline_path)
    if not isinstance(timeline, dict):
        return [], ""

    collected: list[Callout] = []
    for item in timeline.get("callouts") or []:
        callout = _coerce_callout(item, "07_timeline.json callouts")
        if callout is not None:
            collected.append(callout)

    for scene in timeline.get("scenes") or []:
        if not isinstance(scene, dict):
            continue
        props = scene.get("props")
        if not isinstance(props, dict):
            continue
        offset = _to_float(scene.get("start")) or 0.0
        line_ids = scene.get("line_ids") or []
        line = str(line_ids[0]) if line_ids else None
        for key in ("callout", "callouts", "label"):
            raw = props.get(key)
            for item in raw if isinstance(raw, list) else [raw]:
                callout = _coerce_callout(item, f"07_timeline.json {key}", offset, line)
                if callout is not None:
                    collected.append(callout)
    return collected, str(timeline_path)


def _word_spans_from_brief(brief: object) -> dict[str, tuple[float, float]]:
    spans: dict[str, tuple[float, float]] = {}
    if not isinstance(brief, list):
        return spans
    for word in brief:
        if not isinstance(word, dict):
            continue
        line_id = str(word.get("line") or "")
        start = _to_float(word.get("start"))
        end = _to_float(word.get("end"))
        if not line_id or start is None or end is None:
            continue
        low, high = spans.get(line_id, (start, end))
        spans[line_id] = (min(low, start), max(high, end))
    return spans


def _word_spans_from_timing(
    timing: object, texts: dict[str, str], order: list[str]
) -> dict[str, tuple[float, float]]:
    """Line word spans from a flat word list, aligned by the script's word counts."""
    if not isinstance(timing, dict):
        return {}
    words = timing.get("words")
    if not isinstance(words, list):
        return {}
    spans: dict[str, tuple[float, float]] = {}
    cursor = 0
    for line_id in order:
        count = len(tokens(texts[line_id]))
        chunk = words[cursor : cursor + count]
        cursor += count
        if len(chunk) != count or not chunk:
            return {}
        starts = [_to_float(word.get("s")) for word in chunk]
        ends = [_to_float(word.get("e")) for word in chunk]
        if None in starts or None in ends:
            return {}
        spans[line_id] = (min(starts), max(ends))  # type: ignore[type-var]
    return spans if cursor == len(words) else {}


def load_line_data(prod: Path) -> LineData:
    """Script text, line spans and word spans, from whichever files exist."""
    prod = Path(prod)
    texts: dict[str, str] = {}
    order: list[str] = []
    spans: dict[str, tuple[float, float]] = {}

    script = _read_json(prod / "03_script.json")
    script_lines = script.get("lines") if isinstance(script, dict) else None
    for line in script_lines or []:
        if not isinstance(line, dict):
            continue
        line_id = str(line.get("id") or "").strip()
        text = str(line.get("text") or "").strip()
        if line_id and text:
            texts[line_id] = text
            order.append(line_id)

    brief = _read_json(prod / "film" / "brief" / "lines.json")
    if isinstance(brief, list):
        for line in brief:
            if not isinstance(line, dict):
                continue
            line_id = str(line.get("id") or "").strip()
            text = str(line.get("text") or "").strip()
            if not line_id or not text:
                continue
            if line_id not in texts:
                texts[line_id] = text
                order.append(line_id)
            start = _to_float(line.get("start"))
            end = _to_float(line.get("end"))
            if start is not None and end is not None and end > start:
                spans[line_id] = (start, end)

    timing = _read_json(prod / "06_audio" / "timing.json")
    if isinstance(timing, dict):
        segment = timing.get("segment_times")
        if isinstance(segment, dict):
            for line_id, value in segment.items():
                pair = value if isinstance(value, list) and len(value) == 2 else None
                if not pair:
                    continue
                start, end = _to_float(pair[0]), _to_float(pair[1])
                if start is not None and end is not None and end > start:
                    spans[str(line_id)] = (start, end)

    word_spans = _word_spans_from_brief(
        _read_json(prod / "film" / "brief" / "words.json")
    )
    if not word_spans:
        word_spans = _word_spans_from_timing(timing, texts, order)

    return LineData(texts=texts, spans=spans, word_spans=word_spans, order=order)


# --- rules -------------------------------------------------------------------
def _candidates(anchor: str | None, data: LineData) -> list[str]:
    """The anchored line, then its neighbours (a label may land on a cut)."""
    if anchor and anchor in data.order:
        index = data.order.index(anchor)
        neighbours = [anchor]
        for step in (-1, 1):
            other = index + step
            if 0 <= other < len(data.order):
                neighbours.append(data.order[other])
        return neighbours
    return []


_SENTENCE_END = re.compile(r"[.!?]+(?=\s|$)")


def _sentences(text: object) -> list[list[str]]:
    """The line split into sentences, as comparison tokens."""
    return [tokens(part) for part in _SENTENCE_END.split(str(text or "")) if tokens(part)]


def _meaning_flip(
    line_text: object, line_tokens: list[str], wanted: list[str], own: set[str]
) -> str | None:
    """The negation the label drops, if the sentence it quotes carries one."""
    if any(token in NEGATIONS for token in own):
        return None
    touched = [part for part in _sentences(line_text) if any(t in part for t in wanted)]
    for sentence in touched or [line_tokens]:
        for token in sentence:
            if token in NEGATIONS:
                return f'drops the negation "{token}"'
    return None


def _is_vague(content: list[str]) -> bool:
    """True when every content word is abstract ("one organ", "the part")."""
    return all(_fold(token) in ABSTRACT_WORDS for token in content)


def _timing_issue(callout: Callout, line_id: str, data: LineData) -> str | None:
    span = data.word_spans.get(line_id)
    if span is None or callout.start is None:
        return None
    first, last = span
    if callout.start < first - TIMING_TOLERANCE:
        return f"starts {first - callout.start:.2f} s before the line's first word"
    if callout.start > last + TIMING_TOLERANCE:
        return f"starts {callout.start - last:.2f} s after the line's last word"
    return None


def check_callouts(callouts: list[Callout], data: LineData) -> list[Issue]:
    """Every issue in `callouts`, FAIL first by rule order."""
    issues: list[Issue] = []
    for callout in callouts:
        line_id = callout.line or data.at(callout.start)
        if line_id is None or line_id not in data.texts:
            issues.append(
                Issue(
                    "FAIL",
                    "order",
                    line_id or "-",
                    callout.text,
                    "no narration line at its start time"
                    if line_id is None
                    else f"unknown line {line_id}",
                )
            )
            continue

        wanted = content_tokens(callout.text)
        own = set(tokens(callout.text))
        if not wanted:
            issues.append(
                Issue("WARN", "vague", line_id, callout.text, "no content word")
            )
            continue

        candidates = [
            (candidate, data.texts[candidate], tokens(data.texts[candidate]))
            for candidate in _candidates(line_id, data)
        ]
        missing = [
            token
            for token in wanted
            if not any(token in haystack for _, _, haystack in candidates)
        ]
        if missing:
            issues.append(
                Issue(
                    "FAIL",
                    "missing",
                    line_id,
                    callout.text,
                    "not in the line or its neighbours: " + ", ".join(missing),
                )
            )
            continue

        if _is_vague(wanted):
            issues.append(
                Issue(
                    "WARN",
                    "vague",
                    line_id,
                    callout.text,
                    "every content word is abstract",
                )
            )

        matched: tuple[str, str, list[str]] | None = None
        for candidate, text, haystack in candidates:
            if match_in_order(wanted, haystack) is not None:
                matched = (candidate, text, haystack)
                break

        if matched is None:
            issues.append(
                Issue(
                    "WARN",
                    "order",
                    line_id,
                    callout.text,
                    "reordered; check it still says the same thing",
                )
            )
            matched = (line_id, data.texts[line_id], tokens(data.texts[line_id]))

        matched_line, matched_text, haystack = matched
        flip = _meaning_flip(matched_text, haystack, wanted, own)
        if flip is not None:
            issues.append(Issue("FAIL", "meaning_flip", matched_line, callout.text, flip))

        timing = _timing_issue(callout, matched_line, data)
        if timing is not None:
            issues.append(Issue("WARN", "timing", matched_line, callout.text, timing))
    return issues


# --- cli ---------------------------------------------------------------------
def run(
    prod: Path | str,
    callouts_path: Path | str | None = None,
    out: Callable[[str], None] = print,
) -> int:
    """Check one production; returns the exit code."""
    prod = Path(prod)
    if not prod.is_dir():
        out(f"no such production: {prod}")
        return 2

    callouts, source = load_callouts(prod, callouts_path)
    if not callouts:
        out("WARN no callouts.json")
        return 0

    issues = check_callouts(callouts, load_line_data(prod))
    for issue in issues:
        out(str(issue))
    if any(issue.severity == "FAIL" for issue in issues):
        return 1
    note = f", {len(issues)} warning(s) to review" if issues else ""
    out(f"CALLOUTS_OK {len(callouts)} callouts from {Path(source).name}{note}")
    return 0


def main(argv: list[str] | None = None, out: Callable[[str], None] = print) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0].startswith("-"):
        print(
            "usage: check_callouts.py <production-dir> [--callouts PATH]",
            file=sys.stderr,
        )
        return 2
    path = Path(args[args.index("--callouts") + 1]) if "--callouts" in args else None
    return run(args[0], path, out)


if __name__ == "__main__":
    sys.exit(main())
