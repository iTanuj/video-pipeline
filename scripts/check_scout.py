#!/usr/bin/env python3
"""Gate-0 acceptance for productions/_scout/<date>/00_premises.json.

Usage: check_scout.py <scout-dir> [--blind] [--shortlist] [--report REPORT.md]
                      [--render-dir DIR] [--catalog CATALOG.md]

The deterministic check always runs (no model) and writes <scout-dir>/00_check.json:
schema validity, unique ids and subjects, `topic` is a topic the newest niche-scan
ranks today, every scene template exists in `render/src/templates/index.ts` (parsed
with a regex, no node) or is `NEW:<name>`, the template-cost budget / new-cast
budget as FLAGS (never rejects) and the title rules (digits, length, banned
phrases, hedging, verbatim evidence copies fail; a non-"What ..." opener and a
Latin binomial warn).

A registry template is only free for a new subject when its class in
`<render-dir>/TEMPLATE_CATALOG.md` is R. Class T templates were built for another
topic's subject, so using one is a build cost: the effective new count is
distinct `NEW:` names + distinct class-T templates used. Class G is allowed but
reported as a refactor, never counted. A registry template missing from the
catalog is class T ("unclassified template").

`--blind` is the tier-2 TEXT reviewer (`reviewer` role, never Claude). The model
sees ONLY `one_still` and the ordered `beat` lines: no title, no subject, no
change, no template names. It answers `{"subject", "change", "what_happens"}` and
writes <scout-dir>/00_blind.json.

`--shortlist` needs 00_blind.json; it scores
`median_views(topic) x winnability(topic) x reuse x family_factor` and writes
shortlist.md with the top three premises for the user's gate-0 pick. The family
factor comes from `family_rank` over the newest harvest (`--harvest` to override):
`1 + 0.25 * min(family_breakouts, 4)`, and `other` scores 1.0.

THE BLIND TEST IS LEXICAL, NOT SEMANTIC. It passes when the reviewer's words
overlap the premise's own words: one subject word and one change word, each of 3+
letters and neither a stopword, matched when one word is a prefix or suffix of the
other ("fly" counts for "housefly"; "beetle" for "dungbeetle"). The change side
only needs a shared five-letter stem. A correct read in different words fails, and
a lucky shared word passes.
It is a cheap filter, not a verdict: the user reads the verbatim answers in
shortlist.md and decides. The same blind check for the finished storyboard is an
open issue (harness/OPEN_ISSUES.md), not part of this gate.

Exit 0 = every stage that ran was clean (warnings and flags allowed);
1 = a premise failed or a stage could not run.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Iterable, Sequence

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # so `import studio` works when run as a script
    sys.path.insert(0, str(ROOT))

from studio import llm, scout  # noqa: E402

SCHEMA_PATH = ROOT / "harness/schemas/scout.schema.json"
DEFAULT_RENDER_DIR = ROOT / "render"
TEMPLATE_CATALOG_NAME = "TEMPLATE_CATALOG.md"
TEMPLATE_CLASSES = ("R", "G", "T")
PACKAGING_PATH = ROOT / "config/packaging.yaml"
RESEARCH_DIR = ROOT / "research"
HARVEST_DIR = ROOT / ".cache" / "niche-scan"

TITLE_PREFIXES = ("What Happens If", "What If", "What Happens When")
HEDGE_WORDS = ("imagine", "hypothetical", "pretend")
MAX_TITLE_CHARS = 60
MAX_NEW_TEMPLATES = 2
# A subject the mascot can play: no new cast kit is needed for these words.
VIEWER_WORDS = {"you", "viewer", "person", "human", "people", "everyone"}
# Reviewer answers arrive from a chat model: stopwords are noise, not evidence.
STOPWORDS = {
    "the", "and", "that", "this", "with", "from", "into", "onto", "over", "under",
    "then", "than", "them", "they", "their", "there", "when", "what", "which",
    "your", "you", "his", "her", "hers", "its", "was", "were", "are", "been",
    "being", "have", "has", "had", "does", "did", "doing", "will", "would",
    "could", "should", "about", "after", "again", "also", "because", "before",
    "being", "between", "both", "each", "more", "most", "much", "only", "other",
    "same", "some", "such", "very", "just", "like", "makes", "make", "made",
    "shows", "show", "seen", "appears", "seems", "still", "becomes", "entire",
    "for", "per", "via", "off", "out", "atop", "unto", "upon",
}

MIN_WORD_LEN = 3        # "owl", "fly", "ant", "bee", "eel": short nouns are subjects too
CHANGE_PREFIX_LEN = 5   # a change word only needs to share its first five letters


# --- fixed inputs ----------------------------------------------------------
def load_schema(path: Path | None = None) -> dict:
    return json.loads(Path(path or SCHEMA_PATH).read_text(encoding="utf-8"))


def banned_phrases(path: Path | None = None) -> list[str]:
    """`banned_phrases` from config/packaging.yaml (the same list `studio package` uses)."""
    raw = yaml.safe_load(Path(path or PACKAGING_PATH).read_text(encoding="utf-8")) or {}
    return [str(phrase) for phrase in raw.get("banned_phrases") or []]


def registry_templates(render_dir: Path | None = None) -> set[str]:
    """Template keys of the registry in `src/templates/index.ts`."""
    index = Path(render_dir or DEFAULT_RENDER_DIR) / "src/templates/index.ts"
    text = index.read_text(encoding="utf-8")
    return set(re.findall(r"^\s*([a-z_][a-z0-9_]*)\s*:", text, re.M))


def template_classes(catalog_path: Path | None = None) -> dict[str, str]:
    """Template name -> class letter from the catalog's tables.

    A row counts when its first cell starts with a backticked snake_case name; the
    last cell's first letter is the class: R, G or T ("R-ish" is R). Every backticked
    name in that first cell gets the row's class, so "`hook_closeup` (was
    `lens_closeup`)" classifies both names. Rows without a R/G/T last cell (kit
    tables, the header) are skipped.
    """
    path = Path(catalog_path or (Path(DEFAULT_RENDER_DIR) / TEMPLATE_CATALOG_NAME))
    if not path.is_file():
        return {}
    classes: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 2 or not re.match(r"`[a-z][a-z0-9_]*`", cells[0]):
            continue
        letter = cells[-1][:1].upper()
        if letter not in TEMPLATE_CLASSES:
            continue
        for name in re.findall(r"`([a-z][a-z0-9_]*)`", cells[0]):
            classes[name] = letter
    return classes


def cast_dirs(render_dir: Path | None = None) -> list[str]:
    """Cast kit directories under `src/kit/cast` (e.g. `chameleon`, `deep-sea`)."""
    base = Path(render_dir or DEFAULT_RENDER_DIR) / "src/kit/cast"
    if not base.is_dir():
        return []
    return sorted(path.name for path in base.iterdir() if path.is_dir())


def find_report(path: Path | str | None = None, research_dir: Path | None = None) -> Path | None:
    """An explicit report, else the newest `research/niche-scan-*.md`."""
    if path is not None:
        candidate = Path(path)
        return candidate if candidate.is_file() else None
    return scout.newest_report(Path(research_dir or RESEARCH_DIR))


def ranked_topics(report: Path | None) -> list[dict]:
    """`studio scout`'s ranked topic rows (median views and winnability)."""
    if report is None:
        return []
    return scout.rank(Path(report).read_text(encoding="utf-8"))


