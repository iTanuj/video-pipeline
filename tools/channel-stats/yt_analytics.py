#!/usr/bin/env python3
"""Owner-only YouTube Analytics through OAuth, with as few requests as possible.

The Data API key in `yt_api.py` cannot see retention, traffic sources or engaged
views: those need the owner's own grant. This tool connects once (installed-app
OAuth 2.0, PKCE, loopback redirect) and then asks nothing it does not need:

  1. one `reports.query` for every video's core metrics (2026-01-01 to today),
  2. one `reports.query` for the channel's traffic sources,
  3. one `reports.query` for views per day over the last 14 days, which is where
     `data_through` comes from,
  4. one retention query per video that lacks a fresh cached curve (max 10).

The first refresh probes what this channel actually returns - `engagedViews`,
`shares`, impressions and click-through are not offered everywhere - and stores
that in `research/channel-audit/analytics/capabilities.json`. Later refreshes ask
only for the metrics the probe marked available. A metric that is not available is
reported as unavailable, never filled with a made-up zero.

A 5xx while probing says nothing about a metric's name: it is retried once, then
recorded as unknown (`"available": null`) so a later refresh can find out. Only a
4xx that calls the metric unknown or unsupported marks a group unavailable.

    .venv/bin/studio yt-auth                  # connect the channel (recorded in Tasks)
    .venv/bin/studio yt-auth --status
    .venv/bin/studio yt-auth --disconnect
    .venv/bin/studio channel-analytics        # refresh (6-hour cooldown)
    .venv/bin/studio channel-analytics --force
    .venv/bin/studio channel-analytics --probe

The client secret lives in `~/.config/levertheory/client_secret.json`; the token in
`~/.config/levertheory/yt_token.json` (0600, parent 0700). Neither is ever printed,
logged or stored anywhere else, and `redact` scrubs Google token shapes from every
error string on the way out.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import math
import os
import re
import secrets
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT_DEFAULT = Path(__file__).resolve().parents[2]
if str(ROOT_DEFAULT) not in sys.path:  # loaded by path, like `studio.cli` does
    sys.path.insert(0, str(ROOT_DEFAULT))

from studio import tasks  # noqa: E402  (needs the path bootstrap above)

SCOPES: tuple[str, ...] = (
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
)

AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
ANALYTICS_BASE = "https://youtubeanalytics.googleapis.com/v2"
DATA_BASE = "https://www.googleapis.com/youtube/v3"

ANALYTICS_DIR = Path("research") / "channel-audit" / "analytics"
RETENTION_DIR = "retention"
DAILY_DIR = "daily"
LATEST_FILE = "latest.json"
CAPABILITIES_FILE = "capabilities.json"
API_CACHE = Path("research") / "channel-audit" / "api" / "cache.json"
SNAPSHOT_DIR_API = Path("research") / "channel-audit" / "api" / "snapshots"

CLIENT_FILE = "client_secret.json"
TOKEN_FILE = "yt_token.json"

COOLDOWN_SECONDS = 6 * 60 * 60
RETENTION_TTL_SECONDS = 7 * 24 * 60 * 60
EMPTY_RETENTION_TTL_SECONDS = 2 * 24 * 60 * 60
MAX_RETENTION_PER_RUN = 10
KEEP_DAILY = 100
START_DATE = "2026-01-01"
TIMEOUT = 20.0
CALLBACK_TIMEOUT = 300.0
RETRY_DELAY = 2.0
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")
DAILY_NAME_RE = re.compile(r"^\d{8}T\d{6}Z\.json$")
USER_AGENT = "channel-stats/1.0 (yt_analytics)"
TASK_TITLE = "Refresh YouTube analytics"
AUTH_TASK_TITLE = "Connect YouTube Analytics"

CORE_METRICS: tuple[str, ...] = (
    "views",
    "estimatedMinutesWatched",
    "averageViewDuration",
    "averageViewPercentage",
    "subscribersGained",
    "subscribersLost",
    "likes",
    "comments",
)

# --- failures -----------------------------------------------------------------


CLIENT_SECRET_FIX = (
    "Create an OAuth client of type Desktop app in Google Cloud Console > APIs & "
    "Services > Credentials, download the JSON, and save it at "
    "~/.config/levertheory/client_secret.json."
)
CONNECT_HOW = (
    "press Connect YouTube Analytics in the Channel tab "
    "(or run `.venv/bin/studio yt-auth`)"
)
NOT_CONNECTED_FIX = f"Connect the channel: {CONNECT_HOW}."
REAUTH_FIX = (
    f"Reconnect the channel: {CONNECT_HOW}. "
    'Apps left in "Testing" on the consent screen expire after 7 days, which causes this.'
)
ACCESS_DENIED_FIX = (
    "Add the Google account as a test user on the OAuth consent screen, then connect again."
)
ANALYTICS_NOT_ENABLED_FIX = (
    "Enable the YouTube Analytics API: "
    "https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com"
)
QUOTA_FIX = "The daily quota is used up. Wait for midnight Pacific, then refresh again."
FORBIDDEN_FIX = (
    "This account is not allowed to read the channel's analytics. Check that it is an "
    "owner or manager of the channel."
)
WRONG_CHANNEL_FIX = (
    "Connect the channel that config/channel.yaml names: run "
    "`.venv/bin/studio yt-auth --disconnect`, then "
    f"{CONNECT_HOW} and pick the right account."
)
AUTH_TIMEOUT_FIX = (
    "Press Connect YouTube Analytics again and finish the page in the browser. If Google "
    "showed an error page instead: Error 403 access_denied means your account is not a "
    "test user (add it on the consent screen, or publish the app); pick the account and "
    "channel that own the videos."
)
NETWORK_FIX = "Check the internet connection, then run the refresh again."
UNKNOWN_FIX = "Read the detail, fix the cause, then run the refresh again."

ERROR_HEADLINES: dict[str, str] = {
    "youtube.noClientSecret": "No OAuth client secret was found.",
    "youtube.notConnected": "The channel is not connected.",
    "youtube.reauth": "The saved authorization is no longer valid.",
    "youtube.accessDenied": "Google refused access for this account.",
    "youtube.analyticsNotEnabled": "The YouTube Analytics API is not enabled for this project.",
    "youtube.quotaExceeded": "The YouTube API quota for today is used up.",
    "youtube.forbidden": "Google forbade this analytics request.",
    "youtube.wrongChannel": "The connected account does not own this channel.",
    "youtube.authTimeout": "Google never sent an approval back within 5 minutes.",
    "youtube.network": "Could not reach Google.",
    "youtube.unknown": "The YouTube Analytics request failed.",
}

_FAILURE_FIXES: dict[str, str] = {
    "youtube.noClientSecret": CLIENT_SECRET_FIX,
    "youtube.notConnected": NOT_CONNECTED_FIX,
    "youtube.reauth": REAUTH_FIX,
    "youtube.accessDenied": ACCESS_DENIED_FIX,
    "youtube.analyticsNotEnabled": ANALYTICS_NOT_ENABLED_FIX,
    "youtube.quotaExceeded": QUOTA_FIX,
    "youtube.forbidden": FORBIDDEN_FIX,
    "youtube.wrongChannel": WRONG_CHANNEL_FIX,
    "youtube.authTimeout": AUTH_TIMEOUT_FIX,
    "youtube.network": NETWORK_FIX,
    "youtube.unknown": UNKNOWN_FIX,
}


def failure(code: str, detail: str = "") -> tasks.TaskFailure:
    """A TaskFailure with the standard headline and fix for `code`."""
    return tasks.TaskFailure(
        ERROR_HEADLINES.get(code, ERROR_HEADLINES["youtube.unknown"]),
        code=code,
        fix=_FAILURE_FIXES.get(code, UNKNOWN_FIX),
        detail=redact(detail)[:4000],
    )


class Cooldown(Exception):
    """A refresh was asked for inside the 6-hour cooldown. No request was sent."""

    def __init__(self, seconds: int) -> None:
        self.seconds = max(0, int(seconds))
        self.minutes = max(1, int(math.ceil(self.seconds / 60)))
        super().__init__(f"Next refresh in {self.minutes} min")


# --- redaction ----------------------------------------------------------------

_ACCESS_TOKEN_RE = re.compile(r"ya29\.[A-Za-z0-9_\-\.]+")
_REFRESH_TOKEN_RE = re.compile(r"1//[A-Za-z0-9_\-\.]+")
_CLIENT_SECRET_RE = re.compile(r"GOCSPX-[A-Za-z0-9_\-]+")


def redact(text: Any) -> str:
    """`tasks.redact` plus Google's token shapes (access, refresh, client secret)."""
    cleaned = tasks.redact(text if isinstance(text, str) else str(text or ""))
    cleaned = _ACCESS_TOKEN_RE.sub("<redacted>", cleaned)
    cleaned = _REFRESH_TOKEN_RE.sub("<redacted>", cleaned)
    return _CLIENT_SECRET_RE.sub("<redacted>", cleaned)


