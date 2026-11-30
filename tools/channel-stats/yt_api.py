#!/usr/bin/env python3
"""Refresh the channel's numbers with the YouTube Data API v3 (three requests a refresh).

`pull.py` scrapes with yt-dlp: slow, fragile, and every video costs a run. This tool
asks Google instead, and asks as little as possible:

  1. `channels.list`  - subscribers, views, video count and the uploads playlist.
                        By `id` once the id is cached, else by `forHandle=@...`
                        (parsed from `youtube_url` in config/channel.yaml).
  2. `playlistItems.list` - the ids of every upload, 50 a page.
  3. `videos.list`    - title, date, duration, views, likes, comments, 50 ids a call.

For a 16-video channel that is exactly three requests (one quota unit each). Every
response is ETag-cached in `research/channel-audit/api/cache.json`; a 304 reuses the
cached body and still counts as a request in the quota log.

    python3 tools/channel-stats/yt_api.py            # refresh, if the cooldown allows
    python3 tools/channel-stats/yt_api.py --force    # ignore the 15-minute cooldown
    python3 tools/channel-stats/yt_api.py --json     # the refresh result as JSON

The key is read from `YOUTUBE_API_KEY` and sent in the `X-goog-api-key` header, never
in a URL, never written to a file, never printed (`studio.tasks.redact` scrubs every
error text on the way out). Redirects are refused, not followed: a 3xx would replay
the key at whatever host Google named. `YT_API_BASE` overrides the API host, and only
when it points at this computer (127.0.0.1, localhost or ::1); tests point it at a
local mock server and never touch the real network.

A failed refresh leaves every previous output untouched: nothing is written until all
requests have succeeded.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT_DEFAULT = Path(__file__).resolve().parents[2]
if str(ROOT_DEFAULT) not in sys.path:  # loaded by path, like `studio.cli` does
    sys.path.insert(0, str(ROOT_DEFAULT))

from studio import tasks  # noqa: E402  (needs the path bootstrap above)

API_BASE = "https://www.googleapis.com/youtube/v3"
PACIFIC = ZoneInfo("America/Los_Angeles")
API_DIR = Path("research") / "channel-audit" / "api"
PUBLIC_DIR = Path("research") / "channel-audit" / "public"
CACHE_FILE = "cache.json"
QUOTA_FILE = "quota.json"
SNAPSHOT_DIR = "snapshots"
TASK_TITLE = "Refresh channel numbers"

COOLDOWN_SECONDS = 15 * 60
KEEP_SNAPSHOTS = 400
QUOTA_DAYS = 30
PAGE_SIZE = 50
ID_BATCH = 50
RETRY_DELAY = 2.0
TIMEOUT = 20.0
HISTORY_POINTS = 30
SHORT_MAX_SECONDS = 180

DEFAULT_HANDLE = "@TheWhatIfClubTV"
DEFAULT_CHANNEL_URL = "https://www.youtube.com/@TheWhatIfClubTV"
USER_AGENT = "channel-stats/1.0 (yt_api)"

CHANNEL_FIELDS = (
    "items(id,snippet(title,description),statistics(subscriberCount,viewCount,videoCount),"
    "contentDetails(relatedPlaylists(uploads)))"
)
PLAYLIST_FIELDS = "nextPageToken,items(contentDetails(videoId,videoPublishedAt))"
VIDEO_FIELDS = (
    "items(id,snippet(title,description,tags,publishedAt,thumbnails),"
    "statistics(viewCount,likeCount,commentCount),contentDetails(duration))"
)

CSV_COLUMNS: tuple[str, ...] = (
    "id", "tab", "title", "upload_date", "duration", "view_count", "like_count",
    "comment_count", "days_since_upload", "views_per_day", "webpage_url", "thumbnail",
)
SNAPSHOT_VIDEO_KEYS: tuple[str, ...] = (
    "id", "tab", "title", "upload_date", "duration", "view_count", "like_count",
    "comment_count", "thumbnail", "webpage_url",
)
SNAPSHOT_NAME_RE = re.compile(r"^\d{8}T\d{6}Z\.json$")
DURATION_RE = re.compile(r"^P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?$")

# --- failure taxonomy ---------------------------------------------------------

NO_KEY_FIX = (
    "Set the key in ~/.zshrc (`export YOUTUBE_API_KEY=...`), then restart the app "
    "from a new terminal."
)
KEY_INVALID_FIX = (
    "Create or copy a key in Google Cloud Console > APIs & Services > Credentials, "
    "then set YOUTUBE_API_KEY."
)
NOT_ENABLED_FIX = (
    'Enable "YouTube Data API v3": '
    "https://console.cloud.google.com/apis/library/youtube.googleapis.com"
)
KEY_RESTRICTED_FIX = (
    "Loosen the key's application and API restrictions in Google Cloud Console > "
    "APIs & Services > Credentials."
)
NETWORK_FIX = "Check the internet connection, then run the refresh again."
SERVER_FIX = "Google's API returned a server error. Run the refresh again in a minute."
CHANNEL_NOT_FOUND_FIX = (
    "Check `youtube_url` in config/channel.yaml; the handle or the cached channel id "
    "does not resolve."
)
UNKNOWN_FIX = "Read the detail, fix the cause, then run the refresh again."
REDIRECT_FIX = (
    "Google answered with a redirect, which this tool refuses because the key would "
    "follow it. Try again; if it repeats, check that YT_API_BASE is unset."
)
BASE_FIX = "Unset YT_API_BASE (it is for tests only), then run the refresh again."
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

REASON_CODES: tuple[tuple[frozenset[str], str], ...] = (
    (frozenset({"api_key_invalid", "keyinvalid"}), "youtube.keyInvalid"),
    (frozenset({"accessnotconfigured", "service_disabled"}), "youtube.notEnabled"),
    (
        frozenset({"quotaexceeded", "dailylimitexceeded", "ratelimitexceeded", "rate_limit_exceeded"}),
        "youtube.quotaExceeded",
    ),
    (
        frozenset({
            "iprefererblocked", "api_key_ip_address_blocked",
            "api_key_http_referrer_blocked", "api_key_service_blocked",
            "forbidden", "permission_denied",
        }),
        "youtube.keyRestricted",
    ),
    (frozenset({"channelnotfound"}), "youtube.channelNotFound"),
)

REASON_HEADLINES: dict[str, str] = {
    "youtube.keyInvalid": "Google rejected YOUTUBE_API_KEY.",
    "youtube.notEnabled": "The YouTube Data API v3 is not enabled for this key's project.",
    "youtube.quotaExceeded": "The YouTube API quota for today is used up.",
    "youtube.keyRestricted": "Google blocked the key's application or API restrictions.",
    "youtube.channelNotFound": "The channel was not found.",
    "youtube.unknown": "The YouTube API request failed.",
}


class Cooldown(Exception):
    """A refresh was asked for inside the 15-minute cooldown. No request was sent."""

    def __init__(self, seconds: int) -> None:
        self.seconds = max(0, int(seconds))
        self.minutes = max(1, int(math.ceil(self.seconds / 60)))
        super().__init__(f"Next refresh in {self.minutes} min")


def quota_reset_fix(moment: dt.datetime | None = None) -> str:
    """The quotaExceeded fix, naming the next Pacific midnight in the local clock."""
    now = _aware(moment) or now_utc()
    pacific = now.astimezone(PACIFIC)
    midnight = (pacific + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    local = midnight.astimezone()
    return (
        "The daily quota is used up. Wait until midnight Pacific "
        f"(that is {local.strftime('%H:%M on %d %b %Y')} your local time), "
        "then run the refresh again."
    )


def classify(status: int, reasons: list[str], message: str) -> tuple[str, str, str]:
    """`(code, reason, fix)` for one failed response, from Google's own reason strings.

    Google usually names the cause in `error.errors[0].reason`; when it only says so
    in `error.message`, the message decides.
    """
    lowered = [reason.strip().lower() for reason in reasons if reason.strip()]
    for wanted, code in REASON_CODES:
        if any(reason in wanted for reason in lowered):
            return code, REASON_HEADLINES[code], _fix_for(code)
    spoken = str(message or "").lower()
    if "quota" in spoken:
        code = "youtube.quotaExceeded"
        return code, REASON_HEADLINES[code], _fix_for(code)
    if "api key not valid" in spoken or "not a valid api key" in spoken or "invalid api key" in spoken:
        code = "youtube.keyInvalid"
        return code, REASON_HEADLINES[code], _fix_for(code)
    if "has not been used in project" in spoken or "is disabled" in spoken or "not enabled" in spoken:
        code = "youtube.notEnabled"
        return code, REASON_HEADLINES[code], _fix_for(code)
    if "referer" in spoken or "blocked" in spoken or "restricted" in spoken:
        code = "youtube.keyRestricted"
        return code, REASON_HEADLINES[code], _fix_for(code)
    if status == 404:
        code = "youtube.channelNotFound"
        return code, REASON_HEADLINES[code], _fix_for(code)
    return "youtube.unknown", "", UNKNOWN_FIX


def _fix_for(code: str) -> str:
    return {
        "youtube.keyInvalid": KEY_INVALID_FIX,
        "youtube.notEnabled": NOT_ENABLED_FIX,
        "youtube.quotaExceeded": quota_reset_fix(),
        "youtube.keyRestricted": KEY_RESTRICTED_FIX,
        "youtube.channelNotFound": CHANNEL_NOT_FOUND_FIX,
    }.get(code, UNKNOWN_FIX)


# --- small helpers ------------------------------------------------------------


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def _aware(moment: dt.datetime | None) -> dt.datetime | None:
    if moment is None:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=dt.UTC)


def _load_object(path: Path) -> dict[str, Any]:
    """A JSON object from disk, or `{}` for a missing, unreadable or non-object file."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _atomic_write(path: Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}-", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _dump(value: Any, indent: int = 1) -> str:
    return json.dumps(value, indent=indent, ensure_ascii=False) + "\n"


