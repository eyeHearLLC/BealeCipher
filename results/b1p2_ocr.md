Status: done (2026-12-08). Threshold and control power frozen 2026-12-08 00:40; the frozen gate (natural power >= 0.50) was not met, so the real pass was not run.

# M8.62 (H280): a statistic for B1 part 2 that survives OCR noise

## Bottom line

- **No pass was run: the frozen gate was not met.** The statistic finds a planted, Beale-slipped B1-part-2-shaped key in its real OCR copy 145/400 = 0.36 (0.32-0.41) of the time (the gate is 0.50). Band: **too weak to decide**. Nothing was scored against the real ciphers.
- B1 part 2: natural control power 145/400 = 0.36 (0.32-0.41); band too weak to decide. B1[207:]: 147/400 = 0.37 (0.32-0.42); band too weak to decide.
- Where the limit is (synthetic noise, B1 part 2): event rate 0.0: 50/60 = 0.83 (0.72-0.91), event rate 0.004: 46/60 = 0.77 (0.65-0.86), event rate 0.008: 44/60 = 0.73 (0.61-0.83), event rate 0.012: 34/60 = 0.57 (0.44-0.68), event rate 0.016: 35/60 = 0.58 (0.46-0.70), event rate 0.02: 24/60 = 0.40 (0.29-0.53), event rate 0.03: 14/60 = 0.23 (0.14-0.35).
- The earlier OCR-tolerant matcher (M8.36b, strided exact-count candidates) had power 3/304 = 0.01 for B1 part 2 on stored scans; this statistic reaches 0.36. On synthetic noise the power falls below 0.50 at about 0.0178 offset events per word; the bulk-book pairs measured 0.011 to 0.021, and the natural controls also carry edition drift, clustered errors and run drops, so they sit below the synthetic curve.

## Question

Can a statistic for B1 part 2 (`B1[206:]`, 314 numbers, largest 2,906, so a key length of 2,906 words) tolerate the word-count noise of scanned books and Beale's own counting slips, so that a scanned source can say something about it? M8.36b's matcher found a planted key 1% of the time; M8.22's slip-proof search covers clean text only.

## Design

**Why the earlier matcher fails.** Its candidates are the best exact-count start of each window of 60 starts. A cipher number names a word 1 to 2,906 words into the key, so one offset event (a split, merge, drop or insertion, about 1 in 70 words in the bulk-book pairs) shifts everything after it, and the true start is no longer the best exact-count start of its window.

