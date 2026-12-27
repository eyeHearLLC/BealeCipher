# Carl Hammer's 1970 study, replicated (M8.38; ledger H254, H255)

Status: done (2026-12-05)

## Where we landed

- **Conclusion (i), "B1 and B3 are for real": closed for B3; for B1 only his modulo observation survives, and it shows a numbering habit, not a message.** Each of Hammer's signatures was put against sequences from the project's fitted fabrication model and planted genuine encodings of the same length and range. **B3** is called genuine by none of his twelve tests, although the tests together call 100% of planted genuine encodings genuine, and 94% of genuine encodings fitted to B3's shape (family-wise α = 0.01): **closed**. **B1** is called genuine by the modulo reductions (Hammer's count 13 significant moduli against a fabricated threshold of 11; p < 0.0001) and by the pooled discriminant. The call rests on B1's preference for even numbers (59%) and for some residues mod 5, 10 and 20: the fabrication model can avoid round numbers but cannot prefer them, so it is a call against this null, not evidence of a message. Post hoc, a fabricator given B1's even share is called genuine by the same test 11%–31% of the time. **B1 part 2** is called genuine by the summary statistics, because its single 2,906 lies beyond what the fitted model draws (1% of fabricated sets reach 95% of it, 41% of genuine ones), and by modulo; with the other boundary (`B1[207:]`) only the summary call remains. The known genuine B2 is called genuine by four tests, so the rule can work. Hammer's own reasoning, that the ciphers differ from pure random numbers, proves nothing: fabricated sequences are just as "non-random" by his tests. For example, B3's 7 runs of length 7 or more are significant against its own shuffles (p = 0.005), as he said, but sequences from the fabrication model fitted to B3 have a median of 4.
- **Conclusion (ii), "very probably letter counting": too weak to decide; his statistic cannot tell.** Hammer's evidence is the ratio of Method I to Method III chi-squares on the DoI. It depends only on which numbers occur, never on their order or on any message. B1 6.43, B1 part 2 4.85 and B3 6.16 all sit inside the fabricated null (p = 0.40, 0.39, 0.23). Letter-count encodings on an unknown English book cross the threshold only 0%–15% of the time. Genuine encodings of either kind give lower ratios than fabricated ones (B3-shaped: median 5.9 letter count, 4.1 word count, 5.7 fabricated); Hammer's high values for B1 and B3 put them nearer the fabricated sequences than the genuine ones.
- **Conclusion (iii), "the key is not Latin": too weak to decide; his comparison cannot tell.** Latin keytexts give worse chi-squares than English ones whatever key a cipher was made with. Plants encoded on a Latin key show the same Latin-minus-English excess as plants on an English key, so the comparison calls a Latin key Latin 1% of the time at most. It measures the keytexts' letter frequencies, not the cipher's key.
- **H255, the Magna Carta: no key in any held edition; closed for those editions.** None of Hammer's twelve exact texts is held (his Britannica, Stubbs and Swindler printings). The held texts are other editions of John's 1215 charter (Latin, two English translations) and Henry III's 1217 Latin reissue. They were scanned with Hammer's methods and lags and with the project's word and letter scans; best z 4.53 against thresholds of 4.91–5.01, planted keys found 100% of the time. Henry 1225 in English is not covered. The exact editions are listed in `data/raw/hammer_magna_carta.planned_manifest.tsv` (not fetched).
- **What Hammer printed.** The CS, NS and HS numbers are not in the file, so the 1968 hand-made sequences cannot join the human benchmarks. His Table 2 and Table 3 reproduce closely from B1, B2, B3 and Beale's DoI, given that his B2 is Hart's corrected copy and his DoI has 10 more words. The exception is his autoregression cycles, which no reading reproduces.

## 1. Question

Carl Hammer ("Signature Simulation and Certain Cryptographic Codes", Third Annual Simulation Symposium, Tampa, 14 January 1970; *CACM* 14(1):3–14, 1971; NSA DOCID 656733) is the main published case that B1 and B3 are genuine. He concluded that (i) B1 and B3 "are 'for real'" and contain messages, (ii) they were very probably encoded by letter counting, without spaces or punctuation, and (iii) the key is English, not Latin. None of his tests had a null distribution or a planted control. Do his statistics, given a null of fabricated sequences and planted genuine encodings, support any of the three? And (H255) is the key one of the twelve Magna Carta texts he tried?

## 2. What Hammer printed (step 0)

The NSA copy (`data/raw/nsa_zip/Beale Papers/doc656733.pdf`, 41 pages) holds three documents: Hammer's paper (pp. 1–23), committee papers of 1967–70 (pp. 24–34: Mellen's letter, Memorandum #5, Nelson's letters, the minutes of 7 March 1970) and Hammer's "How did TJB encode B2?" (*Cryptologia* 3(1), January 1979; pp. 35–41, Tables I–III). Every page was rendered at 300 dpi and read with tesseract (psm 4) from the shell (`data/derived/hammer_replication/ocr/`); every table cell was then read by eye from the page images. The transcription is `data/derived/hammer_replication/hammer_printed.json` (source: `beale/m838_printed.py`), with page numbers.

