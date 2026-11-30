# Lever Theory · Scams (lt-scams) — Style Prompt

Based on Halftone Dossier (halftone-dossier) from Lemo-Opuscar, with cut-paper silhouettes and "the object of the chase" borrowed from 60s Spy Title Sequence (spy-titles). Brand layer: `harness/style/lever-theory/BRAND.md`.

> A scam opened as a case file: warm archive paper, overprinted halftone dots in grey ink, heavy grotesque headlines with a misregistered shadow, a ledger, and one orange stamp. The victim, the scammer and their hands are cut-paper silhouettes; the money is the one orange-backed object everyone is chasing. The film reads the file one exhibit at a time, gravely.
> References (grammar only, never copy): Ben-Day-dot printing for dot density as shading; offset overprint for multiply layers and misregistration; police case-file folders, exhibit tags and ledgers for the framing device; 1960s cut-paper title sequences for silhouettes acting in outline.

## 1. Essence, and what it is not

- **The whole film is paper.** A warm cream sheet with low-frequency mottling, fine grain, a vignette and a centre fold. Dark scenes are printed on it too, never glowing.
- **Shading is never a gradient**: it is halftone dots whose size follows a density field, in **grey overprint ink only**, multiplied over the paper.
- **Bureaucratic apparatus carries the gravity**: case number, exhibit numbers, ledgers, stamps, redaction bars. The subject is a real crime done to real people; the file is calm, exact and never jokey.
- **People are cut paper**: faceless silhouettes and wedge hands with scissor-cut edges, acting only through outline and timing.
- **Grave but readable**: one idea per exhibit, one headline, one exhibit object, one caption line. An exhibit holds 4–8 s at long-form pace.

Not Risograph (no grainy two-ink riso as the whole look), not Swiss motion (no grid-driven kinetic type on white), not a comic (no mascots, no glossy eyes, no gags about victims). Dots, paper and a piece of apparatus are visible in every frame.

## 2. Materials & rendering

