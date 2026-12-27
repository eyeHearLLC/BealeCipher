Status: done (2026-12-06 16:39). 2,396 texts (45,965,472 words) scanned with the exact-count pipeline and the OCR-tolerant matcher for B3, B1 part 2 and B1; 5 candidate(s) at or above a frozen threshold, recorded below; none is called a find here. Thresholds frozen in commit 90bc765 (2026-12-06T14:19:17-05:00).

# M8.44 (H262): key scan of the Virginia and Alexandria imprints of 1801-1822 from the Internet Archive

## Bottom line

- **No find. 5 unit candidate(s) of the matcher are at or above a frozen threshold** (5 for B1 (whole); rz 5.747 to 6.739), and 0 of the exact pipeline. They meet A1 as frozen; 0 of 5 pass the held-out-halves check (A2), and the decodes do not read as English. They are listed under Result for the coordinator; nothing here is called a find.
- **The frozen B1 (whole) threshold of the matcher is too low for this family** (post hoc check, after the real pass): one shuffle of B1 (whole)'s numbers, which no key can fit, scanned over the same 3,128 units gives 4 unit(s) at or above 5.56 (highest 6.905); the real cipher gives 5 (highest 6.739). The threshold is kept as frozen; the crossings are what chance gives at it, and the frozen B1 (whole) bands overstate what the scan shows (Result, post hoc table).
- The same check gives no sign that the B3 threshold is too low: the shuffled cipher's highest rz over 3,156 units is 5.795 against 6.52.
- **B3:** All newspaper issues too weak to decide (0.01); Session laws and statutes too weak to decide (0.17); Other Virginia books and pamphlets (class keep) evidence against (0.92); Class unsure (imprints of other cities sold in Virginia) evidence against (0.73).
- **B1 part 2:** All newspaper issues too weak to decide (0.00); Session laws and statutes too weak to decide (0.00); Other Virginia books and pamphlets (class keep) too weak to decide (0.08); Class unsure (imprints of other cities sold in Virginia) too weak to decide (0.08).
- **B1 (whole):** All newspaper issues too weak to decide (0.00); Session laws and statutes too weak to decide (0.02); Other Virginia books and pamphlets (class keep) evidence against (0.73); Class unsure (imprints of other cities sold in Virginia) evidence against (0.56).
- **The newspaper text layers do not keep the printed order.** In 135 issues that reprint a reference text, no in-order stretch reaches 975 words (the longest: 769 words; the median of the longest per issue: 64), and inside the stretches the word count changes 9.8% of the time. A key counted down a printed column cannot be followed in this text by either pipeline.

## Question

Is B3, B1 part 2 or B1 a book cipher keyed on a Virginia or Alexandria printing of 1801-1822 that the Internet Archive holds as a scan with an OCR text layer (source S76): the Alexandria daily papers of 1801-1810, Virginia books, pamphlets and session laws, and books of other cities that were sold in Virginia? The texts are uncorrected OCR, so the second question is how much such a scan can see, group by group.

## Design

