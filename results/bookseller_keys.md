Status: done (2026-12-06 01:10 EST). Phase 2 complete: all 154 approved texts fetched and verified (164,644,679 bytes) and scanned against thresholds frozen beforehand (commit 052ebe4). **No score reached any threshold**, so nothing went to acceptance-rule triage. Bands: B3 evidence against in the Reviews (tier C), too weak to decide elsewhere; B1 and B1 part 2 too weak to decide in every tier. Phase 1 (title list and manifest) is below; phase 2 is at the end.

# M8.32 phase 1: what Virginia booksellers advertised in 1816-22, and what to fetch

Workstream M8.32 (ledger H247, and H244 for the Nelson texts the project does not hold). Code: `beale/m832_bookseller_keys.py` (extraction, recall sample, title matching, IA lookups, manifest) and `beale/m832_titles.py` (the curated title list). Data: `data/derived/bookseller_keys/` (untracked). Manifest: `data/raw/bookseller_keys.planned_manifest.tsv` (tracked). Machine-readable results: `results/bookseller_keys.json`.

## Summary

- **Ads.** In the 2,898 Virginia newspaper issues the project holds for 1816-01 to 1822-04, the cue rule found **7,632 candidate ad units** (3,553 after grouping repeat insertions; 2,384 issues have at least one). About 75% of the units contain a book-trade ad (the rest are neighboring notices caught in the same OCR block). 896 units are from Richmond papers (Enquirer, Argus), 6,543 from Alexandria. **No Lynchburg paper is held for these years** (the *Lynchburg Press* is microfilm only; the *Virginian* starts in Aug. 1822).
- **Recall: 0.79** (57 of 72 book-trade ads found by reading a fresh 30-issue sample; Wilson 95% interval 0.68-0.87, optimistic because repeat insertions are not independent). Most misses lost their cue to OCR (bookseller names and "book" garbled). Ads with none of the wide-net words were not read, so this is recall relative to what a reader would flag.
- **Titles.** 136 distinct works identified by hand (106 high confidence, 26 medium, 4 low); 86 of them appear in Richmond ads.
  - 23 are already scanned (Gutenberg full scan, Evans/ECCO TCP, H097), plus Nelson's N1, N2, N4 (other editions), N5, N8, N9, N12, N15, N16.
  - 6 are Nelson's texts handled in tiers A/C; 2 are listed but not planned (Rees's *Cyclopaedia*, 41 vols; the *Analectic Magazine* run).
  - 74 resolved to an 1800-1822 printing on IA (tier B); 31 not resolved (not on IA, or a multi-volume set whose volumes the metadata cannot identify).
- **Manifest** (every item has an open `_djvu.txt` with exact size, md5 and sha1 from the metadata API; none flagged):

| Tier | What | Items | Bytes |
|---|---|---|---|
| A | Nelson's named texts not held: N3, N4 (6th ed. 1817), N10, N13 (4 vols), N14 (vols. 1-5) | 12 | 13,027,659 |
| B | Advertised titles, 74 works | 92 | 109,954,805 |
| C | *Edinburgh Review* nos. 51-74 (24 issues) and *Quarterly Review* nos. 28-55 (26 of 28 issues), 1816-22 | 50 | 41,662,215 |
| | **Total** | **154** | **164,644,679** |

  Not on IA: N17 *The American Star* (Richmond: Peter Cottom, 1817; advertised in the Enquirer 8 July 1817 and in Alexandria 1816-18) and *Quarterly Review* nos. 39-40 (vol. 20, 1818-19). Two dictionaries make up 35.3 MB of tier B (Johnson, 2 vols, 24.4 MB; Ainsworth 10.9 MB), and Hooper's *Medical Dictionary* another 5.2 MB; dropping all three would leave tier B at 69,510,897 bytes.

## 1. Where the ads come from

The issue texts are the M8.8 extraction (`data/derived/newspapers/text/`, from Chronicling America ALTO): pages are joined in sequence order, ALTO text blocks are separated by blank lines. Page sequence numbers come from the ALTO file names in `data/raw/newspapers/alto/`. In the window:

| Paper | Issues | Ad units | After grouping repeats |
|---|---|---|---|
| Alexandria Gazette & Daily Advertiser | 1,302 | 5,212 | 1,895 |
| Alexandria Gazette, Commercial and Political | 418 | 1,016 | 590 |
| Richmond Enquirer | 729 | 774 | 755 |
| The Alexandrian | 58 | 181 | 42 |
| The Alexandria Herald | 94 | 127 | 80 |
| Virginia Argus (Richmond) | 80 | 122 | 85 |
| Winchester Republican | 36 | 89 | 53 |
| Norfolk Gazette and Publick Ledger | 109 | 78 | 26 |
| Harpers-Ferry Free Press | 22 | 16 | 11 |
| Winchester Gazette | 37 | 10 | 10 |
| The Alexandria Gazette (1822) | 13 | 7 | 6 |
| **Total** | **2,898** | **7,632** | **3,553** |

The Enquirer's units barely group because it printed twice a week and its OCR differs more between insertions; its 755 "distinct" units overcount distinct ads.

## 2. Extraction method

Each ALTO block is tested with a cue rule (`is_ad`); a hit block is extended into up to three following blocks on the same page that carry two or more book words, and long blocks (whole OCR columns, over 350 words) are trimmed to the lines around the cues. `ads.jsonl` keeps, per unit: paper, issue, date, page sequence, block index, the cues that fired and the text.

**Cue rule v2** (`RULE_VERSION`): an ad if any of
- a book-trade phrase: book-store, bookseller, bookbinder, "new books", "just published", "new publications", "this day is published", "proposals for publishing/printing", "by subscription", "list of books", "circulating library", "title of a book" (copyright notices), "school books", "almanacs for 18..", "new edition", "periodical publication";
- a bookseller's name (Cottom, Mayo, Fitzwhylsonn, Pollard, Digges, Ward, Mead, Warrock, J. H. Nash, Robert Gray, John A. Stewart, Kennedy & Son, Davis & Force, Milligan) with at least one book word;
- "books", "almanacs", "stationer", "in the press" with two book words, or "just received" with three;
- four book words (vols., edition, octavo, boards, history of, life of, memoirs, poems, sermons, tales, novel, travels, review, magazine, "by the author of", ...) together with a sale word.

