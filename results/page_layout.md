# Were B3 and B1 part 2 drawn from visible places on the printed DoI pages?

Status: **done** (2026-12-04).
- Code: `beale/page_layout.py`.
- Layout: `data/derived/doi_layout.json`, with the OCR cache in `data/derived/page_layout_ocr/`.
- Numbers: `results/page_layout.json`.

Regenerated 2026-12-10 with the photo-corrected DoI numbering of 2026-12-05, which moves two of Beale's numbers to the next printed word. Word 640 is now "He", the first word of a paragraph; it was the last word of the line above. Word 680 is now the second word of its line; it was the first. Both are now the words their printed markers follow. The lines, page breaks and markers are the same. B3 and B2 use neither number; B1 part 2 uses 680 once. Earlier values: base rates 9.6% (line end), 8.7% (marker word) and 2.7% (paragraph start); B1 part 2 line start 0.109 (z = +0.92, F p = 0.17) and marker word 0.093 (z = −0.05, F p = 0.37); in §4, line ends 10.3% and paragraph starts 12%. Every other z and p in the tables moved by 0.04 or less. The smallest p-values (B3 page top, 0.004, Holm 0.08; B1 part 2 after a marker, 0.031, Holm 0.53), every Holm value and the x10–x19 analysis are as before. No conclusion changes.

To reproduce, run each step with `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.page_layout <step>`:

| Step | What it does | Time |
|---|---|---|
| `ocr` | tesseract on pp. 17–20 | ~1 min |
| `layout` | builds the layout | seconds |
| `check` | prints each line, its OCR text and its assigned words | seconds |
| `test` | the pre-registered tests | ~15 s |
| `explore` | the post hoc x10–x19 analysis | ~15 s |

## Bottom line

- **The layout can be recovered, from one witness.** Pages 17–20 of the cryptoclub scan are photographs of the letterpress pages, not a re-typesetting.
  - Every printed line was located and matched to the known text, word for word: 122 lines, 87 inline markers.
  - The page breaks fall after words **306, 756 and 1261**, as M5 found.
  - There is no second reproduction of the printed pages to check against. The NSA material and the 1949 Friedman file are retyped or have no DoI.
- **No pre-registered layout feature is over-represented in B3 or B1 part 2** after correcting for 18 tests (Holm), under either null. The features were:
  - line starts and line ends;
  - the word after a printed marker, and the marker word itself;
  - paragraph starts;
  - the top two and bottom two lines of a page;
  - column concentration;
  - "vertical drift": consecutive numbers staying in one column.
- The smallest p-value is **B3, page-top lines, against the fabrication model: p = 0.004 (Holm 0.08)**.
  - This is the 310–321 cluster, which was known before the test.
  - It vanishes once x10–x19 numbers are set aside: p = 0.28.
- **The eye does not visibly move down the page in a column.**
  - B3's consecutive numbers 1–60 apart are not more vertically aligned than under either null (shift z = −1.35; F p = 0.23).
  - B1 part 2 leans the other way, but has only 26 such pairs.
- **The layout does not explain the x10–x19 crowding.**
  - Lines, paragraphs, columns and pages do not line up with the hundreds. Their words are spread evenly over the tens digits (10–12% in x10–x19 for line starts and ends), so favoring them cannot produce the crowding.
  - Each hundred's x10–x19 block sits at a different place on the page.
  - The clusters start and stop at the printed **numbers**, not at line or page breaks. Sharpest case: B3 uses 310–321 21 times, but never 307–309, the first three words at the top of p. 18, printed before the "(310)" marker.
  - The crowding is a habit tied to the numbers (the decade after each hundred), whether chosen mentally or by navigating the printed tens markers. The page layout cannot tell those two apart.

## 1. Does the scan keep the 1885 typesetting?

**Evidence that it does (pp. 17–20):**
- **Letterpress features:** ink spread, broken and uneven type, wavering baselines, justified lines with 15 words hyphenated across line ends, and period display type in the title.
- **A physical copy was scanned:** there are pencil marks on p. 18 (a stroke at "unusual,") and on p. 20.
  - The compiler marked his one reconstruction ("THIS PAGE WAS REBUILT", p. 23).
  - Pages 17–20 carry no such mark.
