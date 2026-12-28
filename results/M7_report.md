# M7: Solving methods that need no key text

Status: **done** (2026-12-05). Every method, the miscount-tolerant refinement (§7) and the letter-count search (§14) included, has run, with no solution. These analyses ran alongside the full-Gutenberg key scan (M6). The overall verdict is in `results/final_verdict.md`.

## Summary

**No hidden structure was found that would let B3 or B1 be solved without a key:**
- no transposition (though that test has no power at this size);
- no homophone rotation;
- no repeated-word patterns, so no cribs;
- no coordinate numbering;
- no whole-word reading of the DoI;
- no shared-key English in B1 part 2 + B3 solved together.

**Several results bear directly on whether B3 is what the pamphlet says it is:**
1. **Too short:** the described contents (at least 30 names, their nearest relatives and residences) need about 1,230 letters with no connecting words. B3 holds at most 618. Even giving each relative only a first name, the list fits in 0 of 20,000 simulations. (§6)
2. **No repeated-word signature:** a list of names and residences repeats words, and encoding with homophone reuse leaves isomorphs. B3 shows weaker such evidence than 99.5–100% of simulated name lists of its size. (§3)
3. **Almost no repeated pairs:** B3 repeats only 2 consecutive number pairs; drift-matched nulls give about 6.5 and B2 has 47. (§1, a lead)
4. **Written in reading order:** its drift has no transposition period, and it avoids reusing recent numbers, as B2's encoder also did. (§1, §2)
5. **Same source as B1 part 2:** the two share more exact numbers than chance (z = +3.3), but solving them together finds no English under a shared key. (§8)

Points 1–3 count against B3 being an encoded list of names and residences. Point 5 ties B1 part 2 and B3 to one maker.

**The key-text route found no key either.**
- The full-Gutenberg scan covered Beale's hyphen convention (M6, `results/scan_triage.md`).
- The miscount-tolerant refinement (§7) examined every book's top 3 starts and flagged nothing (§7).
- The letter-count search covered 70,375 books (§14).
- What this does and does not cover is set out in `results/final_verdict.md` §6.

| # | Method | Code | Status |
|---|---|---|---|
| 1 | Hidden transposition (repeated pairs by period, as for the Zodiac 340 cipher) | `beale/transposition_test.py` | done (no power at this size) |
| 2–3 | Homophone cycles and isomorphs (repeated-word patterns) | `beale/cycles_isomorphs.py` | done |
| 4 | Numbers as coordinates | `beale/m7_quick.py coords` | done |
| 5 | Whole-word reading | `beale/m7_quick.py words` | done |
| 6 | Can B3 hold its claimed contents? | `beale/m7_quick.py length` | done |
| 7 | Miscount-tolerant key refinement | `beale/drift_refine.py` | done: nothing flagged on the scan's candidates |
| 8 | Do B1 part 2 and B3 share a key? | `beale/m7_quick.py shared`, `joint` | done |

Numbers are in `results/M7_quick.json`. "B1 part 2" means `B1[206:]`, as in M5 and M6.

## 1. Hidden transposition: nothing detectable, but the test has no power at this size

Code: `beale/transposition_test.py`; details in `results/transposition_test.md` and `.json`. Built by a subagent; the pair counts below were re-checked independently. The figures taken from that file were regenerated on 2026-12-09 with the complete M3 tables and the corrected numbering; the null-based figures moved within simulation noise and no conclusion changed.

**What was searched.** Repeated number pairs at every period p = 2…n/2, and along grid routes of width 2–40 read both ways (columns, snake, diagonals): about 615 orders for B3. Also equal numbers at each lag, and rank autocorrelation by lag.

**Correction for many tries.** The observed best is compared with the best over the same orders under five nulls:
- plain shuffle and block shuffle;
- IAAFT (same numbers, same autocorrelation);
- a step-matched drift walk, which reproduces B3's lag-1 to lag-3 autocorrelation 0.62 / 0.42 / 0.29;
- M3 model simulations.

**Controls.**
- B2 as written peaks at lag 1: 47 repeated pairs against 18.75 for shuffles, z = 6.9.
- B2 transposed with known periods (19, 101) or grids (7, 23 columns) is recovered every time (z 5.1–7.3), and random transpositions of B2 are recovered 20/20.
- Untransposed B2 also gives a nominal hit at period 260 (corrected p ≈ 0.02–0.06): scattered pairs of favorite numbers. A corrected p of about 0.02–0.05 is therefore not evidence by itself.

**Power on synthetic English book ciphers.**

| Reuse level | Period found | Columnar found | False positives |
|---|---|---|---|
| B3 (uniform / rank-weighted homophones) | 2.5% / 7.5% | 5% / 0% | 10% |
| B1 part 2 | 0% | 0% | 3% |
| B2 (reference) | 42.5% | 55% | 10% |

**Results.** No period or route beats the corrected structure-preserving nulls:

| Cipher | Best z | Corrected p |
|---|---|---|
| B3 | 2.8–3.0 | 0.94–0.97 |
| B1 part 2 | 3.7–4.4 | 0.62–0.81 |
| Whole B1 | 3.7–4.1 | 0.52–0.74 |

**Verdict.** Nothing is detectable, but B3 and B1 repeat numbers too rarely for this method to work (power equals the false-positive rate), so this does not rule out a transposition.

One sub-case is constrained: had B3's numbers been transposed after encoding, its autocorrelation would spike at the period (64–92% power). It doesn't; it decays smoothly from lag 1. So **B3's drift was written in the order we read it.** A transposition of the letters before encoding remains untestable.

**Lead.** B3 repeats only **two** consecutive number pairs, (181, 203) and (89, 96), against 4.12 for plain shuffles, 6.5 for the drift walk (p = 0.036), 6.25 for IAAFT (p = 0.041) and 21.0 for the M3 models (p = 0.001). For comparison, B2, a genuine message with repeated words, has 47.

A list of names and residences would repeat words ("county", "Virginia"), and an encoder working from a homophone table, as Beale did for B2, would repeat pairs. Whatever produced B3 seems to have avoided that. This was noticed after the fact, so it is a lead, not a result.

## 2. Homophone cycles: no rotation in B3 (strict rotation excluded)

