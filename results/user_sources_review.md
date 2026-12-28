Status: done, with one gap: Nickell 1982 and New Scientist 2011 were not read in full for this review, so Nickell is cross-checked through Kruh 1988's summary (2026-12-04)

# M8.11 Review of published claims, articles and web pages

Code: `beale/user_sources_checks.py` (`NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.user_sources_checks`, about 3 s, seed 20261204). Raw numbers: `data/derived/user_sources/checks.json`. Machine-readable summary: `results/user_sources_review.json`.

## Bottom line

- **Nothing in these sources overturns a project result. Two claimed solutions are now pinned down and closed.**
  - **James W. Simpson's claim ("Solving the Beale Papers" Facebook page, 2015–2024).** B1 is read through "alphabets stacked in ascending order" (A = 1 … Z = 26, A = 27 …, so letter = (n − 1) mod 26). Consonant "stennos" such as CIPHER BLOCK are then read off boxes drawn on the worksheet.
    - The deterministic layer is already closed: `results/number_maps.md`, rule `mod26`, power 1.0.
    - The reading itself fails a new quick test. Its 23 claimed phrases are no more compactly available in real B1 than in shuffled B1 (ordered: z = −0.27, p = 0.40). The order-free version gives p = 0.012. That misses the pre-set threshold of 0.005, and B2 (the negative control) shows the same lift (p = 0.010).
    - The test's power on planted readings is 87–100%.
    - The March 2023 "BREAKER" entry in our claims inventory is very probably Simpson: same date, same reading, same KGC narrative.
  - **The 2009 "TJ Beale"/willsmith site (bealetreasurecodes.com).** It claims B1 read through the DoI as a chart of English and French "code words".
    - 5 of the 6 number-to-letter values it states contradict the DoI under every numbering, even allowing an off-by-one.
    - Its "Luc" for B3's first three numbers decodes as "aic" under Beale's numbering.
    - So it uses no fixed key. Closed by a deterministic check.
- **The Nickell cross-check confirms the project on the main points and adds one contradiction.**
  - Our anachronism test confirms *stampeding* as late, and extends the case with *grizzlies*, *reliable* and *financially*. It weakens *improvised* (persistent use from 1824).
  - Our calibrated stylometry is a much stronger version of his one-hand result.
  - **The contradiction.** His punctuation match ("Beale" and "Ward" both 0.06 semicolons per sentence, Kruh 1988 Fig. 4) reproduces on the letters (0.044) but not on the 1885 narrator (0.257, four times higher; sentence-initial *the* 11.9% against his 6.12%). Either his "Ward" sample was not the pamphlet narrator, or it came from a re-punctuated reprint. This needs the primary text.
- **Smaller new facts.**
  - Grambihler (2002): Innis's *Gold in the Blue Ridge* prints B2 re-numbered to a correctly counted DoI (4th number 807 → 818), and web copies inherited it. This sharpens ledger row H003.
  - Mental Floss (Reilly): Ward was a grandson of James Risque, who reportedly fought a duel with a Thomas Beale. This is a new archival lead, not in our notes.

## 1. Sources

