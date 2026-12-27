Status: done (2026-12-08). M8.66 (ledger H284): the smaller measurement gaps. Gap A (13 number rules rerun at alpha = 0.01) done; gap B (H156, H160, H162, H165 at 100 simulations) done; gap C (OCR rates from clean copies already held) done for what the held data can give. No download made. Numbers: `results/gaps.json`. Code: `beale/m866_gaps.py`. Designs and thresholds frozen and committed before the runs that used them (see Pre-registration).

# The smaller measurement gaps (M8.66, H284)

## Where we landed

- **All 50 number rules now have a 200-shuffle null and 20 controls on each of B3, B1 and B1 part 2.** The 13 rules M8.51 left out (`firstlast`, `stream2o0`, `stream2o1`, `stream3o0`, `stream3o1`, `div2` to `div9`; 39 cells) were rerun at M8.51's design, so the family null needs no union-bound term. T99 is 3.925 (B3), 4.195 (B1), 3.845 (B1 part 2), against M8.51's 3.96, 4.48, 3.94 with the 13 rules estimated. **One row changes band: H049** (floor(n/k), k = 8 and 9, on B1 part 2) goes from evidence against to **too weak to decide** (div9 9/20 = 0.45, Wilson 0.26 to 0.66; div8 12/20 = 0.60). Every other row keeps the band M8.51 gave it. No real cipher reaches alpha = 0.01 under any of the 50 rules; the best real cell is n mod 20 on B1 part 2 (z 3.73, family-wise p 0.015, T99 3.845).
- **H156 loses "closed".** With 100 genuine simulations instead of 20, German B3 at alpha = 0.01 has parametric power **0.71: evidence against** (empirical 66/100, Wilson 0.56 to 0.75). The first 20 simulations alone gave 0.88; the mean lift over all 100 is 0.109 against 0.123 for the first 20. **H160, H162 and H165 keep "closed" by point estimate** (0.88, 0.93, 0.92), and only **H162's interval supports it** (empirical 90/100, Wilson 0.83 to 0.95). H160 (85/100, 0.77 to 0.91) and H165 (84/100, 0.76 to 0.90) sit just under the 0.80 floor on the conservative count. Under a Bonferroni correction over the six languages only H162 stays closed (0.82); H156 falls to too weak to decide (0.48).
- **OCR rates: 37 of the 143 unmeasured texts now have a measured rate**, from clean Project Gutenberg copies the project already held (a sampled 8-gram sweep of all 49,077 books of the 2026 snapshot found them). American State Papers: 9 of 21 volumes measured (17 of 38 become 26 of 38; pooled events per word 1.14% becomes 1.23%; share of the row's words in measured volumes 49% becomes 72%). The SHSP: 8 of 13 volumes measured (1.69% events, 5.1% wrong initials, 60% of its words). Virginia books: 20 of 109 measured, pooled rates unchanged to 0.1 point. **No band moves**: no group reaches the closure rule (80% of words in measured texts at 1.25% or less). The matcher controls were not rerun at the new rates.
- **Hening volumes 3 and 4:** no Internet Archive scan of either exists by a metadata search of 2026-12-08; nothing held and nothing downloadable there (details under "What is still needed").

## Question

PLAN's pick-up item 8: which of the "smaller measurement gaps" can be closed without a download. (A) M8.51 reran 37 of 50 number rules at alpha = 0.01 and banded the other 13 from 10 stored controls against a union-bound threshold. (B) M8.51 left H156, H160, H162 and H165 closed by point estimate on 20 simulations, with Wilson lower bounds of 0.64 to 0.70. (C) The OCR rate was unmeasured for 21 of 38 American State Papers volumes, the SHSP, and 107 of 183 Virginia books, for want of a clean copy.

## Design

**A. Number rules.** M8.51's design, unchanged: per (rule, cipher), 200 order-shuffled copies (shuffles 0 to 23 are the stored ones, 24 to 199 use `rng([12345, 7, cipher index, j])` and solver seed base + 17(j+1)), 20 controls (0 to 9 stored, 10 to 19 new at `rng([12345, 851, cipher index, crc32(rule)])`), solved by `beale/number_maps.py`'s solvers. The same seeds were checked: shuffles 24 and 199 of mod24 on B3 and div10 on B1 part 2 recomputed to 1e-9 against M8.51's files. Family: 50 rules per cipher, each shuffle's maximum over rules of the leave-one-out z; T99 is the smallest t on a 0.005 grid with (1 + #{maxima >= t})/201 <= 0.01 (R = 0 rules unrerun). Control rate: share of the cell's 20 controls with z > T99; Wilson 95%; bands by table C on the point estimate; a row takes its weakest cell; "supported" means the Wilson lower bound is at or above the band's cutoff. The 37 rules M8.51 reran keep their nulls and controls and are re-banded at the new T99. Run in two stages so the threshold was fixed before any control was solved: stage 1 the shuffles (about 90 min on two processes), freeze, stage 2 the controls (about 25 min).

**B. Languages.** 80 new genuine simulations and 80 new shuffles of the real cipher per row (totals 100 and 100; 20 and 20 were stored), same generator as `other_languages.homophonic` (held-out plaintext of the language, English key text, the stored key length for the cipher's symbol count, M4's solver settings), new seeds. Statistic and bands as M8.51: threshold z x sd_d with z = 2.3263 (family of one language per row; Bonferroni over six languages, z = 2.9352, as sensitivity), parametric power sets the band, the empirical count of simulations whose lift (genuine minus one paired shuffle) passes the threshold gets the Wilson interval, a 5,000-draw bootstrap on the parametric power. Stage 1 solved the 200 shuffled copies per row; the threshold was frozen from them; stage 2 solved the genuine ciphertexts.

**C. OCR rates.** No cipher is scored here. The unmeasured texts (American State Papers W005: 21 volumes, 17.0 M words; the SHSP: 13 volumes; Virginia books: 109 of 183, 9.9 M words) were indexed by every 16th 8-word shingle (case folded, letters only, 1.0 M entries); each Gutenberg book of 20,000 characters or more (49,077 books, 163 s) was counted against the index. Books with at least 40 sampled hits (about 640 shared words) were aligned to the target text by M8.37's aligner (`m837_period_web.measure_seq`: 5-gram windows, segments, events per word and wrong first letters, edition differences inside both), up to four copies per text, as M8.37 did for its clean references. A text counts as measured when at least 1,000 words align, as in M8.37 and M8.44. The nonlexical-token share used as a quality figure was also tested as a stand-in for the missing measurement.

## Pre-registration

| What | File | Commit | Time |
|---|---|---|---|
| Designs of A and B (rules, seeds, statistic, bands, what "closed" needs) | `data/derived/gaps/frozen_design.json` | `435542e` | 2026-12-07 23:17 |
| Number-rule thresholds T99 per cipher, from the 50-rule 200-shuffle null; no control solved or scored yet | `data/derived/gaps/frozen_nm_thresholds.json` | `b6ad570` | 2026-12-08 00:48 |
| Language thresholds from 200 shuffled solves per row; no genuine solve yet | `data/derived/gaps/frozen_ol_thresholds.json` | `6c04fce` | 2026-12-08 01:12 |

Frozen values: T99 = 3.925 (B3), 4.195 (B1), 3.845 (B1 part 2). Language thresholds (score units): H156 0.0879, H160 0.0654, H162 0.0858, H165 0.0732. The aggregate reproduces each frozen threshold to 1e-9 (`freeze_check` in the JSON). The OCR sweep scores no cipher and has no threshold; its code was committed (`b6ad570`) before it ran at 01:13.

## Result A: the 13 number rules

### Thresholds and the real ciphers

| Cipher | Rules with 200 shuffles | T99 now | T99 in M8.51 (13 rules by union bound) | Top shuffle maxima | Best real rule | Real z | Family-wise p of that rule |
|---|---|---|---|---|---|---|---|
| B3 | 50 of 50 | 3.925 | 3.96 | 3.96, 3.92, 3.87 | n mod 20 | 3.49 | 0.040 |
| B1 | 50 of 50 | 4.195 | 4.48 | 6.39, 4.19, 4.17 | n mod 20 | 3.77 | 0.035 |
| B1 part 2 | 50 of 50 | 3.845 | 3.94 | 3.94, 3.84, 3.63 | n mod 20 | 3.73 | 0.015 |

The smallest possible p is 1/201 = 0.005. Three real cells fall below 0.04 (B3 n mod 20, B1 n mod 20, B1 part 2 n mod 20), none below 0.01; no real z reaches T99. The 13 new rules' real z values are far from the maximum. The leave-one-out z tails are heavier than Gaussian (z > 3.0 in 0.24 to 0.30% of draws against 0.135%), so the union-bound term M8.51 used was light; with R = 0 no such term is needed. The B1 maximum of 6.39 comes from one shuffle in a rule M8.51 had already rerun.

### The 13 rules, control rates at T99 (20 controls per cell; M8.51 stored 10)

| Rule | B3 | B1 | B1 part 2 |
|---|---|---|---|
| firstlast | 20/20 closed | 19/20 closed | 16/20 closed |
| stream2o0 | 19/20 closed | 19/20 closed | 10/20 evidence against |
| stream2o1 | 18/20 closed | 20/20 closed | 16/20 closed |
| stream3o0 | 0/20 too weak | 0/20 too weak | 0/20 too weak |
| stream3o1 | 0/20 too weak | 0/20 too weak | 0/20 too weak |
| div2 | 11/20 evidence against | 0/20 too weak | 0/20 too weak |
| div3 | 18/20 closed | 1/20 too weak | 0/20 too weak |
| div4 | 20/20 closed | 5/20 too weak | 0/20 too weak |
| div5 | 20/20 closed | 10/20 evidence against | 0/20 too weak |
| div6 | 20/20 closed | 17/20 closed | 4/20 too weak |
| div7 | 20/20 closed | 17/20 closed | 2/20 too weak |
| div8 | 20/20 closed | 18/20 closed | 12/20 evidence against |
| div9 | 20/20 closed | 18/20 closed | 9/20 too weak |

Wilson 95% for 20/20 is 0.84 to 1.00 (supports closed); 19/20 is 0.76 to 0.99, 18/20 is 0.70 to 0.97, 17/20 is 0.64 to 0.95, 16/20 is 0.58 to 0.92 (closed by point estimate, not supported); 10/20 is 0.30 to 0.70. The two digit-triple rules (stream3o0, stream3o1) have negative control z in every cell (median about -11): the rule does not recover the plaintext at all, so their "too weak" is a failure of the rule to carry a signal, not of the threshold.

### Rows (all 20, weakest cell of each)

Old band is M8.51's. "Supp. cells" is cells whose Wilson interval supports the row's band (M8.51's count in brackets).

| Row | Rules x ciphers | Old band | New band | Weakest cell | Rate, Wilson | Supp. cells |
|---|---|---|---|---|---|---|
| H032 | mod 20 to 40, 52 x 3 | closed | closed | mod33, B1 pt 2 | 18/20, 0.70 to 0.97 | 58/66 (58) |
| H033 | affine 24 to 26 x 3 | closed | closed | affine24, B3 | 20/20, 0.84 to 1.00 | 9/9 (9) |
| H034 | last digit x B3, B1 | closed | closed | last1, B3 | 20/20, 0.84 to 1.00 | 2/2 (2) |
| H035 | last digit x B1 pt 2 | closed (point; on the cutoff) | closed (point) | last1, B1 pt 2 | 16/20, 0.58 to 0.92 | 0/1 (0) |
| H036 | last two digits x B3, B1 | closed | closed | last2, B3 | 20/20, 0.84 to 1.00 | 2/2 (2) |
| H037 | last two digits x B1 pt 2 | too weak | too weak | last2, B1 pt 2 | 4/20, 0.08 to 0.42 | 1/1 (1) |
| H038 | digit sum, root, first-last x 3 | closed | closed | firstlast, B1 pt 2 | 16/20, 0.58 to 0.92 | 5/9 (4) |
| H039 | digit pairs x B3, B1 | closed | closed | stream2o1, B3 | 18/20, 0.70 to 0.97 | 1/4 (0) |
| H040 | digit pairs x B1 pt 2 | evidence against | evidence against | stream2o0, B1 pt 2 | 10/20, 0.30 to 0.70 | 0/2 (0) |
| H041 | digit triples x 3 | too weak | too weak | stream3o0, B3 | 0/20, 0.00 to 0.16 | 9/9 (9) |
| H042 | reversed digits to DoI x 3 | closed | closed | rev_doi, B3 | 20/20, 0.84 to 1.00 | 3/3 (3) |
| H043 | floor(n/k), k = 3 to 10 x B3 | closed | closed | div3, B3 | 18/20, 0.70 to 0.97 | 7/8 (1) |
| H044 | floor(n/2) x B3 | evidence against | evidence against | div2, B3 | 11/20, 0.34 to 0.74 | 0/1 (0) |
| H045 | floor(n/k), k = 6 to 10 x B1 | closed | closed | div6, B1 | 17/20, 0.64 to 0.95 | 0/5 (0) |
| H046 | floor(n/k), k = 4, 5 x B1 | too weak | too weak | div4, B1 | 5/20, 0.11 to 0.47 | 1/2 (2) |
| H047 | floor(n/k), k = 2, 3 x B1 | too weak | too weak | div2, B1 | 0/20, 0.00 to 0.16 | 2/2 (2) |
| H048 | floor(n/10) x B1 pt 2 | closed | closed | div10, B1 pt 2 | 17/20, 0.64 to 0.95 | 0/1 (0) |
| H049 | floor(n/k), k = 8, 9 x B1 pt 2 | evidence against | **too weak to decide** | div9, B1 pt 2 | 9/20, 0.26 to 0.66 | 1/2 (0) |
| H050 | floor(n/k), k = 2 to 7 x B1 pt 2 | too weak | too weak | div2, B1 pt 2 | 0/20, 0.00 to 0.16 | 6/6 (6) |
| H051 | differences, progressive shifts x 3 | closed | closed | diff26, B3 | 20/20, 0.84 to 1.00 | 9/9 (9) |

Old bands for H035 and H046 are as M8.51's table printed them (H035 "closed (point, on the cutoff)", which M8.51 said to treat as unchanged from the ledger's evidence against; H046 too weak). Rows with every cell supported: H033, H034, H036, H042 and H051 (closed), H041, H047 and H050 (too weak). Rows whose closed band still rests on point estimates for some or all cells: H032 (8 cells unsupported), H035, H038, H039, H043 (1), H045, H048.

**What the 13 rules changed.** (1) The ten-control cells became twenty-control cells: H043 went from 1 supported cell of 8 to 7 of 8, and H039 and H038 gained support in some cells. (2) The B1 part 2 cells of the digit and division rules fell where the stored 10 controls had overstated them: stream2o0 6/10 became 10/20 (still evidence against), div9 6/10 became 9/20 (the one band change), div2 to div7 stay near zero. (3) The B1 "closed" cells of div6 to div9 hold (17/20 and 18/20) but none is supported at 0.80, as before.

## Result B: more simulations for the four closed language rows

Parametric power at alpha = 0.01 (family of 1), with the empirical count of the 100 simulations and its Wilson 95% interval. "First 20" is the same statistic from the stored 20 simulations under the frozen threshold (it reproduces M8.51: 0.878, 0.905, 0.949, 0.900).

| Row | What | M8.51 (20 sims) | Now: parametric (bootstrap 95%) | Empirical k/100, Wilson | Band now | Interval supports it | Bonferroni-6 band (power) | Real cipher |
|---|---|---|---|---|---|---|---|---|
| H156 | German, B3 | closed (0.88) | **0.710** (0.57 to 0.85) | 66/100, 0.56 to 0.75 | **evidence against** | yes (against) | too weak to decide (0.48) | z -0.80, p 0.79 |
| H160 | Spanish, B1 part 2 + B3 | closed (0.90) | 0.876 (0.79 to 0.95) | 85/100, 0.77 to 0.91 | closed (point) | no (0.77 under 0.80) | evidence against (0.74) | z -0.36, p 0.64 |
| H162 | German, B1 part 2 + B3 | closed (0.95) | 0.928 (0.85 to 0.98) | 90/100, 0.83 to 0.95 | **closed, supported** | yes | closed (0.82) | z -0.05, p 0.52 |
| H165 | Dutch, B1 part 2 + B3 | closed (0.90) | 0.920 (0.79 to 0.97) | 84/100, 0.76 to 0.90 | closed (point) | no (0.76 under 0.80) | evidence against (0.79) | z 1.17, p 0.12 |

The empirical count is conservative by construction: a simulation's lift is the genuine score minus one shuffle, noisier than the 20- or 100-shuffle test. A sensitivity count not in the frozen design (genuine score minus the mean of the 100 real shuffles, above the same threshold) gives 73, 87, 92 and 87 of 100 (Wilson lower bounds 0.64, 0.79, 0.85, 0.79): H162 supported either way, H160 and H165 on the edge, H156 below. The real ciphers are unchanged and none passes the alpha = 0.01 threshold. The new threshold is a little higher than the 20-shuffle one for H156 and H162 (sd_d 0.0378 and 0.0369 against 0.0353 and 0.0292), which is part of why H156 and H162 move; the 20-simulation figures above are recomputed under it.

## Result C: OCR rates

Aligned words are in clean Gutenberg copies the project holds; a rate rests on 1,000 or more aligned words (here 1,018 to 111,353). Edition differences are inside the figures, as in M8.37 and M8.44. The aligned stretches are quoted documents inside the volumes (treaties, messages, reports), a few percent of a volume at most for the American State Papers and the SHSP, so the rates describe those passages.

| Group | Texts | Unmeasured before | Newly measured | Still unmeasured | Pooled events per word, before | After | Wrong first letters after | Share of words in measured texts, before | After | Share in texts at 1.25% or less, before | After |
|---|---|---|---|---|---|---|---|---|---|---|---|
| American State Papers (W005) | 38 | 21 | 9 | 12 | 1.14% | 1.23% | 2.78% | 48.8% | 72.2% | 25.8% | 40.7% |
| SHSP vols. 1-13 | 13 | 13 | 8 | 5 | none | 1.69% | 5.13% | 0 | 59.8% | - | - |
| Virginia books, group "books" | 76 | 55 | 7 | 48 | 0.79% | 0.84% | 2.06% | 28.7% | 46.4% | 11.3% | 11.3% |
| Virginia books, group "unsure" | 97 | 52 | 12 | 40 | 1.41% | 1.40% | 4.87% | 58.2% | 73.3% | 27.0% | 29.1% |
| Virginia books, group "laws" | 10 | 2 | 1 | 1 | 2.18% | 2.19% | 10.94% | 94.5% | 97.1% | 0 | 0 |

Newly measured American State Papers volumes (events per word, aligned words): llsp009 1.97% (4,682), llsp014 2.01% (6,134), llsp016 1.69% (3,024), llsp022 1.18% (1,860), llsp029 1.93% (33,789), llsp030 1.05% (7,019), llsp033 0.64% (11,301), llsp035 1.10% (2,544), llsp036 0.88% (7,867): inside the range of the 17 measured volumes (0.36% to 2.27%). The SHSP volumes range 0.42% to 2.43%. One Virginia book (V3311, a Gutenberg copy of the whole text) aligns over 111,353 words at 0.56%.

**What the new rates do to the bands.** The closure rule for an OCR row is at least 80% of its words in texts measured on a clean copy and a rate of 1.25% or less; for a Virginia book group, at least 80% of its words in items whose own rate is 1.25% or less. None of the five groups reaches it, before or after, so **no band moves**. The American State Papers' pooled rate rises 0.1 point, still under 1.25%; the volumes still unmeasured (12) are the long list-and-table volumes, whose dictionary check looked worst. The matcher's controls were not rerun at the new rates, so the American State Papers' B3 power of 0.88 (M8.37, at 1.14%) stands as measured and is not re-derived.

**The dictionary check cannot stand in for the measurement.** Over the 17 volumes of the American State Papers measured in M8.37, the share of non-dictionary tokens (the rough quality figure) correlates with the measured event rate at r = 0.16 (r = -0.12 over all 40 measured OCR-row texts). A volume's unmeasured rate cannot be inferred from it, so the 12 still-unmeasured volumes keep the pooled rate and the row's closure share stays below 80%.

## Deviations

1. **Command form.** `.venv/bin/python -I beale/m866_gaps.py <stage>`, as M8.51 (isolated mode drops the working directory; the module adds the repo root to its path).
2. **Number rules were staged.** M8.51 ran shuffles and controls per cell together; here the 200 shuffles of all 39 cells ran first and the threshold was frozen before the controls, so the threshold could not follow the control rates. The seeds and solver calls are the same (checked to 1e-9).
3. **Only the 13 rules were rerun.** B2 and the drift-preserving nulls (24 sequences each; PLAN "Owed from M8.51 (b)") were not: the brief lists the 13 rules, and no real cell came near T99, which is why M8.51 did not reach the drift nulls either.
4. **The empirical count in gap B is as M8.51 defined it** (lift against one paired shuffle); the sensitivity count is added and marked as not registered.
5. **Gap C was not frozen as a test.** It measures a rate and scores no cipher, so it has no threshold; the sweep's constants (8-word shingles, 1 in 16, at least 40 hits, at most four copies per text, 1,000 words to count as measured) were fixed in code committed before it ran. The alignment step was changed after the sweep in one line (sort of the candidate list by hit count, a crash fix when a book has no Gutenberg number).
6. **109 unmeasured Virginia books, not 107.** PLAN says 107 of 183; recomputing M8.44's rule (a clean copy or a two-scan rate with at least 1,000 aligned words) on its stored files gives 109 unmeasured (55 "books", 52 "unsure", 2 "laws").
7. **Not run.** Matcher controls at the new OCR rates (they would be a new M8.37 and M8.44 pass); Evans-TCP and ECCO-TCP as clean copies (held in `data/raw/period_corpora`, but not parsed into the sweep; the American State Papers span 1789 to 1838 and some documents would be in Evans); the Hening volumes 3 and 4 measurement.

## What is still needed

Nothing was downloaded. Listed, not fetched; each needs a manifest first:

- **Hening volumes 3 and 4 as scans.** A metadata search of the Internet Archive (2026-12-08, 22 Hening and Shepherd items) finds no scan labeled volume 3 or 4; the guesses `statutesatlargeb03virg` and `statutesatlargeb04virg` do not exist. The items labeled volumes 5, 6, 12 and 13 in `statutesatlarge00colgoog`, `03colgoog`, `01colgoog` and `02colgoog` are second scans of volumes already held, not of 3 or 4. HathiTrust or Google Books may hold them; those are left to fetch by hand.
- **The 12 American State Papers volumes still unmeasured** (llsp011, 012, 013, 015, 019, 020, 021, 025, 026, 027, 031, 034). The Internet Archive lists 52 other scans of the American State Papers (identifiers `americanstatepap...unit`, `sim_american-state-papers_...`); a second scan of each of those 12 volumes would give a two-scan rate (halved, as M8.44 did). Which item is which volume and its size is not built: a manifest is the next step.
- **SHSP volumes still unmeasured** (T069, T073, T075, T076, T077): the Perseus copy remains the route to a clean text.
- **The Virginia books' 89 remaining unmeasured items** (48 + 40 + 1): the clean copy would be each book's own Gutenberg or Evans-TCP text; none is held beyond what the sweep found.

## What would change the verdict

- H156: the 100-simulation figure (0.71) sits on the lower side of the sample; 200 simulations would narrow its interval (0.56 to 0.75 now). H160 and H165 would be supported at 0.80 with about 200 simulations if the true power stays near 0.88 to 0.92.
- The 13 rules: 40 or more controls per cell would support or reject the 16/20 to 18/20 closed cells (B1 part 2 `firstlast`, `stream2o1`, `div10`, `last1`, `mod33`; B3 `stream2o1`, `div3`).
- OCR: a measured rate for the 12 American State Papers volumes (or a second scan) is the one thing that could take the row past 80% of words in measured texts; the rate itself would have to be 1.25% or less.

## Files

`beale/m866_gaps.py`; `results/gaps.{md,json}`; `data/derived/gaps/` (frozen files `frozen_design.json`, `frozen_nm_thresholds.json`, `frozen_ol_thresholds.json`; `nm_null/`, `nm_ctrl/`, `nm_merged/`, `ol_null/`, `ol_gen/`, `ocr/`; `nm_aggregate.json`, `ol_aggregate.json`, `ocr_aggregate.json`; `run.log`). Reruns: `nm_null`, `nm_ctrl`, `ol_null`, `ol_gen` are resumable (`clear-locks` after a restart; `touch data/derived/gaps/STOP` stops them); `ocr_scan` and `ocr_align` take a few minutes.
