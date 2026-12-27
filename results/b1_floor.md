Status: done (2026-12-07 20:33). Post hoc re-count of stored control trials of two frozen passes; floors frozen 2026-12-07 20:33:33 EST (commit adaea87), before any power was tabulated at a floor other than the frozen threshold.

# M8.61 (H279): B1 (whole) bands of M8.36b and M8.37 at a floor above the null's own maximum

## Bottom line

- **Both passes' B1 control power reproduces from the stored trials** (M8.36b: True; M8.37: True).
- **M8.36b:** floors 6.045 (frozen), 6.404 (shuffled maximum), 6.50 (decision floor); the real B1 (whole) pass has maximum 5.757 over 748 units and 0, 0, 0 units at or above the three floors.
- **M8.37:** floors 6.996 (frozen), 7.223 (shuffled maximum), 7.25 (decision floor); the real B1 (whole) pass has maximum 5.682 over 3,270 units and 0, 0, 0 units at or above the three floors.
- **M8.36b bands at the decision floor 6.50:** none moves. At the shuffled maximum: none moves.
- **M8.37 bands at the decision floor 7.25:** none moves. At the shuffled maximum: none moves. The slip-arm band for a key numbered on a hand-keyed copy does not move.
- **Cells within 0.1 of the 0.50 boundary (or 0.05 of 0.80) at the decision floor, where a few trials decide the band:** M8.37 W005 67/114 = 0.59; M8.37 W006 7/15 = 0.47; M8.37 W007 45/102 = 0.44; M8.37 W016 4/9 = 0.44; M8.37 W023 30/52 = 0.58; M8.37 W024 6/12 = 0.50.
- **No band changes by itself:** this is a post hoc re-count; the coordinator re-bands the ledger (see What the coordinator must change).

## Question

M8.60 found one shuffled copy of B1 (whole) crossing the frozen matcher threshold in M8.36b (6.404 against 6.045) and in M8.37 (7.223 against 6.996). The control power behind those passes' B1 bands was counted at a threshold chance can reach. What are the B1 (whole) bands at a floor above the null's own maximum?

## Design

