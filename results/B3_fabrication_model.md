# B3: fabrication model against genuine encoders

Status: **done** (2026-12-04). Code: `beale/b3_fabrication_model.py`. Numbers: `results/B3_fabrication_model.json`.

To reproduce, run `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b3_fabrication_model`. It takes about 20 minutes on 2 threads. The steps can also be run one at a time:

| Step | Command argument | Time |
|---|---|---|
| Build the B3 prior tables | `build` | ~5 min |
| Main B3 analysis | `analyze` | ~8 min |
| Extended models (post hoc) | `explore` | ~9 min |
| B1 part 2 | `b1p2` | ~3 min |

Simulations are cached in `data/derived/b3_fabrication/`.

## Bottom line

- **The fit statistics alone do not decide.** These are the ten coarse statistics the models were fitted on.
  - The Bayes factor for fabrication over the genuine family is **0.9** (90% Monte-Carlo interval 0.75–1.0) at the pre-set tolerance. It ranges from 0.3 to 2.0 across tolerances.
  - Against the single best genuine model it is **0.4** (0.13–0.76). That model is a B2-style table encoder with a strong habit of taking the next homophone after the last number.
  - Calibration shows why. Data simulated from the fitted fabrication model typically gives a Bayes factor near 1 on these statistics too. They cannot separate the hypotheses well.
- **The held-out checks decide.** These 23 statistics were fixed before any simulation.
  - **The fabrication model F reproduces 22 of the 23.**
  - **Every genuine encoder fails 5–7 of them.**
  - The decisive failures concern *how numbers are reused*:
    - repeated consecutive pairs: B3 has 2; genuine models predict 30–38 (0 of 20,000 replicates reach ≤ 2);
    - coverage of 1–99: B3 uses 92% of the numbers; genuine models predict 69–79%;
    - top-10 share;
    - median gap between reuses.
  - These failures survive two post-hoc rescue attempts:
    - an encoder that avoids already-used numbers;
    - a letter-scrambled (transposed) plaintext.
- **Both families need a "minimum step" habit to explain "rising runs never step ≤ 3".**
  - With the habit, the fact is mildly unusual under every model (P = 0.06–0.10).
  - Without it, the fact is still possible for the fabricator (P ≈ 0.03) but practically impossible for a genuine scanner (P = 0.002–0.005) or a table encoder (0 of 2,000).
  - So the fact is **not diagnostic on its own**. A genuine encoder who always skipped at least about 4 words would produce it.
- **"Only 2 repeated pairs" is natural for the fabricator** (P(R1 ≤ 2) = 0.075, two-sided p = 0.15). It is **out of reach for every genuine encoder modeled** (P < 1.5 × 10⁻⁴ each). That makes it the single strongest piece of evidence: a predictive factor of **≥ 500** for fabrication, given the fit statistics.
- **No model explains one fingerprint.** B3's distinct numbers ≥ 100 crowd into x10–x19 of every hundred (tens-digit χ² = 44; every model predicts about 8). B1 part 2 shares this, and genuine B2 shows a weaker version (χ² ≈ 21).
- **Verdict.** B3 is **better explained as a fabrication** of the "eye drifting down a numbered page" kind than as any genuine encoding modeled here. But:
  - the strength of the case rests on the reuse statistics (mainly R1, which an earlier report flagged post hoc), not on the formal fit-statistic Bayes factor;
  - it holds only against the genuine schemes that were modeled.

## 1. Models

Every model writes the sequence one number at a time from a current position (the last number written). F and the genuine scanners share every habit, with the same parametrization and priors. They differ only in how the next number is produced.

| Habit (shared by F and G_scan) | Parameter, prior |
|---|---|
| Starts again ("restart"), and also when running off the page/key; rate changes once (habit drift) | p_r1 → p_r2 at position τ·n; log-U(0.02, 1) each; τ ~ U(0, 1) |
| Restart point: top region U(1..R), or anywhere U(1..L) w.p. q | R ~ log-U(20, 1000); q ~ U(0, 0.5); L ~ U{600..2000} |
| Backward move instead of forward | p_b ~ U(0, 0.5) |
| Minimum step: a non-restart move is never ≤ dmin | dmin ~ U{0..10} |
| Recency avoidance: a number used in the last 20 positions is rejected | a_rec ~ U(0, 1) |
| Round-number avoidance: a multiple of 10 is rejected | a10 ~ U(0, 1) |
| Favorite re-use: take an already-used number (F) or homophone (G) within ±20 | ρ ~ U(0, 0.9) |