Code: `beale/cycles_isomorphs.py`; details in `results/cycles_isomorphs.md` and `.json`. Built by a subagent; the recency counts were re-checked independently. The figures taken from that file in §2 and §3 were regenerated on 2026-12-10 with the complete M3 tables and the corrected numbering. The earlier values were z 2.2–3.2 (B3 against M3's models), power 0.75–0.93 (scanning encoder), family-wise p 0.81–0.93 (B3) and 0.66–0.85 (B1 part 2), and 92.5–97% for prose; every other figure is unchanged, and no conclusion changes.

- **The standard test is fooled.** Against plain shuffles, both B2 and B3 seem to "cycle" through homophones (B2 z = 3.5, B3 z = 1.5). In B2, where the letters are known, pairs of numbers for *different* letters alternate almost as much as same-letter pairs.
- **The cause is recency avoidance.** Encoders avoid reusing a number they have just used:
  - B2 reuses a number within 20 positions 88 times, against 111 ± 8 for shuffles;
  - B3 does so 35 times, against 53 ± 6.
  - Re-encoding B2's plaintext with "don't reuse a number from the last ~10 positions" reproduces the apparent cycling. **Beale did not rotate homophones.**
- **Calibrated test:** a null that keeps each cipher's short-gap reuse counts (MCMC, global and drift-preserving versions). It has 0–3% false positives. Power at B3's size is 1.0 for strict rotation, 0.95–0.98 at 80% rotation and 0.15–0.23 at 50%.
- **B3:** z = −0.4 (p ≈ 0.65). Rotation in 80% or more of choices is excluded; partial rotation is not.
- **B1 part 2:** z = −0.9 (p ≈ 0.82), but it has power only against strict rotation.
- **Side result:** B3 alternates more than M3's hoax and scan models predict (z 2.4–3.3), because those models lack recency avoidance. That is a gap in M3, not evidence of rotation.

## 3. Isomorphs: B3 does not behave like a list that repeats words

A repeated plaintext word, encoded with some reused numbers, leaves matching number patterns at the same spacing. The score is a likelihood-ratio alignment along each lag, over segments of 25 letters or fewer, corrected for every window pair examined.
- **B2 control:** the top hits are real repeats ("pounds of silver/gold", "hundred", "and"), though only borderline significant (family-wise p = 0.04–0.09). Only 14% of aligned letters in B2's real repeats share a number, so isomorphs are faint even in a genuine cipher.
- **Power at B3's size** for a list of names and counties: 0.48–0.65 with a table encoder like B2's, 0.78–0.85 with a scanning encoder fitted to B3.
- **B3:** family-wise p = 0.81–0.92 under every null. No two windows share even 3 numbers at the same offsets. **B3 shows weaker repeated-word evidence than 99.5–100% of simulated B3-sized encodings of a repetitive name list**, across every encoder modeled (table, scanning, recency-avoiding, partly rotating). For English prose the figure is 92.5–98.5%.
- **B1 part 2:** family-wise p = 0.73–0.85, with power of only 0.10–0.23.
- **No cribs.** The best-scoring segment pairs are at chance level, so the crib-seeded solve was not run.

**Caveat.** These name lists are templated simulations, and a drifting encoder that also rotates homophones was not modeled. The 25-letter cap was chosen after a first look at B3, so the uncapped score is reported as secondary; it is also not significant once all lags are accounted for.

## 4. Numbers as coordinates: no

If the numbers were page·100 + word or line·100 + word, the last two digits would be capped by the words on a line or page, leaving an empty band of residues mod 100.
- **No cipher has one.** The largest empty arc of residues mod 100 is 3–5, as uniform residues give (p = 0.05–0.74).
- B1 part 2 and B3 do have uneven tens digits within each hundred: χ² = 44 against a smooth-shape null mean of 9.5, p < 0.0002.
  - **For B3 this comes from clumping, not from the hundreds.** Shifting the whole number set by 1–99 keeps its clumps, and the real alignment is unremarkable among the shifts (p = 0.39).
  - **B1 part 2** puts 50% of its residues in 0–29, against 30% for shifted sets (p < 0.01). That band was chosen after looking at the data, and genuine B2 leans the same way (42%, p = 0.14), so this is suggestive at most.

## 5. Whole-word reading: no

Here number *n* stands for the whole DoI word *n*, not its first letter. The test is the mean word-bigram log-probability, using a model from 12 Gutenberg books, in cipher order against 300 shuffles of the same words.

| Sequence | Words | z against shuffled |
|---|---|---|
| Control: DoI words in their own order, 314 / 618 words | 314 / 618 | **+27.7 / +39.2** |
| B1 part 2 | 309 | +0.06 |
| B3 | 618 | −1.50 |
| Whole B1 | 509 | −0.67 |
| B2 (a letter cipher; for comparison) | 763 | +3.5 |

B1 and B3 read word for word from the DoI are word salad ("all it creator hold rights endowed impel having among rights…").

*Regenerated 2026-12-09* with the corrected DoI numbering (`data/derived/doi_beale.json` of 2026-12-05: word 640 is "He", not "legislature"; word 680 is "of", not "acts"). B1 uses 680 once, at position 208, and both control passages contain both words. The earlier values were +27.4 / +38.8 (control), −0.04 (B1 part 2) and −0.73 (whole B1); B3 and B2 are unchanged. No conclusion changes.

## 6. B3 cannot hold what the pamphlet says it holds

What the pamphlet says (introduction to cipher 3): it "contains the names of Beale's associates…, together with the names of the nearest relatives of each party, with their several places of residence". The party numbered "not less than thirty". B3 has 618 numbers, so at most 618 letters.

Simulated lists of 30 people used 19th-century American given names and surnames, Virginia counties and states. No connecting words were allowed; this is the most favorable case.

| Format | Letters per person | Letters for 30 | P(fits in 618) |
|---|---|---|---|
| Name, relative's full name + relation, residence (**what the pamphlet describes**) | 41 | 1,231 | **0.000** |
| Name, relative's first name only (same surname), residence | 27.5 | 825 | **0.000** |
| Surname only, relative's first name, residence | 21.1 | 633 | 0.16 |
| Name and residence, no relatives | 21.1 | 634 | 0.15 |
| Telegraphic: surname and residence only | 14.7 | 442 | 1.00 |

The described contents need about twice B3's length. B3 fits only if the list drops the relatives' names or becomes a bare list of surnames and places. That would be a sharp change from B2's wordy prose ("I have deposited in the county of Bedford, about four miles from Buford's…"). **On its own claimed contents, B3 is too short to be what the pamphlet says it is.** (Update 2026-12-05, M8.30, `results/capacity_abbrev.md`: this holds for the full description and for lists of 40 or more. A 30-party list with county headings and conventional abbreviations, relatives by first name only and no relation word, fits at P = 0.98; it needs about a 50% saving.) This is not proof of a hoax: B3 could, for example, be only part of a list. But it is a hard numerical point against taking the pamphlet's description at face value.

## 7. Miscount-tolerant key refinement: works; nothing flagged on the scan's candidates

`beale/drift_refine.py`; full write-up in `results/drift_refine.md`; calibration in `results/drift_refine_calibration.json`. Built by a subagent; the B2 recovery below was reproduced independently.

**Model.** The word index for number *n* is *n* + D(decade). The drift D changes only at decade marks, where Beale wrote his numbers:
- by ±1 or ±10 at cost 1;
- by ±2, ±9 or ±11 at cost 2.

The score is the quadgram total minus 30 per unit of slip, with the start free within ±12. It is found by local search with exact incremental rescoring.

The test statistic is the **gain**: refined z minus the best constant-offset z in the same window. This avoids the failure of the earlier free-drift DP, which gained as much on noise as on true keys.

**B2 against the plain-count Declaration:**
- Letters right go from **448/763 to 719** at the detection penalty, and to 737 at a lighter penalty. The ceiling with word initials is 746, because 13 letters use Beale's 811 = "y" and 1005 = "x".
- The decode reads "ihavedepositedinthtcounttofbedfordaboutfoirmilesfrombufords…".
- The slips it finds are Beale's actual ones: "self-evident" counted as two words, plus the irregular intervals at 240–250, 480, 500–510 and 630–640.
- Buried at word 50,001 of the Federalist, refinement lifts z from 4.68 to 11.98, a gain of 7.31. The best of 299 other refined starts reaches 2.59.

**False-positive thresholds for the gain** (null: real B3 and B1 part 2 at the top 20 starts of 226 non-key texts, about 4,000 candidates each; null maximum 1.87 for B3 and 1.91 for B1 part 2):

| | B3 | B1 part 2 |
|---|---|---|
| Shortlist of 300 per target, α = 0.01 | 2.50 | 2.22 |
| Every book's top 3 starts (about 180k candidates) | 3.59 | 3.46 |

**Power**, from synthetic keys with Beale-like slips at the Declaration's own rate (5 slips in 81 intervals):

| | Letters right before → after refining | Found end-to-end, 300-candidate shortlist | Found end-to-end, every book's top 3 |
|---|---|---|---|
| B3-length key | 53% → 92% | 0.52 | 0.70 |
| B1 part 2-length key | 48% → 77% | 0.22 | 0.37 |

With refinement alone, 93% of B3-length keys and 82% of B1 part 2-length keys are detected. The limit is getting a slipped key onto the shortlist in the first place.

**Runs on the full scan** (`results/scan_triage.md` §3):
- **The 300-per-target shortlist**, English and other-Latin lists: 0 flagged.
  - B3's best gain is 1.95 (other-Latin list; 1.51 on the English list), against 2.50.
  - B1 part 2's best gain is 1.28 (other-Latin; 0.77 English), against 2.22.
- **Every book's top 3 starts:**
  - B3: 348,383 candidates, threshold 3.71, 0 flagged (best gain 3.54, decode not English).
  - B1 part 2: 340,819 candidates, threshold 3.59. Its 5 flags are degenerate: books of exactly 2,906 words with 1–9 starts, rejected under A4.
- **Band:** evidence against for B3 (power 0.70), too weak to decide for B1 part 2 (power 0.37).

For B2's own style, much of Beale's miscounting was the hyphen convention, which the v3 scan already covers: B2 against the plain DoI with hyphenated words split scores z = 9.4.

## 8. Do B1 part 2 and B3 share a key? Stage 1: they share numbers

Overlap of distinct numbers, against the same numbers shifted by ±1…20. The shifts keep each cipher's distribution and break exact identity. Only numbers 30–1000 are used, to avoid the edge effect near 1.

| Pair | Shared | Shift null | z |
|---|---|---|---|
| **B1 part 2 ~ B3** | 104 | 86.4 ± 5.3 | **+3.3** |
| B1 part 1 ~ B3 | 77 | 67.2 ± 3.8 | +2.6 |
| B2 ~ B1 part 2 | 68 | 57.4 ± 4.5 | +2.4 |
| B2 ~ B3 | 90 | 83.5 ± 6.0 | +1.1 |
| Control: B2 ~ B1 part 1 (built from the same worksheet) | 65 | 45.8 ± 4.3 | +4.4 |

- **Spike or hump?** By shift, B1 part 2 ~ B3 shares 104 at shift 0, 91.5 at shifts of ±1–3 and 85.5 at shifts of 4 or more. That is a spike of about 13 exact numbers on top of a broad regional similarity (both visit the same neighborhoods). The same-worksheet control has a cleaner spike: 65 against 50 and 45.
- **Rejected nulls:** shifts by multiples of 10 or 100, and random ±3 jitter, both inflate z for every pair, including B2 ~ B3 (z = 3.6 and 6.5). This is caused by the steep density gradient at low numbers.
- **Update 2026-12-05 (M8.28, `results/homophone_overlap.md`):** on identical splits the excess is borderline. z +3.34 is just over the frozen threshold 3.23 (power 0.68 at 13 shared numbers), and a letter-preserving null gives p = 0.02–0.09. holarchic's Jaccard z −0.4 has power 0.00–0.02 for shared numbers, so neither conclusion is established.
- **Update 2026-12-06 (M8.46, `results/shared_pool_null.md`):** against nulls of independent encoders the z +3.34 clears neither. Two fabricators: threshold 3.49, p = 0.0036. Two genuine table encoders on the Declaration: p = 0.97, because encoders on one key overlap more than the shift null assumes. The tests see 13 planted shared numbers 61% and 21% of the time. The excess is not evidence of a common maker, and the pair's independence is not shown either.
- **Reading:** B1 part 2 and B3 have a common origin to a moderate degree, either the same key and homophone table or the same maker's favorite numbers. Stage 2 below tests the shared-key version directly.

### Stage 2: key-free solve of B1 part 2 + B3 as one cipher

Run: `.venv/bin/python -m beale.m7_quick joint`; the log is `results/M7_joint.log`.
- Combined, the pair has 932 numbers and 353 symbols, 2.6 uses per symbol: between B3 alone (2.3) and B2 (4.2).
- Solver and calibration are M4's, at the combined size: key length tuned so k matches (484 words); 8 genuine simulations sharing one key; order-shuffled controls.

| | Letters recovered | Score above own shuffles |
|---|---|---|
| Genuine shared-key pairs, simulated (8) | 0.20 (0.13–0.36) | 0.065 ± 0.048 (individual: 0.047, 0.079, 0.006, 0.113, 0.153, 0.038, 0.005, 0.079) |
| **Real B1 part 2 + B3** | — | **0.008** (z = +1.1 against 8 shuffles) |

The real pair shows less language than 6 of the 8 simulated genuine pairs, and its best decode is gibberish ("bythelordmeothouancelydifeethecousesparatising…"). That is modest evidence, roughly 3–7 : 1 depending on how the tails are modeled, against "B1 part 2 and B3 are English under a shared key".

As in M4, a list of names and places carries less redundancy than prose, so the true power is lower than the simulations show, and the evidence is weaker than that ratio. Combined with stage 1, **the shared numbers fit a common maker with favorite numbers at least as well as a shared genuine key.**

---

# M7b: second round (2026-12-04)

| # | Method | Code | Status |
|---|---|---|---|
| 9 | B3 and B1 part 2 against the DoI with Beale-style slips | `beale/m7_doi_slips.py` → `results/M7_doi_slips.json` | done |
| 10 | Copying test: are shared numbers in the same order? | `beale/m7_copying.py` → `results/M7_copying.json` | done |
| 11 | Fabrication model for B3 vs the best genuine encoders | `beale/b3_fabrication_model.py` | done |
| 12 | Gap decoding of a forward-scanning encoder | `beale/gap_decode.py` | done |
| 13 | Stylometry: Beale's letters vs the pamphlet's narrator | `beale/stylometry.py` | done |
| 14 | Letter-count key search (number *n* = *n*-th letter of the key) | `beale/letter_scan.py` | done: no key in 70,375 books |
| 15 | Slip-tolerant refinement of the scan's best candidates (§7) | `beale/drift_refine.py candidates` | done: 0 flagged |

## 9. The DoI with slips: nothing for B3 or B1 part 2

M5 tested the DoI only with Beale's printed numbering, plus constant offsets. A separately hand-numbered copy would slip in different places. Here each cipher was refined (§7) at every start in three DoI numberings (Beale's printed one, plain count, and plain count with hyphenated words split), with the DoI buried at word 50,001 of the Federalist so that z has a proper scale. The threshold is the gain at α = 0.01, using the §7 null tail with K = all starts × 3 numberings.

