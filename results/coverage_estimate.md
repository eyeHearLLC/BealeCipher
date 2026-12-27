Status: done (2026-12-04): catalog metadata only, no corpus downloads; the coverage figures are for the Gutenberg scan as it stands, with the M8.6/M8.7 increments estimated

# M8.13 (b) What share of plausible key texts the key search covers (ledger H239)

Code: `beale/coverage_estimate.py`. Numbers: `results/coverage_estimate.json`. Samples, strata and the hand adjudication of every sampled title: `data/derived/m8_13/` (`coverage_samples.json`, `coverage_adjudication.tsv`, `lva_rawson_imprints.tsv`, `ia_strata_*.json`).

## Bottom line

**The key search covers roughly 0–5% of the titles in print in Virginia in 1822 (95% upper bounds 2% and 10%), and 12–15 of the 15 most-reprinted books (80–100%).**

- **Virginia imprints of 1800–1820: none of 200 sampled is in Gutenberg** (0%; 95% upper bound 1.9%; among the 156 long enough to key B1 and B3, upper bound 2.4%).
  - These are what Virginia's own presses printed: journals of the Assembly, bills, petitions, militia orders, Baptist minutes, sermons, almanacs.
  - Almost none of them was ever reprinted.
- **Books printed anywhere in the US in 1801–1822 that survive in research libraries: 2.6–5.2%** in the scan (4 whole works and 4 partial, of 153 distinct works; 95% interval 1.0–10%).
  - The hits are reprints of famous British and European texts: Childe Harold, Lewis and Clark, Cuming's *Tour*, Guyon, and parts of Burns, Johnson, Tasso and a Bible with commentary.
  - None is an American original of the period.
- **The most-reprinted books are almost all there.** Of the 15 books on Hackett's list of million-sellers first published in America by 1822, 12 are in the scan as whole works, and 3 more as a different translation or anthology: Aesop, the *Arabian Nights*, Mother Goose.
  - Those 15 are the Bible, *Pilgrim's Progress*, *Robinson Crusoe*, Shakespeare, *Ivanhoe*, *The Spy* and so on.
  - The household staples that Hackett excludes are covered about half the time (12 whole and 3 partial of 25; 95% interval 30–77%). Missing are Webster's spellers, Murray's *English Reader* and *Grammar*, *The Columbian Orator*, Johnson's *Dictionary*, *The Whole Duty of Man*, Thomson's *Seasons*, Jefferson's *Notes on the State of Virginia* and Weems's *Washington*.
- **For a writer of about 1885 the picture is similar.**

  | Group | Covered | 95% interval |
  |---|---|---|
  | US books of 1823–1885 in research libraries | 7.5–8.8% | 4.4–14% |
  | Virginia imprints of 1823–1885 | 1.7–3.4% | 0.3–12% |
  | Hackett's 67 best sellers of 1823–1885 | 56 whole + 9 partial | 73–99% |

- **What the pending corpora would add.**
  - **M8.7 (Evans-TCP)** holds 4,977 of the 39,162 Evans entries for 1639–1800 (12.7%). That is pre-1801 stock that a Virginian of 1822 could still own; the TCP selection favors substantial texts.
  - **M8.7 (Wright American Fiction)** would cover nearly every American novel of 1851–75. In the 1823–1885 US sample that adds 4 works of 159 (+2.5 points).
  - **M8.7's targeted Internet Archive items and M8.6's 39 + 80 DoI printings** are tiny as a share of titles (well under 0.1%). They were chosen as the likeliest keys, not to raise coverage.
  - None of the 741 sampled records was in either manifest.
- **So "no key found" means three things:**
  - no key among the few hundred works that dominated American reading;
  - a weak statement about the long tail of what was printed;
  - almost nothing about local Virginia printing.

  That long tail and local printing are where the M8.7 and M8.8 corpora, H065's hand-made keys and the books never digitized all sit.

## 1. Published catalog counts (the universe)

| Catalog | Coverage | Count | Source |
|---|---|---|---|
| Evans, *American Bibliography* | US imprints 1639–1800 | 39,162 entries (books, pamphlets, periodicals; ghosts and duplicates included); Bristol's supplement adds about 11,200 | Harner, *Literary Research Guide*, ch. 17 (lib.ecu.edu); Cornell imprints guide |
| Shaw & Shoemaker, *American Bibliography* | 1801–1819 | **51,960 entries** in 22 volumes; "based entirely on secondary sources". Yearly volumes run from 1,702 (1801) to 3,919 (1818). | Harner ch. 17 §5 (checked 2026-12-04); per-year item ranges of the volumes |
| Shoemaker, *Checklist of American Imprints* | 1820–1829 | 1820: 4,390; 1821: about 3,336 (derived); **1822: 3,790** (items 7727–11516); 1820–29: items 1–41,633; serials excluded | Wikipedia, "Shaw and Shoemaker"; Open Library record OL48572773M (checked) |
| American Imprints series (Cooper, Bruntjen, Rinderknecht) | 1830–1846 | e.g. 1832: 6,432; 1840: 7,198; 1846: 7,783. The series stops at 1846. | Open Library volume records (via a search sub-agent) |
| Sabin, *Bibliotheca Americana* | books about America | 106,413 entries | Wikipedia, "Joseph Sabin" |
| AAS North American Imprints Program | to 1876 | over 40,000 pre-1801 records; about 37,000 for 1801–1819 | americanantiquarian.org/naip (search excerpts only) |
| **Rawson, *Index of Virginia Printing*** | Virginia 1730–1820 | **3,367 imprints** (3,366 parsed); **2,101 dated 1800–1820** | Library of Virginia, chronological index (read in full) |
| *Publishers Weekly* via Tebbel | new US titles | 1880: 2,076; 1890: 4,559 | encyclopedia.com, "Literary Marketplace" |
| Hackett, *60 Years of Best Sellers* (1956) | pre-1895 million-sellers | 97 titles (prayer books, hymn books and textbooks excluded) | Project Gutenberg #79660, pp. 217–221 |

