{{STATUS}}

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

{{INVENTORY}}

- Words are counted on the cleaned text (hyphenated word = one word). A British Library "book" is a volume rebuilt from its page rows.
- No book in either collection is undated. Dates are the catalogs': a few Library of Congress records in the tier to 1822 are plainly later books (a Dickens title, an Alger title).
- The British Library counts were taken before line-broken words were rejoined; the scanned text has about 1% fewer words. The "Result" section gives the words actually scanned.

## OCR error per stratum

{{RATES}}

- r_total = splits + merges + single drops + single insertions + words in runs of 3 or more, per true word, on windows where both copies are the same text. Drift events also count edition differences.
- The pairs are found through shared 5-word sequences and kept at 70% aligned, so the worst OCR is under-represented: 118 of 776 aligned pairs were dropped. The rates for the lowest thirds are lower bounds and the powers there upper bounds.
- The Library of Congress stratum "to 1822, lowest third" has 27 pairs, under the 30 the brief asks for; it is marked thin and cannot close.

## Pre-registration (frozen 2026-12-06 04:19:57, before any real cipher was scored)

Frozen file: `data/derived/bulk_books/frozen.json` (thresholds, family sizes, null and tail fits, stratum cut points, rates, every control's power, the banding rule). The commit "M8.33: threshold and control power frozen before the real pass" carries it; `scan` and `scan-rz` refuse to run unless that file is committed and unchanged.

**Thresholds.**

{{THRESHOLDS}}

- Against the Gutenberg scan's z >= 7: the quadgram word cells need **z of 11.1-11.7** here, the letter cells 8.1-9.7 and the alphabet-walk cells 8.8-9.3. The family is not much larger than Gutenberg's (4.9 billion starts per cell); the difference is the tail. In OCR books the per-start z runs heavier than Gaussian from z = 4.5 up (77 times the Gaussian count at z = 6; null maximum 7.0 in 116 million starts), mostly from bilingual and tabular books, and the rule takes the exponential-tail value. The Gaussian-tail values would be 8.2-8.3.
- With thresholds that high the plain z cells find almost nothing under drift; the refinements and the strided pass carry the power.

**Power.**

{{POWER}}

Reading the tables:
- **B3.** The brief's statistics alone: 0.34. With the matcher on the top three starts: 0.49. With the strided pass: 0.71 (0.69-0.74). The same plants searched in the clean copy are found 98% of the time, so the loss is the OCR and edition drift, not the thresholds.
- **B1 part 2**: 0.08. **B1 whole**: 0.01 (it has no refinement). Too weak everywhere.
- **Letter-count keys** survive OCR better than word-count keys do at the brief's statistics (word boundaries do not move a letter count): 0.56 for B3 and 0.33 for B1 part 2.
- **Alphabet-walk plants** (the construction-source statistic): 0.10 for a B3-length walk, 0 for a B1-part-1-length one. Too weak.
- The synthetic control (independent per-word noise at the measured rates, no strided pass) agrees with the natural control without the strided pass for B3 (0.43 against 0.49).

**Bands if no candidate reaches a threshold.**

{{BANDS}}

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

{{T2RESULT}}

**Scan tables** (rebuilt from the files on disk each time this report is assembled; the "best" rows are the largest values, all below their thresholds unless listed as candidates above).

{{SCAN}}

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
