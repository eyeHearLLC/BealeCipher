Status: stage A done (2026-12-06); gate NOT met: held-out natural B3 power 4/200 = 0.02 against the 0.50 needed; stopped before stage B; no real cipher scored.

# M8.53 (H271), stage A: the Alexandria and Petersburg newspapers of 1801-1810 read in column order

## Bottom line

- **The column reader restores the reading order on most pages, and the gate is not met.** Read from the archive's word boxes, the 67 held-out issues follow their reference text in order: the longest in-order stretch is 1,473 words (plain text layer, same issues: 691), 10.4% of the reference words in stretches lie in stretches of 975 or more (plain layer: 0.0%), and none in a stretch of 2,906.
- **Natural B3 power on the held-out half: 4/200 = 0.02** (95% interval 0.01-0.05) at the provisional threshold rz >= 7.34; the same ciphers in the archive's own order: 0/200 = 0.00; M8.44's natural arm in these issues: 1/78 = 0.01. The gate asks for 0.50.
- **What holds the power down is the OCR of the words, not their order any more.** Inside the stretches the word count still changes 7.28% of the time (plain layer 9.71%), 37% of the aligned words are not read exactly, and whole passages of 100 to 300 words at the head and foot of columns are unreadable in the OCR.
- **Band if the workstream stops here: too weak to decide**, for B3 and, with it, B1 and B1 part 2 (their keys are longer). The gate decision is the coordinator's to record.

## Question

M8.44 scanned the plain text layer of 2,213 issues of the Alexandria and Petersburg papers of 1801-1810 and found that the layer reads across the columns of a page, so that a key counted down a printed column could not be followed (natural power 0.00-0.01). The Internet Archive also serves, for every issue, the OCR's word and character boxes (chOCR, source S79). Stage A asks: can the printed reading order be rebuilt from those boxes, and does the OCR-tolerant matcher then see a B3-shaped key planted on a text the issue really prints? Stage B (the scan of the real ciphers) starts only if held-out natural B3 power is at least 0.50.

## Design

