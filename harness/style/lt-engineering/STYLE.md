# Lever Theory · Engineering (lt-engineering) — Style Prompt

Based on Isometric Infographic (iso-infographic) from Lemo-Opuscar, with white line-work cutaway moments borrowed from Blueprint (blueprint). Brand layer: `harness/style/lever-theory/BRAND.md`.

> A system diagram comes alive: an isometric diorama of flat three-tone neutral blocks, thin ink labels and Isotype numbers, where one orange object is the thing we follow. When we need to see how a part actually works, a leader grows into a circular inset and the part appears as a blueprint: white line-work on Prussian blue, in section.
> References (grammar only): true-isometric puzzle-game architecture (flat colour blocks, three fixed tones per face, a camera that never breaks the projection); cutaway city-builder dioramas (a floating board with strata at its edges); science explainers' steady push forward, one metaphor per step; Isotype (Neurath / Arntz) for repeated icons as quantity; engineering blueprints for section views, hatching, centre lines and dimension lines. Use none of their characters, buildings, icons, palettes or music.

## 1. Essence, and what it is not

- **Flat, true isometric.** No perspective, no outlines on solids; shapes are separated only by the three tones of each face. The projection never rotates or tilts.
- **A neutral world with one orange subject.** Every material is a warm or cool neutral; the tracked subject (a container, a parcel, a pallet, a valve) is the only orange thing, so the eye always knows what to follow.
- **Infographic furniture is part of the picture**: leader lines, label pins, dashed cut lines, hatched section faces, tracking rings, Isotype counts, the subtitle as a map label.
- **A diorama**: the system sits on a floating board with a visible cross-section (seabed, water column, quay, floors) at its edges, on a pale ground with a dot lattice.
- **Blueprint cutaway moments** (from blueprint): the mechanism that is the episode's lever is shown once or twice per film as a circular inset of white line-work on Prussian blue: section, hatching, centre line, dimension, a FIG. number.

Not low-poly 3D (no perspective, no lighting beyond three face tones), not a flat 2D explainer, not a full blueprint film (blue appears only inside insets), not a colour-coded legend of many hues.

## 2. Materials & rendering

- **Projection**: axes at 30°. `sx = (x − y)·cos30°·k`, `sy = ((x + y)·½ − z)·k`; painter depth = x + y + z; everything queued and depth-sorted, then flushed.
- **Three tones per face** from one base: top mixed ~20–30 % toward warm white, left (+y) the base, right (+x) mixed ~20 % toward a cool dark, so shadows are slightly cool.
- **Ink lines** (2 px, `#121417`) only for infographic elements.
- **The board**: floats on `#ECEAE5` with a faint isometric dot lattice and a soft blurred shadow; its front faces show strata.
- **Composites** (a crane, a ship, a conveyor) are drawn as ordered items or with depth bias; generic sorting fails on them.
- **Machines get their tell-tale parts** (a crane's boom, trolley, ropes and spreader; a ship's pointed bow and deck house), or they read as buildings.
- **People** (if any): minimal billboards (round head, tapered two-tone body, no face), stepping at 12 fps, neutral tones.
- **Blueprint inset** (from blueprint): a circle (r ≈ 180–220 px) whose ground is a cyanotype mottling between `#173466` and `#244C92` with faint coating streaks; **white line-work** `#E8F0F8` in four weights (outline 2.6, detail 2.2, thin 1.2, hatch 1.0 px); 45° hatching on cut faces; centre lines long-short; dimension lines with ticks; a "FIG. n · NAME" title and one short note inside, in Archivo. Ink leader from the subject to the inset, a paper-dot anchor, a dashed outer ring.
- **Level of detail by zoom**; tall objects fade in by zoom on pull-outs.

## 3. Colour logic

