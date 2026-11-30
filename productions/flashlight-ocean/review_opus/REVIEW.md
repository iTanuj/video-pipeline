# Independent review: "What If You Shine a Flashlight at the Bottom of the Ocean?" (renders/final.mp4)

Reviewer: Opus, as a user-approved manual escalation. This is a diagnosis only. No project source was edited.
Evidence lives in this folder:
- `frames/f_NNNN.png`: 3 fps, frame N is at t = (N-1)/3 s.
- `montage/m_XX.png`: 12 frames = 4 s per sheet. m_01 covers 0-3.7 s, m_02 covers 4-7.7 s, and so on.
- `bounds/stack1-3.png`: every scene cut, ±3 frames.
- `full/`: full-resolution key frames, `full/flip_seq.png` (frames 440-476) and `full/n1667.png`.
- `audio/`: `mom.txt` (momentary LUFS), `motion.txt` (frame-difference per frame), `spectrum.png`, `waveform.png`.

## Scores

| Category | Score | One-line justification |
|---|---|---|
| Hook | **4** | Frame 0 is a dim, static, ambiguous object (it reads as a robot face in a porthole on a pedestal). Nothing moves until 1.09 s. There is no premise text, and "Switch it on." carries no stakes. |
| Storytelling | **6** | The shot/reverse-shot structure, the "Most." turn, the loosejaw and the review-card button are genuinely good. But the POV flip is unreadable to a first-time viewer, the red-to-white logic has a hole, "You are not a glimmer" is a soft line, and one claim overreaches. |
| Composition | **5** | S12, S14, S16, S18 and S19 are strong. S03 is a speck, S06 is abstract dots, S15 is a tiny subject, the arm silhouette in S07/S08 reads as a rook or pillar, and captions sit on the lens in S02/S17. |
| Typography | **5** | Lilita with a stroke is consistent and legible. But there are orphans and bad breaks, captions jump between top and bottom on 9 cuts, 5 labels echo the caption word for word, the highlight logic is muddled, and there is a one-frame caption glitch. |
| Motion | **4** | Frame-difference shows S06/S09/S12/S15/S16 are 60-84 % still frames. The flip whites out and then goes muddy grey. Characters barely act; most "motion" is particle drift. |
| Visual variety | **6** | Window shapes vary and the red act is a real palette shift, but about 75 % of the runtime is navy on navy and the light never looks like light. |
| Audio | **3** | There is no music. The bed sits below 200 Hz at about -31 LUFS, so it is inaudible on a phone. The SFX are raw oscillator tones, with 8-10 s stretches without any. Integrated loudness is -15.9 LUFS against a -14 target. There are 15 identical ~0.9 s voice gaps. |
| Pacing | **5** | Average scene length (3.2 s) is fine. But S02 is a near-static 6.8 s, S15 is a static 5 s, the cadence is a metronomic line-gap-line, and the tail after the punchline is 3.3 s of dead air. |
| Originality | **7** | The animal-vision reverse shots, the "invisible red beam" ghost outline and the one-star review are original. Nothing looks like generic AI. |
| Cohesion | **6** | One flat-vector world with a consistent diver. It is broken by the flip mud, the caption zone jumps and the unexplained switch back to white light. |
| **Overall** | **5 / 10** | The concept and script skeleton are 8-level. The execution of sound, motion and the opening is 4-level. |

---

## What's wrong

Severity: **B** = blocker, **M** = major, **m** = minor. "Gain" means the estimated gain in the overall score if this issue is fixed on its own (the gains overlap).

### Packaging and hook

