Status: done (2026-12-07). Computation complete; see the Result section. Workstream M8.57 (H275).

# M8.57: power of the period-corpora pass for B3- and B1-part-2-shaped keys

## Question

The period-corpora pass (`results/period_corpora.md`; 449M words in 10,945 documents of Evans-TCP, ECCO-TCP, DocSouth and Wright American Fiction, plus smaller sources) closed word-count keys for B3, B1 and B1 part 2. Its end-to-end control was B2 on the Declaration (763 numbers), found at z 12.5 to 15.0 in 10 of 10 real Evans files. B3 has 618 numbers (largest 975) and B1 part 2 has 314 numbers (largest 2,906), and Beale numbered with slips. What fraction of such keys, planted in the pass's own corpora and run through the pass's own scan, threshold and slip refinement, would it have flagged, and how many of those would have survived acceptance rule A2 (held-out halves)?

## Design

- **Hosts.** For each corpus (Evans, ECCO, DocSouth, Wright) and target, up to 300 documents drawn at random without replacement from the pass's English-group documents with a unique id and at least (largest number + 250) words. Multi-member ids (174 in ECCO, 74 in DocSouth) are excluded because the pass stored one result row per member under a shared id, so a stored row cannot be tied to its member. Other-Latin documents (193) are not sampled. The same hosts, start and plaintext are used at all three slip rates.
- **Plants.** A word-count key shaped like B3 or B1 part 2 (the target's own number distribution as weights, `drift_refine.number_weights`), planted at a random start of the host and numbered on the host itself (the copy that is scanned), with `drift_refine.slipped_numbering` at slip rates 0, 0.03 and the Declaration's 5/81 = 0.0617, and `drift_refine.encode`. Plaintext: a name list (`b3_fabrication_model.names_list`) or English prose (a random offset in a Gutenberg body of `edition_drift`'s power-test pairs), half each.
- **Conventions.** The encoder numbers the host under one of its distinct streams drawn at random: hyphenated word as one (h1), as two (hs), or every encoded line-end break separating the pieces, hyphenated as two (eol, the third convention). Every distinct stream of the host is then scanned, as the real pass did.
- **Real pass's settings, all imported unchanged.** Scan: `drift_refine.text_stats` (`m6_keysearch.slide_scores` with P4, z against the host's own mean and standard deviation over all starts), the statistic `gutenberg_scan._quad` stores, threshold z >= 7.0. Refinement: `period_corpora.refine`'s rule: shortlist of K = 300 per target (the 300th largest per-document best scan z among the pass's English-group documents), `drift_refine.refine_batch` with `DEFAULTS` (penalty 30, window 12, steps, 8 segments, 40 iterations), gain threshold = the stored family-wise (alpha 0.01, K = 300) values. A2: `m850_power_to_claim._a2_scan` and `_a2_refined`, both halves z_heldout >= 3.0.
- **Reproduction of the real pass (`verify.json`, run before freezing).** With the stored code, scan z, start, mean and sd of 12 real documents (3 per corpus, 2 targets) equal the stored values exactly, and the refinement gains of 6 of the top rows of `refine.json` equal the stored gains exactly. The shortlist pool of all 10 sources reproduces `refine.json`'s n_docs (10,750 for B3 and 10,004 for B1 part 2). Two stored-pass quirks were found and handled: (1) ids shared by several members of one source (see Hosts), and (2) `refine.json` records 13 B3 and 14 B1 part 2 word-count mismatches between scan time and refinement time, all in those shared-id documents. Nothing needed to stop the work.

## Pre-registration

Frozen 2026-12-07 (the time is in `data/derived/period_planted/frozen.json`, `frozen_at`, and in the commit that carries it). Everything that the computation uses is in that file, including the host manifest (2,400 hosts: the document, plaintext type, convention) and the seed 2026120701; every draw is seeded from it.

**Settings read from the stored pass.**

