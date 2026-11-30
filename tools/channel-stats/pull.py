#!/usr/bin/env python3
"""Pull the public numbers of one YouTube channel (data only, no analysis).

Steps 1-5 of `.work/prompts/audit_public_pull.md`:

  1. `--flat-playlist -J` on /shorts, /videos and /streams, recording each tab.
  2. `-j --skip-download` per video: title, upload date, duration, views, likes,
     comments, description, tags, thumbnail URL and webpage URL.
  3. `videos.json` (oldest first) and `videos.csv`, both with `days_since_upload`
     and `views_per_day`.
  4. Each best thumbnail to `thumbs/<upload_date>_<id>.jpg` (the name comes from the
     data, never from the title).
  5. The channel header to `channel.json` (subscriber count and description).

No API keys, no login, no cookies, nothing downloaded except the thumbnails.

    python3 tools/channel-stats/pull.py --channel https://www.youtube.com/@TheWhatIfClubTV
    studio channel-stats                      # same, channel from config/channel.yaml
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

TABS: tuple[tuple[str, str], ...] = (("short", "shorts"), ("long", "videos"), ("stream", "streams"))
DEFAULT_CHANNEL = "https://www.youtube.com/@TheWhatIfClubTV"
DEFAULT_OUT = Path("research") / "channel-audit" / "public"
CSV_COLUMNS: tuple[str, ...] = (
    "id", "tab", "title", "upload_date", "duration", "view_count", "like_count",
    "comment_count", "days_since_upload", "views_per_day", "webpage_url", "thumbnail",
)
KEPT: tuple[str, ...] = (
    "id", "tab", "title", "upload_date", "duration", "view_count", "like_count",
    "comment_count", "description", "tags", "thumbnail", "webpage_url",
)
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) channel-stats/1.0"


def find_yt_dlp(explicit: str | None = None) -> str:
    """The yt-dlp binary: the flag, then PATH, then the two usual user installs."""
    if explicit:
        return explicit
    for candidate in (
        shutil.which("yt-dlp"),
        os.path.expanduser("~/.local/bin/yt-dlp"),
        os.path.expanduser("~/bin/yt-dlp"),
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    raise FileNotFoundError(
        "yt-dlp not found. Install with: python3 -m pip install --user -U yt-dlp"
    )


def _json_of(binary: str, args: Sequence[str], *, sleep: float = 0.0) -> Any:
    """Run yt-dlp once and parse its stdout as JSON. Raises RuntimeError with the error line."""
    if sleep:
        time.sleep(sleep)
    completed = subprocess.run(
        [binary, *args], capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        line = (completed.stderr or completed.stdout or "").strip().splitlines()
        raise RuntimeError(line[-1] if line else f"yt-dlp exited {completed.returncode}")
    try:
        return json.loads(completed.stdout or "null")
    except json.JSONDecodeError as error:
        raise RuntimeError(f"yt-dlp printed no JSON: {error}") from None


def list_tab(binary: str, channel: str, tab: str, path: str) -> list[str]:
    """The video ids of one tab (`/shorts`, `/videos`, `/streams`). An empty tab is fine."""
    url = f"{channel.rstrip('/')}/{path}"
    payload = _json_of(binary, ["--flat-playlist", "-J", "--skip-download", url])
    if not isinstance(payload, dict):
        return []
    entries = payload.get("entries") or []
    ids: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        vid = str(entry.get("id") or "").strip()
        if vid and vid not in ids:
            ids.append(vid)
    return ids


def video_detail(binary: str, vid: str, tab: str) -> dict[str, Any]:
    """One video's public fields, keeping only the documented keys."""
    payload = _json_of(
        binary,
        ["-j", "--skip-download", f"https://www.youtube.com/watch?v={vid}"],
        sleep=1.0,
    )
    if not isinstance(payload, dict):
        raise RuntimeError(f"no data for {vid}")
    row: dict[str, Any] = {key: payload.get(key) for key in KEPT if key not in ("id", "tab")}
    row["id"] = str(payload.get("id") or vid)
    row["tab"] = tab
    return row


def days_since(upload_date: str | None, today: dt.date) -> int | None:
    """`YYYYMMDD` -> whole days before `today`; None when the date is missing or odd."""
    text = str(upload_date or "").strip()
    if len(text) != 8 or not text.isdigit():
        return None
    try:
        uploaded = dt.date(int(text[:4]), int(text[4:6]), int(text[6:]))
    except ValueError:
        return None
    return (today - uploaded).days


