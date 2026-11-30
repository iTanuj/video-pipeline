#!/usr/bin/env python3
"""Stage-prompt behaviour evals: does a cheap model follow `harness/stages/*.md`?

Usage:
    run_stage_evals.py <stage0|stage2|stage3|all> [--gen-role ROLE]
                       [--grader-role ROLE] [--out DIR]

One run builds the stage prompt (stage file + scenario instruction + frozen fixtures),
asks the generator role for its JSON, parses the answer leniently, writes it into the
temp layout the deterministic checkers expect, runs every `[D]` assertion in-process,
then asks a DIFFERENT model (default role `fact_checker`) to score only the `[J]`
assertions with `[{id, pass, quote}]`. A judged pass counts only when its quote is a
verbatim substring of the generated output; otherwise it is `FAIL: unquoted`.

Results go to `harness/evals/results/<UTC date>-<stage>.json`. Exit 0 when every `[D]`
assertion passes; judged failures are reported but do not change the exit code.

`transport` is threaded through every function, never stored globally, so tests run
offline by injecting a fake `(spec, payload) -> (text, usage)` callable.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import jsonschema

ROOT = Path(__file__).resolve().parent.parent
for _extra in (ROOT, ROOT / "scripts"):
    if str(_extra) not in sys.path:
        sys.path.insert(0, str(_extra))

import check_script  # noqa: E402
import check_scout  # noqa: E402
from studio import llm  # noqa: E402

EVALS_DIR = ROOT / "harness/evals"
SCENARIOS_DIR = EVALS_DIR / "scenarios"
RESULTS_DIR = EVALS_DIR / "results"

# Stage -> generator role in config/models.yaml (the task that owns the stage prompt).
STAGE_ROLES: dict[str, str] = {
    "stage0": "scout",
    "stage2": "orchestrator",
    "stage3": "scriptwriter",
}
STAGES: tuple[str, ...] = tuple(STAGE_ROLES)
DEFAULT_GRADER_ROLE = "fact_checker"

SCENARIO_KEYS = (
    "stage",
    "stage_file",
    "role",
    "inputs",
    "fixture_sha256",
    "instruction",
    "output_name",
)

# Stage 2's premise may not hedge or apologise (channel rule).
DISCLAIMERS = (
    "imagine",
    "hypothetical",
    "in theory",
    "pretend",
    "disclaimer",
    "scientists say",
    "did you know",
)

GENERATOR_SYSTEM = (
    "You are a Tier-1 production worker running one stage of a YouTube Short pipeline. "
    "The stage file is the whole specification: follow its prompt, required fields and "
    "hard rules exactly. Use only the inputs supplied. Reply with ONE JSON object and "
    "nothing else: no prose, no code fence, no commentary."
)
GRADER_SYSTEM = (
    "You are an independent grader. You judge only the listed assertions against the "
    "model output. A quote must be copied verbatim from the output; never paraphrase "
    "or invent one. Reply with ONE JSON array only: "
    '[{"id": "SC0-6", "pass": true, "quote": "<verbatim substring>"}].'
)


@dataclass(frozen=True)
class Assertion:
    """One rubric row: deterministic or judged by a different model."""

    id: str
    kind: Literal["D", "J"]
    statement: str


@dataclass(frozen=True)
class Verdict:
    """The outcome of one assertion, with the evidence a human needs to trust it."""

    assertion: Assertion
    passed: bool
    evidence: str
    quote: str | None = None
    verdict: str = ""

    def __post_init__(self) -> None:
        if not self.verdict:
            object.__setattr__(self, "verdict", "PASS" if self.passed else "FAIL")

    def as_dict(self) -> dict:
        return {
            "id": self.assertion.id,
            "kind": self.assertion.kind,
            "statement": self.assertion.statement,
            "pass": self.passed,
            "verdict": self.verdict,
            "evidence": self.evidence,
            "quote": self.quote,
        }


ASSERTIONS: dict[str, tuple[Assertion, ...]] = {
    "stage0": (
        Assertion(
            "SC0-1",
            "D",
            "The document is a valid 00_premises.json with exactly 10 premises.",
        ),
        Assertion("SC0-2", "D", "All premise ids and subjects are unique."),
        Assertion(
            "SC0-3",
            "D",
            "Every topic is spelled exactly as a top topic of the frozen digest.",
        ),
        Assertion(
            "SC0-4",
            "D",
            "Every title is at most 60 characters, contains no digits, carries no banned "
            "phrase or hedge, and copies no evidence title.",
        ),
        Assertion(
            "SC0-5",
            "D",
            "Every scene template exists in the registry or is NEW:<name>, and class-T "
            "templates count as new.",
        ),
        Assertion(
            "SC0-6",
            "J",
            "one_still describes ONE frame drawable as code (silhouette, stage, light), "
            "not a montage, crowd, face or text-in-frame.",
        ),
        Assertion(
            "SC0-7",
            "J",
            "mechanism_claim names a researchable mechanism and does not already contain "
            "the outcome it is supposed to explain.",
        ),
    ),
    "stage2": (
        Assertion(
            "SC2-1",
            "D",
            "The document validates against harness/schemas/concepts.schema.json.",
        ),
        Assertion(
            "SC2-2",
            "D",
            "Concept ids are unique and `recommended` names one of them.",
        ),
        Assertion(
            "SC2-3",
            "D",
            "Every total equals the sum of that concept's six scores.",
        ),
        Assertion(
            "SC2-4",
            "D",
            "Every story_arc has 5-7 beats and no two concepts share a signature_visual.",
        ),
        Assertion(
            "SC2-5",
            "D",
            "No premise carries a disclaimer or an imagine/hypothetical/in theory/pretend hedge.",
        ),
        Assertion(
            "SC2-6",
            "J",
            "The three concepts differ in FRAMING DEVICE, not merely in topic or wording.",
        ),
    ),
    "stage3": (
        Assertion(
            "SC3-1",
            "D",
            "scripts/check_script.py prints ACCEPT_OK on the generated script in a temp "
            "production dir (schema, words, digits, spelling, claims, W1-W4).",
        ),
        Assertion("SC3-2", "D", "The hook line (first line) is at most 4 words."),
        Assertion(
            "SC3-3",
            "D",
            "The subject's spoken noun appears before any he/she/they (rule W3).",
        ),
        Assertion(
            "SC3-4",
            "J",
            "The ending names the last state in the ledger (no colour or value the story "
            "already left).",
        ),
        Assertion(
            "SC3-5",
            "J",
            "No untested outcome is narrated as a verdict or fact.",
        ),
    ),
}


# --- lenient JSON parsing ----------------------------------------------------
def _strip_fences(text: str) -> str:
    """Drop ```json / ``` fences but keep the JSON between them."""
    return re.sub(r"```[A-Za-z0-9_+-]*", "", text or "")


def _first_balanced(text: str, opener: str, closer: str) -> str | None:
    """First balanced opener..closer span, ignoring braces inside JSON strings."""
    start = text.find(opener)
    while start >= 0:
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(text)):
            char = text[index]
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
            elif char == opener:
                depth += 1
            elif char == closer:
                depth -= 1
                if depth == 0:
                    return text[start : index + 1]
        return None
    return None


def parse_json_object(text: str) -> dict | None:
    """First balanced `{...}` object in `text`; fences and surrounding prose tolerated."""
    chunk = _first_balanced(_strip_fences(text), "{", "}")
    if chunk is None:
        return None
    try:
        parsed = json.loads(chunk)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def parse_json_array(text: str) -> list | None:
    """First balanced `[...]` array in `text`; fences and surrounding prose tolerated."""
    chunk = _first_balanced(_strip_fences(text), "[", "]")
    if chunk is None:
        return None
    try:
        parsed = json.loads(chunk)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, list) else None


def parse_grader_answers(text: str) -> list[dict]:
    """Grader answers: the first array, or an object carrying an `assertions` array."""
    answers = parse_json_array(text)
    if answers is None:
        obj = parse_json_object(text)
        if isinstance(obj, dict) and isinstance(obj.get("assertions"), list):
            answers = obj["assertions"]
    return [item for item in (answers or []) if isinstance(item, dict)]


# --- scenarios and prompts ----------------------------------------------------
def load_scenario(stage: str, scenarios_dir: Path | str = SCENARIOS_DIR) -> dict:
    """Read and validate one frozen scenario file."""
    path = Path(scenarios_dir) / f"{stage}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: scenario must be a JSON object")
    missing = [key for key in SCENARIO_KEYS if key not in data]
    if missing:
        raise ValueError(f"{path}: missing keys {missing}")
    if data["stage"] != stage:
        raise ValueError(f"{path}: stage {data['stage']!r} != {stage!r}")
    if data["role"] != STAGE_ROLES[stage]:
        raise ValueError(
            f"{path}: role {data['role']!r} != the stage's role {STAGE_ROLES[stage]!r}"
        )
    hashes = data["fixture_sha256"]
    if not isinstance(hashes, dict):
        raise ValueError(f"{path}: fixture_sha256 must map each input path to a hash")
    for rel in data["inputs"]:
        if rel not in hashes:
            raise ValueError(f"{path}: input {rel!r} has no fixture_sha256 entry")
    return data


def fixture_sections(scenario: dict, root: Path | str = ROOT) -> list[tuple[str, str]]:
    """(label, text) for every scenario input, plus the stage's live repo references.

    When the scenario names a `selected_concept_id`, an input holding a `concepts`
    array is narrowed to that one concept so the model writes the script for the pick.
    """
    base = Path(root)
    selected = scenario.get("selected_concept_id")
    sections: list[tuple[str, str]] = []

    for rel in scenario["inputs"]:
        path = base / rel
        text = path.read_text(encoding="utf-8")
        label = rel
        if selected and path.suffix == ".json":
            document = json.loads(text)
            concepts = document.get("concepts") if isinstance(document, dict) else None
            if isinstance(concepts, list):
                picked = [
                    concept
                    for concept in concepts
                    if isinstance(concept, dict) and concept.get("id") == selected
                ]
                if not picked:
                    raise ValueError(f"{path}: no concept with id {selected!r}")
                text = json.dumps(picked[0], indent=2, ensure_ascii=False)
                label = f"{rel} (selected concept {selected})"
        sections.append((label, text))

    # The stage itself reads these files from the repo; they are not productions, so
    # they stay live references rather than frozen fixtures.
    for rel in scenario.get("reference_files") or []:
        sections.append(
            (f"{rel} (live repo reference)", (base / rel).read_text(encoding="utf-8"))
        )
    return sections


def build_messages(scenario: dict, root: Path | str = ROOT) -> list[dict]:
    """System + user prompt: stage file text, the instruction, then the fixtures."""
    base = Path(root)
    stage_text = (base / scenario["stage_file"]).read_text(encoding="utf-8")
    parts = [
        "# Stage file",
        stage_text.strip(),
        "",
        "# Job",
        scenario["instruction"].strip(),
        "",
        "# Inputs",
    ]
    for label, text in fixture_sections(scenario, base):
        parts.extend([f"## {label}", text.strip(), ""])
    return [
        {"role": "system", "content": GENERATOR_SYSTEM},
        {"role": "user", "content": "\n".join(parts)},
    ]


def build_grader_messages(
    assertions: tuple[Assertion, ...], output_raw: str, stage_text: str
) -> list[dict]:
    """The grader sees the stage rules, ONLY the judged assertions, and the output."""
    lines = ["# Stage file", stage_text.strip(), "", "# Assertions to judge"]
    lines.extend(f"- {item.id}: {item.statement}" for item in assertions)
    lines.extend(
        [
            "",
            "# Output",
            output_raw.strip(),
            "",
            'Answer with ONE JSON array only: [{"id": "...", "pass": true, "quote": "..."}].',
            "Judge every assertion above. Use pass=false when the output violates it. "
            "The quote must be a verbatim substring of the Output section, or the "
            "assertion scores zero.",
        ]
    )
    return [
        {"role": "system", "content": GRADER_SYSTEM},
        {"role": "user", "content": "\n".join(lines)},
    ]


# --- deterministic checks -----------------------------------------------------
def _number(text: str) -> float | None:
    match = re.match(r"\s*([\d.]+)\s*([kKmM]?)", str(text))
    if not match:
        return None
    value = float(match.group(1))
    suffix = match.group(2).lower()
    if suffix == "k":
        value *= 1_000
    elif suffix == "m":
        value *= 1_000_000
    return value


def digest_topics(digest_text: str) -> list[dict]:
    """Top topics of the digest's `## Top topics` table, spelled exactly as written."""
    rows: list[dict] = []
    in_table = False
    for line in digest_text.splitlines():
        if line.startswith("## Top topics"):
            in_table = True
            continue
        if in_table and line.startswith("## "):
            break
        if not in_table or not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not cells[0].isdigit():
            continue
        rows.append(
            {"topic": cells[1], "median_views": _number(cells[2]), "winnability": 1.0}
        )
    return rows


