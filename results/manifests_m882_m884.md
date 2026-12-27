Status: phase 1 done (2026-12-10): three download manifests built from metadata only; nothing downloaded. Every download waits on approval.

# M8.82-M8.84 (H300-H302): download manifests

Code: `beale/m882_ia.py` (the shared Internet Archive metadata client), `beale/m882_rest_manifest.py`, `beale/m883_news_reocr_manifest.py`, `beale/m884_clean_bulk.py`. Manifests and summaries: `data/raw/ia_1801_1822_rest.*`, `data/raw/news_reocr.*`, `data/raw/clean_bulk.*`. Run logs: `data/raw/<name>.run.log`. Every metadata answer is cached under `data/raw/<name>_meta/` (with `requests.log`), so a rerun repeats no request.

## How the requests were made

- Only metadata: the archive's scraping API (`services/search/v1/scrape`), `advancedsearch.php` and `/metadata/<id>/files`. No content file was requested.
- Request starts at least 1.1 s apart across all three builders' processes (a stamp file under a lock), at most 5 requests open at once, a generic User-Agent, nothing personal in any request, TLS verification on (curl's default). On 2026-12-10 the metadata API took 3-7 s to answer, so one request at a time would have run at a fifth of the permitted rate; the overall rate stayed under 0.91 requests per second.
- Python's `urllib` lost the end of large answers (and dropped many connections) through the sandbox proxy, so every request goes through `curl`. Failed requests are retried with back-off (6 tries).
- Three single test requests were sent by hand with curl (scraping API and advancedsearch, each more than 1 s after any other).
- Requests made for these manifests: 12,819 (all three logs together; 171 of them failed: 47 were HTTP 400 answers to a first, malformed batch query that was rewritten; the rest were dropped or 502/504 answers, retried until they succeeded).

## M8.82 (H300): Internet Archive English texts of 1801-1822 beyond what is held

`data/raw/ia_1801_1822_rest.planned_manifest.tsv` (exact rows), `data/raw/ia_1801_1822_rest.items.tsv` (every listed item with its tier and reason), `data/raw/ia_1801_1822_rest.summary.tsv`.

**Listing.** The query of the earlier count (`mediatype:texts AND language:(eng OR English) AND year:[1801 TO 1822]`) through the scraping API: **122,008 items** (the count of 2026-12-05 was 121,995).

**Held items removed (5,772).** An item is held or already listed when its identifier appears in any `data/raw/*.tsv` manifest or fetch log or is a book of the held LoC-PD-Books set: fetched in the Virginia subset 2,404; in LoC-PD-Books 2,203; listed in the Virginia manifest but not approved (the Alexandria Gazette issues of 1816-1819 and the class unsure) 895; bookseller keys 150; period targets 58; period corpora 23; DoI printings 23; pairs 13; others 3.

