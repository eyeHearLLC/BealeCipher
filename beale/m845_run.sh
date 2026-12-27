#!/bin/zsh
# M8.45 chain for one or more variants: fit stage, pseudo-ciphers, scoring of both arms, controls.
# Every step is resumable (cached tables and draws, jsonl scores). `touch data/derived/b2_known_genuine/STOP`
# stops the scoring loops after the current unit. Usage: beale/m845_run.sh c618 d618
set -e
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
PY=.venv/bin/python
for v in "$@"; do
  $PY -m beale.m845_b2_target prep $v
  $PY -m beale.m845_b2_target pseudo $v
  $PY -m beale.m845_b2_target prep_fab $v
  $PY -m beale.m845_b2_target score $v gen
  $PY -m beale.m845_b2_target score $v fab
  $PY -m beale.m845_b2_target controls $v
done
