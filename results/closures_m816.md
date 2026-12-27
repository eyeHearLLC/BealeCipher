# M8.16: cipher-side closures (H031, H062, H063, H064, H110, H126, H197, H198, H219)

Status: **done** (2026-12-05 01:10). Every row has a positive control with power at family-wise α = 0.01, a null, and a threshold saved before scoring. Each row records `prereg_written` / `written` before `scored` (`data/derived/closures_m816/*.json`). The pre-registered rules were written into this file at 2026-12-04 23:30, before any real-cipher scoring except H198, and are kept unchanged below. A coordinator restart killed the jobs at 23:25; the rows were resumed from the saved H031 nulls and finished 00:51. One threshold was crossed: H031 on B1, which then failed the held-out-halves check (A2) and is logged as a non-find. No find under `results/acceptance_rule.md`.

**Rerun 2026-12-10.** Every row was regenerated in a clean clone with the corrected Declaration numbering (`data/derived/doi_beale.json` of 2026-12-05: word 640 is "He", word 680 is "of"), and the figures below are from that run. Under the old numbering the modules rebuild the original results exactly (fixed seeds), so every difference traces to those two letters. H062, H197 and every B3 figure of H031 and H063 are identical. Changed, with no band or conclusion affected: H031 (B1's autokey peak was z 4.81 against 3.77 and is 4.44 against 3.78; its held-out halves were 1.98 / 2.27 and are 1.98 / 2.14, so it still fails A2; B1 part 2's threshold was 3.60; plaintext autokey k 1–7 power on B1 part 2 was 0.70), H110 (power was 0.085), H126 (merged parts: T was 2.66 against 3.38, p 0.086), H198 and H219 (third decimals). Against the thresholds frozen on 2026-12-04 the calls are the same. One call moved and was looked at more closely: H064's two DoI-key variants passed the joint check at p 0.017 and give p = 0 in this run. The call turns on a single replicate in 2,000, so a resolution check with 40,000 replicates per model was added (`beale.m816_h064_tail`, post hoc); it puts both on the passing side of 0.01 (0.024 and 0.051). The two generic-key variants are identical and pass, so H064 stays not excluded (see its section). Still no find.

Code: `beale/closures_m816.py` (runs everything, merges JSON), `beale/m816_common.py`, and one module per row, `beale/m816_h031.py` … `beale/m816_h219.py`, with the solvers in `beale/m816_layers.py`. Numbers: `results/closures_m816.json`. Intermediates: `data/derived/closures_m816/`. The machine was CPU-saturated; every job ran as one process with NUMBA_NUM_THREADS=2. The GPU backend had not passed parity, so it was not used.

To reproduce everything: `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closures_m816 all` (about 1.5 h on this loaded machine).

## Summary

| Row | Bottom line | Band (coverage below) | Key number |
|---|---|---|---|
| H031 | No classical second layer on the DoI decode reads as English. B1's plaintext-autokey peak fails A2. | closed: CTAK, Hill, rail fence, all keyed routes, PTAK k 8–20 (B1p2, B3; B1 0.93). Evidence against: PTAK k 1–7. Too weak: Playfair. | B1 T = 4.44 > 3.78, then A2 halves z 1.98 / 2.14 < 3 |
| H062 | No straddling checkerboard in the digit stream | closed, B1 / B1p2 / B3 | power 1.0; real T 3.25 / 3.45 / 3.39 < thr 3.95 / 4.01 / 3.68 |
| H063 | No null or separator set makes a DoI decode, and no set's spacing looks like word lengths | closed (A all; B for B1 and B1p2); evidence against (B on B3) | B3 part B power 0.58; all real T below thresholds |
| H064 | **A pair-avoiding genuine encoder is NOT excluded** by the pre-registered joint check. Its two generic-key variants pass; its two DoI-key variants sit on the 0.01 line, where a run of 2,000 replicates cannot settle the call, and 40,000 replicates put both on the passing side. It still misses coverage of 1–99 (DoI and scanner keys) and the x10–x19 crowding. | counter-model survives (power to reject F-like data 0.59–0.99) | joint p = 0.11 and 0.26 (generic keys); DoI key 0.017 in the first run of 2,000, 0 in this one, 0.024 and 0.051 on 40,000; tens χ² p ≤ 0.002 for all four |
| H110 | Nothing; untestable at 6 scorable letters | too weak | power 0.09 (part 1); part 2 power 0 |
| H126 | DoI: no exchange of B1's parts; keyless keyed transposition undetectable | closed (DoI exchange; DoI keyed columnar ≤ 12 via M5 + H031). Too weak (keyless). | keyless power ≤ 0.05 (sum statistic), = false-positive rate (key search) |
| H197 | A second-page fabricator fits B1 part 2's above-range numbers and their spacing, but the check cannot tell it from a long-key genuine scanner | too weak (as a discriminator) | joint p = 0.099; power vs G_scan_E 0.055 |
| H198 | jklm do use first homophones (p = 0.0028 under the model, post hoc); a run-wide first-homophone walk is excluded | closed (run-wide walk); jklm local episode confirmed | whole run 5/17, p = 0.056, power 0.94 at f = 0.5 |
| H219 | Reporting form filed; no periodicity; NCID not run (not installed offline; no web tools used) | periodicity: evidence against (B3), too weak (B1, B1p1, B1p2) | all periodicity T below threshold |