- **Table 1** (p. 16): the fourteen keytexts of Table 3 — four Latin and eight English Magna Carta versions, Beale's DoI (1,322 words, 6,527 letters) and a 1968 essay of Hammer's (522 words). The Magna Carta keytexts are short: 180 to 692 words, i.e. only the preamble and the first chapters.
- **Table 2** (p. 18): every CRYPTA statistic for B1, B2, B3, RS, PS, HS, CS, NS, S1, S2, S3.
- **Table 3** (p. 20): average chi-square of the pseudotexts' letter frequencies against English, for each keytext and Methods I–IV, for B1, B2, B3 and PS. The right edge of PS Method IV is cut off in the scan.
- **Cryptologia Table I** (p. 36): letter counts of the DoI's word initials (1,323 words) and of B2's plaintext, and Hammer's "standard English" frequencies. These frequencies are the reference used for every chi-square here.
- **Cryptologia Table II** (p. 38): B2's distinct numbers per plaintext letter with even/odd counts (95 even, 84 odd, 179 distinct).

**The CS, NS and HS numbers are not printed anywhere in the file.** Caldwell's and Nelson's "personalized random" codes were punched onto cards from their manuscripts (p. 9) and Hammer's own hand encoding exists only as the first 68 letters of its cleartext (p. 13). The file has no data appendix: the table of contents lists Appendix 9.1–9.4 (the three ciphers and the DoI), and those pages are not in the NSA copy. So these 1968 hand-made sequences cannot join `results/human_random.md`'s benchmarks; only their printed statistics are reported (Table 2 columns HS, CS, NS).

## 3. Printed versus recomputed (step 1)

Each statistic was rebuilt from Hammer's description (`beale/m838_stats.py`) and checked first on B2 and on simulated sets, then on B1 and B3. **B1's and B3's printed values were public long before this design**, so agreement on them is a check of the reimplementation, not evidence about the ciphers. No null rank of B1 or B3 was computed in this step.

| cipher | N | mean | sigma | range | log sort fit A, B, S | autoregression | Kasiski | modulo |
|---|---|---|---|---|---|---|---|---|
| B1 | 520 / 520 | 273 / 273.4 | 356 / 356.6 | 1-2906 / 1-2906 | 0.108, 1.34, 0.462 / 0.108, 1.34, 0.462 | 16 / 17 | none / none | 2, 4, 5, 6, 8, 10, 12, 16, 20, 22, 24, 25 / 2, 4, 5, 6, 8, 10, 12, 16, 20, 22, 23, 24, 25 |
| B2 | 763 / 763 | 162 / 160.9 | 202 / 199.5 | 1-994 / 1-1005 | 0.074, 1.236, 0.453 / 0.074, 1.236, 0.452 | 3, 5, 17 / 29 | 7 / 7 | 2, 4, 5, 6, 7, 8, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25 / 3, 5, 7, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25 |
| B3 | 618 / 618 | 153 / 154.3 | 177 / 179.2 | 1-975 / 1-975 | 0.327, 1.035, 0.37 / 0.294, 1.055, 0.366 | 3, 5, 11, 17 / 24, 28 | 14, 19 / 19 | 5, 10, 15, 20, 21, 25 / 5, 10, 15, 20, 21, 25 |

Printed / recomputed. Runs up/down by length (printed / ours):

| cipher | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| B1 | 79/99 / 79/99 | 44/50 / 44/50 | 24/7 / 24/7 | 9/2 / 9/2 | 2/0 / 2/0 | 1/0 / 1/0 | 0/0 / 0/0 | 0/0 / 0/0 | 0/0 / 0/0 |
| B2 | 135/156 / 133/154 | 70/69 / 71/70 | 30/13 / 30/13 | 7/5 / 7/5 | 2/0 / 2/0 | 0/1 / 0/1 | 0/0 / 0/0 | 0/0 / 0/0 | 0/0 / 0/0 |
| B3 | 78/113 / 76/113 | 41/41 / 41/40 | 17/9 / 17/9 | 14/2 / 15/2 | 6/1 / 6/1 | 4/1 / 4/1 | 4/0 / 4/0 | 0/0 / 0/0 | 3/0 / 3/0 |

