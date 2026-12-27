#!/bin/zsh
# M8.82 real pass and checks after the freeze: two worker processes of one stage.
#   beale/m882_run.sh xscan|mscan|posthoc [targets]
# Resumable; `touch data/derived/ia_rest/STOP` stops the workers after the current item.
set -u
cd "$(dirname "$0")/.."
stage="$1"
tg="${2:-B3,B1_part2,B1}"
export NUMBA_NUM_THREADS=2
out=data/derived/ia_rest
mkdir -p "$out"
if [[ "$stage" == "xscan" ]]; then
  .venv/bin/python -I beale/m882_ia_rest.py xscan --part 0/2 >> "$out/$stage.0.out" 2>&1 &
  p0=$!
  .venv/bin/python -I beale/m882_ia_rest.py xscan --part 1/2 >> "$out/$stage.1.out" 2>&1 &
  p1=$!
else
  .venv/bin/python -I beale/m882_ia_rest.py "$stage" --targets "$tg" --part 0/2 >> "$out/$stage.0.out" 2>&1 &
  p0=$!
  .venv/bin/python -I beale/m882_ia_rest.py "$stage" --targets "$tg" --part 1/2 >> "$out/$stage.1.out" 2>&1 &
  p1=$!
fi
wait $p0; r0=$?
wait $p1; r1=$?
echo "$stage finished: worker exit codes $r0 $r1"