| Model | How the next number is found | Free parameters |
|---|---|---|
| **F** (fabrication) | Position ± a lognormal step (median μ ~ log-U(2, 200), log-sd σ ~ U(0.1, 1.5)). No key, no letters. | 13 |
| **G_scan_E** (genuine) | Plaintext = English. Real key text: a random window of the word initials of the 31-book period corpus (M3's INIT). Skip dmin + 1 + U{0..m} words (m ~ U{0..60}), then take the k-th next word with the needed initial (k − 1 ~ Geometric(pk), pk ~ U(0.2, 1)). | 13 |
| **G_scan_N** | Same encoder; plaintext = a generated list of names, relatives and residences. There are 4,000 lists in 5 styles, from the pamphlet's full description to telegraphic "surname + place". | 13 |
| **G_table_E / N** (genuine, B2-like) | Each letter's homophones are its key positions; rank r is chosen with weight e^(−γr) (γ ~ log-U(0.005, 1), B2's early-word preference). Sequential habit: w.p. p_s (p_s1 → p_s2 at τ) take the first homophone after the last number + dmin. p_s = 0 is Beale's B2 encoder. Also recency, round-number and dmin habits. | 8 |
| ***_x** (extended, post hoc) | As above, plus two habits: (1) hundred-mark jumps: an "anywhere" jump lands on a multiple of 100 w.p. hm, and the writer moves on from it; (2) novelty: ρ ~ U(−0.9, 0.9), where ρ < 0 means an already-used number is rejected w.p. −ρ (tables: ν ~ U(0, 1)). | 14 / 9 |

