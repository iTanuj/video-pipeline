# Soft Toy 3D (wi-softtoy) · Style Prompt

Made from a blank page; techniques from Exploded Teardown (teardown) in Lemo-Opuscar.
Default size: 1080×1920 (vertical Shorts, lane `whatif-science`).

> A soft 3D toy cartoon in code: a round, squashy "you" figure made of capsules and spheres lives the premise in a small, saturated world, lit by a warm key and a cool rim, with soft contact shadows, gentle bloom and a slight depth of field. A white leader with a red dot lands on the exact body part being explained.
> References (grammar only): vinyl designer toys and bath toys (rounded primitives, soft bevels, satin plastic); macro toy photography (shallow focus, soft key, a cool kicker); studio product lighting borrowed from the teardown base (key + rim, leaders that land on the part). Never use any studio's name, characters, designs, mascots or signature imagery (no lamps, no famous fish, no recognisable faces), and never name a studio on screen.

## 1. Essence, and what it is not

- **Everything is a soft toy.** Characters, props and set are built from capsules, spheres, rounded boxes and tori with soft bevels. No sharp edge anywhere, no thin geometry, no realistic anatomy.
- **The "you" character lives the premise.** One recurring original figure, the viewer's stand-in: a big round head on a squat capsule body, big friendly eyes, stub limbs, simple hair cap. It changes only what the premise changes (gills, a third eye, a bigger ear), and that change is always the thing the callout points at.
- **One precise callout per beat.** A red anchor dot ringed in white sits on the exact part (the gill slits, a lung lobe, an ear canal), a soft white leader curves to a cream pill with a short label. The callout is the science; the toy is the feeling.
- **Light makes it soft.** A warm key from above, a cool rim from behind, sky/ground fill, ambient occlusion where things touch, a gentle bloom on highlights, a slight depth of field focused on the callout's part.
- **The setting is a small saturated world** that changes with the premise: underwater with caustics and drifting particles, a bedroom at night, the inside of a giant ear. Always a set, never a void.

Not a flat 2D cartoon (it is lit 3D), not a realistic body render (no skin pores, no anatomy textures, no gore), not low-poly (smooth normals, no facets), not a glossy product render (satin, never mirror chrome), not any studio's look-alike (no recognisable character, creature, prop or logo).

## 2. Materials & rendering

- **Engine**: three.js r170 in headless Chromium on the GPU, rendered at 2× (2160×3840) and downsampled. Post from the teardown base (`frame/post.js`): MSAA + depth → GTAO (contact shadows) → physical depth of field (CoC ∝ |1/focus − 1/z|) → bloom → grade/vignette → Neutral tone mapping.
- **Toy material** (`toyMat`): `MeshPhysicalMaterial`, roughness .45-.7, **sheen .3-.6** (the velvety falloff that reads as soft vinyl), clearcoat ≤ .1 (eyes up to 1), environment from `RoomEnvironment` at ~.55. Two shader additions on every toy material: a **cool fresnel rim** biased toward the rim light's side, and **world-space caustics** on up-facing surfaces (animated Voronoi-edge web, warm white) when the scene is underwater.
- **Geometry**: `CapsuleGeometry`, `SphereGeometry` (48 segments), `RoundedBoxGeometry` (bevel ≥ 12 % of the smallest side), `TorusGeometry` arcs for mouths, gills, belts. Squash by scaling, never by sculpting.
- **Lights**: key `#FFE3B8` ≈ 2.6 from high front-left, VSM shadows (radius 14, 20 samples) so shadows are soft; rim `#8EE4FF` ≈ 2.2 from behind-right; hemisphere fill sky `#B5F1FF` / ground `#1E5C7E` ≈ .9. The light rig never moves relative to the world inside a scene.
- **Contact shadows**: GTAO (radius .6, amount .7) plus a soft radial blob decal under anything floating.
- **Underwater kit**: exponential fog in the water colour (density ≈ .035), a vertical gradient dome (no hard horizon), additive light shafts from the surface, a few hundred tiny opaque particles (so the depth of field turns near ones into bokeh), clear bubbles with a bright fresnel rim and one highlight, rising from the part that breathes.
- **Depth of field**: focus on the callout's part (or the face on the cover), aperture so the far set blurs ~10-14 px and the foreground sand softly; the character always stays sharp.
- **Bloom**: strength ≈ .3, threshold ≈ .9: eye highlights, bubble rims and shafts glow a little; skin never blooms.

## 3. Colour logic

