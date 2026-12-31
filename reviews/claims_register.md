# Claims register

Every public claim, how it was attacked, and how much I trust it. Each review adds to this file and goes deeper instead of repeating. Newest review: 2026-12-28 (style claim tested the same day, folder `2026-12-style`).

## Corrections needed

| # | What the page or films said before this review | What is wrong | Say instead |
|---|---|---|---|
| 1 | *Stampede* as a verb is "first recorded in 1847"; the noun about 1834; "twenty-five years after the date on the letter" (page, both films) | I relied on the first OED (1901–19). The current OED's earliest record is a **verb in 1823**, in the Austin Papers ([Mashed Radish, citing the OED](https://mashedradish.com/2015/09/29/stampede/); [Etymonline](https://www.etymonline.com/word/stampede)). Merriam-Webster has the [noun in 1828 and the transitive verb in 1838](https://www.merriam-webster.com/dictionary/stampede) | "The verb is on record from 1823, a year after the letter's date, and in the letters' sense (to stampede animals) from 1838." It is no longer strong evidence |
| 2 | *Objective point* is "first recorded in 1863, when it was called slang" | Halleck's *Elements of Military Art and Science*, copyright 1846, defines "objective points, or points to which the operations are directed" ([Gutenberg 16170](https://www.gutenberg.org/files/16170/16170.txt), 1862 third edition). My own book count said 1849, and a *Monthly Magazine* hit of 1832–34 was left unchecked (`results/provenance_m818.md`) | "A military term, in American print by the 1840s; called slang in its general sense in 1863" |
| 3 | Cipher 3 "leans toward invented numbers" (weak); "every model of a genuine encoder I could build fails 5 to 7" of 23 checks; "nobody has described" a cipher that gives its statistics | Both sentences conflict with my own H064, where a pair-avoiding encoder passes the joint check. A new rival, the same encoder counting **letters** instead of words, failed only 1 of 23 in a pilot and 2 on the full corpus, no more than the best inventor model | Rating **stays weak** (see "Correction to this review"). Narrow the two sentences: ordinary encoders fail 5 to 7; a careful pair-avoiding one passes the joint check |
| 4 | Next-best numbering for Cipher 1 is z 4.0 | That scan's code was never committed. The frozen rerun gives 3.15 (`results/b1_numbering_tail.json`) | z 3.15 (first 206 numbers) |
| 5 | The A-to-O run is "at most about once in 230 trillion tries" | Correct for 17 rising letters with at least 15 different ones, a definition set after seeing the run. Any 17 rising letters: about 1 in 15 million | Keep the figure and say the definition came afterward, or use 1 in 15 million. Still far beyond luck |
| 6 | *Improvised* in the letters' sense is "first recorded in the 1850s" (page text, word timeline, glossary, claims table; planned lines in the half-hour film) | The first OED's 1850s date is for the verb. Carlyle's *The French Revolution* (1837) already uses the adjective this way: jurors with loaded pistols and "some improvised luncheon by way of meal", and a chapter called "The Improvised Commune" ([text, page 10 of 16](https://www.fulltextarchive.com/book/The-French-Revolution-A-History/10/)). Read in a modern online text, not the 1837 printing; the first OED cites the same book and year for the adjective. The verb in its older sense, composing on the spot, goes back to [1788](https://www.merriam-webster.com/dictionary/improvise) | "In print in the letters' sense by 1837, fifteen years after the letter's date." The word is still late, by less. Say "earliest I have found", not "first recorded": I could not read the current OED entry |
| 7 | "Three late words", after setting aside *grizzlies* and *financially* because dictionaries have them in print before 1822 | I applied that rule to two words of the letters only. The same rule removes *reliable* ([1569](https://www.merriam-webster.com/dictionary/reliable)) and *improvised* (verb 1788), leaving *stampeding*, a year late. It would also remove most late words in the 1880s passages, which I never corrected (see "Word dates") | Use the count as it was calibrated: five words that were rare in print in 1822 and common later, against at most three in any of 51 genuine passages. Do not call them words that did not exist |
| 8 | "The letters as printed are the pamphlet author's wording": moderate (page, half-hour film) | Two claims in one. The style half fails on the right comparison: invented letters inside a novel look no more like their author's narrative than real letters look like their editor's (`2026-12-style/result.md`). The vocabulary half only dates the wording | Split it. "The letters' wording is later than 1822": moderate. "The pamphlet's author wrote or rewrote them": weak |

## Register

| Claim | Attack | Result | Confidence |
|---|---|---|---|
| Cipher 2 is a real message on the Declaration | Decode rerun on a clean clone | 759 of 763, same four misses | Certain |
| Cipher 1's first part was built with Beale's numbered Declaration | New null, no project analysis code: slide the numbered text through all 1,311 other positions. Repeated with the famous run removed (`2026-12/b1_slide_check.py`) | Rank 1 of 1,312 (z 8.1); without the run still rank 1 (z 5.7). Whole cipher without the run: rank 2 (z 3.5) | Very strong. Does not rest on one run |
| Cipher 1 changes at about number 207 | Same null on 207–520 | z 0.0, rank 693. The split was still chosen after looking | Strong |
| Cipher 3 is invented numbers | A rival with a letter-numbered key, rerun by a frozen plan on the full corpus (M8.89). Then a recognizer trained to tell invented from genuine, tested on models it had never seen (M8.90, `results/recognizer.md`) | Neither can decide. M8.89 failed its power gate. The recognizer got 89 to 100% right on the models it was trained on, but 48% and 57% on two unseen inventors and 73% on one unseen encoder, so it knows my models, not invention. Its reading of Cipher 3 ("genuine") carries no weight | Weak, unchanged |
| The letters' wording is later than 1822 | Every word date rechecked; one dictionary rule applied to the letters and the comparison passages alike (`2026-12/word_dates_check.py`) | No single word proves it: four of the five late words were in print by 1822 and the fifth by 1823. The count of rare words holds: 5 of 797, above all 51 genuine passages. It says nothing about who wrote them: the pamphlet's narrator has 1 and 0 such words | Moderate, unchanged, but on the count alone |
| The narrator wrote or rewrote the letters | Two authorship methods, tried first on 25 books with invented letters and 26 with real ones, by a plan frozen beforehand (`2026-12-style/result.md`) | Neither tells the two kinds apart (best AUC 0.60, 0.75 needed). The pamphlet's two voices are more alike than in any of the 51 books, which I can't explain and which doesn't point to one writer | **Weak**, down from moderate |
| No key in the searched books | Not rerun: needs about 124 GB of sources | | As published |
| Cipher numbers are transcribed correctly | Checked by the new-developments review against Frostbyrne/beale-keysearch: Ciphers 1 and 3 identical | Holds | Strong |

## Word dates

"First recorded" dates in the first OED (1884-1928) were too late for all three words I leaned on. That is a fault of the source, so I stopped using single dates as evidence and tested the method instead.

One rule for everybody: is the base word in print by 1822, by Merriam-Webster's "First Known Use"?

| Late words in | In print by 1822 |
|---|---|
| Beale's letters | 4 of 5 |
| 1879-89 passages (40 drawn at random, 36 with a date) | 29 of 36 |
| Genuine 1816-31 passages (12 checked) | 12 of 12 |

- **"Late" in the book count means rare in 1822 and common later, not unknown in 1822.** That holds for the 1880s passages too, so finding older uses of the letters' words does not cancel the count.
- **The odds depend heavily on how many words are counted.** Five gives about 2,080 to 1 by the fitted model, three about 14 to 1, two about even, one about 6 to 1 the other way. Taking words off the letters alone is therefore not a fair test. The model-free figure for five is 31 to 1, and that is the one to quote.
- **Limits.** The base word is checked in any sense, so a new sense of an old word is missed. The check was made after the result was known. *Stampede* 1823 comes from the current OED as reported by Etymonline, *grizzlies* from Pike (1810); I could not open the current OED.

| Word | Earliest use found in the letters' sense | Earliest use of the word | Source |
|---|---|---|---|
| *stampeding* | 1838 | 1823 (verb) | [Merriam-Webster](https://www.merriam-webster.com/dictionary/stampede); [Etymonline](https://www.etymonline.com/word/stampede) |
| *improvised* | 1837 | 1788 (verb) | Carlyle; [Merriam-Webster](https://www.merriam-webster.com/dictionary/improvise) |
| *objective point* | 1846 (military) | same | Halleck. A *Monthly Magazine* use of 1832-34 is still unchecked |
| *reliable* | 1569 | 1569; "not common before 1850" | [Merriam-Webster](https://www.merriam-webster.com/dictionary/reliable); [Etymonline](https://www.etymonline.com/word/reliable) |
| *financially* | 1795 | 1795 | [Merriam-Webster](https://www.merriam-webster.com/dictionary/financially) |
| *grizzlies* | 1810 | 1810 | Pike, in the first OED |

## Cipher 3: the letter-numbered rival

### Correction to this review

The first version of this file recommended dropping the rating to "cannot decide" on the strength of the test below. **That recommendation is withdrawn.** The new-methods review reran it on the project's 31-book corpus with a plan frozen first (M8.89, H308, `results/letter_key_rerun.md` in PR 2). The comparison called ciphers made by the inventor models genuine almost every time: only 0 of 60 (plain) and 2 of 60 (extra habits) came out as invented. It cannot recognize invention when invention is planted, so it is no evidence for either side. The calibration below already showed this, and the review should have treated it as disqualifying: even the lowest 5% of invented ciphers scored for "genuine". On the full corpus the letter-key scanner fails 2 of 23 checks and the best inventor 2, so that rival is not excluded, as H064 was not.

### The pilot

Post hoc, on five stand-in novels. Code: `2026-12/b3_letter_key.py`; output: `2026-12/b3_letter_key.json`.

| Model | Checks failed of 23 | Chance of 2 or fewer repeated pairs | Chance of covering 1–99 as fully |
|---|---|---|---|
| Inventor, plain | 3 | 0.09 | 0.32 |
| Inventor, extra habits | 2 | 0.13 | 0.64 |
| Genuine, word key, avoids pairs, table | 2 | 0.31 | 0.11 |
| Genuine, letter key, avoids pairs, table | 3 | 0.49 | 0.78 |
| Genuine, letter key, avoids pairs, scanning | **1** | 0.52 | 0.15 |
| Genuine, letter key, no avoidance, table | 5 | 0.001 | 0.80 |

- **Raw score:** the best genuine model beats the best inventor by about 45 to 1. **That number is misleading.** Ciphers made by the inventor models score that high 10–17% of the time, against 32–87% for ciphers made by the genuine models. So the ratio carries no weight.
- **Pair avoidance is still needed.** Without it the letter key fails too. Beale's own Cipher 2 shows no strict avoidance (M8.88, new-methods review), which counts against this rival if one person used one method throughout.
- **Limits.** The 31-book corpus is not in the repository, so five novels stand in for it. The inventor model fails 3 checks here against 1 in the original run, partly from a looser fit. Two of the 12 scored statistics were chosen after seeing Cipher 3. No letter-numbered key has been found in the books searched.

## Reproduction notes

- `beale.core_check` passes 13 of 16 on Linux. The three failures are not wrong results: a rank correlation differs in the fourth decimal because tied values are sorted differently by platform, and the dating score differs by 0.02% (2,079 against 2,080 to 1) where the check demands nine decimals. The dating sensitivity check fails as a consequence.

- On 2026-12-28 the text of the live page at bealecipher.com matched the repository's built page; the only differing line was the video list.

## Next review

1. Check *objective point* in the *Monthly Magazine* (1832-34) and look for *improvised* before 1837. Try the book count on more genuine letters from the frontier, the closest match to what Beale's letters claim to be.
2. Style: look for known hoaxes with long invented letters, the one comparison that could still move the claim. Work out why the pamphlet's two voices are more alike than any of the 51 books.
3. Cipher 3: the lead about favorite numbers is closed for now. Cipher 3 reuses favorites a little more than my invented-numbers model expects, but not enough to fail it (top-10 share p 0.13, most uses of one number p 0.09). The ordinary genuine models fail on the share (p 0.01 to 0.03) and pass on most uses. See `research_notes/weekly_2026-12-31.md`. An outside figure for how often a person reuses favorites is still wanted.
4. Compare my Cipher 1 result with Frostbyrne's and Ovchinnikov's.
