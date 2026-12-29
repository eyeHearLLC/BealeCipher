#!/bin/zsh
# The copies of the two films that go out. Each is made twice: in AV1, which most devices play, and in H.264 for the rest.
#   ../artifact/video/   for the claude.ai page, whose host takes files of up to 32 MB: 1280 x 720 (the short film's AV1 copy 1920 x 1080)
#   ../../site/video/    for https://bealecipher.com, which joins small pieces and has no such limit: 1920 x 1080
# claude.ai holds 256 MB for the whole page: a film marked av1_website_only in videos.json has only its H.264 copies there.
# In both: beale_short.mp4, beale_long_1.mp4 to _6.mp4 (the long film, cut at the scene changes named in ../artifact/videos.json), and
# the same names ending in _av1.mp4. Also:
#   ../artifact/video/poster_short.jpg, poster_long.jpg    the stills shown before they play
#   beale_long_phone.mp4, beale_short_phone.mp4            to send: the page's H.264 copies in one file, with captions and chapters
# The page draws its own captions (build.py), so the page's files have none.
# ONLY="short 3" makes just those films or parts; KIND="page264 pageav1 site264 siteav1" just those copies; JOBS at once (default 2).
# Measured on an M1 Max: AV1 with modeled grain runs at about 10 frames a second and mostly on one core, so make several parts at once.
set -e; setopt no_bg_nice; zmodload zsh/mathfunc; cd "${0:A:h}"
P=$PWD/../artifact/video S=$PWD/../../site/video; mkdir -p $P $S
export T=$(mktemp -d "${TMPDIR:-/tmp}/bvid.XXXXXX")
TAGS="setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
# kind, name, source, frames a second, first frame, frames, H.264 kbit/s, sound kbit/s, AV1 kbit/s, AV1 width (the last four for the page)
one() {
  local kind=$1 name=$2 src=$3 fps=$4 a=$5 n=$6; local s=$(( a / fps )) d=$(( n / fps )); local pre=$(( s > 20 ? int(s) - 10 : 0 )) out t0=$SECONDS
  local cut="trim=start=$(( s - pre > .01 ? s - pre - .01 : 0 )),setpts=PTS-STARTPTS" g=$(( int(rint(fps * 5)) ))
  local -a snd=(-map 0:a -af "atrim=start=$(( s - pre )):duration=$d,asetpts=PTS-STARTPTS" -c:a aac -ac 2 -map_metadata -1 -map_chapters -1 -movflags +faststart)
  local -a in=(ffmpeg -nostdin -v error -y -ss $pre -i $src -map 0:v) v
  case $kind in
    page264) out=$P/$name.mp4; v=(-vf "$cut,hqdn3d=1.5:1.2:5:4,scale=1280:-2:flags=lanczos,$TAGS" -c:v libx264 -preset slow -aq-mode 3 -b:v ${7}k -maxrate $(( $7 * 5 ))k -bufsize $(( $7 * 10 ))k -g $g -pix_fmt yuv420p -threads 4 -frames:v $n)
      $in $v -pass 1 -passlogfile $T/$name -an -f null /dev/null; $in $v -pass 2 -passlogfile $T/$name $snd -b:a ${8}k $out ;;
    pageav1) out=$P/${name}_av1.mp4; local k=$9   # one pass, so check the size and lower the rate if it came out too big
      while v=(-vf "$cut,scale=${10}:-2:flags=lanczos,$TAGS" -c:v libsvtav1 -preset 6 -b:v ${k}k -svtav1-params rc=1:film-grain=8 -g $g -pix_fmt yuv420p10le -frames:v $n)
        $in $v $snd -b:a ${8}k $out 2>&1 | grep -v "^Svt\[" >&2 || true; (( $(stat -f %z $out) > 33000000 )); do k=$(( int(k * 32500000. / $(stat -f %z $out) * .985) )); done ;;
    site264) out=$S/$name.mp4; $in -vf "$cut,$TAGS" -c:v libx264 -preset medium -aq-mode 3 -crf 23 -maxrate 9M -bufsize 18M -g $g -pix_fmt yuv420p -threads 5 -frames:v $n $snd -b:a 160k $out ;;
    siteav1) out=$S/${name}_av1.mp4; $in -vf "$cut,$TAGS" -c:v libsvtav1 -preset 7 -crf 31 -g $g -pix_fmt yuv420p10le -frames:v $n $snd -b:a 160k $out 2>&1 | grep -v "^Svt\[" >&2 || true ;;
  esac
  [[ $kind == page* ]] && (( $(stat -f %z $out) > 33500000 )) && { print -u2 "$out is over the host's limit"; return 1 }
  [[ $(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 $out) == $n ]] || { print -u2 "$out: wrong number of frames"; return 1 }
  print "$kind $name: $(( $(stat -f %z $out) / 1000000 )) MB, $(( int($(stat -f %z $out) * 8 / d / 1000) )) kbit/s, made in $(( SECONDS - t0 )) s"
}
/usr/bin/python3 - > $T/jobs <<'Q'
import json, math, os, subprocess
V = {v["id"]: v for v in json.load(open("../artifact/videos.json"))}
only, kinds = os.environ.get("ONLY", "").split(), os.environ.get("KIND", "pageav1 siteav1 page264 site264").split()
jobs = []
for cut in ("short", "long"):
    src = f"beale_{cut}.mp4"
    num, den, frames = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate,nb_frames", "-of", "csv=p=0", src], capture_output=True, text=True, check=True).stdout.strip().strip(",").replace(",", "/").split("/"))
    fps = num / den
    T = json.load(open(f"../../data/derived/video/{cut}/timeline.json"))
    st, parts = {s["id"]: s["start"] for s in T["scenes"]}, V[cut]["parts"]
    at = [0 if len(parts) == 1 else math.ceil(st[p["scene"]] * fps - 1e-6) for p in parts]
    for p, a in zip(parts, at):
        assert abs(p["at"] - a / fps) < .001, f"videos.json: {p['scene']} now starts at {a / fps:.4f}"
    for i, (a, b) in enumerate(zip(at, at[1:] + [frames])):
        key, name, d = (cut, "beale_short", 0) if len(parts) == 1 else (str(i + 1), f"beale_long_{i + 1}", 0)
        d = (b - a) / fps
        k264, snd = (1400, 128) if cut == "short" else (min(640, int(30.2e6 * 8 / d / 1000) - 80), 80)
        kav1, wide = (1500, 1920) if cut == "short" else (min(700, int(31.5e6 * 8 / d / 1000) - 80), 1280)
        if not only or key in only:
            # claude.ai holds 256 MB for the whole page, so a film marked av1_website_only has no AV1 copy there
            jobs += [f"{k} {name} {src} {fps} {a} {b - a} {k264} {snd} {kav1} {wide}" for k in kinds if not (k == "pageav1" and V[cut].get("av1_website_only"))]
