# Film brief — lottery-harder-on-purpose

**Topic:** They Made the Jackpot Harder to Win on Purpose
**Promise:** why Powerball's operators made the jackpot about two thirds harder to win in 2015, in their own words, and what a two-dollar ticket buys now
**Thumbnail words:** HARDER ON PURPOSE
**Duration:** 6:29.9 (389.91 s), 68 lines, 6 chapters
**Narration source:** 06_audio/voice_final.wav

## Read before you build
- `harness/style/lt-money/STYLE.md` — the approved look (sha256 5f012f62cde8)
- `harness/style/lt-money/style.json`, `DEMO.md`, `frame/` — line, size, reference frame
- `harness/style/lever-theory/BRAND.md` — badge rules, logo files, Archivo

## Rules
1. No AI imagery and no stock footage: every frame is code-drawn or a still you author.
2. One accent colour only, as STYLE.md defines it; everything else stays neutral.
3. Type is Archivo only. Badge placement exactly as BRAND.md states.
4. Use `narration.wav` as the voice track — do not regenerate TTS. Its word times are in `words.json`; build visuals to those times, not to estimates.
5. Render 1920x1080, dialogue at −14 LUFS integrated, true peak ≤ −1 dBTP.
6. Deliver `film/out/film.mp4`, `film/out/poster.jpg` and a contact sheet (`film/out/contact_sheet.jpg`).
7. Do not invent facts, numbers or species that are not in the script.

## Inputs
| file | what it is |
|---|---|
| `narration.wav` | the spoken narration; this IS the voice — never regenerate TTS |
| `words.json` | every word with start/end, line id and chapter |
| `lines.json` | line id, text, start, end, chapter, emph words |
| `chapters.json` | chapter title, start/end, re-hook line, loops planted/paid |
| `script.md` | the script with measured timings |
| `packaging.json` | title, thumbnail text, promise, niche (null = not chosen) |
| `music.json` | picked track with licence/credit, or null |
| `style.json` | approved style record + hashes |

## Music
`assets/music/tuesday-vibraphone/tuesday_vibraphone.mp3` — Music: "Tuesday Vibraphone" by Pro Sensory, CC0 (no credit required; given anyway).
