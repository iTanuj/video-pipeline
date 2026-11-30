# STAGE 05L: LONG-FORM FILM (replaces stages 05-07 for long-form)
**Long-form only** (`target_seconds` >= 180). Shorts keep `stages/05_storyboard.md` -> `06_components.md` -> `07_timeline.md`. A long-form film is built in ONE run by the film builder against the brief bundle; there is no storyboard, no timeline and no Remotion scene graph in this path.

**Who** the Film builder (Tier 3, Claude Opus, `MODEL_USAGE_POLICY.md` §2 "Standing escalation"): one run per film plus at most ONE correction run after the user previews. Standing user-approved escalation (2026-11-26); no other stage may use it.
**Reads** `productions/<slug>/film/brief/` only: `BRIEF.md`, `narration.wav`, `words.json`, `lines.json`, `chapters.json`, `script.md`, `packaging.json`, `music.json`, `style.json`, plus the style and brand files those name.
**Writes** `productions/<slug>/film/out/film.mp4`, `film/out/poster.jpg`, `film/out/contact_sheet.jpg`, `film/out/callouts.json`, and a line per model call in `productions/<slug>/usage.jsonl`.
`film/out/callouts.json` is a list of `{"line": "L14", "text": "HALF THE RIVER", "start": 83.2, "end": 86.0}`: every on-screen word label, keyword or number card tied to a narration line, one entry each. Decorative type, captions and the end card are not callouts.

## Building the brief (Tier 0, before the film builder)
1. Script approved at gate 3 and voice run (`studio voice <slug>`); both are inputs to the brief.
2. `studio film-brief <slug> --style <approved-style-slug>` (optionally `--out DIR` for a dry run). It refuses unless the style is approved in `harness/style/APPROVALS.md` and its `STYLE.md` sha256 still matches (both hashes printed).
3. It writes `02..07`'s measured output as one bundle: the narration, every word with start/end + line + chapter, line and chapter spans, the human-readable script with timings, the packaging block (or a note that the script has none), the music pick with its licence/credit, and `style.json` with `{slug, style_dir, brand_dir, approved, style_sha_now, style_sha_approved}`.
4. Re-running overwrites `film/brief/` only; it is deterministic and spends no tokens.

## The film builder's run
- It reads `BRIEF.md` first; that page carries the rules: no AI imagery or stock, one accent, Archivo, badge per `BRAND.md`, narration.wav is the voice (never regenerate TTS), 1920x1080, -14 LUFS, poster and contact sheet.
- It builds visuals to the measured word times, not to estimates (rule 9: measure before you plan).
- It must not invent facts, numbers, species or a title; if `packaging.json` has nulls, the title stays the script title and the promise stays unwritten.
- One correction run maximum, after the user has seen the preview. That is the preview gate; record it with `studio gate approve <slug> 8_preview --file film/out/film.mp4`.

## Delivery (Tier 0, unchanged from stages 8-9)
1. `studio qa <slug> --video productions/<slug>/film/out/film.mp4` — the same gate as shorts (resolution, fps, audio, black, freeze, loudness, cue-independent checks, caption text against the script).
2. `studio master <slug> --video productions/<slug>/film/out/film.mp4` — -14 LUFS, <= -1 dBTP, to `renders/final_mastered.mp4`.
3. `studio package <slug>` — packaging from the script + sources; the film builder's `packaging.json` is the title/promise it must match, not a replacement for the packager's outputs.
4. `studio report <slug>` — tier mix and the film-builder entry in `usage.jsonl`.

## Acceptance
- `film/out/film.mp4` exists, 1920x1080, `studio qa` passes, `studio master` reports -14 LUFS within tolerance and <= -1 dBTP.
- `film/out/poster.jpg` and `film/out/contact_sheet.jpg` exist and are readable by `image_reviewer`.
- Narration in the film is byte-derived from `narration.wav` (no regenerated TTS): word onsets land within 0.1 s of `words.json` at the hook, one chapter boundary and the last line.
- `film/brief/style.json` hashes still match `harness/style/APPROVALS.md` at delivery (`studio gate check <slug>`); a restyle mid-film is a new approval, not an edit.
- `film/out/callouts.json` exists and `python scripts/check_callouts.py productions/<slug>` prints `CALLOUTS_OK`: every label's words appear in order in its line (or the line either side) and none drops a negation or a relational word ("half at sea" for "half of what it carries at sea" fails). Warnings (`vague`, `timing`) are printed for the reviewer and do not fail the run.
- `usage.jsonl` has one entry per film-builder call, with the escalation reason from `MODEL_USAGE_POLICY.md` §2.

## Failure modes
- Film builder re-synthesises the narration "to fit the edit" (the measured times are the edit).
- Visuals planned from the script text while ignoring `words.json`, so captions drift.
- A style edited after approval and filmed anyway (the brief refuses; do not bypass it).
- A second correction run smuggled in as "fixes" (budget: one, and only after the user preview).
- Packaging invented in the film because `packaging.json` was null.
