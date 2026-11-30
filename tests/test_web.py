"""Tests for the read-only web dashboard (studio/web)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio.web import data
from studio.web.app import create_app

SCRIPT = {
    "title": "A Done Video",
    "target_seconds": 300,
    "niche": "finance",
    "word_count": 4,
    "structure": {"chapters": [{"chapter": "A", "title": "Start"}]},
    "lines": [
        {"id": "L01", "text": "Two dollars.", "block": "A1"},
        {"id": "L02", "text": "Longer odds.", "block": "A1"},
    ],
}
USAGE = (
    json.dumps({"at": "2026-11-26T21:13:09Z", "tier": 3, "status": "done", "wall_s": 906}) + "\n"
    + json.dumps({"at": "2026-11-26T21:20:00Z", "tier": 1, "status": "done"}) + "\n"
    + "{not json\n"
)


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    done = tmp_path / "productions" / "done-video"
    (done / "10_package" / "thumbnails").mkdir(parents=True)
    (done / "film" / "out").mkdir(parents=True)
    (done / "03_script.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    (done / "01_research.md").write_text("# research\n", encoding="utf-8")
    (done / "10_package" / "POST_ME.md").write_text("# Post sheet\n", encoding="utf-8")
    (done / "10_package" / "description.md").write_text("A description.\n", encoding="utf-8")
    (done / "10_package" / "tags.txt").write_text("money, odds\n", encoding="utf-8")
    (done / "10_package" / "title_candidates.json").write_text(
        json.dumps([{"title": "Candidate One"}]), encoding="utf-8"
    )
    (done / "10_package" / "thumbnails" / "thumb_a.png").write_bytes(b"png-a")
    (done / "10_package" / "thumbnails" / "thumb_a_320.png").write_bytes(b"png-small")
    (done / "10_package" / "captions.srt").write_text("1\n00:00 --> 00:01\nHi\n", encoding="utf-8")
    (done / "film" / "out" / "film.mp4").write_bytes(b"x" * 1000)
    (done / "usage.jsonl").write_text(USAGE, encoding="utf-8")

    shelved = tmp_path / "productions" / "shelved-video"
    shelved.mkdir(parents=True)
    (shelved / "STATUS.md").write_text("# Status: SHELVED 2026-11-27\n", encoding="utf-8")

    (tmp_path / "productions" / "_scout").mkdir()
    (tmp_path / "productions" / "_scout" / "shortlist.md").write_text("x\n", encoding="utf-8")

    # A file outside the allowed media roots, used for escape tests.
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    # An allowed media root, so a permitted path can be checked too.
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "ok.txt").write_text("ok\n", encoding="utf-8")

    os.utime(done / "film" / "out" / "film.mp4", (1_700_000_000, 1_700_000_000))
    os.utime(shelved / "STATUS.md", (1_600_000_000, 1_600_000_000))
    return tmp_path


def client(root: Path, passcode: str | None = None) -> TestClient:
    return TestClient(create_app(root, passcode=passcode))


def test_list_productions_order_status_stages_video(root: Path) -> None:
    rows = data.list_productions(root)
    assert [row["slug"] for row in rows] == ["done-video", "shelved-video"]
    done, shelved = rows
    assert done["title"] == "A Done Video"
    assert done["niche"] == "finance"
    assert done["format"] == "long"
    assert done["status"] == "done"
    assert done["video"] == "productions/done-video/film/out/film.mp4"
    assert done["thumbnail"] == "productions/done-video/10_package/thumbnails/thumb_a.png"
    stages = {stage["key"]: stage["done"] for stage in done["stages"]}
    assert stages["research"] is True and stages["script"] is True
    assert stages["voice"] is False and stages["qa"] is False
    assert [stage["key"] for stage in done["stages"]] == [
        "research", "factcheck", "script", "voice", "film", "video", "qa", "package",
    ]
    assert shelved["status"] == "shelved"
    assert shelved["video"] is None
    assert shelved["format"] is None


def test_detail_script_usage_package(root: Path) -> None:
    detail = data.production_detail(root, "done-video")
    assert detail["script"]["lines"] == [
        {"id": "L01", "text": "Two dollars.", "block": "A1"},
        {"id": "L02", "text": "Longer odds.", "block": "A1"},
    ]
    assert detail["script"]["chapters"][0]["title"] == "Start"
    assert detail["usage"]["calls"] == 2
    assert detail["usage"]["by_tier"]["3"] == 1
    assert detail["usage"]["by_tier"]["1"] == 1
    assert detail["usage"]["by_tier"]["0"] == 0
    assert detail["usage"]["by_tier"]["2"] == 0
    assert len(detail["usage"]["opus_runs"]) == 1
    assert detail["package"]["description"] == "A description.\n"
    assert detail["package"]["tags"] == "money, odds\n"
    assert detail["package"]["titles"] == [{"title": "Candidate One"}]
    assert detail["package"]["thumbnails"] == [
        "productions/done-video/10_package/thumbnails/thumb_a.png"
    ]
    assert detail["package"]["captions"] == "productions/done-video/10_package/captions.srt"
    assert detail["videos"][0]["path"] == "productions/done-video/film/out/film.mp4"
    assert detail["videos"][0]["size"] == 1000
    assert detail["files"] == [
        "01_research.md", "03_script.json", "10_package", "film", "usage.jsonl",
    ]


def test_api_unknown_and_malicious_slugs_404(root: Path) -> None:
    with client(root) as http:
        assert http.get("/api/productions/nope").status_code == 404
        assert http.get("/api/productions/..%2Fproductions").status_code == 404
        assert http.get("/api/productions/%2E%2E").status_code == 404
        assert http.get("/api/productions/_scout").status_code == 404


def test_media_escapes_are_refused(root: Path) -> None:
    with client(root) as http:
        for path in ("/media/%2E%2E/pyproject.toml", "/media//etc/passwd", "/media/..%2Fpyproject.toml"):
            assert http.get(path).status_code == 403, path
        assert http.get("/media/assets/ok.txt").status_code == 200


def test_media_range_request(root: Path) -> None:
    with client(root) as http:
        response = http.get(
            "/media/productions/done-video/film/out/film.mp4",
            headers={"Range": "bytes=0-99"},
        )
        assert response.status_code == 206
        assert len(response.content) == 100
        assert response.headers["content-range"] == "bytes 0-99/1000"


def test_gate_approve_records_sha256(root: Path) -> None:
    with client(root) as http:
        response = http.post(
            "/api/productions/done-video/gates/3_script",
            json={"note": "looks good"},
        )
        assert response.status_code == 200
        row = response.json()
        assert row["decided_by"] == "user"
        assert row["note"] == "looks good"
        expected = hashlib.sha256((root / "productions/done-video/03_script.json").read_bytes()).hexdigest()
        assert row["sha256"] == expected
    stored = json.loads((root / "productions/done-video/gates.json").read_text(encoding="utf-8"))
    assert stored["gates"][0]["gate"] == "3_script"
    assert stored["gates"][0]["sha256"] == expected


def test_gate_bad_name_is_400(root: Path) -> None:
    with client(root) as http:
        response = http.post("/api/productions/done-video/gates/9_nope", json={})
        assert response.status_code == 400
        assert "unknown gate" in response.json()["detail"]


def test_root_explains_missing_ui(root: Path) -> None:
    with client(root) as http:
        response = http.get("/")
        assert response.status_code == 200
        assert "npm run build" in response.text


def test_passcode_mode(root: Path) -> None:
    with client(root, passcode="x") as http:
        assert http.get("/api/health").status_code == 200
        assert http.get("/api/productions").status_code == 401
        assert http.post("/api/login", json={"passcode": "wrong"}).status_code == 401
        assert http.get("/api/productions").status_code == 401
        assert http.post("/api/login", json={"passcode": "x"}).status_code == 200
        assert http.get("/api/productions").status_code == 200
        assert http.get("/media/assets/ok.txt").status_code == 200


def test_passcode_cookie_is_httponly(root: Path) -> None:
    with client(root, passcode="x") as http:
        response = http.post("/api/login", json={"passcode": "x"})
        assert "httponly" in response.headers["set-cookie"].lower()


def test_no_endpoint_leaks_env_values(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HIVEAI_API_KEY", "sentinel-should-not-leak")
    with client(root, passcode="x") as http:
        http.post("/api/login", json={"passcode": "x"})
        responses = [
            http.get("/api/health"),
            http.get("/api/productions"),
            http.get("/api/productions/done-video"),
            http.post("/api/productions/done-video/gates/2_concept", json={}),
        ]
    for response in responses:
        assert "sentinel-should-not-leak" not in response.text
