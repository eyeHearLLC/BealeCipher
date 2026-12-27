#!/bin/zsh
# M8.82: wait until M8.83's archive.org fetch has finished, then run the approved T1 fetch.
# Polls data/raw/news_reocr.fetch.log every 120 s for a line `FETCH COMPLETE` or `FETCH ABANDONED`;
# sends no request to archive.org before that. Resumable: rerun after a restart.
set -u
cd "$(dirname "$0")/.."
flag=data/raw/news_reocr.fetch.log
until [[ -f $flag ]] && grep -qE 'FETCH COMPLETE|FETCH ABANDONED' $flag; do
  sleep 120
done
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) M8.83 fetch finished: $(grep -E 'FETCH COMPLETE|FETCH ABANDONED' $flag | tail -1)"
.venv/bin/python -I beale/m882_fetch.py
echo "m882 fetch exit $?"
