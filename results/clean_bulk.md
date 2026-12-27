Status: done (2026-12-23). Part A (2026-12-13): 3,444 bulk books have a held clean copy already scanned; credited, B3 0.794 (evidence against), B1 part 2 0.098 (too weak to decide). Part B (2026-12-23): the 55 A1 second scans are barely cleaner than their bulk twins (cleaner in 29 of 55) and no cell crosses its threshold (frozen 2ae806a before the real pass); B3 evidence against (planted-control power 0.64), B1 part 2 too weak to decide (0.44).

# M8.84 phase 2 (H302): cleaner copies of the 1823-1885 bulk books

Code: `beale/m884p2_clean_bulk.py` (part A). Working files: `data/derived/clean_bulk/` (`run.log`; `touch data/derived/clean_bulk/STOP` stops a worker after its current unit). Numbers: `results/clean_bulk.json`.

## Question

The stride-60 pass (M8.63, `results/stride60.md`) gives B3 power 0.79 over the 1823-1885 bulk OCR books and B1 part 2 none usable (M8.33, 0.00-0.10 by stratum). Phase 1 (`results/manifests_m882_m884.md`) found 1,167 books with a Gutenberg copy confirmed by M8.33's shingle check (H1), 714 with a Wikisource work matched by title and year only (H2), and 12,132 with a loose metadata match only. Part A asks, with no download: how many bulk books have a held clean copy that the Gutenberg scan or M8.35's Wikisource scan already read, is that copy the same text or a different printing, and how much B3 and B1 part 2 power does that coverage add per M8.63 stratum? Part B (the 55 A1 second scans) comes after M8.85's fetch.

## Part A design

