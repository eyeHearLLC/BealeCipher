Status: done (2026-12-04; updated the same day with the real A&M human sequences, §8)

Regenerated 2026-12-10 with the photo-corrected DoI numbering of 2026-12-05 (two letters differ, at words 640 and 680). Only the B1 part 1 model's replicates moved, because its simulator draws its numbers from Beale's numbered Declaration: the model column of the B1 part 1 rows in §4.1, of the B1 part 1 table in §4.3 and of the §8 table. Earlier values: S = +0.23 (p = 0.28) for `B1[:206]` and +0.23 (0.27) for `B1[:207]` against the model; in §8 the model's median S9 was −0.05, with B1 part 1 above 77% of its replicates. Every figure for B3, B1 part 2 and B2, every threshold and every control power is identical to the last digit. No conclusion changes.

# M8.5 Human random-generation battery

Code: `beale/human_random.py`. Numbers: `results/human_random.json`. Cache: `data/derived/human_random/`.

## Bottom line

**Update 2026-12-04 (real human data, §8).** We placed the ciphers against the 835 real human sequences of Angelike & Musch (2024) on the same last-digit indices.
- **Every Beale text sits far closer to the genuine encoders than to people doing a random-digit task.**
  - B3 is above 99.2–99.95% of genuine replicates but at only the 2.9th percentile of people.
  - B1 part 2 is above 99.8–100% of genuine replicates and at the 4.4th percentile of people.
  - B2 is at the 2.2th percentile of people.
- **Their repetition avoidance is weaker than the median person's.** The repeat log-odds are B3 −0.88, B1 part 2 −0.61 and B2 −0.39, against a human median of −1.67; 68–81% of people avoid repeats more strongly.
- **A correction.** The comparison with the A&M model's ε = −0.41 below was misleading: the model's ε is net of its cycling term, which also suppresses repeats.
- **No verdict changes.** The pre-registered verdicts below stand, and the update strengthens the reading that the Beale numbers lack the RNG-task profile.

The pre-registration (§1) was written before anything was computed on B1 part 2 or B3, and its text is unchanged. Later changes are listed, dated, in §1.9, and analyses added afterwards are marked **post hoc**.

- **Pre-registered verdict.**
  - **B1 part 2 (`B1[206:]`) passes.** It shows a human random-generation signature against both genuine benchmarks: composite S = +1.35 against the fitted genuine encoders and +1.59 against B2's resampled encoder. None of 2,000 replicates reached either value (p < 0.0005 each). It also passes with the other boundary, `B1[207:]`.
  - **B3 does not pass.** S = +0.69 against the fitted genuine encoders (p = 0.021). The threshold is p < 0.005 against both benchmarks (family-wise α = 0.01), and B3 also fails at a per-target 0.01. It does exceed B2's resampled encoder (p = 0.001), its own shuffles, the fitted fabrication model F (p = 0.001) and every stretch of B2.
  - **The size checks pass.** Genuine B2 is not flagged (p = 0.036 against its own shuffles, 0.083 against G_B2r), and neither is B1 part 1 (p = 0.23–0.28).
- **One habit carries almost all of it: consecutive numbers almost never share a last digit.**
  - B3: 28 of 617 consecutive pairs share a last digit, against 62 ± 8 in every benchmark, including both fitted model families (0 of 2,000 replicates as low).
  - B1 part 2: 19 against 31–33 ± 5 (p = 0.003–0.013).
  - This is the classic human repetition-avoidance signature. As a repeat log-odds ratio it is ε ≈ −0.85 for B3 and −0.60 for B1 part 2.
  - *Corrected 2026-12-04, §8:* real people's raw repeat log-odds have median −1.67, so all the ciphers avoid repeats less than most people. A&M's ε = −0.41 is a model coefficient net of their cycling term and is not comparable.
- **But genuine B2 shows the same habit**, more weakly: 58 against 77–81 ± 8 (ε ≈ −0.31, p = 0.002–0.015). So does B1 part 1 (14 against 21 ± 4, ε ≈ −0.46).
  - It is a digit habit of whoever wrote all the Beale numbers, and it shows even when he was genuinely encoding. It is therefore **not by itself evidence that B3 or B1 part 2 were made up.**
  - It is one more link tying B2, B1 and B3 to one writer.
- **The rest of the human random-generation profile is absent.**
  - No cycling: coupon score and median repetition gap sit at the genuine values.
  - No counting: adjacency is normal.
  - B3 has no stereotyped digit pairs (RNG index, block entropy normal).
  - The Angelike–Musch three-term model nested into the fabrication model as a separate variant (repetition ε, distance δ, cycling β) does **not** improve held-out fit for either cipher.
  - A repetition-only variant (post hoc) does improve B3's held-out fit, in both directions of the split.
- **Post hoc, without the short-repetition components** (phi2, phi3):
  - B3 is indistinguishable from the fitted genuine encoders (S = 0.19, p = 0.29).
  - B1 part 2 keeps a weaker residual: S = 1.00, p = 0.0045 against the fitted genuine encoders and 0.001 against G_B2r. It comes from last-digit pair structure (RNG index, conditional entropy) and fewer tens = units numbers (Beber–Scacco). This was found after looking and is modest.
- **What a null means here.**
  - The positive control (the fabrication model plus a published-strength human digit layer) is detected 100% of the time, and 93–99.6% at half strength. So a person doing an **RNG-task-style digit layer of published strength is closed for B3**, under the acceptance rule's part C.
  - B3's composite lies between the fabricator without the layer and the half-strength layer.
- **For the fabrication question, this battery does not upgrade "no genuine encoder fits" to "matches how people make up numbers".**
  - The one strong human-like signature in B3 and B1 part 2 is shared by genuine B2.
  - The bunching index restates the known result (letter-free reuse; [overlap]): B3's excess average frequency is 0.29, against 2.19 for the fitted genuine encoders and 0.21 for F.
  - The evidence for fabrication still rests on the reuse statistics of `results/B3_fabrication_model.md`.

## 1. Pre-registration (written 2026-12-04, before any index was computed on B1 part 2 or B3)

### 1.1 Question

Do B1 part 2 (`B1[207:]`, 313 numbers) and B3 (618 numbers) carry the signatures that people leave when they try to produce random numbers, as opposed to the signatures of a genuine encoder looking letters up in a key?

### 1.2 What is already known (so it cannot count as new evidence here)

These statistics have been computed on B3 / B1 part 2 by earlier work and overlap with some indices below. Any index that restates them is marked **[overlap]** and is reported but kept out of the primary test.
- Reuse structure: repeated consecutive pairs (B3: 2), top-10 share, coverage of 1–99, max uses, reuse within 5 and 20 positions, median reuse gap (`results/B3_fabrication_model.md`). These favor fabrication over the modeled genuine encoders.
- Tens-digit crowding into x10–x19 (B3 χ² 43.9; B1 part 2 44.5; B2 ≈ 21 into x00–x09). No model reproduces it.
- Last-digit χ² over distinct numbers (B3 7.7, unremarkable; B1 part 2 16.0) and over tokens (B1 47.4, B2 80.2, B3 38.1; `results/M2_report.md`).
- Multiples of 10 (B3 avoids them: 5.2% of tokens).
- `results/number_maps.md`: a last-digit language-model lift on plain shuffles that vanishes under block shuffles, i.e. the last-digit stream has some fine local order, of unknown kind. B2 shows the same.

No sequential digit-level index of the random-generation literature (phi, repetition gap, coupon, RNG, adjacency, block entropy, window dispersion, conditioned Beber–Scacco pairs) has been computed on any cipher before this file.

### 1.3 Streams

Every index assumes about 10 response alternatives, so each cipher is reduced to streams:

| Stream | Definition | K |
|---|---|---|
| `last` | last digit, x mod 10 | 10 |
| `hund` | hundreds block, min(⌊x/100⌋, 9) (B1 part 2 has 12 numbers ≥ 1000; they go to block 9) | 10 |
| `bins` | equal-occupancy deciles of the sequence's own values (ties kept together) | 10 |
| `raw` | the numbers themselves, where the index is meaningful | — |

**The `last` stream is primary.** It is the only stream where a writer's digit habits can show without being swamped by page drift: the `hund` and `bins` streams follow the drift that the fitted fabrication and genuine models already reproduce (serial correlation 0.62 in B3), so on them the battery mostly re-tests drift. They are reported as secondary and descriptive.

### 1.4 Indices (definitions fixed here)

For a categorical stream s of length N with K alternatives (counts n_v):

