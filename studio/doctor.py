"""`studio doctor`: one line per prerequisite, PASS / WARN / FAIL, and the fix.

The second Mac's first question is "why doesn't this work yet". Every check here is
read-only: it never downloads, never installs, never prints a key. Exit 1 when any
check fails, so setup scripts and CI can rely on it.
"""

from __future__ import annotations

import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import paths, tasks

PINNED_COMMIT = "439b98a"
LEMO_URL = "https://github.com/lemomo-ai/lemo-opuscar.git"
CORE_MODULES = ("pydantic", "yaml", "httpx", "numpy", "soundfile", "faster_whisper")
OPTIONAL_MODULES = {"web": ("fastapi", "uvicorn"), "kokoro": ("kokoro_mlx", "mlx_audio")}
TOOLS = {
    "ffmpeg": ("ffmpeg", True, "brew install ffmpeg"),
    "ffprobe": ("ffprobe", True, "brew install ffmpeg"),
    "node": ("node", True, "brew install node"),
    "npm": ("npm", True, "brew install node"),
    "rubberband": ("rubberband", False, "brew install rubberband"),
    "yt-dlp": ("yt-dlp", False, "brew install yt-dlp"),
    "git": ("git", False, "xcode-select --install"),
}
OPTIONAL_KEYS = ("YOUTUBE_API_KEY", "GOOGLE_AI_STUDIO_API_KEY", "ELEVENLABS_API_KEY")
GOOGLE_DIR = Path.home() / ".config" / "levertheory"
KOKORO_CACHE = "models--mlx-community--Kokoro-82M-bf16"
WHISPER_CACHE = "models--Systran--faster-whisper-small.en"


@dataclass(frozen=True)
class Check:
    name: str
    status: str  # PASS | WARN | FAIL
    detail: str
    fix: str = ""

    def line(self) -> str:
        out = f"{self.status:<4} {self.name}: {self.detail}"
        if self.status != "PASS" and self.fix:
            out += f"\n     fix: {self.fix}"
        return out

    def record(self) -> dict[str, str]:
        return {"name": self.name, "status": self.status, "detail": self.detail, "fix": self.fix}


def _run(argv: list[str], timeout: int = 15) -> str | None:
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return (proc.stdout or proc.stderr).strip()


def _version_of(tool: str) -> str | None:
    for flag in ("-version", "--version", "-V"):
        out = _run([tool, flag], timeout=10)
        if out:
            return out.splitlines()[0].strip()
    return None


def _module_version(name: str) -> str | None:
    try:
        module = importlib.import_module(name)
    except Exception:
        return None
    return str(getattr(module, "__version__", "installed"))


def _hf_cached(name: str) -> Path | None:
    hub = Path(os.environ.get("HF_HOME") or (Path.home() / ".cache" / "huggingface"))
    for candidate in (hub / "hub" / name, hub / name):
        if candidate.is_dir():
            return candidate
    return None


def _lemo_path() -> Path:
    return Path(os.environ.get("LIB") or (Path.home() / "lemo-opuscar")).expanduser()


def _audio_state(root: Path) -> tuple[int, list[str]]:
    """(number of good files, first few problems) using fetch_audio's own manifest logic."""
    script = root / "scripts" / "fetch_audio.py"
    if not script.is_file():
        return 0, ["scripts/fetch_audio.py is missing"]
    spec = importlib.util.spec_from_file_location("_studio_fetch_audio", script)
    if spec is None or spec.loader is None:  # pragma: no cover - defensive
        return 0, ["scripts/fetch_audio.py cannot be imported"]
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        rows = module.load_manifest(root)
    except Exception as exc:
        return 0, [f"manifest unusable: {exc}"]
    good, problems = 0, []
    for row in rows:
        target = module.asset_path(row["path"], root)
        state = module.state_of(row, target)
        if state == "present":
            good += 1
        elif row.get("required", True):
            problems.append(f"{row['path']} ({'wrong hash' if state == 'wrong' else 'missing'})")
    return good, problems


# espeak-ng keeps its data path in a 160-byte buffer and silently falls back to the path it
# was compiled with. The data sits about 70 characters below the repo root.
MAX_ROOT_CHARS = 80


