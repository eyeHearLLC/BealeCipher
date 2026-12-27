# M8.72 (H290): the 1795 and 1845 Psalter PDFs as key texts

Status: done (2026-12-08). No candidate at or above a frozen threshold in either PDF. Thresholds frozen in commits 1795 c4d6692, 1845 c4d6692.

## Bottom line

- **1795 PDF**: no cell reaches a frozen threshold. Bands if nothing crosses, per cipher and rule: B3 (words, sliding: too weak to decide, restart at a psalm: too weak to decide, half-verse initials, sliding: evidence against, verse initials, sliding: evidence against); B1 (words, sliding: too weak to decide, restart at a psalm: too weak to decide); B1_part2 (words, sliding: too weak to decide, restart at a psalm: too weak to decide); B1_in_key (verse initials, sliding: too weak to decide).
- **1845 PDF**: no cell reaches a frozen threshold. Bands if nothing crosses, per cipher and rule: B3 (words, sliding: too weak to decide, restart at a psalm: too weak to decide, half-verse initials, sliding: evidence against, verse initials, sliding: evidence against); B1 (words, sliding: too weak to decide, restart at a psalm: too weak to decide); B1_part2 (words, sliding: too weak to decide, restart at a psalm: too weak to decide); B1_in_key (verse initials, sliding: too weak to decide).

## Question

Are B1, B1 part 2 or B3 numbered on the Psalter of the 1795 or the 1845 American Book of Common Prayer, as scanned (two printings, of the 1789 text, from the scanned PDFs)? M8.65 part B scanned the 1928 wording with the footnotes of earlier wordings dropped; these are real printings of the Psalter, one of them in the long-s type of Beale's day. The pass is M8.65 part B's, unchanged (`beale/m865_psalter.py`): the same four streams (words, verse initials, half-verse initials; words at hyphenated word = 1 and = 2), the same sliding start and psalm restart rules, the same targets, null, thresholds recipe and control design. Only the text and the noise of the planted controls differ.

## The texts