Each stored planted-key trial records the rz of the best candidate of the scan unit that recovered the plaintext (`rz_key`). A trial is found at a floor if `rz_key` is at or above it. Control power is counted over the same trials, arms and pooling as the pass's own `power_tables`, with that pass's own band rule; only B1's matcher threshold changes. M8.36b's `power_tables` is called with its `threshold` function replaced in this process (as M8.44's `tm_override` does); M8.37's takes the threshold table as an argument. The unchanged call reproduces each pass's published figures (Reproduction). B1 part 1 = `B1[:206]`, part 2 = `B1[206:]`; this check is B1 (whole) only; the key length of Beale's Declaration is 1312 and plays no part in the matcher (it uses B1's own largest number, 2,906).

## Pre-registration (frozen 2026-12-07 20:33:33 EST, before any power was tabulated at a floor other than the frozen threshold)

- **Post hoc, recorded as one.** M8.36b and M8.37 froze their matcher thresholds and scanned the real ciphers; M8.60 then found one shuffled B1 (whole) crossing each frozen threshold. This check (H279, M8.61, registered 2026-12-07) re-counts the stored control trials at higher floors. It changes no band by itself; the coordinator re-bands the ledger.
- **Data.** The stored control trials of each pass for B1 (whole), listed under Inventory; no new scan, no real cipher rescored, no download.
- **Floors.** Floor a: the pass's frozen threshold (reproduction). Floor b: the highest unit score of M8.60's shuffled copy of B1 (whole) in that pass (read from results/shuffle_check.json). Floor c, the decision floor: the pooled null maximum is the larger of (i) the highest rz over every candidate of the pass's stored synthetic null for B1 and (ii) floor b, both draws of the same null (ciphers no key can fit, scanned by the same matcher); floor c is the smallest multiple of 0.25 strictly above it. The shuffled maximum is above the stored null's, so the pooled maximum is floor b and floor c lies above it. Ladder (descriptive only, no decision rests on it): 6.5, 7.0, 7.5, 8.0.

| Pass | Frozen threshold (a) | Stored null maximum | Shuffled maximum, M8.60 (b) | Pooled null maximum | Decision floor (c) | Real B1 maximum (M8.60) |
|---|---|---|---|---|---|---|
| M8.36b | 6.045 | 4.877 | 6.404 | 6.404 | 6.50 | 5.757 |
| M8.37 | 6.996 | 5.395 | 7.223 | 7.223 | 7.25 | 5.682 |

- **Cells.** Per pass: floors a, b, c and the ladder; M8.36b per group (Staples, Devotional, Niles' Weekly Register, Virginia statutes, Western travel, Southern Historical Society Papers) plus all items pooled; M8.37 per row (W005, W006, W007, W016, W021, W023, W024, W025, W026), the matcher's pooled cell, and the slip-arm band for a key numbered on a hand-keyed copy. Control power = found / trials with Wilson 95% intervals, found = the stored rz of the planted key's best candidate at or above the floor, over the same trials, arms and pooling each pass used.
- **Band rule.** Each pass's own rule, unchanged (imported): M8.36b `band` (closed needs power >= 0.80 and the group's measured event rate <= 1.25%; evidence against 0.50-0.80, or >= 0.80 at a higher rate; too weak to decide below 0.50; unmeasured rate: too weak to decide). M8.37 `power_tables` / `final_band` / `copy_band` with its frozen scan plan and statistic rule (the row takes the matcher where its power is higher than the exact count's). This is the C table of results/acceptance_rule.md (closed 0.80 or more, evidence against 0.50-0.80, too weak to decide below 0.50) plus each pass's own closure conditions. A band 'moves' if it differs from the published one; the decision is the band at floor c, floor b is reported beside it. The Wilson interval is reported; the band uses the point estimate, as the passes do.
- **Real pass.** The real B1 (whole) pass of each is read from its stored scan records (M8.60's `real_stats`); a unit at or above a floor would be a candidate to run through the acceptance rule. No real cipher is rescored.
- **What is not a result.** The floors are not calibrated thresholds: floor c is the first multiple of 0.25 above everything the stored nulls and the one shuffle gave, chosen before any power at it was seen (as M8.44 used round values above its shuffled and real maxima). The ladder is a sensitivity table.

## Inventory: the stored control trials for B1 (whole)

**M8.36b** (`data/derived/period_targets_ocr/controls.part*.jsonl`; files and records: controls.part0.jsonl 174; controls.part1.jsonl 94; controls.part1r.jsonl 87; 4 duplicate record(s) dropped, first kept as the pass did). B1 records: 117 over 76 texts; trials 132 natural + 304 synthetic = 436. Fields per trial: acc, ref, rz_key, rz_top, seg_rate, top_is_key; key rz recorded in 387 trials, absent in 49. Slips: Beale-style slips, 5 in 81 ten-word intervals (DOI_SLIP_RATE = 5/81), as M8.36b's controls. Power per text uses its natural arm where it has 3 or more trials, else its synthetic arm (so the pooled count is 304 trials).

| Group | Texts | Natural trials | Synthetic trials | Texts with 3+ natural | Measured event rate (first pass) |
|---|---|---|---|---|---|
| Staples | 19 | 44 | 76 | 11 | 2.12% |
| Devotional | 8 | 20 | 32 | 5 | 2.37% |
| Niles' Weekly Register | 11 | 28 | 44 | 7 | 1.46% |
| Virginia statutes | 19 | 32 | 76 | 8 | 1.62% |
| Western travel | 6 | 8 | 24 | 2 | 4.22% |
| Southern Historical Society Papers | 13 | 0 | 52 | 0 | unmeasured |

**M8.37** (`data/derived/period_web_scan/ocontrols.part*.jsonl` for the four OCR rows, `ocontrols.keyed.part*.jsonl` for the five hand-keyed rows; ocontrols.keyed.part0.jsonl 693; ocontrols.keyed.part1.jsonl 693; ocontrols.part0.jsonl 180; ocontrols.part1.jsonl 198; 0 duplicate(s) dropped). B1 records: 588 over 234 texts; trials natural 116, synthetic 240, drift 226, slip 226. Fields: acc, ref, rz_key, rz_top, seg_rate, top_is_key; key rz recorded in 774, absent in 34. Slips: Beale-style slips at DOI_SLIP_RATE = 5/81 in every arm; drift arm adds edition drift at 0.033 events per 10 words (M825_DRIFT10); synthetic arm re-noises at the text's measured OCR rates.

| Row | Kind | Texts with a B1 record | Trials by arm | Texts in row | Texts with a measured rate | Pooled event rate |
|---|---|---|---|---|---|---|
| W005 | OCR | 38 | natural 18, synthetic 114 | 38 | 17 | 1.14% |
| W006 | OCR | 5 | natural 6, synthetic 15 | 5 | 5 | 2.34% |
| W007 | OCR | 34 | natural 9, synthetic 102 | 34 | 16 | 1.32% |
| W016 | OCR | 3 | natural 3, synthetic 9 | 3 | 2 | 1.08% |
| W021 | hand-keyed | 138 | natural 0, drift 138, slip 138 | 1375 | 0 | unmeasured |
| W023 | hand-keyed | 13 | natural 44, drift 52, slip 52 | 13 | 12 | 3.21% |
| W024 | hand-keyed | 1 | natural 12, drift 12, slip 12 | 1 | 1 | 0.82% |
| W025 | hand-keyed | 1 | natural 12, drift 12, slip 12 | 1 | 1 | 0.82% |
| W026 | hand-keyed | 1 | natural 12, drift 12, slip 12 | 1 | 1 | 0.64% |

The stored trials answer the question: every trial stores `rz_key`, so power at any higher floor is an exact recount, not an estimate. They cannot say where the threshold should be (that needs a larger null), only what power the same trials give at a given floor.

## Reproduction (floor a, the frozen threshold)

M8.36b, B1 threshold 6.045: found / trials per group and band, recomputed against the published `results/period_targets_ocr.json` (every group matches). The published report gives all 76 texts pooled as 113/304 = 0.37 (0.32-0.43).

| Group | Recomputed found / trials | Power (95%) | Band | Published |
|---|---|---|---|---|
| Staples | 31/76 | 0.41 (0.30-0.52) | too weak to decide | 31/76 too weak to decide |
| Devotional | 5/32 | 0.16 (0.07-0.32) | too weak to decide | 5/32 too weak to decide |
| Niles' Weekly Register | 30/44 | 0.68 (0.53-0.80) | evidence against | 30/44 evidence against |
| Virginia statutes | 21/76 | 0.28 (0.19-0.39) | too weak to decide | 21/76 too weak to decide |
| Western travel | 2/24 | 0.08 (0.02-0.26) | too weak to decide | 2/24 too weak to decide |
| Southern Historical Society Papers | 24/52 | 0.46 (0.33-0.59) | too weak to decide (rate unmeasured) | 24/52 too weak to decide (rate unmeasured) |
| All 76 texts (pooled; no band) | 113/304 | 0.37 (0.32-0.43) | - | 113/304 - |

M8.37, matcher B1 threshold 6.996: row band, power and statistic from `final_band` / `copy_band` on the recomputed table against the same functions on the frozen table (every row matches); the published report's band table gives the same bands (checked by eye against `results/period_web.md`).

| Row | Statistic | Matcher found / trials | Power (95%) | Band | Slip-arm band (key numbered on this copy) | Published band |
|---|---|---|---|---|---|---|
| W005 | OCR-tolerant matcher | 69/114 | 0.60 | evidence against | - | evidence against |
| W006 | OCR-tolerant matcher | 7/15 | 0.47 | too weak to decide | - | too weak to decide |
| W007 | OCR-tolerant matcher | 48/102 | 0.47 | too weak to decide | - | too weak to decide |
| W016 | OCR-tolerant matcher | 4/9 | 0.44 | too weak to decide | - | too weak to decide |
| W021 | OCR-tolerant matcher | 99/138 | 0.72 | evidence against | closed | evidence against |
| W023 | OCR-tolerant matcher | 33/52 | 0.64 | evidence against | evidence against | evidence against |
| W024 | OCR-tolerant matcher | 7/12 | 0.58 | evidence against | evidence against | evidence against |
| W025 | OCR-tolerant matcher | 9/12 | 0.75 | evidence against | closed | evidence against |
| W026 | OCR-tolerant matcher | 9/12 | 0.75 | evidence against | closed | evidence against |

M8.37's pooled matcher cell for B1: 285/466 = 0.61 (recomputed) against 285/466 (frozen).

## Result: power and band at each floor

### M8.36b (period_targets_ocr), B1 (whole), hs1

Found / trials = power (Wilson 95%) and band, by group; the pass's rule: closed needs power 0.80 or more and a measured rate of 1.25% or less.

| Group | a: 6.045 | b: 6.404 | c: 6.50 | 6.5 | 7.0 | 7.5 | 8.0 | Moves at c |
|---|---|---|---|---|---|---|---|---|
| Staples | 31/76 = 0.41 (0.30-0.52) too weak to decide | 30/76 = 0.40 (0.29-0.51) too weak to decide | 26/76 = 0.34 (0.24-0.45) too weak to decide | 26/76 = 0.34 (0.24-0.45) too weak to decide | 20/76 = 0.26 (0.18-0.37) too weak to decide | 14/76 = 0.18 (0.11-0.29) too weak to decide | 11/76 = 0.14 (0.08-0.24) too weak to decide | no |
| Devotional | 5/32 = 0.16 (0.07-0.32) too weak to decide | 2/32 = 0.06 (0.02-0.20) too weak to decide | 2/32 = 0.06 (0.02-0.20) too weak to decide | 2/32 = 0.06 (0.02-0.20) too weak to decide | 2/32 = 0.06 (0.02-0.20) too weak to decide | 2/32 = 0.06 (0.02-0.20) too weak to decide | 2/32 = 0.06 (0.02-0.20) too weak to decide | no |
| Niles' Weekly Register | 30/44 = 0.68 (0.53-0.80) evidence against | 29/44 = 0.66 (0.51-0.78) evidence against | 29/44 = 0.66 (0.51-0.78) evidence against | 29/44 = 0.66 (0.51-0.78) evidence against | 28/44 = 0.64 (0.49-0.76) evidence against | 24/44 = 0.55 (0.40-0.68) evidence against | 19/44 = 0.43 (0.30-0.58) too weak to decide | no |
| Virginia statutes | 21/76 = 0.28 (0.19-0.39) too weak to decide | 19/76 = 0.25 (0.17-0.36) too weak to decide | 19/76 = 0.25 (0.17-0.36) too weak to decide | 19/76 = 0.25 (0.17-0.36) too weak to decide | 17/76 = 0.22 (0.14-0.33) too weak to decide | 11/76 = 0.14 (0.08-0.24) too weak to decide | 8/76 = 0.10 (0.05-0.19) too weak to decide | no |
| Western travel | 2/24 = 0.08 (0.02-0.26) too weak to decide | 2/24 = 0.08 (0.02-0.26) too weak to decide | 2/24 = 0.08 (0.02-0.26) too weak to decide | 2/24 = 0.08 (0.02-0.26) too weak to decide | 1/24 = 0.04 (0.01-0.20) too weak to decide | 1/24 = 0.04 (0.01-0.20) too weak to decide | 1/24 = 0.04 (0.01-0.20) too weak to decide | no |
| Southern Historical Society Papers | 24/52 = 0.46 (0.33-0.59) too weak to decide (rate unmeasured) | 22/52 = 0.42 (0.30-0.56) too weak to decide (rate unmeasured) | 20/52 = 0.39 (0.27-0.52) too weak to decide (rate unmeasured) | 20/52 = 0.39 (0.27-0.52) too weak to decide (rate unmeasured) | 14/52 = 0.27 (0.17-0.40) too weak to decide (rate unmeasured) | 11/52 = 0.21 (0.12-0.34) too weak to decide (rate unmeasured) | 7/52 = 0.14 (0.07-0.25) too weak to decide (rate unmeasured) | no |
| All 76 texts (pooled; no band) | 113/304 = 0.37 (0.32-0.43) | 104/304 = 0.34 (0.29-0.40) | 98/304 = 0.32 (0.27-0.38) | 98/304 = 0.32 (0.27-0.38) | 82/304 = 0.27 (0.22-0.32) | 63/304 = 0.21 (0.17-0.26) | 48/304 = 0.16 (0.12-0.20) | - |

### M8.37 (period_web), B1 (whole), hs1

Row power is the matcher's main cell (found / trials, Wilson 95%); the band follows the row's statistic by the pass's rule (closed also needs the row's measured rate at 1.25% or less on at least 80% of its words, so no OCR row can close). The last column is the band for a key numbered on this very hand-keyed copy.

| Row | a: 6.996 | b: 7.223 | c: 7.25 | 6.5 | 7.0 | 7.5 | 8.0 | Moves at c |
|---|---|---|---|---|---|---|---|---|
| W005 | 69/114 = 0.60 (0.51-0.69) evidence against | 67/114 = 0.59 (0.50-0.67) evidence against | 67/114 = 0.59 (0.50-0.67) evidence against | 77/114 = 0.68 (0.58-0.75) evidence against | 69/114 = 0.60 (0.51-0.69) evidence against | 62/114 = 0.54 (0.45-0.63) evidence against | 51/114 = 0.45 (0.36-0.54) too weak to decide | no |
| W006 | 7/15 = 0.47 (0.25-0.70) too weak to decide | 7/15 = 0.47 (0.25-0.70) too weak to decide | 7/15 = 0.47 (0.25-0.70) too weak to decide | 7/15 = 0.47 (0.25-0.70) too weak to decide | 7/15 = 0.47 (0.25-0.70) too weak to decide | 7/15 = 0.47 (0.25-0.70) too weak to decide | 5/15 = 0.33 (0.15-0.58) too weak to decide | no |
| W007 | 48/102 = 0.47 (0.38-0.57) too weak to decide | 45/102 = 0.44 (0.35-0.54) too weak to decide | 45/102 = 0.44 (0.35-0.54) too weak to decide | 56/102 = 0.55 (0.45-0.64) evidence against | 48/102 = 0.47 (0.38-0.57) too weak to decide | 40/102 = 0.39 (0.30-0.49) too weak to decide | 30/102 = 0.29 (0.21-0.39) too weak to decide | no |
| W016 | 4/9 = 0.44 (0.19-0.73) too weak to decide | 4/9 = 0.44 (0.19-0.73) too weak to decide | 4/9 = 0.44 (0.19-0.73) too weak to decide | 4/9 = 0.44 (0.19-0.73) too weak to decide | 4/9 = 0.44 (0.19-0.73) too weak to decide | 2/9 = 0.22 (0.06-0.55) too weak to decide | 2/9 = 0.22 (0.06-0.55) too weak to decide | no |
| W021 | 99/138 = 0.72 (0.64-0.79) evidence against | 98/138 = 0.71 (0.63-0.78) evidence against | 98/138 = 0.71 (0.63-0.78) evidence against | 105/138 = 0.76 (0.68-0.82) evidence against | 99/138 = 0.72 (0.64-0.79) evidence against | 97/138 = 0.70 (0.62-0.77) evidence against | 91/138 = 0.66 (0.58-0.73) evidence against | no |
| W023 | 33/52 = 0.64 (0.50-0.75) evidence against | 31/52 = 0.60 (0.46-0.72) evidence against | 30/52 = 0.58 (0.44-0.70) evidence against | 34/52 = 0.65 (0.52-0.77) evidence against | 32/52 = 0.61 (0.48-0.73) evidence against | 27/52 = 0.52 (0.39-0.65) evidence against | 24/52 = 0.46 (0.33-0.59) too weak to decide | no |
| W024 | 7/12 = 0.58 (0.32-0.81) evidence against | 6/12 = 0.50 (0.25-0.75) evidence against | 6/12 = 0.50 (0.25-0.75) evidence against | 8/12 = 0.67 (0.39-0.86) evidence against | 7/12 = 0.58 (0.32-0.81) evidence against | 5/12 = 0.42 (0.19-0.68) too weak to decide | 5/12 = 0.42 (0.19-0.68) too weak to decide | no |
| W025 | 9/12 = 0.75 (0.47-0.91) evidence against | 8/12 = 0.67 (0.39-0.86) evidence against | 8/12 = 0.67 (0.39-0.86) evidence against | 10/12 = 0.83 (0.55-0.95) closed | 9/12 = 0.75 (0.47-0.91) evidence against | 8/12 = 0.67 (0.39-0.86) evidence against | 8/12 = 0.67 (0.39-0.86) evidence against | no |
| W026 | 9/12 = 0.75 (0.47-0.91) evidence against | 9/12 = 0.75 (0.47-0.91) evidence against | 9/12 = 0.75 (0.47-0.91) evidence against | 10/12 = 0.83 (0.55-0.95) closed | 9/12 = 0.75 (0.47-0.91) evidence against | 7/12 = 0.58 (0.32-0.81) evidence against | 6/12 = 0.50 (0.25-0.75) evidence against | no |

Slip-arm band (key numbered on this hand-keyed copy; the OCR rows have none) at a, b, c:

| Row | a | b | c |
|---|---|---|---|
| W021 | closed | closed | closed |
| W023 | evidence against | evidence against | evidence against |
| W024 | evidence against | evidence against | evidence against |
| W025 | closed | closed | closed |
| W026 | closed | closed | closed |

Matcher pooled over rows (no band): a: 285/466 = 0.61 (0.57-0.66); b: 275/466 = 0.59 (0.55-0.63); c: 274/466 = 0.59 (0.54-0.63); L6.5: 311/466 = 0.67 (0.62-0.71); L7.0: 284/466 = 0.61 (0.56-0.65); L7.5: 255/466 = 0.55 (0.50-0.59); L8.0: 222/466 = 0.48 (0.43-0.52).

### The real B1 (whole) pass at each floor

| Pass | Units | Real maximum rz (where) | Units at or above a / b / c |
|---|---|---|---|
| M8.36b | 748 | 5.757 (T017, unit 2) | 0 / 0 / 0 |
| M8.37 | 3,270 | 5.682 (W021.D_026_064, unit 0) | 0 / 0 / 0 |

No candidate is created by raising a floor; the real pass had none at the frozen threshold and has none at any higher one.

## Bands

Post hoc; nothing is re-banded here. At the decision floor c the bands that differ from the published ones are:

- None.

## Deviations

None after the freeze.

Module edited after the freeze commit (report wording only: the boundary bullet and the ladder note; no floor, cell or rule changed; `frozen.json`'s `module_sha256` is the module at the freeze commit). Notes (not deviations): ladder values below a pass's frozen threshold (6.5 for M8.37) lie below it, so their power is higher than at floor a and is shown only for the shape of the curve; the floors for c were set by the rule in the Pre-registration, which fixes the 0.25 step and rounds strictly above the pooled maximum; the ladder is descriptive. M8.36b's `power_tables` is run with its `threshold` function replaced in memory only (module and files unchanged), the same device as M8.44's override.

## What the coordinator must change

- No band at the decision floor differs from the published one, so no ledger band changes; record that the B1 (whole) bands of M8.36b and M8.37 hold at a floor above the null's own maximum (with the power and intervals here), and that the thresholds themselves are still the frozen ones.

## What would change the verdict

A larger null (more synthetic ciphers, or several shuffles) would replace the one-shuffle floor with a fitted one; floor c is a round value above one draw, so a second shuffle could cross it. The control trials are few per row in M8.37 (see the inventory), so the intervals are wide and a band near a boundary can sit on either side of it. A candidate at or above a floor in a rescored real pass would go through the acceptance rule in full.

## Coverage and limits

B1 (whole) only; the two matcher passes only (the exact-count families of M8.37 are not touched); the trials as stored (their arms, texts and slip rates are those of each pass, listed in the inventory). The floors are one shuffle's maximum, the stored nulls' maxima and a 0.25 step, not a fitted threshold. Power at a floor says what the same planted keys give; it says nothing about keys the controls do not resemble.

## Files

- Code: `beale/m861_b1_floor.py` (`inventory`, `reproduce`, `freeze`, `tabulate`, `report`).
- `results/b1_floor.json`; `data/derived/b1_floor/` (untracked except `frozen.json`): `inventory.json`, `reproduce.json`, `tabulate.json`, `frozen.json`, `run.log`.
