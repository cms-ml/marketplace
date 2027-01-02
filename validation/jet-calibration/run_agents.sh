#!/usr/bin/env bash
# Coder (Sonnet 5.6), then validator (Opus 5.6), headless. Start inside tmux on cmslpc after the skims are in work/skim.
# Usage: RUN=run2 run_agents.sh [coder|validator|both]     CLAUDE=<path to the Claude Code CLI if it is not on PATH>
# Results: $RUN/ and $RUN/cms-comparison/; temporary files: work/$RUN/; transcripts: work/logs_${RUN}_coder/ and _validator/ (run1: work/logs_coder/, work/logs_validator/).
set -uo pipefail
RUN=${RUN:?set RUN, e.g. RUN=run2}; STEP=${1:-both}; CLAUDE=${CLAUDE:-claude}
V=$(realpath "$(dirname "$0")"); R=$(realpath "$V/../.."); WORK=$V/work; OUT=$V/$RUN; VAL=$OUT/cms-comparison; TMP=$WORK/$RUN; LOGS=$WORK/logs_$RUN
[ "$STEP" = validator ] || [ ! -e "$OUT/summary.json" ] || { echo "$OUT already has results" >&2; exit 2; }
export CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 PYTHONDONTWRITEBYTECODE=1
P=(--plugin-dir "$R/plugins/cms" --plugin-dir "$R/plugins/jet-calibration" --plugin-dir "$R/plugins/hep-python-tools")
task() { sed -n '/^## Task/,$p' "$1" | tail -n +2 | sed "s#<OUT>#$OUT#g; s#<WORK>#$WORK#g; s#<VAL>#$VAL#g; s#<TMP>#$TMP#g; s#<LOGS>#$LOGS#g"; }
run() { # agent model promptfile logdir
  mkdir -p "$4"; task "$3" > "$4/TASK.md"; date -u +%FT%TZ > "$4/start.txt"
  (cd "$R" && "$CLAUDE" -p --agent "cms:$1" --model "$2" --setting-sources project "${P[@]}" --strict-mcp-config --permission-mode acceptEdits \
    --allowedTools "Bash Read Write Edit Glob Grep Skill TodoWrite" --disallowedTools "WebFetch WebSearch" \
    --output-format stream-json --verbose < "$4/TASK.md" > "$4/transcript.jsonl" 2> "$4/stderr.log")
  local rc=$?; { echo "EXIT $rc"; date -u +%FT%TZ; } > "$4/DONE"; return $rc
}
mkdir -p "$OUT" "$TMP"
if [ "$STEP" != validator ]; then run cms-analysis-coder claude-sonnet-5-6 "$V/PROMPT.md" "${LOGS}_coder" || exit 1; [ -s "$OUT/summary.json" ] || { echo "coder left no summary.json" >&2; exit 1; }; fi
if [ "$STEP" != coder ]; then mkdir -p "$VAL"; run cms-results-validator claude-opus-5-6 "$V/CMS_COMPARISON_PROMPT.md" "${LOGS}_validator"; fi
