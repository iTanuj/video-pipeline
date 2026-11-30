# What-if Crayon World (wi-crayon): Style Prompt

Based on Crayon World 3D (crayon-world) from Lemo-Opuscar.
Default size: 1080×1920.

> A whole world built in 3D and redrawn in wax crayon, by a child's hand, twelve times a second, while a camera moves through it: real depth and parallax, and every frame still a crayon drawing on the same sheet of paper. In it lives "you", a crayon kid who tries the what-if for the viewer, and one red crayon that circles the exact part doing the work.
> References (grammar only): first-person walking films and long takes (the camera is someone, their gaze is the cut); children's drawings (houses with a gable front, lollipop trees, round heads on tube bodies); a teacher's red pen circling the answer. Copy no film's route or shots, no child's drawing and no studio's or franchise's character, and never name them in the film.

## 1. Essence, and what it is not

- **A real 3D place, drawn.** The world is modelled in simple primitives and seen through a perspective camera; the 3D render never reaches the screen. Each frame its shapes are traced and drawn again in crayon: outlines, scribbled hatching, colour that spills past the line.
- **The paper never moves.** The sheet is the screen: tooth, emboss and vignette stay put while the world turns behind them. Depth comes from overlap, size and parallax, never from shading gradients or fog.
- **12 drawings a second.** The camera moves smoothly, but the drawing is replaced 12 times a second, so motion has the faint stepping of hand animation.
- **Hatching sticks to things.** A shirt keeps its scribble as the camera passes it.
- **"You" lives the premise; the camera stays beside you.** The viewer's stand-in is on screen, and the camera is a witness close by who can still become your eyes for a first-person shot.
- **One red crayon points.** In a frame of about a dozen crayons, only the red one is precise: it circles the exact part the narration explains.

