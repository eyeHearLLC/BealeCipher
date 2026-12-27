Status: design only (2026-12-07). No cleaner exists, no trial was run, nothing was downloaded. M8.58 (H276), phase 2, option (b) "clean the period OCR first". Recommendation at the top: the gate is unlikely to be reachable; run the cheap staged test only if it is wanted, otherwise take (c) with (a) as a labeled side row.

# M8.58: cleaning the period OCR of the 89 held 1800-1830 pairs before re-measuring edition-drift power (design)

## Where we landed

- **The target is a residual, not a clean text.** The 1800-1849 keyed row has a pooled rate of 0.026 events per 10 words (median 0.006). For OCR pairs to measure edition drift rather than OCR, what is left after cleaning must add at most **0.005 events per 10 words** (about one event in 2,000 words; about half an event inside B3's 975-word span), which costs B3 about 0.03 of power (derivation in section 4). A planted-and-real calibration must show it, with 0.008 as the upper 95% bound.
- **The raw OCR is far from that.** On the 86 held OCR candidates the uncleaned rate against their Gutenberg copy is a median of **0.104** (10th to 90th percentile 0.054 to 0.233, minimum 0.020) events per 10 words (probe below). To land at 0.005 over the keyed floor the cleaner has to remove about **90% or more** of the OCR-caused events, not most of them.
- **Existing evidence does not say a lexicon cleaner can do that.** The only measured repair in the project (`results/news_columns.md`, dictionary repair at line ends) removed 4% of events (7.59% to 7.28% per aligned word) on newspaper OCR; the doi_printings cleaning (furniture, long s, hyphens) left 0.0008 to 0.039 count errors per word in 53 printings of one 1,300-word text, i.e. 0.008 to 0.39 per 10 words, and only its best volume is near the gate. No test yet shows 90% on book OCR.
- **Realistic count of new pairs that pass:** about **3 to 8** if the cleaner removes 80% of the OCR events, **12 to 34** at 90%, and 43 or more only at 95% (table in section 4; the held pool after the acceptance rule is 77 pairs). The brief's 30 is reachable only above 90% with a loose floor. A row of 11 old plus 12 to 34 new pairs would be 23 to 45.
- **Recommendation: the gate looks unlikely to be met from existing evidence, so treat (c), plus (a) as a labeled side row, as the default.** The design below is cheap to test in stages (about a day of work, no download, hours of compute), and the stages end at a hard stop before any cleaned pair is aligned to its real Gutenberg copy. If (b) is still wanted, run stages 0 to 2 only and let the gate decide. Details in section 7.

## 1. Probe: how bad the raw OCR is (read only; this is not a trial)

`beale/m858_cleaning_probe.py` aligns the held period text, uncleaned, to its held Gutenberg copy with `edition_drift`'s matcher (hyphenated word = one word) and reads two Gutenberg-free signals of the period text. It cleans nothing and tunes nothing; the 13-pair sample was fixed by name before it ran, and the all-candidates run (`--all`, about 2 minutes) adds only the raw numbers. These raw rates of the 86 were therefore seen before this design was frozen; they set no threshold below (the gate comes from the power table and the keyed floor).

| Class | Pair | Imprint | Events per 10 words (raw) | Share of words in runs | Share of events that are +-1 |
|---|---|---|---|---|---|
| keyed | Edgar Huntly, Evans | 1800 | 0.018 | 0.99 | 1.00 |
| keyed | Ormond, ECCO (3 volumes) | 1800 | 0.017 | 0.98 | 0.93 |
| keyed | Fox's Journal, Evans (2 volumes) | 1800 | 0.228 | 0.93 | 0.71 |
| IA OCR | Rush, Medical Inquiries | 1805 | 0.086 | 0.96 | 0.29 |
| IA OCR | Charlotte Temple | 1818 | 0.126 | 0.96 | 0.92 |
| IA OCR | Tour through Holland | 1807 | 0.056 | 0.98 | 0.47 |
| LoC OCR | Temple of Nature | 1803 | 0.084 | 0.91 | 0.40 (29% of events are over 12 words: notes) |
| LoC OCR | Letters from Spain | 1825 | 0.065 | 0.96 | 0.29 |
| LoC OCR | Memoirs of Lafayette | 1824 | 0.194 | 0.90 | 0.74 |
| LoC OCR | Opium-Eater | 1823 | 0.100 | 0.92 | 0.45 |
| LoC OCR | Rasselas | 1826 | 0.065 | 0.98 | 0.85 |
| LoC OCR | Table Talk | 1821 | 0.085 | 0.91 | 0.34 |

All 86 OCR candidates: events per 10 words, 10th/25th/50th/75th/90th percentile 0.054 / 0.077 / 0.104 / 0.155 / 0.233; at or below 0.035: 2; at or below 0.05: 6; at or below 0.08: 24. 77 of 86 already meet the acceptance rule's alignment conditions (70% of words in runs, 20,000 aligned words). By decade the median is 0.12 (1800s), 0.11 (1810s), 0.10 (1820s), 0.06 (1830, 4 pairs). Out-of-lexicon rate of the period text (modern lexicon, so period spellings count) median 2.3% against 0.6-1.6% for the Gutenberg copies; single-letter tokens other than a and I: median 0.7%, correlated with the event rate at r = 0.50 (OOV rate r = 0.31).

Three readings that shape the design:
1. **Most of the excess is count-changing OCR damage that is local to a word** (splits, merges, stray marks): the +-1 events are a median 52% of events, mid-size events another large part. Substitutions at an unchanged offset do not move the count (0.15% of keyed events), so the cleaner only has to restore word boundaries, not spelling.
2. **Part of the rate is not OCR at all.** Notes and marginalia that the keyed side drops (`period_corpora.prepare` excludes notes) stay in OCR text: events over 12 words are a median 0.006 per 10 words and 29% of events in Temple of Nature. Those cannot be cleaned by a lexicon; they are handled by an eligibility rule (section 5) and are a systematic residual in note-heavy books.
3. **The two kinds of "keyed" are not alike.** Fox's Journal is keyed and still drifts 0.228 against its Gutenberg copy (a Quaker text modernized by the later edition); it is a real-drift pair, which is what a "does cleaning erase real drift" check needs.

Not usable: the project's `data/derived/doi_printings/lexicon.txt` is built from `data/corpus/gutenberg` (words seen twice in Gutenberg books) plus the system word list. A lexicon built from the very Gutenberg copies the pairs are aligned to would let those copies pull the repair toward themselves, so it would bias the measured drift down. It is not used here.

## 2. The cleaning method (never touches the aligned Gutenberg copy)

The rule that protects the measurement: **the cleaner reads only the period text, a period lexicon and period counts. No Gutenberg book is an input to the lexicon, the language model, the thresholds or the choice of pairs; the 86 Gutenberg copies are not opened until the cleaner is frozen and the gate has passed.** A repair is made only where the period token is a non-word, so valid-word differences that are real edition drift ("any thing" against "anything", "shew" against "show") are left alone and cannot be removed by the cleaner.

**Resources (all Gutenberg-free).** (a) Word list and counts from the keyed period corpora (Evans-TCP, ECCO-TCP, DocSouth, Wright edited volumes), which carry period spellings (chuse, shew, publick), unigram and bigram counts; words seen at least twice. (b) The system word list `/usr/share/dict/words` for modern words. (c) Leave-out: every keyed document whose author surname and title words match a target is removed from the counts, so a keyed edition of the same book cannot teach its own spelling. The build is `lexicon` in the new module and is frozen with a hash.

**Steps, in order, each logged with counts per book.**
1. **Normalize characters.** Ligatures and long s: U+017F to s, fi/fl/ff ligature characters, ae/oe ligatures to their letters, curly quotes and dash variants.
2. **Page furniture.** Running heads, folios, signature marks (A2), catchwords, rule marks read as `|` and `!`, by repetition across pages and shape (reuse the idea of `period_units.drop_furniture` and `doi_printings.clean_ocr_text`; where a text has no page marks, by line shape and repetition). Footnotes are not removed here (see section 5).
3. **Long s read as f.** A word-initial or medial f where the f-form is a non-word and the s-form is a word in the period lexicon (`fuch`, `moft`, `houfe`).
4. **Hyphenation.** A line-end hyphen before a lower-case letter is joined if the joined form is in the lexicon or the two pieces are not both words; a real compound stays hyphenated when its hyphenated form is more frequent in the keyed corpora.
5. **Splits.** Adjacent tokens where at least one is a non-word (or a single letter other than a and I) and their concatenation is a lexicon word are joined, scored by the period count of the joined word against the product of the pieces' counts.
6. **Merges.** A non-word token that splits into two lexicon words is cut at the split of highest period bigram likelihood, unless the keyed corpora print it as one word.
7. **Stray marks and one-letter junk** that are not words (a lone `l` from a rule, `'`, `.` between words) are dropped.
8. **Damaged stretches.** Windows of 50 words with more than 40% non-words are marked, not repaired, and are excluded from the drift body; their share is reported per book (the keyed side has the same thing as TCP gap placeholders).

There is no dictionary-based substitution step (changing a misread word for a near word). Substitutions leave the offset unchanged and a wrong correction could change a word into the Gutenberg word's lookalike, which is the leak this design avoids.

**Reuse and ownership.** The cleaner is new code in `beale/m858_cleaning.py`, importing `edition_drift`, `m858_pairs_1800_1830`, `period_units` and `period_corpora` unchanged.

## 3. How residual OCR error will be measured, independently of the target's Gutenberg copy

Four instruments, any one of which can fail the gate:

1. **Planted degradation of keyed text (truth known).** A keyed period text is degraded by an OCR-like noise generator, cleaned, then aligned to its Gutenberg copy; the residual is the cleaned rate minus the original keyed rate of the same pair (section 4 describes the check).
2. **Real twins: the same edition keyed and OCR'd (truth known from the keyed side, no Gutenberg).** A metadata probe over the held files found about 100 title-and-year matches between keyed documents (Evans, ECCO, DocSouth, Wright edited) and held Library of Congress OCR books of the same imprint year: DocSouth 36, Evans 15 (mostly one title repeated), ECCO 2, Wright edited 14, plus 34 Wright OCR volumes that match a Library of Congress scan of the same book. Each match is verified as the same edition by alignment of keyed to OCR (at least 90% of the keyed body in runs). Real OCR against its keyed twin measures real OCR count errors with no Gutenberg copy in the picture, and cleaning is scored by the same subtraction. Caveat: most twins are 1830-1860 imprints (DocSouth, Wright), few are of 1800-1830; so the twin test covers the typography of the 1830s to 1850s and the long-s remnants of 1800-1830 print are tested only by planted noise at the long-s rate measured in the targets (probe: `long_s_rate` needs a narrower pattern than the first probe used, which matched real words such as "fee"; stage 0 fixes that).
3. **Two independent OCRs of one edition.** For the Wright OCR volumes that also exist as a Library of Congress scan, the disagreement between the two cleaned texts, counted as the same events, bounds the sum of their residuals (about twice one text's if they are equally good).
4. **Gutenberg-free signals of the target text,** calibrated on instruments 1 and 2: after cleaning, the out-of-lexicon rate, the single-letter rate, the share of tokens the cleaner touched, the damaged-stretch share and the note density. A regression fit on the twins and planted pairs (not on the 86) gives each target pair a predicted residual with an interval, and the eligibility rule uses that prediction only.

Why not just align the cleaned target text and read the rate? Because the aligned rate is drift plus residual and cannot separate them, and because choosing pairs on a low aligned rate would select pairs whose Gutenberg copy happens to agree, which biases the measured drift low. **Eligibility is decided by Gutenberg-free signals only; the aligned rate never selects a pair.**

## 4. Planted check, gate and expected count

### Planted check (answers the request's item 3)
- **Plants.** The 3 held keyed pairs (Edgar Huntly 0.018, Ormond 0.017, Fox 0.228 raw) are the named minimum. The statistic is too thin on three pairs, so the same check also runs on a fixed random draw of the keyed pairs already in `data/derived/edition_drift/pairs.json`: all 11 keyed 1800-1849 pairs plus 30 keyed pairs of 1750-1799 and 1850-1885, drawn with a fixed seed. These have cached alignments, so no new matching is needed.
- **Noise generator.** `degrade(text, level, seed)` inserts the OCR damage classes seen in the real texts, with rates taken from the twins (instrument 2) and not from the targets' Gutenberg copies: word splits, merges, stray marks, long s as f, ligature characters, dropped line-end hyphens, running heads and folios per page, rn/m and li/h confusions (substitutions: they do not move the count but test that the cleaner does not mis-edit). Three levels set at the 10th, 50th and 90th percentile of the targets' Gutenberg-free signals (out-of-lexicon rate 1.0%, 2.3% and 6.2%; single-letter rate 0.3%, 0.7% and 1.7%, from the probe), 5 seeds each.
- **Realism check before the clean step:** the degraded keyed texts, aligned raw, must reproduce the real raw rates (median 0.10, spread 0.054 to 0.233 events per 10 words) within 20% at the three levels. If the noise generator is milder than real OCR the planted check is too easy and is rejected.
- **Pass.** For each plant and level: (cleaned rate - original keyed rate) summarized by median and 95% interval over plants and seeds.
  - **P1, recovery:** median |difference| at most 0.005 events per 10 words at every level, and its 95% upper bound at most 0.008.
  - **P2, no harm:** the cleaner applied to the undegraded keyed text changes the rate by at most 0.002 and changes at most 0.5% of tokens; Fox (real drift) keeps its 0.228 within 0.005, which shows the cleaner does not erase real drift.
  - **P3, no direction bias:** the mean signed difference is within 0.002 of zero; a negative mean would mean over-repair toward the Gutenberg convention.
- **Circularity.** The planted noise is my model of OCR and the cleaner targets the same classes, so passing P1 to P3 is necessary and not sufficient. The real twins carry the real test.

### Real-twin test
- Development half of the twins: used to design and tune the cleaner. Held-out half: scored once after the freeze. At least 10 held-out twins with imprint 1850 or earlier are required; with fewer the gate cannot be evaluated and the answer is no-go.
- **T1:** median residual (cleaned OCR rate against the keyed twin, minus the keyed twin's own aligned rate against its Gutenberg copy where one exists, otherwise against the keyed twin itself) at most 0.005 per 10 words, 95% upper bound at most 0.008.

### The gate in terms of drift-detection power
`results/edition_drift.md` gives B3 power (period edition, name list, slips 0.062) by number of drift events inside the 975-word span: 0.65 at none, 0.58 at 1-2, 0.33 at 3-5, 0.23 at 6-10, 0.04 at 11+. B3's span is 97.5 ten-word intervals, so a residual of r events per 10 words adds about 97.5 r events: r = 0.005 adds 0.49 events and costs about 0.03 of B3 power (0.05 per event over the first 1.5); r = 0.008 adds 0.78 events, about 0.05. B1 part 2 (span 824 words, 82 intervals) loses 0.01 at r = 0.005, which is far below its row's own interval (0.04-0.05), so B3 sets the gate. The raw median of 0.104 (excess over the keyed floor about 0.08) adds 8 events inside B3's span, where power is 0.23 and for B1 part 2 is 0.00: raw OCR pairs would test OCR, as `results/edition_drift.md` already found (0.02 and 0.00 detection).

**Go/no-go.** Stage 2 is GO only if all of the following hold; otherwise NO-GO and M8.58 phase 2 takes (c) with (a) as a side row.
- **G1** P1, P2, P3 pass on the planted check (3 named pairs and the 41-pair draw).
- **G2** T1 passes on at least 10 held-out twins of 1850 or earlier (results also reported separately for twins of 1830 or earlier, however few).
- **G3** The two-OCR disagreement (instrument 3), where it exists, is no more than twice the planted residual at the same signal levels, a consistency check on the noise model.
- **G4** At least **20** target pairs are eligible: Gutenberg-free predicted residual at most 0.005 (upper bound 0.008), note density at most the keyed 90th percentile, damaged-stretch share at most 5%, the date check of phase 1 passed, one pair per work, and the acceptance rule's 70% and 20,000 words (judged only after the gate, on the cleaned text, in stage 3; the raw pass count is 77). With 10 to 19 eligible pairs the 1800-1849 row is restated as "thin" with its wide interval and is not headline-bearing; with fewer than 10 the row is "too thin" under the frozen M8.49 rule and nothing is restated. The brief's 30 more pairs is not what the gate asks: 30 is reachable only at 90% removal or better.

### Expected number of pairs that pass (G4)
Passing needs (raw rate - floor) x (1 - removal) at most 0.005. Applying that to the 77 pairs that meet the acceptance rule, with the floor (true drift of the pair) at 0.015 or 0.026:

| Share of OCR-caused events the cleaner removes | Floor 0.015 | Floor 0.026 |
|---|---|---|
| 50% | 1 | 3 |
| 70% | 2 | 4 |
| 80% | 3 | 6 |
| 90% | 12 | 19 |
| 95% | 43 | 51 |

(Counts of pairs under 0.005; at the looser 0.008 bound they are 2/4, 4/7, 8/15, 34/39, and 62/64.) My expectation for a lexicon-and-period-count cleaner on 1800-1830 book OCR, given that the one measured repair removed 4% and that notes, marginalia and damaged lines are untouchable, is 60 to 85% removal. That predicts **2 to 10 new pairs**, not 30. A 90% result would be a surprise and would be a finding about the cleaner.

## 5. Selection and bias rules (so cleaning cannot bias drift low)
- Eligibility uses Gutenberg-free signals only (section 3, instrument 4). Raw and cleaned aligned rates are reported per pair but never select.
- All 77 pairs are cleaned and aligned in stage 3 and reported, eligible or not, so the eligible set's drift can be compared with the ineligible set's. If the eligible set's median aligned rate is below the ineligible set's by more than the planted calibration predicts for the signal difference, the row is flagged as selected on cleanliness.
- Footnote and marginal-note handling is the same on both sides: the keyed side drops notes, so for OCR pairs a Gutenberg-free note-density signal (lines beginning with note marks, small-type blocks by line length) gates eligibility; no note stripping is attempted beyond that.
- The cleaner, lexicon, thresholds and the regression are frozen (code hash, lexicon hash, parameters in `frozen.json`) and committed before the held-out twins are scored and before any target pair is cleaned. The commit is `M8.58: cleaner, lexicon and gate frozen before the held-out twins and the real pairs`.

## 6. Compute cost and files
| Step | Cost | Notes |
|---|---|---|
| Lexicon and counts from the keyed corpora | one process, about 20 to 40 minutes | reads Evans, ECCO, DocSouth, Wright TEI through `period_corpora`; resumable by corpus |
| Twin inventory and verification | about 100 alignments, a few minutes | the metadata probe is already written in outline |
| Cleaner on 86 books (about 7M words) | about 10 minutes, one process | pure Python and dictionaries |
| Planted check: 44 plants x 3 levels x 5 seeds = 660 degrade, clean, align runs | about 1.5 to 2 hours on 2 workers | alignments of the keyed originals are cached; the shell-worker pattern of `m3_build.sh`, `NUMBA_NUM_THREADS=2` |
| Real twins | minutes | same code |
| Stage 3 (only after GO): align the 77 cleaned pairs; frozen 2 x 2 x 2 power on the eligible ones, 12 units per pair for the 1800-1849 row | alignments minutes; power a few hours on 2 workers | `edition_drift` power code; Gutenberg copies are held, no download |

No download is needed at any stage (the 18-file Internet Archive manifest stays unapproved and unused). Memory is modest (the largest text is 440,000 words). Network: none.

New files, all owned by M8.58 :
- `beale/m858_cleaning.py` (lexicon, cleaner, noise generator, planted check, twin test, gate, eligibility), `beale/m858_cleaning_probe.py` (written now; read only).
- `results/pairs_1800_1830_cleaning.{md,json}` (the gate result and, if GO, the stage 3 numbers; the final M8.58 report `results/pairs_1800_1830.{md,json}` takes the headline).
- `data/derived/pairs_1800_1830_cleaning/` (`lexicon.json`, `frozen.json`, `twins.json`, `planted/`, `cleaned/`, `run.log`); untracked, rebuildable.

Order, with a hard stop after each gate item: stage 0 (lexicon, twin inventory, noise model, Gutenberg-free signals; freeze the analysis plan and thresholds in a commit); stage 1 (develop the cleaner on the development twins and planted development plants only); stage 2 (freeze, score held-out twins and the planted check, apply G1 to G3; STOP if any fails); stage 3 (GO only: clean the 86, G4 eligibility by signals, align, power, restate the 1800-1849 row).

## 7. Recommendation

1. **From existing evidence the gate looks unlikely to be reachable at the size the brief wants.** Raw OCR sits at 0.104 against a floor of 0.026; the gate needs about 90% of the OCR events removed; the only measured repair removed 4%; a lexicon cleaner cannot touch notes or damaged lines; and the pool that would survive at a realistic 60 to 85% removal is 2 to 10 pairs, below the 10-pair floor of the M8.49 rule and far below 30.
2. **Default: (c) keyed pairs only, plus (a) as a separate labeled side row.** Under (c) the keyed 1800-1849 stratum goes from 11 to 14 pairs by adding Edgar Huntly, Ormond and Fox's Journal, all of 1800 (their raw drift is 0.018, 0.017 and 0.228, so they would move the row in both directions); (a) costs no further compute, since the probe's raw alignments of the 77 OCR pairs already exist, and it would be reported as "drift plus OCR, cannot carry the headline", with the 2 detection figures already known (0.02, 0.00).
3. **If (b) is still wanted,** run stages 0 to 2 only. They need no download, about a day of work and a few hours of compute, and they end in a written go or no-go before any cleaned pair is aligned to its real Gutenberg copy, so a no-go costs nothing downstream and is itself a result (a measured removal rate for lexicon cleaning of 1800-1830 book OCR). A go would be a finding about the cleaner and would need a fresh decision on the row's size: expect 10 to 20 pairs, not 30.
4. **What would change this view:** a cleaner test on real twins showing 90% removal or better, or a hand-keyed 1800-1830 corpus of Gutenberg-matched books that is not yet held (none was found among the free collections the project knows).

## Pre-registration items for the coordinator (to be written before stage 2)
Frozen before any held-out twin or real target pair is cleaned: the lexicon build recipe and hash, the cleaner's code hash and parameters, the noise levels, the plant draw and seeds, tolerances 0.005 / 0.008 / 0.002 and the two counts (10 twins, 20 pairs), the eligibility signals and their regression, and the rule that no Gutenberg copy of a target is opened. Any later change is a dated deviation accepted or rejected in writing.