- **Saturated but soft**: every hue is clean and bright with lifted shadows, never neon, never muddy. Shadows go cool (blue fill), lights go warm.
- **The channel red `#E0342A`** (sampled from the channel's best Short) marks **one thing per frame**: the callout's anchor dot and tab, or the subject words on the cover. Nothing in the 3D scene is that red.
- "You": skin `#E9A97F`, hair `#4A2C2A`, swim top `#FFC23D` with a `#2EC4B6` band, flippers `#3D7BFF`, gills `#FF8FA3`, cheeks `#FF8E8E` at 45 %.
- Underwater set: water `#7FE3F0` → `#2BA7C9` → `#0E4E86`, sand `#D9AE78`, rocks `#8E7CF0` / `#5FB8A8`, corals `#FF9F6B` / `#FF6FA8` / `#FFD166`, kelp `#4CC17A`, fish `#B48CFF` / `#7EE0B0`.
- Interface: cream `#FFF6E6` (pills, title outline), ink navy `#14305A` (label text, title drop), white (captions, leaders).
- Other premises pick a new set palette with the same rule: one warm and one cool family, the character's top always warmer than the set behind it.

## 4. Type & subtitles

- **One family: Fredoka** (OFL, rounded), weights 500 / 600 / 700. No other face. **No em or en dashes** in any on-screen text (the overlay throws if one appears); use a colon, a full stop or a middle dot.
- **Captions**: centred in the caption band **y 1380-1700**, Fredoka 600 at 66 px, line height 82, white with a 16 px soft navy halo and blur, no box. At most two lines of about 26 characters. Hold ≥ max(1.8 s, speech + 0.6 s). Captions are never red.
- **Callout pill**: cream, fully rounded, a red tab on its left; label Fredoka 700 50 px in ink, one sub line Fredoka 500 34 px in `#3d5a80`. Label = the part's plain name (one or two words), sub line = what it does (≤ 4 words). The pill stays inside a 56 px safe margin.
- **Cover title**: setup line Fredoka 600 84 px white ("What if you could"), then the subject in Fredoka 700 at 138-170 px, channel red, a 26 px cream outline and a 12 px navy drop that reads as thickness, one or two words per line, all inside the top 640 px. The subject is always named in words (FINDINGS: packaging must name the subject).
- Text never sits in the caption band except captions.

## 5. Motion quality

- **Squash and settle**: entrances scale from 0.85 to 1.04 to 1 (a soft overshoot, 0.35 s), contacts squash 8 % along the impact axis and recover in 0.2 s. Toys are springy, never rubbery: no stretch over 12 %.
- **Floating idle**: underwater everything bobs on slow sines (period 2.5-4 s, amplitude 3-5 % of height), offset in phase; kelp sways from the root; particles drift up 0.1 units/s.
- **The character acts in held poses** (pose to pose, eased 0.3-0.5 s) and blinks every 3-5 s; the face changes with the beat (surprise, delight, worry) through brows, mouth arc and eye scale only.
- **Callouts draw in**: the dot pops (0.15 s), the leader grows along its curve (0.3 s), the pill scales from its near end (0.25 s); they leave in reverse before the camera moves.
- **Bubbles** rise and grow as they rise; caustics crawl continuously (`time` drives the Voronoi).
- 30 fps on ones for Shorts. Deterministic: every motion is a function of `t`.

## 6. Camera grammar

| Move | What it expresses | Can serve |
|---|---|---|
| Slow push to the part | "look here" | the gills, a lung, an ear canal before the callout |
| Orbit half a turn around "you" | the change seen from all sides | a new body part appears |
| Low hero angle, slight tilt | "you can do this now" | the premise granted; the cover |
| Pull back to the whole set | consequence, scale | how deep you can go, what changes around you |
| Rack focus from set to character | attention shifts to you | a fact about the world, then what it means for you |
| Dive or rise through the set | moving through the premise | going deeper; coming up for air |

- Vertical framing: the character's key part sits in y 300-1300, callouts above or beside it; the caption band (1380-1700) holds only soft set (sand, floor, out-of-focus props). The top 140 px stays quiet for the platform UI.
- Lens 32-40° vertical FOV; the camera eases (cubic in-out) and never cuts mid-move. Transitions are camera moves through the set or a soft whip through bubbles/particles; no hard wipes.

## 7. Sound palette

- **Music**: bright and bouncy, ukulele or pizzicato strings with marimba and glockenspiel, light hand percussion, a warm bass; underwater sections add a filtered pad and a low-passed version of the groove.
- **Foley is soft toys**: squeaky-vinyl pops for entrances, a rubbery boop for a squash, bubble blips (pitched up as bubbles grow), a gentle underwater hum and muffled water movement, a bright ting when the callout dot lands, a soft swish for the leader.
- **Silence**: one beat of near silence (only bubbles) before the premise's big reveal.
- **Voice**: TTS narration, warm and friendly, addressing "you"; voice ≥ 8 dB over music, music ducked ~10 dB under speech, master −14 LUFS.

## 8. Native moves

- **The part lands.** A slow push, then the callout draws onto the exact part. *Fits:* gills on the neck; a lung filling; the cochlea; a new retina layer.
- **The premise is granted.** "You" pops a new feature with squash and settle and a sparkle of bubbles or light. *Fits:* gills appear; ears grow; a third eye opens.
- **Cutaway toy.** The character goes softly translucent or a rounded slice opens to show a simplified organ inside (soft rounded shapes, never anatomy textures). *Fits:* lungs vs gills; the inner ear; the heart pumping.
- **Scale with toys.** Simple toy props compare sizes and amounts (a jar of air beside a jar of water, 30 bubbles beside one). *Fits:* oxygen per litre; how loud; how far.
- **The world reacts.** Fish, particles or the set respond to the new ability. *Fits:* fish swim with you; sounds become visible rings.
- **Breath as bubbles.** Bubbles leave the part that breathes and grow as they rise. *Fits:* any breathing, effort or gas exchange beat.

## 9. Pitfalls of the medium

- **Plasticky, not soft.** Low roughness and no sheen look like hard PVC. Fix: roughness ≥ .45, sheen .3-.6, clearcoat only on eyes.
- **Studio look-alike.** A round-eyed kid in a swim top drifts toward known characters if details are copied. Fix: keep the figure abstract (cap hair, dot nose, plain oval ears, original palette), no famous fish (no orange fish with white bands, no blue tang), no lamp, no known silhouettes, no studio names anywhere.
- **Hard shadows.** PCF shadows read as CG. Fix: VSM with blur, plus GTAO and a blob decal under floating things.
- **Washed-out foreground.** Bright sand near the camera blows to cream and swallows caustics. Fix: keep the sand mid-tone (`#D9AE78`), exposure ≈ .92, sand caustic gain ≈ .9 (toys 1).
- **Particles on the face.** Near particles blur into discs that read as spots or tears. Fix: keep the face's screen area clear of particles.
- **Callout off target.** A projected anchor can land on the far side of a head. Fix: anchors are Object3Ds on the visible side (`gillL` is the character's +x side), checked in the still.
- **Pill off frame.** Fix: the pill is clamped to the 56 px safe margin.
- **Red creep.** If coral, clothing or fish go red, the callout stops being the one red. Fix: set reds are coral pink or orange only.
- **Bubbles behind the head.** Bubble chains must leave outward from the part toward the camera, not straight up through the head.
- **Too many props in the caption band.** Fix: only out-of-focus floor there.
- **Text dashes.** Fix: the overlay rejects em and en dashes.

## 10. Engine

All in `frame/` (three.js r170 and playwright-core from `$LIB/node_modules`, read only):

- `toy.js`: palette `PAL`; `toyMat(color, o)` (physical + sheen, fresnel rim, world caustics, uniforms in `U`); primitives `sphere`, `capsule`, `rbox`; `makeYou(pose)` → `{ group, anchors, head, arms }` with callout anchors (`gillL`, `gillR`); set builders `makeSky`, `makeFloor`, `rock`, `coral`, `kelp`, `fish`, `bubbles`, `particles(avoid)`, `shafts`, `blobShadow`.
- `post.js`: the teardown base's post chain (copied from Lemo-Opuscar `core/three/post.js`; bloom parameters exposed).
- `overlay.js`: `caption(lines)`, `callout(ax, ay, lx, ly, title, sub)`, `coverTitle(setup, lines)`, `toyText`, the dash guard.
- `main.js`: lights, scene for `?shot=style|cover`, `chain()` bubble streams from an anchor, focus on the anchor, `window.render(t)`.
- `render.mjs` + `build.sh`: one command renders `styleframe.jpg`, `cover.jpg`, `contact.jpg`.

## 11. Variation space

Decided per Short: the premise's body change on "you", the set and its palette, which part the callouts land on, the camera route, the fish or props that react.

- **Structures**: one continuous camera through the set with three callout stops; before/after (normal you vs changed you side by side, then one stays); a cutaway journey into the changed organ and back out.
- **Openings**: the cover frame holding for 0.5 s then the title pops away; "you" pops into the set with squash and settle; a macro on the part before we see whose it is.
- **Endings**: pull back to the whole set with "you" waving; the change undone with a soft pop; one last callout on a surprising side effect.