| Index | Definition | Towse–Neil component (assignment of the forensic indices is ours) |
|---|---|---|
| `phi2`…`phi7` | repetition at distance d = k − 1 (block size k): r_d = share of i with s_i = s_{i+d}; r₀ = Σ n_v(n_v − 1)/(N(N − 1)) (the rate a shuffle gives); phi_k = 100 (r_d − r₀)/(1 − r₀). Negative = too few repetitions at that distance. **Not RgCalc's exact formula** (Towse & Neil 1998 is paywalled); only signs and z-scores are compared with the literature. | short repetitions (k = 2–3), long repetitions (k = 4–7) |
| `rg_mean`, `rg_median`, `rg_mode` | repetition gap: for each response, the distance to the next occurrence of the same response (Ginsburg & Karpiuk 1994) | long repetitions / cycling |
| `coupon` | mean number of responses needed to see every alternative that occurs in the sequence, restarting after each complete set; N + 1 if no set completes (Ginsburg & Karpiuk 1994) | equality of response usage / cycling |
| `R` | redundancy 100 (1 − H₁ / log₂ K) (order-free) | equality of response usage |
| `rng`, `rng2` | Evans's RNG index at lag 1 and 2: Σ n_ij log n_ij / Σ n_i log n_i over digrams (Evans 1978; corrected denominator per Towse's RgCalc page) | prepotent associates |
| `H2`, `H3`, `cH1`, `cH2` | plug-in block entropies (bits) of overlapping 2- and 3-blocks; conditional entropies H₂ − H₁ and H₃ − H₂ | prepotent associates |
| `tpi` | turning-point index 100 · TP / (2(N − 2)/3), strict local maxima and minima | prepotent associates |
| `adj`, `adj_up`, `adj_down` | adjacency: % of consecutive pairs with s_{i+1} − s_i = ±1 (no wrap-around) | prepotent associates |
| `runs` | variance of the lengths of ascending runs | prepotent associates |
| `disp20` (also `disp10`, `disp50`) | window dispersion: mean over alternatives of the variance (ddof 1) of their counts in non-overlapping windows of 20, divided by 20 p_v(1 − p_v). Below the shuffle value = **underdispersion** (local balancing; Wagenaar 1972; the "too similar" logic of Simonsohn 2013 and Carlisle 2017) | equality of response usage (local) |

On the raw numbers (numbers ≥ 10 for the digit-pair tests):

| Index | Definition |
|---|---|
| `bs_rep`, `bs_adj`, `bs_dist` | Beber–Scacco last-two-digit pairs (tens t, units u): share repeated (t = u), adjacent (\|t − u\| = 1), distant (\|t − u\| ≥ 2), each **minus its expectation conditioned on the tens digit**, i.e. under random re-pairing of the units digits with the observed tens digits: E[rep] = Σ_t m_t n_t / N², E[adj] = Σ_t m_t (n_{t−1} + n_{t+1}) / N² (m = tens counts, n = units counts). This removes the known x10–x19 crowding. Tokens are primary, distinct numbers secondary. |
| `ld_chi2` | last-digit χ² against uniform, tokens **[overlap]** |
| `af`, `af_excess` | Data Colada's average frequency Σ f_v² / Σ f_v over raw values, and its excess over the expectation when last digits are shuffled across numbers: E = 1 + q Σ_g m_g(m_g − 1)/N with m_g the counts of ⌊x/10⌋ and q = Σ_d n_d(n_d − 1)/(N(N − 1)) **[overlap with top-10 share / max uses]** |
| raw `phi2`–`phi7`, `rg_*` | exact-number repetition at lags 1–6 and exact reuse gaps **[overlap]** |
| raw `adj`, `tpi`, `runs` | ±1 steps between consecutive numbers, turning points and ascending-run variance of the numbers themselves |

### 1.5 Benchmarks

