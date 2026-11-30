# STAGE 6: COMPONENTS NEEDED (build only what the storyboard needs)
**Role** remotion_engineer (Tier 1). **Reads** `05_storyboard.json` `needs_new[]`, `render/TEMPLATE_CATALOG.md`, `knowledge/COMPONENT_DESIGN_GUIDE.md`, `STYLE_BIBLE.md`. **Writes** code in `render/src/kit/*` and `render/src/templates/*`, updates `render/TEMPLATE_CATALOG.md`, writes `06_components_needed.md` (what was built, props).

## Prompt
For each entry in `needs_new` build the smallest component that satisfies the storyboard, copying the structure of the closest existing component. Follow COMPONENT_DESIGN_GUIDE §1 and §4. Register templates in `templates/index.ts`.

## Hard rules
- Do not edit existing components except to add an optional prop with a default that preserves current output.
- Deterministic; no `Math.random`; no CSS transitions; no new npm dependency without a one-line justification in the catalog (pin an exact version ≥ 2 weeks old).
- Flat style: no gradients/blur/drop shadows; one shade step via `Shaded`.
- Beat timing arrives by props (seconds), never hard-coded.
- Respect `tokens.safe` for any text.

## Acceptance
`npx tsc --noEmit` passes; MOTION: render the full timeline (`npx remotion render Short <prod>/renders/full_check.mp4 --props=<prod>/07_timeline.json`, ~1 min) and `studio qa <slug> --video <that file>` passes `stillness` and `subject_stillness` (every scene, not only new ones); `node render/scripts/stills.mjs <animatic_timeline> <storyboard> <out> <scenes>` renders each new scene with no error; each new still is flat/1-shade (vision-QA checks STYLE_BIBLE §1); catalog updated; a preview render of the new scene has ≤ 40% whole-frame still pairs (`studio qa` on a short timeline); per-scene motion test: `.venv/bin/python scripts/scene_stillness.py <07_timeline.json> <outDir> [Sxx ...]` PASSes every changed scene (it renders each scene's own frame range and measures the gate's own whole-frame and subject stillness numbers, so it agrees with `studio qa` without a full render).

## Worked example
`ReactionBubble`: props `{x,y,size=250,mood,at,dur=1,tail}`; pops with `easePop` in 7 frames, out in 5; used 3x; added to `CreatureView` as the `reaction` prop.

## Failure modes
Hard-coded seconds inside a component; a component using the old sparkle-star; clip-ids with colons (`cleanId`); `<g>` inside `<clipPath>`; silhouette of the wrong subject (holder vs prop).

## Lessons (video #2): the fix loop
- Fix the cause: for each defect, say which component/prop draws it and change that; never restyle the defect into a "deliberate" element (a dark-red block became a maroon wall wash and still read as a bug).
- After a fix round the orchestrator (not the worker) re-renders ALL stills, runs `scripts/contact_sheet.py` and sends the sheet + `qa/sheet_intent.md` to the `image_reviewer` (Muse Spark). One correction to the same model, then escalate.
- A new generalised component is not done until a second topic instance renders (e.g. a second palette type-checks and reaches the render through `studio timeline`).
- Do not edit `scripts/oc_worker.sh` or any running script while a worker runs through it.
- Stills land AFTER the scene's last anchored beat (`render/scripts/beatFrame.mjs`: `max(mid, beat + 0.3 s)`), or the reviewer sees the moment before the beat and reports a false contradiction (S14's step, S16's gauges; OPEN_ISSUES #39).
- Animatic stills land AFTER each scene's last anchored beat (`render/scripts/beatFrame.mjs`: max(mid, last beat + 0.3 s)); a beat with a long animation (a gauge rising over 1 s) may still need a manual end-frame check.

## Lessons (long-form pilot): many templates, cheap workers
- Build on drawings the user already approved (camera framings + moving substances). Free-hand anatomy drawn by a worker failed twice; the same scenes rebuilt on the approved cut-away read.
- Parallel workers need strict file ownership in the prompt: one base job first (registry, shared shapes, stubs), then jobs that edit only their own files. No parallel job runs `regress.mjs` (it deletes a shared folder) or rewrites the shared timeline.
- The orchestrator opens every still of every batch: workers pass type check and motion check with empty plates, facts drawn wrong (ice at 4 degrees) and objects nobody can name.
- A reviewer that judges against storyboard text reports redesigns as missing: sync `composition` text after a redesign, before the final review and before the gate hash.
- Run the real stillness measure (`scripts/scene_stillness.py`) in the first build prompt, not after: a first-versus-last-frame check passed 48 scenes of which 45 failed the final gate.
- A motion number invites decoration (overlay bands, streaks, enlarged particles). Prompts must ban those by name and say that an honestly failing scene is a good result; the orchestrator looks at the frames of every motion fix.


## Efficiency rules (2026-11-26, from the shark pilot's 12 h of re-staging)
- At most 3 scenes per worker job. Every job over 60 min had 4 or more scenes; the time goes into model turns (one job ran the motion check 49 times), not into rendering.
- Each job ends with `scripts/scene_strip.py <clipDir> <strip.png> <ids>` (6 frames per scene from the `scene_stillness.py` clips). The orchestrator runs `scripts/look_check.sh <job> <strip.png> [intent.txt]` (GLM, about 0.2 M tokens) before accepting the job: a FAIL goes back to the same worker in the same round instead of surfacing a round later.
- `scripts/oc_worker.sh` stops a run whose log has been silent for 20 min (`OC_IDLE_SECONDS`) and retries it once with a resume note; a hung Hive run once held a round for 3.5 h.
- Rendering at half size for tuning was measured and rejected: 12% faster and it moved one scene's subject score by 13 points.