- **Paper layer** (canvas, multiply over everything, built once): upscaled random tile for mottling, per-pixel noise with a slight warm bias, radial vignette, faint centre fold.
- **Grain layer** (per frame): a few hundred paper-coloured specks and fewer ink specks, reseeded every 2 frames.
- **Halftone**: a rotated grid of circles drawn as one path; step 20–26 px (14 px inside small props, never below); screen angle 15° for fields, 45° for numerals; radius = density × step × k, k 0.6–0.66. Density fields: radial (halo behind an exhibit = tension), edge (crowding the border), linear (under a chart line).
- **Halftone-filled numerals**: a fog fill overprinted with grey dots clipped to the glyph; the exhibit numeral is huge (≈ 800 px) and bleeds off the frame.
- **Cut paper** (from spy-titles): every silhouette polygon resampled every ~10 px and displaced along its normal by smooth noise (amp 1.0–2.2 px) plus a rare notch; **cut once and cached** so moving pieces keep their edges. Pieces in front of a same-coloured piece get a ~3 px paper-coloured keyline (the cut gap); every piece casts a small paper shadow (offset 5/6 px, blur 5, alpha 0.3).
- **Silhouettes**: faceless figures in profile (~7 heads tall), identity from hat, coat cut, hair shape; hands are wedges; no eyes, no mouths. A sleeve or a background figure goes in a darker version of the ground (`#4A453F`), never in ink, so ink pieces read in front of it.
- **The object of the chase** (from spy-titles): the money (a coin stack, a transfer slip, a wallet card) sits on an orange backing or carries one orange edge, and it is the brightest thing in frame wherever it travels.
- **Stamps**: double rounded rectangle and Archivo 900 text through a coarse ink-grain + displacement filter, ~93 % opacity, tilted ±10°. Always orange.
- **Props**: phones, ledgers, folders, transfer slips, chat bubbles, maps: flat cut paper in ink and screen-cream, with halftone where they need tone.
- **No line boil** (paper doesn't breathe); the cut edges carry the hand-made feel.

## 3. Colour logic

- **Paper ground, one dark ink, one overprint grey, and the brand accent.** Nothing else.
  - paper `#EFE6D6`, screen/light paper `#F7F1E6`, fog `#DCD1BE`
  - dossier ink `#161A22`: outlines, headlines, ledgers, the caption bar, silhouettes, the fade-out colour
  - overprint grey `#A99F8F` (multiply): misregistration shadows, every halftone field, the caption bar's offset shadow
  - **Lever Orange `#FF5A1F`**: the stamp (the verdict), the keyword in the caption bar, the object of the chase. One meaning: *this is the lever the scam pulls.*
- Flat inks only; tone comes from dot size and overprint.
- **Night or "inside the scam centre" scenes** switch to an ink ground with paper-coloured dots, still multiplied by the paper; the orange stays the only colour.
- At most two orange things in a frame (the subject and the word that names it) plus the badge.

## 4. Type & subtitles

- **One family: Archivo** (BRAND.md). Headlines 900, 120–170 px, left-aligned at x 128, letter-spacing −0.03 em, with a **misregistration shadow** (+8/+8 px in overprint grey, multiplied).
- **Numerals and money**: Archivo 800–900, tabular figures. Exhibit numerals 900 at ~800 px, halftone-filled.
- **HUD and ledgers**: Archivo 700 caps, tracked +0.06–0.1 em, tabular figures: case number chip (ink pill, paper text) and the exhibit line **top-left**. The top-right corner belongs to the brand badge (64 px tile, 48 px margins); the old status chip (REC dot, date) moves into the top-left line or is dropped.
- **Ledger rows**: 25 px 700 caps label left, 32 px 800 value right-aligned, 1.5 px ink rules, 3 px top and bottom rules.
- **Captions are the subtitles**: a dark-ink rounded pill (radius 14) with an overprint-grey offset shadow, paper text Archivo 800 at 40–44 px, **the keyword in orange**. With narration the bar carries the spoken line (≤ 70 characters per bar), bottom-centre-left so it clears the exhibit; holds ≥ max(1.8 s, speech + 0.6 s).
- Stamps: 1–3 words (FROZEN, PAY 20% FIRST, NOT YOUR MONEY).

## 5. Motion quality

- 30 fps transforms.
- **Entrances with restrained overshoot** (back ease s ≈ 1.2–1.6, 0.35–0.45 s): headlines rise 40 px as one line (no per-character pop at long-form pace), exhibits rise from below the frame, ledgers settle row by row. Nothing fades in except the caption bar's first 0.12 s.
- **Stamp slam**: ~0.09 s from 2.6× to 1× (ease-in), small damped bounce; a short shake (≤ 10 px) and the stamp sound on the same frame. At most one stamp per exhibit.
- **Cut-paper acting** (spy-titles): silhouettes move as rigid pieces with slits at joints, poses held, changes on the beat; hands press, slide, pinch.
- **Object of the chase**: the money travels along straight paper-string paths between exhibits, eased, never teleporting; every hand-off is a visible move.
- **Idle life**: slow halo breathing (dot size ±4 %), a blinking clock colon, a phone notification dot. Nothing bounces at rest.
- **Dot wipe transitions** (~0.44 s, coarse grid of overprint-grey circles growing to full cover with a diagonal delay). A hard cut is the contrast tool, on a reveal.

## 6. Camera grammar

A 2D camera group over a flat, frontal page. A vocabulary, not a route.

| Move | What it expresses | Can serve |
|---|---|---|
| Locked frontal | the file as evidence | an exhibit; a ledger; a stamp |
| Slow push-in (1 → 1.05) | scrutiny | a message from the scammer; a fake dashboard |
| Shake with quadratic decay (≤ 10 px) | impact | the stamp; the account frozen |
| Pan across a pinned board | connection | the money trail between wallets; the chain of mules |
| Snap zoom into a halftone detail | "look closer" | a URL; a signature; a fee line |
| Folder slide | next chapter | the next stage of the con |
| Pull back to the whole desk | this file is one of thousands | scale; "this happens every day" |

Compose like a printed page: headline top-left, exhibit right-centre, caption bar bottom (left of the exhibit), HUD top-left, badge top-right. Transitions: dot wipe or hard cut; no dissolves.

## 7. Sound palette

- **Muted print-room score**: low synth pad, soft kick on long bars, a dry plucked bass, pizzicato or a muted marimba for the "sneaking" stages; tension by subtraction, not volume.
- **Foley follows the paper**: stamp = pitch-dropping thump + click, paper slides and folder flaps, typewriter or keyboard clicks for chat, a phone buzz for the scammer's messages, a cash-register-free "transfer" tick (no cartoon coin sounds).
- **Silence before the stamp**: the score empties just before a verdict so the stamp lands alone.
- **Voice**: synthetic TTS narration, dry and level, never breathless; the caption bar carries the spoken line.
- **Mix**: voice ≥ 6 dB over music, SFX ahead of the music on impacts, −14 LUFS, true peak ≤ −1 dB.

## 8. Native moves

A menu: use the ones the story needs.

- **The case file.** The scam becomes "case LT-0xx": its stages are exhibits. *Fits:* pig-butchering; a fake invoice; a romance scam.
- **Numbered exhibits.** A giant halftone numeral behind each stage. *Fits:* the six steps of a con; three red flags.
- **The ledger.** What the victim sees vs what is real, row by row. *Fits:* a fake balance; a "fee" that grows; a refund that never comes.
- **The stamp.** The scam's lever as a physical slam, in orange. *Fits:* PAY 20% FIRST; ACCOUNT FROZEN; NOT REFUNDABLE.
- **The money trail** (object of the chase, from spy-titles). The orange-backed money moves across a pinned board through wallets and mules until it leaves the frame. *Fits:* layering through crypto wallets; gift cards resold; a mule account.
- **Cut-paper silhouettes** (from spy-titles). The victim and the scammer act only in outline: a hand pressing a button, two profiles across a table. *Fits:* the first message; the "mentor"; the hand-off.
- **Redaction.** Black bars print over words and lift one by one. *Fits:* the scammer's real name; the fine print; the real exchange rate.

## 9. Pitfalls of the medium

- **Fonts not loaded before measuring** → caption bars and stamps sized for a fallback font. Load Archivo 900/800/700 with `document.fonts.load` before building; `font-display: block`.
- **Screen-space cut edges crawl** on moving pieces → cut once in local space and cache.
- **Black on black** (a hand over a phone) disappears → paper keyline (cut gap) around the front piece.
- **Clip-path ids are global** → one id per clipped numeral.
- **A dot wipe short of full coverage** shows the cut; max radius ≥ the cell's diagonal.
- **Dots too small** (< 14 px step at 1080p) alias into moiré after encoding.
- **A second colour creeping in** (a red alarm, a green "profit") breaks the brand → the profit chart is ink and grey dots; only the lever is orange.
- **Jokes about victims** break the tone → the apparatus is serious, the victim is never the punchline.
- **The top-right corner** is the badge's; never put HUD, stamps or exhibits there.

## 10. Engine

`frame/index.html` (this style's own frame): `halftone()` with `radial` density fields, `cutPath()` + `roundRect()` (scissor-cut polygons), `stampEl()`, the caption bar, `buildPaper()` + `drawFx()` (paper and grain), `render(t)`; `badge.js` + `logos.js` for the brand badge. Techniques from `$LIB/styles/halftone-dossier/demo/index.html` (halftone, paper, stamp filter, dot wipe `WIPES`, scene scheduling) and `$LIB/styles/spy-titles/` (cut edges, paper shadow, silhouettes; read its `DEMO.md`).

## 11. Variation space

You decide which exhibits, the ledger rows, which silhouettes appear, whether a night scene is needed, the opening and the ending. All far from our style frame:

- Structures: **the victim's timeline** (one exhibit per week of the con); **follow the money** (a single orange object travels the whole film); **two files side by side** (what the victim saw vs what the scammer did).
- Openings: **the first message** (a chat bubble alone on paper, the file drops in after); **the frozen account** (start at the stamp, then rewind); **a map pin** on a scam compound.
- Endings: **the file goes into a drawer of identical files**; **the redacted final page**; **the money leaves the frame** and the board stays empty.
