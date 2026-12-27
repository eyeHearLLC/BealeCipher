#!/bin/zsh
# Fetches the 16 approved period pictures (S91) listed in data/raw/period_photos.planned_manifest.tsv (proposed = yes).
# One request at a time, 3 s apart, resumable, size checked against the manifest, 6 MB cap where the server states no size.
set -u
cd "${0:A:h}/.."
D=data/raw/period_photos L=data/raw/period_photos.fetched.tsv
mkdir -p $D
[[ -s $L ]] || print "date_utc\tid\turl\tlocal_path\tbytes\texpected_bytes\tsha256\tnote" > $L
.venv/bin/python -I -c '
import csv
for r in csv.DictReader(open("data/raw/period_photos.planned_manifest.tsv"), delimiter="\t"):
    if r["proposed"] == "yes": print(r["id"], r["bytes"] if r["bytes"].isdigit() else "0", r["direct_file_url"], sep="\t")' |
while IFS=$'\t' read -r id want url; do
  f=$D/$id.jpg
  [[ -s $f ]] && { print "$id held"; continue; }
  code=$(curl -sS -L --max-filesize 6000000 --max-time 180 -A "Mozilla/5.0 (compatible; picture-fetch/1.0)" -C - -o $f.part -w "%{http_code}" "$url"); rc=$?
  got=$(stat -f %z $f.part 2>/dev/null || print 0) kind=$(file -b --mime-type $f.part 2>/dev/null)
  if (( rc == 0 && got <= 6000000 )) && [[ $code == 20[06] && $kind == image/jpeg ]]; then
    mv $f.part $f; note=ok; (( want && want != got )) && note="size differs from the manifest"
    print "$(date -u +%FT%TZ)\t$id\t$url\t$f\t$got\t$want\t$(shasum -a 256 $f | cut -d' ' -f1)\t$note" >> $L
  else
    note="not fetched: HTTP $code, curl $rc, $kind"; rm -f $f.part
    print "$(date -u +%FT%TZ)\t$id\t$url\t-\t$got\t$want\t-\t$note" >> $L
  fi
  print "$id $code $got/$want $note"
  sleep 3
done
