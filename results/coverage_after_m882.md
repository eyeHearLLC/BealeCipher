Status: done (2026-12-13). Coordinator's re-estimate, from catalog data only: after M8.82, 174 of the 264 sampled records of American books of 1801–1822 (66%, 95% interval 60–71%) are searched as scans, up from 53 (20%, 16–25%). The sample was drawn from the Internet Archive's own catalog, which is also where M8.82's texts come from, so the share of all surviving American books of the period is lower and not measured.

# Coverage of the 1801–1822 American book sample after M8.82

## Question

The page said that, searched as scans, the project covers "about one in five" of a sample of the American books of 1801–22 that survive in research libraries. That came from M8.33's redone estimate (`results/bulk_books.md`, "Coverage estimate redone"): 52 of the 264 records in M8.13's two US 1801–1822 samples were held, in the same printing, by the Library of Congress and British Library scans. M8.82 then searched 7,913 more Internet Archive texts of 1801–1822. How far does that move the figure?

## Method

`.venv/bin/python -m beale.m882_coverage`. A sampled record counts as searched as a scan if any of these holds:

1. M8.33's match: same printing (imprint years within 2), in its scan family.
2. Its Internet Archive identifier is a text M8.82 kept, or an item of M8.44 (Virginia imprints), M8.32 (bookseller keys) or M8.36 (named period books).
3. M8.33's title rule, unchanged, matches a text M8.82 kept, with imprint years within 2. The rule: the record's first six title content words, weighted by rarity, at least 90% present; the holding's title words at least 60% present in the record's; authors' surnames not in conflict.

The matches were not read by hand. Clean-text coverage (M8.13: 2.6–5.2% in the Gutenberg scan) is a separate figure and does not change.

## Result

| Frame (M8.13) | Records | Searched before M8.82 | Searched after | M8.82 by identifier | M8.82 by title | Only through M8.82 |
|---|---|---|---|---|---|---|
| US books 1801–1822, sample a | 145 | 36 | 98 | 71 | 10 | 62 |
| US books 1801–1822, sample b | 119 | 17 | 76 | 62 | 5 | 59 |
| **US books 1801–1822, both** | **264** | **53 (20%; 16–25%)** | **174 (66%; 60–71%)** | **133** | **15** | **121** |
| Virginia imprints 1800–1820 (Rawson) | 200 | 1 | 2 | 0 | 1 | 1 |

"Before" is 53, not M8.33's 52: one record is also an M8.44 item. Intervals are Wilson 95%.

## How to read it

- **The sample is the Internet Archive's own.** M8.13 drew the US frames from the Archive's `americana` collection, and M8.82 searched the Archive's American imprints of the same years, so 133 of the 174 are the very items sampled. The figure is the share of the Archive's holdings of the period that has been searched, and it overstates the share of every surviving American book: a book no library has scanned is in neither. Measuring that would need a frame such as Shaw–Shoemaker or the American Antiquarian Society's imprints, which M8.13 could not sample.
- **What is still missing from the sample.** 90 records. 82 are US serials (magazines, registers, journals of Congress and the like), which M8.82's manifest put in tier T2 and did not fetch (6,335 items, about 7.5 GB estimated). Of the other 8: 3 are Library of Congress items an earlier pass fetched, which this rule did not count as searched (they may be in the M8.33 scan under a catalog record the title rule missed), 3 were dropped by M8.82 (two too short to key Cipher 3, one unreadable OCR), and 2 the catalog placed in other tiers. Fetching T2 would bring the sample to about 256 of 264 read, again with the caveat above.
- **Searched is not found.** A key in these scans is found 58–92% of the time for Cipher 3 and at most 28% for Cipher 1 part 2 (M8.82), so coverage here means the text was read, not that a key in it would have been seen.
- **Virginia's own printing.** The Virginia frame (Rawson's bibliography) carries no Internet Archive identifiers, so only the title rules apply here; M8.82 adds one record. The page's "ten of 200 searched as scans" comes from M8.44's own matching against its Virginia items and is unchanged.

## Files

`beale/m882_coverage.py`; `data/derived/ia_rest/coverage.json` (per record, which passes hold it); `results/coverage_after_m882.json`.
