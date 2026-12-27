#!/bin/zsh
# Proof sheets: a still at the end of every narration line, 4 browsers at once, tiled 3 x 3.
#   reports/video/stills.sh <name> [scene ids ...]     -> data/derived/video/stills/<name>/sheet_*.jpg
#   CUT=long or CUT=short says which film; EVERY=1.5 takes one still each 1.5 s instead of one a line
#   AT=start takes them half a second into each line instead, where leftovers of the last picture would show
# Runs outside the command sandbox (Chromium cannot start inside it).
setopt no_bg_nice
cd "${0:A:h}/../.."
O=$PWD/data/derived/video/stills/$1
mkdir -p "$O"; rm -f "$O"/t*.png(N) "$O"/sheet_*.jpg(N)
/usr/bin/python3 - "$@" > "$O/times.txt" <<'P'
import json, os, sys
T = json.load(open(os.path.join("data/derived/video", os.environ["CUT"], "timeline.json")))
want = sys.argv[2:]
at = (lambda l: l["start"] + 0.5) if os.environ.get("AT") == "start" else (lambda l: l["end"] - 0.12)
every = float(os.environ.get("EVERY", 0))
pick = [s for s in T["scenes"] if not want or s["id"] in want]
ts = [round(s["start"] + at(l), 1) for s in pick for l in s["lines"]] if not every else [round(s["start"] + .4 + k * every, 1) for s in pick for k in range(int((s["end"] - s["start"] - .4) / every) + 1)]
print("\n".join(",".join(map(str, ts[k::4])) for k in range(4) if ts[k::4]))
P
while read -r line; do node reports/video/render.mjs stills "$O" "$line" & done < "$O/times.txt"
wait
cd "$O"
pics=(t*.png)
for ((i = 1; i <= $#pics; i += 9)); do
  magick montage "${(@)pics[i,i+8]}" -resize 800x -tile 3x3 -geometry +4+4 -background '#333' "sheet_$(printf %02d $((i / 9 + 1))).jpg" &
done
wait
print "$#pics stills in $O"