def family_counts(harvest_path: Path | None, report: Path | None) -> dict[str, int]:
    """Breakouts per title family from the harvest: `{family: breakouts}`."""
    path = Path(harvest_path) if harvest_path is not None else None
    if path is None or not path.is_file():
        return {}
    evidence: list[dict] = []
    if report is not None and Path(report).is_file():
        evidence = scout.breakout_evidence(Path(report).read_text(encoding="utf-8"), path)
    return {row["family"]: row["breakouts"] for row in scout.family_rank(path, evidence)}


# --- deterministic check ---------------------------------------------------
def needs_new_cast(subject: str, casts: Iterable[str]) -> bool:
    """True when no cast dir's words all appear in the subject (hyphens as spaces)."""
    words = set(re.findall(r"[a-z0-9]+", subject.lower()))
    if words & VIEWER_WORDS:  # the mascot plays the viewer, so nothing new to draw
        return False
    for name in casts:
        wanted = re.findall(r"[a-z0-9]+", name.lower().replace("-", " "))
        if wanted and all(word in words for word in wanted):
            return False
    return True


def looks_binomial(title: str) -> bool:
    """`Pan troglodytes` shape: capitalised word, then a lowercase Latin suffix."""
    return bool(re.search(r"\b[A-Z][a-z]+ [a-z]+(?:us|um|is|ae)\b", title))


