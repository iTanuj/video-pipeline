#!/usr/bin/env bash
# Run one OpenCode coding worker (Tier 1 by default) on a prompt file.
# Usage: scripts/oc_worker.sh <job-name> <prompt-file> [model]
# Model defaults to the PRIMARY worker (OpenCode Go DeepSeek V4.1 Flash). Backup: hiveai/deepseek-ai/deepseek-v4.1-flash-1017
# (pass it as the 3rd argument when OpenCode Go is down or the user pins it). Usage lines include token counts.
set -euo pipefail
NAME="$1"; PROMPT_FILE="$2"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODEL="${3:-${OC_MODEL:-opencode-go/deepseek-v4.1-flash}}"
LOG_DIR="${OC_LOG_DIR:-$ROOT/.work/logs}"; mkdir -p "$LOG_DIR"
USAGE="${OC_USAGE:-$ROOT/.work/usage.jsonl}"
OC_BIN="${OC_BIN:-opencode}"
# Watchdog: a Hive run once hung 3.5 h without writing a byte. Stop a run whose log has not grown for
# OC_IDLE_SECONDS (default 20 min; long renders finish well inside that), log it, retry once.
IDLE_LIMIT="${OC_IDLE_SECONDS:-1200}"; POLL="${OC_POLL_SECONDS:-30}"

# run_oc <title> <prompt> <log>: one OpenCode run under the watchdog; returns its exit code, 124 when stopped.
run_oc() {
  local title="$1" prompt="$2" log="$3" pid last=-1 size idle=0 rc
  : > "$log"   # the run appends, so the watchdog's own line cannot be overwritten by a late write
  "$OC_BIN" run --auto --archived --title "$title" -m "$MODEL" "$prompt" >> "$log" 2>&1 &
  pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    sleep "$POLL"
    size=$(stat -f %z "$log" 2>/dev/null || stat -c %s "$log" 2>/dev/null || echo 0)
    if [ "$size" != "$last" ]; then last=$size; idle=0; else idle=$((idle + POLL)); fi
    if [ "$idle" -ge "$IDLE_LIMIT" ]; then
      pkill -TERM -P "$pid" 2>/dev/null; kill -TERM "$pid" 2>/dev/null; sleep 3
      pkill -KILL -P "$pid" 2>/dev/null; kill -KILL "$pid" 2>/dev/null
      wait "$pid" 2>/dev/null
      echo "WATCHDOG: no output for ${idle}s, run stopped" >> "$log"
      return 124
    fi
  done
  wait "$pid"; rc=$?
  return $rc
}
cd "$ROOT"

# Report this run into studio.tasks (best effort: recording must never break the worker).
# OC_NO_TASKS=1 disables it; OC_TASKS_ROOT points the registry at another root (tests).
TASK_ID=""
TASK_ROOT=""
if [ -n "${OC_TASKS_ROOT:-}" ]; then TASK_ROOT="--root $OC_TASKS_ROOT"; fi
task_on() {
  [ "${OC_NO_TASKS:-0}" != "1" ] && [ -x "$ROOT/.venv/bin/python" ]
}
task_start() {
  task_on || return 0
  TASK_ID="$("$ROOT/.venv/bin/python" -m studio.tasks start \
    --kind worker --title "$NAME" --log "$LOG_DIR/$NAME.log" --pid $$ \
    --meta "model=$MODEL" $TASK_ROOT 2>/dev/null | head -n 1)" || true
}
task_end() {
  local rc="${1:-$?}" id="$TASK_ID"
  TASK_ID=""
  [ -n "$id" ] || return 0
  "$ROOT/.venv/bin/python" -m studio.tasks end "$id" --exit "$rc" \
    --log "$LOG_DIR/$NAME.log" $TASK_ROOT >/dev/null 2>&1 || true
}
task_start
trap 'task_end' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

COMMON="$(dirname "$PROMPT_FILE")/_common.md"
PROMPT="$( [ -f "$COMMON" ] && cat "$COMMON"; echo; cat "$PROMPT_FILE")"
START=$(date +%s)
set +e
run_oc "worker-$NAME" "$PROMPT" "$LOG_DIR/$NAME.log"; RC=$?
# One automatic retry on a provider transport error (Hive drops sockets): same model, resume note,
# the first log kept as <name>.try1.log. Quality failures are NOT retried here.
if [ $RC -ne 0 ] && grep -qE "Transport: |ECONNRESET|socket connection was closed|Invalid or expired token|^WATCHDOG: " "$LOG_DIR/$NAME.log"; then
  mv "$LOG_DIR/$NAME.log" "$LOG_DIR/$NAME.try1.log"
  RESUME=$'\n\n## Resume note (automatic)\nA previous run of this exact job died on a provider transport error or was stopped by the watchdog after going silent. Files it wrote are on disk: list files newer than the prompt, read them, keep what is correct, finish the rest, then run the full verification.'
  run_oc "worker-$NAME-retry" "$PROMPT$RESUME" "$LOG_DIR/$NAME.log"; RC=$?
fi
set -e
task_end "$RC"
END=$(date +%s)
# Token counts come from OpenCode's own session database (read-only), summed over this job's runs
# (first run + automatic retry). Hive-provider runs are recorded there too. Empty on any error.
TOK="$(python3 -I - "$NAME" "$START" <<'PY' 2>/dev/null || true
import os, sqlite3, sys
name, start = sys.argv[1], int(sys.argv[2]) * 1000
try:
    c = sqlite3.connect("file:" + os.path.expanduser("~/.local/share/opencode/opencode.db") + "?mode=ro", uri=True)
    r = c.execute("select coalesce(sum(tokens_input),0), coalesce(sum(tokens_output),0), coalesce(sum(tokens_reasoning),0),"
                  " coalesce(sum(tokens_cache_read),0) from session_v2 where title in (?, ?) and time_created >= ?",
                  (f"worker-{name}", f"worker-{name}-retry", start - 2000)).fetchone()
    print(f',"tokens_in":{r[0]},"tokens_out":{r[1]},"tokens_reasoning":{r[2]},"tokens_cache_read":{r[3]}')
except Exception:
    pass
PY
)"
printf '{"ts":"%s","job":"%s","model":"%s","tier":1,"exit":%d,"seconds":%d%s}\n' \
  "$(date -u +%FT%TZ)" "$NAME" "$MODEL" "$RC" "$((END-START))" "$TOK" >> "$USAGE"
echo "worker $NAME exit $RC in $((END-START))s (log: $LOG_DIR/$NAME.log)"
exit $RC
