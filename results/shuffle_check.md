Status: done (2026-12-07 19:39:05). Post hoc check on two frozen passes; analysis plan frozen 2026-12-07 16:41:44 EST, before any shuffled copy was scored.

# M8.60 (H278): one-shuffle check of the matcher thresholds of M8.36b and M8.37

## Bottom line

- **M8.36b (period_targets_ocr), B3, hs1:** threshold 6.782; shuffled maximum 5.537, 0 unit(s) at or above; real pass maximum 5.230 (0 at or above). **Consistent.**
- **M8.36b (period_targets_ocr), B3, hs2:** threshold 6.782; shuffled maximum 6.100, 0 unit(s) at or above; real pass maximum 5.176 (0 at or above). **Consistent.**
- **M8.36b (period_targets_ocr), B1 (whole), hs1:** threshold 6.045; shuffled maximum 6.404, 1 unit(s) at or above; real pass maximum 5.757 (0 at or above). **Too low.**
- **M8.37 (period_web), B3, hs1:** threshold 7.103; shuffled maximum 5.763, 0 unit(s) at or above; real pass maximum 5.513 (0 at or above). **Consistent.**
- **M8.37 (period_web), B1 (whole), hs1:** threshold 6.996; shuffled maximum 7.223, 1 unit(s) at or above; real pass maximum 5.682 (0 at or above). **Too low.**
- **M8.36b (period_targets_ocr), B1 part 2, hs1:** threshold 7.522; shuffled maximum 4.428, 0 unit(s) at or above; real pass maximum 4.985 (0 at or above). **Consistent.**
- **M8.37 (period_web), B1 part 2, hs1:** threshold 6.280; shuffled maximum 5.237, 0 unit(s) at or above; real pass maximum 5.554 (0 at or above). **Consistent.**

## Result

One seeded shuffle of each cipher, scanned over every unit exactly as the real pass scanned it. Verdict by the frozen rule: **too low** if the shuffled copy has at least one unit at or above the frozen threshold, **consistent** if it has none.

| Pass | Cipher | Conv | Units (shuffled / real) | Frozen threshold | Shuffled: units at or above | Shuffled maximum | Shuffled 99.9% quantile | Real pass: maximum | Real: units at or above | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| M8.36b (period_targets_ocr) | B3 | hs1 | 753 / 753 | 6.782 | 0 | 5.537 | 5.484 | 5.230 | 0 | consistent |
| M8.36b (period_targets_ocr) | B3 | hs2 | 756 / 756 | 6.782 | 0 | 6.100 | 5.337 | 5.176 | 0 | consistent |
| M8.36b (period_targets_ocr) | B1 (whole) | hs1 | 748 / 748 | 6.045 | 1 | 6.404 | 5.544 | 5.757 | 0 | too low |
| M8.37 (period_web) | B3 | hs1 | 3,281 / 3,281 | 7.103 | 0 | 5.763 | 5.402 | 5.513 | 0 | consistent |
| M8.37 (period_web) | B1 (whole) | hs1 | 3,270 / 3,270 | 6.996 | 1 | 7.223 | 5.580 | 5.682 | 0 | too low |
| M8.36b (period_targets_ocr) | B1 part 2 (supplement) | hs1 | 748 / 748 | 7.522 | 0 | 4.428 | 4.335 | 4.985 | 0 | consistent |
| M8.37 (period_web) | B1 part 2 (supplement) | hs1 | 3,270 / 3,270 | 6.280 | 0 | 5.237 | 4.820 | 5.554 | 0 | consistent |

Five highest unit scores of each shuffled copy (and, in brackets, of the real pass):

- M8.36b (period_targets_ocr), B3, hs1: [5.537, 5.466, 5.002, 4.984, 4.984] ([5.23, 4.989, 4.873, 4.705, 4.65])
- M8.36b (period_targets_ocr), B3, hs2: [6.1, 5.09, 5.051, 5.046, 5.041] ([5.176, 5.143, 5.068, 5.015, 4.959])
- M8.36b (period_targets_ocr), B1 (whole), hs1: [6.404, 5.253, 5.076, 5.032, 5.021] ([5.757, 5.557, 5.51, 5.276, 5.253])
- M8.37 (period_web), B3, hs1: [5.763, 5.626, 5.471, 5.418, 5.36] ([5.513, 5.329, 5.29, 5.268, 5.214])
- M8.37 (period_web), B1 (whole), hs1: [7.223, 6.18, 5.629, 5.615, 5.484] ([5.682, 5.441, 5.297, 5.256, 5.206])
- M8.36b (period_targets_ocr), B1 part 2, hs1: [4.428, 4.304, 4.28, 4.279, 4.234] ([4.985, 4.891, 4.751, 4.523, 4.476])
- M8.37 (period_web), B1 part 2, hs1: [5.237, 4.907, 4.905, 4.837, 4.772] ([5.554, 5.264, 5.205, 5.097, 4.839])

