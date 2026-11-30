"""The subject field: say what a video is about from the Package tab.

Productions made before `app_p11` have no `productions/<slug>/subject.json`, so the
P1 packaging rule could only say "say what the video is about" with no way to answer.
These tests cover the GET/PUT pair that writes the same file `studio make` writes.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from studio.web.app import create_app

REPO = Path(__file__).resolve().parents[1]
LANE_YAML = (REPO / "tests" / "fixtures" / "channel_rules" / "channel.yaml").read_text(encoding="utf-8")


def _write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    """A temp repo root with the lane, and one legacy production with no subject."""
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "channel.yaml").write_text(LANE_YAML, encoding="utf-8")
    prod = tmp_path / "productions" / "lottery-harder-on-purpose"
    prod.mkdir(parents=True)
    _write_json(
        prod / "10_package" / "package.json",
        {"titles": [{"rank": 1, "title": "Why Did Powerball Make Its Jackpot Harder to Win?"}]},
    )
    return tmp_path


def _client(root: Path) -> TestClient:
    return TestClient(create_app(root))


def subject_file(root: Path, slug: str = "lottery-harder-on-purpose") -> Path:
    return root / "productions" / slug / "subject.json"


def test_get_is_empty_before_anything_is_saved(root: Path) -> None:
    with _client(root) as http:
        response = http.get("/api/productions/lottery-harder-on-purpose/subject")
    assert response.status_code == 200
    assert response.json() == {"subject_terms": []}
    assert not subject_file(root).exists()


def test_put_then_get_round_trip(root: Path) -> None:
    with _client(root) as http:
        saved = http.put(
            "/api/productions/lottery-harder-on-purpose/subject",
            json={"subject": "lottery, powerball"},
        )
        read = http.get("/api/productions/lottery-harder-on-purpose/subject")
    assert saved.status_code == 200
    assert saved.json() == {"subject_terms": ["lottery", "powerball"]}
    assert read.json() == {"subject_terms": ["lottery", "powerball"]}
    # The same shape `studio make` writes, so every reader sees the terms.
    assert json.loads(subject_file(root).read_text(encoding="utf-8")) == {
        "subject_terms": ["lottery", "powerball"]
    }


@pytest.mark.parametrize(
    "subject",
    ["", "a", "x" * 41, "one, two, three, four, five, six", "lottery; drop table"],
)
def test_invalid_terms_are_422_and_write_nothing(root: Path, subject: str) -> None:
    with _client(root) as http:
        response = http.put(
            "/api/productions/lottery-harder-on-purpose/subject", json={"subject": subject}
        )
    assert response.status_code == 422
    assert not subject_file(root).exists()


def test_path_like_and_unknown_slugs_are_404(root: Path) -> None:
    with _client(root) as http:
        dotdot = http.put("/api/productions/..%2Fx/subject", json={"subject": "lottery"})
        missing = http.put("/api/productions/no-such-video/subject", json={"subject": "lottery"})
        missing_get = http.get("/api/productions/no-such-video/subject")
    assert dotdot.status_code in {404, 405}
    assert missing.status_code == 404
    assert missing_get.status_code == 404


def test_live_lock_blocks_the_write(root: Path) -> None:
    lock = root / "productions" / "lottery-harder-on-purpose" / ".conductor.lock"
    lock.write_text(
        json.dumps({"pid": os.getpid(), "stage": "script", "started": "2026-11-29T00:00:00Z"}),
        encoding="utf-8",
    )
    with _client(root) as http:
        response = http.put(
            "/api/productions/lottery-harder-on-purpose/subject", json={"subject": "lottery"}
        )
    assert response.status_code == 409
    assert not subject_file(root).exists()


def test_a_saved_subject_makes_p1_check_those_terms(root: Path) -> None:
    with _client(root) as http:
        http.put(
            "/api/productions/lottery-harder-on-purpose/subject",
            json={"subject": "lottery, powerball"},
        )
        good = http.post(
            "/api/productions/lottery-harder-on-purpose/check-packaging",
            json={"title": "Why Powerball Made Its Jackpot Harder to Win", "thumb_text": ""},
        )
        bad = http.post(
            "/api/productions/lottery-harder-on-purpose/check-packaging",
            json={"title": "Your Two-Dollar Ticket vs the Math Behind the Sign", "thumb_text": ""},
        )
    rows = {row["rule"]: row for row in good.json()["results"]}
    assert rows["P1"]["status"] == "PASS"
    assert "powerball" in rows["P1"]["message"].lower()
    failed = {row["rule"]: row for row in bad.json()["results"]}
    assert failed["P1"]["status"] == "FAIL"
    assert "lottery" in failed["P1"]["message"]
