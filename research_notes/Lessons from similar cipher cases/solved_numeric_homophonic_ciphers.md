# How historical numeric, homophonic and nomenclator ciphers comparable to Beale were broken, and which routes the Beale project has not tried

Scope note: for each case these notes record (a) the technique that broke it, (b) how much ciphertext there was, (c) what it took, and (d) whether it transfers to Beale. Reference figures used throughout: B1 = 520 numbers, 298 distinct, max 2906 (1.74 tokens per distinct number); B3 = 618 numbers, 263 distinct, max 975 (2.35 tokens per number). Nuhn et al. (2014) count 299 and 264 distinct, a small transcription difference that does not matter here. "Multiplicity" means distinct symbols ÷ length: B1 ≈ 0.57, B3 ≈ 0.43.

## Q1. Zodiac Z408 (1969) and Z340 (solved 2020): which observations and tools cracked them, and what did they need?

### Takeaway
Z408 has 408 symbols, 54 of them distinct (7.55 per symbol), and fell to plain cribs within days. Z340 has 340 symbols, 63 distinct. It fell only after three steps: a statistical anomaly (repeated bigrams peaking at period 19), a brute-force enumeration of transposition schemes fed to a tuned simulated-annealing solver (AZdecrypt), and finally manually inserted cribs, because the first 153-symbol section (multiplicity 0.41) was too short for the solver alone at 5- and 6-gram scoring. B3's multiplicity (0.43) is about the same as that unsolved-without-cribs section. B1 (0.57) is worse than anything solved key-free.

