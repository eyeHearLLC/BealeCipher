Status: done (2026-12-07). 48 of 48 text arrangements scanned; no candidate at or above a frozen threshold. Thresholds frozen in commit e808848 2026-12-07T23:36:28-05:00.

# M8.65 (H283): counts that take in the side notes of Hening and the Statutes at Large

## Bottom line

- **No find.** Word count threshold z >= 7.0; slip-refinement gain >= 2.746 (B3), 2.5 (B1 part 2).
- **Hening's Statutes (hand-keyed HTML)**: B3 too weak to decide (weakest arrangement 0.26); B1 too weak to decide (weakest arrangement 0.03); B1_part2 too weak to decide (weakest arrangement 0.03).
- **U.S. Statutes at Large vols. 1-3 (ALTO OCR)**: B3 too weak to decide (weakest arrangement 0.08); B1 too weak to decide (weakest arrangement 0.00); B1_part2 too weak to decide (weakest arrangement 0.00).
- **Best single arrangement** (band if nothing crosses): W023 first B3 evidence against (0.51); W023 row B3 too weak to decide (0.44); W023 pageend B3 too weak to decide (0.26). Every other cell is too weak to decide; a null here closes nothing.

## Question

Is B3, B1 or B1 part 2 numbered on the Hening or Statutes at Large text with its side notes counted in? M8.37 dropped the notes (Hening 144,267 words; the Statutes 128,897 words, where a gutter could be found) because a key numbered on the printed page may have counted them, and the position of a note in the count is a guess. Three arrangements of the notes are tested per row; each is a separate hypothesis.

## Design

- **Arrangements.** Hening (hand-keyed HTML; each row of the page's table holds the law's text and, beside it, a marginal note in size-1 type): `row` (the note follows its row's text, the HTML's own cell order), `first` (before it), `pageend` (the page's notes after its last paragraph). Statutes (ALTO OCR; note words found by M8.37's gutter detection): `line` (the OCR's own line order), `pagestart`, `pageend` (the page's notes, line by line, before or after its text). A page where no gutter is found (861 of 2,579 Statutes pages) keeps its notes in the OCR's place in every arrangement.
- **Streams.** Hyphenated word = 1 word (hs1) and = 2 (hs2); for the Statutes also line-end pieces separate (eol). Targets: B3, B1, B1 numbers <= 1312, B1 part 2 (`B1[206:]`; `B1[207:]` is its decode less one letter and is not scanned). Key length: Beale's Declaration numbering, 1312.
- **Pipeline.** `m6_keysearch.slide_scores` (quadgram z) at every start; slip refinement (`drift_refine`) of the top 3 starts for B3 and B1 part 2.
- **Null.** A fresh shuffle of each target on every stream (2 per stream and target); no key can fit a shuffled cipher.
- **Planted controls.** English plaintext, homophones weighted like the target, numbered Beale's way (5 slips in 81 ten-word intervals), on the arrangement itself. Statutes: the text re-noised at each volume's measured OCR rate (M8.37; 1.08% events per word, pooled for the unmeasured volume). Hening: the key's edition simulated at M8.25's drift (0.033 events per 10 words). Also `slip` (no noise) and `exact` (no slips). **Cross** controls number B3 on one arrangement and scan another: they show what a wrong guess of the order costs.

## Step 0: the texts

| Row | Arrangement | Texts | Words (hs1) | Held text, notes dropped | Notes added |
|---|---|---|---|---|---|
| Hening's Statutes (hand-keyed HTML) | row | 13 | 3,108,812 | 2,968,771 | 140,041 |
| Hening's Statutes (hand-keyed HTML) | first | 13 | 3,108,811 | 2,968,771 | 140,040 |
| Hening's Statutes (hand-keyed HTML) | pageend | 13 | 3,108,815 | 2,968,771 | 140,044 |
| U.S. Statutes at Large vols. 1-3 (ALTO OCR) | line | 3 | 1,792,622 | 1,683,401 | 109,221 |
| U.S. Statutes at Large vols. 1-3 (ALTO OCR) | pagestart | 3 | 1,790,708 | 1,683,401 | 107,307 |
| U.S. Statutes at Large vols. 1-3 (ALTO OCR) | pageend | 3 | 1,790,694 | 1,683,401 | 107,293 |

