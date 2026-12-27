#!/bin/bash
# M8.23 prototype runner: ./beale/keyless_next_run.sh <worker> <nworkers> <exp> [<exp> ...]   (synthetic controls only)
cd "$(dirname "$0")/.."
W=$1; N=$2; shift 2
export NUMBA_NUM_THREADS=2 PYTHONPATH=$(pwd)
for e in "$@"; do
  ex=${e%%:*}; rest=${e#*:}; [ "$rest" = "$e" ] && rest=""
  .venv/bin/python -m beale.keyless_next_proto $ex --worker $W --nworkers $N $rest >> data/derived/keyless_next/logs/$ex.w$W.log 2>&1
done
