Status: done (2026-12-06 04:35). **No find.** Every scanned text of English Wikisource is below every frozen threshold in the calibrated family (stratum A); the 31 candidates in the uncalibrated stratum B are artifacts of one concordance and fail the first acceptance checks. Thresholds and control power were frozen at 2026-12-06 01:12 (commit b29498e) before any real cipher was scored.

# M8.35 (ledger H251): English Wikisource as a key source

## Question

Is any text of English Wikisource (dump of 2026-12-01) the key of B3, B1 or B1 part 2 (`B1[206:]`), read as a word count, a letter count, a count of printed lines, or a count that restarts on each printed page? Wikisource adds proofread transcriptions of scanned books, many of them not on Project Gutenberg, and it keeps the printed lines and pages that Gutenberg throws away.

## Design

**Input.** `data/raw/wikisource_en/enwikisource-20261201-pages-articles.xml.bz2` (3,453,940,263 bytes), read once as a stream (`bz2` and an incremental XML parser, 27 minutes). The pass wrote gzip shards of the raw wikitext of the pages this workstream uses; nothing was unpacked whole.

| Namespace | Pages in the dump | Used |
|---|---|---|
| 0 (works) | 786,704, of which 135,309 redirects | 651,395 |
| 104 (`Page:`) | 3,853,892: level 4 (validated) 792,694; level 3 (proofread) 1,618,273; level 1 (not proofread) 1,080,201; level 2 (problematic) 55,316; level 0 (no text) 305,313 | the 2,410,967 pages of level 3 or 4 |
| 106 (`Index:`) | 43,733 | all (year, title, page order) |