| # | Source | What it is | New to project? | Testable claims | Covered by | Action |
|---|---|---|---|---|---|---|
| 1 | Nickell, "Discovered: The Secret of Beale's Treasure", *VMHB* 90(3):310–324, 1982 | Primary skeptical article: records, anachronisms, stylistic comparison with controls, Ward and Masonic reading | **Full text not read.** The content is known through Kruh 1988 (NSA doc656729, pp. 243–246) and secondary sources | Hotel date; *stampeding*/*improvised*; sentence-initial words and punctuation vs 3 controls; Pival's syntax counts; no Beale record; Ward as Mason | `results/anachronism.md`, `results/stylometry.md`; `research_notes/…/history_authorship_hoax.md` §1 | Cross-check in §2. Rerun §2 against the original text, with its page numbers |
| 2 | Campbell, "Uncrackable codes: Beale's buried treasure", *New Scientist* 210(2813), 21 May 2011 | One of eight one-paragraph summaries in a popular feature | Not read (not free on the web). Secondary description: a short popular summary | none expected | – | Read if found; low priority |
| 3 | B. C. Smith, *Alexis Tappendorf and the Search for Beale's Treasure* (Red Frog, 2012), .epub | Children's novel; its copyright page says the characters and events are fictitious | no | none | – | none |
| 4 | The Facebook page "Solving the Beale Papers", posts from Oct 2015 to Nov 2024 | **J. W. Simpson's (Eldorado Enterprises) claims**: the B1 "stacked alphabets" worksheet (8 Mar 2023); "distances and degrees of inclination"; Peralta Stones; Reavis/KGC authorship; "SINJ" key; a singed DoI copy; the "FDR card" | **Partly new.** The project lists the 2023 reading under "BREAKER", with no claimant identity and no link to the 2014–15 claims, the Peralta Stones or the 2024 *Popular Mechanics* piece | (a) B1 = (n − 1) mod 26, read as stennos; (b) numbers = distances and inclinations from a western start; (c) Peralta code "2=3–mine–18=7" = the Beale timeline; (d) 81 and a line of 11s on the printed B1 form a map; (e) Reavis wrote the papers | (a) `number_maps.md` rule `mod26` (layer); (b) M7 coordinate rows, H139 (generic only); (e) H205 (suspect stylometry) | (a) quick check run (§3.1); (b) no rule published, so untestable; (d) and (e) proposed rows U8, U6 |
| 5 | R. Grambihler, "The Beale Papers Hoax" (tripod, 29 Oct 2002; read from the Wayback copy of 3 Mar 2021) | Hoax argument from B2's encoding errors, the 480 miscount, the Gillogly runs, n/e/v reuse, and copy errors in Innis | Mostly no. **New:** a concrete Innis alteration (807 → 818 in B2) | (i) printed-DoI miscounts match B2's errors; (ii) B1 under the corrected DoI gives `abcdefghiijklmmno`; (iii) letters rarely word-initial (n, e, v) force heavy reuse in a genuine DoI cipher; B2 shows it, B1 and B3 do not (their most reused numbers are small); (iv) Innis's B2 re-numbered | (i) M1, `build_doi_beale.py`; (ii) B1 structure, M7; (iii) M2/M3 reuse statistics, B3 fabrication model; (iv) ledger H003 (proposed) | His reuse counts verified (§3.3); U4 proposed |
| 6 | "TJ Beale"/willsmith, bealetreasurecodes.com, pp. 1–4 (Wayback, March 2009). Pages 1 and 4 hold only navigation and images | Claimed full reading of B1, with fragments of B3 | Inventory row exists ("Jan 2009 willsmith … not described"). **New:** the method | B1 through the DoI as a chart; letters assembled into English and French words and their dictionary synonyms; stated values for 44, 19, 440, 17, 829, 118; B3 begins "Luc Colquhoun" | Repeat-consistency criterion (`claimed_solutions.md` §4) | Quick check run (§3.2): closed |
| 7 | James Simpson, angelfire page "Knights of the Golden Circle" (Eldorado Enterprises) | Not found by two web searches. The same claims are on his Facebook page (#4), the TreasureNet thread "The Simpson Papers" (11 Apr 2015) and the YouTube description (#8) | – | as #4 | as #4 | none |
| 8 | YouTube GNfZCQQFCvI, "The Beale Cipher Solved? Movie / Documentary" (ProductionAllstars; uploaded 5 Dec 2015, recorded Nov 2015, 62 min; description only) | Says that in Nov 2014 Simpson "deciphered sequences in numbering systems" that "correlate to the measurements of distances and degrees of inclination from a starting point", leading to the Superstition Mountains | partly (the same family as Kress, Mento and Karlsson) | **No number rule is given** in the description, the TreasureNet thread or the Facebook posts | coordinate/survey families (M7 §4, H139); `claimed_solutions.md` §2 | U3 (untestable until a rule is stated) |
| 9 | *The Southern Blueprint*, M. Swift, 6 Jan 2025 | Popular summary | no. It repeats Nickell (Ward a Master Mason; *stampeding*) and gives a "$53 million" valuation. *Expedition Unknown*'s cryptanalyst suggested "deliberate errors or random sequences" in B1 and B3 | none | `reports/Prior Beale cipher research.md` | none |
| 10 | Mental Floss, L. Reilly, "The Quest to Break America's Most Mysterious Code…" (2018, updated 25 Apr 2025) | Popular long-read | **Already cited** (`claimed_solutions.md`, the prior-research report). **New details:** Ward was a grandson of James Risque, "who had dueled a Thomas Beale"; Hammer's printout is dated 1965, against the 1970 date of his result | archival only | – | U7 proposed |
| 11 | NSA doc656779, doc656753 | Hart typescript (1964); a 1970s magazine article quoting Hammer | **Already used.** doc656779 is the M1 typescript lineage (`results/M1_report.md` §2, `beale/ingest_typescript.py`). doc656753 is cited in `academic_government_literature.md` | – | M1 | none |

## 2. Nickell cross-check

**Limitation.** The original 1982 article could not be read (see source 1). Nickell's evidence below comes from Kruh's summary: *Cryptologia* 12(4), October 1988, pp. 243–246, NSA doc656729, PDF pages 6–9 (local `data/raw/nsa_zip/Beale Papers/doc656729.pdf`). Items marked [sec] come only from Wikipedia, Skeptoid or *The Southern Blueprint*. Page references to Nickell's own text (pp. 310–324) must be added once the PDF is downloaded.

| Nickell's evidence | Source of our knowledge of it | Project finding | Verdict |
|---|---|---|---|
| **Washington Hotel.** Morriss "was not associated with the Washington Hotel until 1823"; *Lynchburg Virginian* notice of 2 Dec 1823 | Kruh p. 244 | Not a project test (archival). Recorded in `history_authorship_hoax.md` §1, with Nelson and Matyas agreeing on the date | outside our methods; consistent |
| **"Stampeding"** (Beale, 4 Jan 1822): earliest print "1883" as printed in Kruh; Nickell "strongly doubts" the form in 1822 | Kruh p. 244 | `anachronism.md`: first persistent use 1856 (noun *stampede* 1837, *stampeded* 1849); no *stampede* form in 1.9 M words of genuine 1816–31 controls | **confirms** that it is late; our date is 27 years earlier than Kruh's "1883", which may be a misprint |
| **"Improvised"**: earliest print 1837 | Kruh p. 244 | First persistent use 1824 (*improvise* 1816, *improvisation* 1808), within the dating noise | **weakens** this item. Kruh's "1837" equals our date for the noun *stampede*, so the two dates may be transposed in his summary (unverified) |
| Other anachronisms sometimes attributed to Nickell (*exhilarating*, *advent*, *appliances*) | [sec] | All in print before 1822, and used by Irving 1819–22 and Cooper | **contradicts** them, if Nickell named them (unverified) |
| — | — | **Extends:** *grizzlies* as a noun (1853), *reliable* (1843), *financially* (1830), the phrase *objective point* (1849). Calibrated likelihood ratio of about 2,000 : 1 (1880s-type against genuine 1816–31); 0 of 51 genuine passages score as high as the letters | **extends** (a systematic, calibrated version that he lacked) |
| **Stylistic comparison with controls** (John Marshall, John Randolph; John Randolph Tucker as a Ward contemporary): sentence-initial *the*/*of*/*and* (Fig. 3); commas and semicolons per sentence (Fig. 4) | Kruh p. 245 | `stylometry.md`: GI 0.84 on function words, narrator ranked 1st among 53 in 97% of draws, 1 of 900 different-author pairs reaches it; LR about 62 (at least 20) against framed genuine letters (regenerated 2026-12-10 on the corrected pamphlet text; before: GI 0.85, 0 of 900, LR about 20; conclusion unchanged) | **confirms and extends** the one-hand conclusion |
| — the same features recomputed on our segmentation (`checks.json → nickell_style_replication`; descriptive only, since punctuation is the 1885 compositor's) | – | Letters: *the* 6.6%, *of*/*and* 0, 2.82 commas and 0.044 semicolons per sentence. Nickell's "Beale": 6.80, 0, 0, 2.60, 0.06. **Reproduced.** Narrator: *the* 11.9%, 3.46 commas, **0.257** semicolons per sentence (narrator + Morriss: 12.1%, 3.30, 0.241). Nickell's "Ward": 6.12, 2.40, **0.06**. **Not reproduced.** Our profile table agrees: semicolons per 1,000 words are 7.06 for the narrator and 1.48 for the letters | **contradicts** the specific punctuation match. Possible causes: a different "Ward" text, or a reprint (Hart/Innis copies were re-edited). The answer is in the primary text. Our verdict does not depend on it, because stylometry used function words only |
| Pival's syntax counts (negatives 24 / 36, negative passives 6 / 7, infinitives 44 / 40, relative clauses 30 / 39 for Beale / Ward; units not stated) | Kruh pp. 245–246, Fig. 5 | Not replicated (needs a parser). Negatives per 1,000 words, our count: letters 8.9, narrator 13.4 | not comparable (raw counts, unknown sample sizes) |
| The "Beale" sample includes the B2 plaintext [sec, Wikipedia; Kruh did the same for his own test] | [sec] | Our stylometry excludes the B2 plaintext. Adding it moves sentence-initial *the* from 6.6% to 9.4% | **misses / method difference** |
| No record of a Virginia Thomas J. Beale of the right age; Ward "almost untraceable" except as owner of the house where Mrs Morriss died | [sec] | Not tested (archival). The pamphlet (p. 23) itself says the agent's house was where Mrs Morriss died | outside our methods |
| **Ward a Master Mason (1863); the tale as a Masonic "secret vault" allegory** | [sec]; repeated by *The Southern Blueprint* and Simpson | Not tested and not in the ledger. No statistical test addresses an allegory | **missed by the project.** Proposed U9 (low priority): verify the lodge record |

