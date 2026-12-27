Status: done (2026-12-08). Workstream M8.75 (H293). The pass mark and the variant were frozen and committed at 0696142 (2026-12-08T21:48:33) before any slip-0 or Beale's-rate planted trial or any real candidate was scored with the new check. The gate was met: B3 claim power at Beale's slip rate was 0.815, above the 0.70 the gate needed, and all 7,200 of M8.74's stored rows reproduced with 0 mismatches. The real step then checked M8.74's top 5 real documents per cipher, and **none passes**, under either the new check or the frozen A2.

# M8.75: a slip-tolerant held-out-halves check for slipped period-corpus keys

## Where we landed

This check fits the start and slip path on one half with the lattice scan and decodes the other half through that path. It passes nearly every slipped B3 key that the M8.74 scan flags, and it does so without more false passes on the shuffled-key null than the frozen A2 has. On the null its pass counts are 0 of 9,038 for B3 and 1 of 9,038 for B1 part 2, the same as the frozen A2's, at the same mark of 3.0. At Beale's slip rate, B3 claim power rises from 0.62 to **0.815 [0.79, 0.84]**. The B3 row is now **closed** by the point estimate in every cell. B1 part 2 rises from 0.20 to 0.37 [0.35, 0.40] and stays **too weak to decide**: at Beale's rate the lattice flags only 63% of B1 part 2 keys, and the check passes 59% of those. Nearly every failure (298 of 308) is a half whose fit did not land near the true start. A half of B1 part 2 has only 157 numbers. None of M8.74's top real candidates (largest statistics 6.88 for B3 and 6.54 for B1 part 2, both below threshold) passes the check. Adopting the check into rule A2 would be a dated amendment. This workstream does not make that change.

