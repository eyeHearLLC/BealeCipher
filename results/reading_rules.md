Status: done (2026-12-05). Parts (c) and (d), and the scope additions H238, H231 and H235, are finished and triaged. Nothing passes its family threshold.

# M8.4b: reading rules on the pamphlet's printed pages, and numerals counted as words

Code: `beale/reading_rules.py`. Numbers: `results/reading_rules.json`. Layout: `data/derived/reading_rules/pamphlet_layout.json`. Rescan: `data/derived/numeral_scan/`.

"B1 part 2" means `B1[206:]` (314 numbers). Where it matters, `B1[207:]` is also given.

## Bottom line

**(c) The pamphlet read by its printed layout is not the key.** We recovered all 897 printed lines of pp. 3–22 of the 1885 pamphlet and read them by 18 layout rules:
- the first or last letter of each line;
- word counting that restarts on every page or line;
- line × 10 + word;
- page × 100 + word or line;
- letter counting within a line.

None turns B3, B1 part 2 or B1 into English.
- **Real ciphers:** across 54 tests, the best burying z is 4.40 (threshold 5.5) and the best shuffled-cipher p is 0.014 (threshold 1.9 × 10⁻⁴). **0 flags.**
- **Power:** a message planted in the same pages, with B2-like errors, is found **1,080 / 1,080** times at family-wise α = 0.01. It is still found 540 / 540 when 1% or 5% of line breaks are misread.
- **Required DoI control:** B2's plaintext encoded with page-relative counting on the DoI's own printed pages is found **360 / 360**.
- **Status: closed** for this coverage (pp. 3–22 as photographed in the 2011 scan; the 18 rules). Page 23 is not in the coverage: the 2011 PDF rebuilt it.
- **Incompatible on number values alone:** for 15 of the 54 tests, the cipher's own numbers could not come from the rule. At every origin, 25–76% of them point to slots with no letter (for example, line 92 of a page that has 46).

**(d) Numerals counted as words: the blind spot was real; the rescan found no key.**
- **The blind spot.** If the encoder counted "1776", "4th" or "&" as words, a key whose span holds about 1 numeral per 100 words is invisible to the v3 scan: it is found in 0–20% of trials. The numeral-counting tokenizer finds the same keys **120 / 120** (every density from 1 per 300 to 1 per 50, both targets, 0% or 10% errors) and **40 / 40** at the follow-up band's 1 per 500.
- **Coverage.** 73,293 books were recorded: all 69,637 books the main scan read from local Hugging Face copies, plus 3,656 of its mirror-only books that the GPU stream cache holds. 54,630 had at least 1 numeral per 300 words somewhere and were rescanned. A follow-up pass rescanned another 6,396 books with 5–9 numerals per 3,000 words.
- **Backends.** 23,706 books were scored on the CPU here: 21,310 in the main pass and all 6,396 of the follow-up. 51,983 were scored by the bit-identical GPU backend (§ Backends).
- **Hits.** 1,404 hits (z ≥ 7.0) in 399 books.
  - 79 have no numeral in their span, so they duplicate the main scan.
  - 1,288 are tagged artifacts: indexes, glossaries, catalogs and tables.
  - The **37 untagged** hits, read by eye, are mixed-script or foreign texts (Greek, Serbian, Finnish, Tahitian, Arapaho), bibliographies, a glossary with line references, and 3 English prose spans whose decodes are not English.
  - **None decodes to English. 0 candidates survive A4 and the by-eye read.**
- **Status: closed** for this coverage: z ≥ 7.0 has power 1.00 at numeral densities of at least 1 per 500 words.

