"""Phase 2 web tests: the browser drives the conductor (`studio/web`, `ui/`).

Offline: a temp repo root with a tiny pipeline registry, one production made before
the conductor (legacy) and one made by it. No subprocess is ever started: the
launcher (`studio.web.runner.launch`) is replaced by a recorder.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio.conductor import state
from studio.web import live, runner
from studio.web.app import create_app

REPO = Path(__file__).resolve().parent.parent

PIPELINE = """
formats:
  long:
    stages: [research, script, music_pick, film]
stages:
  research:
    kind: tier0
    run: []
    writes: ["01_research.md"]
  script:
    kind: tier0
    run: []
    writes: ["03_script.json"]
    gate: {name: 3_script, mode: human}
  music_pick:
    kind: tier0
    run: []
    gate: {name: music, mode: human}
  film:
    kind: opus
    budget_kind: film
    prompt: harness/stages/05L_film.md
    writes: ["film/out/film.mp4"]
    gate: {name: 8_preview, mode: human, file: "film/out/film.mp4"}
opus:
  command: ["claude", "-p"]
  budget: {film: 1, film_correction: 1}
  reason: "test: one film run per production"
reviewer_role: reviewer
"""

APPROVALS = """# Style approvals

| style | approved by | at | STYLE.md sha256 | styleframe sha256 | note |
|---|---|---|---|---|---|
| lt-scams | user | 2026-11-26 | 979bad3d16a4 | fcb7752d02c5 | approved from styleframe round 1 |
| lever-theory (brand) | user | 2026-11-26 | BRAND.md 94a736275d2a | logo A icon + C end card | |
"""

STYLE_MD = "# STYLE — lt-scams\n\nA paper-cut documentary look with one amber accent.\n\nSecond paragraph.\n"

CATALOG = [
    {
        "id": "track-one",
        "file": "one/track_one.mp3",
        "title": "Track One",
        "artist": "An Artist",
        "licence": "CC0 1.0",
        "mood": "warm and slow",
        "duration_seconds": 98.2,
        "credit_line": "Music: Track One, CC0.",
    },
    {
        "id": "track-two",
        "file": "two/track_two.mp3",
        "title": "Track Two",
        "artist": "Another Artist",
        "licence": "CC BY 4.0",
        "mood": "tense",
        "duration_seconds": 120,
        "credit_line": "Music: Track Two, CC BY 4.0.",
    },
]

SCRIPT = {"title": "Legacy", "lines": [{"id": "L01", "text": "One.", "block": "A1"}]}


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    config = tmp_path / "config"
    config.mkdir()
    shutil.copyfile(REPO / "config" / "models.yaml", config / "models.yaml")
    (config / "pipeline.yaml").write_text(PIPELINE, encoding="utf-8")
    # The launcher checks the binary exists; nothing executes it (launch is patched).
    studio_bin = tmp_path / ".venv" / "bin" / "studio"
    studio_bin.parent.mkdir(parents=True)
    studio_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    studio_bin.chmod(0o755)

    legacy = tmp_path / "productions" / "legacy-video"
    legacy.mkdir(parents=True)
    (legacy / "01_research.md").write_text("# research\n", encoding="utf-8")
    (legacy / "03_script.json").write_text(json.dumps(SCRIPT), encoding="utf-8")

    state.write_conductor(
        tmp_path, "conductor-video", topic="Conductor video", style="lt-scams"
    )
    prod = state.production_dir(tmp_path, "conductor-video")
    (prod / "01_research.md").write_text("# research\n", encoding="utf-8")

    style_dir = tmp_path / "harness" / "style" / "lt-scams"
    (style_dir / "demo").mkdir(parents=True)
    (style_dir / "STYLE.md").write_text(STYLE_MD, encoding="utf-8")
    (style_dir / "styleframe.jpg").write_bytes(b"jpg")
    (style_dir / "demo" / "demo.mp4").write_bytes(b"mp4")
    (tmp_path / "harness" / "style" / "APPROVALS.md").write_text(APPROVALS, encoding="utf-8")

    catalog = tmp_path / "assets" / "music" / "catalog.json"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(json.dumps(CATALOG), encoding="utf-8")
    return tmp_path


def client(root: Path, passcode: str | None = None) -> TestClient:
    return TestClient(create_app(root, passcode=passcode))


@pytest.fixture()
def launched(monkeypatch: pytest.MonkeyPatch) -> list[tuple[list[str], Path]]:
    """Replace the detached launcher; records (args, log_path) and returns a fake pid."""
    calls: list[tuple[list[str], Path]] = []

    def fake_launch(args: list[str], log_path: Path, root: Path | None = None) -> int:
        calls.append((list(args), Path(log_path)))
        return 4242

    monkeypatch.setattr(runner, "launch", fake_launch)
    return calls


def _files(root: Path, slug: str) -> set[str]:
    base = state.production_dir(root, slug)
    return {path.relative_to(base).as_posix() for path in base.rglob("*")}


# --- /pipeline ----------------------------------------------------------------


def test_pipeline_legacy_is_read_only(root: Path) -> None:
    before = _files(root, "legacy-video")
    with client(root) as http:
        response = http.get("/api/productions/legacy-video/pipeline")
        assert response.status_code == 200
        body = response.json()
        assert body["legacy"] is True
        assert body["running"] is False
        assert body["budget"] == {"used": {}, "limits": {"film": 1, "film_correction": 1}}
        assert body["events"] == []
        assert [row["stage"] for row in body["stages"]] == [
            "research", "script", "music_pick", "film",
        ]
        assert body["stages"][0]["status"] == "done"
        assert body["stages"][1]["status"] == "waiting_gate"
    assert _files(root, "legacy-video") == before


def test_pipeline_conductor_stages(root: Path) -> None:
    with client(root) as http:
        body = http.get("/api/productions/conductor-video/pipeline").json()
    assert body["legacy"] is False
    assert body["stages"] == [
        {"stage": "research", "kind": "tier0", "status": "done", "detail": "outputs present"},
        {
            "stage": "script",
            "kind": "tier0",
            "status": "pending",
            "detail": "missing 03_script.json",
        },
        {
            "stage": "music_pick",
            "kind": "tier0",
            "status": "waiting_gate",
            "detail": "gate music (human)",
        },
        {
            "stage": "film",
            "kind": "opus",
            "status": "pending",
            "detail": "missing film/out/film.mp4",
        },
    ]


def test_pipeline_unknown_slug_is_404(root: Path) -> None:
    with client(root) as http:
        assert http.get("/api/productions/nope/pipeline").status_code == 404


# --- run ----------------------------------------------------------------------


def test_run_returns_202_and_launches_detached(root: Path, launched) -> None:
    with client(root) as http:
        response = http.post("/api/productions/conductor-video/run", json={})
        assert response.status_code == 202
        assert response.json() == {"started": True, "pid": 4242}

    args, log_path = launched[-1]
    assert args[1:] == ["conductor", "run", "conductor-video"]
    assert "--confirm-opus" not in args
    assert log_path == root / ".work" / "logs" / "conductor_conductor-video.log"


def test_run_passes_confirm_opus_reason_and_until(root: Path, launched) -> None:
    with client(root) as http:
        response = http.post(
            "/api/productions/conductor-video/run",
            json={"confirm_opus": True, "reason": "second look", "until": "film"},
        )
        assert response.status_code == 202
    args, _log = launched[-1]
    assert args[-5:] == ["--confirm-opus", "--reason", "second look", "--until", "film"]


def test_run_409_on_a_live_lock(root: Path, launched) -> None:
    state.write_lock(root, "conductor-video", os.getpid(), "research")
    try:
        with client(root) as http:
            response = http.post("/api/productions/conductor-video/run", json={})
    finally:
        state.clear_lock(root, "conductor-video")
    assert response.status_code == 409
    assert "Already working" in response.json()["detail"]
    assert launched == []


def test_run_409_for_a_legacy_production(root: Path, launched) -> None:
    with client(root) as http:
        response = http.post("/api/productions/legacy-video/run", json={})
    assert response.status_code == 409
    assert "before the app" in response.json()["detail"]
    assert launched == []


def test_run_404_for_unknown_production(root: Path, launched) -> None:
    with client(root) as http:
        assert http.post("/api/productions/nope/run", json={}).status_code == 404


# --- make ---------------------------------------------------------------------


def test_make_validates_style_topic_and_slug(root: Path, launched) -> None:
    with client(root) as http:
        bad_style = http.post("/api/make", json={"topic": "A fine topic", "style": "lt-nope"})
        assert bad_style.status_code == 400
        assert "not an approved style" in bad_style.json()["detail"]
        assert launched == []

        short = http.post("/api/make", json={"topic": "Why", "style": "lt-scams"})
        assert short.status_code == 400
        assert "characters" in short.json()["detail"]

        # The brand row is not a video style.
        brand = http.post(
            "/api/make", json={"topic": "A fine topic", "style": "lever-theory"}
        )
        assert brand.status_code == 400

        taken = http.post(
            "/api/make", json={"topic": "Conductor video", "style": "lt-scams"}
        )
        assert taken.status_code == 409
        assert "already exists" in taken.json()["detail"]
        assert launched == []


def test_make_starts_a_production(root: Path, launched) -> None:
    with client(root) as http:
        response = http.post(
            "/api/make", json={"topic": "Why Leaves Turn Red", "style": "lt-scams"}
        )
        assert response.status_code == 202
        assert response.json() == {
            "started": True,
            "pid": 4242,
            "slug": "why-leaves-turn-red",
        }

    args, log_path = launched[-1]
    assert args[1:5] == ["make", "Why Leaves Turn Red", "--style", "lt-scams"]
    assert args[-2:] == ["--until", "script"]
    assert log_path.name == "conductor_why-leaves-turn-red.log"


# --- approve ------------------------------------------------------------------


def test_approve_writes_a_hash_bound_gate(root: Path) -> None:
    prod = state.production_dir(root, "conductor-video")
    (prod / "03_script.json").write_text(json.dumps(SCRIPT), encoding="utf-8")

    with client(root) as http:
        response = http.post(
            "/api/productions/conductor-video/stages/script/approve",
            json={"note": "good script"},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["hash_bound"] is True
    assert body["gate"] == "3_script"
    rows = json.loads((prod / "gates.json").read_text(encoding="utf-8"))["gates"]
    assert rows[-1]["decided_by"] == "user"
    assert rows[-1]["note"] == "good script"


def test_approve_writes_a_conductor_gate_event(root: Path) -> None:
    with client(root) as http:
        response = http.post(
            "/api/productions/conductor-video/stages/music_pick/approve", json={}
        )
    assert response.status_code == 200
    body = response.json()
    assert body["hash_bound"] is False
    last = state.read_events(root, "conductor-video")[-1]
    assert last["stage"] == "music_pick"
    assert last["event"] == "gate_approved"
    assert last["model"] == "user"


def test_approve_unknown_stage_is_400(root: Path) -> None:
    with client(root) as http:
        response = http.post("/api/productions/conductor-video/stages/nope/approve", json={})
    assert response.status_code == 400
    assert "unknown stage" in response.json()["detail"]


# --- notes --------------------------------------------------------------------


def test_notes_anchor_validation_and_roundtrip(root: Path) -> None:
    with client(root) as http:
        for anchor in ("L14", "C3", "t=83.2", "general"):
            response = http.post(
                "/api/productions/conductor-video/notes",
                json={"anchor": anchor, "text": f"note for {anchor}"},
            )
            assert response.status_code == 200, anchor
            assert response.json()["by"] == "user"

        for anchor in ("x", "../", "L1", "t=", "L1234"):
            bad = http.post(
                "/api/productions/conductor-video/notes",
                json={"anchor": anchor, "text": "nope"},
            )
            assert bad.status_code == 400, anchor

        empty = http.post(
            "/api/productions/conductor-video/notes",
            json={"anchor": "general", "text": "   "},
        )
        assert empty.status_code == 400

        listed = http.get("/api/productions/conductor-video/notes").json()

    assert [row["anchor"] for row in listed] == ["L14", "C3", "t=83.2", "general"]
    assert state.read_notes(root, "conductor-video") == listed


# --- log ----------------------------------------------------------------------


def test_log_masks_secret_assignments(root: Path) -> None:
    log = root / ".work" / "logs" / "conductor_conductor-video.log"
    log.parent.mkdir(parents=True)
    log.write_text(
        "starting\nANTHROPIC_API_KEY=sk-should-not-leak\n"
        "PASSWORD = hunter2\nall good\n",
        encoding="utf-8",
    )
    with client(root) as http:
        body = http.get("/api/productions/conductor-video/log").json()
        missing = http.get("/api/productions/legacy-video/log").json()

    text = "\n".join(body["lines"])
    assert "sk-should-not-leak" not in text
    assert "hunter2" not in text
    assert "ANTHROPIC_API_KEY=***" in text
    assert "all good" in text
    assert body["lines"][0] == "starting"
    assert missing == {"lines": []}


def test_log_lines_are_limited(root: Path) -> None:
    log = root / ".work" / "logs" / "conductor_conductor-video.log"
    log.parent.mkdir(parents=True)
    log.write_text("".join(f"line {index}\n" for index in range(200)), encoding="utf-8")
    with client(root) as http:
        body = http.get("/api/productions/conductor-video/log?lines=5").json()
    assert body["lines"] == [f"line {index}" for index in range(195, 200)]


# --- styles and music ---------------------------------------------------------


def test_styles_parse_approvals_and_mark_the_brand_row(root: Path) -> None:
    with client(root) as http:
        rows = http.get("/api/styles").json()

    assert [row["style"] for row in rows] == ["lt-scams", "lever-theory"]
    scams, brand = rows
    assert scams["approved_by"] == "user"
    assert scams["at"] == "2026-11-26"
    assert scams["style_sha256"] == "979bad3d16a4"
    assert scams["styleframe_sha256"] == "fcb7752d02c5"
    assert scams["brand"] is False
    assert scams["styleframe"] == "harness/style/lt-scams/styleframe.jpg"
    assert scams["demo"] == "harness/style/lt-scams/demo/demo.mp4"
    assert scams["summary"] == "A paper-cut documentary look with one amber accent."
    assert brand["brand"] is True
    assert brand["has_style"] is False
    assert brand["summary"] == ""
    assert brand["styleframe"] is None


def test_music_catalog_route(root: Path) -> None:
    with client(root) as http:
        rows = http.get("/api/music").json()
    assert [row["id"] for row in rows] == ["track-one", "track-two"]
    first = rows[0]
    assert first["audio"] == "assets/music/one/track_one.mp3"
    assert first["title"] == "Track One"
    assert first["artist"] == "An Artist"
    assert first["licence"] == "CC0 1.0"
    assert first["mood"] == "warm and slow"
    assert first["duration_seconds"] == 98.2


def test_music_pick_writes_the_pick_and_approves_the_gate(root: Path) -> None:
    prod = state.production_dir(root, "conductor-video")
    with client(root) as http:
        response = http.post(
            "/api/productions/conductor-video/music", json={"track_id": "track-two"}
        )
        assert response.status_code == 200
        body = response.json()
        assert body["ok"] is True and body["approved"] is True

        unknown = http.post(
            "/api/productions/conductor-video/music", json={"track_id": "nope"}
        )
        assert unknown.status_code == 400

    pick = json.loads((prod / "music_pick.json").read_text(encoding="utf-8"))
    assert pick["track_id"] == "track-two"
    assert pick["file"] == "assets/music/two/track_two.mp3"
    assert pick["picked_by"] == "user"
    assert "at" in pick
    last = state.read_events(root, "conductor-video")[-1]
    assert last["stage"] == "music_pick"
    assert last["event"] == "gate_approved"
    assert last["detail"] == "track=track-two"


def test_music_pick_on_a_legacy_production_writes_only_the_pick(root: Path) -> None:
    prod = state.production_dir(root, "legacy-video")
    before = _files(root, "legacy-video")
    with client(root) as http:
        response = http.post(
            "/api/productions/legacy-video/music", json={"track_id": "track-one"}
        )
    assert response.status_code == 200
    assert response.json()["approved"] is False
    assert _files(root, "legacy-video") == before | {"music_pick.json"}


# --- SSE ----------------------------------------------------------------------


def test_stream_emits_an_update(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(live, "SCAN_SECONDS", 0.01)
    with client(root) as http:
        with http.stream("GET", "/api/stream/conductor-video") as response:
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("text/event-stream")
            lines = response.iter_lines()
            assert next(lines) == "event: update"
            data_line = next(lines)
            assert data_line.startswith("data: ")
            payload = json.loads(data_line[len("data: ") :])

    assert payload["legacy"] is False
    assert [row["stage"] for row in payload["stages"]] == [
        "research", "script", "music_pick", "film",
    ]


def test_stream_404_for_unknown_production(root: Path) -> None:
    with client(root) as http:
        assert http.get("/api/stream/nope").status_code == 404


# --- auth ---------------------------------------------------------------------


def test_new_routes_need_the_passcode(root: Path, launched) -> None:
    with client(root, passcode="letmein") as http:
        calls = [
            ("get", "/api/productions/conductor-video/pipeline"),
            ("get", "/api/productions/conductor-video/notes"),
            ("get", "/api/productions/conductor-video/log"),
            ("get", "/api/styles"),
            ("get", "/api/music"),
            ("get", "/api/stream/conductor-video"),
        ]
        for method, url in calls:
            assert getattr(http, method)(url).status_code == 401, url
        posts = [
            ("/api/productions/conductor-video/run", {}),
            ("/api/make", {"topic": "A fine topic", "style": "lt-scams"}),
            ("/api/productions/conductor-video/stages/script/approve", {}),
            ("/api/productions/conductor-video/notes", {"anchor": "general", "text": "x"}),
            ("/api/productions/conductor-video/music", {"track_id": "track-one"}),
        ]
        for url, body in posts:
            assert http.post(url, json=body).status_code == 401, url
    assert launched == []
