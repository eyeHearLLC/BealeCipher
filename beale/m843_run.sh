#!/bin/zsh
# M8.43 calibration runner: two worker processes (nulls, matcher null, planted controls), then exit.
#   beale/m843_run.sh
# Every step is resumable and logs to data/derived/statutes_realm_v1/run.log;
# `touch data/derived/statutes_realm_v1/STOP` stops both workers after the current unit
# (remove the file before restarting).
set -u
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
out=data/derived/statutes_realm_v1
mkdir -p "$out"
{ .venv/bin/python -I beale/m843_statutes.py null B1p2 && \
  .venv/bin/python -I beale/m843_statutes.py mnull ; } >> "$out/worker0.out" 2>&1 &
p0=$!
{ .venv/bin/python -I beale/m843_statutes.py null B3,B1 && \
  .venv/bin/python -I beale/m843_statutes.py controls B3,B1p2,B1 ; } >> "$out/worker1.out" 2>&1 &
p1=$!
wait $p0
r0=$?
wait $p1
r1=$?
echo "calibration finished: worker exit codes $r0 $r1"