# --- paths and time -----------------------------------------------------------


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def _aware(moment: dt.datetime | None) -> dt.datetime:
    if moment is None:
        return now_utc()
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=dt.UTC)


def oauth_dir() -> Path:
    raw = (os.environ.get("YT_OAUTH_DIR") or "").strip()
    return Path(raw) if raw else Path.home() / ".config" / "levertheory"


def client_secret_path() -> Path:
    return oauth_dir() / CLIENT_FILE


def token_path() -> Path:
    return oauth_dir() / TOKEN_FILE


def _endpoint(name: str, default: str) -> str:
    """The default endpoint, or `YT_*_BASE` when it points at this machine."""
    raw = (os.environ.get(name) or "").strip().rstrip("/")
    if not raw:
        return default
    host = urllib.parse.urlsplit(raw).hostname
    if host not in ("127.0.0.1", "localhost"):
        raise tasks.TaskFailure(
            f"{name} points at a host that is not this machine.",
            code="youtube.unknown",
            fix=f"Unset {name}, or point it at 127.0.0.1 (tests only).",
            detail=redact(f"{name}={raw}"),
        )
    return raw


def auth_base() -> str:
    return _endpoint("YT_OAUTH_BASE", AUTH_ENDPOINT)


def token_base() -> str:
    base = _endpoint("YT_OAUTH_BASE", TOKEN_ENDPOINT)
    return base if base.endswith("/token") else base + "/token"


def analytics_base() -> str:
    return _endpoint("YT_ANALYTICS_BASE", ANALYTICS_BASE)


def data_base() -> str:
    return _endpoint("YT_DATA_BASE", DATA_BASE)


# --- files --------------------------------------------------------------------

_private_dirs: set[Path] = set()


