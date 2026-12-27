Status: done (2026-12-06). Re-band at family-wise alpha = 0.01 of H152 to H165 (other languages), H032 to H051 (number rules), H134 and H121. Numbers: `results/reband_alpha01.json`. Code: `beale/m851_reband.py`. Plan frozen at 19:01 EST, commit `e8d3565`, before any reported number was computed. The ledger is for the coordinator to reband; nothing here edits it.

Regenerated 2026-12-10 (double check). The H121 and H134 control cells were rerun at the registered seeds on current inputs: the complete M3 reference table for B3 (80,006 simulations on the corrected numbering; the run of 2026-12-06 read a table built by eight of its nine workers, 71,118 simulations, on the numbering as it stood before 2026-12-05), from which both cells draw their scanning-encoder parameters. With that earlier table rebuilt in scratch, every first-run record checked (60 of 300 for H121, 20 of 200 for H134) reproduces exactly. First-run values: H121 77/100 and 81/100 (period), 62/100 and 71/100 (columnar), weakest cell 0.62 (Wilson 0.52 to 0.71, supported), false positives 3/100; H134 87/120 (0.725) and 89/120 (0.742) at p < 0.01 (Wilson lower bounds 0.64 and 0.66), 110/120 (0.917) at p < 0.05, false positives 2/80 and 3/80 at p < 0.01. No band changes: both rows stay evidence against. H121's weakest cell is now 59/100, and its Wilson lower bound (0.49) falls just under the 0.50 cutoff, so that band rests on the point estimate. The other-language block reran identical, and so did all 111 cell files of the 37 number rules.

# Re-band at alpha = 0.01 (M8.51, ledger H269)

## Where we landed

- **The four other-language rows named in the brief lose "closed".** H152 (English joint), H159 (Dutch, B3), H161 (French joint) and H164 (Italian joint) fall from 0.80 to 0.85 to 0.57 to 0.65 at alpha = 0.01: **evidence against**. The audit's figures reproduce. The four closed rows the brief did not list keep "closed" by point estimate only: H156 (German, B3) 0.88, H160 (Spanish joint) 0.90, H162 (German joint) 0.95, H165 (Dutch joint) 0.90. None has a Wilson interval that clears 0.80 (lower bounds 0.64 to 0.70). Under a Bonferroni correction over the six languages only H162 stays closed.
- **H134 (cycles and isomorphs) loses "closed".** Regenerated with 120 ciphers and 400 null samples: 82/120 (0.68) and 81/120 (0.68) at p < 0.01, Wilson lower bounds 0.60 and 0.59. At p < 0.05 the same ciphers give 0.87, in line with the 40-cipher cell of `results/cycles_isomorphs.md` (0.80 and 0.85). Band at alpha = 0.01: **evidence against**.
- **H121 (transposition) stays "evidence against".** The weakest registered cell is 59/100 (0.59, Wilson 0.49 to 0.68); the four cells run 0.59 to 0.80. The band is that of the point estimate; the interval's lower bound is just under the 0.50 cutoff.
- **The "closed" number rules hold by point estimate in every cell where the data speak, with caveats.** All 11 closed rows (H032 to H051) stay closed against the 200-shuffle thresholds (T99 3.96, 4.48, 3.94 for B3, B1, B1 part 2). But 37 of 50 rules were rerun, not all; 13 were not (list below), and where 20 controls were used a rate of 18/20 or 16/20 has a Wilson lower bound under 0.80. "Supported" closed bands (lower bound at or above 0.80) exist only for cells with 20/20. Rows whose cells include rules not rerun rest on 10 controls and are never supported.
- **No real cipher reaches alpha = 0.01 under any rule.** The smallest corrected p among the real cells is 0.015 (B1 part 2, n mod 20). The report's "floor of 0.04" is the arithmetic of 24 shuffles (1/25), not a property of the test: with 200 shuffles the floor is 0.005, and four real cells fall below 0.04, none to 0.01.

## Question

Methods-audit item 3. The bands in these rows were measured at an error level of 0.05, on 10 to 40 controls. Acceptance rule section C asks for family-wise alpha = 0.01. Do the "closed" bands survive that level, with a Wilson 95% interval on every control rate?