## Pre-registration (frozen 2026-12-07 23:36:19, before any real cipher was scored on these texts)

Frozen file: `data/derived/sidenotes/frozen.json` (untracked folder; committed with `git add -f`). One family at family-wise alpha = 0.01, split equally over two statistic groups (sliding word counts, slip-refinement gain): alpha = 0.005 each.

- **Sliding word counts**: 138,837,073 starts over every text, arrangement, stream and target; null 277,674,146 starts; largest null z 4.894; fitted z by target {'B3': 5.703, 'B1': 5.946, 'B1_part2': 6.015, 'B1_in_key': 5.947}; threshold = max(7.0, fit) = **7.0**.
- **Slip refinement**: top 3 raw starts per text, stream and target, K = {'B3': 315, 'B1_part2': 315}; gain >= **2.746** (B3), **2.5** (B1 part 2).
- **Found (controls)**: the best start within 12 words of the true start has z >= the word threshold, or is among the text's top 3 raw starts and refines to the gain threshold (B3, B1 part 2). The band rests on the drift arm (Hening) or the noisy arm (Statutes); closed >= 0.80, evidence against 0.50-0.80, too weak below 0.50.
- A hit at or above a threshold goes through the acceptance rule (A1-A7) before anyone calls it a find.

### Control power (found / trials, Wilson 95%)

| Row | Arrangement | Target | slip | exact | drift / noisy |
|---|---|---|---|---|---|
| W023 | row | B3 | 19/39 = 0.49 (0.34-0.64) | 13/13 = 1.00 (0.77-1.00) | 17/39 = 0.44 (0.29-0.59) |
| W023 | row | B1 | 4/39 = 0.10 (0.04-0.24) | 13/13 = 1.00 (0.77-1.00) | 1/39 = 0.03 (0.01-0.13) |
| W023 | row | B1_part2 | 11/39 = 0.28 (0.17-0.44) | 13/13 = 1.00 (0.77-1.00) | 2/39 = 0.05 (0.01-0.17) |
| W023 | first | B3 | 13/39 = 0.33 (0.21-0.49) | 13/13 = 1.00 (0.77-1.00) | 20/39 = 0.51 (0.36-0.66) |
| W023 | first | B1 | 2/39 = 0.05 (0.01-0.17) | 13/13 = 1.00 (0.77-1.00) | 1/39 = 0.03 (0.01-0.13) |
| W023 | first | B1_part2 | 10/39 = 0.26 (0.15-0.41) | 13/13 = 1.00 (0.77-1.00) | 4/39 = 0.10 (0.04-0.24) |
| W023 | pageend | B3 | 25/39 = 0.64 (0.48-0.77) | 13/13 = 1.00 (0.77-1.00) | 10/39 = 0.26 (0.15-0.41) |
| W023 | pageend | B1 | 6/39 = 0.15 (0.07-0.30) | 13/13 = 1.00 (0.77-1.00) | 1/39 = 0.03 (0.01-0.13) |
| W023 | pageend | B1_part2 | 9/39 = 0.23 (0.13-0.38) | 13/13 = 1.00 (0.77-1.00) | 1/39 = 0.03 (0.01-0.13) |
| W016 | line | B3 | 14/24 = 0.58 (0.39-0.76) | 6/6 = 1.00 (0.61-1.00) | 2/24 = 0.08 (0.02-0.26) |
| W016 | line | B1 | 1/24 = 0.04 (0.01-0.20) | 6/6 = 1.00 (0.61-1.00) | 0/24 = 0.00 (0.00-0.14) |
| W016 | line | B1_part2 | 4/24 = 0.17 (0.07-0.36) | 6/6 = 1.00 (0.61-1.00) | 0/24 = 0.00 (0.00-0.14) |
| W016 | pagestart | B3 | 13/24 = 0.54 (0.35-0.72) | 6/6 = 1.00 (0.61-1.00) | 2/24 = 0.08 (0.02-0.26) |
| W016 | pagestart | B1 | 1/24 = 0.04 (0.01-0.20) | 6/6 = 1.00 (0.61-1.00) | 0/24 = 0.00 (0.00-0.14) |
| W016 | pagestart | B1_part2 | 4/24 = 0.17 (0.07-0.36) | 6/6 = 1.00 (0.61-1.00) | 0/24 = 0.00 (0.00-0.14) |
| W016 | pageend | B3 | 15/24 = 0.62 (0.43-0.79) | 6/6 = 1.00 (0.61-1.00) | 4/24 = 0.17 (0.07-0.36) |
| W016 | pageend | B1 | 2/24 = 0.08 (0.02-0.26) | 6/6 = 1.00 (0.61-1.00) | 0/24 = 0.00 (0.00-0.14) |
| W016 | pageend | B1_part2 | 2/24 = 0.08 (0.02-0.26) | 6/6 = 1.00 (0.61-1.00) | 0/24 = 0.00 (0.00-0.14) |

