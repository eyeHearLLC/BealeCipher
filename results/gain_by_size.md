Status: done (2026-12-06). The pooled refinement gain threshold does misfire in books under 1,000 starts, and I recommend replacing it by thresholds per book size. No stored K = 0 candidate survives them. Analysis plan frozen at 2026-12-06 19:04:26 (commit 73d883a), before any number below was computed.

# M8.52 (H270): the refinement gain threshold by book size

## Where we landed

- **The audit's figures reproduce exactly** with my own module: 48 B3 gains at or above 2.5 among the stored K = 0 candidates, where the pooled fitted tail expects 11.84; 39 of the 48 in books with under 1,000 starts; 0 and 5 stored flags at the pooled thresholds; and the edition-drift power of 0.752 / 0.359 (same copy, prose, Beale's slips) and 0.444 / 0.065 (period edition, names) from the stored trials.
- **The misfire is real and it is a short-book effect.** In books with 30 to 999 starts the null gain has mean 0.97 (B3) and 0.50 (B1 part 2) against 0.52 and 0.19 in books of 20,000 words or more, and its 99th percentile is 2.42 against 1.47 (B3). The stratified null predicts 27 / 23 / 10 B3 candidates at or above 2.5 in the short / mid / large strata; the stored candidates have 36 / 7 / 2 (and 3 in books with under 30 starts). So the short-book count is what the short-book null predicts, and the shuffled null over-predicts the mid and large strata (it is conservative there).
- **Thresholds per stratum (family-wise alpha 0.01 over the whole K = 0 family, 95% bootstrap interval):**

| Target | under 1,000 starts | 1,000 starts to 20,000 words | 20,000 words and more | pooled (stored) |
|---|---|---|---|---|
| B3 | **6.51** (6.25-6.76) | **4.55** (4.38-4.75) | **3.87** (3.75-4.00) | 3.71 |
| B1 part 2 | **5.50** (5.37-5.65) | **4.10** (3.96-4.25) | **3.55** (3.43-3.67) | 3.59 |

  Books with fewer than 30 starts cannot be tested by refinement at all: their z is built from fewer than 30 values and blows up (the stored gains reach 10^11). B3 has 68 such candidates and B1 part 2 has 154; they include all five B1 part 2 candidates flagged at the pooled threshold, and the blind challenge's short-text false flags (books with 1-7 starts).
