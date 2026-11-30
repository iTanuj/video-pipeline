"""`tools/channel-stats/yt_api.py`: three requests a refresh, and every failure says why.

No real network: a local `http.server` on 127.0.0.1 pretends to be the YouTube Data
API, and an autouse fixture refuses any URL that is not that server.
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

from studio import package, tasks

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "channel-stats" / "yt_api.py"
NOW = dt.datetime(2026, 11, 29, 12, 0, tzinfo=dt.UTC)
API_KEY = "AIzaSyTESTONLY0123456789abcdefghijklmnop"

CHANNEL_YAML = """
name: Lever Theory
handle: "@LeverTheory"
youtube_url: https://www.youtube.com/@TheWhatIfClubTV
lane:
  id: whatif-science
  promise: "What if ... : science what-ifs"
  primary_format: short
  premise_voice: second-person
  long_form:
    rule: expand-a-winner
    beat: median
    stats_file: research/channel-audit/public/videos.json
    stats_max_age_days: 7
  reach_risk_terms: [poison]
  film_styles: []
"""


def _module():
    spec = importlib.util.spec_from_file_location("yt_api_tool", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


yt = _module()


# --- the fake API -------------------------------------------------------------


def _video(
    vid: str,
    *,
    title: str = "A video",
    published: str = "2026-11-16T12:00:00Z",
    duration: str = "PT55S",
    views: Any = 592,
    likes: Any = 7,
    comments: Any = 1,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    statistics: dict[str, str] = {}
    if views is not None:
        statistics["viewCount"] = str(views)
    if likes is not None:
        statistics["likeCount"] = str(likes)
    if comments is not None:
        statistics["commentCount"] = str(comments)
    return {
        "id": vid,
        "snippet": {
            "title": title,
            "description": f"{title} description",
            "publishedAt": published,
            "tags": tags or ["science"],
            "thumbnails": {
                "default": {"url": f"https://example.test/{vid}/default.jpg"},
                "maxres": {"url": f"https://example.test/{vid}/maxres.jpg"},
            },
        },
        "statistics": statistics,
        "contentDetails": {"duration": duration},
    }


class FakeYouTube:
    """A tiny stand-in for the three endpoints, including ETags and failure injection."""

    def __init__(self) -> None:
        self.channel_id = "UC_test_channel"
        self.title = "Lever Theory"
        self.description = "Every system has a hidden lever."
        self.subscribers: Any = 8
        self.channel_views: Any = 1234
        self.uploads = "UU_test_channel"
        self.order: list[str] = []
        self.videos: dict[str, Any] = {}
        self.failures: dict[str, list[tuple[int, Any]]] = {}
        self.requests: list[dict[str, Any]] = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.state = self  # type: ignore[attr-defined]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    # lifecycle
    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}/youtube/v3"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def add(self, *videos: dict[str, Any]) -> FakeYouTube:
        for video in videos:
            self.order.append(video["id"])
            self.videos[video["id"]] = video
        return self

    def fail(self, endpoint: str, *responses: tuple[int, Any]) -> FakeYouTube:
        self.failures.setdefault(endpoint, []).extend(responses)
        return self

    def endpoints(self) -> list[str]:
        return [row["endpoint"] for row in self.requests]

    # routing
    def respond(
        self, endpoint: str, query: dict[str, str], headers: dict[str, str]
    ) -> tuple[int, Any]:
        queued = self.failures.get(endpoint)
        if queued:
            status, body = queued.pop(0)
            return status, body
        if endpoint == "channels":
            statistics: dict[str, Any] = {
                "viewCount": str(self.channel_views),
                "videoCount": str(len(self.order)),
            }
            if self.subscribers is not None:
                statistics["subscriberCount"] = str(self.subscribers)
            return 200, {
                "items": [
                    {
                        "id": self.channel_id,
                        "snippet": {"title": self.title, "description": self.description},
                        "statistics": statistics,
                        "contentDetails": {"relatedPlaylists": {"uploads": self.uploads}},
                    }
                ]
            }
        if endpoint == "playlistItems":
            start = int(query.get("pageToken") or 0)
            page = self.order[start:start + 50]
            body: dict[str, Any] = {
                "items": [
                    {"contentDetails": {"videoId": vid, "videoPublishedAt": "2026-11-16T12:00:00Z"}}
                    for vid in page
                ]
            }
            if start + 50 < len(self.order):
                body["nextPageToken"] = str(start + 50)
            return 200, body
        if endpoint == "videos":
            wanted = [part for part in (query.get("id") or "").split(",") if part]
            return 200, {"items": [self.videos[vid] for vid in wanted if vid in self.videos]}
        return 400, {"error": {"message": f"no endpoint {endpoint}"}}


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args: Any) -> None:  # keep the test output clean
        return

    def do_GET(self) -> None:  # noqa: N802 - http.server names it
        parsed = urllib.parse.urlparse(self.path)
        endpoint = parsed.path.rstrip("/").rsplit("/", 1)[-1]
        query = dict(urllib.parse.parse_qsl(parsed.query))
        headers = {key.lower(): value for key, value in self.headers.items()}
        state: FakeYouTube = self.server.state  # type: ignore[attr-defined]
        state.requests.append(
            {"endpoint": endpoint, "query": query, "headers": headers, "path": self.path}
        )
        status, body = state.respond(endpoint, query, headers)
        payload = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        etag = f'"{endpoint}-{len(payload)}-{hash(payload) & 0xFFFF}"'
        if status == 200 and headers.get("if-none-match") == etag:
            self._write(304, b"", {"ETag": etag})
            return
        if status == 200:
            self._write(status, payload, {"ETag": etag, "Content-Type": "application/json"})
        else:
            extra = {}
            if isinstance(body, dict) and body.get("location"):
                extra["Location"] = str(body["location"])
            self._write(status, payload, {"Content-Type": "application/json", **extra})

    def _write(self, status: int, body: bytes, headers: dict[str, str]) -> None:
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        if status != 304:
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if status != 304:
            self.wfile.write(body)


@pytest.fixture(autouse=True)
def _local_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test may reach the internet, even by forgetting to set YT_API_BASE."""
    real = urllib.request.OpenerDirector.open

    def guard(instance: Any, fullurl: Any, *args: Any, **kwargs: Any) -> Any:
        url = fullurl.full_url if hasattr(fullurl, "full_url") else str(fullurl)
        assert url.startswith("http://127.0.0.1:"), f"real network call: {url}"
        return real(instance, fullurl, *args, **kwargs)

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", guard)
    monkeypatch.setattr(yt.time, "sleep", lambda seconds: None)


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> FakeYouTube:
    server = FakeYouTube()
    monkeypatch.setenv("YOUTUBE_API_KEY", API_KEY)
    monkeypatch.setenv("YT_API_BASE", server.base)
    try:
        yield server
    finally:
        server.close()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "channel.yaml").write_text(CHANNEL_YAML, encoding="utf-8")
    return tmp_path


