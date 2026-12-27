# Computational decipherment: state of the art for short, high-multiplicity homophonic and book ciphers (as of Dec 2026)

Scope note: this covers the published NLP, ML and statistical decipherment literature plus the hobbyist and tool ecosystem (AZdecrypt, CrypTool 2, ZKDecrypto). Multiplicity (μ) means distinct cipher symbols divided by ciphertext length. The reference points are B1 μ = 298/520 = 0.57, B3 μ = 263/618 = 0.43 and B2 μ = 180/763 = 0.24. Symbol counts differ slightly between sources because transcriptions differ. Nuhn et al. 2014 give B1 = 299, B3 = 264 and B2 = 182 (abstract) or 185 (results). Kambhatla et al. 2018 give B2 = 180 symbols over 763 tokens.

**Correction to the brief.** The EMNLP 2014 B2 decipherment is by **Nuhn, Schamper and Ney** (RWTH Aachen), not Nuhn and Knight. Nuhn and Knight's EMNLP 2014 paper is "Cipher Type Detection", covered in the last-but-one section.

---

## 1. Bayesian and EM decipherment (Knight, Ravi et al. 2006–2011; Nuhn et al. 2014 on B2): what they found, including the limits on B1 and B3

### Takeaway
Bayesian sampling with a word plus character LM and a sparse channel prior (Ravi and Knight 2011) was the first method to crack Zodiac-408 (97.8%). Beam search with an 8-gram LM (Nuhn, Schamper and Ney 2014) was the first to crack B2 key-free (token error < 5.4%). The same 2014 system produced **no reasonable decipherment of B1 or B3**. The authors said explicitly that they could not tell whether B1 and B3 are "not a homophonic substitution cipher at all" or whether the algorithm is "still not good enough". No later paper reports a key-free result on B1 or B3.

