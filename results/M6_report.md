# M6: Searching for a key text

Status: **done** (2026-12-05). No key for B1, B1 part 2 or B3 in the 97-text corpus or in the full-Gutenberg scan. The overall verdict, with coverage and power for every key search, is in `results/final_verdict.md` §6.
Run with `.venv/bin/python -m beale.m6_keysearch calibrate | search B3 B1 B1_in_key`. Results are in `results/M6_*.json`. The full-Gutenberg scan runs with `./fill_gaps.sh`; its triage is in `results/scan_triage.md`.
Regenerated 2026-12-09 (the 97-text search and its calibration, both detectors): `M6_calibration.json`, `M6_search_B3_B1_B1_in_key.json`, `alpha_keysearch_calibration.json` and `alpha_keysearch.json` were rewritten by the committed code in a clean clone, and the Calibration, Results and Second detector sections quote that run. The first files were written on 2026-12-04 under tokenizer v1 and were never rerun after the tokenizer fixes of the same day (v3, below): the v1 word pattern on today's corpus reproduces all four first files exactly. v3 counts 14.51 million words in the 97 texts where v1 counted 14.63 million, so the start numbers and the best starts moved. The calibration also reads the photo-corrected numbering of 2026-12-05 (words 640 and 680), which moves whole B1's alphabet-walk z from 5.6 to 5.7 and nothing else at the precision quoted. First-run maxima: quadgram z 5.88 for B3 (Shakespeare, start 788,140: the same passage as now), 5.14 for B1 (Shakespeare, start 43,369) and 5.56 for B1's numbers ≤ 1312 (the Odyssey, pg1727); alphabet walk 5.96 (B3), 5.70 (B1 second part), 6.01 (B1 first part) and 5.78 (whole B1). No maximum comes near the hit level of z ≥ 7 in either run, and no conclusion changed. `M6_search_B1_part2.json` (B1 part 2 alone, quoted in `results/M5_report.md` §2b) had been written inline under v1, since `m6_keysearch search` has no B1 part 2 target; it now comes from `beale/m6_part2_search.py`, the same rule under v3: best z 5.50 for part 2's numbers ≤ 1312 and 5.18 for all 314 (both Shakespeare, start 771,839, the *Timon of Athens* lists), where the first run gave 5.26 and 5.23 (*War and Peace*, start 574,351).

## Outcome

- **No key in Project Gutenberg.**
  - 61,379 of the 63,536 English ids were scanned at every start, plus about 12,000 non-English pg-en books. B3 and B1 part 2 were scored under both hyphen conventions.
  - All 2,957 hits (z ≥ 7) are explained: non-Latin-script or foreign baselines, tagged lists and indexes, or books that fail the held-out halves check (0 of 32 pass).
  - In English-stream books the best B3 quadgram z is 6.7, against the threshold of 7.0 (`results/scan_triage.md`).
- **Truncated mirror copies were rescanned.** Complete copies of the 10,133 mirror-only and sedthh-only books were rescanned with the word, letter-count and numeral passes. 405 of them had been scanned truncated. No key (`results/corpus_passes2.md`, H099/H100).
- **The same books under other counting rules:**
  - letter count: 70,375 books, no key (`results/letter_scan.md`);
  - numerals counted as words: 73,293 books recorded, no key (`results/reading_rules.md`);
  - backwards counting, letter-count variants, elisions and relative addressing: no key (`results/corpus_passes2.md`).
- **Miscounted keys.** Slip-tolerant refinement of every book's top 3 starts flagged nothing.
  - For B3 that is evidence against, with power 0.70.
  - For B1 part 2 it is too weak to decide, with power 0.37 (`results/scan_triage.md` §3, `results/drift_refine.md`).
- **Alphabet-walk detector.** Every hit is a list (glossaries, name indexes) or, for B1 part 1, prose that cannot beat the DoI as a source.
- **Coverage.** The scanned books hold 12–15 of the 15 most-reprinted books first published in the US by 1822. They hold about 2.6–5.2% of US books of 1801–22 that survive in research libraries, and none of 200 sampled Virginia imprints of 1800–20 (`results/coverage_estimate.md`).

## Method

The cipher is decoded against every possible starting word *s* of each candidate text: the letter for number *n* is the initial of word *s + n − 1*. This means the key may start anywhere in a book, such as a chapter, or a document inside a collection, and a global offset is covered automatically. The quadgram score is computed for all starts (numba, in parallel). Each text gets z = (best start − mean over starts) / sd over starts.

## Calibration (Declaration buried at word 50,001 of the Federalist)

