Status: phase 1 done (2026-12-07); nothing was downloaded; awaiting approval for the optional fetch list below. M8.58, H276.

# Edition pairs printed 1800-1830: candidates, held against needed, download manifest (phase 1)

## Where we landed (phase 1)

- **89 candidate pairs are already on disk and unpaired** (one per Gutenberg work, period text of at least 20,000 words, 5-word-sequence containment of at least 0.50 in the held Gutenberg copy): **3 keyed** and **86 uncorrected OCR**. Fetching nothing reaches the target of 30; the project already has 4 pairs of 1800-1830.
- **The keyed pool is the bottleneck, not the count.** Only 3 new hand-keyed pairs exist among the held texts, which would take the keyed 1800-1849 stratum from 11 pairs to 14. The hand-keyed corpora that reach 1800-1830 are Evans-TCP and ECCO-TCP (both end in 1800) and DocSouth (no 1800-1830 document of 20,000 words or more has a Gutenberg copy). M8.26 already matched them by author and title; the three here turned up only because the Gutenberg copy is split into volumes or the title is spelled differently. Wright American Fiction as held is 1851-1875 (Wright II); a 1774-1850 volume is not on disk and is not in the IU repository the project fetched from.
- The other 86 candidates are OCR: Library of Congress Selected Digitized Books (held, S63) and Internet Archive scans (held). The project has measured that an uncorrected-OCR period copy adds 0.2 events per 10 words by itself and drives detection to about 0 whatever the edition (`results/edition_drift.md`: 0.02 and 0.00), so these pairs cannot restate the 1800-1849 power row on their own: they would test OCR, not editions. Phase 2 needs a decision on that (below).
- Gutenberg transcriptions whose own opening shows a year of 1800-1830, set against a second Gutenberg copy, gave **14** flagged works. **They are not counted**: the year is the first year in the text, and most are later books (Toby Tyler, Two Years Before the Mast, Bulfinch) whose opening carries a birth year or a date inside the story. Perhaps three are real period transcriptions (Sense and Sensibility 161, Pride and Prejudice 42671, Frankenstein 41445); each needs a by-eye read of its transcriber's note first.
- **Optional download:** 18 Internet Archive OCR editions, **8,902,296 bytes** in all, for well-known works with no held period text (Austen, Scott, Cooper, Lalla Rookh, the Federalist). Not needed for the count; they would add OCR candidates only.

## Approval status

**Awaiting approval.** Nothing is fetched. The manifest is `data/raw/pairs_1800_1830.planned_manifest.tsv` (18 files, 8,902,296 bytes, sizes from the archive.org metadata API and a HEAD request, one request per second per host). The pairs that need no download are listed in `data/raw/pairs_1800_1830.held_candidates.tsv`. If the manifest is approved, phase 2 fetches into `data/raw/pairs_1800_1830/`; if it approves nothing, phase 2 can still run on the held pairs.

## What is held and unpaired

Held period texts printed 1800-1830, of at least 20,000 words (keyed) or 70 pages / 100 KB (OCR): keyed 65 documents (Evans-TCP 1800 imprints, ECCO-TCP 1800, DocSouth); OCR 3,067 (2,844 Library of Congress books of 70 pages or more, 223 Internet Archive items of 100 KB or more from the Virginia 1801-1822 and period-targets lists). The British Library books (S65) are held too but are page-level OCR and were not searched.

Already paired in `results/edition_drift.md` (period edition 1800-1830): 4.

| Source | Document | Imprint | Work |
|---|---|---|---|
| ecco (keyed) | K104108.000.p5 | 1800 | Speed the Plow, by Thomas Morton |
| evans (keyed) | N27803.p5 | 1800 | Arthur Mervyn, by Charles Brockden Brown |
| evans (keyed) | N28815.p5 | 1800 | The Children of the Abbey, by Regina Maria Roche |
| ocr (ocr) | illustrationsofm00morg | 1826 | The Mysteries of Free Masonry, by William Morgan |

### Keyed, held, unpaired, with a held Gutenberg copy