| Cipher | Numbering | Best gain (threshold) | Best refined z, any start |
|---|---|---|---|
| **B2 (control)** | printed / plain / plain, hyphens split | 2.70 / **7.31** / **3.10** (2.80) | **14.06 / 11.98 / 12.49** |
| B3 | printed / plain / plain, hyphens split | 2.70 / 2.04 / 2.23 (2.81) | 4.59 / 4.03 / 4.51 |
| B1 part 2 (numbers ≤ 1312) | printed / plain / plain, hyphens split | 1.43 / 1.64 / 0.87 (2.19) | 3.47 / 3.36 / 3.51 |

The control works: B2 is flagged against the plain numberings, and reaches z = 14 under the printed one, where no slips are needed. **No hand-numbered DoI, slipped or not, decodes B3 or B1 part 2.** Their best z of 3.4–4.6 is noise.

## 10. Copying test: a common pool of numbers, no copied sequences

Do the numbers B1 part 2 and B3 share also appear in the same order, as they would if one were copied from the other or both from one list? Each statistic is tested against the shift null of §8.

| Pair | Best local alignment (Smith–Waterman) | Same-order pairs within 3 positions, values 30–1000 | Reversed |
|---|---|---|---|
| Control: a cipher copying 40% of B3 in order | **102 vs 5.4 ± 0.8 (z +116)** | — (all values: 163 vs 11 ± 4, z +42) | — |
| B1 part 2 ~ B3 | 6 vs 6.2 ± 0.7 (z −0.3) | 19 vs 10.1 ± 3.4 (z +2.6) | 11 |
| B2 ~ B3 | 6 vs 6.5 ± 0.9 | 32 vs 27.8 ± 7.8 (z +0.5) | 40 |
| B2 ~ B1 part 2 | 6 vs 6.0 ± 0.3 | 13 vs 7.8 ± 3.0 (z +1.7) | 11 |

