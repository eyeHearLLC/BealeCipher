#!/bin/zsh
# M8.85 phase 2 (H303): fetch the 2,191 approved page-image zips, one request at a time.
#
#   beale/m885p2_fetch.sh            (resumable: rerun the same command after any stop or restart)
#
# Approval: approved 2026-12-13: the 2,191 issues' _jp2.zip,
# 349,637,016,647 bytes exact, rows of data/raw/news_reader_p2.planned_manifest.tsv. Nothing else.
#
# Waits (checking every 5 minutes) until M8.86 has written data/derived/ia_t2/FETCH_COMPLETE or
# FETCH_SKIPPED, so that archive.org never sees the two workstreams at once.
# Rules: one request at a time, >= 1.2 s between requests, a generic User-Agent, https only with TLS
# verification (curl default), resumable (curl -C -). Each URL is resolved with a HEAD request; the
# final host must be archive.org or a subdomain, else stop. Exact size and the archive's md5 must
# match, else stop (a file that fails md5 at full size is moved aside once and fetched again).
# Stops if free space would fall under 60 GB. touch data/derived/news_reader_p2/STOP to stop after
# the current file.
#
# Writes data/raw/news_reader_p2/<issue>/<zip>        (untracked; .ok marker when verified)
#        data/raw/news_reader_p2.manifest.tsv          (tracked: one row per verified file)
#        data/raw/news_reader_p2.fetch.log             (tracked; ends FETCH COMPLETE or STOPPED: ...)
# NB zsh: never call a variable `path`.
set -u
cd "${0:A:h}/.."
MAN=data/raw/news_reader_p2.planned_manifest.tsv
OUTMAN=data/raw/news_reader_p2.manifest.tsv
LOG=data/raw/news_reader_p2.fetch.log
ROOT=data/raw/news_reader_p2
FLAGS=data/derived/ia_t2
STOPF=data/derived/news_reader_p2/STOP
UA="generic-research-client/0.1"
APPROVAL="approved 2026-12-13 (M8.85 phase 2, 2,191 rows, 349,637,016,647 bytes)"
MINFREE=60000000000
N=2191; TOTAL=349637016647
mkdir -p $ROOT
log() { print "$(date -u +%FT%TZ) $*" >> $LOG; }
stop() { log "STOPPED: $*"; exit 2; }
free_bytes() { print $(( $(df -k . | awk 'NR==2{print $4}') * 1024 )); }

if [[ ! -f $FLAGS/FETCH_COMPLETE && ! -f $FLAGS/FETCH_SKIPPED ]]; then
  log "waiting for $FLAGS/FETCH_COMPLETE or FETCH_SKIPPED (M8.86 fetches first)"
  until [[ -f $FLAGS/FETCH_COMPLETE || -f $FLAGS/FETCH_SKIPPED ]]; do
    [[ -f $STOPF ]] && stop "STOP file while waiting"
    sleep 300
  done
fi
log "start: flag $(ls $FLAGS/FETCH_COMPLETE $FLAGS/FETCH_SKIPPED 2>/dev/null | head -1); $(($(wc -l < $MAN) - 1)) manifest rows"
[[ -f $OUTMAN ]] || print "order\tissue_id\ttier\tia_identifier\turl\tlocal_path\tsize_bytes\texpected_bytes\tmd5\tsha256\tfetched_at_utc\tapproval" > $OUTMAN
ok=0
while IFS=$'\t' read -r order issue tier title year ident url fname size md5 rest; do
  [[ $order == order ]] && continue
  dir=$ROOT/$issue
  out=$dir/${fname:t}
  if [[ -f $out.ok ]]; then ok=$((ok+1)); continue; fi
  [[ -f $STOPF ]] && stop "STOP file ($ok verified)"
  have=$(stat -f%z "$out" 2>/dev/null || echo 0)
  (( $(free_bytes) - (size - have) < MINFREE )) && stop "free space would fall under 60 GB before $issue ($(free_bytes) bytes free)"
  mkdir -p $dir
  good=0; refetched=0
  for try in 1 2 3 4 5 6 7 8; do
    sleep 1.2
    final=$(curl -sS -I -L --proto '=https' --proto-redir '=https' --max-redirs 3 -A "$UA" \
              -o /dev/null -w '%{http_code} %{url_effective}' "$url")
    code=${final%% *}; furl=${final#* }
    host=${${furl#https://}%%/*}
    if [[ $code != 200 ]]; then
      log "$issue try $try: HEAD returned $code ($furl)"; sleep 60; continue
    fi
    [[ $host == archive.org || $host == *.archive.org ]] || stop "$issue redirect off host: $furl"
    sleep 1.2
    curl -sS --fail -C - --proto '=https' -A "$UA" -o "$out" "$furl"
    rc=$?
    have=$(stat -f%z "$out" 2>/dev/null || echo 0)
    if [[ $have -eq $size ]]; then
      gotmd5=$(md5 -q "$out")
      if [[ $gotmd5 == $md5 ]]; then good=1; break; fi
      (( refetched )) && stop "$issue md5 mismatch twice ($gotmd5 vs $md5)"
      log "$issue md5 mismatch at full size ($gotmd5 vs $md5); moved aside, fetching again"
      mv "$out" "$out.badmd5"; refetched=1; continue
    fi
    (( have > size )) && { log "$issue size $have exceeds manifest $size; moved aside"; mv "$out" "$out.oversize"; continue; }
    log "$issue try $try: curl $rc, size $have of $size; resuming"
    sleep 30
  done
  (( good )) || stop "$issue not complete after 8 tries"
  rm -f "$out.badmd5" "$out.oversize"
  sha=$(shasum -a 256 "$out" | cut -d' ' -f1)
  print "$order\t$issue\t$tier\t$ident\t$url\t$out\t$have\t$size\t$md5\t$sha\t$(date -u +%FT%TZ)\t$APPROVAL" >> $OUTMAN
  touch "$out.ok"; ok=$((ok+1))
  log "$order ok $issue $have bytes md5 ok"
done < $MAN
rows=$(($(wc -l < $OUTMAN) - 1))
total=$(awk -F'\t' 'NR>1{s+=$7}END{printf "%d", s}' $OUTMAN)
(( ok == N && rows == N && total == TOTAL )) || stop "verification count off: $ok ok, $rows rows, $total bytes"
log "all $N verified, $total bytes"
print "FETCH COMPLETE" >> $LOG
