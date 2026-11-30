"""`studio` console script: routing table, model checks, usage reports, QA, mastering, packaging."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

from . import gates, master, music, package, paths, qa, scout
from .llm import check_model, load_routing


class _NoStep:
    """Stand-in for a task step when the registry is unavailable."""

    def note(self, detail: str) -> None:
        return None

    def __enter__(self) -> "_NoStep":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class _TaskGuard:
    """Best-effort task recording: a broken task store must never break the command."""

    def __init__(self, title: str, *, kind: str = "script", root=None, meta=None) -> None:
        self.holder = None
        self.tasks = None
        try:
            from . import tasks

            self.tasks = tasks
            self.holder = tasks.task(title, kind=kind, root=root, meta=meta)
        except Exception as exc:  # `.work/tasks` may be unwritable or broken
            print(f"warning: could not record this run as a task: {exc}", file=sys.stderr)

    def step(self, name: str):
        if self.holder is None:
            return _NoStep()
        try:
            return self.holder.step(name)
        except Exception as exc:
            print(f"warning: could not record a task step: {exc}", file=sys.stderr)
            return _NoStep()

    def done(self, name: str, detail: str = "") -> None:
        """Record an already-finished step (safe at any return point)."""
        step = self.step(name)
        try:
            step.note(detail)
            step.__exit__(None, None, None)
        except Exception as exc:
            print(f"warning: could not record a task step: {exc}", file=sys.stderr)

    def finish(self, code: int, reason: str = "", detail: str = "") -> int:
        """Close the task as done (0) or failed (anything else); return `code`."""
        if self.holder is None or self.tasks is None:
            return code
        try:
            if code == 0:
                self.holder.__exit__(None, None, None)
            else:
                failure = self.tasks.TaskFailure(
                    reason or f"The command exited with code {code}.",
                    code="command.failed",
                    detail=detail,
                )
                self.holder.__exit__(type(failure), failure, None)
        except Exception as exc:
            print(f"warning: could not record the task result: {exc}", file=sys.stderr)
        return code


def _recorded(title: str, *, kind: str = "script", root=None, meta=None) -> _TaskGuard:
    """Open a task for a command; every call is guarded, so the command still runs."""
    return _TaskGuard(title, kind=kind, root=root, meta=meta)


class _PhaseLogger:
    """Turn each pull-phase log line into a task step, closing the previous one."""

    def __init__(self, guard: _TaskGuard) -> None:
        self.guard = guard
        self.current = None

    def log(self, line: str) -> None:
        print(line, file=sys.stderr)
        self.close()
        step = self.guard.step(line.strip()[:200] or "pull")
        try:
            step.__enter__()
        except Exception as exc:
            print(f"warning: could not record a task step: {exc}", file=sys.stderr)
            return
        self.current = step

    def close(self, exc: BaseException | None = None) -> None:
        step, self.current = self.current, None
        if step is None:
            return
        try:
            if exc is None:
                step.__exit__(None, None, None)
            else:
                step.__exit__(type(exc), exc, None)
        except Exception as error:
            print(f"warning: could not record a task step: {error}", file=sys.stderr)


def _print_routing_table() -> None:
    routing = load_routing()
    width = max((len(name) for name in routing.roles), default=4)
    print(f"{'role':<{width}}  tier  manual  models (ordered fallback)")
    print(f"{'-' * width}  ----  ------  -------------------------")
    for name, role in routing.roles.items():
        chain = " -> ".join(f"{key} ({routing.models[key].id})" for key in role.models)
        manual = "yes" if role.manual_only else "-"
        print(f"{name:<{width}}  {role.tier:>4}  {manual:>6}  {chain}")


def _run_checks() -> None:
    routing = load_routing()
    for key, spec in routing.models.items():
        provider = routing.providers[spec.provider]
        if provider.kind != "openai":
            print(f"{key:<16} SKIP     opencode-kind model; check with `opencode run -m {spec.id}`")
            continue
        ok, seconds, error = check_model(spec, routing)
        status = "ok  " if ok else "FAIL"
        detail = f"{seconds:.1f}s" if ok else error
        print(f"{key:<16} {status}   {detail}")


def cmd_models(check: bool) -> int:
    _print_routing_table()
    if check:
        print()
        _run_checks()
    return 0


def cmd_report(slug: str) -> int:
    log_path = paths.PRODUCTIONS_DIR / slug / "usage.jsonl"
    if not log_path.exists():
        print(f"no usage log found: {log_path}", file=sys.stderr)
        return 1

    entries = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    total = len(entries)
    ok_entries = [entry for entry in entries if entry.get("ok")]
    by_tier = Counter(int(entry.get("tier", 0)) for entry in entries)
    failed = Counter(str(entry.get("model_key")) for entry in entries if not entry.get("ok"))
    tier3 = [entry for entry in ok_entries if entry.get("tier") == 3]
    tier1_ok = sum(1 for entry in ok_entries if entry.get("tier") == 1)
    share = (100.0 * tier1_ok / len(ok_entries)) if ok_entries else 0.0
    total_seconds = sum(float(entry.get("seconds") or 0.0) for entry in entries)

    print(f"usage report: {slug}")
    print(f"  total model calls:        {total}")
    for tier in sorted(by_tier):
        print(f"  tier {tier} calls:             {by_tier[tier]}")
    print(f"  tier-1 share of AI calls: {share:.1f}% (of {len(ok_entries)} successful calls)")
    if failed:
        print("  failed attempts by model:")
        for key, count in failed.most_common():
            print(f"    {key}: {count}")
    else:
        print("  failed attempts by model: none")
    print(f"  claude (tier-3) calls:    {len(tier3)}")
    for entry in tier3:
        reason = entry.get("escalate_reason") or "(no reason recorded)"
        print(f"    - {reason}")
    print(f"  total model time:         {total_seconds:.1f} s")
    return 0


def cmd_package(slug: str, niche_data: Path | None, no_llm: bool) -> int:
    try:
        result = package.package_production(slug, niche_data=niche_data, no_llm=no_llm)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if no_llm:
        reference = result["reference_title"]
        print(f"packaged (no-llm): {slug}")
        print(f"  srt cues:        {result['srt_cue_count']}")
        print(f"  srt mismatches:  {len(result['srt_mismatches'])}")
        for mismatch in result["srt_mismatches"]:
            print(f"    - {mismatch}")
        print(f"  niche rows:      {result['niche']['rows']} (from {result['niche']['source']})")
        print(f"  niche tokens:    {result['niche']['tokens']}")
        print(
            f"  reference title: {reference['title']!r} "
            f"(niche_overlap_raw {reference['niche_overlap_raw']:.3f}, "
            f"chars {reference['chars']}, front_loaded {reference['front_loaded']})"
        )
        print(f"  written:         {result['out_dir']}")
        return 0

    for mismatch in result["srt_mismatches"]:
        print(f"warning: SRT does not match script: {mismatch}", file=sys.stderr)
    print(f"top 3 titles for {slug}:")
    for row in [item for item in result["titles"] if item["top_3"]]:
        judge = row["judge"]
        print(f"  {row['rank']}. {row['score']:.3f}  {row['title']}")
        print(
            f"     curiosity {judge['curiosity']} / clarity {judge['clarity']} / "
            f"accuracy {judge['accuracy']}"
            + (f" — {judge['reason']}" if judge["reason"] else "")
        )
    print(f"hashtags: {' '.join(result['hashtags'])}")
    print(f"pinned comment: {result['pinned_comment']}")
    return 0


def cmd_qa(slug: str, video: Path | None) -> int:
    gates.emit_warnings(paths.ROOT, slug)
    try:
        if package.ensure_short_timeline(slug):
            print(f"timeline written from scenes: {paths.PRODUCTIONS_DIR / slug / '07_timeline.json'}")
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    try:
        report = qa.run_qa(slug, video)
    except (FileNotFoundError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"qa: {slug}  ({report['video']})")
    for item in report["checks"]:
        status = "ok  " if item["passed"] else ("WARN" if item.get("severity") == "warning" else "FAIL")
        print(f"  {status} {item['name']:<26} {_qa_detail(item)}")
    print()
    if report["passed"]:
        print(f"gate passed ({len(report['checks'])} checks, {len(report['warnings'])} warnings)")
    else:
        print(f"gate FAILED: {', '.join(report['failed'])}")
    print(f"report: {paths.PRODUCTIONS_DIR / slug / 'qa' / 'final_qa_report.json'}")
    return 0 if report["passed"] else 1


def _qa_detail(item: dict) -> str:
    """One compact line of evidence for a gate check."""
    value = item["value"]
    if item["name"] == "stillness" and isinstance(value, dict):
        return f"worst {value['worst']} {value['worst_fraction']:.0%} still"
    if item["name"] == "cue_gaps" and isinstance(value, list):
        if not value:
            return "no gaps"
        return ", ".join(f"{gap['start']:.1f}-{gap['end']:.1f}s" for gap in value[:4])
    if item["name"] == "caption_text_matches_script" and isinstance(value, list):
        return value[0] if value else "matches"
    if isinstance(value, float):
        return f"{value:.3f} (want {item['threshold']})"
    if isinstance(value, list):
        return f"{len(value)} item(s) (want {item['threshold']})"
    if isinstance(value, dict):
        return f"want {item['threshold']}"
    return f"{value} (want {item['threshold']})"


def cmd_master(slug: str, video: Path | None, target_lufs: float) -> int:
    source = Path(video) if video is not None else (
        paths.PRODUCTIONS_DIR / slug / "renders" / "final.mp4"
    )
    destination = paths.PRODUCTIONS_DIR / slug / "renders" / "final_mastered.mp4"
    try:
        report = master.master_run(source, destination, target_lufs=target_lufs)
    except (FileNotFoundError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"mastered {slug}")
    print(f"  source: {source}")
    print(f"  output: {report.path}")
    print(
        f"  loudness: {report.integrated_lufs} LUFS, "
        f"{report.true_peak_dbtp} dBTP "
        f"(target {report.target_lufs:.1f} LUFS, <= -1 dBTP, "
        f"{report.attempts} pass{'es' if report.attempts != 1 else ''})"
    )
    return 0


def cmd_voice(args) -> int:
    """Synthesize narration, write timing.json, loudnorm + publish the voice."""
    from .voice_cmd import run_voice

    guard = _recorded(
        f"voice {args.slug}",
        root=paths.ROOT,
        meta={"provider": getattr(args, "provider", None) or "script"},
    )
    try:
        code = run_voice(args, steps=guard.step)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return guard.finish(1, str(exc))
    if code:
        return guard.finish(code, f"Voice synthesis exited with code {code}.")
    return guard.finish(0)


def cmd_timeline(args) -> int:
    """Build 07_timeline.json from the v2 storyboard + measured timing."""
    from . import timeline as timeline_mod

    gates.emit_warnings(paths.ROOT, args.slug)
    prod_dir = paths.PRODUCTIONS_DIR / args.slug
    script_path = args.script or prod_dir / "03_script.json"
    storyboard_path = args.storyboard or prod_dir / "05_storyboard.json"
    timing_path = args.timing or prod_dir / "06_audio" / "timing.json"
    out_path = args.out or prod_dir / "07_timeline.json"

    for path, label in (
        (script_path, "script"),
        (storyboard_path, "storyboard"),
        (timing_path, "voice timing"),
    ):
        if not path.is_file():
            print(f"no {label} found: {path}", file=sys.stderr)
            return 1

    try:
        timeline = timeline_mod.build_timeline_from_paths(
            args.slug,
            script_path,
            storyboard_path,
            timing_path,
            out_path if str(out_path) != "-" else None,
        )
    except timeline_mod.TimelineError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(timeline_mod.report_timeline(timeline))
    print(f"written: {out_path}")
    return 0


def cmd_music(slug: str) -> int:
    """Build the music stem from the timeline's additive `music_plan`."""
    timeline_path = paths.PRODUCTIONS_DIR / slug / "07_timeline.json"
    if not timeline_path.is_file():
        print(f"no timeline found: {timeline_path}", file=sys.stderr)
        return 1
    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    plan = timeline.get("music_plan")
    if not plan:
        print(f"no music_plan in timeline: {timeline_path}", file=sys.stderr)
        return 1

    # track paths are project-root-relative, matching the rest of the timeline
    root = paths.ROOT
    resolved = {
        name: str(root / value if not Path(value).is_absolute() else value)
        for name, value in (plan.get("tracks") or {}).items()
    }
    plan = {**plan, "tracks": resolved}

    out_path = paths.PRODUCTIONS_DIR / slug / "06_audio" / "music_stem.wav"
    try:
        report = music.build_music(
            plan,
            float(timeline.get("durationSeconds", 0.0)),
            music._word_spans_from_timeline(timeline),
            out_path,
        )
    except (ValueError, FileNotFoundError, RuntimeError, AssertionError) as exc:
        print(f"music stem failed: {exc}", file=sys.stderr)
        return 1

    print(f"music stem: {slug}  ({out_path})")
    for sec in report["sections"]:
        lowpass = f"  lowpass {sec['lowpass_hz']:.0f} Hz" if sec["lowpass_hz"] else ""
        print(
            f"  {sec['from']:>6.2f}-{sec['to']:>6.2f}s  {sec['track']:<8} "
            f"{sec['level_db']:>+.1f} dB{lowpass}"
        )
    if report["chosen_offsets"]:
        picks = ", ".join(
            f"{pick['track']}@{pick['from']:.2f}s" for pick in report["chosen_offsets"]
        )
        print(f"  phrase-aware entry: {picks}")
    print(f"  measured loudness: {report['measured_lufs']:.1f} LUFS")
    print(
        f"  max gain step: {report['max_step_db_per_50ms']:.2f} dB per 50 ms "
        f"(limit {music.MAX_STEP_DB_PER_50MS:.0f}, no hard switches)"
    )
    return 0


