Status (2026-12-05, M8.13a side session): **closed on 2026-12-05: pre-registered outcome `too_few`.** All 13 public files are in. DECODE's 380 records are private to their uploaders, and no other public real cipher with B3's homophony and a known plaintext was found.

## Where it landed (2026-12-05)

- **Primary test (B3 at L = 300): too few.** Five real letter-level homophonic specimens are now scored: Copiale main, Copiale extra, Borg, Zodiac 408 and DECODE 1878, a Portuguese letter of 1649. None lies in B3's homophony band: their distinct ratios are 0.08–0.26 at L = 300, against B3's 0.543 (band 0.36–0.81). So N matched = 0, and no claim can be made.
- **Descriptively, every real encoder repeats pairs well above chance. None is a pair-avoider.**

  | Specimen | Class | Symbols | Z at 300 (ratio) | Z at 618 (ratio) |
  |---|---|---|---|---|
  | Copiale main | homophonic | 74,860 | +3.41 (0.26) | +9.86 (0.14) |
  | DECODE 1878, Portuguese letter of 1649 | homophonic, numeric | 2,274 | +4.79 (0.21) | +9.31 (0.12) |
  | Zodiac 408 | homophonic | 408 | +5.60 (0.18) | (too short) |
  | Borg | homophonic, near-simple | 115,264 | +6.90 (0.08) | +12.0 (0.04) |
  | Copiale extra | homophonic | 2,875 | +7.12 (0.23) | +15.97 (0.13) |
  | *DECODE 1879 (simple; not in the test)* | simple | 1,234 | +7.57 (0.06) | +13.45 (0.03) |
  | *Wilkinson (word code; not in the test)* | word code | 483 | +2.09 (0.52) | — |
  | **B3** | — | 618 | **−1.19 (0.54)** | **−1.06 (0.43)** |
  | B2 (genuine book cipher) | — | 763 | +2.40 (0.46) | +5.38 (0.28) |

  - 0 of 5 real homophonic specimens has Z ≤ 0. All 5 sit with B2 and the genuine simulators, not with B3.
  - **Zodiac 408's choice of homophones** neither avoids nor seeks pairs. Its letter-conditional Z is +0.59 (R1 62 against 59.0 ± 5.2 when each letter's homophones are shuffled among that letter's own positions).
  - The caveat is homophony. All five real specimens use far fewer distinct symbols per window than B3, and Z falls as homophony rises (§4, naive tables). So this shows only that no real encoder found so far avoids pairs. It cannot show that a real encoder with B3's number of homophones would not.
- **What would decide it:** DECODE's 380 numeric homophonic and nomenclator records with known plaintext. Large nomenclators are the likeliest to reach B3's band. An ordinary registered account cannot open them. DECODE serves every non-public file, and even the public Copiale document page, as "Insufficient permissions to see the full image". This is a permission level only DECODE's administrators can grant (contact decode@stp.lingfil.uu.se). Only five DECODE records with a transcription are fully public, and their usable files were already here (1878, 1879). Record 1564, a Dutch letter of 1674, is listed as public, but its files are refused too.
- **Course corrections** (Amendment 1, below §3, committed before scoring): the first parse of the real files was wrong for the DECODE letters, Z408 and Borg, and the Copiale "master" file is plaintext. The coordinator's 2026-12-04 descriptive numbers for Borg (2.9) and Copiale (13.2) were medians over all windows; they are replaced by the first-window values above. The 3 Copiale files that su.se refused to Python on 2026-12-04 were fetched with curl on 2026-12-05 under the same approval, with sizes matching the manifest.
- **Approvals.** 2026-12-04: the 13 public files. 2026-12-05: the 380-file DECODE manifest (`data/raw/genuine_benchmarks.decode_fetch_manifest.tsv`). That download did not happen: the account was refused. No further DECODE file was obtainable, and the 3 approved Copiale files were completed.