**1. The opening frame doesn't stop a scroll (B, gain +0.6)**
- **Where:** 0.0-1.1 s, S01.
- **Evidence:** `full/t_0.0.png`, `montage/m_01.png`.
- **Problem:** Frame 0 is a desaturated navy lens on a rectangular barrel with a reflected face. On a phone it reads as a robot in a porthole, not a flashlight. Motion is about zero until the ignite at 1.09 s. The premise ("bottom of the ocean", "flashlight") is never stated on screen, and spoken only obliquely at 2.3 s.
- **Fix, `LensCloseup.tsx` and the timeline:**
  - Start the voice at 0.0 s (lead 0.4 → 0.0).
  - Move `igniteAt` 1.09 → 0.35 so the click and flare happen inside the first half-second.
  - Show the gloved hand gripping the barrel in frame 0, with the barrel angled about 20° rather than a front-on pillar, so "flashlight" reads instantly.
  - Add a huge rounded hook title for 0-2.2 s, top zone y 200-520, Lilita 120-140 px, 2 lines: **"FLASHLIGHT. / OCEAN FLOOR."** or **"3,682 m DOWN. / LIGHTS ON."**, wiping in left to right. This is the Awaken-style title the channel needs.
  - Rewrite L01 to state the premise: *"You switch on a flashlight at the bottom of the ocean."* (12 words, about 2.6 s), or keep "Switch it on." and pair it with the title.

**2. Dead tail and no loop (M, gain +0.4)**
- **Where:** 57.1-60.4 s, S19.
- **Evidence:** `montage/m_15.png`, `m_16.png`, `frames/f_0178.png`. Motion-diff stays below 0.5 for 3 s, and the audio is the bed only (about -26 LUFS).
- **Problem:** After "Too bright." lands, 3.3 s of an idle sway. Shorts viewers swipe here, which counts against completion. The last frame (card plus diver) has no relationship to frame 0, so there is no replay hook.
- **Fix, `EndCard.tsx` and the timeline:**
  - Hold for 0.9 s after the headline completes.
  - Then the diver sheepishly clicks the flashlight **off**: click SFX, beam gone, 4 frames of black. End at about 58.4 s.
  - Frame 0 is the same black, followed by "Switch it on." and the click. The off-click flows straight into the on-click, which makes a seamless loop.
  - The duration drops to about 58 s.

### Script and voice

**3. The POV flip is not legible on first viewing (B, gain +0.6)**
- **Where:** 14.8-24.2 s, S05-S07.
- **Evidence:** `full/flip_seq.png`, `montage/m_05.png`, `m_06.png`, `bounds/stack1.png` (last row).
- **Problem:** We cut from our beam to a blue circle full of dots, with dark blobs in the corners. Nothing says "you are now inside an animal's eye". The narration ("Most animals down here make their own light") doesn't say it either. The viewer has no idea whose view this is for about 9 s. This is the single biggest swipe risk in the film.
- **Fix:**
  - **(a) Transition.** End the flip on an *outside* shot: a fish's big eye in profile, filling the frame, with your far beam reflected in it as a tiny star. Then push into the pupil and land in the round window. This needs a 0.6 s insert in `FlipTransition.tsx`, reusing the Fangtooth or Lanternfish head from `Creatures.tsx` at scale 4.
  - **(b) Window.** Give the S06 window a visible eyelid/iris rim with a pupil-shaped slit mask, and blink it once at 16.2 s (a 4-frame close and open on the window mask in `Window.tsx`).
  - **(c) Script.** Change L05 to make the switch explicit: *"Now look back through their eyes."* (6 words, about 1.4 s) before "Most of the light down here is made by animals. It's usually blue."
  - This is a structural change.

**4. A logic hole between red and the finale (M, gain +0.2)**
- **Where:** 48.4-51.3 s, S16 to S17.
- **Evidence:** `bounds/stack3.png` (row 5).
- **Problem:** You switched to red to be invisible. In S17 the beam is white again with no explanation, and "the deep just saw you" only works if the white light is back.
- **Fix:** At the start of S17, the hand flips the red filter *off*: a 0.3 s red-to-white wipe on the beam (`PovBeam` prop `filterOffAt: 0.1`) with a click SFX. Optionally add a 3-word line, *"Red shows nothing."*, before "You came to see the deep."