### Crossings by shuffled copies

- m836b|B1|hs1: text T035, unit 15, rz 6.404 (z_ref 8.952), start word 374663; decode `motartorotsibittwataseattatatasapooesayapasttoepwatoabsareloasittasstinteetdiptassntiwattatwstsatteestteesostdatospsebenteeaassashaslcatstaaeaatatsoaptthewetnowptasdtomasfearttostrimaautteetdnpassawigpleetswugitobawetrassbttratoashoootbstoynatftonitweatgetestemceapetiiatlsspstoogtonsttaaasdoftsotsadowenrotiittestotdosatertfrtnoattadottalsiprertoesnotbtlacoiisaareasopatepswatinmetoottmifsisawbaistaantatcanseenretitasepittonreitsesstohtatitismatguttefteadbrtsssnermporatcassowceibsosadanaahhomtotaespiesapsisotnmoatofa`.
- m837|B1|hs1: text W021.D_025_145, unit 0, rz 7.223 (z_ref 7.245), start word 421; decode `wttoeadweatisateatappotaausscoetteaboooatossahasatodphopeseaotpaptosandstitnotooaottaaithitasiopooitasttoresacaotoapttarsaboopstcgarsoaasuolsoftotatotuhgtwpowatwhaontaidmofotsoistaidoowaoitsatsobstrtassbuadwensaasasodawseabaaishtrthiawtboamiahatatsoofabatoatatattlmftssoctoostattoaataodtoatstosstofbritattasccoatpacarappoteonanthtauteattasaowtowtidatnehosoftcstouttsoisabbtsertatetosatssaiedatssamodtothfuitisssttahasobtaatsatatoasdrootoftoohssbaattodasatoraeatoralamsdatacapetatswtehsbcotoopomaatwisetoupotsceidtalbolos`.

## Bands

None moves. This is a post hoc check on frozen passes; it re-bands nothing. If a verdict above is `too low`, the coordinator reconsiders that pass's frozen bands for that cipher (the real pass had no crossing, so no candidate is affected; what changes is how far the bands that rest on power at that threshold can be trusted).

## Pre-registration (frozen 2026-12-07 16:41:44 EST)