## Design

For each row: recompute the null threshold at alpha = 0.01 for that row's family size, recompute the control rate against it with a Wilson 95% interval, assign the band of table C. Bands are those of the point estimate; a band is "supported" when the Wilson lower bound is at or above the band's lower cutoff (0.80 for closed). A ledger row takes the band of its lowest-rate cell.

**Stored data and what each file holds** (the brief asked for this first).

| Row group | Files read | Holds | Enough for alpha = 0.01? |
|---|---|---|---|
| H152 to H165 | `results/other_languages.json`, `homophonic.<lang>.<target>` | 20 genuine simulations (score, one shuffled score each), 20 shuffled scores of the real cipher, the real score | Yes, as a parametric threshold and an empirical count of 20. The module reproduces the stored `power_at_5pct` and `power_at_5pct_empirical` for all 13 cells (check passed). 20 shuffles cannot give an empirical alpha = 0.01 threshold (smallest p 1/21); the Gaussian null the original used can. |
| H032 to H051 | `results/number_maps.json`; `data/derived/number_maps/<rule>__<cipher>.json` (200 files) | Per cell: real score, 24 shuffled scores, 10 controls each with score and 2 shuffled scores | No. 24 shuffles give a smallest corrected p of 0.04. Rerun needed. |
| H134 | `results/cycles_isomorphs.json`, `data/derived/cycles_isomorphs/isomorphs_power.json` | Rates at 0.05 (0.80 and 0.85 for the cell) from 40 ciphers, 100 null samples; per-cipher p-values not kept | No. Missing: the 40 per-cipher family-wise p-values. Cell regenerated. |
| H121 | `results/transposition_test.json` | Rates at 0.05, mean max z, 25 simulations per cell; stored null maxima and q99 for the real ciphers | Real-cipher side yes (stored q99). Control side no. Missing: per-simulation p-values. Cell regenerated. |

**Other languages.** Family size 1 per row (each names one language): z(0.01) = 2.3263. Sensitivity: Bonferroni over the six languages, z = 2.9352. The band is that of the parametric power as the original defined it. Intervals: Wilson on the count of the 20 simulations whose lift passes the threshold (model-free; conservative, since a one-shuffle lift is noisier than the 20-shuffle test), and a 5,000-draw bootstrap on the parametric power.

**Number rules.** Family: 50 rules per cipher; the family null is each shuffle's maximum over rules of its leave-one-out z. B3, B1 and B1 part 2 (`B1[206:]`); B2, the negative control, was not rerun. 200 shuffles per rule and cipher (the first 24 are the stored ones, reused: same permutations and solver seeds; recomputing stored shuffles 0 and 23 for nine cells matched to 1e-9) and 20 controls per cell (10 stored, 10 new). One process, `NUMBA_NUM_THREADS=2`, budget 6,600 s, rules in ascending cost order. **T99_full** (primary): the smallest t with (1 + count of the 200 maxima at or above t)/201 + R x (1 - Phi(t)) <= 0.01, with R the rules not rerun (Gaussian union bound). **T99_quantile**: the 0.99 quantile of the 200 maxima over the rerun rules.

**H134.** 120 ciphers of the cell `scan_B3fit/names_full` (verbose name list, B3-fitted scanning encoder), 400 null samples each, nulls `shuffle` and `recency_local50`, statistic `lr_pfw` (Westfall-Young over kappa, so the family is already corrected), rejection at p < 0.01. False-positive check: 80 ciphers of `scan_B3fit/iid_letters`.

**H121.** 100 ciphers per kind (none, period, columnar) of case A (drift-encoded with an M3 G_scan posterior draw, numbers then transposed), nulls shuffle, block, stepwalk, families all_R and acf, 120 calibration and 600 null sequences per cipher; found = corrected p < 0.01 and the family maximum at the true period or route.

## Pre-registration (written 2026-12-06, 19:01 EST; committed as `e8d3565` at 19:01:49)