Both PDFs are scans (one page image each) with an embedded text layer. The 1795 layer is uncorrected OCR with the long s read as f and two columns read out of order, so it was not used. Each page image was read by tesseract 5.5.5 twice (`--psm 3`): as stored, and after flattening uneven lighting and stretching contrast (`beale/m872_norm.py`); per page the reading with the larger share of words found in a vocabulary was kept (an internal quality measure; no cipher score is involved). The Selections of Psalms and Holy-day portions that precede the Psalter are left out. Furniture (running heads, signatures, catchwords, psalm headings with their Latin titles) is dropped; a numeral at a line start that fits the verse counter starts a verse and is dropped; in the 1795 text the long s read as f (and th read for sh) is repaired from a vocabulary (the 1928 Psalter's words with their counts, and the system word list). The half-verse mark is put after the first `;` or `:` that leaves three words on each side (the printings carry no mark). Code: `beale/m872_extract.py`, `m872_images.py`, `m872_ocr.sh`, `m872_ocr2.sh`, `m872_text.py`.

| Measure | 1795 PDF | 1845 PDF |
|---|---|---|
| PDF pages (Psalter pages used) | 74 (63) | 212 (182) |
| OCR variant kept per page (flattened / raw image) | 52 / 11 | 152 / 30 |
| Psalm headings found (of 150) | 140 | 150 |
| Verses found (1928 text: 2,508) | 2,452 | 2,429 |
| Words, hyphenated word = 1 (1928 text: 44,625) | 45,005 | 44,797 |
| Words found in the 1928 text, aligned (word match) | 91.9% | 95.4% |
| Word-count events per word (insert + delete) | 0.0393 | 0.0186 |
| Wrong initials among substituted words, per word | 0.0308 | 0.0133 |
| Words not in the vocabulary (OCR garble) | 4.2% | 2.3% |

The match and noise rows come from a global alignment of each text with the 1928 Psalter (difflib). They are upper bounds on the OCR noise: the 1928 wording differs from the 1789 text too. Runs of 30 or more unmatched words are gaps, not noise, and are reported apart.

- 1795: 60 OCR words against 0 of the 1928 text at OCR word 2,905; headings found 140 of 150 psalms (a psalm whose heading is not read is merged with the one before it, which removes one restart hypothesis).
- 1845: 62 OCR words against 0 of the 1928 text at OCR word 2,890; headings found 150 of 150 psalms (a psalm whose heading is not read is merged with the one before it, which removes one restart hypothesis).

## Design

One family per PDF at family-wise alpha 0.01, split over five statistic groups (word, verse, half, restart, gain) as in M8.65 part B. Null: fresh shuffles of each target on each stream (150 per word stream and target, 1,200 for verse initials, 500 for half-verse). Key length: the stream's own length. Targets: B3, B1, B1 numbers <= 1312, B1 part 2 (`B1[206:]`; `B1[207:]` decodes as B1 part 2 less a letter and is not scanned separately).

**Planted controls, shaped on the measured noise.** English plaintext, homophones weighted like the target, numbered Beale's way (5 slips in 81 ten-word intervals), planted in the stream itself. The noisy arm then re-noises the word stream with the measured rates of that PDF: word-count events (insert and delete) per word and wrong-initial substitutions per word, from the alignment above. This is conservative: the text is already noisy, so it is noised twice, and the 1928-wording drift is counted as noise. Found: the best start within 12 words (3 units for verse and half-verse) of the true start at or above the threshold, or the top-3 refinement gain; restart: z at the psalm's first word at or above the restart threshold. Bands: closed >= 0.80, evidence against 0.50-0.80, too weak below 0.50.

## Pre-registration

- **1795** (frozen 2026-12-08 13:15:00): word **7.0**; verse **4.903**; half **4.794**; restart **5.201**; refinement gain **2.231** (B3), **1.913** (B1 part 2). Noise used by the controls: 0.03997 sidebar-equivalent events per word (m865's field; the separate event and wrong-initial rates are in `data/derived/psalter_pdfs/run1795/run.log`). Family starts {'word': 344314, 'restart': 1120, 'verse': 2631, 'half': 5021}.
- **1845** (frozen 2026-12-08 13:17:03): word **7.0**; verse **4.886**; half **5.091**; restart **5.14**; refinement gain **2.231** (B3), **1.913** (B1 part 2). Noise used by the controls: 0.01911 sidebar-equivalent events per word (m865's field; the separate event and wrong-initial rates are in `data/derived/psalter_pdfs/run1845/run.log`). Family starts {'word': 342762, 'restart': 1200, 'verse': 2585, 'half': 6201}.

Frozen files: `data/derived/psalter_pdfs/run<year>/frozen.json` (untracked folder; committed with `git add -f`). The real pass refuses to run without the FREEZE_COMMIT mark.

| PDF | Rule | Target | found / trials | Power (Wilson 95%) | Band if nothing crosses |
|---|---|---|---|---|---|
| 1795 | words, sliding | B3 | 2/40 | 0.05 (0.01-0.17) | too weak to decide |
| 1795 | words, sliding | B1 | 0/40 | 0.00 (0.00-0.09) | too weak to decide |
| 1795 | words, sliding | B1_part2 | 1/40 | 0.03 (0.00-0.13) | too weak to decide |
| 1795 | restart at a psalm | B3 | 1/40 | 0.03 (0.00-0.13) | too weak to decide |
| 1795 | restart at a psalm | B1 | 0/40 | 0.00 (0.00-0.09) | too weak to decide |
| 1795 | restart at a psalm | B1_part2 | 0/40 | 0.00 (0.00-0.09) | too weak to decide |
| 1795 | half-verse initials, sliding | B3 | 21/40 | 0.53 (0.38-0.67) | evidence against |
| 1795 | verse initials, sliding | B3 | 25/40 | 0.62 (0.47-0.76) | evidence against |
| 1795 | verse initials, sliding | B1_in_key | 19/40 | 0.47 (0.33-0.62) | too weak to decide |
| 1845 | words, sliding | B3 | 8/40 | 0.20 (0.10-0.35) | too weak to decide |
| 1845 | words, sliding | B1 | 0/40 | 0.00 (0.00-0.09) | too weak to decide |
| 1845 | words, sliding | B1_part2 | 0/40 | 0.00 (0.00-0.09) | too weak to decide |
| 1845 | restart at a psalm | B3 | 4/40 | 0.10 (0.04-0.23) | too weak to decide |
| 1845 | restart at a psalm | B1 | 0/40 | 0.00 (0.00-0.09) | too weak to decide |
| 1845 | restart at a psalm | B1_part2 | 0/40 | 0.00 (0.00-0.09) | too weak to decide |
| 1845 | half-verse initials, sliding | B3 | 21/40 | 0.53 (0.38-0.67) | evidence against |
| 1845 | verse initials, sliding | B3 | 23/40 | 0.57 (0.42-0.71) | evidence against |
| 1845 | verse initials, sliding | B1_in_key | 13/40 | 0.33 (0.20-0.48) | too weak to decide |

Other arms 1795 (slip without noise / exact): hs1|exact|B1 8/8; hs1|exact|B1_part2 8/8; hs1|exact|B3 8/8; hs1|slip|B1 12/40; hs1|slip|B1_part2 17/40; hs1|slip|B3 32/40

Other arms 1845 (slip without noise / exact): hs1|exact|B1 8/8; hs1|exact|B1_part2 8/8; hs1|exact|B3 8/8; hs1|slip|B1 12/40; hs1|slip|B1_part2 16/40; hs1|slip|B3 32/40

## Result

### 1795 PDF

| Stream | Target | Largest z | Threshold | Refinement gain | Restart z (psalm) |
|---|---|---|---|---|---|
| hs1 | B3 | 4.56 | 7.0 | 1.524 | 2.65 (77) |
| hs1 | B1 | 4.33 | 7.0 | - | 3.04 (91) |
| hs1 | B1_part2 | 4.49 | 7.0 | 0.412 | 3.52 (91) |
| hs1 | B1_in_key | 4.41 | 7.0 | - | 3.06 (91) |
| hs2 | B3 | 4.81 | 7.0 | 0.626 | 3.04 (60) |
| hs2 | B1 | 4.71 | 7.0 | - | 2.76 (69) |
| hs2 | B1_part2 | 4.14 | 7.0 | 0.512 | 2.82 (125) |
| hs2 | B1_in_key | 4.81 | 7.0 | - | 2.82 (69) |
| verse | B3 | 3.25 | 4.903 | - | - |
| verse | B1_in_key | 3.37 | 4.903 | - | - |
| half | B3 | 3.65 | 4.794 | - | - |
| half | B1 | 2.70 | 4.794 | - | - |
| half | B1_part2 | 2.72 | 4.794 | - | - |
| half | B1_in_key | 3.10 | 4.794 | - | - |

Nothing reaches a threshold.

### 1845 PDF

| Stream | Target | Largest z | Threshold | Refinement gain | Restart z (psalm) |
|---|---|---|---|---|---|
| hs1 | B3 | 4.51 | 7.0 | 1.005 | 2.31 (40) |
| hs1 | B1 | 4.66 | 7.0 | - | 2.67 (74) |
| hs1 | B1_part2 | 4.04 | 7.0 | 0.393 | 2.23 (103) |
| hs1 | B1_in_key | 4.67 | 7.0 | - | 2.70 (74) |
| hs2 | B3 | 4.20 | 7.0 | 1.052 | 2.59 (65) |
| hs2 | B1 | 4.79 | 7.0 | - | 3.27 (74) |
| hs2 | B1_part2 | 4.25 | 7.0 | 1.134 | 2.68 (74) |
| hs2 | B1_in_key | 5.01 | 7.0 | - | 3.44 (74) |
| verse | B3 | 3.49 | 4.886 | - | - |
| verse | B1_in_key | 3.20 | 4.886 | - | - |
| half | B3 | 3.78 | 5.091 | - | - |
| half | B1 | 3.25 | 5.091 | - | - |
| half | B1_part2 | 2.44 | 5.091 | - | - |
| half | B1_in_key | 3.58 | 5.091 | - | - |

Nothing reaches a threshold.

## Limits

- The key text is an OCR reading of a scan; the controls carry the measured noise, but a key numbered on a different printing of the 1789 text (other typesetting, other page breaks) is not the same text, and the Selections and Holy-day portions are not scanned.
- The half-verse mark is derived (first `;` or `:` with three words each side), not printed; the verse stream's boundaries are read from the numerals, with the verse counter as guard.
- Verse-line counts restarting at a psalm, and the metrical Psalters (Tate and Brady, Sternhold and Hopkins), are not covered.
- A band here is for these two printings and the rules above only; a null does not close a Psalter key in general.

