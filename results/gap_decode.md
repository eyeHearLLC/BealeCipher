# Gap decoding: a key-free attack that assumes a forward-scanning encoder

Status: **done** (2026-12-04).
- Code: `beale/gap_decode.py`.
- Numbers: `results/gap_decode.json`. Cached parts are in `data/derived/gap_decode/`.
- `.venv/bin/python -m beale.gap_decode` rebuilds the JSON from the cache in seconds. `... all` reruns everything (about 2 hours at `NUMBA_NUM_THREADS=2`, with no single step over about 12 minutes). The module docstring lists each step.

**Regenerated 2026-12-10** in a clean clone with the complete M3 reference table (rebuilt 2026-12-09) and the photo-corrected DoI numbering (2026-12-05). Only the hoax-walk row of the false-positive table in §2c moved. Its 12 walks are simulated from the `H_walk` parameter sets that M3's reference table accepts for B3 (68 now; 65 before), so the rebuilt table re-drew them. Earlier values: d_Λ = −46 ± 24, with 3 of 12 above the H1 median. Every other figure in this report and in `results/gap_decode.json` is identical to the last digit: Test 1, the scanner fits, every H1 and H0 arm, every threshold, AUC and power, and the scores of the real ciphers. No conclusion changes.

## Summary

| Question | Answer |
|---|---|
| **Test 1:** under a genuine forward scanner fitted to B3's other step statistics, how likely is it that none of B3's 220 run-steps is ≤ 3 words? | **0.05–0.4%** for a scanner that continues from the last word. **≈ 1%** for a scanner with a skip floor or a "move ahead about N words" habit. **≈ 5%** for one that deliberately passes over words near the last number. **1.2–2.2%** averaged over the four families. Not decisive on its own. |
| Side check (post hoc): B3 repeats only 2 consecutive number pairs | The same fitted scanners give a median of 18–29 and **P(≤ 2) ≤ 5 × 10⁻⁴**. Jointly with no small run-steps: **0 of 64,000** predictive simulations. A strong strike against a forward scan, but this check was chosen after seeing the data (see §1c). |
| **Gap decoder at B3's fitted scanning parameters** | Letter accuracy **18%**. With no jump information at all (LM only) it is 20%; with no language (iid letters) 10%. **The jumps add nothing to decoding at these parameters.** |
| Power to tell English from no language at B3's length | AUC **0.71–0.77**. Power at 5% false positives: **3%** (primary score) to **22%** (best secondary score). For an idealized scanner (upper bound): AUC 0.90, power 0.6. |
| Power at B1 part 2's length | AUC 0.59–0.71, power 0.06–0.19: **none to speak of**. |
| **B3** | Decode is gibberish. Its score sits at the median of no-language scanners (p = 0.52). Likelihood ratio English : none ≈ **0.9–1.3** with the prose LM and ≈ 0.3–0.5 with the name-list LM (12 simulations per arm). **Uninformative.** |
| **B1 part 2** | Decode is gibberish. LR ≈ 1.5–1.8 at power ≈ 0.2: **uninformative.** |
| B2 (table encoding, not a scanner) | **Not near-null:** z = +16.8 against its own shuffles, and **45%** of letters correct key-free. The language is found through homophone consistency plus the LM; the jump model correctly treats B2's jumps as restarts. The score detects language, not scanning, and it works on a real cipher. |

**Verdict.**
- Gap decoding does **not** solve B3 or B1 part 2, and the calibration shows it **cannot** at their sizes. The scanning behavior that reproduces their step statistics is mostly restarts, back-jumps and skipped suitable words. Jump lengths only separate letters into word-initial-frequency classes, such as {t, a}, {o, s, w, h, i} and {e, n, r, l, g}.
- The attack's scores for B3 and B1 part 2 neither support nor materially weaken the "genuine scanner" hypothesis.
- The useful output is Test 1 and its side check. Under any of the four scanner families, B3's lack of small steps is a 1–2% event, model-averaged. Its near-absence of repeated pairs is below 1 in 2,000, but that check is post hoc. Together they argue against B3 being an English or name-list message encoded by forward scanning, without proving it.

