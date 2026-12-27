#!/bin/zsh
cd .
export NUMBA_NUM_THREADS=2
.venv/bin/python -I beale/m866_gaps.py nm_null $1 >> data/derived/gaps/run.log 2>&1
