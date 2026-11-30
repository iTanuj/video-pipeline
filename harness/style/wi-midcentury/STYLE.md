# What-if Mid-century Toon (wi-midcentury): Style Prompt

Based on Mid-century Cartoon (midcentury-toon) from Lemo-Opuscar.
Default size: 1080×1920. Lane: `whatif-science` (science "what if you..." Shorts, 45-60 s, TTS narration, burned-in captions).

> 1950s flat colour and limited animation for "what would happen to you" Shorts: colour printed a few pixels off its broken ink line, a held "You" whose hands do the work, abstract colour-block worlds, one precise call-out on the exact body part, the channel's one red on the subject, a calm classroom narrator talking to you, and a cool-jazz combo.
> References (grammar only): early-1950s limited-animation shorts (colour and line on separate cels, geometric people, colour-plane backgrounds, limited animation). 1950s classroom films: direct address, one sentence per picture, numbered cards. Mid-century illustration: soft atomic-age complements, geometric figures. 1950s appliance manuals and anatomy charts: numbered medallions, curved arrows, round call-outs, pinned labels, sunbursts. Copy none of their characters, drawings, lettering or music, and never name a studio, artist or character in a film. "You" is original and must not resemble any studio's or franchise's character.

A **walkthrough style**: it performs the premise on the viewer's stand-in, one sentence and one picture per beat, in the order things would happen ("first your neck... then your lungs..."). The viewer should come away knowing what would happen to them and why. See §11 for the jobs.

## 1. Essence, and what it is not

Flat, printed-looking colour with a thin, breathing ink line that never quite closes. **Every fill is a separate "cel" printed a few px off its line**, re-rolled on twos, so the picture shimmers like hand-registered paint while the camera glides. Light dry-brush tooth, paper grain, warm vignette.

People and things are geometric: egg heads with the nose part of the face outline, simple garments in two or three flat colours, four-finger cartoon gloves. **"You", the viewer's stand-in, is a held drawing: only arms, hands, eyes and mouth animate.** Worlds are not drawn: a scene is one colour plane, a floor band, a horizon (or water surface) line with gaps, and one or two props.

Not the 1930s rubber-hose cartoon (no black-and-white, no bouncing world, no hot jazz). Not a whiteboard explainer: it shows *what happens to you*, step by step, not a lecture written on a board. The pictures are printed, not written on.

## 2. Materials & rendering

- **Frame**: 1080×1920. Key subjects live in y 160-1360. **The caption band y 1380-1700 is reserved**: only ground planes, floor bands and background ornaments may pass through it, never a key detail, a label or the character's face. Below 1700 is floor (platform UI sits there).
- **Off-register cels**: fill drawn with a small offset (a few px, down-right) from its line; the offset jitters ±1-2 px on twos. Keep it on everything, text included; switch it off only for the call-out's pin and leader (the one crisp diagram element).
- **Line**: 3-5 px ink ribbons with ±40 % width breathing and 12-25 % breaks. Characters ~4 px, props 3-4.5 px. Hands: one outline around the union of palm and fingers, thin finger separations.
- **Shading**: one flat darker plane clipped inside a shape, never a gradient. Drop shadows are a copy of the shape offset down-right in a paper shade at ~50 %.
- **Ornaments**: 4-point atomic sparkles, 8-18-point starbursts, sunburst rays (~30 wedges, semi-transparent), boomerang and kidney shapes, polka dots, bubbles (broken ink rings with a sparkle).
- **"You"** (engine/you.js): egg head in 3/4 with the nose inside one outline, a short dark cap of hair with **one round curl at the front** (the "what if" loop), a small ear, oval eyes with a highlight, ink brows; a mustard crew-neck with one cream chest stripe, navy trousers, ink shoes; skin-coloured four-finger gloves. No blush in pink (it would compete with the red). Poses: standing, treading water (bent legs), head-and-shoulders for covers. The body changes only for the premise (gills on the neck, a third eye, bigger ears), and what changes carries the red.
- **Grain**: light; print, not film.

## 3. Colour logic

- **A warm paper ground, a warm near-black ink, soft atomic-age complements, and the channel red.** Nothing neon.
- **Channel Red `#E12D27`** (dark `#A81F1B`), sampled from the channel's best Short, is the one accent and marks **only the subject of the episode**: the subject words of the title, the body part or ability the premise gives you (the gills, the ear), and the call-out's pin ring. It is never a ground, a garment, a caption, a star or a fish. Coral, tomato and pink are dropped from the palette so nothing reads as a second red.
- **One ground colour per scene**: a lighter tint for walls or water, a darker shade for floors. Never place the subject on its own colour, never "You" on mustard.
- **"You" keeps the same colours in every film** (mustard `#E8B43A` / `#C08A1E`, cream stripe `#FBF6EA`, navy `#3B4766` / `#2A3350`, skin `#EDB98C`, hair `#2E211C`). Grounds rotate through the rest.
- Grounds: turquoise `#3FA7A0`, powder blue `#7F9CC0`, avocado `#A7AE5B`, plum `#6E4A6B`, sand `#DDB47F` on cream paper `#F4EAD5`; ink `#2B2420`.