| Period text | Imprint | Words | Gutenberg copy | Containment |
|---|---|---|---|---|
| evans N27804.p5: Edgar Huntly; or, Memoirs of a sleep-walker. To wh | 1800 | 33,002 | Edgar Huntly (the catalog spells it Huntley) (ids 8223; 94,635 words) | 0.74 |
| ecco K104624.000.p5: Ormond: or the secret witness. By the author of Wi | 1800 | 95,334 | Ormond, three Gutenberg volumes (ids 36289, 36290, 36291; 95,390 words) | 0.92 |
| evans N28090.p5: A journal or historical account of the life, trave | 1800 | 434,703 | George Fox, Journal, two Gutenberg volumes (ids 75559, 75590; 497,384 words) | 0.79 |

Keyed documents that were tried and fail: ECCO K104624 (Ormond) against one volume only (0.30; with all three volumes 0.92 as above), DocSouth church-ame-ame (0.43 against a different church's discipline), DocSouth southlit-wirt-wirt (Wirt's Patrick Henry, 0.00: no Gutenberg copy). The other 45 or so Evans-TCP 1800 documents of 20,000 words or more have no Gutenberg copy by author or title (Kotzebue's plays, the English Reader, More's Strictures, Weems and others); a modern copy would have to come from outside the project.

### OCR, held, unpaired, with a held Gutenberg copy (86)

Period text: the Library of Congress book or Internet Archive scan as held. Date check on the first 3,000 characters of the OCR text: 'confirmed' when a year within 2 of the catalog year is printed there; 'not confirmed' when none is (a title page without a year, or OCR damage) and no year of 1850 or later appears; rejected when a year of 1850 or later appears (a modern reprint) or the catalog year is exactly 1800 (the LoC metadata dates a Hardy novel and a Dickens history 1800).

