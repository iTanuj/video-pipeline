"""The app's YouTube Analytics routes and Learn's "Get retention from YouTube".

Every test runs on a temporary root with `YT_OAUTH_DIR` pointing into it: the routes
read and write files only, `runner.launch` is replaced, and no request leaves the
machine. The sign-in itself is `studio yt-auth`, tested in `test_yt_analytics.py`.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio.web import runner
from studio.web.app import create_app

ACCESS = "ya29.TESTACCESS-analytics-web"
REFRESH = "1//TESTREFRESH-analytics-web"
CLIENT_ID = "1234-analytics-web.apps.googleusercontent.com"
CLIENT_SECRET = "GOCSPX-TESTSECRET-analytics-web"
VIDEO = "vid0000001"
UNKNOWN_VIDEO = "vid9999999"
NOW = dt.datetime.now(dt.UTC)


# --- fixtures -----------------------------------------------------------------


@pytest.fixture(autouse=True)
def oauth(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The token and client secret live under the temp root, never in ~/.config."""
    folder = tmp_path / "oauth"
    folder.mkdir()
    monkeypatch.setenv("YT_OAUTH_DIR", str(folder))
    for name in ("YT_OAUTH_BASE", "YT_ANALYTICS_BASE", "YT_DATA_BASE", "YOUTUBE_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    return folder


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    (tmp_path / "config").mkdir()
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


def client(root: Path, address: tuple[str, int] = ("127.0.0.1", 5555)) -> TestClient:
    return TestClient(create_app(root), client=address)


def secret_file(oauth: Path) -> Path:
    path = oauth / "client_secret.json"
    path.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/v2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost"],
                }
            }
        ),
        encoding="utf-8",
    )
    return path


def token_file(oauth: Path) -> Path:
    path = oauth / "yt_token.json"
    path.write_text(
        json.dumps(
            {
                "access_token": ACCESS,
                "refresh_token": REFRESH,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "scopes": [
                    "https://www.googleapis.com/auth/yt-analytics.readonly",
                    "https://www.googleapis.com/auth/youtube.readonly",
                ],
                "expires_at": (NOW + dt.timedelta(hours=1)).isoformat(),
            }
        ),
        encoding="utf-8",
    )
    return path


def latest_file(
    root: Path, *, at: dt.datetime | None = None, data_through: str | None = "2026-11-27"
) -> Path:
    folder = root / "research" / "channel-audit" / "analytics"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "latest.json"
    path.write_text(
        json.dumps(
            {
                "at": (at or NOW - dt.timedelta(hours=7)).isoformat(),
                "data_through": data_through,
                "metrics": ["views", "estimatedMinutesWatched", "averageViewPercentage"],
                "videos": {
                    VIDEO: {
                        "views": 4157,
                        "estimatedMinutesWatched": 310.5,
                        "averageViewDuration": 42,
                        "averageViewPercentage": 63.4,
                        "subscribersGained": 12,
                        "subscribersLost": 3,
                    }
                },
                "traffic_sources": [
                    {"source": "SHORTS_FEED", "views": 3000, "minutes": 210.0},
                    {"source": "SUBSCRIBER", "views": 900, "minutes": 80.5},
                ],
                "retention": {},
                "unavailable": ["shares"],
            }
        ),
        encoding="utf-8",
    )
    return path


