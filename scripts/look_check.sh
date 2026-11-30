#!/usr/bin/env bash
# Independent look check of one job's frame strip by the cheap checker model (GLM), before the job counts as done.
# Usage: scripts/look_check.sh <job> <strip.png> [intent-file]
#   strip.png   from scripts/scene_strip.py (one row of 6 frames per scene)
#   intent-file optional: one line per scene saying what it must show ("S39 | two sharks swim right; blue arrives on 'Cold'")
# Writes .work/look/<job>.md; first line "VERDICT: PASS" or "VERDICT: FAIL"; exit 0 on PASS, 1 on FAIL, 2 on no verdict.
# Model: OC_REVIEW_MODEL, default opencode-go/glm-5.3-flash (pass the Hive id while the user's Hive pin is on).
set -euo pipefail
JOB="$1"; STRIP="$2"; INTENT="${3:-}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
MODEL="${OC_REVIEW_MODEL:-opencode-go/glm-5.3-flash}"
OUT=".work/look/$JOB.md"; PROMPT=".work/prompts/look_$JOB.md"
mkdir -p .work/look .work/prompts
[ -f "$STRIP" ] || { echo "no strip: $STRIP"; exit 2; }
rm -f "$OUT"
{
  echo "# Job look_$JOB: independent look check (read-only except the report)"
  echo
  echo "Open this one image once: $STRIP . Each row is one scene of a 16:9 science video, 6 frames left to right in time, the scene id at the top left of the row. Do not open any other image and do not read code."
  if [ -n "$INTENT" ] && [ -f "$INTENT" ]; then echo; echo "What each scene must show:"; cat "$INTENT"; fi
  cat <<'EOF'

Report only VISIBLE defects a viewer would notice: an animal overlapping another animal or land, or outside the water; cropped heads or bodies in the middle of a scene; doubled or detached parts; a shape squashed to a sliver; a subject too small to read or a frame that looks empty or unfinished; something that does not match "what each scene must show"; two rows that look nearly identical; important things below the caption line (bottom 20% of the frame); flicker-like jumps between neighbouring frames.
Do not judge style or colour taste. Do not suggest fixes.

Write the file REPORT_PATH and nothing else. Its first line is exactly `VERDICT: PASS` (no medium or high defect) or `VERDICT: FAIL`. Then one line per defect: `Sxx | high/medium/low | what is visibly wrong, which frame (1-6)`. No other edits, no verification commands.
EOF
} | sed "s#REPORT_PATH#$OUT#" > "$PROMPT"
set +e
"$ROOT/scripts/oc_worker.sh" "look_$JOB" "$PROMPT" "$MODEL" > /dev/null
set -e
if [ ! -f "$OUT" ]; then echo "look_check $JOB: no report written (see .work/logs/look_$JOB.log)"; exit 2; fi
head -n 1 "$OUT"
case "$(head -n 1 "$OUT")" in
  "VERDICT: PASS"*) exit 0 ;;
  "VERDICT: FAIL"*) cat "$OUT" | tail -n +2 | head -n 12; exit 1 ;;
  *) echo "look_check $JOB: report has no verdict line"; exit 2 ;;
esac