The genuine side was given every lever I could think of:
- a real key text;
- two plaintext types;
- restarts to the top of the key (B2's early-word preference) or anywhere;
- backward looks;
- a minimum skip;
- recency and round-number avoidance;
- favorite homophones;
- a habit change;
- in the post-hoc set, novelty avoidance;
- and, as a counterfactual, a scrambled plaintext.

## 2. Statistics and pre-registration

The split was written into the module (`PREREG`) before any simulation ran.

- **FIT (10), used by ABC:**
  - distinct ratio;
  - lag-1 serial correlation;
  - first-quarter serial correlation;
  - share of up-steps;
  - share of small up-steps (≤ 30);
  - log median step inside rising runs (≥ 4 numbers);
  - share of tokens that are multiples of 10;
  - log median value;
  - log 90th-percentile value;
  - number of tokens reused within 20 positions.
- **HELD-OUT (23), used only for predictive checks:**
  - autocorrelation at lags 2 and 3;
  - serial correlation in quarters 2–4;
  - run steps ≤ 3 (B3: 0 of 220) and ≤ 10;
  - steps with |Δ| ≤ 3;
  - longest increasing run;
  - number of rising runs;
  - multiples of 10 among distinct numbers;
  - **repeated consecutive pairs R1** (B3: 2);
  - top-10 share;
  - singleton share;
  - maximum uses;
  - reuse within 5;
  - log median reuse gap;
  - share of big backward jumps (< −100);
  - last-digit χ² and tens-digit-within-hundred χ² over distinct numbers;
  - log maximum and log 25th-percentile value;
  - coverage of 1–99.

## 3. Inference

**Stage 1: rejection ABC.**
- 300,000 prior simulations per model.
- Euclidean distance on the FIT statistics, each scaled by its sd among the 1% of pooled simulations nearest B3. One distance unit is therefore one local sd per statistic.
- Accepting the nearest 0.1% (ε ≈ 3.6) gives BF(F : genuine) = 0.28. This is coarse: it includes simulations far from B3.

**Stage 2: importance-sampling ABC.**
- For each model, 2 adaptive rounds of 150,000 draws.
- Proposal: 20% prior plus 80% a multivariate t fitted in logit-unit-cube space. Balance-heuristic weights.
- This estimates each model's evidence P_prior(d < ε) down to ε ≈ 2. That is close to the noise floor, which is about 2 for a perfectly specified model.
- Check: the importance-sampling estimates agree with the plain prior-table frequencies at ε = 3.56 for all models (e.g. F 2.9 ± 0.1 vs 3.3 ± 0.3 × 10⁻⁴).
- The posterior for the predictive checks is the set of draws within ε = 2.5, resampled by weight. ε was widened to 2.75–3.0 where the effective sample size was under 100. The ε = 2.5 choice was fixed before stage 2 ran.

## 4. Fitted parameters (posterior median [90% interval])

| | F (fabrication) | G_scan_E | G_table_E |
|---|---|---|---|
| p_r1 → p_r2 (restart rate, before → after τ) | 0.69 [0.41, 0.97] → 0.16 [0.03, 0.44] | 0.68 → 0.16 | p_s1 0.13 → p_s2 0.78 (sequential share) |
| τ (habit change, fraction of the text) | 0.48 [0.16, 0.89] | 0.46 | 0.68 |
| R (top region) | 128 [69, 213] | 58 [24, 165] | γ = 0.29 [0.21, 0.44] |
| q (jump anywhere) | 0.06 [0.005, 0.19] | 0.05 | — |
| Step | μ = 27 [14, 39], σ = 1.0 [0.3, 1.5] | skip m = 11 [0, 31], pk = 0.73 | — |
| p_b (move back) | 0.28 [0.07, 0.45] | 0.30 | — |
| dmin | 6 [0, 10] | 4 [0, 10] | 8 [1, 10] |
| a_rec / a10 / ρ | 0.51 / 0.48 / 0.17 | 0.69 / 0.49 / 0.32 | 0.66 / 0.50 / — |

The fitted fabricator:
1. starts with **mostly fresh picks from the first ~130 numbers**: two in three numbers are restarts before the habit change;
2. then settles into **drifting down the page in steps of ~25–30**, restarting about one number in six;
3. moves back about a quarter of the time;
4. typically never moves less than about 6 (dmin median 6, but anywhere in 0–10);
5. rejects about half of the round numbers and recently used numbers;
6. re-uses a nearby earlier number about one time in six.

The genuine fits tell the same story in key-text terms.

## 5. Bayes factor (fit statistics; pre-registered primary analysis)

| ε | Accepted / effective sample size: F, G_scan_E, G_scan_N, G_table_E, G_table_N | BF(F : genuine avg) [90% MC] | BF(F : best genuine) [90% MC] |
|---|---|---|---|
| 1.75 | 70/34, 12/7, 1/1, 5/3, 2/2 | 1.15 [0.58, 4.7] | 0.34 [0.16, 2.0] |
| 2.0 | 201/40, 39/10, 6/4, 21/12, 10/6 | 2.0 [1.4, 3.1] | 0.76 [0.49, 1.35] |
| 2.25 | 485/107, 142/28, 44/20, 71/47, 54/34 | 1.45 [1.2, 1.8] | 0.68 [0.52, 0.93] |
| **2.5 (primary)** | 977/213, 398/59, 142/34, 255/145, 195/120 | **0.89 [0.75, 1.01]** | **0.42 [0.35, 0.50]** |
| 3.0 | 3037/625, 1989/326, 1091/204, 1720/595, 1724/565 | 0.37 [0.35, 0.40] | 0.18 [0.16, 0.20] |
| 3.5 | 7356/408, … | 0.26 [0.24, 0.29] | 0.13 [0.12, 0.15] |

The genuine prior is split evenly over the 4 genuine sub-models. "Best genuine" is G_table_E at every ε.

- **Reading.** The tolerance dependence (larger ε favors the genuine tables, smaller ε moves towards 1–2) is larger than the Monte-Carlo error. The honest summary is **BF ≈ 1, between about 0.3 and 2 against the genuine family, and 0.1–0.8 against the best genuine model**. That is no evidence either way.
- **Calibration.** Pseudo-data were drawn from each model's posterior predictive and scored the same way (log₁₀ BF, quantiles 5 / 50 / 95%):

  | Pseudo-data from | 5% | 50% | 95% |
  |---|---|---|---|
  | F | −1.25 | −0.23 | +1.01 |
  | G_scan_E | −1.30 | −0.65 | +0.03 |
  | G_scan_N | −1.49 | −0.80 | −0.18 |
  | G_table_E / N | −2.1 / −2.2 | −1.5 | −0.7 |

  - B3's value, −0.05, is ordinary for F.
  - It lies at or above the 93rd–95th percentile of the scanners' range and far above the tables' range.
  - So the fit statistics are weak, and their verdict is calibrated towards the genuine side. Even true F data gets BF < 1 two times in three.
- **Secondary (pre-planned): all 33 statistics.** BF 1.7–3.7 against the family and 1.2–2.1 against the best genuine model. With 33 statistics the ABC distance is dominated by noise and by the tens-digit statistic that every model fails, so this dilutes the discriminating statistics. It is reported, not relied on.
- **Diagnostic only.** A local logistic-regression adjustment of stage 1 gives BF ≈ 52. It extrapolates from a cloud whose nearest points are ~2 units away and disagrees with stage 2, so it is discarded.
- **Predictive factor from R1 (post hoc decomposition).** BF(FIT + R1) = BF(FIT) × P(R1 ≤ 2 | FIT, F) / P(R1 ≤ 2 | FIT, G).
  - With 20,000 replicates per model: P = 0.075 for F, and 0/20,000 for each genuine model (bound 1.5 × 10⁻⁴).
  - The factor is therefore **≥ 500**, giving BF(FIT + R1) ≳ 450 against the genuine family and ≳ 200 against the best genuine model.
  - It rests on one statistic flagged earlier in M7, and on the genuine model class. Read it as "very large within these models", not as a calibrated odds ratio.

## 6. Posterior-predictive checks

Each entry is the predictive mean ± sd and the two-sided predictive p, from 2,000 replicates. **Bold** marks p < 0.05.

| Statistic | Role | B3 | F | G_scan_E | G_scan_N | G_table_E | G_table_N |
|---|---|---|---|---|---|---|---|
| distinct ratio | fit | 0.426 | 0.416 ± 0.044 (0.81) | 0.388 ± 0.036 (0.32) | 0.377 ± 0.037 (0.20) | 0.378 ± 0.030 (0.12) | 0.373 ± 0.033 (0.14) |
| serial corr. | fit | 0.622 | 0.58 ± 0.14 (0.83) | 0.57 ± 0.12 (0.69) | 0.56 ± 0.12 (0.59) | 0.43 ± 0.12 (0.16) | 0.44 ± 0.13 (0.18) |
| serial corr. Q1 | fit | 0.079 | 0.24 ± 0.21 (0.53) | 0.25 ± 0.19 (0.44) | 0.24 ± 0.19 (0.44) | 0.12 ± 0.14 (0.86) | 0.11 ± 0.13 (0.89) |
| up-steps | fit | 0.613 | 0.600 ± 0.036 (0.77) | 0.596 ± 0.033 (0.65) | 0.601 ± 0.036 (0.76) | 0.640 ± 0.026 (0.35) | 0.642 ± 0.026 (0.28) |
| small up-steps | fit | 0.267 | 0.271 ± 0.043 (0.98) | 0.243 ± 0.039 (0.54) | 0.241 ± 0.040 (0.51) | 0.269 ± 0.035 (0.97) | 0.263 ± 0.036 (0.90) |
| run step median (log) | fit | 3.40 | 3.40 ± 0.16 (1.00) | 3.53 ± 0.18 (0.50) | 3.55 ± 0.18 (0.43) | 3.38 ± 0.18 (0.96) | 3.43 ± 0.18 (0.94) |
| multiples of 10, tokens | fit | 0.052 | 0.053 ± 0.019 (1.00) | 0.056 ± 0.024 (0.99) | 0.059 ± 0.026 (0.86) | 0.056 ± 0.023 (0.98) | 0.058 ± 0.022 (0.90) |
| median value (log) | fit | 4.55 | 4.61 ± 0.21 (0.80) | 4.83 ± 0.28 (0.30) | 4.84 ± 0.27 (0.28) | 4.64 ± 0.23 (0.71) | 4.69 ± 0.24 (0.58) |
| 90th pct value (log) | fit | 5.77 | 5.88 ± 0.30 (0.75) | 6.18 ± 0.24 (0.085) | 6.21 ± 0.24 (0.062) | 6.16 ± 0.24 (0.079) | 6.22 ± 0.25 (0.058) |
| reuse within 20 | fit | 35 | 36 ± 12 (1.00) | 39 ± 15 (0.88) | 37 ± 16 (0.99) | 39 ± 14 (0.85) | 38 ± 11 (0.89) |
| ACF lag 2 | held | 0.454 | 0.41 ± 0.16 (0.80) | 0.39 ± 0.14 (0.62) | 0.37 ± 0.14 (0.53) | 0.28 ± 0.14 (0.22) | 0.28 ± 0.15 (0.28) |
| ACF lag 3 | held | 0.319 | 0.30 ± 0.17 (0.90) | 0.28 ± 0.15 (0.75) | 0.27 ± 0.14 (0.69) | 0.21 ± 0.14 (0.40) | 0.22 ± 0.15 (0.47) |
| serial corr. Q2 | held | 0.573 | 0.40 ± 0.25 (0.55) | 0.41 ± 0.22 (0.51) | 0.35 ± 0.23 (0.39) | 0.16 ± 0.16 (**0.033**) | 0.14 ± 0.15 (**0.012**) |
| serial corr. Q3 | held | 0.462 | 0.56 ± 0.23 (0.55) | 0.58 ± 0.18 (0.41) | 0.55 ± 0.18 (0.57) | 0.36 ± 0.22 (0.73) | 0.35 ± 0.22 (0.67) |
| serial corr. Q4 | held | 0.670 | 0.68 ± 0.16 (0.82) | 0.65 ± 0.13 (0.94) | 0.65 ± 0.12 (0.93) | 0.62 ± 0.14 (0.81) | 0.63 ± 0.14 (0.85) |
| **run steps ≤ 3** | held | **0** | 0.018 ± 0.018 (0.21) | 0.017 ± 0.014 (0.17) | 0.016 ± 0.016 (0.19) | 0.019 ± 0.024 (0.11) | 0.020 ± 0.026 (0.15) |
| run steps ≤ 10 | held | 0.159 | 0.11 ± 0.07 (0.46) | 0.11 ± 0.06 (0.35) | 0.10 ± 0.06 (0.30) | 0.14 ± 0.08 (0.74) | 0.15 ± 0.08 (0.91) |
| \|Δ\| ≤ 3 count | held | 6 | 13 ± 8 (0.29) | 12 ± 6 (0.35) | 12 ± 7 (0.40) | 13 ± 7 (0.22) | 13 ± 8 (0.30) |
| longest increasing run | held | 10 | 11.5 ± 3.6 (0.95) | 10.4 ± 2.5 (1.00) | 10.9 ± 2.8 (1.00) | 17.4 ± 6.2 (0.16) | 17.4 ± 6.1 (0.18) |
| rising runs | held | 49 | 48 ± 8 (0.93) | 49 ± 7 (1.00) | 49 ± 8 (0.99) | 48 ± 9 (0.92) | 48 ± 9 (0.96) |
| multiples of 10, distinct | held | 0.084 | 0.070 ± 0.018 (0.45) | 0.068 ± 0.019 (0.43) | 0.071 ± 0.021 (0.55) | 0.070 ± 0.020 (0.51) | 0.072 ± 0.018 (0.54) |
| **repeated pairs R1** | held | **2** | 7.0 ± 3.8 (0.15) | 31 ± 10 (**<0.001**) | 38 ± 13 (**<0.001**) | 30 ± 11 (**<0.001**) | 33 ± 11 (**<0.001**) |
| top-10 share | held | 0.142 | 0.120 ± 0.016 (0.13) | 0.199 ± 0.024 (**0.012**) | 0.206 ± 0.025 (**0.006**) | 0.186 ± 0.021 (**0.026**) | 0.188 ± 0.022 (**0.033**) |
| singleton share | held | 0.471 | 0.43 ± 0.07 (0.48) | 0.50 ± 0.05 (0.63) | 0.49 ± 0.05 (0.63) | 0.48 ± 0.04 (0.75) | 0.48 ± 0.04 (0.78) |
| max uses | held | 13 | 9.4 ± 1.6 (0.094) | 19.9 ± 4.9 (0.083) | 19.6 ± 5.0 (0.069) | 17.6 ± 4.1 (0.21) | 17.1 ± 3.7 (0.24) |
| reuse within 5 | held | 9 | 10.4 ± 4.6 (0.91) | 9.3 ± 4.7 (1.00) | 8.6 ± 4.9 (0.91) | 7.5 ± 3.9 (0.78) | 7.0 ± 3.3 (0.56) |
| median reuse gap (log) | held | 4.48 | 4.43 ± 0.14 (0.81) | 4.16 ± 0.12 (**0.005**) | 4.12 ± 0.13 (**0.004**) | 4.20 ± 0.11 (**0.011**) | 4.19 ± 0.12 (**0.016**) |
| big backward jumps | held | 0.126 | 0.096 ± 0.025 (0.26) | 0.138 ± 0.029 (0.72) | 0.146 ± 0.030 (0.54) | 0.186 ± 0.027 (**0.025**) | 0.189 ± 0.028 (**0.026**) |
| last-digit χ² (distinct) | held | 7.7 | 6.8 ± 3.9 (0.68) | 8.5 ± 4.4 (1.00) | 8.1 ± 4.4 (0.90) | 7.8 ± 4.3 (0.84) | 7.5 ± 3.8 (0.79) |
| tens-in-hundred χ² (distinct) | held | **43.9** | 8.9 ± 4.1 (**<0.001**) | 7.7 ± 3.7 (**<0.001**) | 7.9 ± 3.7 (**<0.001**) | 8.1 ± 3.8 (**<0.001**) | 8.0 ± 3.9 (**<0.001**) |
| max value (log) | held | 6.88 | 6.89 ± 0.37 (0.93) | 6.84 ± 0.34 (0.85) | 6.81 ± 0.34 (0.73) | 7.02 ± 0.35 (0.69) | 7.07 ± 0.32 (0.54) |
| 25th pct value (log) | held | 3.87 | 3.96 ± 0.28 (0.72) | 4.05 ± 0.30 (0.61) | 4.03 ± 0.30 (0.67) | 3.61 ± 0.22 (0.23) | 3.64 ± 0.23 (0.34) |
| **coverage of 1–99** | held | **0.929** | 0.90 ± 0.06 (0.80) | 0.70 ± 0.08 (**<0.001**) | 0.69 ± 0.08 (**<0.001**) | 0.79 ± 0.05 (**0.003**) | 0.77 ± 0.06 (**0.001**) |

| Joint held-out check (calibrated on replicates) | F | G_scan_E | G_scan_N | G_table_E | G_table_N |
|---|---|---|---|---|---|
| Held-out statistics with p < 0.05 (≈ 1 expected by chance) | **1** | 5 | 5 | 7 | 7 |
| All 23: p (sum of z²) / p (smallest p) | 0.011 / <0.001 | 0.001 / <0.001 | 0.002 / <0.001 | 0.001 / <0.001 | 0.001 / <0.001 |
| Post hoc, without the tens χ² that every model fails: p (sum z²) / p (smallest p) | **0.70 / 0.76** | 0.09 / <0.001 | 0.06 / <0.001 | 0.06 / <0.001 | 0.04 / <0.001 |

**Why the genuine encoders fail.** In a book cipher a number is reused only when the same letter is needed near the same place. A B3-level reuse rate (2.35 uses per number) therefore drags along:
- repeated number pairs, because frequent bigrams are re-encoded from the same restart region;
- a few heavily used words, namely key words whose initials are common as letters but rare as initials (e, n, r, l, d…);
- a short reuse gap;
- unused gaps in 1–99, where key words have initials the plaintext rarely needs at that moment.

B3 shows heavy reuse but none of these side effects. A writer inventing numbers produces exactly that, because his reuse is letter-free.

**Rescue attempts (post hoc).**

| Variant | R1 predicted (B3: 2) | P(R1 ≤ 2) | Coverage of 1–99 predicted (B3: 0.93) |
|---|---|---|---|
| Genuine + novelty habit + hundred-mark jumps (*_x) | 27–36 | ≤ 5 × 10⁻⁵ (20,000 replicates) | 0.69–0.83 (p 0.002–0.09) |
| Fitted genuine encoders with a **letter-scrambled plaintext** (no bigram structure, as after a transposition before encoding) | 16–18 | ≤ 5 × 10⁻⁴ (p ≤ 0.001) | 0.71–0.80 (p ≤ 0.005) |
| Extended fabricator F_x | 6.8 | 0.10 | 0.93 (p 0.77) |

- Novelty does not help. The fit still wants B3's reuse level, and novelty works against that: ρ's posterior straddles 0.
- On the fit statistics alone, the extended table encoders fit better than F_x: BF(F_x : genuine_x) = 0.33, best 0.14. The held-out failures are unchanged.

## 7. The two key facts

| | F | G_scan_E | G_scan_N | G_table_E | G_table_N |
|---|---|---|---|---|---|
| P(no run step ≤ 3), posterior predictive (20,000) | 0.085 | 0.100 | 0.104 | 0.058 | 0.062 |
| P(no run step ≤ 3), same posterior with the minimum-step rule off (dmin → 0) | 0.031 | 0.005 | 0.002 | 0 | 0 |
| P(no run step ≤ 3), sub-posterior with dmin = 0 | 0.054 | 0.004 | 0.004 | (too few) | (too few) |
| P(R1 ≤ 2), posterior predictive (20,000) | **0.075** | **0** | **0** | **0** | **0** |
| R1: 1st / 5th / 50th percentile | 1 / 2 / 6 | 12 / 17 / 31 | 15 / 20 / 36 | 12 / 16 / 29 | 13 / 17 / 32 |
| P(R1 ≤ 2 and coverage ≥ 0.929) | 0.025 | 0 | 0 | 0 | 0 |

- **"Rising runs never step ≤ 3"** is matched by every model at 6–10% once it has a minimum-step habit. All posteriors put dmin around 4–8.
  - It is **not impossible under genuine scanning**: a scanner who always skips at least ~4 words produces it as easily as the fabricator.
  - Without such a rule, genuine scanning makes it very unlikely (0.2–0.5%) because common initials (t, a, o, s, w) are packed close together. A fabricator's own step sizes (median ~27, spread σ ≈ 1) still give it about 3% of the time.
  - Tiny steps outside runs (B3: 6) are consistent with every model (p 0.22–0.40).
  - So this fact favors fabrication only if one thinks a genuine encoder would not adopt a minimum-skip rule. **On its own it is weak** (a factor of ~1 with the rule, ~10 without).
- **"Only 2 repeated pairs"** is ordinary for the fabricator (5th percentile 2; p = 0.15). It is far outside every genuine model (5th percentiles 16–20), including the post-hoc rescue variants.
  - This is the observation that separates the hypotheses.
  - Caveat: M7 flagged it after looking at B3, and it is one statistic. It is backed, though, by three other held-out reuse statistics that point the same way (coverage, top-10 share, reuse gap), and those were not singled out beforehand.

## 8. What no model reproduces: hundreds-and-teens

B3's 171 distinct numbers ≥ 100 put 40 in x10–x19 of their hundred, against ~17 expected:
- 111–119, 211–219 and 310–321, each complete;
- partial clusters at 412–417, 611–618, 815–821 and 917.

The tens-in-hundred χ² is 43.9. Every model, pre-registered or extended, predicts 8–10 (p < 0.001).
- B1 part 2 has the same χ² (44.5), with 50% of its residues in x00–x29.
- Genuine B2 shows a weaker version (χ² ≈ 21, crowding into x00–x09).

**Post hoc test** (FIT + tens χ² rejection ABC on the extended prior tables):
- a "jump to a hundred, then move on" habit can produce such crowding, and the fabricator does so far more often than the genuine scanners (prior P(χ² ≥ 44): 5.6% vs 0.3–0.4%; the tables never do);
- but no parameter set matches the clustering *and* the fit statistics together. Accepted simulations sit 5–6 units from B3 on the fit statistics, against ~2.5 for the main posteriors.

This is a real habit of whoever wrote B3 (and B1 part 2) that none of these models captures. Because B2 shows a milder form, it is **not** counted as evidence for either side.

## 9. B1 part 2 (`B1[206:]`, 314 numbers): the same models, refitted

| | F | Best genuine |
|---|---|---|
| FIT-stat BF at ε = 2.5 (vs genuine avg / vs best) | **2.9** [2.5, 3.4] / **2.0** [1.7, 2.4] (rising to 5–8 at ε ≤ 2.25) | — |
| Calibration: B1p2's log₁₀ BF (0.46) vs pseudo-data | inside F's range (median −0.1, 95% +1.6) | above the 95th percentile of every genuine model (−0.17 … −0.61) |
| Fitted step / restart | μ ≈ 150 (vs 27 for B3), q ≈ 0.23 jumps anywhere, R ≈ 110 | scanners: skip m ≈ 42, pk ≈ 0.3 |
| Held-out failures (p < 0.05, of 23) | 5: tens χ², ACF lag 3 (B1p2: −0.14), last-digit χ² (16.0), max value (2906), multiples of 10 among distinct | 4–5: the same first three, plus coverage of 1–99 (scanners) or Q3 serial correlation (tables; these also miss the fitted serial correlation, p 0.01–0.02) |
| R1 (B1p2: 0) | P = 0.46 | 0.10–0.26 |

- The same fabricator, with **much longer steps** and **more random jumps**, fits B1 part 2's fit statistics a little better than the genuine encoders (BF ≈ 2–3).
- B1 part 2 is less well explained by *every* model than B3: three held-out statistics fail for all of them.
  - Its numbers above 1312 (up to 2906) are not reproduced by F's single page length.
  - R1 does not discriminate at this length and reuse level.
- So B1 part 2 is **compatible with the same kind of writer with different settings**, not evidence for it.

## 10. Verdict

1. **On the coarse shape of the sequence (the fit statistics), fabrication and genuine encoding are tied** (BF ≈ 1, range 0.1–2 depending on tolerance and which genuine model). This confirms M3's "inconclusive" with much sharper ABC.
2. **On the finer, pre-registered held-out structure, the fabrication model passes and every genuine encoder fails.** The failures are in how numbers are reused:
   - almost no repeated pairs;
   - near-complete use of 1–99;
   - no heavily favored numbers;
   - long reuse gaps.

   Within the model classes tried, this is strong evidence: the predictive factor from R1 alone is ≥ 500. The genuine encoders could not be rescued by novelty avoidance or by a scrambled plaintext.
3. **B3 is better explained as fabricated**, by a writer who:
   - first scattered numbers over the first ~130;
   - then drifted down a numbered page in steps of ~25–30, with occasional returns to the top;
   - avoided tiny steps, round numbers and immediate reuse;
   - had a hundreds-and-teens habit.
4. **What the models cannot distinguish.**
   - The "no steps ≤ 3" fact (any writer with a minimum skip).
   - The habit change after the first quarter.
   - The low-number concentration.
   - The tens-digit crowding (no model).
   - The formal Bayes factor on the fit statistics.

## Caveats

- **Model class.** "Genuine" means the book-cipher encoders modeled here: forward/backward scanning or table choice from a word-initial key, English or name-list plaintext, and the habits listed.
  - A different genuine scheme could escape the reuse argument, for example homophones assigned by a rule unrelated to letter position in a text, or a nomenclator.
  - So could one that deliberately never repeats a number pair.
  - Such a scheme would also have to reproduce B3's drift.
- **Selection of R1.** R1 was a post-hoc lead in M7. Here it was fixed as held-out before simulation, but its value was known. The concordant statistics (coverage, top-10 share, reuse gap) carry the conclusion if R1 is set aside, though with less force: p ≈ 0.001–0.03 each, and they are correlated.
- **Bayes factors.** ABC Bayes factors depend on the summary statistics and on ε (Robert et al. 2011). The primary BF is reported with its tolerance range and calibration rather than as a single number. The ≥ 500 factor is a conditional predictive quantity and needs the same caution.
- **Synthetic plaintexts and keys.**
  - The names generator is templated.
  - Keys are windows of 31 period books, not a specific 1820s document.
  - A key with an unusual initial-letter profile was not tried.
- **Posterior looseness.** Predictive distributions come from ABC posteriors at ε = 2.5–3.0. They are wider than exact posteriors, which makes the predictive p-values conservative, i.e. favorable to every model.
- **Unexplained structure.** The hundreds-and-teens crowding is not modeled. A model that captured it might change the fit-statistic Bayes factor, but it would not repair the genuine encoders' reuse failures.
