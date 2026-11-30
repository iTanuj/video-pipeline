"""`studio timeline`: build 07_timeline.json from a v2 storyboard + measured voice timing.

Replaces the per-production generated builder (pilot's tools/build_timeline.py):
every scene carries its props, beat anchors, sfx and end card as DATA in
05_storyboard.json, and this module resolves them against the measured word
timings. Anchor grammar (resolved to scene-local seconds inside a scene,
absolute seconds in `music_plan`):

- word beat:  {"line": "L08", "word": "bolts", "offset": 0.0, "edge": "s"|"e",
               "clamp_min": n?, "clamp_max": n?}
- line edge:  {"line": "L05", "edge": "start"|"end", "offset": n?}
- scene edge: {"scene": "S05", "edge": "start"|"end", "offset": n?, "frac": n?}
  ("frac" = fraction of the scene's duration; scene-local only; "edge" without
  "scene" or "line" means the anchor's own scene)
- derived:    {"from": "<prop path>", "offset": n?, ...clamps} — the referenced
  path is another anchor's resolved value; entries may be "hidden": true so
  intermediate beats never land in the output props.

Two optional TOP-LEVEL storyboard keys, resolved against absolute time (the
same anchor grammar, `base=None`):

- captionStyle: "doc" | "karaoke" | "card" | "none" (landscape looks).
- callouts: [{"at": <anchor>, "dur": s, "text": str, "x": px, "y": px,
             "anim": "slide"|"type"?}]
  each resolved to {"start", "end", "text", "x", "y", "anim"} in absolute
  seconds. A callout is a pill whose CENTRE is (x, y) in frame pixels; these
  keys are copied into the timeline only when present, so timelines for
  productions that do not use them stay byte-identical.
"""

from __future__ import annotations

import copy
import difflib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema

from . import formats, paths

ANCHOR_KEYS = {
    "line", "word", "offset", "edge", "clamp_min", "clamp_max",
    "from", "scene", "frac", "hidden",
}

CALLOUT_STYLES = {"doc", "karaoke", "card", "none"}
CALLOUT_ANIMS = {"slide", "type"}
CALLOUT_KEYS = {"at", "dur", "text", "x", "y", "anim"}
CALLOUT_TEXT_MAX = 22           # characters (render/src/kit/CaptionStyles.tsx pill)
CALLOUT_DUR_MIN, CALLOUT_DUR_MAX = 1.5, 3.5
CALLOUT_GAP_MIN = 2.0           # seconds between one callout's end and the next's start
CALLOUT_MARGIN = 60             # px: the whole pill must stay inside this inset
CALLOUT_CHAR_PX = 26            # pill width estimate: 26 px per character ...
CALLOUT_PILL_PAD = 110          # ... plus 110 px (dot + padding + border radius)
CALLOUT_PILL_HEIGHT = 70        # 40 px text on 12 px padding, rounded up


def _norm(word: str) -> str:
    return re.sub(r"[^a-z']", "", str(word).lower())


def _r2(value: float) -> float:
    return round(float(value), 2)


def _r3(value: float) -> float:
    return round(float(value), 3)


def _word_at(
    seg: dict, words: list[dict], line_id: str, word: str, edge: str
) -> float | None:
    """Absolute seconds of `word` inside line `line_id` (builder's wt())."""
    if line_id not in seg:
        return None
    s0, e0 = seg[line_id]
    target = _norm(word)
    for w in words:
        if s0 - 0.01 <= w["s"] <= e0 + 0.01 and _norm(w["w"]) == target:
            return float(w["s"] if edge != "e" else w["e"])
    return None


class TimelineError(RuntimeError):
    """Raised on storyboard data errors; the CLI prints the message verbatim."""


@dataclass
class Ctx:
    """Everything the resolver needs for one production."""

    seg: dict[str, tuple[float, float]]  # line id -> (start, end)
    words: list[dict]                    # flat [{"w","s","e"}] in programme order
    starts: dict[str, float]             # scene id -> start (abs)
    ends: dict[str, float]               # scene id -> end (abs)
    resolved: dict[str, float] = field(default_factory=dict)  # prop path -> value
    errors: list[str] = field(default_factory=list)


