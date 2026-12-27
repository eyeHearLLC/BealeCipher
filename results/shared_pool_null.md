Status: done (2026-12-06)

# Shared numbers against independent encoders (M8.46, H264)

Code: `beale/m846_shared_pool_null.py`. Numbers: `results/shared_pool_null.json`. Frozen thresholds and power: `data/derived/shared_pool_null/frozen.json` (blob sha1 `603281ac30bbb09a8bd297c38e6d9f8fba55cb76`, committed in `ba998d0`). Chunks and log: `data/derived/shared_pool_null/`.

## Where we landed

**H264 is too weak to decide.** The B1 part 2 ~ B3 excess does not clear either null of independent encoders at the frozen family-wise threshold (alpha = 0.01 over two nulls and two statistics), and neither null had the 0.80 power the band needs at the size M7 reported (about 13 shared numbers; 0.61 under N1, 0.21 under N2), so inside-the-null is not evidence of independence.

- **Against two independent fabricators (N1)** the real pair's S1 z of +3.34 (104 shared numbers) has p = 0.0036 (Bonferroni 0.014); the frozen threshold is 3.49, missed by 0.15. The raw count, 104 against 75.5 +- 14.4, has p = 0.023. S2 (per-letter Jaccard) has p = 0.087 raw and 0.275 as z. Inside the null.
- **Against two independent genuine table encoders on the Declaration (N2)** there is no significant excess, because independent genuine encoders on one key share more than the shift null predicts: S1 z averages +5.77 +- 1.41 (real +3.34, p = 0.97), raw S1 91.2 +- 8.7 (real 104, p = 0.077), S2 z averages +4.85 (real +0.95, p = 0.998). The same holds in all three variants of N2 (English only, names only, the unpinned posteriors). So the shift null of M7 section 8 is lenient only for makers who both use the Declaration's letter structure; it is about right for fabricators (null z mean +0.76).
- **Power at the observed spike (13 planted shared numbers):** 0.61 against N1 (S1 0.59, S2 0.18) and 0.21 against N2. At 26 numbers: 0.99 and 0.74. At 6.5 numbers: 0.16 and 0.05. A pool of about 20 numbers would be seen 80% of the time under N1 (interpolated); under N2 more than 26 would be needed. Neither null reaches the 0.80 that the band needs.
- **Reference pairs.** The known same-worksheet pair B2 ~ B1 part 1 clears the nulls built from a fabricator (N1-type: S1 z p = 0.0002, S2 raw p = 0.00002; worksheet null with q = 0: S1 z p = 0.001) and does not clear the N2-type null built from genuine table encoders on one key (S1 z p = 0.76; the pair is below that null's mean). The simulated worksheet pair (q = 0.6) is detected 100% of the time against the fabricator-type null and 36% against the genuine-type null. So against N2, S1 and S2 cannot even see a pair that is known to share a worksheet; an excess is invisible there by construction, and "inside N2" is not evidence of independence.
- **Post hoc (not part of the band):** the real pair sits between the two nulls. It is above N1 (p = 0.0036) and below N2: independent genuine table encoders with these habits would share more letter-wise structure than B1 part 2 and B3 do (lower-tail p = 0.034 for S1 z and 0.002 for S2 z; 0.0003-0.049 across the four N2 variants). The pair does not look like two independent genuine Declaration encoders; it also is not clearly more alike than two independent fabricators.
- **What it changes.** H264: too weak to decide. H117 (independent sources): M7's z +3.3 is not evidence of a common maker, because against independent fabricators it is not past the family threshold (p = 0.0036, corrected 0.014) and against independent genuine encoders it is below the typical value; it is also not evidence of independence, because power at 13 shared numbers is 0.61 and 0.21. H117 stays borderline and too weak to decide. H119 (homophone preferences independent): unchanged, too weak to decide; the statistic that comes nearest to a homophone-preference test (S2) has power 0.18 (N1) and 0.06 (N2) at 13 shared numbers, and the real S2 is inside both nulls.

## Question

M7 section 8 found that B1 part 2 and B3 share 104 distinct numbers (30-1000) against 86.4 +- 5.3 under a +-1..20 shift null (z +3.34). M8.28 (`results/homophone_overlap.md`) showed the excess is borderline (frozen threshold 3.23, power 0.68), and that a letter-preserving null gives p = 0.02-0.09. A shift null decouples letters, so it may be too lenient for two ciphers that were both made from the Declaration. Is the excess more than two independent makers would produce?

## Design

**Nulls.** Each simulated pair is two independent ciphers; A is the B1-part-2-like cipher (314 numbers), B the B3-like one (618 numbers), each simulated from the posterior fitted to its own real cipher.

- **N1, two independent fabricators.** The F model of `beale/b3_fabrication_model.py`. B3 side: the IS posterior of that report (draws within eps 2.5 of the FIT statistics, 977 accepted, ESS 213, resampled by importance weight). B1-part-2 side: its b1p2 refit (eps 2.5, 811 accepted, ESS 166). Both rebuilt from the cached importance-sampling draws in `data/derived/b3_fabrication/` exactly as `analyze_target` builds them (the medians match `results/B3_fabrication_model.json`).
- **N2, two independent genuine table encoders on one shared key, Beale's Declaration numbering** (1,312 words, key length 1312). The `G_table` simulator of the same module, English and names-list plaintexts mixed 50:50 per encoder, independent plaintext windows. *Deviation from the literal brief (decided before any control was run):* the b1p2 IS posterior of G_table has a median key length of 2,242 (its free parameter L, fitted to numbers up to 2,906), which a 1,312-word key cannot have, and overriding L alone changes what the other parameters mean. The primary N2 therefore uses G_table posteriors *refitted with L pinned to 1312 on the Declaration key*: rejection ABC with the same priors for the other seven parameters, the same ten FIT statistics and the same local scaling as `b3_fabrication_model.Abc`, 1,000,000 prior draws per cipher and plaintext type, the 500 nearest as the posterior (distance to the real cipher 2.5-4.5, against the 2.5-2.75 tolerance of the IS posteriors). The literal reading is kept as the sensitivity null **N2o** (the original IS posteriors of G_table_E and G_table_N, 255/195 accepted for B3 and 475/512 for B1 part 2, with L overridden to 1312). **N2E** and **N2N** are N2 with English only and names only.
- Adequacy of each simulator against the cipher it is fitted to (1,000 replicates, two-sided posterior-predictive p of the ten FIT statistics, `data/derived/shared_pool_null/adequacy.json`): F reproduces all ten FIT statistics of both ciphers (distinct numbers 258 +- 27 against B3's 263; 206 +- 14 against B1 part 2's 215). The pinned G_table has two FIT statistics with p < 0.05 for each cipher (B3: distinct ratio 0.048, lag-1 serial correlation 0.042; B1 part 2: lag-1 serial correlation 0.022, median value 0.034) and fewer distinct numbers than B3 (227 +- 18 against 263), as it did in the B3 report's own table fits (which also fail R1 and the coverage statistics). It cannot write numbers above 1,312, which B1 part 2 contains.

**Statistics** (the functions of `beale/m828_homophone_overlap.py`, imported unchanged; A is the shifted cipher). Check on the real pair before the freeze: S1 = 104 shared against the shift null 86.4 +- 5.3 (z +3.34), S2 = 0.333 against 0.300 +- 0.034 (z +0.95), the M8.28 values.

- S1: distinct numbers 30-1000 shared; raw count and z against the +-1..20 shift null.
- S2: mean per-letter Jaccard under Beale's printed numbering (1..1312); raw and z against the shift null.
- S1L (secondary, outside the family): z of S1 against a letter-preserving null, a pre-registered version of M8.28's post hoc D1.

**Controls.**

- Planted shared pool: m ~ Poisson(E) numbers of A copied into B (`m828_homophone_overlap.plant`), E = 6.5, 13 (the observed spike) and 26, 50,000 pairs per null and level.
- Reference positive: the known same-worksheet pair B2 ~ B1 part 1. B2 is simulated as a genuine table encoder on the Declaration key with B2's own habits, fitted by rejection ABC at n = 763 (400,000 draws, the 1,000 nearest; rank weight gamma median 0.24, marker weight mu on multiples of 10 median 4.5, as in M3's G_table, minimum step, recency and round-number habits; no sequential habit). Part 1 is the fabricator-like generator of `beale/b1_fabrication_model.py` (alphabet walk, a = 0.15, s = 0.12, r = 0.029, 206 numbers) taking the simulated B2's own homophones with probability q = 0.6; the null is q = 0. A first B2 fit without the marker weight (distance 6.7-9.3, mult-of-10 share 0.07 against B2's 0.17) was discarded before any control ran.
- Reference nulls for the other pairs use the same simulators at the real cipher's own length (B1[207:] 313 numbers; B1 part 1 206 numbers with the part-2 posterior; B2 as the simulated table encoder).

