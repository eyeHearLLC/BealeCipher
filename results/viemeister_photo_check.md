Status: done (2026-12-05; rerun notes through 2026-12-10). B1 and B3 confirmed against the printed pages number for number, except B3 #567 (damaged type); B2 differs from the print at #590 (printed 188); 12 fixes to the pamphlet text, now applied in `data/sources/beale_papers_text.json`; stylometry and the dating score regenerated on the corrected text with unchanged conclusions.

# Cipher numbers checked against a photo of Viemeister's facsimile (2026-12-05)

## Source
- Photos of Peter Viemeister, *The Beale Treasure: New History of a Mystery* (1997), chapter 3.
  - Pamphlet page *n* is on book page *n* + 21: B2 is on book p. 41, B1 on p. 42, B3 on p. 43.
- The photos are about 1500 × 2000 px for each book page, against the online scan's 500 px.
- The online scan (cryptoclub, Wikimedia Commons, Wikisource) **was made from this book**, so this is a sharper view of the same lineage, not an independent witness. See `research_notes/Prior Beale cipher research/history_authorship_hoax.md` §4.

## Method
1. Each cipher block was cut into overlapping 2× bands.
2. A separate subagent transcribed each cipher **blind**, with no access to any existing transcription. B2 was read from two photos.
3. Each transcription was diffed against `data/sources/wikisource.json` and the other sources. Every disagreement was then checked at 5× zoom.

The transcriptions are in `data/derived/viemeister_photo_check/`.

## Results

| Cipher | Count (photo / Wikisource) | Disagreements | Verdict |
|---|---|---|---|
| B1 | 520 / 520 | 1: #148, read 110, all sources 116 | **116 stands.** The last digit has the 6's top hook; the 0 in "820" on the same line has none. The bowl is damaged. |
| B2 | 762 / 762 | 2: #590 and #595 | See below. |
| B3 | 618 / 618 | 2: #66 and #567 | #66: **176 stands** (6 hook, same test as B1 #148). #567: printed "23?" with the last digit badly broken; it is not clearly a 6. **236 is kept but unconfirmed.** The NSA typescript drops this whole line, so no independent reading exists. |

### B2 details
- **#590 is printed 188.**
  - Both photos clearly show "807, **188**, 96".
  - The decode needs 138 ("cov**e**rs"), so this is an error in the print. It matches Pelling's copying-error list "#590/591 (188→138)". The FSU dataset also has 188.
  - **Wikisource, our canonical source, silently normalized it to 138.**
- **#595 is unreadable.** The type is broken ("3:"), so the second digit could be 3 or 2. The decode needs 33 ("th**e** vault"), and all sources read 33. **33 is kept and marked damaged.**
- **#571 and #667:** the photo shows "108" and "440", as Wikisource has them. The web copies with 763 numbers (unmuseum, myoutbox, holarchic) split 108 into "10, 8" and have 40. Those are errors in that lineage.

### Faint or missing separators
- There are many, but none changes a count.
- B1 examples: "10. 6 66", "80 46", "24 150".
- B3 examples: "106 81", "113 175", "82 316 245".
- All of them parse into the same counts as the canonical lists: B1 520, B2 762, B3 618.