### Cited Findings
**EM (Knight et al. 2006)**
- Knight, Nair, Rathod and Yamada (2006) framed letter substitution, phonetic decipherment and word codes as noisy-channel EM problems, using the Carmel FST toolkit. Error rates "may jump around" as EM iterates, and "with the worse source models, it is better to stop the EM early". Techniques they recommend: random restarts, cubing the learned channel probabilities before decoding, and well-smoothed source models. — [Knight et al. 2006](https://aclanthology.org/P06-2065/)

**Ravi and Knight 2011 (Bayesian)**
- Model and settings: an interpolated word+n-gram LM with weights (0.9, 0.1), using a dictionary of 9,881 frequent Wikipedia words and a letter n-gram LM trained on 50M words. Inference is Gibbs **type sampling**: one plaintext letter is sampled per cipher-symbol type and every occurrence is updated at once. Fixed LM prior α = 10⁴; sparse channel prior β = 0.01. The key is initialized by frequency matching. The sampler runs 5,000 iterations under linear annealing from temperature 10 to 1. A second operator samples word boundaries for ciphers without spaces. — [Ravi & Knight 2011](https://aclanthology.org/P11-1025/)
- Accuracy (% of cipher tokens correct):

  | Cipher | EM 2-gram | EM 3-gram | Bayesian 3-gram | Bayesian word+2-gram | Bayesian word+3-gram |
  |---|---|---|---|---|---|
  | 414-letter simple substitution | 83.6 | 99.3 | 100 | 100 | 100 |
  | 414-letter homophonic, with spaces | 30.9 | 32.6 | 95.2 | 100 | 100 |
  | Zodiac-408 | — | 0.3 (28.8 with 100 restarts) | 23.0 | — | **97.8** |

  — [Ravi & Knight 2011](https://aclanthology.org/P11-1025/)
- Ablations on Z408 show three large effects:
  - word+3-gram instead of 3-gram LM: "+75%" accuracy;
  - sparse prior β = 0.01 instead of β = 1.0: 97.8% vs 24.0%;
  - type sampling instead of point-wise sampling: 97.8% vs 14.5% after 5,000 passes.
  
  On a short 98-letter simple substitution, EM 3-gram scored 41%, Ravi and Knight 2009 scored 84%, and Bayesian word+3-gram scored 100%. The paper names Zodiac-340 as "a much harder problem". — [Ravi & Knight 2011](https://aclanthology.org/P11-1025/)

**Berg-Kirkpatrick and Klein 2013 (EM with about 1M restarts)**
- As reported in a later comparison table, LM+HMM EM with 1M random restarts gives 11.0% SER on Z408. — [Kambhatla, Born & Sarkar 2023, Table 4](https://aclanthology.org/2023.findings-eacl.160/)

**Nuhn, Schamper and Ney 2014 (B2)**
- They improved the beam search of Nuhn et al. 2013 in two ways:
  1. A non-admissible rest-cost estimate that scores every deciphered symbol with the largest available n-gram context, backing off to lower orders.
  2. An extension order (which cipher symbol to fix next) found by a beam search over orderings that maximizes the weighted count of contiguously deciphered n-grams, with weights w = (0, 1, 1, 1, 1, 1, 2, 3) for orders 1–8.
  
  With a beam of 26, different weightings gave anywhere from 3/54 to 52/54 Z408 mappings correct. — [Nuhn, Schamper & Ney 2014](https://aclanthology.org/D14-1184/)
- Z408: solved with beam 26 and an 8-gram LM in under 10 s on one CPU, against 48 h of CPU and a beam of millions for the 2013 method. The gold hypothesis stayed in the top 26 throughout. — [Nuhn et al. 2014](https://aclanthology.org/D14-1184/)
- B2: with an 8-gram LM and a beam of 10M, "157 out of 185 symbols correct yielding a symbol error rate of less than 5.4%". That is about 85% of symbol *types* and about 95% of *tokens*. "The gold decipherment is pruned out of the beam after 35 symbols have been fixed." Their comparison: Z408 has 7.55 observations per symbol, B2 only 4.18. — [Nuhn et al. 2014](https://aclanthology.org/D14-1184/)
- B1 and B3: "The first part has a length 520 and contains 299 different cipher symbols (1.74 observations per symbol), while part three has length 618 and has 264 symbols which is 2.34 observations per mapping. However, our algorithm does not yield any reasonable decipherments… it is not clear whether the other parts are not a homophonic substitution cipher at all, or whether our algorithm is still not good enough." — [Nuhn et al. 2014](https://aclanthology.org/D14-1184/)
- Perplexity of the true B2 plaintext under their Gigaword character LM, by order: 1-gram 18.35, 2-gram 13.96, 3-gram 11.81, 4-gram 10.76, 5-gram 9.33, 6-gram 8.49, 7-gram 8.27, 8-gram 8.27. For Z408: 4-gram 11.38, 8-gram 9.98. — [Nuhn et al. 2014, Table 1](https://aclanthology.org/D14-1184/)
- Nuhn et al. treated B2 "as a regular homophonic cipher". Chu, Valenti and Knight point out that they ignored book-cipher constraints: "if ciphertext unit 712 is known to be f, then ciphertext unit 713 is probably not h, as fh is unlikely to appear in the book". — [Chu, Valenti & Knight 2020](https://arxiv.org/abs/2010.04746)

### Inferences
- The project's key-free B2 recovery is 59–72% of letters with quadgrams. The published 8-gram beam and the neural-LM beam (see §2) reach about 95% of tokens. LM order and search effort therefore account for a large measurable gap **at B2's multiplicity**. That is the clearest published evidence that the project's solver is not at the frontier, even though nothing published works at B1 or B3 multiplicity.
- Ravi and Knight's ablations suggest the biggest gains on hard homophonics come from (a) word-level constraints, (b) a sparse prior on homophone allocation and (c) moves on whole symbol types. An SA solver with "frequency penalty + book-cipher prior" already has (b)- and (c)-like ingredients. Whether it has a word-level LM is the open question.
- Nuhn et al.'s statement is the only peer-reviewed negative result on B1 and B3. It is a single algorithm with a single English 8-gram LM, so it bounds what that method can do, not solvability.

### Gaps
- No Bayesian or EM paper reports accuracy as a function of multiplicity above about 0.25, or any run on B1 or B3. The 2011 paper does not give length curves for homophonic ciphers.
- Nuhn et al. 2014 do not say how long they searched on B1 and B3, nor whether they tried non-English LMs.

---

## 2. Beam search with n-gram models, neural and LLM decipherment: performance on short homophonic ciphers, and does anything beat SA with n-grams at 300–600 symbols?

### Takeaway
Neural methods match or slightly beat n-gram beam search on Z408 and B2. Best published B2 result: 4.98% SER from an LSTM-LM beam with beam 1M. They have **not** been tested at multiplicity above about 0.28. There is **no head-to-head published comparison** with a tuned SA plus high-order n-gram solver such as AZdecrypt at 300–600 symbols. Kopal (2019) reports that published research methods lag well behind AZdecrypt. Supervised neural models only work when a shared key space is known. I found no LLM evaluation on homophonic ciphers at all.

### Cited Findings
**Beam search with an n-gram LM (Nuhn et al. 2013/2014)**
- Z408 SER: 94.6% at beam 100K and 2.7% at beam 1M (2013 method). The 2014 method with an 8-gram LM got 52 of 54 mappings at beam 26. — [Kambhatla, Born & Sarkar 2023, Table 4](https://aclanthology.org/2023.findings-eacl.160/); [Nuhn et al. 2014](https://aclanthology.org/D14-1184/)

**Hauer, Hayward and Kondrak 2014**
- They combine character and word LMs with Monte Carlo Tree Search for short **1:1** ciphers. Errors on ciphers of 32 letters or more "tend to be confined to individual words, which are often OOV names". They also handle ciphers without spaces and with noise. — [Hauer, Hayward & Kondrak 2014](https://aclanthology.org/C14-1218/)

**Kambhatla, Mansouri Bigvand and Sarkar 2018 (neural LM inside beam search)**
- Method: a character mLSTM LM with 4,096 units, trained on Gigaword plus about 2,000 words of Zodiac letters. It drives beam search with a "global rest cost": the LM samples fillers for undeciphered positions so the whole message can be scored. A frequency-matching heuristic is optional. — [Kambhatla et al. 2018](https://aclanthology.org/D18-1102/)
- Z408 SER: 3.92 / 2.40 / 1.47% at beam 10k / 100k / 1M, or 3.18 / 1.91 / 1.22% with frequency matching. That compares with 2% for a 6-gram beam of 10M. — [Kambhatla et al. 2018](https://aclanthology.org/D18-1102/)
- **B2** (763 tokens, 180 symbols, 4.23 observations per symbol) SER: 41.67% at beam 10k, 7.20% at 100k and **4.98% at 1M**, against 5.4% for Nuhn 2014 with beam 10M. Frequency matching *hurt* on B2: 48.33 / 10.09 / 5.50%. — [Kambhatla et al. 2018](https://aclanthology.org/D18-1102/)

**Kambhatla, Born and Sarkar 2023 (Transformer with "recurrence encoding")**
- Each cipher is re-encoded as integers by order of first occurrence. A 23M-parameter causal Transformer LM is trained on synthetic (cipher, plaintext) pairs and generates the cipher and then the plaintext. Code: [github.com/protonish/decipher_symbol_recurrence](https://github.com/protonish/decipher_symbol_recurrence). — [Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)
- Synthetic homophonic results (all with **word boundaries kept as "_"**). The CausalLM SER is 0.40% / 0.21% for 30–45 keys, 0.83% / 0.80% for 40–65 keys and **2.25% / 2.19%** for 30–85 keys, at 400 and 700 characters. Seq2seq fails: 72.3% SER at 400 characters and no convergence at 700. The hardest setting, "up to 85 keys over 400 characters", is μ ≈ 0.21. — [Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)
- Z408: 1.9% SER in 1–2 s, against 1.9% for the 2018 LSTM beam at 1M (50,000 s). With 5 human corrections the SER falls to 0.4%. — [Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)
- Real ciphers:
  - TNA_SP106/5 (Charles I, 1624): 171 characters, 47 symbols, μ = 0.27, 3.6 per symbol. SER is **18%** at beam 1,000.
  - BnF fr2988 (35 symbols, archaic English): 1.13% SER.
  
  Stated limitation: O(n²) attention makes long ciphers "extremely compute inefficient. This also restricts our model's ability to handle ciphers such as the Beale Pt. 2 cipher." Within their test sample (lengths about 400–460), SER was not significantly correlated with IoC, maximum homophones or length. — [Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)

**Aldarrab and May 2021 (seq2seq with frequency encoding)**
- 1:1 ciphers only. SER at lengths 16 / 32 / 64 / 128 / 256 is 20.62 / 1.44 / 0.41 / 0.02 / 0.00%, against 26.80 / 5.80 / 0.07 / 0.01 / 0.00% for the 2018 neural beam. Kambhatla et al. 2023 say this approach "cannot solve complex homophonic ciphers as it relies on frequency information which such ciphers obscure." — [Aldarrab & May 2021](https://aclanthology.org/2021.acl-long.561/); [Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)

**Bruton, Beloucif and Megyesi 2026 (attention biLSTM)**
- Character F1 is about 1.0 for homophonic ciphers of length 50–1,000, including with 5% transcription noise. But it is a **supervised, shared-key-pool** setting: every code maps to the same letter across the dataset. The authors call it "a structurally different and more tractable problem", useful for testing whether an unknown cipher reuses a known key space. — [Bruton et al. 2026](https://arxiv.org/abs/2606.05078)

**LLMs**
- In the CipherBank benchmark (2025), current LLMs "struggle" with classical ciphers, scoring 45.14 on tasks solvable by human cryptanalysts (per the abstract as summarized by search). — [CipherBank, arXiv 2504.19093](https://arxiv.org/abs/2504.19093)
- Bruton et al. 2026 describe homophonic substitution as "relatively underexplored" by neural sequence models. — [Bruton et al. 2026](https://arxiv.org/abs/2606.05078)

**Research methods vs tools**
- "There is a huge gap between the success rate of methods published in according research papers and the success rate of already available tools on the Internet." AZdecrypt is "the most powerful homophonic substitution analyzer publicly available". — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf)

### Inferences
- **No published neural or LLM method has shown more power than a tuned SA plus 7–8-gram solver at 300–600 symbols.** The only Beale-relevant gain is the 2018 neural-LM beam on B2: 4.98% vs 5.4% SER. That is marginal and was obtained at μ = 0.24, not 0.43–0.57.
- The 2023 Transformer is the one architecture that could be *trained* on synthetic ciphers shaped like B3: about 618 tokens, about 263 symbols, book-cipher homophone allocation, no spaces. Its published training never exceeded μ ≈ 0.28 and kept spaces, so its power at μ 0.43 is unknown. It would need long-context attention to fit 618+ tokens. This is a real experiment the project has not run, but there is no evidence yet that it would succeed.
- A strong neural LM used as a **rescorer** for SA candidates (or as the rest-cost function) is the most direct way to cut the effective plaintext entropy H, which drives the unicity argument in §4.

### Gaps
- I found no 2024–2026 paper applying LLMs (GPT-class or open models) to key-free homophonic decipherment, nor any LLM-scored SA. Recent 2026 work may not yet be indexed.
- I found no published comparison of neural methods against AZdecrypt on identical test sets.

---

## 3. Language-agnostic and multilingual approaches: identifying the plaintext language, decipherment into unknown or related languages, nomenclators and codes, book and running-key ciphers, and noisy ciphertexts

### Takeaway
Ciphertext language identification is accurate for **1:1 ciphers of about 1,900 characters**: trial decipherment scores 97% over 380 languages. End-to-end multilingual models solve 1:1 ciphers in 14 languages without language ID. None of this has been shown for homophonic ciphers at Beale multiplicity. For running-key ciphers, Gibbs sampling with a word LM reaches about 90% at 1,000 characters but only 42–58% at 100. For book or dictionary codes, the best automated result needs known plaintext. Noise tolerance is demonstrated only on 1:1 or low-multiplicity homophonic ciphers.

### Cited Findings
#### Language identification and unknown languages
- Knight et al. 2006 deciphered a letter-substituted Don Quixote passage against 80 source-language models and ranked Spanish first, then Galician and Portuguese, by post-EM P(c). — [Knight et al. 2006](https://aclanthology.org/P06-2065/)
- Hauer and Kondrak 2016 tested on UDHR texts in 380 languages. The test split was about 17% of a mean of 11,073 characters, so about 1,900 characters. Language-ID accuracy on 1:1 ciphers by method:
  - random: 0.3%
  - Jaskiewicz 2011: 47.6%
  - character frequency: 67.9%
  - decomposition pattern: 85.5%
  - **trial decipherment: 97.1%**
  - oracle: 98.4%
  
  They applied it to the Voynich manuscript and suggested Hebrew. — [Hauer & Kondrak 2016](https://aclanthology.org/Q16-1006/)
- Aldarrab and May 2021 trained one multilingual model (14 languages) on 2.1M 1:1 ciphers of length 256. It gives an average SER of 0.68% on 700 test ciphers with no language-ID step, and cracked the Latin Borg cipher from its first 256 characters. — [Aldarrab & May 2021](https://aclanthology.org/2021.acl-long.561/)
- On the Borg cipher, Kambhatla et al. 2023 got 4.10% SER with a multilingual causal LM, against 5.47% for the 2021 model. A zero-shot English-trained model on Latin gave 45.14% SER, which fell to 3.89% after 3 manual word fixes. — [Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)
- Luo, Hartmann, Santus, Barzilay and Cao (TACL 2021) jointly segment text and align cognates under an IPA-based phonetic prior. They tested on Gothic, Ugaritic and Iberian. Their language-closeness measure identified the right relatives for Gothic and Ugaritic, but found "no strong evidence" of Basque for Iberian. — [Luo et al. 2021](https://aclanthology.org/2021.tacl-1.5)

#### Nomenclators, codes and segmentation
- Kopal's taxonomy: simple substitution, homophonic, nomenclatures and code books. About 480 of the roughly 600 encrypted documents in the DECODE database have more than 26 symbols and are presumed homophonic. Only 22 of the 600 had uploaded solutions. — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf)
- Aldarrab and May 2022 segment unsegmented numeric ciphers with BPE or unigram LMs. Segmentation error is 2% on synthetic 1:1 ciphers and 27% on 3 real Vatican homophonic ciphers. They also give a lattice-plus-LM method that fully solved the IA cipher (11,026 characters) from a partial key. — [Aldarrab & May 2022](https://arxiv.org/abs/2205.12527)
- Chu, Valenti and Knight 2020 attacked dictionary (book) codes, the Wilkinson letters, with a known-plaintext wordbank, a decoding lattice and GPT beam search. Token accuracy is 75.1%, against 40.8% from the wordbank alone. In synthetic tests, accuracy rose from 66.0% with 500 parallel tokens to 79.6% with 20,000. Their footnote cites Kahn's suggestion that "national security services have long ago digitized all published books and applied brute-force to find the book". — [Chu, Valenti & Knight 2020](https://arxiv.org/abs/2010.04746)
- The Mary Stuart letters (Lasry, Biermann and Tomokiyo, Cryptologia 2023) were a homophonic cipher with a nomenclature. They were solved with simulated annealing (also in CrypTool 2) "as well as a lot of manual work that took them more than a year". — [CrypTool blog 2023](https://cryptool.org/en/posts/marystuartciphers)

#### Running-key and book ciphers
- Reddy and Knight 2012 use blocked Gibbs sampling over plaintext and key with a word LM interpolated with letter trigrams. Accuracy against a reimplemented 6-gram Viterbi baseline (Griffing 2006):

  | Length | Gibbs (Gutenberg / WSJ) | Viterbi (Gutenberg / WSJ) |
  |---|---|---|
  | 1,000 characters | 88% / 93% | 63% / 60% |
  | 100 characters | 42% / 58% | 27% / 22% |
  | 10 characters | 17% / 26% | 14% / 10% |

  Griffing's own reported median was 87% at 1,000 characters. — [Reddy & Knight 2012](https://aclanthology.org/P12-2016/)
- King and Bahler (1993) published an algorithm for *sequential* homophonic ciphers, where homophones are used in rotation. It collapses them to simple substitution without language statistics. — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf); [Oranchak, Blake & Van Eycke 2024](https://arxiv.org/abs/2403.17350)

#### Noisy or erroneous ciphertext
- Aldarrab and May 2021 trained with 10% noise and deciphered 1:1 ciphers of length 256 "with up to 84% accuracy on ciphers with 20% of random" insertion, deletion or substitution noise. — [Aldarrab & May 2021](https://aclanthology.org/2021.acl-long.561/)
- AZdecrypt's "Substitution + sparse/light polyalphabetism" solver "aims to decrypt homophonic substitution + up to about 20% polyalphabetism/randomization considering 408/340 multiplicity". It reports a "Match" ratio and converges "very slowly". — [AZdecrypt README](https://github.com/doranchak/azdecrypt)
- Ravi and Knight's word+n-gram interpolation was explicitly designed to be robust to "unseen words or misspellings". — [Ravi & Knight 2011](https://aclanthology.org/P11-1025/)

### Inferences
- Language ID by trial decipherment depends on the decipherment working. At B1 or B3 multiplicity, where English decipherment itself has no demonstrated power, a "which language scores best" comparison has little discriminating power. That fits the project's null results across six languages. A positive control is needed: run the same comparison on synthetic B3-shaped ciphers in each language.
- Running-key accuracy collapses below about 100–1,000 characters even with word LMs. So a Beale-style cipher with an unknown key text is better attacked as homophonic substitution plus key-text structure than as running key.
- The Chu, Valenti and Knight observation is a concrete, unpublished improvement for book ciphers: numbers that are adjacent or close index adjacent words in the key text, so their letters follow word-initial-letter sequence statistics of English. It adds constraint only where consecutive numbers co-occur, so the gain is probably modest.

### Gaps
- I found no published language-ID or multilingual result for homophonic ciphers, or for any cipher under 1,000 tokens with more than 100 symbols.
- I found no automated method for book ciphers with an unknown key text beyond (a) treating it as homophonic, as Nuhn et al. 2014 did, or (b) brute-force searching key texts.

---

## 4. Theory of the limits: unicity distance for homophonic ciphers, empirical solvability against multiplicity and length, and when a homophonic cipher is solvable at all

### Takeaway
Multiplicity (King and Bahler 1993) combined with unicity distance is the standard difficulty measure. Information-theoretically, with English's true entropy, even B1 is at or just inside unicity. **Against the per-character entropy of practical n-gram LMs, B3 and especially B1 sit well beyond the effective limit.** The strongest empirical data point near B3 is Z340's first 9 rows: μ = 0.41, 63 symbols, 153 characters. AZdecrypt solved it without cribs only with 7-grams or higher. No solved case has μ ≥ 0.43 with hundreds of symbols.

### Cited Findings
- "Multiplicity… [is] the ratio of the cipher alphabet size to the ciphertext length. This measurement combined with unicity distances provided a way to characterize the difficulty in arriving at solutions for homophonic ciphers" (King and Bahler 1993, as summarized). — [Oranchak, Blake & Van Eycke 2024](https://arxiv.org/abs/2403.17350)
- Von zur Gathen uses Shannon unicity d = I(key) / (log₂(alphabet) − H(lang)). For a homophonic key of 63 symbols over 26 letters, I(subs) = log₂(26⁶³) ≈ 296.13 bits, "an overestimate for cryptographic homophonic substitutions where the number of homophones will… follow the distribution of letters". He takes English entropy as 1.3–2.3 bits per character. His final Z340 unicity (homophonic + sectioning + transposition + 25 errors, I(key) ≈ 562.6 bits) is "between 80 and 152", against an actual length of 340. — [von zur Gathen, HistoCrypt 2022](https://ecp.ep.liu.se/index.php/histocrypt/article/view/395); also [IACR ePrint 2021/1620](https://ia.cr/2021/1620) and Cryptologia 2023 (abstract states ≤ 153)
- Z13 and Z32 fail unicity: "it is almost trivial to generate plausible plaintexts for Z32 because 29 of its 32 symbols are unique". — [Oranchak et al. 2024](https://arxiv.org/abs/2403.17350)
- **Z340 first 9 rows:** μ = 63/153 ≈ 0.41, against 0.13 for Z408. An AZdecrypt run "produced a negative result… likely due to the high multiplicity". "Automatic solvers can find solutions for low multiplicity ciphers more easily". Footnote: "AZdecrypt can solve the first 9 rows without using cribs if n-grams of length 7 or higher are used." In the actual solve, 27 of 63 symbols were locked via cribs, giving 54% of the section, and AZdecrypt then recovered the rest. — [Oranchak et al. 2024](https://arxiv.org/abs/2403.17350)
- Measured solve rates by multiplicity (μ):
  - **Dhavare, Low and Stamp 2013** (nested hill climbing, 1,000-letter ciphers): success about 100% with 28 homophones, about 78% with 35, about 78% with 45, about 40% with 55 and about 45% with 65 (μ 0.028–0.065). This shows the method, not the information, was the limit. — [Kopal 2019, citing Dhavare et al. Cryptologia 37(3)](https://ep.liu.se/ecp/158/012/ecp19158012.pdf)
  - **AZdecrypt 0.94** on 100 copies of a 347-letter, 63-symbol cipher (μ ≈ 0.18): "98% recovery rate", more than one cipher per second. — [ZKC forum, Jarlve 2015](https://forum.zodiackillerciphers.com/community/zodiac-cipher-mailings-discussion/not-all-homophonic-substitutions-can-be-auto-solved/)
  - "Experiments suggest that AZdecrypt can solve all homophonic substitution ciphers of the same length and symbol distribution as the Z340" (μ = 0.19). — [Wolfram blog 2021](https://blog.wolfram.com/2021/03/24/the-solution-of-the-zodiac-killers-340-character-cipher/)
  - **CrypTool 2's analyzer** decrypted "even difficult (e.g. 81 homophones, 500 letters ciphertext)" ciphers (μ = 0.16). — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf)
- Summary of the solved and unsolved data points (sources as cited above):

  | Cipher | Length | Symbols | μ | Obs per symbol | Best automated result |
  |---|---|---|---|---|---|
  | Z408 | 408 | 54 | 0.13 | 7.55 | Solved by many methods ([Nuhn 2014](https://aclanthology.org/D14-1184/)) |
  | Z340-like tests | 340–347 | 63 | 0.18–0.19 | 5.4 | About 98–100% (AZdecrypt) ([forum](https://forum.zodiackillerciphers.com/community/zodiac-cipher-mailings-discussion/not-all-homophonic-substitutions-can-be-auto-solved/); [Wolfram](https://blog.wolfram.com/2021/03/24/the-solution-of-the-zodiac-killers-340-character-cipher/)) |
  | Synthetic, 85 keys | 400 | ≤85 | ≤0.21 | ≥4.7 | 2.25% SER (Transformer, with spaces) ([Kambhatla 2023](https://aclanthology.org/2023.findings-eacl.160/)) |
  | B2 | 763 | 180–185 | 0.24 | 4.2 | About 95% tokens (8-gram beam 10M; LSTM beam 1M) ([Nuhn 2014](https://aclanthology.org/D14-1184/); [Kambhatla 2018](https://aclanthology.org/D18-1102/)) |
  | TNA_SP106/5 | 171 | 47 | 0.27 | 3.6 | 18% SER ([Kambhatla 2023](https://aclanthology.org/2023.findings-eacl.160/)) |
  | Z340 rows 1–9 | 153 | 63 | 0.41 | 2.4 | Solved by AZdecrypt only with ≥7-grams ([Oranchak 2024](https://arxiv.org/abs/2403.17350)) |
  | B3 | 618 | 263–264 | 0.43 | 2.35 | Nothing ([Nuhn 2014](https://aclanthology.org/D14-1184/)) |
  | B1 | 520 | 298–299 | 0.57 | 1.74 | Nothing ([Nuhn 2014](https://aclanthology.org/D14-1184/)) |

### Inferences
**Back-of-envelope unicity.** These are my own calculations, not from any source.
- Model: a homophonic key of m symbols has entropy between m × 4.18 bits (homophones allocated by letter frequency) and m × 4.70 bits (uniform, as von zur Gathen bounds it). A wrong key outputs text with about 4.18–4.70 bits per character, so the redundancy is D ≈ (4.18 to 4.70) − H, where H is the per-character entropy the *scoring model* assigns to the true plaintext. Unicity is N_u ≈ m × H_key / D, and the multiplicity threshold is μ* ≈ D / H_key.
- Inputs: H = 1.3–2.3 for "true English" (von zur Gathen's range). For LMs I used log₂ of Nuhn et al.'s B2 perplexities: 4-gram 3.43, 5-gram 3.22, 8-gram 3.05 bits.

  | Scoring model | H (bits/char) | μ* | B1 N_u (N = 520) | B3 N_u (N = 618) | B2 N_u (N = 763) |
  |---|---|---|---|---|---|
  | Ideal English | 1.3 | 0.69–0.72 | 412–433 | 364–382 | 249–261 |
  | Ideal English, pessimistic | 2.3 | 0.45–0.51 | 584–663 | 515–585 | 352–400 |
  | 8-gram | 3.05 | 0.27–0.35 | 848–1,100 | 748–971 | 512–665 |
  | 5-gram | 3.22 | 0.23–0.31 | 947–1,300 | 836–1,147 | 572–785 |
  | 4-gram (quadgram) | 3.43 | 0.18–0.27 | 1,100–1,656 | 971–1,461 | 665–1,000 |

- What this suggests:
  - **B2 is near the quadgram limit and comfortably inside the 8-gram limit.** That matches the project's partial 59–72% and the literature's about 95%.
  - **B3 needs a scoring model with H ≲ 2.4–2.7 bits per character.** B1 needs H ≲ 1.8–2.0. No n-gram model gets there. A strong neural LM on fluent prose might. But B3's claimed content (names, relatives, residences) is high-entropy text, which raises H and pushes B3 further out.
  - The project's statement that B1 "sits below the unicity distance" is right for n-gram scoring. It is not proven against an ideal-entropy language model: with H = 1.3, N_u ≈ 412–433 < 520.
- **The model is crude and pessimistic for n-grams.** Z340 rows 1–9 (N = 153) were solved with 7–8-grams although the 8-gram row predicts N_u ≈ 179–233. Two possible reasons: AZdecrypt's beijinghouse 8-grams, trained on terabytes of text, probably have lower cross-entropy than Nuhn's Gigaword LM, and unicity is an average-case quantity. So high-order n-grams can reach μ ≈ 0.41 at m ≈ 63. Whether that carries over to m ≈ 263, a fourfold larger key, is untested.
- **Observations per symbol.** By this measure B3 (2.35) is nearly the same as the Z340 9-row section (2.43). That is the single most encouraging data point for B3 in the literature. B1 (1.74) has no solved analogue.

### Gaps
- I found no published solvability curve (solve rate against μ for fixed length or symbol count) from Jarlve, Oranchak or the DECRYPT project. The forum threads discuss multiplicity qualitatively; the one quantified thread had μ ≈ 0.18.
- I found no unicity computation specific to book ciphers. There the homophone allocation follows word-*initial* letter frequencies of the key text, and the encoder's choices are not uniform.

---

## 5. Tools: AZdecrypt, CrypTool 2, ZKDecrypto, Lasry's solvers and DECODE/DECRYPT — practitioners' settings and success rates at these multiplicities

### Takeaway
AZdecrypt is the de facto state of the art. It uses specialized SA, scores with up to 8-gram (experimental 9-gram) statistics times text entropy, and reports a "99%+ solve rate" on standard homophonic tests at about 200 ciphers per second. CrypTool 2 has a fixed-temperature SA analyzer with dictionary word-locking and an interactive mode. ZKDecrypto is older and weaker. **No tool documents any success at μ ≥ 0.43 with hundreds of symbols.** Practitioners handle high multiplicity with higher n-gram orders, cribs or manual locking, and multiplicity or entropy weights.

### Cited Findings
**AZdecrypt** (Jarl Van Eycke; FreeBASIC; GPL-3; [github.com/doranchak/azdecrypt](https://github.com/doranchak/azdecrypt))
- Solvers include plain substitution (homophonic), plus variants with nulls/skips, polyphones, sequential homophones, row bound, sparse polyalphabetism, Vigenère, columnar transposition, crib grid and crib list. Also bigram substitution, higher-order homophonic and merge sequential homophones. **No book-cipher-specific solver is listed.** — [AZdecrypt README](https://github.com/doranchak/azdecrypt)
- N-grams: orders 2–6 use the default system; 8-grams use beijinghouse's system. The v7 file is about 10.5 GB of RAM, a 3.5 GB download, trained on "2TB → 10TB" of input. Version 1.24 adds "preliminary" 9-grams needing 88 GB of RAM. Release notes: "Approximately 1.25% more accurate solutions on benchmarks… (largest for 7-grams and higher)". — [AZdecrypt README](https://github.com/doranchak/azdecrypt)
- Scoring: the sum of log n-gram frequencies, divided by the n-gram count and multiplied by text entropy. The entropy term "keep[s] the solver from converging to solutions that only use a few of the most common letters (N-gram spaghetti)". The inner loop reassigns *all instances of a symbol* at once (a type move) and rescores only the changed n-grams. — [AZdecrypt README](https://github.com/doranchak/azdecrypt) (from Van Eycke's 2021 HistoCrypt keynote)
- Settings: iterations; outer "hill climber iterations" for combined solvers; restarts; temperature; entropy weight ("Boost Entropy weight to 10" for a pangram-like case that failed at defaults); n-gram factor; and multiplicity weight. The multiplicity weight defaults to 0, with 1 "a good starting point", and computes `score /= 1 + (unique_symbols/cipher_length) × multiplicity_weight`. The polyphone solver recommends "6-grams and a multiplicity weight of 1". There is a "Batch settings" function to optimize temperature. — [AZdecrypt README](https://github.com/doranchak/azdecrypt)
- Speed and accuracy: "On a modern 8-core CPU AZdecrypt can solve up to 200 homophonic substitution ciphers per second with a 99%+ solve rate" (Van Eycke keynote 2021). It supports up to 8-grams, "ideal for codebreaking problems with longer keys or shorter available ciphertext". — [Oranchak et al. 2024](https://arxiv.org/abs/2403.17350)
- Kopal's test on a 340-letter, 65-symbol cipher (μ = 0.19): AZdecrypt "presented the valid decryption in less than a second". ZKDecrypto could not break it. — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf)
- AZdecrypt's own statistics (IoC, multiplicity, PC-cycles, n-gram repeats) are reported with sigma values. The README warns these "will however likely not convert properly to the odds usually associated with them. They are there to give a quick indication only." — [AZdecrypt README](https://github.com/doranchak/azdecrypt)

**CrypTool 2 homophonic analyzer** (Kopal 2019, DECRYPT project)
- Algorithm: hill climbing over all swap pairs (i, j) with fixed-temperature SA acceptance, temperature 15,000 in tests. The fitness is the sum of logₑ pentagram scores × 500,000. Moves are accepted only if the acceptance probability exceeds 0.0085; the acceptance function is taken from Lasry's 2018 thesis. The random initial key follows language letter frequency, with length = homophones × 1.3. After 100 non-improvements the 3 unused key slots are re-randomized. An optional dictionary auto-locks revealed words that appear a minimum number of times. The bestlist and semi-automatic locking let a human correct words. — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf)
- Performance: Z408 solved fully automatically; "81 homophones, 500 letters" solved. Full-automatic quality "is between" ZKDecrypto and AZdecrypt, "almost comparable" to AZdecrypt. Planned improvements were hexagram statistics, nomenclatures and codebooks. — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf)
- Real-world use: the Mary Stuart letters (2023), solved with SA plus extensive manual work. — [CrypTool blog](https://cryptool.org/en/posts/marystuartciphers); [Bruton et al. 2026](https://arxiv.org/abs/2606.05078)

**ZKDecrypto** (Hopper, 2008; [code.google.com/archive/p/zkdecrypto](https://code.google.com/archive/p/zkdecrypto/))
- It failed on Kopal's μ = 0.19 test. On a 347-letter, 63-symbol test it needed minutes, with its author using 30,000 "fails" (default 2,000) and 63 + 26 "extra" letters. — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf); [ZKC forum 2015](https://forum.zodiackillerciphers.com/community/zodiac-cipher-mailings-discussion/not-all-homophonic-substitutions-can-be-auto-solved/)

**Lasry**
- His 2018 thesis, *A Methodology for the Cryptanalysis of Classical Ciphers with Search Metaheuristics* (Kassel University Press), is the source of CT2's SA acceptance function. Lasry co-led the Mary Stuart decipherment. — [Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf); [CrypTool blog](https://cryptool.org/en/posts/marystuartciphers)

**Beale-specific tool reports**
- "I found no published AZdecrypt or Zodiac-style homophonic-solver run on B1 or B3" (from the project's prior notes). Pelling: B1's homophone proportion plus likely slips "push B1 out of the reach of current automatic homophone crackers, even (sorry Jarlve) the very capable AZdecrypt". That is an assertion, not a measured result. — [Cipher Mysteries 2018](https://ciphermysteries.com/2018/12/22/the-improbable-world-of-beale-cipher-b1)

### Inferences
- The project's solver uses quadgrams. AZdecrypt-class practice at hard multiplicities is **6–8-grams with entropy weighting**, and the Z340 section needed ≥7-grams. Upgrading the n-gram order, or running AZdecrypt with beijinghouse 8-grams on B3 and on calibrated synthetic B3-like ciphers, is the cheapest test of whether published practice adds power.
- AZdecrypt's multiplicity weight addresses a different problem: solvers *inflating* multiplicity in nulls or polyphone models. It is not a way to solve high-μ ciphers. The project's "frequency penalty" is closer to AZdecrypt's entropy weight.

### Gaps
- I found no published solve-rate table for AZdecrypt or CT2 by multiplicity. The "99%+" figure is for unspecified "homophonic substitution ciphers", probably Z408/Z340-like at μ ≤ 0.2.
- I found no DECODE or DECRYPT tool documented as solving key-free homophonics above μ ≈ 0.3.
- I did not find Lasry's own homophonic-solver success rates.

---

## 6. Detecting whether a homophonic ciphertext contains language: IoC variants, entropy, cycles, bigram repeats and AZdecrypt statistics — which are proven, and with what power?

### Takeaway
The best-documented tests are shuffle tests: compare repeated bigrams or n-grams, period-specific bigram repeats, and homophone "cycles" against random permutations of the same ciphertext. They separated Z340 from noise. Their power depends on low multiplicity and on table-based, cyclic homophone use. Cipher-type classifiers reach about 58% over 50 ACA types. I found no validated detector with known power at μ 0.43–0.57 or for book-cipher number streams. For Beale, the published non-randomness statistics are sequence-based: Gillogly runs and Jarlve's incremental-run sigmas.

### Cited Findings
- **Repeated bigrams (Z340):** Z340 has 25 repeated bigrams. Random shuffles of Z340 average 19.8; random Z340-like homophonic ciphers average 34.5. — [Wolfram blog 2021](https://blog.wolfram.com/2021/03/24/the-solution-of-the-zodiac-killers-340-character-cipher/)
- **Period-19 bigram repeats:** "For Z340 spike occurs at period 19, with a count of 37. The average count from random shuffles of Z340 is 20." Test ciphers matching Z340's length, IoC, homophone-cycle count and repeating n-grams were solved easily while Z340 was not, which "rejects the idea that Z340 is a simple homophonic substitution cipher". — [Oranchak et al. 2024](https://arxiv.org/abs/2403.17350)
- **Cycles:** Raddum and Sýs (2010) showed Z340's "orderly cycles of repeating symbols" were high compared with random sequences. Their attack starts from 2-cycles, symbol pairs that alternate throughout, because Zodiac used homophones in rotation. — [Oranchak et al. 2024](https://arxiv.org/abs/2403.17350); [Raddum & Sýs 2010 PDF](https://web-backend.simula.no/sites/default/files/publications/files/zodiac.pdf)
- **Pattern-rarity caveat:** the backwards-L patterns in Z340 appeared "approximately once per 237,000 random shuffles", but "many random shuffles would also likely find other interesting and seemingly rare features". This is a look-elsewhere warning. — [Oranchak et al. 2024](https://arxiv.org/abs/2403.17350)
- **Classifiers:** Oranchak's 2019 deep-learning classifier predicted Z340 "strongly homophonic" and "pointed strongly against the… hypothesis that Z340 is gibberish". — [Oranchak et al. 2024](https://arxiv.org/abs/2403.17350)
- Nuhn and Knight 2014 classify 50 ACA cipher types, including "randomdigit" and "randomtext", with 58.49% accuracy against 47.3% for the earlier BION random forest. They use 58 features: IoC variants, repeat-run (REP), LM-perplexity features and so on, trained on up to 1M synthetic ciphers. — [Nuhn & Knight 2014](https://aclanthology.org/D14-1185/)
- **IoC and related measures as difficulty predictors:** in Kambhatla et al.'s synthetic set, SER was not significantly correlated with IoC, maximum homophones or length. — [Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)
- **Beale:** Jarlve's incremental-index-run statistic gives B1 4.61σ, B2 2.72σ and B3 9.86σ (relayed by Pelling). — [Cipher Mysteries 2018](https://ciphermysteries.com/2018/12/22/the-improbable-world-of-beale-cipher-b1)
- AZdecrypt's stats menu includes "Find perfect n-symbol cycles", cycle types and patterns, sequential homophonic randomizations, encoding direction, omnidirectional repeats and PC-cycles (plaintext-to-ciphertext cycles). Its author says the sigmas are indicative only. — [AZdecrypt README](https://github.com/doranchak/azdecrypt)

### Inferences
- Repeat- and cycle-based detectors gain power from symbols recurring. At μ = 0.57 (B1) most symbols occur once or twice, so repeated bigrams of *symbols* are rare whether or not there is language. These tests should have very low power at B1's multiplicity and modest power at B3's. This is untested; a shuffle-calibrated power analysis on synthetic B-shaped English vs gibberish would settle it.
- Book-cipher encoders choose homophones by position in the key text, not in rotation. Cycle statistics designed for Zodiac-style rotation are the wrong test unless the encoder worked from a table, as the project found B2's did. Sequence statistics (runs, forward-scan gaps) are the appropriate family, and the project already uses them.
- The most powerful "is there language?" test available is likelihood-based: compare the best-found SA or LM score on the real cipher with the score distribution on shuffles and on synthetic English ciphers of the same shape. Its power is bounded by the same unicity limits as solving (§4).

### Gaps
- I found no paper giving the statistical power (true- or false-positive rates) of IoC variants, cycle counts or bigram-repeat tests as a function of multiplicity.
- I found no validated language detector for homophonic ciphers above μ ≈ 0.25.

---

## 7. Are there concrete methods with higher power than quadgram SA (with frequency penalty and book-cipher prior) at μ 0.43–0.57?

### Takeaway
**Honest answer: no published method has demonstrated key-free decipherment of a homophonic cipher at μ 0.43–0.57 with about 260–300 symbols.** The closest success is Z340 rows 1–9 (μ = 0.41, m = 63), solved with 7–8-gram AZdecrypt. Several methods have *measured* advantages over quadgram SA at lower multiplicity and could add some power at B3's μ = 0.43. Nothing in the literature suggests B1 (μ = 0.57, 1.74 observations per symbol) is within reach without a key or cribs.

### Cited Findings
These are the candidate upgrades, each with its measured evidence.
1. **Higher-order n-grams (6–8).** Z340 rows 1–9 (μ 0.41) were solvable without cribs only with n ≥ 7 ([Oranchak et al. 2024](https://arxiv.org/abs/2403.17350)). AZdecrypt's accuracy gains are "largest for 7-grams and higher" ([AZdecrypt README](https://github.com/doranchak/azdecrypt)). On B2 the 8-gram plaintext perplexity is 8.27, against 10.76 for 4-grams ([Nuhn et al. 2014](https://aclanthology.org/D14-1184/)).
2. **Neural LM scoring in beam search.** B2 SER is 4.98% at beam 1M, and the beam size matters greatly (41.7% SER at 10k) ([Kambhatla et al. 2018](https://aclanthology.org/D18-1102/)).
3. **Word-level LM or dictionary with a sparse Bayesian prior and type sampling.** On Z408, word+3-gram vs 3-gram gives 97.8% vs 23.0%, and β = 0.01 vs 1.0 gives 97.8% vs 24.0% ([Ravi & Knight 2011](https://aclanthology.org/P11-1025/)).
4. **A Transformer trained on synthetic ciphers (recurrence encoding).** It gives 2.25% SER at μ ≈ 0.21 with spaces, but has not been tested above about 0.28 and is limited by O(n²) attention ([Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)).
5. **Cribs or human-in-the-loop locking.** Z340's 0.41 section was solved in practice after locking 27 of 63 symbols with cribs ([Oranchak et al. 2024](https://arxiv.org/abs/2403.17350)). Z408 went from 1.9% to 0.4% SER with 5 corrections ([Kambhatla et al. 2023](https://aclanthology.org/2023.findings-eacl.160/)). CT2 has semi-automatic locking ([Kopal 2019](https://ep.liu.se/ecp/158/012/ecp19158012.pdf)).
6. **Book-adjacency constraints** (adjacent numbers index adjacent words). This was proposed but never implemented ([Chu, Valenti & Knight 2020](https://arxiv.org/abs/2010.04746)).

### Inferences
**Recommended order, cheapest first** (my judgment):
- **(a) Rerun B3 with 7–8-gram scoring** (AZdecrypt with beijinghouse 8-grams, or 8-grams in the project's SA). First calibrate the solve rate on about 100 synthetic B3-shaped ciphers: 618 tokens, about 263 symbols, homophones drawn by the B2-fingerprint encoder from a DoI-like key, English prose *and* name-list plaintexts. Accept a power gain only if the synthetic solve rate rises clearly above the quadgram baseline.
- **(b) Rescore the top SA candidates with a neural or LLM character LM.** This is cheap, directly lowers H, and per §4 is the only route by which μ* could approach 0.43.
- **(c) Add word-level LM terms**, with a name/place gazetteer of 1820s Virginia for B3's claimed content.
- **(d) Fine-tune a long-context recurrence-encoded Transformer** on synthetic μ ≈ 0.4–0.6 book ciphers. This is the most expensive and least supported option.

**Expected outcome.**
- For **B3**, a calibrated 8-gram/neural pipeline is the one experiment with a non-zero prior of new power, based on the Z340 9-row analogue.
- For **B1**, every published data point and the unicity estimate say key-free solving is out of reach with n-gram scoring. A null result there would carry no new information.
- If the synthetic calibration shows that upgraded solvers *do* recover B3-shaped English, a continued null on B3 becomes informative evidence against B3 being an English homophonic encipherment.

### Gaps
- No published experiment measures any solver's success rate on synthetic ciphers at μ 0.43–0.57 with more than 200 symbols. The project would be the first to produce that curve.
- I found no 2025–2026 report of an LLM-in-the-loop homophonic solver.
