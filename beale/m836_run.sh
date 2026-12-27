#!/bin/zsh
# M8.36 runner: starts the two worker processes of one stage and waits for both.
#   beale/m836_run.sh power|scan
# Each worker takes every second item, is resumable, and logs to
# data/derived/period_targets_scan/run.log; `touch data/derived/period_targets_scan/STOP` stops them
# after the current item (remove the file before restarting).
set -u
cd "$(dirname "$0")/.."
stage="$1"
export NUMBA_NUM_THREADS=2
out=data/derived/period_targets_scan
mkdir -p "$out"
.venv/bin/python -I beale/m836_period_targets.py "$stage" --part 0/2 >> "$out/$stage.0.out" 2>&1 &
p0=$!
.venv/bin/python -I beale/m836_period_targets.py "$stage" --part 1/2 >> "$out/$stage.1.out" 2>&1 &
p1=$!
wait $p0
r0=$?
wait $p1
r1=$?
echo "$stage finished: worker exit codes $r0 $r1"
