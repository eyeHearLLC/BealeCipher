Status: done (2026-12-05); revised through M8.85 phase 1, the coverage re-estimate after M8.82, M8.84 (parts A and B), Amendment 5, M8.87, M8.86 and M8.85 phase 2 (2026-12-26). M8.10 final verdict, revised the same day after the methods audit (`results/methods_audit.md`): confidence labels, the α behind several bands, and the tallies. Every number below comes from the results file or ledger row cited next to it; nothing was re-run except the arithmetic of the unicity table (§ H218), whose formula is stated there.

# The Beale ciphers: final verdict

## Overall verdict

B2 is a genuine book cipher on the Declaration of Independence (DoI), keyed with Beale's own numbering: 759 of its 763 numbers decode, and the 4 misses are his own slips. The first part of B1 (its first 206 numbers) was built with Beale's numbered Declaration in hand: it walks the alphabet in sustained stretches under his exact numbering. Whether the walk was planned or a long lapse, and whether it drew on B2's own table of homophones, cannot be told. B3 leans toward invented numbers over any genuine encoding we could model, but the case is weak. An encoder who deliberately avoids repeating number pairs matches B3's pair count and fits most of its statistics better. Only B3's coverage of 1–99 counts against such an encoder, and in its weakest version that misses p = 0.05. B1's second part cannot be decided: it is compatible with the same kind of inventor, which is not evidence for one. The wording of the Beale letters as printed is later than 1822; the case is moderate and rests on a count of late words. That the narrator wrote or rewrote them is weak: style cannot tell invented letters from edited ones at this length (`reviews/2026-12-style/result.md`, 2026-12-28). No key is in the books we searched. That is strong for carefully numbered keys counted on the copies we scanned. For a key numbered with Beale's own rate of slips it is evidence against (B3) or too weak to decide (B1 part 2) on the scanned copy, and too weak to decide for both on a period edition. "No key exists anywhere" is weak, because the searched books hold 10 of 200 sampled Virginia imprints of 1800–1820, all as machine-read scans (3 of 271 to 1885), and 2.6–5.2% of the US books of 1801–1822 that survive in research libraries as clean text. Searched as scans, they hold 174 of 264 (66%) of a sample of those US books drawn from the Internet Archive's own catalog (a catalog match); that overstates the share of all surviving books, because the same catalog is where the scans come from. Key-free solving cannot decide B3 or B1 part 2. No hypothesis in any family produced a find under the frozen acceptance rule (`results/acceptance_rule.md`).

| Claim | Confidence | Main evidence |
|---|---|---|
| B2 is a genuine message on the DoI | certain | `results/M1_report.md` §3; `results/doi_printings.md` |
| B1 part 1 was built with Beale's numbered DoI in hand | very strong for the tie to his numbering (family-wise p ≤ 0.0001 over 363 numberings and offsets, whole B1 included: M8.87). Reuse of B2's own table of homophones is not shown (a letter-preserving null gives p = 0.20), and planned against a long lapse cannot be told | `results/M5_report.md` §2b; `results/b1_numbering_tail.md`; `results/lapse_models.md`; `results/homophone_overlap.md` |
| B3 is invented numbers | weak, within modeled ciphers: the pair count rules out only Cipher-2-like reuse. Against the strongest rival, a pair-avoiding encoder, the case rests on 1–99 coverage (p < 0.001 to 0.058; the weakest version misses 0.05), while that rival fits the fit statistics better in three of four versions; and on length (the full description never fits; a tight county-grouped list does). The pair count was a post-hoc lead, and no real cipher with B3's homophony exists to check the genuine models | `results/B3_fabrication_model.md`; `results/closures_m816.md` (H064); `results/closure_extra.md`; `results/b2_known_genuine.md` (H263: the count rule also calls the known-genuine B2 a fabrication at full length and with the true key) |
| B1 part 2 is invented too | cannot decide: Bayes factor 2.0–2.9, every model fails three held-out checks, and the pool shared with B3 is too weak to decide | `results/B3_fabrication_model.md` §9; `results/homophone_overlap.md` |
| The letters' wording is later than 1822 | moderate (dating about 31 : 1 model-free, all five late words counted); an editor who modernized genuine letters could leave the same trace | `results/anachronism.md`; `results/anachronism_sensitivity.md`; `results/provenance_m818.md` |
| The pamphlet's author wrote or rewrote the letters | weak, lowered from moderate on 2026-12-28: neither of two authorship methods separates 25 books with invented letters from 26 with genuine ones (best AUC 0.60, 0.75 needed, plan frozen first), so the earlier idiom likelihood ratios are withdrawn | `reviews/2026-12-style/result.md`; `results/stylometry.md` |
| No key in the searched books | closed for a clean key counted on the scanned copy (blind test: 2/2 found, no false claims); a clean key counted on a period edition is flagged 0.76–0.81 (B3) and 0.52–0.66 (B1 part 2) and passes the held-out-halves check 0.70–0.76 and 0.42–0.55; with Beale-like slips and a name list on a period edition, flagged 0.44 (B3) and 0.07 (B1 part 2) pooled over editions to 1885, 0.37 and 0.04 for editions to 1849 (`results/pairs_phase3.md`), and claimed 0.31 and 0.02: too weak to decide (`results/edition_drift.md`, `results/drift_by_period.md`, `results/power_to_claim.md`, `results/blind_challenge.md`) | `results/scan_triage.md`; `results/drift_refine.md`; `results/letter_scan.md` |
| No key exists anywhere | weak | `results/coverage_estimate.md`; `results/bulk_books.md` (coverage redone: 14% of sampled records held in the same printing, 3 of 271 Virginia imprints); `results/virginia_imprints.md` (9 more of the 200 sampled Virginia imprints held as scans); `results/coverage_after_m882.md` (174 of 264 sampled US records of 1801–1822 searched as scans, 66%, 95% interval 60–71%) |
| Key-free solving reads B3 or B1 part 2 | cannot decide | `results/keyless_b3.md` |

**How to read the confidence words.** The labels on positive claims ("invented", "in the narrator's idiom", "built with … in hand") follow Amendment 5 of the acceptance rule (2026-12-13, claim type D). The weakest stated variant, judged against the strongest rival modeled, sets the label: moderate needs p ≤ 0.05 or a ratio ≥ 3, strong p ≤ 0.01 or ≥ 20, very strong p ≤ 0.001 or ≥ 150. The amendment was adopted after these claims were scored, so it was used only to lower labels. It moved "B3 is invented" from moderate to weak and the letters' idiom and date from strong to moderate (the two were split on 2026-12-28, and the idiom claim fell to weak); the check it owed for B1 part 1 (M8.87) kept that label at very strong. Labels on the closures follow claim type C.

### Ledger status by family

Counts are from `results/hypothesis_ledger.json` (301 rows on 2026-12-29: the 286 left by every workstream through M8.77 and the double check of 2026-12-09, which applied the lowest-part rule below to every row and moved 13 rows to a lower band, plus 7 rows, H296–H302, registered 2026-12-10 (all since run; H302 part B on 2026-12-23), plus H303, registered and run (phase 1) 2026-12-10, plus H304, registered 2026-12-13 (run 2026-12-15 to 2026-12-24, M8.86), plus H305, registered and run 2026-12-13 (M8.87, the check Amendment 5 owed), plus H306 and H307 (M8.88), H308 (M8.89) and H309 (M8.90), registered and run 2026-12-28, plus H310 (M8.91), run 2026-12-28 and entered 2026-12-29; `beale/ledger_tables.py` checks this table against the JSON). The bands follow `results/acceptance_rule.md` C: a planted control found ≥ 80% of the time closes a family ("ruled out"), 50–80% is evidence against, and below 50% is too weak to decide. Where a row has no control rate, its status follows the report's own verdict, an exact probability or a range argument (field `status_basis`). At the methods audit (2026-12-05) that was the case for 57 of the 115 rows then closed (`results/methods_audit.md` §2), so "closed" does not always mean a measured control rate.

| Family | Rows | Closed | Evidence against | Too weak | Other |
|---|---|---|---|---|---|
| data and transcription | 4 | 2 | 2 | 0 | — |
| DoI numbering | 8 | 5 | 0 | 0 | 1 established (H004), 1 done (H010), 1 supported (H305) |
| DoI variants | 24 | 21 | 1 | 2 | — |
| number-to-letter rules | 21 | 12 | 3 | 6 | — |
| other key classes and codes | 13 | 10 | 1 | 0 | 1 not excluded (H064), 1 untestable (H065) |
| key search | 100 | 21 | 15 | 52 | 12 done (H241, H242, H267, H268, H270, H272, H273, H276, H278, H279, H284, H289) |
| structure | 41 | 13 | 11 | 17 | — |
| key-free solving | 28 | 3 | 6 | 19 | |
| fabrication | 37 | 8 | 10 | 16 | 1 excluded (H196), 1 not excluded (H243), 1 done (H263) |
| authorship and dating | 10 | 1 | 3 | 5 | 1 done (H206) |
| provenance | 8 | 0 | 5 | 0 | 2 needs outside access (H209, H212), 1 done (H213) |
| process | 7 | 0 | 0 | 1 | 6 done (H215, H216, H217, H218, H239, H269) |
| **total** | **301** | **96** | **57** | **118** | **30** |

A row that mixes bands takes its lowest part (H031, H063, H083, H092, H094, H095, H096, H098, H101, H102, H105, H108, H126, H176, H195, H219, H230, H231, H238); the prose below gives each part.

"Closed" means the row's hypothesis is ruled out over its stated coverage. In the DoI numbering family, for example, the closed rows are the alternative numberings that B2 rejects.

---

## 1. Data and transcription

**Bottom line.** The canonical numbers are the 1885 print's numbers: B1 has 520 and B3 has 618. No conclusion depends on a disputed reading.

**Band and coverage.** 2 closed, 2 evidence against.
- **Independent transcriptions (H001, evidence against).** All full transcriptions agree on 1,898 of 1,901 numbers. A blind transcription of the NSA typescript agrees on 514 of 520 (B1) and 598 of 606 (B3). Every disagreement resolves to the canonical reading on the scan (`results/M1_report.md` §2, §2b). No control rate exists, because only B2's plaintext can check its own numbers; that check found and emended 3 misprints.
- **Disputed readings (H002, closed by exhaustion).** All 8 combinations of the three disputed readings were tried: B3[91] 154 or 151, B3[580] 63 or 73, and B1[416] 39 or 36. B3's fingerprint is identical in all 8. The B1 part 2–B3 shared-number z moves only from 3.34 to 3.08 (`results/M7_report.md` §19).
- **Independent printings (H003, closed).** Every printing outside the 2011 scan's lineage descends from Hart's 1964 typescript. At every place its annotator marked, the 1885 reading equals the canonical value. B1[416] is the one position where the lineages differ: 39 in the scan lineage, 36 in the Hart lineage (`results/provenance_m818.md`). The photographs of Viemeister's facsimile read 39; the facsimile is the scan's own source, so this confirms the print's reading but is not an independent check.
- **Photographs of Viemeister's 1997 facsimile.** These are the source of the online scan, at about 3× its resolution. They confirm B1 and B3 except B3 #567. That number's last digit is broken type, so 236 is kept but unconfirmed. They also show that B2 #590 is printed 188 (`results/viemeister_photo_check.md`).
- **Printer merges (H236, evidence against; power 0.58).** H236 asks whether B1's 11 numbers above 1312 are two numbers that the printer ran together. Splitting them makes part 1's alphabet walk no more regular than splitting random values does (p = 0.76). All 11 lie in 1317–2906, which random merges would give with P ≈ 1.3 × 10⁻⁶. At most a few can be merges (`results/doi_closure.md`, Part 2).

