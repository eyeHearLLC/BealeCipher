Status: done (2026-12-06). Numbers: `results/b2_known_genuine.json`. Code: `beale/m845_b2_target.py`, `beale/m845_run.sh`. The design, the decision rules, K and the seeds were frozen and committed (84d509c, section 4) before the real B2 was scored; sections 5 to 9 report the real pass.

# H263 (M8.45): the B3 fabrication analysis run on B2, a known-genuine cipher

## Where we landed

**H263 is not supported as stated.** Run unchanged on the one known-genuine cipher, the B3 pipeline does not give a clean null.

- **At B3's own conditions it does not call B2 a fabrication.** On B2[:618] with an unknown corpus key (variant c618, B3's length and B3's cached tables) the headline rule C finds F and the B2-style table models equally adequate (2 of 23 held-out statistics fail for each), and the pipeline's primary Bayes factor on the fit statistics is 0.018 (about 55 to 1 for genuine), against B3's 0.9. That cell is a null result with the rule's power on B3-type fabrications at 0.91 (Wilson 0.88 to 0.93): **closed** for that cell.
- **Under the same rule it does call B2 a fabrication in the other three variants.** On the full B2 (763 numbers, corpus key) and on B2[:618] and the full B2 with B2's true key (Beale's Declaration), rule C reads "F adequate (2 failures), every genuine model rejected (4 or more)". Rule P (the joint sum-of-squares check at family-wise 0.01) calls the full B2 with the true key a fabrication too (the last genuine model is rejected at p = 0.0075 against the 0.01 threshold; the light pipeline gets 0.0115); rule Q (a calibrated count test) never does. Each of the three rule C calls is one held-out statistic from "unclear" (the best genuine model has exactly 4 failures).
- **This is not the pipeline misfiring on data from its own models.** On 500 pseudo-B2s drawn from the genuine models fitted to B2, the false-fabrication rate is 0 of 500 at three variants and 1 of 500 at the fourth (upper 95% limit 0.8% to 1.1%). The real B2 sits outside that class: every model, F included, fails B2's multiples-of-ten habit (17% of its numbers, against 5 to 9% predicted), and with the true key no genuine model comes within distance 3.4 of B2's coarse shape (corpus key 1.4 to 2.4; F 3.3).
- **What it says about B3** (section 9): B3's call survives the like-for-like check but rests on less than the B3 report says. The rule that carried B3's verdict is not specific to fabrication, F fits a known-genuine cipher's held-out structure nearly as well as B3's (2 failures against 1), the scanners fail B2 as often as B3, and the table models, which separate B3 from B2[:618], were built to resemble B2.

## 1. Question

`results/B3_fabrication_model.md` finds B3 better explained as invented numbers than as any genuine encoder it models. The genuine-side models were built to resemble B2 (the one cipher known to be a genuine book cipher), and the analysis was never run with B2 as the target. If the same pipeline called B2 a fabrication, B3's verdict would be in doubt. H263 says: run unchanged on B2, the pipeline does not call B2 a fabrication.

## 2. Design

Pipeline: the code of `beale/b3_fabrication_model.py`, unchanged (imported; not edited). The same priors (L up to 2,000), the same 10 FIT and 23 held-out statistics, the same two-stage ABC (300,000 prior simulations and 2 × 150,000 importance draws per model; tolerance eps = 2.5, widened by 0.25 until the effective sample size is at least 100), the same 2,000 posterior-predictive replicates per model, the same joint held-out check. `beale/m845_b2_target.py` only points that code at B2, at another cache folder and, for the true-key variants, at another key.

Four variants of the real B2:

| Variant | Target | Genuine models' key | Prior tables |
|---|---|---|---|
| c618 | B2[:618] (B3's length) | unknown: a random window of the period-corpus word initials, as in M3 and B3 | B3's cached tables (they do not depend on the target) |
| c763 | all of B2 (763 numbers) | the same | new, n = 763 |
| d618 | B2[:618] | B2's true key: Beale's Declaration numbering (`data/derived/doi_beale.json`), all 1,312 words, from word 1 | new for the four genuine models; F reuses B3's |
| d763 | all of B2 | the same | new |

The fabrication model F has no key, so it is the same in all four. In d618 and d763 the genuine models use L = 1312 and a fixed key window; the other parameters keep their priors.

Size and power, per variant, from pseudo-ciphers of two arms:

- **Pseudo-B2 arm (size).** K = 500 pseudo-ciphers from the genuine posterior fitted to the real B2 of that variant: the model drawn by its evidence within the genuine family at eps = 2.5, the parameters from its importance-weighted posterior, a fresh key window and plaintext window each time. The false-fabrication rate is the share called a fabrication.
- **Pseudo-B3 arm (power; the planted control).** K = 500 pseudo-ciphers from the fabrication posterior fitted to B3 (the cached B3 draws, eps = 2.5), simulated at the variant's length (at 763 they are regenerated at 763 from the same posterior rather than appended to 618). The detection rate is the share called a fabrication.

Each pseudo-cipher goes through the light pipeline: the importance draws of a target of the same kind (the real B2 for the pseudo-B2 arm; B3 for the n = 618 pseudo-B3 arm; the arm's centroid, the elementwise median of its pseudo-ciphers' statistics, for the n = 763 pseudo-B3 arm) are reweighted by the distance to the pseudo-cipher, with the distance scale recomputed for it. This is the device the B3 report's own calibration step uses (pseudo-data scored with the real target's draws). The posterior, the 2,000 replicates per model and the held-out check are then exactly the B3 report's. Cost: 2 to 3 s per pseudo-cipher, against about 6 min for a full importance-sampling stage. A check against the full per-pseudo-cipher stage is in section 7.

### Decision rules (frozen)

A rule turns the five models' held-out checks into one of four calls: **fabrication** (F adequate, every genuine model rejected), **genuine** (F rejected, some genuine model adequate), **both adequate**, **neither** (all rejected; for rule C, "unclear").

