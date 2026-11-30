"""Phase 7 web tests: the Learn (retention) tab, connect info, launcher mode, login limits.

Everything runs offline on a temp repo root; the CSV upload is built by the test, so
nothing under `productions/` in the real repo is touched.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio.web import costs
from studio.web.app import LESSON_MAX, MAX_CSV_BYTES, create_app

SLUG = "demo"

LINES = [
    {"id": "L01", "text": "The hook", "start": 0.0, "end": 10.0},
    {"id": "L02", "text": "The middle", "start": 10.0, "end": 40.0},
    {"id": "L03", "text": "The end", "start": 40.0, "end": 100.0},
]
CHAPTERS = [
    {"chapter": "A", "title": "Opening", "start": 0.0, "end": 40.0},
    {"chapter": "B", "title": "Ending", "start": 40.0, "end": 100.0},
]

CSV = """Audience retention

Video position,Audience retention
0:00,100%
0:10,95%
0:40,60%
1:40,45%
"""


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    brief = tmp_path / "productions" / SLUG / "film" / "brief"
    brief.mkdir(parents=True)
    (brief / "lines.json").write_text(json.dumps(LINES), encoding="utf-8")
    (brief / "chapters.json").write_text(json.dumps(CHAPTERS), encoding="utf-8")
    return tmp_path


def client(root: Path, passcode: str | None = None, **kwargs) -> TestClient:
    return TestClient(create_app(root, passcode=passcode, **kwargs))


def upload(http: TestClient, text: str = CSV, name: str = "retention.csv"):
    return http.post(
        f"/api/productions/{SLUG}/retention",
        files={"file": (name, text.encode("utf-8"), "text/csv")},
    )


def test_upload_writes_the_csv_and_analysis(root: Path) -> None:
    with client(root) as http:
        response = upload(http)
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["slug"] == SLUG
        assert payload["duration"] == 100.0
        assert payload["hook_hold"] == 71.7  # retention at 30 s, between the 10 s and 40 s rows
        assert payload["drops"][0]["line"] == "L02"
        assert "L02" in payload["proposals"][0]
        assert len(payload["points"]) == 4
        assert [row["chapter"] for row in payload["chapters"]] == ["A", "B"]

        folders = list((root / "productions" / SLUG / "11_analytics").iterdir())
        assert len(folders) == 1
        assert (folders[0] / "retention.csv").is_file()
        saved = json.loads((folders[0] / "analysis.json").read_text(encoding="utf-8"))
        assert saved["drops"] == payload["drops"]


def test_upload_filename_cannot_choose_the_save_path(root: Path) -> None:
    with client(root) as http:
        response = upload(http, name="../../../escaped.csv")
        assert response.status_code == 200, response.text
    assert not list(root.rglob("escaped.csv"))
    folders = list((root / "productions" / SLUG / "11_analytics").iterdir())
    assert (folders[0] / "retention.csv").is_file()


def test_upload_rejects_a_big_file_and_another_extension(root: Path) -> None:
    with client(root) as http:
        big = "Video position,Audience retention\n" + "x" * (MAX_CSV_BYTES + 10)
        too_big = upload(http, big)
        assert too_big.status_code == 413
        assert "2 MB" in too_big.json()["detail"]

        wrong = upload(http, name="audience.txt")
        assert wrong.status_code == 400
        assert ".csv" in wrong.json()["detail"]

        assert not (root / "productions" / SLUG / "11_analytics").exists()


def test_upload_of_a_file_with_no_table_is_a_clear_400(root: Path) -> None:
    with client(root) as http:
        response = upload(http, "not a report\n")
        assert response.status_code == 400
        assert "retention" in response.json()["detail"].lower()


def test_get_returns_the_newest_analysis_or_null(root: Path) -> None:
    with client(root) as http:
        assert http.get(f"/api/productions/{SLUG}/retention").json() is None
        assert upload(http, name="first.csv").status_code == 200
        assert upload(http, name="second.csv").status_code == 200
        newest = http.get(f"/api/productions/{SLUG}/retention").json()
        assert newest["file"] == "second.csv"

    legacy = root / "productions" / "unknown"
    assert not legacy.exists()
    with client(root) as http:
        assert http.get("/api/productions/nope/retention").status_code == 404


def test_lessons_append_one_line_to_the_inbox(root: Path) -> None:
    with client(root) as http:
        response = http.post(
            f"/api/productions/{SLUG}/lessons",
            json={"text": "  Say the promise in the first ten seconds.  "},
        )
        assert response.status_code == 200
        row = response.json()["row"]
        assert row["slug"] == SLUG and row["by"] == "user"
        assert row["text"] == "Say the promise in the first ten seconds."

        inbox = root / "knowledge" / "LESSONS_INBOX.jsonl"
        saved = [json.loads(line) for line in inbox.read_text(encoding="utf-8").splitlines()]
        assert len(saved) == 1
        assert saved[0] == row

        assert http.post(f"/api/productions/{SLUG}/lessons", json={"text": "   "}).status_code == 400
        assert (
            http.post(f"/api/productions/{SLUG}/lessons", json={"text": "x" * (LESSON_MAX + 1)}).status_code
            == 400
        )


def test_connect_info_reports_lan_only_in_lan_mode(root: Path) -> None:
    with client(root) as http:
        assert http.get("/api/connect-info").json() == {"lan": False, "phone_url": None}

    with client(root, passcode="123456", lan=True, phone_url="http://192.168.1.9:8787") as http:
        assert http.get("/api/connect-info").status_code == 401
        assert http.post("/api/login", json={"passcode": "123456"}).status_code == 200
        assert http.get("/api/connect-info").json() == {
            "lan": True,
            "phone_url": "http://192.168.1.9:8787",
        }


def test_login_locks_out_after_five_failures_and_success_resets(root: Path) -> None:
    with client(root, passcode="s3cret") as http:
        for _ in range(5):
            assert http.post("/api/login", json={"passcode": "nope"}).status_code == 401
        blocked = http.post("/api/login", json={"passcode": "nope"})
        assert blocked.status_code == 429
        assert blocked.json()["detail"] == "Too many tries, wait a few minutes."
        # Even the right passcode waits out the window.
        assert http.post("/api/login", json={"passcode": "s3cret"}).status_code == 429

    with client(root, passcode="s3cret") as http:
        for _ in range(4):
            assert http.post("/api/login", json={"passcode": "nope"}).status_code == 401
        assert http.post("/api/login", json={"passcode": "s3cret"}).status_code == 200
        # The success cleared the four failures, so four more wrong tries are still 401.
        for _ in range(4):
            assert http.post("/api/login", json={"passcode": "nope"}).status_code == 401


def test_login_cookie_flags(root: Path) -> None:
    with client(root, passcode="s3cret") as http:
        cookie = http.post("/api/login", json={"passcode": "s3cret"}).headers["set-cookie"].lower()
        assert "httponly" in cookie
        assert "samesite=lax" in cookie
        assert "path=/" in cookie


def test_one_opus_run_counts_as_one_call(root: Path) -> None:
    stamp = dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    rows = [
        {"at": stamp, "job": "film", "model": "claude-sonnet", "tier": 3,
         "status": "started", "reason": "build the film"},
        {"at": stamp, "job": "film", "model": "claude-sonnet", "tier": 3,
         "status": "finished", "wall_s": 120},
        {"at": stamp, "job": "film", "model": "claude-sonnet", "tier": 3,
         "status": "done", "wall_s": 120, "tokens": 5000},
        {"ts": stamp, "role": "scriptwriter", "model_id": "deepseek-flash", "tier": 1,
         "ok": True, "seconds": 4},
    ]
    log = root / "productions" / SLUG / "usage.jsonl"
    log.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")

    payload = costs.aggregate(root, days=30)
    assert payload["calls_by_tier"]["3"] == 1
    assert payload["calls_by_tier"]["1"] == 1
    assert payload["total_calls"] == 2
    assert [run["job"] for run in payload["opus_runs"]] == ["film"]
    assert payload["opus_runs"][0]["reason"] == "build the film"
