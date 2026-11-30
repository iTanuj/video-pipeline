# STAGE 3: SCRIPT
**Role** scriptwriter (Tier 1); **fact_checker** (Tier 1, a DIFFERENT model) verifies. **Reads** `01_research.md`, `sources.json`, selected concept, `STORYTELLING_RULES.md`. **Writes** `03_script.json` (schema `schemas/script.schema.json`) + `03_script.md`. Then USER approves.

## Prompt
Write the narration for a 50-58 s vertical Short (≈125-150 words). One JSON object per spoken line: `{id:"L01", text, shot:"POV|REVERSE:<who>|OTHER", visual_intent, claim_ids, block, state, pause_before?, pause_after?, sfx_hint?}`. Top level: `subject` (the spoken noun for the main character).

Work in this order (STORYTELLING_RULES §9, "whole-script integrity"; read it first):
A. Pick the tracked state keys (what the story changes on screen: colour, size, count, mood...). Write the state ledger for the selected `story_arc` beats BEFORE writing any line.
B. Write the lines. Every line gets `state` (values at the END of the line).
C. Whole-script pass, answered in `self_check.whole_script`: {continuity: does the last line name the last state?, subject_spoken_at: first line id that SAYS the subject, repetition: pairs of lines with the same idea, narration_vs_visual: any line whose words are false of its visual_intent, outcomes: lines that narrate behaviour/outcomes inside the premise and the claim that shows that behaviour}. Fix what it finds, then fill `self_check.absolutes` and `self_check.added_beats`.
Rules:
1. Hook line ≤ 4 words; the premise title is on screen (not spoken).
2. Verb-first, concrete, ≤ 14 words/line; one longer line; 3+ one-to-three-word punches.
3. Every line: one drawable `visual_intent` (what the viewer SEES, in code-drawable terms) and ≥ 1 `claim_ids` (or `[]` for pure staging).
4. Numbers in `text` as words; on-screen counters are separate.
5. Include: a flip line, one turn beat, a return-from-fix line, a reveal pair, a one-line button. Write them for THIS topic; never reuse the pilot's wording (pilot examples: flip "Now look back through their eyes.", turn "Most."; video #2 copied the flip line verbatim).
6. Channel tone: no disclaimers, no "did you know", no on-screen educational labels.
7. Voice blocks: group lines that flow as one breath (`block:"A2"`); give a deliberate beat its own block + `pause_before` (0.4-0.6 s) and the hook line `pause_before` 1.0 on the next line.
8. `self_check.weak_claims`: list every line whose claim confidence is M or has a scope limit; say why. Include derivations (geometry/arithmetic) written out so the checker can recompute them (W5).
9. Mechanism yes, verdict no (W2): absolutes (never/always/every/all/only/nothing/neither/cannot/exactly) need an H claim that was read, listed in `self_check.absolutes` {line, word, licence}. Outcomes inside the premise (who wins, gives up, how long) are untested: show them silently or narrate the mechanism. Keep the claim's hedge words.
10. Say the subject's noun before any he/she/they (W3). One idea per line (W6). Words true of the picture (W7).

## Short (45-60 s portrait)
The `short` format in `config/pipeline.yaml` runs this doc through `scripts/check_script.py <prod> --format short`, so the Short rules are:
- 45-60 s at about 110-150 words (50-58 s stays the sweet spot), one idea, no chapters.
- Second person throughout: the viewer is "you" and the first line restates the cover's question in plain words.
- One surprising fact every 2-3 lines; each line still carries its own `claim_ids`.
- The last line asks the viewer a question. It is their hook back in, not a summary.
- Portrait is the default frame, so the script declares no format field. 12-18 kit beats come later, from the measured voice timing.
- Shorts have no music yet, so no `sfx_hint` for a bed and no chapter structure.
The hook line may run to six words here (it is the cover question); every other rule above still applies, and `--format short` keeps them all.

## Long-form (4-10 minute landscape) overrides
The Short rules above that conflict are replaced by these (user feedback 2026-11-25, shark pilot):
- Comfortable pace, never rushed. Full spoken sentences, most lines 10-18 words, average at least 10. Short punches are rare: at most one per chapter apart from the hook and the button, never two in a row.
- Each chapter develops ONE idea once. A sentence that restates the previous one is cut. About 130-150 words per spoken minute, with a pause at each chapter change.
- Concrete words a listener can picture on first hearing. No abstract stand-ins ("load", "setting", "strength") where the thing itself can be named. A figure always says what it is a figure of.
- Check with `scripts/check_script.py <prod> --words <lo-hi>`; the per-line cap stays 18 words.

## Long-form retention (target_seconds >= 180)
Viewers leave in the first 15 s and again at every chapter boundary, so the script is built around one promise and a few open questions. Encode them in `03_script.json` before writing narration, then let `scripts/check_script.py` enforce them.

**Packaging comes first.** Choose the title and the thumbnail words, and state the one promise they make, BEFORE the first line is written. The script must pay that promise off; a thumbnail the video does not deliver is misleading metadata, not a hook.

