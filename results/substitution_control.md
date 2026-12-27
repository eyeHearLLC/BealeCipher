# M8.27 (H014): planted control and family-wise threshold for M5's simple-substitution layer

Status: done (2026-12-06). Band: **closed** for B1, B3 and B1 part 2 (planted control found 100% of the time at the frozen threshold; real ciphers below it).

## Where we landed

M5's simple-substitution result is now a closure, not just a null. Nothing in the 69 Declaration-numbering variants turns B1 or B3 into English through a one-to-one (or many-to-one) letter substitution.

| Target | Frozen threshold (family-wise alpha = 0.01) | Planted-control power | Real best score | Verdict |
|---|---|---|---|---|
| B1 (520 numbers) | -4.757 | 40 / 40 = **1.00** (Wilson 95%: 0.91 – 1.00) | -4.856 (fresh sweep, and M5 as regenerated 2026-12-09 with the photo-corrected numbering; M5's file of 2026-12-04 held -4.842) | below threshold, z +0.4 (+0.7 for -4.842); **closed** |
| B3 (618 numbers) | -4.805 | 40 / 40 = **1.00** (0.91 – 1.00) | -4.832 (M5 and fresh sweep agree) | below threshold, z +2.4, rank 3 of 101 (p = 0.030); **closed** |
| B1 part 2, `B1[206:]` (314 numbers; extension) | -4.594 | 30 / 30 = **1.00** (0.89 – 1.00) | -4.692 (fresh sweep only; M5 never ran it) | below threshold, z +0.2; **closed** |

- The planted plaintexts score about -4.26 to -4.29 on average and -4.55 to -4.78 at worst. The real ciphers' best scores (-4.69 to -4.86) sit with the nulls, 0.4 to 0.6 below a typical planted text. A real English text hidden under one of these variants would have been far above the threshold.
- B3's real best is the closest call: third highest of 101, p = 0.030, so it misses the frozen alpha = 0.01 threshold by 0.027 and sits at the usual overfit level. Its best "decode" is the degenerate `esetssnteseeeserseessessisnessstsseeieseeessaerein…`, the many-to-one signature M5 described, and no variant came near the planted scores.
- M5's z-scores came from 10 nulls: +1.4 for B1 (for the -4.842 its file held when this workstream ran; +0.3 for -4.856 in the file regenerated 2026-12-09 with the photo-corrected numbering) and +1.9 for B3 (+2.1 in the regenerated file; its best score is unchanged). Against 100 nulls they are +0.4 for B1 (+0.7 for -4.842) and +2.4 (B3). The B3 z is larger because the null spread is tighter than M5 had estimated, and it is still not a find by the acceptance rule.

**Coverage.** 69 extraction variants of Beale's DoI numbering (key length 1312): first, last, second or third letter of word n; letter n of the letter stream (with and without wrap); word counted from the end; first letter of word n + k for k = -30…+30; numbers above 1312 wrapped or dropped. Second layer: simple substitution only (a permutation of the alphabet, or many-to-one, found by 3 × 400,000 annealing steps). Whole B1 (520), whole B3 (618) and, as an extension, `B1[206:]` (314). Not covered: B1 part 1 alone, `B1[207:]`, other second layers (M5 handled those separately), plaintext that is not English, and ciphers with Beale-style slips of ±1 inside the substituted text (the control has out-of-range numbers but no ±1 slips).

## Question

M5 ran 69 extraction variants of Beale's numbering on B1 and B3, each followed by `m5_doi_variants.mono_best`, a simple-substitution annealer that allows many-to-one maps and so overfits. Its best scores (-4.84 for B1 at the time, -4.86 since M5 was regenerated on 2026-12-09 with the photo-corrected numbering; -4.83 for B3) were at their order-shuffled nulls (10 nulls each), but M5 had no planted positive control for this layer. A null with no measured power does not close anything. This workstream adds the control and a family-wise threshold from enough nulls to set alpha = 0.01.

## Design

**Statistic.** The best `mono_best` quadgram score over the 69 variants (the quantity M5 reports as its "best real"). `mono_best` is M5's own function, unchanged (3 restarts, 400,000 iterations, lam = 1.0, beta = 0, t0 = 0.03, seed = the replicate index). Variants whose intermediate text is identical (for example `first` and `first_drop_big`) are solved once; the solver is deterministic for a given text and seed, so this saves time and changes nothing.

**Null.** An order-shuffled copy of the target through all 69 variants (`beale/m827_substitution_control.py`, tasks `null_*`). The family-wise threshold is the exact-rank value: with N null maxima, a real maximum strictly above the k-th largest has permutation p <= k/(N+1), with k = floor(0.01 (N+1)), at least 1.

**Planted control.** Each plant has the target's length, its number range (1 to its largest in-range number) and its out-of-range count (numbers above 1312, drawn from the target's own: B1 has 11, B1 part 2 has 5, B3 has none). Recipe:
1. Pick one of the 69 variants at random and a random permutation of the alphabet.
2. Take a passage of held-out English: one of the 50 Gutenberg texts in `data/corpus/keys` that are not in the n-gram training set (`data/corpus/gutenberg`), excluding the Declaration, the Constitution, the complete Shakespeare (pg100) and one play (pg1279). The draws used 31 different texts; the largest shares were pg3600 (Montaigne), pg674, pg4705 and pg1184. The encoded plaintext must score at least -4.6 on the quadgram model (B2's plaintext scores -4.15; the plants average -4.23 to -4.29).
3. For each plaintext letter p, draw a number uniformly from the numbers whose letter under the chosen variant is the permuted letter. A plaintext letter whose permuted letter no number can give under that variant is skipped (mean 14 letters per B1 plant, 25 per B3 plant, 6 per part 2 plant; the plant is redrawn if the result scores below -4.6).
4. Replace randomly placed numbers by Beale-like out-of-range numbers at the target's count.
5. Run the same 69-variant sweep.

A plant is **found** if the best-scoring variant is the planted variant or an equivalent one (same intermediate text, or the `first` / `first_wrap` / `first_drop_big` group) and its score exceeds the threshold. Power is the fraction found, with a Wilson 95% interval. The wrong-variant check counts plants where a non-equivalent variant also exceeds the threshold (a chance exceedance).

## Pre-registration

**Frozen 2026-12-05 23:30 EST** (B1 and B3), committed as `eefa0c3` at 23:30:45, and **2026-12-06 00:32 EST** (B1 part 2), committed as `bd05b22` at 00:33:08. Both were computed from order-shuffled nulls and planted ciphers only. M5's real best scores were seen before this design was written (a limit on how blind the design was); they were not read again, and no real cipher was swept, until after each commit. The numbers are in `data/derived/substitution_control/frozen.json` and `frozen_B1p2.json` (committed by force, since `data/derived/` is untracked).

| Target | Nulls N | k | Threshold | Null max, mean ± sd | Gumbel 99th percentile (cross-check) | Plants found | Power | Wilson 95% | Non-planted variant also above threshold |
|---|---|---|---|---|---|---|---|---|---|
| B1 | 100 | 1 | **-4.757** | -4.872 ± 0.040 | -4.746 | 40 / 40 | 1.00 | 0.91 – 1.00 | 1 / 40 |
| B3 | 100 | 1 | **-4.805** | -4.923 ± 0.038 | -4.802 | 40 / 40 | 1.00 | 0.91 – 1.00 | 0 / 40 |
| B1 part 2 | 100 | 1 | **-4.594** | -4.701 ± 0.039 | -4.577 | 30 / 30 | 1.00 | 0.89 – 1.00 | 1 / 30 |

With N = 100 the rule has k = 1: the threshold is the null maximum, with p = 1/101 = 0.0099, just inside 0.01. The Gumbel fit lands within 0.017 of it, and the results below do not change under either. Power does not hinge on the exact threshold: the weakest plant's best score was -4.545 (B1), -4.749 (B3) and -4.549 (part 2), each above its threshold and its Gumbel value. In one B1 plant the planted variant `first` alone scored -4.776, below the threshold, but its equivalent `first_wrap` (which also decodes the out-of-range numbers) scored -4.332 and was the best variant, so the plant counts as found.

## Result

| Target | Real best (variant) | Threshold | Margin | z vs 100 nulls | Rank among 101 | Above threshold? |
|---|---|---|---|---|---|---|
| B1, M5's file of 2026-12-04 (numbering before the photo correction) | -4.842 (`third`) | -4.757 | -0.085 | +0.7 | 24 (p = 0.238) | no |
| B1, fresh sweep (seed 0) | -4.856 (`first_offset-16`) | -4.757 | -0.099 | +0.4 | 30 (p = 0.297) | no |
| B3, M5's stored value | -4.832 (`from_end`) | -4.805 | -0.027 | +2.4 | 3 (p = 0.030) | no |
| B3, fresh sweep (seed 0) | -4.832 (`from_end`) | -4.805 | -0.027 | +2.4 | 3 (p = 0.030) | no |
| B1 part 2, fresh sweep (seed 0) | -4.692 (`first_offset+26`) | -4.594 | -0.098 | +0.2 | 37 (p = 0.366) | no |

**Why B1 has two real values.** A fresh seed-0 sweep reproduces M5's B3 best exactly (-4.832) but gives -4.856 for B1, not the -4.842 that M5's file held at the time: 16 of B1's 69 variant scores differed from that file (5 of B3's, none of them the maximum). The cause is that `data/derived/doi_beale.json` was rebuilt on 2026-12-05 12:21, after M5 ran (2026-12-04); the annealer is deterministic, so a changed word list gives a different intermediate text and a different local optimum. This was confirmed on 2026-12-09: `results/M5_B1.json`, regenerated with the photo-corrected numbering, gives -4.856 (`first_offset-16`) and equals the fresh sweep in all 69 variants; the regenerated `results/M5_B3.json` likewise equals the fresh B3 sweep in all 69 (best still -4.832, `from_end`). Either value is far below the threshold. The same instability shows how large the annealer's own noise is: the same variant's score moves by up to 0.2 between nearly identical texts, which is why the null is the per-variant maximum over 69 sweeps and not a single score.

