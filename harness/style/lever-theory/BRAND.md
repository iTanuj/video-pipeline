# Lever Theory — brand layer

**Lever Theory** (@LeverTheory). Faceless long-form explainers (5–12 min, 1920×1080) that find the hidden lever behind something. Line: *Find the hidden lever.*

The brand layer sits on top of three niche styles (`harness/style/lt-scams`, `lt-money`, `lt-engineering`). The niches change ground, material and motion; the brand keeps **one typeface, one accent, one badge**. Made 2026-11-26 (job brand_s1, Tier 3 "initial visual identity"). Round 1: the user picks a logo concept; everything below works with any of the three.

Files: `logo_a.svg`, `logo_b.svg`, `logo_c.svg` (paths only, no font needed) · `logos.js` (same paths for pages) · `badge.js` (palette, `logoSVG()`, `badge()`, `placeVideoBadge()`) · `fonts/` · `logo_sheet.png` · `overview.png`.

## 1. Typeface: Archivo (one family)

- **Archivo** by Omnibus-Type, SIL Open Font License 1.1, on Google Fonts. Variable: weight 100–900, width 62–125. `fonts/Archivo-full.ttf` (full variable font), `fonts/Archivo.ttf` (Latin subset the style frames load), `fonts/OFL.txt`.
- **Weights used** (nothing else):
  - **900** Black: logo wordmark, thumbnails, scam headlines.
  - **800** ExtraBold: statements, big numerals, caption bars, prices.
  - **700** Bold: HUD and label caps, tracked +0.06 to +0.12 em.
  - **500** Medium: lead-ins, notes, pencil notes, map-label subtitles, small captions.
- Width stays at 100. A thumbnail may use width 87.5 for one long word, never narrower.
- Numbers always use **tabular figures** (`font-variant-numeric: tabular-nums`) so counters don't jitter.
- Why Archivo: a grotesque with a real 900 that stays readable at 320×180. Its 500 holds up in 19 px notes. It belongs in the Swiss grid (lt-money), is heavy enough for a stamp-and-headline dossier (lt-scams), and is plain enough for map labels (lt-engineering), so one family covers all three. One known trait: lowercase `l` and capital `I` look alike. Set slugs and codes in caps, or avoid them on screen.

## 2. Colour

| Token | Hex | Use |
|---|---|---|
| **Lever Orange** (accent) | `#FF5A1F` | the one saturated colour in any frame |
| Ink | `#121417` | text, bars, the logo on light |
| Graphite | `#5E636B` | secondary text |
| Stone | `#A9A59C` | rules, quiet shapes |
| Fog | `#DAD6CE` | panels, pale fills |
| Paper | `#F3F0EA` | the logo on dark, light tiles |
| Night | `#0D1015` | dark grounds, thumbnails |

- **One accent per frame, and it's always Lever Orange.** No niche adds a second saturated hue. Niches differ in **ground and material** (cream paper, white grid page, pale diorama ground, Prussian-blue blueprint insets), never in accent.
- **What the accent means**: the lever, the one thing the viewer should look at. In a frame it marks one subject (or one subject plus the keyword that names it). The badge's fulcrum is the only other orange.
- **Contrast**: orange on ink is 5.9:1, so orange text on dark grounds is fine at any size. Orange on paper is 2.7:1, so on light grounds orange is used only for shapes, numerals and type at 40 px or larger. Small text is always ink or graphite.
- Why orange: it's visible against every niche ground, and it complements the blueprint blue. It reads at thumbnail size and isn't YouTube red. It's warm enough to feel human, and it already serves as the Swiss "signal" colour (swiss-motion lists `#FF5A00` as an option).

### How the accent coexists with each niche palette

