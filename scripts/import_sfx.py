#!/usr/bin/env python3
"""Import a CC0 sound-effect subset from a local checkout of an audio library into assets/sfx/.

Usage: import_sfx.py <library-dir containing catalog.json> [--dry-run]
Only CC0-1.0 items in KEEP_CATEGORIES are copied (no credit burden). Every file's sha256 is
re-verified against the source catalog before and after copying; one catalog row per file is
written to assets/sfx/catalog.json. Deterministic: no model, no network.
"""
import hashlib, json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "sfx"
KEEP_CATEGORIES = {
    "impact", "whoosh", "footstep", "footsteps", "water-splash", "water-ambience", "weather-rain",
    "glass-foley", "metal-foley", "metal-prop", "wood-foley", "door-wood", "door-foley", "cloth-foley",
    "cloth-leather", "animal-dog", "animal-cat", "slime-squish", "plastic-foley", "kitchen-foley",
}
KEEP_SOURCES = None  # all sources that carry a kept category


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str]) -> int:
    lib = Path(argv[0]).resolve()
    dry = "--dry-run" in argv
    assets = json.loads((lib / "catalog.json").read_text())["assets"]
    rows, size = [], 0
    for a in assets:
        if a["license"]["id"] != "CC0-1.0" or a["kind"] not in ("sfx", "transition") or a["category"] not in KEEP_CATEGORIES:
            continue
        src = lib / a["path"]
        if sha(src) != a["sha256"]:
            raise SystemExit(f"source hash mismatch: {a['id']}")
        dest = OUT / a["category"] / Path(a["path"]).name
        rows.append({
            "id": a["id"], "file": str(dest.relative_to(OUT)), "category": a["category"],
            "kind": a["kind"], "author": a["author"], "licence": "CC0-1.0",
            "licence_url": a["license"]["url"], "source_url": a["source_url"],
            "sha256": a["sha256"], "duration": a["duration"],
            "credit_line": f"{a['author']}, {a['source_url']} (CC0, no credit required)",
        })
        size += a["bytes"]
        if not dry:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            if sha(dest) != a["sha256"]:
                raise SystemExit(f"copy hash mismatch: {a['id']}")
    rows.sort(key=lambda r: r["id"])
    print(f"{len(rows)} files, {size // 1024 // 1024} MB{' (dry run)' if dry else ''}")
    if not dry:
        (OUT / "catalog.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
