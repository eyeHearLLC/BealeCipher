#!/bin/zsh
# M8.33 runner: worker processes for one step of beale/m833_bulk_books.py (process pools are blocked
# in the sandbox). Resumable: finished units are skipped. Stop after the current unit with
#   touch data/derived/bulk_books/STOP
# Usage: beale/m833_run.sh <command> [extra arguments]         both workers (parts 0/2 and 1/2)
#        beale/m833_run.sh -1 <i> <command> [extra arguments]  only worker i of the two
cd "${0:A:h}/.."
export NUMBA_NUM_THREADS=2
out=data/derived/bulk_books
mkdir -p $out
workers=(0 1)
if [[ $1 == -1 ]]; then
  workers=($2)
  shift 2
fi
step=$1
shift
for i in $workers; do
  .venv/bin/python -I beale/m833_bulk_books.py $step --part $i/2 "$@" >> $out/worker_${step}_$i.out 2>&1 &
done
wait
print "$(date +%FT%T) $step: workers ($workers) exited" >> $out/run.log
