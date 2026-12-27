Status: done (2026-12-07 09:38). tier to 1822: done, 0 candidate value(s); tier 1823-1885: done, 1 candidate value(s). Candidates are recorded in the Result section; none is a find before the acceptance rule. Thresholds and control power were frozen at 2026-12-06 04:19:57 (commit 63b81c2) before any real cipher was scored.

# M8.33 Bulk OCR books: Library of Congress (H248) and British Library (H249)

Code: `beale/m833_bulk_books.py` (runners `beale/m833_run.sh`, `beale/m833_chain.sh`). Numbers: `results/bulk_books.json`. Working files: `data/derived/bulk_books/` (`run.log`; stop a job after its current shard with `touch data/derived/bulk_books/STOP`; every step resumes when rerun).

## For the coordinator

**Size and time (step 0, no scoring).**
- The scan family is **66,358 books and 4.97 billion words**: every English book dated 1885 or earlier with at least 975 words, in both collections.
- Measured on 191 books (15.0 M words) with order-shuffled targets: 23,800 words per second per process for the standard scan (2 numba threads, one other heavy process running); the OCR matcher takes 4-5 ms per window.

| Pass (2 processes) | Tier to 1822 (7,932 books, 390 M words) | 1823-1885 (58,426 books, 4.58 billion words) |
|---|---|---|
| Standard scan (`score_body`, `score_letters`, both top-three refinements) | estimated 2.5 h; took 1 h 11 min | estimated 28.5 h; about 14 h at the measured pace |
| Strided OCR-matcher pass, B3 | stride 60: estimated 4 h; took 2 h 44 min | stride 300: estimated 10 h; about 6 h at the measured pace (stride 60 would be about 30-56 h) |

- The 1823-1885 tier was estimated at about 38.5 hours, under the brief's 72-hour limit, so the order is: tier to 1822 (standard, then strided), then 1823-1885 (standard on the Library of Congress, then the British Library, then the stride-300 pass).
- **GPU backend:** not needed to stay inside the limit. `results/gpu_backend.md` measures `score_body` at about 0.77 M words per second, roughly 16 times these two CPU processes, so it would cut the standard pass of 1823-1885 from about 28 hours to 2-3. The OCR matcher is not ported to it; porting that kernel is what would make a stride-60 pass of 1823-1885 affordable.
- The Library of Congress collection is mostly 20th-century: 87,611 of its 130,009 books are dated 1886 or later and are counted, not scanned. It has 136 data shards (the manifest's 137th row is the README).

**If the 1823-1885 pass is still running when you read this.** It was started 2026-12-06 09:03 as a resumable chain (about 20-27 hours at the measured pace); `beale/m833_finish.sh` waits for it, rebuilds this report and the JSON and commits them. To restart after a kill: `beale/m833_chain.sh "scan --tier t2 --coll loc" "scan --tier t2 --coll bl" scan-summary triage "scan-rz --cell rz300|hs|B3" scan-summary triage report results-json`, then `beale/m833_finish.sh`. Finished shards are skipped.

**What the OCR allows (measured before the freeze).**
- Neither collection gives an undisturbed key. A key numbered on a clean copy meets a word-count change every 50-170 words in these OCR texts (0.06-0.19 drift events per 10 words; per-word error 1.1-2.3%); at most 4% of 1,000-word windows are free of one.
- The brief's own statistics (z and the `drift_refine` gain) find a B3-shaped key 34% of the time (9-51% by stratum). That is the same picture M8.36 reported for Internet Archive OCR.
- Following the coordinator's note of 2026-12-06 (received before the freeze), M8.8's OCR-tolerant matcher was added as pre-registered statistics with their own nulls and controls, **alongside** the standard scan: on each book's top three starts everywhere (cheap), and as M8.8's strided scan for B3 at stride 60 in the tier to 1822 and at stride 300 in 1823-1885. With them a B3-shaped key is found **71%** of the time (50-81% by stratum).
- B1 part 2 and B1 whole stay too weak everywhere (8% and 1%): this workstream cannot say anything about them, whatever the scan returns.

## Question

Is any English book dated 1885 or earlier in the Library of Congress Selected Digitized Books (H248) or the British Library books (H249) the key to B3, B1 or B1 part 2 (`B1[206:]`), read as a word-count or letter-count book cipher? Both collections are uncorrected OCR, so the second question is how much such a scan can say at the OCR's measured error.

## Design

**Text.**
- Library of Congress: the plain OCR file. Lines of numerals only are dropped (as `period_units.ocr_running_text`), and so is any short standalone line (at most 8 words, a blank line before and after) whose letters repeat at least 4 times in the book at page-like spacing (median gap of 500 characters or more, so speaker labels in plays stay). A line-end hyphen, or the OCR's own soft-hyphen mark, before a lower-case letter is undone.
- British Library: a volume is its page rows in page order (a volume cut by a shard boundary is completed from the next shard). The page text has no line breaks, so the running head sits at the start of the page: a page's first 2-5 words are removed when the same words open at least max(4, 2% of the pages), with the page numbers around them; otherwise only a leading page number is. A hyphen followed by a space and a lower-case letter is a line-end hyphen and is undone. Words broken at a line end without a hyphen ("num ber") are rejoined when at least one half is not a word of the project's lexicon and the joined form is; on 14 aligned pairs this took the drift from 0.150 to 0.099 events per 10 words and left merges unchanged. The same rule does nothing for the Library of Congress text (0.066 to 0.066), which is left as it is.
- Both hyphen conventions are scanned (hyphenated word = one word, = two words), as the Gutenberg scan does. M8.7's third convention (line-end pieces as separate words) is not run.
- Tiers by the catalog's date: to 1822; 1823-1885. Later books are counted only. English = the catalog says English and at least 12% of tokens are common English function words.
- Strata: collection x tier x OCR-quality third. Quality is the British Library's own mean word confidence (`mean_wc_ocr`, averaged over a volume's non-empty pages), and for the Library of Congress the share of tokens of 3 or more letters found in a word list built from the project's clean corpus. The cut points were fixed from the inventory before any pair was measured.

**Statistics.** One cell is a statistic, a hyphen convention and a target. There are 23; the family is every scanned book x cell.
- `gutenberg_scan.score_body`: quadgram z (B3, B1, B1 to 1312, B1 part 2 with hyphenated = 1; B3 and B1 part 2 with hyphenated = 2) and alphabet-walk z (B3, B1 part 2, B1 part 1; B3 and B1 part 2).
- `letter_scan.score_letters`: quadgram z on the letter stream (B3, B1 part 2).
- Slip refinement on each book's top three raw starts for B3 and B1 part 2 under each convention, with two kernels:
  - `drift_refine` (offset changes at decade markers, 30 per slip), statistic = gain, texts of 20,000 words or more only (the open item from M8.26);
  - M8.8's OCR matcher (`newspapers.ocr_refine_batch`: the offset may change at any key position, 8 per change), statistic = z_ref, the refined and penalized score on the sliding scan's scale, texts of 5,000 words or more.
- M8.8's strided scan (`newspapers.issue_scan`, statistic rz) for B3 with hyphenated = 2 words: in every window of starts the best exact-count start is refined by the matcher, and its z_ref is standardized by the median and MAD of the book's own candidates. Stride 60 (M8.8's) in the tier to 1822, books of 10,000 words or more; stride 300 in 1823-1885, books of 31,000 words or more (at least 100 windows). The matcher absorbs a hyphen-convention difference as drift, so one convention is run.

**Null.** Order-shuffled copies of each target (same numbers, same length, no key can fit them; as `period_corpora null-family`):
- the z cells and the gain: a uniform random 2.4% of the family (1,602 books, 120 M words), per-start z pooled per cell;
- the top-three matcher: the same books, 6 shuffles per book and cell;
- the strided cells: 12% of the tier to 1822 (655,006 candidates) and 5% of 1823-1885 (715,003 candidates from books of 31,000 words or more).

**Thresholds.** Family-wise alpha 0.01, split equally over the 23 cells.
- z cells: `letter_scan._tail_fit` on the pooled per-start null: the larger of the Gaussian-tail and exponential-tail z at which the expected null exceedances over the family's starts for that cell equal the cell's alpha (the rule of `period_corpora`), and never below 7.0 (acceptance rule A1).
- gain cells: `drift_refine`'s recipe, an exponential tail above the null's 95th percentile, over K = 3 x the family's books of 20,000 words or more.
- matcher cells (top-three z_ref and strided rz): the larger of M8.8's recipe (generalized Pareto tail above the null's 99th percentile, bootstrap upper 95%) and an exponential tail above the quantile that leaves 500-750 null candidates. The Pareto value alone was not used: the strided null's own maximum (6.75 in 655,006 candidates, from one book) sits just under it (7.05) although the family is ten times the null.