def public(root: Path) -> Path:
    return root / "research" / "channel-audit" / "public"


def api_dir(root: Path) -> Path:
    return root / "research" / "channel-audit" / "api"


def three_videos(server: FakeYouTube) -> FakeYouTube:
    return server.add(
        _video("s1", title="If Ants Disappeared?", duration="PT55S", views=592),
        _video("s2", title="What if you could hear everything?", duration="PT59S", views=886),
        _video(
            "v1",
            title="A long video",
            duration="PT10M2S",
            views=13,
            likes=None,
            comments=None,
            published="2026-11-10T09:30:00Z",
        ),
    )


def _job_failure(root: Path) -> dict[str, Any]:
    rows = tasks.list_tasks(root, status="failed", limit=1)
    assert rows, "the refresh left no failed task behind"
    return rows[0]["failure"]


# --- the happy path -----------------------------------------------------------


def test_a_16_video_refresh_is_exactly_three_requests(api, root: Path) -> None:
    for index in range(16):
        api.add(_video(f"v{index}", title=f"Video {index}", views=100 + index))
    result = yt.refresh(root, now=NOW)

    assert result["requests"] == 3
    assert [row["endpoint"] for row in api.requests] == ["channels", "playlistItems", "videos"]
    assert api.requests[0]["query"]["forHandle"] == "@TheWhatIfClubTV"
    assert "fields" in api.requests[0]["query"]
    assert "fields" in api.requests[1]["query"]
    assert "fields" in api.requests[2]["query"]
    assert api.requests[2]["query"]["id"].count(",") == 15

    # The key travels in the header and nowhere else.
    for row in api.requests:
        assert row["headers"]["x-goog-api-key"] == API_KEY
        assert "key" not in row["query"]
        assert API_KEY not in row["path"]

    # One task, one step per request, each noting its item count.
    job = max(tasks.list_tasks(root), key=lambda row: row["started"])
    assert job["title"] == "Refresh channel numbers"
    assert job["status"] == "done"
    steps = [(step["name"], step["detail"]) for step in job["steps"]]
    assert steps == [
        ("channels.list (@TheWhatIfClubTV)", "1 item(s)"),
        ("playlistItems.list (page 1)", "16 item(s)"),
        ("videos.list (16 ids)", "16 item(s)"),
    ]


