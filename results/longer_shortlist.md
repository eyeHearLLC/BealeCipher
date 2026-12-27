Status: done (2026-12-07). Workstream M8.67 (H285). Pre-registration frozen and committed (91d5509) before any real candidate past rank 300 was refined; the real pass is a null at K = 3,000 and at all English documents.

# M8.67: the period-corpora pass re-refined from a longer shortlist

## Question

M8.57 (`results/period_planted.md`) found that the period-corpora pass refined only the top K = 300 documents per target by scan z, and that this shortlist limited its power to flag slipped B3- and B1-part-2-shaped keys. If the shortlist is lengthened to K = 3,000 (or to every English document), with the family-wise gain threshold that the longer list requires, how much does power to flag and to claim (flag and rule A2) rise, what is the ceiling, and does any real cipher score above the new threshold in the documents ranked 301 to 3,000?

## Design

- **Planted side, nothing re-planted.** Every M8.57 trial row (7,200: Evans, ECCO, DocSouth, Wright x B3, B1 part 2 x slip 0, 0.03, 0.0617 x 300 hosts) stores the host's best scan z over its streams (`z_scan_doc`), the best stream (`cand_stream`), the offset of the global best start from the true start, the refinement gain from the in-window best start, and the A2 halves. The M8.57 flag and claim rules are re-applied with another cutoff and gain threshold: shortlisted = the best stream is the encoder's stream, its global best start is within +-12 of the true start, and its scan z reaches the K-th largest per-document best z among English-group documents of the pass's ten sources; refined flag = shortlisted and gain >= the family-wise (alpha 0.01) threshold for that K; flag = scan found (z >= 7) or refined flag; claim = flag and A2 by the flagged route (both halves z_heldout >= 3.0). When the global best start is within the window it equals the in-window best start, so the stored gain is the gain the real pass's refinement would obtain. A higher K raises the gain threshold, so every refined flag at K > 300 already has its A2 halves stored.
- **K values.** 300 (M8.57's own; reproduced as a gate), 1,000, 3,000 (primary) and all English documents (10,750 for B3, 10,004 for B1 part 2; no cutoff).
- **Gain threshold.** `drift_refine.tail_threshold(tail_zconst_ge_3.5, K, 0.01)` from `results/drift_refine_calibration.json`, exactly as `period_corpora.refine` computes it (for K = 300: 2.503 and 2.223, equal to `refine.json`).
- **Reproduction gate.** With K = 300 the derivation reproduces M8.57's stored `flagged`, `claimed` and `claimed_tag` for all 7,200 rows (0 mismatches) before anything else is computed.
- **Real pass.** `beale/m867_longer_shortlist.py real`: the candidates of `period_corpora.refine` (English-group stored rows of the ten sources, best of the three streams, ranked by scan z), refined with `drift_refine.refine_batch` from the stored start, `DEFAULTS`, summarized against the stored mean and sd. Ranks 1 to 3,000 per target are refined (and, if time allows, all ranks as a secondary). Ids shared by several members of one source are matched to their member by word count (the stored pass kept the last member; this is a deviation that can only remove spurious word-count mismatches).
- **Not covered** (as M8.57): other-Latin documents (the pass already refined all 195 and 114 of them), keys numbered on another edition, non-word-count families, no OCR or edition drift between copies, plants credited only at the true start in the encoder's own stream.

## Pre-registration

Frozen 2026-12-07 (time in `data/derived/longer_shortlist/frozen.json`, `frozen_at`, and in the commit that carries it). No real cipher had been refined at K > 300 when this was written. The freeze stage computed the thresholds and the control power from M8.57's stored plants (planted keys only) and checked the reproduction gate.

| Setting | B3 | B1 part 2 |
|---|---|---|
| English documents in the pool | 10,750 | 10,004 |
| Gain threshold, K = 300 / 1,000 / 3,000 / all (alpha 0.01) | 2.503 / 2.707 / 2.893 / 3.110 | 2.223 / 2.455 / 2.667 / 2.899 |
| Shortlist cutoff z, K = 300 / 1,000 / 3,000 | 4.765 / 4.509 / 4.214 | 4.943 / 4.685 / 4.388 |

**Real-pass decision rule (frozen).** A real candidate in ranks 1 to 3,000 is flagged if its refinement gain is at least the K = 3,000 threshold (2.893 for B3, 2.667 for B1 part 2). Any flag goes through acceptance rule A1 to A7 in full before anyone calls it a find; it is reported to the coordinator and the run stops. If nothing is flagged the real pass is a null at this K, banded by the control power below. The secondary "all" threshold (3.110, 2.899) applies to ranks beyond 3,000 if they are refined.

**Control power at each K (planted keys, all four corpora pooled, Wilson 95%; the coordinator rebands).**

**B3**

| K | Slip rate | n | Gain threshold | Shortlist cutoff z | Power to flag | Power to claim | A2 miss | Band (claim) | Band (lower bound) |
|---|---|---|---|---|---|---|---|---|---|
| 300 | 0 | 1200 | 2.503 | 4.765 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| 300 | 0.03 | 1200 | 2.503 | 4.765 | 0.71 [0.69, 0.74] | 0.70 [0.67, 0.73] | 0.02 [0.01, 0.03] | evidence against | evidence against |
| 300 | doi | 1200 | 2.503 | 4.765 | 0.50 [0.48, 0.53] | 0.49 [0.46, 0.51] | 0.03 [0.02, 0.05] | too weak to decide | too weak to decide |
| 1000 | 0 | 1200 | 2.707 | 4.509 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| 1000 | 0.03 | 1200 | 2.707 | 4.509 | 0.73 [0.71, 0.76] | 0.71 [0.68, 0.73] | 0.03 [0.02, 0.05] | evidence against | evidence against |
| 1000 | doi | 1200 | 2.707 | 4.509 | 0.52 [0.49, 0.55] | 0.50 [0.47, 0.52] | 0.05 [0.04, 0.07] | too weak to decide | too weak to decide |
| 3000 | 0 | 1200 | 2.893 | 4.214 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| 3000 | 0.03 | 1200 | 2.893 | 4.214 | 0.75 [0.72, 0.77] | 0.72 [0.69, 0.74] | 0.04 [0.03, 0.06] | evidence against | evidence against |
| 3000 | doi | 1200 | 2.893 | 4.214 | 0.55 [0.52, 0.57] | 0.51 [0.48, 0.54] | 0.07 [0.05, 0.09] | evidence against | too weak to decide |
| all | 0 | 1200 | 3.11 | none | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| all | 0.03 | 1200 | 3.11 | none | 0.76 [0.74, 0.79] | 0.72 [0.70, 0.75] | 0.05 [0.04, 0.07] | evidence against | evidence against |
| all | doi | 1200 | 3.11 | none | 0.57 [0.54, 0.60] | 0.51 [0.49, 0.54] | 0.10 [0.08, 0.13] | evidence against | too weak to decide |

**B1_part2**

| K | Slip rate | n | Gain threshold | Shortlist cutoff z | Power to flag | Power to claim | A2 miss | Band (claim) | Band (lower bound) |
|---|---|---|---|---|---|---|---|---|---|
| 300 | 0 | 1200 | 2.223 | 4.943 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| 300 | 0.03 | 1200 | 2.223 | 4.943 | 0.44 [0.41, 0.47] | 0.39 [0.37, 0.42] | 0.10 [0.08, 0.13] | too weak to decide | too weak to decide |
| 300 | doi | 1200 | 2.223 | 4.943 | 0.18 [0.16, 0.20] | 0.15 [0.13, 0.17] | 0.15 [0.11, 0.21] | too weak to decide | too weak to decide |
| 1000 | 0 | 1200 | 2.455 | 4.685 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| 1000 | 0.03 | 1200 | 2.455 | 4.685 | 0.46 [0.43, 0.49] | 0.40 [0.37, 0.43] | 0.14 [0.11, 0.17] | too weak to decide | too weak to decide |
| 1000 | doi | 1200 | 2.455 | 4.685 | 0.18 [0.16, 0.21] | 0.15 [0.13, 0.17] | 0.20 [0.15, 0.25] | too weak to decide | too weak to decide |
| 3000 | 0 | 1200 | 2.667 | 4.388 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| 3000 | 0.03 | 1200 | 2.667 | 4.388 | 0.48 [0.45, 0.51] | 0.40 [0.37, 0.43] | 0.17 [0.14, 0.20] | too weak to decide | too weak to decide |
| 3000 | doi | 1200 | 2.667 | 4.388 | 0.19 [0.17, 0.21] | 0.15 [0.13, 0.17] | 0.24 [0.19, 0.30] | too weak to decide | too weak to decide |
| all | 0 | 1200 | 2.899 | none | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| all | 0.03 | 1200 | 2.899 | none | 0.50 [0.47, 0.53] | 0.39 [0.37, 0.42] | 0.22 [0.18, 0.25] | too weak to decide | too weak to decide |
| all | doi | 1200 | 2.899 | none | 0.20 [0.18, 0.22] | 0.14 [0.12, 0.16] | 0.28 [0.23, 0.34] | too weak to decide | too weak to decide |

**Claim ceiling from rule A2.** Lengthening the shortlist raises power to claim by at most 0.02 (B3) and 0.00 (B1 part 2) at 0.03 and the Declaration's slip rates, because the gain threshold rises with K almost as fast as the shortlist admits keys, and because refinement starts from the scan's best start, which for a slipped key is usually not the true start (the secondary column of M8.57, which started from the true start, reached 0.95 and 0.71 to flag). The ceiling with all English documents refined is 0.51 (B3) and 0.14 (B1 part 2) at the Declaration's rate, 0.72 and 0.39 at 0.03. Even a start oracle (M8.57's no-shortlist table) would claim only 0.61 and 0.18 at the Declaration's rate, because 36% (B3) and 75% (B1 part 2) of its flags fail A2: a slipped key's halves are fitted with a constant start. So the verdict for slipped keys cannot reach "closed" by lengthening the shortlist; it needs a better start rule or a slip-tolerant A2.

