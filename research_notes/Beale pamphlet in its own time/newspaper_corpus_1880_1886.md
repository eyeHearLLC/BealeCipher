# What American readers actually saw, 1880-1886: buried treasure, ciphers, puzzles and cheap pamphlets in the newspapers and books held locally

**What matters most for the larger question** (details and sources in the sections below):

1. **A treasure whose hiding place is written in cipher was already in print, and in a Virginia paper, eleven months before the pamphlet.** The "silver cave" legend of Jasper, N.Y. ran in at least seven papers from December 1883 to March 1885, among them the Clarke Courier of Berryville, Va., on 8 May 1884. It is the only buried treasure with an actual cipher found in seven years of newspapers, apart from Poe's "Gold-Bug". A New York local history of 1884 also states as common tradition that exiles "prepared charts in cypher, pointing out the location of the hidden treasure". <!-- us-english: ok -->
2. **The pamphlet itself left no trace** in 20.3 million newspaper articles or 27,107 Virginia pages. No Lynchburg paper of 1880-1886 is in either corpus, so this is silence outside Lynchburg, not silence in Lynchburg.
3. **Ciphers made by counting words were news in the weeks before the notices of 10 April 1885.** The Richmond Dispatch explained Ignatius Donnelly's Shakespeare cipher as a matter of "counting" on 12 September 1884; the Indianapolis Journal gave a worked example on 5 April 1885.
4. **The book cipher had been explained in plain words in ordinary country papers by March 1884** (Tennessee and Kansas), with dictionaries, spelling books and the Bible named as keys. A standard household recipe book (1867) and the detective novel "Monsieur Lecoq" (1880 edition) also gave full instructions.
5. **The story's parts were stock parts**: the dying or absent owner, the trusted keeper, the paper left behind, the exact bearings, the years of delay. A Texas editor wrote in 1886, "The story is invariably the same." The tone of the press was neutral to amused; open belief was very rare.
6. **Fifty cents was dear for 23 pages.** Pamphlets of 24 to 50 pages went for 10 to 25 cents. The later price of ten cents was the going rate.

**Corpora and how to read the citations**

- **AS** = American Stories, a machine re-reading of Chronicling America cut into articles, archives `data/raw/american_stories/faro_1880.tar.gz` to `faro_1886.tar.gz`, all read in full: **20,283,385 articles, 725,474 page scans, 636 title records, about 3.35 billion words, 48 states and territories**. Articles by year: 1880 2,482,134; 1881 2,547,382; 1882 2,625,386; 1883 2,890,685; 1884 3,033,967; 1885 3,251,975; 1886 3,451,856. Titles published in Virginia: 15 titles, 856,747 articles. An id such as `1884-04-06_p2_sn82015137#2` gives date, page, Library of Congress title number and article number in that year's archive.
- **VA** = the project's Virginia page text (source S41), `data/derived/newspapers/text/<title>/<date>_ed-1.txt`: **27,107 pages, 6,352 issues, 19 titles, 1880-1886**. This text includes advertisements. AS mostly leaves display advertisements out.
- **LoC** and **BL** = the Library of Congress and British Library book collections held locally (sources S63 and S65), cited by record number.
- **Chronicling America is not a fair sample of the American press.** It holds what state projects chose to film. Big-city dailies, story papers, magazines and whole towns (Lynchburg among them) are missing or thin. Every rate below is a rate in this corpus.
- **[eye]** = I read the passage itself. **[machine]** = a pattern count, with precision given where a sample was read. "Passage" = one article hit; "cluster" = passages that share four-word runs, so roughly one story with its reprints.
- The machine text is poor with figures. Sums and dates in quotations marked [OCR] may be wrong. Plain letter errors in quotations are repaired; words in square brackets are my reading.
- Code: `beale/pamphlet_context_news.py`; outputs and run log: `data/derived/pamphlet_context/`.

## 1. Is there any trace of the pamphlet itself in 1885-1886?

### Takeaway
No. Neither the title, the names, the place, nor the known phrases of the Lynchburg notices turn up in any paper of either corpus from 1880 to 1886. The silence is meaningful for Richmond, Staunton, Alexandria and the national exchanges, but says nothing about Lynchburg, whose papers are not held.

### Cited Findings

**What was searched for** [eye: every hit read]
- "Beale papers", "Beale treasure", "Beale" near treasure or cipher; Buford or Bufords near treasure; Morriss near treasure or cipher; J. B. Ward; Bedford County near buried treasure; Peaks of Otter; 1819 or 1822 near treasure; the Declaration of Independence near cipher.
- Phrases of the notices: "Treasure Buried in Bedford", "The Buried Treasure" near Bedford or Lynchburg, "pick and shovel" near book, pamphlet or Bufords, "strike for Bufords", "grow rich or starve"; and the agents W. W. Watts and J. R. Coomes.

**National papers (AS)** [eye]
- 1885: 58 passages for "Beale", 14 for Buford, 25 for Morriss, 1 for Bedford, 0 for J. B. Ward, 7 for the notice phrases. None concerns the pamphlet.
- 1886: 45 for "Beale", 21 for Buford, 4 for Morriss, 4 for J. B. Ward (a man in Wilmington, Delaware, and one in Essex, New Jersey), 0 for the notice phrases. None concerns the pamphlet.
- Second, looser check: all 14,505 stored passages dated April 1885 to December 1886 were searched for any treasure or cipher word within 300 characters of a spelling-tolerant Bedford, Lynchburg, Buford, Beale, Blue Ridge or Peaks of Otter. Nine hits, all irrelevant (a Missouri sheriff named Buford, for example).
- The nearest echo is a different story: an eccentric German with "pick and shovel" digging at Union Mills, Maryland, guided by a "superhuman agency" (Democratic Advocate, Westminster, Md., 1885-02-07 p. 3; Evening Star, Washington, 1885-02-12 p. 3).

**Virginia papers (VA)** [eye]
- Every "Beale" of April to December 1885 is a known person: Dr. James Beale, the jail physician in the Cluverius murder case; Rev. G. W. Beale; a Horace Beale divorce; "Beale Lands". Every "Buford" is A. S. Buford the railroad man, or the family of Paschal Buford in unrelated items.
- Second, looser check: 1,794 Virginia issues from 15 March 1885 to 31 December 1886 were searched for spelling-tolerant forms. Nothing.
- Virginia titles covered: Richmond Daily Dispatch (1880-84) and Richmond Dispatch (1884-86), Daily Times (Richmond, 1886), Richmond Planet, Virginia Star, Labor Herald, Central Presbyterian (all Richmond); Alexandria Gazette; People's Advocate (Alexandria and Washington); Staunton Spectator, Staunton Vindicator, Valley Virginian (Staunton); Clarke Courier (Berryville); Shenandoah Herald and Virginia Staats-Gazette; Stephens City Star (1881-83); Bristol News (1880-82); Peninsula Enterprise (Accomac, 1885-86); Clinch Valley News (1886).

**Lynchburg papers: what is not here**
- No Lynchburg paper of 1880-1886 is in either corpus. Per the project's own earlier report (`results/newspapers.md`), Chronicling America has no Lynchburg pages for these years; the Library of Virginia's Virginia Chronicle has the Tri-Weekly Virginian (September to December 1885) and the Lynchburg Daily Advance (1881-83).

**Two local items that do bear on the setting** [eye]
- **A real letter left for 74 years in the Buford post office.** Richmond Dispatch, 1884-07-16 p. 2 (VA `sn85038614/1884-07-16_ed-1`, credited to the *Lynchburg Virginian*), "Letters Long in Reaching Their Destination". Roland D. Buford of Liberty sent Charles M. Blackford of Lynchburg a letter, "stating that it had been lying in a box in the old post-office at his father's (Mr. Paschal Buford's) for many years". William G. Minor wrote it in October 1810 [OCR "1210"]: "The letter was written at Buford's Tavern, then kept by Mr. Roland Buford's grandfather, and described the country, and gave the observations of a young man seeing it for the first time." It was reprinted as far off as the Watertown Republican, Watertown, Wis., 1884-08-13 p. 6 (AS `1884-08-13_p6_sn85033295#4`). So nine months before the pamphlet, the *Lynchburg Virginian* itself ran a true story of an old paper lying forgotten in a box at Buford's.
- **A J. R. Coomes of Lynchburg existed as a public name.** Alexandria Gazette, 1884-02-02 p. 3 (AS `1884-02-02_p3_sn85025007#3`): "Officer J. R. Coomes, of Lynchburg, sold [a] pair of Houdan fowls to [a] gentleman of this city". This is a name match only. Another strand of this research puts the pamphlet's agent Coomes at about 15, so this may be a relative.

