# 06 — Components needed (video #2, `chameleon-mirror-box`)

What the storyboard asked for, what was built, and where the limits are. Code lives in
`render/src/templates/` (+ `render/src/kit/cast/chameleon/`); nothing is drawn twice — every
template stands on the 6a cast pieces.

- 8 templates in `render/src/templates/`, registered in `templates/index.ts` under the
  snake_case names below.
- 1 additive change to an existing template: `hook_closeup` gains the `"mirror_tile"` hero.
- 1 new shared file: `render/src/kit/cast/chameleon/scene.tsx` (hue law, window shapes,
  keeper face/silhouette, swatch) — furniture, not a template.

All times are **scene-local seconds** taken from props; not one frame constant is hard-coded to
a story beat. Every prop has a default, so a scene that omits a field still renders.

## Templates

### 1. `box_topdown` — scenes S02, S15, S19, S22
Props: `hue=0`, `bright=0`, `copies=0`, `boxHeight=0.55`, `overlay:"swatch"|"copies"|"ring"|"none"="none"`,
`overlayAt=0`, `keeper:"none"|"lid"|"over"|"off"="none"`, `keeperMood="calm"`, `scale:[a,b]=[1,1]`,
`pullAt=0`, `zoom:[a,b]=[1,1]`, `offAt=1.2`.
Top-down POV: `BoxTop` (lid lifted), him at the floor centre, up to five copies on fixed wall
slots, one overlay (silver swatch / wall copies already placed / target ring), keeper as a face
on the lid or a `ReactionBubble`, `off` fades the keeper out at `offAt`.
Used for: the sealed box (S02), the box with copies that do not flare (S15), the pull-back ring
framing (S19, `scale 0.62→0.34`), and the full box at the end (S22, `boxHeight 1.15`, keeper off).
Four top-down frames are differentiated by `boxHeight` (0.55 / 0.8 / 1.0 / 1.15) + overlay.

### 2. `chameleon_flank` — scenes S03, S06, S08, S09, S10
Props: `hueFrom=0`, `hue=0`, `hueAt=0`, `hueSteps:[{at,from,to}]=[]`, `window` (6 shapes),
`ruler=false`, `arc=false`, `arcAt=0`, `swatchFlip=0`, `keeper:"none"|"edge"|"bubble"`,
`keeperMood`, `zoom:[a,b]=[1,1]`, `slide=0`.
The colour-change family: one flank inside one window, hue cut hard at `hueAt` (no blending,
ever) or stepped through `hueSteps`, an optional paper colour-ruler card whose cursor sits on
his band and the wall band one bounce behind, an optional undigitised minute arc, and the silver
swatch that flips toward his hue by `swatchFlip`.
Used for: stay-green (S03, swatch 28% flipped), skin patches flaring (S06), up to yellow (S08),
yellow→orange→red stepped (S09), one short arc that stops (S10).

### 3. `mirror_split` — scenes S04, S05, S17
Props: `split:"vertical"|"diagonal"|"diagonal_glass"`, `left:"wall"|"near"`, `hue`, `bright`,
`copyStep=1`, `arrowAt:number|null`, `flare:number|null`, `gaugePinned=false`,
`keeper:"none"|"bubble"`, `keeperMood`, `punch=0`.
Two-panel plate: an empty mirror plane on one side, the animal on the other, one arrow that
leaves his skin, bends off the glass and lands one bounce dimmer on a drawn ground rule; the
copy is drawn only when `flare` is set; a pinned gauge can sit in the top corner of the empty
panel. `punch` adds a one-frame 3px kick on the split itself.
Used for: the wall has nothing to reflect (S04), the bent arrow (S05), the hard split through
glass with both panels flaring and a corner gauge (S17).

### 4. `copy_fan` — scenes S07, S21
Props: `hue`, `bright`, `copies=3`, `bloomAt=0`, `recede=false`, `pull:[a,b]=[1,1]`,
`keeper:"none"|"bubble"`, `keeperMood`.
n copies of the one rig, each `copyScale(n)` smaller and `copyColor(..,n)` dimmer, on staggered
idle phases so no two breath together. `bloomAt` pops them in outward from him; `recede` makes
them shrink away while he stays.
Used for: three walls holding copies (S07, absolute slot table so nothing overlaps), copies
receding toward every corner (S21, five of them).

### 5. `glass_push` — scene S11
Props: `from=1.0`, `to=2.4`, `hue=3`, `rimAt=0`, `keeper:"recede"|"none"="recede"`.
The one transition into the mirror: camera zooms `from→to`, a `c.tide` iris with a 12px
`c.beamCore` lip closes to a slot at `rimAt`, then the slot opens past the camera and the frame
lands red-side. The keeper stands on a far ledge and recedes (scale and position) as the iris
shuts.
Used for: the push through the glass into the reverse side (S11).

