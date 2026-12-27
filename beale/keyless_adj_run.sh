#!/bin/zsh
# M8.24: wait until M8.22 has finished (data/derived/b1p2_slip/run_result.json exists; checked every 5 min),
# then run the power phase of beale/keyless_adj.py on 2 workers x NUMBA_NUM_THREADS=2 and write the summary.
# Resumable (finished jobs are skipped). Stop: touch data/derived/keyless_adj/STOP (checked while waiting and
# between jobs). Never scores B3 or B1 part 2.
cd "$(dirname "$0")/.." || exit 1
OUT=data/derived/keyless_adj
LOGS=$OUT/logs
mkdir -p $LOGS
[ -e $OUT/encoder_frozen.json ] || { echo "encoder_frozen.json missing" >> $LOGS/wait.log; exit 2; }
i=0
while [ ! -e data/derived/b1p2_slip/run_result.json ]; do
  [ -e $OUT/STOP ] && { echo "$(date '+%F %T') STOP while waiting" >> $LOGS/wait.log; exit 3; }
  (( i % 12 == 0 )) && echo "$(date '+%F %T') waiting for M8.22 (run_result.json)" >> $LOGS/wait.log
  i=$((i + 1))
  sleep 300
done
echo "$(date '+%F %T') M8.22 finished; starting the power phase" >> $LOGS/wait.log
for w in 0 1; do
  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_adj run power --worker $w --nworkers 2 >> $LOGS/power.w$w.log 2>&1 &
done
wait
.venv/bin/python -m beale.keyless_adj report power > $OUT/power_report.txt 2>&1
echo "$(date '+%F %T') power phase finished ($(cat $OUT/runs/power.w*.jsonl | wc -l | tr -d ' ') of 76 jobs)" >> $LOGS/wait.log
