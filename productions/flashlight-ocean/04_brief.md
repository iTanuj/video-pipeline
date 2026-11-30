# Creative brief: "What If You Shine a Flashlight at the Bottom of the Ocean?"

Format 1080x1920, 30 fps, about 62 s, Kokoro af_heart. Channel tone: "What If". The premise is taken as given; no disclaimers. Facts are tied to C-claims in 01_research.md.

## Direction in one line
A shot / reverse-shot film. You hold the flashlight (POV: a small warm cone, marine snow, black). Each cut to an animal's round "eye" shows the same light as an alien event. The last turn is that you were the one being watched.

## Mood
Quiet, awed, then comic. The POV is lonely and hushed. The reverse shots are strange and vivid. The ending is a joke with a sting: the abyss was full of audience.

## Palette (exact hex; defined in render/src/kit/tokens.ts)
| Role | Hex |
|---|---|
| Ground (POV, outside every viewport) | `#060914` |
| Animal-view ground: blue / dim / red | `#0B1230` / `#070B1E` / `#14060B` |
| Blue steps (rim, tide) | `#12204F`, `#1E3A7A`, `#2B6CC4` |
| Bioluminescence | `#4FB3FF`, light `#A6E0FF` |
| Marine snow lit / dim | `#DCE8FF` / `#41528A` |
| Beam core / mid | `#FFF4D6` / `#FFE7A0` |
| Sun yellow (means "look here": rings, leaders, readout bar, star) | `#FFC857` |
| Diver suit / shade | `#FF7A3D` / `#D85A22` |
| Helmet / shade, visor | `#CFE3EC` / `#9DB8C6`, `#0C2233` |
| Red channel (loosejaw, red filter) | `#FF3D52`, shade `#B8202F`, deep `#4A0C18` |
| Fish / shade / rim | `#2A4390` / `#1B2B66` / `#5B86E6` |
| Shrimp / shade | `#EAD9D0` / `#C7AFA6` |
| Review card paper / shade / ink | `#FFF4E2` / `#F0DCC0` / `#1A1530` |

Rules from the flat-space-explainer grammar: flat opaque fills, one shade step per object (shade colour first, base colour shifted up-left and clipped), glow = a solid core plus two hard-edged rings, no gradients, no blur, no drop shadows, static grain only. Sun yellow is only ever "look here". No pure black or white except the star core.

## Typography
- Display and big words: **Lilita One** (via `@remotion/google-fonts`, already a dependency): chunky, rounded, human, not Inter.
- Small-caps tags: **Nunito 800**, letter-spaced, sun yellow (red-tinted in the red view).
- Entry: labels wipe in left to right (clip), never fade. Max four words on screen. Keep text above y=1300 (the caption band is y 1300-1480). Safe insets are in tokens.

## The diver (recurring character)
A small front-view suited diver: round helmet with a dark visor, orange suit, grey tank and boots, a flashlight in the raised right hand. All emotion is in the visor: brows (4 shapes), eye size, pupil look, mouth, blink. Moods used: worried, shocked, sheepish (calm and smug are built). In POV you only see your own gloved orange hand and flashlight entering from the bottom. The diver appears whole only in S18 (first time we see "you") and S19 (the punchline). This is deliberate: the face is a payoff, not a constant.

## How animals are drawn
Flat vector, one shade crescent, a rim light on the side facing the beam, translucent fins (flat fill at about 35% with rib lines), blue photophore dots. Species stay generic unless the research names them (C12): a fanged big-headed fish (fangtooth body plan), a big-eyed long-tailed fish (grenadier body plan, with half-lidded eye), a slender lanternfish with rows of belly lights. Named: the vent shrimp with its pale dorsal patch (C16), and the loosejaw with a hinged hanging jaw, red light organ under the eye and a chin barbel with a glowing tip (C11). Bioluminescence is blue dots and ring pulses (C10).

## The beam as the animals see it
There is no sparkle icon. The flashlight is drawn looking down its barrel: bezel ring, reflector ring, yellow ring, lens, white core, 16 hard wedge rays, three hard glow discs, and the dark silhouette of your arm and gloved hand below it. It is drawn in true colours; each animal's Vision filter decides what it becomes.

## Vision differences (each reverse view is visibly different)
| Animal | Window | Vision |
|---|---|---|
| Blue-adapted fish (S06, S07, S13) | S06 big circle low in frame, S07 opens to full-bleed, S13 tall rounded rectangle | Blue monochrome. A colour matrix keeps only green and blue light: the white beam becomes a blazing blue sun, red things go black (the red beam is invisible) |
| Fangtooth-style fish (S08) | Full-bleed, diagonal | Blue monochrome |
| Grenadier-type (S09) | Tall ellipse | Blue monochrome |
| Vent shrimp (S10, S11) | S10 full-bleed third-person; S11 full-bleed "no picture" | S11 has no image at all: a field of flat brightness contours and the words JUST LIGHT (C16: no focusing cornea) |
| Loosejaw (S14, S15, S16) | S14 full-bleed close-up; S15 diagonal split; S16 full-bleed macro | S15 shows the same scene twice through two eyes: above the seam blue-only, below red-only; S16 is red-only |

## Layout rules (revision 2)
Use the full 1080x1920 canvas. Subjects may sit low and cross the window rim; only the real caption band (y 1500 and below) is reserved. No two consecutive scenes share a composition: the POV scenes have different lens positions, aims and framings; the windows change shape, size and position; some frames are full-bleed with no ring.

