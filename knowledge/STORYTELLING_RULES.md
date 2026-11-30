# STORYTELLING RULES ("What If" Shorts, 50-60 s, 1080x1920)

## 1. Channel tone (hard rule from the user)
The channel is "What If": every video is a thought experiment. TAKE THE PREMISE AS GIVEN.
- Never write: "imagine you could survive", "no diver could reach this", "this is hypothetical", "scientists say", "fun fact", "according to".
- Facts INSIDE the premise (what animals see, how light behaves) must be REAL and sourced to a claim id. Hedge a FACT only when the source does (pilot: "may have blinded them" because the paper is a short correspondence; "Most animals" -> "light is something animals make").
- No educational labels on screen (Latin names, "NATURE, 1999"). Facts go in the narration; sources go in the description.

## 2. The pattern: shot / reverse-shot (reusable)
`YOU (POV, small light, almost nothing visible)` -> `THEM (the audience's eyes, the same light as an alien event)` -> `YOU try a fix` -> `the exception` -> `you were the one being watched` -> `comic button`.
| Beat | Pilot | Length |
|---|---|---|
| 1 Hook | premise title on screen frame 0, ignite by 0.35 s, "Switch it on." | ≤ 2 s |
| 2 Setup | depth counter ticks to 3,500 M, giant flake, beam swings off to nothing | 8-10 s |
| 3 Flip | "Now look back through their eyes." fish-eye insert | 2 s |
| 4 Audience | 5-6 animals, each = one fact + one visible reaction (flee / ignore / dazzled) | 18-20 s |
| 5 Fix | "So you try red." diver moment | 1.5-2 s |
| 6 Turn | "Most of them can't see it." then "Most." (pause 0.6 s) then the exception | 8-9 s |
| 7 Return | "So you click back to white." | 3 s |
| 8 Reveal | "You came to see the deep. / The deep just saw you." pull-back from one eye to a crowd | 4-5 s |
| 9 Button | one-star review card "Too bright." + click-off | 3 s |
Rule S1: a video needs one TURN (a one-word beat like "Most.") and one BUTTON (comic last card). A list of facts is not a story.
Rule S2: every spoken line has one drawable visual (`visual_intent`) and one claim id or is marked staging.
Rule S3: the mascot must be on screen or in a reaction bubble at least every ~8 s (pilot lost the diver for 22 s: major).

## 3. Hook rules (first 1.5 s)
- H1 Motion in frame 1 (rings pulsing, tremor), ignite/click by 0.35 s.
- H2 The premise is on screen from frame 0: big rounded title, 3 lines max: accent line 180 px ("WHAT IF..."), then 80 px lines, widest ≤ 840 px, right edge ≤ 940.
- H3 The premise object must read at a glance (a gloved fist gripping a tilted flashlight, not a "robot in a porthole"). Test: would a stranger name the object in 0.5 s?
- H4 Voice starts at 0.0 s. Hook line ≤ 4 words.

## 4. Script word budget
| Target runtime | Words | Lines |
|---|---|---|
| 50 s | ~125-135 | 18-20 |
| 58 s | ~150 | 20-22 |
Kokoro speaks ~2.6-3.0 words/s with natural phrasing; the pilot's 148 words became 50.2 s after block pauses. Verb-first, concrete, ≤ 14 words per line, one long line (≤ 18 words) per video for rhythm, several 1-3 word punches ("Most.", "One star. Too bright.").
Banned: filler openers ("Did you know"), abstract lines with no image ("You are not a glimmer" was cut), repeated nouns, numbers written as digits in `text` (write words; on-screen counters use digits).

## 5. Voice blocks and pauses (Kokoro paragraph mode)
Each line carries `block` and optional `pause_before`/`pause_after` (seconds). Lines sharing a block are voiced in ONE call (natural intonation); block joins default 0.35-0.5 s by punctuation; overrides win.
| Rule | Pilot value |
|---|---|
| Group lines that should flow as one breath into a block | A2 = three setup lines |
| A single deliberate beat gets its own block + `pause_before` | "Most." 0.6; "The deep just saw you." 0.5; "One star. Too bright." 0.4 |
| Hook gap so the title can breathe | `pause_before` 1.0 on the first narrated line |
| Give a reaction scene room | own block + 0.55 before the line after "So you try red." |
| Never rely on `pause_*` inside a block (ignored); split the block instead | |
Scene length = line start to next line start. If a scene is < 1.3 s, add a pause or merge it.

