Status: done (2026-12-06 00:43). 76 items, 17,827,957 words scanned; no candidate at or above any frozen threshold. Thresholds frozen in commit 658797b (2026-12-06T00:25:43-05:00).

# M8.36 (H252): key scan of the targeted period works from the Internet Archive

## Bottom line

- **No find.** Nothing in the 76 texts (17,827,957 words) reaches a frozen threshold in any family. The highest word-count value is z 6.051 (B3, T039) against 7.863; its decode is not English.
- **Every group and cipher is 'too weak to decide'.** With Beale-like slips the planted key is found 42 times in 456 for B3 (0.09), 0 in 456 for B1 and 1 in 456 for B1 part 2. This scan closes nothing.
- **The OCR is the limit.** Measured against clean copies, these text layers change the running word count 2.1 times per 100 words, and 7.6% of first letters differ at the aligned position (pooled over 3,165,870 aligned words; edition differences are in both figures). An exactly counted key is found 152 times in 152 with no OCR noise and 58 in 304 (0.19) under these items' OCR noise (B3).
- **Coverage gained:** eight of the coverage estimate's nine missing staples are now scanned in a printing of 1801-1822, at that power. Hening volumes 3 and 4 are still not held: the four unlabeled scans are volumes 6, 10, 11 and 13.
- **Next step that would change this:** M8.8's OCR-tolerant matcher on the same texts (last section).

## Question

Is B3, B1 or B1 part 2 a book cipher keyed on one of the 76 period printings fetched as source S67: the household and school staples the coverage estimate found missing, devotional books, *Niles' Weekly Register* for 1817-22, Hening's and Shepherd's Virginia statutes, western travel, and the *Southern Historical Society Papers* of 1876-85? The texts are uncorrected OCR, so the second question is how much such a scan can see.

## Design

