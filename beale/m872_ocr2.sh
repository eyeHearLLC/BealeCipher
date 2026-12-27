#!/bin/zsh
# M8.72: variant 2 = flatten and stretch each page image, then tesseract (resumable; 2 workers; run from the repo root).
for y in 1795 1845; do
  d=data/derived/psalter_pdfs/ocr2_$y
  mkdir -p $d
  for f in data/derived/psalter_pdfs/img$y/p*.jpeg; do b=${f:t:r}; [ -s $d/$b.png ] || .venv/bin/python -I beale/m872_norm.py $f $d/$b.png; done
  ( cd $d && ls p*.png | sed 's/\.png//' | while read b; do [ -s $b.txt ] || echo $b; done | xargs -P 2 -I{} tesseract {}.png {} -l eng --psm 3 quiet )
  echo "$(date +%T) variant2 $y done: $(ls $d/*.txt | wc -l) pages" >> data/derived/psalter_pdfs/run.log
done
