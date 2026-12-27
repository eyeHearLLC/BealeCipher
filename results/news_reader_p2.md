Status: done (2026-12-26). No key in the 2,213 Alexandria and Petersburg newspaper issues of 1801-1810 read with Apple Vision. Too weak to decide for B3 (natural power 0.315), B1 part 2 (0.005) and B1 (0.150). Thresholds and power frozen in f89f218 (2026-12-26 02:45:58 UTC) before any real cipher was scanned; real pass 02:46-03:34 UTC.

# M8.85 phase 2 (H303): the 2,213 Alexandria and Petersburg newspaper issues of 1801-1810 read with Apple Vision

## Result

**No find.** Every real cipher was scanned over all 4,426 units (2,213 issues x 2 hyphen conventions); no unit maximum reached its frozen threshold, so A2 and A4 had nothing to read (`data/derived/news_reader_p2/a2.json` is empty).

| Cipher | Threshold | Best real unit (rz) | Where | Natural power | Synthetic power | Band |
|---|---|---|---|---|---|---|
| B3 | 7.831 | 6.498 | V0325, hyphenated word = one word | 0.315 | 0.680 | too weak to decide |
| B1 part 2 (`B1[206:]`) | 6.752 | 5.269 | V0661, hyphen splits | 0.005 | 0.025 | too weak to decide |
| B1 | 7.031 | 6.573 | V0397, hyphenated word = one word | 0.150 | 0.345 | too weak to decide |

For scale, the shuffled real ciphers reached 6.324 (B3), 5.378 (B1 part 2) and 6.372 (B1) over the same units: the real B3 and B1 maxima sit a little above those, B1 part 2's below, and all well under their thresholds. Apple Vision reads these pages at 3.02 events per 100 words, against the archive's 7.37, which lifts the synthetic B3 power from M8.83's 0.085 to 0.68; the natural arm, the one the band uses, reaches 0.315. A cleaner reader (phase 1 measured Claude vision at 1.40 on 30 windows; it would send the images out, about $1,490 at batch prices) or a longer reference-text sample would be what moves these bands.

Coverage: every issue of the 2,213 (the 22 pilot issues and the 2,191 fetched), every page, in `av_cols` column order, both hyphen conventions, M8.44's scan units and M8.8's matcher. Not covered: other reading orders, issues outside these two runs, the tesseract layout (`tess_av`), language correction.

## Question

Phase 1 (`results/news_reader.md`) found that Apple Vision, built into macOS, reads these pages well enough that a B3 key scan would project natural power 0.675 (synthetic arm), against tesseract's 0.085. Phase 2 reads all 2,213 issues with Apple Vision in column order, measures the error rate on the issues that reprint a reference text, runs M8.53's held-out natural check, sets thresholds from a null on the new text, freezes them, and only then scans B3, B1 part 2 and B1.

## Pre-registration

Written 2026-12-13, before any page was read by this pipeline and before any issue outside M8.83's 22 was fetched. The machine-readable copy is `data/derived/news_reader_p2/preregistration.json` (committed by force).

**Inputs.** The 22 issues held since M8.83 (88 page images; 20 with a reference text), and the other 2,191 issues' `_jp2.zip` from archive.org (`data/raw/news_reader_p2.planned_manifest.tsv`, 349,637,016,647 bytes, approved 2026-12-13), the 115 tier-pilot issues (those that reprint a reference text) first.

**Reader.** Apple Vision (`VNRecognizeTextRequest`, revision 3, accurate, en-US, language correction off: phase 1's `apple_vision`), `beale/m885p2_vision.swift`, run from the shell outside the command sandbox. No image leaves this Mac.

**Layout, decided on the 22 pilot issues only.**
- `av_cols` (the default): Vision reads each whole page as a grid of tiles (core about 2,600 x 2,900 px, 450 px margin; a word belongs to the tile whose core holds the middle of its box). Its word boxes, in M8.53's cache shape, go into M8.53's frozen `columns_fix` reader and M8.44's running-text join. Character middles inside a word are spread evenly over its box.
- `tess_av`: tesseract's segmentation. M8.83's `tess_cols` lines are grouped into blocks of consecutive lines on one page (at most 20 lines), each cropped as phase 1 cropped and read by Vision, lines in block order, then the same repair and join. In bulk this needs tesseract on every page (about 25 s a page).
- Measure: M8.83's (M8.44's `_news_windows`; pooled event rate over good windows; wrong-first-letter rate; bootstrap over issues, seed 883), on the 20 reference issues.
- **Rule: `av_cols` unless `tess_av`'s pooled event rate is strictly lower.** The choice is written to `data/derived/news_reader_p2/layout.json` and here before any reference-text issue outside the pilot is read.