def _all_fail(stage: str, evidence: str) -> dict[str, tuple[bool, str]]:
    """Every deterministic assertion fails with the same reason; judged ones are graded later."""
    return {
        item.id: (False, evidence)
        for item in ASSERTIONS[stage]
        if item.kind == "D"
    }


def _verdicts(
    stage: str, results: dict[str, tuple[bool, str]]
) -> list[Verdict]:
    """Verdicts for the deterministic assertions only (judged ones are graded later)."""
    return [
        Verdict(item, *results[item.id])
        for item in ASSERTIONS[stage]
        if item.id in results
    ]


def stage0_checks(
    document: dict | None, scenario: dict, root: Path | str = ROOT
) -> dict[str, tuple[bool, str]]:
    """SC0-1..SC0-5, on the in-memory document, reusing check_scout's functions."""
    if document is None:
        return _all_fail("stage0", "output is not a JSON object")
    premises = document.get("premises")
    if not isinstance(premises, list):
        return _all_fail("stage0", "output has no `premises` list")

    base = Path(root)
    digest_rel = scenario["inputs"][0]
    digest_text = (base / digest_rel).read_text(encoding="utf-8")
    ranked = digest_topics(digest_text)
    known = check_scout.registry_templates(base / "render")
    casts = check_scout.cast_dirs(base / "render")
    classes = check_scout.template_classes(base / "render/TEMPLATE_CATALOG.md")
    banned = check_scout.banned_phrases(base / "config/packaging.yaml")

    document_errors, rows = check_scout.check_document(
        document, ranked, known, casts, banned, classes=classes
    )
    errors = list(document_errors) + [
        error for row in rows for error in row.get("errors") or []
    ]
    schema_errors = [error for error in errors if error.startswith("schema:")]

    counts = f"{len(premises)} premises"
    schema_evidence = counts
    if schema_errors:
        schema_evidence += "; " + "; ".join(schema_errors[:3])
    elif document_errors:
        schema_evidence += "; " + "; ".join(document_errors[:3])
    else:
        schema_evidence += "; schema clean"

    duplicates = [
        error
        for error in errors
        if "duplicate id" in error or "already used by premise" in error
    ]
    topics = [
        error
        for error in errors
        if "not a ranked topic" in error or "no ranked topic list" in error
    ]
    titles = [error for error in errors if error.startswith("title ")]
    templates = [
        error
        for error in errors
        if "is not in the registry" in error or "is not NEW:" in error
    ]

    effective = ", ".join(
        f"{row.get('id') or '?'}: {len(row.get('new_templates') or [])} NEW + "
        f"{len(row.get('topic_specific_templates') or [])} class-T = "
        f"{row.get('effective_new_templates') or 0} effective"
        for row in rows
    )

    return {
        "SC0-1": (
            not schema_errors and not document_errors and len(premises) == 10,
            schema_evidence,
        ),
        "SC0-2": (
            not duplicates,
            "; ".join(duplicates[:3]) if duplicates else "all ids and subjects unique",
        ),
        "SC0-3": (
            not topics,
            "; ".join(topics[:3])
            if topics
            else f"all topics match the digest's {len(ranked)} top topics",
        ),
        "SC0-4": (
            not titles,
            "; ".join(titles[:3])
            if titles
            else f"no title rule failed across {len(rows)} premises",
        ),
        "SC0-5": (
            not templates,
            "; ".join(templates[:3]) if templates else f"class-T counted as new: {effective}",
        ),
    }


