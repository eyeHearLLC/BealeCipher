Status: done (2026-12-06). M8.49, H267. Analysis plan frozen 2026-12-06 18:51:37 and committed (dc2ce94) before the computation; the audit's 77/256 and 7/256 and every published table were reproduced exactly first.

# Edition-drift power by imprint period

## Where we landed

**The pooled headline of the edition-drift test (0.44 for B3, 0.07 for B1 part 2) hides a steep rise with the imprint date of the period edition, so it should not be quoted as one number.** Cell: key numbered on a period edition, name-list plaintext, Beale-like slips (0.062); detection rate end to end, 4 trials per matched pair, pair-clustered 95% intervals.

| Period edition | Pairs | B3 | B1 part 2 |
|---|---|---|---|
| to 1749 | 24 | 0.18 (0.09-0.27) | 0.02 (0.00-0.07) |
| 1750-1799 | 40 | 0.38 (0.29-0.47) | 0.03 (0.01-0.07) |
| 1800-1849 | 11 | 0.68 (0.52-0.84); 0.55 (0.42-0.67) with all 12 units | 0.05 (0.00-0.15); 0.04 with all 12 units |
| 1850-1885 | 40 | 0.61 (0.53-0.68) | 0.13 (0.08-0.19) |
| **Editions to 1799** (the audit's cell) | 64 | **0.30** (77/256; 0.24-0.37) | **0.03** (7/256; 0.01-0.06) |
| **Editions to 1849** (printed before 1822, or near it) | 75 | **0.36** (107/300; 0.30-0.42) | **0.03** (9/300; 0.01-0.06) |
| Pooled to 1885 (published headline) | 115 | 0.44 (204/460; 0.40-0.49) | 0.07 (30/460; 0.04-0.09) |

- **The audit's figures reproduce:** 77/256 and 7/256 for editions to 1799, and every cell of the published pooled and by-period tables (80 cells, no difference).
- **Clustering matters little.** The design effect of the pair-clustered bootstrap is 1.0 for the pool and 0.8-1.4 in the strata on 4 units per pair (2.0 for 1800-1849 on all 12), so the pair-clustered intervals are at most about 20% wider than the trial-level Wilson intervals (40% for 1800-1849 on 12 units). The audit's worry about the intervals does not change any number.
- **The pooled B3 figure moves materially with period** (rule D1: to 1749, 1800-1849, 1850-1885, to 1799 and 1800-1885 each differ from 0.44 by at least 0.10, and 0.44 lies outside each one's interval). It is 0.18-0.38 for editions to 1799 and about 0.6 for editions from 1800. **The pooled B1-part-2 figure moves materially only toward later editions** (1850-1885, 0.13; 1800-1885, 0.11); for editions to 1849 it is 0.03 and for editions to 1799 0.03, drops of 3.5 and 3.8 points from 0.065 that fall just under the frozen 4-point rule (their intervals, 0.01-0.06, do exclude the pooled value).
- **No band changes.** Both targets stay "too weak to decide" for a key numbered on an edition printed before 1850 (B3 0.36, B1 part 2 0.03). B3 reaches "evidence against" only for editions of 1850-1885 (0.61) and, uncertainly, for 1800-1849 (0.55-0.68, band not determined).
- **The 1800-1849 stratum, where 1822 falls, still cannot carry a claim by itself.** It has 11 pairs (3 of 1800, 8 of 1835-49), the point estimate depends on the trial arm (0.68 on 4 units per pair, 0.55 on all 12) and its band is not determined (it straddles at least two bands). Its B1-part-2 rate (0.04-0.05) is no different from the editions before 1800. The sentence the verdict and the page can still use for a key printed before 1822 is the editions-to-1849 aggregate, and its band is determined: too weak to decide for both.

## Question

`results/edition_drift.md` measured how often a B3- or B1-part-2-shaped key is found when it was numbered on a period edition and the Gutenberg copy is what gets scanned. Its headline cell (period edition, name list, Beale-like slips of 0.062) is 0.44 for B3 and 0.07 for B1 part 2, pooled over keyed pairs with period editions printed up to 1885. `results/methods_audit.md` section 3 says the pool is dominated by late editions and that, for editions to 1799, the cell is 77/256 = 0.30 (B3) and 7/256 = 0.03 (B1 part 2), with intervals that ignore that each pair gives four trials. This workstream asks: does the headline move materially with the imprint period of the period edition, and which strata may the verdict and the page still quote?

## Design

- **Stored data only.** No trial is rerun and no real cipher is scored. Inputs: `data/derived/edition_drift/power/trials_part0of2.jsonl` and `trials_part1of2.jsonl` (1,512 trial units, one per pair, target and unit, with all eight cells' z, rank and gain under both hyphen conventions), `data/derived/edition_drift/pairs.json` (imprint year of each period edition), `results/edition_drift.json` (published tables, used only for the reproduction check). The trials are stored per pair, so the pair-clustered analysis is possible.
- **Detection** is `edition_drift.detected`, imported unchanged: z >= 7.0 on either hyphen convention, or the true start among the book's top 3 raw starts with a refinement gain of at least 3.71 (B3) or 3.59 (B1 part 2).
- **Strata** (imprint year of the period edition): to 1749, 1750-1799, 1800-1849, 1850-1885; aggregates: editions to 1799, 1800-1885, editions to 1849, and the pooled keyed set (the published headline). Keyed pairs only; the uncorrected-OCR pairs are not an imprint-period stratum.
- **Cells:** the full 2 x 2 x 2 design (copy numbered on: same Gutenberg copy or period edition; plaintext: prose or name list; Beale slips 0 or 0.062) for both targets; the headline cell is "period edition, name list, slips 0.062".

## Pre-registration

Frozen at **2026-12-06 18:51:37** in `data/derived/drift_by_period/frozen.json` (the plan is the `FROZEN` dictionary of `beale/m849_drift_by_period.py`, which refuses to run unless `frozen.json` holds exactly that plan). Committed before any number below was computed. Nothing in the stored tables was looked at in this workstream before the freeze except their structure (file layout, which pairs and units exist, that every pair's imprint year agrees with its stored period bin); the audit's 77/256 and 7/256 and the published pooled figures were known beforehand.

**Trials.** Arm A (primary): units 0-3 of every pair and target, 4 per pair, so 256 trials per target for editions to 1799, 460 for the pool and 44 for 1800-1849. Arm B (sensitivity, 1800-1849 only): all 12 units of its 11 pairs (132 per target), as in the published by-period row.

**Statistics.**
- Rate = k/n over the trials of the pairs in the group; an aggregate weights pairs by their trials, as the published pool does.
- Wilson 95% interval on trials (z = 1.959964).
- Pair-clustered percentile bootstrap: 10,000 draws, seed 2026120649 (`numpy.random.default_rng`), pairs resampled with replacement within each of the four imprint strata, all of a pair's trials kept together, one set of draws shared by every cell and both targets (so differences are paired); aggregates are recomputed from the same draws. Interval = 2.5 and 97.5 percentiles.
- Conservative interval = [min(clustered lower, Wilson lower), max(clustered upper, Wilson upper)]. Every decision rule uses it, so a bootstrap that collapses near 0 or 1 cannot be narrower than the trial-level interval.
- Design effect (DEFF) = bootstrap variance / binomial variance, where 0 < rate < 1.
- Descriptive only: pairs with 0, some or all 4 trials detected in the headline cell; leave-one-pair-out range of the headline rate; paired differences (1800-1849 minus to 1799; 1850-1885 minus to 1799; 1850-1885 minus 1800-1849) with clustered 95% intervals, no multiplicity adjustment.

**Too thin.** A group with fewer than 10 pairs is "too thin": its numbers are printed with the flag and no decision rule uses them.

**Bands.** `results/acceptance_rule.md` C on the rate: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide. A cell's band is "determined" when its whole conservative interval lies inside one band; otherwise it is reported as "straddles". The point-estimate band is shown beside it.

**Decision rules.**
- **D1, the headline moves materially with period** (per target). The reference is the pooled headline cell. A group (any of the seven strata and aggregates other than the pool) is material if it is not too thin, its rate differs from the pooled rate by at least delta (0.10 for B3, 0.04 for B1 part 2), and the pooled rate lies outside the group's conservative interval. The headline moves materially for a target if any group is material; the answer names the groups. delta for B1 part 2 was chosen knowing the audit's 0.30 and 0.03: 4 points is more than the half width of the published interval (0.025) and over half of the rate itself. A change of band (point estimate and determined band) is also reported.
- **D2, which strata the claim may use.** A group's headline-cell rate may be quoted as the power for a key numbered on an edition of that period if the group is not too thin and its band is determined. The pooled 0.44 / 0.07 sentence may stay as written only if D1 is false for that target; otherwise it must be restated by period. For a key printed before 1822 the figure to quote is the "editions to 1849" aggregate, with to 1799 and 1800-1849 beside it; 1850-1885 is not relevant to a 1822 key.

**Reproduction check (before anything else is quoted).** R1: editions to 1799, headline cell, arm A: 77/256 (B3) and 7/256 (B1 part 2). R2: the pooled keyed table, all 8 cells and both targets, k and n equal to `results/edition_drift.json`. R3: each of the four stored period rows (arm A for three, arm B for 1800-1849), all 8 cells and both targets. If any fails the report says so, lists every difference, and quotes no audit figure.

**Not done here.** No trial is rerun; no real cipher is scored; the detection thresholds are not re-estimated (M8.52 does the gain threshold by book size).

## Result

<!-- TABLES:start -->

**Pairs and trials per stratum** (arm A: 4 trials per pair and target)

| Stratum | Pairs | Distinct works | Imprint years | Trials per target | Too thin (< 10 pairs) |
|---|---|---|---|---|---|
| to 1749 | 24 | 24 | 1693-1749 | 96 | no |
| 1750-1799 | 40 | 40 | 1752-1798 | 160 | no |
| 1800-1849 | 11 | 11 | 1800-1849 | 44 | no |
| 1850-1885 | 40 | 40 | 1851-1880 | 160 | no |
| editions to 1799 | 64 | | | 256 | no |
| 1800-1885 | 51 | | | 204 | no |
| editions to 1849 | 75 | | | 300 | no |
| pooled (published headline) | 115 | | | 460 | no |

**Headline cell (period edition, name list, Beale slips 0.062), B3-shaped cipher (618 numbers), gain threshold 3.71.** Rate k/n, Wilson 95% on trials, pair-clustered 95% (bootstrap), conservative interval used by the rules, design effect, band.

| Stratum | Pairs | k/n | Rate | Wilson | Clustered | Conservative | DEFF | Band (point) | Band (interval) | Pairs with 0 / some / all 4 | Leave-one-pair-out |
|---|---|---|---|---|---|---|---|---|---|---|---|
| to 1749 | 24 | 17/96 | 0.18 | 0.11-0.27 | 0.09-0.27 | 0.09-0.27 | 1.31 | too weak to decide | too weak to decide | 12 / 12 / 0 | 0.15-0.18 |
| 1750-1799 | 40 | 60/160 | 0.38 | 0.30-0.45 | 0.29-0.47 | 0.29-0.47 | 1.44 | too weak to decide | too weak to decide | 8 / 29 / 3 | 0.36-0.39 |
| 1800-1849 | 11 | 30/44 | 0.68 | 0.53-0.80 | 0.52-0.84 | 0.52-0.84 | 1.25 | evidence against | straddles evidence against / closed | 0 / 7 / 4 | 0.65-0.72 |
| 1850-1885 | 40 | 97/160 | 0.61 | 0.53-0.68 | 0.54-0.68 | 0.53-0.68 | 0.84 | evidence against | evidence against | 1 / 34 / 5 | 0.60-0.62 |
| editions to 1799 | 64 | 77/256 | 0.30 | 0.25-0.36 | 0.24-0.37 | 0.24-0.37 | 1.36 | too weak to decide | too weak to decide | 20 / 41 / 3 | 0.29-0.31 |
| 1800-1885 | 51 | 127/204 | 0.62 | 0.55-0.69 | 0.56-0.69 | 0.55-0.69 | 0.93 | evidence against | evidence against | 1 / 41 / 9 | 0.61-0.64 |
| editions to 1849 | 75 | 107/300 | 0.36 | 0.30-0.41 | 0.30-0.42 | 0.30-0.42 | 1.22 | too weak to decide | too weak to decide | 20 / 48 / 7 | 0.35-0.36 |
| pooled (published headline) | 115 | 204/460 | 0.44 | 0.40-0.49 | 0.40-0.49 | 0.40-0.49 | 1.02 | too weak to decide | too weak to decide | 21 / 82 / 12 | 0.44-0.45 |

**All eight cells, B3-shaped cipher (618 numbers), gain threshold 3.71.** Rate (conservative interval); trials as above.

| Cell | to 1749 | 1750-1799 | 1800-1849 | 1850-1885 | editions to 1799 | 1800-1885 | editions to 1849 | pooled (published headline) |
|---|---|---|---|---|---|---|---|---|
| same Gutenberg copy, prose, slips 0 | 1.00 (0.96-1.00) | 1.00 (0.98-1.00) | 1.00 (0.92-1.00) | 1.00 (0.98-1.00) | 1.00 (0.99-1.00) | 1.00 (0.98-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| same Gutenberg copy, prose, slips 0.062 | 0.69 (0.59-0.77) | 0.73 (0.66-0.81) | 0.89 (0.76-0.95) | 0.78 (0.70-0.83) | 0.71 (0.66-0.77) | 0.80 (0.74-0.85) | 0.74 (0.69-0.79) | 0.75 (0.71-0.79) |
| same Gutenberg copy, name list, slips 0 | 1.00 (0.96-1.00) | 1.00 (0.98-1.00) | 1.00 (0.92-1.00) | 1.00 (0.98-1.00) | 1.00 (0.99-1.00) | 1.00 (0.98-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| same Gutenberg copy, name list, slips 0.062 | 0.52 (0.42-0.62) | 0.57 (0.49-0.66) | 0.77 (0.63-0.87) | 0.64 (0.56-0.72) | 0.55 (0.49-0.62) | 0.67 (0.60-0.74) | 0.59 (0.53-0.64) | 0.61 (0.56-0.65) |
| period edition, prose, slips 0 | 0.48 (0.35-0.59) | 0.82 (0.75-0.89) | 0.95 (0.85-1.00) | 0.96 (0.89-0.99) | 0.70 (0.63-0.76) | 0.96 (0.91-0.99) | 0.73 (0.68-0.79) | 0.81 (0.77-0.85) |
| period edition, prose, slips 0.062 | 0.26 (0.16-0.38) | 0.57 (0.48-0.66) | 0.80 (0.64-0.93) | 0.74 (0.67-0.82) | 0.46 (0.39-0.53) | 0.75 (0.69-0.82) | 0.51 (0.44-0.57) | 0.59 (0.54-0.64) |
| period edition, name list, slips 0 | 0.39 (0.26-0.51) | 0.77 (0.68-0.84) | 0.93 (0.82-1.00) | 0.94 (0.87-0.99) | 0.62 (0.55-0.69) | 0.94 (0.88-0.98) | 0.67 (0.61-0.73) | 0.76 (0.72-0.80) |
| period edition, name list, slips 0.062 | 0.18 (0.09-0.27) | 0.38 (0.29-0.47) | 0.68 (0.52-0.84) | 0.61 (0.53-0.68) | 0.30 (0.24-0.37) | 0.62 (0.55-0.69) | 0.36 (0.30-0.42) | 0.44 (0.40-0.49) |

Paired differences in the headline cell (clustered 95%):

| Difference | Rate difference | Clustered 95% | Differs from 0 |
|---|---|---|---|
| 1800-1849 minus to1799 | +0.38 | +0.21 to +0.55 | yes |
| 1850-1885 minus to1799 | +0.31 | +0.21 to +0.40 | yes |
| 1850-1885 minus 1800-1849 | -0.08 | -0.25 to +0.09 | no |

**Headline cell (period edition, name list, Beale slips 0.062), B1-part-2-shaped cipher (314 numbers), gain threshold 3.59.** Rate k/n, Wilson 95% on trials, pair-clustered 95% (bootstrap), conservative interval used by the rules, design effect, band.

| Stratum | Pairs | k/n | Rate | Wilson | Clustered | Conservative | DEFF | Band (point) | Band (interval) | Pairs with 0 / some / all 4 | Leave-one-pair-out |
|---|---|---|---|---|---|---|---|---|---|---|---|
| to 1749 | 24 | 2/96 | 0.02 | 0.01-0.07 | 0.00-0.05 | 0.00-0.07 | 0.92 | too weak to decide | too weak to decide | 22 / 2 / 0 | 0.01-0.02 |
| 1750-1799 | 40 | 5/160 | 0.03 | 0.01-0.07 | 0.01-0.06 | 0.01-0.07 | 0.90 | too weak to decide | too weak to decide | 35 / 5 / 0 | 0.03-0.03 |
| 1800-1849 | 11 | 2/44 | 0.05 | 0.01-0.15 | 0.00-0.11 | 0.00-0.15 | 0.85 | too weak to decide | too weak to decide | 9 / 2 / 0 | 0.03-0.05 |
| 1850-1885 | 40 | 21/160 | 0.13 | 0.09-0.19 | 0.08-0.19 | 0.08-0.19 | 1.06 | too weak to decide | too weak to decide | 24 / 16 / 0 | 0.12-0.14 |
| editions to 1799 | 64 | 7/256 | 0.03 | 0.01-0.06 | 0.01-0.05 | 0.01-0.06 | 0.91 | too weak to decide | too weak to decide | 57 / 7 / 0 | 0.02-0.03 |
| 1800-1885 | 51 | 23/204 | 0.11 | 0.08-0.16 | 0.07-0.16 | 0.07-0.16 | 1.03 | too weak to decide | too weak to decide | 33 / 18 / 0 | 0.10-0.12 |
| editions to 1849 | 75 | 9/300 | 0.03 | 0.02-0.06 | 0.01-0.05 | 0.01-0.06 | 0.89 | too weak to decide | too weak to decide | 66 / 9 / 0 | 0.03-0.03 |
| pooled (published headline) | 115 | 30/460 | 0.07 | 0.05-0.09 | 0.04-0.09 | 0.04-0.09 | 0.97 | too weak to decide | too weak to decide | 90 / 25 / 0 | 0.06-0.07 |

**All eight cells, B1-part-2-shaped cipher (314 numbers), gain threshold 3.59.** Rate (conservative interval); trials as above.

| Cell | to 1749 | 1750-1799 | 1800-1849 | 1850-1885 | editions to 1799 | 1800-1885 | editions to 1849 | pooled (published headline) |
|---|---|---|---|---|---|---|---|---|
| same Gutenberg copy, prose, slips 0 | 1.00 (0.96-1.00) | 1.00 (0.98-1.00) | 1.00 (0.92-1.00) | 1.00 (0.98-1.00) | 1.00 (0.99-1.00) | 1.00 (0.98-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| same Gutenberg copy, prose, slips 0.062 | 0.33 (0.23-0.44) | 0.35 (0.26-0.44) | 0.27 (0.16-0.42) | 0.41 (0.33-0.48) | 0.34 (0.28-0.41) | 0.38 (0.31-0.45) | 0.33 (0.27-0.39) | 0.36 (0.31-0.40) |
| same Gutenberg copy, name list, slips 0 | 1.00 (0.96-1.00) | 1.00 (0.98-1.00) | 1.00 (0.92-1.00) | 1.00 (0.98-1.00) | 1.00 (0.99-1.00) | 1.00 (0.98-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| same Gutenberg copy, name list, slips 0.062 | 0.10 (0.05-0.18) | 0.11 (0.06-0.17) | 0.14 (0.05-0.27) | 0.14 (0.09-0.21) | 0.11 (0.07-0.15) | 0.14 (0.09-0.20) | 0.11 (0.08-0.15) | 0.12 (0.09-0.16) |
| period edition, prose, slips 0 | 0.27 (0.16-0.40) | 0.65 (0.56-0.74) | 0.82 (0.68-0.93) | 0.87 (0.80-0.93) | 0.51 (0.43-0.58) | 0.86 (0.79-0.92) | 0.55 (0.49-0.62) | 0.66 (0.61-0.71) |
| period edition, prose, slips 0.062 | 0.06 (0.01-0.13) | 0.20 (0.12-0.28) | 0.16 (0.05-0.30) | 0.34 (0.26-0.41) | 0.15 (0.10-0.20) | 0.30 (0.24-0.37) | 0.15 (0.10-0.20) | 0.22 (0.17-0.26) |
| period edition, name list, slips 0 | 0.15 (0.04-0.27) | 0.47 (0.37-0.58) | 0.70 (0.50-0.91) | 0.72 (0.64-0.81) | 0.35 (0.27-0.43) | 0.72 (0.64-0.80) | 0.40 (0.33-0.48) | 0.52 (0.46-0.57) |
| period edition, name list, slips 0.062 | 0.02 (0.00-0.07) | 0.03 (0.01-0.07) | 0.05 (0.00-0.15) | 0.13 (0.08-0.19) | 0.03 (0.01-0.06) | 0.11 (0.07-0.16) | 0.03 (0.01-0.06) | 0.07 (0.04-0.09) |

Paired differences in the headline cell (clustered 95%):

| Difference | Rate difference | Clustered 95% | Differs from 0 |
|---|---|---|---|
| 1800-1849 minus to1799 | +0.02 | -0.04 to +0.08 | no |
| 1850-1885 minus to1799 | +0.10 | +0.05 to +0.16 | yes |
| 1850-1885 minus 1800-1849 | +0.09 | +0.01 to +0.16 | yes |

**Sensitivity, arm B (1800-1849 with all 12 units per pair, 132 trials per target; the published by-period row)**

| Target | k/n headline cell | Rate | Wilson | Clustered | Conservative | DEFF |
|---|---|---|---|---|---|---|
| B3 | 72/132 | 0.55 | 0.46-0.63 | 0.42-0.67 | 0.42-0.67 | 2.00 |
| B1_part2 | 5/132 | 0.04 | 0.02-0.09 | 0.00-0.08 | 0.00-0.09 | 1.40 |

**Decision rules (D1) applied to the headline cell**

B3: pooled rate 0.444 (too weak to decide); delta 0.10; headline moves materially: **yes** (to1749, 1800-1849, 1850-1885, to1799, from1800).

| Group | Pairs | Rate | Difference from pooled | Pooled outside conservative interval | Material | Band (point) | Band (interval) | Figure usable (band determined) |
|---|---|---|---|---|---|---|---|---|
| to 1749 | 24 | 0.18 | -0.27 | yes | yes | too weak to decide | too weak to decide | yes |
| 1750-1799 | 40 | 0.38 | -0.07 | no | no | too weak to decide | too weak to decide | yes |
| 1800-1849 | 11 | 0.68 | +0.24 | yes | yes | evidence against | straddles evidence against / closed | no |
| 1850-1885 | 40 | 0.61 | +0.16 | yes | yes | evidence against | evidence against | yes |
| editions to 1799 | 64 | 0.30 | -0.14 | yes | yes | too weak to decide | too weak to decide | yes |
| 1800-1885 | 51 | 0.62 | +0.18 | yes | yes | evidence against | evidence against | yes |
| editions to 1849 | 75 | 0.36 | -0.09 | yes | no | too weak to decide | too weak to decide | yes |

B1_part2: pooled rate 0.065 (too weak to decide); delta 0.04; headline moves materially: **yes** (1850-1885, from1800).

| Group | Pairs | Rate | Difference from pooled | Pooled outside conservative interval | Material | Band (point) | Band (interval) | Figure usable (band determined) |
|---|---|---|---|---|---|---|---|---|
| to 1749 | 24 | 0.02 | -0.04 | no | no | too weak to decide | too weak to decide | yes |
| 1750-1799 | 40 | 0.03 | -0.03 | no | no | too weak to decide | too weak to decide | yes |
| 1800-1849 | 11 | 0.05 | -0.02 | no | no | too weak to decide | too weak to decide | yes |
| 1850-1885 | 40 | 0.13 | +0.07 | yes | yes | too weak to decide | too weak to decide | yes |
| editions to 1799 | 64 | 0.03 | -0.04 | yes | no | too weak to decide | too weak to decide | yes |
| 1800-1885 | 51 | 0.11 | +0.05 | yes | yes | too weak to decide | too weak to decide | yes |
| editions to 1849 | 75 | 0.03 | -0.04 | yes | no | too weak to decide | too weak to decide | yes |

**Reproduction check**

- R1 (editions to 1799, period edition / name list / slips 0.062): B3 77/256 (expected 77/256, ok); B1 part 2 7/256 (expected 7/256, ok).
- R2 (pooled keyed table, 16 cells): 0 mismatches against `results/edition_drift.json`.
- R3 (four stored period rows, 64 cells): 0 mismatches.

<!-- TABLES:end -->

## Reading the other cells

- **A clean key (slips 0) numbered on a period edition** is found in the period-edition / prose cell at 0.48 (B3) and 0.27 (B1 part 2) for editions to 1749, 0.82 and 0.65 for 1750-1799, and 0.95-0.96 and 0.82-0.87 from 1800 on (pooled 0.81 and 0.66; editions to 1849: 0.73 and 0.55). With a name list instead of prose: pooled 0.76 and 0.52, editions to 1849 0.67 and 0.40, editions to 1799 0.62 and 0.35. The verdict's "0.76-0.81 (B3) and 0.52-0.66 (B1 part 2)" for a clean key on a period edition is therefore a pool dominated by editions after 1799.
- **The same-copy cells vary much less with period than the period-edition cells** (B3, same copy, name list, slips 0.062: 0.52, 0.57, 0.77, 0.64 across the four strata, against 0.18, 0.38, 0.68, 0.61 for the period edition; B1 part 2: 0.10-0.14 against 0.02-0.13), so most of the gradient is drift, though some of it is which books were drawn (the same-copy rate also rises from 0.52 to 0.77 for the 1800-1849 pairs). Same-copy / prose / slips 0.062 is 0.69-0.89 (B3) and 0.27-0.41 (B1 part 2) across the strata, pooled 0.75 and 0.36 as published.
- **Pair profile of the headline cell.** B3, editions to 1799: 20 of 64 pairs were never detected in 4 trials and 3 always were; from 1800: 1 of 51 never, 9 always. B1 part 2: no pair was detected in all 4 trials in any stratum; 57 of 64 pairs to 1799 never were.
- **Leave-one-pair-out** moves no stratum rate by more than 0.04 (1800-1849 B3: 0.65-0.72), so no single book drives a stratum.

## Band, and what the claim may still say

Bands by `results/acceptance_rule.md` C, for the headline cell (a key numbered on a period edition, hiding a name list, with Beale-like slips). "Determined" means the whole conservative interval lies in one band.

| Stratum | B3 | B1 part 2 |
|---|---|---|
| to 1749 | 0.18, too weak to decide (determined) | 0.02, too weak (determined) |
| 1750-1799 | 0.38, too weak (determined) | 0.03, too weak (determined) |
| 1800-1849 (11 pairs) | 0.68 (arm A) or 0.55 (arm B); evidence against by point estimate, band **not determined**; figure not usable alone | 0.05, too weak (determined) |
| 1850-1885 | 0.61, evidence against (determined) | 0.13, too weak (determined) |
| Editions to 1799 | 0.30, too weak (determined) | 0.03, too weak (determined) |
| **Editions to 1849** | **0.36 (0.30-0.42), too weak (determined)** | **0.03 (0.01-0.06), too weak (determined)** |
| Pooled to 1885 | 0.44, too weak (determined) | 0.07, too weak (determined) |

For the coordinator (verdict and page; this workstream does not edit them):

1. **Keep "too weak to decide" for both targets** for a key numbered on a period edition with Beale-like slips and a name list, if the edition was printed before 1850. No closed key-search band moves.
2. **Replace the pooled 0.44 / 0.07 by period-specific figures where the sentence is about 1822.** Supported: B3 0.36 (0.30-0.42) and B1 part 2 0.03 (0.01-0.06) for editions printed up to 1849 (75 pairs, 300 trials each); B3 0.30 and B1 part 2 0.03 for editions to 1799. The pooled figures may remain only with the qualification that they pool editions up to 1885 and that later editions (1850-1885: 0.61 and 0.13) raise them; as a statement about the books of 1822 they overstate B3 by about 0.08 and B1 part 2 by about 0.035. This also answers the open caveat in the verdict ("the rate for a book as printed near 1822 is not yet measured"): it is measured for the pre-1850 pool, not for 1800-1849 alone.
3. **Do not quote the 1800-1849 stratum alone** as a power figure. It has 11 pairs, its B3 estimate depends on the trial arm (0.55 or 0.68), and its band is not determined. Its small size is why no claim can be made specifically for 1800-1849 editions; the editions-to-1849 aggregate is the figure that includes those 11 pairs.
4. **The clean-key sentence also moves.** "A clean key counted on a period edition is found 0.76-0.81 (B3) and 0.52-0.66 (B1 part 2)" pools editions to 1885; for editions to 1849 it is 0.67-0.73 and 0.40-0.55. That moves B1 part 2 for a clean period-edition key from evidence against (pooled 0.52-0.66) to too weak by the point estimate for the name-list cell (0.40); the coordinator should check which cell the sentence means.
5. **"0.07 (0.32 with M8.22's slip-proof search)"** is not measured here: the 0.32 comes from a different measurement (M8.22) that was not stratified; it should not be placed next to the period-specific 0.03 without a note.
6. **The page's "345 real period printings" (line 862 of the template)** describes the drift measurement; the power figures 44% and 7% rest on 115 keyed pairs of the 345 (24, 40, 11 and 40 by period), not 345.

## Deviations

- **Code fix after the freeze commit** (dc2ce94): the first run failed in arm B with a `KeyError` because the paired-difference block asked for the `to1799` aggregate, which arm B does not hold. The fix skips the differences when either group is absent (`beale/m849_drift_by_period.py`). The frozen plan is unchanged (the plan hash in `frozen.json` was checked against the module before computing, and again by `run`).
- **delta for B1 part 2** (0.04) was set knowing the audit's 0.30 and 0.03, as stated in the pre-registration. The result that matters is robust to it: the B1-part-2 bands do not change for any delta.
- **No other deviation.** Imprint years agree with the stored period bins for all 115 keyed pairs (the module stops otherwise); no stratum is too thin by the frozen rule (smallest: 11 pairs).

## What would change the verdict

- **More 1800-1849 editions in the trial.** Eleven pairs, of which 8 are from 1835-49, cannot give a determined band for the period of the story. A power test on pairs matched from this window (the local keyed corpora hold almost none that are also on Gutenberg; `results/edition_drift.md` tried 58 DocSouth documents and matched 7) would settle whether B3 for an 1822 edition is nearer 0.55 (evidence against) or the 0.30-0.38 of the editions before 1800. B1 part 2 would stay too weak under any plausible value (0.02-0.13 across strata).
- **A key numbered on a different printing of the same book** than either the Gutenberg copy or an Evans/ECCO/DocSouth transcription, or the reverse direction (period corpus scanned, key numbered on a modern text): neither was run.
- **Anything that cuts drift inside the key span** (a scan that follows more than 42-word offset jumps, or a search over several editions) would raise the early strata the most; it would not change the bands for B1 part 2.

## Files and how to reproduce

- `beale/m849_drift_by_period.py`: `freeze` (writes the frozen plan), `run` (computes), `report` (injects the tables). Run as `.venv/bin/python -m beale.m849_drift_by_period run` (without `-I`: with `-I` the interpreter does not put the repo root on the path and `import beale` fails; the module reads only the project's own outputs, not downloaded files). It reads only `data/derived/edition_drift/power/trials_*.jsonl`, `data/derived/edition_drift/pairs.json` and `results/edition_drift.json`, and runs in under a second on one process.
- `data/derived/drift_by_period/frozen.json`: the plan, its hash and the freeze time (force-added to git); `tables.md` and `run_result_copy.json`: the generated tables and the result.
- `results/drift_by_period.json`: every number (all 8 cells for every stratum, aggregate and target with k, n, rate, Wilson, clustered and conservative intervals, DEFF, bands, pair profiles, paired differences, arm B, decisions, reproduction check).
- Seed 2026120649, 10,000 draws; rerunning gives the same numbers.