def check_title(
    title: str, evidence_titles: Sequence[str], banned: Sequence[str]
) -> tuple[list[str], list[str]]:
    """Title errors and warnings (channel tone, feed rules, no copied evidence title)."""
    errors: list[str] = []
    warnings: list[str] = []

    if re.search(r"\d", title):
        errors.append("title contains a digit (write numbers as words)")
    if len(title) > MAX_TITLE_CHARS:
        errors.append(f"title is {len(title)} characters (max {MAX_TITLE_CHARS})")
    lowered = title.lower()
    for phrase in banned:
        if phrase.lower() in lowered:
            errors.append(f"title uses the banned phrase {phrase!r}")
    for word in HEDGE_WORDS:
        if re.search(rf"\b{word}", lowered):
            errors.append(f"title hedges with {word!r} (the premise is taken as given)")
    if not title.startswith(TITLE_PREFIXES):
        warnings.append(
            "title does not open with 'What Happens If' / 'What If' / 'What Happens When'"
        )
    if looks_binomial(title):
        warnings.append("title looks like a Latin binomial name")
    if lowered.strip() in {other.lower().strip() for other in evidence_titles}:
        errors.append("title copies an evidence title verbatim")
    return errors, warnings


def check_premise(
    premise: dict,
    known_templates: set[str],
    casts: Sequence[str],
    topic_names: set[str],
    banned: Sequence[str],
    classes: dict[str, str] | None = None,
) -> dict:
    """Deterministic verdict for one premise (schema errors are added by the caller)."""
    errors: list[str] = []
    warnings: list[str] = []
    new_templates: list[str] = []
    topic_specific: list[str] = []
    refactor: list[str] = []
    classes = classes or {}

    topic = premise.get("topic")
    if not topic_names:
        errors.append("no ranked topic list: the niche-scan report is missing or has no table")
    elif topic not in topic_names:
        errors.append(f"topic {topic!r} is not a ranked topic of the scan")

    for position, scene in enumerate(premise.get("scenes") or [], start=1):
        template = scene.get("template") if isinstance(scene, dict) else None
        if not isinstance(template, str) or not template:
            continue
        if template.startswith("NEW:"):
            name = template[4:].strip()
            if not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", name):
                errors.append(f"scene {position}: {template!r} is not NEW:<snake_name>")
            elif name not in new_templates:
                new_templates.append(name)
        elif template not in known_templates:
            errors.append(f"scene {position}: template {template!r} is not in the registry")
        else:
            template_class = classes.get(template)
            if template_class is None:
                warnings.append(
                    f"unclassified template {template!r} in the catalog (counted as class T)"
                )
                template_class = "T"
            if template_class == "T" and template not in topic_specific:
                topic_specific.append(template)
            elif template_class == "G" and template not in refactor:
                refactor.append(template)

    # A class-T template is a build for another topic's subject, so it costs as much
    # as a NEW one; class G is allowed and only reported as a refactor.
    effective_new = len(new_templates) + len(topic_specific)
    if refactor:
        warnings.append(f"needs refactor: {', '.join(refactor)}")

    subject = str(premise.get("subject") or "")
    new_cast = needs_new_cast(subject, casts)

    title = str(premise.get("title") or "")
    evidence_titles = [
        str(item.get("title") or "")
        for item in premise.get("evidence") or []
        if isinstance(item, dict)
    ]
    title_errors, title_warnings = check_title(title, evidence_titles, banned)
    errors.extend(title_errors)
    warnings.extend(title_warnings)

    family = premise.get("family")
    if family == "other":
        warnings.append(
            "family is 'other': copy the title pattern of an evidence video instead"
        )

    flags: list[str] = []
    if effective_new > MAX_NEW_TEMPLATES:
        flags.append(
            f"{effective_new} effective new templates "
            f"({len(new_templates)} NEW + {len(topic_specific)} topic-specific, "
            f"budget {MAX_NEW_TEMPLATES})"
        )
    if new_cast and effective_new > 1:
        flags.append(f"new cast kit plus {effective_new} effective new templates")

    return {
        "id": str(premise.get("id") or ""),
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "new_templates": new_templates,
        "topic_specific_templates": topic_specific,
        "refactor_templates": refactor,
        "effective_new_templates": effective_new,
        "needs_new_cast": new_cast,
        "flags": flags,
    }


