# Shared helpers for unattended queues (sourced). Expects R, SUMMARY_FILE, GPU_IDX, PIDF_PREFIX.
fixown() { chown -R 1001:0 /workspace/results /workspace/logs 2>/dev/null || true; }
free_mb() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits -i "$GPU_IDX" | tr -d ' '; }
note() { printf '%s\n' "$@" >> "$R/$SUMMARY_FILE"; fixown; }
alive() { [ -n "$1" ] && kill -0 "$1" 2>/dev/null; }
# wait_for <pid_file> <done_marker>: until the marker exists or the PID recorded in pid_file is gone
wait_for() { local p; p=$(cat "$1" 2>/dev/null || echo ""); until [ -f "$2" ] || ! alive "$p"; do sleep 120; done; }
# wait_mem <MiB> [max_seconds]: returns 1 on timeout
wait_mem() { local t0=$(date +%s); until [ "$(free_mb)" -ge "$1" ]; do
    echo "$(date -u +%FT%TZ) GPU$GPU_IDX free $(free_mb) MiB < $1, waiting"
    [ -n "${2:-}" ] && [ $(( $(date +%s) - t0 )) -ge "$2" ] && return 1; sleep 300; done; }
# seg <name> "<summary refs>" cmd...: run, mark DONE/FAILED, append summary; never exits the queue
seg() { local name="$1" refs="$2"; shift 2
  wait_for_disk "$name"
  [ -d "$R/$name" ] && mv "$R/$name" "$R/_partial_${name}_$(date -u +%H%M%S)"
  echo "--- $(date -u +%FT%TZ) start $name (GPU$GPU_IDX free $(free_mb) MiB): $*"
  "$@" & echo $! > "$R/${PIDF_PREFIX}_segment.pid"; wait $!; local rc=$?
  echo "--- $(date -u +%FT%TZ) end $name rc=$rc"
  if [ $rc -eq 0 ]; then touch "$R/_${name}_DONE"; python scripts/overnight_summary.py "$name" DONE $refs || true
  else touch "$R/_${name}_FAILED"; python scripts/overnight_summary.py "$name" "FAILED rc=$rc" $refs || true; fi
  fixown; return $rc; }
# wait_for_disk: before a segment starts, wait until the results disk has >= DISK_MIN_MB free (default 3 GB), checking
# every DISK_CHECK_SEC s (one run writes up to ~0.5 GB of trajectories).
disk_free_mb() { df -Pm /workspace | awk 'NR==2{print $4}'; }
wait_for_disk() { local min=${DISK_MIN_MB:-3072} iv=${DISK_CHECK_SEC:-600}
  while [ "$(disk_free_mb)" -lt "$min" ]; do
    echo "$(date -u +%FT%TZ) ${1:-}: free disk $(disk_free_mb) MiB < $min MiB, waiting"; sleep "$iv"; done; }