**Tiers** (from the catalog's publisher, title, collection and language fields; rules in `beale/m882_rest_manifest.py`):
- T1, American imprint, book or pamphlet: the publisher field names a US place before any foreign one, and the title is not a serial's.
- T2, other US items: US-imprint serials (periodicals, almanacs, registers, and about a thousand volumes of the *Congressional Serial Set* misdated by the catalog) and US libraries' items with a US subject and no place.
- T3, British and other foreign imprints.
- T4, no place in the publisher field. Most are microfilmed periodicals (`sim_` items, whose publisher field names the modern rights holder), Google scans with a bookseller but no city, and Indian and German library scans.
- X, not proposed: handwritten (catalog language "english-handwritten"), maps, music, ledgers and minutes, or dated outside 1801-1822 by the title or identifier.
- Serials are flagged within each tier (title words such as magazine, review, register, gazette, almanac, "Vol. n"; or a serial collection).

| Tier | New items (serial) | Held, removed | Bytes | Fetch hours at 1 request/s |
|---|---|---|---|---|
| T1 American books and pamphlets | 8,259 (0) | 1,453 | **5,904,994,301 exact** (8,195 text layers; 64 items have none) | 2.28 |
| T2 other US items | 6,335 (5,429) | 156 | ESTIMATE 7.48 GB (95% interval 6.38-8.59 GB) | 1.76 |
| T3 British and other imprints | 40,916 (7,982) | 726 | ESTIMATE 34.7 GB (27.9-41.5 GB) | 11.37 |
| T4 place not stated | 58,865 (37,244) | 3,427 | ESTIMATE 24.4 GB (17.1-31.7 GB) | 16.35 |
| X not proposed | 1,861 | 10 | not sized | - |

- **T1 is exact**: one `/files` request per item gave each `_djvu.txt` with its size and md5 (all 8,259 of 8,259 items answered). The manifest has one row per T1 item; rows marked `REC=fetch` are the proposal.
- **T2-T4 are ESTIMATES**, labeled so in every file: the item counts are exact; the bytes are a simple random sample of 200 items per tier (seed 882), whose `_djvu.txt` sizes are exact and listed in the manifest as `REC=sample` rows (not a proposal on their own), scaled to the tier with a t interval and finite-population correction. Items with no text layer count as 0 bytes. Mean text layer: T2 1.18 MB (197 of 200 have one), T3 0.85 MB, T4 0.41 MB (200 of 200).
- **Exact sizing of T2-T4** would take one request per item: 106,116 requests, about 32 hours at 1.1 s apart, longer at the 3-7 s the API answered in today (most of a working week at one request open at a time).
- **What the classification can get wrong.** It reads catalog fields, not title pages. In a random look at 25 T1 rows, 24 are US imprints and one (`b22283584`, "[Windsor]") is an English medical tract. T4 holds many American items (for example, microfilmed US periodicals: *Pittsburgh Recorder*, *Universalist Watchman*, *Panoplist*) and many British ones; the archive's own `year` field is unreliable for 5 or more of 60 items (the sample of 2026-12-05), and the misdated *Serial Set* volumes are an example.

**What it adds and the power to expect.** M8.44 scanned the Virginia subset with the same kind of text (uncorrected Internet Archive OCR): natural B3 power 0.92 on Virginia books and pamphlets and 0.73 on other cities' imprints sold in Virginia; B1 part 2 0.08 (too weak) in both. T1 is the same kind of book at a similar OCR quality, so a phase 2 scan of T1 would expect B3 power near 0.73-0.92 and B1 part 2 near 0.08, per unit; the thresholds must be re-frozen for the larger family (8,000 more units), which lowers power a little.

**Recommended first tranche: T1 only**, the 8,195 `REC=fetch` rows, 5,904,994,301 bytes, 8,195 requests (2.28 hours at 1 request/s, about 2.5 hours at 1.1 s apart). T2 next, for the US serials; T3 and T4 are large, mostly British or unplaced, and would need their exact sizes taken first.

## M8.83 (H301): page images of the Alexandria and Petersburg newspapers, 1801-1810

`data/raw/news_reocr.planned_manifest.tsv` (pilot rows), `data/raw/news_reocr.summary.tsv`.

**Pilot choice** (fixed in code before any request): from the 135 issues that reprint a reference text (tier `pilot` of the chOCR manifest; only there can word-count error be measured against a known text), one issue per title and year round-robin, the held-out half of M8.53 first (seed 883): **20 issues, all from M8.53's held-out half**, covering the *Alexandria Advertiser and Commercial Intelligencer* (1801-1803, 6 issues), the *Alexandria Daily Advertiser* (1803-1808, 11) and the *Alexandria Daily Gazette, Commercial and Political* (1808-1810, 3). The *Petersburg Intelligencer* has no issue among the 135, so its first two listed issues of different years (1803, 1804) are added from the rest: **22 rows**. Those two cannot be measured against a reference text; they show what the Petersburg film looks like.

**Format.** Every issue offers two files that carry the page images:
- `_jp2.zip`, "Single Page Processed JP2 ZIP": the archive's original page images (JPEG 2000, one per page), the source the archive's own OCR read;
- the Text PDF: a derivative, recompressed (about a quarter the size), not a good input for a fresh OCR;
- no TIFF, and an `_orig_jp2.tar` in only one item of the 2,213 (`alexandriadaiv12n3744snow`, 7,823,360 bytes). (The microfilm items also carry a header image and an item image, 32-65 MB together in the pilot; neither is a page.)

So the manifest proposes the **JP2 zip**, the smallest file that carries the page images at the archive's full quality. The PDF sizes are listed beside it for comparison.

| Set | Issues | JP2 zip (proposed) | Text PDF (not proposed) | Fetch hours at 1 request/s |
|---|---|---|---|---|
| Pilot | 22 | **3,323,603,134 bytes exact** (62-243 MB per issue, mean 151 MB) | 800,382,269 | 0.01 (22 requests; transfer time dominates) |
| All 2,213 issues | 2,213 | **352,960,619,781 bytes exact** (2,213 of 2,213 issues answered) | 89,431,353,239 | 0.61 |

- The brief's 240 MB per issue and 530 GB in all were a guess: all 2,213 issues come to 353 GB; the measured mean is 159.5 (4.3-286.8 MB) MB per issue.
- A subset option if the pilot meets its gate: the 135 issues of tier `pilot` (they carry the reference texts): 19,724,314,673 bytes exact.

**Recommended first tranche: the 22 pilot rows, 3,323,603,134 bytes.** Phase 2 (after the yes): tesseract from the shell on the pages, read in column order, word-count error against the hand-checked reference stretches of M8.53, then projected natural B3 power with M8.44's synthetic arm; gate 0.50 before proposing more. For comparison, the archive's own OCR gave held-out natural B3 power 0.02 (M8.53) and 0.065 after repair (M8.64).

## M8.84 (H302): cleaner copies of the 1823-1885 bulk books

`data/raw/clean_bulk.planned_manifest.tsv`, `data/raw/clean_bulk.summary.tsv`.

**Books.** The 1823-1885 tier of M8.33 and M8.63: 58,426 English books of 975 words or more (Library of Congress 39,184, British Library 19,242; the stride-60 pass of M8.63 read the 48,164 of 10,000 words or more). OCR error is M8.33's frozen measure: the Library of Congress books' share of 3+-letter words in the project lexicon, the British Library's own mean word confidence, cut into thirds q1 (worst) to q3.

**Priority** (fixed in code before the first search): plausibility points (Virginia subject in the title 3; American imprint 2, from the British Library's place field and, for the Library of Congress books of q1 and q2, the archive's publisher field, fetched 50 identifiers per request; school or devotional staple 2; dated 1823-1835 1) plus OCR-error points (q1 2, q2 1). 26,930 books have plausibility 2 or more; 23,301 are American imprints by their place field.

**Clean copies looked for:**
- **Held Gutenberg (H1).** M8.33's metadata candidates (author's surname and title words against the Gutenberg catalog) and, where M8.33 measured it, the share of the book's 5-word sequences found in the Gutenberg copy. A book is H1 when that containment is 0.5 or more.
- **Held English Wikisource (H2).** Title words against the M8.35 inventory (works, transcluded scans, long single pages), with the Wikisource year within one year of the book's.
- **Another Internet Archive scan (A1, A2).** For the 700 highest-priority books of q1 and q2 with no held copy, an advancedsearch on four title words, the author's surname and the year +-1; the best other item by shared title words, never the Library of Congress item itself (the same scan) and never another book of the held LoC-PD-Books set (20 cases: already scanned); then its file list for the exact `_djvu.txt` size.

