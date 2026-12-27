#!/bin/zsh
# M8.48 calibration runner: two worker processes (nulls, matcher null, planted controls), then exit.
#   beale/m848_run.sh
# Every step is resumable and logs to data/derived/stubbs_1870/run.log;
# `touch data/derived/stubbs_1870/STOP` stops both workers after the current unit
# (remove the file before restarting).
set -u
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
out=data/derived/stubbs_1870
mkdir -p "$out"
{ .venv/bin/python -I beale/m848_stubbs_1870.py null B1p2 && \
  .venv/bin/python -I beale/m848_stubbs_1870.py mnull && \
  .venv/bin/python -I beale/m848_stubbs_1870.py controls B1 && \
  .venv/bin/python -I beale/m848_stubbs_1870.py controls_extra B1 ; } >> "$out/worker0.out" 2>&1 &
p0=$!
{ .venv/bin/python -I beale/m848_stubbs_1870.py null B3,B1 && \
  .venv/bin/python -I beale/m848_stubbs_1870.py controls B3,B1p2 && \
  .venv/bin/python -I beale/m848_stubbs_1870.py controls_extra B3,B1p2 ; } >> "$out/worker1.out" 2>&1 &
p1=$!
wait $p0
r0=$?
wait $p1
r1=$?
echo "calibration finished: worker exit codes $r0 $r1" | tee -a "$out/run.log"
