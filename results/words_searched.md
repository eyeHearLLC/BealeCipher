Status: done (2026-12-07). Source line for the page's hero tile "words of text searched". The coordinator's tally of the words each scan reports having read; it replaces the earlier "5.2 bn", which had no source in `results/` and left out the scanned library books of M8.33.

# Words of text searched

Each row is the number of words a pass's own report says it scanned (a hyphenated word counted as one where the report gives both). The sum counts a text once per collection, not once overall: collections overlap, and the passes that re-read the same books under another counting (letter counts, numerals as words, drift refinement) are not added again.

| Collection (pass) | Words | Where it comes from |
|---|---|---|
| Project Gutenberg, 73,295 books (61,379 English plus about 12,000 others) | 4,485,606,944 | summed from `n_words` of every `status: ok` row of `data/derived/gutenberg_scan/results.jsonl` on 2026-12-07 (the per-book word counts the scan stored); the ids are unique |
| Library of Congress and British Library books dated 1885 or earlier (M8.33): 7,932 books to 1822 and 58,426 of 1823–1885 | 387,955,229 + 4,569,106,012 = 4,957,061,241 | `results/bulk_books.md`, "Tier to 1822" and "Tier 1823-1885" (words scanned) |
| Period corpora: Evans-TCP, ECCO-TCP, DocSouth, Wright, KJV, targeted Internet Archive items (10,945 documents) | 449,000,000 | `results/period_corpora.md` (stated as 449M) |
| English Wikisource (M8.35), 16,770 works in the scanned tiers | 378,900,000 | `results/wikisource_scan.md`, "Scanned tiers together" (stated as 378.9 million) |
| American Stories newspaper articles (M8.34), tier A | 115,891,764 | `results/american_stories.md`, "Totals" |
| Web-hosted texts (M8.37), 1,471 texts | 67,412,618 | `results/period_web.md`, first line |
| Internet Archive American books and pamphlets of 1801–1822 beyond the Virginia subset (M8.82), 7,913 texts | 861,727,916 | `results/ia_rest.md`, Step 0 (added 2026-12-13) |
| Virginia imprints of 1801–1822 (M8.44), 2,396 texts | 45,965,472 | `results/virginia_imprints.md`, first line |
| DoI printings read on into each volume (M8.17), 119 volumes | 29,315,036 | `results/doi_printings.md`, "Coverage" |
| Books sold in Virginia 1816–22 (M8.32), 154 texts | 24,323,339 | `results/bookseller_keys.md`, "Scanned words" |
| Named period books the library lacked (M8.36), 76 items | 17,827,957 | `results/period_targets.md`, first line |
| **Sum** | **11,433,032,287** | about **11.4 billion** (10.6 billion before M8.82) |

Added 2026-12-28: this sum predates H304, whose 1,016.3 million words (`results/ia_t2.md`) bring it to about **12.4 billion**, the figure on the page.

## Caveats

- **Overlap is not removed.** 14,737 of the 16,770 Wikisource works have no title match in Gutenberg, so about 105 million words of Wikisource's 378.9 million are probably copies of Gutenberg books. The overlap between the two national-library collections and Gutenberg, and between the period corpora and the targeted Internet Archive items, and between the M8.82 Internet Archive scans and the national-library books to 1822, was not measured. The true count of distinct words is therefore somewhat under 11.4 billion, and the page says so.
- **Left out.** The Virginia newspaper pages of 1815–1886 (M8.8, 48,069 pages), the Alexandria newspaper issues (counted inside the Virginia imprints row only as far as that pass scanned them) and the M8.53 newspaper work did not report a word total; the page does not count them.
- **The old figure.** The earlier 5.2 bn cannot be traced to a report. Gutenberg, the period corpora and the small passes (web-hosted texts, Virginia imprints, DoI printings, bookseller keys, named period books) sum to about 5.1 billion; the old figure may have been a sum of that kind from before the scanned library books and Wikisource were added.