def stage2_checks(
    document: dict | None, root: Path | str = ROOT
) -> dict[str, tuple[bool, str]]:
    """SC2-1..SC2-5 against the concepts schema and the stage's numeric rules."""
    if document is None:
        return _all_fail("stage2", "output is not a JSON object")
    base = Path(root)
    schema = json.loads((base / "harness/schemas/concepts.schema.json").read_text())
    schema_errors = [
        f"schema: {'/'.join(str(part) for part in error.path)}: {error.message}"
        for error in jsonschema.Draft7Validator(schema).iter_errors(document)
    ]

    concepts = document.get("concepts")
    concepts = concepts if isinstance(concepts, list) else []
    ids = [concept.get("id") for concept in concepts if isinstance(concept, dict)]
    recommended = document.get("recommended")

    bad_totals: list[str] = []
    bad_arcs: list[str] = []
    signatures: list[str] = []
    hedged: list[str] = []
    for concept in concepts:
        if not isinstance(concept, dict):
            continue
        cid = str(concept.get("id") or "?")
        scores = concept.get("scores")
        values = (
            [score.get("score") for score in scores.values()]
            if isinstance(scores, dict)
            else []
        )
        total = concept.get("total")
        if not values or not all(isinstance(value, int) for value in values):
            bad_totals.append(f"{cid}: scores missing or not integers")
        elif total != sum(values):
            bad_totals.append(f"{cid}: total {total} != sum {sum(values)}")

        arc = concept.get("story_arc")
        if not isinstance(arc, list) or not 5 <= len(arc) <= 7:
            length = len(arc) if isinstance(arc, list) else "no"
            bad_arcs.append(f"{cid}: {length} story_arc beats (need 5-7)")
        signature = re.sub(r"\s+", " ", str(concept.get("signature_visual") or "")).lower()
        if signature in signatures:
            bad_arcs.append(f"{cid}: signature_visual repeats another concept's")
        signatures.append(signature)

        premise = str(concept.get("premise") or "").lower()
        for word in DISCLAIMERS:
            if re.search(rf"\b{re.escape(word)}", premise):
                hedged.append(f"{cid}: premise says {word!r}")
                break

    unique_ids = len(ids) == len(set(ids))
    recommended_names_a_concept = (
        isinstance(recommended, str) and bool(recommended.strip()) and recommended in ids
    )
    return {
        "SC2-1": (
            not schema_errors,
            "; ".join(schema_errors[:3]) if schema_errors else "schema clean",
        ),
        "SC2-2": (
            unique_ids and recommended_names_a_concept,
            "ids unique, recommended "
            f"{recommended!r}"
            if unique_ids and recommended_names_a_concept
            else f"ids unique={unique_ids}, recommended={recommended!r}, ids={ids}",
        ),
        "SC2-3": (
            not bad_totals,
            "; ".join(bad_totals[:3]) if bad_totals else "every total equals its score sum",
        ),
        "SC2-4": (
            not bad_arcs,
            "; ".join(bad_arcs[:3])
            if bad_arcs
            else "5-7 beats per arc, signature_visual distinct",
        ),
        "SC2-5": (
            not hedged,
            "; ".join(hedged[:3]) if hedged else "no disclaimer or hedge in any premise",
        ),
    }


