Status: done (2026-12-05)

# M8.29 (H188): lapse-mode walk models against B1 part 1's 17-letter run

## Where we landed

- **A persistent lapse into the alphabet fits B1 part 1 as well as anything does, so the 17-letter run cannot tell a planted alphabet from a sustained lapse.** Persistence models (entry e, stay t) are consistent with all five statistics at joint p up to 0.97, and 180 of 720 grid points are consistent. They need lapses that last: stay probability t >= 0.6, a mean lapse of 2.5 letters or more, with the best fits at 10 to 25 letters. At mean length 10 (t = 0.9) the best point has joint p 0.88 and predicts a 17-letter run in 27% of simulations.
- **Independent single-step slips are rejected.** The project walk (F1), the model behind the z +6.1, is rejected: best joint p 0.0047 (< 0.01), and its marginal chance of a run of 17 or more is 0.00015 (3 of 20,000), with 0 of 20,000 simulations giving 17 or more letters with 15 distinct. The power of this rejection against a planted alphabet is 0.747, so the band for that statement is **evidence against** (0.5 to 0.8), not closed.
- **holarchic's lapse model as published is rejected, but not because of the run.** It has no same-letter step, and it rejects the run-free project walk 99.9% of the time. With the same-letter step added (F2s) it is consistent, at its own alpha = 0.7 only (joint p 0.048; P(longest >= 17) = 0.073; P(>= 17 and >= 15 distinct) = 0.046).
- **Band for H188: not closed. The data cannot decide between a deliberate alphabet and a sustained lapse; the control power to tell them apart is 0.001 for F3a and 0.028 for F2s (both far under 0.5: too weak to decide).** B1[:207] gives the same result for every family.
- What a persistence model with mean lapse length near 10 describes is a stretch of about ten letters written in alphabet order. That is the same thing as writing the alphabet out for stretches. "Deliberate" and "lapse" differ only in intent, which the letters do not carry. The page's claim that the run is a sustained alphabet, not independent slips, stands; its word "deliberate" is not supported by this test (see "Wording for the page").

## Question

