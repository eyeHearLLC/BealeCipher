# Stubbs's *Select Charters* as a key (M8.40; ledger H258)  <!-- us-english: ok -->

Status: done (2026-12-06)

## Where we landed

- **Hammer's pages fit the 9th edition.** In both copies the Articles of the Barons begin on p. 284 (heading; the Latin opens on p. 285), John's charter opens on p. 292 and Henry III's 1225 reissue on p. 350. His word and letter counts fit too: his first 363 words of John's charter have 2340 letters here (his 2337), his 344 words of the Articles 1975 (his 1990). For 1225, Stubbs prints only the changed opening and refers back to the 1217 charter; the page as printed gives 1465 letters in 284 words against his 1725, so he keyed a filled-in text; a reconstruction from Stubbs's 1217 preamble and McKechnie's 1217 articles gives 1688.
- **OCR error.** Against McKechnie's clean Latin of the same two documents, the primary copy (row4, the 1913 printing) shifts the word count 0.53 times per 100 words and misreads 0.46% of initials (OCR and edition drift together); the two copies differ from each other by 0.81 word events and 0.30 letter events per 100.
- **H258, the whole book as a key: no key.** B3: no family crosses; **evidence against** (word-count keys found 92% of the time, closed for them; letter-count keys 73%, evidence against); B1 part 2 = B1[206:]: no family crosses; **too weak to decide** (word-count keys found 56% of the time, evidence against for them; letter-count keys 27%, too weak to decide); B1: no family crosses; **too weak to decide** (word-count keys found 86% of the time, closed for them; letter-count keys 46%, too weak to decide). Coverage: the 9th edition's text (1913; reprint 1921), every start, word counts under both hyphen conventions and letter counts, English and Latin quadgram models, B2-like keys with Beale's numbering slips at this copy's measured OCR error. Keys whose plaintext is Latin are not covered: planted Latin-plaintext keys are found 30% (words) and 3% (letters) for B3, 0% (words) and 0% (letters) for B1p2, 7% (words) and 0% (letters) for B1 of the time: too weak to decide.
- **Hammer's own Stubbs keytexts: no key.** His Methods I-IV with his lags on his three keytexts at his word counts (with the 1225 text in two readings and the Articles from either opening) find nothing; planted keys, re-noised at this copy's OCR error, are found B3 79% (evidence against), B1 part 2 = B1[206:] 68% (evidence against), B1 74% (evidence against) of the time (mean over keytexts and Methods I and III). So H255 now reaches Hammer's own Stubbs texts (his runs 2-4, 22-24, 42-44), but at 'evidence against', not 'closed': short keytexts re-noised at the measured OCR rate lose a fifth to a third of planted keys, which M8.38's noiseless plants did not; it still does not cover his Britannica preamble (runs 1, 5) or Swindler's English versions (runs 6-12).
- **Alphabet walks (construction source): none.** Planted walks found B3 50%, B1 part 2 = B1[206:] 20%, B1 8% of the time.
- **Date (A6).** The 9th edition is of 1913; Stubbs's first edition is of 1870, so the documents were in print before 1885, but this text, revised by H. W. C. Davis, is not the one Beale could have used. Earlier editions are covered only to the extent that their wording of the same documents is the same (edition drift is the natural control's job; see section 5).

## 1. Question

Carl Hammer (1970) tried the Magna Carta as the key of B1 and B3, three times from Stubbs's *Select Charters* (Table 1, p. 16: Latin, John 1215 at p. 292, Henry III 1225 at p. 350, the Articles of the Barons at p. 284). M8.38 could not hold his edition and closed other editions of the same documents (H255). With the 9th edition now held in two copies (catalog S68), three questions: do Hammer's page numbers and word counts fit this edition; does his own protocol on his own keytexts find anything; and is any part of the whole book (184,000 words, 963,000 letters) a key for B1, B1 part 2 or B3, by word count or letter count, in English or Latin? Key length: each scan counts the book's own words or letters from a start; Beale's DoI numbering (1312) is not involved.


