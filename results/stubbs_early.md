# Stubbs's *Select Charters*, 4th edition (1881), as a key (M8.47; ledger H265)  <!-- us-english: ok -->

Status: done (2026-12-06)

## Where we landed

- **Hammer's pages do not fit the 1881 edition.** In the 4th edition (and the 6th, which keeps its pages) the Articles of the Barons begin on p. 289, John's charter on p. 296 and Henry III's 1225 reissue on p. 353, against Hammer's 284, 292 and 350, which fit the 9th. His letter counts cannot tell the editions apart: over the same stretch of John's charter the 1881 text has 2340 letters and the 9th 2340 (his 2337); the Articles 1969 and 1975 (his 1990). So Hammer keyed a later printing, paged like the 9th; the wording of his documents is in the 1881 text all the same.
- **The 1881 text of the documents is the 9th's text, to within a few words.** Aligned word by word, the 1881 sections differ from the 9th edition's by 1.1, 0.5, 1.4, 1.6, 1.1 offset changes per 100 words (Articles, John 1215, Henry III 1216, 1217, 1225), about the level of two OCR runs; the edition's own changes are a handful: Davis restored some words to the Articles ('nisi aliter esse debeat', 'habet per judicium', 'per cartas quas rex ...') and spelled out an abbreviated name and modernized a spelling in John's charter ('Penbrok' > 'Penbrociae', 'optinuimus' > 'obtinuimus'), and the 1881 Articles cite Blackstone's *Charters* where the 9th cites the *Statutes of the Realm*.
- **OCR error.** Against McKechnie's clean Latin of the 1215 charter and the Articles, the 1881 copy shifts the word count 0.54 times per 100 words and misreads 0.67% of initials (OCR and edition drift together); the 1888 copy 1.01 and 1.15%. The two copies differ from each other by 0.54 word events and 0.25 letter events per 100.
- **H265, the 1881 book as a key: no key.** B3: no family crosses; **evidence against** (word-count keys found 84% of the time, closed for them; letter-count keys 73%, evidence against); B1 part 2 = B1[206:]: no family crosses; **too weak to decide** (word-count keys found 61% of the time, evidence against for them; letter-count keys 31%, too weak to decide); B1: no family crosses; **evidence against** (word-count keys found 75% of the time, evidence against for them; letter-count keys 51%, evidence against). Coverage: the 4th edition's text (1881), every start, word counts under both hyphen conventions and letter counts, English and Latin quadgram models, B2-like keys with Beale's numbering slips at this copy's measured OCR error. Keys whose plaintext is Latin: planted Latin-plaintext keys are found 23% (words) and 7% (letters) for B3, 3% (words) and 3% (letters) for B1p2, 7% (words) and 0% (letters) for B1 of the time.
- **Hammer's Stubbs keytexts in a pre-1885 text: no key.** His Methods I-IV with his lags on his three keytexts as printed in 1881, at his word counts (the 1225 text in two readings, the Articles from either opening), find nothing; planted keys, re-noised at this copy's OCR error, are found B3 82% (closed), B1 part 2 = B1[206:] 79% (evidence against), B1 79% (evidence against) of the time (mean over keytexts and Methods I and III). So his Stubbs keytexts are now covered in a text Beale could have held, at the bands given; the 1225 text is the same abbreviated page in 1881 as in 1913, so the reconstruction (3a) is again the nearest reading of what he keyed.
- **Alphabet walks (construction source): none.** Planted walks found B3 72%, B1 part 2 = B1[206:] 20%, B1 15% of the time.
- **Date (A6).** The 4th edition is of 1881, earlier than the pamphlet of 1885; Stubbs's first edition is of 1870. Editions 1-3 (1870, 1874, 1876) are not held; the 1881 text of the Magna Carta documents is the 9th's to within a few words, so they are unlikely to differ much there.

## 1. Question

M8.40 (H258) scanned the 9th edition of Stubbs's *Select Charters* (1913, revised by H. W. C. Davis) and found Hammer's pages and counts fit it; but that text is not one Beale could have used (acceptance rule A6). The Internet Archive holds one edition earlier than 1885, the 4th (Oxford 1881), and the 6th (1888); both were fetched (catalog S75). Questions: where do the Magna Carta documents fall in the 1881 book and does Hammer's citation fit it; how far does its text of those documents differ from the 9th edition's; and is any part of the 1881 book (202,600 words, 1,071,000 letters) a key for B1, B1 part 2 or B3, by word count or letter count, in English or Latin? Key length: each scan counts the book's own words or letters from a start; Beale's DoI numbering (1312) is not involved.


