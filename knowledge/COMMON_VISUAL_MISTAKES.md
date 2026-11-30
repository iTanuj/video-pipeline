# COMMON VISUAL MISTAKES (also the vision-QA checklist)

Every defect found across the pilot's 3 rounds (2 independent Opus reviews + own critiques). Format: ID, symptom, DETECT (a `studio qa` check, or what to look for on `qa/contact_sheet.png`), FIX.
The vision-QA model must output, per problem: scene id, the ID below, one concrete fix. Vague notes ("more cinematic") are invalid.

## A. Hook and packaging
| ID | Symptom | Detect | Fix |
|---|---|---|---|
| A1 | Frame 0 is dim, static, ambiguous (a "robot in a porthole") | contact sheet S01; motion in first 10 frames | tilted object + gloved hand, rings pulsing, ignite ≤ 0.35 s |
| A2 | Premise never on screen | S01 has no title | 3-line title frame 0 (STORYTELLING §3) |
| A3 | Title right edge > 940 px | title near the right border | widest line ≤ 840 px at 80 px type |
| A4 | Voice silent for the first 0.35 s | audio onset vs block start (> 0.1 s) | trim block silence (studio does); voice starts at 0.0 |
| A5 | 3 s dead tail after the punchline; no loop | last 10 frames static | hold 1 s, click-off to black, 0.4 s black |

## B. Story
| ID | Symptom | Detect | Fix |
|---|---|---|---|
| B1 | POV -> animal flip unreadable (viewer does not know whose eyes) | first creature scene after a POV | eye-in-profile insert + line "Now look back through their eyes." + eyelid blink |
| B2 | Logic hole (red filter on, never switched back) | beam colour changes with no cause | explicit line + filter-off click + SFX |
| B3 | Claim overreach ("Most animals" from one-site data) | script line vs claim confidence | reword to the claim's scope |
| B4 | Two numbers for one fact (3.5 km vs 3,682 M) | narration vs on-screen text | one number; counter ticks to it |
| B5 | Soft/abstract line ("You are not a glimmer") | line has no `visual_intent` | replace with a concrete sourced fact |
| B6 | Mascot absent > 8 s | no mascot/bubble in 8 s window | reaction bubbles at 3 beats |
| B7 | Ending names a state the story left (last line "All red." after he went green) | `check_script.py` W1 ledger | state ledger per line; the ending names the last state (STORYTELLING §9 W1) |
| B8 | Untested premise outcome narrated as fact ("he gives up", "it never fades") | W2: absolute on an M/synthesis claim | narrate the mechanism; show the outcome silently (W2) |
| B9 | Hedge dropped in compression ("mainly a signal" -> "isn't camouflage") | W2 hedge WARN | keep the claim's qualifier word |
| B10 | Subject only on screen; audio says "him" first | W3 | speak the noun before any pronoun |
| B11 | Same idea in 3 lines | fact-checker `script_pass.repetition` | one idea, one line (W6) |
| B12 | Narration contradicts the picture ("Same color" over a dimmer copy) | contact sheet vs script; `script_pass.narration_vs_visual` | change the line or the visual (W7) |

## C. Composition
| ID | Symptom | Detect | Fix |
|---|---|---|---|
| C1 | Subject a speck (diver < 5% of frame; loosejaw 30% of width) | contact sheet | min scales (STYLE_BIBLE §5) |
| C2 | Bottom 40% of the frame empty | contact sheet | subjects lower, cross rims, windows bigger |
| C3 | Same centred circle window 10 times in a row | scenes S06-S16 look alike | vary shape/size/position/crop; full-bleed some |
| C4 | Dark-on-dark silhouette reads as a blob ("fist of grapes", "rook") | silhouette at thumbnail size | draw the holder (mascot) as a backlit silhouette with a blue rim; ≤ 25% of the frame |
| C5 | Fish/creature tangled with a silhouette | overlapping shapes at an edge | move disc and creature apart |
| C6 | Sparkle-star icon for light | any 4-point star | use the head-on lamp (rings + wedge rays) |
| C7 | Clip-art fish silhouettes | all animals share one body | distinct species: big eyes, photophores, barbels, translucent fins, hinged jaw |