**Scope additions.**
- **H238 (acrostics in the prose):** 0 flags. Over pp. 3–23 (the final run, in the addendum "Page 23 added"): whole-stream messages and the names Sherman and Risque are closed. The name Hutter (power 0.50, from 4 trials) and acrostics of about 24 letters (power 0.54): evidence against. 12–18-letter acrostics and the name Ward: too weak to decide.
- **H231 (numbers copied from printed numerals):** 0 flags over 64,403 books (128,806 tests).
  - No alignment reaches N2's minimum length. The longest is 11 B3 numbers, against 31 required.
  - Its rising run (115, 132, 160, 181, 203 … 299, 337, 351) matches the page numbers of an index (Tchaikovsky's *Life & Letters*). That is the kind of local match N2 exists to exclude.
  - N4 control: power 1.00 for copied runs of 40 or more numbers.
  - **Status:** closed for runs of 40 or more; evidence against at the N2 minimum (0.62–0.70).
- **H235 (keys with printed item numbers):** 0 flags over 518 item runs in 412 books (2,072 tests), Roget's Thesaurus included (all |z| < 2).
  - 24 tests passed the shuffle null but failed the pattern-keeping null added on 5 December (the M8.7 Tissot artifact): 23 are runs with 54–97% of B3's numbers on missing items, and the 24th is a degenerate German item list ("vvsvbv…").
  - Control power 1.00 (80/80) on keys that can carry a message.
  - **Status:** closed for books whose item runs the detector finds.

## (c) Reading rules on the printed pages

### Layout recovery and OCR errors

**OCR.** All 23 page images (500 px wide) were upscaled ×4 and read by tesseract 5.5 (psm 4). As `page_layout.py` requires, tesseract was run from the shell, inside `data/derived/reading_rules/ocr/`.
- **Alignment.** The OCR words of each page were aligned to that page's proofread Wikisource text with `page_layout`'s Needleman–Wunsch/Levenshtein aligner (`[[PAGE n]]` gives the page breaks exactly). So OCR has to place only the *line breaks*. Every letter and word comes from the proofread text.
- **Broken words.** A word broken at a line end ("in-" / "tended") belongs to the line where it starts. Its remaining letters open the next line; the split point is taken from the OCR fragment.
- **Running heads.** Every OCR line left without text is a running head ("THE BEALE PAPERS. 14"), a rule or a speck.
- **Aligned share.** 96.9% of the text tokens on pp. 3–22 align directly to an OCR word; the rest are placed between aligned neighbors.

**Validation.**

| Check | Result |
|---|---|
| DoI pp. 17–20 against `data/derived/doi_layout.json` (validated against the printed markers) | 1 of 120 line breaks differs by one word ("…them, (50) a / decent"). The OCR shows "a" at the line end, so the reference may be the one in error. |
| Second OCR reading (psm 6) against the first, pp. 3–22 | 12 of 10,759 tokens disagree on "starts a line". psm 6 missed one end-of-line hyphen and split the DoI's first line at its numerals; psm 4 is used. |
| Line count, pp. 3–22 | 897 printed lines: 796 with letters, plus the cipher-number lines of pp. 20–22. Median 11 words and 51 letters per line. |

**Page 23 is not original.** The 2011 PDF prints "THIS PAGE WAS REBUILT BECAUSE MISSING" on it. It is set in a modern typeface with no hyphenation, so it is excluded. Pages 1–2 (title, copyright) are display type and are replaced by 16 blank stand-in lines.

**Effect of OCR errors on power.** The measured break-error rate is at most about 1%. The planted control was encoded on layouts with 1% and with 5% of line breaks moved by a word, then decoded on the OCR layout. It was found **540 / 540** times in each case. Letter-level OCR errors cannot reach the streams, because the letters come from the proofread text.

### Tests, nulls and thresholds (pre-registered; see `c_thresholds` in the JSON)

**Schemes.** A number *n*, read from an origin *o* that slides over the key, points to slot *stride × o + n*. Line counts may start anywhere, including on the title page. Page counts may start at any page; origin 0 gives printed page numbers.

| Scheme | Rule |
|---|---|
| `line_initial`, `line_final` | n = line number → first or last letter of that line |
| `line10_word_w1/w0` (and `_hs`) | n = 10 × line + word (words counted from 1, with word 10 at the next x0; or from 0). `_hs`: hyphenated words count as 2. |
| `line10_letter_k1/k0` | n = 10 × line + letter within the line |
| `line100_letter_k1/k0` | n = 100 × line + letter within the line |
| `page_word` (and `_hs`) | counting restarts on each page: n = word on the page |
| `page100_word_w1/w0` (and `_hs`) | n = 100 × page + word on the page |
| `page100_line_l1/l0` | n = 100 × page + line on the page → first letter of that line |

**Statistic.** The mean quadgram log-probability of the decode at each origin. A number that lands on a slot with no letter scores the expected value of a random letter.

**Nulls.**
1. **Burying** (the `m7_internal_keys` method). The pamphlet's slot array is buried in one built the same way from the Federalist's own lines (pages of 45 lines), and z is standardized by the host origins.
2. **Shuffled cipher.** The maximum over the pamphlet's origins for 1,000 shuffles of the cipher, with a Gumbel fit.

**Thresholds.** These are fixed before scoring, at family-wise α = 0.01 over 54 tests and 18,018 pamphlet origins. A flag needs all of:
- **z ≥ 5.5.** The Bonferroni value is 4.87, and 5.06 or 5.16 from tail fits to 509k host origins. 5.5 is a floor, because the host tail is heavier than the fits beyond z = 5.
- **Shuffled p ≤ 1.85 × 10⁻⁴.**

As in `m7_internal_keys`, numbers beyond the key are dropped, and a test needs at least 200 numbers.

### Controls (power at family-wise α = 0.01)

**Planted in the pamphlet itself.** For every one of the 54 tests, a message is planted at a random origin on printed text, copying the test's number count, largest number and origin range. The message is B2's plaintext or an English passage from *Moby-Dick* or *Pride and Prejudice*. Homophones are random, and a share of numbers is replaced at random.

| Numbers replaced | 0% | 10% (headline) | 20% | 10% + 1% of breaks misread | 10% + 5% of breaks misread |
|---|---|---|---|---|---|
| Found at the true origin | 540/540 | **1,080/1,080** | 537/540 | 540/540 | 540/540 |

At 10% replaced, the weakest planted message still scores z = 7.5 (median 15.1) and shuffled p ≤ 9 × 10⁻⁸. Every test's power is 1.00 at 10%. The lowest at 20% is 0.7 (`line_final`, B1 part 2).

**The DoI control (as required).** B2's plaintext (763 letters), and messages of B3's and B1 part 2's lengths, are encoded on the DoI's printed pages (`doi_layout.json`; 4 pages, 122 lines, Beale's word convention) under every scheme, buried in the same host, at the same thresholds.

| | No errors | 10% replaced |
|---|---|---|
| All 18 schemes | 540/540 | 522/540 |
| Page-relative word counting (`page_word*`, `page100_word*`) | 180/180 | **180/180** |

The 18 misses are all `line_final` with errors: the DoI alone has only 122 line-final letters, mostly e, s, d and n.

### Results (B3, B1 part 2, B1)

Each cell gives burying z / shuffled p / the smallest share of numbers on empty slots at any origin.

| Scheme | B3 | B1 part 2 | B1 | Control power at 10% errors |
|---|---|---|---|---|
| `line_initial` | 0.01 / 0.61 / 0.01 | −0.50 / 0.95 / 0.09 | −0.34 / 0.30 / 0.10 | 1.00 |
| `line_final` | −0.46 / 0.35 / 0.01 | −0.69 / 0.35 / 0.09 | −1.12 / 0.31 / 0.10 | 1.00 |
| `line10_word_w1` | 1.72 / 1 / 0.00 | 2.11 / 0.60 / 0.00 | 1.73 / 0.85 / 0.00 | 1.00 |
| `line10_word_w0` | 2.85 / 0.064 / 0.00 | 2.21 / 0.57 / 0.00 | 1.97 / 0.52 / 0.00 | 1.00 |
| `line10_word_w1_hs` | 1.73 / 1 / 0.00 | 2.10 / 0.57 / 0.00 | 1.73 / 0.85 / 0.00 | 1.00 |
| `line10_word_w0_hs` | 2.86 / 0.079 / 0.00 | 2.21 / 0.56 / 0.00 | 1.98 / 0.55 / 0.00 | 1.00 |
| `line10_letter_k1` | 2.83 / 0.65 / 0.00 | 2.84 / 0.71 / 0.00 | 2.73 / 0.88 / 0.00 | 1.00 |
| `line10_letter_k0` | 2.46 / 0.88 / 0.00 | 3.12 / 0.18 / 0.00 | 3.66 / 0.024 / 0.00 | 1.00 |
| `line100_letter_k1` | 4.38 / 0.029 / **0.28** | 4.40 / 0.018 / 0.25 | 3.48 / 0.32 / **0.26** | 1.00 |
| `line100_letter_k0` | 2.92 / 0.74 / **0.29** | 3.17 / 0.46 / 0.25 | 2.91 / 0.89 / **0.26** | 1.00 |
| `page_word` | 1.07 / 0.71 / 0.04 | 1.99 / 0.16 / 0.12 | 1.59 / 0.31 / 0.10 | 1.00 |
| `page_word_hs` | 1.36 / 0.41 / 0.04 | 2.06 / 0.12 / 0.12 | 1.62 / 0.17 / 0.10 | 1.00 |
| `page100_word_w1` | −0.02 / 0.82 / 0.00 | 0.06 / 0.48 / 0.01 | 0.05 / 0.22 / **0.60** | 1.00 |
| `page100_word_w0` | −0.12 / 0.85 / 0.00 | −0.07 / 0.96 / 0.00 | −0.06 / 0.91 / **0.59** | 1.00 |
| `page100_word_w1_hs` | −0.03 / 0.80 / 0.00 | 0.04 / 0.47 / 0.01 | 0.03 / 0.23 / **0.60** | 1.00 |
| `page100_word_w0_hs` | −0.11 / 0.85 / 0.00 | −0.07 / 0.96 / 0.00 | −0.08 / 0.92 / **0.59** | 1.00 |
| `page100_line_l1` | 1.63 / 0.058 / **0.44** | 0.89 / 0.086 / **0.42** | 0.00 / 0.60 / **0.76** | 1.00 |
| `page100_line_l0` | 0.84 / 0.35 / **0.44** | 1.35 / 0.014 / **0.42** | −0.04 / 0.63 / **0.75** | 1.00 |

- **No test flags.** The largest z, 4.40 (`line100_letter_k1`, B1 part 2), and the smallest p, 0.014 (`page100_line_l0`, B1 part 2), are what 54 tests produce by chance.
- **Boundary.** `B1[207:]` gives the same values to within 0.04 in z.
- **Bold** marks an empty-slot share above 25% at every origin. A real key under that rule would leave about 10% at most (the controls: at most 9%). Those 15 tests are excluded on the numbers' values alone, before any decoding.

**Coverage and caveats.**
- **One copy of the print.** The layout comes from the single 2011 scan, the only one available. If that scan were a facsimile that kept the text but re-broke the lines, the layout would not be the 1885 one. Pages 3–22 look like photographs of letterpress (ink spread, broken type, the pamphlet's own marker errors on the DoI pages).
- **What counts as a word.** Words are v3 tokens: digits are not words, and hyphenated words count as one, or as two in `_hs`. Cipher-number lines count as lines but carry no letter.
- **Relation to M7.** M7 §16 already tested the pamphlet's text as a running key (word, letter and reading rules with a sliding start) and found nothing. This adds the printed layout. M7 §20 tested only the DoI pages' layout as a *number source*.

## H238: an acrostic in the pamphlet's prose (scope addition)

**Pre-registration** (2026-12-04 ~20:45, before any H238 statistic was computed on the real streams).

> **Disclosure.** While designing the window statistic I printed the largest 12-letter word coverage of three real streams (whole-pamphlet line initials 9, all sentence initials 7, Beale's 4 January letter's line initials 6, each out of 12), next to 30 shuffles of each. All three were inside the shuffle range. That statistic was then folded into the window score below.

**Streams.**
- Line-initial and line-final letters of the printed lines, pp. 3–22 (796 lines with letters).
- Sentence-initial and paragraph-initial letters of the prose (narrator, Morriss's statement, Beale's three letters).
- Page-initial and page-final letters.
- Each is taken for the whole pamphlet and for each prose segment separately (26 streams).

Line-initial acrostics would need the author to have controlled the typesetting. Sentence and paragraph initials need only the wording.

**Families, each at family-wise α = 0.01:**

| Family | Tests | Threshold |
|---|---|---|
| a. Acrostic windows: the best 12- and 24-letter window of the 4 whole-pamphlet streams (a window inside one letter is also a window of these), forwards and backwards | 16 | Gumbel p ≤ 6.25 × 10⁻⁴ against 1,000 within-stream shuffles |
| b. A whole stream read as one message: every stream of at least 30 letters, forwards and backwards | 32 | Gaussian p ≤ 3.1 × 10⁻⁴ against shuffles |
| c. The suspects' names (Ward, Sherman, Hutter, Risque) anywhere in any stream, forwards and backwards | 4 names | per-name p ≤ 0.0025 (the count against 2,000 shuffled sets) |

**Window score.** The English log-likelihood ratio (unigram to conditional quadgram, inside the window) against the stream's own letter frequencies, plus 0.3 log10 for each letter covered by dictionary words. The dictionary is `keyless_b3`'s pre-1890 one, so the score includes word coverage.

**Controls** (`h238_control`).
- Whole-word English phrases from *Moby-Dick* were planted at random in the real streams, with OCR-like noise: 2% of letters replaced, and 1% of units lost or added (misread line breaks or sentence ends). Each phrase must be found within 3 letters of where it was planted.
- Names were planted the same way.
- For family b, a whole stream was replaced by English (*Pride and Prejudice*) with the same noise.

| Control | Power at the family threshold |
|---|---|
| 12-letter acrostic (48 trials) | **0.25**: line initials 0.08, line finals 0.17, sentence initials 0.58, paragraph initials 0.17 |
| 18-letter acrostic | 0.23 |
| 24-letter acrostic | **0.69** |
| Whole stream is English (16 streams) | **1.00** (lowest z 3.8) |
| Name "hutter", "risque" | **1.00** each |
| Name "sherman" | **0.75** (in one trial in four the noise broke the planted name) |
| Name "ward" | 0.00: four letters turn up by chance in these streams |

A 12-letter acrostic among about 800 line initials carries only some 20 bits of English. That is about what the window search spends by chance, so **12- to 18-letter acrostics are too weak to decide here**. That is a limit of the stream length, not of the code.

**Results** (`h238_results`).
- **Family a (acrostic windows):** 0 flags in 16 tests. The best is p = 0.044 for the best 24-letter window of all sentence initials read backwards ("mmatistsadthitittoihahch"); the threshold is 6.25 × 10⁻⁴. No window looks like words: the best windows' word coverage is 0.50–0.75.
- **Family b (whole streams):** 0 flags in 32 tests. The best is p = 0.067 (sentence initials of Morriss's statement, backwards).
- **Family c (names):** none of Ward, Sherman, Hutter or Risque occurs in any stream, forwards or backwards. By chance one would expect 0.05 occurrences of "ward" and essentially none of the others.

**Status of H238 (coverage: pp. 3–22 as printed in the 2011 scan; the prose's sentences and paragraphs):**
- whole-stream messages: **closed** (power 1.00);
- the names Sherman, Hutter and Risque: **closed** (0.75–1.00);
- acrostics of about 24 letters: **evidence against** (0.69);
- acrostics of 12–18 letters, and the name Ward: **too weak to decide** (0.23–0.25, and 0).

## H231: the cipher numbers copied from printed numerals (scope addition)

**Claim type B-numeric** (Amendment 1 of `results/acceptance_rule.md`, conditions N1–N4). **Pre-registration** (2026-12-04 ~21:30, before any real alignment was looked at).

> **Disclosure.** A 60-second smoke test of the corpus worker ran in a temporary directory. It aligned B3 against 384 books, and only the first record was printed (*Addison*, B3 S_adj = −1.3). The output was deleted unread. Nothing else from real data was seen.

**Numeral stream.** Each book's stream is the values of its digit runs, from the numeral tokenizer with hyphens split: "1820-21" → 1820, 21; "1,000" → 1000; "775b" → 775; "3:16" → 3, 16.

**Search.** A local alignment (Smith–Waterman, scored in bits) of B3 and of B1 part 2 against the stream. All costs were fixed beforehand:
- a match on value v scores +log₂(0.9 / the book's own frequency of v), capped at 16, so rare numerals count for more;
- a mismatch costs 4;
- a skipped text numeral costs 2 (a short gap, such as other numbers of an index in between);
- a skipped cipher number costs 4.

The statistic is S_adj = S − log₂(m·n), the Karlin–Altschul scale.

**N1, beating chance.** For every book and target, the null aligns the book's numerals shuffled within the book against the cipher's order shuffled.
- **The rule:** x* is where the fitted null tail (the larger of an exponential and a Karlin–Altschul fit) expects 0.01 false alarms over all (book, target) pairs. x* is recomputed from the full pass's own nulls by this rule.
- **Provisional value:** from one sample shard (738 books, 1,346 nulls, largest null 3.9), x* = **18.6** for about 139,000 tests.

**N2, long enough.** The alignment must span at least **31** consecutive numbers of B3, or **20** of B1 part 2.

**N3.** A second copy (A5) and the date (A6), for any flag.

**N4 control** (run before any scoring).
- **Runs.** Taken from the index pages (the last 20% of the numerals) of five real books with back-of-book indexes: #7778, #40175, #35125, #58529 (Hobson-Jobson) and #24200.
- **Slips.** 3% off by one, 2% with a wrong digit, 2% dropped and 1% inserted.
- **Search.** Each run is planted in B3 or B1 part 2 and searched for in its whole book.

| Run copied | B3 | B1 part 2 |
|---|---|---|
| At the N2 minimum (31 / 20 numbers) | 0.70 (60 trials) | 0.62 (60) |
| 40 / 30 numbers | **1.00** (20) | **1.00** (20) |
| 60 / 40 numbers | **1.00** (20) | **1.00** (20) |

- Every planted run clears the score threshold by far: S_adj is at least 129 for B3 and 79 for B1 part 2, against x* = 18.6.
- Every miss is the N2 length rule: a slip at the end of a run that is exactly the minimum length shortens the alignment's span below it.

**Corpus pass.** It runs with H235 in one read of the local corpus (the same 69,637 books and copies as the numeral rescan), *queued after the follow-up pass* (`data/derived/numeral_scan/numeric_pass.sh`). Outputs: `h231_results.jsonl`, and `numeric-report` for the final threshold and flags.

**Results** (`h231_results`; `numeric_report.log`).
- **Coverage.** 64,403 books with at least 5 numerals, from the cache, scored by `gpu_pass h231` (§ Backends), so 128,806 tests.
- **Threshold.** Recomputed from the pass's own 128,806 nulls by the frozen rule: **x\* = 18.2** (largest null 9.7).
- **0 flags. No alignment meets N2:** the longest spans 11 B3 numbers, against the 31 required.
- **Best alignment.** S_adj = 19.4, B3[196:207] against the index of Tchaikovsky's *Life & Letters* (#45259): 8 of 11 numbers match. B3's rising run (115, 132, 160, 181, 203 … 299, 337, 351) meets an index's rising page numbers (115, 118, 132, 133, …).
  - Its S_adj exceeds every null because the shuffled-cipher null removes B3's rising runs. Those runs are the drift already described in M7, so this adds nothing new.
  - This kind of short local match is what N2 excludes.

**Status (claim type B-numeric):**
- runs of 40 or more cipher numbers copied in order from any book's numerals: **closed** (N4 power 1.00);
- runs at N2's minimum length (31 / 20): **evidence against** (0.62–0.70);
- coverage: the local Gutenberg copies plus 3,656 mirror books, one copy each.

## H235: keys with printed item numbers (scope addition)

**Rule tested.** Number n means the initial of item n: hymn n, numbered section or article n, or Roget's head n. There is no offset and no slip.

**Pre-registration** (2026-12-04 ~21:30, before any real scoring).

**Detector.** A line counts as a candidate item if it opens with an optional item prefix, then a number of 1–9999, then a delimiter.
- **Prefixes:** "#", "No.", "Hymn", "Psalm", "Section", "Sect.", "Art.", "Article" or "§".
- **Chaining:** each number must be the previous one + 1 (or + 2, + 3, allowing for a lost item), within 600 lines. Stanza and verse numbers form short chains, which are dropped.
- **Item run:** a chain of at least **300** items.

**Item initial, two rules:**
- `same_line`: the first letter after the number on its line;
- `first_text_line`: the first letter of the next line with at least 3 words, such as a hymn's first line after its number-and-meter line.

**Score and null.** The decode's mean quadgram log-probability (items missing from the run score as random letters), against 200 shuffles of the cipher, Gaussian p. A test needs at least 200 cipher numbers no larger than the run's top number.

**Threshold:** **p ≤ 0.01 / (number of item-run tests in the full pass)**. A sample shard held 5 runs in 738 books, which gives about 470 runs and 1,900 tests over the corpus, so p* ≈ 5 × 10⁻⁶ (z ≈ 4.4).

**Detector check.** The detector finds:
- *The Christian Hymn Book* (#46041, 1,324 hymns);
- *Book of Hymns* (#33180, 600);
- *Hymns for Christian Devotion* (#20476, 1,008);
- **Roget's Thesaurus** (#10681, 981 of its 1,000 heads).

It misses Watts's *Hymns and Spiritual Songs* (#13341), which numbers hymns within each of three books ("Hymn 1:12"), so no run reaches 300.

**Control.** A B2-plaintext or English message (B3's or B1 part 2's length) is keyed to the hymn or head numbers, with 10% of numbers replaced. The runs are re-detected in the whole book and the message scored.
- **Power 1.00 (80/80; z 11.9–23) on every key that can carry a message.**
- Under `same_line`, a hymnal's number lines hold only meter marks (L. M., C. M., S. M.: an alphabet of 7–8 letters), so no message can be keyed to them. Those streams are still scored, but cannot be the key. Roget's `same_line` heads use 25 letters.

**Zero-parameter case.** Roget's Thesaurus (#22 and #10681 in the corpus) is scored in the pass like every other run and reported separately.

The corpus pass shares the H231 read, queued after the follow-up. The M8.7 corpora get the detector in their phase 2.

**Dated note (2026-12-05 05:30, before any H235 result was looked at).** In M8.7, the same rule produced an artifact. Tissot's numbered sections start at 236, so 87% of B3's numbers landed on missing items, and random letters in that pattern scored the same. Two additions follow, and the original rule is unchanged:
- **Tag.** A test is tagged `mostly_missing` when more than half of the cipher's numbers fall on empty items.
- **Extra checks for a flag.** Every test with p ≤ 10⁻³ also gets:
  1. a **pattern-keeping null**: the same cipher order and the same empty items, with the present items refilled 500 times by random letters at the run's own frequencies;
  2. **held-out halves**: each half of the cipher against its own shuffles.
- **Flag rule now:** shuffle p ≤ p*, **and** pattern p ≤ p*, **and** both halves z ≥ 3.

**Results** (`h235_results`). 412 books hold 518 item runs (≥ 300 items): 2,072 tests, p\* = 4.8 × 10⁻⁶.
- **0 flags.**
- **24 tests passed the shuffle null alone. All fail the pre-registered checks:**
  - 23 are the Tissot pattern: runs that start late, mostly at 300–756 (*History of Architecture*, Bede, *Golden Bough* vols 4, 5 and 8, Nietzsche's *Will to Power*, Leonardo's *Notebooks*, Middleton, *Inquire Within* and others), or that have large gaps (*CIA World Factbook* 2009, from 1). There 54–97% of B3's numbers fall on missing items. The pattern-keeping null gives p = 0.002–0.46 (threshold 4.8 × 10⁻⁶), and in 22 of the 23 at least one held-out half falls below z = 3.
  - The 24th is *Der Hodscha Nasreddin* (#54690), whose same-line item initials are almost all v, s and b. Its decode, "sbvvsvvsvbvvv…", is no message (pattern-null p = 0.9998).
- **Roget's Thesaurus** (#22, #10681, both rules, both targets): z between −1.8 and 1.9.
- **Status:** **closed** for item-numbered works in the local Gutenberg copies whose runs the detector finds (power 1.00 on usable keys). **Not covered:** works numbered within sections (Watts's "Hymn 1:12") and runs shorter than 300 items.

## (d) Numerals counted as words

### Variant tokenizer and control

**`numeral_tokenize`** is v3 with the same markup cleaning, except that digit runs and "&" also count as words:
- examples: "1776", "4th", "1,000", "3:16", "1820-21", "&", "&c";
- both hyphen conventions: "1820-21" is one word or two;
- page anchors such as "[Pg 12]" are still removed by v3's cleaner;
- a numeral's letter is the initial of its leading digit's name ("1776" → *o*), "&" → *a*, and "&c" → *e*.

**Control** (`numeral_control`).
- **Key.** The Declaration with numerals inserted at random (years, "4th", "&", "&c", small numbers), buried as text after word ~50,000 of the Federalist.
- **Message.** B2's plaintext or English, encoded counting numerals as words. The numbers follow the target cipher's distribution; 0% or 10% are replaced at random.
- **Scan.** Both word streams were scanned over the whole host. Found = z ≥ 7.0 at the true start (the scan's own threshold).
- **Trials.** 10 per cell.

| Numerals per word | Numerals in span: B3 / B1 part 2 | v3 finds it: B3 / B1 part 2 | Numeral tokenizer finds it: B3 / B1 part 2 |
|---|---|---|---|
| 0 | 0 / 0 | 20/20 / 20/20 | 20/20 / 20/20 |
| 1/300 | 2.9 / 3.7 | 16/20 / 3/20 | **20/20 / 20/20** |
| 1/100 | 10.4 / 10.9 | 3/20 / 2/20 | **20/20 / 20/20** |
| 1/50 | 20.9 / 26.9 | 0/20 / 0/20 | **20/20 / 20/20** |

- **Reading the table.** Under v3, only the numbers before the first numeral in the span stay right: 67%, 44% and 24% of letters at the three densities, against 93% for the variant.
- **Power.** The variant's power at α = 0.01 (z ≥ 7.0) is **1.00 (120/120)** wherever numerals are present. v3 is blind from about 1 numeral per 100 words for B3, and already at 1 per 300 for B1 part 2, whose span is up to 2,906 words.

### Rescan design, run-time estimate and coverage

**Books.** Every book the main scan read from a local Hugging Face copy (69,637) is reread from the *same* copy. It is rescanned if some 3,000-word window holds at least 10 numerals or "&". Every book gets a record (`ok`, `sparse`, `too_short` or `error`), so the run can resume.

**Statistics.** These are `score_body`'s, on the numeral stream:
- quadgram z for B3, B1 part 2 and B1, and alphabet-walk z for B3, B1 part 2 and B1 part 1;
- with hyphenated words as two: quadgram and alphabet z for B3 and B1 part 2.

**Hits** are z ≥ 7.0, written to `hits.jsonl` with the number of numerals inside the key span.

**Estimate, measured before the run on 3 sample shards (1,063 books).**
- 74% qualify: manu 80%, pg-en 62%, sedthh 59%. The median book's densest 3,000-word window holds 35 numerals: chapter, verse and section numbers, dates and tables.
- Scanning costs 0.021 s per 1,000 words at 2 threads.
- Prediction: about 51,600 books, 22 CPU-hours of scanning plus 1 h of tokenizing, so **about 12 h wall time on 2 workers.**
- The live rate, with other jobs on the machine, is about 40 books per minute per worker. At 21:40, with other jobs sharing the machine, the measured rate was about 26 books per minute per worker. The workers' own estimates for the end were **16:00–20:30 on 2026-12-05**. Check with `numeral-status`.

**Coverage limits.**
- **Not local.** About 5,100 books (2,790 when the run started) were scanned only through the Gutenberg mirror. They have no local copy, so they are **not** rescanned (no web access here).
- **Poor copies.** 6,033 books (about 6,400 by the coordinator's count) exist locally only in sedthh, whose copies keep a 1,000-word key span intact only about 60% of the time (`results/copy_fidelity_*.json`). Power on those books is roughly 0.6 × the control's.
- **Below the criterion.** Books with fewer than 10 numerals in every 3,000-word window (about 26%) are recorded as `sparse` and not rescanned.
  - There, a B3-length span holds at most about 3 numerals, and v3 still finds B3 keys 16/20 times at 1 per 300.
  - The residual gap is **B1-part-2-length keys in books with roughly 5–9 numerals per 3,000 words**: about 15% of books, judging from the sample's quantiles. They can be picked up later from the `sparse` records, which keep each book's count.

### Follow-up pass at a lower cutoff (pre-registered 2026-12-04 20:22, before it scored anything)

The coordinator approved a second pass to close the B1-part-2 gap.

**What it covers.** Books that the main pass recorded as `sparse` but whose densest 3,000-word window holds **5–9** numerals (at least 1 per 600 words). By the main pass's first 1,578 books, that is 47% of the sparse books, so about 12% of all books. Books with 0–4 numerals in every window stay unscanned: there, a B1 part 2 span (at most 2,906 words) holds about 5 numerals at most, and a B3 span about 1.

**Same as the main pass:** the statistics (`score_body_numeral`), the threshold (**z ≥ 7.0**), the triage, and the source copy of each book.

**Separate outputs:**
- `data/derived/numeral_scan/results_followup.jsonl` and `hits_followup.jsonl`, rows marked `"pass": "followup_5to9"`;
- progress in `progress_fw0.json` and `progress_fw1.json`.

**Control.** `numeral_control` is rerun at this band's density (1 numeral per 500 words) before the follow-up workers start, and stored as `d_control_followup`.

**Queue, not parallel.** `data/derived/numeral_scan/followup.sh` (started 20:21) runs these steps in order:
1. waits until both main-pass workers report `finished`, and exits without starting if a STOP file appears;
2. runs the control;
3. runs 2 follow-up workers;
4. runs `numeral-triage` over both passes.

### Backends (2026-12-05)

The coordinator's session restart at 23:25 on 4 Dec killed the workers; they were resumed at 23:54 from book 9,423 with nothing lost. At 03:19 on 5 Dec, the GPU backend's numeral pass (M8.15, `data/derived/gpu_backend/passes/numeral/`) was merged in.
- **What it is.** It runs the same `score_body_numeral` statistics from the stream cache and is bit-identical to these workers: 0 mismatches on 7,580 books of this rescan (`results/gpu_backend.md`).
- **What was added.** **13,195 books** the CPU workers had not reached (the first record of each id; the GPU file repeats 9 ids), with their 41 hits, as rows marked `"backend": "gpu"` in `results.jsonl` / `hits.jsonl`. Rows without the field were scored by the CPU workers here, which now skip the merged books.
- **How the rest was finished.** The cache was complete at 04:51 on 5 Dec. At 04:52 the CPU workers were stopped through the STOP file (no book lost). `gpu_pass numeral` then ran from this session outside the sandbox (Metal), and a second merge at 05:19 added 38,788 books (6,477 GPU records from other copies of a book were skipped). **Final split of the main pass: 21,310 books on the CPU, 51,983 on the GPU. The follow-up pass (6,396) and H235 ran on the CPU. H231 ran by `gpu_pass h231` (CPU numba, cached numeral values).** `numeral-triage` reports the split (`by_backend`).
- **H231 backend.** H231 is scored by `beale.gpu_pass h231` from the cache's numeral values, not by a fresh corpus read. That pass calls this module's `h231_book` with the same per-book seed. For the five N4 control books, the cached numeral values are identical to `numeral_values` on the source text, so the frozen rule and the N4 control apply unchanged.
- **H235** stays on the CPU (`numeric-worker --no-h231`).

### Rescan results (final, 2026-12-05)

`numeral-triage` → `d_triage` in the JSON; `data/derived/numeral_scan/triage.log`.

| | Main pass (≥ 10 numerals in some 3,000-word window) | Follow-up (5–9) |
|---|---|---|
| Books recorded | 73,293 (54,630 scanned, 18,663 sparse) | 6,396 scanned |
| Scored on the CPU here | 21,310 (17,456 scanned) | 6,396 |
| Scored by the GPU backend (`"backend": "gpu"`) | 51,983 (37,174 scanned) | 0 |
| From each copy (scanned) | manu 31,100; pg-en 17,673; sedthh 3,696; mirror 2,161 | manu 3,030; pg-en 2,648; sedthh 718 |
| Hits, z ≥ 7.0 | 1,241 | 163 |

**Follow-up targets.** 6,396 of the 6,832 follow-up targets were rescanned. The other 436 are mirror books, which the follow-up workers, reading the Hugging Face shards, do not reach.

**Follow-up control** (`d_control_followup`, 1 numeral per 500 words): the numeral tokenizer finds the key **40 / 40** times. v3 finds it 50–90% of the time for B3 and 40–70% for B1 part 2.

**Triage under the acceptance rule.**
- **Hits.** 1,404 hits in 399 books.
  - 79 have no numeral in their key span, so they duplicate the main word scan's decodes and belong to its triage.
  - 1,288 are tagged `likely_artifact`: indexes, catalogs, glossaries and tables. Their decodes are runs of digit-name letters, and their decode IoC, index_like or cap_density values are tag-level.
- **The 37 untagged hits, all read by eye.** All fail A4 or the by-eye read (A3).

| Books | What the key span is | Verdict |
|---|---|---|
| #41868 (Kapodistrias), #34095 (Greek national loans), #32852 (Diakos) | Greek–Latin bibliographies and source lists, and Greek–Italian documents. Folded Greek letters ("x") lower the book's mean, which inflates z to 8–19. | fail A4 or A3 |
| #4100 (Sangharakshita) | a list of book titles | fail A4 |
| #11291 (Zujovic), #68402 (Hedin) | French and German bibliography or list of figures | fail A4 |
| #25716 (Ling Li Ji Guang), #61604 (Loti, Finnish/Tahitian), #51146 (Finnish), #30102 (Arapaho Gospel of Luke, English preface with verse numbers) | foreign or mixed text | not English; fail A3 by eye |
| #27895 (Aristotle, *Parva Naturalia*) | footnote apparatus | fail A4 |
| #48531 (*Sowdone of Babylone*) | glossary with line references | fail A4 |
| #55262 (James, *Psychology*), #71615 (Capes) | English prose, alphabet-walk z 7.3–7.7 for B1 part 2 (2–5 numerals in span) | the decodes show no alphabet run; at the main scan's noise tail; passed to M8.2's triage of alphabet hits |
| #57629 (Lucian, school edition) | English prose, quad z 7.04 | the decode is not English |

**Verdict.** No book in this coverage is a numeral-counting key for B3, B1 part 2 or B1, at power 1.00 for numeral densities of at least 1 per 500 words.

**Coverage, stated as the acceptance rule's part C requires.**
- **Copies.** One copy per book, the same one the main scan used.
- **Sedthh.** 4,414 rescanned books come from sedthh, whose copies keep a key span intact only about 60% of the time (the main scan read 6,033 books from sedthh; the coordinator counts about 6,400 sedthh-only books).
- **Mirror books.** Of the main scan's mirror-only books, the cache holds 3,656. Their main-pass records are included; their follow-up band is not.
- **Not rescanned.** Books with at most 4 numerals in every 3,000-word window (11,831 recorded as sparse) were left out. A key span there holds at most about 1 numeral for B3 or 5 for B1 part 2, which v3 plus slip refinement largely absorbs.

## Reproduce

```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules ocr-prep
(cd data/derived/reading_rules/ocr && for f in p??_x4.png; do tesseract $f ${f%.png} --psm 4 tsv; tesseract $f ${f%.png}_psm6 --psm 6 tsv; done)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules layout        # -> data/derived/reading_rules/pamphlet_layout.json
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules calibrate     # thresholds + controls (~16 min)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules score         # B3, B1 part 2, B1 (~5 min)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules numeral-control
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules numeral-sample
data/derived/numeral_scan/run.sh            # 2 workers (or `run.sh 1` for one); resumable; stop: touch data/derived/numeral_scan/STOP
.venv/bin/python -m beale.reading_rules numeral-status
.venv/bin/python -m beale.reading_rules numeral-triage
data/derived/numeral_scan/followup.sh       # queued: waits for the main rescan, then the 5-9 follow-up + triage
NUMBA_NUM_THREADS=1 .venv/bin/python -m beale.reading_rules h238          # H238 thresholds + controls
NUMBA_NUM_THREADS=1 .venv/bin/python -m beale.reading_rules h238-score    # H238 on the pamphlet
NUMBA_NUM_THREADS=1 .venv/bin/python -m beale.reading_rules h231-calibrate
NUMBA_NUM_THREADS=1 .venv/bin/python -m beale.reading_rules h235-calibrate
data/derived/numeral_scan/numeric_pass.sh   # queued: waits for the follow-up, then H235 (CPU) + gpu_pass h231
.venv/bin/python -m beale.gpu_pass numeral        # outside the sandbox (Metal): books the CPU rescan lacks
.venv/bin/python -m beale.reading_rules numeral-merge-gpu
data/derived/numeral_scan/after_gpu.sh      # follow-up, triage, H235, gpu_pass h231, numeric-report (as run on 5 Dec)
.venv/bin/python -m beale.reading_rules numeric-report
```

## Page 23 added (M8.21, 2026-12-05)

Code: `beale/reading_rules_p23.py`. Numbers: `results/reading_rules_p23.json`. Layout: `data/derived/reading_rules/pamphlet_layout_p23.json` (pp. 3–23; the original `pamphlet_layout.json` is unchanged). OCR: `data/derived/reading_rules/ocr_photo23/`.

### Pre-registration (written 2026-12-05 14:08, after the thresholds were computed and before B3 or B1 part 2 was scored on the new layout)

**Family.** The 18 layout rules of part (c) × {B3, B1 part 2 = `B1[206:]`}: **36 tests**, all of which run (≥ 200 numbers fit). B1 is not in this family. `B1[207:]` is reported outside the family, as before.

**Thresholds** (same rule as part (c), recomputed from the host only, never the key region):

| | Original (pp. 3–22, 54 tests) | **pp. 3–23 (36 tests)** |
|---|---|---|
| Region origins, all tests | 18,018 | **12,942** |
| Bonferroni z (α = 0.01 / origins) | 4.87 | 4.81 |
| Host tail fits (Gaussian / exponential) | 5.06 / 5.16 | 5.07 / 5.23 |
| **Burying z\*** | 5.5 (floor) | **5.5 (floor)** |
| **Shuffle p\*** (0.01 / tests) | 1.85 × 10⁻⁴ | **2.78 × 10⁻⁴** |

A flag needs z ≥ 5.5 **and** shuffled-cipher Gumbel p ≤ 2.78 × 10⁻⁴ at the region maximum.

**H238 on pp. 3–23.** Same three families and rules. The line streams grow from 796 to 826 letters; the sentence streams gain one sentence (the restored "All business communications …"). Test counts are unchanged, so p\* is unchanged: a 6.25 × 10⁻⁴ (16 tests), b 3.1 × 10⁻⁴ (32), c 0.0025 per name.

**Controls,** as in the original run and with the same seeds: messages planted in the pamphlet itself under each of the 36 tests (B2 plaintext or English, 0/10/20% of numbers replaced, and 10% with 1% or 5% of line breaks misread); the DoI control on the DoI's printed pages; burying and shuffled-cipher nulls.

### Page 23 recovered from the photo

- **Image.** The photo was corrected for perspective by a homography on the four corners of the printed frame, resampled to ×4 (3,600 px frame width), and cropped inside the frame lines and above Viemeister's typed note "Thus ends the pamphlet, copyright 1885 by J.B. Ward." The note is his addition and is not in the layout.
- **OCR.** tesseract 5.5 (psm 4, and psm 6 as a second reading), run from the shell inside `data/derived/reading_rules/ocr_photo23/`, as `reading_rules.py` requires.
- **Words from the text, breaks from the photo.** The OCR words were aligned to p. 23 of the corrected pamphlet text (`data/sources/beale_papers_text.json`, which now includes the restored sentence) with the same aligner as pp. 3–22. 296 of 301 text tokens align directly (mean similarity 0.996). The others are OCR misreadings ("nh aac" for "the multitude", a missed opening "I", "svdject"); each sits between aligned neighbors on its line. One OCR fix was needed before alignment: the line-end hyphen of "re-/sponsibility" was read as "re.". It was restored by a text-driven rule (the joined word is in the text).
- **30 printed lines**, 3 hyphenated line ends: "re-/sponsibility" (lines 8–9), "con-/tained." (17–18), "com-/munications" (27–28). The restored sentence is printed across lines 27–28.
- **Checks.** All 30 lines agree word for word with a by-eye reading of the photo, including the 3 split words (`validation.p23.eye_check`). psm 6 gives the same 30 lines, with 0 of 301 line-start flags different. **No line break on p. 23 is uncertain.**
- **pp. 3–22 re-aligned to the corrected text.** Their OCR (the 2011 scan) is unchanged. Every page keeps its line count. Exactly 11 lines change, one for each of the 11 word fixes on pp. 4–16 (for example p. 7 "the box and contents"; p. 12 "than the accomplishment").
- **New layout:** 927 printed lines (897 + 30), 826 with letters, 9,032 words, 41,837 letters.

### Controls (power at family-wise α = 0.01, the thresholds above)

**Planted in the pamphlet itself** (36 tests):

| Numbers replaced | 0% | 10% (headline) | 20% | 10% + 1% of breaks misread | 10% + 5% of breaks misread |
|---|---|---|---|---|---|
| Found at the true origin | 360/360 | **720/720** | 360/360 | 360/360 | 360/360 |

At 10% replaced, the weakest planted message scores z = 6.86 (median 14.5) and shuffled p ≤ 1.4 × 10⁻⁷. Every test's power is 1.00 in every design.

**DoI control** (unchanged layout, new thresholds): page-relative word counting 180/180 with no errors and **180/180** at 10% replaced. All 18 schemes: 539/540 and 521/540. Every miss is `line_final`, as before (the DoI has only 122 line-final letters).

### Results (B3, B1 part 2)

- **0 flags in 36 tests.** The best burying z is **4.40** (`line100_letter_k1`, B1 part 2; threshold 5.5). The smallest shuffled p is **0.023** (`page100_line_l0`, B1 part 2; threshold 2.78 × 10⁻⁴).
- **What page 23 changed.** 26 of the 36 cells are identical to the original run to within 0.01 in z. The others move by at most 0.85:
  - `line_initial` and `line_final` (more numbers now fit in the key, so their origins change): |z| ≤ 1.3;
  - `line10_word_w1(_hs)`, B1 part 2: 2.11 → 2.57 and 2.10 → 2.65;
  - `page100_word_w1(_hs)`, B3: −0.02 → 0.59;
  - `page100_line_l1`, B1 part 2: 0.89 → 1.43.
- **Incompatible on number values alone:** 7 of the 36 tests (`line100_letter_*` and `page100_line_*`) still leave more than 25% of the numbers on empty slots at every origin.
- **Boundary.** `B1[207:]` gives the same values to within 0.04 in z.

**Status of part (c): closed** (control power 1.00 at 10% errors, and with 5% of line breaks misread). **Coverage:** pp. 3–23 of the 1885 pamphlet; pp. 3–22 from the 2011 scan, p. 23 from the photo of Viemeister's 1997 facsimile; words from the corrected text; the 18 rules; B3 and B1 part 2.

### H238 on pp. 3–23

**Controls** (same design and seed as the original run):

| Control | Power |
|---|---|
| 12-letter acrostic | 0.38 |
| 18-letter acrostic | 0.23 |
| 24-letter acrostic | **0.54** |
| Whole stream is English (16 streams) | **1.00** (lowest z 3.9) |
| Names: Sherman, Risque | **1.00** each |
| Name: Hutter | **0.50** (2 of 4: in one trial the noise broke the planted name; in the other the control's 400-shuffle p floor of 0.0025 sits on the threshold, and one shuffled set held the name) |
| Name: Ward | 0.00 |

**Results.** 0 flags.
- Family a (windows, 16 tests): the best is p = 0.043, the same backwards 24-letter window of sentence initials as before.
- Family b (whole streams, 32 tests): the best is p = 0.072 (sentence initials of Morriss's statement, backwards).
- Family c: none of the four names occurs in any stream.

**Status of H238 (coverage pp. 3–23):**
- whole-stream messages: **closed**;
- Sherman and Risque: **closed**;
- Hutter: **evidence against** (0.50, from 4 trials);
- acrostics of about 24 letters: **evidence against** (0.54);
- 12–18-letter acrostics and Ward: **too weak to decide**.

The control samples are small (48 trials per acrostic length, 4 per name). The moves from the original run (24 letters 0.69 → 0.54; Hutter 1.00 → 0.50; Sherman 0.75 → 1.00) are within sampling noise, but the bands are stated as measured.

**Where this lands.** Adding the real page 23 changes nothing. Part (c) stays **closed**, now over pp. 3–23 for B3 and B1 part 2. H238 has no flag, and its bands are as listed above.

**Course corrections (dated note).** In the H238 control for whole streams, OCR-like noise once shortened the planted 31-letter stream of Morriss's sentence initials to 29 letters. That is below the 30-letter minimum, and the original code then crashed. The rerun scores such a control stream anyway (`h238_control.short_stream_guard`). The length rule still decides which real streams are tested. The first H238 control run, which stopped there, had shown only the acrostic powers; nothing real had been scored.

**Reproduce.**
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 ocr-prep
(cd data/derived/reading_rules/ocr_photo23 && tesseract p23_x4.png p23_x4 --psm 4 tsv && tesseract p23_x4.png p23_x4_psm6 --psm 6 tsv)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 layout       # -> pamphlet_layout_p23.json
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 calibrate    # thresholds + controls (~5 min)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 score
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 h238
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 h238-score
```