### Cross controls (B3 numbered on one arrangement, scanned in another)

A key numbered on one arrangement shares every stretch where the arrangements agree (pages without notes, gutterless Statutes pages), so a few cross trials are found by the stretch alone; found here means any start reaches the word threshold.

| Row | Numbered on | Scanned in | Found |
|---|---|---|---|
| W016 | line | pageend | 2/6 |
| W016 | line | pagestart | 1/6 |
| W016 | pageend | line | 0/6 |
| W016 | pageend | pagestart | 2/6 |
| W016 | pagestart | line | 0/6 |
| W016 | pagestart | pageend | 0/6 |
| W023 | first | pageend | 1/26 |
| W023 | first | row | 0/26 |
| W023 | pageend | first | 0/26 |
| W023 | pageend | row | 4/26 |
| W023 | row | first | 1/26 |
| W023 | row | pageend | 2/26 |

## Result

Largest z and refinement gain per row, arrangement and target (all texts and streams):

| Row | Arrangement | Target | Largest z | Where | Largest gain |
|---|---|---|---|---|---|
| W016 | line | B1 | 4.19 | W016.v1 hs1 start 301594 | - |
| W016 | line | B1_in_key | 4.04 | W016.v1 eol start 594681 | - |
| W016 | line | B1_part2 | 4.32 | W016.v1 hs1 start 464796 | 0.44 |
| W016 | line | B3 | 4.03 | W016.v1 hs1 start 218922 | 0.83 |
| W016 | pageend | B1 | 4.27 | W016.v1 hs1 start 427343 | - |
| W016 | pageend | B1_in_key | 4.12 | W016.v1 hs1 start 195105 | - |
| W016 | pageend | B1_part2 | 4.12 | W016.v3 hs2 start 503212 | 0.69 |
| W016 | pageend | B3 | 4.08 | W016.v1 hs1 start 107694 | 0.84 |
| W016 | pagestart | B1 | 4.51 | W016.v1 eol start 594670 | - |
| W016 | pagestart | B1_in_key | 4.37 | W016.v1 eol start 594670 | - |
| W016 | pagestart | B1_part2 | 4.49 | W016.v1 hs2 start 586929 | 0.44 |
| W016 | pagestart | B3 | 4.07 | W016.v3 eol start 532649 | 0.86 |
| W023 | first | B1 | 5.06 | W023.v09 hs1 start 93256 | - |
| W023 | first | B1_in_key | 4.83 | W023.v09 hs1 start 93256 | - |
| W023 | first | B1_part2 | 4.72 | W023.v13 hs2 start 35124 | 1.02 |
| W023 | first | B3 | 4.61 | W023.v13 hs1 start 91121 | 1.10 |
| W023 | pageend | B1 | 4.66 | W023.v13 hs2 start 81576 | - |
| W023 | pageend | B1_in_key | 4.77 | W023.v13 hs2 start 81576 | - |
| W023 | pageend | B1_part2 | 4.67 | W023.v13 hs1 start 221849 | 0.60 |
| W023 | pageend | B3 | 4.32 | W023.v13 hs1 start 91321 | 0.95 |
| W023 | row | B1 | 4.80 | W023.v13 hs1 start 223860 | - |
| W023 | row | B1_in_key | 4.70 | W023.v13 hs1 start 223860 | - |
| W023 | row | B1_part2 | 4.70 | W023.v13 hs1 start 223860 | 1.01 |
| W023 | row | B3 | 4.42 | W023.v13 hs1 start 91104 | 0.93 |

