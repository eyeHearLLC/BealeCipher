# Computational, statistical and data work on the Beale ciphers outside formal journals

Compiled 2026-12-04. Scope: code repositories, blog analyses, key-text searches, solver attempts, forum and dataset work on B1, B2 and B3. Formal journal papers appear only where a repository or blog depends on them. "Rigorous" here means the work has explicit nulls or controls: shuffles, simulations, a positive control on B2, or pre-registration. "Claim" means a result reported without such controls.

Conventions: B1 = 520 numbers (max 2906), B2 = 763 numbers, B3 = 618 numbers (max 975), unless a source says otherwise. "DoI" = Declaration of Independence. "Beale numbering" = the DoI numbering that decodes B2: hyphenated words count as two, the pamphlet's count slips are kept, and 811 → y, 1005 → x.

---

## 1. GitHub and similar repositories: what models, statistics and conclusions they report

### Takeaway
On 2026-12-04, GitHub search returned 53 repositories for "beale cipher", 35 for "beale ciphers" and 5 for "beale papers". Most are toy encoders or decoders, often written for coursework or Reddit's /r/dailyprogrammer challenge #274 (July 2016). About eight repositories, nearly all created in 2026 and most AI-assisted, hold substantial analysis. Only two use real controls. **holarchic/beale-ciphers** is a Bayesian hoax model fitted by simulation. **ashtonwallen/ciphers** is a pre-registered key search with shuffle nulls, a B2 positive control and injection tests. Every substantial repository concludes that B1 and B3 are not ordinary English book ciphers. They disagree on how strong the evidence is and on what mechanism produced them.

### Cited Findings

**Search census**
- The GitHub repository search API (queried 2026-12-04) returned 53 results for "beale cipher", 35 for "beale ciphers" and 5 for "beale papers". The list includes /r/dailyprogrammer #274 solutions from July 2016 (e.g. buiern/Challenge_274_Easy, Jakewinter03/BealeCipherResult, LoganCButler/Challenge_274_Gold-and-Treasure, sircinnamon/Beale) and many C or Java course projects named "Beale cipher" — [GitHub search API](https://api.github.com/search/repositories?q=beale+cipher)