**Compute.** 200,000 simulated pairs for each of N1 and N2; 50,000 for each sensitivity null, planted level and reference null; 20,000 for planted sensitivity runs. Seeds `default_rng([846, design, chunk])`. `NUMBA_NUM_THREADS=2`, two processes. Chunks are resumable (`data/derived/shared_pool_null/chunks/`), log in `run.log`. The first control run was discarded and rerun after the secondary statistic S1L was added; no real pair had been scored.

## Pre-registration (frozen 2026-12-06 10:57:11 -0500, before the real B1 part 2 ~ B3 pair or any reference pair was scored under these nulls)

`data/derived/shared_pool_null/frozen.json` (git blob sha1 `603281ac30bbb09a8bd297c38e6d9f8fba55cb76`; committed with `git add -f`, because `data/derived/` is untracked). It was committed in `ba998d0` (2026-12-06 10:57:46 -0500, "M8.46: threshold and control power frozen before the real pass"); the real pass ran at 10:57:50, after it.

**What was seen before this design.** M7 section 8 and M8.28: the real pair's S1 (104 shared against 86.4 +- 5.3, z +3.34), S2 (0.333 against 0.300 +- 0.034, z +0.95), the other seven pairs' values, the letter-preserving diagnostic D1 (p = 0.09 / 0.02), and the fitted posteriors of `results/B3_fabrication_model.md`. No statistic was computed on a real pair under the new nulls until this section was committed; the copy of the statistics was checked once on the real pair (S1 = 104 against 86.4 +- 5.3; S2 = 0.333 against 0.300 +- 0.034), which are the M8.28 values.