def _int_or_none(value: Any) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def api_key() -> str:
    """`YOUTUBE_API_KEY`, or a TaskFailure that says how to set it."""
    key = (os.environ.get("YOUTUBE_API_KEY") or "").strip()
    if not key:
        raise tasks.TaskFailure(
            "YOUTUBE_API_KEY is not set.",
            code="youtube.noKey",
            fix=NO_KEY_FIX,
            detail="environment variable YOUTUBE_API_KEY is empty or missing",
        )
    return key


def key_present() -> bool:
    """True when this process can see a key. Never returns the key itself."""
    return bool((os.environ.get("YOUTUBE_API_KEY") or "").strip())


def api_base() -> str:
    """The API root. `YT_API_BASE` is honoured only for a loopback host."""
    override = (os.environ.get("YT_API_BASE") or "").strip()
    if not override:
        return API_BASE
    parsed = urllib.parse.urlsplit(override)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or host not in LOOPBACK_HOSTS:
        raise tasks.TaskFailure(
            "YT_API_BASE does not point at this computer.",
            code="youtube.unknown",
            fix=BASE_FIX,
            detail=tasks.redact(
                f"YT_API_BASE host {host or '(none)'!r} is not one of {', '.join(sorted(LOOPBACK_HOSTS))}"
            ),
        )
    return override.rstrip("/")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would replay the API key to another host, so refuse it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401, ANN001
        raise tasks.TaskFailure(
            "The YouTube API answered with a redirect.",
            code="youtube.unknown",
            fix=REDIRECT_FIX,
            detail=tasks.redact(
                f"HTTP {code} from {urllib.parse.urlsplit(req.full_url).hostname} "
                f"to {urllib.parse.urlsplit(str(newurl)).hostname}"
            ),
        )


