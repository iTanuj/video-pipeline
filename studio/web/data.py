"""Pure filesystem readers for the Studio dashboard. No FastAPI imports here.

The filesystem is the source of truth: every function below only reads files under
`root` and returns plain JSON-able values.
"""

from __future__ import annotations

import datetime as dt
import dataclasses
import hashlib
import json
import re
from pathlib import Path

import yaml

from studio import gates

STAGES: tuple[tuple[str, str], ...] = (
    ("research", "Research"),
    ("factcheck", "Fact-check"),
    ("script", "Script"),
    ("voice", "Voice"),
    ("film", "Film"),
    ("video", "Video"),
    ("qa", "Checks"),
    ("package", "Package"),
)

VIDEO_PREFERENCE: tuple[str, ...] = (
    "film/out/film.mp4",
    "renders/final_mastered.mp4",
    "renders/final.mp4",
)

MEDIA_ROOTS: tuple[str, ...] = ("productions", "harness/style", "assets", "research")

# Bounds of a slug. A slug is one directory name under productions/.
_BAD_SLUG_CHARS = ("/", "\\")

# Videos the app may never delete, with the reason shown on the page.
PROTECTED_REL = Path("config") / "protected_productions.yaml"


def _utc(mtime: float) -> str:
    return (
        dt.datetime.fromtimestamp(mtime, dt.UTC)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _read_json(path: Path) -> object | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _walk_stats(prod: Path) -> tuple[float, int]:
    """Newest file mtime and total bytes of a production folder, in one pass."""
    newest: float | None = None
    total = 0
    for path in prod.rglob("*"):
        try:
            if not path.is_file() or path.is_symlink():
                continue
            stat = path.stat()
        except OSError:
            continue
        newest = stat.st_mtime if newest is None else max(newest, stat.st_mtime)
        total += stat.st_size
    return (newest if newest is not None else prod.stat().st_mtime, total)


def _nonempty_dir(path: Path) -> bool:
    return path.is_dir() and any(path.iterdir())


def _fallback_title(prod: Path, slug: str) -> str:
    concepts = _read_json(prod / "02_concepts.json")
    if isinstance(concepts, dict):
        selected = concepts.get("selected")
        rows = concepts.get("concepts")
        if isinstance(rows, list):
            selected_id = selected.get("id") if isinstance(selected, dict) else None
            for row in rows:
                if isinstance(row, dict) and row.get("id") == selected_id and row.get("title"):
                    return str(row["title"])
            for row in rows:
                if isinstance(row, dict) and row.get("title"):
                    return str(row["title"])
    return slug


def production_title(prod: Path) -> str:
    """The title a reader knows a production by: its script's, else a concept, else the slug."""
    prod = Path(prod)
    script = _read_json(prod / "03_script.json")
    if isinstance(script, dict):
        title = script.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip()
    return _fallback_title(prod, prod.name)


def protected_productions(root: Path) -> dict[str, str]:
    """`{slug: reason}` from config/protected_productions.yaml; missing file means none."""
    try:
        raw = yaml.safe_load((Path(root) / PROTECTED_REL).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    if not isinstance(raw, dict):
        return {}
    rows = raw.get("protected")
    found: dict[str, str] = {}
    for entry in rows if isinstance(rows, list) else []:
        if not isinstance(entry, dict):
            continue
        slug = entry.get("slug")
        if not isinstance(slug, str) or not valid_slug(slug.strip()):
            continue
        reason = entry.get("reason")
        found[slug.strip()] = (
            str(reason).strip() if reason else "This video is kept on purpose."
        )
    return found


def _pick_video(prod: Path) -> str | None:
    for rel in VIDEO_PREFERENCE:
        if (prod / rel).is_file():
            return f"productions/{prod.name}/{rel}"
    renders = prod / "renders"
    if renders.is_dir():
        found = [p for p in renders.glob("*.mp4") if p.is_file()]
        if found:
            newest = max(found, key=lambda p: p.stat().st_mtime)
            return f"productions/{prod.name}/renders/{newest.name}"
    return None


def _pick_thumbnail(prod: Path) -> str | None:
    thumbs = prod / "10_package" / "thumbnails"
    if not thumbs.is_dir():
        return None
    found = sorted(p for p in thumbs.glob("thumb_*.png") if "_320" not in p.stem)
    if not found:
        # Older productions name theirs `thumbnail_16x9.png`; prefer the wide one.
        found = sorted(
            p
            for p in thumbs.glob("thumbnail*.png")
            if "_320" not in p.stem and "9x16" not in p.stem and not re.search(r"_\d{3,}x\d{3,}$", p.stem)
        )
    if not found:
        return None
    return f"productions/{prod.name}/10_package/thumbnails/{found[0].name}"


def _status(prod: Path) -> str:
    status = prod / "STATUS.md"
    if status.is_file():
        try:
            first = status.read_text(encoding="utf-8").splitlines()
        except OSError:
            first = []
        if first and "SHELVED" in first[0]:
            return "shelved"
    if (prod / "10_package" / "POST_ME.md").is_file():
        return "done"
    return "in progress"


def _stages(prod: Path) -> list[dict]:
    done = {
        "research": (prod / "01_research.md").is_file(),
        "factcheck": (prod / "01_factcheck.json").is_file(),
        "script": (prod / "03_script.json").is_file(),
        "voice": _nonempty_dir(prod / "06_audio"),
        "film": (prod / "film" / "out" / "film.mp4").is_file(),
        "video": (prod / "renders").is_dir() and any((prod / "renders").glob("*.mp4")),
        "qa": _nonempty_dir(prod / "qa"),
        "package": (prod / "10_package" / "POST_ME.md").is_file(),
    }
    return [{"key": key, "label": label, "done": done[key]} for key, label in STAGES]


def _summary(root: Path, prod: Path) -> dict:
    script = _read_json(prod / "03_script.json")
    script = script if isinstance(script, dict) else {}
    target = script.get("target_seconds")
    fmt: str | None = None
    if isinstance(target, (int, float)) and not isinstance(target, bool):
        fmt = "long" if target >= 180 else "short"
    niche = script.get("niche")
    mtime, size = _walk_stats(prod)
    protected = protected_productions(root)
    return {
        "slug": prod.name,
        "title": production_title(prod),
        "niche": niche if isinstance(niche, str) else None,
        "format": fmt,
        "status": _status(prod),
        "stages": _stages(prod),
        "video": _pick_video(prod),
        "thumbnail": _pick_thumbnail(prod),
        "updated": _utc(mtime),
        "size_bytes": size,
        # A protected video is one the app may not delete (config/protected_productions.yaml).
        "protected": prod.name in protected,
        "protected_reason": protected.get(prod.name),
        # No conductor.json = made before the app: the conductor only reports on it.
        "legacy": not (prod / "conductor.json").is_file(),
    }


def list_productions(root: Path) -> list[dict]:
    """Every production directory, newest first. `_`/`.` names are internal and skipped."""
    base = root / "productions"
    if not base.is_dir():
        return []
    rows: list[dict] = []
    for prod in base.iterdir():
        if not prod.is_dir() or prod.name.startswith(("_", ".")):
            continue
        rows.append(_summary(root, prod))
    rows.sort(key=lambda row: (row["updated"], row["slug"]), reverse=True)
    return rows


def valid_slug(slug: str) -> bool:
    """A slug is one directory name under productions/: no separators, no `_`/`.` prefix."""
    return bool(slug) and not slug.startswith((".", "_")) and not any(c in slug for c in _BAD_SLUG_CHARS)


def _detail_dir(root: Path, slug: str) -> Path:
    if not valid_slug(slug):
        raise KeyError(slug)
    prod = root / "productions" / slug
    if not prod.is_dir():
        raise KeyError(slug)
    return prod


def production_path(root: Path, slug: str) -> Path:
    """The production directory; raises KeyError for an unknown or unsafe slug."""
    return _detail_dir(root, slug)


def _script_payload(prod: Path) -> dict | None:
    data = _read_json(prod / "03_script.json")
    if not isinstance(data, dict):
        return None
    lines = data.get("lines")
    rows = [
        {"id": str(line.get("id", "")), "text": str(line.get("text", "")), "block": str(line.get("block", ""))}
        for line in lines
        if isinstance(line, dict)
    ] if isinstance(lines, list) else []
    structure = data.get("structure")
    chapters = structure.get("chapters") if isinstance(structure, dict) else None
    word_count = data.get("word_count")
    if not isinstance(word_count, int):
        word_count = sum(len(row["text"].split()) for row in rows)
    return {
        "title": data.get("title"),
        "target_seconds": data.get("target_seconds"),
        "word_count": word_count,
        "chapters": chapters if isinstance(chapters, list) else [],
        "lines": rows,
    }


def _package_payload(prod: Path) -> dict | None:
    package = prod / "10_package"
    if not package.is_dir():
        return None

    def text(name: str) -> str:
        path = package / name
        try:
            return path.read_text(encoding="utf-8") if path.is_file() else ""
        except OSError:
            return ""

    titles = _read_json(package / "title_candidates.json")
    thumbs_dir = package / "thumbnails"
    thumbs = []
    if thumbs_dir.is_dir():
        thumbs = sorted(
            f"productions/{prod.name}/10_package/thumbnails/{p.name}"
            for p in thumbs_dir.glob("*.png")
            if "_320" not in p.stem
        )
    captions = package / "captions.srt"
    return {
        "post_me": text("POST_ME.md"),
        "description": text("description.md"),
        "tags": text("tags.txt"),
        "titles": titles if isinstance(titles, list) else [],
        "thumbnails": thumbs,
        "captions": f"productions/{prod.name}/10_package/captions.srt" if captions.is_file() else None,
    }


def _videos(prod: Path) -> list[dict]:
    rows: list[dict] = []
    for folder in ("renders", "film/out"):
        base = prod / folder
        if not base.is_dir():
            continue
        for path in base.rglob("*.mp4"):
            if not path.is_file():
                continue
            stat = path.stat()
            rows.append(
                {
                    "path": path.relative_to(prod.parent.parent).as_posix(),
                    "size": stat.st_size,
                    "mtime": _utc(stat.st_mtime),
                }
            )
    rows.sort(key=lambda row: row["mtime"], reverse=True)
    return rows


def _usage(prod: Path) -> dict:
    by_tier = {"0": 0, "1": 0, "2": 0, "3": 0}
    opus_runs: list[dict] = []
    calls = 0
    path = prod / "usage.jsonl"
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            calls += 1
            tier = row.get("tier")
            key = str(tier) if tier is not None else "?"
            by_tier[key] = by_tier.get(key, 0) + 1
            if str(tier) == "3" and row.get("status") == "done":
                opus_runs.append(row)
    return {"calls": calls, "by_tier": by_tier, "opus_runs": opus_runs}


def production_detail(root: Path, slug: str) -> dict:
    """Summary fields plus gate state, script lines, package text, videos, usage and files."""
    prod = _detail_dir(root, slug)
    detail = _summary(root, prod)
    issues = [
        {**dataclasses.asdict(issue), "message": _issue_message(issue)}
        for issue in gates.check(root, slug)
    ]
    detail.update(
        {
            "gates": gates.current(root, slug),
            "gate_issues": issues,
            "script": _script_payload(prod),
            "package": _package_payload(prod),
            "videos": _videos(prod),
            "usage": _usage(prod),
            "files": sorted(p.name for p in prod.iterdir()),
        }
    )
    return detail


def _issue_message(issue: gates.GateIssue) -> str:
    if issue.kind == "changed":
        return (
            f"The approved {issue.file} was edited after it was approved. "
            "Approve it again if the new version is the one you want."
        )
    if issue.kind == "missing":
        return f"The approved file {issue.file} is gone. Approve it again once the file is back."
    return f"{issue.file} exists but has not been approved yet."


def safe_media_path(root: Path, rel: str) -> Path:
    """Resolve `rel` under root and allow it only if it is a file inside an allowed root."""
    if not rel or Path(rel).is_absolute():
        raise PermissionError(rel)
    root_resolved = root.resolve()
    target = (root_resolved / rel).resolve()
    allowed = [root_resolved / part for part in MEDIA_ROOTS]
    inside = any(target.is_relative_to(base.resolve()) for base in allowed)
    if not inside or not target.is_file():
        raise PermissionError(rel)
    return target


# --- styles, music and logs (Phase 2: the user drives the pipeline) -----------

APPROVALS_REL = Path("harness/style/APPROVALS.md")
SEEDS_REL = Path("tools") / "niche-radar" / "seeds.yaml"
SUMMARY_LIMIT = 400
HASH_PREFIX = 12

# A short sha256 in an APPROVALS cell, whatever else the cell holds (`BRAND.md abc…`).
_HASH_PREFIX = re.compile(r"\b([0-9a-f]{12})\b")
# Sentence split that keeps abbreviations together: a break only after . ! ? + space.
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
# A file or folder name as a reader would see it: `a/b`, `NAME.md`, `x.py`.
_FILE_PATH = re.compile(
    r"(?:\S*/\S*|\b[\w.-]+\.(?:md|py|json|ya?ml|tsx?|jsx?|sh|css|html?|mp4|jpe?g|png)\b)",
    re.IGNORECASE,
)
# Sentences about where things live are noise on a page for a non-technical reader.
_PLAIN_DROP = ("harness/", "brand layer")

# `API_KEY=abc`, `token=xyz`, `PASSWORD = hunter2`: the value never reaches the browser.
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b([A-Za-z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Za-z0-9_]*)(\s*=\s*).*$"
)


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _first_paragraph(path: Path, limit: int = SUMMARY_LIMIT) -> str:
    """First paragraph of a markdown file, skipping headings, tables and rules."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    block: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if block:
                break
            continue
        if not block and (line.startswith(("#", "|", "!")) or set(line) <= set("-*_ ")):
            continue
        block.append(line)
    return " ".join(block)[:limit]


def _file_sha12(path: Path) -> str | None:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:HASH_PREFIX]
    except OSError:
        return None


def approved_unchanged(style_dir: Path, recorded: str) -> bool | None:
    """Whether STYLE.md still matches the hash in APPROVALS; None when there is no STYLE.md."""
    actual = _file_sha12(Path(style_dir) / "STYLE.md")
    if actual is None:
        return None
    match = _HASH_PREFIX.search(str(recorded or ""))
    return bool(match) and match.group(1) == actual


def summary_plain(summary: str) -> str:
    """The summary without markdown ticks and without sentences about files or the brand layer."""
    text = str(summary or "").replace("`", "")
    kept: list[str] = []
    for sentence in _SENTENCE.split(text):
        clean = sentence.strip()
        if not clean:
            continue
        lowered = clean.lower()
        if any(marker in lowered for marker in _PLAIN_DROP) or _FILE_PATH.search(clean):
            continue
        kept.append(clean)
    return " ".join(kept).strip()


def read_seed_styles(root: Path, seeds: Path | None = None) -> dict[str, list[str]]:
    """`style_fit` -> the ids of the niches that ask for that style, from `seeds.yaml`."""
    path = Path(seeds) if seeds is not None else Path(root) / SEEDS_REL
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    mapping: dict[str, list[str]] = {}
    if not isinstance(raw, dict):
        return mapping
    for entry in raw.get("niches") or []:
        if not isinstance(entry, dict):
            continue
        style = entry.get("style_fit")
        niche_id = entry.get("id")
        if isinstance(style, str) and style.strip() and isinstance(niche_id, str) and niche_id.strip():
            mapping.setdefault(style.strip(), []).append(niche_id.strip())
    return mapping


def parse_style_approvals(path: Path) -> list[dict]:
    """Rows of `harness/style/APPROVALS.md`. Header, separator and blank rows are skipped."""
    rows: list[dict] = []
    if not path.is_file():
        return rows
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        if set(line) <= set("|-: "):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 4 or cells[0].lower() == "style" or not cells[0]:
            continue
        # `lever-theory (brand)` is the brand kit, not a video style.
        brand = "(brand)" in cells[0].lower()
        name = cells[0].split("(")[0].strip()
        if not name:
            continue
        rows.append(
            {
                "style": name,
                "approved_by": cells[1],
                "at": cells[2],
                "style_sha256": cells[3],
                "styleframe_sha256": cells[4] if len(cells) > 4 else "",
                "note": cells[5] if len(cells) > 5 else "",
                "brand": brand,
            }
        )
    # A re-approval appends a new row; the newest row per style wins, as in filmbrief.parse_approvals.
    latest: dict[str, dict] = {}
    for row in rows:
        latest.pop(row["style"], None)
        latest[row["style"]] = row
    return list(latest.values())


def read_styles(
    root: Path, approvals: Path | None = None, seeds: Path | None = None
) -> list[dict]:
    """Approved styles with their styleframe, demo video path, STYLE.md summary and health."""
    root = Path(root)
    table = approvals or root / APPROVALS_REL
    seed_styles = read_seed_styles(root, seeds)
    rows: list[dict] = []
    for row in parse_style_approvals(table):
        style_dir = root / "harness" / "style" / row["style"]
        frame = style_dir / "styleframe.jpg"
        demo = None
        demo_dir = style_dir / "demo"
        if demo_dir.is_dir():
            clips = sorted(path for path in demo_dir.glob("*.mp4") if path.is_file())
            if clips:
                demo = _rel(root, clips[0])
        style_md = style_dir / "STYLE.md"
        summary = _first_paragraph(style_md)
        rows.append(
            {
                **row,
                "styleframe": _rel(root, frame) if frame.is_file() else None,
                "demo": demo,
                "summary": summary,
                "summary_plain": summary_plain(summary),
                "approved_unchanged": approved_unchanged(style_dir, row["style_sha256"]),
                "niches": seed_styles.get(row["style"], []),
                "has_style": style_md.is_file(),
            }
        )
    return rows


def read_music_catalog(root: Path) -> list[dict]:
    """`assets/music/catalog.json` as the music picker needs it (paths root-relative)."""
    data = _read_json(Path(root) / "assets" / "music" / "catalog.json")
    entries = data if isinstance(data, list) else []
    rows: list[dict] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        file = str(entry.get("file") or "").strip()
        if not file:
            continue
        duration = entry.get("duration_seconds")
        rows.append(
            {
                "id": str(entry.get("id") or file),
                "title": str(entry.get("title") or file),
                "artist": str(entry.get("artist") or ""),
                "licence": str(entry.get("licence") or ""),
                "mood": str(entry.get("mood") or ""),
                "duration_seconds": duration if isinstance(duration, (int, float)) else None,
                "audio": f"assets/music/{file}",
                "credit_line": str(entry.get("credit_line") or ""),
            }
        )
    return rows


def mask_secrets(line: str) -> str:
    """Replace the value of any KEY/TOKEN/SECRET/PASSWORD assignment with `***`."""
    return _SECRET_ASSIGNMENT.sub(r"\1\2***", line)


def tail_log(path: Path, lines: int = 80) -> list[str]:
    """The last `lines` lines of a log, with secret assignments masked."""
    path = Path(path)
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    rows = text.splitlines()[-max(1, lines) :]
    return [mask_secrets(row) for row in rows]