def _write_private(path: Path, text: str) -> None:
    """Atomic write, mode 0600, parent 0700 - for the token file only."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent not in _private_dirs:
        try:
            os.chmod(path.parent, 0o700)
        except OSError:
            pass
        _private_dirs.add(path.parent)
    handle, tmp = tempfile.mkstemp(dir=path.parent, prefix=".token-", suffix=".tmp")
    try:
        os.close(handle)
        os.unlink(tmp)
        descriptor = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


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


def _load_object(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


# --- the token store ----------------------------------------------------------


class TokenStore:
    """`yt_token.json`: the access token, the refresh token, the scopes and when it was saved.

    Nothing here is ever printed. The file is created 0600 in a 0700 folder.
    """

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path is not None else token_path()

    def read(self) -> dict[str, Any]:
        data = _load_object(self.path)
        return data if data.get("refresh_token") or data.get("access_token") else {}

    def present(self) -> bool:
        return self.path.is_file()

    def save(self, payload: dict[str, Any]) -> None:
        _write_private(self.path, _dump(payload, indent=1))

    def delete(self) -> bool:
        existed = self.path.is_file()
        self.path.unlink(missing_ok=True)
        return existed

    def scopes(self, data: dict[str, Any]) -> list[str]:
        raw = data.get("scopes")
        if isinstance(raw, list) and raw:
            return [str(item) for item in raw]
        text = data.get("scope")
        return [part for part in str(text or "").split() if part] if text else []

    def age_seconds(self, data: dict[str, Any], moment: dt.datetime | None = None) -> int | None:
        stamp = data.get("saved_at")
        if not isinstance(stamp, str) or not stamp:
            return None
        try:
            when = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        except ValueError:
            return None
        when = when if when.tzinfo is not None else when.replace(tzinfo=dt.UTC)
        return max(0, int((_aware(moment) - when).total_seconds()))


def read_client_secret() -> dict[str, Any]:
    """The installed-app block from the client secret file, or `youtube.noClientSecret`."""
    path = client_secret_path()
    if not path.is_file():
        raise failure("youtube.noClientSecret", f"no file at {path}")
    payload = _load_object(path)
    block = payload.get("installed") or payload.get("web")
    if not isinstance(block, dict):
        raise failure("youtube.noClientSecret", f"{path} has no `installed` block")
    if not block.get("client_id") or not block.get("client_secret"):
        raise failure("youtube.noClientSecret", f"{path} lacks client_id or client_secret")
    return block


def status(root: Path | str | None = None, *, moment: dt.datetime | None = None) -> dict[str, Any]:
    """Connected state from the files only: no request, no write, no secret."""
    base = Path(root) if root is not None else ROOT_DEFAULT
    store = TokenStore()
    data = store.read()
    latest = _load_object(base / ANALYTICS_DIR / LATEST_FILE)
    return {
        "client_secret_present": client_secret_path().is_file(),
        "connected": bool(data.get("refresh_token")),
        "scopes": store.scopes(data),
        "token_age": store.age_seconds(data, moment),
        "latest_at": latest.get("at"),
        "data_through": latest.get("data_through"),
        "next_refresh_in": cooldown_seconds(latest, moment),
        "videos": len(latest.get("videos") or {}),
    }


def cooldown_seconds(latest: dict[str, Any], moment: dt.datetime | None = None) -> int:
    """Seconds until the next refresh is allowed; 0 when it is allowed now."""
    stamp = latest.get("at")
    if not isinstance(stamp, str) or not stamp:
        return 0
    try:
        when = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return 0
    when = when if when.tzinfo is not None else when.replace(tzinfo=dt.UTC)
    elapsed = (_aware(moment) - when).total_seconds()
    if elapsed >= COOLDOWN_SECONDS:
        return 0
    return int(math.ceil(COOLDOWN_SECONDS - elapsed))


# --- HTTP ---------------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: the Authorization header must not reach another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _post_json(url: str, fields: dict[str, str], label: str) -> dict[str, Any]:
    """One form POST (the token endpoint). Never follows a redirect."""
    body = urllib.parse.urlencode(fields).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    return _send_json(request, label, form=True)


def _get_json(url: str, headers: dict[str, str], label: str) -> dict[str, Any]:
    request = urllib.request.Request(url, headers=headers, method="GET")
    return _send_json(request, label, form=False)


def _send_json(
    request: urllib.request.Request, label: str, *, form: bool, retries: int = 1
) -> dict[str, Any]:
    """Send one request, retried once on a network error. Every failure is classified."""
    attempt = 0
    while True:
        attempt += 1
        try:
            with _OPENER.open(request, timeout=TIMEOUT) as response:  # noqa: S310
                return _parse_payload(response.read(), label)
        except urllib.error.HTTPError as error:
            body = error.read() if hasattr(error, "read") else b""
            if error.code >= 500 and attempt <= retries:
                time.sleep(RETRY_DELAY)
                continue
            raise _http_failure(error.code, body, label, form=form) from None
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            if attempt <= retries:
                time.sleep(RETRY_DELAY)
                continue
            reason = getattr(error, "reason", error)
            raise failure(
                "youtube.network", f"{label}: {type(error).__name__}: {reason}"
            ) from None


def _parse_payload(body: bytes, label: str) -> dict[str, Any]:
    text = body.decode("utf-8", "replace")
    try:
        payload = json.loads(text or "{}")
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        raise failure("youtube.unknown", f"{label}: unreadable body {text[:300]}")
    return payload


def _reasons(payload: dict[str, Any]) -> tuple[list[str], str]:
    error = payload.get("error")
    if isinstance(error, str):  # the token endpoint's `{"error": "invalid_grant"}`
        return [error], str(payload.get("error_description") or "")
    error = error if isinstance(error, dict) else {}
    found: list[str] = []
    for entry in error.get("errors") or []:
        if isinstance(entry, dict):
            found.append(str(entry.get("reason") or ""))
    for entry in error.get("details") or []:
        if isinstance(entry, dict):
            found.append(str(entry.get("reason") or ""))
    if error.get("status"):
        found.append(str(error["status"]))
    return found, str(error.get("message") or payload.get("error_description") or "")


_TOKEN_CODES = {
    "invalid_grant": "youtube.reauth",
    "invalid_client": "youtube.reauth",
    "unauthorized_client": "youtube.reauth",
    "access_denied": "youtube.accessDenied",
}


def _http_failure(status: int, body: bytes, label: str, *, form: bool) -> tasks.TaskFailure:
    """Map one failed response to a TaskFailure with the plain reason and the fix."""
    payload: dict[str, Any] = {}
    try:
        loaded = json.loads(body.decode("utf-8", "replace") or "{}")
        payload = loaded if isinstance(loaded, dict) else {}
    except ValueError:
        payload = {}
    reasons, message = _reasons(payload)
    lowered = [reason.strip().lower() for reason in reasons if reason.strip()]
    spoken = f"{message} {' '.join(lowered)}".lower()
    detail = f"{label}: HTTP {status}"
    if reasons:
        detail += f" ({', '.join(dict.fromkeys(reason for reason in reasons if reason))})"
    if message:
        detail += f" {message}"
    if not reasons and not message:
        detail += f" {body.decode('utf-8', 'replace')[:200].strip()}"

    if form:
        for reason in lowered:
            if reason in _TOKEN_CODES:
                return failure(_TOKEN_CODES[reason], detail)
        if "invalid_grant" in spoken or "expired or revoked" in spoken:
            return failure("youtube.reauth", detail)
        return failure("youtube.unknown", detail)

    if "quota" in spoken or "ratelimitexceeded" in spoken or "dailylimitexceeded" in spoken:
        return failure("youtube.quotaExceeded", detail)
    if status == 401 or "invalid_grant" in spoken or "invalid credentials" in spoken:
        return failure("youtube.reauth", detail)
    if (
        "accessnotconfigured" in spoken
        or "service_disabled" in spoken
        or "has not been used in project" in spoken
        or "is disabled" in spoken
    ):
        return failure("youtube.analyticsNotEnabled", detail)
    if "insufficientpermissions" in spoken or "insufficient permission" in spoken:
        return failure("youtube.forbidden", detail)
    if status == 403:
        return failure("youtube.forbidden", detail)
    return failure("youtube.unknown", detail)


# --- PKCE and the loopback callback -------------------------------------------


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def pkce_verifier() -> str:
    """A PKCE code verifier: 64 random bytes, base64url, 86 characters."""
    return _b64url(secrets.token_bytes(64))


def pkce_challenge(verifier: str) -> str:
    """S256 challenge for `verifier`."""
    return _b64url(hashlib.sha256(verifier.encode("ascii")).digest())


def random_state() -> str:
    return _b64url(secrets.token_bytes(32))


def authorization_url(client_id: str, redirect_uri: str, state: str, challenge: str) -> str:
    query = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "access_type": "offline",
            "prompt": "consent",
        }
    )
    return f"{auth_base()}?{query}"


CLOSE_PAGE = (
    "<!doctype html><html><head><meta charset='utf-8'><title>Connected</title></head>"
    "<body style='font-family:system-ui;padding:3rem;max-width:32rem'>"
    "<h1 style='font-size:1.25rem'>Connected.</h1>"
    "<p>You can close this tab and return to the terminal.</p></body></html>"
)
REFUSED_PAGE = (
    "<!doctype html><html><head><meta charset='utf-8'><title>Not connected</title></head>"
    "<body style='font-family:system-ui;padding:3rem;max-width:32rem'>"
    "<h1 style='font-size:1.25rem'>Not connected.</h1>"
    "<p>Close this tab and run the connect command again.</p></body></html>"
)


class CallbackServer:
    """A one-shot HTTP server on 127.0.0.1:0 that captures the OAuth redirect."""

    def __init__(self) -> None:
        self.result: dict[str, str] = {}
        self.done = threading.Event()

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args: Any) -> None:  # keep the output clean
                return

            def do_GET(self) -> None:  # noqa: N802 - http.server names it
                parsed = urllib.parse.urlsplit(self.path)
                query = dict(urllib.parse.parse_qsl(parsed.query))
                owner: CallbackServer = self.server.owner  # type: ignore[attr-defined]
                if not owner.done.is_set():
                    owner.result = {str(key): str(value) for key, value in query.items()}
                    owner.done.set()
                ok = bool(query.get("code")) and not query.get("error")
                body = (CLOSE_PAGE if ok else REFUSED_PAGE).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.http.owner = self  # type: ignore[attr-defined]
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()

    @property
    def port(self) -> int:
        return int(self.http.server_address[1])

    @property
    def redirect_uri(self) -> str:
        return f"http://127.0.0.1:{self.port}/callback"

    def wait(self, timeout: float) -> dict[str, str]:
        self.done.wait(timeout)
        return self.result

    def close(self) -> None:
        self.http.shutdown()
        self.http.server_close()


def exchange_code(
    client: dict[str, Any], code: str, verifier: str, redirect_uri: str
) -> dict[str, Any]:
    """Swap an authorization code for tokens (one POST to the token endpoint)."""
    payload = _post_json(
        token_base(),
        {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": str(client.get("client_id") or ""),
            "client_secret": str(client.get("client_secret") or ""),
            "code_verifier": verifier,
        },
        "oauth token exchange",
    )
    if not payload.get("access_token"):
        raise failure("youtube.unknown", "the token endpoint returned no access_token")
    return payload


def _token_record(payload: dict[str, Any], previous: dict[str, Any], moment: dt.datetime) -> dict[str, Any]:
    """The file record for a token response, keeping an older refresh token when needed."""
    refresh = str(payload.get("refresh_token") or "").strip()
    if not refresh:
        refresh = str(previous.get("refresh_token") or "").strip()
    expires_in = payload.get("expires_in")
    try:
        seconds = int(expires_in)
    except (TypeError, ValueError):
        seconds = 3600
    scopes = [part for part in str(payload.get("scope") or "").split() if part]
    return {
        "access_token": str(payload.get("access_token") or ""),
        "refresh_token": refresh,
        "token_type": str(payload.get("token_type") or "Bearer"),
        "expires_at": (moment + dt.timedelta(seconds=max(0, seconds))).isoformat(),
        "scopes": scopes or list(SCOPES),
        "saved_at": moment.isoformat(),
    }


def connected_channel_id(token: str) -> str:
    """`channels.list?mine=true&part=id`: the channel this token can read, or ""."""
    url = f"{data_base()}/channels?{urllib.parse.urlencode({'mine': 'true', 'part': 'id'})}"
    body = _get_json(
        url,
        {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
        "channels.list",
    )
    items = body.get("items")
    first = items[0] if isinstance(items, list) and items else None
    return str((first or {}).get("id") or "") if isinstance(first, dict) else ""


def auth(
    root: Path | str | None = None,
    *,
    moment: dt.datetime | None = None,
    timeout: float = CALLBACK_TIMEOUT,
    on_url: Any = None,
) -> dict[str, Any]:
    """Connect the channel: PKCE, a loopback callback, one code exchange.

    The run is recorded as "Connect YouTube Analytics" in the Tasks tab, so a sign-in
    that times out or is refused leaves its reason and fix there. `on_url(url)` is
    called with the consent URL right after the browser opens, so a test can play the
    browser without one. The URL, the state, the code and the tokens are never written
    into the task.
    """
    base = Path(root) if root is not None else ROOT_DEFAULT
    clock = _aware(moment)
    with tasks.task(AUTH_TASK_TITLE, kind="script", root=base) as job:
        with job.step("Open the Google sign-in page") as step:
            client = read_client_secret()
            verifier = pkce_verifier()
            state = random_state()
            server = CallbackServer()
            try:
                url = authorization_url(
                    str(client.get("client_id") or ""),
                    server.redirect_uri,
                    state,
                    pkce_challenge(verifier),
                )
                print(url)
                try:
                    webbrowser.open(url)
                except Exception:  # a headless machine: the printed URL is enough  # noqa: BLE001
                    pass
                if on_url is not None:
                    on_url(url)
            except BaseException:
                server.close()
                raise
            step.note("the consent page is open; its address is printed in the terminal")

        with job.step("Wait for your approval (5 minutes)") as step:
            step.note(f"waiting up to {int(timeout)} s for the callback on 127.0.0.1")
            try:
                captured = server.wait(timeout)
            finally:
                server.close()
            if not captured:
                raise failure("youtube.authTimeout", f"no callback within {int(timeout)} s")
            step.note("Google sent the approval back")

        if captured.get("error"):
            raise failure(
                "youtube.accessDenied",
                f"Google returned {captured.get('error')} {captured.get('error_description') or ''}",
            )
        if secrets.compare_digest(str(captured.get("state") or ""), state) is False:
            raise tasks.TaskFailure(
                "The callback state did not match this request, so the authorization was refused.",
                code="youtube.unknown",
                fix=(
                    f"Run it again ({CONNECT_HOW}) and approve the request in the same browser."
                ),
                detail="oauth state mismatch",
            )
        code = str(captured.get("code") or "")
        if not code:
            raise failure("youtube.unknown", "the callback carried no authorization code")

        with job.step("Exchange the code and save the token") as step:
            store = TokenStore()
            previous = store.read()
            payload = exchange_code(client, code, verifier, server.redirect_uri)
            record = _token_record(payload, previous, clock)
            store.save(record)
            step.note(f"token saved to {store.path.name}")

        with job.step("Check it is the right channel") as step:
            expected = _expected_channel(base)
            try:
                actual = connected_channel_id(str(record["access_token"]))
            except tasks.TaskFailure as problem:
                step.note(f"could not confirm the channel now: {redact(problem.reason)}")
            else:
                if expected and actual != expected:
                    TokenStore().delete()
                    raise failure(
                        "youtube.wrongChannel",
                        f"connected channel {actual or '(none)'} is not {expected}",
                    )
                step.note(f"channel {actual or '(none)'}")

    return {
        "ok": True,
        "connected": True,
        "scopes": record["scopes"],
        "client_secret": str(client_secret_path()),
        "token": str(store.path),
    }


def refresh_access_token(moment: dt.datetime | None = None) -> dict[str, Any]:
    """A valid access token record, refreshed when it is about to expire."""
    clock = _aware(moment)
    store = TokenStore()
    data = store.read()
    if not data.get("refresh_token"):
        raise failure("youtube.notConnected", "the token file has no refresh token")
    expires_at = data.get("expires_at")
    fresh = False
    if isinstance(expires_at, str) and expires_at:
        try:
            when = dt.datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        except ValueError:
            when = clock
        when = when if when.tzinfo is not None else when.replace(tzinfo=dt.UTC)
        fresh = when - clock > dt.timedelta(seconds=60) and bool(data.get("access_token"))
    if fresh:
        return data
    client = read_client_secret()
    payload = _post_json(
        token_base(),
        {
            "grant_type": "refresh_token",
            "refresh_token": str(data.get("refresh_token")),
            "client_id": str(client.get("client_id") or ""),
            "client_secret": str(client.get("client_secret") or ""),
        },
        "oauth token refresh",
    )
    if not payload.get("access_token"):
        raise failure("youtube.reauth", "the token refresh returned no access_token")
    record = _token_record(payload, data, clock)
    store.save(record)
    return record


def access_token(moment: dt.datetime | None = None) -> str:
    return str(refresh_access_token(moment).get("access_token") or "")


# --- the analytics client -----------------------------------------------------


class Analytics:
    """One refresh's worth of requests: a token, a base URL, a task to report into."""

    def __init__(
        self,
        root: Path,
        job: Any,
        *,
        token: str,
        base_url: str | None = None,
        data_url: str | None = None,
    ) -> None:
        self.root = Path(root)
        self.job = job
        self.token = token
        self.base_url = (base_url or analytics_base()).rstrip("/")
        self.data_url = (data_url or data_base()).rstrip("/")
        self.requests = 0

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }

    def query(self, params: dict[str, str], *, label: str) -> dict[str, Any]:
        url = f"{self.base_url}/reports?{urllib.parse.urlencode(params)}"
        with self.job.step(label) as step:
            self.requests += 1
            body = _get_json(url, self._headers(), label)
            rows = body.get("rows")
            count = len(rows) if isinstance(rows, list) else 0
            column_headers = _headers_of(body)
            step.note(f"{count} row(s) · {', '.join(column_headers) or 'no columns'}")
        return body

    def channel_id(self) -> str:
        """`channels.list?mine=true&part=id` - one request, the owner's own channel."""
        url = f"{self.data_url}/channels?{urllib.parse.urlencode({'mine': 'true', 'part': 'id'})}"
        with self.job.step("channels.list (mine)") as step:
            self.requests += 1
            body = _get_json(url, self._headers(), "channels.list")
            items = body.get("items")
            first = items[0] if isinstance(items, list) and items else None
            channel = str((first or {}).get("id") or "") if isinstance(first, dict) else ""
            step.note(f"channel {channel or '(none)'}")
        if not channel:
            TokenStore().delete()
            raise failure("youtube.wrongChannel", "channels.list?mine=true returned no channel")
        return channel


