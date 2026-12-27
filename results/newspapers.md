Status: done (2026-12-05 11:30): phase 2 complete. B3 was scanned over 48,069 Virginia pages (1815–1825 and 1880–1886). **No hit reached the pre-registered threshold.** 8 title-years are closed and the rest are evidence against or too weak, as set out below. H211 is done. The archives were deleted after extraction; in-range ALTO is kept.

# M8.8 Virginia newspapers 1815–1825: OCR-tolerant matcher and download manifest (phase 1)

Phase 1 covers two things: a matcher for book-cipher keys in noisy newspaper OCR, calibrated before any newspaper text is touched, and a manifest of what to download and from where. Nothing has been downloaded; only metadata and HEAD requests were sent. Phase 2 (download, measure the real OCR error rates, scan, triage) waits for approval of the manifest.

## Phase 1 verdict (matcher calibration, 2026-12-04)

- **The new matcher keeps B3-length keys findable up to about 3% OCR word-count errors; B1 part 2 is effectively out of reach.**
  - Power is measured with the threshold rule pre-registered in §3, at about 1.7 M candidates per target, the size of the planned scan.
  - For **B3** it falls from 0.93 with no OCR noise to 0.85 at 1%, 0.72–0.75 at 2–3%, 0.28 at 5%, 0.20 at 8% and 0.03 at 12% (word-initial misreads fixed at 9%).
  - The exact-count scan finds none of these keys once r ≥ 1%. The decade-slip refinement (`drift_refine`) finds 60% at 1% and 15% at 5%.
  - For **B1 part 2** (314 numbers spread over 2,906 words) power is 0.55 with Beale's slips alone and at most 0.15 once OCR noise is added. A newspaper null on B1 part 2 would be "too weak to decide" under the acceptance rule.
- **The published OCR rates sit right on B3's cliff.**
  - The literature brackets 1820s newspaper OCR at 2% (low), 5% (central) and 12% (high) word-boundary events per word. B3 power at those rates is 0.85, 0.28 and 0.00.
  - So whether a newspaper null can close anything depends on the rates measured in phase 2, title by title.
  - What tips the central case is Beale's own marker slips on top of the OCR noise: at 5% OCR noise without them, power is 0.88.
- **B2 control passes up to 3% OCR noise.** B2's key, the Declaration, was buried in a 25,000-word issue and the whole issue OCR-noised.
  - At every rate up to 3%, B2 is the issue's top candidate at its true start in 10 of 10 runs, under both Beale's numbering and the plain count.
  - It clears the family-wise threshold in 80–100% of runs under Beale's numbering and 50–70% under the plain count.
  - At 5% it is still on top in 19 of 20 runs but clears the threshold in only 30–40%.
  - At 8% and above it fails.
- **Manifest.**
  - Virginia has **20,957 pages** (5,261 issues, 20 titles) for 1815–1825 on Chronicling America, about 4× what the lessons report gave, because that report counted issues.
  - Among them: the Lynchburg *Virginian* 1,358 pages (1822–25), the Richmond *Enquirer* 4,052 + 300, and the Fincastle *Herald of the Valley* 160 (1822–23).
  - **Recommended route: the Chronicling America batch OCR archives.** That is 11 files of **10,361,041,427 bytes** (exact, sha256 published), 11 requests, about 0.6 h at 5 MB/s, with full pages and ALTO line structure.
  - American Stories (689 MB) is not usable as the primary source. Its article-level release holds **no** articles from these 20 Virginia titles in any of the 9 years the server answered for. *Correction, 2026-12-06 (M8.34):* that was true of the article-level preview queried here, not of the per-year archives, which hold 13 of the 20 titles (`results/american_stories.md`).

## Phase 2 verdict (2026-12-05)

- **B3 has no key in the Chronicling America Virginia pages of 1815–1825 or 1880–1886 that the matcher can detect.**
  - Scanned: 48,069 pages and 11,613 issues, about 4.8 M windows, against thresholds fixed in advance from real-page nulls.
  - Zero candidates reached the threshold, so there is nothing to triage.
- **What it closes** (acceptance rule C plus the ≤ 1.25% rule): only the *Harpers-Ferry Free Press* 1822 and the *Staunton Vindicator* 1880–86 (8 title-years, 381 issues).
  - 90 title-years (7,264 issues) are **evidence against**: power 0.5–1.0, but measured OCR error above 1.25%.
  - 48 title-years (3,968 issues) are **too weak to decide**.
- **The Lynchburg *Virginian* (1822–25), the paper behind the residual "genuine B3" hypothesis, is too weak to decide.**
  - Its OCR measures 5.8–7.1% word-count error, giving power 0.15–0.45.
  - The 1815–1822 *Lynchburg Press* and the 1880s Lynchburg papers are only on Virginia Chronicle, which has no bulk access.
- **B1 part 2** was declared "too weak to decide" in advance and was not scanned.
- **H211 provenance search.**
  - Found: Robert Morriss, keeper of the Washington Hotel and tavern in Lynchburg, in the *Virginian* of 1823–25.
  - Not found, in either period: any T. J. Beale, any Beale party going west, or any notice of the Beale papers. The limits of this null are set out in the H211 section.
- **Data kept.** 48,065 page ALTO files (gzipped, 9.6 GB) in `data/raw/newspapers/alto/` and the issue texts (1.6 GB) in `data/derived/newspapers/text/`. The 31 batch archives (23.7 GB) were deleted after sha256 verification and extraction; their URLs and checksums are in `data/raw/newspapers.fetched.tsv`, so each can be re-fetched and re-checked.

## Phase 2 details

### Pre-registration (written 2026-12-04, before any B3 scoring)

- **Word count.** One convention: m6's v3 tokens with hyphenated words split, which is Beale's numbering of the Declaration. Digit runs are not words. Line-end hyphenation is undone with ALTO's `HypPart1`/`HypPart2` and `SUBS_CONTENT`.
- **Scan unit.** One issue, with pages in sequence order and text in ALTO block and line order.
  - The scan uses strided windows of 60.
  - The statistic is **rz**.
  - K is the number of windows over all issues.
- **OCR rates per title-year.** Measured by aligning the papers' own reprints of known texts against clean local copies (`beale/newspapers_ocr.py`):
  - Madison's, Monroe's and J. Q. Adams's annual messages;
  - Richardson's *Messages and Papers* for Madison and Monroe;
  - the inaugural addresses, the Constitution, the Declaration and the KJV.
  - Reprints are found through shared word 5-grams, then aligned word by word with split and merge operations.
  - Only windows of 50 reference words where the printing and the reference are the same text are counted: at least 60% of aligned units must be near matches. Splits and merges count only if the joined form nearly matches.
  - r_total = (splits + merges + single drops + single insertions + words in drop or insert runs of 3 or more) per true word. g = the share of wrong initials over 1:1 pairs.
  - A title-year needs at least 1,000 aligned true words. Otherwise the title's pooled rate is used, or the title-year is marked "unmeasured".
- **Threshold.**
  - Null: synthetic B3-shaped ciphers scanned over a random 20% of the real issues, one cipher per issue.
  - The threshold is the GPD fit above q99, at its bootstrap upper 95%, family-wise α = 0.01 over K.
- **Positive controls on the real pages.**
  - (a) Natural: B3-shaped keys numbered on the clean text of a reprint the paper really printed, then scanned over that real issue, so the key carries the paper's own OCR noise.
  - (b) Per title-year: B3-shaped keys in clean book text, re-noised at the measured rates and event mix, spliced into real issues of that title-year. This gives the power per title-year.
