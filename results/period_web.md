Status: done (2026-12-06 15:09). 1,471 texts, 67,412,618 words scanned; no candidate at or above any frozen threshold. Thresholds frozen in commit cd44f52 (2026-12-06T12:43:22-05:00).

# M8.37 (H253): key scan of the web-hosted period texts

## Bottom line

- **No find.** Nothing in these texts reaches a frozen threshold in any family.
- **Bands** (B3 / B1 whole / B1 part 2): W005 evidence against / evidence against / too weak to decide; W006 evidence against / too weak to decide / too weak to decide; W007 evidence against / too weak to decide / too weak to decide; W016 evidence against / too weak to decide / too weak to decide; W021 closed / evidence against / evidence against; W023 closed / evidence against / too weak to decide; W024 closed / evidence against / too weak to decide; W025 closed / evidence against / too weak to decide; W026 evidence against / evidence against / evidence against.
- **A key numbered on the very text scanned, with Beale's slips** (hand-keyed rows; B3 / B1 / B1 part 2): W021 closed / closed / evidence against; W023 closed / evidence against / evidence against; W024 closed / evidence against / evidence against; W025 closed / closed / closed; W026 closed / closed / evidence against.

## Question

Is B3, B1 or B1 part 2 a book cipher keyed on one of the period texts fetched as sources S69-S73 (H253): the American State Papers, Elliot's *Debates*, the *Journals of the Continental Congress*, the first three volumes of the U.S. Statutes at Large, Hening's Virginia statutes, the Richmond *Daily Dispatch* of 1860-65, the 1789 prayer book and Watts's psalms and hymns? Five of the nine rows are hand-keyed, so the second question is how much more a scan can see there than on OCR, and what OCR-tolerant matching adds on the four OCR rows.

## Design

