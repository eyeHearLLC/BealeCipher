# Taxonomy of cipher and code systems that output integers, checked against the Beale ciphers

Scope: cipher and code families known in America up to the 1880s, plus later ones a modern hoaxer or analyst might reach for, that output integers. For each family the notes record how it makes numbers, its fingerprint, the standard attack, whether it fits Beale's facts, and whether the project has tested it. Research pass: 2026-12-04.

Main source: Ralph E. Weber, *Masked Dispatches: Cryptograms and Cryptology in American History, 1775–1900*, 3rd ed., NSA Center for Cryptologic History, 2013 (full text read from the PDF). It is cited below as **MD** with book page numbers.
- PDF: [govinfo](https://www.govinfo.gov/content/pkg/GOVPUB-D-PURL-gpo52790/pdf/GOVPUB-D-PURL-gpo52790.pdf).
- Mirror: [media.defense.gov](https://media.defense.gov/2021/Jul/13/2002761507/-1/-1/0/MASKED_DISPATCHES.PDF). It returned 403 to automated fetches.

Statistics marked "computed" were calculated in this pass from `data/ciphers.json` (keys `b1` and `b3`; B2 `as_printed`).

---

## Q1. Which numeric cipher and code families could produce Beale-like ciphertext? How does each make numbers, how is it broken, and has the project tested it?

### Takeaway
About 18 families of integer-producing systems were known or available before 1885. Grouped by mechanism, they are:
- book or key-text ciphers;
- dictionary codes;
- one-part code lists and two-part nomenclators;
- telegraph codes;
- numbered alphabets and squares (Lovell, Polybius, Nihilist, checkerboards);
- superenciphered (additive) codes.

The project has covered the book and key-text family very thoroughly, and the simple squares and number maps adequately. Four areas remain untested or only partly tested:
- page-local book-cipher variants: word-within-page or letter-within-page, with layouts from specific editions;
- non-constant numeric additives applied before the book lookup;
- syllabic nomenclators;
- steganographic or null-padded readings.

Telegraph codes and Nihilist or checkerboard systems are largely excluded by Beale's number ranges.

### Cited Findings

**A. Book and key-text ciphers (numbers point into a shared text)**
- **Dumas cipher (1775–76).** This was the first diplomatic cipher of the Continental Congress. The key was a French prose passage of 682 characters, numbered consecutively, so a letter could be replaced by any of several numbers (homophones). It is the same mechanism as B2, except that letters are numbered rather than word initials. — [Wikipedia: C. W. F. Dumas](https://en.wikipedia.org/wiki/Charles_W._F._Dumas); [Founders Online, Dumas to Committee of Secret Correspondence, 1776](https://founders.archives.gov/documents/Franklin/01-22-02-0243)
- **Arnold–André cipher (1779–80).**
  - Key books: Blackstone's *Commentaries* or Nathan Bailey's dictionary.
  - Format: each word is written as three numbers, page.line.word (for example 120.9.7).
  - Words missing from the book were built up or given suffixes.
  - Jonathan Odell decoded for André.
  - Sources: [Wikipedia: Arnold Cipher](https://en.wikipedia.org/wiki/Arnold_Cipher); [Clements Library, "Secret code"](https://clements.umich.edu/exhibit/spy-letters-of-the-american-revolution/secret-methods/secret-code)
- **"Ottendorf cipher" (the name).** In modern usage it means a book cipher with three coordinates (page/line/word, or page/word/letter, or line/word/letter). The usual claim that it is named after Baron de Ottendorf is explicitly "presumably" and has no primary source. — [Colonial Brewer](https://colonialbrewer.com/my-impressions/revolutionary-war-spymaster/codes-and-cyphers-in-the-continental-army/ottendorf-or-book-cypher/); [Mysterious Writings](https://mysteriouswritings.com/mw-codes-ciphers-and-puzzle-series-the-ottendorf-cipher/)
- **Poe, "A Few Words on Secret Writing" (*Graham's Magazine*, July 1841).**
  - The only numeric cipher Poe describes is a book cipher in which the numbers give page, letter position and line. His example is "121-6-8": page 121, 6th letter from the left, 8th line from the top.
  - His other examples are letter or symbol substitutions, including a homophonic key-phrase cipher from a reader.
  - Source: [eapoe.org transcription](https://eapoe.org/WORKS/essays/fwsw0741.htm)
- **Nicholas Trist (Virginian, b. 1800; Jefferson's executor), Mexico 1847.** He used two systems (MD pp. 83–87; Leighton & Matyas, *Cryptologia* 7 (1983) 297–314):
  1. A **key-passage homophonic cipher**: the letters of the prefatory address of Joseph Borras's *Verdaderos principios de la lengua castellana* (1836), "over 500 elements" (78 words / 510 letters were needed to cover every letter except Z).
     - In practice Trist used only about 60 numbers, "mainly '1' to '41'" plus 19 others. That left the dispatches open to frequency ("item") analysis.
     - The key book was identified only in the 1980s, by searching books connected with about 50 American diplomats.
  2. A **page–line–letter code**: "Three numbers between brackets will indicate the page, the line, and the letter". Numbers after the third indicate more letters in the same line; for example (33,4,5) = g.

**B. Dictionary codes (numbers = position of a whole word in a dictionary)**
- **John Jay, 1780–81** (MD pp. 39–40):
  - **Boyer's French Dictionary** (1771), with Livingston:
    - the unpaged book was hand-paged;
    - the three columns were labeled c, a and b;
    - the word's position from the top had 7 added ("abject" = "2 b 10").
  - With Thomson, Jay added 5 to the page number.
  - **Entick's Spelling Dictionary**, with Morris:
    - the book was paged backwards (page 468 became page 1);
    - a dot over a digit marked the column ("absent" = 5.434).
  - With Bingham, Jay added 20 to the page and 10 to the word, and used a simple substitution alphabet for names.
- **British use of Entick (1781).** British officers also used Entick, writing page.column.word (e.g. 115.1.4). James Lovell identified this from intercepted letters in October 1781 (MD p. 40).
- **Arthur Lee (1776).** The page number plus a letter of the alphabet for the word's position, with letters doubled or trebled for positions above 26 (MD pp. 40–41).
- **Jefferson–Madison (1783).**
  - Key: Nugent's *New Pocket Dictionary of the French and English Languages* (1774).
  - Notation: "The 1st number denotes the column — the 2d the line", e.g. "Abaddon is 1.40".
  - Marks distinguish plurals and participles.
  - Jefferson told Madison to "Frequently throw in higher numbers than 1545 which meaning nothing will serve to perplex". Numbers above 1545 were **nulls**, except a few reserved for people (Franklin = 1885).
  - Miscounting garbled many messages, and the two men gave up dictionary codes for code lists (MD pp. 41–42).
- **Burr–Wilkinson (1806).**
  - The letter combined a book code, a symbol cipher and other features.
  - The book code gave a page number, "probably … disguised by a specified additive", and a word position, with a line over the number marking one of two columns (MD pp. 75–77).
  - Rufus Easton (1807) reported that the two men bought matching pocket dictionaries and numbered the words in each column alike. — [Founders Online, Easton to Jefferson, 17 Oct 1807](https://founders.archives.gov/documents/Jefferson/99-01-02-6582)
- **Wilkinson's dictionary code, solved by computer** ([arXiv 2010.04746, 2020](https://ar5iv.arxiv.org/html/2010.04746)):
  - Tokens look like `page.[row]col`, with one or two bars marking the column, plus a separate alphabetical table code `[n]^`.
  - The dictionary is estimated at about 780 pages × 29 rows per column (about 45,000 words).
  - Attack: known-plaintext anchors, then alphabetical interpolation (because the dictionary is ordered), then beam search scored with GPT-2. Token accuracy was about 75%.
- **Confederacy, start of the Civil War.** The Confederacy "initially fell back on the old 'dictionary' cipher … substituting the page and position from the book". Southern operators met "peculiar digital texts" (MD pp. 90–91).
- **1876 election dispatches** (MD pp. 143–165):
  - **Oregon dispatches**: a dictionary code on *The Household English Dictionary* (Edinburgh and New York, 1872; 241 pages). Find the word's page and column, count its position, and go forward eight columns.
  - **Abram Hewitt**: used a commercial cipher dictionary with five-digit numbers, adding or subtracting a number.
  - **Edward Holden**: found that *Webster's Pocket Dictionary* was the key to four dispatches.
- **Hulme (1898).** Describes a dictionary *word-offset* code: send the word *n* places before or after the intended word. Its output is words, not numbers. — [Hulme, *Cryptography* (1898), archive.org](https://archive.org/details/cryptographyorhi00hulmuoft)

**C. Code lists, nomenclators and codebooks**
- **Tallmadge / Culper code (1779).**
  - A **one-part** code of 763 elements (MD pp. 28–38, with the full list in Appendix A).
  - The most frequent words from Entick's Spelling Dictionary are numbered in alphabetical-numerical order: 1 a, 2 an, 3 all, 4 at, 5 and … 625 the, 626 that ….
  - Numbers 711–763 are people and places (711 = Washington; 763 = Head Quarters).
  - A mixed alphabet covers words not on the list.
  - Source: MD p. 29; [Mount Vernon: Culper Code Book](https://mountvernon.org/george-washington/the-revolutionary-war/spying-and-espionage/the-culper-code-book)
- **One-part versus two-part.** MD p. 28 says Rossignol (17th century) introduced the **two-part** system, which scatters the numbers so they are not in alphabetical order.
- **Randolph code.** Its weakness was alphabetical-numerical runs: 1–79 cover b–by, and 201–300 cover a–ay (MD p. 67).
- **Jefferson's "Third Cypher" and the 1,700-element codes.**
  - From 1783, American diplomats used 1,600- and 1,700-element codes, including "Jefferson's Third Cypher" (MD p. 67).
  - The Library of Congress describes Jefferson's nomenclator as "1700 words and syllables ordered by numbers, but arranged randomly". — [LoC Law blog](https://blogs.loc.gov/law/2018/08/jeffersons-cipher-pic-of-the-week/); [James Madison Papers note](https://corpora.tika.apache.org/base/docs/govdocs1/813/813273.html)
- **"Monroe Cypher" (1803–1867).**
  - A 1,700-item code, "the classic secret instrument for American ministers in Europe during the next six decades".
  - MD's excerpt shows consecutive numbers on alphabetically consecutive entries, including syllable fragments: 727 rather, 728 ration, 729 rch, 730 rd, 731 re, 732 rea (MD pp. 67–70).
  - Diplomatic dispatches during the War of 1812 used the 1,700-element codesheets (MD Introduction, p. xiii).
- **Codebook design (Gaines).** Code books give very common words "more than one substitute" (homophones) and "nearly always" substitutes for syllables and single letters. A randomly assigned code, re-enciphered, is "perhaps the maximum of security". — [Gaines, *Elementary Cryptanalysis* (1939), Project Gutenberg #75074](https://www.gutenberg.org/ebooks/75074)

**D. Telegraph codes (1870s–1880s)**
- **Slater's *Telegraphic Code, to ensure secresy* (London, 1870).**
  - About 25,000 words numbered consecutively 00001–25000.
  - Secrecy comes from prearranged additions, subtractions, transpositions and similar rules applied to the numbers.
  - Bellovin ranks it, with Bloomer's, among the most sophisticated commercial codes.
  - Sources: [Bellovin, "Compression, Correction, Confidentiality, and Comprehension" (codebooks paper)](https://www.cs.columbia.edu/~smb/papers/codebooks.pdf); [J. McVey, telegraphic codes](https://www.jmcvey.net/cable/figure/index.htm)
- **Slater's code in 1876.** The Democratic committee's W. T. Pelton bought "numerous copies of Slater's Code" after the 1876 election (MD p. 153).
- **Army code dated 1885 (distributed 1886).**
  - Compiled under Lt. Col. J. F. Gregory, it was "a one-part code of 25,000 entries, little changed from a commercial publication of the same name by Robert Slater".
  - It used five-digit groups and relied on separately prescribed superencipherment.
  - In the Yardley story, a constant additive "1898" was used in 1898.
  - The Navy's "Secret Code" of 1885 was also superenciphered.
  - Source: MD pp. 188–190.

**E. Numbered alphabets, squares and checkerboards**
- **Lovell ciphers (1777–82).**
  - 27-character alphabets (A–Z plus &) begin at each letter of a short keyword (for example a family name), with rows numbered 1–27.
  - The ciphertext is the row number, so every number is between 1 and 27 (MD pp. 4–12).
- **"Mirabeau" (Hulme 1898).**
  - A 5×5 alphabet gives each letter a row number and a position number (1–5), written like fractions.
  - The digits 6, 7, 8, 9 and 0 are nulls. — [Hulme 1898](https://archive.org/details/cryptographyorhi00hulmuoft)
- **Arbitrary numeral alphabets.** Hulme also describes Sir Ralph Verney's numeral alphabet (numbers 1–28) and trade price codes built on a 10-letter keyword. — [Hulme 1898](https://archive.org/details/cryptographyorhi00hulmuoft)
- **Tilden 1876 "double-number" cipher.**
  - Letters were replaced by two-digit numbers (e.g. 20 d, 25 k, 66 a, 93 e, 96 m).
  - Friedman reconstructed it as a 10×10 square keyed **HISPAYMENT** on both axes.
  - The New York Tribune solvers (Hassard, Grosvenor) and Holden also broke a double-letter key and transposition keys, e.g. the order 4,7,2,9,6,3,8,10,1,5 for ten-word telegrams (MD pp. 155–161).
- **Nihilist substitution (Russia, about 1878–1880s).**
  - A Polybius square with a mixed alphabet turns letters into two-digit coordinates.
  - A repeating key, also in coordinates, is **added** to them. With carrying, the sums run from 22 to 110.
  - It is "little more than a numerical version of the Vigenère".
  - Later Soviet versions replaced the square with a **straddling checkerboard** and used non-carrying addition, with additives taken from books.
  - Sources: [Wikipedia: Nihilist cipher](https://en.wikipedia.org/wiki/Nihilist_cipher); [dCode](https://www.dcode.fr/nihilist-cipher)
- **ACA cipher types.** The American Cryptogram Association's list includes these numeric or digit-based types, among 63 standard types: CHECKERBOARD, GRANDPRÉ, HOMOPHONIC, MONOME-DINOME, MORBIT, NIHILIST SUBSTITUTION, NUMBERED KEY, POLLUX, TRIDIGITAL, GROMARK, and BACONIAN. — [ACA cipher types](https://www.cryptogram.org/resource-area/cipher-types/)
- **Checkerboards (Gaines).** When the five side digits match the five top digits, a checkerboard is "ordinary simple substitution". Different digit sets on the two axes give homophones. — [Gaines, PG #75074](https://www.gutenberg.org/ebooks/75074)

**F. Letter-output systems (they would need a numeric layer to produce Beale-like text)**
- **Union / Stager route cipher.**
  - Word transposition along a prearranged route through a grid.
  - Important words were replaced by "arbitraries" (code words), numbers by code words ("twelve might be Sally"), and "blind" or "check" words were used as nulls.
  - The lexicon reached 1,608 code words, and by 1865 the instructions had grown to codebooks of about 48 pages.
  - Sources: [Sauerberg, "Route Ciphers in the Civil War" (ASA)](https://ww2.amstat.org/mam/06/Sauerberg_route-essay.html); MD pp. 90–95.
  - The War Department kept the system until the 1885 code (MD p. 188).
- **Confederate Vigenère.**
  - Adopted in 1862 as the principal official cipher, but weakened by keeping word lengths and mixing plaintext with ciphertext (MD pp. 90–91).
  - E. P. Alexander brought it into Confederate service (MD p. 81).
  - Known keys: MANCHESTER BLUFF, COMPLETE VICTORY and COME RETRIBUTION. — [Schneier 2010](https://www.schneier.com/blog/archives/2010/12/civil_war_messa.html); [USNI *Proceedings* 1918](https://www.usni.org/magazines/proceedings/1918/august/yiykaejr-gzqsywx)
  - A fourth key, BALTIMORE (found by Kent Boklan in 2006), is reported in a search snippet attributed to Craig Bauer and was not verified. [ciphermachines.com](https://ciphermachines.com/vigenere) instead lists "In God we trust" as a key; it is the only source for that.
  - A brass cipher disk (by Francis LaBarre, Vigenère-based) survives in five known copies. — [Crypto Museum](https://www.cryptomuseum.com/crypto/usa/ccd/index.htm)
- **Jefferson's cipher for Lewis & Clark (1803).**
  - A Vigenère-type table of 28 columns, with "Artichokes" endorsed as the key.
  - Lewis and Clark never used it. The output is letters.
  - Sources: [Founders Online, Draft Cipher Table](https://founders.archives.gov/documents/Jefferson/01-40-02-0220-0002); [Monticello](https://www.monticello.org/noteskey.html); [LoC blog 2024](https://blogs.loc.gov/loc/2024/05/jeffersons-secret-cipher-for-the-lewis-and-clark-expedition/)
- **Robert Patterson's cipher for Jefferson (1801–02).**
  - A columnar transposition of short lines, with "insignificant" (null) letters at the line starts.
  - The key was written as figures, or later as a keyword such as "Montecello" (MD pp. 55–61).
- **Gronsfeld (as described in 1898).** A numeric key (e.g. 431) shifts each letter by the digit above it, and the output is letters. — [Hulme 1898](https://archive.org/details/cryptographyorhi00hulmuoft)

### Inferences

**Master table.** Columns: how the family makes numbers; its fingerprint; the standard attack; its fit to Beale; and whether the project has tested it.

Beale reference statistics (computed):

| Statistic | B1 | B3 |
|---|---|---|
| Range | 1–2906 | 1–975 |
| Share ≤ 26 | 14% | 13% |
| Share that are 3-digit | 53% | 46% |
| Share ≥ 1000 | 3.7% | 0 |
| Commonest number | 18 (1.5%) | 96 (2.1%) |

| # | Family (examples) | How numbers arise: range / distribution / reuse | Fingerprint | Standard attack | Fit to Beale | Project tested? |
|---|---|---|---|---|---|---|
| 1 | **Word-number book cipher, key-text homophonic** (B2; Dumas 1776; Trist 1847 passage) | 1…key length. Homophones in proportion to letter frequency in the key. The encoder often favors low numbers (Trist: mostly 1–41) or scans forward. | Range ≈ key length; many distinct values; frequent numbers sit early in the key. Serial correlation ≈ 0 if homophones are picked at random, positive if the encoder scans. | Search for the key text. Key-free homophonic solving. Gillogly-type alphabet-run detection. | **Consistent** for B3 (max 975) and for B1 part 1 (tied to the DoI). B1's 10 numbers > 1322 need a longer key, or are nulls. | **Yes, extensively:** DoI under 69 rules × second layers; all of Gutenberg; pamphlet texts; key-free homophonic. |
| 2 | **Letter-count / letter-position cipher** (Dumas numbers letters, not words) | 1…number of letters in the key. | Like #1 with a larger range: B3's max of 975 is only about 200 words of text. | As #1. | Consistent. | **Yes** (letter stream; Gutenberg letter count; pamphlet letter count). |
| 3 | **Page.line.word / page.line.letter (Arnold; Poe "121-6-8"; Trist "(33,4,5)"; "Ottendorf")** | Groups of 2–3 numbers per word or letter. Page numbers ≤ book length; lines ≲ 40; words in a line ≲ 12; letters in a line ≲ 60. | A strong **period-3 (or 2) pattern in size**: two numbers in three are small. Notation usually uses dots or brackets. | Recover the grouping from size by phase, then search for an edition matching the maximum page, lines and words. | **Contradicted as grouped triples or pairs** (Q3: no phase structure, B1 length not divisible by 3). Survives only as a single number counting *within a page* (word-in-page or letter-in-page), with the page advanced by some convention. | **Partly:** page·100+word was tested. Within-page counts on a real layout were **not tested**. |
| 4 | **Dictionary code, single integer** (Wilkinson; 1876 Household Dictionary; Jay with additives) | Word-level plaintext. Numbers up to dictionary size (thousands to about 45,000), or page plus column/row. Additives were common (+7, +5, +20/+10; Burr's page additive). | Word-level Zipf frequencies ("the" ≈ 6% of tokens). Numbers roughly monotone in alphabetical order. Proper names need a separate alphabet. | Known-plaintext anchors + alphabetical interpolation + language model (arXiv 2010.04746). Trial of candidate dictionaries (Holden 1877). | **Largely contradicted:** B3's commonest number is only 2.1% of tokens, and its top six numbers are all ≤ 96, where a one-part order would spread "the / of / and / to" across the range. Poorly suited to a list of names. | **Partly** ("whole-word codebook frequency"). No dictionary edition was tested. |
| 5 | **One-part numbered word list** (Tallmadge 763; Randolph) | 1…N (763 in Tallmadge's case), alphabetical; extra numbers for names and places; a cipher alphabet for words not on the list. | As #4 but with a small N. Frequent words fall at predictable relative positions (Tallmadge: "and" 5, "the" 625). | Exploit the alphabetical runs; context and cribs. | **Contradicted** by the same top-number argument as #4. | Partly (codebook frequency). |
| 6 | **Two-part nomenclator with syllables** (Jefferson's Third Cypher, Monroe Cypher; 1,600–1,700 elements) | 1…1,700. A mixture of word, syllable and letter units; usually few homophones except for common words. | Repeated words and names give **repeated number sequences**. Steep word/syllable Zipf. Serial correlation ≈ 0 (random assignment). | Frequency + context + cribs; repeated-sequence analysis. | **Poor fit:** B3 has only 2 repeated consecutive pairs and a serial correlation of 0.62 with drift. B1's maximum of 2906 is above 1,700. One point in its favor: it would answer Kruh's objection that B3 is too short for about 30 names. | **No** (syllabic nomenclators not tested). |
| 7 | **Telegraph codes** (Slater 1870; ABC 1873; Bloomer 1874; Army/Gregory 1885) | Five-digit numbers 00001–25000 (Slater), one-part alphabetical, often with an additive or digit transposition. | Five-digit groups; Zipf on common words or phrases. | Codebook recovery (a published code is a known dictionary); find the additive from the differences. | **Contradicted** by the range (B3 ≤ 975, B1 ≤ 2906), unless reduced or truncated. | **No.** Low priority. |
| 8 | **Numbered keyed alphabets** (Lovell; numeral alphabets 1–28) | 1–27 or 1–28. | All numbers ≤ about 28. | Periodic analysis like Vigenère. | **Contradicted:** only 13–14% are ≤ 26. | Effectively yes (mod-m and Vigenère rules). |
| 9 | **Polybius 5×5 / 6×6, Mirabeau** | 11–55 or 11–66 (with null digits in Mirabeau). | All digits within 1–5 or 1–6. | Pair the digits, then solve as simple substitution. | **Contradicted:** only 22% (B1) and 26% (B3) of numbers have all digits 1–5 (computed). | **Yes** (Polybius 5×5/6×6 dead on fit). |
| 10 | **10×10 keyed square** (Tilden "double-number", HISPAYMENT; ACA Checkerboard) | 00–99, homophonic if the axes use different digits. | Only 2-digit numbers. | Pair, then substitution or homophonic solve. | Contradicted as single numbers (46–53% are 3-digit). Covered if the numbers are cuts of a digit stream. | **Yes** (digit stream regrouped in pairs, offsets 0 and 1). |
| 11 | **Straddling checkerboard / monome-dinome** (20th century; ACA MONOME-DINOME) | Digit stream of 1- and 2-digit codes; Beale's numbers would be arbitrary cuts. | Two "row" digits are over-represented; the parse has variable length. | Try all row-digit pairs (45), parse, solve as substitution. | Range not contradicted (any cut is possible). **Anachronistic** for 1820 and 1885. | **No.** |
| 12 | **Nihilist substitution** (Polybius + repeating key, carrying) | 22–110. | All values in 22–110, and each digit position bounded. | Subtract candidate key coordinates; find the period from repeats. | **Contradicted:** only 29% (B1) and 42% (B3) are valid 5×5+5×5 sums (computed). | Effectively yes (range). A Nihilist variant with a **large numeric key** belongs to #13. |
| 13 | **Superenciphered or additive numeric systems** (Slater/Hewitt ± constant; Jay's per-field additives; Burr's page additive; periodic "Gronsfeld on indices"; Nihilist idea applied to book indices) | Underlying code or book index + constant, periodic or running additive. | Constant: a shifted range. Periodic: period-p structure in the differences and residues. | Constant: brute force. Periodic: split by residue mod p and fit each offset by language score. | Not contradicted for small additives: B3's drift survives small periodic noise. | **Constant offsets: yes** (M5). **Periodic or progressive additives before lookup: no.** |
| 14 | **Route / word transposition with code words** (Stager; Patterson; Tilden transposition) | Words, not numbers. If applied to numbers, it permutes them. | Serial correlation moves from lag 1 to lag = number of rows. Repeated bigrams at fixed periods. | Count tokens, fit grid sizes and routes. | B3's lag-1 autocorrelation of 0.62, decaying smoothly (0.44, 0.31, 0.22 …, computed), is the opposite of a transposed drifting stream. | **Yes** (period/route bigram repeats; columnar ≤ 8 second layer). |
| 15 | **Vigenère family as a second layer** (Confederate keys; Gronsfeld; Lewis & Clark table; Jefferson wheel) | Letters. | Periodic IC. | Kasiski / IC. | Only as a layer after a book lookup. | **Yes** (Vigenère/Beaufort p ≤ 25 covers Gronsfeld and the Confederate keys, all ≤ 16 letters; affine; simple substitution). |
| 16 | **Symbol ciphers** (Masonic pigpen; Gold-Bug; Tyler ciphers) | Symbols. Numbers standing for symbols reduce to simple substitution. | Symbol count ≤ about 30. | Frequency analysis. | Contradicted directly (263–298 distinct numbers); only possible after a book layer. | Covered by the simple-substitution layer and key-free homophonic solving. |
| 17 | **Concealment / nulls** (Jefferson's >1545 nulls; Stager blind words; Mirabeau null digits; Patterson null letters) | Real symbols mixed with nulls marked by a rule (range, position, parity). | Out-of-range values (B1 has 10 above 1322: 1431, 1496, 1629, 1701, 1706, 1780, 1817, 2018, 2160, 2906, computed). | Remove candidate nulls or decimate, then re-solve. | Plausible for B1's high outliers; untested for bulk decimation. | **No** (see Q2). |
| 18 | **"Arithmetic" root-number ciphers** (Donnelly, *The Great Cryptogram*, 1888) | Numbers derived by progressions and counts over the pages and columns of a specific edition. | Unconstrained: the method can pull any message from any text. | None. Pyle's 1888 parody showed the method yields arbitrary text. | Not falsifiable. | Not worth testing except as a cautionary control. |

Notes on the table:
- Donnelly's method used "a certain progression of numbers … from fixed starting-points" to pick words on folio pages. — [Spectator, 12 May 1888](https://archive.spectator.co.uk/article/12th-may-1888/22/a-mammoth-mares-nest); [Pyle, *The Little Cryptogram* (PG #46464)](https://www.gutenberg.org/ebooks/46464)
- Kruh's objection that B3 is too short for about 30 names is cited via [Wikipedia: Beale ciphers](https://en.wikipedia.org/wiki/Beale_ciphers), as recorded in the project's prior notes (`research_notes/Prior Beale cipher research/`).

**Precedents with no Beale test yet.**
- **Jefferson used numbers above the key's range as nulls.** This gives a period-correct reason for B1's few numbers above the DoI length. Drop them, or treat them as nulls, before reading the rest.
- **Trist used only about 60 low numbers out of 510.** This is a documented case of the "small table of early homophones" behavior that the project found in B2's encoder.

### Gaps
- Kahn's *The Codebreakers*, Friedman's *Military Cryptanalysis*, Bauer's *Secret History* and *Unsolved!*, and Weber's *United States Diplomatic Codes and Ciphers, 1775–1938* (1979) were not consulted directly. MD is Weber's later summary.
- The claims that **Trithemius / Porta numbered homophonic tables** and the "numbered alphabet" tables of 19th-century manuals produce numbers could not be checked against a primary text in this pass. ACA HOMOPHONIC (numbers 01–100, four homophones per letter) is known to the author from the ACA definitions, but the per-type PDF was not fetched.
- The size and number range of Rossignol's **Great Cipher**: only a mention was found ([arXiv 2010.04746](https://ar5iv.arxiv.org/html/2010.04746)).
- **Masonic pigpen / Royal Arch ciphers**: no source was fetched. They are generally described as symbol ciphers, so they would only matter as a second layer. Masonic *books as key texts* have been claimed for Beale (McCormick, 2026, per prior notes).
- **"Cryptographia"** (named in the assignment): no matching 18th- or 19th-century title was identified in this pass. Thicknesse's 1772 *Treatise on the Art of Decyphering, and of Writing in Cypher* exists ([Grub Street Project](https://www.grubstreetproject.net/publications/T85367)), but its contents (and whether it describes numeric or book ciphers) were not verified.
- **War of 1812 military (not diplomatic) ciphers**: nothing specific was found beyond the 1,700-element diplomatic codesheets (MD Introduction, p. xiii).
- Whether the Confederacy used Vigenère keys other than the three well-attested ones is only partly sourced (see the Bauer/Boklan and "In God we trust" caveats above).

---

## Q2. Concealment systems with numeric carriers: nulls, every n-th number, digit positions, acrostics, dates or coordinates, cross-indexing

### Takeaway
Nulls were standard practice in every American system from 1783 to 1885:
- Jefferson's numbers above 1545;
- Patterson's insignificant letters;
- Stager's blind words;
- the null digits in Hulme's Mirabeau.

The project has not tested null-padded or decimated readings, Baconian parity readings, or digit acrostics. These are cheap to test. Coordinate, bearing and date readings are not falsifiable without ground truth.

### Cited Findings
- Jefferson to Madison (1783): "Frequently throw in higher numbers than 1545 which meaning nothing will serve to perplex" (MD p. 42, [govinfo PDF](https://www.govinfo.gov/content/pkg/GOVPUB-D-PURL-gpo52790/pdf/GOVPUB-D-PURL-gpo52790.pdf)).
- Patterson (1801–02): the key records "the number of insignificant letters at the beginning of each line". Supplementary letters should have the same relative frequencies as the cipher, so that they give no clue (MD pp. 56–58).
- Stager's system used "'blind' or 'check' words — nulls", generally at the end of a column to mean "turn here" (MD p. 92); [Sauerberg (ASA)](https://ww2.amstat.org/mam/06/Sauerberg_route-essay.html).
- The Mirabeau cipher treats the digits 6, 7, 8, 9 and 0 as "non-significants" that the receiver strikes out ([Hulme 1898](https://archive.org/details/cryptographyorhi00hulmuoft)).
- Bacon's biliteral cipher is a standard ACA type ([ACA](https://www.cryptogram.org/resource-area/cipher-types/)). Any binary property of the numbers (parity, above or below a threshold) can carry it, at 5 numbers per letter.
- Prior claimed Beale solutions include "numbers as survey bearings, distances or coordinates (Mento, Kress, Karlsson)". None has been accepted. — project prior notes, `research_notes/Prior Beale cipher research/claimed_solutions.md`.
- The project tested "numbers as page·100+word coordinates", last digits, digit sums, digital roots, first+last digit, and digit streams regrouped in pairs and triples (`results/number_maps.md`).

### Inferences
- **Decimation (every n-th number).**
  - The length arithmetic is suggestive but weak: B1 = 520 = 2³·5·13 and B3 = 618 = 2·3·103.
  - Testing n = 2…10 at every offset through the existing DoI / Gutenberg / homophonic pipeline is cheap.
  - Under a 1:1 null-interleave, each decimated stream would have to carry the drift itself. B3's smooth decay of autocorrelation (lags 1–8: 0.61, 0.44, 0.31, 0.22, 0.19, 0.15, 0.12, 0.04; computed) shows no alternation, which argues against strict interleaving. Low prior.
- **Threshold nulls.**
  - B1's 10 values above 1322 make up 1.9% of B1, so removing them barely changes any whole-cipher statistic.
  - They matter only for exact-alignment key searches. They could be shifted or extra-key numbers rather than nulls; a Jefferson-type rule would treat them as nulls.
- **Baconian parity.**
  - B1 contains 213 odd numbers out of 520; B3, 290 out of 618 (computed).
  - B1's length divides into 104 five-number groups. B3's (618) does not divide by 5.
  - A test reads parity, > median, and digit-sum parity as A/B at offsets 0–4, then scores the result against English. Very cheap, low prior.
- **Digit acrostics.** Last digits are already tested. First digits, middle digits and the number of digits as a 1–4 symbol stream are not; they are cheap to add to the number-map battery.
- **Cross-indexing into the other ciphers.**
  - B2 has 763 numbers in the emended text (762 as printed; computed).
  - 20 of B3's numbers and 55 of B1's are above 763 (computed), so "B3 indexes positions in B2's number list or plaintext" cannot cover them all.
  - Indexing into B2's 763-letter plaintext is the "pamphlet's own texts as key, letter count" variant, which is probably already covered.
- **Dates.** Only 96 of B3's numbers are ≤ 31 and 29 are ≤ 12 (computed). Numbers as day or month values are contradicted. A concatenated mmdd form needs 3–4 digits with constrained digits; it was not tested, and its prior is very low.
- **Coordinates and bearings.** Not falsifiable without an independent target. They should be treated as a negative-control class, not a solution family.

### Gaps
- No historical example was found of an American 19th-century cipher that hides its message by every-n-th selection from a *numeric* stream. Null practice in the sources is word- or letter-based, or range-based (Jefferson).
- No source was found for steganography through the *pamphlet's* page numbers (numbers indexing the 1885 pamphlet's pages). The pamphlet is only about 23 pages, so page numbers alone cannot account for B3's range. This was reasoned, not sourced.

---

## Q3. What does each family's integer distribution look like, and which of Beale's facts does it contradict?

### Takeaway
Beale's marginal distributions alone rule out several families:
- every fixed-small-range family (Lovell, Polybius, Nihilist, Mirabeau, 10×10 squares as single numbers);
- grouped page/line/word triples and pairs (no phase structure at period 2 or 3);
- five-digit telegraph codes;
- one-part alphabetical word codes (the top numbers are all ≤ 96).

The families that remain consistent are those that index a long text or table:
- book or key-text homophonic ciphers;
- within-page counts;
- book indices with additives;
- table-walk homophonic ciphers.

B3's dependence statistics further favor an encoder that scans a text or table and deliberately avoids recent reuse. The candidates are a key-text scan or a fabrication walk, not a random code assignment.

### Cited Findings
- Beale facts, from the assignment and project files:
  - B1: 520 numbers, 298 distinct, max 2906, serial correlation 0.25. The first ~206 numbers are alphabet walks tied to Beale's numbered DoI, and reuse B2's homophones (z = 3.3).
  - B3: 618 numbers, 263 distinct, max 975, serial correlation 0.62 with drift. Only 2 repeated consecutive pairs; no rising steps ≤ 3; recent numbers are avoided.
  - Source: the strategy note.
- Computed in this pass from `data/ciphers.json`:
  - Share ≤ 26: B1 14%, B3 13%. Share ≤ 40: B1 111/520 (21%), B3 125/618 (20%).
  - Share ≤ 99: B1 44%, B3 54%. Share 3-digit: B1 53%, B3 46%. Share ≥ 1000: B1 3.7% (19 numbers), B3 0.
  - **Phase structure is absent:**

    | Measure | B1 | B3 |
    |---|---|---|
    | Share ≤ 40 by position mod 3 | 0.22 / 0.22 / 0.20 | 0.19 / 0.20 / 0.22 |
    | Share ≤ 40 by position mod 2 | 0.22 / 0.21 | 0.19 / 0.21 |
    | Distinct values by position mod 2 | 185 / 184 | 187 / 175 |

  - Lengths: 520 mod 3 = 1; 618 mod 3 = 0.
  - Zeros: share of distinct values ending in 0 is B1 13.8% and B3 8.4% (z = −0.9 against 10%). Share of distinct 3-digit values with middle digit 0 is B1 15% and B3 12%.
    - The token-level shortfall of final 0 in B3 (32/618, 5.2%) comes from heavily repeated non-zero values, not from an absence of zeros.
  - Commonest numbers: B1 18 (8), 216 (7), 19 (7), 16 (6), 84 (6), 81 (6). B3 96 (13), 18 (11), 89 (10), 19 (9), 66 (9), 81 (8).
  - Valid 5×5 Nihilist sums: B1 29%, B3 42%. All digits in 1–5: B1 22%, B3 26%.
  - Raw autocorrelation at lags 1–8: B1 0.25, 0.03, −0.10, −0.12, 0.02, −0.06, −0.07, 0.00. B3 0.61, 0.44, 0.31, 0.22, 0.19, 0.15, 0.12, 0.04.
- Word-level code fingerprints: frequent words get extra substitutes, and syllables and letters are also coded ([Gaines, PG #75074](https://www.gutenberg.org/ebooks/75074)). Tallmadge's list puts "and" at 5 and "the" at 625 (MD Appendix A).

### Inferences
Constraints and the families they eliminate:
- **C1: range.** B3 ≤ 975; B1 ≤ 2906 with 10 outliers above 1322.
  - Eliminates all fixed-small-range systems: Lovell 1–27, Polybius 11–66, Nihilist 22–110, 10×10 squares 00–99.
  - Eliminates five-digit telegraph codes.
  - Makes 1,700-element nomenclators fit B3 but not B1, unless B1's high numbers are nulls.
- **C2: no phase structure, and B1's length not divisible by 3.**
  - Eliminates page.line.word or page.line.letter triples written as consecutive numbers, and (line, word) or (page, line) pairs. Those would need about two-thirds (or half) of the numbers to be ≤ about 40, but only 20–22% are in any phase.
  - A (page, word-on-page) pair is not ruled out by size, but its page member would repeat more. Distinct counts by phase are equal (185/184, 187/175), so there is no evidence for it.
- **C3: flat top frequencies** (top number ≤ 2.1% of tokens; B3's top six all ≤ 96).
  - Contradicts homophone-free word codes, where "the" would be about 6% of tokens.
  - Contradicts one-part alphabetical word lists, where "the / to / that" would sit at the top of the range.
  - Consistent with letter-level homophonic systems.
- **C4: B3's drift, avoidance of recent reuse, no rising steps ≤ 3, and only 2 repeated consecutive pairs.**
  - Contradicts randomly assigned two-part codes and nomenclators: serial correlation would be ≈ 0, and repeated words would repeat number pairs.
  - Contradicts transposition after encoding: the autocorrelation would peak at the row length, not decay from lag 1.
  - Consistent with an encoder walking a key text or table and cycling homophones. (The project's M2 found that the simple nearest-forward fabrication model fails the mechanism tests, so *which* walk remains open.)
- **C5: B1's split.** Part 1 (0–206) is tied to the DoI numbering. Any non-book family can apply at most to B1 part 2 (positions 207–519, 313 numbers). Every gap test should therefore be run separately on B1 part 2.
- **C6: zeros present at near-normal rates.** Eliminates codes made by concatenating single-digit coordinates that start at 1 (e.g. line digit + word digit, or row + column digits without 0). Those would produce no zeros.
- **Surviving families:**
  - #1–2 (tested);
  - #3 only as within-page counts (gap);
  - #13 periodic or progressive additive on indices (gap);
  - #11 straddling checkerboard on a digit stream (gap; anachronistic);
  - #17 nulls or decimation (gap);
  - #6 nomenclator only with heavy homophony and an unusual encoder (gap, weak fit).

### Gaps
- The constraints above are marginal and lag statistics. They were not checked against simulated encodings of each family with B3's stated plaintext type (a list of names and residences). Name lists are less redundant, and their word frequencies are flatter than ordinary prose.
- Whether B3's drift could come from a one-part code applied to an alphabetically sorted list of names was reasoned about but not simulated. It seems unlikely, because the function words between names would jump.

---

## Q4. 19th-century American practice: which systems would an educated Virginian in about 1820, or a Lynchburg printer in about 1885, know?

### Takeaway
**An educated Virginian of about 1820**, especially one in Jefferson's, Madison's or Monroe's circle, would know:
- dictionary or book codes with page and column notation plus additives;
- 1,600–1,700-element numbered nomenclators (the Monroe Cypher was in use 1803–1867);
- key-passage homophonic ciphers (Dumas-type);
- Blair's "Cipher" article in *Rees's Cyclopaedia* (1807, American edition), the best English treatise of the time, which covered dictionary ciphers, Vigenère, the grille, substitution and word transposition.

**A Lynchburg printer of 1885** could additionally know:
- Poe's page-letter-line book cipher (1841) and "The Gold-Bug";
- the Civil War systems: the Confederate dictionary cipher, Vigenère and cipher disk; the Union route cipher;
- the widely reported 1876–78 Tilden "cipher dispatches", which used a dictionary code, a 10×10 "double-number" square and word transposition;
- commercial telegraph codebooks (Slater 1870), with the Army's Slater-based code dated 1885;
- newspaper "agony column" ciphers, mostly simple substitution.

The B2 mechanism, a numbered key text with homophones, is squarely within this tradition.

### Cited Findings
- **Blair's "Cipher" (1807).** Dr William Blair's article in *Rees's Cyclopaedia* (May 1807; "An American edition followed on the heels of the London edition").
  - Kahn, echoing the DNB, calls it "incomparably the best treatise in the English language on secret writing".
  - It covered "the principal cryptosystems that would be used by the two sides in the American Civil War — the Confederacy's dictionary cipher, the Vigenère …, the grille, as well as simple substitution ciphers; and the Union's word-route transposition" and "suggested ways of solving them".
  - Poe evidently read it.
  - The Chief Signal Officer reprinted it as a textbook, used by the 1869 Signal Officer class and in a copy inscribed in 1875.
  - Source: MD pp. 78–82.
- **Virginian practice.**
  - Jefferson, Madison and Monroe (all Virginians) exchanged 1,700-item codes.
  - The "Monroe Cypher" of 1803 was the main American diplomatic code until 1867.
  - Jefferson and Madison used a Nugent dictionary code in 1783 (MD pp. 41–42, 66–70).
  - Trist, a Virginian tutored by Jefferson, used a key-passage homophonic cipher and a page-line-letter book code in 1847 (MD pp. 83–87).
- **Thicknesse (1772).** *A Treatise on the Art of Decyphering, and of Writing in Cypher. With an Harmonic Alphabet* (London: W. Brown, 1772, 112 pp.) exists. Its contents were not verified. — [Grub Street Project](https://www.grubstreetproject.net/publications/T85367)
- **Poe.**
  - Poe's 1841 essay describes a page-letter-line book cipher ("121-6-8") and homophonic substitution ([eapoe.org](https://eapoe.org/WORKS/essays/fwsw0741.htm)).
  - Follow-up "Secret Writing" addenda ran in *Graham's* in August, October and December 1841 ([eapoe.org addendum I](https://eapoe.org/WORKS/essays/gm41sw01.htm)).
  - In the 1840s "an American public became fascinated with cryptology because of Edgar Allan Poe" (MD Introduction, p. xiii).
  - Civil War contemporaries cited "The Gold Bug" as the source of their knowledge of letter frequency (MD p. 78).
- **Civil War.**
  - Confederacy: the dictionary cipher, then Vigenère from 1862 (MD pp. 90–91); the LaBarre cipher disk ([Crypto Museum](https://www.cryptomuseum.com/crypto/usa/ccd/index.htm)).
  - Union: Stager's route cipher with arbitraries and nulls (MD pp. 90–95; [Sauerberg](https://ww2.amstat.org/mam/06/Sauerberg_route-essay.html)).
- **1876–78 cipher dispatches.**
  - The New York Tribune solved and published them. Hassard and Grosvenor were Tribune staff; Holden was a mathematician.
  - The systems were the Household English Dictionary code (+8 columns), a 10×10 HISPAYMENT "double-number" square, a double-letter key and transposition with key sequences.
  - Holden identified Webster's Pocket Dictionary as the key to four dispatches.
  - Source: MD pp. 143–165.
- **Telegraph codebooks.**
  - Slater's code was commercial from 1870 (25,000 numbered words, with additives for secrecy) ([Bellovin](https://www.cs.columbia.edu/~smb/papers/codebooks.pdf)).
  - Pelton bought "numerous copies" in 1876–77 (MD p. 153).
  - The Army's code, dated 1885, was a one-part 25,000-entry five-digit code "little changed from" Slater's (MD p. 188).
- **Newspaper ciphers.**
  - Victorian "agony column" adverts number over a thousand in Gaffney's catalog, mostly love or business messages. The RUBY series (Daily Telegraph, 1884–87) was a one-to-one substitution. — [Klaus Schmeh, "The 10,000 pounds cryptograms"](https://scienceblogs.de/klausis-krypto-kolumne/2019/07/06/the-10000-pounds-cryptograms); [Schmeh, Catokwacopa cryptograms (1875)](https://scienceblogs.de/klausis-krypto-kolumne/2018/06/17/the-top-50-unsolved-encrypted-messages-8-the-catokwacopa-cryptograms)
  - More than 3,700 encrypted adverts appeared in *Le Figaro* between 1875 and 1897, mostly simple substitution or Caesar ([University of Tartu thesis/database](https://dspace.ut.ee/bitstreams/a7a5a58e-440e-4970-92ed-b42768aea51a/download); via search summary).
- **Popular repertoire at the end of the century.** Hulme (1898) lists the grille, revolving grille, slip-card, "forms of numerical cipher", the Mirabeau, Gronsfeld, "communication by use of a dictionary", the "Newark", the "Clock-hands" and the "two-word" cipher ([archive.org](https://archive.org/details/cryptographyorhi00hulmuoft)).
- **Donnelly.** *The Great Cryptogram* (1888, three years after the pamphlet) brought numeric word-count "ciphers" over printed pages into the mass market ([Spectator 1888](https://archive.spectator.co.uk/article/12th-may-1888/22/a-mammoth-mares-nest); [archive.org](https://archive.org/details/greatcryptogramf00donn)).

### Inferences
- **An 1820 Beale** would most naturally reach for a book or dictionary code or a Dumas-type numbered passage. Both are period-correct and Virginian. B2 is exactly the numbered-passage type, using word initials of the DoI.
  - Period practice also includes **additives on page or word numbers** (Jay; Burr) and **nulls beyond the range** (Jefferson).
  - Both are untested beyond constant offsets.
- **A hoaxer of 1885** would most plausibly imitate the B2 mechanism (Poe-style book cipher) and fabricate B1 and B3. That is consistent with the project's B1-part-1 finding.
  - Telegraph codes and the Tilden square were topical in 1876–85, but their number ranges do not match. A printer would know five-digit codes, and B1 and B3 look nothing like them.
- **Lynchburg links.** No source was found tying any specific cipher system to Lynchburg printers. Whether Ward's print shop held telegraph codebooks or dictionaries is unknown.

### Gaps
- No primary 1820s American manual other than Blair's article was located. Whether the earlier, shorter Signal-Corps edition of Blair includes numbered homophonic tables or dictionary-code instructions was not checked in the text itself.
- Whether "The Gold-Bug" or Poe's essays circulated in Lynchburg was not investigated.
- No specific numeric newspaper cipher puzzles in 1870s–80s American papers were found. Searches returned mostly British and French agony-column ciphers using letters.
- Kahn, Bauer and the Cryptologia literature on Civil War ciphers (e.g. Boklan) were not read directly.

---

## Q5. GAP LIST: untested families and variants, ranked by plausibility and testability

### Takeaway
The highest-value untested items are:
1. key-text homophonic ciphers with **non-Gutenberg period American texts** as keys;
2. **periodic or progressive numeric additives applied to indices before the DoI lookup**;
3. **within-page counts** on the recovered printed DoI layout;
4. cheap **null, decimation and Baconian** screens.

Nomenclators, straddling checkerboards, Nihilist-with-book-key systems and telegraph codes are lower in plausibility, testability or both. Coordinate and Donnelly-style arithmetic readings should be treated as unfalsifiable.

### Cited Findings
- **Tested by the project** (assignment brief; the strategy note; `results/number_maps.md`; `results/page_layout.md`):
  - DoI book cipher under 69 rules (including offsets and reverse numbering), with second layers: Caesar/affine, Vigenère/Beaufort p ≤ 25, simple substitution, columnar w ≤ 8.
  - Full Gutenberg as key, with both hyphen conventions, letter count and miscount tolerance.
  - The pamphlet's own texts as key.
  - Key-free homophonic solving (no power at B1's size, weak at B3's).
  - Transposition detection; homophone cycles and isomorphs.
  - page·100+word coordinates.
  - Whole-word codebook frequency.
  - 50 number-to-letter rules (including Polybius 5×5/6×6 and digit regrouping in pairs and triples).
  - Six other languages.
  - A shared key between B1 part 2 and B3; copying between ciphers.
- **Printed DoI layout.** The layout of the printed DoI (pp. 17–20) has been recovered: 122 lines, page breaks after words 306, 756 and 1261. Visible layout features (line starts and ends, marker words, page tops, columns) were tested as *preferences*, with no signal (`results/page_layout.md`). Within-page *counting* was not tested.
- **Precedents.**
  - Jay's additives (+7 on the word, +5 or +20 on the page, +10 on the word); Burr's page additive; Slater-type ± additives; Jefferson's above-range nulls (MD pp. 39–42, 75–77, 188).
  - Trist's key passage came from an obscure Spanish grammar and took a dedicated bibliographic search to find (MD pp. 85–87).
  - Poe's (1841) and Trist's (1847) page-letter-line codes.

### Inferences
**Ranked gap list.** Plausibility (P) and testability (T) are rated H, M or L.

1. **Key-text homophonic or book cipher with keys outside Project Gutenberg** (P: H · T: M).
   - Candidate keys: period Virginia and Lynchburg newspapers; almanacs; hymnals and prayer books; school readers and grammars (cf. Trist's Borras); Bible chapters with verse numbering ignored; Ward's own jobbing prints; the 1885 pamphlet's front matter.
   - The project's v3 scanner already handles both hyphen conventions. The bottleneck is building a corpus, for example OCR from Chronicling America, HathiTrust or Internet Archive American imprints before 1885.
   - Run on B3 and on B1 part 2 separately.
   - This is a residual of a tested family, not a new family, but it is the single most plausible place a real key could hide.
2. **Non-constant numeric additive on the index before lookup** (P: M · T: H).
   - Variants: periodic additive (Gronsfeld-on-indices, p = 2–12, additive 0–99); progressive additive (n_i − k·i); different additives for different fields (Jay-style); key-text-derived running additive (the Nihilist idea applied to book indices).
   - Test design: for each period p, split by position mod p. Choose each class's offset to maximize English unigram/bigram fit of the DoI letters looked up (the classes are independent, so the search is linear in p × offsets). Then score jointly against shuffle and drift-preserving nulls.
   - Constant offsets are already covered by M5, so only the non-constant variants are new.
3. **Within-page counting on a specific printed layout** (P: M-L · T: H for the DoI, L for other books). This is the surviving "Ottendorf" form.
   - Variants: number = word position within its printed page (pages hold about 306, 450 and 505 words), or letter position within page or line, with the page advanced by a convention (sequential pages, page change marked by a number reset, or a fixed page per message).
   - The DoI layout is already in `data/derived/doi_layout.json`, so the test is cheap.
   - B3's max of 975 exceeds any DoI page's word count, so word-in-page needs a longer book. Letter-in-page fits the range.
   - Q3's phase analysis has already eliminated triple and pair groupings. For other books this needs page images of specific editions (low testability).
4. **Null, decimation and Baconian screens** (P: L-M · T: H).
   - (a) Every n-th number (n = 2–10, all offsets) through the existing pipeline.
   - (b) Above-range nulls: drop B1's 10 values above 1322 (Jefferson precedent), or drop values above the key length for each candidate key in the Gutenberg scan.
   - (c) Baconian on parity and other binary features (B1 = 104 × 5).
   - (d) First-digit, middle-digit and digit-count streams as extra number-map rules.
   - B3's smooth autocorrelation decay argues against strict interleaving, so the prior is low, but each screen costs minutes.
5. **Two-part nomenclator with syllables, Monroe / Jefferson type** (P: M for a genuine 1820 Virginian author, L for a hoaxer · T: M by fingerprint only).
   - No key exists, but the family can be closed statistically. Simulate encodings of a 30-name register (names, counties, next of kin) through random 1,000–1,700-element nomenclators with realistic homophony. Compare the repeated-pair counts (B3: 2), the Zipf slope, the top-token share (2.1%) and the serial correlation (0.62).
   - Expected outcome: rejection on serial correlation and repeated pairs, unless the encoder walks the table. Record it explicitly as tested.
6. **Dictionary code with a period pocket dictionary** (Entick, Walker, Webster's pocket, Nugent) (P: L · T: L-M).
   - A word-level code is ill-suited to a list of proper names, which need a separate alphabet (Jay–Bingham).
   - The one-part ordering is contradicted by C3, so this matters only for B1 part 2 if it were word-coded with an additive.
   - Test design: the alphabetical-interpolation fingerprint (monotone correlation between number and plaintext alphabetical rank), via the arXiv 2010.04746 method, using DoI-anchored cribs.
7. **Straddling checkerboard / monome-dinome on the concatenated digit stream** (P: L, anachronistic before about 1920 · T: H). Enumerate the 45 row-digit pairs, parse, and run the substitution solver. Mainly worth doing to close the "modern hoaxer" case. Also covers the "numbers are arbitrary cuts of a digit stream" idea in general.
8. **Nihilist with a long numeric key** (P: L · T: M). The basic Nihilist cipher is already excluded by range. The book-additive version is test #2 with a running key.
9. **Telegraph codebook fragment** (Slater 1870, ABC 1873, Bloomer 1874) (P: L · T: M if a scan exists). The range is contradicted unless the numbers were reduced (e.g. mod 1000). Only worth doing if a digitized Slater's code is easy to get, to rule out "last three digits of Slater numbers".
10. **Dates, coordinates and bearings, and Donnelly-style root-number arithmetic** (P: L · T: L, unfalsifiable). Do not test as solution families. If any claimed reading is engaged with, require pre-registration and a shuffle control (Pyle's 1888 parody of Donnelly is the historical lesson).

**Already closed by range or fit, no test needed:**
- Lovell numbered alphabets; Polybius / Mirabeau; basic Nihilist; 10×10 squares as single numbers (pairs are already tested);
- grouped page/line/word triples and pairs (Q3, C2);
- five-digit telegraph codes as single numbers;
- symbol ciphers (Masonic pigpen, Gold-Bug) except as a second layer (already tested as simple substitution);
- Stager or route transposition of the numbers (tested; C4).

### Gaps
- The P and T rankings are judgments. They were not calibrated by simulation in this pass.
- Corpus availability for test #1 (OCR'd 1820–1885 Virginia newspapers and imprints) was not checked.
- No digitized copy of Slater's 1870 code was located in this pass (for test #9).
- Whether the project's M5 "offsets" included any non-constant (periodic or progressive) offsets should be confirmed in `beale/` code before test #2 is run. The brief lists only "offsets".
