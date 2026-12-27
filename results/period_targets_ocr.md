Status: done (2026-12-06 02:53). The 76 texts scanned with the OCR-tolerant matcher for B3, B1 part 2 and B1; no unit candidate at or above a frozen threshold. Thresholds frozen in commit 9245e9c (2026-12-06T01:42:55-05:00).

# M8.36b (H252): the targeted period works, second pass with the OCR-tolerant matcher

## Bottom line

- **No find.** No unit candidate reaches its threshold for any cipher. The highest B3 value is rz 5.23 (T012, hs1) against 6.78.
- **B3:** control power 214/304 = 0.70 (0.65-0.75) over all items; bands: Staples evidence against; Devotional evidence against; Niles' Weekly Register evidence against; Virginia statutes evidence against; Western travel too weak to decide; Southern Historical Society Papers too weak to decide (rate unmeasured).
- **B1 part 2:** control power 3/304 = 0.01 (0.00-0.03) over all items; bands: Staples too weak to decide; Devotional too weak to decide; Niles' Weekly Register too weak to decide; Virginia statutes too weak to decide; Western travel too weak to decide; Southern Historical Society Papers too weak to decide (rate unmeasured).
- **B1 (whole):** control power 113/304 = 0.37 (0.32-0.43) over all items; bands: Staples too weak to decide; Devotional too weak to decide; Niles' Weekly Register evidence against; Virginia statutes too weak to decide; Western travel too weak to decide; Southern Historical Society Papers too weak to decide (rate unmeasured).

## Question

The first pass (`results/period_targets.md`) found nothing in these 76 uncorrected OCR texts and could decide nothing: with OCR noise at about 2 offset events per 100 words, an exact-count scan finds a slipped key 9% of the time for B3 and never for B1. Does M8.8's OCR-tolerant matcher, built for exactly this noise, find a key for B3, B1 part 2 or B1 in the same texts, and how much can it see?

## Design

