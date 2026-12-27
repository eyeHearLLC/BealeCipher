#!/bin/zsh
# M8.72: texts -> null -> nullfit -> controls -> freeze for one PDF year (resumable stages; stop before the real scan).
y=$1
export NUMBA_NUM_THREADS=2
for st in texts null nullfit controls freeze; do
  .venv/bin/python -I beale/m872_psalter_pdfs.py $y $st || { echo "FAILED $st"; exit 1; }
done
echo "$y frozen-stage-complete"
