"""FastAPI app for the Studio dashboard. `create_app(root)` is the factory."""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import re
import shutil
import subprocess  # noqa: S404 - fixed argv built here, no shell
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel

from studio import gates, learn, package, task_sources, tasks
from studio.conductor import engine, registry, state
from studio.web import costs, data, live, radar, runner, trash
from studio.web.auth import COOKIE_NAME, Auth

NO_UI_HTML = """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>Lever Theory Studio</title>
<body style="font:16px system-ui;padding:2rem;background:#101114;color:#e8e8ea">
<h1>Lever Theory Studio</h1>
<p>The dashboard has not been built yet. Run:</p>
<pre style="background:#1a1b1f;padding:1rem">cd ui &amp;&amp; npm install &amp;&amp; npm run build</pre>
</body></html>"""

# A note is anchored to a script line (L14), a chapter/cue (C3), a video second
# (t=83.2) or nothing in particular (general).
ANCHOR_PATTERN = re.compile(r"^(L\d{2,3}|C\d{1,2}|t=\d+(\.\d+)?|general)$")
TOPIC_MIN = 5
TOPIC_MAX = 150
NOTE_MAX = 2000
CHANNEL_STATS_PID = Path(".work") / "channel-stats.pid"
CHANNEL_STATS_TOOL = Path("tools") / "channel-stats" / "yt_api.py"
ANALYTICS_TOOL = Path("tools") / "channel-stats" / "yt_analytics.py"
ANALYTICS_PID = Path(".work") / "channel-analytics.pid"
CONNECT_PID = Path(".work") / "yt-auth.pid"
_CHANNEL_TOOLS: dict[str, Any] = {}
_ANALYTICS_TOOLS: dict[str, Any] = {}
SHORTS_NOT_AUTOMATED = (
    "Shorts are not automated in the studio yet. Until they are, make Shorts with "
    "the Shorts pipeline (render/)."
)


class LoginBody(BaseModel):
    passcode: str = ""


class ApproveBody(BaseModel):
    file: str | None = None
    note: str | None = None


class RunBody(BaseModel):
    confirm_opus: bool = False
    reason: str | None = None
    until: str | None = None


class MakeBody(BaseModel):
    topic: str = ""
    style: str = ""
    subject: str = ""
    format: str = "long"
    from_short: str = ""
    override: str = ""


class StageApproveBody(BaseModel):
    note: str = ""


class NoteBody(BaseModel):
    anchor: str = ""
    text: str = ""


class CheckPackagingBody(BaseModel):
    title: str = ""
    thumb_text: str = ""


class SubjectBody(BaseModel):
    subject: str = ""


class MusicBody(BaseModel):
    track_id: str = ""


class LessonBody(BaseModel):
    text: str = ""


class VideoIdBody(BaseModel):
    video_id: str = ""


class ConfirmBody(BaseModel):
    confirm: str = ""


MAX_CSV_BYTES = 2 * 1024 * 1024
LESSON_MAX = 500
ANALYTICS_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")

# The subject field: 1-5 short words or phrases that say what a video is about.
SUBJECT_MAX_TERMS = 5
SUBJECT_TERM_MIN = 2
SUBJECT_TERM_MAX = 40
SUBJECT_TERM_PATTERN = re.compile(r"^[A-Za-z0-9' -]+$")

# Request-origin guard. The app can delete videos and spend money, so a form on another
# website must not be able to post here as the user (a browser always sends Origin).
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
# Hostnames that mean "this computer". `testserver` is what TestClient sends.
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
LOCAL_HOSTS = LOOPBACK_HOSTS | {"testserver"}
# `testclient` is the address Starlette's TestClient sends; the browser on this Mac
# connects over 127.0.0.1, so both mean "here".
LOOPBACK_CLIENTS = LOOPBACK_HOSTS | {"testclient"}
DEFAULT_PORTS = {"http": 80, "https": 443}


def _hostname(value: str) -> str:
    """The host of a `Host` header or URL netloc, without the port or brackets."""
    return (urlsplit("//" + value.strip()).hostname or "").lower()


def _port(value: str) -> int | None:
    try:
        return urlsplit("//" + value.strip()).port
    except ValueError:
        return None


def _origin_refused(origin: str, host: str) -> bool:
    """Whether a request carrying this Origin must be refused for this Host."""
    parts = urlsplit(origin.strip())
    origin_host = (parts.hostname or "").lower()
    if not origin_host:
        return True  # "null" (a sandboxed or file:// page) names no site we can trust.
    request_host = _hostname(host)
    if origin_host == request_host:
        origin_port = parts.port if parts.port is not None else DEFAULT_PORTS.get(parts.scheme, 80)
        request_port = _port(host)
        return request_port is not None and request_port != origin_port
    # The Vite dev proxy keeps the browser's Host header (localhost:5173) while the API
    # runs on 127.0.0.1:8787; both ends being loopback is still this computer.
    return not (origin_host in LOOPBACK_HOSTS and request_host in LOOPBACK_HOSTS)


