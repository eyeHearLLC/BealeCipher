# Stubbs's *Select Charters*, the 2nd-edition text (labeled 1874), against 1870 and 1881  <!-- us-english: ok -->

Status: done: the Magna Carta sections read the same as in the 1870 1st ed. and the 1881 4th ed.; every count-changing difference is OCR or reading order; no full key scan needed (2026-12-06)

## Where we landed

- **What the copy is.** Internet Archive `selectedcharters0002will` (S78; cataloged as 'Selected Charters'), 570 page images, OCR by tesseract 5.3. Its title page is typed, not the 1874 original: it reads 'Second Edition, Oxford, Clarendon Press, 1874' and calls Stubbs 'Bishop of Oxford', a title he took in 1889. The prefaces end with the second-edition note of January 14, 1874 (the Canute charter 'inserted at p. 75'), as in the 1881 4th ed. So the text is the 2nd edition's, printed in 1874 or reprinted from it; the scan cannot say which.
- **The charters' wording is the same as in 1870 and 1881.** Aligned word by word, the five Magna Carta sections differ from the 1870 text (M8.48, Vienna copy) by 0.5-2.5 word events per 100 words and from the 1881 text (M8.47) by 0.8-1.9, the same size as 1870 against 1881 (0.5-1.9). Read one by one, every difference that changes a word count is an OCR misread (split or joined words, stray marks, page heads such as 'John PART', marginal references 'M. C. Joh. art.'), the reading order of the two-column list of barons, the clause the scans place at the end of art. 45 or 46 of the Articles, the elision dashes of Henry III's abbreviated articles, or one line-order swap in the 1225 charter. No change of wording was found.
- **Consequence for H266.** A key counted in the charters of the 2nd edition is a key in the 1870 and 1881 texts, which M8.48 and M8.47 scanned; Hammer's three passages are the same. The book as a whole is the 1881 text to 0.81 word events per 100 words (the 1870 text to 0.90; the 2nd edition added documents, among them the Habeas Corpus Act and the Act of Settlement, which the 1881 text also has). No separate key scan was run.
- **Not obtained:** the 3rd ed. (1876), HathiTrust `hvd.hnytvp`, which refuses scripted access; on this evidence it would also add nothing for the charters.

## Sections

| Section | Words (1874 text) | Word events per 100 vs 1870 | vs 1881 | Count-changing differences vs 1870 / 1881 |
|---|---|---|---|---|
| Articles of the Barons | 2,058 | 1.02 | 1.12 | 22 / 25 |
| Great Charter 1215 | 3,654 | 0.85 | 0.84 | 34 / 43 |
| First Charter of Henry III 1216 | 1,267 | 2.54 | 1.91 | 33 / 26 |
| Second Charter of Henry III 1217 | 866 | 1.51 | 1.16 | 18 / 11 |
| Third Charter of Henry III 1225 | 368 | 0.54 | 0.82 | 2 / 3 |

Whole book: 1874 text 204,351 words; 1881 text 202,557 (0.81 word events per 100); 1870 text 192,765 (0.90).

The word-level differences (difflib on lower-cased M6 tokens) are in `results/stubbs_1874_drift.json`, `sections.<name>.vs_<year>.diffs`.

## Method

`beale/stubbs1874_compare.py`: M8.40's text builder (running heads dropped, line-end hyphens joined); M8.47's section anchors with the English headings loosened for this OCR's small capitals ('Grear Caarter or LIBERTIES', 'Suconp CHARTER or Henry IIL'); M8.47's drift measure (`edition_drift.align_pair`, word events per 100 words) and difflib on tokens. Inputs: `data/raw/stubbs_early/row5/selectedcharters0002will_djvu.txt` (1,384,554 bytes, md5 44a76e69282041a3cc535d4212cdd0e7), M8.47's `data/derived/stubbs_early/texts/1881.txt`, M8.48's `data/derived/stubbs_1870/texts/onb.txt`.

This is a comparison, not a test against the ciphers: no threshold, control or band. It decides only whether the 2nd-edition text needs its own scan.
