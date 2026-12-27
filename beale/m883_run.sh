#!/bin/zsh
# M8.83 phase 2: run one command of beale/m883_news_reocr.py in two worker processes.
#   beale/m883_run.sh project --arm calib_archive
#   beale/m883_run.sh natural
# ProcessPoolExecutor fails in the sandbox, so the workers are started here. -I: the inputs derive
# from downloads. Each worker is resumable and stops after its current trial when
# data/derived/news_reocr/STOP exists.
set -u
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
step="$1"
shift
outdir=data/derived/news_reocr
mkdir -p "$outdir"
tag=${${(j:_:)@}//--/}
pids=()
for i in 0 1; do
  .venv/bin/python -I beale/m883_news_reocr.py "$step" --part "$i/2" "$@" > "$outdir/$step${tag:+_$tag}.$i.out" 2>&1 &
  pids+=($!)
done
rc=0
for p in $pids; do
  wait "$p" || rc=1
done
print "$(date '+%F %T') m883_run $step $* exit $rc" >> $outdir/run.log
exit $rc
