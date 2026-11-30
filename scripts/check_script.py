#!/usr/bin/env python3
"""Deterministic stage-3 acceptance checks for productions/<slug>/03_script.json.

Usage: check_script.py <production-dir> [--ban C36,C67] [--words 125-150] [--format short] [--legacy]
--format short applies the Short rules on top of every other rule: 110-150 words by default,
target_seconds 40-70, the first line restates the cover question and the last line asks the viewer one.
--legacy downgrades missing long-form retention keys to warnings and skips the whole-script integrity checks (W1-W4) that scripts written
before video #2 do not carry (`state`, `subject`, `self_check.absolutes`).
Exit 0 = ACCEPT_OK, 1 = failures (all listed). See knowledge/STORYTELLING_RULES.md §9.
"""
import json
import re
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parent.parent
UK = r"\b(colours?|grey|metres?|centimetres?|behaviour|favourite|neighbour|recognise|realise|organise|centre|honour|armour)\b"
BANNED_PHRASES = ["imagine", "did you know", "hypothetical", "in theory", "pretend"]
# W2: words that turn a finding into a law. Each use must be licensed (self_check.absolutes).
ABSOLUTES = r"\b(never|always|every|everything|all|nothing|nobody|no one|neither|none|only|forever|cannot|can't|exactly|completely)\b"
# Hedge words in a claim that must not silently vanish from the spoken line.
HEDGES = r"\b(mainly|mostly|main|often|usually|may|might|some|most|many|largely|tends?|typically|in most cases|can)\b"
# W3: personal pronouns that need a spoken antecedent.
PRONOUNS = r"\b(he|she|him|her|his|hers|they|them|their)\b"
# Research claims built by reasoning rather than read on a page.
DERIVED = r"(synthesis|inference|inferred|arithmetic|my own|applied to|geometry applied)"

# Long-form retention checks (rules R1-R7). Shorts (target_seconds < 180) skip them.
LONGFORM_MIN_SECONDS = 180
DEFAULT_WPS = 2.5
HOOK_SECONDS = 15
STOPWORDS = frozenset("""
a an the and or but if then than that this these those it its is are was were be been being
of to in on at for with from by as into over under about after before when what which who whom
whose why how you your yours we our us they them their he she his her i me my not no so just do
does did done have has had can could would should will shall may might must more most very out up
down off again once all any some each other same too only own such there here
""".split())
THROAT_CLEARING = ["in this video", "welcome", "today we", "let's dive", "subscribe",
                   "before we begin", "hey guys", "what's up"]
HYPE = ["you should buy", "you should invest", "invest in", "guaranteed", "cure", "cures",
        "doctors hate", "get rich", "risk-free", "this one trick"]
HYPE_RE = re.compile(r"\b(?:" + "|".join(p.replace(" ", r"\s+") for p in HYPE) + r")\b", re.I)


def parse_claims(research: str) -> dict[str, dict]:
    """C-id -> {conf: H|M|L|?, derived: bool, statement: bold sentence}."""
    out = {}
    for part in re.split(r"\n(?=\*\*C\d+\.)", research):
        m = re.match(r"\*\*(C\d+)\.\s*(.*?)\*\*", part, re.S)
        if not m:
            continue
        c = re.search(r"Confidence\s+([HML])\b(.*)", part)
        kind = re.search(r"Kind:\s*(measured|quoted|derived|synthesis)", part)
        derived = bool(kind and kind.group(1) in ("derived", "synthesis")) or bool(
            c and re.search(DERIVED, c.group(2), re.I))
        out[m.group(1)] = {"conf": c.group(1) if c else "?", "derived": derived,
                           "statement": m.group(2)}
    return out


