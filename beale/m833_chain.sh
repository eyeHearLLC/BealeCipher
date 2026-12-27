#!/bin/zsh
# M8.33: run several steps of beale/m833_bulk_books.py one after another, each with two workers
# (beale/m833_run.sh) unless the step is listed as single. Stops at the first failing single step
# or when data/derived/bulk_books/STOP exists. Every step is resumable, so rerunning is safe.
# Usage: beale/m833_chain.sh step1 step2 ...     a step may carry arguments in quotes: "scan --tier t1"
cd "${0:A:h}/.."
export NUMBA_NUM_THREADS=2
out=data/derived/bulk_books
single=(cuts inventory-summary match-cands measure-extra rates thresholds freeze scan-summary triage coverage tables results-json report)
for step in "$@"; do
  [[ -e $out/STOP ]] && { print "$(date +%FT%T) chain: STOP before $step" >> $out/run.log; exit 3 }
  name=${step%% *}
  print "$(date +%FT%T) chain: begin $step" >> $out/run.log
  if (( ${single[(Ie)$name]} )); then
    .venv/bin/python -I beale/m833_bulk_books.py ${=step} >> $out/chain_$name.out 2>&1 || {
      print "$(date +%FT%T) chain: $step FAILED" >> $out/run.log; exit 1 }
  else
    beale/m833_run.sh ${=step}
  fi
  print "$(date +%FT%T) chain: end $step" >> $out/run.log
done
