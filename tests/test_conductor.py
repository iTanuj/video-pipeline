"""Offline tests for the conductor (`studio/conductor`, `studio make`).

No network and no real model: `scripts/oc_worker.sh` runs `fake_opencode.py` via
OC_BIN and the film builder is `fake_claude.py` via CLAUDE_BIN.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from studio import cli, gates
from studio.conductor import engine, models, opus, registry, state

REPO = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "conductor"

STAGE_PROMPT = "# Stub stage\n\nWrite the files listed below.\n\n## Acceptance\n- the listed files exist.\n"

# {python} and {prod} are substituted here / by the conductor respectively.
TEST_PIPELINE = """
formats:
  long:
    stages: [a, b, g, f]
stages:
  a:
    kind: llm
    role: scriptwriter
    prompt: harness/stages/03_script.md
    writes: ["01_research.md"]
    accept: ["{python} check_a.py {prod}"]
  b:
    kind: tier0
    run: ["{python} write_b.py {prod}"]
    writes: ["02_done.txt"]
  g:
    kind: llm
    role: scriptwriter
    prompt: harness/stages/03_script.md
    writes: ["03_script.json"]
    accept: []
    gate: {name: 3_script, mode: human}
  f:
    kind: opus
    budget_kind: film
    prompt: harness/stages/05L_film.md
    reads: ["02_done.txt"]
    writes: ["film/out/film.mp4"]
    gate: {name: 8_preview, mode: human, file: "film/out/film.mp4"}
opus:
  command: ["claude", "-p"]
  budget: {film: 1, film_correction: 1}
  reason: "test: one film run per production"