### Inferences
- The pamphlet did not become a story that other editors copied. Editors copied almost any treasure tale (see section 2), so if a copy or a notice had reached the exchanges as news, a reprint would be expected. The likeliest reading is that it stayed a local bookstall item.
- The Buford's Tavern letter shows how believable the pamphlet's device was to a Lynchburg reader in April 1885: a box, a tavern, an old paper, a delay of decades. Whether it gave the author the idea cannot be shown from this evidence.

### Gaps
- The Lynchburg Virginian, News and Advance of 1885-86 are the only papers where a trace is likely, and they are not held.
- Display advertisements are mostly missing from AS, so a paid advertisement outside Virginia could have been missed. In the Virginia pages advertisements are included.
- Machine reading errors can hide a name. The spelling-tolerant check lowers that risk but does not remove it.

## 2. How common were buried-treasure stories, what kinds, and in what tone?

### Takeaway
They were a steady filler, not a craze: roughly 180 different stories a year in this corpus, or by estimate one printing in every 9,000 articles, with no jump in 1885. Reports of digs and lost hoards were the largest kind, and editors told them deadpan or with a smile, almost never as believers.

### Cited Findings

**Counts by a strict filter (a hoard phrase plus digging, pirate or coin words)** [machine]

| Year | Articles | Passages | Clusters | Passages per million articles | Virginia-published titles: passages | per million |
|---|---|---|---|---|---|---|
| 1880 | 2,482,134 | 542 | 323 | 218 | 20 | 170 |
| 1881 | 2,547,382 | 465 | 314 | 183 | 14 | 111 |
| 1882 | 2,625,386 | 557 | 346 | 212 | 24 | 185 |
| 1883 | 2,890,685 | 642 | 368 | 222 | 21 | 203 |
| 1884 | 3,033,967 | 630 | 393 | 208 | 25 | 212 |
| 1885 | 3,251,975 | 789 | 462 | 243 | 21 | 162 |
| 1886 | 3,451,856 | 821 | 485 | 238 | 23 | 174 |
| All | 20,283,385 | 4,446 | 2,691 | 219 | 148 | 173 |

**Precision, from reading** [eye: random clusters, seed 1885]
- 1880-82: 66 clusters read, 25 real (38%). 1883: 40 read, 20 real (50%). 1884: 40 read, 23 real (58%). 1885: 40 read, 18 real (45%). 1886: 40 read, about 22 real (55%). Misses were surnames (Kidd, Lafitte), mining companies and figures of speech.
- Applied to the table, that is about 1,250 real clusters in seven years, or 60 to 65 per million articles. Each yearly sample is small, so its share is good to about 15 points either way.
- The unfiltered phrase count is far noisier: 5,810 passages, about 20% real in a sample. It should not be quoted as a count of stories.

**Kinds of story, about 108 real national items read** [eye]

| Kind | Share | Note |
|---|---|---|
| Hunts, digs in progress, lost hoards and their legends | about 32% | the largest class in every year but 1880-82 |
| Jokes, tales, fiction, folklore and essays about treasure seeking | about 22% | |
| Kidd and other pirate lore | about 18% | swollen by one 1880 story, "Kidd's ship" at Round Island on the Hudson |
| Reported finds | about 17% | mostly jars and kettles of coin |
| Misers' caches and hidden money of the dead | about 8% | |
| Swindles and prison secrets | about 3% | |

**Virginia pages: every hit read, not a sample** [eye]
- 148 passages in 129 clusters; 77 clusters real (60%), making **62 different stories in seven years**: reported finds 19 (3 of them abroad); hunts and lost-treasure legends 19 (6 with spirits, ghosts or witches); Kidd or Lafitte 7; misers' caches 6; fiction and tales 5; swindles 3; jokes or hoaxes 2; essay 1. That is about one treasure item in every 80 issues.

**Tone, 63 real national items of 1884-86** [eye]
- About 41 neutral (65%), 21 skeptical, mocking or amused (33%), 1 believing (2%).

**April 1885, the month of the pamphlet** [eye]
- Savannah Morning News, 1885-04-29 p. 4 (`1885-04-29_p4_sn82015137#20`): "About [a] dozen squads or companies are engaged at different places on the Atlantic and Gulf coasts digging or prospecting for Capt. Kidd's alleged buried treasure. The last diggings opened are at Warwick Neck, in Rhode Island, and the papers of that State are announcing that the fool killer will be likely to come along in a few days." The same dig: New-York Tribune, 1885-04-27 p. 1 (`…sn83030214#41`).
- Indianapolis Journal, 1885-04-12 p. 2 (`1885-04-12_p2_sn82015679#14`): an old German professor, Schaunberg, haunts the Coast Survey in Washington to organize a "Kidd salvage corps"; "Several enthusiasts are already interested in the scheme."

**How writers of the time summed up the genre** [eye]
- Fort Worth Daily Gazette, 1886-12-26 p. 3 (`1886-12-26_p3_sn86064205#2`): "The story is invariably the same. An old Mexican appears on the scene first, and is observed taking bearings of landmarks. Then comes the account of how years ago [a] party of Spaniards or Mexicans traveling through Texas with a vast sum of gold were forced, by this or that circumstance, to abandon it; how they buried it and marked the spot, hoping to return for it some day, but never did so; how the secret was revealed years afterward to somebody, and then—the digging commences. … THE GAZETTE confesses to skepticism as to the outcome. The man who digs the earth with plow and hoe … is far more likely, in the long run, to find wealth".
- Osceola Times, Osceola, Ark., 1883-05-26 p. 2 (`1883-05-26_p2_sn84022982#10`), "Lafitte's Gold": "Treasure seeking is a disease, the germs of which prevail to [a] greater or less degree in all".
- St. Johnsbury Caledonian, Vt., 1884-01-10 p. 2 (`1884-01-10_p2_sn84023253#31`): "When one enthusiast has exhausted his funds another will soon spring up to take his place."
- Gloucester County Democrat, Woodbury, N.J., 1884-04-17 p. 1 (`1884-04-17_p1_sn87068079#22`): "few subjects more fascinating to the human mind".
- Daily Kennebec Journal, Augusta, Me., 1880-10-01 p. 2 (`1880-10-01_p2_sn82014248#4`): "Any body must be a goat to believe these Kidd stories".

**Virginia examples** [eye]
- Daily Dispatch, Richmond, 1882-12-14 p. 4 (`1882-12-14_p4_sn84024738#2`), on Kidd: "Companies have from time to time been organized to dig for it … not one dollar of it has ever been dug up".
- Clarke Courier, Berryville, 1884-06-26 p. 3 (VA `sn85025371/1884-06-26_ed-1`): "The 'Treasure Trove' item, which we published last week as common report, turns out to be a hoax." Seen across the state line in Spirit of Jefferson, Charles Town, 1884-07-08 p. 1 (`1884-07-08_p1_sn84026788#39`).
- Alexandria Gazette, 1884-08-28 p. 2 (VA `sn85025007/1884-08-28_ed-1`): at Starrsville, Georgia, a stranger says "he had been directed to this place by a spirit to find seventeen and a half bushels of gold".
- Richmond Dispatch, 1885-06-28 p. 8 (`1885-06-28_p8_sn85038614#1`), "Seeking Hidden Treasure": James Crabtree of Michigan leaves home on the word of a dying friend who had been a pirate.
- Richmond Dispatch, 1885-02-20 p. 4 (`1885-02-20_p4_sn85038614#1`): a sailor's written confession explains a haunted house at Egremont, Mass. This was seven weeks before the pamphlet.
- The Stump farm find in Maryland, April-May 1886, ran in at least three Virginia papers. Alexandria Gazette, 1886-05-05 p. 4 (`1886-05-05_p4_sn85025007#4`): "looking through an old book he found a slip of paper which indicated the location of the hidden treasure". Valley Virginian, 1886-05-06 p. 2 (`1886-05-06_p2_sn84024707#13`): "a diagram showing the locality of the buried treasure. He dug it up and skipped." The Aegis & Intelligencer, Bel Air, Md., 1886-04-16 p. 2 (`1886-04-16_p2_sn83016107#44`) called it "A story with a very ancient flavor".