**Texts.**
- **(a) Namespace 0.** Every page with its own wikitext is a text. A work split over subpages is also scanned as one text, its pages joined in reading order (the headers' `next` links from the root page, then natural order of the titles for pages the chain misses). 227,768 + 102,225 + 23,785 + 24,601 namespace-0 pages only transclude a scan (`<pages index=… />`); their text is in (b).
- **(b) `Index:` works.** Every index rebuilt from its `Page:` pages of proofreading level 3 or 4, in page order (the number after the slash; for indexes made of single images, the order of the index's page list). Line breaks and page boundaries are kept. A word broken across two pages is joined and counted on the page where it starts; line-end hyphens inside a page are joined.
- **Dating.** (b): the `Year` field of the index. (a): the `year` field of the page's header, else the root page's, else a category of the form "1885 works". Tiers: to 1822; 1823-1885; after 1885 (counted, not scanned); undated (scanned, reported apart). A later edition of an early work is in the tier of the edition.
- **Too short.** Texts under 975 words (B3's largest number) cannot key any target and are not scanned.

**Cleaner** (`clean_wikitext`). Dropped: `<noinclude>` blocks (in the `Page:` namespace these hold the running head, the page number and the footer), comments, `<ref>` notes, tables, the header box, navigation, license and maintenance templates, images, categories and side notes. Kept: the text argument of formatting templates, section headings as words, link labels, poems. `{{hws}}` and `{{hwe}}` give the printed pieces of a word broken across pages.
- The brief said "templates dropped". On the project's own copy of *The Beale Papers* (S08, the 23 raw `Page:` files) that loses the title page, the letters' date lines and the whole numbered Declaration, which all sit inside templates. So a template that the rule table does not know keeps its longest positional argument, or becomes a space if it has none.
- **Test.** The 23 cleaned pages give 9,081 words. They equal the rendered copy the project analyzed (S09, 9,129 words) word for word, except for the 48 words of the license box that the rendered page adds at the end. Page by page, 16 of 23 pages are identical and the other 7 differ only in which page a word broken across two pages is counted on. The self-test has 34 further checks on hand-made XML and wikitext; all pass (`data/derived/wikisource_scan/selftest.json`).
- **Measured on the dump.** 13,959,725 template uses; 1,913,291 (13.7%) are of templates outside the rule table, and their kept arguments are 11.2 million of 1,052.6 million words (1.1%). 93,292 tables were dropped.

**Scans** on every scanned text:
- `gutenberg_scan.score_body`: quadgram z for B3, B1, B1 within the key (numbers ≤ 1312) and B1 part 2, and the alphabet-walk statistic, with a hyphenated word counted as one word; B3 and B1 part 2 again with a hyphenated word counted as two.
- `letter_scan.score_letters`: letter count, B3 and B1 part 2.
- Slip refinement (`drift_refine.refine_batch`) of the top 3 starts of B3 and B1 part 2 under each hyphen convention, only for texts of at least 20,000 words (the open item from M8.26).
- On (b) also the reading rules of `beale/period_units.py`: the initials of the printed lines as a continuous stream; a count of lines restarting on each page; a count of words restarting on each page (pages with at least as many lines or words as the target's largest number).

**One family, six groups.** The family is every scanned text × target × statistic × convention (× rule on (b)), at family-wise α = 0.01, split equally over six statistic groups (α = 0.00167 each): word quadgram, alphabet walk, letter count, line-initial, restart per page, refinement gain.

**Null.** Synthetic ciphers shaped like each target and keyed to nothing: English plaintext from a local Gutenberg book, encoded with the target's number distribution and Beale-like slips on a slice of another local book whose words were put in random order. No real cipher is involved, and a Wikisource copy of the same book cannot be a true key inside the null.

**Stream check (stratum A and stratum B).** The first null, run on every text, had a tail no threshold could live with: a keyless cipher reached z = 30 on the Deseret-alphabet *Book of Mormon* (99.9% of its word initials are not Latin letters) and z = 6 to 8 on registers and concordances. On such streams most starts decode to the same few letters, so any start in a passage of ordinary prose stands far above the text's mean, whatever the cipher. The calibrated family is therefore **stratum A**: texts whose word-initial stream passes three checks that involve no real cipher:
1. the largest z of 2 keyless synthetic ciphers per shape (B3, B1 part 2), seeded by the text's id, is below √(2 ln max(words, 1000)) + 1.0;
2. the index of coincidence of the word initials is at most 0.12;
3. at most 10% of the initials are not Latin letters.

Stratum A is 99.3% of the sampled texts and 99.26% of their words. **Stratum B** (the rest) is scanned and reported apart, outside the calibrated family: there a quadgram, letter, line or page candidate must also be 2.0 above the text's own keyless-cipher z, and a gain candidate 2.0 above the gain threshold. That rule is not calibrated.

**Thresholds.**
- *Word quadgram, letter count:* as `period_corpora null-family`. Pooled per-start z of fresh keyless ciphers on a random 36% of the texts (word) and 9% (letters); threshold = the largest, over targets, of the Gaussian-tail and exponential-tail z at which the expected number of null exceedances over all the family's starts is α for the group.
- *Restart per page:* the same fit on the word null, over the number of qualifying pages; floor 4.0.
- *Line-initial:* 20 keyless ciphers per text and target on every `Index:` work; exponential tail of the per-scan maxima above their 99th percentile, over the number of line scans. (The line family is small, and a few list-like streams put lumps in the pooled per-start histogram.)
- *Alphabet walk:* exponential tail of per-scan maxima above the 95th percentile, over the number of alphabet-walk scans; floor 7.0.
- *Refinement gain:* the higher of `drift_refine`'s frozen tail model and the same model fitted to the dump's own null gains, for the number of candidates refined.

**Controls.**
1. *Real key.* B2 scored against every dump text that holds the Declaration's opening phrase, with each copy's numbering aligned to Beale's (`data/derived/doi_beale.json`).
2. *Planted word keys.* Hosts drawn at random from the scan set in four size bins (under 3,000 words; 3,000-20,000; 20,000-200,000; more), about 120, 120, 120 and 40 per target. Per host and target: a B3-, B1- or B1-part-2-shaped message keyed on the host from a random word. Cells: plaintext prose or a name list (`b3_fabrication_model.names_list`); Beale's slips at 0 or 0.062 per 10-word interval (`drift_refine.slipped_numbering`); edition drift none, 0.033 or 0.048 events per 10 words (M8.25's rates for all keyed pairs and for 1750-1799 editions), with M8.25's size mix and 0.15% of words given another initial. Drift is simulated: the key is numbered on a copy of the host with words inserted and removed at that rate, and the host itself is scanned. Found = the best start within ±12 words of the true one has z at or above the word threshold, or is among the text's top 3 starts with a refinement gain at or above the gain threshold (texts of at least 20,000 words; B3 and B1 part 2 only). The whole of B1 is scanned under one hyphen convention only, as `score_body` does. Power is weighted by each bin's share of stratum A's words.
3. *Planted letter, line and page keys.* Letter-count keys with the count slipping 0, 1 or 2 times per 1,000 letters; line-initial keys with 0, 10 or 20% of the numbers replaced at random; word counts from the top of a page of at least 975 words, with Beale's slips at 0 or 0.062.

## Inventory

Works of at least 975 words (a namespace-0 root counts once; an index counts once):

| Kind | Tier | Works | Words | Works not in the Gutenberg scan | Their words |
|---|---|---|---|---|---|
| (a) namespace-0 works | to 1822 | 664 | 25,302,826 | 589 | 19,572,943 |
| (a) namespace-0 works | 1823-1885 | 1,300 | 65,367,276 | 977 | 40,043,615 |
| (a) namespace-0 works | undated | 6,643 | 65,101,786 | 6,339 | 49,746,088 |
| (a) namespace-0 works | after 1885 (not scanned) | 8,511 | 184,930,137 | 7,324 | 118,117,802 |
| (b) `Index:` works | to 1822 | 2,408 | 36,977,317 | 2,150 | 29,401,249 |
| (b) `Index:` works | 1823-1885 | 4,507 | 170,521,037 | 3,567 | 123,175,211 |
| (b) `Index:` works | undated | 1,248 | 15,597,373 | 1,115 | 11,822,488 |
| (b) `Index:` works | after 1885 (not scanned) | 13,006 | 477,802,328 | 9,753 | 327,322,078 |

- **Scanned tiers together:** 16,770 works, 378.9 million words; **14,737 works (273.8 million words) have no title match in the Gutenberg scan.**
- **"Not in the Gutenberg scan" is a title match only.** A work's title (the root page's title, or the index's `Title` field) is put in lower case without accents, punctuation, a leading article, a trailing parenthesis or a volume number, and compared, whole and cut at the first colon or semicolon, with the titles of the 75,520 books in `data/derived/gutenberg_scan/results.jsonl` treated the same way. Short generic titles ("Poems") match too easily and variant titles do not match, so the count is rough in both directions.

Texts scanned (43,228; a joined work repeats the words of its pages):

| Tier | (a) pages | Words | (a) joined works | Words | (b) `Index:` works | Words | Pages | Lines |
|---|---|---|---|---|---|---|---|---|
| to 1822 | 2,632 | 24,845,052 | 145 | 21,998,122 | 2,408 | 36,977,317 | 172,106 | 1,712,168 |
| 1823-1885 | 14,103 | 57,179,492 | 490 | 59,092,237 | 4,507 | 170,521,037 | 541,848 | 5,679,744 |
| undated | 13,654 | 61,636,178 | 4,041 | 51,305,234 | 1,248 | 15,597,373 | 56,872 | 619,190 |

- 366,756,449 distinct words (499,152,042 summed over texts); 3,802 texts have at least 20,000 words and are refined.
- **Printed lines.** Wikisource does not always keep them: in 6,455 of the 10,871 `Index:` works of the scanned tiers the median line has at most 14 words (print-like); in the rest a "line" is a paragraph. The line rule is scanned on all of them and reads as a paragraph-initial rule on the second kind. Only 2,458 text-target pairs have enough lines to key a target (975 for B3, 2,906 for B1 part 2).
- **Pages.** 30,476 restart-per-page hypotheses (pages with enough words or lines, both hyphen conventions).

## Control 1: B2 against the copies of the Declaration

45 texts hold the opening phrase; 24 hold the whole text (at least 60% of Beale's 1,312 numbered words align). Threshold 7.544 (below).

| Copy | Tier | Words | z, hyphenated = 2 | z, hyphenated = 1 | Refinement gain | Beale's words matched (of 1,312) | Offset changes | Net offset at the end | B2 letters as under Beale's numbering |
|---|---|---|---|---|---|---|---|---|---|
| I:Beale Papers.djvu | 1823-1885 | 9,081 | 9.98 | 5.30 | 3.08 | 1,310 | 5 | 12 | 0.814 |
| P:New York Constitution of 1777 | to 1822 | 8,511 | 9.71 | 4.39 | 2.62 | 1,284 | 10 | 11 | 0.826 |
| I:Constitution of the United States, 2009.djvu | after 1885 | 9,693 | 9.13 | 4.71 | 2.57 | 1,286 | 8 | 11 | 0.843 |
| I:Yale Dunlap Broadside.jpg | to 1822 | 1,359 | 9.09 | 5.10 | 2.84 | 1,287 | 10 | 11 | 0.828 |
| I:The-Presidents-Advisory-1776-Commission-Final-Report.pdf | after 1885 | 20,972 | 9.09 | 4.70 | 2.17 | 1,291 | 10 | 9 | 0.824 |
| I:United States Declaration of Independence.jpg | to 1822 | 1,453 | 9.01 | 4.59 | 3.10 | 1,282 | 10 | 9 | 0.826 |
| I:The Federal and state constitutions vol1.djvu | after 1885 | 57,267 | 8.55 | 3.86 | 2.32 | 899 | 7 | -205 | 0.837 |
| P:Collier's New Encyclopedia (1921)/Declaration of Independence | after 1885 | 1,606 | 8.38 | 4.76 | 3.89 | 1,292 | 7 | 14 | 0.801 |
| I:The New International Encyclopædia 1st ed. v. 06.djvu | after 1885 | 89,746 | 8.09 | 4.88 | 3.27 | 1,298 | 7 | 14 | 0.799 |
| I:1862 Territory of Dakota Session Laws.pdf | 1823-1885 | 198,764 | 8.08 | 4.69 | 3.54 | 1,290 | 5 | 12 | 0.799 |
| I:Debates in the Several State Conventions, v1.djvu | after 1885 | 231,748 | 8.03 | 3.97 | 2.10 | 1,292 | 7 | 12 | 0.843 |
| W:The Encyclopedia Americana (1920) | after 1885 | 1,344,533 | 7.58 | 4.63 | 2.95 | 1,298 | 6 | 13 | 0.799 |
| I:The American Cyclopædia (1879) Volume XVI.djvu | 1823-1885 | 86,181 | 7.49 | 4.66 | 2.97 | 1,298 | 4 | 13 | 0.799 |
| I:United States Statutes at Large Volume 1.djvu | 1823-1885 | 451,864 | 7.49 | 4.18 | 3.48 | 1,289 | 7 | 12 | 0.799 |
| W:Collier's New Encyclopedia (1921) | after 1885 | 229,581 | 6.88 | 3.99 | 2.81 | 1,292 | 7 | 14 | 0.801 |
| P:The Encyclopedia Americana (1920)/Declaration of Independence | after 1885 | 2,752 | 6.64 | 4.10 | 2.58 | 1,298 | 6 | 13 | 0.799 |
| I:History of the United States of America, Spencer, v1.djvu | 1823-1885 | 265,083 | 4.74 | 4.77 | 0.97 | 1,282 | 13 | 8 | 0.347 |
| W:History of the Rise, Progress, and Termination of the American Revolution | to 1822 | 286,039 | 4.38 | 4.45 | 0.27 | 1,275 | 9 | 10 | 0.343 |
| I:Russell broadside of Declaration of Independence, 1776.jpg | to 1822 | 1,464 | 4.24 | 4.37 | 2.68 | 1,258 | 11 | -2 | 0.552 |
| P:History of the Rise, Progress, and Termination … (the page with the Declaration) | to 1822 | 15,354 | 4.18 | 3.62 | 6.58 | 1,275 | 9 | 10 | 0.343 |
| P:Draft of the Declaration of Independence | to 1822 | 1,734 | 3.75 | 3.34 | 2.04 | 897 | 35 | 347 | 0.396 |
| I:Declaration of Independence - John Holt Broadside.jpg | to 1822 | 1,321 | 2.98 | 2.74 | 1.38 | 1,275 | 14 | 11 | 0.422 |
| P:"Original Rough Draught" of the Declaration of Independence | to 1822 | 1,645 | 2.97 | 2.90 | 0.71 | 843 | 53 | 339 | 0.155 |
| I:Stenotypy; or, Shorthand by the typewriter | after 1885 | 16,318 | 2.56 | 2.47 | 3.27 | 1,277 | 14 | 8 | 0.363 |

- **B2 is recovered by z from 12 of the 24 whole copies** (14 at the Gutenberg scan's z ≥ 7.0), and from one partial copy (a reading of the Declaration inside a 1957 Senate speech, z 9.58). It is **not** recovered from every copy, which the brief asked for.
- **Even the pamphlet's own printing gives only z 9.98.** Beale's numbering has five places where it leaves the printed word count (the "offset changes" column), so 81% of B2's numbers fall on the intended letter. On the exact Beale numbering the same statistic gives 13.55 (`results/period_corpora.md`).
- **The copies that fail differ early.** The two histories, the Russell and Holt broadsides and the shorthand manual part from Beale's count within the first lines, so only 34-55% of the letters agree; the two drafts are a different text. The refinement recovers one of them (gain 6.58 on the page of Warren's *History*, a text of 15,354 words, below the 20,000 words at which the scan applies the gain rule).
- **Reading.** A real key numbered by Beale sits at z 7.5-10 in a faithful copy and at noise in a copy of another edition. This is the same picture as M8.25's power table, seen on the one key we have.

## Pre-registration (frozen 2026-12-06 01:12:22; `data/derived/wikisource_scan/frozen.json`)

**Family sizes, stratum A** (the whole scan set's sizes times stratum A's share in the null sample): 2,526,895,788 word starts; 158,099 alphabet-walk scans; 4,279,262,233 letter starts; 2,453 line scans (6,930,058 line starts); 30,476 page hypotheses; 44,769 refinement candidates.

**Null.** 16,658 texts sampled, 16,538 of them in stratum A. Word null: 141 to 325 million starts per target shape, largest null z 5.75 over 68,652 scans (27.5 before the stream check). Letter null: 173 and 166 million starts, largest 5.57. Line null: 49,120 scan maxima, largest 7.18. Alphabet-walk null: 7,010 scan maxima, largest 6.40. Refinement null: 6,622 and 7,799 candidates, largest gain 1.99 and 1.64.

| Group | Threshold | How it compares |
|---|---|---|
| Word quadgram z | **7.544** | Per shape, Gaussian / exponential tail: B3 6.68 / 7.22; B1 6.75 / 7.22; B1 within the key 6.67 / 7.11; B1 part 2 6.96 / 7.54. The Gutenberg scan uses 7.0. |
| Alphabet-walk z | **9.048** | Floor 7.0; the tail fit rests on 7,010 maxima. The Gutenberg scan uses 7.0. |
| Letter-count z | **7.492** | B3 6.69 / 7.34; B1 part 2 6.91 / 7.49. The letter scan uses 7.0. |
| Line-initial z | **7.549** | Period corpora used 4.0 to 6.5 for much smaller families. |
| Restart per page z | **5.253** | B3 5.05, B1 part 2 5.25. |
| Refinement gain | **B3 3.538; B1 part 2 3.399** | `drift_refine` model 3.54 and 3.40; the dump's own null 3.46 and 3.39. The Gutenberg every-book pass used 3.71 and 3.59. |

A candidate at or above its threshold is recorded with its decode and goes through `results/acceptance_rule.md` (tags, A2 held-out halves first). It is not a find until A2-A7 pass. Candidates within 1.0 of a threshold are logged too.

**Power of the word scan in stratum A** (found / trials by host size; power weighted by the bins' words, 7% / 25% / 45% / 23%; pooled interval is Wilson 95% over all trials):

| Target | Plaintext / Beale slips / edition drift | < 3,000 words | 3,000-20,000 | 20,000-200,000 | ≥ 200,000 | Power, word-weighted | Pooled over texts | Band |
|---|---|---|---|---|---|---|---|---|
| B3 | prose / 0 / none | 103/103 | 122/122 | 119/120 | 36/36 | **0.996** | 0.997 (0.985-1.0) | closed |
| B3 | prose / 0 / 0.033 | 56/103 | 72/122 | 102/120 | 27/36 | 0.740 | 0.675 (0.626-0.720) | evidence against |
| B3 | prose / 0 / 0.048 | 47/103 | 59/122 | 84/120 | 24/36 | 0.621 | 0.562 (0.511-0.611) | evidence against |
| B3 | prose / 0.062 / none | 35/103 | 44/122 | 93/120 | 28/36 | 0.641 | 0.525 (0.475-0.575) | evidence against |
| B3 | prose / 0.062 / 0.033 | 21/103 | 31/122 | 75/120 | 18/36 | 0.473 | 0.381 (0.333-0.430) | too weak to decide |
| B3 | prose / 0.062 / 0.048 | 18/103 | 21/122 | 62/120 | 20/36 | 0.415 | 0.318 (0.273-0.366) | too weak to decide |
| B3 | names / 0.062 / none | 24/103 | 27/122 | 69/120 | 20/36 | 0.457 | 0.367 (0.321-0.417) | too weak to decide |
| B3 | **names / 0.062 / 0.033** (headline) | 16/103 | 13/122 | 51/120 | 9/36 | **0.285** | 0.234 (0.194-0.279) | too weak to decide |
| B3 | names / 0.062 / 0.048 | 7/103 | 11/122 | 37/120 | 10/36 | 0.229 | 0.171 (0.136-0.212) | too weak to decide |
| B1 | prose / 0 / none | n/a | 79/113 | 87/120 | 26/36 | **0.717** | 0.714 (0.657-0.764) | evidence against |
| B1 | prose / 0 / 0.033 | n/a | 30/113 | 23/120 | 11/36 | 0.240 | 0.238 (0.191-0.292) | too weak to decide |
| B1 | prose / 0 / 0.048 | n/a | 13/113 | 22/120 | 6/36 | 0.161 | 0.152 (0.114-0.200) | too weak to decide |
| B1 | prose / 0.062 / none | n/a | 13/113 | 19/120 | 3/36 | 0.128 | 0.130 (0.095-0.176) | too weak to decide |
| B1 | **prose / 0.062 / 0.033** (headline) | n/a | 4/113 | 4/120 | 2/36 | **0.039** | 0.037 (0.020-0.067) | too weak to decide |
| B1 | prose / 0.062 / 0.048 | n/a | 4/113 | 8/120 | 1/36 | 0.049 | 0.048 (0.028-0.081) | too weak to decide |
| B1 | names / 0.062 / none | n/a | 4/113 | 2/120 | 2/36 | 0.031 | 0.030 (0.015-0.058) | too weak to decide |
| B1 | names / 0.062 / 0.033 | n/a | 2/113 | 0/120 | 1/36 | 0.012 | 0.011 (0.004-0.032) | too weak to decide |
| B1 | names / 0.062 / 0.048 | n/a | 1/113 | 1/120 | 1/36 | 0.013 | 0.011 (0.004-0.032) | too weak to decide |
| B1 part 2 | prose / 0 / none | n/a | 114/114 | 120/120 | 36/36 | **1.000** | 1.0 (0.986-1.0) | closed |
| B1 part 2 | prose / 0 / 0.033 | n/a | 27/114 | 53/120 | 15/36 | 0.380 | 0.352 (0.297-0.411) | too weak to decide |
| B1 part 2 | prose / 0 / 0.048 | n/a | 20/114 | 63/120 | 12/36 | 0.383 | 0.352 (0.297-0.411) | too weak to decide |
| B1 part 2 | prose / 0.062 / none | n/a | 10/114 | 33/120 | 12/36 | 0.239 | 0.204 (0.160-0.256) | too weak to decide |
| B1 part 2 | **prose / 0.062 / 0.033** (headline) | n/a | 3/114 | 14/120 | 2/36 | **0.077** | 0.070 (0.046-0.107) | too weak to decide |
| B1 part 2 | prose / 0.062 / 0.048 | n/a | 2/114 | 18/120 | 2/36 | 0.091 | 0.081 (0.054-0.120) | too weak to decide |
| B1 part 2 | names / 0.062 / none | n/a | 4/114 | 14/120 | 2/36 | 0.079 | 0.074 (0.048-0.112) | too weak to decide |
| B1 part 2 | names / 0.062 / 0.033 | n/a | 1/114 | 1/120 | 0/36 | 0.006 | 0.007 (0.002-0.027) | too weak to decide |
| B1 part 2 | names / 0.062 / 0.048 | n/a | 1/114 | 3/120 | 0/36 | 0.014 | 0.015 (0.006-0.037) | too weak to decide |

- The **headline cell** for each cipher was fixed in the code before the controls were scored: Beale's slip rate and drift at M8.25's all-keyed rate, a name list for B3 (the pamphlet says B3 holds names) and prose for B1 and B1 part 2.
- B1 whole loses 28% of clean keys because `score_body` scans it under one hyphen convention only, and half the plants were numbered under the other.
- 18 control trials on hosts that fall in stratum B were left out.

**Power of the other rules** (Wilson 95%):

| Rule | Shape | Condition | Found / trials | Power | Band |
|---|---|---|---|---|---|
| Letter count | B3 | exact count | 63/63 | 1.00 (0.94-1.00) | closed |
| Letter count | B3 | 1 slip per 1,000 letters | 54/63 | 0.86 (0.75-0.92) | closed |
| Letter count | B3 | 2 per 1,000 | 44/63 | 0.70 (0.58-0.80) | evidence against |
| Letter count | B1 part 2 | exact count | 63/63 | 1.00 (0.94-1.00) | closed |
| Letter count | B1 part 2 | 1 per 1,000 | 41/63 | 0.65 (0.53-0.76) | evidence against |
| Letter count | B1 part 2 | 2 per 1,000 | 32/63 | 0.51 (0.39-0.63) | evidence against |
| Line-initial, continuous | B3 | 0 / 10% / 20% of numbers replaced | 67/69, 64/69, 57/69 | 0.97, 0.93, 0.83 | closed |
| Line-initial, continuous | B1 part 2 | 0 / 10% / 20% replaced | 69/69, 67/69, 59/69 | 1.00, 0.97, 0.86 | closed |
| Word count from the top of a page | B3 | no slips | 56/57 | 0.98 (0.91-1.00) | closed |
| Word count from the top of a page | B3 | Beale's slips, 0.062 | 22/56 | 0.39 (0.28-0.52) | too weak to decide |

Not measured: a planted alphabet walk (the fabrication detector has a threshold here but no control, so its null is not a closure); a B1-part-2-shaped page key (2,906 words on one page is rare); a line count restarting per page (a page with 975 lines is rarer still).

## Result

The real pass ran from 01:15 to 04:29 on 2026-12-06 (two processes), the tier dated to 1822 first. All 43,228 texts were scanned; none failed.

**Coverage as scanned.**

| Tier | Stratum A texts | Stratum A words | Stratum B texts | Stratum B words |
|---|---|---|---|---|
| to 1822 | 5,096 | 81,095,044 | 89 | 2,725,447 |
| 1823-1885 | 18,941 | 283,104,209 | 159 | 3,688,557 |
| undated | 18,871 | 128,056,139 | 72 | 482,646 |
| **all** | **42,908** | **492,255,392** | **320** | **6,896,650** |

Words are summed over texts, so a joined work repeats its pages. Stratum A's actual family: 2,507,793,792 word starts (frozen estimate 2,526,895,788), 4,261,659,240 letter starts (4,279,262,233), 152,857 alphabet-walk scans (158,099), 44,730 refinement candidates (44,769), 6,903,170 line starts (6,930,058), and 30,604 page hypotheses (30,476; 0.4% more than frozen, which moves that threshold by less than 0.01).

**Stratum A: nothing reaches a threshold.** One value came within 1.0 of its threshold.

| Statistic | Threshold | Best B3 | Best B1 | Best B1 part 2 |
|---|---|---|---|---|
| Word quadgram z, hyphenated = 1 | 7.544 | 6.11 (*The Light of Asia*, joined work) | 6.17; within the key 6.31 (both the joined King James Bible) | 5.93 (*Alumni Oxonienses*, joined work) |
| Word quadgram z, hyphenated = 2 | 7.544 | 6.18 (*Alumni Oxonienses*) | not scanned (as `score_body`) | 5.84 (*Alumni Oxonienses*) |
| Letter-count z | 7.492 | **7.18** (*Scientific American*, joined work) | not scanned | 5.94 (*Nicene and Post-Nicene Fathers: Series II*) |
| Alphabet-walk z | 9.048 | 6.82 (*A Compendium of Irish Biography*) | part 1: 6.49 | 6.58 (*Notes upon Russia*, vol. 1) |
| Refinement gain | 3.538 / 3.399 | 2.00 (*Aunt Jo's Scrap-Bag*, vol. 1) | not refined | 1.83 (*The Life of Christopher Columbus*) |
| Line-initial z | 7.549 | 5.31 (*The Book of Scottish Song*) | not scanned | 5.00 (*The Rebellion in the Cevennes*, vol. 2) |
| Restart per page z | 5.253 | 4.10 (*Imperial Dictionary*, vol. 3) | not scanned | 3.02 (*Chicago Press and Tribune*, 20 Oct 1859) |

- Under the Gutenberg scan's own rule (z ≥ 7.0) there would be one hit, the letter-count value below; no word-scan or alphabet-walk value reaches 7.0.
- In the tier dated to 1822 alone the largest values are 5.82 (word), 5.77 (letters), 6.25 (alphabet walk), 1.98 (gain), 5.31 (lines) and 3.81 (page).

**The best candidate is an artifact.** Letter count, B3, z 7.18 at letter 22,911 of the joined *Scientific American* pages (1847 tier, 13,872 words), below the frozen 7.492.
- **Key span:** a contents list, "Issue 1, Issue 2, Issue 3, …", repeated for each volume.
- **Decode:** `isisisisseiesseisssesessiuiseseeeuseussissieieeeuseessesisuiseseseusessueisissssusiiuiissesssusuesessesseuusessssueeesus…` Its index of coincidence is 0.278; the acceptance rule's artifact tag starts at 0.12 (A4).
- **A2 held-out halves:** z 0.60 and 2.16; both must reach 3.0.
- Twenty keyless ciphers on the same letter stream reach 4.55 to 5.83.

**Stratum B (reported apart, not calibrated).**
- **Quadgram z.** Two texts reach the word threshold: the Deseret-alphabet *Book of Mormon* (16.6 to 21.5 across targets; keyless ciphers reach 31.5 there) and *Tamil Proverbs* (12.74 for B1 part 2; keyless 12.56; 56% of its initials are not Latin letters). Neither is 2.0 above its text's own keyless-cipher z, so neither is a candidate, and no stratum-B letter, line or page value is one either. The next largest is 7.51 (B1 part 2, a Bengali-English phrase book whose keyless z is 7.63).
- **Refinement gain: 31 candidates, one work.** B3's gain is 5.68 to 11.14 on 16 pages of *The Englishman's Concordance* and on the joined work, above the stratum-B rule (3.538 + 2.0). This is a Hebrew concordance: 41% of its word initials are not Latin letters, and the rest are verse snippets.
  - **Decodes are not English**, for example `nlastscasiisxsxkltakxthssosituhtatwtakit…` (gain 11.03) and `hatatonttoknooxntgogxhitthtawetothattaon…` (8.81).
  - **A4 fails:** the key span is a word list.
  - **A2 fails for all 31:** held-out halves between −2.81 and +2.35.
  - **Any B3-like number set does this there.** B3 with its numbers in random order, through the same refinement on four of these pages, gives a median gain of 7.0 to 7.3 and a maximum of 8.8 to 9.9 (20 shuffles each; `triage_shuffle_check.json`, run after the scan). Keyless synthetic ciphers reach 4.3 to 7.5 on the same pages, against at most 2.0 in stratum A.
  - No B1-part-2 gain in stratum B is above 1.45.

## Band

Acceptance rule C, from the frozen control power. Coverage: stratum A of English Wikisource as of 2026-12-01, texts of at least 975 words dated to 1885 or undated (42,908 texts; 81.1 million words dated to 1822, 283.1 million for 1823-1885, 128.1 million undated; 14,737 of the 16,770 works have no title match in the Gutenberg scan), both hyphen conventions, counts starting at any word. Not covered: stratum B (320 texts), works dated after 1885 (21,517 works, 662.7 million words, counted only), pages below proofreading level 3, texts under 975 words.

| Cipher | Key numbered exactly on the Wikisource text | Key with Beale-like slips, or numbered on another edition | Headline cell (Beale's slips and M8.25's drift) |
|---|---|---|---|
| **B3** as a word count | **closed** (power 0.996) | evidence against (0.62 to 0.74 with one of the two; prose) | **too weak to decide** (0.285, name list) |
| **B1** whole as a word count | evidence against (0.717) | too weak (0.13 to 0.24) | **too weak to decide** (0.039) |
| **B1 part 2** as a word count | **closed** (1.000) | too weak (0.24 to 0.38) | **too weak to decide** (0.077) |
| B3 as a letter count | closed (1.00; 0.86 at 1 slip per 1,000 letters) | evidence against at 2 per 1,000 (0.70) | |
| B1 part 2 as a letter count | closed (1.00) | evidence against (0.65, 0.51) | |
| B3, B1 part 2 by line initials (2,453 line scans) | closed (0.97 to 1.00) | closed up to 20% of numbers wrong (0.83, 0.86) | |
| B3 as a word count from the top of a page | closed (0.98) | too weak with Beale's slips (0.39) | |

- **Alphabet walk (construction source):** no value reaches 7.0, against a frozen 9.05. There is no planted control for it here, so this is a null without a band.
- **What this adds.** For a key counted without slips on the very text Wikisource transcribed, B3 and B1 part 2 are closed over 14,737 works the Gutenberg scan did not hold by title. For a key numbered the way Beale numbered the Declaration, on a printing that differs from the Wikisource text as editions usually do, the scan finds one key in four (B3) or fewer, and the B2 check shows the same on the one real key: half the copies of the Declaration give B2 back.

## Deviations

Design changes made before the freeze, while only nulls and controls had been run:
1. **Unknown templates keep their text** instead of being dropped (see "Cleaner"); decided on the *Beale Papers* test.
2. **Joined multi-page works** are scanned in addition to each namespace-0 page.
3. **The null was run twice.** The first run (kept in `null_v1_unfiltered/`) pooled every text and was dominated by a handful of degenerate streams. The stream check and the two strata were added, the null was rerun with per-text tails, and the check's three limits were chosen by looking at the null only. The first run used real-shaped keyless ciphers too; no real cipher was scored in either.
4. **The line threshold** comes from per-scan maxima, not from the pooled per-start fit of `null-family`.
5. **Stratum A's family sizes** are the whole scan set's sizes scaled by stratum A's share in the 36% null sample; the scan reports the actual sizes.
6. **The cleaner's rule table was extended once**, after the template tally of the first shards, and every shard was rebuilt before any null or control.

Changes after the freeze:
7. **The acceptance checks were extended** (dated 2026-12-06, after the scan): `triage` gained a keyless comparison, and order-shuffled B3 was run on four stratum-B pages to explain the gain candidates. Neither changes a threshold or which values count as candidates.
8. **Stratum B's rule proved too loose for gains.** The margin of 2.0 above the gain threshold was uncalibrated, and one concordance cleared it 31 times. The candidates were triaged as the rule requires; the margin was not changed after the fact.
9. **Stratum B is larger in the scan than in the null sample**: 0.74% of texts and 1.4% of words, against 0.7% and 0.74%.

## What would change the verdict

- A candidate above a frozen threshold that passes A2-A7.
- Real edition drift measured on Wikisource copies (a work held both here and in a period edition) in place of the simulated drift.
- A cleaner checked against more than one rendered work, or the rendered pages themselves.

## Files

- Code: `beale/m835_wikisource.py` (`selftest`, `extract`, `build`, `inventory`, `doicheck`, `null`, `null_lines`, `control`, `flag_hosts`, `freeze`, `scan`, `report`, `triage`, `results`), `beale/m835_run.sh` (two workers per stage).
- `data/derived/wikisource_scan/`: `frozen.json` (thresholds, power, rule), `inventory.json`, `inv/` (one row per text), `doicheck.json`, `null/`, `null_lines/`, `null_v1_unfiltered/`, `control/`, `control_flags.json`, `scan/` (one record per text, logged candidates), `scan_summary.json`, `triage.json`, `triage_shuffle_check.json`, `best_candidate.json`, `selftest.json`, `run.log`; `raw/` and `texts/` (rebuildable shards).
- To rebuild: `extract`, then `beale/m835_run.sh build`, `inventory`, `doicheck`, `beale/m835_run.sh null`, `null_lines`, `beale/m835_run.sh control`, `flag_hosts`, `freeze`, commit, `beale/m835_run.sh scan`, `report`, `triage`, `results`.
- `results/wikisource_scan.json`.