def check_document(
    document: dict,
    ranked: Sequence[dict],
    known_templates: set[str],
    casts: Sequence[str],
    banned: Sequence[str],
    schema: dict | None = None,
    classes: dict[str, str] | None = None,
) -> tuple[list[str], list[dict]]:
    """Document-level errors plus one result per premise, in file order."""
    schema = schema or load_schema()
    document_errors: list[str] = []
    schema_errors: dict[int, list[str]] = {}

    for error in jsonschema.Draft7Validator(schema).iter_errors(document):
        path = list(error.path)
        message = f"schema: {'/'.join(str(part) for part in path)}: {error.message}"
        if len(path) >= 2 and path[0] == "premises" and isinstance(path[1], int):
            schema_errors.setdefault(path[1], []).append(message)
        else:
            document_errors.append(message)

    topic_names = {str(row["topic"]) for row in ranked}
    premises = document.get("premises")
    rows: list[dict] = []

    for position, premise in enumerate(premises if isinstance(premises, list) else []):
        if not isinstance(premise, dict):
            rows.append(
                {
                    "id": "",
                    "ok": False,
                    "errors": [f"premise {position}: not an object"],
                    "warnings": [],
                    "new_templates": [],
                    "topic_specific_templates": [],
                    "refactor_templates": [],
                    "effective_new_templates": 0,
                    "needs_new_cast": True,
                    "flags": [],
                }
            )
            continue
        row = check_premise(premise, known_templates, casts, topic_names, banned, classes)
        row["errors"] = schema_errors.get(position, []) + row["errors"]
        row["ok"] = not row["errors"]
        rows.append(row)

    # ids and subjects must be unique across the ten; both are hard gate rules.
    seen_ids: dict[str, int] = {}
    seen_subjects: dict[str, int] = {}
    for position, (row, premise) in enumerate(
        zip(rows, premises if isinstance(premises, list) else [])
    ):
        if not isinstance(premise, dict):
            continue
        premise_id = row["id"]
        if premise_id in seen_ids:
            row["errors"].append(f"duplicate id {premise_id!r} (also premise #{seen_ids[premise_id]})")
        else:
            seen_ids[premise_id] = position + 1
        key = re.sub(r"\s+", " ", str(premise.get("subject") or "").lower()).strip()
        if key and key in seen_subjects:
            row["errors"].append(
                f"subject {premise.get('subject')!r} is already used by premise "
                f"#{seen_subjects[key]} ({rows[seen_subjects[key] - 1]['id']!r})"
            )
        elif key:
            seen_subjects[key] = position + 1
        row["ok"] = not row["errors"]

    return document_errors, rows


# --- tier-2 blind reviewer -------------------------------------------------
BLIND_SYSTEM = (
    "You are a viewer who has never seen this video. You get one still frame and the "
    "beats in order. Say what the subject is, what visibly changes, and what happens. "
    "Answer with ONE JSON object only: "
    '{"subject": "...", "change": "...", "what_happens": "..."}'
)


def blind_messages(one_still: str, beats: Sequence[str]) -> list[dict]:
    """The reviewer's whole view: one still and the beats, nothing else."""
    lines = [f"One frame: {one_still}", "", "Beats, in order:"]
    lines.extend(f"{position}. {beat}" for position, beat in enumerate(beats, start=1))
    return [
        {"role": "system", "content": BLIND_SYSTEM},
        {"role": "user", "content": "\n".join(lines)},
    ]