| Cipher (word-count key, English documents of the ten sources) | Slip rate | Flag power | Claim power, new check (Wilson 95%) | M8.74 claim (frozen A2) | Band |
|---|---|---|---|---|---|
| B3 | 0 | 0.998 | 0.998 [0.993, 0.999] | 0.998 | closed |
| B3 | 0.03 | 0.94 | 0.915 [0.90, 0.93] | 0.80 | closed |
| B3 | 0.062 (Declaration's) | 0.86 | 0.815 [0.79, 0.84] | 0.62 | closed (Wilson lower bound 0.792, just under 0.80) |
| B1 part 2 | 0 | 0.999 | 0.999 [0.995, 1.00] | 0.999 | closed |
| B1 part 2 | 0.03 | 0.92 | 0.75 [0.72, 0.77] | 0.46 | evidence against |
| B1 part 2 | 0.062 | 0.63 | 0.37 [0.35, 0.40] | 0.20 | too weak to decide |

Bands per cipher, taking the lowest cell of the slipped row: **B3 closed**, up from evidence against in M8.74, on the point estimate 0.815, while the lower bound of 0.792 sits just under 0.80; **B1 part 2 too weak to decide**, unchanged. The coordinator rebands. These closures hold only if the check is adopted as an amendment to A2. Under the frozen A2 as it stands, M8.74's bands remain in force.

## Question

M8.74 (`results/slip_scan.md`) showed that a lattice scan finds most slipped keys (flag power at Beale's slip rate 0.86 for B3, 0.63 for B1 part 2), but the frozen rule A2, which fits a start and slip profile on one half with the fixed-offset scan and decodes the other half, fails 28% (B3) and 68% (B1 part 2) of those flags. Does a held-out-halves check whose fit is itself slip-tolerant lift claim power, with a false pass rate on a shuffled-key null no higher than the frozen A2's? Gate: B3 claim power at Beale's slip rate (0.0617), pooled over the four corpora, above 0.70.

## Design

**The check.** For each direction of the half split (`c[:h]` fits and `c[h:]` is held out, then the reverse), exactly as A2 requires, every free parameter is fixed on the fitting half alone:

- **Fit.** M8.74's lattice scan run with the fitting half's numbers only, over every start of the flagged stream (PEN 16 bits, the top 3 lattice peaks more than 12 starts apart, plus the fixed scan's best start); each candidate refined with `drift_refine`'s local search (DEFAULTS) from the traced lattice profile and from the best constant offset. Variant `lat_slide` also refines the fixed scan's top 3 starts, as the frozen A2 does (its fit is a superset of the frozen fit). The candidate with the best penalized quadgram total gives the start and the slip profile over the fitting half's occupied decades.
- **Held-out decode** through that profile extended to the held-out half's own decades: `below`, a decade the fitting half does not occupy takes the offset of the nearest fitted decade below (the frozen A2's rule); `near`, of the nearest fitted decade; `ext` (the bounded extension), where the two fitted decades around a gap disagree, so that the fitted profile implies a slip somewhere inside the gap, the slip's position inside the gap is chosen to maximize the held-out quadgram total. Nothing else is fitted on the held-out half.
- **Score.** The held-out decode's quadgram z against 400 shuffles of itself (`scan_triage.zshuf`), as A2. Statistic: the smaller z of the two directions.

**Pass mark (rule fixed before the null was read).** Per target and variant, the smallest value on a 0.25 grid from 3.0 at which the shuffled-key null passes no more documents than the frozen A2 (`blind_challenge.a2_refined`, both halves at least 3.0) passes on the same documents.

**Null.** M8.74's shuffled-key null, draw for draw: the 9,038 English documents of the four keyed corpora, each target's numbers permuted as M8.74 permuted them (seed 2026120804), the check applied to the stream that carries M8.74's document statistic (the stream where a flag would be). Both the frozen A2 and every variant are run on each of the 18,076 (document, target) pairs, with this module's own shuffle seeds (2026120876).

**Choice (rule fixed before any planted score was read).** Six variants (fit `lat` or `lat_slide` x decode `below`, `near`, `ext`). Score: the mean, over six cells (two targets x M8.57's slip-0.03 trials, pilot slip 0.03, pilot slip 0.09), of claim power, where claim = flagged by M8.74's frozen rule (scan route or lattice route on the encoder's stream) and the variant passes at its null pass mark. Ties go to the simpler variant (the order above). The pilot has its own seeds and hosts (seed 2026120875; 100 plants per target and rate, hosts drawn from the null pool, M8.74's planting construction); Beale's rate is not used before the freeze.

**Planted keys.** M8.57's 7,200 trials replanted draw for draw through M8.74's `plant_trial` (slip 0, 0.03, 0.0617; B3 and B1-part-2 shapes; Evans, ECCO, DocSouth, Wright; 300 hosts each). The check is run on the encoder's stream. Claim = flagged (M8.74's frozen rule) and the chosen check passes. Also reported, descriptively: M8.74's claim (frozen A2 by route) and "either" (frozen A2 by route or the new check).

**Reproduction gate.** For every replanted trial, M8.74's stored row must reproduce with 0 mismatches: true start, window and document scan z, the scan and lattice flags, whether a candidate is near the truth, both stored A2 results, and every candidate's start and statistic.

**Gate.** Reproduction with 0 mismatches and B3 claim power at Beale's slip rate, pooled, above 0.70. If not met, stop and report bands. Bands by claim power (point estimate; lowest cell for a mixed row): closed >= 0.80, evidence against 0.50-0.80, too weak to decide < 0.50. If met, the real step applies the check only to the top 5 real documents per target of M8.74's real pass (none of which reached M8.74's threshold).

Code: `beale/m875_slip_a2.py` (imports, never edits, `m874_slip_scan`, `m869_start_rule`, `m857_period_planted`, `drift_refine`, `blind_challenge`, `scan_triage`, `m6_keysearch`). Outputs: `data/derived/slip_a2/`, `results/slip_a2.json`.

## Pre-registration

Null, pilot and M8.57's slip-0.03 trials complete; pass marks and the variant written 2026-12-08T21:48:16 (`data/derived/slip_a2/frozen.json`, `frozen_at` inside) and committed before any slip-0 or Beale's-rate planted trial or any real candidate was scored with the new check. Reproduction of M8.74's 2,400 stored slip-0.03 rows: 0 mismatches.

| Target | Null documents | Frozen A2 null passes | Chosen check: pass mark | Null passes at the mark | Null maximum | Null q99 |
|---|---|---|---|---|---|---|
| B3 | 9,038 | 0 | 3.00 | 0 | 2.78 | 1.35 |
| B1 part 2 | 9,038 | 1 | 3.00 | 1 | 3.12 | 1.45 |

The null passes "either" (frozen A2 or the chosen check) 0 (B3) and 1 (B1 part 2) documents: the one B1 part 2 null pass is the same document under both.

**Choice.** All six variants reach the floor mark of 3.0 except `lat|below` for B1 part 2 (3.25). Claim power at the frozen marks (frozen A2's claim power on the same plants in brackets):

| Variant | Score | B3 M8.57 0.03 | B3 pilot 0.03 | B3 pilot 0.09 | B1 pt 2 M8.57 0.03 | B1 pt 2 pilot 0.03 | B1 pt 2 pilot 0.09 |
|---|---|---|---|---|---|---|---|
| **lat_slide, ext** | **0.707** | 0.915 (0.799) | 0.95 (0.83) | 0.72 (0.50) | 0.748 (0.459) | 0.74 (0.53) | 0.17 (0.10) |
| lat_slide, near | 0.707 | 0.914 | 0.95 | 0.72 | 0.746 | 0.74 | 0.17 |
| lat_slide, below | 0.705 | 0.914 | 0.95 | 0.72 | 0.745 | 0.73 | 0.17 |
| lat, ext | 0.692 | 0.907 | 0.94 | 0.68 | 0.733 | 0.74 | 0.15 |
| lat, near | 0.690 | 0.908 | 0.94 | 0.68 | 0.733 | 0.73 | 0.15 |
| lat, below | 0.690 | 0.907 | 0.94 | 0.68 | 0.731 | 0.73 | 0.15 |

Chosen by the frozen rule: **fit `lat_slide`, decode `ext`, pass mark 3.0 for both targets.** The decode rule barely matters (differences of one or two plants in 1,200); what matters is the slip-tolerant fit, and adding the fixed scan's top 3 starts to the lattice candidates helps a little.

## Result: control power (M8.57's 7,200 planted keys, four corpora pooled, n = 1,200 per cell)

Reproduction gate: 0 mismatches over all 7,200 rows. Checked fields: true start, the encoder window's scan z, the document's best scan z, the scan and lattice flags, whether a candidate is near the truth, the stored scan-route and lattice-route A2 results, and every candidate's start and statistic.

Claim = flagged by M8.74's frozen rule and the chosen check passes at 3.0. "Check miss" is the share of flagged plants that the check fails. "Either" = frozen A2 by route, or the new check.

| Target | Slip | Flag | Claim | Check miss | M8.74 claim | Either |
|---|---|---|---|---|---|---|
| B3 | 0 | 0.998 | 0.998 | 0.00 | 0.998 | 0.998 |
| B3 | 0.03 | 0.94 | 0.915 | 0.02 | 0.80 | 0.915 |
| B3 | 0.062 | 0.86 | 0.815 | 0.05 | 0.62 | 0.815 |
| B1 part 2 | 0 | 0.999 | 0.999 | 0.00 | 0.999 | 0.999 |
| B1 part 2 | 0.03 | 0.92 | 0.75 | 0.19 | 0.46 | 0.75 |
| B1 part 2 | 0.062 | 0.63 | 0.37 | 0.41 | 0.20 | 0.37 |

By corpus at Beale's rate, B3: Evans 0.86, ECCO 0.86, DocSouth 0.81, Wright 0.72. B1 part 2: Evans 0.45, ECCO 0.42, DocSouth 0.35, Wright 0.28. Wilson intervals for every cell are in `results/slip_a2.json` (`power.power`). Adding the frozen A2 as an alternative route ("either") gains at most one plant per cell, because the new check's fit includes the frozen A2's own candidates.

Where the check fails a flagged plant (`power.failure_diagnostic`), the fitted start on at least one half is more than 12 words from the truth: B3 at Beale's rate, 52 of 52 failures; B1 part 2, 298 of 308. The bottleneck is fitting a half, not the held-out decode.

The other five variants, descriptive and each at its own frozen mark, give B3 0.808 to 0.815 and B1 part 2 0.363 to 0.374 at Beale's rate. The choice among them does not move the result.

## Real step (gate met: M8.74's top 5 real documents per cipher only)

M8.74 flagged no real document, so A1 already fails for all of these. The check is reported only to show where they stand. Each document is checked on the stream that carries its M8.74 statistic, and M8.74's statistic was recomputed exactly for each (`data/derived/slip_a2/real.json`).

| Cipher | Document | M8.74 statistic (threshold) | Stream | New check: smaller half z (mark 3.0) | Frozen A2 halves |
|---|---|---|---|---|---|
| B3 | Evans N22989 | 6.88 (7.87) | eol | 0.21 | 0.87, 0.12 |
| B3 | Wright VAC7040 | 6.82 | hs | -1.14 | 2.25, -1.95 |
| B3 | Evans N23154 | 6.82 | h1 | -0.61 | 0.12, -0.58 |
| B3 | Wright VAC8269 | 6.51 | h1 | 0.62 | 0.75, 1.01 |
| B3 | DocSouth fpn-merrick-merrick | 6.47 | h1 | 1.35 | 1.35, 2.17 |
| B1 part 2 | IA, Holy Bible 1816 | 6.54 (7.38) | h1 | 0.49 | 0.53, 1.15 |
| B1 part 2 | Evans N14973 | 6.18 | eol | -1.43 | -1.43, -0.61 |
| B1 part 2 | Wright VAC7088 | 5.96 | h1 | -0.65 | 1.70, -0.66 |
| B1 part 2 | Wright VAC8353 | 5.94 | hs | 0.22 | 0.13, 1.97 |
| B1 part 2 | Wright VAC6337 | 5.94 | hs | -1.50 | -1.44, 2.29 |

No candidate passes. Every value is within the null's range: q99 1.35 for B3 and 1.45 for B1 part 2.

## Deviations

- The commit trailer names Claude Opus 5.5, the model that ran this workstream, not the "Sonnet 5.5" line in the brief.
- The pass mark is a floor of 3.0 for both targets, because no variant's null exceeded the frozen A2's null pass count at 3.0. B1 part 2's single null pass at 3.0 (z 3.12) is a document that the frozen A2 also passes. So the check's false pass rate equals the frozen A2's, 1 in 9,038, and is not below it.
- Variant scores at the choice were within 0.002 of each other for the three `lat_slide` decodes. The tie rule was not needed, but any of the three would have given the same bands.
- The gate is the point estimate. The Wilson lower bound for B3 at Beale's rate is 0.792. It is above the gate of 0.70 but just under the "closed" line.
- All slip-0 trials were also scored after the freeze, together with Beale's rate. Only the slip-0.03 trials and the pilot were used for the choice.

## Not covered

The same limits as M8.57, M8.69, M8.73 and M8.74 apply. Other-Latin documents, keys numbered on another edition, non-word-count families and OCR drift between copies are not covered, and credit is given only within +-12 of the true start in the encoder's stream. The check is applied only on the flagged stream, and the null charges for that stream alone. The pilot hosts come from the null pool, with shuffled keys in the null, so nothing is shared. The real step covers only the top 5 documents per cipher, as the brief set it, because no real document passed A1. A3 to A7 were not reached.

## What would change the verdict

- **Adoption.** The B3 "closed" band at Beale's rate depends on adopting this check as a dated amendment to A2 (`results/acceptance_rule.md`). Until then the frozen A2 applies, and M8.74's bands stand.
- **B1 part 2.** Two limits remain. The lattice flags only 63% of keys at Beale's rate, and a half of 157 numbers often fits the wrong start (298 of 308 failures). A check that fits each half only within a bounded window around the flagged start would raise power. Its null would then have to charge for the flag's start, so it needs its own pre-registered test.
- **A real find.** A real document above the M8.74 threshold, taken through A1 to A7.
