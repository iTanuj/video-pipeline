# wi-crayon kit: how to make a Short from a scene list

You write one JSON scene list. The kit draws everything: "you" (the rubbery crayon kid), 7 settings, 20 props, the red-crayon callout, the captions, the cover and the transitions, in the approved wi-crayon look (STYLE.md). You never write drawing code and never invent a name: every name below is the whole list.

## The commands

```
python3 harness/style/wi-crayon/kit/validate.py <scenes.json>
sh harness/style/wi-crayon/kit/render.sh --check [scenes.json]
sh harness/style/wi-crayon/kit/render.sh <scenes.json> <out.mp4> [--audio voice.wav]
```

- Run `validate.py` until it prints `SCENES_OK`. Every `ERROR` line says what to change. `render.sh` runs it again and renders nothing while any ERROR remains.
- `render.sh --check` runs the two checks and renders nothing: `validate.py`, then `tests/label_stability.mjs`. Use it after any edit to a callout; it defaults to `demo/scenes.json`.
- `render.sh` writes `<out.mp4>` (1080x1920, 30 fps), `cover.jpg` (the thumbnail) and `callouts.json` (the film contract) next to it. With `--audio`, the voice is muxed to -14 LUFS. The same list always renders the same video.
- WARN lines do not fail. Read each one and fix it unless you have a reason.
- Shorts have no music in v1: the render muxes the narration only, so write no music beat or bed.
- `node harness/style/wi-crayon/kit/tests/label_stability.mjs [scenes.json]` runs on its own too. It renders every drawing of every callout beat and fails if the label box jumps (centre moving over 40 px while its target moved under 40 px) or if the label switches side within a beat: a label is placed once per callout, then follows its target.

## How to write a scene list from a script (do it in this order)

1. **One beat per narration line** (or per half of a long line). `t_start`/`t_end` come from the measured word times when there is a voice; beats tile the timeline from 0 with no gaps. Put the line id in `line`.
2. **Name the line's feeling** in `feeling` (from the list below). Then pick an expression that lists that feeling. validate.py rejects a mismatch: a sad line never gets `big-grin`.
3. **Pick the reaction.** Most beats get a funny expression; every 2nd or 3rd beat also gets a funny move. Use `neutral` only to rest between jokes.
4. **Place yourself** with `x`, `y` (your head centre, fractions of the frame) and `scale`. Start from these:
   - standard: `x 0.5, y 0.32, scale 1` (whole body, face high);
   - close-up for a face joke or a body-part callout: `y 0.3, scale 1.3-1.5`;
   - you plus a prop: `x 0.3-0.4, scale 0.9`, the prop at `x 0.75-0.82`;
   - the first beat (title over it): `y 0.58, scale 1` (validate.py tells you the minimum).
5. **Callout**: when the line names a part, ring it: `{"target": "you.gills", "label": "your gills"}`. The label repeats 1-3 words the narration says. One callout per beat, at most; it needs 1.5 s or more.
6. **Caption**: the line's words, at most 2 lines of 30 characters. If a line is longer, split the beat.
7. Validate, fix, render.

## Comedy rules (the channel's identity)

- **The signature opener is the first second of every Short:** beat 1 has `"move": "what-if-boing"`, starting at 0 s, with the cover title printed above you. One eyebrow shoots off your head on a crayon spring, curls into a question mark, and boings back while your head jiggles like jelly. Nothing else may use it.
- **A funny reaction at least every 6-8 s**: a new funny expression or a funny move. validate.py fails a gap over 8 s and warns over 6 s.
- **You carry the comedy.** One character, one face, one move per beat: no sidekick stands in the background.
- **The reaction matches the line's feeling** (see `feeling`). Comedy exaggerates the feeling; it never contradicts it.
- **Comedy never covers the explanation.** No doodle-heavy face (steam-ears, sweat-sprinkler, dizzy) while the callout rings a part of your head; no jaw-drop while it rings your neck, gills or mouth. Nothing ever enters the caption band (y 1380-1700). validate.py checks all of this, including how far each move and camera move travels.
- **Stub is not used in Shorts.** He was a second character in the background doing nothing, so he is out: validate.py fails a scene list that names him. The code stays in the kit for long-form scenes (catalog.json marks it `disabled_in_shorts`).
- **Big moves are punctuation.** Do not play two big moves (faint-bounce, rubber-snap, jelly-land, head-spin) back to back.