The full plan is in `data/derived/reband_alpha01/frozen.json` (tracked with `git add -f`). In summary: alpha 0.01; Wilson 95%; bands by table C on the point estimate; row = weakest cell; the other-language, number-rule, H134 and H121 designs, sizes, seeds, thresholds (T99_full primary) and the compute budget as in Design above. Before the freeze: one solve per number-rule cell was timed (to set order and budget), one H134 cipher and one H121 cipher were run once to time them, and the stored files were opened to learn their structure. No number from those runs is reported.

## Result: every row

Old band is the ledger's. New band is the band of the point estimate at alpha = 0.01. Rate is k of n controls (number rules, H134, H121) or the parametric power with the empirical k of 20 beside it (other languages). Interval is Wilson 95% on that k of n. "Supp." = the interval's lower bound clears the band's cutoff.

### Other languages (from the stored simulations; the four named in the brief are marked *)

| Row | What | Old band (power at 0.05) | New band at 0.01 | Parametric power (bootstrap 95%) | Empirical k/20, Wilson | Supp. | Bonferroni-6 band |
|---|---|---|---|---|---|---|---|
| H152 * | English, B1 part 2 + B3 | closed (0.82) | **evidence against** | 0.586 (0.36 to 0.90) | 10/20, 0.30 to 0.70 | no | too weak |
| H154 | Spanish, B3 | evidence against (0.56) | too weak to decide | 0.302 (0.15 to 0.64) | 7/20, 0.18 to 0.57 | yes | too weak |
| H155 | French, B3 | evidence against (0.76) | evidence against | 0.506 (0.28 to 0.84) | 11/20, 0.34 to 0.74 | no | too weak |
| H156 | German, B3 | closed (0.97) | closed (point) | 0.878 (0.72 to 0.99) | 17/20, 0.64 to 0.95 | no | evidence against |
| H157 | Latin, B3 | too weak (0.40) | too weak | 0.175 (0.08 to 0.46) | 5/20, 0.11 to 0.47 | yes | too weak |
| H158 | Italian, B3 | evidence against (0.56) | too weak to decide | 0.301 (0.16 to 0.66) | 4/20, 0.08 to 0.42 | yes | too weak |
| H159 * | Dutch, B3 | closed (0.81) | **evidence against** | 0.581 (0.31 to 0.91) | 13/20, 0.43 to 0.82 | no | too weak |
| H160 | Spanish, joint | closed (0.97) | closed (point) | 0.905 (0.72 to 0.98) | 18/20, 0.70 to 0.97 | no | evidence against |
| H161 * | French, joint | closed (0.80) | **evidence against** | 0.568 (0.38 to 0.88) | 11/20, 0.34 to 0.74 | no | too weak |
| H162 | German, joint | closed (0.99) | closed (point) | 0.949 (0.79 to 1.00) | 17/20, 0.64 to 0.95 | no | closed |
| H163 | Latin, joint | evidence against (0.64) | too weak to decide | 0.375 (0.22 to 0.68) | 10/20, 0.30 to 0.70 | no | too weak |
| H164 * | Italian, joint | closed (0.85) | **evidence against** | 0.647 (0.38 to 0.96) | 13/20, 0.43 to 0.82 | no | too weak |
| H165 | Dutch, joint | closed (0.97) | closed (point) | 0.900 (0.66 to 1.00) | 17/20, 0.64 to 0.95 | no | evidence against |

The real ciphers are unchanged by the threshold: none of the stored real z values reaches 2.33. H166 (B1 part 2 alone, "no power") was not affected. The empirical count is conservative; where the two rates fall on opposite sides of a cutoff (H152 at exactly 10/20, H155) the band is on the edge.

### Number rules (200 shuffles, 20 controls where rerun)

Weakest cell of each row, against T99_full. "Rerun" counts cells whose rule was rerun (the others use the stored 10 controls).