**Wrong-variant case.** For plants, the best non-planted variant averages -4.85 (B1), -4.90 (B3) and -4.70 (part 2), i.e. null-like. The threshold was exceeded by a non-planted variant in 1 of 40 B1 plants, 0 of 40 B3 plants and 1 of 30 part 2 plants (Wilson 95%: 0.4% – 13%, 0% – 9%, 0.6% – 17%), compatible with the 1% that alpha implies for a max over 68 variants. The threshold is therefore not exceeded by chance beyond what it already allows, and when it is exceeded by the planted variant the planted variant is also the highest.

## Band

By `results/acceptance_rule.md` C: control found >= 80% of the time and a null result gives **closed**. All three targets are closed for the stated coverage. The lower ends of the Wilson intervals (0.91, 0.91, 0.89) are all above 0.80, so no band straddles a boundary. These are power values for a plant with no ±1 slips inside the substituted text, which is the weakest part of the coverage (below).

## Deviations

1. **Sizing (2026-12-05 22:25, before any freeze).** The plan was 150 nulls and 80 plants per target for B1 and B3 (est. 3 to 5 h). Load from other workstreams (load average 40 to 120) stretched one sweep from about 40 s to 160 to 180 s, so the sizes were cut to the brief's minimums: 100 nulls and 40 plants per target (100 and 30 for the extension). That fixed the threshold at the null maximum (k = 1) instead of the second largest; the Gumbel cross-check shows this is not a loose threshold. The 178 null sweeps already finished before the cut (97 for B1, 81 for B3) were kept: each draw is fixed by its index, so they are the same draws a 100-null run would have made.
2. **Plant recipe, before the freeze.** The held-out text list lost pg100 and pg1279 (verse with speaker tags), and a plant whose encoded plaintext scored below -4.6 (9 of the first 57, nearly all in variants that cannot encode common letters, for example `second`) was deleted and redrawn with a new alphabet permutation. Without this rule a plant could lack every letter e.
3. **B1 part 2 was added** as an extension (the brief allowed "say so or add it") and frozen separately, an hour after the main freeze; M5 has no stored value for it. The extension paragraph in the commit `bd05b22` version of this report said part 2 holds no out-of-range numbers; that was a wording slip. The code, which was frozen and used for the plants, takes part 2's own 5 numbers above 1312.
4. Nothing else was bent: real-cipher scoring ran only after both freeze commits, in two processes; no downloads, no pushes, no history rewrite.