def http_opener() -> urllib.request.OpenerDirector:
    """The opener every request uses: no redirects, so the key never follows one."""
    return urllib.request.build_opener(_NoRedirect)


def channel_url(root: Path) -> str:
    """`youtube_url` from config/channel.yaml, read without a YAML dependency."""
    try:
        text = (Path(root) / "config" / "channel.yaml").read_text(encoding="utf-8")
    except OSError:
        return DEFAULT_CHANNEL_URL
    match = re.search(r"(?m)^\s*youtube_url:\s*[\"']?([^\"'\s#]+)", text)
    return match.group(1) if match else DEFAULT_CHANNEL_URL


def channel_handle(root: Path) -> str:
    match = re.search(r"@([A-Za-z0-9_.\-]+)", channel_url(root))
    return f"@{match.group(1)}" if match else DEFAULT_HANDLE


def duration_seconds(text: Any) -> int | None:
    """`PT1M5S` -> 65. `P0D` (a live stream) -> None."""
    if not isinstance(text, str):
        return None
    match = DURATION_RE.match(text.strip())
    if not match:
        return None
    days, hours, minutes, seconds = match.groups()
    total = (
        int(days or 0) * 86400
        + int(hours or 0) * 3600
        + int(minutes or 0) * 60
        + float(seconds or 0)
    )
    return int(round(total))