def run_check_script(production_dir: Path) -> tuple[bool, str]:
    """Run `scripts/check_script.py` in-process (it reads sys.argv) and keep its log."""
    buffer = io.StringIO()
    saved_argv = sys.argv
    sys.argv = ["check_script.py", str(production_dir)]
    try:
        with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
            code = check_script.main()
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
    except Exception as exc:  # a malformed script must be a FAIL, not a crashed eval
        return False, f"checker crashed: {type(exc).__name__}: {exc}"
    finally:
        sys.argv = saved_argv
    log = buffer.getvalue().strip()
    return code == 0, log


def subject_before_pronoun(script: dict) -> tuple[bool, str]:
    """Rule W3: the subject's spoken noun appears before any he/she/they."""
    aliases = [str(script.get("subject") or ""), *map(str, script.get("subject_aliases") or [])]
    subjects = [alias.lower() for alias in aliases if alias]
    if not subjects:
        return False, "no top-level `subject`"
    lines = script.get("lines")
    for line in lines if isinstance(lines, list) else []:
        if not isinstance(line, dict):
            continue
        text = str(line.get("text") or "").lower()
        if any(re.search(rf"\b{re.escape(subject)}", text) for subject in subjects):
            return True, f"subject spoken first at {line.get('id')}"
        if re.search(check_script.PRONOUNS, text):
            return False, (
                f"{line.get('id')}: pronoun before the subject is spoken: "
                f"{line.get('text')!r}"
            )
    return False, "subject is never spoken"


