Status: done (2026-12-05): phase 2 complete. No key in 119 volumes; B3 evidence against, B1 part 2 too weak to decide; 33 printings decode B2 at 759/763; H210 disfavored; H010: no printing explains 811→y or 1005→x

# M8.6 DoI printings read on into each book

## Phase 2 results (2026-12-04/05)

### Verdict

- **No key was found.** No volume in the two tiers holds a key for B3 or B1 part 2:
  - 119 volumes and 29.3 million words were scanned;
  - nothing reached the family thresholds, so no candidate reached triage under the acceptance rule.
- **What the null covers** (acceptance rule C: closure needs ≥ 80% power, "evidence against" 50–80%, "too weak to decide" below 50%):

  | Target | Planted keys found at the volumes' own OCR noise | Status |
  |---|---|---|
  | B3 | 7 of 10 | **evidence against** a B3 key in these volumes |
  | B1 part 2 | 1 of 10 | **too weak to decide** |

  - Coverage is these 119 Internet Archive scans, counted Beale's way (a hyphenated compound counts as two words), with long s undone.
  - The power figures come from only 10 trials per target in 5 volumes.
- **H1, Beale's count run on past *honor*, gives nothing.** B1's 11 numbers above 1312 read as 11-letter strings with no word in any of the 53 compatible printings (for example `tblctsabidt` and `mooeabbrjot`).
- **The B2 control works.**
  - **33 printings decode B2 exactly as Beale's own numbering does: 759/763, with the same four misses.**
  - 20 more do so once OCR damage is repaired.
  - The text class B2 was encoded from is the ordinary 19th-century text, printed from 1800 at the latest to 1883. Beale's slips are a property of his worksheet, not of any printing.
- **H210 (Love 2006) is disfavored.** B2 fits the period printings better than the pamphlet's own Declaration:
  - period printings: 759;
  - the pamphlet's printed numbering: 751 or 747;
  - the pamphlet's text under the best possible numbering: 756.
  - The pamphlet prints *inalienable* at word 95, where B2 needs *u* three times. Its *meantime* needs an extra irregular interval that no *mean time* printing needs.
- **H010.** No printing's word count explains 811 → y or 1005 → x.
  - In every class-A printing, Beale's 811 is *fundamentally* and his 1005 is *have* or *been*.
  - No word containing *x*, and none beginning with *y*, lies within the counted windows: 805–820 for 811 and 995–1015 for 1005.
  - So both are Beale's own conventions.
- **Wassmer's "when any form" (word 129).** It is confirmed in the pamphlet's printed layout and found in **none** of the 94 Declarations read here with coverage ≥ 0.9 (two, Goodrich's *Lives of the Signers* of 1841 and Davenport's *Gazetteer* of 1842, read *when ever* as two words). B2 cannot tell *when* from *whenever*, because both are one word with the initial *w*.

### Downloads and handling

| | Files | Bytes |
|---|---|---|
| Fetched | 120 | 212,889,578 |

- **Approvals:** the two text tiers first, then page images and second copies.
- **Location:** `data/raw/doi_printings/`, logged with size, md5 and sha1 in `data/raw/doi_printings.fetched.tsv`.
- **Checksums:** all 119 Internet Archive files match the Archive's md5. Matyas's *Checklist* has no published checksum.
- **Not fetched:**
  - the Harvard database PDF, which the server refuses to scripted requests (curl 56 / 403); this was not worked around;
  - page images, second copies and the 4.5 GB word-position set, because no check needed them.
- **Processing:** every file was read as data (`python -I`), one process at a time on 2 numba threads.
- **Restart:** the coordinator's restart killed the scan at volume 30. It resumed from its own outputs, and none of the 119 was rescanned twice.

### Step 3: the B2 control (`control-all`, `review`)

**Method.** Each volume's OCR text is cleaned:
- running heads, folios, marginal junk and catchwords are dropped;
- line-end hyphens are rejoined;
- long s is undone.

The Declaration is located and aligned word by word to R, the pamphlet text with *unalienable* and *mean time*. B2 is then decoded with Beale's four clerical slips transplanted (offsets 0 / +1 from 246 / +11 from 481 / +12 from 641 / +13 from 681).

**Two counts per printing:**
- **strict:** every possible text variant is kept;
- **repaired:** variants that look like OCR damage are repaired.

The four named variant points (95, 148–149, 155, 509–510) are always read literally. *Coverage* is the share of R's words found in the volume.

**Classes:**

| Class | Meaning | Early tier | Late tier |
|---|---|---|---|
| **A** | Strict pass, ≥ 759 | 7 | 26 |
| **B** | Passes once events in garbled contexts are repaired, with no clean one-word count change before word 807 (the last number B2 tests apart from 811 and 1005) | 3 | 17 |
| **C** | A clean one-word count change or substitution that B2 sees | 8 | 25 |
| **fail** | Coverage under 0.9 (a paraphrase or extract, e.g. Andrews 1785 and Lendrum 1795 quote only the preamble), a named variant point that differs (e.g. Vermont 1798 lacks the *a*), or no Declaration | 21 | 12 |

**Class C is probably different texts.** Several clean variants recur in independent printings:
- *laws of nature and nature's God*, without the second *of* (LP07, LP30, LP60);
- *beyond the seas* (DP15, LP37, LP38, LP49);
- no *a* before *jurisdiction* (DP25, LP62);
- no *armed* (LP61, LP71).

The page images would confirm the single cases. They were not needed for any conclusion here, so none were fetched.

**Early-tier class A:**

| ID | Printing |
|---|---|
| DP17 | Paterson's *Laws of New Jersey* (1800) |
| DP24 | Mavor's *Universal History* (New York 1805) |
| DP27 | Lendrum (Trenton 1811) |
| DP28 | Snowden (1811) |
| DP33 | *Constitutions of the United States* (New York 1820) |
| DP35 | Grimshaw (Philadelphia 1821) |
| DP19 | *The Life of George Washington*. The Internet Archive dates it 1800, but it is an American Sunday-School Union book, so it was printed after 1824. |

**Early-tier class B:** Winterbotham (London 1795; New York 1796) and DP31.

**Late-tier class A** includes:
- Goodrich's *Lives of the Signers* (1829–41);
- Judson's *Probe* (1846–72);
- Lanman's *Dictionary of Congress* (1864, 1868);
- Anderson's *Grammar School History* (1875);
- the *American Cyclopaedia* (1879, 1883);
- *Republicanism in America* (1872–79).

**OCR word-boundary damage on the Declaration pages** (count-changing errors), across the class A–C volumes:

| | Per 1,000 words | Worst volume |
|---|---|---|
| Splits and merges | median 2.3 | 26 |
| Lost or extra words | median 3.0 | 91 |

Full table: see below.

### Step 4: the scan (H2) and H1 (`scan-all`, `h1`)

**Coverage:** 119 volumes, 29,315,036 words, about 29.2 million starts per target. Per volume:
- the sliding quadgram z over every start;
- miscount refinement (`drift_refine`) of the top 2,000 starts;
- 238,000 refined candidates per target in all.

**Thresholds, fixed before the real ciphers were scored:**
- sliding z ≥ 7.0;
- gain ≥ 3.63 for B3 and ≥ 3.51 for B1 part 2. These are the drift_refine null tail at K = 238,000 and α = 0.01.

**Results:**

| | B3 | B1 part 2 |
|---|---|---|
| Highest sliding z (all 119 volumes) | **6.62** (DP02, Andrews 1785; decode `eponutasetsopodtsoooo…`, no words) | 5.30 |
| Highest refinement gain (all 119 volumes) | 2.66 | 2.77 |
| Empirical null, shuffled ciphers, 30 volumes: highest z / gain | 4.76 / 2.75 | 5.18 / 2.81 |

- The real gains are the same size as the null's (2.66 and 2.77 against 2.75 and 2.81).
- The B3 sliding maximum, 6.62 in Andrews (DP02), is above the 30-volume null's 4.76, but the real scan covered four times as many starts, and the score stays below the frozen 7.0. Its decode has no words, and its refinement gain is only 2.61.
- Nothing exceeds a threshold, so nothing goes to A2–A7 triage.
- **H1:** B1's 11 numbers above 1312, read past *honor* in each of the 53 class-A and class-B printings, give letter strings with no word. One printing, DP19, has only 122 words after the Declaration.

### Power (`power`)

**Design.** Planted keys were placed in each volume's own text after its Declaration: Beale's slip rate, plus word-boundary noise at that volume's measured OCR rate. The same scan was then run. A key counts as found if the true start is within 50 words with gain ≥ the family threshold, or within 12 words with sliding z ≥ 7.

| Volume | OCR count errors per word | B3 found (noisy / clean) | B1 part 2 found (noisy / clean) |
|---|---|---|---|
| LP44 | 0.0008 | 2/2 / 2/2 | 0/2 / 0/2 |
| DP33 | 0.003 | 2/2 / 2/2 | 1/2 / 2/2 |
| DP28 | 0.010 | 2/2 / 0/2 | 0/2 / 0/2 |
| DP10 | 0.017 | 1/2 / 2/2 | 0/2 / 1/2 |
| LP13 | 0.039 | 0/2 / 2/2 | 0/2 / 0/2 |
| **All** | | **7/10 / 8/10** | **1/10 / 3/10** |

- **B3 power is moderate** and falls in the noisiest scans.
- **B1 part 2 is too short to be found reliably**, at this family size, with Beale-like slips. That matches the selftest and `results/drift_refine.md`.
- A closure for B1 part 2 would need either keyed (TCP) or re-OCR'd texts, or a much smaller family, such as only the H1 read-on region.

### H010: which printing explains 811 → y, 1005 → x and the individually numbered (811)–(816)?

The check covered the 94 printings whose Declaration was read with coverage ≥ 0.9.

**Beale's 811 and 1005.**
- In every class-A printing (32 of them read at coverage ≥ 0.9), Beale's count, slips included, puts *fundamentally* at 811 and *have* or *been* at 1005. The plain count puts *colonies* at 811 and *we* or *have* at 1005.
- None of the 94 printings has a word beginning with *y*, or containing *x*, anywhere in Beale's 805–820 or 995–1015.
- The nearest *x* word is *sexes*, at Beale's 983.

**Word 813.** It reads *forms* in most printings. It reads *powers*, the pamphlet's reading, in six late class-A printings: Lanman 1864 and 1868, Anderson 1875, Goodrich 1880, and the *American Cyclopaedia* of 1879 and 1883. B2 never uses 813.

**Conclusion.**
- 811 → y (the last letter of *fundamentally*) and 1005 → x are Beale's own conventions, not artifacts of any printing's count.
- The pamphlet's word-by-word markers (811)–(816), followed by no further markers, therefore look like its editor's device for showing the *y* convention. B2's other high numbers are 807 (*valuable*) and 811.
- The unexplained 1005 fits Matyas's reading: the editor did not know which word Beale meant.

### H210 (Love 2006): was B2 encoded from the pamphlet's own printed Declaration?

| Text and numbering | B2 letters right (of 763) |
|---|---|
| The pamphlet as printed, its markers, counting back from each marker (`printed_back_hyph2`, with the 811 / 1005 conventions) | 751 |
| The same, counting forward | 747 |
| The pamphlet's text under the best numbering B2 allows (`doi_beale.json`, but with its own *inalienable*) | 756 |
| Any of the 33 class-A period printings, counted plainly with Beale's 4 clerical slips | **759** |

The pamphlet is the worse fit at two points:
- **Word 95.** It prints *inalienable*, but B2 uses 95 three times for *u*.
- **Words 500–510.** It prints *meantime*, which makes the 500–510 interval 9 words. In a *mean time* printing, which is the reading of every class-A printing, that interval is a normal 10 words. B2 does not use 506–509, so this point is neutral rather than against.

