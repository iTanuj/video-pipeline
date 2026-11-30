"""Phase 10 web tests: delete to Recently deleted, restore, purge, and request-origin hardening.

Every test runs on a temporary repo root. Nothing under the real `productions/` folder is
read or written: only paths built from `tmp_path` appear here.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio.web import costs, data, trash
from studio.web.app import create_app

KEEP = "keep-me"
GUARDED = "guarded-video"
SPENT = "spent-video"
TITLE = "A Video To Delete"

SCRIPT = {"title": TITLE, "target_seconds": 300, "niche": "finance", "lines": []}


def _production(base: Path, slug: str, title: str = TITLE) -> Path:
    prod = base / "productions" / slug
    (prod / "film" / "out").mkdir(parents=True)
    (prod / "03_script.json").write_text(json.dumps({**SCRIPT, "title": title}), encoding="utf-8")
    (prod / "01_research.md").write_text("# research\n", encoding="utf-8")
    (prod / "film" / "out" / "film.mp4").write_bytes(b"x" * 500)
    (prod / "conductor.json").write_text(json.dumps({"slug": slug}), encoding="utf-8")
    return prod


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    _production(tmp_path, KEEP)
    _production(tmp_path, GUARDED, title="Guarded Video")
    spent = _production(tmp_path, SPENT, title="Spent Video")
    (spent / "usage.jsonl").write_text(
        json.dumps({"ts": dt.datetime.now(dt.UTC).isoformat(), "tier": 1, "model_id": "m"}) + "\n",
        encoding="utf-8",
    )
    (tmp_path / "productions" / "_scout").mkdir()
    (tmp_path / "productions" / "_scout" / "shortlist.md").write_text("x\n", encoding="utf-8")
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "protected_productions.yaml").write_text(
        "protected:\n"
        f"  - slug: {GUARDED}\n"
        "    reason: Tests use this video.\n",
        encoding="utf-8",
    )
    return tmp_path


def client(root: Path, passcode: str | None = None) -> TestClient:
    return TestClient(create_app(root, passcode=passcode))


def slugs(root: Path) -> list[str]:
    return [row["slug"] for row in data.list_productions(root)]


# --- delete -------------------------------------------------------------------


def test_delete_moves_the_folder_and_drops_it_from_the_list(root: Path) -> None:
    with client(root) as http:
        assert KEEP in slugs(root)
        response = http.delete(f"/api/productions/{KEEP}")
        assert response.status_code == 200
        row = response.json()

        assert row["slug"] == KEEP
        assert row["title"] == TITLE
        assert row["size_bytes"] > 0
        moved = root / "productions" / "_trash" / row["id"]
        assert moved.is_dir()
        assert (moved / "film" / "out" / "film.mp4").read_bytes() == b"x" * 500
        assert not (root / "productions" / KEEP).exists()
        assert KEEP not in slugs(root)

        listed = http.get("/api/trash").json()
    assert [item["id"] for item in listed] == [row["id"]]


def test_protected_video_is_refused_and_untouched(root: Path) -> None:
    with client(root) as http:
        response = http.delete(f"/api/productions/{GUARDED}")
        assert response.status_code == 403
        assert response.json()["detail"] == "Tests use this video."
        assert (root / "productions" / GUARDED / "03_script.json").is_file()
        assert http.get("/api/trash").json() == []
        detail = http.get(f"/api/productions/{GUARDED}").json()
    assert detail["protected"] is True
    assert detail["protected_reason"] == "Tests use this video."
    assert detail["size_bytes"] > 0
    assert data.list_productions(root)[0]["protected"] in (True, False)


def test_live_lock_is_409(root: Path) -> None:
    lock = root / "productions" / KEEP / ".conductor.lock"
    lock.write_text(
        json.dumps({"pid": os.getpid(), "stage": "voice", "started": "now"}), encoding="utf-8"
    )
    with client(root) as http:
        response = http.delete(f"/api/productions/{KEEP}")
    assert response.status_code == 409
    assert response.json()["detail"] == "This video is being worked on right now."
    assert (root / "productions" / KEEP).is_dir()


def test_unknown_and_unsafe_slugs_are_refused(root: Path) -> None:
    with client(root) as http:
        for slug in ("nope", "..%2Fproductions", "%2E%2E", "_scout"):
            response = http.delete(f"/api/productions/{slug}")
            assert response.status_code == 404, slug
    assert sorted(path.name for path in (root / "productions").iterdir()) == [
        "_scout",
        GUARDED,
        KEEP,
        SPENT,
    ]


def test_symlinked_production_is_refused(root: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "important.txt").write_text("keep\n", encoding="utf-8")
    link = root / "productions" / "linked-video"
    link.symlink_to(outside, target_is_directory=True)

    with client(root) as http:
        response = http.delete("/api/productions/linked-video")
    assert response.status_code == 403
    assert (outside / "important.txt").read_text(encoding="utf-8") == "keep\n"


def test_two_deletes_in_one_second_get_distinct_ids(root: Path) -> None:
    moment = dt.datetime(2026, 11, 28, 10, 15, 0, tzinfo=dt.UTC)
    first = trash.delete(root, KEEP, now=moment)
    # The same slug is made again (or brought back) and deleted again in that second.
    _production(root, KEEP)
    second = trash.delete(root, KEEP, now=moment)

    assert first["id"] == f"{KEEP}__20261128T101500Z"
    assert second["id"] == f"{KEEP}__20261128T101500Z-2"
    assert len(trash.entries(root)) == 2


# --- restore and purge --------------------------------------------------------


def test_restore_round_trip_and_collision(root: Path) -> None:
    with client(root) as http:
        row = http.delete(f"/api/productions/{KEEP}").json()
        restored = http.post(f"/api/trash/{row['id']}/restore")
        assert restored.status_code == 200
        assert restored.json()["slug"] == KEEP
        assert (root / "productions" / KEEP / "03_script.json").is_file()
        assert http.get("/api/trash").json() == []

        again = http.delete(f"/api/productions/{KEEP}").json()
        (root / "productions" / KEEP).mkdir()
        collision = http.post(f"/api/trash/{again['id']}/restore")
        assert collision.status_code == 409
        assert (root / "productions" / "_trash" / again["id"]).is_dir()


def test_purge_needs_the_exact_slug_and_removes_one_entry(root: Path) -> None:
    with client(root) as http:
        first = http.delete(f"/api/productions/{KEEP}").json()
        second = http.delete(f"/api/productions/{SPENT}").json()

        wrong = http.request("DELETE", f"/api/trash/{first['id']}", json={"confirm": "other"})
        assert wrong.status_code == 400
        assert http.get("/api/trash").json() != []

        empty = http.request("DELETE", f"/api/trash/{first['id']}", json={})
        assert empty.status_code == 400

        gone = http.request("DELETE", f"/api/trash/{first['id']}", json={"confirm": KEEP})
        assert gone.status_code == 200
        assert not (root / "productions" / "_trash" / first["id"]).exists()
        assert (root / "productions" / "_trash" / second["id"]).is_dir()


def test_bad_trash_ids_are_refused(root: Path) -> None:
    with client(root) as http:
        row = http.delete(f"/api/productions/{KEEP}").json()
        for bad in ("%2E%2E", "..%2Fx", "%2Fetc%2Fpasswd", "keep-me", f"{row['id']}x"):
            restored = http.post(f"/api/trash/{bad}/restore")
            assert restored.status_code in (400, 403, 404), bad
            purged = http.request("DELETE", f"/api/trash/{bad}", json={"confirm": KEEP})
            assert purged.status_code in (400, 403, 404), bad
    assert trash.ID_PATTERN.match(row["id"]) is not None
    assert trash.ID_PATTERN.match("../x") is None


def test_symlinked_trash_entry_is_refused(root: Path, tmp_path: Path) -> None:
    base = root / "productions" / "_trash"
    base.mkdir(parents=True)
    outside = tmp_path / "outside-trash"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep\n", encoding="utf-8")
    entry = base / f"{KEEP}__20261128T101500Z"
    entry.symlink_to(outside, target_is_directory=True)

    with client(root) as http:
        assert http.get("/api/trash").json() == []
        assert http.post(f"/api/trash/{entry.name}/restore").status_code == 403
        assert http.request("DELETE", f"/api/trash/{entry.name}", json={"confirm": KEEP}).status_code == 403
    assert (outside / "keep.txt").is_file()


# --- money already spent ------------------------------------------------------


def test_costs_still_count_a_trashed_video(root: Path) -> None:
    with client(root) as http:
        assert http.delete(f"/api/productions/{SPENT}").status_code == 200
        body = http.get("/api/costs").json()
    assert body["by_production"][SPENT]["calls"] == 1


def test_costs_aggregation_sees_trash_without_http(root: Path) -> None:
    trash.delete(root, SPENT)
    body = costs.aggregate(root)
    assert body["by_production"][SPENT]["calls"] == 1
    assert body["total_calls"] == 1


# --- request origin and host hardening ----------------------------------------


def test_foreign_origin_is_refused_on_delete_and_run(root: Path) -> None:
    foreign = {"Origin": "http://evil.example"}
    with client(root) as http:
        refused_delete = http.delete(f"/api/productions/{KEEP}", headers=foreign)
        assert refused_delete.status_code == 403
        assert refused_delete.json()["detail"] == "Request from another website refused."
        assert (root / "productions" / KEEP).is_dir()

        refused_run = http.post(f"/api/productions/{KEEP}/run", json={}, headers=foreign)
        assert refused_run.status_code == 403
        assert (root / "productions" / KEEP / ".conductor.lock").exists() is False


def test_same_origin_posts_and_gets_work(root: Path) -> None:
    same = {"Origin": "http://testserver"}
    with client(root) as http:
        note = http.post(
            f"/api/productions/{KEEP}/notes",
            json={"anchor": "general", "text": "a note"},
            headers=same,
        )
        assert note.status_code == 200
        listed = http.get("/api/productions", headers=same)
        assert listed.status_code == 200
        deleted = http.delete(f"/api/productions/{KEEP}", headers=same)
        assert deleted.status_code == 200


def test_dev_proxy_loopback_origin_is_accepted(root: Path) -> None:
    # Vite keeps the browser's Host (localhost:5173) and sends that page's Origin.
    with client(root) as http:
        response = http.post(
            f"/api/productions/{KEEP}/notes",
            json={"anchor": "general", "text": "x"},
            headers={"Host": "localhost:5173", "Origin": "http://localhost:5173"},
        )
    assert response.status_code == 200


def test_foreign_host_is_refused_in_loopback_mode(root: Path) -> None:
    with client(root) as http:
        response = http.get("/api/productions", headers={"Host": "evil.example"})
        assert response.status_code == 403
        assert http.get("/api/productions", headers={"Host": "127.0.0.1:8787"}).status_code == 200


def test_passcode_mode_still_needs_the_cookie(root: Path) -> None:
    with client(root, passcode="x") as http:
        assert http.delete(f"/api/productions/{KEEP}").status_code == 401
        assert http.get("/api/trash").status_code == 401
        assert (root / "productions" / KEEP).is_dir()
        assert http.post("/api/login", json={"passcode": "x"}).status_code == 200
        assert http.get("/api/trash").status_code == 200


def test_trash_deleted_at_is_iso_and_ordered_newest_first(root: Path) -> None:
    older = dt.datetime(2026, 11, 27, 9, 0, 0, tzinfo=dt.UTC)
    newer = dt.datetime(2026, 11, 28, 9, 0, 0, tzinfo=dt.UTC)
    trash.delete(root, KEEP, now=older)
    trash.delete(root, SPENT, now=newer)
    rows = trash.entries(root)
    assert [row["slug"] for row in rows] == [SPENT, KEEP]
    assert rows[0]["deleted_at"] == "2026-11-28T09:00:00Z"