def _line_words(ctx: Ctx, line_id: str) -> list[str]:
    """Normalized words spoken in `line_id`, for missing-word error messages."""
    if line_id not in ctx.seg:
        return []
    s0, e0 = ctx.seg[line_id]
    return [_norm(w["w"]) for w in ctx.words if s0 - 0.01 <= w["s"] <= e0 + 0.01]


def _resolve_one(value: dict, scene_id: str, ctx: Ctx, base: float) -> float | None:
    """Resolve one anchor dict to seconds relative to `base` (None = failed).

    `base` is the anchor's own scene start in the scene-local pass; pass
    `base=None` for the absolute music_plan pass (scene edges resolve absolute).
    """
    offset = float(value.get("offset") or 0.0)
    edge = str(value.get("edge") or "s")

    # 1. word beat: absolute time of the word, minus the scene start
    if "word" in value:
        line_id = value["line"]
        t = _word_at(ctx.seg, ctx.words, line_id, value["word"], edge)
        if t is None:
            got = _line_words(ctx, line_id)
            near = difflib.get_close_matches(_norm(value["word"]), got, n=3)
            shown = got[:12]
            ctx.errors.append(
                f"{scene_id}: word {value['word']!r} not found in line {line_id} "
                f"(spoken: {shown}{'...' if len(got) > 12 else ''}; "
                f"nearest: {near or 'none'})"
            )
            return None
        if base is None:
            return t + offset
        return t + offset - base

    # 2. line edge: start/end of a script line
    if "line" in value:
        line_id = value["line"]
        if line_id not in ctx.seg:
            ctx.errors.append(f"{scene_id}: unknown line {line_id!r} in anchor")
            return None
        s0, e0 = ctx.seg[line_id]
        t = s0 if edge in ("start", "s") else e0
        if base is None:
            return t + offset
        return t + offset - base

    # 3. scene edge
    if "scene" in value:
        sid = value["scene"]
        if sid not in ctx.starts:
            ctx.errors.append(f"{scene_id}: unknown scene {sid!r} in anchor")
            return None
        if "frac" in value:
            t = ctx.starts[sid] + (ctx.ends[sid] - ctx.starts[sid]) * float(value["frac"])
        else:
            t = ctx.starts[sid] if edge in ("start", "s") else ctx.ends[sid]
        if base is None:
            return t + offset
        return t - base + offset

    # 4. derived: another anchor's resolved value (already scene-local)
    if "from" in value:
        path = value["from"]
        if path not in ctx.resolved:
            ctx.errors.append(
                f"{scene_id}: derived anchor references {path!r} before it resolves "
                "(anchors resolve in document order within a scene)"
            )
            return None
        return ctx.resolved[path] + offset

    # 5. own-scene edge (no scene/line/word/from given)
    if base is None:
        raise TimelineError(f"absolute anchor needs a scene or line reference: {value}")
    if edge in ("end", "e"):
        return ctx.ends[scene_id] - base + offset
    return offset  # scene start


def _set_path(props: dict, path: str, value: Any) -> None:
    """Set a dotted path; numeric segments index existing lists.

    Lists must already exist with the right shape (the storyboard carries the
    skeleton); anchors fill values only. A missing list is an error rather
    than a silently mis-shaped prop.
    """
    keys = path.split(".")
    node: Any = props
    for key in keys[:-1]:
        if isinstance(node, list):
            index = int(key)
            if index >= len(node):
                raise TimelineError(f"anchor path {path!r}: index {index} out of range")
            node = node[index]
            continue
        if key.isdigit():
            raise TimelineError(
                f"anchor path {path!r}: {key!r} indexes a list that is missing "
                "from props (carry the skeleton in props; anchors fill values only)"
            )
        if key not in node:
            node[key] = {}
        node = node[key]
    if isinstance(node, list):
        index = int(keys[-1])
        if index >= len(node):
            raise TimelineError(f"anchor path {path!r}: index {index} out of range")
        node[index] = value
    elif keys[-1].isdigit():
        raise TimelineError(
            f"anchor path {path!r}: {keys[-1]!r} indexes a list that is missing from props"
        )
    else:
        node[keys[-1]] = value