So about 63,500 US imprint entries cover 1801–1822: 51,960, plus 11,516 for 1820–22. That counts editions, broadsides and pamphlets included. About 2,100 of them were printed in Virginia in 1800–1820, against Gutenberg's roughly 63,500 English books of all periods.

Not used:
- **HathiTrust** answered 403 to automated catalog queries.
- **WorldCat** needs an account.
- **Open Library**'s robots.txt disallows `/search`, so it was not used as a sampling frame.

## 2. Method

**Sampling frames.** Sampling used fixed seeds and metadata only.

| Frame | What it stands for | How drawn | Distinct works |
|---|---|---|---|
| VA_1800_1820 | titles printed in Virginia, 1800–1820 | 200 records at random from Rawson's 2,101 | 200 |
| US_1801_1822 | US books of the period that survive in research libraries | Internet Archive `americana` texts in English with a US imprint place. Strata by year, split by identifier initial where a year exceeds the API's 10,000-result paging limit; random pages, two passes (25-item and 5-item pages); place filter on the imprint. | 153 (from 264 kept of 1,147 records) |
| US_1823_1885 | the same for 1823–1885 | as above, second design only; 199 strata over 499,963 items | 159 (from 206 of 450) |
| VA_1823_1885 | Virginia imprints 1823–1885 | Internet Archive, imprint place in Virginia; 3,948 items | 58 (from 71 of 93) |
| BEST_SELLERS | most reprinted | Hackett's 97, dated by first American publication (my dating, ±1 year) | 97 |
| STAPLES | household books Hackett excludes | my list of 25 standard titles (flagged as my selection) | 25 |

**Matching.**
- Each sampled title was matched against Gutenberg's catalog (`GUTINDEX.ALL`, November 2026, 79,593 entries, 63,373 English). Candidates come from title-word containment and author surname.
- Then I adjudicated every distinct work by hand. Each verdict, with the Gutenberg ids and a note, is in `coverage_adjudication.tsv`.
- **yes:** the same work.
- **partial:** a different translation, an anthology whose contents vary, a selection, or one volume of several. It counts half in point estimates, and the ranges use whole works only (low end) or whole plus partial (high end).
- **In the scan:** a match counts only if one of its Gutenberg ids was scanned (status ok in `scan_final`). Two matched works are present in Gutenberg but truncated in the scanned copy: Childe Harold #5131 (542 words) and *Lucile* #1852. Childe Harold still counts through Byron's *Works* vol. 2 (#25340).
- **Keyable:** at least 16 page images (Internet Archive), or not ephemera by title (Rawson; the list gives no pagination). That is about 2,900 words, B1's largest number.

**M8.6 and M8.7.** Each sampled Internet Archive identifier was matched against both manifests: 0 hits. Fiction of 1851–75 by American authors was flagged as "Wright, if approved".

## 3. Results

