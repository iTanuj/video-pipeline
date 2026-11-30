# TEMPLATE & KIT CATALOG (render/src)

Timeline scene = `{id, template, start, end, props, caption?, qa?}`; `Short.tsx` mounts `templates[template]` with `sceneId` + `props` inside a `<Sequence>`. All coordinates are 1080x1920 scene px; times in props are SCENE-LOCAL seconds. T = topic-specific, R = reusable as-is, G = reusable after refactor (see COMPONENT_DESIGN_GUIDE).

## Templates (`render/src/templates`, registry `index.ts`)
| Template | Purpose | Props (type = default) | Use when | Class |
|---|---|---|---|---|
| `hook_closeup` (was `lens_closeup`) | HOOK: premise object igniting, title on screen | `hero?:HookHero` ("flashlight" \| "sign" \| "mirror_tile" \| any ReactNode), `igniteAt:number=0.35`, `mood:[DiverMood,DiverMood]`, `center:[x,y]=[590,1130]`, `radius:number=290`, `title:string[]` (3 lines), `titleHold:number=2.0`, `tilt:number=-13` | first scene of every video | R (pluggable hero object) |
| `pov_beam` | first-person lit cone + particles | `mode:"white"|"red"`, `filterOffAt?`, `lens:[x,y]=[620,1240]`, `aim:[a,b]` or `aimKeys:[[sec,deg]]`, `spread=17`, `range=1250`, `snowCount=120`, `snowSeed`, `snowSpeed=26`, `zoom:[a,b]` or `zoomKeys`, `zoomAbout`, `macro:{dist,r,driftPerSecond,spin,sink}`, `label`, `readout:{unit,from,to,over}`, `eyes:PovEye[]`, `tremor=2`, `blinkIn=false` (do not use) | any "you with a light in a dark world" shot | G |
| `wide_diver` | establishing: tiny mascot + cone in a huge frame | `readout?:string`, `scale:[a,b]=[0.62,0.3]`, `mood`, `at:[x,y]` | loneliness beat | G |
| `flip_transition` | POV -> viewer's eye (eye-in-profile, pupil push, black) | `eye:[x,y]=[540,900]` | the first flip, once | G (fish skin) |
| `through_their_eyes` (was `creature_view`) | "reverse shot" through an animal's eyes; one preset per `preset` from the topic's cast registry | `preset:string`, `topic?` (defaults to active palette), `text?`, `startleAt`, `flashAt`, `blinkAt`, `snapAt`, `reaction:{mood,at,dur,x,y,size?}` | audience scenes | R (per-topic cast data in `kit/cast/<topic>/`) |
| `diver_moment` | mascot big, reacts, applies the red filter | `mood`, `moods:[[mood,sec]]`, `filterAt=0.6`, `scale=1.4`, `at:[x,y]` | "you try something" | G |
| `eyes_reveal` | pull-back from one eye to a crowd around the mascot | `zoomFrom=6.5`, `pullSeconds=1.6`, `mood:[a,b]`, `rings=4`, `seed` | the reveal | R-ish |
| `end_card` | review card + mascot + click-off | `stars=1`, `headline="Too bright."`, `headlineAt=1.5`, `offAt?`, `mood` | the button | G (punchline card) |
| `placeholder` | debug card | `label?` | never in final | R |

### `chameleon-mirror-box` templates (video #2)
All eight read the `mirror-box` palette via `useTokens()` and draw the 6a cast pieces; none of them redraws a chameleon, a copy, a gauge or a box. Times are scene-local seconds. Unknown props fall back to defaults (every prop has one), so a missing field never crashes a render.