- **Texts**: built per format (below). W007 is the 1904-37 edition of the *Journals*: a text of the documents, not a period printing, and is reported apart in every table.
- **Exact-count pipeline** (all rows): `gutenberg_scan.score_body` (quadgram z and alphabet walk for B3, B1, B1's numbers <= 1312, B1 part 2; hyphenated word = 1 and = 2; a third convention with line-end pieces separate where printed lines exist), `letter_scan.score_letters`, H235 item numbers, slip refinement of each text's top 3 starts (texts of 20,000+ words).
- **Reading rules** (`period_units`): printed lines as units (W005-W007, W016, W024; verse lines in W026), continuous and restarting at the top, per printed page (W016, W024) and per section; paragraphs or stanzas; numbered statute sections (W016, W023); word counts restarting at the top, per printed page (W016, W023, W024), per statute chapter (W016, W023), per psalm or hymn (W026), per service (W025), and in the *Dispatch* per page, section and article (the TEI's three `div` levels) as well as by whole issue.
- **OCR-tolerant matcher** (all rows): `newspapers.issue_scan` on units of 24,000 starts (a *Dispatch* issue is one unit), statistic rz, a hyphenated word counted as one. A count that takes it as two differs by one split per hyphenated word (0.3% of the words), an offset event of the kind the matcher follows; the exact-count pipeline scans both conventions.
- **Not scanned**: hymn and psalm *numbers* as a count of whole pieces (Watts has 722 headed pieces, fewer than B3's largest number, 975); the Psalter's verse lines (neither prayer-book file holds the Psalter).

## Step 0: the texts (no scoring)

1,471 texts, **67,412,618 words** with a hyphenated word counted as one (67,648,761 counted as two), 314,888,088 letters. A text is a volume (W005, W006, W007, W016, W023), an issue (W021) or the whole book (W024, W025, W026).

| Row | Texts | Words (hyphen = 1) | Words (hyphen = 2) | Line-end pieces separate | Texts of 20,000+ words | Too short for B1 | Units | Pages / sections |
|---|---|---|---|---|---|---|---|---|
| W005 American State Papers (OCR, printed 1832-61) | 38 | 33,265,798 | 33,372,661 | 33,551,258 | 38 | 0 | line 3,157,948, para 913,615 | 0 / 0 |
| W006 Elliot's Debates (OCR, 1836) | 5 | 1,474,761 | 1,481,305 | 1,500,630 | 5 | 0 | line 152,408, para 25,434 | 0 / 0 |
| W007 Journals of the Continental Congress (OCR of the 1904-37 edition) | 34 | 4,518,793 | 4,532,616 | 4,578,053 | 34 | 0 | line 567,990, para 169,247 | 0 / 0 |
| W016 U.S. Statutes at Large vols. 1-3 (ALTO OCR, printed 1845-46) | 3 | 1,683,401 | 1,689,589 | 1,708,157 | 3 | 0 | entry 5,594, line 155,554, para 31,730 | 2,579 / 1,792 |
| W021 Richmond Daily Dispatch 1860-65 (hand-keyed TEI) | 1,375 | 23,210,806 | 23,302,921 | - | 479 | 1 | item 47,307, l 21,848, p 400,826 | 0 / 0 |
| W023 Hening's Statutes (hand-keyed HTML) | 13 | 2,968,771 | 2,978,921 | 2,978,968 | 13 | 0 | entry 11,630, para 61,470 | 8,446 / 3,871 |
| W024 Prayer book, 1790 first edition (typeset PDF) | 1 | 104,146 | 104,313 | 106,855 | 1 | 0 | entry 43, line 17,984, para 232 | 204 / 28 |
| W025 Prayer book of 1789 (HTML, composite text) | 1 | 72,976 | 73,133 | 73,137 | 1 | 0 | para 4,210 | 0 / 27 |
| W026 Watts, Psalms and Hymns (hand-keyed text) | 1 | 113,166 | 113,302 | - | 1 | 0 | line 20,800, para 4,996 | 0 / 722 |

**Builders** (one per format, standard-library parsers only; each checked by eye on the files named in `data/derived/period_web_scan/samples.json`):

- **W005, W006, W007 (volume text files).** Kept as the Library of Congress gives them, less the modern reprint notice at the head of a volume (896 lines in W005). Running heads, page numbers inside lines, footnotes and (in the *Journals*) the editors' notes stay in: the files carry no page or block marks to remove them by. Their cost is inside the measured rates.
- **W016 (ALTO pages).** Reading order and words as `newspapers_ocr.alto_text` (file order; these files carry no hyphenation marks, so line-end hyphens are joined by the scan's own rule). The running head is dropped (2,341 pages). The OCR runs each side note into the text line beside it; the word boxes show the empty strip between the text and the note column, and the notes are dropped where it is found (1,718 of 2,579 pages, 128,897 words). Footnotes stay in.
- **W021 (TEI).** `period_tei.clean`, as the period-corpora scans: the header is dropped, the issue's text kept in document order with its `div` sections (page, section, article or advertisement).
- **W023 (HTML).** Dropped as site furniture: the navigation tables (4,413 words). Dropped as page furniture: the page numbers (6,641) and running heads (58,744 words). Dropped from the running text: the marginal notes (144,267 words). Kept: laws, headings, titles, footnotes; 8,520 printed pages are marked. One paragraph per line.
- **W024 (PDF, PyMuPDF).** 204 pages, line for line: head lines (188), catchwords (165) and signature marks (79) dropped, columns read left then right, long s and ligature glyphs spelled out, letter-spaced capitals closed up, drop capitals joined. **The PDF ends with the Selections of Psalms: it holds no Psalter**, so the Psalter's verse lines could not be scanned.
- **W025 (HTML).** Dropped: everything inside a colored table, row or cell (navigation, title bar, footer; 1,738 words) and the web author's collation notes and picture captions (1,757 words; a paragraph that names a year from 1786 on and a word such as 'omitted', 'added', 'BCP'). The Psalter and the collects pages of this set are short indexes only. The 27 pages are joined in the book's order; each page is a section.
- **W026 (text).** The catalog header (21 lines) and the site's back-matter indexes (12,447 lines) dropped; one verse line per line, one blank line between stanzas.

**The stripping, shown on three pages each:**

- Hening `vol01-05.htm`: kept 8,298 words, e.g. "I. TO all people, to whom these presents shall come, be seen, or heard, the treasurer, council, and company, o"; dropped navigation 8 words ("Pages 80-110"), running heads 150 ("ANCIENT CHARTERS."), page numbers 25, marginal notes 324 ("Form of government for the first colony of Virginia.").
- Hening `vol07-12.htm`: kept 7,151 words, e.g. "I. WHEREAS several accounts, for the pay of the militia drawn out into actual service, and the provisions supp"; dropped navigation 8 words ("Pages 215-231"), running heads 140 ("LAWS OF VIRGINIA,  SEPTEMBER 1758−−32d GEORGE II."), page numbers 19, marginal notes 181 ("Commissioners to ascertain pay and subsistence of militia, a").
- Hening `vol12-05.htm`: kept 8,380 words, e.g. "I. WHEREAS the members of the Protestant Episcopal Church, residing in many parishes within this commonwealth,"; dropped navigation 8 words ("Pages 68-92"), running heads 175 ("LAWS OF VIRGINIA, OCTOBER 1785−−10th"), page numbers 25, marginal notes 496 ("Vestries of Protestant Episcopal church, when elected.").
- Prayer book `MP_1789.htm`: kept 3,932 words, e.g. "¶ The Minister shall begin the MORNING PRAYER, by reading one or more of the following Sentences of "; dropped site text 38 words ("The Book 
      of Common Prayer / United 
            States / England"), web author's notes 87 words ("From an 1844 BCP").
- Prayer book `Baptism_1789.htm`: kept 6,834 words, e.g. "TO BE USED IN THE CHURCH."; dropped site text 46 words ("The Book 
      of Common Prayer / United 
            States / England"), web author's notes 65 words ("These two paragraphs printed as one until 1845.").
- Prayer book `Burial_1789.htm`: kept 2,693 words, e.g. "¶ Here is to be noted, that the Office ensuing is not to be used for any unbaptized adults, any who "; dropped site text 66 words ("The Book 
      of Common Prayer / United 
            States / England"), web author's notes 109 words ("Page from the Burial service, from an edition published in 1843.").

## OCR error and drift between copies (measured before any scoring)

Each text is aligned, stretch by stretch, to the copies that share its words (`edition_drift`'s aligner). **Events** are changes of the running word offset between the two (a split or merged word, a dropped or added word, a running head, a footnote, an edition difference), per word of the text. **Wrong initials** are words whose first letter differs at the aligned position.

**OCR rows**, against clean texts the project holds (the Declaration, the Constitution, the inaugural addresses, Madison's, Monroe's and J. Q. Adams's messages, and the 338 Avalon documents of S39; a copy is tried when 30% of the 5-word sequences of some 2,000-word stretch of it are in the text). Edition differences are inside both figures.

| Row | Texts with 1,000+ aligned words | Words aligned | Events per word | Wrong initials | Range of events per word over texts |
|---|---|---|---|---|---|
| W005 American State Papers (OCR, printed 1832-61) | 17 of 38 | 225,247 | 1.14% | 2.52% | 0.36%-2.27% |
| W006 Elliot's Debates (OCR, 1836) | 5 of 5 | 90,179 | 2.34% | 3.72% | 1.24%-3.79% |
| W007 Journals of the Continental Congress (OCR of the 1904-37 edition) | 16 of 34 | 45,419 | 1.32% | 3.33% | 0.35%-3.06% |
| W016 U.S. Statutes at Large vols. 1-3 (ALTO OCR, printed 1845-46) | 2 of 3 | 24,256 | 1.08% | 2.42% | 1.05%-1.08% |

A text with fewer than 1,000 aligned words takes its row's pooled rate and counts as unmeasured for the closure rule. For comparison, M8.36 measured 2.07% events and 7.56% wrong initials on Internet Archive OCR.

**Are the unmeasured volumes like the measured ones?** Median share of tokens that are not dictionary words (a rough OCR-quality figure that needs no clean copy; names and figures count against it): W005 5.6% (17 measured) against 10.1% (21 unmeasured); W006 2.3% (5 measured) against - (0 unmeasured); W007 3.0% (16 measured) against 2.8% (18 unmeasured); W016 1.4% (2 measured) against 1.2% (1 unmeasured). Where the unmeasured volumes score worse (tables, lists of names, accounts), the pooled rate understates their error and the row's power is an upper bound for them.

**Hand-keyed rows**: no OCR error. Where the project holds another copy, the two are aligned and the drift between them reported; an OCR copy brings its own OCR error into the figure.

| Row | Other copy | Words aligned | Events per word | Events per 10 words | Wrong initials |
|---|---|---|---|---|---|
| W023 Hening | Internet Archive OCR of the same volumes (M8.36; 11 of 13 volumes align over 20,000+ words; that OCR alone measured 1.62% events and 5.94% wrong initials, and it runs the side notes into the text) | 2,322,908 | 3.21% | 0.321 | 4.18% |
| W024 | W025, the 1789 text collated from later printings (hand-keyed) | 39,939 | 0.82% | 0.082 | 1.43% |
| W024 | Gutenberg 29622, the Church of England prayer book (another book: shared services only) | 68,703 | 0.68% | 0.068 | 1.45% |
| W024 | Internet Archive OCR of the 1814 and 1819 printings (M8.36) | 95,560 | 1.72% | 0.172 | 3.23% |
| W025 | W024, the 1790 first edition (hand-keyed) | 39,935 | 0.82% | 0.082 | 1.47% |
| W025 | Internet Archive OCR of the 1814 and 1819 printings (M8.36) | 51,422 | 1.94% | 0.194 | 4.12% |
| W026 | Gutenberg 13166 and 13341, Watts's Psalms and Hymns (hand-keyed) | 108,308 | 0.64% | 0.064 | 0.75% |
| W026 | Internet Archive OCR of the 1808 and 1817 printings (M8.36) | 103,922 | 2.60% | 0.260 | 6.67% |
| W026 | the same Gutenberg copies, verse lines (events per line) | 19,882 | 3.45% | 0.345 | 7.29% |

- **W021 (the *Dispatch*)**: the project holds no second copy of any issue. Its drift control uses M8.25's edition drift (0.033 events per 10 words between hand-keyed pairs, `results/edition_drift.md`).
- **W023**: Hening volumes without an Internet Archive copy that aligns over 20,000 words: 3, 4. Evans-TCP holds only Barlow's 1785 revision of Watts's Psalms, a different text; it was aligned and is in the JSON, not in this table.

## Pre-registration (frozen 2026-12-06 12:43:15 EST, before any real cipher was scored on these texts)

Frozen file: `data/derived/period_web_scan/frozen.json` (untracked folder; its content is in `results/period_web.json` under `frozen`). Targets: B3 (618 numbers, largest 975); B1 (520, largest 2,906); B1's numbers <= 1312, the length of Beale's Declaration numbering; B1 part 2 = `B1[206:]` (314 numbers). `B1[207:]` is the same sequence less its first number, so its decode at every start is B1 part 2's less one letter; it is not scanned separately. B1 part 1 = `B1[:206]` enters the alphabet-walk statistic only.

### Which statistic each row gets, and why

- **Every row: the exact-count pipeline.** `gutenberg_scan.score_body` (quadgram and alphabet walk; hyphenated word = 1 and = 2; line-end pieces separate where the source keeps printed lines), `letter_scan.score_letters`, the unit rules below, and slip refinement (`drift_refine`) of each text's top 3 starts for texts of 20,000 words or more. The letter-count and unit rules exist only in this pipeline.
- **M8.8's OCR-tolerant matcher as well** (statistic rz, as M8.36b applied it: scan units of 24,000 starts), on a row and cipher where its control power is at least 0.1 and higher than the exact count's: B3: W005, W006, W007, W016, W021, W023, W024, W025, W026; B1 part 2: W005, W006, W007, W016, W021, W023, W024, W025, W026; B1 (whole): W005, W006, W007, W016, W021, W023, W024, W025, W026. The brief gave the hand-keyed rows the exact-count pipeline and left the OCR rows to the measurement. The measurement says the exact count is weak on both: OCR noise on the first, Beale's own slips and edition drift on the second (tables below). The matcher follows offset events whatever their cause, so it is added to the hand-keyed rows too; they keep the exact-count pipeline.
- Per row and cipher the band is that of the statistic with the higher control power:

| Row | Measured events per word | Cipher | Exact-count power | Matcher power | Statistic the band rests on |
|---|---|---|---|---|---|
| W005 | 1.14% | B3 | 0.08 | 0.88 | OCR-tolerant matcher |
| W005 | 1.14% | B1 (whole) | 0.00 | 0.60 | OCR-tolerant matcher |
| W005 | 1.14% | B1 part 2 | 0.00 | 0.24 | OCR-tolerant matcher |
| W006 | 2.34% | B3 | 0.05 | 0.80 | OCR-tolerant matcher |
| W006 | 2.34% | B1 (whole) | 0.00 | 0.47 | OCR-tolerant matcher |
| W006 | 2.34% | B1 part 2 | 0.00 | 0.20 | OCR-tolerant matcher |
| W007 | 1.32% | B3 | 0.14 | 0.88 | OCR-tolerant matcher |
| W007 | 1.32% | B1 (whole) | 0.00 | 0.47 | OCR-tolerant matcher |
| W007 | 1.32% | B1 part 2 | 0.00 | 0.26 | OCR-tolerant matcher |
| W016 | 1.08% | B3 | 0.17 | 0.89 | OCR-tolerant matcher |
| W016 | 1.08% | B1 (whole) | 0.00 | 0.44 | OCR-tolerant matcher |
| W016 | 1.08% | B1 part 2 | 0.00 | 0.22 | OCR-tolerant matcher |
| W021 | no second copy | B3 | 0.29 | 0.93 | OCR-tolerant matcher |
| W021 | no second copy | B1 (whole) | 0.03 | 0.72 | OCR-tolerant matcher |
| W021 | no second copy | B1 part 2 | 0.07 | 0.54 | OCR-tolerant matcher |
| W023 | 3.21% (drift to the other copy) | B3 | 0.33 | 0.92 | OCR-tolerant matcher |
| W023 | 3.21% (drift to the other copy) | B1 (whole) | 0.00 | 0.64 | OCR-tolerant matcher |
| W023 | 3.21% (drift to the other copy) | B1 part 2 | 0.04 | 0.46 | OCR-tolerant matcher |
| W024 | 0.82% (drift to the other copy) | B3 | 0.25 | 0.92 | OCR-tolerant matcher |
| W024 | 0.82% (drift to the other copy) | B1 (whole) | 0.04 | 0.58 | OCR-tolerant matcher |
| W024 | 0.82% (drift to the other copy) | B1 part 2 | 0.04 | 0.33 | OCR-tolerant matcher |
| W025 | 0.82% (drift to the other copy) | B3 | 0.25 | 0.92 | OCR-tolerant matcher |
| W025 | 0.82% (drift to the other copy) | B1 (whole) | 0.00 | 0.75 | OCR-tolerant matcher |
| W025 | 0.82% (drift to the other copy) | B1 part 2 | 0.00 | 0.17 | OCR-tolerant matcher |
| W026 | 0.64% (drift to the other copy) | B3 | 0.54 | 0.75 | OCR-tolerant matcher |
| W026 | 0.64% (drift to the other copy) | B1 (whole) | 0.04 | 0.75 | OCR-tolerant matcher |
| W026 | 0.64% (drift to the other copy) | B1 part 2 | 0.08 | 0.67 | OCR-tolerant matcher |

### Thresholds

The workstream is one family at family-wise alpha = 0.01: every text x target x statistic x convention x rule. It is split equally over six statistic groups (sliding word and letter counts; unit streams, continuous; counts that restart (units and words); slip-refinement gain; OCR-tolerant rz; H235 item numbers), alpha = 0.00167 each. None of these families matches M8.7's or M8.8's (other texts, other sizes), so every threshold is calibrated here with their methods (`period_corpora`'s null-family fit; M8.8's GPD fit), and none is reused.

- **Sliding word counts** (473,765,605 starts over all texts, conventions and targets; half of the group's alpha): z >= **7.277**. Rule: max(7.0, the fitted z). Null: a fresh shuffle of each target per stream on a fixed sample of the texts (every 4th volume of W005 and W007, every 10th issue of W021, every 3rd Hening volume, all else; 131,629,448 null starts), the rows' histograms weighted to the family's composition. Largest null z 5.162; fitted 7.277 (B3 6.873, B1 (whole) 7.205, B1 numbers <= 1312 7.277, B1 part 2 6.864).
- **Sliding letter counts** (the other half, split equally over the nine rows): one threshold per row, from the row's own letter null. A first fit pooled words and letters and gave 9.6 for everything: the State Papers' letter streams (tables, columns of 'do.', rows of figures) have a far heavier null tail than any word stream, and one pooled threshold would have let them set the bar for the word counts of every row. No real cipher had been scored. W005 **10.943** (null max 6.524); W006 **7.761** (null max 5.846); W007 **7.457** (null max 5.336); W016 **7.165** (null max 5.644); W021 **8.056** (null max 5.207); W023 **7.0** (null max 5.198); W024 **7.0** (null max 5.431); W025 **7.0** (null max 5.233); W026 **7.0** (null max 5.305).
- **Alphabet walk.** No null was run for the alphabet-walk statistic on these texts; it takes the word threshold. Lists in alphabetical order (indexes, rosters, tables of names) produce alphabet walks by construction (acceptance rule A4 and B3). A value above the threshold is recorded with its tags as a possible construction source (claim type B, which needs rule B2, not run here) and is not a decipherment candidate.
- **Unit families** (continuous: 9,911,085 starts in the group; restart: 91,480 hypotheses in the group; each family's own null, at the size of its whole group; floor 4.0):

| Family | Starts or hypotheses (B3 / B1 part 2) | Threshold B3 | Threshold B1 part 2 |
|---|---|---|---|
| numbered section or verse, continuous | 5,058 / 0 | 5.765 | - |
| numbered section or verse, restart | 11 / 0 | 4.886 | - |
| Dispatch list item, continuous | 3,308 / 0 | - | - |
| Dispatch list item, restart | 15 / 0 | - | - |
| printed line, continuous | 3,992,816 / 3,834,474 | 5.618 | 6.407 |
| printed line, restart (top, page, section) | 95 / 85 | 4.87 | 5.439 |
| Dispatch paragraph, continuous | 20,734 / 0 | 6.337 | - |
| Dispatch paragraph, restart per section | 0 / 0 | - | - |
| paragraph or stanza, continuous | 1,118,172 / 936,523 | 6.234 | 6.393 |
| paragraph or stanza, restart | 105 / 93 | 5.479 | 5.46 |
| word count restarting (top, page, chapter, piece, article; both hyphen conventions) | 67,434 / 23,642 | 5.105 | 5.194 |

- **Slip refinement**: texts of >= 20,000 words, the top 3 raw starts per text, target and hyphen convention (K = 3,450 per target); gain >= **3.338** (B3), **3.172** (B1 part 2): `drift_refine`'s null tail at this K, alpha_g split over the two targets.
- **OCR-tolerant matcher** (rz; GPD above the null's 0.99 quantile, bootstrap upper 95%, alpha_g / 3 per cipher over K windows; null: synthetic target-shaped ciphers keyed on books outside these texts, over a random 10% of the scan units (30% for B1 whole, whose tail fit was unstable at 10%), drawn separately for the OCR rows and the hand-keyed rows):

| Cipher | K (windows, all rows) | Null units | Null candidates | Null maximum rz | GPD point | **Threshold (upper 95%)** | Rows scanned |
|---|---|---|---|---|---|---|---|
| B3 | 1,100,416 | 657 | 197,455 | 5.77 | 6.17 | **7.10** | W005, W006, W007, W016, W021, W023, W024, W025, W026 |
| B1 part 2 | 1,053,041 | 327 | 96,011 | 4.83 | 5.23 | **6.28** | W005, W006, W007, W016, W021, W023, W024, W025, W026 |
| B1 (whole) | 1,053,041 | 981 | 287,433 | 5.39 | 6.26 | **7.00** | W005, W006, W007, W016, W021, W023, W024, W025, W026 |

- **H235 item numbers**: p <= alpha_g / number of item-run tests in this pass.

### Control power, exact-count pipeline

Planted keys numbered Beale's way (5 slips in 81 ten-word intervals), homophones weighted like the target's numbers, English plaintext. Exact count: the best start within 12 words of the true start has z >= the word threshold, or is among the text's top 3 raw starts and refines to gain >= the gain threshold (B3, B1 part 2; texts of >= 20,000 words). Units: z >= the family threshold within 3 units of the true start. Restart: z at the cut itself >= the restart threshold. Matcher: a candidate that recovers at least 25% of the planted plaintext has rz >= the cipher's threshold in the unit that holds the key.

Arms: **natural** = key numbered on the other copy (the clean reprint for an OCR row; the row's second copy for a hand-keyed row), scanned in this text. **synthetic** = the text re-noised at its measured OCR rates. **noslip** = the same with an exactly counted key (OCR noise only). **drift** = the key's edition simulated from this text at M8.25's edition drift (0.033 events per 10 words). **slip** = Beale's slips, key numbered on this very text. **exact** = no slips, no noise.

| Row | Cipher | natural | synthetic / drift | noslip / slip | exact | Band if nothing crosses | Band for a key numbered on this copy's text |
|---|---|---|---|---|---|---|---|
| W005 | B3 | 2/28 = 0.07 (0.02-0.23) | 9/76 = 0.12 (0.06-0.21) | 13/38 = 0.34 (0.21-0.50) | 38/38 = 1.00 (0.91-1.00) | too weak to decide | - |
| W005 | B1 (whole) | 0/12 = 0.00 (0.00-0.24) | 0/76 = 0.00 (0.00-0.05) | 1/38 = 0.03 (0.01-0.14) | 38/38 = 1.00 (0.91-1.00) | too weak to decide | - |
| W005 | B1 part 2 | 0/12 = 0.00 (0.00-0.24) | 0/76 = 0.00 (0.00-0.05) | 1/38 = 0.03 (0.01-0.14) | 38/38 = 1.00 (0.91-1.00) | too weak to decide | - |
| W006 | B3 | 1/16 = 0.06 (0.01-0.28) | 0/20 = 0.00 (0.00-0.16) | 2/10 = 0.20 (0.06-0.51) | 5/5 = 1.00 (0.57-1.00) | too weak to decide | - |
| W006 | B1 (whole) | 0/8 = 0.00 (0.00-0.32) | 0/20 = 0.00 (0.00-0.16) | 0/10 = 0.00 (0.00-0.28) | 5/5 = 1.00 (0.57-1.00) | too weak to decide | - |
| W006 | B1 part 2 | 0/8 = 0.00 (0.00-0.32) | 0/20 = 0.00 (0.00-0.16) | 0/10 = 0.00 (0.00-0.28) | 5/5 = 1.00 (0.57-1.00) | too weak to decide | - |
| W007 | B3 | 5/40 = 0.12 (0.06-0.26) | 29/136 = 0.21 (0.15-0.29) | 27/68 = 0.40 (0.29-0.52) | 34/34 = 1.00 (0.90-1.00) | too weak to decide | - |
| W007 | B1 (whole) | 0/12 = 0.00 (0.00-0.24) | 0/136 = 0.00 (0.00-0.03) | 0/68 = 0.00 (0.00-0.05) | 34/34 = 1.00 (0.90-1.00) | too weak to decide | - |
| W007 | B1 part 2 | 0/12 = 0.00 (0.00-0.24) | 0/136 = 0.00 (0.00-0.03) | 2/68 = 0.03 (0.01-0.10) | 34/34 = 1.00 (0.90-1.00) | too weak to decide | - |
| W016 | B3 | 2/4 = 0.50 (0.15-0.85) | 0/12 = 0.00 (0.00-0.24) | 2/6 = 0.33 (0.10-0.70) | 3/3 = 1.00 (0.44-1.00) | too weak to decide | - |
| W016 | B1 (whole) | 0/4 = 0.00 (0.00-0.49) | 0/12 = 0.00 (0.00-0.24) | 0/6 = 0.00 (0.00-0.39) | 3/3 = 1.00 (0.44-1.00) | too weak to decide | - |
| W016 | B1 part 2 | 0/4 = 0.00 (0.00-0.49) | 0/12 = 0.00 (0.00-0.24) | 0/6 = 0.00 (0.00-0.39) | 3/3 = 1.00 (0.44-1.00) | too weak to decide | - |
| W021 | B3 | - | 81/276 = 0.29 (0.24-0.35) | 146/276 = 0.53 (0.47-0.59) | 137/138 = 0.99 (0.96-1.00) | too weak to decide | evidence against |
| W021 | B1 (whole) | - | 8/276 = 0.03 (0.01-0.06) | 35/276 = 0.13 (0.09-0.17) | 138/138 = 1.00 (0.97-1.00) | too weak to decide | too weak to decide |
| W021 | B1 part 2 | - | 19/276 = 0.07 (0.04-0.10) | 56/276 = 0.20 (0.16-0.25) | 138/138 = 1.00 (0.97-1.00) | too weak to decide | too weak to decide |
| W023 | B3 | 1/48 = 0.02 (0.00-0.11) | 17/52 = 0.33 (0.21-0.46) | 32/52 = 0.61 (0.48-0.73) | 13/13 = 1.00 (0.77-1.00) | too weak to decide | evidence against |
| W023 | B1 (whole) | 0/44 = 0.00 (0.00-0.08) | 0/52 = 0.00 (0.00-0.07) | 0/52 = 0.00 (0.00-0.07) | 13/13 = 1.00 (0.77-1.00) | too weak to decide | too weak to decide |
| W023 | B1 part 2 | 0/44 = 0.00 (0.00-0.08) | 2/52 = 0.04 (0.01-0.13) | 6/52 = 0.12 (0.05-0.23) | 13/13 = 1.00 (0.77-1.00) | too weak to decide | too weak to decide |
| W024 | B3 | 6/24 = 0.25 (0.12-0.45) | 15/24 = 0.62 (0.43-0.79) | 15/24 = 0.62 (0.43-0.79) | 4/4 = 1.00 (0.51-1.00) | too weak to decide | evidence against |
| W024 | B1 (whole) | 4/24 = 0.17 (0.07-0.36) | 1/24 = 0.04 (0.01-0.20) | 3/24 = 0.12 (0.04-0.31) | 4/4 = 1.00 (0.51-1.00) | too weak to decide | too weak to decide |
| W024 | B1 part 2 | 1/24 = 0.04 (0.01-0.20) | 2/24 = 0.08 (0.02-0.26) | 7/24 = 0.29 (0.15-0.49) | 4/4 = 1.00 (0.51-1.00) | too weak to decide | too weak to decide |
| W025 | B3 | 6/24 = 0.25 (0.12-0.45) | 9/24 = 0.38 (0.21-0.57) | 13/24 = 0.54 (0.35-0.72) | 4/4 = 1.00 (0.51-1.00) | too weak to decide | evidence against |
| W025 | B1 (whole) | 0/24 = 0.00 (0.00-0.14) | 1/24 = 0.04 (0.01-0.20) | 2/24 = 0.08 (0.02-0.26) | 4/4 = 1.00 (0.51-1.00) | too weak to decide | too weak to decide |
| W025 | B1 part 2 | 0/24 = 0.00 (0.00-0.14) | 3/24 = 0.12 (0.04-0.31) | 5/24 = 0.21 (0.09-0.41) | 4/4 = 1.00 (0.51-1.00) | too weak to decide | too weak to decide |
| W026 | B3 | 13/24 = 0.54 (0.35-0.72) | 14/24 = 0.58 (0.39-0.76) | 16/24 = 0.67 (0.47-0.82) | 4/4 = 1.00 (0.51-1.00) | evidence against | evidence against |
| W026 | B1 (whole) | 3/24 = 0.12 (0.04-0.31) | 1/24 = 0.04 (0.01-0.20) | 5/24 = 0.21 (0.09-0.41) | 4/4 = 1.00 (0.51-1.00) | too weak to decide | too weak to decide |
| W026 | B1 part 2 | 3/24 = 0.12 (0.04-0.31) | 2/24 = 0.08 (0.02-0.26) | 12/24 = 0.50 (0.31-0.69) | 4/4 = 1.00 (0.51-1.00) | too weak to decide | evidence against |

For an OCR row the band rests on the natural control where a text has one, else the synthetic one; for a hand-keyed row on the drift arm, or the natural arm where that is lower and the other copy is hand-keyed. W023's natural arm is keyed on an OCR copy, so it understates what a clean second copy would give and does not set the band.

### Control power, unit rules and counts that restart

Key numbered on the text's own unit stream with Beale's slips; **slip** scans the stream as it is, **noisy** after 1.55% of the units are lost or added (M8.36's measured line rate, assumed here; W026's is measured on verse lines) and initials misread at the row's rate. **wrestart**: a key counted from a page, chapter, piece or article start, with slips and the row's OCR noise or edition drift; found when z at that start reaches the restart threshold.

| Row | Rule | B3 | B1 part 2 |
|---|---|---|---|
| W005 | unit_line_noisy | 2/76 = 0.03 (0.01-0.09) too weak to decide | 0/76 = 0.00 (0.00-0.05) too weak to decide |
| W005 | unit_line_slip | 22/76 = 0.29 (0.20-0.40) too weak to decide | 2/76 = 0.03 (0.01-0.09) too weak to decide |
| W005 | unit_para_noisy | 2/76 = 0.03 (0.01-0.09) too weak to decide | 0/76 = 0.00 (0.00-0.05) too weak to decide |
| W005 | unit_para_slip | 8/76 = 0.10 (0.05-0.19) too weak to decide | 3/76 = 0.04 (0.01-0.11) too weak to decide |
| W005 | wrestart | 7/76 = 0.09 (0.04-0.18) too weak to decide | 1/76 = 0.01 (0.00-0.07) too weak to decide |
| W006 | unit_line_noisy | 2/15 = 0.13 (0.04-0.38) too weak to decide | 0/15 = 0.00 (0.00-0.20) too weak to decide |
| W006 | unit_line_slip | 8/15 = 0.53 (0.30-0.75) evidence against | 2/15 = 0.13 (0.04-0.38) too weak to decide |
| W006 | unit_para_noisy | 1/15 = 0.07 (0.01-0.30) too weak to decide | 0/9 = 0.00 (0.00-0.30) too weak to decide |
| W006 | unit_para_slip | 4/15 = 0.27 (0.11-0.52) too weak to decide | 2/9 = 0.22 (0.06-0.55) too weak to decide |
| W006 | wrestart | 1/15 = 0.07 (0.01-0.30) too weak to decide | 0/15 = 0.00 (0.00-0.20) too weak to decide |
| W007 | unit_line_noisy | 7/102 = 0.07 (0.03-0.14) too weak to decide | 1/102 = 0.01 (0.00-0.05) too weak to decide |
| W007 | unit_line_slip | 34/102 = 0.33 (0.25-0.43) too weak to decide | 16/102 = 0.16 (0.10-0.24) too weak to decide |
| W007 | unit_para_noisy | 2/102 = 0.02 (0.01-0.07) too weak to decide | 0/93 = 0.00 (0.00-0.04) too weak to decide |
| W007 | unit_para_slip | 15/102 = 0.15 (0.09-0.23) too weak to decide | 2/93 = 0.02 (0.01-0.07) too weak to decide |
| W007 | wrestart | 5/102 = 0.05 (0.02-0.11) too weak to decide | 2/102 = 0.02 (0.01-0.07) too weak to decide |
| W016 | unit_entry_noisy | 0/9 = 0.00 (0.00-0.30) too weak to decide | - |
| W016 | unit_entry_slip | 0/9 = 0.00 (0.00-0.30) too weak to decide | - |
| W016 | unit_line_noisy | 0/9 = 0.00 (0.00-0.30) too weak to decide | 0/9 = 0.00 (0.00-0.30) too weak to decide |
| W016 | unit_line_slip | 2/9 = 0.22 (0.06-0.55) too weak to decide | 2/9 = 0.22 (0.06-0.55) too weak to decide |
| W016 | unit_para_noisy | 0/9 = 0.00 (0.00-0.30) too weak to decide | 0/9 = 0.00 (0.00-0.30) too weak to decide |
| W016 | unit_para_slip | 2/9 = 0.22 (0.06-0.55) too weak to decide | 0/9 = 0.00 (0.00-0.30) too weak to decide |
| W016 | wrestart | 0/9 = 0.00 (0.00-0.30) too weak to decide | 0/9 = 0.00 (0.00-0.30) too weak to decide |
| W021 | unit_p_noisy | 1/8 = 0.12 (0.02-0.47) too weak to decide | - |
| W021 | unit_p_slip | 1/8 = 0.12 (0.02-0.47) too weak to decide | - |
| W021 | wrestart | 81/276 = 0.29 (0.24-0.35) too weak to decide | 38/272 = 0.14 (0.10-0.19) too weak to decide |
| W023 | unit_entry_noisy | 0/6 = 0.00 (0.00-0.39) too weak to decide | - |
| W023 | unit_entry_slip | 0/6 = 0.00 (0.00-0.39) too weak to decide | - |
| W023 | unit_para_noisy | 0/39 = 0.00 (0.00-0.09) too weak to decide | 0/39 = 0.00 (0.00-0.09) too weak to decide |
| W023 | unit_para_slip | 9/39 = 0.23 (0.13-0.38) too weak to decide | 2/39 = 0.05 (0.01-0.17) too weak to decide |
| W023 | wrestart | 7/39 = 0.18 (0.09-0.33) too weak to decide | 2/39 = 0.05 (0.01-0.17) too weak to decide |
| W024 | unit_line_noisy | 0/12 = 0.00 (0.00-0.24) too weak to decide | 0/12 = 0.00 (0.00-0.24) too weak to decide |
| W024 | unit_line_slip | 8/12 = 0.67 (0.39-0.86) evidence against | 2/12 = 0.17 (0.05-0.45) too weak to decide |
| W024 | wrestart | 3/12 = 0.25 (0.09-0.53) too weak to decide | 1/12 = 0.08 (0.01-0.35) too weak to decide |
| W025 | unit_para_noisy | 0/12 = 0.00 (0.00-0.24) too weak to decide | 0/12 = 0.00 (0.00-0.24) too weak to decide |
| W025 | unit_para_slip | 0/12 = 0.00 (0.00-0.24) too weak to decide | 2/12 = 0.17 (0.05-0.45) too weak to decide |
| W025 | wrestart | 2/12 = 0.17 (0.05-0.45) too weak to decide | 1/12 = 0.08 (0.01-0.35) too weak to decide |
| W026 | unit_line_noisy | 0/12 = 0.00 (0.00-0.24) too weak to decide | 0/12 = 0.00 (0.00-0.24) too weak to decide |
| W026 | unit_line_slip | 2/12 = 0.17 (0.05-0.45) too weak to decide | 0/12 = 0.00 (0.00-0.24) too weak to decide |
| W026 | unit_para_noisy | 0/12 = 0.00 (0.00-0.24) too weak to decide | 0/12 = 0.00 (0.00-0.24) too weak to decide |
| W026 | unit_para_slip | 3/12 = 0.25 (0.09-0.53) too weak to decide | 2/12 = 0.17 (0.05-0.45) too weak to decide |
| W026 | wrestart | 8/12 = 0.67 (0.39-0.86) evidence against | 1/12 = 0.08 (0.01-0.35) too weak to decide |

### Control power, letter counts

Number n -> the n-th letter from a start in the text's own letters, the count slipping by one letter 0, 1 or 2 times per 1,000 letters (M8.35's letter control); scanned in a slice of 150,000 letters around the key; found when z within 12 letters of the true start reaches the row's letter threshold. OCR letter errors are not simulated: for the OCR rows this is the power for a key counted on the OCR text itself.

| Row | B3: 0 / 1 / 2 slips per 1,000 | B1 part 2: 0 / 1 / 2 slips per 1,000 |
|---|---|---|
| W005 | 34/38 / 18/38 / 14/38 | 34/38 / 11/38 / 6/38 |
| W006 | 5/5 / 4/5 / 4/5 | 5/5 / 3/5 / 1/5 |
| W007 | 34/34 / 30/34 / 24/34 | 34/34 / 21/34 / 11/34 |
| W016 | 3/3 / 3/3 / 3/3 | 3/3 / 2/3 / 1/3 |
| W021 | 46/46 / 43/46 / 30/46 | 46/46 / 24/46 / 13/46 |
| W023 | 13/13 / 10/13 / 12/13 | 13/13 / 10/13 / 8/13 |
| W024 | 6/6 / 4/6 / 6/6 | 6/6 / 2/6 / 3/6 |
| W025 | 6/6 / 5/6 / 5/6 | 6/6 / 5/6 / 3/6 |
| W026 | 6/6 / 5/6 / 5/6 | 6/6 / 5/6 / 1/6 |

### Control power, OCR-tolerant matcher

OCR rows: 3 natural and 3 synthetic trials per text and cipher. Hand-keyed rows: natural, drift and slip arms as above (4 trials each per Hening volume, 12 for W024, W025 and W026, 1 per sampled *Dispatch* issue). Hyphenated = 1. Found: a candidate that recovers at least 25% of the plaintext has rz at or above the cipher's threshold. In brackets: trials in which some candidate recovered the key, whatever its rz.

| Row | Cipher | natural | synthetic / drift | slip | Row power | Band if nothing crosses | Band for a key numbered on this copy's text |
|---|---|---|---|---|---|---|---|
| W005 | B3 | 38/42 = 0.91 (0.78-0.96) [42] | 99/114 = 0.87 (0.79-0.92) [114] | - | 100/114 = 0.88 (0.80-0.93) | evidence against | - |
| W005 | B1 part 2 | 7/18 = 0.39 (0.20-0.61) [17] | 28/114 = 0.25 (0.18-0.33) [101] | - | 27/114 = 0.24 (0.17-0.32) | too weak to decide | - |
| W005 | B1 (whole) | 9/18 = 0.50 (0.29-0.71) [16] | 74/114 = 0.65 (0.56-0.73) [110] | - | 69/114 = 0.60 (0.51-0.69) | evidence against | - |
| W006 | B3 | 9/12 = 0.75 (0.47-0.91) [12] | 12/15 = 0.80 (0.55-0.93) [15] | - | 12/15 = 0.80 (0.55-0.93) | evidence against | - |
| W006 | B1 part 2 | 0/6 = 0.00 (0.00-0.39) [5] | 4/15 = 0.27 (0.11-0.52) [11] | - | 3/15 = 0.20 (0.07-0.45) | too weak to decide | - |
| W006 | B1 (whole) | 2/6 = 0.33 (0.10-0.70) [5] | 7/15 = 0.47 (0.25-0.70) [15] | - | 7/15 = 0.47 (0.25-0.70) | too weak to decide | - |
| W007 | B3 | 26/30 = 0.87 (0.70-0.95) [29] | 89/102 = 0.87 (0.79-0.92) [102] | - | 90/102 = 0.88 (0.81-0.93) | evidence against | - |
| W007 | B1 part 2 | 4/9 = 0.44 (0.19-0.73) [8] | 26/102 = 0.26 (0.18-0.35) [96] | - | 26/102 = 0.26 (0.18-0.35) | too weak to decide | - |
| W007 | B1 (whole) | 4/9 = 0.44 (0.19-0.73) [9] | 48/102 = 0.47 (0.38-0.57) [98] | - | 48/102 = 0.47 (0.38-0.57) | too weak to decide | - |
| W016 | B3 | 3/3 = 1.00 (0.44-1.00) [3] | 8/9 = 0.89 (0.56-0.98) [9] | - | 8/9 = 0.89 (0.56-0.98) | evidence against | - |
| W016 | B1 part 2 | 1/3 = 0.33 (0.06-0.79) [3] | 3/9 = 0.33 (0.12-0.65) [8] | - | 2/9 = 0.22 (0.06-0.55) | too weak to decide | - |
| W016 | B1 (whole) | 1/3 = 0.33 (0.06-0.79) [3] | 4/9 = 0.44 (0.19-0.73) [9] | - | 4/9 = 0.44 (0.19-0.73) | too weak to decide | - |
| W021 | B3 | - | 128/138 = 0.93 (0.87-0.96) [138] | 136/138 = 0.99 (0.95-1.00) [138] | 128/138 = 0.93 (0.87-0.96) | closed | closed |
| W021 | B1 part 2 | - | 74/138 = 0.54 (0.45-0.62) [135] | 85/138 = 0.62 (0.53-0.69) [135] | 74/138 = 0.54 (0.45-0.62) | evidence against | evidence against |
| W021 | B1 (whole) | - | 99/138 = 0.72 (0.64-0.79) [138] | 129/138 = 0.94 (0.88-0.96) [138] | 99/138 = 0.72 (0.64-0.79) | evidence against | closed |
| W023 | B3 | 9/48 = 0.19 (0.10-0.32) [38] | 48/52 = 0.92 (0.82-0.97) [52] | 49/52 = 0.94 (0.84-0.98) [52] | 48/52 = 0.92 (0.82-0.97) | closed | closed |
| W023 | B1 part 2 | 0/44 = 0.00 (0.00-0.08) [10] | 24/52 = 0.46 (0.33-0.59) [48] | 32/52 = 0.61 (0.48-0.73) [50] | 24/52 = 0.46 (0.33-0.59) | too weak to decide | evidence against |
| W023 | B1 (whole) | 1/44 = 0.02 (0.00-0.12) [21] | 33/52 = 0.64 (0.50-0.75) [52] | 40/52 = 0.77 (0.64-0.86) [52] | 33/52 = 0.64 (0.50-0.75) | evidence against | evidence against |
| W024 | B3 | 12/12 = 1.00 (0.76-1.00) [12] | 11/12 = 0.92 (0.65-0.98) [12] | 11/12 = 0.92 (0.65-0.98) [12] | 11/12 = 0.92 (0.65-0.98) | closed | closed |
| W024 | B1 part 2 | 4/12 = 0.33 (0.14-0.61) [11] | 5/12 = 0.42 (0.19-0.68) [12] | 8/12 = 0.67 (0.39-0.86) [12] | 4/12 = 0.33 (0.14-0.61) | too weak to decide | evidence against |
| W024 | B1 (whole) | 7/12 = 0.58 (0.32-0.81) [12] | 10/12 = 0.83 (0.55-0.95) [12] | 9/12 = 0.75 (0.47-0.91) [12] | 7/12 = 0.58 (0.32-0.81) | evidence against | evidence against |
| W025 | B3 | 11/12 = 0.92 (0.65-0.98) [12] | 12/12 = 1.00 (0.76-1.00) [12] | 11/12 = 0.92 (0.65-0.98) [12] | 11/12 = 0.92 (0.65-0.98) | closed | closed |
| W025 | B1 part 2 | 2/12 = 0.17 (0.05-0.45) [12] | 4/12 = 0.33 (0.14-0.61) [11] | 10/12 = 0.83 (0.55-0.95) [12] | 2/12 = 0.17 (0.05-0.45) | too weak to decide | closed |
| W025 | B1 (whole) | 10/12 = 0.83 (0.55-0.95) [12] | 9/12 = 0.75 (0.47-0.91) [12] | 10/12 = 0.83 (0.55-0.95) [12] | 9/12 = 0.75 (0.47-0.91) | evidence against | closed |
| W026 | B3 | 12/12 = 1.00 (0.76-1.00) [12] | 9/12 = 0.75 (0.47-0.91) [12] | 12/12 = 1.00 (0.76-1.00) [12] | 9/12 = 0.75 (0.47-0.91) | evidence against | closed |
| W026 | B1 part 2 | 8/12 = 0.67 (0.39-0.86) [12] | 8/12 = 0.67 (0.39-0.86) [12] | 5/12 = 0.42 (0.19-0.68) [12] | 8/12 = 0.67 (0.39-0.86) | evidence against | too weak to decide |
| W026 | B1 (whole) | 10/12 = 0.83 (0.55-0.95) [12] | 9/12 = 0.75 (0.47-0.91) [12] | 11/12 = 0.92 (0.65-0.98) [12] | 9/12 = 0.75 (0.47-0.91) | evidence against | closed |

**Band rule.** Per row and cipher, if nothing survives the acceptance rule. OCR rows (W005, W006, W007, W016): the control is the natural one where the text has it (key numbered on the clean reprint, 2 or more trials), else the synthetic one at the text's rates; trials pooled over the row. Exact count: closed needs power >= 0.80 and at least 80% of the row's words in texts with a natural control or a measured event rate <= 1.25%. OCR-tolerant matcher: closed needs power >= 0.80, the row's measured event rate <= 1.25% (M8.8's rule) and at least 80% of the row's words in texts whose rate was measured on a clean reprint. The row takes the band of the statistic with the higher control power for that cipher. Hand-keyed rows (W021, W023, W024, W025, W026), either statistic: the band is that of the drift arm (Beale's slips and an edition that differs at M8.25's rate), or of the natural arm if that is lower and the row's other copy is hand-keyed (W024, W025, W026); the row takes the statistic with the higher power. The slip arm (Beale's slips, a key numbered on this very text) gives the band for a key made from this copy's text and is stated beside it. Power >= 0.80 without the closure condition, or 0.50-0.80: evidence against; below 0.50: too weak to decide. Unit rules: the slip arm for a key numbered on this copy's units; the noisy arm cannot close a rule where its rate is assumed. Any value at or above its threshold is a candidate, not a find: it is recorded with its decode and goes to acceptance rule A2 (held-out halves), then A3-A7.

**What a band covers.** A hand-keyed row's band is for a key numbered on a printing whose text differs from this transcription at the rate M8.25 measured between hand-keyed editions (0.033 events per 10 words), with Beale's slips; for W024, W025 and W026 it is also held to the natural control between two hand-keyed copies (measured drift 0.06-0.08 events per 10 words). It does not cover a count that takes in what the builders left out: Hening's side notes, the running heads, the web author's notes. For Hening the natural control keyed on the Internet Archive OCR, which runs the side notes into the lines and has its own OCR error (0.32 events per 10 words between the two copies), is found far less often and is reported beside the band; it is a lower bound, not the band. An OCR row's band is for a key numbered on a clean printing of the same text and read through this OCR; no OCR row can be closed here, because the rate was measured on under 80% of the row's words or is above 1.25%.

## Result

All 1,471 texts scanned (0 errors, 0 too short for every target). **At or above a frozen threshold: 0 (exact count), 0 (matcher)**; H235 flags: 0 of 4 tests. Alphabet-walk values at or above the word threshold (possible construction sources, not decipherment candidates): 0.

Highest value per family and cipher over all rows, with the frozen threshold:

| Family | Cipher | Best | Threshold | Text |
|---|---|---|---|---|
| alpha | B1 part 1 | 6.054 | 7.277 | W005.llsp001 |
| alpha | B1 part 2 | 6.131 | 7.277 | W005.llsp034 |
| alpha | B3 | 6.343 | 7.277 | W005.llsp019 |
| alpha_eol | B1 part 2 | 5.778 | 7.277 | W005.llsp030 |
| alpha_eol | B3 | 6.105 | 7.277 | W005.llsp002 |
| alpha_hs | B1 part 2 | 6.439 | 7.277 | W021.D_021_008 |
| alpha_hs | B3 | 6.325 | 7.277 | W021.D_018_131 |
| letters | B1 part 2 | 6.087 | 8.056 | W021.D_027_014 |
| letters | B3 | 6.692 | 10.943 | W005.llsp031 |
| quad | B1 (whole) | 5.019 | 7.277 | W007.lljc002 |
| quad | B1 numbers <= 1312 | 5.129 | 7.277 | W021.D_025_139 |
| quad | B1 part 2 | 5.537 | 7.277 | W021.D_020_120 |
| quad | B3 | 5.146 | 7.277 | W005.llsp015 |
| quad_eol | B1 part 2 | 5.224 | 7.277 | W005.llsp001 |
| quad_eol | B3 | 5.021 | 7.277 | W005.llsp015 |
| quad_hs | B1 part 2 | 5.413 | 7.277 | W005.llsp013 |
| quad_hs | B3 | 5.22 | 7.277 | W005.llsp015 |
| refine_gain | B1 part 2 | 1.564 | 3.172 | W021.D_020_039a |
| refine_gain | B3 | 1.886 | 3.338 | W021.D_020_034 |
| unit_entry_cont | B3 | 3.525 | 5.765 | W016.v1 |
| unit_entry_restart | B3 | 1.472 | 4.886 | W023.v05 |
| unit_item_cont | B3 | 3.311 | 7.0 (no null in the sample) | W021.D_026_086 |
| unit_item_restart | B3 | 2.844 | 7.0 (no null in the sample) | W021.D_025_011a |
| unit_line_cont | B1 part 2 | 5.074 | 6.407 | W005.llsp006 |
| unit_line_cont | B3 | 4.787 | 5.618 | W005.llsp006 |
| unit_line_restart | B1 part 2 | 3.261 | 5.439 | W005.llsp036 |
| unit_line_restart | B3 | 2.329 | 4.87 | W016.v3 |
| unit_p_cont | B3 | 4.346 | 6.337 | W021.D_018_128 |
| unit_para_cont | B1 part 2 | 4.704 | 6.393 | W005.llsp036 |
| unit_para_cont | B3 | 4.717 | 6.234 | W005.llsp036 |
| unit_para_restart | B1 part 2 | 3.002 | 5.46 | W005.llsp036 |
| unit_para_restart | B3 | 3.062 | 5.479 | W005.llsp036 |
| word_restart | B1 part 2 | 3.857 | 5.194 | W021.D_019_145 |
| word_restart | B3 | 3.387 | 5.105 | W021.D_021_114 |

Highest quadgram z per row (word counts, any convention; letters):

| Row | B3 | B1 (whole) | B1 part 2 | Letters B3 | Letters B1 part 2 | Refinement gain B3 / B1 part 2 |
|---|---|---|---|---|---|---|
| W005 | 5.22 | 4.943 | 5.413 | 6.692 | 6.085 | 1.382 / 0.998 |
| W006 | 4.378 | 4.362 | 4.55 | 5.41 | 5.454 | 0.948 / 0.597 |
| W007 | 4.612 | 5.019 | 4.81 | 5.011 | 5.102 | 1.481 / 1.052 |
| W016 | 3.887 | 3.945 | 4.367 | 4.919 | 5.232 | 0.626 / 0.271 |
| W021 | 5.175 | 5.012 | 5.537 | 5.518 | 6.087 | 1.886 / 1.564 |
| W023 | 4.349 | 4.444 | 4.58 | 5.379 | 5.518 | 1.004 / 0.996 |
| W024 | 4.796 | 4.647 | 4.889 | 4.981 | 4.241 | 1.384 / 0.323 |
| W025 | 4.841 | 4.061 | 4.997 | 4.548 | 4.393 | 1.075 / 0.77 |
| W026 | 4.939 | 4.659 | 4.366 | 4.654 | 4.646 | 0.942 / 0.414 |

OCR-tolerant matcher:

| Cipher | Convention | Units scanned | Highest rz | Threshold | Text, unit |
|---|---|---|---|---|---|
| B3 | hs1 | 3,281 | 5.513 | 7.10 | W021.D_023_040, unit 0 |
| B1 part 2 | hs1 | 3,270 | 5.554 | 6.28 | W021.D_025_131, unit 0 |
| B1 (whole) | hs1 | 3,270 | 5.682 | 7.00 | W021.D_026_064, unit 0 |

### Candidates at or above a threshold

None.

### Best candidate below the thresholds, per cipher (word counts)

- B3: z 5.22 (quad_hs) at word 217594 of W005.llsp015; decode `tsioisopsttisstpoootattsototifttttottosoottttttsttitsststsfotiototctistotototost`.
- B1 (whole): z 5.019 (quad) at word 33726 of W007.lljc002; decode `ibaabtttoaaroaatettasasubmrdgasoirsatotchaorisgtsmssootctboooopsthasocotsabsitsd`.
- B1 part 2: z 5.537 (quad) at word 11255 of W021.D_020_120; decode `odcotoaosaopastoantootttasatistasitlettttawsshoawiotptatattleptcittciaarcantitas`.
- B3, matcher: rz 5.513 (z_ref 6.961, 216 slips) at word 3009 of W021.D_023_040, hs1; decode `oasndoytiafouotfatntrairoeaatesoetseagmonowabotsatetoeamoirimrnnookrtoptoortteit`.
- B1 part 2, matcher: rz 5.554 (z_ref 6.39, 96 slips) at word 5309 of W021.D_025_131, hs1; decode `mottbataaloorshatteoraltahtedhatafaiitoattptoptaattttactottityhositttochalthfhsa`.
- B1 (whole), matcher: rz 5.682 (z_ref 6.593, 96 slips) at word 1343 of W021.D_026_064, hs1; decode `tasosnartouttnoiohgwatcohatdolahfdawsaptitsstppasgtradasohfwoafawoubtietteathacb`.

## Bands

The frozen bands; they apply to a row and cipher in which no candidate survives the acceptance rule. Power in brackets, and the statistic the band rests on.

| Row | B3 | B1 (whole) | B1 part 2 | A key numbered on this copy's text, with Beale's slips (B3 / B1 / B1 part 2) |
|---|---|---|---|---|
| W005 American State Papers (OCR, printed 1832-61) | evidence against (0.88; OCR-tolerant matcher) | evidence against (0.60; OCR-tolerant matcher) | too weak to decide (0.24; OCR-tolerant matcher) | - |
| W006 Elliot's Debates (OCR, 1836) | evidence against (0.80; OCR-tolerant matcher) | too weak to decide (0.47; OCR-tolerant matcher) | too weak to decide (0.20; OCR-tolerant matcher) | - |
| W007 Journals of the Continental Congress (OCR of the 1904-37 edition) | evidence against (0.88; OCR-tolerant matcher) | too weak to decide (0.47; OCR-tolerant matcher) | too weak to decide (0.26; OCR-tolerant matcher) | - |
| W016 U.S. Statutes at Large vols. 1-3 (ALTO OCR, printed 1845-46) | evidence against (0.89; OCR-tolerant matcher) | too weak to decide (0.44; OCR-tolerant matcher) | too weak to decide (0.22; OCR-tolerant matcher) | - |
| W021 Richmond Daily Dispatch 1860-65 (hand-keyed TEI) | closed (0.93; OCR-tolerant matcher) | evidence against (0.72; OCR-tolerant matcher) | evidence against (0.54; OCR-tolerant matcher) | closed / closed / evidence against |
| W023 Hening's Statutes (hand-keyed HTML) | closed (0.92; OCR-tolerant matcher) | evidence against (0.64; OCR-tolerant matcher) | too weak to decide (0.46; OCR-tolerant matcher) | closed / evidence against / evidence against |
| W024 Prayer book, 1790 first edition (typeset PDF) | closed (0.92; OCR-tolerant matcher) | evidence against (0.58; OCR-tolerant matcher) | too weak to decide (0.33; OCR-tolerant matcher) | closed / evidence against / evidence against |
| W025 Prayer book of 1789 (HTML, composite text) | closed (0.92; OCR-tolerant matcher) | evidence against (0.75; OCR-tolerant matcher) | too weak to decide (0.17; OCR-tolerant matcher) | closed / closed / closed |
| W026 Watts, Psalms and Hymns (hand-keyed text) | evidence against (0.75; OCR-tolerant matcher) | evidence against (0.75; OCR-tolerant matcher) | evidence against (0.67; OCR-tolerant matcher) | closed / closed / evidence against |

W007 is the 1904-37 edition: its bands say what this scan can see in that edition's text, not in a printing Beale or the pamphlet's author could have held.

What a band covers. A hand-keyed row's band is for a key numbered on a printing whose text differs from this transcription at the rate M8.25 measured between hand-keyed editions (0.033 events per 10 words), with Beale's slips; for W024, W025 and W026 it is also held to the natural control between two hand-keyed copies (measured drift 0.06-0.08 events per 10 words). It does not cover a count that takes in what the builders left out: Hening's side notes, the running heads, the web author's notes. For Hening the natural control keyed on the Internet Archive OCR, which runs the side notes into the lines and has its own OCR error (0.32 events per 10 words between the two copies), is found far less often and is reported beside the band; it is a lower bound, not the band. An OCR row's band is for a key numbered on a clean printing of the same text and read through this OCR; no OCR row can be closed here, because the rate was measured on under 80% of the row's words or is above 1.25%. (Hening, B3, natural control: 9/48 = 0.19 (0.10-0.32).)

## Deviations

None after the freeze (commit cd44f52, 2026-12-06 12:43:22 EST): the module is byte for byte the frozen one (its sha256 is in the frozen file), and both real passes ran from it.

Notes on the work before the freeze (design choices, not deviations):

1. **Aligner.** The brief names `newspapers_ocr.measure` for the OCR rates; M8.36's segment aligner (`edition_drift`'s) is used instead, so that the rates, the alignment maps and the natural controls rest on one alignment and compare with M8.36's figures. An event is a change of the running word offset; edition differences count.
2. **One correction to that aligner's wrapper.** `edition_drift.drift_stats` returns nothing for a stretch that aligns as one unbroken run (no event at all), and M8.36's wrapper then leaves the stretch out. Here such a stretch is kept with zero events (`measure_seq`); without this the cleanest reprints would be missing from the rate.
3. **Which copies are tried.** A copy is aligned to a text when 30% of the 5-word sequences of the copy, or of some 2,000-word stretch of it, are in the text; the alignment then runs on the stretch of the text that holds them. A first rule (10% of the whole copy) brought in documents that only share statutory formulas and was replaced before any rate was used. A first alignment pass over four volumes used the whole text instead of the stretch; it was discarded and rerun so that every text is measured one way.
4. **Quality bar.** An aligned stretch counts toward a rate, or carries a natural control, only if at least 80% of its words sit in matched runs. Successive treaties with one power, and statutes re-enacted with changes, align at 60-80% and are different documents.
5. **Family and alpha.** The brief makes the family every text x target x statistic x convention x rule. Alpha 0.01 is split equally over six statistic groups, as M8.35 did; M8.36 gave each family 0.01. No M8.7 or M8.8 threshold is reused, because no family here matches theirs.
6. **Nulls on a sample.** The word and letter null and the unit nulls use every 4th volume of W005 and W007, every 10th issue of W021, every 3rd Hening volume and all other texts, one fresh shuffle per stream and target; the rows' histograms are weighted back to the family's composition.
7. **Controls on a sample (W021).** The *Dispatch* controls use every 10th issue (138 issues). There is no second copy of any issue, so its natural arm is empty and the drift arm stands in.
8. **Unit noise.** No clean copy keeps the printed lines of W005, W006, W007, W016 or W024, so the noisy unit arm uses M8.36's pooled line rate (1.55%) as an assumption and cannot close a rule; W026's line rate is measured on verse lines.
9. **Statutes at Large side notes.** The side notes are removed by geometry where the gutter is found. The scan reads the text without them; a count that includes the side notes in reading order is not scanned.
10. **Prayer book.** Neither file holds the Psalter, and the PDF ends with the Selections of Psalms. W025's 27 pages are joined in the order of the book's table of contents; the web author's collation notes are removed by a year-and-keyword rule that also removes one paragraph of text that ends in such a note.
11. **B1 whole** is scanned under one hyphen convention (hyphenated = 1), as `score_body` does; B3 and B1 part 2 under two or three.
12. **Trial counts.** OCR rows: 4 natural, 4 synthetic, 2 noslip, 1 exact per text and cipher (W005, 38 volumes of about a million words each: 2, 2, 1, 1). A text's natural control is used when it has at least 2 trials. Hening: 4 natural, 4 drift, 4 slip, 1 exact per volume. W024, W025, W026: 24, 24, 24, 4. *Dispatch* sample: 2 drift, 2 slip, 1 exact per issue. Matcher: 3 natural, 3 synthetic per OCR text and cipher.
13. **Letter thresholds per row.** The first threshold fit pooled the word and letter nulls of all rows and gave z >= 9.6 for every sliding scan. The cause was the State Papers' letter streams (tables, columns of "do.", rows of figures: null maximum 6.5 against 5.2 for the word streams). The sliding group's alpha is therefore split: half to the word counts, pooled over rows; half to the letter counts, a ninth to each row, each row's threshold from its own letter null (extra null passes were run for the rows with few letter starts). Decided from the nulls alone; no real cipher had been scored.
14. **Letter-count controls** were added with that change (the count slipping 0, 1 or 2 times per 1,000 letters, as M8.35), scanned in a 150,000-letter slice.
15. **The matcher on the hand-keyed rows.** The brief gave the hand-keyed rows the exact-count pipeline. Its controls came back weak there as well (B3 found in a quarter to a half of the drift trials, B1 almost never), so the OCR-tolerant matcher was added to those rows before the freeze, with its own null stratum (10% of their scan units) and its own natural, drift and slip controls. They keep the exact-count pipeline. Decided from control power alone; no real cipher had been scored.
16. **The matcher scans one hyphen convention** (a hyphenated word = one word), where M8.36b scanned two for B3: the other count differs by one split per hyphenated word (0.3% of the words), an offset event of the kind the matcher follows. Its thresholds are set for the windows of every row, and a row is scanned for a cipher only where the matcher's control power is at least 0.10 and higher than the exact count's.
17. **B1 (whole), matcher null enlarged.** With 10% of the units the generalized Pareto fit for B1 was unstable (bootstrap upper bound 12.0 against a point estimate of 8.3; null maximum 5.0), so a second draw of 20% of the units was added for B1 in both strata before the freeze.

## What would change the verdict

- A hand-corrected text of the OCR rows: with the OCR's 1-3 offset events per 100 words an exactly counted key is found, a slipped one mostly not (the noslip and synthetic arms).
- For the hand-keyed rows the limit is Beale's own slips plus edition drift, not the text: the slip arm is the ceiling of a statistic on a perfect copy. B1 and B1 part 2 use numbers up to 2,906, so a key must hold its count over three times B3's span; that is where both statistics lose them.
- The Psalter (not in either prayer-book file), Hening volumes 3 and 4 in a second copy, and a second copy of any *Dispatch* issue.
- Any candidate above a frozen threshold that passes the acceptance rule A2-A7 on a second copy.

## Files

- Code: `beale/m837_period_web.py` (`step0`, `samples`, `align`, `sizes`, `null`, `nullfit`, `power`, `oinv`, `onull`, `ofit`, `ocontrols`, `freeze`, `mark`, `scan`, `oscan`, `a2`, `report`; run with `.venv/bin/python -I`); runner `beale/m837_run.sh <stage>`.
- `results/period_web.json`: step 0, rates, the frozen thresholds and power, the real maxima, candidates.
- `data/derived/period_web_scan/` (untracked): `text/`, `step0.jsonl`, `align*.jsonl`, `align/`, `sizes*.jsonl`, `null.part*.npz`, `thresholds.json`, `power.part*.jsonl`, `onull_*.jsonl`, `othresholds.json`, `ocontrols.part*.jsonl`, `frozen.json`, `scan/`, `oscan/`, `a2.json`, `run.log`.
