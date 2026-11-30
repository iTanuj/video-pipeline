# HANDOFF: resume video-pipeline-v2 in a new session

Written 2026-11-23. Read this first, then AGENTS.md (which points to VIDEO_PRODUCTION_PLAN.md and MODEL_USAGE_POLICY.md; both are mandatory). Approved plan: `/Users/tanuj/.claude/plans/man-i-m-writing-this-indexed-kahn-of-c6938160-8317-41a8-8a91-d9eb7969e7f4.md`. Memory index: `~/.claude/projects/-Users-tanuj-Projects-video-pipeline-v2/memory/MEMORY.md`.

## Current state 2026-11-29 (newest): channel lane, Shorts, Channel + Tasks tabs

- **Lane (user decision):** science "What if you..." Shorts first; long-form only expands a Short that beats the channel median. Config `lane:` in `config/channel.yaml`; checks `scripts/check_lane.py`, `scripts/check_packaging.py`. Evidence: `research/channel-audit/FINDINGS.md`.
- **Style:** `wi-crayon` approved (newest APPROVALS row wins). Kit in `harness/style/wi-crayon/kit/` (KIT.md; Stub sidekick disabled; `tests/label_stability.mjs`). `wi-softtoy` and `wi-midcentury` exist, unapproved.
- **Shorts format** in `config/pipeline.yaml` (script, voice, scenes.json, kit render, no Opus, no music). Never run end to end with real models yet: that is the next real test.
- **YouTube:** `tools/channel-stats/yt_api.py` (key `YOUTUBE_API_KEY`, 3 quota units, 15 min cooldown), Channel tab. `yt_analytics.py` (OAuth, read-only) is connected and working since 2026-11-29 on the user's own Google project (client file in `~/.config/levertheory/`, never read it aloud). Impressions/CTR are not available from the API; data lags about 2 days. Findings: `research/channel-audit/FINDINGS.md`. **Awaiting the user's yes/no:** rule "first surprising consequence by second 4" (would change the `script_short` instruction that line 1 restates the cover question).
- **Tasks:** `studio/tasks.py` + `.work/tasks/`; on any failure run `.venv/bin/python -m studio.tasks why latest-failed`. `scripts/oc_worker.sh` records every worker. Record Claude subagents with `studio task start --kind agent` / `end`.
- **Tests:** 1129 passing; UI build + tsc clean.

