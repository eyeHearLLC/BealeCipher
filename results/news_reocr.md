Status: done (2026-12-10). Gate NOT met: projected natural B3 power 0.085 against the 0.50 needed. No bulk fetch is proposed, and no real cipher was scored. Band unchanged: too weak to decide.

# M8.83 (H301), phase 2: a fresh OCR of 22 Alexandria and Petersburg newspaper issues, 1801-1810 (pilot)

## Bottom line

- **A fresh tesseract OCR does no better than the archive's, because the archive's OCR is tesseract too.** The page images were read again with tesseract 5.5.5, and the same column reader was applied. That text changes the word count 7.80 times per 100 words (95% interval 6.92-9.00, 4,449 aligned words). The archive's text of the same 20 issues, measured the same way, gives 8.05 (7.45-9.76). The archive's own hOCR files name their engine: 2,212 of the 2,213 issues were read by tesseract 5.3.0, and one by ABBYY FineReader. In 4 of 10 hand-checked stretches the two texts make the same errors word for word.
- **Projected natural B3 power is 0.085** (17/200; 95% interval 0.054-0.132) at rz >= 7.34 when M8.44's synthetic arm is run at the measured rate. At the ends of the rate's interval it is 0.19 and 0.06. The gate asks for 0.50. B1 part 2 is projected at 0.00 (0/200, interval 0.00-0.019) at rz >= 7.77.
- **The hand check finds the automatic measure too kind, which makes the gap wider.** Counted by eye from the page images over 474 printed words, tesseract's rate is 10.8 per 100 words. The automatic count on the same windows is 6.6, because M8.44 does not count splits and merges whose pieces barely resemble the word. At the hand-scaled rate (12.7%) the projection is 0.005.
- **What the gate needs.** On the same arm, with tesseract's wrong-first-letter rate (10.5%), power crosses 0.50 only at about 3 word-count events per 100 words or fewer, and it levels off near 0.6. Reaching that would take a different reader: another OCR engine or a model trained on period type with the long s, not another pass of tesseract.
- **Band: too weak to decide.** This is unchanged for B3, B1 and B1 part 2 in these 2,213 issues (M8.44, M8.53, M8.64). The coordinator records the band.

## Question

M8.53 and M8.64 found the archive's OCR of these papers too noisy for a key search: held-out natural B3 power was 0.02 and 0.065, with 7.28 word-count events per 100 words even in printed column order. Would a fresh OCR of the page images, read in column order, lower the word-count error enough for M8.44's synthetic arm to project natural B3 power of at least 0.50? This pilot measures and projects. It scores no cipher.

## Pre-registration

The pre-registration was written and committed in 1228715 on 2026-12-10, before any page was read by tesseract. The full text follows, unchanged.

**Inputs.** The 22 approved JP2 zips (`data/raw/news_reocr.manifest.tsv`): 20 issues from M8.53's held-out half that reprint a reference text, and 2 *Petersburg Intelligencer* issues with no reference text. The zips are untrusted. Members are extracted by a `-I` Python process that accepts only regular `.jp2` files with plain names (no path separators, no `..`, no links), each under 200 MB, into `data/derived/news_reocr/img/<id>/`.

**OCR, fixed in advance.** tesseract 5.5.5 (leptonica 1.87.0, libopenjp2 2.5.4) with the installed `eng` model (sha256 `7d4322bd2a77...70b2`), `--oem 1 --psm 3 -l eng -c hocr_char_boxes=1`, hOCR output, and the JP2 page as served (no preprocessing). It runs from the shell with the image's folder as cwd, two pages at a time. One change is allowed. If a check by eye of the two Petersburg issues shows a gross failure (columns merged on whole pages, text unread), the page resolution or the segmentation mode may be changed once. The change is decided on those pages only and written here before any reference measurement. The Petersburg issues have no reference text, so no error can be measured on them.

**Reading order.** M8.53's frozen `columns_fix` reader (`beale/m853_news_columns.py`: `page_chains`, `column_spacing`, `page_columns_text`, `repair_line_ends`, then `period_units.ocr_running_text`) is imported unchanged and given tesseract's word boxes instead of the archive's. tesseract's own block order is the baseline. M8.80's rule was built for American Stories' article boxes, while M8.53's reader was built for these very pages, so M8.53's reader is the one used.