**5. A claim overreach in L05 (M, facts)**
- **Where:** 15.8 s.
- **Problem:** "Most animals down here make their own light." The research (C10) is explicit that the roughly 75 % figure is Monterey Bay, surface to 4,000 m. Only about half of fishes produce light, and 20-40 % below 2,000 m were undefined. At 3.5 km, "most animals" isn't supported.
- **Fix:** *"Down here, almost all the light is made by animals. It's usually blue."* This is supported by C10 ("nearly the only light") and keeps the premise un-hedged.

**6. The on-screen number contradicts the spoken one (M, gain +0.1)**
- **Where:** 9.1-11.9 s, S03.
- **Evidence:** `montage/m_03.png`.
- **Problem:** The voice says "three and a half kilometers" while the readout says "3,682 M", during a *different* line ("No sunlight reaches this far"). Two numbers, one fact, and the wrong moment.
- **Fix:** Pick one. Either have the readout tick from 0 to 3,682 M during L02 in S02 and say "Three thousand six hundred metres down", or change the readout to "3,500 M". Remove the readout from S03.

**7. "You are not a glimmer." is a soft, ambiguous line (M, gain +0.2)**
- **Where:** 35.1 s, S11.
- **Evidence:** `montage/m_09.png`, `m_10.png`.
- **Problem:** It is a negative statement, and it is abstract. The JUST LIGHT label on screen says something different at the same time.
- **Fix, option 1:** Verify and add the real finding: Herring, Gaten & Shelton 1999, *Nature* 398:116, "Are vent shrimps blinded by science?", which reported retinal damage in *Rimicaris* after submersible lights. If it's confirmed, the line becomes *"Lights like yours have blinded them."* That is a real fact, it fits the premise, and it is the strongest beat available.
- **Fix, option 2:** If the paper can't be verified, use *"To that eye, you're the sun."*
- Either way, drop the JUST LIGHT label, or make it the label (VENT SHRIMP → JUST LIGHT is fine). Don't run both a label and the line.

**8. Kokoro prosody and the metronomic gaps (M, gain +0.5)**
- **Where:** The whole film.
- **Evidence:**
  - `audio/mom.txt`: the momentary level drops to about -31 LUFS between all 18 lines.
  - `07_timeline.json`: the gaps are 0.82-0.98 s almost everywhere.
  - `06_audio/seg_000-017.wav`: one TTS call per line.
- **Problem:** Synthesising each line separately resets the intonation, so every line starts and ends the same way. Combined with identical ~0.9 s gaps, you get a robotic line-pause-line rhythm. The comic beats ("Most.", "One star. Too bright.") depend on timing and attitude that per-line Kokoro won't give. About 13 s of the 60 s has no voice and no music.
- **Fix:**
  - **(a)** Re-voice. The user's own recording is best for comic timing; ElevenLabs is second. If Kokoro stays, synthesise in 4 paragraph blocks (S01-S04, S06-S11, S12-S16, S17-S19), not per line.
  - **(b)** In the timing builder, set gaps to 0.20-0.35 s by default. Allow longer only at the deliberate beats: before "Then nothing." 0.5 s, before "Most." 0.6 s, before "The deep just saw you." 0.5 s, and before "One star." 0.4 s.
  - Expected runtime is about 50-52 s, which is better for completion.
  - Harness-level: `studio/voice/*` gets block synthesis plus a per-beat pause map from the script, instead of the fixed 0.3 s + scene pad.

### Visuals and motion

**9. Static scenes (B, gain +0.8)**
- **Where:**

  | Scene | Time | Duration | Still frames |
  |---|---|---|---|
  | S02 | 2.3-9.1 s | 6.8 s | near-zero motion, mean diff 0.39 |
  | S06 | — | — | 79 % |
  | S09 | — | — | 84 % |
  | S12 | — | — | 78 % |
  | S15 | 43.4-48.4 s | 5.1 s | 74 % |
  | S16 | — | — | 60 % |

  Source: `audio/motion.txt`, reduced per scene in this review.
