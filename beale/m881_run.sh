#!/bin/zsh
# M8.81 runner: one heavy process per call, NUMBA_NUM_THREADS=2. Usage: beale/m881_run.sh <stage> [args...]
# Resumable: the null and control stages append to their .jsonl and skip rows already written; touch
# data/derived/b1p2_stage1/STOP to stop after the current unit.
cd "${0:A:h}/.."
export NUMBA_NUM_THREADS=2
mkdir -p data/derived/b1p2_stage1
.venv/bin/python -I beale/m881_b1p2_stage1.py "$@" >> data/derived/b1p2_stage1/stdout_$1.log 2>&1
echo "exit $? $*" >> data/derived/b1p2_stage1/run.log