def _apply_clamp(t: float, value: dict) -> float:
    if "clamp_min" in value:
        t = max(float(value["clamp_min"]), t)
    if "clamp_max" in value:
        t = min(float(value["clamp_max"]), t)
    return t


def _resolve_scene_anchors(scene: dict, scene_id: str, ctx: Ctx) -> dict:
    """Merge resolved anchors into the scene's props (a copy)."""
    props = copy.deepcopy(scene.get("props") or {})
    anchors = scene.get("anchors") or {}
    base = ctx.starts[scene_id]

    for path, spec in anchors.items():
        if spec is None or not isinstance(spec, dict):
            raise TimelineError(f"{scene_id}: anchor {path!r} must be an object")
        unknown = set(spec) - ANCHOR_KEYS
        if unknown:
            raise TimelineError(
                f"{scene_id}: anchor {path!r} has unknown keys {sorted(unknown)} "
                f"(known: {sorted(ANCHOR_KEYS)})"
            )
        t = _resolve_one(spec, scene_id, ctx, base)
        if t is None:
            continue  # error already recorded
        t = _apply_clamp(t, spec)
        resolved_value = _r2(t)
        if not spec.get("hidden"):
            _set_path(props, path, resolved_value)
        ctx.resolved[path] = resolved_value
    return props


def _resolve_sfx(scene: dict, scene_id: str, ctx: Ctx, duration: float) -> list[dict]:
    """Scene sfx list -> absolute cue list (sorted later, clipped to duration)."""
    cues: list[dict] = []
    for spec in scene.get("sfx") or []:
        src = str(spec.get("src") or "")
        if not src:
            raise TimelineError(f"{scene_id}: sfx entry without src: {spec}")
        src = src if src.endswith(".wav") else f"sfx/{src}.wav"
        volume = spec.get("volume", 0.7)
        at_spec = spec.get("at", 0.0)

        if isinstance(at_spec, dict):
            t = _resolve_one(at_spec, scene_id, ctx, ctx.starts[scene_id])
            if t is None:
                raise TimelineError(f"{scene_id}: sfx {src!r} anchor failed: {ctx.errors[-1]}")
            t = _apply_clamp(t, at_spec) + ctx.starts[scene_id]
        else:
            t = float(at_spec) + ctx.starts[scene_id]

        count, every = 1, 0.0
        if spec.get("repeat"):
            count = int(spec["repeat"].get("count", 1))
            every = float(spec["repeat"].get("every", 0.0))
        for i in range(count):
            ti = t + i * every
            if 0 <= ti < duration:
                cues.append({"src": src, "at": _r3(ti), "volume": volume})
    return cues


def _resolve_music_plan(plan: dict, ctx: Ctx) -> tuple[dict, dict]:
    """Resolve music_plan anchors to absolute seconds.

    Returns `(resolved_plan, music)` where `music` is the timeline's playback
    block. Defaults: stem at music/stem.wav, full volume.
    """
    resolved = copy.deepcopy(plan)

    def abs_anchor(value: Any, label: str) -> Any:
        if isinstance(value, dict):
            t = _resolve_one(value, "S00", ctx, None)
            if t is None:
                raise TimelineError(f"music_plan {label}: {ctx.errors[-1]}")
            return _r2(_apply_clamp(t, value))
        return _r2(float(value))

    for section in resolved.get("sections") or []:
        label = f"section {section.get('id')}"
        section["from"] = abs_anchor(section.get("from"), f"{label} from")
        section["to"] = abs_anchor(section.get("to"), f"{label} to")
    for accent in resolved.get("accents") or []:
        accent["at"] = abs_anchor(accent.get("at"), "accent at")

    music = {
        "src": resolved.get("audio_src") or "music/stem.wav",
        "volume": 1.0,
        "open": 1.0,
        "duck": [],
    }
    return resolved, music


