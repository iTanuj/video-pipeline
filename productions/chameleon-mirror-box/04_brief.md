# Creative brief: "What If You Put a Chameleon Inside a Mirror Box?"
Format 1080x1920, 30 fps, 56 s, Kokoro `af_heart`. Palette `mirror-box`. Code-drawn flat vector only (Remotion + SVG): no AI images, no 3D, no photos. Every frame is a pure function of `useCurrentFrame()`.

## Direction in one line
The box is a colour question: every mirror hands back his own hue one step dimmer, so the film is one ramp — green, yellow, orange, red — climbing on his skin while each wall follows on the same frame.

## Mood
Tight and curious, then grand and a little cruel: a sealed room with one warm thing in it and a rival that never argues back. The last two seconds are the punch — he never meets anything but himself.

## Palette (roles from STYLE_BIBLE §2; new file `render/src/kit/palettes/mirror-box.ts`)
| Role | Hex |
|---|---|
| Ground / ground step 1: mirror plane, also the REVERSE ground / ground step 2: glass edge, double rim, wall slab | `#0F1317` / `#1A2028` / `#2A3340` |
| Light core / mid / edge (the only warm light on a cold ground) / paper / paper shade / ink (lid title slab, gauge face) | `#FFF4D6` / `#FFE7A0` / `#FFC857` / `#FFF4E2` / `#F0DCC0` / `#1A1530` |
| Accent "look here", 3 uses only: swatch leader L03, gauge needle L15+L18, crossed ladder L20 | `#FFC857` |
| Mascot keeper: coat / coat shade, skin / skin shade, ink | `#9A6A55` / `#6F4A3A`, `#E3C3A4` / `#C39E7D`, `#241E1C` |
| Subject ramp c₀: green / yellow / orange / red | `#4F7A55` / `#E5C34A` / `#E8A33D` / `#C6432F` |
| Subject shade = copy c₁ (one bounce) | `#456B4A` / `#C8AB41` / `#CB8F35` / `#AD3B29` |
| Copies c₂ / c₃ / c₄ / c₅ (red only, L23-L24) / flare (brightness one step) green / red / red-copy / subject rim 3 px on the glass-facing edge | `#973424` / `#842E20` / `#74281C` / `#662318`; `#609568` / `#F25239` / `#D34832`; rim `#FFE7A0` |
| Dark submissive `#3E3A24` — **NOT USED**, no line in the ledger asks for it. Alt "world channel": none, the REVERSE reuses `#1A2028` | — |

**Dimming step (C5).** Copy `n` = `round(channel × 0.875ⁿ)` on every channel of the ramp hex. One scalar on all three channels, so the hue never moves: `#C6432F` → `#AD3B29` → `#973424` → `#842E20` → `#74281C` → `#662318`, all red, no tint, no green drift. **Flare step (C29).** `round(channel × 1.22)`, clamp 255: same hue, more value. Hue and brightness are two separate parameters; brightness is never a new hue.

## Typography
Lilita One only (`@remotion/google-fonts` 4.0.540, already a dependency). Hook 180 px "WHAT IF…", then 80 px sub-line: the only text in the film. Wipe in left to right by clip, never a fade; no Nunito kickers, no small-caps tags.

## Mascot: the keeper (`Mascot`, `prop:"none"`, bareheaded, no prop)
Shapes: head disc 96 px, two brow slabs, two eye discs + pupils, one mouth line, coat block (rounded trapezoid), two mitten hands, cream collar bar; no legs below the lid line. Emotion is brows (4 shapes: flat calm, inner-raised worried, peaked shocked, half-lid squint) plus eye size and mouth curve; the body is a held drawing.
Moods: calm L01 L03 L07 L12 · worried L08 L17 L21 · shocked L19 · squint L15 L24. On screen or reacting every ≤ 8 s: L01 seals the lid · L03 at the lid edge · L07 face on the glass, calm bubble · L08 worried bubble · L12 recedes behind the plane · L15 silhouette outside the far rim · L17 over the lid · L19 shocked bubble · L21 worried bubble · L24 clicks off. Worst gap 7.3 s (L08 → L12). He is desaturated on purpose (concept `character`): second-brightest by VALUE, never by saturation, so the ramp stays the only saturated thing in frame.

## How each subject is drawn (one shade step, three distinct silhouettes)
Chameleon: casque wedge, arched back quad, belly line, four two-toed mitten feet, tail as a three-turn spiral, one turret eye on the near side, gular patch, dorsal crest (9 triangles), one flank band. Base = the ramp hex; shade crescent = the `c₁` hex, offset 8 px up-left and clipped (`Shaded`). Keeper: head disc + coat block + mittens, no legs. Copy: the SAME `<g>`, never a second drawing — `<use>` with `scale` and `fill: cₙ`, one pose, so every copy's tail angle and crest count match his exactly. Thumbnail test: casque wedge + spiral tail = chameleon; disc head + coat block = keeper. OUT diagrams (L16, L20) reuse the chameleon path with no crest and no flank band.