## Pre-registered decision rules (written 2026-12-04 23:30, before B1, B1 part 2 or B3 were scored for any row except H198)

Common to every row: family-wise α = 0.01. The numeric threshold is the 99th percentile of the family maximum over the row's null, computed and saved with a time stamp before the real ciphers are scored. Power = share of planted controls reaching that threshold. Bands (acceptance rule §C): ≥ 80% closed, 50–80% evidence against, < 50% too weak.

| Row | Statistic and family | Null | Control |
|---|---|---|---|
| H031 | Best mean quadgram after solving each layer (Playfair; plaintext autokey k 1–7 re-anchored / k 8–20; ciphertext autokey k ≤ 25; Hill 2×2; rail fence 2–10 rails, all phases; keyed columnar 9–12; alternating-direction keyed columnar 2–12; block permutation 2–12) on the DoI decode, Beale numbering (9) + plain count (8, no Playfair) = 17 variants; T = max z | the same solvers on 150 order shuffles | English → layer → B2-like DoI encoding, at B1, B1 part 2 and B3 lengths, 30 per layer and target |
| H062 | 45 row-digit pairs of a straddling checkerboard on the concatenated digits; mono solver; T = max z | 100 order shuffles | English under a random checkerboard, same digit length, 30 per target |
| H063 | (A) remove a candidate set (top-k, hundreds, teens, multiples of 10, last digit, rare-letter DoI words), decode the rest on the DoI, both numberings; (B) key-free word-length likelihood of the runs between members of each set, plus singles and a local search; T = max z per part | 1000 order shuffles (B: the local search re-run on each) | English with its spaces as separator numbers (A and B) or with random nulls (A), 60 per target |
| H064 | Pair-avoiding genuine encoders (scanner and B2-like table; DoI key and generic keys) fitted to B3's 10 FIT statistics by ABC. Reject a model if the joint held-out check over the 22 held-out statistics other than the tens χ² has min-p < 0.01; the tens χ² (x10–x19 crowding) judged on its own | the model's own posterior-predictive replicates | power: pseudo-B3s from the fabricator F's posterior predictive; size: the model's own pseudo-data |
| H110 | Part-1 alphabet-walk log-likelihood of the letters the 6 part-1 above-range numbers get from DoI + document (Articles, Constitution, Bill of Rights, Farewell Address; gap none / title / signers + title; both numberings = 24 keys); T = max z | the document slid 1–600 words against the cipher | part-1 fabrication-model ciphers whose above-range numbers are document words with the walk's letter, 200 |
| H126 | (a) DoI: merges of B1's two parts (interleaved, either first, either reversed, cut 206/207, both numberings); (b) keyless: repeated-pair sums over each keyed columnar / block lag set; (b2) keyless key search maximizing R(1) over column orders, widths 2–12 | (a) 1000 shuffles; (b) 1000 shuffles (+ step walk for B3); (b2) 100 shuffles | (a) English de-interleaved into the parts; (b, b2) English book ciphers at each target's reuse level and at B2's, transposed with a random key |
| H197 | Fabricator with a second page (F2) fitted to B1 part 2 (10 FIT statistics + count above 1312); reject if the joint held-out check over 26 held-out statistics (22 + adjacency, span and median of the above-range numbers; tens χ² on its own) has min-p < 0.01 | F2's posterior-predictive replicates | power: pseudo-data from the genuine long-key scanner G_scan_E fitted to B1 part 2; size: F2's own |
| H198 | Count of first-DoI-homophone numbers in jklm (post hoc), the 17-letter run, and all 51 run letters of part 1; exact Poisson-binomial tail; Bonferroni over 3 tests (p < 0.0033) | the part-1 fabrication model's own homophone choice (q = 0.6); B2's usage as a second null | a table walker taking the first homophone w.p. f = 0.5, 0.8, 1 |
| H219 | Reporting form; periodicity test: residue-class IoC excess for periods 2–30, T = max z | 1000 shuffles | periodic additive (period 2–30, offsets 0–99) on B2 and on a table cipher at the target's reuse level |