## Pacing for 45-60 s Shorts

- 0-1 s: the opener (cover title above you). 1-3 s: the premise in one line.
- Beats of 2.5-4 s; 12-18 beats in a Short. A caption must stay up max(1.8 s, words / 3 + 0.6 s).
- 2-4 callouts per Short, on the exact part or prop that does the work.
- A change of setting or variant every 15-20 s, using a transition (`scribble-wipe` for a new place, `eraser-swipe` for a time jump, `iris` to close a section). Everything else is a cut.
- The catch (the cost of the ability) around 60-75 % of the way through: switch the feeling to worry, nervous, fear or shock.
- The last beat returns the question to the viewer.

## Units

- `x`, `y`: fractions of the 1080x1920 frame, from the top left. For you, the head centre; for props, their centre.
- `you.scale`: 1 = whole body about 1000 px tall (head radius 153 px), from 0.4 to 1.8. Your feet are 0.3875 x scale below `y`.
- A prop's `scale` 1 = the height listed below (fraction of the frame).
- Your body may run through the caption band and below it (the page is blank paper there, so your feet are simply not coloured); your face, props and callout targets may not enter the band.

## The catalog (every name there is)

### Feelings (`feeling`)
`calm`, `curious`, `surprise`, `shock`, `awe`, `delight`, `pride`, `smug`, `confusion`, `silly`, `sad`, `worry`, `angry`, `nervous`, `fear`, `panic`, `cold`, `effort`, `suspicion`

### Expressions (`you.expression`; `cover.expression`)

| name | fits feelings | when to use it |
|---|---|---|
| `neutral` | calm, curious | plain listening face; between jokes, never twice in a row for more than 6 s |
| `eyes-pop` | surprise, shock, awe, curious | a new fact lands: eyes balloon out, tiny pupils, little O mouth |
| `jaw-drop` | shock, awe, surprise | the biggest number or reveal: the mouth falls open past the chin |
| `dizzy` | confusion, shock | too much information, a spin, a fall: spiral eyes and orbiting stars |
| `cross-eyed` | silly, confusion | something absurd or gross: eyes cross, tongue out |
| `smug` | smug, pride | you have the superpower and know it: side-eye, one brow up, smirk |
| `wobbly-lip` | sad, worry | the catch, the cost: shiny eyes, a lower lip that quivers, tears welling |
| `steam-ears` | angry | frustration or a hot body: gritted teeth and steam puffing out of both ears |
| `sweat-sprinkler` | nervous, panic, fear, worry | rising danger: a nervous grin while sweat sprays from your head like a lawn sprinkler |
| `starry-eyed` | delight, awe | wonder at the ability: star eyes and an open smile |
| `suspicious` | suspicion, curious, confusion | a claim that sounds too good: one eye squints, the other stays wide |
| `big-grin` | delight, pride | it works: happy shut eyes, a huge toothy D grin, blush |
| `teeth-chatter` | cold, fear | cold or scared: teeth rattle every drawing, shiver lines beside the head |
| `puffer-cheeks` | effort | holding your breath or straining: cheeks balloon past the head, eyes squeezed shut |

### Moves (`you.move`)

