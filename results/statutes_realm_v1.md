# *The Statutes of the Realm*, vol. I, as a key (M8.43; ledger H261)  <!-- us-english: ok -->

Status: done; no key; B3 evidence against; B1 part 2 = B1[206:] too weak to decide; B1 too weak to decide (2026-12-06)

## Where we landed

- **The columns are interleaved by block, not by line.** The OCR reads each column (or part-column) as a block, so the original-language text and the English translation alternate about every 26 lines (2,152 switches over 48,789 labeled lines); 3.1% of lines sit in blocks that mix the languages and 413 long lines (0.9% of the body) run two columns together. So the volume was rebuilt as two streams, English (288,578 words) and Latin/Norman French (208,574 words), each line assigned by its block's language.
- **The charters are all here; Hammer's counts do not fit this edition.** The Articles of the Barons, John 1215, Henry III 1216, 1217 and 1225 are printed in the Charters of Liberties in record type (abbreviated Latin), and the 1225 charter again, in Latin and English, as the 1297 inspeximus (Statutes p. 114). Record type has fewer letters per word: Hammer's first 363 words of John's charter have 1838 letters here against his 2337, his 284 of Henry 1225 1416 against 1725. The English 1225 is a different translation from Swindler's: 2690 letters in his 676 words (his 2852), 2694 in 671 (2806), 1791 in 456 (2280).
- **OCR error is three to four times Stubbs's.** Against the proofread Wikisource copy of the same edition, the English stream shifts the word count 1.49 times per 100 words (initials wrong 0.35%); the record-type Latin 1.73 (against McKechnie's 1217, aligned on initials, 2.16, initials wrong 5.9%). Several charters lost their decorated first line, and the engraved facsimiles were read as garble.
- **H261, the volume as a key: no key.** B3: no family crosses; **evidence against** (word-count keys found 87% of the time, letter-count keys 52%); B1 part 2 = B1[206:]: no family crosses; **too weak to decide** (word-count keys found 21% of the time, letter-count keys 14%); B1: no family crosses; **too weak to decide** (word-count keys found 49% of the time, letter-count keys 28%). Coverage: the whole volume in this one OCR copy, rebuilt as an English and an original-language stream, every start, word counts under both hyphen conventions and letter counts, English and Latin quadgram models, B2-like keys with Beale's numbering slips at this copy's measured OCR error.
- **Hammer's protocol on this volume's texts: no key.** Nine keytexts (John 1215 and Henry 1225 as OCR'd and with the lost opening restored, the Articles from either opening, and the English 1225 cut to his runs 6, 8 and 9); planted keys, re-noised at this copy's error, are found B3 51% (evidence against; 1225 texts 54%, evidence against), B1 part 2 = B1[206:] 29% (too weak to decide; 1225 texts 37%, too weak to decide), B1 44% (too weak to decide; 1225 texts 48%, too weak to decide) of the time.
- **Alphabet walks (construction source): none.** Planted walks found B3 18%, B1 part 2 = B1[206:] 0%, B1 5% of the time.
- **Hammer's 1225 texts.** Latin: now held in a second edition (record type) and scanned under his protocol and by the whole-volume scans. English: the 1225 charter in English is now held and scanned, but in the Statutes' translation, not Swindler's: Hammer's own English texts (runs 6, 8, 9) are covered only as far as the two translations share initials, which the letter counts above say they do not word for word.
- **Date (A6) and second copy (A5).** The volume was printed in 1810, so this edition existed by 1822. There is no second full copy: the Wikisource transcription covers only pdf pages 1-108 (front matter, introduction, charters to the Articles of the Barons); a hit elsewhere would need another scan of the 1810 volume (with a manifest first) before A5 could be judged.

## 1. Question

Carl Hammer (1970) tried Magna Carta as the key of B1 and B3 in twelve versions (Table 1 of NSA DOCID 656733): Latin from Stubbs's *Select Charters* (John 1215, Henry III 1225, the Articles of the Barons) and a Britannica preamble, English from Swindler's *Magna Carta: Legend and Legacy* (John 1215 and Henry 1225, runs 6-12). M8.38 and M8.40 covered the Latin from Stubbs; the English 1225 charter was not held. *The Statutes of the Realm*, vol. I (printed 1810; held as the Internet Archive OCR of the 1963 Dawsons facsimile, catalog S74), prints the charters of 1215, 1216, 1217 and 1225 in record-type Latin and the 1225 charter again in the 1297 inspeximus, with the standard English translation beside it. Questions: where are these texts in the volume and do Hammer's word counts fit them; is any part of the volume a key for B1, B1 part 2 or B3 by word or letter count, in English or Latin; do Hammer's own protocol and word counts find anything on these texts; and are his 1225 texts now covered? Key length: each scan counts the volume's own words or letters from a start; Beale's DoI numbering (1312) is not involved, except that B1 is also scanned as its 509 numbers <= 1312.


## 2. Design

### 2.1 Cleaning and the two columns (step 1)

The input is one OCR text layer (3,054,329 bytes, 86,382 lines). Dropped: 180 Google watermark lines ('Digitized by Google', 'Original from PENN STATE'), 71 signature marks ('VOL. I.'), 4,421 lines with fewer than three letters (page numbers, rules, stray marks), and 6,772 lines in blocks whose lines are all shorter than 30 characters (marginal notes, short headings, stray fragments); 16 lines in blocks with no line long enough to label. Running heads are mostly not captured as separate lines in this OCR; those that are fall under the short-line rules. Footnotes are kept (as M8.40 kept them). The engraved facsimiles of several charters were OCR'd as garble and some pages carry show-through text; no rule separates these from record-type Latin reliably (quadgram scores overlap), so they are kept and count as OCR noise.

*Interleaving.* Each line with at least 12 letters was labeled English, Latin or French by the best of three quadgram models ({'en': 28335, 'fr': 11369, 'la': 11133}). Over the 48,789 labeled lines in OCR order the label switches 4,154 times (8.5 per 100 lines); 91% of lines lie in same-language runs of five or more, 3.6% are isolated. Blocks (runs of lines between blank lines) are nearly always one language: 76 blocks (1,508 lines) mix two languages, mostly quotations in the introduction and tables of abbreviations. In the body, 413 of 3,225 long lines (> 72 characters) have halves in different languages, i.e. the OCR ran the two columns together on about 0.9% of body lines. So the interleaving is by block: the English and the original text alternate 2,152 times (English runs average 26 lines, median 5), and a reader counting through one language would meet the other every column in OCR order.

*Rebuilt streams.* Every kept line takes its block's majority language (English vs Latin and Norman French together, the 'original-language' column); in mixed blocks each line keeps its own label. Each stream is the concatenation of its lines in OCR order, line-end hyphens joined; '&' counts as a word ('et' in the original stream, 'and' in the English; '&c' as 'etc').

| stream | lines | words (h1 / hs) | letters |
|---|---|---|---|
| English (translations, introduction, notes) | 28,108 | 288,578 / 289,028 | 1,258,267 |
| Latin and Norman French | 22,175 | 208,574 / 208,615 | 923,723 |

### 2.2 The charters and Hammer's counts (step 1)

| document | raw line | word in its stream (h1) |
|---|---|---|
| Articles of the Barons (Charters VI): 'Ista sunt Capitula' | 7,546 | 8,501 (or) |
| John 1215 (VII; Lincoln copy): first legible words 'Coit[ibus], Baronib[us]' | 7,855 | 10,518 (or) |
| Henry III 1216 (VIII): 'HENRICUS dei gratia' | 8,204 | 14,322 (or) |
| Henry III 1217 (IX, p. 17): first legible word 'Andegavie' | 8,409 | 16,571 (or) |
| Charter of the Forest 1217 (X, p. 20) | 8,575 | 18,772 (or) |
| Henry III 1225 (XI, p. 22): 'DEI gratia REX Anglie' | 8,695 | 19,996 (or) |
| Charter of the Forest 1225 (XII) | 8,976 | 22,647 (or) |
| 1297 inspeximus of the 1225 charter, English (Statutes p. 114) | 30,833 | 118,796 (en) |
| the same, Latin | 30,904 | 85,522 (or) |

The OCR lost the decorated first line of John's 1215 charter ('JOHANNES Dei gratia ... abbatibus'), of the 1217 charter and the initial 'HENRICUS' of 1225; keytexts 2r and 3r restore them (from McKechnie's 1215 text and by the one word). The first article of the Articles is garbled. Page numbers are from the volume's table of the charters where legible.