---

## H031: further classical second layers on the DoI decode

**Bottom line.** No layer turns B1, B1 part 2 or B3 into English. B1 crossed its threshold on plaintext autokey (z = 4.44 vs 3.78, family p = 0.007). The best score was −5.98 against English's ≈ −4.4. The peak comes from part 1 alone: part 1 gives z = 2.7 on its own and part 2 gives z = −0.9. It failed the held-out-halves check A2, with halves z = 1.98 and 2.14 against the required 3.0. It is the alphabet-walk structure of part 1 leaking through a flexible solver, not a message. It is logged as an A2 failure.

**Method.** The decode is the first letter of each DoI word under Beale's numbering (1312) and the plain count (1321), with numbers above the key dropped. The layers are the solvers in `beale/m816_layers.py`:
- **Ciphertext autokey (CTAK):** exhaustive.
- **Plaintext autokey (PTAK):** coordinate ascent with a unigram start. For k 1–7 each segment gets its own primer every 60 letters, because one DoI slip, or a z (no DoI word starts with z), corrupts the rest of a chain.
- **Hill 2×2:** the top 40 decryption rows by unigram fit, every invertible pair scored by quadgrams, at both digraph alignments.
- **Rail fence:** exhaustive.
- **Keyed routes:** exhaustive up to width 8, annealing above.
- **Playfair:** iterated annealing.

The null is 150 order shuffles per target with the same solvers. Controls are held-out English, put through the layer, then B2-like DoI encoding.

| Layer | B1 power | B1p2 power | B3 power | band (weakest) |
|---|---|---|---|---|
| Playfair | 0.37 (0.60) | 0.27 (0.53) | 0.33 (0.47) | too weak |
| plaintext autokey, k 1–7 | 0.83 (1.00) | 0.67 (1.00) | 0.77 (1.00) | evidence against |
| plaintext autokey, k 8–20 | 0.93 (1.00) | 0.97 (1.00) | 0.90 (1.00) | closed |
| ciphertext autokey, k ≤ 25 | 1.00 | 1.00 | 1.00 | closed |
| Hill 2×2 | 1.00 | 1.00 | 1.00 | closed |
| rail fence 2–10, all phases | 1.00 | 1.00 | 1.00 | closed |
| keyed columnar 9–12 | 1.00 | 1.00 | 1.00 | closed |
| alternating keyed columnar 2–12 | 1.00 | 1.00 | 1.00 | closed |
| block permutation 2–12 | 1.00 | 1.00 | 1.00 | closed |

In brackets: power if the reader knew a convention for z, so that only the 1% slips remain. This is a diagnostic only. Playfair is weak because the annealer is unreliable on 150–300 digraphs: clean ciphertexts were solved about 50% of the time in calibration.

| Target | T99 | real T | best variant | family-wise p |
|---|---|---|---|---|
| B1 | 3.78 | 4.44 → A2 fail | ptakS / Beale numbering | 0.007 |
| B1 part 2 | 3.74 | 2.64 | ptakL / plain count | 0.179 |
| B3 | 4.17 | 1.67 | ctak / plain count | 0.623 |

**Coverage.** First-letter extraction only (M5 covered 68 other extractions). Both numberings. Playfair on Beale's numbering only, digraph alignment 0. With M5 (affine, Vigenère/Beaufort ≤ 25, substitution, columnar 2–8) the classical single-layer battery on the DoI is complete except for Playfair, which is too weak.

**Reproduce.** `beale.m816_h031 ctrl | null | prereg | score`. The A2 follow-up is `beale.m816_h031_followup` (post hoc: written after the B1 score was known; fixed seeds; about 5 seconds). It writes `data/derived/closures_m816/h031_followup_A2.json`, and `closures_m816 all` runs it after the score step. Its logic: the k 1–7 search on one half of B1 (260 numbers) picks k; the other half is scored with k fixed and the primers and autokey kind re-solved, against 60 order shuffles of that half scored the same way; both directions. Part 1 and part 2 are each scored against 40 shuffles of their own.