## D. Light and colour
| ID | Symptom | Detect | Fix |
|---|---|---|---|
| D1 | Beam is a dull khaki wedge | sample beam colour ≈ #6e6650 | core 0.75 cream, mid 0.38, outer 0.2 + edge line + lens bloom |
| D2 | Warm→cool crossfade makes mud | grey-brown frames in a transition | colour CUT at a hard black/white frame |
| D3 | White-out > 4 frames | near-white run in `blackdetect`-like scan | peak ≤ 3 frames, then hard cut |
| D4 | Flat grey veil as "dazzle" | S11-like frames washed grey | 3-frame #FFF4D6 burst at 88% + hard rings + 4 black frames + blue afterimage rings |
| D5 | Marine-snow flake looks like a biscuit/cloud | contact sheet S02 | ragged translucent shards + 14 wavy strands + dark specks |
| D6 | A dark scene with a tiny near-black black frame (> 0.5 s) | `blackdetect` | keep ground ≥ #0E1A48 in dim states |
| D7 | Invisible-to-them beam still visible in their view | beam shows in the blue view | draw the true-colour cone inside `Vision`, plus a dashed outline OUTSIDE the filter for the viewer |

## E. Motion
| ID | Symptom | Detect | Fix |
|---|---|---|---|
| E1 | Scene static > 40% (whole frame) | `studio qa` stillness | MOTION_LANGUAGE §4-5 |
| E2 | Subject frozen while the background drifts | `studio qa` subject_stillness (> 50%) | animate the subject: scuttle, blink, spin wedge fan, bigger bursts; set a correct `subject_rect` |
| E3 | Characters don't act, only particles move | critique | anticipation -> action -> settle recipe |
| E4 | Eyelid slit-open on the mascot's POV / used 4x | S17 near-black frames | animal views only, first landing only |
| E5 | Shake that reads as vibration | jitter on every scene | ≤ 3.5 px, creature views only |

## F. Captions and text
| ID | Symptom | Detect | Fix |
|---|---|---|---|
| F1 | One-frame caption glitch inside the next scene | frame at the scene boundary | frame-accurate scene lookup (`Captions.tsx`) |
| F2 | Caption pre-rolls onto the outgoing shot | caption before first frame | clamp to scene start |
| F3 | Orphans, dangling words ("light.", "can see / is looking back") | caption list in `07_timeline.json` | chunker rules (≥ 3 words, no function-word ends, ≤ 20 chars) |
| F4 | Caption zone flips top/bottom | > 3 zone changes | move subjects; inherit zone |
| F5 | Two yellows at once | spoken + emph both yellow | emph = shape, not hue |
| F6 | Label repeats the caption / Latin names / citations | label tokens vs caption tokens | delete the label (channel rule T5) |
| F7 | Caption sits on the lens/diver | caption box vs bright focal point | explicit y or zone |
| F8 | Highlight 0.3 s ahead of the voice | block-start offset > 0.1 s | trim leading silence per block (fixed in studio) |
| F9 | Captions text differs from script ("It's dinner") | `caption_text_matches_script` | script words + Whisper times |

## G. Audio
| ID | Symptom | Detect | Fix |
|---|---|---|---|
| G1 | No music / inaudible bed (< 200 Hz only) | spectrum; gaps at -31 LUFS | CC0 music with mid-range; ambience with 700 Hz band |
| G2 | Music switches instantly or doubles one track | listen at section joins; plan overlap | `music_plan` crossfades, no duplicate track overlap |
| G3 | SFX sparse or raw sine tones | `cue_gaps` (> 5 s) | 70 cues with envelopes and pitch ladders |
| G4 | Loudness off target / peak over | `loudness_integrated`, `true_peak` | `studio master` (-14 LUFS, ≤ -1 dBTP) |
| G5 | Metronomic equal pauses | gap list | paragraph blocks + marked beats only |
| G6 | Ending has no music/resolve | audio after the last line | pad under the end card, resolves into the click |

## H. Rendering gotchas
| ID | Symptom | Fix |
|---|---|---|
| H1 | `--props=timeline.json` renders the 150-frame default | Root accepts the timeline as props or `{timeline}` |
| H2 | `url(#id)` clips break with React `useId` colons | `cleanId()` |
| H3 | `<g>` inside `<clipPath>` makes an empty clip | put `transform` on the shape element |
| H4 | `Math.random` anywhere | use `rnd(seed,i)` |

## I. Anatomy and mechanism plates (long-form)
| ID | Symptom | Detect | Fix |
|---|---|---|---|
| I1 | A membrane drawn as one jagged edge between two flat fields (reads as rope or saw blade) | cover the arrows: can you still name the object? | build it from real parts (cells, nuclei, seams) with volume; things on both sides |
| I2 | One framing has to carry a whole minute | plate seconds / camera setups > ~20 s | at least 3 setups at different scales: where it sits, the part, the surface |
| I3 | Flow shown with pasted UI arrows | arrow shapes on top of the drawing | move the substance itself (drops with tails, cells, grains); one shape per substance, same across scales |
| I4 | "Look here" ring sits on empty space | check the still: ring centre lands on the object | take the ring position from the object's own coordinates |

