#!/bin/zsh
# CUT=long or CUT=short says which film.
# Speak its script's missing lines with WORKERS single-thread workers (default 6; the long script takes a few minutes from nothing), then time them.
cd "${0:A:h}/../.."
setopt no_bg_nice
mkdir -p data/derived/video
N=${WORKERS:-6}
for ((k = 0; k < N; k++)); do .venv/bin/python -I reports/video/narrate.py speak $k/$N > data/derived/video/speak$k.log 2>&1 & done
wait
grep -h -E "Traceback|Error:|DROPPED" data/derived/video/speak?.log
.venv/bin/python -I reports/video/narrate.py assemble