def curve_file(root: Path) -> Path:
    folder = root / "research" / "channel-audit" / "analytics" / "retention"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{VIDEO}.json"
    path.write_text(
        json.dumps(
            {
                "at": NOW.isoformat(),
                "video": VIDEO,
                "empty": False,
                "points": [
                    {"ratio": 0.0, "watch_ratio": 1.0},
                    {"ratio": 0.5, "watch_ratio": 0.4},
                    {"ratio": 1.0, "watch_ratio": 0.12},
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def production(root: Path, slug: str = "demo", *, duration: float | None = 60.0) -> Path:
    prod = root / "productions" / slug
    prod.mkdir(parents=True)
    if duration is not None:
        brief = prod / "film" / "brief"
        brief.mkdir(parents=True)
        (brief / "lines.json").write_text(
            json.dumps([{"id": "L1", "start": 0.0, "end": duration}]), encoding="utf-8"
        )
    return prod


def pid_file(root: Path, name: str) -> Path:
    path = root / ".work" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{os.getpid()}\n", encoding="utf-8")
    return path


def responses_are_clean(*bodies: str) -> None:
    for body in bodies:
        for secret in (ACCESS, REFRESH, CLIENT_ID, CLIENT_SECRET):
            assert secret not in body


# --- GET /api/channel/analytics -----------------------------------------------


def test_analytics_summary_reports_counts_and_booleans_only(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    secret_file(oauth)
    token_file(oauth)
    latest_file(root)
    curve_file(root)

    with client(root) as http:
        response = http.get("/api/channel/analytics")

    assert response.status_code == 200
    body = response.json()
    assert body["connected"] is True
    assert body["client_secret_present"] is True
    assert body["videos"] == 1
    assert body["traffic_sources"] == 2
    assert body["unavailable"] == ["shares"]
    assert body["data_through"] == "2026-11-27"
    assert body["rows"][0]["video_id"] == VIDEO
    assert body["rows"][0]["averageViewPercentage"] == 63.4
    assert body["traffic"][0]["source"] == "SHORTS_FEED"
    assert body["retention"][VIDEO]["points"] == 3
    assert body["retention"][VIDEO]["curve"][1] == {"ratio": 0.5, "watch_ratio": 0.4}
    assert body["connect_running"] is False
    assert body["refresh_running"] is False
    assert isinstance(body["next_refresh_in"], int)
    responses_are_clean(response.text)
    assert launched == []


def test_analytics_summary_on_a_fresh_checkout_says_not_connected(root: Path) -> None:
    with client(root) as http:
        body = http.get("/api/channel/analytics").json()

    assert body["connected"] is False
    assert body["client_secret_present"] is False
    assert body["rows"] == []
    assert body["traffic"] == []
    assert body["retention"] == {}
    assert body["next_refresh_in"] == 0


# --- POST /api/channel/analytics/connect --------------------------------------


def test_connect_from_another_machine_is_403(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    secret_file(oauth)
    with client(root, ("192.168.1.20", 5555)) as http:
        response = http.post("/api/channel/analytics/connect")

    assert response.status_code == 403
    assert response.json()["detail"] == "Do this on the Mac that runs Studio."
    assert launched == []


def test_connect_without_the_client_secret_is_400_with_the_fix(
    root: Path, launched: list[list[str]]
) -> None:
    with client(root) as http:
        response = http.post("/api/channel/analytics/connect")

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "Desktop app" in detail
    assert "client_secret.json" in detail
    assert launched == []


def test_connect_while_one_runs_is_409(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    secret_file(oauth)
    pid_file(root, "yt-auth.pid")

    with client(root) as http:
        response = http.post("/api/channel/analytics/connect")

    assert response.status_code == 409
    assert "already running" in response.json()["detail"]
    assert launched == []


def test_connect_launches_yt_auth_detached(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    secret_file(oauth)

    with client(root) as http:
        response = http.post("/api/channel/analytics/connect")

    assert response.status_code == 202
    assert response.json() == {"started": True, "pid": 4242}
    assert launched == [[str(root / ".venv" / "bin" / "studio"), "yt-auth"]]
    assert (root / ".work" / "yt-auth.pid").read_text(encoding="utf-8") == "4242\n"


# --- POST /api/channel/analytics/refresh --------------------------------------


def test_refresh_inside_the_cooldown_is_429(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    token_file(oauth)
    latest_file(root, at=NOW - dt.timedelta(minutes=30))

    with client(root) as http:
        response = http.post("/api/channel/analytics/refresh")

    assert response.status_code == 429
    assert response.json()["detail"].startswith("Next analytics refresh in ")
    assert launched == []


def test_refresh_without_a_token_is_400_with_the_fix(
    root: Path, launched: list[list[str]]
) -> None:
    with client(root) as http:
        response = http.post("/api/channel/analytics/refresh")

    assert response.status_code == 400
    assert "auth" in response.json()["detail"]
    assert launched == []


def test_refresh_while_one_runs_is_409(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    token_file(oauth)
    pid_file(root, "channel-analytics.pid")

    with client(root) as http:
        response = http.post("/api/channel/analytics/refresh")

    assert response.status_code == 409
    assert "already running" in response.json()["detail"]
    assert launched == []


def test_refresh_launches_channel_analytics_detached(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    token_file(oauth)

    with client(root) as http:
        response = http.post("/api/channel/analytics/refresh")

    assert response.status_code == 202
    assert launched == [[str(root / ".venv" / "bin" / "studio"), "channel-analytics"]]
    assert (root / ".work" / "channel-analytics.pid").read_text(encoding="utf-8") == "4242\n"


# --- POST /api/channel/analytics/disconnect -----------------------------------


def test_disconnect_deletes_the_token(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    token = token_file(oauth)

    with client(root) as http:
        response = http.post("/api/channel/analytics/disconnect")

    assert response.status_code == 200
    assert response.json() == {"connected": False, "was_connected": True}
    assert not token.exists()
    assert launched == []


def test_disconnect_from_another_machine_is_403(root: Path, oauth: Path) -> None:
    token = token_file(oauth)

    with client(root, ("10.0.0.9", 5555)) as http:
        response = http.post("/api/channel/analytics/disconnect")

    assert response.status_code == 403
    assert token.exists()


def test_disconnect_with_no_token_is_still_200(root: Path, oauth: Path) -> None:
    with client(root) as http:
        response = http.post("/api/channel/analytics/disconnect")

    assert response.status_code == 200
    assert response.json()["was_connected"] is False


# --- POST /api/productions/{slug}/learn/from-api ------------------------------


def test_from_api_needs_a_known_production(root: Path, oauth: Path) -> None:
    token_file(oauth)
    with client(root) as http:
        response = http.post(
            "/api/productions/missing/learn/from-api", json={"video_id": VIDEO}
        )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "video_id",
    ["", "short", "../etc/passwd", "a" * 21, "vid 0000001", "vid0000001/../x"],
)
def test_from_api_refuses_a_video_id_of_the_wrong_shape(
    root: Path, oauth: Path, video_id: str
) -> None:
    production(root)
    token_file(oauth)
    curve_file(root)

    with client(root) as http:
        response = http.post(
            "/api/productions/demo/learn/from-api", json={"video_id": video_id}
        )

    assert response.status_code == 400
    assert "video id" in response.json()["detail"]
    assert not (root / "productions" / "demo" / "11_analytics").exists()


def test_from_api_without_a_cached_curve_is_400(root: Path, oauth: Path) -> None:
    production(root)
    token_file(oauth)

    with client(root) as http:
        response = http.post(
            "/api/productions/demo/learn/from-api", json={"video_id": UNKNOWN_VIDEO}
        )

    assert response.status_code == 400
    assert "no cached retention curve" in response.json()["detail"]


def test_from_api_without_video_timing_is_400(root: Path, oauth: Path) -> None:
    production(root, duration=None)
    token_file(oauth)
    curve_file(root)

    with client(root) as http:
        response = http.post(
            "/api/productions/demo/learn/from-api", json={"video_id": VIDEO}
        )

    assert response.status_code == 400
    assert "no timing" in response.json()["detail"]


def test_from_api_writes_the_fixed_retention_file_name(root: Path, oauth: Path) -> None:
    production(root)
    token_file(oauth)
    curve_file(root)

    with client(root) as http:
        response = http.post(
            "/api/productions/demo/learn/from-api", json={"video_id": VIDEO}
        )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["file"] == "retention.csv"
    assert body["duration"] == 60.0
    assert body["hook_hold"] is not None
    assert body["points"][0]["t"] == 0.0

    folders = sorted((root / "productions" / "demo" / "11_analytics").iterdir())
    assert len(folders) == 1
    written = folders[0] / "retention.csv"
    assert written.is_file()
    text = written.read_text(encoding="utf-8")
    assert text.splitlines()[0] == "Video position\tAudience retention"
    assert "60\t12.000%" in text
    # The video id is data, never part of the path.
    assert VIDEO not in str(written)
    assert (folders[0] / "analysis.json").is_file()

    with client(root) as http:
        again = http.get("/api/productions/demo/retention")
    assert again.status_code == 200
    assert again.json()["file"] == "retention.csv"


# --- data_through from the day report -----------------------------------------


def test_analytics_summary_carries_the_newest_day_google_returned(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    token_file(oauth)
    latest_file(root, data_through="2026-11-26")

    with client(root) as http:
        body = http.get("/api/channel/analytics").json()

    assert body["data_through"] == "2026-11-26"
    assert launched == []


def test_analytics_summary_without_a_day_report_says_null_not_null_date(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    token_file(oauth)
    latest_file(root, data_through=None)

    with client(root) as http:
        response = http.get("/api/channel/analytics")

    assert response.status_code == 200
    assert response.json()["data_through"] is None
    responses_are_clean(response.text)


def test_a_curve_above_100_percent_is_reported_as_it_is(
    root: Path, oauth: Path, launched: list[list[str]]
) -> None:
    """Real Shorts curves start at 108-150%: the route must not clip them to 100."""
    token_file(oauth)
    latest_file(root)
    folder = root / "research" / "channel-audit" / "analytics" / "retention"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{VIDEO}.json").write_text(
        json.dumps(
            {
                "at": NOW.isoformat(),
                "video": VIDEO,
                "empty": False,
                "points": [
                    {"ratio": 0.0, "watch_ratio": 1.42},
                    {"ratio": 0.3, "watch_ratio": 1.07},
                    {"ratio": 1.0, "watch_ratio": 0.33},
                ],
            }
        ),
        encoding="utf-8",
    )

    with client(root) as http:
        body = http.get("/api/channel/analytics").json()

    assert body["retention"][VIDEO]["curve"][0]["watch_ratio"] == 1.42
    assert body["retention"][VIDEO]["curve"][1]["watch_ratio"] == 1.07