- **Input.** The 135 chOCR files of tier pilot (the issues in which M8.44 found a reprint of a reference text), all marked verified in the fetch log. Tier rest was not read. The files are parsed with the standard library's `html.parser` (no DTD, no external entity, no network), in processes started with `-I`.
- **Split.** numpy default_rng([853, 0]).permutation of the verified pilot ids in sorted order; the first ceil(n/2) are the development half: 68 development issues, 67 held out (the ids are in the JSON).
- **Reader** (built and tuned on the development half only):
  1. *Gutters from word boxes.* The brief names line boxes; on many pages, above all in 1807-1810, the OCR's own lines run across two to five columns (seen in development issues of 1807-1810), so the gutters are taken from the word boxes instead. A page is cut into bands about six lines tall; in each band the x-positions that no word covers form white runs; runs of 8 px up to three word heights that line up from band to band form a chain; a chain that holds 30% of the page's bands and spans 40% of its height is a gutter. A gutter is followed through its own pieces, so a leaning or bowed page is cut along its gutters, not along a vertical.
  2. *Column spacing per issue.* The gutter-to-gutter spacing that explains the most distances between neighboring chains of all pages of the issue (18% to 22% of the page width in every development issue). Chains closer than 0.55 spacings to a stronger one are dropped. Where two chains lie two or more spacings apart, or words lie beyond the place of the next gutter outside the outermost chain, the missing gutter is put where the fewest word boxes straddle a line parallel to its neighbors, within 8% of a spacing of its expected place. The edge of the facing page and the binding so become columns of their own and cannot mix into the lines of a real column.
  3. *Order.* Words go to the column that holds the middle of their box; a word box that reaches over a gutter is cut between its characters (the chOCR file gives every character's box) when both parts are words. Inside a column the pieces of the OCR's lines are sorted top to bottom after the page's lean is taken out; pieces at one height are one line, read left to right. Columns left to right, pages in file order.
  4. *Line ends.* Marks without a letter or digit before the first or after the last word of a line (column rules read as `|` or `!`) are dropped, since they stop the hyphen join. Line-end hyphens are joined and lines of numerals dropped exactly as in M8.44 (`period_units.ocr_running_text`).
  5. *Line-end repair* (reader `columns_fix`, the final one): a hyphen followed or preceded by other marks is read as a hyphen; where the OCR lost the hyphen or read it as a stop, comma or colon, the two pieces are joined if the next line starts in lower case, the joined form is a dictionary word of five letters or more (the project's lexicon, `data/derived/doi_printings/lexicon.txt`; f also tried as long s) and the two pieces are not both words.
- **Baseline.** `archive`: blocks, lines and words in the order of the hOCR file, with the same hyphen join. `columns` is the reader without step 5.
- **Measures**, each against the reference M8.44 named for the issue (the one with the most shared rare 5-grams in the plain layer), with M8.44's code imported unchanged: shared 5-grams (`_news_hits`, f and s as one letter), in-order stretches (`news_order_stats`' rule: OCR gap of at most 250 words, offset change of at most 40), event rate per aligned reference word in the windows where the two are clearly the same text (`_news_windows`, `rates`). M8.44's stretch rule ends a stretch at any shared 5-gram that points elsewhere in the reference (a phrase used twice), so a second measure, `runs`, applies the same limits but lets such a 5-gram pass.
- **Reader freeze.** The reader's code hash and its development figures were written to `data/derived/news_columns/reader_frozen.json` at 2026-12-06 20:48:22 and committed (2737606) before any held-out issue was read by it (held-out texts built before the freeze: 0). The held-out commands refuse to run if that code changes.

## The reader on the pages

All 135 pilot issues, 545 pages: gutters per page {'0': 9, '3': 60, '4': 261, '5': 195, '6': 20} (a page with no gutter is read as one column, top to bottom); 1,613 gutters from chains and 706 placed by the best-cut rule; 692 word boxes cut at a gutter; 9 page(s) with a measured lean above 0.02 (a lean that large is more likely a bad chain than a real one, see the check by eye). Line-end repairs: {'hyphen_read_as_a_mark': 1502, 'hyphen_with_marks': 2959, 'hyphen_lost': 603}.

### Check by eye of six pages

Six pages drawn by seed (three issues of each half, one page each). The page images are not part of the approved download, so the check is of drawings made from the word boxes (each word a box colored by its column, gutters as red lines, every tenth line numbered in reading order; `data/derived/news_columns/eye/`) and of the first and last lines of every column. **Five of six pages are sound; one fails.**

- `V0731:1` (issue:page): development; five columns and a sliver of the facing page at the left. Three gutters come from chains and two from the best-cut rule; all five red lines run down the white between the columns for the whole height, and the sliver is a column of its own (38 words). The line numbers run down each column in turn.
- `V1408:0` (issue:page): development; a front page, four columns under a masthead, with the facing page's edge at the left (327 words, its own column). Two gutters from chains, three placed by best cut (17, 23 and 3 word boxes straddle them, of about 600 words per column); the cuts follow the gutters, and the few masthead words are cut into the columns they stand over.
- `V2024:2` (issue:page): development; four columns on a page that leans (the gutters move about 25 px to the left from top to bottom of the drawing); one gutter from a chain, two by best cut. The lines follow the lean. Near the top a few wide word boxes of the third column reach over the line into the fourth.
- `V0256:3` (issue:page): held out; four columns and a strip at the right edge; all four gutters from chains, in the white for the whole height; reading order column by column.
- `V1866:0` (issue:page): held out; a front page, and a failure. Two weak chains (six and four pieces) gave a lean of 0.038, about ten times the usual, and the two gutters placed from them at the left lean with it: they cut through the first and second columns over part of the height, so lines of those two columns are mixed. The two gutters at the right are sound. The reader was already frozen and was not changed.
- `V2114:2` (issue:page): held out; four columns and the facing page's edge at the left; four gutters from chains, straight and in the white for the whole height; reading order column by column.

What the drawings cannot show: whether the OCR read the words rightly, and whether an article jumps to another page. The sample lines are poor OCR throughout (for example `ee A mont onthe iy & for approved i mf idorsea't eeed`).

## Held-out figures

67 held-out issues, each against the reference it reprints. "Plain layer (M8.44)" is M8.44's own stored record for these 67 issues; "archive order" is the same OCR read from the hOCR file in the archive's block order, and reproduces it.

| Measure | M8.44, all 135 issues (as published) | Plain layer (M8.44), held-out 67 | Archive order, held-out | Columns, held-out | **Columns with line-end repair, held-out** |
|---|---|---|---|---|---|
| Longest in-order stretch (words) | 769 | 691 | 691 | 1,405 | **1,473** |
| Median over issues of the longest stretch | 64 | 65 | 65 | 91 | **94** |
| Reference words in stretches | 41,751 | 22,767 | 22,767 | 27,497 | **27,799** |
| Share of them in stretches of 150+ | 41.2% | 43.2% | 43.2% | 59.6% | **59.0%** |
| Share in stretches of 975+ | 0.0% | 0.0% | 0.0% | 8.7% | **10.4%** |
| Share in stretches of 2,906+ | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** |
| Issues with a stretch of 975+ | 0 | 0 | 0 | 2 | **2** |
| Longest run (second measure) | 1,233 | 1,003 | 1,003 | 2,701 | **2,701** |
| Share of run words in runs of 975+ | 9.5% | 3.6% | 3.6% | 22.3% | **23.7%** |
| Issues with a run of 975+ | 3 | 1 | 1 | 4 | **4** |
| Aligned words in clear windows | 14,779 | 8,540 | 8,540 | 13,531 | **13,609** |
| Event rate inside stretches | 9.75% | 9.71% | 9.71% | 7.59% | **7.28%** |
| Wrong first letter | 7.76% | 8.52% | 8.52% | 9.08% | **9.18%** |
| Words read exactly | 59% | 59% | 59% | 63% | **63%** |

Event mix per aligned word, final reader (plain layer in brackets): splits 3.77% (3.45%), merges 2.87% (3.29%), single drops 0.13% (0.95%), single insertions 0.34% (0.62%), words in runs of three or more dropped or inserted 0.17% (1.39%). The drops and runs of the plain layer were column jumps and are gone; the splits and merges are the OCR's and remain. The split rate is higher than in the plain layer; in the one development issue traced, that was because a word broken at a line end is now followed by its own second half, where the plain layer followed it with a word of the next column (counted there as a drop or a merge).

**Why the median longest stretch stays low (94 words).** Most of the 135 issues reprint only a short passage of their reference (a quotation, a paragraph of a message). On the held-out half 11 of 67 issues print a passage long enough to hold a B3 key (975 words with shared 5-grams in each third); on the development half 8 of 68. M8.44's median of 64 measured the length of the reprints as much as the order of the columns.

**What still breaks a stretch** (seen on the development half, by tracing stretches to page and column): the text now runs from column to column in reference order, but at the foot of one column and the head of the next the OCR is often unreadable, and 100 to 300 reference words are missing between the last shared 5-gram of one column and the first of the next; and inside a column the word count changes at the event rate above.

Development half, for comparison (the reader was tuned on it): longest stretch 1,691 (archive order 769), share in stretches of 975+ 7.1% (0.0%), event rate 7.46% (9.81%).

## Provisional null and threshold (B3-shaped synthetic ciphers; no real cipher)

- **How it was built.** `newspapers_scan.synth_cipher` (B3's length and number distribution, an English plaintext, Beale-style slips, keyed on a pool book that the issues do not reprint; M8.44's null pool) scanned by the matcher over the rebuilt text of each of the 135 pilot issues, with a hyphenated word counted as one word and as two, 5 different ciphers each.
- **Size.** 1,350 unit scans, 211,960 candidates. Stage B's B3 family would be 2,213 issues x 2 conventions = 4,426 units, K = 744,272 windows (sized from M8.44's word counts of the same issues; tier rest was not read). The null is 30% of that unit count, but drawn from 135 issue texts, each scanned ten times with different ciphers. M8.44's B3 null was 632 units for 6,318.
- **Threshold.** GPD above the 99th percentile, alpha = 0.01 over K: point 6.50, bootstrap upper 95% 7.34; the null's own highest rz is 5.51 (five highest unit maxima [5.505, 5.266, 5.046, 4.921, 4.893]). **Provisional threshold: rz >= 7.34**, the larger of the upper 95% value and the null's maximum (M8.44's lesson: its B1 threshold came out below chance where the fitted value lay below the null's own maximum; here it lies above). M8.44's frozen B3 threshold was 6.52.
- **Provisional** because the stage-B rule also asks for one seeded shuffle of each real cipher over every unit, with the threshold raised to its maximum. That scan was left out here: stage A was told to score no cipher, shuffled or not, against these texts.

