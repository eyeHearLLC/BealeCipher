#!/bin/zsh
# M8.44 runner: starts two worker processes of one stage and waits for both.
#   beale/m844_run.sh controls|mscan|xscan [targets]     (targets: comma-separated, default all three)
# Each worker takes every second cell or item, is resumable, and logs to
# data/derived/virginia_imprints/run.log; `touch data/derived/virginia_imprints/STOP` stops them
# after the current cell or item (remove the file before restarting).
set -u
cd "$(dirname "$0")/.."
stage="$1"
tg="${2:-B3,B1_part2,B1}"
export NUMBA_NUM_THREADS=2
out=data/derived/virginia_imprints
mkdir -p "$out"
if [[ "$stage" == "xscan" ]]; then
  .venv/bin/python -I beale/m844_virginia_imprints.py xscan --part 0/2 >> "$out/$stage.0.out" 2>&1 &
  p0=$!
  .venv/bin/python -I beale/m844_virginia_imprints.py xscan --part 1/2 >> "$out/$stage.1.out" 2>&1 &
  p1=$!
else
  .venv/bin/python -I beale/m844_virginia_imprints.py "$stage" --targets "$tg" --part 0/2 >> "$out/$stage.0.out" 2>&1 &
  p0=$!
  .venv/bin/python -I beale/m844_virginia_imprints.py "$stage" --targets "$tg" --part 1/2 >> "$out/$stage.1.out" 2>&1 &
  p1=$!
fi
wait $p0
r0=$?
wait $p1
r1=$?
echo "$stage finished: worker exit codes $r0 $r1"
