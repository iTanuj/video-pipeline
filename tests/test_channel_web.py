"""The Channel tab's API and `Studio.command`'s key loading.

Every test runs on a temporary repo root with snapshot files already written: the
`/api/channel` routes read files only, so no request ever leaves this machine.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio import package, tasks
from studio.web import runner
from studio.web.app import create_app

REPO = Path(__file__).resolve().parents[1]
SECRET = "AIzaSyTESTONLY_channel_web_0123456789abcdef"
REFRESH_TASK = "Refresh channel numbers"

CHANNEL_YAML = """
name: Lever Theory
handle: "@LeverTheory"
youtube_url: https://www.youtube.com/@TheWhatIfClubTV
lane:
  id: whatif-science
  promise: "What if ... : science what-ifs"
  primary_format: short
  long_form:
    rule: expand-a-winner
    beat: median
    stats_file: research/channel-audit/public/videos.json
    stats_max_age_days: 7
"""  # noqa: E501 - a fixture, read as data


def video(
    vid: str,
    *,
    title: str = "A video",
    tab: str = "short",
    views: int | None = 100,
    likes: int | None = 7,
    comments: int | None = 3,
    duration: int | None = 55,
    upload_date: str = "20261120",
) -> dict:
    return {
        "id": vid,
        "tab": tab,
        "title": title,
        "upload_date": upload_date,
        "duration": duration,
        "view_count": views,
        "like_count": likes,
        "comment_count": comments,
        "thumbnail": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        "webpage_url": f"https://www.youtube.com/watch?v={vid}",
    }


def snapshot(
    root: Path,
    stamp: str,
    videos: list[dict],
    *,
    subscribers: int = 8,
    views: int = 1234,
    video_count: int | None = None,
    at: str = "2026-11-29T12:00:00+00:00",
) -> Path:
    folder = root / "research" / "channel-audit" / "api" / "snapshots"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stamp}.json"
    path.write_text(
        json.dumps(
            {
                "at": at,
                "channel": {
                    "id": "UC_test_channel",
                    "title": "Lever Theory",
                    "subscribers": subscribers,
                    "views": views,
                    "video_count": video_count if video_count is not None else len(videos),
                },
                "videos": videos,
            }
        ),
        encoding="utf-8",
    )
    return path


def cooling(root: Path, *, minutes_ago: int = 1) -> None:
    """A cache saying the last refresh was `minutes_ago` ago: the cooldown is running."""
    moment = dt.datetime.now(dt.UTC) - dt.timedelta(minutes=minutes_ago)
    folder = root / "research" / "channel-audit" / "api"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cache.json").write_text(
        json.dumps({"channel_id": "UC_test_channel", "http": {}, "last_success": moment.isoformat()}),
        encoding="utf-8",
    )


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "channel.yaml").write_text(CHANNEL_YAML, encoding="utf-8")
    studio = tmp_path / ".venv" / "bin" / "studio"
    studio.parent.mkdir(parents=True)
    studio.write_text("#!/bin/sh\n", encoding="utf-8")
    studio.chmod(0o755)
    return tmp_path


@pytest.fixture()
def launched(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake_launch(args: list[str], log_path: Path, root: Path | None = None) -> int:
        calls.append(list(args))
        return 4242

    monkeypatch.setattr(runner, "launch", fake_launch)
    return calls


@pytest.fixture()
def keyed(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv("YOUTUBE_API_KEY", SECRET)
    return SECRET


def client(root: Path) -> TestClient:
    return TestClient(create_app(root))


def two_snapshots(root: Path) -> None:
    """Yesterday's snapshot, then today's: one subscriber, one view and one Short's views gained."""
    snapshot(
        root,
        "20261128T120000Z",
        [
            video("s46", title="Small Short", views=46),
            video("s217", title="Middle Short", views=217),
            video("top", title="Big Short", views=886),
            video("long", title="A long video", tab="long", views=13, likes=None, comments=None),
        ],
        subscribers=7,
        views=1100,
        at="2026-11-28T12:00:00+00:00",
    )
    snapshot(
        root,
        "20261129T120000Z",
        [
            video("s46", title="Small Short", views=46),
            video("s217", title="Middle Short", views=217),
            video("top", title="Big Short", views=900),
            video("long", title="A long video", tab="long", views=13, likes=None, comments=None),
        ],
        subscribers=8,
        views=1234,
        at="2026-11-29T12:00:00+00:00",
    )


