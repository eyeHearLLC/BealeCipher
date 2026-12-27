#!/bin/zsh
# A quick look at chosen moments:  CUT=short reports/video/look.sh <name> 12.5,13,70.2,...   (outside the command sandbox)
setopt no_bg_nice
cd "${0:A:h}/../.."
O=$PWD/data/derived/video/stills/$1; mkdir -p "$O"; rm -f "$O"/t*.png(N) "$O"/big_*.jpg(N)
/usr/bin/python3 -c 'import sys; t=sys.argv[1].split(","); print("\n".join(",".join(t[k::4]) for k in range(4) if t[k::4]))' "$2" > "$O/times.txt"
while read -r line; do node reports/video/render.mjs stills "$O" "$line" & done < "$O/times.txt"
wait
.venv/bin/python -I reports/video/tile.py "$1" ${3:-3} ${4:-3}
