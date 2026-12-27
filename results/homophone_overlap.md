Status: done (2026-12-05)

# Homophone overlap: holarchic's Jaccard against M7's shared numbers (M8.28, H119)

## Where we landed

**Neither conclusion is established; H119 is *too weak to decide*.** The two reports do not contradict each other, because they measure different things with very different power.

- The statistic that comes nearest to holarchic's z = -0.4 is a per-letter Jaccard against a letter-permutation null (S3b: z = -0.38 on B1 whole ~ B3). Its power to see shared numbers is 0.02 when 13 shared numbers are planted and 0.02 when 26 are planted, and it does not detect the real same-worksheet pair B2 ~ B1 part 1 (z +1.40). A z near zero from it says nothing about whether the two ciphers share numbers. holarchic's "independent homophone preferences, no shared lookup table" is therefore not evidence.
- M7's shared-number overlap (S1) holds up only marginally. On B1 part 2 ~ B3 it gives z +3.34 (104 shared against 86.4), which exceeds the frozen threshold 3.23 by 0.12; the power of S1 at the observed spike size (13 planted shared numbers) is 0.68. On B1 whole ~ B3 it does not reach threshold (z +2.76 against 3.04). The per-letter Jaccard under a shift null (S2) does not detect on any B3 pair (z +0.95 on part 2 ~ B3) and has power 0.23 at 13 planted numbers.
- A post-hoc check (D1, below) shows the S1 signal is not robust to the choice of null: if two independent encoders both keep the Declaration's letter structure and each cipher's regional preferences, a z of +3.34 on this pair has p = 0.09 (W = 25) or 0.021 (W = 50), and the known same-worksheet pair B2 ~ B1 part 1 (z +4.44) is not distinguishable from independence either (p = 0.20).
- The gap between the two published z values is explained mostly by **statistic and power**, secondly by the **split** and the **null**: see "Why the two z values differ".

What the data support: B1 part 2 and B3 share about 18 more exact numbers than the shift null predicts, a borderline excess that depends on the null; they do not show independence either. Band for "the two ciphers' homophone choices are independent": **too weak to decide** (the only statistics that stay below threshold on B1 part 2 ~ B3 have power under 0.50 at 13 planted numbers, and the one with power 0.68 does detect). Band for "they share a lookup table or key": no find, a marginal detection at the frozen threshold that disappears under the letter-preserving null.

## Question