## 4. Type & subtitles

- Roles: a 1950s script for the kicker (Oleo Script Bold); a slab serif (Alfa Slab One) for titles, numerals, call-out labels and headers, in ink or red over an offset colour plate; a geometric sans (Jost 500/600) for captions, sub-labels and details.
- **Cover title (the first frame, also the thumbnail)**: "What if you could" in Oleo Script Bold ~104 px, ink over a mustard plate; then **the subject** in Alfa Slab One, red over an ink plate offset 7-8 px, as large as fits 940 px (the verb ~230 px, the object ~160 px). The subject must be named in words, and stay readable at 180 px wide. The title sits on cream paper above the water or horizon line, top 0-650.
- **Caption card**: a paper-coloured rounded slab with a thin ink border (its colour cel offset too), small mustard stars at the ends, Jost 600 58 px (down to 44 px), up to 2 lines, ≤ 880 px of text, centred in the band (y 1380-1700). Fades in quickly with a small rise. Hold ≥ max(1.8 s, speech + 0.6 s, chars/12 + 1 s). No em or en dashes in any on-screen text.
- **Step header**: an ink disc with a paper numeral, a small letter-spaced "STEP n OF N", and the step title with a cream plate; it slides in on twos. Top-left, above y 300.
- **Call-out label**: Alfa Slab One 58 px caps, one or two words, on a paper tag that touches the call-out circle; optional Jost 500 30 px sub-label of ≤ 5 words. Data lands on the picture, never as a slide.

## 5. Motion quality

- **On twos:** poses, hand shapes and the cel jitter change at 12 fps. The camera, iris wipes, arrows, leaders, bubbles and rays move at 24 fps.
- **Held body, moving hands:** switch poses with a single in-between. A hand action has anticipation (pull back or lift), a fast action (0.15-0.25 s, eased out), a follow-through (recoil, settle, lift away) and lands exactly on a beat. The change the premise makes to "You" (gills opening) also lands on a beat.
- **Pop-ins:** medallions, tags, labels and titles scale in with a back-ease (~0.25 s, strong overshoot).
- **The call-out**: the pin ring draws on first (linear, 0.2 s), the leader runs from pin to circle, the circle pops, the label tag pops last on the word that names the part.
- **Lettering**: a script writes on left to right with a clip; headers slide in on twos.

## 6. Camera grammar

The camera is "the stand": never handheld. A vocabulary, not a route. Opening and ending come from the topic.

| Move | What it expresses | Can serve |
|---|---|---|
| Slow push (a few %) | Collecting the eye | "You" before the change; a result settling |
| Iris through a medallion | The number *is* the door | the next thing that happens to you |
| Precise call-out with a pin | Context and the exact part at once | the gills; the inner ear; a lung |
| Tilt with a pointing finger | The finger leads the frame | the one change that matters most |
| Push into the body, pan along a flow | You → organ → what it does | air in, oxygen out; sound into the ear |
| Iris from a round object into a top view | Circle to circle, part to plan | an eye into what it sees; a bubble into a map |
| Pull-back with counter-rotation from a detail to the world | One person becomes a pattern | everyone with gills; a city at night |
| Colour-block wipe (side, bottom-up) | Turning the page | a twist; the catch; a summary |
| Split frame in two colour blocks | Now vs what if | you today vs you with the change |
| Dead still ≥ 3 s | "This is the frame to screenshot" | the cover; the last line |
| Iris-out onto "You" | The last circle | the ending |

Key subjects ≥ 1/3 frame height, inside y 160-1360, clear of the caption band. Transitions are circles, colour-block wipes and cuts on a beat; no dissolves.

## 7. Sound palette

Three layers, always:
- **Music**: an original West-Coast cool-jazz combo: flute or muted trumpet, vibraphone (chords, arpeggios, glissandi, tremolo), pizzicato walking bass, brushes (sticks on the ride for energy), celesta, bongos or finger snaps. Not ragtime, not a spy big band, not piano and strings. Options: give **every step its own vibraphone chord** and bring them back in the summary; halve or double the feel instead of changing tempo; move up a step for the payoff.
- **Silence as a tool**: cut *everything*, ambience included, for the beat before the change lands on "You", so the first sound after it is the change. Room tone alone before the last line.
- **Foley by material**: bubbles and gulps under water, damped rubber stamps for medallions and the label tag, a soft "plink" for the pin ring, paper swishes for wipes, slide whistles for growing parts, rising pips for "it works", an iris "shhk".
- **Ambience**: warm room tone (low-passed brown noise, very quiet), or a muffled water bed with slow bubbles; a mantel-clock tick on the grid.
- **Mix**: J/L cuts (lines start before their iris, tails ring on); TTS narration always, compressed on top, music ducks ~8 dB, foley unducked, −14 LUFS.
- **Voice**: calm classroom authority speaking to "you", one clause per line ("First, your neck would need gills."). Whisper-check every line; accents can blur key nouns.

