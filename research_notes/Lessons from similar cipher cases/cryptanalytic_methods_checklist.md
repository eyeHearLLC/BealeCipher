# Standard cryptanalytic methodology for an unknown cipher: a checklist and gap audit for the Beale numeric ciphers

Scope: classical diagnostic statistics, Friedman and Callimahos code and nomenclator procedures, modern cipher-type classifiers, procedures for numeric ciphertext of unknown type, null and no-message detection, and hypothesis-testing discipline. The last section is a ranked list of standard methods the project has **not yet** applied.

Project facts used here (B1: 520 numbers, 298 distinct, max 2906; B3: 618 numbers, 263 distinct, max 975) were read from `data/ciphers.json`. What the project has already done is taken from the task brief, the strategy note and `results/M7_report.md`.

Primary texts were read in full-text OCR from archive.org mirrors of the NSA releases, because nsa.gov returned HTTP 403 to automated fetches:
- Friedman, *Elements of Cryptanalysis* (Training Pamphlet No. 3): [archive.org 41760269079943](https://archive.org/details/41760269079943)
- Friedman and Callimahos, *Military Cryptanalytics* Part I: [archive.org 41748799078803](https://archive.org/details/41748799078803)
- Callimahos, *Military Cryptanalytics* Part III (1977): [archive.org nsamilitary-cryptalytics-pt-3-1977](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977)

---

## Q1. Which classical diagnostic statistics exist, what does each detect, and how should each be adapted to integer ciphertexts with 263–298 distinct symbols?

### Takeaway
The classical toolkit is the coincidence family plus repeat and contact analysis, all aimed at "reducing the text to monoalphabetic terms":
- coincidence family: IC/kappa/phi/chi, delta-bar (Sinkov), sigmage;
- repeat analysis: Kasiski;
- contact analysis: variety of contacts.

Callimahos frames it this way in MC III. With 263–298 symbols and only 520–618 tokens, alphabet-normalized forms (IC × c) are meaningless. Every statistic must be used in raw coincidence-count form and calibrated against simulated nulls from a matched encoder model. The project already does this for most of the family.

### Cited Findings
**Index of coincidence and kappa**
- IC (normalized) = c · Σᵢ nᵢ(nᵢ−1) / (N(N−1)), where c is the alphabet size (26 for English) — [Wikipedia: Index of coincidence](https://en.wikipedia.org/wiki/Index_of_coincidence).
- Unnormalized, it is Σ nᵢ(nᵢ−1)/(N(N−1)): κp ≈ 0.067 for English and κr = 1/26 ≈ 0.0385 for random — [Wikipedia: IC](https://en.wikipedia.org/wiki/Index_of_coincidence).
- Friedman's kappa between two aligned texts is c × (number of positions where aᵢ = bᵢ) / N. Same-language texts give more coincidences than texts in different languages or gibberish — [Wikipedia: IC](https://en.wikipedia.org/wiki/Index_of_coincidence).

**Delta-bar / Sinkov period statistic**
- Write the text in rows of width l and take the mean IC of the l columns. A value near the plaintext IC (≈1.73 normalized) suggests the right period; near 1.0 suggests the wrong one — [Wikipedia: IC](https://en.wikipedia.org/wiki/Index_of_coincidence).
- Pommerening's lecture notes define "Sinkov's statistic" as exactly this mean of the column coincidence indices — [Pommerening, Sinkov's test for the period](https://www.staff.uni-mainz.de/pommeren/Cryptology/Classic/3_Coincid/Phibar.html). (This page now returns 404; the definition comes from the search-index snippet.)

**Phi test and Kullback's chi**
- The φ-test is invariant under monoalphabetic substitution. For 26-letter texts the 5% decision threshold is quoted as 0.0585, with power only about 50% for English and about 75% for German — [Pommerening, Application of the Phi distribution](https://www.staff.uni-mainz.de/pommeren/Cryptology/Classic/3_Coincid/ApplPhi.html). (This page now returns 404, and the snippet did not give the text length.)
- Kullback's cross-product sum χ is also invariant under monoalphabetic substitution, and distinguishes English from German at the 5% level with power near 75% — [Pommerening, Kullback's cross-product sum](https://www.staff.uni-mainz.de/pommeren/Cryptology/Classic/3_Coincid/Chi.pdf).
- MC Part I uses the χ test operationally, to show two numeric messages share one system and matrix (likely isologs). In its example, observed χ = 206 against an expected 156 for a random match, and a message IC of 0.59 is "worse than random" — evidence of **deliberate variant selection to suppress repetition** — [MC Part I §61, archive.org](https://archive.org/details/41748799078803).

**Sigmage**
- Callimahos's worked example for doublets: expected doublets = 7.7; σ ≈ √7.7 = 2.8; excess = 15.0 − 7.7 = 7.3; sigmage = excess/σ ≈ 2.6, "enough to be interesting, but not enough to be exciting" — [MC Part III §77, archive.org](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- He also notes that the chance of a random tetragraph repeat in a 200-letter random text is about 43 in 1000 samples — [MC III §77](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).

**Contact (variety) analysis**
- Friedman lists vowel/consonant indicators:
  - high-frequency letters that do not readily contact each other;
  - high-frequency letters with a great variety of contact.
  - Source: [MC Part I, archive.org](https://archive.org/details/41748799078803).
- In biliteral ciphers, contact analysis splits the symbols into two families (row and column coordinates) that never pair within a family — [MC Part I, archive.org](https://archive.org/details/41748799078803).
- For numeric systems, row-coordinate digits "cannot contact any other digits in the same family" — [MC Part I](https://archive.org/details/41748799078803).

**Variant (homophone) matching by profile**
- If the encipherer uses a small matrix with variant row and column indicators, the interchangeable variants have similar "profiles" in the digraphic distribution, so rows (and columns) can be matched.
- The similarity is "especially pronounced when the encipherer uses a 'check-off' procedure", i.e. cycles through the variants so that all are used about equally.
- Matching is done numerically, with a goodness-of-match value (a χ-type cross product) for each trial pairing.
- Source: [MC Part I §59–60, archive.org](https://archive.org/details/41748799078803).

**Isologs and chaining**
- Given two isologs (same plaintext, different encipherment), one forms "chains" of equivalent variants. Start from aligned values (e.g. 82 and 30), find another occurrence of either value, and add the value aligned with it (41), and so on until all chains are complete — [MC Part I §61, archive.org](https://archive.org/details/41748799078803).
- Isologs are found by looking for messages of the same or nearly the same length sent close together, or relayed and re-encrypted — [MC III §76](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).

**Remainder test (unit size)**
- If the text is sent in 5-character groups with the last group padded by nulls, the distribution of group counts by remainder reveals the unit size:
  - dinomic text: 60% / 40% for remainders 0 / 1;
  - trinomic text: 40% / 20% / 40%;
  - each nontextual (indicator) group shifts the pattern cyclically;
  - pentanomic or irregular-length units make the test inconclusive.
  - Source: [MC III §76](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).

**ACA/BION-type summary statistics** (as implemented by NCID; definitions abridged from its Table 5). Source: [Leierzopf et al., HistoCrypt 2021](https://ecp.ep.liu.se/index.php/histocrypt/article/view/164).

| Statistic | Definition |
|---|---|
| IoC | Sum of the probabilities that two characters are identical |
| MIC | Maximum IoC over periods 1–15 (columns of every p-th character) |
| MKA | Maximum percentage of matches when the text is shifted against itself by p = 1–15 |
| DIC | Digraphic IC × 1000 |
| LR | Long-repeat statistic |
| ROD | Odd-spaced repeats / all repeats |
| NOMOR | Sum of distances of sorted frequencies from "normal order" / 1000 |
| SDD | Single-letter/digraph discrepancy |
| LDI | Mean English log-digraph score |
| RDI | Reverse log-digraph score |
| CDD | Max columnar SDD over periods 4–15 |
| BDI | Max bifid DIC over periods 3–15 |
| NIC | Nicodemus IC |
| PHIC | Phillips IC |
| SHAN | Shannon entropy |
| REP | Normalized counts of characters occurring exactly n times, 2 ≤ n ≤ 5 (from Nuhn & Knight) |
| Binary features | HAS 0, HAS #, HAS J, HAS X, HAS SP |

- Several of these are set to 0 "for ciphertexts that contain characters other than letters" (PTX, BDI, CDD, PHIC) — [Leierzopf et al. 2021](https://ecp.ep.liu.se/index.php/histocrypt/article/download/164/120).

**What the project already has**
- Serial correlation; distinct ratio; last digit; Benford-type tests.
- IoC on DoI-decoded letters.
- Repeated-bigram period (Zodiac-340 style), with the caveat "no power at this size".
- Homophone cycles; isomorphs.
- Repeated number pairs (B3: 2 against about 6.5 under drift-matched nulls and 47 in B2).
- Recency avoidance.
- Source: [project M7 report](../../results/M7_report.md).

### Inferences
**How to adapt each test to 263–298 symbols and N = 520–618**
- **IC / phi:** use the raw coincidence count φ_o = Σ nᵢ(nᵢ−1) and compare it with simulated nulls, not with κr = 1/c. The uniform expectation N(N−1)/c is about 1,450 pair-coincidences for B3 and about 906 for B1. It is useless as a baseline because the number distribution is steeply non-uniform (density gradient at low numbers, as the project found). Report a sigmage against an encoder-matched null. Already done in spirit.
- **Kappa at lag d (MKA / periodic kappa):** count exact number repeats at lag d for d = 1…50. This is the large-alphabet analogue of Kasiski and of the "distance between repeats" distribution. The project's reuse-gap and recency analyses cover it. A periodic excess at one lag would indicate a periodic homophone-selection rule.
- **Digraphic IC on numbers:** this is the repeated-pairs count, which the project has done.
- **Contact variety per number:** for each number, the count of distinct left and right neighbors divided by its frequency. Too sparse per symbol at these sizes, except for the top ~30 numbers. Useful mainly for null detection (Q5).
- **Profile matching of variants (MC I §59–60):** applicable to numbers that occur at least 4 times, using left and right neighbor profiles. With so few repeats it has low power, but it is exactly the test for "adjacent numbers are variants of one entry" in a one-part code (Q2).
- **Remainder test:** inapplicable, since there is no group transmission or padding. The digit-level analogue (IC of digits by position within 3-digit numbers) belongs to the fractionation tests.
- **NCID/ACA statistics:** mostly undefined or zeroed for non-letter text (see Q3).

### Gaps
- Sinkov's *Elementary Cryptanalysis* and Kullback's *Statistical Methods in Cryptanalysis* were not fetched. The exact φ variance formula and the threshold table by text length are not quoted here.
- The Pommerening course pages (uni-mainz.de) now return 404, so their φ and χ figures come from search-index snippets only.
- No source was found that gives standard thresholds for IC-type statistics on alphabets of more than 100 symbols. Simulation is the only defensible calibration.

---

## Q2. What do Friedman and Callimahos prescribe for analyzing an unknown code or nomenclator, and how would one test for a one-part (alphabetically numbered) code from ciphertext alone?

### Takeaway
Friedman's code procedure has three stages:
1. **Classification:** sort groups into numbers, words and phrases, spelling groups, punctuation, indicators and **nulls**, by their behavior.
2. **Identification:** assume values for groups and confirm them across all occurrences.
3. **Cumulative reconstruction.**

For one-part codes he adds a specific, quantitative shortcut. Once the lower and upper limits of the code groups are known, "block out" the number range into 26 sections in proportion to the frequency of each initial letter. Code numbers then map to approximate initial letters.

This is directly implementable on B1 part 2 and B3 as an interval-constrained (monotone) substitution solve. The project has not done it; it tested only codebook *frequency profiles* (M7 §18).

### Cited Findings
**Code systems and their types**
- A code system is "really only a specialized type of substitution cipher" whose units are of unequal length ("from single letters to entire sentences") — [Friedman, Elements of Cryptanalysis §84](https://archive.org/details/41760269079943).
- One-part ("alphabetical") versus two-part codes:
  - In a one-part code the plaintext progresses from A to Z alongside ascending code groups, so one book serves for both encoding and decoding.
  - Two-part codes are "randomized" and cost roughly three times as much to compile.
  - Source: [Elements of Cryptanalysis §89](https://archive.org/details/41760269079943).
- Factors in solving a code:
  - "A purely alphabetical, or one-part code, is much easier to solve than a two-part, or randomized code."
  - "A code of only two thousand groups is much easier to solve than one of fifty thousand."
  - Volume of traffic and collateral intelligence also matter.
  - Source: [Elements of Cryptanalysis §94](https://archive.org/details/41760269079943).

**Distinguishing code from cipher**
- Repetitions of code groups are rare within a message and involve whole groups. In ciphers, repetitions are many and of varying lengths. This "forms the principal method of distinguishing a cipher from a code message" — [Elements of Cryptanalysis §93](https://archive.org/details/41760269079943).

**Steps of code analysis**
- Analysis plus synthesis ("building up") leads to reconstruction of the code book. There are two routes: "Solution by detailed analysis, or 'First Principles'" and "Solution by comparison or analogy" — [Elements of Cryptanalysis §95](https://archive.org/details/41760269079943).
- Analysis rests on word and phrase frequencies and on set phrase forms. THE is the most frequent English word and is "most often preceded by a preposition such as IN, OF, or BY". Openings and closings are stereotyped — [Elements of Cryptanalysis §96](https://archive.org/details/41760269079943).
- **Classification:** code groups behave as (a) numbers, (b) words, phrases and sentences, (c) spelling groups (single letters or syllables), (d) punctuation, (e) auxiliary signals or indicators, or (f) "Nulls, or nonsignificant groups, inserted to throw the enemy solvers off the track". Classes are marked through the text with colored pencils — [Elements of Cryptanalysis §98](https://archive.org/details/41760269079943).
- **Identification:** assumed values are tested "throughout all the messages wherever the groups in question occur". Correct values propagate cumulatively — [Elements of Cryptanalysis §99](https://archive.org/details/41760269079943).

**The one-part "blocking out" method**
- Friedman writes that "once a few messages have been intercepted and the lower and upper limits of the code groups ascertained, the cryptanalyst may automatically block out sections of groups to correspond with the frequency of letters of the alphabet with regard to their use as the initial letters of words." The range "may thus be split up into 26 sections proportionate to the number of words with the initial letters A, B, C, and so on." Two-part codes cannot be blocked out this way — [Elements of Cryptanalysis §100](https://archive.org/details/41760269079943).
- In WWI, an enciphered German one-part code was usually solved within a few hours of receiving 3–4 messages under a new table. A two-part code took 10–20 days — [Elements of Cryptanalysis §100](https://archive.org/details/41760269079943).
- Friedman's later lectures say that solving one code group in a one-part code "quickly and rather easily leads to the determination of the meanings of other code groups above or below" it, i.e. interpolation — [Friedman Lectures on Cryptology (NSA)](https://www.nsa.gov/portals/75/documents/news-features/declassified-documents/friedman-documents/publications/ACC15281/41785109082412.pdf), quoted via search snippet.
- MC Part I's glossary lists "unenciphered one-part codes" among low-grade cryptosystems, alongside Playfair and single transposition. It also names "that a one-part code has been used" as a key-recovery milestone, comparable to finding the period — [MC Part I §18 and glossary](https://archive.org/details/41748799078803).

**Where the dedicated code-recovery text would have been**
- Military Cryptanalytics Part V was planned to cover "reconstruction of codes" and "solution of enciphered code systems" but was never completed — [Wikipedia: Military Cryptanalytics](https://en.wikipedia.org/wiki/Military_Cryptanalytics).
- MC Part I covers "cryptosystems employing syllabary squares and code charts" (§80) and multiliteral substitution with variants (Ch. VIII) — [MC Part I contents](https://archive.org/details/41748799078803).

**Nomenclators in the historical record**
- Before Rossignol's two-part design, nomenclators were one-list, with "codes in alphabetic or numerical order — an immense help for the cryptanalyst" (search snippet, cryptology history page cited in [Wikipedia: Codebook](https://en.wikipedia.org/wiki/Codebook)).
- Schmeh's terminology defines a one-part code as one "in which the plaintext units and the codegroups are sorted analogously" — [Schmeh, A terminology for codes and nomenclators](https://scienceblogs.de/klausis-krypto-kolumne/2018/07/09/a-terminology-for-codes-and-nomenclators).
- Lasry, Megyesi and Kopal solved many 16th–18th-century papal numeric nomenclator ciphers. Cryptologia 45(6):479–540, 2021 — [DOI 10.1080/01611194.2020.1755915](https://api.crossref.org/works/10.1080%2F01611194.2020.1755915). Their method details were not retrieved.
- Aldarrab and May treat unsegmented numeric homophonic and nomenclator ciphers from the Vatican archives:
  - segmentation into code units is "the first step";
  - error rates: about 2.5% on synthetic monoalphabetic text, 27% on average for real homophonic ciphers (14% on F283);
  - nulls can mark nomenclature boundaries.
  - Source: [Aldarrab & May 2022, arXiv:2205.12527](https://arxiv.org/abs/2205.12527).

**Project status**
- The project's whole-word codebook test compared B3 with word samples encoded with k random codes per word. Codebooks with few codes per word reuse their top numbers too much and repeat pairs; codebooks with many codes give too many distinct numbers and singletons. "No codebook model fits" — [project M7 §18](../../results/M7_report.md).
- That test assigned codes at random, i.e. as a two-part code. It did not test numerical order against alphabetical order.
- The M7 caveats state explicitly that "a nomenclator could escape" the book-cipher encoder models — [project M7 report](../../results/M7_report.md).

**Check run for this note: are B1's alphabetical runs numerically ordered?** (`data/ciphers.json`)
- B1 positions 187–203 (the 17-letter `abcdefghiijklmmno` run) are 147, 436, 195, 320, 37, 122, 113, 6, 140, 8, 120, 305, 42, 58, 461, 44, 106.
- Only 40% of within-run pairs increase. The runs at 43 and 83 give 64% and 60%.
- So the alphabetical order is in the DoI initials, not in the numbers.

### Inferences
**Ciphertext-only tests for a one-part code.** These are my designs, built from Friedman's principles. All are key-free and need calibration with positive controls.

1. **Interval-constrained substitution solve ("blocking out", Friedman §100).**
   - Hypothesis: number n decodes to a unit whose alphabetical rank is non-decreasing in n.
   - For letter units, the key is just 25 breakpoints. log₂ C(974, 25) ≈ 164 bits for B3's range of 975, and ≈ 204 bits for B1's 2906. The unicity distance is therefore only about 50–85 letters (see Q6), so B3 (618) and B1 part 2 (≈314) are far above it and the test has high power.
   - Run it by dynamic programming or annealing over breakpoints, scoring with the project's quadgram model. Compare the best score with the same search on the project's drift-preserving nulls.
   - Extend to **syllable or word units**: an alphabetized vocabulary of the 1,000–3,000 most frequent 1820s English words, with number = monotone function of rank. Score word bigrams.
   - Positive control: encode English (and a name/residence list) with interval homophones, optionally with 5–10% nulls. Report power.
   - This is a strict generalization of the "alphabetized index" ideas in the strategy note, applied to the numbers themselves rather than to DoI words.
2. **Numeric-proximity similarity test (MC I §59–60 variant matching, adapted).**
   - In a one-part code with variants, or a syllabary, adjacent numbers stand for the same or alphabetically adjacent entries. Their neighbor (contact) profiles should therefore be more similar than those of distant numbers.
   - Compute a cross-product or χ similarity of left and right neighbor-number profiles, or of neighbor decile profiles to reduce sparsity, as a function of |n − m|.
   - Under a DoI book cipher or a two-part code, similarity should not decay with |n − m|. Use a permutation null that keeps the sequence and relabels numbers within decile bands.
3. **High-frequency-word placement test.**
   - In an alphabetical word code, the most reused numbers should sit at the relative positions of "a/and", "in/is/it", "of", "the/to/that" in an alphabetized vocabulary: roughly the 0–8%, 38–45%, 55–60% and 85–90% quantiles.
   - Compute the quantiles of the top-20 numbers within each cipher's range and compare with simulations. This test is cheap.
4. **Monotone segments test.** Under a one-part code, alphabetical stretches of plaintext (rare) would appear as rising runs of numbers. Under the DoI, B1's alphabetical runs do not rise numerically (check above). The one-part reading therefore cannot explain the Gillogly runs. It remains an open hypothesis for B1 part 2 and B3.

**Friedman's classification step (§98) as a missing audit item.** Sort numbers into candidate classes by behavior, with a mixture model or clustering of per-number features: frequency, contact variety, position (start or end of the text), self-contact, neighbor classes. The classes are spelling-group/letter, word, separator/punctuation, and null. No such systematic attempt has been made.

### Gaps
- The full code-recovery doctrine (MC Part V) was never written. No declassified Callimahos text giving step-by-step one-part-code recovery procedures (e.g. formal "bracketing" or interpolation tables) was located.
- The 1920s–40s Army and Navy code-analysis course texts (e.g. Friedman's *Advanced Military Cryptography* or *Cryptanalysis of Codes*) were not retrieved.
- The procedural details of Lasry–Megyesi–Kopal's nomenclator attacks were not retrieved (the paper is paywalled). Their papal-cipher paper and Megyesi et al.'s "Keys with nomenclatures in the early modern Europe" (Cryptologia 48, 2024; [dblp](https://dblp.org/rec/journals/cryptologia/MegyesiTLLKLW24)) would give empirical proportions of one-part versus two-part numeric nomenclators.

---

## Q3. What does modern cipher-type identification (NCID, CrypTool, ACA statistics, AZdecrypt, dCode) report, how accurate is it, does it handle numeric ciphertexts, and could it be run on B1 or B3?

### Takeaway
NCID is the state of the art for classifying the 56 ACA cipher types: about 80–83% top-1 accuracy at 100 characters, falling to about 71% over lengths 51–428. Its numeric classes are only the ACA digit ciphers (Grandpré, Nihilist, Homophonic, Tridigital, Morbit, Pollux, Gromark and similar), computed on characters. It has no class for book ciphers, nomenclators or codes, large-alphabet homophonic ciphers (more than 100 symbols), or random filler, and several features zero out on non-letter input.

It can be run on B1 and B3 (locally or as a web service), but any output would be out of distribution and uninformative. Its expected value is low; run it only to close the audit item.

### Cited Findings
**NCID: results and comparisons**
- The HistoCrypt 2021 paper's FFNN on 20 engineered features reached 80.24% over 56 cipher types at 100 characters — [Leierzopf, Mikhalev, Kopal, Esslinger, Lampesberger, Hermann, HistoCrypt 2021](https://ecp.ep.liu.se/index.php/histocrypt/article/view/164).
- Other models: random forest 74.35% (small model), decision tree 61.68%, naive Bayes 54.17%. Nuhn & Knight's earlier Vowpal Wabbit result was 58.50% on 50 ACA ciphers — [same paper](https://ecp.ep.liu.se/index.php/histocrypt/article/download/164/120).
- Feature-learning ensembles reached 82.78% (weighted ensemble at length 100) — [Leierzopf et al., AusDM 2021 preprint](https://www.cryptool.org/download/ncid/Detect-Classical-Cipher-Types-with-Feature-Learning_AusDM2021_PrePrint.pdf); [NCID GitHub](https://github.com/cryptool-org/ncid).
- Variable-length ACA models (lengths 51–428): best single model 67.43%, weighted ensemble 70.78% — [NCID GitHub](https://github.com/cryptool-org/ncid).
- Extended models (100–1000 characters, including rotor ciphers): FFNN 72.98%, random forest 74.12% — [NCID GitHub](https://github.com/cryptool-org/ncid).
- A study claiming 99.60% used ciphertexts of about 1 million characters, which the NCID authors call unrealistic — [search summary of NCID papers](https://www.cryptool.org/download/ncid/Detect-Classical-Cipher-Types-with-Feature-Learning_AusDM2021_PrePrint.pdf).

**NCID: classes and inputs**
- The 56 classes include: amsco, baconian, checkerboard, gromark, grandpre, **homophonic**, morbit, nihilist substitution, nihilist transposition, **null**, numbered key, pollux, tridigital, **plaintext**, and the periodic, digraphic and transposition families.
- Excluded types: Twin Bifid and Twin Trifid (they combine two ciphertexts), Incomplete Columnar and Interrupted Key ("indistinguishable"), and Syllabary.
- Training texts were fixed to 100 characters "after all non-alphabet characters are filtered". Keywords are random letters with the rest of the alphabet in order.
- Source: [Leierzopf et al. 2021](https://ecp.ep.liu.se/index.php/histocrypt/article/download/164/120).
- Feature inputs include binary flags for the digit 0, '#', and space. Several features (PTX, BDI, CDD, PHIC) are set to 0 for ciphertexts with non-letter characters — [Leierzopf et al. 2021, Table 5](https://ecp.ep.liu.se/index.php/histocrypt/article/download/164/120).
- No "random / no-message" class is listed (only "plaintext"). The README describes no unknown class — [NCID GitHub](https://github.com/cryptool-org/ncid).
- Running it:
  - locally: Python ≥ 3.11, `pip3 install -r requirements.txt`, then `python3 eval.py --model=<model> single_line --ciphertext=<text>`;
  - an HTTP API (`api.py` with ONNX models);
  - a web service at cryptool.org/cto/ncid;
  - Source: [NCID GitHub](https://github.com/cryptool-org/ncid); [CrypTool NCID page](https://www.cryptool.org/en/cto/ncid).
- The web page states no input-alphabet or length rules beyond "a short given ciphertext" — [CrypTool NCID page](https://www.cryptool.org/en/cto/ncid).
- Known confusions: Hill versus Vigenère, because of their similar statistics — [search summary of NCID papers](https://ecp.ep.liu.se/index.php/histocrypt/article/view/164).
- The ACA statistics derive from BION's gadgets (W. Mason). Nuhn & Knight "implemented 55 features from Bion" — [Leierzopf et al. 2021](https://ecp.ep.liu.se/index.php/histocrypt/article/download/164/120).

**AZdecrypt**
- Solver modes: substitution (simple and homophonic), plus combinations including **nulls and skips**, **units**, polyphones, row bound, sequential homophones, sparse polyalphabetism, Vigenère, bigram substitution, higher-order homophonic, and periodic, columnar and grid transposition (keyed and auto-detect) — [AZdecrypt GitHub](https://github.com/doranchak/azdecrypt).
- Statistics: IOC, entropy, multiplicity, PC-cycles, χ², symbol n-grams, periodic analysis, transposition-matrix analysis (periodic redundancy, locality), perfect n-symbol cycles, omnidirectional repeats, plaintext and encoding-direction finders.
- Ciphers can be up to 4,000 characters. The page does not state whether arbitrary numeric symbols work in the substitution solvers.
- Source: [AZdecrypt GitHub](https://github.com/doranchak/azdecrypt).
- Forum testing (anecdotal):
  - a 3-nulls/3-skips homophonic cipher solved about 28.57% of restarts at 20,000 iterations;
  - difficulty depends on where the nulls fall;
  - an older build limit was 360 characters and at most 25 repeats per symbol.
  - Source: [Zodiac forum, AZdecrypt 1.19b thread](https://forum.zodiackillerciphers.com/community/zodiac-cipher-mailings-discussion/azdecrypt-1-19b/paged/11).

**dCode**
- dCode's Cipher Identifier uses a multilayer perceptron plus frequency analysis and claims to recognize more than 200 ciphers. No accuracy figures or numeric-input rules were found — [dCode cipher identifier](https://www.dcode.fr/cipher-identifier).

**Foxon's hoax classifier**
- Foxon's ANN separating English plaintext from uniform gibberish (features: n-grams, IC, Zipf) had 99.8% cross-validated accuracy and gave Dorabella P(meaningful) = 0.9996 — [Foxon 2024, dspace.ut.ee](https://dspace.ut.ee/items/5858fc1b-7f4b-45e4-833d-766cdbd7b4fe).
- His 2025 follow-up concedes that "uniform gibberish is not the only alternative" — [Foxon, HistoCrypt 2025 via search](https://dspace.ut.ee/items/5858fc1b-7f4b-45e4-833d-766cdbd7b4fe).

### Inferences
- **NCID on B1/B3:**
  - The only numeric ACA "homophonic" type uses two-digit values (01–00). Beale's 3–4-digit values up to 2906 would have to be rendered as digit strings, mod 100, or letters.
  - Each rendering is a choice that the classifier was never trained on, and there is no "book cipher / nomenclator / fabricated" class to win.
  - Expected value: near zero for inference. It is worth one run, with the outputs reported as uninformative, so the audit can say it was done.
- **AZdecrypt:**
  - The "nulls and skips", "units" (multi-letter units) and "higher-order homophonic" modes are the useful parts. They overlap with gaps G2 and G3 below.
  - The project's own annealer could add a null state and multi-letter units rather than porting to AZdecrypt, which is limited in numeric symbols and repeats.
- **Foxon-type classifiers:** they answer "English versus uniform gibberish", a question the project's model-based ABC already answers with a better null (structured fabrication). Low value.

### Gaps
- No CrypTool 2 documentation describing a CT2-native cipher-type identification component, or its accuracy, was retrieved. Whether CT2 bundles NCID could not be verified.
- No published evaluation of any cipher-type classifier on book ciphers, nomenclators or large-alphabet numeric homophonic ciphers was found.
- The ACA's own "cipher identification" guides (The Cryptogram, the ACA Handbook) and the full BION statistic definitions were not retrieved.

---

## Q4. What are the standard procedures for a numeric ciphertext of unknown type: book cipher, homophonic substitution, code or nomenclator, fractionation, transposition, or meaningless numbers?

### Takeaway
The doctrine (Friedman, Callimahos) is to determine the unit size and the class of each group first, then reduce to monoalphabetic terms:
- Unit size comes from remainder, width and positional-digit tests.
- Group class comes from Friedman's classification into letters, syllables, words, numbers, punctuation, indicators and nulls.
- Reduction uses variant matching or chaining, period finding, or interval blocking for one-part codes.

For Beale this means a decision tree in which the project has covered:
- book cipher (key scans);
- free homophonic (annealing);
- two-part whole-word code (frequency test);
- transposition and route;
- digit fractionation (number→letter rules).

The open branches are a **one-part/ordered code**, a **mixed-unit nomenclator** (letters, syllables and words in one table), and **homophonic substitution with nulls**.

### Cited Findings
- Callimahos: "the solution of every cryptogram involving a form of substitution depends upon its reduction to monoalphabetic terms … true not only of ordinary substitution ciphers, but also of combined substitution-transposition ciphers, and of enciphered code" — [MC III §71, quoting MC Part I](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- "Cipher messages consisting of figures are not nearly so common as cipher messages consisting of letters, and when they are encountered the cryptographic system is apt to be of a more or less simple nature" — [Elements of Cryptanalysis §93](https://archive.org/details/41760269079943).
- **Unit-size determination for digit text:** the remainder test for dinomic, trinomic and tetranomic units. "If the underlying text is pentanomic, or if it consists of irregular-length units, the remainder test will be inconclusive" — [MC III §76](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- **Variant systems** are multiliteral with several cipher equivalents per letter. An encipherer with enough variants can choose them "with a view to suppressing as much of the phenomena of repetition as possible", which makes the distributions "much worse than would even be expected for random chance" (flatter than random) — [MC Part I §61](https://archive.org/details/41748799078803).
- Numeric homophonic and nomenclator ciphers must first be segmented into units; nulls may mark nomenclature boundaries — [Aldarrab & May 2022](https://arxiv.org/abs/2205.12527).
- MC III's reporting form (Fig. 183) is effectively the standard first-pass audit for an unknown system. Its items include:
  - group type (letter or digit) and missing characters;
  - discriminant and indicators, and other nontextual groups;
  - evidence of tailing, trailing or flush starts;
  - remainder test;
  - frequency counts (mono IC, digraphic IC on cut A and cut B);
  - width tests (width, average depth, average IC);
  - local roughness; positional roughness by group position;
  - phenomena in the delta stream;
  - polygraphic repeats within and between messages and at beginnings and endings;
  - evidence of isomorphism; flush and offset depths; bust messages.
  - Source: [MC III §80, Fig. 183](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).

**Project coverage of each branch**
- Book cipher: DoI variants; full-Gutenberg scan; story-internal keys; slip-tolerant refinement.
- Free homophonic: key-free annealing with calibrated power.
- Whole-word two-part code: frequency test, ruled out.
- Transposition: Zodiac-style repeated-pair period test, "no power at this size".
- Coordinates and digit rules: 50 number→letter rules.
- Six other languages.
- Source: [project M7 report](../../results/M7_report.md).

### Inferences
**Decision tree as applied to Beale (✓ = applied by the project, ✗ = gap)**
1. Unit = whole number?
   - ✓ Supported by the inability of digit-level and mod rules to produce language (number_maps).
   - ✗ A formal digit-position IC (hundreds/tens/units digit IC; are tens digits uneven within hundreds?) has not been framed as a unit-size test. The project found tens-digit unevenness, χ² = 44, in B1 part 2 and B3 (M7). This could be a coordinate or fractionation signature, or human digit preference. See G6.
2. Unit class: letter, syllable, word, null or separator?
   - ✓ Whole-word two-part code (M7 §18).
   - ✗ Mixed-unit nomenclator (Friedman §98 classification).
   - ✗ Nulls.
3. Key structure:
   - ✓ Book or key text.
   - ✓ Free homophonic.
   - ✗ Interval-monotone (one-part code or syllabary).
   - ✓ Periodic homophone selection (cycles).
   - ✓ Transposition.
4. Meaningless numbers:
   - ✓ Fabrication model, ABC, recency avoidance.
   - ✗ The standardized human-random-generation indices (Q5).

### Gaps
- No classical text found gives a specific diagnostic for distinguishing a *book cipher* from a homophonic substitution, beyond "find the book". The book-cipher literature (e.g. Kahn, Bauer) was not fetched.
- Bauer's *Secret History* and Gaines's *Cryptanalysis* were not retrieved, so their checklists are not quoted.

---

## Q5. What standard tests detect no-message or random-filler ciphertexts, and nulls inside real messages? How would one detect and remove a fraction of nulls?

### Takeaway
Classical null detection is behavioral:
- Nulls are a class in Friedman's code-group classification.
- A separator or null symbol shows itself by never contacting itself and by its spacing.
- Copiale's nulls were found only after the analysts abandoned and then revived the null hypothesis.

Modern null handling is solver-based: AZdecrypt's "nulls and skips" mode removes candidate positions during annealing.

For fabricated or no-message text, the most standard battery outside cryptology is the human-random-generation index set (Towse & Neil's RgCalc and successors). These indices measure exactly the biases a person inventing numbers shows: repetition avoidance, cycling, adjacency, too many turning points. The project has measured recency avoidance but not this standardized battery.

### Cited Findings
**Classical null detection**
- Nulls are one of Friedman's six classes of code groups: "(f) Nulls, or nonsignificant groups, inserted to throw the enemy solvers off the track" — [Elements of Cryptanalysis §98](https://archive.org/details/41760269079943).
- A word-separator symbol "may be identified throughout the encrypted text by its positional appearance spaced 'wordlength-wise' in the cipher text, and by the fact that it never contacts itself. If this single character is used as a null indiscriminately throughout the cipher text, instead of as a word separator, the analysis is a bit more complicated but not as great as might be thought" — [MC Part I, ch. on multiliteral systems](https://archive.org/details/41748799078803).
- Callimahos warns that "an apparent null or dummy position may not always be what it seems — it may be information extraneous to the keying" — [MC III §78, footnote](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).

**Copiale**
- About 90 cipher letters, including 26 unaccented Roman letters. The team at one point "gave up our theory regarding NULLs and posited a homophonic cipher" — [Knight, Megyesi, Schaefer, BUCC 2011](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf).
- Final reading: the unaccented Roman letters represent spaces or nulls; the accented letters and symbols carry the plaintext — [Wikipedia: Copiale cipher](https://en.wikipedia.org/wiki/Copiale_cipher).

**AZdecrypt nulls and skips**
- "The solver will consider different positions to be nulls, and exclude them prior to the next steps of decryption"; a skip is a missing symbol inserted at some position. Manual counts can be fixed ("manual nulls", "manual skips"). Difficulty depends on null placement and on homophone multiplicity — [Zodiac forum AZdecrypt threads](https://forum.zodiackillerciphers.com/community/zodiac-cipher-mailings-discussion/azdecrypt-1-19b/paged/11); [AZdecrypt GitHub](https://github.com/doranchak/azdecrypt).

**Human random-number generation**

Documented biases ([Grigoriev 2024, arXiv:2406.10240](https://arxiv.org/abs/2406.10240)):
- Digit preference (e.g. 7) and avoidance of 0.
- Left bias toward small numbers and small digits.
- **Repetition avoidance:** 70% of subjects repeated no digit in a 25-digit sequence, against about 8% expected.
- Multi-digit numbers with all-different digits.
- More direction switches than chance.
- Avoidance of symmetric patterns.
- **Cycling** (using all alternatives as soon as possible).
- Adjacent-value pairs (12, 23); descending runs (987) preferred to ascending ones.
- Stereotyped recurring combinations (autocorrelation up to order 4).

The 14 measures, with formulas ([Grigoriev 2024](https://arxiv.org/abs/2406.10240)):
- Redundancy: R = 100 × (1 − H_single/H_max), where H_single = log₂n − (1/n) Σ nᵢ log₂ nᵢ and H_max = log₂ a.
- Coupon: draws until all alternatives are exhausted.
- RNG index (Evans 1978): RNG = Σ n_ij log n_ij / Σ nᵢ log nᵢ over digrams. It ranges from 0 (uniform digrams) to 1 (fully predictable). Towse's erratum corrects the denominator — [RgCalc page](https://www.lancaster.ac.uk/staff/towse/rgcpage.html).
- Null-Score Quotient (missing digrams).
- Adjacency: A = 100 × (pairs differing by ±1) / (all pairs).
- Count scores CS1 and CS2: sums of squared lengths of ±1 and ±2 runs.
- Turning Point Index: TPI = 100 × TP_obs / TP_exp with TP_exp = ⅔(n − 2). Below 100 suggests counting; above 100 suggests alternating.
- Sign difference; Cox–Stuart statistic.
- Phase length: the expected frequency of phases of length d is 2(n − d − 2)(d² + 3d + 1)/(d + 3)!, compared by a Kolmogorov test.
- Runs (variance of ascending-run lengths); Wald–Wolfowitz runs test.
- Repetition distance, with geometric expectation (1 − p)^(s−1) · p · (n − 1).
- Bartels rank test: RVN = Σ(Rᵢ − Rᵢ₊₁)² / Σ(Rᵢ − (n+1)/2)².
- Mann–Kendall trend test.

Notes on these measures:
- R depends on the size of the alphabet, and A and RNG depend on the generation rate, so the measures are correlated and "not completely interchangeable" — [Grigoriev 2024](https://arxiv.org/abs/2406.10240).
- The paper notes the indicators can also be used "for the purpose of data validation (auditing)" — [Grigoriev 2024](https://arxiv.org/abs/2406.10240).
- Canonical reference: Towse & Neil (1998), *Behavior Research Methods, Instruments, & Computers* 30(4):583–591 (the RgCalc program) — [RgCalc overview](https://www.lancaster.ac.uk/staff/towse/rgcpage.html).

**Project status**
- The project found that B3 avoids reusing recent numbers, as B2's encoder also did, and has only 2 repeated number pairs (drift-matched nulls about 6.5) — [project M7 report](../../results/M7_report.md).
- A model-based hoax-versus-genuine ABC has been done (task brief; `results/M3_report.md`).

### Inferences
**Detecting and removing a fraction of nulls (implementable)**
1. **Per-number null score.** For each number, compute:
   - (a) the gain in the best-key log-likelihood when all its occurrences are deleted;
   - (b) contact entropy relative to its frequency (nulls have "random" neighbors);
   - (c) self-contact and spacing regularity (separators).
   Rank the numbers and test the top-k jointly against the same statistic on a positive control: English encoded homophonically with x% inserted random nulls drawn from the same number range.
2. **Joint solve with a null state.** Add a "null" plaintext symbol, with a prior rate π, to the project's key-free annealer. Calibrate the false-positive rate on null ciphers (shuffles, drift-preserving sequences, fabrication model F) and the power on English plus nulls, π = 5–20%.
3. **Positional nulls.** Test the first and last 5–10 numbers of B1 and B3 as indicators or padding. Re-score the solves without them. This is MC III's "tailing / trailing / flush starts" and "repeats at beginnings/endings" items.
4. **The RgCalc battery as ABC summary statistics.** Add TPI, phase length, adjacency at ±1 to ±5, Bartels RVN, Mann–Kendall, coupon, and repetition distance to the existing ABC.
   - The comparison must be against a *genuine-encoder* simulator (B2-like encoder over DoI), not against i.i.d. uniform. A book-cipher encoder also produces non-random number sequences (drift, recency avoidance).
   - B2 is the natural positive control for "genuine", and the project's fabrication model F for "made up".
   - Applied to B1 part 1 versus part 2, this also tests whether the two regimes were produced by different processes.

### Gaps
- No published study applying human-RNG indices to cryptograms was found.
- No study was found that estimates null *fractions* statistically (rather than by solving) in homophonic ciphers.
- Shapiro's guide to authenticating cryptanalytic claims (mentioned in search results as using information theory to judge whether a text is decipherable at all) could not be retrieved. The linked PDF was a different paper.

---

## Q6. What hypothesis-testing discipline applies to decipherment claims: multiple-testing corrections, pre-registration, null models, unicity?

### Takeaway
The classical standard (Callimahos) is explicit hypothesis formulation and testing, with significance scores treated as evidence and not proof, plus a written post-mortem of every diagnostic step. The modern standard adds:
- Shannon unicity, computed for a fully specified system (von zur Gathen on Zodiac-340);
- reproducibility by a third party taught the method (Schmeh);
- scoring-function selectivity versus resilience (Lasry).

The project already corrects for multiplicity (Holm, max-z, calibrated nulls) and has pre-registered its layout tests. Missing items:
- a project-wide hypothesis ledger with a global correction;
- per-hypothesis unicity distances;
- a pre-registered acceptance rule for any future claimed solution.

### Cited Findings
**Callimahos (MC III)**
- "Cryptodiagnosis may be regarded as consisting of two aspects: (1) hypothesis formulation and (2) hypothesis testing" — [MC III §72, §79](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- Diagnosis means "building up hypotheses and making every effort to knock them down again". The diagnostician "must also recognize when a suspected feature is a nonphenomenon" — [MC III §73](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- "High scores in significance tests are regarded by the experienced cryptanalyst as indicative of a probability of a particular hypothesis, and not proof of the matter" — [MC III §77](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- Post mortem: whether or not a system is solved, "the diagnostic steps taken and a résumé of the work done on the problem should be properly documented … to avoid unnecessary duplication if the problem is restudied later". Fig. 183 is a one-page reporting form for unsolved systems — [MC III §80](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- Diagnosis was first formalized by della Porta (1563), then in Friedman's *Synoptic Tables* (1918, 9 dichotomous tables) and Baudouin (1939, 17 tables). "All of these attempts … failed in their avowed purpose", because cryptodiagnosis does not admit chemistry-style dichotomous keys — [MC III §72](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- Callimahos cites I. J. Good's "Standard Reagents and Diagnostician's Dictionary" — [MC III §73](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).

**Unicity (von zur Gathen, Zodiac-340)**
- Shannon's unicity distance is d = I(key) / (log₂(len) − H(lang)), my reading of eq. (1); the fraction layout was lost in PDF text extraction. Eq. (1) is for "a text of len many bits"; in the Zodiac application the log₂ term is the log of the symbol-alphabet size (63).
- Applied to Zodiac-340: k·log₂(63) ≥ k·(430/340)·H(lang) + I(key), so k ≥ I(key) / (log₂63 − (430/340)·H(lang)) ≈ 562.62 / (5.98 − 1.8·430/340) ≈ 152.
- The homophonic part alone (I = 296.13 bits = 63·log₂26) gives a lower bound of about 80.
- H(lang) = 1.8 bits per character (the mean of the tri- and tetragram conditional entropies of the Zodiac corpus). Alternatives 1.36 and 2.30 give 132 and 183.
- "Is there a different solution … can one come up with a well-specified system under which it could have been encrypted and whose unicity distance is below 340?"
- Source: [von zur Gathen, Unicity Distance of the Zodiac-340 Cipher, HistoCrypt](https://www.ecp.ep.liu.se/index.php/histocrypt/article/download/395/353).

**Other standards**
- Schmeh's test for Voynich solutions: results must be reproducible by someone taught the claimed system, and the results must be meaningful — [Schmeh, Klausis Krypto Kolumne 2017](https://scienceblogs.de/klausis-krypto-kolumne/2017/07/24/a-test-for-checking-whether-a-voynich-manuscript-solution-is-correct/).
- Lasry's methodology (PhD thesis, Kassel 2018) treats the scoring function's trade-off of "Resilience to Errors vs. Selectivity" as a central design criterion, separately for long and short ciphertexts — [dblp record](https://dblp.uni-trier.de/rec/phd/dnb/Lasry18.html); [Lasry, CT20 slides](https://www.cryptool.org/media/post-contents/20-years-cryptool/CT20years_Modern_Cryptanalysis_of_Historical_Ciphers.pdf).

**Project practice**
- Max-z over all rules (T95 = 3.3), Holm correction over pre-registered layout tests, and drift-preserving nulls.
- Two verdict rules were added after results were seen; this is disclosed.
- Source: [project M7 report](../../results/M7_report.md).
- the strategy note requires null results to be corrected for the number of hypotheses searched (e.g. a 10⁹-candidate search) — the strategy note.

### Inferences
**Per-hypothesis unicity (my calculation)**

Method: U = H(K) / (log₂26 − H_L) in plaintext letters, one letter per number, with H_L = 1.3 / 1.8 / 2.3 bits.

| Hypothesis | H(K) | U at H_L = 1.3 / 1.8 / 2.3 |
|---|---|---|
| Free homophonic, B3 (S = 263), upper bound | 263·log₂26 ≈ 1236 bits | ≈ 364 / 426 / 515 |
| Free homophonic, B3, frequency-matched key | ≈ 263 × 4.18 ≈ 1099 bits | ≈ 323 / 379 / 458 |
| Free homophonic, B1 (S = 298) | ≈ 1246–1401 bits | ≈ 366–584 |
| One-part interval code, letter units | 164 bits (B3), 204 bits (B1) | ≈ 48–85 |

What this means:
- B3 (618) sits above U for a free homophonic key under most assumptions. Whole B1 (520) is borderline, and B1 part 2 (≈314 symbols) is below.
- This sharpens the project's claim that "B1 cannot be solved without a key". It holds for B1 part 2 under a free homophonic key. It is not obviously true for B3. The project's calibrated key-free annealing (power reported) is therefore the decisive evidence for B3, not unicity.
- For an interval key, unicity is tiny, so a null result there is very informative.
- Nulls or multi-letter units raise U: nulls add entropy in their positions, and units add a larger key alphabet.
- The project should compute U for every hypothesis family it claims to have excluded, in the von zur Gathen style: specify the system, then I(key) and H(lang).

**Acceptance rule to pre-register now, before any future "hit"**
1. A fully specified system with unicity below the ciphertext length.
2. Significance against the family-wise null for the whole search, counting all hypotheses tried project-wide, not just within the module.
3. Held-out reproducibility: split the cipher and solve the halves independently, or have a blind third party apply the method.
4. Meaningful plaintext judged blind against decoys.

**A global hypothesis ledger.** List each M-module's number of effective hypotheses and its α, so the project can state a single family-wise error rate for "nothing found". This is MC III's "post mortem" form, extended statistically.

### Gaps
- No formal, citable source on *pre-registration* specifically for cryptanalytic claims was found. The recommendation rests on general statistics practice and Callimahos's documentation rule.
- The unicity figures above are my own calculations, not published values for Beale. No published unicity analysis of B1 or B3 under specified systems was found.
- The 4.18-bit English unigram entropy is a standard value I did not source in this session.

---

## Q7. Are there systematic solving checklists used by practitioners (ACA, the Zodiac community, the Kryptos community) that could serve as an audit list? Ranked gap list of standard methods not yet applied.

### Takeaway
The most authoritative audit list found is **Callimahos's "Reporting Form for Unsolved Systems" (MC III Fig. 183)**, together with his warning that dichotomous "synoptic tables" do not work. The ACA/BION statistic set (as encoded in NCID) is the de-facto hobbyist identification battery.

The Zodiac community keeps a "documentation of tested ideas" thread. No formal Kryptos checklist was found.

Against these, the project's main unapplied standard methods, in order, are:
- one-part-code (alphabetically ordered numbering) tests;
- null detection and removal;
- Friedman's mixed-unit nomenclator classification and solve;
- the human-RNG battery inside the ABC;
- per-hypothesis unicity and a global hypothesis ledger.

NCID-type classification is low value but cheap.

### Cited Findings
- **MC III Fig. 183, Reporting Form for Unsolved Systems** (items 1–21). Items include:
  - message volume; letter or digit groups and missing characters;
  - discriminant and indicators; other nontextual groups;
  - tailing, trailing and flush starts;
  - remainder test;
  - frequency counts (number of characters, mono IC, digraphic IC on cuts A and B);
  - width tests;
  - local roughness; positional roughness;
  - delta-stream phenomena;
  - polygraphic repeats (within and between messages, at beginnings, endings and in the body);
  - evidence of isomorphism; depths; bust messages;
  - collateral information.
  - Source: [MC III §80](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- **Callimahos's indispensable language data:** for each language, single-letter and digraph frequencies, monographic and digraphic kappa and IC, initial-letter frequencies, initial digraphs and trigraphs, top trigraphs and tetragraphs, average word length, and lists of frequent words and phrases expected in the traffic — [MC III §80](https://archive.org/details/nsamilitary-cryptalytics-pt-3-1977).
- The **ACA/BION statistics** (IoC, MIC, MKA, DIC, EDI, LR, ROD, LDI, SDD, NOMOR, PHIC and others) are the community's standard identification statistics, implemented in NCID and earlier by Nuhn & Knight — [Leierzopf et al. 2021](https://ecp.ep.liu.se/index.php/histocrypt/article/download/164/120).
- The Zodiac community's tested-ideas documentation thread — [Zodiac forum: Documentation of tested ideas](https://forum.zodiackillerciphers.com/community/zodiac-cipher-mailings-discussion/documentation-of-tested-ideas/paged/2).
- The Zodiac-340 solution: "a guessed transposition of 19 increases substantially the number of repeated digrams" was a vital step. The final system was homophonic substitution of 26 letters into 63 symbols, split into up to 3 sections, transposition, and a few arbitrary changes — [von zur Gathen](https://www.ecp.ep.liu.se/index.php/histocrypt/article/download/395/353).
- Project coverage is summarized in the task brief and in [project M7 report](../../results/M7_report.md) (methods 1–22).

### Inferences
**Ranked gap list** (expected value = information gain on "genuine message versus fabrication" per unit of effort).

| Rank | Gap | Standard source | Why it matters for Beale | Effort | Expected value |
|---|---|---|---|---|---|
| **G1** | **One-part / ordered-code tests:** (a) interval-monotone substitution solve on letter, syllable and word units ("blocking out"); (b) numeric-proximity context-similarity decay; (c) high-frequency-word placement quantiles. Positive controls with interval homophones ± nulls. | Friedman, *Elements of Cryptanalysis* §§89, 94, 100; MC I §59–60 (variant profile matching) | The main nomenclator family that the M7 caveats admit "could escape". M7 §18 tested only random (two-part) code assignment. The key space is tiny (unicity ≈ 50–85 letters), so power is high and a null result is decisive. Applies to B1 part 2 and B3; B1's Gillogly runs are not numerically ordered (40% increasing pairs), so a one-part code does not explain part 1. | Low–medium | **High** |
| **G2** | **Null detection and removal:** per-number null scores (deletion gain, contact entropy, self-contact and spacing), a null state in the key-free annealer, and positional (start and end) nulls. Calibrate on English + 5–20% inserted nulls. | Friedman §98 class (f); MC I (separator never contacts itself); MC III Fig. 183 items 7, 9, 16; Copiale; AZdecrypt nulls & skips | Nulls are the classic way a real message escapes homophonic and book-cipher tests and inflates the distinct ratio. B3's "much reuse, spread evenly, never in pairs" is also what a null-padded encoder could produce. The current annealer has no null state. | Medium | **High** |
| **G3** | **Mixed-unit nomenclator solve:** Friedman's classification of numbers into letters, syllables, words and separators. A key-free solver whose key maps numbers to letters *or* digraphs/trigraphs/common words (AZdecrypt "units" or Lasry-style nomenclator models), plus an ordered (one-part) variant. | Friedman §§98–99; MC I §80 (syllabary squares, code charts); Aldarrab & May 2022; Lasry–Megyesi–Kopal 2021 | Period nomenclators (18th–19th century) mixed letters, syllables and words. 263–298 distinct numbers is a typical small-nomenclator size. Neither the letter-homophonic nor the whole-word test covers it. | Medium–high | **Medium–high** |
| **G4** | **Human-random-generation battery** (R, RNG/NSQ, adjacency ±1…±5, CS1/CS2, TPI, phase length, runs, Wald–Wolfowitz, repetition distance, coupon, Bartels RVN, Mann–Kendall, Cox–Stuart) as ABC summary statistics, with B2/DoI encoder and fabrication-model simulators as the classes. Also B1 part 1 versus part 2. | Towse & Neil 1998 (RgCalc); Evans 1978; Grigoriev 2024 | The standard fingerprint of numbers a person makes up. The project has one such effect (recency avoidance) but not the full battery. Cheap and directly on the hoax question, provided the genuine-encoder null is used. | Low | **Medium–high** |
| **G5** | **Per-hypothesis unicity distances plus a global hypothesis ledger** (family-wise α across M1–M7), and a pre-registered acceptance rule for future claims (unicity, global significance, split-half reproducibility, blind meaningfulness). | Shannon; von zur Gathen (Zodiac-340); Callimahos MC III §§79–80; Schmeh | Makes the final conclusion defensible. My estimate is that B3 sits above homophonic unicity, so its key-free null rests on power, not impossibility, and the write-up should say so. | Low | **Medium** |
| **G6** | **Unit-size and fractionation diagnostics at digit level:** IC by digit position (hundreds, tens, units); digit-pair contact families (row/column coordinate test from MC I); monome-dinome or straddling-checkerboard tests on the concatenated digit stream; follow-up on the tens-digit χ² = 44. | MC I (biliteral contact families, numeric coordinates); MC III §76 remainder/width tests; NCID/ACA digit types | Partly covered by number_maps (digit stream, grid coordinates). This formalizes whether the tens-digit unevenness is a coordinate or fractionation signature or a human digit preference (cross-check with G4). | Low | **Medium–low** |
| **G7** | **Positional and indicator analysis:** beginnings and endings, flush starts, possible indicator numbers at the start of B1 or B3 (page, line or key-start indicators), and the effect of dropping them on all key scans. | MC III Fig. 183 items 6–9, 14, 16 | A key-start indicator would shift every key-scan alignment. Cheap to check against existing scans. | Low | **Medium–low** |
| **G8** | **Isolog and chaining test across B1/B2/B3:** MC I §61 chaining of variants under the hypothesis that segments share plaintext (e.g. a repeated "Beale" heading or the same names), and Friedman kappa at all offsets between ciphers. | MC I §61; Friedman kappa | The project already has shared-number z = 3.3 and order tests; formal kappa-by-offset and chaining is a small extension. Low prior that the ciphers are isologs. | Low | **Low** |
| **G9** | **Rank–frequency (Zipf) curve fit**: the full curve of number frequencies by rank, compared by KS or likelihood with book-cipher, homophonic, one-part code, nomenclator and fabrication simulators, not just three summary features. | Friedman §96 (word-frequency basis of code analysis); NCID REP/NOMOR features | Mostly redundant with M7 §18 and the ABC. Adds shape information cheaply. | Low | **Low** |
| **G10** | **NCID / dCode / Foxon-type classification runs**, with digit-string renderings of B1 and B3, documented as out-of-distribution. | NCID (Leierzopf et al. 2021–2023); dCode; Foxon 2024–25 | Closes the audit item. No relevant class exists (book, nomenclator, >100-symbol homophonic, fabricated), so the output cannot discriminate the live hypotheses. | Very low | **Very low** |
| **G11** | **Entropy-rate and compression measures** (conditional entropies H₁…H₄, Lempel–Ziv complexity) of the number streams against the same nulls. | Callimahos (language data); Foxon (Zipf/IC features) | Largely captured by repeat and pair statistics at these sizes. | Low | **Very low** |

**Classical items already covered (no gap)**
- IC/phi in raw coincidence form (on DoI-decoded letters and the number stream via distinct ratio and reuse).
- Kasiski and repeat distances (reuse gap, recency).
- Digraphic IC (repeated pairs).
- Periodic transposition (repeated-bigram period, route).
- Isomorphs.
- Homophone cycles (check-off detection, which is MC I's "check-off procedure" phenomenon).
- Whole-word two-part code frequency.
- Book-key search.
- Digit and mod rules; languages; stylometry; layout.

### Gaps
- No formal ACA solving checklist (e.g. from *The Cryptogram* or the ACA Handbook) and no Kryptos-community checklist was retrieved. The ACA content is represented only through the BION statistics as implemented by NCID.
- The expected-value ranking is my judgment from the sources and the project's results, not an empirical estimate. G1 and G2 are ranked highest because they are the two standard families the project's own caveats say could escape every test run so far.