**Family and threshold.** Two nulls (N1, N2) times two statistics (S1, S2) = 4 tests at family-wise alpha = 0.01, Bonferroni: each test at 0.0025; the threshold of a statistic under a null is its 0.9975 quantile over that null's simulated pairs (N1 200000, N2 200000 pairs). A real pair *exceeds* the threshold when its statistic is strictly larger. The raw and the z version of each statistic are both computed; the primary version of each is the one with the larger mean power at E = 13 over N1 and N2 on the planted controls (chosen on controls only): S1 z (raw 0.078, z 0.393), S2 z (raw 0.059, z 0.122). The union test (either primary statistic above its threshold) has size 0.0048 under N1 and 0.0047 under N2.

**Frozen thresholds and null distributions** (mean +- sd over simulated pairs):

| Null | S1 raw | S1 raw threshold | S1 z | S1 z threshold | S2 raw | S2 raw threshold | S2 z | S2 z threshold | S1L z (secondary) | S1L z threshold |
|---|---|---|---|---|---|---|---|---|---|---|
| N1 | 75.487 +- 14.417 | 114 | 0.761 +- 0.892 | 3.49 | 0.263 +- 0.049 | 0.420 | 0.396 +- 1.013 | 3.70 | 1.060 +- 1.306 | 4.98 |
| N2 | 91.243 +- 8.745 | 115 | 5.769 +- 1.414 | 10.29 | 0.372 +- 0.042 | 0.489 | 4.853 +- 1.626 | 10.17 | 1.912 +- 1.390 | 6.10 |
| N2E | 92.586 +- 8.364 | 115 | 5.344 +- 1.277 | 9.48 | 0.364 +- 0.041 | 0.478 | 4.344 +- 1.469 | 9.20 | 1.881 +- 1.346 | 5.97 |
| N2N | 91.355 +- 8.473 | 115 | 6.515 +- 1.387 | 10.97 | 0.388 +- 0.041 | 0.501 | 5.661 +- 1.604 | 10.94 | 1.967 +- 1.433 | 6.24 |
| N2o | 91.142 +- 8.515 | 115 | 6.273 +- 1.422 | 10.90 | 0.395 +- 0.040 | 0.508 | 5.660 +- 1.746 | 11.34 | 2.036 +- 1.398 | 6.30 |

