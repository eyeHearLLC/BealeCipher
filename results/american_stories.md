Status: done 2026-12-06 03:55 EST. Tier A (1815–1825): B3 scanned over 10,290 articles, no candidate at the frozen threshold. Tier B (1880–1886): B3 scanned over 345,158 articles, no candidate at the frozen threshold. B1 part 2 and whole B1 could not be scanned in either tier.

# M8.34 (H250): American Stories newspaper articles as book-cipher keys

## Question

American Stories (Dell et al. 2023, CC-BY-4.0) is a second OCR of Chronicling America page scans, cut into articles by a layout model. Does any article of 1815–1825 (tier A), or of 1880–1886 (tier B), key B3 or B1 part 2 as a word-count book cipher? The test is M8.8's OCR-tolerant matcher (`results/newspapers.md`), moved from the issue to the article.

## Where it landed (tier A, 1815–1825)

- **No article keys B3.** 29,339 windows over 10,288 articles were scored against a threshold frozen beforehand (rz ≥ 6.24). The highest was rz 5.24, inside the range of the null's own maxima (4.31–5.71).
- **Band for B3: evidence against, weakly, and only for keys that sit inside one article.** Planted keys were found 62% of the time on synthetic controls and in 9 of 23 keys planted on real reprints. No title-year can be closed: the release's OCR miscounts 3.5–10% of words everywhere.
- **Coverage is thin.** The release cuts pages into text boxes of at most 1,694 words. Only 10,290 of 557,784 articles are long enough for B3, and their start words are 1.24% of the tier's 115.9 M words. A key running over a column break is not covered.
- **B1 part 2 and whole B1: too weak to decide, not scanned.** No article holds their largest number, 2,906.
- **What it adds to M8.8 is small.** 13 of the release's 30 titles are Virginia papers M8.8 already scanned from the same page images. The 17 new titles (Maine, Delaware, Rhode Island, Illinois, Massachusetts, present-day West Virginia, New Jersey) bring 1,265 scannable articles. There is no St. Louis and no Washington paper.

## Where it landed (tier B, 1880–1886)

- **No article keys B3.** 1,209,741 windows over 340,099 articles were scored against a threshold frozen beforehand (rz ≥ 7.81). The highest was rz 5.62, where the null's own maximum on two-fifths as many candidates was 5.55.
- **Band for B3: too weak to decide for most of the tier.** A family of 1.2 million windows needs a high threshold, and at 7% word-count error only 30% of planted keys clear it (6 of 60 planted on real reprints). 249 title-years (65,096 articles) reach "evidence against"; 1,775 title-years (280,062 articles) do not. Nothing is closed.
- **Coverage:** 630 titles in 48 states and territories, 20.3 M articles, 3.35 billion words; the 345,158 articles long enough for B3 hold 11.9% of the words. 5,059 articles were set aside before the threshold was fitted (5,058 list-like by their text, 1 that answers any cipher).
- **B1 part 2 and whole B1: too weak to decide, not scanned.** No article reaches 2,906 words.
- **For Virginia it re-reads M8.8's 1880s pages with a worse OCR.** The *Staunton Vindicator*, closed by M8.8, is only "evidence against" or weaker here. There is still no Lynchburg paper.

## Step 0: what tier A holds (inventory only, no scoring)

All 11 archives (`faro_1815.tar.gz` … `faro_1825.tar.gz`) were read as streams. Every one of the 28,284 member files parsed: no duplicates, no unreadable files, no mismatch between a file's name and its own metadata.

**Totals.** 28,284 page scans (28,266 with at least one article), **30 titles in 8 states**, **557,784 articles**, **115,891,764 words** (m6 v3 tokens, hyphenated words split, line-end hyphens joined).

**The release does hold Virginia titles.** `results/newspapers.md` said the release holds none of M8.8's 20 Virginia titles. That was read from the article-level preview of an earlier version. The archives fetched for this workstream (revision `77e27fa`, which the dataset card says was extended on 2025-03-25) hold **13 of the 20**, and they are 68% of the words. For the Lynchburg *Virginian* the release has 1,358 scans, the same count as M8.8's 1,358 pages. Absent: *Herald of the Valley* (sn83026162), *Fincastle Mirror* (sn86071587), *Intelligencer & Petersburg Commercial Advertiser* (sn84024505), *Winchester Republican* (sn84024627), *Harpers-Ferry Free Press* (sn84037834), *The Alexandrian* (sn84038753), *Norfolk Gazette and Publick Ledger* (sn85025815).

**It holds no St. Louis and no Washington paper.** The 17 titles outside M8.8's list come from Maine, Delaware, Rhode Island, Illinois, Massachusetts, West Virginia (then Virginia) and New Jersey: 10,439 scans, 175,922 articles, 36,773,642 words.

| State | Titles | Scans | Articles | Words | Articles ≥ 975 words | Windows |
|---|---|---|---|---|---|---|
| Virginia | 13 | 17,827 | 381,862 | 79,118,122 | 9,025 | 26,965 |
| Maine | 2 | 2,052 | 42,469 | 7,926,061 | 393 | 886 |
| Delaware (2 of the 6 titles have a blank state field) | 6 | 2,279 | 39,532 | 8,700,548 | 446 | 784 |
| Rhode Island | 1 | 2,121 | 32,999 | 6,536,729 | 63 | 147 |
| Illinois | 1 | 1,139 | 18,066 | 4,462,400 | 77 | 96 |
| Massachusetts | 4 | 1,007 | 20,854 | 4,164,586 | 174 | 276 |
| West Virginia | 2 | 1,333 | 14,022 | 3,167,075 | 107 | 181 |
| New Jersey | 1 | 508 | 7,980 | 1,816,243 | 5 | 10 |
| **Total** | **30** | **28,266** | **557,784** | **115,891,764** | **10,290** | **29,345** |

| Year | Titles | Scans | Articles | Words | Articles ≥ 975 words | Windows | Words outside M8.8's titles |
|---|---|---|---|---|---|---|---|
| 1815 | 8 | 2,187 | 40,196 | 8,187,187 | 624 | 1,461 | 1,471,990 |
| 1816 | 6 | 2,512 | 52,956 | 9,711,275 | 572 | 1,663 | 1,464,735 |
| 1817 | 7 | 1,805 | 40,032 | 7,287,823 | 474 | 1,444 | 1,595,005 |
| 1818 | 8 | 2,245 | 52,306 | 9,472,437 | 712 | 2,722 | 2,130,828 |
| 1819 | 9 | 2,331 | 52,030 | 9,770,946 | 558 | 1,887 | 2,600,442 |
| 1820 | 7 | 2,142 | 42,899 | 9,301,518 | 658 | 2,268 | 2,938,061 |
| 1821 | 10 | 2,443 | 46,857 | 10,016,765 | 1,008 | 2,832 | 3,015,104 |
| 1822 | 14 | 2,780 | 50,090 | 10,287,029 | 720 | 1,823 | 4,508,620 |
| 1823 | 13 | 3,017 | 57,288 | 12,468,706 | 968 | 2,612 | 5,360,365 |
| 1824 | 16 | 3,566 | 65,012 | 15,804,006 | 2,393 | 5,762 | 6,174,109 |
| 1825 | 15 | 3,238 | 58,118 | 13,584,072 | 1,603 | 4,871 | 5,514,383 |

