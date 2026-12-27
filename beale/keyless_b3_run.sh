#!/bin/zsh
# M8.9: run one phase of beale/keyless_b3.py on two worker processes (NUMBA_NUM_THREADS=2 each), in the
# background, logging to data/derived/keyless_b3/logs/<phase>.w<i>.log. Resumable: finished jobs are skipped.
#   ./beale/keyless_b3_run.sh <phase> [phase2 ...]   phases run one after another
# Stop after the current jobs: touch data/derived/keyless_b3/STOP
cd "$(dirname "$0")/.." || exit 1
LOGS=data/derived/keyless_b3/logs
mkdir -p $LOGS
for ph in "$@"; do
  for w in 0 1; do
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_b3 run $ph --worker $w --nworkers 2 >> $LOGS/$ph.w$w.log 2>&1 &
  done
  wait
  [ -e data/derived/keyless_b3/STOP ] && exit 3
done