### Inferences
- A Lynchburg reader in 1885 would have known the type on sight. At the Virginia rate of one item in about 80 issues, a subscriber met one every year and a half in a weekly and about four a year in a daily, and these are floors.
- The default tone (told straight, with the reader left to smile) means the pamphlet's sober manner would not by itself have marked it as either true or false. A seasoned newspaper reader would probably have filed it with the Kidd stories.
- Real finds did get reported, about one item in six nationally and nearly one in three in Virginia. That kept the hope alive.

### Gaps
- The strict filter's recall was not measured properly. Of 40 stories confirmed by eye, 37 pass it, but most of those were found by related patterns. The counts are floors.
- "Tone" is one reader's judgment on 63 items.
- Virginia rates rest on 15 to 19 titles, with the Richmond and Alexandria dailies supplying most of the text.

## 3. How common were ciphers and cryptograms, and of what kind?

### Takeaway
Ciphers were familiar mainly as politics: the Tilden "cipher dispatches" of 1876-78 were still a party joke through 1886. Real secret writing (commercial, diplomatic, criminal) was a steady second, and Shakespeare ciphers a new third from late 1884.

### Cited Findings

**Counts of "cipher" or "cryptogram"** [machine]
- AS passages: 1880 1,544; 1881 727; 1882 730; 1883 1,025; 1884 1,201; 1885 1,223; 1886 977. Total 7,427, or 366 per million articles; 171 of them in Virginia-published titles.
- VA pages: 189 passages in 172 clusters.

**What they were about: 235 random clusters read** [eye: seed 1885]

| Sample | Tilden and the "cipher dispatches" | Other real secret writing | Donnelly | Verne's cipher novel | Reader puzzle | Joke | Not secret writing ("a mere cipher", zero, sums) |
|---|---|---|---|---|---|---|---|
| 1880-82 (75) | 36 | 8 | 0 | 0 | 0 | 2 | 29 |
| 1883 (40) | 5 | 14 | 0 | 0 | 1 | 0 | 20 |
| 1884 (40) | 15 | 8 | 0 | 0 | 0 | 0 | 17 |
| 1885 (40) | 3 | 15 | 6 | 3 | 0 | 0 | 13 |
| 1886 (40) | 6 | 8 | 5 | 0 | 0 | 0 | 21 |

- "Other real secret writing" was cable and commercial codes, embassy ciphers, lottery and railroad ciphers, Fenians, Louis Riel, and criminals' letters.

**The best general articles for readers** [eye]
- "What is a Cryptograph?", Princeton Union, Princeton, Minn., 1880-11-04 p. 7 (`1880-11-04_p7_sn83016758#1`).
- "Cipher Letters", Osceola Times, Ark., 1883-04-14 p. 2 (`1883-04-14_p2_sn84022982#21`), about a police expert; it says a cipher letter in the Charlie Ross kidnapping was sold for $500 [OCR].
- "Cryptography", Bolivar Bulletin, Tenn., March 1884 (see section 9).
- "Braddock's cypher key", an engraved copper plate said to have been found near Winchester, Va.: New-York Tribune, 1884-06-07 p. 5 (`1884-06-07_p5_sn83030214#24`). <!-- us-english: ok -->

**"The Gold-Bug" was in circulation, before and after** [eye]
- Savannah Morning News, 1883-03-01 p. 2 (`1883-03-01_p2_sn82015137#18`) retells how it won its prize.
- **Richmond Dispatch, 1884-09-07 p. 2 (VA `sn85038614/1884-09-07_ed-1`): "The Gold Bug and Other Tales by Edgar Allan Poe", John W. Lovell, price 10 cents, for sale by Randolph & English in Richmond.**
- National Tribune, Washington, the veterans' weekly, ran it as a serial on 9, 16 and 23 July 1885, p. 1, under the title "The Gold-Bug. The Cipher-Index to the Pirate's Treasure" (`1885-07-09_p1_sn82016187#15`, `1885-07-16_p1_sn82016187#20`, `1885-07-23_p1_sn82016187#4`).
- National Tribune, 1886-12-04 p. 1 (`1886-12-04_p1_sn82016187#5`), a memoir: a father hands his son a "cipher message found down town this morning" because the boy has read "The Gold Bug", and offers a silver dollar for the solution.
- Jules Verne's "Mathias Sandorf", whose plot turns on a cipher, was a serial in several papers from August 1885; the Savannah Morning News, 1885-08-19 p. 4 (`1885-08-19_p4_sn82015137#28`) set it beside "The Gold-Bug".

### Inferences
- "Cipher" in 1885 carried a whiff of fraud and party scandal as well as of romance. Readers also knew that ciphers get broken, because the Tilden telegrams had been broken in public by newspapermen.
- Anyone in Virginia with ten cents could own a story of a buried treasure found by solving a cipher, seven months before the pamphlet.

### Gaps
- Personal advertisements in cipher sit in display and classified columns that AS mostly omits, so their frequency cannot be judged.
- The samples are drawn per period, not in proportion to size. The table gives the mix in each period and should not be summed into one share.

## 4. Did any story join a treasure with a cipher, a coded map or a mysterious old paper?

### Takeaway
Yes. One legend matches the pamphlet's central device exactly (a paper giving the place of a treasure, written in cipher, which a man studies for years and cannot read), and it ran in Virginia in May 1884. Many more stories turn on a plain map, chart or letter handed on by a dying or departing man.

### Cited Findings

**The silver cave of Jasper, New York: "it was written in cipher"** [eye: all printings read]
- The legend: in the French and Indian War two Quaker brothers named Dickinson work a silver mine and hide the treasure in a cave. They send an old servant to Philadelphia with "a message for another brother there which would inform him as to the hiding place of the treasure in case anything should happen to the brothers who were working the mine." A French deserter murders all three, "but upon getting possession of the message found that it was written in cipher. He was unable to find a key that would solve the mystery, and haunted by his fruitless crime, he fled to France, taking the cipher with him. For years he studied it in vain, and finally died in a mad-house." Dreams, ghostly guards and a woman with a seeing glass follow. The news peg is that Philadelphians are trying to buy the land.
- Printings found:
  - The Sun, New York, 1883-12-23 p. 4 (`1883-12-23_p12_sn83030272#1`; the dataset numbers it 12, the Library of Congress 4)
  - Iowa County Democrat, Mineral Point, Wis., 1884-02-01 p. 4 (`1884-02-01_p4_sn86086852#13`), credited to the Toronto Mail, with the sub-head "WRITTEN IN CIPHER"
  - Wellington Enterprise, Wellington, Ohio, 1884-02-06 p. 2 (`1884-02-06_p2_sn84028271#16`)
  - Savannah Morning News, Ga., 1884-04-06 p. 2 (`1884-04-06_p2_sn82015137#2`), the clearest text and the one quoted above
  - Palatka Daily News, Fla., 1884-04-09 p. 3 (`1884-04-09_p3_sn89070049#15`)
  - **Clarke Courier, Berryville, Virginia, 1884-05-08 p. 4** (VA `sn85025371/1884-05-08_ed-1`), "A Cave Filled With Silver"
  - **Anderson Intelligencer, Anderson, S.C., 1885-03-12 p. 1** (`1885-03-12_p1_sn84026965#4` and `#10`), "A Ghost Story", dated Bath, N.Y., Feb. 16, 1885; four weeks before the pamphlet's first notice. Here the murderer "became insane and died in an asylum raving about the murder, the cipher and the treasure." It adds: "People formerly had unalloyed faith in the legend, but during late years the story has served only to amuse strangers, and the advent of persons into the valley who treat the story seriously … has greatly surprised the neighbors".

