Status (2026-12-05 11:50): **done: no find in any row** (H099, H100, H102–H109, H232 b). GPU passes over 84,641 texts, triage and slip refinement are complete. Thresholds frozen 2026-12-04 22:38:48, before any real cipher was scored on the new streams.

# M8.17 Corpus passes II (H099, H100, H102–H109, H232 b)

Code: `beale/corpus_passes2.py` (stream builders, targets, tables, CPU kernels, null, thresholds, controls), `beale/cp2_gpu.py` (GPU kernel for these tests), `beale/cp2_run.py` (full-coverage runner, H099/H100 rescans, A2 for any pass), `beale/cp2_fetch.py` (mirror fetch), `beale/cp2_report.py`. Data: `data/derived/corpus_passes2/` (`thresholds.json`, `null_exceedances.json`, `controls.json`, `controls_round1.json`, `validate_streams.json`). Numbers: `results/corpus_passes2.json`.

## Bottom line

- **No find in any row.** The GPU passes covered 84,641 texts: 63,991 local Gutenberg copies, 10,133 verified mirror copies, 94 sedthh fallbacks and 10,423 period-corpus documents.
  - In every row, hits above the frozen threshold are of three kinds: in non-Latin-script books, where letters fold to "x" (the M8.2 baseline artifact); tagged artifacts (transcripts, catalogs, German capitalized nouns, numeral tables); or texts that fail A2 (a street directory and an index of car makers, plus 137 hits in numeric tables).
  - Highest z in any English-stream book, by row:

    | H103 | H104 | H107 | H109 | H232 b |
    |---|---|---|---|---|
    | 8.60 | 7.10 | 6.78 | 7.14 | 6.81 |

  - H099/H100: 10,133 verified copies rescanned with the original word, letter and numeral passes, also with no find.
- **Every pass is built and calibrated, and its threshold is frozen.**
  - Each pass is a stream builder, a set of targets (offset vectors) and a scoring table, as the GPU backend expects.
  - Each has a shuffled-cipher null, a family-wise threshold at α = 0.01 and a planted-key control.
- **Control power at 10% replaced numbers** (B2-like):

  | Pass | Power at 10% replaced | Band if nothing is found |
  |---|---|---|
  | H104 (backwards), H106 (all letter-count variants), H107 (exact), H109, H232 b | **1.00** | closed |
  | H102: Spanish, French, German, Italian, Dutch | 0.95–1.00 | closed |
  | H103 second letter | 1.00 | closed |
  | H105 verse lines | 0.90 | closed |
  | H108: B3 halves 1.00; thirds 0.70–0.80; two keys with a random change point 0.85 | 0.70–1.00 | evidence against to closed |
  | H105 paragraphs | 0.65 | evidence against |
  | H105 sentences | 0.45 | too weak to decide |
  | H103 last letter | 0.03 (0.48 with no errors) | too weak to decide |
  | H102 Latin | 0.35 | too weak to decide |
  | H108 segments of 103 numbers | 0.00 | too weak to decide |

- **The original word scan already had power for H102.**
  - A message in Spanish, French, German, Italian or Dutch, keyed to a book in that language, is found at z ≥ 7 by the English-table scan already run in 99–100% of trials (Latin 60% at 10% replaced).
  - So the 2,849 French, 1,813 German and other pg-en books in that scan, all triaged, were already tested for H102 at that power.
- **A fetch bug truncated part of the main scan's coverage, now fixed here.**
  - `gutenberg_scan.Fetcher` accepts responses that end early. http.client's `read(amt)` returns `b''` when the connection closes before Content-Length bytes arrive.
  - Through this sandbox's proxy, about 15% of mirror responses were cut at a multiple of 4,096 bytes.
  - In the first 1,245 mirror-only books checked, 110 of the texts the main scan read were shorter than the full file, 107 of them at an exact multiple of 4,096 bytes.
  - **Full count, after the fetch:** of the 3,843 mirror-only books with a verified copy, **405 (10.5%) were scanned truncated by the main scan**, 316 of them at an exact multiple of 4,096 bytes. 11.4 M characters were missing in all, and none of the main scan's texts was longer than the full file (`data/derived/corpus_passes2/main_scan_truncation.json`). The H099 rescan of verified copies closes this gap.
  - `cp2_fetch.VerifyingFetcher` requires the received length to equal Content-Length. Other workstreams' fetchers (period_fetch, newspapers_fetch, m818_fetch with curl) check sizes, sha256 or curl's own errors.

