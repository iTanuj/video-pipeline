# STAGE 9: PACKAGE (YouTube)
**Role** packager (Tier 1: GLM 5.3 Flash). **Reads** `03_script.json`, `sources.json`, `07_timeline.json`. **Writes** `10_package/{title_candidates.json,description.md,tags.txt,pinned_comment.md,captions.srt,package.json}` via `studio package <slug>` (Tier 0 builds files; the model drafts text only).

## Prompt
Draft 8 title candidates (≤ 70 chars, front-load the "What If ..." premise), a description (first line = the premise question; then 2-3 lines of facts that are IN the video; then "Sources:" with the cited URLs only; US spelling), 5 hashtags, one pinned comment (≤ 120 chars, a choice question).

## Hard rules
- **Name the subject.** Every title, and the text on every thumbnail, must contain the subject words from `productions/<slug>/subject.json` (`{"subject_terms": ["lottery", "powerball", "jackpot"]}`). A mystery phrase is allowed only next to the subject, never instead of it: a phrase a viewer cannot decode before clicking hides the video. Evidence (2026-11-28 audit):
  - Bad: the lottery long video was titled "Your Two-Dollar Ticket vs the Math Behind the Sign" and its thumbnail said "$1.5 BILLION ON PURPOSE." Neither says lottery, Powerball or jackpot. It got 1 view.
  - Bad: the flashlight Short's thumbnail said "THE DEEP SAW YOU", which never says the video is about a flashlight in the ocean.
  - Good: "Why Did Powerball Make Its Jackpot Harder to Win?" names the subject in the title, and the thumbnail can carry the mystery next to it ("$1.5 BILLION, ON PURPOSE").
  - `scripts/check_packaging.py <slug>` enforces this as a package-stage accept: a nameless title fails the stage and goes through the correction ladder like any other accept failure.
- Facts and hedges must match the narration: if the video says "Most", the description says "Most" (pilot bug: "Every eye ... is built for blue").
- Do not claim more than the claim confidence allows; no clickbait verbs that overstate ("hate", "kills").
- Sources: only those cited by `claim_ids` actually used in the script.
- Music/ambience credits come from `assets/music/catalog.json` (each track's `credit_line`) and the SFX README (the bed) automatically: the tool appends a `Credits:` block after `Sources:` and fails if a track is uncatalogued or a CC BY track has no credit line.
- Title ranking by the tool is a heuristic; the user chooses.
- No en dash (U+2013) or em dash (U+2014) in anything the audience sees, per the brand rule. The tool replaces them with ", " or ": " and fails if one survives; chapter titles are checked too.

## Acceptance
Titles ≤ 70 chars; description contains only sources used; no Latin-name/citation spam in the first 2 lines; pinned comment ≤ 120 chars; hashtags include #Shorts.

## Long-form (landscape)
A production whose `07_timeline.json` frame is wider than tall (`width > height`, i.e. 1920x1080) is packaged as a landscape long-form explainer, not a Short. The format is derived from the timeline alone; portrait behaviour is unchanged.

- **No `#Shorts`.** The validator rejects the word in hashtags, tags and the description, and never inserts it. The prompt says "landscape long-form explainer (about N minutes) on a <channel> channel", N taken from the timeline duration. The channel name, handle and tagline come from `config/channel.yaml` (single source: Lever Theory, @LeverTheory, "Find the hidden lever."); the portrait Shorts prompt is unchanged.

### Film-stage productions (no `07_timeline.json`)
A film built in `film/` has no timeline. The stage still runs when `film/out/film.mp4` exists (format from ffprobe, landscape when width > height, duration from the file) or, without the render, when `film/brief/` exists (landscape 1920x1080). Captions are copied from `film/out/captions.srt` to `10_package/captions.srt`; the fact lines and music plan come from `05_storyboard.json` (falling back to `film/brief/music.json`). Everything below then applies unchanged.

- **Chapters (Tier 0, no model).** From `03_script.json` `structure.chapters` (`title`, `lines` such as `"L01, L02, ..."`) and `06_audio/timing.json` `segment_times` (`{"L01": [start, end]}`): each chapter starts at the start of its first line, and the first chapter is forced to 0:00.
  - Enforced by a check: first chapter at 0:00, at least 3 chapters, each at least 10 s long, starts strictly ascending. A broken script fails packaging with a clear message instead of shipping bad chapters.
  - Rendered as a `Chapters:` block (`M:SS Title` per line) in `description.md`, directly after the facts lines and before `Sources:`, and as a `chapters` list in `package.json` (`time`, `start`, `title`).
- **Everything else is unchanged:** sources, credits from `assets/music/catalog.json`, SRT, title ranking and the honesty/consistency warnings. Source lines are rendered `Publisher: Title · URL` (middle dot, never a dash).
- **Optional footer:** when the script's `packaging.description_footer` (or the film brief's `packaging.json`) holds a line, it is written as its own plain paragraph after the facts and before `Chapters:`. Used for the responsible-gambling helpline, which is a public help line, not a disclaimer about the video.
- **Portrait:** no chapters, `#Shorts` still required in the first three hashtags.

## Worked example
Top titles for the pilot: "What Do Deep-Sea Eyes See When Your Light Turns On?" / "The Deep Left a One-Star Review". Preferred by the reviewer: "What If You Shine a Flashlight at the Bottom of the Ocean?" (premise first).

## Failure modes
Title with an overstated verb; description repeating a fact the video hedged; sources not cited by the script; ranking changing between runs.
