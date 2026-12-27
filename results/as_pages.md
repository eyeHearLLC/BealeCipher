Status: done 2026-12-10 15:45 EST. Tier A (1815–1825) read as 28,284 page streams in column order. No candidate reached the frozen threshold for B3, B1 part 2 (`B1[206:]`, `B1[207:]`) or B1. Every target is **too weak to decide**: at the measured 6–8% OCR error the page-level family of 3.5 million windows needs thresholds that a planted B3 key clears 22% of the time (B1 targets: at most 4%).

## Where it landed

- **The reading order works.** Boxes joined column by column follow Chronicling America's ALTO order on held-out Virginia pages: 0.991 of anchor pairs agree, and 51% of words lie in in-order stretches of 975 words or more. In the release's article order (M8.34's unit) that share is 8%.
- **Coverage rises a great deal.** B3 start words go from 1.24% of tier A to 76.3%. B1 and B1 part 2 go from none to 33.4%. About 24% (B3) and 3% (B1) of start words also lie in one stretch that is both in order and complete.
- **No page keys any target.** The best candidates are B3 rz 6.44 (threshold 7.83), `B1[206:]` 4.62 (6.75), `B1[207:]` 4.55 (6.00) and B1 5.25 (7.41). Every decode is unreadable.
- **Power is what limits it, not reach.** The family is 118 times M8.34's. Natural B3 keys on real reprints are recovered by the matcher 46 times in 54 but clear the threshold 12 times (0.22; Wilson 95% 0.13–0.35). B1-shaped keys almost never clear it at this OCR error (synthetic power 0.001–0.04).
- **Against M8.34:** that scan's "evidence against" for B3 (0.62 on synthetic controls) holds only for keys inside one text box. This one reaches three-quarters of the start words at a third of the power. The two are complementary, and neither closes anything.

# M8.80 (H298): American Stories read page by page, text boxes joined in column order

## Question

M8.34 (`results/american_stories.md`) scanned American Stories' articles. Each article is one text box of at most 1,694 words, so only 1.24% of tier A's start words could hold a B3 key, and no article could hold B1 or B1 part 2 (largest number 2,906). This workstream joins each page's boxes into one stream in printed reading order and scans the streams with M8.34's OCR-tolerant matcher. It asks two things. Does any page of 1815-1825 key B3, B1 part 2 (`B1[206:]`, also `B1[207:]`) or B1 as a word-count book cipher? And how much do the page-level reading and its larger family change the power?

## What the held files hold (step 0, no scoring)

- **The held tarballs carry what the page reading needs.** Each archive member is one page scan with its width and height. Each box has an id, a class (`article`, `headline`, `author`), pixel coordinates (`x0, y0, x1, y1`), a legibility label and its OCR text, and each page lists the release's grouping of boxes into articles. All 28,284 tier A scans were read; no box lacks coordinates. No download was needed.
- **Tier A only (pre-registered scope).** At page level tier B (1880-1886, 3.35 billion words) would be about 56 million B3 windows, several days of compute at the measured rate (about 250 windows/s on two processes), so it is left out. Tier A is 28,284 pages and 115.9 million words.

## Design

- **Unit: the page stream.** All boxes with text are put in reading order by the rule below, their texts are joined with line breaks, and a word hyphenated across a line (or across a box or column break) is joined, as in M8.34. Words are m6 v3 tokens with hyphenated words split (Beale's numbering of the Declaration). A key that runs over a page break is not covered.
- **Reading-order rule** (`order_rule`, frozen in `data/derived/as_pages/rule_frozen.json` and committed in `a946b2e` before the held-out half was read):
  1. Column width = the median width of article boxes of 15 or more words.
  2. Boxes no wider than 1.6 column widths are clustered into columns by their horizontal centers. A gap of more than half a column width starts a new column.
  3. A wider box that spans at least 60% of the columns (and at least 2) cuts the page into horizontal bands.
  4. Within a band, columns are read left to right, each from top to bottom, by the middle of a box's top 150 pixels; a cutting box is read where it falls. Wider boxes that span fewer columns are read in their leftmost column.
- **Validation against Chronicling America's ALTO order.** M8.8 kept the ALTO files of the same page images for the 13 Virginia titles the two sets share. There, Chronicling America's reading order is the TextBlock order, which runs column by column. Each release page is matched to the ALTO page with the same LCCN, date, edition and sequence number. Both are tokenized alike. Anchors are word 5-grams that occur exactly once in each stream. An in-order stretch is a run of anchors in which the stream advances by at most 250 words and the ALTO offset changes by at most 40 (M8.53's rule). Up to 2 isolated disagreeing anchors are skipped: on the development half single false anchors, often boilerplate phrases in advertisements, were splitting long agreeing runs. This change was made before the held-out half was read and applies to every order alike. The issues were split into a development and a held-out half by a seeded hash. The rule was set on the development half only, and the acceptance criterion was written down before the held-out half was read (run.log, 13:04): (a) at least 0.95 of consecutive anchor pairs agree with ALTO, (b) at least 0.40 of words lie in in-order stretches of 975 or more words, (c) both above the two baselines (the release's article order, which is M8.34's unit order, and plain row-major order).
- **Statistic, family, null, threshold: M8.34 tier B's, moved to the page.**
  - In each window of 60 starts the best exact-count start is refined by `newspapers.ocr_refine_batch` (parameters unchanged). z_ref is standardized on the page read as a ring. rz is z_ref standardized by the median and MAD of its group: a title-year with 500 or more windows, otherwise its year's pool, otherwise the tier's.
  - **Family:** every window of all four targets (B3, `B1[206:]`, `B1[207:]`, B1) on every page long enough to hold the target's largest number. K = 3,457,732 windows (B3 1,488,055; each of the other three 656,559).
  - **Null:** one fresh synthetic cipher of the target's shape (`newspapers_scan.synth_cipher`) per group and replicate, scanned over a random 20% of the group's pages, 2 replicates. No real cipher is involved.
  - **List-like windows are set aside** before the threshold is fitted, by tier B's text rule applied to the candidate's key span: capitalized-word share above 0.5, index-like above 0.8, or both above 0.35 and 0.55. The same windows of the real scan are reported apart and cannot count as a hit.
  - **Threshold per target** at α/K (family-wise α = 0.01 over all four targets): the largest of the GPD's bootstrap upper 95% above q99, the largest null rz, and an exponential tail fitted above q99.9.
- **OCR error.** M8.34's reprint finder and word aligner, unchanged, run on the page streams.
- **Controls.** Both kinds use acceptance rule C. A control is found when a candidate whose decode is at least 25% plaintext reaches the threshold. A control's rz is computed from the null's group median and MAD and divided by 1.13, tier B's pre-registered allowance for the real cipher's wider spread.
  - *Natural:* a target-shaped cipher, numbered with Beale-style slips on the clean text of a reprint that a page prints, is scanned against that page's stream. Its key carries the release's own OCR noise, the reading-order rule's slips and any text the boxes left out.
  - *Synthetic:* per title-year, a clean book slice as long as a real eligible page is noised at that title-year's measured rate and event mix. 20 keys per title-year for B3, 10 for each other target.
- **Band power (pre-registered):** the lower of the synthetic power (weighted by eligible pages) and the natural power, the latter used only with at least 20 natural controls. M8.8's closure rule also needs a measured r_total of at most 1.25%, so "closed" is out of reach here; the best possible band is "evidence against".
- **A crossing** is recorded with its decode and never called a find. Its page is rescanned with 10 fresh synthetic ciphers, and if 3 or more reach rz 4.0 the page is cipher-indifferent (logged, not a hit). Held-out halves (acceptance rule A2) run at once, through M8.34's implementation for OCR streams (`held_out_halves`: offset profile fitted on one half, the other half decoded unchanged, z ≥ 3.0 against its own shuffles in both directions). Amendment 3's slip-tolerant check may be used as the second route. The rest of A3-A7 is for the coordinator.

## Reading-order validation (before any scoring)

| Half | Pages | Order | Anchor pairs in order | Breaks per 1,000 words | Words in stretches of ≥ 975 | Words in stretches of ≥ 2,906 | Median stretch |
|---|---|---|---|---|---|---|---|
| development | 8,889 | **rule** | 0.991 | 1.21 | 0.503 | 0.128 | 269 |
| development | 8,889 | release's article order (M8.34) | 0.977 | 3.82 | 0.085 | 0.000 | 82 |
| development | 8,889 | row-major | 0.977 | 3.71 | 0.073 | 0.000 | 92 |
| **held out** | 8,679 | **rule** | **0.991** | **1.21** | **0.507** | **0.124** | 272 |
| held out | 8,679 | release's article order (M8.34) | 0.977 | 3.93 | 0.084 | 0.000 | 81 |
| held out | 8,679 | row-major | 0.977 | 3.82 | 0.074 | 0.000 | 90 |

- **The rule passes all three parts of the criterion on the held-out half.** 0.991 of anchor pairs agree with ALTO (criterion 0.95). 50.7% of words lie in in-order stretches of 975 or more (criterion 0.40), six times the article order's share. 12.4% lie in stretches of 2,906 or more, where no other order reaches any.
- **Most remaining breaks are missing text, not wrong order.** Of the held-out breaks, 0.82 per 1,000 words are places where ALTO is more than 40 words ahead: text that ALTO holds and the release never boxed, often a few lines at a column head or foot. 0.18 are anchor gaps of more than 250 words (unreadable OCR in one stream or the other), and 0.21 are true order disagreements. The article order has 1.98 disagreements per 1,000 words. On one development page checked by hand (Alexandria Gazette, 1818-02-10, page 2) every break fell at a column change: the rule went from the foot of one column to the head of the next, as ALTO does, but ALTO had about 100 more words there.
- **What this means for a key.** A key is followed only where its whole span lies in one in-order stretch. The anchor measure counts "in order" generously across short OCR gaps and strictly at boxes the release left out. So 23.8% (B3) and 2.8% (B1) of start words lie in a stretch long enough to hold the key with no word-count jump that the matcher's ±60-word offsets cannot absorb. The natural controls carry these jumps; the synthetic controls do not.
- 118 held-out and 133 development pages had too few anchors to compare (mostly pages the two OCRs read very differently); they are left out of the table.

## Coverage (inventory, no scoring)

| | Article level (M8.34) | Page level (this workstream) |
|---|---|---|
| Units long enough for B3 (975 words) | 10,290 articles | 28,027 of 28,284 pages |
| B3 start words, share of the tier's 115.9 M words | **1.24%** | **76.3%** |
| Units long enough for B1, B1 part 2 (2,906 words) | 0 | 21,729 pages |
| B1 / B1 part 2 start words | 0% | **33.4%** |
| B3 windows (K) | 29,339 | 1,488,055 |
| Family K (all targets) | 29,339 | 3,457,732 |

- The 13 Virginia titles shared with M8.8 hold 17,827 pages and 79.1 M words. 78.1% of their words are B3 start words.
- The Lynchburg *Virginian* (1822-1825): 1,358 pages, all long enough for B3, 1,262 long enough for B1.
- The 17 titles outside M8.8's list: 10,315 pages long enough for B3, 7,977 for B1.
- Start-word coverage is "the start word lies on a page with enough words after it". The share whose span also lies in one correctly ordered stretch is the validation's 23.8% (B3) and 2.8% (B1).

## OCR error on the page streams (before any scoring)

The reprint aligner ran on every page stream. The windows it judges good (aligned as the same text) give the same rates as M8.34's articles, 6.0-7.6% word-count events per true word by year:

| Year | Aligned words | r_total | g | Words exactly right |
|---|---|---|---|---|
| 1815 | 25,229 | 7.6% | 4.8% | 73% |
| 1816 | 14,607 | 7.2% | 4.1% | 76% |
| 1817 | 27,990 | 7.6% | 4.2% | 74% |
| 1818 | 28,437 | 6.3% | 4.8% | 74% |
| 1819 | 22,025 | 6.0% | 3.2% | 79% |
| 1820 | 21,424 | 6.3% | 2.3% | 82% |
| 1821 | 45,663 | 6.8% | 3.5% | 77% |
| 1822 | 42,753 | 6.4% | 3.6% | 78% |
| 1823 | 59,359 | 7.5% | 3.8% | 77% |
| 1824 | 66,796 | 6.5% | 3.5% | 78% |
| 1825 | 63,507 | 6.6% | 3.2% | 78% |

- These rates leave out windows the aligner judges bad, so they do not count reading-order slips or text the boxes left out. The natural controls do.
- **Natural controls available:** 54 reprint segments of 1,025 or more good aligned words lie on one page stream (M8.34 had 23 articles). None reaches 2,956 words, the longest being 2,726. So B1, `B1[206:]` and `B1[207:]` have no natural controls, and their band power rests on synthetic controls alone, an upper bound since those leave out order slips.

## Pre-registration (written 2026-12-10 14:25 EST, before any real cipher was scored on a page stream)

Frozen in `data/derived/as_pages/frozen.json` (written 14:24:39 −0500, with the module's SHA-256 and the rule's hash). `scan` refuses to run unless that file is committed and unchanged. Nothing in this workstream has scored B3, B1 or B1 part 2 so far.

**Null.** 2 replicates × 403 groups (B3 106; each B1 target 99), one fresh synthetic cipher per group, target and replicate, each over a random 20% of the group's pages. No real cipher was involved. List-like windows set aside: B3 7,663 of 563,283, `B1[206:]` 528, `B1[207:]` 449, B1 415.

**Thresholds (rz, per target, at α = 0.01 over K = 3,457,732 windows of all four targets):**

| Target | Null candidates | q99.9 | q99.99 | Largest null rz (by replicate) | GPD upper 95% | Exponential tail above q99.9 | **Frozen threshold** |
|---|---|---|---|---|---|---|---|
| B3 | 555,620 | 3.62 | 4.37 | 5.35, 4.96 | 5.99 | 7.83 | **rz ≥ 7.83** |
| B1 part 2 `B1[206:]` | 256,585 | 3.28 | 3.88 | 4.50, 4.52 | 5.40 | 6.75 | **rz ≥ 6.75** |
| B1 part 2 `B1[207:]` | 256,519 | 3.29 | 3.78 | 4.40, 4.30 | 5.00 | 6.00 | **rz ≥ 6.00** |
| B1 | 250,497 | 3.66 | 4.31 | 4.79, 4.88 | 6.32 | 7.41 | **rz ≥ 7.41** |

- As in M8.34's tier B, the exponential-tail guard sets every threshold: the family is large and the null covers a fifth of it twice.
- The two boundaries of B1 part 2 differ by one number, yet their thresholds differ by 0.75. That is the guard's fitting noise on two nearly identical nulls; each is kept as its rule gives it.

**Control power at the frozen thresholds:**

| Target | Synthetic (weighted by eligible pages) | Natural | **Band power (lower of the two)** | Band if nothing crosses |
|---|---|---|---|---|
| **B3** | 0.36 (813 of 2,260; Wilson 95% 0.34–0.38); key recovered in 2,118 | **12 of 54 (0.22; Wilson 95% 0.13–0.35)**; key recovered in 46 | **0.22** | **too weak to decide** |
| B1 part 2 `B1[206:]` | 0.001 (1 of 1,110); key recovered in 560 | none available | 0.001 | too weak to decide |
| B1 part 2 `B1[207:]` | 0.008 (8 of 1,110); recovered in 589 | none available | 0.008 | too weak to decide |
| B1 | 0.04 (52 of 1,110); recovered in 873 | none available | 0.04 | too weak to decide |

- **B3:**
  - The natural controls are the 54 reprints a page stream prints over at least 1,025 well-aligned words: Monroe's messages (45), Madison's (4), J. Q. Adams's (3), the Declaration (2).
  - At the true start the exact count gets 19% of letters right. The matcher recovers the key in 46 of 54, but only 12 stand clear of 3.5 million competing windows.
  - Per title-year the synthetic arm gives 34 title-years (7,591 pages) power ≥ 0.50, 74 (19,755 pages) below, and 5 (681 pages) no rate of their own. These are upper bounds, since the synthetic controls leave out order slips and missing text. The cipher's band follows the pre-registered rule (the lower arm): **too weak to decide** for every title-year.
  - The Lynchburg *Virginian*: synthetic power 0.55 (1822), 0.15, 0.20 and 0.05 (1823-1825).
- **B1 part 2 and B1:** at 6-8% word-count error the matcher recovers about half of the planted keys but almost none reach the threshold. That agrees with M8.8's measured B1-part-2 power of 0.00 at r ≥ 3%.

**Bands if nothing reaches the threshold (fixed now):** every target **too weak to decide**. The coverage is 76.3% (B3) and 33.4% (B1 targets) of tier A's start words, a gain over M8.34's 1.24% and 0%. Nothing can be closed: no measured rate is near 1.25%.

**If a candidate reaches its threshold.** It is recorded with its decode and is not called a find. It is first rechecked with 10 fresh synthetic ciphers; a cipher-indifferent page is logged and not a hit. Then the held-out halves (A2, M8.34's `held_out_halves`, both directions z ≥ 3.0) run at once, and Amendment 3's slip-tolerant check is the second route if the first fails. A3-A7 are for the coordinator.

**Design choices that differ from the brief:**
1. Tier A only (compute).
2. A fourth target, `B1[207:]`, is scanned and counted in the family, so the boundary report is not a separate unregistered test.
3. The band uses the lower of the natural and synthetic power.
4. No natural controls exist for the B1 targets.
5. The stretch measure skips isolated false anchors (a change to the measure, made on the development half, applied to all orders alike).

## Result (scan run 2026-12-10 14:25–15:42 EST, after commit `88f3ea4`)

**No candidate reached its threshold for any target.** The recheck and the held-out halves had nothing to test.

| Target | Candidates in the family | List-like (reported apart) | rz q99.9 / q99.99 | **Best rz** | Threshold |
|---|---|---|---|---|---|
| B3 | 1,308,153 | 14,886 | 3.66 / 4.50 | **6.44** | 7.83 |
| B1 part 2 `B1[206:]` | 600,337 | 1,052 | 3.37 / 3.90 | **4.62** | 6.75 |
| B1 part 2 `B1[207:]` | 600,604 | 1,046 | 3.38 / 3.90 | **4.55** | 6.00 |
| B1 | 595,986 | 1,037 | 3.58 / 4.28 | **5.25** | 7.41 |

(Candidates are the distinct refined solutions; windows that converge on the same solution count once.)

- **B3, best:** rz 6.44 (z_ref 8.99), *Alexandria Gazette, Commercial and Political*, 1815-09-07, start word 584. Its decode is unreadable: `sstsadwataftacbwpetttatwotifaehattaistmaascatintsusadeimstat…`. Next: rz 6.12 (*Alexandria Herald*, 1816-07-08) and 5.68 (*Alexandria Gazette & Daily Advertiser*, 1818-01-23), both unreadable.
- **B3's real tail is a little heavier than the null's,** as in M8.34: q99.99 4.50 against 4.37, and a maximum of 6.44 over 1.31 million candidates, where the null's two replicates (about 0.28 million each) reached 5.35 and 4.96. The exponential-tail threshold was built for exactly this, and 6.44 is well below it.
- **B1 part 2, best:** rz 4.62 (`B1[206:]`) and 4.55 (`B1[207:]`) on the same page, *Martinsburgh Gazette*, 1823-05-01, start word 606, unreadable (`htitcowmotserticaposintstoattotomtodtomtotttodoord…`). The real distribution sits on the null's (q99.99 3.90 against 3.88 and 3.78).
- **B1, best:** rz 5.25, *Martinsburgh Gazette*, 1824-06-24, unreadable.
- The list-like windows scored at most rz 3.3 to 3.35 under each target.

**The controls' power checked after the scan (post hoc, as in M8.34).** The real cipher's group MAD is 1.08 times the null's on average for B3 (0.96–1.24), 1.01 for `B1[206:]`, 1.02 for `B1[207:]` and 1.06 for B1. The pre-registered allowance was 1.13, so the frozen power is slightly cautious. Restated on the real cipher's own group scale:

| Target | Synthetic (pooled) | Natural |
|---|---|---|
| B3 | 0.47 | 16 of 54 (0.30) |
| `B1[206:]` | 0.006 | none available |
| `B1[207:]` | 0.017 | none available |
| B1 | 0.10 | none available |

No band changes: the frozen figures stand.

## Bands

| Cipher | Band | Power | Coverage |
|---|---|---|---|
| **B3** | **too weak to decide** | 0.22 (natural 12 of 54; synthetic 0.36; post hoc 0.30 / 0.47) | tier A, 28,027 pages: 76.3% of start words |
| **B1 part 2** `B1[206:]` | **too weak to decide** | 0.001 (synthetic only) | 21,729 pages: 33.4% of start words |
| B1 part 2 `B1[207:]` | too weak to decide | 0.008 (synthetic only) | the same |
| **B1** | **too weak to decide** | 0.04 (synthetic only) | the same |

- **Closed: nothing.** M8.8's rule needs a measured error of at most 1.25%; the lowest year here is 6.0%.
- **Per title-year (synthetic arm, an upper bound):** 34 title-years and 7,591 pages reach power ≥ 0.50 for B3. On the pre-registered rule (the lower arm) the cipher's band is still "too weak" throughout. Per-title-year figures are in `results/as_pages.json` (`frozen_power.B3.title_years`).
- **What would raise it:**
  - better OCR. The best-read title-years, at 3.6–4.2% error, already reach synthetic power 0.65–0.90: the *Edwardsville Spectator* of 1819–1821, the Worcester *Spy* of 1824 and the *Elizabeth-Town Gazette* of 1818.
  - a smaller family fixed beforehand, for example the Lynchburg *Virginian* alone: 1,358 pages, about 87,000 B3 windows. That is three times M8.34 tier A's family, whose threshold was 6.24, against 7.83 here.
  - for B1, an OCR error near 1%, where M8.8's power curve first rises.

## Deviations

1. **2026-12-10 14:30:** the pre-registration heading first said "14:30"; the freeze commit is stamped 14:25:14 and the heading now says 14:25. Nothing else in that section changed.
2. **2026-12-10 15:43, post hoc:** `summary` gained the real-scale restatement of the control power (M8.34's `sensitivity`) and copies the validation, inventory and frozen records into the JSON. The scan ran with the module whose SHA-256 is in `frozen.json`.

Before the freeze (on the development half or synthetic data only): the stretch measure's outlier skip and the break classification were added after the development run v1. The rule itself was never changed.

## What would change the verdict

- **Better OCR of the same pages.** This is the binding limit for both ciphers. M8.83's re-OCR pilot measures whether fresh OCR of the page images gets near the 1–3% error at which the matcher's power rises.
- **A small pre-registered family:** one or a few titles named in advance (the Lynchburg *Virginian*, the Richmond papers), which would have a lower threshold and more power; the size of the gain was not measured.
- **Issue streams.** Joining an issue's pages would cover keys over a page break, at the cost of a still larger family.
- **Tier B (1880–1886)** at page level is about 56 million B3 windows. It is not worth running at this OCR error without a narrower family.

## Not verified

- **ALTO's order is a reference, not ground truth.** Where the two disagree (0.21 per 1,000 words), the right reading was not checked against the page images; one page was checked by hand.
- **The stretch measure needs exact 5-word agreement between two OCRs.** It undercounts agreement on badly read pages, and 251 pages could not be compared at all.
- **The synthetic controls leave out reading-order slips and missing text.** The natural controls carry them, but only for well-read reprints of presidential messages, which sit mostly in Virginia titles.
- **The measured rates are biased low,** as in M8.34 and M8.8: reprints are found through exact 5-word runs, so the worst-read text is under-represented.
- **The null samples 20% of each group twice.** The exponential-tail guard is conservative by construction, but by how much was not measured.
- **Acceptance-rule steps A2–A7** were not needed: nothing crossed.

## Files and commands

- `beale/m880_as_pages.py` (imports M8.34's module, M8.8's matcher, aligner and synthetic cipher, unchanged); `beale/m880_run.sh` launches one worker of a step.
- Order: `ingest`, `validate --half dev`, `freeze-rule` (commit), `validate --half held`, `streams`, `inventory`, `rates`, `null --part 1/2` and `2/2` (`--frac 0.2 --reps 2`), `null-fit`, `natural`, `controls`, `freeze` (commit), `scan --part 1/2` and `2/2`, `summary` (and `recheck`, `a2` if anything crosses). Every command runs as `.venv/bin/python -I beale/m880_as_pages.py <command>`, with `NUMBA_NUM_THREADS=2` for `null`, `natural`, `controls` and `scan`.
- `data/derived/as_pages/`:
  - tracked: `rule_frozen.json`, `frozen.json`.
  - rebuildable from the archives: `boxes_<year>.jsonl.gz`, `pages_<year>.npz/.json`, `ocr_windows_<year>.jsonl`.
  - run records: `validate_*.json`, `inventory.json`, `rates.json`, `null_part*.jsonl`, `null_fit.json`, `controls_*.json`, `scan_<target>_part*.jsonl`, `run.log`.
- `touch data/derived/as_pages/STOP` stops a running step after its current unit; every step resumes.