| Frame | n (keyable) | In scan: whole + partial | Share | 95% interval | With M8.6/M8.7 if approved |
|---|---|---|---|---|---|
| Virginia imprints 1800–1820 | 200 (156) | 0 + 0 | 0% | 0–1.9% (keyable 0–2.4%) | 0% |
| US books 1801–1822 (library survivors) | 153 (150) | 4 + 4 | 2.6–5.2% | 1.0–10% | same |
| US books 1823–1885 | 159 (145) | 12 + 2 | 7.5–8.8% | 4.4–14% | 10.7% (+4 Wright novels) |
| Virginia imprints 1823–1885 | 58 (39) | 1 + 1 | 1.7–3.4% | 0.3–12% | same |
| Best sellers first published in the US by 1822 | 15 | 12 + 3 | 80–100% | 55–100% | — |
| Best sellers 1823–1885 | 67 | 56 + 9 | 84–97% | 73–99% | — |
| Best sellers 1886–1894 | 15 | 11 + 2 | 73–87% | 48–96% | — |
| Staples (Hackett's excluded classes) | 25 | 12 + 3 | 48–60% | 30–77% | — |

**By genre (Virginia 1800–1820, 200 imprints):**

| Genre | Imprints |
|---|---|
| Government, legal and political papers | 98 |
| Religious and fraternal | 39 |
| Books (history, literature, schoolbooks, practical) | 27 |
| Ephemera | 16 |
| Orations | 10 |
| Almanacs | 10 |

Every class scores 0. Even the 27 "books" are local works (Campbell's *History of Virginia*, Taylor's *Arator*, Semple's *Baptists in Virginia*, Ruddiman's *Rudiments*, German ABC books), none in Gutenberg.

**By genre (US frames).**
- Hits concentrate in literature (in 1801–1822, 2 of 6 literary works) and in history, biography and travel (2.5 of 31).
- Sermons, law reports, government papers, periodicals, music and medicine score 0 or close to it.

## 4. What the sentence can say

> "The key search covers roughly 0–5% of titles in print in Virginia in 1822 (95% upper bounds of 2% for Virginia's own imprints and 10% for American books surviving in libraries), and 12–15 of the 15 most-reprinted (80–100%)."

For an author of about 1885:

> "… about 2–9% of titles in print (upper bounds 12–14%), and 56–65 of Hackett's 67 best sellers of 1823–1885."

Weighted by copies rather than titles, coverage would be far higher, because the Bible, Bunyan, the speller-free top of the market and Scott dominated what households owned. No published copy counts were found to make that weighting exact.

## 5. Weaknesses

- **"In print in Virginia" is approximated, not enumerated.**
  - The frames are Virginia's own imprints (Rawson) and American imprints surviving in research libraries (the Internet Archive's `americana` collection).
  - British imports, older stock and books owned but not printed here are not in any frame.
  - Gutenberg covers British classics better than American ephemera, so a frame that included imports would score higher. This is the largest unsized gap.
- **The Internet Archive is not a catalog.**
  - It over-represents substantial books that libraries kept and scanned, which biases the US frames upwards against Shaw-Shoemaker's all-entries universe, ephemera included.
  - Each repeat scan counts once only after deduplication by work.
- **Cluster sampling.** Pages of consecutive identifiers bring runs of volumes and issues (25 issues of the *Missionary Herald* in one page of 25). Works are deduplicated, so the effective sample is the distinct-work count used above. The Wilson intervals ignore the remaining clustering and are somewhat too narrow.
- **The place filter is heuristic.** "US" means a US place in the imprint string. The Virginia frame of 1823–1885 is dominated by Confederate government papers of 1861–65, the Internet Archive's Emory and Confederate collections.
- **Matching is by work, not edition.** A Gutenberg text of the same work can differ from the period edition: translation, abridgement, front matter, a different selection. For a sliding-start word-count scan, only textual variants matter, but translations count only as "partial" here.
- **One adjudicator, by title.** Every verdict was made by me from titles and the Gutenberg catalog, without reading texts. Works cataloged under very different titles could be missed (false negatives), so the shares are lower bounds on Gutenberg's holdings. Every "yes" was checked against an explicit Gutenberg entry.
- **The scan is not all of Gutenberg.**
  - 61,379 of 63,536 English ids were scanned.
  - Some copies are truncated: about 6,400 books came only from the sedthh copy, and 2 of the matched works here were among them.
  - The scan also has a power limit (keys with ≥ 70% correct numbering). Coverage here means the text was present, not that a key in it would have been found.
- **Hackett's list is about sales, not ownership in Virginia**, and leaves out the categories (Bibles aside) most likely to sit in a household: prayer books, hymnals, spellers, readers. The staples list fills that gap with my own selection.
- **Sample sizes** are modest (58–200 distinct works per frame), so every interval is wide. The headline uses ranges for that reason.

## Sources

- Harner, *Literary Research Guide*, ch. 17, https://lib.ecu.edu/catalog/literary-research-guide/ch17s04.html and ch17s05.html (Evans; Shaw-Shoemaker; Shoemaker).
- Cornell University Library, Early American Imprints guide, https://guides.library.cornell.edu/earlyimprints/americanimprints.
- Open Library, *A Checklist of American Imprints for 1822*, https://openlibrary.org/books/OL48572773M.
- Wikipedia, "Shaw and Shoemaker"; "Joseph Sabin".
- American Antiquarian Society, North American Imprints Program, https://www.americanantiquarian.org/naip.
- Library of Virginia, Index of Virginia Printing (David Rawson), https://www.lva.virginia.gov/collections/virginia-print/imprints/chronological.
- Tebbel figures via https://www.encyclopedia.com/history/culture-magazines/literary-marketplace.
- Hackett, *60 Years of Best Sellers 1895–1955* (1956), "Early best sellers", Project Gutenberg #79660.
- Internet Archive advancedsearch API (metadata only), queries and pages in `coverage_samples.json`; robots.txt allows it.
- Project Gutenberg, `data/raw/gutenberg_index/GUTINDEX.ALL` (local); scan status `data/derived/scan_final/results_final.jsonl` (read only).
- `results/period_corpora.md`, `results/doi_printings.md`, `results/scan_triage.md` (corpora and scan coverage).