| keytext | Hammer's line | first words here | Hammer's words | Hammer's letters | letters here in his words | words here to reach his letters |
|---|---|---|---|---|---|---|
| 2: John 1215 as OCR'd, from its first legible word ('Coit[ibus], Baronibus') | 2 | Coit Baronib Justiciariis Forestariis Vicecomitibs Prepositis Minist's et | 363 | 2337 | 1808 | 474 |
| 2r: John 1215 with the lost first line restored from McKechnie ('Johannes Dei gratia ... abbatibus') | 2 | Johannes Dei gratia rex Anglie dominus Hibernie dux | 363 | 2337 | 1838 | 466 |
| 3: Henry 1225 as OCR'd, from 'Dei gratia' (the decorated 'HENRICUS' is lost) | 3 | DEI Gia REX Angtie Dominus Hybnie Dux Normanii | 284 | 1725 | 1413 | 349 |
| 3r: Henry 1225 with 'Henricus' restored | 3 | Henricus DEI Gia REX Angtie Dominus Hybnie Dux | 284 | 1725 | 1416 | 348 |
| 4a: Articles of the Barons from 'Ista sunt Capitula' | 4 | Ista sunt Capitula Barones petunt et diis Rex | 344 | 1990 | 1700 | 403 |
| 4b: Articles, heading sentence omitted (from the first article) | 4 | appa tere caglaanie pe gaumarmepetempaaipy exp'mend in carta | 344 | 1990 | 1698 | 401 |
| 6: English 1225 (1297 inspeximus, Statutes' translation), from Henry's preamble | 6 | Henry ae Greet Ga at Set of Ireland | 676 | 2852 | 2690 | 708 |
| 8: English 1225, preamble omitted (from 'First, We have granted') | 8 | FIRST We have granted to God and by | 671 | 2806 | 2694 | 701 |
| 9: the same, cut to run 9's word count | 9 | FIRST We have granted to God and by | 456 | 2280 | 1791 | 575 |

Hammer's Latin came from Stubbs's expanded text (M8.40 matched it to within a few words); record type writes 'nri' for 'nostri', so his word counts here cover 15-21% fewer letters and his letter counts are reached 60-110 words later. His English 1225 (Swindler) has 4.2 letters a word in runs 6 and 8 and 5.0 in run 9; the Statutes' translation has 4.0: a different translation (run 9's text is not this one even in style). None of Hammer's texts is this edition.


