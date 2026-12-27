#!/bin/zsh
# M8.78 (H296): run phases of beale/m878_run.py on two worker processes (NUMBA_NUM_THREADS=2 each), logging to
# data/derived/period_spelling/logs/<phase>.w<i>.log and a combined run.log. Resumable: finished jobs are skipped.
#   ./beale/m878_run.sh <phase> [phase2 ...]   phases: power null target (one after another)
# Stop after the current jobs: touch data/derived/period_spelling/STOP
cd "$(dirname "$0")/.." || exit 1
LOGS=data/derived/period_spelling/logs
mkdir -p $LOGS
for ph in "$@"; do
  echo "$(date '+%Y-%m-%d %H:%M:%S') start $ph" >> data/derived/period_spelling/run.log
  for w in 0 1; do
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m878_run.py run $ph --worker $w --nworkers 2 >> $LOGS/$ph.w$w.log 2>&1 &
  done
  wait
  echo "$(date '+%Y-%m-%d %H:%M:%S') end $ph" >> data/derived/period_spelling/run.log
  [ -e data/derived/period_spelling/STOP ] && exit 3
done
