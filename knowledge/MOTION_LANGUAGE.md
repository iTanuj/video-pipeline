# MOTION LANGUAGE (values actually used in the pilot)

All motion is a pure function of `useCurrentFrame()`. No CSS transitions. No `Math.random` (use `rnd(seed,i)` = Remotion `random`). 30 fps.
Helpers in `render/src/kit/util.ts`: `prog(frame,a,b,ease)`, `keys(t,[[sec,val],...],ease)`, `lerp`, `polar`, `easeOut`, `easePop`, `easeInOut`.

## 1. Easing table
| Name | Definition | Use for |
|---|---|---|
| `easeOut` | `Easing.bezier(0.16,1,0.3,1)` | entrances, label wipes |
| `easePop` | `Easing.out(Easing.back(1.7))` | pops: reaction bubbles, eyes opening, star slam, filter lock |
| `easeInOut` | `Easing.inOut(Easing.cubic)` | camera pushes, aim sweeps, pull-backs |
| `easeIn` | `Easing.in(Easing.cubic)` | push into a pupil (accelerating) |
| settle | `Easing.out(Easing.back(1.25))` | iris/ring settling with a small overshoot |
Rule M1: nothing moves linearly except particle drift and idle sines.

## 2. Camera moves (each needs a narrative reason)
| Move | Values | Reason |
|---|---|---|
| Slow push | zoom 1.0 -> 1.05..1.14 over the scene, about the subject | attention |
| Macro dive | zoom keys [0,1.0],[word,1.35] | "look at this" on a spoken noun |
| Pull-away | subject scale 0.62 -> 0.30 over ≥ 2 s (`WideDiver`) | loneliness/scale |
| Aim sweep | `aimKeys` ±14..62°, easeInOut; swing OFF the subject on "nothing" | searching / emptiness |
| Pull-back reveal | zoom 6.5 -> 1 over 1.0-1.9 s, easeInOut | "you were being watched" |
| Eye tremor | ±3.5 px (6 px in macro) from `sin(47t)+0.6 sin(29t)` on creature views | needed to pass the stillness gate without looking shaky |
Rule M2: no shake except the ±9 px, 10-frame slam on a punchline.

## 3. Anticipation -> action -> settle recipes (copy these)
| Beat | Recipe |
|---|---|
| Startle (fish) | idle bob; 5 frames recoil toward the light (+26 px); at the spoken word: flip direction, quadratic ease-in out of frame, tail ±18°, jaw 8->20°, three sun-yellow burst lines for 9 frames |
| Snap (predator) | jaw 6° (idle) -> 48° over ~0.4 s (anticipation) -> hold -> 3° in 3 frames ON the spoken word + camera punch scale x1.05 for ~0.12 s + crustacean disappears + `jaw_snap` SFX |
| Diver reacts to glare | squint (eyes 0.4 height) 0-0.45 s; lean back -16 px 0.3-0.6 s; filter slides in 8 frames; lean +14 px (nod) then settle; mood keys squint -> calm -> smug |
| Reaction bubble | scale 0 -> 1 with `easePop` in 7 frames, hold 1.0-1.3 s, scale out in 5 frames; mood must match the beat |
| Blink | 8-frame close/open; periodic every ~96 frames (phase from x position) |
| Eyes opening (group) | each pair `easePop` 8 frames, staggered 0.22-0.3 s, each pair blinks idly (64-frame cycle, phase `i*23`) |
| Card slam | card drops from -420 px with `easePop`; first star scale x1.42 on slam; headline wipes in 14 frames; card swings `sin(0.12f)*(1.8+3.2 e^{-f/40})` degrees |

## 4. Idle life (nothing is ever still)
Every creature: bob `sin(1.2t)*6 px`, tail/fin `sin(0.16f)*5°`, barbel sway `sin(0.12f)*7°`, eyelid drift. Mascot: breath `sin(0.09f)*3 px`, auto-blink. Particles always drift (`snowSpeed` 26 default, 90 in macro). Light discs spin their wedge fan at 28-32°/s (this alone moves lots of pixels). Eye pairs bob ±8 px.

## 5. Stillness budget (enforced by `studio qa`)
- Whole-frame: ≤ 40% of frame pairs under delta 0.6/255 per scene.
- Subject rect (`scene.qa.subject_rect`, camera-motion compensated): ≤ 50% still. Pilot worst: S02 47.6%, S17 48.9% (marginal: fix by adding subject motion, not by shaking).
- Dark scenes fail first: tiny dots don't move enough pixels. Fix with big, bright, high-contrast movers (spinning wedge fans, sweeping cones, big bursts with halos), not with more dots.

## 6. Transition grammar
| Transition | How | When |
|---|---|---|
| POV -> animal | MATCH-CUT THROUGH THE EYE: the beam lands on an animal's eye shown from OUTSIDE (your lamp is a star in the pupil), push into the pupil (easeIn, zoom ->9), hard cut to black, the animal window blinks open (7 frames) | once per video (the first flip) |
| animal -> animal | hard cut on action; next subject already in the glare | default |
| animal -> POV | hard cut on the spoken beat + SFX click; NO eyelid | default |
| any -> payoff | extreme close-up of one eye, pull back to the crowd | the reveal |
| end -> loop | click-OFF to black (3 frames) then ≤0.4 s black; frame 0 is black then click-ON | always |
NEVER: white-out > 4 frames; warm->cool crossfade (it turns to mud); a shrinking-then-regrowing window; fade to black.

## 7. Eyelid rule
Use the slit-open only when entering an ANIMAL's view for the first time (flip landing). Never on the mascot's POV (pilot S17 bug: 4 uses read as noise, and near-black frames carried only captions).

## 8. Sound-to-picture
Every visual event gets a cue within 1-2 frames: ignite (click+boom), flip (glint -> boom -> reversed whoosh "iris"), burst (blip pitch ladder 1318/1568/1760/2093 Hz), startle (pop + tail_snap), blink (plip), filter (click), switch-back (white_switch), eyes (bell ladder 523..988 Hz + pop), jaw snap, slam (thud + sting), ding on the headline, click_off. No 5-s window without a cue (QA `cue_gaps`). Music has drops (-24 dB dip) before comic beats and a swell into the reveal.
