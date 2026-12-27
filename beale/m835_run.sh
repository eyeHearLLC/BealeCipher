#!/bin/zsh
# M8.35 runner: starts the two worker processes of one stage and waits for both.
#   beale/m835_run.sh build|null|control|scan
# Each worker takes half of the 64 shards, is resumable, and logs to
# data/derived/wikisource_scan/run.log; `touch data/derived/wikisource_scan/STOP` stops them.
set -u
cd "$(dirname "$0")/.."
stage="$1"
export NUMBA_NUM_THREADS=2
out=data/derived/wikisource_scan
mkdir -p "$out"
.venv/bin/python -I beale/m835_wikisource.py "$stage" --part 0/2 >> "$out/$stage.0.out" 2>&1 &
p0=$!
.venv/bin/python -I beale/m835_wikisource.py "$stage" --part 1/2 >> "$out/$stage.1.out" 2>&1 &
p1=$!
wait $p0
r0=$?
wait $p1
r1=$?
echo "$stage finished: worker exit codes $r0 $r1"
