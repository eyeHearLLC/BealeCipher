# Hoax detection in cipher mysteries, human "random" number generation, and data-fabrication forensics: tests transferable to the Beale ciphers

Notes compiled 2026-12-04. These primary sources were read in full text (PDFs extracted locally): Beber & Scacco 2012; Gaskell & Bowern 2022; Angelike & Musch 2024 (BRM) and 2025 (PLOS ONE); Raddum & Sýs 2010; Falk & Konold 1997; Kubovy & Psotka 1976; the randseqR source code; Hartgerink & Wicherts (review). Other items come from abstracts, web pages or secondary summaries, and each is flagged where that matters.

Scope note for the report writer: Beale-specific literature (Gillogly, Hammer, Kruh, Wase, Campanelli, Hsieh 2026, holarchic and others) is covered in `research_notes/Prior Beale cipher research/`. This file covers cross-domain methods and checks whether any of them have been applied to Beale.

---

## Q1. Cipher-hoax debates: which tests separated genuine from meaningless text, and how did each debate resolve?

### Takeaway
Single tests rarely settled genuineness. In particular, "non-random statistics" and Zipf's law fail, because human-made gibberish is non-random too. The decisive arguments compared the text with an explicit model of how a human would fake it: human gibberish (Voynich), human random letters (Somerton), shuffles that keep symbol counts but destroy encoder habits (Zodiac cycles). Each was paired with a structural feature that faking would not produce. Only two cases resolved: Zodiac Z340 was solved in 2020, after a cycle-statistic test had already predicted it was genuine, and Kryptos K4's plaintext surfaced from archives in 2025, not through statistics. The Voynich, Rohonc, Dorabella, D'Agapeyeff, McCormick and Tamam Shud cases remain open.

### Cited Findings

