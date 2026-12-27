#!/bin/zsh
# M8.85: Apple Vision on the crops. Run OUTSIDE the command sandbox (Vision needs the Neural Engine / GPU).
set -e
cd "$(dirname "$0")/.."
D=data/derived/news_reader
mkdir -p $D/bin $D/read
swiftc -O beale/m885_vision.swift -o $D/bin/m885_vision
for lc in 0 1; do
  if [[ $lc == 1 ]]; then nm=apple_vision_lc; else nm=apple_vision; fi
  /usr/bin/time -p $D/bin/m885_vision $D/read/$nm.raw.json $lc $D/crops/*.png 2> $D/read/$nm.err
done
echo done