Table 3, line 13 (Beale's DoI as keytext), average chi-square per method (printed / ours) and the I/III ratio:

| cipher | I | II | III | IV | I/III |
|---|---|---|---|---|---|
| B1 | 355 / 329 | 347 / 338 | 54 / 51 | 62 / 52 | 6.57 / 6.43 |
| B2 | 514 / 466 | 624 / 603 | 147 / 142 | 147 / 140 | 3.5 / 3.29 |
| B3 | 462 / 435 | 418 / 422 | 71 / 71 | 68 / 72 | 6.51 / 6.16 |
| PS (simulated, exponential mean 285) |  |  |  |  | 5.56 / 5.98 (5–95%: 5.18–6.76) |

B2's known solution (Method I, lag 0): printed chi-square 73, ours 69.7.

Simulated benchmarks against Hammer's printed columns (median and 5–95% range over 300 replicates):

| set | simulated as | mean | sigma | log sort A, B, S | # moduli | # cycles |
|---|---|---|---|---|---|---|
| RS | uniform integers 1..546, n = 500 | 270 / 273 | 157 / 158 | 0.603, 1.105, 0.107 / 1.139, 0.992, 0.064 | 1 / 0 (0–1) | 2 / 1 (0–4) |
| PS | exponential, mean 285, rounded, min 1, n = 500 (Hammer's 'Poisson' numbers: his sigma 298 ~ mean 285, the exponential's signature) | 285 / 284 | 298 / 283 | 0.228, 1.255, 0.266 / 0.212, 1.270, 0.262 | 0 / 0 (0–1) | 3 / 1 (0–5) |
| S1 | CRYPTS option 1, 424 English letters (period corpus) on Beale's DoI | 39 / 29 | 1120 / 85 | 0.041, 1.117, 0.761 / 0.052, 1.055, 0.675 | 22 / 23 (22–24) | 1 / 1 (0–4) |
| S2 | CRYPTS option 2, same | 295 / 287 | 276 / 255 | 0.435, 1.188, 0.236 / 0.491, 1.165, 0.209 | 1 / 0 (0–0) | 5 / 0 (0–2) |
| S3 | CRYPTS option 3, same | 630 / 635 | 387 / 380 | 1.989, 1.071, 0.063 / 2.404, 1.036, 0.079 | 1 / 1 (0–6) | 1 / 1 (0–4) |

**How the differences arise.**

- *Runs, log sort fit, modulo:* B1's runs and log sort fit reproduce exactly; B1's moduli differ by one (23), B3's moduli exactly. B3's small differences (runs 76/113 vs 78/113, mean 154.3 vs 153, A 0.294 vs 0.327) and B2's (mean 160.9 vs 162, sigma 199.5 vs 202, max 1005 vs 994) are transcription: Hammer's B2 is George Hart's corrected B2. Cryptologia Table II shows it number by number: where our B2 has 194, 485, 486, 511, 548, 575, 603, 620, 807, 811, 1005, Hammer's has 193, 495, 496, 520, 557, 584, 612, 629, 818, 822 (882 in the table), 994 — Hart's −1, +10, +9, +11 and −11 corrections (p. 40). The emended B2 used here is the 1885 printing. Distinct numbers 179 printed vs 180 ours; even/odd [95, 84] vs [94, 86].
- *Keytext:* Hammer's DoI has 1,322 (Table 1) or 1,323 (Cryptologia Table I) words and 6,527 letters; Beale's numbering, which B2 confirms, ends at 1,312 (1312 words here, 6,474 letters). His initial counts differ from ours in ten letters by one to three words. Method I chi-squares are 5–10% lower here because of that and of the B2 transcription; the known solution's 69.7 against his 73 is the same effect. The printed B1 pseudotexts (p. 12–13) match ours letter for letter at the start and drift where his longer DoI shifts the numbering.
- *Readings that reproduce:* runs = maximal same-sign stretches, length in steps; log sort fit = least squares of ln x(r) on ln r, A = e^intercept, S = residual sd in ln units; modulo = chi-square of x mod m against uniform at α = 0.005 (his α is not printed; 0.005 matches B3 exactly and B1 to one modulus); Kasiski = distances from each number to its next occurrence, binomial excess at α = 0.05 (B1 none, B2 7, B3 19 of his 14, 19).
- *Autoregression does not reproduce.* Frame ANOVA by position (his description: "averages and standard deviations ... for each frame position"), autocorrelation, partial autocorrelation and a periodogram, on raw, log, rank and differenced data, at several α, none gives B2's 3, 5, 17, B1's 16 or B3's 3, 5, 11, 17. Cycles of 3, 5 and 17 recur in B2, B3, HS, S2 and NS, sets made in quite different ways, which suggests a property of his program rather than of the data. Both the frame-ANOVA and the ACF readings are kept as features in step 2, so the signature gets every chance.
- *Simulations:* RS is uniform 1–546 (mean 270, sigma 157 reproduce); PS is exponential, not Poisson (sigma ≈ mean), and its log sort fit reproduces. S1–S3 rebuilt from his CRYPTS description on period English reproduce his S1 modulo count (22) and the log sort slopes; S1's printed sigma 1120 is a misprint.

## 4. Design (steps 2–4)

**Targets.** B1 (520), B1 part 2 = `B1[206:]` (314), `B1[207:]` (313, boundary check), B3 (618); B2 (763) as the known genuine check. Key length named: Beale's DoI numbering ends at 1312.

**Fabricated null (per target).** Posterior-predictive sequences of the project's fitted fabrication model F (`results/B3_fabrication_model.md`; fitted to B3 for B3, to `B1[206:]` for the part-2 targets; for B1, the fitted part-1 alphabet-walk model of `results/B1_fabrication_model.md` followed by F fitted to part 2; for B2, F fitted to B3 run at B2's length), half of them with the published-strength human digit layer of `results/human_random.md`. Every set (null and controls) is conditioned on the target's range: a sequence whose largest number exceeds the target's is redrawn. 1,500 + 1,500 sequences train the discriminants; 10,000 + 10,000 set the thresholds.

