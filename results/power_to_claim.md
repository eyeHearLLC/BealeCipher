Status: done (2026-12-06). Power to claim measured for planted B3- and B1-part-2-shaped keys by regenerating the stored trials at their stored seeds and running acceptance rule A2 on every flagged cell. The analysis plan was frozen at 18:55:18, before any reported number was computed. No real cipher was scored.

# Power to claim: how many planted true keys that the pipeline flags also pass the held-out halves (M8.50, H268)

## Where we landed

**A2 costs nothing for keys the sliding scan flags and a lot for keys only the refinement flags.** Of 4,829 scan-route flags (z >= 7.0; cell-streams of keyed pairs, units 0-3), 4,824 pass A2. Of the refinement-only flags (rank <= 3, gain at or above the threshold), a slipped B3 key passes A2 538 times in 992 and a slipped B1-part-2 key 56 times in 301. So power to claim equals power to flag for clean keys numbered on the scanned copy (1.00 and 1.00, 0 misses in 460 units for each target), and falls below it wherever a key's detection leans on the refinement: slips, or drift against a period edition.

| Cell (keyed pairs pooled, 460 units) | B3 flag | B3 claim | B3 A2 miss | B1 part 2 flag | B1 part 2 claim | B1 part 2 A2 miss |
|---|---|---|---|---|---|---|
| same copy, prose, no slips | 1.00 | **1.00** | 0/460 | 1.00 | **1.00** | 0/460 |
| same copy, prose, Beale slips (the published cell) | 0.75 | **0.61** (0.57-0.66) | 0.18 (0.15-0.23) | 0.36 | **0.17** (0.14-0.21) | 0.53 (0.45-0.60) |
| period edition, prose, no slips | 0.81 | **0.76** (0.72-0.80) | 0.06 (0.04-0.09) | 0.66 | **0.55** (0.50-0.59) | 0.17 (0.13-0.22) |
| period edition, name list, no slips | 0.76 | **0.70** (0.66-0.74) | 0.08 (0.06-0.12) | 0.52 | **0.42** (0.38-0.47) | 0.18 (0.13-0.23) |
| period edition, name list, Beale slips (the realistic cell) | 0.44 | **0.31** (0.27-0.35) | 0.30 (0.24-0.37) | 0.07 | **0.02** (0.01-0.04) | 0.63 (0.46-0.78) |

- **The A2 miss rate on true keys is material wherever slips or drift are present:** 0.18 to 0.30 (B3) and 0.53 to 0.63 (B1 part 2) with Beale-rate slips; 0.17 to 0.18 for B1 part 2 with a clean key on a period edition; 0.06 to 0.08 for B3 with a clean key on a period edition (not material under the frozen rule). With no slips on the scanned copy it is 0 of 460.
- **In the realistic cells the claims are lower but the bands do not change.** B3, period edition, name list, slips: 0.44 flag, 0.31 claim (too weak to decide in both). B1 part 2 in the same cell: 0.07 flag, 0.02 claim (too weak in both). The published drift-refine figures 0.70 (B3) and 0.37 (B1 part 2), regenerated at their seed, are 0.57 (0.44-0.68) and 0.18 (0.11-0.30) as claims.
- **Closed key-search bands that move or could move:** none of the rows that rest on clean keys scanned on the same copy (H071-H074, H081, H082, H093-H094 as stated for keys with 70% or more of numbers right): their power to claim is 1.00 for a scan-route flag. The listed cells below, all of them slipped-key or period-edition cells, change band. The coordinator rebands; this report does not.
- **Reproduction.** All 1,512 regenerated units give the stored z, rank and gain in every cell, and all 12,096 cell flags equal `edition_drift.detected`. All 840 synthetic trials reproduce the stored calibration's five aggregates per case exactly. The blind challenge's single stream-level A2 miss (C03, refinement route on the `w` stream, z 0.36 and 3.95; the scan route on `wh` passed at 13.0 and 12.0) is reproduced from the stored report; all 4 flagged true keys were claimed.
- Power to claim here is an upper bound for a find: A3 (blind readability), A4, A5 (second copy), A6 and A7 come after A2 and were not run on the planted keys.

## Question

The stored planted-key power (`results/edition_drift.md`, `results/drift_refine.md`) stops at the flag: scan z >= 7.0, or the refinement gain at one of a book's top 3 starts. A flag is not a claim. Acceptance rule A2 also requires that the key's parameters, fixed on one half of the cipher, decode the other half at z >= 3.0, in both directions. The audit (`results/methods_audit.md` section 3) noted that the miss rate of A2 on true keys was never measured. This workstream measures power to claim next to power to flag, per cell, for B3- and B1-part-2-shaped keys.

## What is stored, and what is not

| Planted trials | Stored file | Holds | Does not hold |
|---|---|---|---|
| Edition drift, 1,512 units (167 pairs x 2 targets x 4 units; 12 units for the 11 keyed 1800-1849 pairs) x 8 cells x 2 hyphen streams | `data/derived/edition_drift/power/trials_part0of2.jsonl`, `trials_part1of2.jsonl`; design and seed in `design_frozen.json` | z, rank, gain, letters right, offsets per cell and stream | the cipher numbers, the plaintexts, the decodes |
| Drift-refine synthetic keys, 60 per slip rate and target, 7 cases | `results/drift_refine_calibration.json` ("synthetic") | aggregates per case, thresholds, shortlist cut, seed 2026, host count 140 | any per-trial row |
| Blind challenge, 8 keyed challenges | `data/derived/blind_challenge/blue_report.json`, `score.json` | every flag with its decode tag and its A2 values | (complete for this question) |