- **Post hoc check on two frozen passes.** M8.36b and M8.37 froze their matcher thresholds and scanned the real ciphers; M8.44's `posthoc` then found its own B1 threshold too low. This check was registered afterwards (H278, M8.60, 2026-12-07) and is not part of either pass's pre-registration. It makes no claim beyond what it states: a crossing is reported and changes no band by itself.
- **What is scanned.** For each cipher in {B3, B1 (whole)}, one seeded order-shuffled copy of its numbers (a permutation of the stored sequence; no key can fit it) is scanned through each of the two frozen passes, over the same texts, hyphen conventions and 24,000-start units as the pass scanned the real cipher: M8.36b (76 texts; B3 under hs1 and hs2, B1 under hs1) and M8.37 (1,471 texts; hs1). Supplementary, after the main scans and decided by the same rule: one shuffle of B1 part 2 (`B1[206:]`) through both passes. The same shuffled copy of a cipher goes through both passes.
- **Seeds.** `numpy.random.default_rng([860, k]).permutation(cipher)` with k = 0 for B3, 1 for B1 (whole), 2 for B1 part 2. The shuffle is drawn once, before any scan; it is not redrawn or selected.
- **Scan, unchanged.** Per unit: `newspapers.issue_scan(m836b.unit_slice(W, a, n, cp.maxc), newspapers.OCRCipher(shuffled cipher))` with `W` the pass's own stream (`m836b.stream`, `m837.ostream`) and the units from `m836b.units(len(W), cp.maxc)`, as `cmd_scan` (M8.36b) and `cmd_oscan` (M8.37) do. The unit's score is the highest rz of its candidates (the real pass's `rz_max`; its hit test is `rz_max >= threshold`). The unit count of every text must equal the real pass's; a mismatch stops the run. No setting is changed.
- **Threshold.** The frozen `rz_T_up95` of the pass and cipher, read from its `frozen.json` and refitted from its stored null for the check (the refit must reproduce it).
- **Decision rule (frozen).** A pass's threshold is called **too low** for a cipher if its shuffled copy has at least one unit at or above the threshold; **consistent** if it has none. Counts, the shuffled maximum, the real pass's maximum and the shuffled 99.9% quantile are reported beside it. A crossing is reported to the coordinator with the real pass's crossings reconsidered under it (the real passes had none), and changes no band by itself. A consistent verdict from one shuffle is one draw of the family's chance maximum, not a proof that the threshold is right; it says the threshold is not visibly too low.
- **What would change the verdict.** A different shuffle (a second seed) could cross where this one did not; a larger null for the threshold, or a floor above the null's own maximum, is the remedy M8.44 recorded for a crossing.
- **Compute.** If the total estimated from the real passes' own timings exceeded about 12 hours, the same random half of the units would be used for the shuffled scan and for a re-run of the real cipher. The estimate in the table below is below that; the full units are scanned.
- **Process.** One process, NUMBA_NUM_THREADS=2, resumable per text (progress in `data/derived/shuffle_check/`, `run.log`), run order M8.36b B3, M8.36b B1, M8.37 B3, M8.37 B1, then the B1 part 2 supplement. `touch data/derived/shuffle_check/STOP` stops it after the current text.

### What each pass froze, reproduced from its stored files

| Pass | Cipher | Conventions | Units (real pass) | Texts | Frozen threshold | Refit from stored null | Null maximum | Real pass: maximum rz | Real pass: units at or above |
|---|---|---|---|---|---|---|---|---|---|
| M8.36b (period_targets_ocr) | B3 | hs1 | 753 | 76 | 6.782 | 6.782 (reproduced) | 4.861 | 5.230 | 0 |
| M8.36b (period_targets_ocr) | B3 | hs2 | 756 | 76 | 6.782 | 6.782 (reproduced) | 4.861 | 5.176 | 0 |
| M8.36b (period_targets_ocr) | B1 (whole) | hs1 | 748 | 76 | 6.045 | 6.045 (reproduced) | 4.877 | 5.757 | 0 |
| M8.36b (period_targets_ocr) | B1 part 2 | hs1 | 748 | 76 | 7.522 | 7.522 (reproduced) | 4.339 | 4.985 | 0 |
| M8.37 (period_web) | B3 | hs1 | 3,281 | 1471 | 7.103 | 7.103 (reproduced) | 5.770 | 5.513 | 0 |
| M8.37 (period_web) | B1 (whole) | hs1 | 3,270 | 1471 | 6.996 | 6.996 (reproduced) | 5.395 | 5.682 | 0 |
| M8.37 (period_web) | B1 part 2 | hs1 | 3,270 | 1471 | 6.280 | 6.280 (reproduced) | 4.829 | 5.554 | 0 |

Compute estimate (the real passes' own summed per-text times, one process; a shuffled scan costs the same): 
| Pass | Cipher | Convention | Units | Real pass seconds | Hours |
|---|---|---|---|---|---|
| M8.36b (period_targets_ocr) | B3 | hs1 | 753 | 2,678 | 0.74 |
| M8.36b (period_targets_ocr) | B3 | hs2 | 756 | 2,399 | 0.67 |
| M8.36b (period_targets_ocr) | B1 (whole) | hs1 | 748 | 1,905 | 0.53 |
| M8.36b (period_targets_ocr) | B1 part 2 | hs1 | 748 | 1,091 | 0.30 |
| M8.37 (period_web) | B3 | hs1 | 3,281 | 5,438 | 1.51 |
| M8.37 (period_web) | B1 (whole) | hs1 | 3,270 | 4,697 | 1.30 |
| M8.37 (period_web) | B1 part 2 | hs1 | 3,270 | 2,520 | 0.70 |

Total for B3 and B1 (whole): **4.75 h**; with the B1 part 2 supplement: **5.76 h**. Both are under the 12 h at which the half-of-units fallback would apply, so every unit is scanned.

## Deviations

None after the freeze.

## What would change the verdict

A second shuffle of a cipher could cross where the first did not; one shuffle is one draw of the family's chance maximum. A `consistent` verdict means the threshold is not visibly too low, not that it is calibrated. A `too low` verdict is firm for what it says (a cipher with no key reached the threshold), and the remedy M8.44 recorded is a larger null or a floor above the null's own maximum.

## Coverage and limits

One shuffle per cipher; B3 and B1 (whole) are the brief's ciphers, B1 part 2 a supplement. The same shuffled copy went through both passes. Only the matcher statistic (rz) of each pass is checked; the exact-count families of M8.37 (sliding counts, unit rules, restarts, slip refinement, letter counts) are not part of this check.

## Files

- Code: `beale/m860_shuffle_check.py` (`reproduce`, `freeze`, `scan`, `report`).
- `results/shuffle_check.json`; `data/derived/shuffle_check/` (untracked except `frozen.json`): `reproduce.json`, `frozen.json`, `scan/`, `run.log`.
