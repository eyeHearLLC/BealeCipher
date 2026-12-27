Status: done (2026-12-13 07:09). 7,913 texts (861,727,916 words) scanned with M8.44's exact-count pipeline and OCR-tolerant matcher for B3, B1 part 2 and B1; 9 candidate(s) at or above a frozen threshold, recorded below; none is called a find here. Thresholds frozen in commit 87131e8 (2026-12-11T15:48:17-05:00).

# M8.82 (H300): key scan of the Internet Archive's American books and pamphlets of 1801-1822 beyond the Virginia subset

## Bottom line

- **No find. 5 matcher unit candidate(s) and 4 exact-pipeline candidate(s) are at or above a frozen threshold** (3 for B1 (whole), 1 for B3, 1 for B1 part 2); 0 of 5 matcher candidates pass the held-out-halves check (A2). Details under Result.
- The 4 exact-pipeline crossings are alphabet walks (the construction-source detector) in 3 texts, each a list (catalog, subscribers' names); they fail A4.
- Shuffle check (pre-registered for a crossing): one shuffle of B3's numbers over the same 37,849 units gives 3 unit(s) at or above 7.17 (highest 15.117); the real cipher gives 1 (highest 7.311).
- Shuffle check (pre-registered for a crossing): one shuffle of B1 part 2's numbers over the same 37,135 units gives 7 unit(s) at or above 6.40 (highest 7.265); the real cipher gives 1 (highest 7.067).
- Shuffle check (pre-registered for a crossing): one shuffle of B1 (whole)'s numbers over the same 37,135 units gives 2 unit(s) at or above 7.14 (highest 8.229); the real cipher gives 2 (highest 12.605).
- **B3** (highest matcher rz 7.311 against 7.17; frozen bands): Google Books scans evidence against (0.58); National Library of Medicine scans evidence against (0.92); Other library scans (Internet Archive scanning centers) evidence against (0.75).
- **B1 part 2** (highest matcher rz 7.067 against 6.40; frozen bands): Google Books scans too weak to decide (0.08); National Library of Medicine scans too weak to decide (0.28); Other library scans (Internet Archive scanning centers) too weak to decide (0.18).
- **B1 (whole)** (highest matcher rz 12.605 against 7.14; frozen bands): Google Books scans too weak to decide (0.33); National Library of Medicine scans evidence against (0.53); Other library scans (Internet Archive scanning centers) too weak to decide (0.45).
- **Read with the shuffle check.** The frozen thresholds let chance through (Result), so the bands are read at rz 8.0 as well: B3 stays evidence against in all three groups and closed for the low-error items of the National Library of Medicine and other library scans; B1 part 2 is too weak to decide everywhere; B1 is too weak to decide in all three groups (the frozen 'evidence against' for the National Library of Medicine group, power 0.53, does not survive rz 7.5). Even at 8.0 chance can still cross in the units of very short texts, where the shuffled B3 reached 15.1; those units hold little of the family's text.
- The exact pipeline's frozen word and letter threshold is z 10.344 (the tail fit of its null over 12,806,082,574 starts), so its own power on synthetic keys is at most 0.28; the bands rest on the matcher.

## Question

Is B3, B1 part 2 or B1 a book cipher keyed on an American book or pamphlet of 1801-1822 that the Internet Archive holds as a scan with an OCR text layer, beyond the Virginia subset that M8.44 scanned? The texts are uncorrected OCR, so the second question is how much such a scan can see, group by group.

## Design

M8.44's pipelines, imported unchanged (`beale/m844_virginia_imprints.py`; this workstream's module `beale/m882_ia_rest.py` points it at its own inputs, seed and groups):

- **Texts.** The `_djvu.txt` layer of each verified item; Google's preface page and page stamps removed, lines of numerals dropped, line-end hyphens joined. Everything else stays as the OCR gives it.
- **Exact-count pipeline**: as M8.44 (gutenberg_scan.score_body, letter_scan.score_letters, slip refinement of the top 3 raw starts of items of >= 20,000 words).
- **OCR-tolerant matcher** (M8.8, M8.36b, M8.44): in every window of 60 starts the best exact-count start is refined against word splits, merges, drops and insertions and Beale's marker slips; `rz` is the refined z standardized within its scan unit. A text is cut into units of 24,000 starts, a last piece under 8,000 joined to the unit before it (one unit for a text of up to 32,000 starts); a text is scanned for a target only if it has the target's largest number + 500 words. B3 is scanned with a hyphenated word counted as one word and as two; B1 part 2 and B1 as one.
- **Targets**: B3; B1 part 2 = `B1[206:]`; B1 whole. B1[207:] is the same less its first number: a key for B1[207:] is a key for B1[206:] with one wrong number, which both pipelines tolerate, so it is not scanned separately (as M8.44). B1's numbers <= 1312 (Beale's Declaration numbering ends at 1312) are also scored by the exact pipeline.
- **Groups**: by who scanned the book, since that sets the OCR quality: Google Books scans (1,935 items, 353,301,958 words); National Library of Medicine scans (1,118 items, 56,258,882 words); Other library scans (Internet Archive scanning centers) (4,860 items, 452,167,076 words).