## Consequences
1. **The canonical B1 and B3 lists are confirmed number for number, as far as the print is legible.** The only exception is B3 #567, which is damaged type.
2. **The canonical B2 list differs from the print at one place (#590: printed 188).** Any analysis of the *printed* numbers should use 188 there. That covers digit habits, the frequency of each number, and the "one writer" tests. Analysis of the *decoded* text needs 138, as the canonical list has it.
3. **Pamphlet p. 23 (book p. 44), photographed 2026-12-05:** `data/raw/viemeister_1997/book44_pamphlet23.jpg`.
   - It is a real facsimile page in the book.
   - The online scan's "THIS PAGE WAS REBUILT BECAUSE MISSING" page is wrong in one place: it **drops the sentence "All business communications should be addressed to him."**
     - The sentence comes between "…his sole management and charge." and "It is needless to say…".
   - Our text (`data/sources/beale_papers_text.json`, from Wikisource) has the same omission. Every other word on the page matches.
   - The book's note "Thus ends the pamphlet, copyright 1885 by J.B. Ward." is Viemeister's own addition, in typewriter type, not pamphlet text.
   - **Impact:** the Ward letter is 8 words short.
     - This touches stylometry and word counts that use the pamphlet text.
     - It also touches reading-rule streams built from the rebuilt p. 23 image.
     - It does not touch any cipher number.

## Full pamphlet collation (2026-12-05)

Every pamphlet page was photographed. Three readers compared each page with `data/sources/beale_papers_text.json`: pages 2–9, pages 10–16 and 21–23, and the Declaration on pages 17–20. Each reader zoomed into every region. Disputed spots were also checked against the online 500 px scan.

### Prose: 11 word errors in our text, plus the dropped sentence
**The book is faithful.** Wherever we checked, the online scan, which was made from an earlier printing of the same book, shows the same wording. **These are transcription errors, not retouching by Viemeister.**

| Page | Printed | Our text |
|---|---|---|
| 4 | to **furnish** a key | furnishing |
| 5 | he **become** almost reconciled (printer's error) | became |
| 6 | the **slighest** renumeration (printer's error) | slightest |
| 7 | the box and contents | the box and **the** contents |
| 10 | dated **St. Lous** (printer's error) | St. Louis |
| 11 | certainly **not** less than two years | no less |
| 12 | than **the** accomplishment | "the" missing |
| 13 | made one **of** our association | one **or** our. The Cipher Foundation lists this as a printer's typo, but the print is correct. |
| 15 | that **it** should be sent | that **is** should be sent. Same as above. |
| 15 | not considered **advisabie** (printed; possibly a damaged *l*) | advisable |
| 16 | freely given you for | given **to** you |
| 23 | "All business communications should be addressed to him." | sentence missing |

- Our page 23 also carries Wikisource license text in `paragraphs`. It is not in `text_clean` or `segments`.
- Pages 2, 3, 8, 9, 14, 21 and 22 match the print.

**Corrected copy:** `data/derived/viemeister_photo_check/pamphlet_text_printed.json` holds a per-page text with these fixes and the license text removed. The original file is unchanged.

### Declaration (pages 17–20): no word differences; 94 of 97 markers agree
- The printed markers run 1–10, then every 10 up to (810) with (480) printed twice, then (811)–(816).
- Self-evident and fellow-citizens count as two words each, which confirms the numbering file.
- Three markers sit in intervals that `data/derived/doi_beale.json` already flags as ambiguous:
  - (640) follows "He"; the file's default is "legislature.".
  - (680) follows "of"; the file's default is "acts".
  - The second (480) follows "dissolutions,".
- In each case the printed marker word is the file's listed *alternative*.
- B2 uses none of these numbers. Only B1/B3 tests that rely on the file's default word at 471–480, 631–640 or 671–680 could be affected.

### What this touches
- `beale/m7_internal_keys.py`, which uses the pamphlet's own text as a key. Missing or extra words shift the word numbering after each error.
- `beale/stylometry.py`, `beale/anachronism.py`, `beale/reading_rules.py`, `beale/doi_closure.py` and `beale/user_sources_checks.py`, which read the same segments.
- None of this changes the cipher numbers.

## Re-runs on the corrected inputs (2026-12-05, approved)

**Inputs**
- `data/derived/viemeister_photo_check/beale_papers_text_printed.json` is a copy of `data/sources/beale_papers_text.json` with the 12 fixes applied to `text_clean` and `segments`. Word counts change: narrator 3,960 → 3,968, beale_jan4 2,146 → 2,145, beale_all 2,702 → 2,701.
- **`data/ciphers.json`** is rebuilt by `beale/build_ciphers.py`:
  - B2 `as_printed[589]` is now **188**, with a new `variants` entry.
  - `emended` keeps 138, which the decode needs. B1, B3 and emended B2 are byte-identical to before.

**Results**
- The wrappers live in `data/derived/viemeister_photo_check/rerun/` and so do their outputs. The original `results/` files are left as they were. Added 2026-12-09: `results/M7_internal_keys.json` has since been regenerated on the corrected text (max z 4.27; `results/M7_report.md`, section 16), so the "Before" column of its row below is the file of 2026-12-04. Added 2026-12-10: `results/stylometry.{json,md}` were regenerated on the corrected text on 2026-12-10 and now hold the "On corrected text" figures of the stylometry row (equal to `rerun/stylometry_printed.json` in every value), so the "Before" column of that row is the file of 2026-12-04. Also added 2026-12-10: `results/anachronism.{json,md}` and `results/anachronism_sensitivity.{json,md}` were regenerated on the corrected text on 2026-12-10, so the "Before" column of the anachronism row is the file of 2026-12-04. The rerun here scored the corrected letters against the first run's control passages, cut to the letters' new length; the regenerated file redraws the passages at that length (2,700 tokens by that module's count) and dates 51 more word types. It gives the same 5/797 and log10 LR +3.32, with the letters at the 41st percentile of the 1880s passages (45th in the first run and in the rerun here).

| Check | Before | On corrected text | Conclusion |
|---|---|---|---|
| Pamphlet's own text as a B1/B3 key (`m7_internal_keys`, 115 tests) | max z 4.32, no slip flag | max z 4.27, no slip flag; 54 tests shift by up to ±0.65 | **unchanged: closed** |
| Anachronism, letters vs 1822 | 5/798 dated types, log10 LR +3.31 | 5/797, +3.32 | **unchanged** |
| Stylometry, letters vs narrator | GI 0.85; 0/900 different-author pairs ≥ 0.85 | GI 0.84; 1/900 ≥ 0.84; 75% (was 76%) of same-book pairs are further apart | **unchanged: same author** |
| B2 printed-number checks | 138 ×15 | 138 ×14, 188 ×1; top-15 set unchanged | **unchanged**; the last-digit tests cannot change (both end in 8) and use the emended list anyway |

- `m818_h003` reads `as_printed`, but its only B2 witnesses, Hart and his descendants, are renumbered texts and not usable at #590. No re-run is needed.

## Defaults switched (2026-12-05, approved)

1. **`data/sources/beale_papers_text.json` is now the corrected text.**
   - The 12 fixes are applied to `text_raw`, `text_clean`, `segments` and `paragraphs`, with `n_words` recomputed by the original rule (143/143 paragraphs matched it before the change).
   - The file carries a `corrections` block.
   - The original is `data/sources/beale_papers_text.wikisource.json`, backed up by the coordinator session, which made the same switch in parallel; this version adds the paragraph and text_raw fixes.
   - `wikitext` and `html` stay as the raw Wikisource record.
   - **Caveat:** `beale.stylometry fetch` rebuilds this file from Wikisource and would undo the corrections.
2. **`data/derived/doi_beale.json` is rebuilt by `beale/build_doi_beale.py` with one rule change.**
   - In an irregular interval, the printed marker's own number takes the marked word.
   - Effect: **640 = "He" (letter h, was l) and 680 = "of" (o, was a)**, both no longer ambiguous. No other letter changes.
   - Interior numbers 631–639 and 671–679 keep their forward-count defaults, with both candidates listed. Where the extra word falls is still unknown.
   - The doubled (480) is unchanged: both markers are printed, so both readings stand.
   - The B2 decode is identical, since B2 uses none of these numbers.
   - The pre-change file is `data/derived/doi_beale.pre_photo_markers.json`.