**How sure is "the only one"?** [eye]
- Three passes over all stored passages for 1880-1886: cipher words within 600 characters of a treasure phrase; cipher or hieroglyph anywhere in the same article; and a spelling-tolerant version. All output was read. The only other treasure with a true cipher is Poe's "Gold-Bug".
- Close cousins:
  - "A Queer Will", The Republican, Oakland, Md., 1884-02-09 p. 6 (`1884-02-09_p6_sn88065202#9`), and Russellville Democrat, Ark., 1886-02-04 p. 1 (`1886-02-04_p1_sn84023017#8`). A rich woman leaves her fortune to a name written in cipher letters. Notes send the heirs to "a certain page of a certain book", then to a key that mice have eaten. Two experts read the cipher as two different heirs.
  - Bridgeport, Conn.: a powder horn "covered with hieroglyphics", coins and parchment. Daily Los Angeles Herald, 1884-03-15 p. 5 (`1884-03-15_p5_sn85042459#4`).

**A book of 1884 repeats a tradition of treasure charts in cipher** [eye]
- Philip H. Smith, "Acadia. A Lost Chapter in American History", Pawling, N.Y., published by the author, 1884, p. 146 and note (LoC 01021745; BL 003422150), on the French driven out of Nova Scotia: "Numbers buried their coin, nearly always, if tradition may be believed, in stone crocks. They then prepared charts in cypher, pointing out the location of the hidden treasure." Frenchmen came back later "by means of charts, mineral rods, and forms of divination known only to the initiated". <!-- us-english: ok -->
- The same full-text search (87,866 books to 1890; treasure words within 500 characters of cipher, secret writing or hieroglyph) gave 390 hits [machine]; every hit with a cipher word was read. Before 1886 it adds only this, apart from Poe's "Gold-Bug" and works about it: T. C. Haliburton, "The Old Judge; or, Life in a Colony", 1849, p. 251 (BL 001909871), where a treasure seeker in Nova Scotia with a hazel wand, on the track of pirates' gold, says: "My observations are all entered in a cipher of my own invention, for fear of losing my book and disclosing my secret." Two English novels of 1888, too late to matter here, build their plots on one: Haggard's "Colonel Quaritch, V.C." (LoC 06045976), where the message is hidden in the first letters of every fifth word, and "The Golden Hawk" (BL 001712867).

**"The Lost Army Chest", September-October 1884: the closest match in narrative shape** [eye]
- Pascagoula Democrat-Star, Miss., 1884-09-12 p. 1 (`1884-09-12_p1_sn87065532#18` and `#39`); Carbon Advocate, Lehighton, Pa., 1884-10-11 p. 1 (`1884-10-11_p1_sn83032231#35`); The Clarion, Jackson, Miss., 1884-10-29 p. 1 (`1884-10-29_p1_sn83016925#27`).
- An unnamed narrator buys an unclaimed trunk, breaks open a locked tin box and finds love letters and a memorandum book. It holds an itemized inventory (greenbacks, gold, silver, total) signed by the men who took the chest, and a statement that it was "buried by us at [a] point two miles due northwest of Perry's, at foot of live oak tree, twenty paces south of Abram's stable, on Big Black." The partners die one by one. The last, "sole owner [of] buried chest", leaves it "to man finding", on condition that he build a monument to the dead sweetheart. The narrator lets the matter lie for more than a year. Then he digs. There is no cipher.

**The paper left with a trusted man, to be delivered years later** [eye]
- Joaquin Murieta's hoard, Pioche Weekly Record, Nev., 1883-04-21 p. 2 (`1883-04-21_p2_sn86091346#1`): Three-Fingered Jack "prepared a statement and map showing the amounts and locations of the buried treasure. This note was left with [a] pious old priest with instructions that it was to be delivered after a lapse of years to certain of Three-Fingered Jack's relatives in Mexico."
- Fernandina, Florida, St. Paul Daily Globe, 1886-05-13 p. 3 (`1886-05-13_p3_sn90059522#10`), "A Hoard of Gold": the last survivor of a pirate crew keeps the captain's chart for decades and in old age gives it to a friend who once did him a favor.
- Knowersville, N.Y., Evening Star, Washington, 1885-12-30 p. 5 (`1885-12-30_p5_sn83045462#74`): a farmer finds in a tree a dead robber's letter with "a rough diagram showing where the body and money can be found"; the letter gives the money to the finder. "The entire population … is now engaged in a search".
- The bookkeeper at South Shields with an old sailor's papers (the Trinidad treasure), The Sun, New York, 1885-02-01 p. 6 (`1885-02-01_p6_sn83030272#10`) and other papers that week.

**A local writer publishes the clue to a treasure near his own town, October 1885** [eye]
- Clarksville Weekly Chronicle, Tenn., 1885-10-10 p. 1 (`1885-10-10_p1_sn88061082#12`). An anonymous writer says he has from Paris a copy of an ancestor's manuscript. The Chevalier De Trouville buried an iron box of jewels "a mile northwest of the village, several hundred yards south of [a] small river … at the foot of [a] big beech tree". Whoever finds it "will be the possessor of millions". It cost the reader only the price of the newspaper.

**Old documents with bearings, in Virginia papers** [eye]
- San Blas letters, Richmond Dispatch, 1884-07-20 p. 4 (VA `sn85038614/1884-07-20_ed-1`): letters of 1753 and 1814 passed down in a family, with directions counted in paces.
- The Villagra treasure, Richmond Dispatch, 1885-09-12 p. 4 (`1885-09-12_p4_sn85038614#1`): silver and gold buried in 1681 "in a trench bearing west-southwest from a certain walled mound".

**More maps and charts** [eye]
- Fort Duquesne gold, Evening Star, 1881-04-05 p. 3 (`1881-04-05_p3_sn83045462#12`): a descendant of a survivor comes back "with a key to the spot"; the paper says "no doubt, imaginary treasure".
- Baldwin, Mo., Somerset Herald, Pa., 1885-09-16 p. 2 (`1885-09-16_p2_sn84026409#17`): a well-dressed stranger with plats digs up two crocks and leaves.
- Troy, N.Y., Springfield Globe-Republic, Ohio, 1885-08-09 p. 2 (`1885-08-09_p2_sn87076916#1`): "any number of men hereabouts … who possess charts and maps of locations said to contain millions of buried treasure".
- Lexington, Mo., Lexington Weekly Intelligencer, 1886-04-03 p. 4 (`1886-04-03_p4_sn87052143#9`): "A company appeared here last autumn from Kansas and other localities with maps from widows, whose deceased husbands are said to have been executed after hiding their treasure."
- Temple, Tex., Waco Daily Examiner, 1886-09-29 p. 2 (`1886-09-29_p2_sn84022109#2`); Butler, Mo., Butler Weekly Times, 1886-05-26 (`1886-05-26_pNone_sn89066489#3`); San Jose, St. Paul Daily Globe, 1886-11-22 p. 5 (`1886-11-22_p5_sn90059522#78`); Fort Ontario, Oswego, Evening Star, 1886-11-29 p. 6 (`1886-11-29_p6_sn83045462#16`).

**A forged treasure paper, and a hoax in a newspaper** [eye]
- France, Juniata Sentinel and Republican, Mifflintown, Pa., 1885-06-24 p. 1 (`1885-06-24_p1_sn86053634#1`): a paper said to show where an ancestor hid ten million francs [OCR]. Investors advanced money for a share. Experts found it "must have been drawn up within the last fifty years".
- Omaha Daily Bee, 1886-10-31 (`1886-10-31_pNone_sn99021999#38`): the paper had printed a found note with a diagram of a buried box, and police dug. The author was a 15-year-old schoolboy who took the idea "from some story paper".

### Inferences
- The pamphlet's plot is a new joining of parts that were each in print within the previous two years. The treasure paper in a cipher that defeats a man for years is in the Jasper legend, and "Acadia" treats cipher treasure charts as a tradition. The inventory, the box broken open late and the anonymous finder are in "The Lost Army Chest". The paper left with a trusted man for a set term is in the Murieta story.
- I found nothing that shows the pamphlet's author read any of these. They show what was thinkable and what readers would recognize.
- What I did not find anywhere is the pamphlet's selling idea: a real cipher text given to the buyer to solve, with the treasure as the reward.

### Gaps
- A cipher that the scan rendered as nonsense would be missed. The spelling-tolerant pass lowers but does not remove that risk.
- The Jasper legend's first source (perhaps a Corning or Elmira paper, December 1883) was not traced.

## 5. Were treasure secrets, shares or "buried gold" letters sold to the public?