### 6. `reverse_view` — scenes S12, S16, S20
Props: `motif:"copy_pair"|"copy_eye"|"gauge"|"wall_push"`, `window` (4 shapes), `hue`, `bright`,
`copyStep=1`, `gaugeFrom`, `gaugeTo`, `riseAt=0`, `zoom:[a,b]=[1,1]`,
`keeper:"none"|"silhouette"`.
The REVERSE side: he is x-flipped, at about twice the distance so he is the **smallest** animal
in frame (s=0.3), while the near copy on the far wall is the biggest and exactly one bounce
dimmer; the keeper is a backlit `KeeperSilhouette` on the far rim (no face, no bubble). Gauge
motif: one shelf line, two tall gauges, his needle exactly one notch above the copy's.
Rim-crop guard: when the zoom would push the window rim into a caption band, the plate is
drawn full-bleed instead, so no rim can ever cross text.
Used for: him and his copy on the same instant (S12), the copy's gauge landing under his (S16),
the wall pushing in (S20).

### 7. `gauge_pair` — scene S13
Props: `hue`, `bright`, `huePinned=1`, `brightFrom`, `brightTo`, `raiseAt=0`,
`keeper:"none"|"silhouette"`.
Two gauges on one shelf beside the flank: the hue gauge pinned and still, the brightness gauge
climbing its own channel from `brightFrom` to `brightTo` over 20 frames from `raiseAt`, the
animal's own brightness following the higher of the two so the gauge and the body never
disagree. No numerals, ever.
Used for: brightness runs on a channel hue does not (S13).

### 8. `diagram_plate` — scenes S14, S18
Props: `kind:"contest"|"ladder"`, `hue`, `band:"none"|"horizontal"`, `stepAt:number|null`,
`crossAt:number|null`.
Flat plate outside the box, no rim. `contest`: him and his copy nose-to-nose on ONE full-width
floor with a clear gap, him carrying `bright` so the brighter one reads as the one who stepped
forward. `ladder`: two rails + six rungs standing between them, crossed out with a single gold
`c.sun` X that draws outward from the bottom corners at `crossAt`.
Used for: the two males facing off (S14), the crossed-out rank ladder (S18).

### Additive: `hook_closeup` hero `"mirror_tile"` — scene S01
Props on top of `hook_closeup`: `center:[cx,cy]`, `radius`, `tilt`, `igniteAt`, `mood`, `title`,
`titleHold`. A `MirrorPlane`-backed tilted quad, a cream lid slab dropping on frame 0, a
`c.beamMid` ignition wash at `igniteAt`, and a green flank (`ChameleonRig` hue 0) sliding in and
settling centred by frame ~21, with a lit seam that fades behind him. The title block drops 70px
for this hero only so the 180px "WHAT IF…" clears the lid slab. **The `"flashlight"` branch is
untouched** — `scripts/regress.mjs` still reports SSIM 1.000 on all 19 pilot scenes.

## Shared pieces used (built in 6a, not redrawn here)
`ChameleonRig`, `TurretEye`, `CopyFan` (kit), `MirrorPlane`, `BoxTop`, `Gauge`, `ramp.ts`
(colour law), plus `scene.tsx` written this stage:
`hueNow(t,from,to,at,steps)` hard-cut hue stepping, `WINDOWS`/`windowOf(name)` (the brief's
windows table; `rrect_left` and `band_arc` re-sized so no window bottom lands in the low caption
band), `rigX(cx,scale)` (rig origin is not its visual centre), `KeeperFace` (bareheaded
desaturated `Mascot`), `KeeperSilhouette` (backlit bust for REVERSE), `Swatch` (silver → hue).

## Truth-to-narration checks (W7), verified on the stills
- Hue per line follows `state.hue`: green S01–S08, yellow→red stepped in S09, red S10–S22.
- Every copy is the SAME hue as him, one `copyColor` step dimmer; the near copy is never
  brighter (S12 near copy is bigger but dimmer; S16 copy's needle sits one notch under his;
  S13's copy never exceeds him).
- REVERSE draws him smaller than the copies and x-flipped (s 0.3 vs copies at s·1.5).
- S21/S22 deep copies stay pure red — `copyColor` only dims, it never shifts hue.
- Caption bands stay clear: nothing below y≈1360 on a low-caption scene, nothing between
  y≈180–390 on a high-caption scene.

## Known limits
- `S02` still catches the swatch overlay just before it lands: `overlayAt` is scene-local 2.43s,
  so the swatch appears ~9 frames after the storyboard's `still_at`. Behaviour is correct, the
  still is only early. S02 therefore reads sparse in the still sheet.
- `S17` (`mirror_split`, `diagonal_glass`): the full-frame glass seam passes through the caption
  band (it crosses the gap between "rival" and "away" at y≈1470). The caption draws on top and
  stays legible; pushing the seam out of the band would break the shot's geometry, so it is
  documented, not fixed.
- `S17` keeper bubble with mood `shocked`: the shared `Mascot` brow slabs merge into one dark bar
  over the eyes at 220px. That is existing shared mascot behaviour, not introduced here, and it
  was left alone to avoid changing the pilot.
- `S04`/`S05`: the storyboard default for `arrowAt` is `null` but the resolved timeline passes
  1.03 / 1.61, so the arrow is on screen in both — intended by the brief ("the arrow bends off
  the plane").
- `glass_push` still frame (`S11`) lands after the iris has already opened past the camera, so
  the still shows the red flank with no rim; the rim is visible in motion. One reflection seam
  line stays at y≈1700 as the plane's far edge.
- No new npm dependency was added; everything is plain SVG with the existing `Shaded`,
  `useTokens()` and `util` helpers.
