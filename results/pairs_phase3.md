Status: phase 2 done (2026-12-08). M8.70, H288. 26 Wikisource works fetched with approval; 25 pairs aligned and accepted (19 primary, 3 moderate, 3 suspect); power measured. Phase 1 text is kept below the line.

# Further keyed edition pairs printed 1815-1849: drift and power (phase 2)

## Where we landed

- **25 of the 26 candidate pairs passed the frozen acceptance rule** (70% of the period body in aligned runs, 20,000 aligned words, one pair per work and Gutenberg id). The one failure is R20 (Sketches by Boz): 0.591 of the body in aligned runs. R09 (Twice-Told Tales) passed narrowly at 0.701. With M8.68's 31 primary pairs the 1800-1849 row holds **50 primary pairs** (53 with the 3 moderate pairs, 56 with the 3 suspects as well).
- **The new pairs drift less than M8.68's** (median pair 0.034 against 0.048 for M8.68's 14 primary pairs; the 31-pair row's median is 0.029). Pooled drift of the 19 new primary pairs is 0.0388 events per 10 words (median pair 0.0336; share of pairs above Beale's 0.062: 0.105), against 0.0633 for the 31 (median 0.0293); the 50-pair row is 0.0511.
- **Drift power for 1800-1849, B3 (headline cell period/names/doi), restated row of 50 primary pairs:** arm A 50 pairs, 92/200 = 0.460 (0.375 to 0.550), straddles too weak to decide / evidence against; arm B 50 pairs, 249/600 = 0.415 (0.362 to 0.468), too weak to decide. The arm B band is now determined at too weak to decide; arm A still straddles the 0.50 edge (0.375 to 0.550). **No band moves**: the 50-pair rate differs from the 31-pair rate by +0.041 (arm A) and -0.007 (arm B), under the 0.10 rule.
- **B1 part 2, 50 pairs:** arm A 50 pairs, 12/200 = 0.060 (0.030 to 0.102), too weak to decide; arm B 50 pairs, 28/600 = 0.047 (0.032 to 0.067), too weak to decide. Determined at too weak to decide in both arms; usable alone: yes.
- **New primary pairs alone, B3:** arm A 40/76 = 0.526 (0.382 to 0.671), straddles too weak to decide / evidence against; arm B 92/228 = 0.404 (0.342 to 0.469), too weak to decide. B1 part 2: arm A 5/76 = 0.066 (0.026 to 0.145), too weak to decide; arm B 12/228 = 0.053 (0.030 to 0.090), too weak to decide.
- **Difference of the new primary pairs from the 31 (headline cell, pair-clustered 95%):** B3 arm A +0.107 (-0.070 to +0.289), no difference found; B3 arm B -0.018 (-0.116 to +0.084), no difference found; B1 part 2 arm A +0.009, arm B +0.010, no difference found.
- **What would settle B3 for 1800-1849.** Arm B (rate 0.415, nearest edge 0.50) would be clear of the edge at about 21 pairs at the observed spread, so it is already determined with 50. Arm A (rate 0.460, gap 0.04 to the edge) would need about 242 pairs at the observed spread: it will not settle by adding pairs of this kind (descriptive, normal approximation, not a promise).

## Pre-registration

