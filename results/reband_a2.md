Status: done (2026-12-09). Workstream M8.76 (H294). Cell definitions frozen and committed at 30b9242 (2026-12-09T07:40:42) before any re-banded claim power was computed. Every gate passed with 0 mismatches. No real candidate was rescored.

# M8.76: re-banding the earlier slipped-key pipelines under Amendment 3's slip-tolerant A2

## Where we landed

Amendment 3's check barely moves these pipelines. With A2 met by the check, or by either route, claim power rises by 0.01 to 0.07 in the slipped cells and stays below flag power, which sets the ceiling. In every cell the check fails only 0.5% to 15% of flagged plants, so these pipelines' bottleneck is the flag, not A2. **No row band moves for any pipeline that had a real pass** (M8.57 at K = 300; M8.67 at K = 3,000 and K = all). M8.57's B3 row stays too weak to decide at 0.498 [0.470, 0.527], just under the line. B1 part 2 stays too weak to decide in every pipeline and configuration (0.15 to 0.18 at Beale's rate). Two cells cross a band line, and two non-primary B3 configurations move up by the point estimate. None of these reaches "closed" for a row.

Primary configurations, pooled over the four corpora (n = 1,200 per cell; claim with Wilson 95%). "Either" equals "check" to within 0.001 in every cell.

| Pipeline (real pass) | Cipher | Slip | Flag (ceiling) | Claim, frozen A2 | Claim, check | Claim, either | Row band, frozen -> either |
|---|---|---|---|---|---|---|---|
| M8.57, K = 300 (null) | B3 | 0.03 | 0.713 | 0.701 | 0.709 [0.683, 0.734] | 0.709 | |
| | B3 | 0.062 | 0.504 | 0.487 | 0.498 [0.470, 0.527] | 0.498 | too weak -> too weak (no move) |
| | B1 part 2 | 0.03 | 0.439 | 0.393 | 0.427 [0.399, 0.455] | 0.427 | |
| | B1 part 2 | 0.062 | 0.177 | 0.150 | 0.168 [0.148, 0.191] | 0.168 | too weak -> too weak |
| M8.67, K = 3,000 (null) | B3 | 0.03 | 0.748 | 0.717 | 0.740 [0.714, 0.764] | 0.740 | |
| | B3 | 0.062 | 0.547 | 0.507 | 0.533 [0.505, 0.561] | 0.533 | evidence against -> evidence against (lower bound: too weak -> evidence against) |
| | B1 part 2 | 0.062 | 0.192 | 0.146 | 0.175 [0.154, 0.198] | 0.175 | too weak -> too weak |
| M8.67, K = all (null) | B3 | 0.062 | 0.573 | 0.514 | 0.557 [0.529, 0.585] | 0.557 | evidence against -> evidence against (lower bound: too weak -> evidence against) |
| | B1 part 2 | 0.062 | 0.198 | 0.142 | 0.175 [0.154, 0.198] | 0.175 | too weak -> too weak |
| M8.73, K = all (no real pass) | B3 | 0.03 | 0.853 | 0.780 | 0.834 [0.812, 0.854] | 0.834 | cell: evidence against -> **closed** |
| | B3 | 0.062 | 0.680 | 0.578 | 0.650 [0.623, 0.676] | 0.650 | evidence against -> evidence against |
| | B1 part 2 | 0.062 | 0.190 | 0.121 | 0.166 [0.146, 0.188] | 0.166 | too weak -> too weak |

Slip 0 is 0.998 (B3) and 0.999 (B1 part 2) for every pipeline and every route: closed throughout. The best slipped B3 claim of any of these pipelines at Beale's rate is M8.73 K = all, 0.650. That is far below the 0.815 that M8.74's lattice scan reaches with the same check (`results/slip_a2.md`), because these pipelines flag at most 0.68 of the plants.

**Bands that move** (point estimate, `acceptance_rule.md` C):