## What would change the verdict

- **A real encoding that is not a simple substitution of one of the 69 variants.** The closure covers one-to-one and many-to-one letter maps of those 69 intermediate texts only; a key that is not a Declaration-numbering variant, or substitution combined with a transposition or a polyalphabetic layer, is outside it (those layers were run separately in M5 and later closures).
- **Slips.** Beale-style ±1 errors in the encoding would turn some intermediate letters into wrong ones. The plants have none; the quadgram gap between plants (-4.29) and the threshold (-4.76) is large, so moderate noise would probably still be found, but that is not measured here. A noisy-plant run (1% to 20% wrong letters) would turn "probably" into a number.
- **English assumption.** The control and the quadgram model are English; a Latin, French or invented-language plaintext is outside it.
- **A real score above -4.757 (B1), -4.805 (B3) or -4.594 (part 2)** from any later run of these same 69 variants, which would be a hit to take through A2 to A7.

## Files

- `beale/m827_substitution_control.py` (tasks, freeze, real scoring, report); `beale/m827_run.sh` (two workers, resumable)
- `data/derived/substitution_control/`: `frozen.json`, `frozen_B1p2.json`, `real.json`, `real_b1p2.json`, `m5_diff.json`, `tasks/` (one file per sweep: 300 nulls and 110 plants), `run.log`
- `results/substitution_control.json`: the numbers behind this report
- Rerun: `NUMBA_NUM_THREADS=2 ./beale/m827_run.sh` (resumes), then `.venv/bin/python -m beale.m827_substitution_control freeze main` and `freeze b1p2`, `real main` and `real b1p2`, `report`.
