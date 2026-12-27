# B1's number habits and Hammer's tests (M8.41; ledger H259)

Status: done; B1's genuine calls are explained by a parity habit, B1 part 2's by parity plus one far-out number; too weak to decide (2026-12-06)

## 1. Where we landed

- **B1's calls under Hammer's tests are explained by a fabricator's preference for even numbers.** Against a fabrication null that shares B1's even share (59%; best-fitting habit model: parity, an odd number moved to an even neighbor 17–19% of the time), none of M8.38's 12 frozen tests calls B1 genuine at family-wise α = 0.01. The margin on the modulo discriminant is narrow (score 4.85 against a threshold of 4.89; p = 0.001 against the habit null, the per-test level being 0.0008). Every habit null that includes parity agrees; the three without parity (round numbers, far-out values, both) still call B1 genuine by modulo. So it is the even preference, not a round-number habit, that Hammer's modulo test was seeing.
- **B1 part 2 (`B1[206:]` and `B1[207:]`) is explained by parity plus one far-out value.** Its summary call (the single 2,906) goes away once a fabricator throws about 1.7% of numbers anywhere in 1313..3000; its modulo call goes away with the parity habit. Best-fitting model: parity + far-out; not called by any test.
- **Band for H259: too weak to decide.** Once fakes share these habits, Hammer's battery still calls 92% of M8.38's M3 genuine encodings genuine at B1's length (82% at part 2's), but only 40% (B1) and 7% / 6% (part 2) of the genuine encoders fitted to B1 part 2's shape. So the tests no longer separate a habit fabricator from a genuine encoder shaped like B1: B1 is not called, but that is not strong evidence that it is fabricated.
- **The even habit does not come from Beale's numbered DoI.** A genuine encoder on the DoI under Beale's numbering gives fewer even numbers, not more: the positions that carry the needed initials are 45% even when letters are weighted by English frequency. None of M8.38's 1,750 DoI-word-count encodings at B1's length reaches B1's 59% even (largest 95th percentile 52%), nor does any of 2,000 plain DoI encodings; B2 itself is 52.8% even. Genuine encodings on a period book reach 59% only with the table encoder and only 5%–6% of the time. The marker words (every tenth DoI word) can explain a multiple-of-10 preference, as in B2 (17% multiples of 10), but not the even preference. One part of B1's pattern is not reproduced by any habit model: 8.5% multiples of 20, which only 0.8% of parity-habit fakes and 4.8% of the fullest habit model's reach; it does not drive any test call.


## 2. Question

M8.38 found that Hammer's modulo test (and the pooled discriminant) calls B1 genuine against the project's fitted fabrication null, that B1 part 2 is called by the summary statistics and by modulo, and `B1[207:]` by summary only. B1 is 59% even and prefers multiples of 10 and 20; B1 part 2 holds one number, 2,906, far beyond the DoI's 1,312 words. Do these calls survive a fabrication null that shares B1's number habits, and do the habits come from a person or from Beale's numbered DoI?

## 3. Design

Fixed before any B1 score (M8.41).

- **Habit layers** on M8.38's null (F_post: the fitted fabrication model; F_human: the same with the human digit layer of `results/human_random.md`; for B1 the fitted part-1 alphabet walk of `results/B1_fabrication_model.json` followed by F fitted to part 2), applied to fresh draws in the order far-out, parity, round: *far-out*, each number replaced with probability f by a uniform draw on 1313..3000; *parity*, each odd number moved to an even neighbor (x − 1 or x + 1) with probability q; *round*, each number moved to the nearest multiple of 10 with probability r10, else to the nearest multiple of 5 with probability r5. Seven models: P, R, F, PR, PF, RF, PRF. Every sequence is conditioned on the target's range exactly as M8.38's null was.
- **Fit, through the habit shares only** (even share, multiples of 5, of 10, of 20, count above 1312), never through Hammer's statistics. Per target and base kind, the simulated −2 log likelihood D = Mahalanobis distance of the four shares + ln det of their covariance − 2 ln P(count within ±w of the target's), w = max(1, 0.2 × count), minimized by coordinate search on shrinking grids with common random numbers (2,000 base sequences per kind). The count enters as an empirical probability because the base null's count above 1312 is bimodal (most part-2 fakes have none, some have dozens). Best-fitting model = smallest AIC (D + 2k, summed over the two kinds).
- **Frozen tests unchanged.** M8.38's 12 tests per target (8 shrinkage discriminants with its weights and thresholds, and Hammer's 4 counts) applied to 10,000 habit-null sequences per model per target (5,000 per base kind). M8.38's discriminant and simulation files are checked against the hashes in its `frozen.json`.
- **New thresholds.** Per habit model, each test's family-wise threshold at α = 0.01/12 on the habit null.
- **Power.** M8.38's planted genuine encodings (its 4,000 evaluation M3 encodings and 2,000 fitted genuine encodings per target, read from its frozen simulation files) scored at the new thresholds; any-test power; band by the weaker of the two, as in M8.38.
- **Source of the habit.** The same shares in B2, in M8.38's planted genuine encodings regenerated with its seeds (by key and encoder: DoI by word count under Beale's numbering, DoI by letter count, a period book), in a plain DoI word-count encoder with no number habit (uniform choice among the words with the needed initial), and in the DoI's own numbering (which positions carry the common initials).
- Targets: B1 (520), B1 part 2 = `B1[206:]` (314), `B1[207:]` (313, boundary check). Key length 1312.