- **Other routes surveyed (2026-12-05; DECODE dropped).** The real limit is homophony, not access. B3 uses about 263 distinct numbers in 618, and a table cipher reaches that ratio only with about 250 or more homophones (§4). Typical real homophonic letters have far fewer: the three Vatican letters used in Aldarrab & May (EMNLP 2022) have 50–97 cipher elements in 675–1,050 tokens. They are DECODE-only in any case. So even full DECODE access would probably give few matched specimens; large nomenclators are the main hope. What was checked:
  - **DECODE's own description** (Megyesi et al., HistoCrypt 2019, §2 and §8): files an uploader marks private are open only to that uploader and the database owners; logged-in users see thumbnails only. An account is for contributors.
  - **Mary Stuart's letters to Castelnau, 1578–1584** (Lasry, Biermann & Tomokiyo, *Cryptologia* 2023): 57 letters, homophonic with nomenclature, about 190 symbols, plaintext known. This is the best-matched real candidate. No transcription release was found; the scans are at the BnF.
  - **The Great Cipher of Louis XIV** (587–711 numbers): no published transcription.
  - **Zodiac 340:** transposed, and only 63 symbols; not usable for pair statistics.
  - **HistCiph** (synthetic) and the joint transcription paper (Copiale only): no new real data.
  - So no public, machine-readable real cipher with B3's homophony and a known plaintext was found.

Earlier status (2026-12-04 22:25, coordinator): phase 2 partly run (2026-12-04 22:25, coordinator). The downloads were approved and fetched. 10 of the 13 public files arrived (logged in data/raw/genuine_benchmarks.fetched.tsv). The 3 Copiale master/extra transcriptions failed: su.se repeatedly closed the connection. Ingest and score ran. Pre-registered primary outcome (B3@300): **too_few**: no matched real numeric messages without the 405 DECODE records, which need a free account. Descriptive only, and not the pre-registered test: the two long real homophonic ciphers repeat pairs above shuffle (Borg median window Z 2.9, Copiale 13.2), while B3 scores −1.06.

# M8.13 (a) A real-world benchmark for the genuine side (ledger H229)

Code: `beale/genuine_benchmarks.py`. Numbers: `results/genuine_benchmarks.json` (`selftest`). Survey data: `data/derived/m8_13/decode_meta.json`. Manifest: `data/raw/genuine_benchmarks.planned_manifest.tsv`. **No cipher file has been downloaded**: only web pages, catalog pages, GitHub API metadata and HEAD requests were read.

## Bottom line

- **The step and drift half of B3's fingerprint cannot be benchmarked on real data.** No real letter-level book cipher with known plaintext, other than B2, was found. Real homophonic ciphers assign numbers to letters through a table, so their step sizes, serial correlation, coverage of 1–99 and digit crowding say nothing about a writer moving through a numbered text. Those statistics stay benchmarked on B2 and the simulators only.
- **The reuse half can be benchmarked, and it is the half that carries the fabrication case.** The pre-registered statistic is the *pair excess* Z: repeated consecutive pairs (R1) measured against shuffles of the same numbers. It needs no key and no plaintext, so it is computed identically for B3 and for every real cipher.
  - **B3: Z = −1.06** at its full length (R1 = 2 against 4.1 in shuffles), and −1.19 on its first 300 numbers.
  - **Genuine B2: Z = +5.4** (first 618 numbers; R1 = 30 against 12.0), and +2.4 at 300.
  - **B1 part 2 cannot be tested this way.** Its numbers are so rarely reused that a shuffle produces only 0.5 repeated pairs, so a deficit is unmeasurable (the fabrication model found the same: R1 does not discriminate for B1 part 2).
- **Every genuine encoder simulated so far gives a clearly positive Z, and none reaches B3.**

  | Encoder | Median Z at 618 | Share with Z ≤ B3's −1.06 |
  |---|---|---|
  | The four fitted genuine models (2,000 runs) | 7.0–8.3 | 0 |
  | Naive table ciphers, 26–263 homophones, random, rotating or B2-like choice (1,800 runs) | 1.8–11.8 | ≤ 1% in every setting |
  | The fitted fabricator F (500 runs) | 1.6 | 1.6% |

  So B3 sits below every genuine variant tried and in the bottom 2% even of the fabricator. The open question for H229 is whether **real** encoders, who sometimes followed rules such as "vary your homophones", reach Z ≤ −1. Only real messages can answer it.