- **Texts.** The `_djvu.txt` layer of each item. Removed before scanning: Google's preface page and the 'Digitized by Google' line on each page (the scanner's, not the printer's). Kept as the OCR gives them: running heads, signature marks, marginal notes (in Hening the side notes are run into the text lines).
- **Scans** (`period_corpora.scan_doc`, kind `ia_txt`, as M8.7): `gutenberg_scan.score_body` (quadgram and alphabet walk; hyphenated word = 1 and = 2 words), a third convention with line-end pieces separate, `letter_scan.score_letters`, printed-line units (continuous; restart at the top), H235 item numbers.
- **Reading rules added here** (`period_units` rules on units built from the OCR lines): paragraph blocks; dictionary entries (the two Johnsons); numbered sections (statutes); numbered stanzas and verses (devotional); lines, blocks and entries restarting per section; word counts restarting at the top of the text and at each section (weekly issue of *Niles'*, statute chapter or act, psalm or hymn), from the heading and from the first line after it.
- **Slip refinement** (`drift_refine`) of each item's top 3 raw starts, B3 and B1 part 2, both hyphen conventions, items of 20,000 words or more.
- **OCR error** by aligning each item to the clean copies the project holds (`edition_drift`'s aligner), stretch by stretch. An event is a change of the running word offset; edition differences count.
- **Controls**: natural (key numbered on the clean copy, found in the OCR text), synthetic (item re-noised at its rates), and unit streams.

## Step 0: the texts

76 items, **17,827,957 words** with a hyphenated word counted as one (17,930,721 counted as two; 18,245,514 with line-end pieces separate), 80,962,237 letters. Every item is long enough to key B3 (975 words) and B1 (2,906 words).

| Group | Items | Words | Sections found | Entries found |
|---|---|---|---|---|
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | 19 | 2,618,113 | 0 - | 43,638 |
| Devotional | 8 | 792,828 | 1,683 piece | 13,375 |
| Niles' Weekly Register, vols. 12-22 | 11 | 6,067,435 | 281 issue | 0 |
| Virginia statutes and journal | 19 | 4,978,868 | 4,865 chapter | 15,249 |
| Western travel | 6 | 735,540 | 0 - | 0 |
| Southern Historical Society Papers, vols. 1-13 | 13 | 2,635,173 | 0 - | 0 |

**The four unlabeled Hening scans.** Read from each scan's title page, the council's certificate and the signature marks:

| Item | Identifier | Title-page line (OCR) | Front matter | Signature marks (volume: count) | Volume |
|---|---|---|---|---|---|
| T045 | `statutesatlarge01henigoog` | VOLUME X | Tenth  Volnme | {'10': 35, '9': 1, '1': 1} | **10** |
| T046 | `statutesatlarge02henigoog` | VOLUME XUI | None | {'13': 31} | **13** |
| T047 | `statutesatlarge00virggoog` | VOLUME VL | Sixth  volume | {'6': 29, '5': 1} | **6** |
| T048 | `statutesatlarge13unkngoog` | VOLUME XL | Blerenth  Volume | {'11': 21, '9': 1} | **11** |

By eye: T045 is volume X (Richmond: George Cochran, 1822), T046 volume XIII (Philadelphia: Thomas DeSilver, 1823; the OCR reads 'XUI'), T047 volume VI (Richmond: Franklin Press, 1819), T048 volume XI (Richmond: George Cochran, 1823; the OCR reads 'XL'). None is volume 3 or 4, so **volumes 3 and 4 of Hening are not in this set**; volumes 6, 10, 11 and 13 are held twice (second copies, used below to measure OCR error and available for rule A5). The labeled volumes agree with their labels (title line, certificate ordinal and signature marks; `step0.json`). One date differs from the manifest: T044 (`statutesatlargeb02virg`, volume 2) is the second edition, New York: R. & W. & G. Bartow, 1823, by its title page, not the Richmond printing of 1810.

## OCR error (measured before any scoring)

Rates per word of the item: **events** (changes of the running offset against the clean copy: a split or merged word, a dropped or added word, a running head, an edition difference) and **wrong initials** (words whose first letter differs at the aligned position). A clean copy that is another edition overstates the OCR error; a second scan of the same volume gives the sum of two scans' errors and is halved.

| Group | Items measured | Words aligned | Events per word | Wrong initials | Line events per line (lines aligned) |
|---|---|---|---|---|---|
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | 12 of 19 | 786,264 | 2.12% | 8.79% | 3.46% (11,750) |
| Devotional | 8 of 8 | 381,963 | 2.37% | 10.45% | 3.95% (37,764) |
| Niles' Weekly Register, vols. 12-22 | 10 of 11 | 78,290 | 1.46% | 3.63% | unmeasured |
| Virginia statutes and journal | 8 of 19 | 1,623,751 | 1.62% | 5.94% | 0.84% (143,827) |
| Western travel | 3 of 6 | 295,602 | 4.22% | 10.46% | 1.04% (21,021) |
| Southern Historical Society Papers, vols. 1-13 | 0 | - | unmeasured | unmeasured | unmeasured |
| All 76 | 41 of 76 | 3,165,870 | 2.07% | 7.56% | 1.55% (214,362) |

Clean copies found in the project: Evans-TCP earlier editions (English Reader 1799 and 1800, Columbian Orator 1797, American Preceptor, Seasons 1788, Notes on Virginia 1794, Weems 1800, Watts's Psalms 1785, Methodist Discipline 1787, New-England Primer 1727), ECCO-TCP (Seasons 1735), Gutenberg (Jefferson's *Writings* vol. 8, which holds the *Notes*; Watts's *Psalms* and *Hymns*; the Church of England prayer book; Coues's Pike; Brackenridge's *Journal*), and for reprints the King James Bible, the Declaration, the Constitution and the presidential messages of M8.8. **Not found:** Gutenberg has no Thomson *Seasons* and no Weems *Washington* (the brief expected them), and nothing for Murray's *Grammar*, the two Johnson dictionaries, the two *Whole Duty* books, Daboll, the statutes, the House journal or the *Southern Historical Society Papers*. Those items take a pooled rate and are marked unmeasured.

## Pre-registration (frozen 2026-12-06 00:25:35 EST, before any real cipher was scored on these texts)

Frozen file: `data/derived/period_targets_scan/frozen.json` (untracked folder; its content is also in `results/period_targets.json` under `frozen`). Targets: B3 (618 numbers, largest 975); B1 (520, largest 2,906); B1's numbers <= 1312, the length of Beale's Declaration numbering; B1 part 2 = `B1[206:]` (314 numbers). `B1[207:]` is the same sequence less its first number, so at every start its decode is B1 part 2's less one letter; it is not scanned separately. B1 part 1 = `B1[:206]` enters the alphabet-walk statistic only.

**Thresholds** (family-wise alpha = 0.01):

- **Word counts** (sliding quadgram and alphabet walk; hyphenated word = 1 and = 2 words; line-end pieces separate) and **letter counts**: z >= **7.863**. Rule, written before the null was read: max(7.0, the null's z at 0.01 expected exceedances), 7.0 being M8.7's and the Gutenberg scan's threshold. The null on this corpus, 6 rounds of shuffled B3, B1, B1 <= 1312 and B1 part 2 through every item and stream (304,090,052 starts per round): family maximum 6.961 (per round: 6.961, 6.221, 6.187, 6.049, 6.527, 6.36); tail fit 7.863. The null tail here is heavier than the Gutenberg scan's (this set holds dictionaries, tables and indexes), so 7.0 would not hold family-wise alpha = 0.01 on these texts and the fitted value is the threshold.
- **Alphabet walk.** No null was run for the alphabet-walk statistic on these texts; it takes the word threshold. Dictionaries, indexes and other alphabetical lists produce alphabet walks by construction (acceptance rule A4 and B3), and this set holds two dictionaries and an index in most volumes. An alphabet-walk value above the threshold is therefore recorded with its tags as a possible construction source (claim type B, which needs rule B2, not run here) and is not a decipherment candidate.
- **Unit families**, calibrated on these texts with `period_corpora.null_family`'s method (M8.7's unit thresholds belong to other texts, so they are not reused):

| Family | Hypotheses (B3 / B1 part 2) | Threshold B3 | Threshold B1 part 2 |
|---|---|---|---|
| printed line, continuous | 2,142,702 / 1,997,802 | 7.029 | 6.818 |
| printed line, restart at the top or per section | 409 / 129 | 4.28 | 4.232 |
| paragraph block, continuous | 460,172 / 331,580 | 5.54 | 6.223 |
| paragraph block, restart | 101 / 62 | 4.0 | 4.0 |
| word count restarting at the top or per section (both hyphen conventions) | 5,949 / 2,420 | 4.347 | 4.399 |
| entry / numbered section / stanza, continuous | 52,908 / 40,141 | 4.762 | 4.411 |
| entry / numbered section / stanza, restart | 11 / 5 | 4.0 | 4.0 |

- **Slip refinement** (`drift_refine`; items of >= 20,000 words; the top 3 raw starts per item, target and hyphen convention; K = 444): gain >= 2.57 (B3), 2.299 (B1 part 2).
- **H235 item numbers**: p <= 0.01 / number of item-run tests in this pass.
- Sections are: weekly issues (*Niles'*), chapters and acts (statutes), psalms and hymns (devotional). Entries are: dictionary entries (the two Johnsons), numbered sections (statutes), numbered stanzas or verses (devotional).

**Control power** (planted keys with Beale-style slips, 5 in 81 ten-word intervals, and homophones weighted like the target's numbers; 6 per item, target and arm). Found: best start within 12 words of the true start has z >= the word threshold, or is among the item's top 3 raw starts and refines to gain >= the gain threshold (B3, B1 part 2; items of >= 20,000 words). Units: z >= the family threshold within 3 units of the true start.

| Group | Items | Words | Cipher | Found / trials = power (95% interval) | Items with a natural control | Words closure-eligible | Band if nothing crosses |
|---|---|---|---|---|---|---|---|
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | 19 | 2,618,113 | B3 | 9/114 = 0.08 (0.04-0.14) | 12 of 19 | 38% | too weak to decide |
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | 19 | 2,618,113 | B1 (whole) | 0/114 = 0.00 (0.00-0.03) | 11 of 19 | 35% | too weak to decide |
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | 19 | 2,618,113 | B1 part 2 | 0/114 = 0.00 (0.00-0.03) | 11 of 19 | 35% | too weak to decide |
| Devotional | 8 | 792,828 | B3 | 4/48 = 0.08 (0.03-0.20) | 8 of 8 | 100% | too weak to decide |
| Devotional | 8 | 792,828 | B1 (whole) | 0/48 = 0.00 (0.00-0.07) | 5 of 8 | 64% | too weak to decide |
| Devotional | 8 | 792,828 | B1 part 2 | 0/48 = 0.00 (0.00-0.07) | 5 of 8 | 64% | too weak to decide |
| Niles' Weekly Register, vols. 12-22 | 11 | 6,067,435 | B3 | 10/66 = 0.15 (0.08-0.26) | 9 of 11 | 79% | too weak to decide |
| Niles' Weekly Register, vols. 12-22 | 11 | 6,067,435 | B1 (whole) | 0/66 = 0.00 (0.00-0.06) | 7 of 11 | 62% | too weak to decide |
| Niles' Weekly Register, vols. 12-22 | 11 | 6,067,435 | B1 part 2 | 1/66 = 0.01 (0.00-0.08) | 7 of 11 | 62% | too weak to decide |
| Virginia statutes and journal | 19 | 4,978,868 | B3 | 9/114 = 0.08 (0.04-0.14) | 8 of 19 | 38% | too weak to decide |
| Virginia statutes and journal | 19 | 4,978,868 | B1 (whole) | 0/114 = 0.00 (0.00-0.03) | 8 of 19 | 38% | too weak to decide |
| Virginia statutes and journal | 19 | 4,978,868 | B1 part 2 | 0/114 = 0.00 (0.00-0.03) | 8 of 19 | 38% | too weak to decide |
| Western travel | 6 | 735,540 | B3 | 2/36 = 0.06 (0.01-0.18) | 3 of 6 | 65% | too weak to decide |
| Western travel | 6 | 735,540 | B1 (whole) | 0/36 = 0.00 (0.00-0.10) | 2 of 6 | 50% | too weak to decide |
| Western travel | 6 | 735,540 | B1 part 2 | 0/36 = 0.00 (0.00-0.10) | 2 of 6 | 50% | too weak to decide |
| Southern Historical Society Papers, vols. 1-13 | 13 | 2,635,173 | B3 | 8/78 = 0.10 (0.05-0.19) | 0 of 13 | 0% | too weak to decide |
| Southern Historical Society Papers, vols. 1-13 | 13 | 2,635,173 | B1 (whole) | 0/78 = 0.00 (0.00-0.05) | 0 of 13 | 0% | too weak to decide |
| Southern Historical Society Papers, vols. 1-13 | 13 | 2,635,173 | B1 part 2 | 0/78 = 0.00 (0.00-0.05) | 0 of 13 | 0% | too weak to decide |
| All 76 | 76 | 17,827,957 | B3 | 42/456 = 0.09 (0.07-0.12) | 40 of 76 | 50% | too weak to decide |
| All 76 | 76 | 17,827,957 | B1 (whole) | 0/456 = 0.00 (0.00-0.01) | 33 of 76 | 42% | too weak to decide |
| All 76 | 76 | 17,827,957 | B1 part 2 | 1/456 = 0.00 (0.00-0.01) | 33 of 76 | 42% | too weak to decide |

By arm, all items pooled (natural: key numbered on the clean copy; synthetic: the item re-noised at its rates; noslip: the same with an exactly counted key, so OCR noise only; exact: no slips, no noise):

| Arm | B3 | B1 (whole) | B1 part 2 |
|---|---|---|---|
| natural | 23/240 = 0.10 (0.07-0.14) | 0/198 = 0.00 (0.00-0.02) | 1/198 = 0.01 (0.00-0.03) |
| synthetic | 42/456 = 0.09 (0.07-0.12) | 0/456 = 0.00 (0.00-0.01) | 1/456 = 0.00 (0.00-0.01) |
| noslip | 58/304 = 0.19 (0.15-0.24) | 1/304 = 0.00 (0.00-0.02) | 4/304 = 0.01 (0.01-0.03) |
| exact | 152/152 = 1.00 (0.97-1.00) | 152/152 = 1.00 (0.97-1.00) | 152/152 = 1.00 (0.97-1.00) |

Unit streams (key numbered on the item's own unit stream, the stream re-noised at the item's line rates):

| Group | Unit | B3 | B1 part 2 | Band if nothing crosses (B3 / B1 part 2) |
|---|---|---|---|---|
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | line | 0/76 = 0.00 (0.00-0.05) | 0/76 = 0.00 (0.00-0.05) | too weak to decide / too weak to decide |
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | para | 0/72 = 0.00 (0.00-0.05) | 0/28 = 0.00 (0.00-0.12) | too weak to decide / too weak to decide |
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | entry | 0/8 = 0.00 (0.00-0.32) | 0/8 = 0.00 (0.00-0.32) | too weak to decide / too weak to decide |
| Devotional | line | 0/32 = 0.00 (0.00-0.11) | 0/24 = 0.00 (0.00-0.14) | too weak to decide / too weak to decide |
| Devotional | para | 0/24 = 0.00 (0.00-0.14) | 0/16 = 0.00 (0.00-0.19) | too weak to decide / too weak to decide |
| Devotional | entry | 0/16 = 0.00 (0.00-0.19) | 0/8 = 0.00 (0.00-0.32) | too weak to decide / too weak to decide |
| Niles' Weekly Register, vols. 12-22 | line | 1/44 = 0.02 (0.00-0.12) | 0/44 = 0.00 (0.00-0.08) | too weak to decide / too weak to decide |
| Niles' Weekly Register, vols. 12-22 | para | 0/44 = 0.00 (0.00-0.08) | 0/44 = 0.00 (0.00-0.08) | too weak to decide / too weak to decide |
| Virginia statutes and journal | line | 7/76 = 0.09 (0.04-0.18) | 1/76 = 0.01 (0.00-0.07) | too weak to decide / too weak to decide |
| Virginia statutes and journal | para | 12/76 = 0.16 (0.09-0.26) | 1/76 = 0.01 (0.00-0.07) | too weak to decide / too weak to decide |
| Virginia statutes and journal | entry | 0/12 = 0.00 (0.00-0.24) | - | too weak to decide / - |
| Western travel | line | 0/24 = 0.00 (0.00-0.14) | 0/24 = 0.00 (0.00-0.14) | too weak to decide / too weak to decide |
| Western travel | para | 0/24 = 0.00 (0.00-0.14) | 0/8 = 0.00 (0.00-0.32) | too weak to decide / too weak to decide |
| Southern Historical Society Papers, vols. 1-13 | line | 1/52 = 0.02 (0.00-0.10) | 0/52 = 0.00 (0.00-0.07) | too weak to decide / too weak to decide |
| Southern Historical Society Papers, vols. 1-13 | para | 0/52 = 0.00 (0.00-0.07) | 0/40 = 0.00 (0.00-0.09) | too weak to decide / too weak to decide |
| All 76 | line | 9/304 = 0.03 (0.02-0.06) | 1/296 = 0.00 (0.00-0.02) | too weak to decide / too weak to decide |
| All 76 | para | 12/292 = 0.04 (0.02-0.07) | 1/212 = 0.01 (0.00-0.03) | too weak to decide / too weak to decide |
| All 76 | entry | 0/36 = 0.00 (0.00-0.10) | 0/16 = 0.00 (0.00-0.19) | too weak to decide / too weak to decide |

**Band rule.** Per group and cipher, from the pooled control power (natural control where the item has one, else synthetic): closed needs power >= 0.80 AND at least 80% of the group's words in closure-eligible items (a natural control, or a synthetic control at a rate measured on that item and <= 1.25%); power >= 0.80 without that, or 0.50-0.80: evidence against; below 0.50: too weak to decide. Unit families: the same with the line rate (eligible only where the line rate was measured). Any z, unit z or gain at or above its threshold is a candidate, not a find: it is recorded with its decode and goes to acceptance rule A2 (held-out halves) and then A3-A7.

## Result

All 76 items scanned (0 errors, 0 too short). Candidates logged for the record (near a threshold): 4. **At or above a frozen threshold: 0**; H235 flags: 0 of 0 tests (p* = 1.00e-02). Alphabet-walk values at or above the threshold (possible construction sources, not decipherment candidates; see the frozen rule): 0.

**H235 made no test here:** its detector needs a run of 300 or more consecutively numbered items, and found none in any of the 76 texts (Watts numbers psalms to 150 and hymns to 150, 170 and 45 within three books; the statutes number chapters per session). Hymn and psalm numbers are therefore not tested as item numbers. A count of whole psalms and hymns cannot key either cipher in these books in any case: the two Watts volumes hold 757 and 540 headed pieces, and B3's largest number is 975. The stanza and verse streams (the 'entry' unit of the devotional group) and the printed lines were scanned.

Highest value per family and cipher (over all groups), with the frozen threshold:

| Family | Cipher | Best | Threshold | Item | Group |
|---|---|---|---|---|---|
| alpha | B1 part 1 | 5.649 | 7.863 | T060 `statutesatlarge00shepgoog` | va_law |
| alpha | B1 part 2 | 5.639 | 7.863 | T053 `statutesatlargeb09virg` | va_law |
| alpha | B3 | 5.726 | 7.863 | T075 `southernhistoric8188sout` | shsp |
| alpha_eol | B1 part 2 | 5.664 | 7.863 | T059 `statutesatlargeo02virg` | va_law |
| alpha_eol | B3 | 5.661 | 7.863 | T078 `southernhistoric1118sout` | shsp |
| alpha_hs | B1 part 2 | 6.058 | 7.863 | T049 `statutesatlargeb05virg` | va_law |
| alpha_hs | B3 | 5.983 | 7.863 | T043 `statutesatlargeb01invirg` | va_law |
| letters | B1 part 2 | 5.868 | 7.863 | T062 `b29318129` | travel |
| letters | B3 | 6.094 | 7.863 | T062 `b29318129` | travel |
| quad | B1 (whole) | 5.483 | 7.863 | T062 `b29318129` | travel |
| quad | B1 numbers <= 1312 | 5.435 | 7.863 | T062 `b29318129` | travel |
| quad | B1 part 2 | 5.575 | 7.863 | T062 `b29318129` | travel |
| quad | B3 | 5.771 | 7.863 | T039 `nilesweeklyregis1918balt` | niles |
| quad_eol | B1 part 2 | 5.407 | 7.863 | T062 `b29318129` | travel |
| quad_eol | B3 | 6.051 | 7.863 | T039 `nilesweeklyregis1918balt` | niles |
| quad_hs | B1 part 2 | 5.514 | 7.863 | T062 `b29318129` | travel |
| quad_hs | B3 | 5.774 | 7.863 | T039 `nilesweeklyregis1918balt` | niles |
| refine_gain | B1 part 2 | 1.281 | 2.299 | T026 `bookofcommonpray01epis` | devotional |
| refine_gain | B3 | 1.328 | 2.57 | T066 `travelsininterio1817brad` | travel |
| unit_entry_cont | B1 part 2 | 2.922 | 4.411 | T025 `carefullys00watt` | devotional |
| unit_entry_cont | B3 | 3.899 | 4.762 | T024 `psalmdavm00tt` | devotional |
| unit_entry_restart | B1 part 2 | 1.504 | 4.0 | T011 `johnsonsdictiona00jo` | staple |
| unit_entry_restart | B3 | 1.591 | 4.0 | T011 `johnsonsdictiona00jo` | staple |
| unit_line_cont | B1 part 2 | 5.144 | 6.818 | T075 `southernhistoric8188sout` | shsp |
| unit_line_cont | B3 | 5.493 | 7.029 | T062 `b29318129` | travel |
| unit_line_restart | B1 part 2 | 3.308 | 4.232 | T062 `b29318129` | travel |
| unit_line_restart | B3 | 3.425 | 4.28 | T062 `b29318129` | travel |
| unit_para_cont | B1 part 2 | 5.03 | 6.223 | T059 `statutesatlargeo02virg` | va_law |
| unit_para_cont | B3 | 4.796 | 5.54 | T027 `bookcommonpraye00firgoog` | devotional |
| unit_para_restart | B1 part 2 | 3.338 | 4.0 | T062 `b29318129` | travel |
| unit_para_restart | B3 | 2.156 | 4.0 | T059 `statutesatlargeo02virg` | va_law |
| word_restart | B1 part 2 | 3.04 | 4.399 | T034 `nilesweeklyregis1418balt` | niles |
| word_restart | B3 | 2.631 | 4.347 | T043 `statutesatlargeb01invirg` | va_law |

### Candidates at or above a threshold

None.

### Best candidate below the thresholds, per cipher (word counts)

- B3: z 6.051 (quad_eol) at word 182861 of T039 `nilesweeklyregis1918balt` (Niles' Weekly Register, vol. 19; 487,236 words); decode `toftfttstotfttoittssgostsotossosoosottttsofottaatotttootttofosshssdosiacttolosto`.
- B1 (whole): z 5.483 (quad) at word 2528 of T062 `b29318129` (Pike, An Account of Expeditions to the Sources of the Missis; 185,645 words); decode `shfostebeeoraeaesoeeeoaiayrfaeeoaretcberacvssepoggeweeekraeesshseaoleesetseeclae`.
- B1 part 2: z 5.575 (quad) at word 2511 of T062 `b29318129` (Pike, An Account of Expeditions to the Sources of the Missis; 185,645 words); decode `tatseoapoessettiheasegeasaafoaotaohbermefeoosrasoeseosesaarbretpepaenaoteasootos`.

## Bands

With nothing at or above a threshold, the band per group and cipher is the frozen one:

| Group | B3 | B1 (whole) | B1 part 2 | Printed-line count, B3 / B1 part 2 |
|---|---|---|---|---|
| Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems) | too weak to decide (0.08) | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.0) / too weak to decide (0.0) |
| Devotional | too weak to decide (0.08) | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.0) / too weak to decide (0.0) |
| Niles' Weekly Register, vols. 12-22 | too weak to decide (0.15) | too weak to decide (0.00) | too weak to decide (0.01) | too weak to decide (0.023) / too weak to decide (0.0) |
| Virginia statutes and journal | too weak to decide (0.08) | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.092) / too weak to decide (0.013) |
| Western travel | too weak to decide (0.06) | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.0) / too weak to decide (0.0) |
| Southern Historical Society Papers, vols. 1-13 | too weak to decide (0.10) | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.019) / too weak to decide (0.0) |
| All 76 | too weak to decide (0.09) | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.03) / too weak to decide (0.003) |

