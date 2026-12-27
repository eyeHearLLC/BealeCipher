#!/bin/zsh
# M8.40 calibration runner: two worker processes (nulls, matcher null, planted controls), then exit.
#   beale/m840_run.sh
# Every step is resumable and logs to data/derived/stubbs_select_charters/run.log;
# `touch data/derived/stubbs_select_charters/STOP` stops both workers after the current unit
# (remove the file before restarting).
set -u
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
out=data/derived/stubbs_select_charters
mkdir -p "$out"
{ .venv/bin/python -I beale/m840_stubbs.py null B1p2 && \
  .venv/bin/python -I beale/m840_stubbs.py mnull && \
  .venv/bin/python -I beale/m840_stubbs.py controls B3,B1p2,B1 ; } >> "$out/worker0.out" 2>&1 &
p0=$!
.venv/bin/python -I beale/m840_stubbs.py null B3,B1 >> "$out/worker1.out" 2>&1 &
p1=$!
wait $p0
r0=$?
wait $p1
r1=$?
echo "calibration finished: worker exit codes $r0 $r1"