## H062: straddling checkerboard on the digit stream

**Bottom line.** No row-digit pair gives English. **Closed** for B1 (1,336 digits), B1 part 2 (808) and B3 (1,505).

**Method.** The digits are concatenated and parsed for each of the 45 pairs {r1, r2}. Symbols beyond 26 (the punctuation cells) are dropped. Each parse is solved as a one-to-one substitution (number_maps `_mono`, 2 × 12k moves). T = max z over the 45 pairs; the null is 100 shuffles. The control is English under a random checkerboard, cut to the same digit length.

| Target | T99 | power (correct pair) | real T | best pair | p |
|---|---|---|---|---|---|
| B1 | 3.95 | 1.00 (0.87) | 3.25 | (0, 7) | 0.099 |
| B1 part 2 | 4.01 | 1.00 (0.97) | 3.45 | (2, 4) | 0.069 |
| B3 | 3.68 | 1.00 (0.80) | 3.39 | (0, 5) | 0.059 |

Best real decodes score −5.6 to −5.9 against −4.3 to −4.6 for solved controls.

**Coverage.** Checkerboards read from digit 0 of the concatenated numbers, 8 + 20 cells. Not covered: checkerboards with an additive or transposition stage (VIC- or Nihilist-type). The scheme is anachronistic for 1822 anyway.

**Reproduce.** `beale.m816_h062`.

## H063: nulls and word separators

**Bottom line.** No candidate null or separator set, once removed, makes the DoI decode read better than shuffles (part A). No set's spacing resembles English word lengths (part B).

**Method.**
- **Part A (DoI):** remove a candidate set, then decode the rest. The sets are:
  - top-k frequent numbers, k = 1–12;
  - hundred-blocks, and numbers above 1312;
  - the x10–x19 teens;
  - multiples of 10, and last digit 0–9;
  - numbers whose DoI word starts with each rare letter or rare-letter group.
  
  This gives 31–36 sets × 2 numberings.
- **Part B (key-free):** the log-likelihood ratio of English word lengths against random spacing, over:
  - the runs between members of each structured set;
  - each number used ≥ 4 times, on its own;
  - a local add/remove search over all numbers used ≥ 3 times.
- **Null:** 1000 shuffles; the search is re-run on each.
- **Controls:** English with its spaces written as numbers from a planted set, or with random nulls inserted at 10–30% (part A). Part B letters use a generic key at the target's reuse level.

| Target | A: T99 / power / real T | B: T99 / power (structured, arbitrary) / real T | Band |
|---|---|---|---|
| B1 | 3.43 / 1.00 / 2.05 | 4.18 / 0.93 (0.93, 0.95) / 2.81 | closed, closed |
| B1 part 2 | 3.31 / 1.00 / 1.85 | 3.83 / 0.83 (0.78, 0.95) / 3.05 | closed, closed |
| B3 | 3.30 / 1.00 / 1.55 | 4.52 / 0.58 (0.53, 0.70) / 4.05 (p = 0.057, ld4) | closed, evidence against |

Two structural notes. Separators would be about 18% of tokens. B3's top 10 numbers make up only 14.2% of it, and its most used number appears 13 times. So no small separator set fits B3. Any separator set there would have to be spread over many numbers.

**Coverage.** Value-defined sets only (top-k, ranges, digits, rare DoI letters) plus the part-B search. Separator sets defined by context (for example "the number after a repeat") are not covered. Removing a set and decoding the rest on any key other than the DoI is the keyless solver's ground (M8.9).

**Reproduce.** `beale.m816_h063`.

## H064: a genuine encoder that never repeats a pair (the strongest genuine counter-model)

