# STAGE 5S: SCENES (Short, crayon kit)
**Role** storyboarder (Tier 1). **Reads** `03_script.json`, `06_audio/timing.json` (the measured voice timing), `harness/style/<style>/kit/KIT.md` and `harness/style/<style>/kit/SCENE_SCHEMA.json`. **Writes** `scenes/scenes.json` (schema `kit/SCENE_SCHEMA.json`). Then `kit/render.sh` draws it and the `8_preview` gate waits for the user.

There is one Short format and one renderer: the style's kit. You do not write code, a timeline or a Remotion scene. You place the kit's crayon character, props and callouts on a timed grid of beats.

## Order of work
1. Read `KIT.md` top to bottom, then `kit/catalog.json` (the only source of names). Copy the names exactly: `you`, the feelings, expressions, moves, settings, variants, props, transitions, camera moves, callout targets.
2. Read the script's lines and `06_audio/timing.json`. `segment_times[<line id>] = [start, end]` is when that line is SPOKEN; `words` gives each word's `s` and `e`. Use those numbers, never an estimate from word count.
3. Give each line one beat, or two beats when a line runs longer than about 4 s (split it at a word boundary and use that word's time). Keep `line` set to the line id on every beat it covers.
4. Beats tile the audio with no gaps: beat 1 starts at 0, each `t_end` is the next `t_start`, the last `t_end` is the audio length within 0.5 s.
5. Fill in the comedy: one reaction per beat, one callout where it teaches, a setting change with a transition where the script turns.
6. Run the kit's validator until it passes, then the sync check.

## Comedy and pacing (from KIT.md, enforced by `kit/validate.py`)
- The signature opener is the first second of EVERY Short: beat 1 has `"move": "what-if-boing"`, starts at 0 s, and the cover title prints above you. Never reuse that move.
- A funny reaction at least every 6-8 s: `validate.py` FAILS past 8 s without one and WARNs past 6 s. A reaction is a `move` plus the expression that fits it.
- The reaction must match the beat's `feeling`, and `you.expression` must be listed under that feeling in `kit/catalog.json`. A `smug` feeling with `wobbly-lip` is a FAIL.
- One character. Stub the sidekick is not used in Shorts: any `sidekick` key is an ERROR.
- Comedy never covers the explanation: no big doodle face while a callout rings your head, and nothing enters the caption band (y 1380-1700). Put the face at `y` 0.3-0.58.
- Do not play two big moves (`faint-bounce`, `rubber-snap`, `jelly-land`, `head-spin`) back to back.
- Pacing: 0-1 s opener, 1-3 s premise, then 2.5-4 s beats. A 45-60 s Short lands at 12-18 beats. Change setting or variant every 15-20 s with a transition: `scribble-wipe` for a new place, `eraser-swipe` for a jump in time, `iris` to close a section.
- The catch lands around 60-75% through and switches the feeling to `worry`, `nervous`, `fear` or `shock`. The last beat returns the script's question to the viewer.

## Callouts
At most one per beat, and only on the thing the line is about: `you.head`, `you.eyes`, `you.ears`, `you.mouth`, `you.hair`, `you.neck`, `you.gills`, `you.chest`, `you.belly`, `you.arm`, `you.legs`, or `prop:<name>` for a prop in that same beat. A callout needs at least 1.5 s, so never put one on the opener or a short beat. The `label` is 1-3 words taken from the line, not a new claim: a label that says something the line does not say fails `scripts/check_callouts.py`.

## Placement
- `you` at `x` 0.5, `y` 0.32, `scale` 1 is the standard shot. First beat sits lower (`y` 0.58) under the cover title.
- Close-up: `y` 0.3, `scale` 1.3-1.5. You next to a prop: `x` 0.3-0.4, `scale` 0.9, prop at `x` 0.75-0.82.
- Captions are the line's own words, at most two lines of 30 characters. Drop filler words only if the rest is still a contiguous part of the line.

## Example (copied from KIT.md; two beats shown, the rest follow the same pattern)
```json
{
  "title": "What if you could breathe underwater?",
  "cover": { "lead": "What if you could", "words": "BREATHE UNDERWATER?", "expression": "eyes-pop" },
  "beats": [
    { "t_start": 0, "t_end": 2.6, "line": "L1", "setting": "underwater", "variant": "shallow", "feeling": "curious",
      "you": { "expression": "eyes-pop", "move": "what-if-boing", "x": 0.5, "y": 0.58, "scale": 1, "facing": "front" },
      "caption": "Picture it. You dive in." },
    { "t_start": 5.4, "t_end": 8.4, "line": "L3", "setting": "underwater", "variant": "shallow", "feeling": "awe",
      "you": { "expression": "starry-eyed", "move": "idle", "x": 0.44, "y": 0.3, "scale": 1.3, "facing": "right", "mods": ["gills"] },
      "callout": { "target": "you.gills", "label": "your gills" },
      "camera": { "move": "push-in" },
      "caption": "But then your neck grows gills." }
  ]
}
```
`kit/demo/scenes.json` is the full eight-beat version. Read it, then write your own names for THIS script; never paste its captions.

## Acceptance
- `.venv/bin/python harness/style/<style>/kit/validate.py productions/<slug>/scenes/scenes.json` exits 0 (names, tiling, opener, reactions, callouts, caption lengths). WARN lines do not fail.
- `.venv/bin/python scripts/check_scenes_sync.py <slug>` exits 0: every caption is the line it names, or a contiguous part of it; every beat's `t_start`/`t_end` is inside that line's measured span (±0.25 s); the beats cover the whole audio (±0.5 s); the first beat starts at 0.
- The schema is `kit/SCENE_SCHEMA.json`: unknown keys and unknown names are errors, so print the final JSON and read it once before saving.

## Failure modes
An invented move name ("what-if-whoosh"); beats cut to word count instead of `timing.json`, so the captions drift 2 s behind the voice; a callout on `you.head` for a line about water; the opener reused in the middle; a second setting with no transition; captions rewritten into a cleaner sentence that is no longer in the script.