def whole_script_checks(script: dict, claims: dict, errs: list[str], warns: list[str]) -> None:
    lines = script["lines"]
    sc = script.get("self_check") or {}

    # W1 state ledger: a line whose state did not change may only name the CURRENT value.
    keys = None
    prev: dict = {}
    vocab: dict[str, set] = {}
    for l in lines:
        st = l.get("state")
        if not isinstance(st, dict) or not st:
            errs.append(f"W1 {l['id']}: missing `state` (tracked properties at the END of the line)")
            continue
        keys = keys or set(st)
        if set(st) != keys:
            errs.append(f"W1 {l['id']}: state keys {sorted(st)} != {sorted(keys)}")
        for k, v in st.items():
            vocab.setdefault(k, set()).add(str(v).lower())
    for l in lines:
        st = {k: str(v).lower() for k, v in (l.get("state") or {}).items()}
        text = l["text"].lower()
        for k, cur in st.items():
            if prev.get(k) == cur:
                for other in vocab[k] - {cur}:
                    if re.search(rf"\b{re.escape(other)}\b", text):
                        errs.append(f"W1 {l['id']}: says {other!r} but {k} is still {cur!r} "
                                    f"(no line changed it)")
        prev = st or prev

    # W2 absolutes need a licence: listed in self_check.absolutes AND backed by an H claim that was read, not derived.
    listed = {a.get("line") for a in sc.get("absolutes", []) if isinstance(a, dict)}
    for l in lines:
        hits = re.findall(ABSOLUTES, l["text"], re.I)
        if not hits or not l.get("claim_ids"):
            continue
        if l["id"] not in listed:
            errs.append(f"W2 {l['id']}: absolute {hits} not listed in self_check.absolutes")
        solid = [c for c in l["claim_ids"] if claims.get(c, {}).get("conf") == "H"
                 and not claims[c]["derived"]]
        if not solid:
            errs.append(f"W2 {l['id']}: absolute {hits} rests only on M/derived claims "
                        f"{l['claim_ids']}; cite the H mechanism claim or soften the line")
    for l in lines:
        for c in l.get("claim_ids", []):
            st = claims.get(c, {}).get("statement", "")
            if re.search(HEDGES, st, re.I) and not re.search(HEDGES, l["text"], re.I) \
                    and re.search(ABSOLUTES + r"|\b(isn't|is not|not|no)\b", l["text"], re.I):
                warns.append(f"W2 {l['id']}: claim {c} is hedged ({re.search(HEDGES, st, re.I).group(0)!r}) "
                             f"but the line states it flat: {l['text']!r}")

    # W3 the audio must stand alone: no pronoun before the subject is SPOKEN.
    subject = [s.lower() for s in ([script.get("subject")] + script.get("subject_aliases", [])) if s]
    if not subject:
        errs.append("W3: top-level `subject` (spoken noun for the main character) missing")
    else:
        for l in lines:
            t = l["text"].lower()
            if any(re.search(rf"\b{re.escape(s)}", t) for s in subject):
                break
            if re.search(PRONOUNS, t):
                errs.append(f"W3 {l['id']}: pronoun before the subject ({subject[0]!r}) is ever spoken: "
                            f"{l['text']!r} (the on-screen title does not count)")
                break
        else:
            errs.append(f"W3: subject {subject[0]!r} is never spoken")

    # W4 every beat comes from the selected arc, or is declared.
    if "added_beats" not in sc:
        errs.append("W4: self_check.added_beats missing (list beats not in the selected story_arc, or [])")


def spoken_wps(script: dict) -> float:
    """Words per second: an explicit words_per_second/wps (or per-minute) key, else 2.5."""
    for src in (script, script.get("voice") or {}):
        if not isinstance(src, dict):
            continue
        for key, val in src.items():
            if isinstance(val, bool) or not isinstance(val, (int, float)) or val <= 0:
                continue
            k = str(key).lower()
            if k in ("words_per_second", "wps"):
                return float(val)
            if k in ("words_per_minute", "wpm"):
                return float(val) / 60.0
    return DEFAULT_WPS


def content_words(text: str) -> set[str]:
    """Words of 4+ letters that are not stopwords; the shareable meaning of a phrase."""
    return {w for w in re.findall(r"[a-z]+", text.lower()) if len(w) >= 4 and w not in STOPWORDS}


def line_offsets(lines: list[dict]) -> dict[str, tuple[int, int]]:
    """line id -> (word index where it starts, where it ends), in spoken order."""
    out, pos = {}, 0
    for l in lines:
        n = len(l["text"].split())
        out[l["id"]] = (pos, pos + n)
        pos += n
    return out


def chapter_line_ids(chapter: dict) -> list[str]:
    raw = chapter.get("lines", "")
    if isinstance(raw, str):
        return [x.strip() for x in raw.split(",") if x.strip()]
    return [str(x) for x in raw]