def _headers_of(body: dict[str, Any]) -> list[str]:
    block = body.get("columnHeaders")
    if not isinstance(block, list):
        return []
    return [str(entry.get("name") or "") for entry in block if isinstance(entry, dict)]


def _rows_of(body: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """`reports.query` -> {column name: value} per row, keyed by columnHeaders order.

    A video id becomes a filename, so a row whose id is not the right shape is dropped
    here rather than trusted downstream.
    """
    names = _headers_of(body)
    rows = body.get("rows")
    if not isinstance(rows, list):
        return {}
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, list) or len(row) != len(names):
            continue
        record = {name: row[index] for index, name in enumerate(names)}
        key = str(record.get("video") or "")
        if key and VIDEO_ID_RE.match(key):
            out[key] = record
    return out


# --- the probe ----------------------------------------------------------------

PROBE_GROUPS: tuple[tuple[str, dict[str, str]], ...] = (
    ("core", {"metrics": ",".join(CORE_METRICS)}),
    ("engagedViews", {"metrics": "engagedViews"}),
    ("shares", {"metrics": "shares"}),
    (
        "impressions",
        {
            "metrics": "impressions,impressionsClickThroughRate,impressionsCtr",
            "dimensions": "video",
        },
    ),
    ("trafficSources", {"metrics": "views,estimatedMinutesWatched", "dimensions": "insightTrafficSourceType"}),
)

