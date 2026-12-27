Status: done (2026-12-05). Edition drift measured on 482 matched pairs (period edition against the Gutenberg copy the scan used); power re-measured with real drift in a 2 x 2 x 2 design frozen at 16:57:53, before the first trial. No real cipher was scored.

# Edition drift: what counting on a period printing costs the Gutenberg key scan

## Bottom line

**1. A Gutenberg copy's word count wanders from the period edition's about as often as Beale himself miscounted, for books printed before 1800.** An "event" is a place where the running offset between the two copies changes. Rate per 10-word interval, hyphenated word counted as one word (counted as two, the rates are 5-14% lower):

| Period edition | Pairs | Words aligned | Events per 10 words, pooled | Median pair | Pairs above Beale's 0.062 | 1,000-word windows with no event |
|---|---|---|---|---|---|---|
| Keyed, imprint to 1749 | 24 | 2.4M | **0.104** | 0.121 | 75% | 2% |
| Keyed, 1750-1799 | 99 | 6.9M | **0.048** | 0.037 | 25% | 17% |
| Keyed, 1800-1849 | 11 | 0.7M | **0.026** | 0.006 | 0% | 31% |
| Keyed, 1850-1885 | 211 | 18.2M | **0.018** | 0.009 | 3% | 45% |
| **Keyed, all** | 345 | 28.1M | **0.033** | 0.015 | 14% | 34% |
| **Uncorrected OCR** (Wright unedited volumes, 2 Internet Archive scans) | 137 | 14.9M | **0.205** | 0.205 | 99% (135 of 137) | 1% |

- Beale's own rate on the Declaration is 0.062.
- The 1800-1849 row rests on 11 pairs, 8 of them 1845-49. **It is thin exactly where the story's date (1822) falls.**
- The rate depends on which edition Gutenberg transcribed more than on the date. Where the Gutenberg copy's opening carries the period edition's own imprint year (173 pairs) the pooled rate is 0.013 (median 0.007). Where it carries a later year (81 pairs) it is 0.051 (median 0.041). A book in print in 1822 is almost always on Gutenberg in a later edition.

**2. Power with real drift (keyed pairs pooled, 460 trials per cell, exact binomial 95% intervals).** Detection is the pipeline's own end-to-end rule on the host book under either hyphen convention.

B3-shaped cipher (618 numbers, largest 975), gain threshold 3.71:

| Key numbered on | Plaintext | Beale slips 0 | Beale slips 0.062 |
|---|---|---|---|
| same Gutenberg copy | prose | 1.00 (0.99-1.00) | **0.75** (0.71-0.79) |
| same Gutenberg copy | name list | 1.00 (0.99-1.00) | 0.61 (0.56-0.65) |
| period edition | prose | 0.81 (0.77-0.85) | 0.59 (0.54-0.63) |
| period edition | name list | 0.76 (0.72-0.80) | **0.44** (0.40-0.49) |

B1-part-2-shaped cipher (314 numbers, largest 2906), gain threshold 3.59:

| Key numbered on | Plaintext | Beale slips 0 | Beale slips 0.062 |
|---|---|---|---|
| same Gutenberg copy | prose | 1.00 (0.99-1.00) | **0.36** (0.32-0.40) |
| same Gutenberg copy | name list | 1.00 (0.99-1.00) | 0.12 (0.10-0.16) |
| period edition | prose | 0.66 (0.62-0.71) | 0.22 (0.18-0.26) |
| period edition | name list | 0.52 (0.47-0.56) | **0.07** (0.04-0.09) |

- **The published figures are reproduced.** The same-copy / prose / 0.062 cell is 0.75 and 0.36 against the published 0.70 and 0.37. Scored exactly as published (one hyphen convention, thresholds 3.59 and 3.46) it is 0.715 (329/460, interval 0.67-0.76) and 0.313 (144/460, interval 0.27-0.36); the published values rest on 60 trials each (+-0.06).
- **The realistic cell is the last one.** A B3 key numbered on a period edition, with a name-list plaintext and Beale-like slips, is found 44% of the time, not 70%. Under the acceptance rule that moves the Gutenberg word scan for a slipped B3 key from "evidence against" (50-80%) to **"too weak to decide"** (< 50%). For B1 part 2 it is 7%: too weak, as before, but more so.
- **Even with a perfect encoder, drift alone loses a fifth of B3 keys** (1.00 -> 0.81 prose, 0.76 names) and a third to a half of B1-part-2 keys (0.66, 0.52). The "z >= 7 catches every clean key" statement holds only for the edition scanned.
- **Each factor costs separately.** For B3 at slips 0.062: name list instead of prose, -0.15; period edition instead of same copy, -0.16; both, -0.31.