def upload_date(published: Any) -> str | None:
    """`2026-11-16T12:00:00Z` -> `20261116`."""
    digits = "".join(char for char in str(published or "")[:10] if char.isdigit())
    return digits if len(digits) == 8 else None


def days_since(uploaded: str | None, today: dt.date) -> int | None:
    """`YYYYMMDD` -> whole days before `today`; None when the date is missing or odd."""
    text = str(uploaded or "").strip()
    if len(text) != 8 or not text.isdigit():
        return None
    try:
        when = dt.date(int(text[:4]), int(text[4:6]), int(text[6:]))
    except ValueError:
        return None
    return (today - when).days


def enrich(rows: list[dict[str, Any]], today: dt.date) -> list[dict[str, Any]]:
    """`days_since_upload` and `views_per_day`, oldest upload first (the pull.py shape)."""
    out: list[dict[str, Any]] = []
    for row in rows:
        age = days_since(row.get("upload_date"), today)
        views = row.get("view_count")
        row = dict(row)
        row["days_since_upload"] = age
        row["views_per_day"] = (
            round(views / (age + 1), 3)
            if isinstance(views, int) and age is not None
            else None
        )
        out.append(row)
    return sorted(out, key=lambda item: (str(item.get("upload_date") or ""), str(item.get("id") or "")))


def thumbnail_url(snippet: dict[str, Any]) -> str | None:
    thumbs = snippet.get("thumbnails") if isinstance(snippet, dict) else None
    if not isinstance(thumbs, dict):
        return None
    for name in ("maxres", "standard", "high", "medium", "default"):
        block = thumbs.get(name)
        url = block.get("url") if isinstance(block, dict) else None
        if isinstance(url, str) and url.startswith("http"):
            return url
    return None


def _pacific_date(moment: dt.datetime) -> str:
    return moment.astimezone(PACIFIC).strftime("%Y-%m-%d")


def last_success(cache: dict[str, Any]) -> dt.datetime | None:
    text = cache.get("last_success")
    if not isinstance(text, str) or not text:
        return None
    try:
        parsed = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=dt.UTC)


def cooldown_seconds(cache: dict[str, Any], moment: dt.datetime | None = None) -> int:
    """Seconds until the next refresh is allowed; 0 when it is allowed now."""
    last = last_success(cache)
    if last is None:
        return 0
    now = _aware(moment) or now_utc()
    elapsed = (now - last).total_seconds()
    if elapsed >= COOLDOWN_SECONDS:
        return 0
    return int(math.ceil(COOLDOWN_SECONDS - elapsed))


class Quota:
    """Units used per Pacific-time date, 30 days kept, saved after every request."""

    def __init__(self, path: Path, moment: dt.datetime | None = None) -> None:
        self.path = Path(path)
        self.data = _load_object(self.path)
        self.moment = _aware(moment) or now_utc()

    def days(self) -> dict[str, int]:
        raw = self.data.get("days")
        if not isinstance(raw, dict):
            return {}
        return {str(key): int(value) for key, value in raw.items() if _int_or_none(value) is not None}

    def today(self) -> int:
        return self.days().get(_pacific_date(self.moment), 0)

    def spend(self, units: int = 1) -> None:
        days = self.days()
        day = _pacific_date(self.moment)
        days[day] = days.get(day, 0) + units
        kept = sorted(days)[-QUOTA_DAYS:]
        self.data = {"days": {key: days[key] for key in kept}}
        _atomic_write(self.path, _dump(self.data, indent=1))


# --- the refresh --------------------------------------------------------------