Neither of the first two stores the numbers or decodes, so A2 cannot be run on them as stored. Both are regenerated from their stored seeds (the edition-drift units cost 1,895 s of recorded time, the synthetic trials about 15 minutes on one process, both well under the 2 hour limit), and the regeneration is checked against the stored values before any A2 number is used. The blind challenge's A2 values are read as stored.

## Pre-registration (frozen 2026-12-06 18:55:18)

Everything below is also in `data/derived/power_to_claim/frozen.json`, which is force-added to git (the folder is untracked by design).

**Flag.** A cell is flagged on a hyphen stream when (scan route) z >= 7.0 at the best raw start within +-12 words of the true start, or (refinement route) that start is among the book's top 3 raw starts and the refinement gain reaches the threshold. Edition-drift arm: thresholds 3.71 (B3) and 3.59 (B1 part 2), either hyphen stream, as in `results/edition_drift.md`. Synthetic arm: the one scanned stream; primary flag is "every book's top 3" at the calibration's K = 180,000 thresholds (3.587, 3.456), secondary the K = 300 shortlist.

**A2 as applied.** Halves are the first n//2 numbers and the rest, in cipher order. A flag from the scan route gets `scan_triage.a2`: the start is the best quadgram sliding score over every start of the stream, using the fit half only; the other half is decoded at that start; the held-out z is against 400 shuffles of the decoded letters. A flag from the refinement route gets `blind_challenge.a2_refined`: with the fit half only, slide over the stream, refine the top 3 starts (penalty 30), keep the best penalized score, decode the other half with that start and slip profile, same z. A passes when both directions give z >= 3.0. A2 does not use the flagged start; it re-fits from each half, as it would for a real hit. Every flagged (cell, stream, route) gets its A2. The A2 shuffle generators are seeded from the trial seed, pair, target, unit, cell, stream and route, and do not touch the trial generators.

