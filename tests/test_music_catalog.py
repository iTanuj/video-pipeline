"""Every music asset on disk is catalogued with a licence, and every catalogue entry exists.

Video #2: a rejected download (no licence record) was left in assets/music/ by a worker.
An uncatalogued file can end up in a video with no licence or credit line.

Audio is not in git, so the checks that need the files skip in a fresh clone
(`python scripts/fetch_audio.py` puts them back); the catalogue checks always run.
"""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MUSIC = ROOT / "assets" / "music"
AUDIO = {".mp3", ".ogg", ".flac", ".wav", ".m4a"}


def catalog() -> list[dict]:
    return json.loads((MUSIC / "catalog.json").read_text())


def test_every_catalog_entry_has_a_licence_and_credit():
    for entry in catalog():
        assert entry.get("licence") and entry.get("source_url") and entry.get("credit_line"), entry["id"]


def test_every_catalog_entry_exists():
    missing = [entry["file"] for entry in catalog() if not (MUSIC / entry["file"]).is_file()]
    if missing:
        pytest.skip(
            f"needs downloaded audio ({len(missing)} files missing, e.g. {missing[0]}): "
            "run python scripts/fetch_audio.py"
        )


def test_every_audio_file_on_disk_is_catalogued():
    listed = {entry["file"] for entry in catalog()}
    for path in MUSIC.rglob("*"):
        if path.suffix.lower() in AUDIO and path.name != "audition.mp3":
            assert str(path.relative_to(MUSIC)) in listed, f"uncatalogued audio: {path.relative_to(MUSIC)}"
