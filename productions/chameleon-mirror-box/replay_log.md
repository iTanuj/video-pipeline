# Replay log: video #2 (chameleon-mirror-box)

Orchestrator: Claude Opus 5.5 (user-approved override, logged in usage.jsonl). Workers: Hive only, via scripts/oc_worker.sh.
Format per entry: stage | model | result | failure | fix. Harness weaknesses are marked **HARNESS**.

## Pre-flight
- W10/W11 verified by the parent before this session (317 tests, tsc clean, regress check mode). Not re-run here per parent instruction.
- Worker runs set `OPENCODE_ENABLE_EXA=1` (env only, no config change) so the research worker can use web search; webfetch is built in.

## Stage log
### Stage 1 research | hiveai/deepseek-ai/deepseek-v4.1-flash-1017 | PASS first try (917 s)
- 79 claims (48 H / 26 M / 5 L), 35 sources, all acceptance checks pass (orchestrator re-ran them independently). Worker self-corrected 4 citations (dead S6 dropped, S17/S23 repointed, S36 added).
- Strong F section: states plainly that no one has put a chameleon in a mirror box; anole/wall-lizard mirror data scoped as "other lizards".
- Concerns for the fact-checker: C66 aggregates ten reactions as H although some rest on keeper source S30; C44/C45 are magazine quotes (M); C67 "matches each display exactly" is hobbyist (L).
- **HARNESS**: stage 1 has no claim-count ceiling; 79 claims is ~4x what a 60 s script can use. Consider "20-35 claims, prioritise audience".
- **HARNESS issue #21 (OPEN_ISSUES.md)**: 79-claim overrun. Fixed for the next run: `harness/stages/01_research.md` hard rule + acceptance now cap at 35 claims (12-35). This run keeps its 79 claims (not re-run); stage 2 prompt points the concept writer at the fact-check.
### Stage 1 gate: fact check | hiveai/zai-org/glm-5.3-flash | 41/44 confirmed (691 s)
- Checked all 41 section-C claims + C2, C8, C16. Every mirror/reflection claim confirmed (C43-C46, C51-C54 genuine and correctly scoped).
- FAIL C36 unsupported (180/90 deg eye figures not in cited JEB paper); C41 overstated ("four channels plus UV" is wrong arithmetic: UV is one of the four); C62 overstated (3 of 4 forum quotes not on the page). Housekeeping: 5 wrong source titles, C8 cites S3 instead of S2, MNHN half of C16 unreachable.
- Fix: ONE correction sent back to the researcher model (DeepSeek), prompt `.work/prompts/v2_s1_correction.md`. Orchestrator did not edit the research.
- Note: the fact-checker caught a C66 issue I flagged only partially; it did NOT flag C66's H tag (keeper source S30). Added to the correction.
- Correction run 1 (DeepSeek): died after 183 s on Hive transport error (ECONNRESET), no files written. Retried on the same model with a resume note (`v2_s1_correction_resume.md`); transport error is not a quality failure.
- **HARNESS**: oc_worker.sh has no retry for transport errors; every Hive blip costs a full manual rerun.
- Correction run 2 (DeepSeek, 476 s): PASS. All 7 items fixed (C36 now Gioanni 1993 = new S37 with 180x80 deg, vertical tagged M; C41/C42/C76 reworded; C62 cut to the verbatim quote; C16 MNHN half removed; C8 split S3/S2; C66 per-reaction sources, retagged M; 5 titles fixed). Orchestrator re-ran acceptance: OK, 79 claims, 36 sources. New S37 not re-checked by a second model (minor; must be checked before the script cites C36).
### Stage 2 concepts | hiveai/deepseek-ai/deepseek-v4.1-flash-1017 | PASS first try (210 s)
- Schema valid; ids unique; totals = sums (47 / 46 / 43); 7 beats each; signature visuals distinct; only one concept at 47 (rule "two >= 47 is suspicious" respected). Every cited claim is H/M after correction; no L claims used.
- Orchestrator review notes (for the user / script stage, not auto-fixed):
  - Recommended "the-rival-in-the-glass": its TURN rests on C53 ("no rank can be established against a mirror"), which is a GREEN ANOLE finding. The script must scope it ("in other lizards" or reword to the chameleon-only C49/C43). Concept writer did not flag the scope even though research section F did. **HARNESS**: stage 2 has no scope check for claims tagged "other lizards / different species".
  - Its button "he shuts his eyes" is staging with no behavioural source; fine as staging, but must not be narrated as a fact.
  - "two-eyes-two-frames" depends on C36, whose new source S37 has not been re-checked by a second model.
- Stopped at GATE 1 (user picks a concept).