- **The pamphlet's own marker quirks are printed in place:**
  - the doubled "(480)";
  - intervals of 9 and 11 words (240–250, 500–510, 630–640, 670–680);
  - one-word markers "(811)" … "(816)";
  - no markers after (816);
  - the numerals 1–10 printed above the first line.
- **Beale's numbering needs these markers:** with them, B2 decodes 759/763 (M1). So the markers are the ones that match B2's numbering.

**What cannot be excluded:**
- The scanned copy may be a photographic facsimile rather than an 1885 original. A facsimile would keep the same line breaks.
- A re-setting that preserved every line break is implausible, but only an original copy can rule it out.

**Other sources checked:**
- `data/raw/ia_1949/study1949.pdf` contains Friedman's letters only.
- The NSA PDFs were searched through their text layer and spot-rendered. They hold:
  - retyped texts (Hart papers, DOC656779);
  - typescripts of the ciphers (DOC656765);
  - frequency tables (Hammer, DOC656733).

  None reproduces the printed DoI pages.

## 2. The reconstructed layout

**Method:**
1. Each page is upscaled ×4 and read by tesseract (psm 4) into word boxes and lines.
2. The OCR stream is aligned to the known printed tokens, with the "(N)" markers as tokens, by Needleman–Wunsch alignment on Levenshtein similarity.
3. A line-final fragment ending in "-" is joined to the next line's first fragment. That word belongs to the line where it starts.
4. Tokens the OCR garbled (25 of 1,321, mostly short words) take the line of their neighbors.
5. Beale's numbers are mapped through `doi_beale.json`'s default candidate.
6. `check` prints every line's OCR text next to its assigned words. All 122 lines agree.

**Validation:**

| Check | Result |
|---|---|
| Page breaks (first word of pp. 18, 19, 20) | 307, 757, 1262: breaks after **306, 756, 1261** = M5 |
| Inline markers located | 87 / 87 (72 read digit-exact; the rest are OCR misreads such as "(880)" for (380)) |
| Printed tokens placed directly by OCR | 1,296 / 1,321 (the rest inferred from neighbors, checked line by line) |
| Overlay of first and last word numbers on the page images | matches visually (p. 18 inspected) |

**Layout facts:**
- **Pages:**

  | Page | Words | DoI lines |
  |---|---|---|
  | 17 | 1–306 | 26 (the DoI starts mid-page, under its title) |
  | 18 | 307–756 | 46 |
  | 19 | 757–1261 | 46 |
  | 20 | 1262–1312 | 4 |

- **Line length:** a full line holds about 12 words (mean 12.1, sd 1.6, range 9–16). There are 32 paragraph starts.
- **Marker positions:** markers sit anywhere along the line. Their horizontal positions fall about evenly into fifths of the line (15/15/24/17/16).
  - 70 are inside a line and 11 end a line.
  - **6 open the next line, away from their word:** (130), (330), (440), (520), (810), (816).
- **After (816):** the last printed marker is "(816)", on p. 19, line 7. The remaining 496 words (43 lines) have no printed numbers.
- **Ambiguous numbers:** inside the irregular intervals and the doubled (480) block, Beale's number for a word is ambiguous. For 24 numbers, the alternative position would change a feature; the sensitivity rerun with alternatives changes nothing material.

## 3. Pre-registered tests

The features, statistics, nulls and correction were written into `PREREG` before any cipher number was looked up in the layout.

**Windows and units:**
- Only numbers 30–1000 count (tokens 525 for B3, 257 for B1 part 2).
- The primary unit is tokens; distinct numbers are secondary and give the same picture.

**Nulls:**
- **Shift:** every number moved by ±1…20, giving a z-score over the 40 shifts and a rank p (floor 0.024).
- **F:** 2,000 posterior-predictive sequences of the fitted fabrication model. The posterior was rebuilt from the cached IS-ABC draws and reproduces the stored fit: ε = 2.5, 977 accepted, μ = 27.5, R = 132 for B3. F is a layout-blind drift-preserving null that also avoids round numbers.

**Correction:** Holm over 9 features × 2 targets, separately for each null. The alternative hypothesis is "greater", except "less" for vertical drift.

Base rates among words 30–1000:

| Feature | Share of words |
|---|---|
| line start | 9.5% |
| line end | 9.5% |
| after a marker | 8.8% |
| marker word | 8.9% |
| paragraph start | 2.8% |
| page-top 2 lines | 4.6% |
| page-bottom 2 lines | 4.9% |

**B3** (tokens):

| Feature | Observed | Shift mean ± sd | z | p_rank | F mean [5–95%] | p (F) | Holm (F) |
|---|---|---|---|---|---|---|---|
| line start | 0.070 | 0.088 ± 0.016 | −1.10 | 0.85 | 0.091 [0.069, 0.114] | 0.93 | 1 |
| line end | 0.093 | 0.086 ± 0.016 | +0.44 | 0.41 | 0.081 [0.060, 0.105] | 0.19 | 1 |
| after marker | 0.107 | 0.098 ± 0.025 | +0.35 | 0.22 | 0.107 [0.083, 0.132] | 0.52 | 1 |
| marker word | 0.051 | 0.098 ± 0.026 | −1.82 | 0.95 | 0.056 [0.024, 0.091] | 0.57 | 1 |
| paragraph start | 0.006 | 0.011 ± 0.006 | −0.89 | 0.83 | 0.011 | 0.81 | 1 |
| page top (2 lines) | 0.048 | 0.036 ± 0.013 | +0.87 | 0.39 | 0.016 [0.004, 0.031] | **0.004** | 0.08 |
| page bottom (2 lines) | 0.023 | 0.027 ± 0.016 | −0.27 | 0.54 | 0.019 | 0.30 | 1 |
| column concentration (χ²) | 7.1 | 13.8 ± 7.6 | −0.88 | 0.80 | 10.0 | 0.62 | 1 |
| vertical drift (mean \|Δx\|, 193 pairs) | 0.318 | 0.338 ± 0.015 | −1.35 | 0.10 | 0.332 | 0.23 | 1 |

All shift-null Holm values are 1.

**B1 part 2** (tokens):

| Feature | Observed | Shift mean ± sd | z | F mean | p (F) | Holm (F) |
|---|---|---|---|---|---|---|
| line start | 0.105 | 0.089 ± 0.022 | +0.73 | 0.090 | 0.22 | 1 |
| line end | 0.109 | 0.088 ± 0.023 | +0.91 | 0.087 | 0.14 | 1 |
| after marker | 0.144 | 0.095 ± 0.037 | +1.32 | 0.101 | **0.031** | 0.53 |
| marker word | 0.097 | 0.096 ± 0.037 | +0.04 | 0.087 | 0.32 | 1 |
| paragraph start | 0.016 | 0.016 ± 0.009 | 0.00 | 0.017 | 0.51 | 1 |
| page top | 0.039 | 0.028 ± 0.008 | +1.36 | 0.030 | 0.23 | 1 |
| page bottom | 0.027 | 0.028 ± 0.006 | −0.12 | 0.033 | 0.65 | 1 |
| column concentration | 2.4 | 7.3 ± 4.4 | −1.10 | 8.0 | 0.89 | 1 |
| vertical drift (26 pairs) | 0.455 | 0.361 ± 0.048 | +1.96 | 0.328 | 0.99 | 1 |

**References** (shift null only; uncorrected):
- **B2 and B1 part 1 show nothing**, except a lean toward the marker words (B2 z = +2.3, B1 part 1 z = +1.9).
- Marker words are almost all multiples of 10. B2 lands on a marker word with 0.189 of its numbers in the window, close to its share of multiples of 10 there (0.1745), so this cannot be told apart from a round-number preference. (Corrected 2026-12-10: this line gave 0.177 for the marker share and called the two equal; 0.177 is the share of marker words among numbers ending in 10 to 19 in the post hoc table.)
- B3 is the reverse (z = −1.8). That is its known round-number avoidance, which F reproduces (p = 0.57).

**Reading:**
- Under either null, nothing on the page explains which numbers B3 or B1 part 2 use.
- **Power:** at Holm's threshold (p ≲ 0.003), the F null would have caught:
  - B3 using line starts or ends about **1.4–1.5×** as often as their base rate;
  - B1 part 2 about **1.6×**.
