#!/bin/zsh
# M8.82 phase 2, everything before the freeze, in order, at most two heavy processes at a time.
# Every stage is resumable or skips when its output exists; rerun after a restart.
# Scores no real cipher. Logs to data/derived/ia_rest/run.log (stages) and *.out (stdout).
set -u
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
out=data/derived/ia_rest
mkdir -p "$out"
py=(.venv/bin/python -I beale/m882_ia_rest.py)
[[ -f $out/step0.json ]] || $py step0 >> $out/step0.out 2>&1 || { echo "step0 failed"; exit 1; }
[[ -f $out/refs.json ]] || $py refs >> $out/refs.out 2>&1 || { echo "refs failed"; exit 1; }
(
  [[ -f $out/xnull.json ]] || $py xnull >> $out/xnull.out 2>&1
  $py snull --targets B1_part2,B1 >> $out/snull.0.out 2>&1
) &
pa=$!
(
  $py ocr --part 0/1 >> $out/ocr.out 2>&1
  $py mnull --targets B3 >> $out/mnull.out 2>&1
  $py mnull --targets B1_part2,B1 >> $out/mnull.out 2>&1
  $py snull --targets B3 >> $out/snull.1.out 2>&1
) &
pb=$!
wait $pa; ra=$?
wait $pb; rb=$?
echo "nulls and ocr finished: $ra $rb"
$py rates >> $out/rates.out 2>&1 || { echo "rates failed"; exit 1; }
$py controls --part 0/2 >> $out/controls.0.out 2>&1 &
p0=$!
$py controls --part 1/2 >> $out/controls.1.out 2>&1 &
p1=$!
wait $p0; r0=$?
wait $p1; r1=$?
echo "prefreeze finished: controls exit $r0 $r1"
