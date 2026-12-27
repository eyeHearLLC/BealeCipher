#!/bin/zsh
# M8.33: wait for the running 1823-1885 chain to end, then rebuild the summary, triage, report and
# results JSON once more and commit this workstream's own files. Safe to rerun; it does nothing
# while a STOP file exists or after a failed step (it only logs), and it never touches other files.
cd "${0:A:h}/.."
export NUMBA_NUM_THREADS=2
out=data/derived/bulk_books
log=$out/run.log
start='chain: begin scan --tier t2 --coll loc'
until sed -n "/$start/,\$p" $log | grep -q 'chain: end results-json\|FAILED\|chain: STOP before'; do sleep 60; done
if sed -n "/$start/,\$p" $log | grep -q 'FAILED\|chain: STOP before'; then
  print "$(date +%FT%T) finish: the chain stopped or failed; nothing committed. Rerun the chain, then beale/m833_finish.sh" >> $log
  exit 1
fi
for step in scan-summary triage report results-json; do
  .venv/bin/python -I beale/m833_bulk_books.py $step >> $out/finish.out 2>&1 || {
    print "$(date +%FT%T) finish: $step FAILED" >> $log; exit 1 }
done
.venv/bin/python -I beale/us_english.py results/bulk_books.md results/bulk_books.json >> $out/finish.out 2>&1
n=$(.venv/bin/python -I -c "
import json
d = json.load(open('$out/scan_summary.json'))
print(sum(len(t['candidates']) for t in d['tiers'].values()) + sum(len(v['candidates']) for v in d['rz'].values() if v))")
if [[ $n == 0 ]]; then
  subject="M8.33: both tiers of the bulk OCR books scanned (H248, H249): no candidate at the frozen thresholds"
else
  subject="M8.33: bulk OCR books scanned (H248, H249): $n candidate value(s) recorded with held-out halves checks, none a find"
fi
files=(beale/m833_bulk_books.py beale/m833_run.sh beale/m833_chain.sh beale/m833_finish.sh results/bulk_books.md results/bulk_books.json)
for i in 1 2 3 4 5 6; do
  git add $files && git add -f $out/report_template.md && \
    git commit -q -m "$subject" -m "Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>" -- $files $out/report_template.md && break
  sleep 5
done
print "$(date +%FT%T) finish: report rebuilt ($n candidate values); last commit of the report: $(git log -1 --format=%h -- results/bulk_books.md)" >> $log