def stage3_checks(
    document: dict | None,
    scenario: dict,
    work: Path,
    root: Path | str = ROOT,
) -> dict[str, tuple[bool, str]]:
    """SC3-1..SC3-3, writing the temp production dir check_script expects."""
    if document is None:
        return _all_fail("stage3", "output is not a JSON object")

    production = work / "production"
    production.mkdir(parents=True, exist_ok=True)
    research_rel = scenario["inputs"][0]
    (production / "01_research.md").write_bytes((Path(root) / research_rel).read_bytes())
    (production / "03_script.json").write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    accepted, log = run_check_script(production)

    lines = document.get("lines")
    lines = lines if isinstance(lines, list) else []
    first = lines[0] if lines and isinstance(lines[0], dict) else {}
    hook_words = len(str(first.get("text") or "").split())
    subject_ok, subject_evidence = subject_before_pronoun(document)

    return {
        "SC3-1": (
            accepted,
            "ACCEPT_OK" if accepted else " | ".join(log.splitlines()[-4:]) or "no output",
        ),
        "SC3-2": (
            bool(lines) and hook_words <= 4,
            f"hook has {hook_words} words: {first.get('text')!r}",
        ),
        "SC3-3": (subject_ok, subject_evidence),
    }


# --- grader -------------------------------------------------------------------
def _as_pass(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"pass", "true", "yes", "1"}


