#!/bin/zsh
# M8.83 phase 2: tesseract every extracted page image, 2 pages at a time, from the image's folder.
# Settings are the pre-registered ones (results/news_reocr.md, data/derived/news_reocr/preregistration.json).
# Resumable: a page with <stem>.ok is done. Loops while the fetch is running: each pass first extracts
# newly verified zips (Python with -I), then OCRs what is pending; stops when the fetch log ends with
# FETCH COMPLETE or FETCH ABANDONED and nothing is pending, or when data/derived/news_reocr/STOP exists.
#   beale/m883_ocr.sh
# NB zsh: never call a variable `path`.
set -u
cd "${0:A:h}/.."
REPO=$PWD
D=$REPO/data/derived/news_reocr
FLOG=$REPO/data/raw/news_reocr.fetch.log
mkdir -p $D/hocr
log() { print "$(date '+%F %T') $*" >> $D/run.log; }

ocr_worker() {   # $1 = worker index (0/1); OCRs the pending pages of its parity
  local k=$1 i=0 img tid stem
  for img in $D/img/*/*.jp2(N); do
    tid=${img:h:t}; stem=${img:t:r}
    [[ -f $D/hocr/$tid/$stem.ok || -f $D/hocr/$tid/$stem.fail ]] && continue
    (( i++ % 2 == k )) || continue
    [[ -f $D/STOP ]] && return
    mkdir -p $D/hocr/$tid
    ( cd ${img:h} && tesseract ${img:t} $D/hocr/$tid/$stem --oem 1 --psm 3 -l eng -c hocr_char_boxes=1 hocr \
        > $D/hocr/$tid/$stem.err 2>&1 )
    if [[ -s $D/hocr/$tid/$stem.hocr ]]; then
      touch $D/hocr/$tid/$stem.ok; log "ocr worker $k $tid $stem ok"
    else
      touch $D/hocr/$tid/$stem.fail; log "ocr worker $k $tid $stem FAILED (see $stem.err)"
    fi
  done
}

while true; do
  [[ -f $D/STOP ]] && { log "ocr: STOP"; exit 0; }
  .venv/bin/python -I beale/m883_news_reocr.py extract >> $D/extract.out 2>&1
  ocr_worker 0 &
  p0=$!
  ocr_worker 1 &
  p1=$!
  wait $p0 $p1
  pending=0
  for img in $D/img/*/*.jp2(N); do
    [[ -f $D/hocr/${img:h:t}/${img:t:r}.ok || -f $D/hocr/${img:h:t}/${img:t:r}.fail ]] || pending=$((pending+1))
  done
  if tail -1 $FLOG | grep -qE '^FETCH (COMPLETE|ABANDONED)$'; then
    ndone=$(ls -d $D/img/*/.done(N) 2>/dev/null | wc -l | tr -d ' ')
    nzip=$(($(wc -l < $REPO/data/raw/news_reocr.manifest.tsv) - 1))
    if (( pending == 0 && ndone >= nzip )); then
      log "ocr: all pages done ($(ls $D/hocr/*/*.ok | wc -l | tr -d ' ') pages)"
      exit 0
    fi
  fi
  (( pending == 0 )) && sleep 60
done