```json
"niche": "science",
"packaging": {"title": "The Shark That Swims in Fresh Water",
              "thumbnail_text": "Salt in the blood",
              "promise": "how a salty blood shark survives fresh river water"},
"structure": {
  "chapters": [{"chapter": "A", "lines": "L01, L02, L03", "rehook": "L03"}],
  "loops": [{"id": "Q1", "question": "why the blood stays salty", "planted": "L02", "paid": "L29"}]
}
```
`niche` is one of finance, health, psychology, science, history. `thumbnail_text` is at most 4 words and `title` at most 70 characters. `structure.chapters[].rehook` is a line id on every chapter except the last. Time is estimated from words at 2.5 words per second unless the script carries `words_per_second` (or `wps`).

The eight rules, one line each:
1. **Hook:** the first 15 s must speak a content word from `packaging.promise` or `.title`.
2. **No throat-clearing:** no "welcome", "in this video", "today we", "let's dive", "subscribe", "before we begin", "hey guys", "what's up" in the first 15 s.
3. **Loops:** at least 2; each `planted` before its `paid`; 2 planted inside the first 25% of words; the last payoff inside the last 15%.
4. **Re-hooks:** each non-final chapter's `rehook` sits in its last two lines or the next chapter's first; re-hooks at most 100 s apart (and from the start).
5. **Ending:** at most 40 words (about 15 s) after the last payoff.
6. **Packaging:** `thumbnail_text` at most 4 words, `title` at most 70 characters.
7. **Health and finance:** no personal advice or hype ("invest in", "guaranteed", "cure", "get rich", "this one trick"...); the error names the line.
8. **Missing keys:** a long-form script without `packaging`, `loops` or `rehook` FAILS. Only `--legacy` (scripts written before 2026-11-26, e.g. the shark pilot) downgrades it to a WARN "pre-retention script".

## Acceptance (deterministic where possible)
`.venv/bin/python scripts/check_script.py productions/<slug>` prints ACCEPT_OK (schema, words, digits, spelling, claim confidence, W1-W4). Schema valid; word_count in range; every line has `claim_ids` key and `block`; every id in `claim_ids` exists in `01_research.md`; no claim used with confidence L; no line > 18 words; US spelling; no digits in `text`; fact_checker marks each factual line OK/REWORD with a quote from the source.

**Voice check (a listener, not the writer).** `.venv/bin/python scripts/check_voice.py productions/<slug>` gives the full `knowledge/VOICE_GUIDE.md` and every spoken line, in order, to the `fact_checker` role: a different model from the scriptwriter. It FAILS on its own FAIL verdict, no protagonist, three or more robotic lines, or a stop point inside the first 60% of the lines. Every `quote` must be a verbatim substring of the line it cites, or it is dropped with `WARN unverified quote`: the model cannot invent evidence. A FAIL prints `L07 "quote": why`, and those lines ARE the correction request sent back to the writer. `--panel` adds two scored reviewers; it never changes the exit code.

**Pronunciations before synthesis.** `.venv/bin/python -m studio.pronounce productions/<slug>` lists the capitalised names with no `voice.pronunciations` entry (Kokoro read "Svitko" as "S. Vitko"). Add `{"Svitko": {"ipa": "svˈɪtkO", "say": "SVIT-koh"}}` per name, then `studio voice`: the map changes TTS input only, so captions still print the script's spelling.

AFTER the user answers, record the approval: `studio gate approve <slug> 3_script`.

## Fact-check (different model) = two passes, schema `schemas/factcheck_script.schema.json`
1. Line pass: each line with claims -> OK/REWORD/UNSOURCED + exact quote; REWORD MUST carry `suggested_text`. Recompute every derivation (W5) instead of matching a quote.
2. Script pass (read the script top to bottom as a viewer who only HEARS it): `script_pass` {continuity, unnamed_subject, repetition, narration_vs_visual, untested_outcomes}, each a list of {lines, problem, fix}. A line can be true alone and wrong in sequence: that is what this pass is for.
A correction pass re-runs the checker on the whole script; the fact-checker re-checks every changed line (W8).
**Long-form (60+ lines): split the line pass into two jobs of about 35 lines each**, written to `.work_03_factcheck_a.json` / `_b.json` and merged into `03_factcheck.json`. Claims already `confirmed` in `01_factcheck.json` are not re-opened: the checker only compares the line with the claim (scope, hedge, number) and opens pages for verbatim quotes and reword/unsupported/M claims. (A single 67-line GLM run on the lottery pilot hit its context limit and wrote nothing, 2026-11-27.)

## Worked example
`L14 "Most." block C2 pause_before 0.6 claim_ids [C9,C11]` (the turn); `L11 "Lights like yours may have blinded them." claim C21 (hedged because the source infers)`; `L20 "One star. Too bright." pause_before 0.4` (button).

## Failure modes
Video #2 (all passed the line-by-line fact check): ending named a colour the story had left ("All red." after "climbs back to green"); a concession narrated with no source; "Neither gives way" / "never fades" from a synthesis claim; "isn't camouflage" from a claim that said "main job"; "Seal him in" before the subject was ever spoken; "Same size" for a reflection at twice the distance; one idea in three lines. Pilot: "Most animals down here make their own light" (overclaim from one-site data); two numbers for one fact; a soft abstract line ("You are not a glimmer"); pauses written inside a block (ignored by the voice tool).