**Error rate.** With the chosen layout, M8.83's measure on every reference-text issue (the 135 of tier pilot): pooled rate, wrong-first-letter rate, mix, bootstrap interval over issues, per title-year; tesseract and the archive beside it where they exist.

**Projection.** M8.83's synthetic arm (M8.44's `m_syn`) at the measured rate, wrong-first-letter rate and mix: B3, B1 part 2 and B1, 200 trials each, seeds `default_rng([8852, 3, arm, trial])`; found at the frozen thresholds, and at 7.34 / 7.77 for comparison with phase 1.

**Natural check, before any real scoring.** M8.53's held-out design: its `natural_candidates('held')`, 200 trials with M8.53's seeds `default_rng([853, 2, 0, trial])` (so M8.53's ciphers and starts), each searched in the new text (hyphenated word = one word) with M8.8's matcher over M8.44's units. Found: key candidate rz at or above the frozen B3 threshold (also reported at 7.34, against M8.53's 4/200).

**Null and thresholds.** One family per cipher (B3; B1 part 2 = `B1[206:]`; B1 whole, key length up to its largest number, 2,906): all 2,213 issues x 2 hyphen conventions x M8.44's scan units, K counted from the new text once every issue is read. Synthetic null: `newspapers_scan.synth_cipher` shaped like each cipher, scanned with `NP.issue_scan` over a seeded sample of 300 issues (`default_rng([8852, 5])`), both conventions, 2 ciphers per unit. Shuffle check (M8.82's lesson), pre-registered and run before the real pass: one seeded shuffle of each real cipher (`default_rng([8852, 9, cipher index])`) over every unit. **Threshold per cipher: the largest of the GPD upper 95% value at α = 0.01 over K, the synthetic null's maximum, and the shuffled cipher's maximum over the family.** Thresholds, natural and synthetic power and K go into this report and `frozen.json` and are committed ("M8.85: phase 2 threshold and control power frozen before the real newspaper pass") before any real cipher is scanned.

**Real pass.** Each cipher over every unit, both conventions. Any unit maximum at or above its threshold goes to A2 (M8.44's `cmd_a2` method; Amendment 3's slip-tolerant route does not apply to this statistic) and A4 (triage tags, key span read by eye), then the rest of the acceptance rule.

**Bands.** By `results/acceptance_rule.md` C: closed at power 0.80 or more, evidence against 0.50-0.80, too weak below 0.50. For B3 the band uses the natural power (the lower of natural and synthetic). B1 and B1 part 2 use the synthetic arm where no natural start exists, and say so.

**Disk and politeness.** archive.org: one request open at a time across both workstreams, at least 1 s apart, generic User-Agent, https with TLS verification, exact size and md5 checked, resumable. No request before `data/derived/ia_t2/FETCH_COMPLETE` or `FETCH_SKIPPED` exists. One issue's pages extracted at a time and deleted after reading; zips kept; the jobs stop if free space falls under 60 GB.

## Layout decision (22 pilot issues, 2026-12-13)

Both layouts were read on M8.83's 88 page images (Vision about 12-16 s a page in page mode) and measured on the 20 reference issues, as registered. **Choice by the frozen rule: `av_cols`**, since `tess_av`'s rate is not lower. Written to `data/derived/news_reader_p2/layout.json` before any reference-text issue outside the pilot was read (none had been fetched).