**Voynich manuscript (VMS): the richest hoax-versus-language debate**
- **Rugg (2004) / Rugg & Taylor (2016), Cryptologia, DOI 10.1080/01611194.2016.1206753.** A Cardan-grille-and-table method generates text that follows Zipf's law and reproduces the VMS's symmetric word-length distribution. The 2016 paper was written to answer the criticism that the method did not explain all VMS statistics. — [Schmeh, Klausis Krypto Kolumne, 2016](https://scienceblogs.de/klausis-krypto-kolumne/2016/10/28/has-gordon-rugg-solved-the-mystery-of-the-voynich-manuscript-text-part-2). Nick Pelling disputes it on dating grounds: the Cardan grille dates from about 1550. — [Cipher Mysteries](https://ciphermysteries.com/2016/09/14/gordon-rugg-man-cracked-mystery-voynich-manuscript-cracks-not)
- **Schinner (2007), "The Voynich Manuscript: Evidence of the Hoax Hypothesis," Cryptologia 31:95–107.** It maps character strings to a random walk to measure long-range correlations. The VMS behaves differently from natural-language texts, showing "memory effects". Its repetition-distance curve is unusually smooth, which Schinner reads as a stochastic selection process. Schinner said this narrows the explanations but does not prove a hoax. — [Crossref](https://api.crossref.org/works/10.1080%2F01611190601133539); [Boing Boing summary](https://boingboing.net/2007/04/17/analysis-suggests-th.html) (secondary summaries; original not read)
- **Timm (2014) and Timm & Schinner (Cryptologia, online 25 May 2019; vol. 2020), "A possible generating algorithm of the Voynich manuscript."** The "self-citation" model: the scribe made each word by copying and slightly modifying words written earlier on the same page or section. Reported evidence, as quoted on forums: one network of similar words connects "6796 out of 8026 words (=84.67 %)", and "High-frequency tokens also tend to have high numbers of similar words". The authors say the method can be done by hand "even by a medieval scribe" and do not claim a computer was used. — [Bohrium listing](https://www.bohrium.com/paper-details/a-possible-generating-algorithm-of-the-voynich-manuscript/812771554352955394-4402); [Schmeh](https://scienceblogs.de/klausis-krypto-kolumne/did-the-voynich-manuscript-come-about-through-self-quotation/); [Voynich Ninja](https://www.voynich.ninja/thread-3344-page-2.html); [Timm 2014 arXiv:1407.6639](https://arxiv.org/abs/1407.6639). Critics on Voynich Ninja note that a model reproducing the statistics does not show the model is correct. — [Voynich Ninja](https://www.voynich.ninja/archive/index.php/thread-3647.html)
- **Montemurro & Zanette (2013), PLOS ONE 8(6):e66344.**
  - Method: split the text into equal parts of s words and compute the mutual information between word identity and part identity. Subtract the same quantity computed on word-shuffled versions of the text, to remove the fluctuation bias of frequent words. Each word's contribution ranks it as a "keyword". Significance is the fraction of shuffles that score at least as high.
  - Results: information peaks at intermediate scales, about 600–800 words for natural languages. The VMS's optimal scale is 807 words. Its maximal information is "slightly above that of English, and significantly below that of Chinese". Yeast DNA and Fortran code peak at clearly different scales.
  - The authors conclude the structure "suggests the presence of a genuine linguistic structure" and "limits severely the scope of the hoax hypothesis". They did **not** run any hoax-generated text through the method.
  - — [PMC full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC3689824)
- **Amancio, Altmann, Rybski, Oliveira & Costa (2013), PLOS ONE 8(7):e67310.** Combines word statistics, network topology (assortativity, shortest paths) and the intermittency (burstiness) of frequent words. The VMS is "mostly compatible with natural languages and incompatible with random texts". However, the intermittency of the most frequent words is **not** compatible with natural languages, while the network measures are. — [arXiv 1303.0347](https://arxiv.org/pdf/1303.0347); [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3699599)
- **Entropy.** The VMS's conditional character entropy is lower than that of all 316 comparison languages, and glyph recombinations cannot close the gap. — [Lindemann & Bowern, arXiv 2010.14697](https://arxiv.org/abs/2010.14697). An older table gives h2 ≈ 2.22 bits for the VMS against ≈3.01–3.37 bits for European languages. — [voynich.nu](https://voynich.nu/a2_char.html)
- **Gaskell & Bowern (2022), "Gibberish after all? Voynichese is statistically similar to human-produced samples of meaningless text" (Int. Conf. on the Voynich MS, CEUR Vol-3313). This is the key methodological precedent.**
  - Design: 42 volunteers hand-wrote 1–3-page "fake, meaningless text" documents in lowercase Latin letters without punctuation. They were compared with five VMS transcriptions and a large corpus of meaningful texts on 42 metrics.
  - Gibberish can replicate meaningful text on every metric (36 "probable", 6 "plausible"), including Zipf's law. On average, though, it differs significantly (p < 0.05). Gibberish has:
    - lower information content (compression) and lower conditional character entropy;
    - more repeated and tripled characters and words;
    - more positional bias of characters within lines and of words within 200-word sections;
    - **positive autocorrelation of word lengths** (Moran's I; "short-short-long-long" rather than alternating);
    - a weaker fit to Zipf's law.
  - The VMS "plausibly resembles meaningful text for 38 out of 42 metrics, while it plausibly resembles gibberish for 41 out of 42".
  - A random forest classified all 5 VMS samples as closer to gibberish, "albeit with low confidence". The ten most important features were charbias_mean, wordbias_mean, wordbias_skew, wordbias_std, compression, repeated_words, repeated_chars, charbias_words_skew, charbias_std and wordlen_autocorr.
  - Participants reported copying and modifying earlier words, i.e. intuitive self-citation, and self-correcting ("realize they had not written any short words recently"), which the authors link to the positive autocorrelation.
  - Their key methodological claim: "to prove that the VMS is meaningful… we must show that it is less random than human-produced gibberish, not simply that it is less random than rolling dice."
  - Data and protocol are public. — [paper PDF](https://ceur-ws.org/Vol-3313/paper4.pdf); [GitHub danielgaskell/voynich](https://github.com/danielgaskell/voynich)
- **Status:** Bowern & Lindemann's 2021 review was "not, at this stage, persuaded by any of the arguments in favor of Voynich being gibberish", because gibberish does not explain the higher-level document structure. — [review PDF](https://alumniacademy.yale.edu/sites/default/files/2021-07/The%20Linguistics%20of%20the%20Voynich%20Manuscript.pdf). The companion paper "Enciphered after all?" says word-level predictability is not conclusive. — [CEUR Vol-3313](https://ceur-ws.org/Vol-3313/paper6.pdf). The debate is unresolved.

**Rohonc Codex**
- The hoax hypothesis dates to Károly Szabó (1866), who named Sámuel Literáti Nemes as the forger. No evidence specifically links the codex to Nemes. The codex has about 100 frequently used signs plus several hundred that appear only once or twice. — [Wikipedia](https://en.wikipedia.org/wiki/Rohonc_Codex). See also Láng, "Why don't we decipher an outdated cipher system? The Codex of Rohonc," Cryptologia 34 (2010) 115–144 (cited there). No decisive statistical hoax test was found. Unresolved.

**D'Agapeyeff cipher (1939)**
- The index of coincidence is 1.812 when the digits are taken in horizontal pairs, but the letter-frequency distribution is too flat for a 196-character English message. D'Agapeyeff reportedly admitted he had forgotten how he encrypted it. — [Wikipedia](https://en.wikipedia.org/wiki/D%27Agapeyeff_cipher)
- The "encipherment error" theory rests on demonstrable errors in the same book. Its worked Polybius example mis-encodes "E" as "BE" instead of "CE". Its double-transposition section appears to be copied from Kerckhoffs with a technical flaw. — [Wikipedia](https://en.wikipedia.org/wiki/D%27Agapeyeff_cipher); [Schmeh 2017](https://scienceblogs.de/klausis-krypto-kolumne/2017/06/18/a-famous-unsolved-crypto-mystery-the-dagapeyeff-cryptogram/2/); [Cipher Mysteries](https://ciphermysteries.com/?p=5314)
- The lesson is that an author's documented error rate elsewhere is used as a prior for errors in the challenge text. Unsolved.

**Kryptos K4**
- Journalists Jarett Kobek and Richard Byrne derived the K4 plaintext in September 2025 from copies of Sanborn's 1990 documents in the Smithsonian's Archives of American Art. The Smithsonian sealed the material until 2075. Sanborn's archive sold for $963,000. Sanborn and RR Auction maintain that K4 is "discovered, not solved", because the encryption method is still unknown. — [Scientific American](https://www.scientificamerican.com/article/a-solution-to-the-cias-kryptos-code-is-found-after-35-years/); [RR Auction](https://content.rrauction.com/kryptos-k4-discovered-not-solved-heres-what-actually-happened/); [WBUR](https://www.wbur.org/news/2025/11/24/kryptos-sculpture-cia-headquarters-decipher-boston-auction)
- K4 was confirmed genuine by provenance, not by statistics.

**Ricky McCormick notes (1999)**
- The FBI's Cryptanalysis and Racketeering Records Unit and the American Cryptogram Association both failed. "Standard routes of cryptanalysis seem to have hit brick walls." Family members said he "couldn't spell anything, just scribble". Theories include a medication list or a personal shorthand. — [Wikipedia](https://en.wikipedia.org/wiki/Ricky_McCormick%27s_encrypted_notes); [FBI](https://www.fbi.gov/news/stories/help-solve-an-open-murder-case-part-2)
- No published statistical hoax or meaningless-text test was found. Unresolved.

**Somerton Man / Tamam Shud code. This is the closest precedent for comparing a cipher with human "random" production.**
- University of Adelaide student projects (Derek Abbott) collected random-letter samples from people. The 2009 report has 37 sober samples of about 50 letters each and 18 samples from people who had been drinking. People found the task hard: some took over 5 minutes, and a few wrote whole words.
- Findings:
  - Random letters from sober subjects over-use R, S and A. Those from intoxicated subjects show unusually high Z. The code has one R, two S and no Z.
  - English initial-letter frequencies show "a big similarity" to the code.
  - First-order Markov "HMMER" scores, log2(P_model / 26^−44), are +23.32 for English initials (second order +24.18), Italian +13.43, Spanish −0.78 and German −32.79. Playfair and Vigenère encryptions of English score −20.01 and −25.00.
- The conclusion: an initialism of English is "much more likely" than random writing. It is "highly unlikely" the writer was intoxicated. The comparisons were visual, with no formal significance test. — [Final report 2009](https://www.eleceng.adelaide.edu.au/personal/dabbott/wiki/index.php/Final_report_2009:_Who_killed_the_Somerton_man%3F)
- The 2010 report gives 46 samples (23 sober and 23 intoxicated), but also says 45 in another place, so it is internally inconsistent. In both groups no letter fell below 1% frequency. — [Final report 2010](https://www.eleceng.adelaide.edu.au/personal/dabbott/wiki/index.php/Final_Report_2010); [Cipher cross-off list](https://www.eleceng.adelaide.edu.au/personal/dabbott/wiki/index.php/Cipher_Cross-off_List)
- The code is still unsolved.

**Zodiac Z408 / Z340 / Z13 / Z32. A hoax test that was later vindicated.**
- **Raddum & Sýs (2010), Tatra Mt. Math. Publ. 45:75–91.**
  - In the solved Z408, the homophones for a letter appear in **cyclic order**: "each symbol is used once before starting over again". This is a human encoder's habit of balancing homophone use.
  - They defined an n-cycle as a set of symbols whose occurrences follow a strict repeating order, and counted cycles in Z340: 90 2-cycles.
  - In 10,000 shuffles of Z340's own symbols, the mean count was 34.9 2-cycles (16.0 3-cycles, 4.2 4-cycles, 0.6 5-cycles). The maximum was 79, and no shuffle reached 90.
  - A perfect 2-cycle between two of the only four symbols that occur 7 times has chance probability 0.5%.
  - They concluded Z340 "is not just a random collection of ciphertext symbols."
  - — [Raddum & Sýs PDF](https://reference-global.com/download/article/10.2478/v10127-010-0007-8.pdf)
- **Resolution:** Oranchak, Blake and Van Eycke solved Z340 in December 2020 as a transposition plus homophonic substitution cipher. The period-19 transposition was found partly through bigram-repeat analysis, credited to forum user "daikon" and to Van Eycke. The FBI validated the solution. — [arXiv 2403.17350](https://arxiv.org/abs/2403.17350v1); [The Register](https://www.theregister.com/2020/12/12/zodiac_killers_cipher_solved/). Homophone cycles are "largely absent" from Z340 compared with Z408. — [Cipher Mysteries](https://ciphermysteries.com/?p=9305)
- Z13 and Z32: "They're both too short to have a unique solution" (Sam Blake, on a 2021 claimed solution). — [Discover](https://www.discovermagazine.com/how-mathematicians-cracked-the-zodiac-killers-cipher-43137)

### Inferences
- **The common pattern is to test against human-faking nulls, not uniform-random nulls.** Gaskell & Bowern (human gibberish), the Adelaide students (human random letters) and Raddum & Sýs (encoder-habit cycles against shuffles) each built a null closer to "what a person would do". The Beale project's fitted "eye drifting down a page" model already follows this logic. The gap is that nobody has compared Beale B1 or B3 with experimental data on human number production.
- **Zipf's law, "non-randomness" and serial structure are not diagnostic.** Rugg & Taylor and Gaskell & Bowern both showed that human or mechanical gibberish reproduces them. The strongest anti-hoax evidence in the Voynich case is a feature fabrication would not produce: section-specific keyword clustering, measured as information against a shuffled baseline. For Beale the analogue would be structure tied to the claimed plaintext, for example B3's described 30 names and residences, which a fabricator would not create.
- **Encoder-habit statistics such as homophone cycling are evidence for genuineness when present.** Z408 shows that a real homophonic encoder leaves cycling traces. B2 is a genuine homophonic book cipher in which many word numbers code the same letter. It may therefore show measurable homophone-selection habits (cycling, reuse, nearest-unused choice) that a fabricated B3 would lack, or would show in the wrong "space".
- The Gaskell–Bowern finding of positive autocorrelation of word lengths parallels B3's strong serial correlation of magnitudes. Both are "local drift" signatures of improvised production.

### Gaps
- Not read in full: Schinner 2007, Rugg & Taylor 2016, Timm & Schinner 2019/2020 (paywalled Cryptologia). Their exact quantitative tests, such as Schinner's random-walk exponent and Timm's similarity-against-distance curves, are not reproduced here.
- No statistical hoax test was found for the Shugborough inscription (presumably far too short), the McCormick notes or the Rohonc Codex. The Király & Tokai (2018) Rohonc paper did not surface in searches.
- Dorabella: a search summary mentions a 2021-era Leeds machine-learning study on simulated 87-character cryptograms, and a counter-study arguing non-random patterns oppose the hoax view. Neither primary source was identified or verified.

---

## Q2. Human random-number generation (RNG): signatures and indices, with formulas

### Takeaway
Human sequences show five robust signatures:
1. **Repetition avoidance**, both immediate and at short lags.
2. **Cycling**: using whatever has not appeared recently, so the full set is completed too fast.
3. **Over-equalization** of response frequencies in short windows.
4. **Seriation**: an excess of adjacent (±1) steps and stereotyped pairs.
5. **Digit and number preferences**: 7, small digits, avoidance of 0 and 5.

In the largest validation to date (Angelike & Musch 2024: 830 people and 830 atmospheric-noise sequences of 200 digits), the best single discriminators were the **phi index at block 4 (0.96 correct classification)**, the **median repetition gap (0.94)**, **averaged algorithmic complexity (0.88–0.94)** and the **coupon score (0.92)**. Adjacency, turning points and runs were nearly useless (0.44–0.59). A three-parameter softmax choice model (repetition ε, distance δ, cycling β) fits human sequences well enough that phi, coupon and gap no longer separate model output from human output.

### Cited Findings

**Classic literature (as summarized in the primary papers read)**
- Wagenaar (1972, Psychological Bulletin) criticized the heterogeneity of methods. A minority of subjects show positive recency instead of the usual negative recency. — [Falk & Konold 1997](https://srri.umass.edu/sites/srri/files/FalkKonold1997/index.pdf); [Angelike & Musch 2024](https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-73490)
- **Excess alternation (Falk & Konold 1997, Psychological Review 104(2):301–318).** For binary sequences, P(A) = (r − 1)/(n − 1), where r is the number of runs. The expected value for a random sequence is 0.5. The P(A) generated or judged "most random" is about **0.6** across many studies; the study-level values in their Table 1 range from .60 to .65, with one at .7–.8. Perceived randomness tracks encoding difficulty, i.e. algorithmic complexity. — [PDF](https://srri.umass.edu/sites/srri/files/FalkKonold1997/index.pdf)
- **Rapoport & Budescu (1997), "Randomization in individual choice behavior," Psychological Review 104(3):603–617.** A model of human randomization, with closed-form expressions for the major test statistics, supported by 3 experiments with 2 or 3 equiprobable alternatives. — [DOI 10.1037/0033-295X.104.3.603](https://doi.org/10.1037/0033-295X.104.3.603) (abstract fragment only)
- **Digit preference.**
  - Kubovy & Psotka (1976, JEP:HPP 2(2):291–294): 558 people asked for the first digit 0–9 that came to mind; **28.4% chose 7** (chance is 10%). When 7 was mentioned as an example, its share fell to 16.6%. Asked for a number in the 20s, 27.7% chose 27; asked for one in the 70s, only 15.5% chose 77. — [PDF](https://gwern.net/doc/psychology/cognitive-bias/1976-kubovy.pdf)
  - Mosimann, Wiseman & Edelman (1995): across 8,280 made-up digits, the preference ranking was **1, 2, 3, 6, 4, 9, 7, 0, 8, 5**. — [Accountability in Research 4(1):31–55](https://doi.org/10.1080/08989629508573866), via [NEICON abstract](https://arch.neicon.ru/xmlui/handle/123456789/3636606)
- **Small-number bias.** Loetscher & Brugger (2007, Exp. Brain Res. 180:655–665) reanalysed 16 "mental dice" datasets (66 responses from 1–6). The small-number bias was present in every dataset and significant in 6. It correlated with leftward bias on a number-line bisection task ("pseudoneglect in number space"). — [RERO](https://doc.rero.ch/record/315154). Adults prefer small numbers when choosing 1–10, while children aged 8–11 prefer large ones. — [Towse, Loetscher & Brugger 2014](https://frontiersin.org/articles/10.3389/fpsyg.2014.00019/full)
- **Digit experiments summarized by Beber & Scacco (2012).**
  - Chapanis (1953): 13 subjects each wrote at least 2,520 digits. All avoided repeats (11, 111, 101). They preferred descending series (987) but not ascending ones, and choices were autocorrelated to the 4th order.
  - Rath (1966): 20 students each wrote 2,500 digits. They preferred 1–3 over 5, 7, 8, 9 and 0, avoided repeated pairs, showed an excess of adjacent pairs (12, 23) and a deficit of "distant" pairs.
  - Boland & Hutchinson (2000): of 458 students writing 25 digits each, 70% never repeated a digit, against 8% expected for a random generator (0.9^24 ≈ 0.08).
  - Monetary incentives did not remove these biases.
  - — [Beber & Scacco PDF, pp. 218–219](https://cambridge.org/core/journals/political-analysis/article/what-the-numbers-say-a-digitbased-test-for-election-fraud/AD86EEBC2F199E2C8A2FD36BD3799DF9)
- **Factor structure.**
  - Ginsburg & Karpiuk (1994) proposed 10 measures: coupon, gap, poker, runs, cluster ratio, RNG, digram repetitions, repetitions, series, and variance of digits. Principal components gave **cycling, seriation and repetition**.
  - Towse & Neil (1998) dropped the redundant measures and added phi, redundancy R, TPI and adjacency. They obtained four components: **"equality of response usage"** (coupon, median gap), **"short repetitions"** (lags 1–3), **"prepotent associates"** (stereotyped pairs, seriation) and **"long repetitions"** (lag ≥ 4).
  - — [Angelike & Musch 2024, p. 7832–7833](https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-73490)
- The RgCalc software implements the corrected Evans RNG formula; the 1998 article contained a typographical error. — [Towse RGCalc page](https://www.lancaster.ac.uk/staff/towse/rgcpage.html)

**Index definitions: exact implementations from randseqR (Oomens et al. 2021), which follows Towse & Neil (1998).** Source: [randseqR ClassicRNG.R](https://rdrr.io/github/FredHasselman/randseqR/src/R/ClassicRNG.R); [Oomens et al. 2021, Front. Psychol. 12:629012](https://www.frontiersin.org/articles/10.3389/fpsyg.2021.629012/full)

Notation: N is the sequence length, K is the alphabet size, n_i is the count of response i, and n_ij is the count of ordered pair (i, j) at the given lag.

- **Evans RNG index (lag 1)**, the "first-order" transition inequality: `RNG = 100 · Σ_ij n_ij ln n_ij / Σ_i n_i ln n_i`. It runs from 0 (equal transition probabilities) to 100 (deterministic transitions). **RNG2** is the same formula with pairs at lag 2.
- **Redundancy R**, "zero-order" frequency inequality: `R = 100 · (1 − [log2 N − (1/N) Σ_i n_i log2 n_i] / log2 K)`. It is 0 when all responses are equally used and 100 for a single repeated response.
- **Null-score quotient**: `NSQ = 100 · (number of possible lag-1 pairs that never occur) / (K² − 1)`.
- **Coupon score**: scan forward until all K responses have appeared, record that wait, restart, and average the waits. It can only be interpreted against a random baseline. Humans complete the set too fast.
- **Repetition gap**: for each value v, take the differences between successive positions of v. Report the median, mean and mode of all gaps. Humans show inflated gaps, i.e. they avoid recent reuse.
- **Adjacency**: `100 · #(diff = +1)/N`, and likewise for −1; the combined score is their sum. The random expectation is (number of possible adjacent pairs)/(number of all pairs). For non-circular ±1 adjacency this is 2(K−1)/K², which is 19.8% for K = 9 (my derivation from that definition).
- **Turning-point index**: `TPI = 100 · (observed peaks + troughs) / (2/3 · (N − 2))`. Random sequences give about 90–100 (Angelike & Musch, citing Oomens).
- **Runs**: the variance of the lengths of ascending (and, in randseqR, descending) phases.
- **Phi index (orders A = 2…7, or up to 10)**:
  - For every window of length A, classify it as "same ends" (first symbol equals last symbol) or "different ends". Observed counts are a1 (same) and a2 (different).
  - Expected counts a3 and a4 come from the frequencies of the lower-order sub-patterns: `exp = freq(first A−1) · freq(last A−1) / freq(middle A−2)`.
  - Then compute a 2×2 chi-square and `phi(A) = s · 100 · √(χ² / (K · N))`, with s = −1 if a2 > a4, else +1.
  - Negative values mean too few repetitions at distance A−1. randseqR centers TPI and phi at 0.
- **Block entropy** (k-grams, k = 2…10), **averaged algorithmic complexity** (CTM, R package `acss`, k ≤ 10), the **Block Decomposition Method** and **LZ76/gzip** are described in Angelike & Musch (2024). — [paper](https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-73490)

**Validation results (Angelike & Musch 2024, Behavior Research Methods 56:7831–7848)**
- Design: 830 online participants, each producing 200 digits from 1–9 on a 3×3 keypad at 1.5 s per response, with incentives. These were compared with 830 atmospheric-noise sequences from random.org, using bootstrapped logistic classification.
- Overall: mean correct classification 0.78 (range 0.44–0.96).
- Best single measures: phi index (0.63–0.96, best at block 4); median repetition gap (0.94); coupon score (0.92); averaged algorithmic complexity (0.88–0.94).
- BDM was good at block sizes 7–10 (0.80–0.93) and 2–4 (0.79–0.89) but poor at 5–6 (0.60, 0.46).
- Block entropy was best at k = 2–4 (up to 0.89) and needs 100 or more items. LZ76 reached 0.73; compressors peaked at about 0.60–0.70.
- Runs, redundancy, TPI and adjacency scored only 0.44–0.59.
- **Short-window over-equalization:** in the first 20 digits the redundancy index classified at 0.78, because humans are *too even*. This vanished over 200 digits (0.44).
- **Direction warning:** humans scored *higher* averaged algorithmic complexity than true random sequences at short blocks, because cycling makes every window contain distinct symbols.
- Even participants with stochastics training stayed significantly less random than noise.
- Data and code: [OSF xwzup](https://osf.io/xwzup/). — [paper](https://doi.org/10.3758/s13428-024-02456-7); [open repository copy](https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-73490)

**Generative model of human RNG (Angelike & Musch 2025, PLOS ONE 20(5):e0324870)**
- `P(next = i) = exp(ε·r_i + δ·d_i + β·log2 g_i) / Σ_j exp(ε·r_j + δ·d_j + β·log2 g_j)`, where:
  - r_i = 1 if i repeats the previous response;
  - d_i is the distance from the previous response (Euclidean on the keypad, or numeric difference on a line);
  - g_i is the number of steps since i was last used (reset to 1 on use, and all values start at 1).
- It extends the 2-parameter model of Yousif et al. (repetition plus side-switching).
- Hierarchical Bayesian fit to the 830 sequences. Group means: **ε = −0.41** [−0.53, −0.29], SD 1.48 (repetition avoidance); **δ = −0.32** [−0.36, −0.27], SD 0.69 (preference for near or adjacent numbers); **β = 0.77** [0.74, 0.79], SD 0.37 (cycling, the dominant bias).
- Next-choice prediction accuracy: 26.48% against 14.09% for the 2-parameter model and 11.1% chance.
- Discriminability of the 3-parameter model's simulated sequences from real human sequences: phi 67.6%, block entropy 71.6%, coupon 54.3%, mean gap 54.8%. For random permutations of the human sequences the figures are 99.1%, 92.6%, 96.4% and 94.7%.
- Code: [OSF sygdu](https://osf.io/sygdu/). — [paper](https://doi.org/10.1371/journal.pone.0324870); [repository copy](https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-78939)
- **Pattern-based prediction (Schulz, Schmalbach, Brugger & Witt 2012, PLOS ONE 7(7):e41531).** 20 subjects each produced 2 × 300 digits (1–9) at 1 Hz. A codebook from one series predicted the next item of the other at 27% (h = 7), against 11% chance. The foreign sequence was identified up to 88% of the time. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3402418/)

**Public human datasets usable as comparison corpora**
- Angelike & Musch 2024: 830 × 200 digits from 1–9 (CC-BY). — [OSF xwzup](https://osf.io/xwzup/)
- `casnet` R package, dataset `RNG`: 242 participants × 100 numbers from 1–9, from Oomens et al. 2015. — [rdrr.io](https://rdrr.io/github/FredHasselman/casnet/man/RNG.html)
- Gaskell & Bowern human gibberish texts. — [GitHub](https://github.com/danielgaskell/voynich)

### Inferences
- **Mapping the RNG literature onto the project's B3 findings:**

| B3 finding | RNG signature it matches |
|---|---|
| "avoids reusing recent numbers" | inflated repetition gap / negative phi (repetition component) |
| only 2 repeated consecutive pairs, against 47 in B2 | low digram repetition (Ginsburg–Karpiuk "digram repetitions"; RNG/NSQ family) |
| strong serial correlation and drift, and long rising runs | seriation / "prepotent associates", plus Chapanis-type higher-order autocorrelation |

  Not yet tested (the index families the project lists as already done are excluded):
  - **cycling** (coupon score, the β parameter);
  - **short-window over-equalization** (left-tail redundancy in 20-item windows);
  - **phi at orders 2–7**;
  - **block entropy and algorithmic complexity**;
  - **digit-preference templates** (7, 1–3, avoidance of 0 and 5).
- **Alphabet size.** Every validated index assumes K ≈ 9–10. B3's values span hundreds of possibilities, so coupon, NSQ and RNG are degenerate on raw values. Practical reductions, each analyzed separately:
  1. the **last-digit stream** (K = 10);
  2. the **hundreds-block stream** (K ≈ 10);
  3. **rank bins of equal occupancy** (K = 9);
  4. **raw values only for gap-based statistics** (repetition gap, phi via the same-ends rule, the cycling β with g_i measured per value).
- **Comparing indices across datasets with different K.** Express each B1, B2 or B3 index as a z-score against its own shuffle null or genuine-encoder simulation. Do the same for every human sequence in the Angelike–Musch data and for every noise sequence, then compare the standardized effect sizes. This gives "how human-like" without needing matched alphabets.

### Gaps
- Not read directly: Towse & Neil 1998, Ginsburg & Karpiuk 1994, Nickerson 2002, Brugger 1997 and Evans 1978 (Springer paywall). Formulas above come from randseqR source and from Angelike & Musch's descriptions. Towse & Neil's exact phi normalization in RgCalc may differ slightly from randseqR, which "makes small alterations… to smooth the output".
- I recalled, but did not verify, a limited-memory "window" mechanism in the Rapoport & Budescu 1997 model.
- **No public dataset of humans making up multi-digit numbers in sequence** was found, i.e. nothing like a "write 600 numbers between 1 and 1000" task. The Mosimann 1995 lottery data (90 three-digit numbers per subject) and the Diekmann 2007 fabricated coefficients do not appear to be public.

---

## Q3. Data-fabrication forensics: methods, exact signatures, and fit to integer sequences like Beale

### Takeaway
Forensic statistics finds fabrication through four families of signal:
1. **Terminal-digit non-uniformity** (Mosimann; Beber & Scacco).
2. **Pair structure in the last two digits**: too few repeats, too many adjacent digits, too few distant pairs (Beber & Scacco; Rath).
3. **Underdispersion or "too much similarity"** across groups or windows (Fisher on Mendel; Simonsohn; Carlisle), together with **duplication** (Stapel; the Ariely Calibri/Cambria twins) and **value bunching** (Data Colada 77).
4. **Generator artifacts**: Excel RANDBETWEEN uniformity, missing rounding, hard caps.

Benford's law for first digits is weak for this purpose: higher-order digits converge to uniform, and Beber & Scacco built their test on last digits instead. Hartgerink et al. found variance-based and multivariate tests outperformed digit tests on experimentally fabricated data. Families 2, 3 and parts of 4 have not, to my knowledge, been applied to Beale.

### Cited Findings
- **Beber & Scacco (2012), Political Analysis 20(2):211–234, DOI 10.1093/pan/mps003.**
  - Four predictions for fabricated counts: (1) last digits are non-uniform; (2) repetitions are too few; (3) adjacent digit pairs are too many; (4) distant pairs are too few.
  - Exact null for the last and second-to-last digits, placing numerals on a circle so the distance from 7 to 1 is 4: distance 0 has probability **1/b (10%)**, distance 1 has **2/b (20%)**, and distance > 1 has **(b−3)/b (70%)**. This holds whatever the distribution of the penultimate digit, as long as last digits are uniform and independent.
  - Expected immediate repetitions of the last digit in a series of N draws: **(N−1)/b**.
  - Last digits are uniform for most count distributions except those with SD below about 10, or tightly clustered or capped data.
  - Confidence bounds come from simulation, with chi-square on the last-digit frequencies.
  - Results: Sweden 2002 was clean. Nigeria 2003 and Senegal 2007 were flagged; Nigeria showed an excess of 0s.
  - — [Cambridge](https://cambridge.org/core/journals/political-analysis/article/what-the-numbers-say-a-digitbased-test-for-election-fraud/AD86EEBC2F199E2C8A2FD36BD3799DF9)
  - Critiques: Mebane questions the test's usefulness. — [Mebane APSA 2013](https://public.websites.umich.edu/~wmebane/apsa13.pdf). A latent-class reanalysis exists. — [Medzihorsky, Political Analysis](https://www.cambridge.org/core/journals/political-analysis/article/abs/election-fraud-a-latent-class-framework-for-digitbased-tests/047BDA1F6D2A82474908DABCF8DDA119)
- **Mosimann et al.**
  - (1995) "Data fabrication: can people generate random digits?" Conscious effort does not guarantee uniform "error digits" (the rightmost digits). Performance on one digit position did not predict performance on another. Neither scientific training nor statistics coursework predicted success. Zero was avoided in the leftmost and rightmost positions but common in the middle position.
  - (2002) "Terminal digits and the examination of questioned data": the US Office of Research Integrity (ORI) uses rightmost-digit chi-square tests. In admitted fabrication cases the trailing digits were non-uniform while genuine data from the same studies were uniform.
  - — [Beber & Scacco summary](https://cambridge.org/core/journals/political-analysis/article/what-the-numbers-say-a-digitbased-test-for-election-fraud/AD86EEBC2F199E2C8A2FD36BD3799DF9); [ORI "Check rightmost digits"](https://ori.hhs.gov/statistical-forensics-check)
- **Diekmann (2007).** 37 students fabricated four-digit regression coefficients, and their last digits deviated significantly from expectation, while published AJS coefficients did not. Benford's expected last-digit frequencies for four-digit numbers range only from .09982 to .10018. — [Beber & Scacco fn 22](https://cambridge.org/core/journals/political-analysis/article/what-the-numbers-say-a-digitbased-test-for-election-fraud/AD86EEBC2F199E2C8A2FD36BD3799DF9)
- **Simonsohn (2013), "Just post it," Psychological Science 24(10):1875–1888.** Fabricated studies showed standard deviations across conditions "too similar to have originated from random samples (p = .013)". Significance came from simulating samples with the reported means and SDs. Both papers were retracted. — [SAGE](https://journals.sagepub.com/doi/abs/10.1177/0956797613480366); [BITSS summary](https://bitss.org/just-post-it-the-lesson-from-two-cases-of-fabricated-data-detected-by-statistics-alone-by-uri-simonsohn). Data Colada traces the "excessive similarity" principle to Fisher's analysis of Mendel's data, which "lacked sampling error". — [Data Colada](https://datacolada.org/?p=559)
- **Number-bunching (Data Colada [77], 2019).**
  - The statistic is the average frequency, **AF = Σ f_i² / Σ f_i**, where f_i is the count of each distinct value.
  - Null: shuffle the decimal or last-digit parts across observations, which keeps the overall distribution and the digit distribution, and recompute AF many times.
  - Hand-sanitizer study, Study 2: about 23 in 10,000 shuffles bunched as much as the data. Study 3: fewer than 1 in a million.
  - Decimal-value frequencies correlated at r = .54 across two studies that should have been independent. The paper was retracted. — [Data Colada 77](https://datacolada.org/77)
- **The Ariely insurance case (Data Colada [98], 2021). This is the "Excel" case.**
  - Time-2 miles driven were indistinguishable from uniform on 0–50,000 (Kolmogorov–Smirnov p = .84 for car 1, p > .78 for all four cars). Nobody exceeded 50,000; the maximum was 49,997.
  - The baseline data heap on multiples of 100 and 1,000, but the Time-2 data do not: "random number generators don't round".
  - Exactly half the baseline rows are in Calibri and half in Cambria (6,744 each). Each Calibri row has a Cambria "twin" that is higher by less than 1,000 miles, apparently made by adding RANDBETWEEN(0,1000). In 1 million conservative simulations, none reached that similarity.
  - — [Data Colada 98](https://datacolada.org/98)
- **Carlisle (2017), Anaesthesia 72(8):944–952.**
  - Data: 72,261 baseline means of 29,789 variables from 5,087 RCTs.
  - Under true randomization, baseline-difference p-values should be uniform. They were combined per trial with Stouffer's method, Z = Σ z_i / √k.
  - Among unretracted trials, 763/5,015 (15.2%) had a trial p within 0.05 of 0 or 1, against 10% expected. Among retracted trials the figure was 31/72 (43%).
  - Carlisle noted that error, correlation and stratification also contribute. — [PubMed](https://pubmed.ncbi.nlm.nih.gov/28580651/); [Brown's reproduction](https://steamtraen.blogspot.com/2017/06/exploring-john-carlisles-bombshell.html)
  - The method assumes independent variables. — [Tausk 2022](https://pdf.arxiv.org/pdf/2209.00131). Rounding distorts it. — [CRAN reappraised vignette](https://cran.r-project.org/web/packages/reappraised/vignettes/reappraised.html)
- **Stapel.** In a retracted Ruys & Stapel (2008) table, **15 of 32 "M (SD)" cells duplicate another cell**; "0.87 (0.74)" appears three times. Exact duplicates are "extremely rare" under sampling. Detection came first from junior whistleblowers, followed by the Levelt Committee's statistical checks. — [Hartgerink & Wicherts review](https://zenodo.org/records/276035/files/main.pdf). Stapel's data rejected random sampling at p < .000025. — [Data Colada](https://datacolada.org/?p=559)
- **Hartgerink, Voelkel, Wicherts & van Assen**, "Detection of data fabrication using statistical tools".
  - Design: 21 genuine Many Labs 3 Stroop datasets against 28 fabricated by recruited researchers.
  - Variance analyses, effect sizes and multivariate associations were valuable. The "reversed Fisher method" performed poorly.
  - The authors warn against automated use, because fabricated data can be irregular in one respect but not another, and they **recommend comparing suspect data with genuine data on the same topic**. — [Tilburg record](https://research.tilburguniversity.edu/en/publications/detection-of-data-fabrication-using-statistical-tools/) (abstract only)
- **Limits of Benford's law.**
  - Beber & Scacco chose last digits because fabricators control leading digits for substantive reasons, and higher-order Benford digits converge to uniform.
  - For Beale, Wase (2020/21) found that B1 and B3 deviate from Benford more than B2 does. — [BL record](https://eld.bl.uk/catalog/100132054474_0x000001)
  - holarchic's simulation found Benford and last-digit tests "don't separate the ciphers". — [GitHub david-fitzgerald/beale-ciphers](https://github.com/david-fitzgerald/beale-ciphers)

### Inferences (fit to Beale integer sequences)
- **Applicable as is:**
  - Beber–Scacco pair tests on two kinds of digit pair, analyzed separately:
    - (a) *within* each number of 10 or more: the tens and units digits;
    - (b) *between* consecutive numbers: last digit to last digit.
  - AF number-bunching.
  - Underdispersion tests across windows.
  - Duplication and near-duplication search.
- **Applicable with caution:**
  - Digit tests should use a null simulated from a genuine-encoder model, not uniformity. A genuine book cipher's numbers are positions of words with a given initial letter in the key text, and B3's established crowding into x10–x19 already makes the tens digit non-uniform.
- **Weak:** Benford first-digit tests (already done by others).

### Gaps
- Al-Marzouki et al. (2005, BMJ, "Are these data real?") did not surface in searches. Its variance-comparison and digit-preference methods are described here only from memory, so I have not reported specific numbers.
- Carlisle's 2012 Fujii analysis, with its reportedly astronomically small probability, was not verified.
- The Levelt / Noort / Drenth Stapel report was not read directly.
- Deckert, Myagkov & Ordeshook's 2011 critique of second-digit Benford tests was not retrieved.

---

## Q4. Has anyone applied human-RNG indices or fabrication forensics to the Beale ciphers or other ciphers?

### Takeaway
**No.** No published or informal analysis applies the Towse–Neil / Ginsburg–Karpiuk index battery (RNG, phi, coupon, repetition gap), the Angelike–Musch choice model, Beber–Scacco pair tests, AF bunching or Carlisle- or Simonsohn-style underdispersion tests to B1 or B3. The closest Beale work is digit-level (Wase's Benford test; Campanelli 2022; last digits), run-based (Jarlve's incremental-run σ) or model-based (holarchic's seven fabrication simulations, including a crude "human-style random numbers" model). Among other ciphers, only three works compare against human-produced or encoder-habit nulls: the Somerton Man students (human random letters), Gaskell & Bowern (human gibberish) and Raddum & Sýs (homophone-cycling statistics).

### Cited Findings
- **Wase (2020 HistoCrypt; 2021 Cryptologia).** All three ciphers deviate from Benford, with B2 deviating less than B1 and B3. The uncracked ciphers do not seem to come from the same distribution as B2, though they might share one with each other. — [BL record](https://eld.bl.uk/catalog/100132054474_0x000001); [Benford Online Bibliography](https://www.benfordonline.net/fullreference/2242)
- **Campanelli**, "A Statistical Cryptanalysis of the Beale Ciphers," Cryptologia 47(5):466–473 (online 2022). The test statistics were not accessed (paywalled). — [DOI](https://doi.org/10.1080/01611194.2022.2116614)
- **Wassmer (2024, IACR ePrint 2024/695).** Argues the ciphers were designed to have no intelligible message, using positional correlations with the Declaration of Independence (DoI) and the pamphlet, not human-RNG statistics. Not peer reviewed. — [ePrint](https://eprint.iacr.org/2024/695)
- **Jarlve, via Pelling (2018).** Significance of incremental runs against shuffles: B1 4.61σ, B2 2.72σ, B3 9.86σ.
  - B3 has two seven-long and two six-long increasing runs, but its longest decreasing runs are only 6 and 5 long.
  - Applying B3's indices to the DoI gives no Gillogly-type alphabetic strings.
  - An 18-symbol pattern that repeats in B3 was shown by Oranchak's shuffles to be non-significant: such repeats occur about 1.5 times per shuffle on average.
  - — [Cipher Mysteries](https://ciphermysteries.com/2018/11/18/usage-patterns-in-the-beale-ciphers)
- **holarchic (David Fitzgerald), GitHub, "Complete (February 2026)", not peer reviewed.**
  - Seven fabrication models, including "Human-style random numbers with round-number and other biases" and sequential forward scanning of the DoI with a reset probability.
  - Serial correlation: B2 0.04, B1 0.25, B3 0.62. Distinct ratios: B2 about 24%, B1 57%, B3 43%.
  - Only the scanning models produce positive serial correlation.
  - Fatigue (serial correlation rising across quarters): B1 p < 0.001, B3 p < 0.0001.
  - Bayes factor for hoax, B3: about 150 to 5,400.
  - Benford and last-digit tests do not separate the ciphers.
  - — [GitHub](https://github.com/david-fitzgerald/beale-ciphers)
- Hsieh (2026, Cryptologia 50(5):550–561) closes composite-cipher hypotheses but does not use human-RNG indices. This is per the project's prior notes. — `research_notes/Prior Beale cipher research/academic_government_literature.md`
- **Other ciphers:** see Q1 for the Adelaide random-letter samples (Somerton), Gaskell & Bowern (Voynich gibberish) and Raddum & Sýs (Zodiac cycles). In the Raddum & Sýs case, the cycle test correctly predicted genuineness before the 2020 solution.

### Inferences
- The project's existing B3 findings (repetition avoidance, few repeated pairs, rising runs, drift, x10–x19 crowding) are informally the human-RNG signatures. No one has yet **quantified them with the validated indices and benchmarked them against human experimental data**, which is where a novel contribution lies.
- holarchic's "human-style random" model (round-number biases) is not the empirically fitted human model. Substituting the Angelike–Musch ε/δ/β model, possibly combined with the project's page-drift model, would be a stronger "human free generation" alternative hypothesis.

### Gaps
- Campanelli's and Hammer's exact statistics are unverified (paywalled).
- I could not exclude unpublished forum work, for example on zodiackillersite or the Beale forums, that may have computed RNG-type indices.

---

## Q5. Concrete transferable tests not yet applied to the Beale ciphers

### Takeaway
About a dozen tests can be implemented from the formulas above. Every one should be run on B1, B2 and B3 against **two nulls**: (i) a shuffle of the cipher's own numbers, and (ii) simulations from the project's genuine-encoder and fabrication models. B2 serves as a genuine positive control, following the Hartgerink advice to compare with genuine data. Results should be reported as standardized effect sizes so they can be compared with the Angelike–Musch human data.

### Cited Findings (method sources for each test)
- Index formulas: [randseqR code](https://rdrr.io/github/FredHasselman/randseqR/src/R/ClassicRNG.R)
- Validated rankings and human data: [Angelike & Musch 2024](https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-73490); [OSF xwzup](https://osf.io/xwzup/)
- Choice model: [Angelike & Musch 2025](https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-78939)
- Digit-pair test: [Beber & Scacco 2012](https://cambridge.org/core/journals/political-analysis/article/what-the-numbers-say-a-digitbased-test-for-election-fraud/AD86EEBC2F199E2C8A2FD36BD3799DF9)
- AF bunching: [Data Colada 77](https://datacolada.org/77)
- Underdispersion: [Simonsohn 2013](https://journals.sagepub.com/doi/abs/10.1177/0956797613480366); [Carlisle 2017](https://pubmed.ncbi.nlm.nih.gov/28580651/)
- Cycles: [Raddum & Sýs 2010](https://reference-global.com/download/article/10.2478/v10127-010-0007-8.pdf)
- Partition information: [Montemurro & Zanette 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3689824)
- Gibberish features: [Gaskell & Bowern 2022](https://ceur-ws.org/Vol-3313/paper4.pdf)
- Digit preferences: [Kubovy & Psotka 1976](https://gwern.net/doc/psychology/cognitive-bias/1976-kubovy.pdf); [Mosimann 1995 abstract](https://arch.neicon.ru/xmlui/handle/123456789/3636606)

### Inferences: the test list (my synthesis; ordered by expected value)

1. **Full Towse–Neil battery on reduced streams.**
   - Run randseqR (R) or a port of it on three streams: the last digit (K = 10), the hundreds block (K = 10) and equal-occupancy rank bins (K = 9).
   - Compute R, RNG, RNG2, NSQ, coupon, repetition gap (median, mean, mode), adjacency (±1), TPI, runs and phi(2…7).
   - Priority measures, by Angelike–Musch performance: **phi(4), median repetition gap, coupon**.
   - Prediction if B3 was improvised: negative phi at short orders, a coupon score below the null (cycling), and an inflated median gap. B2 should sit within its key-text null.
2. **Raw-value repetition-gap and phi profile.**
   - On the actual numbers, compute the distribution of gaps between reuses of the same value. Compute phi(A) for A = 2…10 using the same-ends rule on raw values.
   - Compare with the genuine-encoder null, in which reuse frequency depends on how many DoI words start with the target letter.
   - This turns "avoids reusing recent numbers" into a lag profile: is avoidance confined to lags 1–3 ("short repetitions") or extended to lags of 4 or more ("long repetitions")?
3. **Fit the Angelike–Musch softmax model to B3 (and to B1 and B2).**
   - P(i) ∝ exp(ε r_i + δ d_i + β log2 g_i), with d on the numeric line or within the hundreds block, and g counted per value or per bin.
   - Compare the fitted (ε, δ, β) with the human hyperparameters (−0.41, −0.32, 0.77) and with B2.
   - Better, add ε and β terms to the project's "eye drifting down a page" model as a nested test: does adding human-RNG cycling or repetition terms improve held-out likelihood beyond the positional drift?
4. **Beber–Scacco pair tests, two versions.**
   - (a) Within each number of 10 or more, take the tens and units digits. Expected rates are 10% repeated, 20% adjacent (circular) and 70% distant. Because of B3's x10–x19 crowding (tens digit = 1), compute the expectation **conditional on the tens digit**: the units digit should still be uniform.
   - (b) Across consecutive numbers, take last digit to last digit. The expected repeat rate is (N−1)/10.
   - The human prediction is a deficit of repeats, an excess of adjacent pairs and a deficit of distant pairs.
5. **Directional digit-preference template test.**
   - Replace omnibus chi-square with a likelihood-ratio test of uniform last digits against a human template: the Mosimann ranking 1 > 2 > 3 > 6 > 4 > 9 > 7 > 0 > 8 > 5, with 0 avoided in the rightmost position; Kubovy's excess of 7.
   - Also test the "x7 within the decade" effect: do values ending in 7 exceed the null?
   - Directional tests are more powerful than the omnibus last-digit tests already run by Wase and others.
6. **Short-window over-equalization (a Fisher-style "too good to be true" test).**
   - Slide windows of 20–40 numbers over B3. In each, compute the chi-square of hundreds-block usage, or redundancy R. Test the **left tail**: are windows more evenly spread than chance?
   - Angelike & Musch found humans over-equalize in 20-item windows (classification 0.78). The project's drift findings suggest B3 may be locally *clustered* instead. The test discriminates "free human RNG" from "page-scanning" fabrication, which predicts clustering.
7. **Between-window underdispersion (Simonsohn / Carlisle analogue).**
   - Split each cipher into k equal windows. Compute per-window summaries: mean, SD, distinct ratio, last-digit chi-square.
   - Compare the between-window variance of these summaries with the genuine-encoder and fabrication simulations. Combine the per-window p-values with Stouffer and look for clustering near 0 or 1.
8. **AF number-bunching (Data Colada 77).**
   - AF = Σ f_v² / Σ f_v over values v. Null: shuffle the last digits across numbers while keeping the hundreds and tens parts, or simulate from the encoder model.
   - B3's low reuse predicts AF *below* the null (anti-bunching). Measure it relative to B2's AF under the same transform.
9. **Raddum–Sýs cycle count.**
   - Among values occurring at least twice, count pairs (and n-sets) whose occurrences strictly alternate, and compare with 10,000 shuffles.
   - In **B2** (genuine homophonic), cycles among numbers that encode the *same* letter measure Beale's own homophone-selection habit. For instance, the project could test whether B2's 47 repeated pairs reflect reuse of a favorite homophone rather than cycling.
   - In **B3**, apply the test to numbers that decode to the same letter under the DoI, or under the best candidate key. An excess of cycles would indicate a homophone-balancing encoder; their absence is consistent with fabrication.
10. **Block entropy (k = 2–4) and averaged algorithmic complexity (acss/BDM) on the reduced streams.** These are among the best discriminators. Note the direction: human cycling *raises* short-block complexity relative to random.
11. **Gaskell–Bowern feature transfer.**
    - Positive autocorrelation of magnitudes, as Moran's I on the value sequence and on digit lengths. Moran's I is a generalization of the serial correlation the project already has; extend it with a lag profile.
    - The rate of triple repeats.
    - Positional bias of values within printed lines or rows, if the pamphlet's line breaks are recorded.
    - A random-forest classifier trained on simulated genuine encodings against simulated human fabrications, which is the Gaskell–Bowern design with the project's own simulators.
12. **Montemurro–Zanette partition information.**
    - Mutual information between value (or bin) and text segment, minus the shuffled baseline, computed as a function of segment size.
    - A genuine encoding of a list of 30 people and residences should carry plaintext-driven segment structure, such as names recurring. A drifting fabricator produces information at all scales through drift alone. Compare the *shape* of the information-versus-scale curve with B2 and with simulations.
13. **Stapel-style duplicate and near-duplicate search.**
    - Look for repeated k-grams and near-repeats, i.e. subsequences that recur with a constant offset (the Calibri/Cambria "twin + RANDBETWEEN" analogue), assessing significance by shuffles. The Oranchak shuffle showed that the naive 18-gram is not significant.
14. **Benchmarking against human data.**
    - For each index, place B1 and B3 (as standardized z against their own nulls) on the distribution of the 830 Angelike–Musch participants and the 242 casnet participants, each also z-scored against its own shuffles.
    - The question this answers: "Is B3 more or less non-random than a typical person trying to be random?" That is the cipher-world analogue of Gaskell & Bowern's question, "less random than human gibberish?"

**Cautions for the report writer**
- Many indices are correlated: Towse & Neil found four components. Report them grouped by component (equality of usage, short repetitions, prepotent associates, long repetitions) and avoid counting 15 correlated tests as independent evidence.
- Hartgerink's warning applies: fabricators are irregular in some respects only. A null on one test is weak evidence of genuineness.
- Digit tests depend on scope conditions: Beber–Scacco require SD of roughly 10 or more and uncapped distributions. B3's bounded range, set by the size of the key text, and its block crowding must be modeled, not assumed away.

### Gaps
- No experimental human dataset matches the Beale task: sequential invention of about 600 numbers in a range of hundreds, possibly while looking at a numbered page. Benchmarks are only possible through reduced streams such as digits and bins. A purpose-built small experiment ("fabricate a 600-number book cipher from this DoI") would be the decisive comparison, Gaskell–Bowern style, and none exists.
- The exact Towse & Neil (1998) phi formula and the corrected Evans formula as printed in RgCalc were not checked against the original article; randseqR is the implementation used here.