def test_a_refresh_cannot_start_inside_the_cache_cooldown_write(api, root: Path) -> None:
    """The cached channel id is reused by the next refresh (by `id`, not `forHandle`)."""
    three_videos(api)
    yt.refresh(root, now=NOW)
    cached = json.loads((api_dir(root) / "cache.json").read_text(encoding="utf-8"))
    assert cached["channel_id"] == "UC_test_channel"
    api.requests.clear()
    yt.refresh(root, force=True, now=NOW + dt.timedelta(minutes=20))
    assert api.requests[0]["query"]["id"] == "UC_test_channel"
    assert "forHandle" not in api.requests[0]["query"]


def test_sixty_videos_page_and_batch_as_expected(api, root: Path) -> None:
    for index in range(60):
        api.add(_video(f"v{index:02d}", views=10 + index))
    result = yt.refresh(root, now=NOW)

    assert [row["endpoint"] for row in api.requests] == [
        "channels", "playlistItems", "playlistItems", "videos", "videos",
    ]
    assert api.requests[2]["query"]["pageToken"] == "50"
    sizes = [len(row["query"]["id"].split(",")) for row in api.requests[3:]]
    assert sizes == [50, 10]
    assert result["requests"] == 5
    rows = json.loads((public(root) / "videos.json").read_text(encoding="utf-8"))
    assert len(rows) == 60


