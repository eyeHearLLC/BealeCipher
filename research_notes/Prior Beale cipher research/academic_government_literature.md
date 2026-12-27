# Academic, professional and government cryptanalytic literature on the Beale ciphers (B1, B2, B3)

Notes compiled 2026-12-04. Primary sources were read in full where noted: Gillogly 1980; Hammer 1970/71; Kruh 1988; Wase 2020 (HistoCrypt); Nuhn et al. 2014; Hsieh 2026 (submitted manuscript plus the published abstract); the Nelson BCSC reports; Fabyan's 1925 reply; and the NSA FOIA case 41052 documents. The NSA PDFs are also held locally at `data/raw/nsa_zip/Beale Papers/doc*.pdf`, and the 1949 Friedman letters at `data/raw/ia_1949/study1949.pdf`. Where only an abstract or a secondary summary was available, the entry says so. Taylor & Francis abstracts were read through a browser because the site blocks scripts. The full texts of Hammer 1979, Kruh 1982, King 1993, Mateer 2013, Campanelli 2022, Hammer 1981/1988 and Wassmer 2024 were **not** accessed.

Cipher lengths and counts vary between transcriptions, and the variation shows up across the literature:

| Source | B1 | B2 | B3 |
|---|---|---|---|
| Lengths | 520 (Gillogly 1980 says "495") | 763 (Hsieh: 761; Nuhn et al.: 762) | 618 |
| Distinct numbers, Nuhn et al. 2014 | 299 | 182 | 264 |
| Distinct numbers, Hsieh 2026 | 298 | 183 | 263 |
| Distinct numbers, holarchic repo | — | 180 | — |

Declaration of Independence (DoI) word counts differ too: 1322 in Gillogly and Ward, 1322–1325 in Hsieh, and 1,311 for holarchic's "Beale-variant" DoI.

---

## Q1. Cryptologia and other journals: Gillogly 1980, Kruh, Hammer, later papers, and the 2026 "re-examination"

### Takeaway
Gillogly (1980) found that decoding B1 with the DoI gives `ABFDEFGHIIJKLMMNOHPP`, with a 14-letter monotone core `DEFGHIIJKLMMNO`. He put the odds of that by chance at about 10^12 to 1 and concluded that "at least" B1 is probably a hoax. The Cryptologia papers after him split into two camps:
- **Hoax side:** Kruh 1982/1988, Mateer 2013, Wase 2020, Campanelli 2022 and Hsieh 2026.
- **Genuine side:** Hammer 1979/1981/1988, who argued for higher-order homophonics and anagramming, and Chan 2008, who argued only for the historicity of the missing key letter.

The 2026 "re-examination" is **Ming-Yu Hsieh, Cryptologia 50(5):550–561**. It exhaustively closes the Caesar, Vigenère, autokey, Beaufort, transposition and Hill 2×2 second-layer hypotheses. It puts B1 at about 99% hoax and B3 at about 88–92% hoax.

### Cited Findings