- Smaller preferences cannot be excluded.
- B3 uses line-start words a little *less* than expected (distinct numbers: F p = 0.985 for "greater"). That direction was not registered, so it is noted, not claimed.

## 4. The x10–x19 crowding (post hoc)

1. **Layout units are out of phase with the hundreds.** For words 100–999, the share falling in x10–x19 is:
   - line starts 10.6%, line ends 10.5%, paragraph starts 11.5%;
   - marker-adjacent words 18%, only because the one-word markers sit on 811–816;
   - page tops and bottoms: only two of each in range.

   No preference for any of these can give B3's 40 of 171 (23%) in every hundred.
2. **Each block sits somewhere different on the page:**

   | Words | Where on the page |
   |---|---|
   | 110–119 | p. 17, lines 10–11 (the (110) marker at 21% of the line width) |
   | 210–219 | the end of p. 17, line 18 and the start of line 19 |
   | 310–319 | p. 18, lines 1–2 (top of page) |
   | 410–419 | p. 18, lines 10–11 |
   | 610–619 | p. 18, lines 31–32 |
   | 810–819 | p. 19, lines 5–8, across the one-word markers |

   The (h10) markers are mostly inside their lines; only (810) opens a line.
3. **Clusters follow the numbers, not the lines:**
   - **300s:** p. 18 begins "Great Britain is a (310) history…". B3 never uses 307–309 but uses 310–321 21 times (P ≈ 0.009 if those 21 were spread evenly over 307–321).
   - **200s:** the 211–219 cluster straddles the 212/213 line break. B3 has 26 tokens in 210–219, against 12 in 200–209 and 8 in 220–229.
4. **Not carried by the page tops.** B3's tens χ² is:
   - 43.9 overall;
   - **29.9 without the 300s**;
   - **25.9 without every page-top and page-bottom word**.

   The models predict 8–10. Once x10–x19 numbers are set aside, page-top words are no longer over-represented (p = 0.28 against F).
5. **No "counting on from the marker".** B3's uses of h10…h19, summed over hundreds, are 1, 6, 12, 6, 6, 5, 10, 15, 12, 13.
   - h10 itself is avoided as a round number.
   - Use rises toward h17–h19, rather than peaking just after the printed (h10).
6. **Above (816) there are no printed markers, and there is too little data to tell.** Distinct numbers 817–1312:

   | Cipher | Distinct numbers | In x10–x19 |
   |---|---|---|
   | B3 | 17 | 3 |
   | B1 part 2 | 30 | 4 (13%) |

   So the data cannot say whether the habit needs printed markers.

**Verdict on the crowding:**
- It is not a page-layout effect. It is tied to the numbering: the decade after each hundred, or the stretch between the printed (h10) and (h20).
- Two writers would produce the same numbers:
  - one who thinks "three hundred and *teen*";
  - one who finds a hundred and moves on to the next printed marker.

  The layout cannot separate them.
- B2's milder crowding sits in x00–x09 and x10–x19 of the 100s. It follows its preference for early words and its letter needs, not the layout.

## 5. Caveats

- **One witness:** a 500-px scan of one copy. The line breaks are secure: every line's text matches the known text. Horizontal positions are approximate, to within about a word.
- **Numbering ambiguity:** in the irregular intervals and the doubled (480) block, the default candidate is used. The alternative mapping gives the same results.
- **`page_top2` is not blind for B3.** The 310–321 cluster and aramisbb's "307–328" claim were known before registration.
- **Limits of the shift null:**
  - shifts of up to ±20 cannot test features wider than about 20 words (page tops);
  - its rank p bottoms out at 0.024;
  - its z uses a normal approximation over 40 correlated shifts.
- **Limits of the F null:**
  - it is a fitted model;
  - it is layout-blind by construction, which is what makes it a fair null here;
  - it carries F's misfits, including the tens pattern.
- **Power:** B1 part 2 has 257 window tokens and only 26 short forward steps, so its vertical-drift test has little power.
- **What would settle the open points:**
  - a scan of an original 1885 copy, ideally a second, independent one, to confirm the line breaks;
  - a cipher text with more numbers above 816, to test whether the teen habit needs printed markers.

  A better scan would not change the conclusion on the crowding: no line or page unit lines up with the hundreds.
