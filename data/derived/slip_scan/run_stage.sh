#!/bin/zsh
# usage: run_stage.sh <stage>   (two workers, NUMBA_NUM_THREADS=2 each)
cd .
export NUMBA_NUM_THREADS=2
stage=$1
.venv/bin/python -I beale/m874_slip_scan.py $stage --worker 0 --of 2 >> data/derived/slip_scan/${stage}_w0.out 2>&1 &
.venv/bin/python -I beale/m874_slip_scan.py $stage --worker 1 --of 2 >> data/derived/slip_scan/${stage}_w1.out 2>&1 &
wait
echo "$(date -Iseconds) $stage done" >> data/derived/slip_scan/run.log