# --- GET /api/channel ---------------------------------------------------------


def test_api_channel_returns_the_report_shape(root: Path, keyed: str) -> None:
    two_snapshots(root)
    with client(root) as http:
        response = http.get("/api/channel")

    assert response.status_code == 200
    body = response.json()
    assert {
        "snapshot", "at", "age_seconds", "next_refresh_in", "quota_used_today", "videos",
        "video_changes", "subscriber_change", "view_change", "upload_change", "channel",
        "short_median", "previous_short_median", "history", "rows", "key_present",
    } <= set(body)
    assert body["key_present"] is True
    assert body["snapshot"] == "20261129T120000Z.json"
    assert body["videos"] == 4
    assert body["subscriber_change"] == 1
    assert body["view_change"] == 134
    assert body["upload_change"] == 0
    assert body["video_changes"]["top"] == 14
    assert body["video_changes"]["s46"] == 0
    assert body["channel"]["subscribers"] == 8
    assert body["channel"]["views"] == 1234
    assert body["short_median"] == 217.0
    assert body["previous_short_median"] == 217.0

    rows = {row["id"]: row for row in body["rows"]}
    assert set(rows) == {"s46", "s217", "top", "long"}
    for row in rows.values():
        assert {"beats_median", "views_per_day", "days_since_upload"} <= set(row)
        assert row["thumbnail"].startswith("https://i.ytimg.com/")
    assert rows["top"]["beats_median"] is True
    assert rows["s217"]["beats_median"] is False
    assert rows["long"]["beats_median"] is False
    assert rows["long"]["like_count"] is None
    assert len(body["history"]["top"]) == 2


def test_api_channel_without_files_is_still_a_report(root: Path, keyed: str) -> None:
    with client(root) as http:
        body = http.get("/api/channel").json()
    assert body["snapshot"] is None
    assert body["rows"] == []
    assert body["short_median"] is None
    assert body["next_refresh_in"] == 0
    assert body["key_present"] is True


def test_api_channel_never_returns_the_key(root: Path, keyed: str) -> None:
    two_snapshots(root)
    cooling(root)
    with client(root) as http:
        responses = [
            http.get("/api/channel"),
            http.post("/api/channel/refresh"),
            http.post("/api/channel/stats"),
        ]
    for response in responses:
        assert SECRET not in response.text
        assert "x-goog-api-key" not in response.text.lower()
    assert responses[1].status_code == 429