| Title (LCCN) | State | Years held | Scans | Articles | Words | Articles ≥ 975 words | In M8.8 |
|---|---|---|---|---|---|---|---|
| Richmond Enquirer (sn84024735) | Virginia | 1815–1825 | 3,717 | 95,004 | 27,522,190 | 6,371 | yes |
| Alexandria Gazette & Daily Advertiser (sn83026170) | Virginia | 1817–1822 | 5,095 | 111,146 | 17,039,202 | 7 | yes |
| Alexandria Gazette, Commercial and Political (sn84024014) | Virginia | 1815–1817 | 2,529 | 50,439 | 6,897,495 | 2 | yes |
| The Virginian, Lynchburg (sn85027015) | Virginia | 1822–1825 | 1,358 | 29,773 | 6,497,941 | 186 | yes |
| Alexandria Gazette & Advertiser (sn85025001) | Virginia | 1822–1824 | 1,448 | 27,070 | 4,982,915 | 5 | yes |
| Constitutional Whig, Richmond (sn83045110) | Virginia | 1824–1825 | 635 | 11,917 | 4,168,004 | 1,578 | yes |
| Virginia Argus, Richmond (sn84024710) | Virginia | 1815–1816 | 717 | 12,646 | 3,586,785 | 562 | yes |
| The Alexandria Herald (sn84024513) | Virginia | 1816–1825 (9 years) | 924 | 15,000 | 2,592,870 | 1 | yes |
| Phenix Gazette, Alexandria (sn85025006) | Virginia | 1825 | 626 | 13,611 | 2,517,886 | 48 | yes |
| The Enquirer, Richmond (sn84024736) | Virginia | 1815 | 286 | 5,927 | 1,501,134 | 183 | yes |
| Winchester Gazette (sn84025997) | Virginia | 1815–1824 (7 years) | 330 | 6,798 | 1,259,363 | 50 | yes |
| The Alexandria Gazette (sn86071520) | Virginia | 1822 | 120 | 1,842 | 369,829 | 1 | yes |
| The Central Gazette, Charlottesville (sn85025230) | Virginia | 1824–1825 | 42 | 689 | 182,508 | 31 | yes |
| The Rhode-Island Republican, Newport (sn83025561) | Rhode Island | 1815–1825 | 2,121 | 32,999 | 6,536,729 | 63 | no |
| American Watchman and Delaware Advertiser, Wilmington (sn82014894) | Delaware | 1822–1825 | 1,578 | 27,175 | 5,696,173 | 301 | no |
| The Portland Gazette (sn83016083) | Maine | 1818–1824 | 1,411 | 28,140 | 5,457,484 | 329 | no |
| Edwardsville Spectator (sn82015374) | Illinois | 1819–1825 | 1,139 | 18,066 | 4,462,400 | 77 | no |
| Portland Gazette and Maine Advertiser (sn83016082) | Maine | 1815–1818 | 641 | 14,329 | 2,468,577 | 64 | no |
| Martinsburgh Gazette (sn84038455) | West Virginia | 1815–1825 (6 years) | 689 | 10,613 | 2,298,522 | 107 | no |
| Elizabeth-Town Gazette (sn85025061) | New Jersey | 1818–1821 | 508 | 7,980 | 1,816,243 | 5 | no |
| Massachusetts Spy and Worcester Advertiser (sn83021202) | Massachusetts | 1823–1825 | 375 | 9,169 | 1,777,850 | 89 | no |
| The Massachusetts Spy, Worcester (sn83021201) | Massachusetts | 1821–1823 | 480 | 8,441 | 1,707,483 | 44 | no |
| The Wilmingtonian, and Delaware Register (sn88053080) | Delaware (field blank) | 1824–1825 | 277 | 4,782 | 1,281,737 | 62 | no |
| The Ladies' Garland, Harpers-Ferry (sn85059803) | West Virginia | 1824–1825 | 644 | 3,409 | 868,553 | 0 | no |
| The Wilmingtonian (sn88053079) | Delaware | 1823–1824 | 144 | 2,333 | 673,111 | 59 | no |
| Delaware Gazette and Peninsula Advertiser (sn82014384) | Delaware | 1817–1818 | 180 | 3,369 | 628,256 | 4 | no |
| The Massachusetts Spy, and Worcester County Advertiser (sn83021206) | Massachusetts | 1825 | 108 | 2,412 | 513,923 | 28 | no |
| American Watchman, Wilmington (sn82014895) | Delaware | 1822 | 72 | 1,395 | 287,115 | 9 | no |
| Thomas's Massachusetts Spy, or, Worcester Gazette (sn83021200) | Massachusetts | 1821 | 44 | 832 | 165,330 | 13 | no |
| The Wilmingtonian, and Delaware Advertiser (sn85042523) | Delaware (field blank) | 1825 | 28 | 478 | 134,156 | 11 | no |

**An "article" here is one text box, and it is short.** The median article has 116 words, the 99th percentile 1,073, the longest 1,694. A long piece such as a president's message is cut at every column and page.

- **B3** (618 numbers, largest 975) needs an article of at least 975 words: **10,290 articles** qualify (1.8% of the articles, 9.9% of the words). Their possible start words number 1,440,840, which is **1.24% of the words in the tier**.
- **B1 part 2 and whole B1** (largest number 2,906 under both `B1[206:]` and `B1[207:]`) need 2,906 words: **no article qualifies.** The family is empty.
- 62% of the articles long enough for B3 are in one paper, the *Richmond Enquirer* (6,371), and another 15% in the *Constitutional Whig* (1,578). The Lynchburg *Virginian* has 186. The 17 titles outside M8.8's list have 1,265 between them.

## Design

