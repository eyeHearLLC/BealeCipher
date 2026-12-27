#!/bin/zsh
# M8.36b runner: starts two worker processes of one stage and waits for both.
#   beale/m836b_run.sh controls|scan [targets]     (targets: comma-separated, default all three)
# Each worker takes every second item, is resumable, and logs to
# data/derived/period_targets_ocr/run.log; `touch data/derived/period_targets_ocr/STOP` stops them
# after the current item (remove the file before restarting).
set -u
cd "$(dirname "$0")/.."
stage="$1"
tg="${2:-B3,B1_part2,B1}"
export NUMBA_NUM_THREADS=2
out=data/derived/period_targets_ocr
mkdir -p "$out"
.venv/bin/python -I beale/m836b_ocr_tolerant.py "$stage" --targets "$tg" --part 0/2 >> "$out/$stage.0.out" 2>&1 &
p0=$!
.venv/bin/python -I beale/m836b_ocr_tolerant.py "$stage" --targets "$tg" --part 1/2 >> "$out/$stage.1.out" 2>&1 &
p1=$!
wait $p0
r0=$?
wait $p1
r1=$?
echo "$stage finished: worker exit codes $r0 $r1"
