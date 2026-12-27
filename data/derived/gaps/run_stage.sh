#!/bin/zsh
# usage: run_stage.sh <stage> <worker-tag>
cd .
export NUMBA_NUM_THREADS=2
.venv/bin/python -I beale/m866_gaps.py $1 $2 >> data/derived/gaps/run.log 2>&1