def retention_checks(script: dict, errs: list[str], warns: list[str], legacy: bool = False) -> None:
    """R1-R7 for long-form scripts (target_seconds >= 180). Shorts return untouched.
    Missing retention keys are errors; --legacy (scripts written before 2026-11-26) makes them warnings."""
    missing = warns if legacy else errs
    if (script.get("target_seconds") or 0) < LONGFORM_MIN_SECONDS:
        return
    lines = script.get("lines", [])
    if not lines:
        return
    wps = spoken_wps(script)
    offsets = line_offsets(lines)
    total = offsets[lines[-1]["id"]][1]
    texts = {l["id"]: l["text"] for l in lines}
    pkg = script.get("packaging")
    structure = script.get("structure") if isinstance(script.get("structure"), dict) else {}
    loops = structure.get("loops")
    chapters = structure.get("chapters")

    # R1 the hook must speak a promise word, and R2 no channel intro.
    head = " ".join(texts[lid] for lid, (start, _) in offsets.items()
                    if start < HOOK_SECONDS * wps)
    if not isinstance(pkg, dict):
        missing.append("retention: pre-retention script, `packaging` missing (hook and title unchecked)")
    else:
        promised = content_words(f"{pkg.get('promise', '')} {pkg.get('title', '')}")
        if not content_words(head) & promised:
            errs.append(f"R1 hook: the first {HOOK_SECONDS:g} s say no content word of "
                        f"packaging.promise/title (promised: {', '.join(sorted(promised))})")
    cleared = [p for p in THROAT_CLEARING if p in head.lower()]
    if cleared:
        errs.append(f"R2 throat-clearing in the first {HOOK_SECONDS:g} s: {cleared}")

    # R6 packaging limits.
    if isinstance(pkg, dict):
        thumb = str(pkg.get("thumbnail_text", ""))
        if len(thumb.split()) > 4:
            errs.append(f"R6 packaging: thumbnail_text {thumb!r} is {len(thumb.split())} words (> 4)")
        title = str(pkg.get("title", ""))
        if len(title) > 70:
            errs.append(f"R6 packaging: title is {len(title)} chars (> 70)")

    # R3 loops, R5 ending (the last payoff must close within 15 s of the end).
    if not isinstance(loops, list):
        missing.append("retention: pre-retention script, `structure.loops` missing (loops and ending unchecked)")
    else:
        if len(loops) < 2:
            errs.append(f"R3 loops: {len(loops)} (need at least 2 open questions)")
        for lp in loops:
            planted, paid = lp.get("planted"), lp.get("paid")
            if planted not in offsets or paid not in offsets:
                errs.append(f"R3 loops {lp.get('id')}: planted/paid line {planted!r}/{paid!r} not in the script")
            elif offsets[planted][0] >= offsets[paid][0]:
                errs.append(f"R3 loops {lp.get('id')}: planted {planted} is not before paid {paid}")
        early = sum(1 for lp in loops if lp.get("planted") in offsets
                    and offsets[lp["planted"]][0] < 0.25 * total)
        if early < 2:
            errs.append(f"R3 loops: {early} planted inside the first 25% of words (need 2)")
        paid_ends = [(offsets[lp["paid"]][1], lp.get("id")) for lp in loops if lp.get("paid") in offsets]
        if paid_ends:
            last_end, last_id = max(paid_ends)
            if last_end < 0.85 * total:
                errs.append(f"R3 loops: last payoff {last_id} ends at word {last_end} of {total}, "
                            f"before the last 15%")
            if total - last_end > 40:
                errs.append(f"R5 ending: {total - last_end} words after the last payoff {last_id} (> 40)")

    # R4 a re-hook at every chapter boundary, at most 100 s apart.
    if not isinstance(chapters, list) or not chapters:
        missing.append("retention: pre-retention script, `structure.chapters` missing (no re-hooks)")
    else:
        ids = [chapter_line_ids(ch) for ch in chapters]
        passing = []
        for i, ch in enumerate(chapters[:-1]):
            name, rh = ch.get("chapter"), ch.get("rehook")
            allowed = set(ids[i][-2:]) | ({ids[i + 1][0]} if i + 1 < len(ids) and ids[i + 1] else set())
            if rh is None:
                missing.append(f"retention: pre-retention script, chapter {name} has no `rehook`")
            elif rh not in offsets:
                errs.append(f"R4 rehook: chapter {name} rehook {rh!r} is not a line")
            elif rh not in allowed:
                errs.append(f"R4 rehook: chapter {name} rehook {rh} is neither its last two lines "
                            f"nor the next chapter's first ({', '.join(sorted(allowed))})")
            else:
                passing.append(rh)
        prev = 0.0
        for rh in passing:
            at = offsets[rh][1] / wps
            if at - prev > 100:
                errs.append(f"R4 rehook: {at - prev:.0f} s from the previous re-hook to {rh} (> 100 s)")
            prev = at

    # R7 health and finance scripts carry no personal advice or hype.
    niche = str(script.get("niche", "")).lower()
    if niche in ("health", "finance"):
        for l in lines:
            m = HYPE_RE.search(l["text"])
            if m:
                errs.append(f"R7 {niche}: {l['id']} uses personal advice or hype {m.group(0)!r}")


def _flag(args: list[str], name: str) -> str | None:
    """Value after `--name`, or None when the flag is absent."""
    if f"--{name}" not in args:
        return None
    i = args.index(f"--{name}")
    return args[i + 1] if i + 1 < len(args) else None


