Status: done (2026-12-05). Read-only audit of the project's claims against its own evidence. No real cipher was scored and no threshold was changed. 

# Methods audit: where the claims run ahead of the evidence

## Where we landed

- **No result reverses.** The facts about the cipher numbers hold up: B2's decode, the B1 split, the edition-drift counts, the unicity table, the blind-challenge hashes and the key-free solver's "search, not information" claim all reproduce.
- **The confidence words on the positive claims ran ahead of their own reports.** "B1 part 2 is invented" is not supported beyond "cannot decide". "B3 is invented" is moderate. The authorship evidence shows that the printed wording is the narrator's idiom and later than 1822; it cannot separate "wrote" from "rewrote". The tie between B1 part 1 and Beale's numbering is solid; reuse of B2's own table is not shown.
- **Many "closed" bands were measured at α = 0.05 on 10 to 40 controls**, not at the acceptance rule's family-wise α = 0.01. They need re-banding.
- **Key-search power is power to be flagged, not power to be claimed**, and the headline cell pools editions up to 1885.
- **Freezes before 2026-12-05 16:55 cannot be shown from git**, because version control starts there.

## How it was done

The coordinator read the reports behind the eight headline claims. Three independent reviewers (subagents, read-only, 2026-12-05) took the key search, the cipher-side closures and the published page. Each was asked for three things: what is wrong, what does not meet the bar, and what would strengthen it. Their citations were spot-checked against the files before anything here was written.

Two kinds of number appear below.
- **From a report:** the file is cited.
- **Recomputed in the audit:** a reviewer recomputed it from stored outputs with a one-off command. It is marked *(audit recomputation)*. It has not been reproduced by a module in `beale/` and must not be quoted as a result until it has.

## 1. Positive claims

The acceptance rule (`results/acceptance_rule.md`) defines three kinds of claim: decipherment, construction source and closure. "Invented", "written by" and "built from" are none of these, so they had no bar fixed in advance, and the confidence words in `results/final_verdict.md` were not derived from any rule.

| Claim | Label before | What the evidence supports |
|---|---|---|
| B1 part 2 is invented | moderate | **Cannot decide.** `results/B3_fabrication_model.md` §9: Bayes factor 2.0 to 2.9, every model fails three held-out checks, "compatible with the same kind of writer, not evidence for it". Its second leg, the pool shared with B3, is too weak to decide (`results/homophone_overlap.md`). |
| B3 is invented | moderate to strong | **Moderate.** The decisive statistic, 2 repeated pairs, was a post-hoc lead from M7 (`results/B3_fabrication_model.md`, Caveats). A pair-avoiding genuine encoder survives the held-out check (`results/closures_m816.md`, H064). Against it the case rests on coverage of 1–99, p < 0.001 to 0.058. The length argument holds only for the full description (`results/capacity_abbrev.md`). No real cipher with B3's homophony exists to test the genuine models (`results/genuine_benchmarks.md`). |
| The letters were written by the pamphlet's author | strong | **The printed wording is the narrator's idiom and later than 1822: strong. Composed by him, as against rewritten by him: not testable.** See §1.1. |
| B1 part 1 was built from B2's working table | very strong | **Built with Beale's numbered Declaration in hand: very strong. From B2's own table of homophones: not shown.** See §1.2. |

### 1.1 Authorship and dating

- **The likelihood ratio of about 62 depends on the reference class.** It uses same-book passage pairs as the same-author reference. With passages from different works it is about 11 (`results/stylometry.md`, Bottom line). Same-author pairs that cross from letters to another genre reach the Beale score in 1 of 300 trials (§5 table), about the framed-letter rate of 2 of 500.
- **The framed-letter control is five books.** Its 500 trials are not independent; the 2 exceedances come from two editions, 1 each (`results/stylometry.md` §5, Caveat 2). The "at least 20" lower bound treats them as independent. Added 2026-12-10: these are the figures of the stylometry result regenerated on the corrected pamphlet text. On the uncorrected text they were a ratio of 20 (about 3 with different works; lower bound 10), 6 of 500 framed-letter trials with 5 from one edition, and 20% of draws with pronouns. The ratio tripled only because the calibration passages were redrawn, which shows how loosely it is known. The points of this section stand.
- **The primary feature set matters.** With personal pronouns included the narrator ranks first in 18% of draws, against 97% without them (§5, Robustness). The exclusion was a design choice, and a development run was inspected before the controls were complete (Caveat 7).
- **The 2,080 : 1 dating ratio is a model extrapolation.** The model-free tail ratio is 31 : 1 and cannot exceed about 52. Without the words Nickell had already flagged, the ratio is 10^1.15, about 14 : 1 (`results/anachronism.md`, Summary). Added 2026-12-10: these are the figures of the dating score regenerated on the corrected pamphlet text. On the uncorrected text they were 2,057 : 1, 29 : 1 and 10^1.16. The point stands.
- **The dated dictionaries changed the word list.** They remove *financially* and weaken *grizzlies*; they add *improvised* in its later sense and the phrase *objective point*, neither of which is in the calibrated score (`results/provenance_m818.md`, H206). The calibrated score was not re-run. Added 2026-12-10: it has since been scored without the two words (`results/anachronism_sensitivity.md`, 2026-12-09): 3 of 797 types, still above every genuine passage but with a count equal to the highest genuine count, about 14 : 1 under the fitted model and 44 : 1 model-free.
- **Neither method separates "wrote" from "rewrote" or "modernized"** (`results/stylometry.md` Caveat 3; `results/anachronism.md`, Transmission).