## 1. Test 1: no run-steps ≤ 3

### Setup

**Observed.** A rising run is 4 or more consecutive increasing numbers, as in M2. B3 has 220 steps in rising runs and none is ≤ 3. Its other small steps:
- 4 up-steps ≤ 3 (sizes 1, 3, 3, 3). All four sit in rising stretches of exactly 3 numbers, just short of the run definition.
- 2 down-steps ≤ 3.

**Simulator.** `scan_encode` is a numba scanner.
- **Key:** a window of a real text's word initials. There are 94 Gutenberg books, from `m6_keysearch.word_initials`, so word-initial correlations are kept.
- **Plaintext:** held-out period prose (4 books, not used for the LM), or a B3-style name/residence list (`cycles_isomorphs.b3_like_plaintext`).
- **Per letter:**
  - Restart near the start of the key with probability p_reset, the start point drawn from U[0, R0]; or jump back by LogNormal(mb, sb) with probability p_back; otherwise continue from the last number.
  - Skip s words.
  - Take the k-th suitable word, with k − 1 ~ Geometric(pk), k ≤ 8.
  - Pass over numbers used in the last `avoid` positions, and wrap at L.

**The four skip families:**

| Family | Skip rule |
|---|---|
| A | s ~ U{0..2m}: continue from where I was |
| B | s = s0 + U{0..2m}, with a hard floor s0 ∈ 0..10 free |
| C | s = round(LogNormal(μ, σ)): move ahead about N words, then look |
| D | as A, but with probability q passes over any word within e ≤ 6 of the last number |

**Fit.**
- ABC: 150,000 prior draws per family, 0.2% accepted.
- The fit uses B3's 18 other statistics, excluding the small-step ones: distinct ratio, serial correlation, up-step share, up-step shares in 4–10, 11–30 and 31–100, medians, down-step shape, run share, run-steps in 4–10, run median, top-10 share, recent reuse, repeated pairs, and number-range quantiles.
- Each accepted parameter set is re-simulated 20 times (6,000 sequences per family) to get the posterior-predictive P(zero run-steps ≤ 3).

### 1a. Main result

Main setting: fit on the 18 statistics, 0.2% acceptance. Ranges are over 6 settings: acceptance of 0.1%, 0.2% or 0.5%, crossed with two statistic sets (all 18, or 15 step-shape statistics).

