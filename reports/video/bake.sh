#!/bin/zsh
# Sculpt every body once and keep it (data/derived/video/bodies), so that each render window need not. Outside the command sandbox.
setopt no_bg_nice
cd "${0:A:h}/../.."
N=${WORKERS:-6}
for ((k = 0; k < N; k++)); do DRAFT=1 CUT=${CUT:-long} node reports/video/render.mjs bake $k/$N & done
wait
ls data/derived/video/bodies | wc -l
