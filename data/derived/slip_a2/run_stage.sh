#!/bin/zsh
# usage: run_stage.sh <stage> [slips]   (two workers, NUMBA_NUM_THREADS=2 each; resumable)
cd .
export NUMBA_NUM_THREADS=2
stage=$1
slips=${2:-0.03}
echo "$(date -Iseconds) $stage $slips start" >> data/derived/slip_a2/run.log
.venv/bin/python -I beale/m875_slip_a2.py $stage --slips $slips --worker 0 --of 2 >> data/derived/slip_a2/${stage}_w0.out 2>&1 &
.venv/bin/python -I beale/m875_slip_a2.py $stage --slips $slips --worker 1 --of 2 >> data/derived/slip_a2/${stage}_w1.out 2>&1 &
wait
echo "$(date -Iseconds) $stage $slips done" >> data/derived/slip_a2/run.log