## Current state 2026-11-28 (newest): Studio web app
Plan: `~/.claude/plans/i-have-been-developing-robust-stearns-of-50a08eab-d2b5-4fa5-9875-83c286b9b55b.md`. Built by OpenCode Go DeepSeek workers (specs `.work/prompts/app_*.md`), verified by Claude; 813+ tests.
- **Run it:** double-click `Studio.command` (y = phone access with a passcode), or `.venv/bin/python -m studio.web [--lan]` -> http://127.0.0.1:8787. Screens: Videos (make a new video, needs-you), video page (Progress/Script/Check/Package/Learn/Approvals/Usage), Niche Radar, Styles, Costs.
- **Conductor** (`studio/conductor/`, `config/pipeline.yaml`): `studio make "<topic>" --style lt-money`, `studio conductor status|run|approve|note <slug>`. Ladder: attempt -> correction (same model) -> tier-2 reviewer -> needs_you; OpenCode Go -> Hive fallback; never Claude. Opus film run only with `--confirm-opus`; budget 1 film + 1 correction per video enforced from usage.jsonl. Productions made before the app show as `legacy` (read-only in the UI).
- **New checks:** `scripts/check_voice.py` (listener read by a different model; in the script stage's accept; rent FAILs, lottery PASSes twice), `--panel` review, `studio/pronounce.py` (voice.pronunciations; lottery lacks Powerball/Svitko/Robinson entries), `scripts/check_callouts.py` (film builder now writes film/out/callouts.json), caption-masked motion in `studio/qa.py`.
- **Voice:** `--provider gemini` (studio/voice/gemini.py, key GOOGLE_AI_STUDIO_API_KEY). Real API never called yet: needs the user's OK (1-3 requests); default model id `gemini-3.8-flash-tts` unverified.
- **Niche Radar:** `studio radar [--run|--report-only]`, `tools/niche-radar/` (seeds.yaml editable, relevance gate + OFF_TOPIC list, weekly launchd plist NOT installed). First full scan 2026-11-28.
- **Open for the user:** lt-engineering STYLE.md changed after its approval (labels, 2026-11-26) -> film-brief refuses it until re-approved; Gemini probe OK; Phase 8 = make one real video from the UI with no terminal; Phase 9 (Shorts cutdown) not started.

## Current state 2026-11-27
Channel pivot: **Lever Theory** (@LeverTheory; the user renames What-If Club in Studio). Identity in harness/style/ (APPROVALS.md, BRAND.md, lt-scams/lt-money/lt-engineering). Hybrid engine: cheap models research/fact-check/package; Opus builds films (standing escalation, MODEL_USAGE_POLICY §2). First film DONE: productions/lottery-harder-on-purpose (film/out/film.mp4, 10_package/POST_ME.md, thumbnails b recommended). Rent pilot shelved (robotic script). Plan: research/multi-niche-plan.md. Open: OPEN_ISSUES 56-59.

## Current state 2026-11-26

Shark long-form pilot: approved and packaged (10_package/POST_ME.md); burned-in captions replaced by 18 slide-in keyword callouts (captionStyle none, CC via captions.srt); user accepted the re-rendered final 2026-11-26 despite a motion-check FAIL on 5 scenes (OPEN_ISSUES 56). Waiting for the user to upload. See the status line in research/landscape-pilot-plan.md. Workers on OpenCode Go (Hive is the backup; pin ended 2026-11-26); keep token use low.

## Current state 2026-11-25 (newer than everything below)
Long-form pilot `shark-in-river-water` (4:18, landscape). Plan and live status: `research/landscape-pilot-plan.md`. Steps 1-4 built; waiting for the user's still-sheet approval (`productions/shark-in-river-water/still_sheets/`). Rough preview with narration, no music: `productions/shark-in-river-water/renders/rough_preview_v3.mp4`. Timeline used: `.work/shark_step4/timeline.json`. The sections below describe the earlier Shorts work.

## Goal
A studio that turns a topic into a 50-90 s vertical YouTube Short ("What If" channel) that feels art-directed, with cheap models doing the routine work and Claude only on explicit, logged escalation.

## User rules (hard)
- **No AI image/video generation.** Visuals are code-drawn (Remotion + SVG).
- **Channel tone:** premise taken as given. No disclaimers, no "this is hypothetical", no educational on-screen labels (Latin names, citations). Facts inside the premise must still be real and sourced.
- **Providers (changed 2026-11-23):** OpenCode Go primary: `opencode-go/deepseek-v4.1-flash` (default worker), `opencode-go/glm-5.3-flash` (fallback / independent checker), `opencode-go/gpt-6-luna` (allowed, no role yet; assign after a trial). Hive is the backup, kept configured (`hiveai/deepseek-ai/deepseek-v4.1-flash-1017`, `hiveai/zai-org/glm-5.3-flash`), for when OpenCode Go is down, over quota or rate-limited (Hive has gone down 3 times). No other providers without asking. The user may pin a model per job; that is not a policy change.
- **Voice stays pluggable:** Kokoro (default), ElevenLabs (code ready, no key), own recording.
- Free-Pi (`npx free-pi-cli@latest`) is interactive only, no API: not usable by the pipeline.
- Claude calls are manual overrides, logged in `productions/<slug>/usage.jsonl` with a reason. The user's current ask for video #2: cheap models only, no Claude.
- Never touch global OpenCode config without asking (`~/.config/opencode/opencode.json` still names Claude Sonnet as default; `opencode.jsonc` overrides it; plaintext keys in there).
- Ponytail skills (DietrichGebert/ponytail, skills only) are installed for Claude Code and OpenCode. Open question to the user: add "apply ponytail" to `.work/prompts/_common.md`?

## What is built (all verified)
- `studio/` Python 3.12 CLI (`.venv/bin/studio`): `models`, `report`, `qa`, `master`, `music`, `package`. Router with tier rules (`studio/llm.py`, `config/models.yaml`), voice providers (kokoro paragraph mode, elevenlabs, own), caption chunker, QA gate (13 checks), music arranger, packaging. **303 tests pass.**
- `render/` Remotion 4.0.540 project (1080x1920@30): kit components, templates, Captions, Gallery placeholder.
- `harness/` stage prompts 01-09, 5 JSON schemas, `README.md`, `OPEN_ISSUES.md` (20 issues). `knowledge/` style bible, motion language, storytelling rules, 50-item mistakes checklist, component guide. `render/TEMPLATE_CATALOG.md`.
- `scripts/oc_worker.sh <job> <prompt-file> [model]` runs a cheap-model worker (still defaults to the old Hive DeepSeek id until updated, see 2026-11-23 provider update below; prompts in `.work/prompts/`, logs in `.work/logs/`, usage in `.work/usage.jsonl`). Worker rules in `.work/prompts/_common.md`.

## Pilot (DONE, user approved: "It's good")
`productions/flashlight-ocean/`: "What If You Shine a Flashlight at the Bottom of the Ocean?" Concept: diver POV + reverse shots through animals' eyes. Final: `renders/final_mastered.mp4` (51.2 s, 1080x1920, -14.0 LUFS, QA 13/13). Package in `10_package/` (srt, titles, description, hashtags, pinned comment); preferred title: "You Turned On Your Light. The Deep Looked Back." Opus scored it 5 -> 6.5 -> about 8 after the last tweaks (not re-scored). Reviews in `review_opus/` and `review_opus/v2/`. Music: CC0 "Eyes of the Ocean" (Tsorthan Grove), see `assets/music/catalog.json`.

## In flight when this was written (check first!)
Both run on Hive GLM; check `pgrep -fl "opencode run"`, `.work/usage.jsonl`, `.work/logs/w10_resume.log`, `.work/logs/w11_kit_generalise.log`.
- **W10** (restarted after DeepSeek outage; first attempt wrote nothing in 1 h 53 min): generic `studio voice` + `studio timeline` commands, declarative storyboard v2 (anchors, sfx, music_plan with scene-edge refs), regenerate the pilot's `07_timeline.json` from data and match it within 0.01 s. Spec: `.work/prompts/w10_generic_timeline.md`. Replaces the hard-coded `productions/flashlight-ocean/tools/build_timeline.py` (harness blocker B1).
- **W11**: generalise the kit: Diver->Mascot, CreatureView->ThroughTheirEyes (cast presets in `kit/cast/deep-sea/`), LensCloseup->HookCloseup, per-topic palettes, real Gallery, plus `render/scripts/regress.mjs` (pilot scenes must stay SSIM >= 0.995). Spec: `.work/prompts/w11_kit_generalise.md`. (harness blocker B2)
- When each finishes: re-run `pytest tests -q` and `npx tsc --noEmit` yourself, inspect files; don't trust the worker report. If one died with no files, rerun on GLM with a "Resume note" appended (see `.work/prompts/w10_resume.md`).

## Next steps
1. Verify W10/W11 (above). Other P1/P2 refactors are listed in `knowledge/COMPONENT_DESIGN_GUIDE.md`.
2. **Video #2 topic (given 2026-11-23): "What Happens If You Put a Chameleon Inside a Mirror Box?"** Wait for W10/W11 to land first (they change studio/ and render/). Run cheap-model only.
2b. The flashlight post sheet is done: `productions/flashlight-ocean/10_package/POST_ME.md` plus `thumbnails/`. The thumbnail template lives in `render/src/thumb/` (separate Remotion entry: `npx remotion still src/thumb/index.ts ThumbTall|ThumbWide <out.png>`); reuse it for every video by changing the props in `ThumbRoot.tsx`.
3. **Phase 3 replay:** run harness stages 1-9 with cheap models only (OpenCode Go DeepSeek/GLM; Hive as backup), no Claude. Gates where the user approves: concept, script, still sheet, preview. Expect schema failures first. Add a time limit to workers (kill after ~20 min without a file write; retry on GLM).
4. Score video #2 against the pilot with Opus **once** (user-triggered override). Every gap becomes a harness fix, not a Claude call.
5. Then Phase 4 (`studio make "<topic>"` end to end) and Phase 5 (3 more Shorts + metrics vs baseline).

## Known weak spots (see harness/OPEN_ISSUES.md)
Caption chunker still breaks "Its dinner never / sees it coming." and crosses clause boundaries; package title ranking inconsistent between runs; S02/S17 only marginally pass subject stillness; Kokoro's flat delivery caps the comic beats; music arrangement never auditioned by an agent (the user listened and approved); `studio master` at the default target needed -14.5 once to meet true peak (W8 added a limiter chain, since fixed).

## Environment facts
macOS, M4 Pro 24 GB. ffmpeg-full at `/opt/homebrew/opt/ffmpeg-full/bin`. Python 3.12 venv at `.venv`. Node 24. Lemo-Opuscar style library cloned at `~/lemo-opuscar` (style seeds in `knowledge/REFERENCE_LIBRARY.md`). Old baseline project `~/Projects/video-pipeline` is read-only (do not modify). API keys are env vars (`HIVEAI_API_KEY`, `FALAI_API_KEY` unused); never print them.

## Update 2026-11-23 (late): chameleon replay state
- Orchestrator brief: `.work/prompts/replay_video2_opus.md`. Stages 1 and 2 are done on Hive (research 79 claims, fact-check by GLM: 41/44 confirmed, 3 fixed; concepts written). Log: `productions/chameleon-mirror-box/replay_log.md`.
- **Gate 1 decided by the user:** see `productions/chameleon-mirror-box/GATE1_DECISION.md` (story = what colour he becomes and what he copies). Next: revised concept via a Hive worker, then the script (gate 2).
- The previous session's Opus orchestrator subagent is stopped; continue in the new session.
- Remote Control (`claude remote-control --name video-pipeline-v2`) was started on the Mac from the old session as a background process.

## Update 2026-11-23 (provider policy change)
- The user replaced "Hive only" with: OpenCode Go primary (`deepseek-v4.1-flash` default, `glm-5.3-flash` fallback/checker, `gpt-6-luna` no role yet), Hive backup, no other providers without asking. Docs/config updated: `MODEL_USAGE_POLICY.md`, `config/models.yaml` (new keys `deepseek-flash-ocgo`, `glm-flash-ocgo`, `gpt-luna` on provider `opencode-go`, `kind: opencode`; the existing keys `deepseek-flash`/`glm-flash` still point at Hive and are the BACKUP, listed after the ocgo keys in roles).
- TODO after the running worker finishes: update the default model constant in `scripts/oc_worker.sh` (still the Hive DeepSeek id; not edited because a worker was running through it). Historical `.work/prompts/` and replay logs still say Hive on purpose.
- DONE 2026-11-23: router now uses OpenCode Go first. Tier-1 roles list `deepseek-flash-ocgo`/`glm-flash-ocgo` first and the Hive keys (`deepseek-flash`, `glm-flash`, kept as openai-kind BACKUP) last; `particle-1`, `nemotron-vl`, `deepseek-pro`, `qwen-max` removed; `reviewer` is now a tier-1 cheap-model role; `claude-sonnet` kept as the tier-3 slot. `tests/test_llm.py` pins order and the provider rule. Caveat: opencode-kind calls go through `opencode run`, report no token usage and ignore `json_mode`/`max_tokens`/`temperature` (callers must ask for JSON in the prompt).
- 2026-11-24: added `opencode-go/deepseek-v4-pro` as the Tier-2 `reviewer` (user OK). Probe: no image input, so the reviewer is text-only. Router, tests (332) and docs updated.
- 2026-11-24: reviewer (text) = deepseek-v4-pro then glm-5.3 (both text-only); NEW `image_reviewer` (tier 2) = muse-spark-1.3-contributor (vision verified). Tests 333.

## Update 2026-11-24: gate 0 (topic scouting) built
- `studio scout [--run | --report-only]` (tier 0; `studio/scout.py`, `tools/niche-scan/`, cache `.cache/niche-scan/`, reports `research/`) writes `productions/_scout/<date>/00_digest.md`. Stage `harness/stages/00_scout.md` (role `scout`, tier 1) writes `00_premises.json`; `scripts/check_scout.py <dir> [--blind] [--shortlist]` checks it (schema, templates, class-T templates count as NEW, cast kit, title rules), runs a lexical blind picture test on the tier-2 `reviewer`, and writes `shortlist.md`. Gate 0 = user picks one premise; rule 19 in `harness/README.md`.
- First run: `productions/_scout/2026-11-24/` (v1 rejected: reused topic-specific templates and claimed zero new; gate fixed, OPEN_ISSUES). Blind test is lexical and varies between runs (slinky flipped on rerun): read the answers in `shortlist.md`.
- Blender sprite idea: assessed in the plan, recommendation "not now" (wrong bottleneck; see plan file).
