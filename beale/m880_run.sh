#!/bin/zsh
# M8.80: launch one worker of a step (zsh; run from the repo root).  Usage: beale/m880_run.sh <cmd> <part> [extra args]
cd "$(dirname "$0")/.."
step=$1; shift; part=$1; shift
NUMBA_NUM_THREADS=2 exec .venv/bin/python -I beale/m880_as_pages.py "$step" --part "$part" "$@" \
  >> data/derived/as_pages/${step}_${part//\//of}.out 2>&1
