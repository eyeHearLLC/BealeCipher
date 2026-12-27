#!/bin/zsh
# M8.17 GPU phase, one worker of two (run outside the Claude Code command sandbox: Metal is invisible inside it).
#   beale/cp2_gpu_phase.sh 0     and     beale/cp2_gpu_phase.sh 1
# Stages, each resumable (rerun the same command to continue):
#   1. word-level rows  H104 H109 H232b H103 H107 H105 H102    (tag words)
#   2. worker 0 only: H099 / H100 rescans of the verified mirror copies (original word, letter and numeral passes),
#      once the mirror fetch has finished (no cp2_fetch process holds data/raw/gutenberg_mirror/.lock)
#   3. H108 B3 segments                                        (tag h108)
#   4. H106 letter-count variants                              (tag h106)
# Stop everything: touch data/derived/corpus_passes2/STOP  (each stage ends after its current batch)
set -u
cd "${0:A:h}/.."
k=${1:-0}
PY=.venv/bin/python
OUTD=data/derived/corpus_passes2
log() { print "$(date +%FT%T) gpu_phase w$k: $*" >> $OUTD/gpu_phase.log }
stopped() { [[ -e $OUTD/STOP ]] }
export NUMBA_NUM_THREADS=1
log "start (pid $$)"
nice -n 10 $PY -I beale/corpus_passes2.py run --rows H104,H109,H232b,H103,H107,H105,H102 --tag words \
    --backend gpu --worker $k --nworkers 2 >> $OUTD/gpu_words_w$k.out 2>&1
log "words stage ended ($?)"
stopped && { log "STOP file: exiting"; exit 3 }
if [[ $k == 0 ]]; then
  while ! $PY -I -c "import fcntl,sys; f=open('data/raw/gutenberg_mirror/.lock','w'); fcntl.flock(f, fcntl.LOCK_EX|fcntl.LOCK_NB)" 2>/dev/null; do
    stopped && { log "STOP file: exiting"; exit 3 }
    sleep 60
  done
  nice -n 10 $PY -I beale/corpus_passes2.py rescan --backend gpu >> $OUTD/gpu_rescan.out 2>&1
  log "rescan stage ended ($?)"
  stopped && { log "STOP file: exiting"; exit 3 }
fi
nice -n 10 $PY -I beale/corpus_passes2.py run --rows H108 --tag h108 --backend gpu --worker $k --nworkers 2 \
    >> $OUTD/gpu_h108_w$k.out 2>&1
log "h108 stage ended ($?)"
stopped && { log "STOP file: exiting"; exit 3 }
nice -n 10 $PY -I beale/corpus_passes2.py run --rows H106 --tag h106 --backend gpu --worker $k --nworkers 2 \
    >> $OUTD/gpu_h106_w$k.out 2>&1
log "h106 stage ended ($?); worker done"