## 6. Facts
1. Research first (`01_research.md` claims C1.. with source ids + confidence). 2. Script lines cite `claim_ids`. 3. Confidence ≥ medium for anything stated as fact; L (low) claims are reworded or cut. 4. A second, different model fact-checks every line. 5. Habitat/scale consistency: do not put an animal in the scene where it does not live without flagging it (pilot flagged loosejaw/grenadier depth as weak). 6. One number, one form: the narration "three and a half kilometers" matches the on-screen "3,500 M". US spelling.

## 7. Comic and emotional beats
- Reaction bubbles: shocked (fish bolts), offended (unbothered fish), worried ("Most."). Expression comes from the visor/eyes system only (brows 4 shapes, eye size, pupils, mouth).
- The button: an in-world object (review card with the audience's avatar) delivers a one-liner that is TRUE to the facts ("Too bright." = animals fled the white light).

## 8. Ending and loop
Hold 0.9-1.1 s after the headline, then the mascot clicks the light OFF (click_off), 3 frames, black ≤ 0.4 s. Frame 0 is the same black followed by the click-ON. No dead tail (pilot cut 3.3 s of idle sway). Total: aim 50-58 s.

## 9. Whole-script integrity (why line-by-line work fails)
Root cause, seen in the video #2 replay: cheap models WRITE and CHECK a script as a list of independent line↔claim pairs. Every line was individually true and sourced (GLM: 22/23 OK), yet the script contradicted itself, dropped hedges, and narrated outcomes no one has observed. Properties that live ACROSS lines (state over time, who "he" is, repetition, the climax) belong to nobody unless a rule assigns them. These rules assign them; `scripts/check_script.py` enforces W1-W4.

| Rule | Failure it prevents (video #2) | Do this |
|---|---|---|
| **W1 State ledger.** Every line carries `state`: the tracked on-screen properties at the END of the line (colour, size, position, mood, count: whatever the story changes). A line may only name a value that is the current state, or that the line itself changes to. | Red → dark → green, then the last line "All red." Nobody was tracking the colour. | Decide the tracked keys before writing. Write the ledger first, then the lines. The ending names the last state, not the state the concept promised. |
| **W2 Mechanism yes, verdict no.** Absolutes (never, always, every, all, only, nothing, neither, cannot, exactly) must be licensed by an H claim that was READ (a mechanism: optics, physics, anatomy), listed in `self_check.absolutes`. Behaviour and outcomes inside the premise (who wins, who gives up, how long it lasts) are untested by definition: narrate only what a source shows in a comparable situation; otherwise SHOW it silently or state the mechanism's consequence. Keep the claim's hedge ("mainly", "most", "in X") when you compress. | "What a beaten male does" (concession never observed); "Neither gives way" and "The red never fades" (synthesis claim, M); "That color isn't camouflage" (claim said "main job"). | Good: "Every wall is only ever him." (optics, H). "He cannot drive his rival away" needs the optics claim, not the synthesis. "That color is mostly a message." |
| **W3 The audio stands alone.** Name the subject in SPOKEN words before any he/she/they. The on-screen title does not count: many viewers listen, and captions follow the voice. | "Seal him in" as line 2; the word "chameleon" was never spoken. | "Seal a chameleon in, and you'd expect silver." Set top-level `subject`. |
| **W4 Write the selected arc, declare additions.** Use the beats of the selected concept's `story_arc`. Anything else goes in `self_check.added_beats`. | The writer added a dark/submissive retreat that was only a palette note in the concept, and it broke the ending. | Unused concept material stays unused unless declared. |
| **W5 Derivations are claims too.** Geometry, arithmetic and "therefore" lines must be re-derived, not just matched to a quote. | "Same size" for a reflection that appears at twice the distance (it LOOKS smaller from where he stands). | Write the derivation in `weak_claims`; the fact-checker recomputes it. |
| **W6 One idea, one line.** If two lines would share the same visual and the same claim, cut one. | "Same instant" / "brightens with him" / "copies each shade as he makes it": three lines, one idea. | Spend the words on a new beat or a pause. |
| **W7 Narration and visual agree.** The words must be true of the picture under them, and vice versa. | "Same color." over a copy drawn one shade dimmer; "All red." over copies tinted green by the glass. | Fix the line or the `visual_intent`, never leave both. |
| **W8 A fix is a rewrite: re-run everything.** A correction pass must re-run W1-W7 on the WHOLE script; new absolutes or new claims introduced by the fix are listed. | The continuity fix introduced three new unlicensed absolutes. | Corrections re-run `check_script.py` and the fact-checker re-checks every changed line. |
