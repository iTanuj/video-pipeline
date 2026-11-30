# STYLE BIBLE: the house look (distilled from the flashlight-ocean pilot)

Read this before writing any brief, storyboard or component. Rules are numbered so critiques can cite them (S1, S2...).
Source of truth for values: `render/src/kit/tokens.ts`. A new topic changes the PALETTE VALUES and the MASCOT/CREATURES, never the rules.

## 1. The look in one paragraph
Flat, opaque vector shapes on a deep ground colour. ONE shade step per object (shade colour first, base colour shifted up-left and clipped to the shape). Light is drawn as hard-edged steps (cone bands, concentric rings, wedge rays), never gradients, blur or drop shadows. One accent colour means "look here". A recurring code-drawn character carries emotion. Grain is static, never animated.

## 2. Palette roles (not hex: pick hex per topic, keep the roles)
| Role | Rule | Pilot value |
|---|---|---|
| Ground | darkest colour; fills every frame outside windows | `#060914` |
| Ground steps (2) | only for rims, rings, dim shapes | `#0B1230`, `#12204F`, `#1E3A7A` |
| Light | warm, 3 steps: core / mid / accent. The ONLY warm thing in a cold world | `#FFF4D6`, `#FFE7A0`, `#FFC857` |
| Accent ("look here") | one hue; rings, leaders, underline, the spoken caption word. Never a background | sun `#FFC857` |
| Mascot | saturated complementary to ground; the most saturated object on screen | suit `#FF7A3D` |
| Subject creatures/objects | 2 values per object (base, shade) + rim colour | fish `#2A4390/#1B2B66`, rim `#5B86E6` |
| Alt "world channel" | a second palette for a second way of seeing (pilot: red act) | `#FF3D52`, ground `#14060B` |
| Paper (cards, UI) | cream, only for in-world cards | `#FFF4E2` |
Rules: S1 no pure black/white except a light core. S2 max 3 hues per frame besides ground. S3 a frame that is 75% one navy needs ONE strong warm element (the beam) or it reads as dull. S4 never put the mascot on its own colour.

## 3. Typography
| Use | Font | Size | Notes |
|---|---|---|---|
| Display (titles, labels, captions) | Lilita One (`@remotion/google-fonts`) | hook line 180 px, hook sub-lines 80 px, labels 64-92 px, counter 124 px, card headline 170 px, captions 82 px | rounded, chunky, NOT Inter |
| Small caps tags | Nunito 800 | 24+ px | avoid; kickers are unreadable on phones |
Rules: T1 on-screen text is ≥64 px, except the hook sub-lines (80). T2 text enters by a left-to-right wipe (clip), never a fade. T3 max 4 words per label. T4 a label must add information the voice does not say. T5 CHANNEL RULE ("What If"): no Latin names, citations, years or "fun fact" labels on screen. Facts live in the narration; sources live in the description. T6 never two text blocks stacked with the same words (caption + label echo).

### Captions (component `Captions.tsx`)
- C1 size 82 px Lilita, 10 px dark stroke (`paintOrder: stroke fill`), cream `#FFF4E2`.
- C2 ONE yellow at a time: the spoken word is sun yellow. Emphasis (`emph:true`) is SHAPE not hue: 1.12x size, pure white, 9 px sun underline.
- C3 `emph` max ONE word per line and only where it adds meaning (pilot: snow, sunlight, eyes, blue, bolts, flinch, red, Most, never, white, saw, bright).
- C4 words come from the SCRIPT (Whisper only gives times). Chunks: 3-6 words, max 20 chars/line, no dangling function word at the end, never a wrapped orphan.
- C5 a caption never appears before its scene's first frame and never crosses a cut.

## 4. Canvas and zones (1080x1920)
```
y 0-160     Shorts UI top (keep empty)
y 190-380   HIGH caption zone (use only when the subject is low)
y 160-1500  safe content; subjects may sit low and cross window rims
y 1370-1560 LOW caption zone (default)
y 1500+     Shorts UI bottom (nothing important)
x 60..940   text safe (right inset 140 px)
```
- Z1 captions go where the subject isn't: per-scene `caption` = "low" | "high" | "none" | y. Unset inherits the previous scene's zone. Prefer MOVING THE SUBJECT over flipping zones; max 3 zone switches per video; never alternate on adjacent short scenes.
- Z2 hook title right edge ≤ 940 px (pilot bug: ran to 1075).
- Z3 keep the lens/hand/diver (any bright focal point) out of the caption band, or set `caption` to an explicit y clear of it.

## 5. Subject scale minimums
| Subject | Minimum |
|---|---|
| Mascot full body in a hero shot | ≥ 25% of frame height (pilot S12: 1.4x ≈ 580 px) |
| Creature in its window | ≥ 50% of the window width (pilot loosejaw 1.9x; at 1.0x it read as a speck) |
| "Loneliness" shots (tiny subject on purpose) | start ≥ 0.6x and pull away over ≥ 2 s; ring-highlight the subject |
| Light disc "overwhelming" | radius ≥ 150 px |
Rule X1: if the subject is < 15% of the frame and not a deliberate scale joke, scale it up. A bubble/inset is 220-250 px.

## 6. Light-as-meaning colour logic
- L1 White/warm = the human's light (the premise object). Red filter = invisible-to-them. Blue = how the audience sees. Each "way of seeing" is a colour matrix over the SAME drawing (`Vision.tsx`): draw in true colours, remap per eye (blue: keep G/B; red: keep R). Never hand-recolour per eye.
- L2 Beam = 3 nested stepped sectors, core 0.75 opacity cream, mid 0.38, outer 0.2 with a 3 px bright edge line + a stepped lens bloom (3 discs). Flakes inside the cone are lit with a halo; outside dim. If the beam looks khaki, opacity is too low.
- L3 An animal's view of the beam is the beam seen head-on: bezel/reflector/lens rings + 16 wedge rays + a dark silhouette of the HOLDER (the mascot), never a generic sparkle star (cliche).

## 7. Windows (the "reverse shot" frame)
Shape, size, position and crop vary per viewer (circle low, ellipse tall, rounded rect, full-bleed, diagonal split). Double hard rim. Eyelid slit-open ONLY on ANIMAL views and only the first time we land in an animal view (max 2 per video). The mascot's own POV never gets an eyelid.

## 8. Fixed vs per-topic
| Fixed (house) | Per topic |
|---|---|
| flat/1-shade/stepped-light rules, accent logic, type system, zones, caption rules, grain, Lilita | palette hex, mascot (outfit, prop), creatures/props, world particles (snow -> dust, ash...), colour matrices, the "premise object" |
| template names and prop contracts | scene order, windows used |
