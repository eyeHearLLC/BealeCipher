Status: done (2026-12-08). Threshold and control power frozen at 2026-12-08 00:46 (commit 347beae) before any real book was scored. Real B3 pass finished: 0 candidates in 48,151 books; band for B3 over 1823-1885: evidence against (power 0.79, just under the 0.80 line).

# M8.63 Stride-60 matcher pass over the 1823-1885 bulk books for B3 (H281)

Code: `beale/gpu_refine.py` (GPU port of the refine step), `beale/m863_stride60.py` (null, controls, freeze, scan). Numbers: `results/stride60.json`. Working files: `data/derived/stride60/` (`run.log`; `touch data/derived/stride60/STOP` stops a job after its current shard; every step resumes when rerun). Parity gate: `data/derived/gpu_refine/parity.json`.

## Question

M8.33 ran M8.8's strided OCR matcher over the Library of Congress and British Library books of 1823-1885 at stride 300 (threshold rz 9.72, no candidate). Does the same pass at stride 60, M8.8's own stride and the one M8.33 ran on the earlier tier, find B3 in any of those books, and how much more power does it add?

## Step 1: the refine step on the GPU

`newspapers.ocr_refine_batch` (iterated conditional modes with an exact Viterbi step, from the best constant offset and from four context-free Viterbi profiles) is ported to Metal through MLX: one GPU thread refines one start. The sliding exact-count scores come from `gpu_scan` (already parity-gated), the best start of each window of 60 starts is refined, rz is the robust z of the refined scores, as `newspapers.issue_scan`.