## 2. The two copies, the sections and Hammer's pages (step 1)

| copy | file | bytes | running heads dropped | pages read from heads | words (h1 / hs) | letters |
|---|---|---|---|---|---|---|
| 1881, 4th ed., Oxford 1881 (primary) | `selectchartersot00stubrich_djvu.txt` | 1,572,904 | 547 | 376 (2-474) | 202,557 / 202,905 | 1,071,013 |
| 1888, 6th ed., Oxford 1888 (second copy, A5) | `selectchartersot00stubiala_djvu.txt` | 1,570,420 | 503 | 221 (222-498) | 202,251 / 202,626 | 1,068,054 |

The clean text is built as in M8.40: running heads dropped, words hyphenated at a line end joined, everything else kept (footnotes included). Pages are read from the running heads and interpolated where a head is missing or misread; in the 1888 copy fewer heads are read, so its pages lean more on the interpolation, but both copies give the pages of the table of contents.

| document | page (1881) | page (1888) | contents page (1881) | 9th ed. (M8.40) | Hammer |
|---|---|---|---|---|---|
| Articles of the Barons: heading | 289 | 289 | 289 | 284 | 284 |
| Articles of the Barons: Latin 'Ista sunt Capitula' | 290 | 290 |  | 285 |  |
| Great Charter 1215: heading | 296 | 296 | 296 | 291 |  |
| Great Charter 1215: Latin 'JOHANNES Dei gratia' | 296 | 296 |  | 292 | 292 |
| First Charter of Henry III 1216: heading | 339 | 339 | 339 ('33*9') |  |  |
| First Charter of Henry III 1216: Latin | 340 | 340 |  |  |  |
| Second Charter of Henry III 1217: heading | 344 | 344 | 344 |  |  |
| Second Charter of Henry III 1217: Latin | 344 | 344 |  | 344 |  |
| Third Charter of Henry III 1225: heading | 353 | 353 | 353 | 349 |  |
| Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia' | 353 | 353 |  | 350 | 350 |
| Order for Inquiry 1215: heading (end of the first section range) | 306 | 306 |  |  |  |
| Third Charter of Henry III 1225: last line (end of the second range) | 354 | 354 |  |  |  |

Hammer cites p. 284 for the Articles, p. 292 for John's charter and p. 350 for the 1225 reissue. In the 4th edition those pages hold John's writ of 1207 for the assessment of the thirteenth, article 17 of the Articles, and the Charter of the Forest (1217); the documents fall on pp. 289, 296 and 353. The 6th edition of 1888 keeps the 4th's pagination. Hammer's pages are the 9th edition's.

| Hammer's line | reading | first words | Hammer's words | Hammer's letters | letters in his words (1881) | letters in his words (1888) | words to reach his letters (1881) | words to reach his letters (1888) |
|---|---|---|---|---|---|---|---|---|
| 2 | John 1215, preamble and text | JOHANNES Dei gratia rex Angliae dominus Hyberniae dux | 363 | 2337 | 2301 | 2292 | 367 | 369 |
| 4 | Articles, from 'Ista sunt Capitula' | Ista sunt Capitula quae Barones petunt et dominus | 344 | 1990 | 1984 | 1979 | 345 | 346 |
| 4 | Articles, heading sentence omitted, from '1. Post decessum' | Post decessum antecessorum haeredes plenae aetatis habebunt haereditatem | 344 | 1990 | 1982 | 1982 | 345 | 346 |
| 3 | Henry 1225, reconstructed (Stubbs's 1217 preamble, McKechnie's 1217 articles) | HENRICTJS Dei gratia rex Angliae dominus Hiberniae dux | 284 | 1725 | 1686 | 1685 | 291 | 291 |
| 3 | Henry 1225 as printed on pp. 353-354 (abbreviated) | HENRICUS Dei gratia et emendationem regni nostri as | 284 | 1725 | 1471 | 1471 | 328 | 327 |