| Row | Rules x ciphers | Old band | New band | Weakest cell | Rate, Wilson | Cells rerun | Cells supported | Under T99_quantile |
|---|---|---|---|---|---|---|---|---|
| H032 | mod 20 to 40, 52 x 3 | closed | closed | mod33, B1 pt 2 | 18/20, 0.70 to 0.97 | 66/66 | 58/66 | closed (0.95) |
| H033 | affine 24 to 26 x 3 | closed | closed | affine24, B3 | 20/20, 0.84 to 1.00 | 9/9 | 9/9 | closed |
| H034 | last digit x B3, B1 | closed | closed | last1, B3 | 20/20, 0.84 to 1.00 | 2/2 | 2/2 | closed |
| H035 | last digit x B1 pt 2 | evidence against | closed (point, on the cutoff) | last1, B1 pt 2 | 16/20, 0.58 to 0.92 | 1/1 | 0/1 | closed (0.80) |
| H036 | last two digits x B3, B1 | closed | closed | last2, B3 | 20/20, 0.84 to 1.00 | 2/2 | 2/2 | closed |
| H037 | last two digits x B1 pt 2 | too weak | too weak | last2, B1 pt 2 | 4/20, 0.08 to 0.42 | 1/1 | 1/1 | too weak |
| H038 | digit sum, digital root, first-last x 3 | closed | closed | droot, B1 pt 2 | 18/20, 0.70 to 0.97 | 6/9 | 4/9 | closed (0.95) |
| H039 | digit pairs x B3, B1 | closed | closed (point) | stream2o0, B3 | 9/10, 0.60 to 0.98 | 0/4 | 0/4 | closed (0.90) |
| H040 | digit pairs x B1 pt 2 | evidence against | evidence against | stream2o0, B1 pt 2 | 6/10, 0.31 to 0.83 | 0/2 | 0/2 | evidence against |
| H041 | digit triples x 3 | too weak | too weak | stream3o2, B3 | 0/20, 0.00 to 0.16 | 3/9 | 9/9 | too weak |
| H042 | reversed digits to DoI x 3 | closed | closed | rev_doi, B3 | 20/20, 0.84 to 1.00 | 3/3 | 3/3 | closed |
| H043 | floor(n/k), k = 3 to 10 x B3 | closed | closed (point) | div3, B3 | 9/10, 0.60 to 0.98 | 1/8 | 1/8 | closed (0.90) |
| H044 | floor(n/2) x B3 | evidence against | evidence against | div2, B3 | 6/10, 0.31 to 0.83 | 0/1 | 0/1 | evidence against |
| H045 | floor(n/k), k = 6 to 10 x B1 | closed | closed (point) | div6, B1 | 8/10, 0.49 to 0.94 | 1/5 | 0/5 | closed (0.90) |
| H046 | floor(n/k), k = 4, 5 x B1 | evidence against | too weak | div5, B1 | 2/10, 0.06 to 0.51 | 0/2 | 2/2 | too weak |
| H047 | floor(n/k), k = 2, 3 x B1 | too weak | too weak | div2, B1 | 0/10, 0.00 to 0.28 | 0/2 | 2/2 | too weak |
| H048 | floor(n/10) x B1 pt 2 | closed | closed | div10, B1 pt 2 | 16/20, 0.58 to 0.92 | 1/1 | 0/1 | closed (0.85) |
| H049 | floor(n/k), k = 8, 9 x B1 pt 2 | evidence against | evidence against | div8, B1 pt 2 | 6/10, 0.31 to 0.83 | 0/2 | 0/2 | evidence against |
| H050 | floor(n/k), k = 2 to 7 x B1 pt 2 | too weak | too weak | div2, B1 pt 2 | 0/10, 0.00 to 0.28 | 0/6 | 6/6 | too weak |
| H051 | differences, progressive shifts x 3 | closed | closed | diff26, B3 | 20/20, 0.84 to 1.00 | 9/9 | 9/9 | closed |

H052 (Polybius) is a fit argument without a control and is unchanged.

**What the table does and does not show.** H035's move up from "evidence against" is sampling noise on the cutoff: 16/20 is exactly 0.80, the stored 10 controls gave 0.70, and the interval (0.58 to 0.92) spans both bands. Treat H035 as unchanged. The thresholds are not what moves any closed rule; control z values are far above T99. In the post-hoc sensitivity below (not pre-registered) the rows whose weakest cell loses ground first are the B1 part 2 and B1 cells with low control power.