| Template | Purpose | Props (type = default) | Use when | Class |
|---|---|---|---|---|
| `box_topdown` | top-down POV into the box: graphite floor between four mirror walls, animal small in the middle, one optional overlay | `hue=0`, `bright=0`, `copies=0` (0-5), `boxHeight=0.55`, `overlay:"swatch"\|"copies"\|"ring"\|"none"="none"`, `overlayAt=0`, `keeper:"none"\|"lid"\|"over"\|"off"`, `keeperMood="calm"`, `scale:[a,b]=[1,1]`, `pullAt=0`, `zoom:[a,b]=[1,1]`, `offAt=1.2` | the box seen from above, and the pull-back crowd beats | T |
| `chameleon_flank` | close-up family: one flank inside a chosen window shape, optional colour ruler, optional undigitised minute arc | `hueFrom=0`, `hue=0`, `hueAt=0`, `hueSteps:[{at,from,to}]=[]`, `window:"rrect_wide"\|"circle_macro"\|"ellipse_tall"\|"rrect_left"\|"circle_small"\|"band_arc"="rrect_wide"`, `ruler=false`, `arc=false`, `arcAt=0`, `swatchFlip=0`, `keeper:"none"\|"edge"\|"bubble"`, `keeperMood="calm"`, `zoom:[a,b]=[1,1]`, `slide=0` (px) | any hue change told on the body itself | T |
| `mirror_split` | hard split plate: one side empty mirror plane, the other the animal; one arrow leaves his skin and returns one step weaker | `split:"vertical"\|"diagonal"\|"diagonal_glass"="vertical"`, `left:"wall"\|"near"="wall"`, `hue=0`, `bright=0`, `copyStep=1`, `arrowAt=number\|null=null`, `flare:number\|null=null`, `gaugePinned=false`, `keeper:"none"\|"bubble"`, `keeperMood="calm"`, `punch=0` (px one-frame kick) | "the wall has no colour to lend" / "one step weaker" / "he cannot drive his rival away" | T |
| `copy_fan` | n instances of the one rig, each `copyScale(n)` smaller on the wall normal and one bounce dimmer | `hue=0`, `bright=0`, `copies=3`, `bloomAt=0`, `recede=false`, `pull:[a,b]=[1,1]`, `keeper:"none"\|"bubble"`, `keeperMood="calm"` | "the box reads as a crowd", "copies behind copies" | T |
| `glass_push` | the camera pushes through the mirror plane; the glass rim grows and swallows the frame at `rimAt`, cut lands on the reverse side | `from=1.0`, `to=2.4`, `hue=3`, `rimAt=0`, `keeper:"recede"\|"none"="recede"` | the one transition into the mirror | T |
| `reverse_view` | REVERSE side: you stand on the mirror looking out at him; tail/casque x-flipped, he reads about half size, keeper is a backlit silhouette; four motifs share one plate | `motif:"copy_pair"\|"copy_eye"\|"gauge"\|"wall_push"="copy_pair"`, `window:"rrect_portrait"\|"circle"\|"ellipse_low"\|"rrect_narrow"="rrect_portrait"`, `hue=3`, `bright=0`, `copyStep=1`, `gaugeFrom=0`, `gaugeTo=0`, `riseAt=0`, `zoom:[a,b]=[1,1]`, `keeper:"none"\|"silhouette"` | every shot taken from inside the glass | T |
| `gauge_pair` | two gauges on one bench beside the flank, no numerals: hue gauge pinned and still, brightness gauge climbing its own channel | `hue=3`, `bright=0`, `huePinned=1`, `brightFrom=0`, `brightTo=1`, `raiseAt=0`, `keeper:"none"\|"silhouette"` | "brightness runs on its own channel", and the copy landing one notch under him | T |
| `diagram_plate` | flat plate outside the box: two silhouettes on two ranks with the brighter one stepping forward, or one lizard facing its copy with a crossed-out rank ladder | `kind:"contest"\|"ladder"="contest"`, `hue=3`, `band:"none"\|"horizontal"="none"`, `stepAt:number\|null=null`, `crossAt:number\|null=null` | the two cut-aways to other lizards | T |