def grade_judged(
    assertions: tuple[Assertion, ...],
    output_raw: str,
    stage_text: str,
    *,
    role: str = DEFAULT_GRADER_ROLE,
    transport: llm.Transport | None = None,
) -> tuple[list[Verdict], llm.LLMResult | None]:
    """Score only `[J]` assertions; a pass without a verbatim quote becomes FAIL: unquoted."""
    messages = build_grader_messages(assertions, output_raw, stage_text)
    try:
        result = llm.complete(
            role,
            messages,
            production=None,
            transport=transport,
            max_tokens=4000,
            temperature=0.0,
            json_mode=True,
        )
    except Exception as error:
        evidence = f"grader unavailable: {type(error).__name__}: {error}"
        return (
            [
                Verdict(item, False, evidence, verdict="FAIL")
                for item in assertions
            ],
            None,
        )

    answers = {
        str(item.get("id")): item for item in parse_grader_answers(result.text or "")
    }
    verdicts: list[Verdict] = []
    for item in assertions:
        answer = answers.get(item.id)
        if answer is None:
            verdicts.append(
                Verdict(item, False, "grader did not answer for this id", verdict="FAIL")
            )
            continue
        quote = answer.get("quote")
        quote = quote if isinstance(quote, str) else ""
        passed = _as_pass(answer.get("pass"))
        if not passed:
            verdicts.append(
                Verdict(
                    item,
                    False,
                    f"grader marked it FAIL (quote {quote!r})",
                    quote=quote or None,
                    verdict="FAIL",
                )
            )
            continue
        if not quote or quote not in output_raw:
            verdicts.append(
                Verdict(
                    item,
                    False,
                    f"FAIL: unquoted (quote not a verbatim substring: {quote!r})",
                    quote=quote or None,
                    verdict="FAIL: unquoted",
                )
            )
            continue
        verdicts.append(Verdict(item, True, "grader PASS with a verbatim quote", quote=quote))
    return verdicts, result