### Takeaway
The selling of treasure in these years meant shares in salvage companies and letters from "prisoners", and the press treated both as swindles. No newspaper of 1880-1886 in the corpus advertises a pamphlet, book or map that gives the clue to a buried treasure. The nearest business match is a ten-cent New York pamphlet of 1859.

### Cited Findings

**Pamphlets and books** [eye]
- **"Digging for Capt. Kydd's Treasure! A Startling Narrative. By One of the Party."** New York: J. B. Conklin, 1859, 34 pages, price 10 cents, "Copyright secured" (LoC 70247958). An anonymous first-person account of a party guided by a paid spirit medium. It stops short on purpose: "The reader will no doubt ask, 'Well, is this all?—did you not dig again?—if not, why?'" The party will dig again as soon as it can lease the ground, said to hold two million dollars.
- **"Dungeon Rock; or, The Pirate's Cave, at Lynn"**, by Nannette Snow Emerson, was **reissued in 1885**, 100 pages (LoC 06037833): "Twenty-eight years have come and gone since this little book first went on its mission". No price in the text. An older one, Nathan Ames, "Pirates' Glen and Dungeon Rock", 1853, 82 pages (LoC 18016177).
- "Old Gypsy Madge's Fortune Teller", with "how to Unravel Secrets and Find Hidden Treasures", two books for 30 [OCR 80] cents: Mower County Transcript, Lansing, Minn., 1881-04-13 p. 2 (`1881-04-13_p2_sn85025431#25`).
- "Prospectors' Manual", with "an outline map and instruction how to get there", for the Similkameen gold mines: a Washington Territory paper, 1886-02-25 (`1886-02-25_pNone_sn96061108#4`). No price. It is the nearest thing to a sold guide for seekers.
- A title search of the LoC and BL book collections (books dated to 1890) gave 174 titles on treasure, ciphers or puzzles. None is a non-fiction treasure clue sold to the public in 1880-1886.

**Treasure companies and shares** [eye]
- **The Frigate Hussar Company, New York.** Ouachita Telegraph, Monroe, La., 1882-09-30 p. 2 (`1882-09-30_p2_sn85034336#13`): "Almost without exception these stories of vast sunken treasures are started and circulated by sharpers", and the only money raised from the Hussar "was what the subscribers themselves sunk in it." Daily Globe, St. Paul, 1883-04-15 p. 10 (`1883-04-15_p10_sn83025287#6`): 4,000 shares of $100 [OCR]. Savannah Morning News, 1886-01-18 p. 2 (`1886-01-18_p2_sn82015137#1`): a backer sues; "Shares were sold to various people with [a] view [to] recompense in the ultimate division of the treasure"; the defense is that "As it has not yet been recovered, there is nothing yet due."
- **A Kidd company, the very week of the pamphlet.** Savannah Morning News, 1885-04-15 p. 4 (`1885-04-15_p4_sn82015137#15`), on Schaunberg's plan: "it will only require a few thousand dollars to unearth it"; he is advised to consult "the members of the Hussar Company of New York, or to take inventor Keely, of Philadelphia, into his confidence."
- The Indianapolis Journal's version of the Schaunberg story (section 2) adds that a "Kidd salvage company" was formed in New York about twenty years before.
- Vigo Bay Treasure Company, Philadelphia: Shepherdstown Register, W. Va., 1884-09-12 p. 2 (`1884-09-12_p2_sn84026824#8`).
- Delaware Bay Treasure Company (the De Braak), capital thirty thousand dollars: Bridgeton Pioneer, N.J., 1886-04-01 p. 1 (`1886-04-01_p1_sn87068192#1`).
- Brandon, Vt.: a Spaniard's secret told to a Mr. June, and "There is now [a] stock company working the shaft": Burlington Weekly Free Press, 1883-11-23 p. 2 (`1883-11-23_p2_sn86072143#13`).
- Gran Quivira: Arizona Silver Belt, Globe, 1886-01-02 p. 1 (`1886-01-02_p1_sn84021913#1`).
- **Dungeon Rock, Lynn.** Edwin Marble's death in January 1880 was widely reported, e.g. Morning Journal and Courier, New Haven, 1880-01-21 p. 1 (`1880-01-21_p1_sn82015483#5`). He "depended upon the donations of visitors": Northern Pacific Farmer, Wadena, Minn., 1880-02-12 p. 3 (`1880-02-12_p3_sn90059028#10`). Also Richmond Dispatch, 1884-09-19 p. 1 (`1884-09-19_p1_sn85038614#28`). No paper mentions the pamphlets, a price or shares.
- **Oak Island.** The only items concern a place of that name on Long Island Sound. W. A. Kidd, a claimed descendant with "a map of the locality", came to Portland, Me., looking for members of an expedition of twenty years before: Portland Daily Press, 1885-07-16 p. 4 (`1885-07-16_p4_sn83016025#1`). Two weeks later he had left with his board unpaid and others' jewelry: 1885-07-29 p. 4 (`1885-07-29_p4_sn83016025#1`). The Nova Scotia site was not found.

**Prison and "buried gold" letters: dated American examples** [eye]
- **1881.** Russellville Democrat, Ark., 1881-06-30 p. 1 (`1881-06-30_p1_sn84023017#11`): a colonel of Don Carlos, in prison in Spain, writes to people in England that he buried a treasure there; "he will give the donor one-third of the treasure". The paper notes it is said to lie in several parts of England at once.
- **1882, California.** Sacramento Daily Record-Union, 1882-03-31 p. 2 (`1882-03-31_p2_sn82014381#6`): the "last will and testament of a political prisoner" who buried a fortune near Stockton, with "instructions as to the finding of the key or plan leading to the secret vault". The writer thinks it genuine. Daily Globe, St. Paul, 1882-12-13 p. 7 (`1882-12-13_p7_sn83025287#3`) exposes a Barcelona ring that works the same way.
- **1883, printed in Virginia.** Daily Dispatch, Richmond, 1883-12-27 p. 2 (`1883-12-27_p2_sn84024738#11`), "A Million Francs in [a] Buried Box": a contractor in Dubuque has a letter from Madrid about a fortune buried outside that city. "**A diagram of the burial place was sent with the letter.**" Reprinted in Iowa Plain Dealer, 1884-01-03 p. 1 (`1884-01-03_p1_sn83025167#12`).
- **1885.** Wood County Reporter, Grand Rapids, Wis., 1885-06-11 p. 1 (`1885-06-11_p1_sn85033078#22`), gives the text of a "Royal Havana Jail" letter: "I buried this money in a suburb of your city … If you will agree to procure this treasure when [I] send you the charts giving its location, I will present you with one-third of it for your trouble." The victim ends up with "accurate detailed maps of the ground"; the trick "has been worked with success on so many occasions that it is almost worn out."
- **1886.** Birmingham [Mich.], reported from Detroit: St. Paul Daily Globe, 1886-11-27 p. 1 (`1886-11-27_p1_sn90059522#41`); Richmond Dispatch, 1886-11-27 p. 3 (VA `sn85038614/1886-11-27_ed-1`), $360,000. Oxford, N.C.: Richmond Dispatch, 1886-12-10 p. 2 (`1886-12-10_p2_sn85038614#25`), $320,000, with others "received in Virginia and elsewhere". Mexico Weekly Ledger, Mo., 1886-12-02 p. 4 (`1886-12-02_p4_sn89067274#34`).
- **None includes a cipher.** Several include or promise a plan, diagram or chart.

**A similar swindle without the prison** [eye]
- New Orleans, September 1886: "Dr." George J. A. Adams was arrested by backers he had "defrauded out of money to search for hidden treasures". His story had three soldiers, a marked pecan tree and a copy of the bearings for each man; two died, and he came back 24 years later to find the trees cut down. Savannah Morning News, 1886-09-11 p. 1 (`1886-09-11_p1_sn82015137#2`), and more than ten other papers.

### Inferences
- Two known ways of making money from a treasure tale were shares and advance fees. Both needed one trusting victim for a large sum. The pamphlet took a small sum from many buyers and asked them for nothing more, which is closer to the 1859 Kydd pamphlet, the Dungeon Rock book, and the puzzle trade (section 7).
- Any reader wary of the Hussar shares or the Havana letters had grounds to be wary of a stranger's treasure paper. The pamphlet's stress on the publisher's own losses reads like an answer to that wariness.
- Printed treasure narratives sold for ten cents in 1859 and were still worth reissuing in 1885, so a market existed.