Nothing in any text, arrangement, stream or target reaches the word threshold or the gain threshold.

## Bands

| Row | Arrangement | B3 | B1 | B1_part2 |
|---|---|---|---|---|
| W023 | row | too weak to decide (0.44) | too weak to decide (0.03) | too weak to decide (0.05) |
| W023 | first | evidence against (0.51) | too weak to decide (0.03) | too weak to decide (0.10) |
| W023 | pageend | too weak to decide (0.26) | too weak to decide (0.03) | too weak to decide (0.03) |
| W016 | line | too weak to decide (0.08) | too weak to decide (0.00) | too weak to decide (0.00) |
| W016 | pagestart | too weak to decide (0.08) | too weak to decide (0.00) | too weak to decide (0.00) |
| W016 | pageend | too weak to decide (0.17) | too weak to decide (0.00) | too weak to decide (0.00) |

B1 numbers <= 1312 follow B1 (whole). The coordinator rebands.

## Deviations and limits

- Three arrangements are a sample of the possible orders of the notes: a key that numbered notes in another order (for example a note placed at the first line of the law it annotates, or notes skipped on some pages) is not covered, and the cross controls show a wrong order loses the key.
- Letter counts, unit streams and counts that restart were not rerun on the note-bearing texts; the held scans of M8.37 cover those on the notes-dropped texts.
- The Statutes' 861 gutterless pages and the pages whose gutter was misjudged keep the OCR's placement; the OCR's own reading order of note blocks is not verified page by page.
- Hening's side notes come from the hand-keyed HTML; the page numbers are those of the HTML, not checked against the printed book.

## What would change the verdict

