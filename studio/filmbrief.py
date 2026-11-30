"""`studio film-brief`: the Tier-0 hand-off bundle for a long-form film builder.

One Opus film-builder run per long-form video gets `productions/<slug>/film/brief/`:
the measured narration, word/line/chapter timings, script, packaging, music pick,
the approved style record and a one-page BRIEF.md. No model calls here.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

APPROVALS_REL = Path("harness/style/APPROVALS.md")
NARRATION_NAMES = ("voice_final.wav", "voice.wav")
AUDIO_LINE_TOLERANCE = 0.001


class BriefError(Exception):
    """A refusal or a missing input; the CLI prints it and exits 1."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_approvals(path: Path) -> dict[str, str]:
    """style slug -> approved STYLE.md sha256 prefix, from the markdown table."""
    if not path.is_file():
        raise BriefError(f"no approvals file: {path}")
    approved: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line.startswith("|") or set(line) <= {"|", "-", " "}:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 4 or cells[0] in {"style", ""}:
            continue
        name = cells[0].split("(")[0].strip()
        digest = cells[3].split()[-1] if cells[3].split() else ""
        if name and re.fullmatch(r"[0-9a-f]{8,64}", digest):
            approved[name] = digest
    return approved


def _style_record(root: Path, style_slug: str, approvals_path: Path | None) -> dict:
    style_dir = root / "harness" / "style" / style_slug
    style_md = style_dir / "STYLE.md"
    if not style_md.is_file():
        raise BriefError(f"no style file: {style_md}")

    approvals = parse_approvals(approvals_path or root / APPROVALS_REL)
    approved_sha = approvals.get(style_slug)
    now = sha256_file(style_md)
    if approved_sha is None:
        raise BriefError(
            f"style {style_slug!r} is not approved: not listed in "
            f"{(approvals_path or root / APPROVALS_REL)}"
        )
    if not now.startswith(approved_sha) and not approved_sha.startswith(now):
        raise BriefError(
            f"style {style_slug!r} changed since approval: "
            f"STYLE.md sha256 approved {approved_sha}, now {now[:12]} "
            f"({style_md}) — re-approve with the user before filming"
        )

    meta = {}
    meta_path = style_dir / "style.json"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    brand = str(meta.get("brand") or "lever-theory")
    return {
        "slug": style_slug,
        "style_dir": str(style_dir.relative_to(root)),
        "brand_dir": str((root / "harness" / "style" / brand).relative_to(root)),
        "approved": True,
        "style_sha_now": now[:12],
        "style_sha_approved": approved_sha,
        "brand": brand,
        "line": meta.get("line"),
        "size": meta.get("size"),
    }


def _line_chapter_map(script: dict, line_ids: list[str]) -> dict[str, str]:
    """line id -> chapter letter, from structure.chapters[].lines."""
    chapters = (script.get("structure") or {}).get("chapters") or []
    mapping: dict[str, str] = {}
    for chapter in chapters:
        label = str(chapter.get("chapter") or chapter.get("title") or "")
        for line_id in str(chapter.get("lines") or "").replace(";", ",").split(","):
            line_id = line_id.strip()
            if line_id and label:
                mapping[line_id] = label
    return {line_id: mapping.get(line_id, "?") for line_id in line_ids}


def _line_spans(script: dict, timing: dict) -> list[dict]:
    segments = timing.get("segment_times") or {}
    missing = [line["id"] for line in script["lines"] if line["id"] not in segments]
    if missing:
        raise BriefError(
            f"timing.json has no segment for {', '.join(missing)} — the script changed "
            "after the voice run; re-run `studio voice <slug>`"
        )
    spans = []
    for line in script["lines"]:
        start, end = (float(value) for value in segments[line["id"]][:2])
        spans.append({"id": line["id"], "line": line, "start": start, "end": end})
    return spans


def _assign_words(words: list[dict], spans: list[dict]) -> list[dict]:
    """Give every measured word its line, by greatest line start at or before it."""
    ordered = sorted(spans, key=lambda span: span["start"])
    rows, index = [], 0
    for word in words:
        start = float(word["s"])
        while index + 1 < len(ordered) and ordered[index + 1]["start"] <= start + AUDIO_LINE_TOLERANCE:
            index += 1
        rows.append(
            {
                "w": word["w"],
                "start": round(start, 3),
                "end": round(float(word["e"]), 3),
                "line": ordered[index]["id"],
            }
        )
    return rows


