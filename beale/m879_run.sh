#!/bin/zsh
# M8.79 phase 2 launcher: runs one queue of m879_run tasks in sequence (each task is resumable).
# Usage: beale/m879_run.sh <queue>     queues: q1 (fabrication tables, isomorphs), q2 (gap decoding),
#        q3 (key-free solver power), post (real-cipher scoring, only after the freeze commit)
# Stop: touch data/derived/real_names/STOP (checked between tasks). Logs: data/derived/real_names/run.log
cd "$(dirname "$0")/.." || exit 1
export NUMBA_NUM_THREADS=2
D=data/derived/real_names
mkdir -p $D/logs
q=$1
run() {
  [ -e $D/STOP ] && { echo "$(date '+%F %T') STOP before: $*" >> $D/run.log; exit 3; }
  .venv/bin/python -m beale.m879_run "$@" >> $D/logs/$q.log 2>&1 || echo "$(date '+%F %T') FAILED: $*" >> $D/run.log
}
case $q in
  q1)
    for a in A1 A2 A2b; do run fab_tables $a; done
    for a in A0 A1 A2 A2b; do run iso_sims $a; done
    for a in A0 A1 A2 A2b; do run iso_power $a; done
    ;;
  q2)
    for a in A1 A2; do run gap $a 24; done
    ;;
  q3)
    for a in A1 A2; do run kl_tune $a; done
    for a in A1 A2; do run kl_power $a 0 2; done
    ;;
  q3b)
    for a in A1 A2; do run kl_power $a 1 2; done
    ;;
  q4)
    run kl153_null 0 1
    for a in A1 A2; do run kl153_tune $a; run kl153_power $a 0 1; done
    run kl153_report
    ;;
  post)
    run iso_score
    for a in A1 A2 A2b; do run fab_analyze $a; done
    for a in A1 A2; do run gap_apply $a; done
    run kl153_target
    ;;
esac
echo "$(date '+%F %T') queue $q finished" >> $D/run.log