### Cited Findings
**Z408**
- Solved by Donald and Bettye Harden on 8 Aug 1969. It is homophonic, has no symbols for J, Q or Z, and its last 18 characters are garbled. — [Oranchak, Blake & Van Eycke 2024, arXiv 2403.17350](https://arxiv.org/html/2403.17350v1)
- The Hardens' method was cribbing. They guessed that the message begins with "I" and contains "KILL"/"KILLING"/"I LIKE KILLING". One account says it took them about 20 hours. — [History.com (Craig Bauer)](https://www.history.com/articles/the-zodiac-ciphers-what-we-know); search-result summary, secondary
- Z408's homophones for a given letter are largely used in cyclic order (homophone cycling). — search-result snippet citing a paper; see [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1), which also notes cycling is "suppressed" in Z340
- First fully automatic solution: Ravi & Knight (ACL 2011), "Bayesian Inference for Zodiac and Other Homophonic Ciphers". It combines letter n-gram language models with a word dictionary and samples with Bayesian inference. It reports almost 100% accurate decipherments of simple and homophonic ciphers. — [ACL Anthology P11-1025](https://aclanthology.org/P11-1025/)
- Nuhn, Schamper & Ney (EMNLP 2014) used beam search with an 8-gram character LM and an optimized "extension order". They solved Z408 with a beam of 26 in under 10 seconds, against 48 hours of CPU and a beam of millions for the 2013 method. — [Nuhn et al. 2014](https://2014.emnlp.org/papers/pdf/EMNLP2014184.pdf)

**Z340**
- Layout: 340 characters on a 17-wide × 20-row grid, 63 distinct symbols. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- The key statistic was repeated bigrams:
  - At period 1, Z340 has 25 repeats, only 1.36 SD above the shuffle mean of 20. Z408 has 62 (7.52 SD).
  - At period 19, Z340 has 37 repeats. The next-best periods, 5, 39 and 85, give 30, 29 and 28.
  - Manipulations push the count higher: mirroring, column period 2 combined with linear period 18 gives 44, and moving the last column gives 45.
  - No period from 2 to 204 beats period 1 for Z408. This is the control that showed Z340 had been transposed. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- The period-19 signal was found independently by the forum user "daikon" and by Jarl Van Eycke, the author of AZdecrypt. Sam Blake showed it was really a pseudo-period (period 18 when wrapping vertically). — [Wolfram blog 2021](https://blog.wolfram.com/2021/03/24/the-solution-of-the-zodiac-killers-340-character-cipher/); [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- A false start: on 17 May 2020 Van Eycke proposed a transposition that raised the count from 25 to 42 repeats, but AZdecrypt produced nothing from it. The authors blame Zodiac's encipherment errors. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- The search process:
  - Blake enumerated billions of transposition schemes, using one, two or three horizontal or vertical splits, and kept those above repeat-count thresholds.
  - 655,088 variants were rerun in AZdecrypt on 2 Dec 2020, upgraded from 5-gram to 6-gram statistics, with automatic word-space insertion.
  - The next day, one candidate (a (1,2)-decimation of rows 1–9) showed HOPE YOU ARE / TRYING TO CATCH ME / THE GAS CHAMBER, about 23% of the text. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- Cribs were needed to finish:
  - AZdecrypt gave a negative result on section 1 (153 symbols, 63 distinct, multiplicity 63/153 ≈ 0.41, against 0.13 for Z408) without cribs.
  - Oranchak inserted the three phrases as cribs. That fixed 27 of 63 symbols (about 43% of the key) and 83 of 153 characters, and AZdecrypt then recovered the rest.
  - A footnote says AZdecrypt could solve section 1 without cribs only with 7-gram or higher statistics. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- Errors and irregularities that had to be modeled:
  - The 20 rows split into sections: rows 1–9, rows 10–18, row 19 and row 20.
  - One symbol was skipped on line 15, which needed a circular shift to fix.
  - "LIFE IS" was left untransposed.
  - Words in the last two lines were written in reverse.
  - The plaintext contains misspellings (e.g. PARADLCE, WORV, VNOW). — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- Tools:
  - AZdecrypt is a tuned simulated-annealing solver. It is said to solve up to 200 homophonic ciphers a second on an 8-core CPU at a 99%+ rate, supports up to 8-grams, and includes entropy in its score.
  - ZKDecrypto is a tabu hill-climber; it was run on the University of Melbourne's Spartan supercomputer.
  - Louie Helm's modular method cut 8-gram memory to 16 GB or less. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- Unicity: von zur Gathen estimated the unicity distance at 152 or less, so Z340's 340 symbols exceed it.
- Z13 and Z32 stay unsolved. Under simple substitution they fall below the unicity distance: "thousands of solutions" can be produced for Z13, and 29 of Z32's 32 symbols are unique. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)

### Inferences
- **Transferable to Beale?**
  - The period-sweep bigram test transfers, and the project has already run it.
  - What has not been run is the **Z340 endgame**: higher-order scoring (7–8-gram) and inserted cribs. Z340 section 1, at multiplicity 0.41, was *not* solvable by AZdecrypt with 5/6-grams but became solvable with 7-grams or cribs. B3 (0.43) is in the same regime. So a negative quadgram-annealing result on B3 is weak evidence that B3 is not a homophonic cipher.
  - B1 (0.57) lies beyond every documented key-free homophonic solve.
- Z340 also teaches that a cipher need not be uniform. It had sections, one-off skipped symbols, reversed words and misspellings. A solver that assumes one clean key over the whole of B1 or B3 could miss a mostly correct solution.

### Gaps
- No primary account details the Hardens' step-by-step method beyond the cribs; the "20-some hours" figure is secondary.
- The total compute time for the Z340 search is not stated in the parts of the paper that were read.

## Q2. Copiale, Mary Stuart, Charles V and other DECODE-era cases: which algorithms and tricks worked?

### Takeaway
None of these was solved by a generic solver alone. Each needed a structural insight first: which symbols are spaces, nulls or nomenclator entries; that the units are syllables rather than letters; or what the language is. After that came language-model-guided search (Copiale: automatic attacks across 43 languages, then digraph/trigraph-guided manual work; Mary Stuart: an SA/hill-climbing program plus a manual concordance). In one case the key came from a related document (Charles V: sister letters with marginal decipherments). Generic solvers failed on the Charles V letter even at 1,767 symbols over 125 types (about 14 per symbol). The reason was a model mismatch (syllabic symbols for vowels), not too little text.

### Cited Findings
**Copiale cipher (Knight, Megyesi & Schaefer, BUCC/ACL workshop 2011)**
- 75,000 handwritten characters, no word spacing, about 90 distinct symbol types. — [Knight, Megyesi & Schaefer 2011](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf)
- **Context clustering:**
  - For each symbol they built a vector of the counts of symbols preceding it, concatenated with a vector of the counts following it.
  - They clustered symbols bottom-up by cosine distance (SciPy).
  - The clusters exposed families: circumflexed letters, unaccented Roman letters, and the group (y, !, Y). — [same](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf)
- **The first hypothesis was wrong.** They assumed the Roman letters carried the message and the rest were nulls. Automatic simple-substitution attacks under German, English, Latin and 40 other languages, using the Knight et al. 2006 joint language-ID-plus-decipherment method, all failed. — [same](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf)
- A homophonic attack first validated on a synthetic homophonic cipher gave nonsense on Copiale, with only a "very slight" preference for German. — [same](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf)
- **The manual breakthrough:**
  - The symbol pair "?-" behaves like German CH, which is nearly always C-then-H, much like English QU.
  - From that, "?-^" = CHT.
  - They retracted any hypothesis that produced poor German digraphs or trigraphs.
  - Clusters allowed "leaps": once y = I was established, Y and ! were also I, and all five circumflexed letters were E. This gave more than 50 mappings. — [same](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf)
- **Reversal:** reading "CEREMONIE ? DER" showed that the unaccented Roman letters were *spaces*, the opposite of the starting hypothesis.
- **Leftovers:** large symbols turned out to be logograms for secret names and organizations. G = EN/EM and similar ambiguities remained. — [same](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf)
- Knight deciphered most of the text "in a few weeks" using intuition plus computing. — [USC News 2011](https://today.usc.edu/usc-scientist-cracks-mysterious-copiale-cipher/)

**Mary Stuart's letters (Lasry, Biermann & Tomokiyo, Cryptologia 47(2):101–202, 2023)**
- More than 50 letters from 1578–1584, held in the BnF and mislabeled as Italian. — [CrypTool 2023](https://cryptool.org/en/posts/marystuartciphers); [NPR 2023](https://www.npr.org/2023/02/10/1155701113/mary-queen-of-scots-ciphers-prison-letters)
- More than 200 distinct symbols.
- Homophonic substitution plus symbols for common words, word segments and names. It also has special symbols meaning "double the previous symbol" and "disregard the previous symbol" (a null or trap device). — [National Geographic 2023](https://www.nationalgeographic.com/history/article/mary-queen-of-scots-encrypted-letters-france); [Scientific American](https://www.scientificamerican.com/article/scientists-decipher-50-letters-from-mary-queen-of-scotts-before-her-beheading1/)
- **Algorithm:**
  - CrypTool describes the work as "Simulated Annealing" plus more than a year of manual work.
  - Mental Floss and NPR call it "hill climbing".
  - National Geographic says Lasry's own program "only got him partway". The rest came from a manual concordance of each unknown symbol's occurrences, with guessing and backtracking. — [CrypTool](https://cryptool.org/en/posts/marystuartciphers); [Mental Floss](https://www.mentalfloss.com/history/royalty/mary-queen-of-scots-long-lost-letters-codebreakers); [NatGeo](https://www.nationalgeographic.com/history/article/mary-queen-of-scots-encrypted-letters-france)
- **Language:**
  - Italian (taken from the catalog label) was a dead end.
  - Switching to French made the cipher give way.
  - "ma liberté", "fils" and feminine word endings pointed to Mary; "Walsingham" confirmed it. — [NatGeo](https://www.nationalgeographic.com/history/article/mary-queen-of-scots-encrypted-letters-france); [NPR](https://www.npr.org/2023/02/10/1155701113/mary-queen-of-scots-ciphers-prison-letters)

**Charles V to Saint-Mauris, 22 Feb 1547 (Pierrot & Desenclos, HistoCrypt 2023, DOI 10.3384/ecp195704)**
- A 3-page letter: about 1,767 cipher symbols and 125 distinct.
  - 75 are "complex" symbols, built on 17 root shapes plus dots or hyphens.
  - 50 are simple; 8 of those appear only once.
  - The most frequent are "huit" (8.3%) and "plus" (7.8%). — [Pierrot & Desenclos](https://ecp.ep.liu.se/index.php/histocrypt/article/view/704)
- **From-scratch attempts that failed:**
  - Matching sets of symbols whose cumulative frequency fits a letter's frequency (e.g. 7.8 + 6.2 + 3.1 = 17.1% ≈ French 'e' at 17.2%).
  - Mining repeats of 11, 10, 8 and 7 symbols as whole words.
  - A constrained vowel/consonant partition search: 2^125 partitions, cut down by allowing at most 3 consecutive vowels or consonants. On the 14 most frequent symbols (16,384 sub-partitions) only two full partitions survived, and both were a dead end.
  - Hunting for nulls through interspersed repeats; nulls proved too rare to detect.
  - The authors say "brute force attacks were hopeless and cleverer methods were unsuccessful." — [same](https://ecp.ep.liu.se/index.php/histocrypt/article/view/704)
- **What partly worked:** basic statistics correctly showed there was no word-space symbol. They also correctly guessed some letter values ('n', 's', 'u', 'i', 'e') and some homophone pairs. — [same](https://ecp.ep.liu.se/index.php/histocrypt/article/view/704)
- **What broke it:** other letters in the same correspondence (Besançon, Granvelle 70), enciphered with nearly the same key and **deciphered in the margin**. Later the key was merged with earlier partial reconstructions (Stix 1934–36; Tomokiyo 2022; Potter 2013). — [same](https://ecp.ep.liu.se/index.php/histocrypt/article/view/704)
- **Why scratch methods failed:**
  - Each consonant had one symbol and each vowel two.
  - A consonant followed by a vowel could instead be written as one complex symbol, with a diacritic giving the vowel: dot below = a, dot above = i, hyphen below = o, dot left = u, no mark = e.
  - There were separate symbols for doubled consonants.
  - The nomenclator was "quite easy" to reconstruct from historical context. — [same](https://ecp.ep.liu.se/index.php/histocrypt/article/view/704)

**DECODE / DECRYPT corpus-level findings**
- In a study of the DECODE database (~2,900 sources: 1,227 ciphers and 1,665 keys), 1,384 of 1,610 keys contained nomenclatures, and 96% of the keys studied contained named entities. — [Megyesi, Tudor, Láng, Lehofer, Kopal & Waldispühl, "What Was Encoded in Historical Cipher Keys in the Early Modern Era?", HistoCrypt (c. 2022)](https://ecp.ep.liu.se/index.php/histocrypt/article/download/404/362)
- Over time:
  - The share of keys whose nomenclatures include numbers rose from about 20% in the 15th century to over 50% in the 18th.
  - Syllables became common in the 17th century and are present in almost all 18th-century keys with nomenclatures.
  - Nomenclatures grew from short name lists into codebooks. — [same](https://ecp.ep.liu.se/index.php/histocrypt/article/download/404/362)
- Papal ciphers from the 16th–18th centuries: a large Vatican set was transcribed, most keys were recovered, and the texts were decrypted with CrypTool. — [Lasry, Megyesi & Kopal, Cryptologia 45(6):479–540 (2021), doi 10.1080/01611194.2020.1755915](https://api.crossref.org/works/10.1080%2F01611194.2020.1755915)
- Lasry's 2018 Kassel PhD thesis ("A Methodology for the Cryptanalysis of Classical Ciphers with Search Metaheuristics", ISBN 978-3-7376-0458-1) frames attacks as local search, mainly hill climbing and simulated annealing, including nested hybrids. — [dblp](https://dblp.uni-trier.de/rec/phd/dnb/Lasry18.html); [CrypTool 20-years slides](https://www.cryptool.org/media/post-contents/20-years-cryptool/CT20years_Modern_Cryptanalysis_of_Historical_Ciphers.pdf); search-result summary only

### Inferences
- **Transferable to Beale? (Copiale)** Yes, in part.
  - **Context-vector clustering** of numbers is not on the project's list. With about 1.7–2.4 tokens per number it will be noisy, but pooling B1 and B3 (if they share a key) or clustering on numeric neighborhoods could still expose homophone families.
  - Copiale's headline lesson is to **invert the null hypothesis**: the "obviously meaningful" subset was actually spaces. For Beale, test whether a family of numbers (e.g. very high B1 numbers above 1,322, the Declaration of Independence word count, or a numeric band) acts as separators, nulls or logograms rather than letters.
- **Transferable to Beale? (Mary Stuart)** Yes.
  - The cipher had **mixed units**: letters, plus symbols for common words and names, plus "double previous" and "delete previous" control symbols.
  - None of the project's listed tests models control symbols or a mixed letter-plus-word alphabet inside one solver.
  - Repeated numbers in B1/B3 that the decipherment always leaves unexplained are candidates for nomenclator entries or control codes.
- **Transferable to Beale? (Charles V)** Yes, as a warning and a method.
  - Model mismatch (syllabic units) defeated every letter-level method even with abundant text.
  - The route that worked was **related documents with partial plaintext**. For Beale, the only "related document" with known plaintext is B2 together with its key (the Declaration of Independence). If B1/B3 used a modified DoI or a sibling key, B2's encoding habits are the nearest analogue of the Besançon marginalia.
- Every success above validated its solver on a **synthetic cipher of the same shape** first; Copiale did so explicitly. The project's list does not mention calibrating its annealer on synthetic B1/B3-shaped book ciphers, or on B2 itself.

### Gaps
- The Mary Stuart Cryptologia paper itself could not be fetched (403). The exact symbol count (sources say more than 200), the algorithm specifics, and how the solver handled word symbols and nulls are therefore unverified.
- The full text of the papal-cipher paper was not accessed, so its specific nomenclator-handling algorithm (e.g. how the solver separates letter codes from word codes) is not confirmed.
- The specific principles in Lasry's thesis were not read.

## Q3. How were numeric codebooks and nomenclators recovered (Zimmermann, Culper, Great Cipher, Scovell, Hindu Conspiracy, Wilkinson, Tilden), and how much text did it take?

### Takeaway
Numeric codes were almost never broken from a single short text. They fell in one of three ways:
- **Accumulated traffic plus partial earlier reconstructions** (Room 40 with 13040; Scovell with about 1,400-number French codes).
- **A crib guessed from a repeated number group** (Bazeries' "les ennemis").
- **Structural regularities of the key**: alphabetical ordering in one-part dictionary codes, which allows interpolation between known anchor words (the Wilkinson dictionary code, solved by computer in 2020); or repeated number groups for repeated words plus subject-matter inference (Friedman's Hindu Conspiracy book cipher, about 95% solved without the book).

### Cited Findings
**Zimmermann telegram**
- Sent to Mexico in code 13040, because the Mexico legation did not hold 0075.
- 0075 was a more secure construction, not broken in early 1917.
- Nigel de Grey recognized the top group 13042 as a variant of 13040. — [search-result summaries of NSA "The Zimmermann Telegram"](https://media.defense.gov/2021/Jun/29/2002751727/-1/-1/0/THE_ZIMMERMANN_TELEGRAM.PDF) and [UK Government history blog](https://history.blog.gov.uk/2017/01/16/the-zimmermann-telegram-and-room-40)
- The NSA history says the British reconstruction of 0075 ("7500" in OCR) "had not reached the point" of a complete decipherment. Once the 13040 version was obtained, "the entire message was read without difficulty". — [NSA PDF, via search snippet](https://media.defense.gov/2021/Jun/29/2002751727/-1/-1/0/THE_ZIMMERMANN_TELEGRAM.PDF)
- On 5 Feb 1917 Admiral Hall reported that the decoding was "not yet complete" but that the "bulk" had been read.
- The complete Bernstorff-to-Eckhardt copy came on 10 Feb, when an agent ("Mr. H") bribed a Mexico telegraph-office employee. — [NARA Prologue 2016](https://www.archives.gov/publications/prologue/2016/winter/zimmermann-telegram.html)
- How the codebooks were obtained is disputed (captured in Mesopotamia, or reconstructed from traffic). — [search summaries](https://images.nationalarchives.gov.uk/asset/76696)

**Culper Ring code (Tallmadge, 1779)**
- 763 numbers: 710 for words and 53 for names and places.
- **Words were listed alphabetically and numbered in sequence**, so a/b/c-words have low numbers and x/y/z-words high ones. Examples: 711 = Washington, 721 = Tallmadge (as "John Bolton"), 763 = Head Quarters.
- Words not in the list were enciphered with a mixed-alphabet substitution.
- The source dictionary is an Entick dictionary, but sources disagree on which one. — [Mount Vernon](https://mountvernon.org/george-washington/the-revolutionary-war/spying-and-espionage/the-culper-code-book); [Britannica](https://britannica.com:443/topic/Culper-Spy-Ring)

**Wilkinson–Spanish dictionary code (c. 1790s–1800s), solved by computer**
- Chu, Valenti & Knight, "Solving Historical Dictionary Codes with a Neural Language Model" (2020) — [arXiv 2010.04746](https://ar5iv.arxiv.org/html/2010.04746)
- **Code structure:**
  - Table codes look like [123]^.
  - Dictionary codes look like page.[row].col, keyed to a pocket dictionary of about 780 pages × 29 rows per column (about 45,000 words). The dictionary itself was never found.
  - The corpus is 73 pages of undeciphered text and 28 pages of deciphered text.
- **Method:**
  - A wordbank was taken from five deciphered letters; it alone decodes 40.8% of tokens.
  - Because table and dictionary are "in alphabetical order", each unknown code number is placed between known anchors. Its position is interpolated with a beta distribution (sharpness β = 5) over a 20,770-lemma modern dictionary, which yields a word lattice.
  - The lattice is rescored with GPT-2 by beam search.
- **Results:**
  - 73.0% word accuracy at beam 4, rising to 75.1% with self-learning; the unigram baseline is 46.9% and the oracle 91.3%.
  - On synthetic tests, 500 known plain/cipher tokens gave 66.0% accuracy and 20,000 gave 79.6%.
- The paper says that **Nuhn et al. solved Beale part 2 "ignoring the constraint that the book is itself English"**, and that there were previously no automatic algorithms for solving book-based codes without the key. — [arXiv 2010.04746](https://ar5iv.arxiv.org/html/2010.04746)

**Hindu–German Conspiracy book cipher (William and Elizebeth Friedman, 1917)**
- Groups of three numbers gave page, line and position in an unknown book.
- **The method:**
  - They first matched one number sequence to the name of a Hindu agent.
  - They then worked "fragment by fragment", helped by **repeated number sequences for repeated words**.
  - From the recovered words they inferred the book's subject (German politics, economics or history).
- Their solution was about 95% correct before the book was found.
- William found the book by chance in a Chicago bookshop: Price Collier, *Germany and the Germans from an American Point of View* (1914 ed.).
- A different case, for the San Francisco trial, used an 1880 English–German dictionary. — [DVIDS / US Army INSCOM history, "Friedman Testifies in Hindu Conspiracy Trial"](https://www.dvidshub.net/news/printable/455772)

**Rossignols' Great Cipher (Louis XIV), broken by Bazeries c. 1890–93**
- 587 numbers standing mainly for syllables, plus some letters and words. Another variant had 711 numbers, 131 of them for 'e'.
- **Nulls**, and **trap codes that tell the reader to ignore the previous group**.
- Bazeries took about three years. He realized that numbers were French syllables and guessed that a repeated sequence, 124-22-125-46-345, meant "les-en-ne-mi-s", which unravelled the rest. — [Wikipedia "Great Cipher", citing Kahn, Cryptologia 2005, and Singh 1999](https://en.wikipedia.org/wiki/Great_Cipher); [Bazeries appendix (French, 1890s), via Schmeh](https://scienceblogs.de/klausis-krypto-kolumne/files/2016/05/Bazeries-Appendix.pdf)

**Scovell and the Napoleonic "Great Paris" code (1811–13)**
- About 1,400 numbers (the Irish Times says 1,200 plus 250 added later), with meaningless figures appended to letters.
- Scovell reconstructed much of the table from many intercepts. By December 1812 he could read enough of a letter from Joseph Bonaparte to Napoleon to learn French plans before Vitoria.
- He broke the simpler Army of Portugal code within two days in 1811. — [Wikipedia "George Scovell"](https://en.wikipedia.org/wiki/George_Scovell); [Irish Times](https://www.irishtimes.com/news/maligned-master-of-boney-s-cipher-1.329755)

**Tilden "cipher telegrams" (1876 US election), solved 1878–79**
- About 400 telegrams, of which about 200 were in cipher (another source says more than 700).
- New York Tribune staffers John Hassard and William Grosvenor solved them, with Professor Holden working independently. Only 3 of about 400 dispatches stayed unread. — [Friedman NSA lecture](https://nsa.gov/Portals/75/documents/news-features/declassified-documents/friedman-documents/lectures-speeches/FOLDER_178/41758669079780.pdf); [Columbus Journal 1879](https://nebnewspapers.unl.edu/lccn/sn95073194/1879-03-19/ed-1/seq-6/ocr/)
- **The insight:** only 10 distinct symbols were in use, so the units had to be *pairs*. Each letter or number pair was a substitution for one letter.
- Friedman reconstructed the conspirators' key table (keyword HIS PAYMENT) only in 1952. — [Futility Closet, after Glover 1991](https://futilitycloset.com/2017/03/14/a-guilty-key)

### Inferences
- **Transferable to Beale? (alphabetical codes: Culper and Wilkinson)** This is a strong, untried route.
  - **Letter-level version.** If the Beale key were a dictionary, glossary, index or any alphabetized list, then number → initial letter is a *monotone step function*: low numbers give A, high numbers give Z. That reduces the key to choosing about 25 cut-points in 1..2906 (or 1..975). The search is tiny and can be exhaustive with dynamic programming or annealing under a high-order language model.
  - **Word-level version (one-part codebook).** If B3's numbers were Culper-style word codes, frequent function words should sit at predictable quantiles of the range: "and" near the start, "of" and "on" in the middle, "the" and "to" near the end.
  - B3's 618 tokens over 263 types (ratio 0.43) is a plausible type-token ratio for about 600 words of English. The project's "whole-word codebook frequency test" probably did not impose this alphabetical-order constraint.
- **Transferable to Beale? (Hindu Conspiracy)** Yes. A book cipher was largely solved **without the book** by:
  - finding repeated number sequences (repeated words);
  - a single name crib;
  - inferring the subject of the key book;
  - finding the book afterwards.
  For Beale this argues for crib-first partial solving, then using the partial key-letter pattern to identify the key text. That is the reverse order from a brute-force library search.
- **Transferable to Beale? (Great Cipher, Tilden)** The lesson is to test the **unit-size hypothesis** directly: syllables or bigrams per number (Great Cipher), or digit pairs (Tilden). The "50 simple number-to-letter rules" may cover digit splitting, but a syllable-alphabet solver with nulls and "delete previous" codes is not on the list.
- Codebook reconstructions (Zimmermann, Scovell) needed **many messages**. B1 and B3 together total 1,138 numbers. This argues against a pure word-level codebook attack from ciphertext alone unless the alphabetical constraint is used.

### Gaps
- Primary NSA and NARA PDFs on the Zimmermann codes returned 403. The number of code groups in the telegram, the one-part versus two-part structure of 13040 and 0075, and how much of the telegram was readable before the Mexico copy are not verified here.
- I found no source describing how Scovell technically reconstructed the 1,400-number table.
- I found no documented contemporary British break of the Culper code. Its "unbroken" status is my assumption, not a sourced fact.
- Glover's 1991 book on the Tilden ciphers was not accessed, so the word-transposition and dictionary components are not described.

## Q4. Which ciphers were solved by recognizing a numbering convention or a "skeleton" structure?

### Takeaway
The decisive step in many cases was recognizing what one ciphertext unit means:
- a syllable (Bazeries; Charles V's diacritic syllables);
- a digit pair (Tilden);
- a space (Copiale);
- a word position in a known type of reference book (Hindu Conspiracy; the Wilkinson page.row.col dictionary code);
- a domain-specific code (the Silk Dress weather code);
- a transposition period (Z340).
In each case the recognition came from an anomaly: an unexpected repeat, a constrained symbol inventory, an implausible frequency, or a symbol that always occurs between recognisable words.

### Cited Findings
- **Bazeries:** a *repeated* five-number group, taken as a frequent multi-syllable word, was the entry point. — [Wikipedia "Great Cipher"](https://en.wikipedia.org/wiki/Great_Cipher)
- **Tilden:** the 10-symbol inventory implied pairs. — [Futility Closet](https://futilitycloset.com/2017/03/14/a-guilty-key)
- **Copiale:** the space symbols were recognized from "CEREMONIE ? DER" once most other letters were known. — [Knight et al. 2011](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf)
- **Charles V:** graphically rotated symbol families behaved alike. Unexpectedly long exact repeats (11 symbols, despite homophones) were the clue that the symbols were syllabic. — [Pierrot & Desenclos 2023](https://ecp.ep.liu.se/index.php/histocrypt/article/view/704)
- **Silk Dress cryptogram (1888):**
  - Wayne Chan checked about 170 telegraph codebooks without a match.
  - Telegraph history pointed him to weather codes, and a NOAA librarian supplied an 1892 weather code book.
  - The text proved to be Army Signal Service weather reports dated 27 May 1888 (Cryptologia, 2023). — [Smithsonian](https://www.smithsonianmag.com/smart-news/unsolvable-code-hidden-in-antique-dress-pocket-is-finally-cracked-180983550/); [CBC](https://amp.cbc.ca/news/canada/manitoba/code-silk-dress-cryptogram-1.7056758)
- **Wilkinson code:** the punctuation conventions (^, -, =, bracketed row) identified table codes versus dictionary page/column/row codes. That made position-in-book interpolation possible. — [Chu, Valenti & Knight 2020](https://ar5iv.arxiv.org/html/2010.04746)
- **Hindu Conspiracy:** the three-number groups were read as page, line and position, and repeated groups as repeated words. — [DVIDS](https://www.dvidshub.net/news/printable/455772)
- **Z340:** the period-19 bigram peak, with Z408 as a control and transposition manipulations that raised the repeat count. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)

### Inferences
- **Transferable to Beale? (Silk Dress)** Possibly. The Beale pamphlet dates from 1885, when commercial, telegraphic and specialized numeric codes were common. A catalog comparison of B1/B3 number ranges and structure against period numeric codes is not on the project's list. B3's maximum of 975 and B1's of 2906 constrain the candidate codes. This is speculative.
- **Transferable to Beale? (Bazeries repeats)** The project ran repeated-bigram tests for transposition. A separate list of **exact repeated number n-grams (n ≥ 3) in B1 and B3, treated as candidate repeated words** for crib assignment, is the Bazeries and Friedman move. Whether the project has done this is not clear from its list.

### Gaps
- I found no published case of a *ciphertext-only* recovery of an unknown printed key book for an initial-letter book cipher of Beale's type. Chu et al. state that no automatic algorithm for book-based codes without the key existed before their work (and theirs uses known plaintext).

## Q5. Which short ciphers (under about 1,000 symbols) were solved without a key, and what made them solvable?

### Takeaway
Documented key-free solves of short homophonic ciphers share three things: few homophones relative to length (about 4 or more tokens per symbol, e.g. Z408 at 7.55 and Beale B2 at 4.18); a known language; and, often, cribs or word divisions. B2 (762 numbers, 182 distinct) has been solved *automatically without its key*, but it needed an 8-gram LM and a 10-million-hypothesis beam. The same algorithm failed on B1 and B3. B1 (1.74 per symbol) and B3 (2.34) sit below every documented key-free solve. The nearest analogue is Z340 section 1 (2.43 per symbol), which needed cribs or 7-gram scoring.

### Cited Findings
- **Nuhn, Schamper & Ney (EMNLP 2014): Beale part 2 solved automatically as a plain homophonic cipher.**
  - 762 symbols, 182 distinct (4.18 observations per symbol), against Z408's 408 and 54 (7.55).
  - 8-gram LM trained on Gigaword, beam size 10M: 157 of 185 symbols correct, a symbol error rate below 5.4%. The gold hypothesis was pruned after 35 symbols were fixed.
  - **Run on B1** (length 520, 299 symbols, 1.74 per symbol) **and B3** (618, 264 symbols, 2.34 per symbol), the algorithm "does not yield any reasonable decipherments". The authors say it is unclear whether the cause is the cipher type or the algorithm.
  - Perplexity of the true B2 plaintext falls from 10.76 (4-gram) to 8.27 (7- and 8-gram). — [Nuhn et al. 2014](https://2014.emnlp.org/papers/pdf/EMNLP2014184.pdf)
- **Kambhatla, Mansouri Bigvand & Sarkar (EMNLP 2018):** beam search with a neural LM that scores the whole candidate plaintext. On Beale part 2 the symbol error rate was 41.67% at beam 10k, 7.20% at 100k and 4.98% at 1M, better than Nuhn's 5.4% at 10M. — [Kambhatla et al. 2018](https://aclanthology.org/D18-1102/)
- **Z340 section 1:** 153 symbols, multiplicity 0.41. AZdecrypt failed without cribs at 5–6-grams and succeeded with 7-gram or higher statistics or with three cribs. Z13 and Z32 remain unsolvable because they fall below unicity. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
- **Nested hill-climbing for homophonic ciphers** (Dhavare, Low & Stamp; SJSU 2011 and a Cryptologia paper) is reported to work well with at least 1,000 characters and fewer than 42 symbols. Later work from the same group found that HMMs with many random restarts beat nested hill-climbing on short ciphers. — [SJSU ScholarWorks / CORE summaries](https://core.ac.uk/download/70408168.pdf); search-result summary, secondary
- **Second "W. B. Tyler" (Poe) cipher:**
  - Solved in 2000 by Gil Broza, who assumed English and *word divisions*, cracked the 3-letter words first, then used a computer.
  - The cipher used several symbols per letter: "six" by one account, "as many as 14" by another.
  - It contained "more than two dozen" encipherment or typesetting errors. — [Scientific American](https://www.scientificamerican.com/article/a-cipher-from-poe-solved/); [Science News](https://www.sciencenews.org/article/poes-secret-0)
- **Z408:** 408 symbols, 54 distinct, cribs (I / KILL / KILLING), and homophone cycling. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1); [History.com](https://www.history.com/articles/the-zodiac-ciphers-what-we-know)

### Inferences
- **Transferable to Beale?** Four inferences follow.
  - **The project's quadgram annealing is weaker than the tools that solved B2.** Published key-free B2 solves used 8-gram or neural LMs and very large beams. Z340 section 1 needed 7-grams or more. So the project's key-free homophonic annealing with *quadgram* scoring is below the documented state of the art, and its failure on B1/B3 carries limited weight.
  - **Calibrate on B2 first.** A key-free solver should be shown to recover B2 without the Declaration of Independence before its failure on B1/B3 counts as evidence.
  - **Pure homophonic search will probably not crack B1 without help.** The documented solvable region is roughly ≥ 2.4 tokens per symbol *with* cribs or high-order models, and ≥ 4 without them. B1 at 1.74 is outside both. It needs extra constraints: cribs, a key-text prior, or monotone-key structure.
  - **B3 (2.34) is borderline.** It is solvable in principle if it is a homophonic letter cipher in English, *with* 7–8-gram or neural scoring plus cribs.
- **Cribs worth trying.** Short-cipher successes depended on cribs or word divisions. Beale has no word divisions, but B2's plaintext *announces* the content of B1 (the vault's location) and B3 (names and residences of the party). That gives candidate cribs such as "Bedford", "Buford", "county", "miles", "vault", "Virginia" and "residence".

### Gaps
- I found no published experiment that maps key-free solvability of *book-cipher-style* homophonic systems, where the number of homophones per letter follows word-initial letter frequencies, as a function of length and distinct-symbol count.
- The length of Tyler cipher #2 was not verified.

## Q6. Which transferable techniques has the Beale project NOT yet tried?

### Takeaway
Measured against the project's tried list, the cases above point to eight untried routes, roughly in order of expected value:
1. Higher-order (7–8-gram or neural) scoring with beam search, calibrated on B2 and synthetic ciphers.
2. Crib-anchored solving with homophone-consistency constraints.
3. A book-cipher-aware model in which the hidden key is itself English, which the literature says has not been automated.
4. Monotone or alphabetical-key and one-part-codebook models with interpolation.
5. Mixed-unit nomenclator models (syllables or words, nulls, "delete previous" and "double" codes).
6. Copiale-style context clustering of numbers.
7. Error-tolerant and segmented key models.
8. Catalog matching against period numeric codes.

### Cited Findings
1. **Higher-order or neural scoring with beam search:**
   - B2 was solved key-free only with 8-gram plus a 10M beam, or with a neural LM plus a 1M beam. — [Nuhn et al. 2014](https://2014.emnlp.org/papers/pdf/EMNLP2014184.pdf); [Kambhatla et al. 2018](https://aclanthology.org/D18-1102/)
   - Z340 section 1 needed 7-grams or cribs. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
   - The project used quadgrams.
2. **Crib-anchored solving:**
   - The Hardens (Z408), Bazeries ("les ennemis"), the Friedmans (an agent's name) and Oranchak (three phrases fixing 43% of the Z340 key) all finished with cribs. — [History.com](https://www.history.com/articles/the-zodiac-ciphers-what-we-know); [Wikipedia Great Cipher](https://en.wikipedia.org/wiki/Great_Cipher); [DVIDS](https://www.dvidshub.net/news/printable/455772); [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
   - Crib dragging is not on the project's list.
3. **"The book is itself English":**
   - Nuhn et al. solved B2 while ignoring this constraint. Chu et al. state that no automatic algorithm for book-based codes without the key existed. — [Chu, Valenti & Knight 2020](https://ar5iv.arxiv.org/html/2010.04746)
   - Kambhatla et al.'s "frequency matching heuristic" is a related prior on homophone allocation. — [Kambhatla et al. 2018](https://aclanthology.org/D18-1102/)
4. **Alphabetical ordering:**
   - Culper (alphabetical numbering) and Wilkinson (interpolation between anchors in an alphabetical dictionary) show that real numeric codes of the period were dictionary-ordered. — [Mount Vernon](https://mountvernon.org/george-washington/the-revolutionary-war/spying-and-espionage/the-culper-code-book); [Chu et al. 2020](https://ar5iv.arxiv.org/html/2010.04746)
   - The Hindu Conspiracy San Francisco case used an English–German dictionary as the key. — [DVIDS](https://www.dvidshub.net/news/printable/455772)
5. **Mixed units and control symbols:**
   - The Great Cipher had syllables, nulls and "ignore previous" codes. — [Wikipedia](https://en.wikipedia.org/wiki/Great_Cipher)
   - Mary Stuart's cipher had word symbols and "double" and "disregard previous" codes. — [NatGeo](https://www.nationalgeographic.com/history/article/mary-queen-of-scots-encrypted-letters-france)
   - Charles V's had consonant-plus-vowel diacritic symbols. — [Pierrot & Desenclos](https://ecp.ep.liu.se/index.php/histocrypt/article/view/704)
   - Syllables and numbers became near-universal in 18th-century nomenclators. — [Megyesi et al.](https://ecp.ep.liu.se/index.php/histocrypt/article/download/404/362)
6. **Context clustering:** cosine clustering of left and right context vectors. — [Knight et al. 2011](https://aclanthology.org/www.mt-archive.info/10/BUCC-2011-Knight-2.pdf)
7. **Errors and segmentation:**
   - Z340 had sections, a skipped symbol, reversed words and misspellings. — [Oranchak et al. 2024](https://arxiv.org/html/2403.17350v1)
   - Tyler #2 had more than two dozen errors. — [Scientific American](https://www.scientificamerican.com/article/a-cipher-from-poe-solved/)
8. **Domain-code catalog matching:** the Silk Dress search of about 170 codebooks, ending in a weather code. — [Smithsonian](https://www.smithsonianmag.com/smart-news/unsolvable-code-hidden-in-antique-dress-pocket-is-finally-cracked-180983550/)

### Inferences
Concrete experiments derived from the cases above (my proposals, not taken from sources):
- **A. Calibration run.** Run the project's key-free solver on B2, ignoring the key, and on synthetic book ciphers. The synthetic ciphers should be built from 1820s–1880s English texts, with B1's length and distinct-number count and B3's length and distinct-number count.
  - If the solver cannot recover B2 to under 10% symbol error rate, upgrade before drawing conclusions. Options: AZdecrypt with 7–8-grams, or a Nuhn/Kambhatla-style beam search with a large or neural LM.
- **B. Crib dragging under homophone consistency.**
  - For each candidate crib (Bedford, Buford, Virginia, county, vault, miles, feet, stone, cave; for B3, surnames and place names), test every alignment in B1/B3.
  - Reject alignments in which one number would need two letters, or in which two different crib letters would share a number.
  - Seed the annealer with fixed cribs, as in the Z340 endgame, and score with 7–8-grams.
- **C. Key-text prior for book ciphers.** In a true initial-letter book cipher, the count of distinct numbers per letter should follow English *word-initial* frequencies (t, a, o, s, w, i, h …), not plaintext letter frequencies.
  - Add this prior to the annealer: a penalty on homophone-allocation counts.
  - Optionally add a weak first-letter-bigram model linking positions n and n+1 of the hidden key.
- **D. Monotone-key test.**
  - Letter level: fit a non-decreasing step function from numbers 1..max to letters A..Z, by dynamic programming plus annealing, under an 8-gram LM.
  - Word level: test whether B3's most frequent numbers sit at alphabetical quantiles that fit "and", "of", "the" and "to".
- **E. Mixed-unit nomenclator solver.** Let each number be a letter, a bigram or syllable, a null, or a "delete previous" code. Start by excluding low-frequency or out-of-range numbers (e.g. B1 numbers above 1,322) as nulls or nomenclator, and score the remainder.
- **F. Context clustering.** Cluster B1 and B3 numbers by co-occurrence context to look for homophone families and separator or null classes.
- **G. Segmented and error-tolerant search.** Allow separate keys for halves or thirds of B1/B3, and allow single-symbol skips or shifts, as in Z340.
- **H. Exact repeated number n-grams.** List repeated sequences of three or more numbers in B1/B3 as word candidates, the Bazeries and Friedman entry point.

### Gaps
- None of the cited sources tested these proposals on Beale B1/B3, except Nuhn et al., who report failure with their 2014 beam search. Whether any of them succeeds is unknown. They are ranked by analogy, not by evidence.