| Test | z at the true start | Found? |
|---|---|---|
| B2, Beale's numbering | 13.6 | yes |
| B2, 10 / 20 / 30 / 40 / 50% of numbers replaced with random ones | 11.4 / 9.1 / 7.8 / 5.6 / 4.9 | yes / yes / yes / mostly / no |
| B2 with the first 520 or 618 numbers only (the lengths of B1 and B3), 30% replaced | 6.8–7.3 | yes |
| B2, plain word count (Beale's drift leaves about 41% of letters wrong) | 4.7 | **no** |
| Noise: B3 against the Federalist | 4.3 | — |

**Detection threshold:** about 70% of letters correct. With about 14.4 million starts per target in the 97-text search (43 million over its three targets; this report first said "roughly 24 million", which matches neither run), noise alone reaches about z ≈ 5.7 to 5.9 (√(2 ln N) for N independent starts), so a real key with ≥ 70% correct numbering should stand out at z ≳ 7.

Two error-tolerant variants were tried and **rejected**:
- A per-letter likelihood ratio, log P(English letter) / P(word initial), loses to scattered errors because wrong letters score negative.
- A block-wise drifting offset (dynamic programming) gains as much on noise as on the true key: z ≈ 4.5 against a noise maximum of 4.5–5.2.

The likelihood-ratio score is also fooled by front matter. Tables of contents ("CHAPTER III CHAPTER IV …") give z = 10–13 for *both* B1 and B3 at starts within the first 500 words of War and Peace, Ivanhoe and Moby-Dick. Under tokenizer v3 it is fooled by Greek quotations as well: every Greek word counts as a word with initial x, and the footnotes of the Odyssey and the Iliad give z = 13–14 for B1 and B3. Only the quadgram z is reported as evidence.

## Corpus (97 texts)

- **Founding and Virginia documents:** Declaration (two editions), Constitution, Bill of Rights, Patrick Henry's "Liberty or Death", the Mayflower Compact, Lincoln's inaugural addresses, Common Sense, Paine's writings, the Federalist.
- **Scripture and standard literature of the period:** KJV Bible, Book of Mormon, Shakespeare (complete), Paradise Lost, Pilgrim's Progress, Robinson Crusoe, Gulliver, Vicar of Wakefield, Burns, Byron, Scott, Irving, Cooper, Hawthorne, Poe, Melville, Dickens, Stowe, Douglass, Franklin, Twain, and others.

These come from the Project Gutenberg mirror at xmission. The main site was down for maintenance.

## Results

| Cipher | Best quadgram z | Where | Expected noise maximum |
|---|---|---|---|
| B3 | 5.48 | Shakespeare (complete), start at word 771,850 (the contents and cast list of *Timon of Athens*) | about 5.8 |
| B1 | 5.27 | Plato's *Republic* (Jowett's translation, pg1497), start at word 104,728 | about 5.8 |
| B1, numbers ≤ 1312 only | 5.64 | Burns, *Poems and Songs* (pg1279), start at word 126,320 (the glossary) | about 5.8 |

**No key was found** for B1 or B3 in this corpus. Every top hit is inside the noise envelope. That excludes these 97 texts as keys whose numbering is at least about 70% correct, starting at any word.

## Second detector: looking for the key of a *fabrication* (`beale/alpha_keysearch.py`)

B1's first part (positions 0–205) was built by walking the alphabet through a letter table of DoI words (see `results/M5_report.md`). Under the true key such a sequence decodes into **alphabetical runs**, not English. If B3, or the second part of B1, was made the same way from another text, the English search would miss it.

**The detector.** For every start position, compute the alphabet-step rate (the share of consecutive decoded letters that are the same or one letter on). Two corrections remove artifacts:
- subtract the mean rate of 8 shuffled orders of the same numbers at that start, which cancels lists of titles and tables of contents;
- skip starts that draw on non-prose windows, such as alphabetized glossaries and indexes (window IoC > 0.2 or more than 40% adjacent same/next initials).

**Calibration:** B1's first part against the DoI buried at word 50,001 of the Federalist is found **at the true start with z = 9.4**. Whole B1 gives z = 5.7. B3 and B1's second part against the DoI give z ≈ 0, which confirms neither was built this way from the DoI.

**Results on the 97-text corpus:**

| Target | Maximum z |
|---|---|
| B3 | 5.86 |
| B1 second part | 5.95 |
| B1 first part | 6.01 |
| Whole B1 | 5.72 |

The median per text is about 4.6, so every maximum is within the noise envelope. **No text in the corpus is the alphabet-walk source** for B3 or for B1's second part. (Before the two corrections, tables of contents and Burns's glossary produced spurious z = 10–20.)