## 2. The two copies, the sections and Hammer's pages (step 1)

| copy | file | bytes | running heads dropped | pages read from heads | words (h1 / hs) | letters |
|---|---|---|---|---|---|---|
| row2 (second copy, A5) | `selectchartersot00stubuoft_djvu.txt` | 1,424,813 | 563 | 469 (2-528) | 184,490 / 184,921 | 962,944 |
| row4 (primary) | `stubbs_select_charters_1913_djvu.txt` | 1,249,106 | 434 | 333 (95-529) | 185,299 / 185,726 | 967,481 |

The clean text drops running heads (a reader counting words does not count them), joins words hyphenated at a line end and keeps everything else, footnotes included. Pages are read from the running heads ('292 John PART', 'Magna Carta 293'), interpolated where a head is missing or misread.

| document | page (row2) | page (row4) |
|---|---|---|
| Articles of the Barons: heading | 284 | 284 |
| Articles of the Barons: Latin 'Ista sunt Capitula' | 285 | 285 |
| Great Charter 1215: heading | 291 | 291 |
| Great Charter 1215: Latin 'JOHANNES Dei gratia' | 292 | 292 |
| Third Charter of Henry III 1225: heading | 349 | 349 |
| Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia' | 350 | 350 |
| Second Charter of Henry III 1217: Latin | 341 | 344 |

Hammer cites p. 284 for the Articles (the heading and contents page; the Latin begins on p. 285), and p. 292 and p. 350 where the Latin of John's charter and of the 1225 reissue begins. All three fit the 9th edition.

