# Wase's base-specific last-digit claim (M8.42; ledger H260)

Status: done; too weak to decide for B1, B1 part 2 and B3 (2026-12-06)

## Where I landed

- **Wase's numbers reproduce.** Base-10 KS p-values with his 1,000,000 draws: B1 0.47%, B2 0.024%, B3 0.32% (he reports 0.4%, 0.02%, 0.4%). Cipher 2's p-values are small in nearly every base, as he says.
- **His pattern holds for Cipher 3 only.** B3's base-10 p is 0.0026, and every other base is at or above 0.12. B1 also has p = 0.0004 in base 27, so its unevenness is not confined to base 10.
- **Genuine encodings show as much base-10 specificity quite often.** None of the ciphers is above its frozen threshold. B1's S (1.66) is matched or beaten by 5% of genuine encodings shaped like it, B1 part 2's (1.06) by 10%, and B3's (2.05) by 10%. Encoders that reuse a few numbers per letter, as Cipher 2's did, often leave uneven last digits in base 10 and only weakly elsewhere.
- **Band: too weak to decide, for B1, B1 part 2 and B3.** The pre-registered control (fabrications with the human digit habit) is above the threshold almost never, because that habit leaves digit frequencies even. A planted round-number habit is caught at most 52–76% of the time even when strong, and an even-digit habit almost never. So the statistic cannot tell fabricated from genuine numbers. Wase's “damning” contrast is not evidence of invention as it stands.
- **B2 (known genuine)** sits well inside the genuine null (S 0.90; 26% of genuine encodings at or above). The boundary check B1[207:] agrees with B1[206:] (S 1.22).

## 1. Question

Wase 2020 (HistoCrypt, pp. 153–157) finds the last digits of all three ciphers uneven. His test is a discrete Kolmogorov–Smirnov test against uniform, with a Monte Carlo p-value over all tokens: 0.4%, 0.02% and 0.4% for Ciphers 1, 2 and 3. He calls it damning that for Ciphers 1 and 3 the p-values are large in every base prime to 10 except 10 itself, while genuine Cipher 2's are small in every base. A forger, he argues, would think in base 10. He used no simulated encoder and no planted control. H190 tested base 10 only, so it never addressed this.

## 2. Design (M8.42)