- **Re-flagging: no stored K = 0 candidate survives, so there is nothing to send through A1-A7.** The largest stored gains are 3.54 / 2.88 / 3.03 for B3 (short / mid / large) against thresholds 6.51 / 4.55 / 3.87, and 3.15 / 2.53 / 2.75 for B1 part 2 against 5.50 / 4.10 / 3.55. No candidate even passes the weaker thresholds (the stratum's own family, or the exponential tail alone).
- **Power:** re-scoring the stored edition-drift trials (all hosts of 20,000 words or more) at the large-stratum thresholds moves no cell by more than 0.02 (headline cells: B3 0.44 to 0.43, B1 part 2 0.07 to 0.07). No stored trial has a host under 20,000 words, so for the short and mid strata I planted new keys (500 per cell). At Beale's slip rate and the stratified thresholds the power is B3 0.76 / 0.74 / 0.68 and B1 part 2 0.38 / 0.40 / 0.30 (short / mid / large); with no slips it is 0.97 or more everywhere. Short books are not harder to find a key in (the key's start reaches the book's top 3 in 92% of short-host B3 trials against 73% in large hosts); against the pooled threshold the stratified one costs power mainly in the short stratum (B3 0.85 to 0.76, B1 part 2 0.56 to 0.38) and a little in the mid stratum (B3 0.76 to 0.74, B1 part 2 0.44 to 0.40).
- **The pooled thresholds should be replaced (rule D1).** At the pooled 3.709 / 3.59 the expected number of false flags over the K = 0 family, from the stratified null, is 0.78 (B3) and 0.14 (B1 part 2), against the 0.02 the rule allows (nominal 0.01). About 0.61 of the B3 figure comes from books under 1,000 starts. In books of 20,000 words or more the stratified and pooled values differ by under 0.2, so the replacement changes nothing for them.

## Question

The refinement of `beale/drift_refine.py` flags a (book, start) when its gain, the refined score minus the best constant-offset score, reaches a threshold. The threshold was fitted on texts of 20,000 words or more. The methods audit (section 3) found 48 B3 gains at or above 2.5 among the stored K = 0 candidates where the pooled tail expects 11.8, 39 of them in books with under 1,000 starts, and the blind challenge had false flags in very short books. Fit a threshold per book-size stratum, re-flag the stored candidates, re-measure planted-key power per stratum, and decide whether the pooled 3.71 / 3.59 should be replaced.

## Design

- **Strata** (per candidate, by its own start count and word count): fewer than 30 starts (untestable, set aside); 30 to 999 starts (short); 1,000 starts or more and under 20,000 words (mid); 20,000 words or more (large).
- **Null.** Shuffled-cipher draws on books that hold no key: a random permutation of the real target's numbers, then the production procedure (the three best raw starts per book and hyphen convention, refined at penalty 30, gain with the book's own mean and sd). 479,760 null candidates in all: 208,200 for B3 and 271,560 for B1 part 2. Every short book in the stream cache (576 and 559 B3 books for the two hyphen conventions; 834 and 829 for B1 part 2) with 40 shuffles each, and 500 random books per convention with 12 shuffles each for the mid and large strata. One process with two numba threads, 58 minutes (19:05 to 20:03).
- **Threshold.** Exponential and generalized Pareto tails fitted above the 95th percentile; the larger solution of P(G > t) = q. Primary level q = 0.01 / K for the target's whole K = 0 family (369,705 B3 and 361,299 B1 part 2 testable candidates), so the family-wise rate over all strata is 0.01 and the per-candidate level is the same in every stratum. Secondary level: 0.01 over the stratum's own family.
- **Re-flag** of the 689,202 stored refined candidates; **power** from the stored edition-drift trials (large hosts) and from newly planted keys (same copy, prose plaintext, one hyphen convention, slips 0 and 0.062) in each stratum.

## Pre-registration (frozen 2026-12-06 19:04:26, before any number below the plan was computed)

Written by `beale/m852_gain_by_size.py freeze` to `data/derived/gain_by_size/frozen.json` (plan hash be1f0f864374a33e) and committed
before the first computation. A change of design after this point is a dated deviation in this report.

**Question.** The gain threshold of the slip refinement was calibrated on texts of 20,000 words or more. In short books it misfires. Fit a threshold per book-size stratum at family-wise alpha = 0.01, re-flag the stored K = 0 candidates against it, re-measure planted-key power per stratum, and decide whether the pooled 3.71 / 3.59 should be replaced.

**What I had seen before freezing.** The structure and sizes of the stored files, the counts of books by start-count bin, the stored K = 0
summary as printed in `results/drift_refine.md` and the head of its top-by-gain list, and the audit's figures. No stratified count, null gain or threshold was used in the design. A smoke test of this code ran in a scratch directory before the freeze (the null on 12 shards
with 6 shuffles, thresholds, a re-flag of 30,000 candidates, power with 300 trials per cell, and the stored-figure reproduction step once). It showed that a Pareto tail
with the Hill estimator overshoots a light-tailed null, so the plan uses the generalized Pareto tail (probability-weighted moments); it also showed that the code runs. Its
numbers are discarded and every reported number is rerun after the freeze. The reproduction step therefore ran once before the freeze; it fixes nothing in the plan.

