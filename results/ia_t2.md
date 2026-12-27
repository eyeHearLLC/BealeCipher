Status: done (2026-12-24 12:21). 5,740 texts (1,016,347,677 words) of tier T2 scanned with M8.82's pipelines for B3, B1 part 2 and B1; 5 candidate(s) at or above a frozen threshold, recorded below; none is called a find here. Thresholds frozen in commit e15ae6d (2026-12-15T17:37:58-05:00).

# M8.86 (H304): key scan of the Internet Archive's US serials and other US items of 1801-1822 (tier T2)

## Bottom line

- **0 matcher unit candidate(s) and 5 exact-pipeline candidate(s) are at or above a frozen threshold**; 0 of 0 matcher candidates pass the held-out-halves check (A2). Details under Result.
- **No find.** The 5 exact-pipeline crossings are alphabet walks (the construction-source detector) in 4 texts, each an index or alphabetical list (plants, drugs, chemical substances, lighthouses); they fail A4. The matcher's only candidates are the sensitivity read's, below the frozen threshold, and they fail A2.
- **B3** (highest matcher rz 6.678 against 10.08): Google Books scans too weak to decide (0.25); National Library of Medicine scans evidence against (0.57); Other library scans (Internet Archive scanning centers) too weak to decide (0.48).
- **B1 part 2** (highest matcher rz 6.258 against 14.13): Google Books scans too weak to decide (0.00); National Library of Medicine scans too weak to decide (0.00); Other library scans (Internet Archive scanning centers) too weak to decide (0.00).
- **B1 (whole)** (highest matcher rz 7.966 against 11.86): Google Books scans too weak to decide (0.00); National Library of Medicine scans too weak to decide (0.05); Other library scans (Internet Archive scanning centers) too weak to decide (0.03).

## Question

Is B3, B1 part 2 or B1 a book cipher keyed on a US serial (periodical, almanac, register, government series) or another US item of 1801-1822 that the Internet Archive holds as a scan with an OCR text layer, outside the books and pamphlets M8.82 scanned? The texts are uncorrected OCR, so the second question is how much such a scan can see, group by group.

## Design

M8.82's pipelines, imported unchanged (`beale/m882_ia_rest.py`, which drives `beale/m844_virginia_imprints.py`); this workstream's module `beale/m886_ia_t2.py` points them at its own inputs, seed (886) and folder.