def parse_answer(text: str) -> dict | None:
    """First `{...}` object in `text`, code fences and prose tolerated."""
    cleaned = re.sub(r"```[A-Za-z]*", "", text or "")
    start = cleaned.find("{")
    if start < 0:
        return None
    depth = 0
    for end in range(start, len(cleaned)):
        char = cleaned[end]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                try:
                    parsed = json.loads(cleaned[start : end + 1])
                except json.JSONDecodeError:
                    return None
                return parsed if isinstance(parsed, dict) else None
    return None


def content_words(text: str) -> list[str]:
    """Lower-cased words of 3+ letters that carry meaning (stopwords are noise)."""
    return [
        word
        for word in re.findall(r"[a-z']+", text.lower())
        if len(word) >= MIN_WORD_LEN and word not in STOPWORDS
    ]


def words_related(word: str, token: str) -> bool:
    """True when one word is a prefix or a suffix of the other ("fly" ~ "housefly")."""
    short, long = (word, token) if len(word) <= len(token) else (token, word)
    return long.startswith(short) or long.endswith(short)


def lexical_pass(answer_text: str, subject: str, change: str) -> dict:
    """Word-overlap test: one subject word, one change prefix. Deliberately crass.

    Lexical only, so a correct answer in other words fails and a shared word passes.
    Prefix/suffix matching is what lets "fly" answer "a housefly" and "beetle" answer
    "a dung beetle"; the 3-letter floor is what lets "owl" and "fly" be subjects.
    """
    tokens = content_words(answer_text or "")
    matched_subject = [
        word
        for word in content_words(subject)
        if any(words_related(word, token) for token in tokens)
    ]
    change_stems = [word[:CHANGE_PREFIX_LEN] for word in content_words(change)]
    matched_change = [
        stem for stem in change_stems if any(words_related(stem, token) for token in tokens)
    ]
    return {
        "pass": bool(matched_subject) and bool(matched_change),
        "matched_subject": sorted(set(matched_subject)),
        "matched_change": sorted(set(matched_change)),
    }


def run_blind(
    premises: Sequence[dict],
    checked: Sequence[dict],
    *,
    transport: llm.Transport | None = None,
    production: str | None = None,
) -> dict:
    """Ask the reviewer about every deterministic-OK premise; return the 00_blind payload.

    `transport` is forwarded to `studio.llm.complete`, so tests stay offline. A model
    error or an unparsable answer is a FAIL with the raw text kept for the user.
    """
    accepted = {row["id"] for row in checked if row.get("ok")}
    rows: list[dict] = []

    for premise in premises:
        if premise.get("id") not in accepted:
            continue
        beats = [str(scene.get("beat") or "") for scene in premise.get("scenes") or []]
        messages = blind_messages(str(premise.get("one_still") or ""), beats)
        raw = ""
        answer: dict | None = None
        try:
            result = llm.complete(
                "reviewer",
                messages,
                production=production,
                transport=transport,
                max_tokens=400,
                json_mode=True,
            )
            raw = result.text or ""
            answer = parse_answer(raw)
        except Exception as error:  # provider down, no key, tier gate: all are a failed check
            raw = f"model error: {error}"

        answer_text = (
            " ".join(str(answer.get(key) or "") for key in ("subject", "change", "what_happens"))
            if answer is not None
            else raw
        )
        verdict = lexical_pass(
            answer_text if answer is not None else "",
            str(premise.get("subject") or ""),
            str(premise.get("change") or ""),
        )
        rows.append(
            {
                "id": premise.get("id"),
                "answer": answer,
                "raw": raw,
                "passed": verdict["pass"] if answer is not None else False,
                "matched_subject": verdict["matched_subject"],
                "matched_change": verdict["matched_change"],
            }
        )
    return {"premises": rows}


# --- shortlist -------------------------------------------------------------
def reuse_factor(new_template_count: int) -> float:
    """How much of the build the existing registry covers."""
    if new_template_count <= 1:
        return 1.0
    if new_template_count == 2:
        return 0.7
    return 0.4


def family_factor(family: str | None, breakouts: dict[str, int] | None) -> float:
    """1 + 0.25 per breakout family hit (max 4); `other` and unknown score 1.0."""
    if not breakouts or family in (None, "other"):
        return 1.0
    return 1.0 + 0.25 * min(breakouts.get(str(family), 0), 4)


