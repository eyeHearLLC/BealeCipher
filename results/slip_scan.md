Status: done (2026-12-08). Workstream M8.74 (H292). Thresholds frozen at commit 751f8b2, before any planted trial or real cipher was scored with this statistic; planted power and the gate frozen at commit 50345f1, before the real pass. The gate was met (B3 claim power 0.622 at Beale's slip rate, needed above 0.60; M8.57's rows reproduced with 0 mismatches), so the real pass ran over every English document of the ten sources: **no document reaches either threshold.**

# M8.74: a slip-tolerant scan statistic for slipped period-corpus keys

## Where we landed

A lattice scan that lets the key offset slip between decades finds slipped keys far more often than the fixed-offset scan: at Beale's slip rate a candidate within +-12 of the true start now exists in 87% of B3 plants and 84% of B1 part 2 plants (M8.73: 73% and 39%), and flag power is 0.86 (B3) and 0.63 (B1 part 2), against M8.73's 0.68 and 0.19. Claim power rises less, because the frozen rule A2 now fails many of the new flags: B3 reaches 0.62 [0.59, 0.65] (M8.73: 0.58), which meets the gate; B1 part 2 reaches 0.20 [0.18, 0.22] (M8.73: 0.12). The real pass over all 10,750 English documents of the ten sources, every stream, flags nothing for either cipher (largest real statistics 6.88 for B3 against a threshold of 7.87, 6.54 for B1 part 2 against 7.38).

| Cipher (word-count key, English documents of the ten sources) | Slip rate | Flag power | Claim power (Wilson 95%) | Band |
|---|---|---|---|---|
| B3 | 0 | 1.00 | 1.00 [0.99, 1.00] | closed |
| B3 | 0.03 | 0.94 | 0.80 [0.78, 0.82] | evidence against (0.799, just under 0.80) |
| B3 | 0.062 (Declaration's) | 0.86 | 0.62 [0.59, 0.65] | evidence against |
| B1 part 2 | 0 | 1.00 | 1.00 [1.00, 1.00] | closed |
| B1 part 2 | 0.03 | 0.92 | 0.46 [0.43, 0.49] | too weak to decide |
| B1 part 2 | 0.062 | 0.63 | 0.20 [0.18, 0.22] | too weak to decide |

Bands per cipher (lowest cell of the slipped row): **B3 evidence against** (M8.73 had the Beale's-rate cell at evidence against by the point estimate and too weak by the lower bound; here the lower bound, 0.594, is also above 0.50); **B1 part 2 too weak to decide**. The coordinator rebands. The bottleneck has moved from finding the start to rule A2: of the plants flagged by the lattice route alone at Beale's rate, A2 passes 55% for B3 (348 of 632) and 22% for B1 part 2 (147 of 663).

## Question

M8.73 found that refining every stream recovers only part of the loss for slipped keys: a slipped key's fixed-offset scan peak is often not at the true start in any stream, so refinement starts in the wrong place. Does a scan statistic that tolerates slips, scoring for every start the best path through a lattice of key offsets, lift power to claim? Gate: B3 claim power at Beale's slip rate (0.0617) above 0.60, pooled over the four corpora; otherwise no real pass.

## Design

**Lattice scan.** For each stream and cipher, a lattice over the cipher's occupied decades (63 for B3, 83 for B1 part 2, ordered as `drift_refine.Cipher`). Decade b is read at word offset D(b) relative to the start t, with D(first decade) = 0; between consecutive occupied decades D changes by 0, +-1 or +-10 words (one unit slip of Beale's kinds: a word missed or counted twice, a marker written twice or skipped), each change costing PEN bits. A decade's emission is the sum, over its cipher numbers, of the per-letter log-likelihood ratio `m6_keysearch.LLR` (English text against word initials, bits); a number past the end of the stream scores -4 bits. Letter scores decompose over decades (quadgrams do not: a quadgram's four numbers sit in four different decades), so one backward dynamic program over (decade, absolute word position) gives the best penalized path score V(t) for every start at once, in time proportional to stream length x (cipher length + 5 x decades).

