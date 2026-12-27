#!/bin/zsh
# M8.84 phase 2, part A: sets -> confirm -> align (two workers each, one if M8.86's scan has started) -> check -> report.
# Resumable: rerun after a restart; finished units are skipped. Stop: touch data/derived/clean_bulk/STOP
set -u
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
PY=".venv/bin/python -I beale/m884p2_clean_bulk.py"
D=data/derived/clean_bulk
mkdir -p $D
for step in sets confirm align; do
  echo "$(date '+%Y-%m-%dT%H:%M:%S') chain: begin $step" >> $D/run.log
  if [[ -f data/derived/ia_t2/FETCH_COMPLETE ]]; then      # M8.86's scan stage: one heavy process only
    ${=PY} $step > $D/worker_${step}_0.out 2>&1
  else
    ${=PY} $step --part 0/2 > $D/worker_${step}_0.out 2>&1 &
    p0=$!
    ${=PY} $step --part 1/2 > $D/worker_${step}_1.out 2>&1 &
    p1=$!
    wait $p0 $p1
    ${=PY} $step > $D/worker_${step}_rest.out 2>&1      # anything a worker left (resumes, skips done units)
  fi
  [[ -f $D/STOP ]] && { echo "$(date '+%Y-%m-%dT%H:%M:%S') chain: STOP after $step" >> $D/run.log; exit 3; }
done
${=PY} check > $D/check.out 2>&1
${=PY} report > $D/report.out 2>&1
echo "$(date '+%Y-%m-%dT%H:%M:%S') chain: part A done" >> $D/run.log
