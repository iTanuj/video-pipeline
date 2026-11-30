"""Per-script pronunciation map, applied to the text sent to TTS only.

Kokoro (misaki G2P) read the surname "Svitko" as "S. Vitko" because its lexicon
has no entry, so it spelled the word out letter by letter (OPEN_ISSUES row 59).
A script may now carry

    "voice": {"pronunciations": {"Svitko": {"ipa": "svˈɪtkO", "say": "SVIT-koh"}}}

and `spoken_text` rewrites only the words the engine hears. Captions, word
timings and `snap_to_script` keep the script's own spelling, so the screen still
prints "Svitko".

Kokoro gets misaki's link syntax `[Svitko](/svˈɪtkO/)`; the API providers get the
plain `say` spelling. `unknown_names` lists the capitalised words a script uses
that have no entry and are not in the English lexicon, so they can be fixed
before synthesis instead of after a listen.
"""

from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

# A word as the engines see it: letters, internal apostrophes and hyphens.
_WORD = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
_POSSESSIVE = re.compile(r"['’]s\Z")
_SENTENCE_END = ".!?:;"

# Enough of the calendar and the pronoun "I" to keep the fallback quiet.
_FALLBACK_COMMON = frozenset(
    """
    Monday Tuesday Wednesday Thursday Friday Saturday Sunday
    January February March April May June July August September October November December
    I
    """.split()
)


def _entry(pronunciations: dict | None, token: str) -> tuple[dict, str, str] | None:
    """(entry, the part to replace, the suffix kept) for one written token."""
    if not isinstance(pronunciations, dict):
        return None
    candidate = pronunciations.get(token)
    if isinstance(candidate, dict):
        return candidate, token, ""
    match = _POSSESSIVE.search(token)
    if match:
        base = token[: match.start()]
        candidate = pronunciations.get(base)
        if isinstance(candidate, dict):
            return candidate, base, token[match.start() :]
    return None


def _replacement(entry: dict, core: str, provider: str) -> str | None:
    """What the engine should hear instead, or None to leave the word alone."""
    ipa = str(entry.get("ipa") or "").strip()
    say = str(entry.get("say") or "").strip()
    if provider == "kokoro":
        if ipa:
            return f"[{core}](/{ipa}/)"
        return say or None
    if provider in ("gemini", "elevenlabs"):
        return say or None
    return None


def spoken_text(text: str, pronunciations: dict | None, provider: str) -> str:
    """Rewrite whole words the engine would mispronounce; everything else is kept.

    Punctuation, casing and possessives survive ("Svitko's" -> "[Svitko](/.../)'s",
    while "Svitkovich" is a different word and is left untouched). An unknown
    provider, or an entry with no usable key, returns the text unchanged.
    """
    if not pronunciations or not isinstance(text, str):
        return text

    def swap(match: re.Match) -> str:
        found = _entry(pronunciations, match.group(0))
        if found is None:
            return match.group(0)
        entry, core, suffix = found
        spelled = _replacement(entry, core, provider)
        return match.group(0) if spelled is None else spelled + suffix

    return _WORD.sub(swap, text)


@lru_cache(maxsize=1)
def _lexicon_words() -> frozenset[str] | None:
    """misaki's English lexicon (gold + silver), or None when it cannot be read."""
    try:
        from misaki.en import Lexicon

        lexicon = Lexicon(False)
        return frozenset(lexicon.golds) | frozenset(lexicon.silvers)
    except Exception:  # not installed, or a package layout change: use the fallback
        return None


def _known(word: str) -> bool:
    words = _lexicon_words()
    if words is None:
        return word in _FALLBACK_COMMON
    return word in words


def _sentence_starts(text: str) -> set[int]:
    starts: set[int] = set()
    for match in _WORD.finditer(text):
        prefix = text[: match.start()].rstrip()
        if not prefix or prefix[-1] in _SENTENCE_END:
            starts.add(match.start())
    return starts


def _base(token: str) -> str:
    """The word with any possessive `'s` removed ("Powerball's" -> "Powerball")."""
    match = _POSSESSIVE.search(token)
    return token[: match.start()] if match else token


def unknown_names(script: dict) -> list[str]:
    """Capitalised words with no pronunciation entry and no lexicon entry, in order.

    A word is skipped when it opens a sentence (its capital is grammar, not a
    name), when `voice.pronunciations` already covers it (base word or with its
    possessive), or when misaki's English lexicon knows it. Deduplicated, first-seen
    order, reported as the base word so one entry clears every possessive form.
    """
    pronunciations = (script.get("voice") or {}).get("pronunciations") or {}
    found: list[str] = []
    for line in script.get("lines") or []:
        text = str(line.get("text", ""))
        starts = _sentence_starts(text)
        for match in _WORD.finditer(text):
            token = match.group(0)
            if match.start() in starts or not token[0].isupper():
                continue
            base = _base(token)
            if isinstance(pronunciations, dict) and (
                token in pronunciations or base in pronunciations
            ):
                continue
            if _known(base):
                continue
            if base not in found:
                found.append(base)
    return found


def main(argv: list[str] | None = None) -> int:
    """`python -m studio.pronounce <prod>`: print the names that need an entry."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print("usage: python -m studio.pronounce <production-dir>", file=sys.stderr)
        return 2
    script_path = Path(args[0]) / "03_script.json"
    if not script_path.is_file():
        print(f"no script found: {script_path}", file=sys.stderr)
        return 1
    names = unknown_names(json.loads(script_path.read_text(encoding="utf-8")))
    print(", ".join(names) if names else "(no unknown names)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