## Gate 1 decision (user)
- Story = what colour he becomes and what he copies (see GATE1_DECISION.md). Orchestration moved to session 2b (handover from a0).
- Orchestrator check: GATE1_DECISION cites C67, which is still tagged L. Revision prompt bans C67 (and C36, S37 unchecked) and rests "copies every shade" on C18/C20/C21 (H). **HARNESS**: the gate note format has no confidence check on the claims it cites.

### Stage 2 revision | hiveai/deepseek-ai/deepseek-v4.1-flash-1017 | PASS first try (251 s)
- Prompt `.work/prompts/v2_s2_revise.md`. Concept 1 replaced by `what-colour-he-becomes` (46); concepts 2-3 byte-identical (checked against 02_concepts.v1.json); `selected` set. Schema OK, totals OK, no C67/C36, hook "What colour are mirrors?" (4 words), C53 scope warning written into feasibility_notes.
- Review notes for the script stage: arc beat 5 joins "brightens as he brightens" to C49 with a loose "since"; beat 3 paraphrases C31 ("failed the test") slightly beyond the quote. Text uses UK "colour"; script must use US spelling.

### Stage 3 prep (orchestrator glue)
- Added `scripts/check_script.py`: deterministic stage-3 acceptance (schema, 125-150 words, <=18 words/line, no digits, US spelling, banned phrases, claim exists + H/M, banned ids, emph in text, weak_claims present). Passes the pilot script. Punch-line rule is a WARN only (pilot's punches sit inside lines). **HARNESS**: stage 3 acceptance was prose only; now scripted.

### Stage 3 script | hiveai/deepseek-ai/deepseek-v4.1-flash-1017 | deterministic PASS first try (286 s), story FAIL
- check_script.py: ACCEPT_OK (23 lines, 147 words). Copy kept as 03_script.v1.json.
- Orchestrator story review: color continuity broken: red (L09) -> dark (L15-17) -> green (L19) -> "All red." (L23). L15 narrated a concession ("what a beaten male does") no source shows for a mirror. **HARNESS**: no check that the final image's state matches the last state narrated; the fact-checker does not catch story logic either.
### Stage 3 fact check | hiveai/zai-org/glm-5.3-flash | 22 OK / 1 REWORD (236 s)
- L02 stated the myth as fact (needs "you'd expect"). GLM did NOT flag the continuity break or the concession line (judged each line alone). File 03_factcheck.json (kept as 03_factcheck.v1.json).
### Stage 3 correction (the one allowed) | DeepSeek | PASS deterministic (228 s)
- Prompt v2_s3_correction.md: L02 fix + continuity option (a) cut the retreat. Result: L02 reworded; L15-L17/L19 replaced by a full-brightness standoff; stays red to the end; 146 words; ACCEPT_OK. New claim C72 (M, synthesis incl. hobbyist S31, box untested) brought in.
### Stage 3 delta fact check | GLM | 3 OK / 2 REWORD (402 s), file 03_factcheck_r2.json
- L16 "Neither gives way." asserts an untested outcome (only the copy side is sourced) -> suggested "He cannot drive his rival away."
- L19 "Here the red never fades." unbounded; color change is fully reversible (S11). GLM gave no suggested_text despite the prompt. **HARNESS**: fact-check output has no schema; suggested_text for REWORD is not enforced.
- **HARNESS**: C72 is a "synthesis" claim tagged M that bundles a hobbyist source; synthesis claims invite overclaiming lines. Research stage should tag synthesis claims separately (or cap them at L).
- Escalation blocked: DeepSeek used its one correction; the only other Hive model (GLM) is the fact-checker, so a GLM rewrite would be self-checked. Stopped at GATE 2 with the two lines open for the user.

### Stage 3 revision 3 | claude-sonnet-5-5 (user-directed override, tier 2, logged in usage.jsonl)
- User asked Sonnet to fix the two open lines and review. L16 -> "He cannot drive his rival away." (GLM's suggestion). L19 -> "He holds the red." (Sonnet's wording; NOT re-checked by GLM). 148 words, ACCEPT_OK. Previous version: 03_script.v2.json. The review findings were reported to the user at gate 2, not applied.

### Harness lesson (claude-opus-5-5, user-directed, logged)
- Root cause of every stage-3 defect: writer AND fact-checker worked line by line; cross-line properties (state, subject, repetition, climax) had no owner; untested outcomes were filled in from synthesis claims; hedges dropped in compression; fixes were not re-checked as a whole.
- Encoded generically: STORYTELLING_RULES §9 (W1-W8), stage 3 work order + new fields, `check_script.py` W1-W4 (+12 tests), `factcheck_script.schema.json` (script_pass, suggested_text required), research `Kind:` tag, README rules 7-8, mistakes B7-B12, OPEN_ISSUES 22-27.
- The current 03_script.json (rev 3) now FAILS the new checker (no ledger/subject; absolutes on L16/L18/L20/L21/L23 unlisted; L16/L23 rest on M/derived claims; L06 hedge WARN). Proposed validation: one DeepSeek rewrite under the new stage file, then GLM fact-check with the new schema, to test whether a cheap model clears it unaided.

### Stage 3 rewrite under the new harness | DeepSeek | ACCEPT_OK unaided (1004 s) -> revision 4 (rev 3 kept as 03_script.v3.json)
- No line-specific hints given. It fixed every issue of the Sonnet review on its own: noun spoken at L02 (W3), "mostly a message" (hedge kept), "same size" -> "same shape" (W5), the repeated copy idea cut to two lines (W6), L19 cites C18/C20 instead of C72, "All red." licensed on C20 (W2). Ledger hue/signal/copies; 136 words, 24 lines.
- Regression: L12 copied the pilot's flip line verbatim ("Now look back through their eyes."). **HARNESS**: stage 3 rule 5 quotes pilot lines as the examples; cheap models copy them. Should say "a flip line (pilot: ...)" with an instruction to write a topic-specific one.
### Stage 3 two-pass fact check | GLM | SCHEMA_OK, 22/22 OK, derivations recomputed (381 s)
- New script pass found a real cross-line problem no line pass could: L05 "one step weaker" vs L18 "The copy already shines that bright" (copy shown equal). GLM proposes fixing the drawing, not the words. Also records L17-L19 as staging on comparable evidence (no observed box outcome).
- Verdict: the whole-script harness works on the first cheap-model run. Remaining gaps: W7/W6 judged only by the model; pilot examples copied literally.

## GATE 2 decision (user): script approved with 3 edits (revision 5, 137 words)
- L03 "He stays green.", L12 "Now look back from inside the glass.", L18 "The copy brightens on the same frame." Applied by the orchestrator as user-chosen text (glue); L18 visual_intent redrawn one notch dimmer per GLM script_pass (W7). ACCEPT_OK. Rev 4 kept as 03_script.v4.json.

### Stage 4 brief | DeepSeek | PASS first try (724 s), 120 lines
- Orchestrator checks (sections, hex validity, all 24 lines covered, <= 120 lines): pass. Strong content: ramp tied to state.hue; REVERSE as a place not a filter (so "All red." stays true); keeper desaturated on purpose (flagged as a risk against STYLE_BIBLE §2).
- **Defect (arithmetic):** the brief states "copy n = round(channel x 0.875^n)" but its hex table drifts from its own formula: c2 `#973424` (formula `#983324`), c3 `#842E20` (`#852D1F`), c5 `#662318` (`#662218`; the Known-risks text has the right one). A model can state a rule and mistype the derived values. **HARNESS**: briefs should give the formula and let code derive the hexes; stage 6 must compute copy colours in code (not paste the table). Open issue 29.
- Risk to watch in QA: the hook title "YOU PUT A CHAMELEON INSIDE A MIRROR BOX?" at 80 px on two lines of ~20 characters is borderline against the 840 px width rule.
### Stage 5 prep (orchestrator glue)
- Added `scripts/check_storyboard.py` (schema v2, templates exist or declared in needs_new, every line once in order, `end` only on last scene, anchor/sfx words actually spoken in their line, sfx files exist in render/public/sfx, <= 3 caption zone switches, adjacent scenes differ, subject_rect present). Validated on the approved pilot storyboard (ACCEPT_OK after two checker fixes: sfx dir, and "none" is not a zone switch). **HARNESS**: stage 5 acceptance was prose only.
- **Sequencing issue:** the catalog is all deep-sea; this film needs new templates (box, mirror split, chameleon, copies, gauges). Stage 5 declares them in `needs_new[]` and stage 6 builds them; an animatic sheet before stage 6 would be placeholder cards only. Plan: run 5 -> 6 -> animatic, then gate 3 with real art (a deviation from "gate after stage 5", flagged to the user).

### Stage 5 storyboard | DeepSeek | checker ACCEPT_OK unaided (1819 s), then FAILED at `studio timeline`
- 23 scenes, 8 declared new templates (box_topdown, chameleon_flank, mirror_split, copy_fan, glass_push, reverse_view, gauge_pair, diagram_plate), hook reuses `hook_closeup` with a new `mirror_tile` hero (declared in needs_new_props), 2 missing SFX declared honestly (gliss, clack) instead of inventing files, L13+L14 merged with a reasoned `merge_note` (the turn "Him." has no scene of its own: judgment call for the user). Reuses the pilot's "Eyes of the Ocean" music and the ocean `ambience.mp3` bed (allowed fallback; may feel wrong for a chameleon).
### Voice (Tier 0) | `studio voice` | 50.52 s, 137 words, 15 blocks
- First launch died silently: my own detached `&` was killed when the parent shell exited (orchestrator error, not a harness bug; re-run with --force OK).
### `studio timeline` FAIL: S10 "Then red." measured 0.96 s (< 1.0 s)
- **HARNESS (issue 30):** storyboard planned before the voice existed. Fix generic: voice runs right after script approval, before stage 5; stage 5 reads timing.json; `check_storyboard.py` now fails scenes < 1.0 s measured (warns < 1.3 s). Stage 5 hard rule 4 rewritten.
- The one correction goes to the same worker (DeepSeek): merge L09+L10 into one scene (`v2_s5_correction.md`). v1 kept as 05_storyboard.v1.json.
### Mac crash/restart (20:21) during stage 6a + 5 correction
- Nothing lost: script, brief, storyboard v1, voice+timing intact; both workers were (re)running with fresh logs, not relaunched (verified by boot time, PIDs, log mtimes).
### Stage 5 correction | DeepSeek | PASS (1043 s)
- L09+L10 merged into S09 (two `hueSteps` on the words "orange" and "red"); ids renumbered S01..S22; needs_new scene refs and music_plan scene-edge anchors updated; checker ACCEPT_OK; v1 kept as 05_storyboard.v1.json.
### Stage 7 (partial): `studio timeline` | Tier 0 | PASS
- 07_timeline.json written: 51.08 s, 22 scenes, 51 captions, 69 sfx, max cue gap 2.92 s. (Scene templates are not yet buildable: stage 6b.)
### Stage 6a foundation | DeepSeek | PASS first try (2232 s, across the Mac restart)
- Built mirror-box palette, ramp.ts (copy colours computed in code: fixes the brief's hex drift, RAMP_OK asserts the exact values and constant hue), ChameleonRig, TurretEye, CopyFan, MirrorPlane, BoxTop, Gauge, ChameleonKit catalogue composition. Orchestrator verified: tsc OK, RAMP_OK, regress 19/19 SSIM 1.000, kit still viewed (rig reads as a chameleon at all 4 hues; copy fan same red, each smaller/dimmer).
- It edited `deep-sea.ts` (outside the "do not edit" rule) but type-only: `PaletteColors` widened from literal hexes to string so a second palette can type-check. Necessary; latent W11 bug. **HARNESS**: the W11 palette refactor was never tested with a 2nd palette.
### Harness bug fixed by orchestrator: palette dropped by `studio timeline` (issue 31)
- Render supported `timeline.palette`, builder never wrote it: the chameleon film would have rendered in deep-sea colours. Fix in studio/timeline.py + schemas + stage 5 doc + test (330 pass). Storyboard got `palette: "mirror-box"` (orchestrator glue); timeline rebuilt.
### Stage 6b templates | DeepSeek | running (`v2_s6b_templates.md`)
- Run 1 (DeepSeek, 3254 s): died on Hive ECONNRESET (3rd transport death this replay) after writing all 8 templates, the mirror_tile hero, scene.tsx and 22 stills. Its own still review was strong: 11 concrete layout defects (overlaps, gauges hiding the animal, ruler on the head, slide applied twice). tsc failing on an unused const from its last edit. Log kept as v2_s6b_templates.try1.log.
- **HARNESS fix (orchestrator):** `scripts/oc_worker.sh` now retries ONCE automatically on a transport error, same model, with an automatic resume note; first log kept as `<job>.try1.log`. Quality failures are not retried.
- Run 2: resume on DeepSeek with the defect list (`v2_s6b_resume.md`).
- 6b resume run stopped by the orchestrator at the user's request (they are logging into OpenCode with another account): worker + wrapper killed with SIGTERM, `opencode service stop` -> status "stopped", no opencode/oc_worker processes left. Usage line added (exit 143). Files the worker had already written stay on disk; to continue, rerun `scripts/oc_worker.sh v2_s6b_resume .work/prompts/v2_s6b_resume.md` with a short note of what it already fixed.

### Provider switch (user, 2026-11-23): OpenCode Go primary (deepseek-v4.1-flash, glm-5.3-flash, gpt-6-luna), Hive backup
- Docs/config/memory updated by a Sonnet subagent (user-directed); router fix by a second Sonnet subagent; diagnosis by a Haiku subagent (all logged in usage.jsonl). Stage 6b resumed on `opencode-go/deepseek-v4.1-flash`.
- Diagnosis (Haiku): all three OpenCode Go models ACCEPT IMAGES and read a neutral test image correctly (red square top-left, digit 7) -> set `vision: true` for deepseek-flash-ocgo and gpt-luna too (was false/unverified). Token usage IS available: `opencode run ... --format json` emits `step_finish` events with `part.tokens {input, output, reasoning, cache{read,write}}` (sum them per job); post-hoc `opencode session export <id>`, or sqlite `session_v2` (archived runs are hidden from `session list`). Cost is always 0 on opencode-go. A trivial prompt costs ~21k input tokens (mostly cache read): the harness/tool prompt overhead per turn. TODO after 6b finishes: oc_worker.sh `--format json` + token summing into usage.jsonl (issue 32).
### Stage 6b templates | `opencode-go/deepseek-v4.1-flash` (resume 2) | PASS (3134 s)
- Verified by the orchestrator: tsc OK; pilot regression 19/19 SSIM >= 0.995 (hook_closeup + new `mirror_tile` hero additive); 22 stills re-rendered from final code (not trusted from the worker); catalog has the 8 templates; 06_components_needed.md written; contact sheet `qa/animatic_contact_sheet.png` built by ffmpeg.
- Tokens (first real numbers, from OpenCode's session DB): this run input 491k, output 78k, reasoning 110k (58% of generated tokens are reasoning), cache read 20.5M. Earlier 6b runs: 7.3M input / 75k out / 272k reasoning (resume 1, Hive), 3.6M / 95k / 189k (run 1). **Speed lesson:** wall time is dominated by reasoning tokens + a re-sent context every turn, not by the provider. Candidate fixes: lower reasoning effort for mechanical jobs, fewer turns.
- Contact sheet review (orchestrator): the colour ramp reads (green S02-S07, yellow S08, red from S09), copies are the same hue and dimmer, REVERSE views read, keeper bubbles appear. Weak spots: S20 has an unexplained dark-red block behind the animal; S02/S14 mostly empty space; S18 ladder crosses the animals' faces; S19 animal very small in the pull-back ring.
### GATE 3 reached (animatic) -> user

## GATE 3 decision (user): fix the weak spots; new music "Texas / Southwest America / cowboy"; model changes
- Models (user, 2026-11-24): text reviewers = `opencode-go/deepseek-v4-pro` then `opencode-go/glm-5.3`; images = `opencode-go/muse-spark-1.3-contributor` (new tier-2 `image_reviewer`). Probed first: Muse Spark reads the test image, GLM 5.3 is text-only. Config + 333 tests + docs updated.
- Stage 6c weak-spot fix (S02, S14, S18, S19, S20) and stage 7 music (3 licensed Western candidates, desert wind bed, arrangement) launched in parallel on `opencode-go/deepseek-v4.1-flash` (different files: render/src vs assets/music + storyboard music_plan).
### Stage 6c weak spots | opencode-go DeepSeek | partial (1062 s; 233k in / 26k out / 80k reasoning tokens)
- Orchestrator re-rendered all 22 stills + sheet (`qa/animatic_contact_sheet_v2.png`) and ran regress (19/19 OK). Muse Spark (first `image_reviewer` use, 31 s) flagged 4 of 5 checked tiles; the orchestrator agreed on S20 only partly: S02 + S19 clearly better, S14/S18 better but cropped/empty, **S20 worse** (worker turned the unexplained dark-red block into a full-bleed maroon "wall wash"). Muse Spark misread two intentional elements (silver swatch, keeper bubble): the image reviewer needs the intent in the prompt.
- One correction sent (same model): remove the maroon wash (REVERSE is a place, not a second exposure), keep S14 tails inside the frame, enlarge S18 group. Running.
### Stage 7 music | opencode-go DeepSeek | PASS technically (1127 s)
- Three licensed candidates read from their pages: Crossing the Divide (Kevin MacLeod, CC BY 4.0, primary), Smoking Gun (MacLeod, CC BY 4.0), Spaghetti Western (Spring Spring, CC0). CC0 desert-wind bed (Some Weirdo, OGA). Stem -20.0 LUFS, max gain step 2.85 dB (< 3). Storyboard: only music_plan + bed changed.
- **Genre honesty:** the worker picked the primary for DYNAMICS (quiet strings -> horns swell) not for the cowboy feel the user asked for; it says itself Smoking Gun "sounds more standoff" and Spaghetti Western is bright/"comical". Models cannot hear: the user must audition (`assets/music/*/audition.mp3`). Offsets are measurement-based per track, so swapping tracks means re-arranging.
- Left a rejected download `assets/music/the-lonely-route/` with no catalog entry (no licence record): deleted by the orchestrator.
- **HARNESS finding:** the worker's report ended with an irrelevant "six-fines: COPPA/DMCA/CAN-SPAM N/A" audit paragraph. Source: the user's global `~/.config/opencode/AGENTS.md` ("Use the six-fines skill ... at the start of work on a new project"), auto-loaded into every opencode worker: wasted tokens/turns and noise in every report. Not changed (global config: ask the user).
- CC BY 4.0 needs the credit line in the video description (issue 20: packaging does not add music credits automatically yet).

## User decisions (2026-11-24): Smoking Gun music; six-fines scoped out; distill all lessons
- Music: re-arrangement with Smoking Gun running (`v2_s7_music_smoking_gun.md`). Global `~/.config/opencode/AGENTS.md` compliance section scoped to other projects (user-directed edit).
- Lessons distilled (orchestrator, Opus, user-directed): README hard rules 9-17 (measure before planning, second instance, derive don't transcribe, fix the cause, brief beats proxy, ids from data, catalogue or delete, probe before assigning, lean worker context); lessons sections in stages 04/06/07/08 and the component guide; OPEN_ISSUES 29 (done), 33-38; tools `scripts/contact_sheet.py` (scene-id tiles + `qa/sheet_intent.md`) and `tests/test_music_catalog.py` (335 tests pass); memory `orchestrator-process-hygiene`.
### Stage 6c correction | opencode-go DeepSeek | PASS on the original weak spots (849 s)
- Orchestrator re-render + labelled sheet + regress (19/19 OK). Muse Spark WITH `sheet_intent.md` (38 s) was far more precise than without: S02 and S20 pass (maroon wash gone); it flagged S14 (no visible brightness step), S16 (gauges "blank"), S15 (hero not distinct), S19 (hero small), S18 (plate small), and keeper bubbles (deliberate, from the brief: intent file lacks brief-level elements).
- Orchestrator checked S16 at its end frame: needles HAVE risen (his top, copy one notch under) -> intent met; the mid-scene still is taken before `riseAt`. S14's still is at 1.30 s, its `stepAt` is 1.34 s. **HARNESS (issue 39):** stills at the scene midpoint can land before the scene's beat; the stills/sheet should render at max(mid, last beat + 0.3 s), and `sheet_intent.md` should include brief-level deliberate elements (keeper bubbles). Remaining real but minor: S16 needle hard to read (thin line, no fill), S15 hero not distinct. Next judged in motion (preview).
### Issue 39 fix | tier-1 worker `opencode-go/deepseek-v4.1-flash` (user-requested) | PASS (287 s, 54k in / 9k out / 5k reasoning)
- `beatFrame.mjs` + `stills.mjs --dry-run`: S14 still 1.30 -> 1.64 s (after stepAt 1.34). `scene_intent()` adds storyboard overlays (keeper/bubble/swatch/gauge...) to `sheet_intent.md`. Tests: node `test_beat_frames.mjs` + `tests/test_contact_sheet.py`; 339 pass. Verified by the orchestrator incl. a pilot dry run. Worker skipped the stage-6 doc line: added by the orchestrator. Known limit: the beat is the anchor's START, so a slow rise (S16 gauges) can still need an end-frame check.
### Stage 7 music re-arrangement: Smoking Gun (user pick) | opencode-go DeepSeek | PASS (1148 s)
- Orchestrator rebuilt the stem independently (byte-identical to the published one): -20.0 LUFS, max gain step 2.85 dB. 7 sections; arc built from section choice + low-pass opening (700 -> 2500 -> 4000 Hz across the colour ramp, 500 Hz at the reverse shot, open for the contest, 650 Hz stalemate, open swell). Catalog updated; desert-wind bed kept. Credit line (CC BY 4.0) required in the description.
### Stage 7 preview: half-scale render started; stills re-rendered with beat-aware frames (issue 39 fix) + labelled sheet
### Preview QA | Tier 0 | FAIL on motion (real), plus expected preview-only fails
- Half-scale preview rendered in 19 s; `studio qa`: duration/fps/audio/black/freeze/loudness (-14.6)/captions (1.00, text matches) OK; resolution (preview) and true_peak (+0.1 dBTP, fixed by mastering) expected; **stillness + subject_stillness FAIL**. Full-scale render (1 min) gives the same: subject still 70-100% in 20/22 scenes. Not a scale artefact.
- **ORCHESTRATOR ERROR (issue 40):** stage 6 Acceptance includes the motion check; my 6a/6b/6c job prompts' verification blocks omitted it. Lesson: README rule 18 (prompt verification = the stage's full Acceptance), stage 6 acceptance now has exact commands, memory updated.
- Stage 8 auto-fix loop 1 launched (`v2_s8_motion.md`, DeepSeek): motion per MOTION_LANGUAGE + brief camera moves; forbidden to touch qa.py thresholds or subject rects.
### Stage 8 loop 1: motion | opencode-go DeepSeek | PASS (2680 s; 369k in / 52k out / 125k reasoning)
- Orchestrator verified: studio/qa.py, storyboard and timeline untouched (no threshold gaming); tsc OK; full render + `studio qa`: stillness worst S06 37% (<40), subject_stillness worst 41% (<50; was 70-100% in 20/22 scenes); only true_peak fails (mastering). Regress 19/19 OK. 4-frame strip of S03 viewed: coherent idle life (head lift, tail curl, breath), not jitter. New shared `kit/cast/chameleon/life.ts`. Preview re-rendered.
### Final render + master + QA | Tier 0 | PASS 13/13
- final.mp4 (full res) -> `studio master`: -14.0 LUFS, -1.3 dBTP -> `studio qa final_mastered.mp4`: gate passed, 13 checks, 0 warnings.
- Harness bug fixed: critique schema allowed only 1-digit mistake ids (B10-B12 added this replay) -> `^[A-H][0-9]{1,2}$` (issue 41).
### Stage 8 critique | `opencode-go/glm-5.3-flash` (vision_qa) | running; Stage 9 package | `studio package` (router: packager -> glm-flash-ocgo) | running
### Stage 9 package | `studio package` (router -> OpenCode Go) | PASS, credit missing
- Titles ranked: 1 "Inside the Mirror Box, Every Wall Is Him" (0.901; judge: unclear it is a chameleon), 2 "Seal a Chameleon in a Mirror Box. He Goes Red." (0.877), 3 "What If a Chameleon Gets a Mirror Box?". Description has Sources but NO music credit: CC BY 4.0 (Smoking Gun) requires it -> issue 20 fix by a tier-1 worker (`i20_package_credits.md`) + thumbnail worker (`v2_s9_thumbnail.md`, data-driven presets, pilot must stay SSIM >= 0.995).
- **ORCHESTRATOR ERROR (again):** launched the credits worker with `&` inside a background command (my own memory rule), then a `pkill -f` pattern that also matched the parent shell (its command line contains both job names) killed the task. Credits worker lost 13 s of work, relaunched properly; thumbnail worker survived orphaned, now tracked by a PID watcher. Lesson: one background task per worker, always; never `pkill -f` a pattern that a parent shell's command line also contains (kill by PID).
### Stage 8 critique | `opencode-go/glm-5.3-flash` (vision_qa) | SCHEMA_OK (191 s, 2.4k out)
- 7 rows, specific (px positions, concrete fixes), no vague verbs. Majors: S12 (B12: "Him." promises a push into the copy's eye; frame stays wide: real narration/picture miss from the L13+L14 merge), S11 (C2: glass push ends on an empty frame), S05 (B12: return arrow lands off the flank). Minors: S07 keeper missing vs intent, S13 hue pin unreadable, S21 (F3, auto-fixable: caption chunk "copies, each"), S22 (A5, auto-fixable: "All red." held ~0.5 s before black, rule 1 s).
- Orchestrator: S22 tile is black because the beat-aware still lands after the CLICK-OFF anchor (issue 42: beatFrame must ignore end/off anchors). Fixes batched after the gate-4 decision (each needs a re-render).
### Issue 20 fix (credits) | tier-1 `opencode-go/deepseek-v4.1-flash` | PASS (391 s)
- `studio package` adds a `Credits:` block from `assets/music/catalog.json` (tracks in the timeline's music_plan) + `render/public/sfx/README.md` (bed); a CC BY track without a credit line fails the build; works in `--no-llm`. Orchestrator verified: 347 tests pass; re-packaged (summary + titles preserved); description now credits Smoking Gun (CC BY 4.0) and the CC0 wind bed.
### Stage 9 thumbnail | tier-1 `opencode-go/deepseek-v4.1-flash` | PASS (722 s)
- Thumbnail made data-driven (`render/src/thumb/presets/`); pilot thumbnail re-rendered SSIM 1.000 (orchestrator-verified); tsc OK. Chameleon: "WHO BLINKS?", big signal-red rig facing the glass, 3 copies same red dimmer; readable at 168x94 (orchestrator viewed). Note for the user: "WHO BLINKS?" hints at a contest outcome (close to the dropped eyes-shut ending); a colour question would match the spine.
- POST_ME.md assembled by the orchestrator from the package outputs (glue).

## GATE 4 reached -> user

## GATE 4 FIX LOOP (after the user's gate-4 approval) | tier-1 `opencode-go/deepseek-v4.1-flash`
Scope: critique rows S12, S11, S21/S22 + minors S05, S07, S13; thumbnail text; title choice. Storyboard/timeline/script text untouched except the new additive props and their anchors.

### Fixes landed
- **S12 (eye insert)** `ReverseView` gained `eyeAt` (default 0 = never, so nothing else changes): at the `Him.` beat the frame cuts to a ~400px flat red disc centred ~(500-556, 800-950) with a smaller, dimmer disc behind it at the same angle, both drifting, plus two short blinks cut by a clip lid. Anchored to L14 "him".
- **S11 (empty end frame)** `GlassPush` gained `endOpen` (0.36 for S11): the iris closes to a 36% opening instead of shutting, so the red flank stays centre-frame at the scene end.
- **S21/S22 (issue 42 + 43)** chunker never ends a line on a determiner and charges `CHAR_TOLERANCE` (L23 -> "Copies behind copies," / "each step dimmer."); `beatFrame.mjs` ignores `off*`/`end*`/`black*`/`fade*` anchors, so S22's still is the held red frame; `timeline.py` honours `end.captionHold` and extends the last caption to the black, so "All red." holds 49.48-50.68 (1.20 s) with the 3-frame click-off inside the last 0.40 s.
- **S05** `MirrorSplit` gained `arrowTarget: "flank"`: the return arm lands 60px forward of the tail on bare flank with a two-step-dimmer patch and an abyss-outlined head.
- **S07** `CopyFan` gained `keeperAt: "lid"`: the calm bubble now pops before the bloom (it was invisible in the beat still) and the keeper face stands beside it at the lid edge.
- **S13** hue gauge pin is a fat 26px cap in the animal's own ramp colour (was the thin sun needle).
- **Thumbnail** text is now the premise question: badge "WHAT IF…" + "CHAMELEON" / "IS IN A" / "MIRROR BOX?" (sun on the payoff), 1280x720 and 1080x1920, readable at 168x94; pilot thumbnails re-rendered SSIM 1.000.
- **Title** "What Happens If You Put a Chameleon Inside a Mirror Box?" is `chosen_title` first in `title_candidates.json` + `package.json`; the packager's seven rows are `alternate` with ranks 2-8; POST_ME.md has the pick and an `### Alternates` list.

### Failures hit (all fixed)
1. **S12 subject stillness 59.48% (limit 50)** after the first insert. Cause measured, not guessed: `qa.py` estimates a global translation and subtracts it, so two discs drifting together register as ZERO motion, and flat discs give no area change either. Fix: the far disc drifts the opposite way (relative motion survives the compensation), the near disc grows 196->214, and two blinks change area fast.
2. **Blink version 1 still stalled.** The lid wipe used `easeInOut`, so its first and last frames moved below the 0.006 threshold and counted as stillness. Fix: linear blinks (`prog` with an identity ease), 4 frames each.
3. **S12 clip re-measure** (no full render): rendering only frames 735-851 at `--scale=0.5` and running `qa.subject_diffs` on the clip dropped the loop from ~40 s to ~15 s per attempt.
4. **Thumbnail collisions.** First pass at size 92/152 put the wide caption under the "WHAT IF…" badge (text cap top overlapped the pill) and the tall caption across the animal's belly. Fix: wide type 92 with the animal moved to left 236 / chestY 560, tall type 124 with baselines 1505/1625/1745; verified by eye at 168x94 and 94x168.
5. **`package.json` "titles" is a list of ROW OBJECTS, not strings.** Inserting the chosen title as a string produced a mixed list. Fix: rebuild `titles` from `title_candidates.json` (8 rows) and keep `top_3` as three strings.
6. **S05 arrow head invisible.** Fill was one shade dimmer than the body it landed on, and the tip fell inside the tail spiral's rings. Fix: aim 60px forward of the tail, outline the head in `abyss`, patch two steps dimmer.

### Verified
- `cd render && npx tsc --noEmit && node scripts/regress.mjs`: TSC clean, pilot REGRESSION OK (19/19, min SSIM 1.000). Pilot thumbnails SSIM 1.000 (both layouts).
- `pytest -q`: all pass (new: char-tolerance + determiner chunker tests, S22-shaped beatFrame test).
- `studio timeline` -> render -> `studio master` (-14.0 LUFS, -1.3 dBTP) -> `studio qa`: **13/13 PASS**, stillness worst S06 36.84%, subject_stillness worst S16 41.18% (S12 now 38.79%), caption coverage 1.000, no black/freeze, captions match the script.
- Contact sheet + 7 beat stills reviewed by eye (S05 arrow on the flank with the dim patch, S07 keeper bubble at the lid, S11 flank filling the open iris, S12 two-disc eye under "Him.", S13 red pin, S21 red fan, S22 red box held with "All red." and non-black).
- `studio package --no-llm` keeps the CC BY "Smoking Gun" credit block; issues 42 and 43 marked done in `harness/OPEN_ISSUES.md`.
