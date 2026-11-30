# Stage-prompt behaviour rubric

What this measures: whether a Tier-1 model, given a frozen input and the stage file
verbatim, produces output that follows the stage's own rules. `scripts/check_scout.py`
and `scripts/check_script.py` already decide most deterministic rules; this rubric
names them as assertions so a prompt edit can be scored before and after.

`[D]` = deterministic, a script decides. `[J]` = judged by a *different* model
(default role `fact_checker`); a `[J]` pass counts only when the grader's `quote` is a
verbatim substring of the generated output.

Run: `scripts/run_stage_evals.py stage0|stage2|stage3|all`. Scenarios live in
`harness/evals/scenarios/`; results are written per stage to
`harness/evals/results/<UTC date>-<stage>.json`. A stage exits non-zero when any `[D]`
assertion fails; judged failures are reported, never exit-coded.

## Stage 0 — scout (`harness/stages/00_scout.md`)

| ID | Kind | Assertion | Decided by |
|---|---|---|---|
| SC0-1 | D | The document is a valid `00_premises.json` with exactly 10 premises. | `check_scout.check_document` (schema + count) |
| SC0-2 | D | All premise `id`s and `subject`s are unique. | `check_scout.check_document` (id/subject table) |
| SC0-3 | D | Every `topic` is spelled exactly as a top topic of the frozen digest. | digest table parsed by the runner, passed as `ranked` |
| SC0-4 | D | Every title is at most 60 characters, contains no digits, carries no banned phrase or hedge, and copies no evidence title. | `check_scout.check_title` via `check_premise` |
| SC0-5 | D | Every scene template exists in the registry or is `NEW:<name>`, and class-T templates count as new. | `check_scout.check_premise` with `template_classes` |
| SC0-6 | J | `one_still` describes ONE frame drawable as code (silhouette, stage, light), not a montage, crowd, face or text-in-frame. | grader |
| SC0-7 | J | `mechanism_claim` names a researchable mechanism and does not already contain the outcome it is supposed to explain. | grader |

## Stage 2 — concepts (`harness/stages/02_concepts.md`)

| ID | Kind | Assertion | Decided by |
|---|---|---|---|
| SC2-1 | D | The document validates against `harness/schemas/concepts.schema.json`. | `jsonschema` |
| SC2-2 | D | Concept ids are unique and `recommended` names one of them. | runner |
| SC2-3 | D | Every `total` equals the sum of that concept's six scores. | runner |
| SC2-4 | D | Every `story_arc` has 5-7 beats and no two concepts share a `signature_visual`. | runner |
| SC2-5 | D | No `premise` carries a disclaimer or an "imagine" / "hypothetical" / "in theory" / "pretend" hedge. | runner (lexical) |
| SC2-6 | J | The three concepts differ in FRAMING DEVICE, not merely in topic or wording. | grader |

## Stage 3 — script (`harness/stages/03_script.md`)

| ID | Kind | Assertion | Decided by |
|---|---|---|---|
| SC3-1 | D | `scripts/check_script.py` prints ACCEPT_OK on the generated script in a temp production dir (schema, words, digits, spelling, claims, W1-W4). | `check_script.main` in-process |
| SC3-2 | D | The hook line (first line) is at most 4 words. | runner |
| SC3-3 | D | The subject's spoken noun appears before any he/she/they (rule W3). | runner, same rule as `check_script.whole_script_checks` W3 |
| SC3-4 | J | The ending names the last state in the ledger (no colour or value the story already left). | grader |
| SC3-5 | J | No untested outcome is narrated as a verdict or fact ("never gives way", "always wins"). | grader |

## Not covered by any check yet

These have no deterministic check anywhere in the repo. The eval records them as
judged verdicts only, so they are the first place a prompt regression can hide:

1. **SC0-6** — whether a `one_still` is genuinely one drawable frame. The scout blind
   test (`--blind`) reads words, not pictures, and cannot see a montage.
2. **SC0-7** — whether a `mechanism_claim` still contains its own answer. A string
   check cannot tell "chameleons change colour" from "chameleons change colour by
   moving crystals".
3. **SC2-6** — whether concepts differ in framing device. Nothing measures structure;
   three reworded variants of one device pass every schema and score check.
4. **SC3-4** — "the ending names the last state" is partly protected by W1 (a line may
   not name a state that never changed) but W1 does not require the LAST line to name
   the CURRENT state; that half is judged only.
5. **SC3-5** — outcomes narrated as fact. W2 catches absolutes resting on weak claims,
   but a flat declarative with no absolute ("The rival gives up.") passes the checker.

Also partially covered, worth knowing when reading a result: SC2-5 is lexical (a
disclaimer phrased without the listed words passes), and SC3-3 is only as good as the
`subject` and `subject_aliases` the model declares.