- No run was copied: the best alignment between B1 part 2 and B3 is a single pair, as chance gives.
- The shared pairs are scattered: rank correlation of their positions = 0.01; 25 of the 38 involve numbers under 100.
- The modest excess of nearby same-order pairs (z +2.6, once small numbers are excluded) is about what the extra shared numbers of §8 imply.

**Reading:** B1 part 2 and B3 draw on a common pool of favorite numbers, but neither was transcribed from the other. (Counting all values, the excess looked larger, z +4.0; that is the low-number edge effect seen in §8.)

## 14. Letter-count key search: no key in 70,375 books

Code: `beale/letter_scan.py`; details in `results/letter_scan.md` and `results/letter_scan_calibration.json`. Built by a subagent; calibration reproduced independently.

**The variant.** Number *n* is the *n*-th letter of the key, counting a–z only. B3's largest number, 975, would then point inside roughly the first 200 words of the key. The search is the same sliding quadgram search as the word scan, run on each book's letter stream (after tokenizer v3's markup cleaning and accent folding).

**Calibration:**
- **Hidden letter-count keys** (60 per cipher) are found at the exact starting letter every time:
  - B3: median z 15.9 (14.3–17.4);
  - B1 part 2: median z 13.8 (12.6–14.9);
  - independent check: z = 20.5 at letter 300,001 of *Pride and Prejudice*, where the real B3 gives z = 5.2.
- **Noise** over 382 books, extrapolated to the full run (about 2.2 × 10¹⁰ starts per cipher, 4.5 × the word scan): expected maximum about 6.2–6.4 for B3 and 6.3–6.6 for B1 part 2. Hits are z ≥ 7, with the word scan's artifact tags.
- **Miscount tolerance:** near-certain detection with ≥ 80% of letters right. With 1 slip in the span: 82% (B3) / 85% (B1 part 2). With 5–8 slips: 40% / 47%. A dropped or added letter is a slip, so edition differences matter more here than in the word count; the sedthh copy will rarely keep a key letter-exact.

**Result** (`results/letter_scan.md`): no letter-count key for B3 or B1 part 2.
- The run covered 70,375 books from the three local copies, about 2.2 × 10¹⁰ start letters per target.
- It gave 2 hits, both tagged artifacts: a Chinese text with an HTML header, and a table of page numbers.
- Complete copies of the mirror-only and sedthh-only books were letter-scanned in M8.17, also with no key (`results/corpus_passes2.md`).
- **Band:** closed for keys with at most one slip in the span. Keys with 5–8 slips are too weak to decide.
- The alphabet-walk pass on the letter stream (`--alpha`) was not run at full scale (ledger H083).

## 13. Stylometry: the "Beale" letters were written, or thoroughly rewritten, by the pamphlet's narrator

Code: `beale/stylometry.py`; details in `results/stylometry.md` and `.json`. Built by a subagent; the segmentation and the direction of the result were checked independently.

**Text.** The Wikisource transcription of the 1885 pamphlet (revision 11286472) with the 12 corrections against the printed pages of 2026-12-05 (`results/viemeister_photo_check.md`), saved in `data/sources/beale_papers_text.json`, split into:

| Segment | Words |
|---|---|
| Narrator | 3,968 |
| Morriss's statement | 860 |
| Beale's letter of 4 January 1822 | 2,145 |
| Beale's letter of 5 January 1822 | 97 |
| Beale's letter of 9 May 1822 | 459 |
| **All three letters** | **2,701** |

The Declaration, the cipher numbers and the B2 plaintext are excluded.

**Controls:**
- 54 American authors, 92 works, 9.1 M words, from the local Gutenberg copies: about 20 Virginians and other Southerners, Poe, letter collections and Santa Fe/plains narratives;
- 5 "framed-letter" editions, where an editor's narrative surrounds someone else's letters (Lee, Jefferson/Randolph, Lawrence, Mitchell, Twain/Paine). These are the stand-in for a genuine Beale whose letters the narrator copied.

**Results** (100 most frequent function words, personal pronouns excluded by design because they differ between letters and narrative):
- **Cosine Delta**, letters to narrator: 0.55 (Burrows' Delta 0.74). The narrator is the nearest of 53 candidates in 97% of 100 draws. The nearest real authors (Lincoln, Jefferson, J. B. Jones) are at 0.78; a typical author is at 1.01.
- **General Impostors:** 0.84 ± 0.03 on function words; 1.00 on masked character 4-grams. Dropping Morriss's quoted biography from the narrator gives 0.87.
- **Independent check** (different function-word list, pronouns included; 32 different control books, mostly novels): the narrator ranks 1st of 33, at 0.87 against 1.02 for the next nearest.

**Calibration at exactly these lengths** (how often a score this high, General Impostors ≥ 0.84, occurs):

| Comparison | Rate |
|---|---|
| Same author, two passages from one work | 25% |
| Same author, different works | 4% |
| Different authors | **1 of 900** |
| Framed-letter editions | **2 of 500** (1 each from the two editions whose split was imperfect) |

> **Superseded in part, 2026-12-28.** The verdict that the narrator wrote or rewrote the letters no longer rests on this test. On 51 books with known writers it could not tell invented letters from genuine ones printed by an editor (AUC 0.60), so the likelihood ratios of about 62 and 11 are withdrawn and the claim is rated weak. See `reviews/2026-12-style/result.md`.

Likelihood ratio for "same writer" over "framed letters": about 62 (at least 20) with same-book passages as the reference, about 11 (at least 3.5) with different works as the reference.

*Regenerated 2026-12-10* on the pamphlet text corrected against the printed pages (12 fixes of 2026-12-05, `results/viemeister_photo_check.md`). On the uncorrected Wikisource text the values were: 3,960 / 2,146 / 2,702 words (narrator, 4 January, all letters); General Impostors 0.85, and 0.88 without the biography; 24% of same-work pairs; 0 of 900 different-author pairs; 6 of 500 framed-letter trials, 5 of them from one edition; likelihood ratios of about 20 and about 3; 20% of draws with pronouns included. The calibration passages are redrawn when the text lengths change, so the small counts moved much more than the Beale score did: read the framed-letter ratio as at least 20, not as 62. The independent check above was made on the uncorrected text and was not rerun. No conclusion changes.

**Reading.** A score this high almost never occurs between different authors, and rarely even when one person's letters sit inside another's narrative. **The letters attributed to Beale were very probably written, or thoroughly rewritten, by the pamphlet's author.** That supports what Nickell (1982) argued with simpler methods.

**Caveats:**
- **Too short to rule out:** at these lengths the test misses most same-author pairs, so it can confirm but not exclude.
- **Pronouns:** with personal pronouns included, the narrator ranks first in only 18% of draws in the subagent's pool. Pronouns were excluded before seeing any result, but this is the weakest point.
- **Same compositor:** punctuation and spelling come from one 1885 printing.
- **Wrote vs rewrote:** stylometry cannot tell these apart.
- **Pool:** no texts by Ward or other named suspects.
- **Anachronisms:** "stampede" first appears locally in Gregg (1844), but only 5 local texts predate 1823, so this stays unverified.
- **Ciphers:** this bears on who wrote the story, not directly on whether B1 and B3 carry messages.

## 11. B3 fits a fabrication model; every genuine encoder fails its reuse checks

Code: `beale/b3_fabrication_model.py`; details in `results/B3_fabrication_model.md` and `.json`; simulation cache (1.8 GB) in `data/derived/b3_fabrication/`. Built by a subagent; the two key statistics were checked independently.

**Models:**
- **Fabrication (F):** "eye drifting down a numbered page", with 13 parameters. Starts again at the top or anywhere, moves back sometimes, keeps a minimum step, avoids round and recently used numbers, sometimes reuses a nearby earlier number, and changes habit once.
- **Genuine, four variants:** a forward-scanning encoder and a B2-style table encoder (with a "take the next homophone" habit), each encoding English prose and a generated names-and-residences list, over real key texts. The scanners get every one of F's habits and priors, so the genuine side has its best chance.

**Design:**
- Pre-registered in the code before any simulation: 10 statistics used for fitting, 23 held out.
- Fitting: rejection ABC, then importance-sampling ABC.

**Bayes factor on the fitted statistics: inconclusive.**
- F against the genuine family: 0.89 (0.75–1.01); 0.26–2.0 across tolerances.
- Against the best genuine model: 0.42.
- Calibration shows these statistics barely separate the hypotheses: data simulated from F gives a factor below 1 in 64% of runs.

**Held-out checks: decisive within these models.** F passes 22 of 23; the only failure is the tens-digit pattern, which every model fails. Every genuine model fails 5–7, all to do with how numbers are reused:

| Held-out statistic | B3 | Fabrication | Genuine models |
|---|---|---|---|
| Repeated consecutive number pairs | **2** | ≈ 7 (p = 0.15) | 30–38; **0 of 20,000 simulations ≤ 2** |
| Share of the numbers 1–99 used | **93%** | fits | 69–79% (p ≤ 0.003) |
| Share taken by the 10 most used numbers | — | fits | p 0.006–0.033 |
| Median gap between reuses of a number | — | fits | p 0.004–0.016 |

For comparison, B2 (genuine, 763 numbers) has 47 repeated pairs and uses 80% of 1–99. From the repeated-pairs statistic alone, the predictive factor for fabrication is **at least 500** within these models.

Post-hoc rescues of the genuine side both fail:
- an encoder that avoids numbers it has already used still predicts 27–36 repeated pairs;
- letters scrambled before encoding still predict 16–18.

**The "no forward step of 3 or less" fact** is weak evidence alone. Any model with a minimum-step habit reproduces it 6–10% of the time; without that habit, genuine scanning manages 0.2–0.5%.

**Unexplained by any model:** distinct numbers of 100 and up crowd into x10–x19 of each hundred. B1 part 2 shows it too, and B2 more weakly; it is not counted for either side.

**B1 part 2:** the same kind of fabricator, with much longer steps (≈ 150 against 27), fits about as well (factor 2–3). But every model fails three held-out checks there, so this is consistency, not evidence.

**Caveats:**
- The repeated-pairs statistic was first noticed after looking at B3 (§1). Coverage, top-10 share and reuse gap point the same way, but more weakly and they are correlated.
- "Genuine" covers only the book-cipher encoders modeled here. Two further schemes were tested in M8:
  - **A deliberate pair-avoiding encoder is not excluded.** It matches B3's 2 repeated pairs, but misses its coverage of 1–99 in three of four variants (p < 0.001 to 0.008; the fourth 0.058) (`results/closures_m816.md`, H064).
  - **Nomenclators and syllabaries are closed for B3** on its reuse and drift statistics (`results/closure_extra.md`).
- The factor of 500 is within-model, not calibrated odds.

---

# M7c: third round (2026-12-04)

| # | Method | Code | Status |
|---|---|---|---|
| 16 | Keys inside the story (pamphlet, narrator, Morriss, each letter, B2 plaintext) × 6 reading rules | `beale/m7_internal_keys.py` | done |
| 17 | Simple number-to-letter rules (mod m, digits, grid coordinates, digit stream) | `beale/number_maps.py` | done |
| 18 | Whole-word codebook frequency test | `beale/m7_codebook.py` | done |
| 19 | Robustness to the three disputed readings | `beale/m7_variants.py` | done |
| 20 | The printed DoI page as the number source (layout, x10–x19 crowding) | `beale/page_layout.py` | done |
| 21 | Systematic, calibrated anachronism dating of the letters (Google Books Ngram) | `beale/anachronism.py` | done |
| 22 | Non-English plaintext (Spanish, French, German, Latin, Italian, Dutch) | `beale/other_languages.py` | done |

## 16. Keys inside the story: none

Candidate key texts that whoever made B1 and B3 certainly had at hand:
- the whole pamphlet prose (9,096 words, a hyphenated word counted as two);
- the narrator (3,968);
- Morriss's statement (860);
- Beale's letters of 4 January (2,145) and 9 May (459), and all three letters together (2,701);
- B2's plaintext, with letter rules only.

Six reading rules: word initial (hyphenated as one word, or as two), word initials counted backwards, letter count, last letter, and second letter.

Each key stream is buried at word 50,001 of a host stream built by the same rule from the Federalist, so z has a stable scale. The statistic is the maximum z over starts whose whole span lies inside the buried text. Cipher numbers beyond a short text's length are dropped; a test runs only when at least 200 numbers remain.

| | Result |
|---|---|
| **Control:** B2 against the DoI, same pipeline | **z = 14.06 at the exact start** |
| 115 text × rule × cipher tests (B3, B1 part 2, whole B1) | best z = 4.27: pamphlet, second letter, B1, over 6,183 starts. None ≥ 6. |
| Slip-tolerant follow-up (top 20 starts of each word-initial test) | best gain 1.94, against a threshold of 2.65 at α = 0.01. Nothing flagged. |

None of the story's own texts is the key, under any of these rules, with or without Beale-style slips.

*Regenerated 2026-12-09* with the pamphlet text corrected against the printed pages (12 fixes of 2026-12-05, `results/viemeister_photo_check.md`) and the corrected DoI numbering. The earlier values were 3,960 / 2,146 / 2,702 words (narrator, 4 January, all letters) and best z = 4.32 over 6,176 starts. The pamphlet's word count is now the key length the test used (the earlier 9,102 counted every run of letters; by this rule the uncorrected text had 9,089). z moved in 60 of the 115 tests, by at most 0.65. The control (14.06), the best slip gain (1.94) and its threshold (2.65) are the same to two decimals; none of the 115 reaches 6 and no slip row is flagged. No conclusion changes.

## 18. Whole-word codebook: ruled out

If each number stood for a whole word, through a codebook or a whole-word book cipher with an unknown key, the numbers' frequency profile would mirror the plaintext's word frequencies. B3 was compared with word samples of its length (400 per model), encoded with k codes per word chosen at random.

| B3 observed | Distinct ratio 0.426 | Top-10 share 0.142 | Singleton share 0.471 | Repeated pairs 2 |
|---|---|---|---|---|
| English prose, k = 1 | 0.475 (p 0.33) | 0.294 (**p < 0.003**) | 0.712 (p 0.02) | 65.9 (**p < 0.003**) |
| English prose, k = 3 | 0.632 (p 0.03) | 0.168 (p 0.56) | 0.778 (**p < 0.003**) | 12.4 (p 0.09) |
| English prose, k = 8 | 0.761 (**p < 0.003**) | 0.098 (p 0.09) | 0.832 (**p < 0.003**) | 2.1 (p 0.90) |
| Name list, k = 3 | 0.358 (**p < 0.003**) | 0.373 (**p < 0.003**) | 0.469 (p 0.92) | 114 (**p < 0.003**) |
| Name list, k = 5 | 0.452 (p 0.02) | 0.290 (**p < 0.003**) | 0.614 (**p < 0.003**) | 61 (**p < 0.003**) |

(Two-sided p from 400 simulations; "p < 0.003" means none of the 400 matched.)

No codebook model fits.
- Codebooks with few codes per word match B3's distinct ratio, but they reuse their top numbers far too much and repeat number pairs.
- Codebooks with many codes per word match the top-10 share and the pair count, but give far too many distinct numbers and singletons.

B3's combination is the one the fabrication model (§11) predicts: much reuse, spread evenly, never in pairs.

## 19. Robustness to the disputed readings

The three disputed readings are B3[91] (154 or 151), B3[580] (63 or 73) and B1[416] (39 or 36); see data/ciphers.json "variants". All 8 combinations give identical B3 fingerprints:
- 2 repeated pairs;
- 263 distinct numbers;
- 93% coverage of 1–99;
- 35 reuses within 20 positions.

The B1 part 2 ~ B3 shared-number test moves from z = 3.34 to 3.08 (`results/M7_variants.json`). No conclusion depends on a disputed number.

## 20. The printed DoI page: layout recovered, but it does not explain B3 or B1 part 2

Code: `beale/page_layout.py`; layout in `data/derived/doi_layout.json`; details in `results/page_layout.md` and `.json`. Built by a subagent; the 310–321 cluster was re-checked independently.

**The layout is recoverable.** Pages 17–20 of the 2011 scan are photographs of the letterpress, not a re-setting. They show the doubled "(480)", the uneven marker intervals, the one-word markers (811)–(816), and the small numerals over the first line.
- All 122 printed lines were rebuilt, and every line matches the known text. Page breaks fall after words 306, 756 and 1261.
- All 87 inline markers were located. A full line holds about 12 words (9–16).
- Nothing is numbered after (816): the last 496 words carry no printed numbers.
- This is the first full reconstruction of the printed layout, as far as we know. It rests on a single 500-px scan.

**Pre-registered layout tests.** Nine features × 2 targets: line start, line end, word after a marker, the marker word itself, paragraph start, page top, page bottom, column concentration, and consecutive numbers staying in one column. Numbers 30–1000 only. Two nulls: a ±1…20 shift, and 2,000 drift-preserving sequences from the fabrication model F (§11), which knows nothing of the layout. Holm correction over all 18 tests.
- **Nothing survives correction.** Every shift-null Holm value is 1.
- **B3's smallest p:** top two lines of a page, 0.048 against 0.016 (p = 0.004, Holm 0.08). Those lines contain the 310–321 cluster, which was known before registration; without x10–x19 numbers the excess vanishes (p = 0.28).
- **B1 part 2's smallest p:** word after a marker, 0.144 against 0.101 (p = 0.03, Holm 0.53).
- **Power:** a preference of about 1.4–1.5 × for line starts or ends would have been detected in B3, and about 1.6 × in B1 part 2.

**The x10–x19 crowding is a habit tied to the numbers, not the page** (post hoc):
- Lines, paragraphs and pages are out of phase with the hundreds: their words fall in x10–x19 only 10–12% of the time, so no layout preference can produce B3's 23% in every hundred.
- **Bounded by numbers, not lines.** B3 uses 310–321 21 times but 307–309, the first three words at the top of page 18, printed before "(310)", never. That is P ≈ 0.009 if uses were spread evenly. B3 also uses 301–305, just before the page break.
- **Not carried by page tops.** The tens-digit χ² is 43.9 overall, 29.9 without the 300s, and 25.9 without any page-top or page-bottom words; the models predict 8–10.
- **No counting on from the marker.** Use within each decade rises toward h17–h19 rather than peaking just after the printed (h10).

**Reading:** whoever wrote B3 thought in numbers ("three hundred and *teen*…"), or jumped to a printed hundred-marker and wrote numbers just beyond it. The layout cannot tell these apart, and there are too few numbers above 816 to test the no-marker region. Either way, it fits a person composing numbers, not a key being consulted.

**Caveats:**
- **One scan.** Horizontal positions are good to about a word, and the scanned copy could be a facsimile that kept the line breaks.
- **Ambiguous numbers:** 24 numbers fall inside irregular intervals, where the alternative position would change a feature. Rerunning with the alternatives changes nothing material.
- **Shift null limits:** it cannot test features wider than about 20 words, such as page tops.

## 12. Gap decoding of a forward-scanning encoder: no route to a solution; the step facts lean against scanning

Code: `beale/gap_decode.py`; details in `results/gap_decode.md` and `.json`. Built by a subagent; the step counts below were re-checked independently.

**Idea.** If B3 were genuine and its encoder scanned forward for the next word with the needed initial, each jump would carry information about the letter: rare initials mean long jumps.

**The "no small steps" fact.** Inside B3's 49 rising runs of 4 or more numbers, none of the 220 steps is 3 words or fewer. B3's only 4 such up-steps all sit in runs of exactly 3 numbers, and it never repeats a number immediately (0 zero-steps). Four kinds of genuine forward scanner were fitted to B3's other step statistics, with real key texts and English or name-list plaintext; restarts, back-jumps, skipping suitable words and recency avoidance were all free parameters. Chance that none of the 220 run-steps is ≤ 3:

| Scanner habit | P |
|---|---|
| Continues from the last word | 0.05–0.4% |
| Has a minimum skip | 0.7–1.8% |
| "Moves ahead about N words, then looks" | 0.2–1.3% |
| Deliberately avoids words near the last number | 3–7% |
| Averaged over the four | 1.2–2.2% |

The same fitted scanners repeat a median of 18–29 consecutive number pairs; B3 repeats 2 (P ≤ 1/2,000). None of 64,000 simulations matched both facts at once. The pair statistic was chosen after M7 flagged it, so it is a strong lead rather than a test.

**The decoder** uses an exact per-number likelihood given the key, plus a language model. An initial per-step HMM collapsed into rare-initial letters and was kept only to seed the search.
- **Accuracy at B3's length:** 18%, against 20% without the jumps and 10% with no language. For an idealized first-suitable-word scanner the jumps help (23% against 11%).
- **Why so low:** jump lengths only separate letters into word-initial frequency groups ({t, a}, {o, s, w, h, i}, {e, n, r, l, g}, …), and the model's best decodes outscore the true one. Better search won't fix this.
- **Power** to tell English from no language at 5% false positives: B3 3–22% (AUC 0.71–0.77); B1 part 2 6–19%. A shuffle test has zero power, because genuine scanners score below their own shuffles, so calibration is against no-language scanners.
- **Control:** B2 gives z = +16.8 against its shuffles, with 45% of letters recovered key-free. The decoder correctly reads B2's jumps as restarts rather than scanning.
- **The real ciphers:** B3 decodes to gibberish at the median of no-language scanners (p = 0.52; likelihood ratio about 1). B1 part 2 is gibberish too (ratio about 1.5–1.8 at about 20% power). Both are uninformative.

**Verdict.** Gap decoding cannot solve B3 or B1 part 2. The step statistics, not the decoder, carry the evidence. They lean against a genuine forward-scanning encoder: missing small steps is a 1–2% event, and the missing repeated pairs a far rarer, post-hoc one. A scanner that strictly avoids nearby words and repeated pairs would escape by construction; nothing in the story suggests such rules.

## 22. Non-English plaintext: excluded on the DoI; weak evidence against without a key

Code: `beale/other_languages.py`; details in `results/other_languages.md` and `.json`; models in `data/derived/other_languages/`. Built by a subagent; the Spanish DoI test was reproduced independently.

**Language models.**
- Quadgram models for Spanish, French, German, Italian and Dutch (25 M letters each) and Latin (12 M), from the 2026 local Gutenberg copy, trained on separate books from the text used for testing.
- Accents dropped; German umlauts transliterated (ä → ae, ß → ss).
- Each language scores best under its own model; identification is 97–100% correct even at 100 letters.

**Book cipher on the DoI with non-English plaintext: excluded.** 63 DoI readings (Beale's numbering, the plain counts, offsets ±30) × 7 models.
- **Controls:** a Spanish or French message encoded on the DoI scores z = 18–25 in its own language, and still ≥ 5.4 with 25% of numbers corrupted.
  - Independent check: Spanish control z = +24.1; B3 −1.0; B1 part 2 +0.9.
- **Real ciphers:** best z 3.32 (B1, offset +28, Spanish), below the Bonferroni threshold of 3.69. Best for B1 part 2: 3.13; for B3: 2.70.
- **Verdict:** excluded for every language and all three ciphers, with ample power. First letters only; M5's other reading rules and second layers were not rerun per language.

**Key-free solve with each language's model** (M4's solver; key initials from an English text; 20 genuine simulations against shuffles per language and size):

| | B1 part 2 | B3 | B1 part 2 + B3 (shared key) |
|---|---|---|---|
| Power | 0.06–0.30: **no power** | 0.40–0.97 | 0.64–0.99 |
| Odds against, Spanish / French / German | — | 2.5 / 9 / 9 : 1 | 14 / 8 / 19 : 1 |
| Odds against, Latin / Italian / Dutch | — | 5 / 8 / 14 : 1 | 10 / 10 / 10 : 1 |

- Nothing is detected: the best result corrected over six languages is p = 0.74.
- Spanish is the hardest to rule out for B3: its lift is +0.39σ, against the 1.8σ that Spanish simulations average.
- The English rerun through the same code reproduces M4 and M7.

**Caveats:**
- The simulations use prose; for a list of names the power is lower, so the "against" odds are overstated.
- A key text in the plaintext's own language was not simulated.
- With 20 simulations, odds above about 20–40 : 1 cannot be resolved.

**Not run: a full key-text scan with non-English plaintext.** It would rescore the whole corpus under each language: about 5–7 hours on all cores for B3 and B1 part 2 across six languages, once the current scan finishes. Given that no language works on the DoI and the key-free evidence leans against, this has low priority.

## 17. Simple number-to-letter rules: almost all ruled out with high power; no signal survives

Code: `beale/number_maps.py`; details in `results/number_maps.md` and `.json`; cached runs in `data/derived/number_maps/`. Built by a subagent; the grid-fit shares were re-checked independently.

**Design.** 50 rules, fixed in code before any real result was seen, each followed by a substitution solve:
- n mod m for m = 20–40 and 52;
- Caesar or affine on n mod 26 / 25 / 24;
- last digit, last two digits, digit sum, digital root, first + last digit;
- 5×5 and 6×6 grid coordinates (Polybius);
- the digit stream regrouped into pairs or triples;
- reversed digits looked up in the DoI;
- floor(n / k) for k = 2–10;
- differences and progressive shifts mod 26.

The ciphers are B3, whole B1, B1 part 2, and B2 as the negative control. Each run uses 24 order-shuffles as the null and 10 held-out English controls per rule and cipher for power. Multiple testing is corrected by the maximum z over all rules, which gives T95 = 3.3 (4.55 for B2).

**Results:**
- **No signal survives.** Against plain shuffles, a few combinations approached significance: B3 mod 25 reached corrected p = 0.04, and mod 20 on B3, B1 and B1 part 2 and last digit on B1 came near. Re-tested against drift-preserving nulls (block shuffles of 10 and 20, IAAFT, a step-matched walk), **0 of 52 flagged pairs stay above T95.**
  - Block shuffles bring them to z −0.5 to +1.5. The solver was exploiting the fine local order of the numbers (runs of small forward steps), not language.
  - B2 shows exactly the same pattern under mod 20, although its numbers carry no letters under that rule.
- **The flagged decodes are not English.** They score −5.6 to −7.3, against −4.1 to −5.0 for English sent through the same rule. Their word coverage is 0.08–0.16, the same as drift-null decodes, against 0.60–0.75 for English controls.
- **Ruled out with high power** (power ≥ 0.8; real z below T95 after the drift check and below every English control, which reach z = 10–90):
  - B3: 44 of 50 rules;
  - B1: 41 rules;
  - B1 part 2: 33 rules.

  For n mod 20–26, differences and progressive shifts, a separate test that ignores order also rejects English on every cipher (p ≤ 0.01): the residues are spread far more evenly than English letters.
- **Too little power to decide:**
  - digit triples (power 0, because the solver overfits);
  - floor(n / 2) (0–0.6);
  - for B1 part 2: last two digits, floor(n / 2–7), last digit, digit pairs, floor(n / 8–9).
- **Grid coordinates are dead on fit alone:** only 9–21% of the numbers have both digits inside a 5×5 or 6×6 grid.

**Caveats:**
- Power was measured on ordinary prose. A list of names is less redundant.
- Two verdict rules were added after the provisional results were seen: significance must survive the drift-preserving nulls, and a significant rule sitting below every English control counts as order structure, not English. Neither changes a ruled-out verdict.

## 23. Alphabetical key (dictionary or one-part code): ruled out with high power

Code: `beale/m7_alpha_bands.py`; output in `results/M7_alpha_bands.json` and `.log`. This test was recommended independently by two literature strands (`reports/Lessons from similar cipher cases.md`).

**Idea.** Suppose the key were a dictionary, a word list or any alphabetically ordered text: a one-part code, as with Arnold's and the Culper Ring's dictionaries. Then the letter for number n can only rise with n, so each letter owns one band of numbers, and the key reduces to 25 cut points. The test searches the cut points by simulated annealing, scoring each decode by quadgrams with M4's letter-frequency penalty. One search tests every alphabetical key at once, with no book needed.

| | Accuracy | Decode score (quadgram mean) | Lift over own shuffles |
|---|---|---|---|
| Controls, B3-shape (12 English texts keyed to alphabetical word lists) | 0.69–0.99 | −5.85 … −4.19 | mean 1.44, min 0.42 |
| Controls, B1-shape | 0.42–1.00 | −5.91 … −4.20 | mean 1.69, min 0.24 |
| Controls, B1 part 2 shape | 0.75–1.00 | −5.63 … −4.16 | mean 1.49, min 0.45 |
| **B3** | — | **−6.87** | −0.01 (z −0.05) |
| **B1** | — | **−6.84** | 0.07 (z +0.62) |
| **B1 part 2** | — | **−6.47** | 0.41 (z +1.88, not significant after correction for 4 ciphers) |
| B2 (negative control: the DoI is not alphabetical) | — | −6.70 | 0.07 (z +0.53) |

Every real cipher scores below every control. The decodes are gibberish, e.g. B3 "naeeeedndeedseeoeeelneeeaddd…" and B1 part 2 "kneeelencedledenonadeedieedd…".

**No alphabetically ordered key (any dictionary, word list or one-part letter code) produced B3, B1 or B1 part 2.** As the methods checklist notes, B1's 17-letter alphabetical run does not come from rising numbers either: only 40% of its consecutive pairs increase.

## 21. Anachronism dating: the letters' vocabulary fits the 1880s, not 1822

Code: `beale/anachronism.py`; details in `results/anachronism.md` and `.json`; about 2,030 cached Google Books Ngram responses in `data/derived/ngram_cache/`. Built by a subagent; the final numbers were checked against the output.

*Regenerated 2026-12-10* on the pamphlet text corrected against the printed pages (12 fixes of 2026-12-05, `results/viemeister_photo_check.md`). The letters are one token shorter by this test's count, so every control passage was recut and 51 new word types were fetched from Google Books Ngram. The earlier values were 2,701 tokens, 5 of 798 types, the 45th percentile among the 1880s passages, about 29 : 1 model-free and log₁₀ +1.1 to +4.1 across rule variants. The lower end of that range rose only because the restored misprint *advisabie* counts as late under the variant without a rarity floor; the primary rule drops it as rare. No conclusion changes.

**Method.**
- Each word type was dated by its first-attestation year in Google Books Ngram (corpus `en`, 1700–1900): the first year its frequency reaches 2% of its 1880–1900 level and stays there in at least 16 of the next 20 years.
- The rule was validated before any scoring on 20 words with known coinage dates: median lag 2 years, never more than 2 years early. Absolute-threshold rules failed validation; misdated books put "telephone" in 1787.
- Score = share of a passage's eligible word types dated after its claimed date.
- Calibration on 51 genuine American passages of 1816–31 (24 works: Jefferson's letters, James 1823, Pattie, Irving, Cooper and others) and 49 of 1879–89 (18 works), each 2,700 tokens, the letters' combined length.

**Results (all three letters against 1822):**

| Measure | Value |
|---|---|
| Word types dated after 1822 | 5 of 797 |
| Genuine 1816–31 passages | median 0, max 3 such types |
| 1880s passages | median 6 |
| Separation of the controls | AUC 0.99; leave-one-work-out 49/51 genuine, 45/49 late correct |
| Letters' percentile | 100 among genuine (none reaches it); 41 among the 1880s |
| Likelihood ratio, 1880s : genuine | about 31 : 1 model-free; about 2,000 : 1 beta-binomial (log₁₀ +3.3; +1.6 to +4.1 across rule variants) |
| Without Nickell's claimed words | 3 types; still 100th percentile among genuine; log₁₀ LR +1.2 |

**Words:**
- **Late:** *stampeding* (1856; no "stampede" form in the 1.9 M words of the genuine works), *grizzlies* as a noun (1853; period writers wrote "grizzly bear"), *reliable* (1843). Weaker: *financially* (about 1830), *improvised* (about 1824, within the noise). The phrase *objective point* dates to 1849.
- **Not anachronistic:** *exhilarating*, *advent* and *appliances*, three of Nickell's claimed anachronisms. Irving and Cooper used them by 1820–23.

**Verdict.** Systematically, the letters contain more post-1822 vocabulary than any genuine passage of the period, and an amount typical of the 1880s. This supports Nickell's conclusion on firmer ground than his examples.

**Caveats:**
- The result rests on 3–5 words, and Ngram dates are noisy (OCR, misdated reprints).
- Being rare in print in 1822 is not the same as being coined after it.
- The narrator's own 1885 prose has 0–1 late words, below every 1880s control, so a low score does not show a text is genuine.
- It dates the printed wording, which an editor could have modernized.
- Some early controls come from later editions.