## Per item

Error: events per word / wrong initials (m = measured on this item, p = pooled, unmeasured). Power: found / trials for B3, B1, B1 part 2 (n = natural control, s = synthetic). Best z: the highest word-count quadgram z over ciphers and conventions.

| Item | Identifier | Group | Year | Words | Error | Power B3 | Power B1 | Power B1 part 2 | Best z | Band (B3 / B1 / B1 part 2) |
|---|---|---|---|---|---|---|---|---|---|---|
| T003 | `englishreaderor09murrgoog` | staple | 1815 | 97,413 | 2.38% / 17.33% m | 1/6 n | 0/6 n | 0/6 n | 4.49 | too weak to decide / too weak to decide / too weak to decide |
| T004 | `englishreaderorp1816inmurr` | staple | 1816 | 96,917 | 1.76% / 4.51% m | 0/6 n | 0/6 n | 0/6 n | 4.40 | too weak to decide / too weak to decide / too weak to decide |
| T005 | `murraylindley00murrrich` | staple | 1810 | 103,983 | 2.12% / 8.79% p | 0/6 s | 0/6 s | 0/6 s | 4.67 | too weak to decide / too weak to decide / too weak to decide |
| T006 | `englishgrammara16murrgoog` | staple | 1817 | 108,557 | 2.12% / 8.79% p | 1/6 s | 0/6 s | 0/6 s | 4.70 | too weak to decide / too weak to decide / too weak to decide |
| T007 | `columbianoratorc01bing` | staple | 1811 | 96,516 | 1.68% / 9.94% m | 0/6 n | 0/6 n | 0/6 n | 4.16 | too weak to decide / too weak to decide / too weak to decide |
| T008 | `columbianoratorc00bing` | staple | 1817 | 95,814 | 1.53% / 3.74% m | 1/6 n | 0/6 n | 0/6 n | 4.56 | too weak to decide / too weak to decide / too weak to decide |
| T009 | `americanprecepto00bing` | staple | 1811 | 81,869 | 1.69% / 10.30% m | 1/6 n | 0/6 n | 0/6 n | 4.54 | too weak to decide / too weak to decide / too weak to decide |
| T010 | `americanprecept03binggoog` | staple | 1817 | 87,395 | 3.40% / 9.07% m | 0/6 n | 0/6 n | 0/6 n | 4.45 | too weak to decide / too weak to decide / too weak to decide |
| T011 | `johnsonsdictiona00jo` | staple | 1810 | 204,451 | 2.12% / 8.79% p | 0/6 s | 0/6 s | 0/6 s | 4.01 | too weak to decide / too weak to decide / too weak to decide |
| T012 | `dictionaryofengl00john` | staple | 1813 | 820,915 | 2.12% / 8.79% p | 0/6 s | 0/6 s | 0/6 s | 4.30 | too weak to decide / too weak to decide / too weak to decide |
| T013 | `wholedutyofmanla00alle` | staple | 1821 | 136,731 | 2.12% / 8.79% p | 0/6 s | 0/6 s | 0/6 s | 4.42 | too weak to decide / too weak to decide / too weak to decide |
| T014 | `newwholedutyofma00tren` | staple | 1809 | 201,162 | 2.12% / 8.79% p | 0/6 s | 0/6 s | 0/6 s | 4.19 | too weak to decide / too weak to decide / too weak to decide |
| T015 | `season00tho` | staple | 1810 | 49,865 | 1.82% / 3.84% m | 0/6 n | 0/6 n | 0/6 n | 5.23 | too weak to decide / too weak to decide / too weak to decide |
| T016 | `seasonswithcastl00thom` | staple | 1817 | 55,725 | 1.31% / 2.83% m | 3/6 n | 0/6 n | 0/6 n | 5.14 | evidence against / too weak to decide / too weak to decide |
| T017 | `notesonstateofvirg00jeff` | staple | 1801 | 89,768 | 1.51% / 8.17% m | 1/6 n | 0/6 n | 0/6 n | 4.44 | too weak to decide / too weak to decide / too weak to decide |
| T018 | `notesonstatevir02jeffgoog` | staple | 1803 | 90,253 | 3.54% / 14.32% m | 1/6 n | 0/6 n | 0/6 n | 4.12 | too weak to decide / too weak to decide / too weak to decide |
| T019 | `lifeofgeo00weem` | staple | 1809 | 78,147 | 2.86% / 8.45% m | 0/6 n | 0/6 s | 0/6 s | 4.36 | too weak to decide / too weak to decide / too weak to decide |
| T020 | `lifeofgeorgewash00weem_0` | staple | 1816 | 73,227 | 3.39% / 8.93% m | 0/6 n | 0/6 n | 0/6 n | 4.57 | too weak to decide / too weak to decide / too weak to decide |
| T023 | `dabollsschoolmas00dabo` | staple | 1817 | 49,405 | 2.12% / 8.79% p | 0/6 s | 0/6 s | 0/6 s | 4.36 | too weak to decide / too weak to decide / too weak to decide |
| T024 | `psalmdavm00tt` | devotional | 1808 | 117,293 | 2.86% / 17.97% m | 0/6 n | 0/6 n | 0/6 n | 5.18 | too weak to decide / too weak to decide / too weak to decide |
| T025 | `carefullys00watt` | devotional | 1817 | 126,152 | 2.53% / 8.52% m | 1/6 n | 0/6 n | 0/6 n | 4.68 | too weak to decide / too weak to decide / too weak to decide |
| T026 | `bookofcommonpray01epis` | devotional | 1814 | 182,970 | 2.84% / 12.50% m | 1/6 n | 0/6 s | 0/6 s | 4.91 | too weak to decide / too weak to decide / too weak to decide |
| T027 | `bookcommonpraye00firgoog` | devotional | 1819 | 242,724 | 1.53% / 4.42% m | 2/6 n | 0/6 n | 0/6 n | 4.59 | too weak to decide / too weak to decide / too weak to decide |
| T028 | `doctrinesdiscipl01meth` | devotional | 1808 | 66,987 | 2.74% / 8.31% m | 0/6 n | 0/6 s | 0/6 s | 4.47 | too weak to decide / too weak to decide / too weak to decide |
| T029 | `doctrinesdiscipl00inmeth` | devotional | 1817 | 35,319 | 2.81% / 10.48% m | 0/6 n | 0/6 s | 0/6 s | 4.34 | too weak to decide / too weak to decide / too weak to decide |
| T030 | `newenglandprimer00west` | devotional | 1777 | 13,383 | 3.08% / 17.18% m | 0/6 n | 0/6 n | 0/6 n | 4.63 | too weak to decide / too weak to decide / too weak to decide |
| T031 | `newenglandprimer00inwest` | devotional | 1830 | 8,000 | 3.81% / 17.00% m | 0/6 n | 0/6 n | 0/6 n | 3.47 | too weak to decide / too weak to decide / too weak to decide |
| T032 | `nilesweeklyregis1218balt` | niles | 1817 | 487,763 | 1.31% / 4.57% m | 2/6 n | 0/6 s | 0/6 s | 4.65 | too weak to decide / too weak to decide / too weak to decide |
| T033 | `nilesweeklyregis1318balt` | niles | 1817-18 | 490,943 | 2.18% / 8.82% m | 1/6 n | 0/6 n | 0/6 n | 4.51 | too weak to decide / too weak to decide / too weak to decide |
| T034 | `nilesweeklyregis1418balt` | niles | 1818 | 522,473 | 1.59% / 2.97% m | 2/6 s | 0/6 s | 0/6 s | 4.67 | too weak to decide / too weak to decide / too weak to decide |
| T035 | `nilesweeklyregis1518balt` | niles | 1818-19 | 797,095 | 1.50% / 2.55% m | 2/6 n | 0/6 n | 0/6 n | 4.97 | too weak to decide / too weak to decide / too weak to decide |
| T036 | `nilesweeklyregis1618balt` | niles | 1819 | 744,689 | 1.46% / 3.63% p | 0/6 s | 0/6 s | 0/6 s | 4.73 | too weak to decide / too weak to decide / too weak to decide |
| T037 | `nilesweeklyregis1718balt` | niles | 1819-20 | 519,889 | 1.73% / 2.88% m | 2/6 n | 0/6 n | 0/6 n | 5.04 | too weak to decide / too weak to decide / too weak to decide |
| T038 | `nilesweeklyregis1818balt` | niles | 1820 | 554,407 | 2.32% / 6.20% m | 0/6 n | 0/6 s | 0/6 s | 4.68 | too weak to decide / too weak to decide / too weak to decide |
| T039 | `nilesweeklyregis1918balt` | niles | 1820-21 | 487,236 | 2.37% / 7.91% m | 0/6 n | 0/6 n | 0/6 n | 6.05 | too weak to decide / too weak to decide / too weak to decide |
| T040 | `nilesweeklyregis2018balt` | niles | 1821 | 480,316 | 0.75% / 1.71% m | 0/6 n | 0/6 n | 1/6 n | 4.35 | too weak to decide / too weak to decide / too weak to decide |
| T041 | `nilesweeklyregis2118balt` | niles | 1821-22 | 482,200 | 1.94% / 6.19% m | 0/6 n | 0/6 n | 0/6 n | 4.66 | too weak to decide / too weak to decide / too weak to decide |
| T042 | `nilesweeklyregis2218balt` | niles | 1822 | 500,424 | 1.15% / 2.06% m | 1/6 n | 0/6 n | 0/6 n | 4.98 | too weak to decide / too weak to decide / too weak to decide |
| T043 | `statutesatlargeb01invirg` | va_law | 1809 | 219,698 | 1.62% / 5.94% p | 1/6 s | 0/6 s | 0/6 s | 4.26 | too weak to decide / too weak to decide / too weak to decide |
| T044 | `statutesatlargeb02virg` | va_law | 1810 | 224,648 | 1.62% / 5.94% p | 2/6 s | 0/6 s | 0/6 s | 4.29 | too weak to decide / too weak to decide / too weak to decide |
| T045 | `statutesatlarge01henigoog` | va_law | 1819-1823 | 241,795 | 1.87% / 6.75% m | 0/6 n | 0/6 n | 0/6 n | 4.50 | too weak to decide / too weak to decide / too weak to decide |
| T046 | `statutesatlarge02henigoog` | va_law | 1809-1823 | 243,954 | 1.32% / 4.11% m | 1/6 n | 0/6 n | 0/6 n | 4.75 | too weak to decide / too weak to decide / too weak to decide |
| T047 | `statutesatlarge00virggoog` | va_law | 1809-1823 | 231,578 | 1.60% / 5.36% m | 0/6 n | 0/6 n | 0/6 n | 4.20 | too weak to decide / too weak to decide / too weak to decide |
| T048 | `statutesatlarge13unkngoog` | va_law | 1809-1823 | 235,630 | 1.73% / 10.14% m | 0/6 n | 0/6 n | 0/6 n | 4.66 | too weak to decide / too weak to decide / too weak to decide |
| T049 | `statutesatlargeb05virg` | va_law | 1819 | 235,354 | 1.62% / 5.94% p | 0/6 s | 0/6 s | 0/6 s | 4.84 | too weak to decide / too weak to decide / too weak to decide |
| T050 | `statutesatlargeb06virg` | va_law | 1819 | 233,439 | 1.59% / 5.66% m | 0/6 n | 0/6 n | 0/6 n | 4.41 | too weak to decide / too weak to decide / too weak to decide |
| T051 | `statutesatlargeb07virg` | va_law | 1820 | 253,070 | 1.62% / 5.94% p | 0/6 s | 0/6 s | 0/6 s | 3.51 | too weak to decide / too weak to decide / too weak to decide |
| T052 | `statutesatlargeb08virg` | va_law | 1821 | 273,978 | 1.62% / 5.94% p | 0/6 s | 0/6 s | 0/6 s | 4.07 | too weak to decide / too weak to decide / too weak to decide |
| T053 | `statutesatlargeb09virg` | va_law | 1821 | 254,604 | 1.62% / 5.94% p | 0/6 s | 0/6 s | 0/6 s | 4.43 | too weak to decide / too weak to decide / too weak to decide |
| T054 | `statutesatlargeb10virg` | va_law | 1822 | 239,499 | 1.89% / 6.39% m | 0/6 n | 0/6 n | 0/6 n | 4.38 | too weak to decide / too weak to decide / too weak to decide |
| T055 | `statutesatlarge00henigoog` | va_law | 1823 | 219,094 | 1.80% / 8.95% m | 0/6 n | 0/6 n | 0/6 n | 4.46 | too weak to decide / too weak to decide / too weak to decide |
| T056 | `statutesatlargeb12virg` | va_law | 1823 | 305,926 | 1.62% / 5.94% p | 0/6 s | 0/6 s | 0/6 s | 4.84 | too weak to decide / too weak to decide / too weak to decide |
| T057 | `statutesatlargeb13virg` | va_law | 1823 | 252,119 | 1.31% / 4.48% m | 0/6 n | 0/6 n | 0/6 n | 4.67 | too weak to decide / too weak to decide / too weak to decide |
| T058 | `statutesatlargeo01virg` | va_law | 1835 | 293,346 | 1.62% / 5.94% p | 2/6 s | 0/6 s | 0/6 s | 4.48 | too weak to decide / too weak to decide / too weak to decide |
| T059 | `statutesatlargeo02virg` | va_law | 1835 | 518,814 | 1.62% / 5.94% p | 2/6 s | 0/6 s | 0/6 s | 4.56 | too weak to decide / too weak to decide / too weak to decide |
| T060 | `statutesatlarge00shepgoog` | va_law | 1836 | 275,995 | 1.62% / 5.94% p | 0/6 s | 0/6 s | 0/6 s | 4.81 | too weak to decide / too weak to decide / too weak to decide |
| T061 | `bub_gb_jBpOAAAAYAAJ` | va_law | 1818 | 226,327 | 1.62% / 5.94% p | 1/6 s | 0/6 s | 0/6 s | 4.18 | too weak to decide / too weak to decide / too weak to decide |
| T062 | `b29318129` | travel | 1810 | 185,645 | 3.54% / 6.46% m | 0/6 n | 0/6 n | 0/6 n | 5.63 | too weak to decide / too weak to decide / too weak to decide |
| T063 | `cihm_46872` | travel | 1810 | 184,811 | 5.24% / 15.43% m | 0/6 n | 0/6 n | 0/6 n | 4.96 | too weak to decide / too weak to decide / too weak to decide |
| T064 | `viewsoflouisian00brac` | travel | 1814 | 110,641 | 2.49% / 7.56% m | 2/6 n | 0/6 s | 0/6 s | 4.48 | too weak to decide / too weak to decide / too weak to decide |
| T065 | `viewsoflouisiana00brac` | travel | 1817 | 88,331 | 4.22% / 10.46% p | 0/6 s | 0/6 s | 0/6 s | 4.64 | too weak to decide / too weak to decide / too weak to decide |
| T066 | `travelsininterio1817brad` | travel | 1817 | 85,006 | 4.22% / 10.46% p | 0/6 s | 0/6 s | 0/6 s | 4.66 | too weak to decide / too weak to decide / too weak to decide |
| T067 | `travelsininterio00brad` | travel | 1819 | 81,106 | 4.22% / 10.46% p | 0/6 s | 0/6 s | 0/6 s | 4.60 | too weak to decide / too weak to decide / too weak to decide |
| T068 | `southernhistoric1187sout` | shsp | 1876 | 223,408 | 2.07% / 7.56% p | 1/6 s | 0/6 s | 0/6 s | 4.54 | too weak to decide / too weak to decide / too weak to decide |
| T069 | `southernhistoric2187sout` | shsp | 1876 | 155,585 | 2.07% / 7.56% p | 0/6 s | 0/6 s | 0/6 s | 4.02 | too weak to decide / too weak to decide / too weak to decide |
| T070 | `southernhistoric3187sout` | shsp | 1877 | 134,302 | 2.07% / 7.56% p | 0/6 s | 0/6 s | 0/6 s | 3.56 | too weak to decide / too weak to decide / too weak to decide |
| T071 | `southernhistoric4187sout` | shsp | 1877 | 125,254 | 2.07% / 7.56% p | 0/6 s | 0/6 s | 0/6 s | 4.76 | too weak to decide / too weak to decide / too weak to decide |
| T072 | `southernhistoric5187sout` | shsp | 1878 | 139,073 | 2.07% / 7.56% p | 0/6 s | 0/6 s | 0/6 s | 4.88 | too weak to decide / too weak to decide / too weak to decide |
| T073 | `southernhistoric6187sout` | shsp | 1878 | 127,979 | 2.07% / 7.56% p | 0/6 s | 0/6 s | 0/6 s | 4.68 | too weak to decide / too weak to decide / too weak to decide |
| T074 | `southernhistoric7187sout` | shsp | 1879 | 251,896 | 2.07% / 7.56% p | 1/6 s | 0/6 s | 0/6 s | 5.01 | too weak to decide / too weak to decide / too weak to decide |
| T075 | `southernhistoric8188sout` | shsp | 1880 | 243,829 | 2.07% / 7.56% p | 2/6 s | 0/6 s | 0/6 s | 4.49 | too weak to decide / too weak to decide / too weak to decide |
| T076 | `southernhistoric9188sout` | shsp | 1881 | 247,441 | 2.07% / 7.56% p | 0/6 s | 0/6 s | 0/6 s | 5.04 | too weak to decide / too weak to decide / too weak to decide |
| T077 | `southernhistoric1018sout` | shsp | 1882 | 253,547 | 2.07% / 7.56% p | 2/6 s | 0/6 s | 0/6 s | 4.34 | too weak to decide / too weak to decide / too weak to decide |
| T078 | `southernhistoric1118sout` | shsp | 1883 | 247,608 | 2.07% / 7.56% p | 0/6 s | 0/6 s | 0/6 s | 4.68 | too weak to decide / too weak to decide / too weak to decide |
| T079 | `southernhistoric1218sout` | shsp | 1884 | 238,868 | 2.07% / 7.56% p | 2/6 s | 0/6 s | 0/6 s | 4.33 | too weak to decide / too weak to decide / too weak to decide |
| T080 | `southernhistoric1318sout` | shsp | 1885 | 246,383 | 2.07% / 7.56% p | 0/6 s | 0/6 s | 0/6 s | 4.91 | too weak to decide / too weak to decide / too weak to decide |