## Natural control for B3 (the gate)

M8.44's natural arm: a B3-shaped key (B3's length, homophones weighted like B3's numbers, an English plaintext, slips at 5 in 81 ten-word intervals) is numbered on the reference text from a place where the issue is known to print the whole key span, and searched in the issue's text. Starts are taken from M8.44's stored record of shared 5-grams in the plain layer, so the trials do not depend on this reader: 11 held-out issues with 1,281 possible starts. 200 trials, each an issue drawn at random and then a start; hyphenated = 1. Found: a candidate whose decode matches at least 25% of the planted plaintext has rz at or above the threshold. The same cipher is searched in the archive-order text of the issue.

| Text | Found / trials at the provisional threshold | Power (95% interval) | At M8.44's 6.52 | At 7.0 | Key recovered at any rz | Median rz of recovered keys |
|---|---|---|---|---|---|---|
| **Columns with line-end repair, held-out (the gate)** | 4/200 | 0.02 (0.01-0.05) | 8/200 = 0.04 | 4/200 = 0.02 | 61/200 | 3.97 |
| Archive order, held-out, same ciphers | 0/200 | 0.00 (0.00-0.02) | 1/200 = 0.01 | 1/200 = 0.01 | 25/200 | 2.81 |
| Plain layer, M8.44's own trials in these issues | 1/78 (at 6.52) | 0.01 (0.00-0.07) | 1/78 | - | - | - |
| Columns with line-end repair, development half (not the gate) | 6/200 | 0.03 (0.01-0.06) | 11/200 | 7/200 | 104/200 | 4.01 |
| Archive order, development half | 0/200 | 0.00 (0.00-0.02) | 3/200 | 1/200 | 39/200 | 3.19 |

