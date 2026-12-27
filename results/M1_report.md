# M1 — Data foundation: verified ciphertexts and Beale's DoI numbering

Status: **done** (2026-12-04). Reproduce with:

```bash
.venv/bin/python beale/ingest_wikisource.py && .venv/bin/python beale/ingest_web.py \
  && .venv/bin/python beale/build_ciphers.py && .venv/bin/python beale/build_doi_beale.py
```

## 1. Sources

| Witness | What it is | Independence |
|---|---|---|
| **Scan** | Wikimedia Commons `Beale_Papers.djvu`: a photocopy of the 1885 Lynchburg printing, about 500 px wide | Primary evidence, but low resolution: 3/5/8 and 1/4 are often hard to tell apart |
| **Wikisource** | `Page:Beale Papers.djvu/17–22`, proofread level 4 (validated by two proofreaders against that scan) | Transcribed from the scan itself |
| **UnMuseum**, **MyOutbox** | Web transcriptions (archived copies) | Identical to each other, so they share one ancestor, which is separate from Wikisource |
| **NSA typescript** | FOIA doc656779: a typed copy with hand annotations comparing it against "the 1885 edition" | Separate lineage. OCR quality was too low for a full diff, so it was used for spot checks only |

Raw downloads are in `data/raw/`. Parsed per-source files are in `data/sources/`.

## 2. Ciphertexts — `data/ciphers.json`

The full transcriptions agree on **1898 of 1901** numbers. I resolved all three disagreements against the scan:

