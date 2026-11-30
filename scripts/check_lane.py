#!/usr/bin/env python3
"""Gate-0 lane check: may this video be made on this channel?

Usage: check_lane.py --topic "..." --subject "a, b" --format short|long
                     [--from-short <video id>] [--override "reason"] [--json]

Reads `config/channel.yaml` (`lane:` block) and the channel numbers at
`lane.long_form.stats_file` (written by `studio channel-stats`).

Rules:
  L1 FAIL, format long: the long video must expand a Short that beat the median. It
         fails when `--from-short` names no Short, that Short is at or below the
         median, or the channel numbers are missing or older than the lane allows.
  L2 WARN: a reach-risk word appears in the topic or the subject.
  L3 WARN: a Short topic on a second-person lane never says "you" or "your".

`--override "reason"` (10+ characters) turns each FAIL into OVERRIDDEN and exits 0.
Exit 0 = no FAIL; 1 = at least one FAIL. Without a `lane:` block every rule skips.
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


def build(
    *,
    topic: str,
    subject: str | None,
    fmt: str,
    from_short: str | None,
    override: str | None,
) -> list[package.RuleResult]:
    lane = package.load_lane(ROOT / "config" / "channel.yaml")
    results = package.check_lane(
        ROOT,
        topic=topic,
        subject=subject,
        fmt=fmt,
        from_short=from_short,
        override=override,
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
    parser = argparse.ArgumentParser(description="Check a proposed video against the channel lane.")
    parser.add_argument("--topic", required=True, help="the video topic, in one line")
    parser.add_argument("--subject", default=None, help='what it is about, e.g. "lottery, jackpot"')
    parser.add_argument("--format", required=True, choices=["short", "long"], help="video format")
    parser.add_argument("--from-short", default=None, help="id of the Short this long video expands")
    parser.add_argument("--override", default=None, help="why you are breaking a FAIL (10+ chars)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of sentences")
    args = parser.parse_args(argv)

    results = build(
        topic=args.topic,
        subject=args.subject,
        fmt=args.format,
        from_short=args.from_short,
        override=args.override,
    )
    outcome = package.verdict(results)
    if args.json:
        print(json.dumps({"verdict": outcome, "results": [row.model_dump() for row in results]}, indent=2))
    else:
        print(f"Lane check for {args.format}:")
        for row in results:
            print(f"  {row.rule} {row.status}: {row.message}")
        print(f"Verdict: {outcome}")
    return 1 if any(row.status == "FAIL" for row in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