The brief's cue list ("books", "for sale", "just received", "bookstore", "Cottom", "Ward", "Digges", "Mead", "Lynchburg", "Richmond") is inside the rule; "Lynchburg" and "Richmond" alone are too common to count. Repeat insertions are grouped when the same paper, within 400 days, shares at least 15 words of four or more letters with Jaccard at least 0.40 or containment at least 0.70.

**How the rule was set.** Rule v1 (a strong cue plus three book words) was read against a development sample of 30 issues (seed 832): it caught about 19 of 46 book ads, missing short notices whose OCR column held too few book words. Rule v2 was written from that reading (it catches 42 of 46 there, not an estimate). The recall figure below comes from a second, fresh sample.

## 3. Recall (30 fresh issues, seed 833)

All 711 blocks of the 30 issues that contain any wide-net word (book, vol, volume, edition, published, author, novel, poem, history, bible, review, magazine, printed, printing, subscri-) were read, and every book-trade ad was judged by hand (judgments in `RECALL_833` in the code). Counted: bookseller stock lists, "just published" notices, proposals for books and magazines, almanacs, library lists, copyright notices. Not counted: stationery only, music, lottery tickets sold at a bookstore, newspaper prospectuses, news items about books.

| | |
|---|---|
| Book-trade ads found by reading | 72 |
| Caught by the rule | 57 |
| Missed | 15 |
| **Recall** | **0.79 (95% CI 0.68-0.87)** |
| Units the rule flagged in the sample | 80, of which 20 hold no book ad (precision 0.75 per unit) |

The 15 misses: Byron's *Don Juan* and Porter's *Fast of St. Magdalen* at Kennedy & Son (OCR "4* SON", "ii SON"), Stewart's almanacs and Burnet's *Reformation* ("book*", "beck' store"), a copyright notice ("title «l a book"), proposals for a songster, the *Analectic Magazine*, Burk's *History of Virginia* "now in the press", a D.C. law code, Bristed's *Resources of the British Empire*, Bowditch and Blunt, a pocket almanac, a reference-work prospectus, a Philadelphia almanac maker, a Richmond work "in the press". Most failed on garbled names, not on missing cue words. For the title list this matters less than the rate suggests: most titles recur across many insertions, so a title missed in one insertion is usually caught in another.

## 4. The title list

Titles were read by hand from the ads, because the OCR is too noisy for automatic title parsing (Enquirer OCR especially). Every identifiable title in the Richmond bookseller ads (Peter Cottom; Fred. A. Mayo; Wm. H. Fitzwhylsonn; Benjamin Warner; N. Pollard) was taken, plus the titles that recur in the Alexandria booksellers' ads (Kennedy & Son, Robert Gray, John A. Stewart) and any Virginia-printed or Virginia-authored work. Each title carries OCR-tolerant regexes; `titles` matches them against all units, so the counts below are insertions found by the regexes (a regex can also catch an unrelated mention; counts are a guide, not a census). Confidence: high = title and author clear in two or more distinct ads; medium = clear in one, or garbled but identifiable; low = identification uncertain.

Papers: RE Richmond Enquirer, VA Virginia Argus, AG Alexandria Gazette, AH Alexandria Herald, Ax The Alexandrian, HF Harpers-Ferry Free Press, WR/WG Winchester papers, NG Norfolk Gazette. Status: "held" with the corpus that scanned it; "tier A/C"; "B" with the planned IA item; "not resolved".

