Status: done (2026-12-10). Threshold and control power frozen 2026-12-10 13:50; the frozen gate (natural power >= 0.50) was not met, so the real pass was not run.

# M8.81 (H299): B1 part 2 OCR statistic refined from the stage-1 path, and 64 peaks

## Bottom line

- **No pass was run: the frozen gate was not met.** The configuration chosen on the pilot, a16 (16 peaks + stage-1 path), finds a planted, Beale-slipped B1-part-2-shaped key in its real OCR copy 181/400 = 0.45 (0.40-0.50) of the time (gate 0.50). Nothing was scored against the real ciphers.
- B1 part 2 (`B1[206:]`): 181/400 = 0.45 (0.40-0.50), band too weak to decide. B1[207:]: 185/400 = 0.46 (0.41-0.51), band too weak to decide.
- Power of every configuration tried, natural controls, family-wise alpha 0.01: base16 (M8.62: 16 peaks) 139/400 = 0.35 (0.30-0.40); a16 (16 peaks + stage-1 path) 181/400 = 0.45 (0.40-0.50); b64 (64 peaks) 138/400 = 0.34 (0.30-0.39); ab64 (64 peaks + stage-1 path) 193/400 = 0.48 (0.43-0.53).
- Item (a), the stage-1 path as a starting profile, is what helps: at 16 peaks it raises natural power from 0.35 to 0.45 (later books, t2: 0.43 to 0.56). Item (b), 64 peaks, does not help on its own (0.35): the larger family raises the threshold by about as much as the extra candidates gain. Both together reach 193/400 = 0.48 (0.43-0.53), the highest of the four, but the pilot chose a16 and the choice stands.
- The gate is missed by 19 trials (0.45 against 0.50). B1 part 2 stays **too weak to decide** for scanned books.

## Question

M8.62 (`results/b1p2_ocr.md`) built a two-stage OCR-robust statistic for B1 part 2 and reached natural power 0.36 against a gate of 0.50. It left two items untried: (a) the stage-1 Viterbi path as the refinement's initial profile; (b) a wider candidate list. Do either or both lift the natural power to the gate, on M8.62's own units, null and controls?

## Design