- **A pale neutral ground and neutral materials**, each with three tones: concrete and quay `#C9C4BA`, containers and boxes in four neutrals (`#B9B4AA`, `#93908A`, `#D6D2CA`, `#7B7A78`), hull and machinery graphite `#3E434B`, cranes `#D9D5CD`, water slate `#A7B2BA`, seabed `#8C877E`. Neutrals encode *material*, not meaning.
- **Lever Orange `#FF5A1F` is reserved for the tracked subject**: one object (its three tones), the subtitle chip, and the pin dot on that object. Focus + context is permanent: the world is already neutral, so the subject never needs the others to desaturate.
- **Blueprint blue** lives only inside insets and is a ground, not an accent; the inset is blue and white only, never orange (the subject outside it already carries the orange).
- Ink `#121417` for all lines and type.

## 4. Type & subtitles

- **One family: Archivo** (BRAND.md). Titles and pin labels 600–700 caps, tracked +0.12 em; numbers 400 large (~56 px) with units at half size in 500 caps; notes 500. Labels (pin titles, numbers, tags) are **ink text on a soft backdrop**: a feathered ellipse of the picture behind the label, blurred (~7 px) and slightly lightened (ground tint ~60 %), fading to nothing at its edges (`softBackdrop` in `parts/engine.js`). No outline on the glyphs, no hard-edged slab, no border (user review 2026-11-26: the white text outline read poorly).
- **Label pins**: dot (ink ring, paper fill; orange core on the subject) → vertical leader → horizontal rule → text. Pins point away from the subject so labels never cover it. At most two pins per frame.
- **The subtitle is a map label**: a pale card (`#F7F6F2`, radius 10, 2.5 px ink border), a tiny orange iso cube as legend chip, Archivo 500 at 40 px, bottom-centre; border draws first, text wipes in. Keep the bottom ~150 px clear for it. Hold ≥ max(1.8 s, speech + 0.6 s).
- **Isotype panel**: a tracked caps title over a 2 px rule, a grid of identical mini-iso icons, then the number (56 px) and unit; a grey line of arithmetic under it.
- The top-right 160×160 px stays empty for the brand badge; insets sit below it.

## 5. Motion quality

- **Nothing moves without a line leading it**: a route line drawn slightly ahead, a leader grows before an inset opens, a cut line draws before a skin slides away.
- **Inset open**: leader (~0.35 s) → circle grows with a slight back ease → the blueprint draws itself in drafting order (section first, then centre line, then dimension and note).
- **Cutaway**: cut line (~0.3 s) → near skin slides out and fades (~0.35 s) → hatched rims.
- **Isotype fill**: icons pop with a back ease, one per subdivision of the beat; count-up numbers run over the same span.
- **Accumulation = acceleration**: arrivals on quarters, then eighths, then waves.
- **Solids arrive by motion, never by alpha.** Cranes, trolleys and spreaders move with ease-in-out along their real axes (trolley along the boom, spreader straight down).

## 6. Camera grammar

A vocabulary, not a route. A world centre plus a log-interpolated zoom k; the projection never changes.

| Move | What it expresses | Can serve |
|---|---|---|
| Follow along a route | process | a box from truck to slot; a parcel through a sorter |
| Hold wide + circular inset | the system and the part together | the crane and its twistlock; the warehouse and one scanner |
| Push through nested cutaways | a fall into scale | ship → bay → stack → corner casting |
| Fast log pull-out | the big picture after a detail | a terminal after one box |
| Locked frame while things accumulate | a system filling up | a bay filling; a queue of trucks |
| Top-to-bottom tilt through strata | layers | a ship's hold; a warehouse's floors |
| Switch boards | before/after; here vs there | manual vs automated terminal |

Framing: the subject is always findable (orange), labels never cover it, the subtitle zone and the badge corner stay clear.

## 7. Sound palette