- **What exists to answer it** (full table in §1):

  | Source | Messages ≥ 300 symbols, plaintext known | Public now? | Bytes (HEAD) |
  |---|---|---|---|
  | DECODE (Uppsala/DECRYPT) numeric ciphers, decrypted or partly decrypted, with a transcription | **407 records; 390 letter-level (347 homophonic, 43 nomenclators), 309 of them with ≥ 2 pages (likely ≥ 300 numbers)** | **No** for 405 (account needed); **yes** for 2 (Portuguese letters of 1649) | 15,149 for the 2 public; the rest unknown |
  | Copiale (3 documents) | 3 | yes | 366,594 |
  | Zodiac 408 | 1 (408 symbols, aligned with its plaintext) | yes | 11,656 |
  | Borg cipher | 1 (but only 34 symbols: near-simple substitution) | yes | 548,451 |
  | Wilkinson dictionary code | 1 word-code letter (483 groups; secondary class) | yes | 6,589 |
  | Arnold–André, Founders Online, Civil War | 0 (too short, or code numbers not printed) | — | — |

  The public files come to **948,439 bytes** (13 files). They give only 6 letter-level specimens: 3 Copiale documents, Z408, Borg and one DECODE letter. Several of these have far fewer distinct symbols than B3. **The benchmark stands or falls on DECODE**, whose 407 numeric records are visible as metadata but can be opened only with an account. Their plaintexts are mostly Italian (187), French (116) and Hungarian (77). The median date is 1705; only 29 date from after 1750, and 10 from after 1775 (Dutch nomenclators of 1785–1803).
- **The pre-registered rule works on controls.**
  - False claim rate: when the target is itself a simulated genuine message, the rule says "outside the genuine range" 0.2–0.25% of the time (α = 1%).
  - Power: if real encoders behave like the simulators, B3 is declared "outside" with 61% / 86% / 98% probability for 8 / 15 / 30 matched real specimens.
  - If real encoders instead behave like the fabricator, the usual outcome is "intermediate" (84–99%), because B3 is in the fabricator's low tail as well.
- **Decisions needed** (§6):
  1. run the public downloads (13 files, 948,439 bytes). They are approved (§6);
  2. get a free DECODE account. Without one there will be too few comparable specimens: the rule needs ≥ 8 matched specimens and has good power only from about 15.

## 1. What exists

