# Homophone cycles and isomorphs (Zodiac-style structural attacks) on B3 and B1 part 2

Status: **done** (2026-12-04). Code: `beale/cycles_isomorphs.py`. Numbers: `results/cycles_isomorphs.json`.

To reproduce, run `.venv/bin/python -m beale.cycles_isomorphs` (about 30 minutes in sequence; each step takes 1–8 minutes). Intermediate parts are cached in `data/derived/cycles_isomorphs/`. B1 part 2 is `C["B1"][206:]` (314 numbers, 215 distinct).

**Regenerated 2026-12-10** with the complete M3 reference table (rebuilt 2026-12-09) and the photo-corrected DoI numbering (2026-12-05). Every permutation-null figure, every table-encoder row and every figure at B1 part 2's size apart from its model nulls is unchanged. The model nulls and the rows for the scanning encoder and H_walk fitted to B3 were re-drawn, because they use the M3 parameter sets accepted by ABC (for B3 now 43 G_scan / 34 H_doi / 68 H_walk; 44 / 36 / 65 before). Earlier values: B3 against the model nulls z = 3.25 / 2.23 / 2.91; B3 LR family-wise p 0.81–0.93; scanning-encoder power 0.93 / 0.90 (verbose list) and 0.78 / 0.75 (terse list); scanning-encoder false positives 0.18 / 0.23; B1 part 2 against the model nulls z = 2.21 / 0.41 / 0.76. No conclusion changes.

## Bottom line

- **No homophone cycling in B3 or B1 part 2, and no isomorphs.** No cribs, and therefore no clustering or crib-constrained solve: both were conditional on a signal.
- **The naive Zodiac cycle test is invalid for these ciphers.**
  - An encoder that avoids reusing a number it used a few positions earlier makes *every* pair of numbers alternate more than chance.
  - B2's encoder did this: he did not rotate homophones, he avoided recently used numbers. B3 shows the same habit.
  - Against a null that keeps each cipher's short-range reuse profile, B3's cycling is z = −0.4.
