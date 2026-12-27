# M5: B1 (and B3) against everything Declaration-shaped, plus B1's structure

Status: **done** (2026-12-04).
Regenerated 2026-12-09 with the photo-corrected numbering of 2026-12-05 (two letters differ, at words 640 and 680): the §1 table and the fabrication-model table in §2b quote that run. Best scores moved by at most 0.02 and stay at their nulls (B1's largest |z| is 1.2, where the first run gave 2.4; B3's is still the columnar layer's 2.5, and its substitution z went from +1.9 to +2.1), the fabrication model's fitted values did not move, its longest-run z went from +6.0 to +6.1, and no conclusion changed.
- The sweep runs with `.venv/bin/python -m beale.m5_doi_variants {B1,B3} 10`, then `.venv/bin/python -m beale.m5_fix_columnar {B1,B3}`, and writes `results/M5_*.json`.
- The structure analysis runs with `.venv/bin/python -m beale.b1_structure` and writes `results/B1_structure.json`.

## 1. DoI-variant × second-layer sweep

**Stage 1: reading letters off the DoI** (69 variants, all using Beale's numbering):
- first, last, second or third letter of word *n*
- letter *n* of the continuous DoI letter stream (with and without wrap-around)
- word *n* counted from the end
- first letter of word *n + k* for k = −30…+30
- numbers above 1312 wrapped or dropped

**Stage 2: a second cipher layer** applied to each result:
- none (identity) and reversal
- Caesar/affine (312 keys)
- Vigenère and Beaufort, periods 1–25
- simple substitution (annealing)
- columnar transposition, widths 2–8, every column order, both directions

**Null:** the whole pipeline (69 × 6 searches) rerun on 10 order-shuffled copies of each cipher. That gives the "best score after this much searching" distribution for noise.

**Positive controls**, starting from B2's DoI-decoded text (English scores −4.15):

| Layer applied | Recovered score |
|---|---|
| Vigenère, key BEALE | −4.22 |
| Columnar, widths 6/7/8, uneven last rows | −4.18 (exact key recovered) |
| Affine substitution | −4.16 (exact plaintext recovered) |

The first run's columnar decoder failed its control (it mishandled incomplete last rows). It was fixed and that layer recomputed, using the same null shuffles.

| Best score (quadgram log10; English ≈ −4.15) | B1 real | B1 null | z | B3 real | B3 null | z |
|---|---|---|---|---|---|---|
| Identity | −6.73 | −6.73 ± 0.07 | −0.1 | −6.76 | −6.74 ± 0.05 | −0.5 |
| Reversal | −6.70 | −6.75 ± 0.06 | +1.0 | −6.80 | −6.79 ± 0.04 | −0.1 |
| Affine | −6.73 | −6.73 ± 0.07 | −0.1 | −6.76 | −6.74 ± 0.05 | −0.5 |
| Vigenère/Beaufort | −6.70 | −6.65 ± 0.04 | −1.2 | −6.63 | −6.68 ± 0.05 | +0.8 |
| Simple substitution | −4.86 | −4.87 ± 0.03 | +0.3 | −4.83 | −4.92 ± 0.04 | +2.1 |
| Columnar | −6.38 | −6.35 ± 0.03 | −0.8 | −6.49 | −6.42 ± 0.03 | −2.5 |

On the substitution row: the solver allows several cipher letters to map to one plain letter, so it overfits on every input. Its best "solutions" are degenerate (`sssestsseaersasahhesee…`), and the real ciphers sit at their nulls.

**Result.** No reading of B1 or B3 that uses the DoI under Beale's numbering, with or without one classical second layer, comes anywhere near English. This independently agrees with Hsieh, "…", *Cryptologia* 50(5):550–561 (2026), DOI 10.1080/01611194.2026.2698071. Hsieh tested Caesar, Vigenère, autokey, Beaufort, columnar (period ≤ 25) and all invertible 2×2 Hill matrices against 10 key texts and found no English. Known from its abstract and secondary accounts; full text not read. See `reports/Prior Beale cipher research.md`.

## 2. What B1 *is* tied to

`beale/b1_structure.py`:

1. **Beale's exact numbering.** B1 decoded under three numberings of the same Declaration text:

   | Numbering | Runs of ≥ 6 alphabetical letters | Letters in them | Shuffled-order null |
   |---|---|---|---|
   | Plain word count | 2 | 12 | 12 ± 8 |
   | Plain count, hyphenated words split | 2 | 14 | 11 ± 8 |
   | **Beale's printed numbering** (derived from B2 alone) | **5** | **51** | 10 ± 8 |

   The five runs:
   - `cdottu` at position 10
   - `aaabbcdeffi` at 43
   - `abbbccccdde` at 83
   - `bcddel` at 112
   - `abcdefghiijklmmno` at 187

   The famous Gillogly string, usually quoted as `abFdefghiijklmmnohpp`, comes out as a clean **a→o** alphabet. Four of its letters are correct **only** with the printed numbering's extra word in the 240–250 interval: 436 *bodies*, 320 *direct*, 305 *King*, 461 *measures*. **Prior work:** Pelling (Cipher Mysteries, 2013) already showed that re-indexing B1 with B2's corrected numbering turns `abfdefghiijklmmnohpp` into `abcdefghiijklmmnohpp`, and the ashtonwallen repository (2026) reproduces it. Gillogly (1980) himself noted that 195 → 194 and 301 → 302 would give c and o. What is new here is the specificity test (§2b): offset 0 of Beale's printed numbering is the unique peak among 363 numbering/offset combinations. The numbering is derived from B2 alone, with no fitting to B1.
2. **Chance probability** of a run like this (≥ 17 non-decreasing letters, ≥ 15 distinct) among 520 random DoI initials: **≤ 4.4 × 10⁻¹⁵**.
3. **B2's homophone table.** B1's distinct numbers coincide with numbers B2 used *for the same letter* more often than the same numbers shifted ±1…10 words do: 0.425 against 0.371 ± 0.017, **z = 3.3**. This control corrects for B2's concentration on small numbers. For B3, z = 0.6.
4. **Two regimes inside B1:**

   | | Alphabetical-run letters | Overlap with B2's table | Serial correlation |
   |---|---|---|---|
   | Positions 0–204 | 51 | z = 3.9 | 0.12 |
   | Positions 205–519 | 0 | z = 1.8 | 0.33 |

   The first ~40% looks like work from a letter-indexed table, the same kind B2's encoder used, with repeated lapses into reading it in alphabetical order. The rest looks like sequential selection.
5. **Pages.** The DoI's printed page breaks in the pamphlet fall at words 306, 756 and 1261. They do **not** match holarchic's "pages" of 325 words (B3 max 975, B1 in-key max 1300).

## 2b. B1 is two different documents joined at position ~206 (`beale/b1_two_part.py`, `beale/b1_fabrication_model.py`)

**Change point.** The "alphabet step" rate (a letter followed by the same letter or the next one, under Beale's numbering) changes abruptly at **position 207**, right where the Gillogly run ends. It is 0.32 before and 0.12 after.

| | Part 1 (positions 0–206) | Part 2 (207–519) |
|---|---|---|
| Next-letter-of-alphabet steps | **0.185 (z = +9.9 vs shuffled)** | 0.040 (z = 0.0) |
| Same-letter steps | **0.154 (z = +4.6)** | 0.086 (z = −0.9) |
| Overlap with B2's homophones | **z = 3.8** | z = 2.1 |
| Serial correlation / distinct ratio | 0.12 / 0.76 | 0.33 / 0.68 |
| IoC of the DoI decoding | 0.070 | 0.099 |

- **Part 2 carries no DoI letter structure at all.** Its IoC of 0.099 also rules out a simple substitution or a Vigenère layer over English. English under simple substitution keeps an IoC of about 0.066, a Vigenère layer gives less, and random DoI positions give about 0.087.
- **Hypothesis: "part 1 is a cipher alphabet, part 2 the message."** I built alphabets from part 1's letters (order of first appearance, forwards and reversed) and applied each to part 2 in both directions with all 26 shifts. The best result scores −7.07 ("outoacggdsalsoaas…"), against −4.15 for English and a best of −6.73 over 10,000 random alphabets. **Refuted.**
- **Full M5 battery on part 2 alone** (69 extractions × 6 layers, against 10 shuffled nulls): every layer is within |z| ≤ 1.9 of its null. (Regenerated 2026-12-09 with the photo-corrected numbering; the first run gave 1.3. The largest is the substitution layer at +1.9, and with only 10 shuffled copies these values move from run to run.)
- **English key search on part 2 alone,** in case part 1 is filler and part 2 a genuine message on another key (97 texts): best z = 5.5, which is noise (regenerated 2026-12-09 under tokenizer v3; the first run, under v1, gave 5.3). Part 2 is also a target in the full-Gutenberg scan.
- **Part 2 is not written the way B3 is.** Its steps inside rising runs have median 121, against B3's 28 (Kolmogorov–Smirnov p < 0.001). Its range of values matches part 1's (Kolmogorov–Smirnov p = 0.24).

**Fabrication model for part 1.** The simulated maker walks the alphabet: next letter with probability *a*, same letter with probability *s*, otherwise a random letter. Each letter becomes one of B2's own homophones with probability *q*, otherwise any DoI word with that initial. A few out-of-range numbers are added at B1's observed rate.

Fitted values: a = 0.15, s = 0.12, q = 0.6.

On statistics **not used in the fit** (1,000 simulations):

| Statistic | Observed | Model | z |
|---|---|---|---|
| Runs of ≥ 6 | 5 | 4.3 ± 1.9 | +0.4 |
| Distinct ratio | 0.76 | 0.77 ± 0.03 | −0.4 |
| Letters in runs | 51 | 29 ± 13 | +1.7 |
| Serial correlation | 0.12 | 0.00 ± 0.07 | +1.7 |
| **Longest run** | **17** | **7.8 ± 1.5** | **+6.1** |

**How specific is the numbering?** I computed the alphabet-step rate (z against 30 shuffles) under 3 numberings × offsets −60…+60, which is 363 combinations per target:
- **Part 1** peaks only at **Beale's printed numbering, offset 0** (z = 10.0). The next best is z = 4.0.
- **Part 2** has a maximum of z = 2.9: no numbering or offset gives it alphabetical structure.
- **B3** has a maximum of z = 4.3, at plain count with offset −44. That is an isolated value, about what 363 attempts produce by chance.

Everything except the single 17-letter *a*→*o* run comes out as a by-product of the process. That run is a **sustained, deliberate alphabet**: someone writing out the alphabet through the table, not an accumulation of independent slips. (Update 2026-12-05, M8.29, `results/lapse_models.md`: independent slips are rejected with power 0.75, but a persistent lapse of about ten letters fits as well as a planned alphabet, so "sustained" is supported and "deliberate" is not decidable from the letters.)

## 3. Interpretation and wall

- **B1 is not a DoI cipher with a classical twist** (§1).
- **B1 was built by someone holding B2's numbered DoI and its working table of homophones** (§2): the same numbering quirks, the same homophone choices, and alphabet-ordered table lapses.
- **B1 is two parts** (§2b):
  - **positions 0–206:** table work that includes a deliberately written-out alphabet;
  - **positions 207–519:** numbers in the same range with no DoI letter structure, no classical layer, and no English key found so far.
- **Two readings remain:**
  - **(a) Fabrication.** B1 was produced from B2's worksheet, by the pamphlet's author or by Beale himself as a decoy. This fits every observation.
  - **(b) A genuine message** that Beale encoded with the same table under a rule nobody has found. Under (b), the alphabetical lapses would have to be part of the plaintext or of a key, and no tested scheme produces English. Its probability is now small.
- **B3 has no tie to the DoI or to B2** (overlap z = 0.6, no runs beyond chance, nothing in the sweep). If B3 is genuine, it uses a different key or method entirely, and only the key search (M6) can settle it.
