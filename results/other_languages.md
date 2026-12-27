# Non-English plaintext: Spanish, French, German, Latin, Italian, Dutch

Status: **done** (2026-12-04). Code: `beale/other_languages.py`. Numbers: `results/other_languages.json`. Per-language models, held-out text and raw solver runs: `data/derived/other_languages/`.

*Regenerated 2026-12-10* with the corrected DoI numbering (`data/derived/doi_beale.json` of 2026-12-05: word 640 is "He", not "legislature"; word 680 is "of", not "acts"). Only test 2 reads the numbering. B1 uses 680 once, in part 2; B3 uses neither number. A shifted reading changes only where a number plus the offset lands on 640 or 680 (12 of the 63 readings for B1, 10 for B1 part 2, 6 for B3). The earlier values were: largest z 3.42 (B1), 3.20 (B1 part 2) and 2.69 (B3); Beale-numbering z, Spanish to English, +2.05, +1.09, +1.38, +0.54, +1.28, +1.66, +0.49 (B1) and +0.35, +0.35, +1.52, +0.16, +0.75, +1.53, +0.44 (B1 part 2); largest fraction 0.065. The positive controls are the same at the precision shown, and tests 1 and 3 reproduce exactly. With the earlier numbering file the stored test 2 reproduces exactly, so the two letters account for every difference. No conclusion changes.

```
.venv/bin/python -m beale.other_languages corpus        # ~1 min: models + held-out text
.venv/bin/python -m beale.other_languages models        # test 1
.venv/bin/python -m beale.other_languages book          # test 2 + positive controls (~10 s)
.venv/bin/python -m beale.other_languages homophonic es  # test 3, one language per process (~10 min)
.venv/bin/python -m beale.other_languages cost          # timing for the scan-cost estimate
.venv/bin/python -m beale.other_languages report        # merges test 3 into the JSON
```

Every earlier test scored decodes with the English model. Here each cipher is tested against six other languages, with English rerun alongside as a reference.

## Summary

