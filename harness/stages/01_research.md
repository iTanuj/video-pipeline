# STAGE 1: RESEARCH
**Role** researcher (Tier 1). **Reads** topic string. **Writes** `productions/<slug>/01_research.md`, `sources.json`.

## Prompt
You research a "What If" Short: "<TOPIC>". Find the REAL facts that happen INSIDE the premise (physics, what viewers/animals/objects actually perceive or do). Use web search/fetch. Prefer agencies, university, peer-reviewed sources (NOAA, NASA, MBARI, WHOI, journals). Write numbered claims C1..Cn.

## Output format
`sources.json`: array of `{id:"S1", url, title, publisher, accessed:"YYYY-MM-DD", supports:["C1"]}`.
`01_research.md`: sections: A zones/scale numbers, B the object (e.g. the flashlight), C the AUDIENCE (who perceives it and how), D surprises, E myths to correct, F UNVERIFIED list. Each claim:
`**C10. <plain statement>.** <exact number/range>. Kind: measured|quoted|derived|synthesis. Sources: S4, S12. Confidence H|M|L. <caveat>`
`Kind`: measured = read in a study; quoted = an expert/press quote; derived = your geometry/arithmetic on other claims; synthesis = your reasoning joining claims (e.g. what would happen inside the premise). derived/synthesis can never license an absolute line in the script (STORYTELLING §9 W2), so keep them few and keep the bold statement hedged.

## Hard rules
- Claim budget: at most 35 numbered claims (video #2 replay produced 79, ~4x what the script can use, and made fact-checking slow). Fewer, better-scoped claims beat coverage.
- Exact numbers only if you read them on the page; otherwise write "UNVERIFIED". Never round into a new fact.
- Confidence: H = agency/primary read; M = reputable secondary or abstract only; L = inference. Script may use only H/M.
- Record scope limits ("Monterey Bay only", "short correspondence, inferred, not an experiment").
- Collect 6-10 AUDIENCE reactions that are drawable (flee / ignore / attracted / dazzled / cannot see).
- List myths worth one line each. List what the premise physically changes (e.g. "a white beam contains blue").

## Acceptance (deterministic)
- every `supports` id exists as a claim; every claim has ≥ 1 source id that exists; no claim without a confidence tag; 12-35 claims (hard cap 35: a 50-90 s Short uses ~10-15; prioritise AUDIENCE claims, merge near-duplicates, park the rest in one line under F); ≥ 5 H/M audience claims.
- A DIFFERENT model re-opens 3 random sources and confirms the numbers (fact_checker).

## Worked example (flashlight-ocean)
`C12. Measured reactions: A. fimbria often fled at the onset of white light; far-red caused no flight. Sources S11. M. Species identities unconfirmed.` and `C21. Floodlights may have blinded vent shrimp (Herring et al. 1999, short correspondence; inferred). S34. M.`

## Failure modes seen
Video #2: synthesis claims ("a copy that never backs down") tagged M like a measured result, then narrated as fact ("Neither gives way"); tag them `Kind: synthesis`. Invented range numbers; secondary-source numbers presented as H; a claim that only holds at one site stated as general ("most animals"); a hobby-source number used as fact. Fix: scope the claim, lower confidence, or cut.
