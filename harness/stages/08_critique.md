# STAGE 8: RENDER, QA, CRITIQUE (max 2 auto-fix loops)
**Role** vision_qa (Tier 1: GLM 5.3 Flash via OpenCode Go, Hive GLM as backup) + Tier-0 tools; reviewer (Tier 2, text only: `opencode-go/deepseek-v4-pro`, then `opencode-go/glm-5.3`) and image_reviewer (Tier 2: `opencode-go/muse-spark-1.3-contributor`, sees images) if they disagree. **Reads** `renders/preview.mp4` (`--scale=0.5`) then `renders/final.mp4`, `qa/contact_sheet.png`, `qa/qa_report.json`, `knowledge/COMMON_VISUAL_MISTAKES.md`. **Writes** `qa/critique.json` (schema `schemas/critique.schema.json`).

## Pipeline
1. Preview render (`--scale=0.5`), then `studio qa <slug> --video <preview>` (resolution check will fail at half scale: ignore only that check).
2. Contact sheet with all scenes (`studio.qa.contact_sheet`).
3. Vision model: look at the sheet and the 3 worst-still scenes' frames; for each problem output `{scene, mistake_id, problem, fix, severity, auto_fixable}` using IDs from COMMON_VISUAL_MISTAKES.
4. AUTO-FIX only measurable items (sync offsets, caption zone/collision, stillness, loudness, black/freeze, caption text). SUBJECTIVE items (composition, taste) go to the user list; never loop on them.
5. Final render -> `studio master` -> `studio qa` on `final_mastered.mp4`: ALL checks must pass.

## Critique prompt (vision model)
"You review a vertical Short contact sheet. Use ONLY the checklist IDs A1..H4. For each scene say OK or list problems. A problem must name the scene, the ID, what you SEE (colours, shapes, positions in px estimates) and one concrete fix (a prop value or file). Do not write 'more cinematic', 'improve', or 'consider'. Maximum 12 problems; rank by severity (blocker/major/minor)."

## Acceptance
Every critique row has scene + known `mistake_id` + concrete fix; no vague verbs (lint: reject rows containing "improve", "better", "more dynamic"); blockers = 0 after loop 2 or escalate to the user; `qa_report.json` `passed:true`.

## Worked example (from the pilot)
`{scene:"S11", mistake_id:"D4", problem:"flat grey veil over last 0.25 s", fix:"3-frame #FFF4D6 burst at 88% on the word 'blinded', then 4 black frames and blue afterimage rings (CreatureView shrimp_vision flashAt)", severity:"major", auto_fixable:true}`; `{scene:"S17", mistake_id:"E4", problem:"eyelid wipe on the mascot's POV", fix:"remove blinkIn", severity:"minor"}`.

## Failure modes
Vision model praising its own scene; vague notes; a QA gate "fixed" by loosening a threshold (forbidden: fix the video); looping on taste items; trusting a half-scale `resolution` result.

## Lessons (video #2)
- Images go to the `image_reviewer` (Muse Spark) WITH `qa/sheet_intent.md` (`scripts/contact_sheet.py <prod>`); without intent it flags deliberate elements (a colour swatch, a reaction bubble) as "unexplained". Text adjudication goes to `reviewer` (DeepSeek V4 Pro, GLM 5.3).