RETENTION_METRIC = "audienceWatchRatio"
RETENTION_DIMENSION = "elapsedVideoTimeRatio"


def probe(
    root: Path | str | None = None,
    *,
    moment: dt.datetime | None = None,
    analytics: Analytics | None = None,
) -> dict[str, Any]:
    """Ask the live API which metric groups it returns for this channel.

    One small query per group. A group refused by name is recorded as unavailable with
    Google's own message; a 5xx after its retry is recorded as unknown (`available: null`),
    because a server error says nothing about the metric. `analytics` lets a refresh probe
    inside its own task; without it this opens a task of its own.
    """
    base = Path(root) if root is not None else ROOT_DEFAULT
    clock = _aware(moment)
    if analytics is not None:
        return _probe_into(base, clock, analytics)
    with tasks.task("Probe YouTube analytics", kind="script", root=base) as job:
        client = analytics or Analytics(base, job, token=access_token(clock))
        return _probe_into(base, clock, client)


def _probe_into(base: Path, clock: dt.datetime, client: Analytics) -> dict[str, Any]:
    collected: dict[str, Any] = {}
    video_ids = _recent_video_ids(base)
    for name, params in PROBE_GROUPS:
        query = {
            "ids": "channel==MINE",
            "startDate": START_DATE,
            "endDate": clock.date().isoformat(),
            "maxResults": "1",
            **params,
        }
        collected[name] = _attempt(client, query, name)
    retained = _probe_retention(client, clock, video_ids)
    collected["retention"] = retained
    probed_video = retained.get("probed_video") or (video_ids[0] if video_ids else None)
    # A group recorded as unknown (a 5xx, not a bad name) is not counted as available.
    available = [name for name, row in collected.items() if row.get("available") is True]
    report = {
        "at": clock.isoformat(),
        "probed_video": probed_video,
        "available": available,
        "groups": collected,
    }
    _atomic_write(base / ANALYTICS_DIR / CAPABILITIES_FILE, _dump(report, indent=1))
    return report


def _recent_video_ids(base: Path) -> list[str]:
    """Up to five real video ids from the Data API snapshot, or from its ETag cache.

    Probe retention on a video that exists: an invented id makes Google answer with
    an error that says nothing about the metric.
    """
    found: list[str] = []
    for path in sorted((base / SNAPSHOT_DIR_API).glob("*.json"), reverse=True):
        for row in _load_object(path).get("videos") or []:
            if isinstance(row, dict) and VIDEO_ID_RE.match(str(row.get("id") or "")):
                found.append(str(row["id"]))
        if found:
            break
    if not found:
        cached = _load_object(base / API_CACHE).get("http")
        for entry in (cached or {}).values() if isinstance(cached, dict) else []:
            body = entry.get("body") if isinstance(entry, dict) else None
            for item in (body or {}).get("items") or []:
                if isinstance(item, dict) and VIDEO_ID_RE.match(str(item.get("id") or "")):
                    found.append(str(item["id"]))
    return list(dict.fromkeys(found))[:5]


def _probe_retention(
    client: Analytics, clock: dt.datetime, video_ids: list[str]
) -> dict[str, Any]:
    """Probe retention on the newest video, then up to two others if it could not answer.

    A curve is per-video data, so one video that answers with a 5xx proves nothing about
    the metric. The other videos get their turn, and only their answers decide.
    """
    if not video_ids:
        return {"available": False, "metrics": [], "error": "no video to probe retention on"}
    tried: list[str] = []
    unknown: dict[str, Any] = {}
    for video_id in video_ids[:3]:
        tried.append(video_id)
        row = _attempt(
            client,
            {
                "ids": "channel==MINE",
                "startDate": START_DATE,
                "endDate": clock.date().isoformat(),
                "metrics": RETENTION_METRIC,
                "dimensions": RETENTION_DIMENSION,
                "filters": f"video=={video_id}",
                "maxResults": "200",  # Google answers HTTP 500 when a retention report is capped small
            },
            "retention",
        )
        row["probed_video"] = video_id
        if row.get("available") is not None:
            return row
        unknown = row
    result = dict(unknown)
    result["tried_videos"] = tried
    result["error"] = (
        f"{unknown.get('error') or 'no answer'} "
        f"(tried {len(tried)} video(s); unknown, not unavailable)"
    )
    return result


