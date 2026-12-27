Status: done (2026-12-05 08:00). Phase 2 is complete: **no find** in any period corpus. Every source is scanned, refined and triaged, including Wright American Fiction (2,876 volumes, 234.6M words).

# Phase 2 results (2026-12-05): no find

**Coverage.** All of this was scanned under the hyphenated-as-one and hyphenated-as-two conventions, plus the third convention (line-end pieces separate) wherever line breaks are encoded. That is 449M words in 10,945 documents (phase A: 214M words, 8,069 documents; Wright: 234.6M words, 2,876 volumes):

| Source | Documents scanned (too short) | Words, hyphenated = 1 |
|---|---|---|
| Evans-TCP | 4,692 (320) | 98,426,026 |
| ECCO-TCP | 2,376 (97) | 70,582,852 |
| DocSouth | 702 (1) | 35,131,112 |
| Internet Archive, tiers 2–3 (`_djvu.xml` for 18 items, `_djvu.txt` for 43) | 61 (1) | 4,726,986 |
| H097 Internet Archive | 18 | 2,762,974 |
| H097 Avalon | 218 (120) | 1,190,725 |
| KJV: pg10 canon and eBible with the Apocrypha | 2 | 1,721,713 |
| Wright American Fiction (phase B) | 2,876 | 234,630,341 |

Language groups, by the B3 baseline as in `scan_triage.md`: 7,876 English-stream documents and 193 other Latin-alphabet ones.

**Word, letter and alpha scans** (z ≥ 7). **Zero hits** in every source and convention. The highest English-stream values:

| Scan | Best z | Where |
|---|---|---|
| quad B3 | 6.04 | DocSouth, Merrick |
| quad B1 | 6.08 | KJV with the Apocrypha |
| quad B1 ≤ 1312 | 6.22 | KJV with the Apocrypha |
| quad B1 part 2, hyphenated = 2 | 5.73 | DocSouth, Twain |
| third convention, B3 | 5.65 | Evans |
| letters B3 / B1 part 2 | 5.65 / 5.77 | ECCO |
| alpha B3 | 6.84 | DocSouth, Smith |

**Reading-rule families.** Each family's threshold was fixed by `null-family` before the source was scored (`<source>/thresholds.json`).
- **No unit or restart hit reached its family threshold.** 13 candidates were logged in all.
- Every paragraph-stream candidate with z ≥ 5 was a degenerate decode such as "vvvv…" or "qqaq…" (tagged `likely_artifact`).
- **KJV verse-initial, continuous (T = 4.0).** The pg10 canon and the eBible text with the Apocrypha both stayed below 4.0 for both targets; nothing was even logged. With the control power in §5, this **closes the KJV verse rule**: found 100% of the time with ≤ 10% of numbers wrong.
- **KJV restart per book.** Also closed, under the same conditions.

**H235 item numbers.** 68 tests; the threshold is p ≤ 0.01/68 = 1.5 × 10⁻⁴.
- The one flag is Evans N09616: Tissot's *Advice to the People* (1771), sections § 236–590, `same_line` B3, z 6.65.
- **It is an artifact.**
  - The run starts at § 236, so 87% of B3's numbers hit empty items.
  - Filling the same empty pattern with random letters gives median z 5.9 (maximum 21.1 over 20 draws).
  - The two halves give z −6.2 and +14.3, so A2 fails.
  - The decode, "t......a......s...ta", contains no English.
- **Note for M8.4b:** the shuffle null of H235 is invalid when most cipher numbers fall outside an item run. B3's serial order makes the empty items cluster.

**Refinement.** Slip-tolerant refinement used separate shortlists of K = 300 for English and other-Latin documents. Gains are measured against `drift_refine`'s α = 0.01 thresholds.

| List | Best gain | Threshold | Flagged |
|---|---|---|---|
| English, B3 | 2.01 | 2.50 | 0 |
| English, B1 part 2 | 1.66 | 2.22 | 0 |
| Other Latin, B3 (193 documents) | 2.54 | 2.43 | 1 |
| Other Latin, B1 part 2 | 1.51 | 2.03 | 0 |

The one flag is Evans N29444, a 998-word document. It fails:
- the decode is not English;
- the A2 halves give z −1.31 and +1.21;
- its z rests on about 23 starts, outside the refinement calibration's texts of at least 20,000 words.