def score_premise(
    premise: dict,
    row: dict,
    by_topic: dict[str, dict],
    family_breakouts: dict[str, int] | None = None,
) -> dict:
    """median views x winnability x reuse x family factor, parts kept for the report."""
    topic = by_topic.get(str(premise.get("topic") or ""))
    new_templates = row.get("new_templates") or []
    effective = row.get("effective_new_templates")
    if effective is None:  # older check rows: fall back to the NEW names only
        effective = len(new_templates)
    reuse = reuse_factor(effective)
    family = premise.get("family")
    factor = family_factor(family, family_breakouts)
    median = topic["median_views"] if topic else None
    winnability = topic["winnability"] if topic else None
    score = (
        median * winnability * reuse * factor
        if median is not None and winnability is not None
        else None
    )
    return {
        "median_views": median,
        "winnability": winnability,
        "reuse": reuse,
        "family": family,
        "family_factor": factor,
        "new_template_count": len(new_templates),
        "effective_new_template_count": effective,
        "score": score,
    }


def build_shortlist(
    premises: Sequence[dict],
    checked: Sequence[dict],
    blind: dict,
    ranked: Sequence[dict],
    family_breakouts: dict[str, int] | None = None,
) -> tuple[str, list[dict]]:
    """Markdown for the gate-0 pick plus the ranked eligible rows."""
    rows_by_id = {row["id"]: row for row in checked}
    blind_by_id = {row["id"]: row for row in blind.get("premises") or []}
    by_topic = {str(row["topic"]): row for row in ranked}

    eligible: list[dict] = []
    rejected: list[dict] = []
    for premise in premises:
        premise_id = premise.get("id")
        row = rows_by_id.get(premise_id)
        blind_row = blind_by_id.get(premise_id)
        if row is None:
            rejected.append({"id": premise_id, "reason": "no deterministic check row"})
            continue
        if not row.get("ok"):
            rejected.append(
                {"id": premise_id, "reason": "deterministic check failed: " + "; ".join(row["errors"])}
            )
            continue
        if blind_row is None:
            rejected.append({"id": premise_id, "reason": "no blind answer (run --blind)"})
            continue
        if not blind_row.get("passed"):
            rejected.append(
                {
                    "id": premise_id,
                    "reason": "blind reader did not name the subject and the change "
                    f"(subject words {blind_row.get('matched_subject') or 'none'}, "
                    f"change words {blind_row.get('matched_change') or 'none'})",
                }
            )
            continue
        breakdown = score_premise(premise, row, by_topic, family_breakouts)
        eligible.append({"premise": premise, "row": row, "blind": blind_row, "breakdown": breakdown})

    eligible.sort(key=lambda item: item["breakdown"]["score"] or 0, reverse=True)
    top = eligible[:3]

    lines = ["# Gate 0 shortlist", ""]
    lines.append(
        "Ranked by `median_views x winnability x reuse x family factor` "
        f"over {len(eligible)} eligible premise(s)."
    )
    lines.append("")
    if len(top) < 3:
        lines.append(
            f"Only {len(top)} premise(s) passed both the deterministic check and the blind read; "
            "the rest are listed with their reasons below."
        )
        lines.append("")

    for position, item in enumerate(top, start=1):
        premise, row, blind_row, breakdown = item["premise"], item["row"], item["blind"], item["breakdown"]
        score_text = scout.human(breakdown["score"]) if breakdown["score"] is not None else "n/a"
        median_text = scout.human(breakdown["median_views"])
        winnability_text = (
            f"{breakdown['winnability']:.2f}" if breakdown["winnability"] is not None else "n/a"
        )
        lines.append(f"## {position}. {premise.get('title')}  (`{premise.get('id')}`)")
        lines.append("")
        lines.append(
            f"Score {score_text} = {median_text} median views x {winnability_text} winnability "
            f"x {breakdown['reuse']:.1f} reuse x {breakdown['family_factor']:.2f} family"
        )
        lines.append("")
        lines.append(f"- Topic: {premise.get('topic')}")
        lines.append(f"- Family: {premise.get('family') or 'other'}")
        lines.append("- Evidence:")
        for evidence in premise.get("evidence") or []:
            views = scout.human(evidence.get("views"))
            multiple = evidence.get("multiple")
            multiple_text = f"{multiple:.0f}x subs" if isinstance(multiple, (int, float)) else "subs n/a"
            video_id = evidence.get("video_id") or "n/a"
            lines.append(
                f"  - {evidence.get('channel')} | {views} views | {multiple_text} | `{video_id}` | "
                f"{evidence.get('title')}"
            )
        new_templates = row.get("new_templates") or []
        names = ", ".join(f"`NEW:{name}`" for name in new_templates) or "none"
        topic_specific = row.get("topic_specific_templates") or []
        topic_names_text = ", ".join(f"`{name}`" for name in topic_specific) or "none"
        refactor = row.get("refactor_templates") or []
        refactor_names_text = ", ".join(f"`{name}`" for name in refactor) or "none"
        effective = row.get("effective_new_templates", len(new_templates) + len(topic_specific))
        lines.append(f"- New templates: {len(new_templates)} ({names})")
        lines.append(f"- Topic-specific templates: {len(topic_specific)} ({topic_names_text})")
        lines.append(f"- Refactor templates: {len(refactor)} ({refactor_names_text})")
        lines.append(f"- Effective new templates: {effective}")
        lines.append(f"- Needs a new cast kit: {'yes' if row.get('needs_new_cast') else 'no'}")
        lines.append(f"- Flags: {'; '.join(row.get('flags') or []) or 'none'}")
        lines.append(f"- One still: {premise.get('one_still')}")
        answer = blind_row.get("answer")
        if isinstance(answer, dict):
            lines.append(
                "- Blind answer: subject "
                f"{answer.get('subject')!r}; change {answer.get('change')!r}; what happens "
                f"{answer.get('what_happens')!r}"
            )
        else:
            lines.append(f"- Blind answer (unparsable): {blind_row.get('raw')!r}")
        lines.append("")

    if rejected:
        lines.append("## Rejected before the pick")
        lines.append("")
        for item in rejected:
            lines.append(f"- `{item['id']}`: {item['reason']}")
        lines.append("")

    if len(eligible) > 3:
        lines.append("## Eligible, below the cut")
        lines.append("")
        for item in eligible[3:]:
            score = item["breakdown"]["score"]
            score_text = scout.human(score) if score is not None else "n/a"
            row = item["row"]
            lines.append(
                f"- `{item['premise'].get('id')}`: score {score_text} "
                f"(NEW {len(row.get('new_templates') or [])}, "
                f"topic-specific {len(row.get('topic_specific_templates') or [])}, "
                f"refactor {len(row.get('refactor_templates') or [])})"
            )
        lines.append("")

    lines.append(
        "Gate 0: pick one premise (reply with its id). "
        "No premise enters stage 1 without a passing scout check."
    )
    return "\n".join(lines).rstrip() + "\n", eligible


