# STAGE 5: STORYBOARD
**Role** storyboarder (Tier 1). **Reads** `03_script.json`, `04_brief.md`, `render/TEMPLATE_CATALOG.md`, and `06_audio/timing.json` (MEASURED line times: the orchestrator runs `studio voice <slug>` once the script is approved, BEFORE this stage; it needs no model). **Writes** `05_storyboard.json` (schema `schemas/storyboard.schema.json`, use **format v2** — `"version": 2`). Tier-0 then renders `animatic_timeline.json` stills + contact sheet; USER approves the sheet.

## Prompt (v2 format)
Break the script into scenes S01..Sn (usually 17-21). Top level: `{title, version: 2, palette: "<topic palette in render/src/kit/palettes>", audio_src: "<slug>/voice.wav", music_src: "music/stem.wav", scenes[], music_plan?, bed?}`. Without `palette` the film renders in the pilot's deep-sea colours.

Each scene: `{id, line_ids[], template, props{}, anchors{}, sfx[], caption, qa:{subject_rect:[x,y,w,h]}}`.
- `line_ids`: the script lines the scene covers (first line starts the scene; scene 1 may start at 0).
- `template` MUST be a name in `render/TEMPLATE_CATALOG.md`; `props` MUST use only props listed there. If you need something that does not exist, add it to a top-level `needs_new[]`; never invent a template silently.
- `props` = static prop values, plus **list skeletons** for prop lists the anchors must fill (e.g. `"aimKeys": [[0, 38], [0, 32], [0, 30], [0, -14]]`).
- `anchors` maps dotted prop paths to **beats**: an anchor resolves to scene-local seconds and is written into `props` at that path.
- `sfx`: `[{src: "<name without sfx/ or .wav>", at: <seconds scene-local | anchor>, volume, repeat?: {count, every}}]`.
- `caption`: zone `"low" | "high" | "none"` or a number (y offset).
- Only the LAST scene carries `end: {anchor, hold}` — where the video stops (the click-off beat), plus `hold` seconds of black.

## Sound (plan, not decoration)
Read `knowledge/SOUND_DESIGN.md`. A cue may carry `role` (`ambience|foley|punctuation`), `purpose`, `perspective` (`close|mid|distant|occluded`), `priority` (`foreground|support|background`) and `sfx_id` (an id from `assets/sfx/catalog.json`; the user auditions, no model ranks sounds). A scene may carry `bed {src, volume, open}` or `silence {reason}` — never both. Every cue names a cause: what moved, where the listener stands, why this beat needs it; the bed changes when the place or the state changes, and a repeated sound keeps its identity and only changes distance/occlusion. `sfx_id` is metadata: `src` still picks the file under `render/public/sfx/`.

## Anchor grammar (every beat, no hand-computed numbers)
- Word beat: `{"line": "L08", "word": "bolts", "offset": 0.0, "edge": "s"}` (`edge` `"s"|"e"` = word start/end; `clamp_min`/`clamp_max` optional). Resolves to the word's time **relative to the scene start**. The word must actually appear in that line's measured timing — a miss fails the build with the nearest spoken words listed.
- Derived: `{"from": "headlineAt", "offset": 1.6}` — references an earlier anchor in the SAME scene, in document order.
- Scene edge: `{"scene": "S05", "edge": "start"|"end", "offset": -0.2, "frac": 0.52}` — another scene's boundary (scene-local result inside scenes; absolute inside `music_plan`). `frac` = fraction of that scene's duration instead of an offset.
- Own-scene edge shorthand inside scenes: `{"edge": "end"}` = this scene's end.

`music_plan` (same shape as the timeline schema): `tracks{}`, `crossfade`, `duck{under_voice_db, attack, release}`, `sections[{id, track, from, to, src_offset, level_db, fade_in, fade_out, lowpass_hz?}]`, `accents[{at, type: drop|swell, dur}]` — `from`/`to`/`at` are seconds or the anchor objects above (resolved to ABSOLUTE seconds). `bed`: `{src: "sfx/ambience.mp3", volume, open}`.

