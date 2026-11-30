"""`studio film-brief`: the Tier-0 bundle the long-form film builder reads.

Offline: a temp project root with a 2-chapter / 4-line script, two silent block
wavs whose measured gaps must survive the rebuild, and an approvals table the
test can corrupt to prove the refusal paths.
"""

from __future__ import annotations

import json

import numpy as np
import pytest
import soundfile as sf

from studio import filmbrief
from studio.cli import main

SLUG = "fixture-film"
STYLE = "lt-test"
STYLE_MD = "# STYLE\nA neutral isometric diorama with one orange subject.\n"

SCRIPT = {
    "title": "The Fixture Film",
    "target_seconds": 200,
    "niche": "science",
    "packaging": {
        "title": "The Fixture Film",
        "thumbnail_text": "Two words",
        "promise": "how a fixture film gets finished",
    },
    "structure": {
        "chapters": [
            {"chapter": "A", "title": "One sheet", "lines": "L01, L02", "rehook": "L02"},
            {"chapter": "B", "title": "The drain", "lines": "L03, L04"},
        ],
        "loops": [
            {"id": "Q1", "question": "why the blood stays salty", "planted": "L01", "paid": "L04"}
        ],
    },
    "lines": [
        {"id": "L01", "text": "Water gets in.", "emph": ["in"], "block": "A1"},
        {"id": "L02", "text": "It comes through one sheet.", "block": "A1"},
        {"id": "L03", "text": "The kidney takes the water.", "block": "B1"},
        {"id": "L04", "text": "Not lost.", "block": "B1"},
    ],
}

TIMING = {
    "hash": "0" * 64,
    "provider": "kokoro",
    "duration": 2.0,
    "segment_times": {
        "L01": [0.0, 0.5],
        "L02": [0.6, 1.0],
        "L03": [1.1, 1.5],
        "L04": [1.6, 2.0],
    },
    "words": [
        {"w": "Water", "s": 0.0, "e": 0.2},
        {"w": "gets", "s": 0.2, "e": 0.35},
        {"w": "in.", "s": 0.35, "e": 0.5},
        {"w": "It", "s": 0.6, "e": 0.7},
        {"w": "comes", "s": 0.7, "e": 0.85},
        {"w": "through", "s": 0.85, "e": 1.0},
        {"w": "The", "s": 1.1, "e": 1.2},
        {"w": "kidney", "s": 1.2, "e": 1.35},
        {"w": "takes", "s": 1.35, "e": 1.5},
        {"w": "Not", "s": 1.6, "e": 1.75},
        {"w": "lost.", "s": 1.75, "e": 2.0},
    ],
    "blocks": [
        {"id": "A1", "start": 0.0, "end": 1.0},
        {"id": "B1", "start": 1.1, "end": 2.0},
    ],
}


def _wav(path, seconds: float, rate: int = 24000) -> None:
    sf.write(str(path), np.zeros(int(rate * seconds), dtype="float32"), rate, subtype="PCM_16")