def _captions_with_emph(
    timing: dict,
    seg: dict,
    emph_by_line: dict[str, list[str]],
    fmt: formats.Format,
) -> list[dict]:
    """Caption lines from measured words, with ≤ 1 emph word per script line."""
    from .captions import caption_lines

    ids = list(seg)
    words = timing["words"]
    wanted = {
        lid: {_norm(x) for x in (emphs or [])} for lid, emphs in emph_by_line.items()
    }
    cw = []
    for w in words:
        lid = next((i for i in ids if seg[i][0] - 0.01 <= w["s"] <= seg[i][1] + 0.01), None)
        d = dict(w)
        if lid and _norm(w["w"]) in wanted.get(lid, set()):
            d["emph"] = True
        cw.append(d)
    caps = caption_lines(
        cw,
        max_chars=fmt.caption_max_chars,
        max_words=fmt.caption_max_words,
        segment_bounds=[seg[i] for i in ids],
    )
    # caption_lines rebuilds its words, so the accent flags are re-set afterwards
    for c in caps:
        for w in c["words"]:
            lid = next((i for i in ids if seg[i][0] - 0.01 <= w["s"] <= seg[i][1] + 0.01), None)
            if lid and _norm(w["w"]) in wanted.get(lid, set()):
                w["emph"] = True
    return caps


def _callout_pill_width(text: str) -> float:
    """Estimated pill width in px (26 px per character + 110 px of chrome)."""
    return len(text) * CALLOUT_CHAR_PX + CALLOUT_PILL_PAD


def _resolve_callouts(
    storyboard: dict, ctx: Ctx, fmt: formats.Format, slug: str
) -> list[dict]:
    """Resolve + validate the top-level `callouts` list (absolute seconds)."""
    specs = storyboard.get("callouts") or []
    out: list[dict] = []
    for index, spec in enumerate(specs):
        label = f"callout {index + 1}"
        if not isinstance(spec, dict):
            raise TimelineError(f"{slug}: {label} must be an object")
        unknown = set(spec) - CALLOUT_KEYS
        if unknown:
            raise TimelineError(
                f"{slug}: {label} has unknown keys {sorted(unknown)} "
                f"(known: {sorted(CALLOUT_KEYS)})"
            )
        text = spec.get("text")
        if not isinstance(text, str) or not text.strip():
            raise TimelineError(f"{slug}: {label} needs a non-empty text")
        if len(text) > CALLOUT_TEXT_MAX:
            raise TimelineError(
                f"{slug}: {label} text {text!r} is {len(text)} characters "
                f"(max {CALLOUT_TEXT_MAX})"
            )
        try:
            dur = float(spec["dur"])
        except (KeyError, TypeError, ValueError):
            raise TimelineError(f"{slug}: {label} needs a numeric dur (seconds)")
        if not CALLOUT_DUR_MIN <= dur <= CALLOUT_DUR_MAX:
            raise TimelineError(
                f"{slug}: {label} dur {dur} s is outside "
                f"{CALLOUT_DUR_MIN}-{CALLOUT_DUR_MAX} s"
            )
        anchor = spec.get("at")
        if not isinstance(anchor, dict):
            raise TimelineError(f"{slug}: {label} needs an `at` anchor object")
        try:
            t = _resolve_one(anchor, label, ctx, None)
        except TimelineError as exc:
            raise TimelineError(f"{slug}: {label}: {exc}")
        if t is None:
            raise TimelineError(f"{slug}: {label} anchor failed: {ctx.errors[-1]}")
        start = _r3(_apply_clamp(t, anchor))
        end = _r3(start + dur)

        anim = spec.get("anim", "slide")
        if anim not in CALLOUT_ANIMS:
            raise TimelineError(
                f"{slug}: {label} anim {anim!r} is not one of {sorted(CALLOUT_ANIMS)}"
            )

        x, y = spec.get("x"), spec.get("y")
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            raise TimelineError(f"{slug}: {label} needs numeric x and y (frame px)")
        half_w = _callout_pill_width(text) / 2
        half_h = CALLOUT_PILL_HEIGHT / 2
        if (
            x - half_w < CALLOUT_MARGIN
            or x + half_w > fmt.width - CALLOUT_MARGIN
            or y - half_h < CALLOUT_MARGIN
            or y + half_h > fmt.height - CALLOUT_MARGIN
        ):
            raise TimelineError(
                f"{slug}: {label} pill at ({x}, {y}) leaves the "
                f"{CALLOUT_MARGIN} px margin "
                f"(estimated {_callout_pill_width(text):.0f}x{CALLOUT_PILL_HEIGHT} px "
                f"on a {fmt.width}x{fmt.height} frame)"
            )

        home = next(
            (sid for sid in ctx.starts if ctx.starts[sid] - 0.001 <= start < ctx.ends[sid]),
            None,
        )
        if home is None:
            raise TimelineError(f"{slug}: {label} starts at {start} s, outside every scene")
        if end > ctx.ends[home] + 0.001:
            raise TimelineError(
                f"{slug}: {label} ends at {end} s, after its scene {home} "
                f"ends ({ctx.ends[home]} s)"
            )

        out.append({"start": start, "end": end, "text": text, "x": x, "y": y, "anim": anim})

    out.sort(key=lambda c: c["start"])
    for left, right in zip(out, out[1:]):
        pair = f"{left['text']!r} ({left['end']} s) -> {right['text']!r} ({right['start']} s)"
        if right["start"] < left["end"] - 0.001:
            raise TimelineError(f"{slug}: callouts overlap on screen: {pair}")
        if right["start"] - left["end"] < CALLOUT_GAP_MIN - 0.001:
            raise TimelineError(
                f"{slug}: callouts need {CALLOUT_GAP_MIN} s between them: {pair}"
            )
    return out