**Bottom line.** Given every habit F has, plus hard pair avoidance, hundred-mark jumps and novelty, the two genuine encoders on a generic key **pass** the pre-registered joint held-out check (22 statistics, tens χ² excluded): p = 0.11 (scanner) and 0.26 (table) ≥ 0.01. For the two on the DoI key the pre-registered run of 2,000 replicates cannot settle the call. Their worst statistic is coverage of 1–99, and the min-p check returns 0 when no replicate lies beyond B3 on it and about 0.017 when one does. In the run of 2026-12-04 exactly one did in each DoI variant (p = 0.017, pass). In this run, redrawn on the corrected numbering, none does (p = 0, which reads as rejected). A resolution check with 40,000 replicates per model (`beale.m816_h064_tail`, post hoc, 2026-12-10; row `h064_tail` of the JSON) gives p = 0.024 (DoI scanner) and 0.051 (DoI table), both ≥ 0.01, and a fresh run of 2,000 passes in 35 and 39 of 40 repeats. Those figures count a replicate that ties B3's coverage (92 of 99), as the check is written. The score step reads its replicates from single-precision files, where an exact tie no longer compares equal and is dropped; counted that way the 40,000 give 0.015 and 0.022, and 26 and 27 of 40 repeats pass. Either way all four variants are on the passing side of 0.01, the DoI pair narrowly. The check had power 0.59–0.99 to reject F-generated pseudo-B3s, at a size of 0.005–0.025.

The R1 argument ("only 2 repeated pairs", predictive factor ≥ 500 in `results/B3_fabrication_model.md`) therefore **does not separate fabrication from a deliberate pair-avoider**. Two things still do, and neither is decisive alone:
- **Coverage of 1–99.** B3 uses 0.93 of the numbers 1–99. PA predicts 0.72–0.83, p < 0.001 (DoI scanner, DoI table), 0.008 (generic scanner) and 0.058 (generic table).
- **The x10–x19 crowding.** The tens χ² p is ≤ 0.002 for all four models, as for every model before, fabrication included.

On the FIT statistics, the pair-avoiding table encoders fit B3 better than F: BF(F : PA) is 0.04 for the DoI table and 0.12 for the generic table at ε = 2.5. For the scanners it is 0.31 (DoI key) and 2.1 (generic key).

| Model (key) | ESS / ε | p_pair (median) | joint p (22) | all 23 | power vs F at 0.01 | failures p < 0.05 |
|---|---|---|---|---|---|---|
| PA_scan_gen (generic) | 116 / 3.75 | 0.85 | 0.11 | 0.025 | 0.59 | tens 0.002, coverage 0.008, top-10 0.032, reuse gap 0.046 |
| PA_scan_doi (DoI) | 199 / 3.25 | 0.85 | 0 of 2,000 (0.024 on 40,000) | <0.001 | 0.77 | tens <0.001, coverage <0.001 |
| PA_table_gen (generic) | 179 / 3.0 | 0.85 | 0.26 | <0.001 | 0.99 | tens <0.001, big down-jumps 0.02, top-10 0.033 |
| PA_table_doi (DoI) | 276 / 3.0 | 0.85 | 0 of 2,000 (0.051 on 40,000) | <0.001 | 0.90 | tens <0.001, coverage <0.001 |

R1: B3 has 2 repeated pairs; PA predicts 5–7 ± 4–6 (p 0.49–0.68).

**Status.** H064 is **not closed**: the counter-model survives the pre-registered test, the generic-key variants in every run and the DoI-key variants narrowly (resolution check above). It rests on a model that also has to be lucky on coverage and cannot make the crowding. The ledger should downgrade "every genuine encoder fails the reuse checks" to "every genuine encoder that does not deliberately avoid repeating pairs fails them". The remaining evidence for fabrication on B3's reuse is coverage of 1–99 (p < 0.001 against the DoI-key variants, 0.008 against the generic scanner, 0.06 against the generic table). The crowding is unexplained by both sides.

**Caveats.**
- Rejection ABC with one importance round (100k + 100k per model). ε was widened to 3.0–3.75 to reach ESS ≥ 100, against 2.5 for F in the original. These wider posteriors make the predictive checks conservative, that is, kinder to PA.
- Power and size use the posterior fitted to B3, without refitting each pseudo-dataset.

**Reproduce.** `beale.m816_h064 all`, then `beale.m816_h064_tail` (the resolution check, about a minute). The tables are cached as `data/derived/closures_m816/h064_B3_*.npz`.

## H110: B1's above-range numbers continue into a following document

**Bottom line.** No key gives the 6 scorable letters a walk-consistent reading: T = 1.94 against a slide threshold of 2.62, p = 0.28, best key Constitution / no gap / plain count. **Too weak**: power 0.09.

**Method.** 24 keys: the DoI followed by one of four documents, with nothing, the title, or the signers and the title in between, under both numberings. The documents are the Articles of Confederation, the Constitution and the Farewell Address (PG 11314, Richardson vol. 1, local HF copy; that volume prints the DoI, its signers, the Articles and the Constitution in that order) and the Bill of Rights (PG 2).

