# Miscount-tolerant key refinement (`beale/drift_refine.py`)

Status: **done (2026-12-05).** Built and calibrated 2026-12-04; the candidate runs (K = 300 and K = 0, every book's top three starts) found no key. Results and power: `results/scan_triage.md` §3.
Calibration data: `results/drift_refine_calibration.json`.

## Verdict

- **The constrained marker model separates true keys from noise, unlike the free drift DP.** Given a start near the key's true start:
  - B2 against the plain-count Declaration gains **7.3 z**.
  - Synthetic keys with Beale's slip rate gain a median of **6.2 z** at B3's length and **4.7 z** at B1 part 2's length.
  - Noise gains 0.6 z on average for B3 and 0.26 z for B1 part 2. The false-positive threshold for 300 candidates is **2.5 z** for B3 and **2.2 z** for B1 part 2.
  - The earlier block-wise DP gained as much on noise as on the key.
- **It recovers B2 from the plain-count Declaration.** Letters right go from 448/763 to **719/763** at the detection penalty, and to **737/763** at penalty 10–20. The ceiling is 746: Beale's own numbering gives 759, but 13 letters use 811 = "y" and 1005 = "x", which are not word initials. The refinement finds the slips listed in `doi_beale.json` one by one.
- **The bottleneck is the shortlist, not the refinement.** A slipped key's plain sliding score is usually too low to reach the top 300 of a ~60,000-book scan. At Beale's slip rate, the true start would make a K = 300 shortlist only about half the time for a B3-length key, and about 20% of the time for a B1-part-2-length key. Refining every book's top 3 starts (`--k 0`) raises end-to-end power to 0.70 and 0.37.

## Model

Number n names word `start + n − 1 + D(⌊(n−1)/10⌋)`. D is constant within each decade, the interval after Beale's marker 10·b.

A change in D between consecutive occupied decades is a slip, and its cost is the fewest unit slips that make it up:
- ±1: a word missed or counted twice;
- ±10: a marker written twice or skipped;
- so ±2, ±9 and ±11 cost 2.

D at the first decade is free within ±12 words of the candidate start.

Objective: sum of quadgram log10-probabilities of the decode − **30** × total slip cost.

Search: best-improvement local search with exact incremental rescoring. Each move adds δ ∈ {±1, ±2, ±9, ±10, ±11} to D over one of:
- a suffix of occupied decades (inserts a slip);
- a prefix (moves the start and inserts a compensating slip);
- a segment of up to 8 decades (a slip and its correction, or a moved change point).

Only the quadgrams touching re-decoded letters are recomputed, using numba. Runtime per candidate (2 numba threads, wall clock):
- B3: **4.8 ms**
- B1 part 2: **2.0 ms**
- B2: 8 ms

Each candidate gets four statistics, standardized with the text's own mean and sd of `slide_scores`, so they are on the scan's z scale:

| Statistic | Meaning |
|---|---|
| `z_raw` | plain decode at the given start |
| `z_const` | best constant offset within ±12 |
| `z_ref` | penalized refined score |
| **`gain` = z_ref − z_const** | the part explained by slips. This is the calibrated test statistic. |

Why this is not `drift_dp` again:
1. **Changes happen only at decade markers and are cumulative.** A real slip re-aligns everything after it, so one paid change fixes many letters. A noise fit has to pay for every change.
2. **Moves are scored with quadgrams in context.** The earlier design scored per-letter likelihood ratios.
3. **The test statistic is the gain over the best constant offset in the same window, and it is calibrated on the scan's own kind of candidates:** top raw starts of non-key texts.

The penalty was chosen on a pilot with separate seeds (15, 20, 25, 30, 40 tried). Power was flat between 25 and 40, and 30 was used.

## Calibration

### B2 and the Declaration

| | Plain count (hyphenated word = 1) | Hyphen split (Beale's convention) |
|---|---|---|
| Letters right before → after (pen 30) | 448 → **719** | 604 → 723 |
| After, pen 10 / 20 (reading a found key) | 737 / 737 | 741 / 723 |

Slips found at pen 30, plain count, written as decade start: offset:
- 81: −1 (self-evident)
- 241: 0 (240–250 has 11 words)
- 481: +10 (480 printed twice)
- 511: +9 (500–510 has 9 words)
- 641: +10 (630–640 has 11 words)
- 811: +20, a spurious fit to the "y" block

At pen 20, 801 gets +11 (670–680 has 11 words) as well.

**Buried at word 50,001 of the Federalist** (start taken from the sliding search; 300 top starts refined):

| | Plain count | Hyphen split |
|---|---|---|
| z_raw at the true start (rank among all starts) | 4.68 (1) | 9.39 (1) |
| z_ref / gain at the true start | **11.98 / 7.31** | 12.49 / 3.10 |
| Best of the other 299 starts: z_ref / gain | 5.84 / 2.59 | 5.84 / 2.59 |

B2's own null (B2 at the top 10 starts of non-Declaration texts):
- gain mean 0.80, maximum 2.25;
- threshold for K = 300: 2.81; for K = 180k: 3.95.

### Null: false-positive thresholds

The null uses B3 and B1 part 2 at the top 20 raw starts of 226 texts that are not keys. These are the corpus texts of at least 20k words plus 150 books from one HF shard. Starts that converge to the same solution are counted once.

| | B3 | B1 part 2 |
|---|---|---|
| Candidates | 3,843 | 4,312 |
| Gain: mean / q99 / max | 0.61 / 1.56 / 1.87 | 0.26 / 1.15 / 1.91 |
| Slope of gain against z_const | −0.04 (flat from 2.5 to 5.5) | −0.09 |
| **Threshold, K = 300**, α = 0.01 (0.05) | **2.50** (2.23) | **2.22** (1.91) |
| K = 3,000 | 2.89 | 2.67 |
| K = 180,000 (every book's top 3) | 3.59 | 3.46 |
| K = 1.2M | 3.91 | 3.82 |

How the thresholds are set and checked:
- Thresholds come from an exponential tail fitted above the 95th percentile (candidates with z_const ≥ 3.5) and are family-wise over K. For K ≥ 3,000 they are extrapolations.
- Synthetic ciphers with the same number distributions give the same null: B3 mean 0.57, q99 1.64; B1 part 2 mean 0.23, q99 1.08.
- On 30 real top candidates per target from the scan snapshot (3,856 books), the largest gains are 0.78 (B3) and 0.49 (B1 part 2). Nothing is flagged.

### Power against slip rate

Each row is 60 synthetic keys. The setup:
- A random host is either a corpus text or an HF book, and the key span starts at a random word.
- The plaintext is English letters from another book.
- The cipher numbers follow the target's own number distribution.
- Slips happen per 10-word interval at the given rate, with a type mix of +1 60%, −1 20%, +10 15%, −10 5%.
- The Declaration's own rate is 5 slips in 81 intervals, 0.062.
- The candidate is the best raw start within ±12 of the true start.
- Detection is family-wise at α = 0.01. A scan hit (z ≥ 7) always counts.
- Standard error is about ±0.06.

Column definitions:
- **Gain median:** gain at the candidate, median over the 60 keys.
- **If refined:** the key is detected when this start is refined.
- **Scan alone:** z ≥ 7 without refinement.
- **K = 300 shortlist:** the start must be in its book's top 3 and have z ≥ the projected K = 300 cut of a 60k-book scan (5.53 for B3, 5.39 for B1 part 2, from the snapshot).
- **All books' top 3:** threshold for K = 180k.

**B3 length (618 numbers, maximum 975)**

| Slip rate | Slips in span | Letters right before → after | z_raw median | Gain median | If refined | Scan alone | **K = 300 shortlist** | All books' top 3 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 1.00 → 1.00 | 15.0 | 0 | 1.00 | 1.00 | 1.00 | 1.00 |
| 0.03 | 3.5 | 0.63 → 0.98 | 7.7 | 5.9 | 0.98 | 0.57 | 0.67 | 0.85 |
| **0.062 (Declaration)** | 6.4 | 0.53 → 0.92 | 5.9 | 6.2 | **0.93** | 0.37 | **0.52** | 0.70 |
| 0.09 | 8.3 | 0.45 → 0.93 | 4.6 | 7.2 | 0.97 | 0.22 | 0.38 | 0.58 |
| 0.12 | 11.1 | 0.42 → 0.85 | 3.8 | 6.5 | 0.92 | 0.08 | 0.23 | 0.43 |
| 0.18 | 17.4 | 0.30 → 0.74 | 2.8 | 5.6 | 0.85 | 0.03 | 0.08 | 0.27 |
| 0.062, numbered hyphen = 2 but scanned hyphen = 1 | 5.6 + hyphens | 0.45 → 0.86 | 4.6 | 6.2 | 0.92 | 0.23 | 0.42 | 0.60 |

**B1 part 2 length (314 numbers, maximum 2906; 90% are 824 or less, so most of the slips in the span touch few letters)**

| Slip rate | Slips in span | Letters right before → after | z_raw median | Gain median | If refined | Scan alone | **K = 300 shortlist** | All books' top 3 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 1.00 → 1.00 | 14.4 | 0 | 1.00 | 1.00 | 1.00 | 1.00 |
| 0.03 | 8.6 | 0.58 → 0.90 | 4.9 | 4.8 | 0.97 | 0.37 | 0.47 | 0.62 |
| **0.062 (Declaration)** | 17.4 | 0.48 → 0.77 | 3.5 | 4.7 | **0.82** | 0.12 | **0.22** | 0.37 |
| 0.09 | 25.5 | 0.41 → 0.65 | 3.2 | 3.5 | 0.62 | 0.02 | 0.07 | 0.15 |
| 0.12 | 35.0 | 0.35 → 0.58 | 3.0 | 2.6 | 0.55 | 0.00 | 0.05 | 0.08 |
| 0.18 | 51.2 | 0.27 → 0.41 | 2.2 | 1.4 | 0.28 | 0.00 | 0.00 | 0.02 |
| 0.062, hyphen mismatch | 17 + hyphens | 0.35 → 0.57 | 2.8 | 2.4 | 0.57 | 0.02 | 0.12 | 0.13 |

**Reading:** the refinement turns a slipped key into a clear detection whenever its start is refined: 82–98% of the time up to about the Declaration's slip rate. What limits the K = 300 plan is getting the start onto the list. B2 shows this too: under the plain count its z_raw is 4.68, below the projected K = 300 cut of about 5.5. In a full scan it would be found only under the hyphen-split pass (z 9.4, already a hit) or with `--k 0`, where it is rank 1 in its host and its gain of 7.3 is far above the K = 180k threshold of 3.95. Looking deeper within each book helps little: top 20 instead of top 3 adds only 0–5 points. Keys whose starts are not near the top of their own book are lost at the sliding stage.

### Caveats

- The slip-type mix is a guess built on the Declaration's five irregular intervals.
- The synthetic plaintexts are 19th-century prose from corpus books, some of them in the quadgram training set. Absolute z values are therefore slightly optimistic. Gains are relative, so they are less affected.
- Thresholds for very large K are extrapolated from about 3,000–4,000 null candidates.
- The model places a ±1 slip at the decade boundary. The few letters between the real slip point and the marker stay wrong.

## How to run after the scan

```sh
cp data/derived/gutenberg_scan/results.jsonl $TMPDIR/results_final.jsonl     # always a copy
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.drift_refine candidates --snapshot $TMPDIR/results_final.jsonl --k 300
```

What this does:
- Pools the `quad` and `quad_hs` top-3 lists per target (B3, B1_part2) and takes the top 300 by scan z.
- Loads only the needed row groups from the local HF shards, one shard at a time.
- Checks that the word count matches the scan record. The test on 60 candidates had 0 mismatches, and recomputed z equaled the scan's z.
- Refines each start (±12).
- Writes `results/drift_refine_candidates.json`: every candidate with z_raw, z_const, z_ref, gain, slips, profile and decode, plus a per-target summary with the gain thresholds for the actual K and `flag_a0.01`.
- Mirror-only records (source without `hf:`) are counted in `mirror_candidates_skipped` but not refined.
- Expected time: about 1–2 minutes, mostly loading and tokenizing texts (about 0.15–0.2 s per book).

**What counts as a find:** `gain ≥ gain_thresholds.a0.01`. Then re-run `refine(W, cipher, start, pen=15)` on that book to read the decode.

Optional, with more power (every book's top 3, K ≈ 360k per target). Run it as parallel workers, never with `ProcessPoolExecutor`:

```sh
for i in 0 1 2 3; do
  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.drift_refine candidates --snapshot $TMPDIR/results_final.jsonl \
      --k 0 --part $i/4 --out results/drift_refine_candidates_all.part$i.json &
done; wait
```

Each part covers the shards with index % 4 = i. Thresholds are always for the whole list. Candidates with gain < 1.5 are stored compactly. The run time is dominated by re-tokenizing about 60k books twice, roughly a few hours over 4 workers. This is an estimate and was not run.

Recalibrate (about 5 minutes in total, writes `results/drift_refine_calibration.json`):

```sh
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.drift_refine calibrate b2 null synth --snapshot $TMPDIR/results_final.jsonl
```