| Benchmark | What it is | Used for |
|---|---|---|
| **Own shuffles** | 2,000 random orderings of each cipher | z of every order-dependent index |
| **B2** | genuine; whole (763) and all contiguous windows of the target length | the empirical genuine encoder |
| **G_B2r** (simulated genuine) | B2's encoder resampled: English plaintext (random windows of the 31-book period corpus), each letter replaced by a number drawn from the numbers B2 used for that letter, with B2's frequencies (letters absent from B2, q and z, from the DoI words with that initial) | genuine encoder with this author's habits, no drift |
| **G_post** (simulated genuine) | posterior-predictive replicates of the four fitted genuine models of `beale/b3_fabrication_model.py` (G_scan_E, G_scan_N, G_table_E, G_table_N; 500 each), refitted to B3, or to B1 part 2, by the existing ABC | genuine encoders that match each cipher's drift and reuse level |
| **F_post** | posterior-predictive replicates of the fitted fabrication model F (2,000) | the "eye drifting down a page" fabricator, which has no digit-level habits |
| **B1 part 1 model** | `beale/b1_fabrication_model.simulate` at its fitted parameters | the known-fabricated part of B1 (alphabet walks through B2's table) |
| **Human RNG model, K = 10** | the Angelike & Musch (2025) three-parameter model (repetition ε, distance δ, log-gap cycling β), simulated with their published group means and SDs, at the targets' lengths, as a pure digit stream | where a person doing a random-digit task would fall at this length |
| **Published human norms** | Angelike & Musch (2024, 2025): N = 830, digits 1–9 on a 3 × 3 grid, 200 responses at one per 1.5 s; Beber & Scacco (2012); Data Colada 77 | direction and size of human effects (comparability: §4) |

### 1.6 Predictions

H = a person invented the numbers and his digit habits show in them; G = a genuine encoder looked letters up in a key. Directions for the `last` stream are relative to the genuine benchmarks (B2, G_B2r, G_post), which should sit near their own shuffles on these indices.

| Index (`last` stream) | If H (person made it up) | If G (genuine) | Basis | In primary composite (sign) |
|---|---|---|---|---|
| phi2, phi3, phi4 | **negative** (repetition avoidance at short distances) | ≈ shuffle (exact reuse can push slightly positive) | A&M 2025 phi(4) human −3.86 vs permuted −0.28; Wagenaar 1972 | yes (−) |
| phi5–phi7 | negative or ≈ 0 | ≈ shuffle | | no |
| rg_median | **higher** (cycling) | ≈ shuffle | A&M 2024 best discriminators: median RG 0.94 | yes (+) |
| rg_mean, rg_mode | higher | ≈ shuffle | A&M 2025 mean RG 8.86 vs 8.62 | no |
| coupon | **lower** (every digit used before repeating) | ≈ shuffle | A&M 2025 16.0 vs 25.5; Ginsburg & Karpiuk 1994 | yes (−) |
| adj | **higher** (counting, adjacent preference) | ≈ shuffle | Beber & Scacco 2012; weak in A&M 2024 (≤ 0.59) | yes (+) |
| rng | **higher** (stereotyped pairs) | ≈ shuffle | Evans 1978; Towse & Neil 1998 | yes (+) |
| H3 | **lower** | ≈ shuffle | A&M 2025 7.12 vs 7.37 | yes (−) |
| disp20 | **lower** (underdispersed: local balancing) | ≈ shuffle (≈ 1) | Wagenaar 1972 | yes (−) |
| R | lower or ≈ (equal usage) | ≈ (last digits near uniform) | A&M 2024 (only first 20 responses) | no (order-free) |
| tpi, runs | no direction | ≈ shuffle | A&M 2024: near chance | no |
| rng2, H2, cH1, cH2 | rng2 higher; entropies lower | ≈ shuffle | | no |
| bs_rep (conditioned, tokens) | **lower** | ≈ 0 | Beber & Scacco 2012 | yes (−) |
| bs_adj (conditioned, tokens) | **higher** | ≈ 0 | Beber & Scacco 2012 | yes (+) |
| bs_dist | lower | ≈ 0 | Beber & Scacco 2012 | no (= −rep − adj) |
| af_excess (raw) | competing: lower than G (equal usage, RNG literature) vs higher than smooth data (Data Colada); in a book cipher G bunches through letter frequencies, so **H lower than G** | high (letter-frequency bunching) | | no **[overlap]** |
| `hund`, `bins` streams | same signs as above, weakly | drift-dominated, like F | | no |

Expectations for the benchmarks themselves:
- **B2** (genuine): no human signature; every primary index within its own shuffle range and within G_B2r.
- **B1 part 1** (fabricated, but by walking B2's letter table): no digit-level human signature expected. Being fabricated does not by itself imply RNG-task habits.
- **F_post**: ≈ genuine on the `last` stream (it has no digit habits), except where its letter-free reuse differs.

### 1.7 Primary test and decision rule

- **Composite.** S = mean over the 11 primary indices of sign_j · z_j, where z_j standardizes the index against a benchmark's replicate distribution (its mean and sd) and sign_j is the human direction in the table. Large S = human-like.
- **Calibration.** For each target and each genuine benchmark B (G_post for that target, and G_B2r), the one-sided p is the share of B's own replicates whose S (standardized the same way) is ≥ the cipher's S.
- **Threshold.** α = 0.01 family-wise over the two targets: a target **shows a human random-generation signature** if p < 0.005 against **both** G_post and G_B2r. Otherwise it **does not show one**. Individual indices are reported with two-sided p as description only; they are not claims.
- **Positive control (power).** F_post replicates with a human digit layer: each number's last digit is redrawn from the Angelike & Musch model given the previous last digits (ε, δ, β at their published group means, distance |a − b|/3 on the digit line), keeping ⌊x/10⌋. Power = share of these replicates passing the threshold against G_post. Also reported at half strength, and for F_post without the layer (false-positive rate of the fabrication model alone).
- **Reading a null** (acceptance rule, part C): if a target does not show the signature, "a human digit-RNG layer of published strength" is **closed** if power ≥ 80%, **evidence against** at 50–80%, **too weak to decide** below 50%. A null does **not** mean the numbers are genuine: fabricators are irregular in some respects and not others (Hartgerink et al.), and the page-drift fabricator already explains B3 without digit habits.
- **Size check.** B2 must not pass the threshold (against G_B2r and against its own shuffles); B1 part 1 is reported against its own fabrication model and G_B2r.

### 1.8 Optional nested model

F_h(λ) = F_post plus the human digit layer with (ε, δ, β) = λ × (−0.41, −0.32, 0.77), λ ∈ {0, 0.25, 0.5, 1, 1.5, 2}; λ = 0 is F. Fit λ on one half of the cipher by Gaussian synthetic likelihood (Wood 2010) of the 11 primary indices computed on that half (replicates simulated at full length, then split), and score the other half: held-out gain = log SL(λ̂) − log SL(0), both directions. The terms "improve held-out fit" only if the gain is positive in both directions and above the 95th percentile of the same gain computed on 200 F_post pseudo-data replicates (λ = 0 truth).

### 1.9 Changes after the pre-registration (dated; none was result-driven except where marked)

1. **B1 boundary (2026-12-04, coordinator's project convention, received after the first full run).** B1 part 1 is `B1[:206]` and part 2 is `B1[206:]` (314 numbers), as in M7 and `results/B3_fabrication_model.md`. The pre-registration used the `b1_two_part` change point (`B1[:207]` / `B1[207:]`). Both are reported (`B1p1`, `B1p2` and `*_207`), and every verdict is the same under both.
2. **α.** The pre-registration already used family-wise α = 0.01 (0.005 per target, Bonferroni over 2 targets), which is the acceptance rule's level. Per-target 0.01 is reported as well; it changes no verdict.
3. **Positive-control layer (fixed while running the nested model, before its results were interpreted).**
   - The first implementation redrew every last digit. That does not nest F at λ = 0, because redrawing also breaks F's exact number reuse.
   - It was replaced by a rejection version: the proposed digit is kept with probability w(d)/max w, otherwise it is redrawn from w. With uniform proposals this is exactly the A&M softmax, and at λ = 0 it leaves F unchanged.
   - The composite verdicts do not use the layer. Power moved by at most 1 point (B3 half strength 98.6 → 99.6%).
4. **Post hoc analyses (§4.4–4.6):**
   - the step-level decomposition of the phi2 component;
   - the composite without the short-repetition components;
   - a repetition-only nested variant on a wider λ grid;
   - the composite S of B2's own windows.
5. **Coordinator decisions (2026-12-04).**
   - Ledger wording for B1 part 2: "passes pre-registered test; main component shared by genuine B2; not evidence of fabrication".
   - The shared last-digit habit (§4.4) is logged as a **post-hoc, exploratory "one writer" link** across B1, B2 and B3. It was not pre-registered.
   - The changes in items 1–4 are accepted as documented.
   - The OSF download (§7) awaits approval.

## 2. Method

- **Targets.** From `stats.load_ciphers()`: B2 (763), B1 part 1 (`B1[:206]`), B1 part 2 (`B1[206:]`, 314) and B3 (618). The boundary checks are `B1[:207]` and `B1[207:]`, the change point of `results/B1_two_part.json`, which the pre-registration first used (§1.9).
- **Indices.** 25 indices on each of the three categorical streams plus 20 on the raw numbers (95 per sequence), exactly as defined in §1.4, implemented in numba in `beale/human_random.py` (`seq_indices`).
- **Replicates.** 2,000 per benchmark per target: own shuffles; G_B2r; for B3 and B1 part 2, G_post (500 from each of the four fitted genuine models) and F_post; for B1 part 1, its fitted fabrication model; the A&M human model at K = 10 (individual parameters drawn from the published group means and SDs); B2's contiguous windows of each target's length (146 for B3, 450 for B1 part 2, 558 for B1 part 1).
- **Posteriors.** G_post and F_post reuse `beale/b3_fabrication_model.py` unchanged: its cached prior tables and importance-sampling draws, the same ABC distance on its 10 FIT statistics, the same acceptance (ε = 2.5, widened until ESS ≥ 100), resampled by weight. For B1 part 2 the models were fitted on `B1[206:]` (314 numbers) and replicates are simulated at 314. For the `B1[207:]` check, the first number is dropped.
- **Per-index reporting.** Observed value; z against own shuffles; for each benchmark, mean, sd, 5–95% range, percentile and two-sided p. These are descriptive.
- **Primary test.** The composite S of §1.7, calibrated within each benchmark.
- **Positive control.** F_post replicates with the A&M digit layer (`human_layer`). Let w(d) = exp(ε·[d = previous last digit] + δ·|d − previous|/3 + β·log gap_d).
  - Each number keeps its last digit with probability w(d)/max w; otherwise the digit is redrawn from w, keeping ⌊x/10⌋ (§1.9 item 3).
  - Three strengths are run: full (group means), half, and individual parameters.

## 3. Benchmarks and validation

**Implementations against published values** (A&M 2025, 1–9 on a 3 × 3 keypad, 200 responses; our code with K = 9 and the keypad distance):

| | coupon | mean repetition gap | block entropy (3) |
|---|---|---|---|
| Published, permuted human sequences | 25.47 | 8.62 | 7.37 |
| Ours, iid uniform 1–9 (830 × 200) | 25.57 | 8.621 | 7.373 |
| Published, A&M three-parameter model | 15.36 | 8.83 | 7.27 |
| Ours, same model at the group means (softmax choice rule) | 15.56 | 8.834 | 7.33 |
| Ours, same model with individual parameters drawn from the group SDs | 18.07 | 8.75 | 7.22 |
| Published, human data | 16.00 | 8.86 | 7.12 |

So coupon, repetition gap and block entropy match the published implementation, and the softmax reading of the A&M model reproduces their model's values at the group means. (Drawing individual parameters from the reported group SDs gives a weaker average effect than their fitted individuals; the human-model benchmark below uses the individual draws, which makes it conservative, i.e. less human-like.)

Effect of the A&M model in our units (difference from iid uniform in iid-sd units, 200 responses, K = 9, individual parameters): phi2 −1.0, phi3 −1.5, phi4 −1.7, median gap +2.6, coupon −1.9, adjacency +1.0, RNG +3.4, H3 −3.2, window dispersion −2.2. For comparison, A&M (2024) report classification accuracies on the real human data of 0.96 (phi, block 4), 0.94 (median gap) and 0.92 (coupon), i.e. separations of roughly d ≈ 3.5, 3.1 and 2.8; our phi formula is less sensitive than RgCalc's, so its d is smaller. If the habits are stationary, z grows with √n: at B3's length these become about 1.76 times larger, at B1 part 2's about 1.25 times.

**Posterior reconstruction.** The G_post and F_post replicates reproduce the published posteriors and posterior-predictive means of `results/B3_fabrication_model.md`. Examples:
- F on B3: p_r1 0.690 vs 0.691, μ 27.5 vs 27.4, dmin 6 vs 6; R1 7.14 vs 7.03, coverage 0.896 vs 0.897.
- G_scan_E on B3: R1 31.8 vs 31.3.
- F on B1 part 2: μ 147 vs 147.

Acceptance tolerances were ε = 2.5 (F) and 2.5–2.75 (genuine models), with effective sample size ≥ 100 (`posterior_reconstruction` in the JSON).

**Size of the composite on genuine data.**
- B2 scores S = +0.61 against its own shuffles (p = 0.036) and +0.49 against G_B2r (p = 0.083). It is not flagged, but it leans human-ward because of the same last-digit habit (§4.4).
- B2's own windows, scored against the same benchmarks:
  - at 618 numbers: S 0.21–0.81 (5–95%), max 0.86, against G_B2r; max 0.46 against B3's G_post;
  - at 314 numbers: max 0.74 against G_B2r and 0.64 against B1 part 2's G_post.
- Overlapping windows are not independent, so these are ranges, not nulls.

## 4. Results

p-values are from 2,000 replicates; "< 0.0005" means none of the 2,000 reached the observed value.

### 4.1 Primary composite (pre-registered)

| Target | n | S vs own shuffles (p) | S vs **G_post** (p) | S vs **G_B2r** (p) | S vs F_post (p) | Verdict (p < 0.005 vs both genuine benchmarks) |
|---|---|---|---|---|---|---|
| **B3** | 618 | +1.31 (< 0.0005) | **+0.69 (0.021)** | +1.27 (0.001) | +1.03 (0.001) | **not passed** (also not at per-target 0.01) |
| **B1 part 2**, `B1[206:]` | 314 | +1.15 (< 0.0005) | **+1.35 (< 0.0005)** | **+1.59 (< 0.0005)** | +1.49 (< 0.0005) | **passed** |
| B1 part 2, `B1[207:]` (boundary check) | 313 | +1.26 (< 0.0005) | +1.44 (< 0.0005) | +1.65 (< 0.0005) | +1.57 (< 0.0005) | passed |
| B2 (genuine; size check) | 763 | +0.61 (0.036) | — | +0.49 (0.083) | — | not flagged |
| B1 part 1, `B1[:206]` | 206 | +0.27 (0.23) | — | +0.21 (0.28) | B1 part 1 model +0.22 (0.28) | not flagged |
| B1 part 1, `B1[:207]` | 207 | +0.24 (0.25) | — | +0.23 (0.26) | +0.22 (0.27) | not flagged |

**Thresholds on S.**
- B3: at p 0.005 / 0.01, 0.86 / 0.80 against G_post and 0.90 / 0.80 against G_B2r.
- B1 part 2: 0.97 / 0.91 against G_post and 0.86 / 0.80 against G_B2r.

**Each genuine sub-model separately** (500 replicates each):
- B3: p = 0.018 (G_scan_E), 0.022 (G_scan_N), 0.030 (G_table_E), 0.022 (G_table_N).
- B1 part 2: p ≤ 0.002 (none of 500) for each.

**Components** (z against the benchmark, sign as measured; the human direction is in §1.6):

| Component | B3 vs G_post | B3 vs G_B2r | B1 part 2 vs G_post | B1 part 2 vs G_B2r | B2 vs G_B2r |
|---|---|---|---|---|---|
| phi2 (−) | **−3.98** | **−4.67** | **−2.73** | **−2.70** | **−2.93** |
| phi3 (−) | −1.87 | −2.06 | **−3.13** | **−3.00** | −1.32 |
| phi4 (−) | +1.67 | +1.42 | −0.84 | −0.86 | +1.01 |
| median repetition gap (+) | +0.30 | +0.97 | +0.36 | +1.16 | +0.87 |
| coupon (−) | −0.01 | −0.76 | +1.95 | −0.01 | +0.78 |
| adjacency (+) | +0.02 | +0.47 | +0.68 | +0.76 | +2.14 |
| RNG index (+) | +0.89 | +0.04 | **+3.25** | +0.91 | +0.30 |
| block entropy H3 (−) | −0.23 | +0.63 | −1.74 | −0.20 | +0.89 |
| window dispersion, w = 20 (−) | −1.70 | −2.56 | −1.46 | −1.62 | −0.12 |
| Beber–Scacco repeated (−) | +0.21 | +0.03 | −1.60 | −2.12 | −0.04 |
| Beber–Scacco adjacent (+) | +0.47 | +4.48 | +1.05 | +4.17 | +0.40 |

B1 part 2 is `B1[206:]`. With `B1[207:]` every component is within 0.1, except window dispersion (−2.23 / −2.35), which depends on where the windows of 20 start.

Against G_B2r, the Beber–Scacco adjacency z is large for B3 and B1 part 2. That is because numbers drawn from B2's own DoI homophones have unusually few adjacent tens/units pairs (G_B2r −5.3 pp, B2 itself −4.8 pp). It is a property of B2's table, not of B3. Against G_post the same index is unremarkable.

### 4.2 Positive control and power

| Replicates scored against the same thresholds | B3 | B1 part 2 |
|---|---|---|
| F_post alone (fabricator without digit habits): share flagged | 0.0% | 0.15% |
| F_post + A&M layer at half strength | 99.6% | 93.3% |
| F_post + A&M layer at full strength (group means) | 100% | 100% |
| F_post + A&M layer, individual parameters (group means ± SDs) | 88.5% | 87.8% |
| S vs G_post: F_post alone, median [5–95%] | −0.27 [−0.77, 0.22] | −0.07 [−0.70, 0.53] |
| S vs G_post: half-strength layer | 1.47 [1.05, 1.90] | 1.41 [0.93, 1.94] |
| S vs G_post: full-strength layer | 2.72 [2.38, 3.08] | 2.44 [2.00, 2.91] |
| **Cipher** | **0.69** | **1.35** |

- **B3.** Power ≥ 80% at both full and half strength. Under acceptance rule part C, "an RNG-task digit layer of published strength" is **closed** for B3 (coverage: last digits of B3, under the benchmark classes listed). B3 sits above the fabricator without a layer (above its 95th percentile) and below the half-strength layer (below its 5th percentile).
- **B1 part 2.** It sits at the median of the half-strength layer.

### 4.3 Per-index results

These are descriptive; only §4.1 is a test. For B2 windows only the 5–95% range is shown, because overlapping windows are not independent. For order-free indices the shuffle null is degenerate. The `*_207` boundary versions are in the JSON (`battery.targets.B1p1_207`, `B1p2_207`) and agree to within sampling noise.

##### B3 (n = 618)

| index | human sign | observed | z vs own shuffles | G_post: mean (p) | G_B2r: mean (p) | F_post: mean (p) | human model K10: mean | B2 windows: 5–95% |
|---|---|---|---|---|---|---|---|---|
| last.phi2 | − | -6.63 | -4.9 | -0.571 (0.000) | -0.0402 (0.000) | -0.117 (0.000) | -4.02 | -4.43 – -2.99 |
| last.phi3 | − | -3.17 | -2.3 | -0.591 (0.068) | -0.303 (0.031) | -0.0935 (0.020) | -4.19 | -2.55 – -1.61 |
| last.phi4 | − | 1.93 | +1.4 | -0.438 (0.103) | -0.0739 (0.153) | -0.173 (0.126) | -4.32 | -0.579 – 1.15 |
| last.rg_median | + | 7 | +0.5 | 6.89 (1.000) | 6.52 (1.000) | 6.91 (1.000) | 8.59 | 7 – 7 |
| last.coupon | − | 34 | +0.4 | 34.1 (0.687) | 38.5 (0.440) | 34.1 (0.717) | 20.4 | 40.7 – 48.3 |
| last.adj | + | 19 | +0.1 | 18.9 (1.000) | 18.2 (0.659) | 19 (1.000) | 23.8 | 20.9 – 22.9 |
| last.rng | + | 0.481 | +4.3 | 0.474 (0.373) | 0.481 (0.955) | 0.468 (0.066) | 0.496 | 0.478 – 0.488 |
| last.H3 | − | 8.61 | -1.4 | 8.63 (0.758) | 8.58 (0.547) | 8.68 (0.189) | 8.45 | 8.58 – 8.64 |
| last.disp20 | − | 0.777 | -2.7 | 0.918 (0.071) | 0.996 (0.006) | 0.973 (0.019) | 0.612 | 0.916 – 1.09 |
| raw.bs_rep | − | 0.544 | (order-free) | 0.0505 (0.795) | 0.501 (0.971) | 0.0253 (0.694) | — | 0.466 – 1.15 |
| raw.bs_adj | + | 1.22 | (order-free) | -0.159 (0.619) | -5.3 (0.000) | -0.0121 (0.478) | — | -5.05 – -3.84 |
| last.phi5 | − | -2.96 | -2.2 | -0.37 (0.054) | 0.0218 (0.030) | -0.142 (0.027) | -3.43 | -3.26 – -2.21 |
| last.rg_mean | + | 9.77 | -1.0 | 9.83 (0.318) | 9.81 (0.561) | 9.83 (0.353) | 9.91 | 9.77 – 9.9 |
| last.rg_mode | + | 3 | +2.4 | 1.5 (0.225) | 1.33 (0.128) | 1.45 (0.180) | 5.47 | 3 – 3 |
| last.R | − | 1.38 | (order-free) | 1.74 (0.779) | 2.61 (0.023) | 1.16 (0.622) | 0.362 | 2.12 – 3.02 |
| last.tpi | · | 96.7 | +3.6 | 85.3 (0.001) | 83.9 (0.000) | 85.1 (0.000) | 86.4 | 88.1 – 89.1 |
| last.runs | · | 0.686 | +0.4 | 0.674 (0.791) | 0.667 (0.720) | 0.671 (0.777) | 0.884 | 0.74 – 0.768 |
| last.rng2 | + | 0.469 | -0.2 | 0.473 (0.675) | 0.481 (0.027) | 0.468 (0.719) | 0.472 | 0.473 – 0.482 |
| last.cH1 | − | 3.11 | -4.3 | 3.16 (0.183) | 3.13 (0.384) | 3.18 (0.016) | 3 | 3.1 – 3.14 |
| last.disp10 | − | 0.771 | -4.1 | 0.959 (0.002) | 0.994 (0.000) | 0.988 (0.000) | 0.702 | 0.896 – 0.98 |
| last.disp50 | − | 0.768 | -1.6 | 0.883 (0.379) | 0.997 (0.083) | 0.966 (0.161) | 0.563 | 0.922 – 1.26 |
| raw.bs_dist | − | -1.76 | (order-free) | 0.109 (0.586) | 4.8 (0.000) | -0.0132 (0.370) | — | 2.83 – 4.6 |
| raw.bs_rep_distinct | − | -1.86 | (order-free) | -0.0142 (0.228) | 0.792 (0.018) | -0.0247 (0.116) | — | 0.775 – 1.7 |
| raw.bs_adj_distinct | + | 0.529 | (order-free) | -0.0285 (0.775) | -3.97 (0.000) | 0.0161 (0.720) | — | -4.92 – -3.82 |
| raw.ld_chi2 [overlap] | · | 38.1 | (order-free) | 46.4 (0.778) | 71.9 (0.026) | 28.4 (0.454) | — | 59.9 – 85 |
| raw.af [overlap] | · | 3.88 | (order-free) | 5.47 (0.017) | 6.61 (0.000) | 3.68 (0.635) | — | 5.96 – 6.34 |
| raw.af_excess [overlap] | − | 0.294 | (order-free) | 2.19 (0.000) | 2.68 (0.000) | 0.212 (0.640) | — | 2.15 – 2.43 |


##### B1 part 2 (`B1[206:]`) (n = 314)

| index | human sign | observed | z vs own shuffles | G_post: mean (p) | G_B2r: mean (p) | F_post: mean (p) | human model K10: mean | B2 windows: 5–95% |
|---|---|---|---|---|---|---|---|---|
| last.phi2 | − | -5.41 | -2.7 | -0.185 (0.001) | 0.0162 (0.005) | -0.0747 (0.002) | -3.91 | -5.5 – -2.67 |
| last.phi3 | − | -6.1 | -3.1 | -0.182 (0.001) | -0.242 (0.001) | -0.0206 (0.000) | -4.04 | -4.68 – 0.53 |
| last.phi4 | − | -1.75 | -0.9 | -0.161 (0.385) | -0.0597 (0.378) | 0.0381 (0.351) | -4.26 | -1.11 – 1.48 |
| last.rg_median | + | 7 | +1.1 | 6.83 (1.000) | 6.42 (0.796) | 6.85 (1.000) | 8.51 | 6 – 7 |
| last.coupon | − | 38.4 | +0.9 | 30.3 (0.090) | 38.6 (0.784) | 30.1 (0.067) | 20.4 | 30.1 – 84.5 |
| last.adj | + | 19.8 | +1.3 | 18.3 (0.550) | 18.1 (0.467) | 18.3 (0.537) | 23.8 | 20.1 – 23.3 |
| last.rng | + | 0.415 | +2.3 | 0.386 (0.002) | 0.405 (0.363) | 0.383 (0.000) | 0.419 | 0.387 – 0.43 |
| last.H3 | − | 7.89 | -0.7 | 7.97 (0.094) | 7.9 (0.807) | 7.98 (0.050) | 7.82 | 7.91 – 7.97 |
| last.disp20 | − | 0.804 | -1.6 | 0.981 (0.127) | 0.998 (0.093) | 0.998 (0.096) | 0.623 | 0.827 – 1.13 |
| raw.bs_rep | − | -3.5 | (order-free) | -0.0888 (0.083) | 0.517 (0.031) | -0.0246 (0.051) | — | -0.94 – 3.14 |
| raw.bs_adj | + | 2.92 | (order-free) | -0.028 (0.275) | -5.26 (0.001) | 0.0708 (0.251) | — | -6.65 – -2.92 |
| last.phi5 | − | -1.36 | -0.7 | -0.0739 (0.511) | -0.0369 (0.506) | -0.0554 (0.508) | -3.32 | -4.34 – -1.55 |
| last.rg_mean | + | 9.27 | -3.1 | 9.69 (0.004) | 9.61 (0.057) | 9.69 (0.004) | 9.82 | 9.3 – 9.77 |
| last.rg_mode | + | 7 | +6.4 | 1.7 (0.002) | 1.52 (0.000) | 1.68 (0.004) | 5.45 | 2 – 5 |
| last.R | − | 2.55 | (order-free) | 1.12 (0.042) | 2.94 (0.665) | 0.907 (0.005) | 0.527 | 0.945 – 4.99 |
| last.tpi | · | 90.4 | +1.3 | 85.4 (0.277) | 83.8 (0.181) | 85.5 (0.276) | 86.5 | 86.1 – 92.3 |
| last.runs | · | 0.757 | +1.3 | 0.667 (0.291) | 0.663 (0.268) | 0.666 (0.281) | 0.875 | 0.678 – 0.816 |
| last.rng2 | + | 0.404 | +0.6 | 0.385 (0.045) | 0.404 (0.975) | 0.382 (0.016) | 0.392 | 0.378 – 0.427 |
| last.cH1 | − | 2.96 | -2.3 | 3.07 (0.003) | 3.01 (0.175) | 3.08 (0.001) | 2.9 | 2.92 – 3.07 |
| last.disp10 | − | 0.768 | -3.0 | 0.993 (0.001) | 0.999 (0.000) | 1 (0.000) | 0.708 | 0.857 – 0.998 |
| last.disp50 | − | 0.859 | -0.7 | 0.96 (0.634) | 0.998 (0.517) | 1 (0.493) | 0.564 | 0.819 – 1.33 |
| raw.bs_dist | − | 0.577 | (order-free) | 0.117 (0.885) | 4.75 (0.089) | -0.0463 (0.849) | — | 1.55 – 5.05 |
| raw.bs_rep_distinct | − | -3.72 | (order-free) | -0.0738 (0.026) | 0.404 (0.007) | -0.0324 (0.024) | — | -1.3 – 3.48 |
| raw.bs_adj_distinct | + | 2.67 | (order-free) | -0.0283 (0.232) | -4.05 (0.000) | 0.0673 (0.237) | — | -6.3 – -2.55 |
| raw.ld_chi2 [overlap] | · | 36.8 | (order-free) | 16 (0.040) | 41.1 (0.780) | 12.9 (0.005) | — | 13.5 – 69.2 |
| raw.af [overlap] | · | 2.06 | (order-free) | 2.26 (0.616) | 3.85 (0.000) | 2.09 (1.000) | — | 3.11 – 4.06 |
| raw.af_excess [overlap] | − | 0.0596 | (order-free) | 0.582 (0.000) | 1.36 (0.000) | 0.249 (0.296) | — | 0.829 – 1.38 |


##### B2 (genuine) (n = 763)

| index | human sign | observed | z vs own shuffles | G_B2r: mean (p) | human model K10: mean | B2 windows: 5–95% |
|---|---|---|---|---|---|---|
| last.phi2 | − | -3.73 | -3.0 | -0.00684 (0.003) | -4.01 | — |
| last.phi3 | − | -1.95 | -1.6 | -0.303 (0.192) | -4.23 | — |
| last.phi4 | − | 1.17 | +0.9 | -0.101 (0.305) | -4.31 | — |
| last.rg_median | + | 7 | +0.8 | 6.57 (1.000) | 8.57 | — |
| last.coupon | − | 42.5 | +1.5 | 38.4 (0.360) | 20.6 | — |
| last.adj | + | 21.3 | +2.6 | 18.2 (0.040) | 23.8 | — |
| last.rng | + | 0.504 | +1.7 | 0.502 (0.760) | 0.517 | — |
| last.H3 | − | 8.8 | +0.7 | 8.76 (0.400) | 8.61 | — |
| last.disp20 | − | 0.985 | -0.2 | 0.994 (0.922) | 0.615 | — |
| raw.bs_rep | − | 0.515 | (order-free) | 0.573 (0.946) | — | — |
| raw.bs_adj | + | -4.83 | (order-free) | -5.35 (0.673) | — | — |
| last.phi5 | − | -2.81 | -2.3 | -0.0161 (0.022) | -3.42 | — |
| last.rg_mean | + | 9.79 | -0.9 | 9.84 (0.402) | 9.92 | — |
| last.rg_mode | + | 3 | +3.0 | 1.27 (0.089) | 5.47 | — |
| last.R | − | 2.35 | (order-free) | 2.56 (0.727) | 0.327 | — |
| last.tpi | · | 88.7 | +1.5 | 83.9 (0.118) | 86.4 | — |
| last.runs | · | 0.744 | +1.7 | 0.667 (0.151) | 0.883 | — |
| last.rng2 | + | 0.498 | -0.9 | 0.502 (0.417) | 0.494 | — |
| last.cH1 | − | 3.14 | -1.7 | 3.15 (0.583) | 3.03 | — |
| last.disp10 | − | 0.9 | -1.9 | 0.996 (0.052) | 0.703 | — |
| last.disp50 | − | 1.18 | +1.4 | 0.997 (0.158) | 0.566 | — |
| raw.bs_dist | − | 4.32 | (order-free) | 4.77 (0.779) | — | — |
| raw.bs_rep_distinct | − | 1.41 | (order-free) | 0.947 (0.671) | — | — |
| raw.bs_adj_distinct | + | -4.04 | (order-free) | -3.95 (0.898) | — | — |
| raw.ld_chi2 [overlap] | · | 80.2 | (order-free) | 87.1 (0.772) | — | — |
| raw.af [overlap] | · | 7.24 | (order-free) | 7.94 (0.034) | — | — |
| raw.af_excess [overlap] | − | 2.78 | (order-free) | 3.33 (0.093) | — | — |


##### B1 part 1 (`B1[:206]`) (n = 206)

| index | human sign | observed | z vs own shuffles | G_B2r: mean (p) | B1p1_model: mean (p) | human model K10: mean | B2 windows: 5–95% |
|---|---|---|---|---|---|---|---|
| last.phi2 | − | -4.31 | -1.8 | -0.0382 (0.072) | 0.532 (0.046) | -3.76 | -5.6 – -1.45 |
| last.phi3 | − | -2.08 | -0.9 | -0.301 (0.468) | -0.000513 (0.405) | -3.85 | -5.47 – 0.378 |
| last.phi4 | − | 5.14 | +2.1 | -0.0868 (0.042) | -0.027 (0.033) | -4.03 | -1.79 – 1.61 |
| last.rg_median | + | 6 | -0.8 | 6.33 (1.000) | 6.66 (0.700) | 8.42 | 6 – 7 |
| last.coupon | − | 34.8 | +0.3 | 38.1 (0.940) | 30.8 (0.346) | 20.4 | 28.7 – 96.6 |
| last.adj | + | 18.5 | +0.6 | 18.1 (0.917) | 18.2 (0.967) | 23.8 | 20 – 24.4 |
| last.rng | + | 0.366 | +2.2 | 0.354 (0.451) | 0.332 (0.013) | 0.367 | 0.33 – 0.388 |
| last.H3 | − | 7.36 | -1.7 | 7.41 (0.359) | 7.47 (0.046) | 7.35 | 7.37 – 7.5 |
| last.disp20 | − | 1.15 | +0.9 | 1 (0.311) | 1.02 (0.394) | 0.623 | 0.771 – 1.18 |
| raw.bs_rep | − | -2.93 | (order-free) | 0.516 (0.120) | -0.455 (0.247) | — | -2.36 – 5.16 |
| raw.bs_adj | + | -5.78 | (order-free) | -5.33 (0.862) | -1.54 (0.110) | — | -7.08 – -1.13 |
| last.phi5 | − | -2.53 | -1.1 | 0.0621 (0.277) | 0.038 (0.266) | -3.17 | -4.51 – -0.111 |
| last.rg_mean | + | 9.61 | +0.8 | 9.4 (0.367) | 9.52 (0.679) | 9.71 | 8.78 – 9.67 |
| last.rg_mode | + | 3 | +1.2 | 1.69 (0.372) | 1.67 (0.343) | 5.5 | 1 – 5 |
| last.R | − | 2.46 | (order-free) | 3.25 (0.453) | 1.4 (0.125) | 0.718 | 0.904 – 5.86 |
| last.tpi | · | 84.6 | -0.0 | 83.9 (0.945) | 84.3 (0.994) | 86.4 | 85.3 – 92.6 |
| last.runs | · | 0.6 | -0.6 | 0.663 (0.559) | 0.659 (0.607) | 0.878 | 0.558 – 0.899 |
| last.rng2 | + | 0.351 | +0.6 | 0.353 (0.873) | 0.331 (0.153) | 0.338 | 0.316 – 0.384 |
| last.cH1 | − | 2.81 | -2.2 | 2.88 (0.205) | 2.94 (0.015) | 2.77 | 2.78 – 2.95 |
| last.disp10 | − | 0.983 | -0.3 | 0.998 (0.896) | 1.01 (0.766) | 0.715 | 0.797 – 1.03 |
| last.disp50 | − | 1.2 | +0.7 | 0.997 (0.406) | 1.02 (0.492) | 0.565 | 0.725 – 1.39 |
| raw.bs_dist | − | 8.71 | (order-free) | 4.82 (0.186) | 2 (0.025) | — | 0.348 – 6.32 |
| raw.bs_rep_distinct | − | -3.61 | (order-free) | 0.208 (0.039) | -0.14 (0.067) | — | -3.11 – 3.8 |
| raw.bs_adj_distinct | + | -3.97 | (order-free) | -4.27 (0.889) | -1.44 (0.323) | — | -7.13 – -1.35 |
| raw.ld_chi2 [overlap] | · | 22.9 | (order-free) | 29.9 (0.522) | 13.1 (0.134) | — | 8.55 – 53.1 |
| raw.af [overlap] | · | 1.63 | (order-free) | 2.85 (0.000) | 1.63 (0.958) | — | 2.17 – 3.16 |
| raw.af_excess [overlap] | − | 0.0141 | (order-free) | 0.882 (0.000) | 0.266 (0.002) | — | 0.432 – 0.879 |


**Secondary streams.** On the hundreds-block and decile streams, B3 and B1 part 2 differ from the fitted genuine encoders and from F at p < 0.01 on at most one of 25 indices each. They differ on 4–16 indices from the non-drifting G_B2r. These streams measure page drift, which the fitted models already reproduce, and they carry no information about digit habits.

### 4.4 Where the short-repetition signal comes from (post hoc)

No cipher has an immediate exact repeat. Every lag-1 last-digit repetition is therefore a step that is a non-zero multiple of 10.

| | Consecutive pairs sharing a last digit | Own shuffles: mean ± sd (P ≤ obs) | G_post | F_post | G_B2r | Observed / expected | Implied softmax ε |
|---|---|---|---|---|---|---|---|
| **B3** | 28 of 617 | 61.7 ± 7.5 (0/2000) | 61.8 ± 8.6 (0/2000) | 61.7 ± 8.3 (0/2000) | 64.9 ± 7.8 (0/2000) | 0.45 | −0.85 |
| **B1 part 2** | 19 of 313 | 33.1 ± 5.3 (0.003) | 31.2 ± 5.4 (0.013) | 30.6 ± 5.2 (0.013) | 33.1 ± 5.6 (0.004) | 0.57–0.61 | −0.60 |
| B1 part 1 | 14 of 205 | 21.4 ± 4.3 (0.045) | — | — | 21.6 ± 4.4 (0.050) | 0.65 | −0.46 |
| **B2 (genuine)** | 58 of 762 | 76.8 ± 8.3 (0.015) | — | — | 80.5 ± 8.8 (0.002) | 0.72–0.75 | −0.31 |
| A&M humans (digit task, K = 9) — corrected 2026-12-04, §8 | | | | | | | raw repeat log-odds: median −1.67 (IQR −2.81 to −0.61); the model's ε = −0.41 is not comparable |

Implied ε = log of the odds ratio of a repeat against the shuffle rate, i.e. the softmax repetition weight if all other digits are equally likely (`post_hoc.lag1_same_last_digit_decomposition`).

- **In B3 the deficit sits in the forward drift.** Only 7 of its 294 small rising steps (< 100) are multiples of 10 (2.4%, against ~10%). The same count is 3 of 72 for B1 part 2, 2 of 50 for B1 part 1 and 17 of 237 (7.2%) for B2. Its absolute steps end in 0 only 28 times, against 51–78 for each other final digit.
- **Neither fitted model reproduces it.** The fitted fabricator avoids round *numbers* (a10) and tiny steps (dmin), but not round *steps*, and neither do the genuine encoders.
- **The habit grades from genuine B2 (weakest) to B3 (strongest).** All values sit inside the A&M human range. A writer who scans forward for a letter could follow the same rule ("don't take a word whose number ends like the last one"), and B2 shows that this writer partly did, even when genuinely encoding. No model here says how strongly a genuine encoder could express it, so its strength is not evidence for fabrication.
- **One writer (post hoc, exploratory; not pre-registered).** The same step-level digit habit appears in B2, B1 part 1, B1 part 2 and B3. That is one more link suggesting one writer behind all three ciphers. It was found after looking and carries no pre-registered threshold.
- **It also drives window underdispersion and turning points.** Fewer repeated digits give more local balance (window dispersion w = 10: B3 0.77 against 0.96–0.99, p ≤ 0.002) and more strict turning points (B3 TPI 96.7 against ~85, p ≤ 0.001), so those indices are not independent evidence.

### 4.5 The composite without the short-repetition components (post hoc)

| Composite | B3 vs G_post (p) | B3 vs G_B2r (p) | B1 part 2 vs G_post (p) | B1 part 2 vs G_B2r (p) | B2 vs G_B2r (p) | B1 part 1 vs G_B2r (p) |
|---|---|---|---|---|---|---|
| All 11 (pre-registered) | 0.69 (0.021) | 1.27 (0.001) | 1.35 (< 0.0005) | 1.59 (< 0.0005) | 0.49 (0.083) | 0.21 (0.28) |
| Without phi2, phi3 | 0.19 (0.29) | 0.80 (0.019) | 1.00 (0.0045) | 1.31 (0.001) | 0.13 (0.37) | −0.03 (0.52) |
| Without phi2, phi3, disp20 | 0.00 (0.50) | 0.58 (0.055) | 0.95 (0.0075) | 1.27 (0.001) | 0.13 (0.34) | 0.10 (0.40) |

- B1 part 2's residual exceeds every 314-number window of B2 (max 0.48 against G_B2r, 0.34 against G_post, for the 9-component version). It comes from three things:
  - last-digit pair structure: RNG index 0.415 against 0.386 for G_post (p = 0.002), conditional entropy (p = 0.003);
  - fewer numbers whose tens and units digits are equal, among distinct numbers (−3.7 pp, p = 0.026 / 0.007);
  - a repetition-gap mode of 7 against ~1.7 (p ≤ 0.004).
- Its mean repetition gap, however, is *shorter* than the genuine values (9.27 against 9.69, p = 0.004), which is the anti-human direction.
- All of this was found after looking.

### 4.6 Human terms nested into the fabrication model (optional; full profile pre-registered, repetition-only post hoc)

Synthetic likelihood (Gaussian, 11 primary indices). λ is fitted on one half of the cipher and scored on the other half.

| Variant | Target | λ̂ (half 1 / half 2) | Held-out gain (half 2 / half 1) | Null 95th pct of min gain | Power (λ = 1 pseudo-data) | Improves held-out fit? |
|---|---|---|---|---|---|---|
| Full A&M profile (ε, δ, β) × λ | B3 | 0.25 / 0 | −2.5 / 0 | 0.00 | 1.00 | **no** |
| | B1 part 2 | 0 / 0.25 | 0 / −18.8 | 0.00 | 0.96 | **no** |
| | B1[207:] | 0 / 0.5 | 0 / −56.9 | 0.00 | 0.96 | no |
| Repetition only (ε × λ), post hoc | B3 | 2.0 / 2.5 | +6.8 / +6.3 | 0.47 | 0.43 | **yes** (ε ≈ −0.8 to −1.0) |
| | B1 part 2 | 0.5 / 1.5 | +1.1 / −1.0 | 0.21 | 0.39 | no |
| | B1[207:] | 1.5 / 2.0 | +1.8 / −0.45 | 0.28 | 0.32 | no |

- The full human profile, with cycling and distance, makes the fit worse in held-out halves: the ciphers lack its cycling and counting.
- A repetition-only habit fits B3 in both halves. This is the same finding as §4.4, in model form, and it is shared in weaker form by genuine B2.

### 4.7 Against the published human norms

*Superseded 2026-12-04 by §8, which uses the real human sequences instead of this model extrapolation.*

- **The human model is weak as a benchmark here.** With individual parameters, the A&M model (K = 10, at each cipher's length) is so wide that every cipher, B2 included, lies within |z| ≈ 2 of it on every primary index (max 1.44 for B3, 1.85 for B1 part 2, 1.63 for B2, 1.97 for B1 part 1) (`human_model_K10_last_digit_components` in the JSON).
- **Its mean is clearly human-ward of genuine.** At 618 numbers it sits 2.6–4.5 G_B2r standard deviations on the human side of the genuine encoder on every primary index:
  - phi2 2.8, phi3 2.8, phi4 3.0;
  - median gap 4.2, coupon 3.1, adjacency 3.6;
  - RNG 2.6, H3 2.7, dispersion 4.5.
- **B3 matches that profile on three components only.** In the human direction it reaches phi2 4.7, phi3 2.1 and dispersion 2.6. It sits near or opposite genuine on the other six: phi4 −1.4, median gap 1.0, coupon 0.8, adjacency 0.5, RNG 0.0, H3 −0.6.
- **In the language of Towse and Neil's components:**
  - B3 shows **short repetitions** (avoidance) and local **equality of response usage**;
  - it does not show **long repetitions / cycling** or **prepotent associates**.
  - B1 part 2 adds some prepotent-associate structure (RNG index).

## 5. Caveats

- **Task mismatch (the largest caveat).** Every human norm comes from a paced random-digit task: one digit from 1–9 every 1.5 s on a 3 × 3 keypad (A&M), or tallies invented as whole numbers (Beber & Scacco). Whoever wrote B3 (if it was made up) wrote three-digit numbers, most of them by moving down a numbered page in steps of about 25–30 (`results/B3_fabrication_model.md`). The last digit was then a by-product of the step, not a choice. Digit-level habits had only a narrow channel, the choice of step, and the one habit that does show (§4.4) shows exactly there. So the absence of cycling and counting signatures says nothing about whether a person wrote the numbers. It says only that this person, if he existed, did not leave the full RNG-task profile in the last digits.
- **Comparability of norms.** The A&M parameters were estimated for 9 alternatives on a keypad; we moved them to 10 digits on a line, scaling distance by 1/3. Our phi formula is not RgCalc's (the original is paywalled), so published phi values are compared by sign only. The coupon, mean-gap and block-entropy implementations match the published values (§3).
- **Genuine model class.** "Genuine" means B2 itself, B2's encoder resampled, and the four fitted encoders of `results/B3_fabrication_model.md` (forward/backward scanning or table choice on word initials of period prose, English or names plaintext). A genuine scheme outside this class could look different on the digit indices.
- **G_post is fitted to each cipher's coarse shape**, not to these indices. That is what makes it a fair benchmark, but it also means the benchmark inherits that ABC's tolerance (ε = 2.5–3.0), which widens its spread and makes p-values conservative.
- **B2 is the only within-author genuine benchmark, and it is not clean.** B2 shares the main signature. The simulated genuine encoders lack this writer's digit habit, so the composite against them partly measures that habit rather than fabrication. This is why the B1 part 2 pass is not read as evidence of fabrication on its own.
- **Correlated indices.** The 11 primary indices are not independent (phi2–phi4, RNG and H3 all reflect short-range order). The composite is calibrated on replicates, so the correlation is accounted for in its p-value, but per-index p-values must not be counted as separate evidence.
- **Overlap.** Raw-number indices marked [overlap] restate reuse statistics already used in earlier reports and add no new evidence.
- **A null is not evidence of genuineness.** Fabricators are irregular in some respects and not others (Hartgerink et al., Tilburg; https://research.tilburguniversity.edu/en/publications/detection-of-data-fabrication-using-statistical-tools/).

## 6. How to reproduce

```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random validate  # implementations vs published A&M values (~5 s)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random bench     # all benchmark replicates (~1-2 min)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random run       # battery, composite, power -> JSON (~5 s)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random nested    # nested eps/delta/beta variants (~1 min)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random tables    # the per-index tables of section 4.3
```

- **Dependencies.** `bench` rebuilds the G_post / F_post posteriors from the caches of `beale/b3_fabrication_model.py` (`data/derived/b3_fabrication/`). If those caches are missing, run that module first (~20 min).
- **Caches.** Replicates go to `data/derived/human_random/`:
  - `bench_<target>.npz` (those of B1 part 1 hold the part 1 model's replicates, which are drawn from `data/derived/doi_beale.json`: delete `bench_B1p1*.npz` after any change to the numbering, or `run` reuses the old replicates while `realhuman` draws new ones);
  - `post_*.npy` / `.json` (posterior draws and their tolerance / ESS);
  - `seqs_*.npy`.
- **Determinism.** Every step is seeded; re-running gave identical sequences.
- **JSON keys.**
  - `validation`;
  - `battery.targets.<target>`: `indices`, `composite`, `positive_control`, `composite_by_genuine_submodel`, `thresholds_S_at_alpha`, `verdict`;
  - `nested_human_terms_in_F`;
  - `nested_repetition_only_POST_HOC`;
  - `post_hoc`.
- **Real human data.** `NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/human_random.py realhuman` (~8 min) needs `data/raw/osf_human_random/` (§7). `all` runs it when the files are present.

## 7. OSF data: manifest and download

**Status.** The 6 "yes" files were downloaded 2026-12-04:
- one at a time, ≥ 1 s apart, with a generic User-Agent;
- into `data/raw/osf_human_random/`;
- 1,784,237 bytes, with every size and SHA-256 matching the OSF metadata (`MANIFEST.json`).

The other 4 files were not fetched. The files are read as untrusted data: integers are parsed and validated, nothing is executed, and the code runs as `.venv/bin/python -I`. The rest of this section is the pre-download manifest, kept as written.

The human norms in this report are published summary values plus a simulated model. The raw data of Angelike & Musch (2024) would replace that extrapolation with the real human distribution.

- **OSF project:** https://osf.io/xwzup/ ("A Comparative Evaluation of Measures to Assess Randomness in Human-Generated Sequences"). It is public, has no child components, and all its files are in OSF Storage. API: https://api.osf.io/v2/nodes/xwzup/files/osfstorage/
- **License:** CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/legalcode), year 2024, from the node's license relationship (https://api.osf.io/v2/licenses/563c1cf88c5e4a3877f9e96a/). Attribution to Angelike & Musch is required.
- **Files:** exact sizes from the OSF API metadata, read 2026-12-04; no file was fetched.

| File | Bytes | Modified (OSF) | Needed? |
|---|---|---|---|
| `data.csv` | 1,287,799 | 2023-12-11 | **yes**: the 830 human sequences (200 digits, 1–9) |
| `true_random_sequences.csv` | 333,292 | 2023-12-11 | **yes**: the 830 random.org comparison sequences |
| `codebook.txt` | 4,069 | 2023-12-11 | **yes** |
| `Readme.txt` | 1,193 | 2023-12-11 | **yes** |
| `compute_all_rand_measures.R` | 11,638 | 2023-12-11 | **yes**: exact index code, including the phi index |
| `2024 09 02 supplementary material randomness measures corrected.pdf` | 146,246 | 2024-09-03 | **yes**: corrected formulas |
| `2024 09 02 randomness measures corrigendum.pdf` | 234,467 | 2024-09-18 | optional |
| `publication_randomness_measures_corrected.Rmd` | 36,752 | 2024-09-03 | optional |
| `publication_randomness_measures.Rmd` | 36,525 | 2024-04-30 | no (superseded) |
| `compare_randomness_measures.Rproj` | 258 | 2023-12-11 | no |
| **All 10 files** | **2,092,239** (2.0 MiB) | | |
| **The six "yes" files** | **1,784,237** (1.7 MiB) | | |

SHA-256 hashes are in the API metadata and would be checked after download.

**What the data would change.**
1. **Replace the extrapolated human benchmark.** The current one is the A&M model with an assumed softmax rule, moved from a 9-key keypad to a 10-digit line (§3, §4.7). The data give the empirical distribution of every last-digit index over 830 real people. Each index would be expressed as a per-response effect against the matching random.org sequences, which removes the length and K mismatch to first order.
2. **Place each cipher's repetition avoidance among real people.** The implied repetition weights are ε ≈ −0.31 (B2), −0.46 / −0.60 (B1 parts 1 / 2) and −0.85 (B3); see §4.4. The data give each participant's empirical repeat odds ratio, so we could say what percentile of people avoid repeats as strongly as B3's writer.
3. **Exact phi.** `compute_all_rand_measures.R` should give RgCalc's phi formula. Published phi values could then be compared numerically, not only by sign.
4. **Calibration.** The random.org sequences check our iid simulations of every index.

**What it would not change.**
- The pre-registered verdicts (§4.1), which are scored against genuine benchmarks, not human norms.
- The finding that genuine B2 shares the main signature.
- The task-mismatch caveat (§5): the data come from a paced keypad digit task, not from writing multi-digit numbers off a page.

## 8. Update with the real human data (2026-12-04)

The pre-registered verdicts (§4.1) are unchanged. This section replaces the extrapolated human norms (§3, §4.7: the A&M model moved to 10 digits) with the real sequences.

**Data.**
- 835 human sequences: rows of `data.csv` with `seriousness_check` = 1, all with 200 valid choices from 1–9. A&M analyzed 830; their exact exclusion rule is in the Rmd, which was not downloaded.
- 830 random.org sequences.
- Only the choice sequences are used, not the demographic or personality columns.

**Validation.** Our implementations on these data reproduce A&M's published full-sequence table (supplementary, corrected), human / random:

| Index | Published | Ours |
|---|---|---|
| coupon | 16.00 / 25.46 | 16.00 / 25.46 |
| median repetition gap | 8.05 / 6.11 | 8.04 / 6.11 |
| mode repetition gap | 6.50 / 1.73 | 6.49 / 1.73 |
| RNG | 40.8 / 35.9 | 41.2 / 36.1 |
| H3 | 7.12 / 7.37 | 7.10 / 7.37 |
| adjacency | 22.1 / 19.7 | 22.2 / 19.8 |

- **Turning points differ** (ours 84 against their 95 on random data) because ties are handled differently.
- **Phi differs in scale.** The exact RgCalc/randseqR phi is computed inside the randseqR package (`phiIndex`), not in the downloaded files, so the formula is still unverified.

**Method.**
- Each human, random.org, cipher and benchmark sequence is z-scored against 200 (ciphers: 2,000; benchmark replicates: 100) shuffles of itself, on the same 9 last-digit primary components. Cipher and benchmark streams are last digits (K = 10); the human streams are the digit sequences themselves (K = 9), which have no hundreds or decile streams.
- The human z at 200 responses is scaled by √(n/200) to each cipher's length. This is checked on the data: z over the first 100 responses vs all 200 rises by 1.50, against √2 = 1.41 for a constant habit, so the scaling is about right, slightly conservative for long sequences.
- S9 = the mean signed shuffle-z of the 9 components (`real_human` in the code; JSON `real_human_update_2026_12_04`).

**Results.**

| Target | S9 (cipher) | Real people at this length: 5 / 50 / 95% | Cipher's percentile among people | Genuine G_post: 5 / 50 / 95% (cipher pct) | G_B2r: 50% (cipher pct) | F_post: 50% (cipher pct) |
|---|---|---|---|---|---|---|
| **B3** | +1.58 | 2.15 / 5.80 / 9.93 | **2.9%** | −0.30 / 0.47 / 1.19 (99.2%) | 0.12 (99.95%) | 0.13 (99.8%) |
| **B1 part 2** | +1.42 | 1.53 / 4.14 / 7.08 | **4.4%** | −0.66 / 0.10 / 0.81 (99.8%) | 0.07 (100%) | 0.03 (100%) |
| B1 part 2, `B1[207:]` | +1.50 | 1.53 / 4.13 / 7.07 | 4.8% | (99.9%) | (99.9%) | (100%) |
| B2 (genuine) | +0.73 | 2.39 / 6.45 / 11.04 | 2.2% | — | 0.14 (91.6%) | — |
| B1 part 1 | +0.29 | 1.24 / 3.35 / 5.73 | 2.0% | — | 0.04 (70%) | B1 part 1 model −0.03 (76%) |

- No genuine or F replicate reaches the human median.
- The random.org sequences, scaled the same way, center on 0. B3 lies at their 98th percentile, B1 part 2 at their 99.5th.

**Components at B3's length** (signed shuffle-z: B3 / median person / G_post mean):

| Component | B3 | Median person | G_post mean |
|---|---|---|---|
| phi2 | 4.8 | 7.1 | 0.4 |
| phi3 | 2.3 | 7.2 | 0.4 |
| phi4 | −1.4 | 6.2 | 0.3 |
| median repetition gap | 0.5 | 6.3 | 0.4 |
| coupon | −0.4 | 4.9 | 0.5 |
| adjacency | 0.1 | 0.6 | 0.1 |
| RNG | 4.3 | 7.1 | 0.6 |
| H3 | 1.4 | 6.5 | 0.4 |
| window dispersion | 2.7 | 7.0 | 1.0 |

- **B3 reaches about two-thirds of the typical person's short-repetition avoidance (phi2), and nothing of their cycling** (median gap, coupon) or long-range repetition avoidance (phi4).
- **B1 part 2 is similar:** phi2 2.7 and phi3 3.1 against people's 5.0 and 5.1; median gap 1.1 against 4.5; coupon −0.9 against 3.5.

**Repeat log-odds** (immediate repeats against the shuffle rate):
- **People:** median −1.67 (5–95%: −3.91 to +0.36), mean −1.80, SD 1.49. The SD is 1.47 after removing sampling noise; random.org gives 0.00 ± 0.23.
- **The ciphers:** B3 −0.88, B1 part 2 −0.61, B1 part 1 −0.46, B2 −0.39. That puts them at the 68th, 75th, 80th and 81st percentile among people. In other words, 68–81% of people avoid immediate repeats more strongly than these texts do. All four are beyond the random.org range (percentile 0.1–5%).

**What changes.**
1. The extrapolated human benchmark (§4.7) is superseded. Against real people, every Beale text, B3 included, is far from the RNG-task profile: 2–5th percentile of people on the composite, with no cycling at all. Within the genuine range of the simulated encoders, it shows only a mild excess of repetition avoidance.
2. The ε comparison in the bottom line and §4.4 is corrected: the ciphers avoid repeats *less* than most people, not more.
3. The pre-registered verdicts (§4.1) and the positive-control closure for B3 stand. The B1 part 2 ledger wording ("passes pre-registered test; main component shared by genuine B2; not evidence of fabrication") is, if anything, reinforced. B1 part 2's signature is about a third of a typical person's, and genuine B2 carries a smaller version of the same component.
4. **Unchanged caveat:** these people were doing a paced keypad task, not inventing multi-digit numbers off a page, so "unlike an RNG-task participant" does not mean "not made up by a person".

## References

- Angelike, T., & Musch, J. (2024). A comparative evaluation of measures to assess randomness in human-generated sequences. *Behavior Research Methods* 56, 7831–7848. https://doi.org/10.3758/s13428-024-02456-7 (open access: https://pmc.ncbi.nlm.nih.gov/articles/PMC11362514/; data https://osf.io/xwzup/, not downloaded).
- Angelike, T., & Musch, J. (2025). *PLOS ONE*, https://doi.org/10.1371/journal.pone.0324870 (three-parameter repetition/distance/cycling model; group estimates ε = −0.41 [SD 1.48], δ = −0.32 [0.69], β = 0.77 [0.37]; human vs permuted vs model values of phi(4), block entropy, coupon and mean repetition gap).
- Beber, B., & Scacco, A. (2012). What the numbers say: A digit-based test for election fraud. *Political Analysis* 20(2), 211–234. https://www.cambridge.org/core/journals/political-analysis/article/what-the-numbers-say-a-digitbased-test-for-election-fraud/AD86EEBC2F199E2C8A2FD36BD3799DF9 (abstract: people "underestimate the likelihood of digit repetition", prefer "pairs of adjacent digits" and "avoid pairs of distant numerals").
- Evans, F. J. (1978). Monitoring attention deployment by random number generation: An index to measure subjective randomness. *Bulletin of the Psychonomic Society* 12, 35–38. RNG formula as corrected on https://www.lancaster.ac.uk/people/towse/rgcpage.html.
- Ginsburg, N., & Karpiuk, P. (1994). Random generation: Analysis of the responses. *Perceptual and Motor Skills* 79, 1059–1067.
- Simonsohn, U. (2019). Number-bunching: A new tool for forensic data analysis. Data Colada [77]. https://datacolada.org/77
- Simonsohn, U. (2013). Just post it. *Psychological Science* 24, 1875–1888. Carlisle, J. B. (2017). *Anaesthesia* 72, 944–952. (Too-similar windows; cited for the underdispersion logic only.)
- Towse, J. N., & Neil, D. (1998). Analyzing human random generation behavior: A review of methods used and a computer program for describing performance. *Behavior Research Methods, Instruments, & Computers* 30, 583–591 (components: equality of response usage, short repetitions, prepotent associates, long repetitions).
- Wagenaar, W. A. (1972). Generation of random sequences by human subjects: A critical survey of literature. *Psychological Bulletin* 77, 65–72.
- Hartgerink, C. H. J., et al. Detection of data fabrication using statistical tools. Tilburg University. https://research.tilburguniversity.edu/en/publications/detection-of-data-fabrication-using-statistical-tools/
- Wood, S. N. (2010). Statistical inference for noisy nonlinear ecological dynamic systems. *Nature* 466, 1102–1104.