**3. By period of the edition** (period-edition arm, name list, slips 0.062; same definitions):

| Period edition | Trials | B3 | B1 part 2 |
|---|---|---|---|
| to 1749 | 96 | 0.18 (0.11-0.27) | 0.02 (0.00-0.07) |
| 1750-1799 | 160 | 0.38 (0.30-0.46) | 0.03 (0.01-0.07) |
| 1800-1849 (11 pairs, 12 trials each) | 132 | 0.55 (0.46-0.63) | 0.04 (0.01-0.09) |
| 1850-1885 | 160 | 0.61 (0.53-0.68) | 0.13 (0.08-0.19) |
| Uncorrected OCR as the period copy | 208 | 0.02 (0.01-0.05) | 0.00 (0.00-0.02) |

The same-copy / name-list / 0.062 cell for these rows is 0.52, 0.58, 0.70, 0.64 (B3), so in the 1850-85 row drift costs almost nothing and in the pre-1800 rows it costs a third to two thirds of what is left.

**4. False-key side.** Nothing changes: the thresholds (z >= 7.0; gain >= 3.71 / 3.59 over every book's top 3) are the frozen ones, and they were not re-estimated here.

## What was measured

### Pairs
- **Period side.** Evans-TCP, ECCO-TCP, DocSouth and Wright American Fiction TEI, read with the period scan's own loader (`period_corpora.prepare`: front, body and back; notes excluded; printed line-end breaks joined). ECCO volumes are separate documents.
- **Gutenberg side.** The exact local copy each book was scanned from (`gutenberg_scan/results.jsonl`, read-only), after `strip_gutenberg`.
- **Matching.** Author-and-title metadata (810 documents with candidates), then a second title-only pass for documents whose author field cannot match ("Written by Himself"; 375 more). Each candidate was checked by the share of the period text's 5-word sequences found in the Gutenberg copy, and 705 pairs with a share of at least 0.20 were aligned word by word.
- **Accepted as the same work:** at least 70% of the period body's words inside aligned runs under both hyphen conventions, an aligned body of at least 20,000 words, period imprint 1640-1885, one pair per Gutenberg id and per work. **482 pairs: 345 keyed, 137 uncorrected OCR.**
- **Wright is not one stratum.** Its headers say every volume began as OCR. The revision notes separate 1,221 volumes that were transcribed, proofread or fully encoded from 1,655 with "OCR, rough encoding" only. The second group has running heads inside the text and unresolved line-end breaks (median 0.21 events per 10 words against 0.005-0.014 for the first), so it is reported as OCR.
- Sources of the 345 keyed pairs: Wright edited 181, ECCO 69, Evans 56, DocSouth 39.

### Alignment
- Both copies are tokenized with the scans' tokenizer (`m6_keysearch.tokenize`, v3), once with a hyphenated word as one word and once as two.
- Words are matched on a key (lower case, accents folded, apostrophes and hyphens dropped). Anchors are 6-word sequences unique in both copies, kept as a longest increasing chain; gaps are filled with unique 3-word and 1-word anchors and then `difflib`.
- A run is at least 3 consecutive matched words. The body runs from the first to the last run of 10 or more. An event is a change of offset between consecutive runs. Two changes closer than 3 words merge into one net event, which slightly undercounts.
- By period, 93-99% of the keyed body's words sit inside runs (93% to 1749, 99% for 1850-85). All 300 events read by eye were real differences between the texts; none was an alignment error.

### Size of the events (keyed, 91,634 events)
- +1 28%, -1 44%, +-2 10%, 3-12 words 13%, 13-42 words 2.7%, more than 42 words 2.5%.
- The sign is Gutenberg minus period: -1 means the period edition has one word more ("any thing" against "anything").
- The last class is beyond the refinement's reach (it follows offsets up to +-42): a key span crossing such a place is cut in two.

### Windows
Share of non-overlapping windows of period text with 0 / 1 / 2 / 3+ events:

| Period edition | 1,000 words (B3's span) | 3,000 words (B1 part 2's span) |
|---|---|---|
| to 1749 | 2 / 4 / 4 / 89% | 0 / 1 / 1 / 99% |
| 1750-1799 | 17 / 14 / 14 / 55% | 4 / 6 / 6 / 85% |
| 1800-1849 | 31 / 16 / 13 / 40% | 13 / 13 / 9 / 66% |
| 1850-1885 | 45 / 25 / 11 / 18% | 17 / 21 / 16 / 46% |
| Keyed, all | 34 / 21 / 11 / 34% | 13 / 15 / 12 / 60% |
| Uncorrected OCR | 1 / 0 / 0 / 99% | 0 / 0 / 0 / 99% |

### First letters
With the best piecewise-constant offset, the share of period words whose first letter differs from the Gutenberg word at that position is 1.6% (keyed, all): 3.8% to 1749, 2.8% for 1750-99, 1.6% for 1800-49, 0.9% for 1850-85, and 3.9% for OCR. Respelled or substituted words at an unchanged offset account for only 0.15%; the rest sits next to the events.

### Causes (300 events read by eye, 60 per group, hyphen = one word)

| Period edition | Substantive wording | Notes, headers, apparatus | Hyphenation | Compound spelling | Transcription artifact |
|---|---|---|---|---|---|
| to 1749 | 29 | 17 | 6 | 4 | 4 |
| 1750-1799 | 25 | 16 | 9 | 7 | 3 |
| 1800-1849 | 27 | 4 | 13 | 12 | 4 |
| 1850-1885 | 37 | 6 | 7 | 4 | 6 |
| **Keyed, all (240)** | **118 (49%)** | **43 (18%)** | **35 (15%)** | **27 (11%)** | **17 (7%)** |
| Uncorrected OCR (60) | 1 | 7 | 3 | 3 | 46 |

- **Substantive wording** is the largest cause in every keyed period: a word added or dropped by a later editor ("which he had so often attempted" against "which he had often attempted"), contractions expanded ("'tis" against "it is"), numerals written out, and revised or abridged passages.
- **Apparatus** is footnotes and their markers, marginal notes, scripture references, stage directions, chapter heads and captions. It is concentrated before 1800.
- **Hyphenation and compound spelling together are a quarter** ("drawing room" against "drawing-room", "every thing" against "everything"). Counting hyphenated words as two removes the hyphenation half only.
- **Transcription artifacts** are TCP illegible-gap placeholders, Wright page-break word tails and Gutenberg typos. In uncorrected OCR they are three quarters of all events.
- The sample is drawn per event, so pairs with many events dominate it: 39 of the 60 events for 1800-1849 come from one novel (*The Children of the Abbey*, Evans 1800) and 28 of the 60 for 1850-1885 from one (*The Lamplighter*, whose Gutenberg text is a revised edition).

## The power test

**Frozen design** (`data/derived/edition_drift/design_frozen.json`).
- **Pairs:** 167, drawn at random with a fixed seed: up to 40 keyed pairs per period bin (24, 40, 11, 40), 50 uncorrected-OCR Wright volumes and the 2 Internet Archive OCR pairs. Their Gutenberg copies hold 16.8M words.
- **Trial unit:** 4 per pair and target (12 for the 1800-1849 pairs; the extra 8 enter only that period row). Within a unit the 8 cells share the key start (a random aligned word of the period body), the two plaintexts and the slip pattern, so the same-copy and period-edition arms are paired. The encoder's hyphen convention alternates between units.
- **Cipher:** `slipped_numbering`, `number_weights`, `encode` from `drift_refine`, with the target's number distribution as weights only. Prose is letters from another pair's Gutenberg body; the name list is `b3_fabrication_model.names_list`.
- **Detection:** `slide_scores` over the whole Gutenberg copy under each hyphen convention. A key is found if the best start within +-12 of the true start has z >= 7.0, or is among the book's top 3 raw starts and its `refine_batch` gain reaches 3.71 (B3) or 3.59 (B1 part 2). The true start is the aligned position of the key's first word.
- 1,512 units were run and none was skipped.

**Paired contrasts (keyed, 460 units; same copy found only / period edition found only):**

| Plaintext, slips | B3 | B1 part 2 |
|---|---|---|
| prose, 0 | 87 / 0 | 155 / 0 |
| names, 0 | 109 / 0 | 223 / 0 |
| prose, 0.062 | 92 / 17 | 94 / 28 |
| names, 0.062 | 94 / 19 | 40 / 13 |

**Power falls with the number of drift events inside the key span** (keyed, period-edition arm, descriptive):

| Drift events | B3: units | B3 prose, slips 0 | B3 names, slips 0.062 | B1 part 2: units | B1p2 prose, slips 0 | B1p2 names, slips 0.062 |
|---|---|---|---|---|---|---|
| 0 | 144 | 1.00 | 0.65 | 138 | 1.00 | 0.12 |
| 1-2 | 113 | 0.96 | 0.58 | 142 | 0.82 | 0.08 |
| 3-5 | 85 | 0.84 | 0.33 | 92 | 0.46 | 0.02 |
| 6-10 | 64 | 0.55 | 0.23 | 42 | 0.21 | 0.00 |
| 11+ | 54 | 0.28 | 0.04 | 46 | 0.00 | 0.00 |

For B3 the events are counted over the 975-word span, for B1 part 2 over the first 824 words, which hold 90% of its numbers. The first row (no drift in the span, power 1.00 with a clean key) confirms that the aligned start is the right one.

**Other checks.**
- Scan alone (z >= 7, no refinement), period edition, slips 0: B3 0.68 prose and 0.63 names; B1 part 2 0.48 and 0.38.
- For the scan-alone rule, allowing the book's best start anywhere within +-100 words of the true start changes one cell by 0.004 and none of the others, so the +-12 window is not what loses the keys.
- OCR as the period copy, slips 0: B3 0.13 prose and 0.06 names; B1 part 2 0.02 and 0.01.

## Coverage and caveats

- **Which books.** The pairs are works that are both in a keyed period corpus and on Gutenberg: novels, sermons, histories, slave narratives, plays. The pre-1800 pairs are British and American imprints from the TCP selections; 1850-85 is American fiction. The pooled "keyed" table weights the four period bins 24 : 40 : 11 : 40 pairs; it is not a model of the books a Virginian owned in 1822.
- **1800-1849 is thin** (11 pairs, 0.7M words; three 1800 imprints and eight from 1835-49). The local keyed corpora have almost nothing in this window that is also on Gutenberg; 58 DocSouth documents of 1800-1849 were tried and 7 matched.
- **The period transcriptions are not the printed page.** About 7% of the sampled keyed events are artifacts of the period file itself, so the keyed rates slightly overstate print-against-Gutenberg drift. Notes are excluded on the period side; where Gutenberg prints them inline they count as events, as they would for the scan.
- **OCR stratum.** 135 of the 137 pairs are Wright's uncorrected volumes of 1851-75; only two Internet Archive scans matched a Gutenberg book (Lossing's *Field-Book*, vol. 2, 1860; Morgan's *Illustrations of Masonry*, 1826). The 1816 Bible scan fell below the 70% rule.
- **Gutenberg's source edition** is taken from the first year printed in the copy's opening 6,000 characters. That is a rough reading (it returns 1795 for *Uncle Tom's Cabin*), good enough for the same-year against later-year contrast and no more.
- **One direction only.** Keys were numbered on the period edition and searched in the Gutenberg copy. The reverse case, a period-corpus scan of a key numbered on some other printing, was not run.
- **Smoke tests before the freeze.** Nine trial units on three pairs were run to time the code and catch errors, with different pair indices and partly earlier code. They are not in the results. The Wright edited / OCR rule was widened (to count "TEI conversion" as edited) after seeing drift rates by revision note, before the freeze and before any trial.
- **Names.** `names_list` draws one style per call; a real list could score higher or lower than these.
- **Volumes.** ECCO volumes are paired one by one, and two works (*The Wealth of Nations*, *Cecilia*) contribute two pairs each.

## Notes on existing code and data (not changed)

1. **`period_corpora.iter_docs` gives ECCO volumes of one work the same id** (`K008158.001` and `.002` both become `K008158`): 174 ids cover 524 files. `run_scan` resumes by id, so a restart in mid-corpus would skip the later volumes. The present `ecco/results.jsonl` has 2,473 rows for 2,473 files, so nothing was skipped, but hits and refinement records cannot say which volume they mean.
2. **Wright American Fiction is two corpora.** 1,655 of its 2,876 volumes are uncorrected OCR. A key numbered on the printed book would differ from those files about 0.2 times per 10 words, the level at which the period-edition arm above finds 2-13% of B3 keys. `results/period_corpora.md` notes that Wright is "TEI from OCR" but states its verdict for Wright with the other sources.
3. **Wright's edited files repeat the tail of a word broken across a page** ("slumber `<pb/>` ber", "nothing `<pb/>` thing"): 1,359 cases in 150 sampled edited volumes, about 7% of page breaks. `period_tei.clean` keeps the tail as a word.
4. **The published 0.70 / 0.37** used the K = 180k thresholds 3.59 / 3.46, while the real every-book's-top-3 pass applied 3.71 / 3.59. The difference is nil for B3 and 0.002 for B1 part 2 here.

## Files and how to reproduce

- Code: `beale/edition_drift.py` (`match`, `match --title-pass`, `align`, `pairs`, `events`, `freeze`, `power --part i/n`, `report`).
- `results/edition_drift.json`: every table above, per-pair rates, all period rows for both targets.
- `data/derived/edition_drift/pairs.json`: the 482 pairs for a later blind test (work, period file and loader, Gutenberg source and id, alignment summary, measured rate, which pairs were in the power test).
- `data/derived/edition_drift/design_frozen.json`, `power/trials_part*.jsonl` (one line per trial unit, every cell's z, rank and gain), `events_sample.json`, `events_labelled.json`, `align.jsonl`, `cache/` (alignment arrays for all pairs; both texts for the 167 power pairs).
- `data/derived/edition_drift/run_power.sh` starts the two workers; rerunning resumes.