### 1.2 B1 part 1

- **The numbering tie reproduces.** *(audit recomputation)* A rerun over 3 numberings × 121 offsets with 100 shuffles gives part 1 a unique peak at Beale's printed numbering, offset 0: z 9.5 to 10.7, next best 3.2 to 3.6. The specificity scan in `results/M5_report.md` §2b has no committed code or JSON.
- **The split point was chosen from the same statistic** (`beale/b1_two_part.py`), so z +9.9 and 10.0 are post-selection. *(audit recomputation)* Whole B1 gives 6.0 to 6.7 against 3.8.
- **P ≤ 4.4 × 10⁻¹⁵ belongs to the single 17-letter run**, an event defined after seeing it. For "5 runs" the stored p is 0.02 (`results/B1_structure.json`, `beale_printed/p_n_runs_ge_observed`).
- **Table reuse is not separable.** Under a null in which two independent encoders both keep the Declaration's letters, the same-worksheet pair B2 ~ B1 part 1 has p = 0.20 (`results/homophone_overlap.md`, D1, post hoc).
- **"Deliberate" is not decidable** (`results/lapse_models.md`).

### 1.3 One supportive check

B2, the one genuine book cipher, sits where the genuine models predict. Its first 618 numbers have 30 repeated pairs and cover 80% of 1–99; the genuine models predict 30 to 38 and 69 to 79% (`results/B3_fabrication_model.md` §6). B3 has 2 and 93%. This is one specimen, and the table model was built to resemble B2. *(audit recomputation from `data/ciphers.json`.)*

## 2. Bands measured below the rule's α

| Report | What was measured | Consequence |
|---|---|---|
| `results/number_maps.md` (Null; Multiple-testing correction) | 24 shuffles, 10 controls per cell, T95; corrected p has a floor of 0.04 | Every "closed" number rule is banded at α = 0.05. 10/10 controls is Wilson 0.72–1.00; 9/10 is 0.60–0.98. |
| `results/other_languages.md` (Columns) | Power at the one-sided 5% null threshold, 20 simulations | *(audit recomputation)* At α = 0.01, H152, H159, H161 and H164 fall from 0.80–0.85 to 0.57–0.65: evidence against, not closed. |
| `results/cycles_isomorphs.md` (Control 2; Synthetic power) | Rejection rate at α = 0.05, 40 ciphers per row | H134's 0.80 is 32/40, Wilson 0.65–0.90 (0.90, 36/40 and 0.77–0.96 before the regeneration of 2026-12-10). |
| `results/transposition_test.md` | Corrected p < 0.05, 25 per cell | H121's 16/25 is Wilson 0.45–0.80. |
| `results/M7_report.md` §23 (H053) | 12 controls per shape, raw scores compared, no threshold | "36 of 36 controls score above" is not a control rate. `results/closure_extra.md` notes raw scores are not comparable across ciphers. |
| `results/closure_extra.md` (a) (H054, 4 sections) | 20 controls per cell | 17–19 of 20 straddles 0.8; the report's conservative variant gives 50% for B1 part 2. |
| `results/M5_report.md` §1 | 10 shuffled nulls, no family-wise threshold, one control per layer at B2's length | B3's columnar z is −2.5, so "|z| < 2.5" was not exact. M8.27 is adding the control for the substitution layer. |

**Ledger.** 102 of the 234 rows audited have no control rate, including 57 of the 115 closed rows. Of those, 23 closed rows still carry the basis "gap: no test yet" from before they were run.

## 3. Key search