def _attempt(client: Analytics, params: dict[str, str], name: str) -> dict[str, Any]:
    """One probe query -> {available, metrics, error}. A failure is data, not a crash.

    Google rejects a whole query when one metric name is unknown, so a failed group
    is retried metric by metric: whatever Google does return is kept, the rest is
    recorded with Google's own message. `available` is true, false, or null when a
    server error left the answer unknown: a 5xx never means "Google does not offer it".
    """
    wanted = [part for part in str(params.get("metrics") or "").split(",") if part]
    try:
        body = client.query(params, label=f"probe: {name}")
    except tasks.TaskFailure as error:
        if error.code in _FATAL_PROBE_CODES:
            raise
        message = redact(error.detail or error.reason)
        if _is_unknown_answer(error):
            return {
                "available": None,
                "metrics": [],
                "missing": wanted,
                "error": message,
            }
        if len(wanted) <= 1:
            return {"available": False, "metrics": [], "missing": wanted, "error": message}
        found: list[str] = []
        refused: list[str] = []
        unknown: list[str] = []
        for metric in wanted:
            single = {**params, "metrics": metric}
            try:
                single_body = client.query(single, label=f"probe: {name} ({metric})")
            except tasks.TaskFailure as one:
                if one.code in _FATAL_PROBE_CODES:
                    raise
                if _is_unknown_answer(one):
                    unknown.append(metric)
                else:
                    refused.append(metric)
                continue
            if metric in _headers_of(single_body):
                found.append(metric)
        if not found and unknown:
            # Nothing was refused by name: the server just failed. The answer is unknown.
            return {"available": None, "metrics": [], "missing": wanted, "error": message}
        return {
            "available": bool(found),
            "metrics": found,
            "missing": [metric for metric in wanted if metric not in found],
            "refused": refused,
            "error": message if not found else "",
        }
    present = [metric for metric in wanted if metric in _headers_of(body)]
    return {
        "available": bool(present),
        "metrics": present,
        "missing": [metric for metric in wanted if metric not in present],
        "rows": len(body.get("rows") or []),
        "error": "" if present else "Google returned no column for these metrics",
    }


def _is_unknown_answer(error: tasks.TaskFailure) -> bool:
    """A 5xx (after the retry) says nothing about the metric: the probe answer is unknown."""
    detail = f"{error.detail} {error.reason}".lower()
    if "quota" in detail or "429" in detail:
        return False
    return bool(re.search(r"\bhttp 5\d\d\b", detail)) or "internalerror" in detail


_FATAL_PROBE_CODES = frozenset(
    {
        "youtube.network",
        "youtube.reauth",
        "youtube.notConnected",
        "youtube.noClientSecret",
        "youtube.quotaExceeded",
        "youtube.analyticsNotEnabled",
        "youtube.wrongChannel",
        "youtube.accessDenied",
        "youtube.authTimeout",
    }
)


def capabilities(root: Path | str | None = None) -> dict[str, Any]:
    return _load_object(Path(root or ROOT_DEFAULT) / ANALYTICS_DIR / CAPABILITIES_FILE)


def available_metrics(root: Path | str | None = None) -> list[str]:
    """The video metrics the probe marked available, in a stable order."""
    report = capabilities(root)
    groups = report.get("groups") if isinstance(report.get("groups"), dict) else {}
    found: list[str] = []
    for name in ("core", "engagedViews", "shares", "impressions"):
        row = groups.get(name) if isinstance(groups.get(name), dict) else {}
        for metric in row.get("metrics") or []:
            if isinstance(metric, str) and metric not in found:
                found.append(metric)
    return found


# --- retention curves ---------------------------------------------------------


def retention_file(root: Path | str | None, video_id: str) -> Path:
    """The cache path for one video's curve. The id is validated before it is a path."""
    text = str(video_id or "")
    if not VIDEO_ID_RE.match(text):
        raise ValueError(f"refusing an invalid video id: {text!r}")
    return Path(root or ROOT_DEFAULT) / ANALYTICS_DIR / RETENTION_DIR / f"{text}.json"


def load_retention(root: Path | str | None, video_id: str) -> dict[str, Any] | None:
    try:
        path = retention_file(root, video_id)
    except ValueError:
        return None
    return _load_object(path) or None


def _age_seconds(stamp: Any, moment: dt.datetime) -> int | None:
    if not isinstance(stamp, str) or not stamp:
        return None
    try:
        when = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    when = when if when.tzinfo is not None else when.replace(tzinfo=dt.UTC)
    return max(0, int((moment - when).total_seconds()))


def retention_is_fresh(curve: dict[str, Any] | None, moment: dt.datetime) -> bool:
    """Fresh: under 7 days, or under 2 days for a curve cached as empty."""
    if not curve:
        return False
    age = _age_seconds(curve.get("at"), moment)
    if age is None:
        return False
    limit = EMPTY_RETENTION_TTL_SECONDS if curve.get("empty") else RETENTION_TTL_SECONDS
    return age < limit


def retention_points(body: dict[str, Any]) -> list[dict[str, float]]:
    """`reports.query` rows -> [{ratio, watch_ratio}], sorted by ratio."""
    names = _headers_of(body)
    rows = body.get("rows")
    if not isinstance(rows, list) or RETENTION_DIMENSION not in names or RETENTION_METRIC not in names:
        return []
    ratio_at = names.index(RETENTION_DIMENSION)
    value_at = names.index(RETENTION_METRIC)
    points: list[dict[str, float]] = []
    for row in rows:
        if not isinstance(row, list) or len(row) <= max(ratio_at, value_at):
            continue
        try:
            ratio = float(row[ratio_at])
            value = float(row[value_at])
        except (TypeError, ValueError):
            continue
        points.append({"ratio": round(ratio, 6), "watch_ratio": round(value, 6)})
    points.sort(key=lambda point: point["ratio"])
    return points


def retention_csv(root: Path | str | None, video_id: str, duration_s: float) -> str:
    """A cached curve as the retention CSV `studio.learn.parse_retention_csv` accepts."""
    curve = load_retention(root, video_id)
    if not curve:
        raise ValueError(f"no cached retention curve for {video_id!r}")
    points = [point for point in curve.get("points") or [] if isinstance(point, dict)]
    if not points:
        raise ValueError(f"the cached retention curve for {video_id!r} is empty")
    length = float(duration_s or 0)
    lines = ["Video position\tAudience retention"]
    for point in points:
        ratio = float(point.get("ratio") or 0.0)
        value = float(point.get("watch_ratio") or 0.0)
        lines.append(f"{int(round(ratio * length))}\t{value * 100.0:.3f}%")
    return "\n".join(lines) + "\n"