## Hard rules
1. One scene per spoken line (a silent beat may have no line). Scene time = its line's start to the next line's start (measured at build time, never estimated).
2. No two consecutive scenes with the same composition (window shape, subject position, camera).
3. Subject scale minimums (STYLE_BIBLE §5). Mascot on screen or bubble every ≤ 8 s.
4. Use the MEASURED durations (scene = its first line's start to the next scene's first line's start): a scene under 1.3 s must be merged with a neighbour (the build fails under 1.0 s). Short punch lines in a run ("Then orange. Then red.") are the usual culprits: one scene with two beats on word anchors. Never estimate durations from word counts.
5. `qa.subject_rect` = the bounding box of the thing that must move (not the whole frame). Add motion if the subject can be still > 50%.
6. Caption zone per scene; subject and caption must not overlap (STYLE_BIBLE Z1). Max 3 zone switches.
7. The first scene is the hook (`lens_closeup`-type with title). The last scene ends with click-off to black (`end.anchor` = the off beat, e.g. a derived `offAt`, `hold` 0.4).
8. Every on-screen text must pass STYLE_BIBLE T1-T6 (≥ 64 px, adds info, no Latin/citation).
9. Caption emphasis is chosen in the SCRIPT (stage 3), not here: ≤ 1 `emph: ["word"]` per script line.

## Long-form (landscape) overrides
A 4-10 minute landscape film (`"format": "landscape"`) is not a stretched short. The Short rules above that conflict are replaced by these (user feedback 2026-11-25, shark pilot):
- 36-55 scenes, one spoken line per scene in order, and every scene under the 9.0 s measured cap (merge two lines into one scene when they carry one beat). 17-26 scenes is a short-form range and does not apply here.
- Every scene carries a string `props.setup`. A setup is a real change of framing or scale (wide, mid, macro, inside the body), never an arrow added to the same picture. What differs inside a setup is a state, passed as a small explicit prop (`"water": "sea"`, `"organ": "liver"`, `"band": "steady"`), so the same drawing can be built once and driven.
- No repeated composition: the signature (template, setup, all other static props) is unique across the whole film, and adjacent scenes never share template + setup. A template that carries more than 20 s of screen time needs at least 3 distinct setups.
- One template per plate, all declared in `needs_new`. Each `needs_new[].why` is a build spec: the setups the template must support and, for each setup, the states it must show. Reuse an approved setup name from the existing kit (Gill.tsx `rack`, `filament`, `wall`) instead of inventing a near-duplicate.
- Subject and captions: `qa.subject_rect` lies inside 1920x1080, its bottom stays ≤ 910 while the caption band is `low` (910-1080 is the band; inherited zones count), and the film switches zone at most 8 times.
- Every scene has at least one thing that visibly changes during it, tied to a spoken word with an anchor and described in `motion`. `composition` says concretely what fills the frame, where the subject is, what sits in foreground and background, so a builder who never saw the script can draw it. No labels and no UI arrows: show the substance moving.
- `scripts/check_storyboard.py` enforces these for landscape only: `setup_prop`, `scene_long`, `composition_dup`, `composition_adjacent`, `setup_spread`, `scene_count`, `subject_rect` and the zone limit. Portrait results are unchanged.
- Deliberate still holds: a scene that must stay still on purpose (a kill beat, the end card) carries `qa.hold_reason` (at least 15 characters), and only after the user approves those scenes. The two stillness checks then report the scene's numbers without counting it, at most 5 scenes and 8.5 s each, landscape only (raised from 2 and 5.0, then to 5 scenes, on the user's 2026-11-26 decisions for the shark pilot); `still_hold` in `check_storyboard.py` rejects anything else.
- Reuse an approved style-frame setup by name and draw it as the approved picture: a new setup is a camera move over that drawing (say the base drawing and the framing), not a paraphrase of it. A rebuilt near-duplicate of an approved look is a rejection, not a variation.
- One shape per substance, the same shape across every plate and every scale (water, salt, a dissolved grain, a cell): the viewer carries each one through the zoom. No second stand-in for the same substance.
- No charts and no instruments where the substance or the animal can show the difference: no gauges, bars, ticks, markers, pointers or labels over a drawing. A rate change is drawn as the stream widening or thinning; a size change is drawn as the store beside it. One concrete object carrying one metaphor is the exception, not the pattern.
- Never draw a physical state the research does not report (freezing, swelling, injury, death) to make a measured number look dramatic. A measured number is carried by the thing that was measured: temperature by the water's own colour and its one lit edge, a size by the store beside the animal, a limit by the animal stopping. If the source says four degrees, draw four-degree water, not ice.
- At most 4 base drawings per template. Every setup is either one of those drawings or a named framing over one, given as a centre point and a zoom in frame pixels (`1920x1080` for landscape), with the states that change the content inside it. A builder who has never seen the script must be able to draw each base drawing from the words alone.
- Research wins over `visual_intent`: where the two disagree on a position or a fact (which end of the body an organ sits at, what crosses what), the research file is the only source. `03_script.json` intent is a suggestion and never an authority.

## Acceptance (Tier 0)
Schema valid (v2); every template exists in `render/src/templates/index.ts`; every prop name exists in the catalog; every `line_id` exists in the script and appears in exactly one scene; every anchor word exists in its line (checked at `studio timeline` with nearest candidates on failure); adjacent-scene composition lint (different `template_props.subject`/window); sound ids: `sfx_catalog` (a `sfx_id` missing from `assets/sfx/catalog.json`), `scene_bed` (a scene with both `bed` and `silence`) and `cue_hierarchy` (3+ cues all `foreground`) FAIL, `sfx_role`, `scene_sound` and `foley_purpose` WARN once the film opts in with a `role`; animatic still sheet renders with no red "Unknown template" card.
AFTER the user answers, record the approval: `studio gate approve <slug> 5_storyboard`.

## Worked example
S08: `template creature_view`, `props {subject fish_flee, reaction {mood shocked, dur 1.3, x 200, y 420}}`, `anchors {startleAt: {line L08, word bolts}, "reaction.at": {line L08, word bolts, offset 0.4}}`, `sfx [{src pop, at {line L08, word bolts}, volume 0.6}]`, `caption low`, `qa.subject_rect [0,1000,700,500]`.

## Failure modes
Video #2: planned one scene per line without durations; "Then red." was 0.96 s and the timeline build rejected the storyboard (voice ran after the storyboard). Nine consecutive centred circles; invented prop names; hand-computed beat seconds pasted into `props` instead of anchors (they go stale the moment the voice re-renders); anchors pointing at words the line never speaks; no subject_rect; unreadable silhouette described as "a fist"; a last scene without `end`.
