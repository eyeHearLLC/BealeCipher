#!/bin/zsh
# A filmed cut, from script to MP4:  CUT=short reports/video/film.sh      (or CUT=long)  -> reports/video/beale_<cut>.mp4
# Steps: data, narration (only changed lines are spoken again), then the sound and the pictures side by side, then the join.
# Run it outside the command sandbox (Chromium cannot start inside it). The pictures are cut into PARTS pieces, JOBS of them drawn at
# once, beside SOUND sound workers.
# A trial copy goes elsewhere:  CUT=short reports/video/film.sh reports/video/beale_short_new.mp4
# ONLY="4 5" redraws just those picture parts, for a change that keeps the timing; ONLY=none redraws nothing; SOUND=0 keeps the sound
# as it is; MUSIC=0 leaves the music out.
set -e
setopt no_bg_nice
cd "${0:A:h}/../.."
: ${CUT:?set CUT to short or long}
export CUT
N=${PARTS:-$([[ $CUT == long ]] && print 48 || print 6)} J=${JOBS:-6} S=${SOUND:-3} D=data/derived/video W=data/derived/video/$CUT OUT=${1:-reports/video/beale_$CUT.mp4}; mkdir -p $W/parts
[[ -s $D/img/qr.png && -s $D/img/title.png ]] || reports/video/make_images.sh
[[ -s $D/data.js && $D/data.js -nt reports/video/make_data.py ]] || .venv/bin/python reports/video/make_data.py
[[ -s $D/film_data.js && $D/film_data.js -nt reports/video/make_film_data.py ]] || .venv/bin/python reports/video/make_film_data.py
[[ -s $D/photos/peaks.jpg ]] || .venv/bin/python -I reports/video/make_prints.py   # the pictures of the time (beale/period_photos_fetch.sh)
reports/video/speak.sh
zsh reports/video/bake.sh
node reports/video/render.mjs check
DRY=1 .venv/bin/python reports/video/score.py             # every sound finds its word, before the long part starts
pids=()
for ((k = 0; k < S; k++)); do OPENBLAS_NUM_THREADS=1 PART=$k/$S .venv/bin/python reports/video/score.py & pids+=($!); done
parts=(${=ONLY:-$(seq 0 $((N - 1)))}); [[ $ONLY == none ]] && parts=()
if (( $#parts )); then print -l $parts | xargs -P $J -I{} node reports/video/render.mjs part {}/$N $W/parts/p{}.mp4 & pids+=($!); fi
for p in $pids; do wait $p; done
(( ! S )) || MIX=$S .venv/bin/python reports/video/score.py
for ((k = 0; k < N; k++)); do print "file 'p$k.mp4'"; done > $W/parts/list.txt
/usr/bin/python3 - > $W/parts/meta.txt <<'P'
import json, os
T = json.load(open(f"data/derived/video/{os.environ['CUT']}/timeline.json"))
print(";FFMETADATA1\ntitle=The Treasure Map That Says ABC\nartist=Nathan Crank, with assistance from Claude\ndate=2026")
for s in T["scenes"]:
    print(f"[CHAPTER]\nTIMEBASE=1/24\nSTART={round(s['start']*24)}\nEND={round(s['end']*24)}\ntitle={s['title']}")
P
L=$(ffmpeg -hide_banner -i $W/mix.wav -af loudnorm=I=-15:TP=-1.2:LRA=14:print_format=json -f null - 2>&1 | /usr/bin/python3 -c '
import json, sys
t = sys.stdin.read(); d = json.loads(t[t.rindex("{"): t.rindex("}") + 1])
print("measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}".format(**d))')
print "loudness before: $L"
ffmpeg -v error -y -f concat -i $W/parts/list.txt -i $W/mix.wav -i $W/captions.srt -i $W/parts/meta.txt -map 0:v -map 1:a -map 2:s -map_metadata 3 -map_chapters 3 \
  -c:v copy -af "loudnorm=I=-15:TP=-1.2:LRA=14:linear=true:$L,aresample=48000" -c:a aac -b:a 192k -ac 2 -c:s mov_text -metadata:s:s:0 language=eng -metadata:s:a:0 language=eng -movie_timescale 1000 -movflags +faststart $OUT
# the page takes its captions from here, so they change only together with the film itself
[[ $OUT == reports/video/beale_$CUT.mp4 ]] && cp $W/captions.srt reports/video/captions_$CUT.srt
ls -lh $OUT
