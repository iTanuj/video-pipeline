# Review: kaomei/stickman-video-director (MIT, 7.7k stars, pushed 2026-11-24)

Convention: a backticked path is ours and exists; `their:` is inside the reviewed repo; `new:` is proposed and does not exist yet.

## 1. Verdict in four lines

- **True:** the bundled audio library is real — 890 assets, 774 distinct decoded sounds, every SHA-256 and licence evidence path present (`.work/svd_evidence/raw/c5_catalog.txt`, `.work/svd_evidence/raw/c5_verify_probe.txt`).
- **Marketing:** "One message -> finished video" is false on their own terms — the README requires script approval plus a 20 s preview with audio, and mode B still spends image-model and TTS credits.
- **Real risk:** low, and not in the direction the scanner claimed — two `exec(compile())` sites verify a pinned SHA-256 of the exact bytes first, and the single network adapter needs `--allow-network` (`.work/svd_evidence/raw/c8_scan.txt`).
- **Take:** their sound-design rule, hash-bound approvals and rubric-graded instruction tests. Leave the AI-image pipeline and the 16-style shelf behind.

## 2. Claims

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| C1 | 15/16 battle-tested styles | PARTLY: README says 16, CHANGELOG says 15; A1-A5, B1, B2 have no style-specific tests, B3 3 / B4 12 / B5 12 / B6 17 / B7 4 / B8 9 | `.work/svd_evidence/raw/c1_styles.txt` |
| C2 | One message -> finished video | MARKETING: their README requires script approval and a 20 s preview with audio; mode A needs paid or manual model generation | README, quoted by the orchestrator |
| C3 | B needs zero video-model credits | TRUE WITH CAVEAT: still needs an image model (gpt-image-2 via Codex) and TTS, per their FAQ | orchestrator |
| C4 | Works with Claude Code, Codex and more | PARTLY: every B demo was made with Codex; README says others "may vary"; untested by us | orchestrator |
| C5 | 774 sfx/transitions, 31 music, 85 stingers, licences + SHA-256 | VERIFIED: 825 CC0 / 59 CC-BY-4.0 / 6 CC-BY-3.0; all files present, all hashes match, `verify --probe` passes ("listening: not_performed"); 10/10 live and 485 archived pages consistent | `.work/svd_evidence/raw/c5_catalog.txt`, `.work/svd_evidence/raw/c5_verify_probe.txt`, `.work/svd_evidence/raw/c5_live_licences.txt` |
| C6 | Tests / quality gates | MIXED: node 598/603, python 267 pass / 7 fail / 43 errors (ffmpeg 9 dropped `-vsync`); Pillow, numpy, OpenCV undeclared. We have no `-vsync`/`-async` use | `.work/svd_evidence/raw/c6_node_tests.txt`, `.work/svd_evidence/raw/c6_audio_tests.txt`, `.work/svd_evidence/raw/c6_py_tests.txt` |
| C7 | Inspiration-channel sizes | VERIFIED: every checkable channel matches (Zenn 201k, PsychToons 238k, Beanie 113k, Ifverse 64k, Bradikinin 64k); "3 weeks" unverifiable; RicksClips3000 fetch failed | `.work/svd_evidence/raw/c7_channels.txt` |
| C8 | Safe to install (issue #166: 262 findings) | LOW REAL RISK: no hidden Unicode, no encoded payloads, no eval of fetched code; 2 pinned-hash `exec(compile())` sites, 1 opt-in network adapter, heavy ffmpeg use, ~1 GB dir, undeclared deps; count not reproduced | `.work/svd_evidence/raw/c8_scan.txt` |
| C9 | Draft renders ~3.5x faster | UNVERIFIED: their own benchmark, no fixture | orchestrator |

## 3. Side-by-side

### 3.1 Sound design

**Their rule.** Three layers, not three always-on tracks: "Build three **functional layers**, with dialogue/VO kept separately in front" — ambience ("plan an appropriate bed for every scene"), foley ("naming close/medium/distant perspective, material, weight and occlusion"), punctuation ("Establish hierarchy rather than making every sound a climax") (`.work/svd_evidence/refs/autopilot-sound-system.md`). On mixing: "**Hierarchy over blanket ducking:** assign each event foreground/support/background priority" and "**Source before sweetener:** identify what moved, contacted or changed state" (same file). Recommendation is keyed to style and beat ("Run `recommend --style B1…B9 --beat NAME`") and export carries credits and hashes (`.work/svd_evidence/refs/b-audio-library.md`).

**Ours today.** A cue is only `{src, at}` plus `volume` and `repeat{count,every}` in `harness/schemas/storyboard.schema.json` (`sfx_cue`). There is one whole-film `bed {src, volume, open}` and a `music_plan` with `duck`, `sections` and `accents`. `studio/timeline.py` resolves each cue to `sfx/<name>.wav` and defaults the bed to `sfx/ambience.mp3` at 0.08. `studio/music.py` has one global duck (`build_gain_envelope`) and a -20 LUFS stem. `config/qa.yaml` gives one audio proxy: `cues.gap_seconds: 5.0`, a warning. `assets/music/catalog.json` carries `licence`, `source_url`, `credit_line` but no `sha256`; `tests/test_music_catalog.py` checks only existence. `render/public/sfx/` holds 34 files, nearly all synthesized and documented in `render/public/sfx/README.md`, with no catalog or hash. `knowledge/COMMON_VISUAL_MISTAKES.md` §G has six symptom-level rows (G1 inaudible bed, G2 instant switch, G3 sparse cues, G4 loudness, G5 uneven pauses, G6 unresolved ending). `knowledge/` has no sound document.

**Gap.** We can say a cue exists and when it fires, but never what it is for, its relative level, or its licence.

**Change.** Extend `sfx_cue` with optional `role` (`ambience|foley|punctuation`), `purpose`, `perspective` (`close|mid|distant|occluded`), `priority` (`foreground|support|background`), `licence`. Add scene-level `bed` or `silence:{reason}`. New checks in `scripts/check_storyboard.py`: `sfx_role`, `scene_bed`, `cue_hierarchy` (no scene where every cue is `foreground`). New `new:knowledge/SOUND_DESIGN.md` holding the three-layer rule, the foley-causality test and the AUDIO CUT exception. Import their CC0 subset into `new:assets/sfx/` with `new:assets/sfx/catalog.json` (id, file, licence, source_url, sha256, credit_line, role, perspective) and `new:tests/test_sfx_catalog.py` mirroring `tests/test_music_catalog.py` plus a hash assertion.

### 3.2 Approvals bound to file hashes

**Their rule.** "Bind the actual selected-style reference and approved script by absolute `file` and `sha256`", and "A failed/missing component, missing/unknown review, stale output or source fingerprint, uncovered interval blocks this gate" (`.work/svd_evidence/refs/b-delivery-completeness.md`). On revision: "replacing a live source invalidates its fingerprint"; handoff keeps "accepted script/audio/assets by fingerprint" (`.work/svd_evidence/refs/autopilot-production-qa.md`, "Preservation and handoff").

**Ours today.** `productions/chameleon-mirror-box/GATE1_DECISION.md` is prose: it redirects the angle, names claim ids, hashes nothing. `harness/README.md` gates say "USER approves" — a decision, not a fingerprint. On disk, `productions/chameleon-mirror-box/` holds `03_script.v1.json` through `03_script.v4.json`, and nothing records which bytes were approved.

**Gap.** A gate note cannot be checked against its file, so an edited script inherits an approval it never had.

**Change.** `new:productions/<slug>/gates.json`, one object per gate: `{gate, file, sha256, decided_by, at}` (gates `0_scout`, `2_concept`, `3_script`, `5_storyboard`, `8_preview`). Warn, do not block, when an approved file's hash no longer matches, in `studio timeline`, `studio qa`, `scripts/check_script.py` and `scripts/check_storyboard.py`. One helper in `studio/paths.py`; hard failure only after both productions replay clean.

### 3.3 Behaviour tests for instructions

**Their rule.** A fixed rubric of numbered assertions with quoted evidence: "Score each assertion PASS or FAIL and quote the response passage that supports the score" (`.work/svd_evidence/refs/evaluation-rubric.md`), plus scenario files that fix the source text and settings (`.work/svd_evidence/refs/scenario_example.md`).

**Ours today.** `tests/` is code only (`test_check_scout.py`, `test_qa_checks.py`, `test_timeline_build.py` …): it tests the checkers, never whether a model follows the stage prompts in `harness/stages/`. Those prompts encode real rules (titles ≤ 60 chars, no digits, totals equal the sum, no absolute without an H claim) that no test exercises, so a prompt edit can degrade quietly. `MODEL_USAGE_POLICY.md` §10 (Days 4-7) asks exactly this: "Test whether cheap models can follow the visual style guide."

**Gap.** Nothing measures instruction-following, so a prompt edit is validated only by producing a video.

**Change.** `new:harness/evals/rubric.md` with numbered assertions per stage (SC0-1..SC0-6, SC2-1..SC2-5, SC3-1..SC3-6) and `new:harness/evals/scenarios/` with three frozen inputs: stage 0 (`harness/stages/00_scout.md`) — 10 unique subjects, no digits in titles, every template classed R in `render/TEMPLATE_CATALOG.md`, each `one_still` drawable; stage 2 (`harness/stages/02_concepts.md`) — totals equal the sum, no shared `signature_visual`; stage 3 (`harness/stages/03_script.md`) — state ledger present, every line carries `claim_ids`, no absolute without an H claim, hook ≤ 4 words. Runner `new:scripts/run_stage_evals.py` calls `studio/llm.py` on a tier-1 role, then a different tier-1 model (`glm-flash-ocgo` vs `deepseek-flash-ocgo` in `config/models.yaml`) grades it and must quote the passage, writing `new:harness/evals/results/<date>.json`.

### 3.4 Whole-film delivery gate

**Their rule.** Five numbered checks: "1. **Meaning and continuity:**", "2. **Picture and repetition:**", "3. **Timing:** inspect the encoded main-picture region **excluding the subtitle band** for inactivity longer than 2.5 seconds", "4. **Captions and audio:**", "5. **Preservation and handoff:**" (`.work/svd_evidence/refs/autopilot-production-qa.md`).

**Ours today.** `studio/qa.py` `final_gate` runs 13 checks: duration, resolution, fps, audio_present, blackdetect, freezedetect, loudness_integrated, true_peak, caption_coverage, stillness, subject_stillness, cue_gaps (warning), caption_text_matches_script. `scripts/contact_sheet.py` builds the scene-id labelled sheet plus `sheet_intent.md`. On timing we exceed them: freeze and subject-stillness limits are 2.5 s and the caption band is excluded (`subject_centre_fraction: 0.60`).

**What they check that we do not:**

1. **Picture-to-narration meaning.** Captions equal the script, but nothing proves the picture shows what the line says; only the vision critique in `harness/stages/08_critique.md` looks, and that is a model, not the gate.
2. **Distant repetition.** `scripts/check_storyboard.py` compares adjacent scenes only; a composition repeated 8 scenes later with new text passes.
3. **Cue presence in the encoded mix.** `cue_gaps` reads the timeline, not the audio: a cue that failed to render still counts as present.
4. **Music coverage with declared silence.** `music_plan.sections` are validated for overlap, but nothing requires the film to be scored end to end or enumerates intentional gaps.
5. **Semantic caption boundaries and line fit.** We check coverage ≥ 0.90 and word equality; never cue breaks against meaning, nor whether the line fits its band.
6. **Fingerprints of approved inputs** (3.2).

**Gap.** Their gate asks whether the film means something; ours asks whether the file obeys its own plan.

**Change.** Add three deterministic checks to `studio/qa.py` (`cue_present_in_mix` via loudness probes in each cue window, `music_coverage` from `music_plan` sections plus declared silence, `caption_fit` from the caption band box against measured text extents) and `far_repetition` in `scripts/check_storyboard.py` (same template + `subject_rect` within any 6-scene window). Leave meaning to the reviewer and record that limit in `new:knowledge/SOUND_DESIGN.md` and the stage-8 prompt rather than faking it.

## 4. Where v2 is ahead (keep)

- **No AI imagery:** hard rule 3 in `harness/README.md` — "No AI image/video generation; visuals are code-drawn (Remotion SVG)".
- **Multi-model routing + cost log:** `config/models.yaml` with `productions/chameleon-mirror-box/usage.jsonl`.
- **Research + independent fact-check:** `harness/stages/03_script.md` requires a different model to verify, line pass plus script pass.
- **Numeric QA gate:** `studio/qa.py` `final_gate` measures the encoded file; thresholds live in `config/qa.yaml`.
- **Scout gate:** `scripts/check_scout.py` with `--blind --shortlist`; a blind reviewer must name subject and change.
- **Scene-id contact sheets:** `scripts/contact_sheet.py` labels tiles by scene id and ships `sheet_intent.md`.

## 5. Not adopting, and why

- **Their visual method (gpt-image-2 / AI video):** forbidden by our hard rule; the whole B style shelf depends on it.
- **15-16 parallel styles:** we run one house identity (`knowledge/STYLE_BIBLE.md`).
- **16:9 dual format:** we are 1080x1920 vertical by contract (`config/qa.yaml`); a second ratio doubles framing work in every template.
- **Browser-driven generation:** their Codex demos drive a model in a chat session; our stages pass files, so a stage replays and diffs.
- **Star and credit nudges:** the skill asks agents to suggest a credit line and one star invitation after approval (`their:references/thumbnail-publishing-kit.md`); not a behaviour we want in a worker prompt.

## 6. Recommended order

1. **(a) Import the CC0 sfx subset — M.** `new:assets/sfx/` + `new:assets/sfx/catalog.json` + `new:tests/test_sfx_catalog.py`; one row per file with licence, source, sha256, credit line, role. The user auditions; no model ranks sounds.
2. **(b) Sound document + storyboard sound check — S.** `new:knowledge/SOUND_DESIGN.md`, then `sfx_role`, `scene_bed`, `cue_hierarchy` in `scripts/check_storyboard.py` plus the three new `studio/qa.py` checks.
3. **(c) Hash-bound gates — S.** `new:productions/<slug>/gates.json`, one helper, warnings in `studio timeline`, `studio qa`, `scripts/check_script.py`, `scripts/check_storyboard.py`.
4. **(e) Stage-prompt scenario tests — L.** Rubric, three scenarios, runner, a baseline on two tier-1 models; before the next prompt rewrite, not before the next video.
