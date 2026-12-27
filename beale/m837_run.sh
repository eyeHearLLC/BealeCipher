#!/bin/zsh
# M8.37 runner: starts two worker processes of one stage and waits for both.
#   beale/m837_run.sh <stage> [extra arguments passed to both workers]
# Stages that split the texts between workers: step0 (one worker only), align, null, power,
# ocontrols, scan, oscan. Each worker takes every second text, is resumable, and logs to
# data/derived/period_web_scan/run.log; `touch data/derived/period_web_scan/STOP` stops both after
# the current text (remove the file before restarting).
set -u
cd "$(dirname "$0")/.."
stage="$1"
shift
export NUMBA_NUM_THREADS=2
out=data/derived/period_web_scan
mkdir -p "$out"
.venv/bin/python -I beale/m837_period_web.py "$stage" --part 0/2 "$@" >> "$out/$stage.0.out" 2>&1 &
p0=$!
.venv/bin/python -I beale/m837_period_web.py "$stage" --part 1/2 "$@" >> "$out/$stage.1.out" 2>&1 &
p1=$!
wait $p0
r0=$?
wait $p1
r1=$?
echo "$stage finished: worker exit codes $r0 $r1"