| Setting | Value |
|---|---|
| Scan threshold | z >= 7.0, found at the best start within +-12 of the true start in the encoder's own stream |
| Shortlist cutoff (300th largest per-document best z, English group, all 10 sources) | B3 4.7649; B1 part 2 4.9433 |
| Refinement gain threshold (alpha 0.01, K = 300, English) | B3 2.503; B1 part 2 2.223 |
| Refinement parameters | `drift_refine.DEFAULTS` |
| A2 | both halves z_heldout >= 3.0; decode-tag variant also needs decode IOC <= 0.12 |

**Rules.**

1. **Flag** = scan found, or (the document's best stream is the encoder's stream, its global best start is within +-12 of the true start, its best z reaches the shortlist cutoff, and the refinement gain from that start reaches the threshold). This is the pass's own flag rule, with the true start standing in for "the document's best start".
2. **Claim** = flagged and A2 passes by the flagged route (scan route: A2 of the sliding scan; refinement route: A2 of the refined half-fit). The A2 miss rate is (flagged - claimed) / flagged.
3. **Also reported (secondary).** The same without the shortlist condition (gain >= threshold at the best start within +-12: the `drift_refine` / M8.54 convention); by plaintext, by encoder convention, by host length (under or at least 20,000 words), and claim with the decode tag.
4. **Cells.** Corpus x target x slip rate: up to 300 trials each (at least 60 required), 24 cells, 7,200 trials in all. Intervals: Wilson 95%, no continuity correction.
5. **Band** of each cell by the C table of `results/acceptance_rule.md`, applied to the point estimate of power to claim (closed >= 0.80, evidence against 0.50 to 0.80, too weak to decide < 0.50); the lower Wilson bound's band is shown next to it. The coordinator rebands.
6. **Not covered, stated in advance.** Other-Latin documents; keys numbered on a different edition than the one scanned (M8.58 and `edition_drift`); keys that are not word-count keys (verse, line, paragraph, section-restart, item-number, letter-count and alpha families); plants are not embedded in the host text (the host is the key copy), so there is no OCR or transcription drift between copies; a plant is credited only in the encoder's own stream at the true start (no cross-stream credit).

A smoke test of 12 trials (hosts 0 of each corpus and target, three slip rates) ran in a scratch folder before this freeze to check that the code runs and to time it; its rows were discarded and none enters any table. Nothing planted was scored with the final manifest before this commit.

## Result

**Where we landed.** The period-corpora pass would have flagged and claimed a B3- or B1-part-2-shaped word-count key almost surely if it had no slips (0.99 to 1.00 in all 8 corpus-target cells at zero slips), but its power falls steeply with Beale-like slips, and for B1-part-2-shaped keys it is low at any slip rate. Pooled over the four corpora (7,200 planted keys, 300 per cell):