| Layout | Events / 100 words | 95% interval (issues) | Wrong first letter | Words read exactly | Aligned words | Issues with good windows | Longest in-order stretch | Share of stretch words in stretches of 975+ |
|---|---|---|---|---|---|---|---|---|
| **`av_cols`** (Vision's boxes, M8.53's reader) | **4.51** | 3.92-6.30 | 4.59% | 73.7% | 4,676 | 7 | 1,037 | 9.7% |
| `tess_av` (tesseract's lines, Vision reads blocks) | 5.29 | 3.61-6.32 | 4.54% | 74.3% | 4,655 | 6 | 798 | 0.0% |
| tesseract 5.5.5, column order (M8.83, same issues) | 7.80 | 6.92-9.00 | 10.54% | 61.2% | 4,449 | 5 | 1,538 | |

`av_cols` event mix: splits 55%, merges 35%, drops 5%, insertions 6%. Its rate (4.51) and wrong-first-letter rate (4.59%) are close to phase 1's window estimate for Apple Vision (gate rate 4.48%, 3.49%), now measured over whole issues with Vision's own layout.

## Error rate on the 135 reference-text issues (macOS 27.3, `av_cols`; 2026-12-26 01:47 UTC)

From `data/derived/news_reader_p2/measure.json`: pooled **3.02 events per 100 words**, wrong first letter 4.03%, 79.0% of words read exactly, 27,829 aligned words, 41 issues with good windows. The archive's own text on the same issues: 7.37 events per 100 words (wrong first letter 8.26%, 65.1% exact); M8.83's tesseract on its 5 issues: 7.80. In-order stretches of reference text: 3,973 stretches, longest 1,821 words; 14.4% of stretch words are in stretches of 975 or more (6 issues), none reaches 2,906, so B1 whole has no natural start of full length.

## Frozen thresholds and control power (before the real pass)

Frozen 2026-12-26 02:45 UTC in `data/derived/news_reader_p2/frozen.json` (module sha256 `f702ed78…`), before any real cipher was scanned in this family. Family: all 2,213 issues x 2 hyphen conventions = 4,426 units per cipher. Threshold by the registered rule: the largest of the GPD upper 95% value at α = 0.01 over K, the synthetic null's maximum, and the shuffled real cipher's maximum.

| Cipher | K | GPD upper 95% | Synthetic null max (300 issues) | Shuffled cipher max (4,426 units) | **Threshold** | Natural power | Synthetic power | Band if no find |
|---|---|---|---|---|---|---|---|---|
| B3 | 755,608 | 7.831 | 5.874 | 6.324 | **7.831** | 0.315 (63/200; 0.255-0.382) | 0.680 (136/200) | too weak to decide |
| B1 part 2 (`B1[206:]`) | 613,173 | 6.752 | 4.683 | 5.378 | **6.752** | 0.005 (1/200) | 0.025 (5/200) | too weak to decide |
| B1 | 613,173 | 7.031 | 5.888 | 6.372 | **7.031** | 0.150 (30/200) | 0.345 (69/200) | too weak to decide |

No shuffled unit reached its GPD value. B3 at phase 1's 7.34 for comparison: natural 0.36 (72/200), synthetic 0.735 (147/200). The natural check is M8.53's held-out design in the new text: a cipher is encoded from a reference text an issue reprints, at a held-out start, and searched for in that issue's 27.3 text (11 eligible issues for B3; 6 for B1 part 2 and B1, whose longer keys fewer reprints cover; B3 uses M8.53's own seeds and starts). The band uses the lower of the two arms, as registered; the natural arm is about half the synthetic one for every cipher.

## Deviations

