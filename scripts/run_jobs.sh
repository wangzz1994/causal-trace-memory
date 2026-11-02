#!/usr/bin/env bash
# Generic unattended job runner (main queues and backfill daemons).
#
# usage: run_jobs.sh --jobs FILE --gpu N --summary FILE --tag TAG [--shared] [--after PIDFILE ...]
#
# Job file: one job per line, '|'-separated:  NAME | MIN_FREE_MB | COND | REFS | COMMAND
#   COND  '-' or 'PASS_MARKER:FAIL_MARKER' (files under results/): run when PASS exists, mark SKIPPED when FAIL
#         exists; otherwise undecided (main queue: wait; --shared backfill: defer and try the next job).
#   REFS  '-' or arguments for overnight_summary.py (e.g. '--ref-full mt140_full --ref-sw mt140_sw512').
#   COMMAND  shell command; '@OUT' is replaced by results/NAME. Empty lines and '#' comments are ignored.
# A job with results/_NAME_{DONE,FAILED,SKIPPED} is never run again (restart-safe). With --shared, jobs are claimed
# under an flock on FILE.lock (results/_claim_NAME), so several daemons can drain one list without duplicates.
# --after: wait until the processes in these PID files have exited before taking any job.
# Per job: disk guard (qlib wait_for_disk), wait for MIN_FREE_MB on the GPU, run, mark, summarize, chown.
# Stop by PID only: results/_jobs_TAG.pid (runner), results/_jobs_TAG_segment.pid (current job).
set -u
JOBS=""; GPU_IDX=""; SUMMARY_FILE=""; TAG=""; SHARED=0; AFTER=()
while [ $# -gt 0 ]; do case "$1" in
  --jobs) JOBS="$2"; shift 2;; --gpu) GPU_IDX="$2"; shift 2;; --summary) SUMMARY_FILE="$2"; shift 2;;
  --tag) TAG="$2"; shift 2;; --shared) SHARED=1; shift;; --after) AFTER+=("$2"); shift 2;;
  *) echo "unknown arg $1"; exit 2;; esac; done
R=${Q_R:-/workspace/results}; LOG=${Q_LOG:-/workspace/logs/jobs_${TAG}.log}
export PYTHONPATH=/workspace/src CUDA_VISIBLE_DEVICES=$GPU_IDX PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export SUMMARY_FILE NIGHT_R="$R"
PIDF_PREFIX=_jobs_${TAG}
POLL=${JOBS_POLL_SEC:-300}
cd /workspace; source scripts/qlib.sh
exec >>"$LOG" 2>&1
echo $$ > "$R/_jobs_${TAG}.pid"
echo "=== runner $TAG started $(date -u +%FT%TZ) jobs=$JOBS gpu=$GPU_IDX shared=$SHARED after=${AFTER[*]:-}"

for pf in "${AFTER[@]}"; do
  p=$(cat "$pf" 2>/dev/null || echo ""); while alive "$p"; do sleep 120; done
done
echo "=== $(date -u +%FT%TZ) prerequisites finished; draining $JOBS"

field() { echo "$1" | cut -d'|' -f"$2" | sed 's/^ *//; s/ *$//'; }
resolved() { [ -f "$R/_$1_DONE" ] || [ -f "$R/_$1_FAILED" ] || [ -f "$R/_$1_SKIPPED" ]; }
# cond_state COND -> pass | fail | wait
cond_state() { local c="$1"; [ "$c" = "-" ] && { echo pass; return; }
  local pm=${c%%:*} fm=${c#*:}; [ -f "$R/$pm" ] && { echo pass; return; }; [ -f "$R/$fm" ] && { echo fail; return; }; echo wait; }

# claim_next: print the next runnable job line (claimed if --shared); return 1 if nothing runnable now,
# 2 if every job is resolved or claimed.
claim_next() {
  exec 9>>"$JOBS.lock"; flock 9
  local line name cond st pending=0
  while IFS= read -r line; do
    line=${line%%#*}; [ -z "$(echo "$line" | tr -d ' ')" ] && continue
    name=$(field "$line" 1); resolved "$name" && continue
    if [ "$SHARED" = 1 ] && [ -f "$R/_claim_$name" ]; then continue; fi
    cond=$(field "$line" 3); st=$(cond_state "$cond")
    if [ "$st" = fail ]; then touch "$R/_${name}_SKIPPED"; note "" "## $name — SKIPPED (condition $cond failed) — $(date -u '+%F %H:%M UTC')"; continue; fi
    if [ "$st" = wait ]; then pending=1; [ "$SHARED" = 1 ] && continue; flock -u 9; return 1; fi
    [ "$SHARED" = 1 ] && echo "$TAG $(date -u +%FT%TZ)" > "$R/_claim_$name"
    flock -u 9; echo "$line"; return 0
  done < "$JOBS"
  flock -u 9; [ $pending = 1 ] && return 1; return 2
}

while true; do
  line=$(claim_next); rc=$?
  if [ $rc -eq 2 ]; then break; fi
  if [ $rc -eq 1 ]; then sleep "$POLL"; continue; fi
  name=$(field "$line" 1); minmb=$(field "$line" 2); refs=$(field "$line" 4); cmd=$(field "$line" 5-)
  [ "$refs" = "-" ] && refs=""
  cmd=${cmd//@OUT/$R/$name}
  [ "${minmb:-0}" -gt 0 ] && wait_mem "$minmb"
  echo "$TAG $name $(date -u +%FT%TZ)" > "$R/_jobs_${TAG}_current"
  seg "$name" "$refs" bash -c "$cmd"
  rm -f "$R/_jobs_${TAG}_current"
done
note "" "## runner $TAG finished — $(date -u '+%F %H:%M UTC')"
rm -f "$R/_jobs_${TAG}.pid" "$R/_jobs_${TAG}_segment.pid"; fixown
touch "$R/_jobs_${TAG}_DONE"