The layout check (`data/derived/doi_layout.json`, line 10: "that when any (130) form") also confirms the pamphlet's *when* at 129. No period printing found here shares it.

**Of the pamphlet's four distinctive readings** (*inalienable*, *when*, *meantime*, *powers*), **no printing shares more than one.** So the pamphlet's own Declaration came from a source not among these 119 volumes, and B2's encoder used a different, standard text.

**Verdict.** B2 was not encoded from the pamphlet's printed Declaration, unless its encoder departed from it three times at word 95. This answers H210 but **not** who encoded B2. A pamphlet author working from his own copy of a standard printing fits as well as Beale.

### Gaps after phase 2

- **Coverage.** This is the Internet Archive's scans only. Matyas's own 26 remain unknown: the *Checklist* PDF is downloaded (`data/raw/doi_printings/ref/Checklist.pdf`) but has not yet been cross-matched entry by entry.
- **Power for B1 part 2** is low. A closure needs cleaner text: TCP, or re-OCR of the volumes in which B2 decodes.
- **Dating.** The 1800 date of DP19 is wrong. Other Internet Archive dates were not checked against title pages.
- **Class C singletons** are unconfirmed. Page images would settle them, but no conclusion depends on them.

### Control results, all 119 volumes

| ID | Year | Printing | Class | B2 letters, strict / OCR-repaired | Coverage | OCR splits+merges / lost or extra words per 1,000 | Note |
|---|---|---|---|---|---|---|---|
| DP17 | 1800 | Laws of the state of New Jersey; revised and published,… | A | 759 / 759 | 0.986 | 10.57 / 15.85 |  |
| DP19 | 1800 | The life of George Washington | A | 759 / 759 | 0.996 | 0.75 / 0.0 | American Sunday-School Union imprint: printed after 1824, not 1800 as the Archive dates it |
| DP24 | 1805 | Universal History, Ancient and Modern: From the Earlies… | A | 759 / 759 | 0.76 | 10.57 / 90.57 |  |
| DP27 | 1811 | A concise and impartial history of the American revolut… | A | 759 / 759 | 0.997 | 3.02 / 6.04 |  |
| DP28 | 1811 | The history of North and South America : from its disco… | A | 759 / 759 | 0.986 | 5.28 / 4.53 |  |
| DP33 | 1820 | The constitutions of the United States of America; with… | A | 759 / 759 | 0.995 | 3.02 / 0.0 |  |
| DP35 | 1821 | History of the United States : from their first settlem… | A | 759 / 759 | 0.994 | 5.28 / 3.77 |  |
| LP01 | 1829 | Lives of the Signers of the Constitution | A | 759 / 759 | 0.995 | 0.75 / 1.51 |  |
| LP02 | 1829 | Lives of the signers to the Declaration of Independence | A | 759 / 759 | 0.996 | 2.26 / 0.0 |  |
| LP04 | 1832 | Lives of the signers to the Declaration of independence | A | 759 / 759 | 0.995 | 1.51 / 0.0 |  |
| LP08 | 1834 | Lives of the signers to the Declaration of Independence | A | 759 / 759 | 0.994 | 2.26 / 2.26 |  |
| LP11 | 1840 | Lives of the signers to the Declaration of independence | A | 759 / 759 | 0.995 | 1.51 / 0.0 |  |
| LP15 | 1844 | A history of the life and services of Captain Samuel De… | A | 759 / 759 | 0.995 | 2.26 / 2.26 |  |
| LP18 | 1846 | The probe : or, One hundred and two essays on the natur… | A | 759 / 759 | 0.997 | 0.0 / 0.0 |  |
| LP20 | 1848 | The moral probe | A | 759 / 759 | 0.997 | 0.0 / 0.0 |  |
| LP21 | 1848 | The moral probe : or, One hundred and two essays on the… | A | 759 / 759 | 0.997 | 0.0 / 0.75 |  |
| LP29 | 1860 | Thrilling incidents in American history; being a select… | A | 759 / 759 | 0.994 | 0.75 / 2.26 |  |
| LP31 | 1864 | Dictionary of the United States Congress : compiled as … | A | 759 / 759 | 0.998 | 0.75 / 0.0 |  |
| LP35 | 1868 | Dictionary of the United States Congress, and the gener… | A | 759 / 759 | 0.992 | 2.26 / 3.02 |  |
| LP42 | 1872 | The moral probe | A | 759 / 759 | 0.996 | 0.75 / 3.02 |  |
| LP44 | 1875 | A grammar school history of the United States: to which… | A | 759 / 759 | 0.998 | 0.75 / 0.0 |  |
| LP45 | 1875 | A text book on civil government in the United States  | A | 759 / 759 | 0.995 | 0.75 / 0.75 |  |
| LP50 | 1879 | The American cyclopaedia: a popular dictionary of gener… | A | 759 / 759 | 0.995 | 0.75 / 0.0 |  |
| LP51 | 1880 | History of the United States of America; for the use of… | A | 759 / 759 | 0.995 | 0.0 / 0.0 |  |
| LP54 | 1883 | The American cyclopaedia: a popular dictionary of gener… | A | 759 / 759 | 0.998 | 1.51 / 0.0 |  |
| LP55 | 1884 | Gay's standard history of the world's great nations ...… | A | 759 / 759 | 0.995 | 0.75 / 3.77 |  |
| LP66 | 1852 | Indiana revised statutes, 1852, volume 1 | A | 759 / 759 | 0.995 | 0.0 / 25.66 |  |
| LP69 | 1856 | Records of the Colony of Rhode Island and Providence Pl… | A | 759 / 759 | 0.995 | 2.26 / 9.06 |  |
| LP76 | 1872 | Republicanism in America. A history of the colonial and… | A | 759 / 759 | 0.982 | 10.57 / 6.79 |  |
| LP77 | 1872 | Republicanism in America. A history of the colonial and… | A | 759 / 759 | 0.991 | 2.26 / 0.75 |  |
| LP78 | 1879 | Republicanism in America: A History of the Colonial and… | A | 759 / 759 | 0.996 | 0.75 / 2.26 |  |
| LP79 | 1883 | United States duties on imports. 1883. Rev., cor., and … | A | 759 / 759 | 0.995 | 3.77 / 9.06 |  |
| LP80 |  | Republicanism in America: a history of the colonial and… | A | 759 / 759 | 0.998 | 1.51 / 1.51 |  |
| DP06 | 1795 | An historical, geographical, commercial, and philosophi… | B | 757 / 759 | 0.989 | 9.81 / 13.58 |  |
| DP10 | 1796 | An historical, geographical, commercial, and philosophi… | B | 750 / 759 | 0.985 | 7.55 / 9.81 |  |
| DP31 | 1819 | An historical, topographical, and statistical view of t… | B | 545 / 759 | 0.99 | 9.81 / 10.57 |  |
| LP06 | 1833 | The Western Reader: A Series of Useful Lessons, Designe… | B | 695 / 759 | 0.985 | 3.02 / 6.04 |  |
| LP09 | 1835 | A new gazetteer | B | 423 / 759 | 0.992 | 3.02 / 26.42 |  |
| LP14 | 1842 | Lives of the signers of the Declaration of Independence | B | 741 / 759 | 0.995 | 1.51 / 2.26 |  |
| LP16 | 1845 | A compendium of ancient and modern history; | B | 741 / 759 | 0.995 | 0.0 / 0.0 |  |
| LP28 | 1859 | Dictionary of the United States Congress, containing bi… | B | 446 / 759 | 0.996 | 0.75 / 0.75 |  |
| LP32 | 1865 | The constitutional text book: a practical and familiar … | B | 635 / 759 | 0.987 | 6.04 / 6.79 |  |
| LP33 | 1867 | History of the United States of America; for the use of… | B | 756 / 759 | 0.991 | 3.02 / 0.75 |  |
| LP36 | 1868 | Our rulers and our rights: or, Outlines of the United S… | B | 754 / 759 | 0.989 | 6.79 / 9.06 |  |
| LP46 | 1876 | Biographical annals of the civil government of the Unit… | B | 741 / 759 | 0.995 | 0.75 / 0.0 |  |
| LP47 | 1876 | Footprints of the ages | B | 741 / 759 | 0.997 | 0.75 / 0.0 |  |
| LP48 | 1876 | Footprints of the ages, our Method of Government and Ce… | B | 741 / 759 | 0.998 | 0.75 / 8.3 |  |
| LP53 | 1881 | Footprints of the ages, and the American citizen's trea… | B | 741 / 759 | 0.998 | 1.51 / 6.79 |  |
| LP56 | 1885 | Footprints of the ages and the American citizen's treas… | B | 741 / 759 | 0.998 | 1.51 / 3.77 |  |
| LP57 |  | A course of lectures on the constitutional jurisprudenc… | B | 741 / 759 | 0.995 | 2.26 / 0.0 |  |
| LP64 | 1848 | A codification of the statute law of Georgia : includin… | B | 741 / 759 | 0.994 | 3.02 / 0.0 |  |
| LP68 | 1852 | The revised statutes of Kentucky | B | 35 / 759 | 0.992 | 5.28 / 8.3 |  |
| LP75 | 1869 | Republicanism in America: a history of the colonial and… | B | 694 / 759 | 0.993 | 5.28 / 2.26 |  |
| DP01 | 1786 | Acts and laws of the state of Connecticut, in America. … | C | 605 / 759 | 0.909 | 25.66 / 39.25 | missing *a* at 233; extra *in* at 507 |
| DP03 | 1794 | An impartial history of the present war in America; con… | C | 662 / 759 | 0.962 | 14.34 / 32.45 | other word *is* at 140; other word *usurpations,* at 316; missing *to* at 392 |
| DP09 | 1795 | The history of England, from the year 1765, to the year… | C | 162 / 759 | 0.974 | 10.57 / 43.02 | missing *connected* at 21; missing *instituted* at 115; missing *to* at 247 |
| DP13 | 1799 | A summary history of New-England, from the first settle… | C | 694 / 759 | 0.981 | 10.57 / 18.11 | missing *sole* at 452; missing *a* at 664 |
| DP15 | 1800 | A digest of the laws of the state of Georgia From its f… | C | 666 / 759 | 0.989 | 9.06 / 6.79 | extra *the* at 750 |
| DP18 | 1800 | The constitutions of the United States according to the… | C | 552 / 759 | 0.985 | 6.04 / 6.79 | missing *jury;* at 745 |
| DP25 | 1807 | The life of George Washington, commander in chief of th… | C | 163 / 759 | 0.974 | 26.42 / 17.36 | extra *one* at 24; other word *the* at 32; extra *the* at 348 |
| DP37 | 1821 | Reports of the proceedings and debates of the conventio… | C | 708 / 759 | 0.964 | 18.11 / 19.62 | other word *systems* at 297; missing *which* at 704 |
| LP07 | 1834 | History of the American revolution, with a preliminary … | C | 270 / 759 | 0.989 | 3.02 / 6.04 | missing *of* at 46 |
| LP10 | 1838 | A new Gazetteer or Geograpical Dictionary of North Amer… | C | 146 / 759 | 0.992 | 3.02 / 31.7 | extra *tener* at 269 |
| LP12 | 1841 | Lives of the signers to the Declaration of independence | C | 527 / 759 | 0.996 | 15.85 / 1.51 | extra *ever* at 130 |
| LP13 | 1842 | A history and new gazetteer, or geographical dictionary… | C | 527 / 759 | 0.993 | 11.32 / 27.17 | extra *ever* at 130 |
| LP17 | 1846 | The Constitution of the United States of America: The P… | C | 731 / 759 | 0.945 | 3.77 / 9.81 | missing *measures.* at 461 |
| LP25 | 1857 | The fruits of economy ; or, interesting tables, showing… | C | 708 / 759 | 0.992 | 1.51 / 0.75 | extra *an* at 517 |
| LP26 | 1857 | The fruits of economy; | C | 708 / 759 | 0.992 | 2.26 / 0.0 | extra *an* at 517 |
| LP30 | 1863 | Guide to American politics, or, A complete view of the … | C | 270 / 759 | 0.993 | 1.51 / 0.75 | missing *of* at 46; other word *of* at 125 |
| LP34 | 1868 | Dictionary of the United States Congress : and the gene… | C | 740 / 759 | 0.974 | 1.51 / 21.13 | missing *power.* at 654 |
| LP37 | 1868 | The Constitution of the United States Defined and Caref… | C | 740 / 759 | 0.988 | 0.75 / 9.81 | other word *be* at 485; extra *the* at 750 |
| LP38 | 1868 | The Constitution of the United States defined and caref… | C | 741 / 759 | 0.998 | 12.83 / 0.0 | extra *the* at 750 |
| LP39 | 1870 | A grammar school history of the United States: to which… | C | 628 / 759 | 0.997 | 1.51 / 0.0 | other word *be* at 194 |
| LP40 | 1870 | Republicanism in America : a history of the colonial an… | C | 677 / 759 | 0.991 | 5.28 / 6.04 | extra *in* at 369 |
| LP41 | 1871 | A compendium of ancient and modern history | C | 637 / 759 | 0.991 | 1.51 / 0.0 | missing *of* at 281 |
| LP43 | 1874 | A grammar school history of the United States: to which… | C | 637 / 759 | 0.998 | 1.51 / 0.0 | extra *i* at 286 |
| LP49 | 1876 | The Constitution of the United States defined and caref… | C | 741 / 759 | 0.998 | 0.0 / 0.0 | extra *the* at 750 |
| LP52 | 1880 | Our presidential candidates and Political compendium. A… | C | 741 / 759 | 0.997 | 4.53 / 8.3 | missing *jury;* at 745 |
| LP59 | 1828 | The American's guide: comprising the Declaration of Ind… | C | 757 / 759 | 0.986 | 7.55 / 4.53 | other word *the* at 64 |
| LP60 | 1832 | The American's guide: comprising the Declaration of ind… | C | 270 / 759 | 0.996 | 1.51 / 0.0 | missing *of* at 46 |
| LP61 | 1842 | Journals of the provincial congress, Provincial convent… | C | 694 / 759 | 0.994 | 3.02 / 3.77 | missing *public* at 448; missing *armed* at 688 |
| LP62 | 1845 | A codification of the statute law of Georgia : includin… | C | 741 / 759 | 0.995 | 0.75 / 0.0 | missing *a* at 696 |
| LP63 | 1846 | Voices of the true-hearted .. | C | 741 / 759 | 0.995 | 0.0 / 0.0 | missing *us;* at 691; missing *world;* at 724 |
| LP67 | 1852 | The revised Statutes of Kentucky: By C. A. Wickliffe, S… | C | 181 / 759 | 0.955 | 3.77 / 20.38 | missing *powers* at 30; missing *God* at 48; missing *He* at 655 |
| LP71 | 1859 | The revised statutes of the state of New York : as alte… | C | 738 / 759 | 0.991 | 4.53 / 7.55 | missing *armed* at 688; missing *which* at 704 |
| LP74 | 1867 | A treatise on government, and constitutional law : bein… | C | 694 / 759 | 0.995 | 3.77 / 18.87 | missing *of* at 454 |
| DP02 | 1786 | History of the war with America, France, Spain and Holl… | fail | 47 / 759 | 0.771 | 10.57 / 178.11 | fail: the volume does not print the full text (coverage 0.77) |
| DP04 | 1795 | A concise and impartial history of the American Revolut… | fail | 516 / 759 | 0.736 | 2.26 / 101.89 | fail: the volume does not print the full text (coverage 0.74) |
| DP05 | 1795 | An historical journal of the American war. Extracted fr… | fail | — / — | — | — / — | no Declaration |
| DP07 | 1795 | Elements of Geography and of Natural and Civil History;… | fail | 723 / 759 | 0.982 | 14.34 / 27.92 | fail: a named variant point differs |
| DP08 | 1795 | The history of England, from the Revolution to the comm… | fail | 685 / 759 | 0.72 | 10.57 / 101.13 | fail: the volume does not print the full text (coverage 0.72) |
| DP11 | 1797 | Elements of geography, and of natural and civil history… | fail | 511 / 759 | 0.975 | 4.53 / 18.11 | fail: a named variant point differs |
| DP12 | 1798 | Laws of the state of Vermont; revised and passed by the… | fail | 508 / 560 | 0.922 | 17.36 / 22.64 | fail: a named variant point differs |
| DP14 | 1799 | An historical, geographical, commercial, and philosophi… | fail | 607 / 759 | 0.867 | 6.79 / 79.25 | fail: the volume does not print the full text (coverage 0.87) |
| DP16 | 1800 | A summary of universal history; in nine volumes. Exhibi… | fail | — / — | — | — / — | no Declaration |
| DP20 | 1801 | the history of rise, progress, and establishment of the… | fail | 42 / 759 | 0.798 | 18.87 / 102.64 | fail: the volume does not print the full text (coverage 0.80) |
| DP21 | 1804 | The History of the Discovery and Settlement: To the Pre… | fail | 629 / 759 | 0.652 | 4.53 / 110.94 | fail: the volume does not print the full text (coverage 0.65) |
| DP22 | 1805 | History of Great Britain: from the Revolution, 1688, to… | fail | 93 / 759 | 0.126 | 2.26 / 100.38 | fail: the volume does not print the full text (coverage 0.13) |
| DP23 | 1805 | The History of North and South America, from Its Discov… | fail | — / — | — | — / — | fail: the Declaration found is too short (1111 words; extract or trunc |
| DP26 | 1809 | An original and authentic journal of occurrences during… | fail | — / — | — | — / — | no Declaration |
| DP29 | 1815 | Modern history of England from the revolution in 1688 t… | fail | 270 / 759 | 0.36 | 4.53 / 138.87 | fail: the volume does not print the full text (coverage 0.36) |
| DP30 | 1816 | The history of Virginia, from its first settlement to t… | fail | 114 / 759 | 0.127 | 0.0 / 101.89 | fail: a named variant point differs |
| DP32 | 1820 | The Juvenile Mentor, Or Select Readings: Being American… | fail | 586 / 759 | 0.225 | 0.0 / 93.58 | fail: a named variant point differs |
| DP34 | 1820 | history of the war of the independence of the united st… | fail | 657 / 759 | 0.318 | 0.0 / 88.3 | fail: a named variant point differs |
| DP36 | 1821 | Laws of the state of New-Jersey | fail | 734 / 756 | 0.948 | 5.28 / 19.62 | fail: a named variant point differs |
| DP38 | 1821 | The history of America | fail | — / — | — | — / — | no Declaration |
| DP39 | 1822 | History of the United States, from their first settleme… | fail | 702 / 702 | 0.997 | 0.0 / 3.77 | fail: not Beale's text in full |
| LP03 | 1832 | A New gazetteer, or geographical dictionary, of North A… | fail | 147 / 759 | 0.485 | 1.51 / 98.87 | fail: the volume does not print the full text (coverage 0.48) |
| LP05 | 1833 | A New gazetteer, or, Geographical dictionary of North A… | fail | 169 / 759 | 0.486 | 2.26 / 92.08 | fail: the volume does not print the full text (coverage 0.49) |
| LP19 | 1848 | The Principles of Civil Government | fail | 679 / 702 | 0.989 | 0.75 / 0.75 | fail: not Beale's text in full |
| LP22 | 1849 | The American Manual: Containing a Brief Outline of the … | fail | 536 / 759 | 0.203 | 0.75 / 95.85 | fail: a named variant point differs |
| LP23 | 1851 | Des auswanderers handbuch. Getreue schilderung der Vere… | fail | 560 / 560 | 0.995 | 25.66 / 7.55 | fail: a named variant point differs |
| LP24 | 1857 | History of the United States : from their first settlem… | fail | 687 / 702 | 0.993 | 0.75 / 42.26 | fail: not Beale's text in full |
| LP27 | 1858 | A History of the United States of America: On a Plan Ad… | fail | — / — | — | — / — | no Declaration |
| LP58 |  | Prose writers of America; a collection of eloquent and … | fail | — / — | — | — / — | no Declaration |
| LP65 | 1851 | The pictorial field-book of the revolution : or, Illust… | fail | 498 / 756 | 0.168 | 0.0 / 90.57 | fail: a named variant point differs |
| LP70 | 1859 | The pictoral field-book of the revolution; or, Illustra… | fail | 463 / 756 | 0.168 | 0.0 / 89.81 | fail: a named variant point differs |
| LP72 | 1860 | The pictorial field-book of the revolution ; or, Illust… | fail | 486 / 756 | 0.172 | 0.75 / 89.81 | fail: a named variant point differs |
| LP73 | 1864 | The American's guide: comprising the Declaration of ind… | fail | 615 / 436 | 0.996 | 2.26 / 1.51 | fail: not Beale's text in full |


---


# Phase 1: manifest and method (2026-12-04)

## Summary

- **Matyas's list of 26 is not public.** It exists only in his book *Beale Treasure Story: The Hoax Theory Deflated* (2011), Appendix 12. What is public:
  - the totals: 26 of the 321 pre-1823 printings in his *Checklist* are compatible, all of them books;
  - the readings that discriminate between printings, with how often each occurs;
  - the free *Checklist* PDF itself, a 744-page catalog of 358 works.
- **The class was rebuilt from the texts instead, without downloads.**
  - The Internet Archive's full-text search and its search-inside snippets were run on 168 candidate items from 1776–1822, for four of Beale's readings: 95 *unalienable*, 148–149 *alter or to abolish*, 155 *institute a new government*, and 509–510 *mean time*.
  - Results: **21 items have all four readings, 47 are consistent so far, 64 are incompatible, and 36 have no Declaration that search can find.**
  - Grouped into editions and curated, that gives **39 candidate printings of 1776–1822, all located with a text layer on the Internet Archive**. 15 show all four readings, and 24 show two or three with none against.
- **Several well-known books are excluded**:
  - Sanderson's *Biography of the Signers* (1820), which has no *a* and has *meantime*;
  - Ramsay's *History of the American Revolution* (1789);
  - every *Constitutions of the Several States*, 1781–1796;
  - the *Journals of Congress* (1777 and 1800);
  - Warren (1805), Snowden (1817–18), Robertson (1817), M'Culloch (1813) and the 1818 Franklin *Memoirs*.
  - The 1819 *Revised Code of Virginia* prints no Declaration that search can find.
- **The late tier (ledger H230, 1826–1885)** has **80 candidate editions**: 58 at priority 1 and 22 at priority 2. **No Virginia imprint of those years on the Internet Archive shows all four readings.**
- **Manifest** (`data/raw/doi_printings.planned_manifest.tsv`, 278 files, every size exact):

  | Tier | Contents | Files | Size |
  |---|---|---|---|
  | **1776–1822, required** | 39 text layers, plus the *Checklist* and the Harvard database | 41 | **63.6 MB** |
  | 1776–1822, conditional | Declaration page images, used only to check control events | 39 | 326.4 MB |
  | 1776–1822, optional | hOCR (1.28 GB), second witnesses (15.9 MB), short-title checklist and addenda | 47 | 1,298.4 MB |
  | **1826–1885** | 80 text layers (92.4 MB for priority 1 alone) | 80 | **150.1 MB** |
  | 1826–1885, optional | hOCR | 71 | 3,216.0 MB |

  - **The recommended first approval is the two text tiers, about 214 MB.**
  - **No item needs a sign-in.**
  - Matyas's PDFs come with terms: personal, educational or informational use, non-commercial, and not to be modified.
  - The Harvard database PDF has to be fetched in a browser, because scripted requests get a 403.
- **Method and code.**
  - `beale/doi_printings.py` carries out the phase 2 design: OCR cleaning, alignment to Beale's text, the B2 control, the H1 read-on, the H2 every-start scan with miscount refinement, OCR noise simulation and planted-key power.
  - Its selftest runs on the local Declaration. Beale's text decodes B2 at **759/763**, while the pamphlet's text gets 699, a printing without the *a* gets 560 and one with *alter or abolish* gets 549.
  - OCR word splits and merges at about 6 per 1,000 words cut the planted-key recovery of the scan pipeline from 11/12 to 8/12. Refinement still finds noisy keys when it is started at the true start, so phase 2 refines every start and repairs and measures word boundaries for each volume.

## Why this workstream

B2 is a book cipher on a **printed** Declaration of a particular textual class. The printed numbering in the pamphlet differs from the printing Beale counted, and Beale also made his own counting slips.

If B1 or B3 were genuine and made the same way, the natural key is the same volume read on past the Declaration. Trist's 1847 ciphers used two texts from one book, and Matyas makes the same argument ([id28](http://www.bealetreasurestory.com/id28.html)).

Gutenberg cannot reach these volumes. A sliding search also cannot stitch the Declaration to whatever a given book printed after it.

## What is public about Matyas's 26 printings

**What Matyas says, in his own words** ([bealetreasurestory.com id26](http://www.bealetreasurestory.com/id26.html), [id28](http://www.bealetreasurestory.com/id28.html)):

- **His checklist.** Matyas, *Declaration of Independence: A Checklist of Books, Pamphlets, and Periodicals Printing the U.S. Declaration of Independence, 1776–1825* (2009):
  - 744 pages and 358 works;
  - **321** of the works were printed before 1823;
  - an appendix lists 134 newspaper titles with 272 issues.
  - He obtained a copy of each Declaration and compared its wording with the Declaration reconstructed from B2.
- **The result.** "Beale's reconstructed Declaration is consistent with **26 of the 321** candidate Declarations, **all taken from books**." The pamphlet's own Declaration matches none of them, so it came from a work printed after 1822.
- **Where the list is.** "A list of the titles of these 26 books is given in **BTS I, Appendix 12**." BTS I is *Beale Treasure Story: The Hoax Theory Deflated* (2011), a book still in copyright.
  - **The list is not public anywhere else.** Searches of his two sites, Cipher Mysteries and the general web found no copy of it.
  - Pelling's 2018 post gives the totals as 327 and 26 but names no titles.

**The discriminating readings Matyas names.** Counts are out of the 321 pre-1823 printings.

| Word(s) in Beale's numbering | Beale's reading (from B2) | Printings with Beale's reading | Other readings |
|---|---|---|---|
| 95 | *unalienable* | "most" printings before 1823 | *inalienable* (the pamphlet) |
| 148–149 | *alter or **to** abolish* | 257 | 64 have one word (*or* or *and*) |
| 155 | institute **a** new government | **112** | 209 lack *a* |
| 509–510 | *mean time* (two words) | 305 | 16 have *meantime* (the pamphlet) |

The 155 reading is the main filter: it removes two printings in three.

**Beale's own counting errors**, according to Matyas, are:
- a word omitted in 241–246, in 630–640 and in 670–680;
- the (480) marker written twice.

The project's `doi_beale.json` reaches the same profile independently. It is transplanted in the control.

**Bot challenges.** Two catalogs that could list candidates directly sit behind bot challenges, and these were not attempted further:
- the HathiTrust full-text search;
- the Evans-TCP full-text search at quod.lib.umich.edu.

## How the printings were identified without the list

Matyas's list is not public, so this phase rebuilt the candidate class from the texts themselves. Everything below used read-only search and metadata requests, at least 1.1 s apart, with a generic User-Agent. Nothing was downloaded.

1. **Full-text search for the candidates.** The Internet Archive's full-text search was run over items dated 1776–1822 for phrases that only a Declaration of the right class contains.
   - The main query was "institute **a** new government", including the long-s OCR form *inftitute*, and "a new government laying its foundation", which contains no long s.
   - Other phrases mapped the rest of the field: the Declaration's presence (*course of human events*, *plundered our seas*), *unalienable*, *alter or to abolish* and *remaining in the mean time*.
   - These queries returned **122 non-periodical items**. Another **46 items** were added by title because they are well-known period books that print the Declaration: laws of the United States and of the states, *Journals of Congress*, *Constitutions of the Several States*, the Virginia codes, Ramsay, Gordon, Warren, Botta, Sanderson, Webster's *American Selection* and others.
2. **Per-item readings.** For each of the 168 items, the Archive's search-inside service returned snippets with leaf numbers for the four discriminating readings and for the Declaration's first and last words. A regex screen then classed each item as one of:
   - *consistent* (all four readings as Beale's);
   - *consistent so far* (k of 4 seen, none against);
   - *incompatible* (a reading against Beale's text);
   - *no Declaration found* by OCR.
3. **Files and sizes.** The metadata API gave each item's files and exact sizes. HEAD requests gave the exact size of every Declaration page image.
4. **Grouping into editions.** Items were grouped into editions by title, year and volume. For each edition we picked a primary scan: library scans ahead of Google's, and microfilm-derived images last. A second scan of the same edition, where one exists, is listed as an optional witness.

**Limits of the screen.**
- **It sees only what the OCR got right.** A Declaration with garbled OCR on a key line shows up as "?" or is missed entirely. Step 0 of phase 2 (Matyas's *Checklist*) closes that gap.
- **Four readings are necessary but not sufficient.** Matyas compared whole texts, and the B2 control in phase 2 does the same. Some "consistent" printings will fail it, and the control decides.
- **Internet Archive dates are sometimes wrong.** For example, an 1845 *Statutes at Large* is dated 1789. The imprint year is checked on each title page in phase 2.

## Results: candidate printings of 1776–1822

The columns show, for each of Beale's readings, whether the snippets showed it (✓), showed nothing (?) or contradicted it (✗):

| Column | Beale's reading |
|---|---|
| 95 | *unalienable* |
| 148 | *alter or **to** abolish* |
| 155 | *institute **a** new government* |
| 509 | *mean time* |

- **Declaration leaves** are the Internet Archive leaf numbers. An asterisk means the end leaf was inferred as start + 5.
- **Words after it** is estimated from the text layer's size (about 6.2 bytes per word) and the share of leaves after the Declaration.
- **Required MB** is the text layer. **Optional MB** is hOCR plus a second scan.
- Every printing also has its Declaration page images listed as a **conditional** item, with exact sizes.

| ID | Year | Printing (Internet Archive scan) | 95 | 148 | 155 | 509 | Declaration leaves | Words after it (est.) | Required MB | Optional MB |
|---|---|---|---|---|---|---|---|---|---|---|
| DP01 | 1786 | Acts and laws of the state of Connecticut, in America.  1786 (`bim_eighteenth-century_acts-and-laws-of-the-sta_connecticut_1786`) | ✓ | ✓ | ✓ | ? | n16–n17 | 270,521 | 1.76 | 76.01 |
| DP02 | 1786 | Andrews, History of the War with America (London 1785-86) (`cihm_27916`) | ✓ | ✓ | ✓ | ✓ | n234–n238 | 73,334 | 0.90 | 29.04 |
| DP03 | 1794 | An impartial history of the present war in America; containing an account of i… (`bim_eighteenth-century_an-impartial-history-of-_murray-james_1794`) | ✓ | ? | ✓ | ✓ | n136–n141* | 135,301 | 1.10 | 45.39 |
| DP04 | 1795 | A concise and impartial history of the American Revolution. To which is prefix… (`bim_eighteenth-century_a-concise-and-impartial-_lendrum-john_1795_2`) | ✓ | ✓ | ✓ | ✓ | n89–n95 | 111,161 | 0.90 | 50.28 |
| DP05 | 1795 | An historical journal of the American war. Extracted from the publications of … (`bim_eighteenth-century_an-historical-journal-of_pemberton-thomas-membe_1795`) | ✓ | ✓ | ✓ | ? | n32–n37* | 93,171 | 0.69 | 48.80 |
| DP06 | 1795 | Winterbotham, Historical ... View of the American United States (London 1795) (`b33086084_0001`) | ✓ | ✓ | ✓ | ✓ | n528–n531 | 39,125 | 1.66 | 45.06 |
| DP07 | 1795 | Elements of Geography and of Natural and Civil History; containing, I. The Ord…; Darton and Harvey (London) (`india.history.resource.71985`) | ? | ✓ | ✓ | ? | n606–n609 | ? | 2.09 | 51.62 |
| DP08 | 1795 | The history of England, from the Revolution to the commencement of the present… (`bim_eighteenth-century_the-history-of-england-_1795`) | ✓ | ? | ✓ | ✓ | n297–n302 | 58,060 | 0.98 | 59.44 |
| DP09 | 1795 | The history of England, from the year 1765, to the year 1795. Being a continua… (`bim_eighteenth-century_the-history-of-england-_barlow-joel_1795_2`) | ✓ | ✓ | ? | ? | n316–n320 | 57,971 | 1.07 | 40.38 |
| DP10 | 1796 | Winterbotham, Historical ... View of the United States (New York 1796) (`historicalgeogra01wint`) | ? | ✓ | ✓ | ✓ | n522–n525 | 44,019 | 1.88 | 43.15 |
| DP11 | 1797 | Elements of geography, and of natural and civil history. ... By John Walker. -… (`bim_eighteenth-century_elements-of-geography-a_walker-john_1797`) | ✓ | ✓ | ? | ? | n577–n580 | 33,534 | 1.86 | 63.77 |
| DP12 | 1798 | Laws of the state of Vermont; revised and passed by the legislature, in the ye… (`bim_eighteenth-century_laws-of-the-state-of-ver_1798`) | ✓ | ✓ | ? | ? | n2–n6 | 256,441 | 1.60 | 59.35 |
| DP13 | 1799 | Hannah Adams, Summary History of New-England (Dedham 1799) (`summaryhistoryof00adam`) | ✓ | ✓ | ✓ | ✓ | n347–n352 | 46,992 | 0.88 | 31.74 |
| DP14 | 1799 | An historical, geographical, commercial, and philosophical view of the America…; London : Printed for the compiler ...  (`cihm_37968`) | ✓ | ✓ | ✓ | ✓ | n551–n554 | 40,746 | 1.81 | 49.59 |
| DP15 | 1800 | A digest of the laws of the state of Georgia From its first establishment as a…; R. Aitken, Philadelphia (`digestoflawsofst1800stat`) | ✓ | ? | ? | ✓ | n15–n18 | 549,516 | 3.48 | 79.85 |
| DP16 | 1800 | A summary of universal history; in nine volumes. Exhibiting the rise, decline,… (`bim_eighteenth-century_a-summary-of-universal-h_anquetil-louis-pierre_1800_9`) | ✓ | ? | ✓ | ? | n633–n638* | 10,962 | 1.03 | 48.90 |
| DP17 | 1800 | Laws of the State of New-Jersey (Paterson, Newark 1800) (`bim_eighteenth-century_laws-of-the-state-of-new_1800`) | ✓ | ✓ | ✓ | ? | n468–n470 | 46,934 | 2.50 | 80.73 |
| DP18 | 1800 | The constitutions of the United States according to the latest amendments : to…; Philadelphia : Printed for Robert Camp (`constitutionsofu00unse_0`) | ✓ | ✓ | ? | ✓ | n9–n12 | 117,376 | 0.76 | 21.11 |
| DP19 | 1800 | The life of George Washington; Philadelphia (`lifeofgeorgewash00amer_0`) | ✓ | ✓ | ✓ | ✓ | n259–n265 | 1,226 | 0.41 | 12.48 |
| DP20 | 1801 | the history of rise, progress, and establishment of the independence of the ..… (`historyriseprog05gordgoog`) | ✓ | ✓ | ? | ✓ | n96–n100 | 169,738 | 1.33 | 10.05 |
| DP21 | 1804 | Mavor, Universal History / History of the Discovery and Settlement of America … (`historydiscover00mavogoog`) | ✓ | ✓ | ✓ | ✓ | n268–n273* | 34,352 | 0.65 | 7.27 |
| DP22 | 1805 | History of Great Britain: from the Revolution, 1688, to the conclusion of the … (`10278596bsb`) | ✓ | ? | ✓ | ✓ | n485–n489 | 21,267 | 0.88 | 23.41 |
| DP23 | 1805 | The History of North and South America, from Its Discovery to the Death of ...; Jacob Johnson (`historynorthand00snowgoog`) | ? | ✓ | ✓ | ? | n290–n294 | 36,377 | 0.87 | 6.77 |
| DP24 | 1805 | Mavor, Universal History, Ancient and Modern (New York: Collins for Stansbury … (`universalhistor66mavogoog`) | ✓ | ✓ | ✓ | ✓ | n274–n279 | 34,078 | 0.68 | 7.42 |
| DP25 | 1807 | The life of George Washington, commander in chief of the armies, and late pres…; New-York, Printed by, and for, John Lo (`lifeofgeorgewash01corr`) | ? | ✓ | ✓ | ? | n132–n139 | 53,705 | 0.53 | 18.08 |
| DP26 | 1809 | An original and authentic journal of occurrences during the late American war,…; Dublin : Printed by Wilkinson & Courtn (`McGillLibrary-rbsc_lc_journal-of-american-war_lande00505-17821`) | ✓ | ✓ | ✓ | ? | n88–n90 | ? | 0.99 | 28.36 |
| DP27 | 1811 | A concise and impartial history of the American revolution : to which is prefi…; Trenton : Re-printed and published by  (`conciseimpartial01lend`) | ✓ | ✓ | ✓ | ? | n383–n387 | 18,958 | 1.05 | 26.32 |
| DP28 | 1811 | The history of North and South America : from its discovery to the death of Ge…; Johnson & Warner, and sold at their st (`historyofnorthso00snow_0`) | ✓ | ✓ | ✓ | ✓ | n286–n290 | 38,869 | 1.00 | 24.82 |
| DP29 | 1815 | Modern history of England from the revolution in 1688 to the General Congress …; London : R. Evans (`modernhistoryofe03clar`) | ? | ✓ | ✓ | ? | n331–n333 | 559,769 | 5.19 | 112.04 |
| DP30 | 1816 | The history of Virginia, from its first settlement to the present day.; Petersburg, Va.: Dickson & Pescud (vol (`historyvirginia01giragoog`) | ✓ | ✓ | ✓ | ? | n179–n183 | 208,236 | 1.90 | 50.54 |
| DP31 | 1819 | An historical, topographical, and statistical view of the United States of Ame…; London : J. Ridgway (`historicaltopog_a01wint`) | ✓ | ✓ | ✓ | ✓ | n528–n531 | 48,475 | 1.88 | 41.24 |
| DP32 | 1820 | The Juvenile Mentor, Or Select Readings: Being American School Class Book No. …; Am. School Class-Book Warehouse (`juvenilementoro01pickgoog`) | ✓ | ✓ | ✓ | ✓ | n255–n258 | 22,953 | 0.82 | 6.28 |
| DP33 | 1820 | The constitutions of the United States of America; with the latest amendments:…; New-York, E. Duyckinck (`constitutionsofu00unse`) | ✓ | ✓ | ✓ | ✓ | n9–n13 | 184,234 | 1.17 | 29.76 |
| DP34 | 1820 | history of the war of the independence of the united states of america; j.maxwell,printer (`historyofwarofin0002char`) | ✓ | ✓ | ✓ | ? | n115–n117 | 128,408 | 0.99 | 25.34 |
| DP35 | 1821 | Grimshaw, History of the United States (Philadelphia: Warner 1821) (`historyofuniteds00dgrim`) | ✓ | ✓ | ✓ | ✓ | n124–n127 | 82,220 | 0.87 | 21.49 |
| DP36 | 1821 | Laws of the state of New-Jersey; Trenton, Printed for the state by J. J (`lawsstatenewjer00penngoog`) | ? | ✓ | ✓ | ? | n15–n20* | 548,557 | 3.47 | 86.52 |
| DP37 | 1821 | Reports of the Proceedings and Debates of the [New York] Convention of 1821 (A… (`reportsproceedi00stongoog`) | ✓ | ✓ | ✓ | ✓ | n18–n20 | 545,183 | 3.48 | 81.26 |
| DP38 | 1821 | The history of America; Philadelphia, R. Desliver (`historyamericav00robegoog`) | ✓ | ✓ | ✓ | ✓ | n14–n18 | 395,051 | 2.52 | 57.46 |
| DP39 | 1822 | History of the United States, from their first settlement as colonies, to the …; Philadelphia, Printed for the author,  (`historyofuniteds02grim`) | ✓ | ✓ | ✓ | ? | n126–n130 | 86,021 | 0.89 | 23.18 |

**What this list is and is not.** It is the set of pre-1823 printings on the Internet Archive that the snippet screen cannot rule out. It is larger than Matyas's 26 for two reasons:
- it includes British books, and Matyas's *Checklist* may treat them differently;
- the four readings are necessary but not sufficient, and Matyas compared whole texts.

The B2 control in phase 2 will cut it down.

**One Virginia imprint is on the list.** DP30 is Burk's *History of Virginia*, vol. 4, by Girardin (Petersburg, 1816). It shows three of the four readings, with *mean time* not yet seen.

**Excluded by hand** (9 items):

- `annualrecordanc01massgoog`: misdated: A. Mudge & Son printed it in the later 19th century.
- `cihm_20943`: a 1810 Montreal pamphlet (Matyas: all compatible printings are books).
- `collectionsofmas00mass_0`: serial publication, Collections of the Massachusetts Historical Society vols. 1-2; a periodical in Matyas's terms.
- `collectionsv2mass`: serial publication, Collections of the Massachusetts Historical Society vol. 2 (1793); a periodical in Matyas's terms.
- `introductiontoen0000fvnp_v4l1`: misdated: a modern anthology.
- `nilesweeklyregis04balt`: periodical (Matyas: all 26 compatible printings are books).
- `publicstatutesa06statgoog`: misdated: Little & Brown's Public Statutes at Large began in 1845.
- `unitedstatescon275offigoog`: date unverified: a Congressional Serial Set volume, probably a later reprint.
- `weeklyregister4181balt`: periodical (Matyas: all 26 compatible printings are books).

**Dropped after merging the evidence from several scans of one edition:**
- M'Culloch's *Concise History* (1813), which has *alter or abolish* in a second scan;
- the 1818 Franklin *Memoirs*, which has *alter or abolish*;
- the *Republican Compiler* (1818), which has *alter or abolish*.

**Incompatible items, each with the reading against it** (from the search-inside snippets on the Declaration's own leaves):

- 1776 The annual register, or, a view of the history, politicks, and literat (`s25id13210980`): *alter or abolish*
- 1777 The Annual Register, or a view of the history, politics, and literatur (`bim_eighteenth-century_the-annual-register-or-_1777_19`): *alter or abolish*
- 1777 Journals of Congress. Containing the proceedings in the year, 1776. Pu (`journalsofcongre00unit_12`): no *a* at 155
- 1778 An impartial history of the present war in America; containing an acco (`bim_eighteenth-century_an-impartial-history-of-_murray-james_1778_2`): *alter and abolish*
- 1779 The history of the war in America, between Great Britain and her colon (`bim_eighteenth-century_the-history-of-the-war-i_1779_1`): *alter or abolish*
- 1780 An impartial history of the war in America, between Great Britain and  (`animpartialhist00burkgoog`): *alter or abolish*
- 1780 An Impartial history of the war in America, between Great Britain and  (`cihm_51547`): *alter or abolish*
- 1781 The constitutions of the several independent states of America; the De (`bim_eighteenth-century_the-constitutions-of-the_1781`): no *a* at 155
- 1782 The constitutions of the several independent states of America; : the  (`constitutionsofs00unkn`): no *a* at 155
- 1782 An impartial history of the war in America; from its first commencemen (`impartialhistory02murr`): *alter and abolish*
- 1785 The constitutions of the several independent states of America; the De (`bim_eighteenth-century_the-constitutions-of-the_1785`): no *a* at 155
- 1790 United States Supreme Court reports (`unitedstatessup02compgoog`): *alter or abolish*
- 1791 The constitutions of the United States, 1791 (`bim_eighteenth-century_the-constitutions-of-the_1791`): no *a* at 155
- 1792 A review of the constitutions of the principal states of Europe, and o (`areviewconstitu01vingoog`): *alter or abolish*
- 1792 [Constitutions des principaux etats de l'Europe. Vols. 1-2. English].  (`bim_eighteenth-century_constitutions-des-princ_delacroix-jacques-vince_1792_2`): *alter or abolish*
- 1792 Laws of the state of New-York, : comprising the Constitution, and the  (`lawsofstateofnew01newy`): no *a* at 155
- 1793 Rules for reducing a great empire to a small one. By the late Benjamin (`bim_eighteenth-century_rules-for-reducing-a-gre_franklin-benjamin_1793`): *alter or abolish*
- 1793 The expediency of a revolution considered: in which the advantages hel (`bim_eighteenth-century_the-expediency-of-a-revo_1793`): *alter or abolish*
- 1795 The history of North America. Containing, a review of the customs and  (`bim_eighteenth-century_the-history-of-north-ame_cooper-rev-mr_1795`): *alter or abolish*
- 1795 The history of the reign of George the Third, king of Great Britain, & (`bim_eighteenth-century_the-history-of-the-reign_1795`): *alter or abolish*
- 1795 The history of North America [microform] : containing, a review of the (`cihm_33467`): *alter or abolish*
- 1796 The constitutions of the United States, ... 1796 (`bim_eighteenth-century_the-constitutions-of-the_1796`): no *a* at 155
- 1797 Laws of the State of Delaware, from the fourteenth day of October, one (`bim_eighteenth-century_laws-of-the-state-of-del_1797_1`): no *a* at 155
- 1800 Journals of Congress: : containing their proceedings from January 1, 1 (`journalsofcongre00unit_0`): no *a* at 155
- 1800 Reports of cases argued and decided in the Supreme Court of the United (`reportscasesarg00hitcgoog`): *alter or abolish*
- 1802 Digest of the laws of the state of Georgia, from its settlement as a B (`digestoflawsofst1802stat`): no *a* at 155
- 1803 Reports of cases argued and adjudged in the Supreme Court of the Unite (`reportscasesarg02howagoog`): *alter or abolish*
- 1804 The Constitutions of the United States : according to the latest amend (`constitutionsun00unkngoog`): no *a* at 155
- 1805 The Eclectic review (`eclecticreview21hoodgoog`): *alter or abolish*
- 1805 History of the rise, progress, and termination of the American Revolut (`historyofrisepro01warr`): *alter or abolish*
- 1805 History of the rise, progress and termination of the American revoluti (`historyofrisepro01warrrich`): *alter or abolish*
- 1807 Appendix to the history of Great Britain, from the revolution, 1688, t (`appendixtohistor02bels`): *alter and abolish*
- 1808 Histories of Greece and Rome, of South and North America (`historiesofgreec00coop`): *alter or abolish*
- 1809 Memoirs of the Hon. Thomas Jefferson, Secretary of State, Vice-Preside (`memoirsofhonthom01carprich`): *alter and abolish*
- 1811 The Constitutions of the United States, according to the latest amendm (`constitutionsofu00gett`): no *a* at 155
- 1813 A Concise History of the United States (`ConciseHistoryoftheUS`): *alter or abolish*
- 1814 British and foreign state papers (`britishandforei11offigoog`): *alter or abolish*
- 1814 The history of North America [microform] : containing a review of the  (`cihm_17968`): *alter or abolish*
- 1814 The history of North America, containing a review of the customs and m (`historyofnortha00coop`): no *a* at 155, *alter or abolish*
- 1815 The laws of the State of New-Hampshire : with the constitutions of the (`lawsofstateofnew00newh`): no *a* at 155
- 1817 Blackwood's Edinburgh magazine (`blackwoodsedinb197unkngoog`): *inalienable*
- 1817 The history of America : in which is included the posthumous volume, c (`historyofameri01robe`): *inalienable*
- 1817 The history of North and South America, from its discovery to the deat (`historyofnorthso02snow`): *meantime*
- 1817 United States congressional serial set (`unitedstatescon823offigoog`): *meantime*
- 1818 Memoirs of the life and writings of Benjamin Franklin (`b33288628_0008`): *alter or abolish*
- 1818 Cooper's histories of Greece and Rome (`coopershistories00coop`): *alter or abolish*
- 1818 The history of North and South America, from its discovery to the deat (`historyofnorthso01snow`): *meantime*
- 1818 The Republican compiler : comprising a series of scientific, descripti (`republicancompil00evan`): *alter or abolish*
- 1820 Biography of the signers to the Declaration of Independence (`biographyofsign01sand`): no *a* at 155, *meantime*
- 1821 An address, delivered at the request of the committee of arrangements  (`addressdelivered00adam_1`): *meantime*
- 1821 [Anti-slavery pamphlets] (`antislaverypamph00unse`): *alter or abolish*, *inalienable*
- 1821 A complete history of the United States of America, embracing the whol (`completehistoryo03butl`): *alter or abolish*
- 1822 A History of the American Revolution; Comprehending All the Principal  (`bub_gb_RNezWnK0SZcC`): *alter or abolish*
- 1822 A history of the American revolution; comprehending all the principal  (`historyofamerica01alle`): *alter or abolish*
- 1822 The public laws of the state of Rhode-Island and Providence Plantation (`publiclawsstate00washgoog`): no *a* at 155
- 1969 A history of the American Revolution (`ahistoryamerica03watkgoog`): *alter or abolish*
- MDCC The history of the American Revolution (`historyofamerica01rams`): no *a* at 155

## Late tier: printings of 1826–1885 (ledger H230, added to phase 1)

**Why this tier exists.** The stylometry and anachronism results date the pamphlet's author to the 1880s. A fabricator, or a late encoder, would then most likely have used a Declaration printed between 1826 and 1885, and read on in the same volume.

**How the candidates were found (no downloads).** The method is the same as for the early tier, with the date range moved:

1. **Full-text search for the class.** The Internet Archive's full-text search over items dated 1826–1885 returned **1,255 items** with "a new government laying its foundation". That is Beale's reading at word 155 and the main filter.
2. **All four readings together.** **124 items** contain all four of Beale's readings at once: *a new*, *alter or to abolish*, *remaining in the mean time* and *certain unalienable*.
   - Periodicals and newspapers were removed.
   - The rest were grouped into **80 editions**, with one primary scan per edition. The two serial items, a *Congressional Record* volume and a volume of society minutes, were dropped.
3. **Contradictions, flagged but not used to exclude.** Separate searches found the class items that also contain a contradicting phrase:
   - *meantime* (184 items);
   - *alter or abolish* (441);
   - *certain inalienable* (412).

   A contradicting phrase is often in another document in the same book. For example, a state bill of rights reads "reform, alter, or abolish". So such an item is flagged and ranked lower, not excluded. The B2 control decides in phase 2.
4. **Files and Declaration leaves.** For each primary scan:
   - the metadata API gave exact file sizes;
   - one search-inside query located the Declaration's leaf, from which the number of words that follow it was estimated.
   - Page images are not listed for this tier. The coordinator asked for metadata-API sizes only, and images can be added for any printing that passes or nearly passes the control.
5. **Virginia imprints.** The Archive's metadata lists 4,000 texts of 1826–1885 printed at Richmond, Lynchburg, Petersburg, Staunton, Charlottesville, Norfolk, Fredericksburg, Alexandria or Winchester. These were intersected with the full-text class.
   - **No Virginia-printed book in the Archive carries all four readings.**
   - The only Virginia hits are Confederate-era pamphlets and speeches, and the *Southern Historical Society Papers*, a periodical. All but one volume of the *Papers* also contain a contradicting phrase.
   - The metadata query returned exactly 4,000 records, which may be a cap, so this check is not exhaustive.
   - In the early tier, four Virginia compilations show no Declaration that search can find: the 1819 *Revised Code of Virginia*, and the *Collection of all such Acts* of 1794, 1803 and 1808.

**Priorities.**
- **Priority 1:** all four readings, no contradicting phrase anywhere in the item, and a widely sold class of book:
  - school readers and school histories;
  - gazetteers;
  - constitutional and political handbooks;
  - the signers' biographies.
- **Priority 2:** everything else, meaning law compilations, reference works and flagged items.

Within each priority the list runs by date. The control in phase 2 is the same `b2_control` as for the early tier. The search is the same H1 and H2 design. For a printing of the 1880s, H1 also covers a fabricator who counted on past *honor* in his own copy.

**Size of the tier:**
- **150.1 MB** of text layers for all 80 editions;
- **92.4 MB** for the 58 priority-1 editions alone;
- **3,216 MB** of optional hOCR.

**Priority 1** (58 editions):

| ID | Year | Class | Title (Internet Archive scan) | Declaration leaves | Words after it (est.) | Text MB | Flags |
|---|---|---|---|---|---|---|---|
| LP01 | 1829 | biography (P1) | Lives of the Signers of the Constitution (`livesofsignersof0000unse`) | ? | ? | 0.95 | — |
| LP02 | 1829 | biography (P1) | Lives of the signers to the Declaration of Independence (`livesofsignersto00good`) | ? | ? | 1.13 | — |
| LP03 | 1832 | gazetteer (P1) | A New gazetteer, or geographical dictionary, of North America and the … (`cihm_39511`) | n36–n38 | 332,106 | 2.23 | — |
| LP04 | 1832 | biography (P1) | Lives of the signers to the Declaration of independence (`livesofsignersto00goodr`) | ? | ? | 1.13 | — |
| LP05 | 1833 | gazetteer (P1) | A New gazetteer, or, Geographical dictionary of North America and the … (`cihm_52691`) | n32–? | 356,176 | 2.39 | — |
| LP06 | 1833 | school reader (P1) | The Western Reader: A Series of Useful Lessons, Designed to Succeed Co… (`westernreaderas00hallgoog`) | n145–n149 | 23,196 | 0.43 | — |
| LP07 | 1834 | history or reference (P1) | History of the American revolution, with a preliminary view of the cha… (`historyamerican00wilgoog`) | n153–? | 86,166 | 0.92 | — |
| LP08 | 1834 | biography (P1) | Lives of the signers to the Declaration of Independence (`livesofsignersto00good3`) | ? | ? | 1.13 | — |
| LP09 | 1835 | gazetteer (P1) | A new gazetteer (`newgazetteer00dave`) | n36–n38 | 351,451 | 2.36 | — |
| LP10 | 1838 | gazetteer (P1) | A new Gazetteer or Geograpical Dictionary of North America and the Wes… (`newgazetteerorge0000vari`) | n32–n34 | 360,481 | 2.38 | — |
| LP11 | 1840 | biography (P1) | Lives of the signers to the Declaration of independence (`livesofsignersto00good4`) | ? | ? | 1.13 | — |
| LP12 | 1841 | biography (P1) | Lives of the signers to the Declaration of independence (`goodrichssigners00charrich`) | ? | ? | 1.17 | — |
| LP13 | 1842 | gazetteer (P1) | A history and new gazetteer, or geographical dictionary, of North Amer… (`historyandnewgaz00daverich`) | n30–n32 | 473,783 | 3.10 | — |
| LP14 | 1842 | biography (P1) | Lives of the signers of the Declaration of Independence (`livesofsignersof00goodrich`) | ? | ? | 1.17 | — |
| LP15 | 1844 | biography (P1) | A history of the life and services of Captain Samuel Dewees, a native … (`historyoflifeser01hann`) | ? | ? | 0.85 | — |
| LP16 | 1845 | history or reference (P1) | A compendium of ancient and modern history; (`compendiumofanci01kern`) | ? | ? | 1.47 | — |
| LP17 | 1846 | constitutional or political handbook (P1) | The Constitution of the United States of America: The Proximate Causes… (`constitutionuni01hickgoog`) | n345–n349 | 9,326 | 0.37 | — |
| LP18 | 1846 | constitutional or political handbook (P1) | The probe : or, One hundred and two essays on the nature of men and th… (`probeoronehundre00jud`) | n279–? | 15,079 | 0.62 | — |
| LP19 | 1848 | constitutional or political handbook (P1) | The Principles of Civil Government (`principlesofcivi0000andr`) | n217–? | 23,728 | 0.58 | — |
| LP20 | 1848 | constitutional or political handbook (P1) | The moral probe (`moralprobe00juds`) | n287–? | 18,092 | 0.66 | — |
| LP21 | 1848 | constitutional or political handbook (P1) | The moral probe : or, One hundred and two essays on the nature of men … (`moralprobeoroneh00juds`) | n287–? | 18,604 | 0.66 | — |
| LP22 | 1849 | constitutional or political handbook (P1) | The American Manual: Containing a Brief Outline of the Origin and Prog… (`americanmanualc00burlgoog`) | ? | ? | 0.95 | — |
| LP23 | 1851 | history or reference (P1) | Des auswanderers handbuch. Getreue schilderung der Vereinigten Staaten… (`auswanderers00rossrich`) | n225–? | 36,477 | 0.68 | — |
| LP24 | 1857 | history or reference (P1) | History of the United States : from their first settlement as colonies… (`historyofuniteds00grimuoft`) | n141–? | 132,784 | 1.23 | — |
| LP25 | 1857 | history or reference (P1) | The fruits of economy ; or, interesting tables, showing the amount of … (`fruitsofeconomyo00beck`) | n88–n90 | 17,278 | 0.43 | — |
| LP26 | 1857 | history or reference (P1) | The fruits of economy; (`fruitsofeconomy00beck`) | n90–n92 | 36,295 | 0.54 | — |
| LP27 | 1858 | history or reference (P1) | A History of the United States of America: On a Plan Adapted to the Ca… (`ahistoryuniteds05goodgoog`) | ? | ? | 1.17 | — |
| LP28 | 1859 | constitutional or political handbook (P1) | Dictionary of the United States Congress, containing biographical sket… (`dictionaryunite00lanmgoog`) | n662–n665 | 29,205 | 1.90 | — |
| LP29 | 1860 | history or reference (P1) | Thrilling incidents in American history; being a selection of the most… (`thrillinginciden00barb`) | ? | ? | 1.07 | — |
| LP30 | 1863 | constitutional or political handbook (P1) | Guide to American politics, or, A complete view of the fundamental pri… (`guidetoamericanp00baco`) | n44–n48 | 23,547 | 0.24 | — |
| LP31 | 1864 | constitutional or political handbook (P1) | Dictionary of the United States Congress : compiled as a manual of ref… (`dictionaryofunit02lanm`) | n519–n520 | 35,854 | 2.36 | — |
| LP32 | 1865 | constitutional or political handbook (P1) | The constitutional text book: a practical and familiar exposition of t… (`constitutionalt02shepgoog`) | n273–n276 | 18,716 | 0.61 | — |
| LP33 | 1867 | history or reference (P1) | History of the United States of America; for the use of schools (`historyofuniteds07good`) | n329–n331 | 14,672 | 1.13 | — |
| LP34 | 1868 | constitutional or political handbook (P1) | Dictionary of the United States Congress : and the general government (`dictionaryofunitcon00lanm`) | n530–n532 | 88,593 | 3.16 | — |
| LP35 | 1868 | constitutional or political handbook (P1) | Dictionary of the United States Congress, and the general government; … (`dictionaryunite03lanmgoog`) | n550–n552 | 86,974 | 3.27 | — |
| LP36 | 1868 | constitutional or political handbook (P1) | Our rulers and our rights: or, Outlines of the United States governmen… (`ourrulersandour00willgoog`) | ? | ? | 0.87 | — |
| LP37 | 1868 | constitutional or political handbook (P1) | The Constitution of the United States Defined and Carefully Annotated (`constitutionuni02statgoog`) | n32–n38 | 169,783 | 1.15 | — |
| LP38 | 1868 | constitutional or political handbook (P1) | The Constitution of the United States defined and carefully annotated (`constitutionunited00pascrich`) | n35–n41 | 222,919 | 1.52 | — |
| LP39 | 1870 | school reader (P1) | A grammar school history of the United States: to which are added the … (`grammarschoolhis01ande`) | n219–n223 | 28,802 | 0.65 | — |
| LP40 | 1870 | constitutional or political handbook (P1) | Republicanism in America : a history of the colonial and republican go… (`republicanismina00inmccl`) | n731–n733 | 13,635 | 1.60 | — |
| LP41 | 1871 | history or reference (P1) | A compendium of ancient and modern history (`compendiumofanci00kern`) | n388–n390 | 30,413 | 1.60 | — |
| LP42 | 1872 | constitutional or political handbook (P1) | The moral probe (`moralprobe00jud`) | n279–? | 20,177 | 0.66 | — |
| LP43 | 1874 | school reader (P1) | A grammar school history of the United States: to which are added, the… (`grammarschoolhis00ande`) | n245–n249 | 36,349 | 0.78 | — |
| LP44 | 1875 | school reader (P1) | A grammar school history of the United States: to which are added, the… (`grammarschoolhis00ande_0`) | n295–n299 | 27,572 | 0.83 | — |
| LP45 | 1875 | constitutional or political handbook (P1) | A text book on civil government in the United States  (`atextbookoncivi01martgoog`) | n308–n311 | 9,378 | 0.53 | — |
| LP46 | 1876 | constitutional or political handbook (P1) | Biographical annals of the civil government of the United States durin… (`biographicalannalanm`) | n500–n501 | 236,337 | 5.15 | — |
| LP47 | 1876 | history or reference (P1) | Footprints of the ages (`footprintsofages00wash`) | n96–n100 | 365,549 | 2.49 | — |
| LP48 | 1876 | history or reference (P1) | Footprints of the ages, our Method of Government and Centennial Histor… (`bwb_S0-CGR-553`) | n96–n100 | 276,487 | 1.91 | — |
| LP49 | 1876 | constitutional or political handbook (P1) | The Constitution of the United States defined and carefully annotated (`constitutionofun00pasc_0`) | n79–n85 | 345,426 | 2.42 | — |
| LP50 | 1879 | history or reference (P1) | The American cyclopaedia: a popular dictionary of general knowledge. E… (`americancyclopae16ripluoft`) | n177–n178 | 733,452 | 5.67 | — |
| LP51 | 1880 | history or reference (P1) | History of the United States of America; for the use of schools (`historyofuniteds09good`) | n343–n345 | 15,747 | 1.18 | — |
| LP52 | 1880 | constitutional or political handbook (P1) | Our presidential candidates and Political compendium. Also containing … (`ourpresidential00pubgoog`) | n264–n268 | 43,246 | 0.66 | — |
| LP53 | 1881 | history or reference (P1) | Footprints of the ages, and the American citizen's treasury of facts (`footprintsofages00good_0`) | n136–n140 | 401,115 | 2.83 | — |
| LP54 | 1883 | history or reference (P1) | The American cyclopaedia: a popular dictionary of general knowledge (`americancyclopae16unse`) | n177–n178 | 672,507 | 5.17 | — |
| LP55 | 1884 | history or reference (P1) | Gay's standard history of the world's great nations ... from the compl… (`gaysstandardhis00guizgoog`) | n1133–n1136 | 20,924 | 3.91 | — |
| LP56 | 1885 | history or reference (P1) | Footprints of the ages and the American citizen's treasury of facts (`footprintsofages00good`) | n132–n136 | 430,157 | 2.99 | — |
| LP57 | ? | constitutional or political handbook (P1) | A course of lectures on the constitutional jurisprudence of the United… (`courseoflectures00duerrich`) | n343–? | 31,451 | 0.93 | — |
| LP58 | ? | history or reference (P1) | Prose writers of America; a collection of eloquent and interesting ext… (`prosewritersame00unkngoog`) | ? | ? | 1.30 | — |

**Priority 2** (22 editions):

| ID | Year | Class | Title (Internet Archive scan) | Declaration leaves | Words after it (est.) | Text MB | Flags |
|---|---|---|---|---|---|---|---|
| LP59 | 1828 | constitutional or political handbook (P2) | The American's guide: comprising the Declaration of Independence; the … (`americansguidec02statgoog`) | ? | ? | 1.33 | alter or abolish |
| LP60 | 1832 | constitutional or political handbook (P2) | The American's guide: comprising the Declaration of independence; the … (`americansguideco00phil`) | n9–? | 212,115 | 1.36 | alter or abolish |
| LP61 | 1842 | law or official compilation (P2) | Journals of the provincial congress, Provincial convention, Committee … (`journalsofprovin11newy`) | ? | ? | 4.75 | — |
| LP62 | 1845 | law or official compilation (P2) | A codification of the statute law of Georgia : including the English s… (`codificationofst1845stat`) | n57–n59 | 561,364 | 3.69 | — |
| LP63 | 1846 | history or reference (P2) | Voices of the true-hearted .. (`voicesoftruehear00phil`) | n198–n200 | 93,408 | 1.63 | certain inalienable |
| LP64 | 1848 | law or official compilation (P2) | A codification of the statute law of Georgia : including the English s… (`codificationofst00stat`) | n59–n61 | 568,143 | 3.74 | — |
| LP65 | 1851 | history or reference (P2) | The pictorial field-book of the revolution : or, Illustrations by pen … (`pictorialfieldbo02lossuoft`) | n81–n84 | 680,103 | 4.72 | alter or abolish, certain inalienable |
| LP66 | 1852 | law or official compilation (P2) | Indiana revised statutes, 1852, volume 1 (`rev-stat-1852-vol-1`) | n14–n18 | ? | 1.77 | — |
| LP67 | 1852 | law or official compilation (P2) | The revised Statutes of Kentucky: By C. A. Wickliffe, S. Turner, and S… (`10254184bsb`) | ? | ? | 2.16 | alter or abolish |
| LP68 | 1852 | law or official compilation (P2) | The revised statutes of Kentucky (`revisedstatuteso00kent`) | ? | ? | 2.62 | alter or abolish |
| LP69 | 1856 | law or official compilation (P2) | Records of the Colony of Rhode Island and Providence Plantations, in N… (`recordsofcolonyo08rhod`) | n160–n162 | 209,730 | 1.70 | — |
| LP70 | 1859 | history or reference (P2) | The pictoral field-book of the revolution; or, Illustrations, by pen a… (`pictoralfieldbo00lossgoog`) | n80–n83 | 664,615 | 4.61 | alter or abolish, certain inalienable |
| LP71 | 1859 | law or official compilation (P2) | The revised statutes of the state of New York : as altered by subseque… (`revisedstatutes00wolfgoog`) | n55–n57 | 676,015 | 4.42 | — |
| LP72 | 1860 | history or reference (P2) | The pictorial field-book of the revolution ; or, Illustrations, by pen… (`pictorialfieldbo02lossi`) | n79–n82 | 695,704 | 4.81 | alter or abolish, certain inalienable |
| LP73 | 1864 | constitutional or political handbook (P2) | The American's guide: comprising the Declaration of independence : the… (`americansguideco01phil`) | n11–? | 409,700 | 2.60 | alter or abolish, certain inalienable |
| LP74 | 1867 | constitutional or political handbook (P2) | A treatise on government, and constitutional law : being an inquiry in… (`atreatiseongove00tiffgoog`) | n410–n414 | 82,970 | 1.72 | alter or abolish, certain inalienable |
| LP75 | 1869 | constitutional or political handbook (P2) | Republicanism in America: a history of the colonial and republican gov… (`republicanismina01mccl`) | ? | ? | 1.60 | certain inalienable |
| LP76 | 1872 | constitutional or political handbook (P2) | Republicanism in America. A history of the colonial and republican gov… (`republicanismina00mccl`) | n659–n661 | 15,058 | 1.60 | certain inalienable |
| LP77 | 1872 | constitutional or political handbook (P2) | Republicanism in America. A history of the colonial and republican gov… (`republicanismin01mcclgoog`) | n659–n661 | 14,153 | 1.61 | certain inalienable |
| LP78 | 1879 | history or reference (P2) | Republicanism in America: A History of the Colonial and Republican (`bwb_S0-EDA-497`) | n631–n633 | 12,521 | 1.41 | certain inalienable |
| LP79 | 1883 | law or official compilation (P2) | United States duties on imports. 1883. Rev., cor., and supplemented. V… (`unitedstatesduti00heylrich`) | ? | ? | 2.27 | — |
| LP80 | ? | constitutional or political handbook (P2) | Republicanism in America: a history of the colonial and republican gov… (`republicanismina00mclerich`) | n639–n641 | 16,846 | 1.59 | certain inalienable |


## Phase 2 method (as designed in phase 1; run above)

Phase 2 starts only after the manifest is approved. The code is `beale/doi_printings.py`; its `selftest` runs the whole chain on the local Declaration and a local host text (results in `data/derived/doi_printings/selftest.json`).

### Step 0. Close the identification gap with the small reference files

The manifest's first block holds four small documents (5.6 MB in all): Matyas's *Checklist* (744 pages, 358 works), its short-title version and addenda, and the Harvard Declaration Resources Project database (747 editions).

- The *Checklist* lists every one of the 321 pre-1823 works with its contents and collation. It lets us find the candidate books that the Internet Archive full-text search missed because their OCR is poor or they are not on the Archive.
- We do not need Matyas's Appendix 12 to rebuild his 26, because the B2 control (step 3) decides compatibility from the text itself. Matyas's list would only be a cross-check.
- Any *Checklist* book that the step-1 screen marks consistent and that is not in this manifest goes into a short **supplementary manifest** for approval.

### Step 1. Text layers

For each printing in the manifest we fetch:
- the Archive's `_djvu.txt` (ABBYY OCR);
- the page images of its Declaration leaves (exact sizes are listed);
- optionally the `_hocr.html`, which gives word boxes that help detect splits and merges (sizes listed; not required).

Where Evans-TCP has a keyed text of the same pre-1801 edition, the keyed text replaces the OCR. That text comes from M8.7's download, so it costs nothing extra.

### Step 2. Cleaning (`clean_pages`, `words_beale`)

1. **Page furniture.** Running heads, folios, signature marks and catchwords are dropped.
2. **Line-end hyphens.** They are re-joined only when the joined form is a lexicon word. Otherwise the hyphen stays, and the word then counts as two, which is Beale's own convention for *self-evident*.
3. **Long s.** It is normalized. An OCR word-initial *f* that stands for a long s is corrected only where the *s* form is a lexicon word and the *f* form is not. This matters because it changes the initial letter.
4. **Footnotes and marginal notes.** These run in two variants, kept and removed, because we do not know whether Beale counted them.

### Step 3. Control: B2 at Beale's numbering (`b2_control`)

**Reference R.** R is the pamphlet Declaration with Beale's two attested readings: *unalienable* at word 95, and *mean time* as two words at 509–510.

**Slip profile.** Beale's own counting slips form a fixed offset profile relative to R: 0 from word 1, +1 from 246, +11 from 481, +12 from 641 and +13 from 681. These slips belong to his worksheet, so the profile is transplanted unchanged onto every printing.

**Separating OCR damage from text variants.** Each printing's Declaration is aligned word by word to R, using a banded alignment with split and merge moves (`align`).
- **Repaired as OCR damage:**
  - garbled letters inside a word;
  - a word split in two (same letters, a space added);
  - two words run together (same letters, a space lost);
  - furniture tokens.
- **Kept as the printing's own text, because they change Beale's count:**
  - an extra word;
  - a missing word;
  - a different word;
  - any reading at the four named variant points.

**Pass rule.** B2 is decoded with Beale's numbering counted on the printing's own words. The printing passes at **≥ 759/763**.
- Every literal event is checked against the listed page image. Events caused by OCR are corrected, and the control is run again.
- A printing that fails because of a confirmed text variant is outside Beale's class.

**Selftest results (local text):**

| Text | Letters right | Variants found | Verdict |
|---|---|---|---|
| R | 759/763 | none | pass |
| Pamphlet Declaration | 699/763 | *inalienable*, *meantime* | fail |
| R without the *a* of "institute a new government" | 560/763 | the missing *a* | fail |
| R with "alter or abolish" | 549/763 | the missing *to* | fail |
| R inside simulated OCR: 8.3 splits or merges per 1,000 words, 3% garbled words, long s | 759/763 | none | pass |
| R inside simulated OCR: 18.9 per 1,000, 8% garbled words | 747/763 | 35 garbled short words that cannot be told from real variants | fail, flagged for the image check |
| R inside simulated OCR with 0.2% of words dropped | 759/763 | 3 dropped words, listed for the image check | pass |

The first four rows show the control is sharp: a single missing word costs about 200 letters. The variant-point tests come from Matyas's counts: *a new government* in 112 of 321 printings, *or to* reduced to one word in 64, *meantime* as one word in 16.

### Step 4. The search

**H1: the numbering continues.** Beale's count runs on past *honor* (word 1312) into whatever the book prints next. Usually that is the signers, then the Articles of Confederation or the Constitution.
- All of B3 (maximum 975) and 309 of B1 part 2's 314 numbers lie inside the Declaration, where M5 has already closed them.
- **B1 has 11 numbers above 1312**: positions 3, 8, 33, 153, 170, 171, 390, 391, 442, 454 and 495, the largest being 2906. Six of them are in part 1 and five in part 2. H1 reads their letters off each compatible printing (`continuation_stream`, `above_range_decode`).
- Eleven letters cannot carry a significance test. They are reported as a description, and a readable word among them would be a lead for A2–A3, not a find.

**H2: same book, another text** (Trist's practice). The scan covers every start in the volume for B3 and B1 part 2.
- **Sliding quadgram score** (`m6_keysearch.slide_scores`), under both hyphen conventions.
- **Miscount refinement** (`drift_refine.refine_batch`) at **every** start, not just the top 300.
  - With about 30 volumes of 50k–300k words this costs about 4.8 ms × 4–5 million starts per target, roughly 6–7 hours on 2 threads per target. Running both targets in parallel is within the 2-process limit.
  - Refining every start removes the shortlist bottleneck that `results/drift_refine.md` identified as the main loss of power.
- **Thresholds, fixed before scoring:**
  - sliding z ≥ 7.0, the M6 family rule. These volumes hold far fewer starts than the 24 million that rule was set on, so it is conservative;
  - refinement gain ≥ `gain_threshold(target, K = total starts)` at α = 0.01. For K ≈ 4.5 million that is **4.13 for B3 and 4.08 for B1 part 2**, an extrapolation of the drift_refine null tail;
  - an empirical check of both thresholds: the same pipeline on 20 shuffles of each cipher across all volumes. The higher of the empirical and extrapolated values is used.
- **Triage.** Hits go through the acceptance rule in order: A4 tags, then A2 held-out halves, A3 blind readability, A5 a second copy (the duplicate scans listed in the manifest), A6 the date, and A7 the error rate.

### Step 5. OCR word splits and merges (why they matter and how they are handled)

A book cipher indexes words by count. One OCR split adds 1 to every later index and one merge subtracts 1, so a page that is 99% word-accurate can still shift everything after its first boundary error.

**Measured in the selftest.** Ciphers shaped like B3 and B1 part 2 were planted, with Beale's slip rate, in a local host text of about 10,000 words, and only the top 50 starts were refined. The noisy condition has 0.3% splits plus 0.3% merges, about 6 boundary errors per 1,000 words.

| Condition | Found by sliding z ≥ 7 | Found by refinement at the 50-candidate threshold | Found near the true start with a gain at or above the family threshold for every start in about 30 volumes (B3 4.13, B1 part 2 4.08) |
|---|---|---|---|
| Clean text | 3/12 | 11/12 | B3 5/6, B1 part 2 4/6 |
| Noisy text | 1/12 | 8/12 | B3 4/6, **B1 part 2 1/6** |

**Where the loss happens.** Refinement started exactly at the true start of a noisy key gave gains of 3.7–10.9, and 7 of 8 were at least 6.5. The best start elsewhere gave 1.5–2.5. Blocks of 5 numbers instead of 10 changed nothing.

So the loss comes from two things:
- **the shortlist:** the noisy key's plain sliding score drops out of the top starts;
- **the margin over a family threshold set for millions of starts:** that margin is thin for B1 part 2's 314 numbers.

Refinement itself absorbs most of the shifts. All of these figures come from a dozen trials, and phase 2 replaces them with power curves for each volume.

**Phase 2 handling:**
1. **Measure, per volume.** `b2_control` reports OCR splits plus merges per 1,000 words on the printing's own Declaration, where the true text is known. That rate stands for the rest of the volume, which uses the same type and the same OCR engine.
2. **Repair with a lexicon.** A token missing from the lexicon that divides into two lexicon words is split. Adjacent fragments whose join is a lexicon word are joined. The residual rate is measured again on the Declaration.
3. **Use the word boxes.** The hOCR boxes (optional files) give inter-word gaps. A "space" much narrower than its line's median gap marks a probable split.
4. **Use a second witness.** Where a second scan of the same edition is listed, the two OCR streams are aligned. Boundary disagreements are settled by the lexicon, or by the page image for pages a candidate key touches.
5. **Refine every start** (step 4), so the shortlist loss above does not apply.
6. **Report power per volume.** Planted keys go into each volume's own text, with splits and merges at 0, 1× and 2× its measured residual rate, and are found or missed at the family threshold. A null closes a volume only where power is ≥ 80% (acceptance rule C). Otherwise it is reported as "too weak to decide".
7. If M8.8's indel-tolerant matcher is calibrated by then, it is run as a second detector on any volume whose residual rate stays above about 2 per 1,000 words.

### Outputs

- `results/doi_printings.{md,json}`: for each printing:
  - control letters right, literal events and named variants;
  - the OCR split/merge rate before and after repair;
  - the H1 letters;
  - the H2 best sliding z and best gain;
  - power at the measured noise;
  - the verdict under the acceptance rule.
- `data/derived/doi_printings/`: the cleaned texts and word-initial streams. Raw downloads go to `data/raw/doi_printings/`.

## Code: `beale/doi_printings.py`

| Command | What it does |
|---|---|
| `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_printings selftest [--quick]` | Runs the whole chain on the local Declaration in about 45 s; writes `data/derived/doi_printings/selftest.json` |
| `.venv/bin/python -m beale.doi_printings manifest` | Gives manifest totals by tier and lists the flagged rows |
| `… control PATH` and `… scan PATH` | Phase 2 entry points for one `_djvu.txt` |

**Main pieces:**
- `reference()`: R and Beale's numbering of it.
- `slip_profile()`: Beale's offsets, `[(1, 0), (246, 1), (481, 11), (641, 12), (681, 13)]`.
- `align()`: banded word alignment with OCR split and merge moves.
- `corrected_doi()`: separates OCR damage from text variants.
- `b2_control()`: the control.
- `continuation_stream()` and `above_range_decode()`: H1.
- `scan_stream()`: H2. It uses `m6_keysearch.slide_scores` and `drift_refine.refine_batch`, with `top_k=None` meaning every start.
- `simulate_ocr()`, `planted_control()` and `true_start_check()`: power.
- `clean_pages()` and `load_djvu_pages()`: the loaders.

No existing module was changed.

**Scratch work.** The screen scripts and the raw search snippets were working files. The parts needed again in phase 2 are summarized in `results/doi_printings.json`:
- every item's classification;
- every printing, with its copies;
- the queries;
- the selftest output.

## Gaps and open questions

1. **Matyas's own list of 26 is not public.** It is in BTS I, Appendix 12 (2011, in copyright).
   - The screen above rebuilds the class independently, and phase 2's B2 control decides it from the full text. Matyas's list would be a cross-check, not a dependency.
   - With a copy of BTS I, the 26 titles could be compared directly.
2. **Coverage of the screen.** Printings that are not on the Internet Archive, or whose Declaration OCR is too garbled for phrase search, are missed. Four routes to close this:
   - **Matyas's *Checklist*** (manifest P00a). We would cross-match its 321 pre-1823 entries.
   - **HathiTrust full view and Google Books.** Both are possible sources for books missing from the Archive. HathiTrust's full-text search and the Evans-TCP search both put up a bot challenge, so they were not used.
   - **Evans-TCP.** Pre-1801 printings with a keyed text are found by a plain grep of M8.7's download once that is approved, at no extra download cost.
   - **The Library of Congress.** Its digitized books (gdcmassbookdig) were not searched in this phase.
3. **Dates.** The Internet Archive's date field is unreliable, so every imprint year in the manifest is checked against its title page in phase 2. Printings after 1825 are out of scope by the brief. Matyas notes the *a new government* reading continued in later printings. The anachronism evidence points to the 1880s, so a post-1825 extension would be the natural follow-on.
4. **OCR word boundaries.** These limit power, most of all for B1 part 2 (step 5). A null on a volume whose residual split/merge rate stays high is reported as "too weak to decide", not as a closure.
5. **Footnotes.** Beale may not have counted them. History books interleave footnotes with the main text, so both variants are run.
6. **A file-save dialog was triggered once.** Opening the Harvard database link in the in-app browser triggered a file-save dialog for its PDF (manifest P00d). Nothing was saved by this workstream. If the dialog was accepted, the PDF sits in the browser's download folder and not in the project.

## Sources read (all read-only, at least 1.1 s apart, generic User-Agent)

- Matyas, [bealetreasurestory.com id26](http://www.bealetreasurestory.com/id26.html) (how B2 was decoded; the 321 / 26 figures; variant counts), [id28](http://www.bealetreasurestory.com/id28.html) (key book; Appendix 12), [id11](http://www.bealetreasurestory.com/id11.html), [id27](http://www.bealetreasurestory.com/id27.html). The site's TLS certificate is wrong, so it was read over HTTP.
- [usdeclarationofindependence.com](http://www.usdeclarationofindependence.com/): the Checklist, Short Title Checklist and Addenda, and the [Terms of Use](http://www.usdeclarationofindependence.com/id6.html).
- Pelling, [More notes on the Beale ciphers](https://ciphermysteries.com/2018/12/16/more-notes-on-the-beale-ciphers) (2018).
- [Harvard Declaration Resources Project database page](https://declaration.fas.harvard.edu/database).
- Internet Archive: the full-text search API (`services/search/beta/page_production`, `service_backend=fts`), `advancedsearch.php`, `metadata/<id>`, search-inside (`fulltext/inside.php`), and HEAD requests on `download/<id>/page/n<leaf>.jpg`.