### 2.3 OCR error (step 2)

Measured with `edition_drift`'s aligner (an *event* is a change of the word or letter offset between aligned runs; *g* is the share of words in same-offset gaps whose initial differs). The Wikisource copy is the same 1810 edition transcribed page by page; M8.35's extract keeps only proofread or validated pages, so it is the 93 proofread pages of pdf pages 1-108 (the index also has 20 problematic, 12 unproofread and 23 empty pages, not used); McKechnie expands the abbreviations, so those comparisons are aligned on initials and give word events only.

| comparison | stream | words aligned | words in runs | word events per 100 (h1) | wrong initials (g) | letter events per 100 |
|---|---|---|---|---|---|---|
| Wikisource copy, front matter and introduction | en | 55,845 | 65% | 1.49 | 0.35% | 0.58 |
| Wikisource copy, charters of Henry I to the Articles (record type) | or | 9,115 | 37% | 1.73 | 2.37% | 2.15 |
| McKechnie's 1217 charter (from this volume, expanded; initials) | or | 2,173 | 91% | 2.16 | 5.89% | n/a |
| McKechnie's 1215 charter (Cotton MS, expanded; initials) | or | 3,749 | 87% | 2.83 | 2.75% | n/a |
| Wikisource 'Confirmation of the Charters Act 1297' (same translation, another edition) | en | 2,986 | 73% | 2.78 | 0.60% | 1.51 |

Event sizes, English against Wikisource: {'+1': 86, '-1': 392, '+-2': 123, '3..12': 115, '13..42': 54, '>42': 62}; the larger ones are mostly material one copy has and the other lacks (footnotes, tables, show-through). The record-type comparison with Wikisource aligns poorly (37% of words in runs: Wikisource writes the abbreviation marks as digits and symbols, e.g. 'Baronib1'), so for words the McKechnie 1217 rate is used where it is higher (rule below). Wrong initials in the record type (about 6% against McKechnie) are mostly misread abbreviations ('Pras' for 't[er]ras', 'thedibs' for 'heredibus').


