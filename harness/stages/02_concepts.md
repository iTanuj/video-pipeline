# STAGE 2: CONCEPTS
**Role** orchestrator (Tier 1). **Reads** `01_research.md`, `knowledge/STORYTELLING_RULES.md`. **Writes** `02_concepts.json` (schema `harness/schemas/concepts.schema.json`). Then STOP: the user picks one.

## Prompt
Write exactly 3 genuinely different concepts for the Short. All three must follow the shot/reverse-shot pattern or state why not. Differ in FRAMING DEVICE (e.g. review cards, borrowed eyes, descent) not in topic. Score honestly 1-10 on curiosity, originality, story_potential, visual_potential, emotional_engagement, feasibility (with a one-line `why` each); total = sum. Recommend one in 3-4 sentences.

## Required fields per concept
`id, title (YouTube-ready), hook_line (spoken, ≤ 4 words), premise (2-3 sentences), story_arc (5-7 one-line beats), ending_payoff, character (role of the code-drawn mascot), signature_visual, visual_world (palette direction + which style grammar), feasibility_notes (what must be built; flag hard parts), scores{...}, total`.

## Hard rules
- No concept may need AI imagery or stock footage. Feasibility ≤ 6 if it needs a new 3D/physics engine.
- Every creature/animal/object must have a research claim.
- Do not inflate: if two concepts score ≥ 47/60 something is wrong. The pilot scored 45/47/44.
- Add the user's pick as `selected:{id,description}` only AFTER the user answers.
- AFTER the user answers, record the approval: `studio gate approve <slug> 2_concept`.

## Acceptance
Schema valid; ids unique; totals equal the sum; `recommended` exists; arcs have 5-7 beats; no concept shares its `signature_visual` with another.

## Worked example
Pilot: "reviews-from-the-abyss" (45), "borrowed-eyes" (47, recommended), "lights-on-floor-by-floor" (44). The user then redirected to "diver POV + borrowed-eyes reverse shots" and the final fused it with the review-card punchline.

## Failure modes
Video #2: material left in `visual_world`/`feasibility_notes` that is not in the arc (a "losing colour") was picked up by the scriptwriter and broke the ending: everything the film needs is in `story_arc`, nothing else. Three variants of the same structure; scores all 8-9; premise apologises ("imagine you could survive") which violates the channel rule; unsourced creature behaviours.