Only part 1's six numbers (positions 3, 8, 33, 153, 170, 171) can be scored, by the alphabet-walk model. Part 2's five (390, 391, 442, 454, 495) carry no letter structure on any key, so their power is 0 by construction; their letters are listed per key in the JSON.

"All of B1": no key changes part 1's run structure (5 runs, 51 letters, longest 17) except Constitution / title / Beale numbering, which adds one 6-letter run. That is one key of 24, unremarkable. The Bill of Rights (470 words) leaves 1949–2906 without a word.

**Reproduce.** `beale.closures_m816 docs`, then `beale.m816_h110`.

## H126: keyed transposition

**Bottom line.**
- **(a) On the DoI.** Transposing the numbers is the same as transposing the decode letters. So DoI-keyed columnar of width ≤ 12 is **closed**: M5 covered widths 2–8 and H031 covered 9–12, alternating routes and block keys, all with power 1.0. B1's parts merged (interleaved, either first, either reversed, cut 206/207): T = 2.53 against 3.40, p = 0.126, power 1.0, so **closed**.
- **(b) With an unknown key.** **Too weak**, honestly:
  - The repeated-pair lag-set statistic has power 0.00–0.05 at B3, B1 and B1 part 2 reuse levels, and also only 0.05 at B2's, against false positives of 0–7.5%.
  - The key search maximizing R(1) over column orders flags untransposed book ciphers as often as transposed ones (power = false-positive rate: 0.92 at B2's level, 0.16–0.72 at the targets'). It detects book-cipher bigram reuse, not the transposition.
  - Real ciphers: all below threshold. B3 key search T = 3.21 against 4.15; B1 part 2 1.88 against 5.58; B1 0.64 against 4.11. Lag-set T is 0.78–1.52 against 3.29–3.36, with the step-walk null for B3 agreeing.
  - Informative side result: at their own thresholds, untransposed table ciphers at B3's level exceed the threshold 56–72% of the time. B3 does not, consistent with its R1 deficit (H064).

**Reproduce.** `beale.m816_h126`.

## H197: a fabricator with a second page, for B1 part 2

**Bottom line.** F2 (F plus a second page beyond the first, entered at a restart) fitted to B1 part 2 reproduces:
- the count above 1312 (p 0.83);
- the one adjacent pair (p 0.83);
- the span (p 0.97);
- the median above-range value (p 0.43);
- the maximum, 2906 (p 0.083; F failed it at 0.024).

Joint check over 26 statistics: p = 0.099, so it "reproduces" under the pre-registered rule. Still failing: ACF lag 3 (p 0.007), last-digit χ² (0.026), multiples of 10 among distinct numbers (0.049), and tens χ² (< 0.001). The posterior has a second-page share q2 ≈ 0.03 and page 2 length ≈ 770 [147, 2237].

**Band: too weak** as a discriminator. The same check rejects pseudo-data from the genuine long-key scanner G_scan_E (fitted to B1 part 2, Lmax 3500) only 5.5% of the time, at a size of 1%. So "a second-page fabricator fits" says nothing against a genuine long key.

**Reproduce.** `beale.m816_h197`.

## H198: Pelling's first-homophone observation

**Bottom line.** Positions 197–200 (j, k, l, m = 120, 305, 42, 58) are each letter's lowest DoI number (Beale numbering). The part-1 model's own homophone choice (q = 0.6 B2 homophone, else uniform) gives these 0.34, 0.70, 0.073 and 0.163. All four together: p = 0.0028. That is below the Bonferroni 0.0033, but the test is post hoc (Pelling picked jklm because it looked striking). Under B2's own usage frequencies, p = 0.013.

A table walk predicts first homophones along the whole run, and the run does not show them:

| Test | first homophones | expected | p (model) | p (B2 usage) | power at f = 0.5 / 0.8 |
|---|---|---|---|---|---|
| jklm (post hoc) | 4 / 4 | 1.28 | 0.0028 | 0.013 | 0.18 / 0.55 |
| 17-letter run | 5 / 17 | 2.38 | 0.056 | 0.28 | 0.94 / 1.00 |
| all 51 part-1 run letters | 6 / 51 | 4.81 | 0.34 | 0.85 | 1.00 / 1.00 |