def enrich(rows: Iterable[dict[str, Any]], today: dt.date) -> list[dict[str, Any]]:
    """Add `days_since_upload` and `views_per_day`, then order oldest upload first."""
    out: list[dict[str, Any]] = []
    for row in rows:
        age = days_since(row.get("upload_date"), today)
        views = row.get("view_count")
        row = dict(row)
        row["days_since_upload"] = age
        row["views_per_day"] = (
            round(views / (age + 1), 3)
            if isinstance(views, int) and age is not None
            else None
        )
        out.append(row)
    return sorted(out, key=lambda row: (str(row.get("upload_date") or ""), str(row.get("id") or "")))


def thumbnail_name(row: dict[str, Any]) -> str:
    """`<upload_date>_<id>.jpg`, built from the data and never from the title."""
    stamp = str(row.get("upload_date") or "nodate")
    safe_stamp = "".join(ch for ch in stamp if ch.isdigit()) or "nodate"
    safe_id = "".join(ch for ch in str(row.get("id") or "") if ch.isalnum() or ch in "-_")
    return f"{safe_stamp}_{safe_id or 'unknown'}.jpg"


def fetch_bytes(url: str, timeout: float = 30.0) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - https only
        return response.read()


def pull(
    channel: str,
    out_dir: Path,
    *,
    yt_dlp: str | None = None,
    fetch: Callable[[str], bytes] | None = None,
    today: dt.date | None = None,
    thumbs: bool = True,
    log: Callable[[str], None] = lambda line: None,
) -> dict[str, Any]:
    """Run steps 1-5. Returns the written summary (counts and any failure lines)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    binary = find_yt_dlp(yt_dlp)
    fetch = fetch or fetch_bytes
    today = today or dt.date.today()

    found: list[tuple[str, str]] = []
    for tab, path in TABS:
        ids = list_tab(binary, channel, tab, path)
        log(f"{tab}: {len(ids)} uploads")
        found.extend((vid, tab) for vid in ids)

    rows: list[dict[str, Any]] = []
    failures: list[str] = []
    for vid, tab in found:
        try:
            rows.append(video_detail(binary, vid, tab))
        except (RuntimeError, OSError) as error:
            failures.append(f"{vid} ({tab}): {error}")
            log(f"failed {vid}: {error}")
    rows = enrich(rows, today)

    (out_dir / "videos.json").write_text(
        json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (out_dir / "videos.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CSV_COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    if thumbs:
        folder = out_dir / "thumbs"
        folder.mkdir(parents=True, exist_ok=True)
        for row in rows:
            url = row.get("thumbnail")
            if not isinstance(url, str) or not url.startswith("http"):
                continue
            try:
                (folder / thumbnail_name(row)).write_bytes(fetch(url))
            except Exception as error:  # noqa: BLE001 - a missing thumbnail must not stop the pull
                failures.append(f"{row.get('id')}: thumbnail {error}")

    header = _json_of(
        binary,
        ["-J", "--flat-playlist", "--playlist-items", "0", channel.rstrip("/")],
    )
    channel_row = {
        key: header.get(key)
        for key in (
            "id", "channel", "title", "channel_follower_count", "description",
            "channel_url", "webpage_url", "tags",
        )
        if isinstance(header, dict)
    }
    channel_row["fetched"] = dt.datetime.now().isoformat(timespec="seconds")
    (out_dir / "channel.json").write_text(
        json.dumps(channel_row, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    return {
        "videos": len(rows),
        "with_views": sum(1 for row in rows if isinstance(row.get("view_count"), int)),
        "failures": failures,
        "out_dir": str(out_dir),
    }


def default_channel(root: Path | None = None) -> str:
    """`youtube_url` from config/channel.yaml, else the known channel."""
    import yaml

    base = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    try:
        raw = yaml.safe_load((base / "config" / "channel.yaml").read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return DEFAULT_CHANNEL
    url = raw.get("youtube_url") if isinstance(raw, dict) else None
    return str(url).strip() if isinstance(url, str) and url.strip() else DEFAULT_CHANNEL


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pull one channel's public numbers.")
    parser.add_argument("--channel", default=None, help=f"channel URL (default: {DEFAULT_CHANNEL})")
    parser.add_argument("--out", type=Path, default=None, help="output folder")
    parser.add_argument("--yt-dlp", default=None, help="path to the yt-dlp binary")
    parser.add_argument("--no-thumbs", action="store_true", help="skip the thumbnail downloads")
    args = parser.parse_args(argv)

    out_dir = args.out or Path(__file__).resolve().parents[2] / DEFAULT_OUT
    try:
        summary = pull(
            args.channel or default_channel(),
            out_dir,
            yt_dlp=args.yt_dlp,
            thumbs=not args.no_thumbs,
            log=lambda line: print(line, file=sys.stderr),
        )
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 1
    except RuntimeError as error:
        print(f"pull failed: {error}", file=sys.stderr)
        return 1
    print(f"{summary['videos']} videos ({summary['with_views']} with a view count) -> {out_dir}")
    for line in summary["failures"]:
        print(f"  failed: {line}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