### Gaps
- Display advertisements are mostly missing from AS, so a treasure pamphlet advertised only in display type could have been missed outside Virginia.
- The 1859 pamphlet's sales, and the price of the 1885 Dungeon Rock book, are unknown from these sources.

## 6. What did pamphlets cost, and what did fifty cents buy?

### Takeaway
Pamphlets of 24 to 50 pages cost 10 to 25 cents. At fifty cents a buyer expected about 75 to 260 pages, a bound book, or specialist matter such as law or mining. The only pamphlet of about the Beale size priced at fifty cents is a California crank tract that the reviewer laughed at.

### Cited Findings

All items [eye]. AS ids are given as date, page, title number and article.

**About the size of the Beale pamphlet (24-50 pages)**

| Price | Item | Size | Source |
|---|---|---|---|
| 10¢ | "The House that Rum Built", illustrated temperance verse | 24 pages | The Monitor, Woodstown, N.J., 1884-02-22 p. 2 (`sn91064052#1`) |
| 10¢ | A sermon | 19 pages | Ottawa Free Trader, Ill., 1884-04-12 p. 1 (`sn84038582#39`) |
| 10¢ | An unnamed pamphlet in a printer's joke: the original "cost him" ten cents | 32 pages | Essex County Herald, Guildhall, Vt., 1885-01-16 p. 3 (`sn84023416#1`) |
| 10¢ | "Genius of Electricity", Rock Island railway, sold for stamps | 50 pages | The Argus, Rock Island, Ill., 1885-12-18 p. 1 (`sn92053944#3`) |
| 15¢ | Winthrop and Daniel, Washington Monument orations | 40 pages | Evening Star, Washington, 1885-03-03 p. 8 (`sn83045462#21`) |
| **25¢** | **"Cherokee Antiquities", local history, "limited number", sold by the newspaper that wrote it** | **"nearly twenty-five closely printed pages … neatly enclosed in a paper cover"** | **Indian Chieftain, Vinita, Indian Territory, 1884-07-31 p. 2 (`sn83025010#12`)** |
| 25¢ | "Prohibition in Kansas" | 30 pages | Barbour County Index, Kans., 1881-08-04 p. 3 (`sn82015080#26`) |
| 25¢ | Mrs. Packard on asylums | 35 pages | Idaho Semi-Weekly World, 1881-01-25 p. 3 (`sn84022135#20`) |
| 25¢ | A pamphlet on Dakota | 50 pages | Union County Courier, Elk Point, 1883-01-03 p. 3 (`sn84022137#10`) |
| **50¢** | **John Northrup's "Testament … of the Gods and Goddesses", mocked by the reviewer** | **34 pages** | **Salt Lake Herald, 1884-12-21 p. 6 (`sn85058130#8`)** |

**Other prices**
- 5 cents: the Danville "Committee of Forty" report on the 1883 riot, "nominal price of five cents each", Daily Dispatch, Richmond, 1883-11-29 p. 1 (`sn84024738#5`); a Masonic pamphlet on Morgan, Daily Dispatch, 1882-12-01 p. 2 (`sn84024738#7`).
- 10 cents in Richmond: "Virginia's Next Governor, General Fitzhugh Lee", Richmond Dispatch, 1885-09-19 p. 2 (`sn85038614#21`); "John Brown and Wm. Mahone", Daily Dispatch, 1880-03-31 p. 2 (`sn84024738#2`); Lovell's Library books, among them Poe's "Gold Bug" (section 3).
- 25 cents: John Jasper's sermon "The Sun Do Move", Daily Dispatch, Richmond, 1882-04-30 p. 2 (VA `sn84024738/1882-04-30_ed-1`); a 64-page fruit-growing pamphlet, Cambria Freeman, Ebensburg, Pa., 1885-01-30 p. 3 (`sn83032041#53`); the New York Tribune's "Cipher Dispatches" Extra of 1879 (LoC 08025676).
- A price joke that shows the scale: "in a broad, thin pamphlet for ten cents, or a thick pamphlet for twenty cents", Wheeling Sunday Register, 1884-02-10 p. 7 (`sn86092523#28`).

**What cost fifty cents**
- Judge Robert W. Hughes, "The American Dollar", 80 pages, Richmond: Richmond Dispatch, 1885-10-11 p. 4 (VA `sn85038614/1885-10-11_ed-1`).
- Philip Slaughter's memoir of Bishop Meade, 1885: "Price 50 cents. We have read this little pamphlet with much interest." Richmond Dispatch, 1885-05-27 p. 2 (VA `sn85038614/1885-05-27_ed-1`). This is the best Virginia case of a fifty-cent "little pamphlet"; its page count is not given.
- "A Talk with My Class", 77 pages in cloth: Richmond Dispatch, 1885-09-18 p. 2 (VA `sn85038614/1885-09-18_ed-1`).
- Kansas session laws, 76 pages: Western Kansas World, WaKeeney, 1886-03-20 p. 2 (`sn82015485#11`). A Gunnison County mining pamphlet: St. Charles Herald, Hahnville, La., 1884-02-02 p. 2 (`sn85034322#6`).
- A guide to the civil service examination, sold by postal card for fifty cents in stamps. The Postmaster General did not think its author "was giving any thing of value in return for the fifty cents" and dismissed him: Evening Star, 1886-01-07 p. 3 (`sn83045462#43`).
- **The week of the pamphlet's first notices**: "8,000 latest novels, paper covers, from 18c. to 25c. Regular price, 25c. and 50c." Richmond Dispatch, 1885-04-11 p. 1 (VA `sn85038614/1885-04-11_ed-1`).

### Inferences
- Per page, the Beale pamphlet at fifty cents (about two cents a page) cost twice as much as the 25-cent "Cherokee Antiquities" and about five times as much as the ten-cent, 24-page items. A buyer was paying for the secret, not for the paper.
- "Cherokee Antiquities" is the fairest yardstick: the same size, the same kind of local maker, a small run, and half the price.
- The ten-cent advertisements of 1886 reported by another strand brought the pamphlet down to the ordinary price of a 24-page item. That may have been a way to clear stock.
- Fifty cents was also a price at which people complained of getting nothing, as the civil service case shows.

### Gaps
- Prices come from notices and reading matter, since display advertisements are mostly absent from AS. The set is a collection of examples, not a random sample.
- Small figures are the weakest point of the machine text. Prices in the table were legible, but a few page counts may be misread.

## 7. How common were puzzles, and what prizes were offered?

### Takeaway
Puzzle columns turn up in about a third of the titles, though only a dozen or so papers ran them week after week, and prizes were small: a book, a subscription, a few dollars. The Fifteen Puzzle craze of 1880 and the "Golden Cross" of 1883 show that a puzzle could be sold with a large promised reward. Cryptograms set for readers were rare, and none was found in Virginia.

### Cited Findings

**Puzzle columns** [machine, precision from reading]
- 2,450 passages in 214 titles: 1880 282; 1881 249; 1882 236; 1883 316; 1884 397; 1885 527; 1886 443. A random sample of 40 clusters from 1880-82 had 31 real (78%).
- Most frequent: Indianapolis Journal (504 passages in 192 issues), Oxford Democrat, Paris, Me. (241), Vermont Watchman, Montpelier (223), National Tribune, Washington (148), Highland Weekly News, Hillsborough, Ohio (121), Sacramento Daily Record-Union (114).
- **Numbered-letter enigmas** appear in 673 passages in 32 titles. The puzzle gives strings of numbers, each number standing for a letter's place in a hidden phrase, with a clue to each word; the solver works back to the phrase.
- Virginia pages: 49 passages in 9 titles, 36 of them in the children's page of the Central Presbyterian, Richmond, mostly in 1880. "A Biblical Enigma": "8, 29, 6, 15, 9, 12, 13, a prince who stole the hearts of the men of Israel", 1880-03-03 p. 6 (`1880-03-03_p6_sn89053987#3`). Answers came from Lexington, Fredericksburg, Appomattox County and Danville. On 1880-05-12 p. 6 (`1880-05-12_p6_sn89053987#5`) a prize went to a boy of nine in Petersburg; there were "forty-five answers and all were correct".