- Row **M8.67 K = 1,000, B3** (descriptive; the real pass did not use K = 1,000): too weak (0.497) -> evidence against (0.513).
- Row **M8.69 K = 3,000, m = 10, B3** (no real pass): too weak (0.496) -> evidence against (0.527).
- Cell **M8.73 B3, slip 0.03**: evidence against -> closed at K = all (0.780 -> 0.834) and at K = 3,000 (0.778 -> 0.817). The row stays evidence against, set by Beale's rate.
- Lower-bound bands (shown beside the point bands, not used to band): the B3 rows of M8.67 K = 3,000 and K = all, and of M8.69 at K = 3,000 with m = 1 and 3 and at K = all with m = 1, 3 and 10, move from too weak to evidence against.

**Bands that do not move:** every B1 part 2 row (too weak to decide); M8.57's B3 row (too weak to decide, 0.487 -> 0.498); the B3 rows of M8.67 K = 3,000 and K = all, M8.69 (all but K = 3,000, m = 10) and M8.73 (evidence against); every slip-0 cell (closed).

The reading of Amendment 3 does not matter here. If a scan-route flag (the fixed-offset scan, not a slip-tolerant statistic) may use only the frozen A2, claim power changes by at most 0.002 in any cell ("either, refined route only" in `results/reband_a2.json`).

## Question

Amendment 3 (2026-12-08) lets rule A2 be met by M8.75's slip-tolerant held-out check. The earlier slipped-key pipelines were banded with the frozen A2, which fails many slipped keys. Keeping each pipeline's frozen flag rule, how much do claim power and the bands change when A2 may be met by the check?

## Design

The pre-registration below is the design. In short, each pipeline's frozen flag rule is applied through its own module (`m867_longer_shortlist.derive`, `m869_start_rule.outcome`, `m873_all_streams.outcome`) to its own stored planted rows. Claim = flagged and A2 met by the frozen A2 by route, the check, or either. The check's result on each trial's encoder stream comes from M8.75's stored rows (`data/derived/slip_a2/plant_w*.jsonl`, `lat_slide|ext`, mark 3.0). That result does not depend on the flagged start, because the check fits over every start. Code: `beale/m876_reband_a2.py` (`verify`, `reband`); outputs `data/derived/reband_a2/` and `results/reband_a2.json`.

## Pre-registration

Written 2026-12-09T07:40 and committed ("M8.76: cell definitions frozen before the re-banding was computed") before any re-banded claim power was computed. Nothing in this section is changed after that commit; any departure is a dated deviation below.

**Question.** Amendment 3 (`results/acceptance_rule.md`, 2026-12-08) lets rule A2 be met by the slip-tolerant held-out check of `beale/m875_slip_a2.py` (variant `lat_slide|ext`, pass mark 3.0 for B3 and B1 part 2, `data/derived/slip_a2/frozen.json`). How do the claim power and the bands of the earlier slipped-key pipelines (M8.57, M8.67, M8.69, M8.73) change when their frozen flag rules are kept and A2 may be met by that check?

**Pipelines and configurations (cells are defined for each).** Every pipeline's frozen flag rule is imported from its own module and applied to its own stored planted rows; no flag threshold, cutoff or null is recomputed.