- **Unit.** The article: headline, byline and body in that order, with a word hyphenated across a line break joined. Words are never counted across articles, because the order of articles on a page is the layout model's, not a reading order.
- **Word count.** m6 v3 tokens with hyphenated words split (Beale's numbering of the Declaration, as M8.8). Digit runs are not words.
- **Family.** Every start word of every article long enough to hold the target's largest number, in strided windows of 60 starts. In each window the best exact-count start is refined by M8.8's matcher (`newspapers.ocr_refine_batch`, parameters unchanged: offsets ±60, step cost 8, marker-slip cost 30, five chains). K is the number of windows.
- **Statistic.** M8.8 standardized inside one issue of about 20,000 words. An article gives 1 to 12 windows, so both steps are adapted:
  - **z_ref**: the penalized refined score per quadgram, standardized by the mean and sd of the target's exact-count sliding score over the article read as a ring. That gives as many reference starts as the article has words, instead of as few as one.
  - **rz**: z_ref standardized by the median and MAD of all candidates of the same cipher in the same **group**. A group is a title-year with at least 500 windows; smaller title-years are pooled by year, and years still under 500 windows are pooled over the tier. Groups are fixed from the inventory. Tier A has 18 groups: 14 title-years (the *Richmond Enquirer* 1816–1825, the *Constitutional Whig* 1824–1825, the *Virginia Argus* 1815–1816), the year pools of 1815, 1824 and 1825, and one tier pool of 45 small title-years.
- **Null.** Synthetic B3-shaped ciphers (B3's length and number distribution, English plaintext, keyed to a book with Beale-style slips: `newspapers_scan.synth_cipher`) scanned over the real articles: per replicate, one fresh cipher per group over **every** eligible article of the group, 10 replicates. rz is computed inside each replicate and group, exactly as in the real scan.
- **Cipher-indifferent articles.** An article whose null rz reaches 4.0 under at least 3 of the 10 unrelated synthetic ciphers responds to any cipher, so it cannot identify one. Such articles are set aside before the threshold is fitted, are scanned but reported apart, and cannot count as a hit. With 10 replicates, chance alone would flag about 0.003 articles.
- **Threshold.** Family-wise α = 0.01 over K = all windows of all targets. The threshold is the largest of three: (a) M8.8's rule, a generalized Pareto tail fitted above the null's 99th percentile, at its bootstrap upper 95% (400 resamples); (b) the largest null rz; (c) the 99th percentile of a Gumbel law fitted to the 10 replicates' maxima. Each replicate is one whole scan, so (c) estimates the family-wise level directly and guards against a far tail heavier than the fitted one.
- **OCR error.** `newspapers_ocr`'s reprint finder and word aligner, unchanged, against the M8.8 reference texts, article by article.
- **Controls.** Natural: a B3-shaped cipher numbered (with Beale-style slips) on the clean text of a reprint, scanned against the article that printed it. Synthetic, per title-year: a clean book slice as long as a real eligible article of that title-year, numbered from a random start word, re-noised at the title-year's measured rates and event mix, scanned as an article. A control is found when a candidate whose decode is at least 25% plaintext reaches the threshold. A control's rz uses the null's median and MAD for its group (the mean over the 10 replicate ciphers).
- **Bands.** Acceptance rule C plus M8.8's rule. Per title-year: **closed** needs power ≥ 0.80 and a measured r_total ≤ 1.25% from the title's own reprints; **evidence against** is power ≥ 0.50; **too weak to decide** is power < 0.50, or no rate from the title's own reprints.

## OCR error (measured before any scoring)

817 reprint segments were found and aligned (Monroe's messages and papers 529, J. Q. Adams's messages 100, Madison's 91, inaugurals 40, the Declaration 35, the Constitution 21, and one false match to a Hayes message); 414,190 reference words sit in windows where printing and reference are the same text.

**The release's OCR of these years is no better than Chronicling America's own, and for several shared titles it is worse.** Pooled over the tier there are 6.7 word-count events per 100 true words, and 77% of words come out exactly right. *Phenix Gazette*: 5.1% here against 2.1% in M8.8. *Richmond Enquirer*: 7.0% against 3.5–4.8% in most years. Lynchburg *Virginian*: 7.0% against 5.8–7.1%.

| Year | Aligned words | Splits | Merges | Drops | Inserts | Words in runs | r_total | g (wrong initial) | Words exactly right |
|---|---|---|---|---|---|---|---|---|---|
| 1815 | 25,033 | 4.3% | 2.9% | 0.0% | 0.2% | 0.1% | **7.5%** | 4.7% | 73% |
| 1816 | 14,225 | 3.7% | 3.1% | 0.1% | 0.1% | 0.1% | **7.1%** | 4.0% | 76% |
| 1817 | 27,956 | 3.7% | 3.2% | 0.1% | 0.2% | 0.3% | **7.6%** | 4.2% | 74% |
| 1818 | 28,092 | 3.5% | 2.6% | 0.0% | 0.1% | 0.1% | **6.3%** | 4.7% | 74% |
| 1819 | 21,965 | 3.2% | 2.5% | 0.1% | 0.0% | 0.1% | **5.9%** | 3.2% | 80% |
| 1820 | 21,102 | 3.1% | 2.3% | 0.0% | 0.2% | 0.5% | **6.2%** | 2.2% | 82% |
| 1821 | 45,384 | 2.9% | 3.2% | 0.2% | 0.1% | 0.4% | **6.7%** | 3.4% | 77% |
| 1822 | 42,420 | 3.2% | 2.8% | 0.1% | 0.2% | 0.1% | **6.3%** | 3.6% | 79% |
| 1823 | 59,108 | 4.1% | 2.5% | 0.1% | 0.4% | 0.4% | **7.5%** | 3.8% | 77% |
| 1824 | 66,202 | 3.4% | 2.7% | 0.1% | 0.1% | 0.1% | **6.5%** | 3.5% | 79% |
| 1825 | 62,703 | 3.2% | 2.8% | 0.1% | 0.1% | 0.2% | **6.5%** | 3.2% | 78% |

| Title (≥ 1,000 aligned words) | State | Aligned words | r_total | g | Words exactly right |
|---|---|---|---|---|---|
| Elizabeth-Town Gazette (sn85025061) | New Jersey | 12,417 | 4.9% | 1.1% | 87% |
| Massachusetts Spy and Worcester Advertiser (sn83021202) | Massachusetts | 14,278 | 5.0% | 1.5% | 89% |
| Phenix Gazette (sn85025006) | Virginia | 11,669 | 5.1% | 1.1% | 88% |
| Edwardsville Spectator (sn82015374) | Illinois | 22,575 | 5.2% | 2.3% | 84% |
| Thomas's Massachusetts Spy (sn83021200) | Massachusetts | 3,973 | 5.3% | 7.4% | 70% |
| The Alexandria Gazette (sn86071520) | Virginia | 1,910 | 5.3% | 2.8% | 83% |
| The Massachusetts Spy (sn83021201) | Massachusetts | 8,975 | 5.4% | 1.6% | 86% |
| Winchester Gazette (sn84025997) | Virginia | 8,112 | 6.0% | 2.3% | 83% |
| Alexandria Gazette & Daily Advertiser (sn83026170) | Virginia | 24,410 | 6.2% | 2.9% | 81% |
| The Wilmingtonian, and Delaware Register (sn88053080) | Delaware | 10,635 | 6.3% | 2.9% | 80% |
| Martinsburgh Gazette (sn84038455) | West Virginia | 24,435 | 6.4% | 2.2% | 83% |
| American Watchman and Delaware Advertiser (sn82014894) | Delaware | 29,907 | 6.6% | 2.9% | 80% |
| The Enquirer, Richmond (sn84024736) | Virginia | 3,303 | 6.6% | 3.7% | 79% |
| Constitutional Whig (sn83045110) | Virginia | 10,420 | 6.6% | 3.9% | 76% |
| Richmond Enquirer (sn84024735) | Virginia | 55,084 | 7.0% | 4.7% | 74% |
| Portland Gazette and Maine Advertiser (sn83016082) | Maine | 13,165 | 7.0% | 4.0% | 77% |
| The Virginian, Lynchburg (sn85027015) | Virginia | 20,270 | 7.0% | 5.9% | 70% |
| The Wilmingtonian, and Delaware Advertiser (sn85042523) | Delaware | 5,321 | 7.4% | 1.9% | 80% |
| Virginia Argus (sn84024710) | Virginia | 6,828 | 7.4% | 3.1% | 78% |
| Alexandria Gazette & Advertiser (sn85025001) | Virginia | 17,912 | 7.5% | 3.0% | 79% |
| The Portland Gazette (sn83016083) | Maine | 30,231 | 7.6% | 2.7% | 77% |
| Alexandria Gazette, Commercial and Political (sn84024014) | Virginia | 9,249 | 7.7% | 6.7% | 69% |
| The Rhode-Island Republican (sn83025561) | Rhode Island | 51,689 | 7.8% | 6.1% | 68% |
| The Alexandria Herald (sn84024513) | Virginia | 3,102 | 7.9% | 5.6% | 74% |
| Delaware Gazette and Peninsula Advertiser (sn82014384) | Delaware | 3,492 | 8.0% | 7.9% | 66% |
| The Wilmingtonian (sn88053079) | Delaware | 5,020 | 8.1% | 2.3% | 80% |
| The Massachusetts Spy, and Worcester County Advertiser (sn83021206) | Massachusetts | 5,708 | 8.6% | 2.8% | 73% |

- **Not measured:** *The Central Gazette* (100 aligned words), *American Watchman* 1822 and *The Ladies' Garland* (no reprint found).
- **Per title-year:** 81 title-years have at least 1,000 aligned words. Their r_total runs from 3.5% (*Edwardsville Spectator*, 1821) to 10.1%. **None is at or below 1.25%**, so no title-year can be closed, whatever the power. 27 more title-years use their title's pooled rate; 5 have no rate from their own title.
- **What the errors are.** Splits and merges in about equal parts, 3.5% and 2.8% per true word; lost and extra words are rare. The model drops many line-end hyphens ("endorse / ment") and garbles the pieces, so a lexicon-based repair of line breaks and run-ons, tried on two years before the null, moved r_total only from 6.3% to 6.0% and from 7.1% to 6.8%. It was not adopted.
- **Bias.** Reprints are found through shared exact 5-word runs, so the worst-read articles are under-represented. The rates are closer to a lower bound than to a mean. M8.8's rates have the same bias.

## Pre-registration (written 2026-12-05 22:55 EST, before any real cipher was scored)

Frozen in `data/derived/american_stories/frozen_A.json` (written 22:53:51 −0500; it carries the SHA-256 of the module as it stood). The commit that holds this section and that file is the proof of order; `scan` refuses to run unless the file is committed and unchanged.

**Scope.** Tier A only. Tier B gets its own null, threshold and controls when its archives arrive.

**Targets.**
- **B3** is scanned: 10,290 articles, K = 29,345 windows.
- **B1 part 2 and whole B1 are not scanned, and are declared "too weak to decide" now.** No article reaches their largest number (2,906; the longest article has 1,694 words), so the family is empty. M8.8 had already measured B1 part 2's power on newspaper OCR at 0.00 for r ≥ 3%.

**Null.** 10 replicates × 18 groups = 180 synthetic B3-shaped ciphers over all 10,290 articles: 293,450 candidates, no real cipher involved.

**Cipher-indifferent articles: 2, both lists of names in the *Richmond Enquirer*.**
- `sn84024735_00414183979_1824022801_0393#9` (1824-02-28, page 3; 1,078 words): lists of men's names under county headings. Its null rz was 4.2–6.9 under all 10 ciphers, and it alone supplied 8 of the 12 null candidates above rz 5.
- `sn84024735_00414183931_1818060501_0037#10` (1818-06-05, page 3; 1,194 words): an alphabetical list of names (letters C–D). rz ≥ 4.0 under 3 of 10 ciphers.
- These are the artifact class of acceptance rule A4 (lists whose ordering is not prose). Their 6 windows leave the family: **K = 29,339**.

**Threshold: rz ≥ 6.24.**
- Null rz after the two articles are set aside (262,635 distinct candidates): q99 2.72, q99.9 3.72, q99.99 4.37, maximum 5.71.
- (a) GPD above q99: shape ξ = −0.15, point threshold 5.40, bootstrap upper 95% **5.77**.
- (b) Largest null rz: **5.71**.
- (c) The 10 replicates' maxima are 4.31–5.71 (mean 4.98); the Gumbel 99th percentile is **6.24**.
- The GPD fits the null up to rz 4.5 (20 candidates observed, 19.2 expected) but is too light beyond: 4 observed against 1.7 expected at 5.0, and 1 against 0.03 at 5.5. Rule (a) alone would not hold α = 0.01, so (c) sets the threshold.

**Controls at rz ≥ 6.24.**
- **Synthetic:** 3,480 keys (40 per title-year, 87 title-years), each in a clean book slice as long as a real eligible article, re-noised at the title-year's measured rates. The key was recovered (≥ 25% of letters right) in 3,196 and **found at the threshold in 2,476: power 0.71** both pooled and weighted by eligible articles. The power is conditional on one article holding the whole key.
- **Natural:** 23 articles print at least 1,025 aligned words of a reference text. A B3-shaped cipher numbered on the clean reference was **found in 15 of 23 (0.65; Wilson 95% 0.45–0.81)** and recovered in 18. At the true start the exact word count has 18% of letters right; in the 15 found, refinement brings it to 79%. These 23 are among the release's better-read articles.

| Year | Articles ≥ 975 words | Synthetic controls found | Power (weighted by articles) |
|---|---|---|---|
| 1815 | 624 | 163 of 280 | 0.63 |
| 1816 | 572 | 126 of 160 | 0.74 |
| 1817 | 474 | 93 of 160 | 0.70 |
| 1818 | 712 | 157 of 240 | 0.68 |
| 1819 | 558 | 188 of 240 | 0.78 |
| 1820 | 658 | 134 of 160 | 0.74 |
| 1821 | 1,008 | 255 of 360 | 0.76 |
| 1822 | 720 | 275 of 360 | 0.58 |
| 1823 | 968 | 319 of 480 | 0.63 |
| 1824 | 2,393 | 390 of 520 | 0.76 |
| 1825 | 1,603 | 376 of 520 | 0.70 |

Per title-year (40 keys each; * = the title's pooled rate, † = only the year's rate over other titles, counted as unmeasured):

| Title | Articles ≥ 975 words | Years: r_total / g / power |
|---|---|---|
| Richmond Enquirer (sn84024735) | 6,371 | 1815: 10.1% / 7% / 0.12; 1816: 7.3% / 2% / 0.72; 1817: 7.8% / 4% / 0.70; 1818: 6.7% / 5% / 0.68; 1819: 5.8% / 4% / 0.78; 1820: 7.0% / 3% / 0.72; 1821: 5.8% / 3% / 0.80; 1822: 6.4% / 8% / 0.50; 1823: 7.3% / 5% / 0.60; 1824: 6.6% / 7% / 0.68; 1825: 7.7% / 6% / 0.70 |
| Constitutional Whig (sn83045110) | 1,578 | 1824: 7.0% / 3% / 0.85; 1825: 6.4% / 4% / 0.68 |
| Virginia Argus (sn84024710) | 562 | 1815: 7.5% / 3% / 0.65; 1816: 7.4% / 3% / 0.75* |
| The Portland Gazette (sn83016083) | 329 | 1818: 5.6% / 4% / 0.82; 1819: 7.2% / 4% / 0.75; 1820: 7.8% / 2% / 0.80; 1821: 8.9% / 3% / 0.42; 1822: 6.8% / 2% / 0.72; 1823: 7.9% / 3% / 0.78; 1824: 7.6% / 3% / 0.70* |
| American Watchman and Delaware Advertiser (sn82014894) | 301 | 1822: 6.2% / 3% / 0.78; 1823: 6.3% / 3% / 0.82; 1824: 7.2% / 3% / 0.75; 1825: 6.4% / 3% / 0.75 |
| The Virginian, Lynchburg (sn85027015) | 186 | 1822: 6.5% / 3% / 0.82; 1823: 7.3% / 4% / 0.65; 1824: 6.4% / 8% / 0.68; 1825: 7.9% / 8% / 0.57 |
| The Enquirer, Richmond (sn84024736) | 183 | 1815: 6.6% / 4% / 0.78 |
| Martinsburgh Gazette (sn84038455) | 107 | 1815: 6.4% / 2% / 0.82*; 1823: 7.2% / 2% / 0.70; 1824: 6.4% / 2% / 0.75; 1825: 5.2% / 2% / 0.85 |
| Massachusetts Spy and Worcester Advertiser (sn83021202) | 89 | 1823: 6.2% / 2% / 0.82; 1824: 4.2% / 1% / 0.88; 1825: 4.7% / 1% / 0.95 |
| Edwardsville Spectator (sn82015374) | 77 | 1819: 3.6% / 1% / 0.93; 1820: 4.1% / 1% / 0.93; 1821: 3.5% / 1% / 0.90; 1822: 5.2% / 2% / 0.90; 1823: 6.8% / 5% / 0.62; 1824: 5.2% / 2% / 0.93*; 1825: 5.2% / 2% / 0.90* |
| Portland Gazette and Maine Advertiser (sn83016082) | 64 | 1815: 7.7% / 8% / 0.40; 1816: 7.2% / 3% / 0.82; 1817: 6.7% / 3% / 0.82; 1818: 7.0% / 4% / 0.75* |
| The Rhode-Island Republican (sn83025561) | 63 | 1815: 6.8% / 4% / 0.68; 1816: 6.2% / 2% / 0.85; 1817: 8.2% / 6% / 0.53; 1818: 7.4% / 9% / 0.60; 1819: 6.4% / 4% / 0.70; 1821: 7.7% / 5% / 0.68; 1823: 9.7% / 9% / 0.23; 1824: 8.5% / 7% / 0.47; 1825: 7.8% / 6% / 0.42* |
| The Wilmingtonian, and Delaware Register (sn88053080) | 62 | 1824: 6.3% / 3% / 0.80; 1825: 6.3% / 3% / 0.82 |
| The Wilmingtonian (sn88053079) | 59 | 1823: 8.1% / 2% / 0.57; 1824: 8.1% / 2% / 0.55* |
| Winchester Gazette (sn84025997) | 50 | 1821: 6.0% / 2% / 0.75*; 1822: 6.5% / 5% / 0.80; 1823: 6.0% / 2% / 0.80*; 1824: 5.8% / 2% / 0.90 |
| Phenix Gazette (sn85025006) | 48 | 1825: 5.1% / 1% / 0.72 |
| The Massachusetts Spy (sn83021201) | 44 | 1821: 5.4% / 2% / 0.82; 1822: 5.3% / 1% / 0.82; 1823: 5.4% / 2% / 0.85* |
| The Central Gazette (sn85025230) | 31 | 1825: 6.5% / 3% / 0.93† |
| The Massachusetts Spy, and Worcester County Advertiser (sn83021206) | 28 | 1825: 8.6% / 3% / 0.47 |
| Thomas's Massachusetts Spy (sn83021200) | 13 | 1821: 5.3% / 7% / 0.65 |
| The Wilmingtonian, and Delaware Advertiser (sn85042523) | 11 | 1825: 7.4% / 2% / 0.62 |
| American Watchman (sn82014895) | 9 | 1822: 6.3% / 4% / 0.70† |
| Alexandria Gazette & Daily Advertiser (sn83026170) | 7 | 1818: 6.0% / 3% / 0.85; 1819: 5.6% / 3% / 0.65; 1821: 6.3% / 2% / 0.75 |
| Alexandria Gazette & Advertiser (sn85025001) | 5 | 1823: 8.9% / 5% / 0.53; 1824: 6.8% / 2% / 0.82 |
| Elizabeth-Town Gazette (sn85025061) | 5 | 1819: 5.2% / 2% / 0.90; 1820: 5.8% / 1% / 0.90 |
| Delaware Gazette and Peninsula Advertiser (sn82014384) | 4 | 1817: 8.0% / 8% / 0.28*; 1818: 8.0% / 8% / 0.23 |
| Alexandria Gazette, Commercial and Political (sn84024014) | 2 | 1815: 7.3% / 7% / 0.62 |
| The Alexandria Herald (sn84024513) | 1 | 1821: 7.9% / 6% / 0.60* |
| The Alexandria Gazette (sn86071520) | 1 | 1822: 5.3% / 3% / 0.82 |

**Bands if nothing reaches the threshold (fixed now).**
- **Closed: none.** No title-year has a measured r_total at or below 1.25% (the lowest is 3.5%).
- **Evidence against:** 76 title-years, 10,036 articles (power 0.50–0.95).
- **Too weak to decide:** 9 title-years, 214 articles (power below 0.50), among them the *Richmond Enquirer* of 1815 (68 articles, power 0.12) and the *Portland Gazette* of 1821 (88 articles, 0.42).
- **Too weak to decide (unmeasured):** 2 title-years, 40 articles (*The Central Gazette* 1825, *American Watchman* 1822).
- All of it covers only keys that lie inside one article of at least 975 words: 1.24% of the tier's start words.

**If a candidate reaches rz ≥ 6.24.** It is recorded with its decode and is not called a find. Held-out halves (acceptance rule A2) run at once: the offset profile is fitted on one half of B3 only, extended to the other half's numbers as a step function of the key position, and that half is decoded with nothing refitted; its mean quadgram score must be z ≥ 3.0 against the same letters in shuffled order, in both directions. On three planted keys this gave z 3.7–11.3, and on three unrelated texts −2.9 to 1.6. The rest of A1–A7 is for the coordinator.

**Design choices that differ from the brief (all made before the freeze, on synthetic ciphers only).**
1. **Null over all eligible articles, 10 times, not over a random 20% once.** The family is 60 times smaller than M8.8's; a 20% sample would give about 5,900 candidates, too few to fit a tail.
2. **rz within a group of articles, and z_ref on the article ring,** because an article yields 1 to 12 windows.
3. **Two cipher-indifferent articles set aside**, by the rule above.
4. **A stricter threshold than the brief's GPD rule** (6.24 against 5.77), because the null's own far tail exceeds the GPD's.
5. **Controls' rz uses the null's group median and MAD** (mean over 10 ciphers) instead of each control cipher's own. Over replicates a group's median has sd 0.13 on average (at most 0.19) against a MAD of 0.87–0.95.
6. **Family-wise α over all targets' windows**; with B1 part 2 and B1 empty, that is B3's K.
7. **A lexicon repair of line breaks and run-ons was tried and dropped** (see "OCR error").

## Result, tier A (scan run 2026-12-05 22:55–22:59 EST, after commit `9972ca0`)

**No candidate reached rz ≥ 6.24.**
- Scanned: all 10,290 articles of at least 975 words, 29,345 windows; 29,339 in the family and 6 in the two set-aside name lists.
- **Best candidate: rz 5.24** (z_ref 8.84), *Richmond Enquirer*, 1821-03-27, page 3, article `sn84024735_00414183955_1821032701_0425#27` (1,178 words), start word 192. Its decode is unreadable: `ttattsdioaanaytoompetaattahrastoeharoofctsmandamotttseoftoootatabtheapothterttotamm…`
- Next: rz 4.74 (*Constitutional Whig*, 1825-02-25), 4.63 and 4.53 (*Richmond Enquirer*, 1820). The best candidate outside M8.8's titles has rz 3.90.
- The real scan looks like the null: rz q99 2.69, q99.9 3.69, q99.99 4.63 (null: 2.72, 3.72, 4.37); one candidate above 5 where the null gives 0.4 per scan.
- The two set-aside name lists scored rz 3.84 and 2.31 under the real cipher.
- **Held-out halves:** nothing to test, since no candidate reached the threshold.

**The controls' power, restated after the scan (post hoc, in the cautious direction).** The frozen power standardized each planted key by the synthetic ciphers' group median and MAD. The real B3 turned out to spread wider than the synthetic ciphers in every group: its MAD is 1.05–1.22 times theirs (mean 1.13). A real key's rz would be divided by that. Restandardized by the real cipher's own group statistics:
- synthetic controls: **0.62** weighted by articles (0.64 pooled), against the frozen 0.71;
- natural controls: **9 of 23** (0.39; Wilson 95% 0.22–0.59), against the frozen 15 of 23.

The bands below use these lower figures.

## Bands, tier A

| Cipher | Band | Power | Coverage |
|---|---|---|---|
| **B3** | **evidence against** (not closed) | 0.62 on synthetic controls; 9 of 23 on natural controls, which is at the edge of "too weak" | a key lying inside one article of ≥ 975 words: 9,844 articles in 70 title-years |
| B3 | too weak to decide | below 0.50 | 406 articles in 15 title-years, among them the Lynchburg *Virginian* of 1824 and 1825 (131 articles, power 0.45 and 0.43), the *Richmond Enquirer* of 1815 (68, 0.10) and the *Portland Gazette* of 1821 (88, 0.28) |
| B3 | too weak to decide (unmeasured) | no rate from the title's own reprints | 40 articles: *The Central Gazette* 1825, *American Watchman* 1822 |
| **B1 part 2** (`B1[206:]`, and `B1[207:]`) | **too weak to decide**, declared in advance | not scanned | no article holds number 2,906 |
| **B1 whole** | **too weak to decide**, declared in advance | not scanned | the same |

- **Closed: nothing.** M8.8's rule needs a measured r_total ≤ 1.25%; the lowest here is 3.5%.
- Under the frozen power the split was 76 title-years (10,036 articles) evidence against, 9 (214) too weak, 2 (40) unmeasured.
- By origin, at the restated power: M8.8's 13 Virginia titles hold 8,791 of the 9,844 "evidence against" articles; the 17 other titles hold 1,053.
- Per title-year figures are in `results/american_stories.json` (`tier_A.title_years` for the frozen power, `tier_A.post_hoc_real_scale.title_years` for the restated one).

## What it adds to M8.8

- **For the 13 shared Virginia titles: a second OCR of the same pages, read a different way.** M8.8 scanned whole issues in ALTO reading order; this scan reads single text boxes from another OCR engine. Its null agrees with M8.8's, on the 1.24% of start words an article-level scan can reach. It does not improve the Lynchburg *Virginian*: 186 articles, measured error 7.0%, power 0.43–0.80 depending on the year.
- **New ground: 17 titles in 7 states, 36.8 M words, of which 1,265 articles can be scanned.** Largest: the *Portland Gazette* (Maine, 393 articles with its predecessor), the *American Watchman* of Wilmington (310), the *Martinsburgh Gazette* (107), the Worcester *Massachusetts Spy* under four names (174), the *Edwardsville Spectator* of Illinois (77; the release's best-read title, 3.5–5.2%, power 0.85–0.93 in 1819–1822).
- **Not in the release for these years:** any St. Louis or Washington paper, the *Lynchburg Press*, and 7 of M8.8's 20 Virginia titles.
- **A correction for `results/newspapers.md`:** its statement that American Stories holds none of the 20 Virginia titles is true of the article-level preview it queried, not of the archives.

## Tier B (1880–1886)

Its 7 archives (20.9 GB) finished downloading at 22:43 EST on 2026-12-05, while tier A's null was running. Tier B gets its own inventory, error rates, null, threshold, controls and freeze commit.

**Design for tier B, fixed before its inventory was seen** (it differs from tier A only where the size forces it, and where tier A taught something):
1. **Null on a random 20% of each group's articles per replicate** (the brief's rule), several replicates, each group with its own synthetic cipher.
2. **Cipher-indifferent articles:** rz ≥ 4.0 in at least 2 replicates (an article is seen in about a fifth of them). Any candidate that reaches the threshold in the real scan is also re-scanned with 10 fresh synthetic ciphers and set aside if it answers 3 of them.
3. **Threshold:** the largest of the GPD's bootstrap upper 95%, the largest null rz, an exponential tail fitted above the null's 99.9th percentile, and (with at least 5 replicates) the Gumbel rule moved by β·ln 5 for the sampling. On tier A's null the exponential-tail rule gives 6.31, next to the 6.24 that was frozen there.
4. **Controls' rz is divided by 1.13**, tier A's mean ratio of the real B3's group MAD to the synthetic ciphers', so that the frozen power already allows for it.
5. 20 synthetic controls per title-year (tier A: 40); decodes are stored from z_ref 6.5 (tier A: 5.0).

6. *Added 2026-12-06 02:05, after tier B's null and before its freeze:* **list-like articles are set aside by their text** (see "Pre-registration, tier B").

### Step 0, tier B: what the release holds (inventory only, no scoring)

All 7 archives were read as streams: 725,474 page scans, every one parsed, none duplicated.

**Totals.** **630 titles**, 48 states and territories plus 110 titles whose state field is blank, **20,283,385 articles**, **3,348,916,472 words**. Some titles are not in English (the *Hermanner Volksblatt*, for one); none was filtered out.

**Articles are as short as in tier A.** 345,158 articles have at least 975 words (1.7% of the articles, 11.9% of the words); 152 have 2,000 or more; **none reaches 2,906**, so B1 part 2 and whole B1 again have an empty family. B3's family is **K = 1,225,338 windows**.

| Year | Titles | Scans | Articles | Words | Articles ≥ 975 words | Windows |
|---|---|---|---|---|---|---|
| 1880 | 318 | 89,887 | 2,482,134 | 420,527,601 | 41,183 | 148,795 |
| 1881 | 319 | 90,766 | 2,547,382 | 425,724,308 | 43,371 | 157,281 |
| 1882 | 340 | 91,436 | 2,625,386 | 433,480,057 | 44,906 | 168,555 |
| 1883 | 361 | 99,992 | 2,890,685 | 481,498,683 | 49,525 | 171,349 |
| 1884 | 371 | 104,984 | 3,033,967 | 497,424,375 | 52,415 | 189,545 |
| 1885 | 391 | 111,772 | 3,251,975 | 528,791,358 | 54,239 | 184,470 |
| 1886 | 390 | 122,417 | 3,451,856 | 561,470,090 | 59,519 | 205,343 |

The 16 largest states by words (the full list of 49 and every title-year are in `data/derived/american_stories/inventory_B.json`):

| State | Titles | Scans | Articles | Words | Articles ≥ 975 words | Windows |
|---|---|---|---|---|---|---|
| (state field blank) | 110 | 50,306 | 1,346,873 | 230,241,675 | 22,771 | 82,717 |
| Minnesota | 26 | 33,008 | 1,082,213 | 195,465,822 | 23,610 | 72,379 |
| Texas | 14 | 42,229 | 1,240,179 | 157,685,927 | 12,258 | 33,207 |
| West Virginia | 22 | 29,774 | 991,966 | 155,075,805 | 12,921 | 35,593 |
| District of Columbia | 10 | 24,825 | 846,092 | 154,274,104 | 25,539 | 125,307 |
| New York | 4 | 19,970 | 586,905 | 140,895,806 | 23,987 | 106,897 |
| **Virginia** | 15 | 24,945 | 856,747 | 140,620,224 | 13,921 | 37,946 |
| Tennessee | 25 | 26,538 | 853,374 | 126,824,898 | 7,989 | 26,167 |
| Ohio | 25 | 22,325 | 764,506 | 117,080,309 | 11,860 | 34,357 |
| Maine | 6 | 21,070 | 747,202 | 116,772,034 | 13,719 | 57,742 |
| Pennsylvania | 19 | 22,101 | 641,882 | 105,591,862 | 7,627 | 20,962 |
| Vermont | 19 | 17,230 | 475,267 | 102,407,986 | 12,809 | 48,398 |
| California | 3 | 16,572 | 614,203 | 98,946,434 | 18,871 | 87,792 |
| Indiana | 7 | 17,917 | 474,557 | 94,961,585 | 15,105 | 53,862 |
| Wisconsin | 9 | 16,818 | 531,037 | 92,975,570 | 9,061 | 31,284 |
| Maryland | 15 | 20,882 | 506,875 | 92,626,669 | 10,135 | 37,591 |

- **A few dailies carry the family.** The *New-York Tribune* alone has 121,391 windows (10%), then the *Sacramento Daily Record-Union* (80,685), the Washington *Evening Star* (70,195), the *Savannah Morning News* (67,890) and the *Indianapolis Journal* (41,518).
- **Virginia: 15 titles, all 16 of M8.8's 1880s titles that the release holds** (M8.8 had 19; three are absent here: sn84025894, sn85025371, sn96096625). Largest: the Richmond *Daily Dispatch* (4,296 articles of ≥ 975 words), the *Richmond Dispatch* (2,619), the *Alexandria Gazette* (2,198), the *Valley Virginian* (2,131), the *Staunton Spectator* (1,332), the *Staunton Vindicator* (983). **No Lynchburg title**, as in M8.8.
- **Washington and Missouri are here this time:** the *Evening Star* and the *National Republican* (20,944 articles of ≥ 975 words between them); 13 Missouri titles, none from St. Louis (the largest are the *Iron County Register* and the *Lexington Weekly Intelligencer*).

### OCR error, tier B (measured before any scoring)

7,335 reprint segments were aligned (Cleveland's messages 3,401, Arthur's 2,125, inaugurals 1,064, Hayes's 559, the KJV 97, others 89); 2,493,417 reference words sit in good windows.

| Year | Aligned words | Splits | Merges | Drops | Inserts | Words in runs | r_total | g | Words exactly right |
|---|---|---|---|---|---|---|---|---|---|
| 1880 | 188,308 | 3.1% | 2.6% | 0.5% | 0.1% | 0.4% | **6.7%** | 2.5% | 79% |
| 1881 | 327,918 | 3.3% | 2.6% | 0.4% | 0.1% | 0.3% | **6.7%** | 2.5% | 79% |
| 1882 | 111,165 | 3.4% | 2.9% | 0.5% | 0.2% | 0.4% | **7.3%** | 2.8% | 76% |
| 1883 | 143,538 | 3.4% | 2.9% | 0.6% | 0.2% | 0.7% | **7.8%** | 2.7% | 75% |
| 1884 | 419,974 | 3.8% | 2.5% | 0.5% | 0.2% | 0.4% | **7.5%** | 2.9% | 77% |
| 1885 | 710,994 | 3.2% | 2.5% | 0.5% | 0.1% | 0.4% | **6.7%** | 2.8% | 78% |
| 1886 | 591,520 | 3.5% | 2.7% | 0.6% | 0.1% | 0.5% | **7.4%** | 2.8% | 76% |

- **Pooled: 7.1 word-count events per 100 true words; 77% of words exactly right.** The 1880s are read no better than the 1820s.
- **Per title:** 245 of the 630 titles have at least 1,000 aligned words. **Per title-year:** 619 are measured, from 3.2% to 13.2% (median 7.0%). **None is at or below 3%**, so, as in tier A, nothing can be closed. 54 title-years (18,083 articles) are at or below 5%.
- **By source of the rate**, counted in articles of ≥ 975 words: 228,794 have their own title-year's rate, 69,744 their title's pooled rate, and 46,620 no rate from their own title (they can be at most "too weak to decide (unmeasured)").
- **The *Staunton Vindicator*, which M8.8 closed at 0.8–1.1% in Chronicling America's OCR, measures 4.5% here.** The *Staunton Spectator* measures 4.2%, the Richmond *Daily Dispatch* 6.5%.
- Rates per title and title-year are in `data/derived/american_stories/rates_B.json`.

### Pre-registration, tier B (written 2026-12-06 02:22 EST, before any real cipher was scored on tier B)

Frozen in `data/derived/american_stories/frozen_B.json` (written 02:21:16 −0500, with the module's SHA-256). `scan --tier B` refuses to run unless that file is committed and unchanged.

**Targets.** B3 only: 345,158 articles, 1,225,338 windows before set-asides. B1 part 2 and whole B1 are declared "too weak to decide" and not scanned: no article reaches 2,906 words.

**Null.** A random 20% of each group's articles, one fresh synthetic B3-shaped cipher per group (509 groups), two full replicates: 492,808 candidates, no real cipher involved. Four replicates were planned; the machine was heavily loaded and the null was stopped after two.

**List-like articles are set aside by their text: 5,058 articles (1.47%), 15,586 windows.**
- Rule: the acceptance rule's own text tags for lists (`gutenberg_scan.triage`: share of capitalized words above 0.6; "index-like" above 0.8; or 0.35 and 0.55 together), taken over the whole article, **or more than 50% capitalized words**. The rule's 0.6 was set on clean text; this OCR turns many capitals of a name list into lower case, and the release's median article has 17% capitalized words, its 99th percentile 47%.
- Why: in tier A two name lists answered every cipher. A 20% null sees an article too rarely to catch them that way (it caught one here). In tier B's null these 1.5% of articles held 20 of the 35 candidates above rz 5 before they were removed, and the three highest that remained had 52–60% capitals.
- These articles cannot pass acceptance rule A4 as a key span in any case. They are scanned and reported apart.
- One more article was set aside by the null rule (rz ≥ 4.0 in both replicates that saw it). **K = 1,209,741.**

**Threshold: rz ≥ 7.81.**
- Null rz after the set-asides (433,313 distinct candidates): q99 2.71, q99.9 3.71, q99.99 4.49, maximum 5.55.
- GPD above q99 (ξ = −0.13): point 5.94, bootstrap upper 95% **6.39**. As in tier A it is too light in the far tail: 9 candidates above 5.0 against 4.4 expected, 1 above 5.5 against 0.2.
- Exponential tail above q99.9: **7.81**. This guard sets the threshold. It is far above tier A's 6.24 mostly because the family is 41 times larger; scaling tier A's replicate maxima to this K gives about 7.4.
- With two replicates there is no Gumbel guard.

**Controls at rz ≥ 7.81** (their rz divided by 1.13, as fixed above).
- **Synthetic:** 40,480 keys (20 per title-year, 2,024 title-years). Recovered in 38,005 (94%); **found at the threshold in 12,071: power 0.30** pooled and weighted by articles; 0.27–0.38 by year.
- **Natural:** 60 articles that print at least 1,025 aligned words of a reference text. Recovered in 44; **found in 6 of 60 (0.10; Wilson 95% 0.05–0.20)**.
- So the matcher still reads most planted keys (letters right after refinement: 84% in the found ones), but few of them stand clear of 1.2 million competing windows.

**Bands if nothing reaches the threshold (fixed now).**
- **Closed: none** (lowest measured r_total 3.2%).
- **Evidence against:** 249 title-years, 65,096 articles (power 0.50–0.90).
- **Too weak to decide:** 958 title-years, 233,442 articles.
- **Too weak to decide (unmeasured):** 817 title-years, 46,620 articles.
- The *Staunton Vindicator* and *Staunton Spectator*, the two best-read Virginia titles (4.2–4.5%), have power 0.30–0.80 by year.

**If a candidate reaches rz ≥ 7.81.** As in tier A (recorded with its decode, held-out halves at once, not called a find), and first the article is re-scanned with 10 fresh synthetic ciphers: if it answers 3 of them at rz ≥ 4.0 it is cipher-indifferent and is set aside.

**Deviations from the tier B design written before its inventory:** the null has 2 replicates, not "several"; the list-like set-aside (item 6) was added after the null showed the need and before the freeze.

### Result, tier B (scan run 2026-12-06 02:22–03:52 EST, after commit `61599b5`)

**No candidate reached rz ≥ 7.81**, so the recheck with fresh ciphers and the held-out halves had nothing to test.
- Scanned: all 345,158 articles of at least 975 words, 1,225,338 windows; 1,209,741 in the family, 15,597 in the 5,059 set-aside articles.
- **Best candidate: rz 5.62** (z_ref 9.75), *River Falls Journal* (Wisconsin), 1883-03-01, page 3, article `sn85033255_00514152500_1883030101_0235#42` (1,130 words), start word 63. Unreadable: `pstatsyoriiimyhototwruaseslplataltfrogkeaneithlyoaaisankpreaywatomcollyiasotairamolstit…`
- Next: rz 5.61 (*Morning Journal and Courier*, 1886-06-08), 5.58 (*Stark County Democrat*, 1880-06-03), 5.41 (*Memphis Daily Appeal*, 1882-07-07).
- The set-aside list-like articles scored up to rz 7.41, higher than anything in the family, which is what they were set aside for; none reached 7.81 either.

**The controls' power, checked after the scan.** The real B3's group MAD was 1.13 times the synthetic ciphers' on average (0.85–1.52 by group), the factor fixed in advance from tier A. Restandardized by the real cipher's own group statistics, the synthetic power is 0.31 pooled (0.34 weighted by articles) and the natural controls 5 of 60. The frozen figures stand.

### Bands, tier B

| Cipher | Band | Power | Coverage |
|---|---|---|---|
| **B3** | **too weak to decide** | below 0.50 (tier average 0.30; natural controls 6 of 60) | 233,442 articles in 958 title-years |
| B3 | too weak to decide (unmeasured) | no rate from the title's own reprints | 46,620 articles in 817 title-years |
| B3 | **evidence against** (not closed) | 0.50–0.90 | 65,096 articles in 249 title-years, a key lying inside one article of ≥ 975 words |
| **B1 part 2** (`B1[206:]`, and `B1[207:]`) | **too weak to decide**, declared in advance | not scanned | no article holds number 2,906 |
| **B1 whole** | **too weak to decide**, declared in advance | not scanned | the same |

- **Closed: nothing.**
- The largest "evidence against" title-years are big dailies in their better-read years: the *New-York Tribune* 1883 (3,936 articles, power 0.60), the *St. Paul Daily Globe* 1885 (2,972, 0.60), the *Sacramento Daily Record-Union* 1881 (2,938, 0.50), the *Savannah Morning News* 1885 (2,682, 0.60), the Washington *Evening Star* 1881 (2,500, 0.55).
- **Virginia:** 4,195 articles "evidence against" (most of the *Valley Virginian*, about half of the *Staunton Vindicator* and *Staunton Spectator*, a fifth of the Richmond *Daily Dispatch*); 9,726 too weak or unmeasured.
- **Washington, D.C.:** 5,216 "evidence against", 20,323 too weak or unmeasured. **Missouri:** 68 against 5,054.
- Every title-year is in `results/american_stories.json` (`tier_B.title_years`).

### What tier B adds to M8.8

- **Reach, not strength.** M8.8's 1880s scan covered 18 Virginia titles as whole issues and closed the *Staunton Vindicator* at 0.8–1.1% error. This release reads the same title at 4.5%, and its article unit sees only keys that fit inside one text box. For Virginia it adds nothing M8.8 did not do better.
- **New ground:** 615 titles outside Virginia, among them the Washington *Evening Star* and *National Republican* and 13 Missouri titles, none from St. Louis. For these it is a first pass at low power: a clear key in a well-read article would have shown; a null here decides little.

## Deviations

Before the freeze (design choices that differ from the brief) are listed under "Pre-registration". After the freeze:

1. **2026-12-05 23:00, post hoc: power restated with the real cipher's group scale** (see "Result"). It lowers the power from 0.71 to 0.62 and moves 6 title-years (192 articles) from "evidence against" to "too weak". The threshold, the family and the scan are untouched.
2. **2026-12-05 23:00: the module gained a `sensitivity` command** for that restatement. The scan itself ran with the module whose SHA-256 is in `frozen_A.json`.
3. **2026-12-05 23:05: the module was extended for tier B's size** (`prep`, per-year caches, a sampled null, scan parts). `prep` was checked against tier A: for 1815 it reproduces the inventory rows, the eligible articles, their word initials and the alignment windows exactly. Tier A's numbers were not recomputed.

4. **2026-12-06, tier B:** the null ran 2 replicates of the 20% sample, not the 4 planned; and the list-like set-aside was added after tier B's null was seen (before its freeze, on synthetic ciphers only). Both are in tier B's pre-registration. Tier A's threshold was fitted without a text-based set-aside; its two name lists were caught by the null itself.
5. **2026-12-06 03:55:** tier B's pre-registration section first carried the time 02:25; the freeze commit is stamped 02:22 and the section now says so.

6. **2026-12-06 03:55:** after both scans the `summary` command stopped copying newspaper titles into `results/american_stories.json` (they are in `inventory_<tier>.json`); both tiers' summaries were regenerated from the stored scans, with identical numbers.

One correction before the freeze is worth recording: the first ingest dropped 16 scans whose file names carry the page label "None". It was caught while the first null was running; everything derived was deleted and rebuilt, and the null restarted from zero.

## What would change the verdict

- **A page-level reading.** The article unit reaches 1.24% of the start words. Joining a page's text boxes in column order would reach most of them, and would let B1 part 2 be scanned at all. It needs a reading-order rule for the boxes and its own registration; for the 13 Virginia titles M8.8 has already done the equivalent from Chronicling America's OCR.
- **Better OCR.** The *Edwardsville Spectator*, read at 3.5–4.1% error, already has power 0.90–0.93; M8.8's curve puts 1% error higher still, and only there does its closure rule apply.
- **A smaller family for tier B.** Its threshold is high because 1.2 million windows compete. A scan limited beforehand to named titles (Virginia, Washington, Missouri) would have a threshold near tier A's and roughly twice the power.

## Not verified

- **Whether the 13 shared titles' scans are exactly M8.8's pages.** The LCCNs match and the Lynchburg *Virginian* has the same count (1,358); no page-by-page comparison was made.
- **The synthetic controls' realism for a key near an article's edge or in a badly read article.** The natural controls can only use reprints the aligner could find, which are the better-read articles.
- **Measured error rates are biased low** for the same reason.
- **Why the real B3 spreads wider than B3-shaped synthetic ciphers.** It was measured, not explained.
- **The two blank state fields** were read as Delaware from the titles (*The Wilmingtonian, and Delaware Register* / *Advertiser*), not checked against the Library of Congress record.
- **Tier B's threshold is an extrapolation.** With a 20% null there is no whole-scan replicate to check it against, as tier A had; the exponential-tail guard is conservative by construction, and how conservative was not measured.
- **Tier B's 110 blank state fields** were left blank, and non-English titles were not separated.
- **The list-like rule's cut at 50% capitals** was chosen on tier B's null and not tested on a held-out sample.
- **Acceptance-rule steps A3–A7** were not needed: nothing reached the threshold in either tier.

## Files and commands

- `beale/m834_american_stories.py`; every command runs as `.venv/bin/python -I beale/m834_american_stories.py <command> --tier A`, with `NUMBA_NUM_THREADS=2` for `null`, `natural`, `controls`, `scan`.
- Order: `ingest`, `inventory`, `measure`, `rates`, `null` (two processes: `--rep0 0 --reps 5` and `--rep0 5 --reps 5 --shard s2`), `null-fit`, `natural`, `controls`, `freeze`, commit, `scan`, `a2`, `summary`, `sensitivity`.
- `results/american_stories.json`: `tier_A` holds the frozen record, the bands, the 20 best candidates with decodes, the per-title-year table and the post hoc restatement.
- `data/derived/american_stories/`: `frozen_A.json` (tracked), `run.log`, `inventory_A.json`, `rates_A.json`, `ocr_windows_A_<year>.jsonl`, `null_A*.jsonl`, `null_A.json`, `controls_natural_A.json`, `controls_synthetic_A_part1of1.json`, `scan_A_B3.jsonl`, `a2_A.json`, and the article text `articles_<year>.jsonl.gz` (rebuildable from the archives).
- Tier B: `prep --tier B --years …` (two processes), `inventory`, `rates`, `null --frac 0.2` (two processes, the second with `--shard s2`), `null-fit`, `natural`, `controls --n-trials 20 --part 1/2` and `2/2`, `freeze`, commit, `scan --part 1/2` and `2/2`, `recheck`, `a2`, `summary`, `sensitivity`. Its files carry `B` where tier A's carry `A`; `frozen_B.json` is tracked; `articles_188x.jsonl.gz` hold only the articles of ≥ 975 words.
- `touch data/derived/american_stories/STOP` stops a running step after its current unit; every step resumes.