### `hook_closeup` heroes
`hero` is a union of built-ins or any ReactNode. `"flashlight"` (default, unchanged since the pilot) is the lit disc + holder silhouette. `"sign"` is the held placard. `"mirror_tile"` (video #2, S01) is a tilted full-bleed mirror tile: `MirrorPlane`-backed quad at `center`, a cream lid slab that drops from above on frame 0 to `y0-74`, the tile igniting at `igniteAt` (a `c.beamMid` wash), and a green flank (`ChameleonRig`, hue 0) sliding in from off-frame and settling centred on the tile by frame ~21 (a 46-frame `easeInOut` plus a slow 10px sine drift), with a lit seam line that fades behind him. Two sheen diagonals + corner ticks keep it reading as glass. The title block drops 70px for this hero only, so the 180px "WHAT IF…" clears the cream lid slab; the flashlight branch is untouched. All motion is a function of `frame`; nothing is hard-coded to story beats.

### `through_their_eyes` presets (cast registry)
Presets live in `kit/cast/<topic>/presets.tsx` (`CastTopicPresets`), selected by `topic` (default: active palette). `deep-sea` ships: `sparks` (S06 window low, bursts + jelly/lanternfish/squid), `star_grows` (window blows open, blue sun), `fish_flee`, `grenadier` (ellipse window, blink + fin flick), `shrimp_swarm` (full-bleed, scuttle, recoil, flare), `shrimp_vision` (glow map; dazzle on `flashAt`), `ghost_beam` (rrect window; invisible cone + dashed outline), `loosejaw_reveal`, `loosejaw_dual` (diagonal split blue/red Vision), `loosejaw_strike` (jaw anticipation, snap at `snapAt`). A preset is `render(env: CastEnv)` + optional `tremor`; beats/vision/window stay in preset code, timing stays in props.

## Kit (`render/src/kit`)
| Component | Props (key ones) | Notes | Class |
|---|---|---|---|
| `tokens.ts` | `color.*`, `font.*`, `safe`, `captionBand` | the palette/typography source | G (palette per topic) |
| `util.ts` | `rnd, prog, keys, lerp, polar, sectorPath, easeOut/Pop/InOut, cleanId` | pure helpers | R |
| `Stage` | `bg, grain, shake:[x,y]`, children; `camera(z,ox,oy,tx,ty)` | 1080x1920 SVG + static grain | R |
| `Shaded` | `d, base, shade, dx, dy` | one-shade-step fill | R |
| `Grain` | `opacity` | static noise | R |
| `Label` | `text, x, y, size, color, anchor, progress, tag, leaderTo` | wipe-in text | R |
| `Captions` | `lines:TimelineCaption[], scenes` | zones, spoken word yellow, `emph` | R |
| `Beam` | `x,y,aim,spread,range,mode:"white"|"red",intensity,ghost` + `beamOuterPath` | stepped cone + lens bloom | R |
| `MarineSnow` | `seed,count,speed,litPath,lit,dim,highlight` | drifting particles lit inside the cone | G (particle field) |
| `RaggedFlake` | `x,y,r,rotate,seed,lit` | big marine-snow clump | T |
| `PovHand` | `x,y,aim,filter,shake` | gloved hand + torch from below | G |
| `Mascot` (was `Diver`) | `x,y,scale,mood:DiverMood,look,blink,holdLight,lamp, outfit?:MascotOutfit, prop?:MascotProp`; `mascotLens()` / `diverLens()` | the mascot; moods calm/worried/shocked/sheepish/smug/squint/offended; `outfit` = suit colours, `helmet:null` bareheaded, `accessory` badge/compass/radio; `prop` = flashlight (default) \| sign \| none \| custom React node | R |
| `palette` system | `kit/palettes/<topic>.ts`, `PaletteProvider palette=<topic>`, `useTokens()` | per-topic colours; `timeline.palette` picks one, default "deep-sea"; kit components read `useTokens()`, chrome reads legacy `tokens` | R |
| `ReactionBubble` | `x,y,size=250,mood,at,dur=1,tail` | mascot cut-in | R |
| `Creatures` | `Fangtooth, Lanternfish, Grenadier, Loosejaw, VentShrimp, Chimney, Crustacean, EyePair, Jelly, Squid` | each `{x,y,scale,flip,lit,...}` | T |
| `FlashlightDisc` | `x,y,r,rays,arm,spin,level` | the premise object head-on + holder silhouette | G |
| `Vision` | `kind:"none"|"blue"|"red", children` | colour-matrix "ways of seeing" | R (add kinds) |
| `Window` | `shape:{circle|ellipse|rrect|full}, ground, rim, open, children, foreground` | the viewer's frame | R |
| `GlowMap` | `blobs:[{x,y,rx,ry,rot,weight}], level` | "vision with no picture" contours | R |
| `palettes/mirror-box` | `mirrorBox: PaletteColors`, name `"mirror-box"` | topic palette for `chameleon-mirror-box`; same keys as deep-sea (ground/trench/abyss, beamCore/beamMid/sun, cardPaper/cardShade/cardInk, keeper coat+skin+ink, ramp not in palette — see `cast/chameleon/ramp`) | G |
| `cast/chameleon/ramp` | `RAMP, rampColor(hue), copyColor(hex,n), flareColor(hex), copyScale(n), copyOffset(d,n), mixColor, bodyColor(hue,bright,copyIndex)` | pure, no imports; hue 0..3 across green→yellow→orange→red, copy k at `0.875**k` per channel, flare `*1.22` clamped | G |
| `ChameleonRig` | `x,y,scale=1,hue=0,bright=0,tailCurl=0.6,headYaw=0,flip=false,copyIndex=0,idle=true,showCrest=true,showFlankBand=true` | the chameleon: casque wedge, arched back, belly line, 4 two-toed feet, 3-turn spiral tail, 9-triangle crest, one flank band, `TurretEye`; single `<g>`, copy = same rig with `copyIndex` colour only | R |
| `TurretEye` | `x,y,r=20,az=0,lid=0` (+colour overrides) | socket / iris / pupil / lid sliver; `az` aims the pupil | R |
| `CopyFan` | `x,y,hue,bright,copies=3,d=300,recede=1,pull=0,maxCopies=5` | n instances of one `ChameleonRig` along the wall normal, same frame/pose, `copyScale(k)` + `copyOffset(d,k)` + `copyColor(..,k)`; capped at 5 | R |
| `MirrorPlane` | `x,y,w,h,orient:"v"\|"h",rim=true,copyTone=1` | one quad fill + two rim lines + three corner ticks; deliberately empty | R |
| `BoxTop` | `x,y,w,h,open=0,lidTitle?:string[]` | outer rrect, four wall slabs, graphite floor, cream lid frame with optional title; `open` 0..1 lifts the lid away | R |
| `Gauge` | `x,y,w=120,h=520,value=0,pinned=false,color,tick?` | paper face, ink rail, accent needle; `value` 0..1; **never renders numerals** | R |
| `ChameleonKit` | composition `ChameleonKit` (1080x1920, 60f, `palette="mirror-box"`) | visual catalogue: rig at hue 0-3, `CopyFan` x4, `MirrorPlane`, `Gauge` 0.3/0.9/pinned, `BoxTop` sealed+open, `TurretEye` variants | T |

### chameleon cast (`render/src/kit/cast/chameleon`)
Built in job 6a, used by every video #2 template. Pure SVG, no new dependency.

| Piece | Props / exports | Notes |
|---|---|---|
| `ramp.ts` | `RAMP, DIM=0.875, FLARE=1.22, rampColor(h), copyColor(hex,n), flareColor(hex), copyScale(n), copyOffset(d,n), mixColor, bodyColor(hue,bright,copyIndex)` | dependency-free colour law: hue 0 green → 1 yellow → 2 orange → 3 red; copy n is `0.875**n` per channel (hue never moves); flare `*1.22` clamped. `scripts/check_ramp.mjs` asserts it. |
| `ChameleonRig` | `x,y,scale=1,hue=0,bright=0,tailCurl=0.6,headYaw=0,flip=false,copyIndex=0,idle=true,showCrest=true,showFlankBand=true`; exports `RIG_BOUNDS`, `RIG_CX=-122.5`, `RIG_W=875` | the animal. Casque wedge, arched back, belly line, four two-toed feet, 3-turn spiral tail, 9-triangle crest, one flank band, `TurretEye`. Single `<g>`, no internal group transforms. Idle is a pure function of `frame`, so copies never disagree. Origin is not the visual centre — use `rigX(centreX, scale)` from `scene.tsx`. |
| `TurretEye` | `x,y,r=20,az=0,lid=0` (+ socket/iris/pupil/lid colour overrides) | the independently rotating eye; `az` aims the pupil, `lid` drops a lid sliver. |
| `CopyFan` | `x,y,hue,bright=0,copies=3,d=300,recede=1,pull=0,maxCopies=5,scale=1,tailCurl=0.6,headYaw=0` | n instances of one rig along the wall normal, same frame and pose, `copyScale(k)` + `copyOffset(d,k)` + `copyColor(..,k)`; capped at 5 for the C5 dark-on-dark risk. |
| `MirrorPlane` | `x,y,w,h,orient:"v"\|"h"=v,rim=true,copyTone:1\|2=1` | one quad fill, two rim lines, three corner ticks. Deliberately empty — a mirror holds no picture of its own. |
| `BoxTop` | `x,y,w,h,open=0,lidTitle?:string[]` | centre-based box: four wall slabs (`Shaded`), graphite floor, cream lid frame lifted `open` 0..1. Pass `open=1` unless the lid must cover the floor. |
| `Gauge` | `x,y,w=120,h=520,value=0,pinned=false,color,tick?` | paper face + ink rail + accent needle, **never numerals**. `pinned` forces the needle to full travel. |
| `scene.tsx` | `hueNow(t,from,to,at,steps)`, `WINDOWS`, `windowOf(name)`, `rigX(cx,scale)`, `KeeperFace`, `KeeperSilhouette`, `Swatch` | the shared furniture the eight templates stand on: hard-cut hue stepping (no blending, ever), the ten window shapes from the brief's windows table, the keeper as a bareheaded desaturated `Mascot` face (`prop:"none"`, `helmet:null`), the backlit reverse-side bust, and the flat silver swatch that flips to his hue. |

### Dependencies

No new npm dependency was added for the chameleon kit: everything is plain SVG + the
existing `Shaded`/`useTokens`/`util` helpers, and `scripts/check_ramp.mjs` runs on Node's
built-in type stripping (`node --experimental-strip-types`).
