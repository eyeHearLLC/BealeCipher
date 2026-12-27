Status: done (2026-12-04). H003 closed for every printing that could be reached (canonical B1 and B3 unchanged). H205 too weak to decide (only one suspect text exists: a play by Sherman). H206 done: the anachronism case still holds, but it now rests on different words. H212 partly done: Wassmer was read; the other papers are paywalled or not online. H214 done: the story's central claims do not fit the dated record.

# M8.18 Provenance and authorship (H003, H205, H206, H212, H214)

**Code:**
- `beale/m818_fetch.py`: a polite fetcher. It logs every downloaded file in `data/raw/m818/fetched.tsv`: 136 files, 247,106,566 bytes, with sha256.
- `beale/m818_h003.py`: OCR, alignment and collation.
- `beale/m818_h205.py`: suspect stylometry.
- `beale/m818_h206.py`: dictionaries and Internet Archive full-text search.

**Derived data:** `data/derived/m818/`. Machine-readable summary: `results/provenance_m818.json`.

**Approval.** The downloads were approved on 2026-12-04. Only public-domain or freely posted files were fetched, one at a time, at least 1.5 s apart, with a generic User-Agent. Nothing that needed a sign-in or a challenge page was fetched.

## Bottom line

- **H003, independent printings.** The printings reachable outside the 2011 scan's lineage come from one source:
  - Hart's 1964 typescript;
  - three magazine and newspaper printings of 1970–1981 that descend from it.

  The descendants copy Hart's own departures from the 1885 print:
  - B1: 4 of the typescript's 5 clear departures (320, 68, 36, 858);
  - B3: 5 of its 8 (151, 11, 135, 29, 73).

  Hart's annotator collated against "the 1885 edition". At every place it marks, the 1885 reading equals our canonical value. **No disagreement with canonical B1 or B3 survives the lineage analysis**, except one position:
  - **B1[416]** reads 39 in the 2011 scan lineage and 36 in the Hart lineage. The annotator did not mark it.

  **The B2 renumbering that Grambihler blamed on Innis (807 → 818) is already in Hart's typescript.** Its annotator counted "143 … different in 1885 edition". The 1970 printings carry it too, three years before Innis. Innis (1973), *The Cryptogram* (1954) and Viemeister could not be read (see the list at the end).
- **H205, suspects.** No writing of any length by Ward or Hutter was found. The one usable suspect text is John W. Sherman's four-act play *New Market* (1893), about 9,800 words of dialogue.
  - Sherman does not resemble the narrator or the letters: GI 0.02, never ranked first in 100 draws.
  - The control, measured on the same genre gap (dialogue against narrative), shows that the method cannot separate same-author from different-author pairs here (AUC 0.58–0.59).
  - **Status: too weak to decide.**
  - The 1903 Buford genealogy does confirm the family network linking Ward, Sherman, the Oteys and Paschal Buford.
- **H206, late words in dated dictionaries.** The case is strengthened for *stampeding*, *objective point* and *improvised* (in the sense the letters use). It is confirmed but softer for *reliable*, and weakened for *grizzlies* and *financially*.
  - **Stampeding.** Murray's *New English Dictionary* (the first OED) dates the noun to before 1834 (*stampedo*) and the transitive verb to 1847–48. Its earliest *stampeding* is 1884.
  - **Objective point.** The first OED's earliest use in the "point aimed at" sense is 1863, where it is called a slang phrase.
  - **Improvised.** The sense "provided on the spur of the moment" first appears in the 1850s.
  - **Reliable.** It was "in current use only from about 1850", and Worcester (1860) calls it "very modern".
  - **Grizzly.** The noun meaning the bear is in Pike (1810).
  - **Financially.** It is in Burke (1795) and in an example sentence in Webster (1828).
  - **Full-text search.** No genuine use of any *stampede* form before 1823 was found in the Internet Archive's full text; every early-dated hit was misdated or an OCR error.
  - **Nickell's dates.** His figures (via Kruh) of 1837 for *improvised* and "1883" for *stampeding* match the first OED's earliest citations (1837 Carlyle; 1884).
- **H212, unread sources.** Wassmer (2024) was read from the Internet Archive's Wayback Machine copy.
  - It argues by numerical coincidence, with no null, and changes no conclusion.
  - It does flag that the pamphlet's Declaration reads *"that when any form of government"*. Wassmer found that wording in none of 200 printings, and it is a lead for M8.6.
  - Mateer, King, Campanelli and Hammer (1979) are closed-access, and only their abstracts were read. McCoy's analysis is not online.
- **H214, the story against dated sources.** The route, the party size and the buffalo fit. The core of the story does not fit, for three reasons:
  - **Thirty Americans wintering openly at Santa Fe in 1817–18 and supplied from there for 18 months.** In June 1817 Spain arrested the Chouteau–De Mun party of 26 on the upper Arkansas, seized $30,380 of goods and court-martialled them at Santa Fe. The McKnight party sat in Chihuahua jails from 1812 to 1821.
  - **A gold and silver mine 250–300 miles north of Santa Fe.** No gold was mined in that region before the 1850s, New Mexico's first gold placer dates from 1828, and Long's expedition passed the Pike's Peak country in 1820 without meeting anyone.
  - **Spanish-held, disputed territory.** The letters never mention Spanish authority.

  The location matches the 1858–59 Pike's Peak gold region, which an author of the 1880s would know. A pre-1822 rumor (Pursley's gold, in Pike 1810) means the claim is not strictly impossible.