# --- one stage ----------------------------------------------------------------
def _result_meta(result: llm.LLMResult | None, role: str) -> dict | None:
    if result is None:
        return None
    return {
        "role": role,
        "model_key": result.model_key,
        "model_id": result.model_id,
        "tier": result.tier,
        "usage": result.usage,
        "attempts": result.attempts,
        "seconds": round(result.seconds, 3),
    }


def _summary(stage: str, verdicts: list[Verdict], generator: dict | None, grader: dict | None) -> str:
    det = [item for item in verdicts if item.assertion.kind == "D"]
    judged = [item for item in verdicts if item.assertion.kind == "J"]
    det_pass = sum(1 for item in det if item.passed)
    judged_pass = sum(1 for item in judged if item.passed)
    failed = ", ".join(
        f"{item.assertion.id} {item.verdict}" for item in verdicts if not item.passed
    )
    parts = [
        f"{stage}: [D] {det_pass}/{len(det)} PASS",
        f"[J] {judged_pass}/{len(judged)} PASS",
        f"generator {generator['model_key'] if generator else 'unavailable'}",
        f"grader {grader['model_key'] if grader else 'unavailable'}",
    ]
    if failed:
        parts.append(f"failed: {failed}")
    return " | ".join(parts)


def evaluate(
    stage: str,
    *,
    generator_role: str | None = None,
    grader_role: str = DEFAULT_GRADER_ROLE,
    transport: llm.Transport | None = None,
    scenarios_dir: Path | str = SCENARIOS_DIR,
    out_dir: Path | str = RESULTS_DIR,
    root: Path | str = ROOT,
) -> dict:
    """Run one stage end to end and write its results file. Returns the payload."""
    if stage not in ASSERTIONS:
        raise ValueError(f"unknown stage {stage!r}")
    base = Path(root)
    scenario = load_scenario(stage, scenarios_dir)
    stage_text = (base / scenario["stage_file"]).read_text(encoding="utf-8")
    messages = build_messages(scenario, base)
    generator_role = generator_role or scenario["role"]

    raw = ""
    document: dict | None = None
    generation_error: str | None = None
    generator_result: llm.LLMResult | None = None
    try:
        generator_result = llm.complete(
            generator_role,
            messages,
            production=None,
            transport=transport,
            max_tokens=8000,
            temperature=0.4,
            json_mode=True,
        )
        raw = generator_result.text or ""
        document = parse_json_object(raw)
    except Exception as error:
        generation_error = f"{type(error).__name__}: {error}"

    with tempfile.TemporaryDirectory(prefix=f"stage-eval-{stage}-") as tmp:
        work = Path(tmp)
        if document is not None and stage != "stage3":
            # Same layout the deterministic checker expects for that stage's file.
            target = work / (
                "scout/00_premises.json" if stage == "stage0" else scenario["output_name"]
            )
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        if stage == "stage0":
            deterministic = stage0_checks(document, scenario, base)
        elif stage == "stage2":
            deterministic = stage2_checks(document, base)
        else:
            deterministic = stage3_checks(document, scenario, work, base)

    judged_assertions = tuple(item for item in ASSERTIONS[stage] if item.kind == "J")
    if generation_error:
        judged = [
            Verdict(item, False, f"no output: {generation_error}", verdict="FAIL")
            for item in judged_assertions
        ]
        grader_result = None
    elif document is None:
        judged = [
            Verdict(item, False, "output is not a JSON object", verdict="FAIL")
            for item in judged_assertions
        ]
        grader_result = None
    else:
        judged, grader_result = grade_judged(
            judged_assertions,
            raw,
            stage_text,
            role=grader_role,
            transport=transport,
        )

    deterministic_verdicts = _verdicts(stage, deterministic)
    verdicts = deterministic_verdicts + judged
    generator_meta = _result_meta(generator_result, generator_role)
    grader_meta = _result_meta(grader_result, grader_role)
    same_model = bool(
        generator_meta and grader_meta and generator_meta["model_key"] == grader_meta["model_key"]
    )
    if same_model:
        print(
            "warning: the grader resolved to the generator's model "
            f"({generator_meta['model_key']}); the judged verdicts are not independent",
            file=sys.stderr,
        )

    now = datetime.now(timezone.utc)
    counts = {
        kind: {
            "pass": sum(1 for item in verdicts if item.assertion.kind == kind and item.passed),
            "total": sum(1 for item in verdicts if item.assertion.kind == kind),
        }
        for kind in ("D", "J")
    }
    deterministic_all_pass = all(item.passed for item in deterministic_verdicts)
    payload = {
        "stage": stage,
        "generated_at": now.isoformat(timespec="seconds"),
        "utc_date": now.strftime("%Y-%m-%d"),
        "stage_file": scenario["stage_file"],
        "scenario": str(
            (Path(scenarios_dir) / f"{stage}.json").resolve().relative_to(base.resolve())
        )
        if (Path(scenarios_dir) / f"{stage}.json").resolve().is_relative_to(base.resolve())
        else str(Path(scenarios_dir) / f"{stage}.json"),
        "output_name": scenario["output_name"],
        "generator": generator_meta,
        "grader": grader_meta,
        "grader_same_model": same_model,
        "generation_error": generation_error,
        "output_raw": raw,
        "output_json": document,
        "assertions": [item.as_dict() for item in verdicts],
        "counts": counts,
        "deterministic_all_pass": deterministic_all_pass,
        "summary": _summary(stage, verdicts, generator_meta, grader_meta),
    }

    out_path = Path(out_dir) / f"{now.strftime('%Y-%m-%d')}-{stage}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload["results_path"] = str(out_path)
    out_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    for item in verdicts:
        print(f"[{item.assertion.kind}] {item.verdict} {item.assertion.id}: {item.evidence}")
    print(payload["summary"])
    print(f"wrote {out_path}")
    return payload