- **Evidence:** `montage/m_02.png`, where all 12 frames are effectively identical; `m_08.png` (S09); `m_12.png` (S15).
- **Problem:** Apart from caption changes, the image doesn't change for 3-7 s at a time. These scenes don't follow the plan's "something changes every 1.5-2 s" principle.
- **Fix, per scene:**
  - **S02 (PovBeam.tsx / MarineSnow):** The macro flake slowly tumbles (rotate 0 → 25° over the scene) and sinks 60 px. The camera eases from the wide cone into the flake by 3.6 s ("Marine snow") with a 1.0 → 1.35 zoom. At "Then nothing." (7.3 s) the beam swings off the flake to empty black (aim +20°, easeInOut 0.5 s). The scene then *ends on the emptiness*.
  - **S06:** Bioluminescent dots pulse in staggered bursts synced to "make their own light" (3-4 flashes, each a 6-frame core-and-ring pop), plus one lanternfish crossing with its belly lights.
  - **S09:** The grenadier performs a deadpan act. One slow blink at 28.7 s ("doesn't even flinch") and a tiny unbothered fin flick. Its body drifts across 120 px. The beam sweeps over it.
  - **S12:** The diver's anticipation. Squint at the bright white (0.3 s), slide the filter (already there), then a smug eyebrow raise and a small nod at the click. Mood keyframes: worried → determined → smug.
  - **S15:** Cut S15 to 3.2 s, or animate it. The red cone sweeps 15° across the crustacean while the top-half blue fish swims straight past it, oblivious. That demonstrates "invisible to others" instead of just labelling it.
  - **S16:** The jaw-open is too slow (2.8 s of the same pose). Use anticipation: the jaw opens over 8 frames on "never sees", holds, then snaps shut on "coming" (49.9 s) with a 2-frame camera punch (scale 1.0 → 1.04 → 1.0). Move the existing pop SFX to the snap.
- **Harness-level:** Add a QA gate in `studio/` that fails any scene where more than 50 % of frames have frame-diff below 0.15 (the metric used here) unless the storyboard marks the scene as `hold: true`.

**10. The flip transition whites out and goes muddy (M, gain +0.3)**
- **Where:** 15.0-15.8 s, S05.
- **Evidence:** `full/flip_seq.png`, frames 451-466.
- **Problem:**
  - About 11 frames (0.37 s) of near-white full frame.
  - Then 4 frames of grey-brown wash (`full/t_15.5.png`): warm-to-blue done as an opacity crossfade turns to mud.
  - Then the window circle shrinks and re-grows.
  - The result reads as an exposure glitch, not the planned "iris closes onto the animal's window".
- **Fix (`FlipTransition.tsx`):**
  - White peak of at most 4 frames.
  - Then a *hard-edged* black iris (a ring mask) closes from the frame edge to r=500 over 8 frames with an easeInOut cubic.
  - The colour switches as a **cut** at the white peak (warm → Vision blue), never a crossfade.
  - The window never undershoots and re-grows.
  - Combine with the eye-in-profile insert from issue 3.

**11. The arm and flashlight silhouette in the animal view reads as a castle rook or fist (M, gain +0.3)**
- **Where:** 21.5-27.5 s, S07/S08.
- **Evidence:** `full/t_23.5.png`, `montage/m_06.png`, `m_07.png`.
- **Problem:** Four round knuckles on a tall slab with a separate thumb lobe. At this size it is the dominant shape in frame and is unreadable, which the earlier QA critique also flagged.
- **Fix (`FlashlightDisc.tsx`):** Draw the silhouette as the diver's whole helmeted body backlit behind the lamp. The round helmet and raised arm are instantly readable and keep the "tiny mascot in a big world" idea. Alternatively, drop the hand entirely and show only the lamp disc with a short barrel. Keep the silhouette below 25 % of frame area.