- **Status per title-year** (acceptance rule section C plus the coordinator's rule):
  - **closed:** power ≥ 0.80 **and** measured r_total ≤ 1.25%;
  - **evidence against:** power 0.50–0.80, or power ≥ 0.80 with r_total above 1.25%;
  - **too weak to decide:** power < 0.50, or the rate is unmeasured.
- **Scope.** B3 only. B1 part 2 is "too weak to decide", declared in advance.

### Phase 2 results: 1815–1825 (rates, threshold, controls)

**Pages.** All 20,962 Virginia pages for 1815–1825 are extracted: 5,261 issues from 20 titles, about 103 M tokens.

**Measured OCR rates.** Rates come from 285 reprint segments (presidential messages, inaugurals, the Declaration, the Constitution, the KJV) aligned against clean texts. 42 title-years have at least 1,000 aligned words; the rest use their title's pooled rate (marked * below).
- r_total runs from 0.5% (*Harpers-Ferry Free Press* 1822) to 12% (*Richmond Enquirer* 1815). Most title-years fall at 3.5–7%; the word-initial error g is mostly 3–10%.
- **Only one title-year measures at or below 1.25%:** the *Harpers-Ferry Free Press*, 1822, on 1,004 aligned words.
- The Lynchburg *Virginian* measures 5.8–7.1% (g 7–11%), and the Richmond *Enquirer* 3.5–12%.

**Threshold, fixed from the real-page null before the scan.** The null ran over 1,052 random issues, one synthetic B3-shaped cipher each, giving 315,508 candidates. Over K = 1,758,837 windows, rz has q99.9 of 3.53 and a maximum of 5.12. The GPD shape ξ is −0.14, the point threshold 5.53, and the **pre-registered threshold (bootstrap upper 95%) rz ≥ 5.96**.

**Natural controls.** These are B3-shaped keys numbered on the clean text of reprints the papers really printed, then scanned over those real issues. The key was found in **19 of 40**. The exact-count scan, for comparison, reached z ≥ 7 in 0 of 40.
- Mean share of letters right at the true start: 0.17.
- When the key was found, refinement raised the share of letters right to about 0.85.
- The 2 Lynchburg *Virginian* controls were not found.

**Synthetic controls per title-year** (20 keys each, re-noised at the measured rates and spliced into real issues). Mean power is 0.60.

| Title | Years: r_total / g / power (source) |
|---|---|
| Alexandria Gazette & Advertiser | 1822: 3.4% / 2% / 0.90; 1823: 6.5% / 7% / 0.35; 1824: 3.9% / 3% / 0.60 |
| Alexandria Gazette & Daily Advertiser | 1817: 5.6% / 5% / 0.60; 1818: 3.5% / 4% / 0.90; 1819: 4.3% / 5% / 0.55; 1820: 4.4% / 4% / 0.80*; 1821: 4.5% / 3% / 0.60; 1822: 4.4% / 4% / 0.65* |
| Alexandria Gazette, Commercial and Political | 1815: 5.9% / 6% / 0.60; 1816: 5.8% / 7% / 0.40; 1817: 8.5% / 10% / 0.05 |
| Constitutional Whig (Richmond) | 1824: 3.8% / 4% / 0.75; 1825: 7.3% / 7% / 0.15 |
| Fincastle Mirror | 1823: 5.4% / 10% / 0.35; 1824: 5.1% / 4% / 0.75; 1825: 5.3% / 6% / 0.65* |
| Harpers-Ferry Free Press | 1821: 2.9% / 1% / 0.95; 1822: 0.5% / 1% / 0.95; 1823: 2.5% / 1% / 0.90*; 1824: 2.5% / 1% / 0.95* |
| Herald of the Valley (Fincastle) | 1822: 6.0% / 6% / 0.30; 1823: 6.0% / 6% / 0.55* |
| Intelligencer & Petersburg Commercial Adverti | 1825: 3.6% / 2% / 0.90 |
| Norfolk Gazette and Publick Ledger | 1815: 5.2% / 6% / 0.55; 1816: 5.2% / 6% / 0.60* |
| Phenix Gazette (Alexandria) | 1825: 2.1% / 1% / 1.00 |
| Richmond Enquirer | 1815: 12.0% / 5% / 0.00; 1816: 3.5% / 3% / 0.95; 1817: 4.6% / 6% / 0.75; 1818: 4.8% / 7% / 0.55; 1819: 3.9% / 6% / 0.60; 1820: 4.7% / 6% / 0.70; 1821: 4.4% / 6% / 0.60; 1822: 4.1% / 8% / 0.75; 1823: 7.1% / 7% / 0.25; 1824: 4.0% / 7% / 0.85; 1825: 6.7% / 8% / 0.25 |
| The Alexandria Gazette (1822) | 1822: 3.8% / 4% / 0.80 |
| The Alexandria Herald | 1816: 7.7% / 8% / 0.20; 1817: 7.0% / 7% / 0.25*; 1818: 7.0% / 7% / 0.35*; 1819: 7.0% / 7% / 0.35*; 1821: 7.0% / 7% / 0.15*; 1822: 7.0% / 7% / 0.20*; 1823: 7.0% / 7% / 0.30*; 1824: 7.0% / 7% / 0.35*; 1825: 7.0% / 7% / 0.20* |
| The Alexandrian | 1820: 2.2% / 1% / 1.00*; 1821: 2.2% / 1% / 1.00 |
| The Enquirer (Richmond) | 1815: 5.6% / 4% / 0.80 |
| The Virginian (Lynchburg) | 1822: 5.8% / 7% / 0.45; 1823: 6.7% / 7% / 0.45; 1824: 5.8% / 9% / 0.15; 1825: 7.1% / 11% / 0.15 |
| Virginia Argus (Richmond) | 1815: 5.6% / 4% / 0.65; 1816: 5.7% / 4% / 0.55* |
| Winchester Gazette | 1815: 4.6% / 5% / 0.70*; 1819: 4.6% / 5% / 0.70*; 1820: 4.6% / 5% / 0.80*; 1821: 4.6% / 5% / 0.80*; 1822: 5.2% / 6% / 0.65; 1823: 4.6% / 5% / 0.85*; 1824: 4.1% / 4% / 0.95 |
| Winchester Republican | 1821: 2.2% / 1% / 1.00; 1822: 2.2% / 1% / 1.00*; 1823: 2.2% / 1% / 0.85* |

### Phase 2 result, 1815–1825: B3 scan (done 2026-12-05 06:21)

**The B3 scan found no candidate at the threshold.**
- All 5,261 issues were scanned: 20,962 pages, about 103 M tokens, 1,758,837 windows.
- **No candidate reached rz ≥ 5.96.** The highest was rz 5.78 (z_ref 7.98), in the sn85027015/1824-06-05_ed-1 issue of the Lynchburg *Virginian*. Its decode is unreadable (`ststtahhisliecaaaeitasisoripiesunoonaiss…`), and its rz sits within the null's range (null maximum 5.12; threshold 5.96).
- **Triage:** with no hits at the threshold, there is nothing for the acceptance rule's triage steps to examine.

**Status per title-year** (`data/derived/newspapers/phase2/1815/summary.json`):

| Status | Title-years | Issues |
|---|---|---|
| closed | 1 | 24 |
| evidence against | 44 | 3799 |
| too weak to decide | 22 | 1426 |
| too weak to decide (unmeasured) | 2 | 12 |

- **Closed:** only the *Harpers-Ferry Free Press*, 1822 (24 issues; r_total 0.5%, synthetic-control power 0.95).
- **Evidence against:** most of the Alexandria and Richmond papers, at measured r of about 2–5% with power 0.5–1.0. Some reach power ≥ 0.8 but stay at "evidence against" because their measured r is above 1.25% (the closure rule).
- **Lynchburg *Virginian*, 1822–1825: too weak to decide** (r 5.8–7.1%, power 0.15–0.45). Its 2 natural controls were not found either.
- ***Herald of the Valley*, 1822: too weak to decide** (power 0.30); 1823 is evidence against (0.55).
- **Conclusion.** The Lynchburg and Fincastle papers that the residual "genuine B3" hypothesis rests on (Hsieh 2026) are **not closed** by this scan. Their OCR is too noisy for the matcher to reach 50% power. Chronicling America also lacks the 1815–1822 *Lynchburg Press*, which the Library of Virginia holds.

### H211: provenance search, 1815–1825 (done)

**Scope.** All 20,958 pages (110.5 M words) of the Virginia papers, searched fuzzily (one edit allowed) in OCR. The raw hits are in `data/derived/newspapers/provenance_hits_1815_1825.jsonl`.

**Morriss and the Washington Hotel (found).** The Lynchburg *Virginian* names **Robert Morriss** as a Lynchburg tavern keeper and hotel proprietor:
- an advertisement signed "ROBERT MORRISS" on 1823-10-03 (p. 4), repeated on 1823-12-09 and 1825-12-19;
- depositions to be taken "at the tavern of Robert Morriss in the town of Lynchburg" (1823-09-26, 1823-12-12, and 1825-03-15 to 04-18);
- cotillion subscription lists "left at Mr Robert Morriss'" (1825-06-13 and 06-23);
- notices "Subscribers to Lucas' Atlas are requested to call at the Washington Hotel and take them away — ROB. MORRISS", June–July 1825 (pp. 1 and 4).

This fits the pamphlet's Robert Morriss of the Washington Hotel. It is not evidence about Beale: the *Virginian* begins in 1822, after Beale's stated stays of 1820 and 1822.

**Beale.** 507 Beale-like tokens (Beale, Beal, and OCR variants such as Beaile and Bealie; Beall is counted separately, and "bale" is excluded).
- **None is a "T. J." or "Thomas J." Beale.**
- The people named are Alexandria residents: Samuel Beale and Capt. Thomas K. Beale of Fairfax, in chancery notices of 1819–1822.
- Other hits are Peale's Museum misread as "Beale's", Beale's Bridge on the Kanawha (1817), "Beal" misreads of "Real" (estate, del Monte, India) in advertisements, and "Capt. Beale's company of Riflemen" (*Alexandria Herald*, 1816-09-04, p. 2). That last is the 1815 New Orleans company that presented a sword to Gen. Jackson, not a western party.
- No Beale appears near "party", "west", "plains", "buffalo" or "Santa Fe".
- The *Virginian*'s 22 Beale-like hits are all OCR misreads ("Real Italian lutestrings", "Real del Monte"), apart from one 1823 list of Wood County names.

**A party of about thirty going west, 1817–1822.**
- 14 co-occurrence windows, all unrelated: Gen. Long's Texas filibusters (1822), Missouri River troops, Indian fights, and English emigrants at Buffalo, N.Y.
- 250 "Santa Fe" hits, including the 1822 reports of Col. Cooper's Santa Fe trading party (*Alexandria Gazette*, 1822-11-26; *Virginian*, 1822-12-03). None mentions Virginians, Beale, or a buffalo hunt.

**What the null shows, and what it cannot.**
- No Virginia paper on Chronicling America for 1815–1825 reports a Beale party, a T. J. Beale, or a group of about thirty Virginians going west, in text the OCR preserved. The same search does find Robert Morriss and the Washington Hotel, so it works on text the OCR kept.
- **Recall is limited by the OCR.** Word accuracy on aligned reprints is 63–97%, and proper names fare worse (capitalized words are about 15 points below average in the BL study). A short notice in a badly scanned column can be missed entirely.
- **Coverage is limited.**
  - There are no Lynchburg pages before 1822 (the *Lynchburg Press*, 1808–1822, is only on Virginia Chronicle).
  - About 20 of perhaps 60 or more Virginia titles of the period are covered.
  - Many issues are missing even within the covered titles.
- So the null weakly disfavors a widely reported Virginian expedition led by a Beale. It says little about a private party of the kind the pamphlet describes, which need never have reached a newspaper.

### Phase 2 result, 1880–1886 (H098): B3 scan (done 2026-12-05 11:24)

**Coverage.** 27,107 pages (6,352 issues) of 18 Virginia titles. None is from Lynchburg, because Chronicling America has no Lynchburg pages for these years.
- `vi_journey_ver03` holds 3,944 pages of the Richmond *Daily Dispatch* for 1880–84, not the 5,790 the API counts.
- The German *Staats-Gazette* (4 pages) was not fetched.

**OCR rates.** 249 reprint segments were aligned, against Hayes's, Arthur's and Cleveland's messages plus the earlier references.
- The *Staunton Vindicator* measures **0.8–1.1%**.
- The other Staunton, Valley and Richmond papers measure 1.5–6%. The *Richmond Dispatch* of 1884–86 measures 4.9–5.9%, with g up to 10%.

**Threshold and controls.**
- **Threshold:** the null (1,270 issues, 534,335 candidates, K = 3,027,408) gives a pre-registered **rz ≥ 6.86**.
- **Synthetic controls:** mean power 0.72 over 64 title-years.
- **Natural controls:** found 1 of 3; few long reprints survived the alignment filter.

**Scan.**
- **No candidate reached the threshold.** The highest was rz 6.01, in the *Alexandria Gazette* of 1885-10-07; its decode is unreadable.
- **Triage:** with no hits, there is nothing for the triage steps to examine.

| Status | Title-years | Issues |
|---|---|---|
| closed | 7 | 357 |
| evidence against | 46 | 3465 |
| too weak to decide | 11 | 2280 |
| too weak to decide (unmeasured) | 13 | 250 |

**Closed:** the *Staunton Vindicator*, 1880–1886 (357 issues; measured r 0.8–1.1%, power 0.90–1.00).

**H211 search of the 1880s pages.** 1,840 Beale-like tokens: Gen. R. L. T. Beale, Col. Lloyd J. Beale, the Rev. G. W. Beale, Beale Street in Memphis, and the 1865 John Yates Beall case (as "Beal"/"Beale"). **No mention of the Beale papers, Beale's treasure, the ciphers, or J. B. Ward's 1885 pamphlet** appears in these non-Lynchburg papers.

### Additions from the widened approval (approved 2026-12-04)

**H098: Virginia newspapers of 1880–1886.**
- **Lynchburg.** Chronicling America has **no Lynchburg pages for 1880–1886** (loc.gov API: 0 pages for `location_city:lynchburg`).
- **Other Virginia titles.** It has **28,957 pages** of other Virginia titles for those years: 19 titles with pages, held in 22 batch archives.
  - The largest are the *Alexandria Gazette* (7,943 pages), the Richmond *Daily Dispatch* (5,790) and *Richmond Dispatch* (3,449), the *Central Presbyterian* (2,558), the Staunton papers (4,181) and the *Clarke Courier* (1,438).
- **What is fetched.**
  - The batches are listed in the manifest (route `B_chronam_batch_ocr_1880s`) with LoC's sha256.
  - 21 batches are fetched (`vi_otters_ver02` was already on disk).
  - `vi_klepper_ver02` is not fetched: 1,582,583,420 bytes for 4 in-range pages of the German-language *Virginia Staats-Gazette*.
  - Every fetched file is logged in `data/raw/newspapers.fetched.tsv`.
  - The 1880s pages get the same treatment as the 1815–1825 ones: measured OCR rates, a null on the real pages, positive controls, a B3-only scan, and the same closure rule.
- **Lynchburg 1880s papers elsewhere.** These need a person to act, so nothing was fetched:
  - The Library of Virginia's *Virginia Chronicle* holds the *Lynchburg Tri-Weekly Virginian* for September–December 1885 ([LVA blog](https://uncommonwealth.lva.virginia.gov/?p=17547)).
  - The lessons report places the *Lynchburg Daily Advance* of 1881–1883 there too.
  - virginiachronicle.com refuses automated requests (HTTP 403) and documents no bulk or API access. Reaching it means browsing by hand or writing to the Library of Virginia.
  - Later Lynchburg titles (*Daily Virginian* 1887–93, *Lynchburg News* 1891–94) are outside 1880–1886.
- **A gap for 1815–1825.** The same LVA post lists the ***Lynchburg Press* (1808–1822)** and the ***Lynchburg Press and Public Advertiser* (1818–1821)** on Virginia Chronicle. These are Lynchburg papers of exactly the story's years, and Chronicling America lacks them; its only Lynchburg title begins in 1822. Fetching them would need a new source approved and a non-API route, so it is listed as a decision.

**H211: provenance search** (`beale/newspapers_provenance.py`). Fuzzy full-text search of all extracted pages for:
- Morriss, alone and near "Washington Hotel";
- "Washington Hotel";
- every "Beale", with "Thomas", "Thos.", "T. J.", "Capt." and similar flagged;
- "Santa Fe";
- a party or company of about thirty with a westward word (west, plains, buffalo, Missouri, St. Louis and others) within 30 words, for 1817–1822.

Results are in §P2 below.

## Decisions needed

1. **Download approval.**
   - Recommended: route B, Chronicling America batch OCR. 11 files totaling 10,361,041,427 bytes from `https://chroniclingamerica.loc.gov/data/ocr/<batch>.tar.bz2`. The file list, sizes and sha256 are in `data/raw/newspapers.planned_manifest.tsv` (rows marked `RECOMMENDED ROUTE`).
   - Alternative: route A, per-page text. About 635 MB (estimated), 20,991 requests, 5.9 h at 1 request/s.
   - Optional: one American Stories year, `faro_1823.tar.gz` (72,684,462 bytes), to test whether its scan-level files hold Virginia text at all.
2. **Scope.** Given the power curve, phase 2 is worth running for **B3 only**. B1 part 2 should be scanned only for completeness, and labeled "too weak to decide" in advance.
3. **Expectations.** A newspaper null will close B3 only for titles and years whose measured word-boundary error rate is about 1% or less, and count as evidence against at about 2–3%. If the measured rates are near the literature's central 5%, phase 2 can at best report "too weak to decide" for most pages. That is still a result under the acceptance rule.
4. **Corrections for shared files** (coordinator only). The lessons report's Tier B counts (5,287 "pages", Virginian 345, Enquirer 1,018, *Herald of the Valley* 41) are issue counts. The page counts are 20,957, 1,358, 4,052 and 160.

## Coordinator decisions (2026-12-04)

1. **Download route: to be decided.** Nothing is downloaded until then.
   - The coordinator's message labels the routes the other way round from this report and the manifest.
   - Coordinator's "A" is this report's route **B**: the batch OCR archives, 10,361,041,427 B.
   - Coordinator's "B" is this report's route **A**: per-page text, about 635 MB.
2. **Scope: B3 only.** **B1 part 2 is declared "too weak to decide" in advance**, before any newspaper text is scored. Its power is at most 0.15 at any OCR noise level (§4), so a newspaper null cannot say anything about it.
3. **Closure rule for B3, fixed before scoring.**
   - Phase 2 measures the OCR word-count error rate per title and year (§8, step 3) before any scoring.
   - B3 counts as **closed** only for titles and years whose measured rate is about 1% or less, where power ≥ 0.80.
   - Elsewhere the status is "evidence against" (power 50–80%, about 2–3%) or "too weak to decide" (< 50%, about 5% or more), per acceptance rule section C, read off the §4 power curve at the measured rate.
4. **Lessons-report counts:** the coordinator corrects them during integration.

## 1. How noisy is 1815–1825 newspaper OCR? (cited rates and the bracket used)

No study publishes split, merge, drop or insertion rates per word for English newspapers, so the noise model is built from word and character error rates that were checked on the primary source, plus the published share of word-boundary errors.

| Source | Corpus, years | Measure |
|---|---|---|
| Dong & Smith 2018, ACL, *Multi-Input Attention for Unsupervised OCR Correction*, Table 3 | **Chronicling America OCR of the Richmond (Va.) *Daily Dispatch*, 1860–65**, against a manual transcription | CER **0.181**, WER **0.418** (line-level macro average, case ignored) |
| Evershed & Fitch 2014, DATeCH (Overproof evaluation sets) | Chronicling America 1871–1921, 49 articles, 18,106 words; *Sydney Morning Herald* 1842–1954, 47,375 words | raw WER **19.1%** and 18.5%; CER of the CA set 0.10 (Bourne 2025, arXiv:2408.17428, Table 13) |
| Tanner, Muñoz & Ros 2009, *D-Lib Magazine* 15(7/8) | British Library 19th-century newspapers, 48 titles, ~1% of 2 M pages | character accuracy 83.6%, word accuracy **78%**, significant words 68.4%, capitalized words 63.4% (best zones per page: an upper bound) |
| Dell et al. 2023, *American Stories*, arXiv:2308.12477 | Chronicling America re-OCR (EffOCR) | end-to-end CER 0.051 on 10 full pages; main-text CER **8.9% for the 1850s** falling to 1.8% for the 1910s; Tesseract 0.170 on the same day-per-decade set; no scans before 1856 in the test set |
| Strange et al. 2014, *DHQ* 8(1) | 1873 murder coverage incl. Chronicling America | 81.7% of words in a dictionary; *Albany Argus* 65% |
| Torget et al. 2011, Mapping Texts white paper | Texas newspapers 1829–2008, 209,686 words | 70% of words correct (Aspell), 24% unfixable |
| Nguyen et al. 2019, JCDL, *Deep statistical analysis of OCR errors* (**secondhand**, via Lin & Ledolter 2021, arXiv:2106.12030) | 4 OCR datasets | **17% of OCR errors are word-boundary errors; incorrect splits ≈ 2.4× run-ons** |

Bracket (events per true word):
- **Word-boundary events r** ≈ 0.17 × WER: WER 19–42% gives 3–7%, plus 0.5–3% for lost lines and noise tokens. Line-end hyphens that are not rejoined add about 1.5–3% more (an estimate; phase 2 measures it). **Low 2%, central 5%, high 12%.**
- **Word-initial misreads g**: about 0.4 × WER, or about 0.7 × CER: **low 3%, central 9%, high 17%.**
- **Event mix**: split 50%, merge 21% (split : run-on ≈ 2.4 : 1), drop 15%, insert 14%. Splits outnumber merges, so OCR word counts drift upward by about 0.28 r per word.

These are priors for calibration only. Phase 2 measures the real rates on the downloaded pages (for instance by aligning OCR against the B2-verified Declaration printings in these papers, or against hand-keyed passages) and re-reads the power table at the measured rate.

## 2. The matcher (`beale/newspapers.py`)

**Model.** Cipher number n names OCR word `s + n − 1 + D(n)`. D is a step function of the key position n, not of the cipher order:
- every OCR split, merge, lost word or noise token moves D by ±1 at that point, at a cost of `pen` = 8 (log10 quadgram units);
- Beale's own marker slips (±10 at a decade boundary) stay allowed, at a cost of 30 as in `drift_refine`.

The decode is scored with the project's quadgram model in cipher order. The penalized score is the total log10 quadgram probability minus the costs.

**Why `drift_refine` is not enough.**
- It allows changes only at decade markers and charges 30 per slip, which suits Beale's 5 slips in 81 intervals.
- OCR at 5% puts about 50 word-count events into a B3-length key span (975 words).
- In the B3 power runs (§4), `drift_refine` finds 60% of keys at 1% OCR noise, 25% at 3% and 15% at 5%. The exact-count scan finds none from 1%.

**Search.** Quadgram context ties together letters that are far apart in key order, so no exact dynamic program exists. The matcher therefore uses iterated conditional modes with an exact Viterbi step:
1. Fix the current decode as context. For every occupied key position and every offset within ±8 of its current offset, compute the quadgram score its letter(s) would get there. The offset range is R = ±60 overall.
2. Find the best offset profile under the step costs by Viterbi. An L1 distance transform makes each step O(R).
3. Accept the new profile only if the exact penalized score improves; otherwise stop.

**Bootstrapping.** When most letters at the starting offset are wrong, the quadgram context is noise and step 1 has nothing to work from. The fix is to run five chains and keep the best penalized score:
- one chain starts from the best constant offset within ±12;
- four chains start from a context-free Viterbi profile, whose emission is the per-letter log10 P(English) / P(word initial), at step costs 4, 6, 9 and 14.

Development runs used B2 buried in the Federalist with OCR noise (not the final control in §5). Without the context-free chains, B2 reached z ≥ 8 at its true start in 2 of 6 trials at r = 5%. With them it did so in 6 of 6 (z 9.6–12.0).

Before those chains were added, the true offset profile was scored directly at r = 5–12%. It scored z 5.8–11.1, while the search stopped at 2.0–7.6, below the true profile in 16 of 18 runs. So the failures were search failures, not a lack of signal.

**Scan.** Every text (one newspaper issue) is cut into windows of 60 starts. In each window the best exact-count start is refined, with its first offset free within ±60, so neighboring windows overlap.
- One candidate per window means K ≈ 1.7 M candidates per target for a 100 M-token scan.
- Each candidate is scored on the project's scale, z_ref = (penalized score per quadgram − text mean) / text sd of the exact-count sliding score.
- A second statistic, rz, standardizes z_ref within the issue by its median and MAD.
- Cost: the null run handled 269 k candidates (both targets) in 26 min on 2 numba threads, about 5.7 ms per candidate including noise and slide scores. A 100 M-token scan for both targets takes about 5.5 h per counting convention, or about 22 h for all 4.

**Pilot (separate seeds, B3, r = 0.05).** Penalties 6, 8 and 12, and two step-cost sets for the context-free chains, were compared by (median key z_ref − null mean) / (null maximum − null mean) over 25 issues and 25 keys. Penalty 8 with step costs (4, 6, 9, 14) was best (1.69, against 1.49–1.65) and was then fixed.

## 3. Null and family-wise thresholds (fixed before any newspaper text is scored)

**Null data.** The real targets (B3 and B1 part 2) were run through the full strided scan over 400 issue-sized slices of 24,000 words each, taken from 177 texts that are not keys:
- 77 local period texts;
- 100 books from one local Hugging Face shard.

OCR noise was applied at the central rate (r = 0.05, g = 0.09). Starts that converged to the same solution count once.

| | B3 | B1 part 2 |
|---|---|---|
| null candidates | 138,112 | 130,651 |
| z_ref: mean / sd / q99.99 / max | 3.58 / 0.97 / 7.62 / 8.93 | 3.17 / 1.05 / 7.14 / 8.22 |
| rz: mean / sd / q99.99 / max | 0.01 / 1.02 / 4.28 / 5.23 | 0.04 / 0.98 / 3.85 / 4.71 |
| GPD shape ξ above q99 (z_ref / rz) | −0.09 / −0.10 | −0.11 / −0.09 |

The planned scan has about 100 M OCR tokens: 20,957 pages at about 27 KB of text, or about 4,800 tokens, per page. With windows of 60, that is **K ≈ 1.7 M candidates per target**. The thresholds below are family-wise over K at α = 0.01. Each candidate has per-candidate tail probability α/K = 5.9 × 10⁻⁹.

| Threshold at K = 1.7 M | B3 z_ref | B3 rz | B1p2 z_ref | B1p2 rz |
|---|---|---|---|---|
| GPD above q99 (probability-weighted moments), point | 9.49 | 6.21 | 8.67 | 5.49 |
| **GPD, bootstrap upper 95% (400 resamples): pre-registered** | **10.44** | **7.14** | **9.54** | **6.37** |
| exponential tail above q99.5 (conservative) | 11.46 | 8.29 | 10.52 | 7.10 |
| exponential tail above q95 (the `drift_refine` recipe; far too conservative once ξ < 0) | 13.05 | 10.10 | 12.83 | 9.05 |
| Gaussian reference (mean + 5.72 sd) | 9.15 | 5.85 | 9.18 | 5.64 |

The tail is lighter than exponential: ξ ≈ −0.1, with bootstrap 95% intervals of −0.18 to −0.03, which exclude 0. An exponential fitted at q95 therefore overstates the far tail by 3.6–3.9 z. **The pre-registered rule for phase 2:**
1. Re-run this null on the downloaded pages. Use synthetic B3- and B1-part-2-shaped ciphers over the real issues, so every candidate is a non-key.
2. Fit a GPD above q99.
3. Threshold the scan at the bootstrap upper-95% GPD threshold for the actual K.
4. The statistic is rz (see below).

**Why rz.** The calibration below compared two statistics: z_ref, and rz (z_ref standardized within its own issue). For B3, rz's power was equal or higher in every condition, by up to 0.31. For B1 part 2 the two statistics were within 0.03 of each other.
- At B3, r = 0.03, power at the pre-registered threshold was 0.75 with rz against 0.53 with z_ref.
- Standardizing within the issue removes text-to-text differences in how well a flexible profile can fit noise. In a first test on three texts, the null mean of z_ref ranged from 3.1 to 3.7.
- Those differences matter more for real newspapers, whose OCR quality varies by title and year.
- rz was chosen on calibration data only. No newspaper text exists locally.

At K = 3.4 M or 6.8 M (both hyphen conventions, and both numeral conventions), the rz threshold rises to 7.45 for B3. That costs 0–0.12 of power (§4).

**Does the null depend on the noise rate?** Two smaller nulls were run, 100 issues each (about 34 k candidates per target): one with no OCR noise and one at r = 0.12, g = 0.17.
- The empirical distribution of rz is the same at all three rates, out to the 0.999 quantile:

| B3 rz | r = 0 | r = 0.05 | r = 0.12 |
|---|---|---|---|
| q99 | 2.62 | 2.62 | 2.63 |
| q99.9 | 3.64 | 3.59 | 3.58 |

  B1 part 2 is the same, with q99.9 of 3.23, 3.29 and 3.26.
- Only z_ref's mean moves, from 3.42 to 3.58 to 3.71 for B3. This is a further reason to use rz.
- The thresholds extrapolated from these small nulls scatter widely, from 5.2 to 7.6 for B3, with bootstrap 90% intervals as wide as 5.5–10.9. A 35 k-candidate null is too small to pin the tail at 1.7 M.
- Phase 2's null therefore uses at least the 138 k candidates used here. Twenty per cent of the real issues gives about 340 k.

## 4. Power against the OCR indel rate (keys injected into OCR-noised text)

**Setup.** Each trial does the following:
1. Takes a 24,000-word issue-sized slice of a host text: 77 local period texts plus 60 books from a different Hugging Face shard than the null's.
2. Draws English plaintext from another text.
3. Numbers the key Beale's way, with marker slips at the Declaration's rate (0.062 per 10-word interval; mix +1 60%, −1 20%, +10 15%, −10 5%, as in `drift_refine`).
4. Encodes with the target's own number distribution.
5. Applies OCR noise to the whole issue at indel rate r (events per true word) and initial-misread rate g.
6. Runs the **full strided scan of the issue**, exactly as the real scan will.

The key counts as found when the best candidate whose decode is at least 25% plaintext reaches the threshold. There are 40 keys per row, so the standard error is about ±0.07.

Comparison columns:
- the exact-count scan (z ≥ 7 at the best start within ±12 of the true one);
- `drift_refine` at that start, with its K = 180 k threshold, or z ≥ 7.

"Letters right" is the share of decoded letters equal to the plaintext: at the true start for a constant offset, and after refinement.

**B3 (618 numbers, largest 975)**

| r | g | Letters right: exact start → refined | Key recovered (≥ 25% right) | rz median | **Power: rz ≥ GPD up95, K = 1.7 M (pre-registered)** | rz ≥ GPD point | rz, K = 6.8 M | z_ref ≥ GPD up95 | Exact scan z ≥ 7 | `drift_refine` |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0.55 → 0.93 | 1.00 | 12.1 | **0.93** | 0.97 | 0.90 | 0.93 | 0.40 | 0.95 |
| 0.01 | 0.09 | 0.39 → 0.85 | 1.00 | 8.4 | **0.85** | 0.93 | 0.72 | 0.68 | 0.00 | 0.60 |
| 0.02 | 0.09 | 0.29 → 0.79 | 0.98 | 8.2 | **0.72** | 0.82 | 0.70 | 0.53 | 0.00 | 0.57 |
| 0.03 | 0.09 | 0.22 → 0.76 | 0.95 | 7.9 | **0.75** | 0.78 | 0.65 | 0.53 | 0.00 | 0.25 |
| 0.05 | 0.09 | 0.18 → 0.66 | 0.93 | 6.2 | **0.28** | 0.50 | 0.22 | 0.23 | 0.00 | 0.15 |
| 0.08 | 0.09 | 0.14 → 0.59 | 0.88 | 5.9 | **0.20** | 0.45 | 0.18 | 0.05 | 0.00 | 0.00 |
| 0.12 | 0.09 | 0.13 → 0.42 | 0.70 | 2.5 | **0.03** | 0.03 | 0.03 | 0.00 | 0.00 | 0.00 |
| **low bracket** 0.02 | 0.03 | 0.26 → 0.85 | 1.00 | 9.8 | **0.85** | 0.88 | 0.85 | 0.70 | 0.03 | 0.57 |
| **high bracket** 0.12 | 0.17 | 0.15 → 0.31 | 0.55 | 0.5 | **0.00** | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| 0.05, no Beale slips | 0.09 | 0.21 → 0.80 | 0.98 | 8.2 | **0.88** | 0.90 | 0.85 | 0.57 | 0.00 | 0.20 |

The central bracket (r = 0.05, g = 0.09) is the 0.05 row.

**B1 part 2 (314 numbers, largest 2,906; 90% ≤ 824)**

| r | g | Letters right: exact start → refined | Key recovered | rz median | **Power (pre-registered)** | rz ≥ GPD point | rz, K = 6.8 M | z_ref ≥ GPD up95 | Exact scan z ≥ 7 | `drift_refine` |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0.41 → 0.80 | 1.00 | 7.2 | **0.55** | 0.70 | 0.53 | 0.55 | 0.10 | 0.62 |
| 0.01 | 0.09 | 0.24 → 0.63 | 0.93 | 4.1 | **0.12** | 0.23 | 0.07 | 0.12 | 0.00 | 0.10 |
| 0.02 | 0.09 | 0.24 → 0.48 | 0.78 | 2.8 | **0.05** | 0.07 | 0.05 | 0.07 | 0.00 | 0.00 |
| 0.03 | 0.09 | 0.21 → 0.47 | 0.78 | 2.0 | **0.00** | 0.05 | 0.00 | 0.03 | 0.00 | 0.00 |
| 0.05 | 0.09 | 0.16 → 0.29 | 0.48 | < 0 | **0.00** | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 0.08 / 0.12 / high bracket | | ≤ 0.23 | ≤ 0.35 | < 0 | **0.00** | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| low bracket 0.02 | 0.03 | 0.28 → 0.61 | 0.88 | 4.4 | **0.15** | 0.28 | 0.15 | 0.17 | 0.00 | 0.05 |
| 0.05, no Beale slips | 0.09 | 0.20 → 0.40 | 0.65 | 1.5 | **0.00** | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

**Reading the tables.**
1. **The matcher works where the earlier tools stop.**
   - From r = 1%, the exact-count scan never reaches z 7.
   - `drift_refine` falls from 0.60 at 1% to 0.25 at 3%.
   - The OCR matcher holds B3 at 0.72–0.85 up to 3%.
   - At the true start it raises the share of letters right from 0.18–0.39 to 0.66–0.85.
2. **B3 has a cliff between 3% and 5%.**
   - Most keys are still recovered at 5% (93% have ≥ 25% of letters right, mean 66%). But their rz (median 6.2) falls below a threshold that must hold over 1.7 M candidates (7.14).
   - Without Beale's marker slips, B3 at 5% keeps power 0.88. The ±10 marker slips and the OCR random walk together are what the search cannot untangle.
3. **B1 part 2 is not testable on newspaper OCR.**
   - It has 314 letters spread over up to 2,906 words, about one letter per 9 key words.
   - At 1% OCR noise that leaves about 11 letters between word-count events, too few to place each segment.
   - A newspaper null therefore says nothing about B1 part 2. This is "too weak to decide" under the acceptance rule.
4. **Acceptance-rule status, if phase 2 finds nothing.**
   - B3 closes at r ≤ 1% (power ≥ 0.80), or at 2% if initial misreads are as rare as 3% (low bracket, 0.85).
   - It is evidence against at about 2–3% (power 0.72–0.75).
   - It is too weak to decide at about 5% or more.
   - Phase 2 assigns each title and year its measured r and reports the status accordingly.

## 5. B2 control: the Declaration buried in OCR noise

**Setup.**
1. B2's key, the Declaration, was inserted at word 8,001 of a 25,300-word issue cut from the Federalist (`pg1404`). It was inserted two ways:
   - as Beale numbered it, using his own letters (including 811 = y and 1005 = x);
   - as the plain word count of the Wikisource text, where Beale's 5 slips appear as offsets.
2. The whole issue was OCR-noised: 10 noise seeds per rate.
3. The issue was scanned in full with B2 (763 numbers).

B2's threshold comes from its own null: 100 non-Declaration issues, 34,508 candidates, rz GPD point 6.14, bootstrap upper 95% **7.98**. Texts that print the Declaration were excluded from the null. The threshold is higher than B3's because the null sample is smaller.

"Found" means two things: the issue's top candidate is B2 at its true start (± 3 words, with at least 25% of letters right), **and** its rz reaches 7.98.

| r | g | Letters right at true start, exact count (Beale's numbering / plain count) | Top candidate is B2 at its true start | Letters right after refinement | **Found at the family-wise threshold** (Beale / plain) |
|---|---|---|---|---|---|
| 0 | 0 | 0.99 / 0.59 | 10/10 / 10/10 | 0.99 / 0.93 | **1.0 / 1.0** |
| 0.01 | 0.09 | 0.61 / 0.48 | 10/10 / 10/10 | 0.88 / 0.82 | **1.0 / 0.6** |
| 0.02 | 0.09 | 0.37 / 0.38 | 10/10 / 10/10 | 0.88 / 0.78 | **0.9 / 0.7** |
| 0.03 | 0.09 | 0.39 / 0.37 | 10/10 / 10/10 | 0.86 / 0.78 | **0.8 / 0.5** |
| 0.05 | 0.09 | 0.20 / 0.22 | 9/10 / 10/10 | 0.78 / 0.70 | **0.4 / 0.3** |
| 0.08 | 0.09 | 0.16 / 0.18 | 8/10 / 8/10 | 0.55 / 0.54 | **0.1 / 0.0** |
| 0.12 | 0.09 | 0.15 / 0.16 | 1/10 / 5/10 | 0.18 / 0.36 | **0.0 / 0.0** |
| low bracket 0.02 | 0.03 | 0.44 / 0.40 | 10/10 / 10/10 | 0.94 / 0.87 | **1.0 / 0.9** |
| high bracket 0.12 | 0.17 | 0.15 / 0.16 | 4/10 / 4/10 | 0.28 / 0.27 | **0.0 / 0.0** |

**Reading.**
- **Up to 3% OCR noise the control holds.** B2 is the top candidate of its issue at its true start in 10 of 10 runs at every rate up to 3%, for both numberings. Refinement takes the share of letters right from 0.37–0.61 back to 0.78–0.88.
  - Under Beale's own numbering it clears the family-wise threshold in 80–100% of runs.
  - Under the plain count, which adds his 5 slips, it does so in 50–70%.
- **At 5% it is still on top in 19 of 20 runs, but clears the 1.7 M-candidate threshold in only 3–4 of 10.** That is the same cliff as B3's.
- At 8–12% the control fails.

## 6. What exists: Virginia newspapers 1815–1825 on Chronicling America

Sources:
- the loc.gov JSON API: 33 requests, at least 8 s apart;
- about 55 HEAD requests to tile.loc.gov and chroniclingamerica.loc.gov;
- the Hugging Face tree API and datasets-server.

All responses are cached in `data/derived/newspapers/meta/`.

**Totals.** For Virginia 1815–1825 the API lists 26 title records, 5,261 issues and **20,957 pages** with full text.
- The "5,287 Virginia pages" figure in the lessons report counts issues plus title records, not pages.
- Lynchburg *Virginian*: 1,358 pages, not about 345.
- Richmond *Enquirer*: 4,052 pages, not 1,018.
- *Herald of the Valley*: 160 pages, not 41.
- 20 titles have pages in range. Six title records have none: *Lynchburg Star*, Staunton *Spectator*, *The Mirror* (Fincastle, 1825–29), *Winchester Virginia Republican*, *Watchman and Observer* and *Clinch Valley News*.
- There are no Lynchburg pages before the *Virginian* began in 1822.

| Title (LCCN) | Pages | Issues | Pages by year |
|---|---|---|---|
| **The Virginian, Lynchburg** (sn85027015) | **1,358** | 343 | 1822: 168, 1823: 402, 1824: 390, 1825: 398 |
| **Richmond Enquirer** (sn84024735) | **4,052** | 1,017 | 1815: 132, 1816: 476, 1817: 422, 1818: 450, 1819: 458, 1820: 460, 1821: 464, 1822: 180, 1823: 284, 1824: 468, 1825: 258 |
| The Enquirer, Richmond (sn84024736) | 300 | 75 | 1815: 300 |
| **Herald of the Valley, Fincastle** (sn83026162) | **160** | 40 | 1822: 64, 1823: 96 |
| Fincastle Mirror (sn86071587) | 320 | 81 | 1823: 90, 1824: 202, 1825: 28 |
| Constitutional Whig, Richmond (sn83045110) | 635 | 159 | 1824: 346, 1825: 289 |
| Virginia Argus, Richmond (sn84024710) | 717 | 179 | 1815: 397, 1816: 320 |
| Intelligencer & Petersburg Commercial Advertiser (sn84024505) | 302 | 75 | 1825: 302 |
| Central Gazette, Charlottesville (sn85025230) | 42 | 12 | 1824: 8, 1825: 34 |
| Winchester Gazette (sn84025997) | 334 | 85 | 1815–24 |
| Winchester Republican (sn84024627) | 152 | 38 | 1821–23 |
| Harpers-Ferry Free Press (sn84037834) | 304 | 77 | 1821–24 |
| Norfolk Gazette and Publick Ledger (sn85025815) | 994 | 249 | 1815: 560, 1816: 434 |
| Alexandria Gazette, Commercial and Political (sn84024014) | 2,645 | 663 | 1815–17 |
| Alexandria Gazette & Daily Advertiser (sn83026170) | 5,194 | 1,302 | 1817–22 |
| Alexandria Gazette & Advertiser (sn85025001) | 1,448 | 364 | 1822–24 |
| The Alexandria Gazette (sn86071520) | 120 | 30 | 1822 |
| Phenix Gazette, Alexandria (sn85025006) | 626 | 157 | 1825 |
| The Alexandria Herald (sn84024513) | 1,022 | 257 | 1816–25 |
| The Alexandrian (sn84038753) | 232 | 58 | 1820–21 |

## 7. Routes compared (`data/raw/newspapers.planned_manifest.tsv`)

| Route | What | Files / requests | Exact size | Time at a polite rate | Coverage of the 20,957 pages | Text form |
|---|---|---|---|---|---|---|
| **A. Chronicling America per-page OCR** (tile.loc.gov text service, `&full_text=1`) | one JSON per page | 20,957 pages + 34 listing calls = **20,991 requests** | ≈ 635 MB (estimate: 20 HEAD samples, 15–56 KB per page, mean 26.8 KB) | **5.9 h** at 1 request/s (limit is 150/min) | all | page text; line structure not confirmed |
| **B. Chronicling America batch OCR archives** (`chroniclingamerica.loc.gov/data/ocr/<batch>.tar.bz2`, listed on the loc.gov Datasets page) | 11 batch archives holding `ocr.txt` + ALTO `ocr.xml` per page | **11 requests** | **10,361,041,427 B** (LoC listing, each confirmed by HEAD; sha256 published) | ≈ 0.6 h at an assumed 5 MB/s | all: 20,957 of the 73,261 pages in those batches | ALTO: lines, hyphen marks, word confidence |
| **C. American Stories** (`dell-research-harvard/AmericanStories`, `faro_1815…1825.tar.gz`) | 11 per-year scan-level JSON archives (all U.S. titles) | **11 requests** | **689,369,062 B** (HF tree API, LFS sha256) | < 1 min from HF | **unknown, probably poor**: the article-level release has **0** articles from the 20 Virginia LCCNs in each of 1815, 1816, 1818, 1819 and 1821–1825; the server did not answer for 1817 and 1820. In 1823, for example, the release holds 1,113 articles for the whole country, 953 of them from one Delaware paper; ads and tables are never transcribed; illegible regions are not OCR'd | re-OCR (EffOCR, lower CER); article boxes |

Per-batch detail (B):

| Batch | In-range pages / batch pages | Bytes |
|---|---|---|
| vi_greenjackets_ver02 | 5,207 / 8,492 | 805,860,371 |
| vi_hops_ver01 | 4,826 / 6,751 | 804,094,876 |
| vi_mudhens_ver02 | 4,352 / 4,836 | 1,074,466,798 |
| vi_alpina_ver01 | 1,764 / 9,685 | 956,664,000 |
| vi_naturals_ver01 | 1,394 / 11,482 | 2,367,980,473 |
| vi_dartmoor_ver03 (the Lynchburg *Virginian*) | 1,358 / 9,852 | 2,116,264,379 |
| vi_otters_ver02 | 1,022 / 9,177 | 1,101,639,683 |
| vi_eterna_ver01 | 384 / 7,486 | 718,556,223 |
| vi_jumboshrimp_ver01 | 334 / 4,748 | 371,944,492 |
| wvu_palmer_ver02 | 304 / 724 | 41,056,636 |
| vi_nomos_ver01 | 12 / 28 | 2,513,496 |

**Terms.**
- **Library of Congress.** It believes Chronicling America newspapers are in the public domain or have no known copyright restrictions. Newspapers over 95 years old are public domain in full (item `rights` field).
- **loc.gov API limits.** JSON API 20/min; text, image and storage services 150/min; exceeding them brings a 1 h block.
- **American Stories.** CC-BY-4.0; cite Dell et al. 2023.

**Recommendation: route B, the Chronicling America batch OCR archives.**
1. **Complete coverage.** It holds every digitized page, advertisements and legal notices included. Any printed text could have served as a key.
2. **Line structure.** ALTO gives text lines, line-end hyphen marks and word confidences, so line-end hyphens can be rejoined before counting. Unrejoined hyphens would add an estimated 1.5–3% to the indel rate, which on §4's curve is the difference between "closed" and "too weak".
3. **Politeness and verifiability.** Only 11 requests are needed, through the bulk channel LoC provides for this purpose, with exact sizes and published sha256 checksums. Route A needs about 21,000 requests over 6 hours.
4. **Cost.** 10.4 GB is downloaded, of which about 29% is in range. Only the in-range pages are extracted into a compact token file; the archives can be deleted afterwards (710 GB free).

Route A is the fallback if 10 GB is unwelcome: about 635 MB (estimated), 20,991 requests, 5.9 h at 1 request/s. It would first need one check that the `full_text` output keeps line breaks.

Route C is not recommended as the primary source. It is a cheap optional second OCR for criterion A5, after a coverage check on one year: `faro_1823.tar.gz`, 72,684,462 bytes.

## 8. Phase 2 procedure (pre-registered; runs only after the download is approved)

1. **Download** the approved files.
   - Verify each file's sha256.
   - Keep the archives under `data/raw/newspapers/`.
2. **Extract** only the 20,957 in-range pages (matched by LCCN and date).
   - Text order follows ALTO TextBlock and TextLine order.
   - A line-final word marked as hyphenated (`HYP`, or a trailing "-") is joined to the next line's first word.
   - One text is made per issue, with pages in sequence order.
   - Tokenization uses m6's v3 tokenizer, under the 2 hyphen conventions × 2 numeral conventions (M8.4b).
3. **Measure the real OCR error rates** for each title and year, by aligning OCR passages against clean texts of the same words that the papers reprinted:
   - the Declaration in July issues;
   - presidential messages and acts of Congress;
   - Bible verses and well-known verse.
   - The alignment is word-level. It counts splits, merges, drops, insertions and wrong initials per true word.
   - Each title and year is then placed on the power curve of §4.
4. **Calibrate the null on the real pages.**
   - Run the full scan with B3-shaped synthetic ciphers: the same number distributions, English plaintext from non-newspaper books.
   - Use about 20% of the issues, drawn at random.
   - Fit the GPD above q99 and fix the threshold at the bootstrap upper 95% for the actual K. K counts every window, convention and target.
5. **Positive control on the real pages.** Insert B3-shaped keys into OCR text by re-noising clean passages at the measured rates. They must be found at the measured power.
6. **Scan B3** over every issue. B1 part 2 is out of scope: it was declared "too weak to decide" in advance (coordinator decision, 2026-12-04).
   - Statistic: rz.
   - Hits are triaged under `results/acceptance_rule.md`, in order: tags, A4, by-eye read, A2 held-out halves, A3.
   - A5's second copy is an independent OCR of the same page: the other Chronicling America route, American Stories where it covers the page, or a fresh OCR of the page image.
7. **Report** a find, or a status per title and year.
   - **Closed** only where the measured word-count error rate is about 1% or less.
   - Otherwise "evidence against" or "too weak to decide", per acceptance rule section C at the measured rate.
   - Coverage is stated in every case.

## 9. Caveats

- **Synthetic OCR.** The noise model is a stand-in.
  - Real OCR errors cluster in bad lines, columns and pages rather than falling independently per word. Clustering probably helps the matcher (long clean runs between bad patches), but this is untested.
  - Column mix-ups and reading-order errors are not modeled. Phase 2 measures the real rates and can re-noise clean text with the measured clustering.
- **Plaintext.** Synthetic plaintexts are 19th-century prose. B3 is claimed to be names and residences, which carry less n-gram signal. Power for a register-like plaintext would be lower.
- **The null comes from book text, not newspapers.** Phase 2 recalibrates on the real pages before scoring.
- **Extrapolation.** The family-wise thresholds extrapolate from about 135 k null candidates to 1.7 M, a factor of 12, with a fitted light tail. The bootstrap upper-95% threshold allows for fit uncertainty but not for a different tail form.
- **What the matcher does not attempt.**
  - It assumes the key is a contiguous run of an issue's text in OCR reading order.
  - Keys spanning issues, or numbered across a page's columns in a different order, are not covered.
- **Search choices.** Penalties were set on one pilot (B3, r = 0.05) and then frozen. The B3 result at 5% with and without Beale's slips (0.28 against 0.88) suggests the marker-slip cost (30) could be retuned. Any retuning must be done, and the null re-run, before phase 2 scores anything.
- **Sample size.** Each power cell has n = 40 (standard error about ±0.07).
- **Out-of-range pages.** Chronicling America has no Lynchburg paper before the *Virginian* begins in 1822. 1880s Lynchburg papers, which the anachronism result favors, are not on Chronicling America (see the lessons report, Tier C).

## 10. Files and commands

- `beale/newspapers.py`: noise simulator, matcher, scan, calibration.
  - `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers null --rate 0.05 --n-issues 400 --n-hf 100` (26 min)
  - `… power --n-trials 40 --n-hf 60` (40 min)
  - `… b2 --n-trials 10 --n-issues 100 --n-hf 40`
- `beale/newspapers_manifest.py`: `query` (loc.gov, 8 s between requests), `heads`, `write`. Metadata is cached in `data/derived/newspapers/meta/`.
- `results/newspapers.json` holds:
  - `summary`: the pre-registered rule, thresholds, power, the B2 control and manifest totals;
  - the null fits: `null_r0.05`, `null_r0`, `null_r0.12`;
  - the raw `power` and `b2_control` runs.
- In `data/derived/newspapers/`:
  - per-trial rows: `power_rows.json`, `b2_rows.json`;
  - null samples: `null_*.npz`;
  - power under the pre-registered thresholds: `power_final_tables.json`.
- `data/raw/newspapers.planned_manifest.tsv`: 42 rows.
  - Route A: 20 rows, one per title. Sizes there are estimates, as its `size_source` column says.
  - Route B: 11 rows, one per batch, with exact sizes and sha256.
  - Route C: 11 rows, one per year, with exact sizes and LFS sha256.