## Pre-registration: null, threshold rule, frozen thresholds

- **Statistic.** Every test is a sliding-start scan: the decode `stream[s + off_i]` is scored by its mean quadgram log10 probability at every start s, and per book z = (best − mean) / sd. This is `gutenberg_scan._stats`.
  - `slide_tab` reproduces `m6_keysearch.slide_scores` exactly: 0 mismatches in 10 book × target checks.
- **Units without a letter.** These are a one-letter word's second letter, or a space or punctuation mark counted as a character. They score the expected value of a random English letter.
- **Null.** The same scan with the target's numbers shuffled (same numbers, no order), on real books:
  - 120 manu books (shard −1) for every English row;
  - the first 40 of them for H106;
  - for H102, 25 pg-en books per language (Latin: 6), excluding the books other_languages used for training or held-out text.
  - The real ciphers were never scored in the null.
- **Rule.** Fit an exponential tail to the per-start null z above 4. The threshold is the z at which that tail expects 0.01 false alarms over the row's whole family: every test × every book × every start of the planned coverage.
  - The planned coverage is the main scan's 4.49 × 10⁹ words (4.51 × 10⁹ with hyphens split) × 1.25, the allowance for the mirror copies and M8.7's period corpora.
  - The threshold is never below 7.0.
- **Fit check.** The exponential fits track the observed tails (exceedances over z = 4, 4.5, 5, 5.5, 6). For example, H103: observed 1,486 / 354 / 76 / 13 / 1 against fitted 1,486 / 340 / 78 / 18 / 4.

| Row | Tests per book | Family (starts) | Null starts sampled | Null max | Gaussian value | **Threshold (frozen)** |
|---|---|---|---|---|---|---|
| H103 | 8 | 4.5 × 10¹⁰ | 3.6 × 10⁷ | 6.05 | 7.24 | **10.45** |
| H104 | 4 | 2.3 × 10¹⁰ | 1.8 × 10⁷ | 5.44 | 7.15 | **8.18** |
| H105 | 4 (+2 verse) | 1.1 × 10⁹ | 3.7 × 10⁵ | 4.92 | 6.72 | **8.69** |
| H106 | 12 | 3.3 × 10¹¹ | 9.6 × 10⁷ | 5.66 | 7.51 | **8.30** |
| H107 | 12 | 6.8 × 10¹⁰ | 5.4 × 10⁷ | 5.61 | 7.30 | **8.21** |
| H108 | 38 (19 segments × 2) | 2.1 × 10¹¹ | 9.1 × 10⁶ | 5.20 | 7.45 | **8.23** |
| H109 | 2 | 1.1 × 10¹⁰ | 8.9 × 10⁶ | 4.87 | 7.05 | **7.54** |
| H232 b | 8 | 4.5 × 10¹⁰ | 1.8 × 10⁷ | 5.74 | 7.24 | **8.55** |
| H102 | 4 per book in its language | 2.2 × 10⁹ | 2.2 × 10⁷ | 5.99 | 6.82 | **9.06** |

H103 and H102 have heavier null tails (exponential λ = 2.95 and 3.36, against 4.2–4.8 elsewhere):
- in H103, from the last-letter streams, whose letters (e, s, d, t, y …) are few and predictable;
- in H102, from the language tables.

**Controls.** A key is planted in a real host under the pass's own rule:
- the message is B2's plaintext or an English passage (for H102, held-out text of that language);
- numbers are drawn with the target's own distribution;
- 0% or 10% of numbers are replaced at random;
- **found** means the host's best start is the true start and z ≥ the row's threshold.

"Original pass" is the already-run scan (word initials or letter count, z ≥ 7) on the same planted key: it shows the blind spot each pass closes. The detailed cells are in `controls.json`.

## H099 / H100: better copies (mirror-only and sedthh-only books)

- **Id lists** come from the frozen snapshot `results_final.jsonl`:
  - **3,845 mirror-only** ids (status ok or too_short, no local copy);
  - **6,384 sedthh-only** ids.
  - The 1,300 mirror `not_found` ids were not requested again. They 404'd on all three names and are audio books, reserved numbers and other non-text items.