- **Exactness.** Quadgram scores, penalties and Viterbi emissions are integers (P4 in units of 2^-26; numba's float64 sums of these values are exact), so decisions are identical. The one float64 quantity that is not exact is the context-free seeding chains' emission (LLR10, irrational): numba's rounding noise there breaks mathematical ties arbitrarily. The GPU uses LLR10 rounded to a grid of 2^-38.
- **Gate result (passed, 2026-12-07).** Against numba run on the same grid: **0 differences in 5,106 starts** (random starts and the true start of planted keys, in clean and 3%-OCR-noised period texts) and in 12 complete strided scans (every window's decode, profile, z_ref and rz equal). Against the unchanged numba: 9 of 5,106 starts (0.18%) differ, and 0.1-0.3% of strided windows, all in the context-free seeding chains; the largest rz difference in a window was 1.7. Every null, control and real number in this report is computed with the GPU port, so the statistic is one and the same throughout.
- **Speed.** About 2,200 starts per second against about 95 for one numba core (23 times), with the GPU shared. The pass over 75 million windows runs in about 9-10 hours instead of about 56 hours on two CPU processes.

## Design

**Cell** `rz60|hs|B3`: B3, hyphenated = 2 words, books of 10,000 words or more of the 1823-1885 tier (both collections: 48,164 books, 4.55 billion words), stride 60. **Family K = 75,028,391 windows** (every window of those books).

**Null.** Order-shuffled B3 (same numbers, no key can fit) through the stride-60 GPU scan over a random 3% of the family's books (1,410 books, seed fixed in the code): **1,951,593 candidates** (starts that converge to one solution count once), maximum rz 6.91.

**Threshold.** M8.33's recipe for strided cells: the larger of (a) a generalized Pareto tail above the null's 99th percentile, bootstrap upper 95% (point 6.50, upper 6.79, xi -0.114) and (b) an exponential tail above the null's 99.9th percentile (9.913), each at alpha_cell = 0.01/24 over K (M8.33's 23 cells plus this one). **Threshold rz = 9.913.** For comparison, M8.33's stride-300 threshold is 9.72 and its stride-60 threshold for the earlier tier 9.41.

**Natural control.** The plants of M8.33's `controls-rz300` are reproduced exactly (same seeds; all 832 starts checked equal): 2 B3-shaped plants per keyed pair of 1823-1885 (416 pairs: Library of Congress 216, British Library 200; thirds of OCR quality), key numbered on the clean copy with the target-shaped encoder and 1% off-by-one numbers, searched in the OCR copy. A plant is found when the best rz among the candidates whose decode is the planted message (at least 25% of letters) reaches the threshold.

## Pre-registration

Frozen 2026-12-08 (`data/derived/stride60/frozen.json`, committed before any real book was scored): threshold, null, family, control power and band rule as in this section and in the table below. Power (832 plants, Wilson 95%):

| Stratum | Plants | Stride 60 alone | M8.33 word routes without the strided pass | Stride 300 alone | **Word routes + stride 60** | M8.33's routes as run (+ stride 300) |
|---|---|---|---|---|---|---|
| all | 832 | 0.769 (0.739-0.797) | 0.565 | 0.645 | **0.790 (0.761-0.816)** | 0.719 |
| Library of Congress | 432 | 0.752 | 0.616 | 0.620 | 0.773 | 0.711 |
| British Library | 400 | 0.787 | 0.510 | 0.672 | 0.807 | 0.728 |

Per-stratum power (Library of Congress / British Library, quality thirds q1 / q2 / q3) is in `data/derived/stride60/frozen.json`. Stride 60 raises the pass's own power from 0.645 (stride 300) to 0.769.

**Band rule** (`results/acceptance_rule.md` C, as M8.33): closed at power 0.80 or more with at most 1.25% OCR events per word and at least 30 pairs; evidence against at 0.50-0.80; too weak below 0.50. The tier's band for B3 is read from the "word routes + stride 60" power. A book is a candidate when its best rz reaches 9.913; any candidate goes through the acceptance rule in full.

## Result

Real pass: `python -m beale.m863_stride60 scan`, 2026-12-08 00:46 to 10:07 (9 h 21 min on the GPU plus one CPU core), 113 of 113 shards, no errors.

- **48,151 books scanned** (13 of the 48,164 fell under 10,000 words after rejoining and were skipped), **4,537,034,886 words, 74,859,263 windows** (the family's K was 75,028,391).
- **Candidates at or above rz 9.913: none.** The largest rz is **8.14** (*A copious phraseological English-Greek lexicon*, 1856; the decode is not English), then 6.84, 6.77, 6.66, 6.59. The null's own maximum was 6.91 in 1.95 million candidates; one value above that in 74.9 million windows is what the null predicts. None of the top five decodes reads as text.
- For comparison, M8.33's stride-300 pass found a largest rz of 7.09 against 9.72 in the same tier.

## Band

B3, 1823-1885, hyphenated = 2 words and one-word convention routes as in M8.33, plus this pass: natural-control power **0.790 (Wilson 0.761-0.816)** on 832 plants over 416 pairs, which is **evidence against** by the C table (0.50-0.80; the interval reaches 0.80). Stride 60 alone: 0.769 (0.739-0.797). The pass adds 0.22 to the word routes without any strided pass (0.565) and 0.07 to M8.33's routes as run (0.719, which included stride 300). Closed would need 0.80 on a lower OCR rate; the weakest strata are Library of Congress quality third 1 (0.66) and British Library thirds 1-2 (0.79, 0.75: see `data/derived/stride60/frozen.json`). Coverage: books of 10,000 words or more of 1823-1885 (shorter books and books before 1823 are covered by other cells only), the B3 cipher as numbers, a word-count key with hyphenated words as two words, offsets within +-60 words and slips of the matcher's model.

## Deviations

1. **GPU port**: the context-free seeding chains use LLR10 on a 2^-38 grid (see Step 1), so the statistic differs from the numba matcher in about 0.2% of windows. The null, the controls and the real pass all use the port, so the threshold and power belong to it.
2. **Family-wise split**: alpha_cell = 0.01/24 (M8.33's 23 cells plus this one); the cell was not part of M8.33's frozen family.
3. **Minimum length** 10,000 words (as the earlier stride-60 cell) rather than 31,000 (the stride-300 cell): at 60-word windows 10,000 words give at least 160 windows.
4. **Null sample** 3% of the family (1.95 million candidates) against 5% of 1.4 times fewer windows in M8.33's stride-300 cell; the threshold comes from the exponential tail (9.913), the Pareto fit alone gave 6.79, and the null's maximum is 6.91.

## What would change the verdict

A cleaner text of the same books (proofread or better OCR), or a bigger OCR-model change, would raise the control power above 0.80 and close B3 for 1823-1885; a candidate at or above 9.913 would go through the acceptance rule in full (A1-A7). B1 and B1 part 2 are not touched by this pass (no strided matcher for them: M8.62 and M8.67).
