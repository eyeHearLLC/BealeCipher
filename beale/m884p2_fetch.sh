#!/bin/zsh
# M8.84 phase 2, part B (H302): fetch the 55 approved A1 second scans, one request at a time.
#
#   beale/m884p2_fetch.sh            (resumable: rerun the same command after any stop or restart)
#
# Approval: approved 2026-12-13: tier A1 rows of
# data/raw/clean_bulk.planned_manifest.tsv, 55 files, 36,311,329 bytes exact. Nothing else (tier A2 is not approved).
#
# Waits (checking every 5 minutes) until the last line of data/raw/news_reader_p2.fetch.log is "FETCH COMPLETE"
# (a STOPPED line means keep waiting: M8.85 resumes), so archive.org never sees two workstreams at once.
# Rules: one request at a time, >= 1.2 s between requests, User-Agent generic-research-client/0.1, https only with
# TLS verification (curl default), resumable (curl -C -). Each URL is resolved with a HEAD request; the final host
# must be archive.org or a subdomain, else stop. Exact size and the archive's md5 must match, else stop (a file that
# fails md5 at full size is moved aside once and fetched again). touch data/derived/clean_bulk/STOP to stop after
# the current file.
#
# Writes data/raw/clean_bulk/<identifier>/<file>   (untracked; .ok marker when verified)
#        data/raw/clean_bulk.manifest.tsv           (tracked: one row per verified file)
#        data/raw/clean_bulk.fetch.log              (tracked; ends FETCH COMPLETE or STOPPED: ...)
# NB zsh: never call a variable `path`.
set -u
cd "${0:A:h}/.."
MAN=data/raw/clean_bulk.planned_manifest.tsv
OUTMAN=data/raw/clean_bulk.manifest.tsv
LOG=data/raw/clean_bulk.fetch.log
ROOTD=data/raw/clean_bulk
OTHER=data/raw/news_reader_p2.fetch.log
STOPF=data/derived/clean_bulk/STOP
UA="generic-research-client/0.1"
APPROVAL="approved 2026-12-13 (M8.84 phase 2, tier A1, 55 files, 36,311,329 bytes)"
N=55; TOTAL=36311329
# Files the archive re-derived after the approval, taken at their new size (deviation, see
# results/clean_bulk.md): data/raw/clean_bulk.size_overrides.tsv (id, old bytes, old md5, new bytes, new md5, ...).
OVR=data/raw/clean_bulk.size_overrides.tsv
if [[ -f $OVR ]]; then TOTAL=$(( TOTAL + $(awk -F'\t' 'NR>1{s+=$4-$2}END{printf "%d", s}' $OVR) )); fi
mkdir -p $ROOTD data/derived/clean_bulk
log() { print "$(date -u +%FT%TZ) $*" >> $LOG; }
stop() { log "STOPPED: $*"; exit 2; }
other_done() { [[ -f $OTHER ]] && [[ "$(tail -n 1 $OTHER)" == "FETCH COMPLETE" ]]; }

if ! other_done; then
  log "waiting for the last line of $OTHER to be FETCH COMPLETE (M8.85 phase 2 fetches first)"
  until other_done; do
    [[ -f $STOPF ]] && stop "STOP file while waiting"
    sleep 300
  done
fi
log "start: $OTHER ends FETCH COMPLETE; $(awk -F'\t' '$2=="A1" && $16!=""' $MAN | wc -l | tr -d ' ') A1 files in the manifest"
[[ -f $OUTMAN ]] || print "id\tbook_key\tia_identifier\turl\tlocal_path\tsize_bytes\texpected_bytes\tmd5\tsha256\tfetched_at_utc\tapproval" > $OUTMAN
ok=0
awk -F'\t' 'BEGIN{OFS="\t"} $2=="A1" && $16!=""{print $1,$4,$14,$16,$17,$19,$20}' $MAN > data/derived/clean_bulk/a1_rows.tsv
while IFS=$'\t' read -r cid bkey ident url fname size md5; do
  out=$ROOTD/$fname
  if [[ -f $OVR ]]; then
    ov=$(awk -F'\t' -v c="$cid" -v s="$size" -v m="$md5" 'NR>1 && $1==c && $2==s && $3==m{print $4"\t"$5}' $OVR)
    [[ -n $ov ]] && { size=${ov%%$'\t'*}; md5=${ov#*$'\t'}; }
  fi
  if [[ -f $out.ok ]]; then ok=$((ok+1)); continue; fi
  [[ -f $STOPF ]] && stop "STOP file ($ok verified)"
  mkdir -p ${out:h}
  good=0; refetched=0
  for try in 1 2 3 4 5 6 7 8; do
    sleep 1.2
    final=$(curl -sS -I -L --proto '=https' --proto-redir '=https' --max-redirs 3 -A "$UA" \
              -o /dev/null -w '%{http_code} %{url_effective}' "$url")
    code=${final%% *}; furl=${final#* }
    host=${${furl#https://}%%/*}
    if [[ $code != 200 ]]; then
      log "$cid try $try: HEAD returned $code ($furl)"; sleep 60; continue
    fi
    [[ $host == archive.org || $host == *.archive.org ]] || stop "$cid redirect off host: $furl"
    sleep 1.2
    curl -sS --fail -C - --proto '=https' -A "$UA" -o "$out" "$furl"
    rc=$?
    have=$(stat -f%z "$out" 2>/dev/null || echo 0)
    if [[ $have -eq $size ]]; then
      gotmd5=$(md5 -q "$out")
      if [[ $gotmd5 == $md5 ]]; then good=1; break; fi
      (( refetched )) && stop "$cid md5 mismatch twice ($gotmd5 vs $md5)"
      log "$cid md5 mismatch at full size ($gotmd5 vs $md5); moved aside, fetching again"
      mv "$out" "$out.badmd5"; refetched=1; continue
    fi
    (( have > size )) && { log "$cid size $have exceeds manifest $size; moved aside"; mv "$out" "$out.oversize"; continue; }
    log "$cid try $try: curl $rc, size $have of $size; resuming"
    sleep 30
  done
  (( good )) || stop "$cid not complete after 8 tries"
  rm -f "$out.badmd5" "$out.oversize"
  sha=$(shasum -a 256 "$out" | cut -d' ' -f1)
  print "$cid\t$bkey\t$ident\t$url\t$out\t$have\t$size\t$md5\t$sha\t$(date -u +%FT%TZ)\t$APPROVAL" >> $OUTMAN
  touch "$out.ok"; ok=$((ok+1))
  log "$cid ok $ident $have bytes md5 ok"
done < data/derived/clean_bulk/a1_rows.tsv
rows=$(($(wc -l < $OUTMAN) - 1))
total=$(awk -F'\t' 'NR>1{s+=$6}END{printf "%d", s}' $OUTMAN)
(( ok == N && rows == N && total == TOTAL )) || stop "verification count off: $ok ok, $rows rows, $total bytes"
log "all $N verified, $total bytes"
print "FETCH COMPLETE" >> $LOG