def _ensure_narration(
    audio_dir: Path, out_path: Path, blocks_timing: list[dict]
) -> tuple[str, float | None]:
    """Copy the full narration, or rebuild it from blocks at their measured times.

    Block wavs carry no silence, so the gaps between them come from timing.json's
    `blocks` (start of the next minus end of the current); without that padding the
    rebuilt file would drift against `words.json`.
    """
    for name in NARRATION_NAMES:
        source = audio_dir / name
        if source.is_file():
            shutil.copyfile(source, out_path)
            return str(source.relative_to(audio_dir.parent)), None

    block_files = sorted(audio_dir.glob("block_*.wav"))
    if not block_files:
        return "", None

    import numpy as np
    import soundfile as sf

    pieces: list[np.ndarray] = []
    samplerate: int | None = None
    for index, block in enumerate(block_files):
        data, rate = sf.read(str(block), dtype="float32")
        samplerate = samplerate or rate
        if data.ndim > 1:
            data = data.mean(axis=1)
        pieces.append(data)
        if index < len(blocks_timing) - 1 and index < len(block_files) - 1:
            gap = float(blocks_timing[index + 1]["start"]) - float(blocks_timing[index]["end"])
            if gap > 0:
                pieces.append(np.zeros(int(round(gap * samplerate)), dtype="float32"))
    if samplerate is None:
        return "", None
    combined = np.concatenate(pieces) if pieces else np.zeros(0, dtype="float32")
    sf.write(str(out_path), combined, samplerate, subtype="PCM_16")
    return "blocks", len(combined) / float(samplerate)


def _music_pick(prod_dir: Path) -> str | None:
    """The user's track from the web music picker (`music_pick.json`), if it names one."""
    path = prod_dir / "music_pick.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    file = str(data.get("file") or "").strip() if isinstance(data, dict) else ""
    return file or None


def _music_record(
    main_path: str,
    by_file: dict[str, dict],
    *,
    tracks: dict[str, str],
    sections: list[dict],
    duck: object,
) -> dict:
    """One track plus its catalogue licence/credit fields."""
    relative = main_path
    if main_path.startswith("assets/music/"):
        relative = main_path[len("assets/music/") :]
    entry = by_file.get(relative) or {}
    return {
        "track": main_path,
        "tracks": tracks,
        "title": entry.get("title"),
        "artist": entry.get("artist"),
        "licence": entry.get("licence"),
        "credit_line": entry.get("credit_line"),
        "source_url": entry.get("source_url"),
        "planned_sections": sections,
        "duck": duck,
        "catalogued": bool(entry),
        "note": None if entry else "track is not in assets/music/catalog.json: no licence/credit on record",
    }


def _music(prod_dir: Path, root: Path) -> dict:
    catalog_path = root / "assets" / "music" / "catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path.is_file() else []
    by_file = {entry.get("file", ""): entry for entry in catalog}

    # The user's pick in the app wins over the storyboard's planned track.
    pick = _music_pick(prod_dir)
    if pick is not None:
        return _music_record(pick, by_file, tracks={"main": pick}, sections=[], duck=None)

    storyboard_path = prod_dir / "05_storyboard.json"
    plan = None
    if storyboard_path.is_file():
        plan = json.loads(storyboard_path.read_text(encoding="utf-8")).get("music_plan")

    if not plan or not (plan.get("tracks") or {}):
        return {
            "track": None,
            "note": "no music_plan with tracks in 05_storyboard.json; the film builder "
            "must not invent a track — run the stage-7 music pick first",
        }

    tracks = plan["tracks"]
    main_path = tracks.get("main") or next(iter(tracks.values()))
    return _music_record(
        main_path,
        by_file,
        tracks=tracks,
        sections=plan.get("sections") or [],
        duck=plan.get("duck"),
    )


def _timecode(seconds: float) -> str:
    minutes, rest = divmod(max(seconds, 0.0), 60.0)
    return f"{int(minutes)}:{rest:04.1f}"


def _emphasise(text: str, emph: list[str]) -> str:
    if not emph:
        return text
    out = text
    for word in emph:
        out = re.sub(rf"(?<![\w*]){re.escape(word)}(?![\w*])", f"**{word}**", out, count=1)
    return out