reviewer_role: reviewer
"""

CHECK_A = """import pathlib, sys
sys.exit(0 if (pathlib.Path(sys.argv[1]) / "01_research.md").is_file() else 1)
"""

WRITE_B = """import pathlib, sys
target = pathlib.Path(sys.argv[1]) / "02_done.txt"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text("ok\\n")
"""


def _build_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "config").mkdir(parents=True)
    (root / "scripts").mkdir()
    (root / "harness" / "stages").mkdir(parents=True)
    shutil.copyfile(REPO / "config" / "models.yaml", root / "config" / "models.yaml")
    worker = root / "scripts" / "oc_worker.sh"
    shutil.copyfile(REPO / "scripts" / "oc_worker.sh", worker)
    worker.chmod(0o755)
    for name in ("01_research.md", "03_script.md", "05L_film.md"):
        (root / "harness" / "stages" / name).write_text(STAGE_PROMPT, encoding="utf-8")
    (root / "config" / "pipeline.yaml").write_text(
        TEST_PIPELINE.replace("{python}", sys.executable), encoding="utf-8"
    )
    (root / "check_a.py").write_text(CHECK_A, encoding="utf-8")
    (root / "write_b.py").write_text(WRITE_B, encoding="utf-8")
    return root


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = _build_repo(tmp_path)
    monkeypatch.setenv("OC_BIN", str(FIXTURES / "fake_opencode.py"))
    monkeypatch.setenv("OC_LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("OC_USAGE", str(tmp_path / "usage.jsonl"))
    monkeypatch.setenv("OC_IDLE_SECONDS", "120")
    monkeypatch.setenv("OC_POLL_SECONDS", "1")
    monkeypatch.setenv("CLAUDE_BIN", str(FIXTURES / "fake_claude.py"))
    monkeypatch.setenv("FAKE_REVIEWER_ID", models.opencode_ids("reviewer", REPO)[0])
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    monkeypatch.delenv("FAKE_OC_MODE", raising=False)
    return root


def _production(root: Path, slug: str = "demo") -> str:
    state.write_conductor(root, slug, topic="Test topic", style="lt-engineering")
    return slug


def _at_opus_gate(root: Path) -> str:
    """A production that has passed a, b and the script gate: `f` is next."""
    slug = _production(root)
    assert engine.run(root, slug) == "waiting_gate:g"
    engine.approve_gate(root, slug, "g")
    return slug


def _events(root: Path, slug: str, stage: str | None = None) -> list[dict]:
    rows = state.read_events(root, slug)
    return [row for row in rows if stage is None or row.get("stage") == stage]


def _usage(root: Path, slug: str) -> list[dict]:
    path = state.usage_path(root, slug)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


# --- 1. happy path ------------------------------------------------------------


def test_happy_path_runs_to_the_film_gate_and_finishes(repo: Path) -> None:
    slug = _production(repo)

    assert engine.run(repo, slug) == "waiting_gate:g"
    assert _events(repo, slug, "g")[-1]["event"] == "gate_waiting"
    assert (state.production_dir(repo, slug) / "03_script.json").is_file()

    engine.approve_gate(repo, slug, "g")
    assert engine.run(repo, slug, confirm_opus=True) == "waiting_gate:f"

    rows = _usage(repo, slug)
    assert [row["status"] for row in rows] == ["started", "done"]
    assert rows[0]["tier"] == 3 and rows[0]["kind"] == "film"
    assert rows[1]["tokens"] == 15
    assert (state.production_dir(repo, slug) / "film" / "out" / "film.mp4").is_file()

    engine.approve_gate(repo, slug, "f")
    assert engine.run(repo, slug) == "finished"
    assert [row["status"] for row in engine.stage_status(repo, slug)] == ["done"] * 4


# --- 2. no confirmation, no opus spend ---------------------------------------


def test_opus_without_confirmation_needs_the_user(repo: Path) -> None:
    slug = _at_opus_gate(repo)

    assert engine.run(repo, slug) == "needs_you:f"
    assert _events(repo, slug, "f")[-1]["event"] == "budget_refused"
    assert _usage(repo, slug) == []
    assert [row["status"] for row in engine.stage_status(repo, slug)][-1] == "needs_you"


# --- 3. budget ----------------------------------------------------------------


def test_opus_budget_and_reason_override(repo: Path) -> None:
    slug = _at_opus_gate(repo)
    assert engine.run(repo, slug, confirm_opus=True) == "waiting_gate:f"
    assert opus.budget_used(repo, slug) == {"film": 1}

    with pytest.raises(opus.BudgetRefused):
        opus.run_opus(repo, slug, "film", "film", confirm=True)

    result = opus.run_opus(repo, slug, "film", "film", confirm=True, reason="user asked")
    assert result["exit"] == 0
    assert opus.budget_used(repo, slug) == {"film": 2}
    assert _usage(repo, slug)[-2]["reason"] == "user asked"

    correction = opus.run_opus(repo, slug, "film", "film_correction", confirm=True)
    assert correction["exit"] == 0
    assert opus.budget_used(repo, slug) == {"film": 2, "film_correction": 1}
    with pytest.raises(opus.BudgetRefused):
        opus.run_opus(repo, slug, "film", "film_correction", confirm=True)


# --- 4. escalation ladder -----------------------------------------------------


def test_ladder_bad_writer_escalates_to_the_reviewer(repo: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_OC_MODE", "bad")
    slug = _production(repo)

    assert engine.run(repo, slug) == "needs_you:a"
    names = [row["event"] for row in _events(repo, slug, "a")]
    assert names.count("accept_failed") == 3
    assert names.count("correction") == 1
    assert names.count("reviewer") == 1
    assert names[-1] == "needs_you"


def test_ladder_succeeds_on_the_correction_attempt(repo: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_OC_MODE", "fix_on_correction")
    slug = _production(repo)

    assert engine.run(repo, slug) == "waiting_gate:g"
    events = _events(repo, slug, "a")
    assert [row["event"] for row in events].count("correction") == 1
    assert "reviewer" not in [row["event"] for row in events]
    assert events[-1]["event"] == "finished"
    assert events[-1]["attempt"] is None  # the engine's finished row
    correction = next(row for row in events if row["event"] == "correction")
    assert correction["attempt"] == 2


def test_ladder_succeeds_on_the_tier2_reviewer(repo: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_OC_MODE", "fix_on_reviewer")
    slug = _production(repo)

    assert engine.run(repo, slug) == "waiting_gate:g"
    events = _events(repo, slug, "a")
    reviewer = next(row for row in events if row["event"] == "reviewer")
    assert reviewer["model"] == models.opencode_ids("reviewer", REPO)[0]
    assert reviewer["model"] == "opencode-go/deepseek-v4-pro"
    assert events[-1]["event"] == "finished"


# --- 5. provider fallback -----------------------------------------------------


def test_transport_error_falls_back_to_the_hive_model(repo: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_OC_MODE", "transport")
    slug = _production(repo)

    assert engine.run(repo, slug) == "waiting_gate:g"
    events = _events(repo, slug, "a")
    fallbacks = [row for row in events if row["event"] == "provider_fallback"]
    assert fallbacks
    assert fallbacks[-1]["model"].startswith("hiveai/")
    assert events[-1]["event"] == "finished"


# --- 6. lock recovery ---------------------------------------------------------


def test_stale_lock_is_recovered(repo: Path) -> None:
    slug = _production(repo)
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    state.write_lock(repo, slug, dead.pid, "a")

    assert engine.run(repo, slug) == "waiting_gate:g"
    assert _events(repo, slug, "a")[0]["event"] == "recovered"
    assert state.read_lock(repo, slug) is None


def test_live_lock_refuses_to_start(repo: Path) -> None:
    slug = _production(repo)
    state.write_lock(repo, slug, os.getpid(), "a")

    with pytest.raises(RuntimeError, match="already running"):
        engine.run(repo, slug)
    state.clear_lock(repo, slug)


# --- 7. gate edits are detected ----------------------------------------------


def test_editing_an_approved_script_reopens_the_gate(repo: Path) -> None:
    slug = _at_opus_gate(repo)
    statuses = {row["stage"]: row["status"] for row in engine.stage_status(repo, slug)}
    assert statuses["g"] == "done"

    (state.production_dir(repo, slug) / "03_script.json").write_text('{"v": 2}\n', encoding="utf-8")
    statuses = {row["stage"]: row["status"] for row in engine.stage_status(repo, slug)}
    assert statuses["g"] == "waiting_gate"
    assert engine.run(repo, slug) == "waiting_gate:g"


# --- 8. model ids -------------------------------------------------------------


def test_opencode_ids_follow_provider_policy() -> None:
    ids = models.opencode_ids("scriptwriter", REPO)
    assert ids[0].startswith("opencode-go/")
    assert any(model_id.startswith("hiveai/") for model_id in ids[1:])
    assert not any("claude" in model_id for model_id in ids)
    with pytest.raises((ValueError, KeyError)):
        models.opencode_ids("creative_director", REPO)


# --- 9. registry validation ---------------------------------------------------


def test_real_pipeline_validates() -> None:
    pipeline = registry.load_pipeline(REPO)
    assert pipeline.formats["long"].stages[0] == "research"
    assert pipeline.stages["film"].kind == "opus"
    assert pipeline.opus.budget["film"] == 1


def test_unknown_role_fails_validation(tmp_path: Path) -> None:
    root = _build_repo(tmp_path)
    broken = TEST_PIPELINE.replace("{python}", sys.executable).replace(
        "role: scriptwriter", "role: not_a_role"
    )
    (root / "config" / "pipeline.yaml").write_text(broken, encoding="utf-8")
    with pytest.raises(ValueError, match="not_a_role"):
        registry.load_pipeline(root)


# --- 10. CLI ------------------------------------------------------------------


def test_cli_status_prints_every_stage(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    slug = _production(repo)
    assert cli.main(["conductor", "status", slug]) == 0
    out = capsys.readouterr().out
    for name in ("a", "b", "g", "f"):
        assert name in out.split()
    assert "pending" in out


def test_cli_make_refuses_an_existing_production(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    slug = _production(repo, slug="taken")
    assert cli.main(["make", "Any topic", "--style", "lt-engineering", "--slug", "taken"]) == 1
    assert "already exists" in capsys.readouterr().err
    assert slug == "taken"


def test_cli_make_creates_and_runs(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["make", "Why Leaves Turn Red", "--style", "lt-engineering"]) == 0
    out = capsys.readouterr().out
    assert "waiting_gate:g" in out
    prod = state.production_dir(repo, "why-leaves-turn-red")
    assert (prod / "conductor.json").is_file()
    assert json.loads((prod / "conductor.json").read_text(encoding="utf-8"))["style"] == "lt-engineering"


def test_slugify_matches_the_make_default() -> None:
    assert state.slugify("Why Leaves Turn Red!") == "why-leaves-turn-red"
    assert len(state.slugify("x" * 100)) == 48
