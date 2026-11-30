"""Every sfx file on disk is catalogued with a CC0 licence and an unchanged hash, and every row exists.

Same rule as tests/test_music_catalog.py (an uncatalogued sound can reach a video with no licence record),
plus a content hash so a silently replaced file is caught.

Audio is not in git, so the checks that hash files skip in a fresh clone
(`python scripts/fetch_audio.py` puts them back); the catalogue checks always run.
"""
import hashlib
import json
from pathlib import Path

import pytest

SFX = Path(__file__).resolve().parent.parent / "assets" / "sfx"
AUDIO = {".mp3", ".ogg", ".flac", ".wav", ".m4a"}


def catalog() -> list[dict]:
    return json.loads((SFX / "catalog.json").read_text())


def test_every_row_has_a_cc0_licence_source_and_credit():
    for row in catalog():
        assert row.get("licence") == "CC0-1.0", row["id"]
        assert row.get("source_url") and row.get("credit_line") and row.get("licence_url"), row["id"]


def test_every_row_exists_with_a_matching_hash():
    missing = [row["file"] for row in catalog() if not (SFX / row["file"]).is_file()]
    if missing:
        pytest.skip(
            f"needs downloaded audio ({len(missing)} files missing, e.g. {missing[0]}): "
            "run python scripts/fetch_audio.py"
        )
    for row in catalog():
        path = SFX / row["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"], row["id"]


def test_every_audio_file_on_disk_is_catalogued():
    listed = {row["file"] for row in catalog()}
    on_disk = {str(p.relative_to(SFX)) for p in SFX.rglob("*") if p.suffix.lower() in AUDIO}
    if not on_disk:
        pytest.skip("needs downloaded audio (no sfx on disk): run python scripts/fetch_audio.py")
    assert on_disk == listed, sorted(on_disk ^ listed)[:5]


def test_ids_and_files_are_unique():
    rows = catalog()
    assert len({r["id"] for r in rows}) == len(rows)
    assert len({r["file"] for r in rows}) == len(rows)