**12. The light doesn't look like light (M, gain +0.3)**
- **Where:** All POV scenes (S02, S04, S17).
- **Evidence:** `full/t_4.0.png`, `montage/m_04.png`.
- **Problem:** The beam is a translucent khaki/olive wedge (it visually reads as about #6e6650 over navy). It is low-contrast and has no bloom where it hits flakes. The reference (Awaken) sells its world through strong warm light and shadow.
- **Fix (`Beam.tsx`):**
  - Raise the core band to `#FFF4D6` at 0.85 opacity and the mid band to `#FFE7A0` at 0.45. Make the outer band 0.18 with a 2 px hard bright edge line.
  - Flakes inside the cone render lit (`#DCE8FF`) with a 2-ring hard glow; outside the cone they render dim (`#41528A`). The kit already has both colours, but the dim/lit contrast is weak.
  - Add a stepped (not blurred) radial "lens bloom" of 3 discs at the lamp.
  - Keep the "no gradients" rule: stepped bands are still flat.

**13. The marine-snow macro reads as a cumulus cloud or popcorn (m, gain +0.1)**
- **Where:** S02.
- **Evidence:** `montage/m_02.png`.
- **Fix (`MarineSnow.tsx` macro):** An irregular, ragged, translucent flake (lit `#DCE8FF` at 70 %) with 6-10 darker organic specks inside and a few trailing strands. Show 2 more mid-size flakes at different depths for parallax.

**14. Tiny subjects (m, gain +0.15)**
- **Where:** S03 (diver under 5 % of frame, `frames/f_0031.png`), S15 (loosejaw about 30 % of width sitting at the caption band, `frames/f_0139.png`), S13 (small window).
- **Fix:**
  - **S03:** Start at scale 0.6 and pull to 0.28 with a visible eased camera pull, so the shrink is the joke, and keep it to 2 s.
  - **S15:** Loosejaw scale ×1.6 and centre it in the lower half at y about 1150. Captions go high for this scene.

**15. The diver disappears for 22 s (m→M, gain +0.3)**
- **Where:** 15-37 s.
- **Problem:** The diver is the recurring character the references live on (Crayon Capital's character reacts every beat), and the film's most appealing asset. It is off screen during the creature act.
- **Fix:** A small reaction insert: a 220 px circular "bubble" of the diver's helmet in a corner, 0.8 s each, at 3 beats:
  - fish bolts → diver shocked (25.0 s)
  - "doesn't even flinch" → diver offended (28.9 s)
  - "Most." → diver worried (41.7 s)
- Reuse `Diver` mood props. Add a new kit component, `ReactionBubble.tsx`. This is harness-level and reusable on every future video.

### Captions and typography

**16. A one-frame glitch at the S18 to S19 cut (B, gain +0.1)**
- **Where:** frame 1667 (55.567 s).
- **Evidence:** `full/n1667.png`, `full/s19_entry.png`.
- **Problem:** The caption "One star." renders inside a giant, mis-positioned end card for one frame.
- **Root cause:** `Captions.tsx` picks the caption zone from scenes in *raw seconds* (`t >= s.start`), while `Short.tsx` mounts Sequences at `Math.round(start*fps)`. At frame 1667 the template is already S19, but the caption lookup still sees S18 (zone "high"), so it draws the caption.
- **Fix (harness-level, `render/src/kit/Captions.tsx`):** Find the scene by frame:

  ```ts
  frame >= Math.round(s.start*fps) && frame < Math.round(s.end*fps)
  ```

  Also suppress a line whose `start` belongs to a scene that hasn't started yet.

**17. Captions pre-roll onto the previous scene and jump zones (M, gain +0.15)**
- **Where:** 9 cuts.
- **Evidence:** `bounds/stack1-3.png`. Examples:
  - "No sunlight reaches" over S02
  - "Most animals down here" over the flip
  - "Most." over S13
  - "Its dinner never sees" over S15
  - "You came" at the *top* over S16, then it jumps to the bottom on S17
- **Problem:** The 0.05 s caption lead puts the next scene's caption, in the *old* zone, on the outgoing shot. Captions also alternate low (y 1370) and high (y 190) seven times, so the eye has to hunt.
- **Fix (harness):**
  - Start captions no earlier than their scene's first frame.
  - Make "low" the default everywhere. Use "high" only when a subject truly occupies the low band, and never on two adjacent short scenes.
  - Better: move the subjects, not the captions. A fixed caption position is the norm for top Shorts.

**18. Orphans and bad breaks (M, gain +0.2)**
- **Where:** "light." (33.9 s, 0.28 s on screen), "you." (54.5 s), "this far.", "see it." ×2, "it coming.", "a glimmer."; lines ending "can" (×2), "faintest", "can't", "never sees"; noun phrases split ("Their eyes / are built for blue", "Your beam / is full of it", "One fish / bolts").
- **Evidence:** `montage/m_09.png`, `m_14.png`, the caption list in `07_timeline.json`.
- **Fix (harness, `studio/captions.py`):**
  - Raise `MAX_WORDS_PER_LINE` from 4 to 6, and allow 2 visual lines inside the 190 px box at 82 px.
  - Add a break-cost penalty (+10) for ending a chunk on a determiner, preposition, modal, auxiliary, adjective or "never/can/can't/the/a/faintest". The scorer exists (`_break_cost`) but needs this rule.
  - Forbid chunks under 3 words or under 0.6 s, unless the script line itself is 1-2 words ("Most.", "One star.", "Too bright.").
  - Target chunks:
    - "built for the faintest light."
    - "The deep just saw you."
    - "No sunlight reaches this far."
    - "Most of them can't see it."

**19. Labels echo the captions (M, gain +0.2)**
- **Where:** S02, S07, S10, S11, S15.
- **Evidence:** `full/key6.png`.
- **Problem:** MARINE SNOW over "Marine snow.", BUILT FOR BLUE over "are built for blue.", VENT SHRIMP over "A vent shrimp's eyes". The same words appear twice, at two sizes, in two places. JUST LIGHT conflicts with its caption.
- **Fix:** Labels must add information the voice doesn't give:
  - **S10:** *Rimicaris exoculata* as a small italic species tag, plus a leader line to the dorsal eye patch.
  - **S14/S15:** *Malacosteus niger*.
  - **S07:** an eye diagram tag "BLUE ONLY".
  - Or delete the labels and let the captions carry the words.

  Harness rule for the storyboard linter: a label may not share more than 50 % of its tokens with the caption on screen at the same time.

**20. The highlight logic is ambiguous (m, gain +0.1)**
- **Evidence:** `montage/m_05.png`.
- **Problem:** The spoken word is sun yellow, and the KEY words are *also* permanently sun yellow. Unspoken words sit at 55 % opacity. So two or three yellow words appear at once and the karaoke reading is lost.
- **Fix (`Captions.tsx`):**
  - Spoken word: sun yellow, scale 1.08.
  - Key words: cream with a sun-yellow underline (or a different accent such as `#4FB3FF` in blue scenes and `#FF3D52` in red scenes).
  - Unspoken words: 100 % cream. The opacity dimming makes captions look half-loaded on small screens.
  - Font size 82 → 92 px, with the stroke kept at 10 px.

**21. The caption sits on the lens and hand (m, gain +0.1)**
- **Where:** S02 and S17 (`full/cap_crop.png`).
- **Fix:** In `PovBeam`, keep `lens.y` at or below 1600 (the hand enters from below the caption band), or keep the caption box clear of the lens disc with a collision check in the storyboard linter.

### Audio

**22. No music, and the bed is effectively silent (B, gain +0.8)**
- **Evidence:** `audio/spectrum.png` (the bed's energy is only below about 200 Hz) and `audio/mom.txt` (gaps at -29 to -32 LUFS).
- **Problem:** A phone speaker reproduces almost nothing below 200 Hz, so the film is heard as a dry voice over silence. No pulse or tension carries the viewer through the 0.9 s gaps, and the brief's "drone thins to silence before the flip" is inaudible.
- **Fix:** Add a programmatic or CC0 underscore at about -24 LUFS under the voice and about -18 LUFS in the gaps. It needs mid-range content: 200-2,000 Hz pads, a soft pluck motif and a sub pulse. Suggested structure:
  - 0-14.8 s: lonely, sparse plucks, minor.
  - Flip: drop to silence 0.3 s before the white peak, then a whoosh-boom.
  - 15.8-37 s: a playful "alien" motif (glassy marimba or celesta).
  - 37 s, red: filter the music low-pass to 600 Hz, so "sudden quiet" is audible.
  - 51-53.5 s: riser into a hard cut to silence on "saw you".
  - 55.6 s: a comic sting on "One star.", the ding on "Too bright.", and a button.

  This can be generated by code (Tone.js offline render, or a sox/ffmpeg synthesis script in `studio/audio/`) to stay Tier-0, or taken from a CC0 library. The current bed should become 3-layer ambience: low rumble, mid "pressure" hiss band-passed at 400-1,200 Hz, and occasional distant creaks.

**23. The SFX are thin, synthetic and sparse (M, gain +0.4)**
- **Evidence:** `render/public/sfx/README.md` (sine and noise oscillators) and `audio/spectrum.png`. The riser is a pure sine sweep and the ding is two sines.
- **Problem:** There are only 6 sound types, and no cue at all in 15.4-24.7 s, 24.7-35.1 s and 41.7-49.6 s. Most of the brief's cue list is missing: flake ticks, bioluminescence blips, tail snap, unbothered flat note, shrimp crackle, red "sudden quiet", warm loosejaw hum, per-eye bells, swell then cut.
- **Fix:** Build a richer kit of layered, enveloped synths, or pull CC0 sources, and place them on every visual hit (timestamps from the storyboard):

  | Time | Cue |
  |---|---|
  | 16-19 s | blips for the S06 dot pulses, 3-4 per second, panned |
  | 24.7 s | tail snap |
  | 28.7 s | blink "plip" |
  | 30.5-34 s | crackle bed for the shrimp scene |
  | 33.9 s | glint on the dorsal-patch flare |
  | 37.96 s | filter click (exists) plus a low-pass on all audio |
  | 41.7 s | warm hum under the loosejaw |
  | 49.9 s | jaw snap |
  | 51.5-53.3 s | per-eye blip, pitched up each time (pops exist, but give them a pitch ladder) |
  | 53.47 s | cut to silence on "saw" |
  | 55.6 s | thud |
  | 57.0 s | ding |
  | end | flashlight-off click |

  Harness-level: `studio/` should take SFX cues from storyboard beats automatically and warn if any 5 s window has no cue.

**24. Loudness below target, and the bed pumps (m, gain +0.1)**
- **Evidence:** -15.9 LUFS integrated and -2.0 dBTP (ebur128). The bed has 18 duck windows with 0.25 s ramps and 0.3 s gaps (`Short.tsx bedVolume`), so it swells 6.6 dB between every line.
- **Fix:**
  - Normalise the final mix to -14 LUFS with a -1 dBTP ceiling, as a 2-pass loudnorm in the render post-step.
  - Duck with a single sidechain-style envelope: attack 0.08 s, release 0.6 s, so short gaps under 0.5 s don't open the bed.

---

## Path to 9/10 (minimal, ordered by impact per effort)

Realistic ceiling with all of the below: **8.5-9**. Without changes A1-A3 and C1, it caps at about 7.

### A. Audio (biggest gap; mostly tweaks)
1. **[structural, harness] Music underscore + 3-layer ambience** (issue 22). +0.8
2. **[tweak, harness] SFX on every visual hit; cue-density QA gate** (issue 23). +0.4
3. **[tweak] Mix to -14 LUFS; sidechain-style ducking with 0.6 s release** (issue 24). +0.1

### B. Script and voice
1. **[structural] Re-voice** with the user's own recording (preferred for comic timing) or ElevenLabs. Otherwise use Kokoro in paragraph blocks. Use variable pauses of 0.2-0.35 s, with longer pauses only on 4 marked beats (issue 8). +0.5
2. **[tweak] Line changes:**
   - L01 premise hook (issue 1)
   - L05 "Now look back through their eyes." plus the corrected light claim (issues 3, 5)
   - L10 "blinded" line, if the Herring 1999 paper is verified (issue 7)
   - one number for depth (issue 6)

   +0.3
3. **[tweak] Bridge red → white** with a filter-off click (issue 4). +0.2

### C. Visuals and motion
1. **[structural, harness] Motion pass on the static scenes** S02, S06, S09, S12, S15 and S16, plus a still-frame QA gate (issue 9). +0.8
2. **[structural] Readable flip:** eye-in-profile insert, hard iris, colour cut instead of crossfade, eyelid blink on the window (issues 3, 10). +0.6
3. **[tweak] Diver silhouette replaces the "fist"** in the animal views (issue 11). +0.3
4. **[tweak, harness kit] Brighter stepped beam and lit flakes** (issue 12). +0.3
5. **[new kit component] ReactionBubble** with the diver at 3 beats (issue 15). +0.3
6. **[minor] Marine-snow flake redesign; S03 and S15 subject scale** (issues 13, 14). +0.2

### D. Captions and typography (all harness-level)
1. **Frame-accurate scene lookup** and no pre-roll across cuts (issues 16, 17). +0.2
2. **Phrase-aware chunker:** 6 words, 2 lines, no orphans, no dangling function words (issue 18). +0.2
3. **One caption zone; 92 px; clearer highlight logic** (issues 17, 20). +0.15
4. **Labels must add information, not echo** (species names) (issue 19). +0.2

### E. Packaging and hook
1. **[tweak] Frame-0 motion:** ignite at 0.35 s, the hand visible, a big rounded premise title for 0-2.2 s (issue 1). +0.6
2. **[tweak] End:** a 0.9 s hold, then a flashlight-off click to black, looping into the frame-0 click; cut 2.3 s (issue 2). +0.4

**Suggested order of work** (most score per hour first):
1. D1
2. A3
3. E2
4. E1
5. B2
6. B3
7. C3
8. C4
9. D2-D4
10. A2
11. A1
12. C1
13. C2
14. B1
15. C5
16. C6

The first 8 steps are under a day of work and should move the film from 5 to about 6.5. Getting from 6.5 to 9 needs A1, B1, C1 and C2.

---

## What already works (don't touch)

- **The concept and structure:** POV, then the animal's view of the same light, then the red "solution", then the predator who sees red, then the audience reveal, then the one-star review. It is a real story with a turn and a button, not a list of facts.
- **"Most." as a one-word turn** (41.6 s). This is the best-written beat; keep its pre-pause.
- **The S13 "ghost beam"**: the red beam drawn as a dashed outline the fish can't see (`montage/m_11.png`). Clever, clear, original.
- **The S15 dual-vision diagonal split** as an idea (blue above, red below). It just needs motion and scale.
- **S17-S18 eyes reveal and pull-back** (`montage/m_14.png`): the strongest sequence. Eyes pop in on the pop SFX, the extreme close-up on cat-slit eyes, and the pull back to a worried diver ringed by eyes.
- **The diver**: appealing, consistent and expressive visor-face system (`full/n1667.png`). Use it more.
- **The review card with an eye-avatar reviewer**: a perfect comic button for the "What If" tone.
- **The loosejaw design** (S14, S16) and the red-only palette act: a real visual reset at 37 s.
- **The flat-vector, no-gradient house style and Lilita One type**: cohesive and not "AI-looking".
- **SFX sync where SFX exist:** the click on ignite (1.09 s), the click on the filter (37.96 s), the pops on the eyes and the ding on "Too bright" all land within 1-2 frames.
- **Fact discipline**: apart from L05, every line maps to a sourced claim, and "Most" is correctly hedged as the research demands. That is scientific precision, not a disclaimer.