Higher power for B1 and B1 part 2 needs a cleaner note-bearing text (a second copy of Hening's notes, or a corrected Statutes OCR); a hit would need the acceptance rule in full.

<!-- PART B BEGIN -->

# Part B: the Psalter (source S80)

Status: done (2026-12-08). No candidate at or above a frozen threshold. Thresholds frozen in commit d3c6d4d 2026-12-08T10:23:37-05:00.

## Text and design

The four Tier A files of S80 (data/raw/psalter/, sizes checked against the manifest by the fetch log) parse into 150 psalms and 2,508 verses: 44,625 words (hyphenated word = 1; 44,732 at = 2), 2,508 verse initials, 5,013 half-verse initials (split at the breath mark). The page gives the **1928 wording**; 232 sidebar footnotes give the earlier wordings (1775-1892). The sidebars are dropped, so the scanned text is the 1928 wording, not the 1789 book's. Rules: sliding start on each stream; a word count that restarts at each psalm's first word (150 hypotheses per convention). Verse counts that restart at a psalm are not run (no psalm has 975 verses). Targets: B3, B1, B1 numbers <= 1312, B1 part 2 (`B1[206:]`), on each stream long enough (verse initials: B3 and B1 <= 1312 only). Key length: the stream's own length.

## Pre-registration (frozen 2026-12-08 10:23:37)

One family at family-wise alpha 0.01, split over five statistic groups (word, verse, half, restart, gain): 0.002 each. Null: fresh shuffles of each target on each stream (words 150 per stream and target; verse initials 1,200; half-verse 500). Thresholds (max of the floor and the Gaussian/exponential tail fit at the group's size): word **7.0**; verse **4.943**; half **5.352**; restart **5.172**; refinement gain **2.231** (B3), **1.913** (B1 part 2). Family starts {'word': 341262, 'restart': 1200, 'verse': 2743, 'half': 11969}.

Controls: English plaintext, numbered Beale's way (5 slips in 81 ten-word intervals), homophones weighted like the target. The **noisy** arm re-noises the word stream at 0.0052 events per word and the same wrong-initial rate (every sidebar footnote counted as one event and one wrong initial: an upper bound on the drift from the 1928 wording to a 1789 key). Found: best start within 12 words (3 units) of the true start at or above the threshold, or the top-3 refinement gain; restart: z at the psalm's first word at or above the restart threshold. Bands: closed >= 0.80, evidence against 0.50-0.80, too weak below 0.50.

| Rule | Target | found / trials | Power (Wilson 95%) | Band if nothing crosses |
|---|---|---|---|---|
| words, sliding | B3 | 22/40 | 0.55 (0.40-0.69) | evidence against |
| words, sliding | B1 | 2/40 | 0.05 (0.01-0.17) | too weak to decide |
| words, sliding | B1_part2 | 12/40 | 0.30 (0.18-0.45) | too weak to decide |
| restart at a psalm | B3 | 7/40 | 0.17 (0.09-0.32) | too weak to decide |
| restart at a psalm | B1 | 4/40 | 0.10 (0.04-0.23) | too weak to decide |
| restart at a psalm | B1_part2 | 6/40 | 0.15 (0.07-0.29) | too weak to decide |
| half-verse initials, sliding | B3 | 10/40 | 0.25 (0.14-0.40) | too weak to decide |
| half-verse initials, sliding | B1 | 7/40 | 0.17 (0.09-0.32) | too weak to decide |
| half-verse initials, sliding | B1_part2 | 4/40 | 0.10 (0.04-0.23) | too weak to decide |
| verse initials, sliding | B3 | 17/40 | 0.42 (0.28-0.58) | too weak to decide |
| verse initials, sliding | B1_in_key | 14/40 | 0.35 (0.22-0.51) | too weak to decide |

Other arms (slip without noise / exact): hs1|exact|B1 8/8; hs1|exact|B1_part2 8/8; hs1|exact|B3 8/8; hs1|slip|B1 10/40; hs1|slip|B1_part2 15/40; hs1|slip|B3 28/40

## Result

| Stream | Target | Largest z | Threshold | Refinement gain | Restart z (psalm) |
|---|---|---|---|---|---|
| hs1 | B3 | 4.70 | 7.0 | 0.793 | 2.14 (123) |
| hs1 | B1 | 4.51 | 7.0 | - | 2.17 (110) |
| hs1 | B1_part2 | 4.53 | 7.0 | 0.746 | 2.33 (110) |
| hs1 | B1_in_key | 4.49 | 7.0 | - | 2.35 (20) |
| hs2 | B3 | 4.43 | 7.0 | 1.533 | 2.36 (123) |
| hs2 | B1 | 4.45 | 7.0 | - | 2.45 (73) |
| hs2 | B1_part2 | 4.24 | 7.0 | 1.652 | 2.66 (74) |
| hs2 | B1_in_key | 4.29 | 7.0 | - | 2.79 (73) |
| verse | B3 | 3.66 | 4.943 | - | - |
| verse | B1_in_key | 3.18 | 4.943 | - | - |
| half | B3 | 3.06 | 5.352 | - | - |
| half | B1 | 3.37 | 5.352 | - | - |
| half | B1_part2 | 4.02 | 5.352 | - | - |
| half | B1_in_key | 3.47 | 5.352 | - | - |

Nothing reaches a threshold.

## Limits

- The text is the 1928 wording with earlier wordings in footnotes, not a printing of 1789 or 1790; a key numbered on a printed Psalter of that period differs by the sidebar words (about 0.52% of the words), which the noisy arm simulates. Verse and half-verse initials were not noised.
- Verse-line counts restarting at a psalm, and keys numbered on the Psalter in meter (Tate and Brady, Sternhold and Hopkins, not held), are not covered. The Hudson 1814 and New York 1819 OCR printings (held, M8.36) carry the same Psalter as OCR text; they were not rescanned by verse here.
- Tier B (the 1795 first-folio PDF) was not approved or fetched.

<!-- PART B END -->
