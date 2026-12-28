# Where each number in the video comes from

One row per claim, in the order of the script. The first table was made for the 11-minute video, retired on December 27, 2026; the films repeat most of its claims. The second adds what only the films (2 and 30 minutes) say or show. "Page" is `reports/artifact/beale_template.html`, the source of the published page. "Checked" says how the figure was confirmed for the video: **recomputed** means `make_data.py` or a one-off run worked it out again from the ciphers; **read** means it was compared with the report by eye.

| Scene | What is said or shown | Source | Checked |
|---|---|---|---|
| open | 2,921 lb of gold, 5,100 lb of silver, $13,000 in jewels | Page, table of the two deposits (gold 1,014 + 1,907; silver 3,812 + 1,288), from Cipher 2's own text | read |
| open | Family house in Bedford, the book from my dad | Page, opening | read |
| legend | 1820, 1822, 1845, 1862, 1885; about thirty companions | Page, "The story"; the pamphlet | read |
| legend | Fifty cents, more than three times the usual price | Page: 90 American pamphlets of 1875–92 at the Library of Congress, middle price 15 cents | read |
| three | 520, 763 and 618 numbers | `reports/artifact/beale_data.json` | recomputed |
| book | 115 "instituted", 73 "hold", 24 "another" | Beale's numbering of the Declaration, `beale/doi.py` | recomputed |
| slips | 759 of 763 right with Beale's numbering; 448 with a plain count | `results/M1_report.md` section 3 | recomputed |
| alphabet | 17 letters in order from the 188th number | `results/M5_report.md` | recomputed |
| alphabet | Jim Gillogly, 1980 | `results/M5_report.md`; page, credits | read |
| alphabet | Seventeen letters in order by luck: less than once in 10 million, the cautious figure | Page, "The alphabet": any 17 letters in order, whatever their spread | read |
| pieces | 34% against 13% | Page, caption of the alphabet-walk figure | recomputed |
| pieces | 363 numberings, one stands out | `results/b1_numbering_tail.json` (z 10.0, next best 3.2); H305 | recomputed |
| pieces | Looks like running through the alphabet, not a message | An inference, not a rated claim. `results/lapse_models.md`: a planned alphabet and a long lapse cannot be told apart | read |
| short | 20,000 simulated lists, average 1,231 letters, none fit | `results/M7_report.md` section 6; `results/capacity_abbrev.md` (1,231 is spoken as "twelve hundred and thirty") | read |
| short | The tight list, 586 letters, fits 98% of the time | `results/capacity_abbrev.md`: P(fit) = 0.976, county named once per two men, first names abbreviated | read |
| tidy | 47 and 2 repeated pairs | `results/M7_report.md` section 1 | recomputed |
| tidy | Likeness to the number before: 0.05 and 0.62 | Lag-1 serial correlation 0.045 and 0.622, `results/M2_report.md` | recomputed |
| tidy | The inventing model matches 22 of 23; ordinary encoders miss 5 to 7 | `results/B3_fabrication_model.md`; `results/final_verdict.md` | read |
| tidy | A careful, pair-avoiding encoder cannot be ruled out | `results/acceptance_rule.md`, rating of "B3 is invented numbers" | read |
| search | More than 70,000 books | `results/final_verdict.md`: 61,379 English books and about 12,000 others | read |
| search | Scans of more than 74,000 more | Page, opening | read |
| search | The hidden Declaration is found at the exact word | `results/M6_calibration.json` (z 13.57 at word 50,001) | recomputed |
| search | The usual count misses a key hidden in *Moby-Dick* | Page, figure "The hyphen problem" | read |
| search | 2,957 alarms, all explained | `results/scan_triage.md` | read |
| method | 80% and 50% lines | `results/acceptance_rule.md` | read |
| method | About 300 ideas: roughly a third ruled out, about a fifth evidence against, more than a third too weak | `results/hypothesis_ledger.json`: 299 rows, 96, 57 and 116 (the other 30 rows have another status, mostly "done": groundwork, not a verdict on an idea) | recomputed |
| limits | Most of the most-read books of 1822 | `results/coverage_estimate.md`: 12 to 15 of the 15 most reprinted | read |
| limits | 10 of 200 Virginia titles | `results/final_verdict.md`, coverage table | read |
| limits | 37% for Cipher 3 and 4% for the rest of Cipher 1 | `results/final_verdict.md`: a slipped key on an edition printed up to 1849, 0.37 and 0.04 (`results/pairs_phase3.md`) | read |
| letters | 54 American writers of the period | `results/stylometry.md`, the pool | read |
| letters | The narrator is closest 97 times in 100 | `results/stylometry.md`: ranked first in 97 of 100 draws. 52 of the 54 writers were in that ranking | read |
| letters | **Out of date since 2026-12-28:** "I rate that moderate, not strong" (26:28) and "in the pamphlet author's own wording. Moderate." (28:11). Now weak for who wrote them, moderate only for wording later than 1822. Change at the next redraw | `reviews/2026-12-style/result.md` | to change |
| letters | Distances and the 0.55 line | Page, figure "How alike two passages are"; `results/stylometry.md` | read |
| letters | Five words still rare in 1822: *stampeding*, *grizzlies*, *reliable*, *financially*, *improvised*. The verb *stampede* is on record from 1823 | `results/anachronism.json`, `results/anachronism_sensitivity.md` | read |
| letters | No gold mined there until 1858 | Page (Hollister, 1867); `results/provenance_m818.md` | read |
| letters | 51 pieces of writing of the time: 33 with no late word, 15 with one, 2 with two, 1 with three; the letters have five | `results/anachronism.json` | recomputed |
| verdict | Certain, very strong, moderate, weak, can't decide | `results/acceptance_rule.md` and the page's verdict | read |
| mind | What would change my mind | Page, same heading | read |