**Wright (phase B).**
- Zero hits in every family.
- Its family thresholds were fixed before scoring (`wright/thresholds.json`).
- Best English values: quad B1 part 2 z 5.79, quad B3 (hyphenated = 2) 5.75, letters 5.88, alpha 6.43.
- H235 had 8 more tests (76 in all), with no new flag.
- After the final refinement, the English lists hold 10,750 documents (B3) and 10,004 (B1 part 2), K = 300 each. Best gains: 1.57 against 2.50, and 1.64 against 2.22. No new flag.

**Verdict.** No word-count, letter-count, verse, line, paragraph, entry, section-restart or item-number key for B3, B1 or B1 part 2 exists in any of these sources (Evans-TCP, ECCO-TCP, DocSouth, Wright, the targeted Internet Archive items, the H097 documents and the KJV) at the measured powers:
- word count: ≥ 70% correct numbering, z ≥ 7; the DoI control in real Evans files gives z 12.5–15.0;
- unit rules: the §5 powers;
- slips: refinement power as in `drift_refine.md`.

# Phase 2: downloads, checks and pipeline

**Approvals**:
- ~21:30: tiers 1 and 2, without DocSouth.
- ~22:00: widened to tier 3, ledger row H097, and DocSouth, provided its certificate verifies with checking on.
- Fetching follows the rules: approved manifest rows only, one file at a time, ≥ 2 s per host, generic User-Agent. Files are read with `python -I` and never executed or extracted.
- Every fetched file is listed with its size and checksums in `data/raw/period_corpora.fetched.tsv`.

**Downloads and checks.** All 455 approved rows are fetched: 1,343,038,603 bytes in 452 distinct files. Every file matches its manifest size; none failed. The per-file list is in `data/raw/period_corpora.fetched.tsv`.

| Source | Files | Bytes | Checks beyond size |
|---|---|---|---|
| Evans-TCP P5 + metadata | 8 | 254,295,927 | zip CRCs (5,012 TEI files, 891 MB uncompressed) |
| ECCO-TCP P5 + records | 2 | 184,893,613 | zip CRCs (2,473 files) |
| eBible KJV VPL | 1 | 5,227,895 | zip CRCs |
| DocSouth, 4 zips | 4 | 154,399,427 | zip CRCs; **BagIt md5 manifests: 1,418/1,418 payload files match** |
| Wright TEI | 1 | 547,845,755 | **sha256 equals the Git LFS pointer's**; zip CRCs (2,876 TEI files) |
| Internet Archive, tiers 2–3 | 80 | 168,428,652 | md5 from the IA metadata API (three Lynchburg almanacs were listed twice in the manifest, under the almanacs and the Lynchburg imprints: 83 rows, 80 files) |
| H097: Internet Archive | 18 | 18,414,665 | md5 |
| H097: Avalon Project pages | 338 | 9,532,669 | size only (no published checksum) |

Notes on the fetching:
- Internet Archive often dropped connections; the fetcher backed off and resumed.
- **Python's urllib truncated transfers through the sandbox proxy:** 3,632 of 13,830 bytes on Avalon. The first four Avalon pages therefore took 35–50 resume requests each, still ≥ 2 s apart. The transport was then switched to curl, which takes one request per file.

**DocSouth TLS.** From outside the sandbox, with certificate checking on, the chain verifies: library.unc.edu → SSL.com TLS Issuing RSA CA R1 → SSL.com TLS RSA Root CA 2022 ("Verify return code: 0"). Python's `CERT_REQUIRED` fetch succeeded. The earlier failure was the sandbox proxy, not the site. Nothing was fetched with verification off.

**Cleaning inventory, Evans-TCP** (all 5,012 files; `data/derived/period_corpora/inventory_evans.json`)

| Measure | Value |
|---|---|
| Words, hyphenated = 1 | 98,575,533 |
| Words, hyphenated = 2 | 98,889,024 |
| Words, line-end pieces separate (third convention) | 100,716,658 |
| Soft hyphens (`EOLhyphen`) | 1,876,618 |
| Unhyphenated breaks | 4,285 |
| Illegible letters / words | 542,035 / 143,108 |
| Unknown-length gaps | 39,326 |
| TCP verse labels | 8,807 |
| Pretty-print joins between character-level elements | 13,331 (spot-checked: all word-internal) |
| Unknown elements, unbalanced tags, unknown entities | **0** |

**The DoI control inside real Evans files** (`… control-real`). The TCP-style DoI block was inserted after a random body paragraph of each of 10 real Evans files. All 10 pass under all three conventions:

| Key and convention | Found at the true start | z |
|---|---|---|
| B2, hyphenated = 2 | 10/10 | 12.5–14.2 |
| Re-keyed, hyphenated = 1 | 10/10 | 12.9–14.5 |
| Re-keyed, third convention | 10/10 | 12.8–15.0 |