## POV vs REVERSE
| Rule | POV (L01-L11, L17, L19, L21) | REVERSE:the copy (L13-L15, L18, L22) |
|---|---|---|
| Camera | above the lid, looking down into the box | inside the glass, looking out at him |
| Ground | `#0F1317`, plane `#1A2028` | `#1A2028`: you stand on the plane, the box is behind you |
| Orientation | true | x-flipped: his tail and casque mirror; the lid and the keeper sit BEHIND him |
| Distance | box height 0.55-1.15 of frame | ~2d, so he reads at about half size |
| Values | ramp hex at its step; copy `c₁` | identical: the copy is still exactly one bounce. The reverse is a PLACE, not a second exposure, so no per-frame value shift, and the near copy stays one notch dimmer than him at every moment, L18's gauges included |
| The keeper | full face, clay coat | backlit silhouette at the far rim, no face detail, no bubble |

## Vision table (what the camera shows; no claim about chameleon eyes)
| View | Colour matrix | Hues besides ground | Why |
|---|---|---|---|
| HOOK L01 | identity | 1, green arrives at 0.35 s | the premise object must read in 0.5 s |
| POV | identity, true RGB | 1 ramp hue + cream | one saturated thing in a cold room |
| REVERSE | identity in RGB; the x-flip is geometry, not a filter | 1 ramp hue + cream + keeper clay | a matrix would shift the copies' hue and make "All red." false (W7) |
| OUT L04 L05 L16 L20 | identity, silhouettes at `c₀` and `c₁` | 1 | the diagram carries the logic, the animal carries the colour |

C36 (independent eye fields) is unchecked and stays out of the film: nothing here shows how a chameleon sees, only positions, sizes and values.

## Windows, camera and captions (one row per line; every window differs from its neighbours)
| Line | Window shape, size, position | View | Camera | Caption |
|---|---|---|---|---|
| L01 | full-bleed tilted tile 0-1080 × 250-1560, tilt −8°, lid slab drops onto it | HOOK | locked | none |
| L02 | none: full-bleed top-down, four walls, box height 0.55 | POV | push 1.00→1.06 | low |
| L03 | wide rrect 60-1020 × 500-1260, double rim | POV close | hold | low |
| L04 | vertical hard split at x = 540, no rim | OUT | locked | low |
| L05 | diagonal split (60,1500)→(1020,420), no rim | OUT | punch +3 px on landing | low |
| L06 | circle r 300 at (330,780), double rim | POV macro | push 1.00→1.12 | low |
| L07 | full-bleed top-down + keeper bubble 220 px at (860,330) | POV | locked | low |
| L08 | tall ellipse at (790,880), rx 240 ry 640 | POV | push 1.06→1.10 | low |
| L09 | rrect 60-640 × 620-1400, left-anchored | POV | slide 40 px right | low |
| L10 | circle r 240 at (820,700) | POV | locked | low |
| L11 | rrect band 60-1020 × 900-1500 + arc r 120 at (860,1230) | POV | hold | low |
| L12 | full-bleed, glass rim closes then opens past camera | PUSH | zoom 1.0→2.4 through the glass | low |
| L13 | portrait rrect 90-990 × 420-1500, double rim | REV | hold 1.00 | high |
| L14 | circle r 200 at (700,900) | REV | push 1.00→1.35 | low |
| L15 | vertical split x = 560: gauges left, flank right | REV | hold | low |
| L16 | diagram plate 120-960 × 520-1400, no rim | OUT | locked | low |
| L17 | none: full-bleed top-down, box height 0.80 | POV wide | push 1.00→1.08 | low |
| L18 | low ellipse at (700,1200), rx 260 ry 300 | REV | push 1.00→1.30 | low |
| L19 | diagonal split through the glass, two panels, double rim | POV | locked | low |
| L20 | plate 60-1020 × 560-1360, horizontal band split at y = 960 | OUT | locked | low |
| L21 | none: full-bleed top-down, box height 1.00, ring highlight r 300 | POV | subject 0.62→0.34 over 2 s | low |
| L22 | narrow tall rrect 300-780 × 300-1560 | REV | push 1.00→1.40 | low |
| L23 | plate 60-1020 × 480-1480, no rim | OTHER | pull 1.00→0.90 | low |
| L24 | none: full-bleed top-down, box height 1.15, 3 frames to black | OTHER | locked | low |