- **Statistic and method**: as `beale/newspapers_scan.py` and `beale/newspapers.py`, imported unchanged. In every window of 60 starts the best exact-count start is refined (`ocr_refine_batch`: offsets that follow word splits, merges, drops and insertions, and Beale's marker slips); `rz` is the refined z standardized by the median and MAD of the candidates of its scan unit.
- **Scan unit**: 24,000 consecutive starts of one text (M8.8's calibration unit, about one newspaper issue), with the words its last key span and the refinement need; a last piece under 8,000 starts joins the unit before it.
- **Text**: the first pass's cleaned streams (Google's preface and page stamps removed, line-end hyphens joined). B3 is scanned with a hyphenated word counted as one word and as two; B1 part 2 and B1 as one.
- **Targets**: B3; B1 part 2 = `B1[206:]`; B1 whole. `B1[207:]` is B1 part 2 less its first number and is not scanned separately. The key length plays no part (the matcher uses the cipher's own largest number: 975, 2,906, 2,906).

## Pre-registration (frozen 2026-12-06 01:42:34 EST, before any real cipher was scored with this matcher)

Frozen file: `data/derived/period_targets_ocr/frozen.json` (untracked folder; its content is in `results/period_targets_ocr.json` under `frozen`).

**Seen before this design.** The first pass's real maxima on these texts were seen before this design: best exact-count z 6.09 (letters, B3) and 6.05 (words, B3) against 7.863, nothing near a threshold. The statistic, the unit, the null method and the threshold rule are M8.8's, chosen for the matcher's measured power on OCR text there (B3 power 0.85 at 2% OCR events per word), not from those values.

**Null.** newspapers_scan.synth_cipher (the target's length and number distribution, English plaintext, Beale-style slips, keyed on a pool book) scanned over a random 20% of the (item, convention, unit) triples; GPD above q99, bootstrap upper 95%, alpha = 0.01 over K. The pool is the local period corpus plus 40 books of one local Gutenberg shard (116 books, listed in the JSON), less the King James Bible, which the prayer books and *Niles'* reprint.

| Cipher | Conventions | Units in the scan | K (windows) | Null units (20%) | Null candidates | Null maximum rz | GPD point | **Threshold (upper 95%)** |
|---|---|---|---|---|---|---|---|---|
| B3 | hs1, hs2 | 1,509 | 593,586 | 302 | 105,971 | 4.86 | 5.92 | **6.78** |
| B1 part 2 | hs1 | 748 | 293,491 | 150 | 53,564 | 4.34 | 5.94 | **7.52** |
| B1 (whole) | hs1 | 748 | 293,491 | 150 | 52,425 | 4.88 | 5.28 | **6.05** |

M8.8's B3 threshold on the newspapers was rz >= 6.24 to 7.45 depending on K; these are this corpus's own.

**Controls** (Beale-style slips, 5 in 81 ten-word intervals; homophones weighted like the target's numbers; English plaintext; 4 synthetic and 4 natural trials per item and target; hyphenated = 1). Natural: the key is numbered on the clean copy the first pass aligned (another edition for most items, a second scan for four Hening volumes) and searched in the OCR unit that holds its first word. Synthetic: a clean book slice is numbered, re-noised at the item's first-pass rates (`ocr_noise`, M8.8's event mix) and spliced into one of the item's units, as M8.8's controls. Found: a candidate whose decode matches at least 25% of the planted plaintext (newspapers.KEY_ACC) has rz >= the target's threshold, in the unit that holds the key.

| Group | Measured event rate | Cipher | Found / trials = power (95% interval) | Items with a natural control | Band if nothing crosses |
|---|---|---|---|---|---|
| Staples | 2.12% | B3 | 51/76 = 0.67 (0.56-0.77) | 12 of 19 | evidence against |
| Staples | 2.12% | B1 part 2 | 0/76 = 0.00 (0.00-0.05) | 11 of 19 | too weak to decide |
| Staples | 2.12% | B1 (whole) | 31/76 = 0.41 (0.30-0.52) | 11 of 19 | too weak to decide |
| Devotional | 2.37% | B3 | 21/32 = 0.66 (0.48-0.80) | 8 of 8 | evidence against |
| Devotional | 2.37% | B1 part 2 | 0/32 = 0.00 (0.00-0.11) | 5 of 8 | too weak to decide |
| Devotional | 2.37% | B1 (whole) | 5/32 = 0.16 (0.07-0.32) | 5 of 8 | too weak to decide |
| Niles' Weekly Register | 1.46% | B3 | 35/44 = 0.80 (0.66-0.89) | 9 of 11 | evidence against |
| Niles' Weekly Register | 1.46% | B1 part 2 | 3/44 = 0.07 (0.02-0.18) | 7 of 11 | too weak to decide |
| Niles' Weekly Register | 1.46% | B1 (whole) | 30/44 = 0.68 (0.53-0.80) | 7 of 11 | evidence against |
| Virginia statutes | 1.62% | B3 | 49/76 = 0.65 (0.53-0.74) | 8 of 19 | evidence against |
| Virginia statutes | 1.62% | B1 part 2 | 0/76 = 0.00 (0.00-0.05) | 8 of 19 | too weak to decide |
| Virginia statutes | 1.62% | B1 (whole) | 21/76 = 0.28 (0.19-0.39) | 8 of 19 | too weak to decide |
| Western travel | 4.22% | B3 | 11/24 = 0.46 (0.28-0.65) | 3 of 6 | too weak to decide |
| Western travel | 4.22% | B1 part 2 | 0/24 = 0.00 (0.00-0.14) | 2 of 6 | too weak to decide |
| Western travel | 4.22% | B1 (whole) | 2/24 = 0.08 (0.02-0.26) | 2 of 6 | too weak to decide |
| Southern Historical Society Papers | unmeasured | B3 | 47/52 = 0.90 (0.79-0.96) | 0 of 13 | too weak to decide (rate unmeasured) |
| Southern Historical Society Papers | unmeasured | B1 part 2 | 0/52 = 0.00 (0.00-0.07) | 0 of 13 | too weak to decide (rate unmeasured) |
| Southern Historical Society Papers | unmeasured | B1 (whole) | 24/52 = 0.46 (0.33-0.59) | 0 of 13 | too weak to decide (rate unmeasured) |
| All 76 | mixed | B3 | 214/304 = 0.70 (0.65-0.75) | 40 of 76 | - |
| All 76 | mixed | B1 part 2 | 3/304 = 0.01 (0.00-0.03) | 33 of 76 | - |
| All 76 | mixed | B1 (whole) | 113/304 = 0.37 (0.32-0.43) | 33 of 76 | - |

By arm, all items pooled (in brackets: trials in which some candidate recovered the key, whatever its rz):

| Arm | B3 | B1 part 2 | B1 (whole) |
|---|---|---|---|
| natural | 101/160 = 0.63 (0.55-0.70) [149] | 3/132 = 0.02 (0.01-0.07) [83] | 37/132 = 0.28 (0.21-0.36) [105] |
| synthetic | 234/304 = 0.77 (0.72-0.81) [301] | 2/304 = 0.01 (0.00-0.02) [260] | 137/304 = 0.45 (0.40-0.51) [282] |

The first pass's exact-count scan, same texts and slip rate: B3 0.09, B1 0.00, B1 part 2 0.00.

**Band rule.** Per group and cipher (acceptance rule C with M8.8's rule): closed needs pooled control power >= 0.80 and the group's measured event rate <= 1.25%; power >= 0.80 with a higher rate, or power 0.50-0.80: evidence against; below 0.50: too weak to decide; a group whose rate is unmeasured (the Southern Historical Society Papers) is too weak to decide whatever its power at the assumed rate. Power per item is the natural control where the item has at least 3 natural trials, else the synthetic one. A unit candidate with rz at or above the threshold is recorded with its decode and checked on held-out halves (A2); it is not called a find here.

## Result

| Cipher | Convention | Units scanned | Highest rz | Threshold | Item, unit |
|---|---|---|---|---|---|
| B3 | hs1 | 753 | 5.23 | 6.78 | T012 `dictionaryofengl00john` (staple), unit 7 |
| B3 | hs2 | 756 | 5.176 | 6.78 | T015 `season00tho` (staple), unit 1 |
| B1 part 2 | hs1 | 748 | 4.985 | 7.52 | T080 `southernhistoric1318sout` (shsp), unit 8 |
| B1 (whole) | hs1 | 748 | 5.757 | 6.05 | T017 `notesonstateofvirg00jeff` (staple), unit 2 |

### Candidates at or above a threshold

None.

### Best candidate per cipher

- B3: rz 5.23 (z_ref 8.46, 190 slips) at word 188938 of T012 `dictionaryofengl00john`, hs1; decode `atroltsissoovasoatctkhorelssaictsoatouwasicsbackossstatwastastslockhataplthcstss`.
- B1 part 2: rz 4.985 (z_ref 7.82, 136 slips) at word 194697 of T080 `southernhistoric1318sout`, hs1; decode `onarttwoiianaitorsoatrostocotoobwaybtsttitegttotatrntiutossbtsttoosawofirtauatis`.
- B1 (whole): rz 5.757 (z_ref 8.69, 152 slips) at word 68226 of T017 `notesonstateofvirg00jeff`, hs1; decode `ocountcettooataooattatathtocetfawvaidoiltantoteipttotictthbbttaatdoptlcittowiaat`.

### Highest rz per group

| Group | B3 hs1 | B3 hs2 | B1 part 2 hs1 | B1 (whole) hs1 |
|---|---|---|---|---|
| Staples | 5.23 | 5.176 | 4.348 | 5.757 |
| Devotional | 4.226 | 4.594 | 4.096 | 5.253 |
| Niles' Weekly Register | 4.989 | 4.635 | 4.751 | 5.557 |
| Virginia statutes | 4.551 | 4.559 | 4.891 | 5.083 |
| Western travel | 4.3 | 4.515 | 4.431 | 4.642 |
| Southern Historical Society Papers | 4.873 | 5.068 | 4.985 | 5.51 |

## Bands

| Group | B3 | B1 part 2 | B1 (whole) |
|---|---|---|---|
| Staples | evidence against (0.67) | too weak to decide (0.00) | too weak to decide (0.41) |
| Devotional | evidence against (0.66) | too weak to decide (0.00) | too weak to decide (0.16) |
| Niles' Weekly Register | evidence against (0.80) | too weak to decide (0.07) | evidence against (0.68) |
| Virginia statutes | evidence against (0.65) | too weak to decide (0.00) | too weak to decide (0.28) |
| Western travel | too weak to decide (0.46) | too weak to decide (0.00) | too weak to decide (0.08) |
| Southern Historical Society Papers | too weak to decide (rate unmeasured) (0.90) | too weak to decide (rate unmeasured) (0.00) | too weak to decide (rate unmeasured) (0.46) |

The bands are the frozen ones; they apply to a cipher and group in which no candidate survives the acceptance rule.

## Deviations

None after the freeze.

Notes on the work before the freeze (not deviations): (1) the control trials ran while the nulls were still running; each stores the key candidate's rz, and found / not found was computed from those values with the thresholds once they existed. (2) A helper worker was added to finish the second half of the controls; one item (T040) was run by both workers and its first record is the one used. (3) The pool for the null and for the synthetic keys is M8.8's (`newspapers.Pool`: the local corpus and 40 books of one local shard) less the King James Bible; no other pool book was checked against the 76 texts beyond its title.

## Coverage and limits

- The 76 texts of the first pass (17.8M words), every start, one or two hyphen conventions as stated. The unit rules of the first pass (lines, sections) are not part of this pass.
- The synthetic control's noise model is M8.8's; the first pass measured the total event rate per item (often against another edition, so it includes edition differences and running heads), not the mix of event kinds.
- The natural control uses the first pass's alignments under hyphenated = 1; B3's second convention has no control of its own.
- 35 of the 76 items take a pooled rate; the Southern Historical Society Papers have no measured rate at all.

## Files

- Code: `beale/m836b_ocr_tolerant.py` (`inventory`, `null`, `controls`, `freeze`, `mark`, `scan`, `a2`, `report`); runner `beale/m836b_run.sh`.
- `results/period_targets_ocr.json`; `data/derived/period_targets_ocr/` (untracked): `inventory.json`, `null_<target>.{json,npz}`, `controls.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.
