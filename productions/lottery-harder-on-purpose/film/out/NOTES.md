# Film notes: They Made the Jackpot Harder to Win on Purpose

Lever Theory · lt-money. Film builder run `lotto_film1`, 2026-11-27.

## Deliverables (this folder)

| File | What it is |
|---|---|
| `film.mp4` | 6:35.75 (395.75 s). 1920×1080, 24 fps, H.264 High yuv420p (BT.709), AAC-LC 48 kHz stereo. Narration 0–389.35 s, then the end card 389.75–395.75. |
| `poster.jpg` | 1920×1080 frame at 202.6 s (L36: the sign at $1.5 billion, the one orange element) |
| `contact_sheet.jpg` | one frame every 5 s, 8 columns |
| `captions.srt` | full narration for YouTube CC, built from `brief/words.json` (122 cues, ≤ 42 characters per row, 2 rows max) |
| `events.json` | sound events exported by the page (it drives the foley) |
| `mix_report.json` | voice vs music levels measured on the stems |

## Measured

- Loudness: **−14.0 LUFS integrated**, **−1.6 dBTP true peak**, LRA 2.4 LU (ffmpeg ebur128, peak=true, on `film.mp4`).
- Voice over music under speech: **+15.1 dB** RMS (brief asks ≥ 6). The music is ducked ~10 dB by a sidechain on the narration.
- Narration sync: cross-correlation against `brief/narration.wav` gives **0.0 ms** offset at L01, L24, L58 and L68 (`tools/synccheck.py`). The voice is the untouched WAV: no TTS, no processing, no time edits.
- Motion: `freezedetect` at the QA's noise level (n = 0.003) finds no hold over 2.1 s before the end card. The one longest is 2.08 s at 47.5 s, where the date and a rule are still drawing in. The end card's dot-lattice drift sits below that threshold by design (BRAND §6, "quiet").

## What is where

- `TREATMENT.md`: structure, signature shots, cue map, sound table, type.
- `styleframes/`: the four key moments (hook 2.4 s, ball swap 7.9 s, $50,000 sweetener 134.9 s, ≈ $1 payoff 374.2 s), rendered with the real page.
- `index.html` + `src/`
  - `engine.js`: word times, music grid, scenes and wipes, statement layer, caption rows, badge.
  - `props.js`: ticket, discs, crowd, sign, ladder, quote, cells.
  - `sA.js`–`sF.js`: chapters A–F (one scene per beat) plus the end card.
  - `script.js`: the key phrase shown for each line.
  - `registry.js`: the scene registry.
- `nudge.json` + `tools/holds.py`: holds detected in the proxy. Inside each detected hold the page pushes the camera in on every other beat, capped at 3 % per scene.
- `audio/mix.py`: voice + music cue map + duck + procedural foley. `audio/captions.py` writes the SRT.
- `build.sh`: one-command rebuild. `sh build.sh` renders the final; `sh build.sh proxy` renders 960×540 for review. It checks free disk first and copies the style parts in from `harness/style/`.

## Sound

- **Music (all CC0).**
  - Main: "Tuesday Vibraphone" by Pro Sensory (user pick). Pass 1 runs from bar 0 under A+B and enters under L02, not the hook. Pass 2 starts at 330.26 s and is low-passed and lower so it doesn't read as a repeat. It opens up at L61 and hard-stops on the downbeat at 374.30 s, before the lever is named (L66). Pass 3 starts from bar 32 under L68 and fades over the end card.
  - Lift: "Cozy Puzzle In-Game 1" (MintoDog), under C and D, one seamless loop.
  - Calm: "Cozy Puzzle In-Game 2" (MintoDog), under E.
- **Silences.** The L01 hook has no music, and L66–L67 play without music.
- **Foley.** All procedural (numpy + lemo `core/audio/sfx.py`): letterpress clack, paper slide, pencil scratch, felt tap, tick, knife, and a sine glide on the orange stretch. No samples, no AI audio.
- **Credit lines** for the description:
  - Music: "Tuesday Vibraphone" by Pro Sensory, CC0.
  - "Cozy Puzzle In-Game 1" and "Cozy Puzzle In-Game 2" by MintoDog, CC0.
  - Type: Archivo (Omnibus-Type, SIL OFL 1.1).
  - Grid, ease, pencil and figure techniques after Lemo-Opuscar swiss-motion / dataviz / pictogram-motion (MIT).

## Deviations from the brief, and why

1. **No sting.** L09 → L10 has a 0.58 s gap. A 2 s cut-down would need silence inserted into the narration, which moves every later word off `words.json` and breaks the onset acceptance check.
2. **"≈ $1", not "≈ $1.05", on the payoff.** The voice says "about a dollar". The worked figure is $1.056, which would round to $1.06, not $1.05. So the screen uses the voice's rounding, as the rounding rule asks.
3. **Spoken rounding wherever the voice rounds:**
   - "about $490M cash" (not $491M, per the fact-check's narration-vs-visual note)
   - "roughly $790M on the sign"
   - "about $3.70" (voice: "three dollars seventy")
   - "about 1 in 32 → 1 in 25"
   - "roughly 1 in 12 million"
   - "nearly a fifth" and "×1.4" / "about 40%"

   Exact record figures appear only where the voice doesn't round them: the two jackpot odds, the third-prize odds, $1,586,400,000, $327,835,000, the Mega Millions odds, and $528.8M.
4. **End card is about 6 s,** as the brief asks; BRAND §6 says 12–20 s. It is the BRAND card on the money ground: wordmark C, the line, empty end-screen slots, the dot lattice.
5. **The badge enters at 2.9 s,** not frame 1 ("open on the hook with no logo first"). It stays until the end card.
6. **Member-lottery tiles (L49) are drawn as a route,** 80¢ → "nonprofit group" → "the lotteries that own the game", not as a grid of tiles. Any tile count would have been an unsourced number.
7. **No intermediate jackpot values on the climbing sign (L14, L20, L32, L42, L66).** The growth is a fill level. Only figures from the script appear as numbers.

## Unsure / for the preview

- **The helpline caption on the end card,** "Gambling problem? Call 1-800-GAMBLER (US).", follows the script's ending note: a responsible-gambling line in the description and a small end-card caption. It is not from the research file. Remove it if you prefer the description only.
- **Camera nudges during holds.** Tiny stepped push-ins inside holds keep every stretch moving; they are on the beat, use the precise ease and are capped at 3 %. If any read as fidgety, the per-scene cap in `engine.js` is one number.
- **Dates on screen come from the research file:** July 8 and July 16, 2015; October 1, 2015; Oct 2–4, 2015; Nov 4, 2015; Jan 13, 2016.
- **The study chart (L30–L31) is a schematic** of the finding's direction: sales rise with the jackpot, and second-prize changes leave sales flat. It is not plotted data, and its axes carry no numbers.