| Title | Author | Ads (insertions) | Papers | Conf. | Status |
|---|---|---|---|---|---|
| The Poet's Pilgrimage to Waterloo | Robert Southey | 21 (34) | AG,AH,RE,VA | high | B: `poetspilgrimage00soutgoog` |
| Ballad Romances, and Other Poems | Anna Maria Porter | 9 (20) | AG,VA | high | B: `balladromancesa00portgoog` |
| Valentine's Eve | Amelia Opie | 24 (97) | AG,AH,RE,VA | high | not resolved |
| Historical Sketches of the Late War between the United States and Grea | John Lewis Thomson | 5 (12) | VA | high | B: `historicalsketch00thom` |
| The Medical Companion | James Ewell | 36 (79) | AG,RE,VA | high | B: `b32887097` |
| Letters to Ladies | James Ewell | 1 (1) | RE | medium | B: `letterstoladiesd00ewel` |
| Personal Narrative of Travels to the Equinoctial Regions of the New Co | Alexander von Humboldt (tr. H. M. Willia | 19 (33) | AG,RE | high | B: `personalnarrat121822humb` |
| The Olive Branch, or Faults on Both Sides | Mathew Carey | 10 (15) | AH,RE,VA | high | B: `olivebranchorfau01care` |
| A Circumstantial Narrative of the Campaign in Russia | Eugene Labaume | 12 (66) | AG,AH,RE | high | B: `circumstantialna02laba` |
| A Visit to Paris in 1814; Paris Revisited in 1815 | John Scott | 17 (60) | AG,VA | high | B: `visittoparisin1801scot` |
| The Heroine, or Adventures of Cherubina | Eaton Stannard Barrett | 10 (13) | AG,RE | high | held: gutenberg_scan |
| The History of an Officer's Widow and Her Family | Barbara Hofland | 1 (1) | RE | medium | not resolved |
| Charlemagne, or the Church Delivered | Lucien Bonaparte | 23 (70) | AG,AH,RE | high | B: `charlemagneorch00bonagoog`, `charlemagneorch01bonagoog` |
| Clan-Albin, a National Tale | Christian Isobel Johnstone | 7 (11) | AG | medium | B: `clanalbinnationa01john`, `clanalbinnationa02john` +2 |
| The Missionary, a Poem | William Lisle Bowles | 5 (6) | AG,RE | high | B: `missionarypoe00bowl` |
| Discipline, a Novel | Mary Brunton | 1 (1) | RE | medium | held: gutenberg_scan |
| History of the United States (1607-1808) | David Ramsay | 2 (8) | AG,RE | high | not resolved |
| The History of Virginia (vol. 4, by Skelton Jones and Louis Hue Girard | John Burk, continued by Skelton Jones an | 5 (5) | AG,RE | high | B: `historyofvirgini01burk`, `historyofvirgini02burk` +2 |
| Arator; being a Series of Agricultural Essays | John Taylor of Caroline | 38 (127) | AG,AH,RE | high | B: `aratorbeingaser00taylgoog` |
| An Inquiry into the Principles and Policy of the Government of the Uni | John Taylor of Caroline | 46 (161) | AG,RE | high | B: `inquiryintopr00tayl` |
| Reports of Cases in the Supreme Court of Appeals of Virginia, vols. 1- | William Munford | 29 (45) | AG,HF,RE,VA | high | not resolved |
| A General Index to the Virginia Law Authorities | William Munford | 33 (38) | RE | high | not resolved |
| The Pastor's Fire-side | Jane Porter | 3 (3) | AG,RE | medium | held: gutenberg_scan |
| The American Star (songster, 2nd edition) | comp. anon.; Richmond: Peter Cottom | 11 (73) | AG,AH,RE | medium | tier A |
| The Journal and Ordinances of the Virginia Convention of 1776 (reprint | Virginia Convention | 1 (1) | RE | high | not resolved |
| France | Lady Morgan (Sydney Owenson) | 39 (72) | AG,HF,RE | high | B: `france00morg` |
| Letters from the South | James Kirke Paulding | 9 (13) | AG,RE | high | B: `lettersfromsouth01paul`, `lettersfromsouth02paul` |
| Speeches (of Charles Phillips) | Charles Phillips | 41 (179) | AG,RE | high | B: `speechesofcharle01phil` |
| Recollections of Curran and Some of His Contemporaries | Charles Phillips | 10 (121) | AG,RE | high | B: `recollectionsofc00phil_0` |
| Memoirs of Sir Joshua Reynolds | James Northcote | 3 (3) | RE | high | B: `memoirsofsirjosh00nort` |
| The Life of Petrarch | Susannah Dobson | 5 (6) | AG,HF,RE | medium | B: `lifeofpetrarchco00dobs` |
| A View of the Cultivation of Fruit Trees | William Coxe | 3 (3) | RE | high | B: `viewofcultivatio00coxe` |
| A New Medical Dictionary | Robert Hooper | 10 (10) | AG,RE | medium | B: `newmedicaldictio00hooprich` |
| An Authentic Narrative of the Loss of the American Brig Commerce | James Riley | 10 (14) | AG,HF,RE | high | B: `authenticnarrati00rile` |
| Reports of Cases Argued and Adjudged in the Supreme Court of the Unite | Henry Wheaton | 3 (3) | RE | high | not resolved |
| Astronomy, Explained upon Sir Isaac Newton's Principles (ed. Brewster) | James Ferguson | 3 (6) | HF,RE | medium | held: gutenberg_scan |
| Keep Cool, a Novel | John Neal | 8 (8) | AG,RE | high | not resolved |
| The Good Grandmother and Her Offspring | Barbara Hofland | 3 (3) | RE | medium | not resolved |
| The White Cottage, a Tale | anon. | 1 (1) | RE | medium | B: `dli.bengal.10689.17122` |
| Outline of the Revolution in Spanish America, by a South American | Manuel Palacio Fajardo | 2 (3) | AG,RE | high | B: `outlineofrevolut00pala` |
| Memoirs of the Society of Virginia for Promoting Agriculture | Society of Virginia for Promoting Agricu | 2 (2) | RE | medium | not resolved |
| A View of Ancient Geography and History | Robert Mayo | 19 (21) | AG,HF,RE | medium | B: `viewofancientgeo00mayo` |
| The Rhyming Spelling Book / Rhyming Primer | Robert Mayo | 14 (14) | RE | high | not resolved |
| The American Gardener (with A Treatise on Gardening, by a Citizen of V | John Gardiner and David Hepburn | 77 (102) | AG,Ax,RE | high | not resolved |
| Description of the Character, Manners and Customs of the People of Ind | J. A. Dubois | 8 (9) | AG,RE | high | B: `descriptionofcha01dubo`, `descriptionofcha02dubo` |
| Travels in Canada and the United States in 1816 and 1817 | Francis Hall | 2 (2) | RE | high | B: `travelsincanadau00hall` |
| Journal of a Visit to South Africa in 1815 and 1816 | Christian Ignatius Latrobe | 5 (81) | AG | high | B: `journalofvisitto01latr` |
| The Fast of St. Magdalen, a Romance | Anna Maria Porter | 9 (38) | AG,RE | high | not resolved |
| Notes on the War in the South, with Biographical Sketches | Nathaniel Herbert Claiborne | 1 (1) | RE | high | B: `notesonwarinsout00clai` |
| A Practical Treatise on the Criminal Law | Joseph Chitty | 6 (6) | HF,RE | high | B: `apracticaltreat01chitgoog`, `apracticaltreat02petegoog` +1 |
| The Gentleman's New Pocket Farrier | Richard Mason | 4 (5) | RE | high | not resolved |
| The Richmond and Alexandria Builder's Price Book | anon. | 1 (1) | RE | medium | not resolved |
| The Revised Code of the Laws of Virginia (1819) | Commonwealth of Virginia | 18 (23) | AG,RE | high | B: `the-revised-code-of-the-laws-of-virginia-1819` |
| Reports of Cases Decided in the Court of Appeals of Virginia (1820-21) | Francis Walker Gilmer | 1 (1) | RE | medium | B: `reportscasesdec17appegoog` |
| Reports of Cases Argued and Determined in the Court of Appeals of Virg | Bushrod Washington | 3 (3) | AG,RE | medium | not resolved |
| The Cyclopaedia (American edition) | Abraham Rees | 4 (5) | AG,HF,RE | high | skip |
| Speech on the Usury Laws, and Essays | George Hay | 1 (1) | RE | low | not resolved |
| Travels in the United States of America / Geographical works | John Melish | 5 (16) | AG,VA | medium | B: `travelsthroughun00meli` |
| The Second Journal of the Stated Preacher to the Hospital and Almshous | Ezra Stiles Ely | 2 (2) | RE | low | B: `secondjournalst00elygoog` |
| Letters Written on Board His Majesty's Ship the Northumberland | William Warden | 11 (12) | AG,RE,VA | high | B: `letterswrittenon02ward` |
| Letters of Advice to His Grandchildren | Sir Matthew Hale | 3 (3) | RE | medium | B: `letterofadviceto00hale` |
| An Essay on Average | Robert Stevens | 1 (1) | RE | medium | B: `anessayonaverag00stevgoog` |
| The Modern Practice of Physic | Robert Thomas | 9 (16) | AG,RE | high | B: `b32886482` |
| Journal of a Voyage up the River Missouri | Henry Marie Brackenridge | 12 (27) | AG,HF | high | held: gutenberg_scan |
| The Western Gazetteer, or Emigrant's Directory | Samuel R. Brown | 17 (19) | AG | high | B: `westerngazetteer00inbrow` |
| Natural and Statistical View, or Picture of Cincinnati and the Miami C | Daniel Drake | 34 (54) | AG | high | B: `naturalstatistic00drak` |
| Notes on a Journey in America; Letters from Illinois | Morris Birkbeck | 20 (60) | AG | high | B: `notesonjourneyin0000birk` |
| The History of the Reformation, being an abridgment of Burnet's Histor | Gilbert Burnet (abridged) | 110 (168) | AG | high | B: `historyreformat11burngoog` |
| A View of Religions / Dictionary of All Religions | Hannah Adams | 10 (23) | AG | high | B: `dictionaryofallr00adam` |
| The American Register | Robert Walsh (ed.) | 31 (38) | AG | high | B: `americanregiste00unkngoog` |
| An Appeal from the Judgments of Great Britain respecting the United St | Robert Walsh | 10 (104) | AG | high | B: `appealfromjudgme00walsuoft` |
| Reports of Cases in the Court of King's Bench | George Maule and William Selwyn | 23 (46) | AG,Ax,HF | high | not resolved |
| Reflections on Prayer | Hannah More | 32 (46) | AG | high | not resolved |
| Moral Sketches of Prevailing Opinions and Manners | Hannah More | 24 (35) | AG | high | B: `moralsketchesofp00more` |
| Sketch of the Military and Political Power of Russia | Sir Robert Wilson | 35 (139) | AG,RE | high | B: `sketchofmilitary00wils_0` |
| The Remains / Memoirs of Henry Kirke White | Robert Southey (ed.) | 30 (70) | AG,AH | high | B: `remainsofhenryki12whit` |
| Comic Dramas | Maria Edgeworth | 45 (99) | AG | high | B: `comicdramasinthr00edgerich` |
| The Parent's Assistant | Maria Edgeworth | 32 (67) | AG | high | held: gutenberg_scan |
| The Life of Our Lord and Saviour Jesus Christ and His Apostles | John Wright? (Wright's Life of Christ) | 21 (88) | AG | medium | held: period_corpora/evans | <!-- us-english: ok (book title) -->
| A Catechism of Political Economy | Jean-Baptiste Say | 25 (102) | AG,VA | high | B: `catechismofpolit00sayj` |
| The Ruins, or a Survey of the Revolutions of Empires | C.-F. Volney | 23 (116) | AG,RE | high | held: gutenberg_scan |
| New Tales | Amelia Opie | 18 (62) | AG,AH | high | B: `newtales03opiegoog`, `newtales04opiegoog` +1 |
| Village Sermons | George Burder | 27 (71) | AG,AH | high | not resolved |
| A Dictionary of the English Language | Samuel Johnson | 18 (100) | AG | high | B: `dictionaryofengl18191john`, `dictionaryofengl18192john` |
| Letters from Paris / Narrative of the Events in France | Helen Maria Williams | 26 (29) | AG,AH,NG,RE | medium | B: `narrativeofevent00willrich` |
| Memoirs of William Sampson | William Sampson | 11 (17) | AG | high | B: `memoirsofwilliam00samp_1` |
| The Analectic Magazine | periodical (Philadelphia: M. Thomas) | 19 (71) | AG,Ax,RE | high | skip |
| Zion's Pilgrim | Robert Hawker | 23 (96) | AG,AH | high | not resolved |
| The American Coast Pilot | Edmund M. Blunt | 35 (153) | AG,HF,RE | high | B: `americancoastpi00blungoog` |
| The New American Practical Navigator | Nathaniel Bowditch | 24 (91) | AG,Ax | high | B: `newamericanprac00bowdgoog` |
| Solitude Sweetened | James Meikle | 31 (41) | AG | high | B: `solitudesweete00meik` |
| Memoirs of Mrs. Mary Cooper | Adam Clarke (ed.) | 17 (25) | AG | high | B: `memoirsoflatemr00coop` |
| Patience and Perseverance, a Novel | anon. | 16 (17) | AG | medium | not resolved |
| A Short but Comprehensive System of the Geography of the World | Nathaniel Dwight | 30 (106) | AG,AH | high | B: `ashortbutcompre00dwiggoog` |
| A Critical Pronouncing Dictionary | John Walker | 26 (201) | AG,HF,RE | high | B: `criticalpronounc00inwalk` |
| Poems from the Danish | Andreas Andersen Feldborg (tr.) | 14 (15) | AG | medium | B: `poemsfromdanish00feld` |
| Reports of Cases Argued and Adjudged in the Supreme Court of the Unite | William Cranch | 31 (42) | AG,Ax | high | not resolved |
| Account of a Voyage of Discovery to the West Coast of Corea and the Gr | Basil Hall | 24 (137) | AG | high | held: gutenberg_scan |
| Thesaurus Linguae Latinae (Latin dictionary) | Robert Ainsworth | 3 (5) | AG | high | B: `abridgmentofains00ainsrich` |
| Engravings of the Bones, Muscles and Joints; of the Arteries | John and Charles Bell | 19 (44) | AG | high | B: `engravingsofbone01bell`, `engravingsofbone02bell` |
| History of the Rise, Progress and Termination of the American Revoluti | Mercy Otis Warren | 17 (75) | AG,HF | medium | B: `historyofrisepro01warr`, `historyofrisepro03warrrich` |
| Tales of the Hall | George Crabbe | 12 (84) | AG | high | held: gutenberg_scan |
| A Journey through Persia | James Morier | 18 (39) | AG,VA | high | held: gutenberg_scan |
| The History of Ancient Greece | John Gillies | 11 (39) | AG,HF,RE | high | not resolved |
| The Builder's Assistant | John Haviland | 9 (11) | AG | high | not resolved |
| Tales of the Priory | Barbara Hofland | 7 (8) | AG | high | not resolved |
| The American Dispensatory | John Redman Coxe | 8 (9) | AG,RE | high | B: `2547021R.nlm.nih.gov` |
| Memoirs of the War of the French in Spain | Albert Jean Michel de Rocca | 16 (80) | AG,AH,RE | high | B: `memoirsofwaroffr00rocc` |
| Sermons, Chiefly on Particular Occasions | Archibald Alison | 18 (54) | AG,AH,RE,VA | high | B: `sermonschieflyon01alis`, `sermonschieflyon02alis` |
| Elements of Criticism | Henry Home, Lord Kames | 5 (5) | HF,RE | high | held: period_corpora/ecco |
| The Naval Temple | anon. (Boston: Barber Badger) | 7 (7) | RE | high | not resolved |
| Travels at Home, and Voyages by the Fire-side | Priscilla Wakefield? (anon.) | 36 (169) | AG,RE | high | B: `travelsathomean06lloygoog` |
| Letters to a Young Lady | John Bennett | 38 (130) | AG | high | held: period_corpora/evans |
| The Accidents of Human Life | Newton Bosworth | 24 (91) | AG | high | B: `2544002R.nlm.nih.gov` |
| Bookkeeping (Shey's) | Shey | 23 (83) | AG | low | not resolved |
| Placide, a Spanish Tale | Mme de Genlis (tr. A. Jamieson) | 13 (21) | AG | high | B: `placideaspanish00genlgoog`, `placideaspanish01genlgoog` |
| The Brownie of Bodsbeck | James Hogg | 17 (107) | AG | high | held: gutenberg_scan |
| Female Scripture Biography | Francis Augustus Cox | 8 (62) | AG,RE | high | held: gutenberg_scan |
| Discourses on the Christian Revelation | Thomas Chalmers | 3 (14) | AG,RE | high | B: `seriesofdiscours00chalrich` |
| Mandeville, a Tale of the Seventeenth Century | William Godwin | 2 (3) | AG | medium | not resolved |
| Rosabella, or a Mother's Marriage | Catherine Cuthbertson | 14 (42) | AG | high | not resolved |
| Biography of the Signers to the Declaration of Independence | John Sanderson (publ. Joseph M. Sanderso | 14 (243) | AG | high | B: `bioofthesignersd01sandrich` |
| Code of Laws for the District of Columbia | William Cranch (prepared by) | 2 (2) | AG,WR | medium | not resolved |
| Don Juan | Lord Byron | 28 (39) | AG,RE | high | held: gutenberg_scan |
| Tales of My Landlord (series 1-3) | Walter Scott | 43 (222) | AG,AH,RE | high | held: gutenberg_scan |
| Kenilworth | Walter Scott | 54 (63) | AG | high | held: gutenberg_scan |
| The Monastery | Walter Scott | 18 (43) | AG | high | held: gutenberg_scan |
| Lalla Rookh | Thomas Moore | 1 (1) | HF | high | held: gutenberg_scan |
| Biographia Literaria | S. T. Coleridge | 18 (18) | AG | high | held: gutenberg_scan |
| The Age of Reason | Thomas Paine | 1 (1) | RE | high | held: gutenberg_scan |
| The Old Bachelor | William Wirt | 3 (20) | AG,RE | high | tier A |
| Sketches of the Life and Character of Patrick Henry | William Wirt | 25 (54) | AG,HF,RE | high | held: period_corpora/h097_ia |
| History of the Wars of the French Revolution | Edward Baines | 10 (21) | AG,Ax,RE | high | tier A |
| The American Journal of Science (Silliman's) | ed. Benjamin Silliman | 1 (24) | AG | low | tier A |
| The Edinburgh Review | periodical | 22 (41) | AG,HF,VA,WR | high | tier C |
| The Quarterly Review | periodical | 27 (49) | AG,Ax,RE,WR | high | tier C |

Findings worth noting for the coordinator:
- **Nelson's titles are attested in the ads.** *The American Star* (2nd ed.) "just published" by Peter Cottom, Richmond Enquirer, 8 July 1817 (and in an Alexandria list 1816-18, alongside "Lewis and Clark's travels to the Pacific"); Baines's *History of the Wars of the French Revolution* ("with plates, maps &c. 4 vols.") at Cottom's, Enquirer, Nov. 1819; *The British Spy* and *The Old Bachelor* ("in 2 vols.") in a Richmond list of March 1819; Wirt's *Patrick Henry* in 25 ads; the *Edinburgh* and *Quarterly Review* in 22 and 27 ads. The "Journal of Sciences and Arts" in an Alexandria list of March 1819 may be the London *Quarterly Journal of Science and the Arts*, not Silliman's.
- **Ward & Digges** appear as Lynchburg agents for Cottom's Richmond publications (Enquirer, Oct. 1820: "also by Richard Cottom, Petersburg, Ward & Digges, Lynchburg, C. Hall, Norfolk", for Mason's *Pocket Farrier* and the *Builder's Price Book*), so Nelson's cue names are confirmed as the Lynchburg trade.
- **Virginia printings among the planned texts:** Taylor's *Inquiry* (Fredericksburg 1814), Burk's *History of Virginia* (Petersburg 1804-16), Carey's *Olive Branch* (Winchester 1817), Phillips's *Speeches* (Alexandria 1820), Sampson's *Memoirs* (Leesburg 1817), Claiborne's *Notes on the War in the South* (Richmond 1819), Gilmer's *Reports* (Richmond 1821), the *Revised Code* (Richmond 1819). Not found on IA: Mayo's *Rhyming Spelling Book* (Richmond 1820), Mason's *Pocket Farrier* (Richmond 1820), the *Builder's Price Book*, the 1816 reprint of the 1776 Convention journal, the Society of Virginia for Promoting Agriculture's *Memoirs* (1818), Munford's *Reports* and *General Index*.

## 5. Already scanned (dropped from the manifest)

| Work | Where it was scanned |
|---|---|
| Nelson N1: inaugural and annual messages, Jefferson to Monroe | Gutenberg PG 10893, 10895, 10919 (gutenberg_scan) |
| Nelson N2: Jefferson's 1822 Rector's report | Cabell 1856, `h097/ia/earlyhistoryofun00cabe` (H097); M8.31 |
| Nelson N4, other editions: *Letters of the British Spy* 1805, 1813 | `h097/ia/lettersbritishs04wirtgoog`, `lettersbritishs00wirtgoog` (H097) |
| Nelson N5: Wirt, *Patrick Henry* (also advertised, 25 ads) | `h097/ia/` three copies (H097); DocSouth `southlit-wirt-wirt` |
| Nelson N8, N9: Scott, *Lady of the Lake*, *Ivanhoe* | PG 3011, 28287; PG 82 |
| Nelson N12: Lewis and Clark | PG 16565, 8419 |
| Nelson N15: Paine (also advertised) | PG 3743, 147 and the Writings; Evans N20900 |
| Nelson N16: Milton, *Paradise Lost* | PG 20, 26 |
| Scott, *Tales of My Landlord*, *Kenilworth*, *The Monastery* | PG 6939, 6941, 6944 et al.; 1606, 42349, 42404; 6406 |
| Byron, *Don Juan*; Moore, *Lalla Rookh*; Coleridge, *Biographia Literaria* | PG 21700; 76794; 6081 |
| Jane Porter, *The Pastor's Fire-side* | PG 46570, 46610, 46697 |
| Barrett, *The Heroine*; Brunton, *Discipline*; Hogg, *Brownie of Bodsbeck* | PG 43065; 38510; 40955, 41796 |
| Crabbe, *Tales of the Hall* | PG 59204 (Poems, vol. 3) |
| Volney, *The Ruins* | PG 1397 |
| Edgeworth, *The Parent's Assistant* | PG 3655, 36132; ECCO K017275 |
| Cox, *Female Scripture Biography* | PG 9782, 9783 |
| Ferguson, *Astronomy* | PG 60619 |
| Brackenridge, *Voyage up the Missouri*; Basil Hall, *Voyage to Loo-Choo*; Morier, *Journey through Persia* | PG 76209; 29051; 51819 |
| Kames, *Elements of Criticism* | ECCO K035616 |
| Bennett, *Letters to a Young Lady* | Evans N17885 |
| Paul Wright, *Life of Christ* | Evans N22644 |

Partly held, kept in tier B: Humboldt's *Personal Narrative* (the Ross translation is PG 6322, 7014, 7254; the Williams translation sold in 1816 is not held), Kirke White (poems held as PG 7149; Southey's *Remains* not). Bowles's *Missionary* may be inside PG 32145 (Poetical Works, vol. 2); not checked, so kept.

## 6. Tier A: Nelson's named texts (12 items, 13,027,659 bytes)

| N | Planned copy | Edition | Bytes |
|---|---|---|---|
| N3 | `twoprincipalargu00wirt` | Wirt, *Two Principal Arguments ... Trial of Aaron Burr*, Richmond: S. Pleasants 1808 (Nelson's) | 401,500 |
| N4 | `lettersofbritish01will` | *Letters of the British Spy*, Baltimore: F. Lucas 1817 (Nelson's 6th ed.) | 246,457 |
| N10 | `oldbachelor00enqugoog` | *The Old Bachelor*, Richmond: Enquirer Press 1814 (Nelson's); alternate `oldbachelor00carrgoog` | 631,975 |
| N13 | `historyofwarsoff01bain`-`04bain` | Baines, Philadelphia: M'Carty & Davis 1819, 4 vols. (Nelson's Leeds 1815 is not on IA; London 1817-18 copies exist) | 7,585,806 |
| N14 | `mobot31753002151824`, `...1832`, `...1840`, `...1857`, `sim_american-journal-of-science_1822_5` | *American Journal of Science* vols. 1-5 (1818-22); vol. 1 holds Atwater's prairies article; BHL scans hosted on IA, vol. 5 from Serials in Microfilm (BHL's vol. 5 has no text layer) | 4,161,921 |
| N17 | none | *The American Star*: not on IA | - |
| N18 | tier C | | |

## 7. Tier B (92 items, 109,954,805 bytes) and tier C (50 items, 41,662,215 bytes)

Tier B choices: the 1800-1822 printing on IA, a US printing where one exists, the Virginia printing where there is one, otherwise the London printing; candidates and scores in `data/derived/bookseller_keys/tier_b_candidates.json`. Multi-volume sets are complete except: Opie, *New Tales* (vol. 3 not found), Warren, *History* (vol. 2 not found), Sanderson, *Signers* (vol. 1 only; IA dates every volume 1820), *Travels at Home* (one volume), Humboldt (vols. 1-2 of the 1822 2nd ed.). Chitty's three volumes were not checked for order.

Tier C: issue-level scans from IA's Serials in Microfilm collection: *Edinburgh Review* nos. 51-74 (Feb. 1816 - Nov. 1822), 24 items, 18,837,637 bytes; *Quarterly Review* nos. 28-55 (Jan. 1816 - Oct. 1822) less nos. 39-40, 26 items, 22,824,578 bytes. These are London printings (the US reprints are not on IA at issue level); microfilm OCR quality is unknown until phase 2 measures it.

Not resolved (31): Opie, *Valentine's Eve*; Hofland, *Officer's Widow*, *Good Grandmother*, *Tales of the Priory*; Neal, *Keep Cool*; Ramsay, *History of the United States*; Munford, *Reports* and *General Index*; Wheaton's, Cranch's, Maule and Selwyn's and Washington's reports; the Convention journal; the agricultural *Memoirs*; Mayo's *Rhyming Spelling Book*; Gardiner and Hepburn's *American Gardener*; Mason's *Farrier*; the *Builder's Price Book*; Hay on usury; Hawker; Haviland; the *Naval Temple*; Shey; Cranch's D.C. code; Porter's *Fast of St. Magdalen*, *Patience and Perseverance*, *Rosabella*, Godwin's *Mandeville*, Gillies, Burder (multi-volume sets whose volumes the metadata cannot identify); and Hannah More's *Reflections on Prayer* (the same book as *Moral Sketches*, which is planned). Reasons per title are in `results/bookseller_keys.json`.

## 8. For phase 2 (after approval)

- Fetch the `_djvu.txt` files only (resumable, 1 s per host, md5 checked against the manifest), log `data/raw/bookseller_keys.fetched.tsv`.
- Scan with the period-corpora pipeline; measure each item's OCR word-count error as M8.7 did; Google scans of 1810s books and microfilm OCR may sit near the matcher's cliff.
- The dictionaries (Johnson, Ainsworth, Hooper; 40 MB) are weak key candidates by form; the coordinator may drop them from the approval list.
- *The American Star* and the unresolved Virginia printings are left to obtain by hand if wanted (HathiTrust, AAS, Library of Virginia; some behind sign-ins).

# Phase 2: fetch, freeze, scan

## Fetch (2026-12-06 03:38-03:53 UTC)

All **154 of 154** files of the approved manifest were fetched and verified (size, md5 and sha1 against the manifest): **164,644,679 bytes**, into `data/raw/bookseller_keys/<identifier>/`, logged in `data/raw/bookseller_keys.fetched.tsv` (approved 2026-12-05). One file (`the-revised-code-of-the-laws-of-virginia-1819`, whose file name has spaces) failed twice on a malformed URL in the first pass; the URL was percent-encoded and it verified on the second pass. Nothing else was fetched. 1.5 s between requests, curl with TLS verification, resumable. The texts are read only by `-I` Python.

Scanned words (hyphenated = 1): tier A 1,932,228; tier B 15,610,648; tier C 6,780,463; **24,323,339 in all**. Every item has at least 20,000 words.

## Pre-registration (frozen 2026-12-05 23:34:55 EST, before any real cipher was scored on these texts)

Frozen file: `data/derived/bookseller_keys/frozen.json`. Targets: B3 (618 numbers, max 975), B1 (520, max 2,906), B1 numbers <= 1312, B1 part 2 = `B1[206:]` (314 numbers, max 2,906). `B1[207:]` is the same sequence less its first number: at every start its decode is B1 part 2's less one letter, so it is not scanned separately.

**Thresholds** (family-wise alpha = 0.01):
- Word counts (sliding quadgram and alphabet walk; hyphenated = 1 and = 2 words; line-end pieces separate; **backwards**), letter counts: **z >= 7.0**, the Gutenberg-scan threshold, reused: same statistics on a family over 400 times smaller. Checked on this corpus: 5 rounds of shuffled B3, B1, B1 part 2 through the whole word family (338,061,678 starts per round) give a family maximum of 5.648 (per round: 5.535, 5.532, 5.563, 5.376, 5.648).
- Printed-line units (`period_corpora.null_family` on these texts): unit_line_cont: N = 5,707,066, T = {'B3': 6.586, 'B1_part2': 6.074}; unit_line_restart: N = 307, T = {'B3': 4.0, 'B1_part2': 4.0}.
- Slip refinement (`drift_refine`, items of >= 20,000 words, top 3 raw starts per target and hyphen convention, K = {'B3': 924, 'B1_part2': 924}): gain >= {'B3': 2.694, 'B1_part2': 2.44} (drift_refine's null tail at this K).
- H235 item numbers: p <= 0.01 / number of tests (M8.4b's rule).
- Anything at or above a threshold goes to acceptance rule A2 (held-out halves) and then A1-A7 before it means anything.

**OCR model** (each item's own error rate, estimated from its text): the share of non-lexicon words puts the item in a bin; the bin's 75th-percentile split + merge rate and initial-letter garble rate come from the 112 Internet Archive volumes whose Declaration pages M8.6 (DoI printings) aligned to the true text (`ocr_calibration.json`); r_total = (split + merge) / 0.71 (the newspapers event mix: split 0.50, merge 0.21, drop 0.15, insert 0.14).

| Non-lexicon share | Split + merge per word | Initial garble |
|---|---|---|
| 0.0-0.035 | 0.0023 | 0.0052 |
| 0.035-0.06 | 0.0045 | 0.0118 |
| 0.06-0.1 | 0.0092 | 0.0259 |
| 0.1-0.2 | 0.0143 | 0.0439 |
| 0.2-9.0 | 0.0202 | 0.0439 |

**Control power** (4 planted keys per item and target, keyed on the item's own text with Beale-style slips and B-cipher number weights, the item re-noised at its modeled OCR rate, scanned as the real pass scans: found = sliding z >= 7 within 12 words of the true start, or a top-3 start within 50 words refining to gain >= the threshold):

| Tier | Items | Words | Target | Found / trials | Power (95% CI) | Band if no hit |
|---|---|---|---|---|---|---|
| A | 12 | 1,932,228 | B3 | 16 / 48 | 0.333 (0.217-0.475) | too weak to decide |
| A | 12 | 1,932,228 | B1 | 0 / 48 | 0.0 (0.0-0.074) | too weak to decide |
| A | 12 | 1,932,228 | B1_part2 | 5 / 48 | 0.104 (0.045-0.222) | too weak to decide |
| B | 92 | 15,610,648 | B3 | 180 / 368 | 0.489 (0.438-0.54) | too weak to decide |
| B | 92 | 15,610,648 | B1 | 24 / 368 | 0.065 (0.044-0.095) | too weak to decide |
| B | 92 | 15,610,648 | B1_part2 | 37 / 368 | 0.101 (0.074-0.136) | too weak to decide |
| C | 50 | 6,780,463 | B3 | 106 / 200 | 0.53 (0.461-0.598) | evidence against |
| C | 50 | 6,780,463 | B1 | 11 / 200 | 0.055 (0.031-0.096) | too weak to decide |
| C | 50 | 6,780,463 | B1_part2 | 28 / 200 | 0.14 (0.099-0.195) | too weak to decide |
| all | 154 | 24,323,339 | B3 | 302 / 616 | 0.49 (0.451-0.53) | too weak to decide |
| all | 154 | 24,323,339 | B1 | 35 / 616 | 0.057 (0.041-0.078) | too weak to decide |
| all | 154 | 24,323,339 | B1_part2 | 70 / 616 | 0.114 (0.091-0.141) | too weak to decide |

For reference, the same trials with an exactly counted key (no numbering slips; OCR noise only): tier A: B3 32/48 (0.667), B1 10/48 (0.208), B1_part2 16/48 (0.333); tier B: B3 271/368 (0.736), B1 93/368 (0.253), B1_part2 163/368 (0.443); tier C: B3 168/200 (0.84), B1 76/200 (0.38), B1_part2 111/200 (0.555); tier all: B3 471/616 (0.765), B1 179/616 (0.291), B1_part2 290/616 (0.471). Bands use the slipped-key power above.

Power by OCR bin: 0.0-0.035: B3 178/304, B1 24/304, B1_part2 49/304; 0.035-0.06: B3 91/188, B1 10/188, B1_part2 19/188; 0.06-0.1: B3 25/84, B1 1/84, B1_part2 2/84; 0.1-0.2: B3 8/28, B1 0/28, B1_part2 0/28; 0.2-9.0: B3 0/12, B1 0/12, B1_part2 0/12.

**Band rule:** per tier and target: closed if pooled power >= 0.80 and >= 80% of the tier's words come from items with modeled OCR r_total <= 1.25%; evidence against if power >= 0.50 (or >= 0.80 with noisier OCR); too weak to decide below 0.50. Any z >= 7, unit z >= its family threshold, or gain >= the gain threshold goes to acceptance rule A2 (held-out halves) and the rest of A1-A7.


Power was measured for the word-count family (sliding quadgram and slip refinement), which is where OCR damage bites. The letter-count and printed-line families keep their frozen thresholds, but their power under these texts' OCR was not measured: letter counts lose the key at the first garbled or dropped letter, so their bands follow the word-count power or lower.

## Real pass (2026-12-05 23:35 - 2026-12-06 01:05 EST)

Scanned: 154 items, 24,323,339 words, no item errored. `period_corpora.scan_doc` (kind `ia_txt`) on every item, outputs in `data/derived/bookseller_keys/pc/bookseller_keys/`; the backwards and slip-refinement passes in `data/derived/bookseller_keys/extra.jsonl`; summary `data/derived/bookseller_keys/real_summary.json`.

**No threshold was crossed.** The highest value in each family:

| Family | Threshold | B3 | B1 | B1 <= 1312 | B1 part 2 |
|---|---|---|---|---|---|
| Word count, quadgram, hyphenated = 1 | z 7 | 5.16 (Opie, *New Tales* v.1) | 5.35 (*New Tales* v.2) | 5.19 (*New Tales* v.2) | 5.36 (Alison, *Sermons* v.1) |
| hyphenated = 2 | z 7 | 5.01 (Dubois v.2) | - | - | 5.29 (Chitty v.1) |
| line-end pieces separate | z 7 | 5.23 (*Revised Code* 1819) | - | - | 5.46 (Thomson, *Historical Sketches*) |
| Backwards, hyphenated = 1 | z 7 | 5.27 (Burk v.4) | 5.50 (*Quarterly* no. 51) | 5.46 (Baines v.2) | 5.01 (*Revised Code*) |
| Backwards, hyphenated = 2 | z 7 | 5.11 (Walsh, *Appeal*) | - | - | 5.18 (*Quarterly* no. 28) |
| Alphabet walk (1 / 2 / line-end) | z 7 | 6.12 / 6.03 / 5.99 | - | - | 5.74 / 5.76 / 5.81 (B1 part 1: 5.78) |
| Letter counts | z 7 | 5.69 (Scott, *Visit to Paris*) | - | - | 5.46 (*Quarterly* no. 52) |
| Printed lines, continuous | 6.59 / 6.07 | 5.38 (Riley, *Narrative*) | - | - | 4.92 (Chitty v.3) |
| Printed lines, restart per page | 4.0 | 2.42 | - | - | 1.89 |
| Slip-refinement gain (1 / 2) | 2.69 / 2.44 | 1.68 / 1.57 | - | - | 1.37 / 1.07 |

- Every maximum sits inside this corpus's own shuffled-cipher null (word family maximum 5.38-5.65 per round). The highest, alphabet walk B3 6.12 in Melish's *Travels* (1818), is below the 7.0 that the Gutenberg and period scans used on families hundreds of times larger.
- The one logged candidate (printed lines, B3, z 5.38 < 6.59, Riley's *Narrative*) decodes `zhjwaswimrshseoesdtsv...`: no English.
- H235: one numbered-item run qualified (Johnson's *Dictionary*, Philadelphia 1819, vol. 1, items 120-544); best p 0.47 over its 4 tests, far above 0.01/4.
- With nothing above a threshold, acceptance rule A2 (held-out halves) had nothing to test.

## Bands (frozen rule, applied after the pass)

| Hypothesis | Texts | Words | B3 | B1 | B1 part 2 |
|---|---|---|---|---|---|
| H244, Nelson's texts not held (tier A) | 12 | 1,932,228 | too weak to decide (power 0.33) | too weak (0.00) | too weak (0.10) |
| H247, advertised books (tier B) | 92 | 15,610,648 | too weak to decide (0.49) | too weak (0.07) | too weak (0.10) |
| H247, *Edinburgh* and *Quarterly Review* 1816-22 (tier C) | 50 | 6,780,463 | **evidence against** (0.53) | too weak (0.06) | too weak (0.14) |
| All fetched | 154 | 24,323,339 | too weak to decide (0.49) | too weak (0.06) | too weak (0.11) |

What the bands mean:
- The powers are for a key counted the way Beale counted the Declaration (one slip in about 16 ten-word intervals), in OCR at each item's modeled error rate. That combination is hard: even with an exactly counted key, OCR noise alone leaves power at 0.77 (B3), 0.29 (B1) and 0.47 (B1 part 2) across all items, and 0.84 for B3 in the Reviews.
- So these 154 texts are searched, not cleared. A B3 key counted exactly in one of the cleaner Reviews would very probably have shown; a slipped key or a B1 key could hide in any of them.
- No item reaches 0.80 for a slipped key even in the cleanest OCR bin (B3 0.59), so no single text is closed.
- Not covered: the 31 titles not resolved on IA, *The American Star*, *Quarterly Review* nos. 39-40, and keys under rules outside these families.

## Files

- Code: `beale/m832_bookseller_keys.py` (`fetch`, `ocrcal`, `prep`, `wordnull`, `unitnull`, `power`, `freeze`, `prereg`, `scan`, `extra`, `report`), `beale/m832_titles.py`.
- Fetch log: `data/raw/bookseller_keys.fetched.tsv`, `data/raw/bookseller_keys.download.log`.
- Derived (untracked): `data/derived/bookseller_keys/`: `frozen.json`, `items.json`, `ocr_calibration.json`, `wordnull.json`, `power.jsonl`, `power_exact.jsonl`, `pc/bookseller_keys/{thresholds,results,hits}`, `extra.jsonl`, `real_summary.json`.
- Reproduce: `.venv/bin/python -I beale/m832_bookseller_keys.py <step>` in the order above, with `NUMBA_NUM_THREADS=2`.