| Pipeline | Configurations | Flag rule (frozen, from the module) | Real pass |
|---|---|---|---|
| M8.57 (`m857_period_planted`, `trials.jsonl`) | K = 300 | scan route (encoder window z >= 7) or shortlisted refinement (best stream is the encoder's, global start within +-12, scan z >= the K = 300 cutoff, gain >= 2.503 / 2.223) | the period-corpora pass: null |
| M8.67 (`m867_longer_shortlist.derive` on M8.57's rows) | K = 3,000 (primary); K = all (secondary); K = 1,000 descriptive only | M8.57's rule with that K's cutoff and gain threshold (`frozen.json`) | null at K = 3,000 and K = all |
| M8.69 (`m869_start_rule.outcome`, `plant_w*.jsonl`) | K in {3,000, all} x m in {1, 3, 10}, A2 variant "base" (the frozen rule) | scan route, or a refined top-m peak of the candidate stream within +-12 of the truth with gain >= the (K, m) threshold | not run (gate not met) |
| M8.73 (`m873_all_streams.outcome`, `plant_w*.jsonl`) | K in {3,000, all} | scan route, or the encoder stream's refined best start within +-12 of the truth with gain >= the K threshold | not run (gate not met) |

M8.69's "refit" A2 is a candidate amendment that was never adopted, so it is not a route here; its stored claim is shown only for reference.

**Cell.** Pipeline configuration x cipher (B3, B1 part 2 = `B1[206:]`) x slip rate (0, 0.03, the Declaration's 5/81 = 0.0617), pooled over the four corpora (Evans, ECCO, DocSouth, Wright), n = 1,200 planted trials (M8.57's 7,200 trials, replanted draw for draw in every pipeline). Per-corpus cells are reported descriptively.

**Claim in a cell, three routes.** A trial counts as claimed when the pipeline's frozen rule flags it and A2 is met by:

1. **frozen A2**: the frozen rule by the flagged route, exactly as the pipeline stored it (scan route: `_a2_scan`; refined route: `_a2_refined` / `a2_refined`, both halves z_heldout >= 3.0). This must reproduce each pipeline's stored claim counts.
2. **check (Amendment 3)**: the M8.75 check (`lat_slide|ext`) on the encoder's stream passes at its frozen mark 3.0 (smaller of the two held-out z >= 3.0), whichever route flagged.
3. **either**: frozen A2 by route, or the check.

Secondary (sensitivity, does not set a band): "either, check on the refined route only", where a scan-route flag (the fixed-offset scan, not a slip-tolerant statistic) may use only the frozen A2. This shows whether the reading of Amendment 3's "found by a slip-tolerant statistic" matters.

**Where the check's result comes from.** The check fits on every start of the stream, so its result depends only on the encoder's stream and the planted cipher, not on the pipeline's flagged start. M8.75 already ran it on the encoder's stream of all 7,200 replanted trials (`data/derived/slip_a2/plant_w*.jsonl`, `var["lat_slide|ext"]`). Those stored results are used, after these gates:

- **Plant identity.** For every trial, M8.75's row and the pipeline's row agree on p0, the encoder window scan z and the document's best scan z (0 mismatches).
- **Check reproduction.** The check is recomputed with M8.75's seeds on a random sample of 200 trials (sample seed 2026120976; 100 per cipher, slip rates mixed) and must match the stored halves exactly (0 mismatches).
- **Flag reproduction (the brief's gate).** Each pipeline's stored flags and claims reproduce with 0 mismatches: M8.57 row by row (`flagged`, `claimed`, `claimed_tag`); M8.67, M8.69 and M8.73 cell by cell (flag count and frozen-A2 claim count in every stored power cell, per corpus and pooled). M8.69's and M8.73's own `reproduction()` gates are re-run and must show 0 mismatches.

If any gate fails, the failing pipeline is reported as not done with the reason, and no approximation is substituted.

**Reported per cell.** Flag power (the ceiling), claim power under each of the three routes, each with a Wilson 95% interval (no continuity correction), the band of each route by `acceptance_rule.md` C on the point estimate (closed >= 0.80, evidence against 0.50 to 0.80, too weak to decide < 0.50), and the band of the Wilson lower bound beside it.

**Row band.** A row is pipeline configuration x cipher; it takes the lowest cell over the three slip rates. Moves are stated per row and per cell as frozen A2 band -> check band -> either band.

**Not done here.** No new null, no new flag threshold, no new planted trial, and no real candidate is rescored (the real passes that ran, M8.57's and M8.67's, flagged nothing; M8.69 and M8.73 had no real pass). A band from a pipeline with no real pass is a power statement only, not a closure.

**Compute.** Reads stored rows; the only recomputation is the 200-trial check sample (about 0.4 s a trial). Well under the 2-hour limit.

## Result

**Gates (all 0 mismatches).**

| Gate | Compared | Mismatches |
|---|---|---|
| Plant identity: M8.75's check rows against M8.57's, M8.69's and M8.73's stored rows (p0, encoder window z, document z) | 3 x 7,200 trials | 0 |
| The check recomputed on 200 sampled trials (seed 2026120976, 100 per cipher), all six variants, every field | 200 | 0 (41.7 s) |
| M8.57: `flagged`, `claimed`, `claimed_tag` re-derived row by row (K = 300) | 7,200 | 0 |
| M8.67: flag and claim counts per stored cell, K = 300, 1,000, 3,000, all | 4 x 30 cells | 0 |
| M8.69: flag and claim counts per stored cell, all 12 configurations; its own `reproduction()` | 12 x 30 cells; 7,200 rows | 0; 0 |
| M8.73: flag and claim counts per stored cell, K = 3,000 and all; its own `reproduction()` | 2 x 30 cells; 7,200 rows | 0; 0 |

Every pipeline was re-banded; none was left undone. Nothing had to be recomputed except the 200-trial check sample, because M8.75 had already run the check on the encoder's stream of all 7,200 replanted trials.

**All configurations, pooled (n = 1,200 per cell).** Flag; claim under frozen A2, check and either (Wilson 95% for check); the check's miss rate among flagged plants. Rows marked * had no real pass (power statement only). The per-corpus cells are in `results/reband_a2.json` (`tables`).

| Pipeline | Cipher | Slip | Flag | Frozen | Check [Wilson 95%] | Either | Check miss | Cell band frozen -> check -> either |
|---|---|---|---|---|---|---|---|---|
| M8.57 K=300 | B3 | 0.03 | 0.713 | 0.701 | 0.709 [0.683, 0.734] | 0.709 | 0.005 | EA -> EA -> EA |
| M8.57 K=300 | B3 | 0.062 | 0.504 | 0.487 | 0.498 [0.470, 0.527] | 0.498 | 0.012 | TW -> TW -> TW |
| M8.57 K=300 | B1 pt 2 | 0.03 | 0.439 | 0.393 | 0.427 [0.399, 0.455] | 0.427 | 0.029 | TW -> TW -> TW |
| M8.57 K=300 | B1 pt 2 | 0.062 | 0.177 | 0.150 | 0.168 [0.148, 0.191] | 0.168 | 0.052 | TW -> TW -> TW |
| M8.67 K=1000 (descr.) | B3 | 0.03 | 0.733 | 0.709 | 0.727 [0.701, 0.751] | 0.727 | 0.009 | EA -> EA -> EA |
| M8.67 K=1000 (descr.) | B3 | 0.062 | 0.523 | 0.497 | 0.513 [0.485, 0.541] | 0.513 | 0.019 | TW -> EA -> EA |
| M8.67 K=1000 (descr.) | B1 pt 2 | 0.03 | 0.462 | 0.398 | 0.445 [0.417, 0.473] | 0.445 | 0.036 | TW -> TW -> TW |
| M8.67 K=1000 (descr.) | B1 pt 2 | 0.062 | 0.182 | 0.147 | 0.169 [0.149, 0.191] | 0.170 | 0.073 | TW -> TW -> TW |
| M8.67 K=3000 | B3 | 0.03 | 0.748 | 0.717 | 0.740 [0.714, 0.764] | 0.740 | 0.011 | EA -> EA -> EA |
| M8.67 K=3000 | B3 | 0.062 | 0.547 | 0.507 | 0.533 [0.505, 0.561] | 0.533 | 0.024 | EA -> EA -> EA |
| M8.67 K=3000 | B1 pt 2 | 0.03 | 0.479 | 0.398 | 0.458 [0.430, 0.487] | 0.458 | 0.043 | TW -> TW -> TW |
| M8.67 K=3000 | B1 pt 2 | 0.062 | 0.192 | 0.146 | 0.175 [0.154, 0.198] | 0.176 | 0.087 | TW -> TW -> TW |
| M8.67 K=all | B3 | 0.03 | 0.764 | 0.723 | 0.755 [0.730, 0.778] | 0.755 | 0.012 | EA -> EA -> EA |
| M8.67 K=all | B3 | 0.062 | 0.573 | 0.514 | 0.557 [0.529, 0.585] | 0.557 | 0.026 | EA -> EA -> EA |
| M8.67 K=all | B1 pt 2 | 0.03 | 0.502 | 0.394 | 0.477 [0.449, 0.506] | 0.477 | 0.050 | TW -> TW -> TW |
| M8.67 K=all | B1 pt 2 | 0.062 | 0.198 | 0.142 | 0.175 [0.154, 0.198] | 0.176 | 0.114 | TW -> TW -> TW |
| M8.69* K=3000 m=1 | B3 | 0.03 | 0.748 | 0.717 | 0.740 [0.714, 0.764] | 0.740 | 0.011 | EA -> EA -> EA |
| M8.69* K=3000 m=1 | B3 | 0.062 | 0.547 | 0.508 | 0.534 [0.506, 0.562] | 0.534 | 0.024 | EA -> EA -> EA |
| M8.69* K=3000 m=1 | B1 pt 2 | 0.03 | 0.489 | 0.405 | 0.468 [0.439, 0.496] | 0.468 | 0.044 | TW -> TW -> TW |
| M8.69* K=3000 m=1 | B1 pt 2 | 0.062 | 0.201 | 0.152 | 0.182 [0.161, 0.204] | 0.182 | 0.095 | TW -> TW -> TW |
| M8.69* K=3000 m=3 | B3 | 0.03 | 0.750 | 0.712 | 0.738 [0.713, 0.762] | 0.738 | 0.016 | EA -> EA -> EA |
| M8.69* K=3000 m=3 | B3 | 0.062 | 0.550 | 0.502 | 0.533 [0.505, 0.561] | 0.533 | 0.030 | EA -> EA -> EA |
| M8.69* K=3000 m=3 | B1 pt 2 | 0.03 | 0.487 | 0.399 | 0.465 [0.437, 0.493] | 0.465 | 0.046 | TW -> TW -> TW |
| M8.69* K=3000 m=3 | B1 pt 2 | 0.062 | 0.198 | 0.146 | 0.177 [0.157, 0.200] | 0.178 | 0.105 | TW -> TW -> TW |
| M8.69* K=3000 m=10 | B3 | 0.03 | 0.748 | 0.708 | 0.734 [0.709, 0.758] | 0.734 | 0.018 | EA -> EA -> EA |
| M8.69* K=3000 m=10 | B3 | 0.062 | 0.547 | 0.496 | 0.527 [0.499, 0.556] | 0.527 | 0.035 | TW -> EA -> EA |
| M8.69* K=3000 m=10 | B1 pt 2 | 0.03 | 0.476 | 0.388 | 0.453 [0.425, 0.482] | 0.453 | 0.047 | TW -> TW -> TW |
| M8.69* K=3000 m=10 | B1 pt 2 | 0.062 | 0.185 | 0.134 | 0.163 [0.143, 0.184] | 0.163 | 0.122 | TW -> TW -> TW |
| M8.69* K=all m=1 | B3 | 0.03 | 0.762 | 0.720 | 0.752 [0.727, 0.776] | 0.752 | 0.012 | EA -> EA -> EA |
| M8.69* K=all m=1 | B3 | 0.062 | 0.570 | 0.512 | 0.555 [0.527, 0.583] | 0.555 | 0.026 | EA -> EA -> EA |
| M8.69* K=all m=1 | B1 pt 2 | 0.03 | 0.502 | 0.393 | 0.477 [0.449, 0.505] | 0.477 | 0.050 | TW -> TW -> TW |
| M8.69* K=all m=1 | B1 pt 2 | 0.062 | 0.196 | 0.142 | 0.173 [0.153, 0.196] | 0.174 | 0.115 | TW -> TW -> TW |
| M8.69* K=all m=3 | B3 | 0.03 | 0.771 | 0.717 | 0.757 [0.733, 0.781] | 0.757 | 0.017 | EA -> EA -> EA |
| M8.69* K=all m=3 | B3 | 0.062 | 0.588 | 0.512 | 0.569 [0.541, 0.597] | 0.569 | 0.033 | EA -> EA -> EA |
| M8.69* K=all m=3 | B1 pt 2 | 0.03 | 0.507 | 0.383 | 0.478 [0.450, 0.507] | 0.478 | 0.058 | TW -> TW -> TW |
| M8.69* K=all m=3 | B1 pt 2 | 0.062 | 0.194 | 0.129 | 0.165 [0.145, 0.187] | 0.166 | 0.150 | TW -> TW -> TW |
| M8.69* K=all m=10 | B3 | 0.03 | 0.769 | 0.713 | 0.754 [0.729, 0.778] | 0.754 | 0.019 | EA -> EA -> EA |
| M8.69* K=all m=10 | B3 | 0.062 | 0.594 | 0.503 | 0.568 [0.540, 0.596] | 0.568 | 0.043 | EA -> EA -> EA |
| M8.69* K=all m=10 | B1 pt 2 | 0.03 | 0.492 | 0.359 | 0.462 [0.434, 0.490] | 0.462 | 0.061 | TW -> TW -> TW |
| M8.69* K=all m=10 | B1 pt 2 | 0.062 | 0.182 | 0.116 | 0.154 [0.135, 0.176] | 0.155 | 0.151 | TW -> TW -> TW |
| M8.73* K=3000 | B3 | 0.03 | 0.834 | 0.778 | 0.817 [0.794, 0.838] | 0.817 | 0.021 | EA -> **closed** -> **closed** |
| M8.73* K=3000 | B3 | 0.062 | 0.647 | 0.578 | 0.623 [0.595, 0.649] | 0.623 | 0.037 | EA -> EA -> EA |
| M8.73* K=3000 | B1 pt 2 | 0.03 | 0.472 | 0.381 | 0.452 [0.424, 0.480] | 0.452 | 0.044 | TW -> TW -> TW |
| M8.73* K=3000 | B1 pt 2 | 0.062 | 0.176 | 0.123 | 0.160 [0.140, 0.182] | 0.161 | 0.090 | TW -> TW -> TW |
| M8.73* K=all | B3 | 0.03 | 0.853 | 0.780 | 0.834 [0.812, 0.854] | 0.834 | 0.021 | EA -> **closed** -> **closed** |
| M8.73* K=all | B3 | 0.062 | 0.680 | 0.578 | 0.650 [0.623, 0.676] | 0.650 | 0.044 | EA -> EA -> EA |
| M8.73* K=all | B1 pt 2 | 0.03 | 0.497 | 0.372 | 0.470 [0.442, 0.498] | 0.470 | 0.055 | TW -> TW -> TW |
| M8.73* K=all | B1 pt 2 | 0.062 | 0.190 | 0.121 | 0.166 [0.146, 0.188] | 0.167 | 0.127 | TW -> TW -> TW |

EA = evidence against, TW = too weak to decide. Slip-0 cells: flag and every claim route 0.998 [0.993, 0.999] for B3 and 0.999 [0.995, 1.000] for B1 part 2, closed in every configuration (omitted above).

For reference, M8.69's own "refit" A2 (never adopted) gave B3 0.497 to 0.513 and B1 part 2 0.115 to 0.152 at Beale's rate, within 0.002 of the frozen A2 and below the check in every configuration.

## Bands (row = pipeline configuration x cipher, lowest cell over the three slip rates, point estimate)

| Row | Frozen A2 | Check | Either | Moves? |
|---|---|---|---|---|
| M8.57 K=300, B3 | too weak | too weak | too weak | no (0.487 -> 0.498) |
| M8.57 K=300, B1 part 2 | too weak | too weak | too weak | no |
| M8.67 K=3000, B3 | evidence against | evidence against | evidence against | no |
| M8.67 K=3000, B1 part 2 | too weak | too weak | too weak | no |
| M8.67 K=all, B3 | evidence against | evidence against | evidence against | no |
| M8.67 K=all, B1 part 2 | too weak | too weak | too weak | no |
| M8.67 K=1000 (descriptive), B3 | too weak | evidence against | evidence against | **yes** |
| M8.69* K=3000 m=10, B3 | too weak | evidence against | evidence against | **yes** |
| M8.69* other five configurations, B3 | evidence against | evidence against | evidence against | no |
| M8.69* every configuration, B1 part 2 | too weak | too weak | too weak | no |
| M8.73* K=3000 and K=all, B3 | evidence against | evidence against | evidence against | no (the slip-0.03 cell moves to closed) |
| M8.73* K=3000 and K=all, B1 part 2 | too weak | too weak | too weak | no |

Per cipher across the pipelines that had a real pass: **B3 evidence against** (M8.67, K = 3,000 and K = all; unchanged), **B1 part 2 too weak to decide** (unchanged). The coordinator rebands.

## Deviations

- The pre-registration commit (30b9242) carries the brief's "Claude Sonnet 5.5" trailer. Later commits name Claude Opus 5.5, the model that ran this workstream, as M8.75 did.
- The pre-registration called the sensitivity column "either, check on the refined route only". It is `either_refonly` in the JSON. No other change.
- M8.57's slip-0 cells are 0.998 (B3) and 0.999 (B1 part 2). M8.57's report rounds these to 1.00. The stored counts are the same.

## Not covered

- **No new null.** The check's pass mark (3.0) was set on M8.74's shuffled-key null, on the stream carrying M8.74's statistic, where its false pass rate equals the frozen A2's (0 and 1 of 9,038). It was not measured on the documents these pipelines would flag. These pipelines' A1 thresholds are unchanged.
- **M8.69 and M8.73 had no real pass** (their gates were not met), so their bands describe power only, not a closure. With the check, M8.73's B3 claim at Beale's rate is 0.650 at K = all, so its frozen gate of 0.60 would now be met. This re-banding does not run that real pass. Running it would be a new workstream with its own pre-registration.
- The check is credited only on the encoder's stream, and a flag only within +-12 of the true start, as in every pipeline. The same coverage limits as M8.57 apply: English documents of Evans, ECCO, DocSouth and Wright; word-count keys only; no other-Latin documents, other editions or OCR drift between copies.
- No real candidate was rescored. The real passes of M8.57 and M8.67 flagged nothing, so A1 already fails for every real document.

## What would change the verdict

- **Flag power, not A2, is now the limit** for these pipelines. The check's miss rate among flagged plants is 0.5% to 4% for B3 and 3% to 15% for B1 part 2. A pipeline can move to "closed" only if it flags more slipped keys, as M8.74's lattice scan does (B3 0.86 flag, 0.815 claim with the check).
- **M8.73 with the check meets its own frozen gate** (0.650 > 0.60 for B3 at Beale's rate, K = all). Its real pass, run under a new pre-registration, would add an "evidence against" null over every stream. It would not close B3, because the lowest cell is 0.650.
- **B1 part 2** stays too weak in every pipeline, because flag power at Beale's rate is at most 0.20.