| Source | Imprint | Period text | Gutenberg (id) | Contain. | Date |
|---|---|---|---|---|---|
| LoC | 1801 | Domestic medicine; | Domestic medicine (74359) | 0.66 | not confi |
| LoC | 1803 | A tour throughout South Wales and Monmouthshi | A Tour throughout South Wales and Monmou (36643) | 0.86 | not confi |
| LoC | 1803 | Conversations on the plurality of worlds. | Conversations on the Plurality of Worlds (66559) | 0.92 | not confi |
| LoC | 1803 | The funeral; or, Grief a-la-mode. A comedy, b | Richard Steele's Plays (55922) | 0.54 | not confi |
| LoC | 1803 | The poetical works of Oliver Goldsmith, M.B.  | The Poems of Oliver Goldsmith (49723) | 0.59 | not confi |
| LoC | 1803 | The temple of nature; or, The origin of socie | The Temple of Nature; or, the Origin of  (26861) | 0.92 | confirmed |
| LoC | 1804 | The farmer's boy; a rural poem | The Farmer's Boy (9092) | 0.68 | not confi |
| LoC | 1804 | The shipwreck, a poem | The shipwreck (69336) | 0.50 | confirmed |
| IA ia_virgin | 1805 | Medical inquiries and observations | Medical Inquiries and Observations, Vol. (58860) | 0.92 | n/a |
| LoC | 1805 | The stranger in France; or, A tour from Devon | The Stranger in France (20296) | 0.82 | not confi |
| LoC | 1806 | A true relation of the holy war, made by King | The Holy War made by Shaddai upon Diabol (395) | 0.64 | not confi |
| LoC | 1807 | A detailed account of the battle of Austerlit | A Detailed Account of the Battle of Aust (66641) | 0.91 | not confi |
| IA ia_virgin | 1807 | A tour through Holland, along the right and l | A tour through Holland (71259) | 0.94 | n/a |
| LoC | 1807 | No cross, no crown : a discourse shewing the  | No Cross, No Crown (44895) | 0.79 | not confi |
| LoC | 1807 | The botanic garden; a poem, in two parts: | The Botanic Garden (9612) | 0.54 | not confi |
| LoC | 1809 | The theory of moral sentiments; or, An essay  | The Theory of Moral Sentiments (67363) | 0.61 | not confi |
| LoC | 1810 | The borough: a poem | The Borough (5210) | 0.70 | not confi |
| LoC | 1811 | Microcosmography; | Microcosmography (26425) | 0.88 | confirmed |
| LoC | 1811 | Some remarkable passages in the life of the H | The Life of Col. James Gardiner (11253) | 0.53 | not confi |
| LoC | 1812 | Hudibras, in three parts.  Written in the tim | Hudibras (4937) | 0.56 | not confi |
| LoC | 1812 | The father and daughter: a tale. | The Father and Daughter (49621) | 0.86 | not confi |
| LoC | 1812 | The isle of palms, and other poems. | The Isle of Palms (38741) | 0.86 | not confi |
| LoC | 1812 | The juvenile Lavater; | The Juvenile Lavater (48001) | 0.89 | not confi |
| LoC | 1813 | Essay on the principles of translation | Essay on the Principles of Translation (64890) | 0.59 | confirmed |
| LoC | 1813 | The history of persecution, ... | The History of Persecution (61641) | 0.93 | not confi |
| LoC | 1813 | Travels, in the interior districts of Africa: | Travels in the interior districts of Afr (74976) | 0.86 | not confi |
| LoC | 1814 | Journal of a voyage from Okkak : on the coast | Journal of a Voyage from Okkak, on the C (15436) | 0.87 | not confi |
| LoC | 1815 | A tour through some parts of France, Switzerl | A tour through some parts of France, Swi (13377) | 0.92 | not confi |
| LoC | 1815 | Apparitions; or, The mystery of ghosts, hobgo | Apparitions; or, The Mystery of Ghosts,  (31341) | 0.92 | confirmed |
| LoC | 1816 | A classical dictionary | A classical dictionary (68769) | 0.65 | not confi |
| LoC | 1816 | A journal, of a young man of Massachusetts, l | Journal of a Young Man of Massachusetts, (27763) | 0.58 | confirmed |
| LoC | 1816 | History of the buccaneers of America. | History of the Buccaneers of America (37116) | 0.83 | not confi |
| LoC | 1816 | Night thoughts on life, death & immortality | Young's Night Thoughts (33156) | 0.51 | not confi |
| LoC | 1816 | Travels in the interior of Brazil, particular | Travels in the interior of Brazil (50653) | 0.74 | confirmed |
| LoC | 1817 | A morning's walk from London to Kew. | A Morning's Walk from London to Kew (31253) | 0.81 | not confi |
| LoC | 1817 | Characters of Shakespear's plays. | Characters of Shakespeare's Plays (5085) | 0.91 | not confi |
| IA ia_virgin | 1818 | Charlotte Temple : a tale of truth | Charlotte Temple (171) | 0.86 | n/a |
| LoC | 1818 | The works of Mrs. Chapone: now first collecte | Letters on the Improvement of the Mind (35890) | 0.53 | not confi |
| LoC | 1819 | Mission from Cape Coast Castle to Ashantee, w | Mission from Cape Coast Castle to Ashant (77375) | 0.88 | not confi |
| LoC | 1819 | Novanglus, and Massachusettensis; or, Politic | Novanglus, and Massachusettensis (45205) | 0.90 | confirmed |
| LoC | 1820 | A narrative of the adventures and sufferings  | The Adventures of John Jewitt (38010) | 0.80 | not confi |
| LoC | 1820 | Memorabilia; | Memorabilia (67755) | 0.89 | confirmed |
| LoC | 1820 | Robin Hood: a collection of all the ancient p | Robin Hood (56926) | 0.82 | confirmed |
| LoC | 1820 | Terence's Andrian, a comedy, in five acts | Terence's Andrian, a comedy, in five act (72921) | 0.87 | not confi |
| LoC | 1821 | Table talk; | Table-Talk, William Hazlitt (3020) | 0.91 | not confi |
| LoC | 1821 | Ten years' exile; | Ten Years' Exile (16245) | 0.86 | not confi |
| LoC | 1822 | Narrative of a private soldier in His Majesty | Narrative of a Private Soldier in His Ma (66990) | 0.94 | not confi |
| LoC | 1822 | Political fragments of Archytas, Charondas, Z | Political fragments of Archytas, Charond (75184) | 0.94 | not confi |
| LoC | 1822 | Specimens of the Russian poets | Specimens of the Russian poets, vol. 1 ( (78744) | 0.82 | not confi |
| LoC | 1822 | The power of faith, exemplified in the life a | The Power of Faith (16276) | 0.70 | confirmed |
| LoC | 1823 | A treatise on the situation, manners, and inh | The Germany and the Agricola of Tacitus (7524) | 0.59 | not confi |
| LoC | 1823 | Confessions of an English opium-eater ... | Confessions of an English Opium-Eater (2040) | 0.86 | confirmed |
| LoC | 1823 | Critical examination of the life of St. Paul | Critical Examination of the Life of St.  (38102) | 0.91 | not confi |
| LoC | 1823 | Not Paul, but Jesus. | Not Paul, But Jesus (42984) | 0.87 | not confi |
| LoC | 1823 | The merchant of Venice, a comedy; | The Merchant of Venice (12578) | 0.55 | not confi |
| LoC | 1824 | A guide to the Mount's Bay and the Land's End | A Guide to the Mount's Bay and the Land' (48116) | 0.92 | not confi |
| LoC | 1824 | Five pebbles from the brook. Being a reply to | Five Pebbles from the Brook (19879) | 0.89 | not confi |
| LoC | 1824 | Memoirs of General Lafayette. | Memoirs of General Lafayette (7449) | 0.76 | confirmed |
| LoC | 1824 | The Christian's guide to heaven; or, a comple | The Complete Manual Of Catholic Piety (62988) | 0.67 | not confi |
| LoC | 1824 | The Tusculan disputations ... | Cicero's Tusculan Disputations (14988) | 0.59 | not confi |
| LoC | 1825 | Letters from Spain. | Letters from Spain (48203) | 0.94 | confirmed |
| LoC | 1825 | The lives of Dr. John Donne, Sir Henry Wotton | The Lives of John Donne, Henry Wotton, R (13139) | 0.50 | confirmed |
| LoC | 1825 | The subaltern; or, Sketches of the peninsular | The subaltern (73476) | 0.79 | not confi |
| LoC | 1825 | The two books of Francis, lord Verulam. Of th | The Advancement of Learning (5500) | 0.76 | not confi |
| LoC | 1826 | A voyage to South America, with an account of | A voyage to South America, with an accou (74661) | 0.97 | not confi |
| LoC | 1826 | Anecdotes of Samuel Johnson, LL. D. | Anecdotes of the late Samuel Johnson, LL (2423) | 0.90 | not confi |
| LoC | 1826 | Rasselas, prince of Abyssinia.  A tale. | Rasselas (652) | 0.90 | not confi |
| LoC | 1826 | Wild oats... | Wild Oats (39060) | 0.62 | not confi |
| LoC | 1827 | An apology for the true Christian divinity: | An Apology for the True Christian Divini (56487) | 0.77 | not confi |
| LoC | 1827 | Conversations on natural philosophy, in which | Conversations on Natural Philosophy, in  (36691) | 0.56 | not confi |
| LoC | 1827 | Some account of Llangollen and its vicinity;  | Some Account of Llangollen and its Vicin (39590) | 0.91 | not confi |
| LoC | 1827 | The Epicurean : a tale. | The Epicurean (49332) | 0.91 | not confi |
| LoC | 1827 | The life of Cardinal Wolsey. | The Life of Cardinal Wolsey (54043) | 0.89 | not confi |
| LoC | 1827 | The substance of a journal during a residence | The Substance of a Journal During a Resi (22254) | 0.60 | not confi |
| LoC | 1827 | The village in the mountains, Conversion of P | The Village in the Mountains; Conversion (10831) | 0.91 | not confi |
| LoC | 1828 | Austria: | Austria (42826) | 0.94 | not confi |
| LoC | 1828 | Descent of the Danube, from Ratisbon to Vienn | Descent of the Danube, from Ratisbon to  (78472) | 0.92 | confirmed |
| LoC | 1828 | The Book of common prayer, and administration | The Book of Common Prayer (29622) | 0.52 | not confi |
| LoC | 1829 | A general history of Connecticut, from its fi | General History of Connecticut, from Its (56619) | 0.66 | confirmed |
| LoC | 1829 | Advice to young men, and (incidentally) to yo | Advice to Young Men (15510) | 0.82 | not confi |
| LoC | 1829 | Aids to reflection in the formation of a manl | Aids to Reflection (44795) | 0.56 | not confi |
| LoC | 1829 | Memoirs of Lady Fanshawe, wife of the Right H | Memoirs of Lady Fanshawe (6064) | 0.80 | not confi |
| LoC | 1830 | Civilization of the Indian natives : or, a br | Civilization of the Indian Natives (55063) | 0.97 | not confi |
| LoC | 1830 | Letters on demonology and witchcraft. | Letters On Demonology And Witchcraft (14461) | 0.85 | confirmed |
| LoC | 1830 | The life of Lord Byron | The Life of Lord Byron (10421) | 0.77 | not confi |
| LoC | 1830 | The vicar of Wakefield: a tale. | The Vicar of Wakefield (2667) | 0.77 | not confi |

Rejected on the date check: 12 (A child's history of Engl 1800 (catalog year 1800 (placeholder?)); Poems. 1812 (modern year in opening); Sink or swim; or, Harry R 1800 (catalog year 1800 (placeholder?)); History of the transmissi 1827 (modern year in opening); The history of chivalry 1830 (modern year in opening); The war tiger; or, Advent 1800 (catalog year 1800 (placeholder?)); Memoirs of the extraordin 1829 (modern year in opening); The tourist's guide throu 1821 (modern year in opening); The journal of a tour to  1810 (modern year in opening); A journey to the Western  1810 (modern year in opening); A Laodicean; 1800 (modern year in opening); On the principles of poli 1819 (modern year in opening)).

By decade of imprint (candidates not yet paired, date check passed):

| Decade | Keyed | OCR |
|---|---|---|
| 1800-1809 | 3 | 16 |
| 1810-1819 | 0 | 24 |
| 1820-1829 | 0 | 42 |
| 1830 | 0 | 4 |

### Gutenberg transcriptions flagged as 1800-1830 printings (not counted)

| Gutenberg id | Work | Year in its opening | Sibling copy (id) | Containment |
|---|---|---|---|---|
| 57990 | Poems | 1808 | 46858 | 0.88 |
| 161 | Sense and Sensibility | 1811 | 21839 | 1.00 |
| 32393 | Toby Tyler | 1812 | 7478 | 0.95 |
| 42671 | Pride and Prejudice | 1813 | 1342 | 0.96 |
| 2055 | Two Years Before the Mast | 1815 | 4277 | 0.83 |
| 44791 | Lady Byron Vindicated | 1816 | 14061 | 0.99 |
| 14061 | Lady Byron Vindicated | 1816 | 44791 | 0.99 |
| 41445 | Frankenstein | 1818 | 42324 | 0.88 |
| 56644 | Bulfinch's Mythology | 1818 | 4928 | 0.95 |
| 18691 | Queechy, Volume II | 1819 | 8874 | 0.97 |
| 18690 | Queechy, Volume 1 | 1819 | 8874 | 0.96 |
| 43027 | Getting Gold | 1820 | 3679 | 0.61 |
| 27219 | Punicorum Libri Septemdecim | 1823 | 27672 | 0.90 |
| 64127 | The Cambrian Tourist [1828] | 1828 | 64132 | 0.98 |

The year is the first imprint-like year in the first 6,000 characters of the Gutenberg body. Most rows are false (a later book with a date in its story or a birth year). Listed so the screen can be repeated, not as candidates.

## Download manifest (optional)

`data/raw/pairs_1800_1830.planned_manifest.tsv`: each file, its URL, its exact size. All are `_djvu.txt` text layers of Internet Archive items, uncorrected OCR, public domain by date of printing; the year is the item's metadata year and is not checked against a title page (items with no library-catalog date or with a modern memoir were left out).

| Id | Work | Item | Year | Bytes |
|---|---|---|---|---|
| P001 | Pride and Prejudice | JaneAusten-PrideandPrejudice-1sted-1813-vol1 | 1813 | 294,627 |
| P002 | Emma | emmanovelinthree131aust | 1816 | 1,100,637 |
| P003 | Waverley | waverleyortissi10scotgoog | 1814 | 325,713 |
| P004 | Guy Mannering | guymanneringoras01scot | 1815 | 367,374 |
| P005 | The Antiquary | antiquaryvoli029453mbp | 1829 | 507,451 |
| P006 | Lady of the Lake | ladylake09scotgoog | 1810 | 427,791 |
| P007 | Marmion | marmiontaleofflo00scot | 1808 | 476,774 |
| P008 | Redgauntlet | redgauntlet04unkngoog | 1824 | 361,702 |
| P009 | Last of the Mohicans | lastofmohicansna01cooprich | 1826 | 353,050 |
| P010 | Castle Rackrent | castlerackrentb01edgegoog | 1801 | 207,863 |
| P011 | Essay on the principle of population | essayonprinciple01maltuoft | 1817 | 649,615 |
| P012 | Scottish chiefs | scottishchiefsa05portgoog | 1827 | 599,936 |
| P013 | Caleb Williams | thingsastheyare02godwgoog | 1816 | 320,153 |
| P014 | Age of reason | agereasonintwop00paingoog | 1827 | 159,108 |
| P015 | Lalla Rookh | orientlallarookh00moorrich | 1817 | 480,459 |
| P016 | Wieland | wielandortransf00browgoog | 1811 | 151,898 |
| P017 | The Federalist | federalistonnew04jaygoog | 1818 | 1,722,727 |
| P018 | The Wanderer | wandererorfemale04burn | 1814 | 395,418 |
| | **Total (18 files)** | | | **8,902,296** |

## Method

- Inventory: held keyed documents of the period corpora (`edition_drift.period_meta`, imprint year 1800-1830, body of 20,000 words or more); held OCR: `ia_virginia_1801_1822`, `period_targets_ia` and the Library of Congress parquet metadata columns (no text read for the inventory).
- Matching: surname of the author plus shared title words, or most of the title's weight (the M8.26 matcher's approach, looser), against the 73,295 held Gutenberg books; then the 5-word-sequence containment of the period text in the Gutenberg text (`edition_drift.shingle_containment`, the same check M8.26 used before aligning, floor 0.20 there, 0.50 here).
- The acceptance rule of M8.26 (at least 70% of the period body's words inside aligned runs, an aligned body of 20,000 words or more, one pair per work) is applied only in phase 2; containment 0.50 is a screen, not the rule.
- Network: only archive.org search and metadata API calls and HEAD requests, one per second per host, a generic User-Agent, TLS verification on. No file body was read.

## What the coordinator should record

1. Phase 1 needs no approval and is done. Phase 2's fetch needs approval of the manifest above (or a decision to skip it).
2. **Decision needed before phase 2:** the new pairs are almost all OCR. Either (a) accept them as a second, OCR-class stratum and restate the 1800-1849 row only as 'drift plus OCR noise', which cannot carry the headline; (b) clean the period side first (not planned); or (c) limit phase 2 to the 3 keyed candidates, which gives 14 keyed pairs in 1800-1849, not 30. The brief's 'at least 30' is met in count only under (a). A source of hand-keyed 1800-1830 texts that is not already held would be needed to meet it with keyed pairs; none was found among the free collections the project knows.
3. The Library of Congress catalog years are not reliable; every OCR candidate here passed a date check against the opening of its own text.