- **Source and pace.**
  - Source: `https://mirrors.xmission.com/gutenberg/…/<id>.txt | <id>-0.txt | <id>-8.txt`.
  - Mirror-only ids ask first for the file the main scan used; sedthh-only ids use `suffix_order`.
  - One connection, ≥ 1 s + U(0, 0.5) s between request starts, generic User-Agent, Content-Length verified.
  - Files: `data/raw/gutenberg_mirror/<id>.txt`. Log: `data/raw/gutenberg_mirror.fetched.tsv`, with size, Content-Length, sha256 and `verified`.
- **Totals (fetch finished 2026-12-05 03:36):**

  | Group | Planned | Verified copies | Not on mirror | Still incomplete |
  |---|---|---|---|---|
  | mirror-only | 3,845 | 3,843 | 0 | 2 (#3900, #23646) |
  | sedthh-only | 6,384 | 6,290 | 94 | 0 |

  - Overall: **10,133 verified files, 2,830,046,333 bytes (2.83 GB), 13,486 requests** over about 4.5 h, including the 1,283 files re-fetched after the completeness fix.
  - The 94 sedthh-only ids not on the mirror keep their sedthh copy (the runner's fallback). The 2 incomplete mirror-only ids failed 5 tries each; #3900's stale partial file was moved to `data/raw/gutenberg_mirror/unverified/`.
- **Stream cache.** `gpu_streams build-mirror` was run from this session (outside the sandbox), as the coordinator asked. It adds the verified copies to `data/derived/gpu_streams/` as source `mirror`. Files younger than 10 minutes are skipped, so it is rerun once more.
- **Rescans: done (2026-12-05 04:25, GPU, tokened kernels; `data/derived/corpus_passes2/rescan/`).** Every verified copy (10,133 books) was rescanned with the three original passes at their standing z ≥ 7:

  | Pass | Mirror-only (3,843) | Sedthh-only (6,290) |
  |---|---|---|
  | Word initials, both hyphen conventions (quad + alpha) | 3,656 scanned, 187 too short | 6,086 scanned, 204 too short |
  | Letter count (B3, B1 part 2) | 3,790 scanned, **first time ever** | 6,248 scanned |
  | Numerals as words (rule ≥ 10 per 3,000 words) | 2,284 scanned, 1,559 sparse, **first time ever** | 3,318 scanned, 2,972 sparse |

  - The streams were built from the text with the same functions the stream cache uses, so they are identical by construction. The coordinator asked for `build-mirror` afterwards; it has been run.
  - **Hits: 24 in 13 books. No find.**
    - **Tagged as artifacts (22):**
      - numeral-pass hits in digit-heavy books: #3651 *The Square Root of 4 to a Million Places*, z 69–79; #24454, #33223, #79498, #79838, #22097;
      - chess notation: #4542, and #4656 for B1 part 2;
      - an alpha hit in #79468.
    - **Untagged (2), both fail A4 and A2:**
      - #4656 *Checkmates for 4 Pieces*, letter pass, B3, z 53.2: the key span is chess notation, not prose (A4). A2 gives +3.19 / −0.74, failing the second direction.
      - #39201 *Correspondance diplomatique de Bertrand de Salignac de La Mothe-Fénelon* (mirror-only; the same work as #41226 in the main triage), word pass, B1 ≤ 1312, z 7.17. A2 gives +1.27 / +0.36.
    - Details: `data/derived/corpus_passes2/rescan_triage.json`.
  - **Status:**
    - H099 (mirror-only books) is closed for the word, letter and numeral passes, at those passes' published power, on full verified copies. This also replaces the 405 copies the main scan had read truncated.
    - H100 (sedthh-only books) is closed likewise on mirror copies. The 94 ids not on the mirror keep their sedthh copy, at about 60% key-span fidelity.

## H102: non-English plaintext keyed to a book in the same language

- **Tables:** the quadgram models of `beale/other_languages.py`. Each was trained on pg-en books tagged with that one language: Spanish, French, German, Italian, Dutch 25 M letters each; Latin 12 M.
- **Coverage, planned:** books whose GUTINDEX tags include the language (French 2,849, German 1,813, Italian 852, Dutch 660, Spanish 655, Latin 90).
  - Word initials with both hyphen conventions; B3 and B1 part 2.
- **Threshold:** 9.06.
- **Control:** held-out text of the language, keyed to books of that language (8 per language, not in the null sample).

| Language | 0% replaced | 10% replaced | Original English-table scan, same keys (z ≥ 7), 0% / 10% |
|---|---|---|---|
| Spanish | 20/20 | 19/20 | 20/20 / 20/20 |
| French | 20/20 | 20/20 | 20/20 / 20/20 |
| German | 20/20 | 20/20 | 20/20 / 19/20 |
| Italian | 20/20 | 20/20 | 20/20 / 20/20 |
| Dutch | 20/20 | 20/20 | 20/20 / 20/20 |
| Latin | 17/20 | 7/20 | 20/20 / 12/20 |

- **Result: no find** (finished 2026-12-05 11:46; `data/derived/corpus_passes2/triage_words.json`).
  - **Coverage:** 6,914 units tagged with one of the languages (French 2,854, German 1,826, Italian 852, Dutch 664, Spanish 655, Latin 91), each scored with its language's tables.
  - **Hits (z ≥ 9.06): 2,** both in #78608 *Elemente der Paläontologie*. Both are tagged artifacts: decode IoC 0.25–0.27 on runs of capitalized German nouns.
- **Status band (no find):** closed for Spanish, French, German, Italian and Dutch. Latin is too weak to decide on the new pass (0.35); the original English-table scan alone finds 12/20 of the same Latin keys (0.60).
- **Coverage already in hand:** the original English-table word scan, already run and triaged, has this power on the same books.

## H103: last letter and second letter of word n

- **Streams:**
  - `last`, `last_hs`: the last letter of each v3 word, hyphenated words joined or split;
  - `second`, `second_hs`: the second letter, with a one-letter word giving a unit without a letter (median 31 per 1,000 words).
- **Table:** English, 27 symbols. **Threshold:** 10.45. **Targets:** B3 and B1 part 2. **Coverage, planned:** all local copies plus the mirror copies.

| Stream | 0% replaced | 10% replaced | Median z at 0% / 10% | Original pass |
|---|---|---|---|---|
| second (both conventions) | 40/40 | 40/40 | 15.8 / 12.6 | 0/80 |
| last (both conventions) | 19/40 | 1/40 | 10.0 / 8.6 | 0/80 |

- **Result: no find.**
  - **Coverage:** 83,447 units (the 84,641 units listed under H108 (63,991 local books, 10,133 verified mirror copies, 94 sedthh fallbacks, 10,423 M8.7 period documents); units shorter than the targets are skipped).
  - **Hits (z ≥ 10.45): 2,312, all in non-Latin-script books** (excluded). The best English-stream and other-Latin z are 8.60 and 8.61.
- **Band (no find):**
  - second letter: closed (1.00);
  - last letter: too weak to decide (0.03 at 10%; 0.48 without errors).
- **Why the last letter is weak:** word-final letters are few and predictable, so noise decodes score well and the null tail is heavy. Raising its power needs a statistic that models the stream's own letter distribution; that is not done here.

## H104: counting backwards, W[s − n + 1]

- **Streams:** `rev`, `rev_hs` (the reversed word-initial streams). **Threshold:** 8.18.
- **Control:** 40/40 at 0% and 40/40 at 10% (median z 14.0 and 11.9). The original forward scan finds none of them (0/80).
- **Result: no find.**
  - **Coverage:** 83,447 units.
  - **Hits (z ≥ 8.18): 2,219.** 2,215 are in non-Latin-script books. The other 4 are tagged artifacts in #68403 *Im Herzen von Asien* and #61891 *Der Schwarzwald*: capitalized German nouns, decode IoC 0.24–0.37.
  - **Best English-stream z:** 7.10.
- **Band (no find):** closed.

## H105: initial of sentence, paragraph or line n

- **Streams:**
  - `sent`: sentences split by `reading_rules.sentences`, median 41 per 1,000 words;
  - `para`: paragraphs at blank lines, median 18 per 1,000 words;
  - `line`: lines with letters, only in verse-like books.
  - **Verse-like** means some window of 975 lines has ≥ 60% capitalized line starts and < 75% sorted initials, which excludes indexes. That is 5 of 30 sample books (poems, plays, a gazetteer list).
- **Threshold:** 8.69.
- **Hosts:** long books for sentences (177k–225k words); paragraph-rich books for paragraphs (3,738–6,236 paragraphs); 13 verse-like corpus texts for lines (Paradise Lost, Shakespeare, Burns, the Iliad, Dante and others).
- **Control (both targets pooled):**

| Stream | 0% | 10% | 0% + 2 unit slips | 10% + 2 slips |
|---|---|---|---|---|
| sentences | 13/20 | 9/20 | 5/20 | 0/20 |
| paragraphs | 16/20 | 13/20 | 3/20 | 5/20 |
| verse lines | 20/20 | 18/20 | 7/20 | 9/20 |

- **Slips** stand for the encoder and our splitter disagreeing about where a sentence or paragraph ends. Two such disagreements inside the span already cut detection to 0–45%.
- **Result: no find.**
  - **Coverage:** 59,717 units long enough for at least one sentence or paragraph test. Verse lines were scanned in the 13,516 units the detector calls verse-like.
  - **Hits (z ≥ 8.69): 124.**
    - 118 are in non-Latin-script books.
    - 5 are tagged artifacts: the "Mr. …" and "Q. … A. …" paragraph openings of hearing transcripts (#57111, #42766) and of *Pubs* (#45077).
    - 1 fails A2: #65005, an index of motor-car makers (line initials), A2 +1.27 / +1.71.
- **Band (no find):** sentences too weak to decide (0.45); paragraphs evidence against (0.65); verse lines closed (0.90), for line breaks as transcribed.

## H106: letter-count variants

- **Streams:** the letter scan's stream, plus counted units without a letter:
  - `c_sp`: spaces (each whitespace run);
  - `c_punct`: punctuation (each mark; `--` counts as one dash);
  - `c_digamp`: digits and `&`;
  - `c_ae1`: æ and œ as one letter;
  - `c_print`: every printed character;
  - `c_print_sp`: every printed character plus spaces.
  - The letters-only form of this builder equals `letter_scan.letter_stream` on 30 of 30 books.
  - A variant identical to the letter stream in a book (e.g. no æ) is skipped there, because the letter scan already covered it.
- **Threshold:** 8.30.
- **Control:** 60/60 at 0% and 60/60 at 10% (median z 15.7–18.6 at 0%). The original letter scan finds the space, punctuation and printed-character keys 0/80 times. It finds the digit and æ keys often (33/40), because few spans contain either.
- **Result: no find** (finished 2026-12-05 11:40; `data/derived/corpus_passes2/triage_h106.json`).
  - **Coverage:** the same 84,641 units as H108, all 6 variants × B3 and B1 part 2. A variant identical to the plain letter stream in a book is skipped there, because the letter scan already covered it.
  - **Hits (z ≥ 8.30): 2,135.**
    - 1,945 are in non-Latin-script books (excluded) and 6 are tagged artifacts.
    - 47 fail A4: the decode is more than 30% units without a letter, i.e. the span is a table of numerals or punctuation.
    - The other 137 hits, in 25 books, went to A2. Every one of those books is a numeric table: square roots and constants to millions of digits, prime and Fibonacci lists, census and price-index tables. Under the digit and punctuation variants, the short English prefaces between digit blocks stand out against a book-wide baseline.
    - **All 137 fail A2:** the best weaker direction is +1.48 against the required 3.0.
- **Band: no find, so** closed.

## H107: apostrophe forms as two words; headings and notes skipped

- **Streams:**
  - `apos`: every apostrophe between letters splits the word, possessives too; median +5.9 words per 1,000.
  - `contr`: contractions and elisions only (n't, 'll, 're, 've, 'm, 's and 'd after pronouns, o'er, e'er, ne'er, th', o', 'tis, 'twas …); median +1.3 per 1,000.
  - `nohead`: bracketed notes, note anchors and heading blocks removed; median −4.7 per 1,000. Heading blocks are blocks of ≤ 3 lines and ≤ 15 words that are all capitals, start with CHAPTER, BOOK, PART …, or are a bare numeral.
  - Each with hyphens joined (`…`) or split (`…_hs`).
- **Threshold:** 8.21.
- **Control:** 60/60 at 0% and 60/60 at 10%.
  - With 2 slips, which model the detector disagreeing with the encoder: 60/120 overall; `apos` 23/40, `contr` 15/40, `nohead` 22/40.
  - The original scan finds the planted keys 14–100% of the time, depending on how many changes fall in the span (apos 14/40, contr 28/40, nohead 33/40).
- **Result: no find.**
  - **Coverage:** 82,978 units. A variant identical to `w` or `wh` in a book was skipped (128,196 book × test cells), because the original scan already covered it.
  - **Hits (z ≥ 8.21): 1,672.** 1,670 are in non-Latin-script books; 2 are tagged artifacts (#68403).
  - **Best English-stream z:** 6.78.
- **Band (no find):** closed for keys counted exactly as the rule says; too weak to decide when the encoder's notion of a heading or contraction differs from ours by 2 or more units in the span.

## H108: B3 in segments with different keys

- **Segment family:**
  - prefixes B3[:k] and suffixes B3[k:] for k = 618·j/12, j = 2…10 (103, 154, 206, 258, 309, 360, 412, 464, 515), which includes the halves and thirds;
  - plus the middle third B3[206:412];
  - 19 segments × 2 hyphen conventions.
  - A change point is found by whichever prefix or suffix scores.
- **Multiplicity:** the threshold, 8.23, covers all 38 segment tests over every book and start.
- **Power by segment length** (10 trials each, both conventions):

| Segment | Numbers | 0% | 10% | Median z at 10% |
|---|---|---|---|---|
| B3[:103] | 103 | 7/10 | 0/10 | 7.3 |
| B3[:154] | 154 | 10/10 | 7/10 | 8.4 |
| B3[:206] | 206 | 10/10 | 8/10 | 9.1 |
| B3[206:412] | 206 | 10/10 | 7/10 | 9.0 |
| B3[:309] | 309 | 10/10 | 10/10 | 9.2 |
| B3[309:] | 309 | 10/10 | 10/10 | 10.2 |
| B3[:412] | 412 | 10/10 | 10/10 | 10.8 |

- **Two keys** (B3 split at a random change point k* in 150–468, each part keyed in a different book; 20 trials, half at 10%): key A is found 0.85 of the time, key B 0.95, both 0.85.
- **Result: no find** (finished 2026-12-05 09:45; `data/derived/corpus_passes2/triage_h108.json`).
  - **Coverage:** 84,641 units, all 19 segments × 2 hyphen conventions. That is 63,991 local books, 10,133 verified mirror copies, 94 sedthh fallbacks and 10,423 period-corpus documents (M8.7: Evans-TCP, ECCO-TCP, Wright, Internet Archive).
  - **Hits (z ≥ 8.23): 22,684 in 619 units.**
    - 22,661 are in non-Latin-script books, whose letters fold to "x". They are excluded, as in M8.2: every one is the same per-book baseline artifact, with z up to 417.
    - The other 23 are tagged artifacts in other Latin-alphabet books.
    - No hit in an English-stream book. None reached A2.
- **Band: no find, so**
  - closed for halves and for two-key B3s with the change point anywhere in 150–468;
  - evidence against for thirds (0.70–0.80);
  - too weak to decide for segments of about 100 numbers.

## H109: whole B1 and B1 ≤ 1312 with hyphenated words as two

- **Stream:** `wh`. **Targets:** B1 (520 numbers, max 2,906) and B1 with numbers ≤ 1312. **Threshold:** 7.54.
- **Control:** 20/20 at 0% and 20/20 at 10% (median z 15.9 / 12.9). The original scan with hyphens joined finds these keys 7/40 times, so the original was mostly blind here.
- **Result: no find.**
  - **Coverage:** 83,076 units, B1 and B1 ≤ 1312 with hyphens split.
  - **Hits (z ≥ 7.54): 1,120.**
    - 1,114 are in non-Latin-script books.
    - 5 are tagged artifacts: #78608, #59765 (the Czech school reader's vowel table), and #52230 (the manuscript catalog, "iiii…").
    - 1 fails A2: #58160 *Allen's West London Street Directory*, A2 −1.63 / +0.79.
  - **Best English-stream z:** 7.14.
- **Band (no find):** closed.

## H232 b: relative addressing in unknown books

- **Rule:** position_i = start + Σ_{j ≤ i} n_j (`rel_next`), or + Σ (n_j − 1) (`rel_incl`, the current word counted as 1), wrapping round within the book.
  - B3's numbers sum to 95,368 and B1 part 2's to 89,511, so most books are walked more than once.
  - Every word is a start.
- **Error model.** An error is a step that lands on an arbitrary word. The walk goes on from there, because the numbers written record the encoder's actual walk.
- **Implementation.** This is this workstream's own wrap-round kernel (`cp2_gpu`, `slide_tab_wrap`), not `gpu_pass.Pass(addressing="relative")`. That API uses offsets cumsum(c) − 1 with no wrap-round, so it covers only books at least as long as the walk: B3 spans 95,368 words and B1 part 2 89,511, so about a quarter of books qualify (184 of 741 in one manu shard).
- **Coverage.** With wrap-round every book of ≥ 1,000 words is covered. The strict no-wrap reading is the subset of books at least as long as the walk; its count is reported with the result. Both `rel_next` and `rel_incl` are run, each with both hyphen conventions.
- **Threshold:** 8.55.
- **Planted control, own to this pass:** the message is keyed by walking the host with B3- or B1 part 2-like steps, wrapping round. 40/40 found at 0% and 40/40 at 10% (median z 21.9 / 17.5). The hosts had 64k–225k words, so the control covers both the wrapping and the non-wrapping cases.
- **Result: no find.**
  - **Coverage:** 83,425 units with wrap-round. The strict no-wrap subset, books at least as long as the walk, is 14,888 units for B3 and 16,883 for B1 part 2.
  - **Hits (z ≥ 8.55): 1,429, all in non-Latin-script books.**
  - **Best English-stream and other-Latin z:** 6.81 and 6.95.
- **Band (no find):** closed.

## GPU phase (running)

- **Backend.**
  - `results/gpu_backend.md` reports the parity gate passed. I plug in through `beale/cp2_gpu.py`, built on `gpu_scan`'s `Flat`, the 8.4 M-position batch cap, the watchdog retry and the 2²⁴ fixed point.
  - `gpu_pass.run_pass` was not used. It writes under `data/derived/gpu_backend/passes/`, which this workstream may not write to. It also supports neither 27-symbol tables nor wrap-round.
  - `cp2_gpu parity` (30 books; one test of every stream kind, the 27-symbol tables, wrap and the French table): **PASS**. The largest per-start difference from the CPU kernels is 3.9 × 10⁻⁹, with identical starts and z.
- **Throughput, measured 23:05.**
  - The GPU is shared with M8.15's annealing parity runs. `gpu_scan`'s own kernel gave 0.7 M starts/s, against 28.5 M on an idle GPU; this kernel gave 0.3–1.5 M.
  - On 120 books the word-level rows took 0.96 s per book to tokenize (CPU, `nice 10`) and 2.9 s per book to score.
  - At that rate the word stage takes about 2 days on 2 workers. At the idle-GPU rate it is CPU-bound, about 11 h.
- **Stages** (each resumable; `touch data/derived/corpus_passes2/STOP` stops every stage):
  1. the word-level rows (H104, H109, H232 b, H103, H107, H105, H102);
  2. worker 0, after the fetch ends: the H099/H100 rescans of the verified mirror copies;
  3. H108;
  4. H106.
- **Outputs:** `data/derived/corpus_passes2/run/results_<tag>_w<k>.jsonl` and `hits_<tag>_w<k>.jsonl`, `rescan/`, and logs `gpu_*.out` and `gpu_phase.log`.
- **Then triage** (`beale/cp2_triage.py`): tags → A4 → A2 for every untagged hit, plus slip refinement on separate English and other-Latin lists (K = 300). Refinement covers H104 and H107, the word-count streams where drift_refine's slip model and calibration apply.

## GPU correctness: completion token (2026-12-05)

- **The problem.** M8.15 found that on a shared GPU, macOS can abort a Metal call without raising an error, leaving wrong outputs or NaN. Such a call would most likely lower scores and hide a key.
- **The fix.**
  - At 02:3x the workers were stopped with the STOP file, which flushes the current batch.
  - `cp2_gpu`'s kernel now writes a per-call nonce from every thread. `gpu_scan._check_tok` raises if any thread lacks it, and `_watchdog_retry` repeats the call with a smaller batch.
- **Validation of the 12,096 books scored before the switch** (word-level rows, `results_words_w0/w1.jsonl`):
  1. **Value check.** No NaN, no mean or best outside (−12, −1), no sd ≤ 0, no negative z, no z > 30, in any test row.
  2. **Re-score** (`cp2_run.recheck_sample`, `data/derived/corpus_passes2/token_recheck.json`): 300 randomly chosen books were reloaded from the copy the run used and every test was re-scored with the tokened kernel. 10,641 test rows were compared on start (exact) and on z, best, mean and sd (within 10⁻⁶): **0 differences**.
  - Those rows are therefore kept, and the passes resumed from them on the tokened code (`beale/cp2_gpu_phase.sh` 0 and 1, from this session, run_in_background, outside the sandbox).
- **Hits so far (4), all tagged `likely_artifact` (decode IoC 0.49–0.98):**
  - H105 paragraph initials in #45077 *Pubs* and in #57111 *Warren Commission Hearings* (B3 and B1 part 2). These decode to strings like "mmmm…" from paragraphs that open with "Mr.".
  - H109 in #52230, the manuscript catalog already known from the main scan ("iiii…").

## Slip refinement (H104, H107)

- **What was refined:** the top 300 candidate starts (by z) per target (B3, B1 part 2), separately for English-stream and other-Latin books, on the word-count streams where drift_refine's slip model applies: rev, rev_hs, apos*, contr*, nohead*. Output: `data/derived/corpus_passes2/refine_h104_h107.json`.

  | List | Target | Best gain | Threshold (α = 0.01, K = 300) | Flagged |
  |---|---|---|---|---|
  | English | B3 | 1.36 | 2.50 | 0 |
  | English | B1 part 2 | 0.91 | 2.22 | 0 |
  | Other Latin | B3 | 1.90 | 2.50 | 0 |
  | Other Latin | B1 part 2 | 1.41 | 2.22 | 0 |

- **Not refined:** the 10,423 period documents. They are not reloadable by this module's book loader, and M8.7 refines its own corpora.

## Compute plan for the GPU phase

- **Runner:** `beale/cp2_run.py` scores every test over batches of books with `cp2_gpu.slide_table_batch`.
  - It is one Metal kernel for any table over 26 or 27 symbols, with wrap-round.
  - It uses `gpu_scan.Flat`, `chunk_by_size` and the 2²⁴ fixed point.
  - Parity against the CPU kernels: `cp2_gpu.py parity`, which runs outside the sandbox and has not been run yet.
- **Full-corpus starts:** about 7.5 × 10¹¹ over all rows. At the measured 2.85 × 10⁷ starts/s (B3 quad), that is about 4–5 GPU hours.
- **The bottleneck is CPU tokenization:** about 1.0–1.3 s per book for all variant streams, or about 25 CPU-hours for ~84k books. That suggests 3 shell-launched workers (`run_rows(worker=k, nworkers=3)`) once CPU frees.
  - Only `w` and `wh` exist in the M8.15 stream cache. Every other stream is built from text.
- **Smoke test:** the runner was smoke-tested on 3 books with shuffled targets (`data/derived/corpus_passes2/run_smoke/`).
  - **Disclosure:** in that test, H108's segments came from the unshuffled B3 (a module-level copy), so 3 books were scored on real B3 segments after the freeze. Max z 4.98. The bug is fixed.

## Reproduce

```bash
.venv/bin/python -I beale/cp2_fetch.py run          # resumable; touch data/raw/gutenberg_mirror/STOP
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/corpus_passes2.py validate
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/corpus_passes2.py calibrate null     # -> thresholds.json
.venv/bin/python -I beale/corpus_passes2.py thresholds freeze
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/corpus_passes2.py calibrate control --n-trials 10
# GPU phase (outside the command sandbox):
.venv/bin/python -I beale/cp2_gpu.py parity
.venv/bin/python -I beale/corpus_passes2.py run --backend gpu        # all rows; resumable; touch data/derived/corpus_passes2/STOP
.venv/bin/python -I beale/corpus_passes2.py rescan --backend gpu     # H099 / H100
.venv/bin/python -I beale/corpus_passes2.py report
```