## 4. Pre-registration

Written 2026-12-06T00:35:02 from `data/derived/b1_number_habits/frozen.json` and committed before the real pass (`M8.41: threshold and control power frozen before the real pass`). Fits, thresholds and power below were computed from the targets' habit shares, M8.38's frozen discriminants and its planted genuine encodings only; no test statistic, null rank or call of B1, B1 part 2 or B1[207:] against a habit null had been computed. B1's habit shares (below) are inputs to the fit, as the brief allows.

**Decision rule.** B1 is 'called' against a habit null when any of M8.38's 12 tests (discriminants unchanged) exceeds its family-wise threshold (alpha 0.01/12 per test) set on that habit null. Decision rule (brief): if B1 is not called against the best-fitting habit null, the modulo call is explained by those habits, band by power (the weaker of the M3 and fitted-genuine any-test power at those thresholds); if it is still called, the modulo excess is not explained by these habits, and whether genuine DoI encodings share B1's habit shares decides what it means. The same rule is applied to B1 part 2 and B1[207:]. Results against all seven habit nulls are reported; where the AIC-best model and the fullest model (parity + round + far-out) disagree, both are stated and the decision follows the AIC-best.

### 4.1 Habit fits

Habit shares are given as even / multiples of 5 / of 10 / of 20 / count above 1312. 'No habit' is M8.38's null itself (fresh draws). Parameters are per base kind (F_post; F_human). AIC = D + 2k summed over the two kinds.

**B1 (520)** (count window ±2):

| model | fitted parameters (F_post ; F_human) | mean habit shares (F_post ; F_human) | P(count in window) | AIC |
|---|---|---|---|---|
| target |  | 59.0% / 20.0% / 13.1% / 8.5% / 11 |  |  |
| no habit |  | 50.6% / 20.2% / 10.0% / 5.2% / 13.2 ; 50.1% / 19.7% / 9.2% / 4.7% / 13.9 |  | 18.0 |
| parity **(best)** | q = 0.169 ; q = 0.187 | 58.9% / 20.1% / 11.7% / 6.0% / 13.2 ; 59.4% / 19.5% / 10.9% / 5.5% / 13.9 | 0.16 ; 0.15 | -35.9 |
| round | r5 = 0.000, r10 = 0.033 ; r5 = 0.000, r10 = 0.046 | 52.2% / 22.8% / 13.0% / 6.6% / 13.2 ; 52.4% / 23.4% / 13.3% / 6.7% / 13.9 | 0.16 ; 0.15 | -2.1 |
| far-out | f = 0.010 ; f = 0.010 | 50.6% / 20.2% / 10.0% / 5.2% / 17.6 ; 50.1% / 19.7% / 9.2% / 4.7% / 19.0 | 0.40 ; 0.37 | 15.2 |
| parity + round | q = 0.148, r5 = 0.000, r10 = 0.021 ; q = 0.161, r5 = 0.000, r10 = 0.028 | 58.8% / 21.8% / 13.3% / 6.8% / 13.2 ; 59.3% / 21.7% / 13.1% / 6.6% / 13.9 | 0.16 ; 0.15 | -34.9 |
| parity + far-out | q = 0.168, f = 0.009 ; q = 0.186, f = 0.008 | 58.9% / 20.1% / 11.7% / 6.0% / 17.3 ; 59.4% / 19.5% / 10.9% / 5.5% / 17.7 | 0.40 ; 0.36 | -35.3 |
| round + far-out | r5 = 0.000, r10 = 0.035, f = 0.012 ; r5 = 0.000, r10 = 0.042, f = 0.009 | 52.4% / 23.0% / 13.2% / 6.7% / 18.5 ; 52.2% / 23.1% / 13.0% / 6.5% / 18.2 | 0.39 ; 0.37 | -3.4 |
| parity + round + far-out | q = 0.148, r5 = 0.000, r10 = 0.021, f = 0.009 ; q = 0.161, r5 = 0.000, r10 = 0.028, f = 0.007 | 58.8% / 21.8% / 13.3% / 6.8% / 17.1 ; 59.3% / 21.8% / 13.2% / 6.6% / 17.5 | 0.40 ; 0.36 | -34.2 |

**B1 part 2 = B1[206:] (314)** (count window ±1):