1. **Confirmation.** For every book of groups H1, H2, L (the 12,132) and S (247 books of phase 1's second-scan search that also have loose candidates; reported apart), M8.33's shingle containment of the bulk book's 5-word sequences in each candidate clean copy (Gutenberg ids from phase 1's candidates and M8.33's checked ids; Wikisource ids from phase 1's title match). A book is confirmed at containment 0.5 or more (H1's rule). H1's stored containments are recomputed first as a reproduction check.
2. **Read check.** The confirmed copy has a complete record in the Gutenberg scan's results (B3 and B1 part 2 scored) or in M8.35's scan records; every crossing either scan logged for it is listed with its triage.
3. **Edition.** Each confirmed pair is aligned with `edition_drift.align_pair` (M8.33's pair measure); drift rate, imprint year and coverage fraction recorded; same text or different printing by the frozen rule below.
4. **Credit.** Per book and cipher, a stored measured power cell for its route, mixed with its OCR power by the share of the book the clean copy covers.
5. **Coverage and power** per M8.63 stratum, per collection and overall, with intervals and bands.

## Pre-registration (part A)

Frozen 2026-12-13 in `data/derived/clean_bulk/frozen_a.json` (the `FROZEN_A` dictionary of `beale/m884p2_clean_bulk.py`; every step refuses to run unless the file holds exactly that plan), committed before any reported number is computed. Before the freeze only these were looked at: the phase 1 group sizes (which reproduce: H1 1,167, H2 714, loose 12,132, plus 247 searched books with loose candidates), the stored power cells listed below, and M8.33's published per-stratum OCR drift rates.

**Files read** (never written): phase 1's `data/raw/clean_bulk_meta/local.json` and `beale/m884_clean_bulk.prioritized()`; M8.33's inventory, strata cuts, shingle caches, checked files, `ocr_rates.json` and `frozen.json`; the bulk OCR shards (through `m833_bulk_books.iter_wanted` and `clean_text`); the Gutenberg copies through `m833_bulk_books.iter_gut`; `data/derived/gutenberg_scan/results.jsonl` and `hits.jsonl`, `data/derived/scan_triage/a2_untagged.json`; M8.35's texts, inventory, scan records, hits, `triage.json` and `frozen.json`; `results/power_to_claim.json`; `data/derived/stride60/frozen.json`.

**Confirmation.** `containment(shingle_sample(tokenize(clean_text(OCR))), shingle_sample(tokenize(clean copy)), n=3000, seed=0) >= 0.50`. The confirmed copy is the candidate with the highest containment (ties: Gutenberg first, then lower id). Reproduction check: every H1 book's recomputed containment of M8.33's id must equal the stored value to 4 decimals.

**Read check.** Gutenberg: a status-ok record with quadgram z for B3 and B1 part 2. Wikisource: a scan record without an error (M8.35 scanned texts of 975 words or more dated to 1822, 1823-1885 or undated; not later ones). A confirmed copy that its scan did not read gets no clean-route credit.

**Edition rule.**
- Alignment accepted: at least 70% of the clean body's words in aligned runs under both hyphen conventions (M8.33's rule) and an aligned clean body of at least 2,000 words.
- Drift rate: events per 10 clean words, hyphenated = 2 words.
- Imprint: the Gutenberg body's first imprint-like year (`edition_drift.gut_stated_year`); the Wikisource inventory year.
- **Same text** = accepted, imprint year within 1 of the bulk book's year, and drift rate at or below the stratum cutoff, which is M8.33's pooled drift rate of its OCR-vs-Gutenberg pairs in that stratum: Library of Congress thirds 1-3 0.0973, 0.0682, 0.0577; British Library 0.0868, 0.0953, 0.0897 events per 10 words. Every other confirmed book is a **different printing**.
- Why the imprint carries the decision: against uncorrected OCR most of the alignment's events are the OCR's own (0.06-0.10 per 10 words), which hides edition drift of 0.01-0.05. `results/edition_drift.md` measured that a Gutenberg copy carrying the period edition's own imprint year drifts 0.013 per 10 words pooled, against 0.051 for a later year. The alignment rules out gross differences, and the imprint decides the edition.

**Coverage fraction** f: the share of the bulk book's words (hyphenated = 2) inside the aligned body, at most 1; 0 with no alignment.

**Credit per book** (B3; B1 part 2 = `B1[206:]`): P = f x max(P_route, P_OCR) + (1 - f) x P_OCR, and the same with each cell's Wilson 95% bounds for the interval. Every P is a stored measured cell, so no credit exceeds a measured figure.

| Route | B3 | B1 part 2 | Source |
|---|---|---|---|
| Gutenberg, same text | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | `power_to_claim.json`, keyed, same copy, prose, no slips (claim) |
| Gutenberg, different printing, book dated to 1849 | 0.886 (0.821-0.930) | 0.735 (0.654-0.803) | keyed 1800-1849, period edition, prose, no slips (claim; 11 pairs) |
| Gutenberg, different printing, 1850-1885 | 0.938 (0.889-0.966) | 0.763 (0.691-0.822) | keyed 1850-1885, same cell (claim; 40 pairs) |
| Wikisource, same text | 0.997 (0.985-1.000) | 1.00 (0.986-1.00) | M8.35 `frozen.json`, prose, no slips, no drift (at M8.35's own thresholds) |
| Wikisource, different printing | 0.675 (0.626-0.720) | 0.352 (0.297-0.411) | M8.35, prose, no slips, drift 0.033 (its only period-drift cell this low) |
| Copy not read by its scan | 0 | 0 | |
| OCR only, books of 10,000+ words | M8.63 word routes + stride 60 by stratum: LoC 0.664, 0.804, 0.840; BL 0.810, 0.754, 0.857 | M8.33 by stratum: LoC 0.025, 0.075, 0.100; BL 0, 0, 0.025 | `stride60/frozen.json`, `bulk_books/frozen.json` |
| OCR only, shorter books (secondary table) | M8.33 word routes: LoC 0.470, 0.655, 0.707; BL 0.508, 0.448, 0.571 | as above | `stride60/frozen.json` (found_old_no_rz) |

The cells are no-slip, prose cells, matching M8.63's plants (no Beale slips, prose, 1% off-by-one). The OCR figures are power to flag; the clean-route figures are power to claim (A2 included).

**Aggregation.** Primary population: M8.63's family (books of 10,000 words or more, hyphenated = 2), by M8.63 stratum (collection x OCR third), per collection and overall. Secondary: the whole tier (58,426 books). Power = mean of the per-book credits; interval = mean of the per-book bounds. Coverage = confirmed / books with a Wilson 95% interval, and word-weighted f. `B1[207:]`: same coverage; power not separately measured (every cell was measured on `B1[206:]`), so none is credited.

**Bands.** `results/acceptance_rule.md` C on the point estimate (closed at 0.80 or more, evidence against 0.50-0.80, too weak below 0.50), "determined" when the whole interval lies in one band. M8.63's extra condition for closing an OCR stratum (per-word OCR error at most 1.25%, at least 30 pairs) is reported beside each band. The coordinator rebands.

**Sensitivity rows.** Every confirmed book as a different printing (lower bound); every aligned confirmed book as the same text (upper bound); the clean route alone at Beale slips (`power_to_claim` same copy and period edition cells at slips 0.062; Wikisource books take the Gutenberg cell); confirmed counts at containment 0.4 and 0.6.

**Not done in part A:** no cipher is scored, nothing is fetched, no stored cell is re-estimated.

## Part A result (computed 2026-12-13, after the freeze commit 394f600)

### Where part A landed

**3,444 of the 58,426 bulk books of 1823-1885 have a held clean copy that its scan already read, and crediting them moves the tier's power very little: B3 from 0.784 to 0.794 (evidence against, as before), B1 part 2 from 0.046 to 0.098 (too weak to decide, as before).** In M8.63's family (books of 10,000+ words) 3,397 of 48,164 books are covered (7.1%, Wilson 6.8-7.3%). No band of the tier changes. The clean copies carry little weight because most bulk books have none, and three in four of those that do match a different printing.

| Group (phase 1) | Books | Confirmed (containment >= 0.5) | By Gutenberg | By Wikisource | At 0.4 / 0.6 |
|---|---|---|---|---|---|
| H1, Gutenberg, shingle-confirmed by M8.33 | 1,167 | 1,166 | 1,150 | 16 | 1,167 / 1,118 |
| H2, Wikisource by title and year | 714 | **326** | 68 | 258 | 343 / 312 |
| Loose held candidates | 12,132 | **1,946** | 1,814 | 132 | 2,121 / 1,824 |
| Searched books with loose candidates (apart) | 247 | 6 | 5 | 1 | 6 / 6 |
| **All** | 14,260 | **3,444** | 3,037 | 407 | |

- **H2 is mostly not confirmed:** 326 of 714 (46%). A title and a year are a weak match for Wikisource works.
- **The loose candidates add 1,946 books**, 16% of the 12,132; 3,276 of them had no candidate that could be checked (see the deviations).
- **Every confirmed clean copy was read by its scan:** 2,170 distinct Gutenberg copies (3,037 books) and 304 Wikisource works (407 books).
- **Crossings those scans logged for these copies: two, both explained.** Gutenberg #47960 (*Romeo and Juliet*; bulk book `loc:train_00104:548`): alphabet-walk B3, z 7.89, the edition's alphabetical glossary (`results/scan_triage.md`: a word list, A4). Gutenberg #44955 (*A short history of Rhode Island*; `loc:train_00110:554`): alphabet-walk B3, z 7.06, tagged as an artifact (cap density 0.83, index-like 0.60). Neither is a word-scan hit; no Wikisource copy has a logged hit.

**Edition.** All 3,444 pairs aligned; 3,132 pass the alignment rule; 1,259 carry an imprint year within 1 of the bulk book's. **Same text: 869** (Gutenberg 691, Wikisource 178); **different printing: 2,575** (Gutenberg 2,346, Wikisource 229). Median drift 0.070 events per 10 words for the Gutenberg pairs and 0.068 for the Wikisource pairs (quartiles 0.050-0.097): mostly the OCR's own events, as the plan expected. The clean copy covers a median 99.7% of the bulk book's words.

### Coverage and power per M8.63 stratum (books of 10,000+ words)

Power = mean of the per-book credits; interval = mean of the per-book Wilson bounds. "OCR only" is the same population with no clean copy credited (book-weighted, so its overall figure is 0.784, against M8.63's plant-pooled 0.790).

| Stratum | Books | Covered | Coverage (Wilson 95%) | B3 power | B3 OCR only | B3 band (C) | B1 part 2 power | B1 part 2 OCR only | B1 part 2 band |
|---|---|---|---|---|---|---|---|---|---|
| LoC third 1 | 10,093 | 445 | 4.4% (4.0-4.8) | 0.676 (0.594-0.748) | 0.664 | evidence against (determined) | 0.058 (0.036-0.159) | 0.025 | too weak |
| LoC third 2 | 10,357 | 902 | 8.7% (8.2-9.3) | 0.815 (0.746-0.869) | 0.804 | closed (straddles) | 0.135 (0.085-0.252) | 0.075 | too weak |
| LoC third 3 | 10,465 | 667 | 6.4% (5.9-6.9) | 0.846 (0.781-0.895) | 0.840 | closed (straddles) | 0.144 (0.084-0.269) | 0.100 | too weak |
| BL third 1 | 5,399 | 393 | 7.3% (6.6-8.0) | 0.819 (0.744-0.875) | 0.810 | closed (straddles) | 0.055 (0.051-0.140) | 0.000 | too weak |
| BL third 2 | 5,854 | 496 | 8.5% (7.8-9.2) | 0.769 (0.693-0.831) | 0.754 | evidence against (straddles) | 0.067 (0.062-0.151) | 0.000 | too weak |
| BL third 3 | 5,996 | 494 | 8.2% (7.6-9.0) | 0.863 (0.798-0.910) | 0.857 | closed (straddles) | 0.086 (0.062-0.185) | 0.025 | too weak |
| Library of Congress | 30,915 | 2,014 | 6.5% (6.2-6.8) | 0.780 (0.708-0.838) | 0.771 | evidence against (straddles) | 0.113 (0.069-0.228) | 0.067 | too weak |
| British Library | 17,249 | 1,383 | 8.0% (7.6-8.4) | 0.818 (0.745-0.872) | 0.807 | closed (straddles) | 0.070 (0.059-0.159) | 0.009 | too weak |
| **All** | **48,164** | **3,397** | **7.1% (6.8-7.3)** | **0.794 (0.722-0.850)** | 0.784 | **evidence against (straddles)** | **0.098 (0.065-0.203)** | 0.046 | **too weak (determined)** |

- **The strata that read "closed" on the C table were already at 0.80 or more on OCR alone** (LoC thirds 2-3, BL thirds 1 and 3); the clean copies add 0.006-0.015. M8.63's own rule closes an OCR stratum only at a measured per-word OCR error of 1.25% or less. By M8.33's rates (LoC 1.82%, 1.26%, 1.07%; BL 1.33%, 1.59%, 1.21%) only LoC third 3 and BL third 3 qualify. Every B3 band except LoC third 1's straddles a band edge.
- **`B1[207:]`:** the same coverage (3,397 books in the family); no power is credited, because every cell was measured on `B1[206:]`.
- **Whole tier** (58,426 books, short books at the word routes' B3 power): coverage 5.9% (5.7-6.1); B3 0.757 (0.684-0.818) against 0.749 on OCR only; B1 part 2 0.090 (0.057-0.197) against 0.047. Both are bands of the frozen rule: evidence against and too weak.

**Sensitivity** (family of 10,000+ words, overall): every confirmed book as a different printing, B3 0.792 and B1 part 2 0.092; every aligned confirmed book as the same text, 0.797 and 0.110. The edition rule moves the overall figures by at most 0.012, and no stratum's band changes between the two bounds. The clean route alone at Beale's slip rate averages 0.588 (B3) and 0.139 (B1 part 2) over the confirmed books.

### Deviations (part A)

1. **Reproduction check, British Library books.** All 515 Library of Congress H1 containments reproduce exactly. All 720 British Library ones differ, nearly all upward (median +0.023, range -0.018 to +0.076). The cause: `m833_bulk_books.clean_text` gained `rejoin_broken_words` for the British Library at 23:56 on 2026-12-05 (commit 6f15514), after M8.33's shingle check ran at 23:22, so the stored values come from the older cleaning. One H1 book falls below 0.5 under the current cleaning (`bl:train-00042-of-00061:71791`, 0.5107 to 0.4953) and is not confirmed here.
2. **Candidates that could not be checked.** 1,356 Wikisource candidate works (8,038 candidate checks) are dated after 1885. M8.35 neither stored their texts nor scanned them, so they can be neither confirmed nor credited. 128 Gutenberg checks found no local text. Books left with no checkable candidate: 3,276 loose and 49 searched. The rule is unchanged: they count as not confirmed.
3. No other change to the frozen plan.

### What would change the verdict (part A)

B3 over 1823-1885 sits 0.006 under the closed line overall. Its weakest stratum is Library of Congress third 1: 0.676, with 4.4% coverage. Cleaner text for those books (the A1 second scans, if they are cleaner, or an approved A2 tranche) is the lever. B1 part 2 cannot be closed from held clean copies: at 7% coverage the tier stays near 0.1. Closing it would need clean or proofread text for most of the tier, or a strided matcher for B1 part 2 with real power on OCR.

### Draft SOURCES row for the A1 scans (for the coordinator)

`S?? | Internet Archive second scans of 65 Virginia-subject bulk books of 1823-1885 (tier A1, 55 _djvu.txt files) | archive.org/download/<identifier>/<identifier>_djvu.txt | 36,311,329 bytes, 55 files, md5 per data/raw/clean_bulk.manifest.tsv | pre-1927, public domain (Internet Archive items) | fetched by M8.84 phase 2 part B after approval of 2026-12-13 | data/raw/clean_bulk/ (untracked), manifest and fetch log tracked`

## Part B plan (frozen before any A1 file is fetched)

Code: `beale/m884p2_fetch.sh` (the fetch), `beale/m884p2_a1.py` (measure, null, controls, freeze, real pass, report), `beale/m884p2_chain.sh` (all of it, resumable). The plan is the `FROZEN_B_PLAN` dictionary of `beale/m884p2_a1.py`, written to `data/derived/clean_bulk/b/plan_b.json`; every step refuses to run unless the file holds exactly that plan.

- **Fetch.** Starts only when the last line of `data/raw/news_reader_p2.fetch.log` is `FETCH COMPLETE` (checked every 5 minutes; `STOPPED` means keep waiting). Then the 55 A1 files (36,311,329 bytes), one request at a time, at least 1.2 s apart, each URL HEAD-resolved and required to end on archive.org, User-Agent `generic-research-client/0.1`, TLS on, resumable (`curl -C -`), exact size and md5 checked. Output `data/raw/clean_bulk/`, `data/raw/clean_bulk.manifest.tsv`, `data/raw/clean_bulk.fetch.log`. Nothing else is fetched; tier A2 is not approved.
- **OCR measure (chosen before the fetch).** Per text, M8.33's lexicon measure on the second scan and on its bulk twin (same cleaning): the second scan is cleaner when its share is higher. Per pair, M8.71's two-scan method (alignment, then M8.33's window counts on the aligned pair): the pair rate counts both scans' errors. The planted controls use the full pair rate (an upper bound on the second scan's own rate; M8.71 would halve it), or the bulk twin's stratum rates where the pair does not align. If A1 shows cleaner OCR the report says so and stops: A2 needs its own yes.
- **Cells** (12; family-wise alpha 0.01 split equally): for B3 and B1 part 2 (`B1[206:]`), quadgram z at every start (h1, hs), refinement gain on the top 3 starts (h1, hs; texts of 20,000+ words), the OCR matcher's z_ref on the top 3 starts (both conventions in one cell; 5,000+ words), and M8.63's strided matcher at stride 60 (hs; 10,000+ words; the numba path of `m833_bulk_books.rz_scan`, whose result M8.63's GPU port differs from in 0.1-0.3% of windows). `B1[207:]` is scored in the real pass for the record against the `B1[206:]` thresholds.
- **Null.** Order-shuffled real ciphers on each of the 55 texts: 16 shuffles per text for the quadgram, gain and OCR-matcher cells, 3 for the strided cells. Thresholds: quadgram cells by the Gaussian and exponential tail fit over the family's starts with a floor of 7.0 (rule A1); gain cells by drift_refine's exponential tail; OCR-matcher and strided cells by the larger of the generalized Pareto bootstrap upper 95% and an exponential tail (M8.63's recipe).
- **Controls.** Per text, target and arm, 3 planted keys numbered on the text's own word stream (as the printing Beale counted), the text re-noised at its measured rate, and the noised stream scanned with every cell. Arms: exact (1% of numbers off by one, as M8.33) and Beale's slip rate 0.062 (`drift_refine.slipped_numbering`). Found = a cell at its threshold with the decode at least 25% the planted message. Power per target and arm with Wilson 95% intervals; band by the C table on the exact arm, slip arm beside it.
- **Freeze, then the real pass.** Thresholds and control power go into `data/derived/clean_bulk/b/frozen_b.json` and this report, committed by the chain (`M8.84: threshold and control power frozen before the real A1 pass`); the real pass refuses to run until that file is in git. Any real value at or above its threshold is reported with acceptance rule A2 (Amendment 3 for slip-tolerant cells) and A4 owed, and the workstream stops; nothing is called a find.
- **Compute.** One heavy process throughout part B, `NUMBA_NUM_THREADS=2`.

### Deviations (part B)

1. **C00074 taken at a new size (2026-12-22).** The archive re-derived `ASPC0005123000_djvu.txt` on 2026-12-16, after the approval: 90,159 bytes, md5 2fd92141e7ef5e3dedf4ad5e8cae6664, against the approved 78,619 bytes, md5 0b9e020d8d9ba15f3f7ef01cc0d0a564 (archive.org metadata API). The fetch refused it, as written. The new version was taken: `data/raw/clean_bulk.size_overrides.tsv` records both, `beale/m884p2_fetch.sh` checks that file's size and md5 for this one book, and the fetch total becomes 36,322,869 bytes. Same book, same identifier; no measurement had been made.
2. **The real pass crashed before scoring anything (2026-12-23, coordinator).** After the freeze commit (2ae806a, 13:12:26 -05:00) `scan` stopped at its first line with `KeyError: 'B1'`: it took `B1[207:]` (scored for the record only) from `gutenberg_scan.TARGETS_HS`, which holds only B3 and B1 part 2. No unit had been scored and `scan.jsonl` did not exist. Fixed by taking `B1[207:]` from `gutenberg_scan.TARGETS` for both conventions; the two dictionaries hold the same cipher numbers, so nothing else changes. Thresholds, power and cells are as frozen.

## Part B state and resume

Started 2026-12-13 with the session's background runner: `./beale/m884p2_chain.sh > data/derived/clean_bulk/chain_b.out 2>&1` (from the repository root). It is waiting for the last line of `data/raw/news_reader_p2.fetch.log` to read `FETCH COMPLETE`. It checks every 5 minutes and writes `waiting ...` to `data/raw/clean_bulk.fetch.log`. A session restart kills it. **Resume** with the same command, started with the session's background runner (not nohup): every step skips what is done (verified files carry `.ok`; null and control units, the freeze and the real pass are resumable). Progress: `data/derived/clean_bulk/run.log` (lines marked `B`) and `data/raw/clean_bulk.fetch.log`. Stop: `touch data/derived/clean_bulk/STOP`, and remove the file before resuming.

<!-- PART_B:start -->

## Part B result (written by beale/m884p2_a1.py report)

- OCR: 55 texts; second scan cleaner than its bulk twin by the lexicon measure in 29 of 55; median lexicon share 0.9423 (second scans) against 0.9374 (bulk twins); 54 pairs aligned for a two-scan rate.
- Frozen 2026-12-23T13:12:26: thresholds quad|h1|B3 7.0, quad|hs|B3 7.0, gain|h1|B3 2.497, gain|hs|B3 2.838, quad|h1|B1_part2 7.0, quad|hs|B1_part2 7.0, gain|h1|B1_part2 2.36, gain|hs|B1_part2 2.256, ocr|both|B3 13.913, ocr|both|B1_part2 8.853, rz|hs|B3 7.704, rz|hs|B1_part2 6.111.
- Control power (found / trials, Wilson 95%): B3 exact 0.64 (0.57-0.71, 106/165); B3 Beale slips 0.49 (0.42-0.57, 81/165); B1_part2 exact 0.44 (0.37-0.52, 73/165); B1_part2 Beale slips 0.18 (0.13-0.24, 29/165).
- Bands if null: B3: evidence against (exact), too weak to decide (slips); B1_part2: too weak to decide (exact), too weak to decide (slips).
- Real pass: 55 texts scanned; crossings: none.
- Largest real value per cell: quad|h1|B3 5.17 (threshold 7.0); quad|hs|B3 4.81 (threshold 7.0); gain|h1|B3 1.37 (threshold 2.497); gain|hs|B3 1.58 (threshold 2.838); quad|h1|B1_part2 4.98 (threshold 7.0); quad|hs|B1_part2 5.37 (threshold 7.0); gain|h1|B1_part2 1.36 (threshold 2.36); gain|hs|B1_part2 1.00 (threshold 2.256); ocr|both|B3 6.61 (threshold 13.913); ocr|both|B1_part2 6.57 (threshold 8.853); rz|hs|B3 4.50 (threshold 7.704); rz|hs|B1_part2 4.04 (threshold 6.111).

<!-- PART_B:end -->