| name | length | when to use it |
|---|---|---|
| `idle` | 2.2 s loop | standing and breathing; the default |
| `swim` | 1.2 s loop | paddling in water, space or sky (floating settings only) |
| `walk` | 1.1 s loop | walking on the spot while the camera trucks; street, bedroom, lab-kitchen |
| `point` | 1.0 s | one arm points toward the callout target; pair it with a callout |
| `what-if-boing` | 1.2 s | THE SIGNATURE OPENER, only at 0 s: one eyebrow shoots off your head on a crayon spring, curls into a question mark, boings back, and your head jiggles like jelly. Needs about 3 head radii of clear paper above your head (validate.py checks it against the title). |
| `double-take` | 1.4 s | you glance away, glance back, then SNAP: the fact really lands |
| `noodle-flail` | 1.6 s | panic or excitement: rubbery arms whirl like wet noodles |
| `jelly-land` | 1.3 s | you drop in from above and land like jelly, wobbling; arriving somewhere new |
| `freeze-scream` | 1.5 s | terror: you go stiff as a plank, arms up, and shake like a rattled crayon |
| `sneaky-tiptoe` | 2.0 s loop | trying something risky: crouched, knees high, sneaking |
| `head-spin` | 1.4 s | mind blown: your head spins round twice on a stretchy neck |
| `rubber-snap` | 1.4 s | a force pulls you: you stretch sideways like a rubber band, then twang back |
| `faint-bounce` | 1.8 s | too much: you sway, keel over onto your bottom and bounce twice |
| `victory-dance` | 1.6 s loop | a win: tiny hops, arms pumping, hips wiggling |
| `spit-take` | 1.5 s | disbelief: you puff up, then spray a burst of bubbles out of your mouth |

A once move plays from `t_start + move_at`, then settles back to idle. A loop move repeats for the whole beat.

### Stub, the sidekick: not in Shorts
Stub is a tiny blue crayon stub with a paper wrapper and stubby legs: a second character who stood in the background doing nothing in the demo, so he is removed from Shorts. `validate.py` reports `ERROR ... Stub is not used in Shorts.` for any beat that names a `sidekick`. The moods and the drawing code are still in `catalog.json` (marked `disabled_in_shorts`) for long-form scenes. Where a Stub mood used to carry a beat, give yourself the joke instead: `spit-take` for disbelief, `double-take` for a fact that just landed, `faint-bounce` for too much.

### Settings (`setting`, `variant`)

| setting | variants | when to use it |
|---|---|---|
| `underwater` | `shallow`: sunny water, sand, kelp and fish; `deep`: dark blue deep sea, rocks, a few kelp; `reef`: coral lumps in lemon, plum and caramel, more fish | sea, lakes, breathing underwater, fish senses (you float) |
| `space` | `stars`: dark sky full of crayon stars; `planet`: a huge ringed planet behind you; `moon`: standing on a cratered moon | space, gravity, planets, the sun (you float) |
| `body` | `vessel`: a plum tube with drifting blood cells; `lung`: a cream airway with little air sacs; `gut`: an olive tunnel with soft folds | inside a body: a generic organ tunnel (you float) |
| `street` | `day`: blue sky, sun; `dusk`: caramel evening sky; `night`: dark sky, lit windows, moon | everyday life outside: houses, trees, a road (grounded: walk, not swim) |
| `bedroom` | `night`: dark room, moon in the window; `lamp`: night with the lamp on; `morning`: light room, sun in the window | sleep, dreams, night, home (grounded: walk, not swim) |
| `lab-kitchen` | `lab`: bench with bubbling flasks; `kitchen`: counter, stove, fridge | experiments, food, drinks, heat and cold (grounded: walk, not swim) |
| `sky` | `day`: blue sky, white clouds, hills far below; `sunset`: caramel sky, low sun; `storm`: plum clouds and lemon lightning | flying, weather, air, falling (you float) |
| `paper` | `plain`: just the paper | blank paper, no world; for a pure character joke or a list moment (you float) |

### Props (`props[].name`)