- **Texts.** The `_djvu.txt` layer of each verified item; Google's preface page and page stamps removed, lines of numerals dropped, line-end hyphens joined.
- **Exact-count pipeline**: as M8.44 and M8.82 (gutenberg_scan.score_body, letter_scan.score_letters, slip refinement of the top 3 raw starts of items of >= 20,000 words).
- **OCR-tolerant matcher** (M8.8, M8.36b, M8.44, M8.82): in every window of 60 starts the best exact-count start is refined against word splits, merges, drops and insertions and Beale's marker slips; `rz` is the refined z standardized within its scan unit. A text is cut into units of 24,000 starts, a last piece under 8,000 joined to the unit before it (one unit for a text of up to 32,000 starts); a text is scanned for a target only if it has the target's largest number + 2,000 words, so no unit has fewer than 2,000 starts (M8.82: + 500). B3 is scanned with a hyphenated word counted as one word and as two; B1 part 2 and B1 as one.
- **Targets**: B3; B1 part 2 = `B1[206:]`; B1 whole. B1[207:] is the same less its first number: a key for B1[207:] is a key for B1[206:] with one wrong number, which both pipelines tolerate, so it is not scanned separately (as M8.44 and M8.82). The scans slide the ciphers' own numbers over each text; the exact pipeline also scores B1's numbers <= 1312 (Beale's Declaration numbering ends at 1312).
- **Groups**: by who scanned the item, since that sets the OCR quality: Google Books scans (2,117 items, 548,684,153 words); National Library of Medicine scans (195 items, 31,797,006 words); Other library scans (Internet Archive scanning centers) (3,428 items, 435,866,518 words).

## Step 0: the texts

Approved: 6,282 T2 text layers, 7,412,530,575 bytes (exact; inside the approved interval 6,380,000,000-8,590,000,000). **Fetched and verified: 6,282** (7,412,530,575 bytes); not fetched: 0.
**5,740 kept** of 6,282, **1,016,347,677 words** (hyphenated = 1; 1,021,257,456 as two), 4,680,922,234 letters.

| Group | Items | Words | Long enough for B3 (975) | Long enough for B1 (2,906) | Scanned by the matcher (>= 2,000 starts): B3 / B1 |
|---|---|---|---|---|---|
| Google Books scans | 2,117 | 548,684,153 | 2,117 | 2,110 | 2,110 / 2,105 |
| National Library of Medicine scans | 195 | 31,797,006 | 195 | 190 | 190 / 182 |
| Other library scans (Internet Archive scanning centers) | 3,428 | 435,866,518 | 3,428 | 3,339 | 3,335 / 3,257 |
| All items | 5,740 | 1,016,347,677 | 5,740 | 5,639 | 5,635 / 5,544 |

**Dropped (542):** 395 not English or unreadable OCR, 147 too short (M8.44's rules: fewer than 975 words; under 10% of tokens common English function words). The list is in the JSON.

## Measured OCR error (before any scoring)

As M8.82: each measured item is aligned (m836's segment aligner) to Gutenberg copies the project holds whose author and title match, and to up to two other scans of the same title in this set (seeded sample). An event is a change of the running word offset; a rate from two scans is halved; fewer than 1,000 aligned words leaves an item unmeasured (it takes its group's pooled rate).

| Group | Items | Measured items | Share of the group's words in measured items | Event rate per word | Wrong first letter |
|---|---|---|---|---|---|
| Google Books scans | 2,117 | 93 | 3% | 1.33% | 5.01% |
| National Library of Medicine scans | 195 | 26 | 16% | 0.75% | 2.53% |
| Other library scans (Internet Archive scanning centers) | 3,428 | 179 | 6% | 0.94% | 3.01% |

Measured items: 298 (0 against a clean copy, 298 from two scans).

## Pre-registration (frozen 2026-12-15 17:37:38 EST, before any real cipher was scored on these texts)

Frozen file: `data/derived/ia_t2/frozen.json` (untracked folder; its content is in `results/ia_t2.json` under `frozen`). The freeze commit's subject is "M8.86: threshold and control power frozen before the real T2 pass".

**Seen before the freeze.** No real cipher was scored on these texts before this freeze. What was seen first: the texts themselves (step 0), the OCR measurement, the nulls (synthetic and shuffled ciphers, including the shuffled scan over every unit) and the planted controls; and, from M8.82, its shuffled-cipher scan over every unit of the T1 family (null data), from which the cut at 2,000 starts was chosen, and M8.82's report.

### Exact-count pipeline

- **Null**: 1 round(s) of shuffled B3, B1, B1 <= 1312 and B1 part 2 through every item and stream: 15,379,151,856 starts per round; family maximum per round [8.926]; z expected 0.01 times in a family of this size, from the tail fit: 14.572.
- **Threshold, word and letter z: 14.572** (the larger of 7.0 and the fitted value). Alphabet walk: z >= 7.0.
- **Slip refinement**: K = {'B3': 29598, 'B1_part2': 29598}; gain threshold {'B3': 3.281, 'B1_part2': 3.108} (drift_refine's null tail (zconst >= 3.5) at this K, alpha = 0.01).
- **Found**: the best start within 12 words of the true start has z >= the z threshold, or (B3, B1 part 2; items of >= 20,000 words) it is among the item's top 3 raw starts and its slip refinement gains >= the gain threshold (m836_period_targets.detect).

### OCR-tolerant matcher

**Nulls.** Synthetic: newspapers_scan.synth_cipher (the target's length and number distribution, English plaintext, Beale-style slips, keyed on a pool book) over a random 3% of the (item, convention, unit) triples. Shuffled: a seeded shuffle of the target's own numbers, new for each unit, over another random 3% of the triples. Scan of every unit: a seeded shuffle of the target's own numbers, new for each unit, over every hs1 unit of every item. **Threshold rule**: the largest of: the synthetic null's GPD upper 95% (alpha = 0.01 over the family's K windows), the shuffle null's GPD upper 95% over K, the highest rz any null reached (the scan of every unit included), and the GPD upper 95% of the shuffled per-unit maxima of the scan of every unit (tail above their 0.99 quantile), taken to alpha = 0.01 over all the family's units.

| Cipher | Units in the scan | K (windows) | Null units, synthetic / shuffled / every unit | Synthetic GPD upper 95% | Shuffled GPD upper 95% | Highest null rz | Per-unit maxima GPD upper 95% (point) | **Threshold** |
|---|---|---|---|---|---|---|---|---|
| B3 | 86,559 | 33,776,127 | 2,597 / 2,597 / 43,172 | 6.28 | 6.62 | 7.71 | 10.08 (8.05) | **10.08** |
| B1 part 2 | 42,726 | 16,664,243 | 1,282 / 1,282 / 42,726 | 6.49 | 5.57 | 7.24 | 14.13 (9.29) | **14.13** |
| B1 (whole) | 42,726 | 16,664,243 | 1,282 / 1,282 / 42,726 | 7.34 | 7.00 | 7.34 | 11.86 (9.25) | **11.86** |

**Held-out check of the per-unit-maxima fit** (fit on the units of half the items, count the other half's shuffled unit maxima at or above it; at alpha = 0.01 over the family about 0.005 are expected per half):

| Cipher | Fit on | Upper 95% (point) | Test units | Test units at or above upper 95% / point |
|---|---|---|---|---|
| B3 | even items | 8.34 (6.68) | 21,731 | 0 / 2 |
| B3 | odd items | 20.49 (12.03) | 21,441 | 0 / 0 |
| B1 part 2 | even items | 13.76 (7.81) | 21,488 | 0 / 0 |
| B1 part 2 | odd items | 22.88 (12.54) | 21,238 | 0 / 0 |
| B1 (whole) | even items | 8.81 (7.21) | 21,488 | 0 / 1 |
| B1 (whole) | odd items | 20.93 (13.29) | 21,238 | 0 / 0 |

Shuffled per-unit maxima by unit size (scan of every unit):

| Cipher | 2000-4000 starts: units, max | 4000-8000 starts: units, max | 8000-16000 starts: units, max | 16000-up starts: units, max |
|---|---|---|---|---|
| B3 | 95, 6.45 | 153, 5.86 | 1,726, 6.96 | 41,198, 7.71 |
| B1 part 2 | 81, 4.72 | 140, 4.46 | 1,667, 4.89 | 40,838, 7.24 |
| B1 (whole) | 81, 5.25 | 140, 4.83 | 1,667, 5.96 | 40,838, 7.34 |

**Sensitivity read** (informational, not at alpha = 0.01: the matcher's control power at the highest rz any null reached (one realization of the family's null maximum, about its median); real units at or above it are counted and go through A2 and A4 like a crossing, but no band is drawn from this read). Matcher power for the band at these values:

| Group | B3 at rz 7.71 | B1 part 2 at rz 7.24 | B1 (whole) at rz 7.34 |
|---|---|---|---|
| Google Books scans | 0.57 | 0.02 | 0.30 |
| National Library of Medicine scans | 0.82 | 0.10 | 0.58 |
| Other library scans (Internet Archive scanning centers) | 0.75 | 0.15 | 0.52 |

**Found.** a candidate whose decode matches at least 25% of the planted plaintext (newspapers.KEY_ACC) has rz >= the target's threshold, in the unit that holds the key.

### Controls

60 trials per group, target and arm (15 for the no-slip exact arm). Every planted key has Beale-style slips (5 in 81 ten-word intervals), homophones weighted like the target's numbers and an English plaintext; a hyphenated word counts as one.

- **Synthetic, matcher**: a clean book slice is numbered, re-noised at the item's measured rate (its group's pooled rate if unmeasured) and spliced into one scan unit of an item of the group, drawn in proportion to its starts.
- **Synthetic, exact pipeline**: the key is numbered on the item's own stream, which is then re-noised at the item's rate. `exact` is the same with no slips and no noise.
- **Natural (reprints), both pipelines on one cipher**: the key is numbered on a clean copy or a second scan, from a word the OCR measurement aligned, and searched in the item's own OCR text.

Power with Wilson 95% intervals:

| Group | Event rate | Cipher | Matcher, synthetic | Matcher, natural | Exact, synthetic | Exact, natural | Exact, no slips or noise | **Matcher power for the band** | Band if nothing crosses |
|---|---|---|---|---|---|---|---|---|---|
| Google Books scans | 1.33% | B3 | 17/60 = 0.28 (0.18-0.41) | 15/60 = 0.25 (0.16-0.37) | 3/60 = 0.05 (0.02-0.14) | 7/60 = 0.12 (0.06-0.22) | 3/15 = 0.20 (0.07-0.45) | **0.25** (m_nat (goog)) | too weak to decide |
| Google Books scans | 1.33% | B1 part 2 | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 1/60 = 0.02 (0.00-0.09) | 2/15 = 0.13 (0.04-0.38) | **0.00** (m_syn) | too weak to decide |
| Google Books scans | 1.33% | B1 (whole) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 7/15 = 0.47 (0.25-0.70) | **0.00** (m_syn) | too weak to decide |
| National Library of Medicine scans | 0.75% | B3 | 45/60 = 0.75 (0.63-0.84) | 34/60 = 0.57 (0.44-0.68) | 16/60 = 0.27 (0.17-0.39) | 13/60 = 0.22 (0.13-0.34) | 5/15 = 0.33 (0.15-0.58) | **0.57** (m_nat (nlm)) | evidence against |
| National Library of Medicine scans | 0.75% | B1 part 2 | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 1/60 = 0.02 (0.00-0.09) | 1/60 = 0.02 (0.00-0.09) | 4/15 = 0.27 (0.11-0.52) | **0.00** (m_syn) | too weak to decide |
| National Library of Medicine scans | 0.75% | B1 (whole) | 4/60 = 0.07 (0.03-0.16) | 3/60 = 0.05 (0.02-0.14) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 12/15 = 0.80 (0.55-0.93) | **0.05** (m_nat (nlm)) | too weak to decide |
| Other library scans (Internet Archive scanning centers) | 0.94% | B3 | 36/60 = 0.60 (0.47-0.71) | 29/60 = 0.48 (0.36-0.61) | 12/60 = 0.20 (0.12-0.32) | 6/60 = 0.10 (0.05-0.20) | 6/15 = 0.40 (0.20-0.64) | **0.48** (m_nat (lib)) | too weak to decide |
| Other library scans (Internet Archive scanning centers) | 0.94% | B1 part 2 | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 3/60 = 0.05 (0.02-0.14) | 2/60 = 0.03 (0.01-0.11) | 1/15 = 0.07 (0.01-0.30) | **0.00** (m_syn) | too weak to decide |
| Other library scans (Internet Archive scanning centers) | 0.94% | B1 (whole) | 2/60 = 0.03 (0.01-0.11) | 3/60 = 0.05 (0.02-0.14) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 9/15 = 0.60 (0.36-0.80) | **0.03** (m_syn) | too weak to decide |

Items with their own measured rate at or below 1.25% (the only ones a closed band can cover):

| Group | Items | Words (share of the group) | Cipher | Matcher, natural trials in these items | Band for these items |
|---|---|---|---|---|---|
| Google Books scans | 4 | 862,346 (0%) | B3 | 2/3 = 0.67 (0.21-0.94) | not tested |
| Google Books scans | 4 | 862,346 (0%) | B1 part 2 | 0/2 = 0.00 (0.00-0.66) | not tested |
| Google Books scans | 4 | 862,346 (0%) | B1 (whole) | 0/1 = 0.00 (0.00-0.79) | not tested |
| National Library of Medicine scans | 12 | 1,752,181 (6%) | B3 | 26/44 = 0.59 (0.44-0.72) | evidence against |
| National Library of Medicine scans | 12 | 1,752,181 (6%) | B1 part 2 | 0/44 = 0.00 (0.00-0.08) | too weak to decide |
| National Library of Medicine scans | 12 | 1,752,181 (6%) | B1 (whole) | 3/43 = 0.07 (0.02-0.19) | too weak to decide |
| Other library scans (Internet Archive scanning centers) | 48 | 7,387,490 (2%) | B3 | 20/31 = 0.65 (0.47-0.79) | evidence against |
| Other library scans (Internet Archive scanning centers) | 48 | 7,387,490 (2%) | B1 part 2 | 0/39 = 0.00 (0.00-0.09) | too weak to decide |
| Other library scans (Internet Archive scanning centers) | 48 | 7,387,490 (2%) | B1 (whole) | 2/34 = 0.06 (0.02-0.19) | too weak to decide |

**Band rule.** Per group and cipher (acceptance rule C with M8.8's rule), from the OCR-tolerant matcher's control power: closed needs power >= 0.80 and the group's measured event rate <= 1.25%; power >= 0.80 with a higher rate, or power 0.50-0.80: evidence against; below 0.50: too weak to decide; a group whose rate is unmeasured is too weak to decide. The power is the lower of the synthetic and the natural arm (a group with fewer than 12 natural trials uses the synthetic arm alone). A group is closed only if at least 80% of its words lie in items whose own measured rate is at most 1.25%; otherwise it is evidence against at best, and the closed band is given for those items alone from the natural trials placed in them. The exact pipeline's power is reported beside it. Bands are given per group; no band is pooled over the groups.

**After the pass.** Any candidate at or above a frozen threshold goes through the acceptance rule: A2 (held-out halves, z >= 3 in both directions, m836b's method), A4 (the key span is not a list, index, catalog or table, read by eye), then A3-A7. If a matcher threshold is crossed, a second seeded shuffle of that target (another seed than the scan of every unit) is scanned over every hs1 unit and reported beside it; it changes no threshold and no band.

## Result

### OCR-tolerant matcher

| Cipher | Convention | Items scanned | Units scanned | Highest rz | Threshold | Item, unit |
|---|---|---|---|---|---|---|
| B3 | hs1 | 5,635 | 43,172 | 6.678 | 10.08 | T05515 `unitedstatescon185offigoog` (Google Books scans), unit 23 |
| B3 | hs2 | 5,636 | 43,387 | 6.197 | 10.08 | T05879 `unitedstatescon496offigoog` (Google Books scans), unit 9 |
| B1 part 2 | hs1 | 5,544 | 42,726 | 6.258 | 14.13 | T02648 `merceinscitydire00merc` (Other library scans (Internet Archive scanning centers)), unit 2 |
| B1 (whole) | hs1 | 5,544 | 42,726 | 7.966 | 11.86 | T05391 `unitedstatescon04offigoog` (Google Books scans), unit 4 |

### Exact-count pipeline

Items scanned: 5,740.

| Statistic | Cipher | Highest value | Threshold | Item |
|---|---|---|---|---|
| alphabet walk z (hyphenated = 1) | B1 part 1 | 6.629 | 7.0 | T03676 `mobot31753002152061` |
| alphabet walk z (hyphenated = 1) | B1 part 2 | 6.738 | 7.0 | T05816 `unitedstatescon439offigoog` |
| alphabet walk z (hyphenated = 1) | B3 | 7.257 | 7.0 | T00106 `2542061RX1.nlm.nih.gov` |
| alphabet walk z (hyphenated = 2) | B1 part 2 | 6.828 | 7.0 | T04777 `philadelphiamed02coxegoog` |
| alphabet walk z (hyphenated = 2) | B3 | 7.127 | 7.0 | T06098 `unitedstatescon696offigoog` |
| letter z | B1 part 2 | 7.352 | 14.572 | T04732 `per_papers-of-wed-du-bois_the-papers-of-web-du-boi` |
| letter z | B3 | 9.19 | 14.572 | T04692 `per_papers-of-wed-du-bois_the-papers-of-web-du-boi` |
| refinement gain (hyphenated = 1) | B1 part 2 | 1.657 | 3.108 | T03160 `missionaryherald585amer` |
| refinement gain (hyphenated = 1) | B3 | 1.901 | 3.281 | T00510 `TheTriumphOfTheChristianReligionV3` |
| refinement gain (hyphenated = 2) | B1 part 2 | 1.821 | 3.108 | T01303 `cihm_42796` |
| refinement gain (hyphenated = 2) | B3 | 1.94 | 3.281 | T00510 `TheTriumphOfTheChristianReligionV3` |
| word z (hyphenated = 1) | B1 (whole) | 8.431 | 14.572 | T05515 `unitedstatescon185offigoog` |
| word z (hyphenated = 1) | B1 numbers <= 1312 | 8.396 | 14.572 | T05515 `unitedstatescon185offigoog` |
| word z (hyphenated = 1) | B1 part 2 | 7.691 | 14.572 | T05515 `unitedstatescon185offigoog` |
| word z (hyphenated = 1) | B3 | 8.582 | 14.572 | T05515 `unitedstatescon185offigoog` |
| word z (hyphenated = 2) | B1 part 2 | 7.691 | 14.572 | T05515 `unitedstatescon185offigoog` |
| word z (hyphenated = 2) | B3 | 8.64 | 14.572 | T05515 `unitedstatescon185offigoog` |

### Candidates at or above a threshold

- Exact pipeline: T00106 `2542061RX1.nlm.nih.gov` (National Library of Medicine scans), alpha, B3: z 7.256967898097272 against 7.0, start 50698; decode `jceefteapfmduafptsbhaafecjtcedhboedecaneddfffsclcdfdtcfnjperiedhggejefwlddjodvpdescdemfdef`; tags: decode_ioc 0.0845, index_like 0.69, cap_density 0.768; key span begins "tall or Crimson Catchfiy Snapdragon Chickweed common Common Chickweed Chickweed fountain Corn Spurrey Cockle C"; A4: fails: the key span is a list of plant common names in alphabetical order (the index of Compendium Florae Philadelphicae, 1818).
- Exact pipeline: T05596 `unitedstatescon24offigoog` (Google Books scans), alpha, B3: z 7.042479901540626 against 7.0, start 167630; decode `ctutautwtcalsotauhumaumutstnttruactstatttotcutlltttqufutctttettfvvsdtuauttdstqtthhatcauouu`; tags: decode_ioc 0.1015, index_like 0.589, cap_density 0.313; key span begins "odorata semen Trillium rool Trillium erectum radix Tripoli earth Terra tripoliCana Tobacco leavea Nocotiana ta"; A4: fails: the key span is a materia medica list, drug names with Latin names, in alphabetical order (Congressional Serial Set).
- Exact pipeline: T00181 `2555027RX2.nlm.nih.gov` (National Library of Medicine scans), alpha, B3: z 7.154690997078598 against 7.0, start 160232; decode `iicdeemjceemcdslsvaolsdeabocdcdagihcobrocceeecgiocccelfriciomrcgmfojdnhpdsjicdccavcsieeaef`; tags: decode_ioc 0.0825, index_like 0.65, cap_density 0.716; key span begins "VOL IT INDEX Chlor iodic acid Chloro-c irbon c acid cyanic acid Cholosterine Chromate of Potash Soda Lime Chro"; A4: fails: the key span is the index of volume 2 of The Elements of Chemical Science (1819), substances in alphabetical order.
- Exact pipeline: T06098 `unitedstatescon696offigoog` (Google Books scans), alpha, B3: z 7.222586086159667 against 7.0, start 327413; decode `itetpeidrwerspflftitrsepnddsedefglaedeeeddswpdgldpcdeqteirslggdgggiieehkhbifphrpbtgblepdpt`; tags: decode_ioc 0.0758, index_like 0.646, cap_density 0.751; key span begins "IN FOREIGN COUNTRIES Index to lights in the British Isles Continued No Dookwray Square Donaghadee Harbor Donal"; A4: fails: the key span is an index of lighthouses in the British Isles, places in alphabetical order (Congressional Serial Set).
- Exact pipeline: T06098 `unitedstatescon696offigoog` (Google Books scans), alpha (split), B3: z 7.127307642711643 against 7.0, start 329047; decode `hhaefcbidpffteotfpsbjplwbtddedabgcrepselddfpophdpdddcdhehdtsaedgggiweehpddwiddddephdcfolwh`; tags: decode_ioc 0.0841, index_like 0.648, cap_density 0.752; key span begins "British Isles Continued No Dookwray Square Donaghadee Harbor Donald's Quay Douglas Bay to Dove Point Dover to "; A4: fails: the key span is an index of lighthouses in the British Isles, places in alphabetical order (Congressional Serial Set).

### Shuffled ciphers against the real ones, every unit

| Cipher | Scan | Units | Frozen threshold | Shuffled: units at or above | Shuffled: five highest | Real: units at or above | Real: five highest |
|---|---|---|---|---|---|---|---|
| B3 | before the freeze | 43,172 | 10.08 | 0 | [7.715, 7.45, 6.956, 6.445, 6.229] | 0 | [6.678, 6.331, 6.313, 6.234, 6.143] |
| B1 part 2 | before the freeze | 42,726 | 14.13 | 0 | [7.236, 7.224, 6.532, 6.196, 6.118] | 0 | [6.258, 6.242, 6.163, 5.888, 5.818] |
| B1 (whole) | before the freeze | 42,726 | 11.86 | 0 | [7.344, 6.524, 6.494, 6.407, 6.285] | 0 | [7.966, 6.662, 6.357, 6.09, 5.928] |

### Sensitivity read (informational; not at alpha = 0.01)

Real unit candidates at or above the highest null rz (B3 7.71, B1 part 2 7.24, B1 (whole) 7.34) and below the frozen threshold:

- T05391 `unitedstatescon04offigoog` (Google Books scans), B1 (whole), hs1, unit 4 (24,000 starts): rz 7.966; decode `essteesenseeesseeesssesesseessssersetisssedeasssseeksesassesseseeseesstseeessess`; A2: [-0.42, -0.24] -> fail.
- T05391 `unitedstatescon04offigoog` (Google Books scans), B1 (whole), hs1, unit 4 (24,000 starts): rz 7.485; decode `leetassoleweseetseeeesedseeasessscessetsleasssesseeritsbesessleesswodosstessseee`; A2: [2.8, -0.49] -> fail.
- T05391 `unitedstatescon04offigoog` (Google Books scans), B1 (whole), hs1, unit 4 (24,000 starts): rz 7.359; decode `eesdeerensessseeeasssesessseresprosedebssegeteseceeeseressessescsteessaseteasess`; A2: [0.25, -1.18] -> fail.

### Best candidate per cipher (matcher)

- B3: rz 6.678 (z_ref 6.108, 40 slips) at word 572668 of T05515 `unitedstatescon185offigoog`, hs1; decode `aassaeatsaatissassssotsstoasasttetstsssassaaatasssoteassastsatsaatsaaaastaatssss`.
- B1 part 2: rz 6.258 (z_ref 9.49, 104 slips) at word 59836 of T02648 `merceinscitydire00merc`, hs1; decode `efmrlechfhenjarranneseeemewefeagjerswenmeeweedmjmlrcsseebeesafreebeesbewbeeeeref`.
- B1 (whole): rz 7.966 (z_ref 5.62, 96 slips) at word 112635 of T05391 `unitedstatescon04offigoog`, hs1; decode `essteesenseeesseeesssesesseessssersetisssedeasssseeksesassesseseeseesstseeessess`.

### Highest value per group

| Group | B3: rz (threshold 10.08) | B1 part 2: rz (threshold 14.13) | B1 (whole): rz (threshold 11.86) | B3: exact z (threshold 14.572) | B1 part 2: exact z (threshold 14.572) | B1 (whole): exact z (threshold 14.572) |
|---|---|---|---|---|---|---|
| Google Books scans | 6.678 | 6.242 | 7.966 | 8.64 | 7.691 | 8.431 |
| National Library of Medicine scans | 5.399 | 5.021 | 5.455 | 6.418 | 5.971 | 6.012 |
| Other library scans (Internet Archive scanning centers) | 6.042 | 6.258 | 6.357 | 9.19 | 7.352 | 6.759 |
| All items | 6.678 | 6.258 | 7.966 | 9.19 | 7.691 | 8.431 |

## Bands

From the matcher's control power (in brackets), by the frozen rule.

| Group | Event rate | B3 | B1 part 2 | B1 (whole) |
|---|---|---|---|---|
| Google Books scans | 1.33% | too weak to decide (0.25) | too weak to decide (0.00) | too weak to decide (0.00) |
| National Library of Medicine scans | 0.75% | evidence against (0.57) | too weak to decide (0.00) | too weak to decide (0.05) |
| Other library scans (Internet Archive scanning centers) | 0.94% | too weak to decide (0.48) | too weak to decide (0.00) | too weak to decide (0.03) |

Within each group, the items measured at 1.25% or less:

| Group | Items (words) | B3 | B1 part 2 | B1 (whole) |
|---|---|---|---|---|
| Google Books scans | 4 (862,346) | not tested (0.67) | not tested (0.00) | not tested (0.00) |
| National Library of Medicine scans | 12 (1,752,181) | evidence against (0.59) | too weak to decide (0.00) | too weak to decide (0.07) |
| Other library scans (Internet Archive scanning centers) | 48 (7,387,490) | evidence against (0.65) | too weak to decide (0.00) | too weak to decide (0.06) |

The bands apply to a cipher and group in which no candidate survives the acceptance rule.

## Coverage

- **Files**: 6,282 T2 text layers verified; 5,740 in the family (0 flagged serial by the catalog title or collection); 542 dropped (Step 0).
- **Words**: 1,016,347,677 (hyphenated = 1), 1,021,257,456 (hyphenated = 2).
- **Not scanned by the matcher** (fewer words than the largest number + 2,000, i.e. a unit under 2,000 starts): 105 kept items for B3, 196 for B1 and B1 part 2 (196,836 and 551,246 words). The exact pipeline scans them all.
- **Frame**: tier T2 of the manifest of 2026-12-10 (US-imprint serials by the catalog's publisher and title fields, and US libraries' items with a US subject and no place; English; dated 1801-1822 by the catalog; held items removed). The classification reads catalog fields, not title pages; the archive's year field is unreliable for some serials (M8.82's manifest notes about a thousand Congressional Serial Set volumes misdated into 1801-1822).
- **Not covered**: T3 (British and other imprints), T4 (no place); T2 items with no text layer; reading rules on units (printed lines, sections); key texts in other languages.

## Deviations from M8.82

Decided before the freeze, with no real cipher scored on these texts:

1. **Units under 2,000 starts are not scanned by the matcher** (M8.82: a text was scanned if it had the target's largest number + 500 words; here + 2,000, so every unit has at least 2,000 starts). M8.82's lesson: four of its five matcher crossings, and the shuffled B3's 15.1, came from units of very short texts, where rz is standardized by the median and MAD of only 10 to 20 candidates. The cut was read from M8.82's shuffled-cipher scan over every unit of the T1 family (null data, no real cipher): units under 1,000 starts gave shuffled maxima up to 15.1 (B3), 7.0 (B1 part 2) and 5.8 (B1), units of 1,000-2,000 starts 13.8, 6.6 and 8.2; units of 2,000 or more none above 7.9, 7.3 and 7.0. The exact-count pipeline still scans every kept item.
2. **A shuffled-cipher scan over every unit before the freeze, and a fourth threshold term.** M8.82 ran this scan after its real pass, and it showed the frozen thresholds let chance through. Here it runs before the freeze (every hs1 unit of every item, a new seeded shuffle of the target's own numbers per unit), and the frozen threshold is the largest of four numbers: the synthetic null's GPD upper 95% over the family's windows, the 3% shuffle null's GPD upper 95% over the windows, the highest rz any null reached (this scan included), and the GPD upper 95% of this scan's per-unit maxima (tail above their 0.99 quantile; about 36,000 to 40,000 maxima instead of M8.82's 1,114 to 2,275) taken to alpha = 0.01 over all the family's units (both conventions for B3). M8.82 dropped that last term as unstable when fitted to its small 3% null with short units in it; the held-out check here (fit on half the items, test on the other half) shows whether it is stable.
3. **The shuffle check after the pass** (pre-registered for a crossing, as M8.82) uses a second seed, since the first shuffle over every unit is now part of the calibration.
4. **Groups by scanner, as M8.82** (Google Books, National Library of Medicine, other library scans); serials and other items are not split, since the OCR quality, not the kind of item, sets the power.
5. **Seed 886**; everything else as M8.82: 3% synthetic and 3% shuffle nulls, one exact-pipeline null round, 60 control trials per group, target and arm (15 for the no-slip exact arm), the OCR measured on a seeded sample (every item with a Gutenberg match up to 800, up to 2,000 items with another scan of the same title, at most two partners each), B1[207:] not scanned separately.
6. **The fourth term proved unstable, and is kept.** The held-out check of the per-unit-maxima fit (decided in the code committed in d338910, before any null ran) shows the fit is not stable even with 42,000 to 43,000 unit maxima: fitted on one half of the items its upper 95% is 8.34 (B3), 13.76 (B1 part 2), 8.81 (B1); on the other half 20.49, 22.88, 20.93. On the whole family it is 10.08, 14.14 and 11.86, far above the highest shuffled unit maximum (7.72, 7.24, 7.34). The tail of the unit maxima is shaped by a handful of values, so the extrapolation to 1 in 4 to 9 million swings widely. The committed rule is kept as written (no rule was changed after the nulls were seen): the frozen thresholds are therefore conservative, and the control power at them is low. Decided after the nulls and controls, before any real cipher was scored: a **sensitivity read** at the highest rz any null reached (7.72, 7.24, 7.34), with its control power reported. It is not a threshold at alpha = 0.01 (one family's null maximum is about the median of the family maximum), gives no band, and its real candidates go through A2 and A4 like crossings. It shows what the unstable term costs.
7. **Pipeline test on M8.82's texts.** Before the T2 texts arrived, the whole pipeline (every stage, the real pass included) was run in a scratch folder on 30 T1 items that M8.82 had already scanned and reported, to check the code; nothing from it is used here, and no T2 text was scored.

After the real pass:

8. **Module edited after the pass, for the report only** (2026-12-24): the A4 reading of the five exact-pipeline crossings' key spans (by eye, recorded in `A4_READ` in the module) and the bottom-line wording that states it. No threshold, score, band or stage changed. The frozen file's `module_sha256` is the module as committed in the freeze commit (e15ae6d).

## Files

- Code: `beale/m886_ia_t2.py` (stages `step0 refs ocr xnull mnull snull rates controls ushuf freeze mark xscan mscan a2 posthoc report`), driving `beale/m882_ia_rest.py` and `beale/m844_virginia_imprints.py` unchanged; runners `beale/m886_prefreeze.sh`, `beale/m886_run.sh`; manifest `beale/m886_manifest.py`; fetch `beale/m886_fetch.py`.
- `data/raw/ia_t2.planned_manifest.tsv`, `data/raw/ia_t2.summary.json`, `data/raw/ia_t2.manifest.tsv` (per file: size, md5 check, sha256), `data/raw/ia_t2.fetch.log`, `data/raw/ia_t2.run.log`, `data/raw/ia_t2_meta/requests.log`.
- `results/ia_t2.json`; `data/derived/ia_t2/` (untracked): `step0.json`, `streams/`, `refs/`, `refs.json`, `ocr_books*.jsonl`, `align/`, `xnull.json`, `mnull_*`, `snull_*`, `ushuf/`, `controls.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.