| Rule | A model is rejected when | Source |
|---|---|---|
| **C** (headline) | it has 3 or more of the 23 held-out statistics with two-sided p < 0.05 (about 1 expected by chance); adequate means 2 or fewer. fabrication = F has at most 2 and every genuine model has at least 4; genuine = the best genuine model has at most 2 and F has at least 4; both adequate = F and the best genuine model both have at most 2; unclear = anything else | The B3 report's own reading: "F reproduces 22 of 23; every genuine encoder fails 5 to 7" |
| **P** | the joint check (sum of squared z over the 23, calibrated on its own replicates) has p < 0.01 | The "All 23: p (sum of z²)" row of the B3 report, at family-wise alpha = 0.01 |
| **Q** | its count of held-out statistics with p < 0.05 is reached by fewer than 1% of its own replicates (each replicate's p taken within the replicate cloud) | A calibrated count test at family-wise alpha = 0.01 |

The headline is C because it is the rule the B3 verdict was actually read with, and because the control showed that P and Q have little power at the corpus-key variants (below): P's call of "fabrication" on B3 itself (F p = 0.011, genuine p = 0.0005 to 0.0015) comes from the tens-digit statistic that every model fails, not from the reuse statistics. P was my first choice for the headline; I moved it to C after seeing its power on the pseudo-B3 arm and before the real B2 was scored (section 8). All three rules are reported on the real B2.

The band follows the acceptance rule's wording: the detection rate of the headline rule on the planted control (the pseudo-B3 arm) is the control's power; with B2 not called a fabrication, 0.80 or more is **closed**, 0.50 to 0.80 **evidence against**, below 0.50 **too weak to decide**.

## 3. Control for this code: B3 reproduced through the wrapper

`.venv/bin/python -m beale.m845_b2_target repro` reruns `analyze_target` on B3 from the cached tables and importance draws, through the wrapper (cache folder with read-only links to B3's files), and compares with `results/B3_fabrication_model.json`. Every number agrees exactly (the simulators seed each replicate, so a rerun on the same draws is deterministic): the Bayes factors at all six tolerances (0.89 at eps = 2.5, bootstrap 0.75 to 1.01; best genuine 0.42), the stage-1 counts (98, 99, 66, 709, 528 of 300,000 draws, factor 0.28), the joint held-out checks (F p = 0.011, 1 of 23 below 0.05; G_scan_E 0.0005, 5; G_scan_N 0.0015, 5; G_table_E 0.001, 7; G_table_N 0.001, 7), every one of the 33 predictive p-values (largest absolute difference 0), the calibration quantiles and the R1 factor (501.7). The three rules call B3 a fabrication from the stored numbers (P and C). Files: `data/derived/b2_known_genuine/repro_B3.json`, `repro_B3_comparison.json`.

The light pipeline on B3 gives the same counts (1, 5, 5, 7, 7) and the same P and C calls (F p = 0.013); rule Q calls B3 "both adequate" (the genuine models' counts of 5 to 7 are not rare enough among their own replicates at 1%). `light_B3.json`.

## 4. Pre-registration (frozen before the real B2 was scored)

Frozen record: `data/derived/b2_known_genuine/frozen.json` (written 2026-12-06 12:46 US Eastern; git blob SHA `411690ca5420dda14f731507a684c5ed9c3476a6`, SHA-256 `49d4888b1d2aa1f984df1c3bffa149114ec710837f1d945426eb499387909355`). It holds the rules, K, the seeds, the pseudo-cipher file hashes, the hash of the decision code, and the control results below. `data/derived/` is untracked, so the file is committed with `git add -f`; the commit named "M8.45: decision rule and control power frozen before the real B2 pass" carries it. The `real` command refuses to run unless that file is committed, unmodified, and the decision code matches its hash.

- K = 500 per arm per variant (the brief asked for at least 50).
- Seeds: pseudo-ciphers, `845_100 + 1` and `+ 2` for c618 (genuine and fabrication arms), `845_200`, `845_300`, `845_400` bases for d618, c763, d763; scoring seeds `[base + 3, arm, i]`; the real pipeline keeps the B3 seed 7 and the B3 importance-draw seeds.
- Real B2 pass: `analyze_target` at eps = 2.5 as for B3, then the three rules on its held-out checks (rule Q on the light pipeline with seed `[base + 3, 0, 0]`, because `analyze_target` does not return its replicates).

### Size and power, measured before the real B2 pass

Rule C (headline), and the other two for reference. Wilson 95% intervals. "Called fabrication" is the call in the first column's sense: a pseudo-B2 called a fabrication is a false fabrication; a pseudo-B3 called one is a detection.

| Variant | Rule | False-fabrication rate (pseudo-B2) | Detection rate (pseudo-B3-type fabrications) |
|---|---|---|---|
| c618 | **C** | 0/500 = 0.000 (0.000 to 0.008) | **456/500 = 0.912 (0.884 to 0.934)** |
| c618 | P | 0/500 = 0.000 (0.000 to 0.008) | 13/500 = 0.026 (0.015 to 0.044) |
| c618 | Q | 0/500 = 0.000 (0.000 to 0.008) | 117/500 = 0.234 (0.199 to 0.273) |
| c763 | **C** | 0/500 = 0.000 (0.000 to 0.008) | **474/500 = 0.948 (0.925 to 0.964)** |
| c763 | P | 0/500 = 0.000 (0.000 to 0.008) | 15/500 = 0.030 (0.018 to 0.049) |
| c763 | Q | 0/500 = 0.000 (0.000 to 0.008) | 112/500 = 0.224 (0.190 to 0.263) |
| d618 | **C** | 1/500 = 0.002 (0.000 to 0.011) | **474/500 = 0.948 (0.925 to 0.964)** |
| d618 | P | 0/500 = 0.000 (0.000 to 0.008) | 379/500 = 0.758 (0.719 to 0.793) |
| d618 | Q | 0/500 = 0.000 (0.000 to 0.008) | 318/500 = 0.636 (0.593 to 0.677) |
| d763 | **C** | 0/500 = 0.000 (0.000 to 0.008) | **477/500 = 0.954 (0.932 to 0.969)** |
| d763 | P | 0/500 = 0.000 (0.000 to 0.008) | 402/500 = 0.804 (0.767 to 0.836) |
| d763 | Q | 0/500 = 0.000 (0.000 to 0.008) | 360/500 = 0.720 (0.679 to 0.758) |

Reading the table:

- **Size.** No pseudo-B2 was called a fabrication under any rule, except one of 500 under C at d618. The upper 95% limit of the false-fabrication rate is 0.8% (1.1% for that cell). This is size within the model class: the pseudo-B2s come from the genuine models, so the generating model is in the family and is rarely rejected (it is adequate in 97 to 100% of pseudo-B2s under P and Q at the corpus-key variants). It says the pipeline does not misfire on data that look like the genuine encoders. It does not say how it behaves on a genuine scheme outside the class; the real B2 is the test of that.
- **Power.** Rule C finds the pseudo-B3-type fabrications 91 to 95% of the time at every variant, so the band is read at "closed" if B2 is not called a fabrication. Rules P and Q are much weaker at the corpus-key variants (2.6 to 3.0% and 22 to 23%) because the corpus-keyed genuine models are adequate on 36 to 93% of the fabrications; with the true key they separate better (P 76 to 80%, Q 64 to 72%).
- **What the pseudo-B2 arm calls.** At the corpus-key variants the pseudo-B2s are called "genuine" by rule C in 243 of 500 (c618) and 255 of 500 (c763), "unclear" in 132 and 158, "both adequate" in 125 and 87. At the true-key variants "both adequate" is commonest (294 and 273 of 500) and "genuine" 69 and 68. F fails 3.4 to 3.6 held-out statistics on average at the corpus-key variants and 2.1 to 2.3 at the true-key ones, which is why rule C leaves many unclear.
- **The true-key genuine posterior.** With the true key the genuine models reach B2's FIT statistics only at eps = 4.25 (d618) and 4.5 (d763), and the table models have no draws within eps = 2.5; the pseudo-B2 arm is therefore drawn from scanner models only (G_scan_E 74% and G_scan_N 26% at d618; G_scan_E only at d763), with a wider posterior. Keyed on the Declaration, the genuine encoders as modeled fit B2's coarse shape worse than keyed on a corpus window of free length.

Weights of the genuine models in the pseudo-B2 arm (c618): G_scan_E 0.075, G_scan_N 0.074, G_table_E 0.316, G_table_N 0.536; (c763): 0.102, 0.135, 0.296, 0.467. Files: `controls_<variant>.json`, `scores2_<variant>_<arm>.jsonl` (one line per pseudo-cipher with every model's p and count), `pseudo_<variant>_<arm>.npz`.

## 5. Result: the real B2

The frozen commit is 84d509c (2026-12-06 12:47 US Eastern); the four real passes ran at 12:49 to 12:58, after it. Each is the full `analyze_target` (300,000 prior simulations, 2 × 150,000 importance draws per model, seed 7), then the three rules. Rules P and C come from that analysis; rule Q needs the replicates, which `analyze_target` does not return, so it comes from the light pipeline on the real B2 (which also reproduces P and C: the calls agree in every variant except P at d763, below).

### Calls on the real B2

| Variant | Rule C (headline) | Rule P (joint, 0.01) | Rule Q (count test, 0.01) |
|---|---|---|---|
| c618: B2[:618], corpus key | **both adequate** | both adequate | both adequate |
| c763: full B2, corpus key | **fabrication** | both adequate | both adequate |
| d618: B2[:618], true key | **fabrication** | both adequate | both adequate |
| d763: full B2, true key | **fabrication** | fabrication (light pipeline: both adequate) | both adequate |

At d763 the full pipeline gives the genuine models joint p of 0.0000, 0.0005, 0.0075 and 0.0060 (rejected at 0.01) and the light pipeline 0.0000, 0.0005, 0.0115 and 0.0040: the last model to be rejected sits on the threshold, so the P call there is not stable.

### Held-out failures: statistics (of 23) with two-sided posterior-predictive p < 0.05

| Target | F | G_scan_E | G_scan_N | G_table_E | G_table_N |
|---|---|---|---|---|---|
| B3 (stored; `B3_fabrication_model.md` section 6) | 1 | 5 | 5 | 7 | 7 |
| B2 c618 | 2 | 5 | 6 | 2 | 2 |
| B2 c763 | 2 | 6 | 6 | 4 | 4 |
| B2 d618 (true key) | 2 | 4 | 5 | 4 | 4 |
| B2 d763 (true key) | 2 | 4 | 5 | 5 | 5 |

About 1 is expected by chance; rule C needs F at 2 or fewer and every genuine model at 4 or more for "fabrication".

Which statistics fail (full pipeline; the p-values are in the JSON):

- **F, every variant:** `mult10_distinct` (B2 0.14 of its distinct numbers are multiples of 10; F predicts 0.094; B3 has 0.084) and `reuse_le5` (p 0.02 to 0.045).
- **Genuine scanners:** `mult10_distinct`, `singleton_share`, `tens_chi2_distinct`, and at the corpus key `max_uses`, `reuse_gap_median_log` and (G_scan_N, and both at c763) `top10_share`; with the true key `value_max_log` (B2's largest number against the model's) and, for G_scan_N, `coverage_1_99` instead of the reuse statistics.
- **Genuine tables:** at c618 only `mult10_distinct` and `tens_chi2_distinct`; at c763 these plus `singleton_share` and `lastdigit_chi2_distinct`; with the true key `mult10_distinct`, `singleton_share`, `tens_chi2_distinct`, `value_max_log` and (d763) `lastdigit_chi2_distinct`.

`mult10_distinct` fails for every model in every variant, as the tens-digit statistic does for B3; B2's habit of using the Declaration's marker words (every tenth word) is in none of the models (their round-number habit only avoids multiples of 10). Dropping it, post hoc, leaves F at 1 and the genuine models at 3 to 5 at c763 and the true-key variants (rule C: "unclear", not "genuine") and F 1, scanners 4 and 5, tables 1 at c618.

### Compared with the genuine models' own predictions (pseudo-B2 arm)

On the 500 pseudo-B2s of c763 the best genuine model has 4 or more failures in 0.2% of cases (the real B2: G_table_E 4 and G_table_N 4); the scanners have 6 or more failures in about 1 to 3%; G_table_E has 4 or more in 5.6%. At d618 and d763 (pseudo-B2s from the scanners, the only genuine models with posterior mass there) the best genuine model has as many failures as the real B2's best (4) in 0.2% and 0% of the pseudo-B2s. So the real B2 is atypical of its own fitted genuine family, which is why a false-fabrication rate of 0/500 on pseudo-B2s does not carry over.

### Fit statistics (the pre-registered primary analysis of the B3 report)

| Variant | Bayes factor F : genuine at eps = 2.5 [90% MC] | Over eps 1.75 to 3.5 | Best genuine | Nearest prior draw to B2 (F; scanners; tables) |
|---|---|---|---|---|
| c618 | **0.018** [0.015, 0.022] | 0.013 to 0.042 | 0.008 | 3.3; 2.4, 1.8; 2.0, 1.4 |
| c763 | **0.021** [0.017, 0.027] | 0.018 to 0.042 | 0.011 | 3.3; 2.0, 1.8; 1.7, 1.9 |
| d618 | 101 [50, 318] | 33 to > 10^4 | 34 | 3.4; 3.7, 4.5; 4.1, 3.4 |
| d763 | not meaningful (genuine evidence is zero at eps <= 2.25) | | | 3.3; 4.2, 4.4; 4.6, 3.9 |

B3's value is 0.89 (0.3 to 2.0 over tolerances). At the corpus key the pipeline's Bayes factor treats B2 as genuine, 24 to 80 to 1 over the tolerances and 88 to 120 to 1 against F for the best genuine model; the calibration puts B2's log10 factor (-1.74 at c618, -1.68 at c763) at the lower 5% tail of the table models' simulated data (5th percentile -1.59 to -1.74) and below the 5th percentile of F's and the scanners' (-1.2 to -1.4), so it is a strongly genuine reading, more extreme than the models' own data typically give. With the true key the sign flips because no genuine model reaches B2's fit statistics: the true-key genuine posterior needed eps 4.0 to 4.75 for 100 effective draws, and the Bayes factor at eps = 2.5 compares an evidence of about 10^-7 for F with about zero. This is a failure of fit, not evidence that B2 is invented; the pipeline's own noise floor for a well-specified model is a distance of about 2 (the B3 report, section 3).

The R1 statistic that carried B3 (2 repeated pairs, factor at least 500) is 30 for B2[:618] and 47 for the full B2. P(R1 at most the observed value) is 0.95 under F and 0.13 to 0.50 under the genuine models, a predictive factor of 3.4 and 3.0: it does not separate, as expected for a cipher that reuses heavily.

## 6. Band

| Variant | Rule C on the real B2 | Control power (detection of B3-type fabrications) | Band for H263 in this cell |
|---|---|---|---|
| c618 | not called a fabrication | 0.912 (0.884 to 0.934) | **closed** (null result, power at least 0.80) |
| c763 | called a fabrication | 0.948 (0.925 to 0.964) | H263 fails |
| d618 | called a fabrication | 0.948 (0.925 to 0.964) | H263 fails |
| d763 | called a fabrication | 0.954 (0.932 to 0.969) | H263 fails |

**H263 overall: not supported as stated, and not closed.** It holds only at B3's own conditions. The one real specimen is called a fabrication in three of the four variants; the four variants are one cipher under four settings, so they are not four independent trials and no rate can be stated for real genuine ciphers. The measured false-fabrication rate on in-class pseudo-B2s (0 of 500; 1 of 500; upper 95% limits 0.8% and 1.1%) is a property of the rule on the model family, not of the pipeline on a real genuine cipher.

## 7. Check of the light pipeline

For the first three pseudo-ciphers of each arm at c618, the importance-sampling stage was redone with draws tailored to the pseudo-cipher itself (the full per-target pipeline, 5 to 6 minutes each) and scored again (`validate_c618.json`). Rule C agreed on all 6. Rules P and Q each agreed on 5 of 6 (one threshold crossing each: p 0.011 against 0.005, and a count test at 0.01). The held-out failure counts differed by at most 1 in 30 model cells (24 identical). This is the check that the 2 to 3 s scoring used for the 4,000 pseudo-ciphers behaves like the full stage; it is small (6 of 4,000), so it bounds a systematic difference, not a rate.

## 8. Deviations

1. **Headline rule.** Rule P (family-wise alpha = 0.01 on the joint sum-of-squares check) was my first choice. Its detection rate on the planted control at the corpus-key variants was 2.6% to 3.0%, so I added rule Q (a calibrated count test) and made the B3 report's own count rule C the headline, all before the real B2 was scored. The first scoring pass (rules P and C only) is kept as `scores_<variant>_<arm>.jsonl`; it was stopped, the code extended with rule Q, and everything rescored into `scores2_*.jsonl` with the same pseudo-ciphers. No real B2 number existed at that time. The cost of the choice is visible above: rule C is the rule that calls the real B2 a fabrication, and P and Q (the two with less power at the corpus key) mostly do not.
2. **Fit stage before the freeze.** The pseudo-B2 arm needs the genuine posterior fitted to B2, so the importance-sampling stage was run on the real B2 before the freeze (`prep`). It computed and printed nothing about model choice, held-out checks or verdicts; but the within-family weights of the genuine models and their posterior widths were computed from B2 and are reported in section 4.
3. **Light pipeline.** Pseudo-ciphers were scored with reweighted draws of a target of the same kind, not a fresh importance-sampling stage each (section 2); checked on 6 pseudo-ciphers (section 7). The real B2 got the full pipeline and the light one.
4. **Padding.** The n = 763 pseudo-B3s were regenerated at 763 from the B3 fabrication posterior, not B3 padded with extra numbers; the draws they are scored with are tailored to their centroid.
5. **True-key variants.** The Declaration has 1,312 words and B2's numbers reach 1005, so L = 1312 is the natural key length; the genuine models in d618 and d763 keep every other prior, including the plaintext (English or names, not B2's actual text).
6. **Rule Q on the real B2** comes from the light pipeline, because `analyze_target` returns no replicates; P and C come from the full analysis and the light pipeline agrees with them except for P at d763.
7. **Code edited after the freeze.** `beale/m845_b2_target.py` gained the `validate`, `report` and `tables` commands after the freeze commit; the frozen SHA-256 of the file (in `frozen.json`) is therefore of the earlier version. The hash of the decision code (the rules, the scoring and the posterior selection), also in `frozen.json`, was checked unchanged by every `real` run. The validation job ran from 12:23 and finished after the freeze; it enters no rule.
8. **K.** 500 per arm per variant instead of the brief's 50, because the light pipeline made it cheap (about 3 hours of compute in all, against the 3 to 5 the brief allowed).

## 9. What this says about B3, and what would change the verdict

**What it does say.**

- **B3's call survives the like-for-like check.** At B3's own length and unknown key, B2 is not called a fabrication, and the primary Bayes factor reads B2 as genuine (about 55 to 1) where it reads B3 as undecided (0.9). The pipeline separates the two ciphers there.
- **The pipeline, run as the B3 report read it, is reproducible.** The B3 numbers come out identical through the wrapper (section 3), and the rule that read them (count of failed held-out statistics) has a measured detection rate of 0.91 to 0.95 on B3-type fabrications drawn from F's own posterior, at a false-fabrication rate of at most 1.1% on data from the genuine models.

**What it does not say, or says against.**

- **The rule that carried B3's verdict is not specific to fabrication.** Rule C calls the known-genuine B2 a fabrication at its full length and with its true key. A cipher with a habit outside the modeled class (B2's marker words) fails every genuine model and can pass F.
- **"F fits" is not evidence of fabrication.** F reproduces the held-out structure of the known-genuine B2 almost as well as of B3 (2 failures against 1; joint p 0.14 to 0.26 against 0.011), with its two failures being the multiples-of-ten habit and short-range reuse.
- **The scanners fail B2 as often as B3** (5 or 6 of 23 at B3's length, against 5 for B3), so their failures on B3 carry no information about fabrication. What separates B3 from B2[:618] is the table models (7 failures against 2), and they were built to resemble B2: B2 is not an independent check of the table side, and at B2's full length even they fail 4.
- **At the true key the genuine side is not a usable model of B2.** No genuine model reaches B2's fit statistics (nearest draws 3.4 to 4.6 away, F 3.3), so the Bayes factor and the checks there say the models fail, not which family the cipher belongs to. Whatever kept the genuine models from B2 under its true key (the marker words and B2's very heavy reuse are the visible candidates; I have not tested them) would apply to any real encoder with habits the models lack.
- **One genuine specimen.** The four variants are one cipher under four settings. The 0 of 500 false-fabrication rate is for data from the models; for real genuine ciphers no rate can be stated.

**What would change the verdict.**

- A marker-word habit (a preference for multiples of ten, the Declaration's marker words) added to the genuine models and to F, as M3's `mu` had it for the tables; refit B2 and B3. If B2 then falls inside the genuine class with the true key, the count rule stops calling it a fabrication and the rule's specificity is restored; if B3 still fails the extended genuine models, B3's call is strengthened. This is a new analysis, not a rerun.
- A second known-genuine cipher. None exists; B2 is the only cipher known to be genuine, and a second would have to come from a source that I do not have.
- A rule whose size is measured on real genuine data rather than on pseudo-data from the models.
- If the coordinator wants B3's wording to follow this: "better explained as a fabrication than by the genuine encoders modeled, at B3's length and an unknown key; the held-out count rule also calls the genuine B2 a fabrication at other lengths and with the true key, so it is not a specific test". The B3 report's bottom line stays as it is; its caveat on the model class is the one this result bears on.

## 10. Files

- `beale/m845_b2_target.py` (commands in its docstring), `beale/m845_run.sh`.
- `results/b2_known_genuine.json`: frozen record, reproduction, controls, real results per variant, validation.
- `data/derived/b2_known_genuine/`: `frozen.json` (committed with `git add -f`), `run.log`, `repro_B3*.json`, `light_B3.json`, `controls_<variant>.json`, `real_<variant>.json` (full analysis output), `pseudo_<variant>_<arm>.npz`, `scores2_<variant>_<arm>.jsonl` (and the first-pass `scores_*.jsonl`), `validate_c618.json`, `cache/` (links to B3's caches, new tables and importance draws).
