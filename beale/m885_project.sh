#!/bin/zsh
# M8.85: projection arms, one process at a time (M8.82 holds two heavy processes). Resumable.
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2
for rd in claude_vision apple_vision_lc apple_vision; do
  for arm in b3_point b1p2_point b3_hi; do
    [[ -e data/derived/news_reader/STOP ]] && exit 0
    .venv/bin/python -I beale/m885_news_reader.py project --reader $rd --arm $arm
  done
done
echo PROJECT COMPLETE >> data/derived/news_reader/run.log