The host text before and after the block was token-for-token unchanged, and the block reproduced Beale's numbering exactly.

**Pipeline per document** (`beale/period_corpora.py scan`)
- **Word scans.** The Gutenberg scan's `score_body`: quad and alpha with hyphenated = 1 and = 2, **plus the approved third convention**. Every encoded line-end break (TCP `EOLhyphen`/`EOLunhyphen`, `break="no"`, `∣`; OCR line-end hyphens) separates the pieces. It is scanned on the same targets as the hyphenated-as-two pass, with z ≥ 7.
- **Letter count** (`letter_scan`).
- **Units.** Verse, line, paragraph and entry initials, continuous and restarting per section.
- **Word counts restarting per section,** from the section's first word or its first word after the heading.
- **H235 item numbers.** M8.4b's pre-registered detector (`reading_rules.h235_book`). Its family threshold here is p ≤ 0.01 / (number of item-run tests in M8.7's pass).
- **DocSouth only:** one unit per printed line, because DocSouth keeps the printed line breaks.
- **Family thresholds.** Each source's family thresholds are written by `null-family` to `data/derived/period_corpora/<source>/thresholds.json` before that source is scanned.
- **Refinement candidates.** Selected separately for English-stream and other-Latin documents (K = 300 each, as in `results/scan_triage.md`). Non-Latin streams are excluded.

# M8.7 Period corpora: manifest, cleaner and reading-rule scanners

## Summary

- **Manifest.** `data/raw/period_corpora.planned_manifest.tsv` has 123 rows, each with an exact byte size and its source. The tag `REC=` at the start of each `terms_notes` cell gives my recommendation.

  | Tag | What | Files | Bytes |
  |---|---|---|---|
  | **fetch-1** | Evans-TCP TEI P5 plus metadata | 8 | **254,295,927** |
  | **fetch-2** | ECCO-TCP P5, DocSouth, eBible KJV with Apocrypha, 81 targeted Internet Archive files | 88 | **501,514,760** |
  | fetch-3 (optional) | Wright American Fiction TEI, two OCR Bibles | 3 | 559,496,499 |
  | skip | EEBO-TCP phases 1–2, Evans P4 duplicates, Wright plain text, VEP | 21 | 7,193,476,831 |
  | blocked | Making of America (Michigan, Cornell) | 2 | unknown |

  fetch-1 plus fetch-2 comes to 755,810,687 bytes; adding fetch-3 makes 1,315,307,186 bytes.
- **Cleaner.** It turns TCP-style TEI into running text with the printed word boundaries. Under heavy TCP markup noise it reproduces the source's word initials exactly, under both hyphen conventions:
  - 193,652 words with hyphenated words counted as 2;
  - 193,375 words with hyphenated words counted as 1.