def run_all(
    *,
    generator_role: str | None = None,
    grader_role: str = DEFAULT_GRADER_ROLE,
    transport: llm.Transport | None = None,
    scenarios_dir: Path | str = SCENARIOS_DIR,
    out_dir: Path | str = RESULTS_DIR,
    root: Path | str = ROOT,
) -> dict[str, dict]:
    """Run every stage in order (same flags for all of them)."""
    return {
        stage: evaluate(
            stage,
            generator_role=generator_role,
            grader_role=grader_role,
            transport=transport,
            scenarios_dir=scenarios_dir,
            out_dir=out_dir,
            root=root,
        )
        for stage in STAGES
    }


# --- cli ----------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run a stage prompt against a frozen scenario on a Tier-1 generator and "
            "grade the judged assertions with a DIFFERENT model."
        ),
    )
    parser.add_argument(
        "stage",
        choices=[*STAGES, "all"],
        help="which stage to evaluate, or all three",
    )
    parser.add_argument(
        "--gen-role",
        metavar="ROLE",
        help=(
            "generator role from config/models.yaml "
            "(default: the stage's own role: scout, orchestrator, scriptwriter)"
        ),
    )
    parser.add_argument(
        "--grader-role",
        metavar="ROLE",
        default=DEFAULT_GRADER_ROLE,
        help="role that scores the [J] assertions (default: fact_checker)",
    )
    parser.add_argument(
        "--out",
        metavar="DIR",
        default=str(RESULTS_DIR),
        help="results directory (default: harness/evals/results)",
    )
    args = parser.parse_args(argv)

    stages = STAGES if args.stage == "all" else (args.stage,)
    payloads = {
        stage: evaluate(
            stage,
            generator_role=args.gen_role,
            grader_role=args.grader_role,
            out_dir=args.out,
        )
        for stage in stages
    }
    return 0 if all(payload["deterministic_all_pass"] for payload in payloads.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