## Step 0: the texts

Approved: 8,195 T1 text layers, 5,904,994,301 bytes. **Fetched and verified: 8,195** (5,904,994,301 bytes); not fetched: 0. **7,913 kept** of 8,195, **861,727,916 words** (hyphenated = 1; 864,569,299 as two), 3,877,381,996 letters.

| Group | Items | Words | Long enough for B3 (975) | Long enough for B1 (2,906) | Scanned by the matcher: B3 / B1 |
|---|---|---|---|---|---|
| Google Books scans | 1,935 | 353,301,958 | 1,935 | 1,935 | 1,935 / 1,935 |
| National Library of Medicine scans | 1,118 | 56,258,882 | 1,118 | 1,026 | 1,102 / 993 |
| Other library scans (Internet Archive scanning centers) | 4,860 | 452,167,076 | 4,860 | 4,738 | 4,821 / 4,680 |
| All items | 7,913 | 861,727,916 | 7,913 | 7,699 | 7,858 / 7,608 |

**Dropped (282):** 95 not English or unreadable OCR, 187 too short (M8.44's rules: fewer than 975 words; under 10% of tokens common English function words). The list is in the JSON.

## Measured OCR error (before any scoring)

Each measured book is aligned (m836's segment aligner) to Gutenberg copies the project holds whose author and title match the catalog record, and to up to two other scans of the same title in this set (a seeded sample; the family is too large to align every pair). An event is a change of the running word offset; edition differences count. A rate from two scans is halved. A book with fewer than 1,000 aligned words takes its group's pooled rate and is unmeasured.

| Group | Items | Measured items | Share of the group's words in measured items | Event rate per word | Wrong first letter |
|---|---|---|---|---|---|
| Google Books scans | 1,935 | 365 | 16% | 1.51% | 6.40% |
| National Library of Medicine scans | 1,118 | 206 | 35% | 0.99% | 3.82% |
| Other library scans (Internet Archive scanning centers) | 4,860 | 991 | 28% | 1.20% | 3.86% |

Measured items: 1562 (348 against a clean copy, 1214 from two scans).

## Pre-registration (frozen 2026-12-11 15:48:06 EST, before any real cipher was scored on these texts)

Frozen file: `data/derived/ia_rest/frozen.json` (untracked folder; its content is in `results/ia_rest.json` under `frozen`). The freeze commit's subject is "M8.82: threshold and control power frozen before the real IA 1801-1822 T1 pass".

**Seen before the freeze.** No real cipher was scored on these texts before this freeze. The design is M8.44's; what was seen first is the texts themselves (step 0), the OCR measurement, the nulls (synthetic and shuffled ciphers) and the planted controls.

### Exact-count pipeline

- **Null**: 1 round(s) of shuffled B3, B1, B1 <= 1312 and B1 part 2 through every item and stream: 12,806,082,574 starts per round; family maximum per round [7.177]; z expected 0.01 times in a family of this size, from the tail fit: 10.344.
- **Threshold, word and letter z: 10.344** (the larger of 7.0 and the fitted value). Alphabet walk: z >= 7.0.
- **Slip refinement**: K = {'B3': 34830, 'B1_part2': 34830}; gain threshold {'B3': 3.309, 'B1_part2': 3.139} (drift_refine's null tail (zconst >= 3.5) at this K, alpha = 0.01).
- **Found**: the best start within 12 words of the true start has z >= the z threshold, or (B3, B1 part 2; items of >= 20,000 words) it is among the item's top 3 raw starts and its slip refinement gains >= the gain threshold (m836_period_targets.detect).

### OCR-tolerant matcher

**Nulls.** Synthetic: newspapers_scan.synth_cipher (the target's length and number distribution, English plaintext, Beale-style slips, keyed on a pool book) over a random 3% of the (item, convention, unit) triples. Shuffled: a seeded shuffle of the target's own numbers, new for each unit, over another random 3% of the triples. **Threshold rule**: the largest of: the synthetic null's GPD upper 95% (alpha = 0.01 over the family's K windows), the shuffle null's GPD upper 95% over K, and the highest rz either null reached. The fit to the shuffle null's per-unit maxima is reported and not used (see Deviations).

| Cipher | Units in the scan | K (windows) | Null units, synthetic / shuffled | Synthetic GPD upper 95% | Shuffled GPD upper 95% | Highest null rz | Shuffled unit maxima GPD, point / upper 95% (not used) | **Threshold** |
|---|---|---|---|---|---|---|---|---|
| B3 | 75,830 | 28,521,995 | 2,275 / 2,275 | 6.42 | 7.17 | 5.56 | 8.21 / 11.18 | **7.17** |
| B1 part 2 | 37,135 | 13,985,763 | 1,114 / 1,114 | 5.28 | 6.40 | 5.87 | 16.28 / 42.42 | **6.40** |
| B1 (whole) | 37,135 | 13,985,763 | 1,114 / 1,114 | 6.80 | 7.14 | 5.84 | 9.23 / 15.46 | **7.14** |

**Found.** a candidate whose decode matches at least 25% of the planted plaintext (newspapers.KEY_ACC) has rz >= the target's threshold, in the unit that holds the key.

### Controls

60 trials per group, target and arm (15 for the no-slip exact arm). Every planted key has Beale-style slips (5 in 81 ten-word intervals), homophones weighted like the target's numbers and an English plaintext; a hyphenated word counts as one.

- **Synthetic, matcher**: a clean book slice is numbered, re-noised at the item's measured rate (its group's pooled rate if unmeasured) and spliced into one scan unit of an item of the group, drawn in proportion to its starts.
- **Synthetic, exact pipeline**: the key is numbered on the item's own stream, which is then re-noised at the item's rate. `exact` is the same with no slips and no noise.
- **Natural (reprints), both pipelines on one cipher**: the key is numbered on a clean copy or a second scan, from a word the OCR measurement aligned, and searched in the item's own OCR text.

Power with Wilson 95% intervals:

| Group | Event rate | Cipher | Matcher, synthetic | Matcher, natural | Exact, synthetic | Exact, natural | Exact, no slips or noise | **Matcher power for the band** | Band if nothing crosses |
|---|---|---|---|---|---|---|---|---|---|
| Google Books scans | 1.51% | B3 | 51/60 = 0.85 (0.74-0.92) | 35/60 = 0.58 (0.46-0.70) | 4/60 = 0.07 (0.03-0.16) | 0/60 = 0.00 (0.00-0.06) | 15/15 = 1.00 (0.80-1.00) | **0.58** (m_nat (goog)) | evidence against |
| Google Books scans | 1.51% | B1 part 2 | 9/60 = 0.15 (0.08-0.26) | 5/60 = 0.08 (0.04-0.18) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 14/15 = 0.93 (0.70-0.99) | **0.08** (m_nat (goog)) | too weak to decide |
| Google Books scans | 1.51% | B1 (whole) | 22/60 = 0.37 (0.26-0.49) | 20/60 = 0.33 (0.23-0.46) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 15/15 = 1.00 (0.80-1.00) | **0.33** (m_nat (goog)) | too weak to decide |
| National Library of Medicine scans | 0.99% | B3 | 56/60 = 0.93 (0.84-0.97) | 55/60 = 0.92 (0.82-0.96) | 17/60 = 0.28 (0.18-0.41) | 18/60 = 0.30 (0.20-0.42) | 15/15 = 1.00 (0.80-1.00) | **0.92** (m_nat (nlm)) | evidence against |
| National Library of Medicine scans | 0.99% | B1 part 2 | 17/60 = 0.28 (0.18-0.41) | 17/60 = 0.28 (0.18-0.41) | 1/60 = 0.02 (0.00-0.09) | 3/60 = 0.05 (0.02-0.14) | 15/15 = 1.00 (0.80-1.00) | **0.28** (m_syn) | too weak to decide |
| National Library of Medicine scans | 0.99% | B1 (whole) | 35/60 = 0.58 (0.46-0.70) | 32/60 = 0.53 (0.41-0.65) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 15/15 = 1.00 (0.80-1.00) | **0.53** (m_nat (nlm)) | evidence against |
| Other library scans (Internet Archive scanning centers) | 1.20% | B3 | 54/60 = 0.90 (0.80-0.95) | 45/60 = 0.75 (0.63-0.84) | 13/60 = 0.22 (0.13-0.34) | 11/60 = 0.18 (0.11-0.30) | 15/15 = 1.00 (0.80-1.00) | **0.75** (m_nat (lib)) | evidence against |
| Other library scans (Internet Archive scanning centers) | 1.20% | B1 part 2 | 16/60 = 0.27 (0.17-0.39) | 11/60 = 0.18 (0.11-0.30) | 1/60 = 0.02 (0.00-0.09) | 1/60 = 0.02 (0.00-0.09) | 15/15 = 1.00 (0.80-1.00) | **0.18** (m_nat (lib)) | too weak to decide |
| Other library scans (Internet Archive scanning centers) | 1.20% | B1 (whole) | 33/60 = 0.55 (0.42-0.67) | 27/60 = 0.45 (0.33-0.57) | 0/60 = 0.00 (0.00-0.06) | 0/60 = 0.00 (0.00-0.06) | 14/15 = 0.93 (0.70-0.99) | **0.45** (m_nat (lib)) | too weak to decide |

Items with their own measured rate at or below 1.25% (the only ones a closed band can cover):

| Group | Items | Words (share of the group) | Cipher | Matcher, natural trials in these items | Band for these items |
|---|---|---|---|---|---|
| Google Books scans | 17 | 2,291,255 (1%) | B3 | 2/2 = 1.00 (0.34-1.00) | not tested |
| Google Books scans | 17 | 2,291,255 (1%) | B1 part 2 | 0/6 = 0.00 (0.00-0.39) | not tested |
| Google Books scans | 17 | 2,291,255 (1%) | B1 (whole) | 2/2 = 1.00 (0.34-1.00) | not tested |
| National Library of Medicine scans | 98 | 7,184,542 (13%) | B3 | 33/34 = 0.97 (0.85-0.99) | closed |
| National Library of Medicine scans | 98 | 7,184,542 (13%) | B1 part 2 | 12/25 = 0.48 (0.30-0.67) | too weak to decide |
| National Library of Medicine scans | 98 | 7,184,542 (13%) | B1 (whole) | 17/23 = 0.74 (0.54-0.88) | evidence against |
| Other library scans (Internet Archive scanning centers) | 295 | 28,772,841 (6%) | B3 | 21/23 = 0.91 (0.73-0.98) | closed |
| Other library scans (Internet Archive scanning centers) | 295 | 28,772,841 (6%) | B1 part 2 | 10/20 = 0.50 (0.30-0.70) | evidence against |
| Other library scans (Internet Archive scanning centers) | 295 | 28,772,841 (6%) | B1 (whole) | 13/18 = 0.72 (0.49-0.88) | evidence against |

**Band rule.** Per group and cipher (acceptance rule C with M8.8's rule), from the OCR-tolerant matcher's control power: closed needs power >= 0.80 and the group's measured event rate <= 1.25%; power >= 0.80 with a higher rate, or power 0.50-0.80: evidence against; below 0.50: too weak to decide. The power is the lower of the synthetic and the natural arm (a group with fewer than 12 natural trials uses the synthetic arm alone). A group is closed only if at least 80% of its words lie in items whose own measured rate is at most 1.25%; otherwise it is evidence against at best, and the closed band is given for those items alone from the natural trials placed in them. The exact pipeline's power is reported beside it. Bands are given per group; no band is pooled over the groups.

**After the pass.** Any candidate at or above a frozen threshold goes through the acceptance rule: A2 (held-out halves, z >= 3 in both directions, m836b's method), then A3-A7. If a matcher threshold is crossed, one seeded shuffle of that target is scanned over every unit (as M8.44's post hoc check) and reported beside it; it changes no threshold and no band.

## Result

### OCR-tolerant matcher

| Cipher | Convention | Items scanned | Units scanned | Highest rz | Threshold | Item, unit |
|---|---|---|---|---|---|---|
| B3 | hs1 | 7,858 | 37,849 | 7.311 | 7.17 | R01010 `2575069R.nlm.nih.gov` (National Library of Medicine scans), unit 0 |
| B3 | hs2 | 7,860 | 37,981 | 7.093 | 7.17 | R05822 `plantae00eddy` (Other library scans (Internet Archive scanning centers)), unit 0 |
| B1 part 2 | hs1 | 7,608 | 37,135 | 7.067 | 6.40 | R01715 `americaneditiono12nichrich` (Other library scans (Internet Archive scanning centers)), unit 10 |
| B1 (whole) | hs1 | 7,608 | 37,135 | 12.605 | 7.14 | R00759 `2565065R.nlm.nih.gov` (National Library of Medicine scans), unit 0 |

### Exact-count pipeline

Items scanned: 7,913.

| Statistic | Cipher | Highest value | Threshold | Item |
|---|---|---|---|---|
| alphabet walk z (hyphenated = 1) | B1 part 1 | 6.607 | 7.0 | R05161 `memoirsofeminent00gibb` |
| alphabet walk z (hyphenated = 1) | B1 part 2 | 6.798 | 7.0 | R03182 `discoursesdeli00gree` |
| alphabet walk z (hyphenated = 1) | B3 | 7.503 | 7.0 | R01329 `acataloguebooks02philgoog` |
| alphabet walk z (hyphenated = 2) | B1 part 2 | 6.368 | 7.0 | R06457 `reportscasesarg17blacgoog` |
| alphabet walk z (hyphenated = 2) | B3 | 8.023 | 7.0 | R02624 `catalogueofplant00torr` |
| letter z | B1 part 2 | 6.986 | 10.344 | R03925 `gpl_1832291` |
| letter z | B3 | 7.191 | 10.344 | R03925 `gpl_1832291` |
| refinement gain (hyphenated = 1) | B1 part 2 | 1.85 | 3.139 | R05910 `poeticalworksofj0002trum` |
| refinement gain (hyphenated = 1) | B3 | 2.302 | 3.309 | R07977 `workscorneliust02tacigoog` |
| refinement gain (hyphenated = 2) | B1 part 2 | 1.687 | 3.139 | R01670 `alettertoaprotes00galluoft` |
| refinement gain (hyphenated = 2) | B3 | 2.078 | 3.309 | R02738 `chronologicaltab01shal` |
| word z (hyphenated = 1) | B1 (whole) | 6.981 | 10.344 | R01477 `actsstateohio60statgoog` |
| word z (hyphenated = 1) | B1 numbers <= 1312 | 6.719 | 10.344 | R01423 `actsstateohio116statgoog` |
| word z (hyphenated = 1) | B1 part 2 | 6.188 | 10.344 | R01497 `actsstateohio80statgoog` |
| word z (hyphenated = 1) | B3 | 6.881 | 10.344 | R01460 `actsstateohio43statgoog` |
| word z (hyphenated = 2) | B1 part 2 | 6.48 | 10.344 | R01477 `actsstateohio60statgoog` |
| word z (hyphenated = 2) | B3 | 6.885 | 10.344 | R01460 `actsstateohio43statgoog` |

### Candidates at or above a threshold

- Matcher: R00759 `2565065R.nlm.nih.gov` (National Library of Medicine scans), B1 (whole), hs1, unit 0: rz 12.605 against 7.14 (z_ref 5.592, slips 160.0), start word 329; decode `ateasdwooatdiscehpsidresmedsthfssadimtiresaliwmbtwtainwitmboeastcftsatceobapapetfarttieaha` (index of coincidence 0.093); held-out halves (A2, z >= 3 needed in both): [1.04, 0.75] -> fail.
- Matcher: R00609 `2558042R.nlm.nih.gov` (National Library of Medicine scans), B1 (whole), hs1, unit 0: rz 10.395 against 7.14 (z_ref 5.096, slips 152.0), start word 606; decode `fhtptfimitiabonfofmtenotffancftptaegottnlatoltaapidlatiowfintoebafiaotaototatnoadioftilnot` (index of coincidence 0.132); held-out halves (A2, z >= 3 needed in both): [-0.16, 1.74] -> fail.
- Matcher: R01010 `2575069R.nlm.nih.gov` (National Library of Medicine scans), B3, hs1, unit 0: rz 7.311 against 7.17 (z_ref 6.794, slips 160.0), start word 280; decode `tsunsettsstbocabbsheahncoatthtcbitatsasshrwslishsfaceotststhabhdreathoacpetufdsfastettlrct` (index of coincidence 0.102); held-out halves (A2, z >= 3 needed in both): [0.57, 0.24] -> fail.
- Matcher: R00609 `2558042R.nlm.nih.gov` (National Library of Medicine scans), B1 (whole), hs1, unit 0: rz 7.255 against 7.14 (z_ref 4.332, slips 104.0), start word 771; decode `npsaplagfwfoweetitoaitflimooaootdoiaopooetptootleoabttatiitaptafvpfcapeatfcfwefcotrupielie` (index of coincidence 0.116); held-out halves (A2, z >= 3 needed in both): [1.92, 1.97] -> fail.
- Matcher: R01715 `americaneditiono12nichrich` (Other library scans (Internet Archive scanning centers)), B1 part 2, hs1, unit 10: rz 7.067 against 6.40 (z_ref 4.724, slips 88.0), start word 240438; decode `stgasbupoteeetoiwosetiavidtwedamintthitsaciatwacesabatotevitsaoaravbaetitbatnostainibtntte` (index of coincidence 0.101); held-out halves (A2, z >= 3 needed in both): [0.56, -1.32] -> fail.
- Exact pipeline: R02624 `catalogueofplant00torr` (Other library scans (Internet Archive scanning centers)), alpha (split), B3: z 8.02301447284691 against 7.0, start 21110; decode `opjitiirhjlhpphsqjtmslfbbhhhihmwcirphbbilhljlssnhhghimlbohistilsmmgsiknpmhsfhhhhijkhillbbl`; tags: decode_ioc 0.0874, index_like 0.74, cap_density 0.427; key span begins "Goose foot Grape Grass of Parnassus Grass poly Grass wrack Green briat Hedge hyssop Hedgehog grass Hedge musta"; A4: fails: the key span is a list of plant names in alphabetical order (a catalog of plants).
- Exact pipeline: R01329 `acataloguebooks02philgoog` (Google Books scans), alpha, B3: z 7.503209194835683 against 7.0, start 230639; decode `tsdbgfowbfcdhbcmcfvpsgecaebababgkecbageeducfcbptabaifacetbcbsbdpohwsbcmhdbswbbbbdffbeccbcc`; tags: decode_ioc 0.0897, index_like 0.682, cap_density 0.944; key span begins "Newton Wood Poetty and the Drama Ad son Appolloniiu JEschyhis Ariosto Aikin Aristophanes Akenside Armstrong An"; A4: fails: the key span is a library catalog, authors' names in alphabetical order.
- Exact pipeline: R01329 `acataloguebooks02philgoog` (Google Books scans), alpha (split), B3: z 7.507350084977738 against 7.0, start 231499; decode `tsdbgfowbfcdhbcmcfvpsgecaebababgkecbageeducfcbptabaifacetbcbsbdpohwsbcmhdbswbbbbdffbeccbcc`; tags: decode_ioc 0.0897, index_like 0.682, cap_density 0.944; key span begins "Newton Wood Poetty and the Drama Ad son Appolloniiu JEschyhis Ariosto Aikin Aristophanes Akenside Armstrong An"; A4: fails: the key span is a library catalog, authors' names in alphabetical order.
- Exact pipeline: R02310 `bankstamarapoem00carrgoog` (Google Books scans), alpha (split), B3: z 7.324701454747939 against 7.0, start 644; decode `plpprdaomnmmfasicsrvcrrpmarerwmneenolrhpprmncmwtlmrbdgmhpmmaacptwmitrpjnomtsmmmmnsmmemcppm`; tags: decode_ioc 0.0837, index_like 0.547, cap_density 0.419; key span begins "Dock S Mr Lanyon Surgeon Camborne Mr Lamport Plymouth copies R M Leake esq London Mr May Gun Wharf Dock"; A4: fails: the key span is a list of subscribers' names and towns in the front matter of a book of poems.

**Where the matcher's crossings fall** (an observation after the pass; it changes no threshold and no band): R00759 (B1 (whole)): 595 starts, 10 candidates in the unit; R00609 (B1 (whole)): 975 starts, 17 candidates in the unit; R01010 (B3): 1,103 starts, 19 candidates in the unit; R00609 (B1 (whole)): 975 starts, 17 candidates in the unit; R01715 (B1 part 2): 8,342 starts, 140 candidates in the unit. The median unit has about 400 candidates. rz standardizes a candidate by the median and MAD of its own unit, so in a unit of a short text, with 10 to 20 candidates, the scale is poorly estimated and a chance value can reach a high rz. Every crossing fails A2.


### Shuffle check over every unit (pre-registered for a crossing)

| Cipher | Units | Frozen threshold | Shuffled: units at or above | Shuffled: five highest | Real: units at or above | Real: five highest |
|---|---|---|---|---|---|---|
| B3 | 37,849 | 7.17 | 3 | [15.117, 13.842, 7.875, 6.41, 6.353] | 1 | [7.311, 6.595, 6.181, 5.959, 5.92] |
| B1 part 2 | 37,135 | 6.40 | 7 | [7.265, 6.993, 6.758, 6.716, 6.62] | 1 | [7.067, 6.112, 5.975, 5.553, 5.426] |
| B1 (whole) | 37,135 | 7.14 | 2 | [8.229, 7.223, 7.033, 6.9, 6.386] | 2 | [12.605, 10.395, 7.088, 6.629, 6.533] |

**Every frozen matcher threshold lets chance through over this family.** The shuffled ciphers, which no key can fit, reach each threshold in as many units as the real ciphers do or more, and their highest values lie in short texts (one or two units with few candidates). The real crossings are what chance gives at these thresholds, and the frozen bands overstate what the scan shows by the margin the table below measures.

**Control power at higher thresholds** (post hoc, from the stored control trials, same arms and band rule; 7.5 and 8.0 are round values above the shuffled maxima in units of long texts, not calibrated thresholds). In brackets: the items measured at 1.25% or less.

| Cipher | rz threshold | Google Books scans | National Library of Medicine scans | Other library scans (Internet Archive scanning centers) |
|---|---|---|---|---|
| B3 | 7.17 (frozen) | 0.58 evidence against [1.00 not tested] | 0.92 evidence against [0.97 closed] | 0.75 evidence against [0.91 closed] |
| B3 | 7.50 | 0.57 evidence against [1.00 not tested] | 0.88 evidence against [0.97 closed] | 0.75 evidence against [0.91 closed] |
| B3 | 8.00 | 0.52 evidence against [0.50 not tested] | 0.85 evidence against [0.97 closed] | 0.72 evidence against [0.91 closed] |
| B1 part 2 | 6.40 (frozen) | 0.08 too weak to decide [0.00 not tested] | 0.28 too weak to decide [0.48 too weak to decide] | 0.18 too weak to decide [0.50 evidence against] |
| B1 part 2 | 7.50 | 0.02 too weak to decide [0.00 not tested] | 0.12 too weak to decide [0.40 too weak to decide] | 0.08 too weak to decide [0.25 too weak to decide] |
| B1 part 2 | 8.00 | 0.02 too weak to decide [0.00 not tested] | 0.05 too weak to decide [0.36 too weak to decide] | 0.05 too weak to decide [0.15 too weak to decide] |
| B1 (whole) | 7.14 (frozen) | 0.33 too weak to decide [1.00 not tested] | 0.53 evidence against [0.74 evidence against] | 0.45 too weak to decide [0.72 evidence against] |
| B1 (whole) | 7.50 | 0.28 too weak to decide [1.00 not tested] | 0.48 too weak to decide [0.65 evidence against] | 0.40 too weak to decide [0.61 evidence against] |
| B1 (whole) | 8.00 | 0.23 too weak to decide [1.00 not tested] | 0.40 too weak to decide [0.61 evidence against] | 0.37 too weak to decide [0.56 evidence against] |

B3's bands do not move between 7.17 and 8.0. B1's do: at 7.5 the National Library of Medicine group falls from 'evidence against' to 'too weak to decide'. B1 part 2 is too weak to decide at every threshold.

### Best candidate per cipher (matcher)

- B3: rz 7.311 (z_ref 6.794, 160 slips) at word 280 of R01010 `2575069R.nlm.nih.gov`, hs1; decode `tsunsettsstbocabbsheahncoatthtcbitatsasshrwslishsfaceotststhabhdreathoacpetufdsf`.
- B1 part 2: rz 7.067 (z_ref 4.724, 88 slips) at word 240438 of R01715 `americaneditiono12nichrich`, hs1; decode `stgasbupoteeetoiwosetiavidtwedamintthitsaciatwacesabatotevitsaoaravbaetitbatnost`.
- B1 (whole): rz 12.605 (z_ref 5.592, 160 slips) at word 329 of R00759 `2565065R.nlm.nih.gov`, hs1; decode `ateasdwooatdiscehpsidresmedsthfssadimtiresaliwmbtwtainwitmboeastcftsatceobapapet`.

### Highest value per group

| Group | B3: rz (threshold 7.17) | B1 part 2: rz (threshold 6.40) | B1 (whole): rz (threshold 7.14) | B3: exact z (threshold 10.344) | B1 part 2: exact z (threshold 10.344) | B1 (whole): exact z (threshold 10.344) |
|---|---|---|---|---|---|---|
| Google Books scans | 6.013 | 6.112 | 5.944 | 6.885 | 6.48 | 6.981 |
| National Library of Medicine scans | 7.311 | 5.553 | 12.605 | 6.329 | 5.827 | 6.052 |
| Other library scans (Internet Archive scanning centers) | 7.093 | 7.067 | 7.088 | 7.191 | 6.986 | 6.201 |
| All items | 7.311 | 7.067 | 12.605 | 7.191 | 6.986 | 6.981 |

## Bands

From the matcher's control power (in brackets), by the frozen rule.

| Group | Event rate | B3 | B1 part 2 | B1 (whole) |
|---|---|---|---|---|
| Google Books scans | 1.51% | evidence against (0.58) | too weak to decide (0.08) | too weak to decide (0.33) |
| National Library of Medicine scans | 0.99% | evidence against (0.92) | too weak to decide (0.28) | evidence against (0.53) |
| Other library scans (Internet Archive scanning centers) | 1.20% | evidence against (0.75) | too weak to decide (0.18) | too weak to decide (0.45) |

Within each group, the items measured at 1.25% or less:

| Group | Items (words) | B3 | B1 part 2 | B1 (whole) |
|---|---|---|---|---|
| Google Books scans | 17 (2,291,255) | not tested (1.00) | not tested (0.00) | not tested (1.00) |
| National Library of Medicine scans | 98 (7,184,542) | closed (0.97) | too weak to decide (0.48) | evidence against (0.74) |
| Other library scans (Internet Archive scanning centers) | 295 (28,772,841) | closed (0.91) | evidence against (0.50) | evidence against (0.72) |

The bands apply to a cipher and group in which no candidate survives the acceptance rule.

## Coverage

- **Files**: 8,195 of 8,195 approved T1 text layers verified; 7,913 in the family; 282 dropped (Step 0).
- **Words**: 861,727,916 (hyphenated = 1), 864,569,299 (hyphenated = 2).
- **Too short**: 55 kept items are left out of the matcher's B3 pass and 305 of its B1 passes (fewer words than the largest number + 500).
- **Frame**: tier T1 of the manifest of 2026-12-10 (American imprint by the catalog's publisher field, book or pamphlet, English, dated 1801-1822 by the catalog; held items removed). The classification reads catalog fields, not title pages; in a look at 25 rows one was an English tract.
- **Not covered**: T2 (US serials), T3 (British and other imprints), T4 (no place); the 64 T1 items with no text layer; reading rules on units (printed lines, sections); key texts in other languages.

## Deviations from M8.44

Decided before the freeze, with no real cipher scored on these texts:

1. **Groups by scanner, not by Virginia class.** The family is one tier (American books and pamphlets), so M8.44's groups (laws, Virginia books, class unsure, newspapers) do not apply. Groups follow who scanned the book, which sets the OCR quality: Google Books scans (identifier ends in `goog`), National Library of Medicine scans (`.nlm.nih.gov`), and other library scans. No newspapers.
2. **OCR measured on a sample.** M8.44 aligned every book that had a clean copy or a second scan. Here, every item with a Gutenberg match by author and title (up to 800, seeded) and a seeded sample of up to 2,000 items that share a title with another scan in this set, each against at most two such scans. Unmeasured items take their group's pooled rate.
3. **Clean copies from the whole local Gutenberg catalog.** M8.44 used a fixed list of four clean copies. Here a Gutenberg book is a candidate when its author shares a name word of four or more letters with the catalog author and its title shares at least two content words and 60% of the shorter title's; the aligner decides.
4. **Matcher null: 3% of the scan units (M8.44: 10%), and a second, shuffled-cipher null.** M8.44's post hoc check found that its synthetic null set B1's threshold too low (a generalized Pareto fit that took the tail to be bounded, from a null eleven times smaller than the family). Here the frozen threshold is the largest of three numbers: the synthetic null's GPD upper 95% over the family's windows, the same for a null of seeded shuffles of the target's own numbers (a new shuffle per unit), and the highest rz either null reached. A fourth term was planned in the code before the nulls ran: a GPD fit to the shuffled null's per-unit maxima, extrapolated to alpha = 0.01 over the family's units. It was dropped before the freeze, after the nulls had run and before any real cipher was scored, because the extrapolation (about 200 points above the 0.90 quantile, carried to a probability of 1 in 3.7 to 7.6 million) was unstable: point / upper 95% of 8.21 / 11.18 for B3, 16.28 / 42.42 for B1 part 2 and 9.23 / 15.46 for B1, while the highest per-unit maximum among the 1,114 to 2,275 null units was 5.56 to 5.87. Those values are reported in the pre-registration table and not used. The pre-registered shuffle check over every unit (item 7) is the guard against a threshold set too low.
5. **Exact pipeline's null: one round (M8.44: six).** One round over this family has more starts than M8.44's six rounds together; the family maximum of a round is reported for one round only.
6. **60 trials per group, target and arm (M8.44: 48 per book group);** 15 for the no-slip exact arm.
7. **Shuffle check over every unit pre-registered.** If a unit crosses a frozen matcher threshold, one seeded shuffle of that target is scanned over every unit as the real pass scans it, and reported beside the crossing (M8.44 added this after the fact).
8. **B1[207:]** is not scanned separately (as M8.44): it is B1[206:] less its first number, so its key is B1[206:]'s key with one wrong number, which both pipelines tolerate.

After the freeze (nothing below changes a frozen threshold, a control result or a frozen band):

1. **The pre-registered shuffle check ran for all three ciphers**, since each had a crossing; its result is under Result.
2. **Module edited after the freeze**: report wording for the crossings (where they fall, the acceptance-rule steps), the A4 reading of the three exact-pipeline crossings' key spans (by eye, recorded in the module), and the post hoc power table at rz 7.5 and 8.0 (M8.44's `posthoc_power`, run with those values). The frozen file's `module_sha256` is the module as committed in the freeze commit (87131e8).

## Files

- Code: `beale/m882_ia_rest.py` (stages `step0 refs ocr xnull mnull snull controls freeze mark xscan mscan a2 posthoc report`), driving `beale/m844_virginia_imprints.py` unchanged; runners `beale/m882_prefreeze.sh`, `beale/m882_run.sh`; fetch `beale/m882_fetch.py`.
- `data/raw/ia_1801_1822_rest.manifest.tsv` (per file: size, md5 check, sha256), `data/raw/ia_1801_1822_rest.fetch.log`.
- `results/ia_rest.json`; `data/derived/ia_rest/` (untracked): `step0.json`, `streams/`, `refs/`, `refs.json`, `ocr_books*.jsonl`, `align/`, `xnull.json`, `mnull_*`, `snull_*`, `controls.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.