1. **Duplicate words removed (found on V0236 before any measurement).** Vision sometimes returns the same words in two overlapping observations, inside one tile or from two tiles at a boundary, so they were kept twice ("of of our our"). A word whose box overlaps a word already kept from another observation by half the smaller box or more is now dropped (`dedupe_tiles`). The same rule is applied to `tess_av`'s crops. It was added after the pre-registration commit and before either layout was measured.
2. **One page read before the pre-registration** (V1096 page 2, page mode, a timing test of the Swift tool). It was not measured and was read again by the pilot run.
3. **A smoke test touched the real ciphers on two pilot issues (2026-12-13, my error).** To check the code end to end, every stage was run on V1096 and V1365 in a scratch folder, and that included `scan`, which scores the real B3, B1 part 2 and B1. One number was seen (B3, hyphenated word = one word, V1096: unit maximum rz 2.272, far below any threshold in this family's range) and the scratch folder was deleted at once, unread otherwise. No threshold existed then and none has been set since; the threshold rule is fixed in the committed pre-registration and does not depend on real scores. The real pass will rescan these two issues like every other.
4. **Every issue re-read on one macOS (2026-12-22).** After a restart the Mac ran macOS 27.3 (build 26C62); 2,175 issues, the 22 pilot issues among them, had been read on 27.2. With the same settings (revision 3, accurate, en-US, language correction off) the update changes the words read: page 0000 of V2309, read again, agreed with its 27.2 reading at a word-sequence ratio of 0.924 (2,516 against 2,517 words, 153 differing spans), while two 27.3 readings of that page were identical. The update also makes two Vision processes at once fail (`e5rtError`). No reference, null, control or real number had been computed. So the 27.2 readings were set aside unread (`vision_macos27.2/`, `text_macos27.2/`, `text_meta_macos27.2.jsonl`, `read_done_macos27.2/`, `read_macos27.2.log`) and every issue, pilot issues included, is read again on 27.3 with one worker (`READ_WORKERS`, default 1). The layout choice (`av_cols`, made on the 27.2 pilot readings) stands. Every later measurement, the reference error rate included, uses only the 27.3 text; the read log records the macOS version and build at each start.
5. **Page-image zips deleted after reading (2026-12-25).** The pre-registration said the zips would be kept. With free space at 64 GB (the growth came from outside this job), the zips of the 1,775 issues already read on 27.3 were deleted, about 258 GB. No measurement uses the images: every stage after reading uses only the 27.3 text and Vision JSON, which are kept. `data/raw/news_reader_p2.manifest.tsv` (exact sizes and md5) and the fetch log stay, so any issue's images can be fetched again. The remaining 416 issues' zips are kept for now.

## How to resume (jobs are resumable; a session restart kills them)

1. **Fetch:** `beale/m885p2_fetch.sh` (outside the command sandbox, or with archive.org reachable). It waits, checking every 5 minutes, for `data/derived/ia_t2/FETCH_COMPLETE` or `FETCH_SKIPPED`, then fetches in manifest order (115 reference issues first, 16,611,757,857 bytes), md5 and size checked. Progress: `data/raw/news_reader_p2.fetch.log` (ends `FETCH COMPLETE` or `STOPPED: ...`), verified rows in `data/raw/news_reader_p2.manifest.tsv`. Rerun the same command after any stop.
2. **Read:** `beale/m885p2_read.sh`, outside the command sandbox (Apple Vision). Two workers; each verified zip is extracted, read page by page, turned into text, and its images deleted. Progress: `data/derived/news_reader_p2/read.log`, one marker per issue in `read_done/`. Ends `READ COMPLETE` when all 2,213 are read. Rerun after any stop.
3. When all 135 reference issues are read: `beale/m885p2_analyze.sh ref` (error rate, projections, natural check), then write those numbers here.
4. When all 2,213 are read: `beale/m885p2_analyze.sh family` (null, shuffle check, `frozen.json`). Write the frozen thresholds and power here, **commit** with the subject `M8.85: phase 2 threshold and control power frozen before the real newspaper pass`, and only then `beale/m885p2_analyze.sh scan` (real pass and A2).
5. `touch data/derived/news_reader_p2/STOP` stops every job after its current unit. Both shell jobs stop by themselves if free space falls under 60 GB.

Cost measured on the pilot: Vision about 12-16 s a page (two workers), so about 15-20 h for all 8,764 new pages; the fetch sets the pace (M8.83 managed 0.61 MB/s, which would mean about 160 h). The matcher scans an issue in under a second per cipher, so the null, shuffle check and real pass take a few hours.

## Files

- Code: `beale/m885p2_manifest.py` (manifest from cached metadata), `beale/m885p2_vision.swift` (Apple Vision, page and crops modes), `beale/m885p2_news.py` (layout decision, extract, text, measure, projection, natural, null, shuffle, freeze, scan, A2), `beale/m885p2_pilot.sh`, `beale/m885p2_fetch.sh`, `beale/m885p2_read.sh`, `beale/m885p2_analyze.sh`.
- `data/raw/news_reader_p2.planned_manifest.tsv` (2,191 rows), `data/raw/news_reader_p2.manifest.tsv` and `.fetch.log` (as fetched); zips in `data/raw/news_reader_p2/<issue>/` (untracked).
- `data/derived/news_reader_p2/`: `preregistration.json` and `layout.json` (committed by force), `pilot/` (both layouts' Vision output, texts, windows), `vision/<issue>/` (page JSONs, gzip), `text/av_cols/`, `read.log`, `run.log`.