### 2.4 Families, null, controls (steps 3-4)

**Targets.** B1 (520 numbers, largest 2,906), B1 part 2 = `B1[206:]` (314), with `B1[207:]` (313) in the same family as a boundary check, and B3 (618, largest 975). B1 is also scanned as its 509 numbers <= 1312, and B1 part 1 (`B1[:206]`) by the alphabet-walk detector.

**Families (per cipher)**, as M8.40: four decipherment families at alpha = 0.01 / 4 each, and the construction-source family at 0.01:

- *slide*: slides over both streams (en, or x words h1, words hs, letters; English and Latin quadgrams).
- *matcher*: OCR-tolerant matcher (en, or x words h1, letters; M8.8's rz).
- *sec*: slides with starts in the Magna Carta sections (charters 1215-1225 and the 1297 text, both languages).
- *proto*: Hammer's protocol on nine keytexts from this volume (Methods I-IV, his lags).
- *alpha*: alphabet-walk slides (en, or x words h1, hs; construction source, claim type B).

The statistics are M8.40's (imported from `beale/m840_stubbs.py`): `m6_keysearch.slide_scores` z over every start; M8.8's matcher (`newspapers.issue_scan`, refined with +-1 offset changes anywhere and +-10 at decade boundaries; rz = robust z among a scan's candidates); M8.38's protocol (`m838_h255.protocol_scores`, each decode's z against 100 shuffles of the cipher). The difference from M8.40 is that every family runs over two streams, which enlarges each family; the matcher runs on words (h1) and letters of each stream (hs is left to the h1 matcher, see Deviations).

**Null.** 300 shuffles per cipher through every cell of the slide, section, protocol and walk families (threshold: the larger of the empirical quantile and a Gumbel fit of the family maxima at 1 - alpha). Matcher: 8 shuffles per cipher and matcher cell; word cells of both streams pooled into one null, letter cells into another (M8.40's accepted pooling, extended to two streams); generalized Pareto tail above the 99th percentile, each candidate tested at (alpha/4)/K, K = the candidates of one scan of all four matcher cells, bootstrap upper 95%.

**Planted controls.** As M8.40: B2-like keys (English period plaintext, numbers weighted like the target's, Beale's numbering slips at the DoI rate), keyed at a random start of one stream, the stream re-noised at its measured rate (each unit lost with probability r/2, a spurious one inserted with probability r/2, misread with probability g). Found = a family reaches its threshold within 12 of the true start. Main arms: words and letters, each half on the English stream and half on the original-language stream. Natural controls with real OCR noise: keys numbered on the Wikisource copy's introduction (words and letters) and on McKechnie's 1217 text, scanned on this OCR.

**Rates used** (rule fixed before any control ran): English words r = 1.49 events per 100 words, g = 0.35% (against the Wikisource copy: an upper bound); English letters r = 0.58, g = 0.39%; original-language words r = 2.16, g = 5.89% (the larger of the Wikisource and McKechnie-1217 rates); letters r = 2.15, g = 1.52% (Wikisource); sensitivity arm at the OCR-only English word rate r = 1.08 (events of size 1-2).

**Decision rules.** A *crossing* is any family's best score at or above its frozen threshold. A crossing is not a find: it goes through `results/acceptance_rule.md` A1-A7 and is reported whatever happens. If no decipherment family crosses for a cipher, its H261 band is set by the weaker of the pooled word-count power and the pooled letter-count power; Hammer's texts by the protocol's mean power over keytexts x Methods I and III (and its 1225 keytexts 3, 3r, 6, 8, 9 separately); the walk family by the walk controls.


## 3. Pre-registration

Written 2026-12-06T13:23:12 from `data/derived/statutes_realm_v1/frozen.json`, from nulls and planted controls only, before any score of B1, B1 part 2 or B3 against this volume, and committed before the real pass (`M8.43: threshold and control power frozen before the real Statutes vol. I pass`).

**Thresholds** (z for slides, sections, protocol and walks; rz for the matcher):

| family | alpha | B3 (618) | B1 part 2 = B1[206:] (314; B1[207:] in the same family) | B1 (520; and its 509 numbers <= 1312) |
|---|---|---|---|---|
| slides over both streams (en, or x words h1, words hs, letters; English and Latin quadgrams) | 0.0025 | **5.83** (empirical 5.52, Gumbel 5.83; null median 5.05) | **5.97** (empirical 5.74, Gumbel 5.97; null median 5.09) | **6.11** (empirical 5.93, Gumbel 6.11; null median 5.18) |
| OCR-tolerant matcher (en, or x words h1, letters; M8.8's rz) | 0.0025 | **6.35** words / **6.79** letters (GPD point 5.19 / 6.29; K = 44,589) | **5.98** words / **6.95** letters (GPD point 5.00 / 6.49; K = 44,460) | **6.98** words / **8.00** letters (GPD point 5.77 / 7.41; K = 44,460) |
| slides with starts in the Magna Carta sections (charters 1215-1225 and the 1297 text, both languages) | 0.0025 | **4.62** (empirical 4.46, Gumbel 4.62; null median 3.80) | **4.92** (empirical 4.85, Gumbel 4.92; null median 4.03) | **4.85** (empirical 4.69, Gumbel 4.85; null median 4.00) |
| Hammer's protocol on nine keytexts from this volume (Methods I-IV, his lags) | 0.0025 | **5.21** (empirical 5.21, Gumbel 4.89; null median 3.08) | **5.33** (empirical 5.00, Gumbel 5.33; null median 3.32) | **4.96** (empirical 4.78, Gumbel 4.96; null median 3.21) |
| alphabet-walk slides (en, or x words h1, hs; construction source, claim type B) | 0.01 | **5.88** (empirical 5.70, Gumbel 5.88; null median 5.02) | **6.19** (empirical 6.08, Gumbel 6.19; null median 5.23) | **6.15** (empirical 6.10, Gumbel 6.15; null median 5.19) |

For comparison, M8.40's thresholds on Stubbs (one stream, 185,000 words) were 5.67-5.90 (slides), 5.73-8.32 (matcher), 5.14-5.41 (sections), 4.71-5.06 (protocol).

**Power** (share of planted keys found; by the pipeline, then by family: slide / matcher / section):

| control | B3 (618) | B1 part 2 = B1[206:] (314; B1[207:] in the same family) | B1 (520; and its 509 numbers <= 1312) |
|---|---|---|---|
| word count, English plaintext, both streams pooled (main) | **87%** (n = 120) | **21%** (n = 120) | **49%** (n = 120) |
| letter count, English plaintext, both streams pooled (main) | **52%** (n = 100) | **14%** (n = 100) | **28%** (n = 100) |
|   word count, English stream | **98%** (8% / 98% / 0%; n = 60) | **40%** (0% / 40% / 0%; n = 60) | **77%** (0% / 77% / 0%; n = 60) |
|   word count, original-language stream | **75%** (0% / 75% / 2%; n = 60) | **2%** (0% / 2% / 0%; n = 60) | **22%** (0% / 22% / 0%; n = 60) |
|   letter count, English stream | **74%** (22% / 74% / 2%; n = 50) | **26%** (4% / 26% / 0%; n = 50) | **50%** (14% / 50% / 2%; n = 50) |
|   letter count, original-language stream | **30%** (2% / 30% / 0%; n = 50) | **2%** (0% / 2% / 0%; n = 50) | **6%** (0% / 6% / 0%; n = 50) |
| word count, hyphenated = 2 words (English stream) | **90%** (5% / 90% / 0%; n = 20) | **60%** (0% / 60% / 0%; n = 20) | **70%** (0% / 70% / 0%; n = 20) |
| word count at the OCR-only rate (events of size 1-2; English stream) | **97%** (13% / 97% / 0%; n = 30) | **30%** (3% / 27% / 0%; n = 30) | **77%** (0% / 77% / 0%; n = 30) |
| word count, Latin plaintext (original-language stream) | **0%** (0% / n/a / 0%; n = 20) | **0%** (0% / n/a / 0%; n = 20) | **0%** (0% / n/a / 0%; n = 20) |
| letter count, Latin plaintext (original-language stream) | **0%** (0% / n/a / 0%; n = 20) | **0%** (0% / n/a / 0%; n = 20) | **0%** (0% / n/a / 0%; n = 20) |
| word count, OCR noise only (no Beale slips) | **100%** (30% / 100% / 0%; n = 20) | **100%** (0% / 100% / 0%; n = 20) | **100%** (5% / 100% / 0%; n = 20) |
| word count, exact | **100%** (100% / 100% / 0%; n = 10) | **100%** (100% / 100% / 0%; n = 10) | **100%** (100% / 100% / 0%; n = 10) |
| word count, start in the Magna Carta sections | **72%** (5% / 72% / 10%; n = 40) | **20%** (2% / 20% / 2%; n = 40) | **32%** (0% / 32% / 2%; n = 40) |
| letter count, start in the Magna Carta sections | **63%** (7% / 63% / 13%; n = 30) | **13%** (3% / 13% / 3%; n = 30) | **30%** (7% / 27% / 10%; n = 30) |
| natural: keyed on the Wikisource copy (introduction), scanned on this OCR (words) | **50%** (8% / 50% / 0%; n = 40) | **5%** (2% / 2% / 0%; n = 40) | **10%** (0% / 10% / 0%; n = 40) |
| natural: the same, letters | **67%** (33% / 67% / 0%; n = 30) | **3%** (0% / 3% / 0%; n = 30) | **17%** (0% / 17% / 0%; n = 30) |
| natural: keyed on McKechnie's 1217 text, scanned on this OCR (words) | **70%** (0% / 70% / 0%; n = 30) | n/a (the clean text is too short for this target's key span) | n/a (the clean text is too short for this target's key span) |
| fabricated alphabet walk (alpha family) | **18%** (n = 40; median z 4.95) | **0%** (n = 40; median z 4.92) | **5%** (n = 40; median z 5.05) |
| Hammer's protocol, mean (min) over keytexts x Methods I, III | **51%** (20%) | **29%** (0%) | **44%** (5%) |
| Hammer's protocol, his 1225 keytexts (3, 3r, 6, 8, 9) | **54%** | **37%** | **48%** |
| Hammer's protocol by keytext | 2 50%, 2r 52%, 3 32%, 3r 38%, 4a 50%, 4b 40%, 6 80%, 8 70%, 9 50% | 2 10%, 2r 28%, 3 5%, 3r 22%, 4a 25%, 4b 20%, 6 52%, 8 52%, 9 50% | 2 38%, 2r 48%, 3 18%, 3r 22%, 4a 35%, 4b 40%, 6 65%, 8 70%, 9 62% |

The matcher's power uses the refinement of the candidates a full scan would refine near the true start; full scans of planted keys check it (refined z near the truth, full scan vs shortcut): B3: full 12.46 vs 12.46; B3: full 12.19 vs 12.19; B1p2: full 8.92 vs 8.92; B1p2: full 7.94 vs 7.94; B1: full 8.51 vs 8.51; B1: full 10.19 vs 10.19.


**Bands if no family crosses:**

| cipher | word-count keys | letter-count keys | H261 band | Hammer's keytexts (all; 1225) | alphabet walks |
|---|---|---|---|---|---|
| B3 (618) | 87% | 52% | evidence against | evidence against (51%); evidence against (54%) | too weak to decide (18%) |
| B1 part 2 = B1[206:] (314; B1[207:] in the same family) | 21% | 14% | too weak to decide | too weak to decide (29%); too weak to decide (37%) | too weak to decide (0%) |
| B1 (520; and its 509 numbers <= 1312) | 49% | 28% | too weak to decide | too weak to decide (44%); too weak to decide (48%) | too weak to decide (5%) |

## 4. Result (the real pass)

Scored 2026-12-06T13:23:25, after the freeze commit.

| cipher | family | best score | threshold | crosses | where |
|---|---|---|---|---|---|
| B3 | slide | 4.93 | 5.83 | no | quad B3 enws la, start 41684 |
| B3 | matcher | 5.77 | 6.79 | no | matcher B3 enL, start 1069310 |
| B3 | sec | 3.63 | 4.62 | no | quad B3 orL la, start 95232 |
| B3 | proto | 2.78 | 5.21 | no | proto B3 4b III 5 en |
| B3 | alpha | 5.19 | 5.88 | no | alpha B3 orws, start 23811 |
| B1 part 2 = B1[206:] | slide | 5.42 | 5.97 | no | quad B1p2 enw1 la, start 41645 |
| B1 part 2 = B1[206:] | matcher | 5.12 | 6.95 | no | matcher B1p2 enL, start 740407 |
| B1 part 2 = B1[206:] | sec | 3.92 | 4.92 | no | quad B1p2_207 orw1 la, start 10002 |
| B1 part 2 = B1[206:] | proto | 3.32 | 5.33 | no | proto B1p2 4b III 2 la |
| B1 part 2 = B1[206:] | alpha | 5.07 | 6.19 | no | alpha B1p2 enw1, start 37962 |
| B1 | slide | 5.57 | 6.11 | no | quad B1_in_key enws la, start 41701 |
| B1 | matcher | 5.91 | 8.00 | no | matcher B1 enL, start 371459 |
| B1 | sec | 3.99 | 4.85 | no | quad B1_in_key orL la, start 96815 |
| B1 | proto | 2.53 | 4.96 | no | proto B1 9 I -5 en |
| B1 | alpha | 4.84 | 6.15 | no | alpha B1_part1 enw1, start 5330 |

Best decodes (first 60 letters; triage tags where the stream is words):

- B3 slide (quad B3 enws la, z 4.93): `iotariotoeietsaierclfamobtcilaawtptptertcatenaiatttriairiopa` {'decode_ioc': 0.1251, 'cap_density': 0.349, 'index_like': 0.507, 'likely_artifact': True}
- B3 sec (quad B3 orL la, z 3.63): `eenrnlereonvettodiusctaiiimnitrdxasinedaoiiooeienensliideeet` 
- B3 alpha (alpha B3 orws, z 5.19): `fvdwadcnscdbnpwkhdwafdaaaalarnbjbajtgmaswhrccwjogwsedfcafswa` {'decode_ioc': 0.0742, 'cap_density': 0.447, 'index_like': 0.554, 'likely_artifact': True}
- B1 part 2 = B1[206:] slide (quad B1p2 enw1 la, z 5.42): `ercitaiorionotaoosaottitttaaptewtartmaatitiitctobiitotraptat` {'decode_ioc': 0.1348, 'cap_density': 0.32, 'index_like': 0.528, 'likely_artifact': True}
- B1 part 2 = B1[206:] sec (quad B1p2_207 orw1 la, z 3.92): `epitsspsetpfoindpetpediiiaasievuawiltqqdrxoevusejipdmcititie` {'decode_ioc': 0.0728, 'cap_density': 0.162, 'index_like': 0.589}
- B1 part 2 = B1[206:] alpha (alpha B1p2 enw1, z 5.07): `ikrtrecitioogertetookseltdpssdhwtawwtdhbticdjattocttosbfcldw` {'decode_ioc': 0.0874, 'cap_density': 0.351, 'index_like': 0.524}
- B1 slide (quad B1_in_key enws la, z 5.57): `oisaeosttittnrintitltriiiipicmrtpcasriioscaaroctahroepiipdat` {'decode_ioc': 0.1116, 'cap_density': 0.343, 'index_like': 0.508}
- B1 sec (quad B1_in_key orL la, z 3.99): `egtendnntutapeettsaisisvuinuursampihttoenensoudieladiesiemid` 
- B1 alpha (alpha B1_part1 enw1, z 4.84): `ababpposbbtusatoaaioatbomkuffcpfawaaistbtaoooftkshcchoostmpc` {'decode_ioc': 0.1067, 'cap_density': 0.368, 'index_like': 0.527}

## 5. Band per cipher

| cipher | H261: Statutes vol. I as a key | word-count keys | letter-count keys | Hammer's protocol (all keytexts) | his 1225 keytexts | alphabet walk |
|---|---|---|---|---|---|---|
| B3 (618) | no key; **evidence against** | closed (87%: en 98%, or 75%) | evidence against (52%: en 74%, or 30%) | no key; **evidence against** (51%) | **evidence against** (54%) | no walk; **too weak to decide** (18%) |
| B1 part 2 = B1[206:] (314; B1[207:] in the same family) | no key; **too weak to decide** | too weak to decide (21%: en 40%, or 2%) | too weak to decide (14%: en 26%, or 2%) | no key; **too weak to decide** (29%) | **too weak to decide** (37%) | no walk; **too weak to decide** (0%) |
| B1 (520; and its 509 numbers <= 1312) | no key; **too weak to decide** | too weak to decide (49%: en 77%, or 22%) | too weak to decide (28%: en 50%, or 6%) | no key; **too weak to decide** (44%) | **too weak to decide** (48%) | no walk; **too weak to decide** (5%) |

**Coverage.** Text: *The Statutes of the Realm*, vol. I (1810), in the Internet Archive OCR of the 1963 facsimile, rebuilt as an English stream and an original-language stream: every start, word counts with hyphenated words as one and as two words, letter counts, English and Latin quadgram models; nine keytexts under Hammer's protocol. Not covered: keys counted through both columns in page order (a mixed-language stream), keys counted with marginal notes, running heads or without footnotes, '&' not counted as a word, Latin- or French-plaintext keys beyond the power shown, and Hammer's own English texts (Swindler's translation).


## 6. Deviations (from the brief and from M8.40; fixed before any null ran unless dated otherwise)

- *M8.40's accepted deviations adopted from the start* (coordinator, work plan 2026-12-06): the OCR-tolerant matcher as a fourth decipherment family, run on letters as well as words; word cells pooled for the matcher's null; keys planted at the copy's own measured rate.
- *Two streams instead of one book.* The OCR interleaves the columns by block (section 2.1), so every family runs over an English and an original-language stream rather than the OCR order. A key counted through both columns in page order is not covered.
- *Matcher on words h1 and letters only.* The hs streams differ from h1 in 0.16% (English) and 0.02% (original) of words; a key counted with hyphenated words as two is, on the h1 stream, a key with one more offset event per hyphenated word, which the matcher tolerates. The hs plants are scored that way (matcher on the h1 stream, independent OCR noise). This saves a third of the matcher's null.
- *Pooled matcher null across streams*: word cells of both streams share one null, letter cells another (M8.40 pooled h1 and hs of one book).
- *'&' counted as a word* ('et'; 'and' in English). Record type uses '&' for 'et' throughout; a reader numbering words would count it.
- *OCR error against Wikisource and McKechnie, not a second OCR copy.* There is no second scan; the Wikisource transcription of the same edition (pdf pages 1-108, read from M8.35's derived texts) and McKechnie's expanded 1217 text supply the rates. Against McKechnie the comparison is aligned on initials (whole words rarely match across the abbreviations); the brief's McKechnie 1215 comparison is reported but is another manuscript (Cotton) and is not used for the rates.
- *Natural controls*: on the Wikisource introduction (English) and McKechnie's 1217 text (original stream) instead of M8.40's McKechnie 1215.
- *Hammer's keytexts*: nine readings (section 2.2); the lost first line of John 1215 and the lost 'HENRICUS' of 1225 are scored as OCR'd and restored.
- *Natural controls' matcher scores* (2026-12-06, after the first freeze file was written, before it was committed and before any real score): the power table first showed the matcher as n/a for the natural arms because their rows stored the matcher score without naming the cell; the bookkeeping was fixed and the freeze file rewritten. No threshold, plant or main-arm power changed; the natural arms are not used for any band.
- *Power sample sizes* smaller than M8.40's (60 + 60 word plants and 50 + 50 letter plants per cipher instead of 100 + 100) to fit two streams in the budget; the pooled main arms have 120 and 100 plants.

## 7. What would change the verdict

- A second scan of the 1810 volume (or a completed Wikisource transcription): needed for A5 on any hit, and a cleaner copy would raise the power where the band is short of closed.
- Swindler's English versions (Hammer's runs 6-12): his own English texts remain unheld.
- A convention not tried here: both columns counted in page order, marginal notes or running heads counted, footnotes skipped, '&' not counted.
- Latin- or French-plaintext keys: the power for them here is low (see the Latin arms).

## Files

- Code: `beale/m843_statutes.py`, `beale/m843_run.sh` (imports `beale/m840_stubbs.py`, `beale/m838_h255.py`, `beale/newspapers.py`, `beale/newspapers_scan.py`, `beale/edition_drift.py`).
- Data: `data/derived/statutes_realm_v1/` (`texts/` with the two streams, line map and offsets, `sections.json`, `ocr.json`, `null_*.jsonl`, `mnull/`, `controls_*.jsonl`, `proto_ref.npz`, `frozen.json`, `real.json`, `run.log`).
- Rebuild: `.venv/bin/python -I beale/m843_statutes.py texts`, `sections`, `ocr`; `beale/m843_run.sh` (nulls, matcher null, controls; NUMBA_NUM_THREADS=2, two processes); `freeze`; commit; `score`; `report`.