def short_checks(script: dict, errs: list[str], warns: list[str]) -> None:
    """Rules that only apply to a 45-60 s portrait Short (--format short)."""
    target = script.get("target_seconds")
    if not isinstance(target, (int, float)):
        errs.append("short: target_seconds missing")
    elif not 40 <= target <= 70:
        errs.append(f"short: target_seconds {target} not in 40-70")
    elif not 45 <= target <= 60:
        warns.append(f"short: target_seconds {target} outside the 45-60 s target")

    lines = script.get("lines", [])
    if lines:
        first = str(lines[0].get("text", "")).strip()
        if not first.endswith("?"):
            errs.append(f"short: first line does not restate the cover question: {first!r}")
        last = str(lines[-1].get("text", "")).strip()
        if not last.endswith("?"):
            errs.append(f"short: last line does not ask the viewer a question: {last!r}")


def gate_warnings(prod: Path) -> None:
    """One stderr line per changed/missing gate approval; silent when there is no gates.json."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from studio import gates

    gates.emit_warnings(ROOT, prod.name)


def main() -> int:
    args = sys.argv[1:]
    prod = Path(args[0])
    ban = {"C36", "C67"}
    lo, hi = (110, 150) if _flag(args, "format") == "short" else (125, 150)
    legacy = "--legacy" in args
    if "--ban" in args:
        ban = set(args[args.index("--ban") + 1].split(","))
    if "--words" in args:
        lo, hi = map(int, args[args.index("--words") + 1].split("-"))

    script = json.loads((prod / "03_script.json").read_text())
    schema = json.loads((ROOT / "harness/schemas/script.schema.json").read_text())
    claims = parse_claims((prod / "01_research.md").read_text())
    errs: list[str] = []
    warns: list[str] = []

    for e in jsonschema.Draft7Validator(schema).iter_errors(script):
        errs.append(f"schema: {'/'.join(map(str, e.path))}: {e.message}")

    lines = script.get("lines", [])
    words = sum(len(l["text"].split()) for l in lines)
    if not lo <= words <= hi:
        errs.append(f"word count {words} not in {lo}-{hi}")
    if script.get("word_count") != words:
        errs.append(f"word_count field {script.get('word_count')} != actual {words}")

    ids = [l["id"] for l in lines]
    if len(set(ids)) != len(ids):
        errs.append("duplicate line ids")
    short = _flag(args, "format") == "short"
    # A Short's first line is the restated cover question, so the 4-word hook cap does not apply.
    if lines and not short and len(lines[0]["text"].split()) > 4:
        errs.append(f"hook L01 has {len(lines[0]['text'].split())} words (> 4)")

    punches = 0
    for l in lines:
        t, n = l["text"], len(l["text"].split())
        punches += n <= 3
        if n > 18:
            errs.append(f"{l['id']}: {n} words (> 18)")
        if "block" not in l:
            errs.append(f"{l['id']}: no block")
        if re.search(r"\d", t):
            errs.append(f"{l['id']}: digit in text")
        if re.search(UK, t, re.I):
            errs.append(f"{l['id']}: UK spelling: {t!r}")
        if "—" in t or "–" in t:
            errs.append(f"{l['id']}: em/en dash in text (banned by the user 2026-11-27): {t!r}")
        for p in BANNED_PHRASES:
            if p in t.lower():
                errs.append(f"{l['id']}: banned phrase {p!r}")
        for c in l.get("claim_ids", []):
            if c in ban:
                errs.append(f"{l['id']}: banned claim {c}")
            elif c not in claims:
                errs.append(f"{l['id']}: claim {c} not in 01_research.md")
            elif claims[c]["conf"] not in ("H", "M"):
                errs.append(f"{l['id']}: claim {c} confidence {claims[c]['conf']}")
        for w in l.get("emph", []):
            if w.lower() not in t.lower():
                errs.append(f"{l['id']}: emph {w!r} not in text")
    if punches < 3:
        warns.append(f"only {punches} whole-line punches of 1-3 words (rule: 3+ punches, may sit inside lines)")
    if not (script.get("self_check") or {}).get("weak_claims"):
        errs.append("self_check.weak_claims missing or empty")
    if not legacy:
        whole_script_checks(script, claims, errs, warns)
    retention_checks(script, errs, warns, legacy)
    if _flag(args, "format") == "short":
        short_checks(script, errs, warns)

    print(f"{len(lines)} lines, {words} words, {punches} punches")
    for w in warns:
        print("WARN", w)
    for e in errs:
        print("FAIL", e)
    gate_warnings(prod)
    if errs:
        return 1
    print("ACCEPT_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