**Gillogly, J. J. (1980). "The Beale Cipher: A Dissenting Opinion." *Cryptologia* 4(2):116–119. DOI 10.1080/0161-118091854979.** Primary source read in full via the archived copy.
- **Method.** A simple program decrypted B1 with the DoI's word initials, 1322 words, using the standard numbering. The beginning reads `SCS?E TFA?G CDOTT…`, where "?" marks numbers above 1322. He describes B1 as "495 numbers from 1 to 2906"; that count is discrepant with the standard 520. — [Gillogly 1980 (archived)](https://web.archive.org/web/20060126085231/http://members.fortunecity.com/jpeschel/gillog3.htm)
- **The string.** The decryption contains `ABFDE FGHII JKLMM NOHPP`. Gillogly notes two off-by-one points:
  - The first F is encrypted as 195, and DoI word 194 is a C.
  - The last H is 301, and word 302 is an O.

  He adds that "Hammer noted 23 examples where the person who encrypted B2 made errors of this type, or about one every 33 letters". He then analyses only the 14-letter `DEFGHIIJKLMMNO`. — [Gillogly 1980](https://web.archive.org/web/20060126085231/http://members.fortunecity.com/jpeschel/gillog3.htm)
- **Probability model.** Assume 26 equiprobable letters, with a continuation probability of 2/26 = 1/13 per step (same or next letter). Then P(run ≥ 14) = 1/13^13 ≈ 10^-14, which over a 495-letter text gives odds "about 10^12 to 1" against. He grants that the DoI's initial-letter distribution is uneven (Hammer gives T at 19%, so TTTTT at position 135 has an expected 0.6 occurrences), but argues the rare J (10 words) and K (4 words) offset this. — [Gillogly 1980](https://web.archive.org/web/20060126085231/http://members.fortunecity.com/jpeschel/gillog3.htm)
- **Explanations weighed.**
  1. Chance: "quite unlikely".
  2. The DoI is the key plus a second layer, such as nulls: "My investigations do not preclude this possibility", but he extracted no plaintext. He also notes that Hammer believes B1 and B2 used the same method.
  3. Hoax, his preference: the encryptor chose numbers "more or less at random, but occasionally growing bored", picking alphabetic runs from the numbered DoI.

  He adds a narrative argument: B2 ends by spending 87 characters telling the reader that paper No. 1 gives the exact locality. That is redundant for a real encipherer but makes sense for a hoaxer selling B1. He concedes the work is "not … an unequivocal proof". — [Gillogly 1980](https://web.archive.org/web/20060126085231/http://members.fortunecity.com/jpeschel/gillog3.htm)
- **Later estimates of the same string.**
  - Campanelli (2022) places `ABFDEFGHIIJKLMMNOHPP` at positions 188–207 of B1 and notes the word MORAL at positions 76–80. — [Campanelli 2022, note 2](https://doi.org/10.1080/01611194.2022.2116614)
  - Hsieh (2026) gives the cipher numbers for the 14-run as 320, 37, 122, 113, 6, 140, 8, 120, 305, 42, 58, 461, 44, 106. — [Hsieh manuscript](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)

**Hammer, C. (1979). "How Did TJB Encode B2?" *Cryptologia* 3(1):9–15. DOI 10.1080/0161-117991853747.** The full text was not accessed and there is no online abstract.
- As cited by Gillogly: it discusses B2's encryption "exhaustively", finds 23 encipherment errors (about 1 per 33 letters), gives T as 19% of DoI initials, and holds that B1 and B2 used the same method. — [Gillogly 1980](https://web.archive.org/web/20060126085231/http://members.fortunecity.com/jpeschel/gillog3.htm); [DOI](https://doi.org/10.1080/0161-117991853747)

**Hammer, C. (1981). "Higher-Order Homophonic Ciphers." *Cryptologia* 5(4):231–242. DOI 10.1080/0161-118191856075.** Abstract only.
- He "take[s] no issue with [Gillogly's] statistics" but argues Gillogly "missed an important alternative: Higher-Order Homophonics". He applies the idea to the Beale ciphers and says they "should not readily be dismissed as a hoax, as J. J. Gillogly, Greg Mellen and others would have us do." — [T&F abstract](https://doi.org/10.1080/0161-118191856075)

**Hammer, C. (1988). "Second Order Homophonic Ciphers." *Cryptologia* 12(1):11–20. DOI 10.1080/0161-118891862747.** Abstract only.
- He reviews second-order homophonics and asks whether B2 "permits another solution" besides "I have deposited…". He then discusses anagramming as a solution method for B1/B3, and the redundancy and complexity constraints on doing so. Keywords include "Gillogly string" and "letters in bucket". — [T&F abstract](https://doi.org/10.1080/0161-118891862747)

**Kruh, L. (1982). "A Basic Probe of the Beale Cipher as a Bamboozlement." *Cryptologia* 6(4):378–382. DOI 10.1080/0161-118291857190.** Full text not accessed (the Angelfire copy was unreachable). Contents are as summarized by Kruh 1988 and Wase 2020:
- **Ward's numbering.** Ward says he numbered the papers "in the order of their length", yet B1/B2/B3 have 520/763/618 elements. How did Ward know which unsolved cipher was No. 1? How did Beale know B2 would be solved first?
- **B3's length.** B3's 618 numbers look insufficient for about 30 party members plus their kin, about 60 names and addresses. Wase traces this objection to Kendell F. Crossen in 1927.
- **Friedman and Kullback.** Kruh reports that Solomon Kullback wrote that he and William Friedman, of the Signal Intelligence Service, concluded from a statistical stylistic comparison that the writers of Ward's and Beale's texts "were the same person and thus that the whole affair was a hoax." This is a secondary report; Kullback's original was not found.

Sources: [Kruh 1988 full text in NSA doc656729](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF); [Wase 2020](https://ep.liu.se/ecp/171/019/ecp2020_171_019.pdf).

**Kruh, L. (1988). "The Beale Cipher as a Bamboozlement – Part II." *Cryptologia* 12(4):241–246. DOI 10.1080/0161-118891863007.** Primary source read in full; the NSA released a copy as doc656729, pp. 4–9.
- **Readability comparison.** A readability program compared Ward's text (168 sentences, 4,756 words) with Beale's text: the 4 Jan, 5 Jan and 8 May 1822 letters plus the B2 plaintext, 96 sentences and 2,837 words.
  - Average sentence length is 28.30 for Ward and 29.60 for Beale, both "very high" against the 20–25 norm.
  - Readability grades, use of compound sentences, use of AND, adjective/adverb use and normalized word-length distributions for 1–12 letters all closely match.

  — [NSA doc656729](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF)
- **Nickell 1982 as summarized by Kruh** (secondary):
  - Morriss is not associated with the Washington Hotel until 1823 (Lynchburg Virginian notice, 2 Dec 1823).
  - Beale's 1822 letter uses STAMPEDING, whose earliest printed source is 1883, and IMPROVISED, earliest 1837.
  - Stylometry with control samples from John Marshall, John Randolph and John Randolph Tucker: first-word-of-sentence frequencies, commas and semicolons per sentence, negatives, infinitives, passives and relative clauses. Beale and Ward match each other and differ from the controls.
  - Prof. Jean G. Pival's syntactic study: "the sharing of several extraordinary features constitutes… conclusive evidence that the same hand wrote both documents."

  Kruh concludes the treasure is "a very clever hoax, likely perpetrated by James B. Ward." — [NSA doc656729](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF)

**Nickell, J. (1982). "Discovered: The Secret of Beale's Treasure." *Virginia Magazine of History and Biography* 90(3):310–324. JSTOR 4248566.** The original was not accessed; the contents are known only through Kruh 1988 (above) and Wikipedia's reference list. — [JSTOR](https://www.jstor.org/stable/4248566); [Wikipedia](https://en.wikipedia.org/wiki/Beale_ciphers)
- **Methodological objection (forum, non-authoritative).** The Beale letters and the pamphlet are both known only through Ward, so the comparison is of two parts of one pamphlet, not of Beale against a text Ward is independently known to have written. — summarized in a [search result citing treasurenet](https://treasurenet.com/threads/why-nobody-had-seen-this.651098/page-3)

**King, J. C. (1993). "A Reconstruction of the Key to Beale Cipher Number Two." *Cryptologia* 17(3):305–317. DOI 10.1080/0161-119391867971.** Abstract only.
- From reconstructing the key used to encrypt B2, using the 1885 pamphlet versions of the ciphers, King reports "greater statistical anomalies in B1 than previously reported by Gillogly". He discusses explanations and AI techniques: heuristic search and probabilistic relaxation. The specific anomalies were not retrievable. — [T&F abstract](https://doi.org/10.1080/0161-119391867971)

**Chan, W. S. (2008). "Key Enclosed: Examining the Evidence for the Missing Key Letter of the Beale Cipher." *Cryptologia* 32(1):33–36. DOI 10.1080/01611190701577759.** Abstract only, plus Wase's summary.
- Chan corroborates a claim that the St. Louis Beacon's August 1832 uncollected-mail list holds a letter for "Robert Morriss". This is historical, not cryptanalytic. — [T&F abstract](https://doi.org/10.1080/01611190701577759); [Wase 2020](https://ep.liu.se/ecp/171/019/ecp2020_171_019.pdf)

**Mateer, T. D. (2013). "Cryptanalysis of Beale Cipher Number Two." *Cryptologia* 37(3):215–232. DOI 10.1080/01611194.2013.798517.** Abstract only.
- He solved B2 from a transcript of the original DoI and found it "much more difficult … than suggested in The Beale Papers", concluding "the Beale ciphers are likely a hoax". His notes say:
  - Ward's text uses "inalienable" vs "unalienable", and the character is not used in the cipher.
  - Reprints such as *Gold in the Blue Ridge* "corrected" cipher mistakes, so the original 1885 printing must be used.

  — [T&F abstract and notes](https://doi.org/10.1080/01611194.2013.798517)
- **Wase's summary of Mateer's B2 peculiarities** (secondary):
  - "a word was miscounted around position 630, as well as 670";
  - "480 was used to represent two different words";
  - "'self-evident' was counted as one word, instead of two";
  - "ten words were skipped around position 480".

  — [Wase 2020 HistoCrypt](https://ep.liu.se/ecp/171/019/ecp2020_171_019.pdf)

**Dooley, J. F. (2019). "The Beale Ciphers in Fiction." *Cryptologia* 43(4):344–358. DOI 10.1080/01611194.2018.1550691.** A review of 10 novels and one film; no cryptanalysis. — [T&F](https://doi.org/10.1080/01611194.2018.1550691)

**Wase, V. (2021; online 6 Oct 2020). "Benford's Law in the Beale Ciphers." *Cryptologia* 45(3):282–286. DOI 10.1080/01611194.2020.1821409.** Abstract only.
- All three ciphers deviate from Benford's law, "cipher 2 less so than 1 & 3". The uncracked ciphers "do not come from the same distribution as the cracked one" but "might share a similar random distribution", so B1 and B3 are either faked in a similar manner or share a key. — [T&F abstract](https://doi.org/10.1080/01611194.2020.1821409)

**Campanelli, L. (2023; online 21 Sep 2022). "A Statistical Cryptanalysis of the Beale Ciphers." *Cryptologia* 47(5):466–473. DOI 10.1080/01611194.2022.2116614.** Abstract and notes only.
- B2's encryption method produces an "ε-Benford" first-digit distribution with ε ≈ 0.15. B1 and B3 "show a statistically significant deviation from a 0.15-Benford's law", so they are either fake or encrypted by a different method. — [T&F](https://doi.org/10.1080/01611194.2022.2116614)

**Hsieh, M.-Y. (2026). "A reproducible re-examination of Beale ciphers B1 and B3: systematically closing the composite-cipher hypotheses, with methodological cautions." *Cryptologia* 50(5):550–561.** Online 4 Aug 2026; print issue dated 3 Sep 2026. DOI 10.1080/01611194.2026.2698071. The author is at the Center for Evidence-Based Medicine, Chung Shan Medical University Hospital, Taiwan; funding CSH-2022-C-023. The paper discloses AI-agent assistance. — [Crossref metadata](https://api.crossref.org/works/10.1080/01611194.2026.2698071); [T&F abstract](https://doi.org/10.1080/01611194.2026.2698071)
- **Data and corpus.** Statistics for B1/B2/B3:

  | | B1 | B2 | B3 |
  |---|---|---|---|
  | Count | 520 | 761 | 618 |
  | Max | 2906 | 1005 | 975 |
  | Unique | 298 | 183 | 263 |
  | Duplicate ratio | 0.43 | 0.76 | 0.57 |
  | Mean | 273.43 | 162.00 | 154.31 |

  The 10 key texts were: DoI, Constitution, Articles of Confederation, *Common Sense*, *Federalist*, King James Bible (KJV), Shakespeare, Watts's *Hymns*, Wirt's 1817 *Patrick Henry*, and Ward's pamphlet narrative. Irving and Cooper texts were used only for scoring-model robustness. — [Hsieh manuscript](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md); [phase-2 stats](https://github.com/myhsieh1002/beale-cipher-analysis)
- **Tokenization matters.** Splitting on whitespace **and hyphens** "is essential". Without it, the B2 positive control drops from 85% to 59% character match, "because the Beale enumeration counts hyphenated compounds as separate words". The B2 control matches 96 of the first 113 characters (85%), with bigram −2.82 and z = +12.5. — [Hsieh manuscript](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)
- **Decision rule.** Mean bigram log-probability under a KJV-trained model must be ≥ −3.0, *and* z must be ≥ +5 against 200 random-integer nulls. Reference levels: real English ≈ −2.6; random English-frequency letters −3.48; uniform letters −5.13. The best single-key decodes are B1 × Articles at −3.66 and B3 × Wirt at −3.67, both chance-level. — [Hsieh manuscript](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)
- **Gillogly anomaly quantified.** The 510 in-range B1 letters contain the 14-run `DEFGHIIJKLMMNO` exactly once; it is absent from B2 and B3. The run's probability is below 5×10^-5 under each of three nulls, 20,000 trials each:
  1. random English-frequency letters;
  2. random integers indexed into the DoI;
  3. first-difference resampling, which preserves B1's lag-1 autocorrelation of +0.25. Here the maximum observed run was 9 and the mean 3.6.

  An "alphabet-walking" construction model reaches runs of ≥14 in about 9% of trials at p = 0.20 and about 24% at p = 0.30, giving a likelihood ratio of at least 100:1 for construction. The DoI initial-letter bucket sizes for the run are 37, 36, 63, 19, 80, 68, 68, 10, 4, 34, 29, 29, 19, 147, so about 1.88×10^21 number tuples decode to the same string. — [Hsieh manuscript](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)
- **Composite closures.** Second layers tested:
  - Caesar 0–25;
  - Vigenère: 20 short keywords plus long Beale-thematic phrase keys;
  - autokey with 3 primers;
  - Beaufort with 8 long keys;
  - columnar transposition, periods 2–25 in identity order and periods 2–6 over all column permutations;
  - all 157,248 invertible Hill 2×2 matrices mod 26.

  None passes. The best transposition result is B3 × DoI at period 9, bigram −3.46 and z +1.49. The highest z, B1 × KJV × Caesar-1 at +6.6, collapses to −0.03 under an empirical-resample null; its bigram of −4.04 was never near English. — [Hsieh manuscript](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)
- **Vigenère-period test.** The full-string IoC of B1's DoI decode is 0.0865, inflated by the T-skewed key and above English's 0.067. Column IoC for periods 1–25 tracks a unigram-preserving shuffle null, with no z above +3. The Kasiski trigram gap GCD is 1, and the Friedman estimate 0.56. — [Hsieh manuscript](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)
- **Posteriors.**

  | Claim | Posterior |
  |---|---|
  | B2 is genuine | > 99.9% |
  | B1 is a hoax | ≈ 99% |
  | B1 has a Vigenère, transposition or Hill layer | < 0.5% each |
  | B3 is a hoax | ≈ 88–92% |

  For B3 the residual is assigned to untested Beale-locale keys, chiefly 1820s Lynchburg newspapers (*Lynchburg Press*, *The Virginian*). — [Hsieh manuscript](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)
- **Repo-only tests (Tier-1), not in the paper.**
  - Alternative extraction rules (last letter, second letter, position mod length): no hit.
  - Letter-indexing instead of word-indexing: dead. Even B2 × DoI falls to z = +0.79.
  - DoI offsets {0, 1, 2, 3, 5, 10, 50, 100, 500}: no B3 signal. B2 at offset 1 keeps z = +3.55.
  - Structural anomaly hunt: B1 × DoI is the only Bonferroni-significant max-run, at 14. B3's best is KJV max-run 6, p = 0.008, not significant.

  — [Hsieh repo report 06](https://github.com/myhsieh1002/beale-cipher-analysis)
- **Citation problems in Hsieh** (noted for the report writer):
  - The manuscript credits Benford's-law analysis to "Campanelli 2021", but the Benford paper is by Wase. The published reference list includes Wase's DOI.
  - One reference DOI, 10.1080/0161-118291857028, resolves to Berkovits, "Factoring via superencryption", not to Kruh 1982, whose correct DOI is 10.1080/0161-118291857190.

  — [Crossref reference list](https://api.crossref.org/works/10.1080/01611194.2026.2698071); [Crossref](https://api.crossref.org/works/10.1080/0161-118291857028)

### Inferences
- Gillogly's 195→194 (F→C) and 301→302 (H→O) remarks are exactly the off-by-one points where B2's own numbering diverges from a standard count. A Beale-numbered DoI should therefore turn the string into a clean `ABCDEFGHIIJKLMMNOO(PP)`. This **agrees** with the project's finding that the string is a clean a→o only under Beale's numbering.
  - Pelling's "corrected table" fixes 195 (giving `abcdefgh…`) but leaves 301 as h.
  - King's 1993 "greater statistical anomalies" probably come from the same Beale-numbering correction, but this is unverified.
- Hsieh's hyphen-splitting result is independent published support for the project's convention that hyphenated words count as two. Mateer, as reported by Wase, says "self-evident" was counted as **one** word, which partly conflicts. Either Mateer's baseline differs, or Beale was inconsistent.
- Hsieh's B2 control, 85% of the first 113 characters, is far below the project's 759/763. Hsieh used a modern DoI with only hyphen splitting, without Beale's marker-interval irregularities. So the project's figure is the stronger positive control.
- Hsieh's composite-cipher closure **agrees** with the project's "no classical second layer" result. So does holarchic's phase 12 (below). Hammer's 1981/1988 higher-order homophonic and anagram proposals are the main published **counter-position**.

### Gaps
- The full texts of Hammer 1979, Kruh 1982, King 1993, Mateer 2013, Campanelli 2022 and Hammer 1981/1988 were not accessed. Taylor & Francis is paywalled, and the Angelfire copies were unreachable. King's specific "greater anomalies", Mateer's exact DoI miscount positions, and Campanelli's test statistics are therefore unverified.
- I found no Cryptologia paper reporting Gillogly-type strings in B3.
- I found no published count of repeated consecutive pairs in B3.

---

## Q2. Carl Hammer's statistical studies (Sperry/UNIVAC, 1968–1988)

### Takeaway
Hammer's 1970 symposium paper was published as CACM 14(1), 1971, and the NSA released a copy (doc656733). It is the earliest serious computer-statistical study. Its methods were runs up/down, a logarithmic sort fit, autoregression at lags 2–30, modulo reductions, Kasiski divisors and chi-square letter fits. Benchmarks were 8 simulated codes; keys tried were 12 Magna Carta versions plus the DoI.

Hammer concluded the reverse of the later consensus: that B1/B3 "are 'for real'", probably used **letter-counting**, and are not Latin. His later Cryptologia papers kept arguing B1/B3 are genuine, as higher-order homophonics or anagrams.

### Cited Findings
- **Citation.** C. Hammer, "Signature Simulation and Certain Cryptographic Codes", invited paper at the Third Annual Simulation Symposium, Tampa, 14 Jan 1970. Published in *Communications of the ACM* 14(1):3–14, Jan 1971, DOI 10.1145/362452.362461. The NSA FOIA copy is doc656733 (41 pp., released 26 Dec 2001, case 41052). — [Crossref/ACM](https://doi.org/10.1145/362452.362461); [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
- **Origin of the group.** American Cryptogram Association (ACA) members met in Washington on 20 Sep 1968 (11 people) and agreed to use computers to compute "signatures" and simulate Beale's encoding. Three Fortran programs ran on a UNIVAC 1108:
  - **CRYPTA (analysis).** Mean, RMS, runs up/down, sort and first differences, mod-26 reduction with chi-square against English for all 26 shifts, cross-sums, autoregression at lags 2–30, and Kasiski divisors 2–36.
  - **CRYPTS (simulated encoding)** in three options: always restart the key search at word 1; resume where last left off; random choice.
  - **CRYPTT (decoding).** Five schemes: first letters with lags; last letters; word positions; letter positions excluding blanks; letter positions including blanks.

  — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
- **Benchmarks (11 data sets).**
  - B1, B2, B3;
  - rectangular random numbers (RS, 500 entries, B1-like mean);
  - Poisson random numbers (PS);
  - Hammer's hand-encoded simulation (HS), modern text encoded by hand against Beale's DoI;
  - "personalized random" codes from Robert Caldwell (CS) and Carl Nelson (NS);
  - CRYPTS outputs S1–S3.

  — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
- **Per-cipher statistics as printed** (OCR of the NSA copy). B2's maximum is printed as 994 although it is normally 1005, which may be an OCR or transcription issue.
  - **B1:** 520 entries, mean 273, range 1–2906. There is an excess of runs-down of length 1 and a shortage of runs-down of length ≥3; one significant autoregressive cycle, of length 16; and 12 significant modulo deviations, "most… even". Hammer suggests the encoder favored numbered words, as if only every other word was numbered.
  - **B2:** 763 entries, mean 162. Cycles of length 3, 5 and 17; 21 significant moduli, half even; Kasiski divisor 7.
  - **B3:** 618 entries, range 1–975, mean 153. Runs-up "extend far beyond the range to be expected from random numbers", with three runs-up of length 9. Cycles of length 3, 5, 11 and 17. Significant moduli 5, 10, 15, 20, 21, 25, "multiples of five dominate". Kasiski divisors 14 and 19 were judged spurious.

  — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
- **Comparative conclusions.** All three Beale ciphers resemble Poisson-distributed numbers more than uniform ones. HS and S1 match the runs pattern of the Beale ciphers, which suggests Beale "worked his way down the document, then jumped", never backwards. S1 and S2 "bracket" all three. Rectangular random numbers fail, so "none of the Beale Cyphers was constructed with the help of early random number tables, or by tossing coins or rolling dice". The absence of Kasiski structure is taken to rule out periodic ciphers such as Beaufort, Gronsfeld and Porta. — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
- **Key search.** Keys were 4 Latin and 8 English versions of the Magna Carta (from the Encyclopedia Britannica, Stubbs and Swindler; with and without preamble), Beale's DoI (6527 letters excluding spaces) and a 1968 modern text. Chi-square of pseudotext letter frequencies against English was averaged over:
  - Method I: first letters, lags −5 to +5;
  - Method II: last letters;
  - Method III: letter-count without spaces, lags −10 to +10;
  - Method IV: letter-count with spaces.

  The benchmark chi-square for the known B2 solution is 73. Latin keys were always worse, hence "with a very high degree of confidence that the keytext was not Latin". For the DoI line, the Method I→III chi-square reduction ratio was 3.5 for B2 but 6.58 and 6.50 for B1 and B3, against 5.55 for random PS. Hammer read this as B1/B3 favoring letter-counting. The DoI letter-count decode of B1 gives `EONECTONBOESOOHC…`. — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
- **Stated conclusions:**
  1. "Beale Cyphers 1 and 3 are 'for real.' They are not random doodles but do contain intelligence";
  2. the method is similar to B2's, and "very probabl[y] … a letter-counting" method excluding spaces and punctuation;
  3. the key text "is not Latin … it was English".

  He also writes: "Others before us have already ruled out the Declaration of Independence." The abstract says the signatures "indicate also very strongly that Mr. Beale's cyphers are for real". — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
- **Attached letter (pp. 24–25).** G. E. Mellen of Sperry Univac Nike Systems Division, St. Paul, wrote to Hammer on 3 Oct 1967. He judged mod-26/cyclic-additive searches "too sophisticated" for the circumstances, assumed the same general system as B2, and computed expected initial-letter counts per 200-word page. His hunch was that the message "was written out, and then a few letters here and there were enciphered from the same page". By 1981 Hammer listed Mellen among those dismissing the ciphers as a hoax. — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF); [Hammer 1981 abstract](https://doi.org/10.1080/0161-118191856075)
- **Hammer's later position.** As Beale Cypher Association (BCA) president he agreed with Gillogly that the string "couldn't appear by chance, but feels there must be an explanation". This appears in the sci.crypt FAQ copy that the NSA released as doc2453995. — [NSA doc2453995](https://www.nsa.gov/portals/75/documents/news-features/declassified-documents/beale-papers/doc2453995.pdf)
- **1979 press.** Hammer had been "for fifteen years… feeding millions of letter and number combinations into successive generations of Univac computers" and was "sure" the treasure exists. — [NSA doc656753 (magazine article)](https://www.nsa.gov/portals/75/documents/news-features/declassified-documents/beale-papers/doc656753.pdf)

### Inferences
- Hammer's signature evidence can now be explained by fabrication: non-uniformity, runs-down excess, mod-even and mod-5 preferences. Wase (2020) and holarchic show human number-generation biases in base 10, and the project finds B3 fabricator-like reuse.
- Hammer's own data foreshadow later findings:
  - B1's even-number preference (Wase's last-digit result);
  - B3's multiples of 5 and its long runs-up (Jarlve's 9.86σ; holarchic's serial correlation of 0.62).
- His "letter-counting" inference rests on a chi-square ratio with no reported significance test. Hsieh (2026) found letter-indexing destroys even the B2 control.
- Hammer's benchmark that B2's known solution gives chi-square 73, with 23 errors reported in his 1979 paper, implies about 97% letter accuracy for B2. That is consistent with the project's 759/763.

### Gaps
- Table 2 of the NSA copy (the CRYPTA comparative statistics) did not OCR, so its numeric values (runs counts, sort-fit A/B/s) are missing.
- I did not see the CACM version and so could not confirm whether it differs from the 1970 symposium text.

---

## Q3. NSA and government material: FOIA releases, Friedman, Riverbank, typescripts

### Takeaway
The NSA holds the Beale material as collected outside papers, not as agency analysis. The documents include:
- FOIA case 41052 (released 26 Dec 2001, re-posted 15 Jul 2021), 17 documents: Hammer's paper, Nelson's BCSC reports, Hart's 1964 typescript, magazine and newsletter clippings, BCA material, and a sci.crypt FAQ excerpt;
- William Friedman's 1949 correspondence, released in 2014;
- an annotated bibliography entry stating "W.F.F. believes it to be a complete but fascinating hoax";
- Riverbank Laboratories' (Fabyan's) 1925 opinion.

I found no NSA Technical Journal or Cryptologic Quarterly article on Beale. The only NSA-authored items are two 1988 *NSA Newsletter* features.

### Cited Findings
- **The collection.** NSA FOIA case 41052 items are stamped "Released by NSA on 26-Dec-2001". The NSA site lists "Beale Papers" under Historical Releases (re-posted 15 Jul 2021 on media.defense.gov). The Black Vault mirrors all 17 PDFs with titles. — [NSA Beale Papers page](https://www.nsa.gov/News-Features/Declassified-Documents/Beale-Papers/); [Black Vault index](https://www.theblackvault.com/documentarchive/the-beale-ciphers/)

  | Doc | Contents |
  |---|---|
  | 656779 | George L. Hart Sr., "The Beale Papers" (1964, 68 pp.), which includes the typescript |
  | 656733 | Hammer 1970 |
  | 656725, 656726 | Carl W. Nelson Jr. reports to the Beale Cyphers Study Committee (BCSC), 7 Mar 1970 and 15 Apr 1972 |
  | 656729 | Friedman bibliography entry, Friedman–Percy letters and Kruh 1988 |
  | 656742 | BCA Research Library list |
  | 656736 | BCA membership application |
  | 656724 | Thayer article |
  | 656743 | Al Masters, "Has the Beale Treasure Code Been Solved?" |
  | 656746, 656753, 656758, 656765, 656738 | Magazine and newspaper articles |
  | 656768, 656772 | *NSA Newsletter* items |
  | 2453995 | sci.crypt FAQ excerpt |

  — [Black Vault index](https://www.theblackvault.com/documentarchive/the-beale-ciphers/)
- **Friedman's verdict.** A bibliography entry ("Item 528") filed as the first page of doc656729 reads, in OCR: "...legend is of recurring interest. W.F.F. believes it to be a complete but fascinating hoax". It adds that the cryptographic system "(and which presumably underlies the other two)" seems designed to lure the unwary reader into "perfectly fruitless research… in searching for a key book." — [NSA doc656729](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF) (OCR'd in this project)
- **Friedman's 1949 letters.** Friedman wrote to Alfred Percy on 15 Aug 1949 and to Mrs Martha Rivers Adams of the Lynchburg *News* on 16 Jun 1949. He says he has postponed The Beale Papers but does "not intend by any means to drop the study which I initiated on them sometime ago." These are REF ID A69983, "Approved for Release by NSA on 04-02-2014". — local copy `data/raw/ia_1949/study1949.pdf` (Internet Archive); also pp. 2–3 of [NSA doc656729](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF)
- **Kullback's stylometric conclusion** with Friedman at the Signal Intelligence Service (SIS): "the writers of the two texts were the same person and thus that the whole affair was a hoax." Secondary only, via Kruh 1982 and 1988. — [Kruh 1988 in NSA doc656729](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF)
- **Riverbank Laboratories (Col. George Fabyan), 3 Feb 1925, quoted by Hart (1964).** Fabyan classed the cipher as "a complex substitution cipher—variable-key system, or pseudo code". Even if told the DoI was the key, a novice "would have been utterly baffled", so "the conviction follows that they were in possession of the key of not only No. 2, but also of No. 1 and No. 3", meaning the treasure "has long since been removed". Hart heard nothing further. Hart himself wondered whether Ward "might have written his manuscript based upon some figures he found, or made up". — [NSA doc656779](https://www.nsa.gov/news-features/declassified-documents/beale-papers/assets/files/doc656779.pdf)
- **Hart 1964 typescript.** This is the source of the NSA typescript of B1 (pp. 33–35) and B3 (pp. 37–39) with handwritten "from 1885 edition" corrections; the project has transcribed it. Who made the annotations was not established in anything I read. — [NSA doc656779](https://www.nsa.gov/news-features/declassified-documents/beale-papers/assets/files/doc656779.pdf)
- **Nelson BCSC reports (1970, 1972).** Carl W. Nelson Jr. was a retired intelligence officer described in the press as from the NSA/CIA milieu. The reports are mostly historical (genealogy, Lynchburg Press and Missouri Gazette microfilm, St. Louis mail lists), with some key testing:
  - key candidates drawn from Lynchburg Press bookstore advertisements;
  - 2,560 key units from Wirt's *British Spy* (6th ed., 1817);
  - Jefferson's report of 4 Jan 1822: rotating by ±1 word gives "a characteristic distribution of vowels typical of English", which Nelson called "an impression, not a statistic";
  - renumbering the DoI from word 994 ("sexes") and 822 ("fundamentally"; the page image reads 822, an earlier OCR gave 522 or 622; both are numbers in Hart's renumbering, Beale's 983 and 811) with shifted word and letter counts, all "negative for Beale 1 and 3".

  Nelson also logs the Dec 1924 submission of B1/B3 to Fabyan "with no results". — [NSA doc656725](https://documents.theblackvault.com/documents/nsa/bealepapers/doc656725.pdf); [NSA doc656726](https://www.nsa.gov/Portals/70/documents/news-features/declassified-documents/beale-papers/doc656726.pdf)
- **NSA-authored items.**
  - The *NSA Newsletter* of April 1988 ran a feature, "Solve the Cipher, Find a Treasure" (doc656768).
  - The June 1988 issue's "More Info on Unsolved Cipher" (doc656772) gives the BCA's address at P.O. Box 236, Warrington PA.

  Neither contains analysis. — [doc656768](https://documents.theblackvault.com/documents/nsa/bealepapers/doc656768.pdf); [doc656772](https://documents.theblackvault.com/documents/nsa/bealepapers/doc656772.pdf)
- **sci.crypt FAQ (doc2453995).** "Gillogly [GIL80] decrypted B1 with the DOI and found some unexpected strings, including ABFDEFGHIIJKLMMNOHPP". Hammer "agrees that this string couldn't appear by chance"; Gwyn is "unimpressed". The FAQ cites "Kruh [KRU88] gives a long list of problems with the story" and notes that "the correct version is based on the 1885 pamphlet" (John King). — [NSA doc2453995](https://www.nsa.gov/portals/75/documents/news-features/declassified-documents/beale-papers/doc2453995.pdf)

### Inferences
- The NSA's "Beale" holdings are best read as outside papers plus Friedman's private opinion. They show no official cryptanalytic program and no conclusion beyond Friedman's "complete but fascinating hoax".
- Friedman's annotation captures the same idea as Gillogly's later argument: a system designed to send people searching for a key book.
- Fabyan's 1925 opinion predates and contradicts both. It assumes genuineness and argues that Ward's B2 solution implies he had all three keys.

### Gaps
- I found no NSA Technical Journal, Cryptologic Spectrum, Cryptolog or Cryptologic Quarterly article on Beale. The National Security Archive's Cryptolog index was not searched item by item.
- I did not find the Kullback text (possibly his NSA oral history) or a Friedman/Kullback stylometric worksheet.
- The fuller citation for the Friedman bibliography "Item 528" (which bibliography) is unidentified.

---

## Q4. Beale Cipher Association (BCA) and BCSC symposia (1968 onward)

### Takeaway
The ACA group became the Beale Cypher Study Committee (BCSC, about 1968–72) and then the Beale Cypher Association. It held a First Symposium (listed as Washington DC, April 1972) and a Second Symposium (Washington DC, 8 Sep 1979). Its known "analyses" are:
- Hammer's computer signature work;
- Nelson's historical and key-testing reports;
- Per A. Holst's handbook and cryptography overview;
- research-library compilations: computer-sorted first, second, third and last letters of the DoI, the "Star-Spangled Banner", Genesis and John; Aron Truro's plots of the cipher elements; and McCoy's "Analysis of the words used by T. J. Beale".

The proceedings themselves were not found online.

### Cited Findings
- **BCA Research Library list (NSA doc656742).** The BCA was then at P.O. Box 216, Medfield MA. The list includes:
  - 101: Hammer, "Signature Simulation…";
  - 102: Hammer, "How did TJB encode B2?" (invited paper);
  - 201: Peter Holt, "computer sorted and printed first, second, third, as well as last, next to last, and third last letter of the Declaration of Independence";
  - 202–204: the same for "Oh Say Can You See", Genesis, and the Gospel of John;
  - 205: Aron Truro, "Graphic plot of the cipher elements of Beale's ciphers No. 1, 2, and 3";
  - 206: the DoI with the words Beale used underlined;
  - 207: M. W. McCoy, "Analysis of the words used by T. J. Beale in making up the Beale ciphers";
  - 901: Per A. Holst, "Handbook on the Beale Ciphers";
  - 902: "Proceedings of the First Beale Cipher Symposium; Washington DC, April, 1972";
  - 903: "Proceedings of the Second Beale Cipher Symposium; Washington DC, Sep. 1979";
  - 905: Holst, "Introduction to Cryptography – Overview", Aug 1979.

  The OCR of the dates is imperfect. — [NSA doc656742](https://www.nsa.gov/portals/75/documents/news-features/declassified-documents/beale-papers/doc656742.pdf)
- **Second symposium.** *Cryptologia* published "The Second Beale Cipher Symposium – Call for Papers", 3(3):191 (1979). — [T&F](https://doi.org/10.1080/0161-117991854034)
- **Press coverage of the second symposium.** A magazine article on the one-day symposium of the "200-member" BCA on 8 September lists the participants:
  - Hammer (Sperry Univac);
  - Per Holst (head of research, Foxboro);
  - "top cryptanalysts from the National Security Agency and the CIA, like Carl Nelson";
  - Col. J. J. Holland, who claimed a solution of B3.

  Hammer is quoted: "We are two hundred crackpots, but we have a lot o[f fun]". — [NSA doc656753](https://www.nsa.gov/portals/75/documents/news-features/declassified-documents/beale-papers/doc656753.pdf); Washington Post, H. Burchard, "Motley group gathers to solve ciphers to treasure", 7 Sep 1979 — [Google News archive](https://news.google.com/newspapers?nid=1755&dat=19790907&id=RP0jAAAAIBAJ&pg=6966,3100111)
- **Earlier press.** The Washington Post of 5 May 1972, "Leading cryptanalysts seek to break secret code reported to tell of buried treasure in Virginia", is consistent with a spring 1972 meeting. — via [Wikipedia reference list](https://en.wikipedia.org/wiki/Beale_ciphers)
- **Kruh's review.** Kruh reviewed BCA publications in "Beale Society Material: Book Reviews", *Cryptologia* 6(1):39 (1982). The content was not accessible. — [T&F](https://doi.org/10.1080/0161-118291856795)
- **Later BCA.** Addresses moved from Medfield MA to Warrington PA (1988) and Beaver Falls PA (1990s FAQ). In 1992 the BCA president, Robert Caldwell, reported 112 members. This is presumably, though not confirmed to be, the Robert Caldwell whose "personalized random data code" Hammer tested in 1970. — [NSA doc656772](https://documents.theblackvault.com/documents/nsa/bealepapers/doc656772.pdf); [NSA doc2453995](https://www.nsa.gov/portals/75/documents/news-features/declassified-documents/beale-papers/doc2453995.pdf); [NSA doc656729 p.10 clipping](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF)

### Inferences
- McCoy's "words used by T. J. Beale" and item 206 (the DoI with Beale's words underlined) are the earliest known attempts to reconstruct Beale's DoI numbering and word usage. They are directly relevant to the project's DoI-numbering work, but I could not obtain them.
- The 1972 date for the "First" symposium conflicts with sources that put a first meeting in 1968–69. The 20 Sep 1968 ACA meeting was a study-group meeting, not a symposium.

### Gaps
- I found no table of contents or papers for either set of proceedings online. Likely holdings are the Charles Babbage Institute (Carl Hammer papers), the BCA archive and the Viemeister/Kruh collections.
- Gillogly's 1980 paper is not known to have been presented at a BCA symposium.

---

## Q5. Academic theses, arXiv and conference papers, 2000–2026 (statistics, ML, homophonic solvers, key searches)

### Takeaway
Few peer-reviewed computational studies exist:
- **Nuhn, Schamper & Ney (EMNLP 2014):** the first automatic solution of B2. Their solver failed on B1 and B3.
- **Wase (HistoCrypt 2020):** base-10 last-digit and Benford bias in B1/B3 but not B2.
- **Wassmer (IACR ePrint 2024):** non-statistical arguments that B1/B3 encode nothing.
- **Hsieh (Cryptologia 2026),** covered in Q1.

Non-peer-reviewed repositories (holarchic 2026) are the most extensive key searches: 8,594 Gutenberg texts by word and 9,428 by letter index, with zero hits. I found no thesis that applies HMM, ML or homophonic solvers specifically to B1/B3.

### Cited Findings
- **Nuhn, M., Schamper, J. & Ney, H. (2014). "Improved Decipherment of Homophonic Ciphers." *Proc. EMNLP 2014*, pp. 1764–1768, Doha (RWTH Aachen).**
  - **Method.** Beam search with improved rest-cost estimation and extension order, and an 8-gram character language model trained on English Gigaword. The perplexity of the correct B2 plaintext falls from 18.35 at order 1 to 8.27 at order 8.
  - **B2 result.** Length 762 with 182 symbols, 4.18 observations per symbol. With a beam of 10M, 157 of 185 symbols were correct, a symbol error rate below 5.4%, "the first decipherment of part two" done automatically.
  - **B1/B3.** B1 has 520 symbols with 299 distinct (1.74 observations per symbol); B3 has 618 with 264 distinct (2.34). Neither yielded "any reasonable decipherments". It is "not clear whether the other parts are not a homophonic substitution cipher at all, or whether our algorithm is still not good enough".

  — [ACL Anthology D14-1184](https://aclanthology.org/D14-1184.pdf)
- **Wase, V. (2020). "The Role of Base 10 in the Beale Papers." *Proc. HistoCrypt 2020*, Linköping ECP 171:153–157. DOI 10.3384/ecp2020171019.**
  - **Last digit vs uniform.** Discrete Kolmogorov–Smirnov (KS) test with 1,000,000 Monte Carlo iterations. p = 0.4% (B1), 0.02% (B2), 0.4% (B3). B1 and B3 favor even numbers.
  - **Other bases.** Repeating the test in bases coprime to 10, B2's p-values stay small in every base, while B1 and B3 are "really rather large for all bases except 10, and its neighbors".
  - **Benford first digit.** 100,000 iterations. p = 0.043% (B1), 3.1% (B2), 0.004% (B3). B1 dips around bases 7–10.
  - **Two-sample KS.** B1 vs B3 has a "large valley at base 10".
  - **Conclusion.** The Beale Papers are "frauds". B1/B3 are "inherently different when viewed through the lens of base 10", and that is "damning evidence".
  - **Alternatives Wase notes.** The key may have 10 words per line or 10k lines per page.

  — [Wase 2020 PDF](https://ep.liu.se/ecp/171/019/ecp2020_171_019.pdf)
- **Wassmer, R. (2024). "Beale Cipher 1 and Cipher 3: Numbers With No Messages." IACR Cryptology ePrint Archive 2024/695.** Received 6 May 2024. Abstract only; the PDF is behind a bot-check.
  - Uses non-statistical methods. It correlates the locations of certain numbers in B1/B3 with positions in the pamphlet's DoI text, supported by "a long monotonically increasing Gillogly String in Cipher 1".
  - It compares words in the three Beale letters with number locations to address who the writer was, and uses letter-location sums "when they are the most plausible".
  - Concludes the ciphers "are unintelligible… designed to contain no intelligible sentences" as part of a "complex game".

  Wassmer also runs thethomasjbealehoax.com, according to Cipher Mysteries comments. — [ePrint 2024/695](https://eprint.iacr.org/2024/695); [Cipher Mysteries](https://ciphermysteries.com/other-ciphers/beale-papers)
- **holarchic/beale-ciphers (GitHub, "Complete (February 2026)").** Not peer-reviewed. The README states the analysis and code were produced mostly by Claude Opus 4.6 under a human's direction. The project already has a local copy at `data/raw/web/holarchic/`. — [GitHub](https://github.com/holarchic/beale-ciphers)
  - **Key search.** 8,594 Gutenberg texts as word keys and 9,428 as letter-index keys: "Zero hits".
  - **Other negatives.** DoI-variant hill-climbing: "No single edit improves all the Gillogly runs". Latin, French and Spanish bigrams: noise. Second layers (columnar transposition, all 157,248 Hill 2×2, autokey, Vigenère, Beaufort, IoC to period 25): "Nothing beats shuffled letters (p ≥ 0.17)", and the same searches recover a key planted on B2.
  - **Serial correlation:** B2 0.04, B1 0.25, B3 0.62.
  - **Distinct ratio:** B2 24% (180 of 763), B1 57%, B3 43%.
  - **Fitted model.** A forward page-scanning model fits B3 with a reset probability of about 0.01 using words 1–975, and B1 with about 0.65 using words 1–1300. Fit z-scores are 0.3/0.1 for B3 and 0.3/0.9 for B1.
  - **Fatigue gradient.** Serial correlation by quarter, Q1→Q4: B3 0.08 → 0.57 → 0.46 → 0.69 and B1 −0.07 → 0.26 → 0.31 → 0.36. Permutation p < 0.001 for B1 and < 0.0001 for B3.
  - **B2 homophones.** B2 is 43σ below random homophone choice (mean 64%). Every x is 1005 and every y is 811, 13 of 13.
  - **B3 length.** Simulated names, residences and kin average 1,194 characters, with zero simulations under 618.
  - **Bayes factors (hoax/genuine).** 8–1,800 for B1 and 150–5,400 for B3. A search-snippet summary claimed "≈ 2×10⁷", which conflicts with the current README.
  - **Beale-variant DoI.** 1,311 words, "eight changes from the standard text, plus three decode overrides". The README places the Gillogly string `abcdefghiijklmmno` at positions 187–203.
  - **Citation errors.** Its "Prior art" list misattributes "Breaking the Beale Cipher: Not Yet" to Gillogly in *Cryptologia* 4(3), and lists a non-existent "Wase, P. (2013)… *Cryptologia* 37(3)", conflated with Mateer 2013.
- **Hsieh repository (GitHub, with a Zenodo snapshot), supporting Cryptologia 2026.** The four-agent "adversarial review" flagged Pelling's double encipherment as the only unfalsified counter-hypothesis. The paper's §4.5–4.6 then falsified its Vigenère, transposition and Hill forms. — [GitHub](https://github.com/myhsieh1002/beale-cipher-analysis); [Zenodo](https://doi.org/10.5281/zenodo.21193924)
- **SJSU master's projects** on HMM and homophonic attacks (Zhong 2016; Vobbilisetty 2015) target Zodiac 340 and generic homophonics, not Beale. — [SJSU ScholarWorks 505](https://scholarworks.sjsu.edu/etd_projects/505)
- **Unrelated arXiv paper.** arXiv 2606.05078 (Bruton, Beloucif & Megyesi, Jun 2026; attention LSTMs for homophonic decipherment) does **not** test Beale. — [arXiv](https://arxiv.org/abs/2606.05078)
- **Unevaluated SSRN paper.** Crossref lists an SSRN paper, "Beale Ciphers Analysis. Locating Treasure" (DOI 10.2139/ssrn.3401824); its content was not examined. — [Crossref search result](https://doi.org/10.2139/ssrn.3401824)
- **Hobbyist statistics on Cipher Mysteries.** Jarlve (author of AZdecrypt) computed incremental-run significance of B1 4.61σ, B2 2.72σ and B3 9.86σ. An example B3 run is 21 34 77 319 374 382 675 684 717 864. Pelling reconstructs B1's table from B2's numbering and lists B2 copying slips: #223 '84'→'85'; #571 '108'→'10,8'. He holds that B1 is "not a hoax", and that B1 and B2 share homophone tables used "in some different manner". — [Pelling 2018a](https://ciphermysteries.com/2018/11/15/refining-beale-cipher-b1s-cipher-table); [Pelling 2018b](https://ciphermysteries.com/2018/12/22/the-improbable-world-of-beale-cipher-b1)
- **Pelling 2013 probability arithmetic.** Under a B2-aligned numbering, `abfdefghiijklmmnohpp` becomes `abcdefghiijklmmnohpp`, and `abcdefghiijklmmno` is "more than a thousand times more improbable" than `defghiijklmmno`. Further strings: `aabbplaaabwctltfif` → `baabadaaabbcdeffif`; `acbcddlbe` → `acbcddebe`. DoI initials: T 19.3%, A 13.5%, P 4.46%. — [Pelling 2013](https://ciphermysteries.com/2013/11/21/beale-ciphers-gillogly-strings-revisited)

### Inferences
- The only machine solver applied to all three ciphers (Nuhn et al.) solved B2 but could not separate "not homophonic" from "too sparse" for B1 and B3. Its distinct-symbol counts (299 and 264) are an independent data point for the project's homophone-reuse analysis.
- The project's Gutenberg search with both hyphen conventions goes beyond holarchic's 8,594-text search, which used holarchic's own 1,311-word DoI convention and a single tokenization. Hsieh tested only 10 keys. Hammer 1970 tested 12 Magna Carta versions plus the DoI.

### Gaps
- I found no peer-reviewed thesis (2000–2026) on B1/B3 specifically.
- The full text of Wassmer 2024 was not obtained (Cloudflare bot check, which was not bypassed), so its quantitative correlations are unknown.
- I found no published ML or neural attack on B1/B3.

---

## Q6. Specific findings cross-walk, and agreement or conflict with this project's results

### Takeaway
The literature broadly supports the project's conclusions: B2 is genuine; the B1 Gillogly string reflects DoI-based construction; there is no classical second layer; B3 is too short for its contents; and the letters and narrator are stylometrically one writer. The project's specific claims go beyond anything published: 759/763 B2 decode accuracy, a B1 split at about 207, and B3 having only 2 repeated consecutive pairs. The principal published dissent is Hammer (1970–1988), with Pelling's blog as a secondary dissent.

### Cited Findings
- **B2 encoding habits and DoI numbering errors.**
  - Hammer 1979: 23 errors, about 1 per 33 letters. — [Gillogly 1980](https://web.archive.org/web/20060126085231/http://members.fortunecity.com/jpeschel/gillog3.htm)
  - Mateer 2013, via Wase: miscounts near 630 and 670; 480 used for two words; "self-evident" counted as one; 10 words skipped near 480. — [Wase 2020](https://ep.liu.se/ecp/171/019/ecp2020_171_019.pdf)
  - Hsieh 2026: hyphenated compounds are counted as separate words; hyphen-splitting takes the B2 control from 59% to 85%. — [Hsieh](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)
  - holarchic: a 1,311-word variant with 8 edits and 3 overrides; x = 1005 and y = 811. — [holarchic](https://github.com/holarchic/beale-ciphers)
  - Pelling: B2 "numerical shifts" plus about 7 copying slips. — [Pelling 2018a](https://ciphermysteries.com/2018/11/15/refining-beale-cipher-b1s-cipher-table)
  - Ward's text reads "inalienable". — [Mateer 2013 note 1](https://doi.org/10.1080/01611194.2013.798517)
- **Gillogly-string probability.**
  - Gillogly: about 10^-14 per position and 10^12:1 overall. — [Gillogly 1980](https://web.archive.org/web/20060126085231/http://members.fortunecity.com/jpeschel/gillog3.htm)
  - Hsieh: p < 5×10^-5 under three nulls; likelihood ratio ≥ 100:1 for construction. — [Hsieh](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md)
  - Pelling: corrected numbering makes it more than 1000× rarer. — [Pelling 2013](https://ciphermysteries.com/2013/11/21/beale-ciphers-gillogly-strings-revisited)
  - holarchic: an alphabet-lapse rate of 70% yields runs ≥ 17 in about 11% of simulations. — [holarchic](https://github.com/holarchic/beale-ciphers)
- **Serial correlation and runs.**
  - Hammer: B3 has three runs-up of length 9; all three ciphers show excess length-1 runs-down. — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
  - Jarlve: B1 4.61σ, B2 2.72σ, B3 9.86σ. — [Pelling 2018a](https://ciphermysteries.com/2018/11/15/refining-beale-cipher-b1s-cipher-table)
  - B1 lag-1 autocorrelation of +0.25 (Hsieh); serial correlation of B1 0.25, B2 0.04, B3 0.62 (holarchic). — [Hsieh](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md); [holarchic](https://github.com/holarchic/beale-ciphers)
- **Last-digit and first-digit bias.**
  - Hammer: B1 mod-even and B3 mod-5 preferences. — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
  - Wase 2020: KS last-digit p = 0.4%, 0.02%, 0.4%; base-10-specific for B1/B3. — [Wase 2020](https://ep.liu.se/ecp/171/019/ecp2020_171_019.pdf)
  - Wase 2021 (Benford) and Campanelli 2022 (ε ≈ 0.15 for B2; B1/B3 deviate). — [Wase 2021](https://doi.org/10.1080/01611194.2020.1821409); [Campanelli](https://doi.org/10.1080/01611194.2022.2116614)
  - holarchic: Wase's last-digit signal "holds for B3 and not B1"; all three fail Benford at p < 0.001. — [holarchic](https://github.com/holarchic/beale-ciphers)
- **Distinct numbers and homophone reuse.**
  - Nuhn: 299/182/264 distinct; 1.74/4.18/2.34 observations per symbol. — [Nuhn et al. 2014](https://aclanthology.org/D14-1184.pdf)
  - Hsieh: 298/183/263; duplicate ratio 0.43/0.76/0.57. — [Hsieh repo](https://github.com/myhsieh1002/beale-cipher-analysis)
  - holarchic: distinct ratio B2 24%, B1 57%, B3 43%; B3 and B1 homophone preferences are independent (Jaccard z = −0.4). — [holarchic](https://github.com/holarchic/beale-ciphers)
- **Whether B1/B3 match B2's habits.**
  - Hammer 1970: B1/B3 were "written in a slightly different manner" from B2 (chi-square ratio test), but use the same general method. — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF)
  - Wase and Campanelli: digit distributions differ from B2's. — [Wase 2021](https://doi.org/10.1080/01611194.2020.1821409); [Campanelli](https://doi.org/10.1080/01611194.2022.2116614)
  - holarchic: B2 shows no scanning (SC 0.04) while B1/B3 scan. — [holarchic](https://github.com/holarchic/beale-ciphers)
- **B3 length.**
  - Crossen 1927, via Kruh 1982 and Wase: 618 signs for 30 people. — [Wase 2020](https://ep.liu.se/ecp/171/019/ecp2020_171_019.pdf)
  - Kruh 1988: about 60 names and addresses. — [NSA doc656729](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF)
  - holarchic simulation: mean 1,194 characters. — [holarchic](https://github.com/holarchic/beale-ciphers)
- **Stylometry.** Friedman/Kullback (secondary), Kruh 1988 and Nickell 1982 with Pival: the same writer for the Beale letters and Ward's narrative. — [NSA doc656729](https://media.defense.gov/2021/Jul/15/2002763561/-1/-1/0/DOC656729.PDF)
- **Key texts tested in the literature.**

  | Who | Keys |
  |---|---|
  | Hammer 1970 | 12 Magna Carta versions (4 Latin, 8 English), Beale's DoI, a modern text |
  | Nelson 1970–72 | Lynchburg Press-advertised books, Wirt's *British Spy*, Jefferson's 4 Jan 1822 report, DoI renumbered from 994 and 822 |
  | BCA library | DoI, "Star-Spangled Banner", Genesis, John (first, second, third and last letters) |
  | Hsieh 2026 | 10 texts |
  | holarchic | 8,594 and 9,428 Gutenberg texts |
  | Mentioned in passing | Fabyan 1925 and Hart: DoI only. Gillogly 1980: "many documents have been tried". |

  — [NSA doc656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF); [NSA doc656725](https://documents.theblackvault.com/documents/nsa/bealepapers/doc656725.pdf); [NSA doc656742](https://www.nsa.gov/portals/75/documents/news-features/declassified-documents/beale-papers/doc656742.pdf); [Hsieh](https://github.com/myhsieh1002/beale-cipher-analysis/blob/HEAD/cryptologia-submission/manuscript.md); [holarchic](https://github.com/holarchic/beale-ciphers)

### Inferences (project findings vs prior work)

| Project finding | Prior work | Status |
|---|---|---|
| B2 decodes 759/763 with Beale's numbering: hyphenated words as two, irregular marker intervals | Hammer 1979 (23 errors, about 97%); Mateer (miscounts near 480/630/670, 10 skipped words); Hsieh (hyphen-splitting essential, but only 85%) | **Agrees in direction, exceeds in accuracy.** The project's figure is the highest published. Mateer's reported "self-evident counted as one word" is a possible conflict to check. |
| B1's first ~206 numbers are alphabet walks; the Gillogly string is a clean a→o only under Beale's numbering | Gillogly's own 195/194 and 301/302 off-by-one notes; Pelling's corrected table (abf→abc); King 1993's "greater anomalies"; Hsieh/holarchic construction models | **Agrees.** Gillogly and Pelling saw the two shifts; nobody published the full "clean under Beale's numbering" reconstruction across the first ~206 positions. King 1993 may have and should be checked. |
| B1 is two pieces split at ~207 | The Gillogly string ends at position 207 (Campanelli: 188–207); holarchic finds rising serial correlation across quarters but no split | **No direct precedent.** Novel, and consistent with the string's end point. |
| No classical second layer decodes B1/B3 | Hsieh 2026 and holarchic phase 12 (both exhaustive Hill 2×2 etc.); Gillogly left it open; Hammer 1981/1988 propose higher-order homophonics or anagrams; Pelling suspects multi-layer | **Agrees** with Hsieh and holarchic; **conflicts** with Hammer and Pelling. |
| B3 too short for its claimed contents | Crossen 1927, Kruh 1982/1988, holarchic (mean 1,194 characters) | **Agrees.** |
| B3 reuses numbers like a fabricator (only 2 repeated consecutive pairs) | Hammer (long runs-up, mod-5 preference), Jarlve 9.86σ, holarchic SC 0.62 with reset ≈ 0.01, distinct ratio 43% | **Agrees in spirit.** No published consecutive-pair count found. |
| Stylometry ties the Beale letters to the narrator | Friedman/Kullback (via Kruh), Kruh 1988, Nickell 1982 (with Pival and controls), Wassmer 2024 | **Agrees.** Caveat: all comparisons are within Ward's pamphlet. |
| Full Gutenberg key search with both hyphen conventions | holarchic: 8,594 + 9,428 texts, zero hits, one convention | **Prior partial precedent.** The project's two-convention search is broader. |

### Gaps
- No published source counts B3's repeated consecutive pairs or reports B1's split point. These cannot be cross-checked.
- King 1993's reconstruction, Mateer's exact list of miscounts and McCoy's BCA word analysis are the most relevant unseen sources for the DoI-numbering claims. Retrieving them (Cryptologia via a library; BCA archives) is recommended.
- Viemeister (1987/1997) and Kahn's *The Codebreakers* (1967, pp. 771–772, as cited by Gillogly) were not consulted for further pointers.

### Master citation list (for the report writer)
1. Ward, J. B. (1885). *The Beale Papers*. Lynchburg: Virginian Book and Job Print.
2. Hammer, C. (1970). "Signature Simulation and Certain Cryptographic Codes", 3rd Annual Simulation Symposium, Tampa. Published as *CACM* 14(1):3–14 (1971), DOI 10.1145/362452.362461. NSA doc656733.
3. Nelson, C. W., Jr. (1970; 1972). "Historical and Analytical Studies in Relation to the Beale Cyphers", reports to the BCSC. NSA doc656725 and doc656726.
4. Hammer, C. (1979). "How Did TJB Encode B2?" *Cryptologia* 3(1):9–15. DOI 10.1080/0161-117991853747.
5. Anon. (1979). "The Second Beale Cipher Symposium – Call for Papers." *Cryptologia* 3(3):191. DOI 10.1080/0161-117991854034.
6. Gillogly, J. J. (1980). "The Beale Cipher: A Dissenting Opinion." *Cryptologia* 4(2):116–119. DOI 10.1080/0161-118091854979.
7. Hammer, C. (1981). "Higher-Order Homophonic Ciphers." *Cryptologia* 5(4):231–242. DOI 10.1080/0161-118191856075.
8. Kruh, L. (1982). "Beale Society Material: Book Reviews." *Cryptologia* 6(1):39. DOI 10.1080/0161-118291856795.
9. Kruh, L. (1982). "A Basic Probe of the Beale Cipher as a Bamboozlement." *Cryptologia* 6(4):378–382. DOI 10.1080/0161-118291857190.
10. Nickell, J. (1982). "Discovered: The Secret of Beale's Treasure." *Virginia Magazine of History and Biography* 90(3):310–324. JSTOR 4248566.
11. Hammer, C. (1988). "Second Order Homophonic Ciphers." *Cryptologia* 12(1):11–20. DOI 10.1080/0161-118891862747.
12. Kruh, L. (1988). "The Beale Cipher as a Bamboozlement – Part II." *Cryptologia* 12(4):241–246. DOI 10.1080/0161-118891863007.
13. King, J. C. (1993). "A Reconstruction of the Key to Beale Cipher Number Two." *Cryptologia* 17(3):305–317. DOI 10.1080/0161-119391867971.
14. Chan, W. S. (2008). "Key Enclosed: Examining the Evidence for the Missing Key Letter of the Beale Cipher." *Cryptologia* 32(1):33–36. DOI 10.1080/01611190701577759.
15. Mateer, T. D. (2013). "Cryptanalysis of Beale Cipher Number Two." *Cryptologia* 37(3):215–232. DOI 10.1080/01611194.2013.798517.
16. Nuhn, M., Schamper, J., Ney, H. (2014). "Improved Decipherment of Homophonic Ciphers." *EMNLP 2014*, 1764–1768. https://aclanthology.org/D14-1184.pdf
17. Dooley, J. F. (2019). "The Beale Ciphers in Fiction." *Cryptologia* 43(4):344–358. DOI 10.1080/01611194.2018.1550691.
18. Wase, V. (2020). "The Role of Base 10 in the Beale Papers." *HistoCrypt 2020*, ECP 171:153–157. DOI 10.3384/ecp2020171019.
19. Wase, V. (2021). "Benford's Law in the Beale Ciphers." *Cryptologia* 45(3):282–286. DOI 10.1080/01611194.2020.1821409.
20. Campanelli, L. (2023). "A Statistical Cryptanalysis of the Beale Ciphers." *Cryptologia* 47(5):466–473. DOI 10.1080/01611194.2022.2116614.
21. Wassmer, R. (2024). "Beale Cipher 1 and Cipher 3: Numbers With No Messages." IACR ePrint 2024/695.
22. Hsieh, M.-Y. (2026). "A reproducible re-examination of Beale ciphers B1 and B3…" *Cryptologia* 50(5):550–561. DOI 10.1080/01611194.2026.2698071. Code at Zenodo, DOI 10.5281/zenodo.21193924.
23. holarchic (2026). *beale-ciphers* (GitHub, not peer-reviewed). https://github.com/holarchic/beale-ciphers
24. Pelling, N. *Cipher Mysteries* posts (2010–2018), not peer-reviewed.
25. NSA FOIA case 41052 "Beale Papers" release (26 Dec 2001; re-posted 15 Jul 2021), and the Friedman 1949 letters (REF ID A69983, released 2 Apr 2014).