**holarchic/beale-ciphers** (owner "david"; account created 2017-10-05; repo created 2026-02-25, last push 2026-11-08; status "Complete (February 2026)"; README says most of the analysis and code was produced by Claude Opus 4.6, with "david" guiding and reviewing) — [repo](https://github.com/holarchic/beale-ciphers); [owner](https://api.github.com/users/holarchic)
- **Model ("forward scan").** Seven ways of building a cipher are simulated. The two scanning methods work like this: invent a letter, "scan forward from where your finger is to the next word starting with it", write down that number, and with some reset probability jump back. One method scans gibberish; the other scans real English as a control. This is the "nearest-forward scan" model, though the README never uses that phrase. — [README](https://github.com/holarchic/beale-ciphers)
- **Fitted parameters.** B3 fits a reset probability of about 0.01 when restricted to DoI words 1–975 ("pages 1–3"). B1 fits about 0.65 on words 1–1300. — [README](https://github.com/holarchic/beale-ciphers)
- **Fit statistics.** Serial correlation: B2 0.04, B3 0.62, B1 0.25. Distinct ratio: B2 24% (23.6%), B3 43%, B1 57%. Model fit (z for serial correlation, distinct ratio): B3 0.3, 0.1; B1 0.3, 0.9. — [README](https://github.com/holarchic/beale-ciphers)
- **English control.** Likelihood ratio of gibberish over English: B1 7× (B2's plaintext as the English source) to 550× (the DoI's own text); B3 56× to 91×. For B1, English-scanning gives a 61% distinct ratio against B1's 57%. For B3, English matches only at reset rates of 0.003–0.005. — [README](https://github.com/holarchic/beale-ciphers)
- **Bayes factors (hoax over genuine).** B1 8–1,800 (midpoint 120); B3 150–5,400 (midpoint 890). Without the scan fit the midpoints fall to about 2 (B1) and 12 (B3). The README says the scan fit "carries most of the weight". — [README](https://github.com/holarchic/beale-ciphers)
- **Other statistics.**
  - Fatigue gradient, serial correlation by quarter: B3 0.08 / 0.57 / 0.46 / 0.69; B1 −0.07 / 0.26 / 0.31 / 0.36. Permutation p: B1 < 0.001, B3 < 0.0001, combined ≤ 4×10⁻⁸.
  - B2's distinct ratio sits 43σ below the 64% mean of random homophone re-encodings.
  - Mann-Whitney p = 0.78 (B1) and 0.20 (B3).
  - Jaccard z = −0.4 between B1 and B3 homophone choices.
  - Bigram scores of the DoI decode: B1 −3.37, B3 −3.33, uniform gibberish −3.68.
  - All three ciphers fail Benford (p < 0.001).
  - 11 of 15 tests survive Bonferroni correction.
  - "Junction-effect" residual z ≈ 4.
  - Fake-vote share from Monte Carlo classification: B1 about 71%, B3 about 35%.

  — [README](https://github.com/holarchic/beale-ciphers)
- **Gillogly strings.** The README explains them as the hoaxer "lapsing into the alphabet". The lapse rate (70%) was fitted so that runs of 17 or more appear about 11% of the time, and the strings carry no weight in the Bayes factor. — [README](https://github.com/holarchic/beale-ciphers)
- **Page census.** Counts of numbers in DoI word ranges 1–325 / 326–650 / 651–975 / 976–1300 / 1301–1311 / >1311: B1 384 / 70 / 46 / 9 / 0 / 11; B2 656 / 75 / 28 / 4 / 0 / 0; B3 560 / 34 / 24 / 0 / 0 / 0. B3's maximum (975 = 3×325) and B1's highest in-range number (1300 = 4×325) lead to a prediction of a 4-page octavo DoI. The README calls this post hoc and gives it no weight. — [README](https://github.com/holarchic/beale-ciphers)
- **Due-diligence phases.**
  - Phase 3: Gillogly-as-Vigenère and Pelling's multi-layer idea with 13 keys gave no English.
  - Phase 6: no single DoI edit improves all the Gillogly runs.
  - Phase 7: Latin, French and Spanish bigram scoring gave noise.
  - Phase 12: columnar transposition, all 157,248 Hill 2×2 matrices, autokey, Vigenère, Beaufort and IoC up to period 25 beat shuffled letters at p ≥ 0.17, while the same searches recover a key planted on B2.

  — [README](https://github.com/holarchic/beale-ciphers)
- **Data.** The cipher numbers are "exactly as published in the 1885 pamphlet. Source: FSU datasets / Cipher Foundation transcription, cross-verified". Lengths in code: B1 520 (max 2906), B2 763 (max 1005), B3 618 (max 975). — [beale.py](https://github.com/holarchic/beale-ciphers/blob/main/beale.py)
- **DoI.** A 1,311-word "Beale-variant" list with eight edits: 'a' inserted at word 155; 'a' removed before 'design'; the 10 words "he has refused for a long time after such dissolutions" removed; 'the' removed before 'consent'; 'his' removed before 'assent'; 'more'→'now' (about word 210); 'meantime' split; 'dangers'→'danger'. Decode overrides: 95→u, 811→y, 1005→x. — [beale_doi_wordlist.py](https://github.com/holarchic/beale-ciphers/blob/main/beale_doi_wordlist.py)
- **Printing prediction.** The DoI-printing note says the Beale DoI "uses 'inalienable'" and that any candidate printing must too. Its lead candidate is *The American's Guide* (Hogan & Thompson, 1838/1840), with about 325 words per page. — [doi_printing_research.md](https://github.com/holarchic/beale-ciphers/blob/main/doi_printing_research.md)

**ashtonwallen/ciphers, `beale/` folder** (repo created and pushed 2026-11-29; pre-registration dated 2026-11-05; "AI tools helped with the work"; MIT / CC BY 4.0) — [repo](https://github.com/ashtonwallen/ciphers); [beale README](https://github.com/ashtonwallen/ciphers/blob/main/beale/README.md)
- **Search.** A pre-registered key search with shuffle nulls, a B2 positive control and synthetic-key injection tests (details in section 2). — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md); [criteria.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/criteria.md)
- **Transcriptions.** Wikisource and two GitHub data files were reconciled against the 1885 scan.
  - B1: all three sources agree on every number.
  - B2 as printed has 762 numbers with two misprints, "108" for "10, 8" and "440" for "40".
  - B3 has two single-source variants (151 for 154, 73 for 63), both rejected on the scan.

  — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **Beale-numbering reconstruction.** A calibrated key of 1,312 words gets 759/763 B2 letters (details in section 5). — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **Profile statistics.** Compared with three simulated genuine-encoder models: uniform, re-use (rho = 0.75), and "matched" (re-use plus an early-word preference). Details in section 6. — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **Verdict.** No key found for B1 or B3. "The most economical explanation" is that B1 and B3 are not encryptions of English with a book key, and that at least part of B1 was produced by picking DoI words in alphabetical order. — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)

**batteryphil/Project-Beale** (created 2026-03-01, last push 2026-10-28; "Antigravity Project"; standard-library Python) — [repo](https://github.com/batteryphil/Project-Beale)
- **Lag-1 autocorrelation:** B2 +0.045, B3 +0.5985 (B3 lag-2 +0.427). Mean consecutive step: B3 89.02, B2 172.36. Excess kurtosis: B2 2.50, B3 10.09. Distinct ratio: B2 23.6%, B3 42.3%. — [README](https://github.com/batteryphil/Project-Beale)
- **Permutation tests** (1,000 resamples): B1 p < 0.001, B3 p < 0.001, B2 p = 0.096. — [README](https://github.com/batteryphil/Project-Beale)
- **Single-process test.** A sequential-scan Markov model was tried over 19 values of p in [0.05, 0.95]. No single p satisfies the confidence intervals of B1, B2 and B3 together, so the "single-process hypothesis" is rejected. — [README](https://github.com/batteryphil/Project-Beale)
- **ΔAIC per observation:** B2 0.6231, B3 1.3161. — [README](https://github.com/batteryphil/Project-Beale)
- **Key screening.** 12 candidate texts from 1776–1830 were tried against B1 (Federalist, Common Sense, Notes on the State of Virginia, Washington, Patrick Henry, Webster's speller, an 1830 American Almanac, Morse's geography, Constitution) with negative results. — [README](https://github.com/batteryphil/Project-Beale)
- **Data flaw.** Its table gives B3 as **605 numbers**, against 618 everywhere else. — [README](https://github.com/batteryphil/Project-Beale)

**myhsieh1002/beale-cipher-analysis** (created 2026-05-21, last push 2026-07-04; MATLAB; code archive for Hsieh 2026, *Cryptologia* 50(5), doi:10.1080/01611194.2026.2698071; Zenodo doi:10.5281/zenodo.21193924) — [repo](https://github.com/myhsieh1002/beale-cipher-analysis)
- **Decision rule.** Bigram ≥ −3.0 AND z ≥ +5 against 200 random integer sequences indexed into the same key. — [README](https://github.com/myhsieh1002/beale-cipher-analysis)
- **Bigram results.** B2 with the DoI scores −2.82. B1's best is −3.55 (Caesar plus k=4 transposition). B3's best is −3.46 (DoI plus transposition k=9). Hoax posterior: B1 about 99%, B3 about 88–92%. — [README](https://github.com/myhsieh1002/beale-cipher-analysis)
- **Keys tried.** Gutenberg #1, #5, #13, #147, #1404, #10, #100, #13341 (Watts), Wirt's *Patrick Henry* (DocSouth) and the pamphlet itself, plus 26 Caesar shifts, 33 Vigenère keywords, transposition with periods 2–25 and all 157,248 Hill 2×2 matrices. — [README](https://github.com/myhsieh1002/beale-cipher-analysis)
- **Adversarial review.** A "4-agent adversarial review" caught a uniform-null bug in Phase 4. The README says Pelling's double-encipherment hypothesis survives only in exotic forms (Hill 3×3, irregular transposition). — [README](https://github.com/myhsieh1002/beale-cipher-analysis)
- **Transcription.** Taken from the Wikisource "compiled view". — [README](https://github.com/myhsieh1002/beale-cipher-analysis)

**SimonAsic/is-the-beale-treasure-real** (created 2026-05-29) — [repo](https://github.com/SimonAsic/is-the-beale-treasure-real)
- **Hyphens.** Says the key "gotcha" for B2 is splitting hyphenated words ("self-evident" → two). — [README](https://github.com/SimonAsic/is-the-beale-treasure-real)
- **Ascending-pair test** (100,000–200,000 random orderings of each cipher's own decoded letters):
  - B1: 44 a→b ascending pairs (p < 1e-5), longest alphabetical run 6 (p ≈ 1e-5).
  - B2 (control): 40 pairs (p = 0.20), run 3.
  - B3: 16 pairs (p = 0.94), run 3.

  Concludes B1 "most likely encodes no plaintext" and B3 is "undetermined". — [README](https://github.com/SimonAsic/is-the-beale-treasure-real)
- **"Forensics".** Mean gap between consecutive numbers: B1 273.8, B2 172.6, B3 89.9. Number-reuse rate: B1 43%, B2 76%, B3 57%. Share of picks in the first 200 words: B1 59%, B2 75%, B3 74%. — [README](https://github.com/SimonAsic/is-the-beale-treasure-real)
- **Data.** Wikisource transcription; DoI from the National Archives transcript. The B2 decode it prints ("iharedeposcted…") is the modern-numbering decode, not Beale's. — [README](https://github.com/SimonAsic/is-the-beale-treasure-real)

**aramisbb-blip/beale-papers-forensic-audit** (Aramis Batista; created and pushed 2026-12-02; Zenodo doi:10.5281/zenodo.24737168; preprint manuscript aimed at *Cryptologia*) — [repo](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
- **Typesetting-error claim.** Says "5 typesetting errors unique to Ward's 1885 print (+1 at #155, duplicate (480), −1 at 250/640/680) simultaneously repair 4 alphabetical runs in CIPHER_1 (including the 17-char ABCDEFGHIIJKLMMNO run)". No run of ≥ 17 appeared in 0 of 50,000 Monte Carlo permutations (p < 0.00002). — [README](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
- **Pagination-cutoff claim.** Says Ward's word markers stop after "(816)". 92.1% of B1 and 96.9% of B3 numbers are ≤ 816. Same-page persistence z: B1 +3.34, B3 +12.58, B2 +1.39. — [README](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
- **Singletons and scan cycles.**
  - B1: singletons 32.6%, IC 0.00323, Pearson r = +0.962 with raw DoI initial-letter frequencies.
  - B3: 61.3% ascending steps (Z = +9.68) across "31 page scans", with 10 of 22 peaks bouncing off words 307–328 (p = 8.66e-8).

  — [README](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
- **Scale and speculative claims.** More than 50.4 billion GPU configurations were run. The repo also makes GIS and surveying claims: B1 numbers read as distances in surveying poles, converging on a hollow in Bedford County at p < 1e-9. A Burrows's Delta stylometry ties the Beale letters to Ward. Its data file gives B2 as **761** numbers and the Ward DoI as 1,312 words. — [README](https://github.com/aramisbb-blip/beale-papers-forensic-audit)

**tweak36/beale-cipher-1-analysis** (William Duckworth; original PDF Feb 2025; README expanded to June 2026) — [repo](https://github.com/tweak36/beale-cipher-1-analysis)
- **Pattern.** B1's digits are concatenated (1,336 characters) and cut into 2-digit pairs. Two triplets read as a coordinate, 37°12'21"N 79°23'16"W, inside Bedford County. — [README](https://github.com/tweak36/beale-cipher-1-analysis)
- **Self-applied null.** The two specific triplets never co-occur in 100,000 random strings. But 28–55% of random strings contain *some* Bedford coordinate pair, or 3–11% once a column-alignment filter is applied. That puts the finding at roughly 1 in 9 to 1 in 30, so the README itself makes no claim of a solution. — [README](https://github.com/tweak36/beale-cipher-1-analysis)

**consigcody94/beale-cipher-analysis** (created 2026-01-10, last push 2026-01-22) — [repo](https://github.com/consigcody94/beale-cipher-analysis)
- Claims to have "definitively proven" a Masonic allegory: "62+ Masonic sacred numbers", "30+ Masonic anagrams", coordinates forming a square and compasses. It reports 41 documents tested (1.5M+ words, including Webb's *Freemason's Monitor* 1808 and *Ahiman Rezon*) with GPU acceleration. No null model is reported for the numerology. It cites Wassmer's 2024 ePrint as "proof of forgery". — [README](https://github.com/consigcody94/beale-cipher-analysis)

**Minor or toy repositories** (no substantive B1/B3 results)
- s-kro/Beale (Perl, 2023–2024). Its stated goal was to loop through "everything substantial written before about 1840" against B1/B3 with a dictionary check. Only DoI results were posted, using the Wikipedia corrections for B2. It says B1 is "obviously also from the DoI because of the many resultant non-random alphabetical sequences". — [repo](https://github.com/s-kro/Beale)
- danderson100/Beale-Cipher-Analyzer (Java, 2020): a tool for testing texts against the three ciphers. — [repo](https://github.com/danderson100/Beale-Cipher-Analyzer)
- 0x1F346/BealeCryptanalysis (Java, 2018): notes and ideas only. — [repo](https://github.com/0x1F346/BealeCryptanalysis)
- vigilancetech-com/bealecipher: a CSV frequency-map starter. — [repo](https://github.com/vigilancetech-com/bealecipher)
- Bearcountry19/Project-Beale (2026-06-28): a 131-byte placeholder README. — [repo](https://github.com/Bearcountry19/Project-Beale)
- jcrawford888/mbc: a "Modernized Beale Cipher" encryption scheme, not analysis. — [GitHub search API](https://api.github.com/search/repositories?q=beale+ciphers)

### Inferences
- **Rigor ranking.** ashtonwallen is the most rigorous: pre-registered, a B2 positive control, shuffle nulls, injection-measured power, and tokenization variants. holarchic and batteryphil are simulation-based with explicit nulls, but rest on modeling assumptions. myhsieh1002 has nulls but a tiny key set. SimonAsic and tweak36 have small but honest nulls. aramisbb mixes controlled tests with post-hoc geographic claims. consigcody94 is numerology without nulls.
- **holarchic's code contradicts its printing note.** The note says the Beale DoI read "inalienable". But the wordlist forces word 95 → "u", which is only needed because Beale's key read "unalienable" (see section 5).
- **holarchic's citations look unreliable** (inference; the README appears AI-written). It cites Gillogly (1980) as "Breaking the Beale Cipher: Not Yet", *Cryptologia* 4(3), and Wase as a 2013 *Cryptologia* 37(3) paper. [Pelling](https://ciphermysteries.com/2018/11/15/refining-beale-cipher-b1s-cipher-table) and [Wikipedia](https://en.wikipedia.org/wiki/Beale_ciphers) give Gillogly as "The Beale Cipher: A Dissenting Opinion", *Cryptologia*, April 1980. Wikipedia gives Wase as HistoCrypt 2020, "The Role of Base 10 in the Beale Papers". I did not verify a 2013 Wase *Cryptologia* paper.
- **Comparison with this project's holarchic finding.** I found no published critique of holarchic's forward-scan mechanism. Two pieces of prior work bear on it indirectly:
  - batteryphil finds no single scan parameter fits all three ciphers.
  - ashtonwallen finds the genuine B2 itself at the 99.5–99.8th percentile for increasing pairs against simulated genuine encoders. That weakens holarchic's premise that a genuine encoder working from memory shows no scan signature. holarchic measures B2's serial correlation at only 0.04, a different statistic, so this is tension rather than contradiction.

  The project's 6–79σ mechanism-test failure appears to be new.

### Gaps
- I audited holarchic's phase 4 tokenizer and sweep loop only. The phase 8–11 simulation code (how the scan is implemented, the reset model, the English-control windows) was not checked against the README.
- ashtonwallen's `data/transcriptions.md` fetched as 14 bytes (probably a pointer or missing file), so its image-crop details were not read.
- aramisbb's manuscript (`paper_cryptologia/MANUSCRIPT_CRYPTOLOGIA_EN.md`) and the evidence behind the "(816) marker cutoff" claim were not read.
- GitHub code search across all repositories (as opposed to repository search) was not run, because the API rate limit was hit.

---

## 2. Key-text searches for B1 and B3: corpora, offsets, word counting, miscount handling, results

### Takeaway
Two large, documented searches exist, both from 2026. **holarchic** searched 8,594 Gutenberg texts as word keys and 9,428 as letter-index keys. **ashtonwallen** searched 7,391 pre-1885 texts with 8 tokenizations, offsets from −50 to +2000, shuffle nulls and a B2 control. Both found nothing. Only ashtonwallen varies hyphen and apostrophe handling (including typographic ’) and measures how much it loses when the key has Beale-style numbering slips: 100% detection for cleanly numbered keys, only 19% (B1-like) to 56% (B3-like) with two slips. holarchic's sweep fixes the start at word 1, joins hyphenated words and recognizes only ASCII apostrophes, which is exactly the configuration that misses a Beale-numbered key. Other searches are small, hand-picked lists of 7–54 texts.

### Cited Findings

**holarchic phases 4–5** — [README](https://github.com/holarchic/beale-ciphers); [phase4_corpus.py](https://github.com/holarchic/beale-ciphers/blob/main/phase4_corpus.py); [beale.py](https://github.com/holarchic/beale-ciphers/blob/main/beale.py)
- **Corpus.** 8,594 Project Gutenberg texts as word-level keys (sweep over Gutenberg IDs 1–10,000) and 9,428 as letter-index keys. Bigram scoring was also run in Latin, French and Spanish. Result: "Zero hits". — [README](https://github.com/holarchic/beale-ciphers)
- **Tokenization.** `text_to_words()` replaces em and en dashes with spaces, then extracts tokens with `re.findall(r"[a-zA-Z][a-zA-Z'\-]*", text)`. The docstring says it "preserves hyphenated words as single tokens. Matches the Beale convention". The pattern keeps only ASCII apostrophes inside words. — [beale.py](https://github.com/holarchic/beale-ciphers/blob/main/beale.py)
- **Start word.** In `--sweep` mode, each text is scored with `score_key_text(words, …)` on the whole word list after the Gutenberg header is stripped, so word 1 is fixed. The curated-list mode scores 2,000-word segments at a step of 500 words. — [phase4_corpus.py](https://github.com/holarchic/beale-ciphers/blob/main/phase4_corpus.py)
- **Filters and scoring.** Texts are filtered for "English prose" (25% marker-word threshold) and minimum length. A text is printed as a candidate if the B1 or B3 bigram score exceeds −3.1. No shuffle null or B2 positive control on Gutenberg texts is described for this search. — [phase4_corpus.py](https://github.com/holarchic/beale-ciphers/blob/main/phase4_corpus.py)
- **Weight in the Bayes factor.** The README assigns the empty search a likelihood ratio of only 1.1–3.3, because "A Lynchburg almanac, newspaper or private letter wouldn't be on Gutenberg". — [README](https://github.com/holarchic/beale-ciphers)

**ashtonwallen/ciphers `beale`** (pre-registered 2026-11-05; published 2026-11-29) — [criteria.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/criteria.md); [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md); [text.py](https://github.com/ashtonwallen/ciphers/blob/main/beale/src/beale/text.py)
- **Corpus.** 7,391 usable texts:
  - 6,971 Project Gutenberg English texts in which every listed person died by 1885;
  - 80 whitelisted anonymous texts (KJV whole and as 66 books, Apocrypha, Magna Carta, Virginia charters, *Morals and Dogma*, almanacs);
  - 340 non-Gutenberg documents (Avalon Project, 17th century to 1884) plus the 1885 pamphlet's DoI.

  Downloaded from the University of Waterloo Gutenberg mirror (about 1.3 GB compressed). — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **Word counting.** 8 tokenizations: hyphenated words as one or two words × contractions as one or two words × numerals counted or not. Dashes (`--`, em dash) always separate words. The apostrophe set includes typographic ’ and ‘ (`APOS = "'’‘"`). Letter taken from the first letter (main search) and the last letter (secondary). — [criteria.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/criteria.md); [text.py](https://github.com/ashtonwallen/ciphers/blob/main/beale/src/beale/text.py)
- **Offsets.** A sliding start: cipher number n maps to word n + o for every o from −50 to +2000. A "chapter scan" covers ±50 words around up to 200 headings per text. The DoI is also numbered in reverse. — [criteria.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/criteria.md)
- **Scoring and threshold.** Mean English quadgram log-probability, as a z-score against 4 shuffled copies of the cipher at the same offset. T is the best z over offsets. The threshold τ is set for a 1% family-wise error rate from the pooled shuffled draws. — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **B1 result.** 6,967 texts, 234,531 units, 233,626,802 decryptions. Best T = 9.95 against τ = 11.68, lower than the best T in 3 of the 4 complete shuffled-cipher searches. — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **B3 result.** 7,221 texts, 239,802 units, 239,983,667 decryptions. Best T = 11.75 (Disraeli's *Lothair*, a letter-poor decryption) against τ = 12.91. — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **B2 control.** All 11 units above τ = 15.95 are copies of the DoI. The pamphlet's own DoI ranks first (T = 25.1, offset 0). The modern DoI is "found at once under the 'hyphens split' variant", but is "much weaker" under hyphens joined, "because one early numbering difference shifts all later words". — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **Miscount handling and power.** Detection power on synthetic keys built like Beale's: 100% for cleanly numbered B1-like and B3-like keys. With two numbering slips, only 19% (B1-like) and 56% (B3-like). A secondary, non-pre-registered run that keeps only offsets with ≥ 90% known letters raised this to 55% and 81% and still found nothing. Its only above-threshold units (B3: *Mysteries of Bee-keeping Explained*) failed confirmation against 200 fresh shuffles (z 0.9–2.4) and fell in tables of contents. — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **Slip-tolerant search tried and rejected.** Amendment A1 tested offsets that change at up to 30 blocks or 2 slip points. With the shuffles given the same freedom, the null median rose from 3.5 to 6.4, and power on slip-damaged keys *fell* from 42% to 19% (B1-like) and from 74% to 18% (B3-like). The rigid statistic was kept. — [criteria.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/criteria.md)
- **The DoI as B1's key.** The DoI is too short for B1 under any numbering (max 2906). For B3 it gives T ≤ 5.1 at every offset, forwards and reversed. — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)

**Smaller searches**
- myhsieh1002: 10 keys (DoI, Constitution, Articles, *Common Sense*, Federalist, KJV, Shakespeare, Watts, Wirt's *Patrick Henry*, the pamphlet) plus composite ciphers. Gutenberg front and back matter stripped by hand (a fixed start). Null of 200 random sequences. Result negative. — [README](https://github.com/myhsieh1002/beale-cipher-analysis)
- batteryphil: 12 texts from 1776–1830 against B1, scored by IoC and n-grams; negative. — [README](https://github.com/batteryphil/Project-Beale)
- consigcody94: 41 documents (1.5M+ words), GPU; "unsolvable as traditional book ciphers". — [README](https://github.com/consigcody94/beale-cipher-analysis)
- aramisbb: 54 key texts (43 curated corpora); "Multi-rule & sliding-window sweeps (>1.34M evaluations)"; negative. — [README](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
- TheDecipherist (2026-02-09): a few founding documents with word counts (DoI 1,322; Virginia Declaration of Rights 902; Constitution 4,431; Bill of Rights about 450; Articles about 3,000), plus Monroe Doctrine, Federalist No. 1 and others. Reported as "gibberish, too short, or inconclusive". — [thedecipherist.com](https://thedecipherist.com/articles/beale_ciphers)
- Wikipedia: "many attempts" used historical texts (Magna Carta, Bible books, U.S. Constitution, Virginia Royal Charter), with no specific computational study cited. — [Wikipedia](https://en.wikipedia.org/wiki/Beale_ciphers)
- Carl Hammer (Sperry UNIVAC, around 1970): programs CRYPTA, CRYPTS and CRYPTT, plus simulations with rectangular and Poisson random numbers; no decode. Known only from a secondary summary. — [GSU student site](https://sites.gsu.edu/finalbealepapers/cryptanalysis)
- Richard Bean (HistoCrypt 2020) used Project Gutenberg with hexagram scoring to solve other book and transposition ciphers (Thouless 1948; Mahon & Gillogly). The landing page does not mention Beale. — [ep.liu.se](https://ep.liu.se/en/conference-article.aspx?series=ecp&issue=171&Article_No=5)

### Inferences
- **Word 1 fixed or sliding.** holarchic's sweep fixes word 1 after the Gutenberg header. Any key whose numbering starts after a title, preface or contents is missed, and the curated mode only allows starts at multiples of 500. ashtonwallen slides from −50 to +2000.
- **Hyphens and apostrophes** (inferred from the regex). holarchic counts "self-evident" as one word, the opposite of the convention B2 requires (section 5). It splits contractions written with typographic ’ but not those with ASCII '. Because the pattern allows repeated hyphens, ASCII "--" dashes inside words join both neighbors into one token. Under ashtonwallen's own control, a hyphen-joined DoI shifts every number after 79 by one and weakens B2's signal. So holarchic's "zero hits" does not cover keys numbered the way Beale numbered the DoI.
- **Beale's miscounting.** No search found handles it fully. ashtonwallen measures the loss (19% power on two-slip B1-like keys) and reports that a naive slip-tolerant search lowers power because the null inflates. That is direct prior evidence on the difficulty this project's "miscount-tolerant refinement" addresses. If the project recovers B2 from a plainly numbered DoI while keeping the null controlled, it goes beyond ashtonwallen's rejected approach.
- **Overlap with the project's tokenization finding.** ashtonwallen's search already includes "hyphens split + contractions split with ’" variants, so the project's finding that "a key numbered Beale's way, with hyphenated words as two, is invisible to the usual one-word count" is partly anticipated. It holds strongly for holarchic and most smaller searches, and for clean numbering it does not apply to ashtonwallen.

### Gaps
- I found no documented key search of Google Books, HathiTrust or historical newspapers (Chronicling America) against B1/B3.
- I found no search outside these repositories that reports corpus size, offset handling and tokenization together.
- holarchic's phase 5 letter-index search was not code-audited.
- The NSA FOIA Beale documents (media.defense.gov) describe historical key trials, but they are outside this "online independent" scope and were not read here.

---

## 3. Nick Pelling's Cipher Mysteries posts on Beale

### Takeaway
Pelling (ciphermysteries.com, 2008–2020, about 40 posts in the Beale category) is the main independent online analyst arguing that B1 is genuine. His main observations:
- B1 was built with (almost) the same DoI table as B2, following Hammer and Gillogly.
- Re-indexing B1 with the B2-corrected numbering turns Gillogly's "abfdefghiijklmmnohpp" into "abcdefghiijklmmnohpp" and cleans other runs (2013).
- Specific table and ciphertext slips can be proposed (2018).
- In the "jklm" run, each letter points to the first DoI word with that initial (2018).

He also published B2's homophone table (2018) and relayed Jarlve's and Oranchak's statistics in comments. His posts are observation-led and give few nulls. The strongest numbers come from commenters.

### Cited Findings

**2010-06-18, "The Beale Papers Paradox…"** (per the category-page summary): calculates chance runs of repeated letters in B1 using B2-codebook letter frequencies, and proposes the Gillogly string as a keystring for a substitution alphabet. — [post](https://ciphermysteries.com/2010/06/18/the-beale-papers-paradox); [category p.4](https://ciphermysteries.com/category/historical-ciphers/beale-ciphers/page/4)

**2010-06-22, "Jim Gillogly's Beale sequence revisited…"** — [post](https://ciphermysteries.com/2010/06/22/jim-gilloglys-beale-sequence-revisited)
- Decoding B1 with the B2 codebook gives ABFDEFGHIIJKLMMNOHPP. Pelling puts the chance of the middle part "DEFGHIIJKLMMNO" at about one in a million million.
- The two aberrant letters are offset errors:
  - B1 number 195 gives F, but word 194 gives the expected C (offset −1).
  - B1 number 301 gives H, but word 302 gives O (offset +1).
- He proposes that B1's transcription of the codebook differs from B2's: possibly one word lost between codes 147 and 195, two gained between 195 and 301, and one lost between 301 and 305, affecting up to 84 codes. He notes that B2's errors cluster near 10-character line boundaries (citing a University of North Dakota page).
- Commenter "H." (2024-05-28) says adding 1 to codes above 241 reproduces the Gillogly string, and adding 10 above 466 fixes most of B2.
- Commenter Stephen M. Matyas Jr. (2011-06-21) attributes the monotonic strings to double encipherment.

**2011-07-11, "Beale oops…"**: corrected initial-letter frequencies, each cipher decoded with a modified DoI. — [post](https://ciphermysteries.com/2011/07/11/beale-oops)
- DoI initials: T 19.16%, A 12.82%, O 10.92%, H 5.88%, I 5.11%.
- B1: T 18.27%, A 14.15%, O 9.23%, S 6.09%, C 5.50%; Q, V, X, Y, Z all 0.
- B2: E 13.50%, N 9.04%, T 9.04%, O 8.26%, I 7.21%.
- B3: T 21.68%, A 12.62%, O 8.25%, W 6.15%, E 5.99%.

The modification to the DoI is not specified.

**2011-10-21, "Brad Meltzer and the Beale Papers…"** (per the category summary): predicts the B1 key is near "THOMASJEFFERSONBEALE", and that B1 and B3 used a DoI with counting errors different from B2's. — [post](https://ciphermysteries.com/2011/10/21/brad-meltzer-and-the-beale-papers); [category p.3](https://ciphermysteries.com/category/historical-ciphers/beale-ciphers/page/3)

**2013-11-21, "Beale Ciphers / Gillogly Strings revisited…"** — [post](https://ciphermysteries.com/2013/11/21/beale-ciphers-gillogly-strings-revisited)
- Uses the index numbers needed to turn Ward's DoI into the B2 plaintext. B1 decoded with these gives four changed segments:

  | Ward's DoI numbering | B2-corrected numbering |
  |---|---|
  | aabbplaaabwctltfif | baabadaaabbcdeffif |
  | abfdefghiijklmmnohpp | abcdefghiijklmmnohpp |
  | ttttt | tjttt |
  | acbcddlbe | acbcddebe |

- Pelling says "abcdefghiijklmmno" is over a thousand times less probable than "defghiijklmmno", itself under one in 10¹².
- DoI initial-letter shares quoted: T 19.3%, A 13.5%, P 4.46%.

**2014-10-21, "The Beale Ciphers, a Third Way…"**: B1 and B3 statistics are "extremely similar", which Pelling takes as evidence of a genuine DoI-based system. He sees the Gillogly strings as keystrings "poking through" and says Gillogly was "just plain wrong". He proposes that the ciphers are genuine while the pamphlet is a fabricated wrapper. No numbers are given. — [post](https://ciphermysteries.com/2014/10/21/the-beale-ciphers-a-third-way)

**2018-09-23, "Introduction to Beale Cipher B2"** — [post](https://ciphermysteries.com/2018/09/23/introduction-to-beale-cipher-b2)
- Gives the full per-letter homophone table (B2 instances / homophones / DoI occurrences), e.g. a 43/15/166, e 103/14/37, n 69/8/19, t 69/17/252, v 18/1/2, x 4/1 (via 1005), y 9/1 (via 811).
- 811 = FUNDAMENTALLY for y; 1005 for x.
- v uses only #807 (18 times), although VALUABLE (#818) and VOICE (#1132) exist in his numbering.
- Proposes that the "genuine" DoI index stops around 1000.
- Says B2 is "solvable as a pure homophone cipher" by some automated solvers, but B1 and B3 are not.

**2018-11-15, "Refining Beale Cipher B1's cipher table…"** — [post](https://ciphermysteries.com/2018/11/15/refining-beale-cipher-b1s-cipher-table)
- Thesis: "B1 Used The Same Table". He places himself between Gillogly (hoax) and Hammer (same tables and method): B1 was enciphered differently but with the same tables.
- B1 through the corrected table gives "a a b a d a a a b b c d e f f i f", "a b b b c c c c d d e" and "a b c d e f g h i i j k l m m n o h p p".
- Proposed table slips: 370 (importance, i) → 360 (forbidden); 283 (colonies, c) → 284 (and); 301 (history, h) → 302 (of). Entries 59 and 568 are flagged as uncertain.
- His list of B2 copying errors: #223 (84→85), #531 (53→54), #571 (108→10,8), #590/591 (188→138), #666/667 (440→40), #701/702 (84→85), #722/723 (96→95).
- He expects 10–20 similar slips in B1, which with its high homophone ratio would put it beyond automated homophonic solvers.
- Concludes "There's just too much order" for a hoax.
- Comments:
  - **Jarlve (2018-11-17):** incremental-series significance B1 ≈ 4.61σ, B2 ≈ 2.72σ, B3 ≈ 9.86σ. The corrected strings use only 22–23 distinct letters, with χ² against English of 267.18 and 289.29.
  - **milongal:** suggests 568 → 567 ('a') and 59 → 595.
  - **Zackery Belanger (2021-04-17):** improbability of a specific sequence is not proof on its own.

**2018-11-18, "Usage patterns in the Beale Ciphers…"** — [post](https://ciphermysteries.com/2018/11/18/usage-patterns-in-the-beale-ciphers)
- Maps index usage for 1–1000. Numbers used by all three ciphers cluster at low indices. Otherwise he finds no systematic relationship between ciphers.
- Concludes B1 and B2 "were not generated by the same ciphering system", despite sharing tables.
- Increment runs:
  - B1: one 6-long increment run about 60% of the way through, plus some 5-long runs.
  - B2: one 6-long decrement run.
  - B3: two 7-long and two 6-long increment runs mid-text, then increment runs of 9, 9, 7, 6, 7, 9, 6 at the end.
- **David Oranchak (2018-11-19):** shuffle tests show a repeated length-18 increment pattern in B3 occurs about 1.5 times per shuffle, so it is not significant. Jarlve accepted this.

**2018-12-16, "More notes on the Beale Ciphers…"**: relays Matyas's DoI analysis and his reconstruction of how B2 was enciphered (section 5), and Simon Ayrinhac's diagram showing B3's high numbers concentrated in its second half. — [post](https://ciphermysteries.com/2018/12/16/more-notes-on-the-beale-ciphers)

**2018-12-22, "The Improbable World of Beale Cipher B1…"** — [post](https://ciphermysteries.com/2018/12/22/the-improbable-world-of-beale-cipher-b1)
- Using the "slightly adjusted DoI numbering used in the B2 ciphertext" (e.g. 195 → 194), the jklm run (B1 numbers 120, 305, 42, 58) points to the 0th homophone of each of j, k, l and m. The next m (461) is homophone 7 of 28.
- He argues the run "contains essentially zero information", a lemma that could rule out some classes of solution.
- He reports unsuccessful experiments using parts of the B2 codebook to cut B1's homophone count so that AZdecrypt-style cracking could work.
- Offers alternative readings: "keyword peeking" (the alphabet string marks a keyed alphabet), or the homophone index carrying the information.

**2020-12-30, "After Z340…"**: rates the odds of a B1/B3 solution in 2021 at 2/10, and judges B1 likely genuine. — [category p.1](https://ciphermysteries.com/category/historical-ciphers/beale-ciphers)

### Inferences
- **The cleaned Gillogly string predates this project.** Pelling already showed in 2013 that the string becomes "abcdefghiijklmmno(hpp)" once B1 is re-indexed with B2-corrected numbering, and in 2018 that several other near-alphabetical runs appear earlier in B1. That matches the project's "Gillogly string is a clean a→o" and its "B1's first ~206 numbers are alphabet walks".
- **What Pelling did not state.** I found no Pelling post saying that the *whole* prefix up to about position 206 is alphabet walks, or that B1 splits into two pieces near position 207. Those statements appear to be new.
- **Tie to B2's homophone table.** Pelling supports the project's claim at the level of "same table". His usage maps conclude B1 used the table "differently", and the jklm observation (first homophone each time) is a specific mechanism clue the project could test.
- **Weight of evidence.** His explanations favoring a genuine B1 (keystring, keyword peeking, double encipherment) are not backed by nulls. The quantitative evidence on his pages (Jarlve's σ values, Oranchak's shuffles) comes from commenters.

### Gaps
- The full 2010-06-18 "Paradox" post and the 2008-04-01 "solved (or not)?" post were read only through category-page summaries.
- The 2018-11-15 numbering is described only as "corrected"; Pelling publishes no explicit word list for it.
- Jarlve's method for the σ values (what was randomized, which run definition) is not given on the pages read.

---

## 4. Other analysts and tools: Oranchak / AZdecrypt, homophonic solvers, ML/LLM attempts, forums and datasets

### Takeaway
I found no published AZdecrypt or Zodiac-style homophonic-solver run on B1 or B3. Pelling reports that his attempts to make B1 AZdecrypt-tractable failed. Jarlve (AZdecrypt's author) and David Oranchak contributed significance and shuffle numbers only in Cipher Mysteries comments (2018). B2 is solvable by automated homophonic solvers, as Pelling notes. ML and LLM involvement is mostly as an authoring tool: holarchic (Claude Opus 4.6), ashtonwallen ("AI tools"), myhsieh1002 ("4-agent adversarial review"), and a 2025 treasure-forum thread with no result. No Beale datasets were found on Hugging Face or Kaggle. Reddit, Stack Exchange and Hacker News threads with real analysis were not found (Reddit's API was blocked).

### Cited Findings
- **AZdecrypt.** Pelling (2018-12-22) reports that experiments using parts of the B2 codebook to reduce B1's homophones for "AZdecrypt-style cracking" did not work. In 2018-11-15 he argues that B1's homophone proportion plus 10–20 expected slips put it beyond "even … the very capable AZdecrypt". — [Pelling 2018-12-22](https://ciphermysteries.com/2018/12/22/the-improbable-world-of-beale-cipher-b1); [Pelling 2018-11-15](https://ciphermysteries.com/2018/11/15/refining-beale-cipher-b1s-cipher-table)
- **Jarlve and Oranchak.** Jarlve's incremental-run significance (B1 4.61σ, B2 2.72σ, B3 9.86σ) and Oranchak's B3 18-gram shuffle test (about 1.5 occurrences per shuffle, not significant) are the only statistics I found from the Zodiac-solver community. Both appear in comments, 2018-11-17 to 11-20. — [Pelling 2018-11-18](https://ciphermysteries.com/2018/11/18/usage-patterns-in-the-beale-ciphers)
- **Oranchak.** Pelling invited Oranchak and Jarlve to estimate the probability of the jklm pattern; no answer appears on the page. — [Pelling 2018-12-22](https://ciphermysteries.com/2018/12/22/the-improbable-world-of-beale-cipher-b1)
- **Automated B2 decipherment.** A 2014 EMNLP paper on homophonic decipherment reports deciphering B2 and describes it as 762 symbols with 182 distinct cipher symbols. I have this only from a search snippet; it is a formal paper, listed for context. — [EMNLP 2014 PDF](https://mirror.aclweb.org/emnlp2014/papers/pdf/EMNLP2014184.pdf)
- **SimonAsic's homophonic solver.** Its Z408 work shows blind hill-climbing and annealing reaching only about 2–28% on a homophonic cipher without a crib. The author uses this to explain why blind solvers fail on heavily homophonic texts. It is not applied to B1. — [SimonAsic README](https://github.com/SimonAsic/is-the-beale-treasure-real)
- **ashtonwallen's Zodiac folder.** "Below about 200 letters in these tests, solvers ranked gibberish higher than the plaintext". This applies to Z13 and Z32, not Beale. — [ashtonwallen README](https://github.com/ashtonwallen/ciphers)
- **LLM forum thread.** A TreasureNet thread, "Using AI to solve the Beale ciphers" (started 2025-05-12 by "chalkoutline"), proposes AI clean-up of DoI text. It reports no decode. Juskevicius (2025-05-13) disputes chalkoutline's claim that "valuable" is word 818 in the pamphlet, saying it is 807. — [TreasureNet](https://www.treasurenet.com/threads/using-ai-to-solve-the-beale-ciphers.710513)
- **LLM-authored analyses.** holarchic states that Claude Opus 4.6 produced most of its analysis. myhsieh1002 used a "4-agent adversarial review (Text Hunter / Cipher Tester / Statistical Auditor / Skeptic)". ashtonwallen says "AI tools helped". — [holarchic](https://github.com/holarchic/beale-ciphers); [myhsieh1002](https://github.com/myhsieh1002/beale-cipher-analysis); [ashtonwallen](https://github.com/ashtonwallen/ciphers)
- **Datasets.** The Hugging Face API returned no datasets, models or Spaces for "beale" (queried 2026-12-04). A web search for Beale datasets on Kaggle or Hugging Face found none. — [HF API query](https://huggingface.co/api/datasets?search=beale)
- **Wassmer (IACR ePrint 2024/695, received 2024-05-06), "Beale Cipher 1 and Cipher 3: Numbers With No Messages".** The abstract describes non-statistical methods correlating cipher-number positions with word positions in the 1885 pamphlet's text. Its strongest evidence is a long, monotonically increasing Gillogly string in B1 decoded with the pamphlet's DoI. It concludes the ciphers are unintelligible, likely "part of a complex game" by the pamphlet's anonymous writer, and makes an authorship inference from the pamphlet's letters. — [ePrint 2024/695](https://eprint.iacr.org/2024/695)
- **TheDecipherist (2026-02-09).** A blog with its own counts of B1/B2/B3 statistics (section 6), a "letter-position" hypothesis for B3 that it says scores better than first letters (the scored text is not described), and an 1820 Bedford census check: 13 of 16 "unverified names" matched surnames, flagged as possibly coincidental. — [thedecipherist.com](https://thedecipherist.com/articles/beale_ciphers)
- **George Love (2006, guest essay on myoutbox.net).** Argues from DoI word counts that the pamphlet's author wrote B2 (section 5). — [archived page](https://web.archive.org/web/20060420134206/http://www.myoutbox.net/blove.htm)
- **Wikipedia on statistical work.** Cites Wase (HistoCrypt 2020) on last digits: in bases coprime to 10, the last digits of the unsolved ciphers are uniform while B2's are not; in base 10 alone, the unsolved ciphers are non-uniform (permutation Kolmogorov–Smirnov test). It also cites Hammer's UNIVAC finding that the unsolved ciphers lack random-number patterns. — [Wikipedia](https://en.wikipedia.org/wiki/Beale_ciphers)

### Inferences
- The specialized homophonic-solver community has not published a serious B1 attempt. Their consensus (Pelling relaying Jarlve) is that B1's homophone load plus slips defeats current solvers. So "AZdecrypt fails on B1" is folklore rather than a documented negative result.
- AI-assisted repositories from 2026 make up most of the recent computational output, and several carry AI-typical citation errors (holarchic). Their numbers should be re-derived rather than quoted.

### Gaps
- Reddit's search API was blocked from this environment, and web searches did not surface r/codes or r/cryptography threads with real analysis. Reddit remains unsurveyed apart from the 2016 /r/dailyprogrammer challenge, seen through GitHub repos.
- No crypto.stackexchange or Hacker News Beale threads with analysis were found.
- The Wassmer ePrint PDF returned HTTP 403 (a bot block). Its transcription, numbering and position correlations could not be checked.
- I found no stand-alone Beale analysis on Oranchak's zodiackillerciphers.com.
- Kaggle could not be searched directly.

---

## 5. Reconstructions of Beale's DoI numbering, and transcription variants

### Takeaway
Beale's DoI numbering has been reconstructed several times online, and the versions agree closely:
- hyphenated "self-evident" counts as two words;
- one word is added after 154 ("a new government");
- the pamphlet's labels show irregular intervals at 240–250 (11 words), a doubled (480) where 10 words are skipped, 630–640 (11 words) and 670–680 (11 words);
- "mean time" counts as two words (around 509–510 or 500–510);
- word 95 reads as "u" (Beale's key said "unalienable");
- 811 = fundamentally → y, and 1005 = have → x.

Stephen Matyas (book; summarized by Pelling 2018), Wikipedia, ashtonwallen (2026, 759/763 letters correct, from 97 printed checkpoints), holarchic (2026) and aramisbb (2026) all document this. George Love (2006) reads the same evidence in the opposite direction: B2 was written *from* the pamphlet's flawed counts. This project's conventions match the consensus point for point.

### Cited Findings
- **Wikipedia's five edits.**
  - +1 word after 154 and before 157 (the pamphlet's "a" before "new government").
  - −1 between 240 and 246 ("eleven words between 240 and 250").
  - −10 between 466 and 495 ("two labels for 480").
  - −1 between 630 and 654 (11 words between the 630 and 640 labels).
  - −1 between 677 and 819 (11 words between 670 and 680).
  - Other conventions: 78–79 "self-evident" = two words; 95 "inalienable" always read as u; 509–510 "mean time" = two words; 811 "fundamentally" = y; 1005 "have" = x.
  - B1-specific DoI differences: word 210 "now" for "more", extra words at 1058 and 1188, a word removed after 1125, and "fellow citizens" (919–920) hyphenated.
  - B2 transcription errors listed: 84→85, 53→54, 108→10,8, 440→40, 96→95, producing "consistcd", "rhousand", "itron", "uith", "thc", "varlt".

  — [Wikipedia](https://en.wikipedia.org/wiki/Beale_ciphers)
- **Matyas (via Pelling, 2018-12-16).**
  - Beale's DoI read "unalienable" (most pre-1823 printings do).
  - Word 154 is "institute a new government". "Mean time" is two words; the pamphlet prints "meantime", leaving nine words between 500 and 510.
  - Of 327 printed DoI versions Matyas knew (1776–1825), 26 are "entirely consistent with the cipher".
  - His reconstruction of the encipherer's work: the DoI copied onto worksheets in groups of ten, then a key table of 10 letters × 101 lines. Clerical errors: a word omitted after 241 and before 246; after 630 and before 654; after 677 and before 819. Ten words skipped right after 480 (a whole 10-letter line).
  - Matyas argues the pamphlet's misnumbered DoI is its author's "best attempt to simulate Beale's key".

  Sources cited: bealetreasurestory.com, ch. 6 of *Beale Treasure Story: The Hoax Theory Deflated*. — [Pelling 2018-12-16](https://ciphermysteries.com/2018/12/16/more-notes-on-the-beale-ciphers); [Matyas checklist PDF](http://www.usdeclarationofindependence.com/sitebuildercontent/sitebuilderfiles/Checklist.pdf)
- **ashtonwallen (2026), calibrated from the pamphlet's 97 "(N)" checkpoints.**

  | Key text and numbering | Letters correct (of 763) |
  |---|---|
  | Modern text (Gutenberg #1), mechanical count | 626 |
  | Pamphlet text, mechanical count | 604 |
  | Pamphlet text renumbered to its printed "(N)" | 738 |
  | Calibrated key (1,312 words) | 759 |

  - The four remaining misses, at cipher positions 223, 531, 702 and 723, are Beale's encoding slips ("consistcd", "rhousand", "thc", "varlt").
  - Required conventions: hyphenated words as two ("Without this, every number after 79 is off by one"). Five count slips, all visible in the checkpoints: the clause "He has refused for a long time after such dissolutions" is not counted ("(480)" printed twice); "a" before *design*, "the" before *consent* and "his" before *assent* are not counted; *meantime* counts as two. Word 95 must be "unalienable". 811 → y (its last letter), 1005 → x.
  - All 97 printed checkpoints are met after the edits.

  — [REPORT.md](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **holarchic (2026).** A 1,311-word list with the same omissions ("a" before design, the 10-word clause, "the" before consent, "his" before assent), "a" inserted at 155, "meantime" split, plus 'more'→'now' and 'dangers'→'danger'. Overrides 95→u, 811→y, 1005→x. — [beale_doi_wordlist.py](https://github.com/holarchic/beale-ciphers/blob/main/beale_doi_wordlist.py)
- **aramisbb (2026).** Five "typesetting miscounts unique to Ward's 1885 print": +1 at #155, duplicate (480), −1 at 250, 640 and 680. Ward DoI = 1,312 words. Claims markers stop after "(816)". — [README](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
- **George Love (2006).**
  - The pamphlet's DoI text matches the standard one except "inalienable", a spurious "a" at 155, and an omitted "of" late in the text.
  - The pamphlet's interlineated counts contain six errors: miscounts between 155 and 241 and all entries after 480.
  - At least 134 B2 code entries (19.9% of 763) "link to miscounts". He marks 1005 as "1005/994".
  - Conclusion: "No. 2 works if, and only if, the pamphlet Declaration word counts are used", so the pamphlet author wrote B2.
  - He quotes E.E. Remington: Beale's numbering has "gaps of 10 or 11, and even 68, words".

  — [Love 2006 (archived)](https://web.archive.org/web/20060420134206/http://www.myoutbox.net/blove.htm)
- **Pelling (2018-09-23):** 811 = FUNDAMENTALLY (y) and 1005 (x). In Pelling's own count, VALUABLE is #818, while B2 uses #807 for v. — [post](https://ciphermysteries.com/2018/09/23/introduction-to-beale-cipher-b2)
- **TreasureNet, 2025-05-13:** "valuable" is #807 in the 1885 pamphlet (Juskevicius). Another member's reprint differed, showing that reprints vary. — [TreasureNet](https://www.treasurenet.com/threads/using-ai-to-solve-the-beale-ciphers.710513)
- **GSU student site:** decodes "115, 73, 24, 818, 37, 52" → "I have", using a standard count (818) rather than Beale's 807. — [GSU](https://sites.gsu.edu/finalbealepapers/cryptanalysis)
- **Transcription variants across sources.**
  - B1: 520 numbers, max 2906, in every source checked.
  - B2: 763 numbers (holarchic, Wikipedia-derived lists), 762 as printed (ashtonwallen: "108" is "10, 8"), 761 (aramisbb).
  - B3: 618 numbers, max 975, except batteryphil (605). ashtonwallen rejects two single-source B3 variants (151 vs 154, 73 vs 63).
  - Pelling's B2 copying-error list adds #590/591 (188→138), which Wikipedia does not list.

  — [ashtonwallen REPORT](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md); [aramisbb](https://github.com/aramisbb-blip/beale-papers-forensic-audit); [batteryphil](https://github.com/batteryphil/Project-Beale); [Pelling 2018-11-15](https://ciphermysteries.com/2018/11/15/refining-beale-cipher-b1s-cipher-table)
- **Effect of the numbering on B1.** Under the calibrated numbering, B1 decodes to "abcdefghiijklmmnohpp". With the modern mechanical count it gives Gillogly's "abfdefghiijklmmnohpp". — [ashtonwallen REPORT](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md); [Pelling 2013](https://ciphermysteries.com/2013/11/21/beale-ciphers-gillogly-strings-revisited)

### Inferences
- **Agreement with this project.** The project's conventions (hyphenated words as two; irregular marker intervals at 240–250, 480, 500–510, 630–640 and 670–680; 811 → y; 1005 → x) match Wikipedia, Matyas, ashtonwallen and aramisbb. The 500–510 interval matches Matyas's "mean time" note (Wikipedia places it at 509–510). The 155 insertion appears in all of them. The project's B2 score of 759/763 equals ashtonwallen's independent figure exactly.
- **Who made the errors is disputed.** Matyas says the pamphlet's numbering was adapted to Beale's key. Love says B2 was built from the pamphlet's counts. aramisbb says the errors are "unique to Ward's 1885 print" and that they repair B1's runs, which would date B1's construction to Ward's printed DoI. This matters for whether B1's alphabet walks used B2's homophone table or the printed pamphlet.
- **"Unalienable" versus "inalienable".** The word 95 → u rule is a point of real confusion. holarchic's printing search requires "inalienable", yet its own decoder forces 95 → u. The evidence (ashtonwallen, Matyas) supports a key text reading "unalienable".

### Gaps
- Matyas's own reconstruction page (bealetreasurestory.com/id39.html) returned a TLS mismatch and then "Bad Gateway", and the Wayback Machine was blocked for the fetch tool, so his exact worksheet details are only second-hand via Pelling.
- Older web analyses cited by Love (E.E. Remington, "NJM", the "SMB" transcript, the University of North Dakota line-boundary page) were not retrieved.
- I found no online source that tabulates B1/B3 transcription variants edition by edition (1885 original against later reprints such as Viemeister's facsimile). ashtonwallen compared three modern sources against one scan only.

---

## 6. Statistical fingerprints reported online

### Takeaway
Independent sources agree on the core fingerprints:
- B3 has strong positive serial correlation (about 0.60–0.62) and many ascending runs, against near zero for B2.
- B1 is intermediate (about 0.25).
- Distinct ratios: B2 about 24%, B3 about 43%, B1 about 57%.
- Repeated consecutive number pairs are nearly absent in B1 (1) and B3 (2), against 39–47 in B2.
- Last-digit and Benford tests do not separate the ciphers once small-number concentration is controlled for.
- B3's high numbers drift toward its second half.
- B1's alphabetical runs are far outside chance only under the DoI decode.

No online source I found reports isomorph or cycle tests in the Zodiac sense. None explicitly reports a two-part split of B1 at about position 207.

### Cited Findings
- **Serial correlation / lag-1 autocorrelation.**
  - holarchic: B2 0.04, B1 0.25, B3 0.62, with B1 and B3 rising by quarter (fatigue gradient, permutation p ≤ 4×10⁻⁸ combined) — [holarchic](https://github.com/holarchic/beale-ciphers)
  - batteryphil: B2 +0.045, B3 +0.5985 (lag-2 +0.427) — [batteryphil](https://github.com/batteryphil/Project-Beale)
- **Distinct ratio.**
  - holarchic: B2 23.6%, B3 43%, B1 57% — [holarchic](https://github.com/holarchic/beale-ciphers)
  - ashtonwallen: B1 0.573, B3 0.426, B2 0.236; the share of distinct numbers used only once is B1 0.594, B3 0.471, B2 0.239 — [ashtonwallen](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
  - batteryphil: B3 42.3% — [batteryphil](https://github.com/batteryphil/Project-Beale)
  - SimonAsic, "number-reuse rate": B1 43%, B2 76%, B3 57% — [SimonAsic](https://github.com/SimonAsic/is-the-beale-treasure-real)
- **Repeated consecutive pairs.**
  - TheDecipherist: B2 47 repeated 2-grams and 3 repeated 3-grams; B1 1 and 0; B3 2 and 0 — [thedecipherist.com](https://thedecipherist.com/articles/beale_ciphers)
  - ashtonwallen, "number pairs that occur twice or more": B1 1, B3 2, B2 39. Triples: 0, 0, 3. B3's 2 sits at the 0.2th percentile of simulations matched to its own number distribution, which give about 13 — [ashtonwallen](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **Ascending runs and increasing pairs.**
  - ashtonwallen, increasing adjacent pairs: B1 0.561, B3 0.613, B2 0.529, all at the 99.5–100th percentile of genuine-encoder simulations. Runs of ≥ 5: B1 12, B3 32, B2 9 (matched simulations give about 3–4). Longest run: B1 7, B3 10, B2 6 — [ashtonwallen](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
  - TheDecipherist, ascending runs of 5+: B1 16, B2 11, B3 73. The definition differs, probably counting overlapping windows — [thedecipherist.com](https://thedecipherist.com/articles/beale_ciphers)
  - aramisbb: B3 61.3% ascending steps (Z = +9.68) — [aramisbb](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
  - Jarlve: incremental series B1 4.61σ, B2 2.72σ, B3 9.86σ — [Pelling 2018-11-15](https://ciphermysteries.com/2018/11/15/refining-beale-cipher-b1s-cipher-table)
  - Pelling's increment maps: B3 ends in increment runs of 9, 9, 7, 6, 7, 9, 6 — [Pelling 2018-11-18](https://ciphermysteries.com/2018/11/18/usage-patterns-in-the-beale-ciphers)
  - batteryphil, permutation p: B1 < 0.001, B3 < 0.001, B2 0.096 — [batteryphil](https://github.com/batteryphil/Project-Beale)
  - Mean step between consecutive numbers: B3 89.0 against B2 172.4 ([batteryphil](https://github.com/batteryphil/Project-Beale)). SimonAsic gives B1 273.8, B2 172.6, B3 89.9 ([SimonAsic](https://github.com/SimonAsic/is-the-beale-treasure-real))
- **"B3 drift" and position concentration.**
  - Simon Ayrinhac's diagram (Angelfire page 29) shows B3's high numbers concentrated in the second half — [Pelling 2018-12-16](https://ciphermysteries.com/2018/12/16/more-notes-on-the-beale-ciphers)
  - aramisbb: 96.9% of B3 and 92.1% of B1 numbers ≤ 816. Same-page persistence z: B3 +12.58, B1 +3.34, B2 +1.39. B3 peaks "bounce" off words 307–328 (10 of 22, p = 8.66e-8) — [aramisbb](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
  - holarchic's census: B3 has no numbers above 975; B1 has 11 above 1311 — [holarchic](https://github.com/holarchic/beale-ciphers)
  - Medians: B1 123, B3 94.5, B2 85 — [ashtonwallen](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
- **Last digit and Benford.**
  - ashtonwallen, last-digit χ² (9 df): B1 47.4, B3 38.1, B2 80.2. These are extreme only against a uniform model and are "explained by the concentration of small numbers, which also affects B2" — [ashtonwallen](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
  - holarchic: all three ciphers fail Benford (p < 0.001), and "Wase's last-digit signal holds for B3 and not B1" — [holarchic](https://github.com/holarchic/beale-ciphers)
  - Wase (HistoCrypt 2020), as summarized on Wikipedia: base-10-specific non-uniformity in the unsolved ciphers — [Wikipedia](https://en.wikipedia.org/wiki/Beale_ciphers)
- **Homophone reuse.**
  - B2 reuses 180 numbers across 763 positions, 43σ below random homophone re-encoding (64%). Every x is 1005 and every y is 811 (13 of 13). B1–B3 homophone-preference Jaccard z = −0.4 — [holarchic](https://github.com/holarchic/beale-ciphers)
  - Most-used number: B1 8, B3 13, B2 18 uses — [ashtonwallen](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
  - B1 singletons 32.6%, against 7.5–10.0% for simulated B2-style English; Pearson r = +0.962 between B1's decoded letter frequencies and raw DoI initials — [aramisbb](https://github.com/aramisbb-blip/beale-papers-forensic-audit)
  - B2 per-letter homophone table (e.g. t 17 homophones, e 14, a 15; v and x and y one each) — [Pelling 2018-09-23](https://ciphermysteries.com/2018/09/23/introduction-to-beale-cipher-b2)
- **Alphabetical (Gillogly) runs.** ashtonwallen's run statistics for B1 decoded with the DoI:

  | Numbering | Statistic | Run | Length | Shuffle result | iid union bound |
  |---|---|---|---|---|---|
  | Calibrated (Beale) | R0 | `abcdefghiijklmmno` | 17 | 0 of 100,000 (null mean 6.2, max 12) | 5.4e-8 |
  | Calibrated (Beale) | R1 | `abcdefghiijklmmnohpp` | 20 | 0 of 100,000 | — |
  | Modern mechanical | R0 | `defghiijklmmno` | 14 | — | — |
  | Modern mechanical | R1 | `abfdefghiijklmmno` | 17 | 2 of 100,000 | — |

  - With the calibrated key, B1 has 4 separate stretches of ≥ 10 letters with ≤ 1 descent (shuffle mean 0.46, p = 6.0e-4). Under the same test B3 and B2 are ordinary (B3 R1 = 9, p = 0.91).

  — [ashtonwallen](https://github.com/ashtonwallen/ciphers/blob/main/beale/results/REPORT.md)
  - SimonAsic: B1 has 44 ascending a→b letter transitions (p < 1e-5); B3 has 16 (p = 0.94) — [SimonAsic](https://github.com/SimonAsic/is-the-beale-treasure-real)
  - Pelling: "abcdefghiijklmmno" is under 10⁻¹² × 10⁻³ by his estimate; the jklm run points to the first homophone of each letter — [Pelling 2013](https://ciphermysteries.com/2013/11/21/beale-ciphers-gillogly-strings-revisited); [Pelling 2018-12-22](https://ciphermysteries.com/2018/12/22/the-improbable-world-of-beale-cipher-b1)
- **Two-part or position structure of B1.**
  - holarchic reports a rising serial correlation by quarter (Q1 −0.07 to Q4 0.36) and puts the Gillogly run at positions 187–203 — [holarchic](https://github.com/holarchic/beale-ciphers)
  - TheDecipherist puts the near-alphabetical run at positions 188–207 — [thedecipherist.com](https://thedecipherist.com/articles/beale_ciphers)
  - Pelling notes a 6-long increment run about 60% of the way through B1 — [Pelling 2018-11-18](https://ciphermysteries.com/2018/11/18/usage-patterns-in-the-beale-ciphers)
  - Commenter Heath Smith (2024-05-07) reports that adjusting B1 for B2's errors around character 313 gives "nhwtste" — [Pelling 2018-12-22](https://ciphermysteries.com/2018/12/22/the-improbable-world-of-beale-cipher-b1)
- **Isomorph or cycle tests.** The only items found are Oranchak's shuffle test on repeated increment patterns in B3 (not significant) and aramisbb's "31 eye-scan cycles" in B3. — [Pelling 2018-11-18](https://ciphermysteries.com/2018/11/18/usage-patterns-in-the-beale-ciphers); [aramisbb](https://github.com/aramisbb-blip/beale-papers-forensic-audit)

### Inferences
- **Repeated pairs.** The project's count (B3 2 repeated consecutive pairs against 47 for B2) matches TheDecipherist's 2026-02-09 figures exactly (47 against 2, B1 1). It agrees in direction with ashtonwallen (39 against 2 under a "distinct pairs occurring ≥ 2 times" definition), so this fingerprint has prior independent confirmation.
- **Increasing pairs are a weak hoax marker on their own.** ashtonwallen finds that even the genuine B2 sits at the top of simulated genuine encoders for increasing pairs. Serial correlation alone is therefore a weak discriminator. That supports the project's skepticism of holarchic, which treats any positive serial correlation as scanning by a hoaxer.
- **The ~207 boundary is plausibly new.** Prior work places the Gillogly run at about 187–207, and ashtonwallen finds four alphabet stretches under Beale numbering, but no source states that B1 is two pieces split at about position 207. A change in statistics at that point (alphabet walks before it, something else after) is not reported anywhere I found.

### Gaps
- Run definitions differ across sources (TheDecipherist's 73 against ashtonwallen's 32 ascending runs of ≥ 5 in B3), and TheDecipherist does not publish its code or definitions.
- Jarlve's σ computation is undocumented.
- No online source reports isomorph statistics in the Zodiac sense (pattern-word repeats) for B1 or B3.
- No source reports B1's statistics separately for positions before and after about 207.