**OCR error.** Works the project also holds clean are found with `edition_drift`'s matcher: author and title candidates against the Gutenberg scan's catalog (44,556 family books of 20,000 words or more tried; up to 400 books with candidates per stratum checked, 2,935 in all), the share of the book's 5-word sequences found in the candidate (at least 0.20), then a word alignment under both conventions. A pair is kept when at least 70% of the clean body's words lie in aligned runs and the body has 20,000 words. Up to 80 pairs per stratum, drawn at random, one per Gutenberg book. Strata left under 40 pairs got a second pass: further Gutenberg matches (up to 3 printings per text) and the hand-keyed Evans-TCP and ECCO-TCP texts as the clean copy. 776 pairs were aligned and 658 kept (582 with a Gutenberg copy, 76 with a TCP copy). Two measures per pair:
- `edition_drift.drift_stats`: places where the running word offset between the two copies changes, per 10 clean words. Edition differences count with the OCR errors: that is the drift a real key would meet.
- `newspapers_ocr.measure`'s counts on 30 sampled windows of 200 clean words: splits, merges, drops, insertions and words in runs per true word (r_total), and the wrong-first-letter rate g, over windows where the two copies are the same text.

**Controls.** A key is found when a cell reaches its threshold at a start whose decode is the planted message (at least 25% of letters equal; noise gives 6-10%).
- Natural, on every pair: a B3-, B1- or B1-part-2-shaped message of English prose is keyed on the **clean** copy at a random place and searched in the **OCR** copy. The encoder picks, for each letter, one of the key words starting with it, weighted like the target's own number distribution (bins of 25) with round numbers twice as likely, and puts 1% of the numbers off by one. Two trials per pair, target and encoder; the key's hyphen convention alternates. The strided pass is run on the same B3 plants (for the 1823-1885 pairs on a second set of two plants per pair, which replaces the first set's B3 trials there so that all routes are scored on the same plants).
- The same with M8.3's homophone rank weight exp(-0.17 r), reported beside it. That encoder concentrates the numbers in the first part of the key, where fewer drift events fall; the target-shaped encoder is the one used for the bands.
- Same-copy ceiling: the same plant searched in the clean copy it was numbered on.
- Letter-count key (one trial per pair and target, `letter_scan.encode_letters`) and an alphabet-walk plant (a third of adjacent letters repeat or step by one, as B1 part 1 does under the Declaration) for the letter and alphabet-walk cells.
- Synthetic, 40 per stratum and target: the clean copy of a random pair, a key planted in it, the whole book re-noised at the stratum's measured per-word rates, event mix and g (`newspapers.ocr_noise`), then searched with every route except the strided pass.

**Bands if nothing is found** (acceptance rule C and M8.8's rule): closed when power is at least 0.80, the stratum's r_total is at most 1.25% and it has at least 30 pairs; evidence against when power is 0.50-0.80, or at least 0.80 without those conditions; too weak to decide below 0.50. The power used is the lower of the natural (target-shaped encoder) and the synthetic control; for B3, where the strided passes run and only the natural control exercises them, the natural control alone.

**Scan.** `score_body` and `score_letters` on the real ciphers, plus the two refinements, one bulk shard at a time, then the strided pass, tier to 1822 first. A book is a candidate when any cell reaches its frozen threshold. Candidates get the triage tags and the held-out halves check (A2); none is a find before the whole acceptance rule.

## Inventory

| Collection | Tier | Books | Words | English | In the scan family (books / words) | Of those, 20,000+ words | Too short for B3 (975) / B1 to 1312 / B1 whole (2906) | Not English |
|---|---|---|---|---|---|---|---|---|
| Library of Congress | to 1822 | 2,340 | 142,254,256 | 2,321 | 2,317 / 140,597,701 | 1,522 | 4 / 13 / 65 | 19 |
| Library of Congress | 1823-1885 | 40,058 | 2,763,468,332 | 39,437 | 39,184 / 2,723,236,826 | 24,802 | 253 / 389 / 1,363 | 621 |
| Library of Congress | later or undated | 87,611 | about 4,507,427,888 (from characters) | not checked | counted, not scanned | | | |
| British Library | to 1822 | 6,206 | 283,608,984 | 5,746 | 5,615 / 249,025,669 | 2,628 | 131 / 245 / 719 | 460 |
| British Library | 1823-1885 | 27,197 | 2,780,396,642 | 19,336 | 19,242 / 1,855,938,284 | 15,604 | 94 / 159 / 537 | 7,861 |
| British Library | later or undated | 14,689 | about 1,161,490,572 (from characters) | not checked | counted, not scanned | | | |

| Stratum | Books | Words |
|---|---|---|
| British Library, to 1822, OCR quality lowest third | 1,871 | 63,748,023 |
| British Library, to 1822, OCR quality middle third | 1,872 | 74,672,885 |
| British Library, to 1822, OCR quality highest third | 1,872 | 110,604,761 |
| British Library, 1823-1885, OCR quality lowest third | 6,414 | 656,823,929 |
| British Library, 1823-1885, OCR quality middle third | 6,413 | 601,679,711 |
| British Library, 1823-1885, OCR quality highest third | 6,415 | 597,434,644 |
| Library of Congress, to 1822, OCR quality lowest third | 772 | 53,637,144 |
| Library of Congress, to 1822, OCR quality middle third | 770 | 41,470,878 |
| Library of Congress, to 1822, OCR quality highest third | 775 | 45,489,679 |
| Library of Congress, 1823-1885, OCR quality lowest third | 13,061 | 1,078,828,532 |
| Library of Congress, 1823-1885, OCR quality middle third | 12,984 | 863,254,397 |
| Library of Congress, 1823-1885, OCR quality highest third | 13,139 | 781,153,897 |

- Words are counted on the cleaned text (hyphenated word = one word). A British Library "book" is a volume rebuilt from its page rows.
- No book in either collection is undated. Dates are the catalogs': a few Library of Congress records in the tier to 1822 are plainly later books (a Dickens title, an Alger title).
- The British Library counts were taken before line-broken words were rejoined; the scanned text has about 1% fewer words. The "Result" section gives the words actually scanned.

## OCR error per stratum

| Stratum | Pairs (tried) | Clean words aligned | Drift events per 10 words, pooled (median pair) | 1,000-word windows with no event | Per-word error r_total (median pair) | split / merge / drop / insert / in runs | Wrong first letter g |
|---|---|---|---|---|---|---|---|
| British Library, to 1822, OCR quality all | 139 (all) | 9,584,140 | 0.147 (0.147) | 1% | 2.12% (1.97%) | 1.17% / 0.37% / 0.04% / 0.17% / 0.38% | 2.10% |
| British Library, to 1822, OCR quality lowest third | 34 (49) | 1,556,958 | 0.171 (0.161) | 0% | 2.34% (2.19%) | 1.32% / 0.54% / 0.02% / 0.18% / 0.27% | 3.24% |
| British Library, to 1822, OCR quality middle third | 50 (63) | 2,897,340 | 0.174 (0.157) | 0% | 2.15% (1.96%) | 1.29% / 0.37% / 0.04% / 0.15% / 0.30% | 2.75% |
| British Library, to 1822, OCR quality highest third | 55 (62) | 5,129,842 | 0.125 (0.118) | 1% | 1.94% (1.83%) | 0.94% / 0.25% / 0.04% / 0.18% / 0.51% | 0.77% |
| British Library, 1823-1885, OCR quality all | 200 (all) | 20,731,603 | 0.091 (0.082) | 1% | 1.37% (1.13%) | 0.65% / 0.16% / 0.05% / 0.17% / 0.35% | 0.44% |
| British Library, 1823-1885, OCR quality lowest third | 63 (80) | 7,117,021 | 0.087 (0.075) | 1% | 1.33% (1.09%) | 0.64% / 0.17% / 0.05% / 0.15% / 0.32% | 0.53% |
| British Library, 1823-1885, OCR quality middle third | 67 (80) | 6,849,926 | 0.095 (0.094) | 1% | 1.59% (1.28%) | 0.69% / 0.18% / 0.07% / 0.21% / 0.45% | 0.57% |
| British Library, 1823-1885, OCR quality highest third | 70 (80) | 6,764,656 | 0.090 (0.078) | 1% | 1.21% (1.02%) | 0.62% / 0.14% / 0.03% / 0.15% / 0.27% | 0.23% |
| Library of Congress, to 1822, OCR quality all | 103 (all) | 9,368,691 | 0.150 (0.128) | 1% | 1.83% (1.68%) | 0.96% / 0.31% / 0.05% / 0.17% / 0.34% | 1.21% |
| Library of Congress, to 1822, OCR quality lowest third (thin) | 27 (36) | 3,948,692 | 0.193 (0.193) | 1% | 2.22% (2.20%) | 1.33% / 0.40% / 0.02% / 0.19% / 0.29% | 3.26% |
| Library of Congress, to 1822, OCR quality middle third | 40 (45) | 2,637,766 | 0.142 (0.126) | 1% | 2.12% (1.85%) | 1.03% / 0.30% / 0.08% / 0.22% / 0.49% | 0.60% |
| Library of Congress, to 1822, OCR quality highest third | 36 (41) | 2,782,233 | 0.095 (0.078) | 2% | 1.23% (1.07%) | 0.60% / 0.26% / 0.03% / 0.11% / 0.21% | 0.39% |
| Library of Congress, 1823-1885, OCR quality all | 216 (all) | 22,556,967 | 0.074 (0.066) | 3% | 1.36% (0.97%) | 0.49% / 0.24% / 0.06% / 0.18% / 0.40% | 0.40% |
| Library of Congress, 1823-1885, OCR quality lowest third | 67 (80) | 7,392,657 | 0.097 (0.088) | 2% | 1.82% (1.61%) | 0.66% / 0.38% / 0.07% / 0.21% / 0.50% | 0.72% |
| Library of Congress, 1823-1885, OCR quality middle third | 74 (80) | 7,863,578 | 0.068 (0.066) | 3% | 1.26% (0.97%) | 0.43% / 0.22% / 0.06% / 0.17% / 0.38% | 0.31% |
| Library of Congress, 1823-1885, OCR quality highest third | 75 (80) | 7,300,732 | 0.058 (0.052) | 4% | 1.07% (0.78%) | 0.39% / 0.16% / 0.04% / 0.16% / 0.32% | 0.22% |

- r_total = splits + merges + single drops + single insertions + words in runs of 3 or more, per true word, on windows where both copies are the same text. Drift events also count edition differences.
- The pairs are found through shared 5-word sequences and kept at 70% aligned, so the worst OCR is under-represented: 118 of 776 aligned pairs were dropped. The rates for the lowest thirds are lower bounds and the powers there upper bounds.
- The Library of Congress stratum "to 1822, lowest third" has 27 pairs, under the 30 the brief asks for; it is marked thin and cannot close.

## Pre-registration (frozen 2026-12-06 04:19:57, before any real cipher was scored)

Frozen file: `data/derived/bulk_books/frozen.json` (thresholds, family sizes, null and tail fits, stratum cut points, rates, every control's power, the banding rule). The commit "M8.33: threshold and control power frozen before the real pass" carries it; `scan` and `scan-rz` refuse to run unless that file is committed and unchanged.

**Thresholds.**

| Cell (statistic; convention; target) | Family starts (or candidates K) | Null starts (or candidates) | Null maximum | Gaussian-tail z (or Pareto fit) | Exponential-tail value | **Threshold** |
|---|---|---|---|---|---|---|
| quadgram, word count; hyphenated = 1 word; B3 | 4,904,165,788 | 118,639,843 | 6.63 | 8.26 | 11.46 | **11.46** |
| quadgram, word count; hyphenated = 1 word; B1 whole | 4,778,017,973 | 115,595,382 | 6.51 | 8.33 | 11.32 | **11.32** |
| quadgram, word count; hyphenated = 1 word; B1_in_key | 4,882,647,313 | 118,119,994 | 6.57 | 8.30 | 11.13 | **11.13** |
| quadgram, word count; hyphenated = 1 word; B1 part 2 | 4,778,017,973 | 115,595,382 | 6.79 | 8.33 | 11.65 | **11.65** |
| quadgram, word count; hyphenated = 2 words; B3 | 4,933,647,169 | 119,287,190 | 6.75 | 8.19 | 11.09 | **11.09** |
| quadgram, word count; hyphenated = 2 words; B1 part 2 | 4,807,510,317 | 116,245,999 | 6.98 | 8.30 | 11.41 | **11.41** |
| alphabet walk, word count; hyphenated = 1 word; B3 | 4,904,165,788 | 118,262,768 | 6.02 | 7.95 | 8.90 | **8.90** |
| alphabet walk, word count; hyphenated = 1 word; B1 part 2 | 4,778,017,973 | 115,205,700 | 6.64 | 7.97 | 8.80 | **8.80** |
| alphabet walk, word count; hyphenated = 1 word; B1 part 1 | 4,826,236,442 | 116,364,463 | 6.16 | 8.31 | 9.35 | **9.35** |
| alphabet walk, word count; hyphenated = 2 words; B3 | 4,933,647,169 | 118,923,542 | 6.17 | 7.89 | 8.80 | **8.80** |
| alphabet walk, word count; hyphenated = 2 words; B1 part 2 | 4,807,510,317 | 115,871,160 | 6.41 | 8.14 | 9.20 | **9.20** |
| quadgram, letter count; letters; B3 | 22,452,942,565 | 543,162,256 | 6.36 | 8.01 | 9.74 | **9.74** |
| quadgram, letter count; letters; B1 part 2 | 22,324,805,267 | 540,068,794 | 6.16 | 7.37 | 8.09 | **8.09** |
| slip-refinement gain (top 3 starts); hyphenated = 1 word; B3 | K = 133,668 | 3,222 | 1.96 | | u 1.08, beta 0.199 | **4.37** |
| slip-refinement gain (top 3 starts); hyphenated = 1 word; B1 part 2 | K = 133,668 | 3,222 | 1.78 | | u 0.68, beta 0.214 | **4.22** |
| slip-refinement gain (top 3 starts); hyphenated = 2 words; B3 | K = 133,884 | 3,225 | 2.01 | | u 1.09, beta 0.176 | **4.01** |
| slip-refinement gain (top 3 starts); hyphenated = 2 words; B1 part 2 | K = 133,884 | 3,225 | 1.48 | | u 0.66, beta 0.197 | **3.91** |
| OCR-matcher z_ref (top 3 starts); hyphenated = 1 word; B3 | K = 366,939 | 53,046 | 8.55 | Pareto: xi -0.14, point 9.36, upper 95% 10.52 | 12.32 (above q99) | **12.32** |
| OCR-matcher z_ref (top 3 starts); hyphenated = 1 word; B1 part 2 | K = 366,939 | 53,046 | 9.02 | Pareto: xi -0.00, point 11.88, upper 95% 15.66 | 12.00 (above q99) | **15.66** |
| OCR-matcher z_ref (top 3 starts); hyphenated = 2 words; B3 | K = 366,939 | 53,046 | 8.55 | Pareto: xi -0.14, point 9.36, upper 95% 10.52 | 12.32 (above q99) | **12.32** |
| OCR-matcher z_ref (top 3 starts); hyphenated = 2 words; B1 part 2 | K = 366,939 | 53,046 | 9.02 | Pareto: xi -0.00, point 11.88, upper 95% 15.66 | 12.00 (above q99) | **15.66** |
| OCR-matcher strided scan, rz, stride 60 (tier to 1822); hyphenated = 2 words; B3 | K = 6,251,272 windows | 655,006 | 6.75 | Pareto: xi -0.12, point 6.50, upper 95% 7.05 | 9.41 (above q99.9) | **9.41** |
| OCR-matcher strided scan, rz, stride 300 (1823-1885); hyphenated = 2 words; B3 | K = 14,244,084 windows | 715,003 | 5.79 | Pareto: xi -0.13, point 6.25, upper 95% 6.74 | 9.72 (above q99.9) | **9.72** |

- Against the Gutenberg scan's z >= 7: the quadgram word cells need **z of 11.1-11.7** here, the letter cells 8.1-9.7 and the alphabet-walk cells 8.8-9.3. The family is not much larger than Gutenberg's (4.9 billion starts per cell); the difference is the tail. In OCR books the per-start z runs heavier than Gaussian from z = 4.5 up (77 times the Gaussian count at z = 6; null maximum 7.0 in 116 million starts), mostly from bilingual and tabular books, and the rule takes the exponential-tail value. The Gaussian-tail values would be 8.2-8.3.
- With thresholds that high the plain z cells find almost nothing under drift; the refinements and the strided pass carry the power.

**Power.**

Word-count keys, natural control (key numbered on the clean copy, searched in the OCR copy), target-shaped encoder. Power (Wilson 95% interval; found/trials).

| Stratum | r_total | B3: z and drift_refine gain only | B3: plus the OCR matcher on the top 3 starts | **B3: all routes** (with the strided pass in the tier to 1822) | B1 part 2: z and gain only | **B1 part 2: all routes** | **B1 whole** (z only) |
|---|---|---|---|---|---|---|---|
| British Library, to 1822, OCR quality all | 2.12% | 0.24 (0.19-0.29; 66/278) | 0.34 (0.29-0.40; 94/278) | 0.69 (0.64-0.75; 193/278) | 0.02 (0.01-0.05; 6/278) | 0.02 (0.01-0.05; 6/278) | 0.00 (0.00-0.01; 0/278) |
| British Library, to 1822, OCR quality lowest third | 2.34% | 0.25 (0.16-0.36; 17/68) | 0.34 (0.24-0.46; 23/68) | 0.74 (0.62-0.83; 50/68) | 0.01 (0.00-0.08; 1/68) | 0.01 (0.00-0.08; 1/68) | 0.00 (0.00-0.05; 0/68) |
| British Library, to 1822, OCR quality middle third | 2.15% | 0.21 (0.14-0.30; 21/100) | 0.34 (0.25-0.44; 34/100) | 0.70 (0.60-0.78; 70/100) | 0.03 (0.01-0.08; 3/100) | 0.03 (0.01-0.08; 3/100) | 0.00 (0.00-0.04; 0/100) |
| British Library, to 1822, OCR quality highest third | 1.94% | 0.25 (0.18-0.34; 28/110) | 0.34 (0.25-0.43; 37/110) | 0.66 (0.57-0.75; 73/110) | 0.02 (0.01-0.06; 2/110) | 0.02 (0.01-0.06; 2/110) | 0.00 (0.00-0.03; 0/110) |
| British Library, 1823-1885, OCR quality all | 1.37% | 0.35 (0.31-0.40; 142/400) | 0.51 (0.46-0.56; 204/400) | 0.73 (0.68-0.77; 291/400) | 0.07 (0.05-0.11; 30/400) | 0.07 (0.05-0.11; 30/400) | 0.01 (0.00-0.02; 3/400) |
| British Library, 1823-1885, OCR quality lowest third | 1.33% | 0.37 (0.29-0.45; 46/126) | 0.51 (0.42-0.59; 64/126) | 0.75 (0.66-0.81; 94/126) | 0.10 (0.06-0.16; 12/126) | 0.10 (0.06-0.16; 12/126) | 0.01 (0.00-0.04; 1/126) |
| British Library, 1823-1885, OCR quality middle third | 1.59% | 0.30 (0.23-0.38; 40/134) | 0.45 (0.37-0.53; 60/134) | 0.63 (0.55-0.71; 85/134) | 0.04 (0.02-0.09; 6/134) | 0.04 (0.02-0.09; 6/134) | 0.01 (0.00-0.04; 1/134) |
| British Library, 1823-1885, OCR quality highest third | 1.21% | 0.40 (0.32-0.48; 56/140) | 0.57 (0.49-0.65; 80/140) | 0.80 (0.73-0.86; 112/140) | 0.09 (0.05-0.14; 12/140) | 0.09 (0.05-0.14; 12/140) | 0.01 (0.00-0.04; 1/140) |
| Library of Congress, to 1822, OCR quality all | 1.83% | 0.25 (0.19-0.31; 51/206) | 0.41 (0.34-0.48; 84/206) | 0.70 (0.64-0.76; 145/206) | 0.03 (0.02-0.07; 7/206) | 0.03 (0.02-0.07; 7/206) | 0.00 (0.00-0.03; 1/206) |
| Library of Congress, to 1822, OCR quality lowest third | 2.22% | 0.09 (0.04-0.20; 5/54) | 0.17 (0.09-0.29; 9/54) | 0.50 (0.37-0.63; 27/54) | 0.04 (0.01-0.13; 2/54) | 0.04 (0.01-0.13; 2/54) | 0.00 (0.00-0.07; 0/54) |
| Library of Congress, to 1822, OCR quality middle third | 2.12% | 0.25 (0.17-0.35; 20/80) | 0.45 (0.35-0.56; 36/80) | 0.75 (0.65-0.83; 60/80) | 0.03 (0.01-0.09; 2/80) | 0.03 (0.01-0.09; 2/80) | 0.00 (0.00-0.05; 0/80) |
| Library of Congress, to 1822, OCR quality highest third | 1.23% | 0.36 (0.26-0.48; 26/72) | 0.54 (0.43-0.65; 39/72) | 0.81 (0.70-0.88; 58/72) | 0.04 (0.01-0.12; 3/72) | 0.04 (0.01-0.12; 3/72) | 0.01 (0.00-0.07; 1/72) |
| Library of Congress, 1823-1885, OCR quality all | 1.36% | 0.43 (0.38-0.48; 186/432) | 0.62 (0.57-0.66; 266/432) | 0.71 (0.67-0.75; 307/432) | 0.13 (0.10-0.16; 56/432) | 0.13 (0.10-0.16; 56/432) | 0.03 (0.02-0.05; 12/432) |
| Library of Congress, 1823-1885, OCR quality lowest third | 1.82% | 0.33 (0.25-0.41; 44/134) | 0.47 (0.39-0.55; 63/134) | 0.54 (0.46-0.63; 73/134) | 0.04 (0.02-0.09; 6/134) | 0.04 (0.02-0.09; 6/134) | 0.01 (0.00-0.04; 1/134) |
| Library of Congress, 1823-1885, OCR quality middle third | 1.26% | 0.44 (0.36-0.52; 65/148) | 0.66 (0.58-0.73; 97/148) | 0.76 (0.68-0.82; 112/148) | 0.16 (0.11-0.22; 23/148) | 0.16 (0.11-0.22; 23/148) | 0.03 (0.01-0.07; 4/148) |
| Library of Congress, 1823-1885, OCR quality highest third | 1.07% | 0.51 (0.43-0.59; 77/150) | 0.71 (0.63-0.77; 106/150) | 0.81 (0.74-0.87; 122/150) | 0.18 (0.13-0.25; 27/150) | 0.18 (0.13-0.25; 27/150) | 0.05 (0.02-0.09; 7/150) |
| All strata | - | 0.34 (0.31-0.36; 445/1316) | 0.49 (0.47-0.52; 648/1316) | 0.71 (0.69-0.74; 936/1316) | 0.08 (0.06-0.09; 99/1316) | 0.08 (0.06-0.09; 99/1316) | 0.01 (0.01-0.02; 16/1316) |

Other controls.

| Stratum | Synthetic (re-noised clean text; no strided pass): B3 / B1 part 2 / B1 whole | Natural, M8.3 rank-weight encoder: B3 / B1 part 2 / B1 whole | Same copy (no OCR): B3 / B1 part 2 | Letter-count key: B3 / B1 part 2 | Alphabet walk: B3 / B1 part 1 |
|---|---|---|---|---|---|
| British Library, to 1822, OCR quality all | 0.36 (0.28-0.45; 43/120) / 0.00 (0.00-0.03; 0/120) / 0.00 (0.00-0.03; 0/120) | 0.36 (0.31-0.42; 100/278) / 0.09 (0.06-0.13; 25/278) / 0.00 (0.00-0.02; 1/278) | 0.99 (0.96-0.99; 274/278) / 0.96 (0.94-0.98; 268/278) | 0.45 (0.37-0.53; 62/139) / 0.27 (0.21-0.35; 38/139) | 0.04 (0.02-0.08; 5/139) / 0.00 (0.00-0.03; 0/139) |
| British Library, to 1822, OCR quality lowest third | 0.25 (0.14-0.40; 10/40) / 0.00 (0.00-0.09; 0/40) / 0.00 (0.00-0.09; 0/40) | 0.40 (0.29-0.52; 27/68) / 0.07 (0.03-0.16; 5/68) / 0.00 (0.00-0.05; 0/68) | 0.97 (0.90-0.99; 66/68) / 0.96 (0.88-0.98; 65/68) | 0.24 (0.12-0.40; 8/34) / 0.09 (0.03-0.23; 3/34) | 0.03 (0.01-0.15; 1/34) / 0.00 (0.00-0.10; 0/34) |
| British Library, to 1822, OCR quality middle third | 0.38 (0.24-0.53; 15/40) / 0.00 (0.00-0.09; 0/40) / 0.00 (0.00-0.09; 0/40) | 0.31 (0.23-0.41; 31/100) / 0.12 (0.07-0.20; 12/100) / 0.00 (0.00-0.04; 0/100) | 1.00 (0.96-1.00; 100/100) / 0.97 (0.92-0.99; 97/100) | 0.48 (0.35-0.61; 24/50) / 0.26 (0.16-0.40; 13/50) | 0.04 (0.01-0.13; 2/50) / 0.00 (0.00-0.07; 0/50) |
| British Library, to 1822, OCR quality highest third | 0.45 (0.31-0.60; 18/40) / 0.00 (0.00-0.09; 0/40) / 0.00 (0.00-0.09; 0/40) | 0.38 (0.30-0.48; 42/110) / 0.07 (0.04-0.14; 8/110) / 0.01 (0.00-0.05; 1/110) | 0.98 (0.94-0.99; 108/110) / 0.96 (0.91-0.99; 106/110) | 0.55 (0.42-0.67; 30/55) / 0.40 (0.28-0.53; 22/55) | 0.04 (0.01-0.12; 2/55) / 0.00 (0.00-0.07; 0/55) |
| British Library, 1823-1885, OCR quality all | 0.48 (0.40-0.57; 58/120) / 0.01 (0.00-0.05; 1/120) / 0.00 (0.00-0.03; 0/120) | 0.57 (0.52-0.62; 228/400) / 0.16 (0.13-0.20; 65/400) / 0.04 (0.02-0.06; 15/400) | 0.99 (0.97-1.00; 396/400) / 0.99 (0.97-1.00; 396/400) | 0.57 (0.51-0.64; 115/200) / 0.34 (0.27-0.40; 67/200) | 0.09 (0.06-0.14; 18/200) / 0.00 (0.00-0.02; 0/200) |
| British Library, 1823-1885, OCR quality lowest third | 0.50 (0.35-0.65; 20/40) / 0.00 (0.00-0.09; 0/40) / 0.00 (0.00-0.09; 0/40) | 0.54 (0.45-0.62; 68/126) / 0.21 (0.15-0.29; 27/126) / 0.06 (0.03-0.11; 7/126) | 0.99 (0.96-1.00; 125/126) / 0.98 (0.94-1.00; 124/126) | 0.46 (0.34-0.58; 29/63) / 0.29 (0.19-0.41; 18/63) | 0.10 (0.04-0.19; 6/63) / 0.00 (0.00-0.06; 0/63) |
| British Library, 1823-1885, OCR quality middle third | 0.45 (0.31-0.60; 18/40) / 0.00 (0.00-0.09; 0/40) / 0.00 (0.00-0.09; 0/40) | 0.52 (0.44-0.61; 70/134) / 0.09 (0.05-0.15; 12/134) / 0.03 (0.01-0.07; 4/134) | 0.99 (0.95-1.00; 132/134) / 0.99 (0.95-1.00; 132/134) | 0.54 (0.42-0.65; 36/67) / 0.30 (0.20-0.42; 20/67) | 0.06 (0.02-0.14; 4/67) / 0.00 (0.00-0.05; 0/67) |
| British Library, 1823-1885, OCR quality highest third | 0.50 (0.35-0.65; 20/40) / 0.03 (0.00-0.13; 1/40) / 0.00 (0.00-0.09; 0/40) | 0.64 (0.56-0.72; 90/140) / 0.19 (0.13-0.26; 26/140) / 0.03 (0.01-0.07; 4/140) | 0.99 (0.96-1.00; 139/140) / 1.00 (0.97-1.00; 140/140) | 0.71 (0.60-0.81; 50/70) / 0.41 (0.31-0.53; 29/70) | 0.11 (0.06-0.21; 8/70) / 0.00 (0.00-0.05; 0/70) |
| Library of Congress, to 1822, OCR quality all | 0.42 (0.33-0.51; 50/120) / 0.02 (0.00-0.06; 2/120) / 0.00 (0.00-0.03; 0/120) | 0.46 (0.39-0.52; 94/206) / 0.15 (0.11-0.21; 31/206) / 0.02 (0.01-0.06; 5/206) | 0.98 (0.94-0.99; 201/206) / 0.97 (0.94-0.99; 200/206) | 0.43 (0.34-0.52; 44/103) / 0.18 (0.12-0.27; 19/103) | 0.07 (0.03-0.13; 7/103) / 0.00 (0.00-0.04; 0/103) |
| Library of Congress, to 1822, OCR quality lowest third | 0.33 (0.20-0.48; 13/40) / 0.00 (0.00-0.09; 0/40) / 0.00 (0.00-0.09; 0/40) | 0.35 (0.24-0.49; 19/54) / 0.09 (0.04-0.20; 5/54) / 0.00 (0.00-0.07; 0/54) | 0.94 (0.85-0.98; 51/54) / 0.93 (0.82-0.97; 50/54) | 0.30 (0.16-0.48; 8/27) / 0.04 (0.01-0.18; 1/27) | 0.04 (0.01-0.18; 1/27) / 0.00 (0.00-0.12; 0/27) |
| Library of Congress, to 1822, OCR quality middle third | 0.35 (0.22-0.50; 14/40) / 0.00 (0.00-0.09; 0/40) / 0.00 (0.00-0.09; 0/40) | 0.42 (0.32-0.53; 34/80) / 0.09 (0.04-0.17; 7/80) / 0.01 (0.00-0.07; 1/80) | 0.97 (0.91-0.99; 78/80) / 0.97 (0.91-0.99; 78/80) | 0.33 (0.20-0.48; 13/40) / 0.23 (0.12-0.38; 9/40) | 0.03 (0.00-0.13; 1/40) / 0.00 (0.00-0.09; 0/40) |
| Library of Congress, to 1822, OCR quality highest third | 0.57 (0.42-0.71; 23/40) / 0.05 (0.01-0.17; 2/40) / 0.00 (0.00-0.09; 0/40) | 0.57 (0.45-0.68; 41/72) / 0.26 (0.18-0.38; 19/72) / 0.06 (0.02-0.13; 4/72) | 1.00 (0.95-1.00; 72/72) / 1.00 (0.95-1.00; 72/72) | 0.64 (0.48-0.78; 23/36) / 0.25 (0.14-0.41; 9/36) | 0.14 (0.06-0.29; 5/36) / 0.00 (0.00-0.10; 0/36) |
| Library of Congress, 1823-1885, OCR quality all | 0.46 (0.37-0.55; 55/120) / 0.07 (0.03-0.13; 8/120) / 0.00 (0.00-0.03; 0/120) | 0.62 (0.57-0.66; 266/432) / 0.21 (0.17-0.25; 90/432) / 0.08 (0.06-0.11; 34/432) | 0.98 (0.96-0.99; 424/432) / 0.97 (0.95-0.98; 419/432) | 0.68 (0.61-0.73; 146/216) / 0.42 (0.35-0.48; 90/216) | 0.18 (0.13-0.24; 39/216) / 0.00 (0.00-0.02; 0/216) |
| Library of Congress, 1823-1885, OCR quality lowest third | 0.40 (0.26-0.55; 16/40) / 0.03 (0.00-0.13; 1/40) / 0.00 (0.00-0.09; 0/40) | 0.49 (0.41-0.58; 66/134) / 0.17 (0.12-0.24; 23/134) / 0.02 (0.01-0.06; 3/134) | 0.96 (0.92-0.98; 129/134) / 0.94 (0.89-0.97; 126/134) | 0.51 (0.39-0.62; 34/67) / 0.28 (0.19-0.40; 19/67) | 0.10 (0.05-0.20; 7/67) / 0.00 (0.00-0.05; 0/67) |
| Library of Congress, 1823-1885, OCR quality middle third | 0.50 (0.35-0.65; 20/40) / 0.07 (0.03-0.20; 3/40) / 0.00 (0.00-0.09; 0/40) | 0.62 (0.54-0.70; 92/148) / 0.18 (0.12-0.24; 26/148) / 0.08 (0.05-0.14; 12/148) | 0.99 (0.95-1.00; 146/148) / 0.98 (0.94-0.99; 145/148) | 0.72 (0.60-0.81; 53/74) / 0.47 (0.36-0.59; 35/74) | 0.20 (0.13-0.31; 15/74) / 0.00 (0.00-0.05; 0/74) |
| Library of Congress, 1823-1885, OCR quality highest third | 0.47 (0.33-0.63; 19/40) / 0.10 (0.04-0.23; 4/40) / 0.00 (0.00-0.09; 0/40) | 0.72 (0.64-0.79; 108/150) / 0.27 (0.21-0.35; 41/150) / 0.13 (0.08-0.19; 19/150) | 0.99 (0.96-1.00; 149/150) / 0.99 (0.95-1.00; 148/150) | 0.79 (0.68-0.86; 59/75) / 0.48 (0.37-0.59; 36/75) | 0.23 (0.15-0.33; 17/75) / 0.00 (0.00-0.05; 0/75) |
| All strata | 0.43 (0.39-0.47; 206/480) / 0.02 (0.01-0.04; 11/480) / 0.00 (0.00-0.01; 0/480) | 0.52 (0.50-0.55; 688/1316) / 0.16 (0.14-0.18; 211/1316) / 0.04 (0.03-0.05; 55/1316) | 0.98 (0.98-0.99; 1295/1316) / 0.97 (0.96-0.98; 1283/1316) | 0.56 (0.52-0.60; 367/658) / 0.33 (0.29-0.36; 214/658) | 0.10 (0.08-0.13; 69/658) / 0.00 (0.00-0.01; 0/658) |

Reading the tables:
- **B3.** The brief's statistics alone: 0.34. With the matcher on the top three starts: 0.49. With the strided pass: 0.71 (0.69-0.74). The same plants searched in the clean copy are found 98% of the time, so the loss is the OCR and edition drift, not the thresholds.
- **B1 part 2**: 0.08. **B1 whole**: 0.01 (it has no refinement). Too weak everywhere.
- **Letter-count keys** survive OCR better than word-count keys do at the brief's statistics (word boundaries do not move a letter count): 0.56 for B3 and 0.33 for B1 part 2.
- **Alphabet-walk plants** (the construction-source statistic): 0.10 for a B3-length walk, 0 for a B1-part-1-length one. Too weak.
- The synthetic control (independent per-word noise at the measured rates, no strided pass) agrees with the natural control without the strided pass for B3 (0.43 against 0.49).

**Bands if no candidate reaches a threshold.**

| Stratum | Pairs | r_total | B3: power used, band | B1 whole: power used, band | B1 part 2: power used, band |
|---|---|---|---|---|---|
| British Library, to 1822, OCR quality lowest third | 34 | 2.34% | 0.74, **evidence against** | 0.00, **too weak to decide** | 0.00, **too weak to decide** |
| British Library, to 1822, OCR quality middle third | 50 | 2.15% | 0.70, **evidence against** | 0.00, **too weak to decide** | 0.00, **too weak to decide** |
| British Library, to 1822, OCR quality highest third | 55 | 1.94% | 0.66, **evidence against** | 0.00, **too weak to decide** | 0.00, **too weak to decide** |
| British Library, 1823-1885, OCR quality lowest third | 63 | 1.33% | 0.75, **evidence against** | 0.00, **too weak to decide** | 0.00, **too weak to decide** |
| British Library, 1823-1885, OCR quality middle third | 67 | 1.59% | 0.63, **evidence against** | 0.00, **too weak to decide** | 0.00, **too weak to decide** |
| British Library, 1823-1885, OCR quality highest third | 70 | 1.21% | 0.80, **closed** | 0.00, **too weak to decide** | 0.03, **too weak to decide** |
| Library of Congress, to 1822, OCR quality lowest third | 27 | 2.22% | 0.50, **evidence against** | 0.00, **too weak to decide** | 0.00, **too weak to decide** |
| Library of Congress, to 1822, OCR quality middle third | 40 | 2.12% | 0.75, **evidence against** | 0.00, **too weak to decide** | 0.00, **too weak to decide** |
| Library of Congress, to 1822, OCR quality highest third | 36 | 1.23% | 0.81, **closed** | 0.00, **too weak to decide** | 0.04, **too weak to decide** |
| Library of Congress, 1823-1885, OCR quality lowest third | 67 | 1.82% | 0.54, **evidence against** | 0.00, **too weak to decide** | 0.03, **too weak to decide** |
| Library of Congress, 1823-1885, OCR quality middle third | 74 | 1.26% | 0.76, **evidence against** | 0.00, **too weak to decide** | 0.07, **too weak to decide** |
| Library of Congress, 1823-1885, OCR quality highest third | 75 | 1.07% | 0.81, **closed** | 0.00, **too weak to decide** | 0.10, **too weak to decide** |

- The three "closed" cells stand at 0.80-0.81 with intervals reaching down to 0.70-0.74: they are at the edge of the rule, and the British Library one is exactly 112 of 140.
- These bands are for word-count keys. Letter-count keys are "evidence against" at best (0.51-0.79 for B3 in seven strata) and are listed in the power table only.

## Result

**Tier to 1822 (both collections): no candidate.** Done 2026-12-06 08:18.
- Standard scan: 7,932 books, 387,955,229 words, all 76 shards, no errors. No cell reached its threshold. The largest quadgram z is 6.89 (threshold 11.46), the largest alphabet-walk z 7.94 (8.80), the largest letter-count z 6.01 (9.74), the largest `drift_refine` gain 2.28 (4.01) and the largest top-three matcher z_ref 8.49 (12.32).
- Strided OCR-matcher pass for B3 (stride 60, hyphenated = 2 words, the one convention frozen for it): 5,663 books of 10,000 words or more (3 of the 5,666 fell under that length once rejoined), 378,749,155 words, 6,223,365 windows. The largest rz is 6.44 against 9.41; the null's own maximum was 6.75.
- Nothing crossed a threshold, so the triage list (`triage.json`) is empty and there was no held-out halves check to run.
- The best decodes below are noise from verse and tabular books ("sssstssss..."), as the null's top values were.

**Bands, tier to 1822** (frozen rule; word-count keys):

| Stratum | B3 | B1 whole | B1 part 2 |
|---|---|---|---|
| British Library, lowest / middle / highest third of OCR quality | evidence against (power 0.74 / 0.70 / 0.66) | too weak to decide | too weak to decide |
| Library of Congress, lowest third (thin: 27 pairs) | evidence against (0.50) | too weak to decide | too weak to decide |
| Library of Congress, middle third | evidence against (0.75) | too weak to decide | too weak to decide |
| Library of Congress, highest third | **closed** (0.81, interval 0.70-0.88; r_total 1.23%) | too weak to decide | too weak to decide |

- Coverage of that closure: 775 Library of Congress books (45.5 M words) dated 1822 or earlier in the best third of OCR quality, read as a word-count key for B3 with either hyphen convention, the key numbered on a copy that differs from this OCR text by the measured drift. It rests on a power at the edge of the rule.
- Actual wall time on 2 processes: standard scan 71 minutes (twice as fast as estimated: the estimate was taken with other jobs competing), strided pass 2 h 44 min.

**Tier 1823-1885: 1 candidate value(s) at or above a frozen threshold in 1 book(s). None is a find: each is recorded with its decode and the held-out halves check (A2), and needs the whole acceptance rule (A1-A7).**

- Standard scan: 113 of 113 shards; 58,426 books, 4,569,106,012 words; 0 errors. Value nearest its threshold, by statistic: quadgram z 10.45 (threshold 11.32), alphabet-walk z 8.42 (threshold 8.90), letter-count z 6.86 (threshold 8.09), `drift_refine` gain 2.80 (threshold 4.22), top-three matcher z_ref 12.88 (threshold 12.32).
- Strided OCR-matcher pass for B3 (stride 300, hyphenated = 2 words): 113 of 113 shards; 35,158 books, 4,292,121,192 words, 14,210,449 windows; largest rz 7.09 against 9.72.

| Cell | Value (threshold) | Book (year) | Stratum | Tags | Held-out halves z (A2) | Decode (first 60 letters) |
|---|---|---|---|---|---|---|
| OCR-matcher z_ref (top 3 starts); hyphenated = 1 word; B3 | 12.88 (12.32) | Schrevelius' lexicon, in Greek and English, for th (1853; schreveliuslexic00schr) | Library of Congress, 1823-1885, OCR quality lowest third | - | -0.2, -2.2 (fail) | `elbeenwtsedtamsaatehiieapeosaerawwteaihmesmetcamatrinetheswi` |

Bands for this tier are withheld until the candidates above are resolved.

**Scan tables** (rebuilt from the files on disk each time this report is assembled; the "best" rows are the largest values, all below their thresholds unless listed as candidates above).

**Tier to 1822**: 76 of 76 shards done; 7,932 books, 387,955,229 words scanned (family: 7,932 books, 389,623,370 words); 0 candidates at or above a frozen threshold.

| Stratum | Books scanned | Words | Too short / errors |
|---|---|---|---|
| British Library, to 1822, OCR quality lowest third | 1,871 | 63,418,559 | 0 / 0 |
| British Library, to 1822, OCR quality middle third | 1,872 | 74,195,012 | 0 / 0 |
| British Library, to 1822, OCR quality highest third | 1,872 | 109,743,957 | 0 / 0 |
| Library of Congress, to 1822, OCR quality lowest third | 772 | 53,637,144 | 0 / 0 |
| Library of Congress, to 1822, OCR quality middle third | 770 | 41,470,878 | 0 / 0 |
| Library of Congress, to 1822, OCR quality highest third | 775 | 45,489,679 | 0 / 0 |

| Cell | Threshold | Best value | Book (year) | Decode at the best start (first 60 letters) |
|---|---|---|---|---|
| quadgram, word count; hyphenated = 1 word; B3 | 11.46 | 6.89 | A Poetical Version of the Four Gospels. By Ralph D (1801; 000333512_0) | `attstsmkttasmoodooombtottstosetscssoettsstotstahetcosottatoo` |
| quadgram, word count; hyphenated = 1 word; B1 whole | 11.32 | 6.62 | A Poetical Version of the Four Gospels. By Ralph D (1801; 000333512_0) | `sttemossaotsoossocstoosssistbosstmotmaltbfstsocsostnttseasam` |
| quadgram, word count; hyphenated = 1 word; B1_in_key | 11.13 | 6.65 | The poetical works of Robert Burns : including the (1817; poeticalwork00burn) | `tntsysssstisissdlassdssatstwspgsrcsassitesanssasasssooststda` |
| quadgram, word count; hyphenated = 1 word; B1 part 2 | 11.65 | 5.72 | Elegant extracts... (1805; elegantextracts00knox) | `atofdjimrhoamitfsvaoirsoaisoaiionrateaianaidcucadsfaogedsoat` |
| quadgram, word count; hyphenated = 2 words; B3 | 11.09 | 6.40 | An essay on the disease called yellow fever : with (1821; essayondiseaseca00banc) | `ttotetostaathotwtwforiootttttotattttofttotoaatototootottttto` |
| quadgram, word count; hyphenated = 2 words; B1 part 2 | 11.41 | 6.01 | The Whole Workes of Samuel Daniel Esquire in Poetr (1623; 000860480_0) | `tsttmattwfiicrirwitiwacpmaapyafforfigimiffmattifaatoamattpii` |
| alphabet walk, word count; hyphenated = 1 word; B3 | 8.90 | 7.69 | Travels through the United States of America, in t (1818; travelsthroughun00meli) | `` |
| alphabet walk, word count; hyphenated = 1 word; B1 part 2 | 8.80 | 6.70 | View of the State of Europe during the Middle Ages (1818; 001572181_0) | `` |
| alphabet walk, word count; hyphenated = 1 word; B1 part 1 | 9.35 | 6.81 | Remarks on the review of Inchiquin's letters : pub (1815; remarksonreviewo01dwig) | `` |
| alphabet walk, word count; hyphenated = 2 words; B3 | 8.80 | 7.94 | Travels through the United States of America, in t (1818; travelsthroughun00meli) | `` |
| alphabet walk, word count; hyphenated = 2 words; B1 part 2 | 9.20 | 6.64 | View of the State of Europe during the Middle Ages (1818; 001572181_0) | `` |
| quadgram, letter count; letters; B3 | 9.74 | 6.01 | A new Spanish grammar, in five parts ... (1809; newspanishgramma00frau) | `aatisserneiarrnoismrasnestrnssiitiaitnresaeesnurtistsseranii` |
| quadgram, letter count; letters; B1 part 2 | 8.09 | 5.94 | The Muses Library; or a Series of English poetry f (1737; 000777016_0) | `sotontithbsnasonbrdsettowrecertnlaindaapooniteeoesoessberoan` |
| slip-refinement gain (top 3 starts); hyphenated = 1 word; B3 | 4.37 | 2.27 | Caligula. A tragedy, etc (1698; 000828022_0) | `ptaittiithaicawiadwabaaacimaahitpaihnomoialhnendnesetihmptfa` |
| slip-refinement gain (top 3 starts); hyphenated = 1 word; B1 part 2 | 4.22 | 1.97 | Mary Stewart, Queen of Scots; an historical drama  (1801; 002409896_0) | `itmiiitthittobohaafttimiithaptifatetbfhtoofoctooboirnacthift` |
| slip-refinement gain (top 3 starts); hyphenated = 2 words; B3 | 4.01 | 2.28 | An account of the British Settlement of Honduras.  (1811; 001648761_0) | `hatessebettehiedleaetrriseeseeansissemsbeestwelsesssssosheas` |
| slip-refinement gain (top 3 starts); hyphenated = 2 words; B1 part 2 | 3.91 | 1.83 | The anatomist: or, The sham doctor (1697; 003047002_0) | `hfclthfaceoatitiotioymostownaomaobfamrorifaottyatylegesatsra` |
| OCR-matcher z_ref (top 3 starts); hyphenated = 1 word; B3 | 12.32 | 8.49 | A Poetical Version of the Four Gospels. By Ralph D (1801; 000333512_0) | `sstotstpsetowctsoeosbtatsosnsesorsontssoostessoatottsoosssoo` |
| OCR-matcher z_ref (top 3 starts); hyphenated = 1 word; B1 part 2 | 15.66 | 8.35 | The whole book of psalms in metre; with hymns suit (1806; wholebookofpsalm00unse) | `fhomtbtrodatsainnataiicitasisacocarbtoolortdiahftnmsntbfaiob` <!-- us-english: ok (period book title) --> |
| OCR-matcher z_ref (top 3 starts); hyphenated = 2 words; B3 | 12.32 | 8.32 | The poetical works of Robert Burns, including the  (1822; poeticalworksof00burn) | `dtisitssssaosahbsdsstossstassisasststsdassssassstasstioddsso` |
| OCR-matcher z_ref (top 3 starts); hyphenated = 2 words; B1 part 2 | 15.66 | 8.21 | The Fatal Jealousie. A Tragedy [in five acts and i (1673; 001857620_0) | `lpwebtuttwsiiiristosiaetdstabswewanfiobataleaatttienaahmetof` |

**Tier 1823-1885**: 113 of 113 shards done; 58,426 books, 4,569,106,012 words scanned (family: 58,426 books, 4,579,175,110 words); 1 candidates at or above a frozen threshold.

| Stratum | Books scanned | Words | Too short / errors |
|---|---|---|---|
| British Library, 1823-1885, OCR quality lowest third | 6,414 | 653,582,837 | 0 / 0 |
| British Library, 1823-1885, OCR quality middle third | 6,413 | 598,454,536 | 0 / 0 |
| British Library, 1823-1885, OCR quality highest third | 6,415 | 593,831,813 | 0 / 0 |
| Library of Congress, 1823-1885, OCR quality lowest third | 13,061 | 1,078,828,532 | 0 / 0 |
| Library of Congress, 1823-1885, OCR quality middle third | 12,984 | 863,254,397 | 0 / 0 |
| Library of Congress, 1823-1885, OCR quality highest third | 13,139 | 781,153,897 | 0 / 0 |

| Cell | Threshold | Best value | Book (year) | Decode at the best start (first 60 letters) |
|---|---|---|---|---|
| quadgram, word count; hyphenated = 1 word; B3 | 11.46 | 9.93 | A copious phraseological English-Greek lexicon; (1856; copiousphraseolo00frde) | `fambesleieitgotwrgeatetotasiieatiiwcipiebtmetsiwifotsttifiwu` |
| quadgram, word count; hyphenated = 1 word; B1 whole | 11.32 | 10.45 | A copious phraseological English-Greek lexicon; (1856; copiousphraseolo00frde) | `ooeabseptamacataiisolleogoaadodoifllsiitanevaahomtctafettgie` |
| quadgram, word count; hyphenated = 1 word; B1_in_key | 11.13 | 9.85 | A copious phraseological English-Greek lexicon; (1856; copiousphraseolo00frde) | `ooebsepamacataiisolleogoaadodoillsiitanevaahomtctafettgierbf` |
| quadgram, word count; hyphenated = 1 word; B1 part 2 | 11.65 | 10.50 | A copious phraseological English-Greek lexicon; (1856; copiousphraseolo00frde) | `bgfalrwafalnsboiaoulttheolobulhpiscoatsbasobtotieiasagppieto` |
| quadgram, word count; hyphenated = 2 words; B3 | 11.09 | 9.74 | A copious phraseological English-Greek lexicon; (1856; copiousphraseolo00frde) | `patiaahtdhoaartxttfiomottooaiilthtoallriaarhoadalacaaetrpdgi` |
| quadgram, word count; hyphenated = 2 words; B1 part 2 | 11.41 | 10.52 | A copious phraseological English-Greek lexicon; (1856; copiousphraseolo00frde) | `wouehapcottaomaldrotpdittaafoahrpneadohbmapieambfteeoctsatoa` |
| alphabet walk, word count; hyphenated = 1 word; B3 | 8.90 | 8.42 | Paradise Found. The cradle of the human race at th (1885; 003855625_0) | `` |
| alphabet walk, word count; hyphenated = 1 word; B1 part 2 | 8.80 | 6.83 | Madame Vernet (1864; 000489702_0) | `` |
| alphabet walk, word count; hyphenated = 1 word; B1 part 1 | 9.35 | 7.40 | Digest of the constitutions, laws and decisions... (1879; digestofconstitu00anci) | `` |
| alphabet walk, word count; hyphenated = 2 words; B3 | 8.80 | 7.84 | The two noble kinsmen. (1884; twonoblekinsmen00flet) | `` |
| alphabet walk, word count; hyphenated = 2 words; B1 part 2 | 9.20 | 6.86 | Sketches of the First Emigrant Settlers in Newton  (1877; 000722334_0) | `` |
| quadgram, letter count; letters; B3 | 9.74 | 8.09 | Messianic prophecy, and the Life of Christ ... (1860; messianicprophec00kenn) | `topotoooioooottotfttttttoohoottotoittttoootoototttttootttitt` |
| quadgram, letter count; letters; B1 part 2 | 8.09 | 6.86 | History of La Porte County, Indiana ... History of (1880; 000660578_0) | `hoheeatpatesasetirtesereereesresesteraehrerteseyseeearioreae` |
| slip-refinement gain (top 3 starts); hyphenated = 1 word; B3 | 4.37 | 2.25 | Leisure hours; a choice collection of readings in  (1844; leisurehourschoi00andr) | `horplahbsstyphdtfdabtihorsasasshdoaoosfihtnstrioodssasefhsti` |
| slip-refinement gain (top 3 starts); hyphenated = 1 word; B1 part 2 | 4.22 | 2.80 | Galileo and other poems (1878; galileootherpoem01john) | `tcopplinfuptoittwtopwishtaoodasntiwbwoaitscliniapnptgttychob` |
| slip-refinement gain (top 3 starts); hyphenated = 2 words; B3 | 4.01 | 2.32 | Thoughts in youth and age; poems on various subjec (1831; thoughtsinyoutha00turn) | `aisuoseitogattrooopbpsiosrpmaatmbrsinsgiaotoshecnsatsatgatot` |
| slip-refinement gain (top 3 starts); hyphenated = 2 words; B1 part 2 | 3.91 | 2.47 | Pauline and other poems, (1878; paulineotherpoem00gord) | `hhwobaboumladattosolattrhralbrthistsiumaattitccestomofmoorus` |
| OCR-matcher z_ref (top 3 starts); hyphenated = 1 word; B3 | 12.32 | 12.88 | Schrevelius' lexicon, in Greek and English, for th (1853; schreveliuslexic00schr) | `elbeenwtsedtamsaatehiieapeosaerawwteaihmesmetcamatrinetheswi` |
| OCR-matcher z_ref (top 3 starts); hyphenated = 1 word; B1 part 2 | 15.66 | 11.79 | A copious phraseological English-Greek lexicon; (1856; copiousphraseolo00frde) | `ottowcwemeihataoosoibtasfglabgttateflatltootogoosfougisipsaf` |
| OCR-matcher z_ref (top 3 starts); hyphenated = 2 words; B3 | 12.32 | 12.01 | Schrevelius' lexicon, in Greek and English, for th (1853; schreveliuslexic00schr) | `wittastiattaaactotthiamoatmoitielnheaviaaeiteaicanahstaiwast` |
| OCR-matcher z_ref (top 3 starts); hyphenated = 2 words; B1 part 2 | 15.66 | 12.42 | Schrevelius' lexicon, in Greek and English, for th (1853; schreveliuslexic00schr) | `axtafxbxfttoaiembhttbttaattdrttxhhisorindacchtrocaaseiaxlars` |

**Strided OCR-matcher pass (B3, hyphenated = 2 words, tier to 1822, stride 60)**: 76 of 76 shards done; 5,663 books, 378,749,155 words, 6,223,365 windows; threshold rz 9.41; 0 candidates at or above it.

| rz | z_ref | Book (year) | Stratum | Decode (first 60 letters) |
|---|---|---|---|---|
| 6.44 | 8.32 | The poetical works of Robert Burns, including the  (1822; poeticalworksof00burn) | Library of Congress, to 1822, OCR quality lowest third | `dtisitssssaosahbsdsstossstassisasststsdassssassstasstioddsso` |
| 5.75 | 7.65 | Memoirs relating to European and Asiatic Turkey, a (1818; memoirsrelatingt00walp_0) | Library of Congress, to 1822, OCR quality lowest third | `estonntknstaaooneatatneatntceesoteenemnoinesesiteneenannenno` |
| 5.64 | 7.84 | An interesting companion for a leisure hour: (1814; interestingcompa00fras) | Library of Congress, to 1822, OCR quality middle third | `owitotostettahotmafaitntsestttoabsietawsadgelpsetossttiwotan` |
| 5.51 | 8.38 | The life of Apollonius of Tyana, (1809; lifeofapollonius00phil) | Library of Congress, to 1822, OCR quality highest third | `tawostfhteaoattiatiedhatistissaipoitiholtaaeatthissttotottot` |
| 5.48 | 7.44 | Don; a poem. With historical notes (1814; 000964236_0) | British Library, to 1822, OCR quality highest third | `iiohttothelithmthiasarootseraaiasstoofhtdsteothiottttithihlo` |
| 5.35 | 7.21 | Poems, chiefly in the Scottish dialect [With a por (1797; 000543521_0) | British Library, to 1822, OCR quality highest third | `nsptsefhsasstodssissotoosttststadssotafstisastsittsseasfnsea` |
| 5.35 | 6.88 | A Gazetteer of the Most Remarkable Places in the W (1822; 000434823_0) | British Library, to 1822, OCR quality middle third | `tosssentsasstsmssoohsmmessaseedsiesseosmsstasstteosseeestsoe` |
| 5.33 | 8.10 | Poems (1790; 000885364_0) | British Library, to 1822, OCR quality middle third | `wipeilfatsnwfbifhemhmcmfdmaidewsvtoaafninthsagaraahdleenwtwt` |

**Strided OCR-matcher pass (B3, hyphenated = 2 words, tier 1823-1885, stride 300)**: 113 of 113 shards done; 35,158 books, 4,292,121,192 words, 14,210,449 windows; threshold rz 9.72; 0 candidates at or above it.

| rz | z_ref | Book (year) | Stratum | Decode (first 60 letters) |
|---|---|---|---|---|
| 7.09 | 7.56 | A course of elementary reading in science and lite (1857; courseofelementa00mcul) | Library of Congress, 1823-1885, OCR quality lowest third | `sisetssasassiesasasassesssisesssssessssesslaassassisssisssse` |
| 6.68 | 11.78 | A copious phraseological English-Greek lexicon; (1856; copiousphraseolo00frde) | Library of Congress, 1823-1885, OCR quality lowest third | `oahiathpstoaartxtnfdomottobaiilthtoallriairtoidalacatetrosac` |
| 6.62 | 7.25 | A compilation of all the treaties between the Unit (1873; compilationofall00unit) | Library of Congress, 1823-1885, OCR quality lowest third | `eteseethetestthhseshehesteettestestestsetsstethessesetsseets` |
| 6.38 | 8.09 | A Screw Loose. A novel. By W. P. Lancaster (1868; 002064277_0) | British Library, 1823-1885, OCR quality highest third | `attirecossatwasamirttoartasatipssaoraghowamstgotabitesehasot` |
| 6.07 | 8.61 | Royal Windsor (1878; 000953739_0) | British Library, 1823-1885, OCR quality middle third | `lstossawoehomsastoiweoastiahotieresstvoiiadeovilthtosstolosh` |
| 6.07 | 8.30 | The New Sailing Directory for the Ethiopic or Sout (1837; 003009533_0) | British Library, 1823-1885, OCR quality lowest third | `cssieessoseseesbenesuessseneasseisntescesiesseseesiseetccosi` |
| 6.05 | 7.91 | Travels through Central Africa to Timbuctoo; and a (1830; 000567217_0) | British Library, 1823-1885, OCR quality highest third | `aseeeesonessesenseconieesttesededeeseeserssesbkbessieetsanse` |
| 6.01 | 7.24 | Hydraulic motors... (1869; hydraulicmotors00bres) | Library of Congress, 1823-1885, OCR quality middle third | `ainraeimretmosoeihtioetopedheasofsoetdisetteeohstedfeatiarle` |


## Coverage estimate redone (M8.13's 741 sampled records)

A metadata match of each sampled record against both collections' catalogs (`coverage` in the module; title content words weighted by rarity, at least 90% of the record's first six present, authors' surnames not in conflict). It was not adjudicated by hand.

| Frame (M8.13) | Records | Held, same printing (imprint year within 2) | of which in the scan family | Library of Congress / British Library | Title held at another year only |
|---|---|---|---|---|---|
| Virginia imprints 1800-1820 (Rawson) | 200 | 1 | 1 | 1 / 0 | 4 |
| US books 1801-1822, sample a | 145 | 35 | 35 | 35 / 0 | 1 |
| US books 1801-1822, sample b | 119 | 17 | 17 | 13 / 4 | 5 |
| US books 1823-1885 | 206 | 49 | 47 | 44 / 5 | 8 |
| Virginia imprints 1823-1885 | 71 | 2 | 2 | 1 / 1 | 0 |
| **All** | **741** | **104 (14%)** | **102** | **94 / 10** | **18** |

- The US frames were sampled from the Internet Archive's "americana" collection, which holds the Library of Congress's own scans; that is why the Library of Congress matches so many of them (20% of the 1801-1822 records, 24% of 1823-1885) with the same title and year. M8.13 put the Gutenberg scan at 2.6-5.2% and 7.5-8.8% of those frames.
- Virginia's own printing stays uncovered: 1 of 200 imprints of 1800-1820 and 2 of 71 of 1823-1885.
- "Another year only" mixes later editions of the same work with different works under the same title; none is counted as held.

## Deviations from the brief (all decided before the freeze)

1. **OCR-matcher statistics added** (coordinator's note, 2026-12-06, received before the freeze): the top-three z_ref cells and the two strided rz cells, each with its own null, threshold and controls, alongside the brief's statistics. The stride-300 variant for 1823-1885 is new here (M8.8 used 60): it was chosen for wall time and has its own null and its own natural controls (a 28-trial check gave 24 keys recovered at stride 300 against 27 at stride 60).
2. **Slip refinement on every book's top three starts**, not on a top-300 shortlist as M8.7: that is the stronger variant the Gutenberg scan's own refinement pass used.
3. **Encoder.** The natural controls used for the bands weight homophones like the target's own number distribution; M8.3's rank weights are run beside them (see Design).
4. **Matcher thresholds** take the larger of two tail fits, not M8.8's Pareto value alone (see Design).
5. **Minimum lengths** for the matcher cells (5,000 words for the top-three cells; 10,000 and 31,000 for the strided cells), fixed from the nulls: shorter books gave inflated null values. Books under those lengths are covered by the other cells only.
6. **British Library text**: words broken at line ends are rejoined with a lexicon rule (see Design). The inventory's British Library word counts predate it.
7. **Clean copies**: Gutenberg, plus Evans-TCP and ECCO-TCP for thin strata. Wright American Fiction was not used (its years have ample Gutenberg pairs).
8. **The third hyphen convention** of M8.7 is not scanned.

## What would change the verdict

- A candidate at or above a frozen threshold that passes the held-out halves check (A2), reads as English and reproduces on a second copy.
- For B1 part 2 nothing here can: its power is 8%. A method that tolerates drift for a 314-letter cipher spread over 2,900 words would be needed first.
- A stride-60 strided pass of 1823-1885 (about 56 hours on 2 processes, or a GPU port of the matcher) would raise B3 power there further; a cleaner text of the same books (proofread, or better OCR) would do more.

## Not verified

- The coverage matches were not read by hand.
- Catalog dates were taken as given.
- The 25% rule that marks a control as found was not varied.
- Language is the catalog's label plus a function-word floor; bilingual books pass it and are in the family (they are where the null's heavy tail comes from).

## Files and how to reproduce

- `beale/m833_bulk_books.py`: `inventory`, `inventory-summary`, `cuts`, `timing`, `match-cands`, `match-gut`, `match-check`, `measure`, `measure-extra`, `rates`, `null`, `null-ocr`, `null-rz`, `controls-natural`, `controls-rz300`, `controls-synthetic`, `thresholds`, `freeze`, `scan --tier t1|t2 [--coll loc|bl]`, `scan-rz --cell 'rz|hs|B3'` (or `'rz300|hs|B3'`), `scan-summary`, `triage`, `coverage`, `tables`, `report`, `results-json`.
- Two workers: `beale/m833_run.sh <command>`; several steps in a row: `beale/m833_chain.sh step1 "step 2 with arguments" ...`. Python that reads the shards runs with `-I`.
- `data/derived/bulk_books/`: `inventory/`, `inventory_summary.json`, `strata_cuts.json`, `timing.json`, `match/`, `pairs.jsonl`, `pair_texts/` (the aligned texts), `ocr_rates.json`, `null/`, `controls/`, `frozen.json`, `scan/`, `scan_summary.json`, `triage.json`, `coverage.json`, `report_template.md`, `run.log`.
- The module's `selftest-scan` runs the real pass's code path with order-shuffled targets only; it was used to test that path before the freeze. `frozen.json` records the module's hash at the freeze; `report` (this file's assembler) was added after it and touches no statistic.
