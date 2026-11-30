# Lever Theory · Money (lt-money) — Style Prompt

Based on Swiss Motion Graphics (swiss-motion) from Lemo-Opuscar, with pencil notes pinned to numbers borrowed from Data Storytelling (dataviz) and faceless geometric people borrowed from Pictogram Motion (pictogram-motion). Brand layer: `harness/style/lever-theory/BRAND.md`.

> International Typographic Style in motion, applied to money and the mind: a modular grid, Archivo, ink and greys, and Lever Orange as the one signal colour that marks the trick. A graphite pencil annotates the numbers the way a careful reader would; small faceless people turn percentages into a crowd.
> References (grammar only): 1950s–70s Zurich posters for the grid, flush-left type, scale contrast and "designing programmes"; modern identity systems in motion for snaps on the beat; annotated statistical graphics for pinned notes; Isotype and broadcast pictogram systems for people as units. Never copy a specific poster's composition, never use Helvetica or Akzidenz files, never name a real retailer or brand on screen.

## 1. Essence, and what it is not

- **Pure 2D graphic design animated on a grid**: flat page and paper, black type and bars, light greys and **one** signal colour, Lever Orange.
- **Every element snaps to the grid, every move lands on a beat, nothing bounces.**
- **Rigor with one exception**: the whole frame obeys a system, so the one orange element (the digit, the anchor price, the fee) becomes the character, the lever.
- **Extreme scale contrast**: a giant price or numeral next to tiny technical notes.
- **A human reader in the margin** (dataviz): graphite pencil notes, un-closed rings and brackets pinned to the marks they explain. The page is exact; the pencil is the viewer's thinking.
- **People as units** (pictogram-motion): faceless geometric figures stand for shares of a crowd, in ink and grey only.

Not a keynote (no gradients, glow or device renders), not lyric-video kinetic type (words never fly, spin or bounce), not a dashboard (one idea at a time), not a cartoon (figures never emote and have no faces).

## 2. Materials & rendering

- **Frame grid**: 1920×1080, 12 columns, 96 px side margins, 24 px gutters (column 122 px), 24 px baseline. The frame works as a **spread**: a left page (the programme: lead-in, statement, notes) on page grey and a right page (the artifact) on white paper from column 4.
- **Artifact grid** derived from the content: what columns and rows mean is a design decision (cents, months, shoppers, options). Prefer fewer, wider modules.
- **Surfaces**: page `#EAE8E3`, paper `#FFFFFF`, ink, greys, grid lines `#E4E1DA` while building. No gradients, no shadows, no particles, no grain on the page (mux grain 0).
- **Bars and blocks**: flat rects; merged cells overdrawn 1 px at seams.
- **Secondary voice**: light grey (`#C9C6BF`) for what the brain skips (the ".99", the unchosen option), under the black elements.
- **Pencil** (dataviz): graphite `#4A4743`, 3–4 px strokes through a grain alpha filter so they read as pencil, never as vector lines; wobbly quadratic leaders; **rings never close**; brackets with small hooks. Notes are pinned in artifact coordinates so re-flows keep them attached.
- **Figures** (pictogram-motion): unit = body height; disc head, capsule torso, round-capped limbs (stroke 8.5 % of height); far limbs mixed ~40 % toward the ground; no face, no hands, no hair detail. Two tones only: ink (counted) and light grey (not counted).
- **A 2D camera matrix** (centre, scale, rotation) for all moves.

## 3. Colour logic

- **Page, paper, ink, greys, graphite, and Lever Orange `#FF5A1F`.** Only one thing carries orange: the lever of the episode (a left digit, an anchor price, a hidden fee, a decoy option). It is the only thing allowed to be inexact.
- Ink `#111214`; greys `#C9C6BF` (skipped), `#8C8A85` (lead-ins, secondary notes); graphite `#4A4743` (pencil only).
- Overprint allowed: ink type on orange.
- The pencil never uses orange; the figures never use orange; captions never use orange.

## 4. Type & subtitles