Not **Crayon Picture Book** (a flat page drawn while you watch, a watercolour wash, narration printed as the book's words). Here the camera moves *inside* a world. Not a toon shader or cel look (no flat fills, no smooth lines, no lighting ramps), not a low-poly render with a paper overlay, not an infographic (one callout at a time, never a labelled diagram).

## 2. Materials & rendering

- **Frame 1080×1920** (vertical Shorts). The analysis render is half size, 540×960.
- **Two passes per frame.** (1) An invisible half-resolution render: region id (R), light (G), depth. (2) Marching squares trace each region into smoothed rings; crayon strokes are drawn from them into Canvas2D pressure layers (RGB = colour, A = pressure), and a WebGL2 compositor lets wax stick only to the paper's tooth.
- **A region is a drawing recipe**, not a material: crayon colour, pressure, hatching angle, row gap and width, overshoot, outline width (0 = none), layer group, and whether its dark side gets a second, denser pass.
- **Outlines** follow each region's ring but are never drawn along the frame edge. One dark outline colour for everything.
- **Hatching** is a child's scribble: bowed, leaning rows, uneven spacing, a skipped row now and then, long rows broken into overlapping strokes; a lighter cross-hatch on big areas (the water). Every row and random value is counted from an anchor projected from the object, so it is coloured the same way in every drawing. A region around the camera (the water dome) has no anchor.
- **Occlusion like a child.** Layer groups (background, characters, foreground) are composited in order; before each group its silhouette is knocked out of what lies behind it, so the paper stays clean behind a figure.
- **Faces and tiny things are drawn in 2D**: eyes, brows, cheeks, mouth, gills, bubbles placed by projecting points of the 3D model; anything too small to trace becomes a 2D doodle at its projected position.
- **A child's vocabulary**: squashed spheres for heads, hills and rocks, boxes, cylinders; people with big round heads and tube limbs; props bigger than real.
- **"You"**: an original crayon kid. Big round cream head, dot eyes, short brows, rose cheeks, a small smile; a mop of dark brown hair with three round tufts on top that float (they lean with water or wind); a lemon T-shirt with short sleeves; plum shorts; bare tube arms and legs. No hands or fingers, no nose. The body changes with the premise (gills on the neck, bigger ears, night eyes) and is drawn the same way; the hair, shirt and colours never change, so you are recognisable in every Short.
- **The callout** (2D, on its own layer above the world): an un-closed red crayon ring around the exact part, drawn round a point projected from the 3D model so it stays on the part as the camera moves; a red leader with a slight bow from the ring's edge to a red dab; the label printed beside the dab in the outline colour on a ragged patch of blank paper erased from every wax layer (the colour thins out at its edge).
- **Blank paper** is made by erasing wax: the caption band, the label patch, the air above a waterline or horizon for the cover's title.

## 3. Colour logic

- **A box of about a dozen crayons, plus the channel red.** One dark outline colour (indigo `#2c2f6b`), never black. Value comes from pressure and a dark-side pass, not from more hues.
- **The red crayon `#E52D28`** (the channel's one accent, sampled from its best Short) belongs to the explanation, not the world: the callout ring, leader and dab, and on the cover the subject words. Nothing in the world (clothes, fish, props) is ever red, and no other colour may stand in for it.
- The background (sky or water) is a light-pressure cross-hatch so the paper shows through; the ground is lighter than the things standing on it.
- White things are not coloured: the paper is their colour, with an outline only (bubbles, clouds, a white wall).
- Rose is for cheeks and small soft things only, never next to the red at the same strength.
- Example box (under the sea): indigo line, water `#8cc3e8`, deep blue `#4f86c6`, grass `#6cb24a`, olive `#8a8f3a`, lemon `#f2d43a`, caramel `#d9932f`, dark brown `#5e3b25`, cream `#f4c49a`, plum `#8a4f8c`, rose `#ec8a9a`, white (paper); red `#e52d28`.

## 4. Type & subtitles

- **One face: Patrick Hand** (OFL), printed in crayon: glyphs filled into a pressure layer with a light stroke (2.5 px at caption size) so they survive the tooth; a small per-letter jitter and tilt; never a speech bubble, a box or a plate.
- **Captions sit in the band y 1380-1700**, always. While a caption shows, the colouring stops at a ragged edge above and below the band and the line is printed on that blank paper: centred, indigo, 76 px, at most two lines, line height 1.1. Below the caption band the page is blank paper. No key detail (a face, the callout, the part being explained) enters the band; a body that crosses it is simply not coloured there. Thin the colour out at the band's edges; never hold the band blank with no words in it.
- **Callout labels**: 72 px indigo, two to four words ("your gills", "ear canal"), on their own paper patch beside the part, never in the band.
- **The cover (first frame, also the thumbnail)** names the subject in words: "What if you could" in indigo (about 110 px), the subject words in red capitals (150-200 px, two lines at most), centred on blank paper in the top third (the air above a waterline, the sky above a horizon). It must read at 180 px wide.
- No em or en dashes in any on-screen text.
- Reading time: every caption stays fully in frame ≥ max(1.8 s, words ÷ 3 + 0.6 s); a label stays as long as its ring.

## 5. Motion quality

- Drawings step at 12 per second; the film is rendered at 24 fps (each drawing held for two frames).
- No boil on still things: an object keeps its strokes from drawing to drawing while it doesn't move; it changes only because the camera or the object moves.
- Camera paths are smooth splines in time (continuous velocity), starting and ending at rest. Gaze is smoothed as a direction, with a lag, never as a look-at point.
- You move in a child's way: two key drawings for a repeated action (a kick, a wave), simple poses, held.
- Wind or current keeps a still frame alive: kelp sways from the base, hair tufts lean, bubbles rise.
- **The callout draws itself**: the ring is drawn linearly in about 0.5 s (6 drawings), then the leader, then the label is written in a letter at a time; it holds while the part is talked about and leaves by a cut, not a fade.
- **Captions** are written in over 2-3 drawings and change on a phrase break.
- No film grain (mux grain 0).

## 6. Camera grammar

| Move | What it expresses | Can serve |
|---|---|---|
| Beside you, held, a slow drift around | You are trying it; we watch | a new ability switched on; the first breath |
| Push in to the part, then the callout | This is the thing that does it | gills; an eardrum; a retina |
| Cut to your eyes (first person) | What you would see | seeing in the dark; hearing a far sound |
| A low skim over a surface (sand, a street, grass) | Speed and freedom | swimming; running with new legs |
| Rising over a place | Seeing it whole, the scale | the whole ocean you could now cross |
| Narrow field of view, held | Staring at one thing | the moment it goes wrong |
| Split at a surface (water, ground) | Two worlds at once | the cover; going under |

Framing: you take at least 1/4 of frame height in a held shot; keep the band (y 1380-1700) free of key detail; below the caption band the page is blank paper, so nothing is framed there; keep the top-third paper free for the cover title. Transitions are cuts or camera moves; never a dissolve, never a 3D-looking whip with motion blur.

## 7. Sound palette

- Small wooden and metal-toothed instruments, no strings or grand piano: music box, nylon guitar picking, clarinet or bassoon long notes, recorder or flute as the singing voice, glockenspiel for a single sparkle (one on each callout). Sampled from CC0 libraries or synthesised.
- One theme can be held back and heard in full only once. Melodies end on the tonic.
- Score the feeling, not the surface: wonder at the ability, unease at the catch.
- Foley follows the world, softly (bubbles, water, wind); no crayon-scratch foley.
- **Voice**: synthetic TTS narration in second person ("you"), warm and close; voice ≥ 6 dB over music, music ducked about 10 dB under it.
- Silence is a beat: one breath of nothing before the catch.
- Mix to −14 LUFS; nothing harsh at the very start.

## 8. Native moves

- **You try it.** You live the premise on screen, small and plain, and the world reacts. *Fits:* breathing underwater; hearing everything; never sleeping.
- **The red ring.** One red crayon ring, leader and label on the exact part, pinned to the 3D model. *Fits:* gills on the neck; the cochlea; the eye's rods.
- **Cut to your eyes.** The shot becomes what you see, first person. *Fits:* seeing in infrared; a fish's view; shrinking to an ant.
- **Passing, not pointing.** Secondary clues are flown past at the speed of the shot; only the one thing gets the red ring. *Fits:* the creatures that already breathe water; the cost hiding in the background.
- **Blank paper for words.** Colour only part of the world and print the line where the crayon stops: the band, the label patch, the cover title. *Fits:* every caption; the cover's question.
- **Wind and current.** Sway, drift and rising bubbles keep held frames alive without a cut. *Fits:* underwater; a windy hill; a bedroom at night with the curtain moving.

Our style frames open with the *split at a surface* and *you try it*, and spend *the red ring* on the gills. A new Short opens another way: your eyes opening on the new sense, a close push into the part before the ring, or the cover's world seen from far above.

## 9. Pitfalls of the medium

- The camera passes inside a solid → clamp its height above the terrain and check paths against every big shape.
- A pop where two camera phases meet → derive each phase from the same rest pose.
- Smoothing a look-at point near the camera whips the view → smooth the direction.
- State carried between frames breaks parallel rendering → recompute smoothed values from the shot's start each frame.
- Hatching recomputed per drawing reads as heavy boil → anchor rows to the object.
- **A region whose anchor projects to infinity** (a dome centred on the camera) makes the hatching loop forever and crashes the page → no anchor for it.
- Things that shrink below a few analysis pixels flicker or vanish → draw them as 2D doodles. Thin stalks need a radius of at least 0.05 at 3-5 m, or only their leaves are traced and float.
- Region ids live in one 8-bit channel → at most 255 recipes per film.
- Uncoloured outlines left floating on blank paper look unfinished → hide them where the colour has been taken away.
- **Red on two things** → the ring stops being the pointer. Red never on clothes, fish or props.
- **A label lost in the wax** → always on its own erased paper patch, 72 px, indigo with a stroke; never red text under 100 px.
- **A ring that floats off the part** → ring centre from projected 3D points of the part, and test those points against the analysis id (drawn only where the part is visible).
- **Detail in the band** → frame the shot so the face and the part sit above y 1380; a band held blank with no caption reads as a mistake.
- **Bubbles or kelp across your face** → emit bubbles on the far side of the head; keep tall things out of the line between the camera and your face and neck.
- **Things above the surface on the cover** (kelp, fish, hair) muddy the title's paper → hide them above the waterline.
- Gills thinner than 6 px at 1080 wide vanish in the feed; check at 360 px.
- **The far eye on the rim of the head** looks like a dot on the outline → keep the camera within about 0.6 rad of your front in close shots.

## 10. Engine

`frame/engine/` (from `$LIB/styles/crayon-world/demo/engine/`, sizes changed to 1080×1920): `npr.js` (`region(o)`, `mesh(geo, reg)`, `makeNPR()`, `snap`, `shapes`, `silhouette`), `crayon.js` (`line`, `fill` with `hand` scribble and `anchor`, `dab`, `text`, shape helpers), `gl.js` (`makeComp`: `begin`, `knock`, `crayon`, `finish`). `frame/scene.js` shows the frame loop for this style: `buildYou()` (the character model), `face()` and `gills()` (2D details projected from the model and tested against the analysis id), `bubbles()`, `surface()` (the waterline), `bandHole()` / `raggedRect()` / `erase()` (blank paper), `callout()`, `caption()`, `title()`, and `frame(t, shot)`. `frame/build.sh` renders both stills through `$LIB/core/render/still.mjs`.

Shorts are built with the kit: `kit/KIT.md` (scene list `kit/SCENE_SCHEMA.json`, check `kit/validate.py`, render `kit/render.sh`).

## 11. Variation space

You decide the premise's world (under the sea, a bedroom at night, a city street, inside an ear), what changes on you, the route, the pacing, the crayon box (the red always stays), and which part gets the ring. All far from our style frames:

- Structures: **a day with the new ability** (morning, school, night, the catch at the end); **zoom in through you** (from the street to your ear to the cochlea, each layer a new crayon world); **you and the animal that already has it** side by side.
- Openings: **your eyes opening** on the changed world; **a hand-drawn map that becomes the ground**; **you mid-action**, already swimming or flying.
- Endings: **the camera rises** and you are small in the world you can now cross; **the ring stays alone** on the part after you leave the frame; **you look straight at us**, the question returned.
