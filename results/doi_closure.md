Status: done (2026-12-04)

# M8.3 DoI-family closure batch

**Regenerated 2026-12-10** on three corrected inputs: Beale's numbering of the Declaration (words 640 and 680), the 1885 layout rebuilt on it, and the pamphlet text checked against the printed pages (four of H233's key texts). With the earlier input files the stored values reproduce bit for bit (every real-cipher statistic and a sample of each kind of null and control block), so the differences come from the inputs. Earlier values: part 1 median p 0.47; F5 p 0.15-0.47, with B1 part 2 at T 2.50 against 3.70; F6 p 0.12-0.85; F7 p 0.39-0.71; F5 power on B1 part 1 0.99 (its p = 11 plants 9 of 10, now 7 of 10); H232 p 0.32-0.75; H234 p 0.04-0.80, with B3 at T 3.23; H236 p 0.77, and 35% against N2. Thresholds moved by at most 0.14 (H232 on B1, 3.83 to 3.97). No real score reaches its threshold, as frozen on 2026-12-04 or as regenerated; the closest are H234 on B3 (3.24 against 3.74) and F2 on B1 (3.14 against 3.82). F5 moved most because its offset solve is a local search: on B1 part 2 the earlier p = 7 offsets still score -5.65 on the corrected numbering, where the new solve stops at -5.80. No band and no conclusion changes.

## Bottom line

**Part 1 (the seven M8.3 families): nothing.** None of the seven Declaration-based readings turns B1, B1 part 1, B1 part 2 or B3 into English, under Beale's numbering or the plain count. The readings are: above-range nulls, decimation, Baconian bits, positional nulls, periodic additives, progressive additives, and page or line counting on the 1885 layout. All 28 (family, cipher) cells sit inside their shuffled nulls: family-wise p from 0.11 to 0.995, median 0.48, with none near the alpha = 0.01 threshold. The B1[207:] boundary check agrees. The tests had the power to see a real message. English encoded the way B2 was encoded, then put through each variant at the cipher's own length, was found 85-100% of the time at the same thresholds (most cells 100%), and B2 itself came back (94-99.5% of its letters) under every one of 25 re-encodings. Each family is therefore **closed** for each cipher under the acceptance rule (control found >= 80%), over the coverage stated below. The weakest sub-case is Bacon on marker words in the 206-number part 1 (45-50% power). It is ruled out separately: a marker-word Bacon cipher needs 36-64% of its numbers on marker words, and these ciphers have 8-17%. (line, word) number pairs are ruled out the same way: at most 15 of the 309 pairs in any cipher even point inside the printed page.