**Remaining gaps.**
- B1[416]: the print reads 39; Hart's 36 has not been checked against an independent original copy. B3 #567 (236) is unconfirmed.
- No independent high-resolution scan of an original 1885 copy exists online (H207, evidence against).
- Checking an original copy needs outside access (H209). The Marshall Foundation in Lexington is the place to ask.

## 2. DoI numbering

**Bottom line.** B2 is the reference result: a book cipher on the DoI under Beale's own printed numbering. It has 759 of 763 letters right; the 4 misses are encoder slips (84 twice, 53, 96), and 3 misprints are emended, the third being #590, printed 188 for 138 (H004, `results/M1_report.md` §3; `results/viemeister_photo_check.md`). The count of 759 follows those plaintext-guided emendations and a numbering derived from B2 itself; as printed it is 756, and with nothing fitted to B2 it is 738.

**Band and coverage.** 5 closed, 1 established (H004), 1 done (H010). Every alternative numbering is ruled out by its decode count:

| Alternative | Result | Source |
|---|---|---|
| Plain word count (H005) | 448/763 | `results/M1_report.md` §3 |
| Plain count with hyphenated words split (H006) | 604/763; 738 with the printed markers | `results/M1_report.md` §3 |
| "self-evident" counted as one word (H007) | rejected | `results/M1_report.md` §3 |
| A copy reading "inalienable" at word 95 (H008) | rejected: B2 uses 95 for *u* three times | `results/M1_report.md` §3 |
| About 23 encoder errors (H009) | rejected: there are 4 slips | `results/M1_report.md` §3 |
| 811 → y and 1005 → x come from some printing's count (H010) | no printing explains them, so they are Beale's own conventions | `results/doi_printings.md` |

- 33 of the printings read in M8.6 decode B2 at 759/763 with the same four misses. The text B2 was encoded from is the ordinary 19th-century text, printed from 1800 at the latest to 1883 (`results/doi_printings.md`).
- B2 was not encoded from the pamphlet's own printed DoI (H210, evidence against). The pamphlet's numbering gives 751 or 747, and its best possible numbering gives 756. It also prints "inalienable" (`results/doi_printings.md`).

**Remaining gaps.** None in this family.

## 3. DoI variants

**Bottom line.** No reading of the Declaration turns B1, B1 part 1, B1 part 2 or B3 into language.