- **One family: Archivo** (BRAND.md). Letter-spacing −0.02 em at ≥ 56 px, −0.045 em on giant numerals. Weights: 800 statements, prices, numerals; 500 lead-ins, notes, captions; pencil notes in 500 graphite, rotated −1.5° to −2° (the one typeface stays; the pencil marks carry the hand).
- **Flush left, ragged right**; everything on a grid line; big white space is part of the layout. Giant numerals are optically flush left (subtract the glyph's left bearing).
- **Subtitles are part of the layout**: each narration line sits at a column start as a small grey lead-in (28 px, 500) plus a large bold statement (56 px, 800), each word clip-revealed on its timestamp. Hold ≥ max(1.8 s, speech + 0.6 s).
- **Caption rows**: 19 px 500 notes with a 1 px rule above: section label left page ("02 — Money psychology"), figure label right page ("Fig. 3 …"). The top-right 160×160 px stays empty for the brand badge.

## 5. Motion quality

- **Two curves only**: `cubic-bezier(.7,0,.2,1)` for snaps; linear for lines being drawn, the pencil, playheads and the exception. No overshoot, no spring, no bounce.
- **Durations are note values** at the film's tempo; a snap lands on the beat.
- **Entrances are clip-reveals and wipes, never fades**: words rise out of a clip rect from below the baseline; big numerals climb in eased steps; paper appears by a wipe.
- **The pencil writes**: a ring is drawn linearly in ~0.6 s, the leader follows, the note is written on left to right (clip reveal) as the line is spoken.
- **Figures** step in on the beat one at a time (left to right), or change tone (grey → ink) in a ripple ordered by distance; they never walk, wave or emote.
- **Deletions are knife cuts**; **ripples are ordered by distance** from their cause.
- **The exception moves differently**: linear, unsnapped, perhaps pausing.
- 24 fps, no stepping.

## 6. Camera grammar

A vocabulary, not a route. The camera moves only with the precise ease and only on beats.

| Move | What it expresses | Can serve |
|---|---|---|
| Locked spread | cause (left) → effect (right) | a bias stated and shown; before/after a price change |
| Hard pan by one page or column | the next step | the stages of a sale; a list of tricks |
| Push into one module | the unit | one cent; one digit; one shopper |
| Pull out to a wall of artifacts | one rule, many prices | every price in a shop ends in .99 |
| Split frame into equal cells | parallel options | good / better / best; the decoy |
| Rotate 90° and stop | read another way | a price list as a bar chart |

Framing: everything on the grid; the orange element may sit off-grid only when it is being the exception. Transitions are wipes, knife cuts, camera moves and re-flows; never dissolves.

## 7. Sound palette

- **Music with a grid**: a steady pulse whose subdivisions give snap durations: marimba or vibraphone patterns, a mechanical piano ostinato, a light drum machine; one instrument added per new rule.
- **Foley of print and paper**, dry and close: letterpress clack on numerals, paper slide on wipes, a pencil scratch under every pencil stroke, a soft felt tap per figure, a till-free "tick" for a price change.
- **The exception can be the only element that sings** (a sine glide on the orange element).
- **Silence**: a hard stop on a downbeat before the lever is named.
- **Voice**: synthetic TTS narration, cool and crisp, prefers bright consonants; voice ≥ 6 dB over music, music ducked ~10 dB, −14 LUFS.

## 8. Native moves

A menu: use the ones the story needs.

- **The grid means something.** Columns are cents, rows are shoppers or months. *Fits:* price endings; a subscription's months; a tip screen's options.
- **Extreme scale contrast.** A giant price beside tiny notes. *Fits:* $9.99; a "0 % APR"; an anchor price.
- **The exception.** The one orange element breaks the grid. *Fits:* the left digit; the decoy; the default option.
- **Pencil notes on numbers** (from dataviz). A ring, a leader and a written note pinned to the mark that matters; the notes stay as the page's memory. *Fits:* "read first"; "you never see this fee"; "anchors everything after".
- **People as units** (from pictogram-motion). A row or grid of faceless figures shows a share of a crowd; tone, not colour, marks the count. *Fits:* 8 of 12 pick the middle option; 1 in 3 never cancels.
- **Knife cut.** An element deleted by a line. *Fits:* a discount; a removed fee; a cancelled plan.
- **Re-flow.** Everything rearranges around a change. *Fits:* adding a decoy shifts the choice.

## 9. Pitfalls of the medium

- Too many thin columns look like a chart → fewer, wider modules.
- **Pencil that looks like vector** (even width, perfect circles) → grain filter, wobble, un-closed rings.
- **Too many notes** → two pencil notes per frame at most; the third goes in the next beat.
- **Figures as decoration** → every figure is a unit of a stated count; if it isn't counted, cut it.
- **Orange on more than one thing** → the lever stops being the lever.
- **Small orange text on white** (2.7:1) → orange only at ≥ 40 px or as a shape.
- Canvas `letterSpacing` affects `measureText` → measure after setting the font.
- Onsets between frames flicker → put visual onsets on whole frames.
- The top-right corner is the badge's.

## 10. Engine

`frame/index.html` (this style's own frame): the grid helpers (`M`, `G`, `COL`, `cx(i)`), `bez()` / `snap` (the precise ease), `pencilRing()` / `pencilLine()` with the `#graphite` filter, `figure()` (pictogram person), caption rows, `render(t)`; `badge.js` + `logos.js` for the badge. Techniques from `$LIB/styles/swiss-motion/` (clip-reveal text, knife cuts, score-driven bars: its `DEMO.md`), `$LIB/styles/dataviz/` (pinned notes, written-on handwriting timing) and `$LIB/styles/pictogram-motion/` (figure model, beat-locked entrances).

## 11. Variation space

You decide the system, what the grid means, the exception, the notes and the counts. All far from our style frame:

- Structures: **a receipt read line by line** (each line a grid row, the pencil finds the lever); **a price ladder** (good/better/best as three columns until the decoy appears); **a year in a grid** (12 columns of a subscription you forgot).
- Openings: **a single price** flush left, then the grid grows from it; **the finished shelf** that is then dismantled into its rules; **a crowd of figures** that sorts itself by a choice.
- Endings: **the empty grid** after every price is cut; **one pencil note alone** on the page; **the orange element leaves the frame** and the system closes over it.