def test_outputs_have_the_pull_py_shape_and_check_lane_accepts_them(api, root: Path) -> None:
    three_videos(api)
    yt.refresh(root, now=NOW)

    rows = json.loads((public(root) / "videos.json").read_text(encoding="utf-8"))
    assert [row["id"] for row in rows] == ["v1", "s1", "s2"]  # oldest upload first
    assert set(rows[0]) == {
        "id", "tab", "title", "upload_date", "duration", "view_count", "like_count",
        "comment_count", "description", "tags", "thumbnail", "webpage_url",
        "days_since_upload", "views_per_day",
    }
    v1, s1, s2 = rows
    assert (v1["tab"], v1["upload_date"], v1["duration"]) == ("long", "20261110", 602)
    assert (s1["tab"], s1["upload_date"], s1["duration"]) == ("short", "20261116", 55)
    assert s1["days_since_upload"] == 13
    assert s1["views_per_day"] == round(592 / 14, 3)
    assert s1["thumbnail"] == "https://example.test/s1/maxres.jpg"
    assert s1["webpage_url"] == "https://www.youtube.com/watch?v=s1"
    # Hidden counts are null, never 0.
    assert v1["like_count"] is None and v1["comment_count"] is None
    assert s2["like_count"] == 7

    header = (public(root) / "videos.csv").read_text(encoding="utf-8").splitlines()
    assert header[0].startswith("id,tab,title,upload_date,duration,view_count")
    assert "description" not in header[0]
    assert len(header) == 4

    channel = json.loads((public(root) / "channel.json").read_text(encoding="utf-8"))
    assert channel["channel_follower_count"] == 8
    assert channel["channel"] == "Lever Theory"
    assert channel["channel_url"] == "https://www.youtube.com/@TheWhatIfClubTV"

    snapshot = json.loads((api_dir(root) / "snapshots").glob("*.json").__next__().read_text(encoding="utf-8"))
    assert set(snapshot["channel"]) == {"id", "title", "subscribers", "views", "video_count"}
    assert set(snapshot["videos"][0]) == {
        "id", "tab", "title", "upload_date", "duration", "view_count", "like_count",
        "comment_count", "thumbnail", "webpage_url",
    }
    assert snapshot["at"].startswith("2026-11-29T12:00")

    # The lane check reads the same file and finds a Short above the median.
    assert package.read_stats(public(root) / "videos.json")
    results = {
        row.rule: row
        for row in package.check_lane(
            root,
            topic="What if you could hear everything?",
            fmt="long",
            from_short="s2",
        )
    }
    assert results["L1"].status == "PASS", results["L1"].message
    assert "886" in results["L1"].message


def test_quota_counts_units_per_pacific_day(api, root: Path) -> None:
    three_videos(api)
    yt.refresh(root, now=NOW)
    quota = json.loads((api_dir(root) / "quota.json").read_text(encoding="utf-8"))
    assert quota["days"] == {"2026-11-29": 3}  # 04:00 in Los Angeles
    yt.refresh(root, force=True, now=NOW + dt.timedelta(hours=21))  # 01:00 next day there
    quota = json.loads((api_dir(root) / "quota.json").read_text(encoding="utf-8"))
    assert quota["days"] == {"2026-11-29": 3, "2026-11-30": 3}
    assert yt.quota_used_today(root, now=NOW) == 3


# --- cooldown -----------------------------------------------------------------


def test_cooldown_sends_no_request(api, root: Path) -> None:
    three_videos(api)
    yt.refresh(root, now=NOW)
    api.requests.clear()
    quota_before = (api_dir(root) / "quota.json").read_text(encoding="utf-8")

    with pytest.raises(yt.Cooldown) as caught:
        yt.refresh(root, now=NOW + dt.timedelta(minutes=5))

    assert str(caught.value) == "Next refresh in 10 min"
    assert api.requests == []
    assert (api_dir(root) / "quota.json").read_text(encoding="utf-8") == quota_before
    assert yt.summary(root, now=NOW + dt.timedelta(minutes=5))["next_refresh_in"] == 600