**Net.** Nickell's two strongest points (the hotel date and *stampeding*) stand, and the project's word dates support wording later than 1822. (Corrected 2026-12-28: the style test cannot confirm that one writer produced both texts, `reviews/2026-12-style/result.md`.) His weakest points are *improvised* and the anecdotal style tables, which are univariate, use three controls and have no significance test. Our replication contradicts his narrator punctuation figures.

## 3. Claimed solutions and their tests

### 3.1 Simpson: "stacked alphabets" plus stennos (B1; Facebook post of 8 Mar 2023; worksheet image)

**Precise statement.**
1. Write B1 in the printed lines. Under each number n put letter (n − 1) mod 26, with A = 1. The worksheet confirms this: 8 → H, 120 → P, 305 → S, 102 → X, 38 → L.
2. Read "stennos" (vowel-less abbreviations) from boxes drawn around nearby letters.
3. The 23 claimed readings are listed in `SIMPSON_PHRASES`. Examples: "FRM JMS RVIS", "CIPHER BLOCK", "ROB MR DIKH LIDDIL BLQ LS IN VIRGINIA" (302 letters in all).

The pages also say the arrangement "drew out a map" (81 on the left and right margins; a descending line of 11s).

**Already covered.**
- The letter layer is n mod 26 followed by a fixed alignment. That is a special case of number_maps rule `mod26` (n mod 26, then any substitution). That rule is ruled out for B1 with power 1.0 and z = −0.1 (`results/number_maps.md`, summary table, row `mod26`).
- The real B1 stream begins `sllkkxkeqvpkbpgqfcmn…`. None of the 23 phrases occurs contiguously.