Plan, classes, acceptance rule, seeds (power 2026120872, bootstrap 2026120873, difference 2026120874) and decision rules were frozen in `data/derived/pairs_phase3/frozen.json` (plan in `beale/m870_align.py`, `PLAN`) at **2026-12-08T14:32:07**, plan hash `887f84779a241f11f100945e1bdabf25d6da5a4e525909bddce175b3e1149da3`, committed (e4d1d50) before any alignment or power trial. The gate (the restated 31-pair row reproduces M8.68's stored counts) passed: B3 arm A 52/124 and arm B 157/372, B1 part 2 arm A 7/124 and arm B 16/372.

## Fetch

26 works, 46 scans, 16,391 of 16,391 Page: pages, none missing, by the MediaWiki API (generator=allpages, 50 pages per request), 347 requests 6 s apart, curl, generic User-Agent, TLS on; the fetch was run by the coordinating session after approval. Log: `data/raw/pairs_phase3.fetched.tsv`; files `data/raw/pairs_phase3/` (untracked). 22,649,185 bytes of wikitext; 26,229,232 response bytes (the manifest's API lengths summed to 21,197,746 and its estimate of the response was 29.4 MB). Catalog row S83.

## Acceptance, per pair

| pair | work | year | class | share in runs | body words | events/10 words (h1) | accepted |
|---|---|---|---|---|---|---|---|
| R01 | Oliver Twist | 1838 | primary | 0.962 | 161052 | 0.1047 | yes |
| R02 | Nicholas Nickleby | 1839 | primary | 0.9856 | 325405 | 0.0374 | yes |
| R03 | Martin Chuzzlewit | 1844 | primary | 0.9904 | 336442 | 0.0347 | yes |
| R04 | Pictures from Italy | 1846 | primary | 0.9936 | 72594 | 0.0196 | yes |
| R05 | Vanity Fair | 1848 | primary | 0.9881 | 304938 | 0.027 | yes |
| R06 | Jane Eyre | 1847 | primary | 0.9937 | 186218 | 0.0218 | yes |
| R07 | Wuthering Heights | 1847 | primary | 0.9859 | 116676 | 0.0395 | yes |
| R08 | Shirley | 1849 | primary | 0.9937 | 215599 | 0.0243 | yes |
| R09 | Twice-Told Tales | 1837 | primary | 0.7011 | 69435 | 0.0243 | yes |
| R10 | A Week on the Concord and Merrimack Rivers | 1849 | primary | 0.9879 | 114522 | 0.0425 | yes |
| R11 | Guy Mannering | 1815 | primary | 0.9767 | 159410 | 0.0942 | yes |
| R12 | Kenilworth | 1821 | primary | 0.9831 | 137333 | 0.0457 | yes |
| R13 | Eugene Aram | 1832 | primary | 0.9922 | 155530 | 0.0113 | yes |
| R14 | Paul Clifford | 1830 | primary | 0.9806 | 169329 | 0.0489 | yes |
| R15 | Crotchet Castle | 1831 | primary | 0.9899 | 36867 | 0.0336 | yes |
| R16 | Maid Marian | 1822 | primary | 0.9935 | 35532 | 0.0256 | yes |
| R17 | The Spirit of the Age | 1825 | primary | 0.9972 | 79317 | 0.0097 | yes |
| R18 | Democracy in America | 1835 | primary | 0.884 | 218832 | 0.0309 | yes |
| R19 | On the Economy of Machinery and Manufactures | 1846 | primary | 0.9519 | 102537 | 0.0449 | yes |
| R20 | Sketches by Boz | 1836 | moderate | 0.5914 | 77379 | 0.0768 | no: share of the period body in aligned runs 0.591 is under 0.7 |
| R21 | Essays | 1841 | moderate | 0.9389 | 37876 | 0.1119 | yes |
| R22 | Poems | 1847 | moderate | 0.8889 | 23494 | 0.0489 | yes |
| R23 | The Bride of Lammermoor | 1819 | moderate | 0.9818 | 102754 | 0.0449 | yes |
| R24 | A Christmas Carol | 1843 | suspect | 0.9952 | 28594 | 0.0199 | yes |
| R25 | Agnes Grey | 1847 | suspect | 0.9875 | 68355 | 0.0513 | yes | us-english: ok
| R26 | Valperga | 1823 | suspect | 0.9981 | 156910 | 0.0068 | yes |

## Power (headline cell period/names/doi, 12 units per pair and target)

| group | target | arm A | arm B |
|---|---|---|---|
| new primary alone (19 pairs) | B3 | 40/76 = 0.526 (0.382 to 0.671), straddles too weak to decide / evidence against | 92/228 = 0.404 (0.342 to 0.469), too weak to decide |
| new primary alone (19 pairs) | B1_part2 | 5/76 = 0.066 (0.026 to 0.145), too weak to decide | 12/228 = 0.053 (0.030 to 0.090), too weak to decide |
| moderate alone (3 pairs) | B3 | 3/12 = 0.250 (0.000 to 0.532), straddles too weak to decide / evidence against | 5/36 = 0.139 (0.000 to 0.333), too weak to decide |
| moderate alone (3 pairs) | B1_part2 | 0/12 = 0.000 (0.000 to 0.242), too weak to decide | 0/36 = 0.000 (0.000 to 0.096), too weak to decide |
| suspects alone (3 pairs) | B3 | 7/12 = 0.583 (0.250 to 1.000), straddles too weak to decide / evidence against / closed | 21/36 = 0.583 (0.417 to 0.729), straddles too weak to decide / evidence against |
| suspects alone (3 pairs) | B1_part2 | 3/12 = 0.250 (0.089 to 0.532), straddles too weak to decide / evidence against | 5/36 = 0.139 (0.061 to 0.287), too weak to decide |
| new primary + moderate (22 pairs) | B3 | 43/88 = 0.489 (0.364 to 0.625), straddles too weak to decide / evidence against | 97/264 = 0.367 (0.295 to 0.439), too weak to decide |
| new primary + moderate (22 pairs) | B1_part2 | 5/88 = 0.057 (0.023 to 0.126), too weak to decide | 12/264 = 0.045 (0.026 to 0.078), too weak to decide |

## Restated 1800-1849 rows

| row | target | arm A | arm B |
|---|---|---|---|
| restated 1800-1849, M8.68's 31 (reproduced) | B3 | 31 pairs, 52/124 = 0.419 (0.315 to 0.524), straddles too weak to decide / evidence against | 31 pairs, 157/372 = 0.422 (0.347 to 0.500), straddles too weak to decide / evidence against |
| restated 1800-1849, M8.68's 31 (reproduced) | B1_part2 | 31 pairs, 7/124 = 0.057 (0.016 to 0.112), too weak to decide | 31 pairs, 16/372 = 0.043 (0.021 to 0.069), too weak to decide |
| 31 + 19 new primary = 50 | B3 | 50 pairs, 92/200 = 0.460 (0.375 to 0.550), straddles too weak to decide / evidence against | 50 pairs, 249/600 = 0.415 (0.362 to 0.468), too weak to decide |
| 31 + 19 new primary = 50 | B1_part2 | 50 pairs, 12/200 = 0.060 (0.030 to 0.102), too weak to decide | 50 pairs, 28/600 = 0.047 (0.032 to 0.067), too weak to decide |
| 50 + 3 moderate = 53 | B3 | 53 pairs, 95/212 = 0.448 (0.368 to 0.533), straddles too weak to decide / evidence against | 53 pairs, 254/636 = 0.399 (0.346 to 0.453), too weak to decide |
| 50 + 3 moderate = 53 | B1_part2 | 53 pairs, 12/212 = 0.057 (0.028 to 0.096), too weak to decide | 53 pairs, 28/636 = 0.044 (0.030 to 0.063), too weak to decide |
| 53 + 3 suspects = 56 | B3 | 56 pairs, 102/224 = 0.455 (0.375 to 0.540), straddles too weak to decide / evidence against | 56 pairs, 275/672 = 0.409 (0.357 to 0.463), too weak to decide |
| 53 + 3 suspects = 56 | B1_part2 | 56 pairs, 15/224 = 0.067 (0.036 to 0.107), too weak to decide | 56 pairs, 33/672 = 0.049 (0.034 to 0.068), too weak to decide |

Editions to 1849 (arm A), 50-pair base: B3 114 pairs, 169/456 = 0.371 (0.318 to 0.425), too weak to decide; B1 part 2 114 pairs, 19/456 = 0.042 (0.024 to 0.064), too weak to decide.

## Deviations and cautions

- R20 (Sketches by Boz) failed acceptance (volume 2 and the second series are only partly transcribed), as phase 1 warned.
- R09 (Twice-Told Tales, 1837) passed with 0.701 of the period body in runs, a hair over the 0.70 line; the 1837 first collection against the larger later Gutenberg collection.
- The suspect pairs (R24 to R26) drift least (pooled 0.020), consistent with two keyings of one printing; they stay in their own row and the primary row excludes them. The moderate pairs are 3 pairs and are not banded alone (too thin).
- Wikisource text is proofread from OCR, not retyped. The M8.68 pairs drifted more (median 0.048) than these (median 0.034), so the pair-to-pair spread in the 50-pair row is large (B3 arm A pair spread 0.32).
- For R01, R11 and R24 one Gutenberg copy was aligned (730, 5355, 46), fixed in the plan before any alignment; the other copies of those works were not used.
- Wikimedia asks for contact details in the User-Agent; the project sends none.

## Method and files

`beale/m870_pairs_phase3.py` (phase 1), `beale/m870_fetch.py` (fetch), `beale/m870_align.py` (texts, freeze, align, accept, power, analyze). Data: `data/derived/pairs_phase3/` (`pairs.json`, `align.jsonl`, `power/trials.jsonl` with 600 units, `analysis.json`, `text_stats.json`, `run.log`); `results/pairs_phase3.json`; catalog row S83.

---

Phase 1 report, kept unchanged:

# Further keyed edition pairs printed 1800-1849: candidates and a download manifest (phase 1)


## Where we landed

- **26 new candidate pairs: 19 primary, 4 moderate, 3 suspect.** Each is a dated 1800-1849 printing proofread on Wikisource from page scans (Wikisource pages at proofread or validated level) against a second keying already held in the Gutenberg collection, so the Gutenberg side costs nothing. With the 31 primary pairs of M8.68 the 1800-1849 row would reach 50 if all 19 primary pairs are accepted, and 54 with the 4 moderate pairs; the brief aimed at about 56. The 3 suspect pairs would form their own row, as in M8.68.
- **The fetch:** 26 works, 16,391 Page: pages, **21,197,746 bytes** of wikitext by the API's own page lengths (21.2 MB). The real response is larger: M8.68's API lengths undercounted its fetch by a factor of 1.385 (14,114,825 listed, 19,544,675 received), which puts this fetch near **29.4 MB** of response. 337 API requests (50 pages each), at least 6 s apart (about 35 minutes). Terms: CC BY-SA 4.0 for the Wikisource transcriptions; the printed books are public domain. No other download is needed.
- **Sizes are wikitext, not final text,** as in M8.68. The manifest is `data/raw/pairs_phase3.planned_manifest.tsv` (one row per pair: id, title, year, class, source URLs of the Index pages, page count, proofread share, exact API bytes, estimated response bytes, requests, held Gutenberg ids, license, notes).

## Rules the candidates were screened against

The frozen acceptance rule of `results/pairs_more.md` applies unchanged at phase 2 (70% of the period body in aligned runs, 20,000 aligned words, one pair per work and Gutenberg id; printed 1800-1849). Screens applied here, on metadata only:

1. A dated 1800-1849 printing named on the scan's Index page (Year field), not a later reprint.
2. At least 70% of its pages at level 3 (proofread) or 4 (validated). Pages at level 1 are raw OCR, not a keying: this dropped Dombey and Son (1848; 558 of 743 pages at level 1), the Book of Mormon (1830; 379 of 598) and Prescott's Ferdinand and Isabella (1846; about 90% at level 1).
3. A held Gutenberg copy of 20,000 words or more of the same work. This dropped the Excursion (1814), Irish Melodies (1821) and the Lay of the Last Minstrel (1805), whose scans are well proofread but have no held copy.
4. Enough transcribed text: bytes per Gutenberg word near 5.5 to 6.4 or an evident reason it is lower (see notes in the manifest).
5. Not already used: none of the 31 primary pairs of M8.68, the 5 suspects, P09, H01 or the earlier keyed pairs shares a work or Gutenberg id with these 26 (checked against the accepted-pair list and `data/raw/pairs_more.planned_manifest.tsv`). Frankenstein (1818) was already paired with Gutenberg 41445, so the 1831 text is not offered.

Gutenberg copies were read for edition cues in their first 2,500 characters (held text, no request). That sets the classes: R24 to R26 name the same year as the scan on their own title or preface and may be two keyings of one printing; R20 to R23 are moderate because the held book is larger than the period text (Emerson, Sketches by Boz), the scan is partly transcribed (Boz volume 2, Kenilworth volume 3) or the volume split is unconfirmed (R23).

## The candidate pairs

| Id | Work | Printing | Class | Pages | API bytes | Est. response bytes | Held Gutenberg ids |
|---|---|---|---|---|---|---|---|
| R01 | Oliver Twist, Dickens | 1838 | primary | 1,044 | 943,978 | 1,307,118 | 730, 56586, 79042 |
| R02 | Nicholas Nickleby, Dickens | 1839 | primary | 732 | 1,923,581 | 2,663,566 | 967 |
| R03 | Martin Chuzzlewit, Dickens | 1844 | primary | 731 | 1,946,367 | 2,695,117 | 968 |
| R04 | Pictures from Italy, Dickens | 1846 | primary | 290 | 432,293 | 598,592 | 650 |
| R05 | Vanity Fair, Thackeray | 1848 | primary | 728 | 1,773,830 | 2,456,207 | 599 |
| R06 | Jane Eyre, C. Bronte | 1847 | primary | 962 | 1,064,422 | 1,473,896 | 1260 |
| R07 | Wuthering Heights, E. Bronte | 1847 | primary | 790 | 687,732 | 952,296 | 768 |
| R08 | Shirley, C. Bronte | 1849 | primary | 992 | 1,285,686 | 1,780,278 | 30486 |
| R09 | Twice-Told Tales, Hawthorne | 1837 | primary | 340 | 420,721 | 582,569 | 508 |
| R10 | A Week on the Concord and Merrimack Rivers, Thoreau | 1849 | primary | 428 | 679,391 | 940,747 | 4232 |
| R11 | Guy Mannering, Scott | 1815 | primary | 1,094 | 962,114 | 1,332,231 | 2590, 5355, 5999 |
| R12 | Kenilworth, Scott | 1821 | primary | 805 | 817,348 | 1,131,775 | 1606 |
| R13 | Eugene Aram, Bulwer-Lytton | 1832 | primary | 960 | 950,997 | 1,316,837 | 7614 |
| R14 | Paul Clifford, Bulwer-Lytton | 1830 | primary | 1,006 | 1,052,221 | 1,457,001 | 7735 |
| R15 | Crotchet Castle, Peacock | 1831 | primary | 320 | 246,092 | 340,761 | 2075 |
| R16 | Maid Marian, Peacock | 1822 | primary | 280 | 219,970 | 304,591 | 966 |
| R17 | The Spirit of the Age, Hazlitt | 1825 | primary | 436 | 494,863 | 685,232 | 11068 |
| R18 | Democracy in America, Tocqueville (Reeve), vols 1-2 | 1835 | primary | 846 | 1,446,891 | 2,003,497 | 815, 816 |
| R19 | On the Economy of Machinery and Manufactures, Babbage | 1846 | primary | 448 | 752,336 | 1,041,753 | 4238 |
| R20 | Sketches by Boz, Dickens, first series | 1836 | moderate | 541 | 553,109 | 765,885 | 882 |
| R21 | Essays (first series), Emerson | 1841 | moderate | 182 | 223,172 | 309,024 | 2944 |
| R22 | Poems, Emerson | 1847 | moderate | 270 | 190,218 | 263,393 | 12843 |
| R23 | The Bride of Lammermoor, Scott | 1819 | moderate | 692 | 635,831 | 880,430 | 471 |
| R24 | A Christmas Carol, Dickens | 1843 | suspect | 200 | 171,428 | 237,375 | 46, 19337, 24022, 30368 |
| R25 | Agnes Grey, A. Bronte | 1847 | suspect | 378 | 392,919 | 544,072 | 767 | us-english: ok
| R26 | Valperga, M. Shelley | 1823 | suspect | 896 | 930,236 | 1,288,090 | 63337, 63338, 63339 |
| | **Total** | | 19 / 4 / 3 | **16,391** | **21,197,746** | **29,352,333** | |

Per-pair source URLs (the Index pages of every volume) and notes on the edition relation are in the manifest. API bytes by class: primary 18,100,833; moderate 1,602,330; suspect 1,494,583. The whole list is one yes or no, and rows may be struck (leaving out the suspect and moderate rows would cut 3,096,913 bytes).

## Looked at and left out

| Item | Why |
|---|---|
| Dombey and Son (1848), Book of Mormon (1830), Prescott's Ferdinand and Isabella (1846) | scans mostly at proofread level 1 (raw OCR), not a keying |
| Barnaby Rudge (1841), The Old Curiosity Shop (1841), Typee (1846), Sybil (1845), Mary Barton (1848), Last Days of Pompeii (1834), Rob Roy (1818), The Antiquary (1816), Lays of Ancient Rome (1842), The Monastery (1820), Essays Second Series (1844), E. B. Browning Poems (1844), Irving's Tales of a Traveller (1824), The Chimes (1845) | transcription well under half done, or no Page: pages found under the Index name |
| The Excursion (1814), Irish Melodies (1821), Lay of the Last Minstrel (1805) | well proofread, but no held Gutenberg copy of 20,000 words |
| Tennyson, Poems (1843) | the held Gutenberg Tennyson books collect other texts (early poems, Idylls); containment is unlikely |
| Waverley Novels (Magnum Opus, 1829-33), 26 single volumes on Wikisource | volume-to-novel mapping not read; left for a hand check; they would also add notes and introductions |
| Poe, Tales of the Grotesque and Arabesque (1840) and Tales (1846) | held Gutenberg Poe is split by story, no single matching book |
| Wordsworth, Poems (1815), Hobomok (1824), Records of Woman (1828) | no held Gutenberg copy (carried over from M8.68) |
| Frankenstein (1831 revised text) | the work is already paired (Gutenberg 41445, 1818) |
| Darwin, Journal of Researches (1860), Dickens Christmas Carol (1920), Hyperion (1900), Mosses from an Old Manse (1893), Jane Eyre (djvu 1900) | scans of later printings |
| Searches that returned no Index pages for the work (Fanny Burney's other books, Hawthorne's Scarlet Letter 1850, Walden 1854, Hard Times 1854, The Warden 1855, Alton Locke 1850) | printed after 1849 or not transcribed |

## Method and requests

`beale/m870_pairs_phase3.py` (`search`, `pages`, `manifest`). Requests, all to `en.wikisource.org` through the MediaWiki API: 195 Index-namespace title searches (one per work), 6 Index-page head reads (up to 20 titles per request) and 94 `list=allpages` page-length and proofread-level queries over 86 scans, 6 s apart, `beale-research-bot/1.0` User-Agent with no personal details, TLS verification on. No HEAD request was needed: the Wikisource API gives page lengths directly, as in M8.68. No work text was fetched; the Gutenberg side was read from held files only.

Deviations: the first search run at a 4 s gap drew HTTP 429 responses and was restarted at 6 s; by an error two copies of the search job overlapped for about a minute and were stopped before the 6 s run (16 retries were logged in all, and the results file was written resumably, so no query was lost or duplicated in the data). Data: `data/derived/pairs_phase3/` (`ws_index_search.json`, `ws_pages.json`, index heads, `gut_20k.tsv`, `run.log`, `manifest_totals.json`).

## What a yes would start

Phase 2 (not started): fetch the approved rows by the MediaWiki API (`action=query&prop=revisions&rvprop=content`, 50 titles per request, at least 6 s apart, generic User-Agent, TLS on), align each pair against the held Gutenberg copies with the M8.68 code, apply the frozen acceptance rule, add accepted primary pairs to the keyed 1800-1849 row and rerun the drift-power trials with a threshold frozen and committed first.
