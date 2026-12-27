#!/bin/zsh
# M8.86 real pass and checks after the freeze: two worker processes of one stage.
#   beale/m886_run.sh xscan|mscan|posthoc [targets]
# Resumable; `touch data/derived/ia_t2/STOP` stops the workers after the current item.
set -u
cd "$(dirname "$0")/.."
stage="$1"
tg="${2:-B3,B1_part2,B1}"
export NUMBA_NUM_THREADS=2
out=${M886_TEST_DER:-data/derived/ia_t2}
mkdir -p "$out"
if [[ "$stage" == "xscan" ]]; then
  .venv/bin/python -I beale/m886_ia_t2.py xscan --part 0/2 >> "$out/$stage.0.out" 2>&1 &
  p0=$!
  .venv/bin/python -I beale/m886_ia_t2.py xscan --part 1/2 >> "$out/$stage.1.out" 2>&1 &
  p1=$!
else
  .venv/bin/python -I beale/m886_ia_t2.py "$stage" --targets "$tg" --part 0/2 >> "$out/$stage.0.out" 2>&1 &
  p0=$!
  .venv/bin/python -I beale/m886_ia_t2.py "$stage" --targets "$tg" --part 1/2 >> "$out/$stage.1.out" 2>&1 &
  p1=$!
fi
wait $p0; r0=$?
wait $p1; r1=$?
echo "$stage finished: worker exit codes $r0 $r1"
