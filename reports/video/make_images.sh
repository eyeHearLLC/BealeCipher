#!/bin/zsh
# The still pictures the stage uses: ink lifted off the 1885 pamphlet scan (public domain, Wikimedia Commons), a desk, a
# cork board and the QR code. Needs ImageMagick. The QR step compiles a small Swift program, which needs to run outside
# the command sandbox; it is skipped when the code already exists.
set -e; setopt no_bg_nice
cd "${0:A:h}/../.."
P=data/raw/wikisource_djvu/pdf_pages; O=data/derived/video/img; mkdir -p $O
ink() { magick $P/$1 -crop $2 +repage -colorspace Gray -resize 200% -blur 0x0.8 -level 25%,80% -alpha copy -channel A -negate +channel -fill '#241f18' -colorize 100 $O/$3 }
ink p01.png 462x634+30+112 title.png & ink p20.png 440x620+30+150 b2.png & ink p21.png 440x620+30+150 b1.png & ink p22.png 440x620+30+150 b3.png &
magick -size 960x540 xc:'#d6d2c6' -seed 1885 -attenuate 0.22 +noise Gaussian -blur 0x0.6 -colorspace sRGB -modulate 100,60 $O/desk.jpg &
magick -size 700x500 xc:'#b48551' -seed 1885 -attenuate 0.9 +noise Gaussian -blur 0x1.1 -modulate 100,80 $O/cork.jpg &
wait
if [[ ! -s $O/qr.png ]]; then
  T=$(mktemp -d); swiftc -O reports/video/qr.swift -o $T/qr; $T/qr "https://bealecipher.com" $O/qr.png; rm -r $T
fi
ls $O