| Family | Plaintext | E[# run-steps ≤ 3] | **P(none)** | Range over settings | P(up-steps ≤ 3 as rare as B3's) |
|---|---|---|---|---|---|
| A | English | 9.9 | **0.20%** | 0.05–0.28% | 2% |
| B | English | 8.1 | **1.45%** | 0.73–1.7% | 12% |
| C | English | 7.6 | **0.92%** | 0.23–1.04% | 8% |
| D | English | 7.1 | **5.3%** | 4.4–6.7% | 18% |
| A | names | 9.8 | 0.38% | 0.10–0.38% | 2% |
| B | names | 7.8 | 1.2% | 0.9–1.8% | 11% |
| C | names | 7.2 | 1.15% | 0.48–1.27% | 9% |
| D | names | 7.1 | 5.35% | 3.2–6.0% | 19% |

**Model-averaged result.** The ABC family posterior is roughly A 0.2, B 0.1, C 0.5, D 0.2. Weighting by it gives **P(none) = 1.2–2.2%** across all settings and both plaintexts.

### 1b. Why a skip floor does not rescue scanning

- **The other statistics do not ask for a floor.** In family B the posterior for s0 is spread over 0–7 (median 2). Even at s0 = 3–5, P(none) is only 2–4%.
- **Back-jumps refill the gap.** A back-jump followed by a forward rescan often lands 1–3 words past the last number. Such steps continue the rising run, so a floor on the forward skip does not empty the ≤ 3 bin.
- **Only an explicit exclusion helps, and it can't be strict.** Family D ("never use a word within e of the last one") is the only route to a few percent. B3's own 6 small steps show that such a rule, if there was one, was not strict.
- **The fitted scanners are mostly not scanning.** Every family converges on: skip about 3 words, pk ≈ 0.5 (skips a suitable word half the time), p_back ≈ 0.4, p_reset ≈ 0.25–0.3 (restarting within about 60 words of the start), and L ≈ 1,130.

### 1c. Side check: repeated consecutive pairs (post hoc)

B3 repeats only 2 consecutive pairs (M7 §1 flagged this as a lead). Under the same fitted scanners, with 8,000 predictive sequences per family:

| Plaintext | Predictive median (1% quantile) | P(≤ 2 pairs) | P(≤ 2 pairs and no run-steps ≤ 3) |
|---|---|---|---|
| English | 18–21 (6–7) | 1.25 × 10⁻⁴ to 5 × 10⁻⁴ | 0 / 32,000 |
| Names | 25–29 (9–11) | 0 / 8,000 per family | 0 / 32,000 |

The pairs statistic was included in the ABC fit, and the scanners still cannot get near 2. The cause is restarting near the start of the key, which re-walks the same words for repeated letter pairs; B3's low median number (94) requires that restarting. This is the strongest number in this report against B3 being a forward-scan encoding. Because it was chosen after M7 noticed it, I treat it as a strong lead, not a test result. The scanner families also do not include an explicit "never repeat a pair" habit.

## 2. The gap-HMM decoder

### 2a. Model

**Unknowns.** A letter for every distinct number. Homophone consistency is exact.

**Score.** `score(A) = Σ_i log P_LM(x_i | x_{i−2} x_{i−1}) + Σ_c log F_c(A[c])`.
- The LM is a trigram trained on 21 million letters of period prose, with the 4 plaintext books held out. A name-list variant mixes a trigram trained on generated lists (70%) with the prose model (30%).
- F_c is the gap likelihood of number c.

**Why not the independent-gap HMM.** The first version, the per-step HMM suggested in the brief (emission P(d | x) under independent geometric gaps), degenerates. Its best decodes fill the text with rare-initial letters ("eeevereeverstheir…") and outscore the truth by about 350 nats. The reason is that a rare-initial letter pays its f only once per number but almost no gap penalty, while the model never checks that the used words *inside* a gap differ from the target letter. That HMM is kept only to initialize the search.

**Exact gap likelihood.**
- With k = 1 (the first suitable word after the start point s), landing on c with letter x means s ≥ prev_x(c), the last x-initial word before c.
- Given A, prev_x(c) is either an unused word (x-initial with probability f_x, iid) or the nearest used number below c that A assigns x. Because the key is fixed, every use of c shares that window. Hence:
  - F_c(x) = f_x · Σ_w P(prev_x(c) = w | A) · Π_{i: c_i = c} P(s_i ∈ [w, c − 1]).
  - Windows of different x-numbers never overlap.
- **Start-point distribution.** P(s_i ≤ t) comes from 56 components (unit and log-spaced forward skips, back-jumps, and restarts at absolute positions), fitted by EM to the cipher's own jumps with English letter frequencies.
- **Update cost.** Changing one number's letter changes only three factors: its own, and those of the next number above it with the old letter and with the new one.

**Search.** Simulated annealing: 4 restarts × 1M moves, T from 3 down to 0.2, initialized by forward-backward on the approximate HMM. Each B3-length decode takes about 3 s.

**Checks.**
- On test scanners (an ideal one and a mildly noisy one), a 2M-move search from scratch outscores an oracle start (the true map, annealed at low temperature), yet its decode is only 16–23% correct.
- The model's best decodes outscore the true assignment by 235 ± 69 nats (B3 length).
- So accuracy is limited by identifiability, not by search. Each letter is pinned only to its word-initial-frequency class: the decoded letter is in the right class 35–41% of the time against 18–23% for exact letters.
- The name-list arm is the exception. There the search falls 136 nats *short* of the truth, so search is part of the limit.

### 2b. Calibration design

**Scanners.**
- **Genuine (H1).** Parameter sets from an ABC fit to *all* 20 step statistics of each target, with families A–D pooled. The fits reproduce most statistics within |z| < 2. The worst are B3's repeated pairs (z = −2.4, as in §1c) and B1 part 2's largest number (z = +2.0).
- **No language (H0).** The same scanners with letters drawn iid from the plaintext's own letter frequencies: same jump structure, no language.
- **Ideal (upper bound).** Takes the first suitable word straight after the last one, with 2% restarts.
- **Hoax walk.** M3's `H_walk` model (keyless rising numbers), ABC-accepted for B3, used as an extra false-positive check.

**Detection scores.**
- **Primary: d_Λ.** Λ is the language gain: the best score with the trigram LM minus the best score with a unigram LM. d_Λ is Λ minus its mean over order-shuffled copies of the same cipher, decoded identically. Calibration used 3 shuffles per cipher; the real ciphers used 10.
- **Secondary.** d_lm and z_lm: the decode's mean trigram log-probability relative to the shuffles.
- **How power is measured.** AUC of H1 against H0, and the share of H1 above H0's 95th percentile.

### 2c. Calibration results

| Configuration | H1 / H0 runs | Accuracy (gap decoder) | Accuracy, LM only | Accuracy, jumps only | Accuracy, H0 | AUC d_Λ (power @ 5%) | AUC z_lm (power @ 5%) |
|---|---|---|---|---|---|---|---|
| **B3 length, English, B3-fitted scanners** | 32 / 32 | **0.18** (0.05–0.37) | 0.20 | 0.12 | 0.10 | **0.71 (0.03)** | **0.77 (0.22)** |
| B3 length, name list (name-list LM) | 12 / 12 | 0.20 (0.05–0.50) | 0.23 | 0.10 | 0.09 | 0.73 (0.50) | 0.72 (0.42) |
| **B1 part 2 length, English, fitted scanners** | 16 / 16 | **0.13** | 0.11 | 0.11 | 0.10 | **0.59 (0.19)** | **0.67 (0.06)** |
| B3 length, ideal scanner | 10 / 10 | 0.23 | 0.11 | 0.20 | 0.13 | 0.90 (0.6) | 0.86 (0.6) |
| B1 part 2 length, ideal scanner | 10 / 10 | 0.23 | 0.09 | 0.18 | 0.14 | 0.77 (0.6) | 0.62 (0.4) |

"Accuracy" is the share of letters right. "Power @ 5%" is the share of H1 above H0's 95th percentile; with 10–32 runs per arm these are rough, and the AUCs are more stable. The name-list row's 0.50 rests on 12 runs per arm.

What the table shows:
- **The jumps help only when the scanning is clean.** For the ideal scanner, adding the jumps doubles accuracy over LM-only (0.23 against 0.11). For scanners that look like B3 or B1 part 2 they add nothing (0.18 against 0.20; 0.13 against 0.11).
- **The shuffle test with a fixed threshold has no power.** That is the comparison asked for ("real against order-shuffled", here pooled z > 2). Genuine scanners score *below* their own shuffles (B3 length: d_Λ = −25 ± 20). Shuffling destroys the jump constraints and frees the decoder to fit the LM. So shuffles are a valid null but the wrong yardstick here, and the calibrated H0 comparison is needed.

**False positives.**

| Null | Rate |
|---|---|
| Order-shuffled ciphers scored against the other shuffles (pooled z > 2) | 4.2% (B3), 5.6% (names), 6.3% (B1 part 2), 5% (ideal): nominal |
| No-language scanners (H0) at z > 2 | 0% in every configuration |
| Hoax walks (M3 `H_walk`, fitted to B3), 12 runs | d_Λ = −47 ± 28, the same as H0 (−45 ± 30). None above H0's 95th percentile and none at z > 2; 2 of 12 above the H1 median. |

## 3. The real ciphers

Each cipher was decoded once and compared with 10 order-shuffled copies of itself.

| Cipher (LM) | Λ | d_Λ (z against its shuffles) | d_Λ under H1 (share of H1 at or below) | d_Λ under H0 (p, H0 ≥ real) | LR H1 : H0 (d_Λ / d_lm) |
|---|---|---|---|---|---|
| **B3 (prose)** | 233.9 | **−45.4** (−6.0) | −25.2 ± 20.5 (16%) | −45.1 ± 30.5 (**0.52**) | **0.92 / 1.26** |
| B3 (name list) | 242.4 | −50.2 (−2.6) | −14.2 ± 28.5 (0 of 12) | −37.5 ± 10.9 (0.85) | 0.34 / 0.51 |
| **B1 part 2 (prose)** | 227.5 | **+4.9** (+1.1) | −2.1 ± 6.1 (81%) | −5.3 ± 8.0 (0.06) | **1.5 / 1.8** |
| B2 (prose) | 261.0 | **+127.9** (+16.8; z_lm +8.9) | n/a: B2 is not a scanner | n/a | n/a |

The likelihood ratios use Gaussian fits to the H1 and H0 arms.

**Decodes** (first 70 letters):
- B3, prose: `lstancaelofthehavehatmedtebusaidayfritingwhouritieldcesillrthughthatsh`
- B3, name list: `oossendstobyncardthomphillanksfielberstailcouhburearnextotherwichtankl`
- B1 part 2: `atinthewithesteresshimoratwastofthatheplandbutandandoftheretereoforthe`
- B2: `ihavesitappeedonthofounseaftessaydaquistauccalestcallyformsoeinexgovat`. The truth is `ihavedepositedinthecountyofbedfordabout…`; 44.6% of B2's letters are right.

**Reading:**
- **B3.** Its jump structure constrains the decoder like a scanner's: d_Λ is far below its shuffles, and the fitted start distribution is 40% forward skips, 7% back-jumps and 53% restarts; forward skips of ≤ 2 words carry only 3.6% of the total weight. But its language score is exactly where no-language scanners and hoax walks sit. At this power genuine English scanners overlap that region heavily, so the LR is about 1. The name-list LM gives 0.3–0.5, but with 12 runs per arm that is not worth much.
- **B1 part 2.** Slightly above both arms' centers, at a size where the attack has almost no power. Uninformative.
- **B2.** Not a near-null, and it shouldn't be. Its jumps fit as 80% restarts, so the gap term is nearly flat, but with 4.2 uses per number the LM plus homophone consistency solves it key-free (as in M4). This validates the decoder on real data. It also shows the score is a language detector: a hoax would have to be a gibberish scanner, not merely a non-scanner, to score low.

## 4. Caveats

1. **The scanner families are generic, not exhaustive.** An encoder with a strict "never within 3 words of the last number" rule passes Test 1 by construction; B3's own 6 small steps argue against a strict version. None of the families avoids repeating pairs on purpose.
2. **Test 1 is ABC-based.** The posterior predictive depends on the acceptance threshold and statistic set; both are varied above (factor ≤ 3 in P). The fitted scanners are imperfect elsewhere too: B3's low median number and its 90% quantile sit at z ≈ −1.5.
3. **The decoder's model is approximate.**
   - It uses k = 1: skipping a suitable word is absorbed into the start distribution, while the fitted scanners skip about half the time.
   - It treats unused key words as iid initials, while the simulated keys are real texts.
   - The start distribution is fitted with the approximate independent-gap model.
   - A tempered gap term (β < 1) was tried on separate tuning runs and gave no consistent gain, so β = 1.
4. **Calibration runs are small.** 10–32 per arm, and 3 shuffles per calibration cipher. The power-at-5% figures are rough (the B3 English figure fell from 0.38 at 16 per arm to 0.03 at 32), as are the Gaussian LRs (0.47 at 16 per arm, 0.92 at 32). The AUCs are steadier.
5. **The name-list arm is optimistic about the LM and pessimistic about the search.** The LM was trained on the same generator as the synthetic lists. The annealer falls short of the true list's score.
6. **This is not a key search.** If B3 is genuine and its key is found (M6/M7 §7), none of this matters. The gap attack only shows that the jumps alone do not give the message away.