| Candidate | What it is | Format and access | License or terms | Letter-level messages ≥ 300 symbols with known plaintext | Exact size |
|---|---|---|---|---|---|
| **DECODE** (de-crypt.org, Uppsala; Héder & Megyesi 2022) | 10,106 records; 3,692 are ciphers. Of those, 625 have a transcription document; 237 of these are decrypted and 233 partly decrypted. | Record pages are public. Files are served as `forbidden.png` without an account. 462 of the 467 record pages read say "Authentication required" and 4 say "Public"; 2 of the public ones are numeric (records 1878 and 1879), and their transcriptions answer HEAD with their real size. 3 record pages failed to load after retries. No robots.txt, no API, no bulk export. | No license stated for transcriptions. Many images may be published only with the holding library's permission (record notes). | Numeric ("Numerical" symbol set) and decrypted (219) or partly decrypted (188), with a transcription: **407**. Of these, 347 are homophonic substitutions, 43 nomenclators, 10 simple substitutions and 7 polyalphabetic. 320 have ≥ 2 manuscript pages; 309 of those are homophonic or nomenclator. A page of such a letter carries roughly 150–350 numbers. 1,455 pages in all. | public pair: 9,533 (1878, homophonic, 11 pp.) + 5,616 (1879, simple, 9 pp.); the rest unknown (account needed) |
| **Copiale** (Knight, Megyesi & Schaefer 2011; Stockholm University page) | German secret-society manuscript, about 75,000 symbols. Homophonic with about 90 symbols, plus a few logograms. Two related documents from Wolfenbüttel. | Plain-text transcriptions and decipherments | None stated | 3 documents (main ≈ 75,000; two of ≈ 3,000 each, estimated from file size) | 242,736 + 89,504 + 10,927 + 9,013 + 10,116 + 4,298 |
| **Zodiac 408** (1969; gist by K. Gorman) | 408 symbols, 54 homophones, English plaintext, aligned symbol by symbol | Python file of string constants. It is parsed with `ast` and never executed. | No license (gist). The cipher is a public record. | 1 | 11,656 |
| **Borg** (Vatican MSS Borg.lat.898; Aldarrab, Knight & Megyesi) | 17th c., Latin, about 150,000 symbols, 34 symbols | Plain-text transcription and corrected Latin | None stated | 1, but a near-simple substitution: expected outside the homophony band | 166,508 + 381,943 |
| **Wilkinson** (Chu, Valenti & Knight 2020; GitHub) | Dictionary and table code, Wilkinson–Spanish letters c. 1790–1810 | Held-out letter: ciphertext and plaintext | No license file | 1 **word-code** letter (483 code groups). Secondary class, never in the decision. | 4,067 + 2,522 |
| **Arnold–André** (1780; Clements Library) | Book code (page.line.word) on Blackstone or Bailey | Wikipedia reproduces the July 12 letter. Clements answers 403 to scripted requests. | — | 0: about 74 code groups | — |
| **Jefferson, Madison, Jay** (Entick dictionary codes; Founders Online) | Word codes | The editions print the decoded words, not the code numbers | — | 0 usable | — |
| **Z340, Mary Stuart letters** | Homophonic, solved | No machine-readable transcription with stated terms was located | — | not counted | — |
| **B2** (local) | Book cipher on the DoI | `data/ciphers.json` | — | 1 (already scored) | 0 to download |

Web searches for other real letter-level **book** ciphers with known plaintext (numbers that are word positions in a text) found none; the literature cites B2 as the example. As far as this survey reaches, that class is B2 alone.

## 2. Manifest

`data/raw/genuine_benchmarks.planned_manifest.tsv` has 421 rows. Columns: id, source, item, URL, filename, format, exact size, size source, class, parser, symbol set, plaintext, messages ≥ 300, estimated symbols, terms, recommendation and notes.

| Tag | Rows | Bytes |
|---|---|---|
| `fetch-1` (Copiale ×6, Z408, Wilkinson ×2, DECODE public 1878 and 1879) | 11 | 399,988 |
| `fetch-2` (Borg ×2) | 2 | 548,451 |
| `needs-account` (DECODE transcriptions, one per record; 9 of them partly decrypted with no decipherment document) | 405 | unknown |
| `skip` / `local` | 3 | 0 |

The fetch-1 and fetch-2 rows come to 948,439 bytes, from su.se, gist.githubusercontent.com, raw.githubusercontent.com and de-crypt.org. One file at a time, ≥ 1 s apart. After download, `ingest` turns each file into a specimen JSON in `data/derived/m8_13/specimens/` and writes a parse report. Each report is checked by eye before `score` runs: share of digit tokens, symbol count, and whether the cleartext was dropped.

## 3. The test (pre-registered 2026-12-04, before any real specimen was obtained)

The text is frozen in `PREREG` in the module (hash `ccb1e3c0bc513cfa`, stored with every run).