class Refresher:
    """One refresh: three kinds of request, then all the files at once."""

    def __init__(
        self,
        root: Path,
        job: Any,
        *,
        key: str,
        base_url: str,
        cache: dict[str, Any],
        moment: dt.datetime,
        retry_delay: float = RETRY_DELAY,
    ) -> None:
        self.root = Path(root)
        self.job = job
        self.key = key
        self.base_url = base_url
        self.cache = cache
        self.moment = moment
        self.retry_delay = retry_delay
        self.http: dict[str, Any] = dict(cache.get("http") or {})
        self.quota = Quota(self.root / API_DIR / QUOTA_FILE, moment)
        self.opener = http_opener()
        self.requests = 0

    # -- HTTP --------------------------------------------------------------
    def _url(self, endpoint: str, params: dict[str, str]) -> str:
        return f"{self.base_url}/{endpoint}?{urllib.parse.urlencode(params)}"

    def _is_retryable(self, exc: BaseException) -> bool:
        return isinstance(exc, (urllib.error.URLError, TimeoutError, OSError))

    def _send(self, url: str, headers: dict[str, str], label: str) -> tuple[int, bytes, str | None]:
        """One GET, retried once on a 5xx or a network error. Never leaks the key."""
        attempt = 0
        while True:
            attempt += 1
            request = urllib.request.Request(url, headers=headers, method="GET")
            self.requests += 1
            self.quota.spend()
            try:
                with self.opener.open(request, timeout=TIMEOUT) as response:  # noqa: S310
                    return response.status, response.read(), response.headers.get("ETag")
            except tasks.TaskFailure:
                # A refused redirect: the request was made, but nothing may be written.
                raise
            except urllib.error.HTTPError as error:
                body = error.read() if hasattr(error, "read") else b""
                if error.code == 304:
                    return 304, b"", error.headers.get("ETag") if error.headers else None
                if error.code >= 500 and attempt == 1:
                    time.sleep(self.retry_delay)
                    continue
                if error.code >= 500:
                    raise tasks.TaskFailure(
                        "Google's API returned a server error.",
                        code="youtube.server",
                        fix=SERVER_FIX,
                        detail=tasks.redact(f"{label}: HTTP {error.code}"),
                    ) from None
                raise self._failure(error.code, body, label) from None
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                if attempt == 1:
                    time.sleep(self.retry_delay)
                    continue
                reason = getattr(error, "reason", error)
                raise tasks.TaskFailure(
                    "Could not reach the YouTube API.",
                    code="youtube.network",
                    fix=NETWORK_FIX,
                    detail=tasks.redact(f"{label}: {type(error).__name__}: {reason}")[:500],
                ) from None

    def _failure(self, status: int, body: bytes, label: str) -> tasks.TaskFailure:
        payload = _parse_or_empty(body)
        error = payload.get("error") if isinstance(payload, dict) else None
        error = error if isinstance(error, dict) else {}
        reasons: list[str] = []
        for entry in error.get("errors") or []:
            if isinstance(entry, dict):
                reasons.append(str(entry.get("reason") or ""))
        for entry in error.get("details") or []:
            if isinstance(entry, dict):
                reasons.append(str(entry.get("reason") or ""))
        if error.get("status"):
            reasons.append(str(error["status"]))
        message = str(error.get("message") or "").strip()
        code, headline, fix = classify(status, reasons, message)
        detail = f"{label}: HTTP {status}"
        if reasons:
            detail += f" ({', '.join(reason for reason in dict.fromkeys(reasons) if reason)})"
        if message:
            detail += f" {message}"
        if code == "youtube.unknown" and body:
            detail += " " + body.decode("utf-8", "replace")[:500]
        return tasks.TaskFailure(
            headline or "The YouTube API request failed.",
            code=code,
            fix=fix,
            detail=tasks.redact(detail)[:4000],
        )

    def _get(self, endpoint: str, params: dict[str, str], *, label: str) -> dict[str, Any]:
        url = self._url(endpoint, params)
        stored = self.http.get(url)
        headers = {
            "X-goog-api-key": self.key,
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        if isinstance(stored, dict) and isinstance(stored.get("etag"), str) and stored["etag"]:
            headers["If-None-Match"] = stored["etag"]
        with self.job.step(label) as step:
            status, body_bytes, etag = self._send(url, headers, label)
            if status == 304:
                body = stored.get("body") if isinstance(stored, dict) else None
                if not isinstance(body, dict):
                    raise tasks.TaskFailure(
                        "Google answered 304 but the cached copy is missing.",
                        code="youtube.cacheMiss",
                        fix="Delete research/channel-audit/api/cache.json and run the refresh again.",
                        detail=label,
                    ) from None
                reused = True
            else:
                body = _parse_body(body_bytes, label)
                reused = False
                if isinstance(etag, str) and etag:
                    self.http[url] = {"etag": etag, "body": body}
            items = body.get("items")
            count = len(items) if isinstance(items, list) else 0
            step.note(f"{count} item(s)" + (" · 304, reused the cached body" if reused else ""))
        return body

    # -- the three calls ---------------------------------------------------
    def channel_info(self) -> dict[str, Any]:
        cached_id = str(self.cache.get("channel_id") or "").strip()
        params = {"part": "snippet,statistics,contentDetails", "fields": CHANNEL_FIELDS}
        if cached_id:
            params["id"] = cached_id
            label = "channels.list (id)"
        else:
            params["forHandle"] = channel_handle(self.root)
            label = f"channels.list ({params['forHandle']})"
        body = self._get("channels", params, label=label)
        items = body.get("items")
        first = items[0] if isinstance(items, list) and items else None
        if not isinstance(first, dict):
            raise tasks.TaskFailure(
                "The channel was not found.",
                code="youtube.channelNotFound",
                fix=CHANNEL_NOT_FOUND_FIX,
                detail=tasks.redact(f"{label}: channels.list returned no items"),
            )
        snippet = first.get("snippet") or {}
        stats = first.get("statistics") or {}
        uploads = ((first.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        if not isinstance(uploads, str) or not uploads:
            raise tasks.TaskFailure(
                "The channel has no uploads playlist.",
                code="youtube.unknown",
                fix=CHANNEL_NOT_FOUND_FIX,
                detail=tasks.redact(f"{label}: contentDetails.relatedPlaylists.uploads is missing"),
            )
        return {
            "id": str(first.get("id") or cached_id or ""),
            "title": str(snippet.get("title") or ""),
            "description": str(snippet.get("description") or ""),
            "subscribers": _int_or_none(stats.get("subscriberCount")),
            "views": _int_or_none(stats.get("viewCount")),
            "video_count": _int_or_none(stats.get("videoCount")),
            "uploads": uploads,
        }

    def upload_ids(self, playlist: str) -> list[str]:
        ids: list[str] = []
        token: str | None = None
        page = 0
        while True:
            page += 1
            params = {
                "part": "contentDetails",
                "maxResults": str(PAGE_SIZE),
                "playlistId": playlist,
                "fields": PLAYLIST_FIELDS,
            }
            if token:
                params["pageToken"] = token
            body = self._get("playlistItems", params, label=f"playlistItems.list (page {page})")
            for item in body.get("items") or []:
                if not isinstance(item, dict):
                    continue
                vid = (item.get("contentDetails") or {}).get("videoId")
                if isinstance(vid, str) and vid and vid not in ids:
                    ids.append(vid)
            token = body.get("nextPageToken") if isinstance(body.get("nextPageToken"), str) else None
            if not token:
                return ids

    def videos(self, ids: list[str]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for start in range(0, len(ids), ID_BATCH):
            chunk = ids[start:start + ID_BATCH]
            params = {
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(chunk),
                "maxResults": str(ID_BATCH),
                "fields": VIDEO_FIELDS,
            }
            body = self._get("videos", params, label=f"videos.list ({len(chunk)} ids)")
            for item in body.get("items") or []:
                row = _video_row(item)
                if row is not None:
                    rows.append(row)
        return rows

    # -- the files ---------------------------------------------------------
    def run(self) -> dict[str, Any]:
        channel = self.channel_info()
        uploads = self.upload_ids(channel["uploads"])
        rows = enrich(self.videos(uploads), self.moment.date())
        snapshot = self._write_outputs(channel, rows)
        self.cache = {
            "channel_id": channel["id"],
            "http": self.http,
            "last_success": self.moment.isoformat(),
        }
        _atomic_write(self.root / API_DIR / CACHE_FILE, json.dumps(self.cache, indent=1) + "\n")
        return {
            "ok": True,
            "at": self.moment.isoformat(),
            "videos": len(rows),
            "requests": self.requests,
            "quota_used_today": self.quota.today(),
            "snapshot": snapshot,
        }

    def _write_outputs(self, channel: dict[str, Any], rows: list[dict[str, Any]]) -> str:
        public = self.root / PUBLIC_DIR
        stamp = self.moment.astimezone(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
        snapshot_path = self.root / API_DIR / SNAPSHOT_DIR / f"{stamp}.json"
        snapshot = {
            "at": self.moment.astimezone(dt.UTC).isoformat(),
            "channel": {
                "id": channel["id"],
                "title": channel["title"],
                "subscribers": channel["subscribers"],
                "views": channel["views"],
                "video_count": channel["video_count"],
            },
            "videos": [
                {key: row.get(key) for key in SNAPSHOT_VIDEO_KEYS} for row in rows
            ],
        }
        _atomic_write(snapshot_path, _dump(snapshot))
        self._prune_snapshots()

        _atomic_write(public / "videos.json", _dump(rows))
        lines = [",".join(CSV_COLUMNS)]
        for row in rows:
            lines.append(",".join(_csv_cell(row.get(column)) for column in CSV_COLUMNS))
        _atomic_write(public / "videos.csv", "\n".join(lines) + "\n")

        url = channel_url(self.root)
        header = {
            "id": channel["id"],
            "channel": channel["title"],
            "title": channel["title"],
            "channel_follower_count": channel["subscribers"],
            "description": channel["description"],
            "channel_url": url,
            "webpage_url": url,
            "tags": [],
            "fetched": self.moment.isoformat(timespec="seconds"),
        }
        _atomic_write(public / "channel.json", _dump(header))
        return snapshot_path.relative_to(self.root).as_posix()

    def _prune_snapshots(self) -> None:
        folder = self.root / API_DIR / SNAPSHOT_DIR
        files = sorted(
            path for path in folder.glob("*.json") if SNAPSHOT_NAME_RE.match(path.name)
        )
        for path in files[:-KEEP_SNAPSHOTS]:
            path.unlink(missing_ok=True)


def _video_row(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    vid = str(item.get("id") or "").strip()
    if not vid:
        return None
    snippet = item.get("snippet") or {}
    stats = item.get("statistics") or {}
    duration = duration_seconds((item.get("contentDetails") or {}).get("duration"))
    tags = snippet.get("tags")
    return {
        "id": vid,
        "tab": "short" if duration is not None and duration <= SHORT_MAX_SECONDS else "long",
        "title": str(snippet.get("title") or ""),
        "upload_date": upload_date(snippet.get("publishedAt")),
        "duration": duration,
        "view_count": _int_or_none(stats.get("viewCount")),
        "like_count": _int_or_none(stats.get("likeCount")),
        "comment_count": _int_or_none(stats.get("commentCount")),
        "description": str(snippet.get("description") or ""),
        "tags": [str(tag) for tag in tags] if isinstance(tags, list) else [],
        "thumbnail": thumbnail_url(snippet),
        "webpage_url": f"https://www.youtube.com/watch?v={vid}",
    }


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).replace('"', '""')
    return f'"{text}"' if any(char in text for char in ',"\n\r') else text


def _parse_or_empty(body: bytes) -> Any:
    try:
        return json.loads(body.decode("utf-8", "replace") or "{}")
    except ValueError:
        return {}


def _parse_body(body: bytes, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(body.decode("utf-8", "replace") or "{}")
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        raise tasks.TaskFailure(
            "Google's API returned a body this tool cannot read.",
            code="youtube.unknown",
            fix=UNKNOWN_FIX,
            detail=tasks.redact(f"{label}: {body[:300].decode('utf-8', 'replace')}")[:500],
        )
    return payload


# --- the public calls ---------------------------------------------------------


def refresh(
    root: Path | str | None = None,
    *,
    force: bool = False,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Run one refresh. Raises `Cooldown` or `tasks.TaskFailure`; writes nothing on failure."""
    base = Path(root) if root is not None else ROOT_DEFAULT
    moment = _aware(now) or now_utc()
    cache = _load_object(base / API_DIR / CACHE_FILE)
    wait = cooldown_seconds(cache, moment)
    if wait and not force:
        raise Cooldown(wait)
    with tasks.task(TASK_TITLE, kind="script", root=base) as job:
        return Refresher(
            base,
            job,
            key=api_key(),
            base_url=api_base(),
            cache=cache,
            moment=moment,
        ).run()


def snapshot_files(root: Path | str | None = None) -> list[Path]:
    folder = Path(root or ROOT_DEFAULT) / API_DIR / SNAPSHOT_DIR
    return sorted(path for path in folder.glob("*.json") if SNAPSHOT_NAME_RE.match(path.name))


def quota_used_today(root: Path | str | None = None, *, now: dt.datetime | None = None) -> int:
    data = _load_object(Path(root or ROOT_DEFAULT) / API_DIR / QUOTA_FILE)
    days = data.get("days") if isinstance(data.get("days"), dict) else {}
    return _int_or_none(days.get(_pacific_date(_aware(now) or now_utc()))) or 0


def summary(root: Path | str | None = None, *, now: dt.datetime | None = None) -> dict[str, Any]:
    """What the files say: the latest snapshot, its age, the cooldown, today's quota
    use, the change since the previous snapshot, the channel totals, the upload rows
    and a short per-video view history. Reads files only; never a request, never a
    write."""
    base = Path(root) if root is not None else ROOT_DEFAULT
    moment = _aware(now) or now_utc()
    files = snapshot_files(base)
    latest = _load_object(files[-1]) if files else {}
    previous = _load_object(files[-2]) if len(files) > 1 else {}
    cache = _load_object(base / API_DIR / CACHE_FILE)

    age: int | None = None
    if files:
        try:
            age = max(0, int(moment.timestamp() - files[-1].stat().st_mtime))
        except OSError:
            age = None

    videos = [row for row in latest.get("videos") or [] if isinstance(row, dict)]
    earlier_videos = [row for row in previous.get("videos") or [] if isinstance(row, dict)]
    before = {
        str(row.get("id")): row.get("view_count")
        for row in earlier_videos
    }
    changes: dict[str, int] = {}
    for row in videos:
        vid = str(row.get("id") or "")
        now_views, then_views = row.get("view_count"), before.get(vid)
        if vid and isinstance(now_views, int) and isinstance(then_views, int):
            changes[vid] = now_views - then_views

    channel = latest.get("channel") if isinstance(latest.get("channel"), dict) else {}
    earlier = previous.get("channel") if isinstance(previous.get("channel"), dict) else {}

    history: dict[str, list[dict[str, Any]]] = {}
    for path in files[-HISTORY_POINTS:]:
        snapshot = _load_object(path)
        at = snapshot.get("at")
        for row in snapshot.get("videos") or []:
            if not isinstance(row, dict):
                continue
            views = row.get("view_count")
            vid = str(row.get("id") or "")
            if vid and isinstance(views, int):
                history.setdefault(vid, []).append({"at": at, "views": views})

    return {
        "snapshot": files[-1].name if files else None,
        "at": latest.get("at"),
        "age_seconds": age,
        "next_refresh_in": cooldown_seconds(cache, moment),
        "quota_used_today": quota_used_today(base, now=moment),
        "videos": len(videos),
        "video_changes": changes,
        "subscriber_change": _delta(channel.get("subscribers"), earlier.get("subscribers")),
        "view_change": _delta(channel.get("views"), earlier.get("views")),
        "upload_change": _delta(channel.get("video_count"), earlier.get("video_count")),
        "channel": {
            "id": str(channel.get("id") or ""),
            "title": str(channel.get("title") or ""),
            "subscribers": channel.get("subscribers"),
            "views": channel.get("views"),
            "video_count": channel.get("video_count"),
        },
        # The rows drive the Channel tab; `previous_rows` lets it compare the Shorts.
        "rows": enrich(videos, moment.date()),
        "previous_rows": earlier_videos,
        "history": history,
    }


def _delta(new: Any, old: Any) -> int | None:
    return new - old if isinstance(new, int) and isinstance(old, int) else None


# --- CLI ----------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Refresh the channel's numbers with the YouTube Data API v3."
    )
    parser.add_argument("--root", default=None, help="project root (default: this repo)")
    parser.add_argument("--force", action="store_true", help="ignore the 15-minute cooldown")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)
    root = Path(args.root) if args.root else ROOT_DEFAULT
    try:
        result = refresh(root, force=args.force)
    except Cooldown as wait:
        print(tasks.redact(str(wait)))
        return 3
    except tasks.TaskFailure as failure:
        print(tasks.redact(failure.reason), file=sys.stderr)
        print(f"Fix: {tasks.redact(failure.fix)}", file=sys.stderr)
        if failure.detail:
            print(f"Detail: {tasks.redact(failure.detail)}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(
            f"{result['videos']} videos, {result['requests']} requests -> {result['snapshot']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