def _multipart_part(body: bytes, content_type: str) -> tuple[str, bytes]:
    """The first uploaded file in a multipart body: (filename, bytes).

    FastAPI's `UploadFile` needs `python-multipart`, which this project does not install,
    so the one part we need is read here. A body that is not multipart is taken as the
    file itself, with no name.
    """
    match = re.search(r'boundary="?([^";]+)"?', content_type)
    if match is None:
        return "", body
    boundary = b"--" + match.group(1).encode("utf-8")
    for part in body.split(boundary):
        head, separator, payload = part.partition(b"\r\n\r\n")
        if not separator:
            continue
        headers = head.decode("utf-8", errors="replace")
        name = re.search(r'filename="([^"]*)"', headers)
        if name is None:
            continue
        return name.group(1), payload[:-2] if payload.endswith(b"\r\n") else payload
    return "", b""


def _json_file(path: Path) -> object | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _task_log_path(root: Path, value: object) -> Path | None:
    """A worker log, only when it resolves inside `.work/logs/`.

    Task records are data, not requests, but they can still carry a stale or absolute
    path; refuse anything that points outside the log folder.
    """
    if not isinstance(value, str) or not value:
        return None
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        resolved = candidate.resolve()
        logs = (root / ".work" / "logs").resolve()
    except (OSError, ValueError):
        return None
    return resolved if resolved.is_relative_to(logs) else None