- **z ≥ 7.0 is not family-wise 0.01 over what was searched.** It was set for about 24 million starts (`results/M6_report.md`). The project's later passes say so themselves: `results/letter_scan.md` projects up to 0.04 and 0.14 noise exceedances of 7.0, `results/corpus_passes2.md` derives its own thresholds for its family, and `results/scan_triage.md` calls z 7.66 "noise level for this many variant scans". *(audit recomputation)* The English word scan is about 2.3 × 10¹⁰ start-tests; a fitted tail expects 0.3 to 0.9 false hits at 7.0, and α = 0.01 would need about 7.1 to 7.9. Power moves by 3 points or less.
- **The refinement gain threshold misfires in short books.** Its null uses texts of 20,000 words or more. *(audit recomputation)* In the K = 0 candidates, 48 B3 gains reach 2.5 where the fitted tail expects 11.8, and 39 of them are in books with under 1,000 starts. The blind test shows the same fault (`results/blind_challenge.md`, "The calibration fault").
- **Power is measured to the flag.** The planted-key power in `results/edition_drift.md` and `results/drift_refine.md` stops at z ≥ 7 or the gain threshold. The miss rate of the held-out-halves check (A2) on true keys was never measured. *(audit recomputation)* In the blind test one true key failed A2 on one hyphen stream and was claimed through the other.
- **The headline cell pools editions up to 1885.** `results/edition_drift.md` notes the 1800–1849 row rests on 11 pairs, 8 of them from 1845–49. *(audit recomputation)* For editions to 1799, the cell "period edition, name list, Beale-like slips" is 77/256 = 0.30 for B3 and 7/256 = 0.03 for B1 part 2, against the pooled 0.44 and 0.07. Intervals ignore that each pair gives four trials.
- **The period-corpora control is B2 on the Declaration** (`results/period_corpora.md`, "The DoI control inside real Evans files"): 763 numbers, not a B3- or B1-part-2-shaped key.
- **Small n.** Drift-refine's 0.70, 0.52 and 0.37 each rest on 60 controls (Wilson 0.57–0.80, 0.39–0.64, 0.26–0.49); the DoI-printings 7/10 is 0.40–0.89.
- **The blind challenge licenses "no gross pipeline fault and no false claim in 10 challenges", not a rate.** 2 of 2 clean keys is Wilson 0.34–1.00.
- **The coverage sentence mixed two frames.** The 0% is Virginia imprints of 1800–1820 (0 of 200, upper bound 1.9%); the 2.6–5.2% is US books of 1801–1822 surviving in research libraries (`results/coverage_estimate.md`). Neither counts imported books or stock printed before 1801.

## 4. Pre-registration

- Git starts at 2026-12-05 16:55:58 (commit 71f40fd). Every freeze before that rests on timestamps written inside the reports.
- The frozen threshold files live in `data/derived/`, which is untracked; reports record their hashes.
- `results/acceptance_rule.md` has a file birth time of 2026-12-04 20:56, after the first triage outputs (`data/derived/scan_triage/a2_untagged.json`, 20:18). A birth time can reflect a rewrite, so this shows only that the order cannot be proved.
- M8.22's freeze commit landed at 17:06:48; its real pass started at 17:03:13 *(audit reading of the run log)*.
- Most designs were not blind: the real statistic was known when the test was designed. The reports say so.

## 5. What was wrong on the page and in the verdict

Corrected on 2026-12-05 with this audit:
- "written out deliberately"; "share a pool of favorite numbers" as fact; "only a bare list fits" and "we did not test" headings; the superseded real-cipher figures (Borg 2.9, Copiale 13.2);
- "1–2% chance under fitted genuine scanning encoders" for the absence of small steps: the fitted scanners give about 10% (`results/B3_fabrication_model.md` §7);
- "each with its own planted-answer check";
- counts: B2 misprints (3, not 2), key-search tallies, 90 newspaper title-years, ledger rows.

## 6. What would strengthen it, cheapest first

1. Re-tabulate the stored edition-drift trials by edition period, with intervals clustered by pair.
2. Run held-out halves (A2) on the stored planted trials to get power-to-claim.
3. Re-band other languages at α = 0.01 from the stored simulations; rerun the number-rule nulls with 200 or more shuffles.
4. Stratify the refinement gain threshold by book size and re-flag from the stored candidates.
5. Run the full B3 fabrication analysis on B2 as a known-genuine target.
6. Replace the shift null with independent encoders fitted on B2, to settle the shared-pool question (`results/homophone_overlap.md`, "What would change the verdict").
7. Add 30 or more edition pairs for 1800–1830; plant B3- and B1-part-2-shaped keys in the period corpora.
8. Commit the numbering-specificity scan and H031's follow-up script; fill the ledger's stale bases.

## 7. Process changes

- Add a fourth claim type to the acceptance rule for positive claims, with a stated mapping from evidence to confidence words (by dated amendment; it applies only to claims not yet scored).
- Generate the verdict's tallies and the page's numbers from `results/hypothesis_ledger.json`.
- Track the frozen threshold files in git.
- Print α, n and a Wilson interval beside every band.

## Coverage of this audit

Checked and sound: B2 at 759/763 with the same four misses (738 with nothing fitted to B2, 756 as printed); the B1 split `[:206]` / `[206:]` everywhere (correction, double check of 2026-12-09: not everywhere; `beale/b1_two_part.py` and M5 §2b split at their own change point, `[:207]` / `[207:]`, and the ledger rows H016 and H114 and the verdict now say so); all eight edition-drift cell counts; the 19 rows of the unicity table; the blind-challenge hashes; M8.22's null and seeds; the human-random battery's account of its own changes; no threshold fitted on its own power replicates.

Not reached: the internals of the newspaper, reading-rule, DoI-printing and letter-stream scans; the corpus-pass and period-corpora code; `page_layout`, `gap_decode`; most of the page's 49 card sheets; `test_methods.json`; most appendix entries on people and theories.