Stage 1 is M8.62's per-number drift DP (`ndp`, step model x1.0, scale 2.0) and its peaks (radius 12). Stage 2 refines each peak with M8.8's matcher (`newspapers.ocr_refine_batch`, frozen parameters: a constant-offset chain and four context-free Viterbi chains, the best penalized total kept). Item (a) adds one more chain: the same ICM started from the stage-1 traceback path (`m862_b1p2_ocr.trace_core`, offsets +-40, one offset per occupied number), kept if its penalized total is higher. Item (b) refines the 64 best peaks instead of 16. The four configurations come out of one computation per unit (the first 16 peaks of 64 are M8.62's 16), so they are scored on identical units.

## Pre-registration

Frozen 2026-12-10 13:50:53 (local time), before any real cipher was scored with these configurations. Frozen file: `data/derived/b1p2_stage1/frozen.json` (force-added; its content is in `results/b1p2_stage1.json` under `frozen`). The commit that holds it is the proof of order.

- **Pilot and choice.** Rule written 2026-12-10 12:48:53 (`design_rule.json`, committed before the pilot ran): the configuration with the most pilot natural trials found for B1 part 2, at each configuration's own pilot threshold; ties to the cheaper. Pilot seeds only (500 null units, 200 natural trials, seeds 881001 and 881002). Chosen 2026-12-10 13:03:10: **a16 (16 peaks + stage-1 path)**, before the null and controls below ran.

| Pilot | Threshold | B1 part 2 found |
|---|---|---|
| base16 (M8.62: 16 peaks) | 8.583 | 61/200 = 0.30 (0.24-0.37) |
| a16 (16 peaks + stage-1 path) | 7.8737 | 103/200 = 0.52 (0.45-0.58) |
| b64 (64 peaks) | 8.8619 | 59/200 = 0.29 (0.24-0.36) |
| ab64 (64 peaks + stage-1 path) | 9.4619 | 75/200 = 0.38 (0.31-0.44) |

- **Family.** 4 configurations tried (base16 counted because it was scored on the pilot). Each has its threshold at alpha = 0.01 / 4 = 0.0025 over its own K (pass units x peaks), so all four together hold family-wise alpha 0.01; the real pass uses the chosen configuration only.
- **Null.** M8.62's 1,500 null units, regenerated with M8.62's seed and draws (same OCR units, same shuffles of B1 part 2 and B1[207:]); every candidate's z pooled over both targets; generalized Pareto tail above the 0.99 quantile, bootstrap upper 95% (as M8.62).
- **Controls.** M8.62's 400 natural trials regenerated with its seed and draws (same pairs, same planted keys with Beale-like slips, same OCR units). Found: a candidate whose decode matches at least 25% of the planted plaintext and whose z is at or above the configuration's threshold.
- **Selftest.** base16 reproduces M8.62's stored null z values and natural-control candidates exactly (`selftest.json`, first 3 units and trials: difference 0.000, same starts and decodes).

| Configuration | K | Null max | GPD point | **Threshold** | B1 part 2 (`B1[206:]`) natural | B1[207:] natural |
|---|---|---|---|---|---|---|
| base16 (M8.62: 16 peaks) | 46,512 | 7.303 | 7.4717 | **7.9393** | 139/400 = 0.35 (0.30-0.40) | 142/400 = 0.35 (0.31-0.40) |
| a16 (16 peaks + stage-1 path) (chosen) | 46,512 | 7.5 | 7.7091 | **8.2865** | 181/400 = 0.45 (0.40-0.50) | 185/400 = 0.46 (0.41-0.51) |
| b64 (64 peaks) | 186,048 | 7.792 | 7.8855 | **8.2348** | 138/400 = 0.34 (0.30-0.39) | 140/400 = 0.35 (0.30-0.40) |
| ab64 (64 peaks + stage-1 path) | 186,048 | 7.792 | 7.9178 | **8.2784** | 193/400 = 0.48 (0.43-0.53) | 196/400 = 0.49 (0.44-0.54) |

| Natural controls, chosen configuration | B1 part 2 (`B1[206:]`, 314 numbers) | B1[207:] (313 numbers) |
|---|---|---|
| all pairs | 181/400 = 0.45 (0.40-0.50) | 185/400 = 0.46 (0.41-0.51) |
| older books (t1) | 69/201 = 0.34 (0.28-0.41) | 69/201 = 0.34 (0.28-0.41) |
| later books (t2) | 112/199 = 0.56 (0.49-0.63) | 116/199 = 0.58 (0.51-0.65) |

Natural trials tried 400, located in the OCR copy 400.

**Gate.** The real pass runs only if the chosen configuration's natural power for B1 part 2 is at least 0.50. Frozen outcome: 181/400 = 0.45 (0.40-0.50); real pass **not run**. Bands by acceptance rule C: closed at 0.80 or more, evidence against 0.50-0.80, too weak to decide below 0.50.

## Result

The real pass was not run (the frozen gate was not met). Nothing was scored against the real ciphers.

Per configuration, natural controls (400 trials, M8.62's), each at its own threshold (alpha 0.01 / 4 over its K):

| Configuration | Threshold | B1 part 2 all | older (t1) | later (t2) | B1[207:] all |
|---|---|---|---|---|---|
| base16 (M8.62: 16 peaks) | 7.9393 | 139/400 = 0.35 (0.30-0.40) | 53/201 = 0.26 (0.21-0.33) | 86/199 = 0.43 (0.36-0.50) | 142/400 = 0.35 (0.31-0.40) |
| a16 (16 peaks + stage-1 path) | 8.2865 | 181/400 = 0.45 (0.40-0.50) | 69/201 = 0.34 (0.28-0.41) | 112/199 = 0.56 (0.49-0.63) | 185/400 = 0.46 (0.41-0.51) |
| b64 (64 peaks) | 8.2348 | 138/400 = 0.34 (0.30-0.39) | 55/201 = 0.27 (0.22-0.34) | 83/199 = 0.42 (0.35-0.49) | 140/400 = 0.35 (0.30-0.40) |
| ab64 (64 peaks + stage-1 path) | 8.2784 | 193/400 = 0.48 (0.43-0.53) | 77/201 = 0.38 (0.32-0.45) | 116/199 = 0.58 (0.51-0.65) | 196/400 = 0.49 (0.44-0.54) |

## Bands

| Cipher | Natural control power (chosen) | Band |
|---|---|---|
| B1 part 2 (`B1[206:]`, 314 numbers) | 181/400 = 0.45 (0.40-0.50) | too weak to decide (no pass run) |
| B1[207:] (313 numbers) | 185/400 = 0.46 (0.41-0.51) | too weak to decide (no pass run) |

## Deviations

- None to the frozen design. The pilot thresholds (500 null units) were less stable than the full ones (1,500 units): ab64's pilot threshold was 9.46 against 8.28 on the full null, which put it behind a16 on the pilot (75 against 103 of 200). On the full null and controls ab64 scores 0.48 and a16 0.45; neither reaches 0.50, so the choice does not change the outcome.
- base16 here has threshold 7.94, not M8.62's 7.82, because this family counts four configurations (alpha 0.01 / 4). Its candidates and z values are M8.62's exactly (all 1,500 null units and all 400 natural trials checked: difference 0, same z_key in every trial).
- M8.62's synthetic-noise sweep was not rerun; the brief asked for the natural controls and the null.

## What would change the verdict

- The later books (t2) already pass 0.50 with the stage-1 chain (0.56 for a16, 0.58 for ab64). A pass restricted to sources of that OCR quality, or a cleaner copy of the older books (M8.84), could clear a gate frozen for that subset (a16 t2 interval 0.49-0.63, so not assured). That would be a new pre-registration (a new family), not a re-read of this one.
- Combining (a) and (b) on a larger pilot is worth 0.03 on these controls, too little to reach 0.50 on all pairs by itself.
- Even above 0.50 a null on scanned books would be at most evidence against: closure needs 0.80.

## Not verified

- Plaintext is English prose; a list-like plaintext would be weaker (M8.22: 0.54 against 0.85 on clean text).
- Natural controls need the key's start to be locatable in the OCR copy by a 25-word exact match, which favors clean passages (as in M8.62).
- The pass would cover the 658 accepted pairs' OCR copies only.