def validate_emph(script: dict) -> list[str]:
    """Script-level emph validation: ≤ 1 per line, every word in its line."""
    errors = []
    for line in script.get("lines") or []:
        emph = line.get("emph") or []
        if len(emph) > 1:
            errors.append(
                f"{line.get('id')}: at most 1 emph word per line, got {len(emph)}: {emph}"
            )
        spoken = [_norm(t) for t in str(line.get("text", "")).split()]
        for word in emph:
            if _norm(word) not in spoken:
                near = difflib.get_close_matches(_norm(word), spoken, n=3)
                errors.append(
                    f"{line.get('id')}: emph word {word!r} not in line text "
                    f"(nearest: {near or 'none'})"
                )
    return errors


def _collect_errors(ctx: Ctx, slug: str) -> None:
    if ctx.errors:
        raise TimelineError(
            f"{slug}: anchor resolution failed for {len(ctx.errors)} anchor(s):\n  - "
            + "\n  - ".join(ctx.errors)
        )


def build_timeline(
    slug: str,
    script: dict,
    storyboard: dict,
    timing: dict,
) -> dict:
    """Build the 07_timeline.json dict from v2 storyboard data.

    Fails loudly (TimelineError) on: schema violations, unknown anchors, words
    missing from their lines, scenes < 1.0 s, invalid output.
    """
    _validate_storyboard(storyboard, slug)
    fmt = formats.for_storyboard(storyboard)
    for error in validate_emph(script):
        raise TimelineError(f"{slug}: {error}")

    seg = {k: (float(v[0]), float(v[1])) for k, v in timing["segment_times"].items()}
    words = timing["words"]
    script_ids = [line["id"] for line in script["lines"]]

    scenes_in = storyboard["scenes"]
    order = [s["id"] for s in scenes_in]

    # --- scene starts/ends from measured line times (contiguous) -----------
    starts: dict[str, float] = {}
    ends: dict[str, float] = {}
    for index, scene in enumerate(scenes_in):
        first = (scene.get("line_ids") or [None])[0]
        if first is None:
            if index == 0:
                starts[scene["id"]] = 0.0
                continue
            raise TimelineError(f"{slug}: scene {scene['id']} has no line_ids")
        if first not in seg:
            raise TimelineError(
                f"{slug}: scene {scene['id']} starts at line {first}, "
                "which has no measured timing"
            )
        starts[scene["id"]] = 0.0 if index == 0 else _r3(seg[first][0])
    for index, scene in enumerate(scenes_in):
        ends[scene["id"]] = starts[order[index + 1]] if index + 1 < len(order) else float("nan")

    ctx = Ctx(seg=seg, words=words, starts=starts, ends=ends)

    # --- last-scene `end` anchor drives total duration ---------------------
    # Resolved in TWO passes (matching the builder): first scene-local to
    # publish offAt into props, then `hold` after that value sets the total.
    last = scenes_in[-1]
    last_id = last["id"]
    end_spec = last.get("end") or {}
    anchor_spec = end_spec.get("anchor") or {}
    hold = float(end_spec.get("hold", 0.0))
    # The end anchor may derive from the last scene's own anchors (`offAt`
    # from `headlineAt`), so the last scene's props resolve first.
    pre_resolved: dict[str, dict] = {}
    if anchor_spec:
        pre_resolved[last_id] = _resolve_scene_anchors(last, last_id, ctx)
    if not anchor_spec:
        end_total = _r3(seg[script_ids[-1]][1])
    else:
        t = _resolve_one(anchor_spec, last_id, ctx, starts[last_id])
        if t is None:
            raise TimelineError(f"{slug}: end anchor failed: {ctx.errors[-1]}")
        t = _apply_clamp(t, anchor_spec)
        # publish the anchor's own prop (e.g. `end.anchor.from: headlineAt` is
        # derived; the headline beat itself comes from scene.anchors)
        end_total = _r3(starts[last_id] + t + hold)
    ends[last_id] = end_total
    _collect_errors(ctx, slug)

    # --- scenes: anchors -> props, sfx, caption zone, qa -------------------
    out_scenes: list[dict] = []
    cues: list[dict] = []
    for scene in scenes_in:
        sid = scene["id"]
        props = pre_resolved[sid] if sid in pre_resolved else _resolve_scene_anchors(scene, sid, ctx)
        cues.extend(_resolve_sfx(scene, sid, ctx, end_total))
        duration = ends[sid] - starts[sid]
        if duration < 1.0:
            raise TimelineError(f"{slug}: scene {sid} is {duration:.2f} s (< 1.0 s)")
        rect = (scene.get("qa") or {}).get("subject_rect")
        hold_reason = (scene.get("qa") or {}).get("hold_reason")
        qa_block: dict = {"subject_rect": rect}
        if hold_reason is not None:
            qa_block["hold_reason"] = hold_reason
        out_scenes.append(
            {
                "id": sid,
                "template": scene["template"],
                "start": _r3(starts[sid]),
                "end": _r3(ends[sid]),
                "props": props,
                "caption": scene.get("caption", "low"),
                "qa": qa_block,
            }
        )
    _collect_errors(ctx, slug)  # anchor errors found while resolving scene props

    # --- captions ----------------------------------------------------------
    emph_by_line = {line["id"]: line.get("emph") or [] for line in script.get("lines") or []}
    caps = _captions_with_emph(timing, seg, emph_by_line, fmt)    # A held last frame outlasts the spoken line: the picture stays up before the
    # click-off, so the caption has to stay up with it instead of leaving an
    # uncaptioned tail (S22: "All red." spoken in 0.5 s, held for 1.2 s). The hold
    # ends where the black tail starts, so no caption is ever printed on black.
    if caps and end_spec.get("captionHold"):
        caps[-1]["end"] = max(caps[-1]["end"], _r3(end_total - hold))

    # --- landscape caption look + callout pills (only when the storyboard asks)
    style = storyboard.get("captionStyle")
    if style is not None and style not in CALLOUT_STYLES:
        raise TimelineError(
            f"{slug}: captionStyle {style!r} is not one of {sorted(CALLOUT_STYLES)}"
        )
    callouts = _resolve_callouts(storyboard, ctx, fmt, slug)

    # --- bed duck spans (block spans, end -0.1) ----------------------------
    bed_spec = storyboard.get("bed") or {}
    duck = [[_r3(b["start"]), _r3(b["end"] - 0.1)] for b in timing.get("blocks") or []]
    bed = {
        "src": bed_spec.get("src", "sfx/ambience.mp3"),
        "volume": bed_spec.get("volume", 0.08),
        "open": bed_spec.get("open", 0.14),
        "duck": duck,
    }

    # --- music -------------------------------------------------------------
    plan_in = storyboard.get("music_plan")
    timeline = {
        "version": 1,
        "fps": 30,
        "width": fmt.width,
        "height": fmt.height,
        "durationSeconds": end_total,
        "audio": {"src": storyboard.get("audio_src") or f"{slug}/voice.wav"},
        "scenes": out_scenes,
        "captions": caps,
        "sfx": sorted(cues, key=lambda c: c["at"]),
        "bed": bed,
    }
    if storyboard.get("palette"):  # topic palette (render/src/kit/palettes); render defaults to deep-sea
        timeline["palette"] = storyboard["palette"]
    if style is not None:  # landscape caption look; absent keeps the render's default
        timeline["captionStyle"] = style
    if callouts:  # absolute-time pill labels, drawn instead of captions when style is "none"
        timeline["callouts"] = callouts
    if plan_in:
        music_plan, music = _resolve_music_plan(plan_in, ctx)
        timeline["music"] = music
        timeline["music_plan"] = music_plan
    validate_timeline(timeline, slug)
    return timeline