# --- the refresh --------------------------------------------------------------


class Refresher:
    """One refresh: probe if needed, three channel queries, then the retention curves."""

    def __init__(
        self,
        root: Path,
        job: Any,
        client: Analytics,
        *,
        moment: dt.datetime,
        cached: dict[str, Any],
        expected_channel: str = "",
    ) -> None:
        self.root = Path(root)
        self.job = job
        self.client = client
        self.moment = moment
        self.cached = cached
        self.expected_channel = expected_channel

    # -- channel ownership -------------------------------------------------
    def check_channel(self) -> str:
        """The owned channel id must match the one `yt_api.py` cached, or nothing is read."""
        actual = self.client.channel_id()
        if self.expected_channel and actual != self.expected_channel:
            TokenStore().delete()
            raise failure(
                "youtube.wrongChannel",
                f"connected channel {actual} is not {self.expected_channel}",
            )
        return actual

    # -- capabilities ------------------------------------------------------
    def ensure_capabilities(self) -> dict[str, Any]:
        """Probe on the first refresh; later refreshes reuse the recorded capabilities."""
        report = capabilities(self.root)
        if report.get("groups") and available_metrics(self.root):
            return report
        probe(self.root, moment=self.moment, analytics=self.client)
        return capabilities(self.root)

    # -- the three channel queries -----------------------------------------
    def videos(self, metrics: list[str]) -> dict[str, Any]:
        params = {
            "ids": "channel==MINE",
            "startDate": START_DATE,
            "endDate": self.moment.date().isoformat(),
            "metrics": ",".join(metrics),
            "dimensions": "video",
            "sort": "-views",
            "maxResults": "200",
        }
        return self.client.query(params, label="reports.query (videos)")

    def daily_views(self) -> dict[str, Any]:
        """Views per day for the last 14 days: its last row is the `data_through` date."""
        start = (self.moment.date() - dt.timedelta(days=13)).isoformat()
        params = {
            "ids": "channel==MINE",
            "startDate": start,
            "endDate": self.moment.date().isoformat(),
            "metrics": "views",
            "dimensions": "day",
            "sort": "day",
            "maxResults": "31",
        }
        return self.client.query(params, label="reports.query (days)")

    def traffic(self) -> dict[str, Any]:
        params = {
            "ids": "channel==MINE",
            "startDate": START_DATE,
            "endDate": self.moment.date().isoformat(),
            "metrics": "views,estimatedMinutesWatched",
            "dimensions": "insightTrafficSourceType",
            "sort": "-views",
            "maxResults": "25",
        }
        return self.client.query(params, label="reports.query (traffic sources)")

    def retention(self, video_id: str) -> dict[str, Any]:
        params = {
            "ids": "channel==MINE",
            "startDate": START_DATE,
            "endDate": self.moment.date().isoformat(),
            "metrics": RETENTION_METRIC,
            "dimensions": RETENTION_DIMENSION,
            "filters": f"video=={video_id}",
            "maxResults": "200",
        }
        return self.client.query(params, label=f"reports.query (retention {video_id})")

    # -- the run -----------------------------------------------------------
    def run(self) -> dict[str, Any]:
        self.check_channel()
        report = self.ensure_capabilities()
        metrics = available_metrics(self.root) or list(CORE_METRICS)
        video_body = self.videos(metrics)
        traffic_body = self.traffic()
        day_body = self.daily_views()
        videos = _rows_of(video_body)
        curves = self.cache_curves(videos)
        if any(not curve.get("empty") for curve in curves.values()):
            self.mark_retention_available(report)
            report = capabilities(self.root)
        latest = self._write_outputs(videos, traffic_body, day_body, report, metrics, curves)
        return latest

    def mark_retention_available(self, report: dict[str, Any]) -> None:
        """A curve came back with points: retention works, whatever the probe said.

        The probe can be defeated by one server error, so the refresh corrects the record
        instead of leaving the Channel tab saying retention is unavailable.
        """
        groups = report.get("groups")
        if not isinstance(groups, dict):
            groups = {}
        row = groups.get("retention") if isinstance(groups.get("retention"), dict) else {}
        if row.get("available") is True:
            return
        groups["retention"] = {
            **row,
            "available": True,
            "metrics": [RETENTION_METRIC],
            "missing": [],
            "error": "",
            "confirmed_by": "a refresh that fetched at least one non-empty curve",
        }
        report["groups"] = groups
        report["available"] = sorted(
            name for name, group in groups.items()
            if isinstance(group, dict) and group.get("available") is True
        )
        _atomic_write(self.root / ANALYTICS_DIR / CAPABILITIES_FILE, _dump(report, indent=1))

    def cache_curves(self, videos: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """Fetch retention only for videos without a fresh curve, at most 10 a run."""
        curves: dict[str, dict[str, Any]] = {}
        todo: list[str] = []
        for video_id in videos:
            if not VIDEO_ID_RE.match(video_id):
                continue
            cached = load_retention(self.root, video_id)
            if retention_is_fresh(cached, self.moment):
                curves[video_id] = cached or {}
            elif len(todo) < MAX_RETENTION_PER_RUN:
                todo.append(video_id)
        for video_id in todo:
            body = self.retention(video_id)
            points = retention_points(body)
            curve = {
                "at": self.moment.isoformat(),
                "video": video_id,
                "empty": not points,
                "points": points,
            }
            _atomic_write(retention_file(self.root, video_id), _dump(curve, indent=1))
            curves[video_id] = curve
        return curves

    # -- the files ---------------------------------------------------------
    def _write_outputs(
        self,
        videos: dict[str, dict[str, Any]],
        traffic: dict[str, Any],
        days: dict[str, Any],
        report: dict[str, Any],
        metrics: list[str],
        curves: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        """Everything at once: `latest.json` and its dated copy, written last."""
        # `retention` is reported per video below, so it is not a missing metric here.
        # A group recorded as unknown (null) is not an unavailable one: it is not listed.
        unavailable = sorted(
            name for name, row in (report.get("groups") or {}).items()
            if isinstance(row, dict) and row.get("available") is False and name != "retention"
        )
        traffic_rows = _traffic_rows(traffic)
        latest = {
            "at": self.moment.isoformat(),
            "data_through": _last_day(days),
            "metrics": metrics,
            "videos": {
                video_id: {key: value for key, value in row.items() if key not in ("video", "date")}
                for video_id, row in videos.items()
            },
            "traffic_sources": traffic_rows,
            "retention": {
                video_id: {
                    "at": curve.get("at"),
                    "empty": bool(curve.get("empty")),
                    "points": len(curve.get("points") or []),
                }
                for video_id, curve in curves.items()
            },
            "unavailable": unavailable,
        }
        folder = self.root / ANALYTICS_DIR
        _atomic_write(folder / LATEST_FILE, _dump(latest, indent=1))
        stamp = self.moment.astimezone(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
        _atomic_write(folder / DAILY_DIR / f"{stamp}.json", _dump(latest, indent=1))
        self._prune_daily(folder / DAILY_DIR)
        return latest

    def _prune_daily(self, folder: Path) -> None:
        files = sorted(path for path in folder.glob("*.json") if DAILY_NAME_RE.match(path.name))
        for path in files[:-KEEP_DAILY]:
            path.unlink(missing_ok=True)


def _last_day(body: dict[str, Any]) -> str | None:
    """The newest `YYYY-MM-DD` from a `dimensions=day` report, or None when empty."""
    names = _headers_of(body)
    rows = body.get("rows")
    if not isinstance(rows, list) or "day" not in names:
        return None
    at = names.index("day")
    found: list[str] = []
    for row in rows:
        if not isinstance(row, list) or len(row) <= at:
            continue
        day = str(row[at] or "")
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            found.append(day)
    return max(found) if found else None


def _traffic_rows(body: dict[str, Any]) -> list[dict[str, Any]]:
    names = _headers_of(body)
    rows = body.get("rows")
    if not isinstance(rows, list):
        return []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, list) or len(row) != len(names):
            continue
        record = {name: row[index] for index, name in enumerate(names)}
        out.append(
            {
                "source": str(record.get("insightTrafficSourceType") or ""),
                "views": _int(record.get("views")),
                "minutes": _num(record.get("estimatedMinutesWatched")),
            }
        )
    return out


def _int(value: Any) -> int:
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return 0


def _num(value: Any) -> float:
    try:
        return round(float(str(value)), 2)
    except (TypeError, ValueError):
        return 0.0


def _expected_channel(root: Path) -> str:
    """The channel id `yt_api.py` cached, so a wrong grant is caught before any read."""
    cached = _load_object(root / API_CACHE)
    return str(cached.get("channel_id") or "").strip()


def latest_report(root: Path | str | None = None) -> dict[str, Any]:
    return _load_object(Path(root or ROOT_DEFAULT) / ANALYTICS_DIR / LATEST_FILE)


def refresh(
    root: Path | str | None = None,
    *,
    force: bool = False,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Run one refresh. Raises `Cooldown` or `tasks.TaskFailure`; writes nothing on failure."""
    base = Path(root) if root is not None else ROOT_DEFAULT
    moment = _aware(now)
    wait = cooldown_seconds(latest_report(base), moment)
    if wait and not force:
        raise Cooldown(wait)
    read_client_secret()  # the prerequisite: fail on this before anything else
    with tasks.task(TASK_TITLE, kind="script", root=base) as job:
        client = Analytics(base, job, token=access_token(moment))
        return Refresher(
            base,
            job,
            client,
            moment=moment,
            cached=latest_report(base),
            expected_channel=_expected_channel(base),
        ).run()


def disconnect() -> bool:
    """Delete the token file. Returns whether one was there."""
    return TokenStore().delete()


def summary(root: Path | str | None = None, *, now: dt.datetime | None = None) -> dict[str, Any]:
    """What the files say: connection, the latest data, the cooldown, the curves.

    Everything here is readable by the dashboard: counts, numbers and points. No token,
    no client id and no secret is in the token file's other keys, and none is copied here.
    """
    base = Path(root) if root is not None else ROOT_DEFAULT
    moment = _aware(now)
    store = TokenStore()
    data = store.read()
    latest = latest_report(base)
    folder = base / ANALYTICS_DIR / RETENTION_DIR
    curves: dict[str, dict[str, Any]] = {}
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            if not VIDEO_ID_RE.match(path.stem):
                continue
            curve = _load_object(path)
            points = [
                {"ratio": float(point["ratio"]), "watch_ratio": float(point["watch_ratio"])}
                for point in curve.get("points") or []
                if isinstance(point, dict) and "ratio" in point and "watch_ratio" in point
            ]
            curves[path.stem] = {
                "at": curve.get("at"),
                "empty": bool(curve.get("empty")),
                "points": len(points),
                "curve": points,
            }
    videos = latest.get("videos") if isinstance(latest.get("videos"), dict) else {}
    rows = [
        {"video_id": video_id, **row}
        for video_id, row in sorted(videos.items())
        if VIDEO_ID_RE.match(str(video_id)) and isinstance(row, dict)
    ]
    traffic = [
        row for row in latest.get("traffic_sources") or [] if isinstance(row, dict)
    ]
    return {
        "connected": bool(data.get("refresh_token")),
        "client_secret_present": client_secret_path().is_file(),
        "scopes": store.scopes(data),
        "token_age": store.age_seconds(data, moment),
        "latest_at": latest.get("at"),
        "data_through": latest.get("data_through"),
        "next_refresh_in": cooldown_seconds(latest, moment),
        "videos": len(rows),
        "traffic_sources": len(traffic),
        "unavailable": latest.get("unavailable") or [],
        "metrics": latest.get("metrics") or [],
        "rows": rows,
        "traffic": traffic,
        "retention": curves,
    }


# --- CLI ----------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Owner-only YouTube analytics through OAuth, with minimal requests."
    )
    parser.add_argument("command", nargs="?", default="refresh",
                        choices=("refresh", "auth", "probe", "status", "disconnect"))
    parser.add_argument("--root", default=None, help="project root (default: this repo)")
    parser.add_argument("--force", action="store_true", help="ignore the 6-hour cooldown")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    root = Path(args.root) if args.root else ROOT_DEFAULT

    if args.command == "auth":
        try:
            result = auth(root)
        except tasks.TaskFailure as problem:
            return _report(problem)
        print("Connected the channel." if not args.json else json.dumps(result, indent=2))
        return 0
    if args.command == "disconnect":
        print("Token deleted." if disconnect() else "No token file was there.")
        return 0
    if args.command == "status":
        report = status(root)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print("connected" if report["connected"] else "not connected")
            print(f"scopes: {', '.join(report['scopes']) or '-'}")
            print(f"latest: {report['latest_at'] or '-'}")
            print(f"next refresh in {max(1, report['next_refresh_in'] // 60)} min")
        return 0
    if args.command == "probe":
        try:
            report = probe(root)
        except tasks.TaskFailure as problem:
            return _report(problem)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print("available: " + (", ".join(report["available"]) or "none"))
        return 0

    try:
        result = refresh(root, force=args.force)
    except Cooldown as wait:
        print(redact(str(wait)))
        return 3
    except tasks.TaskFailure as problem:
        return _report(problem)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(
            f"{len(result['videos'])} videos, "
            f"data through {result['data_through'] or 'unknown'} -> {ANALYTICS_DIR / LATEST_FILE}"
        )
    return 0


def _report(problem: tasks.TaskFailure) -> int:
    print(redact(problem.reason), file=sys.stderr)
    print(f"Fix: {redact(problem.fix)}", file=sys.stderr)
    if problem.detail:
        print(f"Detail: {redact(problem.detail)}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
