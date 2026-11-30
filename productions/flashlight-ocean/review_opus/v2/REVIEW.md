# Re-review (v2): renders/final_mastered.mp4 (58.0 s)

Reviewer: Opus (a manual escalation the user approved). This is a diagnosis only; I edited no source files.

Evidence is in `review_opus/v2/`:

| Path | What it holds |
|---|---|
| `frames/` | 3 fps stills. Frame N sits at t = (N-1)/3 s. |
| `montage/m_XX.png` | 4 s per sheet. |
| `bounds/stack1-3.png` | Every cut, ±3 frames. |
| `full/` | Key frames, plus `s11_flash.png`, `s06_blink.png` and `loop_seam.png`. |
| `audio/` | `motion.txt`, `mom_*.txt` (momentary LUFS for the mix and the music stem) and `spectra.png` (mix on top, music stem below). |

v1 evidence is one level up, in `review_opus/`.

## Scores v1 → v2

| Category | v1 | v2 | Justification |
|---|---|---|---|
| Hook | 4 | **7** | **Better:** "WHAT IF… / YOU SHINE A FLASHLIGHT AT THE BOTTOM OF THE OCEAN" types on from frame 0. The hand is visible and the ignite lands at 0.35 s. **Still wrong:** the voice is silent for the first 0.35 s; the title is a dense 3-line block whose last line runs to x≈1075 with no right margin (`full/t1.0.png`); and the reflected face in the lens still reads oddly. |
| Storytelling | 6 | **7.5** | **Better:** "Now look back through their eyes", the fish-eye insert, the "click back to white" bridge, the Herring vent-shrimp fact and the corrected light claim close every logic gap from v1. **Weaker spots:** S06 is still abstract dots, and "may have blinded them" lands softly. |
| Composition | 5 | **6.5** | **Better:** the diver silhouette is readable now, the reaction bubbles are well placed, and S03 starts big. **Still wrong:** the S02 caption sits on the lens, S15's loosejaw is still small, and the title has no right margin. |
| Typography | 5 | **6** | **Better:** the glitch frame is gone, the echoing labels are gone, and captions switch zone 3 times (v1 had 7 jumps). **Still wrong:** two-word chunks, a wrapped orphan ("make."), lines ending on "that", the double-yellow highlight, and the highlight running 0.3 s ahead of the voice whenever a voice block starts. |
| Motion | 4 | **6.5** | **Better, and real:** depth counter, beam aim keys, the flake swinging away, a lanternfish crossing, the cone sweep, the jaw snap, the grenadier blink, the diver squint. **Still weak:** the S10 shrimp barely move, S06 is drifting dots, and the S11 "blind" flash is a grey veil. |
| Visual variety | 6 | **7** | **Better:** eye insert, window eyelids, bubbles, the counter and the red act. **Overused:** the eyelid slit-open appears 4 times, including on a POV shot. |
| Audio | 3 | **6** | **Better:** there is music now, 71 cues, ambience, and a master at -14.5 LUFS / -1.0 dBTP. **Still wrong:** see the Audio section below (hard-switched music, a duplicate layer, no music under the end card, a 0.3 s caption/voice offset, and Kokoro remains the ceiling). |
| Pacing | 5 | **6.5** | **Better:** runtime is 58 s, pauses vary (median 0.59 s) and the dead tail is fixed. **Still wrong:** 10 block-boundary pauses of about 1.0 s at almost every cut still give a stop-start rhythm, and S15 (4.9 s) and S10 (4.6 s) drag. |
| Originality | 7 | **7.5** | The fish-eye insert, the "inside the pupil" black and the reaction bubbles add character. |
| Cohesion | 6 | **7** | Reads as one piece. The eyelid wipe on the POV shot and the grey veil in S11 break the rules the film sets up. |
| **Overall** | **5** | **6.5** | A real, broad improvement. The script problems are solved. What's left is execution polish plus two ceilings: the voice and the music arrangement. |

## v1 issue checklist

