# Landscape pilot: "What Happens If You Put a Shark in River Water"

Status: **approved**. Steps 1-4 done; still sheet approved by the user 2026-11-26 (gate `5_storyboard` recorded, S35 accepted as 5th still hold). Latest preview `renders/rough_preview_v8.mp4`: all visual and caption checks pass; loudness -16.2 and cue gaps fail (fixed in steps 5-6). Landscape captions rebuilt 2026-11-26 (42 chars / 8 words, no stranded fragments). Workers back on OpenCode Go (Hive pin ended 2026-11-26). **Steps 5-7 done 2026-11-26**: final cut approved by the user (gate `8_preview`); package in `10_package/` (POST_ME.md, 16:9 thumbnail, chapters, captions.srt, no #Shorts). Captions then replaced by slide-in keyword callouts (user pick D1; CC via `captions.srt`, now required at upload); re-rendered final re-approved by the user 2026-11-26 with a recorded motion-check deviation (S17, S37, S38, S44, S45; OPEN_ISSUES 56). **Waiting for the user to upload.**
Input: approved script (61 lines, 776 words) and recorded narration, **4:18**.

## What is different from a Short
Found in the code:
- `render/src/Root.tsx` and `studio/qa.py` fix the frame at 1080x1920.
- 10 of 19 templates and 5 kit files (`Stage`, `Window`, `Vision`, `MarineSnow`, `tokens`) contain portrait coordinates.
- `harness/schemas/timeline.schema.json` caps duration at 90 s.
- Stage 5 assumes 17-21 scenes; caption band and safe areas are portrait; packaging adds `#Shorts`.
- Not yet checked: whether the music builder can arrange a bed over 4:18.

## Screen time per plate (measured from the recording)
| Plate | Seconds | Lines |
|---|---|---|
| body_cutaway | 60 | 14 |
| gill_wall | 56 | 13 |
| cold_water | 38 | 8 |
| sink_scale | 32 | 8 |
| organ_closeup | 24 | 6 |
| shark_senses | 20 | 4 |
| river_bank | 17 | 5 |
| lamp_cone | 12 | 3 |

**Main quality risk:** two plates carry almost two minutes. A plate that only changes arrows for a minute is slop. Each plate needs at least 3 distinct camera setups, and aim for about 40-45 scenes with none longer than 9 s.

## Steps
| Step | Work | Who | Done when | Your gate |
|---|---|---|---|---|
| 1 Style frames | A shark rig (side, head, cut-away) and 3 landscape stills: river_bank, gill_wall, body_cutaway | DeepSeek builds, image reviewer checks | Stills render | **You approve the look.** Nothing else is built first |
| 2 Plumbing | Frame size and orientation come from the timeline; landscape safe areas and captions; raise duration cap; QA reads size from config | DeepSeek | All tests pass; chameleon still renders identically | none |
| 3 Storyboard | ~40-45 scenes against the measured audio, with camera setups per plate | DeepSeek | `check_storyboard.py` passes, plus new checks: scene <= 9 s, no repeated composition | none |
| 4 Templates | 8 plates, built 2-3 at a time, each a separate job | DeepSeek, image reviewer | Type check, stills, motion check | **You approve the still sheet** |
| 5 Sound | 3 music auditions (CC0 preferred), sound cues from the imported library | Scripts, DeepSeek | Sound checks pass | **You pick the music** |
| 6 Render + QA | Full render, numeric QA, contact sheet review, max 2 fix loops | Scripts, reviewers | QA passes | **You watch the preview** |
| 7 Package | 16:9 thumbnail, title, description, credits, chapter timestamps, no `#Shorts` | Packager | Package checks pass | **You upload** |

## Kept and rebuilt
- **Kept:** `Mascot`, `Shaded`, `Label`, `Beam`, `Grain`, palette system, `util`, captions logic, voice, check scripts.
- **Rebuilt for landscape:** every plate above, plus a new `river` palette and the shark rig. Old portrait templates stay untouched so Shorts still work.
- **Sized for later:** durations, scene counts and frame size become settings, so 8-10 minutes needs content, not code.

## Models and escalation
- Labor: DeepSeek V4.1 Flash. Review: GLM 5.3 Flash (text), Tier 2 image reviewer.
- Claude only orchestrates and verifies.
- If the shark or the cut-away is still weak after 2 worker rounds at step 1, I stop and ask you before using a premium model.

## Unknowns
- Cheap models drawing a convincing shark and anatomy is the least proven part. Step 1 tests it before the rest of the cost is spent.
- Render time for a 4:18 video on this machine has not been measured.
- Retention at this length is untested for the channel. Compare against chameleon after upload.

## Not in this pilot
AI imagery, stock footage, 3D, a Shorts cut-down (possible later from the same script).
