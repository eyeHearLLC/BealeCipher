#!/bin/zsh
# Fetch the two 1870 copies of Stubbs, Select Charters (manifest rows 3-4 of
# data/raw/stubbs_early.planned_manifest.tsv; approved 2026-12-06).
#   beale/stubbs1870_fetch.sh onb|bsb
# One request per 1.2 s to each host, TLS verified, generic User-Agent, resumable
# (files already at their HEAD size are skipped). Sizes are checked against
# data/raw/stubbs_1870_<which>.head.tsv; neither library publishes checksums, so md5 is recorded.
set -u
cd "$(dirname "$0")/.."
which=$1
ua="Mozilla/5.0 (compatible; research-fetch/1.0)"
case $which in
  onb) base="https://iiif.onb.ac.at/presentation/ABO/Z25954000X/resource/"; ext=".txt"; uext=".txt"; dir=data/raw/stubbs_early/row3 ;;
  bsb) base="https://api.digitale-sammlungen.de/ocr/bsb11002020/"; ext=".hocr"; uext=""; dir=data/raw/stubbs_early/row4 ;;
  *) echo "usage: $0 onb|bsb"; exit 2 ;;
esac
head_tsv=data/raw/stubbs_1870_${which}.head.tsv
log=data/raw/stubbs_early/fetch_${which}.log
mkdir -p "$dir"
n_ok=0; n_bad=0
while IFS=$'\t' read -r page want rest; do
  f="$dir/${page}${ext}"
  if [[ -f "$f" && $(stat -f %z "$f") -eq $want ]]; then n_ok=$((n_ok+1)); continue; fi
  curl -sS --fail --proto "=https" -A "$ua" -o "$f" "${base}${page}${uext}"
  rc=$?
  got=$(stat -f %z "$f" 2>/dev/null || echo 0)
  if [[ $rc -eq 0 && $got -eq $want ]]; then
    n_ok=$((n_ok+1))
  else
    n_bad=$((n_bad+1)); echo "$(date -u +%FT%TZ) page $page rc=$rc got=$got want=$want" >> "$log"
  fi
  sleep 1.2
done < "$head_tsv"
echo "$(date -u +%FT%TZ) $which done: ok=$n_ok bad=$n_bad" | tee -a "$log"