**Band and coverage.** 21 closed, 1 evidence against (H018), 2 too weak to decide (H019, H031).
- **M8.31, H246: the DoI recounted from a restart word** (Carl Nelson's 1970 test, from 994 "sexes" and 822 "fundamentally" in Hart's renumbering): every restart word under Beale's, the plain and Hart's numbering and the letter stream, forwards and backwards, wrapping or not, 110 variants. No cell crosses its threshold (best B1 T 3.07 against 3.92, family-wise p 0.13); power 1.00 for B1, B1 part 2 and B3: **closed** (`results/nelson_replication.md`).
- **M5 sweep.** 69 ways of reading letters off the DoI, each with 6 second layers. B1 and B3 sit at the shuffled null (|z| ≤ 2.5, against 10 shuffled copies; no family-wise threshold, and one planted control per layer at B2's length). Their best score is about −6.4 without the substitution layer, against −4.15 for English (`results/M5_report.md` §1, §2b).
- **Seven M8.3 families** (H024–H030): above-range nulls or wrap-around, decimation, Baconian bits, positional nulls, periodic additives, progressive additives, and page or line counting on the 1885 layout. Each was run under Beale's numbering and the plain count.
  - All 28 (family, cipher) cells lie inside their shuffled nulls: family-wise p 0.11–0.995, median 0.48.
  - Control power at α = 0.01 is 85–100%, and 100% in most cells.
  - B2 comes back (94–99.5% of its letters) under all 25 re-encodings (`results/doi_closure.md`).
- **DoI-based rows added later** (`results/doi_closure.md`, Part 2):

  | Row | Result | Power |
  |---|---|---|
  | H232a, relative addressing on the DoI | p = 0.31–0.75 | 1.0 |
  | H233, running key over the DoI decode (16 key streams) | p = 0.38–0.99 | 1.0 |
  | H234, the papers keying each other | p = 0.04–0.81; the lowest is a noise-level B3 decode | 1.0 |

- **A separately hand-numbered DoI with its own slips** (H018, H019): **B3 is evidence against and B1 part 2 is too weak to decide.** Planted keys at the Declaration's slip rate (0.062) are flagged once refined 0.93 of the time for B3 and 0.82 for B1 part 2, but they are also claimable (flagged and passing the held-out-halves check A2) only 0.57 of the time for B3 (34 of 60, Wilson 0.44–0.68) and 0.20 for B1 part 2 (12 of 60, 0.12–0.32). Every key the scan flags outright passes A2; the refinement-only keys pass in 12 of 34 (B3) and 5 of 42 (B1 part 2). Clean keys are claimed every time; with 3% slips the rates are 0.75 and 0.42. The best gains are 2.70 against a threshold of 2.81 (B3) and 1.43 against 2.19 (B1 part 2) (`results/claim_once_refined.md`, M8.54; `results/M7_report.md` §9). H089 (word-initial tests refined with Beale-style slips, top 20 starts) falls to too weak to decide for the same reason.
- **Other languages on the DoI** (H021) are closed. Power is 1.0; the best z is 3.32 (B1), 3.13 (B1 part 2) and 2.70 (B3) (`results/other_languages.md` §2).
- **Further classical layers on the DoI decode** (H031) are closed for ciphertext autokey, Hill 2×2, rail fence, keyed routes and plaintext autokey with k 8–20 (power 0.90–1.00).
  - Plaintext autokey with k 1–7 is evidence against (power 0.67–0.83).
  - Playfair is too weak (power 0.27–0.37), because the annealer solves clean Playfair only about half the time.
  - B1 crossed its threshold on plaintext autokey, then failed the held-out halves check (halves z 1.98 and 2.14, against 3.0). It is logged as an A2 failure (`results/closures_m816.md`, H031).

**Key evidence.** `results/doi_closure.md`, `results/M5_report.md`, `results/closures_m816.md`.

**Remaining gaps.**
- **H014 (closed, M8.27).** M5's general simple-substitution layer now has its planted control: English encoded through a random one of the 69 variants and a random letter permutation was found 40 of 40 times for B1 and B3 (and 30 of 30 for B1 part 2) at the frozen family-wise threshold (−4.757, −4.805, −4.594 from 100 shuffled nulls each). The real best scores, −4.86 (B1), −4.83 (B3) and −4.69 (B1 part 2), stay below it (B3 is the closest, p = 0.03). Not covered: slips inside the substituted text, B1 part 1 alone (`results/substitution_control.md`).
- **Playfair** remains too weak (a sub-band of H031).

## 4. Number-to-letter rules

**Bottom line.** No simple arithmetic rule turns the numbers into letters: modulus, digit rules, floor(n/k), increments or Polybius squares. Each rule is followed by a substitution solve. No signal survives the drift-matched nulls (`results/number_maps.md`).

**Band and coverage.** 12 closed, 3 evidence against, 6 too weak to decide.
- **α for this family.** The original battery's threshold was the 95th percentile of 24 shuffles, with 10 planted controls per cell (α = 0.05). M8.51 (`results/reband_alpha01.md`) re-banded it at the rule's 0.01 with 200 shuffles and 20 controls per cell for 37 of the 50 rules: T99 is 3.96 (B3), 4.48 (B1) and 3.94 (B1 part 2), every closed row stays closed by point estimate, and none moves except H046 (2 of 10 controls, now too weak). M8.66 (`results/gaps.md`) reran the other 13 rules at the same design (T99 3.925 for B3, 4.195 for B1, 3.845 for B1 part 2): only H049 moves (evidence against to too weak to decide). A closure is *supported* (Wilson lower bound at or above 0.80) only where all 20 controls pass; cells at 18 of 20 or 16 of 20 are closed but unsupported. All 50 rules now have a 200-shuffle null and 20 controls per cell (M8.66 reran the last 13: `firstlast`, `stream2o0`, `stream2o1`, `stream3o0`, `stream3o1`, `div2` to `div9`). No real cipher reaches 0.01 under any rule (smallest corrected p 0.015, B1 part 2 n mod 20); the old "floor of 0.04" was the arithmetic of 24 shuffles.
- Closed rows have power 0.80–1.00 at α = 0.01: n mod m (m = 20–40 and 52), Caesar or affine on n mod 24/25/26, digit sum and digital root, digit regrouping in pairs, reversed digits, floor(n/k) for most k, increments, and Polybius (by a fit argument).
- **Evidence against** (power 0.50–0.55 at α = 0.01; H035 is 16 of 20 = 0.80, on the cutoff, and is kept at evidence against):

  | Row | Cipher | Rule |
  |---|---|---|
  | H035 | B1 part 2 | n mod 10 |
  | H040 | B1 part 2 | digit pairs |
  | H044 | B3 | floor(n/2) |
  
- The battery's nearest miss is B1 digit triples at offset 1, z +3.16. It is solver overfitting: drift-null decodes reach the same score (H041).

**Remaining gaps (too weak).**

| Row | Cipher | Rule | Power |
|---|---|---|---|
| H037 | B1 part 2 | n mod 100 | 0.2 |
| H041 | all | digit triples | 0.0, the solver overfits |
| H049 | B1 part 2 | floor(n/k), k = 8–9 | 0.45–0.60 (M8.66: div9 9 of 20, Wilson 0.26–0.66; div8 12 of 20) |
| H046, H047 | B1 | floor(n/k), k = 2–5 | 0.25–0.50 (H046: 5 of 20 at k = 4, 10 of 20 at k = 5), 0.00–0.05 (H047) |
| H050 | B1 part 2 | floor(n/k), k = 2–7 | 0.0–0.2 |

The unicity table shows that n mod 100 with a free substitution has a longer unicity distance than B1 part 2 (314 numbers). B1 part 2 sits at about that distance, so a longer search is unlikely to settle it.

## 5. Other key classes and codes

**Bottom line.** None of these codes fits: alphabetical keys, codebooks, nomenclators, numbered alphabets, telegraph codes, page.line.word triples, one-part word codes, checkerboards, null or separator schemes. One genuine scheme survives its pre-registered test: an encoder that deliberately never repeats a number pair (H064).

**Band and coverage.** 10 closed, 1 evidence against (H063), 1 not excluded (H064), 1 untestable (H065).
- **Alphabetical key, one section** (H053, closed): 36 of 36 English controls score above every real cipher (`results/M7_report.md` §23). That is a comparison of raw scores on 12 controls per shape, not a control rate at a threshold.
- **Alphabetical key in 2–4 sections** (H054, closed): power 100% at 2–3 sections and 85–95% at 4 (17–19 of 20 controls; the report's conservative variant gives 50% for B1 part 2 at 4 sections). Every real cipher sits inside its own shuffled null, at z −2.6 to +1.5 against a threshold of 5.0 (`results/closure_extra.md` (a)).
- **Nomenclators and syllabaries** (H057).
  - **B3: closed.** No design reaches B3's strict reuse tier, its step tier or any combined tier: 0 of 2,000 replicates at the best setting. Power is 88–100%.
  - **B1 part 2: evidence against.** The exclusion rests on where its numbers lie on the table. Frequency-ordered tables and tables under 1,000 codes were not simulated (`results/closure_extra.md` (b)).
- **Whole-word codebooks** (H055, H056) are closed (`results/M7_report.md` §18).
- **Numbered alphabets, telegraph codes, page.line.word triples and Culper-type codes** (H058–H061) are closed by range or distribution arguments (`reports/Lessons from similar cipher cases.md`).
- **Straddling checkerboard** (H062) is closed: power 1.0, every real T below threshold.
- **Nulls or separators** (H063) are closed, except the word-spacing part on B3, which is evidence against (power 0.58) (`results/closures_m816.md`).
- **Pair-avoiding genuine encoder** (H064, not excluded). Its two generic-key variants pass the joint held-out check (p 0.11 and 0.26). Its two DoI-key variants sit on the 0.01 line: a run of 2,000 replicates gave 0.017 on 2026-12-04 and 0 when redrawn on the corrected numbering, and 40,000 replicates give 0.024 and 0.051 (`beale.m816_h064_tail`, post hoc), so they pass narrowly. Power to reject fabricator-like data is 0.59–0.99.
  - It matches B3's 2 repeated pairs, predicting 5–7 ± 4–6.
  - It misses B3's coverage of 1–99 in three of its four variants: p < 0.001 (DoI scanner, DoI table) and 0.008 (generic scanner). The generic table variant is marginal at p 0.058.
  - It also misses the x10–x19 crowding (p ≤ 0.002), but so does every model, the fabricator included, so the crowding does not separate the two (`results/closures_m816.md`, H064; ledger H064).

**Remaining gaps.**
- **H064.** The counter-model survives. Coverage of 1–99, not the pair count, is the remaining reuse evidence against it.
- **H065 (untestable).** A key that survives nowhere, such as a privately numbered copy or a manuscript, is bounded only by the coverage estimate in §6.

## 6. Key search

**Bottom line.** No key for B1, B1 part 2 or B3 is in any text searched. Every alarm is explained: non-English baselines, tagged artifacts such as indexes, lists and tables, or a failed held-out check.

**Band and coverage.** 21 closed, 15 evidence against, 47 too weak to decide, 12 done (H241, H242, H267, H268, H270, H272, H273, H276, H278, H279, H284, H289).
- **The period sources of December 2026: no key** (H248–H253, H262, H271; M8.33–M8.37, M8.44, M8.53). All are scanned text, mostly uncorrected OCR, so power was measured with keys numbered on a clean copy and searched in the scanned one. Every ledger row is too weak to decide, because B1 and B1 part 2 have almost no power on OCR text; the B3 results are stated per source.
  - **Bulk OCR books of the Library of Congress and the British Library, dated 1885 or earlier** (H248, H249; M8.33; `results/bulk_books.md`): 66,358 English books, 4.96 billion words (7,932 books dated 1822 or earlier, 58,426 of 1823–1885), scanned for word-count, letter-count and alphabet-walk keys under both hyphen conventions, with the OCR-tolerant matcher on each book's top three starts and as a strided pass for B3. Thresholds and control power were frozen first (63b81c2). Power for B3 is 0.71 over all strata (0.34 without the matcher), 0.01 for B1 and 0.08 for B1 part 2. B3 is **closed** in three of twelve strata, each the highest third of OCR quality (Library of Congress to 1822 and 1823–1885, British Library 1823–1885; power 0.80–0.81, at the rule's edge), and **evidence against** in the other nine (0.50–0.76); B1 and B1 part 2 are **too weak to decide** everywhere. One value crossed a threshold: Schrevelius' Greek and English lexicon (1853), matcher z_ref 12.88 against 12.32 for B3. Its decode is not English and it fails the held-out-halves check (z −0.2 and −2.2 against 3.0), so it is logged as a crossing that fails A2. Books dated 1886 or later, non-English books and books under 975 words were not scanned.
  - **Stride-60 pass over the 1823–1885 bulk books for B3** (H281; M8.63; `results/stride60.md`): 48,151 books of 10,000 words or more, 74.9 million windows, the refine step ported to the GPU behind a parity gate. Threshold rz 9.913 frozen first (347beae); none of the books reaches it (largest 8.14, not English). B3 **evidence against** for this period, with natural-control power 0.79 (Wilson 0.761–0.816), just under the closed line; this raises the stride-300 figure of 0.72.
  - **Clean copies of those books already scanned** (H302 part A; M8.84; `results/clean_bulk.md`): 3,444 of the bulk books of 1823–1885 have a Gutenberg or Wikisource copy of the same text (5-word containment ≥ 0.5, plan frozen first, 394f600). Every one of those copies was read by its own scan, and none gave a hit beyond two B3 alphabet walks already explained as artifacts. That is 7.1% (6.8–7.3%) of the 48,164 books in M8.63's family. Crediting them moves B3 power from 0.784 to 0.794 (0.722–0.850), still **evidence against**, and B1 part 2 from 0.046 to 0.098, still **too weak to decide**. No stratum changes band. A fresh scan of 55 second Internet Archive scans of Virginia books (part B, thresholds frozen first, 2ae806a) finds no key in any of 12 cells; those scans are barely cleaner than the bulk copies (cleaner in 29 of 55), so B3 stays **evidence against** (planted-control power 0.64) and B1 part 2 **too weak to decide** (0.44). The row is too weak to decide by its lowest part.
  - **Follow-ups on the OCR-limited sources, December 2026: no key, no band moved by a find.** B1 part 2 in the bulk-book scans with a noise-tolerant statistic (H280; M8.62; `results/b1p2_ocr.md`): planted-key power 0.36, below the 0.50 gate, so the real cipher was not scored; too weak to decide. Starting its refinement from the first stage's drift path, or refining 64 peaks instead of 16 (H299; M8.81; `results/b1p2_stage1.md`), lifts that power only to 0.45 (0.40–0.50), still below the gate; the real cipher was not scored, and the band stays too weak to decide. Alexandria and Petersburg newspapers with word repair and a column-resyncing matcher (H282; M8.64; `results/news_repair.md`): power 0.065, gate not met; too weak to decide. Margin notes of Hening and the Statutes at Large counted in, and the Psalter as a key text from the 1928 wording (H283; M8.65; `results/sidenotes.md`) and from the 1795 and 1845 printings (H290; M8.72; `results/psalter_pdfs.md`): nothing reaches a frozen threshold; Cipher 3 is evidence against only for half-verse and verse initials and the sliding word count in the Psalter, and every other cell is too weak to decide. The period-corpora pass re-refined from the top 3,000 documents or every English one (H285; M8.67; `results/longer_shortlist.md`): claim power at Beale's slip rate rises only from 0.49 to 0.51 for Cipher 3; no candidate past rank 300. Refining several starts per document or refitting slips per half does not raise it either (H287; M8.69; `results/start_rule.md`; best 0.51 against a 0.60 gate, real pass not run); the loss is that the encoder's stream is the best stream in only about two thirds of plants. Refining every distinct stream (H291; M8.73; `results/all_streams.md`) lifts Cipher 3 to 0.58 (0.55–0.61) at Beale's slip rate, still under the 0.60 gate, and Cipher 1 part 2 stays at 0.12: no real pass, no change to a band. A slip-tolerant lattice scan (H292; M8.74; `results/slip_scan.md`) puts a candidate near the true start in 87% (Cipher 3) and 84% (Cipher 1 part 2) of slipped plants and lifts claim power at Beale's rate to 0.62 (0.59–0.65, evidence against) for Cipher 3 and 0.20 (too weak to decide) for Cipher 1 part 2; its real pass over 10,750 English documents flagged nothing (best 6.88 against a threshold of 7.87 for Cipher 3, 6.54 against 7.38 for Cipher 1 part 2); the frozen rule A2 is the bottleneck. A held-out-halves check built for slips (H293; M8.75; `results/slip_a2.md`) lifts claim power at Beale's rate to 0.82 (0.79–0.84) for Cipher 3 and 0.37 for Cipher 1 part 2 at the same false pass rate as A2, and the top five real documents per cipher fail both checks; the check was adopted as Amendment 3 to A2 (2026-12-08, for hypotheses not yet scored). At 0.815 Cipher 3 sits at the line between evidence against and closed (the lower bound is 0.79), and the rows keep their lowest-cell band. Re-applying the check to the earlier pipelines (H294; M8.76; `results/reband_a2.md`) raises their Cipher 3 claim power by only 0.01–0.07 (0.50 to 0.65 at Beale's rate) and changes no band of a pipeline with a real pass: those pipelines are limited by how many slipped keys they flag, not by A2. The every-stream pipeline's real pass, run once the check cleared its gate (H295; M8.77; `results/all_streams_real.md`), scored every stream of 10,667 (Cipher 3) and 9,920 (Cipher 1 part 2) English documents and flagged none: the largest gain was 2.7 (Cipher 3) and 2.3 (Cipher 1 part 2) against thresholds of 3.8 to 4.3, and the bands stay at Cipher 3 evidence against (0.65) and Cipher 1 part 2 too weak to decide (0.17).
  - **American Stories newspaper articles, 1815–1825 and 1880–1886** (H250; M8.34; `results/american_stories.md`): B3 evidence against, weakly, for 9,844 articles of 1815–25 (power 0.62) and 65,096 of 1880–86; too weak to decide for the rest. B1 and B1 part 2 cannot be scanned article by article.
  - **American Stories read page by page, 1815–1825** (H298; M8.80; `results/as_pages.md`): 28,284 pages joined in column order (validated against Chronicling America's ALTO order on held-out pages), which raises start-word coverage to 76% for B3 and 33% for B1 and B1 part 2. No page keys any of them. Too weak to decide for all: at 6–8% OCR error over 3.5 million windows, a planted B3 key clears the threshold 22% of the time and a B1 key at most 4%.
  - **English Wikisource** (H251; M8.35; `results/wikisource_scan.md`), 43,228 texts: B3 and B1 part 2 closed for a key numbered exactly on the Wikisource text and for line-initial keys; too weak to decide with Beale's slips and edition drift (B3 0.285). B2 is recovered from only 12 of the 24 whole copies of the Declaration there.
  - **76 named period works from the Internet Archive** (H252; M8.36; `results/period_targets.md`, `results/period_targets_ocr.md`): household and school staples, devotional books, *Niles' Weekly Register*, Virginia statutes, western travel, the *Southern Historical Society Papers*. B3 evidence against in four of six groups with the OCR-tolerant matcher (0.65–0.80); B1 (0.37) and B1 part 2 (0.01) too weak to decide.
  - **Web-hosted period texts** (H253; M8.37; `results/period_web.md`), 1,471 texts, 67.4 M words: B3 closed for the hand-keyed Hening statutes, the 1789 prayer book and the *Dispatch* (power 0.92–0.93, at simulated edition drift), evidence against for Watts and the four OCR sources (0.75–0.89); B1 evidence against or too weak (0.44–0.75); B1 part 2 too weak to decide in seven of nine rows.
  - **Virginia and Alexandria imprints of 1801–1822** (H262; M8.44; `results/virginia_imprints.md`), 2,396 texts, 46.0 M words: B3 evidence against for the books (0.73–0.92), closed for the 27 items with OCR error of 1.25% or less; session laws and the 2,213 newspaper issues too weak to decide (0.17 or less: the newspaper text reads across columns); B1 part 2 too weak to decide. Five B1 crossings of a threshold frozen too low fail A2.
  - **The rest of the Internet Archive's American books and pamphlets of 1801–1822** (H300; M8.82; `results/ia_rest.md`), 7,913 texts, 861.7 M words, about nineteen times M8.44's: no find. B3 evidence against in all three scanner groups (0.58–0.92), closed for the low-error items of the National Library of Medicine and other library scans (0.97, 0.91); B1 part 2 too weak to decide (0.28 or less); B1 too weak to decide. Five matcher crossings fail A2 and four alphabet walks in list texts fail A4; a shuffled cipher crossed as often as the real ones, so the bands are read at higher thresholds too, and none moves for B3.
  - **The Internet Archive's US serials and other US items of 1801–1822** (H304; M8.86; `results/ia_t2.md`), 5,740 texts, 1,016.3 M words (periodicals, almanacs, registers, Congressional Serial Set volumes): no find. Thresholds were set higher than M8.82's by a null run over every scan unit before the freeze (rz 10.08 B3, 14.13 B1 part 2, 11.86 B1), so power is lower: B3 evidence against for the National Library of Medicine scans (0.57) and the low-error items of the other library scans (0.65), too weak to decide for Google Books (0.25) and the other library scans as a whole (0.48); B1 part 2 and B1 too weak to decide (0.05 or less). No matcher unit reaches a threshold; five alphabet walks in four indexes and alphabetical lists fail A4. The row is too weak to decide by its lowest part.
  - **The same newspapers read in column order** (H271; M8.53; `results/news_columns.md`): a column reader built from the archive's word boxes restores much of the order (longest in-order stretch 1,473 words against 691), but a planted B3 key is found in 4 of 200 held-out trials (0.02). The gate of 0.50 was not met, no cipher was scored, and the newspapers stay untested: too weak to decide.
  - **The same newspapers re-read from the page images** (H301; M8.83; `results/news_reocr.md`): the archive's text is itself tesseract OCR, and a fresh tesseract pass on 22 issues is no better (7.8 against 8.1 errors per 100 words). At that rate a planted B3 key would be found 9% of the time against the 50% gate, so no bulk fetch was made: too weak to decide. Only a different reader could change this, and two do on a sample (H303; M8.85; `results/news_reader.md`): Apple Vision, built into macOS, makes 4.1 errors per 100 words but rarely misreads a first letter, and projects a planted B3 key found 68% of the time; Claude reading the images projects 92%. Apple Vision then re-read every issue (next item).
  - **The same newspapers read again with Apple Vision** (H303; M8.85; `results/news_reader.md`, `results/news_reader_p2.md`): all 2,213 issues re-read from the page images in column order, at 3.0 errors per 100 words against the archive's 7.4. No find: no score reached the thresholds frozen first (rz 7.831 B3, 6.752 B1 part 2, 7.031 B1). Too weak to decide: a key planted in a reprinted text in these papers is found 32% of the time for B3 (68% in simulated text), 15% for B1 and under 1% for B1 part 2. A cleaner reader (Claude vision measured 1.4 errors per 100 words on a small sample, but would send the images out) is what could move these bands.
  - **Coverage** (`results/bulk_books.md`, "Coverage estimate redone"): of M8.13's 741 sampled catalog records, 104 (14%) are now held in the same printing by the two bulk collections; in the US frames the Library of Congress alone holds 20% of the 1801–1822 records and 24% of 1823–1885, against 2.6–5.2% and 7.5–8.8% for the Gutenberg scan. Virginia's own printing stays nearly uncovered: 3 of 271 sampled imprints. The matches were made from catalog data and not read by hand. After M8.82, 174 of the 264 sampled US records of 1801–1822 (66%) are searched as scans, up from 53 (20%) (`results/coverage_after_m882.md`); the sample comes from the Internet Archive's own catalog, the source of M8.82's texts, so the share of all surviving American books is lower and not measured.
- **M8.32, the books Virginia booksellers advertised in 1816–22** (Carl Nelson's key-source idea, rebuilt from the held Richmond newspaper ads: 136 works, ad recall 0.79) plus Nelson's named texts not held before (`results/bookseller_keys.md`). 154 Internet Archive texts, 24.3M words, scanned against thresholds frozen first: no score reached any threshold. With realistic OCR and Beale-style slips, power for B3 is 0.33 (Nelson's texts), 0.49 (advertised books) and 0.53 (the *Edinburgh* and *Quarterly Review*), and at most 0.14 for B1 and B1 part 2: **evidence against** for B3 in the Reviews, **too weak to decide** elsewhere (H244, H247). *The American Star* (Cottom, 1817) is not online and stays untested.
- **Carl Hammer's Magna Carta keys (1970): no key** (H255, M8.38; H258, M8.40; H261, M8.43; H265, M8.47; H266, M8.48; `results/hammer_replication.md`, `results/stubbs_select_charters.md`, `results/statutes_realm_v1.md`, `results/stubbs_early.md`, `results/stubbs_1870.md`). The held editions (McKechnie's Latin 1215 and 1217 texts, two English 1215 translations) are closed (power 1.00). Stubbs's *Select Charters*, scanned whole and by Hammer's four methods at each copy's measured OCR error, has no key in the 1st edition (1870), the 4th (1881) or the 9th (1913; his pages 284, 292 and 350 fit only this one). The charters' wording is the same in all three, and in the 2nd-edition text of 1874 (compared, not scanned: `results/stubbs_1874_drift.md`). For the 1870 text, the cleanest scan (two independent copies): evidence against for B3 (word-count keys 93%, letter-count 76%) and B1 (90%, 56%), too weak to decide for B1 part 2 (59%, 39%); Hammer's own keytexts as printed in 1870 are closed for all three ciphers (91%, 83%, 88%). One alphabet-walk statistic for B1 part 2 crossed its threshold in the Vienna copy (z 6.00 against 5.97) and failed A5: the Munich copy of the same page gives 5.90. For the 1881 text: evidence against for B3 (word-count keys 84%, letter-count 73%) and B1 (75%, 51%), too weak to decide for B1 part 2 (61%, 31%); Hammer's own keytexts as printed in 1881 are closed for B3 (82%) and evidence against for B1 and B1 part 2 (79%). *The Statutes of the Realm*, vol. I (1810), whose OCR interleaves the Latin and English columns and is three to four times noisier, has no key: evidence against for B3 (word 87%, letter 52%), too weak to decide for B1 (49%, 28%) and B1 part 2 (21%, 14%). It holds the 1225 charter in English, but in its own translation; Hammer's Britannica preamble and Swindler's English versions are in copyright and not held.
- **M8.31, Carl Nelson's key tests (1970–72) replicated** (`results/nelson_replication.md`). Every Nelson text the project holds was already in the full scans and is closed (power 1.00 with 10% of numbers replaced). Jefferson's Rector's report of 29 Nov 1821, the text behind his Attachment IV, is **closed** from every start and rotation (H245, power 1.00). His 200–300-word samples were long enough to find a key that started at the sample's first word; each of his tests excluded one start word. His "English-like vowels" from the −1 rotation are what an unrelated text gives about 10% of the time.

**What the power figures mean** (`results/methods_audit.md` §3).
- Most are power to be *flagged* (z ≥ 7.0 or the gain threshold). Power to be *claimed* (flagged and then passing the held-out-halves check, A2) was measured in M8.50 (`results/power_to_claim.md`): the same as power to flag for a clean key counted on the scanned copy (1.00), and lower once slips or a period edition are involved. B3 with Beale's slips on the scanned copy, hiding prose: 0.75 flagged, 0.61 claimed; B1 part 2: 0.36 and 0.17. Period edition, name list, slips: 0.44 and 0.31 (B3), 0.07 and 0.02 (B1 part 2). Moved bands, all slipped-key or period-edition cells: B3 clean on a period edition with prose (0.81 flagged, 0.76 claimed) is evidence against, not closed; five evidence-against cells are too weak. The rows that rest on clean keys on the scanned copy (H071–H074, H081, H082, H093, H094) do not move. These claim rates are upper bounds for a find, since A3 and A5–A7 were not run on the planted keys.
- z ≥ 7.0 was set for about 24 million starts (`results/M6_report.md`; the count stated at the time, where the 97-text search held about 14.4 million starts per target and 43 million over its three targets). Over the later, larger passes it is not family-wise 0.01; `results/letter_scan.md` and `results/corpus_passes2.md` give their own figures. A hit at 7.0 could not stand as a find on A1 alone.
- The slip-refinement gain threshold of 3.71 (B3) and 3.59 (B1 part 2) misfires in books under 20,000 words (`results/blind_challenge.md`). M8.52 (`results/gain_by_size.md`) fitted it by book size at family-wise 0.01: B3 6.51 / 4.55 / 3.87 and B1 part 2 5.50 / 4.10 / 3.55 for books under 1,000 starts, up to 20,000 words and larger. No stored candidate passes them, so "no candidate" stands; for books of 20,000 words or more the values differ from the pooled ones by under 0.2. The K = 0 shortlist counted 21,390 B3 and 20,634 B1 part 2 candidates that were not refined at first. M8.55 (`results/unrefined_shortlist.md`) refined all but 18 per target and scored them against the same thresholds: the best gains are 0.43–0.63 of the threshold in every size stratum and none passes, so the refinement result now covers 99.995% of the shortlist.
- Several rates rest on 10–60 controls, so their intervals cross a band edge: 0.70 on 60 is 0.57–0.80, and 7/10 is 0.40–0.89.

| Corpus and reading | Rows | Coverage | Power (planted controls) | Band | Source |
|---|---|---|---|---|---|
| Gutenberg, word initials, both hyphen conventions | H071–H074 | 61,379 of 63,536 English ids (plus ~12,000 non-English pg-en books); 2,957 hits, all explained; English-stream books' best B3 z 6.7 against 7.0 | 1.00 for clean keys (60 synthetic keys); keys with ≥ 70% correct numbering reach z ≳ 7 | closed (B3, B1 part 2); evidence against for whole B1 (H075, H076) | `results/scan_triage.md`; `results/M6_report.md` |
| Complete re-fetched copies of mirror-only and sedthh-only books | H099, H100 | 10,133 books; 405 of them had been scanned truncated | as above | closed | `results/corpus_passes2.md`; `results/scan_triage.md` |
| Letter count (n-th letter) | H081, H082 | 70,375 books, ≈ 2.2 × 10¹⁰ starts per target; 2 hits, both artifacts | 60/60 clean; 82% (B3) and 85% (B1 part 2) with one slip | closed for keys with ≤ 1 slip | `results/letter_scan.md` |
| Numerals and "&" counted as words | H090 | 73,293 books recorded; 54,630 + 6,396 rescanned; 1,404 hits, none a key | 1.00 at ≥ 1 numeral per 500 words | closed | `results/reading_rules.md` (d) |
| Slip-tolerant refinement, 300-candidate shortlist | H084, H085 | both candidate lists; 0 flagged | 0.52 (B3), 0.22 (B1 part 2) end to end | evidence against (B3); too weak (B1 part 2) | `results/drift_refine.md`; `results/scan_triage.md` |
| Slip-tolerant refinement, every book's top 3 starts | H086, H087 | 348,383 (B3) and 340,819 (B1 part 2) candidates; 0 flagged for B3; 5 degenerate B1 part 2 flags rejected | 0.70 (B3), 0.37 (B1 part 2) flagged; 0.57 and 0.18 claimed (M8.50) | evidence against (B3) for a key counted on the scanned copy, too weak on a period edition (ledger H086); too weak (B1 part 2) | `results/scan_triage.md` §3; `results/power_to_claim.md`; `results/gain_by_size.md` |
| Other reading rules in unknown books | H102–H109, H232b | 84,641 texts | 1.00: backwards, letter-count variants, elisions, B1 hyphen convention, relative addressing. 0.95–1.00: Spanish, French, German, Italian, Dutch. 1.00: second letter. 0.90: verse | closed for those | `results/corpus_passes2.md` |
| (the same pass, weaker sub-cases) | H103, H105, H108, H102 | as above | 0.70–0.80: B3 in thirds. 0.65: paragraphs. 0.45: sentences. 0.35: Latin. 0.03: last letter. 0.00: 103-number segments | evidence against or too weak by sub-case; each row is banded at its lowest part (H105: verse lines closed at 0.90, paragraphs evidence against at 0.65, sentences too weak at 0.45, so too weak to decide) | `results/corpus_passes2.md` |
| Keys inside the story | H088, H089 (too weak to decide since M8.54), H091 | the pamphlet prose, the narrator, Morriss, each letter, B2's plaintext; the printed pages under 18 layout rules | 1,080/1,080 on the printed pages | closed | `results/M7_report.md` §16; `results/reading_rules.md` (c) |
| DoI printings read on into each volume | H092, H230 | 119 volumes, 29.3 M words, both date tiers (1776–1825 and 1826–1885) | B3 7/10, B1 part 2 1/10 at each volume's OCR noise | evidence against (B3); too weak (B1 part 2); both rows are banded at their lowest part, too weak to decide | `results/doi_printings.md` |
| Period corpora | H093–H095, H097 | Evans-TCP, ECCO-TCP, DocSouth, Wright American Fiction, KJV, targeted Internet Archive items: 10,945 documents, 449 M words, 3 hyphen conventions; 0 hits; best English z 6.84 | DoI control 10/10 in real Evans files (B2 on the DoI, 763 numbers). M8.57 planted 7,200 B3- and B1-part-2-shaped keys: claim power 1.00 with no slips; with slips B3 0.70 (rate 0.03) and 0.49 (0.062), B1 part 2 0.39 and 0.15 | closed for keys numbered without slips on the scanned copy; with Beale-like slips evidence against for B3 (0.70 at a slip rate of 0.03; at Beale's 0.062, 0.49 in this pass, 0.62 with M8.74's lattice scan and 0.65 with M8.77's every-stream pass, whose real passes flagged nothing) and too weak for B1 part 2 (0.39 at 0.03; 0.15–0.20 at 0.062); the 1,655 uncorrected-OCR Wright volumes too weak (power 0.02; `results/edition_drift.md`), so H094 is banded at its lowest part, too weak to decide; H095 likewise, because its 61 targeted Internet Archive documents are uncorrected OCR with no control of their own (its KJV verse and restart rules stay closed) | `results/period_corpora.md`; `results/period_planted.md`; `results/slip_scan.md`; `results/all_streams_real.md` |
| Virginia newspapers 1815–25 and 1880–86 (B3 only) | H096, H098 | 48,069 pages, ≈ 4.8 M windows; 0 candidates | 0.85 at 1% OCR error, 0.28 at 5% | by title-year: 8 closed, 90 evidence against, 48 too weak; Lynchburg *Virginian* 1822–25 too weak (OCR 5.8–7.1%, power 0.15–0.45); both rows are banded at their lowest part, too weak to decide | `results/newspapers.md` |
| Alphabet-walk source of a fabrication | H070, H077–H080 | the same Gutenberg scan, both conventions | DoI found at the exact start, z 9.3 and 10.0 | evidence against: every hit is a list (glossaries, indexes) | `results/scan_triage.md` |
| Numbers copied from printed numerals | H231 | 64,403 books, 128,806 tests; longest alignment 11 numbers, against 31 required | 1.00 for copied runs of ≥ 40 numbers | closed for runs ≥ 40; evidence against at the minimum length; the row is banded at its lowest part, evidence against | `results/reading_rules.md` |
| Keys with printed item numbers | H235 | 518 item runs in 412 books, Roget's Thesaurus included | 1.00 (80/80) | closed | `results/reading_rules.md` |

**How much of the plausible key space this covers** (`results/coverage_estimate.md`):

| Group | Covered | 95% interval or bound |
|---|---|---|
| Most-reprinted books first published in the US by 1822 (Hackett's list) | 12 whole + 3 partial of 15, i.e. 80–100% | 55–100% |
| US books of 1801–1822 surviving in research libraries | 2.6–5.2% | 1.0–10% |
| Virginia imprints of 1800–1820 | 0 of 200 sampled | upper bound 1.9% |
| *Searched as machine-read scans (OCR power applies):* US books of 1801–1822, sample from the Internet Archive's catalog (`results/coverage_after_m882.md`) | 174 of 264 (66%) | 60–71%; overstates all surviving books |
| *Searched as scans:* Virginia imprints of 1800–1820 (`results/bulk_books.md`, `results/virginia_imprints.md`) | 10 of 200 | 2.7–9.0% |
| Household staples (spellers, readers and the like) | 48–60% | 30–77% |
| For an author of about 1885: US books of 1823–1885 | 7.5–8.8% | 4.4–14% |
| Virginia imprints of 1823–1885 | 1.7–3.4% | 0.3–12% |
| Hackett's 67 best sellers of 1823–1885 | 84–97% | 73–99% |

**Reading.** The searched books almost certainly hold no carefully numbered key for B3 or B1 part 2 counted on the copies we scanned. A key numbered with Beale's own rate of slips on the scanned copy, hiding prose, is found 0.70–0.75 (B3) and 0.37 (B1 part 2); counted on a period edition and hiding a name list, 0.44 and 0.07 pooled over editions to 1885 (0.32 with M8.22's slip-proof search): too weak to decide for both (`results/edition_drift.md`; blind test `results/blind_challenge.md`). Those figures rise steeply with the edition's date (`results/drift_by_period.md`): for B3 about 0.3 for editions printed before 1800 (0.30 to 1799, 0.37 to 1849 on M8.70's 114 pairs) and about 0.6 from 1850, for B1 part 2 0.03–0.04 until 1850; the 1800–1849 row alone now rests on 50 primary keyed pairs (M8.58 added six, `results/pairs_1800_1830.md`; M8.68 added 14 more from Wikisource, `results/pairs_more.md`; M8.70 added 19 more, `results/pairs_phase3.md`; the M8.68 pairs drift more, median 0.048 events per 10 words against 0.006 for the old 11, the M8.70 pairs 0.034): B3 0.46 in one arm, straddling the 0.50 edge, and 0.42 in the other, too weak to decide, a band it cannot carry alone (about 242 pairs of this kind would be needed to settle the first arm), and B1 part 2 0.05–0.06, too weak to decide; so the rate for a book printed near 1822 is bracketed, not pinned down. As keys claimed rather than flagged, the pooled period-edition cell is 0.31 and 0.02 (`results/power_to_claim.md`). Beyond the scanned books, "no key" means little: local Virginia printing and the long tail of what was printed are barely covered.

**Remaining gaps.**

| Row | Gap | Status |
|---|---|---|
| H083 | Alphabet walk on books' letter streams (M8.19): no key; closed for B3 (power 0.985), evidence against for B1 part 2 (0.585); the row is banded at its lowest part, evidence against | done |
| H101 | Non-English plaintext under an English key (M8.20): no key; Latin (both) and Italian (B3) too weak, French (B3) and Italian (B1 part 2) evidence against, the rest closed; the row is banded at its lowest part, too weak to decide | done; partly too weak |
| H085, H087, H240 | B1 part 2 keys with Beale-like slips. M8.22's slip-tolerant search (H240) found none and closes keys numbered on the scanned copy with prose (power 0.853), but a key numbered on a period edition with a name-list plaintext is found only 0.32 of the time | too weak |
| H103 | last letter of each word | too weak |
| H110 | B1's above-range numbers continuing into a later document: only 6 scorable letters | too weak |
| — | Lynchburg *Virginian* 1822–25 (OCR too noisy); *Lynchburg Press* 1808–22 and the 1880s Lynchburg papers (on Virginia Chronicle only, no bulk access) | not decided |
| — | Making of America (needs a HathiTrust request) | not searched |
| H065 | any key that survives nowhere | untestable |

## 7. Structure

**Bottom line.** B1 is two pieces that meet at position 207. The first piece is an alphabet walk tied to Beale's exact numbering. B1 part 2 and B3 may share a pool of favorite numbers (borderline, too weak to decide), and neither was copied from the other. B3 was written in the order we read it. No layout, coordinate, record or rotation structure fits any cipher.

**Band and coverage.** 13 closed, 11 evidence against, 17 too weak to decide.
- **Carl Hammer's 1970 signatures do not show that B1 or B3 carries a message** (H254, M8.38; `results/hammer_replication.md`). Each of his tests was put against sequences from the project's fitted fabrication model, with planted genuine encodings as controls (family-wise α = 0.01).
  - B3: none of his 12 tests calls it genuine, though together they call 94% of genuine encodings fitted to B3's shape genuine: closed for B3.
  - B1: his modulo test calls it genuine against the plain fabrication model (13 significant moduli against a threshold of 11). Against a fabricator who shares B1's preference for even numbers (59%), no test calls B1 or B1 part 2 genuine (H259, M8.41; part 2 also needs one far-out value, its 2,906), but at that point the tests catch only 40% (B1) and 6–7% (part 2) of genuine encoders shaped like B1: too weak to decide.
  - His letter-counting evidence (the Method I/III chi-square ratio) and his "not Latin" comparison cannot tell: power 0–15% and at most 1%. B1's and B3's ratios sit inside the fabricated null and nearer fabricated than genuine encodings.
  - The 1968 hand-made "random" codes by Caldwell and Nelson that he used as benchmarks are not printed in the NSA copy, so they cannot serve as human benchmarks.
- **B1 is two pieces.**
  - B1 is not one homogeneous document (H114, closed). At position 207 the next-letter step rate falls from 0.185 (z +9.9) to 0.040 (z 0.0) (`results/M5_report.md` §2b; these rates use the split at the statistic's own change point, `B1[:207]` and `B1[207:]`, one number past the shared convention `B1[:206]`). The split point was chosen from this statistic, so z +9.9 is post-selection.
  - Part 1's alphabetical runs are not chance (H111, closed): 5 runs with 51 letters, against 10 ± 8 letters under shuffling (about 5 sd; p = 0.02 for the count of runs alone). The single 17-letter run has P ≤ 4.4 × 10⁻¹⁵ among 520 random DoI initials, for an event defined after seeing it (`results/B1_structure.json`).
  - They appear only under Beale's printed numbering at offset 0 (H113, closed): first 206 numbers, z 10.0, next best 3.15 (`results/b1_numbering_tail.md`; an earlier scan gave 4.0, `results/M5_report.md` §2, §2b). The scan's code is not committed; the audit's rerun reproduces the unique peak (`results/methods_audit.md` §1.2).
  - Part 1 is not a cipher alphabet for part 2 (H115, closed).
- **B1 part 2 and B3 may share a pool of favorite numbers (borderline).**
  - Their independence is too weak to decide (H117, H119, H264; M8.28, M8.46): they share 104 numbers against 86.4 ± 5.3 under the shift null (z +3.3, just over the frozen threshold 3.23; power 0.68 at that excess). A letter-preserving null gives p = 0.02–0.09. holarchic's Jaccard z −0.4 comes from a statistic with power 0.00–0.02 for shared numbers, so it does not show independence (`results/M7_report.md` §8; `results/homophone_overlap.md`).
  - Against two independent fabricators the excess is not significant at the frozen threshold (z +3.34 against 3.49; p = 0.0036 of four tests at 0.0025). Against two independent genuine encoders on the Declaration it is inside the null, because encoders sharing one key overlap more than the shift null assumes. The tests see 13 planted shared numbers 61% (fabricators) and 21% (genuine encoders) of the time, so neither a common maker nor independence is shown (`results/shared_pool_null.md`).
  - Neither was copied from the other (H118, closed). The best alignment is 6 against 6.2 ± 0.7, and a 40%-copy control scores z +116 (`results/M7_report.md` §10).
- **B3 was written in the order we read it.**
  - A transposition after encoding is evidence against (H121, power 0.59–0.80 at corrected p < 0.01, 100 ciphers per cell, `results/reband_alpha01.md`). B3's autocorrelation decays smoothly from lag 1 (`results/transposition_test.md`).
  - Strict homophone rotation in B3 is closed (H127, power 0.95–1.00 at α = 0.05, 40 controls per row) (`results/cycles_isomorphs.md`).
  - Coordinate numbering is closed (H139), as are fixed-period structured records (H237, power 1.0) (`results/M7_report.md` §4; `results/doi_closure.md`).
- **B3 does not behave like an encoded list of names.**
  - As a verbose name list under a scanning encoder it is evidence against (H134): 0.68 at α = 0.01 (82 and 81 of 120 ciphers, Wilson lower bounds 0.60 and 0.59; 0.87 at α = 0.05) (`results/reband_alpha01.md`).
  - As a verbose list under a table encoder (H132) or prose under a scanner (H137) it is evidence against (`results/cycles_isomorphs.md` (B)).
- **No long passage is written out again and again** (H310, M8.91; `results/seller_claim.md`). A site that offers the location for sale says it is encoded "multiple times". Neither cipher repeats its numbers at any fixed distance more than shuffling does (B1 5 at best, p = 0.87; B3 8, p = 0.47). That closes a passage of 100 letters or more written word for word three times (power 0.92 and 1.00 at family-wise α = 0.01). For 100 letters or fewer written twice it is too weak to decide (power at most 0.43), and a passage reworded each time is not covered.
- **The printed DoI page does not explain the numbers** (`results/page_layout.md`).
  - Picking numbers from visible places on the page is evidence against for B3 (H140) and B1 part 2 (H141).
  - The x10–x19 crowding does not come from the layout (H143, closed): layout units fall in x10–x19 10–12% of the time, against B3's 23%.

**Remaining gaps.**
- **H119 (too weak, M8.28; M8.46).** The project's shared-number z +3.3 is borderline and null-dependent; holarchic's Jaccard z −0.4 has no power to see shared numbers. Against independent-encoder nulls (H264) the excess clears neither, and the tests have power 0.61 and 0.21 at that size. Neither side is established. holarchic's own Jaccard code would sharpen it.
- **Too weak.** These hypotheses cannot be tested at these lengths:
  - letters transposed before encoding (H122, H123; power 0.00–0.12);
  - a transposition layer on B1 part 2 or whole B1 (H124, H125);
  - partial homophone rotation (H128, H130);
  - terse name lists and prose under a table (H133, H136, H138);
  - the column habit and the teen habit on B1 part 2 (H145, H147);
  - keyless keyed transposition, the keyless part of H126.

## 8. Key-free solving

**Bottom line.** Key-free solving cannot decide B3 or B1 part 2. Where it does have power, it finds nothing.

**Band and coverage.** 3 closed, 6 evidence against, 17 too weak to decide.
- **The M8.9 solver works on B2 but not at B3's shape.** It uses an order-7 letter model, an annealer, a key-side adjacency prior, a gazetteer and cribs. It reads B2 without its key: 99.1% of letters at 763 numbers.
  - It solves none of 76 B3- and B1-part-2-shaped synthetic ciphers (0/60 and 0/16).
  - B3 scores −2.215 to −2.228 per letter against frozen thresholds near −1.97. B1 part 2 scores −1.561 against −1.411. Both sit among the nulls (H170, too weak) (`results/keyless_b3.md`).
  - The neural scorer on the GPU gives B3 −2.078 against −1.924, with power 0/12 (H171, too weak) (`results/gpu_backend.md` §7).
  - Period spelling is not why it fails. With plaintext spelled as in two literatim journals of 1804–1822 (Lewis and Clark, Jacob Fowler), power stays 0/20 on B3-shaped and 0/16 on B1-part-2-shaped controls, and a period-spelling scorer reaches only 1/20; on a shape the solver can read, accuracy is 0.86–0.96 clean and period-spelled alike (H296, too weak) (`results/period_spelling.md`).
  - Real names do not help either. With B3's plaintext drawn from real 1800–1853 Bedford County and Virginia names (marriage bonds, militia rolls, the 1810 census, period gazetteers) instead of modern placeholders, every name-list test gets weaker or stays the same; no key-free test reaches 0.50 power, and the fabrication model's misfit for a genuinely encoded name list is unchanged (H297, too weak; H177 and H178 stay evidence against) (`results/real_names.md`).
- **At B3's ratio the limit is search, not information.** B3 has 0.43 distinct symbols per letter. On synthetic ciphers of that shape, the order-7 objective prefers the true mapping in every run, but no run reaches it (`results/keyless_b3.md`).
- **Closed by point estimate at α = 0.01, only H162 supported at the 95% interval's lower bound.** The other-language powers were measured at a one-sided 5% threshold on 20 simulations (`results/other_languages.md`); M8.51 recomputed them at 0.01 (`results/reband_alpha01.md`). M8.66 (`results/gaps.md`) reran four of them at 100 simulations: H156 (B3 as German, parametric power 0.71, 66 of 100, Wilson 0.56–0.75) moves to evidence against; H160 (0.88), H162 (0.93) and H165 (0.92) stay closed, and only H162's interval (0.83–0.95) supports it. Under a Bonferroni correction over the six languages only H162 stays closed.
  -   - B1 part 2 plus B3 as Spanish, German or Dutch under one shared English key (H160, H162, H165; 0.88–0.93 at 100 simulations).
- **Evidence against.** B3 as German under an unknown English key (H156, 0.71 at 100 simulations); B1 part 2 and B3 as English under one shared key (H152, 0.59 at α = 0.01, was 0.82 at 0.05); B3 as Dutch (H159, 0.58) and the pair as French (H161, 0.57) or Italian (H164, 0.65); B3 as French (H155, 0.51).

**Remaining gaps (too weak).**

| Rows | What cannot be decided |
|---|---|
| H148–H151, H153 | B1, B3 or B1 part 2 as English or as a name list |
| H154, H157, H158, H163, H166 | B3 as Spanish, Latin or Italian; the pair as Latin; B1 part 2 in any of the six languages |
| H167–H169 | gap decoding |
| H170, H171 | the strongest solvers |

The unicity table puts B1 part 2 at or below its key-free unicity distance, so no key-free method can settle it.

## 9. Fabrication

**Bottom line.**
- **B3 is better explained as invented numbers** ("an eye drifting down a numbered page") than as any genuine encoding modeled. That holds only against the encoders we could build.
- **B1 part 1 is a sustained alphabet walk** through B2's table: stretches of about ten letters or more written in order, which independent slips do not produce (H187, evidence against, power 0.75). Whether it was planned or a long lapse into reciting the alphabet cannot be told from the letters (H188, too weak).
- **B1 part 2 fits the same kind of inventor** with longer steps, but at its length that is consistency, not evidence.

**Band and coverage.** 7 closed, 10 evidence against, 13 too weak to decide, 1 excluded (H196), 1 not excluded (H243), 1 done (H263).
- **B1's even-number habit is a writer's, not the Declaration's** (H259, M8.41; `results/b1_number_habits.md`). B1 is 59% even. A fabricator who moves an odd number to an even neighbor 17–19% of the time reproduces it, and then none of Hammer's frozen tests calls B1 genuine (B1 part 2 also needs one far-out number, its 2,906). A genuine encoder on Beale's numbered Declaration gives fewer even numbers, not more: none of 1,750 Declaration-keyed encodings at B1's length reaches 59% (95th percentiles up to 52%), and B2 is 52.8% even. Genuine encodings on a period book reach it only with a table encoder, 5–6% of the time. Band: too weak to decide, because once fakes share the habit the tests catch only 40% (B1) and 6–7% (part 2) of genuine encoders shaped like B1. B1's 8.5% multiples of 20 stay unexplained (reached by 0.8–4.8% of fakes) but drive no call.
- **B3 against genuine encoders** (`results/B3_fabrication_model.md`).
  - The fabrication model reproduces 22 of 23 pre-registered held-out statistics. Every genuine encoder fails 5–7 of them, all about how numbers are reused:

    | Statistic | B3 | Genuine encoders |
    |---|---|---|
    | Repeated consecutive pairs | 2 | 30–38 predicted; 0 of 20,000 replicates reach ≤ 2 |
    | Coverage of 1–99 | 93% | 69–79% |

  - The one genuine book cipher sits where the genuine models predict: B2's first 618 numbers have 30 repeated pairs and cover 80% of 1–99 (one specimen; `results/methods_audit.md` §1.3).
  - **The same analysis run on B2 itself (H263, M8.45; `results/b2_known_genuine.md`).** At B3's length and an unknown key, B2 is not called a fabrication (the rule's power on B3-type fabrications is 0.91; the Bayes factor on the fit statistics is 0.018, about 55 to 1 for genuine, against B3's 0.9). On the full B2 and with B2's true key, the same count rule does call it a fabrication (3 of 4 variants, each one held-out statistic from "unclear"), because B2 lies outside the modeled class: every model, the fabricator included, fails its 17% multiples of ten. The fabricator fails 2 held-out statistics on B2 against 1 on B3, and the scanners fail B2 as often as B3. So the count rule is not specific to fabrication, and the table models that separate B3 from B2 were built to resemble B2. B3's call rests on the pair count and 1–99 coverage, with less behind it than the B3 report implies; its label is **weak** (Amendment 5, table above).
  - Within these models the predictive factor for fabrication is at least 500. It comes from the pair count, which M7 flagged after looking at B3, and it does not hold against a pair-avoiding encoder (H064). The Bayes factor on the ten fit statistics is inconclusive at 0.89 (H181, too weak).
  - Genuine forward-scanning, table and rescue encoders are evidence against (H177–H180, H183, H185). A B2-style table encoder without a sequential habit is closed (H175).
- **The published hoax model is ruled out** (H172, closed). Holarchic's nearest-forward scan fails mechanism tests by 6–79σ (`results/M2_report.md` §3a).
- **B3 is too short for its stated contents.**
  - 30 names with relatives and residences need about 1,231 letters (H191, closed, P(fit) = 0.000). With relatives by first name only they need about 825 (H192, closed). B3 has 618 (`results/M7_report.md` §6).
  - **With county headings and abbreviations** (H243, not excluded; `results/capacity_abbrev.md`): the full description never fits. A tight list does: relatives by first name only, no relation word, a county heading every 2–5 parties, conventional abbreviations (Wm., Jno., Thos.), about 19.5 letters per person, P(fit) 0.976 at 30 parties. That is a saving of about half, and it needs the list sorted by county. At 40 parties nothing plausible fits; at 60 only initials for every name does. This is a capacity bound, not a power test.
  - A nomenclator would escape this length test, but it fails B3's reuse and drift statistics (§5; `results/closure_extra.md`).
- **The digit habits do not mark invention.**
  - Last-digit bias does not mark fabrication (H190, closed): genuine B2 has the largest χ².
  - Wase's sharper version, a bias in base 10 only (H260, too weak to decide): his p-values reproduce and B3 shows his pattern, but 5–10% of genuine encodings are as base-10-specific, and the statistic barely sees a planted base-10 habit (`results/wase_base_specificity.md`).
  - The human random-generation signature (H195) is closed for B3 as a digit habit of the published strength (planted controls found 100%; B3 fails the pre-registered test), and too weak to decide as a detector of invented numbers; the row is banded at its lowest part, too weak to decide. B1 part 2 passes, but its main habit, rarely repeating a last digit, also shows in genuine B2. Against 835 real people, all three ciphers sit at the 2nd–5th percentile (`results/human_random.md`).
- **B1 part 1.**
  - Its 17-letter run is not a product of independent slips (H187, evidence against: 17 letters against 7.8 ± 1.5 expected, z +6.1; the project walk reproduces a run of 17 or more in 3 of 20,000 simulations; power 0.75). A persistent lapse of about 10 letters fits and cannot be told from a planted alphabet (H188, too weak; `results/lapse_models.md`).
  - A run-wide first-homophone walk is excluded (H198, closed). The local *jklm* episode does use first homophones (p = 0.0028, post hoc) (`results/M5_report.md` §2b; `results/closures_m816.md`).
- **B1 part 2.**
  - The fabricator fits it with steps about 150 long, against about 27 for B3. Its Bayes factor against genuine encoders is 2.9 against their average and 2.0 against the best one.
  - Every model fails three held-out checks (H186, too weak) (`results/B3_fabrication_model.md` §9).
  - A second-page fabricator fits its above-range numbers but cannot be told from a long-key genuine scanner (H197, too weak; power 0.055) (`results/closures_m816.md`).
- **No modeled generator reproduces the x10–x19 crowding** together with the rest (H189, closed): χ² 43.9 (B3) and 44.5 (B1 part 2), against 8–10 predicted. It is not counted for either side.

**Remaining gaps.**
- **H229 (too weak; rerun 2026-12-28, outcome intermediate).** A public collection of solved historical ciphers now supplies the benchmark (Amendment 2, `results/h229_cyphersolver.md`). The 13 fully read real ciphers whose homophony matches B3 (nomenclators and homophonic tables, 1707–1807) all repeat number pairs well above chance: Z +5.5 to +34.9, against B3's −1.06. None reaches B3, but the frozen "outside" call also needs a prediction p below 0.01, and it is 0.027, so the rule makes no claim. Real encoders do not show B3's deficit, which is the opposite of "within". None of the 13 is a book cipher, and a deliberate pair-avoider (H064) is not ruled out by them.
  - Earlier (closed as "too few", 2026-12-05): The genuine side has no real-world benchmark at B3's homophony. The five real homophonic specimens scored use far fewer distinct symbols (ratios 0.08–0.26 at 300 symbols, against B3's 0.54), so none is a matched comparison. DECODE's 380 non-public records are private to their uploaders.
  - Descriptively, B3's pair excess is Z = −1.06 at its full length and −1.19 on its first 300 numbers, against +5.4 and +2.4 for genuine B2. All five real homophonic specimens repeat pairs above chance (Z +3.4 to +7.1 at 300). Because they have so few symbols, this cannot show what a real encoder with B3's homophony would do (`results/genuine_benchmarks.md`).
- **H064** (§5): a deliberate pair-avoider is not excluded. M8.88 (H306, closed; `results/same_hand_pairs.md`) adds that Beale's own letter-driven encoding of Cipher 2 shows no such habit: 47 repeated pairs against 38.5 ± 5.2 under a letter-preserving null, so more than chance, with power 1.00 to see strict avoidance. A genuine B3 by the same hand would need a habit he did not use in B2. That narrows H064 but does not exclude it: the encoder of B3 could have changed method, and Cipher 1 part 1 is too short to test (H307, too weak). A letter-numbered pair-avoider was rerun on the 31-book corpus under a frozen plan (M8.89, H308; `results/letter_key_rerun.md`): too weak to decide, because the comparison favors genuine even for numbers the invented model made (0% of its pseudo-ciphers favor invented), so its 38 : 1 for genuine on B3 carries no weight either way. A recognizer built to tell invented from genuine numbers near B3 (M8.90, H309; `results/recognizer.md`) passes on the models it was trained on (89–100% on fresh test ciphers) but calls two inventors it never saw genuine about half the time, so it learns the project's invention model, not invention; too weak to decide, and B3's "genuine-looking" score moves nothing.
- **H188 (too weak, M8.29).** A persistent lapse of about 10 letters reproduces the 17-letter run and cannot be told from a planted alphabet (power 0.001–0.028). Hsieh's code was not run.
- **H196 (excluded by decision).** The volunteer fabrication experiment.
- **H195.** B1 part 2 passed the pre-registered human-signature test; the discount (the habit also shows in genuine B2) was made afterwards, as `results/human_random.md` reports.
- **Too weak.** B1's number statistics alone (H173); the "no step ≤ 3" fact (H182); family D forward scanning (H184); the telegraphic surname list (H194).

## 10. Authorship and dating

**Bottom line.** The wording of the Beale letters as printed belongs to a later decade than 1822 (moderate). That the narrator wrote or rewrote them is weak: his style is the closest match, but the test cannot tell one writer from two when letters sit inside a story. No test here can tell composing from rewriting or name the author.

**Band and coverage.** 1 closed, 3 evidence against, 5 too weak to decide, 1 done (H206).
- **Stylometry** (H199, too weak to decide since 2026-12-28).
  - On 25 books with invented letters and 26 with genuine ones, cut to the pamphlet's lengths, General Impostors reaches AUC 0.60 and LambdaG 0.55 (0.56 and 0.39 with pronouns kept); the frozen gate was 0.75 (`reviews/2026-12-style/result.md`). The pamphlet scores 0.85, above all 51 books, which is unexplained and is not evidence for one writer. The figures below compare passages of one kind of writing and no longer support a rating.
  - The letters score GI 0.84 on function words and 1.00 on character 4-grams. The narrator ranks first among 53 candidates in 97% of draws.
  - Only 1 of 900 different-author pairs reaches that score, and only 2 of 500 framed-letter trials do. The likelihood ratio, now withdrawn, was about 62 (at least 20) with same-book passage pairs as the same-author reference, and about 11 with passages from different works (`results/stylometry.md`).
  - Limits: the framed-letter control is 5 books, and its 2 exceedances come from the two whose split was imperfect; counts this small move from run to run; with personal pronouns included the narrator ranks first in 18% of draws, not 97%.
  - Regenerated 2026-12-10 on the pamphlet text corrected against the printed pages (`results/viemeister_photo_check.md`). On the uncorrected Wikisource text the figures were GI 0.85, 0 of 900 different-author pairs, 6 of 500 framed-letter trials (5 from one book), likelihood ratios of about 20 and about 3, and 20% with pronouns.
- **Vocabulary** (H202, H203, evidence against genuine 1822 writing).
  - 5 of 797 dated word types are in persistent use only after 1822: *stampeding*, *grizzlies*, *reliable*, *financially*, *improvised*. The letters' share (0.63%) is above that of every one of 51 genuine 1816–31 passages (highest 0.30%, at most 3 words). Among 49 passages from 1879–89 the letters sit at the 41st percentile (`results/anachronism.md`).
  - The model-free likelihood ratio for 1880s-type origin is about 31 : 1 (with 51 genuine passages it cannot exceed about 52 : 1). The fitted beta-binomial ratio is about 2,080 : 1 for five words, 14 : 1 for three and about even for two, so it is not used as a headline.
  - Corrected 2026-12-28. Until then *grizzlies* and *financially* were left out because dated dictionaries put them before 1822, which gave 3 of 797 and about 14 : 1 (`results/anachronism_sensitivity.md`). That rule was applied to the letters only. Applied to all, it removes 4 of the letters' 5 words, 29 of 36 sampled late words of 1879–89 and 12 of 12 checked genuine ones (`reviews/claims_register.md`, Word dates). “Late” means rare in 1822 and common later, not unknown in 1822.
  - Regenerated 2026-12-10 on the pamphlet text corrected against the printed pages (`results/viemeister_photo_check.md`). The letters are one token shorter by this test's count (2,700), so the control passages were recut. On the uncorrected text the figures were 3 of 798 and 5 of 798 dated types, the 45th percentile of the 1879–89 passages, about 2,057 : 1 and 29 : 1 model-free for the five-word count, and 3 of 793 without Nickell's words. The band is unchanged.
- **Dated dictionaries** (H206, done; dates corrected 2026-12-28) show that no single word proves a date. Earliest uses found: *stampede* as a verb 1823 and with an object 1838, *objective point* 1846 as a military term, *improvised* in the letters' sense 1837, *grizzly* as a noun 1810 (Pike), *financially* 1795 (Burke). The first OED's dates (1847–48, 1863, 1850s), used in `results/provenance_m818.md`, were too late.
- **Nickell's words are not anachronisms** (H204, closed). *Exhilarating*, *advent* and *appliances* were all in print before 1822.
- **Peter Pilgrim's claimed decipherment shows nothing** (H256, H257; M8.39; `results/pilgrim_crib.md`). His opening phrase, "noe sooner sed than done", comes from no simple reading of the Declaration (best 13 of 20, p = 0.07 against a family threshold of 0.0015; planted cribs found 92–100%) and from none of 10,215 held books (closed for a cleanly counted key, power 1.00; evidence against for a key counted with Beale's slips, power 0.53–0.60). "Noe" and "sed" are not the spelling of the era: "noe" for "no" occurs twice in 45,765 uses in American imprints of 1776–1800 (both a quotation of a 17th-century document), and "sed" for "said" appears only as dialect spelling after the Civil War (H257, evidence against by the frozen rule). His value figure tracks metal prices rather than anything in the ciphers. Nor does the phrase unlock the rest without a key: pinned as the opening, it lets the keyless solver read B3 no better than a random stretch of period prose does (H274, M8.56, `results/crib_anchor.md`; z 0.49, rank 11 of 25; evidence against, power 0.75; on B1 too weak to decide, power 0.125, and no stronger keyless solve helps: 12 times the compute and six other statistics stay at or below 25% power on B1's shape, H277, M8.59, `results/crib_b1.md`). A decipherment cannot be ruled out in principle while he withholds the key text.
- **No acrostic or hidden signature** (H238: closed for whole-stream messages and the names Sherman and Risque; evidence against for the name Hutter, power 0.50 from 4 trials, and for acrostics of about 24 letters, power 0.54; too weak for acrostics of 12–18 letters and the name Ward, so the row is banded at its lowest part, too weak to decide; `results/reading_rules.md`, pp. 3–23).

**Remaining gaps (too weak).**
- **H200, H201.** Morriss's statement against the narrator and the letters. The narrator says he wrote it down.
- **H205.** The named suspects. The only usable text, Sherman's 1893 play, scores GI 0.02, and the method cannot separate dialogue from narrative (AUC 0.58–0.59).
- **H238 sub-cases.** Acrostics of 12–18 letters and the name Ward.

## 11. Provenance

**Bottom line.** Nothing in the dated record supports the story beyond Robert Morriss himself. The story's central claims conflict with the record of 1817–22.

**Band and coverage.** 5 evidence against, 2 needs outside access (H209, H212), 1 done (H213).
- **The physical record.**
  - No online scan better than the 500-px photocopy exists (H207).
  - The scanned DoI pages are the 1885 letterpress, not a resetting (H208; `results/page_layout.md` §1).
  - B2 was not encoded from the pamphlet's own printed DoI (H210; §2).
- **The newspapers** (H211; `results/newspapers.md`).
  - Morriss appears as keeper of the Washington Hotel in Lynchburg in the *Virginian* of 1823–25.
  - No T. J. Beale, no Beale party going west and no notice of the papers appears in the Virginia pages of 1815–25 or 1880–86.
- **The story's account** (H214; `results/provenance_m818.md`).
  - The route, party size and buffalo fit the period.
  - An open winter at Santa Fe and an 18-month mine north of it contradict the 1817 arrests and the mining record.
- **Saved sources** (H213, done). Nothing in them changes a conclusion. The Simpson and "TJ Beale" solution claims are closed (`results/user_sources_review.md`).

**Remaining gaps (needs outside access).**
- **H209.** Checking an original 1885 copy (Lexington; the 2008 private sale).
- **H212.** Unread primary sources that are paywalled or offline: Mateer 2013, King 1993, Hammer 1979, Campanelli 2022, McCoy. Wassmer 2024 was read; it changes no conclusion.

---

## H218: unicity distance per closure

This section answers ledger row H218: for each closure that searched keys or texts for B3 and B1 part 2, could a wrong key have looked right at that cipher's length? Every figure here is an **estimate**, meant to show orders of magnitude. None is a measured result.

### Formula and assumptions

- **Unicity distance.** U ≈ H(K) / D (Shannon). H(K) is the key's entropy in bits, and D is the redundancy per letter that the scorer can use against a wrong decode.
- **H(K), the key's entropy.**
  - **Key search** (choosing a text and a start): H(K) = log₂ of the number of candidates actually tried, from the results file cited.
  - **Slip-tolerant refinement:** each candidate also gets 25 start offsets (±12) and up to 5 slips. Each slip has one of 10 sizes and can sit at any occupied decade boundary: 62 for B3, 82 for B1 part 2. B2's own DoI has 5 slips in 81 intervals (`results/drift_refine.md`).
  - **Keyed layer or rule:** H(K) = log₂ of the key space.
  - **Key-free homophonic solving:** H(K) = d × 4.1 bits. d is the cipher's number of distinct numbers, and 4.1 bits is the entropy of word-initial letters (`results/M4_report.md`).
- **D, the redundancy.** Two values are shown for every row.
  - **D = 3.2 bits/letter.** This is the Shannon redundancy of English: log₂ 26 ≈ 4.7, less about 1.5 bits/letter.
  - **D at the scorer actually used.** This is lower, so it gives a longer, more cautious U:
    - **≈ 0.7 bits/letter** where a wrong key yields word initials or letters of a real text (entropy ≈ 4.1 bits) and quadgrams score it (≈ 3.43 bits/letter, `reports/Lessons from similar cipher cases.md`);
    - **≈ 1.3** where letters are assigned freely (4.7 − 3.43);
    - **≈ 2.6** for M8.9's order-7 model (4.7 − 2.10, `results/keyless_b3.md`).
- **Ciphers.** B3 has 618 numbers, 263 of them distinct (0.43 per letter). B1 part 2 (`B1[206:]`) has 314 numbers, 215 distinct (0.68 per letter). Counts are from `data/ciphers.json`.
- **"Exceeds?"** compares the cipher's length with the more cautious U, and gives the ratio of the two.
  - If the length exceeds U, a wrong key is not expected to score like a true one. The closure's limit is then its power (miscounting, OCR noise, coverage), not information.
  - If the length is at or below U, a wrong key could look right, and no amount of search can make the null decisive.

### Key-free unicity of each cipher (homophonic book cipher)

| Cipher | Length | Distinct | Distinct per letter | H(K) (bits) | U at D = 3.2 | U at D = 2.5 (M4's value) | U at order-7 D = 2.6 | Length / U |
|---|---|---|---|---|---|---|---|---|
| B2 (reference) | 763 | 180 | 0.24 | 738 | 231 | 295 | 284 | 2.6–3.3 |
| B3 | 618 | 263 | 0.43 | 1,078 | 337 | 431 | 415 | 1.4–1.8 |
| B1 | 520 | 298 | 0.57 | 1,222 | 382 | 489 | 470 | 1.1–1.4 |
| B1 part 2 | 314 | 215 | 0.68 | 881 | 275 | 353 | 339 | 0.9–1.1 |

### Per-closure table

| Closure family (ledger rows) | Search space actually tried | H(K) (bits) | U at D = 3.2 | U at the scorer's D | B3 (618) exceeds? | B1 part 2 (314) exceeds? |
|---|---|---|---|---|---|---|
| Gutenberg word scan, both hyphen conventions (H071–H074) | ≈ 9.0 × 10⁹ starts per target: 4.49 × 10⁹ + 4.51 × 10⁹ words (`results/corpus_passes2.md`) | 33 | 10 | 47 (0.7) | yes, 13× | yes, 6.7× |
| Letter-count scan (H081, H082) | ≈ 2.2 × 10¹⁰ starts per target (`results/letter_scan.md`) | 34 | 11 | 49 (0.7) | yes, 12.6× | yes, 6.4× |
| Numerals counted as words (H090) | ≈ 8.4 × 10⁹: 61,026 books rescanned × ≈ 68,900 words per book × 2 conventions; estimate (`results/reading_rules.md`, `results/letter_scan.md`) | 33 | 10 | 47 (0.7) | yes, 13× | yes, 6.7× |
| Corpus passes II, largest row family, H106 (H102–H109, H232b) | 3.3 × 10¹¹ starts (`results/corpus_passes2.md`) | 38 | 12 | 55 (0.7) | yes, 11× | yes, 5.7× |
| Period corpora (H093–H095, H097) | ≈ 3.1 × 10⁹: 449 M words × 2 conventions, + 214 M under the third convention, + letter starts at 4.5 letters per word; estimate (`results/period_corpora.md`) | 31.5 | 10 | 45 (0.7) | yes, 14× | yes, 7× |
| Slip refinement, every book's top 3 (H086, H087) | 348,383 (B3) / 340,819 (B1 part 2) candidates × 25 offsets × ≤ 5 slips (`results/scan_triage.md` §3) | 62 / 64 | 19 / 20 | 89 / 92 (0.7) | yes, 6.9× | yes, 3.4× |
| DoI printings read on, refined (H092, H230) | 29.2 M starts; 238,000 refined candidates with slips as above (`results/doi_printings.md`) | 62 / 64 | 19 / 20 | 88 / 91 (0.7) | yes, 7× | yes, 3.5× |
| Virginia newspapers (H096, H098) | ≈ 4.8 M windows × 121 offsets × ≤ 5 slips; OCR splits and merges not counted (`results/newspapers.md`) | 68 | 21 | 98 (0.7) | yes, 6.3× | not scanned |
| DoI + periodic additive, p ≤ 12 (H028; the largest M8.3 key space) | Σₚ 1312ᵖ, p = 1–12 (`results/doi_closure.md`) | 124 | 39 | 178 (0.7) | yes, 3.5× | yes, 1.8× |
| DoI + Vigenère/Beaufort, p ≤ 25 (H013) | 2 × 26²⁵ (`results/M5_report.md`) | 119 | 37 | 91 (1.3) | yes, 6.8× | yes, 3.5× |
| DoI + Playfair (H031) | 25! (`results/closures_m816.md`) | 84 | 26 | 64 (1.3) | yes, 9.7× | yes, 4.9× |
| DoI + simple substitution (H014) | 26! (`results/M5_report.md`) | 88 | 28 | 68 (1.3) | yes, 9.1× | yes, 4.6× |
| Alphabetical key in 4 sections (H054) | 3 boundaries + 25 monotone cut points per section over the distinct numbers (`results/closure_extra.md`) | 317 / 292 | 99 / 91 | 243 / 224 (1.3) | yes, 2.5× | yes, 1.4× |
| n mod 100, then substitution (H036, H037) | 26¹⁰⁰ (`results/number_maps.md`) | 470 | 147 | 362 (1.3) | yes, 1.7× | **no, 0.87×** |
| Key-free homophonic solving (H149–H151, H170) | full symbol → letter map (`results/keyless_b3.md`) | 1,078 / 881 | 337 / 275 | 415 / 339 (2.6) | yes, 1.5× | **no, 0.93×** (1.14× at D = 3.2) |

### What the table says

- **Every key-text search is decided by power, not unicity.** These are the Gutenberg, letter-count, numeral, corpus-pass, period, DoI-printing and newspaper searches.
  - Even at the cautious D, B3 is 6–14 times its search unicity distance, and B1 part 2 is 3–7 times.
  - A wrong book and start cannot be expected to decode both held-out halves into English. Where these closures stop short, the cause is the share of planted keys the pipeline finds (slips, OCR noise) and the coverage of the corpus. The false-key risk is not the limit.
- **The DoI layer families are unicity-safe too**, at both lengths. Playfair's "too weak" band comes from an unreliable solver, not from too little ciphertext; H014's missing control was supplied by M8.27.
- **Three places sit at or near the limit.**
  - **Key-free solving of B1 part 2** (0.93–1.14× its unicity distance). A wrong mapping can look as good as a true one, so no key-free method can settle B1 part 2.
  - **n mod 100 with substitution on B1 part 2** (0.87× at the scorer's D). This matches the row's "too weak" status (H037, power 0.2).
  - **B1 part 2 under a 4-section alphabetical key** (1.4×). The margin is thin, though the measured power is 85–95%.
- **B3 for key-free solving is above its unicity distance, but only by 1.4–1.8×.** In principle a strong enough language model and search could read it. In practice no solver built here or published has solved B3-shaped ciphers (control power 0/76 in M8.9), so key-free silence on B3 carries no weight either way.

---

## Consolidated open gaps

**Open or untested.**

| Row | Gap |
|---|---|
| H255, H258, H261, H265, H266 | Hammer's remaining Magna Carta texts: Britannica preamble and Swindler's English versions (in copyright, not held); Stubbs's 3rd edition (1876; at HathiTrust, not fetchable by script; the 2nd-edition text of 1874 has the 1870 and 1881 charter wording, `results/stubbs_1874_drift.md`); a second scan of *Statutes of the Realm* vol. I for A5 |

**Not excluded.**
- **H064**, a deliberate pair-avoiding genuine encoder for B3. Coverage of 1–99 is the remaining evidence against it.

**Too weak at these lengths or with these data.**
- Whether B1 part 2 is invented (H186), whether it shares a pool of numbers with B3 (H117, H119), and whether B1 part 1's long run was planned or a lapse (H188).
- Hammer's signatures on B1 part 2 (power 0.13), and his letter-counting and "not Latin" inferences on every cipher (power 0–15% and ≤ 1%) (H254); whether B1's even-number habit marks a fabricator, since genuine encoders shaped like B1 are caught only 6–40% of the time once fakes share it (H259).
- A real-cipher benchmark for B3's pair count (H229): rerun on 13 matched real ciphers (2026-12-28). None reaches B3's deficit, but the frozen test is intermediate (p 0.027 against 0.01). No real book cipher at B3's homophony was found.
- B1 part 2 keys with Beale-like slips (H085, H087), and B1 part 2 in the DoI printings and newspapers.
- B1 part 2 in the OCR sources (H248–H250, H252, H253, H262), and B1 in the bulk books (power 0.01; B1 part 2 0.08). The Alexandria and Petersburg newspapers of 1801–1810 for every cipher (H271).
- Key-free reading of B3 and B1 part 2 (H170, H171 and the earlier solver rows).
- Letter transposition before encoding (H122–H125).
- Playfair on the DoI decode (H031).
- The Lynchburg *Virginian* 1822–25.

**Needs outside access.**

| Row | What | What it needs |
|---|---|---|
| H209 | an original 1885 copy | an answer from the Marshall Foundation |
| H212 | paywalled or offline sources | access to them |
| — | Making of America | a HathiTrust request |
| — | Virginia Chronicle's Lynchburg papers | manual access or a library request |

**Untestable or excluded.**
- **H065**, a key that survives nowhere. Bounded only by `results/coverage_estimate.md`.
- **H196**, the volunteer experiment, excluded.
