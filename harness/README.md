# HARNESS: how a cheap model makes a "What If" Short

Pilot: `productions/flashlight-ocean/` (Claude Sonnet, user-approved override). This harness turns it into stage prompts, schemas and checks so Tier-1 models (DeepSeek V4.1 Flash, GLM 5.3 Flash) can make video #2 without Claude. Providers (2026-11-23): OpenCode Go primary (`opencode-go/deepseek-v4.1-flash` default worker, `opencode-go/glm-5.3-flash` fallback / independent checker, `opencode-go/gpt-6-luna` allowed, no role yet), Hive backup (when OpenCode Go is down, over quota or rate-limited); no other providers without asking. See `config/models.yaml`. Read first, in order: `knowledge/STYLE_BIBLE.md`, `STORYTELLING_RULES.md`, `SOUND_DESIGN.md`, `MOTION_LANGUAGE.md`, `COMMON_VISUAL_MISTAKES.md`, `render/TEMPLATE_CATALOG.md`.

## Stage order, roles, gates (roles from `config/models.yaml`)
| # | Stage | Prompt | Role (tier) | Reads | Writes | Gate |
|---|---|---|---|---|---|---|
| 0 | Scout | `stages/00_scout.md` | scout (1) | `productions/_scout/<date>/00_digest.md` (from `studio scout`), template registry, `render/TEMPLATE_CATALOG.md` | `00_premises.json`, `shortlist.md` | USER picks one premise (gate 0) |
| 1 | Research | `stages/01_research.md` | researcher (1) | topic | `01_research.md`, `sources.json` | fact_checker (1, DIFFERENT model) signs claims |
| 2 | Concepts | `stages/02_concepts.md` | orchestrator (1) | research | `02_concepts.json` | USER picks one |
| 3 | Script | `stages/03_script.md` | scriptwriter (1) | research, selected concept | `03_script.json` (+`.md`) | fact_checker (1) + USER approves |
| 4 | Brief | `stages/04_brief.md` | storyboarder (1) | script, style docs | `04_brief.md` | none (checked by stage 5 linter) |
| 5 | Storyboard | `stages/05_storyboard.md` | storyboarder (1) | script, brief, catalog, **measured `06_audio/timing.json`** (run `studio voice <slug>` after script approval, before this stage) | `05_storyboard.json` | USER approves still sheet (animatic) |
| 6 | Components needed | `stages/06_components.md` | remotion_engineer (1) | storyboard, catalog | `06_components_needed.md` (+ code) | `tsc --noEmit` + stills |
| 7 | Voice + timeline | `stages/07_timeline.md` | orchestrator (1) + Tier-0 scripts | script, storyboard | `06_audio/`, `07_timeline.json`, music stem | schema + `studio qa` |
| 8 | Render + QA + critique | `stages/08_critique.md` | vision_qa (1) + Tier 0 | `renders/*.mp4`, `qa/contact_sheet.png` | `qa/qa_report.json`, `qa/critique.json` | max 2 auto-fix loops, then USER |
| 9 | Package | `stages/09_package.md` | packager (1) | script, sources | `10_package/` | USER |

**Long-form** (`target_seconds` >= 180) replaces stages 5-7 with ONE film-builder run: `studio film-brief <slug> --style <approved-style-slug>` writes `film/brief/` (narration, word/line/chapter times, packaging, music, style record, `BRIEF.md`) and the builder delivers `film/out/film.mp4`, then `studio qa` / `master` / `package` as usual — see `stages/05L_film.md`.
The user's approval of a gate is recorded with `studio gate approve <slug> <gate>`; an edit afterwards shows up as a warning (`studio gate check <slug>`).
Optional: reviewer (Tier 2, text only: DeepSeek V4 Pro then GLM 5.3 on OpenCode Go; reads the QA report and critique text) and image_reviewer (Tier 2, Muse Spark 1.3 contributor; looks at stills and contact sheets) when the vision model and QA disagree; creative_director (Tier 3, Claude) only with `--escalate "<reason>"`, at most one consolidated review per video.

