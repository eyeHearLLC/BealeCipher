#!/bin/zsh
# M8.83 (H301) newspaper re-OCR pilot: fetch the 22 approved JP2 zips, one request at a time.
#
#   beale/m883_fetch.sh
#
# Approval: approved 2026-12-10. Covers exactly the 22 rows of
# data/raw/news_reocr.planned_manifest.tsv (3,323,603,134 bytes). Nothing else.
#
# Rules: one request at a time, >= 1 s between requests to archive.org, a generic User-Agent,
# TLS verification on (curl default; https only, redirects https only), resumable (curl -C -).
# Each download URL is first resolved with a HEAD request; the final host must be archive.org or a
# subdomain of it, else the script stops. Size must equal the manifest's exact size and md5 must
# equal the archive's md5, else the script stops. sha256 is recorded.
#
# Writes data/raw/news_reocr/<id>_<issue_id>/<zip>          (untracked)
#        data/raw/news_reocr.manifest.tsv                    (tracked: one row per verified file)
#        data/raw/news_reocr.fetch.log                       (tracked: progress; ends with
#                                                             FETCH COMPLETE or FETCH ABANDONED)
# NB zsh: never call a variable `path`.
set -u
cd "${0:A:h}/.."
MAN=data/raw/news_reocr.planned_manifest.tsv
OUTMAN=data/raw/news_reocr.manifest.tsv
LOG=data/raw/news_reocr.fetch.log
ROOT=data/raw/news_reocr
UA="generic-research-client/0.1"
APPROVAL="approved 2026-12-10 (M8.83 pilot, 22 rows)"
mkdir -p $ROOT
[[ -f $OUTMAN ]] || print "id\tissue_id\tpaper\tyear\tia_identifier\turl\tlocal_path\tsize_bytes\texpected_bytes\tmd5\tsha256\tfetched_at_utc\tapproval" > $OUTMAN
log() { print "$(date -u +%FT%TZ) $*" >> $LOG; }
stop() { log "STOPPED: $*"; exit 2; }
log "start: $(($(wc -l < $MAN) - 1)) manifest rows"
n=0; ok=0
while IFS=$'\t' read -r id issue paper year half ident url fname fmt size md5 rest; do
  [[ $id == id ]] && continue
  n=$((n+1))
  dir=$ROOT/${id}_${issue}
  out=$dir/${fname:t}
  if [[ -f $out.ok ]]; then ok=$((ok+1)); continue; fi
  mkdir -p $dir
  good=0
  for try in 1 2 3 4 5 6; do
    sleep 1.2
    final=$(curl -sS -I -L --proto '=https' --proto-redir '=https' --max-redirs 3 -A "$UA" \
              -o /dev/null -w '%{http_code} %{url_effective}' "$url")
    code=${final%% *}; furl=${final#* }
    host=${${furl#https://}%%/*}
    if [[ $code != 200 ]]; then
      log "$id try $try: HEAD returned $code ($furl)"; sleep 30; continue
    fi
    [[ $host == archive.org || $host == *.archive.org ]] || stop "$id redirect off host: $furl"
    sleep 1.2
    curl -sS --fail -C - --proto '=https' -A "$UA" -o "$out" "$furl"
    rc=$?
    have=$(stat -f%z "$out" 2>/dev/null || echo 0)
    if [[ $have -eq $size ]]; then
      gotmd5=$(md5 -q "$out")
      [[ $gotmd5 == $md5 ]] || stop "$id md5 mismatch ($gotmd5 vs $md5) at full size"
      good=1; break
    fi
    (( have > size )) && stop "$id size $have exceeds manifest $size"
    log "$id try $try: curl $rc, size $have of $size; resuming"
    sleep 30
  done
  (( good )) || stop "$id not complete after 6 tries"
  sha=$(shasum -a 256 "$out" | cut -d' ' -f1)
  now=$(date -u +%FT%TZ)
  print "$id\t$issue\t$paper\t$year\t$ident\t$url\t$out\t$have\t$size\t$md5\t$sha\t$now\t$APPROVAL" >> $OUTMAN
  touch "$out.ok"; ok=$((ok+1))
  log "$n ok $id $issue $have bytes md5 ok sha256 $sha"
done < $MAN
if (( ok == 22 )); then
  total=$(awk -F'\t' 'NR>1{s+=$8}END{printf "%d", s}' $OUTMAN)
  rows=$(($(wc -l < $OUTMAN) - 1))
  (( rows == 22 && total == 3323603134 )) || stop "verification count off: $rows rows, $total bytes"
  log "all 22 verified, $total bytes"
  print "FETCH COMPLETE" >> $LOG
else
  stop "only $ok of 22 verified"
fi