| Cipher / index | 1885 print | Web copies | Resolution |
|---|---|---|---|
| B2 [570] | `108` | `10, 8` | The scan clearly prints `108`. The plaintext "packed **in** iron" needs 10 (*n*) followed by 8 (*i*). Error in the 1885 printing (or in Beale's own copy); **emended** to `10, 8`. |
| B2 [665] | `440` | `40` | The scan prints `440`. The plaintext "covered **w**ith" needs 40 (*which*); word 440 is *unusual*. **Emended** to `40`. |
| B3 [91] | `154` | `151` | The scan prints `154`, and the NSA annotator independently wrote "(154) from 1885 edition". **Kept as 154.** |

`b2.as_printed` has 762 numbers, matching the print. `b2.emended` has 763, the canonical B2. B1 has 520 numbers and B3 has 618.

**Residual risk:** for B1 and B3 there is no plaintext to check against. Their verification therefore rests on two independent transcription lineages agreeing at every position except one (B3 [91]). A copying error inherited by both lineages is unlikely but possible. Only a higher-resolution scan of an original 1885 copy would remove it (see §5).

## 2b. Added after M1: more witnesses for B1 and B3

**A better scan does not exist online.**
- The Internet Archive copy of the 1885 pamphlet (`TheBealePapers`, the source of the Cipher Foundation transcription) has been taken down, and the Wayback Machine never saved its files.
- Jones Memorial Library in Lynchburg (MS 1069) holds clippings and correspondence, not the pamphlet.
- A Wikimedia Commons user has scanned the *cover* of an original 1885 copy at 300 dpi (`File:Beale_Papers_(1885)_-_Cover.jpg`, user IQLUSION.Be). That copy would be worth asking about.
- A high-resolution scan of pages 20–22 from any original copy is still the single most useful missing source.

**New witnesses:**

| Witness | Lineage | B1 | B3 |
|---|---|---|---|
| FSU Burkardt dataset | Its own B2 slips (dropped 6; 515, 188) show it is not copied from the web lineage | = canonical | differs only at [580]: 73 |
| holarchic/beale-ciphers | Same reading as FSU at [580] | = canonical | [580]: 73 |
| **NSA typescript, transcribed blind** by an agent that never saw the other witnesses | Fully independent | 514/520 agree | 598/606 agree (the typist dropped a 12-number line) |

New resolution, **B3 [580]**: the scan prints **63**. The 6 is round, unlike the angular 7 of the neighboring "72". FSU, holarchic and the typed typescript read 73, and the typescript's annotator corrected it toward the 1885 reading.

**What the typescript adds.** Its annotator collated it against an 1885 copy. The margin notes read "Three differences … 1885 version" (B1) and "Nine differences from 1885 edition(s)" (B3).
- **B1:** the annotator's 3 corrections (320→324, 68→64, 858→868) all land on the canonical value. The other 3 differences were checked against the scan:
  - [309] reads 464 in the scan.
  - [416] reads 39 in the scan; the typed 36 is a slip.
  - [117] was flagged 582/682 by the transcriber, the typeface's 5/6 ambiguity; canonical 682 is read by all four other witnesses.
- **B3:** the blind transcription differs from canonical in exactly nine places (8 numbers plus the dropped line), matching the annotator's count. Five of those nine are annotated with the canonical value (151→154, 11→1, 135→134, 29→28, 73→6x). The others were checked against the scan: 264, 86 and 18.

**Result.** Every B1 and B3 number now has at least two fully independent lineages behind it: the Wikisource scan reading and the NSA typescript. Every point of disagreement has been checked against the 1885 scan. **Canonical B1 and B3 are unchanged.**

## 3. Beale's numbering of the DoI — `data/derived/doi_beale.json`

The pamphlet prints the Declaration with Beale's word numbers: a marker every 10 words up to (810), then (811)–(816) word by word. **Those markers are Beale's own numbering, irregularities included**, and B2 confirms this:

| Numbering tried | B2 letters correct (of 763) |
|---|---|
| Plain word count | 448 |
| Plain count, hyphenated words = 2 | 604 |
| Printed markers, hyphenated = 2 | 738 |
| **Printed markers + B2-resolved intervals + conventions** | **759** |

Rules established:

- **Hyphenated compounds count as two words.** This applies to *self-evident* and *fellow-citizens*; without it, the (80) marker would land on the wrong word.
- **Five irregular marker intervals** are reproduced exactly as printed:
  - (240)→(250) has 11 words
  - (480) is printed twice, so Beale's count falls 10 behind
  - (500)→(510) has 9 words
  - (630)→(640) and (670)→(680) have 11 words each

  Where B2 uses numbers inside these intervals, it pins down which word Beale meant. For example 241 = *invariably* and 246 = *design*, so one of *the/same/object/evinces/a* is skipped; and 505 = *State*, so the gap falls in 506–509.
- **Text variant:** at word 95, Beale's copy read **"unalienable"** (the engrossed or early-printing wording), while the pamphlet prints "inalienable". B2 uses 95 for *u* three times.
- **Conventions** (numbers Beale used for a letter that is not the word's initial):
  - **811 → y**: the last letter of *fundamentally*, used 9 times. The pamphlet numbers 811–816 individually, as if pointing this out.
  - **1005 → x**: used 4 times. No word near Beale's 1005 contains an *x*, and the nearest x-words sit at 951 (*excited*) and 983 (*sexes*), so it is a fixed but unexplained convention.
- **Beale's encoding slips in B2** (4 positions, each contradicted by his other uses of the same number): 84 → *e* twice (his other 5 uses of 84 give *c*; he probably meant 85, *equal*), 53 → *t* (his other 8 uses give *r*), and 96 → *u* (his other 7 uses give *r*; he probably meant 95).

The resulting numbering covers 1–1312. **36 numbers are ambiguous**: they sit inside irregular intervals that B2 never touches, and the file lists every candidate word for them. These are 242–245, 471–480 (duplicated), 506–509, 631–640 and 671–680. **4 of B1's numbers and 6 of B3's numbers fall on ambiguous positions.**

### B2 error profile (input for the encoder model in M2)

Out of 763 symbols:

- 746 are direct first-letter lookups
- 13 use the two fixed conventions (811 and 1005)
- 3 depend on the "unalienable" text variant
- 4 are encoder slips (0.5%: three are off by about one word, one has an unclear cause)
- 3 are printing or copying errors in the published ciphertext (0.39%); the third, #590 (printed 188 for 138), was found on the photographs of an 1885 copy (`results/viemeister_photo_check.md`, 2026-12-05)

## 4. Basic statistics — handed to M2

| | Length | Distinct numbers | Max | Numbers > 1312 (beyond the end of the DoI) |
|---|---|---|---|---|
| B1 | 520 | 298 | **2906** | **11** |
| B2 | 763 | 180 | 1005 | 0 |
| B3 | 618 | 263 | 975 | 0 |

B1 uses far more distinct numbers per character than B2 (0.57 vs 0.24) and goes well past the end of the DoI. Both points are already relevant to Phase 1.

## 5. Open items

- **A better scan.** The only scan available online is a roughly 500 px photocopy. Surviving 1885 copies are held by, for example, the Library of Congress copyright deposit and Virginia libraries. A high-resolution image of pages 20–22 would let B1 and B3 be checked independently.
- **Prior work to read before Phase 2:** *A reproducible re-examination of Beale ciphers B1 and B3: systematically closing the composite-cipher hypotheses*, Cryptologia 50(5), 2026 (doi:10.1080/01611194.2026.2698071). It seems to cover part of our DoI-variant search.
- The NSA FOIA set (`data/raw/nsa_zip/`) also contains Carl Hammer's 1970 paper and the 1972 Beale Cypher Association reports, which matter for Phase 1.