| Tier | Books | Files to fetch | Exact bytes | Fetch hours at 1 request/s |
|---|---|---|---|---|
| H1 held Gutenberg copy (shingle-confirmed) | 1,167 | 0 (held) | 0 | 0 |
| H2 held Wikisource copy (title and year) | 714 | 0 (held) | 0 | 0 |
| A1 another scan, Virginia subject | 65 | 55 | **36,311,329** | 0.02 |
| A2 another scan, American imprint or staple | 211 | 197 | **257,720,588** | 0.05 |
| Not in the manifest: loose held candidates (metadata match only, not confirmed) | 12,132 | 0 | 0 | 0 |

- Of the 700 searched, 278 found another scan (2 without a usable text layer), 20 found only another held LoC book, 402 found none. Two bulk books may share one file (24 rows: two printings or volumes matched to one item); the file is counted once.
- The search covered 700 of the 22,852 books that qualify (plausibility 2 or more, q1 or q2, no held copy). Searching all of them would take about 22,000 more requests (7 hours at 1.1 s apart).

**Expected power, per tier** (from measured figures; the second scans' own OCR is unmeasured until fetched):
- **H1 and H2 need no download, and their clean copies have already been scanned** by the Gutenberg scan (M6) and the Wikisource scan (M8.35). A key counted on the clean copy itself is found with power 1.00 for B3 and B1 part 2 (`results/power_to_claim.md`, scan route); a key counted on a different printing of the work, 0.70-0.76 (B3) and 0.42-0.55 (B1 part 2) as claims. Against the OCR copies that is a gain for B1 part 2 from 0.08 (M8.33) to 0.42-1.00, and for B3 from 0.66-0.86 (M8.63, by stratum) to 0.70-1.00. Phase 2 for these is bookkeeping, not a scan: confirm the edition (alignment of the OCR book with the clean copy, as M8.33's pair measure) and credit the coverage to the existing closures.
- **The 12,132 loose candidates** can be confirmed the same way, locally, with M8.33's shingle check (no request). That is the cheapest next step and may add several thousand H1 and H2 books.
- **A1 and A2 are OCR again.** A second scan helps only if its OCR is cleaner. The best the bulk OCR reaches is stratum q3 (B3 power 0.84-0.86 against 0.66-0.81 in q1); B1 part 2 stays too weak on uncorrected OCR in every stratum (0.08). Expect a B3 gain of at most about 0.2 on the books whose second scan is cleaner, and none for B1 part 2.

**Recommended first tranche:** no download; confirm the loose held candidates locally. If a download is wanted, **A1 only** (55 files, 36,311,329 bytes): measure the second scans' OCR rate against their bulk twins before any wider fetch; A2 (197 files, 257,720,588 bytes) only if A1 shows cleaner OCR.

## Totals if every recommended row were approved

| Manifest | Files | Exact bytes | Requests |
|---|---|---|---|
| M8.82, T1 | 8,195 | 5,904,994,301 | 8,195 |
| M8.83, pilot | 22 | 3,323,603,134 | 22 |
| M8.84, A1 | 55 | 36,311,329 | 55 |
| **All three** | **8,272** | **9,264,908,764** | **8,272** |
