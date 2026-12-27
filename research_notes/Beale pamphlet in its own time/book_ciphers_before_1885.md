# Book Ciphers Before 1885: Who Used Them, What the Public Could Read About Them, and How Ordinary the Beale Method Was

## Who first described using a book as the key, and what did the theorists say?

### Takeaway
The agreed-book key was more than 300 years old by 1885: writers from 1526 on describe it, and Vigenère (1586) gives the page, line and letter form that became standard. The one printed account I found that numbers every word of a text from beginning to end and then picks letters out of the numbered words is Klüber's *Kryptographik* (Tübingen, 1809), in German.

### Cited Findings
- **Aeneas Tacticus (4th century BC) is not a book cipher.** Dots or pinpricks mark letters in an ordinary book; the book carries the message and is not a key. Secondary. — [Leighton & Matyas, "The History of Book Ciphers," CRYPTO '84, pp. 101–113](https://link.springer.com/chapter/10.1007/3-540-39568-7_11)
- **Silvestri, *Opus Novum* (Rome, 1526)** is the first true description those authors found: a word list in columns, cited by symbols for column and row. Cardano (1550s) and Porta (1563) give clumsier versions. Secondary. — [Leighton & Matyas](https://link.springer.com/chapter/10.1007/3-540-39568-7_11)
- **Vigenère, *Traicté des Chiffres* (1586), pp. 208–9** numbers page, line and letter-in-line. He thought it could not be broken without the key, but slow and error-prone. He credits Alberti; Leighton and Matyas call that a mistranslation. Secondary. — [Leighton & Matyas](https://link.springer.com/chapter/10.1007/3-540-39568-7_11)
- **Breithaupt, *Ars decifratoria* (Helmstadt, 1737), pp. 20–21** uses page and line, calls the method very common, known even to vagrants, and warns that an investigator might find the book. Secondary. — [Leighton & Matyas](https://link.springer.com/chapter/10.1007/3-540-39568-7_11)
- **Falconer, *Cryptomenysis Patefacta* (London, 1685)**: I searched the scan's text for an agreed-book key and found none. It does cover hiding a message in the first letters of the words of a text. Primary, negative; the OCR is noisy, so a passage could be missed. — [archive.org full text](https://archive.org/stream/cryptomenysispat00falc/cryptomenysispat00falc_djvu.txt)
- **Thicknesse, *A Treatise on the Art of Decyphering* (London, 1772), pp. 111–112**: the parties agree on one edition and cite page, line and word, "in a manner that is scarce possible to be disclosed without the key." Whole words only. Primary. — [archive.org full text](https://archive.org/stream/atreatiseonartd00thicgoog/atreatiseonartd00thicgoog_djvu.txt) <!-- us-english: ok -->
- **Blair, "Cipher," in Rees's *Cyclopaedia*** (article issued 1807; volume title page 1819): "a method of employing figures, common enough in the present day," citing words "by the corresponding pages and lines of some rare printed book." Primary. — [archive.org full text, vol. 8](https://archive.org/stream/cyclopaediaoruni08rees/cyclopaediaoruni08rees_djvu.txt) <!-- us-english: ok -->
- **Klüber, *Kryptographik* (Tübingen, 1809), "Buchchiffre," §§217–228, pp. 341–353.** Primary (read in German; the English is mine). — [archive.org full text](https://archive.org/stream/10431137bsb/10431137bsb_djvu.txt)
  - The key may be a book, a newspaper or any other printed sheet, in the same edition on both sides.
  - First method: page, line, word, syllable, letter.
  - Second method (§§222–227): take a printed sheet or a few pages and "numerire man von Anfang bis zu Ende jedes Wort, in arithmetischer Ordnung" (number every word from beginning to end in arithmetical order).
  - A bare number means the whole word. A number with dots means a letter of that word; one dot is the first letter. Strokes pick syllables.
  - Worked example: "ach" is written `3. 61....`, that is, the first letter of word 3 and the third and fourth letters of word 61.

### Inferences
- The Beale system is Klüber's second method cut down to one rule: always the first letter, so no dots are needed. It is simpler than the printed version, not cleverer.
- Nothing here shows a line of descent. I found no English translation of Klüber and no American mention of the 1809 passage.

### Gaps
- Porta, Cardano, Silvestri, Vigenère and Breithaupt were read only through Leighton and Matyas. Hermann and Bielefeld, both named as leads, were not checked at all.
- An intermediate English text that repeats Klüber's running count could exist. I did not find one.

## Who really used book ciphers before 1885, and in what format?

### Takeaway
Real use was heavy among American diplomats, officers and politicians from 1776 to 1876, and most of it was dictionary code cited by page, column and line. A smaller group counted straight through a passage, but they numbered **letters**, not words: Dumas (1776) and Trist (1847).

### Cited Findings
**Straight-through counting (closest in form to Beale)**
- **C. W. F. Dumas to the Committee of Secret Correspondence, 30 April 1776.** He numbered every character of 13 lines in his edition of Vattel, 1 to 682, punctuation included. He told the committee to list the lines "lettre par lettre" in a column beside their numbers. Primary. — [Founders Online](https://founders.archives.gov/documents/Franklin/01-22-02-0243). The editors identify the book as Vattel's *Droit des gens*.
- Franklin found it "too tedious for a whole letter" (to Lovell, 10 Aug 1780), yet told Livingston on 25 June 1782 that he preferred "the old one of Dumas." Secondary. — [Tomokiyo, Cryptiana](http://cryptiana.web.fc2.com/code/franklin.htm)
- **Barbeu-Dubourg to Franklin, 10 June–2 July 1776**, sends a numbered alphabet in which each main letter has several numbers, used in turn "pour mettre les curieux en defaut." Primary. — [Founders Online](https://founders.archives.gov/documents/Franklin/01-22-02-0274). That it came from numbering the letters of a key text is the finding of [Leighton & Matyas](https://link.springer.com/chapter/10.1007/3-540-39568-7_11) (secondary); the letter does not say so.
- **Nicholas Trist to Buchanan, 3 June 1847**, from Mexico: let the preface of a book "be numbered from one onward until every letter of the alphabet is reached." In practice he used about 60 numbers. On 23 July 1847 he added a page, line, letter form, e.g. (33,4,5). Matyas later identified the book as Joseph Borras's Spanish grammar. Secondary, quoting the dispatches. — [Weber, *Masked Dispatches*, ch. 15](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)

**Dictionary and page-reference codes**
- **Jefferson and Madison, January 1783**: Nugent's French–English pocket dictionary (2nd ed., 1774). Example: 33.19 is page 33, line 19, "anecdote." The edition had no page numbers, so the editors conclude both men numbered their own copies. Both made miscounts. Primary letter with editors' note. — [Founders Online](https://founders.archives.gov/documents/Madison/01-06-02-0044)
- **Arthur Lee, June 1776** (page plus letters for word position), **John Jay**, Robert Morris, William Bingham and others used Entick's or Boyer's dictionaries, often with an added offset or pages counted backward. Secondary. — [Weber](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt); [Tomokiyo](http://cryptiana.web.fc2.com/code/bookcode.htm)
- **Arnold and the British command**: Blackstone, then Bailey's dictionary (21st ed., 1770), cited by page, column and line with one added to each. Secondary. — [Leighton & Matyas](https://link.springer.com/chapter/10.1007/3-540-39568-7_11)
- **Burr and Wilkinson**: each "purchased each a pocket dictionary—paged them exactly alike and numbered all the words in each column alike." Primary, but secondhand testimony. — [Rufus Easton to Jefferson, 17 Oct 1807](https://founders.archives.gov/documents/Jefferson/99-01-02-6582)
- **Isaac Briggs and Wilkinson, January 1807**: a message sent for President Jefferson, whose own note gives the key: a dictionary printed at Wilmington, Delaware, in 1804, "deduct always 58. from the page," with a dot for the second column. Primary. — [Founders Online](https://founders.archives.gov/documents/Jefferson/99-01-02-4839). The transcription reads "Penyl"; [Tomokiyo](http://cryptiana.web.fc2.com/code/wilkinson.htm) reads "Perry's."
- **Confederate command, 1862**: Jefferson Davis to A. S. Johnston, 26 March, "146,L,20" for "junction" (page, column, word). J. E. Johnston wrote to R. E. Lee in the same form on 8 April. The book was identified in 2017 as a Webster school dictionary of 1857. Semmes used Reid's dictionary. Secondary. — [Tomokiyo](http://cryptiana.web.fc2.com/code/civilwar5.htm)
- **Business use**: Detroit oil merchants Shaw and Hinman used a dictionary code for private trade from 1874; it became the Oregon election code. Secondary. — [Weber, ch. 20](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)
- **Science**: Harvard College Observatory's 1881 telegraph code turned numbers into dictionary words by page and word number. Secondary. — [Leighton & Matyas](https://link.springer.com/chapter/10.1007/3-540-39568-7_11)

### Inferences
- Three corrections to section 1 of `research_notes/Lessons from similar cipher cases/book_and_running_key_ciphers.md`:
  - It says formats were "never a single running word count like Beale's." True of words in the cases found, but single running counts of **letters** are documented for 1776 and 1847.
  - It says no source connects Burr's dictionary to Entick. Leighton and Matyas and Tomokiyo name the 1800 Wilmington Entick. Weber says only "possibly" Entick and calls the edition uncertain. The sources disagree.
  - The Easton letter, which had not loaded then, is now read in full and says what that note reported.
- Hand-numbering a private copy, as Beale's method needs, was normal practice (Jefferson and Madison; Burr and Wilkinson).

### Gaps
- Lovers, smugglers and secret societies: I found no documented book-cipher case, but I did not search them in depth.
- Cryptiana pages were read earlier through an automated reader. The browser later refused the site, so I could not recheck the wording there against the pages.

## Is there any example before 1885 of numbering the words of a text straight through and taking first letters?

### Takeaway
No. I found no use and no published description before 1885 of the exact Beale rule, and no case of the Declaration, the Constitution, a psalm or the Bible serving as a number key. Each half of the rule existed separately, and Klüber (1809) comes within one step of joining them.

### Cited Findings
- **Nearest in print:** Klüber's second method, 1809: consecutive word numbers, with dots choosing the letter. Primary. — [archive.org](https://archive.org/stream/10431137bsb/10431137bsb_djvu.txt)
- **Nearest in use:** Dumas, 1776, and Trist, 1847: consecutive numbers on letters. — [Founders Online](https://founders.archives.gov/documents/Franklin/01-22-02-0243); [Weber](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)
- **Whole-word numbering in America:** Myer's *Manual of Signals* (1868 ed.), p. 317, suggests "numbering the words in Webster's Dictionary" and signaling the numbers; written down, they "would be a good cipher." A number means the word, not its first letter. Primary. — [archive.org](https://archive.org/stream/manualofsignalsf00myerrich/manualofsignalsf00myerrich_djvu.txt)
- **Hartford, 1805:** a 48-page *Dictionary; to enable any two persons to maintain a correspondence, with a secrecy, which is impossible for any other person to discover* told buyers how to number the words in a matched pair of copies. The authors call it the first commercial venture of its kind in America and find no sign that it sold well. Secondary. — [Leighton & Matyas](https://link.springer.com/chapter/10.1007/3-540-39568-7_11)
- **The Declaration in a cipher, but as the message:** Robert Patterson's challenge to Jefferson, 19 December 1801, hid the Declaration's opening as plaintext. It was solved only in modern times. Secondary. — [Tomokiyo](http://cryptiana.web.fc2.com/code/jeffers4.htm)
- **The pamphlet's own account is telling.** The narrator says he tested "every book I could procure, by numbering its **letters**" (p. 10) before the Declaration gave the clue. That is the Dumas and Trist method, not the one that worked. Primary. — [*The Beale Papers*, Wikisource](https://en.wikisource.org/wiki/The_Beale_Papers); read in the repo copy, `data/raw/wikisource_text/page10.txt`
- **Where I looked for the exact method and found nothing:**
  - Read or keyword-searched: Falconer, Thicknesse, Blair/Rees, Klüber, Poe, Myer, the 1873–1885 magazine articles cited below, Weber, Leighton and Matyas, and Tomokiyo's pages on Franklin, Jefferson, book codes and the Civil War.
  - Google Books, limited to dates between 1750 and 1885: about a dozen queries combining cipher or cryptogram with "number the words," "first letter," "initial letter," "numbered consecutively," "same edition," "Declaration of Independence," "Constitution," "Bible," "chapter and verse," "psalm" and "Lord's Prayer."

### Inferences
- This is a moderately strong negative. Leighton and Matyas studied the Beale ciphers and surveyed this history for a cryptology conference, and they cite no earlier example either.
- Taking first letters was not strange in itself: Poe's 1841 book cipher builds a message letter by letter, and acrostics were familiar. Numbering words instead of letters makes hand-numbering several times shorter.
- The word "letters" on p. 10 is either a slip or a sign that the author knew the letter-counting form. It cannot settle which.

### Gaps
- Google Books search misses badly scanned text and returned very little for long queries. A negative there is weak on its own.
- Newspapers and puzzle columns belong to other researchers and were not searched here.

## What could an American have read about it by 1822, and by 1885?

### Takeaway
By 1822 an educated American could read about book ciphers in Rees's *Cyclopaedia* or in reports of the Burr trial at Richmond, Virginia. By 1885 the idea had been in popular magazines, an army manual, a congressional inquiry and one of the best-known newspaper exposures of the age.

### Cited Findings
**By 1822**
- **Rees's *Cyclopaedia***, with Blair's long "Cipher" article, had an American edition from Bradford of Philadelphia, begun about 1805–06. Secondary for the American edition. — [Weber, ch. 14 (Gaddy)](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)
- **The Burr trial, Richmond, 1807.** A witness told the court that in Wilkinson's cipher "a small pocket dictionary was also used." Printed 1808. Primary. — [Carpenter, *Trial of Col. Aaron Burr*, vol. 3, p. 406](https://books.google.com/books?id=BFgDAAAAYAAJ&pg=PA406&output=text)
- Captain Walbach swore at Richmond on 5 September 1807 that he had seen Wilkinson use "the pocket dictionary, now presented to you, in writing cypher." Printed 1816. Primary. — [Wilkinson, *Memoirs of My Own Times*, vol. 2](https://books.google.com/books?id=J8VJAQAAMAAJ&pg=PT124&output=text) <!-- us-english: ok -->
- The Hartford dictionary of 1805 (above) was on sale, with unknown reach.

**1822 to 1885**
- **Poe, "A Few Words on Secret Writing," *Graham's Magazine*, July 1841.** Both parties take the same edition, "the rarer the edition the better"; 121-6-8 means page 121, sixth letter, eighth line. Primary. — [E. A. Poe Society](https://www.eapoe.org/works/essays/fwsw0741.htm)
- ***Scientific American*, 1866, p. 296**, reprints a *Chambers's Journal* story in which a reader solves a newspaper-advertisement cipher (numbers such as 236-49) by working out the size of the pocket dictionary behind it and then finding the book. It may be fiction. Primary. — [Google Books](https://books.google.com/books?id=GrPDJIJ5ue0C&pg=PA296&output=text)
- **US Army**: Blair's article was reprinted anonymously by the Signal Department about 1869 and used as a text. Secondary. — [Weber, ch. 14](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)
- **British magazines, 1873–76**, all describing dictionary or book keys. Primary. — [*Practical Magazine* 1 (1873), p. 318](https://books.google.com/books?id=u-8iAQAAMAAJ&pg=PA318&output=text); [*Cornhill* 29 (1874), p. 179](https://books.google.com/books?id=UoFHAAAAYAAJ&pg=PA179&output=text); [*All the Year Round* 35 (1875–76), pp. 510–511](https://books.google.com/books?id=QFmCbRGWVlwC&pg=PA511&output=text)
- ***Shorthand*, vol. 2 (1885), p. 222**: numerals can "indicate the locality of letters or words in a pre-arranged book." Primary, same year as the pamphlet. — [Google Books](https://books.google.com/books?id=kwMCAAAAYAAJ&pg=PA222&output=text)

### Inferences
- A Virginian of 1822 with some schooling or army, legal or political ties could plausibly know that a shared book makes a cipher. A buffalo hunter inventing the first-letter variant alone is possible, since it needs no theory, but nothing I found would have taught it to him.
- For a Lynchburg author or reader in 1885 the general idea needed no special learning.

### Gaps
- Britannica, Chambers's, the *Encyclopaedia Americana* and Appleton's cyclopedias were not checked; the pages I tried returned 404. Boys' books and school readers: one search, nothing found. <!-- us-english: ok -->
- I did not show that any of these titles was held or sold in Lynchburg.

## What was the public reputation of book ciphers?

### Takeaway
The standard verdict from 1586 to 1885 was the same: safe without the book, tiresome with it. Expert writers looked down on the method as crude, and after 1878 informed readers also knew that a patient searcher could find the book.

### Cited Findings
- **Safe:** Blair says it "possesses the property of being undecipherable without the key." Primary. — [Rees](https://archive.org/stream/cyclopaediaoruni08rees/cyclopaediaoruni08rees_djvu.txt)
- **Crude:** the same article calls it "puerile and unscientific to the last degree," though "sanctioned by modern practice, among military commanders and officers of state." Primary. — [Rees](https://archive.org/stream/cyclopaediaoruni08rees/cyclopaediaoruni08rees_djvu.txt)
- **Recommended:** Klüber (1809) thinks it as secure against discovery as possible and very much to be recommended. Primary. — [Klüber](https://archive.org/stream/10431137bsb/10431137bsb_djvu.txt)
- **Secure but breakable:** Poe says it is "very secure; yet it is possible to decipher any cryptograph written by its means," and objects to the time it takes. Primary. — [Graham's, 1841](https://www.eapoe.org/works/essays/fwsw0741.htm)
- **Tedious:** *Cornhill* (1874) calls it "intolerably tedious" but "undiscoverable without the aid of the key." Primary. — [Google Books](https://books.google.com/books?id=UoFHAAAAYAAJ&pg=PA179&output=text)
- **Near perfect:** *Practical Magazine* (1873) calls it "almost absolutely inscrutable by strangers." Primary. — [Google Books](https://books.google.com/books?id=u-8iAQAAMAAJ&pg=PA318&output=text)
- **1885:** so long as the book stayed secret, "no power on earth could ascertain what was indicated." Primary. — [*Shorthand*](https://books.google.com/books?id=kwMCAAAAYAAJ&pg=PA222&output=text)
- **After the scandal:** the *International Review* (1879) says the dictionary cipher "has always been considered safe," but "with patience a dictionary code of this class can be discovered, provided there are enough ciphers." Primary. — [vol. 6, p. 412](https://books.google.com/books?id=CFfOAAAAMAAJ&pg=PA412&output=text)

### Inferences
- The pamphlet's premise, that two papers stay locked until someone names the right text, matched what readers had been told for decades. It would have sounded reasonable, and it invited readers to try books at home.
- Period readers would probably not have asked the modern question, whether the numbers can be tested without the book. Poe asserts that it can be done but shows no way to do it for a book cipher, and the others do not raise it.

### Gaps
- These are writers' opinions. I found no direct evidence of what ordinary readers thought.

## What was the 1876–78 "cipher dispatches" affair, and what did it teach the public?

### Takeaway
Verified: Democratic agents in the disputed 1876 election used dictionaries as code books, and newspapers and Congress explained the trick to the nation between 1877 and 1879. The solvers described hunting through dictionary after dictionary until one made sense, which is very close to the pamphlet's own account six years later.

### Cited Findings
- **Two dictionaries, not one.** Primary. — [*The Cipher Dispatches*, New York Tribune extra (1879), p. 3](https://books.google.com/books?id=JXYyAQAAMAAJ&pg=PA3&output=text)
  - Oregon: "a little 'Household English Dictionary,' published by T. Nelson & Sons, London," read by moving four pages.
  - The other dictionary dispatches (Florida, per the *International Review*): Webster's *Pocket Dictionary*, moving one to five pages.
- **How the Tribune told it:** "It was only necessary to try every dictionary within reach till one was discovered by which it was possible to make sense." Primary. — [same page](https://books.google.com/books?id=JXYyAQAAMAAJ&pg=PA3&output=text)
- **Direction of the shift.** The Tribune says turn "back" four pages; the *International Review* works an example forward (page 30 to page 34). They disagree in wording. — [International Review, p. 412](https://books.google.com/books?id=CFfOAAAAMAAJ&pg=PA412&output=text)
- **How the second book was found:** the author collected small dictionaries, dropped those without the word "geodesy," and had the answer "in ninety minutes at the Library of Congress." Primary. — [International Review](https://books.google.com/books?id=CFfOAAAAMAAJ&pg=PA412&output=text). Weber names the solver as Edward Holden. — [Weber, ch. 20](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)
- **Edition of the first:** Weber gives 1872 (241 pages); the *International Review* gives 1876. The sources differ.
- **Reach:** the Oregon key was in Detroit papers and the *New York Times* by 8 February 1877; the Tribune series ran in September and October 1878 on a circulation of about 60,000; Tilden testified before crowds in February 1879. Secondary. — [Weber, ch. 20](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)

### Inferences
- This is the best single reason to think an 1885 buyer already knew what "finding the key book" meant.
- The Tribune's line and the pamphlet's "a test was made of every book I could procure" tell the same story of method. That fits an author writing after 1878, but it is also the obvious way to describe the search. It is suggestive and proves nothing about date or authorship.

### Gaps
- I did not trace Virginia or Lynchburg newspaper coverage; that belongs to the local-newspaper strand.
- Hassard's "Cryptography in Politics" (*North American Review*, March 1879) was not read.

## Did Jefferson, his circle or other Virginians use a cipher of this kind?

### Takeaway
Virginians used book keys repeatedly: Jefferson and Madison in 1783, Arthur Lee in 1776, Confederate commanders in 1862. All cited pages and lines or columns of a book. None that I found numbered the words of a text straight through.

### Cited Findings
- **Jefferson and Madison, 1783:** the Nugent dictionary code above. They soon replaced it with numbered code lists. Primary, with editors' note. — [Founders Online](https://founders.archives.gov/documents/Madison/01-06-02-0044). Weber says the change removed "the common error of miscounting lines and word positions." — [Weber](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)
- **Jefferson, 1807:** he wrote out the dictionary key for the Briggs–Wilkinson message in his own note, so he still knew the method as president. Primary. — [Founders Online](https://founders.archives.gov/documents/Jefferson/99-01-02-4839)
- **Patterson to Jefferson, 1801:** a transposition system, not a book cipher. Secondary. — [Tomokiyo](http://cryptiana.web.fc2.com/code/jeffers4.htm)
- **Robert R. Livingston** (a New Yorker) appears among the Revolutionary book-code correspondents. Secondary. — [Tomokiyo](http://cryptiana.web.fc2.com/code/bookcode.htm)
- **Arthur Lee, 1776; Davis, J. E. Johnston and R. E. Lee, 1862:** see the use section. — [Weber](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt); [Tomokiyo](http://cryptiana.web.fc2.com/code/civilwar5.htm)
- **Nicholas Trist** used the straight-through letter count in 1847 and was postmaster of Alexandria, Virginia, from 1870. Secondary. — [Weber, ch. 15](https://archive.org/stream/masked_dispatches-nsa/masked_dispatches_djvu.txt)

### Inferences
- Trist is the most interesting Virginia link in form. I recall that he married a granddaughter of Jefferson; I did not check that here. His cipher sat in State Department dispatches, and I found no sign that it was publicly known by 1885.
- **Judgment for 1822:** the idea was known to diplomats, officers and encyclopedia readers; the exact Beale rule was unattested. Plausible, but unusual.
- **Judgment for 1885:** the idea was common knowledge and carried a strong reputation for safety. The exact rule was still unattested in what I searched, but it is a short step from things in print. An 1885 author needed no special source.
- Neither date is ruled out by the cipher method. The method is weak evidence on when the ciphers were made.

### Gaps
- Nothing was found on Wythe and book ciphers. His name was not searched separately.
- Confederate book codes were read about, not seen in the Official Records.

## Worth fetching

None of these was downloaded. Sizes are unknown unless given.

| Item | URL | Why |
|---|---|---|
| Klüber, *Kryptographik* (1809), pp. 341–353 | https://archive.org/details/10431137bsb | Closest printed precedent; check the page images against the OCR |
| Hartford *Dictionary* (1805), 48 pp. | No open scan found | Directions for numbering words; needs a library copy |
| Weber, *Masked Dispatches*, full text (about 630 KB) | https://archive.org/details/masked_dispatches-nsa | Trist, Jefferson–Madison and 1876 chapters |
| Leighton & Matyas (1985), 13 pp. | https://link.springer.com/content/pdf/10.1007/3-540-39568-7_11.pdf | Main survey; in copyright, so for reference only |
| *The Cipher Dispatches* (1879) | https://books.google.com/books?id=JXYyAQAAMAAJ | Full public explanation of dictionary ciphers |
| Hassard, "Cryptography in Politics," *North American Review* 128 (March 1879), pp. 315–325 | Not located | A solver's own account; unread |
| *International Review* 6 (1879), from about p. 405 | https://books.google.com/books?id=CFfOAAAAMAAJ | Article on solving the dispatches |
| Fox, *Memorials and Correspondence*, vol. 2 (1853), p. 384 | Not located in full | Said to use the term "book-cypher" of Burgoyne in America; unverified, seen only as a search snippet <!-- us-english: ok --> |
