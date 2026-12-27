#!/bin/zsh
# M8.9: everything after the gazetteer/crib freeze, unattended and resumable.
#   1. n-gram: power and null phases -> freeze thresholds (rule fixed in beale/keyless_b3.py) -> write them into
#      results/keyless_b3.md -> target phase (B3, B1 part 2) -> results/keyless_b3.json
#   2. H171 neural: train -> check -> n_b2 n_ident n_curve n_power n_null -> freeze -> write into the .md ->
#      n_target
# Stop after the current jobs: touch data/derived/keyless_b3/STOP
cd "$(dirname "$0")/.." || exit 1
D=data/derived/keyless_b3
LOGS=$D/logs
export NUMBA_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 OMP_NUM_THREADS=2
./beale/keyless_b3_run.sh power null || exit 3
[ -e $D/thresholds.json ] || .venv/bin/python -m beale.keyless_b3 freeze > $LOGS/freeze.log 2>&1 || exit 4
.venv/bin/python -m beale.keyless_report prereg ngram >> $LOGS/freeze.log 2>&1
./beale/keyless_b3_run.sh target || exit 3
.venv/bin/python -m beale.keyless_report > /dev/null 2>&1
# ---- H171
[ -e $D/neural/nplm_meta.json ] || .venv/bin/python -m beale.keyless_neural train > $LOGS/neural_train.log 2>&1 || exit 5
.venv/bin/python -m beale.keyless_neural check >> $LOGS/neural_train.log 2>&1
for ph in n_b2 n_ident n_curve n_power n_null; do
  for w in 0 1; do
    .venv/bin/python -m beale.keyless_neural run $ph --worker $w --nworkers 2 >> $LOGS/$ph.w$w.log 2>&1 &
  done
  wait
  [ -e $D/STOP ] && exit 3
done
[ -e $D/neural/thresholds.json ] || .venv/bin/python -m beale.keyless_neural freeze >> $LOGS/freeze.log 2>&1 || exit 4
.venv/bin/python -m beale.keyless_report prereg neural >> $LOGS/freeze.log 2>&1
.venv/bin/python -m beale.keyless_neural run n_target >> $LOGS/n_target.w0.log 2>&1
.venv/bin/python -m beale.keyless_report > /dev/null 2>&1
echo "finished $(date)" >> $LOGS/finish.log