def cmd_film_brief(args) -> int:
    """Write the Tier-0 film-brief bundle the long-form film builder reads."""
    from . import filmbrief

    try:
        report = filmbrief.build_brief(args.slug, args.style, out_dir=args.out)
    except (filmbrief.BriefError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    pack = report["packaging"]
    print(f"film brief: {args.slug}  -> {report['out_dir']}")
    print(
        f"  duration {report['duration']:.2f} s | {report['words']} words | "
        f"{report['chapters']} chapters | narration from {report['narration_source']}"
    )
    print(
        f"  style {report['style']['slug']} approved "
        f"(sha256 {report['style']['style_sha_now']})"
    )
    print(f"  music: {report['music_track'] or 'not chosen yet'}")
    if not pack.get("promise"):
        print(f"  note: {pack['note']}")
    print(f"  files: {', '.join(report['files'])}")
    return 0


def cmd_scout(run: bool) -> int:
    """Rank niche-scan topics and write the gate-0 digest."""
    try:
        result = scout.scout(paths.ROOT, run=run)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if result.source_report is not None:
        print(f"Source: {scout.display_path(result.source_report, paths.ROOT)}")
        print()

    age = result.harvest_age_days
    print(
        "harvest age: none" if age is None else f"harvest age: {age:.1f} days",
        file=sys.stderr,
    )
    if result.warning:
        print(f"warning: {result.warning}", file=sys.stderr)

    if not result.ranked:
        print(result.message, file=sys.stderr)
        return 1

    for index, item in enumerate(result.ranked[:10], start=1):
        print(f"{index}. {item['topic']}")
        print(f"   score {scout.human(item['score'])}  (median x winnability {item['winnability']})")
        print(f"   {item.get('rationale') or scout.explain(item)}")
        if item.get("best_breakout_title"):
            print(f"   format reference: {item['best_breakout_title']}")
        print()
    print(f"digest: {scout.display_path(result.digest_path, paths.ROOT)}")
    return 0


def cmd_radar(args) -> int:
    """Run the weekly niche radar (or print the newest digest table, no network)."""
    from . import radar

    guard = _recorded(
        f"radar {args.niches or 'all niches'}",
        root=paths.ROOT,
        meta={"window": args.window or "default"},
    )

    if args.run or args.report_only:
        mode = "report from cache" if args.report_only else "scan"
        try:
            code, digest = radar.run(
                paths.ROOT,
                report_only=args.report_only,
                niches=args.niches,
                max_queries_per_niche=args.max_queries_per_niche,
                channels_per_niche=args.channels_per_niche,
                candidates_per_niche=args.candidates_per_niche,
                window=args.window,
            )
        except OSError as exc:
            print(f"radar failed: {exc}", file=sys.stderr)
            return guard.finish(1, f"The niche scan could not run: {exc}")
        if code != 0:
            return guard.finish(code, f"The niche scan exited with code {code}.")
        guard.done(f"{mode} the niches", f"exit {code}")
        if digest is not None:
            shown = scout.display_path(digest, paths.ROOT)
            print(f"digest: {shown}")
            guard.done("write the digest", shown)
        return guard.finish(0)

    digest = radar.newest_digest(paths.ROOT)
    if digest is None:
        print("no radar digest yet; run `studio radar --run`", file=sys.stderr)
        return guard.finish(1, "No radar digest has been written yet.")
    print(radar.table(digest.read_text(encoding="utf-8")))
    print()
    print(f"digest: {scout.display_path(digest, paths.ROOT)}")
    return guard.finish(0)


def _gate_approve(slug: str, gate: str, file: Path | None, by: str, note: str) -> int:
    try:
        row = gates.approve(paths.ROOT, slug, gate, file=file, decided_by=by, note=note)
    except (ValueError, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(
        f"approved {gate} for {slug}: {row['file']} sha256 {row['sha256'][:12]} "
        f"by {row['decided_by']} at {row['at']}"
    )
    if row["note"]:
        print(f"  note: {row['note']}")
    return 0


def _gate_check(slug: str) -> int:
    try:
        issues = gates.check(paths.ROOT, slug)
        rows = gates.current(paths.ROOT, slug)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"gates: {slug}")
    if not rows:
        print("  INFO no approvals recorded (nothing to check; record one after the user answers a gate)")
    for line in gates.format_issues(issues):
        print(f"  {line}")
    blocking = [issue for issue in issues if issue.severity == "warning"]
    if blocking:
        print(f"{len(blocking)} approval(s) no longer match the files on disk")
        return 1
    return 0


def _gate_list(slug: str) -> int:
    try:
        rows = gates.history(paths.ROOT, slug)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if not rows:
        print(f"no approvals recorded for {slug}")
        return 0
    latest_index = {str(row.get("gate")): index for index, row in enumerate(rows)}
    table = [
        (
            row.get("gate", ""),
            row.get("at", ""),
            row.get("decided_by", ""),
            str(row.get("sha256", ""))[:12],
            row.get("file", ""),
            str(row.get("note", "")),
            "current" if latest_index.get(str(row.get("gate"))) == index else "",
        )
        for index, row in enumerate(rows)
    ]
    headers = ("gate", "at", "by", "sha256", "file", "note", "current")
    widths = [max(len(headers[i]), *(len(row[i]) for row in table)) for i in range(len(headers))]
    print("  ".join(headers[i].ljust(widths[i]) for i in range(len(headers))))
    print("  ".join("-" * width for width in widths))
    for row in table:
        print("  ".join(row[i].ljust(widths[i]) for i in range(len(headers))))
    return 0


def _studio_root() -> Path:
    """The repo root the conductor works in. STUDIO_ROOT overrides it (tests, web UI)."""
    override = os.environ.get("STUDIO_ROOT")
    return Path(override).resolve() if override else paths.ROOT


def _conductor_outcome(result: str, slug: str) -> int:
    """Print the conductor's stop reason. 0 = gate/finished, 2 = needs the user."""
    print(result)
    if result.startswith("needs_you:"):
        stage = result.split(":", 1)[1]
        print(
            f"needs you: {stage} (see productions/{slug}/events.jsonl, then "
            f"`studio conductor run {slug}`)",
            file=sys.stderr,
        )
        return 2
    if result.startswith("waiting_gate:"):
        stage = result.split(":", 1)[1]
        print(f"gate waiting: `studio conductor approve {slug} {stage}` when ready")
    return 0


def cmd_conductor_make(args) -> int:
    """Create one production (conductor.json) and run it.

    When `config/channel.yaml` has a `lane:` block, the lane is checked first, in
    process (never a subprocess), and nothing is created on a FAIL.
    """
    from .conductor import engine, registry, state

    root = _studio_root()
    slug = args.slug or state.slugify(args.topic)
    guard = _recorded(
        f"make {slug}",
        root=root,
        meta={"format": args.format, "style": args.style},
    )
    prod = state.production_dir(root, slug)
    if prod.exists():
        print(f"production already exists: {prod}", file=sys.stderr)
        return guard.finish(1, f"A production named {slug} already exists.")

    # The lane format is the pipeline format being built: `long` for a long video,
    # `short` for any format whose name starts with `short`.
    lane_format = "short" if args.format.startswith("short") else "long"

    lane = package.load_lane(root / "config" / "channel.yaml")
    results: list[package.RuleResult] = []
    subject = package.split_terms(args.subject)
    if lane is not None:
        if not subject:
            print(package.SUBJECT_PROMPT, file=sys.stderr)
            return guard.finish(2, package.SUBJECT_PROMPT)
        results = package.check_lane(
            root,
            topic=args.topic,
            subject=subject,
            fmt=lane_format,
            from_short=args.from_short,
            override=args.override,
            lane=lane,
        )
        for row in results:
            print(f"{row.rule} {row.status}: {row.message}", file=sys.stderr)
        if any(row.status == "FAIL" for row in results):
            print("Not creating anything: the lane rules above must pass first.", file=sys.stderr)
            failing = "; ".join(
                f"{row.rule}: {row.message}" for row in results if row.status == "FAIL"
            )
            return guard.finish(2, "The lane rules did not pass.", failing)
    guard.done(
        "check the lane rules",
        "no lane configured" if lane is None else f"{len(results)} rules checked",
    )

    try:
        pipeline = registry.load_pipeline(root)
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return guard.finish(1, f"The pipeline registry could not be read: {exc}")

    if lane_format == "short" and not any(
        name.startswith("short") for name in pipeline.formats
    ):
        print(
            "Shorts are not automated in the studio yet. Until they are, make Shorts "
            "with the Shorts pipeline (render/).",
            file=sys.stderr,
        )
        return guard.finish(2, "Shorts are not automated in the studio yet.")

    if args.format not in pipeline.formats:
        print(
            f"unknown format {args.format!r}; have {', '.join(sorted(pipeline.formats))}",
            file=sys.stderr,
        )
        return guard.finish(1, f"Unknown format {args.format!r}.")

    if lane_format == "short":
        kit = root / "harness" / "style" / args.style / "kit" / "render.sh"
        if not kit.is_file():
            print(
                f"This style can't make Shorts yet: {args.style} has no kit/ "
                "(the Shorts renderer).",
                file=sys.stderr,
            )
            return guard.finish(2, f"The style {args.style} has no Shorts renderer (kit/).")

    try:
        state.write_conductor(root, slug, topic=args.topic, format=args.format, style=args.style)
        if subject:
            (prod / "subject.json").write_text(
                json.dumps({"subject_terms": subject}, indent=2) + "\n", encoding="utf-8"
            )
        reason = " ".join(str(args.override or "").split())
        if reason and any(row.status == "OVERRIDDEN" for row in results):
            row = {
                "at": state.utc_now(),
                "stage": "lane",
                "event": "lane_override",
                "reason": reason,
                "attempt": None,
                "model": None,
                "detail": reason,
            }
            path = state.events_path(root, slug)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"created {prod}")
        guard.done("create the production", str(prod))
        result = engine.run(
            root,
            slug,
            until=args.until,
            confirm_opus=args.confirm_opus,
            opus_reason=args.reason,
        )
    except (RuntimeError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return guard.finish(1, str(exc))
    guard.done("run the conductor", result)
    code = _conductor_outcome(result, slug)
    return guard.finish(code, "The conductor needs you." if code else "")


def cmd_channel_stats(args) -> int:
    """Refresh the channel's numbers: the API when a key is set, else the yt-dlp pull."""
    use_api = bool(getattr(args, "api", False)) or (
        not getattr(args, "no_api", False) and bool((os.environ.get("YOUTUBE_API_KEY") or "").strip())
    )
    if use_api:
        return _channel_stats_api(args)
    return _channel_stats_pull(args)


def _load_tool(relative: str, name: str):
    """Load one file from `tools/channel-stats/` (the folder name is not importable)."""
    import importlib.util

    tool = paths.ROOT / "tools" / "channel-stats" / relative
    if not tool.is_file():
        raise FileNotFoundError(f"missing tool: {tool}")
    spec = importlib.util.spec_from_file_location(name, tool)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {tool}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _channel_stats_api(args) -> int:
    """Three YouTube Data API requests; refuses the cooldown unless `--force`."""
    from . import tasks

    try:
        module = _load_tool("yt_api.py", "channel_stats_yt_api")
    except (FileNotFoundError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    try:
        result = module.refresh(paths.ROOT, force=bool(getattr(args, "force", False)))
    except module.Cooldown as wait:
        print(tasks.redact(str(wait)))
        return 3
    except tasks.TaskFailure as failure:
        print(tasks.redact(failure.reason), file=sys.stderr)
        print(f"Fix: {tasks.redact(failure.fix)}", file=sys.stderr)
        if failure.detail:
            print(f"Detail: {tasks.redact(failure.detail)}", file=sys.stderr)
        return 1
    print(f"{result['videos']} videos, {result['requests']} requests -> {result['snapshot']}")
    return 0


def cmd_yt_auth(args) -> int:
    """`studio yt-auth`: connect the channel, or `--status` / `--disconnect`."""
    module = _analytics_tool()
    if module is None:
        return 1
    command = "disconnect" if args.disconnect else "status" if args.status else "auth"
    return module.main([command, "--root", str(paths.ROOT)])


def cmd_channel_analytics(args) -> int:
    """`studio channel-analytics`: one refresh (or a `--probe`) of the owner's numbers."""
    module = _analytics_tool()
    if module is None:
        return 1
    argv = ["probe"] if args.probe else ["refresh"]
    if args.force:
        argv.append("--force")
    return module.main([*argv, "--root", str(paths.ROOT)])


def _analytics_tool():
    try:
        return _load_tool("yt_analytics.py", "channel_stats_yt_analytics")
    except (FileNotFoundError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return None


def _channel_stats_pull(args) -> int:
    """The old yt-dlp pull, kept for `--no-api` and for a machine with no key."""
    guard = _recorded(
        "channel stats",
        root=paths.ROOT,
        meta={"channel": args.channel or "configured channel"},
    )
    try:
        module = _load_tool("pull.py", "channel_stats_pull")
    except (FileNotFoundError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return guard.finish(1, str(exc))
    out_dir = paths.ROOT / module.DEFAULT_OUT
    phases = _PhaseLogger(guard)
    try:
        summary = module.pull(
            args.channel or module.default_channel(paths.ROOT),
            out_dir,
            yt_dlp=args.yt_dlp,
            thumbs=not args.no_thumbs,
            log=phases.log,
        )
    except (FileNotFoundError, RuntimeError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        phases.close(exc)
        return guard.finish(1, str(exc))
    phases.close()
    print(f"{summary['videos']} videos ({summary['with_views']} with a view count) -> {out_dir}")
    for line in summary["failures"]:
        print(f"  failed: {line}", file=sys.stderr)
    if summary["failures"]:
        guard.done("write the channel report", f"{summary['videos']} videos, {len(summary['failures'])} failed pulls")
    else:
        guard.done("write the channel report", f"{summary['videos']} videos")
    return guard.finish(0)


def cmd_conductor_status(slug: str) -> int:
    """Report every stage of the production's format from disk (read-only)."""
    from .conductor import engine, state

    root = _studio_root()
    prod = state.production_dir(root, slug)
    if not prod.is_dir():
        print(f"no production: {prod}", file=sys.stderr)
        return 1
    try:
        rows = engine.stage_status(root, slug)
    except (ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    width = max((len(row["stage"]) for row in rows), default=5)
    print(f"{'stage':<{width}}  {'kind':<5}  {'status':<13}  detail")
    for row in rows:
        print(
            f"{row['stage']:<{width}}  {row['kind']:<5}  {row['status']:<13}  {row['detail']}"
        )
    return 0


def cmd_conductor_run(args) -> int:
    from .conductor import engine

    root = _studio_root()
    try:
        result = engine.run(
            root,
            args.slug,
            until=args.until,
            confirm_opus=args.confirm_opus,
            opus_reason=args.reason,
        )
    except (RuntimeError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return _conductor_outcome(result, args.slug)


def cmd_conductor_approve(args) -> int:
    from .conductor import engine

    root = _studio_root()
    try:
        recorded = engine.approve_gate(root, args.slug, args.stage, note=args.note)
    except (ValueError, FileNotFoundError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    kind = "hash-bound" if recorded["hash_bound"] else "conductor"
    print(f"approved {recorded['gate']} ({kind} gate) for {args.slug}")
    return 0


def cmd_conductor_note(args) -> int:
    from .conductor import state

    root = _studio_root()
    try:
        row = state.add_note(root, args.slug, args.anchor, args.text, by=args.by)
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"note for {args.slug} at {row['anchor']}: {row['text']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="studio", description="Video pipeline console tooling."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    models_parser = sub.add_parser("models", help="print the model routing table")
    models_parser.add_argument("--check", action="store_true", help="ping every openai-kind model")

    doctor_parser = sub.add_parser(
        "doctor", help="check this machine can build a video (PASS / WARN / FAIL, with fixes)"
    )
    doctor_parser.add_argument("--json", action="store_true", help="print the checks as JSON")

    report_parser = sub.add_parser("report", help="usage metrics for one production")
    report_parser.add_argument("slug", help="production directory name")

    qa_parser = sub.add_parser("qa", help="run the final QA gate on one production")
    qa_parser.add_argument("slug", help="production directory name")
    qa_parser.add_argument(
        "--video",
        type=Path,
        default=None,
        help="video to check (default: productions/<slug>/renders/final.mp4)",
    )

    master_parser = sub.add_parser("master", help="loudness-master the finished render")
    master_parser.add_argument("slug", help="production directory name")
    master_parser.add_argument(
        "--video",
        type=Path,
        default=None,
        help="source video (default: productions/<slug>/renders/final.mp4)",
    )
    master_parser.add_argument(
        "--lufs",
        type=float,
        default=master.TARGET_LUFS,
        help=f"integrated loudness target (default: {master.TARGET_LUFS:.0f} LUFS)",
    )

    package_parser = sub.add_parser("package", help="build YouTube packaging for one production")
    package_parser.add_argument("slug", help="production directory name")
    package_parser.add_argument(
        "--niche-data",
        type=Path,
        default=None,
        help="niche-scan harvest jsonl (default: newest under config/packaging.yaml)",
    )
    package_parser.add_argument(
        "--no-llm",
        action="store_true",
        help="write SRT and niche features only; no model calls",
    )

    music_parser = sub.add_parser(
        "music", help="build the music stem from the timeline's music_plan"
    )
    music_parser.add_argument("slug", help="production directory name")

    voice_parser = sub.add_parser(
        "voice", help="synthesize narration + word timing for one production"
    )
    voice_parser.add_argument("slug", help="production directory name")
    voice_parser.add_argument(
        "--provider",
        choices=("kokoro", "elevenlabs", "gemini", "own"),
        default=None,
        help="voice provider (default: the script's voice.provider)",
    )
    voice_parser.add_argument(
        "--voice", default=None, help="voice name/id (default: the script's voice.voice)"
    )
    voice_parser.add_argument(
        "--audio",
        type=Path,
        default=None,
        help="recording to use with the `own` provider",
    )
    voice_parser.add_argument(
        "--script",
        type=Path,
        default=None,
        help="script path override (default: productions/<slug>/03_script.json)",
    )
    voice_parser.add_argument(
        "--force",
        action="store_true",
        help="re-synthesize even when the cached timing matches the script",
    )

    timeline_parser = sub.add_parser(
        "timeline", help="build 07_timeline.json from the v2 storyboard + voice timing"
    )
    timeline_parser.add_argument("slug", help="production directory name")
    timeline_parser.add_argument(
        "--script",
        type=Path,
        default=None,
        help="script path override (default: productions/<slug>/03_script.json)",
    )
    timeline_parser.add_argument(
        "--storyboard",
        type=Path,
        default=None,
        help="storyboard path override (default: productions/<slug>/05_storyboard.json)",
    )
    timeline_parser.add_argument(
        "--timing",
        type=Path,
        default=None,
        help="voice timing override (default: productions/<slug>/06_audio/timing.json)",
    )
    timeline_parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output path override (default: productions/<slug>/07_timeline.json)",
    )

    film_parser = sub.add_parser(
        "film-brief", help="write the long-form film-brief bundle (no model calls)"
    )
    film_parser.add_argument("slug", help="production directory name")
    film_parser.add_argument(
        "--style", required=True, help="approved style slug, e.g. lt-engineering"
    )
    film_parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output directory override (default: productions/<slug>/film/brief)",
    )

    gate_parser = sub.add_parser(
        "gate", help="record or check hash-bound gate approvals (warnings only)"
    )
    gate_sub = gate_parser.add_subparsers(dest="gate_command", required=True)
    gate_approve = gate_sub.add_parser(
        "approve", help="record the user's approval of a gate's current file bytes"
    )
    gate_approve.add_argument("slug", help="production directory name")
    gate_approve.add_argument("gate", choices=gates.GATE_NAMES, help="gate to approve")
    gate_approve.add_argument(
        "--file",
        type=Path,
        default=None,
        help="file to hash (required for 0_scout/8_preview; defaults to the gate's guarded file)",
    )
    gate_approve.add_argument("--by", default="user", help="who decided (default: user)")
    gate_approve.add_argument("--note", default="", help="one-line reason for the record")
    gate_check = gate_sub.add_parser(
        "check", help="report approvals whose file changed or is gone (exit 1 if any)"
    )
    gate_check.add_argument("slug", help="production directory name")
    gate_list = gate_sub.add_parser("list", help="print the approval history for one production")
    gate_list.add_argument("slug", help="production directory name")

    scout_parser = sub.add_parser(
        "scout", help="rank niche-scan topics and write the gate-0 digest"
    )
    scout_mode = scout_parser.add_mutually_exclusive_group()
    scout_mode.add_argument(
        "--run",
        action="store_true",
        help="run the live niche scan first (~7 min, network + yt-dlp)",
    )
    scout_mode.add_argument(
        "--report-only",
        action="store_true",
        help="rank the newest report without scanning (default)",
    )

    radar_parser = sub.add_parser(
        "radar", help="measure every candidate niche and write the weekly digest"
    )
    radar_mode = radar_parser.add_mutually_exclusive_group()
    radar_mode.add_argument(
        "--run",
        action="store_true",
        help="live scan: autocomplete + harvest + channel profiles (network + yt-dlp)",
    )
    radar_mode.add_argument(
        "--report-only",
        action="store_true",
        help="recompute from today's radar caches, no network",
    )
    radar_parser.add_argument("--niches", default=None, help="comma-separated niche ids")
    radar_parser.add_argument(
        "--max-queries-per-niche", type=int, default=None, help="cap expanded queries (default 12)"
    )
    radar_parser.add_argument(
        "--channels-per-niche", type=int, default=None, help="top channels to profile (default 40)"
    )
    radar_parser.add_argument(
        "--candidates-per-niche", type=int, default=None,
        help="breakout candidates per niche, by best single video (default 40)",
    )
    radar_parser.add_argument(
        "--window", default=None, choices=["today", "week", "month", "year"],
        help="YouTube upload window (default month)",
    )

    stats_parser = sub.add_parser(
        "channel-stats", help="pull the channel's public numbers into research/channel-audit/public"
    )
    stats_parser.add_argument(
        "--channel", default=None, help="channel URL (default: `youtube_url` in config/channel.yaml)"
    )
    stats_parser.add_argument(
        "--force", action="store_true", help="API path: ignore the 15-minute cooldown"
    )
    source = stats_parser.add_mutually_exclusive_group()
    source.add_argument(
        "--api", action="store_true",
        help="use the YouTube Data API (default when YOUTUBE_API_KEY is set)",
    )
    source.add_argument(
        "--no-api", action="store_true",
        help="use the old yt-dlp pull instead of the API",
    )
    stats_parser.add_argument(
        "--yt-dlp", default=None, help="path to the yt-dlp binary (default: found on PATH)"
    )
    stats_parser.add_argument(
        "--no-thumbs", action="store_true", help="skip the thumbnail downloads"
    )

    yt_auth_parser = sub.add_parser(
        "yt-auth", help="connect the owner's YouTube account for watch time and retention"
    )
    yt_auth_mode = yt_auth_parser.add_mutually_exclusive_group()
    yt_auth_mode.add_argument(
        "--disconnect", action="store_true", help="delete the stored token"
    )
    yt_auth_mode.add_argument(
        "--status", action="store_true", help="print the connection state and exit"
    )

    analytics_parser = sub.add_parser(
        "channel-analytics",
        help="pull watch time, retention and traffic sources into research/channel-audit/analytics",
    )
    analytics_mode = analytics_parser.add_mutually_exclusive_group()
    analytics_mode.add_argument(
        "--force", action="store_true", help="ignore the 6-hour cooldown"
    )
    analytics_mode.add_argument(
        "--probe", action="store_true", help="ask Google which metric groups it returns"
    )

    make_parser = sub.add_parser(
        "make", help="create a production and run the conductor stage by stage"
    )
    make_parser.add_argument("topic", help="the video topic, in one line")
    make_parser.add_argument("--style", required=True, help="approved style slug, e.g. lt-engineering")
    make_parser.add_argument("--slug", default=None, help="production slug (default: from the topic)")
    make_parser.add_argument("--format", default="long", help="format from config/pipeline.yaml")
    make_parser.add_argument(
        "--subject",
        default=None,
        help='what the video is about, 1-3 words (e.g. "lottery, jackpot"); required on a lane',
    )
    make_parser.add_argument(
        "--from-short",
        default=None,
        help="id of the Short this long video expands (must beat the channel median)",
    )
    make_parser.add_argument(
        "--override",
        default=None,
        help="why you are breaking a lane rule anyway (10+ characters; recorded in events.jsonl)",
    )
    make_parser.add_argument(
        "--confirm-opus",
        action="store_true",
        dest="confirm_opus",
        help="allow the budgeted tier-3 film builder to run",
    )
    make_parser.add_argument("--until", default=None, help="stop after this stage")
    make_parser.add_argument("--reason", default=None, help="escalation reason for an opus budget override")

    conductor_parser = sub.add_parser(
        "conductor", help="run and inspect the stage conductor for one production"
    )
    conductor_sub = conductor_parser.add_subparsers(dest="conductor_command", required=True)
    conductor_status = conductor_sub.add_parser(
        "status", help="one line per stage, derived from the files on disk"
    )
    conductor_status.add_argument("slug", help="production directory name")
    conductor_run = conductor_sub.add_parser("run", help="advance the production without a human")
    conductor_run.add_argument("slug", help="production directory name")
    conductor_run.add_argument("--until", default=None, help="stop after this stage")
    conductor_run.add_argument(
        "--confirm-opus", action="store_true", dest="confirm_opus",
        help="allow the budgeted tier-3 film builder to run",
    )
    conductor_run.add_argument("--reason", default=None, help="opus budget override reason")
    conductor_approve = conductor_sub.add_parser(
        "approve", help="record the user's approval of one stage's gate"
    )
    conductor_approve.add_argument("slug", help="production directory name")
    conductor_approve.add_argument("stage", help="stage whose gate is approved")
    conductor_approve.add_argument("--note", default="", help="one-line reason for the record")
    conductor_note = conductor_sub.add_parser(
        "note", help="add a note anchored to a script line / cue / timestamp"
    )
    conductor_note.add_argument("slug", help="production directory name")
    conductor_note.add_argument("anchor", help="anchor, e.g. L14, C3 or t=83.2")
    conductor_note.add_argument("text", help="the note itself")
    conductor_note.add_argument("--by", default="user", help="who wrote it (default: user)")

    task_parser = sub.add_parser(
        "task", help="record or inspect a task (delegates to `python -m studio.tasks`)"
    )
    task_parser.add_argument(
        "task_args",
        nargs=argparse.REMAINDER,
        help="start | step | end | fail | list | why, with their own flags",
    )

    args = parser.parse_args(argv)
    if args.command == "task":
        from . import tasks

        return tasks.main(args.task_args)
    if args.command == "make":
        return cmd_conductor_make(args)
    if args.command == "conductor":
        if args.conductor_command == "status":
            return cmd_conductor_status(args.slug)
        if args.conductor_command == "run":
            return cmd_conductor_run(args)
        if args.conductor_command == "approve":
            return cmd_conductor_approve(args)
        return cmd_conductor_note(args)
    if args.command == "models":
        return cmd_models(check=args.check)
    if args.command == "doctor":
        from . import doctor

        return doctor.main(["--json"] if args.json else [])
    if args.command == "qa":
        return cmd_qa(args.slug, args.video)
    if args.command == "master":
        return cmd_master(args.slug, args.video, args.lufs)
    if args.command == "package":
        return cmd_package(args.slug, args.niche_data, args.no_llm)
    if args.command == "music":
        return cmd_music(args.slug)
    if args.command == "voice":
        return cmd_voice(args)
    if args.command == "timeline":
        return cmd_timeline(args)
    if args.command == "film-brief":
        return cmd_film_brief(args)
    if args.command == "scout":
        return cmd_scout(args.run)
    if args.command == "radar":
        return cmd_radar(args)
    if args.command == "channel-stats":
        return cmd_channel_stats(args)
    if args.command == "yt-auth":
        return cmd_yt_auth(args)
    if args.command == "channel-analytics":
        return cmd_channel_analytics(args)
    if args.command == "gate":
        if args.gate_command == "approve":
            return _gate_approve(args.slug, args.gate, args.file, args.by, args.note)
        if args.gate_command == "check":
            return _gate_check(args.slug)
        return _gate_list(args.slug)
    return cmd_report(args.slug)


if __name__ == "__main__":
    raise SystemExit(main())
