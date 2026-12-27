#!/bin/zsh
# M8.53 stage A: run one command of beale/m853_news_columns.py in two worker processes.
#   beale/m853_run.sh parse
#   beale/m853_run.sh null
#   beale/m853_run.sh natural --reader columns --half held
# ProcessPoolExecutor fails in the sandbox, so the workers are started here. -I: the hOCR files are
# untrusted input. Each worker is resumable and stops after its current unit when
# data/derived/news_columns/STOP exists.
set -u
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
step="$1"
shift
outdir=data/derived/news_columns
mkdir -p "$outdir"
pids=()
for i in 0 1; do
  .venv/bin/python -I beale/m853_news_columns.py "$step" --part "$i/2" "$@" > "$outdir/$step.$i.out" 2>&1 &
  pids+=($!)
done
rc=0
for p in $pids; do
  wait "$p" || rc=1
done
exit $rc