**Part 2 (ledger rows H232-H237, added by the coordinator): nothing either.** Every row was calibrated the same way: controls, then a family-wise null, then thresholds frozen, then the real ciphers. None reaches its alpha = 0.01 threshold on B1, B1 part 1, B1 part 2 or B3:
- **H232(a) relative addressing on the DoI** (each number counts on or back from the previous position, Beale / plain words or letters, with or without slip tolerance): p = 0.31-0.75. Control power 1.0 even when the encoder miscounts 1% of numbers. **Closed** on the DoI. Part (b), an unknown book, is not done here.
- **H233 running key on the DoI decode** (16 local key streams: the DoI, B2's plaintext, the narrator, Morriss, each Beale letter and the whole pamphlet, as letters and as word initials; Vigenere, Beaufort and variant Beaufort; every offset): p = 0.38-0.99. Power 1.0. **Closed** for those keys.
- **H234 papers keying each other** (another paper's numbers added or subtracted at every alignment; or number n pointing into another paper or a join of papers): p = 0.04-0.81. Power 1.0. **Closed.** The lowest, B3 at p = 0.04 (T 3.24 against T99 3.74), is a tail of the alignment search: its decode reads 279 of 618 letters at -6.34, DoI-noise level, and about 0.6 of the 16 cells would reach p <= 0.04 by chance.
- **H236 above-range numbers as printer's merges:** splitting part 1's six makes the alphabet walk no more regular than splitting random values (p = 0.76; control power 0.58, so **evidence against**). Independently, all 11 lie in 1317-2906, while only 29% of B1's own adjacent pairs run together land that low (P = 1.3e-6 for 11 merges). At most a few can be merges; B2's rate predicts about 0.7.
- **H237 periodicity** (distribution against position mod k, k = 2-12, against drift-keeping block shuffles): p = 0.35-0.96; B2's reference p = 0.42. Power 1.0 for record sequences, even with 30% noise. **Closed:** no fixed-period structured-record reading fits.

## Method

**Targets.** B1 (520 numbers), B1 part 1 = B1[:206], B1 part 2 = B1[206:] (314) and B3 (618), plus B1[207:] as a check on the part boundary. **Numberings.** Beale's printed numbering (`data/derived/doi_beale.json`, key length N = 1312, his 811 -> y and 1005 -> x conventions kept) and the plain running count of printed tokens (`beale.doi.numbering("sequential")`, N = 1321). B1 has 11 numbers above 1312 and 10 above 1321; B3 has none above 975.

| Family | What is read | Variants | Beyond M5 |
|---|---|---|---|
| F1 above-range nulls / wrap | Numbers above the key length are nulls (dropped), wrap mod N, or reflect back from the end; N = 1312 (Beale) / 1321 (plain). | 6 | M5 dropped or wrapped numbers above 1312 under Beale's numbering only, for whole B1 and B3. New: the plain count (N = 1321), reflection, the B1 parts, and a family-wise threshold. |
| F2 decimation | Every n-th number (n = 2-10, every phase) is the message; the rest are nulls. | 108 | not in M5 |
| F3 Baconian | 5-bit groups of a binary feature: parity; above a threshold (scanned over the 20-80% quantiles, includes the median); decoded letter vowel; decoded letter in n-z; number on a printed marker word. 24- and 26-letter alphabets, both polarities, 5 phases. | 160 | not in M5 |
| F4 positional nulls | First or last k numbers dropped (k = 1-20); a null at every m-th position (m = 2-10, every phase). | 188 | not in M5 (identity is M5's baseline) |
| F5 periodic additive | cipher = key position + a[i mod p] (mod N), p = 1-12; offsets solved (LLR shortlist of 128 per class, exact cyclic bigram DP, quadgram coordinate ascent over all N offsets). | 24 | M5: Vigenere on letters and constant offsets of +-30 words only |
| F6 progressive additive | cipher = key position + a0 + d*i, or + a0 + d*floor(i/10) (rows of ten), mod N; d = +-1..+-10; a0 slid over all N values. | 80 | not in M5 |
| F7 page / line counting | 1885 layout: word n of a fixed page (wrapping in the page, or running on); line*r + word (r = 10, 12, 14, 16; 0/1-based); word*100 + line; letter n of a fixed page; line*r + letter (r = 10, 100). (line, word) pairs: structural test. | 69 | M5 had the letter stream from word 1 only |

**Statistic.** Each variant turns the cipher into letters (undefined letters dropped, as in M5) and is scored by the mean quadgram log10-probability (M5's score; English about -4.15, DoI noise about -6.7). F5 scores the best decode after solving the offsets; F6 scores (best - mean) / sd over all start offsets a0 (M6-style sliding z). Every variant's score is standardized against order-shuffled copies of the same cipher (M5's shuffled-null z), tail-matched: z = 2.576 (x - median) / (q99.5 - median), so each variant's own 99.5th null percentile sits at z = 2.576 (for a Gaussian null this is the usual z; it stops a few short, skewed decodes - Bacon on marker words - from dominating the maximum). A family's statistic T is the maximum over all its variants and both numberings. Null rows are cross-fitted (each half of the shuffles standardized with the other half's parameters).

**Family-wise threshold.** The whole family is rerun on order-shuffled copies of the cipher (2,000 shuffles; F5 1,000). The threshold is the 99th percentile of T (alpha = 0.01, the acceptance rule's family-wise level); the 95th is shown for comparison with older reports. Each (family, cipher) cell is its own family; across the 7 x 4 main cells about 0.3 false alarms are expected under the global null, so any cell over its threshold must also pass the acceptance rule's held-out-halves test (A2) before it means anything.

**Positive controls.** Random passages of the period English corpus are encoded with a B2-like encoder under the planted variant, at the target's exact length: homophone of rank r chosen with weight exp(-0.17 r) (B2's mean homophone rank is 5.4), marker words weighted x2.0 (B2 uses 17% marker words), 1% of numbers off by one. Nulls inserted by a variant are drawn from the target cipher's own numbers. A control counts as found when its T reaches the target's threshold; '(correct)' also requires the best variant to be the planted one or an equivalent reading. Sub-variants are planted in rotation (e.g. each n of F2, each p of F5). Status bands follow `results/acceptance_rule.md` section C: found >= 80% closed, 50-80% evidence against, < 50% too weak.

**B2 self-control.** B2's own numbers (its true words; renumbered by word identity for the plain count) re-encoded under representative variants of every family; for the Baconian and letter-count readings, B2's plaintext is re-encoded. It must give back B2's plaintext.

## Controls

### Family-wise thresholds (T at alpha = 0.01) and power

| Family | Cipher | Null shuffles | Variants scored | T95 | T99 | Controls | Power at T99 (correct) | Power at T95 | Band |
|---|---|---|---|---|---|---|---|---|---|
| F1 above-range nulls / wrap | B1 (520) | 2000 | 6 | 2.09 | 2.738 | 60 | 1.00 (1.00) | 1.0 | closed |
| F1 above-range nulls / wrap | B1 part 1 = B1[:206] (206) | 2000 | 6 | 2.195 | 2.833 | 60 | 1.00 (1.00) | 1.0 | closed |
| F1 above-range nulls / wrap | B1 part 2 = B1[206:] (314) | 2000 | 6 | 2.166 | 2.799 | 60 | 1.00 (1.00) | 1.0 | closed |
| F1 above-range nulls / wrap | B3 (618) | 2000 | 6 | 2.031 | 2.603 | 60 | 1.00 (1.00) | 1.0 | closed |
| F1 above-range nulls / wrap | B1[207:] (313; boundary sensitivity) | 2000 | 6 | 2.065 | 2.748 | 60 | 1.00 (1.00) | 1.0 | closed |
| F2 decimation | B1 (520) | 2000 | 108 | 3.417 | 3.822 | 180 | 1.00 (1.00) | 1.0 | closed |
| F2 decimation | B1 part 1 = B1[:206] (206) | 2000 | 108 | 3.384 | 3.814 | 180 | 0.98 (0.97) | 1.0 | closed |
| F2 decimation | B1 part 2 = B1[206:] (314) | 2000 | 108 | 3.338 | 3.713 | 180 | 0.99 (0.99) | 0.994 | closed |
| F2 decimation | B3 (618) | 2000 | 108 | 3.423 | 3.909 | 180 | 1.00 (1.00) | 1.0 | closed |
| F2 decimation | B1[207:] (313; boundary sensitivity) | 2000 | 108 | 3.347 | 3.825 | 180 | 0.99 (0.99) | 0.994 | closed |
| F3 Baconian | B1 (520) | 2000 | 160 | 3.807 | 4.635 | 160 | 1.00 (1.00) | 1.0 | closed |
| F3 Baconian | B1 part 1 = B1[:206] (206) | 2000 | 140 | 3.603 | 4.072 | 160 | 0.86 (0.85) | 0.881 | closed |
| F3 Baconian | B1 part 2 = B1[206:] (314) | 2000 | 145 | 3.611 | 4.167 | 160 | 0.95 (0.89) | 0.969 | closed |
| F3 Baconian | B3 (618) | 2000 | 160 | 3.712 | 4.332 | 160 | 1.00 (0.95) | 1.0 | closed |
| F3 Baconian | B1[207:] (313; boundary sensitivity) | 2000 | 144 | 3.633 | 4.289 | 160 | 0.97 (0.89) | 0.988 | closed |
| F4 positional nulls | B1 (520) | 2000 | 188 | 3.21 | 3.759 | 120 | 1.00 (1.00) | 1.0 | closed |
| F4 positional nulls | B1 part 1 = B1[:206] (206) | 2000 | 188 | 3.275 | 3.917 | 120 | 1.00 (1.00) | 1.0 | closed |
| F4 positional nulls | B1 part 2 = B1[206:] (314) | 2000 | 188 | 3.221 | 3.7 | 120 | 1.00 (1.00) | 1.0 | closed |
| F4 positional nulls | B3 (618) | 2000 | 188 | 3.243 | 3.84 | 120 | 1.00 (1.00) | 1.0 | closed |
| F4 positional nulls | B1[207:] (313; boundary sensitivity) | 2000 | 188 | 3.261 | 3.718 | 120 | 1.00 (1.00) | 1.0 | closed |
| F5 periodic additive | B1 (520) | 1000 | 24 | 3.088 | 3.676 | 120 | 1.00 (1.00) | 1.0 | closed |
| F5 periodic additive | B1 part 1 = B1[:206] (206) | 1000 | 24 | 3.018 | 3.552 | 120 | 0.97 (0.97) | 0.975 | closed |
| F5 periodic additive | B1 part 2 = B1[206:] (314) | 1000 | 24 | 3.121 | 3.622 | 120 | 1.00 (1.00) | 1.0 | closed |
| F5 periodic additive | B3 (618) | 1000 | 24 | 3.02 | 3.628 | 120 | 1.00 (1.00) | 1.0 | closed |
| F5 periodic additive | B1[207:] (313; boundary sensitivity) | 1000 | 24 | 3.01 | 3.512 | 120 | 1.00 (1.00) | 1.0 | closed |
| F6 progressive additive | B1 (520) | 2000 | 80 | 3.629 | 4.272 | 80 | 1.00 (1.00) | 1.0 | closed |
| F6 progressive additive | B1 part 1 = B1[:206] (206) | 2000 | 80 | 3.543 | 4.109 | 80 | 1.00 (1.00) | 1.0 | closed |
| F6 progressive additive | B1 part 2 = B1[206:] (314) | 2000 | 80 | 3.577 | 4.333 | 80 | 1.00 (1.00) | 1.0 | closed |
| F6 progressive additive | B3 (618) | 2000 | 80 | 3.567 | 4.161 | 80 | 1.00 (1.00) | 1.0 | closed |
| F6 progressive additive | B1[207:] (313; boundary sensitivity) | 2000 | 80 | 3.618 | 4.302 | 80 | 1.00 (1.00) | 1.0 | closed |
| F7 page / line counting | B1 (520) | 2000 | 69 | 3.233 | 3.756 | 138 | 1.00 (1.00) | 1.0 | closed |
| F7 page / line counting | B1 part 1 = B1[:206] (206) | 2000 | 69 | 3.196 | 3.615 | 138 | 1.00 (1.00) | 1.0 | closed |
| F7 page / line counting | B1 part 2 = B1[206:] (314) | 2000 | 69 | 3.202 | 3.639 | 138 | 1.00 (1.00) | 1.0 | closed |
| F7 page / line counting | B3 (618) | 2000 | 69 | 3.202 | 3.579 | 138 | 1.00 (1.00) | 1.0 | closed |
| F7 page / line counting | B1[207:] (313; boundary sensitivity) | 2000 | 69 | 3.157 | 3.651 | 138 | 1.00 (1.00) | 1.0 | closed |

### F5: how much the offset solve fits noise, per period (Beale numbering)

Mean quadgram score of the best solve on shuffled ciphers (mean +- sd), and on the real cipher once scored. More free offsets fit noise better, which is why each period is standardized by its own null before the family maximum is taken.

| Cipher | p=1 | p=2 | p=4 | p=6 | p=8 | p=10 | p=12 |
|---|---|---|---|---|---|---|---|
| B1 (520) | -6.73+-0.05 (-6.73) | -6.64+-0.07 (-6.58) | -6.41+-0.07 (-6.33) | -6.22+-0.07 (-6.26) | -6.07+-0.07 (-6.04) | -5.94+-0.07 (-5.89) | -5.83+-0.07 (-5.83) |
| B1 part 1 = B1[:206] (206) | -6.45+-0.09 (-6.41) | -6.31+-0.10 (-6.13) | -5.96+-0.10 (-5.87) | -5.67+-0.10 (-5.71) | -5.45+-0.10 (-5.39) | -5.27+-0.10 (-5.28) | -5.11+-0.09 (-5.21) |
| B1 part 2 = B1[206:] (314) | -6.62+-0.06 (-6.65) | -6.49+-0.09 (-6.41) | -6.20+-0.09 (-6.31) | -5.96+-0.09 (-6.04) | -5.77+-0.08 (-5.87) | -5.61+-0.08 (-5.65) | -5.47+-0.08 (-5.40) |
| B3 (618) | -6.72+-0.05 (-6.76) | -6.63+-0.06 (-6.69) | -6.44+-0.07 (-6.49) | -6.28+-0.07 (-6.31) | -6.14+-0.07 (-6.27) | -6.02+-0.07 (-5.88) | -5.92+-0.06 (-5.91) |

For scale: English scores about -4.15; B2-like English through a planted p = 12 additive is recovered at about -4.1 to -4.6.

### Power by sub-variant (at T99; groups below 0.8 in bold)

- **F1 above-range nulls / wrap**
  - B1 (520): drop 1.00, reflect 1.00, wrap 1.00
  - B1 part 1 = B1[:206] (206): drop 1.00, reflect 1.00, wrap 1.00
  - B1 part 2 = B1[206:] (314): drop 1.00, reflect 1.00, wrap 1.00
  - B3 (618): drop 1.00, reflect 1.00, wrap 1.00
  - B1[207:] (313; boundary sensitivity): drop 1.00, reflect 1.00, wrap 1.00
- **F2 decimation**
  - B1 (520): n=2 1.00, n=3 1.00, n=4 1.00, n=5 1.00, n=6 1.00, n=7 1.00, n=8 1.00, n=9 1.00, n=10 1.00
  - B1 part 1 = B1[:206] (206): n=2 1.00, n=3 1.00, n=4 1.00, n=5 1.00, n=6 1.00, n=7 1.00, n=8 0.95, n=9 0.95, n=10 0.90
  - B1 part 2 = B1[206:] (314): n=2 1.00, n=3 1.00, n=4 1.00, n=5 1.00, n=6 1.00, n=7 1.00, n=8 1.00, n=9 0.95, n=10 1.00
  - B3 (618): n=2 1.00, n=3 1.00, n=4 1.00, n=5 1.00, n=6 1.00, n=7 1.00, n=8 1.00, n=9 1.00, n=10 1.00
  - B1[207:] (313; boundary sensitivity): n=2 1.00, n=3 1.00, n=4 1.00, n=5 1.00, n=6 1.00, n=7 1.00, n=8 1.00, n=9 0.95, n=10 1.00
- **F3 Baconian**
  - B1 (520): am:beale 1.00, am:plain 1.00, high 1.00, marker:beale 1.00, marker:plain 1.00, parity 1.00, vowel:beale 1.00, vowel:plain 1.00
  - B1 part 1 = B1[:206] (206): am:beale 1.00, am:plain 1.00, high 0.90, **marker:beale 0.50**, **marker:plain 0.45**, parity 1.00, vowel:beale 1.00, vowel:plain 1.00
  - B1 part 2 = B1[206:] (314): am:beale 1.00, am:plain 1.00, high 1.00, marker:beale 1.00, **marker:plain 0.60**, parity 1.00, vowel:beale 1.00, vowel:plain 1.00
  - B3 (618): am:beale 1.00, am:plain 1.00, high 1.00, marker:beale 1.00, marker:plain 1.00, parity 1.00, vowel:beale 1.00, vowel:plain 1.00
  - B1[207:] (313; boundary sensitivity): am:beale 1.00, am:plain 1.00, high 1.00, marker:beale 1.00, marker:plain 0.80, parity 1.00, vowel:beale 1.00, vowel:plain 1.00
- **F4 positional nulls**
  - B1 (520): every m=2 1.00, every m=3 1.00, every m=4 1.00, every m=5 1.00, every m=6 1.00, every m=7 1.00, every m=8 1.00, every m=9 1.00, every m=10 1.00, first 1.00, last 1.00
  - B1 part 1 = B1[:206] (206): every m=2 1.00, every m=3 1.00, every m=4 1.00, every m=5 1.00, every m=6 1.00, every m=7 1.00, every m=8 1.00, every m=9 1.00, every m=10 1.00, first 1.00, last 1.00
  - B1 part 2 = B1[206:] (314): every m=2 1.00, every m=3 1.00, every m=4 1.00, every m=5 1.00, every m=6 1.00, every m=7 1.00, every m=8 1.00, every m=9 1.00, every m=10 1.00, first 1.00, last 1.00
  - B3 (618): every m=2 1.00, every m=3 1.00, every m=4 1.00, every m=5 1.00, every m=6 1.00, every m=7 1.00, every m=8 1.00, every m=9 1.00, every m=10 1.00, first 1.00, last 1.00
  - B1[207:] (313; boundary sensitivity): every m=2 1.00, every m=3 1.00, every m=4 1.00, every m=5 1.00, every m=6 1.00, every m=7 1.00, every m=8 1.00, every m=9 1.00, every m=10 1.00, first 1.00, last 1.00
- **F5 periodic additive**
  - B1 (520): p=1 1.00, p=2 1.00, p=3 1.00, p=4 1.00, p=5 1.00, p=6 1.00, p=7 1.00, p=8 1.00, p=9 1.00, p=10 1.00, p=11 1.00, p=12 1.00
  - B1 part 1 = B1[:206] (206): p=1 1.00, p=2 1.00, p=3 1.00, p=4 1.00, p=5 1.00, p=6 1.00, p=7 1.00, p=8 1.00, p=9 1.00, p=10 1.00, **p=11 0.70**, p=12 1.00
  - B1 part 2 = B1[206:] (314): p=1 1.00, p=2 1.00, p=3 1.00, p=4 1.00, p=5 1.00, p=6 1.00, p=7 1.00, p=8 1.00, p=9 1.00, p=10 1.00, p=11 1.00, p=12 1.00
  - B3 (618): p=1 1.00, p=2 1.00, p=3 1.00, p=4 1.00, p=5 1.00, p=6 1.00, p=7 1.00, p=8 1.00, p=9 1.00, p=10 1.00, p=11 1.00, p=12 1.00
  - B1[207:] (313; boundary sensitivity): p=1 1.00, p=2 1.00, p=3 1.00, p=4 1.00, p=5 1.00, p=6 1.00, p=7 1.00, p=8 1.00, p=9 1.00, p=10 1.00, p=11 1.00, p=12 1.00
- **F6 progressive additive**
  - B1 (520): num 1.00, row10 1.00
  - B1 part 1 = B1[:206] (206): num 1.00, row10 1.00
  - B1 part 2 = B1[206:] (314): num 1.00, row10 1.00
  - B3 (618): num 1.00, row10 1.00
  - B1[207:] (313; boundary sensitivity): num 1.00, row10 1.00
- **F7 page / line counting**
  - B1 (520): linew 1.00, lletter 1.00, page_runon 1.00, page_wrap 1.00, pletter_runon 1.00, pletter_wrap 1.00, wordline 1.00
  - B1 part 1 = B1[:206] (206): linew 1.00, lletter 1.00, page_runon 1.00, page_wrap 1.00, pletter_runon 1.00, pletter_wrap 1.00, wordline 1.00
  - B1 part 2 = B1[206:] (314): linew 1.00, lletter 1.00, page_runon 1.00, page_wrap 1.00, pletter_runon 1.00, pletter_wrap 1.00, wordline 1.00
  - B3 (618): linew 1.00, lletter 1.00, page_runon 1.00, page_wrap 1.00, pletter_runon 1.00, pletter_wrap 1.00, wordline 1.00
  - B1[207:] (313; boundary sensitivity): linew 1.00, lletter 1.00, page_runon 1.00, page_wrap 1.00, pletter_runon 1.00, pletter_wrap 1.00, wordline 1.00

### B2 re-encoded under each family (must be recovered)

| Family | Planted variant | Numbers | z of planted variant | T | Best variant | Letters recovered | Recovered |
|---|---|---|---|---|---|---|---|
| F1 | drop:beale | 779 | 32.6 | 32.6 | drop:beale | 0.995 | yes |
| F1 | wrap:beale | 763 | 32.6 | 32.6 | wrap:beale | 0.995 | yes |
| F1 | drop:plain | 779 | 32.14 | 32.14 | drop:plain | 0.978 | yes |
| F2 | dec:beale:3:1 | 2290 | 14.35 | 14.35 | dec:beale:3:1 | 0.995 | yes |
| F2 | dec:beale:7:4 | 5345 | 7.91 | 7.91 | dec:beale:7:4 | 0.995 | yes |
| F2 | dec:plain:5:0 | 3815 | 11.51 | 11.51 | dec:plain:5:0 | 0.978 | yes |
| F3 | bacon:parity:26:0:2 | 3817 | 16.26 | 16.26 | bacon:parity:26:0:2 | 0.950 | yes |
| F3 | bacon:vowel:beale:24:1:0 | 3815 | 19.14 | 19.14 | bacon:vowel:beale:24:1:0 | 0.944 | yes |
| F3 | bacon:marker:plain:26:0:3 | 3818 | 18.31 | 18.31 | bacon:marker:plain:26:0:3 | 0.955 | yes |
| F3 | bacon:high:24:0:1 | 3816 | 9.42 | 9.42 | bacon:high:24:0:1 | 0.958 | yes |
| F3 | bacon:am:beale:26:1:4 | 3819 | 16.66 | 16.66 | bacon:am:beale:26:1:4 | 0.948 | yes |
| F4 | first:beale:13 | 776 | 29.69 | 29.79 | first:beale:17 | 0.995 | yes |
| F4 | last:plain:7 | 770 | 30.15 | 31.67 | first:plain:4 | 0.978 | yes |
| F4 | every:beale:4:1 | 1017 | 25.41 | 25.41 | every:beale:4:1 | 0.995 | yes |
| F5 | periodic:beale:5 | 763 | 30.67 | 30.67 | periodic:beale:5 | 0.995 | yes |
| F5 | periodic:beale:12 | 763 | 30.33 | 30.33 | periodic:beale:12 | 0.995 | yes |
| F5 | periodic:plain:7 | 763 | 28.55 | 28.55 | periodic:plain:7 | 0.978 | yes |
| F6 | prog:beale:num:3 | 763 | 23.82 | 23.82 | prog:beale:num:3 | 0.995 | yes |
| F6 | prog:beale:row10:-7 | 763 | 22.61 | 22.61 | prog:beale:row10:-7 | 0.995 | yes |
| F6 | prog:plain:num:-1 | 763 | 21.21 | 21.21 | prog:plain:num:-1 | 0.978 | yes |
| F7 | page_wrap:beale:18 | 763 | 26.96 | 27.5 | page_runon:beale:18 | 0.954 | yes |
| F7 | linew:beale:10:A:1 | 763 | 27.27 | 27.27 | linew:beale:10:A:1 | 0.995 | yes |
| F7 | wordline:beale:1:1 | 763 | 17.73 | 17.73 | wordline:beale:1:1 | 0.995 | yes |
| F7 | pletter_wrap:19 | 763 | 25.62 | 25.67 | pletter_runon:19 | 0.992 | yes |
| F7 | lletter:10:B:0 | 763 | 25.31 | 25.31 | lletter:10:B:0 | 0.988 | yes |

z and T use B3's null standardization; 'recovered' = planted variant's z above B3's T99 and >= 90% of B2's plaintext read back (B2 itself reads 759/763 = 0.995 under Beale's numbering, 0.978 when its words are renumbered by the plain count).

### Structural tests (no decoding needed)

- **(line, word) pairs of numbers.** For any pair reading, the word field (one phase) must be <= 16 (no printed line holds more than 16 words) and the line field <= 122. Share of numbers <= 16 in either phase: B1 0.10 / 0.07; B1 part 1 = B1[:206] 0.10 / 0.10; B1 part 2 = B1[206:] 0.10 / 0.05; B3 0.07 / 0.06; B1[207:] 0.05 / 0.10. At most 12 of 260, 4 of 103, 9 of 157, 15 of 309, 9 of 156 pairs point inside the page under any numbering, order or phase. A pair cipher is ruled out (a B2-like pair encoding has every word field <= 16). Page-line-word triples are ruled out the same way: only 3.7%, 3.4%, 3.8%, 3.6%, 3.8% of numbers are page numbers 17-20.
- **Bacon on marker words.** English Bacon codes have 40% 1-bits (26 letters) or 36% (24 letters), and 1 minus that with the other polarity, so a Bacon cipher in marker words needs 36-64% of its numbers on marker words. Observed (Beale / plain numbering): B1 14% / 12%; B1 part 1 = B1[:206] 18% / 15%; B1 part 2 = B1[206:] 12% / 10%; B3 8% / 10%; B1[207:] 12% / 10%. Ruled out for every cipher regardless of decoding power. The other features' 1-bit shares (parity, vowel, n-z) fall inside or near the English range and are left to the decoding test.

## Results

| Family | Cipher | T real | T99 | Family-wise p | Over T99? | Best variant | Its decode (first 40) |
|---|---|---|---|---|---|---|---|
| F1 above-range nulls / wrap | B1 (520) | 0.729 | 2.738 | 0.4748 | no | wrap:beale | `sbsnetfaagcdottucwwtwtaaisdbtidttswtabaa` |
| F1 above-range nulls / wrap | B1 part 1 = B1[:206] (206) | 0.284 | 2.833 | 0.6867 | no | wrap:plain | `scsbbtfcbgidgtrrewotwtamiwdtiidtgbwttaab` |
| F1 above-range nulls / wrap | B1 part 2 = B1[206:] (314) | 0.646 | 2.799 | 0.4893 | no | wrap:beale | `powtaombblsoesaoosispctaolbtflhtoasgowte` |
| F1 above-range nulls / wrap | B3 (618) | 0.374 | 2.603 | 0.5472 | no | drop:plain | `aiwhgbihattttsatttidlmteocttmwtfstewdttb` |
| F1 above-range nulls / wrap | B1[207:] (313; boundary sensitivity) | 0.587 | 2.748 | 0.5087 | no | wrap:beale | `owtaombblsoesaoosispctaolbtflhtoasgowten` |
| F2 decimation | B1 (520) | 3.14 | 3.822 | 0.1109 | no | dec:beale:6:5 | `tdwaitabipwataconpcthutoanadsarejotlocta` |
| F2 decimation | B1 part 1 = B1[:206] (206) | 3.118 | 3.814 | 0.1149 | no | dec:beale:6:5 | `tdwaitabipwataconpcthutoanadsarejo` |
| F2 decimation | B1 part 2 = B1[206:] (314) | 2.639 | 3.713 | 0.4108 | no | dec:plain:5:1 | `aaoufbpeasattaamesibhhearticoatfopatsawo` |
| F2 decimation | B3 (618) | 2.387 | 3.909 | 0.6452 | no | dec:plain:10:5 | `btcwatlitattthawmahgsciowecattobwagstesp` |
| F2 decimation | B1[207:] (313; boundary sensitivity) | 2.774 | 3.825 | 0.3198 | no | dec:plain:5:0 | `aaoufbpeasattaamesibhhearticoatfopatsawo` |
| F3 Baconian | B1 (520) | 2.899 | 4.635 | 0.3488 | no | bacon:high:24:1:3 | `carkapaaaainecatwakba?arratcraaeea??tcla` |
| F3 Baconian | B1 part 1 = B1[:206] (206) | 1.632 | 4.072 | 0.995 | no | bacon:marker:plain:26:0:0 | `baaarbjaaacgaqeemaeiaaadibiaqamaaceagari` |
| F3 Baconian | B1 part 2 = B1[206:] (314) | 2.701 | 4.167 | 0.4413 | no | bacon:vowel:plain:26:1:4 | `zls???lle???l???htx??yr?htp?rov?pr???ozg` |
| F3 Baconian | B3 (618) | 2.143 | 4.332 | 0.913 | no | bacon:parity:24:1:2 | `w?o??tt??fp?hduor?b?c?x?olcp?blith?n?ap?` |
| F3 Baconian | B1[207:] (313; boundary sensitivity) | 2.668 | 4.289 | 0.4798 | no | bacon:vowel:plain:26:1:3 | `zls???lle???l???htx??yr?htp?rov?pr???ozg` |
| F4 positional nulls | B1 (520) | 1.595 | 3.759 | 0.7911 | no | every:plain:6:3 | `scsbtfc?idgtrewotwamiwdiidtgwttaabpliabw` |
| F4 positional nulls | B1 part 1 = B1[:206] (206) | 1.507 | 3.917 | 0.8201 | no | every:plain:2:1 | `ssbf?igreowaididgwtablabolffkleatiooppta` |
| F4 positional nulls | B1 part 2 = B1[206:] (314) | 2.14 | 3.7 | 0.4688 | no | every:plain:5:2 | `patmcabasossouisffattbothpmogetenaweasat` |
| F4 positional nulls | B3 (618) | 2.181 | 3.84 | 0.4543 | no | every:plain:7:0 | `iwhgbiattttstttidlteocttwtfstedttboatdat` |
| F4 positional nulls | B1[207:] (313; boundary sensitivity) | 2.094 | 3.718 | 0.4853 | no | every:plain:5:1 | `atmcabasossouisffattbothpmogetenaweasatt` |
| F5 periodic additive | B1 (520) | 2.075 | 3.676 | 0.4535 | no | periodic:plain:12 | `ooeaaporhoatwadiathtwchshhistcalgrsepota` |
| F5 periodic additive | B1 part 1 = B1[:206] (206) | 2.556 | 3.552 | 0.1558 | no | periodic:plain:6 | `sitotlooriteaatitowsocshabasrehiltpaenpt` |
| F5 periodic additive | B1 part 2 = B1[206:] (314) | 1.586 | 3.622 | 0.7632 | no | periodic:plain:2 | `ctdhsasichtotaahhhsrcwoooaastaeadpteaaab` |
| F5 periodic additive | B3 (618) | 2.067 | 3.628 | 0.4066 | no | periodic:beale:10 | `sattptoaortteatpateahtosfeatoltatposahec` |
| F5 periodic additive | B1[207:] (313; boundary sensitivity) | 2.237 | 3.512 | 0.3377 | no | periodic:beale:6 | `tlawsotatoftotfooteasislaiduedersassoppa` |
| F6 progressive additive | B1 (520) | 2.286 | 4.272 | 0.5682 | no | prog:beale:row10:5 | `ttlwsttpaosietoisschtustaothlbfpgdttffap` |
| F6 progressive additive | B1 part 1 = B1[:206] (206) | 2.498 | 4.109 | 0.4318 | no | prog:plain:row10:-6 | `mbtsofaaehoieaofdsdalfdmopaataitthewspit` |
| F6 progressive additive | B1 part 2 = B1[206:] (314) | 1.891 | 4.333 | 0.8401 | no | prog:beale:row10:5 | `tigatotoanwitsootbactoawaatotadatsfcnult` |
| F6 progressive additive | B3 (618) | 3.138 | 4.161 | 0.1279 | no | prog:beale:num:4 | `tottidplafhtuabcrtaatfoahfehpowtoltoathu` |
| F6 progressive additive | B1[207:] (313; boundary sensitivity) | 1.856 | 4.302 | 0.8566 | no | prog:plain:num:-5 | `hpwptofrlahfpbhmoartoftatoetwhoocotuadto` |
| F7 page / line counting | B1 (520) | 2.083 | 3.756 | 0.6652 | no | page_runon:plain:20 | `??w???a??a???s?????wp?d??????dia??p?????` |
| F7 page / line counting | B1 part 1 = B1[:206] (206) | 1.98 | 3.615 | 0.7376 | no | wordline:beale:1:1 | `?b??????????a?t??oe?????ho??l???t???eonh` |
| F7 page / line counting | B1 part 2 = B1[206:] (314) | 2.598 | 3.639 | 0.2674 | no | linew:beale:12:B:1 | `tothtc?e?tt?tt??lt?ttpibbthadtho??cafetw` |
| F7 page / line counting | B3 (618) | 2.148 | 3.579 | 0.5882 | no | wordline:beale:0:1 | `btbfoafhichshytoahit?heofoalpstaptsfitwf` |
| F7 page / line counting | B1[207:] (313; boundary sensitivity) | 2.415 | 3.651 | 0.4063 | no | linew:beale:12:B:1 | `othtc?e?tt?tt??lt?ttpibbthadtho??cafetw?` |

**No cell crosses its threshold**; the best real T in every family is at or below its null's typical maximum (null T means 0.5-3.4). The top decodes are DoI-initial noise ('tdwaitabipwataconpcthu...', 'tottidplafhtuabcrtaat...'). The highest raw score among the solved readings is F5 on B1 part 1 (p = 6, plain count): -5.42, against -5.67 +- 0.10 for the same solve on shuffles (z = 2.6, family-wise p = 0.16) and about -4.2 for English: six free offsets fitting noise. Full top-5 decodes per cell are in `results/doi_closure.json` (`real`).

# Part 2: ledger rows H232-H237 (coordinator's addition, 2026-12-04)

Five hypotheses from `results/hypothesis_ledger.md` (Gaps, 'Added by the strategy review'), tested under the same rules as part 1: controls and a family-wise null first, thresholds frozen, then the real ciphers. Targets B1, B1 part 1 = B1[:206], B1 part 2 = B1[206:], B3 (H237 also B2 as a reference). The per-variant standardization, family maximum and alpha = 0.01 threshold are as in part 1.

Not done here: H232(b), relative addressing in an unknown book. It needs a new gather inside the corpus scan, which belongs with the key-scan workstreams (M6 / M8.2).

## Method

| Row | What is tested | Variants |
|---|---|---|
| H232(a) relative addressing on the DoI | Relative addressing on the DoI: position_i = position_(i-1) + dir * (n_i + delta), wrapping at the key length; keys: Beale's numbering (1312 words), plain count (1321), the DoI letter stream (6,527 letters); dir = +1 (count on) or -1 (count back); delta = 0 or -1 (the current word counts as 1); start slid over every key position. Two statistics per reading: exact (M6-style sliding z) and slip-tolerant (dynamic program letting the start shift by +-1 or +-10 between quadgrams, each shift costing 8 log10 units, since one miscounted number shifts every later position). | 24 |
| H233 running-key layer on the DoI decode | Running key on the DoI decode (Beale / plain numbering, undefined letters dropped): plaintext = decode - key (Vigenere), key - decode (Beaufort) or decode + key (variant Beaufort), the key read from a local text at every offset (cyclic). Key texts, each as a letter stream and as word initials: the DoI, B2's plaintext, the narrator's text, Morriss's statement, Beale's three letters separately, and the whole pamphlet prose. Statistic: sliding z over offsets. | 96 |
| H234 the papers keying each other | The papers key each other. Additive: t_i = c_i - y_(i+a), y_(i+a) - c_i or c_i + y_(i+a), y = another paper's numbers at cyclic alignment a (slid), then the DoI lookup with wrap or drop. Indirection: number n is replaced by the n-th number of B1, B2, B3 or any ordered join of two or three of them, which is then looked up in the DoI (drop or wrap past the end). | 96 |
| H237 periodicity (structured records) | Periodicity of the number distribution: for k = 2-12, Kruskal-Wallis on values, chi-square on quintile bands and chi-square on digit counts across position mod k (33 tests, each as a z by Wilson-Hilferty). Null: block shuffles (blocks of 5-25 numbers), which keep the drift. Controls: synthetic records (bearing <= 90 + distance; degrees, minutes, distance; month, day, year; bearing, distance, landmark, count), pure and with 30% of entries replaced by the cipher's own numbers. | 33 |
| H236 above-range numbers as printer's merges | Each of part 1's six above-range numbers (positions 3, 8, 33, 153, 170, 171) is read as two numbers run together (every split into two numbers 1-1312, no leading zero). Score: log-likelihood of the best split minus that of the number being a null, under B1 part 1's fitted alphabet-walk model (`beale/b1_fabrication_model.py`: next letter 0.15, same 0.12, B2 homophone 0.6). Statistic: the sum over the six. Nulls: (N1) the same positions holding random splittable values 1313-2999; (N2) six random in-range part-1 numbers split the same way. Control: six known adjacent pairs of part 1 run together. | 1 sum (6 numbers) |

## Controls

### Thresholds and power (alpha = 0.01)

| Row | Cipher | Null runs | Variants scored | T95 | T99 | Controls | Power at T99 (correct) | Power at T95 | Band |
|---|---|---|---|---|---|---|---|---|---|
| H232(a) relative addressing on the DoI | B1 (520) | 1000 | 24 | 3.085 | 3.969 | 96 | 1.00 (1.00); exact arithmetic 1.00 | 1.0 | closed |
| H232(a) relative addressing on the DoI | B1 part 1 = B1[:206] (206) | 1000 | 24 | 3.13 | 3.825 | 96 | 1.00 (1.00); exact arithmetic 1.00 | 1.0 | closed |
| H232(a) relative addressing on the DoI | B1 part 2 = B1[206:] (314) | 1000 | 24 | 3.103 | 4.163 | 96 | 1.00 (1.00); exact arithmetic 1.00 | 1.0 | closed |
| H232(a) relative addressing on the DoI | B3 (618) | 1000 | 24 | 3.201 | 4.002 | 96 | 1.00 (1.00); exact arithmetic 1.00 | 1.0 | closed |
| H233 running-key layer on the DoI decode | B1 (520) | 1000 | 96 | 3.786 | 4.434 | 96 | 1.00 (0.98) | 1.0 | closed |
| H233 running-key layer on the DoI decode | B1 part 1 = B1[:206] (206) | 1000 | 96 | 3.875 | 4.615 | 96 | 1.00 (0.97) | 1.0 | closed |
| H233 running-key layer on the DoI decode | B1 part 2 = B1[206:] (314) | 1000 | 96 | 3.82 | 4.581 | 96 | 1.00 (0.95) | 1.0 | closed |
| H233 running-key layer on the DoI decode | B3 (618) | 1000 | 96 | 3.797 | 4.535 | 96 | 1.00 (0.98) | 1.0 | closed |
| H234 the papers keying each other | B1 (520) | 2000 | 84 | 3.206 | 3.812 | 96 | 1.00 (1.00) | 1.0 | closed |
| H234 the papers keying each other | B1 part 1 = B1[:206] (206) | 2000 | 96 | 3.311 | 4.04 | 96 | 1.00 (1.00) | 1.0 | closed |
| H234 the papers keying each other | B1 part 2 = B1[206:] (314) | 2000 | 96 | 3.334 | 3.894 | 96 | 1.00 (1.00) | 1.0 | closed |
| H234 the papers keying each other | B3 (618) | 2000 | 84 | 3.148 | 3.736 | 96 | 1.00 (1.00) | 1.0 | closed |
| H237 periodicity (structured records) | B1 (520) | 2000 | 33 | 2.963 | 3.608 | 120 | 1.00 (1.00) | 1.0 | closed |
| H237 periodicity (structured records) | B1 part 1 = B1[:206] (206) | 2000 | 33 | 2.979 | 3.507 | 120 | 1.00 (1.00) | 1.0 | closed |
| H237 periodicity (structured records) | B1 part 2 = B1[206:] (314) | 2000 | 33 | 3.015 | 3.44 | 120 | 1.00 (1.00) | 1.0 | closed |
| H237 periodicity (structured records) | B3 (618) | 2000 | 33 | 2.965 | 3.526 | 120 | 1.00 (1.00) | 1.0 | closed |

H232's power is for an encoder who miscounts 1% of numbers (each miscount shifts every later position); 'exact arithmetic' is the same with no miscounts.

Power by control type:

- H232 B1 (520): beale err=0 1.00, beale err=0.01 1.00, letters err=0 1.00, letters err=0.01 1.00, plain err=0 1.00, plain err=0.01 1.00
- H232 B1 part 1 = B1[:206] (206): beale err=0 1.00, beale err=0.01 1.00, letters err=0 1.00, letters err=0.01 1.00, plain err=0 1.00, plain err=0.01 1.00
- H232 B1 part 2 = B1[206:] (314): beale err=0 1.00, beale err=0.01 1.00, letters err=0 1.00, letters err=0.01 1.00, plain err=0 1.00, plain err=0.01 1.00
- H232 B3 (618): beale err=0 1.00, beale err=0.01 1.00, letters err=0 1.00, letters err=0.01 1.00, plain err=0 1.00, plain err=0.01 1.00
- H233 B1 (520): initials 1.00, letters 1.00
- H233 B1 part 1 = B1[:206] (206): initials 1.00, letters 1.00
- H233 B1 part 2 = B1[206:] (314): initials 1.00, letters 1.00
- H233 B3 (618): initials 1.00, letters 1.00
- H234 B1 (520): additive 1.00, indirection 1.00
- H234 B1 part 1 = B1[:206] (206): additive 1.00, indirection 1.00
- H234 B1 part 2 = B1[206:] (314): additive 1.00, indirection 1.00
- H234 B3 (618): additive 1.00, indirection 1.00
- H237 B1 (520): bearing_distance noise=0 1.00, bearing_distance noise=0.3 1.00, bearing_distance_mark_count noise=0 1.00, bearing_distance_mark_count noise=0.3 1.00, date_mdy noise=0 1.00, date_mdy noise=0.3 1.00, deg_min_distance noise=0 1.00, deg_min_distance noise=0.3 1.00
- H237 B1 part 1 = B1[:206] (206): bearing_distance noise=0 1.00, bearing_distance noise=0.3 1.00, bearing_distance_mark_count noise=0 1.00, bearing_distance_mark_count noise=0.3 1.00, date_mdy noise=0 1.00, date_mdy noise=0.3 1.00, deg_min_distance noise=0 1.00, deg_min_distance noise=0.3 1.00
- H237 B1 part 2 = B1[206:] (314): bearing_distance noise=0 1.00, bearing_distance noise=0.3 1.00, bearing_distance_mark_count noise=0 1.00, bearing_distance_mark_count noise=0.3 1.00, date_mdy noise=0 1.00, date_mdy noise=0.3 1.00, deg_min_distance noise=0 1.00, deg_min_distance noise=0.3 1.00
- H237 B3 (618): bearing_distance noise=0 1.00, bearing_distance noise=0.3 1.00, bearing_distance_mark_count noise=0 1.00, bearing_distance_mark_count noise=0.3 1.00, date_mdy noise=0 1.00, date_mdy noise=0.3 1.00, deg_min_distance noise=0 1.00, deg_min_distance noise=0.3 1.00

### B2 re-encoded under each row (must be recovered)

| Row | Planted | Numbers | z of planted variant | Best variant | Letters recovered | Recovered |
|---|---|---|---|---|---|---|
| H232 | rel:beale:1:0:exact | 763 | 22.59 | rel:beale:1:0:slip | 0.995 | yes |
| H232 | rel:beale:-1:0:exact | 763 | 24.46 | rel:beale:-1:0:slip | 0.995 | yes |
| H233 | rk:narrator:letters:vig:beale | 763 | 74.17 | rk:pamphlet:letters:vig:beale | 0.950 | yes |
| H233 | rk:beale_jan4:initials:beau:beale | 763 | 53.76 | rk:pamphlet:initials:beau:beale | 0.963 | yes |
| H234 | add:B1:c-y:drop:beale | 763 | 24.96 | add:B1:c-y:wrap:beale | 0.995 | yes |
| H234 | ind:B1B3:drop:beale | 763 | 34.75 | ind:B1:wrap:beale | 0.959 | yes |

Standardized with B3's null; recovered = planted variant's z above B3's T99 and >= 90% of the plaintext read back.

### H236 (merged numbers): test, null and control

| Position | Number | Letters around | Best split | Its letters | Delta (log-lik.) | p (this number, N1) |
|---|---|---|---|---|---|---|
| 3 | 1701 | s ... e | [1, 701] | wf | -14.118 | 0.9401 |
| 8 | 1629 | a ... g | [16, 29] | tt | -10.477 | 0.1429 |
| 33 | 2018 | t ... w | [20, 18] | hb | -11.781 | 0.5768 |
| 153 | 1317 | t ... m | [13, 17] | pp | -12.386 | 0.668 |
| 170 | 2160 | t ... t | [21, 60] | ct | -10.826 | 0.2768 |
| 171 | 1780 | t ... t | [17, 80] | pt | -13.266 | 0.8411 |

- **Sum over the six:** -72.9. Null N1 (same positions, random splittable values 1313-2999): mean -70.6, 99th percentile -63.4, **p = 0.765**. Null N2 (random in-range numbers split the same way): mean -68.9, 99th percentile -63.1, p = 0.93.
- **Control:** six known adjacent pairs of part 1 run together (200 sets) are detected at alpha = 0.01 in 57% of sets against N1 (34% against N2); the true split is the best split for 73% of merged numbers. Power is in the 'evidence against' band for N1 (the walk model predicts letters only loosely).
- **Value range (no model):** all 11 above-range numbers lie in 1317-2906. Of B1's own adjacent in-range pairs whose digits run together into 1313-9999, only 29% land at or below 2999 (106 pairs), so 11 random merges would all do so with probability 1.3e-06. At most a few of the 11 can be merges; B2's rate (1 merge in 763) predicts about 0.7 in 520.
- **Part 2's five** (positions 390, 391, 442, 454, 495) cannot be scored with the walk model; their splits (Beale numbering) are listed in `results/doi_closure.json` (`ledger_rows.H236.part2_variant_readings`).
- **Order of work:** the null definitions and the control were fixed in code before the first run, but this test computes its real statistic in the same run as its nulls. One correction came after that run: random values with no valid split were excluded from N1, as the real numbers all have one. It moved p from 0.761 to 0.766 in the run of 2026-12-04; on the corrected numbering the same statistic gives 0.765.

## Results

| Row | Cipher | T real | T99 | Family-wise p | Over T99? | Best variant | Its decode (first 40) |
|---|---|---|---|---|---|---|---|
| H232(a) relative addressing on the DoI | B1 (520) | 1.64 | 3.969 | 0.6623 | no | rel:letters:-1:-1:slip | `fostpeestdeiannninferamstrsitigtadiglisi` |
| H232(a) relative addressing on the DoI | B1 part 1 = B1[:206] (206) | 2.176 | 3.825 | 0.3137 | no | rel:plain:-1:0:slip | `adatupatrmadfooapaftnaotstambttatshfdtoi` |
| H232(a) relative addressing on the DoI | B1 part 2 = B1[206:] (314) | 1.438 | 4.163 | 0.7463 | no | rel:letters:1:-1:slip | `pehahisinhonfdooyarinoilmeetespteanwstse` |
| H232(a) relative addressing on the DoI | B3 (618) | 1.927 | 4.002 | 0.4535 | no | rel:beale:1:0:exact | `ooaetotecopiamitirhiowaiiarthgpoecwtowwa` |
| H233 running-key layer on the DoI decode | B1 (520) | 2.662 | 4.434 | 0.3776 | no | rk:doi:initials:beau:plain | `kybzwxznsqmvpkeeaafadolechakqoztaswcoblt` |
| H233 running-key layer on the DoI decode | B1 part 1 = B1[:206] (206) | 1.553 | 4.615 | 0.979 | no | rk:b2pt:initials:beau:plain | `mnwrhemckiclobpwfhzhtoawmpahtpwxcprlvrli` |
| H233 running-key layer on the DoI decode | B1 part 2 = B1[206:] (314) | 2.048 | 4.581 | 0.8002 | no | rk:beale_may9:letters:vig:plain | `iwpmyxmxitozqskbccullsahmpazjoheambdajrq` |
| H233 running-key layer on the DoI decode | B3 (618) | 1.488 | 4.535 | 0.991 | no | rk:beale_jan5:letters:vig:plain | `phyeyjpqsszalfuamptputlqboopmummeaxsotci` |
| H234 the papers keying each other | B1 (520) | 1.637 | 3.812 | 0.8081 | no | add:B2:c+y:wrap:plain | `etrpeoatptptgofsttastatbniahwasfavdffpts` |
| H234 the papers keying each other | B1 part 1 = B1[:206] (206) | 2.914 | 4.04 | 0.1349 | no | ind:B1:drop:beale | `ogb?cmch?bemuuaaai?tandatmmc?atsh?al?i?a` |
| H234 the papers keying each other | B1 part 2 = B1[206:] (314) | 2.713 | 3.894 | 0.2134 | no | add:B2:y-c:wrap:plain | `htaiahostmadwfocrhathhspaeaianpulopiotoe` |
| H234 the papers keying each other | B3 (618) | 3.236 | 3.736 | 0.0375 | no | add:B2:y-c:drop:beale | `aatt??????do?c??s????as?w?rawf????t?nf?u` |
| H237 periodicity (structured records) | B1 (520) | 1.048 | 3.608 | 0.9605 | no | per:8:bands | - |
| H237 periodicity (structured records) | B1 part 1 = B1[:206] (206) | 2.181 | 3.507 | 0.3468 | no | per:8:bands | - |
| H237 periodicity (structured records) | B1 part 2 = B1[206:] (314) | 1.922 | 3.44 | 0.5092 | no | per:4:bands | - |
| H237 periodicity (structured records) | B3 (618) | 2.064 | 3.526 | 0.3923 | no | per:8:bands | - |
| H237 periodicity (structured records) | B2 (763; reference) | 2.035 | 3.57 | 0.4168 | no | per:4:kw | - |

## Coverage

- **Ciphers:** B1, B1[:206], B1[206:], B3; B1[207:] as a boundary check.
- **Key:** the Declaration as printed in the 1885 pamphlet, under Beale's printed numbering (N = 1312) and the plain running count (N = 1321). Other editions and other key texts are not covered here (M6 / M8.6 cover them).
- **Families and parameter ranges:** exactly the variants in the method table. F5 searches all N offsets per class for p <= 12 with wrap-around; F6 all a0 with d in +-1..+-10. F3 reads bits in cipher order, MSB first. F7 assigns a word to the printed line it starts on and counts letters of words in that line or page; hyphenated words broken across lines are not split.
- **Detection model:** a decode must be English-like over the whole target (mean quadgram). Mixtures (some numbers read one way, some another) beyond those listed are not covered. Controls assume B2-like accuracy (1% of numbers off by one); M6 covers noisier encoders.
- **Not repeated:** M5's 69 letter readings x 6 classical second layers.
- **Part 2 (H232-H237):** H232 on the DoI only (part (b), relative addressing in an unknown book, is not done here); H233 with the 16 local key streams listed; H234 with the three papers as printed (B2 emended); H236 on part 1 only (part 2's five splits listed as variant readings); H237 for k = 2-12 on values, quintile bands and digit counts.

## How to reproduce

```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure all         # nulls, controls, B2 self, thresholds (~1 h)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure score       # real ciphers (needs thresholds)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure hcal        # part 2: nulls, controls, B2 self (~2 h)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure hthresholds # part 2 thresholds + H236
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure hscore      # part 2 real ciphers
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure report      # rewrite this file from the JSON
```

Arrays: `data/derived/doi_closure/` (`null_*`, `ctrl_*`, `real_*`, `b2self_*`, and `hnull_*`, `hctrl_*`, `hreal_*`, `hb2self.json`, `h236.json` for part 2; each step skips saved work, so an interrupted run resumes). The thresholds as frozen before scoring: `data/derived/doi_closure/preregistered_thresholds.{md,json}` (part 1) and `preregistered_thresholds_part2.{md,json}` (part 2). Numbers: `results/doi_closure.json`. Code: `beale/doi_closure.py`.