| model | fitted parameters (F_post ; F_human) | mean habit shares (F_post ; F_human) | P(count in window) | AIC |
|---|---|---|---|---|
| target |  | 59.6% / 17.5% / 11.1% / 7.0% / 5 |  |  |
| no habit |  | 49.2% / 18.7% / 8.5% / 4.1% / 7.0 ; 49.7% / 19.2% / 8.7% / 4.2% / 7.7 |  | 0.9 |
| parity | q = 0.200 ; q = 0.194 | 59.4% / 18.6% / 10.5% / 5.1% / 7.0 ; 59.5% / 19.0% / 10.5% / 5.1% / 7.7 | 0.03 ; 0.03 | -38.4 |
| round | r5 = 0.000, r10 = 0.028 ; r5 = 0.000, r10 = 0.028 | 50.6% / 20.9% / 11.0% / 5.3% / 7.0 ; 51.1% / 21.5% / 11.2% / 5.4% / 7.7 | 0.03 ; 0.03 | -0.4 |
| far-out | f = 0.019 ; f = 0.015 | 49.2% / 18.7% / 8.6% / 4.2% / 12.9 ; 49.7% / 19.2% / 8.7% / 4.2% / 12.2 | 0.34 ; 0.31 | -5.5 |
| parity + round | q = 0.197, r5 = 0.000, r10 = 0.011 ; q = 0.194, r5 = 0.000, r10 = 0.011 | 59.7% / 19.5% / 11.4% / 5.6% / 7.0 ; 59.9% / 19.9% / 11.4% / 5.5% / 7.7 | 0.03 ; 0.03 | -31.0 |
| parity + far-out **(best)** | q = 0.200, f = 0.017 ; q = 0.200, f = 0.017 | 59.4% / 18.7% / 10.5% / 5.1% / 12.3 ; 59.8% / 19.0% / 10.6% / 5.1% / 12.6 | 0.34 ; 0.32 | -44.1 |
| round + far-out | r5 = 0.000, r10 = 0.028, f = 0.019 ; r5 = 0.000, r10 = 0.029, f = 0.015 | 50.6% / 20.9% / 11.0% / 5.3% / 12.9 ; 51.2% / 21.6% / 11.4% / 5.5% / 11.9 | 0.34 ; 0.31 | -5.8 |
| parity + round + far-out | q = 0.197, r5 = 0.000, r10 = 0.005, f = 0.017 ; q = 0.194, r5 = 0.000, r10 = 0.012, f = 0.017 | 59.4% / 19.0% / 10.9% / 5.3% / 12.3 ; 60.0% / 20.0% / 11.6% / 5.6% / 12.6 | 0.34 ; 0.32 | -36.5 |

**B1[207:] (313)** (count window ±1):

| model | fitted parameters (F_post ; F_human) | mean habit shares (F_post ; F_human) | P(count in window) | AIC |
|---|---|---|---|---|
| target |  | 59.4% / 17.6% / 11.2% / 7.0% / 5 |  |  |
| no habit |  | 49.2% / 18.7% / 8.6% / 4.1% / 7.2 ; 49.7% / 19.3% / 8.7% / 4.2% / 7.0 |  | -3.0 |
| parity | q = 0.197 ; q = 0.186 | 59.2% / 18.7% / 10.5% / 5.1% / 7.2 ; 59.1% / 19.0% / 10.4% / 5.0% / 7.0 | 0.03 ; 0.03 | -38.2 |
| round | r5 = 0.000, r10 = 0.024 ; r5 = 0.000, r10 = 0.025 | 50.4% / 20.7% / 10.8% / 5.2% / 7.2 ; 50.9% / 21.3% / 10.9% / 5.3% / 7.0 | 0.03 ; 0.03 | -2.0 |
| far-out | f = 0.018 ; f = 0.019 | 49.2% / 18.7% / 8.5% / 4.1% / 12.2 ; 49.7% / 19.3% / 8.7% / 4.2% / 12.6 | 0.37 ; 0.33 | -10.8 |
| parity + round | q = 0.197, r5 = 0.000, r10 = 0.004 ; q = 0.184, r5 = 0.000, r10 = 0.009 | 59.4% / 19.0% / 10.9% / 5.3% / 7.2 ; 59.4% / 19.8% / 11.2% / 5.4% / 7.0 | 0.03 ; 0.03 | -30.8 |
| parity + far-out **(best)** | q = 0.198, f = 0.017 ; q = 0.186, f = 0.018 | 59.3% / 18.6% / 10.5% / 5.1% / 12.0 ; 59.1% / 19.1% / 10.4% / 5.0% / 12.2 | 0.37 ; 0.35 | -44.2 |
| round + far-out | r5 = 0.000, r10 = 0.024, f = 0.018 ; r5 = 0.000, r10 = 0.026, f = 0.024 | 50.4% / 20.6% / 10.7% / 5.2% / 12.2 ; 51.0% / 21.4% / 11.1% / 5.3% / 14.1 | 0.37 ; 0.25 | -9.9 |
| parity + round + far-out | q = 0.197, r5 = 0.000, r10 = 0.006, f = 0.017 ; q = 0.186, r5 = 0.000, r10 = 0.009, f = 0.018 | 59.5% / 19.1% / 11.0% / 5.3% / 12.0 ; 59.5% / 19.8% / 11.2% / 5.4% / 12.2 | 0.37 ; 0.35 | -36.7 |