def test_cli_cooldown_exits_three(api, root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    three_videos(api)
    yt.refresh(root)  # real clock, so the cooldown is certainly running
    api.requests.clear()

    assert yt.main(["--root", str(root)]) == 3
    out = capsys.readouterr()
    assert "Next refresh in" in out.out
    assert api.requests == []


def test_force_overrides_the_cooldown(api, root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    three_videos(api)
    yt.refresh(root)
    api.requests.clear()

    assert yt.main(["--root", str(root), "--force", "--json"]) == 0
    assert len(api.requests) == 3
    payload = json.loads(capsys.readouterr().out)
    assert payload["requests"] == 3


def test_a_failed_refresh_does_not_start_the_cooldown(api, root: Path) -> None:
    three_videos(api)
    api.fail("videos", (403, {"error": {"errors": [{"reason": "quotaExceeded"}]}}))
    with pytest.raises(tasks.TaskFailure):
        yt.refresh(root, now=NOW)
    api.failures.clear()
    result = yt.refresh(root, now=NOW + dt.timedelta(minutes=1))
    assert result["requests"] == 3


# --- ETag ---------------------------------------------------------------------


def test_etag_304_reuses_the_cached_body_and_counts_as_a_request(api, root: Path) -> None:
    three_videos(api)
    yt.refresh(root, now=NOW)
    first = (public(root) / "videos.json").read_text(encoding="utf-8")
    api.requests.clear()

    result = yt.refresh(root, force=True, now=NOW + dt.timedelta(minutes=20))

    assert [row["headers"].get("if-none-match") for row in api.requests] != [None, None, None]
    assert (public(root) / "videos.json").read_text(encoding="utf-8") == first
    assert result["requests"] == 3
    assert result["quota_used_today"] == 6
    task = max(tasks.list_tasks(root), key=lambda row: row["started"])
    assert "304" in json.dumps(task["steps"])


# --- failures -----------------------------------------------------------------


ERROR_CASES: tuple[tuple[str, int, dict[str, Any], str, str], ...] = (
    (
        "keyInvalid",
        400,
        {"error": {"errors": [{"reason": "keyInvalid"}], "message": "Bad Request"}},
        "youtube.keyInvalid",
        "Credentials",
    ),
    (
        "API_KEY_INVALID",
        400,
        {"error": {"errors": [{"reason": "API_KEY_INVALID"}]}},
        "youtube.keyInvalid",
        "Google Cloud Console",
    ),
    (
        "accessNotConfigured",
        403,
        {"error": {"errors": [{"reason": "accessNotConfigured"}]}},
        "youtube.notEnabled",
        "console.cloud.google.com/apis/library/youtube.googleapis.com",
    ),
    (
        "SERVICE_DISABLED in details",
        403,
        {"error": {"message": "disabled", "details": [{"reason": "SERVICE_DISABLED"}]}},
        "youtube.notEnabled",
        "Enable",
    ),
    (
        "quotaExceeded",
        403,
        {"error": {"errors": [{"reason": "quotaExceeded"}], "message": "quota"}},
        "youtube.quotaExceeded",
        "midnight Pacific",
    ),
    (
        "dailyLimitExceeded",
        403,
        {"error": {"errors": [{"reason": "dailyLimitExceeded"}]}},
        "youtube.quotaExceeded",
        "midnight Pacific",
    ),
    (
        "rateLimitExceeded",
        403,
        {"error": {"errors": [{"reason": "rateLimitExceeded"}]}},
        "youtube.quotaExceeded",
        "midnight Pacific",
    ),
    (
        "ipRefererBlocked",
        403,
        {"error": {"errors": [{"reason": "ipRefererBlocked"}]}},
        "youtube.keyRestricted",
        "restrictions",
    ),
    (
        "API_KEY_HTTP_REFERRER_BLOCKED",
        403,
        {"error": {"errors": [{"reason": "API_KEY_HTTP_REFERRER_BLOCKED"}]}},
        "youtube.keyRestricted",
        "restrictions",
    ),
    (
        "API_KEY_SERVICE_BLOCKED",
        403,
        {"error": {"errors": [{"reason": "API_KEY_SERVICE_BLOCKED"}]}},
        "youtube.keyRestricted",
        "restrictions",
    ),
    (
        "forbidden",
        403,
        {"error": {"errors": [{"reason": "forbidden"}]}},
        "youtube.keyRestricted",
        "restrictions",
    ),
    (
        "message only: quota",
        403,
        {"error": {"message": "You have exceeded your daily quota."}},
        "youtube.quotaExceeded",
        "midnight Pacific",
    ),
    (
        "message only: key",
        400,
        {"error": {"message": "API key not valid. Please pass a valid API key."}},
        "youtube.keyInvalid",
        "Credentials",
    ),
    (
        "message only: disabled",
        403,
        {"error": {"message": "YouTube Data API v3 has not been used in project 12 before or it is disabled."}},
        "youtube.notEnabled",
        "Enable",
    ),
    (
        "unknown",
        400,
        {"error": {"message": "something new"}},
        "youtube.unknown",
        "Read the detail",
    ),
)


@pytest.mark.parametrize("label, status, body, code, fix_hint", ERROR_CASES)
def test_each_error_maps_to_a_code_and_a_fix(
    api, root: Path, label: str, status: int, body: dict[str, Any], code: str, fix_hint: str
) -> None:
    three_videos(api)
    api.fail("videos", (status, body))

    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)

    failure = caught.value
    assert failure.code == code, label
    assert fix_hint in failure.fix, label
    assert failure.detail
    record = _job_failure(root)
    assert record["code"] == code
    assert record["fix"] == failure.fix


def test_missing_key_sends_no_request(api, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    three_videos(api)
    monkeypatch.delenv("YOUTUBE_API_KEY")

    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)

    assert caught.value.code == "youtube.noKey"
    assert "export YOUTUBE_API_KEY" in caught.value.fix
    assert api.requests == []
    assert _job_failure(root)["code"] == "youtube.noKey"


def test_unknown_channel_is_reported(api, root: Path) -> None:
    api.add(_video("s1"))
    api.fail("channels", (200, {"items": []}))

    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)

    assert caught.value.code == "youtube.channelNotFound"
    assert "youtube_url" in caught.value.fix