**Power at the frozen thresholds** (planted shared pool of m ~ Poisson(E) numbers copied from the B1-part-2-like cipher into the B3-like one):

| Null | E | S1 raw | S1 z | S2 raw | S2 z | union of the primary statistics | band (acceptance rule C) | S1L z (secondary) |
|---|---|---|---|---|---|---|---|---|
| N1 | 6.5 | 0.012 | 0.148 | 0.012 | 0.036 | 0.163 | too weak to decide | 0.090 |
| N1 | 13 | 0.038 | 0.594 | 0.037 | 0.183 | 0.610 | evidence against | 0.408 |
| N1 | 26 | 0.196 | 0.984 | 0.195 | 0.718 | 0.986 | closed | 0.928 |
| N2 | 6.5 | 0.023 | 0.040 | 0.020 | 0.016 | 0.049 | too weak to decide | 0.061 |
| N2 | 13 | 0.117 | 0.192 | 0.081 | 0.060 | 0.209 | too weak to decide | 0.292 |
| N2 | 26 | 0.570 | 0.730 | 0.393 | 0.292 | 0.742 | evidence against | 0.863 |
| N2E | 13 | 0.139 | 0.227 | 0.086 | 0.071 | 0.246 | too weak to decide | 0.286 |
| N2N | 13 | 0.114 | 0.198 | 0.090 | 0.062 | 0.218 | too weak to decide | 0.307 |
| N2o | 13 | 0.105 | 0.187 | 0.100 | 0.065 | 0.208 | too weak to decide | 0.284 |

