# Video pipeline v2

A local video studio for one person. It plans a short or a long film, writes the script,
speaks it, draws it with a hand-made crayon style, renders it, checks it, and writes the
titles, captions and thumbnail. Everything runs on this Mac; the only outside services are
the AI models you choose to call.

This file is the guide for setting the project up on a second Mac.

## What you get

- `studio doctor`: one line per thing that must work, with the fix for anything broken.
- `sh scripts/smoke.sh`: proves the machine can make a real video without calling any AI
  model. It writes `video.mp4`, `captions.srt` and `thumbnail.jpg`.
- `Studio.command`: the dashboard, on this Mac and on your phone over the local network.
- `studio ...` commands for the whole pipeline: research, script, voice, timeline, render,
  QA, packaging, plus a radar that looks for niches on a schedule.
- A media-free git repo: no audio, no video, no images. This file says how each is rebuilt.

## What you need

- An Apple Silicon Mac (M1 or newer) on macOS. An Intel Mac will not work: the voice model
  is MLX-only.
- Homebrew. If `brew --version` fails, install it from <https://brew.sh> first.
- About 6 GB free: the 337 audio files are ~87 MB, `render/node_modules` ~1.3 GB, and the
  cached models a few GB.
- Internet for the first setup. After that, rendering works offline.

## First setup

Clone into a short folder such as `~/video-pipeline`: the voice engine fails if the folder path is longer than 80 characters.

```sh
git clone https://github.com/your-org/video-pipeline-v2.git
cd video-pipeline-v2
sh scripts/setup.sh
```

`scripts/setup.sh` is safe to run twice: every step says what it is doing and skips what is
already done. It:

1. checks that this is Apple Silicon macOS with Homebrew;
2. installs the missing Homebrew tools: `python@3.12 node ffmpeg rubberband yt-dlp`;
3. creates `.venv` and installs the Python package with the `web`, `kokoro` and `dev` extras;
4. runs `npm ci` in `ui/` and `render/`, then builds the dashboard;
5. clones the render library `lemo-opuscar` to `~/lemo-opuscar` at commit `439b98a`, installs
   its node modules and the headless Chromium it renders with. Set `LIB=/some/other/path` to
   keep it somewhere else. An existing clone at a different commit is left alone with a warning;
6. loads the Kokoro voice model and the faster-whisper `small.en` model once, so they are cached;
7. runs `scripts/fetch_audio.py` to download and hash-check the music and sound effects;
8. runs `studio doctor`.

Flags: `--skip-brew`, `--skip-models`, `--skip-audio`. It never edits `~/.zshrc` and never
prints a key.

Then prove the machine can make a video:

```sh
sh scripts/smoke.sh              # writes into a fresh temp folder and prints its path
sh scripts/smoke.sh ~/Desktop/smoke   # or pick the folder
```

It speaks the eight caption lines of `harness/style/wi-crayon/kit/demo/scenes.json`, renders
the 26-second vertical Short with that audio, writes the SRT from the same beat times, copies
the renderer's `cover.jpg` to `thumbnail.jpg`, and ffprobes the result (1080x1920, audio
present, duration within a second). No AI model and no network is used.

If anything fails, the run records why:

```sh
python -m studio.tasks why latest-failed
```

## Running the app

Double-click `Studio.command`, or run `sh Studio.command`. It starts the dashboard on
<http://127.0.0.1:8787> and opens it in your browser.

To use the phone, answer `y` to `Allow your phone to connect?`. The dashboard then binds to
every interface and prints the address to open on the phone; the same Wi-Fi is required. Set
`STUDIO_PASSCODE=<a passcode>` first if you want one (recommended on a shared network). This
Mac must stay awake while the phone is connected.

Health check at any time:

```sh
.venv/bin/python -m studio.cli doctor        # add --json for scripts
```

Every check is PASS, WARN or FAIL with the fix on the next line. Optional things (OpenCode,
Claude, API keys, the Google login) are WARN; only FAIL makes it exit 1.

## What to move by hand

| Thing | Where it goes | How |
|---|---|---|
| API keys | `~/.zshrc` | Add `export YOUTUBE_API_KEY=...`, `export GOOGLE_AI_STUDIO_API_KEY=...`, `export ELEVENLABS_API_KEY=...`, `export HIVEAI_API_KEY=...`. `Studio.command` reads the first two from that file; the rest come from your shell. Never put a key in the repo. |
| Google sign-in | `~/.config/levertheory/` | Copy `client_secret.json` (and `yt_token.json` if you have one) there, then press **Connect** in the dashboard again. |
| OpenCode | this Mac | Install OpenCode, sign in to your OpenCode Go account, and add the Hive provider as a custom OpenAI-compatible provider (`https://api-sf1.deploy.com/api/v1`, key in `HIVEAI_API_KEY`). The model names and roles live in `config/models.yaml`; that file holds no keys. |
| Claude | this Mac | Only used for long films: one Opus "film builder" run per video (see `MODEL_USAGE_POLICY.md` §2). Everything else runs on cheap models. |

`config/models.yaml` is the single place that names a model. Change it there, nowhere else.

## Where the output lands

| You want | Look in |
|---|---|
| The finished video | `productions/<slug>/renders/final.mp4` (plus `final_mastered.mp4`) |
| Captions | `productions/<slug>/10_package/captions.srt` |
| Title, description, tags, pinned comment | `productions/<slug>/10_package/` |
| Thumbnails | `productions/<slug>/10_package/thumbnails/` |
| Voice track | `productions/<slug>/06_audio/voice_final.wav` |
| Every intermediate step | `productions/<slug>/01_...` to `10_package/`, one file per stage |
| Job history and failures | `.work/tasks/` (`python -m studio.tasks list`) |

`sh scripts/smoke.sh` is the exception: it writes wherever you point it, or a temp folder.

## What is not in git, and how to get it back

| Not in git | Why | Recreate with |
|---|---|---|
| Music and sound effects (`assets/`) | 337 licensed audio files, ~87 MB | `python scripts/fetch_audio.py` (hash-checked download; `--from <folder>` copies an existing copy; `--check` only reports) |
| Renders, stills, contact sheets | Large, and rebuilt in minutes | Re-run the stage, or `sh scripts/smoke.sh` for a quick check |
| `ui/dist/`, `node_modules/` | Build output | `sh scripts/setup.sh` |
| Model weights | A few GB, managed by Hugging Face | `sh scripts/setup.sh --skip-brew --skip-audio` |
| `.env`, `client_secret*.json`, `yt_token.json` | Secrets | Move them by hand (see the table above) |
| `research/channel-audit/api`, `analytics`, `public`, `inbox`, `work` | Private channel numbers | `studio channel-stats` / `studio channel-analytics` after the Google sign-in |
| `.cache/niche-scan`, `.work/` | Local cache and job state | Regenerated by `studio scout`, `studio radar` and any run |

`assets/audio_hashes.json` **is** in git: it is the build input that
`assets/audio_manifest.json` extends with a source URL, licence and credit for every file.
`scripts/fetch_audio.py` refuses to keep a file whose sha256 does not match, and refuses any
manifest path that leaves `assets/`.

## If a check fails

1. Run `studio doctor` and read the fix line under the FAIL.
2. If `lemo-opuscar` is at the wrong commit, make a second clone rather than moving the
   existing one: `LIB=~/lemo-opuscar-439b98a sh scripts/setup.sh`.
3. If the smoke test fails, run `python -m studio.tasks why latest-failed` for the real
   reason instead of the last line of console output.