def test_a_404_is_channel_not_found(api, root: Path) -> None:
    three_videos(api)
    api.fail("playlistItems", (404, {"error": {"message": "playlist not found"}}))
    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)
    assert caught.value.code == "youtube.channelNotFound"


def test_a_5xx_is_retried_once(api, root: Path) -> None:
    three_videos(api)
    api.fail("channels", (503, {"error": {"message": "backend error"}}))

    result = yt.refresh(root, now=NOW)

    assert result["requests"] == 4
    assert [row["endpoint"] for row in api.requests] == [
        "channels", "channels", "playlistItems", "videos",
    ]
    assert (public(root) / "videos.json").is_file()


def test_a_5xx_twice_is_youtube_server(api, root: Path) -> None:
    three_videos(api)
    api.fail("channels", (503, {"error": {}}), (503, {"error": {}}))

    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)

    assert caught.value.code == "youtube.server"
    assert len(api.requests) == 2


def test_a_dead_host_is_youtube_network(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YOUTUBE_API_KEY", API_KEY)
    monkeypatch.setenv("YT_API_BASE", "http://127.0.0.1:1/youtube/v3")

    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)

    assert caught.value.code == "youtube.network"
    assert "internet connection" in caught.value.fix


def test_a_failed_refresh_leaves_every_previous_output_untouched(api, root: Path) -> None:
    three_videos(api)
    yt.refresh(root, now=NOW)
    before = {
        path.name: path.read_bytes()
        for path in public(root).iterdir()
        if path.is_file()
    }
    snapshots = sorted((api_dir(root) / "snapshots").iterdir())
    cache_before = (api_dir(root) / "cache.json").read_bytes()

    api.add(_video("new1", title="Brand new", views=999))
    api.fail("videos", (403, {"error": {"errors": [{"reason": "quotaExceeded"}]}}))
    with pytest.raises(tasks.TaskFailure):
        yt.refresh(root, force=True, now=NOW + dt.timedelta(minutes=20))

    after = {path.name: path.read_bytes() for path in public(root).iterdir() if path.is_file()}
    assert after == before
    assert sorted((api_dir(root) / "snapshots").iterdir()) == snapshots
    assert (api_dir(root) / "cache.json").read_bytes() == cache_before


# --- the key never lands anywhere --------------------------------------------