| name | height at scale 1 | when to use it |
|---|---|---|
| `glass-of-water` | 0.1 | drinking, water, thirst |
| `clock` | 0.13 | time, speed, waiting (hands spin) |
| `phone` | 0.12 | screens, messages, modern life |
| `rocket` | 0.22 | space travel, speed (flame flickers) |
| `brain` | 0.11 | thinking, memory, the mind |
| `ear` | 0.12 | hearing, sound |
| `eye` | 0.1 | seeing, vision, light |
| `heart` | 0.11 | the heart, blood, pulse (it beats) |
| `lungs` | 0.13 | breathing, air, oxygen (they breathe) |
| `coin` | 0.08 | money, cost, value (it spins) |
| `bed` | 0.13 | sleep, rest |
| `car` | 0.1 | speed, travel, traffic |
| `tree` | 0.24 | nature, oxygen, growth |
| `planet` | 0.14 | planets, worlds, gravity |
| `sun` | 0.14 | heat, light, day |
| `moon` | 0.12 | night, tides, space |
| `lightbulb` | 0.12 | an idea, energy, light (it glows) |
| `magnifier` | 0.13 | looking closer, tiny things |
| `thermometer` | 0.16 | temperature, fever, cold |
| `xray` | 0.22 | inside your body, organs (no skull or bones) |

Prop `anim`: `none` still; `bob` floats up and down; `spin` turns round and round; `wobble` rocks side to side; `shake` rattles every drawing; `pop` pops in with an overshoot at the beat start.

### Body mods (`you.mods`)
- `gills`: three deep slits on each side of the neck
- `big-ears`: ears twice as big

### Callout targets (`callout.target`)
`you.head`, `you.eyes`, `you.ears`, `you.mouth`, `you.hair`, `you.neck`, `you.gills`, `you.chest`, `you.belly`, `you.arm`, `you.legs`, `prop:<name>` (that prop must be in the beat). `you.gills` needs the `gills` mod. `sidekick` is rejected: Stub is not used in Shorts.

### Camera moves (`camera.move`)
- `hold`: still; most beats
- `drift`: a slow orbit round you; calm wonder
- `push-in`: move in on the callout target (or your face) for the reveal
- `pull-out`: start close, pull back to show the world
- `rise`: the camera lifts; you sink lower in frame; scale and endings
- `truck-left`: slide sideways, pairs with walk
- `truck-right`: slide sideways, pairs with walk
- `shake`: impact jolt for the first 0.5 s of a beat; pair with a funny move

### Transitions (`transition`, into this beat)
- `cut`: default; most beats
- `scribble-wipe`: a blue crayon scribble covers the frame top to bottom and reveals the next beat; a change of place
- `iris`: a crayon circle closes on your head and opens on the next beat; end of a section
- `eraser-swipe`: an eraser wipes the picture to blank paper left to right, the next beat follows; a time jump

## Things validate.py will stop
- unknown names or keys (with a "did you mean"); beats that overlap or leave gaps;
- no `what-if-boing` at 0 s, or it used later; you placed under the title in beat 1;
- your face or a prop reaching the caption band at any moment of the move or camera move; a `sidekick` beat (Stub is not used in Shorts);
- a callout with no target, a target not in the beat, a target off-frame or in the band, a label over 3 words;
- comedy doodles or a prop over the callout target;
- an expression that does not fit the `feeling`; more than 8 s without a funny reaction;
- a caption line over 30 characters, more than 2 lines, or on screen too briefly to read;
- an em or en dash anywhere on screen (captions, labels, the cover). Use a comma, a colon or a full stop.

## A full example (the proof Short, `demo/scenes.json`)