### 4.2 M8.38's frozen tests against the habit nulls

Share of 10,000 habit-null sequences called genuine by M8.38's frozen tests (its discriminants and thresholds unchanged; family-wise α = 0.01 over 12 tests). M8.38's own null gives 1% for 'any test' by construction.

**B1 (520)**:

| habit model | summary | modulo | all pooled | count: moduli | any test | any (F_post) | any (F_human) |
|---|---|---|---|---|---|---|---|
| parity | 0% | 22% | 4% | 32% | 38% | 45% | 31% |
| round | 0% | 1% | 0% | 0% | 2% | 4% | 1% |
| far-out | 0% | 0% | 0% | 0% | 1% | 1% | 0% |
| parity + round | 0% | 26% | 4% | 30% | 39% | 47% | 31% |
| parity + far-out | 0% | 22% | 4% | 32% | 37% | 45% | 30% |
| round + far-out | 0% | 1% | 1% | 0% | 2% | 4% | 1% |
| parity + round + far-out | 0% | 27% | 4% | 30% | 39% | 47% | 32% |

**B1 part 2 = B1[206:] (314)**:

| habit model | summary | modulo | all pooled | count: moduli | any test | any (F_post) | any (F_human) |
|---|---|---|---|---|---|---|---|
| parity | 0% | 4% | 0% | 2% | 6% | 10% | 1% |
| round | 0% | 0% | 0% | 0% | 1% | 1% | 0% |
| far-out | 35% | 0% | 4% | 0% | 37% | 35% | 38% |
| parity + round | 0% | 4% | 0% | 2% | 6% | 10% | 1% |
| parity + far-out | 34% | 4% | 12% | 2% | 40% | 45% | 36% |
| round + far-out | 35% | 0% | 3% | 0% | 37% | 35% | 38% |
| parity + round + far-out | 34% | 3% | 12% | 2% | 40% | 45% | 35% |

**B1[207:] (313)**:

| habit model | summary | modulo | all pooled | count: moduli | any test | any (F_post) | any (F_human) |
|---|---|---|---|---|---|---|---|
| parity | 0% | 4% | 1% | 6% | 8% | 14% | 2% |
| round | 0% | 0% | 0% | 0% | 1% | 1% | 1% |
| far-out | 31% | 0% | 4% | 0% | 33% | 35% | 30% |
| parity + round | 0% | 4% | 1% | 6% | 9% | 15% | 2% |
| parity + far-out | 33% | 4% | 17% | 6% | 42% | 48% | 36% |
| round + far-out | 27% | 0% | 4% | 0% | 28% | 35% | 22% |
| parity + round + far-out | 33% | 4% | 17% | 6% | 42% | 48% | 36% |

### 4.3 New family-wise thresholds from the habit nulls, and power