Counted in the OCR's own words, the 1881 copy falls short of Hammer's letters for John's charter (2301 against 2337) because the OCR splits several words ('ven rabilium', 'neces saria', 'confirm avimus'), so his 363rd word comes about five words earlier in the text. Counted over the same stretch of text as the 9th edition's first N words (the copy's words aligned with the 9th's), the letter counts agree:

| keytext | Hammer's letters | 9th ed. (row4), first N words | 1881, the same stretch | 1888, the same stretch |
|---|---|---|---|---|
| 2 (John 1215, preamble and text) | 2337 | 2340 | 2340 (368 words) | 2347 (371 words) |
| 4a (Articles, from 'Ista sunt Capitula') | 1990 | 1969 | 1965 (342 words) | 1968 (343 words) |
| 4b (Articles, heading sentence omitted, from '1. Post decessum') | 1990 | 1975 | 1969 (341 words) | 1972 (342 words) |

So the letter counts fit the 1881 wording as well as the 9th's (within 4 letters for John's charter and the Articles); only the pages distinguish the editions. The 1225 reissue is printed in the same abbreviated form in 1881 as in 1913 ('1-17. Correspond with M. C. 1217, artt. 1-21.'), so as in M8.40 the reconstruction (3a) and the printed page (3b) are both kept.


## 3. OCR error and edition drift (steps 1-2)

Measured with `edition_drift`'s monotone aligner as in M8.40: an *event* is a change of the word (or letter) offset between two aligned runs; *g* is the share of words in same-offset gaps whose initial differs. Against McKechnie's Latin the rate is OCR error plus edition drift. 1881 against 1888 is two scans of a book kept in the same pages, so it is the sum of both copies' OCR error plus whatever Stubbs changed between the 4th and 6th editions.

| comparison | words aligned | word events per 100 words (h1) | wrong initials (g) | letters aligned | letter events per 100 letters |
|---|---|---|---|---|---|
| 1881: 1215 charter vs McKechnie | 3,515 | 0.37 | 0.80% | 20,607 | 1.30 |
| 1881: Articles of the Barons vs McKechnie | 1,991 | 0.85 | 0.45% | 11,337 | 0.98 |
| 1888: 1215 charter vs McKechnie | 3,553 | 1.10 | 1.07% | 20,654 | 1.45 |
| 1888: Articles of the Barons vs McKechnie | 2,000 | 0.85 | 1.30% | 11,353 | 1.08 |
| 1881: both documents pooled | 5,506 | 0.54 | 0.67% | 31,944 | 1.18 |
| 1888: both documents pooled | 5,553 | 1.01 | 1.15% | 32,007 | 1.32 |
| 1881 vs 1888, whole book | 202,481 | 0.54 | 0.55% | 1,070,795 | 0.25 |

Event sizes, 1881 vs 1888 (words): +1: 481, -1: 352, +-2: 89, 3..12: 157, 13..42: 4, >42: 1.

