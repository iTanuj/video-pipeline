# SOUND DESIGN ("What If" Shorts, 50-60 s)

Sound is planned in `05_storyboard.json`, not improvised at the mix. A cue earns its place by naming
a cause, a place and a job. Without those three it is decoration, and decoration competes with the
narration for the same ears.

## 1. Three layers, not three always-on tracks
Each cue carries `role`. A layer may be absent in a scene when nothing justifies it.

| `role` | job | bad -> good |
|---|---|---|
| `ambience` | says where we are; a scene `bed` or `silence` states it | one room tone under a reef and a lab -> the bed changes with the place, and a state change keeps a plausible floor (machine stops, air stays) |
| `foley` | a contact sound tied to an action on screen; pick the source by what moved and what it touched | a generic click for a lens -> glass for the lens, wood for the lid it touches |
| `punctuation` | the turn and the button, nothing else; a removed sound counts | a riser on every scene edge -> one hit on the turn, the button played into 0.4 s of air |

## 2. Hierarchy over blanket ducking
Each cue carries `priority` (`foreground|support|background`). The cue that carries the line stays
intelligible through the voice; the rest sits under it. Rotate the foreground, do not crown everything.
- Bad: the same deep duck on every cue, so the one contact the line is about disappears with the room.
- Good: foreground on that contact, support on the props behind it, background on the room.

## 3. No cue without a visible cause
Every cue answers: what moved or changed state, where the listener stands (`perspective`:
`close|mid|distant|occluded`), and why this beat needs it (`purpose`). A camera push is not an event.
- Bad: a whoosh on a still frame with a slow zoom.
- Good: a whoosh only on the frame where the beam actually swings.

## 4. Silence is a decision
A scene with no bed declares `silence: {reason}`; the reason is the plan, so the mix is not allowed to
fill it. Near-silence and true silence are different choices; say which one.
- Bad: the bed fades out at the reveal and nobody notices it was accidental.
- Good: `silence: {reason: "room tone drops with the light, one breath stays"}`.

## 5. A repeated sound keeps its identity
The same object keeps the same `sfx_id`; the plot moves it by changing `perspective`, level and room,
not by swapping in a louder cousin. Raising gain is not progression.
- Bad: a different door creak each time the same door opens.
- Good: one door file, `mid` then `close` then `occluded` as the scene moves behind it.

## 6. Punctuation stays scarce
One turn, one button. A film with 20 scenes and 20 risers has no turn. Small accents prepare the few
large ones, and the last cue is allowed to be an absence.

## 7. Choosing a file (the user auditions)
Filter `assets/sfx/catalog.json` by `category`, then by the material that moved. 324 CC0 rows.

| need | `category` values |
|---|---|
| place | `water-ambience`, `weather-rain` |
| body / movement | `footstep`, `footsteps` |
| material contact | `kitchen-foley`, `plastic-foley`, `wood-foley`, `metal-foley`, `metal-prop`, `glass-foley`, `cloth-foley`, `cloth-leather`, `door-wood`, `door-foley`, `water-splash`, `slime-squish` |
| creature | `animal-dog`, `animal-cat` |
| transition / punctuation | `whoosh` (13 rows, `kind: transition`), `impact` |

- No model ranks or scores candidate sounds here: none of these models can listen. Shortlist by
  category and file name, then the USER auditions and pins the `sfx_id`.
- `sfx_id` is metadata for now: `studio timeline` still resolves the audible file from a cue's `src`
  (a name under `render/public/sfx/`). An auditioned catalog file is copied there before `src` uses it.

## 8. What is checked, and what cannot be
Enforced by `scripts/check_storyboard.py` (each line prints its id):
- `sfx_catalog` FAIL: a cue's `sfx_id` is not in `assets/sfx/catalog.json` (a bad reference).
- `scene_bed` FAIL: a scene declares both `bed` and `silence` (a contradiction).
- `cue_hierarchy` FAIL: a scene with 3+ cues marks every one `foreground` (a contradiction).
- `sfx_role` WARN: a scene has cues and none names a `role`; fires only once some cue in the film
  has a `role`, so a film that never opted in keeps its old result.
- `scene_sound` WARN: a scene has no cue, no `bed` and no `silence`; same opt-in rule.
- `foley_purpose` WARN: a `foley` cue has no `purpose`.

Not checkable by a script, so judged by the user at the still/preview gate and by the reviewer:
whether a sound means the right thing, whether its perspective matches the picture, whether the bed
change lands on the right beat, and whether the button is actually funny. A green check is not a good
mix; it only proves the plan is not self-contradictory.