| Target | Slip rate | Power to flag | Power to claim (flag and A2) | Band of the claim |
|---|---|---|---|---|
| B3 (618 numbers) | 0 | 1.00 | 1.00 | closed |
| B3 | 0.03 | 0.71 [0.69, 0.74] | 0.70 [0.67, 0.73] | evidence against |
| B3 | 0.062 (the Declaration's) | 0.50 [0.48, 0.53] | 0.49 [0.46, 0.51] | too weak to decide (just below the line) |
| B1 part 2 (314 numbers) | 0 | 1.00 | 1.00 | closed |
| B1 part 2 | 0.03 | 0.44 [0.41, 0.47] | 0.39 [0.37, 0.42] | too weak to decide |
| B1 part 2 | 0.062 | 0.18 [0.16, 0.20] | 0.15 [0.13, 0.17] | too weak to decide |

- **No corpus differs materially.** Evans, ECCO, DocSouth and Wright are within sampling error of each other at each target and slip rate (B3 at the Declaration's rate: 0.46 to 0.52 claim; B1 part 2: 0.10 to 0.18), except that Wright's A2 miss rate is higher (0.09 for B3 and 0.34 for B1 part 2 at that rate, against 0.01 to 0.12 elsewhere).
- **The shortlist is the bottleneck, not the scan or the refinement.** The pass refined only the top K = 300 documents by scan z (cutoff z 4.76 for B3, 4.94 for B1 part 2). With slips, a plant's scan z often falls below that cutoff although the refinement would have recovered it. Without the shortlist condition (secondary table below, the convention of `results/drift_refine.md`), power to flag at the Declaration's rate is 0.95 for B3 and 0.71 for B1 part 2.
- **A2 then removes many of those.** Without the shortlist, 36% of B3 flags and 75% of B1-part-2 flags at the Declaration's rate fail A2 (a slipped key's halves are fitted with a constant start). Power to claim without the shortlist is 0.61 for B3 and 0.18 for B1 part 2 at that rate; at slip rate 0.03 it is 0.80 and 0.44. In the primary rule the A2 miss rate is small (0.02 to 0.03 for B3, 0.10 to 0.15 for B1 part 2) because the shortlist has already removed the weakly detected plants.
- **Routes.** At the Declaration's rate for B3, the scan alone flags 0.33 and the shortlisted refinement 0.34, with 0.50 for either. For B1 part 2 the two routes flag 0.08 and 0.13, with 0.18 for either.
- **Name-list plaintexts are harder than prose** (B3 at the Declaration's rate: 0.41 against 0.56 claim; B1 part 2: 0.10 against 0.20). Convention and host length matter little (tables below). Median constant-offset accuracy of the plants at the Declaration's rate is 0.58 (B3) and 0.45 (B1 part 2), so these are keys the pipeline's own calibration treats as the hard case.

**Restated coverage sentence for the period-corpora closures.** The period-corpora pass closes word-count keys for B3, B1 and B1 part 2 in Evans-TCP, ECCO-TCP, DocSouth and Wright only for keys numbered without slips on the scanned copy (found 0.99 to 1.00 of the time, B3- and B1-part-2-shaped, in each of the four corpora). For keys with Beale-like slips the pass has power 0.70 (B3) and 0.39 (B1 part 2) at a slip rate of 0.03 and 0.49 (B3) and 0.15 (B1 part 2) at the Declaration's rate of 0.062, which by the C table is "evidence against" for B3 at 0.03 and "too weak to decide" elsewhere. It does not cover keys numbered on a different edition than the one scanned (M8.58, `edition_drift`), other-Latin documents, or any non-word-count family.

**Band per cell.** Bands are in the tables below (the coordinator rebands). In short: zero slips closed in all 8 corpus-target cells; B3 at 0.03 evidence against in all four corpora (claim 0.67 to 0.76); B3 at the Declaration's rate 0.46 to 0.52 (evidence against in ECCO, too weak to decide in the other three, with the lower bounds below 0.50 in all four); B1 part 2 at 0.03 and 0.062 too weak to decide in every cell.


### Power by corpus, target and slip rate

Each cell is the share of planted keys flagged (power to flag, the pass's own rule) and the share that were flagged and passed A2 (power to claim), with Wilson 95% intervals; the A2 miss rate is the share of flagged keys that failed A2.

**B3** (618 numbers, largest 975)

| Corpus | Slip rate | n | Power to flag | Power to claim | A2 miss | Band (claim) | Band (lower bound) |
|---|---|---|---|---|---|---|---|
| evans | 0 | 300 | 0.99 [0.98, 1.00] | 0.99 [0.98, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| evans | 0.03 | 300 | 0.77 [0.72, 0.81] | 0.76 [0.71, 0.80] | 0.01 [0.00, 0.04] | evidence against | evidence against |
| evans | doi | 300 | 0.49 [0.43, 0.54] | 0.48 [0.43, 0.54] | 0.01 [0.00, 0.04] | too weak to decide | too weak to decide |
| ecco | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| ecco | 0.03 | 300 | 0.68 [0.62, 0.73] | 0.67 [0.62, 0.72] | 0.00 [0.00, 0.03] | evidence against | evidence against |
| ecco | doi | 300 | 0.53 [0.48, 0.59] | 0.52 [0.47, 0.58] | 0.02 [0.01, 0.05] | evidence against | too weak to decide |
| docsouth | 0 | 300 | 1.00 [0.98, 1.00] | 1.00 [0.98, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| docsouth | 0.03 | 300 | 0.70 [0.65, 0.75] | 0.70 [0.64, 0.75] | 0.00 [0.00, 0.03] | evidence against | evidence against |
| docsouth | doi | 300 | 0.47 [0.41, 0.52] | 0.46 [0.40, 0.51] | 0.02 [0.01, 0.06] | too weak to decide | too weak to decide |
| wright | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| wright | 0.03 | 300 | 0.71 [0.65, 0.76] | 0.68 [0.62, 0.73] | 0.04 [0.02, 0.08] | evidence against | evidence against |
| wright | doi | 300 | 0.53 [0.47, 0.59] | 0.48 [0.43, 0.54] | 0.09 [0.05, 0.14] | too weak to decide | too weak to decide |
| **all four** | 0 | 1200 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| **all four** | 0.03 | 1200 | 0.71 [0.69, 0.74] | 0.70 [0.67, 0.73] | 0.02 [0.01, 0.03] | evidence against | evidence against |
| **all four** | doi | 1200 | 0.50 [0.48, 0.53] | 0.49 [0.46, 0.51] | 0.03 [0.02, 0.05] | too weak to decide | too weak to decide |

**B1_part2** (314 numbers, largest 2906)

| Corpus | Slip rate | n | Power to flag | Power to claim | A2 miss | Band (claim) | Band (lower bound) |
|---|---|---|---|---|---|---|---|
| evans | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| evans | 0.03 | 300 | 0.40 [0.35, 0.46] | 0.38 [0.32, 0.43] | 0.06 [0.03, 0.12] | too weak to decide | too weak to decide |
| evans | doi | 300 | 0.19 [0.15, 0.24] | 0.17 [0.13, 0.21] | 0.12 [0.06, 0.23] | too weak to decide | too weak to decide |
| ecco | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| ecco | 0.03 | 300 | 0.45 [0.39, 0.50] | 0.39 [0.34, 0.45] | 0.12 [0.07, 0.19] | too weak to decide | too weak to decide |
| ecco | doi | 300 | 0.19 [0.15, 0.24] | 0.18 [0.14, 0.22] | 0.09 [0.04, 0.19] | too weak to decide | too weak to decide |
| docsouth | 0 | 300 | 1.00 [0.98, 1.00] | 1.00 [0.98, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| docsouth | 0.03 | 300 | 0.44 [0.38, 0.50] | 0.40 [0.35, 0.46] | 0.09 [0.05, 0.15] | too weak to decide | too weak to decide |
| docsouth | doi | 300 | 0.17 [0.13, 0.22] | 0.15 [0.12, 0.20] | 0.10 [0.04, 0.21] | too weak to decide | too weak to decide |
| wright | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| wright | 0.03 | 300 | 0.47 [0.41, 0.53] | 0.40 [0.35, 0.46] | 0.14 [0.09, 0.21] | too weak to decide | too weak to decide |
| wright | doi | 300 | 0.16 [0.12, 0.20] | 0.10 [0.07, 0.14] | 0.34 [0.22, 0.48] | too weak to decide | too weak to decide |
| **all four** | 0 | 1200 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| **all four** | 0.03 | 1200 | 0.44 [0.41, 0.47] | 0.39 [0.37, 0.42] | 0.10 [0.08, 0.13] | too weak to decide | too weak to decide |
| **all four** | doi | 1200 | 0.18 [0.16, 0.20] | 0.15 [0.13, 0.17] | 0.15 [0.11, 0.21] | too weak to decide | too weak to decide |

### Without the shortlist condition (secondary)

Flag = scan found or gain >= threshold at the best start within +-12 of the true start (no K = 300 shortlist), as in `results/drift_refine.md`.

**B3**

| Corpus | Slip rate | n | Power to flag | Power to claim | A2 miss | Band (claim) | Band (lower bound) |
|---|---|---|---|---|---|---|---|
| evans | 0 | 300 | 0.99 [0.98, 1.00] | 0.99 [0.98, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| evans | 0.03 | 300 | 0.99 [0.98, 1.00] | 0.83 [0.78, 0.87] | 0.16 [0.13, 0.21] | closed | evidence against |
| evans | doi | 300 | 0.93 [0.89, 0.95] | 0.61 [0.56, 0.67] | 0.34 [0.29, 0.40] | evidence against | evidence against |
| ecco | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| ecco | 0.03 | 300 | 0.99 [0.98, 1.00] | 0.81 [0.76, 0.85] | 0.18 [0.14, 0.23] | closed | evidence against |
| ecco | doi | 300 | 0.95 [0.92, 0.97] | 0.68 [0.62, 0.73] | 0.29 [0.24, 0.35] | evidence against | evidence against |
| docsouth | 0 | 300 | 1.00 [0.98, 1.00] | 1.00 [0.98, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| docsouth | 0.03 | 300 | 1.00 [0.98, 1.00] | 0.79 [0.74, 0.83] | 0.21 [0.17, 0.26] | evidence against | evidence against |
| docsouth | doi | 300 | 0.95 [0.92, 0.97] | 0.60 [0.54, 0.65] | 0.37 [0.32, 0.43] | evidence against | evidence against |
| wright | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| wright | 0.03 | 300 | 0.98 [0.96, 0.99] | 0.77 [0.72, 0.81] | 0.22 [0.17, 0.27] | evidence against | evidence against |
| wright | doi | 300 | 0.96 [0.93, 0.97] | 0.55 [0.50, 0.61] | 0.42 [0.37, 0.48] | evidence against | too weak to decide |
| **all four** | 0 | 1200 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| **all four** | 0.03 | 1200 | 0.99 [0.98, 1.00] | 0.80 [0.78, 0.82] | 0.19 [0.17, 0.22] | closed | evidence against |
| **all four** | doi | 1200 | 0.95 [0.93, 0.96] | 0.61 [0.58, 0.64] | 0.36 [0.33, 0.38] | evidence against | evidence against |

**B1_part2**

| Corpus | Slip rate | n | Power to flag | Power to claim | A2 miss | Band (claim) | Band (lower bound) |
|---|---|---|---|---|---|---|---|
| evans | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| evans | 0.03 | 300 | 0.89 [0.85, 0.92] | 0.44 [0.38, 0.49] | 0.51 [0.45, 0.57] | too weak to decide | too weak to decide |
| evans | doi | 300 | 0.74 [0.68, 0.78] | 0.20 [0.16, 0.25] | 0.72 [0.66, 0.78] | too weak to decide | too weak to decide |
| ecco | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| ecco | 0.03 | 300 | 0.91 [0.88, 0.94] | 0.44 [0.38, 0.50] | 0.52 [0.46, 0.58] | too weak to decide | too weak to decide |
| ecco | doi | 300 | 0.72 [0.67, 0.77] | 0.22 [0.17, 0.27] | 0.70 [0.63, 0.76] | too weak to decide | too weak to decide |
| docsouth | 0 | 300 | 1.00 [0.98, 1.00] | 1.00 [0.98, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| docsouth | 0.03 | 300 | 0.89 [0.85, 0.92] | 0.45 [0.39, 0.51] | 0.50 [0.44, 0.56] | too weak to decide | too weak to decide |
| docsouth | doi | 300 | 0.71 [0.66, 0.76] | 0.18 [0.14, 0.22] | 0.75 [0.69, 0.81] | too weak to decide | too weak to decide |
| wright | 0 | 300 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] | 0.00 [0.00, 0.01] | closed | closed |
| wright | 0.03 | 300 | 0.87 [0.83, 0.91] | 0.42 [0.37, 0.48] | 0.52 [0.46, 0.58] | too weak to decide | too weak to decide |
| wright | doi | 300 | 0.68 [0.63, 0.73] | 0.12 [0.09, 0.16] | 0.82 [0.77, 0.87] | too weak to decide | too weak to decide |
| **all four** | 0 | 1200 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | closed | closed |
| **all four** | 0.03 | 1200 | 0.89 [0.87, 0.91] | 0.44 [0.41, 0.47] | 0.51 [0.48, 0.54] | too weak to decide | too weak to decide |
| **all four** | doi | 1200 | 0.71 [0.69, 0.74] | 0.18 [0.16, 0.20] | 0.75 [0.72, 0.78] | too weak to decide | too weak to decide |

### By plaintext, encoder convention and host length (all four corpora pooled)

**Plaintext**

| Target | Slip rate | Group | n | Power to flag | Power to claim |
|---|---|---|---|---|---|
| B3 | 0 | names | 600 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B3 | 0 | prose | 600 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B3 | 0.03 | names | 600 | 0.68 [0.64, 0.71] | 0.66 [0.62, 0.70] |
| B3 | 0.03 | prose | 600 | 0.75 [0.71, 0.78] | 0.74 [0.70, 0.77] |
| B3 | doi | names | 600 | 0.43 [0.39, 0.47] | 0.41 [0.37, 0.45] |
| B3 | doi | prose | 600 | 0.58 [0.54, 0.62] | 0.56 [0.52, 0.60] |
| B1_part2 | 0 | names | 600 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B1_part2 | 0 | prose | 600 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B1_part2 | 0.03 | names | 600 | 0.35 [0.32, 0.39] | 0.31 [0.27, 0.34] |
| B1_part2 | 0.03 | prose | 600 | 0.52 [0.48, 0.56] | 0.48 [0.44, 0.52] |
| B1_part2 | doi | names | 600 | 0.12 [0.10, 0.15] | 0.10 [0.07, 0.12] |
| B1_part2 | doi | prose | 600 | 0.23 [0.20, 0.27] | 0.20 [0.17, 0.24] |

**Encoder convention**

| Target | Slip rate | Group | n | Power to flag | Power to claim |
|---|---|---|---|---|---|
| B3 | 0 | eol | 203 | 1.00 [0.98, 1.00] | 1.00 [0.98, 1.00] |
| B3 | 0 | h1 | 474 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B3 | 0 | hs | 523 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B3 | 0.03 | eol | 203 | 0.82 [0.76, 0.86] | 0.81 [0.75, 0.86] |
| B3 | 0.03 | h1 | 474 | 0.73 [0.68, 0.76] | 0.71 [0.67, 0.75] |
| B3 | 0.03 | hs | 523 | 0.66 [0.62, 0.70] | 0.65 [0.61, 0.69] |
| B3 | doi | eol | 203 | 0.53 [0.46, 0.60] | 0.52 [0.45, 0.59] |
| B3 | doi | h1 | 474 | 0.50 [0.46, 0.54] | 0.47 [0.43, 0.52] |
| B3 | doi | hs | 523 | 0.50 [0.45, 0.54] | 0.48 [0.44, 0.53] |
| B1_part2 | 0 | eol | 200 | 1.00 [0.98, 1.00] | 1.00 [0.98, 1.00] |
| B1_part2 | 0 | h1 | 509 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B1_part2 | 0 | hs | 491 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B1_part2 | 0.03 | eol | 200 | 0.51 [0.44, 0.58] | 0.46 [0.39, 0.53] |
| B1_part2 | 0.03 | h1 | 509 | 0.41 [0.36, 0.45] | 0.36 [0.32, 0.40] |
| B1_part2 | 0.03 | hs | 491 | 0.44 [0.40, 0.49] | 0.40 [0.36, 0.45] |
| B1_part2 | doi | eol | 200 | 0.26 [0.20, 0.32] | 0.23 [0.18, 0.30] |
| B1_part2 | doi | h1 | 509 | 0.17 [0.14, 0.20] | 0.14 [0.11, 0.17] |
| B1_part2 | doi | hs | 491 | 0.15 [0.12, 0.19] | 0.13 [0.10, 0.16] |

**Host length**

| Target | Slip rate | Group | n | Power to flag | Power to claim |
|---|---|---|---|---|---|
| B3 | 0 | ge20k | 650 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B3 | 0 | lt20k | 550 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B3 | 0.03 | ge20k | 650 | 0.70 [0.66, 0.73] | 0.68 [0.64, 0.71] |
| B3 | 0.03 | lt20k | 550 | 0.73 [0.69, 0.76] | 0.73 [0.69, 0.76] |
| B3 | doi | ge20k | 650 | 0.48 [0.44, 0.52] | 0.45 [0.41, 0.49] |
| B3 | doi | lt20k | 550 | 0.53 [0.49, 0.57] | 0.53 [0.49, 0.57] |
| B1_part2 | 0 | ge20k | 688 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B1_part2 | 0 | lt20k | 512 | 1.00 [0.99, 1.00] | 1.00 [0.99, 1.00] |
| B1_part2 | 0.03 | ge20k | 688 | 0.44 [0.40, 0.47] | 0.38 [0.35, 0.42] |
| B1_part2 | 0.03 | lt20k | 512 | 0.44 [0.40, 0.49] | 0.41 [0.37, 0.45] |
| B1_part2 | doi | ge20k | 688 | 0.17 [0.14, 0.20] | 0.13 [0.11, 0.16] |
| B1_part2 | doi | lt20k | 512 | 0.19 [0.16, 0.23] | 0.17 [0.14, 0.21] |

## Deviations

- **Concurrent copies of the run (2026-12-07).** The first foreground start hit the tool's time limit and I restarted the job while earlier copies were still running; up to three copies appended to `trials.jsonl` at once and two of them wrote the same host cache files. 92 rows carried a read error (`BadZipFile`, `EOFError`) from a half-written cache file. I removed those rows (keeping the first complete row per trial key), checked that no cache file was corrupt, stopped every copy and re-ran the missing trials. A rerun of 40 random finished trials gave identical z, gain, flag, claim and A2 values, so trials are deterministic and the table rests on exactly 7,200 unique trials (one per corpus, target, host and slip rate). The 174 duplicate rows that differed from their first copy were error rows.
- **Hosts with shared ids excluded** (174 ECCO and 74 DocSouth ids): stated in the design before the freeze, listed here because it narrows the host population slightly.
- **Shortlist pool.** The first draft of the freeze took the shortlist cutoff from the four corpora only (10,455 documents); the pass's pool has 10 sources (10,750 and 10,004 documents, as `refine.json` says). I corrected it before the freeze commit; the committed `frozen.json` has the correct cutoffs (4.7649 and 4.9433). The host count was likewise raised from 120 to 300 per corpus and target before the freeze.
- Nothing else changed after the freeze commit (`d4de447`).

## What would change the verdict

- A key with no slips would have been found; a slipped key would often not have been, mainly because of the K = 300 shortlist. Re-refining a longer shortlist (K = 3,000 or all English documents, with its higher family-wise gain threshold) would raise power to flag; the secondary table shows the ceiling without the shortlist, but A2 then fails for many slipped plants, so power to claim would rise only to about 0.61 (B3) and 0.18 (B1 part 2) at the Declaration's rate.
- Raising A2's power for slipped keys (a held-out test that refines the half-fit, as `a2_refined` does) is the other lever.
- A real hit in a period corpus would still go through acceptance rule A1 to A7 in full.