### Thresholds (number rules)

| Cipher | Rules rerun | T99_full | T99_quantile (rerun family) | T95 quantile (rerun) | Stored T95 (24 shuffles) | Largest shuffle maxima |
|---|---|---|---|---|---|---|
| B3 | 37 | 3.96 | 3.53 | 3.17 | 3.32 | 3.96, 3.87, 3.52 |
| B1 | 37 | 4.48 | 4.05 | 3.18 | 3.27 | 6.39, 4.17, 4.05 |
| B1 part 2 | 37 | 3.94 | 3.61 | 3.25 | 3.34 | 3.94, 3.84, 3.60 |

The old T95 values (3.27 to 3.34) were close to the new ones (3.17 to 3.25 over the 37 rerun rules), so the stored null was not far off at the 0.05 level. At 0.01 the threshold is 3.5 to 4.5. T99_full is higher than T99_quantile because the registered definition leaves no slack: the +1 in (1 + count)/201 already uses 0.005 of the 0.01, so the union term for the 13 rules not rerun must fit in the remainder. B1's one outlier shuffle (6.39) shifts its quantile. The Gaussian tail used for the unrerun rules is a little light: on the rerun rules the leave-one-out z exceeds 3.0 in 0.2 to 0.3% of draws against 0.135% for a Gaussian, and exceeds 3.5 in 0.04 to 0.08% against 0.023%.

### The floor of 0.04

With 24 shuffles the smallest corrected p is 1/25 = 0.04 by construction, so no real cell could have reached alpha = 0.01 under the old null. With 200 shuffles the floor is 1/201 = 0.00498. Real cells, corrected p over the 37 rerun rules (union-bound upper figure in brackets): B3 n mod 20 0.025 (0.028) and last digit 0.030 (0.034); B1 n mod 20 0.025 (0.026); B1 part 2 n mod 20 0.015 (0.016). These are the only four below 0.04. None reaches 0.01. Stored B3 n mod 25 (z 3.72, p 0.04) is z 2.92, p 0.10 with the larger null. The claim "floor of 0.04" is right for the stored run and wrong as a statement about the method.

### H134 (cycles and isomorphs, B3 as a verbose name list through a B3-fitted scanning encoder)

| Null | Reject at p < 0.01 | Wilson | Reject at p < 0.05 | Wilson | Band at 0.01 |
|---|---|---|---|---|---|
| shuffle | 82/120 = 0.683 | 0.60 to 0.76 | 104/120 = 0.867 | 0.79 to 0.92 | evidence against (supported) |
| recency_local50 | 81/120 = 0.675 | 0.59 to 0.75 | 104/120 = 0.867 | 0.79 to 0.92 | evidence against (supported) |

False positives on `scan_B3fit/iid_letters` (80 ciphers, no word repeats): 6/80 and 5/80 at p < 0.01 (0.075 and 0.063; Wilson up to 0.15 and 0.14); 15/80 and 16/80 at p < 0.05. As in the original report, permutation nulls over-reject on scanning sources, so the rates above are an upper bound on what the test finds. B3's real result (family-wise p 0.81 to 0.92) is unchanged.

### H121 (transposition, case A, B3-sized, 100 ciphers per kind)

Found at corrected p < 0.01 with the true period or route, acf family:

| Transposition | block null | stepwalk null |
|---|---|---|
| period | 76/100, 0.67 to 0.83 | 80/100, 0.71 to 0.87 |
| columnar | 59/100, 0.49 to 0.68 | 67/100, 0.57 to 0.75 |

Band by the lowest of the four: 0.59, evidence against by point estimate (not supported: the Wilson lower bound is 0.49, under the 0.50 cutoff). False positives at p < 0.01 for untransposed ciphers: 0/100 under block and stepwalk. Against the stored 99th percentiles of the null maxima, the real B3's acf maximum is 2.67 (block, q99 3.79) and 2.94 (stepwalk, q99 3.99): no real result reaches the new level; the only entry above its q99 is B3's acf under the plain shuffle null (8.82 against 3.96), the known drift that the structure-preserving nulls remove.

## What was missing

