Status: done (2026-12-08). Workstream M8.69 (H287). Thresholds frozen at commit "gain thresholds per (K, m) ... frozen from the shuffled null" and power frozen at commit "threshold and control power frozen; gate ... not met", both before any real candidate was scored. The frozen gate was not met, so no real pass was run.

# M8.69: a multi-start rule and a slip-refitting A2 for slipped period-corpus keys

## Where we landed

Neither repair lifts the power of the period-corpora pass for slipped keys. Refining the top 3 or 10 starts per document instead of one, with the family-wise gain threshold that the larger family needs, does not raise power to claim at any slip rate; if anything it lowers it by a point or two. An A2 that refits slips on the held-out half, with its z cutoff set from the null, changes power to claim by at most 0.002. The best configuration for B3 at Beale's slip rate (every English document refined, m = 1, refit A2) claims 0.51 [0.48, 0.54]. The frozen gate was claim power above 0.60, so the real pass was **not run**; the bands below stand, and the M8.67 null (no flag at K = 3,000 or in any English document) is unchanged.

| Cipher (word-count key, English documents of the ten sources) | Slip rate | Best claim power over the 12 configurations (Wilson 95%) | Band |
|---|---|---|---|
| B3 | 0 | 1.00 [0.99, 1.00] | closed (M8.67 null stands) |
| B3 | 0.03 | 0.72 [0.69, 0.74] | evidence against |
| B3 | 0.062 (Declaration's) | 0.51 [0.48, 0.54] | evidence against by the point estimate, too weak to decide by the lower bound |
| B1 part 2 | 0 | 1.00 [1.00, 1.00] | closed |
| B1 part 2 | 0.03 | 0.41 [0.38, 0.43] | too weak to decide |
| B1 part 2 | 0.062 | 0.15 [0.13, 0.17] | too weak to decide |

The coordinator rebands. B3 and B1 part 2 with no slips are closed as in M8.67; the slipped bands are exactly M8.67's.

Why the repairs do not work (measured, `data/derived/start_rule/diagnostic_truth_in_top_peaks.json`): in the planted slipped keys the true start is often not among the scan's top peaks at all, and the candidate stream the pass refines is often not the stream the key was numbered on.

| Target | Slip rate | Candidate stream is the encoder's | True start among top 1 / 3 / 10 peaks | True start in the top 10 and gain >= 2.5 |
|---|---|---|---|---|
| B3 | 0 | 0.94 | 0.94 / 0.94 / 0.94 | n/a (no slips) |
| B3 | 0.03 | 0.73 | 0.68 / 0.69 / 0.69 | 0.42 |
| B3 | 0.062 | 0.65 | 0.53 / 0.55 / 0.57 | 0.45 |
| B1 part 2 | 0.03 | 0.70 | 0.54 / 0.56 / 0.59 | 0.40 |
| B1 part 2 | 0.062 | 0.54 | 0.29 / 0.31 / 0.34 | 0.20 |

Extra peaks add at most 0.04 (B3) and 0.05 (B1 part 2) to the share of keys whose true start is refined, and the higher threshold for the larger family takes that back. The larger loss is upstream: when the slipped key's scan z is lower than the same document's z in another hyphen stream, the pass refines the other stream, and the true key is never looked at.

## Question

M8.67 (`results/longer_shortlist.md`) found that lengthening the shortlist cannot take slipped B3 and B1-part-2 keys to "closed", because refinement starts from the scan's best start (usually not the true start for a slipped key) and rule A2 fits a constant start per half. Does (a) refining the top m starts per document (m = 1, 3, 10) or (b) an A2 that refits slips per half lift power to claim, and does the real pass then find anything?

## Design

- **Planted keys.** The 7,200 M8.57 trials replanted draw for draw (same hosts, starts, plaintexts, numbering, encoder stream): B3 and B1-part-2 shapes x Evans, ECCO, DocSouth, Wright x 300 hosts x slip 0, 0.03, 0.0617. Reproduction gate against M8.57's and M8.67's stored rows: 0 mismatches in start, scan z, scan flag, 3,877 scan-route A2 results, 1,748 base refined-route A2 results, and M8.67's K = 3,000 refined flag for all 7,200 trials (m = 1 under M8.67's thresholds).
- **Start rule.** The pass's candidate stream (best of the h1, hs, eol streams by scan z) is refined from its top m scan peaks (greedy, peaks more than 12 starts apart; `drift_refine` defaults). The document statistic is the largest refinement gain among the m. A plant is credited when a refined peak within +-12 of the true start reaches the threshold.
- **Shortlist.** K = 3,000 (the M8.67 cutoff z, 4.214 for B3, 4.388 for B1 part 2) or K = all English documents (no cutoff).
- **Null and thresholds.** Shuffled-cipher null: each target's numbers permuted (a fresh permutation per document), scanned and refined against the same 9,038 English documents (every eligible document of the four keyed corpora, unique ids, at least 3,156 words). The tail model is the one of `drift_refine` (exponential above the 0.95 quantile) applied to the document statistic; family size 3,000 (null documents above the null's own top-3,000/n_docs z quantile) or the number of English documents (10,750; 10,004), alpha 0.01. Sanity check: the null's z cutoff for the top share (4.248; 4.385) matches the real cutoffs (4.214; 4.388), and the m = 1, K = 3,000 thresholds (2.844 B3; 2.339 B1 part 2) are close to M8.67's (2.893; 2.667) from the real-cipher null.
- **A2.** "base" is the frozen rule. "refit" fits the start on one half as the base rule does, then refits the other half's slips with `drift_refine` from that start and scores the decode against shuffles. Its cutoff on the smaller of the two halves' z_heldout is the smallest value on a 0.25 grid from 3.0 that no null document reaches: 5.5 for B3 and 4.75 for B1 part 2 (null maxima 5.43 and 4.52 over 9,038 documents; the base A2's null pass count at 3.0 is 0). Rule A2 itself is not amended; refit is a candidate amendment.
- **Gate (frozen before the planted run's table was read).** Among the 12 configurations (K x m x A2), the one with the highest pooled B3 claim power at Beale's slip rate; the real pass runs only if that power exceeds 0.60.
- **Not covered**: as M8.57 (other-Latin documents, keys numbered on another edition, non-word-count families, no OCR drift between copies, credit only at the true start in the encoder's own stream), and the refined stream is only the document's best stream.

## Pre-registration

Thresholds written to `data/derived/start_rule/thresholds.json` (time in `frozen_at`) and committed before the planted run; the power, the gate decision and the chosen configuration in `data/derived/start_rule/frozen.json` and committed before any real pass. No real cipher was scored.

| Gain threshold (alpha 0.01) | m = 1 | m = 3 | m = 10 |
|---|---|---|---|
| B3, K = 3,000 | 2.844 | 3.339 | 3.691 |
| B3, K = all | 3.242 | 3.408 | 3.853 |
| B1 part 2, K = 3,000 | 2.339 | 2.669 | 3.108 |
| B1 part 2, K = all | 2.964 | 3.291 | 3.954 |

## Result: control power (claim = flagged and A2; planted keys, four corpora pooled, n = 1,200 per cell)

| Target | Slip | K = 3,000, m = 1, base | K = 3,000, m = 10, base | K = all, m = 1, base | K = all, m = 10, base | K = all, m = 1, refit | K = all, m = 3, refit |
|---|---|---|---|---|---|---|---|
| B3 | 0 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| B3 | 0.03 | 0.72 | 0.71 | 0.72 | 0.71 | 0.72 | 0.72 |
| B3 | 0.062 | 0.51 | 0.50 | 0.51 | 0.50 | 0.51 | 0.51 |
| B1 part 2 | 0 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| B1 part 2 | 0.03 | 0.41 | 0.39 | 0.39 | 0.36 | 0.39 | 0.38 |
| B1 part 2 | 0.062 | 0.15 | 0.13 | 0.14 | 0.12 | 0.14 | 0.13 |

All 12 configurations, with flag power, A2 miss rate, per-corpus cells and Wilson intervals, are in `results/start_rule.json` (`frozen.power`). Power to flag rises a little with m under K = all (B3 at Beale's rate 0.57, 0.59, 0.59 for m = 1, 3, 10), but the threshold rises with it and the A2 miss rate grows (0.10 to 0.15), so claims do not. The refit A2 gains nothing: where base A2 fails a flagged slipped key, the refit also fails at its null-calibrated cutoff, because the cutoff (5.5 and 4.75) has to sit above what refitting alone produces on wrong texts.

Gate: best claim power for B3 at Beale's rate 0.5125 (K = all, m = 1, refit), below 0.60. Not met.

## Real pass

Not run (gate not met). Nothing in M8.67's real null changes: no B3 or B1-part-2 candidate at K = 3,000 or in any English document reaches M8.67's thresholds.

## Deviations

- GPU was not used: `beale/gpu_refine.py` ports the OCR-tolerant matcher, not `drift_refine`, and the numba refinement takes about 5 ms per start (planted run 15 minutes, null 29 minutes, two processes each).
- The tail model uses document-level maxima over the m starts and counts the family in documents, not refinements.

## What would change the verdict

- Refining every distinct stream of a document (not only the best by scan z), or re-scoring streams after refinement, since the candidate stream is the encoder's in only 65% (B3) and 54% (B1 part 2) of slipped plants. This raises the family by up to 3 and is the most promising untested repair.
- A scan statistic tolerant of slips (so the true start is a top peak at all): the true start is in the top 10 for only 57% and 34% of keys at Beale's rate.
- A real flag in the documents under any rule, taken through A1 to A7.