## Camera
All moves frame-driven and `easeInOut`: the pushes above, one pull-away at L21 (0.62→0.34 over ≥ 2 s), one through-glass zoom at L12, one 3 px punch at L05. Nothing leaves the middle 70% or enters the caption band; no shake, no whip. Idle life instead: flank breath `sin(0.09f)*3 px`, tail `sin(0.16f)*5°`, crest flick, turret tremor ±3.5 px, receding copies breathing on staggered phases so no two copies move together.

## Transition grammar
Hard cut on the spoken beat for POV↔OUT and POV↔REV, with a `click` pop. The one authored move is L12: the glass edge grows into a rim that swallows the frame (5 frames of `#FFE7A0` at 88 %), hard cut, L13 opens inside the glass with the copy already standing. Colour changes are hue→hue on a hard frame: never a warm→cool crossfade, never a fade to black. Loop: L24 holds 1.0 s, the keeper clicks off, 3 frames to black, black ≤ 0.4 s, then L01's lid slam lands on that same black.

## Sound and music
Sections (approximate; the timeline re-reads them from the voice): 0.0-13.0 one 42 Hz pulse and glass hum, no melody · 13.0-25.0 a two-note marimba cell, one note per wall copy · 25.0-31.5 all music out at the push, muffled thump only · 31.5-41.6 low strings, one step per gauge notch · 41.6-47.2 swell, then cut to silence on "cannot" · 47.2-54.2 held pad, one note, no melody · 54.2-56.0 click-off, black, silence.
| Cue type | Fires at |
|---|---|
| Lid slam (thud + sting) / glass ignite (click + sheen) | L01, ignite at 0.35 s |
| Low pulse 42/84 Hz, runs the whole film | L01-L24 |
| Skin shimmer, one pitch per ramp step (4 pitches) | green L06, yellow L08, orange L09, red L10 |
| Arrow tick / return tick a semitone lower / copy bloom, 3 voices at 0 ms | L04 / L05 / L07 |
| Band slide gliss / arc tick ×3, slowing | L08-L10 / L11 |
| Glass whoosh + muffled thump / gauge tick + needle settle | L12 / L15, L18 |
| Split clack, both panels on the same frame / held tone, cut dead | L19 / L19-L22 |
| Scratch cross-out / air sweep on the pull-back | L20 / L21 |
| Delay taps, gain ×0.875 per tap / click-off | L24 / L24 |

## Text rules
Only text: the hook title at L01, "WHAT IF…" 180 px then "YOU PUT A CHAMELEON INSIDE A MIRROR BOX?" at 80 px on two lines, right edge ≤ 940 px, on the cream lid slab. No digits, no Latin names, no citations, no labels on the swatch, the gauges or the diagrams (gauges are a bar and a needle only). Captions are the script words at 82 px, one yellow at a time.

## Dependencies
None. Lilita One via `@remotion/google-fonts` 4.0.540 and the Remotion CLI are installed; SFX come from `assets/sfx` (CC0) plus the synthesised cues above. No new npm packages, no new engine.

## New cast art for stage 6
| Piece | Shape list a coder can draw |
|---|---|
| `ChameleonRig` | casque wedge, arched back quad, belly line, 4 two-toed mitten feet, tail spiral (3-turn arc), turret eye disc + pupil, gular patch, dorsal crest (9 triangles), flank band. Props: `hue` 0-3, `bright` 0-1, `tailCurl` 0-1, `headYaw` −12..12 |
| `TurretEye` / `MirrorPlane` / `BoxTop` | eye: socket disc, iris disc, pupil disc, lid sliver at −22°, independent `az`, L14+L22 only. Plane: one quad, two rim lines `#2A3340`, three corner ticks, fill `#1A2028`, `copyTone`. Box: outer rrect, four wall slabs, graphite floor, lid frame, `open` 0-1 |
| `CopyFan` / `Gauge` | fan: `<use>` of the rig, `sₙ = 0.86ⁿ`, offset `2d·n` along the wall normal, fill `cₙ`, cap 5. Gauge: paper rrect face, ink rail, needle `#FFC857`, no numerals; `value` 0-1, `pinned` |

## Known risks
- The keeper is deliberately desaturated, which bends STYLE_BIBLE §2 "the mascot is the most saturated object". He must stay second-brightest by VALUE; if a frame reads flat, raise his value, never his saturation.
- `c₅` (`#662218`) sits close to the ground in value. Cap the receding fan at 5 copies and hold the step past `c₃`, or the far copies read as holes.
- 0.875 is the modelled C5 figure (M confidence), not a measurement, and is used as a stated stand-in. No line speaks a percentage, so no frame may show one either.
- Four full-bleed top-down frames (L02, L17, L21, L24) risk reading as one composition. Box height differs per row (0.55 / 0.80 / 1.00 / 1.15) and each carries a different overlay (swatch / keeper / ring / copies).
- Frame-locked copies are real work: every copy must be a `<use>` of one `<g>` on the same frame, or one frame of lag kills "same instant".
