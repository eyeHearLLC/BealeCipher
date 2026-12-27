#!/bin/zsh
# M8.85 phase 2 (H303): the stages after reading, two processes at most, NUMBA_NUM_THREADS=2.
# Inside the command sandbox is fine (no Vision, no network). Resumable: every stage skips what is done.
#
#   beale/m885p2_analyze.sh ref       # once the 135 reference-text issues are read: error rate,
#                                     # projection (B3, B1 part 2, B1), natural check (all three)
#   beale/m885p2_analyze.sh family    # once all 2,213 are read: null, shuffle check, freeze numbers
#                                     # (frozen.json). Then write the report's frozen section and COMMIT
#                                     # ("M8.85: phase 2 threshold and control power frozen before the
#                                     # real newspaper pass") before:
#   beale/m885p2_analyze.sh scan      # real pass, then A2 on any crossing
set -u
cd "${0:A:h}/.."
export NUMBA_NUM_THREADS=2
PY=(.venv/bin/python -I beale/m885p2_news.py)
D=data/derived/news_reader_p2
L=$D/analyze.log
two() { "$PY[@]" "$@" --part 0/2 >> $L 2>&1 & "$PY[@]" "$@" --part 1/2 >> $L 2>&1 & wait; }
case $1 in
  ref)
    "$PY[@]" measure_ref >> $L 2>&1 || exit 1
    for t in B3 B1_part2 B1; do two project --target $t; done
    for t in B3 B1_part2 B1; do two natural --target $t; done
    print "$(date -u +%FT%TZ) REF STAGES DONE" >> $L ;;
  family)
    two null
    two shuffle
    "$PY[@]" freeze >> $L 2>&1
    print "$(date -u +%FT%TZ) FAMILY STAGES DONE (frozen.json written; commit before scan)" >> $L ;;
  scan)
    git log --format=%s | grep -q "M8.85: phase 2 threshold and control power frozen" || { print "freeze not committed"; exit 2; }
    two scan
    "$PY[@]" a2 >> $L 2>&1
    print "$(date -u +%FT%TZ) SCAN DONE" >> $L ;;
esac