- **Texts.** The `_djvu.txt` layer of each verified item. Removed before scanning: Google's preface page and page stamps (`m836_period_targets.clean_raw`), lines of numerals only; line-end hyphens are joined (`period_units.ocr_running_text`). Everything else stays as the OCR gives it, including the order in which it reads the columns of a newspaper page.
- **Exact-count pipeline** (as M8.36): `gutenberg_scan.score_body` (quadgram z of B3, B1, B1's numbers <= 1312 and B1 part 2 with a hyphenated word counted as one word; B3 and B1 part 2 with it counted as two; alphabet walk), `letter_scan.score_letters` (letter counts, B3 and B1 part 2), and slip refinement (`drift_refine`) of the top 3 raw starts of every item of 20,000 words or more. M8.36's unit reading rules (lines, sections, entries) are not part of this workstream.
- **OCR-tolerant matcher** (as M8.8 and M8.36b; `beale/newspapers.py`, imported unchanged): in every window of 60 starts the best exact-count start is refined against word splits, merges, drops and insertions and Beale's marker slips; `rz` is the refined z standardized by the median and MAD of its scan unit's candidates. A text of up to 32,000 starts is one unit (every newspaper issue); longer texts are cut into units of 24,000 starts, a last piece under 8,000 joined to the unit before it; a text is scanned for a target only if it has the target's largest number + 500 words. B3 is scanned with a hyphenated word counted as one word and as two; B1 part 2 and B1 as one.
- **Targets**: B3; B1 part 2 = `B1[206:]`; B1 whole. `B1[207:]` is B1 part 2 less its first number and is not scanned separately. The scans slide the ciphers' own numbers (largest 975 and 2,906); the exact pipeline also scores B1's 509 numbers up to 1312, the end of Beale's Declaration numbering.
- **OCR error** is measured before any scoring: newspapers from reprints of reference texts, books against clean copies or a second scan (next section but one).
- **Controls**: synthetic and natural planted keys with Beale-like slips, per group and target, for both pipelines.

## Step 0: the texts

2,404 verified files (data/raw/ia_virginia_1801_1822.fetched.tsv); **2,396 kept**, **45,965,472 words** with a hyphenated word counted as one (46,171,297 counted as two), 193,013,212 letters. Newspaper issues: 2,213 (24,352,477 words, median 11,462 per issue); books and pamphlets: 183 (21,612,995 words).

| Group | Items | Words | Long enough for B3 (975) | Long enough for B1 and B1 part 2 (2,906) | Scanned by the matcher: B3 / B1 |
|---|---|---|---|---|---|
| *Alexandria Advertiser and Commercial Intelligencer*, 1801 | 139 | 1,164,346 | 139 | 139 | 139 / 139 |
| *Alexandria Advertiser and Commercial Intelligencer*, 1802 | 206 | 2,193,248 | 206 | 203 | 206 / 203 |
| *Alexandria Advertiser and Commercial Intelligencer*, 1803 | 183 | 2,200,503 | 183 | 183 | 183 / 183 |
| *Alexandria Daily Advertiser*, 1803 | 77 | 1,075,307 | 77 | 77 | 77 / 77 |
| *Alexandria Daily Advertiser*, 1804 | 168 | 2,363,322 | 168 | 168 | 168 / 168 |
| *Alexandria Daily Advertiser*, 1805 | 202 | 2,071,283 | 202 | 202 | 202 / 202 |
| *Alexandria Daily Advertiser*, 1806 | 228 | 2,817,713 | 228 | 228 | 228 / 228 |
| *Alexandria Daily Advertiser*, 1807 | 263 | 2,810,296 | 263 | 263 | 263 / 263 |
| *Alexandria Daily Advertiser*, 1808 | 150 | 1,760,062 | 150 | 150 | 150 / 150 |
| *Alexandria Daily Gazette, Commercial & Political*, 1808 | 146 | 1,272,114 | 146 | 142 | 146 / 141 |
| *Alexandria Daily Gazette, Commercial & Political*, 1809 | 294 | 3,337,635 | 294 | 294 | 294 / 294 |
| *Alexandria Daily Gazette, Commercial & Political*, 1810 | 151 | 1,197,964 | 151 | 151 | 151 / 150 |
| Petersburg Intelligencer, 1803-1805 | 6 | 88,684 | 6 | 6 | 6 / 6 |
| Session laws and statutes | 10 | 2,938,354 | 10 | 10 | 10 / 10 |
| Other Virginia books and pamphlets (class keep) | 76 | 6,377,981 | 76 | 74 | 76 / 74 |
| Class unsure (imprints of other cities sold in Virginia) | 97 | 12,296,660 | 97 | 94 | 97 / 93 |
| All newspaper issues | 2,213 | 24,352,477 | 2,213 | 2,206 | 2,213 / 2,204 |
| All items | 2,396 | 45,965,472 | 2,396 | 2,384 | 2,396 / 2,381 |

Groups are from the catalog metadata: a newspaper issue by title and year; session laws and statutes (the collections of acts, the acts of one session, Hening's *Statutes at Large*, the militia laws); other books and pamphlets of class keep; class unsure (the imprint leads with another city, or names none). One issue of the *Alexandria Daily Gazette* cataloged as a book (V0032) and six issues of the *Petersburg Intelligencer* are counted with the newspapers.

**Dropped from the family (8):**

- V0016 `378_748_pom_23_2` (206 bytes, 14 words): too short to key any target (14 words; fewer than 975).
- V0017 `378_748_pom_32_12` (702 bytes, 82 words): too short to key any target (82 words; fewer than 975).
- V0018 `378_748_pom_54_4` (11,999 bytes, 2,127 words): not English text, or OCR too poor to read (7.6% of tokens are common English function words).
- V0130 `newgeographicalh03guth` (18,472 bytes, 2,739 words): not English text, or OCR too poor to read (8.0% of tokens are common English function words).
- V3243 `per_the-maryland-synod-reports_1820_0` (8,920 bytes, 1,133 words): not English text, or OCR too poor to read (3.6% of tokens are common English function words).
- V3322 `undiplomatefran00labagoog` (776,885 bytes, 131,327 words): not English text, or OCR too poor to read (2.3% of tokens are common English function words).
- V3323 `undiplomatefran01labagoog` (833,876 bytes, 139,407 words): not English text, or OCR too poor to read (2.6% of tokens are common English function words).
- V3324 `undiplomatefran02labagoog` (769,991 bytes, 130,744 words): not English text, or OCR too poor to read (1.9% of tokens are common English function words).

**Imprints read from the first page of text.** Of the 89 books and pamphlets of class keep, **76 name a Virginia or Alexandria place on the first page** (65 by a pattern match of the town's name, 11 read by eye where the OCR garbles it), 9 could not be confirmed from the text layer (no title page or no imprint line in it), and 4 are contradicted:

- V0034 `annualreportboa00virggoog` (*Annual report of the Board of public works to the General as*; catalog: Richmond): not confirmed; no title page in the first pages of the text layer; the text names railroads, so the volume holds reports later than 1822.
- V0056 `cihm_41750` (*An Address of members of the House of Representatives of the*; catalog: Alexandria : Printed by S. Snowden): not confirmed; no title page in the text layer.
- V0075 `fablesofaesopwit00burtrich` (*The fables of Aesop, with his life, to which is added morals*; catalog: [Alexandria, Va.?]): not confirmed; title page without an imprint line in the text layer.
- V0127 `narrativereporto00unse` (*Narrative & report of the causes and circumstances of the de*; catalog: [Richmond] Printed for the public): not confirmed; no imprint line in the text layer.
- V0135 `olivebranch00care` (*The olive branch;*; catalog: Winchester, Va., Printed and published by J. Foste): not confirmed; the text layer opens with press notices; no imprint line found.
- V0136 `olivebranchorfau00carerich` (*The olive branch: or, Faults on both sides, Federal and Demo*; catalog: Winchester, Va. : Printed and Published by J. Fost): not confirmed; the text layer opens with press notices; no imprint line found.
- V3254 `refutationofchar00ball` (*A refutation of charges exhibited by sundry officers of the *; catalog: Winchester [Va.] J. Heiskell, printer): not confirmed; title page without an imprint line in the text layer.
- V3293 `statutesatlarge02colgoog` (*The statutes at large; being a collection of all the laws of*; catalog: Richmond: Printed by and for Samuel Pleasants, jun): contradicted; title page: Philadelphia, Thomas DeSilver, 1823 (a later volume of Hening, after 1822).
- V3306 `substitute00leig` (*Substitute*; catalog: [Richmond]): not confirmed; no legible title page in the text layer.
- V3309 `thelifeofthepilg00thom` (*The life of the pilgrim, Joseph Thomas, containing an accura*; catalog: Winchester, Va., J. Foster, printer): not confirmed; the first page names the printer (J. Foster) and no place.
- V3322 `undiplomatefran00labagoog` (*The exile of Erin, a novel ..*; catalog: Alexandria [Va.] Printed by Cottom and Stewart, an): contradicted; the text layer is a French book (Google's French preface; not the novel of the catalog record).
- V3323 `undiplomatefran01labagoog` (*The exile of Erin, a novel ..*; catalog: Alexandria [Va.] Printed by Cottom and Stewart, an): contradicted; the text layer is a French book (not the novel of the catalog record).
- V3324 `undiplomatefran02labagoog` (*The exile of Erin, a novel ..*; catalog: Alexandria [Va.] Printed by Cottom and Stewart, an): contradicted; the text layer is a French book (not the novel of the catalog record).

The pattern match is on the town's name anywhere in the first 6,000 characters, so it confirms that the page names the town, not that no other city printed the book; the newspapers' mastheads were not read one by one.

## Measured OCR error (before any scoring)

**Newspapers.** As `newspapers_ocr.measure`: reprints of reference texts are found by shared rare 5-grams and aligned word by word; the rate counts splits, merges, drops, insertions and words in runs, per aligned reference word, in windows where the two are clearly the same text. References: the Declaration, the Constitution, the inaugural addresses, Madison's annual messages and the King James Bible (built for M8.8), plus Richardson's *Messages and Papers* for Washington, Adams and Jefferson from the local Gutenberg copies. These papers print the long s until about 1803 and the OCR reads it as f, so reprints are found with f and s treated as one letter; the counts use the words as the OCR gives them.

| Group | Aligned words | Event rate per word | Wrong first letter | Words read exactly | Basis |
|---|---|---|---|---|---|
| *Alexandria Advertiser and Commercial Intelligencer*, 1801 | 1,182 | 13.62% | 7.97% | 61% | title-year |
| *Alexandria Advertiser and Commercial Intelligencer*, 1802 | 2,207 | 6.43% | 10.84% | 58% | title-year |
| *Alexandria Advertiser and Commercial Intelligencer*, 1803 | 3,849 | 8.68% | 10.07% | 60% | title pooled |
| *Alexandria Daily Advertiser*, 1803 | 1,851 | 9.29% | 5.54% | 63% | title-year |
| *Alexandria Daily Advertiser*, 1804 | 8,292 | 10.27% | 7.02% | 59% | title pooled |
| *Alexandria Daily Advertiser*, 1805 | 2,572 | 11.12% | 7.82% | 56% | title-year |
| *Alexandria Daily Advertiser*, 1806 | 2,316 | 9.97% | 7.41% | 61% | title-year |
| *Alexandria Daily Advertiser*, 1807 | 8,292 | 10.27% | 7.02% | 59% | title pooled |
| *Alexandria Daily Advertiser*, 1808 | 1,206 | 10.95% | 6.24% | 58% | title-year |
| *Alexandria Daily Gazette, Commercial & Political*, 1808 | 2,638 | 9.67% | 6.21% | 59% | title pooled |
| *Alexandria Daily Gazette, Commercial & Political*, 1809 | 1,517 | 10.94% | 5.69% | 56% | title-year |
| *Alexandria Daily Gazette, Commercial & Political*, 1810 | 2,638 | 9.67% | 6.21% | 59% | title pooled |
| Petersburg Intelligencer, 1803-1805 | 14,779 | 9.75% | 7.76% | 59% | pooled rate of all newspaper issues (unmeasured) |
| All newspaper issues | 14,779 | 9.75% | 7.76% | 59% | pooled |

**Order of the text.** The OCR reads across the columns of a page, so a column of print comes out in pieces. Measured on the 135 issues that reprint one of the references (41,751 reference words in 2,377 in-order stretches; a stretch ends where the OCR jumps): 41% of those words lie in stretches of 150 words or more, 0% in stretches of 975 or more and 0% in stretches of 2,906 or more; the median issue's longest stretch is 64 words and 0 issues have one of 975. The event rate above is measured inside the stretches and does not include the jumps; the natural control below does.

**Books.** Each book is aligned (m836's segment aligner) to the clean copies the project holds (Rush's *Medical Inquiries*, *Charlotte Temple* and Smith's *True Travels* from Gutenberg; Hening's volumes 1-4 as hand-keyed for the web, source of M8.37) and to any other scan of the same title in this set. An event is a change of the running word offset; edition differences count. A rate from two scans is halved. A book with fewer than 1,000 aligned words takes its group's pooled rate and is unmeasured.

| Group | Items | Measured items (clean copy / two scans) | Share of the group's words in measured items | Event rate per word | Wrong first letter |
|---|---|---|---|---|---|
| Session laws and statutes | 10 | 8 (4 / 4) | 94% | 2.18% | 10.94% |
| Other Virginia books and pamphlets (class keep) | 76 | 21 (6 / 15) | 29% | 0.79% | 1.97% |
| Class unsure (imprints of other cities sold in Virginia) | 97 | 45 (13 / 32) | 58% | 1.41% | 4.94% |

Two-scan pairs are matched by title, so a pair can be two editions; their differences are then in the rate.

## Pre-registration (frozen 2026-12-06 14:19:11 EST, before any real cipher was scored on these texts)

Frozen file: `data/derived/virginia_imprints/frozen.json` (untracked folder; its content is in `results/virginia_imprints.json` under `frozen`).

**Seen before the freeze.** No real cipher was scored on these texts before this freeze. The design is M8.36's and M8.36b's; what was seen first is the texts themselves (step 0), the OCR measurement and the nulls and planted controls.

### Exact-count pipeline

- **Null**: 6 rounds of shuffled B3, B1, B1 <= 1312 and B1 part 2 through every item and stream (words under both hyphen conventions, letters): 624,297,679 starts per round; family maximum per round [6.049, 5.72, 5.813, 5.983, 5.716, 6.076] (newspaper issues [6.049, 5.651, 5.813, 5.983, 5.716, 6.076], books [5.552, 5.72, 5.684, 5.487, 5.57, 5.677]); z expected 0.01 times in a family of this size, from the tail fit: 6.915.
- **Threshold, word and letter z: 7.0** (the larger of the Gutenberg scan's 7.0 and the fitted value). Alphabet walk: z >= 7.0 as in M8.7 and M8.36.
- **Slip refinement**: K = {'B3': 882, 'B1_part2': 882} candidates; gain threshold {'B3': 2.686, 'B1_part2': 2.431} (drift_refine's null tail (zconst >= 3.5) at this K, alpha = 0.01).
- **Found**: the best start within 12 words of the true start has z >= the z threshold, or (B3, B1 part 2; items of >= 20,000 words) it is among the item's top 3 raw starts and its slip refinement gains >= the gain threshold (m836_period_targets.detect).

### OCR-tolerant matcher

**Null.** newspapers_scan.synth_cipher (the target's length and number distribution, English plaintext, Beale-style slips, keyed on a pool book) scanned over a random 10% of the (item, convention, unit) triples; GPD above q99, bootstrap upper 95%, alpha = 0.01 over K. Pool: the local period corpus plus 40 books of one local Gutenberg shard (115 books, listed in the JSON), less the King James Bible and *Charlotte Temple*, which the items reprint.

| Cipher | Conventions | Units in the scan | K (windows) | Null units (newspaper issues among them) | Null candidates | Null maximum rz | GPD point | **Threshold (upper 95%)** |
|---|---|---|---|---|---|---|---|---|
| B3 | hs1, hs2 | 6,318 | 1,460,184 | 632 (449) | 128,103 | 5.04 | 5.73 | **6.52** |
| B1 part 2 | hs1 | 3,128 | 651,367 | 313 (225) | 57,289 | 4.87 | 6.16 | **7.77** |
| B1 (whole) | hs1 | 3,128 | 651,367 | 313 (218) | 58,871 | 4.95 | 4.90 | **5.56** |

**Found.** a candidate whose decode matches at least 25% of the planted plaintext (newspapers.KEY_ACC) has rz >= the target's threshold, in the unit that holds the key.

### Controls

Every planted key has Beale-style slips (5 in 81 ten-word intervals), homophones weighted like the target's numbers and an English plaintext; a hyphenated word counts as one. 20 trials per newspaper title-year, target and arm, 48 per book group.

- **Synthetic, matcher**: a clean book slice is numbered, re-noised at the item's measured rates (the measured event mix for a newspaper; M8.8's mix for a book) and spliced into one scan unit of an item of the group, drawn in proportion to its starts. This arm knows the word-level error only: the spliced key is in order.
- **Synthetic, exact pipeline**: the key is numbered on the item's own stream, which is then re-noised at the item's rates. `exact` is the same with no slips and no noise.
- **Natural, both pipelines on one cipher**: the key is numbered on the clean text and searched in the OCR text. Book: on a clean copy or second scan, from a word the OCR measurement aligned. Newspaper issue: on a reference the issue reprints, starting at a shared 5-gram, where each third of the key span also has at least three shared 5-grams, so the issue is known to print the whole span; the order of the OCR text is whatever the text layer gives.

| Group | Event rate | Cipher | Matcher, synthetic | Matcher, natural | Exact, synthetic | Exact, natural | Exact, no slips or noise | **Matcher power for the band** | Band if nothing crosses |
|---|---|---|---|---|---|---|---|---|---|
| *Alexandria Advertiser and Commercial Intelligencer*, 1801 | 13.62% | B3 | 2/20 = 0.10 (0.03-0.30) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:AACI/1801)) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, 1801 | 13.62% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, 1801 | 13.62% | B1 (whole) | 1/20 = 0.05 (0.01-0.24) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:AACI/1801)) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, 1802 | 6.43% | B3 | 6/20 = 0.30 (0.14-0.52) | 1/20 = 0.05 (0.01-0.24) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.05** (m_nat (n:AACI/1802)) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, 1802 | 6.43% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, 1802 | 6.43% | B1 (whole) | 1/20 = 0.05 (0.01-0.24) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:AACI/1802)) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, 1803 | 8.68% | B3 | 2/20 = 0.10 (0.03-0.30) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.03** (m_nat (title:AACI)) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, 1803 | 8.68% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, 1803 | 8.68% | B1 (whole) | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1803 | 9.29% | B3 | 1/20 = 0.05 (0.01-0.24) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADA/1803)) | too weak to decide |
| *Alexandria Daily Advertiser*, 1803 | 9.29% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1803 | 9.29% | B1 (whole) | 1/20 = 0.05 (0.01-0.24) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADA/1803)) | too weak to decide |
| *Alexandria Daily Advertiser*, 1804 | 10.27% | B3 | 5/20 = 0.25 (0.11-0.47) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (title:ADA)) | too weak to decide |
| *Alexandria Daily Advertiser*, 1804 | 10.27% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1804 | 10.27% | B1 (whole) | 1/20 = 0.05 (0.01-0.24) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (title:ADA)) | too weak to decide |
| *Alexandria Daily Advertiser*, 1805 | 11.12% | B3 | 2/20 = 0.10 (0.03-0.30) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADA/1805)) | too weak to decide |
| *Alexandria Daily Advertiser*, 1805 | 11.12% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1805 | 11.12% | B1 (whole) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1806 | 9.97% | B3 | 4/20 = 0.20 (0.08-0.42) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADA/1806)) | too weak to decide |
| *Alexandria Daily Advertiser*, 1806 | 9.97% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1806 | 9.97% | B1 (whole) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1807 | 10.27% | B3 | 3/20 = 0.15 (0.05-0.36) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADA/1807)) | too weak to decide |
| *Alexandria Daily Advertiser*, 1807 | 10.27% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1807 | 10.27% | B1 (whole) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1808 | 10.95% | B3 | 2/20 = 0.10 (0.03-0.30) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADA/1808)) | too weak to decide |
| *Alexandria Daily Advertiser*, 1808 | 10.95% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, 1808 | 10.95% | B1 (whole) | 1/20 = 0.05 (0.01-0.24) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADA/1808)) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1808 | 9.67% | B3 | 9/20 = 0.45 (0.26-0.66) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADG/1808)) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1808 | 9.67% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1808 | 9.67% | B1 (whole) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 0/20 = 0.00 (0.00-0.16) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1809 | 10.94% | B3 | 3/20 = 0.15 (0.05-0.36) | 0/17 = 0.00 (0.00-0.18) | 0/20 = 0.00 (0.00-0.16) | 0/17 = 0.00 (0.00-0.18) | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (n:ADG/1809)) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1809 | 10.94% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1809 | 10.94% | B1 (whole) | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1810 | 9.67% | B3 | 4/20 = 0.20 (0.08-0.42) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_nat (title:ADG)) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1810 | 9.67% | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, 1810 | 9.67% | B1 (whole) | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide |
| Petersburg Intelligencer, 1803-1805 | 9.75% (unmeasured) | B3 | 6/20 = 0.30 (0.14-0.52) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.01** (m_nat (news)) | too weak to decide (rate unmeasured) |
| Petersburg Intelligencer, 1803-1805 | 9.75% (unmeasured) | B1 part 2 | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide (rate unmeasured) |
| Petersburg Intelligencer, 1803-1805 | 9.75% (unmeasured) | B1 (whole) | 0/20 = 0.00 (0.00-0.16) | - | 0/20 = 0.00 (0.00-0.16) | - | 5/5 = 1.00 (0.57-1.00) | **0.00** (m_syn) | too weak to decide (rate unmeasured) |
| Session laws and statutes | 2.18% | B3 | 21/48 = 0.44 (0.31-0.58) | 8/48 = 0.17 (0.09-0.30) | 2/48 = 0.04 (0.01-0.14) | 0/48 = 0.00 (0.00-0.07) | 12/12 = 1.00 (0.76-1.00) | **0.17** (m_nat (laws)) | too weak to decide |
| Session laws and statutes | 2.18% | B1 part 2 | 0/48 = 0.00 (0.00-0.07) | 0/48 = 0.00 (0.00-0.07) | 0/48 = 0.00 (0.00-0.07) | 0/48 = 0.00 (0.00-0.07) | 12/12 = 1.00 (0.76-1.00) | **0.00** (m_syn) | too weak to decide |
| Session laws and statutes | 2.18% | B1 (whole) | 11/48 = 0.23 (0.13-0.36) | 1/48 = 0.02 (0.00-0.11) | 0/48 = 0.00 (0.00-0.07) | 0/48 = 0.00 (0.00-0.07) | 12/12 = 1.00 (0.76-1.00) | **0.02** (m_nat (laws)) | too weak to decide |
| Other Virginia books and pamphlets (class keep) | 0.79% | B3 | 46/48 = 0.96 (0.86-0.99) | 44/48 = 0.92 (0.80-0.97) | 16/48 = 0.33 (0.22-0.47) | 21/48 = 0.44 (0.31-0.58) | 12/12 = 1.00 (0.76-1.00) | **0.92** (m_nat (books)) | evidence against |
| Other Virginia books and pamphlets (class keep) | 0.79% | B1 part 2 | 15/48 = 0.31 (0.20-0.45) | 4/48 = 0.08 (0.03-0.20) | 4/48 = 0.08 (0.03-0.20) | 1/48 = 0.02 (0.00-0.11) | 12/12 = 1.00 (0.76-1.00) | **0.08** (m_nat (books)) | too weak to decide |
| Other Virginia books and pamphlets (class keep) | 0.79% | B1 (whole) | 40/48 = 0.83 (0.70-0.91) | 35/48 = 0.73 (0.59-0.83) | 2/48 = 0.04 (0.01-0.14) | 2/48 = 0.04 (0.01-0.14) | 12/12 = 1.00 (0.76-1.00) | **0.73** (m_nat (books)) | evidence against |
| Class unsure (imprints of other cities sold in Virginia) | 1.41% | B3 | 44/48 = 0.92 (0.80-0.97) | 35/48 = 0.73 (0.59-0.83) | 10/48 = 0.21 (0.12-0.34) | 4/48 = 0.08 (0.03-0.20) | 12/12 = 1.00 (0.76-1.00) | **0.73** (m_nat (unsure)) | evidence against |
| Class unsure (imprints of other cities sold in Virginia) | 1.41% | B1 part 2 | 7/48 = 0.15 (0.07-0.27) | 4/48 = 0.08 (0.03-0.20) | 1/48 = 0.02 (0.00-0.11) | 1/48 = 0.02 (0.00-0.11) | 12/12 = 1.00 (0.76-1.00) | **0.08** (m_nat (unsure)) | too weak to decide |
| Class unsure (imprints of other cities sold in Virginia) | 1.41% | B1 (whole) | 38/48 = 0.79 (0.66-0.88) | 27/48 = 0.56 (0.42-0.69) | 0/48 = 0.00 (0.00-0.07) | 0/48 = 0.00 (0.00-0.07) | 12/12 = 1.00 (0.76-1.00) | **0.56** (m_nat (unsure)) | evidence against |
| *Alexandria Advertiser and Commercial Intelligencer*, all years | 8.68% | B3 | 10/60 = 0.17 (0.09-0.28) | 1/40 = 0.03 (0.00-0.13) | 0/60 = 0.00 (0.00-0.06) | 0/40 = 0.00 (0.00-0.09) | 15/15 = 1.00 (0.80-1.00) | **0.03** (m_nat (title:AACI)) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, all years | 8.68% | B1 part 2 | 0/60 = 0.00 (0.00-0.06) | 0/40 = 0.00 (0.00-0.09) | 0/60 = 0.00 (0.00-0.06) | 0/40 = 0.00 (0.00-0.09) | 15/15 = 1.00 (0.80-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Advertiser and Commercial Intelligencer*, all years | 8.68% | B1 (whole) | 2/60 = 0.03 (0.01-0.11) | 0/40 = 0.00 (0.00-0.09) | 0/60 = 0.00 (0.00-0.06) | 0/40 = 0.00 (0.00-0.09) | 15/15 = 1.00 (0.80-1.00) | **0.00** (m_nat (title:AACI)) | too weak to decide |
| *Alexandria Daily Advertiser*, all years | 10.27% | B3 | 17/120 = 0.14 (0.09-0.21) | 0/100 = 0.00 (0.00-0.04) | 0/120 = 0.00 (0.00-0.03) | 0/100 = 0.00 (0.00-0.04) | 30/30 = 1.00 (0.89-1.00) | **0.00** (m_nat (title:ADA)) | too weak to decide |
| *Alexandria Daily Advertiser*, all years | 10.27% | B1 part 2 | 0/120 = 0.00 (0.00-0.03) | 0/100 = 0.00 (0.00-0.04) | 0/120 = 0.00 (0.00-0.03) | 0/100 = 0.00 (0.00-0.04) | 30/30 = 1.00 (0.89-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Advertiser*, all years | 10.27% | B1 (whole) | 3/120 = 0.03 (0.01-0.07) | 0/100 = 0.00 (0.00-0.04) | 0/120 = 0.00 (0.00-0.03) | 0/100 = 0.00 (0.00-0.04) | 30/30 = 1.00 (0.89-1.00) | **0.00** (m_nat (title:ADA)) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, all years | 9.67% | B3 | 16/60 = 0.27 (0.17-0.39) | 0/37 = 0.00 (0.00-0.09) | 0/60 = 0.00 (0.00-0.06) | 0/37 = 0.00 (0.00-0.09) | 15/15 = 1.00 (0.80-1.00) | **0.00** (m_nat (title:ADG)) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, all years | 9.67% | B1 part 2 | 0/60 = 0.00 (0.00-0.06) | 0/20 = 0.00 (0.00-0.16) | 0/60 = 0.00 (0.00-0.06) | 0/20 = 0.00 (0.00-0.16) | 15/15 = 1.00 (0.80-1.00) | **0.00** (m_syn) | too weak to decide |
| *Alexandria Daily Gazette, Commercial & Political*, all years | 9.67% | B1 (whole) | 0/60 = 0.00 (0.00-0.06) | 0/20 = 0.00 (0.00-0.16) | 0/60 = 0.00 (0.00-0.06) | 0/20 = 0.00 (0.00-0.16) | 15/15 = 1.00 (0.80-1.00) | **0.00** (m_syn) | too weak to decide |
| All newspaper issues | 9.75% | B3 | 49/260 = 0.19 (0.15-0.24) | 1/177 = 0.01 (0.00-0.03) | 0/260 = 0.00 (0.00-0.01) | 0/177 = 0.00 (0.00-0.02) | 65/65 = 1.00 (0.94-1.00) | **0.01** (m_nat (news)) | too weak to decide |
| All newspaper issues | 9.75% | B1 part 2 | 0/260 = 0.00 (0.00-0.01) | 0/160 = 0.00 (0.00-0.02) | 0/260 = 0.00 (0.00-0.01) | 0/160 = 0.00 (0.00-0.02) | 65/65 = 1.00 (0.94-1.00) | **0.00** (m_syn) | too weak to decide |
| All newspaper issues | 9.75% | B1 (whole) | 5/260 = 0.02 (0.01-0.04) | 0/160 = 0.00 (0.00-0.02) | 0/260 = 0.00 (0.00-0.01) | 0/160 = 0.00 (0.00-0.02) | 65/65 = 1.00 (0.94-1.00) | **0.00** (m_nat (news)) | too weak to decide |
| All items | mixed | B3 | 160/404 = 0.40 (0.35-0.44) | 88/321 = 0.27 (0.23-0.33) | 28/404 = 0.07 (0.05-0.10) | 25/321 = 0.08 (0.05-0.11) | 101/101 = 1.00 (0.96-1.00) | **0.27** (m_nat (all)) | - |
| All items | mixed | B1 part 2 | 22/404 = 0.05 (0.04-0.08) | 8/304 = 0.03 (0.01-0.05) | 5/404 = 0.01 (0.01-0.03) | 2/304 = 0.01 (0.00-0.02) | 101/101 = 1.00 (0.96-1.00) | **0.03** (m_nat (all)) | - |
| All items | mixed | B1 (whole) | 94/404 = 0.23 (0.19-0.28) | 63/304 = 0.21 (0.17-0.26) | 2/404 = 0.01 (0.00-0.02) | 2/304 = 0.01 (0.00-0.02) | 101/101 = 1.00 (0.96-1.00) | **0.21** (m_nat (all)) | - |

Book items with their own measured rate at or below 1.25% (the only ones a closed band can cover):

| Group | Items | Words (share of the group) | Cipher | Matcher, natural trials in these items | Band for these items if nothing crosses |
|---|---|---|---|---|---|
| Session laws and statutes | 0 | 0 (0%) | B3 | - | not tested |
| Session laws and statutes | 0 | 0 (0%) | B1 part 2 | - | not tested |
| Session laws and statutes | 0 | 0 (0%) | B1 (whole) | - | not tested |
| Other Virginia books and pamphlets (class keep) | 7 | 633,029 (10%) | B3 | 36/36 = 1.00 (0.90-1.00) | closed |
| Other Virginia books and pamphlets (class keep) | 7 | 633,029 (10%) | B1 part 2 | 4/36 = 0.11 (0.04-0.25) | too weak to decide |
| Other Virginia books and pamphlets (class keep) | 7 | 633,029 (10%) | B1 (whole) | 30/39 = 0.77 (0.62-0.87) | evidence against |
| Class unsure (imprints of other cities sold in Virginia) | 20 | 2,319,786 (19%) | B3 | 20/23 = 0.87 (0.68-0.95) | closed |
| Class unsure (imprints of other cities sold in Virginia) | 20 | 2,319,786 (19%) | B1 part 2 | 3/22 = 0.14 (0.05-0.33) | too weak to decide |
| Class unsure (imprints of other cities sold in Virginia) | 20 | 2,319,786 (19%) | B1 (whole) | 16/20 = 0.80 (0.58-0.92) | closed |

The natural arm rests on few texts: its trials are placed in 19 newspaper issues (B3), 13 newspaper issues (B1 part 2), 13 newspaper issues (B1 (whole)) that reprint a whole key span, and in 42 books (B3), 43 books (B1 part 2), 40 books (B1 (whole)) with a clean copy or second scan; several keys start at different places of one text. In brackets in the JSON (`key_recovered`): the trials in which some candidate recovered the key, whatever its rz.

**Band rule.** Per group and cipher (acceptance rule C with M8.8's rule), from the OCR-tolerant matcher's control power: closed needs power >= 0.80 and the group's measured event rate <= 1.25%; power >= 0.80 with a higher rate, or power 0.50-0.80: evidence against; below 0.50: too weak to decide; a group whose rate is unmeasured is too weak to decide. The power is the lower of the synthetic and the natural arm; a newspaper title-year with fewer than 12 natural trials takes its title's natural arm, then that of all newspaper issues; a book group with fewer than that uses the synthetic arm alone. A book group is closed only if at least 80% of its words lie in items whose own measured rate is at most 1.25% (against a clean copy, or from two scans before halving); otherwise it is evidence against at best, and the closed band is given for those items alone, from the natural trials placed in them (at least 12 trials and power >= 0.80; below that the usual bands at a rate that does not allow closure). The exact pipeline's power is reported beside it and gives the same kind of band for that pipeline alone. A candidate at or above a threshold is recorded with its decode and reported to the coordinator; it goes through acceptance rule A1-A7 and is not called a find here.

## Result

### OCR-tolerant matcher

| Cipher | Convention | Items scanned | Units scanned | Highest rz | Threshold | Item, unit |
|---|---|---|---|---|---|---|
| B3 | hs1 | 2,396 | 3,156 | 6.054 | 6.52 | V3288 `statutesatlarge00colgoog` (Session laws and statutes), unit 1 |
| B3 | hs2 | 2,396 | 3,162 | 5.826 | 6.52 | V3262 `reportscasesarg01baygoog` (Class unsure (imprints of other cities sold in Virginia)), unit 3 |
| B1 part 2 | hs1 | 2,381 | 3,128 | 5.386 | 7.77 | V0305 `per_alexandria-gazette-packet_alexandria-advertiser-and-comm` (*Alexandria Advertiser and Commercial Intelligencer*, 1802), unit 0 |
| B1 (whole) | hs1 | 2,381 | 3,128 | 6.739 | 5.56 | V1047 `per_alexandria-gazette-packet_alexandria-daily-advertiser_18` (*Alexandria Daily Advertiser*, 1805), unit 0 |

### Exact-count pipeline

Items scanned: 2,396.

| Statistic | Cipher | Highest value | Threshold | Item |
|---|---|---|---|---|
| alphabet walk z (hyphenated = 1) | B1 part 1 | 6.316 | 7.0 | V0048 `brookessgeneral01broogoog` (Class unsure (imprints of other cities sold in Virginia)) |
| alphabet walk z (hyphenated = 1) | B1 part 2 | 5.988 | 7.0 | V0125 `minervaor111180461805unse` (Other Virginia books and pamphlets (class keep)) |
| alphabet walk z (hyphenated = 1) | B3 | 6.286 | 7.0 | V0508 `per_alexandria-gazette-packet_alexandria-advertise` (*Alexandria Advertiser and Commercial Intelligencer*, 1803) |
| alphabet walk z (hyphenated = 2) | B1 part 2 | 6.094 | 7.0 | V2058 `per_alexandria-gazette-packet_alexandria-daily-gaz` (*Alexandria Daily Gazette, Commercial & Political*, 1808) |
| alphabet walk z (hyphenated = 2) | B3 | 6.194 | 7.0 | V0693 `per_alexandria-gazette-packet_alexandria-daily-adv` (*Alexandria Daily Advertiser*, 1803) |
| letter z | B1 part 2 | 5.668 | 7.0 | V0294 `per_alexandria-gazette-packet_alexandria-advertise` (*Alexandria Advertiser and Commercial Intelligencer*, 1802) |
| letter z | B3 | 5.74 | 7.0 | V0036 `annualreportboa02virggoog` (Other Virginia books and pamphlets (class keep)) |
| refinement gain (hyphenated = 1) | B1 part 2 | 0.982 | 2.431 | V3273 `reportstrialsco00circgoog` (Class unsure (imprints of other cities sold in Virginia)) |
| refinement gain (hyphenated = 1) | B3 | 1.661 | 2.686 | V0011 `2569035R.nlm.nih.gov` (Class unsure (imprints of other cities sold in Virginia)) |
| refinement gain (hyphenated = 2) | B1 part 2 | 1.431 | 2.431 | V0078 `friendwomen01villgoog` (Class unsure (imprints of other cities sold in Virginia)) |
| refinement gain (hyphenated = 2) | B3 | 1.395 | 2.686 | V0011 `2569035R.nlm.nih.gov` (Class unsure (imprints of other cities sold in Virginia)) |
| word z (hyphenated = 1) | B1 (whole) | 5.262 | 7.0 | V0641 `per_alexandria-gazette-packet_alexandria-advertise` (*Alexandria Advertiser and Commercial Intelligencer*, 1801) |
| word z (hyphenated = 1) | B1 numbers <= 1312 | 5.299 | 7.0 | V0641 `per_alexandria-gazette-packet_alexandria-advertise` (*Alexandria Advertiser and Commercial Intelligencer*, 1801) |
| word z (hyphenated = 1) | B1 part 2 | 5.343 | 7.0 | V1000 `per_alexandria-gazette-packet_alexandria-daily-adv` (*Alexandria Daily Advertiser*, 1805) |
| word z (hyphenated = 1) | B3 | 5.128 | 7.0 | V0258 `per_alexandria-gazette-packet_alexandria-advertise` (*Alexandria Advertiser and Commercial Intelligencer*, 1802) |
| word z (hyphenated = 2) | B1 part 2 | 5.554 | 7.0 | V0425 `per_alexandria-gazette-packet_alexandria-advertise` (*Alexandria Advertiser and Commercial Intelligencer*, 1803) |
| word z (hyphenated = 2) | B3 | 5.15 | 7.0 | V0258 `per_alexandria-gazette-packet_alexandria-advertise` (*Alexandria Advertiser and Commercial Intelligencer*, 1802) |

### Candidates at or above a threshold

- Matcher: V1047 `per_alexandria-gazette-packet_alexandria-daily-advertiser_1805-09-24_5_1405` (*Alexandria Daily Advertiser*, 1805), B1 (whole), hs1, unit 0: rz 6.739 against 5.56 (z_ref 7.216, z_const 3.434, slips 160.0), start word 5547; decode `asebepnatagesesastisessetcepleemereeyoustcastseeaccessnasthesetsifgregheweabobsspefsontest` (index of coincidence 0.119); held-out halves (A2, z >= 3 needed in both): [1.3, -0.73] -> fail.
- Matcher: V0419 `per_alexandria-gazette-packet_alexandria-advertiser-and-commercial-intelligenc_1802-12-30_3_636` (*Alexandria Advertiser and Commercial Intelligencer*, 1802), B1 (whole), hs1, unit 0: rz 6.489 against 5.56 (z_ref 7.602, z_const 3.098, slips 264.0), start word 1424; decode `gwehiyetootiittbewnetayestiwltogaitwtinhohraorhadoiftnepasatberftatctahaccedoryrnestitotet` (index of coincidence 0.087); held-out halves (A2, z >= 3 needed in both): [-1.1, -2.31] -> fail.
- Matcher: V1566 `per_alexandria-gazette-packet_alexandria-daily-advertiser_1807-11-05_7_2005` (*Alexandria Daily Advertiser*, 1807), B1 (whole), hs1, unit 0: rz 5.999 against 5.56 (z_ref 7.299, z_const 2.483, slips 184.0), start word 3904; decode `sacmeonmtatsseteshmofecttostofsawsffmamowestitintoaaewnentheeeatitthetoaatmeetchessmadwaso` (index of coincidence 0.100); held-out halves (A2, z >= 3 needed in both): [0.73, 0.82] -> fail.
- Matcher: V0023 `acollectionalls02virggoog` (Session laws and statutes), B1 (whole), hs1, unit 13: rz 5.854 against 5.56 (z_ref 7.622, z_const 2.359, slips 160.0), start word 315385; decode `atdoamtuowsofariltatsttictopoftfristifefoveatfiaiceahrtiachmpoluctstnoohartrattirioffooflo` (index of coincidence 0.102); held-out halves (A2, z >= 3 needed in both): [-0.94, 0.04] -> fail.
- Matcher: V1944 `per_alexandria-gazette-packet_alexandria-daily-gazette-commercial-politica_1808-08-11_8_2248` (*Alexandria Daily Gazette, Commercial & Political*, 1808), B1 (whole), hs1, unit 0: rz 5.747 against 5.56 (z_ref 7.505, z_const 4.024, slips 168.0), start word 728; decode `nbrdoleitlosoeerraeliendtistateresimabeniessalmaevcopeepatiioieabvofescasovioanasonabaiart` (index of coincidence 0.094); held-out halves (A2, z >= 3 needed in both): [1.51, 1.64] -> fail.

### Post hoc check of a crossed threshold (run after the real pass; not part of the pre-registration)

A crossing can be a key or a threshold set too low. To tell them apart, the crossed target's numbers were shuffled once (seeded; no key can fit a shuffled cipher) and scanned over every unit exactly as the real pass scanned it (hyphenated = 1). This is one draw of the family's chance maximum; it changes no threshold and no band.

| Cipher | Units | Frozen threshold | Shuffled cipher: units at or above it | Shuffled: five highest rz | Real cipher: units at or above it | Real: five highest rz | 99.9% quantile of a unit's highest rz, shuffled / real |
|---|---|---|---|---|---|---|---|
| B3 | 3,156 | 6.52 | 0 (0 newspaper issues) | [5.795, 5.705, 5.568, 5.531, 5.524] | 0 | [6.054, 5.612, 5.135, 5.073, 5.027] | 5.53 / 5.066 |
| B1 (whole) | 3,128 | 5.56 | 4 (4 newspaper issues) | [6.905, 6.811, 6.383, 6.166, 5.49] | 5 | [6.739, 6.489, 5.999, 5.854, 5.747] | 6.08 / 5.84 |

For B1 the null that set the threshold scanned 313 units (58,871 candidates) and its fitted point value (4.90) lies below its own highest value (4.95): the generalized Pareto fit took the tail to be bounded, and the family is eleven times the null sample. The frozen rule was followed as written; the lesson is for the next workstream's null (a larger share, or a floor above the null's own maximum).

**What the control power would be at a higher threshold** (post hoc, from the stored control trials, same arms and band rule; 7.0 is the first round value above both the shuffled and the real B1 maximum, not a calibrated threshold). In brackets: the items measured at 1.25% or less.

| Cipher | rz threshold | All newspaper issues | Session laws and statutes | Other Virginia books and pamphlets (class keep) | Class unsure (imprints of other cities sold in Virginia) |
|---|---|---|---|---|---|
| B3 | 6.52 (frozen) | 0.01 too weak to decide | 0.17 too weak to decide [- not tested] | 0.92 evidence against [1.00 closed] | 0.73 evidence against [0.87 closed] |
| B3 | 7.00 | 0.00 too weak to decide | 0.10 too weak to decide [- not tested] | 0.90 evidence against [0.97 closed] | 0.67 evidence against [0.87 closed] |
| B3 | 7.50 | 0.00 too weak to decide | 0.06 too weak to decide [- not tested] | 0.85 evidence against [0.97 closed] | 0.62 evidence against [0.83 closed] |
| B1 part 2 | 7.77 (frozen) | 0.00 too weak to decide | 0.00 too weak to decide [- not tested] | 0.08 too weak to decide [0.11 too weak to decide] | 0.08 too weak to decide [0.14 too weak to decide] |
| B1 (whole) | 5.56 (frozen) | 0.00 too weak to decide | 0.02 too weak to decide [- not tested] | 0.73 evidence against [0.77 evidence against] | 0.56 evidence against [0.80 closed] |
| B1 (whole) | 7.00 | 0.00 too weak to decide | 0.02 too weak to decide [- not tested] | 0.67 evidence against [0.72 evidence against] | 0.42 too weak to decide [0.65 evidence against] |
| B1 (whole) | 7.50 | 0.00 too weak to decide | 0.02 too weak to decide [- not tested] | 0.65 evidence against [0.69 evidence against] | 0.38 too weak to decide [0.65 evidence against] |

B3's bands do not move between 6.52 and 7.5. B1's do: at 7.0 the class-unsure group falls from 'evidence against' to 'too weak to decide' and its low-error items from 'closed' to 'evidence against'. Because the frozen B1 threshold lets chance through, **the frozen B1 (whole) bands overstate what this scan shows**; the rows at 7.0 are the ones to rely on until the threshold is calibrated again.

### Best candidate per cipher (matcher)

- B3: rz 6.054 (z_ref 7.322, 168 slips) at word 47027 of V3288 `statutesatlarge00colgoog`, hs1; decode `ataststalakaesanselaaoutieahdathtamiucttoamatitbuteeseitaleostoamleadvtiarahtalt`.
- B1 part 2: rz 5.386 (z_ref 7.056, 88 slips) at word 1917 of V0305 `per_alexandria-gazette-packet_alexandria-advertiser-and-comm`, hs1; decode `ttrewaprtodoatofeiadadmiitreitnaatwartcoafewidteapetbetteitatbotitisnehinaeetopa`.
- B1 (whole): rz 6.739 (z_ref 7.216, 160 slips) at word 5547 of V1047 `per_alexandria-gazette-packet_alexandria-daily-advertiser_18`, hs1; decode `asebepnatagesesastisessetcepleemereeyoustcastseeaccessnasthesetsifgregheweabobss`.

### Best candidate per cipher (exact pipeline, word and letter z)

- B3: z 5.74 (letter z) at start 170133 of V0036 `annualreportboa02virggoog`; decode `iseiisemeonstapusmesdrneaintinesingdetnrsetoaenoettnsidnieisynsatgcbiasarebiteet`.
- B1 part 2: z 5.668 (letter z) at start 21991 of V0294 `per_alexandria-gazette-packet_alexandria-advertiser-and-comm`; decode `ssesotsareapestavtgaemsateeareetesdeaereoesheiremesnaetokaeeartcarafhkeeftenstui`.
- B1 (whole): z 5.262 (word z (hyphenated = 1)) at start 1610 of V0641 `per_alexandria-gazette-packet_alexandria-advertiser-and-comm`; decode `oareseeaaeesaepecfdteersersasbcasbeeuameafaiafuypebprreateardeafspeeyaeskalsierf`.

### Highest value per group

| Group | B3: rz (threshold 6.52) | B1 part 2: rz (threshold 7.77) | B1 (whole): rz (threshold 5.56) | B3: exact z (threshold 7.0) | B1 part 2: exact z (threshold 7.0) | B1 (whole): exact z (threshold 7.0) |
|---|---|---|---|---|---|---|
| *Alexandria Advertiser and Commercial Intelligencer*, 1801 | 5.441 | 5.156 | 5.163 | 5.672 | 5.258 | 5.262 |
| *Alexandria Advertiser and Commercial Intelligencer*, 1802 | 5.585 | 5.386 | 6.489 | 5.631 | 5.668 | 4.745 |
| *Alexandria Advertiser and Commercial Intelligencer*, 1803 | 4.996 | 4.183 | 5.013 | 5.737 | 5.554 | 5.058 |
| *Alexandria Daily Advertiser*, 1803 | 4.511 | 4.175 | 4.374 | 5.33 | 5.027 | 4.427 |
| *Alexandria Daily Advertiser*, 1804 | 4.657 | 4.955 | 5.137 | 5.736 | 5.01 | 4.479 |
| *Alexandria Daily Advertiser*, 1805 | 4.817 | 4.477 | 6.739 | 5.105 | 5.343 | 4.909 |
| *Alexandria Daily Advertiser*, 1806 | 4.657 | 4.161 | 5.084 | 5.286 | 5.249 | 4.889 |
| *Alexandria Daily Advertiser*, 1807 | 5.612 | 4.862 | 5.999 | 5.261 | 4.975 | 4.625 |
| *Alexandria Daily Advertiser*, 1808 | 4.791 | 4.415 | 4.663 | 4.95 | 5.181 | 4.633 |
| *Alexandria Daily Gazette, Commercial & Political*, 1808 | 4.746 | 4.137 | 5.747 | 4.955 | 5.135 | 4.569 |
| *Alexandria Daily Gazette, Commercial & Political*, 1809 | 5.064 | 4.404 | 4.999 | 5.343 | 5.371 | 4.633 |
| *Alexandria Daily Gazette, Commercial & Political*, 1810 | 4.558 | 4.826 | 4.72 | 4.831 | 5.399 | 5.17 |
| Petersburg Intelligencer, 1803-1805 | 3.57 | 3.563 | 3.337 | 4.793 | 4.259 | 3.697 |
| Session laws and statutes | 6.054 | 4.119 | 5.854 | 5.056 | 5.134 | 4.875 |
| Other Virginia books and pamphlets (class keep) | 5.144 | 4.528 | 5.24 | 5.74 | 5.339 | 5.186 |
| Class unsure (imprints of other cities sold in Virginia) | 5.826 | 4.748 | 5.265 | 5.381 | 5.333 | 4.673 |
| All newspaper issues | 5.612 | 5.386 | 6.739 | 5.737 | 5.668 | 5.262 |
| All items | 6.054 | 5.386 | 6.739 | 5.74 | 5.668 | 5.262 |

## Bands

From the matcher's control power (in brackets), by the frozen rule; the exact pipeline alone is 'too weak to decide' wherever its own power is below 0.50 (see the control table).

| Group | Event rate | B3 | B1 part 2 | B1 (whole) |
|---|---|---|---|---|
| *Alexandria Advertiser and Commercial Intelligencer*, 1801 | 13.62% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Advertiser and Commercial Intelligencer*, 1802 | 6.43% | too weak to decide (0.05) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Advertiser and Commercial Intelligencer*, 1803 | 8.68% | too weak to decide (0.03) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Advertiser*, 1803 | 9.29% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Advertiser*, 1804 | 10.27% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Advertiser*, 1805 | 11.12% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Advertiser*, 1806 | 9.97% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Advertiser*, 1807 | 10.27% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Advertiser*, 1808 | 10.95% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Gazette, Commercial & Political*, 1808 | 9.67% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Gazette, Commercial & Political*, 1809 | 10.94% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Gazette, Commercial & Political*, 1810 | 9.67% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| Petersburg Intelligencer, 1803-1805 | 9.75% (unmeasured) | too weak to decide (rate unmeasured) (0.01) | too weak to decide (rate unmeasured) (0.00) | too weak to decide (rate unmeasured) (0.00) |
| Session laws and statutes | 2.18% | too weak to decide (0.17) | too weak to decide (0.00) | too weak to decide (0.02) |
| Other Virginia books and pamphlets (class keep) | 0.79% | evidence against (0.92) | too weak to decide (0.08) | evidence against (0.73) |
| Class unsure (imprints of other cities sold in Virginia) | 1.41% | evidence against (0.73) | too weak to decide (0.08) | evidence against (0.56) |
| *Alexandria Advertiser and Commercial Intelligencer*, all years | 8.68% | too weak to decide (0.03) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Advertiser*, all years | 10.27% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| *Alexandria Daily Gazette, Commercial & Political*, all years | 9.67% | too weak to decide (0.00) | too weak to decide (0.00) | too weak to decide (0.00) |
| All newspaper issues | 9.75% | too weak to decide (0.01) | too weak to decide (0.00) | too weak to decide (0.00) |

Within the book groups, the items measured at 1.25% or less:

| Group | Items (words) | B3 | B1 part 2 | B1 (whole) |
|---|---|---|---|---|
| Session laws and statutes | 0 (0) | not tested (-) | not tested (-) | not tested (-) |
| Other Virginia books and pamphlets (class keep) | 7 (633,029) | closed (1.00) | too weak to decide (0.11) | evidence against (0.77) |
| Class unsure (imprints of other cities sold in Virginia) | 20 (2,319,786) | closed (0.87) | too weak to decide (0.14) | closed (0.80) |

The bands are the frozen ones; they apply to a cipher and group in which no candidate survives the acceptance rule.

**Caution for B1 (whole).** The post hoc check under Result shows that the frozen threshold lets chance through, so the control power in these columns is counted at too easy a threshold. The table there gives the bands at rz 7.0 and 7.5.

## Coverage

- **Files**: 2,404 verified; 2,396 in the family (2,213 newspaper issues, 183 books and pamphlets); 8 dropped (listed in Step 0). One manifest row was not fetched (size or checksum mismatch; see the fetch log) and is not part of this workstream.
- **Words**: 45,965,472 (hyphenated = 1), 46,171,297 (hyphenated = 2); 193,013,212 letters.
- **Too short for a target**: 12 kept items have fewer than 2,906 words and are scanned for B3 only by the exact pipeline; the matcher scans an item for a target only where it has the target's largest number + 500 words (0 items are left out of the matcher's B3 pass and 15 of its B1 passes).
- **Conventions**: every start of every text; a hyphenated word as one word and as two (B3 in both pipelines; B1 part 2 in the exact pipeline; B1 part 2 and B1 as one word in the matcher); letter counts for B3 and B1 part 2.
- **Not covered**: reading rules on units (printed lines, sections, entries, counts restarting per act or issue), which M8.36 ran; any reading of a newspaper page in its printed column order; the items of the manifest that were not approved or not fetched; key texts in other languages.
- **Dates**: the family is what the catalog dates 1801-1822. The text layers show exceptions: one Hening volume is the Philadelphia printing of 1823, and the four volumes of the Board of Public Works reports name railroads, so they hold reports later than 1822. They are scanned and counted here; they add coverage outside the frame, not inside it.
- **M8.13's sample of Virginia imprints** (Rawson, Index of Virginia Printing (LVA), imprints dated 1800-1820; 200 sampled records of 2,101): **9 of 200** are now held and scanned in this family, at the power of their group. Candidates were matched by title words and decided by eye from title, year and place: LVA1802.009 = V3267 (Call's Reports, volume 2, Richmond 1802); LVA1804.053 = V0108 (Justification of General Moreau, Norfolk 1804); LVA1805.024 = V3263 (Call's Reports, volume 3); LVA1809.042 = V3278 (Speece's sermon at the capitol, 1809); LVA1810.045 = V0088 (Semple's history of the Baptists in Virginia, 1810); LVA1812.059 = V0083 (Historical letters, Richmond 1812); LVA1813.098 = V0091, V0092, V0094 (Campbell's history of Virginia, 1813); LVA1819.105 = V0112 (Letter from the governor of Maryland, Richmond 1819); LVA1820.046 = V3279 (Rice's sermon for the Young Men's Missionary Society, Richmond 1820). Not counted: LVA1808.018 (other printing: Hening and Munford's Reports, volume 1, in the Philadelphia printing of 1808); LVA1809.053 (no: The Exile of Erin: the three scans cataloged under this title hold a French book and were dropped). The sample holds no newspaper issue. A sampled record whose title is worded differently from the catalog's could have been missed by the title match.

## Deviations

After the freeze (nothing below changes a frozen threshold, a control result or a frozen band):

1. **Post hoc check of the matcher's thresholds.** Five unit candidates crossed the frozen B1 threshold in the real pass. To learn whether that was signal or a threshold set too low, one seeded shuffle of B1's numbers, and then one of B3's, was scanned over every unit as the real pass had scanned it (`posthoc`; hyphenated = 1). The control power was also tabulated at rz 7.0 and 7.5 from the stored trials. Both are reported under Result as post hoc.
2. **Module edited after the freeze**: the `posthoc` command and its two summaries, an optional argument of `power_tables` used only by them (the frozen table is reproduced exactly without it), report wording for the case of a crossing, and one candidate counted once where two windows of a unit refine to the same start. The frozen file's `module_sha256` is the module as committed in the freeze commit.

From the brief (decided before the freeze, with no real cipher scored):

1. **Natural control for the newspapers.** The brief asks for the newspapers' error "as `newspapers_ocr.measure`". That measurement keeps only stretches where the OCR follows the reference, and it found that these text layers read across the columns of a page. A natural control placed only in such stretches would have hidden this, so the newspaper natural arm starts a key at any shared 5-gram of an issue that demonstrably prints the whole key span, whatever order the OCR gives the text in. The measurement itself is M8.8's, with one change: reprints are found with f and s treated as one letter (the long s), and the counts use the words as the OCR gives them.
2. **Exact-count pipeline without unit reading rules.** M8.36 also read printed lines, sections and entries; this workstream runs the word, letter and alphabet-walk scans and the slip refinement only.
3. **Null share.** The matcher's null scans 10% of the scan units (632 units for B3, 313 for each of the others), not M8.36b's 20%; the unit count is larger than M8.36b's.
4. **Closure rule for book groups.** Tighter than M8.36b's: a book group is closed only if at least 80% of its words lie in items whose own measured rate is at most 1.25%; the closed band is otherwise given for those items alone, from the natural trials placed in them.
5. **Controls per group, not per item.** With 2,396 items the planted keys are drawn per group (20 per newspaper title-year, target and arm; 48 per book group), items in proportion to their starts.

Notes on the work before the freeze (not deviations): (a) the scan and report code was run once on four items with every cipher shuffled in place (no key can fit a shuffled cipher), writing to a temporary folder; (b) the frozen file was written three times within one minute (14:18:22, 14:18:57 and 14:19:11) to fix report wording and to keep catalog titles out of the JSON; thresholds and power were the same each time, and the commit holds the last; (c) the control trials ran while the exact pipeline's null was still running; each stores its z, gain and rz, and found / not found was computed from them once the thresholds existed.

## What would change the verdict

- **A text of the newspapers in reading order.** The limit on the newspapers is the text layer, not the scan: the OCR reads across columns. The Internet Archive also serves word coordinates for these scans (the `_djvu.xml` and hOCR files; not fetched, so a new download to approve), from which columns can be rebuilt, or the page images can be read again with column segmentation. Either would have to bring the event rate down from about 10% as well.
- **Clean copies for the unmeasured books.** The rates of the book groups rest on the items that have a clean copy or a second scan; a group's band moves with them.
- **A candidate that survives A1-A7** in a later pass over the same texts (for example with unit reading rules) would replace the band of its group and cipher.

## Files

- Code: `beale/m844_virginia_imprints.py` (`step0`, `refs`, `ocr`, `xnull`, `mnull`, `controls`, `freeze`, `mark`, `xscan`, `mscan`, `a2`, `coverage`, `report`); runner `beale/m844_run.sh`.
- `results/virginia_imprints.json`; `data/derived/virginia_imprints/` (untracked): `step0.json`, `streams/`, `refs/`, `ocr_windows.jsonl`, `news_hits.jsonl`, `ocr_books.jsonl`, `align/`, `xnull.json`, `mnull_<target>.{json,npz}`, `controls.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.