## The 2-minute and 30-minute versions

Claims already in the table above are not repeated. "Scene" is the scene id in `script_long.md`; the 2-minute script uses a selection of the same claims.

| Scene | What is said or shown | Source | Checked |
|---|---|---|---|
| night, dig | Spring 1899: two lanterns, ten-minute turns, six hours, a hole six feet deep and a little larger than a grave; the pick hits a hollow-sounding rock with two minutes of Clayton's turn left; he will not give up his turn | George L. Hart Sr.'s typescript (NSA document 656779) | read |
| dig | Nothing under the rock; the reader then points two feet to the left, under the tree ("You got over too far"); Clayton comes back a week or two later with dynamite | The same typescript | read |
| dig | "get a pick and shovel, strike for Buford's, dig, grow rich, or starve" | A Lynchburg paper of 1885 in Ron Gervais's transcription. The original page has not been seen | read |
| dig | The colonel (over 150,000 miles; coal), the bulldozer (guards; a car), the programmer (a year, $20,000, a 24-foot shaft), the graveyard of 1983 (a coffin handle, bones, an arrest), Mel Fisher in 1989 (mud; said to have said it was moved) | Page, Appendix C, 22 entries; `research_notes/Prior Beale cipher research/digs.md` | read |
| page | Dynamite, a bulldozer, a backhoe in a graveyard | The same entries | read |
| page, alpha | The run as read out: A B C D E F G H I I J K L M M N O | Cipher 1, numbers 188 to 204, with Beale's numbering | recomputed |
| box, gold, key | Morriss's portrait of Beale, the iron box, the June 1832 key, 1845, the sweet potatoes, the unnamed friend of 1862, "I thought I had the key to the whole" | The pamphlet, 1885 | read |
| experts | Friedman's private view, Yardley's doubt, Hammer in 1970 ("for real"), Gillogly in 1980 | Page, credits; `results/M5_report.md` | read |
| experts, alpha | Gillogly's string: A B F D E F G H I I J K L M M N O H P P | `results/M5_report.md` | recomputed |
| alpha | With a correct count the run falls apart ("obfdetahtipklmmnh") | One-off run with a plain count | recomputed |
| alpha | Two more runs near the top of the page, from the 44th and the 84th numbers | One-off run with Beale's numbering | recomputed |
| count | He counted "self-evident" as two words, skipped some words and wrote one marker twice | `results/M1_report.md` | read |
| fake | The 17 numbers of the run and the words they stand for | `make_film_data.py` | recomputed |
| walk | 34% (65 of 194) and 13% (38 of 304): a letter followed by itself or the next one | Pairs where both numbers decode, first 206 numbers against the rest | recomputed |
| list | 618 numbers for about thirty men is about twenty each; the made-up example has 29 letters | Arithmetic | recomputed |
| digits | Twenty random digits contain a double 86% of the time | 1 − 0.9¹⁹ | recomputed |
| digits | 835 people; the typical person repeats a digit about a fifth as often as chance | `results/human_random.md` (median log-odds −1.67) | read |
| digits | Neighbors with the same last digit: 28 on page three against about 62; page two shows the same habit, less strongly (58 against 77 to 81) | `results/human_random.md` | recomputed |
| digits | Hammer's kind of test also calls made-up numbers "not random" | `results/hammer_replication.md` | read |
| shapes | The line drawings are the two ciphers, number by number, in order | `film_data.js` | recomputed |
| solve | The first 43 numbers of page three are all different; the invented sentence fixes 181 of 618; 317 is the first number and comes back at the 57th place | `film_data.js` | recomputed |
| solve | A website sells the location for £2.4 million | Page, Appendix C, Pilgrim entry. The site is not named in the video | read |
| library | Most alarms were books in other scripts with a page or two of English (2,840 of 2,957); most of the rest were lists (72) | `results/scan_triage.md` | read |
| future | About 800 different words in the letters | `results/anachronism.md`: 794 word types | read |
| rest (short film) | The first notice of Morriss at a Lynchburg tavern or hotel that anyone has found is from 1823; the story opens there in January 1820 | `results/newspapers.md` (H211: the Lynchburg *Virginian*, September 26, 1823); the pamphlet, 1885 | read |
| record | The first notice of Morriss there that anyone has found is from 1823 | `results/newspapers.md` (H211: the Lynchburg *Virginian*, September 26, 1823) | read |
| record | An American trading party of 26 arrested by the Spanish in June 1817 (Chouteau and De Mun) | Page; `results/provenance_m818.md` | read |
| record | Rumors of gold near Pike's Peak, no mining until 1858 | Page; `results/provenance_m818.md` | read |
| market | 1869 *Frank Leslie's*, 1873 *Southern Magazine*, 1879 *Potter's American Monthly*: stories with a treasure cipher, all solved at the end | `research_notes/Beale pamphlet in its own time/newspapers_before_1880.md`, `handoff_to_coordinator.md` | read |
| market | *The Sun*, December 23, 1883, told as true; *Corning Journal*, January 10, 1884, "a pretty thin hoax"; a Virginia paper in May 1884 | The same two notes | read |
| market | "One thing I haven't found in anything earlier" | The first publication found so far that presents a treasure cipher as real and leaves it for the buyer to solve. A claim about the search, not about everything ever printed | read |
| story | The likeliest story | Labeled on screen, throughout, as "the likeliest story, not proven" | read |
| story | 50 cents, then advertised for 10 the next year | Page | read |
| mind | The rules were frozen on December 4, 2026, before the results of the big search | `results/acceptance_rule.md` | read |
| mind | Two copies of the 1885 printing are reported to survive | Page | read |
| end | Clayton Hart kept at it until he died in 1949; the brothers tried the Constitution, Shakespeare and the Declaration, forward and backward | George Hart's typescript; `results/appendix_claims_audit.md` | read |

