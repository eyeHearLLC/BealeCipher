#!/bin/zsh
# M8.84 phase 2, part B (H302): wait for M8.85's fetch, fetch the 55 A1 files, measure, null, controls, freeze and
# commit, then the real pass and the report. One heavy process throughout (other workstreams share the machine).
#
#   ./beale/m884p2_chain.sh          (resumable: rerun the same command after any stop or restart; done steps are skipped)
#
# Stop: touch data/derived/clean_bulk/STOP (a step stops after its current unit; the fetch after its current file).
set -u
cd "${0:A:h}/.."
export NUMBA_NUM_THREADS=2
PY=".venv/bin/python -I beale/m884p2_a1.py"
D=data/derived/clean_bulk
FB=$D/b/frozen_b.json
mkdir -p $D/b
say() { print "$(date '+%Y-%m-%dT%H:%M:%S') B chain: $*" >> $D/run.log; }
commit() {   # commit only this workstream's paths; retry while the index is locked
  local msg=$1; shift
  for k in 1 2 3 4 5 6 7 8 9 10; do
    git add -f -- "$@" 2>/dev/null && git commit -q -m "$msg" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -- "$@" && return 0
    git diff --cached --quiet -- "$@" && git diff --quiet -- "$@" && return 0   # nothing to commit
    sleep 20
  done
  say "commit failed: $msg"; return 1
}
[[ -f $D/STOP ]] && { say "STOP file present; remove it to run"; exit 3; }

say "begin (waits for data/raw/news_reader_p2.fetch.log to end FETCH COMPLETE)"
./beale/m884p2_fetch.sh
[[ "$(tail -n 1 data/raw/clean_bulk.fetch.log)" == "FETCH COMPLETE" ]] || { say "fetch did not complete; rerun to resume"; exit 2; }
commit "M8.84: the 55 A1 second scans fetched and verified (36,311,329 bytes, md5 checked)" \
  data/raw/clean_bulk.manifest.tsv data/raw/clean_bulk.fetch.log

${=PY} plan || exit 4
[[ -f $D/b/measure.json ]] || { say "measure"; ${=PY} measure > $D/b/measure.out 2>&1 || { say "measure failed"; exit 4; }; }
commit "M8.84: OCR of the A1 second scans measured against their bulk twins" $D/b/measure.json
say "null"; ${=PY} null > $D/b/null.out 2>&1 || { say "null stopped or failed"; exit 4; }
say "controls"; ${=PY} controls > $D/b/controls.out 2>&1 || { say "controls stopped or failed"; exit 4; }
if [[ ! -f $FB ]]; then
  say "freeze"; ${=PY} freeze > $D/b/freeze.out 2>&1 || { say "freeze failed"; exit 4; }
fi
${=PY} report > $D/b/report_pre.out 2>&1
commit "M8.84: threshold and control power frozen before the real A1 pass" $FB results/clean_bulk.md results/clean_bulk.json \
  || { say "freeze commit failed: the real pass will not start"; exit 5; }
say "scan (real ciphers)"; ${=PY} scan > $D/b/scan.out 2>&1 || { say "scan stopped or failed"; exit 4; }
${=PY} report > $D/b/report.out 2>&1
commit "M8.84: real A1 pass done (part B)" $D/b/scan.jsonl results/clean_bulk.md results/clean_bulk.json
if grep -q "\"real_crossings\": \[\]" results/clean_bulk.json; then
  say "part B done: no crossing"
else
  say "part B done: CROSSING(S) at a frozen threshold: run acceptance rule A2 (Amendment 3) and A4, report to the coordinator and stop"
fi
