Status: done (2026-12-05); no find; bands below

# M8.31 Carl Nelson's key tests, replicated and extended (H244 held part, H245, H246)

Code: `beale/m831_nelson.py` (streams, kernels, nulls, controls, real pass), `beale/m831_report.py` (this report). Data: `data/derived/nelson_replication/` (`prep.json`, `streams.npz`, `null_*.npy`, `ctrl_*.json`, `h244_power.json`, `vowel_null.json`, `frozen.json`, `real.json`, `run.log`). Numbers: `results/nelson_replication.json`.

## Where we landed

- **H245 (Jefferson's 1821 report, every start and Nelson's rotations): no find.** B1 (520): T 2.24 vs 3.85, power 1.00, **closed**; B1 part 2 = B1[206:] (314): T 2.27 vs 3.98, power 1.00, **closed**; B3 (618): T 1.75 vs 3.85, power 1.00, **closed**; B1[207:] (313): T 2.39 vs 3.71, power 1.00, **closed**.
- **H246 (the DoI recounted from a restart word, the new cells): no find.** B1 (520): T 3.07 vs 3.92, power 1.00, **closed**; B1 part 2 = B1[206:] (314): T 2.14 vs 4.07, power 1.00, **closed**; B3 (618): T 2.00 vs 4.24, power 1.00, **closed**; B1[207:] (313): T 2.17 vs 3.81, power 1.00, **closed**.
- **H244, the held texts: no find, closed (whole B1 with the usual caveat, below).** The frozen sliding scan (z ≥ 7.0) finds a B2-like key with 10% of numbers replaced, planted at a random start of each held N-text, 1.00 (B3), 1.00 (B1), 1.00 (B1 part 2) of the time; the earlier real scans of these texts peaked at z 5.17.
- **Nelson's samples were long enough; his single start was the limit.** 86% of B3's numbers and 71% of B1's are at most 300, so a key that starts at the sample's first word would have shown itself: planted keys are flagged by score in every sample for every target (1.00), and by eye 1.00 for B1 and B3 (0.86–1.00 for B1 part 2). What he lacked was starts: each test excluded one start word. A key starting one word later decodes 5% of letters right, which is chance, and he made no shift tests except on the DoI.
- **Attachment IV is Jefferson's report of 29 Nov 1821** (Cabell 1856, App. no. III): 279 of Nelson's 289 initials line up with Cabell's text in order. Six of the other ten are where Cabell prints dollar figures: Nelson's copy had words there (S T D for '$60,000', read as 'sixty thousand dollars'). The other four are three units with no word in Cabell (after 'incurred') and one extra unit; Nelson also lacks three of Cabell's words ('next', 'and', 'them').
- **Nelson's vowel impression is what an unrelated text gives.** Decoded with his 289 units, the rotation that starts one word earlier (−1) gives English-like vowel shares for both ciphers, as he reported (B1: rotations −1/0/+1 give vowel shares 0.38/0.33/0.29 (English-like: yes/no/no); B3: rotations −1/0/+1 give vowel shares 0.36/0.30/0.31 (English-like: yes/no/no)). But an unrelated 289-word window does the same for both ciphers at one of its ±1 rotations 0.10 of the time (post hoc), and the rotated decodes have no English order: quadgram B1 -7.09, B3 -7.37 (English about −4.2, noise −6.7), t share still above 0.2.
- No real cipher crosses any threshold in this workstream, so nothing goes to the A2 held-out-halves test.

## Question

Carl W. Nelson Jr. reported key tests to the Beale Cyphers Study Committee on 7 Mar 1970 and 15 Apr 1972 (NSA DOC656725, DOC656726). He keyed B1 and B3 to 200–300-word samples numbered from their first word, decoded by hand and judged the results by eye. Three questions: (1) where the texts are held, does a full search (every start, both directions, word and letter counts) find a key (H244 held part)? (2) Does Jefferson's report of 1821, which Nelson thought gave English-like vowels when rotated one word, key B1 or B3 (H245)? (3) Does the Declaration recounted from a restart word, as Nelson tried from 994 'sexes' and 822 'fundamentally', key them (H246)? And could Nelson's own protocol have seen a key at all?

## Design

**Shared conventions.** Targets B1 (520), B1 part 2 = `B1[206:]` (314), B3 (618) and the boundary check `B1[207:]` (313). A decode drops undefined letters and is scored by its mean quadgram log10-probability (`beale.m6_keysearch.P4`; English about −4.2, word-initial noise about −6.7), at least 20 letters. Family-wise α = 0.01: every variant is standardized against order-shuffled copies of the same cipher (tail-matched and cross-fitted, `doi_closure.model_from`, imported unchanged), the family statistic T is the maximum over the family, and the threshold is the 99th percentile of T over the shuffles. Plants are English passages of the period corpus (`doi_closure.plaintext`) encoded B2-like: homophone of rank r chosen with weight exp(−0.17 r), 1% of numbers off by one, numbers up to the target's own maximum. Bands follow `results/acceptance_rule.md` C (control found ≥ 80% closed, 50–80% evidence against, < 50% too weak).