## The pictures of the time

Sixteen real prints, maps and photographs lie on the desk. Source S91; every record page, maker and rights statement is in `data/raw/period_photos.planned_manifest.tsv` and `data/licenses/sources/period_photos_rights.md`. Each was opened and compared with its record. Nothing in them was changed: `make_prints.py` trims scanner edges, turns two book pictures upright and makes them smaller; the film adds its lamp light and camera angle.

| Scene | Picture | What the record says | What it does not show |
|---|---|---|---|
| key | Canal basin at Lynchburg (P08) | Wood engraving, September 1857 | The town of 1820 or 1862. The caption gives 1857 |
| gold | La Ciudad de Santa Fe (P14) | Engraving of 1846–47, from Lt. Abert's report | The Santa Fe of 1817–1822. No view that early was found |
| gold, short hook | View of the Peaks of Otter (P03) | Color print by the Raus after Edward Beyer, 1858 | The hills before the railroad |
| gold | Map of Bedford County (P10) | Confederate Engineer Bureau, 1864. It names "Buford Dep." and, twice, "Buford's" | Which "Buford's" was the tavern. The film does not say |
| dig | Perspective map of Bedford City (P09) | Drawn in 1891 | The dig of 1899, eight years later |
| experts | William Friedman, two photographs (P01, P02) | Harris & Ewing, 1921–24 and May 1924. The Library of Congress added the name on P02 in 2022 | Friedman at work on Beale, in the 1940s. The caption says about twenty years before |
| experts | A Univac 1106 room (P25) | U.S. Army Natick, September 25, 1973 | Carl Hammer's machine, a Univac 1108. The caption says so |
| record | Santa Fe, two photographs (P15, P16) | Timothy O'Sullivan, 1873 | The town of 1817 |
| record | "Busted, By Thunder!" (P17) | Richardson, *Beyond the Mississippi*, 1867, page 166, telling of 1859 | A scene drawn on the spot |
| market | The Sun's building (P22) | *King's Handbook of New York City*, 1893, page 613. The paper had been there since 1868 | The building in 1883, the year of the story |
| market | Corning, N.Y. (P23) | Drawn in 1882 | |
| market, short hook | Main Street, Lynchburg (P05) | *Sketch Book of Lynchburg*, 1887, page 55 | The street in 1885 |
| story | Lynchburg from White Rock (P07) | The same book, page 19 | |
| close | View from the Peak of Otter (P04) | Color print by the Raus after Edward Beyer, 1857 | |

No picture that could be used and trusted was found of the Hart brothers, James Ward, Robert Morriss, Carl Hammer or James Gillogly, so none is shown.

Drawn from imagination, and never presented as a record: every other face, room, landscape and coat. The relief in the views of Bedford County is real (USGS 3DEP), as are its streams and railroads (OpenStreetMap).
