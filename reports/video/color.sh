#!/bin/zsh
# One still of every shot, measured and laid out on a sheet:  CUT=long reports/video/color.sh <name> [every nth shot]
# (outside the command sandbox)  -> data/derived/video/<cut>/color/<name>.jpg and .tsv
set -e; setopt no_bg_nice; cd "${0:A:h}/../.."; export CUT=${CUT:?set CUT to short or long}
D=data/derived/video/$CUT O=$PWD/data/derived/video/$CUT/color/$1; mkdir -p $O; rm -f $O/t*.png(N)
node reports/video/render.mjs shots > $D/shots.txt
for l in ${(f)"$(awk -v n=${2:-1} 'NF == 5 && (NR - 1) % n == 0 { t = sprintf("%.1f", $3 + ($4 - $3) * .55); k = c++ % 5; s[k] = s[k] (s[k] ? "," : "") t } END { for (k = 0; k < 5; k++) if (s[k]) print s[k] }' $D/shots.txt)"}; do node reports/video/render.mjs stills $O $l & done
wait
.venv/bin/python -I reports/video/color.py $O