**Stored files read.** `results/drift_refine_candidates_english_k0.json` (689,202 refined K = 0 candidates for B3 and B1 part 2: id, stat, target, start,
z_scan, z_ref, gain; decode and profile only where gain is at least 1.5); `results/drift_refine_calibration.json` (the pooled null, 226 texts of at least
20,000 words; its synthetic power rows are summaries, with no trial rows); `data/derived/scan_final/results_english_baseline.jsonl` (per book: words,
starts and top-3 per stat and target); `data/derived/edition_drift/power/trials_part*.jsonl` (1,512 planted-key trial units, hosts all 20,000 words or
more, so no stored trial can measure a short or mid host); `data/derived/gpu_streams/` (the scan's own word streams, for the nulls). The blind challenge
is not used for power (10 challenges, long hosts); its calibration fault is the motivation.

**Strata** (by each candidate's own start count and word count):
- untestable: fewer than 30 starts. The z of such a book is built from fewer than 30 values, is bounded by the square root of (starts - 1) and is numerically
  unstable. These candidates are set aside, never flagged by refinement, counted and listed.
- short: 30 to 999 starts. mid: 1,000 starts or more and under 20,000 words. large: 20,000 words or more.
- Diagnostic only: the short stratum split at 300 starts.

**Family.** K for a target and stratum is the number of scan candidates (every book's top-3 starts under both hyphen conventions) counted from the scan snapshot,
all sources. The family of a target is the sum over the three strata.

**Null.** Shuffled-cipher draws on books that hold no key: each draw permutes the real target's number sequence (same numbers, order destroyed) and runs the
production procedure (scan, three best raw starts, refinement at penalty 30 and window 12, gain = z_ref - z_const with the book's own mean and sd).
Short stratum: every (book, hyphen convention) pair, 40 shuffles each. Mid and large strata: 500 books at random per convention, 12 shuffles each.
Seeds: numpy `default_rng([20261206, book id, target, convention])`.

**Threshold.** For each target and stratum, two tail models are fitted to the null gains above their 95th percentile u: an exponential tail (the pooled calibration's
model) and a generalized Pareto tail (probability-weighted moments). The threshold is the larger of the two solutions of P(G > t) = q.
- **Primary level** q = 0.01 / K (K the target's whole family), so the family-wise rate over the whole K = 0 family is 0.01 and every stratum has the same
  per-candidate level. Every flag and decision uses it.
- **Secondary level** q = 0.01 / (the stratum's own K): the literal "alpha 0.01 per stratum". Tabulated; used only to list candidates that pass it but not the primary.
- Intervals: 200 bootstrap resamples of the null books. A stratum is "fit supported" with at least 100 null books and 200 candidates above u.

**Re-flag.** A stored candidate is flagged if it is testable and its gain is at least the primary threshold of its stratum and target. Also tabulated: the secondary
threshold, the exponential-only threshold (the pooled calibration's tail model applied per stratum), the pooled threshold, and gain of at least 2.5; candidates that pass the secondary or the exponential-only
threshold but not the primary are listed as near misses. Any candidate flagged at the primary threshold is a **survivor**: listed with book, start, gain and decode,
reported to the coordinator unscored, and sent through A1-A7 of `results/acceptance_rule.md` in full before anyone calls it anything.
Candidates of the K = 0 shortlist that the stored run did not refine are counted per stratum.

**Reproduction first.** The audit's 48 B3 gains at or above 2.5, the fitted tail's 11.8, the 39 in books under 1,000 starts, and the stored K = 0 flags (0 for B3 at
3.709, 5 for B1 part 2 at 3.59), and the edition-drift detection rates from the stored trials (0.75 / 0.36 same-copy prose slips 0.062; 0.44 / 0.07 period-edition
names slips 0.062) at the pooled thresholds. Counts must be equal, the expected count within 0.1, power within 0.005; if not, I report my numbers and the definition
that reproduces the audit's, and use mine.

**Power.** Stored trials (20,000-word hosts) re-scored at the large stratum's threshold with the edition-drift detection rule. For the short and mid strata no stored
trial exists, so planted keys are generated with the calibration's own functions: 500 trials per target, stratum and slip rate (0 and 0.062), host drawn from the stratum,
prose plaintext from another book, one hyphen convention, numbering on the scanned copy. Detected if z is at least 7 at the candidate, or its rank is at most 3 and its gain
reaches the threshold. Scored at the pooled threshold, the stratified threshold and the scan alone. Wilson 95% intervals. This is the same-copy prose cell; the stored trials
give the drift and name-list cells for the large stratum only.

**Decision rules.**
- D1: replace the pooled thresholds iff the expected number of false flags over the stored family at the pooled threshold, from the stratified null, exceeds 0.02 (twice
  the nominal 0.01) for either target.
- D2: where refinement adds less than 0.05 to the scan-alone power at the stratified threshold, say that refinement is not worth its false-flag cost.
- D3: any survivor is reported at once and the work stops at listing it.
- Bands (closed at 0.80 or more, evidence against 0.50 to 0.80, too weak below 0.50) are descriptive here; the coordinator re-assigns the verdict's bands.

**Budget and limits.** One process, `NUMBA_NUM_THREADS=2`. No download; no edit of the ledger, the verdict, the page or a shared module;
`data/derived/bulk_books/` untouched.

## Results

<!-- tables:start -->
### Reproduction of the audit's figures (my module, stored data)

| Figure | Audit | Mine |
|---|---|---|
| B3 stored K = 0 candidates with gain >= 2.5 | 48 | 48 |
| expected by the pooled fitted tail | 11.8 | 11.84 |
| of the 48, in books under 1,000 starts | 39 | 39 (own stat's start count; 39 by the hyphen-as-one count) |
| stored flags at the pooled threshold, B3 / B1 part 2 | 0 / 5 | 0 / 5 |
| edition-drift power, same copy / prose / slips 0.062, B3 / B1 part 2 | 0.75 / 0.36 | 0.752 / 0.359 |
| edition-drift power, period edition / names / slips 0.062 | 0.44 / 0.07 | 0.444 / 0.065 |

Family sizes: scan shortlist {'B3': 369773, 'B1_part2': 361453} (stored {'B3': 369773, 'B1_part2': 361453}); refined in the stored file {'B3': 348383, 'B1_part2': 340819}.

### Strata, family sizes and null draws

| Target | Stratum | K (scan candidates) | refined in the stored file | not refined (mirror books) | null books | null candidates |
|---|---|---|---|---|---|---|
| B3 | short | 3,672 | 3,405 | 267 | 582 | 136,200 |
| B3 | mid | 91,665 | 84,222 | 7,443 | 985 | 36,000 |
| B3 | large | 274,368 | 260,691 | 13,677 | 994 | 36,000 |
| B3 | untestable | 68 | 65 | 3 | - | - |
| B1_part2 | short | 5,436 | 4,989 | 447 | 856 | 199,560 |
| B1_part2 | mid | 81,495 | 74,988 | 6,507 | 983 | 36,000 |
| B1_part2 | large | 274,368 | 260,691 | 13,677 | 994 | 36,000 |
| B1_part2 | untestable | 154 | 151 | 3 | - | - |

### Thresholds per stratum (gain, family-wise alpha = 0.01)

| Target | Stratum | null gain q99 / q99.9 / max | tail u, xi (95% CI) | **primary threshold** (95% CI) | exponential only | GPD only | secondary (own family) | pooled | fit supported | model / observed above null q99.9 |
|---|---|---|---|---|---|---|---|---|---|---|
| B3 | short | 2.416 / 3.153 / 4.394 | 1.91, -0.049 (-0.10 to -0.01) | **6.512** (6.245-6.764) | 6.512 | 5.373 | 5.042 (4.854-5.222) | 3.709 | yes | 139.6 / 137 |
| B3 | mid | 1.707 / 2.111 / 2.917 | 1.34, -0.087 (-0.16 to -0.02) | **4.548** (4.378-4.745) | 4.548 | 3.324 | 4.238 (4.084-4.416) | 3.709 | yes | 56.3 / 36 |
| B3 | large | 1.466 / 1.811 / 2.55 | 1.15, -0.083 (-0.14 to -0.03) | **3.873** (3.75-4.002) | 3.873 | 2.868 | 3.817 (3.697-3.943) | 3.709 | yes | 55.1 / 36 |
| B1_part2 | short | 1.803 / 2.409 / 3.458 | 1.33, -0.061 (-0.09 to -0.04) | **5.503** (5.367-5.645) | 5.503 | 4.284 | 4.289 (4.188-4.393) | 3.59 | yes | 242.5 / 200 |
| B1_part2 | mid | 1.271 / 1.712 / 2.414 | 0.91, -0.054 (-0.12 to -0.01) | **4.102** (3.964-4.251) | 4.102 | 3.248 | 3.771 (3.647-3.903) | 3.59 | yes | 47.4 / 36 |
| B1_part2 | large | 1.028 / 1.447 / 1.993 | 0.71, -0.090 (-0.15 to -0.04) | **3.549** (3.429-3.674) | 3.549 | 2.442 | 3.495 (3.377-3.617) | 3.59 | yes | 43.1 / 36 |

### False flags on the stored K = 0 candidates (real ciphers against books with no key)

Observed = stored candidates at or above the threshold; expected = the null's model rate times the stored candidates in the stratum (for the primary level, 0.01 x n / K).

| Target | Stratum | stored candidates | gain >= 2.5: obs / exp | >= pooled: obs / exp | >= primary (exp. only): obs | >= primary: obs / exp | >= secondary: obs | max gain |
|---|---|---|---|---|---|---|---|---|
| B3 | short | 3,405 | 36 / 27.29 | 0 / 0.61 | 0 | 0 / 9e-05 | 0 | 3.54 |
| B3 | mid | 84,222 | 7 / 22.86 | 0 / 0.099 | 0 | 0 / 0.00228 | 0 | 2.88 |
| B3 | large | 260,691 | 2 / 10.29 | 0 / 0.017 | 0 | 0 / 0.00705 | 0 | 3.03 |
| B3 | untestable (set aside) | 65 | 3 / - | 0 / - | - | - | - | 2.77 |
| B1_part2 | short | 4,989 | 1 / 4.43 | 0 / 0.103 | 0 | 0 / 0.00014 | 0 | 3.15 |
| B1_part2 | mid | 74,988 | 1 / 2.83 | 0 / 0.021 | 0 | 0 / 0.00208 | 0 | 2.53 |
| B1_part2 | large | 260,691 | 1 / 1.49 | 0 / 0.006 | 0 | 0 / 0.00722 | 0 | 2.75 |
| B1_part2 | untestable (set aside) | 151 | 10 / - | 5 / - | - | - | - | 1.67e+11 |

Expected false flags over the whole family at the **pooled** threshold, from the stratified null (D1 asks for at most 0.02):

| Target | E_pool (larger tail model) | E_pool (exponential only) | D1: replace the pooled threshold? |
|---|---|---|---|
| B3 | 0.7834 | 0.7834 | yes |
| B1_part2 | 0.1405 | 0.1405 | yes |

### Re-flagged candidates

Survivors at the primary thresholds: **0**. Near misses (pass the secondary or the exponential-only threshold, not the primary): 0.


### Power of planted keys

**Stored edition-drift trials (hosts of 20,000 words or more), keyed pairs pooled, 460 trials per cell.** Detection as the pipeline's own rule, either hyphen convention.

| Target | Cell (copy / plaintext / slips) | pooled threshold | large-stratum threshold | scan alone (z >= 7) |
|---|---|---|---|---|
| B3 | same/prose/0 | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| B3 | same/prose/0.062 | 0.75 (0.71-0.79) | 0.75 (0.71-0.79) | 0.41 (0.36-0.45) |
| B3 | same/names/0 | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| B3 | same/names/0.062 | 0.61 (0.56-0.65) | 0.60 (0.55-0.64) | 0.27 (0.24-0.32) |
| B3 | period/prose/0 | 0.81 (0.77-0.84) | 0.81 (0.77-0.84) | 0.68 (0.63-0.72) |
| B3 | period/prose/0.062 | 0.59 (0.54-0.63) | 0.58 (0.54-0.63) | 0.28 (0.25-0.33) |
| B3 | period/names/0 | 0.76 (0.72-0.80) | 0.76 (0.72-0.80) | 0.63 (0.59-0.67) |
| B3 | period/names/0.062 | 0.44 (0.40-0.49) | 0.43 (0.39-0.48) | 0.18 (0.15-0.22) |
| B1_part2 | same/prose/0 | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| B1_part2 | same/prose/0.062 | 0.36 (0.32-0.40) | 0.36 (0.32-0.40) | 0.11 (0.09-0.15) |
| B1_part2 | same/names/0 | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| B1_part2 | same/names/0.062 | 0.12 (0.10-0.16) | 0.13 (0.10-0.16) | 0.03 (0.02-0.05) |
| B1_part2 | period/prose/0 | 0.66 (0.62-0.70) | 0.67 (0.62-0.71) | 0.48 (0.43-0.52) |
| B1_part2 | period/prose/0.062 | 0.22 (0.18-0.26) | 0.22 (0.18-0.26) | 0.06 (0.04-0.09) |
| B1_part2 | period/names/0 | 0.52 (0.47-0.56) | 0.52 (0.47-0.56) | 0.38 (0.33-0.42) |
| B1_part2 | period/names/0.062 | 0.07 (0.05-0.09) | 0.07 (0.05-0.09) | 0.02 (0.01-0.04) |

**Generated planted keys, same copy, prose plaintext, one hyphen convention.** 500 trials per cell; the band is the acceptance rule's C band of the stratified power, descriptive only.

| Target | Stratum | Slips | scan alone | at the pooled threshold | at the stratified threshold (value) | at exponential-only | band (stratified) |
|---|---|---|---|---|---|---|---|
| B3 | short | 0.000 | 0.97 (0.96-0.98) | 0.97 (0.96-0.98) | 0.97 (0.96-0.98) (6.512) | 0.97 (0.96-0.98) (6.512) | closed |
| B3 | short | 0.062 | 0.35 (0.31-0.39) | 0.85 (0.82-0.88) | 0.76 (0.72-0.80) (6.512) | 0.76 (0.72-0.80) (6.512) | evidence against |
| B3 | mid | 0.000 | 0.99 (0.97-0.99) | 0.99 (0.97-0.99) | 0.99 (0.97-0.99) (4.548) | 0.99 (0.97-0.99) (4.548) | closed |
| B3 | mid | 0.062 | 0.32 (0.28-0.36) | 0.76 (0.72-0.80) | 0.74 (0.70-0.77) (4.548) | 0.74 (0.70-0.77) (4.548) | evidence against |
| B3 | large | 0.000 | 0.98 (0.97-0.99) | 0.98 (0.97-0.99) | 0.98 (0.97-0.99) (3.873) | 0.98 (0.97-0.99) (3.873) | closed |
| B3 | large | 0.062 | 0.33 (0.29-0.37) | 0.69 (0.64-0.73) | 0.68 (0.64-0.72) (3.873) | 0.68 (0.64-0.72) (3.873) | evidence against |
| B1_part2 | short | 0.000 | 0.97 (0.96-0.98) | 0.97 (0.96-0.98) | 0.97 (0.96-0.98) (5.503) | 0.97 (0.96-0.98) (5.503) | closed |
| B1_part2 | short | 0.062 | 0.07 (0.05-0.10) | 0.56 (0.52-0.60) | 0.38 (0.34-0.42) (5.503) | 0.38 (0.34-0.42) (5.503) | too weak to decide |
| B1_part2 | mid | 0.000 | 0.99 (0.98-1.00) | 0.99 (0.98-1.00) | 0.99 (0.98-1.00) (4.102) | 0.99 (0.98-1.00) (4.102) | closed |
| B1_part2 | mid | 0.062 | 0.12 (0.09-0.15) | 0.44 (0.40-0.48) | 0.40 (0.36-0.45) (4.102) | 0.40 (0.36-0.45) (4.102) | too weak to decide |
| B1_part2 | large | 0.000 | 0.99 (0.97-0.99) | 0.99 (0.97-0.99) | 0.99 (0.97-0.99) (3.549) | 0.99 (0.97-0.99) (3.549) | closed |
| B1_part2 | large | 0.062 | 0.10 (0.08-0.13) | 0.30 (0.26-0.34) | 0.30 (0.26-0.34) (3.549) | 0.30 (0.26-0.34) (3.549) | too weak to decide |
<!-- tables:end -->

## Reading the tables

**Thresholds.** Every fitted tail has a slightly negative shape (xi between -0.05 and -0.09, every bootstrap interval excluding zero): the null's gain has a lighter tail than an exponential. The pre-registered rule takes the larger of the exponential and generalized Pareto solutions, which here is always the exponential one, so the thresholds are the pooled calibration's own tail model applied per stratum. The generalized Pareto solutions alone are lower (B3 5.37 / 3.32 / 2.87, B1 part 2 4.28 / 3.25 / 2.44). The model's predicted count above the null's own 99.9th percentile is at or above the observed count in all six fits (for instance 56.3 against 36 for B3 mid), so the exponential extrapolation errs high, not low. The stratified thresholds rise with falling book size because the null gain does: fewer starts, noisier standardization.

**False flags.** The stored candidates are the real ciphers against books with no key, so they are a second null. In the short stratum the counts match the shuffled null (B3 gain at or above 2.5: 36 observed, 27 expected; B1 part 2: 1 against 4); in the mid and large strata the real-cipher candidates have a lighter extreme tail than the shuffled draws (B3 7 against 23 and 2 against 10). That is why the pre-registered thresholds for those strata may be higher than the real-cipher tail needs. No stored candidate reaches any stratified threshold, so the observed false-flag count is 0 in every cell, and the expected count at the primary level is 0.01 over the whole family, as designed.

**Power.** The stored trials are unchanged to within 0.02 because the large-stratum thresholds (3.87, 3.55) are close to the pooled ones (3.71, 3.59). The generated cells use the same-copy prose cell only, so they are comparable with the 0.75 / 0.36 cell, not with the headline 0.44 / 0.07 (period edition, name list), which only large hosts can give. The generated large-host figure (B3 0.68) sits below the stored same-copy figure with the pooled threshold, either convention (0.75) because it uses one convention; the stored encoder-convention-only figure is 0.715 (pooled) and 0.713 (stratified). Refinement adds a great deal over the scan alone in every stratum for slipped keys (B3 short 0.35 to 0.76; B1 part 2 short 0.07 to 0.38), so rule D2 does not trigger: refinement is worth its false-flag cost in every stratum at the stratified thresholds. Bands, as a description only: B3 at Beale's slip rate is "evidence against" in all three strata (0.68-0.76), B1 part 2 is "too weak to decide" in all three (0.30-0.40), and both are "closed" without slips.

**Replacement (D1).** Yes for both targets. A practical form: use 6.51 / 5.50 below 1,000 starts, 4.55 / 4.10 from 1,000 starts to 20,000 words, and 3.87 / 3.55 at 20,000 words or more; do not apply the refinement gain test to books with fewer than 30 starts (neither test can reach them: z cannot exceed the square root of starts minus 1, so z of 7 is unreachable below 50 starts). The cost is the power loss quoted above, mainly in the short stratum. No earlier result depended on the pooled value in a way that changes: the K = 0 pass flagged nothing for B3 and five degenerate books for B1 part 2, all of them under 30 starts, and the stratified rule flags nothing.



## Deviations

1. **`-I` could not be used for the module.** `.venv/bin/python -I -m beale.m852_gain_by_size` fails with "No module named beale" because isolated mode drops the working directory from the path; I ran `.venv/bin/python -m beale.m852_gain_by_size` (the project's own convention for modules). The module reads no downloaded text: only the project's JSON, the scan snapshot and the stream cache.
2. **The reproduction step ran once before the freeze**, inside a smoke test of the code in a scratch directory (disclosed in the Pre-registration). It fixed nothing in the plan, and every number here was rerun after the freeze commit.
3. **The tail model changed during the smoke test, before the freeze**: a Pareto tail with the Hill estimator overshot a light-tailed null, so the plan uses the generalized Pareto tail.
4. **Code written after the freeze:** only the `report` command (tables and JSON). The plan hash in `frozen.json` matches the module's PLAN at the end.
5. **The null covers all three strata**, not only the short one the brief asked for, so the strata are compared on the same procedure. The stored K = 0 candidates (real ciphers) served as a second null for comparison; they did not set any threshold.
6. **Not reached by the stored run, and not refined here:** the K = 0 shortlist holds 369,773 B3 and 361,453 B1 part 2 candidates, but the stored refinement covered 348,383 and 340,819. The 21,390 and 20,634 missing (5.8%) are candidates from the 3,604 scan records whose source is not a Hugging Face copy (`drift_refine.shortlist` skips them and `gpu_pass.refine_k0` inherits that). They are counted in the family sizes, as in the pooled threshold, but never refined, so the K = 0 "no candidate" covers 94.2% of the shortlist. They are not in the stream cache under the same source label, so they are also absent from the null books (36 to 77 short-stratum books per target and convention).

## What would change the verdict

- A null built from the real ciphers with their order intact, drawn at scale for each stratum. Against the stored real-cipher candidates the shuffled null over-predicts the extreme tail of the mid and large strata, so thresholds from real-cipher nulls could be lower there (nearer the pooled 3.7 / 3.6); the short-stratum thresholds agree with the stored candidates.
- The tail model. The generalized Pareto solutions alone are 1 to 2 units lower than the primary thresholds; their negative shape is estimated from 1,800 to 10,000 exceedances per fit but the extrapolation is to a per-candidate level of 3 x 10^-8, far beyond the data.
- Refining the 42,000 candidates from non-Hugging-Face sources. At the stored speed (2 to 5 ms) that is a few minutes of compute; I did not do it because it is outside the brief.
- Power for the cells that need hosts under 20,000 words and edition drift or name-list plaintext: only the same-copy prose cell was planted here.

## Files and how to reproduce

- Code: `beale/m852_gain_by_size.py`. Frozen plan: `data/derived/gain_by_size/frozen.json` (committed with `git add -f`; commit 73d883a).
- Outputs: `results/gain_by_size.json` (every number above), `data/derived/gain_by_size/` (`reproduce.json`, `thresholds.json`, `reflag.json`, `power.json`, `null_selection.json`, `null/*.npz` one file per stream shard with the 479,760 null rows, `run.log`, `tables.md`).
- Reproduce, one process each:

```sh
export NUMBA_NUM_THREADS=2
.venv/bin/python -m beale.m852_gain_by_size reproduce    # seconds
.venv/bin/python -m beale.m852_gain_by_size null         # about 1 h, resumable per shard
.venv/bin/python -m beale.m852_gain_by_size thresholds   # seconds
.venv/bin/python -m beale.m852_gain_by_size reflag       # seconds
.venv/bin/python -m beale.m852_gain_by_size power        # about 3 min
.venv/bin/python -m beale.m852_gain_by_size report       # rewrites the tables block of this file and the JSON
```

Inputs, read only, with sha256 in `frozen.json`: `results/drift_refine_candidates_english_k0.json`, `results/drift_refine_calibration.json`, `data/derived/scan_final/results_english_baseline.jsonl`, `data/derived/edition_drift/power/trials_part*.jsonl`, `data/derived/gpu_streams/`.