| Niche | Ground + neutrals (the niche's own) | Where the orange goes | Never orange |
|---|---|---|---|
| lt-scams | cream paper `#EFE6D6`, dossier ink `#161A22`, overprint grey `#A99F8F`, fog `#DCD1BE` | the stamp (the verdict), the keyword in the caption bar, the money being taken | halftone fields, headlines, HUD, characters |
| lt-money | page `#EAE8E3`, paper `#FFFFFF`, ink `#111214`, greys `#C9C6BF` / `#8C8A85`, pencil graphite `#4A4743` | the one exception element: a digit, a bar, a price | pencil notes, people, grid, captions |
| lt-engineering | ground `#ECEAE5`, neutral three-tone materials, water slate `#A7B2BA`; blueprint insets `#173466`→`#244C92` with lines `#E8F0F8` | the tracked subject (one object), the subtitle chip, a pin dot on the subject | the blueprint (blue and white only), other objects, Isotype icons |

## 3. Logo concepts (round 1)

All three are variations on a lever: a bar resting on a fulcrum. The **fulcrum is always Lever Orange**. The bar or letters are ink on light grounds and paper on dark ones.

- **A · Pivot mark** (`logo_a.svg`, symbol only). An isosceles orange fulcrum with a straight ink bar resting on its apex, tilted 11° up to the right. The long arm (left) is pushed down and the short arm lifts, which is mechanical advantage in one shape. It reads down to 24 px. **Recommended as the badge.**
- **B · LT monogram** (`logo_b.svg`). The L's foot is the lever, tilted 6° on a tiny orange fulcrum. The T's crossbar is the beam, and the T stands on the lever as its load. Distinctive at 64 px and up. Below about 40 px the fulcrum turns into a dot.
- **C · Wordmark** (`logo_c.svg`). "LEVER THEORY" in Archivo 900. The V is a solid orange triangle (the fulcrum, point down so it still reads as V) with a thin ink bar crossing its upper third at 7°. Use it for the sting, the end card, channel art and the About page, never as a badge: it's unreadable under 120 px wide.

### Usage rules

- **Clear space** around any mark equals the fulcrum's height.
- **Minimum size**: A 24 px wide, B 20 px tall, C 120 px wide. Below these, use A.
- Never recolour the fulcrum, never change the tilt, never rotate, flip or stretch the mark, never add shadow, glow, gradient or outline, and never put the bare mark on halftone, footage-like texture or a busy diagram: use the badge tile.
- Never pair the logo with a second accent colour, and never set the name in another typeface.

## 4. Badge

- **The tile**: a rounded square (radius 16 % of its size) with the mark inside at 78 % width (A) or 64 % (B). Use an **ink tile** (paper bar, orange fulcrum) on light grounds and a **paper tile** (ink bar, orange fulcrum) on dark grounds. Code: `LT.badge(k, {size, tile})`.
- **In video**: **top-right**, 64 px tile, 48 px from the top and right edges (x 1808–1872, y 48–112). It stays the whole video except the sting and the end card. Every niche style keeps that corner free. Nothing else lives in the top-right 160×160 px.
- **On thumbnails (1280×720)**: **top-left**, 120 px tile, 40 px from the top and left edges (30 px at 320×180). **Never in the bottom-right 220×80 px** (YouTube's timestamp). That zone holds no text and no key subject at all.

## 5. Sting (3.95 s; redesigned 2026-11-26 after user review)

Logo A builds, then becomes the channel name exactly as on the banner. Source and build: `sting/` (`index.html`, `sfx.py`, `build.sh`; `?ground=` / `GROUND=` paper (default), scams, money, engineering, night). Outputs: `sting.mp4`, `sting_silent.mp4`, `strip.png`.

| Time | Picture | Sound |
|---|---|---|
| 0.00–0.30 s | The orange triangle (fulcrum) drops in and lands, no bounce | a punchy wooden slab impact: low body, short, soft attack, no click |
| 0.30–0.90 s | Pause on the triangle alone, so the impact can finish | (impact decays) |
| 0.90–1.65 s | The ink bar comes down flat onto the apex (1.15) and tips to its −11° rest with `cubic-bezier(.7,0,.2,1)`; it settles, no bounce | a warm low "hmmm" (≈98 Hz with soft 2nd/3rd partials), 0.15 s attack, gentle decay, low-passed; ends before the next sound |
| 1.95–2.55 s | The mark becomes wordmark C: the triangle turns over and shrinks into the V, the bar becomes the V's crossbar | a very soft whoosh |
| 2.35–3.10 s | The letters build outward from the V (nearest first), each rising out of the baseline; *Find the hidden lever.* rises under it (banner layout) | — |
| 2.95–3.95 s | Hold the finished wordmark ~1 s, then cut | — |

Sound is procedural (numpy + the library's `core/audio/sfx.py`; no samples, no AI audio), everything low-passed, each sound finished before the next. Master: about −16 LUFS integrated, true peak ≤ −1 dBTP (a sting, not dialogue). No music under it. The same motion every episode; only the ground changes per niche.

## 6. End card (1920×1080, the last 12–20 s)

- **Ground**: the niche's ground (scams: cream paper with the paper texture, no dots; money: page grey; engineering: pale ground with the dot lattice).
- **Left column** (x 96–760): wordmark C at 600 px wide, top at y 160. Under it, *Find the hidden lever.* in Archivo 500, 40 px, graphite, at y 300. A subscribe-element placeholder (a circle 220 px across) at x 96, y 560, with nothing drawn under it.
- **Right column**: two YouTube end-screen video slots, each 16:9, 720×405, at x 1104, y 120 and y 555. Keep the slot areas empty: no text, no motion behind them.
- One orange element only: the V in the wordmark. No badge on the end card.
- Narration ends before the end card. Music can carry over and fade with it.

## 7. Thumbnails (summary)

1280×720. The niche ground or Night. One huge line (four words or fewer) in Archivo 900, with orange on **one** word or number. One object, drawn in the niche style. The badge top-left. The bottom-right 220×80 empty. It must read at 320×180: check by scaling it down before it ships.

## Decision (user, 2026-11-26)
- Logo: **A (pivot mark)** is the channel icon, profile picture and in-video/thumbnail badge. **C (wordmark)** is used full-width on the end card and banner only. B is retired.

## Punctuation rule (user, 2026-11-27)
Never use em dashes (—) or en dashes (–) anywhere the audience sees them: on-screen text, labels, captions/SRT, titles, descriptions, pinned comments, thumbnails. Use a middle dot (·), a comma, a colon or a full stop instead. Checks: `scripts/check_script.py` and packaging reject them.
