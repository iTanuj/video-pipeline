"""`tools/channel-stats/yt_analytics.py`: OAuth once, then as few requests as possible.

Two local servers on 127.0.0.1 stand in for Google: one answers the token endpoint
and the YouTube Analytics API, the other answers `channels.list`. An autouse guard
refuses any other host, and `webbrowser.open` is replaced so no real browser opens.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from studio import learn, tasks

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "channel-stats" / "yt_analytics.py"
NOW = dt.datetime(2026, 11, 29, 12, 0, tzinfo=dt.UTC)
CHANNEL_ID = "UCUtUFE5shorSkecBr2ggIhg"
ACCESS = "ya29.TESTACCESS0000000000000000000000000000"
REFRESH = "1//TESTREFRESH00000000000000000000000000"
CLIENT_SECRET = "GOCSPX-TESTSECRET0000000000000000"
CLIENT_ID = "1234-tests.apps.googleusercontent.com"


def _module():
    spec = importlib.util.spec_from_file_location("yt_analytics_tool", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ya = _module()

VIDEOS = {"vid0000001": 592, "vid0000002": 886, "vid0000003": 13}


# --- the fake Google ----------------------------------------------------------


class FakeGoogle:
    """The token endpoint, `reports.query` and `channels.list`, with failure injection."""

    def __init__(self) -> None:
        self.token_requests: list[dict[str, Any]] = []
        self.requests: list[dict[str, Any]] = []
        self.failures: dict[str, list[tuple[int, Any]]] = {}
        self.fail_videos: dict[str, list[tuple[int, Any]]] = {}
        self.disabled_metrics: set[str] = set()
        self.retention_points: dict[str, list[tuple[float, float]]] = {}
        self.daily: list[tuple[str, int]] = [("2026-11-26", 90), ("2026-11-27", 140)]
        self.channel_id = CHANNEL_ID
        self.videos = dict(VIDEOS)
        self.redirect_reports = False
        self.expires_in = 3600
        self.issue_refresh = True
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.state = self  # type: ignore[attr-defined]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def fail(self, endpoint: str, *responses: tuple[int, Any]) -> FakeGoogle:
        self.failures.setdefault(endpoint, []).extend(responses)
        return self

    def queries(self) -> list[dict[str, str]]:
        return [row["query"] for row in self.requests if row["endpoint"] == "reports"]

    # routing
    def respond_token(self, form: dict[str, str]) -> tuple[int, Any]:
        queued = self.failures.get("token")
        if queued:
            status, body = queued.pop(0)
            return status, body
        self.token_requests.append(form)
        if form.get("grant_type") == "refresh_token":
            payload: dict[str, Any] = {"access_token": ACCESS, "expires_in": self.expires_in}
            if self.issue_refresh:
                payload["refresh_token"] = REFRESH
        else:
            payload = {
                "access_token": ACCESS,
                "refresh_token": REFRESH if self.issue_refresh else None,
                "expires_in": self.expires_in,
                "token_type": "Bearer",
                "scope": " ".join(ya.SCOPES),
            }
        return 200, {key: value for key, value in payload.items() if value is not None}

    def redirect(self) -> tuple[int, Any]:
        return 302, b""

    def respond(self, endpoint: str, query: dict[str, str]) -> tuple[int, Any]:
        queued = self.failures.get(endpoint)
        if queued:
            status, body = queued.pop(0)
            return status, body
        if endpoint == "reports" and self.redirect_reports:
            return 302, b""
        if endpoint == "channels":
            if not self.channel_id:
                return 200, {"items": []}
            return 200, {"items": [{"id": self.channel_id}]}
        if endpoint == "reports":
            return self.reports(query)
        return 400, {"error": {"message": f"no endpoint {endpoint}"}}

    def reports(self, query: dict[str, str]) -> tuple[int, Any]:
        metrics = [part for part in (query.get("metrics") or "").split(",") if part]
        for metric in metrics:
            if metric in self.disabled_metrics:
                return 400, {
                    "error": {
                        "code": 400,
                        "message": f"The query is not supported. {metric} is unknown.",
                        "errors": [{"reason": "unknown", "message": f"{metric} is unknown"}],
                    }
                }
        dimensions = query.get("dimensions") or ""
        if dimensions == "insightTrafficSourceType":
            return 200, {
                "columnHeaders": [
                    {"name": "insightTrafficSourceType"},
                    {"name": "views"},
                    {"name": "estimatedMinutesWatched"},
                ],
                "rows": [["YT_SEARCH", 2100, 61.5], ["SUGGESTED_VIDEO", 900, 24.0]],
            }
        if dimensions == "elapsedVideoTimeRatio":
            video = (query.get("filters") or "").replace("video==", "")
            queued = self.fail_videos.get(video)
            if queued:
                return queued.pop(0)
            points = self.retention_points.get(video, [])
            return 200, {
                "columnHeaders": [
                    {"name": "elapsedVideoTimeRatio"},
                    {"name": "audienceWatchRatio"},
                ],
                "rows": [[ratio, value] for ratio, value in points],
            }
        if dimensions == "day":
            return 200, {
                "columnHeaders": [{"name": "day"}, {"name": "views"}],
                "rows": [[day, views] for day, views in self.daily],
            }
        if dimensions == "video":
            rows = []
            for vid, views in self.videos.items():
                row: list[Any] = [vid]
                for metric in metrics:
                    row.append(_metric_value(metric, views))
                rows.append(row)
            return 200, {
                "columnHeaders": [{"name": "video"}]
                + [{"name": metric} for metric in metrics],
                "rows": rows,
            }
        return 200, {"columnHeaders": [{"name": metric} for metric in metrics], "rows": []}


def _metric_value(metric: str, views: int) -> Any:
    values = {
        "views": views,
        "estimatedMinutesWatched": round(views / 30, 2),
        "averageViewDuration": 31,
        "averageViewPercentage": 55.2,
        "subscribersGained": 1,
        "subscribersLost": 0,
        "likes": 7,
        "comments": 1,
        "engagedViews": views - 10,
        "shares": 3,
        "impressions": views * 10,
        "impressionsClickThroughRate": 4.4,
        "impressionsCtr": 4.4,
    }
    return values.get(metric, 0)


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args: Any) -> None:  # keep the test output clean
        return

    def do_POST(self) -> None:  # noqa: N802 - http.server names it
        length = int(self.headers.get("Content-Length") or 0)
        form = dict(urllib.parse.parse_qsl(self.rfile.read(length).decode("utf-8")))
        state: FakeGoogle = self.server.state  # type: ignore[attr-defined]
        state.requests.append({"endpoint": "token", "form": form, "query": {}})
        status, body = state.respond_token(form)
        self._write(status, body)

    def do_GET(self) -> None:  # noqa: N802 - http.server names it
        parsed = urllib.parse.urlparse(self.path)
        endpoint = parsed.path.rstrip("/").rsplit("/", 1)[-1]
        query = dict(urllib.parse.parse_qsl(parsed.query))
        headers = {key.lower(): value for key, value in self.headers.items()}
        state: FakeGoogle = self.server.state  # type: ignore[attr-defined]
        state.requests.append(
            {"endpoint": endpoint, "query": query, "headers": headers, "path": self.path}
        )
        if endpoint == "redirect":
            self.send_response(302)
            self.send_header("Location", "http://example.invalid/steal")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        status, body = state.respond(endpoint, query)
        self._write(status, body)

    def _write(self, status: int, body: Any) -> None:
        payload = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        if status == 302:
            # A plain unauthenticated page on another host: if the client follows this,
            # its Authorization header leaves the machine.
            self.send_header("Location", "http://example.invalid/steal")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


# --- fixtures -----------------------------------------------------------------


@pytest.fixture(autouse=True)
def _local_only(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No test reaches the internet, opens a browser, or touches the real OAuth folder."""
    real = urllib.request.OpenerDirector.open

    def guard(opener: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        url = request.full_url if hasattr(request, "full_url") else str(request)
        host = urllib.parse.urlsplit(url).hostname
        assert host in ("127.0.0.1", "localhost"), f"real network call: {url}"
        return real(opener, request, *args, **kwargs)

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", guard)
    monkeypatch.setattr(ya.webbrowser, "open", lambda *a, **k: True)
    monkeypatch.setattr(ya.time, "sleep", lambda seconds: None)
    monkeypatch.setenv("YT_OAUTH_DIR", str(tmp_path / "oauth"))
    assert not str(ya.client_secret_path()).startswith(str(Path.home()))

    real_dir = Path.home() / ".config" / "levertheory"
    before = {path.name for path in real_dir.glob("*")} if real_dir.is_dir() else set()

    yield

    # A test that forgets the override would write fixture data into the real folder.
    after = {path.name for path in real_dir.glob("*")} if real_dir.is_dir() else set()
    assert after - before == set(), f"a test wrote into {real_dir}: {after - before}"


@pytest.fixture
def google(monkeypatch: pytest.MonkeyPatch) -> FakeGoogle:
    server = FakeGoogle()
    monkeypatch.setenv("YT_OAUTH_BASE", server.base)
    monkeypatch.setenv("YT_ANALYTICS_BASE", server.base + "/v2")
    monkeypatch.setenv("YT_DATA_BASE", server.base + "/youtube/v3")
    try:
        yield server
    finally:
        server.close()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    base = tmp_path / "project"
    (base / "research" / "channel-audit" / "api").mkdir(parents=True)
    (base / "research" / "channel-audit" / "api" / "cache.json").write_text(
        json.dumps({"channel_id": CHANNEL_ID}), encoding="utf-8"
    )
    return base


def write_client_secret() -> Path:
    path = ya.client_secret_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost"],
                }
            }
        ),
        encoding="utf-8",
    )
    return path


