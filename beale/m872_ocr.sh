#!/bin/zsh
# M8.72: tesseract each extracted page image (resumable; 2 workers; run from the repo root).
for y in 1795 1845; do
  d=data/derived/psalter_pdfs/img$y
  ( cd $d && ls p*.jpeg | sed 's/\.jpeg//' | while read b; do [ -s $b.txt ] || echo $b; done | xargs -P 2 -I{} tesseract {}.jpeg {} -l eng --psm 3 quiet ) 
  echo "$(date +%T) $y done: $(ls $d/*.txt | wc -l) pages" >> data/derived/psalter_pdfs/run.log
done
