#!/bin/zsh
# M8.85 phase 2 (H303): read every fetched issue with Apple Vision (layout av_cols, chosen on the pilot).
# Run OUTSIDE the command sandbox (Vision). Resumable: rerun the same command after any stop or restart.
#
#   beale/m885p2_read.sh
#
# READ_WORKERS workers (default 1; issues split by manifest order). Since macOS 27.3 two Vision processes at once
# fail (e5rtError), so on 2026-12-22 all 2,213 issues were read again on one macOS (
# deviation 4 in results/news_reader_p2.md): the macOS 27.2 readings are kept under *_macos27.2. The 22 pilot issues
# are read here too, from M8.83's images (data/derived/news_reocr/img), page mode, before the bulk issues. Per issue: extract its pages (python -I,
# plain .jp2 names only) -> Vision page mode on each page -> gzip the page JSON -> the issue's text
# (M8.53's column reader on Vision's boxes) -> delete the extracted images -> read_done/<issue>.
# Zips are kept. Waits for the fetch while it runs; ends when the fetch log says FETCH COMPLETE and
# every issue is read. Stops if free space falls under 60 GB, or if data/derived/news_reader_p2/STOP exists.
# Progress: data/derived/news_reader_p2/read.log.
set -u
cd "${0:A:h}/.."
D=data/derived/news_reader_p2
B=$D/bin/m885p2_vision
PY=".venv/bin/python -I beale/m885p2_news.py"
FLOG=data/raw/news_reader_p2.fetch.log
FMAN=data/raw/news_reader_p2.manifest.tsv
RLOG=$D/read.log
MINFREE=60000000000
mkdir -p $D/bin $D/vision $D/read_done $D/img
[[ -x $B && $B -nt beale/m885p2_vision.swift ]] || swiftc -O beale/m885p2_vision.swift -o $B
log() { print "$(date -u +%FT%TZ) $*" >> $RLOG; }
free_bytes() { print $(( $(df -k . | awk 'NR==2{print $4}') * 1024 )); }

read_issue() {
  local tid=$1
  $=PY extract $tid >> $D/read.out 2>&1 || { log "extract FAILED $tid"; return 1; }
  mkdir -p $D/vision/$tid
  for img in $D/img/$tid/*.jp2(N); do
    local f=${img:t:r}
    local out=$D/vision/$tid/$f.json
    [[ -f $out.gz ]] && continue
    rm -f $out $out.tmp
    $B page $out $img 2>> $D/read.out || { log "vision FAILED $tid $f"; return 1; }
    gzip -f $out
  done
  $=PY issue_text $tid >> $D/read.out 2>&1 || { log "text FAILED $tid"; return 1; }
  rm -rf $D/img/$tid
  touch $D/read_done/$tid
  log "read $tid"
}

read_pilot() {
  local tid=$1
  mkdir -p $D/vision/$tid
  for img in data/derived/news_reocr/img/$tid/*.jp2(N); do
    local f=${img:t:r}
    local out=$D/vision/$tid/$f.json
    [[ -f $out.gz ]] && continue
    rm -f $out $out.tmp
    $B page $out $img 2>> $D/read.out || { log "vision FAILED pilot $tid $f"; return 1; }
    gzip -f $out
  done
  $=PY issue_text $tid >> $D/read.out 2>&1 || { log "text FAILED pilot $tid"; return 1; }
  print "pilot, re-read $(sw_vers -productVersion)" > $D/read_done/$tid
  log "read pilot $tid"
}

worker() {
  local w=$1
  while true; do
    [[ -f $D/STOP ]] && { log "worker $w: STOP"; return; }
    local did=0
    if [[ -f $FMAN ]]; then
      for row in ${(f)"$(awk -F'\t' 'NR>1{print $1"\t"$2"\t"$6}' $FMAN)"}; do
        local order=${row%%$'\t'*}; local rest=${row#*$'\t'}; local tid=${rest%%$'\t'*}; local zp=${rest#*$'\t'}
        (( order % NW == w )) || continue
        [[ -f $D/read_done/$tid || ! -f $zp.ok ]] && continue
        [[ -f $D/STOP ]] && { log "worker $w: STOP"; return; }
        (( $(free_bytes) < MINFREE )) && { log "worker $w: STOPPED, free space under 60 GB"; touch $D/STOP; return; }
        read_issue $tid && did=1
      done
    fi
    if grep -q "FETCH COMPLETE" $FLOG 2>/dev/null; then
      local need=$(awk 'NR>1' $FMAN | wc -l); local have=$(ls $D/read_done | wc -l)
      (( did == 0 )) && { log "worker $w: fetch complete, nothing left for this worker ($have read)"; return; }
    fi
    (( did == 0 )) && sleep 300
  done
}
NW=${READ_WORKERS:-1}
log "start: macOS $(sw_vers -productVersion) build $(sw_vers -buildVersion), $NW worker(s)"
for tid in ${(f)"$(cat $D/pilot_ids.txt 2>/dev/null)"}; do
  [[ -f $D/STOP ]] && { log "pilot: STOP"; exit 0; }
  [[ -f $D/read_done/$tid ]] || read_pilot $tid
done
for (( w = 0; w < NW; w++ )); do worker $w & done
wait
have=$(ls $D/read_done | wc -l)
log "workers ended; $have issues read"
(( have >= 2213 )) && print "$(date -u +%FT%TZ) READ COMPLETE" >> $RLOG