Per-item power rests on 6 trials, so a per-item band is indicative only; the group bands pool the trials.

## The coverage estimate's missing staples

`results/coverage_estimate.md` lists household and school staples the key search did not hold in a period printing. Now scanned in a printing of 1801-1822 (power: found / trials, natural control where the item has one):

| Staple | Items (year) | Power B3 | Power B1 part 2 | Band B3 / B1 part 2 |
|---|---|---|---|---|
| Murray, The English Reader | T003 (1815), T004 (1816) | 1/12 | 0/12 | too weak to decide / too weak to decide |
| Murray, English Grammar | T005 (1810), T006 (1817) | 1/12 | 0/12 | too weak to decide / too weak to decide |
| Bingham, The Columbian Orator | T007 (1811), T008 (1817) | 1/12 | 0/12 | too weak to decide / too weak to decide |
| Bingham, The American Preceptor | T009 (1811), T010 (1817) | 1/12 | 0/12 | too weak to decide / too weak to decide |
| Johnson's Dictionary in Miniature | T011 (1810) | 0/6 | 0/6 | too weak to decide / too weak to decide |
| Johnson, A Dictionary of the English Language | T012 (1813) | 0/6 | 0/6 | too weak to decide / too weak to decide |
| The Whole Duty of Man | T013 (1821) | 0/6 | 0/6 | too weak to decide / too weak to decide |
| The New Whole Duty of Man | T014 (1809) | 0/6 | 0/6 | too weak to decide / too weak to decide |
| Thomson, The Seasons | T015 (1810), T016 (1817) | 3/12 | 0/12 | too weak to decide / too weak to decide |
| Jefferson, Notes on the State of Virginia | T017 (1801), T018 (1803) | 2/12 | 0/12 | too weak to decide / too weak to decide |
| Weems, The Life of George Washington | T019 (1809), T020 (1816) | 0/12 | 0/12 | too weak to decide / too weak to decide |
| Daboll's Schoolmaster's Assistant | T023 (1817) | 0/6 | 0/6 | too weak to decide / too weak to decide |
| Watts, The Psalms of David imitated | T024 (1808) | 0/6 | 0/6 | too weak to decide / too weak to decide |
| Watts, Psalms carefully suited to the Christian  | T025 (1817) | 1/6 | 0/6 | too weak to decide / too weak to decide |
| The Book of Common Prayer | T026 (1814), T027 (1819) | 3/12 | 0/12 | too weak to decide / too weak to decide |
| The Doctrines and Discipline of the Methodist Ep | T028 (1808), T029 (1817) | 0/12 | 0/12 | too weak to decide / too weak to decide |
| The New-England Primer improved | T030 (1777) | 0/6 | 0/6 | too weak to decide / too weak to decide |
| The New-England Primer | T031 (1830) | 0/6 | 0/6 | too weak to decide / too weak to decide |