This detector has been added to the full-Gutenberg scan.

## Full-Gutenberg scan, v3: three local copies, a corrected tokenizer, both hyphen conventions (run 2026-12-04, triaged 2026-12-05)

Run with `./fill_gaps.sh`, which resumes if rerun. Output files are in `data/derived/gutenberg_scan/`: `results.jsonl`, `hits.jsonl`, `progress.json` and `run.log`.

### 1. Hyphenated words: the old search could not see a key numbered Beale's way

Beale counted a hyphenated word as **two** words when he numbered the DoI for B2 (M1). Our earlier searches, and holarchic's Gutenberg search, counted it as one. **Prior work:**
- the ashtonwallen repository (pre-registered November 2026; 7,391 pre-1885 texts) already searched with hyphenated words as two and typographic apostrophes handled, for cleanly numbered keys;
- Hsieh (*Cryptologia* 2026) notes that splitting hyphenated words is essential for B2.

See `reports/Prior Beale cipher research.md`. What v3 adds is that convention across the whole Gutenberg collection at every start, plus the slip-tolerant follow-up (M7 §7).

A typical book has a hyphenated word about every 175 words: median 0.57% of words over 294 books. That is 5–7 of them inside a 975–1,312-word key span, so a key numbered Beale's way decodes with only about 15% of letters right.

**Control.** A 618-letter English message was keyed to *Moby-Dick* from word 60,000, numbered each way:

| Key numbered… | Scanned with hyphenated = 1 word | Scanned with hyphenated = 2 words |
|---|---|---|
| hyphenated = 2 words (Beale's way) | best z 4.3, wrong start (noise) | **z 17.8 at the true start** |
| hyphenated = 1 word | **z 18.6 at the true start** | best z 4.5, wrong start (noise) |

v3 therefore scores every book twice:
- with hyphenated words as one word, for all targets (`quad`, `alpha`);
- with hyphenated words as two words, for B3 and B1's second part (`quad_hs`, `alpha_hs`). These are the two targets that could be genuine messages under an unknown key.

### 2. Tokenizer fixes (`m6_keysearch.tokenize`, `TOKENIZER = "v3"`)

- **v1** recognized only `[A-Za-z]` and the ASCII apostrophe. Typographic apostrophes ("don’t") and accented letters ("naïve") split one word into two, and every split shifts the numbering of all later words by one.
  - In 722 books, 20% have more than 0.5% spurious words.
  - A single split in the middle of a key span leaves only about half the letters right; detection needs about 70%.
  - **v1 was partly blind on such books.** The 97-text search above was first run under v1; its figures are now those of the v3 rerun of 2026-12-09.
- **v2** counts letters of any alphabet and treats ’ ‘ ʼ as apostrophes. The mirror and HF copies of the same book then agree to within 0.06% of their word counts, against 4.6% under v1 for Burns (#1279).
- **v3** also:
  - maps the Windows-1252 apostrophes `\x91`/`\x92` (files decoded with the wrong character set);
  - removes transcription markup that was never part of the printed text: page anchors (`[Pg 12]`, `[Page 12]`, `{12}`, `[iv]`) and the labels `[Footnote`, `[Illustration`, `[Sidenote`, `[Transcriber's Note`.
- **Controls under v3:** the Declaration buried at word 50,001 of the Federalist or *Moby-Dick* is found at exactly that start, with quadgram z = 14.1 / 13.5 and alphabet z = 9.3 / 10.0.

### 3. Local copies instead of the mirror (`./hf_download.sh`, `beale/hf_scan.py`)

All three were fetched from Hugging Face in about 20 minutes (34 GB), each file checked against its SHA-256.

| Copy | Revision | Distinct books | Key-span windows unchanged vs manu† |
|---|---|---|---|
| `manu/project_gutenberg`, English split (Sept 2023) | `164853d2` | 38,022 (its 61,340 rows include duplicates) | — (reference; 90% of word counts within 1% of the mirror's) |
| `AdhyanshVerma/pg-en` (2026) | `8be17abb` | 50,759 | median 99.96%; 93% of books ≥ 95% |
| `sedthh/gutenberg_english` (2023) | `28973b04` | 48,284 | median 76%; 45% of books ≥ 80%; 37% < 50% |

† Share of 1,000-word windows whose sequence of word initials appears unchanged in the other copy (`beale/copy_fidelity.py`, `results/copy_fidelity_*.json`).

- sedthh is the least faithful copy. It was built from the HTML editions: it keeps page anchors (which v3 now removes), and it drops or moves front matter and footnote labels. A key inside a sedthh-only book has roughly a 60% chance of surviving intact.
- **Coverage of the 63,536 English IDs:**
  - manu: 37,963
  - plus pg-en: 52,015
  - plus sedthh: 58,391
  - the remaining **5,145** come from the mirror: still one connection, but now ≥ 1 s plus 0–0.5 s jitter between requests (it was 3 s plus 0–1 s while the mirror was the only source), with the same backoff and `Retry-After` handling. Books numbered below 71,000 try `<id>.txt` first, which is the file the v1 run found for 921 of 930 such books, saving a 404 per book. About 2 hours.
- pg-en also contains about 12,000 books that are not English according to GUTINDEX. They are scanned too: the plaintext is English, but the key book itself could be in any language. Those records are tagged `not_english_in_index`.
- Order of the chain: manu → pg-en → sedthh → mirror. Each step skips the IDs already recorded, so the most faithful copy of each book is the one scanned.

### 4. Hits and triage

Hits (z ≥ 7) carry triage tags. Nothing is filtered on them; they make checking by eye fast.
- `decode_ioc`: how repetitive the decoded letters are (`iiii…` scores about 1; English about 0.066).
- `index_like` and `cap_density`: sorted, capitalized entries such as back-of-book indexes and catalogs.
- `likely_artifact`: set when one of these looks like an index, list or degenerate decode (decode_ioc > 0.12, index_like > 0.8, cap_density > 0.6, or cap_density > 0.35 with index_like > 0.55). It flags none of 150 random prose spans, where cap_density reaches 0.19 at the 95th percentile. The cap_density > 0.6 rule was added mid-scan, after a name index (#24200, *American Men of Mind*) slipped past the others; earlier hits are re-tagged at the final review.

Hits from the earlier, discarded runs, all checked by eye, were all artifacts:
- **v1** (mirror, 4,476 books, archived in `v1_tokenizer_mirror/`): 2 hits, both in a chess-notation book (#4542). FEN board strings decode to `kmkqqqbbl…`.
- **v2** (manu, 6,248 books, archived in `v2_tokenizer_manu_partial/`): 5 hits.
  - A manuscript catalog (#52230): columns of the volume numeral "I" decode to `iiii…`.
  - Three back-of-book indexes (#7778, #40175, #35125) whose alphabetized entries mimic an alphabet walk.
  - All of them are tagged `likely_artifact` under v3.

## Full-Gutenberg scan, v1 (launched 2026-12-04, stopped after 4,476 ids; superseded by v3)

`beale/gutenberg_scan.py` was built and tested by a subagent and reviewed before launch. It covers all **63,536 English ids** in `GUTINDEX.ALL` from the xmission mirror only.

**Politeness:** one request at a time, ≥ 3 s between request starts plus 0–1 s jitter, an honest generic User-Agent, exponential backoff (60 s → 30 min cap, `Retry-After` honored), and a 1-hour pause after 20 consecutive failed ids. Books are streamed and discarded after scanning. ETA is about 3 days.

**Per book:**
- quadgram slide for B3, B1, B1 numbers ≤ 1312 only, and B1 part 2;
- `alpha_scan` for B3, B1 part 1 and B1 part 2.

Hits (z ≥ 7.0) go to `data/derived/gutenberg_scan/hits.jsonl` with the decode and the key words for checking by eye. Progress and ETA are in `progress.json`.

**Control:** the Declaration buried in Moby-Dick or the Federalist is found at the correct start (quadgram z = 13.0 / 13.6; alphabet z = 9.6 / 9.1).

**Operation:**
- Stop cleanly with `touch data/derived/gutenberg_scan/STOP`.
- Rerunning the same command resumes where it stopped; a lock prevents two copies running at once.

## Where the wall is

- **Corpus coverage, not search power.** For carefully numbered keys the search is decisive inside the books scanned. A wrong book and start cannot pass for a key at B3's or B1 part 2's length; see the unicity table in `results/final_verdict.md`. Outside those books the key search says little.
  - Virginia's own imprints are barely covered: 0 of 200 sampled.
  - Local newspapers are covered only through noisy OCR, and the Lynchburg *Virginian* of 1822–25 is too weak to decide (`results/newspapers.md`).
  - Manuscripts and privately numbered copies survive nowhere (ledger H065).
- **Miscounting.** A key numbered with Beale's own rate of slips reaches the refinement shortlist only part of the time. End-to-end power is 0.70 for B3 and 0.37 for B1 part 2 (`results/drift_refine.md`).
- **For B1 specifically**, a key-text search is not well motivated. B1 is demonstrably tied to Beale's DoI numbering and to B2's homophone table (see `results/M5_report.md`).