**Statistic.** The pair excess Z on the **first** window of length L of every sequence, with L = 618 (B3's length) and L = 300:
- R1 = the number of repeated consecutive pairs, as in `b3_fabrication_model.stat_vec`.
- Z = (R1 − mean over 2,000 shuffles of the window) / sd.
- A window whose shuffles average fewer than 1 repeated pair is uninformative and gives no value.

Using one window per sequence gives every value the same noise, whatever the message length. Medians over all windows are kept as a sensitivity check.

Why this statistic:
- Raw R1 depends on how many symbols a cipher has and how unevenly they are used.
- Z removes that: it measures only whether the same pairs recur in sequence beyond chance.
- A genuine encoder repeats plaintext bigrams, and a fabricator has none to repeat.
- It is computable without a key or plaintext, which B3 requires.

**Reference set.** Real specimens of the classes homophonic, nomenclator or book_letter, with plaintext known and an informative first window. Their distinct-symbol ratio in that window must lie within [2/3, 3/2] × the target's (B3: 0.426 at 618, 0.543 at 300). One value per specimen.

**Primary test.** B3 at L = 618 if there are ≥ 8 matched specimens, otherwise B3 at L = 300. One-sided:

| Outcome | Condition | Reading |
|---|---|---|
| **outside** | N ≥ 8, no matched specimen has Z ≤ Z_B3, and the t prediction-interval p < 0.01 | Real genuine encoders do not produce B3's pair deficit. R1 stays diagnostic; H229 is answered against "not diagnostic". |
| **within** | N ≥ 8 and ≥ 10% of matched specimens have Z ≤ Z_B3 | Real encoders do produce it. The fabrication case must drop R1 and the reuse argument built on it. |
| **intermediate** | otherwise, with N ≥ 8 | No claim. Report both p values. |
| **too few** | N < 8 | Descriptive only. |

**Secondary analyses** (reported, never decisive):
- B1 part 2 the same way (declared uninformative, see below).
- No homophony band.
- A homophony-adjusted regression of Z on log distinct ratio. It applies only with N ≥ 15 and B3's ratio inside the specimens' range.
- The simulators against reality: the real Z distribution against the fitted genuine models at matched L.
- The fabrication model's held-out reuse statistics as percentiles: top-10 share, singletons, maximum uses, reuse within 5, median reuse gap.
- For aligned specimens (Z408), a letter-conditional null: each letter's homophones shuffled among that letter's own positions. It shows whether the encoder's choice habits add or remove pairs.
- Value statistics only for positional (book_letter) specimens.

### Amendment 1 (2026-12-05): parsers only, committed before any Z on the corrected specimens

The pre-registration requires each parse report to be checked before `score`. On the real files, four reports failed:

| Specimen | What went wrong | Fix (`beale/genuine_benchmarks.py`) | Tokens after |
|---|---|---|---|
| DEC1878, DEC1879 | DECODE writes `161.8.24.[_]9.241`. The old parser kept whole dotted words as symbols (DEC1878: 166 "symbols"). | `parse_decode_v2`: splits on `.`, `_` and space. It takes the first reading of every `[a/b/…]` (48 in DEC1878) and keeps uncertain `[x]` readings. It strips marks (’ ‘ ' * ¬ ?) and drops `#` lines and tagged or untagged cleartext lines. Only digit tokens are kept. | DEC1878: 2,274 numbers, 82 distinct. DEC1879: 1,234 numbers, 24 distinct. |
| Z408 | The gist stores the cipher as a tuple. The old parser read the string `"ciphertext.txt"` (14 "symbols"). | `parse_z408_v2` reads tuple constants with `ast`; nothing is executed. | 408 symbols, 54 distinct, aligned with the 408-letter plaintext |
| BORG | The Borg transcription has one character per symbol. The old parser kept whole words. | `parse_borg` reads alphanumeric characters outside `[…]` cleartext, `<…>` tags and `#` lines. | 115,264 symbols, 55 distinct |
| COP_master | The su.se "master transcription" file is the decoded German text of the "Algebra" document, not cipher. | Excluded. | — |

Unchanged: the statistic, both windows, the shuffle count, the homophony band, N ≥ 8, α = 0.01, the 10% "within" share, the classes and the decision table. The specimen set is the one the rule selects from the approved manifest. DECODE's account-only records are still missing (§6).

## 4. Controls (`selftest`, 366 s, 1 process, 2 threads)

**Targets.**

| | L = 618 | L = 300 (first window) |
|---|---|---|
| B3 | Z −1.06 (R1 2; shuffles 4.14); distinct ratio 0.426 | Z −1.19 (R1 0; shuffles 1.32); 0.543. The second window is uninformative (shuffles 0.84; Z +0.17). |
| B2 (genuine) | **+5.38** (R1 30; shuffles 12.0); 0.278 | **+2.40** (R1 5; shuffles 1.81); 0.460 |
| B1 part 2, both boundaries | too short | uninformative (shuffles 0.54) |

B2 run through the specimen path gives the same values (+5.40, +2.48 with different shuffle seeds).

**Simulated sequences** (posterior-predictive sequences of the M8.5 cache, read only):

| Model | Z at 618: median [5%, 95%] | Share ≤ B3 | Z at 300: median | Share ≤ B3 at 300 |
|---|---|---|---|---|
| G_scan_E | 7.22 [3.40, 12.21] | 0 | 3.17 | 0 |
| G_scan_N | 7.99 [4.45, 13.40] | 0 | 3.74 | 0.002 |
| G_table_E | 7.01 [3.46, 11.66] | 0 | 2.31 | 0.002 |
| G_table_N | 8.26 [4.28, 13.12] | 0 | 2.78 | 0.004 |
| **F** (fabricator) | **1.59** [−0.56, 4.84] | **0.016** | 0.33 | 0.054 |

At B1 part 2's length, most simulated sequences are uninformative as well: only 32–190 of 500 have a usable window.

**Naive table ciphers** (`naive_table`): K homophones shared out by letter frequency, numbers assigned at random, English plaintext, 100 runs each.

| Homophones K | Distinct ratio at 618 | Median Z: random choice / rotating / B2-like skew | Share ≤ B3 (any choice) |
|---|---|---|---|
| 26 | 0.04 | 11.8 / 11.2 / 11.4 | 0 |
| 60 | 0.09 | 7.7 / 8.1 / 7.6 | 0 |
| 100 | 0.16 | 4.6 / 5.7 / 5.3 | 0 |
| 150 | 0.21–0.24 | 3.1 / 4.4 / 4.6 | ≤ 0.01 |
| 263 | 0.25–0.42 | 1.8 / 3.4 / 4.0 | ≤ 0.01 |

What the table shows:
- **Z falls as homophony rises, but stays positive.** Hence the homophony band: a 60-symbol table cipher clearing B3 would prove nothing.
- **Rotating through the homophones adds pairs rather than removing them.** The letter-conditional control confirms it: Z_cond is +1.39 for rotation, against −0.15 for random choice and −0.18 for skewed choice.
- So the obvious period rule does not produce B3's deficit. **Deliberate avoidance of repeated pairs would**; whether anyone practiced it is what real data can show.

**The decision rule on simulated reference sets** (2,000 draws each; target B3, L = 618):

| Matched specimens N | If reality is genuine-like (simulators): outside / intermediate | If reality is fabricator-like: within / intermediate / outside | Size (genuine target, genuine reference): outside |
|---|---|---|---|
| 8 | 0.61 / 0.39 | 0.12 / 0.84 / 0.041 | 0.0025 |
| 15 | 0.86 / 0.14 | 0.02 / 0.95 / 0.031 | 0.002 |
| 30 | 0.98 / 0.02 | 0.01 / 0.99 / 0.004 | 0.0025 |

How to read it:
- The false claim rate is well under α.
- "within" is hard to reach even under a fabricator-like reality, because B3 is in the bottom 2% of F too. It is a strong statement when it happens.
- "intermediate" means real encoders are pair-poor, but B3 is in their low tail.

**Parsers.** The DECODE (with `#` headers, `<NOTE>` and `<CLEARTEXT>` tags, and braces), Copiale, Z408 (ast only), Wilkinson, leading-zero and t-CDF unit tests all pass.

## 5. Caveats

- **Only the reuse side is benchmarked.** The step and drift evidence (rising runs never step ≤ 3, the habit change, the x10–x19 crowding) has no real comparator except B2.
- **The pair excess is one statistic,** chosen because R1 carries the fabrication case. The fabrication model's other reuse statistics are reported per specimen but cannot be normalized as cleanly: top-10 share and coverage depend on the table design.
- **The homophony band may leave few specimens.** Diplomatic tables of 1700 often have 50–150 numbers, giving distinct ratios of 0.08–0.25 at 618, below B3's band (0.28–0.64). Large nomenclators, whose word codes raise the ratio, are the likeliest matches. If fewer than 8 match, the result is "too few", and the homophony-adjusted regression is descriptive only.
- **Nomenclators mix letter and word codes.** Word codes repeat as pairs whenever a phrase repeats, which pushes Z up. They are in the primary class because they are genuine hand encodings, and they are also reported separately.
- **Transcription choices matter.** Dropped separators, cleartext passages and duplicated pages can all shift R1. Each parse report is checked before scoring.
- **DECODE's metadata is uneven:**
  - The "Decrypted" status means a solution exists, not that the plaintext file is attached.
  - The page count is a crude proxy for length.
  - The survey read only the 470 decrypted or partly decrypted records with a transcription. Records without a transcription document are outside the count, and so are the 3 whose pages would not load.
- **Period and place.** The DECODE material is mostly European diplomatic correspondence of about 1700. No American cipher of 1800–1885 with known plaintext and ≥ 300 symbols was found.

## 6. Decisions needed

**Phase 2 commands.** These are ready and tested on synthetic specimens; the B1 part 2 rows are reported as "uninformative":
- `.venv/bin/python -m beale.genuine_benchmarks fetch` downloads only the `fetch-1` and `fetch-2` rows:
  - one file at a time, ≥ 1.5 s apart, generic User-Agent;
  - into `data/raw/genuine_benchmarks/<source>/`;
  - sizes must match the manifest, and each sha256 is logged in `data/raw/genuine_benchmarks.fetched.tsv`;
  - account rows are never fetched.
- `.venv/bin/python -I beale/genuine_benchmarks.py ingest`, then the same with `score`. They run with an isolated interpreter, because the fetched files are untrusted.

The downloads were approved on 2026-12-04. The three commands below run them.


1. **Run the public downloads**: 13 files, 948,439 bytes (fetch-1: 399,988; fetch-2, Borg: 548,451). They allow the pipeline and the parse reports to be checked on real data. On their own they will almost certainly give "too few".
2. **DECODE.** The benchmark needs DECODE's numeric records, and their files need an account. The options:
   - (a) register a free account and fetch the listed transcriptions.
   - (b) ask the DECRYPT team for an export. This is outreach, which M8 excluded.
   - (c) close H229 as "too few real specimens", stating this report's simulator and naive-table results as the only benchmark.
3. **Optional:** count Copiale's three documents as three specimens, or the main manuscript alone. The pre-registration counts every document with its own transcription as a specimen.

## Sources

- DECODE: https://de-crypt.org/decrypt-web/RecordsList (record list and pages read 2026-12-04); Héder & Megyesi, "The DECODE Database of Historical Ciphers and Keys: Version 2", HistoCrypt 2022, pp. 111–114; Megyesi et al., Cryptologia 44(6), 2020.
- Copiale and Borg: Stockholm University project pages, https://www.su.se/english/research/research-catalogue/research-projects/d/decipherment-of-historical-manuscripts/the-copiale-cipher and …/the-borg-cipher.
- Zodiac 408: https://gist.github.com/kylebgorman/5d1ca713b7e288f89db8ef174347b7be (GitHub gist API, 2026-12-04).
- Wilkinson: Chu, Valenti & Knight, "Solving Historical Dictionary Codes with a Neural Language Model", arXiv:2010.04746 (EMNLP 2020); https://github.com/c2huc2hu/wilkinson (GitHub tree API).
- Arnold–André: https://en.wikipedia.org/wiki/Arnold_Cipher; Clements Library "Spy Letters of the American Revolution".
- Simulated comparators: `results/B3_fabrication_model.md`, `results/human_random.md` (posterior-predictive cache).
