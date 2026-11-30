# STAGE 7: VOICE + TIMELINE
**Role** orchestrator (Tier 1) reviews; everything else is Tier 0 commands. **Reads** `03_script.json`, `05_storyboard.json` (v2). **Writes** `06_audio/{voice.wav,voice_final.wav,timing.json}`, `07_timeline.json` (schema `schemas/timeline.schema.json`), `render/public/<slug>/voice.wav`, the music stem.

## Steps
1. Voice: `studio voice <slug>` (`--provider kokoro|elevenlabs|own`, `--audio <recording>` for `own`, `--force` to re-synthesize). Default provider/voice come from the script's `voice` block; kokoro runs `mode="paragraph"` (one call per `block`, script pauses honoured). It writes `06_audio/voice.wav` + `06_audio/timing.json` (segment_times, words, blocks, duration, a cache hash of script text + voice settings), loudness-normalises the voice alone (`loudnorm=I=-16:TP=-1.5:LRA=7`, 48 kHz) to `voice_final.wav`, and publishes the copy to `render/public/<slug>/voice.wav`. Print block gaps; they must be 0.35-0.6 s except marked beats. Re-running with an unchanged script is a cache hit.
2. Timeline: `studio timeline <slug>` — no generated builder anymore. It reads the script (+ per-line `emph`), the storyboard v2 (props + anchors + sfx + end + music_plan) and `06_audio/timing.json`, and writes `07_timeline.json`:
   - scene `start` = its first line's start (S01 = 0), `end` = next scene's start; the last scene ends at its `end.anchor` + `hold`.
   - every anchor resolves to scene-local seconds of the spoken word (`{line, word, offset}`), then merges into `props` (dotted paths reach into lists: `"eyes.0.at"`); derived anchors reference earlier anchors; `clamp_min`/`clamp_max` enforce floors/ceilings (e.g. `flashAt` ≥ 0.6).
   - captions: `caption_lines(words, segment_bounds=[line spans])`, then `emph: true` on the ≤ 1 word per line the script marks.
   - `sfx` cues resolve to absolute seconds (scene-local or anchor `at`, `repeat {count, every}` expansion), sorted, clipped to the duration; max cue gap printed (fail > 5 s).
   - `music_plan` anchors resolve to absolute seconds; `music: {src: "music/stem.wav", volume 1, open 1, duck: []}`; `bed` duck pairs come from the measured voice blocks.
   - Acceptance checks run automatically: schema valid, scenes contiguous, every scene ≥ 1.0 s, every anchor word found in its line (missing ones listed with nearest candidates).
3. Music: `studio music <slug>`; copy `06_audio/music_stem.wav` to `render/public/music/stem.wav`.

## Acceptance (Tier 0)
Timeline validates against the schema; scenes are contiguous (no gaps/overlaps); every scene ≥ 1.0 s; `durationSeconds` = last scene end; max block-start voice offset ≤ 0.1 s; `studio music` reports max gain step < 3 dB/50 ms; cue gaps < 5 s.

## Worked example
Pilot (`flashlight-ocean`): `studio voice` → 50.2 s voice; `studio timeline --storyboard 05_storyboard.v2.json` → S01 1.77 s (hook gap 1.0 s); S14 "Most." 1.26 s (pause_before 0.6 on the next line); S19 `headlineAt` = `{line L20, word bright, offset -0.1}`, `offAt` = `{from: headlineAt, offset 1.6}`, `end {anchor: {from: offAt}, hold 0.4}` → duration 51.21 s.

## Failure modes
Per-line Kokoro calls (metronomic 1.0 s gaps); captions built from raw Whisper text; hand-written `tools/build_timeline.py` per production (dead — the storyboard's anchors ARE the builder now); scene times from estimates instead of measured words; anchors pointing at words the timing never heard; stem with `if(lt(t,..))` gain steps; the same track layered with itself; no music under the end card.

## Lessons (video #2): music
- Order: voice (`studio voice`) runs right after script approval, BEFORE stage 5.
- Shortlist 3 tracks by the user's stated feel using the SOURCE PAGE's own tags/description; read the licence on the page; prefer CC0, CC BY needs its credit line in the catalog and the description. Make a 25 s `audition.mp3` per candidate and let the USER choose: models cannot hear. Do not pick the primary by measured dynamics.
- Then arrange the chosen track from measurements (per-second RMS/centroid); a level-flat track gets its arc from section choice, level, low-pass and accents.
- Every downloaded file is catalogued or deleted (`tests/test_music_catalog.py`). Replace the topic's ambience bed too (the pilot's ocean bed is not a default).