| # | v1 issue | Status | Evidence / note |
|---|---|---|---|
| 1 | Hook frame 0 | **Fixed (mostly)** | `full/f0000.png`, `full/t1.0.png`. Remaining: the title's right margin and 0.35 s of voice silence at the start. |
| 2 | Dead tail / loop | **Fixed** | The end card holds 1.1 s, then the flashlight clicks off, then 0.4 s of black, then frame 0 (`full/loop_seam.png`). The seam works. |
| 3 | POV flip legibility | **Mostly fixed** | Fish-eye insert plus the spoken line (`montage/m_04.png`). S06's content is still abstract. |
| 4 | Red→white logic | **Fixed** | S17 adds "So you click back to white." |
| 5 | L05 overclaim | **Fixed** | Now: "light is something animals make." |
| 6 | 3,682 vs 3.5 km | **Fixed** | The counter runs 0 → 3,500 M during L02. |
| 7 | "Not a glimmer" | **Fixed** | The Herring 1999 line is used and is cited in the package. The S11 visual is still weak (see N2). |
| 8 | Kokoro prosody / gaps | **Partly fixed** | Synthesis now uses 11 blocks, not 18 lines, and pauses vary. But about 1.0 s pauses remain at 10 block joins, and it is still Kokoro. |
| 9 | Static scenes | **Mostly fixed** | S02, S09, S12, S15 and S16 now have motion. S10 and S06 still lack subject motion. |
| 10 | Flip white-out / mud | **Fixed** | Replaced by the eye push-in. There is now about 0.7 s of black inside the pupil, which works as an idea. |
| 11 | "Fist" silhouette | **Fixed** | Now a diver silhouette (`montage/m_06.png`). |
| 12 | Beam looks like khaki | **Fixed** | Cream core, much brighter. |
| 13 | Marine-snow "cloud" | **Partly fixed** | Now reads as a lumpy blue biscuit or sponge. It is better, but still not "snow". |
| 14 | Tiny subjects | **Partly fixed** | S03 is fixed. S15's loosejaw is still about 30 % of the width. |
| 15 | Diver missing for 22 s | **Fixed** | Bubbles in S08, S09 and S14. |
| 16 | 1-frame glitch at the S19 cut | **Fixed** | `bounds/stack3.png`, last row. |
| 17 | Caption pre-roll / zone jumps | **Partly fixed** | 3 zone switches now. There is still 1-2 frames of pre-roll (for example "Lights like yours" on S10's last frame), which is minor. |
| 18 | Orphans / bad breaks | **Partly fixed** | "light." and "you." are gone. New problems: "Nothing you / can see / is looking back", "No sunlight / reaches this far", "and eyes that / can see it.", "Its dinner / never sees…", and a 2-line wrap that leaves "make." alone (`montage/m_05.png`). |
| 19 | Labels echo captions | **Fixed** | Labels removed. |
| 20 | Highlight ambiguity | **Not fixed** | Key words and the spoken word are both sun yellow ("light … animals"). |
| 21 | Caption on the lens | **Partly fixed** | S17 moved to the high zone. S02 still has "kilometers down," over the lens glow (`montage/m_01.png`). |
| 22 | Music / bed | **Partly fixed** | See the Audio section and N5. |
| 23 | Sparse SFX | **Fixed** | 71 cues; visible as tonal blips, the riser and the bells in `audio/spectra.png`. |
| 24 | Loudness | **Fixed** | -14.5 LUFS, -1.0 dBTP, LRA 4.3. |

**Tally:** 12 fixed or mostly fixed, 9 partly fixed, 1 not fixed, 0 regressed.

## Audio

**Mix balance.**
- Voice plus music (momentary) sits around -11 to -17 LUFS.
- In the gaps the mix sits around -20 to -29 LUFS. In v1 the gaps fell to about -31.
- Measured gap RMS is -24 to -28 dBFS. Most of that energy is below 150 Hz, which phone speakers don't reproduce well, though the music adds real mid-range now (up to about 2.5 kHz; see the stem in `spectra.png`).
- Voice versus music under the voice is roughly 10-12 dB. That ratio is good.

**Does the music suit the piece?** Partly. "Eyes of the Ocean" is a sparse, dark ambient pad with no pulse. It fits the lonely opening and the creature act. It cannot carry the comic turns ("Most.", "One star. Too bright."), and that end button has no music at all: the stem is silent from 53.5 s to the end.

**How the stem is built is the weak point.** `assets/music/build_music.py` sets the levels with `if(lt(t,…))` gain expressions. Those are instant on/off switches with no fades. The consequences:

- The main track enters at 15.8 s at full level, mid-phrase. The stem jumps from silence to about -18 LUFS in under 0.5 s.
- At 35.85 s the main track cuts straight to the dark alternate, low-passed at 600 Hz.
- The "build" for 48.9-53.3 s overlays the *same* track offset by 30 s. Two unsynchronised copies of one harmonic loop risk a pitch or harmonic clash.

I can't hear the file, so this is inferred from the code and the spectrum. Have someone listen to 35.5-36.5 s and 49-53 s.

**Paragraph-mode pauses.**
- From the word timings, the 26 pauses longer than 0.12 s range from 0.18 to 1.19 s, with a median of 0.59 s. Inside a block they read as natural.
- At every block boundary the pause is about 1.0 s: on→Three, back.→Now, eyes.→Down, flinch.→A, them.→So, coming.→So, and others. These are not chosen beats; they come from scene padding.
- Only the pauses around "Most." and before "The deep" are deliberate.

**Sync.**
- Silence detection on `render/public/flashlight-ocean/voice.wav` shows each block's speech starts 0.28-0.39 s *after* its caption start: 0.35, 2.32, 13.46, 16.14, 29.25, 36.32, 41.77, 49.20, 53.00 and 55.17 s, against caption starts of 0.0, 2.0, 13.15, 15.8, 28.95, 36.05, 41.45, 48.92, 52.7 and 54.85 s.
- Kokoro leaves a leading silence on each block, and the aligner ignores it.
- **Effect:** the karaoke highlight runs 0.3 s ahead of the voice at every scene start, and the voice starts 0.35 s into the hook.

## New issues

**N1 (major, harness).** Block-start offset of 0.3 s between captions and voice, as shown above.
- **Fix:** in `studio/voice/align.py` (or the block assembler), measure the leading silence of each block (silencedetect at -40 dB) and either trim it from the WAV or shift that block's word times by it.
- **Also:** shorten the block-join pauses to 0.35-0.5 s, except at the marked beats.
- **Expected effect:** about 3 s shorter and noticeably tighter. +0.4.

**N2 (major).** The S11 "blinded" flash is a flat grey veil over about the last 0.25 s (frames 1036-1043, `full/s11_flash.png`). It reads as washed out, not dazzling: the same mud problem as the v1 flip.
- **Fix:** a white (#FFF4D6) burst at 85 % opacity for 3 frames, then a hard cut to black for 4 frames. Put it on "blinded", not on the trailing "them". +0.15.

**N3 (minor/major).** The eyelid slit-open is used on S06, S09, S13 and on the POV shot S17. On S17 it is wrong in meaning: it is *your* view, not an animal's eye. It also leaves near-black frames carrying only a caption (48.93-49.2 s).
- **Fix:** keep the slit for animal views only. Bring S17 in with a hard cut plus the click. +0.1.

**N4 (minor).** The hook title's last line, "BOTTOM OF THE OCEAN", reaches x≈1075, with no right margin. It reads as cramped.
- **Fix:** in `LensCloseup.tsx`, set the title size so the widest line is at most 920 px wide (about 0.85×), or re-break the title as "WHAT IF… / YOU SHINE A FLASHLIGHT / AT THE OCEAN FLOOR". +0.1.

**N5 (major, harness).** The music arrangement problems from the Audio section.
- **Fix in `build_music.py`:**
  - Replace the `if()` gain steps with `afade` / `acrossfade` of 120-300 ms.
  - Start the main track at a phrase boundary, using the track's own bar points or a hand-picked offset.
  - Drop the duplicate-track overlay and build tension with a riser or volume automation instead.
  - Keep a low pad (main track low-passed at 800 Hz, -26 LUFS) under the end card and land a resolving note on "Too bright."
  - Optionally add a light pulse (sub plus tick at about 90 bpm) under the creature act so the comedy has a tempo.
- +0.4.

**N6 (harness, QA).**
- **Problem:** the stillness gate uses whole-frame difference. Slow global zoom or drift of a grainy background passes it even when the subject is frozen. Background pixels change by up to about 10 levels per frame here, and S10 passes although the shrimp barely move.
- **Fix:** measure the difference inside the subject's bounding box (templates can export subject rects) or over the centre 60 %, with global camera motion compensated (for example ffmpeg `deshake`, or comparing frames after undoing the known zoom). Report "subject still %".

**N7 (minor).** S10 shrimp swarm: 4.6 s with the shrimp barely moving.
- **Fix:** the shrimp jostle (±6 px seeded wobble, antenna sway). When the beam arrives at 30.3 s, the swarm recoils away from the star (−40 px, ease-out 0.4 s) and the back patches flare one by one (stagger 2 frames). +0.15.

**N8 (minor).** S06 is still "blue dots in a circle". Narration says animals make light, but we see no animals.
- **Fix:** turn 3 of the dots into the creatures that make them: a jelly outline, a lanternfish belly row and a squid silhouette. Each appears on its flash. +0.15.

**N9 (minor, packaging).** The description says "Every eye down there is built for blue", which contradicts the film's own "Most". The top title candidate uses "Hate", and the judge already marked its accuracy at 6.
- **Fix:** change the description line to "Most eyes down there are built for blue." Prefer a front-loaded "What If" title, for example "What If You Shine a Flashlight at the Bottom of the Ocean?".

**N10 (minor).** Caption chunker regressions (see issue 18 above).
- **Fix in `studio/captions.py`:**
  - Minimum 3 words per chunk unless the script line itself is shorter.
  - Never end a chunk on "that", "you", "the", "a", "can" or "never".
  - Never let a 2-line wrap leave a single word on its own line: rebalance or shrink to 76 px.
- +0.15.

## Remaining path to 9

Ordered by impact per effort. The tags in brackets say whether a fix belongs to the reusable **harness** or only to **this video**.

1. **[harness] Fix the voice block offset and tighten the block joins** (N1). This fixes karaoke sync, the 0.35 s silent hook and the stop-start pacing in one change. Pacing +0.5, Audio +0.3.
2. **[harness] Rebuild the music stem properly** (N5): crossfades, phrase-aligned entry, no duplicate layer, a bed plus resolve under the end card, and an optional pulse in the creature act. Audio +1.
3. **[this video] Upgrade the voice: the user's recording or ElevenLabs** (v1 #8, still open). Kokoro's flat delivery is now the biggest single ceiling on "Most.", "The deep just saw you" and "Too bright." Audio +1, Hook/Story +0.3. *Structural, in the sense of a re-record and re-time, but the pipeline already supports it.*
4. **[harness] Caption fixes** (N10, v1 #20 and #21): minimum 3 words, no dangling words, no single-word line on a wrap, one yellow (the spoken word only), and a collision check so no caption sits on the S02 lens. Typography +1.
5. **[this video] Subject motion in S10 and S06** (N7, N8), plus the S11 white burst (N2) and the S15 loosejaw at 1.6× scale. Motion +1, Composition +0.5.
6. **[harness] A subject-level stillness metric** (N6), so the QA gate catches item 5's class of problem automatically.
7. **[this video] Polish:** title margin (N4), slit wipe only on animal views (N3), a marine-snow flake that reads as snow (ragged, translucent, with strands), and the package wording (N9).

**Estimate:**
- Items 1, 2, 4, 5 and 7 are tweaks and rebuilds of existing parts. They take the film to about **8**.
- **9 needs item 3**, a human or ElevenLabs voice, plus the music rebuild done with real musical judgement. That second part needs a human listen; it can't be judged from spectra alone.
- No scene needs a story-level rewrite any more.

## What works now (don't touch)

- **Hook card** and the ignite at 0.35 s.
- **Depth counter.**
- **Fish-eye flip insert** and the "Now look back through their eyes" line.
- **Diver silhouette** inside the animal views.
- **Reaction bubbles**, with the expressions reading clearly: shocked, offended and worried.
- **Story beats:** the red → "Most." → loosejaw run, the jaw snap, and "So you click back to white."
- **S17-S18 eyes reveal.**
- **End card and loop:** the review card, the click-off and the black loop seam.
- **Herring 1999 fact.**
- **Loudness/peak master.**
- **SFX density.**
