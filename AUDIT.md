# Audit — prior video projects and model environment

Date: 2026-11-23. Scope: `~/Projects/video-pipeline` (the main prior attempt), the other `~/Projects` video folders, and the OpenCode / model setup on this machine.

## 1. Existing architecture (`~/Projects/video-pipeline`)

A Python 3.12 pipeline. It goes from a topic to a 16:9 explainer with 50–60 beats.

| Stage | File | Engine |
|---|---|---|
| Topic pick | `stages/00_topic_select.py` | niche-scan report |
| Script and storyboard | `stages/01_script_planner.py` | LLM (Hive DeepSeek), validated by `schemas/storyboard.py` |
| Voice | `stages/02_audio_engine.py` | Kokoro `af_heart`, plus faster-whisper word timestamps |
| Assets | `stages/03_asset_resolver.py` | Procedural meshes, sometimes a Poly Haven model |
| Visuals | `stages/04_render_blender.py`, `04a_scene_author.py`, `04b_render_threejs.py`, `05_render_manim.py` | Blender, LLM-written Three.js, Manim |
| Assemble | `stages/06_assemble_ffmpeg.py` | FFmpeg, ASS captions, ducked music |
| Metadata | `stages/07_metadata.py` | LLM |
| QA | `stages/qa.py` | FFmpeg black, freeze and loudness checks, caption coverage, contact sheet |

The code was written by OpenCode workers running Hive DeepSeek (`scripts/oc_worker.sh`). Its longest render is about 41 s (`output/what-happens-to-your-body-at-4000-metres/`). A full-length video was never rendered.

Other folders contain nothing reusable for this style:
- `talking-objects`: HTML pages only.
- `tango-clipper`: a clipping web app.
- `App Videos`: an OpenShot project.

## 2. What works and gets reused

| Reused piece | Source |
|---|---|
| The design rule "the LLM emits validated JSON only" | Whole pipeline |
| Per-beat TTS, word timestamps and timing merge (`merge_word_timestamps`, `assign_beat_timings`) | `stages/02_audio_engine.py` |
| Word-level caption chunking (`chunk_words`, `build_ass`) | `stages/captions.py` |
| Technical QA (`detect_black`, `detect_freezes`, `measure_loudness`, `probe_streams`, `contact_sheet`) | `stages/qa.py` |
| ffprobe checkpoint and resume checks (`probe`, `clip_ok`) | `stages/checkpoint.py` |
| `.env` loading (`config.load_env`) | `config.py` |
| Topic research | `tools/niche-scan` |
| CC0 sound effects | `assets/sfx` |

## 3. Why the output looked generic (from rendered frames)

1. **There is no creative layer.** The pipeline goes straight from topic to 50 beats. It has no concept choice, no hook design, no brief, and no human approval point.
2. **No subject matter is shown.** Every frame is a dark `#0B0E14` background with Inter text, cyan and amber accents, and boxes joined by arrows. It looks like a dashboard, not a story.
3. **Visuals don't match the narration.** "Inside The Turbine" shows a glowing atom, and "human lungs" shows a wireframe globe. The procedural meshes are abstract by design.
4. **No characters.** Both reference channels rely on a recurring, expressive character. This pipeline has none, so it has no emotion and no visual gags.
5. **The LLM authors visuals freely.** `04a_scene_author.py` has the LLM write Three.js scenes with no vocabulary of art-directed parts. The result is generic particle spheres.
6. **No fact-checking.** One frame claims "1969 — First commercial turbine", which is almost certainly invented.
7. **Layout bugs.** On the contact sheet, beat badges overlap the titles.
8. **Three renderers with no shared style system.** Blender takes about 2.1 s per frame.

**Root cause:** quality failed at the creative layer (story, character, art direction, an asset vocabulary), not at rendering. More renderer code will not fix it.

## 4. Bottlenecks and technical debt

- **Blender rendering:** about 5 minutes per 5-second 3D beat.
- **Three separate visual engines:** each has its own styling and none shares components.
- **Beat count and word budget hard-coded for long-form** (50–60 beats, 1450–1650 words). This doesn't fit Shorts.
- **Storyboard re-run behaviour:** any change re-runs the LLM for the whole storyboard. There are no stable scene-level creative IDs.

## 5. Model environment (verified 2026-11-23, OpenCode v2.3.0)

`opencode debug config` loads both `~/.config/opencode/opencode.json` and `opencode.jsonc`; `.jsonc` wins.

| Item | Value | Notes |
|---|---|---|
| Effective default (top level) | `deploy-ai/zai-org/glm-5.3-flash` | |
| Effective `build` agent | `opencode/deepseek-v4.1-flash#high` | |
| Effective `plan` agent | `opencode/deepseek-v4-pro#xhigh` | Tier 2 by default |
| `explore`, `general`, `title`, `compaction` agents | no explicit model; they inherit | The policy requires an explicit model for every subagent. This project's `opencode.jsonc` sets them. |
| `opencode.json` | still names `opencode/claude-sonnet-5-5` for everything | Overridden today. It becomes a silent premium default if `.jsonc` is ever removed or fails to parse. **Recommendation:** delete or align it (your call; global config). |
| `opencode.jsonc` | contains plaintext API keys and an MCP bearer token | **Recommendation:** use `{env:VAR}` references (your call). |

| Provider | Result |
|---|---|
| Hive (`https://api-sf1.deploy.com/api/v1`, `HIVEAI_API_KEY`) | Direct API works. Models: `deepseek-ai/deepseek-v4.1-flash-1017`, `zai-org/glm-5.3-flash`. Test completion: OK. |
| **Free-Pi** (`npx free-pi-cli@latest`) | An interactive, ad-supported coding agent. It has no API and no non-interactive prompt mode. It **cannot be called by the automated pipeline**, only used by hand as a coding agent. |
| Particle-1 | Reachable via `openrouter/particle-ai/particle-1:free` (OpenCode). |
| Free vision-capable models | `opencode/nemotron-3.5-super-vl-free`; GLM 5.3 Flash (declares image input). |
| Tier-2 candidates | `opencode/deepseek-v4-pro`, `opencode-go/qwen3.8-max`, `opencode-go/kimi-k3`. |

## 6. Opportunities for automation

- **Pass data between stages as files.** Every stage reads and writes files, so no copy-paste between AI chats is needed.
- **Render with Remotion only.** Visuals come from typed JSON props, render deterministically, and can be cached per scene.
- **Split QA by tier.** Measurable QA is Tier 0 (FFmpeg, OCR, safe-zone and stillness checks). Only the subjective critique uses a model: a cheap vision model with a fixed checklist.