def _script_markdown(script: dict, spans: list[dict], chapters: list[dict], duration: float) -> str:
    title = script.get("title") or "Untitled"
    by_chapter: dict[str, list[dict]] = {}
    for span in spans:
        by_chapter.setdefault(span["line"].get("_chapter", "?"), []).append(span)

    lines = [
        f"# {title}",
        "",
        f"Long-form film script · {len(spans)} lines · "
        f"{_timecode(duration)} · {len(chapters)} chapters",
        "",
    ]
    for chapter in chapters:
        lines.append(
            f"## {chapter['chapter']} · {chapter['title']}  "
            f"({_timecode(chapter['start'])} – {_timecode(chapter['end'])})"
        )
        if chapter.get("rehook"):
            lines.append(f"*re-hook on `{chapter['rehook']}`*")
        lines.append("")
        for span in by_chapter.get(chapter["chapter"], []):
            line = span["line"]
            text = _emphasise(str(line.get("text", "")), list(line.get("emph") or []))
            lines.append(f"`{_timecode(span['start'])}` **{line['id']}** {text}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_brief(
    slug: str,
    style_slug: str,
    out_dir: Path | None = None,
    root: Path | None = None,
    approvals_path: Path | None = None,
) -> dict:
    """Write the brief bundle; returns a small report for the CLI."""
    from . import paths

    root = Path(root) if root is not None else paths.ROOT
    prod_dir = root / "productions" / slug
    script_path = prod_dir / "03_script.json"
    timing_path = prod_dir / "06_audio" / "timing.json"
    audio_dir = prod_dir / "06_audio"
    for path, label in ((script_path, "script"), (timing_path, "voice timing")):
        if not path.is_file():
            raise BriefError(f"no {label} found: {path}")
    if not audio_dir.is_dir():
        raise BriefError(f"no narration directory: {audio_dir}")

    style = _style_record(root, style_slug, approvals_path)
    script = json.loads(script_path.read_text(encoding="utf-8"))
    timing = json.loads(timing_path.read_text(encoding="utf-8"))
    if not script.get("lines"):
        raise BriefError(f"script has no lines: {script_path}")

    spans = _line_spans(script, timing)
    chapter_map = _line_chapter_map(script, [span["id"] for span in spans])
    for span in spans:
        span["line"] = {**span["line"], "_chapter": chapter_map[span["id"]]}

    directory = Path(out_dir) if out_dir is not None else prod_dir / "film" / "brief"
    directory.mkdir(parents=True, exist_ok=True)

    narration_source, rebuilt_duration = _ensure_narration(
        audio_dir, directory / "narration.wav", timing.get("blocks") or []
    )
    if not narration_source:
        raise BriefError(
            f"no narration found in {audio_dir}: expected voice_final.wav, voice.wav "
            "or block_*.wav — run `studio voice <slug>`"
        )

    words = _assign_words(timing.get("words") or [], spans)
    for word in words:
        word["chapter"] = chapter_map.get(word["line"], "?")
    (directory / "words.json").write_text(json.dumps(words, indent=1) + "\n", encoding="utf-8")

    lines_out = [
        {
            "id": span["id"],
            "text": span["line"].get("text", ""),
            "start": round(span["start"], 3),
            "end": round(span["end"], 3),
            "chapter": span["line"]["_chapter"],
            "emph": list(span["line"].get("emph") or []),
        }
        for span in spans
    ]
    (directory / "lines.json").write_text(json.dumps(lines_out, indent=1) + "\n", encoding="utf-8")

    loops = (script.get("structure") or {}).get("loops") or []
    chapters = []
    for raw in (script.get("structure") or {}).get("chapters") or []:
        label = str(raw.get("chapter") or raw.get("title") or "?")
        members = [span for span in spans if span["line"]["_chapter"] == label]
        if not members:
            continue
        chapters.append(
            {
                "chapter": label,
                "title": raw.get("title") or label,
                "point": raw.get("point"),
                "turn": raw.get("turn"),
                "start": round(min(span["start"] for span in members), 3),
                "end": round(max(span["end"] for span in members), 3),
                "rehook": raw.get("rehook"),
                "loops_planted": [
                    {"id": loop.get("id"), "question": loop.get("question")}
                    for loop in loops
                    if chapter_map.get(str(loop.get("planted"))) == label
                ],
                "loops_paid": [
                    {"id": loop.get("id"), "question": loop.get("question")}
                    for loop in loops
                    if chapter_map.get(str(loop.get("paid"))) == label
                ],
            }
        )
    if not chapters:
        chapters = [
            {
                "chapter": "A",
                "title": script.get("title") or slug,
                "start": round(min(span["start"] for span in spans), 3),
                "end": round(max(span["end"] for span in spans), 3),
                "rehook": None,
                "loops_planted": [],
                "loops_paid": [],
            }
        ]
    (directory / "chapters.json").write_text(json.dumps(chapters, indent=1) + "\n", encoding="utf-8")

    duration = float(timing.get("duration") or rebuilt_duration or 0.0)
    packaging = script.get("packaging") or {}
    packaging_out = {
        "title": packaging.get("title") or script.get("title"),
        "thumbnail_text": packaging.get("thumbnail_text"),
        "promise": packaging.get("promise"),
        "niche": script.get("niche"),
        "note": None
        if packaging
        else "03_script.json carries no packaging block (pre-retention script): the title "
        "above is the script title; no thumbnail words or promise were chosen — do not invent one",
    }
    (directory / "packaging.json").write_text(
        json.dumps(packaging_out, indent=1) + "\n", encoding="utf-8"
    )

    music = _music(prod_dir, root)
    (directory / "music.json").write_text(json.dumps(music, indent=1) + "\n", encoding="utf-8")

    style_path = Path(style["style_dir"])
    (directory / "style.json").write_text(json.dumps(style, indent=1) + "\n", encoding="utf-8")
    (directory / "script.md").write_text(
        _script_markdown(script, spans, chapters, duration), encoding="utf-8"
    )

    inputs = [
        ("narration.wav", "the spoken narration; this IS the voice — never regenerate TTS"),
        ("words.json", "every word with start/end, line id and chapter"),
        ("lines.json", "line id, text, start, end, chapter, emph words"),
        ("chapters.json", "chapter title, start/end, re-hook line, loops planted/paid"),
        ("script.md", "the script with measured timings"),
        ("packaging.json", "title, thumbnail text, promise, niche (null = not chosen)"),
        ("music.json", "picked track with licence/credit, or null"),
        ("style.json", "approved style record + hashes"),
    ]
    brief = [
        f"# Film brief — {slug}",
        "",
        f"**Topic:** {packaging_out['title']}",
        f"**Promise:** {packaging_out['promise'] or 'none recorded (no packaging block in the script)'}",
        f"**Thumbnail words:** {packaging_out['thumbnail_text'] or 'none recorded'}",
        f"**Duration:** {_timecode(duration)} ({duration:.2f} s), {len(lines_out)} lines, "
        f"{len(chapters)} chapters",
        f"**Narration source:** {narration_source}"
        + (" (rebuilt by concatenating blocks in order)" if narration_source == "blocks" else ""),
        "",
        "## Read before you build",
        f"- `{style['style_dir']}/STYLE.md` — the approved look (sha256 {style['style_sha_now']})",
        f"- `{style['style_dir']}/style.json`, `DEMO.md`, `frame/` — line, size, reference frame",
        f"- `{style['brand_dir']}/BRAND.md` — badge rules, logo files, Archivo",
        "",
        "## Rules",
        "1. No AI imagery and no stock footage: every frame is code-drawn or a still you author.",
        "2. One accent colour only, as STYLE.md defines it; everything else stays neutral.",
        "3. Type is Archivo only. Badge placement exactly as BRAND.md states.",
        "4. Use `narration.wav` as the voice track — do not regenerate TTS. Its word times are in "
        "`words.json`; build visuals to those times, not to estimates.",
        "5. Render 1920x1080, dialogue at −14 LUFS integrated, true peak ≤ −1 dBTP.",
        "6. Deliver `film/out/film.mp4`, `film/out/poster.jpg` and a contact sheet "
        "(`film/out/contact_sheet.jpg`).",
        "7. Do not invent facts, numbers or species that are not in the script.",
        "",
        "## Inputs",
        "| file | what it is |",
        "|---|---|",
    ]
    for name, note in inputs:
        brief.append(f"| `{name}` | {note} |")
    brief += [
        "",
        "## Music",
        (
            f"`{music['track']}` — {music.get('credit_line') or 'no credit line recorded'}"
            if music.get("track")
            else "**not chosen yet** — do not invent a track; run the music pick first."
        ),
        "",
    ]
    (directory / "BRIEF.md").write_text("\n".join(brief), encoding="utf-8")

    return {
        "out_dir": directory,
        "files": sorted(path.name for path in directory.iterdir()),
        "words": len(words),
        "chapters": len(chapters),
        "duration": duration,
        "narration_source": narration_source,
        "style": style,
        "music_track": music.get("track"),
        "packaging": packaging_out,
    }
