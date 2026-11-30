#!/usr/bin/env python3
"""Listener read of productions/<slug>/03_script.json (OPEN_ISSUES row 57).

The deterministic checks verify facts, structure and retention. The rent pilot
passed every one of them and the user still stopped listening one minute in:
"broken words, robotic, not able to connect, lost interest mid-way". So a
DIFFERENT model from the writer reads the narration once as a listener and says
where it would stop, quoting the words that did it.

Usage: check_voice.py <production-dir> [--panel] [--role ROLE] [--json-out PATH] [--format short]

`--format short` keeps every rule below and adds one: the last line must ask the
viewer a question, which is how a Short hands the topic back to the viewer.

Default role `fact_checker` (GLM first; the scriptwriter role starts at DeepSeek),
so the reader is never the model that wrote the lines.

The model never grades itself unchecked: every `quote` must be a case-insensitive
substring of the line it cites (whitespace normalised) or the item is dropped with
`WARN unverified quote`. FAIL is then decided by fixed rules: the listener's own
FAIL verdict, no protagonist, three or more verified robotic lines, or a verified
stop point inside the first 60% of the lines. `VOICE_OK` means the script is fit
for the user's gate; a FAIL prints one `L07 "quote": why` line per defect, which
is exactly the correction request the conductor hands back to the writer.

`--panel` adds two tier-matched reviewers (`reviewer`, `fact_checker`) scoring five
axes with a verbatim quote each, and records where the two disagree. The panel
never changes the exit code: it informs the user's decision.

Exit: 0 pass, 1 voice FAIL, 2 the checker produced no usable JSON.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio import llm  # noqa: E402

ROOT_ROLE = "fact_checker"
PANEL_ROLES = ("reviewer", "fact_checker")
SCORE_KEYS = (
    "hook_vs_promise",
    "story_and_protagonist",
    "clarity_first_hearing",
    "angle_novelty",
    "factual_risk",
)
STOP_WINDOW = 0.6  # a stop point in the first 60% of the lines means the script loses the listener
ROBOTIC_LIMIT = 3
GUIDE_PATH = ROOT / "knowledge" / "VOICE_GUIDE.md"

ANSWER_SHAPE = """{"protagonist": "who or what the story follows, in one phrase, or null if no one",
 "stop_listening": {"line": "L23", "quote": "verbatim words from that line", "why": "..."},
 "robotic": [{"line": "L07", "quote": "verbatim", "why": "which VOICE_GUIDE rule it breaks"}],
 "strongest": [{"line": "L02", "quote": "verbatim", "why": "..."}],
 "verdict": "PASS or FAIL", "summary": "two sentences"}"""

LISTENER_SYSTEM = """You are a listener, not the writer and not an editor. You hear this narration once, \
in headphones: no video, no title card, no captions, nobody beside you to explain it. You are the person \
who might take the headphones off.

Judge only what you HEARD, against the voice guide below. Facts, structure and sourcing are another \
checker's job; do not score them.

Rules for every answer:
- "quote" is copied word for word from the cited line, exactly as written. A quote that is not in the \
line is discarded, so never paraphrase one.
- "line" is a line id from the script (L01, L02, ...).
- "robotic": a line you would rewrite because it breaks one of the guide's sentence rules: clipped \
fragments, a stack of short punches, a disclaimer as its own line, a source tag on nearly every line, \
structure announced out loud, an abstract line with nobody and nothing in it, or words the voice engine \
will mangle. Name the guide rule in "why". List only lines you would genuinely rewrite: three or more \
means the script fails.
- "stop_listening": the first line where you would stop, with the words that did it and why. Use null \
only if you would hear it to the end.
- "strongest": up to three lines that work, quoted.
- "protagonist": one phrase for who or what the story follows, a person, a place or the object the viewer \
holds. null only when the story follows nobody and nothing.
- "verdict": PASS only when you would let a listener hear this as it is.
- "summary": two sentences, plain, no flattery.

Answer with ONE JSON object only, no prose and no code fences:
"""

PANEL_SYSTEM = """You are a commissioning editor deciding whether this narration can be released, \
scoring five axes from 1 to 5. You did not write it. Judge the script a listener HEARS against the \
title and thumbnail promise it has to pay off.

