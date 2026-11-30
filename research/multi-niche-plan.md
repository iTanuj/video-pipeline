# Plan: multi-niche long-form channel, with cheap models for the words and Opus with lemo-opuscar for the visuals

## Context
- **What happened:** another Opus session, using lemo-opuscar, made a 1-min video in under 30 min that looked better than the shark video, which took 35 h.
- **Why the gap:** our time went into rework loops. Cheap models drafted scenes, I found problems, and the round repeated. lemo-opuscar gives one strong model a style that's already written down, and its README says the styles are tuned for Opus 5.5.

**Your decisions (2026-11-26):**
1. **Hybrid engine.** Cheap models keep research, fact-check, script, voice, music and packaging. Opus builds the film with lemo-opuscar.
2. **Drop the mascot and the torch.** Neither is our identity; the torch came from earlier videos.
3. **Not science-only.** Flexible niches people want to watch (finance tricks, health, psychology, and similar). Every video is built to hook early and hold to the end.
4. **Long-form videos**, so the thumbnails need to be bold, clickbait-level.

**Unchanged:** no AI imagery (lemo-opuscar draws everything in code, so it fits), the email stays private, no secrets in logs, and the old video-pipeline repo is read-only. The shark video is done and isn't touched.

## Step 1: Model policy update (me, ~10 min, approved with this plan)
- **`MODEL_USAGE_POLICY.md`:** add a "Visual director/builder" role at Tier 3, run as Opus with lemo-opuscar. It's recorded as a standing, user-approved escalation (2026-11-26) with its reason. The rest of the policy stays as it is:
  - cheap tiers for every other stage;
  - no Claude for routine code or fixes;
  - log every Opus run.
- **How it runs:**
  - one Opus subagent per video, working in `productions/<slug>/film/`;
  - it loads the lemo-opuscar skill and our style and brand files;
  - it receives our narration audio, word timings, script and music as the user's own material (lemo-opuscar's DIRECTOR.md supports bringing your own voice).
- **Logging:** tokens and wall time per run go into `productions/<slug>/usage.jsonl`, so we can compare cost against the old pipeline.
- **Docs and memory:** update `AGENTS.md` and memory (the "What If" tone note becomes one format among several; Claude now builds the visuals).

## Step 2: Research niches, hooks and thumbnails (cheap worker with web access, ~45 min)
A worker on OpenCode Go DeepSeek Flash researches, with a URL for each claim:
- **Niches:** 8–10 long-form niches with real demand for animated explainers, e.g. finance tricks, money psychology, health myths, body facts, psychology and behaviour, history what-ifs, science what-ifs, how scams work. For each:
  - evidence of demand: example channels, typical views, whether long-form performs;
  - rough ad value (RPM; finance and health pay more);
  - competition;
  - how well it suits drawn animation;
  - **risk:** YouTube's medical and financial misinformation rules, and how strict our fact-check must be.
- **Hooks:** the opening formats proven in each niche, and how top channels hold attention: a re-hook every 60–90 s, open questions paid off later, the thumbnail's promise answered early.
- **Thumbnails:** recurring patterns per niche: one huge subject, 2–4 words, a big number, a before/after split, an arrow or circle, extreme contrast, an exaggerated expression.

Output: `research/niches/report.md`, with 10 topic ideas per niche. **You pick 2–3 niches to start.**

## Step 3: Identity: one brand layer, plus a style per niche
**Brand layer (the same in every video, whatever the niche):**
- one brand typeface and one accent colour;
- a 2–3 s logo sting;
- the subtitle and label style;
- the end card;
- the thumbnail system (step 5).

This is what makes it recognisably ours.

**Look per niche:** one lemo-opuscar base style plus at most 2 borrowed from (its own rule against a messy mix), recolored to our brand. Starting candidates, to be confirmed by your niche picks:

| Niche | Base style | Borrowed from |
|---|---|---|
| Finance tricks | swiss-motion | dataviz, news-package |
| Psychology | pictogram-motion | one-line |
| Health and body | iso-infographic | microscope-style insets (drawn, not photos) |
| Science and history what-ifs | iso-infographic or blueprint | kino-montage |

**How each style is made:**
- Opus follows lemo-opuscar's MY-STYLES.md flow: a style frame, then a 10–15 s demo clip.
- Files live in our project at `harness/style/<slug>/` (STYLE.md, CHANGES.md, style frame, demo), not in a folder in your home directory.
- **You approve each style from its frame and clip.** Then it's fixed and reused, so Opus doesn't re-invent the look every video (the policy's "don't rediscover" rule).

## Step 4: Writing for retention (cheap worker, ~1 h)
**Packaging comes first:** title and thumbnail concept are chosen before the script, and the script must pay off that promise.

**Rules added to `harness/stages/03_script.md`, with checks in `scripts/check_script.py`:**
- **Hook:** the first 15 s state the thumbnail's promise or question, with no channel intro and no "in this video".
- **Open loops:** at least 2 questions planted early and paid off later.
- **Re-hooks:** one every 60–90 s, at a chapter boundary.
- **Ending:** the final payoff lands in the last 10%, with no long outro.

The existing fact-check and honesty rules stay. They're stricter for health and finance: no personal advice, and claims are sourced.

## Step 5: Thumbnails (Opus once per style, then reused)
**Style:** bold and curiosity-driven, but **true to the video**. A thumbnail the video doesn't pay off hurts retention and breaks YouTube's rules against misleading metadata.

**What Opus builds per niche style (once):** a thumbnail template in code with 3 layouts:
- a huge subject with a short phrase;
- a big number or shock statement;
- a before/after split.

Each layout:
- uses no AI imagery;
- uses exaggerated drawn characters and objects in the style;
- has one high-contrast accent;
- keeps the bottom-right 220×80 px clear for YouTube's duration badge.

**Per video (cheap model):** fill in the template and produce 3 variants for YouTube's built-in thumbnail A/B test ("Test & Compare").

**Check:** readable when shrunk to 320×180.

## Step 6: Wire it together and run a pilot
**New stage order:**
1. Scout (now across niches, not only what-ifs);
2. Research, fact-check;
3. Packaging concept;
4. Script (cheap models, with the retention checks);
5. Voice and timing (our TTS);
6. Music (you pick from the catalog, as now);
7. **Film (Opus with lemo-opuscar, in the approved niche style)**;
8. Our final QA (loudness, black frames, freezes, captions; the motion check gets tuned to the new styles);
9. Package and thumbnails.

**What the change touches:**
- the stage docs in `harness/stages/`;
- a new film-stage doc;
- `studio` gets a hand-off command that bundles narration, timings, script and music into `productions/<slug>/film/brief/`.

**The old engine is kept, not deleted.** The Remotion pipeline stays for Shorts, and `regress.mjs` keeps passing.

**Pilot:** one 5–8 min video in your first-choice niche. Record wall time, Opus tokens, the number of rework rounds and how it compares with the shark video.

## Verification
- `pytest -q` is green, including the new script checks; `regress.mjs check` still passes.
- Each niche style is approved by you from its style frame and clip before any video uses it.
- The pilot passes the final QA gate. You approve the preview and thumbnails. The usage log shows its cost.

## Order and time
| # | Step | Who | Time |
|---|---|---|---|
| 1 | Policy update | me | 10 min |
| 2 | Niche, hook and thumbnail research | cheap worker | ~45 min, then you pick niches |
| 3 | Brand layer plus 2–3 niche styles | Opus | ~30 min per style, then you approve |
| 4 | Retention rules and checks | cheap worker | ~1 h, can run alongside step 3 |
| 5 | Thumbnail templates | Opus | ~20 min per style |
| 6 | Hand-off command and pilot video | cheap worker + Opus | ~2–3 h including your reviews |

Your input is needed at three points: niche picks, style approval and the pilot preview. Channel name and logo will be asked for in step 3.