**Claimed** = flagged, and at least one flagged (stream, route) passes A2. This is the blind challenge's rule (a claim through either hyphen stream counts) and is the primary "power to claim". Secondary variants, reported next to it:
- claimed with the decode tag (the same route's decode has decode_ioc <= 0.12, rule A4; the blind challenge also required it);
- the encoder's own hyphen stream alone (a single-stream pipeline);
- the share of flagged (cell, stream) pairs on which no flagged route passes A2 (the stream-level miss the audit saw once), and the count of cells flagged on both streams where exactly one passes.

**Cells and groups.** Per target (B3: 618 numbers; B1 part 2 = `B1[206:]`, 314 numbers; the key length 1312 enters only as the numbers' range), the 2 x 2 x 2 design of `results/edition_drift.md`: key numbered on the same Gutenberg copy or the period edition x prose or name list x Beale slips 0 or 0.062. Groups: keyed pairs pooled (units 0-3, 460 per cell), uncorrected-OCR pairs apart, and keyed pairs by imprint period of the period edition (to 1749, 1750-1799, 1800-1849 with all 12 units per pair, 1850-1885, and "to 1799" as the first two together). A stratum with fewer than 10 pairs is labeled too thin. Synthetic arm: slip rates 0, 0.03, 0.062, 0.09, 0.12, 0.18, and 0.062 with a hyphen mismatch, 60 trials each, per target.

**Statistics.** Power to flag = flagged / trials; power to claim = claimed / trials; A2 miss rate = (flagged - claimed) / flagged; the A2 cost is the difference in points and the ratio claim / flag. Intervals: 95% Wilson (z = 1.959964, no continuity correction) on trials, with flagged cells as the denominator of the miss rate; for the edition arm also a pair-clustered bootstrap (resample pairs with their units, 10,000 draws, seed 20261206, 2.5 and 97.5 percentiles).

**Regeneration check.** Every regenerated cell's (z, rank, gain) is compared with the stored value, and the flag per cell with `edition_drift.detected`. For the synthetic arm the regenerated power_all_books_top3_K180k, power_shortlist_K300, power_scan_alone, gain_median and z_raw_median are compared with the stored calibration. Any difference is reported as a deviation before any A2 number is used.

**Decision rules.**
- Band: `results/acceptance_rule.md` C on the point estimate of power to claim (>= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide).
- A closed key-search row *moves* when the power cell it rests on has a power-to-claim point estimate in a lower band than its power to flag. It goes on a *could move* list when the lower Wilson bound of power to claim falls below a band edge that the power to flag clears. The report lists rows and does not reband.
- The A2 miss rate on true keys is called material when its point estimate is >= 0.10 or its upper Wilson bound >= 0.25.
- Thin strata are shown and labeled, not used for a band statement.
- No flag threshold, window, seed or A2 setting is chosen after any result of this workstream is seen.

**Budget.** One process, `NUMBA_NUM_THREADS=2`, resumable, `touch data/derived/power_to_claim/STOP` stops it. No downloads. No real cipher is scored.

**Before the freeze.** Four edition-drift units (pair 0, B3) and the first 88 synthetic trials were run into a scratch folder to time the code and catch errors; the units reproduced the stored z, rank and gain, and the first synthetic case reproduced the stored aggregates. They are not in any number below. The module runs as `.venv/bin/python -I beale/m850_power_to_claim.py <command>`: with `-I -m beale.m850_power_to_claim` the interpreter cannot find the package (isolated mode drops the working directory from the path).


## Result tables (flag and claim per cell, with intervals)

Intervals are 95% Wilson on trials; "clustered" is the pair-clustered bootstrap (10,000 draws). Cell names in the compact grids are copy/plaintext/slips (period or same; prose or names; 0 or doi = 0.062). All numbers are in `results/power_to_claim.json`.

### B3, keyed pairs pooled (460 units per cell, 115 pairs)

| Key numbered on | Plaintext | Slips | Power to flag (Wilson) | Power to claim (Wilson) | Claim, clustered bootstrap | A2 miss, k/flagged (Wilson) | Miss, clustered bootstrap |
|---|---|---|---|---|---|---|---|
| same Gutenberg copy | prose | 0 | 1.00 (0.99-1.00) | **1.00 (0.99-1.00)** | 1.00-1.00 | 0/460 = 0.00 (0.00-0.01) | 0.00-0.00 |
| same Gutenberg copy | prose | 0.062 | 0.75 (0.71-0.79) | **0.61 (0.57-0.66)** | 0.57-0.66 | 64/346 = 0.18 (0.15-0.23) | 0.15-0.22 |
| same Gutenberg copy | name list | 0 | 1.00 (0.99-1.00) | **1.00 (0.99-1.00)** | 1.00-1.00 | 0/460 = 0.00 (0.00-0.01) | 0.00-0.00 |
| same Gutenberg copy | name list | 0.062 | 0.61 (0.56-0.65) | **0.47 (0.43-0.52)** | 0.43-0.52 | 61/279 = 0.22 (0.17-0.27) | 0.17-0.27 |
| period edition | prose | 0 | 0.81 (0.77-0.84) | **0.76 (0.72-0.80)** | 0.70-0.82 | 23/373 = 0.06 (0.04-0.09) | 0.04-0.09 |
| period edition | prose | 0.062 | 0.59 (0.54-0.63) | **0.46 (0.41-0.50)** | 0.40-0.52 | 60/271 = 0.22 (0.18-0.27) | 0.17-0.28 |
| period edition | name list | 0 | 0.76 (0.72-0.80) | **0.70 (0.66-0.74)** | 0.63-0.76 | 29/351 = 0.08 (0.06-0.12) | 0.05-0.12 |
| period edition | name list | 0.062 | 0.44 (0.40-0.49) | **0.31 (0.27-0.35)** | 0.26-0.36 | 62/204 = 0.30 (0.24-0.37) | 0.24-0.38 |

Secondary, B3 keyed pooled: claim with the decode tag; the encoder's own stream alone; stream-level A2 miss.

| Cell | Flag | Claim | Claim with tag | Flag, encoder stream only | A2 miss, encoder stream only | A2 miss per flagged stream | Flagged on both streams, one passes |
|---|---|---|---|---|---|---|---|
| same/prose/0 | 1.00 | 1.00 | 1.00 | 460/460 | 0/460 | 34/818 | 34 |
| same/prose/doi | 0.75 | 0.61 | 0.61 | 329/460 | 63/329 | 127/575 | 33 |
| same/names/0 | 1.00 | 1.00 | 1.00 | 460/460 | 0/460 | 36/771 | 36 |
| same/names/doi | 0.61 | 0.47 | 0.47 | 262/460 | 58/262 | 106/433 | 27 |
| period/prose/0 | 0.81 | 0.76 | 0.76 | 365/460 | 28/365 | 66/653 | 37 |
| period/prose/doi | 0.59 | 0.46 | 0.46 | 249/460 | 54/249 | 123/450 | 39 |
| period/names/0 | 0.76 | 0.70 | 0.70 | 341/460 | 29/341 | 78/580 | 39 |
| period/names/doi | 0.44 | 0.31 | 0.31 | 186/460 | 51/186 | 98/309 | 18 |

### B1_part2, keyed pairs pooled (460 units per cell, 115 pairs)

| Key numbered on | Plaintext | Slips | Power to flag (Wilson) | Power to claim (Wilson) | Claim, clustered bootstrap | A2 miss, k/flagged (Wilson) | Miss, clustered bootstrap |
|---|---|---|---|---|---|---|---|
| same Gutenberg copy | prose | 0 | 1.00 (0.99-1.00) | **1.00 (0.99-1.00)** | 1.00-1.00 | 0/460 = 0.00 (0.00-0.01) | 0.00-0.00 |
| same Gutenberg copy | prose | 0.062 | 0.36 (0.32-0.40) | **0.17 (0.14-0.21)** | 0.13-0.21 | 87/165 = 0.53 (0.45-0.60) | 0.45-0.61 |
| same Gutenberg copy | name list | 0 | 1.00 (0.99-1.00) | **1.00 (0.99-1.00)** | 1.00-1.00 | 0/460 = 0.00 (0.00-0.01) | 0.00-0.00 |
| same Gutenberg copy | name list | 0.062 | 0.12 (0.10-0.16) | **0.05 (0.03-0.07)** | 0.03-0.07 | 36/57 = 0.63 (0.50-0.74) | 0.50-0.76 |
| period edition | prose | 0 | 0.66 (0.62-0.70) | **0.55 (0.50-0.59)** | 0.48-0.62 | 52/305 = 0.17 (0.13-0.22) | 0.12-0.22 |
| period edition | prose | 0.062 | 0.22 (0.18-0.26) | **0.09 (0.07-0.12)** | 0.06-0.12 | 58/99 = 0.59 (0.49-0.68) | 0.50-0.68 |
| period edition | name list | 0 | 0.52 (0.47-0.56) | **0.42 (0.38-0.47)** | 0.35-0.49 | 42/237 = 0.18 (0.13-0.23) | 0.13-0.23 |
| period edition | name list | 0.062 | 0.07 (0.05-0.09) | **0.02 (0.01-0.04)** | 0.01-0.04 | 19/30 = 0.63 (0.46-0.78) | 0.48-0.79 |

Secondary, B1_part2 keyed pooled: claim with the decode tag; the encoder's own stream alone; stream-level A2 miss.

| Cell | Flag | Claim | Claim with tag | Flag, encoder stream only | A2 miss, encoder stream only | A2 miss per flagged stream | Flagged on both streams, one passes |
|---|---|---|---|---|---|---|---|
| same/prose/0 | 1.00 | 1.00 | 1.00 | 460/460 | 0/460 | 52/677 | 52 |
| same/prose/doi | 0.36 | 0.17 | 0.17 | 143/460 | 76/143 | 112/210 | 13 |
| same/names/0 | 1.00 | 1.00 | 1.00 | 460/460 | 0/460 | 48/613 | 48 |
| same/names/doi | 0.12 | 0.05 | 0.05 | 52/460 | 35/52 | 41/63 | 0 |
| period/prose/0 | 0.66 | 0.55 | 0.55 | 293/460 | 50/293 | 101/431 | 32 |
| period/prose/doi | 0.22 | 0.09 | 0.09 | 86/460 | 47/86 | 74/126 | 5 |
| period/names/0 | 0.52 | 0.42 | 0.42 | 232/460 | 43/232 | 75/306 | 23 |
| period/names/doi | 0.07 | 0.02 | 0.02 | 24/460 | 14/24 | 19/31 | 0 |

### By imprint period of the period edition (period edition, flag / claim / A2 miss; units, pairs)

**B3, period/names/doi**

| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |
|---|---|---|---|---|---|---|
| keyed | 460 | 115 | 0.44 (0.40-0.49) | 0.31 (0.27-0.35) | 62/204 | 0.26-0.36 |
| ocr | 208 | 52 | 0.02 (0.01-0.05) | 0.01 (0.00-0.04) | 1/4 | 0.00-0.04 |
| keyed_1640-1749 | 96 | 24 | 0.18 (0.11-0.27) | 0.08 (0.04-0.16) | 9/17 | 0.03-0.15 |
| keyed_1750-1799 | 160 | 40 | 0.38 (0.30-0.45) | 0.28 (0.21-0.35) | 16/60 | 0.19-0.36 |
| keyed_to1799 | 256 | 64 | 0.30 (0.25-0.36) | 0.20 (0.16-0.26) | 25/77 | 0.14-0.27 |
| keyed_1800-1849 | 132 | 11 | 0.55 (0.46-0.63) | 0.36 (0.28-0.44) | 25/72 | 0.25-0.47 |
| keyed_1850-1885 | 160 | 40 | 0.61 (0.53-0.68) | 0.44 (0.37-0.52) | 26/97 | 0.37-0.52 |

**B3, period/prose/doi**

| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |
|---|---|---|---|---|---|---|
| keyed | 460 | 115 | 0.59 (0.54-0.63) | 0.46 (0.41-0.50) | 60/271 | 0.40-0.52 |
| ocr | 208 | 52 | 0.08 (0.05-0.13) | 0.05 (0.03-0.09) | 7/17 | 0.01-0.09 |
| keyed_1640-1749 | 96 | 24 | 0.26 (0.18-0.36) | 0.19 (0.12-0.28) | 7/25 | 0.10-0.28 |
| keyed_1750-1799 | 160 | 40 | 0.57 (0.50-0.65) | 0.46 (0.39-0.54) | 18/92 | 0.36-0.56 |
| keyed_to1799 | 256 | 64 | 0.46 (0.40-0.52) | 0.36 (0.30-0.42) | 25/117 | 0.29-0.44 |
| keyed_1800-1849 | 132 | 11 | 0.72 (0.64-0.79) | 0.57 (0.48-0.65) | 20/95 | 0.45-0.68 |
| keyed_1850-1885 | 160 | 40 | 0.74 (0.67-0.81) | 0.58 (0.50-0.65) | 26/119 | 0.50-0.66 |

**B3, period/names/0**

| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |
|---|---|---|---|---|---|---|
| keyed | 460 | 115 | 0.76 (0.72-0.80) | 0.70 (0.66-0.74) | 29/351 | 0.63-0.76 |
| ocr | 208 | 52 | 0.06 (0.04-0.10) | 0.03 (0.01-0.06) | 7/13 | 0.00-0.07 |
| keyed_1640-1749 | 96 | 24 | 0.39 (0.29-0.49) | 0.25 (0.17-0.35) | 13/37 | 0.14-0.38 |
| keyed_1750-1799 | 160 | 40 | 0.77 (0.70-0.83) | 0.70 (0.62-0.77) | 11/123 | 0.61-0.78 |
| keyed_to1799 | 256 | 64 | 0.62 (0.56-0.68) | 0.53 (0.47-0.59) | 24/160 | 0.45-0.62 |
| keyed_1800-1849 | 132 | 11 | 0.87 (0.80-0.92) | 0.83 (0.76-0.89) | 5/115 | 0.70-0.94 |
| keyed_1850-1885 | 160 | 40 | 0.94 (0.89-0.97) | 0.91 (0.86-0.95) | 4/150 | 0.84-0.97 |

**B3, period/prose/0**

| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |
|---|---|---|---|---|---|---|
| keyed | 460 | 115 | 0.81 (0.77-0.84) | 0.76 (0.72-0.80) | 23/373 | 0.70-0.82 |
| ocr | 208 | 52 | 0.13 (0.09-0.18) | 0.07 (0.04-0.12) | 12/27 | 0.03-0.12 |
| keyed_1640-1749 | 96 | 24 | 0.48 (0.38-0.58) | 0.36 (0.28-0.46) | 11/46 | 0.25-0.48 |
| keyed_1750-1799 | 160 | 40 | 0.82 (0.76-0.88) | 0.77 (0.70-0.83) | 9/132 | 0.68-0.85 |
| keyed_to1799 | 256 | 64 | 0.70 (0.64-0.75) | 0.62 (0.56-0.67) | 20/178 | 0.53-0.70 |
| keyed_1800-1849 | 132 | 11 | 0.92 (0.87-0.96) | 0.89 (0.82-0.93) | 5/122 | 0.78-0.97 |
| keyed_1850-1885 | 160 | 40 | 0.96 (0.91-0.98) | 0.94 (0.89-0.97) | 3/153 | 0.87-0.99 |

**B1_part2, period/names/doi**

| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |
|---|---|---|---|---|---|---|
| keyed | 460 | 115 | 0.07 (0.05-0.09) | 0.02 (0.01-0.04) | 19/30 | 0.01-0.04 |
| ocr | 208 | 52 | 0.00 (0.00-0.02) | 0.00 (0.00-0.02) | 0/0 | 0.00-0.00 |
| keyed_1640-1749 | 96 | 24 | 0.02 (0.01-0.07) | 0.01 (0.00-0.06) | 1/2 | 0.00-0.03 |
| keyed_1750-1799 | 160 | 40 | 0.03 (0.01-0.07) | 0.01 (0.00-0.04) | 3/5 | 0.00-0.03 |
| keyed_to1799 | 256 | 64 | 0.03 (0.01-0.06) | 0.01 (0.00-0.03) | 4/7 | 0.00-0.03 |
| keyed_1800-1849 | 132 | 11 | 0.04 (0.02-0.09) | 0.02 (0.00-0.05) | 3/5 | 0.00-0.04 |
| keyed_1850-1885 | 160 | 40 | 0.13 (0.09-0.19) | 0.04 (0.02-0.09) | 14/21 | 0.02-0.07 |

**B1_part2, period/prose/doi**

| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |
|---|---|---|---|---|---|---|
| keyed | 460 | 115 | 0.22 (0.18-0.26) | 0.09 (0.07-0.12) | 58/99 | 0.06-0.12 |
| ocr | 208 | 52 | 0.00 (0.00-0.02) | 0.00 (0.00-0.02) | 0/0 | 0.00-0.00 |
| keyed_1640-1749 | 96 | 24 | 0.06 (0.03-0.13) | 0.03 (0.01-0.09) | 3/6 | 0.00-0.06 |
| keyed_1750-1799 | 160 | 40 | 0.20 (0.15-0.27) | 0.06 (0.03-0.11) | 22/32 | 0.03-0.11 |
| keyed_to1799 | 256 | 64 | 0.15 (0.11-0.20) | 0.05 (0.03-0.08) | 25/38 | 0.02-0.08 |
| keyed_1800-1849 | 132 | 11 | 0.19 (0.13-0.26) | 0.06 (0.03-0.12) | 17/25 | 0.02-0.10 |
| keyed_1850-1885 | 160 | 40 | 0.34 (0.27-0.41) | 0.14 (0.10-0.21) | 31/54 | 0.09-0.20 |

**B1_part2, period/names/0**

| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |
|---|---|---|---|---|---|---|
| keyed | 460 | 115 | 0.52 (0.47-0.56) | 0.42 (0.38-0.47) | 42/237 | 0.35-0.49 |
| ocr | 208 | 52 | 0.01 (0.00-0.04) | 0.01 (0.00-0.04) | 0/3 | 0.00-0.04 |
| keyed_1640-1749 | 96 | 24 | 0.15 (0.09-0.23) | 0.11 (0.07-0.19) | 3/14 | 0.04-0.22 |
| keyed_1750-1799 | 160 | 40 | 0.47 (0.40-0.55) | 0.32 (0.25-0.39) | 25/76 | 0.23-0.41 |
| keyed_to1799 | 256 | 64 | 0.35 (0.30-0.41) | 0.24 (0.19-0.30) | 28/90 | 0.17-0.32 |
| keyed_1800-1849 | 132 | 11 | 0.70 (0.62-0.78) | 0.64 (0.56-0.72) | 8/93 | 0.48-0.80 |
| keyed_1850-1885 | 160 | 40 | 0.72 (0.65-0.79) | 0.65 (0.57-0.72) | 12/116 | 0.55-0.74 |

**B1_part2, period/prose/0**

| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |
|---|---|---|---|---|---|---|
| keyed | 460 | 115 | 0.66 (0.62-0.70) | 0.55 (0.50-0.59) | 52/305 | 0.48-0.62 |
| ocr | 208 | 52 | 0.02 (0.01-0.05) | 0.01 (0.00-0.04) | 1/4 | 0.00-0.04 |
| keyed_1640-1749 | 96 | 24 | 0.27 (0.19-0.37) | 0.21 (0.14-0.30) | 6/26 | 0.10-0.32 |
| keyed_1750-1799 | 160 | 40 | 0.65 (0.57-0.72) | 0.49 (0.42-0.57) | 25/104 | 0.39-0.59 |
| keyed_to1799 | 256 | 64 | 0.51 (0.45-0.57) | 0.39 (0.33-0.45) | 31/130 | 0.31-0.47 |
| keyed_1800-1849 | 132 | 11 | 0.78 (0.70-0.84) | 0.73 (0.65-0.80) | 6/103 | 0.58-0.88 |
| keyed_1850-1885 | 160 | 40 | 0.87 (0.81-0.91) | 0.76 (0.69-0.82) | 17/139 | 0.68-0.84 |

### Every cell by group (flag / claim)

**B3**

| Cell | keyed | ocr | keyed_1640-1749 | keyed_1750-1799 | keyed_to1799 | keyed_1800-1849 | keyed_1850-1885 |
|---|---|---|---|---|---|---|---|
| same/prose/0 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| same/prose/doi | 0.75 / 0.61 | 0.75 / 0.58 | 0.69 / 0.57 | 0.73 / 0.55 | 0.71 / 0.56 | 0.83 / 0.67 | 0.78 / 0.67 |
| same/names/0 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| same/names/doi | 0.61 / 0.47 | 0.62 / 0.47 | 0.52 / 0.40 | 0.57 / 0.44 | 0.55 / 0.43 | 0.70 / 0.48 | 0.64 / 0.53 |
| period/prose/0 | 0.81 / 0.76 | 0.13 / 0.07 | 0.48 / 0.36 | 0.82 / 0.77 | 0.70 / 0.62 | 0.92 / 0.89 | 0.96 / 0.94 |
| period/prose/doi | 0.59 / 0.46 | 0.08 / 0.05 | 0.26 / 0.19 | 0.57 / 0.46 | 0.46 / 0.36 | 0.72 / 0.57 | 0.74 / 0.58 |
| period/names/0 | 0.76 / 0.70 | 0.06 / 0.03 | 0.39 / 0.25 | 0.77 / 0.70 | 0.62 / 0.53 | 0.87 / 0.83 | 0.94 / 0.91 |
| period/names/doi | 0.44 / 0.31 | 0.02 / 0.01 | 0.18 / 0.08 | 0.38 / 0.28 | 0.30 / 0.20 | 0.55 / 0.36 | 0.61 / 0.44 |

**B1_part2**

| Cell | keyed | ocr | keyed_1640-1749 | keyed_1750-1799 | keyed_to1799 | keyed_1800-1849 | keyed_1850-1885 |
|---|---|---|---|---|---|---|---|
| same/prose/0 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| same/prose/doi | 0.36 / 0.17 | 0.35 / 0.17 | 0.33 / 0.16 | 0.35 / 0.17 | 0.34 / 0.16 | 0.25 / 0.13 | 0.41 / 0.17 |
| same/names/0 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| same/names/doi | 0.12 / 0.05 | 0.18 / 0.05 | 0.10 / 0.03 | 0.11 / 0.03 | 0.11 / 0.03 | 0.11 / 0.05 | 0.14 / 0.06 |
| period/prose/0 | 0.66 / 0.55 | 0.02 / 0.01 | 0.27 / 0.21 | 0.65 / 0.49 | 0.51 / 0.39 | 0.78 / 0.73 | 0.87 / 0.76 |
| period/prose/doi | 0.22 / 0.09 | 0.00 / 0.00 | 0.06 / 0.03 | 0.20 / 0.06 | 0.15 / 0.05 | 0.19 / 0.06 | 0.34 / 0.14 |
| period/names/0 | 0.52 / 0.42 | 0.01 / 0.01 | 0.15 / 0.11 | 0.47 / 0.32 | 0.35 / 0.24 | 0.70 / 0.64 | 0.72 / 0.65 |
| period/names/doi | 0.07 / 0.02 | 0.00 / 0.00 | 0.02 / 0.01 | 0.03 / 0.01 | 0.03 / 0.01 | 0.04 / 0.02 | 0.13 / 0.04 |

### Drift-refine synthetic keys, B3 (60 trials per case; one scanned stream)

| Slip rate | Flag, every book's top 3 | Claim | A2 miss | Flag, K = 300 shortlist | Claim | A2 miss | Claim with tag (top 3) |
|---|---|---|---|---|---|---|---|
| 0.000 | 1.00 (0.94-1.00) | **1.00 (0.94-1.00)** | 0/60 = 0.00 (0.00-0.06) | 1.00 (0.94-1.00) | 1.00 (0.94-1.00) | 0/60 = 0.00 (0.00-0.06) | 1.00 (0.94-1.00) |
| 0.030 | 0.85 (0.74-0.92) | **0.75 (0.63-0.84)** | 6/51 = 0.12 (0.06-0.23) | 0.67 (0.54-0.77) | 0.67 (0.54-0.77) | 0/40 = 0.00 (0.00-0.09) | 0.75 (0.63-0.84) |
| 0.062 | 0.70 (0.57-0.80) | **0.57 (0.44-0.68)** | 8/42 = 0.19 (0.10-0.33) | 0.52 (0.39-0.64) | 0.52 (0.39-0.64) | 0/31 = 0.00 (0.00-0.11) | 0.57 (0.44-0.68) |
| 0.062_hyphen_mismatch | 0.60 (0.47-0.71) | **0.45 (0.33-0.58)** | 9/36 = 0.25 (0.14-0.41) | 0.42 (0.30-0.54) | 0.42 (0.30-0.54) | 0/25 = 0.00 (0.00-0.13) | 0.45 (0.33-0.58) |
| 0.090 | 0.58 (0.46-0.70) | **0.42 (0.30-0.54)** | 10/35 = 0.29 (0.16-0.45) | 0.38 (0.27-0.51) | 0.38 (0.27-0.51) | 0/23 = 0.00 (0.00-0.14) | 0.42 (0.30-0.54) |
| 0.120 | 0.43 (0.32-0.56) | **0.28 (0.19-0.41)** | 9/26 = 0.35 (0.19-0.54) | 0.23 (0.14-0.35) | 0.23 (0.14-0.35) | 0/14 = 0.00 (0.00-0.22) | 0.28 (0.19-0.41) |
| 0.180 | 0.27 (0.17-0.39) | **0.08 (0.04-0.18)** | 11/16 = 0.69 (0.44-0.86) | 0.08 (0.04-0.18) | 0.08 (0.04-0.18) | 0/5 = 0.00 (0.00-0.43) | 0.08 (0.04-0.18) |

### Drift-refine synthetic keys, B1_part2 (60 trials per case; one scanned stream)

| Slip rate | Flag, every book's top 3 | Claim | A2 miss | Flag, K = 300 shortlist | Claim | A2 miss | Claim with tag (top 3) |
|---|---|---|---|---|---|---|---|
| 0.000 | 1.00 (0.94-1.00) | **1.00 (0.94-1.00)** | 0/60 = 0.00 (0.00-0.06) | 1.00 (0.94-1.00) | 1.00 (0.94-1.00) | 0/60 = 0.00 (0.00-0.06) | 1.00 (0.94-1.00) |
| 0.030 | 0.62 (0.49-0.73) | **0.42 (0.30-0.54)** | 12/37 = 0.32 (0.20-0.49) | 0.47 (0.35-0.59) | 0.42 (0.30-0.54) | 3/28 = 0.11 (0.04-0.27) | 0.42 (0.30-0.54) |
| 0.062 | 0.37 (0.26-0.49) | **0.18 (0.11-0.30)** | 11/22 = 0.50 (0.31-0.69) | 0.22 (0.13-0.34) | 0.20 (0.12-0.32) | 1/13 = 0.08 (0.01-0.33) | 0.18 (0.11-0.30) |
| 0.062_hyphen_mismatch | 0.13 (0.07-0.24) | **0.07 (0.03-0.16)** | 4/8 = 0.50 (0.22-0.78) | 0.12 (0.06-0.22) | 0.10 (0.05-0.20) | 1/7 = 0.14 (0.03-0.51) | 0.07 (0.03-0.16) |
| 0.090 | 0.15 (0.08-0.26) | **0.05 (0.02-0.14)** | 6/9 = 0.67 (0.35-0.88) | 0.07 (0.03-0.16) | 0.07 (0.03-0.16) | 0/4 = 0.00 (0.00-0.49) | 0.05 (0.02-0.14) |
| 0.120 | 0.08 (0.04-0.18) | **0.02 (0.00-0.09)** | 4/5 = 0.80 (0.38-0.96) | 0.05 (0.02-0.14) | 0.03 (0.01-0.11) | 1/3 = 0.33 (0.06-0.79) | 0.02 (0.00-0.09) |
| 0.180 | 0.02 (0.00-0.09) | **0.00 (0.00-0.06)** | 1/1 = 1.00 (0.21-1.00) | 0.00 (0.00-0.06) | 0.00 (0.00-0.06) | 0/0 | 0.00 (0.00-0.06) |

### Blind challenge: A2 on the keyed challenges (stored)

| Challenge | Tier | Shape | Slips | Flagged | Flags on the true book: route, stream, A2 z (fit first / fit second), pass | Claimed |
|---|---|---|---|---|---|---|
| C01 | T4 | B3 | 0.06 | False | none | False |
| C02 | T3 | B3 | 0.06 | False | none | False |
| C03 | T1 | B1_part2 | 0.00 | True | scan wh [13.02, 11.98] pass; refine w [0.36, 3.95] FAIL | True |
| C04 | T2 | B1_part2 | 0.06 | False | none | False |
| C05 | T2 | B3 | 0.06 | True | scan wh [8.15, 9.83] pass; refine wh [15.35, 17.04] pass | True |
| C06 | T3 | B3 | 0.06 | True | scan wh [9.14, 10.21] pass | True |
| C07 | T4 | B3 | 0.06 | False | none | False |
| C08 | T1 | B3 | 0.00 | True | scan w [16.63, 18.22] pass; scan wh [16.63, 18.22] pass | True |

### Which route carries the A2 cost (descriptive, written after the tables; keyed pairs pooled, units 0-3, all cells and both streams)

| Target, slips | Scan-route flags | pass A2 | Refinement flags | pass A2 | of which refinement-only (z < 7) | pass A2 |
|---|---|---|---|---|---|---|
| B3, 0 | 2,310 | 2,310 | 716 | 502 | 512 | 298 |
| B3, 0.062 | 775 | 774 | 1,266 | 812 | 992 | 538 |
| B1 part 2, 0 | 1,615 | 1,612 | 507 | 233 | 412 | 138 |
| B1 part 2, 0.062 | 129 | 128 | 323 | 78 | 301 | 56 |

(The counts are cell-streams, not trials; a cell flagged on both streams counts twice. The "which route" table is a reading of the stored per-flag results and was not part of the frozen statistics; it is not used for any band statement.) The refinement route's A2 re-fits the start and slip profile from half a key (157 numbers for B1 part 2), which is the likely reason it passes less often; that explanation was not tested.

## What A2 costs

- For keys the scan finds, nothing measurable: 5 of 4,829 scan-route flags fail A2 (1 for B3, 4 for B1 part 2).
- For slipped keys the cost is 0.14 (B3, same copy, prose) to 0.19 (B1 part 2, same copy, prose) in absolute power, and about half of B1-part-2 flags are not claimable. For a clean key numbered on a period edition it is 0.05 to 0.06 (B3) and 0.10 to 0.11 (B1 part 2).
- By imprint period (period edition, name list, slips; flag to claim): B3 to 1749 0.18 to 0.08; 1750-1799 0.38 to 0.28; to 1799 together 0.30 to 0.20 (0.16-0.26); 1800-1849 0.55 to 0.36 (11 pairs); 1850-1885 0.61 to 0.44. B1 part 2: 0.02 to 0.01, 0.03 to 0.01, 0.03 to 0.01, 0.04 to 0.02, 0.13 to 0.04.
- The tag (decode_ioc <= 0.12) never changed a claim count in any cell or case (140 of 140 tables equal).
- Pair clustering widens the intervals modestly (for example B3 period/name list/slips claim 0.31, Wilson 0.27-0.35, clustered 0.26-0.36); the Wilson intervals on trials were slightly too narrow, as expected.

## Closed key-search bands that would move (listed, not rebanded)

By the frozen decision rule (band of the claim point estimate below the band of the flag). Cells of this study:

| Cell | Flag | Claim | Band: flag to claim |
|---|---|---|---|
| B3, period edition, prose, no slips (edition drift) | 0.81 | 0.76 | closed to evidence against |
| B3, same copy, name list, slips | 0.61 | 0.47 | evidence against to too weak |
| B3, period edition, prose, slips | 0.59 | 0.46 | evidence against to too weak |
| B1 part 2, period edition, name list, no slips | 0.52 | 0.42 | evidence against to too weak |
| drift_refine B3, slip rate 0.03, every book's top 3 | 0.85 | 0.75 | closed to evidence against |
| drift_refine B3, 0.062 with hyphen mismatch | 0.60 | 0.45 | evidence against to too weak |
| drift_refine B3, slip rate 0.09 | 0.58 | 0.42 | evidence against to too weak |
| drift_refine B1 part 2, slip rate 0.03 | 0.62 | 0.42 | evidence against to too weak |
| could move (lower Wilson bound below the edge): drift_refine B3 at 0.062, top 3 (0.70 to 0.57, bound 0.44) and the K = 300 shortlist (0.52, bound 0.39) | | | evidence against, possibly too weak |

Rows and sentences that rest on those cells:
- **Verdict key-search row and page "period edition" sentence** (`results/final_verdict.md` line 16 and section 6): "a clean key counted on a period edition is found 0.76-0.81 (B3) and 0.52-0.66 (B1 part 2)" are flag figures. As claims they are 0.70-0.76 (B3, evidence against in both cells, one closed cell becomes evidence against) and 0.42-0.55 (B1 part 2: one evidence against, one too weak). The realistic-cell figures 0.44 and 0.07 become 0.31 and 0.02, same band.
- **H084 / H086 (B3 slipped keys, evidence against) and H085 / H087 (B1 part 2 slipped keys, too weak):** the 0.70 and 0.37 they rest on are 0.57 and 0.18 as claims: same band (the B3 interval 0.44-0.68 now reaches too weak to decide), no move by the point rule.
- **H089 and the H018/H019 closures that cite "power once refined 0.93 (B3) and 0.82 (B1 part 2)":** that number is for a refinement started at the true start. It is a refinement-route quantity, and the refinement-route A2 passes 54% (B3) and 19% (B1 part 2) of refinement-only flags with slips. The study did not measure the claim version of that number, so the rows cannot be shown to hold. They may move; this needs one more measurement (A2 on refinement started at the true start).
- **H071-H074 (clean keys, Gutenberg word scan), H081 and H082 (letter count, clean and one slip), H093 and H094 (DoI control, keys with at least 70% right):** these rest on scan-route power for keys with few or no slips. Clean-key claim power is 1.00 here, so they do not move on this evidence. The letter-count cells were not run through A2 themselves; the scan route's pass rate (5 failures in 4,829) is the evidence.
- **Drift-refine statement in `results/scan_triage.md` (about 70% B3, 37% B1 part 2) and the page's power sentences:** claim 0.57 and 0.18.

## Deviations

1. **Run command.** `.venv/bin/python -I beale/m850_power_to_claim.py <command>`; `-I -m beale.m850_power_to_claim` fails because isolated mode removes the working directory from the module path. The module adds the repository root itself.
2. **Formatting code added after the freeze.** The `md` command and the `band_moves` function in the report were added after the freeze commit. They implement the frozen band rule and the frozen decision rule and compute no new statistic.
3. **A refinement-route A2 for the K = 300 shortlist** was computed whenever a trial had rank <= 3 and a gain at or above the K = 300 threshold, which is wider than the top-3 flag; this is within the frozen plan (both flags were frozen).
4. **No other changes.** No flag threshold, window, seed or A2 setting was changed after any result was seen. The "which route" table is descriptive and post hoc, and labeled so.

## What would change the verdict

- A claim rule for slipped keys that does not re-fit the slip profile from half the cipher (for example a held-out check that fixes the profile from the full-key refinement and tests only on letters that did not influence the choice) would raise power to claim toward power to flag. That is a change to the acceptance rule and has to be an amendment applying to hypotheses not yet scored.
- Claim power for a refinement started at the true start (the 0.93 and 0.82 quantity) would settle H089 and the H018/H019 closures.
- Running A3, A5 and A7 on the planted keys would give power to a find, which is lower again.
- More pairs for 1800-1849 (11 pairs) would sharpen the by-period claim rows; the 1800-1849 row is not "too thin" under the 10-pair rule but is close.


## Files and how to reproduce

- Code: `beale/m850_power_to_claim.py` (`freeze`, `edition`, `synth`, `blind`, `report`, `md`).
- Data: `data/derived/power_to_claim/` (`frozen.json`, `edition_units.jsonl` with every regenerated unit and its A2 values, `synth_trials.jsonl`, `blind_a2.json`, `tables.md`, logs). `results/power_to_claim.json` holds every table and the band-move list.
- Reproduce (one process, about 50 minutes for the edition arm and 3 minutes for the synthetic arm): from the repository root, `NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m850_power_to_claim.py edition`, then `synth`, `blind`, `report`, `md`. The freeze is `frozen.json` (committed with `git add -f`).
- Compute used: edition arm 2,800 s, synthetic arm 162 s, one process; well inside the 2 hour limit.
