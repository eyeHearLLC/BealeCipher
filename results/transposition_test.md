# Transposition test: repeated number bigrams by period and grid route (Z340 method)

Run: `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.transposition_test` (13 min). Full numbers: `results/transposition_test.json`. Code: `beale/transposition_test.py`.

Regenerated 2026-12-09 with the complete M3 reference tables (all nine build workers: 80006 simulations for B3 and 80018 for B1, where the first run read 71118 and 77795) and the photo-corrected numbering of 2026-12-05 (two letters, at words 640 and 680). The B2 controls, the four table-encoder power rows and every observed statistic are unchanged. The scan power rows and all the nulls of the real ciphers were redrawn, because one random stream runs through the module and the scan rows draw their parameters from the M3 table. First-run values: B3's best period or route z = 2.7–3.1 (corrected p 0.89–0.99); B1 part 2 3.6–4.1 (0.71–0.85); B1 3.9–4.1 (0.57–0.66); B3's ACF family corrected p 0.54 / 0.13 / 0.45 under block / iaaft / stepwalk; case A power 64%–80%; the lag-1 lower-tail p against the drift walk 0.054 (now 0.036). No corrected p crosses 0.05 or 0.01 and no conclusion changes.

## Method

- **Statistic.** R(p) = repeated number bigrams among the pairs (c[i], c[i+p]) (#pairs − #distinct pairs). A homophonic or book cipher keeps some plaintext bigrams as repeated number pairs at lag 1. A transposition moves them to its period. This is the statistic that found the Zodiac 340's period 19.
- **Candidate orders.** Periods p = 2…n/2. Grid routes for widths 2…40: rows→columns, rows→snake columns, rows→diagonals and rows→anti-diagonals, each also inverted. 'cols>rows w' undoes a plain columnar transposition of width w. Routes that mostly keep the original neighbors are dropped. B3: 308 periods + 307 routes; B1_part2: 156 periods + 303 routes; B1: 259 periods + 303 routes. Two extra statistics: Eq(p) = #{c[i] = c[i+p]} (doubled letters), and the rank autocorrelation ACF(p), for the case where numbers were written in a drifting order and then transposed, which would move the drift to the period.
- **Correction.** Each member is standardized against a calibration null ensemble. The test statistic is the family maximum, and its p-value is its rank among the maxima of a separate null ensemble (400 + 1000 sequences per null; 300 + 700 for the model null). `all_R` is the main family (periods ∪ routes).
- **Nulls.**
  - `shuffle`: plain permutation.
  - `block`: blocks of 20 with a random phase, shuffled.
  - `iaaft`: the same multiset of numbers with the same autocorrelation spectrum.
  - `stepwalk`: a drift model. It uses the same multiset of numbers, laid out as a walk whose step distribution is fitted to the cipher's own steps. For B3 it reproduces the step percentiles and the Pearson ACF at lags 1–3: 0.62, 0.42, 0.29 in the walk against 0.61, 0.44, 0.31 in B3.
  - `model`: posterior-predictive simulations of the M3 ABC fit (genuine table/scan encoders and hoax generators), kept when the serial correlation is within ±0.06 and the distinct ratio within ±0.04 of the cipher's. Kept by model: B3: H_walk 998, G_scan 2; B1_part2: G_scan 545, H_walk 200, H_doi 255; B1: H_doi 432, H_walk 325, G_scan 243.
  - `block`, `iaaft` and `stepwalk` are the structure-preserving nulls. `model` reuses numbers more heavily than B3 does: in a side check its shuffle-level R(1) was about twice B3's. That makes it conservative for the transposition families, so it is reported but not relied on.

## Controls

**B2 as is** (n = 763, distinct ratio 0.24): R(1) = 47. Shuffle mean 18.75, z = 6.9. The highest R over all periods is at p = 1. So B2 peaks at lag 1, as it should. The transposition family (p ≥ 2 and routes) reaches max z = 4.40 @ p=260, corrected p = 0.037 against the shuffle null; against block / iaaft / stepwalk it is 0.02 / 0.02 / 0.06.

**An untransposed genuine cipher can therefore reach nominal corrected significance at some lag.** In B2 the repeated pairs at that lag are scattered pairs of the encoder's favorite numbers (7, 10, 20, 52, 140 …), not a repeated phrase. Most likely they come from the favorites changing over the text, which none of the nulls models. So a corrected p of 0.02–0.05 on its own does not show a transposition. A real positive should be as strong as the transposed controls below (z 5–7, p ≤ 0.004), and it should exceed the lag-1 signal.

**B2 with a known transposition** (shuffle null):

| Transposition | max z @ member (all_R) | corrected p | recovered |
|---|---|---|---|
| period 19 | 7.34 @ p=19 | 0.0010 | yes |
| period 101 | 5.12 @ p=101 | 0.0030 | yes |
| columnar 7 | 6.99 @ cols>rows w=7 | 0.0010 | yes |
| columnar 23 | 6.46 @ cols>rows w=23 | 0.0010 | yes |

Random transpositions of B2 (periods 2–100, widths 2–40): recovered 100% of 20 periods and 100% of 20 columnar transpositions at the right place (corrected p < 0.05, smaller per-cipher ensembles of 120 + 200).

**Power on synthetic book ciphers of English.** Plaintext and key are random windows of period prose. In the `table` rows each letter is encoded by a uniformly chosen key word with that initial, and the key length is tuned so the distinct ratio matches the target. `table_ranked` weights the r-th key word with that initial by exp(−0.1·r), a B2-like preference for early words. It needs a longer key, and its reuse is less concentrated, which matches B3 better: its chance repeat count R(1) under a shuffle is closer to B3's (see the 'chance R(1)' column). The `scan` rows use M3's G_scan encoder with B3's ABC-posterior parameters. Each cell is the share of ciphers with corrected p < 0.05 whose top member is the true period or route. The FP column is the share of untransposed ciphers with corrected p < 0.05. 40 ciphers per cell (25 for scan).

For reference, B3 has distinct ratio 0.43, top-10 share 0.14, serial correlation 0.62 and chance R(1) = 4.12. B1 part 2 has 0.68, 0.15, 0.33 and 0.56.

| Scenario | n | distinct | top-10 share | ser. corr | chance R(1) | in-order lag-1 z | null / family | FP | power: period | power: columnar |
|---|---|---|---|---|---|---|---|---|---|---|
| table@B3 | 618 | 0.43 | 0.18 | 0.00 | 6.9 | 2.4 ± 1.7 | shuffle/all_R | 0.10 | 0.03 | 0.05 |
| | | | | | | | shuffle/period_Eq | 0.03 | 0.00 | 0.00 |
| table_ranked@B3 | 618 | 0.43 | 0.15 | -0.00 | 4.8 | 2.1 ± 1.6 | shuffle/all_R | 0.10 | 0.07 | 0.00 |
| | | | | | | | shuffle/period_Eq | 0.10 | 0.00 | 0.00 |
| table@B1_part2 | 314 | 0.69 | 0.15 | -0.01 | 0.8 | 0.9 ± 1.4 | shuffle/all_R | 0.03 | 0.00 | 0.00 |
| | | | | | | | shuffle/period_Eq | 0.05 | 0.00 | 0.00 |
| table@B2 | 763 | 0.23 | 0.26 | -0.00 | 38.2 | 4.9 ± 1.9 | shuffle/all_R | 0.10 | 0.42 | 0.55 |
| | | | | | | | shuffle/period_Eq | 0.12 | 0.00 | 0.00 |
| scan@B3_caseB(letters transposed, then drift-encoded) | 618 | 0.48 | 0.17 | 0.29 | 5.9 | 6.9 ± 3.2 | shuffle/all_R | 0.08 | 0.04 | 0.12 |
| | | | | | | | shuffle/acf | 0.24 | 0.00 | 0.00 |
| | | | | | | | iaaft/all_R | 0.04 | 0.00 | 0.08 |
| | | | | | | | iaaft/acf | 0.00 | 0.00 | 0.00 |
| | | | | | | | stepwalk/all_R | 0.00 | 0.04 | 0.12 |
| | | | | | | | stepwalk/acf | 0.00 | 0.00 | 0.00 |
| scan@B3_caseA(drift-encoded, then numbers transposed) | 618 | 0.51 | 0.17 | 0.09 | 7.7 | 6.5 ± 2.9 | shuffle/all_R | 0.04 | 0.52 | 0.76 |
| | | | | | | | shuffle/acf | 0.16 | 0.92 | 0.64 |
| | | | | | | | block/all_R | 0.00 | 0.44 | 0.80 |
| | | | | | | | block/acf | 0.00 | 0.80 | 0.64 |
| | | | | | | | stepwalk/all_R | 0.04 | 0.56 | 0.80 |
| | | | | | | | stepwalk/acf | 0.04 | 0.92 | 0.72 |

## Results

Each cell gives the family max z @ member, then the corrected p (rank among the null maxima). The lag-1 column compares the observed R(1) with the null mean and gives the lower-tail p.

| Cipher | Null | all_R (periods + routes) | p | period_Eq | p | rank ACF | p | lag-1 R: obs / null mean (p_low) |
|---|---|---|---|---|---|---|---|---|
| B3 (n=618, 263 distinct) | shuffle | 3.03 @ p=46 | 0.937 | 3.75 @ p=228 | 0.378 | 8.82 @ p=2 | 0.001 | 2 / 4.12 (0.208) |
|  | block | 3.02 @ p=181 | 0.939 | 3.68 @ p=228 | 0.462 | 2.67 @ p=30 | 0.507 | 2 / 2.16 (0.749) |
|  | iaaft | 2.85 @ p=46 | 0.964 | 4.36 @ p=228 | 0.158 | 2.98 @ p=183 | 0.130 | 2 / 6.25 (0.041) |
|  | stepwalk | 2.84 @ p=46 | 0.974 | 3.57 @ p=190 | 0.510 | 2.94 @ p=31 | 0.324 | 2 / 6.47 (0.036) |
|  | model | 0.87 @ p=181 | 0.976 | 2.90 @ p=228 | 0.602 | 2.34 @ p=248 | 0.702 | 2 / 21.04 (0.001) |
| B1_part2 (n=314, 215 distinct) | shuffle | 3.71 @ p=124 | 0.784 | 2.96 @ p=105 | 0.882 | 2.78 @ p=97 | 0.371 | 0 / 0.56 (0.570) |
|  | block | 3.83 @ p=124 | 0.783 | 2.50 @ p=105 | 0.979 | 2.22 @ p=97 | 0.826 | 0 / 0.03 (0.968) |
|  | iaaft | 4.36 @ p=124 | 0.622 | 3.06 @ p=108 | 0.814 | 2.43 @ p=115 | 0.587 | 0 / 0.72 (0.483) |
|  | stepwalk | 3.67 @ p=124 | 0.805 | 2.85 @ p=105 | 0.907 | 2.63 @ p=97 | 0.456 | 0 / 0.65 (0.510) |
|  | model | 2.84 @ p=124 | 0.720 | 2.30 @ p=108 | 0.930 | 2.43 @ p=13 | 0.662 | 0 / 2.88 (0.095) |
| B1 (n=520, 298 distinct) | shuffle | 3.73 @ p=133 | 0.743 | 3.59 @ p=128 | 0.560 | 3.16 @ p=168 | 0.205 | 1 / 1.21 (0.656) |
|  | block | 4.12 @ p=133 | 0.520 | 3.32 @ p=128 | 0.724 | 2.96 @ p=168 | 0.338 | 1 / 1.02 (0.887) |
|  | iaaft | 4.05 @ p=133 | 0.607 | 3.34 @ p=97 | 0.743 | 2.20 @ p=79 | 0.950 | 1 / 1.51 (0.550) |
|  | stepwalk | 3.73 @ p=133 | 0.738 | 3.49 @ p=128 | 0.614 | 2.98 @ p=168 | 0.283 | 1 / 1.5 (0.559) |
|  | model | 1.17 @ p=133 | 0.939 | 1.86 @ p=97 | 0.957 | 3.10 @ p=97 | 0.238 | 1 / 6.76 (0.047) |

## Verdict

**No period or grid route beats the corrected, structure-preserving null in B3, B1 part 2 or B1.** The same holds for the Eq and rank-ACF families. The only significant entry in the table is B3's ACF under the plain shuffle, at lag 2. That is B3's known drift, and it vanishes under the nulls that keep drift. B3's best period or route reaches z = 2.8–3.0. That is below the typical null maximum of 3.8–3.8 (corrected p 0.94–0.97). B1 part 2 and B1 also have corrected p ≥ 0.52 under every null.

**This null result is weak evidence for the repeated-bigram test, because the test has little power at B3's and B1's reuse levels.** With 618 numbers at B3's distinct ratio (0.43), an English book cipher transposed with a known period or columnar width is found in only 2% / 5% of cases (period / columnar) with uniform homophones, and in 8% / 0% with the ranked encoder, whose chance repeat level is closer to B3's. The false-positive rate is 10% (nominal 5%, 40 trials), so power at B3's level is indistinguishable from chance. At B2's reuse level (0.24) the figures are 42% / 55%, and B2 itself, transposed, is recovered (see Controls). At B1 part 2's level (314 numbers, 0.68) they are 0% / 0%, so the test is blind there. Even untransposed, a B3-level table cipher shows its lag-1 language signal at only z ≈ 2.4 (ranked: 2.1). After a transposition that signal is spread over ~600 candidate orders. The bigram method cannot exclude a transposition layer in B3 or B1.

**The ACF scan is the stronger check for one sub-case: a drift encoder whose numbers were transposed afterwards (case A).** For such a cipher the rank-ACF family finds the true period or route in 80% / 64% of cases (block null; stepwalk null 92% / 72%). B3's rank ACF decays from lag 1 (0.49, 0.33, 0.25, 0.18, 0.13 at lags 1–5). No later lag stands out: the corrected p for the ACF family is 0.51 / 0.13 / 0.32 under block / iaaft / stepwalk, and its largest value is at p=30. So B3's drift was most likely produced in the order we read it. Case A is disfavored for the periods and routes scanned, though not excluded, given 64%–92% power. If there is a transposition, it was applied to the letters before encoding (case B). There the bigram test's power is 4% / 12% (shuffle null) and 4% / 12% (stepwalk null), so it is essentially blind.

**A side observation, which is not about transposition.** B3's in-order R(1) is 2: two pairs of consecutive numbers each occur twice, (181, 203) and (89, 96). The expected values are 4.12 for a shuffle (lower-tail p 0.21), 6.25 for iaaft (p 0.041), 6.47 for the step-matched drift walk (p 0.036) and 21.04 for the M3 generators matched to B3's drift and reuse (p 0.001; mostly H_walk). Untransposed synthetic encodings of English show lag-1 excesses of z ≈ 2.4 (table) and 6.9 (G_scan). So whatever produced B3 almost never reused a pair of consecutive numbers, fewer times even than drift alone predicts. This is a constraint on any generating model, whether genuine or hoax. It is one statistic chosen after the fact, so treat it as a lead, not a result.

## Caveats

- **Power.** This is the main caveat; see the power table. The verdict above is 'nothing detectable', not 'no transposition'.
- **Synthetic encoders.** Two homophone rules bracket B3's reuse. Uniform choice is more concentrated than B3 (chance R(1) 6.9 against B3's 4.12). Rank-weighted choice (4.8) is closer. Both give power near the false-positive rate. The signal depends on how often the same pair of words is reused for the same pair of letters, and B3 reuses little, so a different realistic encoder is unlikely to change this. The scan scenarios use M3's G_scan posterior, which matches B3's distinct ratio and serial correlation only loosely (see the table).
- **Transposition types.** Only periodic (decimation) and unkeyed grid routes are covered. A keyed columnar transposition (columns in a secret order), a route with a short key, or a transposition of B1's alphabet-walk part with its other part would put plaintext neighbors at irregular offsets that no single period or route collects.
- **Discreteness.** B3's per-lag repeat counts are about 4 under the null, and B1 part 2's under 1. z values of single members are coarse, and ties are common. The corrected p-values come from the null maxima and remain valid.
- **Nulls.** `model` is conservative (see Method), and `block` hides signal at lags under 20. `stepwalk` and `iaaft` are the most relevant nulls for B3.
