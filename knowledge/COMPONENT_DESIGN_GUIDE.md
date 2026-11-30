# COMPONENT DESIGN GUIDE + GENERALISATION PLAN

## 1. Rules for any component (new or refactored)
1. Pure function of `useCurrentFrame()`/props. Deterministic: `rnd(seed,i)`, no `Math.random`, no CSS animation.
2. Typed props with defaults; every time prop is scene-local SECONDS (convert with `fps`); positions in 1080x1920 px.
3. Draw in TRUE colours; per-viewer appearance comes from `Vision`, never hand recolouring.
4. Flat style only (STYLE_BIBLE §1). One shade step via `Shaded`. Use `cleanId(useId())` for any `url(#id)`.
5. No hard-coded story timing inside a component: beats arrive as props (`startleAt`, `snapAt`, `flashAt`, `blinkAt`, `headlineAt`, `offAt`) computed from spoken-word times by the timeline builder.
6. Idle life built in (bob, blink, drift) so a scene is never frozen.
7. Every new component gets: a props table in `render/TEMPLATE_CATALOG.md`, one still check on `Gallery`, and (templates) a `qa.subject_rect` recommendation.
8. A template must not import a topic creature directly once refactored: it receives a `cast` object (see §3).

## 2. What is topic-specific (T) vs reusable (R/G)
| Piece | Verdict | Why |
|---|---|---|
| `Stage, Shaded, Grain, Label, Captions, Window, Vision, Beam, GlowMap, util, tokens(structure)` | R | no topic content |
| `PovHand, FlashlightDisc, LensCloseup object, Diver` | G | flashlight/diver suit baked in |
| `MarineSnow, RaggedFlake` | G | "snow" particles; need a particle-field API |
| `Creatures.*` | T | deep-sea species |
| `CreatureView` subjects | T | one hard-coded preset per animal |
| `EndCard` | G | review/star card baked in |
| `EyesReveal, ReactionBubble, WideDiver, DiverMoment, FlipTransition` | G | mascot/fish specifics |

## 3. Refactor list (for cheap-model workers; P = priority, size S ≤ 0.5 day, M 1 day, L 2+ days)
| # | Refactor | P | Size | Done when |
|---|---|---|---|---|
| 1 | `Diver` -> `Mascot` with `outfit:{suit,shade,helmet,visor,gear,accent}` and `prop:"torch"|"none"|"net"|"camera"`; keep mood system and `diverLens()` -> `mascotProp()` | P0 | M | pilot renders identically with `outfit=pilotOutfit`; a 2nd outfit renders |
| 2 | `CreatureView` -> `ThroughTheirEyes`: props `{window, vision, cast:[{id,component,x,y,scale,motion}], beats:[{at,type}]}`; presets become data files in `templates/presets/*.ts` | P0 | L | all 10 pilot subjects expressed as presets with identical stills |
| 3 | `EndCard` -> `PunchlineCard`: `{avatar, rating|stat, headline, offAt}`; review is one variant | P1 | M | review variant unchanged; a "stat" variant exists |
| 4 | `MarineSnow` -> `ParticleField`: `{kind:"snow"|"dust"|"ash"|"bubbles"|"stars", litPath, speed, seed}` | P1 | S | same stills for snow; 2 new kinds |
| 5 | `Vision` add kinds: `thermal`, `uv`, `sonar`, `mono(hue)`; accept a matrix string | P1 | S | one scene per new kind |
| 6 | `FlashlightDisc` -> `LightDisc` with `holder:"mascot"|"none"|"hand"`, ray count, tone | P1 | S | |
| 7 | `LensCloseup` -> `HookCloseup`: `object` slot (torch, camera lens, telescope, magnifier) + `title` | P0 | M | hook works for a 2nd object |
| 8 | `FlipTransition` take `eyeOwner` (cast member) instead of the fish skin | P1 | S | |
| 9 | `tokens.ts` -> `palettes/<topic>.ts` selected by `timeline.palette` (same keys) | P0 | S | topic switch is one field |
| 10 | Move creature art to `kit/cast/<topic>/*` and register in `castRegistry` | P1 | M | templates resolve `component` by id |
| 11 | `Gallery` composition: one still per kit component and per preset (visual regression) | P2 | M | |
| 12 | Remove dead props: `PovBeam.blinkIn`, `label` hack (`text:" "`) -> `ring:{at}` | P2 | S | |
| 13 | Caption `emph` color/size and zones into `tokens.captions` | P2 | S | |

## 4. How a cheap model builds a NEW component (checklist)
1. Find the closest existing component in `TEMPLATE_CATALOG.md`; copy its structure.
2. List the states it needs as props (not internal constants).
3. Draw with paths + `Shaded`; check `tsc --noEmit`.
4. Render one still with `render/scripts/stills.mjs` and compare against STYLE_BIBLE §1/§2 (flat, 1 shade step, accent only for "look here").
5. Add the props table to the catalog; run `studio qa` after a preview render (stillness gates).

## 5. Lessons from video #2
- A refactor that makes something per-topic (palette, cast) ships with a test that a SECOND instance type-checks and travels storyboard -> timeline -> render. The palette type was literal-only and the timeline builder dropped the field: both went unnoticed until topic #2.
- Values produced by a rule are computed in code from the rule (`ramp.ts`), never pasted from a brief.