def _probe_seconds(path: Path) -> float | None:
    """The duration of a video file, through ffprobe; None when it cannot be read."""
    binary = shutil.which("ffprobe")
    if binary is None or not path.is_file():
        return None
    try:
        done = subprocess.run(
            [binary, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True, text=True, timeout=20, check=False,
        )
        return float(done.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _retention_inputs(root: Path, prod: Path) -> tuple[list[dict], list[dict], float]:
    """Lines, chapters and duration for a production, from the brief or the voice timing."""
    brief = prod / "film" / "brief"
    lines = _json_file(brief / "lines.json")
    chapters = _json_file(brief / "chapters.json")
    if not isinstance(lines, list) or not lines:
        timing = _json_file(prod / "06_audio" / "timing.json")
        script = _json_file(prod / "03_script.json")
        lines = learn.timing_lines(
            timing if isinstance(timing, dict) else {},
            script if isinstance(script, dict) else None,
        )
        chapters = []
    clean_lines = [row for row in lines if isinstance(row, dict)]
    clean_chapters = [row for row in (chapters or []) if isinstance(row, dict)]
    duration = 0.0
    ends = [row.get("end") for row in clean_lines]
    ends = [float(value) for value in ends if isinstance(value, (int, float)) and not isinstance(value, bool)]
    if ends:
        duration = max(ends)
    if duration <= 0:
        timing = _json_file(prod / "06_audio" / "timing.json")
        if isinstance(timing, dict) and isinstance(timing.get("duration"), (int, float)):
            duration = float(timing["duration"])
    if duration <= 0:
        video = data._pick_video(prod)
        if video:
            duration = _probe_seconds(root / video) or 0.0
    return clean_lines, clean_chapters, duration


def _analytics_dir(root: Path, slug: str) -> Path:
    """A fresh `11_analytics/<UTC stamp>/` for one upload."""
    base = root / "productions" / slug / "11_analytics"
    stamp = dt.datetime.now(dt.UTC)
    name = stamp.strftime("%Y%m%dT%H%M%SZ")
    target = base / name
    suffix = 2
    while target.exists():
        target = base / f"{name}-{suffix}"
        suffix += 1
    target.mkdir(parents=True)
    return target


def _write_retention(root: Path, slug: str, prod: Path, raw: bytes, name: str) -> dict:
    """Parse one retention CSV, align it, and write `retention.csv` + `analysis.json`.

    `raw` is the file body and `name` is display-only: the path is always the fixed
    `retention.csv` inside a fresh stamped folder, so no filename picks a path.
    """
    try:
        points, fraction = learn.parse_retention_csv(raw.decode("utf-8-sig", errors="replace"))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    if not points:
        raise HTTPException(status_code=400, detail="That upload was empty.")
    lines, chapters, duration = _retention_inputs(root, prod)
    if duration <= 0:
        if fraction:
            raise HTTPException(
                status_code=400,
                detail="This report gives positions as percentages and the video has no timing yet.",
            )
        duration = max(position for position, _ in points)
    aligned = learn.align(points, duration, lines, chapters, fraction=fraction)
    analysis = {
        "slug": slug,
        "uploaded_at": state.utc_now(),
        "file": name or "retention.csv",
        "duration": aligned["duration"],
        "hook_hold": aligned["hook_hold"],
        "points": aligned["points"],
        "lines": aligned["lines"],
        "chapters": aligned["chapters"],
        "drops": aligned["drops"],
        "proposals": learn.proposals(aligned),
    }
    target = _analytics_dir(root, slug)
    (target / "retention.csv").write_bytes(raw)
    (target / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    return analysis


def _newest_analysis(root: Path, slug: str) -> dict | None:
    base = root / "productions" / slug / "11_analytics"
    if not base.is_dir():
        return None
    for directory in sorted(base.iterdir(), reverse=True):
        if not directory.is_dir():
            continue
        payload = _json_file(directory / "analysis.json")
        if isinstance(payload, dict):
            return payload
    return None


def channel_tool():
    """`tools/channel-stats/yt_api.py`, loaded by path (the folder name has a hyphen)."""
    path = (Path(__file__).resolve().parents[2] / CHANNEL_STATS_TOOL).resolve()
    module = _CHANNEL_TOOLS.get(str(path))
    if module is None:
        spec = importlib.util.spec_from_file_location("studio_web_yt_api", path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"cannot load the channel tool: {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _CHANNEL_TOOLS[str(path)] = module
    return module


def analytics_tool():
    """`tools/channel-stats/yt_analytics.py`, loaded by path (the folder name has a hyphen)."""
    path = (Path(__file__).resolve().parents[2] / ANALYTICS_TOOL).resolve()
    module = _ANALYTICS_TOOLS.get(str(path))
    if module is None:
        spec = importlib.util.spec_from_file_location("studio_web_yt_analytics", path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"cannot load the analytics tool: {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _ANALYTICS_TOOLS[str(path)] = module
    return module


def channel_videos(rows: list[dict], median: float | None) -> list[dict]:
    """The snapshot rows with `beats_median`, decided exactly as `check_lane` does."""
    out: list[dict] = []
    for row in rows:
        views = row.get("view_count")
        beats = (
            median is not None
            and str(row.get("tab") or "").strip().lower() == "short"
            and isinstance(views, int)
            and views > median
        )
        out.append({**row, "beats_median": beats})
    return out


def create_app(
    root: Path,
    passcode: str | None = None,
    *,
    lan: bool = False,
    phone_url: str | None = None,
) -> FastAPI:
    root = Path(root)
    auth = Auth(passcode)
    app = FastAPI(title="Lever Theory Studio", docs_url=None, redoc_url=None)
    app.state.root = root
    app.state.auth = auth
    app.state.lan = lan
    app.state.phone_url = phone_url

    @app.middleware("http")
    async def require_cookie(request: Request, call_next):
        if auth.enabled and auth.protected(request.url.path):
            if not auth.valid_token(request.cookies.get(COOKIE_NAME)):
                return JSONResponse({"detail": "Passcode required."}, status_code=401)
        return await call_next(request)

    @app.middleware("http")
    async def guard_origin(request: Request, call_next):
        """Refuse changes asked for by another website, and non-local Hosts in loopback mode."""
        host = request.headers.get("host", "")
        # With no passcode the server is loopback-only, so a domain pointed at 127.0.0.1
        # (DNS rebinding) must not reach it either.
        if not auth.enabled and _hostname(host) not in LOCAL_HOSTS:
            return JSONResponse(
                {"detail": "This studio only answers to this computer."}, status_code=403
            )
        if request.method not in SAFE_METHODS and request.url.path.startswith("/api/"):
            origin = request.headers.get("origin")
            if origin is not None and _origin_refused(origin, host):
                return JSONResponse(
                    {"detail": "Request from another website refused."}, status_code=403
                )
        return await call_next(request)

    # --- helpers --------------------------------------------------------------

    def require(slug: str) -> Path:
        """The production directory, or 404 for an unknown or unsafe slug."""
        try:
            return data.production_path(root, slug)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"No production named {slug!r}.") from None

    def is_legacy(slug: str) -> bool:
        return not state.conductor_path(root, slug).is_file()

    def subject_problem(terms: list[str]) -> str | None:
        """Why these subject terms are not acceptable, or None when they are."""
        if not terms:
            return package.SUBJECT_PROMPT
        if len(terms) > SUBJECT_MAX_TERMS:
            return (
                f"Give at most {SUBJECT_MAX_TERMS} words or phrases "
                f"(you gave {len(terms)}). Separate them with commas."
            )
        for term in terms:
            if not SUBJECT_TERM_MIN <= len(term) <= SUBJECT_TERM_MAX:
                return (
                    f"{term!r} is {len(term)} characters; each word or phrase must be "
                    f"{SUBJECT_TERM_MIN} to {SUBJECT_TERM_MAX}."
                )
            if not SUBJECT_TERM_PATTERN.match(term):
                return (
                    f"{term!r} has characters that are not letters, digits, spaces, "
                    "hyphens or apostrophes."
                )
        return None

    def live_lock(slug: str) -> dict | None:
        lock = state.read_lock(root, slug)
        return lock if lock and state.pid_alive(lock.get("pid")) else None

    def pipeline_formats() -> list[str]:
        """The format names in `config/pipeline.yaml`, sorted."""
        try:
            return sorted(registry.load_pipeline(root).formats)
        except (OSError, ValueError, KeyError):
            return []

    def start(args: list[str], slug: str) -> int:
        """Launch a long command detached; the request returns immediately."""
        binary = args[0]
        if not Path(binary).is_file():
            raise HTTPException(
                status_code=500,
                detail=f"The studio command is missing from this checkout: {binary}",
            )
        return runner.launch(args, runner.log_path(root, slug), root)

    # --- existing dashboard routes -------------------------------------------

    @app.get("/api/health")
    def health() -> dict:
        return {"ok": True}

    @app.post("/api/login")
    def login(body: LoginBody, request: Request) -> Response:
        client = request.client.host if request.client else "unknown"
        if auth.blocked(client):
            raise HTTPException(status_code=429, detail="Too many tries, wait a few minutes.")
        if not auth.check_passcode(body.passcode):
            auth.record_failure(client)
            raise HTTPException(status_code=401, detail="Wrong passcode.")
        auth.reset(client)
        response = JSONResponse({"ok": True})
        response.set_cookie(COOKIE_NAME, auth.issue_token(), httponly=True, samesite="lax", path="/")
        return response

    @app.get("/api/connect-info")
    def connect_info() -> dict:
        return {"lan": bool(app.state.lan), "phone_url": app.state.phone_url}

    @app.get("/api/productions")
    def productions() -> list[dict]:
        return data.list_productions(root)

    @app.get("/api/productions/{slug}")
    def production(slug: str) -> dict:
        try:
            return data.production_detail(root, slug)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"No production named {slug!r}.") from None

    # --- Recently deleted -----------------------------------------------------

    @app.delete("/api/productions/{slug:path}")
    def delete_production(slug: str) -> dict:
        try:
            return trash.delete(root, slug)
        except trash.TrashError as error:
            raise HTTPException(status_code=error.status, detail=error.detail) from None

    @app.get("/api/trash")
    def trash_list() -> list[dict]:
        return trash.entries(root)

    @app.post("/api/trash/{trash_id:path}/restore")
    def trash_restore(trash_id: str) -> dict:
        try:
            return trash.restore(root, trash_id)
        except trash.TrashError as error:
            raise HTTPException(status_code=error.status, detail=error.detail) from None

    @app.delete("/api/trash/{trash_id:path}")
    def trash_purge(trash_id: str, body: ConfirmBody | None = None) -> dict:
        try:
            return trash.purge(root, trash_id, body.confirm if body else "")
        except trash.TrashError as error:
            raise HTTPException(status_code=error.status, detail=error.detail) from None

    @app.post("/api/productions/{slug}/gates/{gate}")
    def approve(slug: str, gate: str, body: ApproveBody) -> dict:
        file = body.file
        if file is not None:
            path = Path(file)
            file = path if path.is_absolute() else root / path
        try:
            return gates.approve(
                root,
                slug,
                gate,
                file=file,
                decided_by="user",
                note=body.note or "",
            )
        except (ValueError, FileNotFoundError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from None

    # --- Phase 2: drive the conductor from the browser -----------------------

    @app.get("/api/productions/{slug}/pipeline")
    def pipeline(slug: str) -> dict:
        require(slug)
        try:
            return live.pipeline_payload(root, slug)
        except (ValueError, KeyError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from None

    @app.post("/api/productions/{slug}/run")
    def run_production(slug: str, body: RunBody | None = None) -> Response:
        require(slug)
        body = body or RunBody()
        if is_legacy(slug):
            raise HTTPException(
                status_code=409,
                detail="This video was made before the app, so its steps cannot be run from here.",
            )
        lock = live_lock(slug)
        if lock is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Already working: step {lock.get('stage')!r} (pid {lock.get('pid')}).",
            )
        args = [runner.studio_bin(root), "conductor", "run", slug]
        if body.confirm_opus:
            args.append("--confirm-opus")
        reason = " ".join((body.reason or "").split())[:500]
        if reason:
            args.extend(["--reason", reason])
        until = (body.until or "").strip()
        if until:
            args.extend(["--until", until])
        pid = start(args, slug)
        return JSONResponse({"started": True, "pid": pid}, status_code=202)

    @app.post("/api/make")
    def make(body: MakeBody) -> Response:
        topic = " ".join(body.topic.split())
        if not TOPIC_MIN <= len(topic) <= TOPIC_MAX:
            raise HTTPException(
                status_code=400,
                detail=f"Write a topic of {TOPIC_MIN} to {TOPIC_MAX} characters.",
            )
        styles = {row["style"] for row in data.read_styles(root) if not row["brand"]}
        style = body.style.strip()
        if style not in styles:
            have = ", ".join(sorted(styles)) or "none found"
            raise HTTPException(
                status_code=400, detail=f"{style!r} is not an approved style (have: {have})."
            )
        slug = state.slugify(topic)
        if state.production_dir(root, slug).exists():
            raise HTTPException(
                status_code=409, detail=f"A video named {slug!r} already exists."
            )

        lane = package.load_lane(root / "config" / "channel.yaml")
        subject = package.split_terms(body.subject)
        override = " ".join(body.override.split())[:500]
        from_short = body.from_short.strip()
        fmt = "short" if body.format.strip().startswith("short") else "long"
        lane_results: list[dict[str, str]] = []
        if lane is not None:
            if not subject:
                raise HTTPException(status_code=422, detail=package.SUBJECT_PROMPT)
            lane_results = [
                row.model_dump()
                for row in package.check_lane(
                    root,
                    topic=topic,
                    subject=subject,
                    fmt=fmt,
                    from_short=from_short or None,
                    override=override or None,
                    lane=lane,
                )
            ]
            failures = [row["message"] for row in lane_results if row["status"] == "FAIL"]
            if failures:
                raise HTTPException(status_code=422, detail="\n".join(failures))

        formats = pipeline_formats()
        if fmt not in formats:
            if fmt == "short" and not any(name.startswith("short") for name in formats):
                raise HTTPException(status_code=422, detail=SHORTS_NOT_AUTOMATED)
            have = ", ".join(formats) or "none found"
            raise HTTPException(
                status_code=422, detail=f"{fmt!r} is not a format (have: {have})."
            )
        if fmt == "short" and not (
            root / "harness" / "style" / style / "kit" / "render.sh"
        ).is_file():
            raise HTTPException(
                status_code=422,
                detail=f"This style can't make Shorts yet: {style} has no kit/.",
            )

        args = [runner.studio_bin(root), "make", topic, "--style", style]
        if subject:
            args.extend(["--subject", ", ".join(subject)])
        if from_short:
            args.extend(["--from-short", from_short])
        if override:
            args.extend(["--override", override])
        args.extend(["--format", fmt])
        args.extend(["--until", "script"])
        pid = start(args, slug)
        payload = {"started": True, "pid": pid, "slug": slug}
        warnings = [row["message"] for row in lane_results if row["status"] == "WARN"]
        if warnings:
            payload["warnings"] = warnings
        return JSONResponse(payload, status_code=202)

    @app.get("/api/pipeline/formats")
    def pipeline_formats_route() -> list[str]:
        """The format names in `config/pipeline.yaml`; the browser needs to know if a Short exists."""
        return pipeline_formats()

    @app.get("/api/channel/shorts")
    def channel_shorts() -> dict:
        """The channel's Shorts with the median, so a long video can expand a winner."""
        return package.shorts_table(root, package.load_lane(root / "config" / "channel.yaml"))

    @app.post("/api/channel/stats")
    def channel_stats() -> Response:
        """Launch `studio channel-stats` detached. Read-only: it only pulls public data."""
        pid_file = root / CHANNEL_STATS_PID
        try:
            recorded = int(pid_file.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            recorded = 0
        if recorded > 0 and state.pid_alive(recorded):
            raise HTTPException(
                status_code=409, detail="The channel numbers are already being refreshed."
            )
        pid = start([runner.studio_bin(root), "channel-stats"], "channel-stats")
        pid_file.parent.mkdir(parents=True, exist_ok=True)
        pid_file.write_text(f"{pid}\n", encoding="utf-8")
        return JSONResponse({"started": True, "pid": pid}, status_code=202)

    @app.get("/api/channel")
    def channel() -> dict:
        """The Channel tab: the last snapshot, its changes, and today's quota use."""
        tool = channel_tool()
        report = dict(tool.summary(root))
        previous = report.pop("previous_rows", [])
        rows = report.pop("rows", [])
        median = package.short_median(rows)
        report["previous_short_median"] = package.short_median(previous)
        report["short_median"] = median
        report["rows"] = channel_videos(rows, median)
        report["key_present"] = tool.key_present()
        return report

    @app.post("/api/channel/refresh")
    def channel_refresh() -> Response:
        """Start `studio channel-stats --api` unless the cooldown, a run or the key says no."""
        tool = channel_tool()
        wait = int(tool.summary(root).get("next_refresh_in") or 0)
        if wait > 0:
            minutes = max(1, -(-wait // 60))
            raise HTTPException(status_code=429, detail=f"Next refresh in {minutes} min")
        running = any(
            row.get("title") == tool.TASK_TITLE
            for row in tasks.list_tasks(root, status="running", limit=50)
        )
        if running:
            raise HTTPException(status_code=409, detail="A channel refresh is already running.")
        if not tool.key_present():
            raise HTTPException(status_code=400, detail=tool.NO_KEY_FIX)
        pid = start([runner.studio_bin(root), "channel-stats", "--api"], "channel-stats")
        return JSONResponse({"started": True, "pid": pid}, status_code=202)

    # --- YouTube Analytics: watch time, retention and traffic sources ---------

    def local_only(request: Request) -> None:
        """The sign-in page opens on this Mac, so these buttons only work here."""
        client = request.client.host if request.client else ""
        if client not in LOOPBACK_CLIENTS:
            raise HTTPException(status_code=403, detail="Do this on the Mac that runs Studio.")

    def running_pid(path: Path) -> int:
        """The pid written in `path` while that process is alive, else 0."""
        try:
            recorded = int(path.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return 0
        return recorded if recorded > 0 and state.pid_alive(recorded) else 0

    def write_pid(path: Path, pid: int) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{pid}\n", encoding="utf-8")

    @app.get("/api/channel/analytics")
    def channel_analytics() -> dict:
        """Watch time, retention and traffic sources. Booleans and numbers: never a secret."""
        tool = analytics_tool()
        report = dict(tool.summary(root))
        report["connect_running"] = bool(running_pid(root / CONNECT_PID))
        report["refresh_running"] = bool(
            running_pid(root / ANALYTICS_PID)
            or any(
                row.get("title") == tool.TASK_TITLE
                for row in tasks.list_tasks(root, status="running", limit=50)
            )
        )
        return report

    @app.post("/api/channel/analytics/connect")
    def analytics_connect(request: Request) -> Response:
        """Launch `studio yt-auth` detached; the browser sign-in opens on this Mac."""
        local_only(request)
        tool = analytics_tool()
        if not tool.client_secret_path().is_file():
            raise HTTPException(status_code=400, detail=tool.CLIENT_SECRET_FIX)
        if running_pid(root / CONNECT_PID):
            raise HTTPException(
                status_code=409, detail="A connect is already running. Finish it in the browser."
            )
        pid = start([runner.studio_bin(root), "yt-auth"], "yt-auth")
        write_pid(root / CONNECT_PID, pid)
        return JSONResponse({"started": True, "pid": pid}, status_code=202)

    @app.post("/api/channel/analytics/refresh")
    def analytics_refresh() -> Response:
        """Start `studio channel-analytics` unless the cooldown, the token or a run says no."""
        tool = analytics_tool()
        report = tool.summary(root)
        wait = int(report.get("next_refresh_in") or 0)
        if wait > 0:
            minutes = max(1, -(-wait // 60))
            raise HTTPException(status_code=429, detail=f"Next analytics refresh in {minutes} min")
        if not report.get("connected"):
            raise HTTPException(status_code=400, detail=tool.NOT_CONNECTED_FIX)
        if running_pid(root / ANALYTICS_PID) or any(
            row.get("title") == tool.TASK_TITLE
            for row in tasks.list_tasks(root, status="running", limit=50)
        ):
            raise HTTPException(
                status_code=409, detail="An analytics refresh is already running."
            )
        pid = start([runner.studio_bin(root), "channel-analytics"], "channel-analytics")
        write_pid(root / ANALYTICS_PID, pid)
        return JSONResponse({"started": True, "pid": pid}, status_code=202)

    @app.post("/api/channel/analytics/disconnect")
    def analytics_disconnect(request: Request) -> dict:
        """Delete the stored token, so the next refresh asks for a sign-in again."""
        local_only(request)
        tool = analytics_tool()
        return {"connected": False, "was_connected": bool(tool.disconnect())}

    @app.get("/api/productions/{slug}/subject")
    def get_subject(slug: str) -> dict:
        """What the video is about, as `studio make` recorded it; empty when absent."""
        require(slug)
        return {"subject_terms": package.read_subject(root, slug)}

    @app.put("/api/productions/{slug}/subject")
    def put_subject(slug: str, body: SubjectBody) -> dict:
        """Save the subject for a production made before the lane required one."""
        prod = require(slug)
        lock = live_lock(slug)
        if lock is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Already working: step {lock.get('stage')!r} (pid {lock.get('pid')}).",
            )
        terms = package.split_terms(body.subject)
        problem = subject_problem(terms)
        if problem:
            raise HTTPException(status_code=422, detail=problem)
        (prod / "subject.json").write_text(
            json.dumps({"subject_terms": terms}, indent=2) + "\n", encoding="utf-8"
        )
        return {"subject_terms": terms}

    @app.post("/api/productions/{slug}/check-packaging")
    def check_packaging(slug: str, body: CheckPackagingBody | None = None) -> dict:
        """Check a title and thumbnail text against the lane. Nothing is written."""
        require(slug)
        payload = body or CheckPackagingBody()
        results = package.check_packaging(
            root,
            slug,
            title=" ".join(payload.title.split()) or None,
            thumb_text=" ".join(payload.thumb_text.split()) or None,
            lane=package.load_lane(root / "config" / "channel.yaml"),
        )
        return {
            "verdict": package.verdict(results),
            "results": [row.model_dump() for row in results],
        }

    @app.post("/api/productions/{slug}/stages/{stage}/approve")
    def approve_stage(slug: str, stage: str, body: StageApproveBody | None = None) -> dict:
        require(slug)
        note = (body.note if body else "").strip()[:1000]
        try:
            return engine.approve_gate(root, slug, stage, note=note, by="user")
        except (ValueError, FileNotFoundError, KeyError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from None

    @app.get("/api/productions/{slug}/notes")
    def list_notes(slug: str) -> list[dict]:
        require(slug)
        return state.read_notes(root, slug)

    @app.post("/api/productions/{slug}/notes")
    def add_note(slug: str, body: NoteBody) -> dict:
        require(slug)
        anchor = body.anchor.strip()
        if not ANCHOR_PATTERN.match(anchor):
            raise HTTPException(
                status_code=400,
                detail="A note needs an anchor like L14, C3, t=83.2 or general.",
            )
        text = " ".join(body.text.split())
        if not 1 <= len(text) <= NOTE_MAX:
            raise HTTPException(
                status_code=400, detail=f"Write between 1 and {NOTE_MAX} characters."
            )
        return state.add_note(root, slug, anchor, text, by="user")

    @app.get("/api/productions/{slug}/log")
    def production_log(slug: str, lines: int = 80) -> dict:
        require(slug)
        count = max(1, min(int(lines), 1000))
        return {"lines": data.tail_log(runner.log_path(root, slug), count)}

    @app.get("/api/styles")
    def styles() -> list[dict]:
        """Approved styles, each flagged `short_ready` when it has a Shorts kit."""
        rows = data.read_styles(root)
        for row in rows:
            row["short_ready"] = (
                root / "harness" / "style" / str(row.get("style")) / "kit" / "render.sh"
            ).is_file()
        return rows

    # --- Niche Radar ----------------------------------------------------------

    @app.get("/api/radar")
    def radar_index() -> dict:
        return radar.snapshots(root)

    @app.get("/api/radar/status")
    def radar_status() -> dict:
        return radar.status(root)

    @app.post("/api/radar/scan")
    def radar_scan() -> Response:
        if radar.running(root):
            raise HTTPException(
                status_code=409,
                detail="A niche scan is already running. Wait for it to finish.",
            )
        try:
            pid = radar.start(root)
        except FileNotFoundError:
            raise HTTPException(
                status_code=500,
                detail="The studio command is missing from this checkout.",
            ) from None
        return JSONResponse({"started": True, "pid": pid}, status_code=202)

    @app.get("/api/radar/{day}")
    def radar_snapshot(day: str) -> dict:
        if not radar.DATE_PATTERN.match(day):
            raise HTTPException(status_code=404, detail="Not a radar snapshot date.")
        payload = radar.load(root, day)
        if payload is None:
            raise HTTPException(status_code=404, detail=f"No radar snapshot for {day}.")
        return payload

    # --- Costs ----------------------------------------------------------------

    @app.get("/api/costs")
    def costs_view(days: int = costs.DEFAULT_DAYS) -> dict:
        return costs.aggregate(root, days)

    # --- Learn: a retention export -> where viewers left ----------------------

    @app.post("/api/productions/{slug}/retention")
    async def upload_retention(slug: str, request: Request) -> dict:
        prod = require(slug)
        body = await request.body()
        if len(body) > MAX_CSV_BYTES:
            raise HTTPException(
                status_code=413,
                detail="That file is bigger than 2 MB. Export a shorter date range.",
            )
        name, raw = _multipart_part(body, request.headers.get("content-type", ""))
        if name and not name.lower().endswith(".csv"):
            raise HTTPException(status_code=400, detail="Upload the retention report as a .csv file.")
        if not raw:
            raise HTTPException(status_code=400, detail="That upload was empty.")
        return _write_retention(root, slug, prod, raw, name)

    @app.get("/api/productions/{slug}/retention")
    def retention(slug: str) -> dict | None:
        require(slug)
        return _newest_analysis(root, slug)

    @app.post("/api/productions/{slug}/learn/from-api")
    def learn_from_api(slug: str, body: VideoIdBody) -> dict:
        """Build the retention CSV from the cached YouTube curve, then import it."""
        prod = require(slug)
        video_id = body.video_id.strip()
        if not ANALYTICS_VIDEO_ID_RE.match(video_id):
            raise HTTPException(status_code=400, detail="That is not a YouTube video id.")
        tool = analytics_tool()
        _lines, _chapters, duration = _retention_inputs(root, prod)
        if duration <= 0:
            raise HTTPException(
                status_code=400,
                detail="This video has no timing yet, so the curve cannot be placed on it.",
            )
        try:
            text = tool.retention_csv(root, video_id, duration)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from None
        # Same fixed name as the upload route: the id never picks a path.
        return _write_retention(root, slug, prod, text.encode("utf-8"), "retention.csv")

    @app.post("/api/productions/{slug}/lessons")
    def add_lesson(slug: str, body: LessonBody) -> dict:
        require(slug)
        text = " ".join(body.text.split())
        if not 1 <= len(text) <= LESSON_MAX:
            raise HTTPException(status_code=400, detail=f"Write between 1 and {LESSON_MAX} characters.")
        path = root / "knowledge" / "LESSONS_INBOX.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        row = {"at": state.utc_now(), "slug": slug, "text": text, "by": "user"}
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        return {"ok": True, "row": row}

    @app.get("/api/music")
    def music() -> list[dict]:
        return data.read_music_catalog(root)

    @app.post("/api/productions/{slug}/music")
    def pick_music(slug: str, body: MusicBody) -> dict:
        prod = require(slug)
        track_id = body.track_id.strip()
        tracks = {row["id"]: row for row in data.read_music_catalog(root)}
        track = tracks.get(track_id)
        if track is None:
            raise HTTPException(status_code=400, detail=f"No music track with id {track_id!r}.")
        pick = {
            "track_id": track_id,
            "file": track["audio"],
            "picked_by": "user",
            "at": state.utc_now(),
        }
        (prod / "music_pick.json").write_text(
            json.dumps(pick, indent=2) + "\n", encoding="utf-8"
        )
        approved = False
        if not is_legacy(slug):
            try:
                engine.approve_gate(root, slug, "music_pick", note=f"track={track_id}")
            except (ValueError, FileNotFoundError, KeyError) as error:
                raise HTTPException(status_code=400, detail=str(error)) from None
            approved = True
        return {"ok": True, "pick": pick, "approved": approved}

    @app.get("/api/stream/{slug}")
    async def stream(slug: str, request: Request) -> StreamingResponse:
        require(slug)
        return StreamingResponse(
            live.updates(root, slug, stop=request.is_disconnected),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # --- tasks ---------------------------------------------------------------

    def redacted(value: object) -> object:
        """`tasks.redact` over every string in a response (reasons, details, names)."""
        if isinstance(value, str):
            return tasks.redact(value)
        if isinstance(value, dict):
            return {key: redacted(item) for key, item in value.items()}
        if isinstance(value, list):
            return [redacted(item) for item in value]
        return value

    def task_row(row: dict) -> dict:
        """One task as the page reads it, with worker steps pulled from its log."""
        row = dict(row)
        if row.get("kind") == "worker":
            path = _task_log_path(root, row.get("log"))
            if path is not None and path.is_file():
                row["steps"] = task_sources.worker_steps(
                    path, running=row.get("status") == "running"
                )
        return row

    def all_tasks(status: str) -> list[dict]:
        rows = [
            task_row(row)
            for row in tasks.list_tasks(root, status=None if status == "all" else status, limit=0)
        ]
        for row in task_sources.conductor_tasks(root):
            if status == "all" or row.get("status") == status:
                rows.append(row)
        rows.sort(key=lambda row: str(row.get("started") or ""), reverse=True)
        rows.sort(key=lambda row: row.get("status") != "running")
        return rows

    @app.get("/api/tasks")
    def task_index(status: str = "all", limit: int = 100) -> dict:
        if status not in ("running", "failed", "all"):
            raise HTTPException(
                status_code=400, detail="status must be running, failed or all."
            )
        count = max(1, min(limit, 200))
        return {"tasks": redacted(all_tasks(status)[:count])}

    @app.get("/api/tasks/stream")
    async def task_stream(request: Request) -> StreamingResponse:
        return StreamingResponse(
            live.task_updates(root, stop=request.is_disconnected),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.get("/api/tasks/{task_id}")
    def task_detail(task_id: str) -> dict:
        try:
            tasks.validate_id(task_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="No task with that id.") from None
        row = tasks.get(root, task_id)
        if row is None:
            raise HTTPException(status_code=404, detail="No task with that id.")
        return redacted(task_row(row))

    # --- static --------------------------------------------------------------

    @app.get("/media/{path:path}")
    def media(path: str) -> FileResponse:
        try:
            target = data.safe_media_path(root, path)
        except PermissionError:
            raise HTTPException(status_code=403, detail="Not an allowed file.") from None
        if not target.is_file():
            raise HTTPException(status_code=404, detail="File not found.")
        return FileResponse(target)

    @app.get("/{path:path}", response_model=None)
    def ui(path: str) -> Response:
        if path.startswith(("api/", "media/")):
            raise HTTPException(status_code=404, detail="Not found.")
        dist = root / "ui" / "dist"
        index = dist / "index.html"
        if index.is_file():
            candidate = (dist / path).resolve()
            if path and candidate.is_file() and candidate.is_relative_to(dist.resolve()):
                return FileResponse(candidate)
            return FileResponse(index)
        if path:
            raise HTTPException(status_code=404, detail="Not found.")
        return HTMLResponse(NO_UI_HTML)

    return app