Per held-out issue, found / trials (final reader): V0227 0/17, V0356 0/17, V0410 1/20, V0627 0/17, V0658 0/27, V1096 2/13, V1325 0/17, V1365 0/14, V2179 0/16, V2227 0/28, V2332 1/14. The power rests on 11 issues, and the trials within an issue share its pages, so the interval above (which treats the trials as independent) is too narrow.

## Gate

**Not met.** Held-out natural B3 power is 4/200 = 0.02 at rz >= 7.34 (family-wise alpha = 0.01 over K = 744,272); the gate asks for at least 0.50. No choice of threshold changes this: with no threshold at all, the key is among the candidates in 61 of 200 trials (0.30). Stage B was not started. By the brief the workstream stops at **too weak to decide**; the coordinator records the decision.

## What would raise it

Measured here:

- Column order alone moved the natural power from 0.00 to 0.02 and the share of keys recovered at any rz from 25/200 to 61/200. Order is no longer the main loss.
- The event rate inside stretches is 7.28%. M8.44's synthetic arm (a key in perfect order, re-noised at 6.4% to 13.6%) found 0.05 to 0.45 of B3 keys per title-year of these papers, 0.19 pooled; its book groups reach 0.73 and 0.92 in the natural arm at event rates of 1.4% and 0.8%, and 0.17 at 2.2%. So even a perfect reader would leave this OCR below the gate.