- **Statistic.** For base 10 and the bases {3, 7, 13, 17, 19, 21, 23, 27, 29, 31} (prime to 10; 10's neighbors 9 and 11 left out, as Wase did), I take the discrete KS distance of (x mod b) against uniform. Each p-value comes from 20,000 uniform multinomial draws of the same length. The base-10 specificity is S = −log10 p(10) − mean over the other bases of −log10 p(b).
- **Null (genuine encodings).** From `beale.m838_hammer`: 4,000 M3 encodings per target (four keys × two encoders: the Declaration and a period book, by word and by letter; table and scanning encoders) and 2,000 genuine encoders fitted to the target. Both are conditioned on the target's length and largest number, and nothing else.
- **Threshold.** Per target, the larger of the two pools' (1 − 0.01/3) quantiles of S. The family is B1, B1[206:] and B3, at family-wise α = 0.01.
- **Planted control (pre-registered).** 4,000 sequences per target from M8.38's fitted fabrication model with the human digit layer of `results/human_random.md` (F_human). The same model without the layer (F_post) is reported alongside.
- **Band.** A target above its threshold means Wase's signature is present beyond genuine encodings. Otherwise the target is closed, evidence against or too weak to decide, by the control's power (≥ 0.8, 0.5–0.8, < 0.5). B1[207:] is the boundary check and B2 the genuine check.

## 3. Pre-registration (frozen 2026-12-06T00:57:54, before any real cipher was scored)

| Target | n | Threshold S | Power F_human | Power F_post | Band if not above |
|---|---|---|---|---|---|
| B1 | 520 | 3.69 | 0.000 | 0.000 | too weak to decide |
| B1p2 | 314 | 3.71 | 0.000 | 0.001 | too weak to decide |
| B3 | 618 | 3.58 | 0.000 | 0.023 | too weak to decide |
| B1p2_207 | 313 | 3.71 | 0.000 | 0.001 | too weak to decide |
| B2 | 763 | 3.65 | nan | nan | check only |

**What the simulations already show, before any real cipher was scored:**

| Target | Genuine: base-10 p < 0.01 (M3 / fitted) | Genuine: Wase's pattern (base 10 < 1%, every other base ≥ 5%) | F_human: base-10 p < 0.01 | F_post: base-10 p < 0.01 |
|---|---|---|---|---|
| B1 | 0.36 / 0.12 | 0.012 / 0.005 | 0.000 | 0.030 |
| B1p2 | 0.23 / 0.06 | 0.008 / 0.010 | 0.000 | 0.031 |
| B3 | 0.42 / 0.59 | 0.010 / 0.002 | 0.002 | 0.415 |
| B2 | 0.46 / 0.66 | 0.009 / 0.000 | n/a | n/a |

- Genuine encodings often have uneven last digits in base 10. Table encoders, which reuse a few numbers per letter as Cipher 2's encoder did, reach p < 0.01 in 37–88% of sequences, depending on the cipher's shape (per-cell detail in `frozen.json`).
- The project's fabrication model with a human digit habit almost never does (at most 0.3%). That habit governs which digit follows which, not how often each digit appears, so this control cannot carry Wase's signature. Power is therefore near zero, and by the frozen rule each target's band is **too weak to decide** unless its S is above the threshold.

**Addition before scoring (2026-12-06T00:58:30): a power curve.** I planted an explicit base-10 digit preference on the F_post fabrications: each number is moved, with probability q, to the nearest number within 4 that ends in a preferred digit. Power at the frozen thresholds:

| Target | Preference | q 0.05 | 0.1 | 0.2 | 0.3 | 0.5 |
|---|---|---|---|---|---|---|
| B1 | 0 and 5 | 0.00 | 0.01 | 0.20 | 0.53 | 0.52 |
| B1 | even digits | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 |
| B1p2 | 0 and 5 | 0.00 | 0.00 | 0.05 | 0.34 | 0.53 |
| B1p2 | even digits | 0.00 | 0.00 | 0.00 | 0.00 | 0.01 |
| B3 | 0 and 5 | 0.01 | 0.01 | 0.15 | 0.69 | 0.76 |
| B3 | even digits | 0.02 | 0.01 | 0.01 | 0.01 | 0.03 |
| B1p2_207 | 0 and 5 | 0.00 | 0.00 | 0.07 | 0.36 | 0.52 |
| B1p2_207 | even digits | 0.00 | 0.00 | 0.00 | 0.00 | 0.01 |

- Even a strong round-number habit is caught at most 52–76% of the time. The base-10 p-value bottoms out near 5 × 10⁻⁵ with 20,000 draws, while genuine encodings often reach similar values in other bases.
- An even-digit preference is almost never caught. The KS test compares cumulative counts over 0–9 in order, so an alternating even/odd excess barely moves it. Wase's own description of Ciphers 1 and 3 is that their numbers lean even.
- This curve does not change the frozen band rule. It says how strong a base-10 habit this statistic can see.

## 4. Result (scored 2026-12-06T00:59:34, after the freeze)

| Target | n | S | Threshold | Above? | p base 10 | smallest other-base p | Genuine at or above S | F_post at or above S | Wase's pattern |
|---|---|---|---|---|---|---|---|---|---|
| B1 | 520 | 1.66 | 3.69 | no | 0.0054 | 0.0004 (base 27) | 0.051 | 0.017 | no |
| B1p2 | 314 | 1.06 | 3.71 | no | 0.0255 | 0.0091 (base 27) | 0.101 | 0.056 | no |
| B3 | 618 | 2.05 | 3.58 | no | 0.0026 | 0.1187 (base 21) | 0.101 | 0.236 | yes |
| B1p2_207 | 313 | 1.22 | 3.71 | no | 0.0178 | 0.0083 (base 27) | 0.087 | 0.044 | no |
| B2 | 763 | 0.90 | 3.65 | no | 0.0004 | 0.0000 (base 31) | 0.259 |  | no |

Last-digit counts (0–9): B1 [68, 72, 46, 39, 67, 36, 71, 29, 55, 37]; B3 [32, 69, 57, 49, 75, 55, 91, 60, 73, 57]; B2 [130, 76, 70, 76, 56, 80, 75, 99, 72, 29]. B1 is 59% even. B3 has few numbers ending in 0 (32 against about 62 expected), the clearest single feature of its last digits.

## 5. Bands

| Target | Band | Why |
|---|---|---|
| B1 | too weak to decide | not above the threshold; pre-registered control power 0.000 |
| B1 part 2 (B1[206:]) | too weak to decide | not above the threshold; pre-registered control power 0.000 |
| B3 | too weak to decide | not above the threshold; pre-registered control power 0.000 |

## 6. Deviations

- The power curve (section 3) was added after the freeze file was written and before any real cipher was scored. It did not change any threshold or band rule.

## 7. What would change the verdict

- A control that carries Wase's premise at a measured strength: digit-frequency habits from real people inventing numbers in the 1820s–1880s, or from the project's human benchmarks scored by last-digit frequency rather than sequence. If fabrications then carried a base-10 signature that genuine encodings rarely show, and B1 or B3 exceeded it, his argument would stand.
- A statistic that sees an even/odd excess, such as a chi-square over digits rather than an ordered KS distance, with the same genuine null. H190's chi-square already shows that genuine B2 has the largest base-10 unevenness of the three, so this alone is unlikely to favor invention.