def test_the_key_never_reaches_a_file_or_the_output(
    api, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    three_videos(api)
    # Google echoes the key back in an error body, the worst case.
    api.fail("videos", (400, {"error": {"message": f"key {API_KEY} is invalid"}}))

    assert yt.main(["--root", str(root), "--force"]) == 1
    captured = capsys.readouterr()
    assert API_KEY not in captured.out + captured.err
    assert "<redacted>" in captured.err

    # The success path too, including a 304 refresh.
    api.failures.clear()
    assert yt.main(["--root", str(root), "--force"]) == 0
    api.requests.clear()
    assert yt.main(["--root", str(root), "--force"]) == 0
    captured = capsys.readouterr()
    assert API_KEY not in captured.out + captured.err

    for path in root.rglob("*"):
        if path.is_file():
            body = path.read_bytes()
            assert API_KEY.encode() not in body, f"key leaked into {path}"
            assert b"X-goog-api-key" not in body


# --- summary ------------------------------------------------------------------


def test_summary_reads_files_and_reports_changes(api, root: Path) -> None:
    three_videos(api)
    yt.refresh(root, now=NOW)

    api.videos["s1"]["statistics"]["viewCount"] = "700"
    api.subscribers = 9
    api.channel_views = 1400
    api.requests.clear()
    yt.refresh(root, force=True, now=NOW + dt.timedelta(minutes=30))

    api.requests.clear()
    report = yt.summary(root, now=NOW + dt.timedelta(minutes=31))
    assert report["videos"] == 3
    assert report["video_changes"]["s1"] == 108
    assert report["video_changes"]["s2"] == 0
    assert report["subscriber_change"] == 1
    assert report["view_change"] == 166
    assert report["quota_used_today"] == 6
    assert report["next_refresh_in"] == 14 * 60
    assert report["snapshot"].endswith("Z.json")
    assert report["age_seconds"] is not None
    assert [point["views"] for point in report["history"]["s1"]] == [592, 700]
    assert all(len(points) <= 30 for points in report["history"].values())
    assert api.requests == []  # summary reads files only


def fake_snapshot(folder: Path, index: int, *, views: int = 100) -> Path:
    """One snapshot file named like the real ones, `index` minutes after 2026-11-01."""
    moment = dt.datetime(2026, 11, 1, tzinfo=dt.UTC) + dt.timedelta(minutes=index)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{moment.strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(
        json.dumps(
            {
                "at": moment.isoformat(),
                "channel": {
                    "id": "UC_test_channel",
                    "title": "T",
                    "subscribers": 1,
                    "views": 1,
                    "video_count": 1,
                },
                "videos": [{"id": "s1", "view_count": views}],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_snapshot_history_is_capped_at_thirty_points(api, root: Path) -> None:
    folder = api_dir(root) / "snapshots"
    for index in range(35):
        fake_snapshot(folder, index, views=100 + index)

    report = yt.summary(root, now=NOW)

    assert len(report["history"]["s1"]) == 30
    assert report["history"]["s1"][0]["views"] == 105
    assert report["history"]["s1"][-1]["views"] == 134


def test_only_the_newest_400_snapshots_are_kept(api, root: Path) -> None:
    three_videos(api)
    folder = api_dir(root) / "snapshots"
    for index in range(405):
        fake_snapshot(folder, index)
    (folder / "not-a-snapshot.json").write_text("{}", encoding="utf-8")

    yt.refresh(root, now=NOW)

    kept = [path.name for path in folder.iterdir()]
    assert len([name for name in kept if name != "not-a-snapshot.json"]) == 400
    assert "not-a-snapshot.json" in kept
    assert "20261129T120000Z.json" in kept


# --- the CLI surface ----------------------------------------------------------


def test_cli_reports_a_failure_with_the_fix(
    api, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    three_videos(api)
    api.fail("channels", (403, {"error": {"errors": [{"reason": "accessNotConfigured"}]}}))

    assert yt.main(["--root", str(root)]) == 1
    captured = capsys.readouterr()
    assert "YouTube Data API v3 is not enabled" in captured.err
    assert "youtube.googleapis.com" in captured.err


def test_channel_handle_comes_from_config(api, root: Path) -> None:
    assert yt.channel_handle(root) == "@TheWhatIfClubTV"
    assert yt.channel_url(root) == "https://www.youtube.com/@TheWhatIfClubTV"
    (root / "config" / "channel.yaml").write_text("name: X\n", encoding="utf-8")
    assert yt.channel_handle(root) == "@TheWhatIfClubTV"


def test_duration_and_date_helpers() -> None:
    assert yt.duration_seconds("PT55S") == 55
    assert yt.duration_seconds("PT1M5S") == 65
    assert yt.duration_seconds("PT2H3M4S") == 7384
    assert yt.duration_seconds("P1DT1S") == 86401
    assert yt.duration_seconds("P0D") is None
    assert yt.duration_seconds(None) is None
    assert yt.upload_date("2026-11-16T12:00:00Z") == "20261116"
    assert yt.upload_date("") is None
    assert yt.days_since("20261116", dt.date(2026, 11, 29)) == 13
    assert yt.days_since("nope", dt.date(2026, 11, 29)) is None
    assert yt.quota_reset_fix(NOW).count("midnight Pacific") == 1


# --- redirects and the test-only base -----------------------------------------


def test_a_redirect_is_refused_not_followed(api, root: Path) -> None:
    """A 3xx would replay the key at the named host, so it is a failure, not a hop."""
    three_videos(api)
    api.fail("channels", (302, {"location": "https://evil.example.test/youtube/v3"}))

    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)

    assert caught.value.code == "youtube.unknown"
    assert "redirect" in caught.value.reason.lower()
    assert "YT_API_BASE" in caught.value.fix
    # Exactly one request: the redirect target was never fetched.
    assert len(api.requests) == 1
    assert api.requests[0]["headers"]["x-goog-api-key"] == API_KEY
    assert not public(root).exists()
    assert not (api_dir(root) / "cache.json").exists()


def test_a_temporary_redirect_is_refused_too(api, root: Path) -> None:
    three_videos(api)
    api.fail("channels", (307, {"location": "http://127.0.0.1:1/youtube/v3/channels"}))

    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)

    assert caught.value.code == "youtube.unknown"
    assert len(api.requests) == 1


def test_yt_api_base_must_be_a_loopback_host(api, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YT_API_BASE", "https://www.googleapis.com/youtube/v3")

    with pytest.raises(tasks.TaskFailure) as caught:
        yt.refresh(root, now=NOW)

    assert caught.value.code == "youtube.unknown"
    assert "YT_API_BASE" in caught.value.fix
    assert api.requests == []


def test_yt_api_base_accepts_localhost_and_ports(monkeypatch: pytest.MonkeyPatch) -> None:
    for base in (
        "http://127.0.0.1:8765/youtube/v3",
        "http://localhost:1/youtube/v3",
        "http://[::1]:9/youtube/v3",
    ):
        monkeypatch.setenv("YT_API_BASE", base)
        assert yt.api_base() == base.rstrip("/")


def test_an_unset_yt_api_base_is_the_real_api(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("YT_API_BASE", raising=False)
    assert yt.api_base() == yt.API_BASE


def test_the_summary_reports_the_channel_and_the_rows(api, root: Path) -> None:
    three_videos(api)
    yt.refresh(root, now=NOW)
    api.videos["s1"]["statistics"]["viewCount"] = "700"
    api.subscribers = 9
    yt.refresh(root, force=True, now=NOW + dt.timedelta(minutes=30))

    report = yt.summary(root, now=NOW + dt.timedelta(minutes=31))

    assert report["channel"]["subscribers"] == 9
    assert report["channel"]["views"] == 1234
    assert report["channel"]["video_count"] == 3
    assert report["upload_change"] == 0
    assert [row["id"] for row in report["rows"]] == ["v1", "s1", "s2"]
    assert next(row for row in report["rows"] if row["id"] == "s1")["views_per_day"] is not None
    assert {row["id"] for row in report["previous_rows"]} == {"v1", "s1", "s2"}