# --- cli -------------------------------------------------------------------
def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def template_counts(row: dict) -> str:
    """The three class counts and the effective cost, for the console and reports."""
    new_templates = row.get("new_templates") or []
    topic_specific = row.get("topic_specific_templates") or []
    refactor = row.get("refactor_templates") or []
    effective = row.get("effective_new_templates", len(new_templates) + len(topic_specific))
    parts = [
        f"NEW {len(new_templates)}"
        + (f" [{', '.join(new_templates)}]" if new_templates else ""),
        f"topic-specific {len(topic_specific)}"
        + (f" [{', '.join(topic_specific)}]" if topic_specific else ""),
        f"refactor {len(refactor)}"
        + (f" [{', '.join(refactor)}]" if refactor else ""),
    ]
    return f"{', '.join(parts)}; effective new {effective}"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gate-0 checks for productions/_scout/<date>/00_premises.json",
    )
    parser.add_argument("scout_dir", help="directory holding 00_premises.json")
    parser.add_argument(
        "--blind",
        action="store_true",
        help="run the tier-2 blind picture test (one_still + beats only) into 00_blind.json",
    )
    parser.add_argument(
        "--shortlist",
        action="store_true",
        help="rank the eligible premises and write shortlist.md (needs 00_blind.json)",
    )
    parser.add_argument(
        "--report",
        help="niche-scan report to rank topics from (default: newest research/niche-scan-*.md)",
    )
    parser.add_argument(
        "--harvest",
        help="harvest jsonl for the family factor "
        f"(default: newest {scout.HARVEST_GLOB} under .cache/niche-scan)",
    )
    parser.add_argument(
        "--render-dir",
        default=str(DEFAULT_RENDER_DIR),
        help="render workspace to read the template registry and cast kits from",
    )
    parser.add_argument(
        "--catalog",
        help="template catalog with the R/G/T class table "
        f"(default: <render-dir>/{TEMPLATE_CATALOG_NAME})",
    )
    args = parser.parse_args(argv)

    scout_dir = Path(args.scout_dir)
    premises_path = scout_dir / "00_premises.json"
    if not premises_path.is_file():
        print(f"error: {premises_path} not found", file=sys.stderr)
        return 1
    document = json.loads(premises_path.read_text(encoding="utf-8"))
    premises = document.get("premises") if isinstance(document.get("premises"), list) else []

    report = find_report(args.report)
    if report is None:
        print(
            "error: no niche-scan report found; run `studio scout --run` or pass --report",
            file=sys.stderr,
        )
        return 1
    ranked = ranked_topics(report)
    harvest_path = Path(args.harvest) if args.harvest else scout.newest_harvest(HARVEST_DIR)
    family_breakouts = family_counts(harvest_path, report)
    known = registry_templates(Path(args.render_dir))
    casts = cast_dirs(Path(args.render_dir))
    catalog_path = Path(args.catalog or (Path(args.render_dir) / TEMPLATE_CATALOG_NAME))
    classes = template_classes(catalog_path)
    if not catalog_path.is_file():
        print(
            f"warn: no template catalog at {catalog_path}; "
            "every registry template counts as class T",
            file=sys.stderr,
        )

    document_errors, checked = check_document(
        document, ranked, known, casts, banned_phrases(), classes=classes
    )
    report_display = scout.display_path(report, ROOT)
    payload = {
        "date": document.get("date"),
        "source_report": report_display,
        "document_errors": document_errors,
        "premises": checked,
        "ok": not document_errors and all(row["ok"] for row in checked),
    }
    write_json(scout_dir / "00_check.json", payload)

    failures = sum(1 for row in checked if not row["ok"])
    print(f"source: {report_display}")
    print(f"checked {len(checked)} premise(s) against {len(ranked)} ranked topics")
    for row in checked:
        state = "OK" if row["ok"] else "FAIL"
        print(f"{state} {row['id'] or '(no id)'} ({template_counts(row)})")
        for error in row["errors"]:
            print(f"  error: {error}")
        for warning in row["warnings"]:
            print(f"  warn: {warning}")
        for flag in row["flags"]:
            print(f"  flag: {flag}")
    for error in document_errors:
        print(f"document error: {error}")
    print(f"wrote {scout.display_path(scout_dir / '00_check.json', ROOT)}")

    exit_code = 1 if document_errors or failures else 0

    if args.blind:
        blind = run_blind(premises, checked)
        write_json(scout_dir / "00_blind.json", blind)
        passed = sum(1 for row in blind["premises"] if row["passed"])
        print(
            f"blind: {passed}/{len(blind['premises'])} readable; "
            f"wrote {scout.display_path(scout_dir / '00_blind.json', ROOT)}"
        )
        for row in blind["premises"]:
            state = "PASS" if row["passed"] else "FAIL"
            print(f"  blind {state} {row['id']}")

    if args.shortlist:
        blind_path = scout_dir / "00_blind.json"
        if not blind_path.is_file():
            print(
                f"error: {blind_path} not found; run this command once with --blind first",
                file=sys.stderr,
            )
            return 1
        blind = json.loads(blind_path.read_text(encoding="utf-8"))
        markdown, eligible = build_shortlist(premises, checked, blind, ranked, family_breakouts)
        shortlist_path = scout_dir / "shortlist.md"
        shortlist_path.write_text(markdown, encoding="utf-8")
        print(f"shortlist: {len(eligible)} eligible, top {min(3, len(eligible))} written to "
              f"{scout.display_path(shortlist_path, ROOT)}")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