The coverage estimate names nine missing staples. Eight are scanned here in a printing of 1801-1822: Murray's *English Reader* and *Grammar*, *The Columbian Orator*, Johnson's *Dictionary* (two abridgments: the pocket 'in miniature' and the one-volume octavo), *The Whole Duty of Man* (the 1821 printing; the 1809 *New Whole Duty* is a different work), Thomson's *Seasons*, Jefferson's *Notes* and Weems's *Washington*. The ninth, Webster's speller, was scanned under H097 (two printings), as was Morse's geography. **Covered means scanned at the stated power, not closed**: see the bands. Still not held: Hening volumes 3 and 4, and a New-England Primer printed 1801-1822 with a text layer (the two scanned are of 1777 and 1830).

## Deviations

- **2026-12-06, after the freeze commit (report text only).** The first bullet of "What would change the verdict" (the OCR-tolerant pass) was added to the report generator after the freeze. No threshold, family, control, scan or summary code changed; `frozen.json` records the module's sha256 at the freeze (`41a912031ab5...`), and the committed module differs from it by that paragraph alone.
- **Before the freeze (design notes, not deviations).** (1) Gutenberg holds no copy of Thomson's *Seasons* or Weems's *Washington*, which the brief listed as clean copies; the Evans-TCP and ECCO-TCP editions were used instead (for Weems the 1800 first version, which aligns over 11,000 words only). (2) The control trials were run while the nulls were still running; each trial stores its z and gain, and the found / not found verdicts were computed from those values with the thresholds once they existed. (3) The `noslip` arm (OCR noise only) was added after the first control pass, with its own random stream. (4) `word_sections` was made exact across words joined over a line-end hyphen after the null had counted the word-restart family; the recount (`resize`) changed neither the family size nor any threshold. One item (T045) still differs by one word between the section count and the scanned stream. (5) Running heads are not removed (a frequency rule for them was tried on 12 items and dropped as unreliable); their cost is inside the measured rates. (6) The natural control runs under one hyphen convention (hyphenated word = 1); the real pass scans all three.
- **2026-12-06, after the real pass (report text only).** The paragraph saying that H235 made no test was added when the pass showed that no item holds a run of 300 numbered items; the status line now prints the short commit hash.
- **2026-12-06, after the real pass (report text only).** The "Bottom line" section was added to the report generator.