## Tier-0 tools (never spend model tokens on these)
`studio gate approve <slug> <gate> [--file PATH] [--by NAME] [--note TEXT]` (record the user's approval against the SHA-256 of the approved bytes) · `studio gate check <slug>` (exit 1 when an approved file changed or is gone; unapproved gates are info) · `studio gate list <slug>` (approval history) · `studio scout [--run | --report-only]` (rank the newest niche-scan, attach breakout evidence, write the gate-0 digest `productions/_scout/<date>/00_digest.md`) · `studio qa <slug> --video <mp4>` (final gate: duration, resolution, fps, audio, black, freeze, loudness, true peak, caption coverage, whole-frame stillness ≤ 40%, subject stillness ≤ 50%, cue gaps, caption text == script) · `studio master <slug>` (-14 LUFS, ≤ -1 dBTP) · `studio music <slug>` (stem from `music_plan`) · `studio package <slug>` · `studio report <slug>` · Remotion `render/scripts/stills.mjs <timeline> <storyboard> <outDir> [Sxx...]` (one still per scene) · `npx remotion render Short <out.mp4> --props=<07_timeline.json> [--scale=0.5]` · `npx tsc --noEmit`.

**Evals.** `scripts/run_stage_evals.py <stage0|stage2|stage3|all>` runs a stage prompt (`harness/stages/*.md`) against a frozen scenario on a tier-1 model and grades it with a DIFFERENT one (`--gen-role` / `--grader-role` override the roles; default grader is `fact_checker`). The assertions are in `harness/evals/rubric.md`; the scenarios and their hash-frozen fixtures are in `harness/evals/scenarios/`. Run it BEFORE and AFTER editing a stage prompt and compare `harness/evals/results/<UTC date>-<stage>.json`: `[D]` assertions decide the exit code, `[J]` assertions count only with a verbatim quote from the output. Never edit a fixture to make an eval pass; a changed stage prompt with the same fixtures is the comparison.

## Files that pass between stages (all under `productions/<slug>/`)
`01_research.md` + `sources.json` -> `02_concepts.json` -> `03_script.json` -> `04_brief.md` -> `05_storyboard.json` (+ `animatic_timeline.json`, `stills/`) -> `06_audio/{voice.wav,timing_p2.json}` -> `07_timeline.json` -> `renders/` -> `qa/` -> `10_package/`. Schemas: `harness/schemas/*.schema.json`. Validate each file with `python -m jsonschema -i <file> <schema>` before the next stage starts. Stage output that fails its schema is returned to the same model ONCE with the error text; a second failure goes to the Tier-2 reviewer.

## Hard rules for every stage
1. Never invent numbers, species, depths, quotes. Unknown -> `UNVERIFIED` and cut or reword.
2. Channel tone: premise taken as given; no disclaimers; no educational on-screen labels.
3. No AI image/video generation; visuals are code-drawn (Remotion SVG).
4. A model never approves its own creative output: the next stage (or Tier-2) checks it.
5. Log every Claude call in `usage.jsonl` with a reason; default is zero.
6. Edit only the files your stage owns; communicate through the files above.
7. Notes from the user or an orchestrator (gate decisions, handoffs) are not sources: every claim id they cite goes through the same H/M filter before a worker uses it (video #2's gate note cited an L claim).
9. **Measure before you plan.** Run every Tier-0 measurement as soon as its inputs exist (voice right after the script is approved) and hand later stages the numbers. Video #2's storyboard was planned before the voice existed and a 0.96 s scene failed the build.
10. **A generalisation is done only when a SECOND instance runs end to end.** The W11 palette refactor shipped a type no second palette could satisfy, and `studio timeline` silently dropped the palette field; both surfaced only when topic #2 tried to use them.
11. **Derive, don't transcribe.** When a rule produces values (colour steps, offsets, durations), hand over the rule and let code compute the values. The brief stated "x0.875 per copy" and then mistyped three of its own hexes.
12. **Fix the cause, not the look.** A visual fix names what drew the defect and removes it. Worker self-review is lenient: it once "fixed" an unexplained dark-red block by making it a full-bleed maroon wash and calling it deliberate. Every visual fix is checked by the `image_reviewer` (a different model), which always gets `qa/sheet_intent.md` from `scripts/contact_sheet.py`, or it flags deliberate elements as unexplained.
13. **The brief beats a proxy.** When the user's criterion is perceptual and no model can perceive it (no model here can listen to audio), shortlist by the source's own description/tags and let the user choose by audition. Never rank by a measurable proxy (loudness dynamics) above the stated brief ("cowboy"): video #2's music worker did, and the user picked a different track.
14. **Refer by id, generated from data.** Scenes, lines and tiles are named by their ids, produced by code from the storyboard/script (`scripts/contact_sheet.py` labels tiles "S07 copy_fan"); never by tile position or memory (an orchestrator prompt once swapped two scenes' templates reading a 0-based tile grid).
15. **Every downloaded asset is catalogued with its licence, or deleted** (`tests/test_music_catalog.py`).
16. **Probe before you assign.** Resolve model ids from `opencode models | grep <name>`; probe access and capabilities (vision: a neutral test image) before a model gets a role. Video #2: GLM 5.3 and DeepSeek V4 Pro turned out text-only, Muse Spark reads images.
17. **Keep worker context lean.** Workers inherit `~/.config/opencode/AGENTS.md`; anything global there is paid on every turn of every worker (a "six-fines" legal audit leaked into worker reports until it was scoped out). A trivial worker turn already costs ~20k input tokens.
18. **A job prompt carries EVERY acceptance check of its stage.** The orchestrator writes each worker's verification block by copying the stage file's Acceptance section, then adds topic checks; never a hand-picked subset. Video #2's stage-6 prompts kept tsc/regress/stills but dropped the stage's motion check, and a nearly static film (20 of 22 scenes over the stillness limit) reached the preview.
8. Line-by-line correctness is not script correctness: stage 3 has a whole-script pass (state ledger, spoken subject, absolutes, repetition, narration vs visual), see STORYTELLING §9.
19. No premise enters stage 1 without a passing scout check (`scripts/check_scout.py --blind --shortlist`).

## Replaying on a new topic: checklist
1. Create `productions/<slug>/usage.jsonl`; run stages 1-3; stop at the concept and script gates.
2. Choose palette + mascot outfit + cast (refactors #1, #9, #10 in COMPONENT_DESIGN_GUIDE; until done, copy the pilot kit and rename).
3. Storyboard only with template names and `creature_view` presets that exist; request new presets via stage 6.
4. The pilot's `tools/build_timeline.py` hard-codes the pilot's scenes: for a new topic generate a `tools/build_timeline.py` from the storyboard (stage 7 prompt) instead of editing line-by-line.
5. Voice with Kokoro paragraph mode; build timeline from measured times; render preview at `--scale=0.5`; QA; fix; final; master; QA; package.