**Planted controls (genuine).** M3 encoders with English plaintext from the 31-book period corpus: the B2-like table encoder and the scanning encoder, parameters from M3's priors, on four keys — Beale's DoI by word count (Beale's numbering) and by letter count, and a period book by word count and by letter count — with the key cut at the target's largest number and 1% off-by-one slips. 3,000 train, 4,000 evaluate (500 per key × encoder). A second, harder control: the four genuine encoders of `results/B3_fabrication_model.md` fitted to the target (2,000), which match the cipher's coarse shape the way F does.

**Signatures (step 2).** For each of Hammer's signatures, the family is every statistic × lag × modulus × divisor he reports, taken as continuous values (runs counts by length 1–9; A, B, S; F for each frame 2–30 and the autocorrelation at lags 2–30; Kasiski excess for divisors 2–36; chi-square for moduli 2–25; mod-26 and cross-sum chi-square against English). Each family is collapsed into one score by a shrinkage linear discriminant trained to separate genuine from fabricated (the most generous use of his statistics), and four of his own counts (significant frames, divisors, moduli, runs ≥ 7) are tested as he read them, more = "real". That is 12 tests per target; each is set at α = 0.01/12 on the fabricated null, so the family-wise α per target is 0.01. Power = share of genuine controls called "real".

**The letter-counting inference (step 3).** Hammer's statistic: mean chi-square of Method I (word initials, lags −5..+5) over mean chi-square of Method III (letters without spaces, lags −10..+10), both on Beale's DoI. Null: the same fabricated sets. Planted: the same controls by key (the relevant ones are letter- and word-count encodings on an *unknown English book*, since the DoI does not decode B1 or B3). Threshold at the null's 1 − 0.01/3 quantile (three ciphers). Power = book-letter-count plants above it; specificity check = book-word-count plants above it. A ratio is a function of the multiset of numbers only: shuffling a cipher's order cannot change it, so the order-shuffle null is degenerate for this statistic and is not used.

**H255 and the "not Latin" rule (step 4).** See section 7.

## 5. Pre-registration

Written 2026-12-05T23:53:48 from `data/derived/hammer_replication/frozen.json`, before any null rank, p-value or band of B1, B1 part 2 or B3 was computed, and committed before the real pass (`M8.38: threshold and control power frozen before the real pass`). Thresholds and control power below were computed from nulls and controls only; no null rank, p-value or band of B1, B1 part 2 or B3 had been computed. Step 1 computed B1's and B3's raw statistic values only, to compare with Hammer's printed values (public since 1970).

**Decision rules.**

- H254 (i), "for real": target T is 'called real' by signature s if its score exceeds s's family-wise threshold (alpha 0.01/12 per test). Band if not called: by the weaker of the two controls' any-signature power (M3 encoders; fitted genuine encoders where they exist).
- H254 (ii), letter counting: the I/III ratio of T on Beale's DoI is 'letter-count-like' if it exceeds the fabricated null's 1 - 0.01/3 quantile; band by book-letter-count power; the inference stands only if T exceeds the threshold and power minus the book-word-count rate >= 0.5.
- H254 (iii), not Latin: a cipher is "called Latin" by Hammer's comparison if D (mean chi-square over the Latin keytexts minus that over the English keytexts) falls below the 1% quantile of D for English-key plants; power = share of Latin-key plants called Latin. Hammer's own rule (D > 0 means "not Latin") is reported beside it.
- H255: a hit is a family-maximum z at or above the frozen threshold, in either scan family; a hit then goes through `results/acceptance_rule.md` A1–A7 before anyone calls it a find. Band if no hit: by the weaker of the two families' mean planted power.

**Step 2: power of each signature to call a genuine encoding "real" against the fabricated null** (family-wise threshold, α = 0.01/12 per test):

| signature | B1 (520) | B1 part 2 = B1[206:] (314) | B1[207:] (313; boundary check) | B3 (618) | B2 (763; known genuine check) |
|---|---|---|---|---|---|
| N, mean, sigma, range | 28% / 25% | 9% / 1% | 9% / 1% | 9% / 0% | 6% / 0% |
| runs up and down by length | 42% / 0% | 41% / 0% | 41% / 0% | 29% / 0% | 24% / 0% |
| logarithmic sort fit (A, B, S) | 36% / 16% | 3% / 3% | 2% / 3% | 0% / 2% | 0% / 2% |
| autoregression (frame ANOVA and ACF, lags 2-30) | 28% / 0% | 21% / 0% | 23% / 0% | 57% / 0% | 63% / 0% |
| Kasiski divisors 2-36 | 33% / 0% | 27% / 0% | 28% / 0% | 30% / 0% | 29% / 0% |
| modulo reductions 2-25 | 40% / 10% | 30% / 2% | 30% / 1% | 53% / 85% | 57% / 94% |
| mod-26 and cross-sum chi-square vs English | 11% / 2% | 4% / 1% | 5% / 0% | 17% / 11% | 21% / 14% |
| all of the above pooled | 94% / 45% | 88% / 7% | 89% / 10% | 100% / 62% | 100% / 76% |
| Hammer's count: significant frame sizes | 0% / 0% | 0% / 0% | 0% / 0% | 4% / 0% | 3% / 0% |
| Hammer's count: significant divisors | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% | 0% / 0% |
| Hammer's count: significant moduli | 43% / 29% | 35% / 4% | 37% / 5% | 40% / 66% | 43% / 83% |
| Hammer's count: runs of length >= 7 | 46% / 0% | 46% / 0% | 45% / 0% | 41% / 1% | 41% / 2% |
| **any signature** | **96% / 61%** | **91% / 13%** | **92% / 17%** | **100% / 94%** | **100% / 98%** |
| null rate (any signature) | 1% | 1% | 1% | 1% | 1% |
| band if not called real | evidence against (61%) | too weak to decide (13%) | too weak to decide (17%) | closed (94%) | closed (98%) |

Each cell: power against the M3 controls / against the fitted genuine encoders. The band uses the weaker of the two.

**Step 3: the I/III ratio** (threshold = fabricated null's 1 − 0.01/3 quantile):

| target | threshold | power (book, letter count) | book word-count plants above | discrimination | band if not exceeded |
|---|---|---|---|---|---|
| B1 (520) | 8.09 | 0% | 0% | 0.00 | too weak to decide |
| B1 part 2 = B1[206:] (314) | 6.42 | 0% | 0% | 0.00 | too weak to decide |
| B1[207:] (313; boundary check) | 6.38 | 0% | 0% | 0.00 | too weak to decide |
| B3 (618) | 7.25 | 15% | 0% | 0.15 | too weak to decide |
| B2 (763; known genuine check) | 7.69 | 21% | 0% | 0.21 | too weak to decide |

**Step 4 (H255) and the "not Latin" rule:**

| target | Hammer protocol: z threshold | power | sliding scans: z threshold | power | band if no hit | power to call a Latin key Latin (I / III) |
|---|---|---|---|---|---|---|
| B1 (520) | 4.48 | 100% (min 100%) | 4.91 | 100% (min 100%) | closed | 0% / 0% |
| B1 part 2 = B1[206:] (314) | 4.45 | 100% (min 100%) | 4.93 | 100% (min 100%) | closed | 0% / 0% |
| B3 (618) | 4.42 | 100% (min 100%) | 5.01 | 100% (min 100%) | closed | 1% / 0% |

## 6. Result (the real pass)

Scored 2026-12-05T23:54:22, after the freeze commit.

| signature | B1 | B1 part 2 | B1[207:] | B3 | B2 |
|---|---|---|---|---|---|
| N, mean, sigma, range | -0.51 vs 1.14, p = 0.900 | 3.52 vs 3.10, p < 0.001 **real** | 3.54 vs 3.15, p < 0.001 **real** | 2.11 vs 2.31, p = 0.010 | 2.16 vs 2.38, p = 0.015 |
| runs up and down by length | -0.59 vs 2.23, p = 0.784 | 0.14 vs 3.04, p = 0.444 | 0.14 vs 3.03, p = 0.459 | 0.67 vs 5.04, p = 0.360 | 1.02 vs 5.52, p = 0.291 |
| logarithmic sort fit (A, B, S) | 1.07 vs 3.85, p = 0.266 | 0.11 vs 2.57, p = 0.482 | 0.11 vs 2.58, p = 0.484 | -0.57 vs 2.36, p = 0.854 | 0.35 vs 2.52, p = 0.218 |
| autoregression (frame ANOVA and ACF, lags 2-30) | 1.72 vs 3.01, p = 0.072 | 0.33 vs 1.97, p = 0.402 | -0.30 vs 1.73, p = 0.735 | 0.09 vs 7.91, p = 0.509 | 8.06 vs 7.65, p < 0.001 **real** |
| Kasiski divisors 2-36 | 0.19 vs 0.88, p = 0.259 | -0.15 vs 1.07, p = 0.688 | -0.11 vs 1.11, p = 0.639 | -0.24 vs 1.55, p = 0.679 | 0.88 vs 1.62, p = 0.044 |
| modulo reductions 2-25 | 4.85 vs 3.05, p < 0.001 **real** | 3.01 vs 2.91, p < 0.001 **real** | 2.92 vs 2.93, p < 0.001 | 0.94 vs 2.27, p = 0.084 | 2.87 vs 2.25, p < 0.001 **real** |
| mod-26 and cross-sum chi-square vs English | 0.32 vs 1.83, p = 0.218 | -0.46 vs 1.53, p = 0.895 | -0.38 vs 1.59, p = 0.828 | 0.13 vs 3.05, p = 0.405 | 1.99 vs 3.64, p = 0.026 |
| all of the above pooled | 11.52 vs 9.53, p < 0.001 **real** | 9.56 vs 10.42, p = 0.002 | 9.61 vs 10.28, p = 0.001 | 7.47 vs 15.74, p = 0.075 | 34.61 vs 15.35, p < 0.001 **real** |
| Hammer's count: significant frame sizes | 1 vs 10, p = 0.511 | 4 vs 9, p = 0.041 | 4 vs 8, p = 0.040 | 2 vs 6, p = 0.097 | 1 vs 6, p = 0.324 |
| Hammer's count: significant divisors | 0 vs 9, p = 1.000 | 1 vs 9, p = 0.486 | 1 vs 9, p = 0.488 | 1 vs 9, p = 0.531 | 1 vs 10, p = 0.536 |
| Hammer's count: significant moduli | 13 vs 11, p < 0.001 **real** | 8 vs 13, p = 0.007 | 8 vs 12, p = 0.008 | 6 vs 17, p = 0.090 | 19 vs 17, p < 0.001 **real** |
| Hammer's count: runs of length >= 7 | 0 vs 6, p = 1.000 | 0 vs 6, p = 1.000 | 0 vs 6, p = 1.000 | 7 vs 17, p = 0.229 | 0 vs 20, p = 1.000 |

Each cell: the cipher's score (or Hammer's count) against the family-wise threshold, and the share of fabricated sequences scoring at least as high. Against its own order shuffles (Hammer's i.i.d. benchmark), Hammer's counts give:

| cipher | frames | divisors | moduli | runs ≥ 7 |
|---|---|---|---|---|
| B1 | 1 (shuffles 1, p = 0.587) | 0 (shuffles 0, p = 1.000) | 13 (shuffles 13, p = 1.000) | 0 (shuffles 0, p = 1.000) |
| B1 part 2 | 4 (shuffles 1, p = 0.144) | 1 (shuffles 0, p = 0.403) | 8 (shuffles 8, p = 1.000) | 0 (shuffles 0, p = 1.000) |
| B1[207:] | 4 (shuffles 1, p = 0.134) | 1 (shuffles 0, p = 0.468) | 8 (shuffles 8, p = 1.000) | 0 (shuffles 0, p = 1.000) |
| B3 | 2 (shuffles 1, p = 0.328) | 1 (shuffles 0, p = 0.428) | 6 (shuffles 6, p = 1.000) | 7 (shuffles 0, p = 0.005) |
| B2 | 1 (shuffles 1, p = 0.637) | 1 (shuffles 0, p = 0.239) | 19 (shuffles 19, p = 1.000) | 0 (shuffles 0, p = 1.000) |

The I/III ratio on Beale's DoI:

| cipher | ratio | threshold | p vs fabricated | percentile among book letter-count plants | percentile among book word-count plants |
|---|---|---|---|---|---|
| B1 | 6.43 | 8.09 | 0.402 | 99% | 100% |
| B1 part 2 | 4.85 | 6.42 | 0.386 | 98% | 100% |
| B1[207:] | 4.81 | 6.38 | 0.413 | 99% | 100% |
| B3 | 6.16 | 7.25 | 0.234 | 53% | 96% |
| B2 | 3.29 | 7.69 | 1.000 | 31% | 37% |

### 6.1 Post hoc: what drives the calls on B1 and B1 part 2

*Run after the real pass, and not part of the pre-registration.*

- **Residues.** B1's modulo excess sits at m = 2 (z = 11.8 against the fabricated null), 4, 5, 10 and 20; B1 part 2 shows the same pattern, more weakly. B3's does not (largest z = 3.1, at m = 21).
- **A fabricator with a parity habit.** Each odd number of a fabricated sequence is moved to an even neighbor with probability q, so that the even share matches the cipher's (59%). The frozen tests then call these sequences genuine:

| target | base | q | modulo | Hammer's moduli count | pooled |
|---|---|---|---|---|---|
| B1 | F_post | 0.17 | 31% | 39% | 6% |
| B1 | F_human | 0.18 | 11% | 19% | 1% |
| B1p2 | F_post | 0.20 | 8% | 4% | 1% |
| B1p2 | F_human | 0.20 | 0% | 0% | 0% |
| B1p2_207 | F_post | 0.20 | 9% | 12% | 2% |
| B1p2_207 | F_human | 0.19 | 0% | 1% | 0% |

So a plain parity habit explains part of B1's modulo call, but not all of it: B1 also prefers some residues mod 5 and 10. The planted genuine encoders reach these residue patterns through B2's own habit of favoring the DoI's printed marker words (every tenth word). The fitted fabrication model has no such preference; it can only avoid round numbers. The modulo call therefore separates a numbering habit, which a fabricator working from a marked page could share, from this particular null.
- **Range.** B1 part 2's summary call is its largest number. Only 1% of fabricated part-2 sequences reach 95% of 2,906, against 41% of genuine ones keyed to a 2,906-unit text. The model fitted to part 2 rarely draws one number that far out. This is a limit of the null (range was conditioned from above only), not a property of a message.

## 7. H255: Hammer's Magna Carta keytexts (step 4) and the "not Latin" rule

**Identification.** Table 1 (p. 16) names three sources: the *Encyclopaedia Britannica* (the Latin and English preamble of John's charter, "short, sanitized", 180 and 228 words), Stubbs's *Select Charters* (Latin, John 1215 at pp. 284 and 292, Henry III 1225 at p. 350) and Swindler's *Magna Carta: Legend and Legacy* (1965; seven English versions of John 1215 and Henry 1225, with or without the preamble, and with Swindler's brackets, italics and bold kept or dropped). Hammer used only the first 180–692 words of each. **None of the twelve exact texts is held.** The page numbers fit Stubbs's 9th edition (1913, rev. Davis); the Britannica edition is not given; Swindler is in copyright. Rows for each, with source, file size and checksum where a metadata request gave them, are in `data/raw/hammer_magna_carta.planned_manifest.tsv` (awaiting approval; nothing fetched; Swindler is a sign-in lending copy). <!-- us-english: ok -->

**Held substitutes** (other editions of the same documents, from Project Gutenberg texts already in the local copies):

| text | words | letters | source |
|---|---|---|---|
| L1215 | 3544 | 20400 | McKechnie, Magna Carta (2nd ed. 1914), PG 65363: Latin text, preamble and cc. 1-63 |
| L1217 | 2238 | 12733 | McKechnie App. VII, Great Charter of Henry III, 2nd reissue 1217 (Statutes of the Realm I) |
| E1215a | 4493 | 19672 | PG 10000, first version (modern translation) |
| E1215b | 4842 | 21318 | PG 10000, second version (older translation, as McKechnie's) |

No Henry 1225 English text is held (Hammer's runs 6, 8, 9), nor his 1968 essay (run 14).

**Scans.** (a) Hammer's own protocol on the held substitutes cut to his word counts (15 keytexts with the DoI; 760 decode cells per cipher: Methods I–IV × his lags × English and, for Latin keytexts, Latin quadgram models; each decode's z against 100 shuffles of the cipher; threshold = 99th percentile of the family maximum over 200 more shuffles). (b) The project's sliding scans on the full held texts, word initials and letter stream, every start, English and Latin models (threshold the same way). Planted keys: B2-like English encodings (first occurrences weighted exp(−0.17 r), 1% slips) keyed to each keytext at its first word (a) or at a random start (b), at the cipher's length. (c) Hammer's "not Latin" comparison: D = mean chi-square over his Latin keytexts minus that over his English keytexts, for plants encoded on a Latin key (the 1217 charter) and on an English key (a period book).

| cipher | (a) threshold z | (a) power | (b) threshold z | (b) power | (c) median D, English / Latin key (Method I) | (c) Latin-key plants with D > 0 (Hammer: "not Latin") | (c) power to call a Latin key Latin, I / III |
|---|---|---|---|---|---|---|---|
| B1 | 4.48 | 100% (min 100%) | 4.91 | 100% (min 100%) | 65 / 66 | 98% | 0% / 0% |
| B1 part 2 | 4.45 | 100% (min 100%) | 4.93 | 100% (min 100%) | 37 / 45 | 93% | 0% / 0% |
| B3 | 4.42 | 100% (min 100%) | 5.01 | 100% (min 100%) | 76 / 83 | 98% | 1% / 0% |

**Real pass.**

| cipher | (a) best z (keytext, method, lag, model) | (b) best z | D, Methods I / III |
|---|---|---|---|
| B1 | 3.03 (10:E1215a II 0 en) | 4.21 (E1215b, letter, en, start 15926) | 122 / 91 |
| B1 part 2 | 2.98 (4:L1215 III -1 en) | 4.16 (L1215, letter, en, start 216) | 80 / 57 |
| B3 | 2.96 (7:E1215b I 3 en) | 4.53 (L1215, letter, la, start 3691) | 122 / 119 |

## 8. Bands

| cipher | H254 (i) signatures | H254 (ii) I/III ratio | H254 (iii) Hammer's Latin comparison | H255 held Magna Carta versions |
|---|---|---|---|---|
| B1 | called real by modulo, all, H_modulo (a numbering habit and, for part 2, the range; see 6.1; not evidence of a message) | ratio within the fabricated null; band too weak to decide | D = 122 / 91 (Hammer's reading: not Latin); the comparison calls a Latin key Latin 0% of the time: too weak to decide | no hit; closed for the held editions |
| B1 part 2 | called real by summary, modulo (a numbering habit and, for part 2, the range; see 6.1; not evidence of a message) | ratio within the fabricated null; band too weak to decide | D = 80 / 57 (Hammer's reading: not Latin); the comparison calls a Latin key Latin 0% of the time: too weak to decide | no hit; closed for the held editions |
| B1[207:] | called real by summary (a numbering habit and, for part 2, the range; see 6.1; not evidence of a message) | ratio within the fabricated null; band too weak to decide | n/a | n/a |
| B3 | not called real; band closed (power 0.94) | ratio within the fabricated null; band too weak to decide | D = 122 / 119 (Hammer's reading: not Latin); the comparison calls a Latin key Latin 1% of the time: too weak to decide | no hit; closed for the held editions |

## 9. Deviations

- *Readings fixed after step 1, before any null rank:* Kasiski uses next-occurrence distances and modulo uses α = 0.005 because those reproduce his B1/B2/B3 columns best (step 1 compared raw values only). Hammer's autoregression is not reproduced by any reading; both readings tried hardest are kept as features.
- *Range conditioning:* the brief asks for null and controls of the target's length and range. The fitted F model can run past the cipher's largest number, so every set is conditioned on max ≤ the target's largest number (decided before calibration, after a smoke test showed F_B3 draws up to 1,934).
- *Fitted genuine control for B1:* no genuine model is fitted to the whole of B1; the genuine encoders fitted to `B1[206:]` are run at B1's length.
- *H255:* none of Hammer's exact texts is held; other editions of the same documents stand in, and the Henry 1225 English versions are missing entirely. Reading-rule scans (page and line units) are not run: no held copy keeps a printed layout.
- *Post hoc:* section 6.1 (parity habit, range) was run after the real pass and changes no band.
- *Manifest row 6* (Statutes of the Realm, 1810) names the first identifier of an IA series whose volume number is not in the metadata; the volume must be confirmed before any fetch.
- *Hammer's "cross sums":* read as digit sums mod 26 compared with English, the only reading that fits "compared with English letter frequencies"; no value is printed, so it cannot be checked.

## 10. What would change the verdict

- The CS, NS and HS card decks or Hammer's CRYPTA printouts (offered for inspection at UNIVAC in 1970, p. 4) would add three real 1968 hand-made sequences to the human benchmarks and would settle the autoregression reading.
- A fabrication model that prefers even numbers and multiples of 5 and 10 (as a writer working from a page with printed markers would), and one that occasionally throws a number as far out as B1 part 2's 2,906, would test whether the calls on B1 and B1 part 2 survive a null that shares those habits. If they did, Hammer's modulo observation would stand as a genuine-encoder habit, still not as evidence of a message.
- For B3 the band is closed at 94% power against genuine encoders fitted to B3's shape; only a genuine encoding scheme unlike both the M3 encoders and the fitted ones could still look like B3 to these tests.
- Hammer's exact keytexts (Stubbs 9th edition, Swindler, the Britannica preamble) after approval of the manifest: they would replace the substitutes in section 7 with the same frozen thresholds; a hit would go through A1–A7.

## Files

- Code: `beale/m838_hammer.py` (runner), `beale/m838_stats.py` (CRYPTA/CRYPTT statistics), `beale/m838_printed.py` (transcription), `beale/m838_h255.py` (Magna Carta), `beale/m838_report*.py`.
- Data: `data/derived/hammer_replication/` (`ocr/` page images and text, `hammer_printed.json`, `reproduce.json`, `sims/`, `calib.json`, `lda_*.npz`, `frozen.json`, `h255_*.json`, `real.json`, `run.log`).
- Manifest (not fetched): `data/raw/hammer_magna_carta.planned_manifest.tsv`.
- Rebuild: `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m838_hammer transcribe|reproduce|sims|calib`, `.venv/bin/python -I beale/m838_h255.py manifest|calib`, then `freeze`, commit, `score`, `.venv/bin/python -I beale/m838_h255.py score`, `report`.