Thresholds at α = 0.01/12 per test on each habit null (the discriminants are M8.38's, unchanged; only the thresholds move). Power = share of M8.38's planted genuine encodings called genuine by any test at these thresholds: M3 encoders (4,000; DoI and period book, word and letter count, table and scanning encoders) / genuine encoders fitted to B1 part 2 (2,000). Band if not called = the weaker of the two.

**B1 (520)** (M8.38's thresholds: power 96% / 61%):

| habit null | thr summary | thr modulo | thr all | thr count: moduli | null rate (any) | power M3 / fitted genuine | band if not called |
|---|---|---|---|---|---|---|---|
| parity **(best)** | 1.12 | 4.89 | 13.27 | 17 | 1% | 92% / 40% | too weak to decide (40%) |
| round | 1.13 | 3.77 | 11.42 | 13 | 1% | 94% / 49% | too weak to decide (49%) |
| far-out | 0.69 | 3.09 | 10.38 | 11 | 1% | 96% / 64% | evidence against (64%) |
| parity + round | 1.12 | 4.96 | 13.72 | 17 | 1% | 92% / 40% | too weak to decide (40%) |
| parity + far-out | 0.75 | 5.04 | 13.65 | 17 | 1% | 92% / 48% | too weak to decide (48%) |
| round + far-out | 0.70 | 3.77 | 11.60 | 13 | 1% | 95% / 57% | evidence against (57%) |
| parity + round + far-out | 0.75 | 5.08 | 13.58 | 17 | 1% | 93% / 48% | too weak to decide (48%) |

**B1 part 2 = B1[206:] (314)** (M8.38's thresholds: power 91% / 13%):

| habit null | thr summary | thr modulo | thr all | thr count: moduli | null rate (any) | power M3 / fitted genuine | band if not called |
|---|---|---|---|---|---|---|---|
| parity | 3.33 | 4.01 | 11.34 | 17 | 1% | 89% / 8% | too weak to decide (8%) |
| round | 3.33 | 2.71 | 9.76 | 12 | 1% | 92% / 19% | too weak to decide (19%) |
| far-out | 4.90 | 2.88 | 14.01 | 13 | 1% | 86% / 11% | too weak to decide (11%) |
| parity + round | 3.33 | 3.98 | 11.35 | 16 | 1% | 89% / 9% | too weak to decide (9%) |
| parity + far-out **(best)** | 4.90 | 4.05 | 15.59 | 17 | 1% | 82% / 7% | too weak to decide (7%) |
| round + far-out | 4.89 | 2.68 | 13.78 | 12 | 1% | 87% / 13% | too weak to decide (13%) |
| parity + round + far-out | 4.86 | 4.03 | 15.54 | 16 | 1% | 82% / 7% | too weak to decide (7%) |

**B1[207:] (313)** (M8.38's thresholds: power 92% / 17%):

| habit null | thr summary | thr modulo | thr all | thr count: moduli | null rate (any) | power M3 / fitted genuine | band if not called |
|---|---|---|---|---|---|---|---|
| parity | 3.29 | 4.00 | 12.11 | 17 | 1% | 88% / 7% | too weak to decide (7%) |
| round | 3.29 | 2.63 | 10.06 | 13 | 1% | 93% / 18% | too weak to decide (18%) |
| far-out | 4.81 | 2.91 | 14.14 | 12 | 1% | 87% / 11% | too weak to decide (11%) |
| parity + round | 3.29 | 4.00 | 12.23 | 17 | 1% | 88% / 6% | too weak to decide (6%) |
| parity + far-out **(best)** | 4.95 | 3.98 | 15.83 | 16 | 1% | 82% / 6% | too weak to decide (6%) |
| round + far-out | 4.76 | 2.66 | 13.85 | 11 | 1% | 88% / 14% | too weak to decide (14%) |
| parity + round + far-out | 4.95 | 3.98 | 15.95 | 17 | 1% | 82% / 6% | too weak to decide (6%) |

Per-test power at the best-fitting habit null's thresholds (M3 / fitted genuine):

| test | B1 (520), parity | B1 part 2 = B1[206:] (314), parity + far-out | B1[207:] (313), parity + far-out |
|---|---|---|---|
| N, mean, sigma, range | 29% / 26% | 0% / 0% | 0% / 0% |
| runs up and down | 43% / 0% | 41% / 0% | 36% / 0% |
| log sort fit | 40% / 17% | 5% / 5% | 5% / 5% |
| autoregression | 30% / 1% | 24% / 0% | 24% / 0% |
| Kasiski | 33% / 0% | 28% / 0% | 29% / 0% |
| modulo reductions | 14% / 0% | 13% / 0% | 14% / 0% |
| mod-26 and cross-sum | 10% / 1% | 4% / 1% | 6% / 0% |
| all pooled | 83% / 13% | 59% / 0% | 59% / 0% |
| count: frames | 0% / 0% | 0% / 0% | 0% / 0% |
| count: divisors | 0% / 0% | 0% / 0% | 0% / 0% |
| count: moduli | 36% / 6% | 29% / 1% | 31% / 1% |
| count: runs >= 7 | 46% / 0% | 46% / 0% | 45% / 0% |

### 4.4 Where the habit could come from (descriptive, frozen with the rest)

**Beale's DoI numbering** (1..1312): of all positions 50.0% are even, 20.0% multiples of 5, 10.0% of 10, 5.0% of 20. The printed markers (every tenth word up to 810) are the multiples of 10. Shares among the positions that carry the ten commonest initials:

| initial | words | even | mult. of 5 | of 10 | of 20 |
|---|---|---|---|---|---|
| t | 254 | 52.4% | 16.9% | 8.3% | 4.3% |
| a | 164 | 48.8% | 16.5% | 9.1% | 2.4% |
| o | 146 | 53.4% | 15.1% | 6.8% | 3.4% |
| h | 77 | 46.8% | 22.1% | 11.7% | 6.5% |
| i | 68 | 45.6% | 13.2% | 7.4% | 2.9% |
| s | 62 | 46.8% | 27.4% | 14.5% | 4.8% |
| p | 61 | 50.8% | 24.6% | 13.1% | 6.6% |
| f | 60 | 53.3% | 26.7% | 16.7% | 8.3% |
| w | 59 | 49.2% | 25.4% | 13.6% | 3.4% |
| c | 53 | 52.8% | 20.8% | 7.5% | 7.5% |

Expected shares for an encoder that picks uniformly among the DoI words with the needed initial, letters weighted by English (Hammer's table) or by B2's plaintext:

| letter weights | even | mult. of 5 | of 10 | of 20 |
|---|---|---|---|---|
| Hammer_English | 45.4% | 20.7% | 9.6% | 5.1% |
| B2_plaintext | 44.8% | 20.8% | 9.4% | 5.1% |

- **B2** (763 numbers): 52.8% / 27.5% / 17.0% / 9.7% / 0; 17.0% of B2's numbers are printed marker words.
- **B3** (618 numbers): 53.1% / 14.1% / 5.2% / 2.9% / 0.

Habit shares of M8.38's planted genuine encodings at B1 (520)'s shape (regenerated with its seeds; 875 per cell), median (5–95%):

| encodings | even | mult. of 5 | of 10 | of 20 | count > 1312 |
|---|---|---|---|---|---|
| book letter count, scanning | 49.8% (46.0%–53.8%) | 20.0% (16.7%–23.8%) | 9.8% (6.9%–13.5%) | 4.8% (3.1%–7.1%) | 285 |
| book letter count, table | 50.0% (41.7%–58.5%) | 19.0% (11.2%–31.3%) | 8.5% (2.5%–21.7%) | 3.5% (0.6%–10.6%) | 1 |
| book word count, scanning | 50.0% (45.7%–54.2%) | 19.8% (16.2%–24.0%) | 9.8% (6.3%–13.8%) | 4.8% (2.9%–7.5%) | 285 |
| book word count, table | 49.6% (39.2%–59.6%) | 18.8% (10.8%–31.9%) | 8.5% (2.3%–21.2%) | 3.7% (0.6%–11.0%) | 2 |
| DoI letter count, scanning encoder | 49.4% (45.4%–53.3%) | 20.4% (17.1%–24.2%) | 9.8% (6.9%–13.3%) | 4.8% (3.1%–6.9%) | 277 |
| DoI letter count, table encoder | 43.8% (37.5%–53.1%) | 16.2% (10.8%–28.6%) | 6.3% (2.3%–18.5%) | 2.5% (0.8%–7.1%) | 1 |
| DoI word count, scanning encoder | 47.3% (43.5%–51.2%) | 20.4% (16.9%–24.0%) | 9.6% (6.5%–12.7%) | 4.8% (3.1%–6.9%) | 0 |
| DoI word count, table encoder | 45.0% (40.2%–52.0%) | 21.7% (15.1%–29.4%) | 7.1% (2.5%–16.5%) | 2.5% (0.6%–8.1%) | 0 |
| plain DoI word-count encoder (uniform choice, no habit) | 45.4% (41.7%–49.2%) | 20.6% (17.7%–23.5%) | 9.6% (7.5%–11.7%) | 5.0% (3.5%–6.7%) | 0 |

Habit shares of M8.38's planted genuine encodings at B1 part 2 = B1[206:] (314)'s shape (regenerated with its seeds; 875 per cell), median (5–95%):

| encodings | even | mult. of 5 | of 10 | of 20 | count > 1312 |
|---|---|---|---|---|---|
| book letter count, scanning | 50.0% (44.9%–54.5%) | 20.1% (15.6%–24.5%) | 9.9% (6.6%–13.7%) | 5.1% (2.9%–7.4%) | 172 |
| book letter count, table | 50.0% (41.1%–58.6%) | 18.8% (11.1%–30.3%) | 8.6% (2.9%–20.7%) | 3.5% (0.6%–10.5%) | 0 |
| book word count, scanning | 50.0% (44.6%–55.1%) | 20.1% (15.3%–24.5%) | 9.9% (6.1%–14.0%) | 4.8% (2.5%–8.0%) | 173 |
| book word count, table | 49.7% (39.4%–60.5%) | 18.8% (10.5%–32.2%) | 8.3% (2.2%–21.8%) | 3.5% (0.3%–11.8%) | 1 |
| DoI letter count, scanning encoder | 49.0% (44.6%–54.5%) | 20.4% (16.2%–25.2%) | 9.9% (6.7%–14.0%) | 4.8% (2.9%–7.3%) | 169 |
| DoI letter count, table encoder | 43.6% (36.6%–53.8%) | 15.9% (10.5%–27.5%) | 6.4% (1.9%–17.8%) | 2.5% (0.6%–7.0%) | 1 |
| DoI word count, scanning encoder | 47.1% (42.0%–51.9%) | 20.1% (15.9%–24.5%) | 9.6% (6.1%–13.4%) | 4.8% (2.9%–7.0%) | 0 |
| DoI word count, table encoder | 45.5% (39.5%–53.2%) | 21.7% (15.0%–30.3%) | 7.3% (2.5%–18.5%) | 2.9% (0.6%–9.6%) | 0 |
| plain DoI word-count encoder (uniform choice, no habit) | 45.5% (40.8%–50.3%) | 20.4% (16.9%–24.2%) | 9.6% (7.0%–12.4%) | 5.1% (3.2%–7.0%) | 0 |

## 5. Result (the real pass)

Scored 2026-12-06T00:35:20, after the freeze commit.

**B1 (520)**: scores summary -0.51, modulo 4.85, all pooled 11.52, significant moduli 13. **Not called against the best-fitting habit null (P): the calls are explained by these habits; band too weak to decide (power 0.40).**

| habit null | called by (habit-null thresholds) | p summary | p modulo | p all pooled | p count: moduli |
|---|---|---|---|---|---|
| parity **(best)** | none | 0.8947 | 0.0010 | 0.0059 | 0.0591 |
| round | modulo reductions, all pooled, count: moduli | 0.8963 | 0.0001 | 0.0009 | 0.0009 |
| far-out | modulo reductions, all pooled, count: moduli | 0.6917 | 0.0001 | 0.0002 | 0.0002 |
| parity + round | none | 0.8962 | 0.0021 | 0.0082 | 0.0597 |
| parity + far-out | none | 0.7350 | 0.0013 | 0.0069 | 0.0590 |
| round + far-out | modulo reductions, count: moduli | 0.6926 | 0.0001 | 0.0010 | 0.0006 |
| parity + round + far-out | none | 0.7441 | 0.0019 | 0.0084 | 0.0593 |

**B1 part 2 = B1[206:] (314)**: scores summary 3.52, modulo 3.01, all pooled 9.56, significant moduli 8. **Not called against the best-fitting habit null (PF): the calls are explained by these habits; band too weak to decide (power 0.07).**

| habit null | called by (habit-null thresholds) | p summary | p modulo | p all pooled | p count: moduli |
|---|---|---|---|---|---|
| parity | N, mean, sigma, range | 0.0006 | 0.0290 | 0.0059 | 0.2240 |
| round | N, mean, sigma, range, modulo reductions | 0.0006 | 0.0005 | 0.0012 | 0.0050 |
| far-out | modulo reductions | 0.1552 | 0.0005 | 0.0681 | 0.0060 |
| parity + round | N, mean, sigma, range | 0.0006 | 0.0292 | 0.0063 | 0.2492 |
| parity + far-out **(best)** | none | 0.1580 | 0.0267 | 0.1970 | 0.2355 |
| round + far-out | modulo reductions | 0.1616 | 0.0003 | 0.0633 | 0.0047 |
| parity + round + far-out | none | 0.1562 | 0.0241 | 0.1972 | 0.2410 |

**B1[207:] (313)**: scores summary 3.54, modulo 2.92, all pooled 9.61, significant moduli 8. **Not called against the best-fitting habit null (PF): the calls are explained by these habits; band too weak to decide (power 0.06).**

| habit null | called by (habit-null thresholds) | p summary | p modulo | p all pooled | p count: moduli |
|---|---|---|---|---|---|
| parity | N, mean, sigma, range | 0.0005 | 0.0398 | 0.0112 | 0.2036 |
| round | N, mean, sigma, range, modulo reductions | 0.0005 | 0.0004 | 0.0021 | 0.0051 |
| far-out | modulo reductions | 0.1383 | 0.0008 | 0.0650 | 0.0054 |
| parity + round | N, mean, sigma, range | 0.0005 | 0.0408 | 0.0118 | 0.2188 |
| parity + far-out **(best)** | none | 0.1487 | 0.0410 | 0.2319 | 0.2046 |
| round + far-out | modulo reductions | 0.1095 | 0.0005 | 0.0583 | 0.0040 |
| parity + round + far-out | none | 0.1487 | 0.0392 | 0.2363 | 0.2225 |

Share of M8.38's planted genuine encodings (by key and encoder) and of the plain DoI encoder whose habit share is at least the cipher's (descriptive, computed after the freeze):

**B1 (520)**:

| encodings | even ≥ | mult. 5 ≥ | mult. 10 ≥ | mult. 20 ≥ |
|---|---|---|---|---|
| book letter count, scanning | 0.1% | 50.6% | 7.5% | 0.7% |
| book letter count, table | 4.8% | 43.8% | 27.5% | 12.7% |
| book word count, scanning | 0.0% | 49.3% | 9.7% | 0.8% |
| book word count, table | 6.4% | 42.6% | 25.5% | 12.3% |
| DoI letter count, scanning encoder | 0.0% | 57.9% | 6.9% | 0.3% |
| DoI letter count, table encoder | 0.7% | 25.3% | 16.1% | 2.7% |
| DoI word count, scanning encoder | 0.0% | 58.6% | 4.3% | 0.1% |
| DoI word count, table encoder | 0.0% | 63.7% | 14.6% | 4.2% |
| plain DoI encoder (no habit) | 0.0% | 62.5% | 0.7% | 0.1% |

**B1 part 2 = B1[206:] (314)**:

| encodings | even ≥ | mult. 5 ≥ | mult. 10 ≥ | mult. 20 ≥ |
|---|---|---|---|---|
| book letter count, scanning | 0.0% | 84.5% | 34.2% | 10.9% |
| book letter count, table | 3.5% | 60.3% | 37.7% | 18.5% |
| book word count, scanning | 0.1% | 81.4% | 33.6% | 12.9% |
| book word count, table | 6.9% | 57.8% | 35.7% | 21.1% |
| DoI letter count, scanning encoder | 0.0% | 88.9% | 31.4% | 8.5% |
| DoI letter count, table encoder | 0.9% | 38.3% | 23.3% | 5.1% |
| DoI word count, scanning encoder | 0.0% | 84.9% | 24.9% | 7.5% |
| DoI word count, table encoder | 0.1% | 83.1% | 25.9% | 11.4% |
| plain DoI encoder (no habit) | 0.0% | 90.9% | 20.4% | 7.4% |

**Reading.** B1 is not called against the best-fitting habit null (parity) nor against any habit null that includes parity (parity + round, parity + far-out, parity + round + far-out). It is still called by modulo (and the pooled discriminant and Hammer's moduli count) against round, far-out and round + far-out: those layers do not touch the even share, and the frozen modulo test keys on residue 2 first (M8.38 §6.1: z = 11.8 at m = 2). B1 part 2 and `B1[207:]` are called by summary against every habit null without the far-out layer and by modulo against every habit null without parity; the best-fitting null (parity + far-out) and the fullest one call neither.

Habit shares B1 still does not match under the best-fitting null: the share of parity-null sequences with at least B1's even share is 56%, multiples of 5 45%, of 10 8.9%, of 20 0.8% (fullest model: 54%, 88%, 50%, 4.8%). 41% of parity-null B1 sequences reach 95% of 2,906 (the fitted part-1 model already draws far numbers); for part 2 under parity + far-out, 37%.

**The DoI source comparison.** Shares of DoI-keyed genuine encodings at least as even as B1: 0% (DoI word count, both encoders; plain DoI encoder), 0%–0.7% (DoI letter count). For part 2 (59.6% even): 0%–0.1% DoI word count, 0% plain. A genuine DoI encoder would show B1's multiple-of-10 share often (table encoder: 15% of encodings at B1's length, 26% at part 2's; through the printed markers), but not its even preference.

## 6. Band

| target | best-fitting habit null | called? | power M3 / fitted genuine | band (H259) |
|---|---|---|---|---|
| B1 (520) | parity (q = 0.17 / 0.19) | no | 92% / 40% | too weak to decide |
| B1 part 2 = `B1[206:]` (314) | parity + far-out (q = 0.20, f = 0.017) | no | 82% / 7% | too weak to decide |
| `B1[207:]` (313) | parity + far-out (q = 0.20 / 0.19, f = 0.017 / 0.018) | no | 82% / 6% | too weak to decide |

Under the decision rule the calls M8.38 reported on B1 and B1 part 2 are explained by these habits. The band is set by the weaker control: Hammer's battery calls most M3 genuine encodings genuine against the habit nulls, but few of the genuine encoders fitted to B1 part 2's shape, so H259 is **too weak to decide**: B1's numbers fit a fabricator who prefers even numbers, and these tests cannot tell that fabricator from a genuine encoder of B1's shape. M8.38's band for B3 (closed) is unaffected. Coverage: the seven pre-specified habit layers on M8.38's two null kinds; M8.38's 12 tests; key length 1312.


## 7. Deviations

Interpretations fixed before the freeze (none after it):

- *Round layer.* The brief's "nearest multiple of 5 or 10" is implemented with two probabilities, r10 (nearest multiple of 10) and r5 (nearest multiple of 5), so both readings are inside one model. The fits put r5 at 0 for every target.
- *Count above 1312.* The base null's count is bimodal (64% of part-2 fakes have none, others dozens), so it enters the fit as the empirical probability of falling within ±w of the target's count, not as a Gaussian term. The four shares enter as a Gaussian synthetic likelihood.
- *Best-fitting model* is the smallest AIC (D + 2k over both base kinds). For B1 this is parity alone; parity + round and parity + round + far-out fit the shares slightly better but not by enough for their extra parameters. The result is the same under all three.
- *Fresh draws.* The habit nulls are built on new base draws (new seeds), not on M8.38's calibration sequences. M8.38's posterior cache is in its own folder; this workstream writes its posterior draws to `data/derived/b1_number_habits/post/`.
- *Controls.* As in M8.38, the fitted genuine control for B1 is the genuine encoders fitted to B1 part 2, run at B1's length. M8.38's planted controls were regenerated with its seeds for the habit-share comparison and checked against its frozen simulation file.
- *After the freeze, descriptive only:* the upper-tail shares in section 5 (B1's habit shares among DoI encodings and the habit nulls).


## 8. What would change the verdict

- A genuine encoder fitted to the whole of B1 (or to part 1) rather than to part 2: the 40% power for B1 comes from genuine encoders fitted to part 2's shape, which the battery separates poorly from habit fakes. A control the tests separate better would move B1's band.
- A test that sees what the parity habit does not reproduce: B1's 8.5% multiples of 20 (0.8% of parity-habit fakes). A pre-registered habit with a preference for multiples of 20 (or for the DoI's printed markers at 20, 40, ...) and a test aimed at it would say whether that residue is a second habit or something else.
- A real hand-made sequence from 1820–1885 with a known maker (Hammer's CS, NS, HS card decks, if found) would show whether an even preference of 59% is a plausible human habit; `results/human_random.md`'s published benchmarks are digit habits, not parity.
- A key text whose numbering is itself even-heavy for common initials would reopen a genuine source for the habit; Beale's DoI is not one.


## Files

- Code: `beale/m841_b1_habits.py` (runner), `beale/m841_report.py` (this report).
- Data: `data/derived/b1_number_habits/` (`base/` pools, `fits.json`, `sims/`, `calib.json`, `source.json`, `frozen.json`, `real.json`, `run.log`).
- Rebuild: `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m841_b1_habits base|fit|sims|calib|source`, then `freeze`, commit, `score`, `report`.