- **Control 1: the DoI buried in a cleaned TCP-style text.** The DoI is buried at word 50,170 of the Federalist. It is found at its true start under each convention:

  | Key | Scanned with hyphenated = 2 | Scanned with hyphenated = 1 |
  |---|---|---|
  | B2 itself (Beale's convention: hyphenated = 2) | **z = 13.55 at the true start, word 50,170** | z = 5.25, below threshold |
  | B2's plaintext re-keyed with hyphenated = 1 | z = 4.15, below threshold | **z = 13.88 at the true start, word 50,095** |

- **Control 2: a verse-indexed synthetic message.**
  - It is recovered at its true start in 24 of 24 trials. That holds with at most 10% of numbers replaced, for both cipher shapes.
  - On the KJV the pre-registered family threshold is z ≥ 4.0. Detection there is 100% for both shapes at 10% replaced, and 83% (B3 shape) or 100% (B1 part 2 shape) at 20% replaced.
  - A message whose count restarts at a book's first verse is found in the right book: 100% of trials at ≤ 10% errors, 86% at 20%.
  - Paradise Lost line-initial keys are found in 96–100% of trials with up to 30% of numbers replaced. The exception is the B1 part 2 shape at 30%: 75–83%.

## 1. Candidate sources, ranked (exactness first)

| Rank | Source | Bulk route | License and terms | Files and exact size | Text quality | Words (est.) | Dates; share before 1886 | Overlap with PG (est.) | Expected value |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Evans-TCP** (4,977 American imprints) | TCP's Box share: `P5_XML_OXF/N0–N3.zip` | Public domain, no restrictions, attribution suggested (TCP FAQ). No stated rate limit. TCP asks that big transfers not be "undertaken casually", so I fetch one file at a time, resumable (Range works). | N0 103,057,109; N1 59,871,491; N2 80,616,228; N3 7,146,352. Total **250,691,180**, plus 3,604,747 of metadata. | Hand-keyed TEI P5. Soft hyphens are marked (`char:EOLhyphen`). Prose line breaks are not recorded; verse uses `<l>`. | ~100M | 1639–1800; 100% | Small: famous works only (Common Sense, the Federalist, Franklin), in different editions. Measured in phase 2 by title match against GUTINDEX. | Low–medium (lessons rank 9). The only large exact American corpus. Includes almanacs, laws, sermons, psalters and Masonic books, some of them perhaps hand-keyed editions of the claimant texts below. |
| 2 | **KJV, verse-structured** | Local `pg10` (no download). eBible `eng-kjv_vpl.zip` adds the Apocrypha, printed in many American Bibles of 1810–22. | Public domain | pg10: 4,436,268 (local). eBible: 5,227,895. | Exact 1769 text | 0.8M + 0.15M | 1769 text | pg10 is PG | Low. It is the cleanest test of the verse rule (lessons step 11). |
| 3 | **Targeted Internet Archive items** (see the list after this table) | archive.org `/download/`, one file at a time | Pre-1927 US imprints. robots.txt allows `/download`. | 81 files, **156,993,825** | Uncorrected OCR | ~3.5M | 1783–1889 | None found in GUTINDEX (no Webb, Ahiman Rezon or Revised Code) | Low. These are the texts claimants keep naming, plus the pamphlet's own town and decade. OCR caps word-count power; line-initial rules are more robust, because OCR splits and merges stay inside a line. |
| 4 | **DocSouth** (UNC; 4 collections) | Direct zips from `docsouth.unc.edu/full-text/` | "for use without restriction"; credit UNC. The site has been archived since 3/30/26. | 30,322,783 + 36,145,411 + 39,003,892 + 48,927,341 = **154,399,427** | Transcribed, proofread TEI plus plain text | ~25–50M | 18th c. to 1920s; ~60% before 1886 (est.; exact from each zip's TOC csv) | Some slave narratives (Douglass, Jacobs, …) | Low. Southern and Virginian prose of the 1840s–1880s, the decades the anachronism result points to. |
| 5 | **ECCO-TCP** (2,473 edited texts) | Box: `ecco_p5_released.zip` | As Evans | **183,562,334**, plus 1,331,279 of metadata | Hand-keyed TEI P5 | ~75M | 1701–1800; 100% | Some 18th-c. classics (Fielding, Swift, Johnson, Smith) | Low. Exact, but mostly British. |
| 6 | Wright American Fiction | Git LFS `media.githubusercontent.com/.../wright_tei.zip` | Public domain (repository README). LFS bandwidth counts against the owner's quota, so fetch once. | **547,845,755** (sha256 `c7491d71…`) | TEI from OCR. About a third is proofread and encoded: the IU catalog gives 1,004 edited and 1,883 unedited, and another source gives 424 and 2,463. | ~260M | 1851–75; 100% | 10–20% of titles | Low: fiction, mostly OCR, large. |
| skip | EEBO-TCP phase 1 (25,368 texts) / phase 2 | Box | As Evans | 1,842,358,201 (13 zips) / 4,584,892,912 | Hand-keyed | ~700M / ~1B | 1473–1700 | — | Very low: pre-1700 English books are an unlikely key for an 1820s or 1880s Virginian. |
| blocked | Making of America (Michigan ~10,000 books + 50,000 articles; Cornell 267 monographs + >100,000 articles) | HathiTrust research-dataset request only | quod.lib.umich.edu sits behind a Cloudflare bot challenge. Its robots.txt disallows ClaudeBot and anthropic-ai (Content-Signal ai-train=no). Cornell's MoA moved to HathiTrust in 2018. | unknown | OCR | ~1.5B | 1850–77 | — | Low, and needs an arranged request. M8 excluded arranged items. |
| skip | VEP SimpleText (derived from TCP) | `pages.graphics.cs.wisc.edu/.../zips/` | CC BY-NC-SA 4.0 | HTTP 404 on 2026-12-04 | Derived from the same TCP XML | — | — | — | Dead link, and not an independent copy (it cannot serve rule A5). |

The targeted Internet Archive items (row 3):
- **The Revised Code of the Laws of Virginia (1819).** `_djvu.txt` (2,244,326) plus `_djvu.xml` (30,665,419), whose line and page structure the line and entry rules need.
- **Webb's *Freemason's Monitor*: 5 scans.** Two of the 1797 edition, one of 1808, two of 1818. Each has `_djvu.txt` plus `_djvu.xml`.
- ***Ahiman Rezon*: 6 editions.** 1783 Philadelphia, 1794, 1805 New York, 1805 Newbern, 1817 (Cole), 1825 Philadelphia.
- **Virginia almanacs: 6.** Petersburg for 1801; Richmond directory and almanac 1819; three Lynchburg almanacs of 1862–64; the Warrock-Richardson Richmond serial from 1878.
- **45 Lynchburg imprints of 1828–1889 (`_djvu.txt` only).** 36 of the files predate 1886. They hold about 37 distinct titles: at least 5 titles were scanned 2–4 times, and those repeat scans serve as second copies for rule A5. One item was printed by the Virginian Book and Job Print (1885).
- **Two OCR Bibles (fetch-3; edition check only).** Carey 1813 and Collins 1816 (with the Apocrypha). No 1819 American Bible Society edition on IA has an OCR layer.

## 2. Recommendation

**Fetch first (fetch-1): Evans-TCP P5.** These are the four zips plus `TCP-readme.txt`, `TCP_chars.html`, `evans_pub_dates.txt` and `evnsdat_all.sgm` (titles and Evans numbers, used to de-duplicate against Project Gutenberg): 8 files, 254,295,927 bytes from `app.box.com` → `public.boxcloud.com`. The scan reads the TEI straight from the zips; nothing is extracted.

**Then (fetch-2):** 88 files, 501,514,760 bytes:
- ECCO-TCP P5 and its record file;
- the 4 DocSouth zips;
- eBible's KJV verse-per-line file;
- the 81 targeted Internet Archive files.

The KJV canon needs no download (pg10 is local).

**Optional (fetch-3):** Wright TEI and the two OCR Bibles.

**Skip:**
- EEBO: too early, and 6.4 GB.
- Evans P4: the same texts in an older encoding.
- Wright plain text: duplicates the TEI.
- VEP: a dead link, and a derived copy.
- Making of America: blocked, as above.

## 3. TEI cleaner (`beale/period_tei.py`; tests in `beale/period_tei_test.py`)

The conventions below were checked against a real Evans P5 file: N00001, the 1640 Bay Psalm Book, read on GitHub. They also follow TCP's FAQ and a Northwestern note on TCP soft hyphens: TCP does not record line breaks in prose, but records soft hyphens where a word straddles two lines. In the SGML files a missing hyphen is marked "+".

**Milestones** (`<pb/>`, `<lb/>`, `<cb/>`, `<milestone/>`)
- Each is a word boundary, unless `break="no"`.
- With `break="no"`, the word continues, and a hyphen just before the milestone is a line-end hyphen.
- Page breaks are kept as markers, so page-relative rules remain possible.

**TCP line-end marks**
- `<g ref="char:EOLhyphen"/>` marks a printed line-end hyphen inside a word.
- `<g ref="char:EOLunhyphen"/>` marks a word broken at a line end with no hyphen printed.
- Both join the word across any whitespace, `<pb/>`, `<fw>` or note that follows.
- The P4 and plain renderings use `∣` / `¦` between letters for the same thing.
- **eol modes:**

  | Mode | What happens to a printed line-end hyphen |
  |---|---|
  | `join` (default) | Dropped |
  | `hyphen` | Kept, so a split-hyphen count sees two pieces |
  | `auto` | Kept only if the same word is printed hyphenated elsewhere in the document (the TCP soft-hyphen rule) |

  Under `hyphen`, B2 is no longer found in control 1 (z = 4.26 at a wrong start). That is why `join` is the default; `hyphen` is an optional extra convention.

**Pretty-printing.** TCP P5 files are indented. A whitespace-only text node between two tags is ignored when it sits between two character-level elements (`<g>`, or a `<gap>` of letters) or after a line-end mark. The real file has `extraordin<g EOLunhyphen/>⏎␣␣<gap 1 letter/>ry`. Everywhere else such a node is a boundary.

**`<gap>`**

| extent | Treatment |
|---|---|
| "N letter(s)" | N placeholder letters `ǂ` inside the word: the word count is unchanged, and an unknown initial folds to `x`, which scores low, never high |
| "N word(s)" | N placeholder words |
| span, line, page, "foreign" or none | One placeholder word plus a `gap_unknown` marker; hits whose key span crosses one are flagged |

The `<desc>` inside a gap (•, 〈◊〉, 〈…〉) is editorial and dropped.

**Characters**
- ſ, ẛ → s.
- æ œ ﬁ ﬂ ﬀ ﬃ ﬄ ﬅ ﬆ → their letters.
- þ → th; ꝑ ꝓ → p; ꝗ ꝙ → q.
- Combining marks (TCP's abbreviation stroke U+0304) are dropped after NFC, so "cōmon" stays one word.
- The soft hyphen and zero-width characters are removed.
- U+2010, U+2011 and U+2E17 between letters → "-".
- In text: 〈◊〉 → a placeholder word; 〈…〉 → an unknown gap; ● or • next to a letter → a placeholder letter.
- "&" is kept. Like the Gutenberg scan, the v3 tokenizer does not count it; M8.4b's numerals/& variant can.

**Dropped** (not printed running text):
- `teiHeader` (parsed into metadata);
- `figDesc`, `desc`, `fw` (running heads, catchwords), `interp`, `del`, `ex`;
- `corr`, `expan` and `reg` inside `<choice>`: the printed sic, abbr or orig is kept;
- TCP's `<label type="milestone"><seg type="milestoneunit">verse </seg>2</label>`. It is recorded as a verse marker, and its word "verse" is not counted, because that word is TCP's, not the printer's.

**Kept:** head, label, speaker, stage, trailer, closer, signed, sic, abbr, orig, `supplied` (text the printed copy had), and all phrase-level markup.

**Separated:**
- Notes go to `doc.notes`, with their anchors. `doc.text(notes="inline")` puts them back for a reader who counted them.
- Front, body and back are spans. `doc.text(parts=…)` selects them. A full-text scan already covers "title page as an optional prefix", because every start is tried.

Unknown elements count as word boundaries and are tallied in `doc.stats`, for review in phase 2.

**Self-test: 24 of 24 pass.** The tests are hand-written TCP P5 and P4-style samples covering each rule above, plus verse and line units, restart sections and OCR `_djvu.xml` parsing.

## 4. Reading-rule scanners (`beale/period_units.py`)

**Units**

| Source | Units |
|---|---|
| TEI | `l` (verse lines), `p` (paragraphs), `item` (entries), `verse` (verse milestones or TCP labels), with the div path as the section |
| pg10 KJV | 31,102 verses; sections are book and chapter |
| eBible VPL | Verse units (the line format is assumed and must be checked on download) |
| IA `_djvu.xml` | Printed lines, section = page, with running heads and page numbers removed |
| IA `_djvu.txt` | Lines |

A unit with no word, such as a line of numerals, is not counted.

**Rules**
- **Continuous.** Number n → the initial of unit s + n − 1, for every start s. This is the sliding scan of M6, run on the unit-initial stream.
- **Restart per section.** Number n → unit n of one section (book, chapter, poem, title), at levels 0–2. Only sections with at least max(c) units qualify. KJV books qualify for B3 only: 11 books have ≥ 975 verses, and none has 2,906.
- **Restart per section for word counts.** Each section is tried from its first word and from its first word after the opening heading. In control 1 this finds B2 at z = 13.55 from the DoI section's first word after its heading.

**Tags.** `unit_triage` gives `decode_ioc` and `index_like`, the latter on unit initials. Sorted lists, indexes and dictionaries come out at 0.9 or more. `cap_density` does not apply, because every verse or line starts with a capital.

## 5. Positive controls (`… control`; `results/period_corpora.json["controls"]`)

### Control 1: the DoI in a TCP-style text

The DoI uses Beale's numbering from `data/derived/doi_beale.json`, with self-evident and fellow-citizens re-joined with their printed hyphens. It sits in a `<div>` with a heading near word 50,000 of the Federalist (pg1404). The whole text was rendered as TCP P5 with this noise:

| Noise | Count |
|---|---|
| Soft hyphens (`EOLhyphen`), some followed by `<pb/>` | 5,408 |
| `EOLunhyphen` | 1,144 |
| `-<lb break="no"/>` | 1,078 |
| Illegible letters | 3,315 |
| Long s | 16,302 |
| Page breaks | 2,031 |
| Catchwords | 179 |
| Margin notes | 213 |
| `<hi>` | 3,908 |
| `<g ref="char:punc">` | 684 |
| Abbreviation strokes | 6 |

Results:
- After cleaning (eol = join), the word-initial sequence equals the source's under both conventions.
- Under eol = hyphen, B2's key is lost with hyphenated words counted as 2 (z = 4.26, wrong start), as expected.
- The scan through `gutenberg_scan.scan_words`, and the full phase-2 path (below), give the same numbers.

| Key | Hyphenated = 2 words | Hyphenated = 1 word |
|---|---|---|
| B2 (Beale's convention) | **z 13.55 at true start 50,170** | z 5.25 (same start; ~half the letters shifted) |
| B2's plaintext re-keyed on the DoI counted with hyphenated = 1 (13 letters absent) | z 4.15 | **z 13.88 at true start 50,095** |

### Control 2: verse and line keys

- **Round trips.**
  - All 31,102 KJV verses rendered as TCP TEI (verse labels and milestones, with 20,884 soft hyphens, 18,743 illegible letters, 56,523 long s, …) clean back to exactly the same verse initials.
  - So do the 10,568 Paradise Lost lines (pg26).
- **Encoding.** A message (B2's plaintext, or an English passage of Pride and Prejudice) is keyed to unit initials. Numbers are drawn to follow B3's or B1 part 2's distribution: max 975 / 2,906 and 618 / 314 numbers. Then 0–30% of the numbers are replaced at random. There are 24 trials per cell.
- **Thresholds.** The verse stream is dominated by "a" (40.6%) and "t" (17%), so its keys score lower. They are found at the KJV family threshold, which is fixed from the KJV stream's own null.
- **Restart controls.** 11 eligible books × 2 plaintexts. The family threshold of 4.0 is for 11 hypotheses.

Percentage of trials detected at the true start, by share of numbers replaced:

| Stream, cipher shape | Median z at 0% | 0% | 10% | 20% | 30% |
|---|---|---|---|---|---|
| KJV verses, B3 shape, at T = 4.0 | 6.92 | 100 | 100 | 83 | 21 |
| KJV verses, B1 part 2 shape, at T = 4.0 | 8.00 | 100 | 100 | 100 | 50 |
| KJV verses, B3 shape, at z ≥ 7 (for comparison) | | 46 | 0 | 0 | 0 |
| KJV restart per book, B3 shape, T = 4.0 | 6.84 | 100 | 100 | 86 | 5 |
| Paradise Lost lines, B3 shape, T(10⁷) = 6.00 | 12.66 | 100 | 100 | 100 | 96 |
| Paradise Lost lines, B1 part 2 shape, T(10⁷) = 6.22 | 12.88 | 100 | 100 | 100 | 75 |

The best start was the true start in 100% of trials at ≤ 20% replaced, and in 92–100% at 30%.

### Phase-2 path

`… smoke` exercises the whole phase-2 path without scoring any real cipher. The scan's target dictionaries are swapped in place for synthetic B2-based targets, then restored. The path covers:
- cleaning;
- `score_body` (both conventions, quad plus alpha);
- the letter scan;
- unit scans;
- restart scans;
- the family null;
- the output files;
- resume.

It finds the buried DoI at z = 13.55 (start 50,170) and the after-heading word restart at z = 13.55. It reports no errors.

## 6. Null and pre-registered thresholds (`… null`; `null-family`)

**Null.** Shuffled B3 and B1 part 2 were run against three stream types, 300 shuffles each. For a sense of scale, √(2 ln N) is about 4.2–4.5 for these streams.

| Stream | Null starts per target | Maximum z per run (B3 / B1 part 2) |
|---|---|---|
| KJV verses | 8.5–9.0M | median 2.6 / 3.1; maximum 3.16 / 3.95 |
| Paradise Lost lines | 2.3–2.9M | median 3.7 / 3.7; maximum 4.68 / 4.72 |
| War and Peace paragraphs | 2.8–3.3M | median 3.3 / 3.3; maximum 3.90 / 4.24 |

**Threshold for a pooled unit family.** It is the largest, over the stream types, of the z from Gaussian- and exponential-tail fits at which the expected number of null exceedances in N starts is 0.01:

| N | B3 | B1 part 2 |
|---|---|---|
| 10⁶ | 5.52 | 5.71 |
| 10⁷ | 6.00 | 6.22 |
| 10⁸ | 6.48 | 6.72 |

**The rule, fixed before any real cipher is scored on a period corpus:**
- **Word, letter and alpha scans.** These keep the Gutenberg-scan threshold, z ≥ 7.0 (rule A1). Slip refinement keeps `drift_refine`'s gain thresholds for the actual K.
- **Unit-continuous, unit-restart and word-restart families,** one per source and unit kind.
  - `null-family` first runs shuffled targets on that family's own streams.
  - It sets T = max(4.0, the fitted z at 0.01 expected exceedances over the family's N).
  - It writes the result to `data/derived/period_corpora/<source>/thresholds.json`.
  - `scan` refuses to run real targets until that file exists.
  - The floor of 4.0 is the lower edge of the fit grid.
- **Fixed now for the KJV canon (pg10):**
  - Verse-continuous: N = 58,325 starts (both targets), T = 4.0. In 8.5M null starts on this very stream, the null never reached 3.96.
  - Restart per book: 11 hypotheses (B3 only), T = 4.0.
- **Hits above a family threshold** then go through the acceptance rule: tags, A4, by eye, A2 held-out halves, A3, A5 second copy, A6–A7.

## 7. Phase 2 plan (after approval)

1. **Fetch the approved files.**
   - One request at a time, ≥ 2 s apart, resumable.
   - Check sizes against this manifest, IA md5s, Wright's sha256, and the BagIt checksums inside the DocSouth zips.
   - Write into `data/raw/period_corpora/<source>/`.
2. **For each source:**
   - `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora null-family --source evans --path data/raw/period_corpora/evans_P5`
   - then `… scan --source evans --path …`, which uses `--kind tei` by default.
   - For the IA items use `--kind ia_xml` or `--kind ia_txt`. For KJV use `--kind kjv_pg` (local pg10) or `--kind kjv_vpl`.
   - Time: the smoke run took 12 s for 193k words at 2 threads with 2 synthetic targets. The real target set has about twice as many scans, so Evans (~100M words) should take ≈ 3–4 h.
3. **Refine the top word-scan candidates** with `drift_refine` (refinement against slips).
4. **Triage every above-threshold hit** under `results/acceptance_rule.md`. Record the overlap with Project Gutenberg: GUTINDEX title match, then a window-initials check against the local Hugging Face copies, as `copy_fidelity` does.

## 8. Decisions needed

1. **Approve fetch-1, fetch-2 and fetch-3.** The exact rows are in the TSV.
   - fetch-1 needs the hosts `app.box.com` and `public.boxcloud.com`.
   - fetch-2 adds `docsouth.unc.edu`, `ebible.org`, `archive.org` and `*.us.archive.org`.
   - fetch-3 adds `media.githubusercontent.com`.
2. **DocSouth TLS.** DocSouth's certificate chain fails verification from this sandbox ("self signed certificate in certificate chain"); the HEAD requests were sent without verification. Options:
   - allow an unverified fetch, checked only by the BagIt checksums inside the zips;
   - fetch from another network;
   - skip DocSouth.
3. **Making of America** needs a HathiTrust dataset request, which only a person can arrange. Excluded for now.
4. **Optional extra hyphen convention.** Should phase 2 also scan with eol = hyphen? That convention counts printed line-end pieces as separate words. It is a third convention, and it doubles the word-scan time.

## Files

**Code**
- `beale/period_corpora.py`: driver for selftest, null, control, smoke, probe, manifest, null-family and scan.
- `beale/period_tei.py`: the cleaner.
- `beale/period_units.py`: unit streams and scanners.
- `beale/period_manifest.py`: probe and manifest.
- `beale/period_tei_test.py`: fixtures.

**Data and results**
- `data/raw/period_corpora.planned_manifest.tsv`.
- `data/derived/period_corpora/`:
  - `probe/`: cached listings and metadata, `probe_summary.json`, `manifest_totals.json`;
  - `null_hist.json`;
  - `control_*_tcp.xml`: the synthetic TCP documents;
  - `fixtures*/`, `smoke*/`;
  - `selftest.json`.
- `results/period_corpora.json`: selftest, null, controls, smoke, manifest, preregistration, status.

**Sources consulted (2026-12-04)**
- TCP FAQ: textpartnership.net/pages/faq.html (Box and Dropbox links, formats, public-domain dates).
- textpartnership.net/pages/evans-tcp.html and /ecco-tcp.html.
- TCP Box shares, whose folder listings give exact sizes.
- github.com/textcreationpartnership/N00001, the P5 conventions sample.
- picard.ci.northwestern.edu/documentation/processingsofthyphens.
- VEP corpora page (pages.graphics.cs.wisc.edu/VEPHugo/corpora/tcpcollection).
- docsouth.unc.edu/docsouthdata.
- github.com/iulibdcs/Wright-American-Fiction (LFS pointers).
- collections.library.cornell.edu/moa_new.
- quod.lib.umich.edu/robots.txt.
- ebible.org/find/details.php?id=eng-kjv.
- archive.org advancedsearch and metadata APIs; the queries are in `beale/period_manifest.py` and `probe/ia_lynchburg_search.json`.