**Reference positive** (B2 simulated as a genuine table encoder with its ABC-fitted habits against a fabricator-like part 1 of 206 numbers that takes the simulated B2's homophones w.p. q = 0.6; null q = 0). Power at the q = 0 thresholds: S1 raw 1.000, S1 z 1.000, S2 raw 1.000, S2 z 0.427, S1L z 0.959; union of the primary statistics 1.000.

**Decision rules (frozen).**
1. The real B1 part 2 ~ B3 pair (A = B1[206:], B = B3; 215 and 263 distinct numbers) *clears* a null when S1 (primary version) or S2 (primary version) exceeds that null's frozen threshold. p-values are (1 + number of simulated pairs at or above the real value) / (pairs + 1), one-sided upper; the Bonferroni-corrected p is 4 times that, capped at 1.
2. Band for H264, from N1 and N2 (the primary nulls) only: **supports a common maker** if the pair clears both nulls and the union power at E = 13 is >= 0.80 under both; **supports independence** if it clears neither null and the union power at E = 13 is >= 0.80 under both; otherwise **too weak to decide** (this includes clearing one null only, and any pair whose power at E = 13 is below 0.80 under either null).
3. Acceptance rule section C wording, reported alongside: for a pair that clears neither null, the closure band of the pool of E = 13 is closed (power >= 0.80), evidence against (0.50-0.80), too weak to decide (< 0.50), using the lower of the two nulls' union powers.
4. S1L (the z of the shared count against a letter-preserving null: each number of A moved to another Declaration position with the same initial within +-25, 60 draws) is a secondary statistic, a pre-registered version of the post hoc D1 of M8.28. It is not one of the four tests of the family and does not enter the band; its threshold is the same 0.0025 quantile per null and it is reported with its power so that a later session can see what a letter-aware statistic would add.
5. The sensitivity nulls (N2E, N2N, N2o) and the secondary variants (the non-primary raw or z) are reported with their p-values but do not enter the band. If a sensitivity null changes whether the pair clears, the report says so and the band stays as the rule gives it.
6. The reference pairs (B1[207:] ~ B3, B1 part 1 ~ B3, B2 ~ B3, B2 ~ B1 part 1) are scored against the nulls built for them (same simulators, their own sizes; B2 as the simulated table encoder; B1 part 1 as the part-2 posterior at 206 numbers) and reported with p, not banded. B2 ~ B1 part 1 is also scored against the worksheet null (q = 0): that is the check that the statistics, read against independent encoders, see a pair that is known to share a worksheet.
7. Nothing here is a decipherment claim; the acceptance rule's A and B conditions do not apply.


## Result (real pair scored after the freeze commit)

The real pair is A = `B1[206:]` (215 distinct numbers), B = B3 (263 distinct), key length 1312. S1 and S2 are the `m828_homophone_overlap` functions; the primary version of each is the z against the shift null (chosen on controls only, see above). The p-values are (1 + simulated pairs at or above the real value) / (pairs + 1), 200,000 pairs per primary null.

| Null | Statistic | Real | Null mean +- sd | Excess over null mean | p (one-sided upper) | Bonferroni p | Frozen threshold | Exceeds |
|---|---|---|---|---|---|---|---|---|
| N1 | S1_z (primary) | 3.34 | 0.76 +- 0.892 | +2.584 | 0.0036 | 0.014 | 3.49 | no |
| N1 | S1_raw | 104 | 75.5 +- 14.417 | +28.513 | 0.0232 | 0.093 | 114 | no |
| N1 | S2_z (primary) | 0.95 | 0.40 +- 1.013 | +0.554 | 0.2752 | 1.000 | 3.70 | no |
| N1 | S2_raw | 0.333 | 0.263 +- 0.049 | +0.070 | 0.0866 | 0.346 | 0.420 | no |
| N1 | S1L_z (secondary) | 4.74 | 1.06 +- 1.306 | +3.684 | 0.0039 | 0.016 | 4.98 | no |
| N2 | S1_z (primary) | 3.34 | 5.77 +- 1.414 | -2.424 | 0.9660 | 1.000 | 10.29 | no |
| N2 | S1_raw | 104 | 91.2 +- 8.745 | +12.757 | 0.0770 | 0.308 | 115 | no |
| N2 | S2_z (primary) | 0.95 | 4.85 +- 1.626 | -3.903 | 0.9979 | 1.000 | 10.17 | no |
| N2 | S2_raw | 0.333 | 0.372 +- 0.042 | -0.040 | 0.8230 | 1.000 | 0.489 | no |
| N2 | S1L_z (secondary) | 4.74 | 1.91 +- 1.390 | +2.831 | 0.0245 | 0.098 | 6.10 | no |

Bonferroni p is four times the raw p (four tests in the family). The band is decided by the union of the two primary statistics (S1 z, S2 z).

**Sensitivity nulls** (mean of the simulated statistic and the real pair's p; none enters the band):

| Null | S1 z: null mean (p) | S1 raw: null mean (p) | S2 z: null mean (p) | S2 raw: null mean (p) | S1L z: null mean (p) | clears |
|---|---|---|---|---|---|---|
| N1 | 0.76 (0.0036) | 75.5 (0.023) | 0.40 (0.2752) | 0.263 (0.087) | 1.06 (0.0039) | no |
| N2 | 5.77 (0.9660) | 91.2 (0.077) | 4.85 (0.9979) | 0.372 (0.823) | 1.91 (0.0245) | no |
| N2E | 5.34 (0.9514) | 92.6 (0.094) | 4.34 (0.9966) | 0.364 (0.772) | 1.88 (0.0205) | no |
| N2N | 6.52 (0.9942) | 91.4 (0.073) | 5.66 (0.9997) | 0.388 (0.914) | 1.97 (0.0304) | no |
| N2o | 6.27 (0.9896) | 91.1 (0.073) | 5.66 (0.9996) | 0.395 (0.937) | 2.04 (0.0319) | no |

N2E and N2N are N2 with English only and names only; N2o uses the original importance-sampling posteriors of G_table with only the key length overridden to 1312. The conclusion is the same in all of them.

**Power at the frozen thresholds** (planted shared pool, 50,000 pairs per cell):

| Null | E = 6.5 | E = 13 | E = 26 |
|---|---|---|---|
| N1, union of S1 z and S2 z | 0.16 | 0.61 | 0.99 |
| N1, S1 z | 0.15 | 0.59 | 0.98 |
| N1, S2 z | 0.04 | 0.18 | 0.72 |
| N1, S1 raw / S2 raw | 0.01 / 0.01 | 0.04 / 0.04 | 0.20 / 0.19 |
| N1, S1L z (secondary) | 0.09 | 0.41 | 0.93 |
| N2, union of S1 z and S2 z | 0.05 | 0.21 | 0.74 |
| N2, S1 z | 0.04 | 0.19 | 0.73 |
| N2, S2 z | 0.02 | 0.06 | 0.29 |
| N2, S1 raw / S2 raw | 0.02 / 0.02 | 0.12 / 0.08 | 0.57 / 0.39 |
| N2, S1L z (secondary) | 0.06 | 0.29 | 0.86 |

**Band for H264.** By rule 2 of the frozen decision rules: the pair clears neither N1 nor N2, and the union power at E = 13 is 0.61 under N1 and 0.21 under N2, below 0.80. Band: **too weak to decide.** By the acceptance rule's closure wording (rule 3), the lower of the two powers, 0.21, is below 0.50: **too weak to decide.** The reference-pair outcome that distinguishes the nulls (the known same-worksheet pair is seen by N1-type nulls and not by N2-type) is the reason power under N2 is so low.

## Reference pairs

Each reference pair is read against the nulls built for it (same simulators, the real cipher's own length; B2 as the simulated table encoder with its fitted habits; B1 part 1 with the part-2 posterior at 206 numbers). Not banded; p only. `Clears` is the union rule with the frozen thresholds of that null.

| Pair (A ~ B) | Null | S1 z: real vs null mean +- sd (p) | S1 raw: real vs null mean +- sd (p) | S2 z (p) | S2 raw: real vs null mean (p) | S1L z (p) | clears |
|---|---|---|---|---|---|---|---|
| B1_207~B3 | R207_N1 | +3.40 vs 0.76 +- 0.90 (0.0028) | 104 vs 75.3 +- 14.3 (0.023) | +0.98 (0.269) | 0.334 vs 0.263 (0.0846) | +5.07 (0.0022) | no |
| B1_207~B3 | R207_N2 | +3.40 vs 5.76 +- 1.41 (0.9627) | 104 vs 91.0 +- 8.7 (0.072) | +0.98 (0.998) | 0.334 vs 0.372 (0.8128) | +5.07 (0.0163) | no |
| B1_part1~B3 | Rp1B3_N1 | +2.56 vs 0.68 +- 0.91 (0.0217) | 77 vs 56.3 +- 11.5 (0.038) | +2.30 (0.038) | 0.350 vs 0.221 (0.0050) | +3.09 (0.0637) | no |
| B1_part1~B3 | Rp1B3_N2 | +2.56 vs 5.15 +- 1.35 (0.9798) | 77 vs 69.9 +- 7.6 (0.192) | +2.30 (0.952) | 0.350 vs 0.324 (0.2527) | +3.09 (0.1800) | no |
| B2~B3 | RB2B3_N1 | +1.09 vs 0.78 +- 0.84 (0.3495) | 90 vs 101.7 +- 11.3 (0.858) | +2.34 (0.222) | 0.421 vs 0.398 (0.2885) | +3.33 (0.0581) | no |
| B2~B3 | RB2B3_N2 | +1.09 vs 7.61 +- 1.35 (1.0000) | 90 vs 117.2 +- 9.8 (0.998) | +2.34 (1.000) | 0.421 vs 0.526 (0.9976) | +3.33 (0.1186) | no |
| B2~B1_part1 | RB2p1_N1 | +4.44 vs 0.64 +- 0.95 (0.0002) | 65 vs 46.7 +- 9.2 (0.023) | +4.64 (0.002) | 0.415 vs 0.223 (0.0000) | +3.65 (0.0100) | yes |
| B2~B1_part1 | RB2p1_N2 | +4.44 vs 5.41 +- 1.35 (0.7598) | 65 vs 71.2 +- 8.5 (0.787) | +4.64 (0.780) | 0.415 vs 0.335 (0.0324) | +3.65 (0.0090) | no |
| B2~B1_part1 | W0 | +4.44 vs 0.92 +- 1.07 (0.0011) | 65 vs 28.0 +- 5.5 (0.000) | +4.64 (0.192) | 0.415 vs 0.141 (0.0000) | +3.65 (0.0062) | yes |

- B1[207:] ~ B3 gives the same as part 2 (z +3.40; the boundary does not matter). Its secondary S1L z against the letter-preserving null just exceeds the N1 threshold (5.07 against 5.00), which is not a frozen test.
- B1 part 1 ~ B3 and B2 ~ B3 are inside every null. B2 ~ B3 is far below the N2-type null (z +1.09 against a mean of +7.6): B2 and B3 share less than two genuine encoders on the Declaration would.
- B2 ~ B1 part 1 (the same worksheet): the check that the statistics see a pair known to share a worksheet. They do against N1-type and worksheet nulls, and do not against the N2-type null. The raw-count comparison against the worksheet null W0 is confounded by number density (W0's part 1 is uniform over each letter's Declaration positions, while the real part 1 uses low numbers, as B2 does), so the z column is the fair one there: p = 0.0011.
- The simulated reference positive (B2-like table encoder against a part 1 that takes its homophones with q = 0.6) has power 1.00 against N1-type and W0 nulls, and 0.36 (union) against the N2-type null; q = 0.6 adds about 48 shared numbers (76 against 28 under q = 0), against the 13 of the observed spike.

## Post hoc (run after the real pass; not frozen; not in the band)

- The real pair's lower tail under each N2 variant (probability of a value as low or lower): S1 z 0.034 (N2), 0.049 (N2E), 0.006 (N2N), 0.011 (N2o); S2 z 0.0022, 0.0034, 0.0003, 0.0004; S2 raw 0.18, 0.23, 0.09, 0.06 (upper-tail values are in the sensitivity table). Independent genuine Declaration encoders would nearly always show a larger letter-wise similarity than the real pair has. The direction was not registered, so this is a description of where the real pair falls, not a test; it is consistent with the reading of `results/B3_fabrication_model.md` that B3 does not behave like a B2-style table encoder.
- Pool size for power 0.80, linear interpolation between the planted levels: about 20 numbers under N1; above 26 under N2 (`post_hoc` in the JSON).

## Deviations and caveats

- **N2 posterior (decided before any control ran).** The b1p2 IS posterior of G_table has a median key length of 2,242, which cannot be placed on a 1,312-word key. The primary N2 uses G_table posteriors refitted with L pinned to 1312 (rejection ABC, 500 nearest of 1,000,000; a looser tolerance than the IS posteriors: distance 2.5-4.5 against 2.5-2.75). The literal reading (original IS draws, L overridden) is N2o and gives the same conclusions. The pinned G_table reproduces 8 of the 10 FIT statistics of each cipher and writes fewer distinct numbers than B3 (227 +- 18 against 263); it cannot write numbers above 1,312, which B1 part 2 contains. Genuine models are therefore the weaker side of this design.
- **B2 habits.** A first B2 fit without a marker weight for multiples of 10 was discarded before any control ran (it could not reproduce B2's share of multiples of 10). The adopted fit still writes more distinct numbers than B2 (216 +- 22 against 180) and misses two FIT statistics (lag-1 serial correlation and the share of up-steps). It is a rough B2 stand-in used only for the reference pairs.
- **Secondary statistic S1L** was added before the freeze (the first control run was discarded and repeated; no real pair had been scored). It is outside the family of four tests and the band.
- **Primary variant (raw or z)** was chosen on the planted controls (z for both statistics: mean power at E = 13 over the two nulls 0.39 against 0.08 for S1, 0.12 against 0.06 for S2). The raw statistics were also frozen and are reported.
- **Seen before the design:** the real pair's S1 (104 against 86.4 +- 5.3, z +3.34) and the M7 and M8.28 values for all pairs, including D1's letter-preserving p of 0.09 / 0.02, and `results/B3_fabrication_model.md`. Thresholds and power come from simulated pairs only.
- **Posterior resolution.** The IS posteriors have effective sample sizes of 120-213 (the report's own); pairs share the same few hundred parameter vectors with fresh simulation seeds. The predictive distributions are as wide as that posterior makes them.
- **Planted pools** are copies of numbers regardless of letter (the `m828` plant), the same as M8.28; no pool in the nulls' own mechanism (a common favorites list that both makers draw on while writing) was simulated. The simulated worksheet pair (q = 0.6) is that mechanism, at a much larger strength.
- **Models not tried:** a genuine scanner on the Declaration (G_scan) or on another key; a nomenclator. Both nulls are the two classes the B3 report modeled; a different maker would have a different null.
- **Bonferroni** over the four tests (0.0025 each) and the Sidak value (0.00251) are the same to three digits. The real S1 z under N1 (3.345) would clear a per-test alpha of 0.004 but not the frozen 0.0025; the frozen value stands.
- After the freeze commit the module gained only `cmd_post` (the post hoc section and the copy of the frozen numbers into the JSON); the simulators, statistics and decision code are as frozen.
- No downloads. History untouched; one freeze commit (`ba998d0`); the final commit carries the report and JSON.

## What would change the verdict

- A statistic with more power under N2 than S1 and S2. S1L (shared count against a letter-preserving null) has power 0.29 at 13 planted numbers under N2 and 0.41 under N1, and 0.86 / 0.93 at 26; it is still short of 0.8 at the observed spike.
- A better genuine model of B3 and B1 part 2 (the pinned table encoder is only a partial fit), or a justified reason to prefer one null: if the maker of both is taken to be a fabricator, N1's p = 0.0036 (corrected 0.014) is a borderline excess that a second, independent estimate of the same quantity could confirm; if both are taken to be genuine Declaration encoders, the pair shows no excess and is in fact less alike than the model predicts.
- More ciphers of the B1 or B3 kind, which do not exist; or a second fabricated cipher by the same hand.