**Edition drift from the 9th edition, section by section** (each copy's section aligned with M8.40's row4 text, the 1913 printing; the rates include both scans' OCR error):

| section | words (1881 / 1888 / 9th) | 1881 vs 9th: word events per 100 (g) | 1888 vs 9th | 1881 vs 1888 | 1881 vs 9th: letter events per 100 |
|---|---|---|---|---|---|
| Articles of the Barons | 2,046 / 2,059 / 2,041 | 1.12 (0.3%) | 1.12 | 0.78 | 0.36 |
| Great Charter 1215 | 3,634 / 3,668 / 3,628 | 0.53 (0.6%) | 1.23 | 1.13 | 0.31 |
| First Charter of Henry III 1216 | 1,245 / 1,245 / 1,268 | 1.37 (2.3%) | 1.63 | 0.89 | 0.60 |
| Second Charter of Henry III 1217 | 857 / 866 / 865 | 1.64 (0.7%) | 2.43 | 1.41 | 0.60 |
| Third Charter of Henry III 1225 | 372 / 370 / 370 | 1.08 (3.2%) | 0.54 | 0.54 | 0.36 |

Whole book, 1881 against the 9th: 202,557 against 185,299 words, 75% of the 1881 words in aligned runs (Davis's revision dropped, added and rearranged documents and notes), 0.95 offset changes per 100 words.

Read word by word, most of the section differences are OCR (the Internet Archive's OCR turns Latin 'nec', 'tunc', 'eam', 'terram' into 'nee', 'tune', 'earn', 'terrain' in both early copies, and splits words at line ends the 9th's OCR joins). The edition's own changes are few: words Davis restored to the Articles ('nisi aliter esse debeat', 'habet per judicium', 'per cartas quas rex', 'archiepiscopi et alio-', 'quos secum vocare'), spellings ('Cygoniis'/'Cygony', 'Medewaye'/'Medeweye', 'optinuimus'/'obtinuimus', 'aforestatae'/'afforestatae', 'Mark'/'Marc'), a name given in full ('Penbrok'/'Penbrociae'), and the source lines (Blackstone in 1881, the *Statutes of the Realm* in 1913).

**Primary copy.** 1881, as the brief fixes (the only pre-1885 edition held); it is also the copy with the lower word error against McKechnie (0.54 vs 1.01 events per 100 words). 1888 is the second copy for acceptance rule A5.


## 4. Design (steps 3-4)

M8.40's design and code, unchanged (`beale/m840_stubbs.py`, imported; its paths and copies rebound to this workstream's files), with its accepted deviations from the start: the OCR-tolerant matcher as a fourth decipherment family on words and letters, the two word streams pooled for the matcher's null (deviation 3), and keys planted at the primary copy's own rate against McKechnie (deviation 4). Only the section finder is new (`m847_stubbs_early.section_offsets`), because this OCR misreads the headings ('AETICLES OF THE BAKOXS', 'OBDER FOR INQUIRY', 'FIKST CHARTER', 'HEXRICUS', 'HENRICTJS').

**Targets.** B1 (520 numbers, largest 2,906), B1 part 2 = `B1[206:]` (314), with `B1[207:]` (313) in the same family as a boundary check, and B3 (618, largest 975); B1 also as its 509 numbers <= 1312, and B1 part 1 (`B1[:206]`) by the alphabet-walk detector.

**Families (per cipher).** Four decipherment families, each at alpha = 0.01 / 4 (family-wise 0.01 per cipher):

- *slide*: whole-book slides (word h1, word hs, letters; English and Latin quadgrams).
- *matcher*: whole-book OCR-tolerant matcher (words h1, words hs, letters; M8.8's rz).
- *sec*: slides with starts in the Magna Carta sections (1881 pp. 290-306, the Articles and John's charter; pp. 340-354, Henry III's reissues 1216-1225).
- *proto*: Hammer's protocol on his three Stubbs keytexts as printed in 1881 (Methods I-IV, his lags).
- and one construction-source family at alpha = 0.01 (claim type B): alphabet-walk slides (words h1 and hs; construction source, claim type B).

Statistics, null and controls as M8.40 section 4: slides are `m6_keysearch.slide_scores` z over every start; the matcher is `newspapers.issue_scan` (M8.8's rz, GPD tail, (alpha/4)/K per candidate); Hammer's protocol is `m838_h255.protocol_scores` with z against 100 shuffles per cell. Null: 300 shuffles per cipher through every cell of the slide, section, protocol and alpha families (threshold = max of the empirical quantile and a Gumbel fit at 1 - alpha) and 8 shuffles per cipher and stream for the matcher. Planted controls: B2-like keys with Beale's numbering slips (DoI rate), keyed at a random start of the 1881 copy, the stream re-noised at the measured rate; natural controls keyed on McKechnie's clean 1215 text and scanned on the 1881 book; protocol controls on each keytext re-noised; walk controls. The shuffles and plants use M8.40's seeds, so they are the same draws laid on a different book.

**Rates used** (M8.40's rule): words h1 r = 0.54 events per 100 words, g = 0.67% (the 1881 copy against McKechnie); letters r = 0.25, g = 0.28% (copy vs copy); sensitivity arm at the copy-vs-copy word rate r = 0.54 (here almost the same as the main rate, so this arm is a replicate rather than a stress test).

**Decision rules.** A *crossing* is any family's best score at or above its frozen threshold on the 1881 copy; it goes through `results/acceptance_rule.md` A1-A7 (the 1888 copy serves A5) and is reported whatever happens. If no decipherment family crosses for a cipher, its H265 band is the weaker of the word-count power (slide, matcher or section) and the letter-count power; Hammer's own keytexts by the protocol's mean power over keytexts x Methods I and III; alphabet walks by the walk controls. Bands: closed >= 0.80, evidence against 0.50-0.80, too weak to decide < 0.50.


## 5. Pre-registration

Written 2026-12-06T13:04:59 from `data/derived/stubbs_early/frozen.json`, from nulls and planted controls only, before any score of B1, B1 part 2 or B3 against the 1881 or 1888 book, and committed before the real pass (`M8.47: threshold and control power frozen before the real Stubbs 1881 pass`).

**Thresholds** (z for slides, sections, protocol and alpha; rz for the matcher):

| family | alpha | B3 (618) | B1 part 2 = B1[206:] (314; B1[207:] in the same family) | B1 (520; and its 509 numbers <= 1312) |
|---|---|---|---|---|
| whole-book slides (word h1, word hs, letters; English and Latin quadgrams) | 0.0025 | **5.72** (empirical 5.53, Gumbel 5.72; null median 4.73) | **5.85** (empirical 5.72, Gumbel 5.85; null median 4.81) | **5.86** (empirical 5.61, Gumbel 5.86; null median 4.87) |
| whole-book OCR-tolerant matcher (words h1, words hs, letters; M8.8's rz) | 0.0025 | **7.60** / **7.60** / **7.90** (w1 / ws / letters; GPD point 6.24 / 6.24 / 7.00; K = 24,560) | **4.64** / **4.64** / **6.48** (w1 / ws / letters; GPD point 4.16 / 4.16 / 5.98; K = 24,464) | **6.89** / **6.89** / **9.52** (w1 / ws / letters; GPD point 5.66 / 5.66 / 8.38; K = 24,464) |
| slides with starts in the Magna Carta sections (1881 pp. 290-306, the Articles and John's charter; pp. 340-354, Henry III's reissues 1216-1225) | 0.0025 | **5.08** (empirical 4.84, Gumbel 5.08; null median 4.18) | **5.38** (empirical 5.28, Gumbel 5.38; null median 4.25) | **5.45** (empirical 5.39, Gumbel 5.45; null median 4.31) |
| Hammer's protocol on his three Stubbs keytexts as printed in 1881 (Methods I-IV, his lags) | 0.0025 | **4.83** (empirical 4.47, Gumbel 4.83; null median 3.02) | **4.90** (empirical 4.53, Gumbel 4.90; null median 3.08) | **4.82** (empirical 4.56, Gumbel 4.82; null median 3.00) |
| alphabet-walk slides (words h1 and hs; construction source, claim type B) | 0.01 | **5.93** (empirical 5.86, Gumbel 5.93; null median 4.87) | **5.94** (empirical 5.89, Gumbel 5.94; null median 5.05) | **5.91** (empirical 5.78, Gumbel 5.91; null median 5.00) |

For comparison, M8.40's frozen thresholds on the 9th edition were 5.67-5.90 (slides), 5.73-8.32 (matcher), 5.14-5.41 (sections), 4.71-5.06 (protocol) and 5.85-6.01 (alpha).

**Power** (share of planted keys found; by the pipeline as a whole, then by family: slide / matcher / section):

| control | B3 (618) | B1 part 2 = B1[206:] (314; B1[207:] in the same family) | B1 (520; and its 509 numbers <= 1312) |
|---|---|---|---|
| word count, English, h1 (main) | **84%** (17% / 84% / 1%; n = 100) | **61%** (2% / 61% / 0%; n = 100) | **75%** (3% / 75% / 0%; n = 100) |
| letter count, English (main) | **73%** (28% / 72% / 2%; n = 100) | **31%** (9% / 31% / 0%; n = 100) | **51%** (14% / 50% / 1%; n = 100) |
| word count, hyphenated = 2 words | **97%** (17% / 97% / 3%; n = 30) | **73%** (3% / 73% / 0%; n = 30) | **67%** (3% / 67% / 0%; n = 30) |
| word count at the copy-vs-copy rate | **90%** (16% / 90% / 4%; n = 50) | **70%** (6% / 70% / 0%; n = 50) | **90%** (6% / 90% / 2%; n = 50) |
| word count, Latin plaintext | **23%** (23% / 0% / 0%; n = 30) | **3%** (3% / 0% / 0%; n = 30) | **7%** (7% / 0% / 3%; n = 30) |
| letter count, Latin plaintext | **7%** (7% / 0% / 0%; n = 30) | **3%** (0% / 0% / 3%; n = 30) | **0%** (0% / 0% / 0%; n = 30) |
| word count, OCR noise only (no Beale slips) | **100%** (43% / 100% / 0%; n = 30) | **100%** (17% / 100% / 0%; n = 30) | **100%** (30% / 100% / 0%; n = 30) |
| word count, exact | **100%** (100% / 100% / 0%; n = 10) | **100%** (100% / 100% / 0%; n = 10) | **100%** (100% / 100% / 10%; n = 10) |
| word count, start in the Magna Carta sections | **92%** (18% / 90% / 20%; n = 50) | **58%** (2% / 58% / 2%; n = 50) | **66%** (0% / 66% / 2%; n = 50) |
| letter count, start in the Magna Carta sections | **68%** (30% / 66% / 40%; n = 50) | **26%** (4% / 26% / 4%; n = 50) | **40%** (10% / 36% / 12%; n = 50) |
| natural: keyed on McKechnie's 1215 text, scanned on the 1881 book (words) | **84%** (14% / 84% / 20%; n = 50) | **30%** (0% / 30% / 0%; n = 50) | **54%** (0% / 54% / 0%; n = 50) |
| natural: the same, letters | **53%** (17% / 53% / 17%; n = 30) | **3%** (0% / 3% / 0%; n = 30) | **23%** (3% / 23% / 7%; n = 30) |
| fabricated alphabet walk (alpha family) | **72%** (n = 40; median z 8.01) | **20%** (n = 40; median z 4.85) | **15%** (n = 40; median z 5.09) |
| Hammer's protocol, mean (min) over keytexts x Methods I, III | **82%** (63%) | **79%** (63%) | **79%** (57%) |

The matcher's power uses the refinement of the candidates a full scan would refine near the true start; full scans of planted keys check it (refined z near the truth, full scan vs shortcut): B3: full 9.28 vs 7.46; B3: full 5.93 vs 5.93; B3: full 10.39 vs 10.39; B1p2: full 9.16 vs 9.16; B1p2: full 5.66 vs 5.66; B1p2: full 7.70 vs 7.70; B1: full 3.40 vs 3.40; B1: full 9.06 vs 9.06; B1: full 10.75 vs 10.75.


**Bands if no family crosses:**

| cipher | word-count keys | letter-count keys | H265 band | Hammer's Stubbs keytexts (1881) | alphabet walks |
|---|---|---|---|---|---|
| B3 (618) | 84% | 73% | evidence against | closed (82%) | evidence against (72%) |
| B1 part 2 = B1[206:] (314; B1[207:] in the same family) | 61% | 31% | too weak to decide | evidence against (79%) | too weak to decide (20%) |
| B1 (520; and its 509 numbers <= 1312) | 75% | 51% | evidence against | evidence against (79%) | too weak to decide (15%) |

(The column 'H265 band' is computed by M8.40's `bands`, whose key is named for its own ledger row, H258.)


## 6. Result (the real pass)

Scored 2026-12-06T13:05:20, after the freeze commit.

| cipher | family | best score | threshold | crosses | where |
|---|---|---|---|---|---|
| B3 | slide | 5.02 | 5.72 | no | quad B3 L en, start 1065083 |
| B3 | matcher | 4.97 | 7.90 | no | matcher B3 L, start 1033753 |
| B3 | sec | 3.85 | 5.08 | no | quad B3 L en, start 571472 |
| B3 | proto | 2.87 | 4.83 | no | proto B3 2 III -8 en |
| B3 | alpha | 5.07 | 5.93 | no | alpha B3 w1, start 96194 |
| B1 part 2 = B1[206:] | slide | 5.40 | 5.85 | no | quad B1p2 L en, start 749995 |
| B1 part 2 = B1[206:] | matcher | 3.52 | 4.64 | no | matcher B1p2 w1, start 7667 |
| B1 part 2 = B1[206:] | sec | 4.18 | 5.38 | no | quad B1p2_207 L en, start 571486 |
| B1 part 2 = B1[206:] | proto | 2.94 | 4.90 | no | proto B1p2 4a III -5 en |
| B1 part 2 = B1[206:] | alpha | 5.39 | 5.94 | no | alpha B1p2_207 ws, start 184976 |
| B1 | slide | 5.14 | 5.86 | no | quad B1 L en, start 747828 |
| B1 | matcher | 4.27 | 6.89 | no | matcher B1 ws, start 8179 |
| B1 | sec | 4.06 | 5.45 | no | quad B1 L en, start 574653 |
| B1 | proto | 2.98 | 4.82 | no | proto B1 3b I 4 la |
| B1 | alpha | 4.75 | 5.91 | no | alpha B1_part1 w1, start 189455 |

Second copy (1888; for A5 only, against the same thresholds):

| cipher | family | best score | threshold | crosses | where |
|---|---|---|---|---|---|
| B3 | slide | 4.59 | 5.72 | no | quad B3 L en, start 1062237 |
| B3 | matcher | 5.32 | 7.90 | no | matcher B3 L, start 952621 |
| B3 | sec | 4.16 | 5.08 | no | quad B3 L en, start 568212 |
| B3 | proto | 3.00 | 4.83 | no | proto B3 4a I -1 la |
| B3 | alpha | 5.25 | 5.93 | no | alpha B3 ws, start 51311 |
| B1 part 2 = B1[206:] | slide | 5.10 | 5.85 | no | quad B1p2 L en, start 601476 |
| B1 part 2 = B1[206:] | matcher | 3.44 | 4.64 | no | matcher B1p2 w1, start 191411 |
| B1 part 2 = B1[206:] | sec | 3.97 | 5.38 | no | quad B1p2 L en, start 571641 |
| B1 part 2 = B1[206:] | proto | 2.85 | 4.90 | no | proto B1p2_207 3a IV -2 en |
| B1 part 2 = B1[206:] | alpha | 5.28 | 5.94 | no | alpha B1p2 ws, start 194179 |
| B1 | slide | 4.76 | 5.86 | no | quad B1_in_key L en, start 748523 |
| B1 | matcher | 4.18 | 6.89 | no | matcher B1 ws, start 54744 |
| B1 | sec | 4.42 | 5.45 | no | quad B1 L en, start 651779 |
| B1 | proto | 2.76 | 4.82 | no | proto B1 3b I 4 la |
| B1 | alpha | 4.97 | 5.91 | no | alpha B1_part1 w1, start 7048 |

Best decodes on the 1881 copy (first 60 letters; triage tags where the stream is words):

- B3 slide (quad B3 L en, z 5.02): `rsoeesoeseestrttstaeanoubnisnesutaoikkrenaeeeferkedcssarrset` 
- B3 sec (quad B3 L en, z 3.85): `snetecejceorinamstnainaereoesniittrientodrpeoeapeutncmntscca` 
- B3 alpha (alpha B3 w1, z 5.07): `tcejpsemerpspueajpatacudmjejjccmcsdseedrfssrifhlecdnsemdteej` {'decode_ioc': 0.0755, 'cap_density': 0.093, 'index_like': 0.522}
- B1p2 slide (quad B1p2 L en, z 5.40): `eirmerenrtnedeeaetenelinrenreetzeslessederaanernremedotssnse` 
- B1p2 sec (quad B1p2_207 L en, z 4.18): `eomlmeoanredteuadtreicteioepiannalefreorarinolsecmrcsrpntren` 
- B1p2 alpha (alpha B1p2_207 ws, z 5.39): `adslaseeviadtstdpdissmmmsatnsqqcqcpudeedacbeerenlsalmepvmdpq` {'decode_ioc': 0.0821, 'cap_density': 0.065, 'index_like': 0.566}
- B1 slide (quad B1 L en, z 5.14): `teuannielagdeegrnededensradtansseidszreksereumfeeretefinnrer` 
- B1 sec (quad B1 L en, z 4.06): `srsongritroaatadtutribrnpdaeetaxopircretsonnaldmunahusruepti` 
- B1 alpha (alpha B1_part1 w1, z 4.75): `ciavoopcaaopscsootstoociahpstotoaootfioeedoscvwatapootpocabo` {'decode_ioc': 0.1136, 'cap_density': 0.065, 'index_like': 0.507}

## 7. Band per cipher

| cipher | H265: Stubbs 4th ed. (1881) as a key | word-count keys | letter-count keys | Hammer's Stubbs keytexts in the 1881 text | alphabet walk (construction source) |
|---|---|---|---|---|---|
| B3 (618) | no key; **evidence against** (word 84%, letter 73%) | closed (84%) | evidence against (73%) | no key; **closed** (82%) | no walk; **evidence against** (72%) |
| B1 part 2 = B1[206:] (314; B1[207:] in the same family) | no key; **too weak to decide** (word 61%, letter 31%) | evidence against (61%) | too weak to decide (31%) | no key; **evidence against** (79%) | no walk; **too weak to decide** (20%) |
| B1 (520; and its 509 numbers <= 1312) | no key; **evidence against** (word 75%, letter 51%) | evidence against (75%) | evidence against (51%) | no key; **evidence against** (79%) | no walk; **too weak to decide** (15%) |

**Coverage.** Text: Stubbs, *Select Charters*, 4th edition (Oxford 1881), the whole book in the University of California copy (Internet Archive `selectchartersot00stubrich`; the 6th edition of 1888, same pagination, as second copy): every start, word counts with hyphenated words as one and as two words, letter counts, English and Latin quadgram models; Hammer's three keytexts in five readings under his protocol. Not covered: the 1st-3rd editions (1870, 1874, 1876) except where their text is the same; keys counted with running heads, side notes or line numbers; codes other than a book cipher.


## 8. Deviations (from the brief)

- *M8.40's accepted deviations adopted from the start* (brief): matcher as a fourth family on words and letters; pooled word-stream matcher null (3); planting at the primary copy's own rate (4).
- *Section finder replaced* (2026-12-06, before any null): M8.40's patterns did not match this OCR's misread headings; `section_offsets` here tolerates them and also marks the end of the 1216 and 1217 charters for the drift table. The section family's ranges are defined as in M8.40 (the Articles to the end of John's charter; Henry III's 1216 charter to the end of the 1225 charter).
- *Sensitivity arm* (noted, not changed): M8.40's rule plants the 'word_hi' arm at the copy-vs-copy rate; here that rate (0.54) is almost the main rate (0.54), so the arm is a replicate.
- *Seeds*: the shuffles and planted keys reuse M8.40's seed strings, so the draws are the same as M8.40's laid on a different book.
- *Controls split over two processes* (2026-12-06, during calibration): when the matcher null finished, a second process ran the controls for B1 and B1 part 2 in reverse order beside the first; the two overlapped on nine B1 part 2 arms, whose records are duplicated in `controls_B1p2.jsonl` and identical (same seeds), so power is unchanged.
- *Matcher threshold for B1 part 2 words* (noted, not changed): the frozen GPD threshold on the pooled word streams is 4.64, lower than M8.40's 6.38 on the 9th edition; it is the pre-registered rule's output and is kept, so B1 part 2's word-stream matcher is the most permissive cell of this pass.

## 9. What would change the verdict

- The 1st-3rd editions (1870, 1874, 1876), not held online in the Internet Archive.
- A cleaner copy of the 4th edition (a lower OCR rate) or a matcher with letter-level events, where a band is short of closed.
- A key counted with a convention not tried (running heads, side notes or footnote numbers counted; Roman numerals as words).

## Files

- Code: `beale/m847_stubbs_early.py`, `beale/m847_report.py`, `beale/m847_run.sh` (imports `beale/m840_stubbs.py`).
- Data: `data/derived/stubbs_early/` (`texts/`, `sections.json`, `ocr.json`, `null_*.jsonl`, `mnull/`, `controls_*.jsonl`, `proto_ref_*.npz`, `frozen.json`, `real.json`, `run.log`).
- Rebuild: `.venv/bin/python -I beale/m847_stubbs_early.py texts`, `sections`, `ocr`; `beale/m847_run.sh` (NUMBA_NUM_THREADS=2, two processes); `freeze`; commit; `score`; `report`.
