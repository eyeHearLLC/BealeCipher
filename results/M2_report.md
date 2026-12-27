# M2: B2's encoding fingerprint and matching statistics for B1 and B3

Status: **done** (2026-12-04). To reproduce, run `.venv/bin/python beale/m2_fingerprint.py`; it writes `results/M2_stats.json`.
Regenerated 2026-12-09 with the photo-corrected numbering of 2026-12-05 (two letters differ, at words 640 and 680); the tables below quote that run. Simulated means moved in the third decimal, B1's positions on ambiguous numbers went from 5 to 4, and no conclusion changed.
Inputs: `data/ciphers.json` (emended B2) and `data/derived/doi_beale.json` (Beale's numbering, 1312 words). The 811→y and 1005→x conventions are applied.

## 1. How Beale encoded B2 (the genuine encoder)

| Feature | B2 | Random choice among DoI words (B2's own plaintext, words ≤ 807) | Nearest-forward scan of the DoI |
|---|---|---|---|
| Distinct ratio | **0.236** | 0.539 ± 0.009 | 0.403 ± 0.001 |
| Lag-1 serial correlation | **0.045** (permutation p = 0.11) | 0.001 ± 0.036 | 0.630 ± 0.004 |
| Share of numbers that are exactly the next suitable word after the previous number | **0.164** | 0.070 ± 0.006 | 0.937 ± 0.001 |

Findings:
- **Small working set.** Beale reused a few early homophones for each letter rather than choosing freely. The median chosen homophone is only the 4th DoI word with that initial (rank 3, counting from 0), and 60% of his choices come from a letter's first five occurrences.
- **Limited range.** He used only words 1–807, plus the two fixed conventions 811 (→ *y*) and 1005 (→ *x*).
- **Marker words.** 17.3% of his numbers are multiples of 10, against 9.8% expected from random choice (z = +6.7). The pamphlet's DoI carries a printed marker every 10 words, so the copy he worked from was probably marked the same way. His most-used markers were 140 (×15), 10 (×13), 110 (×11) and 540 (×10).
- **No scanning.** Serial correlation is essentially zero, and the number sequence shows no "fatigue": the quarter-by-quarter serial correlation is −0.05, 0.10, −0.02, ….
- **Doubled letters.** In 19 doubled letters, he never used the same number twice in a row.
- **Error rate.** 4 encoder slips (0.5%, mostly off by one word) and 3 printing or copying errors (0.39%); details in M1 and, for the third (#590, printed 188 for 138), in `results/viemeister_photo_check.md`.

This is the profile a genuine encoder of these documents should share, as far as it comes from the person's habits and the numbered copy of the DoI.

## 2. B1 and B3 next to B2

| | B1 | B2 | B3 |
|---|---|---|---|
| Length | 520 | 763 | 618 |
| Distinct (ratio) | 298 (0.573) | 180 (0.236) | 263 (0.426) |
| Max / numbers > 1312 | 2906 / 11 | 1005 / 0 | 975 / 0 |
| Serial correlation (permutation p) | 0.252 (< 0.001) | 0.045 (0.11) | **0.622** (< 0.001) |
| Serial correlation by quarter | −0.07, 0.26, 0.31, 0.36 | −0.05, 0.10, −0.02, … | 0.08, 0.57, 0.46, 0.69 |
| Share of steps that go up | 0.561 | 0.529 | 0.613 |
| Share of small up-steps (≤ 30 words) | 0.083 | 0.157 | 0.267 |
| Longest increasing run | 7 | 6 | 10 |
| Next-occurrence rate (DoI) | 0.069 (shuffled order: 0.049) | 0.164 | 0.144 (shuffled order: 0.070) |
| Multiples of 10, all tokens (z vs 10%) | 13.1% (+2.3) | 17.3% (+6.7) | 5.2% (−4.0) |
| Multiples of 10, distinct numbers (z vs 10%) | 13.8% (+2.2) | 14.4% (+2.0) | 8.4% (−0.9) |
| Last-digit χ² (9 degrees of freedom) | 47.4 | 80.2 | 38.1 |
| Decoded with DoI: index of coincidence (null: random DoI positions) | 0.085 (0.087 ± 0.005) | — | 0.092 (0.088 ± 0.005) |
| Decoded with DoI: longest alphabetical run (null: shuffled order) | **17** `abcdefghiijklmmno` at positions 187–203 (6.3 ± 0.9) | 6 | 7 (6.6 ± 0.9) |

My numbers reproduce the [holarchic/beale-ciphers](https://github.com/holarchic/beale-ciphers) figures exactly: serial correlation 0.25 / 0.04 / 0.62, distinct ratio 57% / 24% / 43%, and the same quarterly values. That cross-checks both datasets.

## 3. New results

### 3a. The published hoax mechanism fails direct tests

holarchic's hoax model uses uniform gibberish letters and picks the nearest DoI word forward from the previous number, resetting with some probability and stopping at a fixed number of words. Fitted for B3 at 975 words with 1% resets, and for B1 at 1300 words with 65% resets, it matches serial correlation and distinct ratio. It fails every statistic it was not fitted to (200 simulations each):

| Statistic | B3 observed | Model | z | B1 observed | Model | z |
|---|---|---|---|---|---|---|
| Serial correlation | 0.622 | 0.676 ± 0.027 | −2.0 | 0.252 | 0.264 ± 0.045 | −0.2 |
| Distinct ratio | 0.426 | 0.457 ± 0.019 | −1.7 | 0.573 | 0.589 ± 0.019 | −0.8 |
| Share of up-steps | 0.613 | 0.900 ± 0.009 | **−31** | 0.561 | 0.648 ± 0.015 | **−6.0** |
| Small up-steps (≤ 30) | 0.267 | 0.543 ± 0.021 | **−13** | 0.083 | 0.216 ± 0.018 | **−7.4** |
| Next-occurrence rate | 0.144 | 0.897 ± 0.010 | **−79** | 0.069 | 0.393 ± 0.022 | **−15** |

This result **does not depend on our DoI numbering**. Decoding with holarchic's own 1,311-word list, which differs from ours at 191 positions, gives the same next-occurrence rates (B3 0.144, B1 0.073).

So the serial correlation in B1 and B3 is real (permutation p < 0.001), but **it was not produced by nearest-forward scanning of the DoI**. The Bayes factors that rest on that model (about 120 for B1 and 890 for B3 at the midpoint) need to be redone.

### 3b. B3's rising runs are not a forward scan of any word-initial key

Here a "rising run" is 4 or more consecutive numbers that each increase. If a person scans forward through a key to the next word with the right initial, common letters (*t, a, o, s, w*) produce many tiny steps. Under that model, with English plaintext letters and a key whose initials follow the DoI's distribution, the steps inside rising runs look like this:

| Steps inside rising runs | ≤ 3 | ≤ 10 | ≤ 25 | Median |
|---|---|---|---|---|
| Forward-scan model | 0.16 | 0.39 | 0.63 | 16 |
| B2 (genuine, table-based) | 0.09 | 0.18 | 0.31 | 40 |
| **B3** (220 steps in 49 runs) | **0.00** | 0.16 | 0.43 | 30 |
| B1 (124 steps in 36 runs) | 0.02 | 0.08 | 0.16 | 106 |

B3 rises steadily but **never takes a step of 3 or fewer words** (0 out of 220). This points to numbers that were spaced out deliberately rather than read off a text in order.

The model treats a key's word initials as independent of one another. A genuine encoder who deliberately skipped nearby words would also produce this pattern, so M3 has to model that option.

### 3c. Marker words: mostly a question of which numbers get reused

*Corrected after re-analysis during M3.* Counting every occurrence, B2 favors marker words (+6.7σ) and B3 avoids them (−4.0σ). Most of that comes from **reuse**:
- B2 reuses marker words heavily: 140 fifteen times, 10 thirteen times, 110 eleven times.
- B3 almost never repeats a multiple of 10.

Over *distinct* numbers the contrast is weak: B2 14.4% (+2.0σ), B3 8.4% (−0.9σ). The last digits of B3's distinct numbers are unremarkable (χ² = 7.7 with 9 degrees of freedom).

So B3 does not show B2's habit of returning to marker words, but this is a difference in reuse habits, not evidence on its own. B3 also shows the strongest "fatigue" within a single document: quarterly serial correlation rises from 0.08 to 0.69.

### 3d. The DoI decodings of B1 and B3 are random draws from DoI initials

The index of coincidence of both DoI decodings matches what random DoI positions give, within 1σ. B1 contains the Gillogly run (length 17, against 6.3 ± 0.9 expected); B3 has no comparable run.

## 4. What M3 has to explain

1. Serial correlation without nearest-forward scanning. B3 needs about 39% down-steps, few small up-steps, no steps of 3 or less, and a next-occurrence rate near 0.14.
2. B3's reuse pattern: 263 distinct numbers in 618, with repeats that avoid round numbers, against B2's heavy reuse of marker words.
3. B1: the Gillogly run, plus 11 numbers above 1312 (up to 2906).
4. Rising fatigue within each cipher.

Candidate generators to compare by likelihood on all of these statistics together, not just two:
- (a) a person writing rising numbers spaced 10–60 apart, without a key;
- (b) a genuine encoder scanning an *unknown* key with a skip rule;
- (c) choosing randomly within a moving window of the DoI;
- (d) the holarchic model, as the baseline.

## 5. Caveats

- **Ambiguous numbers.** 4 of B1's positions and 6 of B3's fall on numbers whose Beale word is ambiguous (M1). The statistics that do not use the key are unaffected.
- **Interdependence.** The run-step and marker statistics overlap with serial correlation, so M3 must model them jointly instead of multiplying separate likelihoods.
- **Transcription.** These statistics use the M1 ciphertexts; the new transcription witnesses (see `results/M1_report.md`) could only change single positions.