Post hoc and descriptive only: f through n use rank 0 or 1 nine times out of 17, against 3.9 expected (p = 0.003). The ranks along the run are a 16, b 12, c 7, d 10, e 2, f 1, g 1, h 0, i 5, i 1, j 0, k 0, l 0, m 0, m 6, n 1, o 7.

**Reading.** A run-wide "first column of the table" walk is **closed** (power 0.94). The writer looked up the middle of the run (f–n) almost at the top of the DoI, and k has only 4 DoI words. That fits someone scanning the DoI from word 1 for each letter (B2's early-word habit), a habit the uniform-choice fabrication model leaves out. It is a refinement of the model, not evidence against it.

**Reproduce.** `beale.m816_h198` (exact; seconds).

## H219: Callimahos-style reporting form

**NCID was not run.** It is not installed in this environment (no offline package), and no cipher data were sent to any web tool (NCID or dCode).

| | B1 | B1 part 1 | B1 part 2 | B2 | B3 |
|---|---|---|---|---|---|
| numbers / distinct | 520 / 298 | 206 / 156 | 314 / 215 | 763 / 180 | 618 / 263 |
| distinct ratio | 0.573 | 0.757 | 0.685 | 0.236 | 0.426 |
| range; above 1312 | 1–2906; 11 | 1–2160; 6 | 2–2906; 5 | 1–1005; 0 | 1–975; 0 |
| singletons / max uses / top-10 share | 177 / 8 / 0.117 | 117 / 5 / 0.150 | 154 / 7 / 0.150 | 43 / 18 / 0.187 | 124 / 13 / 0.142 |
| IoC of numbers (× distinct) | 0.0031 (0.92) | 0.0031 (0.48) | 0.0034 (0.73) | 0.0082 (1.47) | 0.0047 (1.23) |
| IoC of the DoI decode | 0.085 | 0.070 | 0.098 | 0.068 | 0.092 |
| DoI-decode quadgram | −7.23 | −7.68 | −6.92 | −4.22 | −7.31 |
| repeated 2-grams / 3-grams | 1 / 0 | 1 / 0 | 0 / 0 | 39 / 3 | 2 / 0 |
| doubled numbers | 0 | 0 | 0 | 0 | 0 |
| serial correlation / up-steps | 0.25 / 0.56 | 0.12 / 0.55 | 0.33 / 0.57 | 0.04 / 0.53 | 0.62 / 0.61 |
| last-digit χ²; multiples of 10 | 47.4; 0.131 | 22.9; 0.160 | 36.8; 0.112 | 80.2; 0.170 | 38.1; 0.052 |
| periodicity T / T99 (power: B2-based, table) | 1.61 / 3.80 (1.0, 0.29) | 1.42 / 4.41 (0.38, 0.00) | 2.84 / 3.95 (0.74, 0.05) | — | 2.89 / 3.77 (0.98, 0.67) |

The IoC of the DoI decode is about 0.087 for random DoI positions and about 0.066 for English.

**Classification reasoning.**
- All five use 156–298 distinct symbols up to 975–2906. So they are homophonic, book or code systems, not 26-letter substitutions or transpositions of letters.
- **B2** shows the book-cipher signature: low distinct ratio, 39 repeated pairs, an English decode on the DoI.
- **B1 part 1** decodes on the DoI to alphabet runs: table work (M5 §2b).
- **B1 part 2 and B3** have the reuse level of a book cipher but almost none of its pair repeats, and no DoI letter structure. With M5–M8 they classify as book-cipher-like numbers with no key found, which the fabrication models explain at least as well (H064 shows a deliberate pair-avoider is the one genuine alternative left).
- No periodicity in any cipher. Power is good only at B2's reuse level and at B3's (0.98 / 0.67); B1 part 1 and B1 part 2 are too short or too flat (too weak).

**Reproduce.** `beale.m816_h219`.

## For the ledger (coordinator)

- **H031:** closed except Playfair (too weak) and PTAK k 1–7 (evidence against). B1's PTAK hit failed A2; log it as an A2 failure.
- **H062:** closed.
- **H063:** closed; B3 part B is evidence against.
- **H064:** counter-model survives, its DoI-key variants only narrowly. The B3 fabrication verdict should cite coverage of 1–99 and not R1 against pair-avoiders.
- **H110:** too weak.
- **H126:** DoI closed; keyless too weak.
- **H197:** too weak.
- **H198:** run-wide walk closed; jklm local episode confirmed, post hoc.
- **H219:** filed; NCID not run.