**Error measure.** M8.44's measure (`_news_index`, `_news_hits`, `_news_windows`, M8.53's `rate_summary`), unchanged. Each issue is compared with the reference M8.44 named for it. The measure counts word-count events (splits, merges, single drops and insertions, words in runs of three or more) per aligned reference word, in the 50-word windows where the two are clearly the same text. It also gives the wrong-first-letter rate and the event mix. The archive's OCR is measured by the same code on the same 20 issues (M8.53's stored windows for its `columns_fix` and archive-order texts). Results are reported per issue, title, title-year and pooled. The pooled rate's 95% interval comes from a bootstrap over issues (2,000 resamples, seed 883). In-order stretches (M8.44's rule) are reported beside it.

**Hand check.** Ten windows of 50 reference words, at most one per issue, drawn by seed 883 from tesseract's good windows. For each window the page image is viewed and three things are counted by hand: (a) word-count differences between the reference and what the page prints (edition differences, which the automatic measure charges to the OCR); (b) tesseract's word-count events; (c) the archive OCR's events. The automatic rate is the projection's input. If the hand-counted tesseract rate over the ten windows differs from the automatic rate on the same windows by more than 25%, a second projection is run at the automatic rate scaled by hand / automatic. Both are reported, and the gate stays on the first.

**Projection.** M8.44's synthetic arm (`cmd_controls`, arm `m_syn`), re-run with only the noise parameters replaced. A B3-shaped key has B3's numbers, homophones weighted like B3's, Beale-style slips at 5 in 81 ten-word intervals, and an English plaintext from M8.36's pool. The key is numbered on a clean slice of a pool book (M8.44's `pool(-6)`). It is re-noised by `newspapers.ocr_noise` at tesseract's measured pooled rate, wrong-first-letter rate and event mix, then spliced into one scan unit of a newspaper issue from M8.44's family (weighted by length, as in M8.44). M8.8's matcher (`m836b_ocr_tolerant._key_stats`) scans it, with a hyphenated word counted as one. Found means the key candidate (one that decodes at least 25% of the plaintext) has rz at or above the threshold.
- **B3:** 200 trials at the measured rate, and 100 at each end of the rate's bootstrap interval. The threshold is **rz >= 7.34**: M8.53's provisional threshold for this family of 2,213 issues in column order, K = 744,272, alpha = 0.01 family-wise. Power is also reported at 6.52 (M8.44's frozen threshold) and 8.385 (M8.64's).
- **B1 part 2:** 200 trials at the measured rate, threshold rz >= 7.77 (M8.44's frozen value; no newer value exists for this family).
- **Calibration:** 100 B3 trials at the archive OCR's rate measured here (column order), to show that the arm reproduces the low power M8.44 and M8.53 saw.
- **Power curve** (context only): B3, 60 trials at each of r = 0.5, 1, 1.5, 2, 3, 4, 6% events per word, with tesseract's measured wrong-first-letter rate and mix.
- **Natural check** (not the gate): M8.53's 27 held-out natural trials in the two pilot issues that print a whole B3 key span (V1096, V1365), with M8.53's seeds and ciphers, searched in tesseract's column-order text and compared with M8.53's 2/27 on the archive's text.
- Power intervals are Wilson 95%. Seeds are `default_rng([883, ...])`.

**Gate.** If the projected B3 power (pooled, point estimate, rz >= 7.34) is at least **0.50**, a bulk-fetch proposal with exact sizes and a subset option is written. Below 0.50 there is no proposal, and the newspapers stay too weak to decide. Either way nothing more is fetched, and no real cipher is scored. A projection is not a scan: a real pass would need its own null on the re-OCR text.

## Fetch

The 22 approved JP2 zips were fetched from archive.org between 2026-12-10 23:51 and 2026-12-11 01:22 UTC. The fetch made one request at a time with at least 1.2 s between requests, a generic User-Agent, https only and TLS verification on. Each URL was resolved with a HEAD request first, and every redirect stayed on archive.org. Transfers used `curl -C -`. Every file matched the manifest's exact size and the archive's md5, and its sha256 was recorded. The total was 3,323,603,134 bytes, as approved. The fetch log ends `FETCH COMPLETE`. Files are in `data/raw/news_reocr/<id>_<issue>/`, the manifest is `data/raw/news_reocr.manifest.tsv` and the log is `data/raw/news_reocr.fetch.log`. Each zip holds 4 pages: 88 JP2 pages in all, grayscale, 800 dpi, about 10,600 x 14,700 px.

## OCR and reading order

- tesseract ran on all 88 pages with the pre-registered settings, from the shell with each image folder as cwd and two pages at a time. No page failed. A page took about 25 s alone and about 65 s with two in parallel.
- **Check by eye (Petersburg, V3244 page 2).** Five columns were found. Nearly every word on the page was boxed, and a damaged patch of the paper was left unread. The text follows the columns (`eye/V3244_p1_boxes.png`, `eye/V3244_p1_zoom.png`). There was no gross failure, so the pre-registered settings were not changed.
- M8.53's column reader runs on tesseract's boxes without change. In-order stretches (M8.44's rule, the same 20 issues): tesseract in column order has a longest stretch of 1,538 words, 33% of stretch words in stretches of 975 or more, and 2 issues with such a stretch. The archive text in column order (M8.53) has 1,473 words, 18% and 1 issue. tesseract's own block order has 626 words and 0%. The reader does for tesseract's boxes what it did for the archive's.

## Measured OCR error (the 20 issues with a reference text)

Word-count events per aligned reference word, from M8.44's measure in the windows where the OCR and the reference are clearly the same text (`_good`). Only 5 of the 20 issues hold a reprint long and clean enough to give good windows (V0464, V0709, V1096, V1141, V1365). The other 15 reprint only short passages or none (as M8.53 found, most reprints are short).

| Text | Event rate | 95% interval (bootstrap over issues) | Wrong first letter | Words read exactly | Aligned words |
|---|---|---|---|---|---|
| **tesseract 5.5.5, column order** | **7.80%** | 6.92-9.00% | 10.54% | 61.2% | 4,449 |
| tesseract 5.5.5, its own block order | 7.74% | 7.33-9.83% | 8.09% | 63.6% | 1,938 |
| Archive (tesseract 5.3.0), column order (M8.53 `columns_fix`) | 8.05% | 7.45-9.76% | 9.87% | 60.4% | 3,306 |
| Archive, its own order | 9.50% | 7.19-9.97% | 6.78% | 63.0% | 1,726 |

The archive's column-order windows were recomputed from M8.53's text by this module and reproduce M8.53's stored figures exactly. Event mix in tesseract's column text, per aligned word: splits 4.47%, merges 2.92%, single drops 0.11%, single insertions 0.29%, runs 0.00%. Almost all events are splits and merges, as in the archive's text (4.27%, 3.02%).

**Per title and year** (column order; title-years with no good window are left out):

| Title-year | tesseract: rate (words) | Archive: rate (words) |
|---|---|---|
| *Alexandria Advertiser and Commercial Intelligencer* 1803 | 2.56% (117) | 10.11% (178) |
| *Alexandria Daily Advertiser* 1803 | 9.00% (200) | none |
| *Alexandria Daily Advertiser* 1805 | 7.17% (1,994) | 7.35% (1,605) |
| *Alexandria Daily Advertiser* 1806 | 10.33% (300) | 9.33% (150) |
| *Alexandria Daily Advertiser* 1807 | 8.27% (1,838) | 8.45% (1,373) |
| **By title:** *Advertiser and Commercial Intelligencer* | 2.56% (117) | 10.11% (178) |
| **By title:** *Daily Advertiser* | 7.94% (4,332) | 7.93% (3,128) |

The *Alexandria Daily Gazette* (1808-1810) and the AACI issues of 1801-1802 have no good window in either text. The two AACI 1803 figures rest on one issue and a few hundred words, so they do not differ meaningfully. Where both texts have more than 1,000 words (ADA 1805 and 1807) they agree within 0.2 points.

**The Petersburg Intelligencer** (no reference text) and a reference-free check on all 22 issues: the share of tokens of three letters or more that are dictionary words (the project's lexicon, f read as long s) is 0.735 for tesseract and 0.740 for the archive's plain text layer (medians over the 22 issues). For Petersburg it is 0.706 and 0.726 for tesseract against 0.699 and 0.711 for the archive. The new OCR reads these pages as well as the old one, and no better.

## Hand check (10 windows, page images viewed)

The windows were drawn by seed from tesseract's good windows. Only 5 issues have good windows, so the draw went round the issues twice (two windows each; see Deviations). Events were counted by eye against what the page prints, over the reference words the page prints. A word broken at a line end counts as one word, and so does a compound printed with a hyphen. Crops and the aligned words are in `data/derived/news_reocr/handcheck/`, and the counts are in `hand_counts.json`.

| | Printed reference words | tesseract events | Archive events | Automatic (tesseract, same windows) |
|---|---|---|---|---|
| Total | 474 | 51 (**10.8%**) | 78 (16.5%) | 33 / 500 words (6.6%) |
| Without window 6 | 424 | 47 (11.1%) | 49 (11.6%) | 29 / 450 (6.4%) |

- **Hand / automatic = 1.63.** M8.44's measure counts a split or merge only when the pieces resemble the word (`split`, `merge`), not when they do not (`split_bad`, `merge_bad`). In the two hardest windows (pen strokes across the page in V1141, faint print in V1365) most events are of the second kind. Because the ratio is above 1.25, the pre-registered second projection was run at 7.80% x 1.63 = 12.7%.
- **The two OCRs make the same mistakes.** In windows 2, 5, 7 and 8 the texts agree error for error: "aot more than two", "twe thirds", "praper", "depeed oa", "limitaare", "fii gate", "one merchant", "arm ed". tesseract 5.5.5 does better than 5.3.0 in only one window (6: the archive loses most of a passage crossed by pen strokes, which 5.5.5 reads). It does worse in a few words elsewhere.
- **Reference against print.** 30 of 500 reference words differ in word count from what the page prints. Window 0's paper quotes the message with 26 words left out and its own comment in their place. The page prints "two thirds" and "fellow citizens" as two words where the reference joins them, and once prints "of Mississippi" for "of the mississippi". The automatic measure charges such differences to the OCR. They are few beside the OCR's own events.

## Projection (M8.44's synthetic arm)

B3-shaped keys were re-noised at the given rate, wrong-first-letter rate and event mix, spliced into real newspaper issues and scanned with M8.8's matcher. Each cell shows found / trials, power and its Wilson 95% interval.

| Arm | Rate r | rz >= 7.34 (gate) | rz >= 6.52 | rz >= 8.385 | Key among candidates at any rz |
|---|---|---|---|---|---|
| **B3, tesseract measured (the gate)** | 7.80% | **17/200 = 0.085 (0.054-0.132)** | 44/200 = 0.22 | 4/200 = 0.02 | 164/200 |
| B3, lower end of the rate's interval | 6.92% | 19/100 = 0.19 (0.125-0.278) | 0.29 | 0.06 | |
| B3, upper end | 9.00% | 6/100 = 0.06 (0.028-0.125) | 0.15 | 0.01 | |
| B3, hand-scaled rate | 12.71% | 1/200 = 0.005 (0.001-0.028) | 0.035 | 0.005 | |
| B3, archive's column-order rate (calibration) | 8.05% | 9/100 = 0.09 (0.048-0.162) | 0.15 | 0.01 | 86/100 |
| **B1 part 2, tesseract measured** | 7.80% | rz >= 7.77: **0/200 = 0.00 (0.00-0.019)**; at 7.0: 0/200 | | | |

- **Calibration.** At the archive's rate the arm gives 0.15 at 6.52. M8.44's synthetic arm gave 0.19 pooled at its own (higher) newspaper rates, so the arm is reproduced. The synthetic arm is still more hopeful than the natural trials, which found 0.02 (M8.53) and 0.065 (M8.64), because it places the key in perfect order with no losses at column breaks.
- **Power curve** (B3, tesseract's wrong-first-letter rate 10.5% and mix; 60 trials each; at rz >= 7.34): r = 0.5%: 0.63; 1%: 0.62; 1.5%: 0.48; 2%: 0.60; 3%: 0.52; 4%: 0.25; 6%: 0.22. The curve is noisy at 60 trials. It crosses 0.50 near r = 3% and levels off near 0.6, held down by the wrong first letters. The measured 7.8% lies far to the right of the crossing.

**Natural check** (M8.53's 27 held-out trials in V1096 and V1365: same seeds, same ciphers, same starts). In tesseract's column-order text the key is found 0/27 at rz >= 7.34 (1/27 at 6.52) and recovered at any rz in 11/27, with a median rz of 4.22. M8.53's archive column-order text gave 2/27 (3/27 at 6.52) and 12/27, with a median of 3.82. There is no gain.

## Gate

**Not met.** Projected B3 power is 0.085 (17/200, interval 0.054-0.132) at rz >= 7.34, and the gate asks for 0.50. The interval of the rate gives 0.06-0.19, and the hand-scaled rate gives 0.005. B1 part 2 is projected at 0.00. **No bulk-fetch proposal is written.** Nothing beyond the 22 approved files was fetched, and no real cipher was scored. The newspapers stay **too weak to decide** for B3, B1 and B1 part 2.

For the record, should a better reader ever be tested: all 2,213 issues as JP2 zips come to 352,960,619,781 bytes. The 135 issues that reprint a reference text come to 19,724,314,673 bytes (`results/manifests_m882_m884.md`). Both figures are context only; nothing is proposed.

## What would change this

- **A different reader, not another tesseract pass.** The archive's text is already tesseract (5.3.0) on these images, so a pass of 5.5.5 with default settings reproduces it. A test worth a new pilot would use an engine or model trained on early nineteenth-century type with the long s, a page-level vision model, or tesseract fine-tuned on hand-corrected lines from these papers. It would need to bring word-count events below about 3 per 100 words and the wrong-first-letter rate well under 10%. That is a new workstream with its own pre-registration. Those 88 pages are already on disk and would serve as its test bed with no further download.
- A matcher that tolerates the OCR's splits and merges better would help both texts equally (M8.64 tried one: 0.065).

## Deviations from the pre-registration

1. **Hand check: two windows per issue, not one.** Only 5 issues have good tesseract windows, so the seeded draw went round the 5 issues twice to reach the 10 windows the plan names (`handcheck_windows`).
2. **Measure on 5 of 20 issues.** The other 15 have no good window, so the measured rates rest on 5 issues (4,449 aligned words for tesseract, 3,306 for the archive). The bootstrap over issues is the honest interval for that.
3. **The OCR loop was paused once** (2026-12-10 19:06-19:08) so that the calibration arm could run without exceeding two heavy processes. No page was affected.
4. **The fetch's first start failed** before any transfer: zsh expanded an unquoted `=https`. The script was fixed and restarted. The log records both, and no file was requested twice.

## Files

- Code: `beale/m883_news_reocr.py` (`extract`, `parse`, `text`, `measure`, `summarize`, `archive_rates`, `handcheck`, `project`, `natural`, `report`); `beale/m883_fetch.sh` (fetch); `beale/m883_ocr.sh` (tesseract from the shell); `beale/m883_run.sh` (two workers).
- `results/news_reocr.json`: every figure above, the pre-registration, per-issue and per-title-year rates, and the dictionary shares.
- `data/raw/news_reocr.manifest.tsv`, `data/raw/news_reocr.fetch.log` (tracked); `data/raw/news_reocr/` (zips, untracked).
- `data/derived/news_reocr/` (untracked): `img/`, `hocr/`, `lines/`, `text/tess_cols|tess_plain/`, `order_*.jsonl`, `windows_*.jsonl`, `measure.json`, `archive_rates.json`, `proj_*.jsonl`, `natural.part*.jsonl`, `handcheck/` (crops, `hand_counts.json`), `eye/`, `run.log`. `preregistration.json` was committed by force.
- To reproduce: `beale/m883_fetch.sh`, `beale/m883_ocr.sh` (extracts, then OCRs), then `parse`, `text`, `measure`, `archive_rates`, `handcheck` (and score `hand_counts.json` by eye), `summarize`, `beale/m883_run.sh project --arm <each arm>`, `beale/m883_run.sh natural`, `report`. Every Python process runs with `-I`.