Inferred, not measured:

- **Word repair with a dictionary.** Splits and merges are 91% of the remaining events. Joining two neighboring tokens that are not words but form one, and cutting a token that is two words, could remove a large part of them; the line-end repair here did that for line ends only and took the rate from 7.59% to 7.28%. Whether the rate can reach the 1% to 1.5% at which the matcher has shown power is not known; the wrong-first-letter rate (9.2%) would stay.
- **A matcher that re-synchronizes.** The unreadable passages at column ends cost a key its count for good. A statistic that scores the part of a key lying inside one column, or that allows one free offset per column break, would not need 975 words in a row. That is a new statistic with its own null, not a setting of the present one.
- **The leaning-gutter failure** seen on one of six pages can be fixed (take the lean of a placed gutter from the page's strong chains only when they agree, else zero). It would help the pages it spoils and is small beside the two points above.
- A second OCR of the page images would address all of it; by the brief it is not proposed (about 240 MB per issue).

## Deviations from the brief

1. **Gutters from word boxes, not line boxes.** The OCR's lines cross columns on many pages; the brief's line-box distribution would have found no gutter there. Line boxes are used only to keep the words of one OCR line together inside a column.
2. **A fifth step, line-end repair with the project's lexicon**, beyond "line-end hyphens joined". It was built and chosen on the development half; the reader without it is reported beside it.
3. **The provisional null has no shuffled real cipher** (see above), and scans each pilot issue ten times with different synthetic ciphers because only the 135 pilot issues may be read in this stage.
4. **Natural trials are placed from M8.44's record** of the plain layer, 200 on the held-out half, drawn per issue and then per start; hyphenated = 1 only. A development-half run of the same design is reported and is not part of the gate.
5. **The check by eye is of drawings of the boxes**, since the page images were not downloaded.
6. **A second order measure (`runs`)** is reported beside M8.44's stretches.
7. **Stage B's family size** is taken from M8.44's word counts of the plain layer, not from tier rest.
8. The hOCR cache was built twice (the second time keeping character positions); both times from the pilot tier only. No network request was made and the running download was not touched.

## What would change the verdict

- A text of these issues with an event rate near 1% (a new OCR, or a repair that is shown on held-out reprints to get there), read in column order by this reader.
- A matcher statistic that survives a lost passage at each column break, with a null and a natural control of its own.
- More natural trials would narrow the interval but not move the estimate across 0.50: the key is recovered at all in 61 of 200 trials.

## Files

- Code: `beale/m853_news_columns.py` (`split`, `parse`, `text`, `order`, `freeze_reader`, `render`, `null`, `natural`, `report`); runner `beale/m853_run.sh` (two workers).
- `results/news_columns.json`: every figure above, the split, the reader's constants, the null, the trials' summary.
- `data/derived/news_columns/` (untracked): `split.json` and `reader_frozen.json` (both committed by force), `lines/` (box cache), `text/<reader>/` (rebuilt texts), `order_<reader>.jsonl`, `windows_<reader>.jsonl`, `null/`, `null.part*.jsonl`, `natural_<half>.part*.jsonl`, `eye/`, `run.log`.
- To reproduce: `split`, `beale/m853_run.sh parse`, `text` and `order` for each reader and half, `freeze_reader`, `beale/m853_run.sh natural --half held`, `beale/m853_run.sh null`, `beale/m853_run.sh natural --half dev`, `report`; every Python process with `-I`.