## The diver, earlier
Seen in the lens reflection (S01), tiny in the wide establishing shot (S03), big during the red-filter beat (S12), then S18 and S19. Same visor-eyes expression system: calm, worried, shocked, smug, sheepish.

## Text rules
No kicker labels. On-screen text is only kept when it adds meaning and is 92 px or larger (Lilita One): MARINE SNOW, 3,682 M (150 px), BUILT FOR BLUE, VENT SHRIMP, JUST LIGHT, SEES RED, and the review card ("Too bright." 170 px).

## Camera language
POV: slow push-ins (2-14%), aim sweeps with ease in-out, a half-beat hold before the flip. Reverse: viewport holds, subjects move. Ends: one pull-back (6.5x to 1x) out of an eye. No shake, no whips, no random motion.

## Transition grammar
- POV to REVERSE (S05): the flip is made of the light itself. Your lens blooms into six hard concentric rings that fill the frame, then the rings close like an iris onto the animal's round window, turning warm to blue; the flashlight's far disc sits inside.
- REVERSE to REVERSE: cut on action (the next subject is already in the glare).
- REVERSE to POV: hard cut on the narration beat ("So you try red.", "You came to see the deep.").
- POV to payoff (S17 to S18): cut into an extreme eye close-up, then pull back.
- End: hard cut to the review card, hold.

## Sound and music
- Bed: a low drone that thins to silence before the flip; no melody. Everything is Tier-0 CC0 SFX from assets/sfx where available.
- Cues: click and hum at the switch-on; soft flake ticks; whoosh into a muffled thump at the flip; glassy blips for bioluminescence; tail snap on the fleeing fish; one flat note for the unbothered fish; soft crackle for the shrimp; filter click on red; sudden quiet when the beam turns red; warm low hum for the loosejaw; soft bell per pair of eyes; swell then cut to silence; a bright "ding" on the review, then silence.
- Mix: narration about 10 dB over bed, target -14 LUFS.

## Templates (all reusable with different props)
`lens_closeup`, `pov_beam`, `wide_diver`, `diver_moment`, `flip_transition`, `creature_view` (subject presets with window and vision), `eyes_reveal`, `end_card`. Props are documented in 05_storyboard.json and the TS prop types. The kit (`render/src/kit/`): Stage, Beam, FlashlightDisc, Vision, Window, GlowMap, MarineSnow, PovHand, Diver, Creatures (Fangtooth, Lanternfish, Grenadier, Loosejaw, VentShrimp, Chimney, Crustacean, EyePair), Label, Shaded, Grain, tokens.

## Build notes and dependencies
No new npm dependencies. Fonts come from the existing `@remotion/google-fonts` 4.0.540 (Lilita One, Nunito). `render/scripts/stills.mjs` uses `@remotion/bundler` and `@remotion/renderer`, which are installed transitively by `@remotion/cli` 4.0.540. All motion is frame-driven and seeded with Remotion's `random()`; no `Math.random`. Studio "Interactive" editing was not adopted: the pipeline is JSON-driven.

## Known risks
- Vent shrimp, grenadier-type fish and loosejaw habitats are not all documented at 3.5 km (see script weak-claims); the viewport framing keeps depth implicit.
- The blue-tuned look is a stylised colour matrix (green/blue kept, red dropped), not a measured spectrum. It uses an SVG filter on full frames: check render time.
- Not yet built: captions, motion polish (anticipation and settle), SFX and mix, final-render performance check.

## Revision 3 (Opus review, path to 9)
- **Hook (S01):** a tilted flashlight gripped by a gloved fist, igniting by 0.35 s with hard rings flaring; the premise "WHAT IF... YOU SHINE A FLASHLIGHT AT THE BOTTOM OF THE OCEAN?" is on screen from frame 0 (Lilita, 170 px accent line then 96 px).
- **Flip (S05):** readable first time. The beam strikes a fish's huge eye seen from outside (your lamp is a star in the pupil), we push into the pupil (a hard iris close), cut to black, and the next window blinks open like an eyelid. Every framed window opens like an eyelid on entry; POV shots after creature views open with eyelids too.
- **Light:** the beam is a hot cone (core 0.75 opacity cream, mid 0.38, outer 0.2 with a hard bright edge line), a stepped lens bloom, and lit flakes with halos. The animal-view silhouette is now the diver backlit behind the lamp, not a fist.
- **Diver reactions:** a reusable ReactionBubble kit component pops the diver's visor face in during S08 (shocked), S09 (offended) and S14 (worried); S12 has anticipation (squint, lean back, filter click, smug nod).
- **Labels add information:** the 3,500 M readout ticks up in S02; BLUE ONLY, RIMICARIS EXOCULATA, NATURE, 1999 and MALACOSTEUS NIGER replace labels that repeated the captions.
- **Ending and loop:** the end card holds 0.9 s after the headline, the diver clicks the flashlight off, and the frame cuts to black, flowing into the opening click-on. The dead tail is gone (58.3 s).
- **Sound:** CC0 music ("Eyes of the Ocean" by Tsorthan Grove; alternate low-passed for the red act, a build into the eyes reveal and a hard cut to silence on "saw"), a three-layer ambience bed, and about 70 SFX cues (no gap above about 4 s). Music and bed duck with a 0.08 s attack and 0.6 s release.