def _validate_storyboard(storyboard: dict, slug: str) -> None:
    """Schema + structural validation of the v2 storyboard (fails loudly)."""
    schema_path = paths.ROOT / "harness" / "schemas" / "storyboard.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(storyboard, schema)

    scenes = storyboard.get("scenes") or []
    if not scenes:
        raise TimelineError(f"{slug}: storyboard has no scenes")

    seen_lines: list[str] = []
    for scene in scenes:
        sid = scene.get("id", "?")
        line_ids = scene.get("line_ids") or []
        if not line_ids:
            raise TimelineError(f"{slug}: scene {sid} has no line_ids")
        for lid in line_ids:
            if lid in seen_lines:
                raise TimelineError(f"{slug}: line {lid} appears in two scenes")
            seen_lines.append(lid)

    # v2 marker: at least one scene must use v2-only keys
    v2_keys = {"anchors", "props", "sfx", "end", "caption", "qa"}
    if not any(v2_keys & set(scene) for scene in scenes):
        raise TimelineError(
            f"{slug}: storyboard does not look like a v2 storyboard "
            "(no scene carries anchors/props/sfx/end/caption/qa)"
        )


def validate_timeline(timeline: dict, slug: str) -> None:
    """Schema + acceptance checks on the built timeline (fails loudly)."""
    schema_path = paths.ROOT / "harness" / "schemas" / "timeline.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(timeline, schema)

    scenes = timeline["scenes"]
    for left, right in zip(scenes, scenes[1:]):
        if abs(left["end"] - right["start"]) > 0.001:
            raise TimelineError(
                f"{slug}: scenes not contiguous: {left['id']} ends {left['end']}, "
                f"{right['id']} starts {right['start']}"
            )
    last = scenes[-1]
    if abs(last["end"] - timeline["durationSeconds"]) > 0.001:
        raise TimelineError(
            f"{slug}: durationSeconds {timeline['durationSeconds']} != last scene end {last['end']}"
        )

    gaps = [c["at"] for c in timeline["sfx"]]
    if gaps:
        bounds = [0.0] + gaps + [timeline["durationSeconds"]]
        max_gap = max(b - a for a, b in zip(bounds, bounds[1:]))
        if max_gap >= 5.0:
            print(
                f"warning: max sfx cue gap {max_gap:.2f} s >= 5 s",
                file=sys.stderr,
            )


