Status: done (2026-12-08). Workstream M8.73 (H291). Thresholds frozen at commit 7a19b59, before any planted trial was scored against them and before any real candidate was scored. The frozen gate was not met (B3 claim power 0.578 at Beale's slip rate, needed above 0.60), so no real pass was run.

# M8.73: refining every distinct stream of a period-corpus document, for slipped keys

## Where we landed

Refining every distinct stream recovers part of what M8.69 lost, but not enough. Best B3 claim power at Beale's slip rate is 0.578 [0.550, 0.606] (K = all; K = 3,000 gives 0.578 [0.549, 0.605]), up from M8.69's 0.51 and below the frozen gate of 0.60. B1 part 2 barely moves (0.12 against 0.15 in M8.69's best cell, because the larger family raises the threshold). The real pass was **not run**; M8.67's null (no flag at K = 3,000 or in any English document) stands.

| Cipher (word-count key, English documents of the ten sources) | Slip rate | Claim power (Wilson 95%), best of K | Band |
|---|---|---|---|
| B3 | 0 | 1.00 [0.99, 1.00] | closed (M8.67 null stands) |
| B3 | 0.03 | 0.78 [0.76, 0.80] | evidence against |
| B3 | 0.062 (Declaration's) | 0.58 [0.55, 0.61] | evidence against by the point estimate, too weak to decide by the lower bound |
| B1 part 2 | 0 | 1.00 [1.00, 1.00] | closed |
| B1 part 2 | 0.03 | 0.38 [0.35, 0.41] | too weak to decide |
| B1 part 2 | 0.062 | 0.12 [0.11, 0.14] | too weak to decide |

The coordinator rebands. The bands equal M8.69's. Why the ceiling stays: even with every stream refined, the encoder's own stream, refined from its best scan start, is within +-12 of the true start in only 73% (B3) and 39% (B1 part 2) of plants at Beale's rate (the encoder's stream was the document's best in 65% and 54%). The remaining loss is that a slipped key's scan peak is often not at the true start in any stream. Refining all streams fixes the wrong-stream part of the loss only.

## Question

M8.69 found that the stream the pass refines (the document's best by scan z) is the encoder's in only 65% (B3) and 54% (B1 part 2) of plants at Beale's slip rate. Does refining every distinct stream (h1, hs, eol) of each document, with the larger family-wise threshold that costs, lift power to claim above M8.69's 0.51 (B3) and 0.15 (B1 part 2)? Gate: B3 claim power at Beale's slip rate above 0.60.

## Design

- Per document and target, every distinct stream is scanned and its best scan start refined (m = 1, `drift_refine` defaults). The document statistic is the largest refinement gain over the streams.
- Null: the same 9,038 English documents as M8.69, each target's numbers shuffled (a fresh permutation per document, seed 2026120803), every stream scanned and refined (18,076 document-target rows; 2.62 distinct streams per document on average). Tail model as `drift_refine` (exponential above the 0.95 quantile); alpha 0.01 family-wise; family = 3,000 (K = 3,000: the null documents above the null's own top-3,000/n quantile of best scan z) or every English document (10,750 for B3, 10,004 for B1 part 2).
- Planted keys: the 7,200 M8.57 trials replanted draw for draw (slip 0, 0.03, 0.0617), as M8.69. A plant is credited when the encoder's stream, refined from its best scan start, lands within +-12 of the true start with gain at or above the threshold; the other streams matter to the null only. Claim = flagged and rule A2 (frozen rule, run on the encoder's stream); the scan route (M8.57) is kept as before.
- Reproduction gate: M8.57's p0, scan z, scan flag and scan-route A2, and M8.69's refined peak 1 (start and gain), must reproduce with 0 mismatches.
- Gate (frozen now): the better of K = 3,000 and K = all, B3, Beale's slip rate, pooled over the four corpora, claim power above 0.60. If not met, no real pass.

## Pre-registration

Thresholds in `data/derived/all_streams/thresholds.json` (`frozen_at` inside); null exceedances at the thresholds are 0 of 9,038 (null maxima 2.62 and 2.51 at K = 3,000 populations; 3.22 and 2.92 over all documents).

| Gain threshold (alpha 0.01) | K = 3,000 | K = all |
|---|---|---|
| B3 | 3.776 | 4.041 |
| B1 part 2 | 3.892 | 4.260 |

For comparison, M8.69's m = 1 thresholds were 2.844 / 3.242 (B3) and 2.339 / 2.964 (B1 part 2): the enlarged family raises each by 0.8 to 1.5.

## Result: control power (planted keys, four corpora pooled, n = 1,200 per cell; claim = flagged and A2)

Reproduction gate: 0 mismatches in p0, scan z, scan flag (7,200 trials), 3,877 scan-route A2 results, and M8.69's refined peak 1 start and gain (5,452 trials).

| Target | Slip | Flag K = 3,000 | Claim K = 3,000 | Flag K = all | Claim K = all | A2 miss (K = all) | Encoder stream refined start near truth |
|---|---|---|---|---|---|---|---|
| B3 | 0 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 |
| B3 | 0.03 | 0.83 | 0.78 | 0.85 | 0.78 | 0.09 | 0.87 |
| B3 | 0.062 | 0.65 | 0.58 | 0.68 | 0.58 | 0.15 | 0.73 |
| B1 part 2 | 0 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 |
| B1 part 2 | 0.03 | 0.47 | 0.38 | 0.50 | 0.37 | 0.25 | 0.64 |
| B1 part 2 | 0.062 | 0.18 | 0.12 | 0.19 | 0.12 | 0.36 | 0.39 |

Per-corpus cells and Wilson intervals are in `results/all_streams.json` (`frozen.power`). Flag power rises with K = all (B3 at Beale's rate 0.68 against 0.65), but base A2 fails more of the extra flags (0.15 against 0.11), so claims do not.

## Real pass

Not run (gate not met).

## Deviations

- The gate takes the better of K = 3,000 and K = all (as M8.69 took the best configuration); both are below 0.60 (0.5775 and 0.5783).
- A2 is the frozen base rule only; M8.69's refit A2 gained nothing and was not repeated.
- GPU not used (numba refinement, 14 minutes for the null and 8 for the plants on 2 processes).
- A flag in a stream other than the encoder's is not credited in the planted run; the null charges for it.

## Not covered

As M8.57 and M8.69: other-Latin documents, keys numbered on another edition, non-word-count families, no OCR drift between copies, credit only at the true start in the encoder's stream.

## What would change the verdict

- A scan statistic tolerant of slips, so the true start is a scan peak in the encoder's stream at all (it is within +-12 of the best start in 73% of B3 and 39% of B1 part 2 plants at Beale's rate).
- A real flag in the documents under any rule, taken through A1 to A7.