**(B) Nelson's protocol.** 62 samples rebuilt from held copies: N1 the first 300 words of each of the 30 inaugural and annual messages of Jefferson, Madison and Monroe (Richardson's *Compilation*, PG 10893, 10895, 10919; body text after the dateline and salutation); N2 Nelson's 289 initials as he wrote them, and the first 289 words of the report in Cabell; N4 British Spy Letters I, II, III, V, VII, X (300 words) and IX (2,560), 5th Lucas edition; N5 the Preface of *Patrick Henry* (1817), words 1–300 and 301–600; N8 *Lady of the Lake* Cantos I and II (200); N9 *Ivanhoe* ch. I (200); N11 300-unit recounts of the DoI in Hart's numbering from 994 and 822 (words) and from 'sexes' (letters), forwards and backwards, shifted −1, 0, +1. Key = the sample's initials numbered from 1; numbers beyond the sample are undefined. Two statistics per sample: the quadgram score with gaps dropped, and a gap-aware score (quadgrams only over runs of four consecutive defined numbers, what a reader actually sees). Null: 2000 order-shuffled copies of each target. *Judged by eye* = either statistic above its own null 99th percentile for that sample (one test, no correction). *Judged by score* = the family maximum over all 62 samples × 2 statistics above its 99th percentile. Plants: the key is the text that starts at the sample's first word and runs on (so a true key's numbers can exceed the sample); 60 plants per sample and target with the B2-like encoder, and as many with a *matched* encoder whose rank weight is chosen from a grid so that the plant has the same share of numbers inside the sample as the real cipher.

**(C) H245.** The report Nelson used is Jefferson's Rector's report of 29 Nov 1821, Cabell 1856 Appendix no. III (pp. 465–470), 'In obedience to the act…' to '…with impunity.': 1706 words, 8241 letters (v3 tokenizer, hyphenated words as one). Family (41 variants): every start s of the word stream and of the letter stream, forwards and backwards, wrapping round (keys longer than the report) or not (8 sliding readings, statistic = M6-style z over all starts, a start scored only if ≥ 50% of the numbers are defined); and Nelson's rotations −5…+5 from word 1, forwards and backwards on the wrapping report, and forwards on his own 289-unit sample with numbers beyond it undefined (33 fixed readings). Null: 1000 shuffles. Plants: 120 per target, in rotation over the 8 sliding readings (random start) and Nelson's forward and backward rotations. Nelson's own statistic, the vowel share of the decode (a e i o u), is given a null: 2,000 random 289-word windows of the 13 project corpus books (`data/corpus/gutenberg`), rotations −1, 0, +1; 'English-like' = inside the central 95% of English letter samples of the same size.

**(D) H246.** Three numberings: Beale's (`data/derived/doi_beale.json`, 1312 words, first letters of the words), the plain count of the 1885 text (1,321 tokens) and Hart's renumbering (1,323). Hart's is reconstructed as the plain count with 'fellow-citizens' and 'war—in' split and 'self-evident' kept whole; it reproduces all ten renumberings in Hart's typescript and Nelson's B2 (818 valuable, 822 fundamentally, 994 sexes, 159, 195, 210, 496, 520, 549, 616). Letter counts use the text's letter stream (6,527 letters) from every letter position (a superset of restarts at word starts). Overlap map:

| Reading | Beale 1312 | Plain 1321 | Hart 1323 | Letters |
|---|---|---|---|---|
| forwards, wrapping, every restart | old: M8.3 F5 period 1 | old: M8.3 F5 period 1 | **new** | **new** |
| forwards, not wrapping, every restart | **new** (M5 had offsets ±30 only) | **new** | **new** | **new** (M5 had the stream from letter 1) |
| backwards, wrapping, every restart | **new** | **new** | **new** | **new** |
| backwards, not wrapping, every restart | **new** (M5 had from the end only) | **new** (H104 scanned PG #1 backwards; few starts fit) | **new** | **new** |

The new family has 110 variants: the 14 new sliding readings, plus Nelson's restarts on their own (Hart 994 and 822, Beale 983 and 811, plain 993 and 822, and the letter stream from 'sexes' and 'fundamentally'; each forwards and backwards, wrapping or not, shifted −1, 0, +1: 96 fixed readings). Null 1000 shuffles; 120 plants per target in rotation over the 14 sliding readings and Nelson's restarts.

**H244 held part.** The held N-texts were all in the full scans already (Gutenberg word scan; H097 period scan for the Internet Archive items). This workstream measures that scan's power on these very texts: per text and target, 10 B2-like plants at a random start with 10% of the numbers replaced by numbers drawn from the real cipher, scanned with `m6_keysearch.slide_scores` (every start), found if z ≥ 7.0 (acceptance rule A1, frozen 2026-12-04).

## Pre-registration

Frozen 2026-12-05T21:59:22 in `data/derived/nelson_replication/frozen.json`, committed before any real cipher was scored (d0a7c38 2026-12-05T22:00:04-05:00 M8.31: threshold and control power frozen before the real B1/B3 pass). Nulls and plants only; no real cipher was decoded by this module before that commit.

| Family | Target | Variants (scorable) | Null T mean | Threshold T (99%) | Power, B2-like (1% off by one) | 99% CI | Correct reading | Power, 10% replaced | Plant T median (1% / 10%) | Band if null |
|---|---|---|---|---|---|---|---|---|---|---|
| H245 | B1 (520) | 41 (41) | 2.25 | **3.850** | **1.00** | 0.948–1 | 1.00 | 1.00 | 27.8 / 21.3 | closed |
| H245 | B1 part 2 = B1[206:] (314) | 41 (41) | 2.24 | **3.978** | **1.00** | 0.948–1 | 1.00 | 1.00 | 22.0 / 15.5 | closed |
| H245 | B3 (618) | 41 (41) | 2.26 | **3.852** | **1.00** | 0.948–1 | 1.00 | 1.00 | 32.7 / 24.9 | closed |
| H245 | B1[207:] (313) | 41 (41) | 2.25 | **3.711** | **1.00** | 0.948–1 | 1.00 | 1.00 | 21.5 / 15.3 | closed |
| H246 | B1 (520) | 110 (110) | 2.48 | **3.921** | **1.00** | 0.948–1 | 1.00 | 1.00 | 26.8 / 20.3 | closed |
| H246 | B1 part 2 = B1[206:] (314) | 110 (110) | 2.50 | **4.069** | **1.00** | 0.948–1 | 1.00 | 1.00 | 21.6 / 15.6 | closed |
| H246 | B3 (618) | 110 (110) | 2.42 | **4.238** | **1.00** | 0.948–1 | 1.00 | 1.00 | 30.4 / 22.6 | closed |
| H246 | B1[207:] (313) | 110 (110) | 2.50 | **3.806** | **1.00** | 0.948–1 | 1.00 | 1.00 | 21.4 / 15.5 | closed |

The band is set by the B2-like control (as in M8.3 and the acceptance rule's definition of a planted control); the 10%-replaced plants are a robustness check.

Power by planted reading (all targets):

- **H245:** `slide:rw:fw:wrap` 1.00/1.00/1.00/1.00; `slide:rw:fw:nowrap` 1.00/1.00/1.00/1.00; `slide:rw:bw:wrap` 1.00/1.00/1.00/1.00; `slide:rw:bw:nowrap` 1.00/1.00/1.00/1.00; `slide:rl:fw:wrap` 1.00/1.00/1.00/1.00; `slide:rl:fw:nowrap` 1.00/1.00/1.00/1.00; `slide:rl:bw:wrap` 1.00/1.00/1.00/1.00; `slide:rl:bw:nowrap` 1.00/1.00/1.00/1.00; `rot:cyclic:fw` 1.00/1.00/1.00/1.00; `rot:cyclic:bw` 1.00/1.00/1.00/1.00 (B1 / B1 part 2 / B3 / B1[207:]).
- **H246:** `slide:hart:fw:wrap` 1.00/1.00/1.00/1.00; `slide:hart:fw:nowrap` 1.00/1.00/1.00/1.00; `slide:hart:bw:wrap` 1.00/1.00/1.00/1.00; `slide:hart:bw:nowrap` 1.00/1.00/1.00/1.00; `slide:beale:fw:nowrap` 1.00/1.00/1.00/1.00; `slide:beale:bw:wrap` 1.00/1.00/1.00/1.00; `slide:beale:bw:nowrap` 1.00/1.00/1.00/1.00; `slide:plain:fw:nowrap` 1.00/1.00/1.00/1.00; `slide:plain:bw:wrap` 1.00/1.00/1.00/1.00; `slide:plain:bw:nowrap` 1.00/1.00/1.00/1.00; `slide:letters:fw:wrap` 1.00/1.00/1.00/1.00; `slide:letters:fw:nowrap` 1.00/1.00/1.00/1.00; `slide:letters:bw:wrap` 1.00/1.00/1.00/1.00; `slide:letters:bw:nowrap` 1.00/1.00/1.00/1.00; `nelson_restart` 1.00/1.00/1.00/1.00 (B1 / B1 part 2 / B3 / B1[207:]).

Protocol (B): power of Nelson's protocol, mean over each group's samples (B2-like plants / matched plants; share = mean share of the cipher's numbers inside the sample):

| Group (samples) | Target | Share inside sample, real | Share, B2-like plant | By eye, B2-like | By score, B2-like | By eye, matched | By score, matched |
|---|---|---|---|---|---|---|---|
| N1 messages, first 300 words (30) | B1 (520) | 0.71 | 0.80 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy letters, 300 (6) | B1 (520) | 0.71 | 0.82 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy Letter IX, 2,560 (1) | B1 (520) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| N5 Patrick Henry preface, 300 (2) | B1 (520) | 0.71 | 0.77 | 1.00 | 1.00 | 1.00 | 1.00 |
| N8 Lady of the Lake cantos, 200 (2) | B1 (520) | 0.59 | 0.70 | 1.00 | 1.00 | 1.00 | 1.00 |
| N9 Ivanhoe ch. I, 200 (1) | B1 (520) | 0.59 | 0.73 | 1.00 | 1.00 | 1.00 | 1.00 |
| N2 Jefferson's report, 289 (2) | B1 (520) | 0.71 | 0.74 | 1.00 | 1.00 | 1.00 | 1.00 |
| N11 DoI restarts (Hart), 300 (18) | B1 (520) | 0.71 | 0.82 | 1.00 | 1.00 | 1.00 | 1.00 |
| N1 messages, first 300 words (30) | B1 part 2 = B1[206:] (314) | 0.70 | 0.80 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy letters, 300 (6) | B1 part 2 = B1[206:] (314) | 0.70 | 0.82 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy Letter IX, 2,560 (1) | B1 part 2 = B1[206:] (314) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| N5 Patrick Henry preface, 300 (2) | B1 part 2 = B1[206:] (314) | 0.70 | 0.77 | 1.00 | 1.00 | 1.00 | 1.00 |
| N8 Lady of the Lake cantos, 200 (2) | B1 part 2 = B1[206:] (314) | 0.56 | 0.70 | 1.00 | 1.00 | 1.00 | 1.00 |
| N9 Ivanhoe ch. I, 200 (1) | B1 part 2 = B1[206:] (314) | 0.56 | 0.74 | 1.00 | 1.00 | 1.00 | 1.00 |
| N2 Jefferson's report, 289 (2) | B1 part 2 = B1[206:] (314) | 0.70 | 0.74 | 0.97 | 1.00 | 0.86 | 1.00 |
| N11 DoI restarts (Hart), 300 (18) | B1 part 2 = B1[206:] (314) | 0.70 | 0.82 | 1.00 | 1.00 | 1.00 | 1.00 |
| N1 messages, first 300 words (30) | B3 (618) | 0.86 | 0.82 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy letters, 300 (6) | B3 (618) | 0.86 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy Letter IX, 2,560 (1) | B3 (618) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| N5 Patrick Henry preface, 300 (2) | B3 (618) | 0.86 | 0.79 | 1.00 | 1.00 | 1.00 | 1.00 |
| N8 Lady of the Lake cantos, 200 (2) | B3 (618) | 0.74 | 0.71 | 1.00 | 1.00 | 1.00 | 1.00 |
| N9 Ivanhoe ch. I, 200 (1) | B3 (618) | 0.74 | 0.74 | 1.00 | 1.00 | 1.00 | 1.00 |
| N2 Jefferson's report, 289 (2) | B3 (618) | 0.85 | 0.77 | 1.00 | 1.00 | 1.00 | 1.00 |
| N11 DoI restarts (Hart), 300 (18) | B3 (618) | 0.86 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 |

Start offsets (what one start cannot see): when the true key starts 1, 2, 5 or 20 units after Nelson's first word, his decode gets 0.053, 0.049, 0.059, 0.057 of the defined letters right (B3; B1 0.053, 0.049, 0.059, 0.058): chance, about one letter in eighteen. At the right start it gets 0.983.

Family thresholds for the protocol (max over 62 samples × 2 statistics, standardized): B1 (520) 3.838, B1 part 2 = B1[206:] (314) 3.819, B3 (618) 3.906, B1[207:] (313) 3.900.

Vowel null (Nelson's statistic): English letters have a vowel share of 0.378. Decoding with a random 289-word window of an unrelated book gives an English-like vowel share (inside the 95% English band) for B1 0.13 and B3 0.11 of the time; at least one of the two ±1 rotations is English-like 0.20 (B1) and 0.16 (B3).

H244: power of the frozen z ≥ 7.0 scan on the held texts, pooled: B3 1.00, B1 1.00, B1 part 2 1.00 (table in Results).

## Results

### (A) Replication table

H244 power = share of 10 plants found at z ≥ 7.0 for B3/B1/B1 part 2.

| # | Text | Held? Copy | Earlier result (real z; all below 7.0) | What M8.31 adds |
|---|---|---|---|---|
| N1 | Inaugural and annual messages, Jefferson–Monroe | held: Richardson's *Compilation* (1897), PG 10893, 10895, 10919 | PG 10893: z B3 4.24, B1 3.92, B1 pt 2 3.84; PG 10895: z B3 4.66, B1 4.39, B1 pt 2 3.91; PG 10919: z B3 4.26, B1 4.13, B1 pt 2 4.09 (`gutenberg_scan`, threshold 7.0) | Nelson's 30 samples re-run; protocol power; H244 power 1.0/1.0/1.0, 1.0/1.0/1.0, 1.0/1.0/1.0 |
| N2 | Jefferson's report, *Lynchburg Press* 4 Jan 1822 | held: Cabell 1856 App. no. III (same report; printing differs in ~10 of 289 words) | earlyhistoryofun00cabe: z B3 4.46, B1 4.29, B1 pt 2 4.27; letters B3 4.76 (H097, `period_corpora`) | Attachment IV aligned; **H245** family; vowel statistic with a null; H244 power 1.0/1.0/1.0 |
| N3 | Wirt, *Two Principal Arguments … Burr* (1808) | not held | – | none (M8.32) |
| N4 | Wirt, *British Spy*, 6th ed. (Lucas 1817) | held: 5th ed. (Lucas) and 3rd ed. (Richmond), IA | lettersbritishs00wirtgoog: z B3 3.61, B1 3.75, B1 pt 2 4.18; letters B3 4.57; lettersbritishs04wirtgoog: z B3 3.31, B1 3.93, B1 pt 2 4.53; letters B3 4.11 | Letters I, II, III, V, VII, X and IX re-run; H244 power 1.0/1.0/1.0, 1.0/1.0/1.0 |
| N5 | Wirt, *Patrick Henry* (1817), Preface | held: 1817 1st ed. and two later copies, IA | sketchesoflifechara00wirt: z B3 4.24, B1 4.49, B1 pt 2 4.43; letters B3 4.60 | Preface samples re-run; H244 power 1.0/1.0/1.0 |
| N6 | 'The Jefferson Bible' | not held; first printed 1895–1904, not a period text | – | none |
| N7 | Jefferson's *Farm Book* | not held; manuscript, printed 1953 | – | none |
| N8 | Scott, *Lady of the Lake* (1810) | held: PG 3011, 28287 (later editions) | PG 3011: z B3 3.68, B1 3.47, B1 pt 2 4.28; PG 28287: z B3 3.76, B1 3.64, B1 pt 2 3.68 | Canto samples re-run; H244 power 1.0/1.0/1.0, 1.0/1.0/1.0 |
| N9 | Scott, *Ivanhoe* | held: PG 82 | PG 82: z B3 4.60, B1 4.59, B1 pt 2 4.91 | Ch. I sample re-run; H244 power 1.0/1.0/1.0 |
| N10 | Wirt, *The Old Bachelor* (1814) | not held (PG 1192 is Congreve's play) | – | none (M8.32) |
| N11 | DoI recounted from 994 and 822 (Hart) | held: the 1885 text; Beale's, plain and Hart's numberings | M5 (69 variants, from word 1 and from the end); M8.3 F5 period 1 (forward wrap from every restart, Beale and plain): closed | Nelson's 18 recounts re-run; **H246** new cells; Nelson's restarts on their own |
| N12 | Lewis and Clark | held: PG 8419 (journals), 16565 (1814 *History*) | PG 8419: z B3 4.66, B1 4.66, B1 pt 2 4.56; PG 16565: z B3 4.55, B1 4.51, B1 pt 2 4.62 | H244 power 1.0/1.0/1.0, 1.0/1.0/1.0 |
| N13 | Baines, *Wars of the French Revolution* (1815) | not held | – | none (M8.32) |
| N14 | Silliman's *Journal*, 'The Prairies of the West' | partly: PG 52663 = vol. 1 (1818), which does not carry that article | PG 52663: z B3 4.01, B1 4.45, B1 pt 2 4.37 | H244 power 1.0/1.0/1.0 |
| N15 | Paine, *Age of Reason*, *Common Sense*, 'Astronomy' | held: PG 3743, 147; 'Astronomy' not identified | PG 3743: z B3 4.03, B1 4.36, B1 pt 2 4.54; PG 147: z B3 3.89, B1 4.07, B1 pt 2 3.76 | H244 power 1.0/1.0/1.0, 1.0/1.0/1.0 |
| N16 | Milton, *Paradise Lost* | held: PG 20, 26 | PG 20: z B3 4.40, B1 4.38, B1 pt 2 4.44; PG 26: z B3 4.14, B1 4.36, B1 pt 2 4.24 | H244 power 1.0/1.0/1.0, – |
| N17 | *The American Star* (songster) | not held | – | none (M8.32) |
| N18 | *Edinburgh* and *Quarterly Review* | not held for 1816–22 (Gutenberg has later *Quarterly* issues only) | – | none (M8.32) |

### (B) Nelson's protocol on the real ciphers, and its power

**Power.** Mean over each group's samples. Plants keyed on the text from the sample's first word on; 'matched' plants have the real cipher's share of numbers inside the sample.

| Group | Target | Real share inside | By eye (B2-like) | By score (B2-like) | By eye (matched) | By score (matched) |
|---|---|---|---|---|---|---|
| N1 messages, first 300 words (30) | B3 (618) | 0.86 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy letters, 300 (6) | B3 (618) | 0.86 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy Letter IX, 2,560 (1) | B3 (618) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| N5 Patrick Henry preface, 300 (2) | B3 (618) | 0.86 | 1.00 | 1.00 | 1.00 | 1.00 |
| N8 Lady of the Lake cantos, 200 (2) | B3 (618) | 0.74 | 1.00 | 1.00 | 1.00 | 1.00 |
| N9 Ivanhoe ch. I, 200 (1) | B3 (618) | 0.74 | 1.00 | 1.00 | 1.00 | 1.00 |
| N2 Jefferson's report, 289 (2) | B3 (618) | 0.85 | 1.00 | 1.00 | 1.00 | 1.00 |
| N11 DoI restarts (Hart), 300 (18) | B3 (618) | 0.86 | 1.00 | 1.00 | 1.00 | 1.00 |
| N1 messages, first 300 words (30) | B1 (520) | 0.71 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy letters, 300 (6) | B1 (520) | 0.71 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy Letter IX, 2,560 (1) | B1 (520) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| N5 Patrick Henry preface, 300 (2) | B1 (520) | 0.71 | 1.00 | 1.00 | 1.00 | 1.00 |
| N8 Lady of the Lake cantos, 200 (2) | B1 (520) | 0.59 | 1.00 | 1.00 | 1.00 | 1.00 |
| N9 Ivanhoe ch. I, 200 (1) | B1 (520) | 0.59 | 1.00 | 1.00 | 1.00 | 1.00 |
| N2 Jefferson's report, 289 (2) | B1 (520) | 0.71 | 1.00 | 1.00 | 1.00 | 1.00 |
| N11 DoI restarts (Hart), 300 (18) | B1 (520) | 0.71 | 1.00 | 1.00 | 1.00 | 1.00 |
| N1 messages, first 300 words (30) | B1 part 2 = B1[206:] (314) | 0.70 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy letters, 300 (6) | B1 part 2 = B1[206:] (314) | 0.70 | 1.00 | 1.00 | 1.00 | 1.00 |
| N4 British Spy Letter IX, 2,560 (1) | B1 part 2 = B1[206:] (314) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| N5 Patrick Henry preface, 300 (2) | B1 part 2 = B1[206:] (314) | 0.70 | 1.00 | 1.00 | 1.00 | 1.00 |
| N8 Lady of the Lake cantos, 200 (2) | B1 part 2 = B1[206:] (314) | 0.56 | 1.00 | 1.00 | 1.00 | 1.00 |
| N9 Ivanhoe ch. I, 200 (1) | B1 part 2 = B1[206:] (314) | 0.56 | 1.00 | 1.00 | 1.00 | 1.00 |
| N2 Jefferson's report, 289 (2) | B1 part 2 = B1[206:] (314) | 0.70 | 0.97 | 1.00 | 0.86 | 1.00 |
| N11 DoI restarts (Hart), 300 (18) | B1 part 2 = B1[206:] (314) | 0.70 | 1.00 | 1.00 | 1.00 | 1.00 |

**Real decodes.** No sample's decode of any cipher rises above the family threshold: B1 (520) T 2.66 vs 3.84 (family-wise p 0.43); 3 of 62 samples above their own 99th percentile; B1 part 2 = B1[206:] (314) T 2.70 vs 3.82 (family-wise p 0.37); 2 of 62 samples above their own 99th percentile; B3 (618) T 2.66 vs 3.91 (family-wise p 0.40); 2 of 62 samples above their own 99th percentile; B1[207:] (313) T 2.79 vs 3.90 (family-wise p 0.32); 2 of 62 samples above their own 99th percentile. A sample counts if either of its two statistics passes its own 1% point, so about 1.2–2.5 such exceedances per target are expected by chance; every one of them scores −6.2 to −7.5 (noise), far from English.

Nelson's 'preponderance of T': the share of t in the decodes (English text about 0.09; word initials about 0.16):

| Sample | L | B3 inside | B3 t share | B3 top letters | B1 inside | B1 t share | B1 top letters |
|---|---|---|---|---|---|---|---|
| N1 Jefferson First Inaugural Address | 300 | 0.86 | 0.20 | t0.20 o0.12 a0.09 | 0.71 | 0.19 | t0.19 a0.13 o0.11 |
| N1 Jefferson First Annual Message | 300 | 0.86 | 0.24 | t0.24 a0.12 o0.10 | 0.71 | 0.19 | t0.19 a0.14 o0.12 |
| N1 Jefferson Second Annual Message | 300 | 0.86 | 0.16 | t0.16 o0.13 a0.10 | 0.71 | 0.15 | o0.16 t0.15 a0.12 |
| N1 Jefferson Third Annual Message | 300 | 0.86 | 0.18 | t0.18 a0.10 o0.10 | 0.71 | 0.21 | t0.21 a0.15 o0.11 |
| N1 Jefferson Fourth Annual Message | 300 | 0.86 | 0.21 | t0.21 o0.13 w0.09 | 0.71 | 0.23 | t0.23 o0.10 w0.09 |
| N1 Jefferson Second Inaugural Address | 300 | 0.86 | 0.19 | t0.19 a0.15 o0.12 | 0.71 | 0.18 | t0.18 o0.14 a0.09 |
| N1 Jefferson Fifth Annual Message | 300 | 0.86 | 0.25 | t0.25 w0.11 o0.10 | 0.71 | 0.21 | t0.21 o0.16 a0.12 |
| N1 Jefferson Sixth Annual Message | 300 | 0.86 | 0.18 | t0.18 a0.11 i0.08 | 0.71 | 0.14 | t0.14 o0.10 a0.09 |
| N1 Jefferson Seventh Annual Message | 300 | 0.86 | 0.15 | t0.15 o0.11 a0.10 | 0.71 | 0.17 | t0.17 a0.13 o0.11 |
| N1 Jefferson Eighth Annual Message | 300 | 0.86 | 0.18 | t0.18 a0.12 o0.11 | 0.71 | 0.14 | t0.14 o0.12 e0.08 |
| N1 Madison First Inaugural Address | 300 | 0.86 | 0.22 | t0.22 a0.17 o0.07 | 0.71 | 0.23 | t0.23 a0.16 o0.10 |
| N1 Madison First Annual Message | 300 | 0.86 | 0.17 | t0.17 a0.12 i0.11 | 0.71 | 0.18 | t0.18 a0.12 o0.09 |
| N1 Madison Second Annual Message | 300 | 0.86 | 0.15 | t0.15 a0.15 i0.11 | 0.71 | 0.15 | a0.17 t0.15 o0.12 |
| N1 Madison Third Annual Message | 300 | 0.86 | 0.24 | t0.24 o0.11 a0.08 | 0.71 | 0.22 | t0.22 o0.09 a0.08 |
| N1 Madison Fourth Annual Message | 300 | 0.86 | 0.16 | t0.16 a0.13 i0.12 | 0.71 | 0.14 | t0.14 i0.13 a0.10 |
| N1 Madison Second Inaugural Address | 300 | 0.86 | 0.15 | t0.15 a0.12 o0.10 | 0.71 | 0.17 | t0.17 a0.15 w0.08 |
| N1 Madison Fifth Annual Message | 300 | 0.86 | 0.21 | t0.21 w0.08 i0.08 | 0.71 | 0.21 | t0.21 a0.08 w0.08 |
| N1 Madison Sixth Annual Message | 300 | 0.86 | 0.17 | t0.17 a0.12 o0.10 | 0.71 | 0.22 | t0.22 i0.11 o0.10 |
| N1 Madison Seventh Annual Message | 300 | 0.86 | 0.20 | t0.20 a0.15 o0.12 | 0.71 | 0.23 | t0.23 a0.17 o0.12 |
| N1 Madison Eighth Annual Message | 300 | 0.86 | 0.15 | t0.15 a0.12 o0.09 | 0.71 | 0.15 | t0.15 a0.11 i0.09 |
| N1 Monroe First Inaugural Address | 300 | 0.86 | 0.13 | t0.13 i0.12 o0.12 | 0.71 | 0.13 | t0.13 a0.12 i0.11 |
| N1 Monroe First Annual Message | 300 | 0.86 | 0.12 | o0.12 t0.12 a0.12 | 0.71 | 0.09 | a0.17 t0.09 o0.09 |
| N1 Monroe Second Annual Message | 300 | 0.86 | 0.20 | t0.20 a0.09 w0.08 | 0.71 | 0.20 | t0.20 o0.09 a0.08 |
| N1 Monroe Third Annual Message | 300 | 0.86 | 0.18 | t0.18 a0.10 s0.10 | 0.71 | 0.16 | t0.16 s0.11 a0.10 |
| N1 Monroe Fourth Annual Message | 300 | 0.86 | 0.13 | t0.13 o0.13 i0.13 | 0.71 | 0.14 | t0.14 a0.13 i0.12 |
| N1 Monroe Second Inaugural Address | 300 | 0.86 | 0.18 | t0.18 i0.11 o0.10 | 0.71 | 0.18 | t0.18 a0.10 c0.09 |
| N1 Monroe Fifth Annual Message | 300 | 0.86 | 0.15 | t0.15 a0.11 b0.10 | 0.71 | 0.14 | t0.14 a0.12 o0.09 |
| N1 Monroe Sixth Annual Message | 300 | 0.86 | 0.18 | t0.18 o0.15 i0.12 | 0.71 | 0.20 | t0.20 o0.15 i0.13 |
| N1 Monroe Seventh Annual Message | 300 | 0.86 | 0.18 | t0.18 w0.12 i0.11 | 0.71 | 0.16 | t0.16 i0.12 w0.10 |
| N1 Monroe Eighth Annual Message | 300 | 0.86 | 0.18 | t0.18 a0.09 o0.09 | 0.71 | 0.18 | t0.18 o0.12 a0.10 |
| N4 British Spy Letter I | 300 | 0.86 | 0.14 | a0.15 t0.14 m0.09 | 0.71 | 0.15 | a0.15 t0.15 m0.10 |
| N4 British Spy Letter II | 300 | 0.86 | 0.23 | t0.23 o0.09 c0.08 | 0.71 | 0.19 | t0.19 o0.12 i0.10 |
| N4 British Spy Letter III | 300 | 0.86 | 0.19 | t0.19 a0.10 o0.09 | 0.71 | 0.17 | t0.17 o0.10 s0.09 |
| N4 British Spy Letter V | 300 | 0.86 | 0.18 | t0.18 o0.09 p0.08 | 0.71 | 0.18 | t0.18 o0.10 w0.08 |
| N4 British Spy Letter VII | 300 | 0.86 | 0.16 | t0.16 a0.10 o0.09 | 0.71 | 0.15 | t0.15 a0.12 o0.09 |
| N4 British Spy Letter X | 300 | 0.86 | 0.19 | t0.19 a0.10 i0.09 | 0.71 | 0.15 | t0.15 i0.11 a0.10 |
| N4 British Spy Letter IX | 2560 | 1.00 | 0.21 | t0.21 o0.11 a0.09 | 1.00 | 0.20 | t0.20 o0.11 a0.09 |
| N5 Patrick Henry Preface, words 1-300 | 300 | 0.86 | 0.18 | t0.18 w0.09 o0.09 | 0.71 | 0.18 | t0.18 o0.12 a0.09 |
| N5 Patrick Henry Preface, words 301-600 | 300 | 0.86 | 0.21 | t0.21 a0.18 o0.11 | 0.71 | 0.21 | t0.21 a0.18 o0.10 |
| N8 Lady of the Lake, Canto First (The Chase) | 200 | 0.74 | 0.16 | t0.16 s0.10 a0.10 | 0.59 | 0.15 | t0.15 s0.10 a0.10 |
| N8 Lady of the Lake, Canto Second (The Island) | 200 | 0.74 | 0.17 | t0.17 s0.09 w0.06 | 0.59 | 0.17 | t0.17 s0.09 m0.08 |
| N9 Ivanhoe, Chapter I (from the motto) | 200 | 0.74 | 0.19 | t0.19 o0.10 w0.09 | 0.59 | 0.17 | t0.17 o0.10 w0.09 |
| N2 Jefferson report, Nelson's 289 initials (Attachment IV) | 289 | 0.85 | 0.27 | t0.27 o0.14 a0.09 | 0.71 | 0.26 | t0.26 o0.19 a0.10 |
| N2 Jefferson report, first 289 words (Cabell 1856) | 289 | 0.85 | 0.24 | t0.24 o0.15 a0.12 | 0.71 | 0.24 | t0.24 o0.15 a0.11 |
| N11 DoI (Hart), words from 994 'sexes', forwards, shift +0 | 300 | 0.86 | 0.17 | t0.17 a0.11 o0.09 | 0.71 | 0.22 | t0.22 o0.09 h0.08 |
| N11 DoI (Hart), words from 994 'sexes', backwards, shift +0 | 300 | 0.86 | 0.14 | a0.15 t0.14 o0.14 | 0.71 | 0.13 | t0.13 a0.12 o0.12 |
| N11 DoI (Hart), words from 822 'fundamentally', forwards, shift +0 | 300 | 0.86 | 0.18 | t0.18 a0.14 o0.10 | 0.71 | 0.17 | t0.17 a0.14 o0.11 |
| N11 DoI (Hart), words from 822 'fundamentally', backwards, shift +0 | 300 | 0.86 | 0.14 | a0.17 o0.15 t0.14 | 0.71 | 0.11 | o0.19 a0.18 t0.11 |
| N11 DoI (Hart), letters from 'sexes', forwards, shift +0 | 300 | 0.86 | 0.08 | e0.16 s0.11 n0.08 | 0.71 | 0.07 | e0.15 o0.12 s0.10 |
| N11 DoI (Hart), letters from 'sexes', backwards, shift +0 | 300 | 0.86 | 0.09 | s0.11 n0.10 e0.10 | 0.71 | 0.09 | s0.12 e0.10 r0.10 |

The t excess is what any word-initial key gives: about one English word in six begins with t. It is not evidence about the key.

### (C) H245: Jefferson's report

**Attachment IV.** Nelson's 289 initials (page image of 1970 p. 19) align in order to the first 282 words of the report in Cabell, ending at 'Proctor' ("they therefore instructed their proctor", as Nelson wrote under the list). **279 of 289 agree.** Differences:

| Nelson unit | Nelson | Cabell word | Context in Cabell | Reading |
|---|---|---|---|---|
| – | – | next | Legislature at their next succeeding session | word absent from Nelson's list (printing or a skip) |
| – | – | and | funds on hand and a general | word absent from Nelson's list (printing or a skip) |
| 118 | S | – | further sum of from such moneys | where Cabell prints '$60,000': sixty thousand dollars |
| 119 | T | – | further sum of from such moneys | where Cabell prints '$60,000': sixty thousand dollars |
| 120 | D | – | further sum of from such moneys | where Cabell prints '$60,000': sixty thousand dollars |
| 145 | C | – | expenses already incuri'ed for the land | three units with no word in Cabell |
| 146 | U | – | expenses already incuri'ed for the land | three units with no word in Cabell |
| 147 | R | – | expenses already incuri'ed for the land | three units with no word in Cabell |
| 217 | D | – | a sum of obtained and the | where Cabell prints '$29,100' (two units) |
| 218 | W | – | a sum of obtained and the | where Cabell prints '$29,100' (two units) |
| 225 | D | – | further sum of is expected so | where Cabell prints '$30,900' (one unit) |
| – | – | them | Board shall enable them to fiirnish | word absent from Nelson's list (printing or a skip) |
| 244 | T | – | In the meantime the Board deemed | extra unit in Nelson's list |

Nelson's hand writes U and V with one glyph; unit 102 is illegible. The report is dated 29 Nov 1821 and addressed to the President and Directors of the Literary Fund; Nelson saw it in the *Lynchburg Press* of 4 Jan 1822. Where the figures sit, Nelson's copy evidently printed words, so the *Press* text runs a few words longer than Cabell's from unit 118 on.

| Target | T real | Threshold | Family-wise p | Power | Best variant (z) | Its decode |
|---|---|---|---|---|---|---|
| B1 (520) | 2.24 | 3.85 | 0.46 | 1.00 | `rot:cyclic:bw:+4` (2.24) | `oiavtattlootfttpewnnafacantacintmoaamlob` |
| B1 part 2 = B1[206:] (314) | 2.27 | 3.98 | 0.41 | 1.00 | `rot:cyclic:bw:+4` (2.27) | `pvtsmiobivawtowmfttakcnopoaahosaicaostot` |
| B3 (618) | 1.75 | 3.85 | 0.82 | 1.00 | `slide:rl:bw:wrap` (1.75) | `sssfpetutenesthtmtrnekondruertruentecaio` |
| B1[207:] (313) | 2.39 | 3.71 | 0.35 | 1.00 | `rot:cyclic:bw:+4` (2.39) | `vtsmiobivawtowmfttakcnopoaahosaicaostotl` |

Nelson's rotations on their own (standardized z, B1 / B3):

| Rotation | cyclic forwards | cyclic backwards | his 289 units only |
|---|---|---|---|
| -5 | 0.63 / -0.23 | 1.04 / 0.76 | 1.67 / -0.83 |
| -4 | -0.94 / -0.48 | 1.33 / -1.28 | -0.27 / 0.47 |
| -3 | -0.72 / 0.30 | -0.25 / 0.52 | 1.66 / -0.37 |
| -2 | -0.06 / 0.51 | 0.55 / -0.06 | 1.40 / 0.00 |
| -1 | -2.06 / -1.28 | 0.71 / -0.12 | 0.18 / -2.55 |
| +0 | -0.54 / -0.49 | 1.01 / -1.38 | -0.77 / -0.40 |
| +1 | 0.83 / -1.29 | -0.25 / -1.23 | -1.84 / 1.74 |
| +2 | 0.80 / -0.46 | -0.63 / 1.11 | -0.77 / 0.04 |
| +3 | 0.65 / -0.88 | -0.72 / 1.08 | 1.30 / 0.84 |
| +4 | 0.75 / -0.08 | 2.24 / 0.28 | -1.78 / 1.02 |
| +5 | 1.62 / -0.17 | -1.02 / 1.23 | -0.01 / -0.31 |

**Nelson's vowel statistic.** Decoding with his 289 units:

| Cipher | Rotation | Letters | Vowel share | English 95% band | English-like | t share |
|---|---|---|---|---|---|---|
| B1 | -1 | 365 | 0.375 | 0.345–0.408 | yes | 0.23 |
| B1 | +0 | 365 | 0.334 | 0.345–0.408 | no | 0.26 |
| B1 | +1 | 365 | 0.288 | 0.345–0.408 | no | 0.26 |
| B3 | -1 | 524 | 0.363 | 0.351–0.404 | yes | 0.22 |
| B3 | +0 | 525 | 0.297 | 0.350–0.404 | no | 0.27 |
| B3 | +1 | 525 | 0.307 | 0.350–0.404 | no | 0.26 |

Null over 2,000 unrelated 289-word windows: English-like for a single decode B1 0.13, B3 0.11; in at least one ±1 rotation B1 0.20, B3 0.16; in both ±1 rotations B1 0.06, B3 0.05. A rotation's vowel share says nothing about whether the key is right: it is the vowel share of word initials (a, i, o, e are common initials), whatever the order.

### (D) H246: the DoI recounted from a restart word

| Target | T real | Threshold | Family-wise p | Power | Best variant (z) | Its decode |
|---|---|---|---|---|---|---|
| B1 (520) | 3.07 | 3.92 | 0.13 | 1.00 | `nelson:beale:983:fw:nowrap:shift-1` (3.07) | `fwbhawatctaiwoufaoottotrorawatbibewftgaw` |
| B1 part 2 = B1[206:] (314) | 2.14 | 4.07 | 0.74 | 1.00 | `nelson:plain:993:bw:nowrap:shift+1` (2.14) | `haaportfitthocptptsttiwohstahshtomsotftd` |
| B3 (618) | 2.00 | 4.24 | 0.75 | 1.00 | `nelson:plain:993:fw:wrap:shift+0` (2.00) | `mtttcrhpreamotmtosbawtohpbwretmtaocwimwb` |
| B1[207:] (313) | 2.17 | 3.81 | 0.70 | 1.00 | `nelson:plain:993:bw:nowrap:shift+1` (2.17) | `aaportfitthocptptsttiwohstahshtomsotftdw` |

Old cells (forward wrap from every restart, Beale and plain numbering) = M8.3 F5 (period 1 inside a family of periods 1–12): B1 (520) T 2.08 vs 3.68 (p 0.45), power 1.00 (period-1 plants 1.00); B1 part 2 = B1[206:] (314) T 1.59 vs 3.62 (p 0.76), power 1.00 (period-1 plants 1.00); B3 (618) T 2.07 vs 3.63 (p 0.41), power 1.00 (period-1 plants 1.00); B1[207:] (313) T 2.24 vs 3.51 (p 0.34), power 1.00 (period-1 plants 1.00): closed.

Nelson's restarts on their own, unshifted (standardized z; B1 / B1 part 2 / B3):

| Restart | fw wrap | fw no wrap | bw wrap | bw no wrap |
|---|---|---|---|---|
| beale:811 | -1.04 / -0.46 / -0.27 | -0.15 / -0.41 / 0.29 | 1.27 / 1.00 / -1.11 | 1.66 / 1.95 / -0.68 |
| beale:983 | -0.98 / -0.93 / 0.72 | 0.83 / -0.29 / 1.18 | 1.25 / 1.34 / 0.41 | 1.46 / 1.16 / 0.41 |
| hart:822 | -0.23 / -0.06 / -0.09 | -0.15 / -0.41 / 0.29 | 0.13 / 0.35 / 0.06 | 0.21 / 0.35 / -0.47 |
| hart:994 | -0.29 / -0.82 / 1.11 | 0.83 / -0.29 / 1.18 | -0.02 / 0.24 / 0.36 | 0.07 / 0.31 / 0.36 |
| letters:fundamentally | -0.06 / 0.36 / 0.95 | -0.25 / 0.08 / 0.95 | 1.99 / 1.02 / 0.06 | 1.99 / 1.02 / 0.06 |
| letters:sexes | -0.33 / -0.22 / 0.75 | 0.30 / -0.06 / 0.75 | -0.42 / -0.34 / -0.89 | -0.42 / -0.34 / -0.89 |
| plain:822 | -0.17 / -0.59 / -1.07 | -0.05 / -1.02 / -0.15 | 0.09 / 0.37 / 0.06 | 0.21 / 0.35 / -0.47 |
| plain:993 | -1.36 / -1.62 / 2.00 | -0.46 / -1.49 / 1.97 | 0.04 / -0.29 / 0.48 | -0.24 / -0.49 / 0.48 |

The largest value anywhere is B1 read forwards, without wrapping, from the word before Nelson's 'sexes' (Beale 982 = Hart 993, 'ages'; `nelson:beale:983:fw:nowrap:shift-1`): z 3.07, family-wise p 0.13, raw quadgram -7.08 (noise). Its decode, `fwbhawatctaiwoufaoottotrorawatbibewftgaw`, is not English. Without wrapping from a late restart only B1's smallest numbers are defined, which widens that reading's null.

Largest standardized z over all 96 restart readings (shifts included): B1 (520) 3.07, B1 part 2 = B1[206:] (314) 2.14, B3 (618) 2.00, B1[207:] (313) 2.17. Each single reading's own 99.5% null point is z = 2.58.

### H244: the held texts

| Text | Words | B3 power | B1 power | B1 part 2 power | median plant z (B3) |
|---|---|---|---|---|---|
| N1 Messages, Jefferson (Richardson) | 64,285 | 1.0 | 1.0 | 1.0 | 12.6 |
| N1 Messages, Madison | 55,052 | 1.0 | 1.0 | 1.0 | 12.2 |
| N1 Messages, Monroe | 146,632 | 1.0 | 1.0 | 1.0 | 11.8 |
| N2 Cabell 1856 (Jefferson's reports) | 190,157 | 1.0 | 1.0 | 1.0 | 11.0 |
| N4 British Spy, 5th ed. (Lucas) | 33,667 | 1.0 | 1.0 | 1.0 | 12.1 |
| N4 British Spy, 3rd ed. (Richmond) | 34,711 | 1.0 | 1.0 | 1.0 | 11.9 |
| N5 Patrick Henry, 1817 | 140,255 | 1.0 | 1.0 | 1.0 | 12.5 |
| N5 Patrick Henry, 3rd ed. 1818 | 139,499 | 1.0 | 1.0 | 1.0 | 12.3 |
| N5 Patrick Henry, later copy | 141,657 | 1.0 | 1.0 | 1.0 | 12.5 |
| N8 Lady of the Lake | 76,947 | 1.0 | 1.0 | 1.0 | 9.5 |
| N8 Lady of the Lake (2nd copy) | 50,312 | 1.0 | 1.0 | 1.0 | 10.6 |
| N9 Ivanhoe | 193,369 | 1.0 | 1.0 | 1.0 | 11.9 |
| N12 Lewis and Clark, journals | 651,279 | 1.0 | 1.0 | 1.0 | 11.3 |
| N12 Lewis and Clark, 1814 History | 177,253 | 1.0 | 1.0 | 1.0 | 12.5 |
| N14 American Journal of Science vol. 1 (Silliman's, 1818) | 149,175 | 1.0 | 1.0 | 1.0 | 11.2 |
| N15 Paine, Age of Reason | 72,252 | 1.0 | 1.0 | 1.0 | 11.6 |
| N15 Paine, Common Sense | 21,952 | 1.0 | 1.0 | 1.0 | 12.9 |
| N16 Paradise Lost | 79,968 | 1.0 | 1.0 | 1.0 | 12.9 |

Pooled: B3 1.00, B1 1.00, B1 part 2 1.00. The earlier real scans of these texts (word, letter, hyphen conventions) peaked at z 5.17 (table A), against the frozen 7.0. PG 26 (a second *Paradise Lost*, read from the pg-en copy) was not re-read here; PG 20 stands for it. Whole-B1 plants are English throughout, while the real B1 part 1 is DoI-tied gibberish (M5), so the whole-B1 figure says only that an all-English B1 would have been found; the project's verdict for whole B1 on Gutenberg (H075, H076) is the coordinator's to restate.

## Bands per cipher

| Hypothesis | B1 | B1 part 2 | B3 | B1[207:] | Coverage |
|---|---|---|---|---|---|
| H244 held part | closed (1.00) | closed (1.00) | closed (1.00) | as B1 part 2 | the held N-texts (table A), word count from every start; letter counts, backwards and hyphen conventions from the earlier full scans |
| H245 | closed (1.00) | closed (1.00) | closed (1.00) | closed (1.00) | Cabell's text of the report, every start, words and letters, both directions, wrap or not; Nelson's rotations −5…+5 |
| H246 | closed (1.00) | closed (1.00) | closed (1.00) | closed (1.00) | the new cells of the overlap map; Nelson's restarts on their own |

## What Nelson's work did and did not exclude

Nelson's sample sizes were not the weak point. Two to three hundred words define most of both ciphers (86% of B3's numbers and 71% of B1's are at most 300), and a key read from the right first word would have produced plainly partial English: the planted controls are flagged in every sample, by eye and by score. The weak point was the single start. Each sample tested one starting word, and a key that starts even one word away decodes to chance letters, so each 'negative' excluded one start of one text, about one hypothesis in tens of thousands per book. His letter-distribution reading could not have told him more: any word-initial key piles up t's, and the vowel share of a decode is the vowel share of word initials, whatever the key. The project's full scans have since tested every start of every text he named that is held (H244), Jefferson's report in every reading (H245) and the Declaration from every restart (H246). What stays open is what was never held: the 1808 Burr arguments, *The Old Bachelor*, the 6th edition of the British Spy, the *American Star*, Baines and the 1816–22 Reviews (M8.32).

## Deviations

- British Spy: the project holds the 5th (Lucas, Baltimore) and 3rd (Richmond) editions, not Nelson's 6th (Lucas 1817); the 5th was used. Its OCR is poor (drop capitals and some initials misread); each letter's first word was restored by hand, the rest left as OCR. Running heads and page numbers were removed; footnotes kept.
- Messages: Nelson does not say whether he counted the salutation; the samples start at the body text. Richardson's 1897 *Compilation* stands in for the period printings.
- *Ivanhoe* ch. I starts at the motto ('Thus communed these…'); *Lady of the Lake* cantos at the first verse line, stanza numerals and line numbers removed. Nelson's 'The Chase, Canto I and II; The Island, Canto II' is read as Cantos I (The Chase) and II (The Island).
- Plants use a B2-like encoder without M8.3's ×2 weight on marker words (a restart or a book has no printed markers) and without its redraw of an immediately repeated number.
- DoI word streams use each word's own first letter, not B2's conventions (811 → y, 1005 → x) that M8.3 used.
- Hart's numbering beyond word 994 is a reconstruction (see the note for the coordinator).
- Post hoc (after the real pass): the joint vowel null (`vowel_joint_posthoc.json`, 4,000 windows), added because the real −1 rotation was English-like for B1 and B3 together and the frozen null gave only per-cipher rates. It describes Nelson's impression; it decides no band.
- Before the freeze (no real cipher scored), two control tiers were added to the first calibration: 10%-replaced plants for H245 and H246, and start-offset decodes for the protocol. A first version of the offset check scored offset plants against the real cipher's shuffled null; that compares ciphers with different number distributions, so it was replaced by decode accuracy.

## What would change the verdict

- The Lynchburg *Press* printing of 4 Jan 1822 itself: it differs from Cabell in at least 10 places in the first 289 words (spelled-out sums). H245's wrapping readings are tolerant of a few local shifts but not of a different word count over the whole report; a scan of the *Press* text would close that gap.
- The editions Nelson named but the project does not hold (Burr arguments 1808, *Old Bachelor* 1814, British Spy 6th ed. 1817, *American Star*): M8.32's job.
- Keys that change direction or restart more than once inside one cipher are outside every family here.

## Note for the coordinator

- `research_notes/…/academic_government_literature.md` gave "522" for Nelson's second restart word; the page image (1970 p. 9) reads 822 'fundamentally' (Hart's numbering; Beale's 811). Already corrected there by the coordinator.
- Hart's renumbering is reconstructed here, not read from a list: plain count with 'fellow-citizens' and 'war—in' as two words. It matches all ten attested renumberings; beyond 994 it is unattested (Nelson's 'twice-through' 2,644 = 2 × 1,322 suggests his own count was one word shorter than 1,323 somewhere after 994).