print("\n".join(sorted(jobs, key=lambda j: kinds.index(j.split()[0]))))
Q
typeset -A run; fail=0 started=0
while read -r line; do
  while (( ${#run} >= ${JOBS:-2} )); do for q in ${(k)run}; do kill -0 $q 2>/dev/null || { wait $q || fail=1; unset "run[$q]" }; done; sleep .5; done
  one ${=line} < /dev/null & run[$!]=1; (( ++started ))   # an encoder must not read the list of jobs
done < $T/jobs
for q in ${(k)run}; do wait $q || fail=1; done
(( started == $(grep -c . $T/jobs) )) || { print -u2 "only $started of $(grep -c . $T/jobs) copies were started"; fail=1 }
rm -r $T; (( ! fail )) || exit 1
[[ -n $KIND && $KIND != *page264* ]] && exit 0
still() { ffmpeg -v error -y -ss $2 -i $1 -frames:v 1 -vf scale=1280:-2:flags=lanczos -q:v 4 $P/$3 }
still beale_short.mp4 ${POSTER_SHORT:-54.3} poster_short.jpg; still beale_long.mp4 ${POSTER_LONG:-10} poster_long.jpg
L=$(mktemp "${TMPDIR:-/tmp}/list.XXXXXX"); for i in 1 2 3 4 5 6; do print "file '$P/beale_long_$i.mp4'"; done > $L
ffmpeg -v error -y -f concat -safe 0 -i $L -i beale_long.mp4 -map 0:v -map 0:a -map 1:s -map_metadata 1 -map_chapters 1 -c copy -c:s mov_text -movie_timescale 1000 -movflags +faststart beale_long_phone.mp4
ffmpeg -v error -y -i $P/beale_short.mp4 -i beale_short.mp4 -map 0:v -map 0:a -map 1:s -map_metadata 1 -map_chapters 1 -c copy -c:s mov_text -movie_timescale 1000 -movflags +faststart beale_short_phone.mp4
rm $L; ls -l $P $S beale_*_phone.mp4
