Status: done (2026-12-05). Capacity bound, not a power test; the control passed and the sweep followed the frozen grid.

# B3 capacity with place headings and abbreviations (M8.30, ledger H243)

## Where we landed

**With county headings and abbreviations, a list of 30 parties and their relatives can fit in B3's 618 letters, but only if it saves about half its letters and drops the relation word.** M7 section 6's flat statement, that B3 is too short on its own claimed contents, needs that qualification. It holds for the full description and fails for a tighter list.

- **The full description does not fit.** Party's name, relative's given name and surname, relation word and county needs 41.0 letters per person (1,231 for 30). With headings and abbreviations at every setting tried, none of the 117 cells of this format reaches P(fit) = 0.95 at 30 parties, and two reach the marginal band (0.36 and 0.27: initials for every given name, 10 parties per heading). At 40 and 60 parties none does.
- **A tighter list fits.** If the relative's surname is the party's, and the list gives the relative's first name but no relation word (L2), 30 parties need 27.5 letters each (825 in all) before any headings. Add county headings and conventional abbreviations and it fits: **every given name abbreviated conventionally (Wm., Jno., Thos., Chas., Geo.) and the county named once for every 2 parties gives P(fit) = 0.976**, at 19.5 letters per person. Headings alone at 5 per heading give 0.45, and at 10 per heading 0.945.
- **The saving it takes.** Against the full description (L1), the described contents fit when the list saves **about 50%**: the saving needed is 49.8% on average, 51.2% for P = 0.95 and 51.7% for P = 0.99. The least saving at which a named format reaches P ≥ 0.95 is **52.4%**, and P ≥ 0.5 first appears at 49.9%. At 40 parties the saving needed is 62.4% (63.2% for P = 0.95), at 60 it is 74.9% (75.4%).
- **Keeping the relation word costs plausibility.** The only cells that keep the relation word and fit at 30 parties are 14 of the 117 L1d cells (the relative's surname dittoed). All need initials for at least 3 given names in 4, or conventional-else-initial for every name, with a heading for every 2 to 10 parties: the stretch end of what a maker would do.
- **Size matters.** At 40 parties no format with only plausible features fits. The 19 cells that fit all need initials for at least 3 given names in 4, or conventional-else-initial for every name with a heading for every 5 or 10 parties. At 60 parties 3 cells fit: initials for every given name, no relation word, and a heading for every 5 or 10 parties (9.1 to 9.9 letters per person).
- **The band.** This is a capacity bound, so the acceptance rule's bands (closed, evidence against, too weak to decide) do not apply. What it supports: length alone does not exclude B3 as a list of 30 parties with relatives' first names and residences, if it is a tightly written list grouped by county. It does exclude the pamphlet's description read at full length, and it excludes any list of 40 or more in the described form.

## Question

M7 section 6 found that a list of 30 parties with their relatives' full names, relations and residences needs about 1,231 letters, against B3's 618 (P(fit) = 0). But a list could use headings and abbreviations. How much saving does it take for the described contents to fit in 618 letters, and which formats give it?

This is a deterministic capacity bound, not a power test. It says what fits in 618 letters; it does not say whether B3 is genuine.

## Design

Code: `beale/m830_capacity_abbrev.py`. The pools (given names, surnames, counties and states, relation words) and the `length` function are M7's, imported from `beale/m7_quick.py` and not edited. Letters only: B3 encodes letters, and spaces and punctuation cost nothing. 20,000 simulated lists per cell, seed 830, and the same simulated people are used by every format (common random numbers), so formats differ only by what is written about them.

**Contents** (what an entry carries):

| Code | Entry | Meets the pamphlet's description? |
|---|---|---|
| L1 | party's given name + surname, relative's given name + surname, relation word, county + "VA" | yes (M7's "full") |
| L1d | as L1, but the relative's surname is a ditto of the party's (costs 0) | yes |
| L2 | party's name, relative's given name (surname shared, no relation word), county | yes (M7's second format) |
| L3 | party's name, relation word only ("wife", "son"), county | no: the relative is not named |
| N | party's name and county, no relatives | no |

**Place headings** (a): the county is named once for a group of k parties, k in {1 (none), 2, 3, 5, 10}. Two versions: fixed groups of k, and "ditto" runs, in which an entry repeats the previous county with probability 1 − 1/k (random run lengths, same mean saving). A group's first entry pays the county, and "VA" (2 letters) in L1 and L1d.

**Abbreviations** (b): each given name, the party's and the relative's, is abbreviated with probability ρ in {0.25, 0.5, 0.75, 1}. The surname stays in full. Three modes:
- `conv`: the conventional abbreviation where one exists (Jno, Wm, Jas, Geo, Thos, Chas, Jos, Saml, Hy, Robt, Richd, Edwd, Benj, Danl, Andw, Nathl, Abm, Alexr, Matt, Archd, Fras, Michl, Patk, Steph), the full name otherwise;
- `convinit`: the conventional abbreviation where one exists, an initial otherwise ("Wm., Jno., Thos., Chas. and initials");
- `init`: an initial for every abbreviated name.

**Relation word only** (c) is L3. **Ditto marks** (d) are L1d (surname) and the ditto version of the headings (place). **Combinations** (e) are the full grid: 5 contents × 3 list sizes (30, 40, 60; the pamphlet says "not less than thirty") × 13 abbreviation settings (none, or 4 rates × 3 modes) × 9 place settings (no heading, or 4 k × 2 versions) = **1,755 cells**.

**Favorable assumptions** (they make "it fits" easier, so the bound is generous): one relative per party (the pamphlet says relatives); one residence per party, with the relatives living in the same place; all parties of a heading group share a county; no connecting words; no letters for titles, dates, separators, or key material; relatives' given names drawn from the male-name pool, as in M7.

**Bands for P(fit in 618)**, frozen with the grid: **fits** if P ≥ 0.95, **marginal** if 0.05 ≤ P < 0.95, **does not fit** below 0.05.

**Compression** of a format is 1 − (its mean total) / (L1's mean total with no headings or abbreviations), at the same list size. The **uniform compression needed** is c* = 1 − 618 / Q_p, where Q_p is the p-quantile (p = 0.5, 0.95, 0.99) of L1's baseline total. The **minimal fitting formats** are the Pareto-minimal cells with P ≥ 0.95 that meet the description, over (content rank, k, mean given-name letters kept).

**What a real 1820s maker could plausibly use** (a judgment written before the sweep, not a result):
- plausible: county headings with k = 2, 3 or 5 (lists arranged by county are normal); conventional abbreviations (Wm., Jno., Thos., Chas., Geo., Jas.) at any rate; conventional-else-initial at rates up to 0.5; a shared surname for relatives; dropping the relation word, at the cost of losing the relation;
- stretch: k = 10 (30 parties in 3 counties, when the pamphlet speaks of several places of residence); conventional-else-initial above rate 0.5; initials for every given name (a record meant to let heirs identify the parties);
- outside the description: L3 and N.

## Pre-registration

Frozen **2026-12-05 21:09:58 EST**, before the sweep was run. The full parameter set is in `data/derived/capacity_abbrev/frozen.json` (sha256 `315069903dfa09ab47c69ffc3b333125fddde6a6f136c88b885e6b08b23ef1fb`; `data/derived/` is not tracked by git, so this hash and the commit of this report are the proof). The sweep reads its grid from that file only.

**Control (passed).** With headings and abbreviations off, the generator must reproduce M7 section 6 and a closed-form expectation.

| Format | Letters per person, M7 | Letters per person, here | Total for 30, M7 | Total for 30, here | Closed form | P(fit), M7 | P(fit), here |
|---|---|---|---|---|---|---|---|
| L1, full | 41.0 | 41.04 | 1,231.4 | 1,231.3 | 1,231.4 | 0.000 | 0.000 |
| L2, relative's first name | 27.5 | 27.51 | 825.4 | 825.2 | 825.4 | 0.000 | 0.000 |
| surname, relative's first name, residence | 21.1 | 21.12 | 633.4 | 633.5 | 633.7 | 0.159 | 0.159 |
| N, name and residence | 21.1 | 21.12 | 633.8 | 633.7 | 633.7 | 0.154 | 0.158 |
| surname and residence | 14.7 | 14.73 | 442.0 | 441.9 | 442.1 | 1.000 | 1.000 |

M7's `length` function, re-imported and re-run, reproduces `results/M7_quick.json` exactly. Pass rules, fixed in advance: per-person mean within 0.1 letter of M7, P(fit) within 0.02, total mean within 4 standard errors of M7's and of the closed form; and every one of the 1,755 sweep cells must match its own closed-form mean (built from pool means, headings and abbreviation rates) within 5 standard errors. Worst deviation over all cells: 2.3 standard errors.

## Result

All numbers are for 20,000 simulated lists per cell; the Wilson 95% intervals on P(fit) are about ±0.003 or narrower and measure simulation noise only, not the choice of model. Letters per person are means. Compression is the saving of the mean total against L1 with no headings or abbreviations at the same list size. "Tier" is the plausibility reading below.

### Headline formats, 30 parties

| Format | Letters per person | Total for 30 | Saving vs L1 | P(fit in 618) | Tier |
|---|---|---|---|---|---|
| L1 baseline (M7's full format, the pamphlet's description) | 41.0 | 1,231 | 0% | 0.000 | plausible |
| L1 + county headings, 5 per heading | 32.6 | 979 | 21% | 0.000 | plausible |
| L1 + conventional abbreviations for every given name | 37.3 | 1,120 | 9% | 0.000 | plausible |
| L1 + initials for every given name + 10 per heading | 20.8 | 624 | 49% | 0.363 | stretch |
| L1d (relative's surname dittoed) | 34.8 | 1,045 | 15% | 0.000 | plausible |
| L1d + conventional-else-initial for every name + 5 per heading | 19.5 | 584 | 53% | 0.979 | stretch |
| L1d + initials for every name + 2 per heading | 18.8 | 564 | 54% | 1.000 | stretch |
| L2 (relative's first name, no relation word) | 27.5 | 825 | 33% | 0.000 | plausible |
| L2 + 5 per heading | 20.7 | 621 | 50% | 0.454 | plausible |
| L2 + 10 per heading | 19.8 | 595 | 52% | 0.945 | stretch |
| **L2 + conventional abbreviations for every name + 2 per heading** | 19.5 | 586 | 52% | **0.976** | plausible |
| L2 + conventional-else-initial on 1 name in 4 + 5 per heading | 19.0 | 568 | 54% | 0.996 | plausible |
| L2 + conventional-else-initial for every name, no headings | 20.6 | 617 | 50% | 0.533 | stretch |
| L2 + initials for every name, no headings | 16.7 | 502 | 59% | 1.000 | stretch |
| L3 + 5 per heading (relation word only; relative not named) | 19.6 | 589 | 52% | 0.977 | outside the description |
| N (no relatives at all) | 21.1 | 634 | 49% | 0.158 | outside the description |

Abbreviation alone does little: conventional abbreviations for every given name save 9% of L1, conventional-else-initial 17%, initials for every name 26%. Headings alone save 13% (2 per heading), 17% (3), 21% (5) and 23% (10). Dropping the relation word and the relative's surname (L2) saves 33%, more than either. The full P(fit) tables are below; every cell is in the JSON.

### P(fit in 618), 30 parties, fixed headings, conventional abbreviations (mode `conv`)

Rows are the share ρ of given names abbreviated; columns are parties per heading (1 = no heading).

| L1 | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|
| any ρ | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

| L1d, ρ = 1 | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|
| conv | 0.000 | 0.000 | 0.000 | 0.000 | 0.030 |
| convinit | 0.000 | 0.000 | 0.321 | 0.979 | 1.000 |
| init | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 |

| L2 (mode conv) | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|
| ρ = 0 | 0.000 | 0.000 | 0.007 | 0.454 | 0.945 |
| 0.25 | 0.000 | 0.001 | 0.313 | 0.943 | 0.999 |
| 0.5 | 0.000 | 0.093 | 0.879 | 0.999 | 1.000 |
| 0.75 | 0.000 | 0.620 | 0.997 | 1.000 | 1.000 |
| 1.0 | 0.000 | 0.976 | 1.000 | 1.000 | 1.000 |

| L2, no headings, by ρ | conv | convinit | init |
|---|---|---|---|
| 0.25 | 0.000 | 0.000 | 0.000 |
| 0.5 | 0.000 | 0.000 | 0.038 |
| 0.75 | 0.000 | 0.006 | 0.940 |
| 1.0 | 0.000 | 0.533 | 1.000 |

Ditto runs (an entry repeats the previous county with probability 1 − 1/k) differ from fixed groups only in having random run lengths. For L2 without abbreviations at k = 3, 5, 10, P(fit) is 0.054, 0.372 and 0.788 with ditto runs against 0.007, 0.454 and 0.945 with fixed groups: random runs help a little at k = 3 and cost more at 5 and 10. No conclusion depends on the choice.

### Other list sizes

| Format | 30 | 40 | 60 |
|---|---|---|---|
| L2, no headings or abbreviations | 0.000 | 0.000 | 0.000 |
| L2 + conventional abbreviations for every name + 2 per heading | 0.976 | 0.000 | 0.000 |
| L2 + conventional-else-initial for every name + 5 per heading | 1.000 | 1.000 | 0.000 |
| L2 + initials for every name + 5 per heading | 1.000 | 1.000 | 0.964 |
| L1d + initials for every name + 10 per heading | 1.000 | 0.994 | 0.000 |
| L1 + initials for every name + 10 per heading | 0.363 | 0.000 | 0.000 |

Cells meeting the pamphlet's description that fit (P ≥ 0.95): 87 of 351 at 30 parties, 19 at 40, 3 at 60. People who fit on average in 618 letters, with no headings or abbreviations: 15.1 for L1, 17.7 for L1d, 22.5 for L2; the formats that fit above take 32 to 62.

### What each fitting format needs of the maker

**30 parties, the pamphlet's minimum.** Minimal fitting formats (the Pareto-minimal cells with P ≥ 0.95 that meet the description):

| Format | P(fit) | What it needs of the maker | Tier |
|---|---|---|---|
| L2 + conventional abbreviations for every given name + a county heading for every 2 parties | 0.976 | Name each relative by first name only, with the party's surname understood; no relation word; write Wm., Jno., Thos., Chas., Geo. for every name that has such a form; sort the list by county into runs of 2 or more | plausible |
| L2 + conventional-else-initial on 1 name in 4 + a heading for every 5 parties | 0.996 | The same, with about 3 names in 4 spelled in full and a county heading for every 5 parties | plausible |
| L2 + initials on 1 name in 4 + a heading for every 3 parties | 0.974 | The same, with initials only on a quarter of the names | plausible |
| L2 + conventional abbreviations on 1 name in 4 + a heading for every 10 parties (ditto runs) | 0.977 | The same, with only 3 counties for 30 parties | stretch |
| L2 + initials for every given name, no headings | 1.000 | Every given name, the party's and the relative's, reduced to one letter; no relation word; no sorting by county | stretch |
| L1d + conventional-else-initial for every name + a heading for every 5 parties | 0.979 | Keep the relation word and the dittoed surname, but abbreviate every given name and sort into groups of 5 | stretch |
| L1d + initials for every given name + a heading for every 2 parties | 1.000 | Keep the relation word; every given name an initial | stretch |

All 24 all-plausible fitting cells at 30 parties are L2. No cell that keeps the relation word and the relative's separate surname (L1) fits.

**40 or more parties.** Nothing fits with only plausible features. At 40 the fitting formats need initials for nearly every name and a heading for every 3 to 10 parties; at 60, initials for every given name, no relation word and a heading for every 5 parties (9.9 letters per person).

**Which formats a real maker could use** (the judgments were written into the frozen file before the sweep): county headings of 2, 3 or 5 parties, conventional abbreviations, a shared surname and a dropped relation word are ordinary practice for a list written for heirs or officials. Ten parties to a heading (3 counties for 30 parties) and initials for most or every given name are not what one expects of a record meant to identify named people to strangers, and the pamphlet speaks of "several places of residence".

### Reading the tiers

The tier function (`tier` in the module) was written after the sweep, from the frozen judgments: a cell is "stretch" if it has headings of 10, or abbreviation with conventional-else-initial or initials at a rate above 0.5, and "outside the description" if it is L3 or N. On the strict reading, initials at any rate count as stretch; that would move one row above (L2, initials on 1 name in 4, a heading for every 3 parties) to stretch, and leave the conventional-abbreviation and conventional-else-initial rows plausible.

## Where this changes M7 section 6

M7 section 6 compared the pamphlet's description with only a few fixed formats and concluded that B3 is too short on its own claimed contents. That conclusion stands for the described contents written out fully, and for lists of 40 or more. It does not stand as a general statement: a 30-party list that groups parties by county, names the relatives by first name and leaves out the relation word fits comfortably (P(fit) = 0.98 at 19.5 letters per person) with ordinary 1820s abbreviations. The page and the verdict should say "fits only if the list saves about half its letters" and name what is given up, not "too short".

## Limits

- **Favorable assumptions** (they make "it fits" easier): one relative per party where the pamphlet says relatives; one residence per party, with relatives in the same place; every party of a heading group in the same county; no connecting words, titles, dates or separators; no letters spent on key material; relatives' given names drawn from M7's male-name pool (female names are not shorter on average, and have fewer standard abbreviations). Each makes the real requirement larger than stated here. A second relative per party adds at least a given name: 6.4 letters in full, 4.5 abbreviated conventionally, 1 as an initial. That takes the plausible fitting formats out of the band (586 letters plus 30 × about 4.5 is about 720) and leaves only the initials-only formats (502 + 30 = 532) inside it. (Not simulated; arithmetic on the means.)
- **Pools** are M7's, with 36 given names (mean 6.4 letters), 50 surnames (49 distinct; mean 6.2) and 28 places (mean 8.5). Real name lengths could differ by a letter or two on average, which moves P(fit) near the edge (the bands near 0.5 to 0.95) more than far from it.
- **Letters only.** If B3 spends numbers on separators, capitalization or word breaks, the budget shrinks.
- Whether a maker would have done this is not tested; the capacity bound says only what is possible.

## Deviations

- The tier function and the `summary` block were added after the sweep (the frozen file holds the plausibility text; the code applying it came later). The sweep was re-run after adding them and gave identical numbers.
- The `-I` flag cannot be used to run this module (it needs the repository on the path); it runs as `.venv/bin/python -m beale.m830_capacity_abbrev`. The module reads no downloaded files.

## What would change the verdict

- A different, justified pool of names and places, or real period lists (a militia roll, a will index) giving lengths per entry: would move the P(fit) edges.
- Evidence of the plaintext's style: decoded B2 is running prose with connecting words, a different style from a clipped, abbreviated list. That is a stylistic argument about the maker, not a capacity result, and it is not tested here.
- A second relative per party, or relatives' residences differing from the party's, would take the 30-party fits away.

## Reproduce

```
.venv/bin/python -m beale.m830_capacity_abbrev control   # frozen.json, control
.venv/bin/python -m beale.m830_capacity_abbrev sweep     # 1,755 cells, about 40 s
```
Numbers: `results/capacity_abbrev.json`; the sweep and tables: `data/derived/capacity_abbrev/`.