- 5 = as good as it gets, 1 = unusable. "factual_risk" is 5 for a script that stays inside its sources \
and 1 for one that states unsourced verdicts.
- Every score carries one verbatim quote from the script as its evidence. A quote that is not in the \
script verbatim is discarded and the score is discounted.

Answer with ONE JSON object only, no prose and no code fences:
{"scores": {"hook_vs_promise": 1, "story_and_protagonist": 1, "clarity_first_hearing": 1,
            "angle_novelty": 1, "factual_risk": 1},
 "evidence": {"hook_vs_promise": "verbatim quote", "story_and_protagonist": "verbatim quote",
              "clarity_first_hearing": "verbatim quote", "angle_novelty": "verbatim quote",
              "factual_risk": "verbatim quote"},
 "biggest_problem": "...", "fix": "..."}
"""


# --- script as the listener sees it -------------------------------------------
def script_lines(script: dict) -> list[dict]:
    """The spoken lines, in order, id and text only."""
    return [
        {"id": str(line.get("id", "")), "text": str(line.get("text", ""))}
        for line in script.get("lines") or []
        if str(line.get("text", "")).strip()
    ]


def chapter_headings(script: dict) -> dict[str, str]:
    """line id -> "Chapter A: title" for the first line of each chapter."""
    structure = script.get("structure")
    if not isinstance(structure, dict):
        return {}
    headings: dict[str, str] = {}
    for chapter in structure.get("chapters") or []:
        if not isinstance(chapter, dict):
            continue
        raw = chapter.get("lines", "")
        ids = [x.strip() for x in raw.split(",")] if isinstance(raw, str) else [str(x) for x in raw]
        ids = [line_id for line_id in ids if line_id]
        if not ids:
            continue
        name = str(chapter.get("chapter") or "?")
        title = str(chapter.get("title") or "").strip()
        headings[ids[0]] = f"Chapter {name}: {title}" if title else f"Chapter {name}"
    return headings


def packaging_block(script: dict) -> str:
    pkg = script.get("packaging")
    if not isinstance(pkg, dict):
        return ""
    return (
        "Before pressing play the listener saw:\n"
        f"Title: {pkg.get('title', '')}\n"
        f"Thumbnail: {pkg.get('thumbnail_text', '')}\n"
        f"Promise: {pkg.get('promise', '')}\n"
    )


def listener_messages(script: dict, guide: str) -> list[dict]:
    """One prompt: the full voice guide, then the narration in spoken order."""
    headings = chapter_headings(script)
    body = []
    for line in script_lines(script):
        if line["id"] in headings:
            body.append(f"\n## {headings[line['id']]}")
        body.append(f"{line['id']}: {line['text']}")
    user = packaging_block(script) + "\nThe narration, in order (chapter marks are on the page, not spoken):\n"
    return [
        {"role": "system", "content": LISTENER_SYSTEM + ANSWER_SHAPE + "\n\n# Voice guide\n\n" + guide},
        {"role": "user", "content": user + "\n".join(body)},
    ]


def panel_messages(script: dict) -> list[dict]:
    lines = "\n".join(f"{line['id']}: {line['text']}" for line in script_lines(script))
    user = packaging_block(script) + "\nThe narration, in order:\n" + lines
    return [{"role": "system", "content": PANEL_SYSTEM}, {"role": "user", "content": user}]


# --- model calls and JSON ----------------------------------------------------
def parse_json_object(text: str) -> dict | None:
    """First balanced `{...}` object in `text`, fences and prose tolerated."""
    cleaned = re.sub(r"```[A-Za-z]*", "", text or "")
    start = cleaned.find("{")
    if start < 0:
        return None
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(cleaned)):
        char = cleaned[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                try:
                    parsed = json.loads(cleaned[start : index + 1])
                except json.JSONDecodeError:
                    return None
                return parsed if isinstance(parsed, dict) else None
    return None


def ask_json(
    role: str,
    messages: list[dict],
    *,
    production: str | None,
    transport: llm.Transport | None = None,
    complete=llm.complete,
    max_tokens: int = 2500,
) -> tuple[dict | None, str, str]:
    """Ask `role` for JSON; on a parse failure retry once with the error appended.

    Returns (answer, model_key, raw). (None, "", raw) means the checker gave no
    JSON twice, which is exit 2 rather than a silent pass or fail.
    """
    conversation = list(messages)
    raw = ""
    model = ""
    for attempt in range(2):
        result = complete(
            role,
            conversation,
            production=production,
            temperature=0.2,
            max_tokens=max_tokens,
            transport=transport,
        )
        model = result.model_key
        raw = result.text or ""
        answer = parse_json_object(raw)
        if answer is not None:
            return answer, model, raw
        if attempt == 0:
            conversation = list(messages) + [
                {"role": "assistant", "content": raw[:2000]},
                {
                    "role": "user",
                    "content": "That was not one JSON object. The parser said: no JSON object "
                    "found. Answer again with ONE JSON object only, exactly the shape asked for.",
                },
            ]
    return None, model, raw


# --- deterministic validation of the answer ----------------------------------
def normalise(text: str) -> str:
    return " ".join(str(text or "").split())


def quote_verified(quote: str, line_text: str) -> bool:
    """Case- and whitespace-insensitive substring test against the cited line."""
    wanted, source = normalise(quote).lower(), normalise(line_text).lower()
    return bool(wanted) and wanted in source


def _items(answer: dict, key: str) -> list[dict]:
    value = answer.get(key)
    return [item for item in value or [] if isinstance(item, dict)] if isinstance(value, list) else []


def validate(answer: dict, lines: list[dict]) -> dict:
    """Split the answer into verified items, warnings and the fixed FAIL reasons."""
    by_id = {line["id"]: line["text"] for line in lines}
    order = {line["id"]: index for index, line in enumerate(lines)}
    warnings: list[str] = []

    def checked(item: dict) -> dict | None:
        line_id = str(item.get("line") or "").strip()
        quote = str(item.get("quote") or "")
        if line_id not in by_id:
            warnings.append(f"unverified quote {line_id or '(no line)'}: line not in the script")
            return None
        if not quote_verified(quote, by_id[line_id]):
            warnings.append(f"unverified quote {line_id}: {quote!r}")
            return None
        return {
            "line": line_id,
            "quote": quote,
            "why": str(item.get("why") or ""),
            "at": round(order[line_id] / max(1, len(lines)), 3),
        }

    def verified(key: str) -> list[dict]:
        return [row for row in (checked(item) for item in _items(answer, key)) if row]

    robotic = verified("robotic")
    strongest = verified("strongest")
    stop = None
    raw_stop = answer.get("stop_listening")
    if isinstance(raw_stop, dict):
        stop = checked(raw_stop)

    protagonist = answer.get("protagonist")
    protagonist_text = normalise(protagonist) if isinstance(protagonist, str) else ""
    verdict = normalise(answer.get("verdict") or "").upper()

    fails: list[str] = []
    if verdict != "PASS":
        fails.append(f"the listener's verdict is {verdict or 'missing'}")
    if not protagonist_text:
        fails.append("no protagonist: the story follows nobody and nothing")
    if len(robotic) >= ROBOTIC_LIMIT:
        fails.append(f"{len(robotic)} robotic lines ({', '.join(r['line'] for r in robotic)})")
    if stop is not None and stop["at"] < STOP_WINDOW:
        fails.append(
            f"the listener stops at {stop['line']}, in the first "
            f"{int(stop['at'] * 100)}% of the lines"
        )

    return {
        "passed": not fails,
        "fails": fails,
        "warnings": warnings,
        "verdict": verdict or None,
        "protagonist": protagonist_text or None,
        "summary": normalise(answer.get("summary") or ""),
        "stop_listening": stop,
        "robotic": robotic,
        "strongest": strongest,
    }


def panel_result(script: dict, lines: list[dict], roles=PANEL_ROLES, **kwargs) -> dict:
    """Ask each reviewer for the five scores; verify evidence quotes; find disagreements."""
    reviewers: list[dict] = []
    for role in roles:
        row: dict = {"role": role}
        try:
            answer, model, _raw = ask_json(
                role, panel_messages(script), production=kwargs.get("production"),
                transport=kwargs.get("transport"), complete=kwargs.get("complete"),
                max_tokens=1200,
            )
        except Exception as error:  # a down provider is reported, never fatal for the gate
            row["error"] = f"{type(error).__name__}: {error}"
            reviewers.append(row)
            continue
        row["model"] = model
        if answer is None:
            row["error"] = "reviewer gave no JSON"
            reviewers.append(row)
            continue
        raw_scores = answer.get("scores") if isinstance(answer.get("scores"), dict) else {}
        scores: dict[str, int | None] = {}
        for key in SCORE_KEYS:
            try:
                value = int(raw_scores.get(key))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                value = None
            scores[key] = value if value is None or 1 <= value <= 5 else None
        evidence = answer.get("evidence") if isinstance(answer.get("evidence"), dict) else {}
        by_id = {line["id"]: line["text"] for line in lines}
        verified, unverified = {}, []
        for key in SCORE_KEYS:
            quote = str(evidence.get(key) or "")
            if quote and any(quote_verified(quote, text) for text in by_id.values()):
                verified[key] = quote
            elif quote:
                unverified.append(key)
        row.update(
            {
                "scores": scores,
                "evidence": verified,
                "unverified_evidence": unverified,
                "biggest_problem": normalise(answer.get("biggest_problem") or ""),
                "fix": normalise(answer.get("fix") or ""),
            }
        )
        reviewers.append(row)

    scored = [row for row in reviewers if isinstance(row.get("scores"), dict)]
    disagreements = []
    if len(scored) >= 2:
        for key in SCORE_KEYS:
            values = [row["scores"].get(key) for row in scored]
            if all(isinstance(value, int) for value in values) and max(values) - min(values) >= 2:
                disagreements.append(key)
    return {"reviewers": reviewers, "disagreements": disagreements}


# --- output ------------------------------------------------------------------
def _print_verdict(result: dict) -> None:
    for warning in result["warnings"]:
        print(f"WARN {warning}")
    if result["passed"]:
        print("VOICE_OK")
        return
    for reason in result["fails"]:
        print(f"FAIL voice: {reason}")
    if result["stop_listening"]:
        item = result["stop_listening"]
        print(f'{item["line"]} "{item["quote"]}": {item["why"]}')
    for item in result["robotic"]:
        print(f'{item["line"]} "{item["quote"]}": {item["why"]}')


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None, **kwargs) -> int:
    """CLI. `transport`/`complete`/`guide` are the offline test seams."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print(
            "usage: check_voice.py <production-dir> [--panel] [--role ROLE]"
            " [--json-out PATH] [--format short]",
            file=sys.stderr,
        )
        return 2
    prod = Path(args[0])
    role = ROOT_ROLE
    if "--role" in args:
        role = args[args.index("--role") + 1]
    panel = "--panel" in args
    json_out = Path(args[args.index("--json-out") + 1]) if "--json-out" in args else None

    script_path = prod / "03_script.json"
    if not script_path.is_file():
        print(f"no script found: {script_path}", file=sys.stderr)
        return 2
    script = json.loads(script_path.read_text(encoding="utf-8"))
    guide = kwargs.get("guide")
    if guide is None:
        guide = GUIDE_PATH.read_text(encoding="utf-8") if GUIDE_PATH.is_file() else ""
    lines = script_lines(script)

    try:
        answer, model, _raw = ask_json(
            role, listener_messages(script, guide), production=prod.name,
            transport=kwargs.get("transport"), complete=kwargs.get("complete") or llm.complete,
        )
    except Exception as error:
        print(f"checker error: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    if answer is None:
        print("checker gave no JSON", file=sys.stderr)
        return 2

    result = validate(answer, lines)
    if "--format" in args and args[args.index("--format") + 1] == "short" and lines:
        last = str(lines[-1].get("text", "")).strip()
        if not last.endswith("?"):
            result["fails"].append(f"short: last line does not ask the viewer a question: {last!r}")
            result["passed"] = False
    payload = {
        "role": role,
        "model": model,
        "lines": len(lines),
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **result,
    }
    _write_json(json_out or (prod / "03_voicecheck.json"), payload)
    _print_verdict(result)

    if panel:
        panel_payload = panel_result(
            script, lines, production=prod.name,
            transport=kwargs.get("transport"), complete=kwargs.get("complete") or llm.complete,
        )
        panel_path = json_out.with_name("03_panel.json") if json_out else prod / "03_panel.json"
        _write_json(panel_path, panel_payload)
        print(f"PANEL {panel_path}")
        if panel_payload["disagreements"]:
            print(f"PANEL disagrees on: {', '.join(panel_payload['disagreements'])}")

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
