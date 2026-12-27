#!/bin/zsh
# M8.85 phase 2: Apple Vision on the 22 pilot issues, both layouts (page mode -> av_cols, crops mode ->
# tess_av). Run OUTSIDE the command sandbox (Vision). Resumable: a page whose JSON exists is skipped.
# One worker per mode (two processes at most).
set -u
cd "${0:A:h}/.."
D=data/derived/news_reader_p2
B=$D/bin/m885p2_vision
mkdir -p $D/bin $D/pilot/pages $D/pilot/crops
[[ -x $B && $B -nt beale/m885p2_vision.swift ]] || swiftc -O beale/m885p2_vision.swift -o $B
page_worker() {
  for img in data/derived/news_reocr/img/V*/*.jp2; do
    [[ -f $D/STOP ]] && break
    tid=${img:h:t}; f=${img:t:r}
    out=$D/pilot/pages/${tid}__${f}.json
    [[ -f $out ]] && continue
    $B page $out $img || print "$(date +%FT%T) page FAILED $tid $f" >> $D/pilot/vision.log
    print "$(date +%FT%T) page $tid $f" >> $D/pilot/vision.log
  done
}
crop_worker() {
  for img in data/derived/news_reocr/img/V*/*.jp2; do
    [[ -f $D/STOP ]] && break
    tid=${img:h:t}; f=${img:t:r}
    out=$D/pilot/crops/${tid}__${f}.json
    rects=$D/pilot/rects/${tid}__${f}.json
    [[ -f $out || ! -f $rects ]] && continue
    $B crops $out $img $rects || print "$(date +%FT%T) crops FAILED $tid $f" >> $D/pilot/vision.log
    print "$(date +%FT%T) crops $tid $f" >> $D/pilot/vision.log
  done
}
page_worker &
crop_worker &
wait
print "$(date +%FT%T) PILOT VISION DONE" >> $D/pilot/vision.log