**Stage 1, per-number drift DP (`ndp`).** The sorted cipher numbers c_k name OCR words a + c_k - 1 + D_k. D is a path whose step between neighboring numbers costs -log2 P(step | gap) bits under a two-scale Poisson model (small steps from OCR events and Beale's +-1 slips, +-10 steps from his marker slips). Each letter carries unigram evidence, so the path is an exact Viterbi over all starts at once (0.08 s for 24,000 starts). Unigram evidence alone is weak (a correct decode gains about 0.2 bit per letter against a sampling sd of about 27 bits for 314 letters), so its job is only to rank candidates.

**Stage 2, refinement.** The 16 best stage-1 peaks of a unit go through `newspapers.ocr_refine_batch` (M8.8, parameters unchanged); S is the refined z.

## Pre-registration

Frozen 2026-12-08 00:40:58 (local time), before any real cipher was scored with this statistic. Frozen file: `data/derived/b1p2_ocr/frozen.json` (untracked folder, force-added; its content is in `results/b1p2_ocr.json` under `frozen`). The commit that holds it carries the proof of order.

- **Statistic.** Stage 1: per-number drift DP (`ndp`) over every start of a scan unit, step model rates x1.0, cost scale 2.0; stage 2: the 16 best stage-1 peaks (radius 12) refined by M8.8's OCR matcher at its frozen parameters; S = z_ref, standardized with the unit's own mean and sd of the exact-count sliding score. Chosen on pilot seeds (`pilot.json`, rule in `design.json`).
- **Unit and family.** Units of 24,000 consecutive starts; the pass would cover 69,044,644 OCR words of the 658 accepted pairs in 2,907 units, so K = 46,512 candidates (16 per unit).
- **Null.** 1,500 real OCR units (random pair, random place), each scanned with B1 part 2 and with B1[207:] shuffled afresh; every candidate's z_ref pooled; generalized Pareto tail above the 0.99 quantile, bootstrap upper 95%, family-wise alpha = 0.01 over K.

| Cipher | Null candidates | Null max | GPD point | **Threshold (upper 95%)** |
|---|---|---|---|---|
| B1 part 2 (`B1[206:]`, 314 numbers) | 48,000 | 7.273 | 7.4417 | **7.8194** |
| B1[207:] (313 numbers) | 48,000 | 7.303 | 7.4417 | **7.8194** |

**Controls.** Beale-like slips (5 in 81 ten-word intervals; +1 60%, -1 20%, +10 15%, -10 5%), B1-part-2 number distribution, English prose plaintext. Natural: key numbered on the clean Gutenberg copy of an accepted pair, searched in a unit of its real OCR copy (OCR noise and edition drift as they are). Synthetic: a clean slice re-noised at a swept event rate (split 55%, merge 20%, drop 12%, insert 13%; initial garble 1.2%). Found: a candidate whose decode matches at least 25% of the planted plaintext and whose z_ref is at or above the threshold.

| Natural controls | B1 part 2 (`B1[206:]`, 314 numbers) | B1[207:] (313 numbers) |
|---|---|---|
| all pairs | 145/400 = 0.36 (0.32-0.41) | 147/400 = 0.37 (0.32-0.42) |
| older books (t1) | 57/201 = 0.28 (0.23-0.35) | 55/201 = 0.27 (0.22-0.34) |
| later books (t2) | 88/199 = 0.44 (0.38-0.51) | 92/199 = 0.46 (0.39-0.53) |

Natural trials tried 400, located in the OCR copy 400 (a trial whose key start could not be matched in the OCR copy is dropped and redrawn).

| Synthetic event rate (per word) | B1 part 2 (`B1[206:]`, 314 numbers) | B1[207:] (313 numbers) |
|---|---|---|
| 0.0 | 50/60 = 0.83 (0.72-0.91) | 49/60 = 0.82 (0.70-0.89) |
| 0.004 | 46/60 = 0.77 (0.65-0.86) | 46/60 = 0.77 (0.65-0.86) |
| 0.008 | 44/60 = 0.73 (0.61-0.83) | 43/60 = 0.72 (0.59-0.81) |
| 0.012 | 34/60 = 0.57 (0.44-0.68) | 34/60 = 0.57 (0.44-0.68) |
| 0.016 | 35/60 = 0.58 (0.46-0.70) | 34/60 = 0.57 (0.44-0.68) |
| 0.02 | 24/60 = 0.40 (0.29-0.53) | 24/60 = 0.40 (0.29-0.53) |
| 0.03 | 14/60 = 0.23 (0.14-0.35) | 14/60 = 0.23 (0.14-0.35) |

**Gate and bands.** The real pass runs only if the natural-control power for B1 part 2 is at least 0.50. Bands by acceptance rule C: closed at 0.80 or more, evidence against 0.50-0.80, too weak to decide below 0.50. Frozen outcome: natural power 145/400 = 0.36 (0.32-0.41); real pass **not run**.

## Result

The real pass was not run (the frozen gate was not met). Nothing was scored against the real ciphers.

## Bands

| Cipher | Natural control power | Band |
|---|---|---|
| B1 part 2 (`B1[206:]`, 314 numbers) | 145/400 = 0.36 (0.32-0.41) | too weak to decide (no pass run) |
| B1[207:] (313 numbers) | 147/400 = 0.37 (0.32-0.42) | too weak to decide (no pass run) |

## Deviations

- **Threshold rule.** The first threshold fit was per target (9.19 and 7.35 from the same kind of null, because the Pareto shape is not stable on 240 exceedances). I changed it to one fit on both targets pooled (7.82) after seeing those two numbers and before any control was scored against it; interim control power was first read with the pooled threshold. No real cipher entered the null or the controls.
- The first design was stage 1 alone (rz of the DP score among window-best starts). Pilot seeds showed its power near zero even with slips only, because a unigram score over 314 letters separates a true start by about 2.7 sd against a null maximum near 4 sd (`pilot_stage1_only.json`); stage 2 was added before the null and the controls were run. No real cipher was scored with either version.

## What would change the verdict

- A cleaner copy of the same books: proofread text, or OCR with an offset-event rate well under the point where the synthetic power falls below 0.50 (about 0.018 per word). The later books (t2) already reach 0.44-0.46, so a source of that quality with a few more points of power would clear the gate and could then be passed once.
- A wider candidate list or a better refinement start (for example the stage-1 path as the refinement's initial profile, as M8.22 did for clean text) might lift the natural power; I did not test either, so they are untried, not ruled out.
- Even at power 0.50 or more, a null on scanned books would be at most evidence against: closure needs 0.80, which this statistic does not reach even on noise-free text with Beale's slips (0.83 at rate 0, interval 0.72-0.91).

## Not verified

- Plaintext is English prose; a list-like plaintext would be weaker (M8.22's cell: 0.54 against 0.85 on clean text).
- Natural controls need the key's start to be locatable in the OCR copy by a 25-word exact match, which favors clean passages.
- The pass covers the 658 accepted pairs' OCR copies only, not other scanned books.