def test_api_channel_reports_when_the_key_is_missing(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    two_snapshots(root)
    with client(root) as http:
        body = http.get("/api/channel").json()
    assert body["key_present"] is False


# --- POST /api/channel/refresh ------------------------------------------------


def test_refresh_inside_the_cooldown_is_429_and_launches_nothing(
    root: Path, keyed: str, launched: list[list[str]]
) -> None:
    cooling(root, minutes_ago=5)
    with client(root) as http:
        response = http.post("/api/channel/refresh")

    assert response.status_code == 429
    detail = response.json()["detail"]
    assert detail.startswith("Next refresh in ")
    assert detail.endswith(" min")
    assert 10 <= int(detail.split()[3]) <= 15
    assert launched == []
    assert not (root / ".work" / "channel-stats.pid").exists()


def test_refresh_without_a_key_is_400_with_the_fix(
    root: Path, monkeypatch: pytest.MonkeyPatch, launched: list[list[str]]
) -> None:
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    with client(root) as http:
        response = http.post("/api/channel/refresh")

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "export YOUTUBE_API_KEY" in detail
    assert "restart the app" in detail
    assert launched == []


def test_refresh_while_one_is_running_is_409(
    root: Path, keyed: str, launched: list[list[str]]
) -> None:
    with tasks.task(REFRESH_TASK, root=root):
        with client(root) as http:
            response = http.post("/api/channel/refresh")

    assert response.status_code == 409
    assert "already running" in response.json()["detail"]
    assert launched == []


def test_refresh_starts_the_api_command_detached(
    root: Path, keyed: str, launched: list[list[str]]
) -> None:
    with client(root) as http:
        response = http.post("/api/channel/refresh")

    assert response.status_code == 202
    assert response.json() == {"started": True, "pid": 4242}
    assert len(launched) == 1
    args = launched[0]
    assert args[0] == str(root / ".venv" / "bin" / "studio")
    assert args[1:] == ["channel-stats", "--api"]


def test_refresh_after_the_cooldown_starts(root: Path, keyed: str, launched: list[list[str]]) -> None:
    cooling(root, minutes_ago=30)
    with client(root) as http:
        response = http.post("/api/channel/refresh")
    assert response.status_code == 202
    assert len(launched) == 1


# --- beats_median agrees with the lane rule -----------------------------------


def test_beats_median_agrees_with_check_lane(root: Path, keyed: str) -> None:
    two_snapshots(root)
    rows = [
        video("s46", title="Small Short", views=46),
        video("s217", title="Middle Short", views=217),
        video("top", title="Big Short", views=886),
        video("long", title="A long video", tab="long", views=13),
    ]
    stats = root / "research" / "channel-audit" / "public" / "videos.json"
    stats.parent.mkdir(parents=True)
    stats.write_text(json.dumps(rows), encoding="utf-8")

    with client(root) as http:
        body = http.get("/api/channel").json()

    beats = {row["id"]: row["beats_median"] for row in body["rows"]}
    for vid in ("s46", "s217", "top"):
        lane = {
            row.rule: row
            for row in package.check_lane(
                root,
                topic="What if you could hear everything?",
                fmt="long",
                from_short=vid,
            )
        }
        assert beats[vid] is (lane["L1"].status == "PASS"), (vid, lane["L1"].message)
    assert beats["top"] is True
    assert beats["s217"] is False
    assert beats["s46"] is False


# --- Studio.command -----------------------------------------------------------


def snippet(text: str) -> str:
    start = text.index("# >>> load API keys from ~/.zshrc")
    end = text.index("# <<< load API keys from ~/.zshrc")
    return text[start:end]


def fake_home(tmp_path: Path, zshrc: str) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    (home / ".zshrc").write_text(zshrc, encoding="utf-8")
    return home


def run_snippet(home: Path, body: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"YOUTUBE_API_KEY", "GOOGLE_AI_STUDIO_API_KEY", "HIVEAI_API_KEY"}
    }
    env["HOME"] = str(home)
    env.update(extra_env or {})
    text = snippet((REPO / "Studio.command").read_text(encoding="utf-8"))
    script = f"{text}\n{body}\n"
    return subprocess.run(  # noqa: S603 - a fixed bash -c with a test-built string
        ["bash", "-c", script], env=env, capture_output=True, text=True
    )


def test_studio_command_loads_only_the_two_keys(tmp_path: Path) -> None:
    home = fake_home(
        tmp_path,
        "export YOUTUBE_API_KEY=yt-secret\n"
        "export GOOGLE_AI_STUDIO_API_KEY=studio-secret\n"
        "export HIVEAI_API_KEY=hive-secret\n",
    )
    result = run_snippet(
        home,
        'test "$YOUTUBE_API_KEY" = "yt-secret" || exit 3\n'
        'test "$GOOGLE_AI_STUDIO_API_KEY" = "studio-secret" || exit 4\n'
        'test -z "${HIVEAI_API_KEY:-}" || exit 5\n'
        "echo ok",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "ok\n"
    assert result.stderr == ""  # no value was echoed


def test_studio_command_ignores_commented_and_similar_lines(tmp_path: Path) -> None:
    home = fake_home(
        tmp_path,
        "# export YOUTUBE_API_KEY=commented-out\n"
        "  export YOUTUBE_API_KEY=indented-is-not-a-match\n"
        "export YOUTUBE_API_KEY_OLD=other\n"
    )
    result = run_snippet(
        home,
        'test -z "${YOUTUBE_API_KEY:-}" || exit 3\n'
        'test -z "${YOUTUBE_API_KEY_OLD:-}" || exit 4\n'
        "echo ok",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "ok\n"


def test_studio_command_keeps_a_key_that_is_already_set(tmp_path: Path) -> None:
    home = fake_home(tmp_path, "export YOUTUBE_API_KEY=from-zshrc\n")
    result = run_snippet(
        home,
        'test "$YOUTUBE_API_KEY" = "already-there" || exit 3\n'
        "echo ok",
        extra_env={"YOUTUBE_API_KEY": "already-there"},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "ok\n"
