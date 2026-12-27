#!/bin/zsh
# Fetch the files of one planned manifest into data/raw/, one file at a time, resumable (curl -C -),
# each file checked against the manifest's checksum (sha256 or sha1) or, for small files kept in git
# without one, its exact size. Verified files get a .ok marker and are skipped on a rerun.
#
#   beale/bulk_sources_fetch.sh <name> [tier ...]      # default: every tier
#
# Reads  data/raw/<name>.planned_manifest.tsv  (made by beale/bulk_sources_manifest.py; columns
#        source, tier, item_or_bundle, url, filename, format, exact_size_bytes, checksum, ...)
# Writes data/raw/<filename>                    (the manifest's filename column: <name>/<path>)
#        data/raw/<name>.fetched.tsv            (one row per file, failures included)
#        data/raw/<name>.download.log           (progress)
# Approved 2026-12-05: loc_pd_books, american_stories
# (tiers A and B), bl_books, wikisource_en. Anything else needs a new approval first.
# At least 2 s between requests; a generic User-Agent; TLS verification on.
# NB zsh: never call a variable `path` (it is tied to $PATH).
set -u
cd "${0:A:h}/.."
NAME=$1; shift
TIERS=("$@")
MAN=data/raw/$NAME.planned_manifest.tsv
LOG=data/raw/$NAME.download.log
FETCHED=data/raw/$NAME.fetched.tsv
UA="generic-research-client/0.1"
[[ -f $MAN ]] || { print "no manifest $MAN"; exit 1; }
[[ -f $FETCHED ]] || print "fetched_at_utc\ttier\titem\turl\tlocal_path\tsize_bytes\texpected_bytes\tchecksum\tnote" > $FETCHED
TOTAL=$(($(wc -l < $MAN) - 1))
n=0; ok=0; bad=0; skipped=0
print "$(date -u +%FT%TZ) start $NAME tiers=${TIERS[*]:-all} ($TOTAL manifest rows)" >> $LOG
while IFS=$'\t' read -r src tier item url fname fmt size cksum rest; do
  [[ $src == source ]] && continue
  n=$((n+1))
  if (( ${#TIERS} > 0 )) && [[ ${TIERS[(Ie)$tier]} -eq 0 ]]; then continue; fi
  out=data/raw/$fname
  if [[ -f $out.ok ]]; then skipped=$((skipped+1)); continue; fi
  mkdir -p "${out:h}"
  good=0; got=""
  for try in 1 2 3 4 5; do
    curl -sS -L -C - --retry 5 --retry-delay 30 -A "$UA" -o "$out" "$url"
    rc=$?
    have=$(stat -f%z "$out" 2>/dev/null || echo 0)
    if [[ $have -eq $size ]]; then
      case $cksum in
        sha256:*) got="sha256:$(shasum -a 256 "$out" | cut -d' ' -f1)"; want=$cksum ;;
        sha1:*)   got="sha1:$(shasum -a 1 "$out" | cut -d' ' -f1)"; want=${cksum%% *} ;;
        *)        got="size-only"; want="size-only" ;;
      esac
      if [[ $got == $want ]]; then good=1; break; fi
    fi
    print "$(date -u +%FT%TZ) $item try $try: check failed (curl $rc, size $have vs $size, $got), retrying" >> $LOG
    # A file at or past full size with a wrong checksum cannot be resumed: start it again.
    [[ $have -ge $size ]] && rm -f "$out"
    sleep 60
  done
  now=$(date -u +%FT%TZ)
  if (( good )); then
    touch "$out.ok"; ok=$((ok+1))
    print "$now\t$tier\t$item\t$url\t$out\t$have\t$size\t$got\tverified" >> $FETCHED
    print "$now $n/$TOTAL ok $item $size" >> $LOG
  else
    bad=$((bad+1))
    print "$now\t$tier\t$item\t$url\t$out\t$have\t$size\t$got\tNOT FETCHED: check failed after 5 tries" >> $FETCHED
    print "$now $n/$TOTAL FAILED $item" >> $LOG
  fi
  sleep 2
done < $MAN
print "$(date -u +%FT%TZ) done $NAME tiers=${TIERS[*]:-all}: $ok fetched, $skipped already verified, $bad failed" >> $LOG
(( bad == 0 ))