holarchic reports that B1's and B3's homophone preferences are independent (Jaccard z = -0.4). M7 §8 reports that B1 part 2 and B3 share more exact numbers than a shift null gives (z = +3.3). Are they different because of the statistic, the null, the split or the power? Nobody had run both on the same split. Coverage: 8 pairs, 7 statistics, key length 1312 (Beale's printed numbering), each cipher as its set of distinct numbers.

## Pre-registration (frozen 2026-12-05 21:14:41 -0500, before any of the S2, S3 or S3b statistics was computed on a real pair)

What was seen before this design: M7's S1 values for B1 part 2 ~ B3 (z +3.3), B1 part 1 ~ B3, B2 ~ B3 and the same-worksheet control, and the
holarchic claim (Jaccard z -0.4). S1 was recomputed on B1 part 2 ~ B3 alone to check the copy of the code (104 shared, shift null 86.4 +- 5.3, z +3.34).
No other statistic was computed on any real pair until this section was committed.

**Statistics.** S1 (the M7 report's definition: distinct numbers restricted to 30-1000 before the shift), S1u (the same without the range restriction, which is what
`beale/m7_quick.py` and `results/M7_quick.json` actually compute: 125 shared, null 107.3 +- 5.4, z +3.29), S1p (diagnostic: the shifted set is cut to 30-1000 afterwards),
S2 (per-letter Jaccard of the number sets under Beale's printed numbering, 1..1312, mean over letters present in both; shift null +-1..20 with re-decoding), S2r (S2 on 30-1000),
S3 (the same Jaccard against a letter-label permutation null, 1,000 permutations), S3b (against a null that shuffles the letters over the 1,312 DoI positions, 300 shuffles).
holarchic's own Jaccard code is not in `data/raw/web/holarchic/`; its exact definition could not be reproduced, and these are the plausible readings.
Note on S3: a number has one letter, so the number sets of different letters are disjoint, and the permutation null is 0 except at fixed points; S3 is therefore
degenerate as a significance test and only its calibrated version (threshold from the negatives) is meaningful. S3b is the non-degenerate letter-permutation null.

**Splits (8 pairs).** B1 whole, B1 part 1 (`B1[:206]`), B1 part 2 (`B1[206:]`, 314 numbers) and `B1[207:]`, each against B3; B2 against B3 and against B1; the comparisons B2 ~ B1 part 1 (same worksheet, a positive of the real data) and B2 ~ B1 part 2.
Key length 1312. Only the sets of distinct numbers enter any statistic.

**Negatives (no sharing).** Both ciphers rebuilt from the real ones: every distinct number moved by an independent uniform jitter in [-w, w] (w = 3, 10, 25; reflected at 1 and 1312),
so the number of distinct numbers, the local density and the regional similarity are kept and exact identity is destroyed. 1,000 draws per pair and w set the threshold; 1,000 fresh draws per pair and w measure the false-positive rate. A placebo check displaces the real A by 25..80 positions either way against the real B.

**Positives (a shared homophone pool).** A negative pair plus m ~ Poisson(E) numbers of A (30-1000) copied into B, by moving B's nearest number that is not in A onto each, so the excess over chance is m.
E = 6.5, 13 (the observed spike: 104 against 91.5 at shifts 1-3 and 85.5 beyond) and 26. 500 draws per pair, w and E. The headline power is at w = 10.

**Threshold (frozen).** Per statistic and pair: the larger of the three 99th percentiles of z over the negatives at w = 3, 10, 25 (family-wise alpha = 0.01 over the statistic's own null; the 8 pairs are 8 separate tests and are not corrected across pairs, except that B1 part 2 ~ B3 is the named headline pair). Values in `data/derived/homophone_overlap/frozen.json`:

| Pair | S1 | S1u | S1p | S2 | S2r | S3 | S3b |
|---|---|---|---|---|---|---|---|
| B1~B3 | 3.04 | 3.03 | 1.69 | 3.15 | 3.30 | 18.83 | 1.48 |
| B1_part1~B3 | 3.13 | 3.11 | 1.79 | 3.36 | 2.98 | 17.69 | 1.89 |
| B1_part2~B3 | 3.23 | 3.22 | 1.87 | 3.11 | 3.09 | 18.03 | 1.65 |
| B1_207~B3 | 3.19 | 3.10 | 1.77 | 3.32 | 3.14 | 18.16 | 1.66 |
| B2~B3 | 2.85 | 2.90 | 1.16 | 3.06 | 2.89 | 18.23 | 1.71 |
| B2~B1 | 3.18 | 3.15 | 1.39 | 3.62 | 3.50 | 18.75 | 1.53 |
| B2~B1_part1 | 3.66 | 3.62 | 2.06 | 3.42 | 3.39 | 17.82 | 1.86 |
| B2~B1_part2 | 3.20 | 2.99 | 1.45 | 3.49 | 3.18 | 17.60 | 1.42 |

**Power at E = 13 (about the observed spike), w = 10, at the frozen threshold:**

| Pair | S1 | S1u | S1p | S2 | S2r | S3 | S3b |
|---|---|---|---|---|---|---|---|
| B1~B3 | 0.73 | 0.72 | 0.71 | 0.23 | 0.20 | 0.01 | 0.02 |
| B1_part1~B3 | 0.79 | 0.75 | 0.74 | 0.27 | 0.36 | 0.01 | 0.02 |
| B1_part2~B3 | 0.68 | 0.65 | 0.62 | 0.23 | 0.26 | 0.01 | 0.00 |
| B1_207~B3 | 0.68 | 0.69 | 0.67 | 0.21 | 0.29 | 0.02 | 0.02 |
| B2~B3 | 0.75 | 0.72 | 0.73 | 0.29 | 0.31 | 0.02 | 0.01 |
| B2~B1 | 0.65 | 0.68 | 0.69 | 0.26 | 0.25 | 0.01 | 0.01 |
| B2~B1_part1 | 0.67 | 0.63 | 0.73 | 0.29 | 0.34 | 0.00 | 0.01 |
| B2~B1_part2 | 0.67 | 0.71 | 0.77 | 0.32 | 0.36 | 0.01 | 0.01 |

Power at E = 26:

| Pair | S1 | S1u | S1p | S2 | S2r | S3 | S3b |
|---|---|---|---|---|---|---|---|
| B1~B3 | 0.99 | 0.99 | 1.00 | 0.76 | 0.75 | 0.02 | 0.02 |
| B1_part1~B3 | 1.00 | 1.00 | 1.00 | 0.81 | 0.88 | 0.02 | 0.01 |
| B1_part2~B3 | 0.99 | 0.99 | 0.99 | 0.76 | 0.79 | 0.02 | 0.01 |
| B1_207~B3 | 1.00 | 1.00 | 1.00 | 0.72 | 0.80 | 0.02 | 0.01 |
| B2~B3 | 1.00 | 1.00 | 1.00 | 0.84 | 0.85 | 0.01 | 0.01 |
| B2~B1 | 0.99 | 0.99 | 0.99 | 0.78 | 0.79 | 0.01 | 0.01 |
| B2~B1_part1 | 0.98 | 0.98 | 0.99 | 0.87 | 0.89 | 0.01 | 0.01 |
| B2~B1_part2 | 0.99 | 1.00 | 1.00 | 0.89 | 0.92 | 0.03 | 0.02 |

Power at E = 6.5:

| Pair | S1 | S1u | S1p | S2 | S2r | S3 | S3b |
|---|---|---|---|---|---|---|---|
| B1~B3 | 0.22 | 0.22 | 0.21 | 0.05 | 0.05 | 0.02 | 0.02 |
| B1_part1~B3 | 0.33 | 0.28 | 0.28 | 0.07 | 0.10 | 0.01 | 0.01 |
| B1_part2~B3 | 0.21 | 0.21 | 0.20 | 0.05 | 0.07 | 0.02 | 0.00 |
| B1_207~B3 | 0.24 | 0.25 | 0.22 | 0.03 | 0.06 | 0.01 | 0.01 |
| B2~B3 | 0.24 | 0.23 | 0.22 | 0.10 | 0.10 | 0.01 | 0.01 |
| B2~B1 | 0.20 | 0.23 | 0.24 | 0.05 | 0.04 | 0.00 | 0.01 |
| B2~B1_part1 | 0.18 | 0.18 | 0.22 | 0.04 | 0.07 | 0.00 | 0.00 |
| B2~B1_part2 | 0.23 | 0.28 | 0.30 | 0.04 | 0.08 | 0.01 | 0.01 |

The headline pair B1 part 2 ~ B3, power by strength (w = 10):

| Statistic | E = 6.5 | E = 13 | E = 26 | band at E = 13 |
|---|---|---|---|---|
| S1 | 0.21 | 0.68 | 0.99 | evidence against |
| S1u | 0.21 | 0.65 | 0.99 | evidence against |
| S1p | 0.20 | 0.62 | 0.99 | evidence against |
| S2 | 0.05 | 0.23 | 0.76 | too weak to decide |
| S2r | 0.07 | 0.26 | 0.79 | too weak to decide |
| S3 | 0.02 | 0.01 | 0.02 | too weak to decide |
| S3b | 0.00 | 0.00 | 0.01 | too weak to decide |

**Size.** Highest false-positive rate over w = 3, 10, 25 on fresh negatives at the frozen threshold (nominal 0.01):

| Pair | S1 | S1u | S1p | S2 | S2r | S3 | S3b |
|---|---|---|---|---|---|---|---|
| B1~B3 | 0.018 | 0.018 | 0.014 | 0.007 | 0.005 | 0.015 | 0.016 |
| B1_part1~B3 | 0.011 | 0.007 | 0.011 | 0.015 | 0.029 | 0.012 | 0.015 |
| B1_part2~B3 | 0.015 | 0.017 | 0.016 | 0.012 | 0.012 | 0.012 | 0.009 |
| B1_207~B3 | 0.016 | 0.016 | 0.017 | 0.008 | 0.015 | 0.006 | 0.012 |
| B2~B3 | 0.012 | 0.009 | 0.013 | 0.012 | 0.012 | 0.015 | 0.005 |
| B2~B1 | 0.006 | 0.009 | 0.011 | 0.008 | 0.009 | 0.012 | 0.012 |
| B2~B1_part1 | 0.008 | 0.008 | 0.018 | 0.007 | 0.012 | 0.015 | 0.008 |
| B2~B1_part2 | 0.006 | 0.010 | 0.012 | 0.007 | 0.008 | 0.008 | 0.012 |

Placebo displacements of the real A (25..80 either way; nominal 0.01, only about 112 non-independent shifts):

| Pair | S1 | S1u | S1p | S2 | S2r | S3 | S3b |
|---|---|---|---|---|---|---|---|
| B1~B3 | 0.009 | 0.009 | 0.018 | 0.009 | 0.000 | 0.000 | 0.054 |
| B1_part1~B3 | 0.009 | 0.000 | 0.036 | 0.009 | 0.018 | 0.000 | 0.018 |
| B1_part2~B3 | 0.000 | 0.000 | 0.018 | 0.036 | 0.018 | 0.000 | 0.045 |
| B1_207~B3 | 0.000 | 0.000 | 0.018 | 0.018 | 0.009 | 0.000 | 0.045 |
| B2~B3 | 0.000 | 0.000 | 0.098 | 0.000 | 0.000 | 0.000 | 0.027 |
| B2~B1 | 0.009 | 0.009 | 0.071 | 0.009 | 0.018 | 0.000 | 0.027 |
| B2~B1_part1 | 0.009 | 0.009 | 0.018 | 0.009 | 0.009 | 0.000 | 0.045 |
| B2~B1_part2 | 0.009 | 0.009 | 0.054 | 0.000 | 0.000 | 0.000 | 0.000 |

**Decision rules (frozen).**
1. A statistic *detects* shared numbers for a pair when its real z exceeds that pair's frozen threshold. Raw z is reported for every statistic and pair, so holarchic's -0.4 can be compared.
2. If the real z does not exceed the threshold, the band for "no sharing of the size E = 13" is the power at E = 13 for that statistic and pair: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide. A statistic whose band is "too weak to decide" cannot contradict a detection by another.
3. The definition of S2/S3/S3b that comes nearest to holarchic's z = -0.4 is the one whose real z on B1 (whole) ~ B3 has the smallest distance to -0.4, among S2, S2r, S3 and S3b. This is descriptive, not a test.
4. The conclusion "homophone preferences are independent" is supported only if a statistic with power >= 0.80 at E = 13 on the pair does not detect. The conclusion "B1 part 2 and B3 share numbers beyond the regional similarity" is supported by a detection by S1 or S1u at the frozen threshold, reported with its power and its exceedance margin.
5. Nothing here is a decipherment claim; the acceptance rule's A and B conditions do not apply, and the band is the closure band of the acceptance rule's section C.


## Result (real pairs, scored after the freeze commit)

z by statistic and pair (`*` = above that pair's frozen threshold):

| Pair (A ~ B) | S1 | S1u | S1p | S2 | S2r | S3 | S3b |
|---|---|---|---|---|---|---|---|
| B1~B3 | +2.76 | +2.79 | +1.70* | +1.98 | +1.95 | +17.51 | -0.38 |
| B1_part1~B3 | +2.56 | +2.69 | +1.40 | +2.30 | +2.15 | +16.39 | +0.54 |
| B1_part2~B3 | +3.34* | +3.29* | +2.04* | +0.95 | +1.11 | +17.04 | -1.67 |
| B1_207~B3 | +3.40* | +3.35* | +2.07* | +0.98 | +1.14 | +17.06 | -1.67 |
| B2~B3 | +1.09 | +1.12 | +0.23 | +2.34 | +2.22 | +20.00* | +1.36 |
| B2~B1 | +3.19* | +3.47* | +1.59* | +5.06* | +5.19* | +18.50 | +2.03* |
| B2~B1_part1 | +4.44* | +4.45* | +2.86* | +4.64* | +4.90* | +17.80 | +1.40 |
| B2~B1_part2 | +2.39 | +2.68 | +1.09 | +2.30 | +1.71 | +18.81* | -0.91 |

S1 and S2 in numbers:

| Pair | Distinct (A, B) | S1 shared | S1 shift null | excess | S1 z | S1 frozen threshold | S2 observed | S2 shift null | S2 z |
|---|---|---|---|---|---|---|---|---|---|
| B1~B3 | 298, 263 | 135 | 117.8 +- 6.2 | +17.2 | +2.76 | 3.04 | 0.431 | 0.368 +- 0.032 | +1.98 |
| B1_part1~B3 | 156, 263 | 77 | 67.2 +- 3.8 | +9.8 | +2.56 | 3.13 | 0.350 | 0.281 +- 0.030 | +2.30 |
| B1_part2~B3 | 215, 263 | 104 | 86.4 +- 5.3 | +17.6 | +3.34 | 3.23 | 0.333 | 0.300 +- 0.034 | +0.95 |
| B1_207~B3 | 214, 263 | 104 | 86.3 +- 5.2 | +17.7 | +3.40 | 3.19 | 0.334 | 0.301 +- 0.034 | +0.98 |
| B2~B3 | 180, 263 | 90 | 83.5 +- 6.0 | +6.5 | +1.09 | 2.85 | 0.421 | 0.345 +- 0.032 | +2.34 |
| B2~B1 | 180, 298 | 96 | 77.9 +- 5.7 | +18.1 | +3.19 | 3.18 | 0.440 | 0.301 +- 0.027 | +5.06 |
| B2~B1_part1 | 180, 156 | 65 | 45.8 +- 4.3 | +19.2 | +4.44 | 3.66 | 0.415 | 0.276 +- 0.030 | +4.64 |
| B2~B1_part2 | 180, 215 | 68 | 57.4 +- 4.5 | +10.6 | +2.39 | 3.20 | 0.293 | 0.243 +- 0.022 | +2.30 |

Splits of B1 against B3 (B1~B3: excess +17.2, B1_part1~B3: excess +9.8, B1_part2~B3: excess +17.6, B1_207~B3: excess +17.7): the excess of B1 whole is about that of part 2 alone, with a larger shift-null sd, so z falls from +3.34 to +2.76. `B1[207:]` gives the same as part 2 (the boundary does not matter).

Band per statistic and pair (a pair that exceeds its threshold is "detects"; otherwise the band is the power at 13 planted shared numbers: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide):

| Pair | S1 | S1u | S1p | S2 | S2r | S3 | S3b |
|---|---|---|---|---|---|---|---|
| B1~B3 | evidence against | evidence against | detects | too weak to decide | too weak to decide | too weak to decide | too weak to decide |
| B1_part1~B3 | evidence against | evidence against | evidence against | too weak to decide | too weak to decide | too weak to decide | too weak to decide |
| B1_part2~B3 | detects | detects | detects | too weak to decide | too weak to decide | too weak to decide | too weak to decide |
| B1_207~B3 | detects | detects | detects | too weak to decide | too weak to decide | too weak to decide | too weak to decide |
| B2~B3 | evidence against | evidence against | evidence against | too weak to decide | too weak to decide | detects | too weak to decide |
| B2~B1 | detects | detects | detects | detects | detects | too weak to decide | detects |
| B2~B1_part1 | detects | detects | detects | detects | detects | too weak to decide | too weak to decide |
| B2~B1_part2 | evidence against | evidence against | evidence against | too weak to decide | too weak to decide | detects | too weak to decide |

Reading the table:
- S1 and S1u detect on B1 part 2 ~ B3 and `B1[207:]` ~ B3 (margins 0.12 and 0.21, small compared with the noise of a 99th percentile from 1,000 draws), not on B1 whole, B1 part 1 or B2 ~ B3.
- The comparison pairs: B2 ~ B1 part 1 (the same worksheet) is detected by S1, S1u, S1p and S2, S2r; B2 ~ B1 by S1, S1u, S1p, S2, S2r and S3b.
- S3 is degenerate (z about 16-20 for every pair, because its null is 0 except at fixed points); its two exceedances (B2 ~ B3, B2 ~ B1 part 2) are not interpreted. S3b is blind to the number of shared numbers by construction: shuffling letters over positions keeps the overlap count, so it measures only whether the overlap is concentrated in particular letters.
- Size: the highest false-positive rate on fresh negatives is 0.029 (nominal 0.01).

## Why the two z values differ

1. **Statistic (largest part).** holarchic's -0.4 matches S3b (z -0.38; S2 gives +1.98, S2r +1.95, S3 +17.5). S3b is a test of whether the overlap is concentrated in particular letters, and its power to see a pool of 26 shared numbers is 0.02. holarchic's exact Jaccard code is not in `data/raw/web/holarchic/`; this is the nearest of the readings tried, which does not prove it is the one used (a z within 0.02 of -0.4 on one pair can be a coincidence).
2. **Power.** Even the per-letter Jaccard with a shift null (S2) has power 0.21-0.27 at 13 planted shared numbers on the four B1 splits against B3, and S1 has 0.68-0.79. A z of -0.4 or +1 from S2 does not rule out the spike M7 saw.
3. **Split.** B1 whole ~ B3 (holarchic's split, as far as it can be told) gives S1 z +2.76, below the frozen threshold 3.04; the excess is in part 2 (B1 part 1 carries a smaller excess, +9.8), so M7's z = +3.3 needed the part-2 split. Both are the same data: the whole's excess (+17.2) is that of part 2 (+17.6) with a wider null.
4. **Null.** The shift null decouples letters: a shifted number decodes to a different letter. Two independent ciphers that both use the Declaration have letter-constrained choices and so overlap more than the shift null predicts (D1). With letter-preserving independent negatives the S1 z for B1 part 2 ~ B3 averages +2.36 (W = 25), and its own 99% threshold is 4.15. M7's z may therefore have been computed against a null that is too lenient for this question. This was found after the real pass (D1), so it is a caveat and not part of the frozen band.

## Post-hoc diagnostic D1 (not frozen; run after the real pass; not used for bands)

Letter-preserving negatives: every distinct number of each cipher is moved to a different position with the same Declaration initial within +-W (W = 25, 50), so letter content and regional density are kept and exact identity is destroyed. 1,000 draws per pair and W; the threshold is the larger 99th percentile over W; power at E = 13 uses 300 plants per W on this base.

| Pair | S1 z (real) | S1 threshold, D1 | S1 p(real z or more) under D1, W=25 / 50 | S2 z (real) | S2 threshold, D1 | S2 p under D1, W=25 / 50 | S1 power at E=13 under D1, W=25 / 50 |
|---|---|---|---|---|---|---|---|
| B1~B3 | +2.76 | 3.99 | 0.197 / 0.134 | +1.98 | 3.07 | 0.116 / 0.241 | 0.73 / 0.65 |
| B1_part1~B3 | +2.56 | 3.66 | 0.069 / 0.104 | +2.30 | 4.25 | 0.425 / 0.679 | 0.83 / 0.78 |
| B1_part2~B3 | +3.34 | 4.15 | 0.090 / 0.021 | +0.95 | 1.31 | 0.079 / 0.003 | 0.82 / 0.50 |
| B1_207~B3 | +3.40 | 4.35 | 0.101 / 0.016 | +0.98 | 1.34 | 0.077 / 0.011 | 0.74 / 0.46 |
| B2~B3 | +1.09 | 3.00 | 0.589 / 0.648 | +2.34 | 4.66 | 0.724 / 0.846 | 0.76 / 0.87 |
| B2~B1 | +3.19 | 4.53 | 0.327 / 0.216 | +5.06 | 6.88 | 0.338 / 0.202 | 0.87 / 0.80 |
| B2~B1_part1 | +4.44 | 6.08 | 0.195 / 0.195 | +4.64 | 5.89 | 0.110 / 0.137 | 0.81 / 0.81 |
| B2~B1_part2 | +2.39 | 3.06 | 0.069 / 0.068 | +2.30 | 3.54 | 0.242 / 0.193 | 0.88 / 0.84 |

Under this null no real pair exceeds its own threshold for S1, including the same-worksheet pair B2 ~ B1 part 1. The negatives are a modeling choice, not a measurement of how Beale chose numbers; their message is that the shift-null z of +3.3 is not by itself strong evidence of a common key or table.

## Deviations and caveats

- holarchic's Jaccard could not be reproduced; the S2, S3 and S3b definitions are the plausible readings. The brief's S3 (label permutation of the sets) is degenerate under a one-letter-per-number key; S3b was added at design time, before the freeze commit.
- `beale/m7_quick.py` computes the shift overlap without the 30-1000 restriction (z +3.29, 125 shared) while the M7 report quotes the restricted values (104, 86.4 +- 5.3, z +3.3). Both are carried (S1u and S1); `m7_quick.py` is untouched. S1p (cut after the shift) gives z +2.04.
- The frozen negatives keep the number of distinct numbers and local density but not letter content (see D1). The threshold is a statement about that null only.
- Plants are absolute (E = 6.5, 13, 26 shared numbers) for every pair, not scaled to pair size; they copy numbers without regard to letter.
- Only distinct number sets enter any statistic; multiplicities and order are not used.
- M7's values for the five pairs and holarchic's -0.4 were known before the design; thresholds and power come from negatives only.
- `data/derived/` is untracked; `frozen.json` was added with `git add -f` so the freeze commit carries it.
- Real-pass margins over thresholds are small (S1 on part 2: 0.12); the threshold is a 99th percentile of 1,000 draws per w and moves by about that much between seeds.

## What would change the verdict

- holarchic's own Jaccard code (to confirm which reading gives -0.4).
- A null built from independent encoders of English plaintext through the Declaration, with homophone-choice habits fitted on B2 (the one cipher whose plaintext is known), to replace both the shift null and D1. With that null, a z of +3.3 on B1 part 2 ~ B3 could be settled one way or the other.
- A statistic with power of 0.80 or more at 13 planted shared numbers on a 314-number split (S1 reaches 0.68); more B1-like and B3-like ciphers would be needed, which do not exist.