## 8. Native moves

Each move serves information. A menu: use the ones your film needs.

- **Off-register colour** (the signature) makes a science fact hand-made and warm. Keep it on everything, text included. *Fits content like:* any premise; it is the look.
- **Limited animation points the eye**: the still body leaves the hand, or the one changing part, as the only mover. *Fits content like:* gills opening; an ear growing; eyes adjusting to the dark.
- **The precise call-out** is the close-up: a red pin ring on the exact part, a crisp leader, a magnifier circle drawn at native scale, and a slab label that names the part on the word. *Fits content like:* gill filaments; the cochlea; an alveolus.
- **The numbered medallion** marks the order of what happens and opens the next step; it stamps onto the outgoing subject and the camera goes through it. *Fits content like:* the three things your body would need; the stages of a change.
- **The payoff turns function into ornament**: a real process (blood flow, a sound wave, a breathing rhythm) draws itself region by region and, seen whole, reads as an atomic-age textile. *Fits content like:* oxygen through gills; every sound in a city; a night of sleep.

## 9. Pitfalls of the medium

- A separate nose wedge looks glued on → one open spline from the bridge round the skull, closed at the nose tip.
- Thin arms read as sticks from the neck → shoulders at the torso corners, sleeves as a thick ink ribbon with a colour ribbon on top.
- Fat-blob fingers turn the hand into a cloud → stroke every part first, fill second (one union outline), slender fingers with separation lines.
- Zooming the world triples the ink → close-ups in call-out circles drawn at native scale.
- Detail text without reading time → move the data into the detail, the context into the title and the voice; chars/12 + 1 s.
- A transition drawing the next scene before its start → clamp local time to just past the start.
- **Red on two things** → the subject stops being the subject. Captions, stars, fish and garments never take red; check every frame.
- **Small red text on cream or turquoise** → red only at ≥ 56 px or as a shape, and always over its ink plate.
- **The pin hides the part** → the ring encloses the part (radius larger than the part), never sits on it; no dot inside.
- **A body change that reads as jewellery** → gill slits stacked across the neck look like a necklace or a spring; draw them vertical, side by side.
- **Something key in the caption band** (y 1380-1700) → move it up; cut the character by a floor band in front, not by the band.
- **The cover's subject only in the picture** → the subject must be named in the title words.
- **A limb or hand under the call-out or its tag** → pose the free arm away from the call-out side.
- **Bubbles over the face** read as moles → they drift behind the head.

## 10. Engine

`frame/engine/toon.js` (the base's style engine, copied unchanged: `setClock`, `shape` for any shape in the style, `ink` ribbons, `plane`, two-plate `text`, `fit`, the manual `arrow`, ornaments, the global register `REG`), `frame/engine/chars.js` (the base's cast; only `drawHand` is used), `frame/engine/icons.js` (18 icons), and this style's own `frame/engine/you.js` (`drawYou(ctx, pose)` with `legs: 'stand'|'tread'|false`, `face: 'neutral'|'wow'|'grin'|'happy'`, `armF/armB {a1,a2}`, `handF/handB`, `gills 0..1`, `drift`, `rot`; `youPoint()` maps a local point to the canvas, `GILL_SPOT`, `RED`). `frame/scenes.js` has the liftable `precise()` (the call-out), `caption()` (the band card), `water()`, `seaFloor()`, `kelp()`, `fish()`, `bubble()`. Techniques from `$LIB/styles/midcentury-toon/` (`DEMO.md`, Engine reference; its `film.js` for `medallionAt()`, `stepHeader()`, `tag()`, the route generator and the transition block).

## 11. Variation space

You decide the premise's steps, the settings, the camera path, the ground colours, the pacing and the music. "You" is always the one who lives the premise. Use cases are **grammar for the order and duration of information**; build your own timeline from the facts.

| Use case | Information order | Hold per layer | Length |
|---|---|---|---|
| **What-if walkthrough (the Short)** | cover title naming the subject → the premise lands on You → what your body would need, one numbered change per step, each with a call-out → the catch → the payoff → last line | cover ≥ 1.5 s; each step ≥ 5 s; call-out label ≥ chars/12 + 1 s | 45-60 s, 3-4 steps |
| **Body tour** | the part → what it does now → what the premise changes → the cost | 4-6 s per stop | 45-60 s |
| **Now vs what if** | split frame, the same moment twice; one difference per beat | 3-4 s per difference | 30-45 s |

All far from the base demo:

- Structures: **a countdown of changes**, a medallion per change, the call-out on each; **one day with the power**, morning to night, each scene a new place; **the catch first**, then how it could work.
- Openings: **the cover held still**, then the water rises over You; **the change already done**, then "here's how"; **a single part** in a call-out, then pull out to You.
- Endings: **You at rest** in the new world; **the summary medallions** in a row; **an iris-out** on the changed part in red.