**Candidates and statistic.** The top M lattice peaks of the stream (more than 12 starts apart) are traced back (offsets bounded to +-42, `drift_refine`'s window + slack), and each is refined with `drift_refine`'s quadgram local search (DEFAULTS, imported unchanged through `refine_core`) twice: from the traced profile and from the best constant offset; the better penalized total is kept. Optionally the fixed scan's best start is a further candidate, refined the same way. A candidate's statistic is z_ref (the refined penalized quadgram score against the stream's fixed-offset scan mean and sd, as `drift_refine` standardizes it) or gain (z_ref - z_const). Its start is the lattice start plus the refined profile's first offset.

**Document statistic and family.** The largest candidate statistic over every distinct stream (h1, hs, eol) of the document. Family: every English document (K = all: 10,750 for B3, 10,004 for B1 part 2), alpha 0.01 family-wise, exponential tail above the 0.95 quantile (`drift_refine.tail_model`). Shuffled null: the 9,038 English documents of the four keyed corpora that M8.69 and M8.73 used, each target's numbers permuted afresh per document (seed 2026120804).

**Planted keys.** M8.57's 7,200 trials replanted draw for draw (slip 0, 0.03, 0.0617). Flag = the scan route (M8.57: z >= 7 within +-12 of the true start in the encoder's stream) or the lattice route (a candidate of the encoder's stream starts within +-12 of the true start with statistic at or above the threshold). Claim = flagged and the frozen A2 (`blind_challenge.a2_refined` for the lattice route, `m850._a2_scan` for the scan route) passes by that route. A flag in a stream other than the encoder's is not credited; the null charges for it.

**What was tried (pilot, tuning seeds only).** The penalty, the number of peaks, the statistic and the scan-start option were chosen on a pilot that never used Beale's slip rate or M8.57's trials: 400 null documents with their own shuffles (seed 2026120805) and 400 plants on hosts drawn from the null pool with their own seeds, 100 per target at slip rates 0.03 and 0.09. The score was flag power at the pilot-null threshold extrapolated to the full family, averaged over the two targets and the two rates. Grid: PEN 4, 8, 16, 32 bits; M = 1, 3; z_ref or gain; with or without the scan start (32 configurations, all in `data/derived/slip_scan/config.json`).

| PEN (bits) | M | Statistic | Scan start | Pilot score | B3 0.03 | B3 0.09 | B1 pt 2 0.03 | B1 pt 2 0.09 |
|---|---|---|---|---|---|---|---|---|
| **16** | **3** | **z_ref** | **yes** | **0.755** | 0.94 | 0.75 | 0.92 | 0.41 |
| 32 | 3 | z_ref | yes | 0.738 | 0.96 | 0.81 | 0.84 | 0.34 |
| 32 | 1 | z_ref | yes | 0.723 | 0.95 | 0.80 | 0.83 | 0.31 |
| 16 | 1 | z_ref | yes | 0.715 | 0.91 | 0.68 | 0.89 | 0.38 |
| 8 | 3 | z_ref | yes | 0.713 | 0.87 | 0.64 | 0.91 | 0.43 |
| 16 | 3 | gain | yes | 0.633 | 0.90 | 0.56 | 0.80 | 0.27 |
| 4 | 3 | z_ref | yes | 0.633 | 0.85 | 0.60 | 0.75 | 0.33 |
| scan route alone | | | | | 0.62 | 0.14 | 0.29 | 0.03 |

Why these bounds: steps of 0, +-1 and +-10 are Beale's unit slips (`drift_refine.SLIP_MIX`); compound steps (+-2, +-9, +-11) between two consecutive occupied decades were left out because they need two slips in one gap, which is rare, and they double the lattice cost; the refinement that follows does include them. The lattice has no bound on total drift (the penalty alone governs it); the traced profile is bounded to +-42 because the refinement is. Low penalties (4, 8 bits) let null paths wander and B3 starts drift off the truth; 32 bits misses short slipped stretches of B1 part 2; z_ref beat gain in every pairing, because gain subtracts the constant-offset part that a slipped key's dominant stretch still carries. Chosen by the frozen rule (best pilot score; ties to the larger penalty, fewer peaks, z_ref, no scan start): **PEN 16 bits, M = 3, z_ref, with the scan start.**

**Reproduction gate.** M8.57's stored rows (p0, the encoder window's scan z, the document's best scan z, the scan flag and scan-route A2) must reproduce with 0 mismatches. A pre-freeze check on 18 trials with an unreachable threshold gave 0 mismatches.

**Gate (frozen now).** Reproduction with 0 mismatches and B3 claim power at Beale's slip rate, pooled over the four corpora, above 0.60. If not met, no real pass. Bands by claim power (point estimate; the lowest cell for a mixed row): closed >= 0.80, evidence against 0.50-0.80, too weak to decide < 0.50.

## Pre-registration

Configuration chosen 2026-12-08T18:07 (`data/derived/slip_scan/config.json`); null complete and thresholds written 2026-12-08T18:57 (`data/derived/slip_scan/thresholds.json`, `frozen_at` inside), before any M8.57 trial or real cipher was scored with this statistic.

| Target | Family size | z_ref threshold (alpha 0.01) | Null q99 | Null max | Null exceedances |
|---|---|---|---|---|---|
| B3 | 10,750 | 7.866 | 5.80 | 6.57 | 0 of 9,038 |
| B1 part 2 | 10,004 | 7.376 | 5.46 | 6.44 | 0 of 9,038 |

Null: 9,038 documents, 2.62 distinct streams per document on average, no errors, 50 minutes on 2 processes.

## Result: control power (M8.57's 7,200 planted keys, four corpora pooled, n = 1,200 per cell; claim = flagged and A2)

Reproduction gate: 0 mismatches over all 7,200 rows in p0, the encoder window's scan z, the document's best scan z and the scan flag, and over the 3,877 scan-route A2 results.

| Target | Slip | Flag | Claim | A2 miss | Lattice route | Scan route | Candidate near truth |
|---|---|---|---|---|---|---|---|
| B3 | 0 | 0.998 | 0.998 | 0.00 | 0.996 | 0.998 | 1.00 |
| B3 | 0.03 | 0.94 | 0.80 | 0.15 | 0.94 | 0.56 | 0.94 |
| B3 | 0.062 | 0.86 | 0.62 | 0.28 | 0.86 | 0.33 | 0.87 |
| B1 part 2 | 0 | 0.999 | 0.999 | 0.00 | 0.999 | 0.999 | 1.00 |
| B1 part 2 | 0.03 | 0.92 | 0.46 | 0.50 | 0.92 | 0.27 | 0.95 |
| B1 part 2 | 0.062 | 0.63 | 0.20 | 0.68 | 0.63 | 0.08 | 0.84 |

B3 claim power at Beale's rate by corpus: Evans 0.63, ECCO 0.69, DocSouth 0.60, Wright 0.56 (all in `results/slip_scan.json`, `frozen.power`, with Wilson intervals). At slip 0 four plants (three B3, one B1 part 2) are missed: unslipped keys with a window scan z of 6.3 to 6.8, below both the scan threshold (7.0) and the z_ref threshold; M8.73 missed the same four (0.998 and 0.999).

## Real pass

Every English-group document of the ten sources the pass refined (Evans 4,606, Wright 2,874, ECCO 2,280, DocSouth 695, Avalon 218, IA text 42 + 18, IA XML 15, the two KJV copies), every distinct stream, the real B3 and B1 part 2 (`B1[206:]`), 60 minutes on 2 processes, 0 errors. Stored word counts were matched for every document.

| Target | Documents scored | Threshold | Flagged | Largest statistics |
|---|---|---|---|---|
| B3 | 10,750 | 7.866 | 0 | 6.88 (Evans N22989), 6.82 (Wright VAC7040), 6.82 (Evans N23154) |
| B1 part 2 | 10,002 | 7.376 | 0 | 6.54 (IA, Holy Bible 1816), 6.18 (Evans N14973), 5.96 (Wright VAC7088) |

The largest real B3 statistic (6.88) is above the null's maximum (6.57) but below the threshold; with 10,750 real documents against 9,038 null documents and a threshold set for the full family, that is within what the null predicts (the tail model expects about 0.8 documents per family above 6.88 for B3, and about 0.6 above 6.54 for B1 part 2).

## Deviations

- 2026-12-08, after the real pass: five documents (Avalon `19th_century__monroe` for B3; Evans N27639, N16251, N18755 and Avalon `19th_century__han1846` for B1 part 2) gave statistics of order 10^11 from streams no longer than the key's largest number, where the fixed scan has a single start, sd 0 and an undefined z. Such streams (1 for B3, 2,023 for B1 part 2, mostly documents too short for B1 part 2) are dropped, as M8.69's report drops `z_scan == 0.0` rows; the dropped crossings are listed in `results/slip_scan.json` (`undropped_crossings_from_degenerate_streams`). 10,002 B1 part 2 documents remain scored against the family of 10,004.
- The real family includes documents shorter than the null's shortest (3,156 words): 10,750 and 10,002 documents scored, of which the short ones have few starts and a noisier sd. None reaches the threshold, so this matters only for a future flag.
- The gate is the point estimate (0.622); its Wilson lower bound is 0.594.
- Thresholds and the chosen configuration were committed together (751f8b2); the pilot that chose the configuration used only its own seeds, hosts drawn from the null pool and slip rates 0.03 and 0.09.

## Not covered

As M8.57, M8.69 and M8.73: other-Latin documents, keys numbered on another edition, non-word-count families, no OCR drift between copies, credit only within +-12 of the true start in the encoder's stream. Lattice steps between consecutive occupied decades are single unit slips (0, +-1, +-10); compound slips inside one gap are left to the refinement. The lattice emission is a letter-frequency ratio, so a plaintext whose letters are not English-like (the name lists) is found mainly through the quadgram refinement and the scan start.

## What would change the verdict

- A slip-tolerant A2: the lattice now finds most slipped keys (B3 0.86, B1 part 2 0.63 flagged at Beale's rate), but the frozen A2, which fits a start and slip profile on one half and decodes the other, fails 28% (B3) and 68% (B1 part 2) of them. M8.69's refit A2 did not help with the old start rule; with starts now near the truth it would need its own pre-registered test.
- A real document above the threshold, taken through A1 to A7.