## What would change the verdict

- **An OCR-tolerant pass.** The limit here is the OCR, not the key search: an exactly counted key with no OCR noise is found every time (the `exact` arm), an exactly counted key under these items' OCR noise about one time in five for B3 and almost never for B1 (the `noslip` arm). M8.8's matcher (`beale/newspapers.py`, `newspapers_scan.py`: candidates refined against word splits, merges, drops and inserts, statistic `rz`) was built for this and reports B3 power 0.85 at 2% OCR events per word with Beale's slips (`results/newspapers.md`), where the exact scan finds none. These items measure 1.5-4.2% per group, so that pass could lift B3 here to 'evidence against' (its closure rule needs a measured rate of 1.25% or less, which no group here meets). It needs its own null on these texts and its own freeze; it was not part of this brief.
- A corrected transcription (or a page-level OCR with layout) of any of these printings; in the statutes the marginal notes are run into the text lines.
- Hening volumes 3 and 4, the other House journals, and a period New-England Primer.
- Any candidate above a frozen threshold that passes the acceptance rule A2-A7 on a second copy.

## Files

- Code: `beale/m836_period_targets.py` (`step0`, `refs`, `ocr`, `null`, `resize`, `power`, `freeze`, `mark`, `scan`, `a2`, `report`; run with `.venv/bin/python -I`); runner `beale/m836_run.sh power|scan`.
- `results/period_targets.json`: step 0, OCR rates, the frozen thresholds and power, the real maxima, candidates.
- `data/derived/period_targets_scan/` (untracked): `step0.json`, `ocr.jsonl`, `align/`, `refs/`, `wordnull.json`, `pc/period_targets/thresholds.json`, `power.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.
