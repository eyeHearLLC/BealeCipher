# Book and Running-Key Ciphers: How Key Texts Were Found, How They Were Solved Without the Key, and Lessons for Beale B1/B3

Scope note: These notes cover historical book, dictionary and running-key cases from the Revolution to modern prison codes, plus the academic attacks on running-key and book ciphers when the key is unknown. Each case ends with an "Applicable to Beale?" note. The Beale project has already covered all of Project Gutenberg (every start word, hyphenation variants, letter-count, miscount-tolerant refinement), the DoI with 69 reading rules, and keys inside the pamphlet. So the notes stress what is *not* covered: dictionaries and other alphabetical lists, almanacs and yearbooks, newspapers, specific paginated editions, legal texts, Bibles and verse-based numbering, private or annotated keys, and joint statistical methods. Several numerical checks below were run during this research on the project's own `data/ciphers.json`. They are labeled "computed here" and sit under Inferences.

---

## 1. 18th–19th-century cases: Arnold–André, Revolutionary and Civil War book ciphers, 19th-century treasure or newspaper book ciphers. How were keys identified, and what numbering conventions and miscounting habits did encoders show?

### Takeaway
Every documented early-American book cipher used a key that the correspondents had **agreed on in advance and that both physically held**: Blackstone's *Commentaries*, Bailey's or Entick's dictionary, a "pocket dictionary", or a Confederate two-column dictionary. Usually this was **one specific edition**, sometimes **hand-paginated or numbered** by the users. Formats were almost always **multi-part references** (page.line.word or page.column.word), never a single running word count like Beale's. Dictionaries were by far the most common key class, and their alphabetical order is a structural weakness that modern methods exploit without the book (see Q3/Q4).

