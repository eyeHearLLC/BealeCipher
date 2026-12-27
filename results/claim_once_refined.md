Status: done (2026-12-07). The 0.93 (B3) and 0.82 (B1 part 2) behind the closures of H018, H019 and H089 were regenerated at their stored seed and reproduced exactly (840 trials, 0 differences from the stored calibration or from M8.50's trials); A2 was then run on every flagged key. The analysis plan was frozen at 2026-12-07T10:41:30 (commit `61c4e9e`), before any number below was computed. No real cipher was scored.

# Claim version of "power once refined": B3 and B1-part-2-shaped planted keys at the Declaration's slip rate (M8.54, H272)

## Where we landed

**The flag rates are as cited, and the claim rates are not.** At the Declaration's slip rate (0.062), planted B3-length keys are flagged once refined 56/60 = 0.93 of the time and claimed (flagged and passing A2) 34/60 = 0.57 (Wilson 0.44-0.68); B1-part-2-length keys are flagged 49/60 = 0.82 and claimed 12/60 = 0.20 (Wilson 0.12-0.32). A2 misses 22 of 56 flagged B3 keys (0.39) and 37 of 49 flagged B1-part-2 keys (0.76). By the C table the B3 rows would carry **evidence against** (point estimate 0.57; the upper Wilson bound 0.68 stays below 0.80) and the B1-part-2 rows **too weak to decide** (upper bound 0.32, below 0.50). The closed band rests on the flag rate only.

Where the claims are lost: a claim needs the flag and an A2 fit that finds the start again from half of the numbers. None of the flagged keys whose true start is outside the book's top 3 raw starts passes A2 (B3 0 of 14; B1 part 2 0 of 25), and these are 14 of 56 flagged B3 keys and 25 of 49 flagged B1-part-2 keys. Among flagged keys that are in their book's top 3, A2 passes 34 of 42 (B3) and 12 of 24 (B1 part 2) (post hoc split, not pre-registered; it matches M8.50's top-3 figures). The 0.93 and 0.82 are refinements started at the true start, which the closure rows' own scans did (every start of 3 numberings), so for H018 and H019 the true-start flag is the relevant one (H089 refined only the top 20 starts of each test, so its flag power is no higher than this); the loss comes from A2, which fits its own start on half of the numbers and has to find it within the half's top 3.

## Reproduction (before any claim number was used)

- Regenerated `cal_synth`'s loop at seed 2026 (140 hosts, 60 trials per case, 7 cases, 2 targets): all six stored aggregates of all 14 cases match to 1e-9. The stored values behind the citations: `power_refined_at_true_start_K300` 0.9333 (B3) and 0.8167 (B1 part 2) at rate 0.062.
- Against M8.50's stored trials (`data/derived/power_to_claim/synth_trials.jsonl`, read only): 840 trials compared, 0 differences in z0, rank or gain; 509 A2 values that both runs computed (same seeds), 0 differences.

## Per-row table

Rows of the ledger. Flag rate, claim rate and A2 miss rate with 95% Wilson intervals, 60 planted keys per row and target at slip rate 0.062 (the Declaration's). The band is the C table applied to the point estimate of the claim rate.

| Row | Target | Gain threshold | Flag | Claim | A2 miss (of flagged) | Band by flag | Band by claim |
|---|---|---|---|---|---|---|---|
| H018 (primary: K = 300 threshold, the cited 0.93) | B3 | 2.503 | 0.93 (0.84-0.97) | **0.57 (0.44-0.68)** | 22/56 = 0.39 (0.28-0.52) | closed | **evidence against** |
| H019 (primary: K = 300 threshold, the cited 0.82) | B1_part2 | 2.223 | 0.82 (0.70-0.89) | **0.20 (0.12-0.32)** | 37/49 = 0.76 (0.62-0.85) | closed | **too weak to decide** |
| H018 (row's own threshold) | B3 | 2.81 | 0.93 (0.84-0.97) | **0.57 (0.44-0.68)** | 22/56 = 0.39 (0.28-0.52) | closed | **evidence against** |
| H019 (row's own threshold) | B1_part2 | 2.19 | 0.82 (0.70-0.89) | **0.20 (0.12-0.32)** | 37/49 = 0.76 (0.62-0.85) | closed | **too weak to decide** |
| H089 (row's own threshold) | B3 | 2.65 | 0.93 (0.84-0.97) | **0.57 (0.44-0.68)** | 22/56 = 0.39 (0.28-0.52) | closed | **evidence against** |
| H089 (row's own threshold) | B1_part2 | 2.65 | 0.82 (0.70-0.89) | **0.20 (0.12-0.32)** | 37/49 = 0.76 (0.62-0.85) | closed | **too weak to decide** |

The row thresholds (B3 2.81 and 2.65, B1 part 2 2.19 and 2.65) change no key's flag in these 60 trials, so every threshold gives the same numbers. H089 covers B3, B1 part 2 and B1; whole B1 is not covered here, so H089's B1 part is not measured.

## Band per row

| Row | Band the row would carry (C table, point estimate of the claim rate) | Lower Wilson bound's band | Could it be closed within its interval? |
|---|---|---|---|
| H018 (B3) | **evidence against** | too weak to decide | no (upper bound 0.68 < 0.80) |
| H019 (B1 part 2) | **too weak to decide** | too weak to decide | no (upper bound 0.32 < 0.80) |
| H089, B3 part | **evidence against** | too weak to decide | no (upper bound 0.68 < 0.80) |
| H089, B1-part-2 part | **too weak to decide** | too weak to decide | no (upper bound 0.32 < 0.80) |

The coordinator rebands; this table only states what the measurement supports. The same cell at the K = 300 threshold gives the same bands.

## A2 by route (primary cells)

| Target | Scan-flagged (z >= 7) | Scan-flagged passing A2 | Refinement-only flagged | Refinement-only passing A2 | Flagged, true start outside book's top 3 | of which claimed |
|---|---|---|---|---|---|---|
| B3 | 22 | 22/22 = 1.00 (0.85-1.00) | 34 | 12/34 = 0.35 (0.21-0.52) | 14 | 0 |
| B1_part2 | 7 | 7/7 = 1.00 (0.65-1.00) | 42 | 5/42 = 0.12 (0.05-0.25) | 25 | 0 |

The keys the sliding scan flags (z >= 7.0) all pass A2 (22/22, 7/7); everything that is lost is a refinement-only flag. The decode tag (index of coincidence <= 0.12) removes no claimed key.

## All slip rates (secondary, descriptive; K = 300 thresholds)

**B3**

| Slip rate | Flag | Claim | A2 miss | Band by claim |
|---|---|---|---|---|
| 0.000 | 1.00 (0.94-1.00) | 1.00 (0.94-1.00) | 0/60 = 0.00 (0.00-0.06) | closed |
| 0.030 | 0.98 (0.91-1.00) | 0.75 (0.63-0.84) | 14/59 = 0.24 (0.15-0.36) | evidence against |
| 0.062 | 0.93 (0.84-0.97) | 0.57 (0.44-0.68) | 22/56 = 0.39 (0.28-0.52) | evidence against |
| 0.090 | 0.97 (0.89-0.99) | 0.43 (0.32-0.56) | 32/58 = 0.55 (0.42-0.67) | too weak to decide |
| 0.120 | 0.92 (0.82-0.96) | 0.33 (0.23-0.46) | 35/55 = 0.64 (0.50-0.75) | too weak to decide |
| 0.180 | 0.85 (0.74-0.92) | 0.13 (0.07-0.24) | 43/51 = 0.84 (0.72-0.92) | too weak to decide |
| 0.062_hyphen_mismatch | 0.92 (0.82-0.96) | 0.47 (0.35-0.59) | 27/55 = 0.49 (0.36-0.62) | too weak to decide |

**B1_part2**

| Slip rate | Flag | Claim | A2 miss | Band by claim |
|---|---|---|---|---|
| 0.000 | 1.00 (0.94-1.00) | 1.00 (0.94-1.00) | 0/60 = 0.00 (0.00-0.06) | closed |
| 0.030 | 0.97 (0.89-0.99) | 0.42 (0.30-0.54) | 33/58 = 0.57 (0.44-0.69) | too weak to decide |
| 0.062 | 0.82 (0.70-0.89) | 0.20 (0.12-0.32) | 37/49 = 0.76 (0.62-0.85) | too weak to decide |
| 0.090 | 0.62 (0.49-0.73) | 0.07 (0.03-0.16) | 33/37 = 0.89 (0.75-0.96) | too weak to decide |
| 0.120 | 0.55 (0.42-0.67) | 0.05 (0.02-0.14) | 30/33 = 0.91 (0.76-0.97) | too weak to decide |
| 0.180 | 0.28 (0.19-0.41) | 0.00 (0.00-0.06) | 17/17 = 1.00 (0.82-1.00) | too weak to decide |
| 0.062_hyphen_mismatch | 0.57 (0.44-0.68) | 0.10 (0.05-0.20) | 28/34 = 0.82 (0.66-0.92) | too weak to decide |

A2 is material here by the pre-registered rule (point estimate >= 0.10 or upper bound >= 0.25) in every cell with slips: it costs nothing only for a clean key.

## Deviations

- None from the frozen plan. The module was committed with the freeze; no code or setting was changed between the freeze and the run.
- The split of flagged keys by whether the true start is in the book's top 3 raw starts, and the claim rate within the top 3, are descriptive additions to the pre-registered statistics (the outside-top-3 counts were pre-registered, the in-top-3 complement was computed afterward).
- The row thresholds of H018, H019 and H089 were taken from the ledger as written (2.81, 2.19, 2.65); H019's 2.19 is below the calibration's K = 300 value 2.223, and no trial falls between them.

## What would change the verdict

- **A2 on a better-informed half fit.** A2 fits the start on half of the numbers with the book's top 3 starts; a key whose true start is not among them there fails by construction. A claim rule that fits the start with the full refinement over a wider window would be a different test and would need its own null; it cannot be applied after seeing this result. Under A2 as frozen in `results/acceptance_rule.md`, no key with its true start outside its book's top 3 was ever claimed (0/14 and 0/25).
- **More trials.** Each cell has 60 keys. The B3 claim rate 0.57 has a Wilson interval of 0.44-0.68, so a closed band (0.80) is outside it; the B1-part-2 interval 0.12-0.32 is far from 0.50. A larger run at fresh seeds would tighten the intervals but is not expected to move either row across a band edge.
- **The slip rate.** The 0.062 rate is the Declaration's; the closure is about a hand-numbered Declaration that slipped in places other than Beale's. At a rate of 0.03 the B3 claim rate is 0.75 (evidence against) and the B1-part-2 rate 0.42, so no tested rate above 0 gives a closed band; only a clean key (rate 0, claim 1.00) does.
- **The two closures' own searches** (H018, H019, H089) measured no key; this report changes only what their stated power supports.

## Pre-registration (frozen before any number of this report was computed)

The frozen copy is `data/derived/claim_once_refined/frozen.json`, committed with `git add -f` as `M8.54: analysis plan and thresholds frozen before the computation`. Nothing below is chosen after a result of this workstream is seen. No real cipher is scored: B3 (618 numbers, maximum 975) and B1 part 2 (`B1[206:]`, 314 numbers, maximum 2906) enter only as number distributions that weight synthetic ciphers, as in `drift_refine.cal_synth`.

**Where the 0.93 and 0.82 come from.** `results/drift_refine.md` ("Power against slip rate", rows "0.062 (Declaration)") and the stored calibration `results/drift_refine_calibration.json` (`synthetic.by_target.<target>.rates."0.062".power_refined_at_true_start_K300` = 0.9333 for B3 and 0.8167 for B1 part 2, 60 trials each). In `beale/drift_refine.py`, `cal_synth(seed=2026, n_trials=60, n_hf=60)`: a random host (a corpus text of 20,000 words or more, or a Hugging Face book) and a random plaintext span from another book; Beale-style slips at 0.062 per 10-word interval (type mix +1 60%, -1 20%, +10 15%, -10 5%); numbers follow the target's own number distribution; the candidate is the best raw start within +-12 words of the true start, and the refinement (`refine_batch`, penalty 30) is started there. The key counts as found when `z0 >= 7.0` (scan hit) or `gain >= thresholds_used.K300_a0.01` (B3 2.503, B1 part 2 2.223). There is no rank condition. The stored file holds aggregates only, so the trials are regenerated.

**Cells.** Per target, the 7 slip cases of the calibration (rate 0, 0.03, 0.062, 0.09, 0.12, 0.18, and 0.062 with a hyphen mismatch), 60 trials each, one scanned stream. The primary cells are the two behind the closures: B3 and B1 part 2 at 0.062. The other 12 cases are secondary and descriptive.

**Procedure.** (1) Run `cal_synth`'s loop line for line at seed 2026 (same generator, same order of draws: B3 cases first, then B1 part 2), keeping the cipher numbers. (2) Reproduction check, before any claim number is used: the regenerated `power_refined_at_true_start_K300`, `power_scan_alone`, `gain_median`, `z_raw_median`, `cand_is_true_start` and `true_start_in_own_book_top3` of every case are compared with the stored calibration (floats to 1e-9), and every trial's z0, rank and gain with the stored M8.50 trial rows in `data/derived/power_to_claim/synth_trials.jsonl` (read only). If any differ, the report says exactly which and stops at what is reproduced. (3) A2 is run on every trial that is flagged under any rule below: the scan-route A2 (`beale.scan_triage.a2`, via `m850_power_to_claim._a2_scan`) on every trial with `z0 >= 7.0`, and the refinement-route A2 (`beale.blind_challenge.a2_refined`, via `m850_power_to_claim._a2_refined`) on every trial whose gain reaches the lowest threshold of the rules below (B3 2.503; B1 part 2 2.19). A2's shuffle generators are seeded as in M8.50 (`[2026, target index, trial, round(1000 x rate), hyphen mismatch, route]`), so the trials that M8.50 also ran must give identical A2 values; this is checked and any difference is reported. A2 itself: fix start and slip profile on one half of the numbers (first n//2, the rest), decode the other half, quadgram z >= 3.0 against 400 shuffles, both directions; the A2 functions are not edited and A2 does not use the flagged start.

**Statistics (per cell).**
- **Flag:** `z0 >= 7.0`, or `gain >= T` at the candidate start (no rank condition), for the threshold T of the rule. **Primary rule:** T = the stored K = 300 threshold (the quantity behind 0.93 and 0.82). **Row rules:** T as cited by each closed row: H018 B3 2.81; H019 B1 part 2 2.19; H089 2.65 for B3 and for B1 part 2 (whole B1 is not covered).
- **Claim:** flagged and at least one flagged route passes A2 (scan flag with the scan A2, refinement flag with the refinement A2; either route suffices, the rule of `cell_outcome` in M8.50). **Claim with tag** (secondary): claimed and the same route's decode has index of coincidence <= 0.12 (A4's decode tag).
- **A2 miss rate:** (flagged - claimed) / flagged. Also reported by route: scan-flagged trials, and refinement-only trials (gain flag, `z0 < 7.0`), with their A2 pass counts; and how many flagged trials have the true start outside the book's top 3 raw starts (the part M8.50's top-3 rule did not cover).
- **Intervals:** 95% Wilson score interval (z = 1.959964, no continuity correction) on trials for flag and claim rate; on flagged trials for the A2 miss rate. No bootstrap (the trials are independent).

**Band rule.** `results/acceptance_rule.md` C applied to the point estimate of the claim rate: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide. The band is stated for the primary rule and for each row's own threshold; where they differ, both are shown. A row is listed as "could move" when the flag's band equals the claim's band but the lower Wilson bound of the claim rate falls below the band's lower edge. The report states the band each row would carry; the coordinator rebands.

**What counts as material.** An A2 miss rate on flagged true keys is material when its point estimate is >= 0.10 or its upper Wilson bound is >= 0.25 (M8.50's rule).

**Budget.** One process, `NUMBA_NUM_THREADS=2`, no network, no download. M8.50's synthetic arm took 162 s for the same trials; if this run needs more than 2 hours the report is stored-data-only. If the original keys or seeds cannot be regenerated, the report says what is missing and stops.

## Files

- Code: `beale/m854_claim_once_refined.py` (`freeze`, `run`, `report`, `md`). Imports `beale/m850_power_to_claim.py` (A2 wrappers, Wilson, tag), `beale/drift_refine.py`, `beale/scan_triage.py`, `beale/blind_challenge.py`; none edited.
- Data: `data/derived/claim_once_refined/` (`frozen.json`, `trials.jsonl` with every regenerated trial and its A2 values, `run.log`). `results/claim_once_refined.json` holds every table.
- Reproduce (one process, about 3 minutes): `NUMBA_NUM_THREADS=2 .venv/bin/python beale/m854_claim_once_refined.py run`, then `report`, `md`.
- Compute used: 166 s, one process.
