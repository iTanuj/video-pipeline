#!/usr/bin/env python3
"""Fetch the repo's audio (music + sound effects) and verify every file by sha256.

All media is excluded from git, so a fresh clone has no audio. `assets/audio_manifest.json`
records, for every file: its repo path, its sha256 and where it comes from (a direct https
URL, or a command that derives it). This script makes the clone match the manifest.

Usage:
  python scripts/fetch_audio.py [--check] [--from <folder>]

  --check        report only; download nothing and copy nothing
  --from FOLDER  copy any file in FOLDER (any name) whose sha256 matches a manifest row
                 before falling back to the network

Exit 0 only when every required file is present and has a hash the manifest accepts.
Nothing is ever kept that does not match: bad downloads are deleted before the run ends.
Standard library only, so it runs before the venv exists.
"""

from __future__ import annotations

import argparse
import http.client
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
USER_AGENT = "studio-fetch/1.0"
AUDIO_EXT = {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aiff", ".aif"}
TIMEOUT = 120
ATTEMPTS = 4
RETRY_SECONDS = float(os.environ.get("FETCH_RETRY_SECONDS", "3"))
CHUNK = 1 << 16


class BadRow(Exception):
    """The manifest itself is wrong (unsafe path, bad URL)."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def asset_path(raw: str, root: Path | None = None) -> Path:
    """Resolve a manifest path to a file inside assets/, or refuse it."""
    if not isinstance(raw, str) or not raw:
        raise BadRow(f"empty path: {raw!r}")
    if "\\" in raw:
        raise BadRow(f"backslash in path: {raw}")
    candidate = Path(raw)
    if candidate.is_absolute() or candidate.parts[:1] != ("assets",):
        raise BadRow(f"path must start with assets/: {raw}")
    if ".." in candidate.parts:
        raise BadRow(f"'..' in path: {raw}")
    base = (root or ROOT).resolve()
    assets = (base / "assets").resolve()
    target = (base / candidate).resolve()
    if target.parent != assets and assets not in target.parents:
        raise BadRow(f"path escapes assets/: {raw}")
    if target.suffix.lower() not in AUDIO_EXT:
        raise BadRow(f"not an audio file: {raw}")
    return target


def accepted_hashes(row: dict) -> list[str]:
    hashes = [str(row["sha256"]).lower()]
    for extra in row.get("alt_sha256") or []:
        hashes.append(str(extra).lower())
    return hashes


def download(url: str, target: Path, accept: list[str], *, attempts: int = ATTEMPTS) -> str:
    """Download to a temporary file, keep it only on a hash match. Returns the hash seen.

    A short or different download is usually transient (a cut connection, a busy host),
    so it is retried. The size received is printed so a persistent failure shows why.
    """
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise BadRow(f"only https downloads are allowed: {url}")
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                expected = (getattr(response, "headers", None) or {}).get("Content-Length")
                with partial.open("wb") as handle:
                    shutil.copyfileobj(response, handle, CHUNK)
            seen = sha256_file(partial)
            if seen in accept:
                os.replace(partial, target)
                return seen
            got = partial.stat().st_size
            partial.unlink()
            print(
                f"retry    {target.name}: attempt {attempt}/{attempts} got {got} bytes"
                f" (server said {expected or 'unknown'}), sha256 {seen[:12]} does not match"
            )
            if attempt == attempts:
                return seen
        except (OSError, http.client.HTTPException) as exc:
            partial.unlink(missing_ok=True)
            print(f"retry    {target.name}: attempt {attempt}/{attempts} failed: {exc}")
            if attempt == attempts:
                raise
        except BaseException:
            partial.unlink(missing_ok=True)
            raise
        time.sleep(RETRY_SECONDS * attempt)
    raise BadRow("attempts must be at least 1")


def hash_index(folder: Path) -> dict[str, Path]:
    """sha256 -> file, for every audio file under `folder` (any name)."""
    index: dict[str, Path] = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in AUDIO_EXT:
            index.setdefault(sha256_file(path), path)
    return index


def load_manifest(root: Path | None = None, manifest: Path | None = None) -> list[dict]:
    base = Path(root) if root is not None else ROOT
    path = manifest if manifest is not None else base / "assets" / "audio_manifest.json"
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise BadRow("manifest is empty")
    for row in rows:
        asset_path(row["path"], base)
        if len(row.get("sha256", "")) != 64:
            raise BadRow(f"bad sha256 for {row['path']}")
        if not row.get("url") and not row.get("derived_by") and not row.get("note"):
            raise BadRow(f"{row['path']} has no url, derived_by or note")
    return rows


def state_of(row: dict, target: Path) -> str:
    """present | wrong | absent"""
    if not target.is_file():
        return "absent"
    return "present" if sha256_file(target) in accepted_hashes(row) else "wrong"


def run(args: argparse.Namespace, root: Path | None = None) -> int:
    from studio import tasks  # local import: the manifest check must work without it

    base = Path(root) if root is not None else ROOT
    manifest = base / "assets" / "audio_manifest.json"
    try:
        rows = load_manifest(base, manifest)
    except (BadRow, OSError, KeyError, ValueError) as exc:
        raise tasks.TaskFailure(
            f"manifest is unusable: {exc}",
            code="fetch.manifest",
            fix="Fix assets/audio_manifest.json (paths must stay inside assets/, hashes 64 hex).",
        ) from None
    source = Path(args.source).expanduser() if args.source else None
    if source is not None and not source.is_dir():
        raise tasks.TaskFailure(
            f"--from folder not found: {source}",
            code="fetch.from_missing",
            fix="Pass an existing folder that holds a copy of the audio files.",
        )
    index = hash_index(source) if source is not None else {}

    missing: list[str] = []
    wrong: list[str] = []
    optional: list[str] = []
    used_bytes = 0
    fetched = 0

    with tasks.task("Fetch audio", kind="script", root=base) as job:
        with job.step(f"manifest: {len(rows)} files") as step:
            step.note(f"{manifest.name}, {len(rows)} rows")

        for row in rows:
            target = asset_path(row["path"], base)
            accept = accepted_hashes(row)
            required = row.get("required", True)
            state = state_of(row, target)
            label = row["path"]

            if state == "present":
                print(f"ok       {label}")
                continue
            if args.check:
                if state == "wrong":
                    print(f"WRONG    {label} (sha256 does not match; delete it and re-run)")
                    (wrong if required else optional).append(label)
                else:
                    print(f"MISSING  {label}" + ("" if required else " (optional)"))
                    (missing if required else optional).append(label)
                continue

            copied_from = next((p for p in (index.get(h) for h in accept) if p is not None), None)
            if copied_from is not None:
                with job.step(f"copy {label}"):
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(copied_from, target)
                    if sha256_file(target) not in accept:  # pragma: no cover - index is by hash
                        target.unlink(missing_ok=True)
                        raise tasks.TaskFailure(
                            f"copy of {label} did not verify",
                            code="fetch.copy_mismatch",
                            fix="Check the source folder for a corrupt file.",
                        )
                used_bytes += target.stat().st_size
                print(f"copied   {label} <- {copied_from}")
                continue

            url = row.get("url")
            if not url:
                hint = row.get("derived_by") or row.get("note") or "no source"
                if required:
                    wrong.append(label)
                else:
                    optional.append(label)
                print(f"SKIP     {label} (no url; {hint})")
                continue

            try:
                with job.step(f"download {label}"):
                    seen = download(url, target, accept)
            except (urllib.error.URLError, OSError) as exc:
                print(f"FAILED   {label}: {exc}")
                (wrong if required else optional).append(label)
                continue
            if seen not in accept:
                print(f"BAD      {label}: downloaded sha256 {seen[:12]} is not in the manifest")
                (wrong if required else optional).append(label)
                continue
            used_bytes += target.stat().st_size
            fetched += 1
            note = "" if seen == accept[0] else " (accepted alternate hash, upstream re-encode)"
            print(f"got      {label}{note}")

    total = len(rows)
    print()
    print(f"{total} files in the manifest: {fetched} downloaded, {len(optional)} optional/derived, "
          f"{len(missing)} missing, {len(wrong)} wrong")
    if used_bytes:
        print(f"{used_bytes / 1e6:.1f} MB on disk")
    if missing or wrong:
        print()
        print("Not complete. Fix these:")
        for label in missing:
            print(f"  missing  {label}")
        for label in wrong:
            print(f"  wrong    {label}")
        print("Re-run `python scripts/fetch_audio.py`, or copy a good local copy with")
        print("`python scripts/fetch_audio.py --from <folder>`.")
        return 1
    if args.check:
        print("audio complete")
    return 0


def main(argv: list[str] | None = None) -> int:
    from studio import tasks  # noqa: F401  (import once; keeps --help working)

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report only, change nothing")
    parser.add_argument("--from", dest="source", metavar="FOLDER", help="copy matching files from FOLDER first")
    args = parser.parse_args(argv)
    try:
        return run(args)
    except tasks.TaskFailure as exc:
        print(f"failed: {exc.reason}")
        if exc.fix:
            print(f"fix: {exc.fix}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