**Quick check (new).** If the readings were placed in B1, their letters should sit closer together in real B1 than in the same letters shuffled. Thresholds were fixed before scoring: two statistics, one-sided, Bonferroni 0.005 each (family-wise 0.01).
- S_ord = Σ log(shortest window holding the phrase's letters in order).
- S_bag = the same, in any order: the "box" reading.

| | S_ord z / p | S_bag z / p |
|---|---|---|
| B1 vs 2,000 permutations | −0.27 / 0.40 | −2.17 / 0.012 |
| B2 (negative control; DoI cipher) vs 500 permutations | −0.36 / 0.38 | −2.35 / 0.010 |
| secondary, drift-preserving block-10 null: B1 / B2 | +0.22 / 0.59 · +0.17 / 0.56 | −1.29 / 0.096 · −2.27 / 0.009 |
| positive control: phrases planted within 2× / 4× their length | power 1.00 / 1.00 | power 1.00 / 0.87 |

- 9 of 23 phrases have a shorter ordered window than the null median, and 15 of 23 a shorter order-free window.
- The small S_bag lift is shared by B2, so it comes from local number structure and not from the readings.

**Verdict under the acceptance rule.**
- Fails A1: no family-wise significance, from a test with 87–100% power.
- Fails A2: the readings are chosen box by box, so there are no fixed parameters to hold out.
- Fails A3: consonant skeletons cannot be judged as words.

**Status: closed** for B1 in this form (the layer closed by number_maps; the reading not supported).

**Untestable parts:**
- the "distances and degrees of inclination" (no rule published);
- the Peralta "2=3–mine–18=7" (numerology on a stone generally regarded as modern);
- "SINJ";
- the singed DoI found at a flea market (a physical artifact);
- the "FDR card" (not a Beale cipher).

Two factual errors in Simpson's narrative:
- The "extremely tanned gentleman" he identifies as Ward is Beale himself in the pamphlet ("as if much exposure to the sun… had thoroughly tanned… him").
- The pamphlet's numbers he matches are "two years" (the period of absence), "Early in March" (an excursion) and "eighteen months or more" (mining). No "7" appears. These are free matches, not a decryption.

### 3.2 "TJ Beale"/willsmith (bealetreasurecodes.com, 2008–09)

**Precise statement.** B1, decoded through the DoI, is laid out in rows. The reader assembles English and French "code words" from letters "where they lay", reusing letters across words and replacing words by dictionary synonyms. The claimed B1 text begins "In the county of bedford about four miles a quadrant away from buford then here by ahan need ban o tug de a tac…". That opening is B2's own plaintext with words inserted. B3 begins "Luc Colquhoun"; "Cleo Barclay", "aube" and "rotund" are also claimed.

**Quick check.** A DoI book cipher fixes the letter for every number. The pages state six values: 44 → N, 19 → T, 440 → I, 17 → E, 829 → U ("I made it a U"), 118 → O.
- Under Beale's numbering (`data/derived/doi_beale.json`, the numbering that decodes B2 759/763) these are n, w, u, p, l, d.
- Allowing n ± 1 under both Beale's and the plain count, **5 of 6 contradict**. None of the five letters even occurs in the DoI word.
- B3's first three numbers (317, 8, 92) decode to "aic", not "luc".

**Status: closed** (deterministic). The reading has no fixed key and fails the repeat-consistency criterion (`claimed_solutions.md` §4).

### 3.3 Grambihler's arguments (2002)

| Argument | Project coverage |
|---|---|
| B2's counting errors (480 marked twice, 240–250 has 11 words, etc.) match the printed DoI, so the encoder and the pamphlet share one miscounted copy | M1 and `build_doi_beale.py` rebuild exactly these irregular intervals from the printed markers plus B2 (759/763). The authorship inference is his and is not tested |
| B1 under the corrected DoI gives `abcdefghiijklmmno` | B1 structure (z = 10, P ≤ 4×10⁻¹⁵) |
| n, e and v rarely start words, so a genuine DoI cipher must reuse a few numbers heavily (B2: 807 used 18 times). B1's and B3's most reused numbers are small and their reuse is flatter | **Counts verified:** B2 807 × 18; B1 18 × 8; B3 96 × 13. The largest of the top 15 is 807 for B2, 216 for B1 and 218 for B3; the top 15 hold 26%, 17% and 19% of the numbers. Covered by M2/M3 reuse statistics and the B3 fabrication model |
| Innis's *Gold in the Blue Ridge* prints B2 re-numbered to a correct count (4th number 807 → 818), and many web copies inherit it | **New detail.** Our B2 is from the 1885 scan (4th number 807). Sharpens H003 → U4 |
| The top-15 reused numbers of B1 and B3 mostly differ, so different keys or no message | Weak (top lists). M7 found that B1 part 2 and B3 share exact numbers beyond chance (z = 3.3), which contradicts the inference |

## 4. Other claims met in these sources

- **Kenneth Bauman's "ERE FEN DUE RED KNEE"** (last letters through the DoI, quoted by Simpson): already in the inventory and judged there.
- **Simpson's Reavis/KGC authorship:** historical speculation. The proposed test is to add Reavis's writings to the stylometry pool (U6).

## 5. Proposed ledger rows

The temporary ids U1–U9 are for the coordinator to renumber after H219.

| id | cipher | hypothesis | method / coverage | statistic | control power | best result | status | source |
|---|---|---|---|---|---|---|---|---|
| U1 | B1 | Simpson: B1 = stacked alphabets ((n − 1) mod 26) read as stennos from worksheet boxes | `beale/user_sources_checks.py`; 23 claimed phrases, 302 letters; null = 2,000 permutations; B2 negative control; secondary block-10 null | S_ord, S_bag (min-window), p ≤ 0.005 each | 1.00 (2× windows), 1.00 / 0.87 (4×) | S_ord z −0.27, p 0.40; S_bag z −2.17, p 0.012 (B2 −2.35, p 0.010; block-10 B1 p 0.096) | **closed** (layer: number_maps `mod26`) | this file §3.1 |
| U2 | B1, B3 | "TJ Beale"/willsmith: B1 read through the DoI as a chart of English and French code words; B3 starts "Luc" | the stated number → letter values vs Beale's and the plain DoI numbering, ±1 | contradictions | n/a (deterministic) | 5 of 6 contradict; B3[0:3] → "aic" | **closed** (deterministic check) | §3.2 |
| U3 | B1 (B2, B3?) | Simpson: numbers encode distances and degrees of inclination from a western start (Superstition Mountains) | – | – | – | no rule published (YouTube description, TreasureNet, Facebook) | **proposed** (untestable until a rule is given; then test as in M7 §4 with a planted survey control) | §1 #4, #8 |
| U4 | B2 (data) | Innis (1973) prints B2 re-numbered to a correctly counted DoI (e.g. 807 → 818), and web copies inherit it | collate Innis and common web copies against the 1885 scan (extends H003) | number-wise diff | n/a | – | **proposed** | §3.3 |
| U5 | n/a (authorship) | Nickell's punctuation and sentence-initial match between "Beale" and "Ward" holds on the 1885 narrator text | recompute Kruh Figs. 3–4 on our segmentation | sentence-initial *the*/*of*/*and*; commas and semicolons per sentence | n/a (descriptive) | letters reproduce Nickell's "Beale"; narrator does not (semicolons 0.257 vs 0.06; *the* 11.9% vs 6.12%) | **evidence against** that specific feature (pending the primary text) | §2 |
| U6 | n/a (authorship) | James A. Reavis (Peralta land fraud) wrote the papers (Simpson) | add Reavis's texts to the GI pool (extends H205) | GI / Delta with calibration | as stylometry | – | **proposed** (low) | §4 |
| U7 | n/a (provenance) | Ward's grandfather James Risque fought a duel with a Thomas Beale (Mental Floss) | archival: Lynchburg and Risque family records; the date and identity of that Thomas Beale | – | – | – | **proposed** | §1 #10 |
| U8 | B1 | Simpson's "map": 81 at both margins and a descending line of 11s in the printed B1 | positions of repeated numbers on the printed B1 lines vs permutations within the fixed layout; pre-register "line" statistics | collinearity or alignment score | planted aligned repeats | – | **proposed** (low) | §3.1 |
| U9 | n/a (authorship) | Ward was a Master Mason (1863) and the tale is a Masonic "secret vault" allegory (Nickell) | verify the lodge record; optionally, a motif and phrase overlap with the Royal Arch "secret vault" lecture vs control texts | – | – | – | **proposed** (low) | §2 |

## 6. Notes

- **Web.** Wayback pages were fetched with curl (generic UA, ≥ 2 s apart). The YouTube page was read once, for its description only. WebFetch was used for TreasureNet, *The Southern Blueprint* and Mental Floss.
