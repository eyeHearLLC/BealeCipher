Status: phase 2 done (2026-12-08). M8.68, H286. 20 Wikisource works fetched with approval; 21 pairs aligned and all accepted; power measured. Phase 1 text is kept below the line.

# More keyed edition pairs printed 1800-1830: drift and power (phase 2)

## Where we landed

- **21 new pairs were aligned and all passed the frozen acceptance rule** (70% of the period body in aligned runs, 20,000 aligned words, one pair per work and Gutenberg id): 14 primary pairs, 5 likely same-printing pairs (P03, P05, P06, P11, P17) kept as their own row, and 2 own rows (P09 The Pioneers; H01 Franklin, inside held Gutenberg). With the 17 already measured the row holds 31 primary pairs, 36 with the suspects.
- **The new pairs drift more than the old ones, and the B3 rate for 1800-1849 falls.** Median drift of the 14 new primary pairs is 0.0476 events per 10 words (21% above Beale's 0.062) against 0.0063 for the old 11 pairs.
- **Drift power for 1800-1830 on B3 (headline cell period/names/doi), new primary pairs:** arm A 13/56 = 0.232 (0.141 to 0.358), too weak to decide; arm B 54/168 = 0.321 (0.232 to 0.405), too weak to decide. On B1 part 2: arm A 4/56 = 0.071 (0.000 to 0.170), too weak to decide; arm B 6/168 = 0.036 (0.006 to 0.076), too weak to decide.
- **Restated 1800-1849 row, B3, 31 pairs:** arm A 0.419 (0.315 to 0.524), straddles too weak to decide / evidence against; arm B 0.422 (0.347 to 0.497), too weak to decide. Usable alone: no.
- **Restated 1800-1849 row, B1_part2, 31 pairs:** arm A 0.057 (0.016 to 0.112), too weak to decide; arm B 0.043 (0.021 to 0.069), too weak to decide. Usable alone: yes.
- **What would change the B3 band for 1800-1849.** Arm B is determined at too weak to decide with 31 pairs; it would move only if the rate rose past 0.50. Arm A straddles the 0.50 edge. At the observed pair-to-pair spread, about 56 pairs in all (31 now) would clear the edge for arm A and about 31 for arm B (descriptive, not a promise; the rate itself may drift as pairs are added). The B1 part 2 band is already determined at too weak to decide.

## Pre-registration

Plan, classes, acceptance rule, seeds (power 2026120868, bootstrap 2026120870, difference 2026120871) and band rules were frozen in `data/derived/pairs_more/frozen.json` and committed in 664001a before any alignment or power trial. Plan hash `94db01f1b5bd6de78e6619ba71edac59b83b04d6ee526833df73b4a0162f3f88`. The R1 check, restating the 17 old pairs with the same code, reproduced the earlier counts (B3 39/68 and 103/204; B1 part 2 3/68 and 10/204): passed.

## Fetch

20 works, 15,095 Page: pages, none missing, by the MediaWiki API with curl, 6 s apart, a generic User-Agent, TLS verification on; every request is in `data/raw/pairs_more.fetched.tsv`. The manifest sizes (API `length`, 14,114,825) undercounted real wikitext: 15,432,972 UTF-8 bytes of wikitext (19,544,675 response bytes). Page quality is mostly levels 3 and 4 (proofread or validated), about 4% level 0.

## Drift of the new pairs (hyphen counted as one word)

| group | pairs | pooled events/10 words | median pair | share of pairs above 0.062 |
|---|---|---|---|---|
| new_primary | 14 | 0.0436 | 0.0476 | 0.214 |
| suspects | 5 | 0.0240 | 0.0299 | 0.000 |
| own_rows | 2 | 0.0696 | 0.0926 | 0.500 |
| M858_K | 6 | 0.1384 | 0.0241 | 0.167 |
| old_11 | 11 | 0.0264 | 0.0063 | 0.000 |
| restated_17 | 17 | 0.0847 | 0.0168 | 0.059 |
| restated_17_plus_primary | 31 | 0.0633 | 0.0293 | 0.129 |
| restated_17_plus_primary_and_suspects | 36 | 0.0561 | 0.0296 | 0.111 |

## Power by class (headline cell period/names/doi, 12 units per pair and target)

| class | target | arm A | arm B |
|---|---|---|---|
| new_primary | B3 | 13/56 = 0.232 (0.141 to 0.358), too weak to decide | 54/168 = 0.321 (0.232 to 0.405), too weak to decide |
| new_primary | B1_part2 | 4/56 = 0.071 (0.000 to 0.170), too weak to decide | 6/168 = 0.036 (0.006 to 0.076), too weak to decide |
| suspects | B3 | 11/20 = 0.550 (0.342 to 0.742), straddles too weak to decide / evidence against | 30/60 = 0.500 (0.377 to 0.633), straddles too weak to decide / evidence against |
| suspects | B1_part2 | 2/20 = 0.100 (0.000 to 0.301), too weak to decide | 2/60 = 0.033 (0.000 to 0.114), too weak to decide |
| primary_plus_suspects | B3 | 24/76 = 0.316 (0.210 to 0.427), too weak to decide | 84/228 = 0.368 (0.285 to 0.447), too weak to decide |
| primary_plus_suspects | B1_part2 | 6/76 = 0.079 (0.026 to 0.162), too weak to decide | 8/228 = 0.035 (0.013 to 0.068), too weak to decide |
| own row P09 | B3 / B1 part 2 | 1/12 and 0/12 (12 units) | not banded (one pair) |
| own row H01 | B3 / B1 part 2 | 8/12 and 1/12 (12 units) | not banded (one pair) |

New primary pairs minus the restated 17 (pair-clustered 95%):

- arm_A B3: -0.341 (-0.507 to -0.173), differs from zero
- arm_A B1_part2: +0.027 (-0.056 to +0.125), no difference found
- arm_B B3: -0.183 (-0.317 to -0.045), differs from zero
- arm_B B1_part2: -0.013 (-0.056 to +0.031), no difference found

## Per pair

| pair | work | year | class | share in runs | body words | events/10 words (h1) | B3 rate arm B |
|---|---|---|---|---|---|---|---|
| P01 | Pride and Prejudice, by Jane Austen | 1813 | primary | 0.986 | 122514 | 0.0534 | 0.417 |
| P02 | Ivanhoe, by Walter Scott | 1820 | primary | 0.984 | 180261 | 0.0459 | 0.083 |
| P03 | The Wanderer, by Fanny Burney | 1814 | same_printing_suspect | 0.996 | 325953 | 0.0113 | 0.333 |
| P04 | The Last of the Mohicans, by James Fenimore Cooper | 1826 | primary | 0.968 | 147256 | 0.0958 | 0.250 |
| P05 | The Private Memoirs and Confessions of a Justified Sinner, by James Hogg | 1824 | same_printing_suspect | 0.991 | 84307 | 0.0312 | 0.417 |
| P06 | Nightmare Abbey, by Thomas Love Peacock | 1818 | same_printing_suspect | 0.987 | 26834 | 0.0224 | 0.500 |
| P07 | Table-Talk, by William Hazlitt | 1821 | primary | 0.973 | 153084 | 0.0261 | 0.083 |
| P08 | Confessions of an English Opium-Eater, by Thomas De Quincey | 1823 | primary | 0.990 | 36497 | 0.0416 | 0.417 |
| P09 | The Pioneers, by James Fenimore Cooper | 1823 | own_row | 0.929 | 80981 | 0.1558 | 0.083 |
| P10 | Emma, by Jane Austen | 1816 | primary | 0.997 | 160428 | 0.0105 | 0.500 |
| P11 | Mansfield Park, by Jane Austen | 1814 | same_printing_suspect | 0.989 | 160596 | 0.0433 | 0.750 |
| P12 | Persuasion, by Jane Austen | 1818 | primary | 0.991 | 83433 | 0.0431 | 0.250 |
| P13 | Northanger Abbey, by Jane Austen | 1818 | primary | 0.989 | 77591 | 0.0492 | 0.333 |
| P14 | Sense and Sensibility, by Jane Austen | 1811 | primary | 0.991 | 118332 | 0.0293 | 0.500 |
| P15 | The Lady of the Lake, by Walter Scott | 1810 | primary | 0.792 | 59765 | 0.0686 | 0.000 |
| P16 | Lalla Rookh, by Thomas Moore | 1817 | primary | 0.967 | 56921 | 0.0755 | 0.417 |
| P17 | Characters of Shakespear's Plays, by William Hazlitt | 1817 | same_printing_suspect | 0.985 | 81154 | 0.0299 | 0.500 |
| P18 | Old Mortality, by Walter Scott | 1816 | primary | 0.978 | 159910 | 0.0607 | 0.250 |
| P19 | The Last Man, by Mary Shelley | 1826 | primary | 0.997 | 175673 | 0.0083 | 0.417 |
| P20 | Headlong Hall, by Thomas Love Peacock | 1816 | primary | 0.980 | 27168 | 0.0493 | 0.583 |
| H01 | Narrative of a Journey to the Shores of the Polar Sea, 1819-22, by John Franklin | 1824 | own_row | 0.982 | 173247 | 0.0293 | 0.667 |

## Deviations and cautions

- The first fetch with urllib failed repeatedly (IncompleteRead through the proxy); it was stopped and resumed with curl. Finished batches were kept, no page was fetched twice by design, and the log shows retries.
- Wikisource text is proofread from OCR, not retyped; the 5 suspect pairs may be two keyings of one printing, which is why they stay in their own row and the primary row excludes them.
- Franklin (H01) was aligned and accepted but kept as an own row, as instructed. The Pioneers (P09) drifts most (0.156) and is kept as an own row.
- The pairs-needed figure is a plain normal-approximation estimate from the pair spread, not a frozen decision rule.
- Wikimedia asks for contact details in the User-Agent; the project sends none.

---

Phase 1 report, kept unchanged:

# More keyed edition pairs printed 1800-1830: candidates and a download manifest (phase 1)

## Where we landed

- **21 new candidate pairs, which with the 17 already measured make 38** (the brief asks for 30 or more). 20 need a fetch from Wikisource; 1 sits wholly inside the held Gutenberg collection. These are candidates: the acceptance rule (70% of the period body in aligned runs, 20,000 aligned words, one pair per work) will drop some, and about five of the 20 may be two keyings of one printing (see the table). With the 17 and a 25% loss the count is still about 30.
- **The fetch:** 20 Wikisource works, 15,095 Page: namespace pages, **14,114,825 bytes** of wikitext by the API's own page lengths (14.1 MB), about 353 API requests at 6 s apart (about 30 minutes). Terms: CC BY-SA 4.0 for the transcriptions; the printed books are public domain. The Gutenberg copies are held, so they cost nothing.
- **Where the pairs came from.** Held Gutenberg alone gave almost nothing new: phase 1 of M8.58 found three real pairs there and a wider screen now (every held book of 20,000 words or more, imprint year in its opening, read 2026-12-08) adds one candidate (Franklin's Narrative). The supply is Wikisource, which has proofread transcriptions of dated first editions made from page scans. The Internet Archive and the Library of Congress hold more 1800-1830 printings, but as uncorrected OCR, which is the O stratum of `results/pairs_1800_1830.md` and not keyed.
- **Size is wikitext, not final text.** The 'exact size' is the sum of the MediaWiki `length` of the Page: pages of each named scan, which is what a fetch would return before JSON overhead. The Wikisource text is human-proofread from OCR, the same kind of keying as Gutenberg's (not retyped); per-page proofreading quality was not read.

## What the screen read

- Gutenberg catalog: 73,295 books; 53,574 of 20,000 words or more. The imprint screen (`screen`) had read **53,083** of them when this report was written (the job finished; the other 491 books could not be opened or had no body). 2,081 showed a year 1800-1830 next to imprint words in the first 9,000 characters (most are false: French and Italian books with Roman-numeral years, birth years); 236 passed the stricter imprint test and have a same-author, similar-title sibling in the catalog; 12 of those have 5-word-sequence containment of 0.5 or more in the union of their siblings. By eye: one is a candidate (Franklin's Narrative, H01); the others are Victorian books with a year in the opening (Mopsa the Fairy, Goblin Market, Macaulay's Essays, Webster for Young Americans, an extract book), volume splits of one printing (Falkland, Peter Wilkins, Candide, Silius Italicus, already excluded in M8.58), a book of 1825 whose sibling is not a copy (Tales of the Wild and the Wonderful), or The Spy (Cooper), whose sibling is an extract.
- **Not covered:** the rest of the Gutenberg screen (about a third), a title-by-title search of Wikisource beyond the 93 works queried (52 roots read, 38 with Index pages), the Wright I volumes (1774-1850; the IU repository the project uses has only 1851-1875), A Celebration of Women Writers (University of Pennsylvania, keyed from period editions; not looked at), the Oxford Text Archive. Anything behind a sign-in is left to fetch by hand; none was touched.

## The candidate pairs

| Id | Work | Printing | Wikisource scan (Index pages) | Page: pages | Bytes | Gutenberg copy (held) | Words | Relation |
|---|---|---|---|---|---|---|---|---|
| P01 | Pride and Prejudice, by Jane Austen | 1813 | Jane Austen, Pride and Prejudice (1st ed, 1813, vol 1).pdf; Jane Austen, Pride and Prejudice (1st ed, 1813, vol 2).pdf; Jane Austen, Pride and Prejudice (1st ed, 1813, vol 3).pdf | 906 | 723,200 | 1342 | 127,331 | first edition 1813 against Gutenberg 1342 (a later, illustrated edition); the 1817 third edition is on Wikisource too (alternate, not counted) |
| P02 | Ivanhoe, by Walter Scott | 1820 | Ivanhoe (1820 Volume 1).pdf; Ivanhoe (1820 Volume 2).pdf; Ivanhoe (1820 Volume 3).pdf | 1,086 | 1,061,040 | 82 | 193,369 | first edition 1820 against Gutenberg 82 (later edition with notes); Gutenberg 63194 is a second later copy |
| P03 | The Wanderer, by Fanny Burney | 1814 | The Wanderer (1814 Volume 1).pdf; The Wanderer (1814 Volume 2).pdf; The Wanderer (1814 Volume 3).pdf; The Wanderer (1814 Volume 4).pdf; The Wanderer (1814 Volume 5).pdf | 2,190 | 1,936,490 | 37437, 37438, 37439, 37440, 37441 | 326,655 | first edition 1814; the five Gutenberg volumes may transcribe the same printing (two keyings of one edition: a floor on transcription drift, not an edition pair); check at alignment |
| P04 | The Last of the Mohicans, by James Fenimore Cooper | 1826 | The last of the Mohicans (1826 Volume 1).djvu; The last of the Mohicans (1826 Volume 2).djvu; The last of the Mohicans (1826 Volume 3).djvu | 898 | 905,829 | 940, 27681 | 148,562 | London edition of 1826 (J. Miller) against two later Gutenberg copies |
| P05 | The Private Memoirs and Confessions of a Justified Sinner, by James Hogg | 1824 | The private memoirs and confessions of a justified sinner (IA privatememoirsco00hoggrich).pdf | 406 | 487,315 | 2276 | 84,134 | 1824 printing against the Gutenberg copy (its edition not stated in the opening); may be the same text |
| P06 | Nightmare Abbey, by Thomas Love Peacock | 1818 | Nightmare Abbey (1818).djvu | 235 | 174,735 | 9909 | 27,408 | first edition 1818; Gutenberg 9909 states 1818 in its opening, so it may be the same printing |
| P07 | Table-Talk, by William Hazlitt | 1821 | Table-Talk (1821).djvu; Table-Talk, vol. 2 (1822).djvu | 836 | 966,096 | 3020 | 157,309 | volume 1 of 1821 and volume 2 of 1822 against Gutenberg 3020 (a later edition) |
| P08 | Confessions of an English Opium-Eater, by Thomas De Quincey | 1823 | Confessions of an English opium-eater (IA confessionsofeng00dequrich).pdf | 222 | 237,634 | 2040 | 38,566 | second edition of 1823 against Gutenberg 2040 (the London Magazine text of 1821, shorter) |
| P09 | The Pioneers, by James Fenimore Cooper | 1823 | Pioneersorsource01cooprich.djvu | 294 | 472,316 | 2275 | 172,360 | 1823 scan against Gutenberg 2275; only 472,316 bytes of Page: wikitext, under half the Gutenberg text's size: may be a partly transcribed first volume |
| P10 | Emma, by Jane Austen | 1816 | Austen - Emma, vol. I, 1816.djvu; Austen - Emma, vol. II, 1816.djvu; Austen - Emma, vol. III, 1816.djvu | 1,082 | 926,243 | 158 | 160,536 | first edition 1816 against Gutenberg 158 |
| P11 | Mansfield Park, by Jane Austen | 1814 | Austen - Mansfield Park, vol. I, 1814.djvu; Austen - Mansfield Park, vol. II, 1814.djvu; Austen - Mansfield Park, vol. III, 1814.djvu | 1,050 | 923,245 | 141 | 160,086 | first edition 1814 against Gutenberg 141 (its opening gives 1814 in a heading; edition not stated) |
| P12 | Persuasion, by Jane Austen | 1818 | Austen - Northanger Abbey. Persuasion, vol. III, 1818.djvu; Austen - Northanger Abbey. Persuasion, vol. IV, 1818.djvu | 608 | 478,100 | 105 | 83,380 | first edition 1818 (vols III-IV of the joint scan) against Gutenberg 105 |
| P13 | Northanger Abbey, by Jane Austen | 1818 | Austen - Northanger Abbey. Persuasion, vol. I, 1818.djvu; Austen - Northanger Abbey. Persuasion, vol. II, 1818.djvu | 674 | 474,870 | 121 | 77,539 | first edition 1818 (vols I-II of the joint scan) against Gutenberg 121 |
| P14 | Sense and Sensibility, by Jane Austen | 1811 | Austen - Sense and Sensibility, vol. I, 1811.djvu; Austen - Sense and Sensibility, vol. II, 1811.djvu; Austen - Sense and Sensibility, vol. III, 1811.djvu | 934 | 727,096 | 161, 21839 | 119,686 | first edition 1811 against Gutenberg 21839 (1896 illustrated) and 161 (edition not stated) |
| P15 | The Lady of the Lake, by Walter Scott | 1810 | The Lady of the Lake - Scott (1810).djvu | 456 | 431,315 | 3011, 28287 | 76,947 | eighth edition 1810 (with Scott's notes) against two later school editions |
| P16 | Lalla Rookh, by Thomas Moore | 1817 | Lalla Rookh - Moore - 1817.djvu | 422 | 444,768 | 76794 | 74,530 | first edition 1817 against Gutenberg 76794 (edition not stated) |
| P17 | Characters of Shakespear's Plays, by William Hazlitt | 1817 | William Hazlitt - Characters of Shakespear's Plays (1817).djvu | 388 | 531,098 | 5085 | 85,539 | 1817 edition against Gutenberg 5085, which carries an 1817 title-page line and a modern introduction: may be the same printing |
| P18 | Old Mortality, by Walter Scott | 1816 | Tales of my landlord (Volume 2).djvu; Tales of my landlord (Volume 3).djvu; Tales of my landlord (Volume 4).djvu | 1,082 | 994,858 | 6941 | 180,917 | Tales of my Landlord, first series, volumes 2-4 of 1816 (volume 1 is The Black Dwarf, left out) against Gutenberg 6941 (a later edition with notes); which volumes hold Old Mortality is read from the novel's length, to be confirmed at alignment |
| P19 | The Last Man, by Mary Shelley | 1826 | The last man (Second Edition 1826 Volume 1).djvu; The last man (Second Edition 1826 Volume 2).djvu; The last man (Second Edition 1826 Volume 3).djvu | 1,096 | 1,036,996 | 18247 | 175,643 | second edition 1826 (identical to the first apart from the title page, per Wikisource) against Gutenberg 18247 |
| P20 | Headlong Hall, by Thomas Love Peacock | 1816 | Headlong Hall - Peacock (1816).djvu | 230 | 181,581 | 12803 | 29,143 | first edition 1816 against Gutenberg 12803 (edition not stated) |
| H01 | Narrative of a Journey to the Shores of the Polar Sea, 1819-22, by John Franklin | 1824 | held Gutenberg [18979, 18985] | 0 (held) | 0 | [13518] | 173,345 | Gutenberg 18979 and 18985 print 'MDCCCXXIV' on their title pages (two volumes, 1824); the sibling 13518 (173,345 words) is a different Gutenberg book of the same work; its edition is not read; containment of the 1824 volumes in it is 0.96; an alignment may show the same printing |

Total to fetch: 15,095 pages, 14,114,825 bytes, 353 requests. Bytes per Gutenberg word is 5.5 to 6.4 for every pair but The Pioneers (2.7: the scan is a partly transcribed volume; kept in the list, expect it to fail the 70% rule).

## Looked at and left out

| Item | Why |
|---|---|
| Hobomok (1824, 316,543 bytes) and Records of Woman (1828, 248,891 bytes), Wikisource | no held Gutenberg copy |
| Guy Mannering 1815, Rob Roy 1818, Kenilworth 1821, The Monastery 1820, Wikisource | root pages name no scan the API could resolve (some marked incomplete); worth a second look by hand |
| The Bride of Lammermoor 1819, Wikisource | four index pages that do not map cleanly onto volumes; left for a hand check |
| The Life of George Washington (Marshall), Wikisource | marked incomplete (volume 1 only) |
| Poems, by William Wordsworth (1815), Wikisource, 2 volumes, 814,129 bytes of Page: wikitext | no held Gutenberg book of the 1815 collection (8824 is the 1807 Poems in Two Volumes, 8905 and 8912 are Lyrical Ballads of 1800) |
| Castle Rackrent, Wikisource (root dated 1800) | its scan is the 1895 Macmillan edition, not a period printing |
| Keats, poems published in 1820, Wikisource | its scan is the 1909 Robertson edition |
| Marmion, Wikisource | its scan is the 1889 Bayne edition |
| Marriage (Ferrier, 1818), Wikisource | no scan named; text of unknown source |
| An Essay on the Principle of Population, Wikisource (1798) | printed before 1800 |
| Pride and Prejudice (1817), Wikisource | same work as P01; kept as the alternate edition (715,066 bytes), not counted |
| Gutenberg French Voltaire volumes of 1829 (4647 Zadig, 4650 Candide, 4651 L'Ingenu and others) | French; 4650 is a volume of Beuchot's 1829 Oeuvres with its imprint, and its sibling copies are modern; held, not counted, listed as a reserve for a language-free stratum |

## What the manifest covers

`data/raw/pairs_more.planned_manifest.tsv` lists 20 fetches, one per work, from `en.wikisource.org` through the MediaWiki API (`action=query&prop=revisions&rvprop=content`, 50 titles per request, at least 6 s between requests, generic User-Agent, TLS verification on, no personal details): 15,095 pages, 14,114,825 bytes. Nothing else needs a download. The phase 2 brief is to align each pair, apply the acceptance rule, add the accepted pairs to the keyed 1800-1849 row and rerun the power trials as in `results/pairs_1800_1830.md`.

Two cautions for phase 2: Wikimedia's etiquette asks for contact details in the User-Agent, which the project does not send, and the API answered 429 to bursts in this phase (6 s spacing worked); and several Wikisource transcriptions may match their Gutenberg copy so closely (two keyings of one printing) that they measure transcription drift only, which the report should keep as its own row.

## Method and files

`beale/m868_pairs_more.py` (`screen`, `siblings`, `web`, `web2`, `wsdetail`, `wspages`, `manifest`, `report`). Requests: Wikisource search and page-info queries only, 6 s apart; no book text was downloaded. Data: `data/derived/pairs_more/` (screen rows, siblings, probe and page-length tables, logs); `results/pairs_more.json`; `data/raw/pairs_more.planned_manifest.tsv`; catalog row S81.