**Cryptograms for readers to solve** [eye]
- Wide Awake magazine, January 1881, "a wonderful Cipher, 'a Flower Puzzle,' for the first and second correct reading of which two money prizes of $10 and $5 [OCR] are offered": Ellsworth American, Me., 1880-12-30 p. 2 (`1880-12-30_p2_sn84022374#11`).
- A reader's cryptogram with a book as prize, National Tribune, 1886-06-17 p. 6 (`1886-06-17_p6_sn82016187#47`); another with its key explained, headed as a "new kind of puzzle", 1886-10-14 p. 10 (`1886-10-14_p10_sn82016187#22`). One with no prize, Highland Weekly News, 1883-05-30 p. 1 (`1883-05-30_p1_sn85038158#27`).
- **No newspaper cryptogram contest with a cash prize was found in any paper of either corpus, and no cryptogram for readers at all in the Virginia pages.** The Western Sentinel, Winston, N.C., is in the corpus, but the 1884 contest known from another strand did not surface, which shows how much can be missed.

**The Fifteen Puzzle, 1880** [eye, unless marked]
- 707 passages in 1880, then under 50 a year [machine].
- The reward was hearsay. Donaldsonville Chief, La., 1880-04-24 p. 2 (`1880-04-24_p2_sn85034248#32`): "the $500 which the New York Herald offers for a formula of the solution". Montgomery County Sentinel, Rockville, Md., 1880-03-26 p. 3 (`1880-03-26_p3_sn83016209#7`): $500 [OCR]. Eureka Daily Sentinel, Nev., 1880-03-23 p. 1 (`1880-03-23_p1_sn84022044#11`): "we know nothing of an offer of $500 having been made". Sacramento Daily Record-Union, 1880-06-15 p. 3 (`1880-06-15_p3_sn82014381#39`): a farmer, W. H. Ellis, comes to town to claim it.
- A Paris prize of 10,000 francs: Daily Globe, St. Paul, 1880-01-04 p. 3 (`1880-01-04_p3_sn83025287#30`).

**Puzzles sold with a reward** [eye]
- **"The Golden Cross. Ten Thousand Dollar ($10,000) Prize Puzzle. The most beautiful, ingenious, fascinating puzzle ever invented … with the unprecedented plan of $10,000 reward for solutions. It is guaranteed to be solvable. By mail postpaid, 15c. Liberal discount to dealers."** Golden Cross Publishing Co., Park Row, New York. Orleans County Monitor, Barton, Vt., 1883-03-05 p. 3 (`1883-03-05_p3_sn84022871#43`); Daily Kennebec Journal, 1883-03-16 p. 4 (`1883-03-16_p4_sn82014248#73`); Morning Journal and Courier, New Haven, 1883-02-21 p. 2 (`1883-02-21_p2_sn82015483#19`). Not found in Virginia.
- The Mikado puzzle, a ring toy sold in the street in 1886, with a reported $1,000 for doing it with 27 rings: Pulaski Citizen, Tenn., 1886-06-03 p. 2 (`1886-06-03_p2_sn85033964#3`). The writer jokes that whoever does it "will be obliged to petition for a longer lease of life than ordinary mortals". The reward was safe: the number of moves doubles with each ring.
- "Magic Circle" prize puzzle for two cents in stamps, a drug firm's advertisement: Lambertville Record, N.J., 1886-06-02 p. 1 (`1886-06-02_p1_sn84026089#11`).

**Pay-to-enter prize questions** [eye]
- Rutledge's Monthly, Easton, Pa., ran a Bible question with "$20 in gold … Those who try for the prize must send 20 cents with their answer": Democratic Northwest, Napoleon, Ohio, 1881-11-24 p. 8 (`1881-11-24_p8_sn84028296#9`). At least 185 printings in 1880-82 [machine]. In Virginia: Staunton Spectator, 1881-12-27 p. 3 (VA `sn84024718/1881-12-27_ed-1`). A gold-watch version from another magazine: Valley Virginian, Staunton, 1884-02-07 p. 2 (`1884-02-07_p2_sn84024707#18`).
- New-York Tribune, 1886-12-19 p. 4 (`1886-12-19_p4_sn83030214#12`), an editorial on "word lotteries": "Prize word competitions have had [a] great run in London and probably will prove equally popular here."
- Shops gave prizes for guessing beans in a jar or seeds in a pumpkin, in Richmond, Staunton and Alexandria among other places, e.g. Daily Dispatch, 1882-01-21 p. 1.

**Secret alphabets for sale** [eye]
- "Johnson's Secret Alphabet, with Key to it (copyrighted)", 30 cents: Patron of Husbandry, Columbus, Miss., 1881-06-04 p. 4 (`1881-06-04_p4_sn86090537#25`).
- A mail-order packet for 24 cents with riddles, 100 puzzles and "a Secret Alphabet": Staunton Vindicator, 1886-10-01 p. 2 (VA `sn84024653/1886-10-01_ed-1`).

### Inferences
- The Golden Cross is the best match in kind for the pamphlet as a product: a printed puzzle, a cheap price, a huge sum held out to the solver. The Beale pamphlet asked more than three times the price and offered a hidden hoard in place of a cash prize.
- Many readers, including Virginia children, already knew the act of turning a list of numbers into letters. The idea of a number cipher needed little explaining.

### Gaps
- Story papers and magazines such as Golden Days, where puzzle culture was strongest, are not in the corpus.
- Who paid a Fifteen Puzzle reward, if anyone, is not shown.

## 8. Could American readers have known of Donnelly's Shakespeare cipher before 10 April 1885?

### Takeaway
Yes, by seven months, and in Virginia. The claim broke in September 1884, was in the Richmond Dispatch on the 12th, and peaked in the three weeks around the pamphlet's first notices.

### Cited Findings

All items [eye].
- **No earlier claim.** 1880-82 has only talk of the "Baconian theory" (e.g. National Republican, Washington, 1882-05-06 p. 5, `1882-05-06_p5_sn86053573#57`). In 1883 Donnelly is mentioned as arguing that Shakespeare did not write the plays (Daily Globe, St. Paul, 1883-02-26 p. 4, `1883-02-26_p4_sn83025287#9`). In March 1884 Minnesota papers say he is at work on the question, with no cipher (St. Paul Daily Globe, 1884-03-17 p. 5, `1884-03-17_p5_sn90059522#22`).
- **Earliest: Richmond Dispatch, 1884-09-12 p. 4** (`1884-09-12_p4_sn85038614#11`), from the Minneapolis Tribune. Donnelly "has at last, within the past three months, found the rule and solved the problem." And: "**The words of the hidden story hold a fixed and regular relation to the scenes and acts of the plays, to be determined by counting; hence the results are not matter of guess-work, but as demonstrable as a sum in arithmetic.**" The article argues that whole coherent sentences could not come out by chance "if there was not a cipher".
- Next: Dallas Daily Herald, 1884-09-13 p. 3 (`1884-09-13_p3_sn83025733#22`); The Clarion, Jackson, Miss., 1884-09-24 p. 1 (`1884-09-24_p1_sn83016925#23`); Savannah Morning News, 1884-09-28 p. 6 (`1884-09-28_p6_sn82015137#17`); Bad Lands Cow Boy, Dakota, 1884-10-02 p. 2 (`1884-10-02_p2_sn84024777#1`).
- Early doubt: Mineral Argus, Maiden, Mont., 1884-10-09 p. 2 (`1884-10-09_p2_sn84036227#17`): often proved "to the satisfaction of the writers—but it does not stay proved".
- **Peak, 19 March to 20 April 1885, about 30 passages.** Evening Critic, Washington, 1885-03-19 p. 1, "The Great Cryptogram" (`1885-03-19_p1_sn82014424#34`); Evening Star, Washington, 1885-04-07 p. 1, on his address of the night before (`1885-04-07_p1_sn83045462#22`); Indianapolis Journal, 3, 4, 5, 9, 11 and 12 April.
- **Indianapolis Journal, 1885-04-05 p. 10** (`1885-04-05_p10_sn82015679#16`): "The cipher is an arithmetical one… The cipher words are found first by accurately counting all the words [on] the page, then multiplying the number of the page by something on the page, and finding the words that correspond to that number. If, for instance, the page is number fifty and there are five italic words on the page, you multiply fifty by five, making 250; and the 250th word from the top of the page, or column, is the word you seek."
- Mockery by 1886: St. Paul Daily Globe finds a cipher in The Mikado, 1886-06-26 p. 8 (`1886-06-26_p8_sn90059522#1`).
- Counts [machine]: 1883 9 passages, 1884 27, 1885 113, 1886 108.