---

## H003: the cipher text against printings independent of the 2011 scan

**Background.** The 2011 cryptoclub scan is the parent of the Commons and Wikisource copies and of most web copies. It was made from Viemeister's 1997 book (`research_notes/…/history_authorship_hoax.md` §4), so Viemeister is not an independent witness. Hart's typescript (NSA doc656779) is, and M1 had already transcribed its B1 and B3 blind. The NSA release contains three further printings of the ciphers, none used before.

**Method** (`beale/m818_h003.py`):
1. Extract each page's native scan from the NSA PDF.
2. Run three tesseract passes: raw, ×1.5 with a median filter, and page-segmentation mode 4.
3. Align each pass to canonical `data/ciphers.json` (Needleman–Wunsch).
4. Treat a position as agreeing if any pass reads the canonical value there.
5. Crop every other position into contact sheets (`data/derived/m818/h003/sheet_*.png`) and read it by eye.

The readings are in `data/derived/m818/h003_readings.json` and the summary in `h003_collation.json`.
- "Ambiguous" marks a degraded glyph that cannot separate the canonical digit from a look-alike (0/8, 3/8, 5/6). These are counted as consistent.
- I also probed each printing at every position where Hart's typescript departs from the 1885 print.

| Witness | Date | Source | Ciphers | Result against canonical |
|---|---|---|---|---|
| Hart typescript (from M1) | 1964 (Hart's text dates to 1952) | NSA [doc656779](https://www.nsa.gov/news-features/declassified-documents/beale-papers/assets/files/doc656779.pdf) pp. 33–39 | B1, B2, B3 | **B1:** 6 differences: 320, 68, 454, 36 and 858, plus 582, a 5/6 typeface ambiguity. **B3:** 8 differences, plus a dropped 12-number line. **B2:** renumbered (below). The annotator's corrections "from 1885 edition" all equal canonical: B1 324, 64, 868; B3 154, 1, 134, 28, 6x. |
| A. Masters, *Saga* | March 1970 | NSA [doc656743](https://www.nsa.gov/news-features/declassified-documents/beale-papers/assets/files/doc656743.pdf) pp. 4–6 | B1, B2, B3 | **B1:** 320, 68, 36 and 858 (Hart's). 682 and 464 as canonical. "49602*" with a footnote, "or 49 602—number is uncertain". 5 glyphs ambiguous. **B3:** 151, 11, 135, 29 and 73 (Hart's). 264, 86 and 18 as canonical. It prints the line the NSA typescript copy drops, with **118** for canonical 119 at [565]; that is the one reading of its own. **B2:** 4th number 818. |
| H. Burchard, *Washington Post* "Weekend" | 7 Sep 1979 | NSA doc656758 p. 2 ([media.defense.gov](https://media.defense.gov/2021/Jul/15/2002763562/-1/-1/0/DOC656758.PDF)) | B1 (complete) | 320, 68, 858 and a blurred 36 at the Hart positions. Low resolution, so not collated number by number. Prints 49, 602 separately. |
| R. Daniloff, *Smithsonian* | April 1981 | NSA doc656765 p. 1 ([NSA Beale Papers](https://www.nsa.gov/News-Features/Declassified-Documents/Beale-Papers/)) | B1 (complete, 520) | Identical to canonical except **320, 68, 36 and 858**, all Hart's. All 32 OCR flags were read: 28 were OCR errors on old-style 3 and 8. |
| C. Nelson, BCSC report | 7 Mar 1970 | [doc656725](https://media.defense.gov/2021/Jul/15/2002763568/-1/-1/0/DOC656725.PDF) p. 21 | B2 fragment | Hart's renumbered B2: 818, 822, 994. |

**Every disagreement, with its source**

B1 (0-based index):
- **[117]** 682. Hart typed 582 or 682 (5/6 typeface ambiguity); Saga and Smithsonian read 682.
- **[259]** 324. Hart, Saga, WaPo and Smithsonian read 320; Hart's annotator gives 324 "from 1885".
- **[262]** 64. The same four read 68; the annotator gives 64.
- **[309]** 464. Hart typed 454; Saga, WaPo and Smithsonian read 464.
- **[317–318]** 49, 602. Saga alone prints "49602*", footnoted as uncertain.
- **[416]** 39. Hart, Saga, Smithsonian and WaPo (blurred) read 36. **The annotator did not mark it.**
- **[461]** 868. The four read 858; the annotator gives 868.

B3:
- **[91]** 154. Hart and Saga read 151; the annotator gives 154.
- **[231]** 264. The NSA typescript reads 254; Saga reads 264.
- **[365]** 86. The NSA typescript reads 56; Saga reads 86.
- **[400]** 1. Hart and Saga read 11; the annotator gives 1.
- **[528]** 134. Hart and Saga read 135; the annotator gives 134.
- **[553]** 28. Hart and Saga read 29; the annotator gives 28.
- **[565]** 119. Saga alone reads 118.
- **[565–576]** This line is missing from the NSA typescript only.
- **[580]** 63. Hart, Saga, FSU and holarchic read 73; the annotator gives "6x".
- **[596]** 18. The NSA typescript reads 13; Saga reads 18.

**Reading the pattern**

**The 1970s–80s printings are copies of Hart's text, not independent witnesses.** They share 4 of the 5 clear departures from the 1885 print in Hart's B1 and 5 of the 8 in his B3. *Saga* even carries the line that the NSA's copy of the typescript drops, so its source was another copy of Hart's text.

**Every place where Hart's annotator checked "the 1885 edition" agrees with canonical:** 3 B1 and 5 B3 corrections. That is the only check on the 1885 print that does not pass through Viemeister's book.

**One open point: B1[416].**
- The scan lineage reads 39; the Hart lineage reads 36.
- The annotator wrote "Three differences" for B1 and marked exactly three, none of them [416]. Either the annotator's 1885 copy also read 36, or the annotator missed it.
- In the 500-px scan the glyph looks like 39 (checked again this session: `data/derived/m818/h003/scan_p21_b1_416_x4.png`). Old-style 6 and 9 are mirror forms, though.
- The difference matters little. In Beale's numbering, word 36 is *and* (a) and word 39 is *to* (t) (`data/derived/doi_beale.json`). [416] lies in B1 part 2, which has no DoI letter structure, so no result changes.
- It stays open until a better image of an 1885 original exists.

**The Innis renumbering lead.** Hart's typed B2 carries the corrections with the 1885 values written above them, and the annotator's note reads "143 are different in 1885 edition". Examples on p. 34:
- **807 → 818.** Four times on that page; also 607 → 616 twice.
- **811 → 822**, and **1005 → 994**. Word 994 is *sexes* in a count of the standard text, a word that contains an x. Nelson (1972) also renumbered from 994, *sexes*.
- **196 → 195, 160 → 159, 211 → 210.** These sit in the range where Beale's numbering runs one word ahead of a count of the standard text, because of the word Wikipedia says was "added after 154". Numbers below 155 are left unchanged.
- **486 → 496, 511 → 520, 540 → 549.** These lie past Beale's doubled (480) marker.

Grambihler (2002) described this as Innis's renumbering. **It predates Innis (1973) by at least nine years** (Hart 1964; *Saga* and Nelson 1970). Mateer's note that reprints "corrected" the ciphers therefore applies to the whole Hart lineage.

**A search for early newspaper printings found nothing.**
- **Coverage:** Chronicling America for 1885–1963, searched for *beale treasure buford* and for the phrases *"beale papers"*, *"beale treasure"* and *"beale cipher"*.
- **Result:** 0 relevant pages. The only phrase hits were OCR coincidences (Portland 1886, Savannah 1888, Alexandria 1893).
- **Not covered:** the Lynchburg *Virginian* of 1884–87 is not on Chronicling America ([LoC record sn84024648](https://www.loc.gov/item/sn84024648/)).

**Effect on the ledger (H003).** Proposed → **closed for the reachable printings: canonical B1 and B3 unchanged.**
- One position, B1[416] (39 against 36), is unresolved between lineages.
- The Hart-lineage B2 is a renumbered text and must not be used as a witness.
- Still unread: *The Cryptogram* (Dec 1954, Yardley's copy), Innis (1973), and an original 1885 print.

## H205: named suspects by stylometry

**What exists.**

| Suspect | What was found (public domain) | Usable? |
|---|---|---|
| James B. Ward (1822–1907) | No letters or articles under his name in IA, Chronicling America or HathiTrust records. Only the copyright notice, and genealogy entries ([Buford genealogy 1903](https://archive.org/details/genealogyofbufor00bufo)) | no |
| Ferdinand C. Hutter (d. 1885) | One official letter signed as Assistant Quartermaster in the *Official Records* ([IA](https://archive.org/details/warofrebellionco0005unit_i9i6)), a few lines | no (far too short) |
| John W. Sherman (Lynchburg) | ***New Market; or, The Boy Heroes of 1864. A Drama in Four Acts*** (Staunton: Caldwell & Holt, 1893), first performed in Lynchburg on 23 Feb 1893 ([IA newmarketorboyhe00sher](https://archive.org/details/newmarketorboyhe00sher), LoC copy). After removing stage directions, speaker labels and 23 dialect speeches, it gives **9,839 tokens of dialogue**. His other plays, named in copyright lists (*The Times That Tried Men's Souls*, 1892; *Phantasma*, 1904), were not found online | yes, but it is drama |

**Method** (`beale/m818_h205.py`; seed 20261205): the M8 stylometry pipeline (`beale/stylometry.py`) unchanged.
- **Pool:** the 54-author pool and its z-scores.
- **Features:** the 100 most frequent function words, pronouns excluded.
- **Measures:** cosine Delta, and General Impostors (100 iterations, 20 impostors, half the features).
- **Real comparisons:** 100 draws each. The known text is a random 3,960-token block of Sherman. The questioned text is the letters (2,702) or the narrator (3,960).
- **Calibration on the same genre gap:** 150 trials per condition, using the 21 pool authors whose fiction yields at least 4,160 tokens of quoted dialogue. The questioned text is narrative with quotations removed; the known text is quoted dialogue by the same author (from another work where possible) or by a different author.
- **Decision rule, fixed before scoring:**
  - **too weak** if the calibration AUC is below 0.7;
  - **supported** only if GI is above the different-author 95th percentile *and* Sherman ranks first in more than half the draws;
  - **not supported** otherwise.

**Results** (`data/derived/m818/h205_stylometry.json`):

| Questioned text against Sherman's dialogue | GI (function words) | Sherman ranked 1st (cosine Δ) | Sherman's median rank (of 53) | mean cosine Δ |
|---|---:|---:|---:|---:|
| letters (2,702 tokens) | **0.020** | **0 / 100** | 17 | 0.93 |
| narrator (3,960 tokens) | **0.023** | **0 / 100** | 15 | 0.88 |

| Calibration (dialogue known, narrative questioned) | GI mean | ranked 1st | median rank | GI AUC, same vs different | 95th percentile of different-author GI |
|---|---:|---:|---:|---:|---:|
| letters-sized questioned text: same author | 0.046 | 3% | 29 | 0.58 | 0.11 |
| letters-sized questioned text: different author | 0.019 | 1% | 41 | | |
| narrator-sized questioned text: same author | 0.040 | 2% | 32 | 0.59 | 0.09 |
| narrator-sized questioned text: different author | 0.016 | 1% | 41 | | |

Decision under the pre-set rule: **too weak to decide** for both questioned texts (AUC < 0.7).

**Reading.**
- Sherman never ranks first, and his GI is at the level of different-author pairs.
- But the method cannot separate same-author from different-author pairs across a dialogue-to-narrative gap at these sizes: AUC 0.58–0.59, and same-author pairs rank first only 2–3% of the time.
- So the absence of a match proves nothing. **Status: too weak to decide.**

**A secondary, descriptive check** (not part of the rule) points slightly the other way.
- Sherman's median rank and his cosine Delta are better than most cross-genre pairs:

| Statistic | Same-author pairs at least this close | Different-author pairs at least this close |
|---|---:|---:|
| Median rank, letters (rank 17) | 25% | 19% |
| Median rank, narrator (rank 15) | 23% | 11% |
| Cosine Δ, narrator | 19% | 7% |

- These statistics separate same from different authors only weakly (AUC 0.61–0.64). The implied likelihood ratios are about 1.3–2.5. That is noise at this level, and could equally come from Sherman's formal, declamatory stage dialogue or from his being a Virginian writing in the 1890s.

As the original stylometry report found, the test can recognize only the narrator himself, through the letters. It cannot name him.

**Provenance facts confirmed from dated sources** (an earlier note had them only from an unverified forum post). The source is M. B. Buford, *A Genealogy of the Buford Family in America* (San Francisco, 1903; [IA](https://archive.org/details/genealogyofbufor00bufo)):
- Elizabeth Buford, daughter of Henry Buford of Bedford County and sister of Paschal Buford, married John Hopkins Otey in 1790.
- Their daughter Harriet P. Otey married William N. Sherman in 1817.
  - Their grandson John William Sherman, son of Henry H. Sherman, lived in Lynchburg.
  - He was therefore Paschal Buford's great-grandnephew.
- Their son John Buford Otey's daughter Harriet married **James B. Ward in 1842**.
  - Ward's wife was thus Sherman's father's first cousin.
  - Ward's children included Annie *Morris* Ward and Adeline V. Ward. Adeline married Thomas E. **McVeigh** in 1869, and a "Mrs. McVeigh" is the owner of an original pamphlet named in Viemeister's book (forum report, unverified).
- The Library of Congress record of the Lynchburg *Tri-Weekly Virginian* lists the publisher as "Jno. W. Sherman & Bro., 1885–" ([LoC](https://www.loc.gov/item/sn84024648/)). The pamphlet was printed by the "Virginian Book and Job Print, 1885". Whether Sherman owned the job print by April 1885 is not established.

**Effect on the ledger (H205).** Proposed → **too weak to decide** for Sherman (one text, wrong genre, calibration AUC < 0.7). **Untestable** for Ward and Hutter (no texts). The family network is now documented from a dated source.

## H206: re-dating the late words with dated historical dictionaries

**Sources.** All are Internet Archive scans, read through their OCR text layers (`data/raw/m818/dict/`; contexts in `data/derived/m818/h206/contexts.json`):
- Pickering (1816) ([IA](https://archive.org/details/vocabularyorcoll00pick));
- Webster 1828 ([v1](https://archive.org/details/americandictiona01websrich), [v2](https://archive.org/details/americandictiona02websrich)), 1847 ([1848 printing](https://archive.org/details/websteramericand00webs)) and 1864 ([1865 printing](https://archive.org/details/americandictiona00websuoft));
- Worcester 1846 ([IA](https://archive.org/details/cu31924027443336)) and 1860 ([IA](https://archive.org/details/cu31924027443393));
- Bartlett 1848 ([IA](https://archive.org/details/dictionaryofamer00bart)), 1859 ([IA](https://archive.org/details/dictionaryofamer00bartiala)) and 1877 ([4th ed., IA](https://archive.org/details/dictionaryofamer00bart_1));
- Schele de Vere 1872 ([IA](https://archive.org/details/americanismsengl00scheuoft));
- Farmer 1889 ([IA](https://archive.org/details/americanismsoldn00farmuoft));
- Thornton 1912 ([v1](https://archive.org/details/b3136066x_0001), [v2](https://archive.org/details/b3136066x_0002));
- Murray's *New English Dictionary* (NED, the first edition of the OED) vols. 4, 5.2, 7, 8.1 and 9.1 (1901–1919; [v4](https://archive.org/details/newenglishdictio04murruoft), [v5.2](https://archive.org/details/newenglishdicpt205murruoft), [v7](https://archive.org/details/newenglishdic07murruoft), [v8.1](https://archive.org/details/newenglishdicpt108murruoft), [v9.1](https://archive.org/details/newenglishdicpt109murruoft)).

The *Century Dictionary* (1889–91; e.g. [IA vol. 7](https://archive.org/details/centurydictiona07whit)) was located but **not read**. Its quotations are mostly undated literary citations, so the NED, with dated citations from the same decades, was used to fix first attestations.

**Full-text first-attestation search.** I queried the Internet Archive full-text index with a year filter, for 2,013 hits in all:
- *stampede* (cataloged ≤ 1830), *stampedo* (≤ 1835), *stampeding* (≤ 1840), *stampeded* (≤ 1830);
- *grizzlies* (≤ 1830);
- *improvised*, *reliable*, *financially* (≤ 1822–30);
- *objective point* (≤ 1850).

Every hit's title and snippet was screened, and candidates were checked against item metadata and page text.

HathiTrust's full-text search returned HTTP 403 (a bot check) and was not used.

| Word as used in the letters | Ngram first persistent use (anachronism.md) | Dated dictionaries | IA full text, pre-1823 | Verdict |
|---|---|---|---|---|
| ***stampeding*** ("securing many and stampeding the rest": transitive verb) | 1856 | Absent from Webster 1828 and 1847 and from Worcester 1846. **Bartlett 1848:** noun only, cited from Kendall (1844). **NED:** noun "a. 1834" (*stampedo*, U.S. Executive Documents), 1835 Irving; transitive verb 1847 Ruxton and 1848 *Blackwood's*; *stampeding* (participle) 1884 Stanwood, 1885. **Thornton:** noun 1846, verb 1860 | **0 confirmed.** Every hit cataloged ≤ 1830 was misdated: Indian Affairs reports cataloged "1824/1826" describe Idaho Territory, and congressional serials are cataloged "1817". Or it was OCR noise: *Republican Star* 1817 is garbled advertising text, and *The Microscope* 1820 is "stamped". Or it was non-English *stampede* ("stamped"). Earliest genuine: Irving 1835 (*stampedo*) | **late; strengthened** (any form ≥ c. 1834; the transitive verb ≥ 1847) |
| ***objective point*** ("our objective point being Santa Fé") | 1849 (phrase) | NED, sense "point aimed at": **1863 *Spectator* ("as the slang phrase goes")**, 1864. Webster 1828 has only the philosophical and grammatical senses of *objective* | All early-dated hits are Civil War texts misdated, except the *Monthly Magazine* (London) of 1832–34, a military use (unchecked) | **late; strengthened** |
| ***improvised*** ("tools and appliances as they had improvised") | 1824 | Not in Webster 1828 or 1847 (only *improvisation* and *improvisate*). **NED:** verb sense 1, "compose verse extempore", 1826; **sense 2, "provide on the spur of the moment", a1854, 1859**; *improvised* adjective 1837 Carlyle. **Webster 1864** first adds "hence, to do any thing offhand" | not reviewed in detail; hits cataloged ≤ 1830 mostly misdated | **late in this sense; strengthened.** Ngram dated the word form, not the sense |
| ***reliable*** | 1843 | Absent from Webster 1828 and 1847 and from Worcester 1846. **NED:** "in current use only from about 1850"; earlier 1569, 1624, 1792, 1800 Coleridge, 1830 Irving. **Worcester 1860:** "a very modern word". **Bartlett 1877:** "of recent introduction" | 4,508 hits ≤ 1822, overwhelmingly misdated; not reviewed | **late-typical but possible in 1822** (rare). Supported, not strengthened |
| ***grizzlies*** (noun) | 1853 | **NED, noun "the grizzly bear": 1808 Pike** ("the gresley", printed 1810), 1859. Webster 1828 has the adjective only; 1847 adds *grizzly bear*; Farmer 1889 has *grizzly* "short for grizzly-bear". The plural is in Thornton from 1854 | 54 hits ≤ 1830; none verifiably pre-1823. All are misdated (*Edinburgh Review* vol. 179, the serial set, etc.) or series volumes cataloged under the series' first year | **weakened.** The noun existed by 1810; the plural was rare before the 1850s |
| ***financially*** | 1830 | **NED: 1795 Burke**, then 1864. **Webster 1828** uses it in an example under FINANCIAL ("financially effective exports", from Walsh) | not reviewed | **not anachronistic** (rare) |

**What this means for the anachronism result** (`results/anachronism.md`).
- The calibrated Ngram score counted 5 late word types: *stampeding*, *grizzlies*, *reliable*, *financially* and *improvised*.
- The dictionaries remove *financially*, and reduce *grizzlies* to "rare".
- They keep *stampeding* (at least 12 years late as a noun, 25 as a transitive verb) and *reliable* (rare in 1822).
- They add strength where the Ngram method was blind: *improvised* is late **in sense** (1850s), and *objective point* is a Civil War-era phrase (1863).
- **Net:** three items are strongly late (*stampeding*, *improvised* in its sense, *objective point*) and one is moderately late (*reliable*). That is still more than any genuine 1816–31 passage showed (median 0, at most 3 *rare* types), but it is a different set of words. The anachronism verdict stands. Its "strongest" list should read *stampeding*, *objective point*, *improvised* (sense) and *reliable*, and *grizzlies* should be dropped from it.
- The Ngram calibration itself was not re-run. Its type-level score cannot see senses or phrases, so it remains the right summary of form-level evidence.

**Where Nickell's dates came from** (an open question in `history_authorship_hoax.md` §1).
- Kruh's summary gives 1837 for *improvised*: that is exactly NED's first citation of the adjective (Carlyle 1837).
- It gives "1883" for *stampeding*: NED's earliest *stampeding* is 1884 (Stanwood).
- Nickell evidently used the OED. "1883" is probably a slip for 1884, or a different OED citation; it is not a misprint for an early date.

**Public snippets of Mathews (1951) and the DAE (1938–44).**
- Both are lending-only on the Internet Archive. Search-inside returned HTTP 403, and the full-text index returns one short snippet per item, too little to read a dated entry.
- They were not used. The NED already gives dated citations for every word.

**Effect on the ledger (H206).** Proposed → **done.** The dictionaries confirm the letters' late vocabulary (*stampeding*, *objective point*, *improvised* in its sense, *reliable*) and weaken *grizzlies* and *financially*. Recommend updating `anachronism.md`'s list of strongest words accordingly.

## H212: legal copies of the unread sources

| Source | Access found | What it says | Changes a conclusion? |
|---|---|---|---|
| **Wassmer 2024**, IACR ePrint 2024/695 | The ePrint server serves a bot-check challenge (not bypassed). **The Wayback Machine's copy of the open-access PDF** (snapshot of 7 Sep 2026: [web.archive.org](http://web.archive.org/web/20260907231724/https://eprint.iacr.org/2024/695.pdf); saved `data/raw/m818/h212/wassmer2024_eprint695.pdf`) | B1 and B3 are "numbers with no messages", part of a "game" by J. B. Ward. The evidence is sums of cipher locations and word positions that equal other words' positions (e.g. 1005 = 1816 − 811), the line counts 102 = 102, and so on. There is no null model and no count of how many sums were tried. He also argues the DoI was "intentionally miscounted" (12 uncounted words: 1312 against 1324) | **No.** The coincidence method fails acceptance rule A1/B1: there is no family-wise threshold. The DoI irregularities he lists are the ones B2 itself confirms (`M1_report.md` §3). Whether they were deliberate is not testable. **One useful observation:** the pamphlet's DoI reads *"that when any form of government"* (word 129) where the Declaration has "whenever". I confirmed this in our transcription (`data/sources/wikisource.json`, `doi_tokens`). He found it in none of more than 200 DoI printings of 1776–1884. That is a dated textual marker for **M8.6** (which printing did the pamphlet copy?) |
| **Mateer 2013**, *Cryptologia* 37(3) | Closed access (OpenAlex: `is_oa: false`). No author copy or preprint found. **Abstract only** ([OpenAlex](https://api.openalex.org/works/doi:10.1080/01611194.2013.798517)) | Solving B2 from the original DoI was much harder than the pamphlet implies; "likely a hoax" | No. The "self-evident counted as one word" report remains unresolved. **New context:** Mateer's warning that reprints "corrected" the ciphers fits H003's finding that the whole Hart lineage (1964 onward) carries a renumbered B2 |
| **King 1993**, *Cryptologia* 17(3) | Closed access. Abstract only ([OpenAlex](https://api.openalex.org/works/doi:10.1080/0161-119391867971)). King says in a 1991 sci.crypt post that he wrote a master's thesis on the Beale and Zodiac ciphers ([sci.crypt](https://groups.google.com/g/sci.crypt/c/W79LzIonY58)); the thesis was not found online | He found "greater statistical anomalies in B1" than Gillogly, using the 1885 versions | Unknown. It may anticipate the B1 two-part result, so priority cannot be checked |
| **Hammer 1979**, "How did TJB encode B2?", *Cryptologia* 3(1) | Closed access; no abstract | (Gillogly's report of it: 23 encoding errors) | No (M1 already explains most as numbering) |
| **Campanelli 2022/23**, *Cryptologia* 47(5) | Closed access; no arXiv version. Abstract only ([OpenAlex](https://api.openalex.org/works/doi:10.1080/01611194.2022.2116614)) | B2's first digits follow an ε-Benford law with ε ≈ 0.15; B1 and B3 depart from it significantly | No. It is consistent with the project's view that digit statistics separate B2 from B1 and B3 but cannot tell fabrication from a different key (`M2_report.md`) |
| **M. W. McCoy**, "Analysis of the words used by T. J. Beale" (BCA Research Library item 207) | Not online (web search, IA, NSA set) | – | – |

**Effect on the ledger (H212).** Proposed → **partly done.** One of six sources was read; no conclusion changes. The rest remain behind paywalls, or are unpublished.

## H214: the letters' story against dated sources

**Dated sources used:**
- Pike's account (1810; Coues edition 1895, [PG 43775](https://www.gutenberg.org/ebooks/43775));
- Gregg, *Commerce of the Prairies* (1844; 2nd edition 1845, [IA vol. 1](https://archive.org/details/commerceprairie01greggoog), [vol. 2](https://archive.org/details/commerceprairie00greggoog));
- E. James's account of Long's expedition of 1820 (1823; local Gutenberg copies, PG 43751, 49071, 46280, 48481);
- Darby, *Personal Recollections* (1880; [IA](https://archive.org/details/personalrecolle00darbgoog));
- Bancroft, *History of Arizona and New Mexico* (1889; [IA](https://archive.org/details/worksbancro17bancuoft)). It cites the President's message of 15 Apr 1818 and *American State Papers*.
- Hollister, *The Mines of Colorado* (1867; [IA](https://archive.org/details/minescolorado00hollgoog));
- Nelson's 1972 report on the Spanish Archives of New Mexico ([doc656726](https://media.defense.gov/2021/Jul/15/2002763571/-1/-1/0/DOC656726.PDF)).

| Claim in the letters (4 Jan 1822 unless stated) | Dated evidence | Verdict |
|---|---|---|
| A party of "not less than thirty", armed, outfitted at St. Louis with a guide and servants; left St. Louis on 19 May 1817 | St. Louis was the outfitting point (Chouteau–De Mun 1815–17: Darby 1880, Bancroft 1889). Parties of this size: Chouteau–De Mun, 2 leaders and 24 men (Bancroft); Becknell's 2nd trip, "near thirty men" (Gregg 1844) | **fits** |
| An elected captain, a binding obligation, "a set of laws framed" | Gregg describes exactly this as the "standing custom" of Santa Fe caravans at Council Grove (1831+): a "grand council", leaders selected, a system of government agreed | **fits**, but it describes the post-1821 caravan custom known from Gregg |
| St. Louis (19 May) to Santa Fe (~1 Dec), "to reach in the ensuing Fall" | Gregg's 1831 caravan left Independence on 15 May and sent its runners ahead to Santa Fe in early July; his return trip took 38 days. A hunting party taking 6½ months is slow but possible | **fits loosely** |
| Wintering at Santa Fe in 1817–18 ("nothing of interest occurred"); everything needed for 18+ months "obtained from Santa Fé"; no trouble from any authority | **Early 1817:** after Governor Allande took office, "a decided change of Spanish policy". **June 1817:** Chouteau, De Mun and 24 men arrested on the upper Arkansas, $30,380 of goods seized, court-martial at Santa Fe (Bancroft 1889, citing the 1818 presidential message and *American State Papers*; Darby 1880). The **McKnight party was jailed 1812–1821** (Gregg 1844). Pursley, at Santa Fe, was "forbidden to write" and could not leave without permission (Pike 1810). **Nelson** read the Spanish Archives of New Mexico for 1815–21: no Beale party | **does not fit** |
| "This little Mexican town" | Santa Fe was Spanish in 1817–18. New Mexico adhered to Iturbide in late 1821 and became a Mexican province in 1822 (Bancroft) | **ambiguous**: correct at the letter's date, retrospective for the winter it describes |
| Buffalo herds north of Santa Fe in March; hunting for weeks | Bison were abundant along the mountains in 1820 (James 1823: 10–116 mentions of bison or buffalo per volume; Pike) | **fits** |
| Gold (and silver) in "a small ravine, some 250 or 300 miles to the north of Santa Fé", worked for 18 months, with "large accessions to our force of laborers" | 250–300 miles north is about 39–40° N: the Pike's Peak–Denver district. **There:** gold found on Ralston Creek (1850s) and Dry Creek (1858) (Hollister 1867, ch. I). **New Mexico's first gold placer: 1828** (Gregg 1844; Bancroft 1889). Gregg: no silver mine had worked in New Mexico for a century. In Colorado, silver outcrops drew attention "as early as 1861" (Hollister ch. IX). **Long's expedition** was at Pike's Peak in July 1820, in the middle of the claimed working period, and reports no American party (James 1823). **Rumor before 1822:** Pursley said he had found gold "on the head of La Platte" (Pike 1810), so the idea was in print | **does not fit** the record. The location matches the 1858–59 Pike's Peak rush region |
| Spanish-held territory | Until the 1819 treaty (ratified 1821) the boundary north of New Mexico was "an open one" (Bancroft). Spain enforced its claim on the upper Arkansas in 1817 (the Chouteau–De Mun arrests) and had sent 200 men to look for an American fort | **does not fit**: the letters never mention Spanish authority, permits or arrest |
| Second load east in fall 1821; Beale in Lynchburg in Jan 1822 | Legal trade opened only with Becknell's arrival in Nov 1821 (Gregg; Bancroft). A party trading at Santa Fe since 1817 would be the first Americans to do so, and it is unrecorded | **does not fit** (same reason as above) |

Not checked: the claim of "assistance from the Indians in our labors" (no dated test), and B2's quantities of gold and silver.

**Effect on the ledger (H214).** Proposed → **evidence against the story.**
- What fits (route, party size, buffalo, caravan organization) was all in print by 1844 (Gregg) or 1810 (Pike).
- What would be unique to a real 1817–21 party (an open winter at Santa Fe, an 18-month mine supplied from Santa Fe, gold and silver north of New Mexico) contradicts the dated record. Its location matches knowledge that first existed after 1858.
- No claim is anachronistic in the strict sense of naming something that did not yet exist.

## Inaccessible sources

| Source | Why not reached | Row |
|---|---|---|
| *The Cryptogram*, Dec 1954 (Yardley's copy of the pamphlet) | American Cryptogram Association archive; no public scan found | H003 |
| P. B. & W. D. Innis, *Gold in the Blue Ridge* (1973) | Internet Archive copy is restricted to print-disabled users (`goldinblueridget00inni`) | H003 |
| Viemeister (1987/1997) facsimile | Copyrighted; the 2011 scan derives from it (not independent). The book gives p. 44 (the scan's missing page 23) | H003 |
| An original 1885 pamphlet (Lexington/Friedman photocopy; the 2008 private sale; "Mrs. McVeigh") | Archive or outreach (excluded, H209) | H003 |
| Matyas, *Beale Treasure Story* I–II (2011) | IA lending only (sign-in) | H003, H214 |
| Mateer 2013; King 1993; Hammer 1979, 1981, 1988; Campanelli 2022 | Taylor & Francis paywall; no open copies | H212 |
| King's master's thesis (c. 1990, Beale and Zodiac ciphers) | Not located | H212 |
| McCoy, BCA Research Library item 207, and item 206 (DoI with Beale's words underlined); BCA symposium proceedings 1972 and 1979 | Not online | H212 |
| Mathews, *Dictionary of Americanisms* (1951); Craigie & Hulbert, *DAE* (1938–44) | IA lending only; search-inside 403 | H206 |
| OED 2nd/3rd editions | Subscription (the NED first edition was used instead) | H206 |
| HathiTrust full-text search | HTTP 403 bot check | H206 |
| Lynchburg *Virginian* 1884–87 (Sherman's editorials; the pamphlet's advertisements) | Not on Chronicling America; the LoC record says "available online" elsewhere, not located | H205, H003 |
| Sherman's other plays (*The Times That Tried Men's Souls*, 1892; *Phantasma*, 1904; *The Brothers*; *Virginia*; *Love and Politics*; *A Close Call*; *Patriot and Royalist*) | Known only from copyright lists and the 1893 title page | H205 |
| Nickell 1982 (VMHB) and New Scientist 2011 | In copyright; JSTOR and the publisher | H206 |

## Reproduction

```bash
.venv/bin/python -I beale/m818_h003.py ocr        # OCR + alignment + contact sheets (~2 min)
.venv/bin/python -I beale/m818_h003.py collate    # applies data/derived/m818/h003_readings.json
.venv/bin/python -I beale/m818_h206.py fetch      # dictionaries (229 MB of text layers, logged)
.venv/bin/python -I beale/m818_h206.py scan       # headword contexts
.venv/bin/python -I beale/m818_h206.py fts        # IA full-text searches (year-filtered)
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m818_h205.py   # suspect stylometry (~2.5 min)
```

Fetched files: `data/raw/m818/fetched.tsv` lists every file with its URL, local path, size and sha256. Two truncated responses from loc.gov were discarded and are not listed. H214's dated sources are in `data/raw/m818/h214/`.