Can a lapse-mode walk (holarchic: alphabet mode entered at 0.3 x alpha, stayed in with probability alpha; Hsieh: runs of 14 or more in 9 to 24% of trials, code not downloaded, so not reproduced) produce B1 part 1's structure without a deliberate alphabet? The structure: 206 letters (B1[:206]) decoded under Beale's printed numbering, 5 runs of 6 or more letters, 51 letters in runs, longest run `abcdefghiijklmmno` (17 letters, 15 distinct), next-letter rate 0.186 and same-letter rate 0.149 over adjacent decoded pairs. (The brief's "0.15 and 0.12" are the fitted generator parameters a and s of the project walk; the comparison below uses the observed pair rates.)

## Result

Observed on B1[:206] and, in brackets, B1[:207]: runs of 6 or more 5 [5]; letters in runs 51 [51]; longest run 17 [17]; next-letter 0.186 [0.185]; same-letter 0.149 [0.154]. The numba statistics equal the project's `features` on both slices.

Consistency at the frozen criterion (joint p >= 0.01 at the best grid point; 20,000 simulations per point):

| Family | Best point | Verdict | Joint p, B1[:206] | Joint p, B1[:207] | P(longest >= 17) at best point | P(>= 17 and >= 15 distinct) |
|---|---|---|---|---|---|---|
| F1 project walk | a 0.15, s 0.14 (120 points) | rejected | 0.0047 | 0.0044 | 0.0001 | 0.0000 |
| F2 holarchic as published | alpha 0.3 (4 points; all four at the 1/20,001 floor) | rejected | 5e-5 (floor) | 5e-5 (floor) | 0.0000 | 0.0000 |
| F2s holarchic + same-letter | alpha 0.7, s 0.12 (24 points) | consistent | 0.0482 | 0.0535 | 0.0726 | 0.0461 |
| F3c persistence, fitted to all five | e 0.03, t 0.96, s 0.08 (720 points) | consistent | 0.9677 | 0.9672 | 0.5112 | 0.4986 |
| F3a persistence, fit on next + same | ABC: 154 of 720 points accepted (fit p >= 0.05) | consistent | 0.9677 | 0.9672 | 0.171 mean over accepted (best fit point 0.378) | 0.157 mean (best fit point 0.365) |
| F3b persistence, fit on next + same + runs + letters | ABC: 92 of 720 accepted | consistent | 0.9677 | 0.9672 | 0.313 mean (best fit point 0.511) | 0.288 mean (best fit point 0.499) |

How the rejected families fail (z of the observed statistic against the best point; order runs, letters in runs, longest, next, same):
- F1 at a 0.15, s 0.14: +0.1, +1.4, +5.7, +0.8, -1.5. Only the longest run is far out (P(sim >= 17) = 0.00015); letters in runs is +1.4 (P = 0.094). P(runs >= 5, letters >= 51 and longest >= 17 together) = 0.0001. The joint p (0.0047) is weaker than the marginal tail because the omnibus statistic spreads over five coordinates; the control power (0.747) already prices that in.
- F2 at alpha 0.3 (the Mahalanobis-best of four, all at the floor): +5.3, +8.9, +4.2, +5.4, +7.4. The same-letter rate (+7.4) and the letters in runs (+8.9) are the failures, as are the next-letter rate and run count; no alpha fixes all of them. At alpha 0.7 the chance of a run of 17 or more at n = 206 is 0.028.

F3 by stay probability t (mean lapse length 1 / (1 - t)); best joint p over the 60 (e, s) points at each t:

| t | Mean lapse length | Best joint p | Consistent points | P(longest >= 17) at that point | P(>= 17 and >= 15 distinct) |
|---|---|---|---|---|---|
| 0.1 | 1.1 | 0.002 (e 0.2, s 0.16) | 0 of 60 | 0.000 | 0.000 |
| 0.2 | 1.2 | 0.003 (e 0.2, s 0.12) | 0 of 60 | 0.000 | 0.000 |
| 0.3 | 1.4 | 0.006 (e 0.2, s 0.08) | 0 of 60 | 0.000 | 0.000 |
| 0.4 | 1.7 | 0.007 (e 0.1, s 0.12) | 0 of 60 | 0.001 | 0.000 |
| 0.5 | 2.0 | 0.008 (e 0.075, s 0.12) | 0 of 60 | 0.003 | 0.001 |
| 0.6 | 2.5 | 0.021 (e 0.1, s 0.12) | 11 of 60 | 0.014 | 0.008 |
| 0.7 | 3.3 | 0.111 (e 0.075, s 0.12) | 22 of 60 | 0.048 | 0.029 |
| 0.8 | 5.0 | 0.427 (e 0.05, s 0.08) | 26 of 60 | 0.107 | 0.095 |
| 0.85 | 6.7 | 0.672 (e 0.05, s 0.08) | 29 of 60 | 0.213 | 0.198 |
| 0.9 | 10.0 | 0.877 (e 0.03, s 0.08) | 29 of 60 | 0.271 | 0.258 |
| 0.93 | 14.3 | 0.947 (e 0.03, s 0.08) | 31 of 60 | 0.378 | 0.365 |
| 0.96 | 25.0 | 0.968 (e 0.03, s 0.08) | 32 of 60 | 0.511 | 0.499 |

- Consistent F3 points (180 of 720): t in [0.6, 0.7, 0.8, 0.85, 0.9, 0.93, 0.96], e in [0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15], s in [0.04, 0.08, 0.12, 0.16, 0.2]. No point with t <= 0.5 is consistent, so single-step persistence does not do it; lapses of a few letters upward do.
- Across the consistent points the predicted chance of a 17-letter run with 15 or more distinct letters has median 0.18 and mean 0.25, and 0.50 at the best fit. So under a persistence model the run is an ordinary event (about one chance in four), not a rarity.
- F3a (fit on the two non-run statistics only) predicts the run: over its 154 accepted points the mean P(longest >= 17) is 0.17 (range 0 to 0.79); F3b (adds runs and letters in runs) 0.31 (range 0.04 to 0.79). F3a sees no run statistic at all; F3b sees the run count and the letters in runs but not the longest run. Both still predict a run of this length as an event that happens in roughly one simulation in six to one in three, not a rarity.
- F2s is consistent at alpha 0.7 only, at four of its 24 points: s = 0.08 (p 0.021, P(>=17) 0.059), s = 0.12 (p 0.048, P(>=17) 0.073), s = 0.16 (p 0.033, P(>=17) 0.102), s = 0.2 (p 0.010, P(>=17) 0.128).

## Controls (frozen before the real pass)

Rejection rate = share of 2,000 pseudo-B1s (n = 206, B1's out-of-range rate and B2-homophone layer) for which the family is not consistent. Wilson 95% intervals.

| Pseudo-B1 | F1 | F2 | F2s | F3a | F3b | F3c |
|---|---|---|---|---|---|---|
| A: planted 17-letter alphabet in the project walk | 0.747 (0.727-0.766) | 1.000 (0.998-1.000) | 0.028 (0.021-0.036) | 0.001 (0.000-0.004) | 0.017 (0.012-0.023) | 0.001 (0.000-0.004) |
| B: holarchic lapse, alpha 0.5 | 0.009 (0.006-0.015) | 0.001 (0.000-0.003) | 0.000 (0.000-0.002) | 0.159 (0.144-0.176) | 0.032 (0.025-0.040) | 0.000 (0.000-0.002) |
| B extra: lapse alpha 0.7 | 0.237 (0.219-0.256) | 0.006 (0.003-0.010) | 0.004 (0.002-0.009) | 0.065 (0.055-0.076) | 0.037 (0.030-0.047) | 0.000 (0.000-0.002) |
| B extra: lapse alpha 0.9 | 1.000 (0.997-1.000) | 0.009 (0.006-0.015) | 0.006 (0.004-0.011) | 0.009 (0.005-0.014) | 0.014 (0.010-0.020) | 0.003 (0.001-0.007) |
| size: project walk, no plant | 0.004 (0.002-0.008) | 0.999 (0.996-1.000) | 0.007 (0.005-0.012) | 0.004 (0.002-0.008) | 0.004 (0.002-0.008) | 0.004 (0.002-0.008) |
| persistence lapse (e 0.02, t 0.9, s 0.12) | 0.262 (0.243-0.281) | 1.000 (0.997-1.000) | 0.095 (0.082-0.108) | 0.000 (0.000-0.002) | 0.003 (0.001-0.007) | 0.000 (0.000-0.002) |

- **Control A (planted alphabet, 17 letters `abcdefghiijklmmno`-shaped, in the project walk).** Power to reject F1 is 0.747. Power to reject F2s is 0.028, F3a 0.001, F3b 0.017, F3c 0.001. The persistence families almost always accept a planted alphabet as one of their own. F2 as published is rejected 1.000 of the time, but it is rejected on the run-free null just as often (0.999), so that figure is not power.
- **Control B (lapse alpha 0.5).** F1 is rejected only 0.009 of the time, because alpha 0.5 never makes a long run (P(>= 17) = 0). At alpha 0.7 F1 is rejected 0.237; at alpha 0.9, 1.000. So the project walk can be told from a lapse only when the lapse makes long runs.
- **Sizes.** On data from the project walk (no plant) F1, F3a, F3b and F3c each reject 0.004 of the time and F2s 0.007: under the 0.01 criterion with a best-of-grid choice, the tests are conservative. On data from a persistence lapse (e 0.02, t 0.9, s 0.12, mean lapse 10) F3 families reject at most 0.003, F2s 0.095, and F1 0.262. F1 rejects planted data 75% of the time and lapse data 26% of the time: that gap is the only separation the letters offer, and it is only about how often a long run shows up.
- **Code controls.** Statistics equal `b1_fabrication_model.features` on 300 project-simulated texts (0 mismatches). The project walk reproduces `results/B1_fabrication_model.json` (five model means within 4 standard errors; P(longest >= 17) = 0). F2 at alpha 0.7, n = 520 gives P(longest >= 17) = 0.116 against holarchic's "about 11%". The numba walk matches the project's Python walk (q = 0) on all five statistics.

## What the 17-run does and does not separate

- **It separates** independent single-step slips (the project walk, F1) from walks with persistence. The run, with its 51 letters in runs, needs lapses that last; this is the part of M5's statement that holds ("not an accumulation of independent slips").
- **It does not separate** a deliberate alphabet from a sustained lapse. Persistence models with lapses of 5 to 25 letters match every statistic and make the run in 11 to 51% of simulations at their best points. A planted alphabet makes it with certainty, by construction. On the run alone that is a likelihood ratio of about 2 to 4 at the best-fitting persistence points (and about 4 averaged over the consistent ones). That is not decisive; the rest has to come from priors or from evidence other than letters.
- **What would separate them** is evidence about how the 17 numbers were chosen (for instance whether they were picked as a scan through the Declaration or from remembered homophones), the first appearance of a lapse mechanism in the other ciphers, or an independent account of Beale's writing habits. None of it is in the letter statistics.
- A persistence model with mean lapse near 10 is the same thing as writing the alphabet out for stretches; holarchic's wording ("alphabet brain fart") and the project's ("deliberate alphabet") describe one mechanism, a stretch of alphabetical writing, with different assumptions about intent.

## Wording for the page (for the coordinator to apply)

Where the page says the 17-letter run is a deliberate alphabet, it can say: **a sustained alphabet run, about 17 letters written in order through the table, which independent slips cannot produce (project walk: about 1 chance in 7,000 per part 1). Whether it was planned or a long lapse into reciting the alphabet cannot be told from the letters.** Drop "deliberate" unless other evidence is added; keep "not independent slips". The 11% figure from holarchic should not be cited as a refutation or a confirmation: reproduced here (11.6% at alpha 0.7, n = 520), it refers to 520 letters with no same-letter step, and for B1 part 1 at n = 206 holarchic's model with the project's same-letter step gives 0.073.

## Band for H188 (frozen rule)

- Rule: if F2s and F3a were both rejected, the band would be the lower of their powers against control A. Both are consistent with B1[:206] (and B1[:207]), so the null condition is not met: **H188 is not closed.** A lapse or persistence walk, with the same-letter step and a mean lapse of 2.5 letters or more, reproduces the structure.
- Separation of "deliberate alphabet" from "sustained lapse": power 0.001 (F3a), 0.028 (F2s): **too weak to decide**. What would raise it: a statistic that depends on how the numbers were chosen, not on their letters.
- Project walk (F1): rejected, power 0.747: **evidence against** independent slips.
- F3b and F3c are consistent and unbanded. F2 as published is rejected without information about the run.

## Coverage

B1[:206] and B1[:207] only (part 2 has no alphabetical structure, M5). 120 + 4 + 24 + 720 grid points (F2's 19-point alpha sweep is informational and also fails, all at the floor); mean lapse lengths 1.1 to 25 (t up to 0.96); entry rates 0.005 to 0.3; same-letter rates 0 to 0.2. Not covered: lapses that are not alphabetical steps of +1 (reverse alphabet, skipping a letter), lapses with a geometric length distribution different from the persistent kind, any dependence on the Declaration numbers themselves (position, page), and Hsieh's own model (not reproduced).

## Deviations and notes

1. **Design is not blind.** The real statistics were known from M5 before the design was written. The families, grids, criterion and controls were fixed before any real score.
2. **Added before the freeze, after a first control run, before any real scoring:** family F2s (holarchic's model with the same-letter step; the brief's F2 as published is rejected on a run-free null, so its rejection says nothing about the run) and the project's B2-homophone number layer (q = 0.6) in every family (needed so that F1 reproduces the JSON table; the numbers differ from a letter-only model by about 2%). The band rule was written to read F2s and F3a instead of F2 and F3a. Both changes are in the frozen pre-registration below.
3. **F3b's fit statistics** include the same-letter rate as well as the brief's next-letter, runs and letters in runs (the same-letter rate is otherwise unconstrained). The held-out statistic is the longest run exactly as in the brief.
4. **F2 letters:** holarchic's Declaration word list has initials a to w (checked on the file's text, not by importing it), so F2 and F2s draw random letters uniformly from those 23. The project's F1 and F3 draw from the DoI initial distribution of Beale's numbering (25 letters).
5. **Hsieh's code is not downloaded and not reproduced.** F3 stands in for it; his figure "runs >= 14 in 9 to 24% of trials" is on the scale of F3's accepted points (P(longest >= 17) 0.1 to 0.4 at t 0.8 to 0.93) but was not checked directly.
6. **Joint p** is a Mahalanobis-based Monte Carlo p, two-sided in all coordinates, as frozen. It is a conservative omnibus: F1's joint p (0.0047) is much weaker than its marginal tail (1.5e-4). The consistency threshold and the 0.8 and 0.5 bands apply to the joint p as frozen.
7. **Module changed after scoring.** `beale/m829_lapse_models.py` gained the `describe` command (tables of F3 by stay probability, accepted-set spread, F2s points). The scoring code is unchanged. The module's sha256 at the freeze was `37029f8d4bdb7238839e8e536319e9d266c2b9bc90e377ade47b25af99d5fe60`; after `describe` it is `d774bddab8044a54c8c251de4954837cd20c6d0e8f53b448c0bcaec47b6c7396`. The `score` run logged no change at the time it ran.
8. **The frozen file is untracked.** `data/derived/` is ignored by design; the proof of the freeze is this report's pre-registration section (below) and the commit `b662232` that carries it, which records the sha256 of `frozen.json` (`0fa8adac072364ea884d2ac243df6acccb8b3671f2876eec98d532fdc622fab3`).
9. No downloads, no edits outside the module, this report and its JSON, and `data/derived/lapse_models/`.

## What would change the verdict

- Evidence on how the 17 numbers were chosen that a lapse would not produce (for example a scan order through the Declaration that no homophone choice explains).
- A test of the lapse model against B2 and B3: if a lapse mechanism of this kind appears nowhere else in the ciphers, a single deliberate alphabet becomes more likely; if the same lapse rate shows in the other parts, the lapse reading gains.
- A model of lapses that predicts where they start (for example after a page break or a count of words) rather than a free entry rate.

## Files

`beale/m829_lapse_models.py` (`build`, `check`, `controls`, `freeze`, `score`, `describe`), `results/lapse_models.md`, `results/lapse_models.json`, `data/derived/lapse_models/` (frozen.json, reference clouds, run.log, prereg_section.md).

## Pre-registration (frozen 2026-12-06T02:20:34+00:00 UTC, 2026-12-05 21:20 local, before the real B1 part 1 was scored)

Everything here was fixed before `score` was run. The real B1 part 1 statistics (5 runs of 6 or more, 51 letters in runs, longest run 17, next-letter 0.186, same-letter 0.149 on adjacent decoded pairs) were already known from M5 when this design was written, so the design is not blind to them. What is frozen is the choice of families, grids, statistic, threshold and the controls, none of which was tuned on the real scores (no real score exists yet). Two design steps came after the first run of the controls on pseudo-B1s and before any real scoring: family F2s was added because the control run showed F2 as published is rejected on a run-free null (it has no same-letter step), and the project's B2-homophone number layer was added to every family so that the project walk reproduces its own JSON table.

**Families and grids (family-wise counts of grid points).**

| Family | Model | Grid | Points |
|---|---|---|---|
| F1 | project walk (next a, same s, else random DoI initial) | a in 0.05..0.325 step 0.025 (12); s in 0..0.18 step 0.02 (10) | 120 |
| F2 | holarchic lapse model as published (entry 0.3 alpha, stay alpha, uniform letters a..w) | alpha in 0.3, 0.5, 0.7, 0.9 | 4 |
| F2s | F2 plus the project's same-letter step (repeat the last letter w.p. s, alpha-mode state unchanged) | alpha in 0.3, 0.5, 0.7, 0.9; s in 0, 0.04, ..., 0.2 (6) | 24 |
| F3 | persistence: entry e, stay t, same-letter s (contains F1 at t = e = a/(1-s)) | e in [0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3] (10); t in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.93, 0.96] (12); s in [0.0, 0.04, 0.08, 0.12, 0.16, 0.2] (6) | 720 |

F2 also has a finer alpha sweep (19 values) reported for information only; it is not part of any criterion. Hsieh's code is not downloaded and is not reproduced; F3, which holds persistent lapses of any mean length, stands in for it.

**Simulation.** 20,000 simulations per grid point at n = 206 (primary, B1[:206]) and n = 207 (boundary check, B1[:207]); out-of-range numbers break runs at B1's own rate (6 of 206 = 0.0291; 6 of 207 = 0.0290). Letter level plus the project's number layer: each position is replaced by a break w.p. r, else w.p. q = 0.6 (the project's fitted value) by the decoded initial of one of B2's own homophones for the letter, which differs from it when B2 itself slipped; the same layer for every family, and not applied inside a planted alphabet. Random generator: splitmix64 seeded by (829, grid index, simulation index), so every cloud is reproducible and independent of thread count.

**Statistic and joint p.** Statistics are the definitions of `b1_structure.runs` (a run is a non-decreasing alphabetical stretch of 6 or more decoded letters; an out-of-range number breaks it) and `b1_fabrication_model.features` (next-letter and same-letter rates over adjacent pairs of decoded letters). The joint predictive p of an observed vector is the Monte Carlo p of its squared Mahalanobis distance (mean and covariance of the 20,000 simulated vectors, ridge 1e-3 on the standardized covariance) among the simulated distances. Two-sided in every coordinate.

**Consistency criterion (frozen).** A family is consistent with B1 part 1 if the rule below holds, with joint p >= 0.01 at the best grid point:

- **F1**: max over 120 grid points of the joint p >= 0.01.
- **F2**: max over the 4 published alphas of the joint p >= 0.01.
- **F2s**: max over the 24 points (4 alphas x 6 same-letter rates) of the joint p >= 0.01.
- **F3c**: max over the 720 F3 grid points of the joint p >= 0.01 (fitted to all five statistics: the generous bound).
- **F3a**: among F3 points whose fit-statistics p (next, same) >= 0.05, any with joint p >= 0.01.
- **F3b**: among F3 points whose fit-statistics p (next, same, runs >= 6, letters in runs) >= 0.05, any with joint p >= 0.01.
- F3a and F3b are the ABC fits: a grid point is accepted when the p of the fit statistics alone is at least 0.05; the longest run is then predicted, not fitted (F3a fits next and same only; F3b adds runs >= 6 and letters in runs; same-letter is added to the brief's list because s is otherwise unconstrained). The sup over accepted points is generous to the lapse side.

**Band rule for H188 (frozen).** H188 claims a lapse/persistence walk reproduces the run without a deliberate alphabet. It is read from F2s (holarchic's model plus the same-letter step it lacks) and F3a (fitted without the run). F2 as published is reported but not used: it has no same-letter mechanism, so it is rejected on same-letter rate alone (see its rejection rate on the run-free null N1). If both F2s and F3a are inconsistent with B1 part 1 the result is a null for H188 and is banded by the lower of their powers to reject planted control A (>= 0.8 closed, 0.5-0.8 evidence against, < 0.5 too weak to decide). If either is consistent, H188 is not closed for that family. F1, F2, F3b and F3c are reported, not banded.

**Code controls.**

- Statistics: my numba statistics against `b1_fabrication_model.features` on 300 texts made by the project's own Python simulator: **0 mismatches**.
- Project walk reproduces `results/B1_fabrication_model.json` (a = 0.15, s = 0.12, r = 0.0291; 20000 simulations against its 1,000): **all five model means within 4 standard errors**; P(longest >= 17) = 0.00000 (JSON: P = 0.0). The JSON column below is the file of 2026-12-04, as this check read it. The file was regenerated 2026-12-09 with the photo-corrected numbering and now gives 0.167 ± 0.027, 0.174 ± 0.026, 4.254 ± 1.905, 28.646 ± 12.976, 7.787 ± 1.507 (same order); all five means are still within 4 standard errors of mine, and its P is still 0.0.

| Statistic | JSON mean ± sd | Mine mean ± sd |
|---|---|---|
| next_letter | 0.167 ± 0.027 | 0.166 ± 0.027 |
| same_letter | 0.174 ± 0.027 | 0.175 ± 0.028 |
| runs_ge6 | 4.186 ± 1.888 | 4.304 ± 1.818 |
| letters_in_runs | 28.290 ± 12.933 | 29.094 ± 12.452 |
| longest_run | 7.835 ± 1.534 | 7.881 ± 1.552 |

- holarchic's published number: at alpha = 0.7, n = 520, no out-of-range numbers, my F2 gives P(longest >= 17) = 0.116 (± 0.002) against "about 11%" in their README (1,000 simulations, so ± 1%). The check uses q = 0 (the published model has no number layer). Other alphas: 0.3: 0.000; 0.5: 0.001; 0.7: 0.116; 0.9: 0.998.

**Planted controls and null sizes** (2,000 pseudo-B1s each, n = 206, same out-of-range rate; rate = share of pseudo-B1s for which the family is **rejected**, i.e. not consistent, with Wilson 95% interval):

| Pseudo-B1 | what it is | F1 | F2 | F2s | F3a | F3b | F3c |
|---|---|---|---|---|---|---|---|
| A_plant_in_project_walk | A: project walk (0.15, 0.12) with `abcdefghiijklmmno`-shaped 17-letter alphabet overwritten at a random position and start letter (positive control for rejecting lapse families) | 0.747 (0.727-0.766) | 1.000 (0.998-1.000) | 0.028 (0.021-0.036) | 0.001 (0.000-0.004) | 0.017 (0.012-0.023) | 0.001 (0.000-0.004) |
| B_lapse_0.5 | B: holarchic lapse model, alpha 0.5 (how often is F1 rejected) | 0.009 (0.006-0.015) | 0.001 (0.000-0.003) | 0.000 (0.000-0.002) | 0.159 (0.144-0.176) | 0.032 (0.025-0.040) | 0.000 (0.000-0.002) |
| B_lapse_0.7 | B (extra): lapse alpha 0.7 | 0.237 (0.219-0.256) | 0.006 (0.003-0.010) | 0.004 (0.002-0.009) | 0.065 (0.055-0.076) | 0.037 (0.030-0.047) | 0.000 (0.000-0.002) |
| B_lapse_0.9 | B (extra): lapse alpha 0.9 | 1.000 (0.997-1.000) | 0.009 (0.006-0.015) | 0.006 (0.004-0.011) | 0.009 (0.005-0.014) | 0.014 (0.010-0.020) | 0.003 (0.001-0.007) |
| N1_project_walk | size: data from F1 (0.15, 0.12), no plant | 0.004 (0.002-0.008) | 0.999 (0.996-1.000) | 0.007 (0.005-0.012) | 0.004 (0.002-0.008) | 0.004 (0.002-0.008) | 0.004 (0.002-0.008) |
| N3_persistence_lapse | size/discrimination: data from F3 (e 0.02, t 0.9, s 0.12; mean lapse length 10) | 0.262 (0.243-0.281) | 1.000 (0.997-1.000) | 0.095 (0.082-0.108) | 0.000 (0.000-0.002) | 0.003 (0.001-0.007) | 0.000 (0.000-0.002) |

**Control power frozen (control A, power to reject at the family's criterion):** F1 0.747 (evidence against); F2 1.000 (closed); F2s 0.028 (too weak to decide); F3a 0.001 (too weak to decide); F3b 0.017 (too weak to decide); F3c 0.001 (too weak to decide). F2's 1.000 is not power: F2 as published is rejected on the run-free null N1 just as often (0.999), because it has no same-letter step; that is why the band reads F2s and F3a instead. The family tests cannot separate a planted alphabet from a persistent lapse: F2s, F3a, F3b and F3c fail to reject the planted data almost always. Only F1 (the walk with no lapse mechanism) rejects it, 75% of the time.

Files: `data/derived/lapse_models/frozen.json` (sha256 at freeze time `0fa8adac072364ea884d2ac243df6acccb8b3671f2876eec98d532fdc622fab3`), reference clouds `refs_*.npz` (sha256 in frozen.json), `run.log`. `data/derived/` is untracked by design; this report and `beale/m829_lapse_models.py` are the committed proof.