def checks(root: Path | None = None) -> list[Check]:
    base = Path(root or paths.ROOT).resolve()
    out: list[Check] = []

    machine, system = platform.machine(), platform.system()
    if system == "Darwin" and machine == "arm64":
        out.append(Check("Apple Silicon", "PASS", "macOS on arm64"))
    else:
        out.append(
            Check(
                "Apple Silicon",
                "FAIL",
                f"{system} on {machine}",
                "This repo targets Apple Silicon macOS: Kokoro runs on mlx, the renderer needs Metal.",
            )
        )

    length = len(str(base))
    out.append(
        Check(
            "folder path length",
            "PASS" if length <= MAX_ROOT_CHARS else "FAIL",
            f"{length} characters (limit {MAX_ROOT_CHARS})",
            "The voice engine (espeak-ng) cannot open files on very long paths. "
            "Clone into a shorter folder, such as ~/video-pipeline, and run setup again.",
        )
    )

    brew = shutil.which("brew")
    out.append(
        Check(
            "Homebrew",
            "PASS" if brew else "FAIL",
            brew or "not found",
            "Install Homebrew from https://brew.sh, then re-run scripts/setup.sh.",
        )
    )

    venv = base / ".venv" / "bin" / "python"
    if venv.is_file():
        out.append(Check("virtualenv", "PASS", f"{venv} (python {sys.version.split()[0]})"))
    else:
        out.append(
            Check("virtualenv", "FAIL", f"{venv} not found", "Run `sh scripts/setup.sh`.")
        )

    missing = [name for name in CORE_MODULES if _module_version(name) is None]
    if missing:
        out.append(
            Check("python packages", "FAIL", "missing: " + ", ".join(missing),
                  'Run `sh scripts/setup.sh` (or `pip install -e ".[web,kokoro,dev]"`).')
        )
    else:
        out.append(Check("python packages", "PASS", "pydantic, pyyaml, httpx, numpy, soundfile, faster-whisper"))

    for extra, names in OPTIONAL_MODULES.items():
        absent = [name for name in names if _module_version(name) is None]
        out.append(
            Check(
                f"python extra: {extra}",
                "WARN" if absent else "PASS",
                ("missing: " + ", ".join(absent)) if absent else ", ".join(names),
                f'Install it with `pip install -e ".[{extra}]"`.',
            )
        )

    for name, (binary, required, fix) in TOOLS.items():
        found = shutil.which(binary)
        if not found:
            out.append(Check(name, "FAIL" if required else "WARN", "not found", fix))
            continue
        out.append(Check(name, "PASS", _version_of(binary) or found))

    if (base / "ui" / "dist" / "index.html").is_file():
        out.append(Check("ui build", "PASS", "ui/dist/index.html"))
    else:
        out.append(Check("ui build", "FAIL", "ui/dist is not built", "cd ui && npm ci && npm run build"))

    if (base / "render" / "node_modules").is_dir():
        out.append(Check("render node modules", "PASS", "render/node_modules"))
    else:
        out.append(Check("render node modules", "FAIL", "render/node_modules is missing", "cd render && npm ci"))

    lib = _lemo_path()
    head = _run(["git", "-C", str(lib), "rev-parse", "HEAD"]) if (lib / ".git").exists() else None
    if not (lib / "core" / "render" / "video.mjs").is_file():
        out.append(
            Check("lemo-opuscar", "FAIL", f"{lib} is not a checkout",
                  f"git clone {LEMO_URL} \"$HOME/lemo-opuscar\" && git -C \"$HOME/lemo-opuscar\" checkout {PINNED_COMMIT}")
        )
    elif not head or not head.startswith(PINNED_COMMIT):
        out.append(
            Check("lemo-opuscar commit", "FAIL", f"{lib} at {head or 'unknown'}",
                  f"The style kit is pinned to {PINNED_COMMIT}: create a second clone at that commit rather than moving this one.")
        )
    else:
        out.append(Check("lemo-opuscar commit", "PASS", f"{lib} at {head[:7]}"))
    if (lib / "core" / "render" / "video.mjs").is_file():
        out.append(
            Check(
                "lemo-opuscar node modules",
                "PASS" if (lib / "node_modules" / "playwright-core").is_dir() else "FAIL",
                "node_modules/playwright-core",
                "cd \"$HOME/lemo-opuscar\" && npm ci",
            )
        )
        shell_browsers = sorted((Path.home() / "Library" / "Caches" / "ms-playwright").glob("chromium_headless_shell-*"))
        if shell_browsers:
            out.append(Check("headless browser", "PASS", shell_browsers[-1].name))
        else:
            out.append(
                Check("headless browser", "FAIL", "no chromium-headless-shell in ~/Library/Caches/ms-playwright",
                      "cd \"$HOME/lemo-opuscar\" && node node_modules/playwright-core/cli.js install chromium-headless-shell")
            )

    for label, marker, hint in (
        ("Kokoro model", KOKORO_CACHE, "sh scripts/setup.sh --skip-brew --skip-audio"),
        ("Whisper model", WHISPER_CACHE, "sh scripts/setup.sh --skip-brew --skip-audio"),
    ):
        cached = _hf_cached(marker)
        out.append(
            Check(label, "PASS" if cached else "FAIL",
                  str(cached) if cached else f"{marker} is not cached",
                  f"{hint} (it loads the model once, which downloads it).")
        )

    good, problems = _audio_state(base)
    if problems:
        out.append(
            Check("audio", "FAIL", f"{len(problems)} file(s) missing or wrong, e.g. {problems[0]}",
                  "python scripts/fetch_audio.py")
        )
    else:
        out.append(Check("audio", "PASS", f"{good} files verified against assets/audio_manifest.json"))

    broken = []
    for kit in sorted((base / "harness" / "style").glob("*/kit")):
        for link in ("fonts", "engine"):
            path = kit / link
            if path.is_symlink() or path.exists():
                if not path.exists():
                    broken.append(str(path))
    fonts = sorted((base / "harness" / "style").glob("*/frame/fonts/*.ttf"))
    if broken:
        out.append(Check("fonts and kit links", "FAIL", "broken: " + ", ".join(broken[:3]),
                         "Restore the symlinks: harness/style/<style>/kit/{fonts,engine} -> ../frame/..."))
    elif not fonts:
        out.append(Check("fonts and kit links", "FAIL", "no .ttf under harness/style/*/frame/fonts",
                         "git checkout -- harness/style (the font files are part of the repo)"))
    else:
        out.append(Check("fonts and kit links", "PASS", f"{len(fonts)} font file(s), kit symlinks resolve"))

    opencode = shutil.which("opencode")
    if not opencode:
        out.append(Check("opencode", "WARN", "not found", "Install OpenCode (see README) for the model-backed stages."))
    else:
        auth = _run(["opencode", "auth", "list"], timeout=25)
        logged_in = bool(auth and ("OPENCODE_API_KEY" in auth or "stored" in auth))
        out.append(
            Check("opencode", "PASS" if logged_in else "WARN",
                  "logged in" if logged_in else "installed, no account",
                  "Run `opencode auth login` and set up the providers named in config/models.yaml.")
        )

    out.append(
        Check("claude", "PASS" if shutil.which("claude") else "WARN",
              shutil.which("claude") or "not found (only used for long films)")
    )

    for key in OPTIONAL_KEYS:
        out.append(Check(key, "PASS" if os.environ.get(key) else "WARN",
                         "set" if os.environ.get(key) else "not set",
                         f"add `export {key}=...` to ~/.zshrc (never commit it)"))

    google = GOOGLE_DIR / "client_secret.json"
    out.append(
        Check("Google sign-in file", "PASS" if google.is_file() else "WARN",
              str(google) if google.is_file() else f"{google} not found",
              "Copy your OAuth client file to ~/.config/levertheory/client_secret.json, then press Connect again.")
    )
    return out


def render(results: list[Check]) -> str:
    lines = [check.line() for check in results]
    fails = sum(1 for check in results if check.status == "FAIL")
    warns = sum(1 for check in results if check.status == "WARN")
    lines.append("")
    lines.append(f"{len(results)} checks: {fails} fail, {warns} warn")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in args
    results: list[Check] = []
    failed = False
    with tasks.task("studio doctor", kind="script", root=paths.ROOT) as job:
        with job.step("run checks") as step:
            results = checks()
            failed = any(check.status == "FAIL" for check in results)
            step.note(f"{len(results)} checks, {sum(1 for c in results if c.status == 'FAIL')} fail")
    if as_json:
        print(json.dumps([check.record() for check in results], indent=1))
    else:
        print(render(results))
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
