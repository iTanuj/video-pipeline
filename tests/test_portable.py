"""A clone with no media must still fetch audio, report health and stay portable.

Every audio file is excluded from git, so the tests here work from the manifest
(`assets/audio_manifest.json`) and from synthetic fixtures: no test downloads
44 MB of music to prove a hash check works.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[1]
MEDIA_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff",
    ".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v",
    ".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac", ".aiff", ".aif",
    ".npy", ".raw",
}
CODE_DIRS = ("config", "studio", "scripts", "tools")
TEXT_SUFFIXES = {".py", ".sh", ".yaml", ".yml", ".json", ".md", ".txt", ".plist", ".template"}


def _module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"cannot import {path}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(*args: str) -> list[str] | None:
    try:
        done = subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, text=True, timeout=60
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return [line for line in done.stdout.splitlines() if line.strip()]


@pytest.fixture(scope="module")
def fetch() -> Any:
    return _module("portable_fetch_audio", REPO / "scripts" / "fetch_audio.py")


@pytest.fixture(scope="module")
def doctor() -> Any:
    module = pytest.importorskip("studio.doctor")  # relative imports need the package
    return module


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fake_repo(tmp_path: Path, payload: bytes) -> tuple[Path, dict]:
    """A minimal repo: one manifest row for `assets/music/tone.mp3`."""
    root = tmp_path / "repo"
    (root / "assets" / "music").mkdir(parents=True)
    row = {
        "path": "assets/music/tone.mp3",
        "sha256": _sha(payload),
        "bytes": len(payload),
        "url": None,
        "derived_by": None,
        "note": "test fixture, not downloadable",
        "source_page": "https://example.test/tone",
        "licence": "CC0-1.0",
        "credit": "Test",
    }
    (root / "assets" / "audio_manifest.json").write_text(
        json.dumps([row], indent=1), encoding="utf-8"
    )
    return root, row


def test_a_matching_file_in_the_from_folder_is_copied(
    fetch: Any, tmp_path: Path
) -> None:
    payload = b"fake mp3 bytes for the copy test"
    root, _ = _fake_repo(tmp_path, payload)
    source = tmp_path / "from"
    source.mkdir()
    (source / "renamed.mp3").write_bytes(payload)  # any name, same hash

    assert fetch.run(argparse.Namespace(check=False, source=str(source)), root=root) == 0
    target = root / "assets" / "music" / "tone.mp3"
    assert target.read_bytes() == payload
    # a second run finds it already present and keeps it
    assert fetch.run(argparse.Namespace(check=True, source=None), root=root) == 0


def test_a_wrong_file_is_not_copied_and_nothing_is_left_behind(
    fetch: Any, tmp_path: Path
) -> None:
    root, _ = _fake_repo(tmp_path, b"the real bytes")
    source = tmp_path / "from"
    source.mkdir()
    (source / "renamed.mp3").write_bytes(b"the wrong bytes")

    assert fetch.run(argparse.Namespace(check=False, source=str(source)), root=root) == 1
    target = root / "assets" / "music" / "tone.mp3"
    assert not target.exists()
    assert list((root / "assets" / "music").iterdir()) == []


def test_a_bad_download_is_deleted_and_a_good_one_is_kept(
    fetch: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served = {"body": b""}

    class Response(io.BytesIO):
        def __enter__(self) -> "Response":  # noqa: D105 - context manager protocol
            return self

        def __exit__(self, *exc: object) -> None:
            self.close()

    def fake_urlopen(request: Any, timeout: float = 0) -> Response:  # noqa: ARG001
        return Response(served["body"])

    monkeypatch.setattr(fetch, "RETRY_SECONDS", 0)
    monkeypatch.setattr(fetch.urllib.request, "urlopen", fake_urlopen)
    target = tmp_path / "assets" / "music" / "tone.mp3"

    served["body"] = b"not what the manifest expects"
    seen = fetch.download("https://example.test/tone.mp3", target, [_sha(b"expected")])
    assert seen == _sha(served["body"])  # it reports what it saw
    assert not target.exists()
    assert not target.with_name(target.name + ".part").exists()

    served["body"] = b"expected"
    assert fetch.download("https://example.test/tone.mp3", target, [_sha(b"expected")]) == _sha(b"expected")
    assert target.read_bytes() == b"expected"


def test_an_alternative_hash_is_accepted(fetch: Any, tmp_path: Path) -> None:
    row = {"path": "assets/music/tone.mp3", "sha256": "0" * 64, "alt_sha256": ["1" * 64]}
    assert fetch.accepted_hashes(row) == ["0" * 64, "1" * 64]


@pytest.mark.parametrize(
    "raw",
    [
        "../outside.mp3",
        "assets/../../outside.mp3",
        "/tmp/outside.mp3",
        "/Users/someone/outside.mp3",
        "assets/music/../../outside.mp3",
        "outside.mp3",
        "assets/music/tone.txt",
        "",
        "assets\\music\\tone.mp3",
    ],
)
def test_a_path_outside_assets_is_refused(fetch: Any, raw: str) -> None:
    with pytest.raises(fetch.BadRow):
        fetch.asset_path(raw, REPO)


def test_a_manifest_row_outside_assets_is_refused(fetch: Any, tmp_path: Path) -> None:
    root, row = _fake_repo(tmp_path, b"x")
    row["path"] = "../escape.mp3"
    (root / "assets" / "audio_manifest.json").write_text(json.dumps([row]), encoding="utf-8")
    with pytest.raises(fetch.BadRow):
        fetch.load_manifest(root)


def test_only_https_downloads_are_allowed(fetch: Any, tmp_path: Path) -> None:
    for url in ("http://example.test/tone.mp3", "ftp://example.test/tone.mp3"):
        with pytest.raises(fetch.BadRow):
            fetch.download(url, tmp_path / "assets" / "tone.mp3", ["0" * 64])


def test_the_manifest_covers_every_catalogued_file() -> None:
    manifest = json.loads((REPO / "assets" / "audio_manifest.json").read_text(encoding="utf-8"))
    by_path = {row["path"]: row for row in manifest}
    assert len(by_path) == len(manifest), "duplicate paths in the manifest"

    music = json.loads((REPO / "assets" / "music" / "catalog.json").read_text(encoding="utf-8"))
    sfx = json.loads((REPO / "assets" / "sfx" / "catalog.json").read_text(encoding="utf-8"))
    wanted = {f"assets/music/{row['file']}" for row in music}
    wanted |= {f"assets/sfx/{row['file']}" for row in sfx}
    missing = sorted(wanted - set(by_path))
    assert missing == [], f"catalogued but not in the manifest: {missing[:5]}"

    hashes = json.loads((REPO / "assets" / "audio_hashes.json").read_text(encoding="utf-8"))
    assert {row["path"] for row in hashes} == set(by_path)
    for row in hashes:
        assert by_path[row["path"]]["sha256"] == row["sha256"]

    for path, row in by_path.items():
        assert path.startswith("assets/")
        for key in ("licence", "credit", "source_page"):
            assert row.get(key), f"{path} has no {key}"
        if row.get("url"):
            assert row["url"].startswith("https://"), f"{path} is not an https URL"
        else:
            assert row.get("derived_by") or row.get("note"), f"{path} has no source at all"


def test_doctor_returns_structured_results_and_no_key_values(
    doctor: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    secrets = {
        "YOUTUBE_API_KEY": "yt-secret-value-9f2a",
        "GOOGLE_AI_STUDIO_API_KEY": "ai-secret-value-7b1c",
        "ELEVENLABS_API_KEY": "el-secret-value-4d3e",
    }
    for name, value in secrets.items():
        monkeypatch.setenv(name, value)

    results = doctor.checks(REPO)
    assert results, "doctor returned no checks"
    names = [check.name for check in results]
    assert "Apple Silicon" in names
    assert "audio" in " ".join(names).lower()
    for check in results:
        assert check.status in {"PASS", "WARN", "FAIL"}
        for secret in secrets.values():
            assert secret not in check.detail
            assert secret not in check.fix
    dumped = json.dumps([check.record() for check in results])
    for secret in secrets.values():
        assert secret not in dumped


def test_no_code_file_names_a_home_directory() -> None:
    offenders = []
    for folder in CODE_DIRS:
        for path in sorted((REPO / folder).rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.suffix not in TEXT_SUFFIXES:
                continue
            if "/Users/" in path.read_text(encoding="utf-8", errors="replace"):
                offenders.append(str(path.relative_to(REPO)))
    assert offenders == [], f"absolute home paths in: {offenders}"


def test_git_tracks_no_media_files() -> None:
    if not (REPO / ".git").exists():
        pytest.skip(f"{REPO.name} is a plain copy, not a git checkout: nothing to list")
    tracked = _git("ls-files")
    if tracked is None:
        pytest.skip("git is installed but `git ls-files` failed")
    offenders = [name for name in tracked if Path(name).suffix.lower() in MEDIA_SUFFIXES]
    assert offenders == [], f"media in git: {offenders[:10]}"


def test_the_setup_scripts_are_present_and_parse() -> None:
    for script in ("scripts/setup.sh", "scripts/smoke.sh"):
        path = REPO / script
        assert path.is_file(), f"{script} is missing"
        done = subprocess.run(["sh", "-n", str(path)], capture_output=True, text=True)
        assert done.returncode == 0, f"{script}: {done.stderr}"


def test_a_cut_download_is_retried_until_it_matches(tmp_path, monkeypatch, capsys) -> None:
    """Seen on a real fresh clone: two files arrived wrong once, then fine."""
    import hashlib
    import importlib.util
    import io

    path = Path(__file__).resolve().parent.parent / "scripts" / "fetch_audio.py"
    spec = importlib.util.spec_from_file_location("fetch_audio_retry", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "RETRY_SECONDS", 0)
    good = b"fLaC" + b"x" * 100
    bodies = [good[:20], good]

    class Response(io.BytesIO):
        headers = {"Content-Length": str(len(good))}

    monkeypatch.setattr(module.urllib.request, "urlopen", lambda *a, **k: Response(bodies.pop(0)))
    target = tmp_path / "a.flac"
    digest = hashlib.sha256(good).hexdigest()
    assert module.download("https://example.org/a.flac", target, [digest]) == digest
    assert target.read_bytes() == good and not (tmp_path / "a.flac.part").exists()
    assert "attempt 1/4 got 20 bytes" in capsys.readouterr().out