- **Music**: clean and mechanical-light: marimba or kalimba patterns, muted pizzicato, a soft electronic pulse, upright or synth bass. A short motif marks the tracked subject each time it moves.
- **Ambience beds per station**, crossfaded: harbour wind and water, machine room, distant reversing alarms kept very low.
- **Foley by material**: inharmonic steel partials for containers, a twistlock "clack-turn" (the lever's sound), hydraulic hiss, cable creak, truck air brakes; a pencil-on-paper scratch and paper rustle when a blueprint inset draws.
- **Silence**: one faint sound before the inset opens; the first sound after it is the mechanism.
- **Voice**: synthetic TTS narration, clear and friendly; music ducked ~8 dB, ambience ~7 dB; −14 LUFS.

## 8. Native moves

A menu: use the ones the story needs.

- **Tracked subject.** One orange object followed through the system with a "you are here" ring. *Fits:* a container from gate to ship; a parcel through a hub; a pallet through a warehouse.
- **Isotype number.** Identical icons in a new arrangement each time. *Fits:* moves per crane-hour; trucks per hour; boxes per bay.
- **Blueprint cutaway inset** (from blueprint). The part that is the lever, in section, white on blue, with FIG. number and one note. *Fits:* a twistlock; a conveyor diverter; a lock gate's valve.
- **Cutaway.** Cut line, skin slides away, hatched rims remain. *Fits:* a ship's hold; a warehouse rack; a truck trailer.
- **Scale reveal.** Pull back until every label is on screen. *Fits:* the whole terminal at 24 h.
- **Strata cross-section.** The board's edge tells depth. *Fits:* draft vs channel depth; a warehouse's mezzanines.
- **Frame within the frame** (plain, not blueprint). A neutral inset for a close-up that isn't a mechanism. *Fits:* a crane operator's view; a barcode scan.

## 9. Pitfalls of the medium

- Newell normals depend on vertex order → outward hints per face.
- Painter sorting breaks on composites → ordered items or depth bias (cranes: boom, trolley, spreader biased forward).
- **Two orange things** → only the tracked subject is orange; a second interesting object gets a pin, not a colour.
- **Blueprint everywhere** → insets only, once or twice per film; the blueprint is a moment, not a set.
- **A subject too small to find** → it must be ≥ 50 px on screen in a wide shot, or push in.
- **Labels on top of machinery** → move the pin, or move the panel; never stack text on lines.
- Semi-transparent moving solids look like ghosts → motion only, no alpha.
- A pull-out through a tall object gives one ugly frame → fade tall objects in by zoom.
- An object with the wrong silhouette reads as something else → give machines their tell-tale parts.

## 10. Engine

`frame/engine.js` (copied from `$LIB/styles/iso-infographic/demo/engine.js`, MIT; changes: Archivo, brand ink/paper): `Iso` (projection, camera, depth-sorted queue: `box`, `prism`, `cyl`, `flat`, `line3`, `bill`, `text3`), `tri()`, `pin`, `inset`, `ring`, `cutLine`, `hatch`, `iconGrid`. `frame/index.html`: the port scene (`world`, `crane`), the blueprint inset (`blueprintSheet`, `twistlock`), the Isotype panel (`isotype`), the map-label subtitle (`subtitle`); `badge.js` + `logos.js`. Blueprint conventions from `$LIB/styles/blueprint/` (line weights, dash patterns, hatching, FIG. titles: its `DEMO.md`).

## 11. Variation space

You decide the system, the board(s), the tracked subject, the numbers, the inset subjects, the opening and the ending. All far from our style frame:

- Structures: **one object's journey** (a parcel from click to doorstep, one board per stage); **two boards compared** (manual vs automated); **a 24-hour clock** (the same board at 6 times of day, the count growing).
- Openings: **the finished infographic** that comes apart into moving parts; **a single orange box** on an empty board, the world assembling around it; **the blueprint first**: an inset alone on the ground that pulls out into the diorama.
- Endings: **the legend alone**, the board faded out; **the subject leaves the board** (the ship sails off the edge); **the last inset**: the lever, in section, held.