## Result

**Where we landed.** Lengthening the shortlist from K = 300 to 3,000 (or to every English document) barely moves the period corpora's power for slipped keys, and the real ciphers show nothing: no B3 or B1-part-2 candidate in any English document reaches even the old K = 300 threshold beyond rank 300.

**Power (planted keys, 1,200 per row, four corpora pooled; full tables with Wilson intervals under Pre-registration).**

| Target | Slip rate | Claim at K = 300 (M8.57) | Claim at K = 3,000 | Claim, all English documents | Band at K = 3,000 (point / lower bound) |
|---|---|---|---|---|---|
| B3 | 0 | 1.00 | 1.00 | 1.00 | closed |
| B3 | 0.03 | 0.70 | 0.72 [0.69, 0.74] | 0.72 | evidence against / evidence against |
| B3 | 0.062 (Declaration's) | 0.49 | 0.51 [0.48, 0.54] | 0.51 | evidence against / too weak to decide |
| B1 part 2 | 0 | 1.00 | 1.00 | 1.00 | closed |
| B1 part 2 | 0.03 | 0.39 | 0.40 [0.37, 0.43] | 0.39 | too weak to decide |
| B1 part 2 | 0.062 | 0.15 | 0.15 [0.13, 0.17] | 0.14 | too weak to decide |

Power to flag rises more (B3 at the Declaration's rate 0.50 to 0.55, B1 part 2 0.18 to 0.19), but the higher family-wise gain threshold (2.503 to 2.893 for B3, 2.223 to 2.667 for B1 part 2) and A2 take it back: the A2 miss rate among flags rises from 0.03 to 0.07 (B3) and from 0.15 to 0.24 (B1 part 2) at the Declaration's rate. The only cell whose point-estimate band changes is B3 at the Declaration's rate (0.49, too weak, to 0.51, evidence against), and its lower bound stays in "too weak to decide". Corpora, plaintexts and host lengths behave as in M8.57 (sub-tables in `results/longer_shortlist.json`).

**Claim ceiling (rule A2).** With every English document refined the claim power is 0.72 (B3) and 0.39 (B1 part 2) at slip 0.03 and 0.51 and 0.14 at the Declaration's rate. Two things hold it there. The refinement starts from the scan's best start, and for a slipped key that is usually not the true start: a start oracle (M8.57's no-shortlist table) would flag 0.95 and 0.71. And A2 fails for 36% (B3) and 75% (B1 part 2) of those oracle flags, because a slipped key's halves are fitted with a constant start. So no shortlist length can take a slipped key to "closed"; lifting the ceiling needs a start rule that refines several top starts per document, or an A2 that refits slips per half.

**Real pass (the frozen rule: gain at least the K = 3,000 threshold, ranks 1 to 3,000 per target).** 5,961 distinct candidates were refined for ranks 1 to 3,000 (the English lists contain repeated stored rows: 2,983 distinct of 3,000 for B3, 2,978 for B1 part 2); then, as a secondary, every English candidate (B3 10,667 distinct of 10,750; B1 part 2 9,920 of 10,004). No errors, no word-count mismatches.

| Target | List | Threshold | Flagged | Largest gain (document) |
|---|---|---|---|---|
| B3 | ranks 1 to 300 | 2.503 | 0 | 1.517 (Wright VAC7305) |
| B3 | ranks 1 to 3,000 | 2.893 | 0 | 1.730 (ECCO K042319, rank 2,838) |
| B3 | all English (secondary) | 3.110 | 0 | 2.554 (Evans N10956, rank 10,694) |
| B1 part 2 | ranks 1 to 300 | 2.223 | 0 | 1.101 (ia_txt holybiblecontain1816newy) |
| B1 part 2 | ranks 1 to 3,000 | 2.667 | 0 | 1.402 (Wright VAC6068, rank 2,136) |
| B1 part 2 | all English (secondary) | 2.899 | 0 | 1.830 (Evans N23432, rank 9,999) |

In ranks 301 to 3,000 no candidate reaches even the K = 300 threshold (largest gains 1.73 and 1.40). B1 (whole) was not refined by the stored pass and is not covered here.

**Band per cipher.** B3 and B1 part 2, word-count keys in the English documents of the ten sources: a null at K = 3,000 with the control power above. B3, no slips: closed. B3, slips of 0.03: evidence against (control 0.72). B3 at the Declaration's rate: evidence against by point estimate, too weak to decide by the lower bound (0.51). B1 part 2 with slips: too weak to decide (0.40, 0.15); no slips: closed. The coordinator rebands.

**Reproduction.** For single-member ids the refinement reproduces the stored `refine.json` top rows exactly (15 rows, max difference 0.000). For the rows whose id is shared by several members of a source, the stored pass refined the wrong member (its stored gains of up to 1.57 and 1.64 are not reproduced; the matched member gives up to 1.28 and 0.79): a stored-pass quirk, found in M8.57, that cannot change a closure because no gain is near a threshold.


## Deviations

- The planted power is derived from M8.57's stored trials instead of a fresh planting (the brief says "from M8.57's stored trials"); the reproduction gate shows the derivation equals M8.57's own stored flags and claims.
- Shared-id members are matched by word count in the real pass (see Design).
- **Degenerate candidates (secondary list only).** Two B1-part-2 candidates at ranks 10,003 and 10,004 (Evans N16251 and N27639, end-of-line stream of 2,906 words) have one scan start and sd 0 in the stored pass, so their gain divides by about 0 (4e10, 1.4e11). They are not candidates; they are excluded from the report stage's tables and listed in the JSON. They lie outside the frozen K = 3,000 rule; I changed only the report stage after the freeze commit (the real-pass and freeze code are unchanged).
- Compute: CPU only. Two worker processes, about 6 minutes for K = 3,000 and 7 further minutes for the rest. `beale/gpu_refine.py` does not exist and `results/stride60.md` has no parity gate, so the GPU route was not available.

## What would change the verdict

- A real candidate in ranks 301 to 3,000 with gain at least the K = 3,000 threshold, passing A1 to A7.
- A start rule that does not rely on the scan's best start (refining from several top starts per document), or an A2 that refits slips per half, would be needed to lift power to claim for slipped keys above the ceiling stated here.