- **B3 carries less isomorph evidence than almost any simulated B3-sized encoding of a repetitive name list.** Only 0–0.5% of such simulations score as low as B3 at every κ, whatever the encoder (table at B3's reuse, B3-fitted scanning encoder, recency-avoiding, part-rotating).
  - So B3 is unlikely to be a list that repeats words like "county", "of" or "Bedford", encoded by any homophone-reusing scheme modeled here.
  - It is compatible with plaintext without much repetition, or with no plaintext at all.

## (A) Homophone cycles

**Statistic.** For every pair of numbers that each occur ≥ 2 times, merge their occurrence sequences and count adjacent repeats R (a perfect A B A B cycle has R = 0). Under exchangeable labels, R follows the exact Wald–Wolfowitz runs distribution, which gives a per-pair one-sided p.

Cipher-level statistics:
- **Primary, fixed in advance:** `mean_lp`, the mean of −log10 P(R ≤ r) over pairs (B3: 9,591 pairs).
- **Secondary:**
  - `mean_z`: the mean per-pair z.
  - `perf_ratio`: perfectly alternating pairs, observed / expected (n_a + n_b ≥ 5).
  - `tri_ratio`: perfect 3-cycles, observed / expected.

**Nulls.** Every statistic is recomputed on every null sample: 1,000 samples per null; 300 (or as many as the ABC radius admitted) for model nulls.

| Null | What it keeps |
|---|---|
| `shuffle` | Symbol counts only |
| `block20` / `block50` / `block100` | Order is permuted only within blocks of w positions, so the upward drift is kept |
| `recency` | MCMC over swaps, uniform over arrangements whose same-number reuse at gaps ≤ 2, 5, 10, 20, 40 does not exceed the cipher's own |
| `recency_local50` | The same, with swaps limited to ±50 positions (keeps drift too) |
| `model_*` | Posterior-predictive sequences of the M3 generators accepted by ABC for this cipher (H_walk, G_scan, H_doi) |

### Control 1: B2 (truth known). Did Beale rotate homophones?

The pairs split into 533 same-letter pairs and 8,783 different-letter pairs.

- **Whole cipher.** B2 "cycles" strongly against `shuffle` (mean_lp z = 3.5, p = 0.002) but not against `recency` (z = 1.19, p = 0.13) or `recency_local50` (z = 1.07, p = 0.15).
- **Same-letter vs different-letter pairs.** Mean z is 0.229 for same-letter pairs and 0.185 for different-letter pairs. The difference has z = 0.65–0.86 and p = 0.20–0.27 under every null, so the excess is **not letter-specific**.
- **Re-encoding B2's own plaintext** with Beale's own homophone sets and usage frequencies, with no rotation (40 runs each):

| Re-encoding of B2's plaintext | z same-letter | z different-letter |
|---|---|---|
| Random choice | −0.01 | 0.00 |
| Never reuse a number used in the last 2 positions | 0.02 | 0.02 |
| Never reuse a number used in the last 10 positions | **0.22** | **0.16** |
| Observed B2 | 0.229 | 0.185 |

The re-encoding shows that language structure contributes nothing. "Don't reuse a number used in roughly the last 10 positions" reproduces B2 exactly.

**Verdict:** Beale did not rotate homophones in B2. He avoided recently used numbers. A shuffle null therefore gives false "cycling" for any encoder with that habit.

### Control 2: synthetic power at B3's size

Setup: 618 letters, about 262 distinct, English plaintext, 40 ciphers per row, 100 null samples each. Each cell is the rejection rate at α = 0.05 for mean_lp, in the "more cycling" direction.

| Encoder | shuffle | block50 | recency | recency_local50 |
|---|---|---|---|---|
| Random homophone choice | 0.10 | 0.00 | 0.03 | 0.03 |
| Random choice, avoid last 10 (B2's habit) | **0.38** | 0.10 | 0.00 | 0.00 |
| Rotate 50%, avoid last 10 | 0.95 | 0.35 | 0.23 | 0.15 |
| Rotate 80%, avoid last 10 | 1.00 | 0.98 | 0.95 | 0.98 |
| Strict rotation | 1.00 | 1.00 | 1.00 | 1.00 |
| G_scan fitted to B3 (sequential, no rotation) | 0.08 | 0.00 | 0.03 | 0.03 |
| H_walk fitted to B3 (letter-free walk) | 0.00 | 0.00 | 0.00 | 0.00 |

- **The recency-matched nulls are calibrated** (0–3% false positives, including for drifting sequential sources). They detect rotation in ≥ 80% of choices almost always, and 50% rotation only 15–23% of the time.
- **Block nulls are nearly powerless** for cycles longer than the block: they keep any alternation at scales above w.
- **At B1 part 2's size** (314 numbers, 215 distinct), with the recency nulls:
  - strict rotation: power 1.0
  - 80% rotation: power 0.48–0.50
  - 50% rotation: power 0.03

### Results

**B3** (mean_lp observed 0.279):

| Null | z | p (more cycling) |
|---|---|---|
| shuffle | 1.49 | 0.064 |
| block20 / 50 / 100 | 0.41 / 0.92 / 1.15 | 0.32 / 0.18 / 0.14 |
| **recency** | **−0.41** | **0.64** |
| **recency_local50** | **−0.43** | **0.66** |
| model H_walk / G_scan / H_doi | 3.35 / 2.41 / 2.39 | 0.003 / 0.043 / 0.009 |

- **Secondary statistics.** perf_ratio has p = 0.025 against shuffle but 0.16–0.17 against the recency nulls. tri_ratio has p = 0.11 against shuffle and 0.24–0.26 against the recency nulls.
- **B3 has a recency habit like B2's.** Same-number reuse within gaps of 2, 5, 10, 20 and 40 positions is 0, 9, 20, 36 and 96. A shuffle would give 5.6, 14.2, 28.6, 56.7 and 112.2; a block-50 shuffle, which keeps drift, would give 4.6, 11.2, 22.7, 45.9 and 95.6.
- **This also explains the model-null excess.** The M3 generators have no recency avoidance, so B3 interleaves more than they do. That is a misfit of M3's models (like the "fatigue" misfit), not evidence of rotation.

**B1 part 2:**

| Null | z | p (more cycling) |
|---|---|---|
| shuffle | 0.66 | 0.25 |
| recency / recency_local50 | −0.92 / −0.90 | 0.83 / 0.81 |
| model H_walk / G_scan / H_doi | 2.06 / 0.54 / 0.59 | 0.027 / 0.30 / 0.25 |

**Verdict (cycles):**
- **B3:** no rotation. Given the power, a stationary encoder rotating in ≥ 80% of choices is excluded (power ≥ 0.95). Rotation in ≤ 50% of choices cannot be excluded (power ≤ 0.23).
- **B1 part 2:** only strict rotation is excluded.
- Because nothing cycles, the clustering-and-merge solve was not run.

## (B) Isomorphs

**Statistics.** A plaintext word repeated at lag d leaves coincidences on diagonal d: the same number at the same relative offset, or a shared internal repeat.

- **Primary `lr`:** likelihood-ratio local alignment along each diagonal.
  - A coincidence on number s scores log(κ / f_s); a miss scores log(1 − κ).
  - The best segment of ≤ 25 letters per diagonal; the maximum over all diagonals.
  - κ ∈ {0.05, 0.1, 0.2, 0.3}.
- **Secondary:**
  - `xy`: fixed windows L ∈ {5, 6, 8, 10, 12, 15}, scored as the maximum over non-overlapping window pairs of (same number at same offset) + (shared internal repeat).
  - `y`: the shared-internal-repeat score alone (the classical pattern isomorph).
  - `lr_uncapped`: `lr` without the length cap.
- **Correction.** Taking the maximum over all window pairs (about 10⁵) and comparing it with the null maximum corrects for the number of pairs examined. The minimum p over κ (or L) is corrected Westfall–Young style, which gives the family-wise p values reported below.
- **Disclosure.** The 25-letter cap was added after a first look showed that, at κ = 0.05, the uncapped score in B3 was picking sparse 80-letter stretches of diagonal, which measure region-level reuse rather than words. The uncapped version is reported as a secondary statistic.

### Controls

**B2** (positive control, its plaintext has repeated words):
- **Ranking works.** The top LR hits are real repeats:
  - `ndsofsil`/`ndsofgol` ("pounds of silver/gold")
  - `her`/`her`
  - `undred`/`undred`
  - `edand`/`edand`
  - `ihavedepos`/`ilverdepos`
- **Significance is only borderline.** LR family-wise p:
  - full B2: 0.066 (shuffle), 0.078 (block50), 0.088 (recency), 0.090 (recency_local50)
  - first 618 numbers: 0.064 (shuffle), 0.040 (recency_local50)
- **Why borderline:** Beale chose among several homophones per letter, so in B2's real repeats of 6+ letters only 14% of aligned letters share the same number.
- **The window score is weaker** (p = 0.10–0.21), and the pattern-only score has no power (p ≈ 1).

**Synthetic power at B3's size.** 40 ciphers per row; each cell is the LR family-wise rejection rate at α = 0.05, shuffle / recency_local50. "Name list" means a B3-style list of names, kin and counties: verbose with "of … county virginia", or terse as "first last county".

| Encoder × plaintext | Verbose name list | Terse name list | English prose |
|---|---|---|---|
| Table encoder, tuned to B3's distinct count and IoC | 0.65 / 0.60 | 0.48 / 0.50 | 0.23 / 0.20 |
| G_scan scanning encoder fitted to B3 | 0.80 / 0.85 | 0.78 / 0.80 | 0.55 / 0.53 |

- The top LR hit is a true repeat in 65–80% of name-list ciphers.
- **At B1 part 2's size** (table encoder): power 0.20–0.23 for name lists and 0.10–0.15 for prose.

**False positives without word repeats** (i.i.d. letters, or letter-free H_walk; LR family-wise, shuffle / recency_local50):
- table encoder: 0.05 / 0.05
- B3-fitted scanning encoder: 0.05 / 0.05
- H_walk: 0.15 / 0.15

The window score reaches 0.38 / 0.40 on H_walk and 0.10 / 0.23 on the scanning encoder. **Permutation nulls are therefore anti-conservative for sequential sources:** repeated scan passes make coincidence clusters. A positive in B3 would have needed a model-based check. A negative is unaffected.

### Results

**B3:**

| Statistic | Observed | shuffle null mean | Family-wise p by null |
|---|---|---|---|
| `lr`, κ = 0.05 / 0.1 / 0.2 / 0.3 | 4.97 / 6.25 / 7.40 / 8.01 | 5.49 / 6.97 / 8.09 / 8.59 | **0.81** shuffle, 0.81–0.86 block, 0.83 recency, 0.81 recency_local50, 0.86 / 0.92 / 0.83 H_walk / G_scan / H_doi |
| `xy`, max over window pairs | 2 at every L | — | 0.97–1.00 under all nulls |
| `y`, pattern isomorphs | max 1 | — | 0.80–1.00 |
| `lr_uncapped` (secondary) | per-κ p 0.023–0.18 | — | 0.047 (H_walk), 0.05 (shuffle), 0.065 (H_doi), 0.068–0.076 (block / recency), 0.22 (G_scan) |

- **B3's isomorph statistics fall below their null means.** No pair of windows shares 3 or more numbers at the same offsets. The null expects 0.4–2.4 lags with such a pair.
- **The one marginal item is not a word repeat.** The uncapped statistic comes from lag 228: positions 42–124 against 270–352 share numbers at 6 offsets out of 83, 7 coincidences in all at that lag. That is region-level reuse, not words.
  - Lag 228 is B3's most extreme lag (z = 4.09 against recency_local50), but the null maximum over lags 3–450 has mean 3.87 and 95th percentile 4.57.
  - The statistic is secondary, one of four isomorph families, and has an 8–18% false-positive rate on sequential sources.
  - Not a signal.
- **Best candidates for reference only; they are not cribs**, being exactly what chance produces (start positions in brackets):
  - (139, 264): `328 18 75 52` and `328 65 48 52`
  - (42, 270): `122 96 117` and `122 33 117`
  - (199, 500): `181 203` twice
  - (417, 444): `48 … 127` four apart, twice
  - (54, 386): `136 … 304` six apart, twice

**B1 part 2:**
- LR family-wise p = 0.81–0.85 (permutation nulls) and 0.73–0.79 (model nulls); the window score gives 0.85–0.91 (permutation) and 0.68–0.92 (model).
- Power at this size is 0.10–0.23, so this null means little.

### How unusual is B3 if it were a name list?

For 200 simulated B3-sized encodings per model, the table gives the share whose LR statistic is ≤ B3's at **every** κ.

| Simulated source | P(sim ≤ B3, all κ) |
|---|---|
| Table encoder (B3 reuse), verbose / terse name list | 0.005 / 0.005 |
| Table encoder, avoid last 10, verbose / terse name list | 0.000 / 0.000 |
| Table encoder, rotate 50% or 80%, verbose name list | 0.000 / 0.000 |
| G_scan fitted to B3, verbose / terse name list | 0.005 / 0.005 |
| Table encoder / G_scan, English prose | 0.075 / 0.015 |
| G_scan, i.i.d. letters (no word repeats) | 0.115 |
| H_walk fitted to B3 (letter-free) | 0.085 |

- **B3 sits in the low tail even for sources without repeats**, at the level of a random permutation of itself.
- **A repetitive list of names and places, encoded by any homophone-reusing scheme modeled here, leaves stronger isomorph evidence than B3 in 99.5–100% of cases.**
- This is a posterior-predictive check against chosen models, not a proof. It depends on how repetitive the real list would be: the synthetic lists are templated, while English prose gives 0.015–0.075.

## Verdict

| | B3 | B1 part 2 |
|---|---|---|
| **Cycles** | None (z = −0.4 against calibrated nulls). The apparent excess against shuffle comes from recency avoidance, B2's habit too. | None. Power is low except against strict rotation. |
| **Isomorphs** | None (family-wise p = 0.81–0.92 under every null). Weaker than 99.5–100% of simulated repetitive name-list encodings. | None. Power 0.10–0.23. |
| **Cribs / partial solution** | None. The clustering solve and crib-constrained solve were not triggered. | None. |

New facts worth carrying forward:
1. **B3 avoids reusing a number within about 20 positions, as B2's encoder did** (Q≤20 = 36 against 46–57 expected). The M3 generators lack this habit and misfit B3's pair alternation by z = 2.4–3.3. A hoaxer avoiding obvious repeats would show it as well, so it does not by itself separate genuine from hoax.
2. **B3 does not look like a repetitive list (county, state, surname repeats) encoded with homophone reuse.** Either the plaintext has little repetition (the claimed content makes that unlikely, but it is possible for a terse list of unique names), the encoder never reuses homophones for repeated words (but B3 does reuse numbers: 263 distinct of 618), or there is no plaintext.

## Caveats

- **Absorbed signal.** The recency-matched null keeps the observed short-gap reuse profile, so it absorbs part of any real rotation signal. That is why power at 50% rotation is low.
- **Untested encoder types.** The synthetic rotation encoders are stationary tables. A drifting genuine encoder that also rotates was not modeled, and "rotation" inside a scanning encoder is not well defined.
- **Weak positive control.** On B2 the isomorph attack ranks true repeats first, but its significance is only borderline (p ≈ 0.04–0.09). For book ciphers with many homophones per letter, isomorphs are a weak tool. The higher power at B3's size comes from very repetitive plaintexts; for sequential sources the permutation nulls can also over-reject (LR false-positive rate 0.05 for the scanning encoder and 0.15 for H_walk, window score up to 0.40).
- **Templated simulations.** The simulated name lists come from templates (10 counties, 6 towns, 5 states, about 70 surnames). The tail probabilities in the "How unusual" table are conditional on that model.
- **Multiplicity.** Primary statistics were fixed before B3 was examined (mean_lp; capped LR with Westfall–Young over κ). The LR length cap was added after a first look at the uncapped B3 values, and the uncapped version is reported. Many null × statistic cells are reported; the conclusions rest on the primary statistic under the calibrated nulls. The `tri_ratio` statistic was not power-tested (too slow), so it is descriptive only.
- **Power-test size.** Power estimates use 40 ciphers × 100 null samples each, so they are good to about ±0.08.
