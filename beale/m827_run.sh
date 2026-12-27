#!/bin/bash
# M8.27 runner: two worker processes (process pools are blocked in the sandbox). Resumable: finished tasks are skipped.
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2 PYTHONPATH=$(pwd)
mkdir -p data/derived/substitution_control
for k in 0 1; do .venv/bin/python -m beale.m827_substitution_control worker $k 2 >> data/derived/substitution_control/worker$k.out 2>&1 & done
wait