```json
{
  "title": "What if you could breathe underwater?",
  "cover": { "lead": "What if you could", "words": "BREATHE UNDERWATER?", "expression": "eyes-pop" },
  "beats": [
    { "t_start": 0, "t_end": 2.6, "line": "L1", "setting": "underwater", "variant": "shallow", "feeling": "curious",
      "you": { "expression": "eyes-pop", "move": "what-if-boing", "x": 0.5, "y": 0.58, "scale": 1, "facing": "front" },
      "caption": "Picture it. You dive in." },
    { "t_start": 2.6, "t_end": 5.4, "line": "L2", "setting": "underwater", "variant": "shallow", "feeling": "effort",
      "you": { "expression": "puffer-cheeks", "move": "spit-take", "move_at": 1.2, "x": 0.42, "y": 0.36, "scale": 1.2, "facing": "front" },
      "caption": "You hold your breath, like always." },
    { "t_start": 5.4, "t_end": 8.4, "line": "L3", "setting": "underwater", "variant": "shallow", "feeling": "awe",
      "you": { "expression": "starry-eyed", "move": "idle", "x": 0.44, "y": 0.3, "scale": 1.3, "facing": "right", "mods": ["gills"] },
      "callout": { "target": "you.gills", "label": "your gills" },
      "camera": { "move": "push-in" },
      "caption": "But then your neck grows gills." },
    { "t_start": 8.4, "t_end": 11.4, "line": "L4", "setting": "underwater", "variant": "shallow", "feeling": "delight",
      "you": { "expression": "big-grin", "move": "victory-dance", "x": 0.5, "y": 0.4, "scale": 1, "facing": "front", "mods": ["gills"] },
      "caption": "You breathe in. It just works!" },
    { "t_start": 11.4, "t_end": 14.8, "line": "L5", "setting": "underwater", "variant": "shallow", "feeling": "smug",
      "you": { "expression": "smug", "move": "point", "move_at": 0.4, "x": 0.4, "y": 0.34, "scale": 1.15, "facing": "right", "mods": ["gills"] },
      "callout": { "target": "you.gills", "label": "pull oxygen" },
      "camera": { "move": "drift" },
      "caption": "Gills pull oxygen right out of the water." },
    { "t_start": 14.8, "t_end": 18.4, "line": "L6", "setting": "underwater", "variant": "deep", "feeling": "nervous", "transition": "scribble-wipe",
      "you": { "expression": "sweat-sprinkler", "move": "noodle-flail", "x": 0.3, "y": 0.36, "scale": 0.9, "facing": "right", "mods": ["gills"] },
      "props": [ { "name": "glass-of-water", "x": 0.77, "y": 0.4, "scale": 1.6, "anim": "pop" } ],
      "callout": { "target": "prop:glass-of-water", "label": "water" },
      "caption": "But water holds 30 times less oxygen than air." },
    { "t_start": 18.4, "t_end": 22.4, "line": "L7", "setting": "underwater", "variant": "deep", "feeling": "shock",
      "you": { "expression": "dizzy", "move": "faint-bounce", "x": 0.45, "y": 0.4, "scale": 0.8, "facing": "front", "mods": ["gills"] },
      "caption": "So you would need giant gills, or you would faint." },
    { "t_start": 22.4, "t_end": 26.0, "line": "L8", "setting": "underwater", "variant": "reef", "feeling": "suspicion", "transition": "iris",
      "you": { "expression": "suspicious", "move": "double-take", "x": 0.5, "y": 0.36, "scale": 1.15, "facing": "front", "mods": ["gills"] },
      "camera": { "move": "pull-out" },
      "caption": "Would you swap your lungs for gills?" }
  ]
}
```

Render it: `sh harness/style/wi-crayon/kit/render.sh harness/style/wi-crayon/kit/demo/scenes.json harness/style/wi-crayon/kit/demo/demo.mp4`

## Files
- `catalog.json`: the names (the one source; js/, validate.py and this page follow it). `SCENE_SCHEMA.json`: the JSON Schema of a scene list.
- `js/`: the renderer (`kit.js` frame loop and overlays, `you.js` the character and faces and moves, `world.js` settings and props). `engine/` and `fonts/` are links to `../frame/`.
- `tests/label_stability.mjs`: the callout regression check (`render.sh --check` runs it).
- `sheets.sh` rebuilds `catalog.jpg`, `catalog_world.jpg` and `moves_preview.mp4`. Changing a look is a style change: it needs the user, not a scene list.