def build_timeline_from_paths(
    slug: str,
    script_path: Path,
    storyboard_path: Path,
    timing_path: Path,
    out_path: Path | None,
) -> dict:
    """Load inputs, build the timeline, optionally write it, return it."""
    script = json.loads(script_path.read_text(encoding="utf-8"))
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    timing = json.loads(timing_path.read_text(encoding="utf-8"))

    timeline = build_timeline(slug, script, storyboard, timing)

    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(timeline, indent=1) + "\n", encoding="utf-8")
    return timeline


def report_timeline(timeline: dict) -> str:
    """Human summary: duration, scene count, cue count, max cue gap."""
    cues = [c["at"] for c in timeline["sfx"]]
    bounds = [0.0] + sorted(cues) + [timeline["durationSeconds"]]
    max_gap = max(b - a for a, b in zip(bounds, bounds[1:])) if len(bounds) > 1 else 0.0
    lines = [
        f"duration {timeline['durationSeconds']} | scenes {len(timeline['scenes'])} "
        f"| captions {len(timeline['captions'])} | sfx {len(timeline['sfx'])} "
        f"| max cue gap {max_gap:.2f} s"
    ]
    for scene in timeline["scenes"]:
        lines.append(
            f"  {scene['id']} {scene['start']:.2f}-{scene['end']:.2f} "
            f"({scene['end'] - scene['start']:.2f} s) {scene['template']}"
        )
    return "\n".join(lines)
