#!/bin/zsh
# Download a Hugging Face dataset's files into data/raw/<name>/, one file at a time, resumable
# (curl -C -), each file checked against the SHA-256 in the manifest (or its size, for small files
# kept in git rather than LFS). Finished, verified files get a .ok marker and are skipped on rerun.
#
#   ./hf_download.sh <name> <repo> [max_files]
#
# Needs data/raw/<name>.rev (pinned commit) and data/raw/<name>.manifest.tsv ("path size sha256"
# per line), both made from the HF API. Names in use:
#   hf_manu_gutenberg  manu/project_gutenberg (English split, Sept 2023)
#   hf_pgen            AdhyanshVerma/pg-en (2026 snapshot)
#   hf_sedthh          sedthh/gutenberg_english (2023)
# NB zsh: never call a variable `path` (it is tied to $PATH).
set -u
cd "${0:A:h}"
NAME=$1; REPO=$2; MAX=${3:-100000}
REV=$(<data/raw/$NAME.rev)
BASE="https://huggingface.co/datasets/$REPO/resolve/$REV"
DEST=data/raw/$NAME
MAN=data/raw/$NAME.manifest.tsv
LOG=data/raw/$NAME.download.log
TOTAL=$(wc -l < $MAN | tr -d ' ')
mkdir -p $DEST
n=0; bad=0
while read -r rel size sha; do
  n=$((n+1))
  (( n > MAX )) && break
  out=$DEST/${rel:t}
  if [[ -f $out.ok ]]; then continue; fi
  for try in 1 2 3 4 5; do
    curl -sS -L -C - --retry 5 --retry-delay 30 -A "generic-research-client/0.1" -o $out "$BASE/$rel"
    if [[ -n $sha ]]; then
      got=$(shasum -a 256 $out | cut -d' ' -f1); want=$sha
    else
      got=$(stat -f%z $out); want=$size
    fi
    if [[ $got == $want ]]; then touch $out.ok; break; fi
    print "$(date +%FT%T) $rel try $try: check failed (size $(stat -f%z $out 2>/dev/null) vs $size), retrying" >> $LOG
    [[ $(stat -f%z $out 2>/dev/null || echo 0) -ge $size ]] && rm -f $out
    sleep 60
  done
  if [[ -f $out.ok ]]; then
    print "$(date +%FT%T) $n/$TOTAL ok ${rel:t} $size" >> $LOG
  else
    bad=$((bad+1)); print "$(date +%FT%T) $n/$TOTAL FAILED ${rel:t}" >> $LOG
  fi
done < $MAN
print "$(date +%FT%T) done: $(ls $DEST/*.ok 2>/dev/null | wc -l | tr -d ' ')/$TOTAL verified, $bad failed" >> $LOG