- Other languages: nothing for the parametric power; an empirical alpha = 0.01 threshold is not possible from 20 shuffles. A 5,000-draw bootstrap and the Wilson count of 20 are the intervals.
- Number rules: 24 shuffles and 10 controls per cell only; the rerun supplied the rest for 37 of 50 rules.
- H134: per-cipher family-wise p-values. H121: per-simulation corrected p-values. Both cells regenerated at new seeds, not replayed.
- Not rerun and not available: the drift-preserving nulls of the number rules (stored, 24 sequences each; they were never reached because no real cell exceeded the new thresholds), B2.

## Deviations

1. **Not all number rules were rerun.** The registered budget (6,600 s) stopped the run after 37 rules at 5,512 s of use (about 2 h for the whole workstream, with H121 6 min and H134 22 min). Not rerun, for all three ciphers: `firstlast`, `stream2o0`, `stream2o1`, `stream3o0`, `stream3o1`, `div2` to `div9` (13 rules; 39 cells). Rerun: `stream3o2`, `last2`, `div10` and everything cheaper. Estimated cost of the remainder at full size: about 6.5 h on one process. Those cells are banded from the stored 10 controls against the new T99. The stop is a test against the wall clock, so how many rules a run reaches depends on the machine and its load: a rerun on 2026-12-10 reproduced all 111 cell files of the 37 rules exactly and reached one rule more (`div9`, whose three cells equal M8.66's). The 37 rules of the registered run are the defined list. It is recorded in `data/derived/reband_alpha01/nm_rules.json`; with that file present `numbermaps` and `aggregate` use the list and do not consult the clock. M8.66 (`results/gaps.md`) reran the other 13 rules at this design.
2. **Command form.** The brief's `-I -m beale.m851_reband` cannot find the package (isolated mode drops the working directory from the path). The module runs as `.venv/bin/python -I beale/m851_reband.py <stage>`; it adds the repo root to its path.
3. **H134 and H121 were regenerated** rather than rescored from stored simulations, because the stored files lack per-trial p-values. The original replay is not reproduced (new seeds, larger ensembles). The control rates at 0.05 agree with the stored ones.
4. **T99_full is conservative by its registered definition** (see Thresholds). Every band is also reported under T99_quantile (JSON field `quantile`); the weakest-cell rates move by at most 0.10 and no row changes band under it.
5. **Post-hoc sensitivity, not registered.** Recomputing control rates against a fixed t = 5 (above any T99 measured here) takes the weakest closed-row cells to 0.60 to 0.70: `div6` on B1, `droot` and `div10` on B1 part 2. At t = 6 and 8 more B1 part 2 and B1 cells fall below 0.80. This shows where the closed bands rest on control power, not on the threshold.

## What would change the verdict

- Other languages: 40 or more simulations per cell and 200 shuffles for the real cipher would narrow the intervals (now 0.3 wide); H152, H159, H161 and H164 could return to closed only if the true power at alpha = 0.01 is at or above 0.80, which the point estimates of 0.57 to 0.65 argue against. A name-list plaintext lowers power further (caveat of the original report).
- Number rules: 30 or more controls per cell would support or reject the "closed" bands that are 18/20 or 16/20 (B1 part 2: mod 33, digital root, floor(n/10), last digit); rerunning the 13 remaining rules would remove the union bound and the 10-control cells.
- H134: the band is set by the encoder model; a plain table encoder gave 0.65 and 0.60 at 0.05 in the original, so it would be lower still.
- H121: a keyed columnar transposition or other route types are outside the family (the original caveat).

## Files and how to reproduce

- `beale/m851_reband.py`; `data/derived/reband_alpha01/` (`frozen.json`, `otherlang.json`, `h121.jsonl`, `h134.jsonl`, `nm/<rule>__<cipher>.json`, `nm_rules.json`, `nm_determinism.json`, `nm_stop_reason.json`, `run.log`); `results/reband_alpha01.json`.
- Run: `NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m851_reband.py otherlang`, then `h121`, `h134`, `numbermaps` (resumable; about 1.5 h), `aggregate`. `freeze` refuses to overwrite `frozen.json`.
