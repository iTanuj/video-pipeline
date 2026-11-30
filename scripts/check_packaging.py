#!/usr/bin/env python3
"""Gate-0 packaging check: does the title and the thumbnail name the subject?

Usage: check_packaging.py <slug> [--title "..."] [--thumb-text "..."]
                          [--subject "a, b"] [--format short|long] [--json]

Reads `config/channel.yaml` (`lane:` block) and one production. The subject words come
from `--subject`, else `productions/<slug>/subject.json`. The title comes from
`--title`, else `10_package/package.json`. The thumbnail text comes from every
`10_package/thumbnails/*.json`, checked one variant at a time; `--thumb-text` is
checked as one more variant. The format comes from `conductor.json`, else
`10_package/package.json`, else the timeline, else the lane default.

Rules (all report only; a rewritten title is never proposed):
  P1 FAIL  the title contains no subject word
  P2 FAIL  any one thumbnail variant has neither a subject word in its own text nor
           its own `subject_drawn` (SKIP when there are no thumbnails at all)
  P3 WARN  a Short title on a second-person lane never says "you" or "your"
  P4 WARN  a reach-risk word (lane.reach_risk_terms) appears anywhere
  P5 WARN  the production's style is not in `lane.film_styles` (when that list is set)

Exit 0 = no FAIL; 1 = at least one FAIL. Without a `lane:` block every lane rule
skips with a note.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # so `import studio` works when run as a script
    sys.path.insert(0, str(ROOT))

from studio import package  # noqa: E402


def build(args: argparse.Namespace) -> list[package.RuleResult]:
    lane = package.load_lane(ROOT / "config" / "channel.yaml")
    results = package.check_packaging(
        ROOT,
        args.slug,
        title=args.title,
        thumb_text=args.thumb_text,
        subject=args.subject,
        fmt=args.format,
        lane=lane,
    )
    if lane is None:
        results.insert(
            0,
            package.RuleResult(
                rule="LANE",
                status="SKIP",
                message="config/channel.yaml has no lane block, so the lane rules are skipped.",
            ),
        )
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a production's title and thumbnail.")
    parser.add_argument("slug", help="production directory name")
    parser.add_argument("--title", default=None, help="the title you will post")
    parser.add_argument("--thumb-text", default=None, help="the words on the thumbnail")
    parser.add_argument("--subject", default=None, help='what it is about, e.g. "lottery, powerball"')
    parser.add_argument("--format", default=None, choices=["short", "long"], help="video format")
    parser.add_argument("--json", action="store_true", help="print JSON instead of sentences")
    args = parser.parse_args(argv)

    if not (ROOT / "productions" / args.slug).is_dir():
        print(f"no production named {args.slug!r}", file=sys.stderr)
        return 1

    results = build(args)
    outcome = package.verdict(results)
    if args.json:
        payload = {
            "verdict": outcome,
            "results": [row.model_dump() for row in results],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(f"Packaging check for {args.slug}:")
        for row in results:
            print(f"  {row.rule} {row.status}: {row.message}")
        print(f"Verdict: {outcome}")
    return 1 if any(row.status == "FAIL" for row in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