| Hypothesis | B1 | B1 part 2 | B3 | B1 part 2 + B3, shared key |
|---|---|---|---|---|
| **DoI book cipher**, any of the 6 languages (Beale's numbering, plain counts, offsets ±30) | **excluded** | **excluded** | **excluded** | — |
| **Unknown English key**, Spanish | not tested (no power at 520, M4) | **no power: says nothing** | weak power; real B3 shows no lift; 2.5 : 1 against, **inconclusive** | about 14 : 1 against |
| Unknown English key, French | | no power | about 9 : 1 against | about 8 : 1 against |
| Unknown English key, German | | no power | about 9 : 1 against (parametric tail: ~180 : 1) | about 19 : 1 against |
| Unknown English key, Latin | | no power | about 5 : 1 against (power only 0.40) | about 10 : 1 against |
| Unknown English key, Italian | | no power | about 8 : 1 against | about 10 : 1 against |
| Unknown English key, Dutch | | no power | about 14 : 1 against | about 10 : 1 against |
| English (reference; matches M4 and M7) | | no power | 2.6 : 1 against | about 7 : 1 against |

The key-free odds are the most conservative of three estimates (§3). The parametric estimates are larger, up to ~180 : 1.

- **Book cipher on the Declaration:** no language works. The positive controls show what a real case would look like. A Spanish or French message encoded on the DoI exactly as B2 was scores z = 18–25 under its own language. With a quarter of the numbers corrupted it still scores z ≥ 5.4, detected in every control. The real ciphers' best z over 441 tests per cipher is 3.32 (Bonferroni 5% threshold: 3.69). Their Beale-numbering decodes get at most 6.6% of the way from shuffled letters toward any language.
- **Key-free:**
  - Nothing is detected for any cipher or language. The best Bonferroni-corrected p is 0.74 (B1 part 2 + B3, Dutch).
  - B1 part 2 alone is below the power floor in every language (separation 0.1–1.1σ), so its result carries no information.
  - At B3's size, German, Dutch and French would usually have been seen (power 0.76–0.97); B3 shows less language than every one of their 20 simulations. Spanish, Italian and Latin have only coin-flip power at B3's size.
  - Combining B1 part 2 and B3 (if they share a key) gives power 0.64–0.99 in every language, and the pair shows no language.

## 1. Language models (test 1)

**Corpus.** The texts come from the local 2026 Project Gutenberg copy (`data/raw/hf_pgen`, 72 parquet files). A book is used only if GUTINDEX gives it exactly one language tag. Books are taken in a fixed random order and split by book: the first ~3 M letters (at most 250 k per book) are held out, and the next ~25 M (at most 1.5 M per book) train the model. Latin has only 70 usable tagged books, so its model has 12 M letters. Tables are built as in `beale/ngram.py`: counts + 0.01, log10.

**Paragraph filter.** Many non-English Gutenberg books carry English introductions, notes or vocabularies. A paragraph is kept if:
- it has at least 10 words;
- at least 15% of its words are the language's own function words (Latin: 10%);
- its share of unambiguous English function words is less than 30% of that.

**Letter folding.** The plaintext must be spelled with the 26 letters a key text can supply.
- Accents and diacritics are dropped: á→a, ç→c, ë→e.
- Spanish **ñ→n**, the usual substitution when no tilde is available.
- German **ä/ö/ü→ae/oe/ue** and **ß→ss**. This is the standard German transliteration; folding to bare a/o/u would produce spellings no German writer used.
- In every language: æ/œ→ae/oe, long s→s, ø→o, þ→th.
- Letters with no Latin base (Greek or Cyrillic quotations) are dropped. `m6_keysearch._Fold` maps them to x instead, which is right for counting word initials but wrong for a plaintext letter stream.

| Language | Train books | Train letters | Held-out books | Held-out letters | Text kept by filter |
|---|---|---|---|---|---|
| Spanish | 85 | 25.0M | 14 | 3.2M | 0.96 |
| French | 73 | 25.2M | 18 | 3.1M | 0.95 |
| German | 84 | 25.2M | 15 | 3.2M | 0.93 |
| Latin | 48 | 11.9M | 21 | 3.0M | 0.73 |
| Italian | 76 | 25.1M | 14 | 3.0M | 0.95 |
| Dutch | 90 | 25.2M | 18 | 3.1M | 0.95 |
| English | (beale/ngram.py) | 23.2M | 17 (not in the period corpus) | 3.2M | 0.91 |

**Sanity check.** Mean quadgram log10-probability of 300 held-out 600-letter windows of each language (rows) under each model (columns):

| text \ model | Spanish | French | German | Latin | Italian | Dutch | English | Same letters shuffled, own model |
|---|---|---|---|---|---|---|---|---|
| Spanish | **−4.02** | −4.89 | −5.53 | −4.81 | −4.72 | −5.41 | −5.23 | −6.58 |
| French | −4.95 | **−4.04** | −5.31 | −4.71 | −4.93 | −5.19 | −5.04 | −6.55 |
| German | −5.85 | −5.62 | **−3.98** | −5.72 | −5.78 | −4.85 | −5.49 | −6.69 |
| Latin | −5.07 | −5.01 | −5.54 | **−4.22** | −4.96 | −5.52 | −5.32 | −6.35 |
| Italian | −4.70 | −4.92 | −5.46 | −4.74 | **−4.03** | −5.33 | −5.18 | −6.48 |
| Dutch | −6.10 | −6.01 | −5.30 | −6.19 | −6.13 | **−4.02** | −5.78 | −6.58 |
| English | −5.77 | −5.54 | −5.54 | −5.65 | −5.90 | −5.36 | **−4.18** | −7.00 |

- Every language scores best under its own model, by 0.67 to 1.28 per quadgram over the next best. The closest pairs are Spanish/Italian/Latin and German/Dutch.
- Language identification by the best-scoring model is correct for 97–100% of windows at 100, 300 and 600 letters:

  | Window | es | fr | de | la | it | nl | en |
  |---|---|---|---|---|---|---|---|
  | 100 | 0.997 | 0.993 | 1.000 | 0.987 | 0.967 | 1.000 | 1.000 |
  | 600 | 1.000 | 0.993 | 1.000 | 0.997 | 0.970 | 1.000 | 1.000 |

  The few misses are mostly windows that really are in another language, such as Latin quotations inside Italian books.

## 2. Book cipher on the Declaration (test 2)

**Variants.** 63 ways of reading a letter from number *n*:
- word *n*'s initial under Beale's printed numbering (`doi_beale.json`);
- the plain word count, with hyphenated words joined or split (`beale.doi.numbering`);
- word *n + k* under Beale's numbering, for k = −30…+30.

**Scoring.** Each decode is scored under each of 7 models against 400 order-shuffles of itself. That makes 441 tests per cipher, with a Bonferroni 5% threshold of z = 3.69. Since a book cipher's decoded letters are the plaintext, a non-English message keyed to the DoI would score near that language's own level (about −4.0).

**Positive controls.** Held-out text of each language was encoded on the DoI as B2 was: each letter becomes a random DoI word number with that initial. The DoI has no z, a single q, x and y, and two v's, so letters it lacks were replaced first (z→s, q→c, …).

| Control (n = B3 size 618 / B1 part 2 size 314) | z under own language, mean (min) | Detected at Bonferroni | Own language ranks first | Same cipher read at offset +7 |
|---|---|---|---|---|
| Spanish, clean (30 each) | 25.4 (22.3) / 18.0 (15.5) | 100% | 100% | z ≈ 0 |
| Spanish, 25% of numbers corrupted | 13.3 (10.0) / 9.7 (7.9) | 100% | 100% | z ≈ 0 |
| French, clean | 24.4 (20.6) / 18.0 (15.4) | 100% | 100% / 97% | z ≈ 0 |
| French, 25% corrupted | 12.3 (10.5) / 8.5 (5.5) | 100% | 100% / 97% | z ≈ 0 |
| German, Latin, Italian, Dutch, English, clean (10 each) | 24–27 / 17–20 (min 15.2) | 100% | 90–100% | z ≈ 0 |
| Same, 25% corrupted | 11.5–13.6 / 8.8–10.4 (min 6.2) | 100% | 100% | z ≈ 0 |

**Real ciphers.** z of the Beale-numbering decode under each language, and the largest z over all 441 tests:

| | Spanish | French | German | Latin | Italian | Dutch | English | Max of 441 (Bonferroni 3.69) |
|---|---|---|---|---|---|---|---|---|
| B1 | +2.06 | +1.04 | +1.47 | +0.63 | +1.35 | +1.68 | +0.46 | 3.32 (offset +28, Spanish) |
| B1 part 2 | +0.37 | +0.41 | +1.57 | +0.26 | +0.77 | +1.56 | +0.41 | 3.13 (offset +28, Spanish) |
| B3 | −0.95 | −0.35 | +0.27 | +0.37 | −0.33 | +0.26 | −0.90 | 2.70 (offset +23, French) |

The decoded text scores −6.9 to −7.8 under every model. A real message would score about −4.0, and even the 25%-corrupted controls score −5.4 to −5.7 under their own language. Measured as the fraction of the way from shuffled to the language's own level, the decodes reach at most 0.066 (B1 part 2, Dutch). B1's mildly positive z under every model is partly its Gillogly alphabet runs (`abcdefghiijklmmno`): masking the five runs lowers each z by 0.4–0.9 (Spanish 2.1 → 1.2). What remains is within noise.

**Verdict:** B1, B1 part 2 and B3 are not Spanish, French, German, Latin, Italian or Dutch text keyed to the Declaration under Beale's numbering, the plain counts, or any offset up to ±30. This test has ample power.

## 3. Key-free homophonic solve (test 3)

**Solver.** This is M4's annealer kernel (`homophonic._anneal`, imported unchanged). It is fed each language's quadgram table and letter frequencies through `other_languages.solve`. The book-cipher prior (β = 0.15) stays on English word initials, since the key text is taken to be English. Settings are M4's: 6 restarts × 3 M moves, λ = 1, t0 = 0.03.

**Calibration per language and size.** Each of 20 genuine simulations works as follows:
- the plaintext is a held-out window of that language;
- the key is English period prose (`m3_models.INIT`), with length tuned so the number of distinct symbols matches the real cipher;
- each letter gets a random homophone, and a letter missing from the key falls back to a substitute letter.

Each genuine simulation is solved together with one order-shuffled copy of itself. The real cipher is then solved once, with 20 order-shuffles of it as its null.

**Columns in the tables below:**
- *Lift* = solver score of a genuine simulation minus that of its shuffled copy.
- *Separation* = mean lift ÷ the null sd of "real − mean of its 20 shuffles".
- *Power* = chance that a genuine cipher of this language and size exceeds the one-sided 5% null threshold.
- *Odds against* is the most conservative of three estimates:
  - a Gaussian likelihood ratio;
  - the same ratio with Student-t (4 df) tails on the genuine side;
  - an assumption-light tail count: P(null ≤ observed) ÷ P(genuine ≤ observed), with the genuine side estimated from the real cipher's rank among the 20 simulations. This count cannot exceed about 42 with 20 simulations.
- The last column gives the parametric figure (minimum of the Gaussian and t estimates).

### B3 (n = 618, k = 263)

| Language | Key words | Letters recovered | Lift (genuine) | Separation | Power | Real − own shuffles | Rank among 20 genuine | Odds against (conservative) | Parametric |
|---|---|---|---|---|---|---|---|---|---|
| Spanish | 495 | 0.19 | +0.065 ± 0.042 | 1.8σ | 0.56 | +0.014 (+0.39σ) | 3/20 | 2.5 | 3 |
| French | 537 | 0.27 | +0.057 ± 0.028 | 2.3σ | 0.76 | −0.019 (−0.80σ) | 0/20 | 8.9 | 47 |
| German | 520 | 0.34 | +0.123 ± 0.040 | 3.5σ | 0.97 | −0.029 (−0.82σ) | 0/20 | 8.7 | 183 |
| Latin | 484 | 0.15 | +0.046 ± 0.035 | 1.4σ | 0.40 | −0.017 (−0.52σ) | 0/20 | 5.4 | 5 |
| Italian | 467 | 0.17 | +0.051 ± 0.026 | 1.8σ | 0.56 | −0.007 (−0.25σ) | 0/20 | 8.0 | 8 |
| Dutch | 504 | 0.36 | +0.092 ± 0.045 | 2.5σ | 0.81 | −0.016 (−0.45σ) | 0/20 | 13.7 | 47 |
| English (reference) | 384 | 0.17 | +0.041 ± 0.033 | 1.5σ | 0.43 | +0.002 (+0.08σ) | 3/20 | 2.6 | 3 |

### B1 part 2 (n = 314, k = 215)

| Language | Key words | Letters recovered | Lift (genuine) | Separation | Power | Real − own shuffles | Rank | Odds against |
|---|---|---|---|---|---|---|---|---|
| Spanish | 805 | 0.11 | +0.014 ± 0.032 | 0.7σ | 0.24 | −0.012 (−0.60σ) | 4/20 | 1.3 |
| French | 948 | 0.17 | +0.002 ± 0.025 | 0.1σ | 0.06 | −0.005 (−0.20σ) | 8/20 | 0.8 |
| German | 951 | 0.20 | +0.026 ± 0.028 | 1.1σ | 0.30 | +0.010 (+0.41σ) | 5/20 | 1.2 |
| Latin | 828 | 0.09 | +0.007 ± 0.021 | 0.3σ | 0.09 | +0.008 (+0.33σ) | 9/20 | 0.7 |
| Italian | 811 | 0.10 | +0.002 ± 0.017 | 0.1σ | 0.07 | +0.012 (+0.64σ) | 14/20 | 0.8 |
| Dutch | 969 | 0.18 | +0.005 ± 0.024 | 0.2σ | 0.07 | +0.001 (+0.04σ) | 8/20 | 0.8 |
| English (reference) | 630 | 0.11 | +0.016 ± 0.026 | 0.8σ | 0.19 | +0.004 (+0.17σ) | 7/20 | 1.1 |

**No power in any language.** With 314 numbers and 215 symbols (1.5 uses per symbol), genuine ciphers are as hard to tell from noise as shuffles are. The odds of about 1 : 1 mean only that the test cannot see a language here; they are no evidence for or against one.

### B1 part 2 + B3 as one cipher, assuming a shared key (n = 932, k = 353; as in M7 §8)

| Language | Key words | Letters recovered | Lift (genuine) | Separation | Power | Real − own shuffles | Rank | Odds against (conservative) | Parametric |
|---|---|---|---|---|---|---|---|---|---|
| Spanish | 614 | 0.22 | +0.103 ± 0.039 | 3.7σ | 0.97 | −0.012 (−0.44σ) | 0/20 | 13.8 | 167 |
| French | 624 | 0.29 | +0.074 ± 0.034 | 2.5σ | 0.80 | −0.025 (−0.84σ) | 0/20 | 8.5 | 58 |
| German | 615 | 0.34 | +0.126 ± 0.045 | 4.3σ | 0.99 | −0.003 (−0.10σ) | 0/20 | 19.3 | 144 |
| Latin | 567 | 0.16 | +0.056 ± 0.032 | 2.0σ | 0.64 | −0.020 (−0.73σ) | 0/20 | 9.8 | 28 |
| Italian | 574 | 0.19 | +0.082 ± 0.035 | 2.7σ | 0.85 | +0.015 (+0.50σ) | 1/20 | 9.7 | 10 |
| Dutch | 614 | 0.38 | +0.112 ± 0.043 | 3.7σ | 0.97 | +0.035 (+1.16σ) | 1/20 | 9.6 | 10 |
| English (reference) | 475 | 0.20 | +0.063 ± 0.028 | 2.5σ | 0.82 | +0.013 (+0.51σ) | 1/20 | 6.9 | 7 |

**Reproducing the English runs.** The English reference rows rerun M4 and M7 through the new code, with held-out English rather than training text as plaintext. They agree with the earlier results:

| | This run | Earlier |
|---|---|---|
| B3 separation | 1.5σ | M4: ~1.2σ |
| B3 real z | +0.08 | M4: −0.3 |
| B3 odds against | 2.6 | M4: 3.2 |
| Joint lift | 0.063 ± 0.028 | M7: 0.065 ± 0.048 |
| Joint real z | +0.51 | M7: +1.1 |

**Correction for the number of languages** (6 non-English languages per cipher):

| Cipher | Best one-sided p (language) | Bonferroni-corrected p |
|---|---|---|
| B3 | 0.35 (Spanish) | 1.0 |
| B1 part 2 | 0.26 (Italian) | 1.0 |
| Joint | 0.12 (Dutch) | 0.74 |

Nothing is detected. Taken together, with an equal prior on the six languages and the conservative odds, the odds against "the plaintext is in some one of these six languages" are:

| Cipher | Odds against |
|---|---|
| B3 | 5.9 : 1 |
| B1 part 2 | 0.9 : 1 (no information) |
| B1 part 2 + B3 | 10.9 : 1 |

Spanish is the hardest language to rule out for B3 alone: its odds are 2.5 : 1, and the real B3's lift (+0.39σ) is its highest in any language. That is still well below the Spanish simulations' mean of 1.8σ.

**Why German, Dutch and French have more power.** Their quadgram structure is more predictable, so the solver recovers more of a genuine cipher at the same size:
- German and Dutch: 34–38% of letters recovered at B3's size;
- English, Spanish and Italian: 17–19%;
- Latin: 15%.

Latin's lower figure partly reflects its smaller and more mixed training corpus.

## 4. Verdict per language and cipher

- **Spanish**
  - Not a DoI book cipher, for any of the three ciphers.
  - With an unknown English key:
    - B1 part 2: no power.
    - B3: weak power (0.56), and the real B3 shows no lift: **inconclusive**, 2.5 : 1 against. This is the same footing English had in M4.
    - B1 part 2 + B3 under one key: about 14 : 1 against, at power 0.97.
- **French**
  - Not a DoI book cipher.
  - B1 part 2: no power.
  - B3: about 9 : 1 against, at power 0.76.
  - Joint: about 8 : 1 against.
- **German**
  - Not a DoI book cipher.
  - B1 part 2: no power.
  - B3: at least 9 : 1 against. Power is 0.97, the real B3 falls below all 20 simulations, and the parametric estimate is ~180 : 1.
  - Joint: about 19 : 1 against.
- **Latin**
  - Not a DoI book cipher.
  - B1 part 2: no power.
  - B3: low power (0.40), 5 : 1 against: **too weak to say much**.
  - Joint: about 10 : 1 against.
- **Italian**
  - Not a DoI book cipher.
  - B1 part 2: no power.
  - B3: about 8 : 1 against, at power 0.56.
  - Joint: about 10 : 1 against.
- **Dutch**
  - Not a DoI book cipher.
  - B1 part 2: no power.
  - B3: about 14 : 1 against, at power 0.81.
  - Joint: about 10 : 1 against.
- **B1 as a whole** was tested only as a DoI book cipher, where it is excluded in every language. Key-free, M4 found no power at 520 numbers even for English. B1 part 1 is the Gillogly worksheet, not a message.

## 5. Caveats

1. **Simulated plaintext is prose.**
   - The pamphlet says B3 lists names and residences. Such a list has less redundancy than prose, so the true power is lower and all the odds against are overstated. This is the same caveat as M4 and M7, and it applies equally to every language.
   - Proper names (Spanish or otherwise) are also poorly predicted by any letter model.
2. **The key text is assumed to be English.**
   - Simulated keys are English period prose, and the solver's prior uses English word initials.
   - A key in the same language as the plaintext (a Spanish book for a Spanish message) was not simulated. Homophone counts would then follow, for example, Spanish initials. The prior's weight is small (β = 0.15), so the power figures should carry over roughly, but this is untested.
3. **The homophone choice is uniform and random,** as in M4. B2's encoder preferred early occurrences of each letter. Matching the symbol count controls most of the effect, but not all of it.
4. **Folding conventions.**
   - If a German writer wrote ä as a rather than ae, the German model is slightly mis-specified and loses a little power.
   - A Spanish message on a 26-letter key must still find q, z, ñ, v and y. The DoI supplies one q, no z, one y (by Beale's convention) and two v's, which is part of why the DoI controls needed substitutions.
5. **Corpus.** The texts are mostly 19th-century literary prose from Gutenberg, not the plain, practical language of a frontier party.
   - The Latin model has only 12 M letters, drawn from 48 books that include botanical and ecclesiastical Latin.
   - The filter dropped 27% of the Latin text, mostly English apparatus and verse.
6. **Odds estimates.**
   - Gaussian likelihood ratios reach 7,700 : 1 (German, B3), but that rests on the tail of a fitted normal curve.
   - The headline uses the minimum of the Gaussian, Student-t and rank-count estimates.
   - With 20 simulations, the rank count cannot show more than about 20–40 : 1. Stronger claims would need more simulations, roughly 10 minutes per language per 20.
7. **Extraction rules in test 2.** Test 2 used first letters only, under three numberings and offsets ±30. M5's other extraction rules (last, second or third letter; the letter stream) and second cipher layers were not rerun per language.

## 6. Cost of a full key-text scan with non-English plaintext

The key scan (`gutenberg_scan`, `hf_scan`) scores each candidate key text's word initials with the **English** quadgram model, so a Spanish or French plaintext under an unknown English key text would be missed. Catching it means rescoring the whole corpus with each language's model. Only the `quad` statistic depends on the language; the `alpha` alphabet statistic does not. The scan keeps no word-initial streams, so every book has to be read and tokenized again.

**Measured on this machine** (`cost`, 2 numba threads, with the main scan loading all cores):
- `slide_scores` costs **8.1 µs per word of key text** for the six passes the scan makes: B3, B1, B1 in-key, B1 part 2, plus B3 and B1 part 2 with hyphens split.
- Tokenizing costs 0.4 µs per word.

**Corpus size.** pgen's English books alone are 37,534 books and 14.2 G characters, about 2.4 G words. The scan covers about 63,500 English ids, so about 3–4 G words.

| | Estimate |
|---|---|
| Per language | 6.8–9.0 h on 2 threads (14–18 thread-hours) |
| All six languages | about 80–110 thread-hours, **about 8–11 h of wall time on all 10 cores**, once the current scan has finished |
| Only B3 and B1 part 2 (both hyphen conventions), the two targets that could be genuine messages | 64% of that, **about 5–7 h of wall time** |

**Other costs:**
- **Rereading the local parquet copies:** under an hour.
- **Books only on the mirror (~5,000):** need downloading again, about 1.5–2.5 h at the polite rate.
- **Per-language hit thresholds:** the noise z for the best start, about √(2 ln N), does not depend on the language. Each language still needs its own positive control, a few minutes each.
- **Non-English key texts:** a key in the plaintext's own language would mean scanning the ~12,000 non-English books as keys. That is about 0.7 G words scored under one model each, roughly 1.5 h on 2 threads.

This was not run.