| Hammer's line | reading | first words | Hammer's words | Hammer's letters | letters here (row2) | letters here (row4) | words to reach his letters (row2) | words to reach his letters (row4) |
|---|---|---|---|---|---|---|---|---|
| 2 | John 1215, preamble and text (p. 292) | JOHANNES Dei gratia rex Angliae dominus Hyberniae dux | 363 | 2337 | 2332 | 2340 | 364 | 362 |
| 4 | Articles, from 'Ista sunt Capitula' | Ista sunt Capitula quae Barones petunt et dominus | 344 | 1990 | 1988 | 1969 | 345 | 347 |
| 4 | Articles, heading sentence omitted, from '1. Post decessum' | Post decessum antecessorum haeredes plenae aetatis habebunt haereditatem | 344 | 1990 | 1987 | 1975 | 345 | 348 |
| 3 | Henry 1225, reconstructed (Stubbs's preamble, 1217 articles) | Henricus Dei gratia rex Angliae dominus Hiberniae dux | 284 | 1725 | 1684 | 1688 | 291 | 290 |
| 3 | Henry 1225 as printed on pp. 350-351 (abbreviated) | HEnricus Dei gratia et emendationem regni nostri as | 284 | 1725 | 1473 | 1465 | 327 | 328 |

Hammer's letter counts are a check on where his text started and how he counted: for John's charter and the Articles this copy reaches his letter count within one to four words of his word count, so his numbering and this copy's agree to a few words over 350. The 1225 text as printed falls far short of his letters (Stubbs abbreviates it to the changed clauses and a witness list of short names), so Hammer filled it in; the reconstruction (3a) is the nearest held reading and the printed page (3b) is kept as a second reading. Both readings of the Articles are kept; 'preamble omitted' most likely means without the heading sentence (4b).


## 3. OCR error (step 1)

Measured with `edition_drift`'s monotone aligner (unique k-gram anchors, then difflib in the gaps): an *event* is a change of the word (or letter) offset between two aligned runs; *g* is the share of words in same-offset gaps whose initial differs. Against McKechnie's Latin (PG 65363: the 1215 charter, preamble and cc. 1-63, and the Articles from his Appendix V) the rate is OCR error plus edition drift (McKechnie spells e for ae, prints different punctuation and notes). Copy against copy is the same edition scanned and read twice, so it is the sum of both copies' OCR error and nothing else.

| comparison | words aligned | word events per 100 words (h1) | wrong initials (g) | letters aligned | letter events per 100 letters |
|---|---|---|---|---|---|
| row2: 1215 charter vs McKechnie | 3,528 | 0.65 | 0.60% | 20,629 | 1.26 |
| row2: Articles of the Barons vs McKechnie | 1,995 | 0.75 | 0.15% | 11,338 | 0.95 |
| row4: 1215 charter vs McKechnie | 3,514 | 0.23 | 0.48% | 20,597 | 1.12 |
| row4: Articles of the Barons vs McKechnie | 1,978 | 1.06 | 0.40% | 11,209 | 0.97 |
| row2: both documents pooled | 5,523 | 0.69 | 0.43% | 31,967 | 1.15 |
| row4: both documents pooled | 5,492 | 0.53 | 0.46% | 31,806 | 1.07 |
| row2 vs row4, whole book | 184,448 | 0.81 | 0.53% | 962,908 | 0.30 |

Event sizes, copy vs copy (words): +1: 454, -1: 635, +-2: 186, 3..12: 206, 13..42: 16, >42: 1. Most letter events against McKechnie are -1 (Stubbs's ae where McKechnie has e): edition spelling, not OCR.

**Primary copy.** row4 (the 1913 printing), the copy with the lower measured word error against the clean texts (0.53 vs 0.69 events per 100 words); row2 is the second copy for acceptance rule A5. Chosen before any null, control or score.


## 4. Design (steps 2-4)

**Targets.** B1 (520 numbers, largest 2,906), B1 part 2 = `B1[206:]` (314), with `B1[207:]` (313) scored in the same family as a boundary check, and B3 (618, largest 975). B1 is also scanned as its 509 numbers <= 1312 (the Gutenberg scan's 'B1 in key'), and B1 part 1 (`B1[:206]`) by the alphabet-walk detector. Each scan counts the book's own words or letters from the start it tries.

**Families and statistics (per cipher).** Four decipherment families, each at alpha = 0.01 / 4, so the family-wise alpha per cipher is 0.01:

- *slide*: whole-book slides (word h1, word hs, letters; English and Latin quadgrams).
- *matcher*: whole-book OCR-tolerant matcher (words h1, words hs, letters; M8.8's rz).
- *sec*: slides with starts in the Magna Carta sections (pp. 285-302, 336-351).
- *proto*: Hammer's protocol on his three Stubbs keytexts (Methods I-IV, his lags).
- and one construction-source family at alpha = 0.01 (claim type B of the acceptance rule): alphabet-walk slides (words h1 and hs; construction source, claim type B).

*Slides* are the Gutenberg scan's sliding quadgram score (`m6_keysearch.slide_scores`), z over every start of the stream, on word initials with hyphenated words as one word (h1) and as two (hs), and on the letter stream (`letter_scan.letter_stream`), with the English quadgram model and the Latin one (`other_languages`). *The matcher* is M8.8's OCR-tolerant refinement (`newspapers.issue_scan`): in every window of 60 starts the best exact-count start is refined with free +-1 offset changes anywhere (OCR events) and +-10 changes at decade boundaries (Beale's marker slips); its statistic rz is the robust z of the refined score among all candidates of the scan. It was added to the brief's slides before any null ran, because a probe of planted keys showed that the plain slides lose a key after its first numbering slip or OCR event (section 8). *The section family* takes the slides' z only at starts inside the Articles and John's charter with Stubbs's introduction (pp. 285-302) and Henry III's reissues 1216-1225 (pp. 336-351). *Hammer's protocol* is M8.38's code (`m838_h255.protocol_scores`): each keytext numbered from its first word and cut to Hammer's word count, Methods I-IV with his lags, English and Latin models, each decode's mean quadgram score as z against 100 shuffles of the cipher.

**Null.** Shuffles of each cipher (the order destroyed, the numbers kept), 300 per cipher, scanned through every cell of the slide, section, protocol and alpha families; the threshold of each family is the larger of the empirical quantile and a Gumbel fit of the family maxima at 1 - alpha. Variants of one cipher share their shuffle as the real ones share their numbers (`B1[207:]` is the `B1[206:]` shuffle less its first number's value; B1 <= 1312 is the B1 shuffle filtered). The matcher's null is M8.8's: 8 shuffles per cipher and stream (about 3,000 candidates per word scan, 16,000 per letter scan), a generalized Pareto tail above the 99th percentile of each stream's deduplicated rz, each candidate tested at (alpha/4)/K with K = the candidates of one real scan of all three streams (bootstrap upper 95%).

**M8.38's thresholds are not reused.** No family here is the same as one of M8.38's: its protocol family had fifteen keytexts (substitutes and the DoI) and its slides ran over four short held charter texts, not a 184,000-word book. Its values are quoted beside the new ones for comparison.

**Planted controls (power).** B2-like keys: English plaintext from the period corpus, each letter given a number whose word (or letter) in the key starts with it, numbers weighted like the target's, counted Beale's way with his slips (`drift_refine.slipped_numbering` at the DoI rate, 5 slips per 81 decades: +1, -1, +10, -10), keyed at a random start of the primary copy; the stream is then re-noised at the measured OCR rate (each unit lost with probability r/2, a spurious one inserted with probability r/2, misread with probability g). A key counts as found when the best start within 12 of the true one reaches a family's threshold (for the matcher: a refined candidate whose implied start lies within 12). Shapes: B3's, B1's and B1 part 2's length, largest number and number distribution. Natural controls: keys numbered on McKechnie's clean 1215 text and scanned on Stubbs's book (real OCR noise plus edition drift). Protocol controls: M8.38's B2-like keys (1% +-1 slips) on each keytext from its first word, scored on the keytext re-noised at the measured rate. Walk controls: B1 part 1's fitted alphabet walk (next letter 0.15, same letter 0.12) keyed at a random start.

**Rates used** (rule fixed before the planted controls ran): words h1 r = 0.53 events per 100 words, g = 0.46% (the primary copy against McKechnie: an upper bound for its OCR error, and above half the copy-vs-copy rate); letters r = 0.30, g = 0.29% (copy vs copy: both copies' error); a sensitivity arm at the copy-vs-copy word rate r = 0.81.

**Decision rules.** A *crossing* is any family's best score at or above its frozen threshold, on the primary copy. A crossing is not a find: it goes through `results/acceptance_rule.md` A1-A7 (the second copy serves A5) and is reported whatever happens. If no decipherment family crosses for a cipher, its band for H258 is set by the weaker of the word-count power (main arm: found by the slide, matcher or section family) and the letter-count power; Hammer's own keytexts (H255 extended to Stubbs) are banded by the protocol's mean power over keytexts x Methods I and III; the alphabet-walk family is banded by the walk controls.


## 5. Pre-registration

Written 2026-12-06T02:50:36 from `data/derived/stubbs_select_charters/frozen.json`, from nulls and planted controls only, before any score of B1, B1 part 2 or B3 against this book, and committed before the real pass (`M8.40: threshold and control power frozen before the real pass`).

**Thresholds** (z for slides, sections, protocol and alpha; rz for the matcher):

| family | alpha | B3 (618) | B1 part 2 = B1[206:] (314; B1[207:] in the same family) | B1 (520; and its 509 numbers <= 1312) |
|---|---|---|---|---|
| whole-book slides (word h1, word hs, letters; English and Latin quadgrams) | 0.0025 | **5.67** (empirical 5.51, Gumbel 5.67; null median 4.72) | **5.75** (empirical 5.56, Gumbel 5.75; null median 4.78) | **5.90** (empirical 5.62, Gumbel 5.90; null median 4.86) |
| whole-book OCR-tolerant matcher (words h1, words hs, letters; M8.8's rz) | 0.0025 | **8.11** / **8.11** / **7.31** (w1 / ws / letters; GPD point 6.36 / 6.36 / 6.51; K = 22,262) | **6.38** / **6.38** / **7.16** (w1 / ws / letters; GPD point 5.17 / 5.17 / 6.45; K = 22,165) | **5.73** / **5.73** / **8.32** (w1 / ws / letters; GPD point 4.92 / 4.92 / 7.41; K = 22,165) |
| slides with starts in the Magna Carta sections (pp. 285-302, 336-351) | 0.0025 | **5.14** (empirical 5.04, Gumbel 5.14; null median 4.16) | **5.41** (empirical 5.27, Gumbel 5.41; null median 4.27) | **5.32** (empirical 5.23, Gumbel 5.32; null median 4.28) |
| Hammer's protocol on his three Stubbs keytexts (Methods I-IV, his lags) | 0.0025 | **4.71** (empirical 4.22, Gumbel 4.71; null median 2.96) | **5.06** (empirical 4.73, Gumbel 5.06; null median 3.18) | **4.91** (empirical 4.62, Gumbel 4.91; null median 3.02) |
| alphabet-walk slides (words h1 and hs; construction source, claim type B) | 0.01 | **5.85** (empirical 5.74, Gumbel 5.85; null median 4.85) | **6.00** (empirical 5.99, Gumbel 6.00; null median 5.07) | **6.01** (empirical 5.89, Gumbel 6.01; null median 5.00) |

For comparison, M8.38's frozen H255 thresholds on the held substitutes were 4.42-4.48 (protocol) and 4.91-5.01 (slides over four charter texts).

**Power** (share of planted keys found; by the pipeline as a whole, then by family: slide / matcher / section):

| control | B3 (618) | B1 part 2 = B1[206:] (314; B1[207:] in the same family) | B1 (520; and its 509 numbers <= 1312) |
|---|---|---|---|
| word count, English, h1 (main) | **92%** (17% / 91% / 1%; n = 100) | **56%** (3% / 56% / 0%; n = 100) | **86%** (6% / 86% / 0%; n = 100) |
| letter count, English (main) | **73%** (32% / 72% / 1%; n = 100) | **27%** (2% / 26% / 0%; n = 100) | **46%** (10% / 46% / 0%; n = 100) |
| word count, hyphenated = 2 words | **80%** (20% / 77% / 3%; n = 30) | **50%** (0% / 50% / 0%; n = 30) | **87%** (3% / 87% / 0%; n = 30) |
| word count at the copy-vs-copy rate | **90%** (10% / 90% / 4%; n = 50) | **52%** (2% / 52% / 0%; n = 50) | **86%** (2% / 86% / 0%; n = 50) |
| word count, Latin plaintext | **30%** (30% / 0% / 0%; n = 30) | **0%** (0% / 0% / 0%; n = 30) | **7%** (7% / 0% / 3%; n = 30) |
| letter count, Latin plaintext | **3%** (3% / 0% / 0%; n = 30) | **0%** (0% / 0% / 0%; n = 30) | **0%** (0% / 0% / 0%; n = 30) |
| word count, OCR noise only (no Beale slips) | **100%** (40% / 100% / 3%; n = 30) | **93%** (23% / 93% / 0%; n = 30) | **100%** (30% / 100% / 0%; n = 30) |
| word count, exact | **100%** (100% / 100% / 0%; n = 10) | **100%** (100% / 100% / 0%; n = 10) | **100%** (100% / 100% / 0%; n = 10) |
| word count, start in the Magna Carta sections | **88%** (8% / 88% / 18%; n = 50) | **52%** (4% / 50% / 6%; n = 50) | **74%** (4% / 74% / 10%; n = 50) |
| letter count, start in the Magna Carta sections | **78%** (20% / 76% / 24%; n = 50) | **32%** (4% / 32% / 6%; n = 50) | **46%** (10% / 46% / 12%; n = 50) |
| natural: keyed on McKechnie's 1215 text, scanned on Stubbs (words) | **82%** (20% / 80% / 26%; n = 50) | **38%** (2% / 38% / 2%; n = 50) | **80%** (2% / 80% / 4%; n = 50) |
| natural: the same, letters | **57%** (20% / 57% / 20%; n = 30) | **7%** (0% / 7% / 0%; n = 30) | **30%** (7% / 27% / 13%; n = 30) |
| fabricated alphabet walk (alpha family) | **50%** (n = 40; median z 5.84) | **20%** (n = 40; median z 5.12) | **8%** (n = 40; median z 4.97) |
| Hammer's protocol, mean (min) over keytexts x Methods I, III | **79%** (63%) | **68%** (27%) | **74%** (63%) |

The matcher's power uses the refinement of the candidates a full scan would refine near the true start, standardized with the null scans' median and MAD; nine full scans of planted keys check it (refined z of the candidate near the truth, full scan vs shortcut): B3: full 5.77 vs 5.77; B3: full 9.97 vs 9.97; B3: full 6.99 vs 6.99; B1p2: full 10.26 vs 10.26; B1p2: full 7.10 vs 7.10; B1p2: full 10.91 vs 10.91; B1: full 2.99 vs 2.99; B1: full 11.02 vs 11.02; B1: full 11.28 vs 11.28.


**Bands if no family crosses:**

| cipher | word-count keys | letter-count keys | H258 band | Hammer's Stubbs keytexts | alphabet walks |
|---|---|---|---|---|---|
| B3 (618) | 92% | 73% | evidence against | evidence against (79%) | evidence against (50%) |
| B1 part 2 = B1[206:] (314; B1[207:] in the same family) | 56% | 27% | too weak to decide | evidence against (68%) | too weak to decide (20%) |
| B1 (520; and its 509 numbers <= 1312) | 86% | 46% | too weak to decide | evidence against (74%) | too weak to decide (8%) |

## 6. Result (the real pass)

Scored 2026-12-06T02:51:03, after the freeze commit.

| cipher | family | best score | threshold | crosses | where |
|---|---|---|---|---|---|
| B3 | slide | 4.62 | 5.67 | no | quad B3 L en, start 696599 |
| B3 | matcher | 4.97 | 7.31 | no | matcher B3 L, start 289340 |
| B3 | sec | 4.09 | 5.14 | no | quad B3 L en, start 534656 |
| B3 | proto | 2.64 | 4.71 | no | proto B3 2 III -8 en |
| B3 | alpha | 4.99 | 5.85 | no | alpha B3 ws, start 125288 |
| B1 part 2 = B1[206:] | slide | 5.06 | 5.75 | no | quad B1p2_207 L en, start 698650 |
| B1 part 2 = B1[206:] | matcher | 4.72 | 7.16 | no | matcher B1p2 L, start 693419 |
| B1 part 2 = B1[206:] | sec | 4.34 | 5.41 | no | quad B1p2_207 L en, start 630660 |
| B1 part 2 = B1[206:] | proto | 3.75 | 5.06 | no | proto B1p2_207 4b II 0 la |
| B1 part 2 = B1[206:] | alpha | 5.27 | 6.00 | no | alpha B1p2_207 w1, start 150757 |
| B1 | slide | 5.38 | 5.90 | no | quad B1_in_key L en, start 694534 |
| B1 | matcher | 4.52 | 5.73 | no | matcher B1 ws, start 19390 |
| B1 | sec | 4.41 | 5.32 | no | quad B1_in_key L en, start 537745 |
| B1 | proto | 2.79 | 4.91 | no | proto B1 4b II 0 la |
| B1 | alpha | 4.78 | 6.01 | no | alpha B1_part1 ws, start 10896 |

Second copy (row2; for A5 only, against the same thresholds):

| cipher | family | best score | threshold | crosses | where |
|---|---|---|---|---|---|
| B3 | slide | 4.71 | 5.67 | no | quad B3 L en, start 956514 |
| B3 | matcher | 4.74 | 7.31 | no | matcher B3 L, start 715171 |
| B3 | sec | 3.86 | 5.14 | no | quad B3 L en, start 533788 |
| B3 | proto | 2.66 | 4.71 | no | proto B3 4b IV 0 la |
| B3 | alpha | 4.60 | 5.85 | no | alpha B3 w1, start 60151 |
| B1 part 2 = B1[206:] | slide | 5.10 | 5.75 | no | quad B1p2_207 L en, start 697581 |
| B1 part 2 = B1[206:] | matcher | 5.38 | 7.16 | no | matcher B1p2 L, start 520212 |
| B1 part 2 = B1[206:] | sec | 3.81 | 5.41 | no | quad B1p2_207 L en, start 537619 |
| B1 part 2 = B1[206:] | proto | 3.01 | 5.06 | no | proto B1p2 3a III -9 la |
| B1 part 2 = B1[206:] | alpha | 5.45 | 6.00 | no | alpha B1p2 ws, start 176583 |
| B1 | slide | 5.20 | 5.90 | no | quad B1_in_key L en, start 693403 |
| B1 | matcher | 4.17 | 5.73 | no | matcher B1 w1, start 91134 |
| B1 | sec | 4.35 | 5.32 | no | quad B1 L en, start 536879 |
| B1 | proto | 3.16 | 4.91 | no | proto B1 4b III 5 la |
| B1 | alpha | 5.09 | 6.01 | no | alpha B1_part1 w1, start 179219 |

Best decodes on the primary copy (first 60 letters; triage tags where the stream is words):

- B3 slide (quad B3 L en, z 4.62): `etestmsrrterreeeeegecieenltvianipraeostteeatsnluoautmenterbs` 
- B3 sec (quad B3 L en, z 4.09): `tpsstpsaettiinopmammnintpensimstieimirciitetusnaisetpsrctert` 
- B3 alpha (alpha B3 ws, z 4.99): `ccntvtvpnobohsnoitspjqatartotmphhvbtoiifooaoctbpoitttfpicnld` {'decode_ioc': 0.0761, 'cap_density': 0.084, 'index_like': 0.58}
- B1p2 slide (quad B1p2_207 L en, z 5.06): `nnuhetasuriereeeesreetneneesneeleoerinicduedeceeeusahuntnied` 
- B1p2 sec (quad B1p2_207 L en, z 4.34): `rpatnbunteraetqinnetauansttislsistitteatolrinptocascsrboatie` 
- B1p2 alpha (alpha B1p2_207 w1, z 5.27): `astsmcclipioomdqntpstqdvaeloapqpppagaimnspdnpaepwtaehpqidaaa` {'decode_ioc': 0.0686, 'cap_density': 0.122, 'index_like': 0.562}
- B1 slide (quad B1_in_key L en, z 5.38): `neenlelsirfeeteeshgessldrknearsgewdemareantsleseeeaetslntmel` 
- B1 sec (quad B1_in_key L en, z 4.41): `ataeitlsmtedspeiiaermdirttatadreetveeaiiiseihatetfttemixtnai` 
- B1 alpha (alpha B1_part1 ws, z 4.78): `obstttmcprstaawidegfasstaatwiaaaacaachfcttrtawbrttotsimtoaid` {'decode_ioc': 0.0982, 'cap_density': 0.094, 'index_like': 0.542}

## 7. Band per cipher

| cipher | H258: Stubbs 9th ed. as a key | word-count keys | letter-count keys | Hammer's Stubbs keytexts (H255) | alphabet walk (construction source) |
|---|---|---|---|---|---|
| B3 (618) | no key; **evidence against** (word 92%, letter 73%) | closed (92%) | evidence against (73%) | no key; **evidence against** (79%) | no walk; **evidence against** (50%) |
| B1 part 2 = B1[206:] (314; B1[207:] in the same family) | no key; **too weak to decide** (word 56%, letter 27%) | evidence against (56%) | too weak to decide (27%) | no key; **evidence against** (68%) | no walk; **too weak to decide** (20%) |
| B1 (520; and its 509 numbers <= 1312) | no key; **too weak to decide** (word 86%, letter 46%) | closed (86%) | too weak to decide (46%) | no key; **evidence against** (74%) | no walk; **too weak to decide** (8%) |

**Coverage.** Text: Stubbs, *Select Charters*, 9th edition (1913), whole book in the row4 copy (the 1913 printing; row2, the 1921 reprint, as second copy): every start, word counts with hyphenated words as one and as two words, letter counts, English and Latin quadgram models; Hammer's three keytexts in five readings under his protocol. Not covered: earlier editions (1870-1905) except where their text of a document is the same; keys counted with running heads, side notes or line numbers; codes other than a book cipher.


## 8. Deviations (from the brief; all fixed before any null ran unless dated otherwise)

- *Matcher added* (2026-12-06, before any null): the brief names the project's slides; a probe of planted keys at the measured OCR error (and with Beale's numbering slips alone) showed the plain slides lose a key after its first offset change (B1-shaped keys median z about 3), so M8.8's OCR-tolerant matcher was added as a fourth decipherment family, with alpha split four ways.
- *Matcher on letters too* (2026-12-06, after the first letter controls, before the freeze and before any real score): plain letter slides found only about a third of planted B3-shaped letter-count keys, so the matcher, first run on the word streams only, was also run on the letter stream (its own null, thresholds per stream, alpha/4 shared over all three streams' candidates) and the letter controls were rerun with it. The plants are the same (same seeds).
- *Matcher threshold, word streams pooled* (2026-12-06, after the nulls and controls had run, before the freeze and before any real score): fitted stream by stream, M8.8's generalized Pareto rule gave unstable thresholds on about 220 exceedances (B3: 13.8 on words h1, 5.6 on words hs, streams that differ in 0.2% of their words; the fitted shape changed sign between them). The two word streams now share one pooled null; letters keep their own. The planted controls' scores had been seen when this was decided; the per-stream values are kept in frozen.json ('unpooled_per_stream_not_used').
- *Alpha-walk family separate* (before any null): the walk detector answers a construction-source claim (type B), so it has its own family at alpha = 0.01 rather than sharing the decipherment families' maximum.
- *Planting rate* (before the planted controls, after a scratch probe of 15 plants per target): the rule first written took the larger of the copy-vs-copy and the McKechnie word rates (0.81); since copy-vs-copy is the sum of two copies' errors, the primary copy's own rate against McKechnie (0.53) was used instead, and 0.81 kept as a sensitivity arm; the two give the same power within 4 points.
- *Letter controls rerun with the matcher*: the first letter-arm records (slides only) are kept in `controls_*.letters_v1.jsonl`; the rerun reproduces the same plants (same seeds) and adds the matcher.
- *Hammer's 1225 keytext* cannot be read from Stubbs's page (it is abbreviated there); the reconstruction and the printed page are both scored.
- *Section family* restricts starts only; a key starting near a section's end runs on into the text that follows, as it would in the book.

## 9. What would change the verdict

- An earlier edition of *Select Charters* (Stubbs's own, 1870-1905), whose pagination and wording differ from Davis's 9th: it is the edition Beale could have used.
- Hammer's Britannica preamble and Swindler's English versions (H255's remaining runs 1, 5-12).
- A key counted with a convention not tried here (running heads, side notes or footnote numbers counted; Roman numerals as words).
- Where a band is short of closed: a cleaner copy (a lower OCR rate) or a matcher with letter-level events would raise the power.

## Files

- Code: `beale/m840_stubbs.py`, `beale/m840_run.sh`.
- Data: `data/derived/stubbs_select_charters/` (`texts/`, `sections.json`, `ocr.json`, `null_*.jsonl`, `mnull/`, `controls_*.jsonl`, `proto_ref_*.npz`, `frozen.json`, `real.json`, `run.log`).
- Rebuild: `.venv/bin/python -I beale/m840_stubbs.py texts`, `sections`, `ocr`; `beale/m840_run.sh` (nulls, matcher null, controls; NUMBA_NUM_THREADS=2, two processes); `freeze`; commit; `score`; `report`.