### Inferences
- In April 1885 "number the words of a famous text and the secret appears" was a live topic in the national papers. A Virginia reader could have met it seven months earlier.
- The likeness is one of method. The Beale key takes the first letters of numbered words, while Donnelly's rule picks whole words. I saw no text that links the two.

### Gaps
- No Virginia paper in the corpus carries the March-April 1885 wave; only the September 1884 article was found there.

## 9. Was the book cipher or dictionary cipher explained to ordinary readers?

### Takeaway
Yes, several times before April 1885: in small-town papers, in a popular household recipe book, in a popular detective novel and in printed trial evidence. Nothing found describes numbering the words of one text and using their first letters, which is the Beale method exactly.

### Cited Findings

**Before the pamphlet** [eye]
- **Bolivar Bulletin, Bolivar, Tenn., 1884-03-06 p. 4, "Cryptography"** (`1884-03-06_p4_sn85033306#4`); the same article in Iola Register, Kans., 1884-03-07 p. 1 (`1884-03-07_p1_sn83040340#8`) and Barbour County Index, Kans., 1884-03-07 p. 7 (`1884-03-07_p7_sn82015080#7`). "A figured cipher is one in which the letters of the alphabet are numbered, and these numbers compose the cryptogram… **Another plan consisted in choosing a certain book—a dictionary appears to have been the favorite—and by simple citation of the number of the page, of the column and of the line, sentences were constructed, the key to which was extremely difficult of discovery by one not in the secret. But as the number of different dictionaries was necessarily limited, the mystery could usually be solved by any one willing to devote time and patience to hunting up the particular one adopted. Various other books have been similarly used, such as spelling-books, and even the Bible.**"
- **The Sun, New York, 1881-07-17 p. 7** (`1881-07-17_p7_sn83030272#16`), a Russian revolutionary's memoir. The writers agree on a page of the New Testament or some other common book and write each letter as a fraction, the top figure giving the line and the bottom one the letter in that line. In the sample sentence one letter "is represented by four different fractions, and so every letter might be." This is a book cipher letter by letter, with several numbers for one letter, as in the Beale papers.
- New-York Tribune, 1881-09-04 p. 9 (`1881-09-04_p9_sn83030214#11`): astronomers send numbers through Worcester's dictionary, "the 18th word on page 131, which is crush".
- Indianapolis Journal, 1883-09-04 p. 4 (`1883-09-04_p4_sn82015679#30`): "the dictionary cipher, Webster's pocket dictionary".
- Highland Weekly News, Hillsborough, Ohio, 1884-06-18 p. 6 (`1884-06-18_p6_sn85038158#5`): each party has "a certain small dictionary", and sends the word a fixed number of pages before or after the real one.
- **The breaking of one, sold as a pamphlet.** New York Tribune Extra No. 44, "The Cipher Dispatches", January 1879, "Price twenty-five cents" (LoC 08025676). It explains the dictionary cipher and tells how a reporter "had meantime laboriously gone through forty or fifty dictionaries of all sorts and sizes" to find the key.

**After** [eye]
- Verne's "Mathias Sandorf" speaks of "ciphered dictionaries": St. Paul Daily Globe, 1885-08-02 p. 16 (`1885-08-02_p16_sn90059522#12`).
- Jasper Weekly Courier, Ind., 1886-10-15 p. 6 (`1886-10-15_p6_sn84023963#2`): a new State Department cipher "will involve a change from Webster to Worcester's dictionary".

**Virginia** [eye]
- No Virginia page explains a book cipher. The Donnelly article of September 1884 (section 8) is the nearest.

**Books held locally** [eye: passages read]
- F. D'Arros Planché, "Guess Me", New York, 1879, 340 pages (LoC unk82036803) has a chapter of "Cryptographs" for home amusement, with a passage of Hamlet in figures and signs and a key phrase: "It is imperative in such cases that the person to whom the communication is made should possess the key."
- Frank M. Reed's "The American Sphinx", New York, 1875, 78 pages, sold by mail for 25 cents, has a "Cryptograph Charade" (LoC 13002771).
- **Full-text search of the held books**: 87,866 LoC and BL books dated to 1890 (about 42 billion characters) were searched for a cipher word close to a book word and page, line or column words. 54 hits [machine]; all were looked at, and these are the genuine ones before 1886:
  - **A household manual.** "Mackenzie's Ten Thousand Receipts", Philadelphia: T. Ellwood Zell, 1867 (LoC 07023931), under "To send Messages in Cipher": "The correspondents select two copies of the same edition of a book, the word to be used is designated by figures referring to the page, line, and number of the word in the line". It says that such a message is free from the risk of being "decyphered". <!-- us-english: ok -->
  - **A detective novel.** Gaboriau, "Monsieur Lecoq", an English edition of 1880 (LoC 06044506): "The correspondents first agree upon some particular book; and both obtain a copy of the same edition… If the first word which he desires to write is the twentieth word printed on the page, he writes the number 20; then he begins to count one, two, three, until he finds the next word". Lecoq calls it "the double book cipher".
  - **A Civil War conspiracy trial.** "The Trials for Treason at Indianapolis", Cincinnati, 1865 (LoC 09032208). Two passages of testimony on the accused secret order's cipher: "We counted from the left, and used figures entirely to spell words", giving page, line and letter; and the book "might be DeHart's Military Law, the Bible, or a hymn book, it would not matter what, so that we understood what book was referred to." This is letter by letter, as in the Beale papers.
  - **Aaron Burr.** Safford, "The Life of Harman Blennerhassett", 1850 (LoC 16020786): "The Wilmington edition of Entick's Pocket Dictionary of 1800 served as the key" to Burr's letters to Wilkinson, by page and number of the word. Repeated in "The Blennerhassett Papers", 1861 and 1864 (LoC 04020141, 04018831).
  - **A stage satire.** Donn Piatt, "Life in the Lobby", Washington, 1875 (LoC 24018687): "These are in cypher, gentlemen, and to that cypher I hold here the key. It is an old dictionary, now out of print." <!-- us-english: ok -->
  - English novels: T. W. Speight, "Under Lock and Key", London, 1869 (BL 003459133, pp. 172-173), and Mortimer Collins, "A Fight with Fortune", London, 1876 (BL 000747625, p. 124).

### Inferences
- The author did not need a rare manual, and the buyers did not need the idea explained from nothing. The idea that a printed book can be a key, that the solver hunts through likely books, and that numbers can stand for letters or words was in print in cheap papers in the years just before 1885.
- The Tennessee article also gives the moral that a book cipher falls to anyone with "time and patience to hunting up the particular one adopted." That is the challenge the pamphlet sets its buyers.

### Gaps
- Phrases such as "every dictionary within reach" were searched and not found.
- Because AS cuts and misreads text, some explanations will have been missed. The count of book-cipher articles (72 passages in seven years, about 3.5 per million, not all real) is a machine figure and not a measure of frequency.

## 10. Was T. W. Speight's novel "Under Lock and Key" (1869) advertised, serialized or listed in US papers, 1880-1886?

### Takeaway
No mention was found in any year.

### Cited Findings
- Search for "Speight" near the title, the title in quotation marks, and the title near novel, story, serial, library, Seaside, author, chapter or cents: 249 passages in AS for 1880-86, checked with the filter "speight, novel, serial" [eye]. All are the everyday idiom (a prisoner "under lock and key") or an advertisement for a marriage guide to be "kept under lock and key".
- Virginia pages: 1 passage, the idiom [eye].

### Inferences
- If the novel shaped the pamphlet, it did so through a book or magazine copy and not through these newspapers.

### Gaps
- The novel itself is held locally in its first edition (BL 003459133); its cipher passage is cited in section 9.
- Cheap-library lists were usually printed as display advertisements in small type, which AS mostly omits. The Virginia pages include advertisements, but few such lists are legible.