def connect(
    google: FakeGoogle,
    root: Path,
    *,
    tamper_state: bool = False,
    seen: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Run `auth` against `root` with a fake browser that calls the callback immediately."""
    write_client_secret()
    collected: dict[str, str] = seen if seen is not None else {}

    def browse(url: str) -> None:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        collected.update(query)
        collected["url"] = url
        redirect = urllib.parse.urlsplit(query["redirect_uri"])
        target = urllib.parse.urlunsplit(
            redirect._replace(
                query=urllib.parse.urlencode(
                    {
                        "code": "test-auth-code",
                        "state": "tampered" if tamper_state else query["state"],
                    }
                )
            )
        )

        def call() -> None:
            with urllib.request.urlopen(target, timeout=5) as response:
                response.read()

        threading.Thread(target=call, daemon=True).start()

    return ya.auth(root, moment=NOW, timeout=10, on_url=browse)


def seeded(google: FakeGoogle, root: Path) -> None:
    """A connected channel whose probe has already run."""
    connect(google, root)
    ya.probe(root, moment=NOW)


def analytic_files(root: Path) -> Path:
    return root / "research" / "channel-audit" / "analytics"


def latest(root: Path) -> dict[str, Any]:
    return json.loads((analytic_files(root) / "latest.json").read_text(encoding="utf-8"))


def task_records(root: Path, title: str) -> list[dict[str, Any]]:
    return [row for row in tasks.list_tasks(root) if row["title"] == title]


def report_queries(google: FakeGoogle) -> list[dict[str, str]]:
    return [row["query"] for row in google.requests if row["endpoint"] == "reports"]


# --- auth ---------------------------------------------------------------------


def test_full_auth_flow_writes_a_0600_token(google: FakeGoogle, root: Path) -> None:
    result = connect(google, root)

    assert result["connected"] is True
    assert result["scopes"] == list(ya.SCOPES)
    token = ya.token_path()
    assert token.is_file()
    assert (token.stat().st_mode & 0o777) == 0o600
    assert (token.parent.stat().st_mode & 0o777) == 0o700

    record = json.loads(token.read_text(encoding="utf-8"))
    assert record["refresh_token"] == REFRESH
    assert record["access_token"] == ACCESS
    assert record["scopes"] == list(ya.SCOPES)

    exchange = google.token_requests[0]
    assert exchange["grant_type"] == "authorization_code"
    assert exchange["code"] == "test-auth-code"
    assert exchange["redirect_uri"].startswith("http://127.0.0.1:")


def test_the_authorize_url_uses_pkce_s256_and_only_two_scopes() -> None:
    url = ya.authorization_url("cid", "http://127.0.0.1:9/callback", "st", "chal")
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
    assert query["code_challenge_method"] == "S256"
    assert query["response_type"] == "code"
    assert query["access_type"] == "offline"
    assert query["scope"].split() == list(ya.SCOPES)
    assert set(query["scope"].split()) == {
        "https://www.googleapis.com/auth/yt-analytics.readonly",
        "https://www.googleapis.com/auth/youtube.readonly",
    }
    assert "include_granted_scopes" not in query
    assert len(ya.SCOPES) == 2
    assert ya.SCOPES[0].endswith("yt-analytics.readonly")
    assert ya.SCOPES[1].endswith("youtube.readonly")
    challenge = ya.pkce_challenge("abc")
    assert challenge == "ungWv48Bz-pBQUDeXa4iI7ADYaOWF3qctBD_YfIAFa0"  # SHA-256, base64url


def test_a_state_mismatch_is_refused_and_no_token_is_written(
    google: FakeGoogle, root: Path
) -> None:
    with pytest.raises(tasks.TaskFailure) as caught:
        connect(google, root, tamper_state=True)

    assert "state did not match" in caught.value.reason
    assert not ya.token_path().exists()
    assert google.token_requests == []


def test_a_successful_auth_leaves_a_done_task(google: FakeGoogle, root: Path) -> None:
    connect(google, root)

    records = task_records(root, ya.AUTH_TASK_TITLE)
    assert len(records) == 1, "the sign-in should leave exactly one task record"
    record = records[0]
    assert record["status"] == "done"
    assert record["failure"] is None
    assert [step["name"] for step in record["steps"]] == [
        "Open the Google sign-in page",
        "Wait for your approval (5 minutes)",
        "Exchange the code and save the token",
        "Check it is the right channel",
    ]
    assert all(step["status"] == "done" for step in record["steps"])


def test_a_timed_out_auth_leaves_a_failed_task_with_its_code(
    google: FakeGoogle, root: Path
) -> None:
    write_client_secret()

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.auth(root, moment=NOW, timeout=0.05)

    assert caught.value.code == "youtube.authTimeout"
    assert caught.value.reason == "Google never sent an approval back within 5 minutes."
    assert "Press Connect YouTube Analytics again" in caught.value.fix
    assert "access_denied" in caught.value.fix
    assert not ya.token_path().exists()

    records = task_records(root, ya.AUTH_TASK_TITLE)
    assert len(records) == 1
    record = records[0]
    assert record["status"] == "failed"
    assert record["failure"]["code"] == "youtube.authTimeout"
    assert record["failure"]["reason"] == caught.value.reason
    assert record["failure"]["fix"] == caught.value.fix
    assert [step["status"] for step in record["steps"]] == ["done", "failed"]


def test_the_auth_task_holds_no_url_state_code_or_token(
    google: FakeGoogle, root: Path
) -> None:
    seen: dict[str, str] = {}
    connect(google, root, seen=seen)

    assert seen["state"] and seen["code_challenge"] and seen["url"].startswith("http")
    files = sorted(tasks.tasks_dir(root).glob("*.json"))
    assert files, "the sign-in should leave a task file"
    body = "".join(path.read_text(encoding="utf-8") for path in files)
    for value in (
        seen["url"],
        seen["state"],
        seen["code_challenge"],
        "test-auth-code",
        CLIENT_ID,
        ACCESS,
        REFRESH,
        CLIENT_SECRET,
    ):
        assert value not in body


def test_missing_client_secret_says_where_to_put_it(root: Path) -> None:
    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, now=NOW)

    assert caught.value.code == "youtube.noClientSecret"
    assert "Desktop app" in caught.value.fix
    assert "client_secret.json" in caught.value.fix


def test_not_connected_says_how_to_connect(root: Path) -> None:
    write_client_secret()
    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, now=NOW)
    assert caught.value.code == "youtube.notConnected"
    assert "press Connect YouTube Analytics in the Channel tab" in caught.value.fix
    assert ".venv/bin/studio yt-auth" in caught.value.fix
    assert "yt_analytics.py auth" not in caught.value.fix


def test_a_fresh_access_token_is_reused_without_a_token_request(
    google: FakeGoogle, root: Path
) -> None:
    connect(google, root)
    google.token_requests.clear()
    google.requests.clear()

    ya.access_token(NOW + dt.timedelta(minutes=5))

    assert google.token_requests == []
    assert google.requests == []


def test_an_expired_access_token_is_refreshed_with_the_refresh_token(
    google: FakeGoogle,
    root: Path,
) -> None:
    google.expires_in = 600
    connect(google, root)
    google.token_requests.clear()

    ya.access_token(NOW + dt.timedelta(hours=1))

    assert len(google.token_requests) == 1
    assert google.token_requests[0]["grant_type"] == "refresh_token"
    assert google.token_requests[0]["refresh_token"] == REFRESH
    assert "code" not in google.token_requests[0]


def test_invalid_grant_is_reauth_and_keeps_the_old_token(
    google: FakeGoogle, root: Path
) -> None:
    google.expires_in = 600
    connect(google, root)
    before = ya.token_path().read_text(encoding="utf-8")
    google.fail("token", (400, {"error": "invalid_grant", "error_description": "expired"}))

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.access_token(NOW + dt.timedelta(hours=1))

    assert caught.value.code == "youtube.reauth"
    assert "auth" in caught.value.fix
    assert "7 days" in caught.value.fix
    assert ya.token_path().read_text(encoding="utf-8") == before
    assert REFRESH not in caught.value.detail


def test_status_and_disconnect_never_expose_a_secret(
    google: FakeGoogle, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    connect(google, root)
    capsys.readouterr()  # `auth` prints the consent URL
    assert ya.main(["status", "--json", "--root", str(root)]) == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload["client_secret_present"] is True
    assert payload["connected"] is True
    assert payload["scopes"] == list(ya.SCOPES)
    assert isinstance(payload["token_age"], int)
    assert set(payload) >= {"client_secret_present", "connected", "scopes", "token_age"}
    body = json.dumps(payload)
    assert REFRESH not in body and ACCESS not in body and CLIENT_SECRET not in body

    assert ya.main(["disconnect", "--root", str(root)]) == 0
    assert not ya.token_path().exists()
    assert ya.status(root)["connected"] is False


# --- the probe ----------------------------------------------------------------


def test_the_probe_records_what_is_available_and_what_is_not(
    google: FakeGoogle, root: Path
) -> None:
    connect(google, root)
    google.disabled_metrics = {"engagedViews", "shares", "impressionsCtr"}

    report = ya.probe(root, moment=NOW)

    groups = report["groups"]
    assert groups["core"]["available"] is True
    assert "views" in groups["core"]["metrics"]
    assert groups["engagedViews"]["available"] is False
    assert "unsupported" in groups["engagedViews"]["error"].lower() or groups["engagedViews"]["error"]
    assert groups["shares"]["available"] is False
    assert groups["impressions"]["available"] is True  # impressions and CTR still work
    assert groups["impressions"]["missing"] == ["impressionsCtr"]
    assert groups["trafficSources"]["available"] is True
    assert report["available"] == ["core", "impressions", "trafficSources"]

    saved = json.loads((analytic_files(root) / "capabilities.json").read_text(encoding="utf-8"))
    assert saved["available"] == report["available"]
    assert saved["groups"]["engagedViews"]["available"] is False


def test_the_probe_queries_retention_for_a_real_video(google: FakeGoogle, root: Path) -> None:
    snapshots = root / "research" / "channel-audit" / "api" / "snapshots"
    snapshots.mkdir(parents=True)
    (snapshots / "20261129T120000Z.json").write_text(
        json.dumps({"videos": [{"id": "vid0000002"}, {"id": "vid0000001"}]}),
        encoding="utf-8",
    )
    connect(google, root)

    report = ya.probe(root, moment=NOW)

    assert report["probed_video"] == "vid0000002"
    retention = [row for row in report_queries(google) if row.get("dimensions") == "elapsedVideoTimeRatio"]
    assert retention and retention[0]["filters"] == "video==vid0000002"
    assert retention[0]["metrics"] == "audienceWatchRatio"


def test_a_refresh_reuses_the_recorded_capabilities(google: FakeGoogle, root: Path) -> None:
    seeded(google, root)
    google.requests.clear()

    ya.refresh(root, now=NOW + dt.timedelta(minutes=1))

    # Probe queries are the only ones that cap rows at 1 or 10.
    probed = [row for row in report_queries(google) if row.get("maxResults") in ("1", "10")]
    assert probed == []


def test_the_first_refresh_probes_and_asks_only_what_works(
    google: FakeGoogle, root: Path
) -> None:
    connect(google, root)
    google.disabled_metrics = {"engagedViews"}
    google.requests.clear()

    ya.refresh(root, now=NOW)

    video_queries = [
        row for row in report_queries(google)
        if row.get("dimensions") == "video" and row.get("maxResults") == "200"
    ]
    assert video_queries, "the refresh should still ask for the per-video report"
    metrics = video_queries[-1]["metrics"]
    assert "views" in metrics
    assert "engagedViews" not in metrics  # the probe marked it unavailable
    payload = latest(root)
    assert "engagedViews" in payload["unavailable"]
    assert all("engagedViews" not in row for row in payload["videos"].values())


# --- the refresh: request counts, cooldown, the cache, the files ---------------


def test_a_refresh_sends_three_queries_plus_one_curve_per_new_video(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    google.requests.clear()

    ya.refresh(root, now=NOW + dt.timedelta(minutes=1))

    queries = report_queries(google)
    curves = [row for row in queries if row.get("dimensions") == "elapsedVideoTimeRatio"]
    assert len(curves) == len(VIDEOS)  # one per video, none cached yet
    assert len(queries) == 3 + len(VIDEOS)

    by_name = {row.get("dimensions"): row for row in queries}
    assert by_name["video"]["metrics"]  # the per-video report
    assert by_name["insightTrafficSourceType"]["metrics"] == "views,estimatedMinutesWatched"
    assert by_name["day"]["metrics"] == "views"
    assert all(row["ids"] == "channel==MINE" for row in queries)


def test_only_ten_new_curves_are_fetched_in_one_refresh(
    google: FakeGoogle, root: Path
) -> None:
    google.videos = {f"vid{i:07d}": 100 + i for i in range(14)}
    seeded(google, root)
    google.requests.clear()

    payload = ya.refresh(root, now=NOW + dt.timedelta(minutes=1))

    curves = [
        row for row in report_queries(google)
        if row.get("dimensions") == "elapsedVideoTimeRatio"
    ]
    assert len(curves) == 10
    assert len(payload["retention"]) == 10
    assert len(payload["videos"]) == 14


def test_the_following_refresh_reuses_the_cached_curves(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    ya.refresh(root, now=NOW + dt.timedelta(minutes=1))
    google.requests.clear()

    ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=2))

    assert [
        row for row in report_queries(google)
        if row.get("dimensions") == "elapsedVideoTimeRatio"
    ] == []
    assert len(report_queries(google)) == 3  # the three channel queries only


def test_the_cooldown_sends_nothing_and_exits_three(
    google: FakeGoogle, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seeded(google, root)
    # main() reads the wall clock for the cooldown, so the seeded report has to be
    # recent in real time; a fixed NOW would fall outside the 6-hour window.
    ya.refresh(root, now=dt.datetime.now(dt.UTC))
    google.requests.clear()
    google.token_requests.clear()

    assert ya.main(["refresh", "--root", str(root)]) == 3

    printed = capsys.readouterr().out
    assert "Next refresh in" in printed
    assert google.requests == []
    assert google.token_requests == []


def test_force_ignores_the_cooldown(google: FakeGoogle, root: Path) -> None:
    seeded(google, root)
    ya.refresh(root, now=NOW)
    google.requests.clear()

    ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=5))

    assert report_queries(google)


def test_a_cached_empty_curve_is_retried_after_two_days(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    ya.refresh(root, now=NOW)  # no points configured, so all three curves are empty
    google.requests.clear()

    ya.refresh(root, force=True, now=NOW + dt.timedelta(hours=50))

    curves = [
        row for row in report_queries(google)
        if row.get("dimensions") == "elapsedVideoTimeRatio"
    ]
    assert len(curves) == len(VIDEOS)


def test_a_stale_non_empty_curve_is_refetched_after_seven_days(
    google: FakeGoogle, root: Path
) -> None:
    google.retention_points = {video: [(0.0, 1.0), (0.5, 0.6)] for video in VIDEOS}
    seeded(google, root)
    ya.refresh(root, now=NOW)
    google.requests.clear()

    ya.refresh(root, now=NOW + dt.timedelta(days=6), force=True)
    assert len(report_queries(google)) == 3

    google.requests.clear()
    ya.refresh(root, now=NOW + dt.timedelta(days=8), force=True)
    curves = [
        row for row in report_queries(google)
        if row.get("dimensions") == "elapsedVideoTimeRatio"
    ]
    assert len(curves) == len(VIDEOS)


def test_an_invalid_video_id_from_the_api_is_never_a_path(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    google.videos = {"../../etc/passwd": 5, "vid0000001": 9}
    google.requests.clear()

    payload = ya.refresh(root, now=NOW + dt.timedelta(minutes=1))

    assert set(payload["videos"]) == {"vid0000001"}
    curves = [
        row for row in report_queries(google)
        if row.get("dimensions") == "elapsedVideoTimeRatio"
    ]
    assert [row["filters"] for row in curves] == ["video==vid0000001"]
    with pytest.raises(ValueError):
        ya.retention_file(root, "../../etc/passwd")
    assert not (root / "research" / "channel-audit" / "passwd.json").exists()


def test_the_outputs_carry_the_data_and_never_a_guessed_value(
    google: FakeGoogle, root: Path
) -> None:
    google.retention_points = {"vid0000001": [(0.0, 1.0), (0.25, 0.72), (0.5, 0.4)]}
    seeded(google, root)

    payload = ya.refresh(root, now=NOW)

    assert payload["at"] == NOW.isoformat()
    assert payload["data_through"] == "2026-11-27"  # the newest day in the day report
    assert payload["videos"]["vid0000001"]["views"] == VIDEOS["vid0000001"]
    assert payload["traffic_sources"] == [
        {"source": "YT_SEARCH", "views": 2100, "minutes": 61.5},
        {"source": "SUGGESTED_VIDEO", "views": 900, "minutes": 24.0},
    ]
    assert payload["unavailable"] == []
    assert payload["retention"]["vid0000001"] == {
        "at": NOW.isoformat(),
        "empty": False,
        "points": 3,
    }
    assert payload["retention"]["vid0000002"]["empty"] is True

    dated = analytic_files(root) / "daily" / "20261129T120000Z.json"
    assert json.loads(dated.read_text(encoding="utf-8")) == payload
    assert set(payload) >= {
        "at", "data_through", "videos", "traffic_sources", "unavailable",
    }


def test_a_failed_refresh_leaves_the_previous_outputs_alone(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    ya.refresh(root, now=NOW)
    before = (analytic_files(root) / "latest.json").read_text(encoding="utf-8")
    daily_before = sorted(path.name for path in (analytic_files(root) / "daily").glob("*.json"))
    google.fail("reports", (403, {"error": {"code": 403, "message": "Forbidden",
                                            "errors": [{"reason": "forbidden"}]}}))

    with pytest.raises(tasks.TaskFailure):
        ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=10))

    assert (analytic_files(root) / "latest.json").read_text(encoding="utf-8") == before
    assert sorted(path.name for path in (analytic_files(root) / "daily").glob("*.json")) == daily_before


def test_the_dated_copies_are_capped_at_one_hundred(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    folder = analytic_files(root) / "daily"
    folder.mkdir(parents=True, exist_ok=True)
    start = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)
    oldest = (start + dt.timedelta(days=0)).strftime("%Y%m%dT%H%M%SZ")
    for index in range(101):
        stamp = (start + dt.timedelta(days=index)).strftime("%Y%m%dT%H%M%SZ")
        (folder / f"{stamp}.json").write_text("{}", encoding="utf-8")

    ya.refresh(root, now=NOW)

    kept = sorted(path.name for path in folder.glob("*.json"))
    assert len(kept) == 100
    assert "20261129T120000Z.json" in kept
    assert f"{oldest}.json" not in kept  # the oldest were dropped


def test_a_wrong_channel_is_refused_and_the_token_is_deleted(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    google.channel_id = "UCdifferentchannelid"
    google.requests.clear()

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    assert caught.value.code == "youtube.wrongChannel"
    assert not ya.token_path().exists()
    assert report_queries(google) == []
    assert not (analytic_files(root) / "latest.json").exists()


def test_an_empty_channel_list_is_a_wrong_channel(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    google.channel_id = ""

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    assert caught.value.code == "youtube.wrongChannel"
    assert not ya.token_path().exists()


def test_the_channel_check_asks_for_the_id_only(google: FakeGoogle, root: Path) -> None:
    seeded(google, root)
    google.requests.clear()

    ya.refresh(root, now=NOW + dt.timedelta(minutes=1))

    channel_calls = [row for row in google.requests if row["endpoint"] == "channels"]
    assert len(channel_calls) == 1
    assert channel_calls[0]["query"] == {"mine": "true", "part": "id"}


def test_no_override_may_point_at_another_host(
    google: FakeGoogle, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seeded(google, root)
    monkeypatch.setenv("YT_ANALYTICS_BASE", "https://youtubeanalytics.googleapis.com/v2")

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, now=NOW + dt.timedelta(minutes=1))

    assert "not this machine" in caught.value.reason
    assert "127.0.0.1" in caught.value.fix
    assert "youtubeanalytics.googleapis.com" in caught.value.detail


@pytest.mark.parametrize(
    "name", ["YT_OAUTH_BASE", "YT_ANALYTICS_BASE", "YT_DATA_BASE"]
)
def test_every_override_refuses_a_remote_host(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.setenv(name, "https://example.com/steal")
    with pytest.raises(tasks.TaskFailure) as caught:
        ya._endpoint(name, "http://127.0.0.1:1")
    assert caught.value.code == "youtube.unknown"
    assert "not this machine" in caught.value.reason


def test_a_redirect_is_not_followed(google: FakeGoogle, root: Path) -> None:
    """A followed 302 would hand the bearer token to whatever host Location names."""
    seeded(google, root)
    google.redirect_reports = True
    google.requests.clear()

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    # The autouse guard fails the test outright if http://example.invalid is ever
    # contacted, so reaching here means the redirect was refused, not followed.
    assert caught.value.code in ("youtube.forbidden", "youtube.unknown", "youtube.network")
    assert "example.invalid" not in caught.value.detail


def test_the_opener_has_the_no_redirect_handler() -> None:
    handlers = [type(handler) for handler in ya._OPENER.handlers]
    assert ya._NoRedirect in handlers or any(
        issubclass(handler, ya._NoRedirect) for handler in handlers
    )
    assert ya._NoRedirect().redirect_request(
        urllib.request.Request("http://127.0.0.1:1/x"), None, 302, "Found", {}, "http://e/x"
    ) is None


# --- failure mapping ----------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "body", "code"),
    [
        (
            403,
            {"error": {"code": 403, "message": "Quota exceeded",
                       "errors": [{"reason": "quotaExceeded"}]}},
            "youtube.quotaExceeded",
        ),
        (
            403,
            {"error": {"code": 403, "message": "Forbidden",
                       "errors": [{"reason": "forbidden"}]}},
            "youtube.forbidden",
        ),
        (
            403,
            {"error": {"code": 403, "message": "The request cannot be completed",
                       "errors": [{"reason": "accessNotConfigured"}]}},
            "youtube.analyticsNotEnabled",
        ),
        (
            403,
            {"error": {"code": 403,
                       "message": "The YouTube Analytics API has not been used in "
                                  "project 123 before or it is disabled.",
                       "errors": [{"reason": "accessNotConfigured"}]}},
            "youtube.analyticsNotEnabled",
        ),
        (
            401,
            {"error": {"code": 401, "message": "Invalid Credentials",
                       "errors": [{"reason": "authError"}]}},
            "youtube.reauth",
        ),
        (
            403,
            {"error": {"code": 403, "message": "Insufficient Permission",
                       "errors": [{"reason": "insufficientPermissions"}]}},
            "youtube.forbidden",
        ),
        (
            500,
            {"error": {"code": 500, "message": "Backend Error"}},
            "youtube.unknown",
        ),
    ],
)
def test_a_failed_report_is_mapped_to_a_plain_reason(
    google: FakeGoogle, root: Path, status: int, body: Any, code: str
) -> None:
    seeded(google, root)
    google.fail("reports", *[(status, body)] * 4)  # a retry may consume one

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    assert caught.value.code == code
    assert caught.value.reason  # a plain sentence for the person reading it


def test_an_unreadable_body_is_unknown_not_a_crash(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    google.fail("reports", *[(400, b"not json at all")] * 4)

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    assert caught.value.code == "youtube.unknown"
    assert "not json at all" in caught.value.detail


def test_a_network_error_is_retried_once_then_reported(
    google: FakeGoogle, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seeded(google, root)
    calls: list[str] = []
    real = urllib.request.OpenerDirector.open

    def flaky(opener: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        url = request.full_url
        calls.append(url)
        if "reports" in url or "/v2" in url:
            raise urllib.error.URLError("name resolution failed")
        return real(opener, request, *args, **kwargs)

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", flaky)

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    assert caught.value.code == "youtube.network"
    assert "URLError" in caught.value.detail
    assert len([url for url in calls if "/v2" in url]) == 2  # exactly one retry


def test_a_transient_failure_that_recovers_is_not_reported(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    google.fail("reports", (500, {"error": {"message": "Backend Error"}}))
    google.requests.clear()

    payload = ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    assert payload["videos"]
    assert len(report_queries(google)) == 3 + len(VIDEOS) + 1  # the 500 came back first


def test_a_disabled_analytics_api_says_where_to_enable_it(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    google.fail(
        "reports",
        *[(403, {"error": {"code": 403,
                           "message": "The API has not been used in project 9 before "
                                      "or it is disabled.",
                           "errors": [{"reason": "accessNotConfigured"}]}})] * 4,
    )

    with pytest.raises(tasks.TaskFailure) as caught:
        ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    assert caught.value.code == "youtube.analyticsNotEnabled"
    assert "console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com" in caught.value.fix


def test_every_failure_code_has_a_fix_and_a_plain_reason() -> None:
    codes = [
        "youtube.noClientSecret",
        "youtube.notConnected",
        "youtube.reauth",
        "youtube.accessDenied",
        "youtube.analyticsNotEnabled",
        "youtube.quotaExceeded",
        "youtube.forbidden",
        "youtube.wrongChannel",
        "youtube.authTimeout",
        "youtube.network",
        "youtube.unknown",
    ]
    for code in codes:
        problem = ya.failure(code, "detail here")
        assert problem.code == code
        assert problem.reason and problem.reason[0].isupper(), code
        assert problem.fix, code
        assert "detail here" in problem.detail


def test_no_secret_reaches_any_file_but_the_token(
    google: FakeGoogle, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    google.retention_points = {"vid0000001": [(0.0, 1.0), (0.5, 0.4)]}
    seeded(google, root)
    # Same reason as the cooldown test: main() uses the real clock.
    ya.refresh(root, now=dt.datetime.now(dt.UTC))
    assert ya.main(["status", "--json", "--root", str(root)]) == 0
    assert ya.main(["refresh", "--root", str(root)]) == 3  # prints the cooldown line
    captured = capsys.readouterr()

    for text in (captured.out, captured.err):
        assert ACCESS not in text
        assert REFRESH not in text
        assert CLIENT_SECRET not in text

    secrets = (ACCESS, REFRESH, CLIENT_SECRET)
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        body = path.read_text(encoding="utf-8", errors="replace")
        for secret in secrets:
            assert secret not in body, f"{secret[:8]}... leaked into {path}"

    token_file = ya.token_path()
    tokens = token_file.read_text(encoding="utf-8")
    assert REFRESH in tokens  # the one legitimate home for it


def test_a_failure_detail_is_redacted_before_it_is_shown(
    google: FakeGoogle, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seeded(google, root)
    google.fail(
        "reports",
        *[(401, {"error": {"code": 401, "message": f"Invalid Credentials {ACCESS}",
                           "errors": [{"reason": "authError"}]}})] * 4,
    )

    assert ya.main(["refresh", "--force", "--root", str(root)]) == 1
    printed = capsys.readouterr()
    assert ACCESS not in printed.err
    assert "<redacted>" in printed.err


def test_redact_covers_every_google_token_shape() -> None:
    text = f"{ACCESS} {REFRESH} {CLIENT_SECRET} and bearer abc"
    cleaned = ya.redact(text)
    for secret in (ACCESS, REFRESH, CLIENT_SECRET):
        assert secret not in cleaned


# --- the Learn CSV ------------------------------------------------------------


def test_the_retention_csv_parses_with_studio_learn(
    google: FakeGoogle, root: Path
) -> None:
    google.retention_points = {
        "vid0000001": [(0.0, 1.0), (0.25, 0.7234), (0.5, 0.4021), (1.0, 0.21)]
    }
    seeded(google, root)
    ya.refresh(root, now=NOW)

    text = ya.retention_csv(root, "vid0000001", 592)
    points, fractional = learn.parse_retention_csv(text)

    assert len(points) == 4
    assert points[0][0] == pytest.approx(0.0)
    assert points[-1][0] == pytest.approx(592.0)
    assert points[0][1] == pytest.approx(100.0)
    assert points[1][1] == pytest.approx(72.34)


def test_the_retention_csv_refuses_a_missing_or_empty_curve(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    ya.refresh(root, now=NOW)  # every curve comes back empty

    with pytest.raises(ValueError, match="empty"):
        ya.retention_csv(root, "vid0000002", 886)
    with pytest.raises(ValueError, match="no cached"):
        ya.retention_csv(root, "vid9999999", 100)
    with pytest.raises(ValueError):
        ya.retention_csv(root, "../../etc/passwd", 100)


# --- summary ------------------------------------------------------------------


def test_summary_reports_the_connection_the_data_and_the_curves(
    google: FakeGoogle, root: Path
) -> None:
    google.retention_points = {"vid0000001": [(0.0, 1.0), (0.5, 0.4)]}
    seeded(google, root)
    ya.refresh(root, now=NOW)

    report = ya.summary(root, now=NOW + dt.timedelta(hours=1))

    assert report["connected"] is True
    assert report["scopes"] == list(ya.SCOPES)
    assert report["latest_at"] == NOW.isoformat()
    assert report["next_refresh_in"] == int(5 * 3600)
    assert report["videos"] == len(VIDEOS)
    assert report["traffic_sources"] == 2
    assert report["retention"]["vid0000001"]["points"] == 2
    assert report["retention"]["vid0000002"]["empty"] is True
    body = json.dumps(report)
    assert REFRESH not in body and ACCESS not in body


def test_summary_before_any_refresh_says_so(root: Path) -> None:
    report = ya.summary(root, now=NOW)

    assert report["connected"] is False
    assert report["latest_at"] is None
    assert report["next_refresh_in"] == 0
    assert report["videos"] == 0
    assert report["retention"] == {}


# --- the CLI ------------------------------------------------------------------


def test_the_default_command_is_refresh(
    google: FakeGoogle, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seeded(google, root)

    assert ya.main(["--root", str(root), "--force"]) == 0

    printed = capsys.readouterr().out
    assert f"{len(VIDEOS)} videos" in printed
    assert "latest.json" in printed


def test_probe_without_a_token_is_not_connected(root: Path) -> None:
    write_client_secret()
    with pytest.raises(tasks.TaskFailure) as caught:
        ya.probe(root, moment=NOW)
    assert caught.value.code == "youtube.notConnected"


def test_a_task_step_is_reported_for_each_request(
    google: FakeGoogle, root: Path
) -> None:
    google.retention_points = {"vid0000001": [(0.0, 1.0), (0.5, 0.4)]}
    seeded(google, root)
    google.requests.clear()

    ya.refresh(root, now=NOW)

    done = [row for row in tasks.list_tasks(root) if row["title"] == ya.TASK_TITLE]
    assert done, "the refresh should leave a task record"
    steps = done[0]["steps"]
    names = [str(step.get("name") or "") for step in steps]
    assert any("channels.list" in name for name in names)
    assert any("reports.query" in name for name in names)
    assert all(step.get("status") == "done" for step in steps), names


# --- data_through: views per day ----------------------------------------------


def test_a_refresh_asks_for_views_per_day_and_records_the_newest_day(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    google.requests.clear()

    payload = ya.refresh(root, now=NOW + dt.timedelta(minutes=1))

    day_queries = [row for row in report_queries(google) if row.get("dimensions") == "day"]
    assert len(day_queries) == 1
    query = day_queries[0]
    assert query["metrics"] == "views"
    assert query["sort"] == "day"
    assert query["startDate"] == "2026-11-16"  # 14 days back, today included
    assert query["endDate"] == "2026-11-29"
    assert payload["data_through"] == "2026-11-27"
    assert latest(root)["data_through"] == "2026-11-27"


def test_an_empty_day_report_leaves_data_through_null_not_a_guess(
    google: FakeGoogle, root: Path
) -> None:
    google.daily = []
    seeded(google, root)

    payload = ya.refresh(root, now=NOW)

    assert payload["data_through"] is None


def test_a_day_report_without_a_day_column_is_never_read_as_a_date(
    google: FakeGoogle, root: Path
) -> None:
    assert ya._last_day({}) is None
    assert ya._last_day({"columnHeaders": [{"name": "views"}], "rows": [[10]]}) is None
    assert ya._last_day(
        {
            "columnHeaders": [{"name": "day"}, {"name": "views"}],
            "rows": [["2026-11-25", 1], ["2026-11-28", 2], ["not-a-day", 3]],
        }
    ) == "2026-11-28"


# --- the probe: a 5xx is unknown, not unavailable ------------------------------


def test_a_500_during_the_probe_is_unknown_and_tried_on_other_videos(
    google: FakeGoogle, root: Path
) -> None:
    snapshots = root / "research" / "channel-audit" / "api" / "snapshots"
    snapshots.mkdir(parents=True)
    (snapshots / "20261129T120000Z.json").write_text(
        json.dumps(
            {"videos": [{"id": "vid0000001"}, {"id": "vid0000002"}, {"id": "vid0000003"}]}
        ),
        encoding="utf-8",
    )
    google.retention_points = {"vid0000003": [(0.0, 1.0), (0.5, 0.6)]}
    # The first video answers 500 twice: the retry, then the probe moves on.
    google.fail_videos = {
        "vid0000001": [(500, {"error": {"message": "Backend Error"}})] * 2,
        "vid0000002": [(500, {"error": {"message": "Backend Error"}})] * 2,
    }
    connect(google, root)

    report = ya.probe(root, moment=NOW)

    retention = report["groups"]["retention"]
    assert retention["available"] is True
    assert retention["probed_video"] == "vid0000003"
    assert "retention" in report["available"]
    tried = [
        (row.get("filters") or "").replace("video==", "")
        for row in report_queries(google)
        if row.get("dimensions") == "elapsedVideoTimeRatio"
    ]
    assert tried == ["vid0000001", "vid0000001", "vid0000002", "vid0000002", "vid0000003"]


def test_a_500_on_every_tried_video_is_unknown_and_never_unavailable(
    google: FakeGoogle, root: Path
) -> None:
    snapshots = root / "research" / "channel-audit" / "api" / "snapshots"
    snapshots.mkdir(parents=True)
    (snapshots / "20261129T120000Z.json").write_text(
        json.dumps(
            {"videos": [{"id": "vid0000001"}, {"id": "vid0000002"}, {"id": "vid0000003"},
                        {"id": "vid0000004"}]}
        ),
        encoding="utf-8",
    )
    google.fail_videos = {
        video: [(500, {"error": {"message": "Backend Error"}})] * 4
        for video in ("vid0000001", "vid0000002", "vid0000003", "vid0000004")
    }
    connect(google, root)

    report = ya.probe(root, moment=NOW)

    retention = report["groups"]["retention"]
    assert retention["available"] is None  # unknown, not a refusal
    assert retention["tried_videos"] == ["vid0000001", "vid0000002", "vid0000003"]
    assert "unknown" in retention["error"]
    assert "retention" not in report["available"]


def test_a_400_unknown_identifier_still_marks_retention_unavailable(
    google: FakeGoogle, root: Path
) -> None:
    snapshots = root / "research" / "channel-audit" / "api" / "snapshots"
    snapshots.mkdir(parents=True)
    (snapshots / "20261129T120000Z.json").write_text(
        json.dumps({"videos": [{"id": "vid0000001"}, {"id": "vid0000002"}]}),
        encoding="utf-8",
    )
    refusal = (
        400,
        {
            "error": {
                "code": 400,
                "message": "The query is not supported. unknown identifier",
                "errors": [{"reason": "unknown", "message": "unknown identifier"}],
            }
        },
    )
    google.fail_videos = {"vid0000001": [refusal], "vid0000002": [refusal]}
    connect(google, root)

    report = ya.probe(root, moment=NOW)

    retention = report["groups"]["retention"]
    assert retention["available"] is False
    assert "retention" not in report["available"]
    # A refusal is an answer: the other video is not tried.
    tried = [
        row for row in report_queries(google)
        if row.get("dimensions") == "elapsedVideoTimeRatio"
    ]
    assert len(tried) == 1


def test_a_refresh_with_a_real_curve_marks_retention_available_again(
    google: FakeGoogle, root: Path
) -> None:
    # The stored probe said unavailable (a 500 in the real run); the curve proves otherwise.
    seeded(google, root)
    path = analytic_files(root) / "capabilities.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved["groups"]["retention"] = {
        "available": False,
        "metrics": [],
        "missing": ["audienceWatchRatio"],
        "error": "probe: retention: HTTP 500 (internalError)",
    }
    saved["available"] = [name for name in saved["available"] if name != "retention"]
    path.write_text(json.dumps(saved), encoding="utf-8")
    google.retention_points = {"vid0000001": [(0.0, 1.08), (0.5, 0.6)]}
    google.requests.clear()

    ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    after = json.loads(path.read_text(encoding="utf-8"))
    assert after["groups"]["retention"]["available"] is True
    assert "retention" in after["available"]
    assert after["groups"]["retention"]["confirmed_by"]


def test_a_refresh_with_only_empty_curves_leaves_retention_as_the_probe_left_it(
    google: FakeGoogle, root: Path
) -> None:
    seeded(google, root)
    path = analytic_files(root) / "capabilities.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved["groups"]["retention"]["available"] = False
    path.write_text(json.dumps(saved), encoding="utf-8")
    google.requests.clear()

    ya.refresh(root, force=True, now=NOW + dt.timedelta(minutes=1))

    after = json.loads(path.read_text(encoding="utf-8"))
    assert after["groups"]["retention"]["available"] is False