### Cited Findings
**Arnold–André (1779–80)**
- The Arnold cipher was "a series of three numbers separated by periods": page, line, and word. Example: "120.9.7" is page 120, line 9, word 7, which decodes to "general". — [Wikipedia: Arnold Cipher](https://en.wikipedia.org/wiki/Arnold_Cipher)
- The key was "either" Blackstone's *Commentaries on the Laws of England* or Nathan Bailey's *Dictionary*. The page gives no edition. Arnold opened the correspondence in May 1779. André's letter of 10 May 1779 set out the code. Joseph Stansbury, a Philadelphia merchant, was the go-between, and André's assistant Jonathan Odell decoded the messages. Peggy Arnold embedded cipher in letters written in invisible ink. — [Wikipedia: Arnold Cipher](https://en.wikipedia.org/wiki/Arnold_Cipher)
- "Arnold added missing letters or suffixes where he could not find a match." The examples show suffixes such as "'d", "s", "ed" and "ing" appended to number groups, and names written as an initial plus dashes (e.g. "W-------"). — [Wikipedia: Arnold Cipher](https://en.wikipedia.org/wiki/Arnold_Cipher). Proper names absent from the book "were often replaced by an initial, in the hope that the recipient would deduce them", and decoding requires the same edition. — [dCode: Arnold cipher](https://www.dcode.fr/arnold-cipher)
- Per the Clements Library (via search snippet; the page returned HTTP 403 to automated fetches), the second word of Arnold's letter of 12 July 1780 is "293.9.7", which stands for "wrote". — [Clements Library, Spy Letters: Secret Code](https://clements.umich.edu/exhibit/spy-letters-of-the-american-revolution/secret-methods/secret-code)
- Sources disagree on the dictionary format. The Cryptologic Foundation describes the dictionary variant as **page, column, word**, while Wikipedia describes page, line, word. — [Cryptologic Foundation, "1780 treasonous ciphered letter"](https://cryptologicfoundation.org/community/bytes/this_day_in_history_calendar.html/event/2024/09/23/1780-treasonous-ciphered-letter); [Wikipedia](https://en.wikipedia.org/wiki/Arnold_Cipher)
- How the key was found: no source I found says the Americans broke the cipher. The key was simply held by both parties (André's letter of 10 May 1779 arranged that he and Stansbury would each have a copy of Blackstone). — [Clements Library (search snippet)](https://clements.umich.edu/exhibit/spy-letters-of-the-american-revolution/gallery-of-letters/andre-stansbury-letter); [Wikipedia](https://en.wikipedia.org/wiki/Arnold_Cipher)

**Culper Ring (1779 onward)**: a dictionary-derived code
- Benjamin Tallmadge built a numerical code from John Entick's dictionary. Britannica calls it *The New Spelling Dictionary*, while Encyclopedia.com names "John Entick's New Latin and English Dictionary (1771)", so the title is disputed. — [Britannica](https://britannica.com/topic/Culper-Spy-Ring); [Encyclopedia.com](https://www.encyclopedia.com/history/news-wires-white-papers-and-books/culper-ring)
- The code had 710 words in **alphabetical order** plus 53 personages and places, numbered 1–763. Washington was 711 and Tallmadge 721. Words not in the list went into a mixed-alphabet substitution. (From search snippets of these pages.) — [Mount Vernon: The Culper Code Book](https://www.mountvernon.org/george-washington/the-revolutionary-war/spying-and-espionage/the-culper-code-book); [Teaching American History: Culper Code Book](https://teachingamericanhistory.org/document/the-culper-code-book/)

**Burr–Wilkinson (1806)** and **Wilkinson–Spain (1790s–1800s)**: dictionary codes
- Rufus Easton wrote to Jefferson in 1807 that Burr and Wilkinson each bought a pocket dictionary, **paged them identically and numbered them**, and that without that dictionary the letters could not be decoded, even by Wilkinson. This is secondhand testimony. — [Founders Online: Easton to Jefferson, 17 Oct 1807](https://founders.archives.gov/documents/Jefferson/99-01-02-6582) (via search summary; the page body did not load for me)
- Burr's cipher letter is dated 29 July 1806. Wilkinson reportedly left out its opening when he presented it as evidence. — [Cryptologic Foundation calendar](https://cryptologicfoundation.org/community/bytes/this_day_in_history_calendar.html/event/2024/07/29/1722229200/1806-aaron-burr-s-cipher-letter-to-general-wilkinson-leading-to-charges-of-treason-against-burr-); see also [NSA "Masked Dispatches", ch. 13 "Aaron Burr's Cipher Letter"](https://www.oreilly.com/library/view/masked-dispatches-cryptograms/01120100005SI/ch13.html) and [Famous Trials: the letter as interpreted by Wilkinson](https://famous-trials.com/burr/162-letter)
- Wilkinson's letters with Spanish agents (Library of Congress) used a **nomenclator plus a dictionary code**. Dictionary references give page and row, with "-" for column 1 and "=" for column 2 (e.g. `123.[4]=`, sometimes with inflection marks such as "+ing"). The dictionary has never been found "despite serious efforts", but its dimensions were **inferred from the ciphertext alone**: "about 780 pages long with 29 rows per column, totaling about 45,000 words." — [Chu, Valenti & Knight 2020, arXiv:2010.04746](https://ar5iv.arxiv.org/html/2010.04746)

**Peninsular War and Civil War dictionaries**
- George Scovell used a dictionary as a codebook for Wellington's army, with references of the form page, column letter, entry number. — [Wikipedia: Book cipher](https://en.wikipedia.org/wiki/Book_cipher)
- Confederate naval correspondence (Semmes) used a dictionary code: page, then word position, e.g. "(100) 10" for the tenth word on page 100. Semmes could not find a single-column dictionary in New Orleans, so he used a two-column one and labeled the columns "A" and "B". — [USNI Proceedings, Aug 1918, "YIYKAEJR GZQSYWX"](https://www.usni.org/magazines/proceedings/1918/august/yiykaejr-gzqsywx) (via search summary; the page returned 403 when fetched). The NSA *Manual on Cryptography* lists the Confederacy's dictionary cipher among the systems used. — [NSA Manual on Cryptography](https://media.defense.gov/2021/Jun/29/2002751642/-1/-1/0/MANUAL_ON_CRYPTOGRAPHY.PDF)
- Dictionary codes "only work dependably if no one else but the sender and recipient knows the particular book." — [USNI Proceedings 1918 (search summary)](https://www.usni.org/magazines/proceedings/1918/august/yiykaejr-gzqsywx)
- Dictionary codes "guarantee nearly all words are found, but alphabetical ordering… can give hints unless the message is superenciphered", and a widely sold dictionary may already be owned by the codebreaker. — [Wikipedia: Book cipher](https://en.wikipedia.org/wiki/Book_cipher)

### Inferences
- **The key class is consistent: dictionaries dominate early-American book codes** (Arnold/Bailey, Culper/Entick, Burr's pocket dictionary, Wilkinson's ~780-page dictionary, Semmes's two-column dictionary). The other key was a legal treatise (Blackstone). For a Virginian writing in about 1820–22, a dictionary, spelling book or legal text is historically the *modal* key class. All of these are largely missing from Project Gutenberg in the right editions.
  - **Applicable to Beale?** Yes, and it is untested by the project's Gutenberg searches. But a dictionary does not have to be identified to be tested. If B1/B3 used a dictionary (word index → headword initial, or page number → page's initial letter), the decoded letter must be a **non-decreasing function of the number** (A-words first, Z-words last). That can be tested on B1/B3 with no book at all (see Q4 Inferences for the exact test).
- **Formats were multi-part (page.line.word, page.column.word).** Beale's numbers are single integers. Under a flattened format, a 3–4 digit Beale number could be a concatenated "page|line" reference, as Robinson's 6-digit page|line|letter groups were (see Q2). **Computed here** from `data/ciphers.json`: among numbers ≥100, the last two digits are ≥50 in 31% of B1 tokens (92/293) and 27% of B3 tokens (76/285). With a two-digit line field (≤ about 45 lines per page), such values would be rare. So a concatenated page|line format is **disfavored**, but not excluded for layouts with more than 50 lines per page or columns.
  - **Applicable to Beale?** Treat as essentially closed unless a specific layout argument revives it.
- **Encoder habits recorded in this era:** suffixes bolted onto word codes (Arnold "+ed/+ing"; Wilkinson "+ing"); initials for names absent from the book (Arnold); a separate table for proper names (Culper 711–763; Wilkinson's table code). Beale B1/B3 are letter-level, so suffix habits are irrelevant. But **a separate numeric range for names or special items** (like Culper's 710+ block) is a pattern worth checking: B1's few large numbers could be such a block. **Computed here:** only 20 of B1's 520 tokens (19 distinct values) exceed 975, and only 10 tokens exceed 1322.
- **Private pagination or numbering (Burr–Wilkinson)** means some historical keys were *not reproducible from any printed edition*. This supports the project's existing low likelihood ratio for a Gutenberg miss.

### Gaps
- I could not fetch the Clements Library pages (HTTP 403). The exact Blackstone edition and volume, the Bailey edition, and any numeric offsets in the Arnold–André system are unverified. Some secondary sources mention offsets, but I found no primary confirmation, so none are recorded here.
- I found no reliable sources on 19th-century **treasure** or **newspaper** book ciphers (other than Beale) with an identified key, nor on miscounting habits documented in Revolutionary or Civil War book ciphers. Kahn's *The Codebreakers* and Bauer's *Unsolved!* / *Secret History* would be the next sources. They were not accessible online.
- I did not verify whether Burr's dictionary was Entick's. No source connected them.

---

## 2. 20th-century cases: spies using novels, almanacs or yearbooks as keys; Duquesne; "Rebecca"/Operation Salam; Cold War and prison codes. How was the key book found? Was it ever found by statistics alone rather than by seizure?

### Takeaway
In every 20th-century case found, the **exact key book was ultimately identified through people or physical evidence**: confession (Sorge's operator Clausen, Regan), a turned double agent (Sebold, Koehler, Wenzel), seduction of an insider (Rote Drei: "Es begann im September"), a raid or capture (Rote Kapelle, Salam), or **chance in a bookshop after the subject had been deduced** (Hindu conspiracy). Statistics and linguistics narrowed the **class** of book. The Friedmans deduced "political economy or history of Germany" from recovered plaintext, and German analysts deduced "French-language book" from frequency counts. Only the Friedmans recovered the plaintext *without* the book, and they did it by exploiting encoder repetition and a proper-name crib, not by identifying the book.

### Cited Findings
**Hindu–German Conspiracy (1917): solved without the book; book identified afterwards**
- The letters were "series of figures in groups of three, such as 7-11-3; 8-5-6; 3-9-15", meaning page, line and position in the line of an unknown book. — [DVIDS / US Army Intelligence Center (Elizebeth Friedman memoir)](https://www.dvidshub.net/news/455772/friedman-testifies-hindu-conspiracy-trial-19-oct-1917)
- **Encoder habit exploited:** the author "repeated the same sequences of numbers for some words" instead of choosing new occurrences. The Friedmans matched one group to a Hindu agent's name and reconstructed the rest "fragment by fragment", all without the book. — [DVIDS](https://www.dvidshub.net/news/455772/friedman-testifies-hindu-conspiracy-trial-19-oct-1917)
- **Key class from content:** from the words recovered they deduced the book concerned Germany's political economy or history. A nationwide search failed. On the day he was to testify, William Friedman found Price Collier's *Germany and the Germans from an American Point of View* (1914 edition) in a Chicago bookshop. A check showed their solution was about **95% correct**. — [DVIDS](https://www.dvidshub.net/news/455772/friedman-testifies-hindu-conspiracy-trial-19-oct-1917)
- In the related San Francisco trial a different code was keyed to an **1880 English–German dictionary**, found "after a lengthy search". The British had already decoded the messages. — [DVIDS](https://www.dvidshub.net/news/455772/friedman-testifies-hindu-conspiracy-trial-19-oct-1917)

**Richard Sorge (Tokyo, 1930s–1941): statistical yearbook as additive key**
- Dispatches were written in English, turned into digits with a **straddling checkerboard**, then enciphered with a book cipher "using pages from a statistical yearbook as the key". The Japanese "were not able to decipher the messages", and the method "remained unbroken until Max Clausen explained it himself after his arrest in 1941." — [Anja Drephal, "World War II Hackers", 30C3 (CCC 2013)](https://fahrplan.events.ccc.de/congress/2013/Fahrplan/events/5474.html)
- "Different numbers in the tables' columns were united into the chains which… served the gamma", i.e. the yearbook's **numeric tables**, not its prose, supplied an additive keystream. Kaspersky names the book only as a "German Statistics Almanac". — [Kaspersky blog](https://www.kaspersky.com/blog/ww2-zorge-book-cipher/8638/)
- Max Hastings writes that radio operator Bruno Wendt carried a copy of the **1933 German Statistical Yearbook** as the key. This is a search-summary attribution, and it names a different carrier from the CCC account. — [Hastings, *The Secret War* (excerpt)](https://pda.litres.ru/book/sir-max-hastings/the-secret-war-spies-codes-and-guerrillas-1939-1945-39800401/chitat-onlayn/page-5/)

**Rote Kapelle / Rote Drei (1937–43): novels as running keys; book code with offsets**
- Henri Robinson's book code with his English agent "Jean" (instructions found in Robinson's apartment): "Each letter or each word is indicated by 6 figures: E.G. 59 04 22 = page 59, 4 lines from the top, 22 letters in the line." If the 22nd letter "is the first letter of a word; the **whole word** is therefore meant. If only one letter is meant, then the first letter of a word must be avoided." The rules continue:
  - "whole words are to be adopted as far as possible";
  - figures are spelled out;
  - "lines which contain figures (in the book) ought not to be used. The same applies to pages of the book which contain a chapter heading";
  - the page number is concealed by a three-figure key number placed before the text. "017" means page 17 is written as 01, so 16 is subtracted ("you do not write 590422, but 430422"); the worked example uses key "121" (subtract 120);
  - figures are then "arbitrarily grouped".
  — [CIA, *The Rote Kapelle: The CIA's History of Soviet Intelligence and Espionage Networks in Western Europe, 1936–1945*, pp. 93–94 (archive.org)](https://archive.org/details/rotekapelleci00unit)
- Swiss network (Rote Drei): encipherment used a six-letter keyword, then "closing" the result "against the text of a code book. The enciphering phrase could be taken from anywhere in the book starting at any word in the line." Trepper said these keys ("Talmud") "were taken exclusively from literary works". — [CIA, *The Rote Kapelle* (archive.org)](https://archive.org/details/rotekapelleci00unit)
- **How the key was found:** Margrit Bolli, a Rote Drei operator, "disclosed the name of the book *Es Begann im September*, used in the encipherment of Rado's traffic" to her lover Hans Peters, a German penetration agent (Abwehr III). — [CIA, *The Rote Kapelle*](https://archive.org/details/rotekapelleci00unit)
- In Belgium, once radio operator Johann Wenzel cooperated, the Germans could use traffic intercepted since 28 June 1941 and "decipher almost all of it". — [CIA, *The Rote Kapelle*](https://archive.org/details/rotekapelleci00unit). Abwehr cryptanalyst Wilhelm Vauck decrypted "around 200 messages". — [Wikipedia: Wilhelm Vauck](https://en.wikipedia.org/wiki/Wilhelm_Vauck)
- **Statistical class identification:** a declassified US analysis of this traffic says it was "reenciphered with a so-called book key", and that "a frequency count then indicated that the book employed could only have been in the French language." The system was solved "through the discovery of a key in a novel in the library of the villa." The villa's library had disappeared, but the Belgian woman who ran the house supplied book titles. (From search snippets; the PDF returned 403 when fetched.) — [NSA, Friedman collection, FOLDER_266 doc 41760929080006](https://www.nsa.gov/Portals/70/documents/news-features/declassified-documents/friedman-documents/reports-research/FOLDER_266/41760929080006.pdf)

**Abwehr agents in the US: keys handed over by double agents**
- William Sebold's "code book was Rachel Field's novel *All This and Heaven Too*." — [Time magazine](https://content.time.com/time/magazine/article/0,9171,795475,00.html). From May 1940 the FBI ran Sebold's shortwave station on Long Island and stayed in contact with the Abwehr for 16 months. — [FBI: Duquesne Spy Ring](https://www.fbi.gov/history/famous-cases/duquesne-spy-ring). A reader's note on *The Woman Who Smashed Codes* says Elizebeth Friedman had already broken traffic in that book cipher. This is low reliability and unverified. — [Goodreads note](https://www.goodreads.com/notes/40265869-the-woman-who-smashed-codes/86590290-carol-nalaski/f1c99bc1-8bc9-457b-a48d-03e0afc4a06c)
- Walter Koehler's FBI-run traffic "were encoded with a book cipher based on a **Dutch prayer book**, which the Abwehr had taught Koehler." Five separate Koehler cryptograms (Feb 1944), *not* in the prayer-book cipher, remain unsolved; Kahn published them in *Cryptologia* in 1981. — [Klaus Schmeh, "Five encrypted radio transmissions from a New York Nazi spy"](https://scienceblogs.de/klausis-krypto-kolumne/update-five-encrypted-radio-transmissions-from-a-new-york-nazi-spy/)
- Wulf Schmidt's cipher used a crossword from a puzzle magazine, "an ordinary puzzle magazine taken from a newspaper stand". — [Schmeh, "A cross word encryption used by WWII spy Wulf Schmidt"](https://scienceblogs.de/klausis-krypto-kolumne/2017/07/04/a-cross-word-encryption-used-by-world-war-ii-spy-wulf-schmidt/)

**Operation Salam / Kondor (Cairo 1942): the "Rebecca" key is disputed**
- Eppler described "an arranged system of codes based on Daphne du Maurier's book *Rebecca*". But Gershom Gorenberg reports that an interrogation report names the key book as **"The Unwarranted Death"**, and that *Rebecca* "is a later embellishment that became a fixture in the spies' legend". The British Library catalog lists no book of that title. British Field Security boarded the houseboat as Sandstede "had started to flood the vessel". Communication was never established, because the designated SALAM wireless operators had been captured. — [Wikipedia: Operation Salam](https://en.wikipedia.org/wiki/Operation_Salam)

**Cold War, espionage and prison cases**
- Brian Regan (arrested 2001) used a book cipher keyed to **his junior-high-school yearbook**. FBI codebreaker Dan Olson suspected a book cipher, yet "neither he nor Olson could decode the message". Regan instead led the FBI to the buried caches. A commenter, citing Bhattacharjee in *Wired*, says only numbers followed by "a" were yearbook references and the three-digit numbers were tree coordinates. — [Schmeh, "The ciphers of spy Brian Regan"](https://scienceblogs.de/klausis-krypto-kolumne/2018/01/17/the-ciphers-of-spy-brian-regan/)
- Eli Cohen (Israeli spy in Syria) used a French-language copy of Dumas's *The Three Musketeers*. Cicada 3301 used book ciphers throughout. — [Wikipedia: Book cipher](https://en.wikipedia.org/wiki/Book_cipher)
- West German Cold War spies used a straddling checkerboard to convert text to digits and then encrypted them with a one-time pad. The straddling checkerboard was also part of the Soviet VIC cipher. — [Schmeh, "Can you solve these straddle checkerboard challenges"](https://scienceblogs.de/klausis-krypto-kolumne/2019/09/20/can-you-solve-these-straddle-checkerboard-challenges/)
- **Prison dictionary code:** a letter by Gangster Disciples founder Larry Hoover was enciphered as page/word pairs, e.g. "57/4" read as the 4th word on page 57, probably keyed to the 2006 Merriam-Webster Pocket Dictionary. A reader noted that THAT and THE are 352/40 and 352/43, so "page/word appears to be correct", while another argued it is a 400-word nomenclator. Not confirmed. — [Schmeh, "An encrypted message from a prison inmate"](https://scienceblogs.de/klausis-krypto-kolumne/2020/09/27/an-encrypted-message-from-a-prison-inmate/)
- The FBI's Cryptanalysis and Racketeering Records Unit (CRRU) works on codes used by spies, terrorists and "prison inmates". Its four steps are: determine the language, the system, reconstruct the key, reconstruct the plaintext. (From search snippet.) — [FBI, "A 400-Year History of Cryptanalysis" (2006)](https://www.fbi.gov/news/stories/2006/april/cryptanalysis_041206)

### Inferences
- **Answer to "ever found by statistics alone?"** No documented case among those found. The best purely analytic results were:
  - recovering the plaintext without the book (Hindu conspiracy);
  - inferring the book's **subject** (Hindu conspiracy) or **language** (Rote Kapelle);
  - inferring the book's **dimensions** (Wilkinson dictionary: about 780 pages × 2 columns × 29 rows).
  Final identification came through seizure, confession, double agents, or a lucky bookshop visit.
- **Applicable to Beale (Hindu case)?** Strongly. The Friedmans won by (a) spotting **encoder repetition** that turned the book cipher into a code and (b) a **proper-name crib**. For B1/B3, the equivalents are:
  - repeated numbers (B3 reuses heavily: 618 tokens over 263 distinct values, computed here);
  - cribs from the pamphlet's description of B3's contents (names of party members, relatives, "Buford's").
  The Friedman lesson is that *partial* plaintext reveals the key's subject. If any crib-driven partial solution of B3 appears, use its vocabulary to choose a key class.
- **Applicable to Beale (Sorge)?** Indirectly. An almanac or yearbook can serve as a **numeric** key (table digits as an additive), not only as a word list. If B1 were "letter → number → plus a table value" (Sorge-like), no word-initial search would ever find it. The B1/B3 number ranges (1–2906, 1–975) look like position indices, not sums, so a Sorge-style additive is a low prior. Still, almanacs as **word-list** keys (their prose, calendar pages and lists) remain an untried class.
- **Applicable to Beale (Robinson rules)?** Yes, as a template of encoder rules that change the reading rule:
  - (i) "first letter of a word → whole word" duality;
  - (ii) avoidance of lines with figures and of chapter-heading pages, which **skip regions of the key**, so running counts drift exactly like Beale B2's known miscounts;
  - (iii) a **constant subtracted offset** chosen per message.
  The project's every-start-word search covers (iii) for running counts. It does not cover rules that **skip lines or pages** (numerals, headings, tables), which would change the word count between Gutenberg's plain text and the encoder's physical book.
- **Applicable to Beale (Rote Kapelle/Funkabwehr)?** The "frequency count shows the key is French" step is the analogue of fingerprinting the key-text class from what the cipher exposes. For Beale, the key's **word-initial distribution** is the fingerprint. Prose, dictionaries, legal text, Bibles and almanacs differ sharply in word-initial letter frequencies (see Q3 on Friedman/Hitt's word-initial order T, O, A, W …).
- **Private keys (Regan's yearbook; Burr's numbered dictionaries)** are unsearchable. Their existence is a reason to keep a non-trivial prior on "key not in any public corpus" whatever the project finds.

### Gaps
- I found no primary source giving the *exact* Sorge yearbook (1933 vs. other years) or the page and line indicator mechanics. Sources conflict on who carried it (Wendt vs. Clausen).
- The title of the French novel in the Belgian Rote Kapelle key is not confirmed in sources I could read. A frequently repeated title could not be verified, so it is omitted.
- I found no Cold War case of a novel or almanac key identified purely by cryptanalysis, and no published gang case where the key book was confirmed by statistics.
- Duquesne-ring mechanics (how page and line were chosen in *All This and Heaven Too*) are undocumented in the sources I reached.

---

## 3. Academic methods for running-key and book ciphers without the key (Friedman 1918; Bauer & Tate 2002; Griffing 2006; Reddy & Knight 2012; homophonic and dictionary-code solvers), and work on identifying the key book from numbers alone

### Takeaway
Running-key ciphers fall because **both plaintext and key are natural language**: Friedman's depth method (1918), then n-gram scoring (Bauer & Tate, about 30%), Viterbi (Griffing, median 87%) and word-level Gibbs sampling (Reddy & Knight, 88–93% on 1000-character texts). For book ciphers specifically, the strongest keyless tools are: (a) **homophonic solvers**, which cracked Beale B2 without the DoI (157/185 symbols) but failed on B1/B3 because they are too sparse (1.74 and 2.34 observations per symbol, per Nuhn et al.); and (b) **dictionary-code solvers** that exploit alphabetical monotonicity (Chu, Valenti & Knight 2020). I found **no published method that identifies a specific key book from the numbers alone**. That remains an open gap, and an opening for Beale.

### Cited Findings
**Friedman, Riverbank Publication No. 16 (1918)**
- A running-key cipher "necessitates the use of a book or document, identical copies of which are in possession of the correspondents… such a cipher may nearly always be solved; and the solution of a series of messages enciphered by the same running-key is very simple." Friedman claimed that a series of messages in the same key "may be deciphered more rapidly than they have been enciphered." — [Friedman, *Methods for the Solution of Running-Key Ciphers*, Riverbank Pub. 16 (scan)](https://staff.fnwi.uva.nl/h.vandermeer/pubs/riverbank16.pdf)
- Method: align messages that share a key, so each column shares one key letter. Then "run down" each column through the 25 shifts (generatrices) and pick those rich in ETOANIRSHD that join into word beginnings. — [Riverbank 16](https://staff.fnwi.uva.nl/h.vandermeer/pubs/riverbank16.pdf)
- Friedman notes that **word-initial letter frequencies differ from running-text frequencies**: "The order of frequency of initial letters given by Hitt is T, O, A, W (B, C) (S, D)." — [Riverbank 16, footnote 2](https://staff.fnwi.uva.nl/h.vandermeer/pubs/riverbank16.pdf)

**Bauer & Tate (2002); Griffing (2006); Reddy & Knight (2012)**
- Craig Bauer and Christian N. S. Tate, "A Statistical Attack on the Running Key Cipher", *Cryptologia* 26(4), 2002, pp. 274–282. — [dblp Cryptologia vol. 26](https://dblp.uni-trier.de/db/journals/cryptologia/cryptologia26.html). They used unsmoothed letter n-grams up to order 6 to pick the most probable plaintext/key pair at each position, on 1000-character ciphertexts from Project Gutenberg. Accuracy: **28.9–33.5%** of characters. — [Reddy & Knight 2012](https://aclanthology.org/P12-2016/)
- Alexander Griffing, "Solving the running key cipher with the Viterbi algorithm", *Cryptologia* 30(4), 2006, pp. 361–367. — [Pommerening bibliography](https://www.staff.uni-mainz.de/pommeren/Cryptology/Classic/7_Aperiodic/AnalFR.html). He used Viterbi with letter 6-grams for a **median 87%** accuracy on 1000-character ciphertexts, but the search needs about 26⁵ states per position. — [Reddy & Knight 2012](https://aclanthology.org/P12-2016/)
  - A separate 2006 Cryptologia record, "Solving XOR Plaintext Strings with the Viterbi Algorithm" (DOI 10.1080/01611190600630386), applies the same idea to messages sharing one random keystream. It may be a companion paper. — [Bohrium record](https://www.bohrium.com/paper-details/solving-xor-plaintext-strings-with-the-viterbi-algorithm/811988692318027777-4402)
  - An IBM report (via search snippet) states that a related approach "does not suffice to decipher the running key cipher as claimed in (Griffing, 2006)". — [Olsen et al., IBM RC25109](https://dominoweb.draco.res.ibm.com/reports/rc25109.pdf)
- Reddy & Knight, "Decoding Running Key Ciphers", ACL 2012:
  - **Objective:** argmax_P log Pr(P)·Pr(R_{P,C}). "The knowledge that both the plaintext and the key are natural language strings is important in breaking a running key cipher."
  - **Method:** blocked Gibbs sampling over **words** of plaintext and key, with word-trigram plus letter-trigram LMs (λ = 0.7, Brown corpus).
  - **Results (1000 characters):** 88% (Gutenberg) and 93% (WSJ), against 63% and 60% for Viterbi.
  - **Results (100 characters):** 42% and 58%, against 27% and 22%.
  - **Results (10 characters):** 17% and 26%, explained by Shannon's message equivocation. For example, WAEEXFPROV has the alternative reading "THE STRAND S" with key "DTAME OPELD".
  - **Open problems:** unknown substitution functions.
  — [Reddy & Knight 2012, ACL P12-2016](https://aclanthology.org/P12-2016/)

**Homophonic decipherment of Beale without keys**
- Nuhn, Schamper & Ney (EMNLP 2014) automatically deciphered B2 as a plain homophonic cipher, with no DoI. It has 762 symbols and 182 distinct values (4.18 observations per symbol). With a beam of 10M and an 8-gram LM they got "157 out of 185 symbols correct", a symbol error rate under 5.4%. The correct decipherment's 8-gram perplexity was 8.27.
  - On B1 ("length 520… 299 different cipher symbols (1.74 observations per symbol)") and B3 ("length 618… 264 symbols… 2.34 observations"), "our algorithm does not yield any reasonable decipherments… it is not clear whether the other parts are not a homophonic substitution cipher at all, or whether our algorithm is still not good enough."
  - The paper cites John C. King, "A reconstruction of the key to Beale cipher number two", *Cryptologia* 17(3):305–317 (1993).
  — [Nuhn, Schamper & Ney 2014, ACL Anthology D14-1184](https://aclanthology.org/D14-1184/); King citation also at [BibBase](https://bibbase.org/network/publication/king-areconstructionofthekeytobealeciphernumbertwo-1993)

**Dictionary codes without the dictionary**
- Chu, Valenti & Knight (2020) solved Wilkinson's dictionary code without the dictionary:
  - (1) Apply a "wordbank" of known pairs (40.8% of tokens).
  - (2) Use the **monotonic ordering constraint**: an unknown code between two known anchors must decode to a word alphabetically between them, weighted by interpolated position (beta distribution, β = 5, over a 20,770-lemma modern dictionary).
  - (3) Score a lattice with GPT-2 and beam search.
  - **Results:** token accuracy 73.0% (beam 4), and 75.1% with self-learning. The oracle ceiling is 91.3%, because 8.7% of answers fall outside the lattice.
  - The paper notes there appear to be no automatic algorithms for book-based codes without the key, and quotes Dunin & Schmeh: "So far, there are no computer programs for solving codes and nomenclators available."
  — [Chu, Valenti & Knight, arXiv:2010.04746](https://ar5iv.arxiv.org/html/2010.04746)
- Wikipedia, citing Yardley (1931), notes that book ciphers are vulnerable to cryptanalysis even when the key text is unknown, and that partial solutions help guess further code words. — [Wikipedia: Book cipher](https://en.wikipedia.org/wiki/Book_cipher)

### Inferences
- **Why B2 fell and B1/B3 did not (from Nuhn's numbers):** B2 has 4.18 observations per distinct number; B1 has 1.74 and B3 2.35. **Computed here:** if B1 and B3 share a key (a hypothesis, not a given), the joint text has 1,138 tokens over 399 distinct numbers. That is **2.85 observations per symbol**, and 162 distinct numbers appear in both ciphers (357 B1 tokens and 474 B3 tokens use these shared numbers). This is Friedman's "series of messages in the same key" insight transplanted to homophonic book ciphers.
  - **Applicable to Beale?** A **joint B1+B3 homophonic solve under a shared-key constraint** is untried as far as the project notes show. It is cheap with existing beam or simulated-annealing solvers. Success would prove the shared key, and failure would weakly argue against it.
- **Running-key style joint likelihood for book ciphers (Reddy–Knight).** In a word-initial book cipher, number n maps to the initial letter of key word n. So **the sequence of letters assigned to consecutive numbers (n, n+1, n+2 …) must look like the word-initial sequence of real prose**. This is the "key is natural language" constraint that makes running keys solvable. **Computed here:** B1 has 145 adjacent pairs (both n and n+1 used) and B3 has 168, against 90 for B2.
  - **Applicable to Beale?** Add a **key-side prior** to the homophonic solver. Score P(plaintext) × P(initial-letter sequence over used numbers | word-initial bigram model of English prose), with gaps modeled as unknown letters. No published Beale work does this. It is the closest analogue of the Bauer–Tate/Griffing/Reddy–Knight key-side model, and it adds constraints exactly where B1/B3 are too sparse.
  - **Validation:** the method must recover B2 with a smaller beam than Nuhn's 10M, because the DoI's initials obey prose statistics.
  - **Variants:** the key-side model can be swapped for a **dictionary** model (monotone), a **Bible** model (word-initial "a" and "t" inflated by "and/the"), or a **legal** model, giving likelihood-ratio evidence on the key *class* even without the key.
- **Identifying the key book from numbers alone.** No published method was found. The nearest are Chu et al.'s inference of dictionary **dimensions** from code-number distributions, and the Funkabwehr's inference of key **language**. For Beale, the analogous key-text properties are:
  - minimum length (≥2906 words if B1 is keyed to a single text, ≥975 for B3);
  - word-initial letter frequencies, measurable only via a candidate decryption;
  - long-range structure, e.g. whether high numbers in B1 are rare because the encoder rarely went past about word 975 (only 20 of 520 B1 tokens exceed 975, computed here).
- **Equivocation caution (Reddy–Knight's length-10 example):** short or sparse ciphers have many fluent false solutions. This supports requiring any B1/B3 "solution" to beat a calibrated null (e.g. the same pipeline on shuffled numbers), which the project already does for key searches.

### Gaps
- I could not access the full texts of Bauer & Tate (2002), Griffing (2006) or King (1993). In particular, King's reconstruction method (how he rebuilt B2's key letters statistically) and whether it was ever applied to B1/B3 are unverified here. The project's prior notes mention King's "greater anomalies" ([academic_government_literature.md](research_notes/Prior%20Beale%20cipher%20research/academic_government_literature.md)).
- I found no peer-reviewed work on **identifying a book cipher's key book from the ciphertext number distribution**, on modeling **homophone-choice patterns** to infer key properties, or on joint plaintext/key-initial models for book ciphers. This looks like a genuine literature gap rather than a search failure. Caveat: search was limited to openly accessible sources.
- The relationship between Griffing's two 2006 papers (running key vs. XOR strings) is unresolved.

---

## 4. Methods that exploit the encoder's behavior (early occurrences, homophone tables, word reuse, skipping rules, offsets). How have analysts used these habits to narrow candidate keys or reconstruct key-text properties without the key?

### Takeaway
Analysts have exploited five recurring encoder habits:
1. **Reuse** of the same number for the same item (Hindu conspiracy), which turns a book cipher into a code.
2. **Alphabetical structure** in dictionary keys, which allows interpolation between anchors (Wilkinson, Hoover).
3. **Rule-driven skipping and offsets** (Robinson's no-figure lines, no chapter-heading pages, subtractive page key).
4. **Crib-able proper names and suffixes** (Hindu agent's name; Arnold's suffixes and initials).
5. **Language and subject leakage** that identifies the key class (French-language key; a book about German politics).

For Beale B1/B3, the two most powerful *unexploited* habits are probably **alphabetical (dictionary or index) structure** and **local sequential selection** (encoders scanning forward through nearby words), both testable without the key.

### Cited Findings
- **Reuse:** the Hindu-conspiracy encoder "repeated the same sequences of numbers for some words". After one group was matched to an agent's name, the rest was reconstructed "fragment by fragment". — [DVIDS](https://www.dvidshub.net/news/455772/friedman-testifies-hindu-conspiracy-trial-19-oct-1917)
- **Alphabetical interpolation:** an unknown code number between known anchors (e.g. between the codes for "a" and "and") must decode to a word alphabetically between them, "probably closer to 'a' if it is nearer that anchor". Implemented with a beta-weighted lattice over a 20,770-entry dictionary and an LM. Dictionary size and layout (about 780 pages, 29 rows per column) were inferred from code-number distributions. — [Chu, Valenti & Knight 2020](https://ar5iv.arxiv.org/html/2010.04746)
- **Alphabetical adjacency check (prison code):** THAT = 352/40 and THE = 352/43 sit on the same page with THAT just before THE, as in a dictionary. A reader used this to support the page/word dictionary reading. — [Schmeh 2020](https://scienceblogs.de/klausis-krypto-kolumne/2020/09/27/an-encrypted-message-from-a-prison-inmate/)
- **Skipping rules and offsets:**
  - Robinson's instructions: do not use lines containing figures or pages with chapter headings;
  - conceal the page via a subtracted key number (017 → subtract 16; 121 → subtract 120);
  - prefer whole words, signaled by pointing at a word's first letter;
  - avoid word-initial letters when a single letter is meant.
  — [CIA, *The Rote Kapelle*, pp. 93–94](https://archive.org/details/rotekapelleci00unit)
- **Running key "starting at any word in the line"** (Rote Drei): the start offset was free, with a keyword pre-encipherment. — [CIA, *The Rote Kapelle*](https://archive.org/details/rotekapelleci00unit)
- **Suffix and initial habits:** Arnold appended "'d", "s", "ed", "ing" and wrote absent names as initials. — [Wikipedia: Arnold Cipher](https://en.wikipedia.org/wiki/Arnold_Cipher); [dCode](https://www.dcode.fr/arnold-cipher). Wilkinson's dictionary code marks inflections such as "+ing". — [Chu et al. 2020](https://ar5iv.arxiv.org/html/2010.04746)
- **Word-initial frequency order** (relevant whenever the key letter is a word's first letter): "T, O, A, W (B, C) (S, D)" (Hitt, via Friedman). — [Riverbank 16](https://staff.fnwi.uva.nl/h.vandermeer/pubs/riverbank16.pdf)
- **Beale-specific habit evidence already in project notes:**
  - Hammer's chi-square "reduction ratio" was 3.5 for B2 but 6.58 for B1 and 6.50 for B3, against 5.55 for random. Hammer read this as B1/B3 favoring letter-counting.
  - B1 decoded with the DoI contains the Gillogly alphabetical strings ("ABFDEFGHIIJKLMMNOHPP").
  - Off-by-one shifts are documented in B2's encoding.
  — [Prior notes: academic_government_literature.md](research_notes/Prior%20Beale%20cipher%20research/academic_government_literature.md) (citing NSA doc656733 and Gillogly 1980)

### Inferences
- **Untried test 1, monotone (dictionary, index or alphabetical-list) key.** *Applicable to Beale: high value, low cost.* Several key types share one property: decoded letter = f(number), where f is **non-decreasing** in the alphabet. These include a dictionary by entry index, a dictionary by page number (letter = first letter of the page's first headword), an alphabetical index, a gazetteer, a list of names or subscribers, and Culper-style alphabetical code lists.
  - **How to test:** dynamic programming over 25 cut-points on 1..N (N = 975 for B3, 2906 for B1). Score each segmentation by an English LM on the decoded text, allowing a few out-of-order exceptions for encoder errors, as in Chu et al.'s soft interpolation.
  - **Coverage:** this tests the entire dictionary key class, **every edition at once**, without owning any book.
  - **Calibration:** run the same DP on B2. It should fail, since the DoI is not alphabetical.
  - **Context:** the Gillogly strings (alphabetical runs when B1 is read through the DoI) show that *someone* handled alphabetically ordered material while building B1. That makes an alphabetical-key or alphabetical-table hypothesis worth this cheap test.
- **Untried test 2, local sequential selection.** Hindu-style reuse and Robinson-style "whole word" habits imply encoders work in runs. If the B1/B3 encoder picked letters by scanning forward from a moving pointer (a common human habit), plaintext-adjacent cipher numbers will be **near each other** more often than chance.
  - **How to measure:** the distribution of |n_{i+1} − n_i|, and the rate of exactly +1/+2 steps, compared with shuffled controls.
  - **Payoff:** if present, consecutive numbers likely come from consecutive key words. The decoded letters must then spell the **key text's own initial-letter sequence**, a direct running-key-style constraint (Q3) that sharply restricts which corpora can match.
- **Untried test 3, layout-dependent reading rules.** Robinson's rules skip lines with numerals and pages with headings. A Beale encoder working from a physical book would likewise produce counts that drift relative to a reflowed Gutenberg text whenever the book has headings, footnotes, marginal notes, tables, catchwords, running heads or hyphenated line-ends.
  - **Applicable to Beale?** The project's miscount-tolerant refinement handles *small* drift, not systematic skips. Paginated scans (archive.org/HathiTrust OCR with page breaks) would let a search model "skip headings, footnotes and running heads" explicitly.
- **Untried test 4, line-, verse- or entry-initial rules.** If a Beale number counts **lines, verses, numbered sections or dictionary entries** rather than words, the letter is the first letter of that unit. Examples: a hymnal or poem by line number, Bible verses, numbered paragraphs of a legal code, almanac entries. Word-initial searches over Gutenberg would miss these even when the text is on Gutenberg, because Gutenberg prose is reflowed and verse/section numbering is not word counting.
  - **Applicable to Beale?** Yes. This is a new reading-rule family distinct from the 69 DoI rules and the word/letter-count Gutenberg sweeps.
- **Reconstructing key-text properties without the key.** The analogues of "the key's first 975 words contain about N words starting with x" come from a *candidate* plaintext letter distribution:
  - Assume English letter frequencies for B3's 618 symbols. For each letter, the encoder needed at least as many key-word initials in 1..975 as the number of *distinct* numbers he used for that letter.
  - Applied to any candidate solution, this gives lower bounds on the key's initial-letter counts in the first 975 words. Those bounds can be compared with corpora by class (prose, dictionary, Bible, legal, almanac) to rank classes before any book search.
  - This is the homophonic counterpart of Chu et al.'s dictionary-dimension inference, and I found no prior Beale work that does it.

### Gaps
- I found no documented historical case where analysts used a "preference for early occurrences" habit to identify a book. Evidence of that habit in Beale is project-internal (B2 analyses), not from comparable cases.
- I found no literature quantifying how human encoders choose homophones in book ciphers (forward scanning, nearest occurrence, reuse rate) across many historical examples. A small empirical study on solved book ciphers (Arnold letters, Hindu letters, Hoover) would be needed to set priors.

---

## 5. Cases where the key was a well-known document (constitution, Bible, newspaper issue, dictionary, almanac) and how analysts guessed the document class, plus key-text classes the Beale project has not covered

### Takeaway
Real key texts fall into a few classes:
- **dictionaries** (Bailey, Entick, a pocket dictionary, an 1880 English–German dictionary, Merriam-Webster pocket);
- **legal or political texts** (Blackstone; the DoI for B2);
- **almanacs and yearbooks** (Sorge's statistical yearbook);
- **religious books** (a Dutch prayer book; Bible chapter.verse.word formats);
- **popular or topical books and novels** (Collier's *Germany and the Germans*, *All This and Heaven Too*, *Es begann im September*, *The Three Musketeers*);
- **personal or annotated objects** (Regan's yearbook; Burr's numbered dictionaries);
- **periodicals** (Wulf Schmidt's puzzle magazine).

Analysts guessed the class from **plaintext vocabulary** (subject), **ciphertext statistics** (language), **code structure** (alphabetical monotonicity → dictionary), and **the user's situation** (cover story, possessions). Most of these classes are thinly represented on Project Gutenberg, especially in 1820s American editions.

### Cited Findings
- **Constitution or declaration class:** Beale B2's key is a variant printing of the Declaration of Independence. — [Wikipedia: Book cipher](https://en.wikipedia.org/wiki/Book_cipher)
- **Bible class and format:** a common book-cipher format uses "chapter, verse, and word number". — [Wikipedia: Book cipher](https://en.wikipedia.org/wiki/Book_cipher). A Dutch prayer book keyed Koehler's FBI-run traffic. — [Schmeh](https://scienceblogs.de/klausis-krypto-kolumne/update-five-encrypted-radio-transmissions-from-a-new-york-nazi-spy/)
- **Dictionary class:**
  - Bailey (Arnold) — [Wikipedia](https://en.wikipedia.org/wiki/Arnold_Cipher)
  - Entick (Culper) — [Britannica](https://britannica.com/topic/Culper-Spy-Ring)
  - pocket dictionary (Burr) — [Founders Online](https://founders.archives.gov/documents/Jefferson/99-01-02-6582)
  - unknown ~780-page dictionary (Wilkinson) — [Chu et al.](https://ar5iv.arxiv.org/html/2010.04746)
  - Scovell's dictionary — [Wikipedia](https://en.wikipedia.org/wiki/Book_cipher)
  - Semmes's two-column dictionary — [USNI 1918](https://www.usni.org/magazines/proceedings/1918/august/yiykaejr-gzqsywx)
  - 1880 English–German dictionary (Hindu conspiracy, San Francisco) — [DVIDS](https://www.dvidshub.net/news/455772/friedman-testifies-hindu-conspiracy-trial-19-oct-1917)
  - Merriam-Webster pocket dictionary (Hoover, unconfirmed) — [Schmeh](https://scienceblogs.de/klausis-krypto-kolumne/2020/09/27/an-encrypted-message-from-a-prison-inmate/)
- **Legal class:** Blackstone's *Commentaries* (Arnold–André). — [Wikipedia](https://en.wikipedia.org/wiki/Arnold_Cipher)
- **Almanac or yearbook class:** Sorge's statistical yearbook, used through its numeric tables. — [CCC 30C3](https://fahrplan.events.ccc.de/congress/2013/Fahrplan/events/5474.html); [Kaspersky](https://www.kaspersky.com/blog/ww2-zorge-book-cipher/8638/). A modern explainer demonstrates a book cipher on *Poor Richard's Almanack* (1733). This is a hypothetical example, not a historical case. — [Colonial Brewer, "Ottendorf or Book Cypher"](https://colonialbrewer.com/2021/09/25/colonial-spymaster-3-ottendorf-or-book-cypher/)
- **Periodical class:** Wulf Schmidt's crossword from a newsstand puzzle magazine. — [Schmeh](https://scienceblogs.de/klausis-krypto-kolumne/2017/07/04/a-cross-word-encryption-used-by-world-war-ii-spy-wulf-schmidt/)
- **Literary class (Soviet practice):** Rote Drei keys "were taken exclusively from literary works". — [CIA, *The Rote Kapelle*](https://archive.org/details/rotekapelleci00unit)
- **How analysts guessed the class:**
  - Subject from recovered vocabulary: a book on German politics (Friedmans). — [DVIDS](https://www.dvidshub.net/news/455772/friedman-testifies-hindu-conspiracy-trial-19-oct-1917)
  - Language from frequency count: French. — [NSA FOLDER_266 (search snippet)](https://www.nsa.gov/Portals/70/documents/news-features/declassified-documents/friedman-documents/reports-research/FOLDER_266/41760929080006.pdf)
  - Dictionary from alphabetical structure. — [Chu et al.](https://ar5iv.arxiv.org/html/2010.04746); [Schmeh 2020](https://scienceblogs.de/klausis-krypto-kolumne/2020/09/27/an-encrypted-message-from-a-prison-inmate/)
  - Advice that a key should fit the holder's cover story and likely contain the needed words. — [Wikipedia: Book cipher](https://en.wikipedia.org/wiki/Book_cipher)
- **Same-edition requirement:** the key must be "exactly the same edition". — [Wikipedia: Book cipher](https://en.wikipedia.org/wiki/Book_cipher); [dCode](https://www.dcode.fr/arnold-cipher)
- **Prior Beale key-class tests (project context):** an earlier public effort tried DoI variants, the Virginia constitution or declaration, Washington, Patrick Henry, Webster's speller, an 1830 American almanac, Morse's geography and the Constitution, all with negative results. The project's own Bayesian framing gives the empty Gutenberg search a likelihood ratio of only 1.1–3.3, because "A Lynchburg almanac, newspaper or private letter wouldn't be on Gutenberg". — [Prior notes: computational_analyses_and_code.md](research_notes/Prior%20Beale%20cipher%20research/computational_analyses_and_code.md)

### Inferences
**Catalog of cases (summary)**

| Case (date) | Key class | Number format | How key found | Beale lesson |
|---|---|---|---|---|
| Arnold–André (1779–80) | Legal treatise / dictionary | page.line.word (dictionary possibly page.column.word) | Agreed in advance; both held copies | Dictionary and legal classes are period-typical for an American gentleman |
| Culper (1779) | Dictionary-derived alphabetical code list | single integers 1–763, alphabetical | Codebook held by ring | **A single-integer code in alphabetical order** is a Beale-like format, so test monotonicity |
| Burr–Wilkinson (1806) | Pocket dictionary, hand-paged and numbered | page/column/word | Held by recipient | Private annotation defeats corpus search |
| Wilkinson–Spain (1790s) | Unknown ~780-page dictionary | page.[row] ± column | **Never found**; plaintext 75% recovered by monotonic LM method | Dictionary structure is solvable without the book |
| Semmes (1860s) | Two-column dictionary | (page) word, column A/B | Held by correspondents | Same |
| Hindu conspiracy (1917) | Topical non-fiction (Collier 1914) | page-line-letter triples | **Plaintext solved without book**; book found by chance after subject inferred | Reuse and name cribs; infer subject from partial plaintext |
| Sorge (1930s) | Statistical yearbook tables | straddling checkerboard + numeric additive | Operator's confession | Almanac as **numeric** key; a different mechanism |
| Rote Kapelle / Rote Drei (1940s) | Novels ("literary works") | page-line-letter 6-digit + subtractive key; running key from any word | Turned operator; insider disclosure; villa library; French identified by frequency | Language or class by statistics; skip rules and offsets |
| Duquesne/Sebold (1940) | Novel | not documented | Double agent | Seizure is the norm |
| Koehler (1942–44) | Dutch prayer book | not documented | Double agent | Religious-book class |
| Salam (1942) | Novel (*Rebecca* vs "The Unwarranted Death", disputed) | not documented | Capture | Legends can misname the key |
| Regan (2001) | Personal yearbook | numbers with suffix "a" | Confession; never decoded | Private keys may never be recovered |
| Hoover (prison) | Pocket dictionary (unconfirmed) | page/word | Reader inference from alphabetical adjacency | Monotonic check works on small samples |

**Key-text classes and methods the Beale project has not covered** (each is an inference or proposal, not a sourced finding):

1. **Dictionaries and other alphabetical lists, all editions at once**, via the monotone DP test (Q4 test 1). This needs no book and covers Entick, Walker, Johnson abridgements, Bailey and Webster 1806/1828, as well as indexes, gazetteers and subscriber lists. It is the single highest-value untried test, given that the historical record (Q1) shows dictionaries were the dominant American key class.
2. **Line-, verse-, entry- and section-initial reading rules** (Q4 test 4) over Bibles (KJV chapter/verse sequences), psalters and hymnals, verse collections, numbered statutes (e.g. Virginia's revised code of the period), almanac calendar lines, and numbered dictionary entries. These sit on top of texts Gutenberg partly has, but with a reading rule the project has not run.
3. **Paginated or lineated specific editions** (archive.org/HathiTrust OCR with page and line breaks), searched with **layout-aware skip rules**: headings, running heads, footnotes, catchwords and lines with numerals, as Robinson's rules show encoders actually avoided such regions. This addresses the "same edition" requirement that every source stresses.
4. **Newspapers and periodicals** (Virginia and Maryland papers of about 1819–1822; national weeklies) and **almanacs** (Virginia, Maryland and national almanacs of 1819–1822, beyond the single 1830 almanac already tried). Both are off-Gutenberg and need OCR-tolerant matching; the project's miscount-tolerant refinement is a good fit. For a newspaper, the key unit is one issue (B3 needs ≥975 words, B1 ≥2906 for a single-text key, plausibly one or two pages of a four-page paper).
5. **Legal texts in specific editions:** Blackstone (period American editions), the Virginia code, acts of assembly, land-office or patent forms (thematically apt for a treasure claim), and state constitutions beyond those already tried.
6. **Joint B1+B3 shared-key homophonic solve** (Q3), and a **key-side language-model prior** on consecutive numbers (Q3). These are methods rather than classes, and they test "key is English prose" against "key is a dictionary, list or table" with no candidate text.
7. **Class fingerprinting before searching:** use any partial or candidate B3 decryption to derive lower bounds on initial-letter counts in key positions 1–975, then rank classes (prose vs. dictionary vs. Bible vs. legal vs. almanac) by how well their initial-letter distributions satisfy them. This is the Beale counterpart of the Funkabwehr's "the key must be French" step.
8. **Private or annotated key:** keep explicit prior mass on keys like Burr's numbered dictionary or Regan's yearbook. No search can find these, and history shows they occur.

### Gaps
- I found no documented historical case of a **newspaper issue** used as a book-cipher key with the specific issue later identified. Newspapers remain a theoretical rather than historically attested class in these findings.
- I found no attested historical book cipher keyed to a **constitution** other than Beale B2 (DoI), and none keyed to a **specific Bible edition** where the edition mattered. The chapter/verse/word format is attested generically only.
- I did not verify the availability or coverage of 1819–1822 Virginia newspapers and almanacs in digitized collections (Chronicling America, Virginia Chronicle, HathiTrust, archive.org). That is needed before items 4–5 can be costed.
- Kahn's *The Codebreakers*, Bauer's *Unsolved!* and *Secret History*, and Dunin & Schmeh's *Codebreaking* (chapter on dictionary codes and book ciphers) were not accessible online. They may contain further cases (e.g. more on Hindu-conspiracy mechanics, Ottendorf-style uses, 19th-century agony-column book codes) that would sharpen these priors.