@pytest.fixture
def root(tmp_path):
    prod = tmp_path / "productions" / SLUG
    audio = prod / "06_audio"
    audio.mkdir(parents=True)
    (prod / "03_script.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    (audio / "timing.json").write_text(json.dumps(TIMING), encoding="utf-8")
    _wav(audio / "block_000.wav", 1.0)
    _wav(audio / "block_001.wav", 0.9)
    (prod / "05_storyboard.json").write_text(
        json.dumps(
            {
                "music_plan": {
                    "tracks": {"main": "assets/music/fixture/fixture_track.mp3"},
                    "sections": [{"id": "open", "track": "main", "from": 0.0, "to": 12.0}],
                }
            }
        ),
        encoding="utf-8",
    )

    style_dir = tmp_path / "harness" / "style" / STYLE
    style_dir.mkdir(parents=True)
    (style_dir / "STYLE.md").write_text(STYLE_MD, encoding="utf-8")
    (style_dir / "style.json").write_text(json.dumps({"slug": STYLE, "brand": "lever-theory"}))
    brand = tmp_path / "harness" / "style" / "lever-theory"
    brand.mkdir()
    (brand / "BRAND.md").write_text("# Brand\n", encoding="utf-8")

    digest = filmbrief.sha256_file(style_dir / "STYLE.md")[:12]
    approvals = tmp_path / "APPROVALS.md"
    approvals.write_text(
        "# Style approvals\n\n"
        "| style | approved by | at | STYLE.md sha256 | styleframe sha256 | note |\n"
        "|---|---|---|---|---|---|\n"
        f"| {STYLE} | user | 2026-11-26 | {digest} | abc123def456 | fixture |\n",
        encoding="utf-8",
    )
    return tmp_path


def test_brief_bundle_and_ascending_words(root):
    report = filmbrief.build_brief(SLUG, STYLE, root=root, approvals_path=root / "APPROVALS.md")
    out = report["out_dir"]

    for name in (
        "narration.wav",
        "words.json",
        "lines.json",
        "chapters.json",
        "script.md",
        "packaging.json",
        "music.json",
        "style.json",
        "BRIEF.md",
    ):
        assert (out / name).is_file(), name

    words = json.loads((out / "words.json").read_text())
    assert [word["start"] for word in words] == sorted(word["start"] for word in words)
    assert words[0] == {"w": "Water", "start": 0.0, "end": 0.2, "line": "L01", "chapter": "A"}
    assert {word["line"] for word in words} == {"L01", "L02", "L03", "L04"}

    lines = json.loads((out / "lines.json").read_text())
    assert [line["id"] for line in lines] == ["L01", "L02", "L03", "L04"]
    assert lines[0]["emph"] == ["in"] and lines[2]["chapter"] == "B"

    chapters = json.loads((out / "chapters.json").read_text())
    assert [chapter["chapter"] for chapter in chapters] == ["A", "B"]
    assert chapters[0]["start"] == 0.0 and chapters[1]["end"] == 2.0
    assert chapters[0]["rehook"] == "L02"
    assert chapters[0]["loops_planted"][0]["id"] == "Q1"
    assert chapters[1]["loops_paid"][0]["id"] == "Q1"

    packaging = json.loads((out / "packaging.json").read_text())
    assert packaging["promise"] == "how a fixture film gets finished"
    assert packaging["niche"] == "science"

    music = json.loads((out / "music.json").read_text())
    assert music["track"] == "assets/music/fixture/fixture_track.mp3"
    assert music["planned_sections"][0]["id"] == "open"

    style = json.loads((out / "style.json").read_text())
    assert style["approved"] is True
    assert style["style_sha_now"] == style["style_sha_approved"]
    assert style["brand_dir"].endswith("lever-theory")

    info = sf.info(str(out / "narration.wav"))
    assert info.duration == pytest.approx(2.0, abs=0.05)  # blocks + their 0.1 s gap
    assert "narration.wav" in (out / "BRIEF.md").read_text()


def test_rerun_overwrites_in_place(root):
    first = filmbrief.build_brief(SLUG, STYLE, root=root, approvals_path=root / "APPROVALS.md")
    second = filmbrief.build_brief(SLUG, STYLE, root=root, approvals_path=root / "APPROVALS.md")
    assert first["out_dir"] == second["out_dir"]
    assert (second["out_dir"] / "BRIEF.md").is_file()


def test_refuses_unapproved_style(root):
    approvals = root / "APPROVALS.md"
    approvals.write_text(
        "| style | approved by | at | STYLE.md sha256 | styleframe sha256 | note |\n"
        "|---|---|---|---|---|---|\n"
        "| lt-other | user | 2026-11-26 | 0123456789ab | abc123def456 | not this one |\n",
        encoding="utf-8",
    )
    with pytest.raises(filmbrief.BriefError, match="not approved"):
        filmbrief.build_brief(SLUG, STYLE, root=root, approvals_path=approvals)


def test_refuses_missing_approvals_file(root):
    with pytest.raises(filmbrief.BriefError, match="no approvals file"):
        filmbrief.build_brief(SLUG, STYLE, root=root, approvals_path=root / "missing.md")


def test_refuses_hash_mismatch_and_prints_both(root):
    approvals = root / "APPROVALS.md"
    approvals.write_text(
        "| style | approved by | at | STYLE.md sha256 | styleframe sha256 | note |\n"
        "|---|---|---|---|---|---|\n"
        f"| {STYLE} | user | 2026-11-26 | 0123456789ab | abc123def456 | stale |\n",
        encoding="utf-8",
    )
    with pytest.raises(filmbrief.BriefError) as raised:
        filmbrief.build_brief(SLUG, STYLE, root=root, approvals_path=approvals)
    message = str(raised.value)
    assert "0123456789ab" in message
    assert filmbrief.sha256_file(root / "harness" / "style" / STYLE / "STYLE.md")[:12] in message


def test_cli_fails_without_packaging_or_timing(root, monkeypatch, capsys):
    monkeypatch.setattr("studio.paths.ROOT", root)
    assert main(["film-brief", SLUG, "--style", STYLE]) == 1  # no approvals table at root
    assert "no approvals file" in capsys.readouterr().err


def test_cli_refuses_missing_timing(root, monkeypatch, capsys):
    monkeypatch.setattr("studio.paths.ROOT", root)
    (root / "harness" / "style" / "APPROVALS.md").write_text(
        (root / "APPROVALS.md").read_text(), encoding="utf-8"
    )
    (root / "productions" / SLUG / "06_audio" / "timing.json").unlink()
    assert main(["film-brief", SLUG, "--style", STYLE]) == 1
    assert "no voice timing found" in capsys.readouterr().err


def test_music_pick_from_the_app_wins_over_the_storyboard_plan(root):
    catalog = root / "assets" / "music" / "catalog.json"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(
        json.dumps(
            [
                {
                    "id": "picked",
                    "file": "picked/picked_track.mp3",
                    "title": "Picked",
                    "artist": "Picked Artist",
                    "licence": "CC0 1.0",
                    "credit_line": "Music: Picked, CC0.",
                }
            ]
        ),
        encoding="utf-8",
    )
    pick = {
        "track_id": "picked",
        "file": "assets/music/picked/picked_track.mp3",
        "picked_by": "user",
        "at": "2026-11-28T10:00:00Z",
    }
    (root / "productions" / SLUG / "music_pick.json").write_text(
        json.dumps(pick), encoding="utf-8"
    )

    report = filmbrief.build_brief(SLUG, STYLE, root=root, approvals_path=root / "APPROVALS.md")
    music = json.loads((report["out_dir"] / "music.json").read_text())

    assert report["music_track"] == "assets/music/picked/picked_track.mp3"
    assert music["track"] == "assets/music/picked/picked_track.mp3"
    assert music["tracks"] == {"main": "assets/music/picked/picked_track.mp3"}
    assert music["title"] == "Picked"
    assert music["artist"] == "Picked Artist"
    assert music["licence"] == "CC0 1.0"
    assert music["credit_line"] == "Music: Picked, CC0."
    assert music["catalogued"] is True
    assert music["planned_sections"] == []  # the storyboard plan is ignored
    assert "Music: Picked, CC0." in (report["out_dir"] / "BRIEF.md").read_text()
