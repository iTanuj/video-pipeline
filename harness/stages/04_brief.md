# STAGE 4: CREATIVE BRIEF
**Role** storyboarder (Tier 1). **Reads** approved `03_script.json`, `knowledge/*`. **Writes** `04_brief.md` (≤ 120 lines).

## Prompt
Write the brief a coder can build from. Sections in this order (use tables): Direction (one line), Mood, Palette (exact hex per ROLE from STYLE_BIBLE §2, only roles), Typography (Lilita One; sizes), Mascot design (shape list, how emotion is shown, moods used), How each subject is drawn (1 shade step; distinct silhouettes), POV vs REVERSE rule table, Vision table (who sees how: colour matrix), Windows used (shape/size/position per scene), Camera, Transition grammar, Sound/music (sections with times), Text rules, Dependencies (none unless justified), Known risks.

## Hard rules
- Borrow GRAMMAR from `~/lemo-opuscar/styles/*/STYLE.md` (flat-space-explainer, midcentury-toon, stick-explainer); never copy art or names.
- Every window must differ from its neighbours (STYLE_BIBLE §7).
- Palette: ≤ 3 hues per frame besides ground; one accent; a warm light on a cold ground.
- The mascot appears or reacts at least every 8 s.
- On-screen text: only numbers/counters or ≥ 64 px words that add information; no Latin names, no citations.

## Acceptance
Contains every section above; every hex is 6-digit; every scene in the script has a window/vision decision; sound section lists ≥ 10 cue types; ≤ 120 lines.

## Worked example
Pilot brief tables: "POV vs REVERSE", "Vision differences" (blue-adapted: colour matrix keeps G/B; shrimp: glow-map no picture; loosejaw: blue/red split), "Layout rules" (full canvas, only caption band reserved).

## Failure modes
All windows centred circles; unreadable silhouette descriptions; Latin-name labels; no sound plan.

## Lessons (video #2)
- Give RULES, not tables of derived values: "copy n = channel x 0.875^n" and let stage 6 compute the hexes in code (`kit/cast/<topic>/ramp.ts`). The brief's hand-typed table drifted from its own formula on 3 of 5 values.
- The sound section names a GENRE/feel from the user, not just a dynamics shape; the music stage shortlists by that feel.
