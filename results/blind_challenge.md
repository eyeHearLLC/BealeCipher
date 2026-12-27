Status: done (2026-12-05). Blind end-to-end test of the Gutenberg key search (M8.26). 4 of 8 hidden keys found, every claim correct, no claim on either decoy. Protocol frozen before any challenge existed; answers unsealed only after the solver's report and its hash were written. No real cipher was scored.

# Blind challenge: does the stored pipeline find a key nobody running it can see?

## Bottom line

- **The pipeline works end to end.** Both cleanly numbered keys were found, among 79,791 cached books, by the same scan, shortlist, refinement and thresholds the real ciphers got. Nothing in the chain (stream cache, GPU scan, top-3 shortlist, slip refinement, triage) lost a key it should have found.
- **It never claimed a key that was not there.** 4 claims, all the right book and start. Neither decoy produced a claim.
- **It misses realistic keys about as often as the edition-drift measurement says it should.** Keys with Beale-rate slips were found 2 times in 4 on the same copy, and 0 times in 2 when the key was numbered on a period edition.
- **One calibration fault, on the safe side.** The refinement's gain threshold is meant to give one false flag per hundred ciphers. It gave false flags for 6 of the 10 challenges, all in very short books. The held-out-halves check rejected every one.

| Tier | Key numbered on | Slips | Plaintext | Found | Expected beforehand |
|---|---|---|---|---|---|
| T1 | cached Gutenberg copy | none | prose | **2 of 2** (both by the scan, z 14.9 and 11.9) | 2 of 2 |
| T2 | cached Gutenberg copy | 0.062 | prose | **1 of 2** (B3 shape found, z 8.9 and gain 6.3; B1 part 2 shape missed) | power 0.70 / 0.37 |
| T3 | cached Gutenberg copy | 0.062 | name list | **1 of 2** (found by the scan at z 7.14, just over 7.0) | no figure |
| T4 | period edition (ECCO-TCP, 1752? and 1792) | 0.062 | name list | **0 of 2** | no figure |
| decoy | no key in the cache | — | — | **0 claims of 2** | 0 claims |

With 10 challenges these are counts, not rates. The rates are in `results/edition_drift.md` (460 trials per cell): 0.75 / 0.36 for T2, 0.61 / 0.12 for T3, 0.44 / 0.07 for T4. The counts here agree with them.

## Per challenge

| Id | Tier | Shape | Slips | Edition changes in span | Outcome | Detail |
|---|---|---|---|---|---|---|
| C08 | T1 | B3 | 0 | — | found, claimed | scan z 11.85; halves passed |
| C03 | T1 | B1 part 2 | 0 | — | found, claimed | scan z 14.92; halves passed |
| C05 | T2 | B3 | 6 | — | found, claimed | scan z 8.89, gain 6.32; halves 15.4 / 17.0 |
| C04 | T2 | B1 part 2 | 20 | — | missed | true start not in the book's top 3 |
| C06 | T3 | B3 | 6 | — | found, claimed | scan z 7.14; its gain (2.2-3.1) is below the 3.70 threshold, so refinement alone would have missed it |
| C02 | T3 | B3 | 5 | — | missed | true start not in the book's top 3 |
| C01 | T4 | B3 | 7 | 8 | missed | true start was the book's top candidate (z 5.2) but its gain, 2.46, is below 3.70 |
| C07 | T4 | B3 | 7 | 2 | missed | true start not in the book's top 3 |
| C09 | decoy | B1 part 2 | — | — | no claim | keyed to a Wright volume outside the cache |
| C10 | decoy | B3 | — | — | no claim | invented sequence |

Three of the four misses were lost at the candidate stage (the true start is not among its own book's three best starts), the same place M8.22 found the loss for B1 part 2.

## What the solver saw before triage

- **Scan flags (z >= 7):** 1,077-1,230 per challenge. All but 9-23 fail the decode tag (index of coincidence above 0.12): these are books whose streams are not English.
- **Held-out halves** on the flags that pass the tag: only the true keys pass. The highest value for a wrong book is 2.31 against the required 3.0.
- **Refinement:** 341,209-348,822 candidates per challenge, thresholds 3.70 (B3 shape) and 3.58 (B1 part 2 shape).

## The calibration fault

False refinement flags appeared for 6 of 10 challenges (C01, C03, C04, C05, C08, C09). Every one is in a very short text with starts 1-7: *The Tale of Peter Rabbit*, a few magazine short stories, *Chamber Music*. In such a text there are only a handful of starts, so the book's own mean and spread are unstable and the z-scores, and with them the gain, blow up (several gains are numerically meaningless, around 10^11). The threshold's null was built on texts of at least 20,000 words.

- The real ciphers met the same thing: B1 part 2's five "degenerate" flags (scan_triage section 3) are this effect.
- It cannot hide a key. It only adds flags, and the halves check removes them.
- A clean fix for any future run: apply the gain threshold only to books with at least 20,000 words, as the calibration assumes, and treat shorter books with the scan alone.

## Method

- **Roles.** A planter agent with no contact with the solver wrote `challenges.json` and sealed its answers; its sha256 commitment (`commit.txt`, 16:46) matches the unsealed file. The solver is `beale/blind_challenge.py`, run mechanically. `blue_report.json` was hashed before the sealed folder was opened.
- **Planting.** The calibration's own functions (`drift_refine.slipped_numbering`, `number_weights`, `encode`), hosts drawn uniformly from cached books of at least 20,000 words, name lists from `b3_fabrication_model.names_list`. The two T4 keys were numbered on ECCO-TCP transcriptions and searched for in the Gutenberg copies.
- **Solver rule.** As in `data/derived/blind_challenge/protocol_frozen.md`: scan both hyphen conventions over every cached book; refine every English-baseline book's top 3 starts per convention; flag at z >= 7.0 or gain >= the alpha = 0.01 threshold; claim only if the decode tag and both held-out halves pass.
- **One implementation change after the freeze, not a rule change.** The halves check is computed once per book, stream and challenge, and only for flags that pass the decode tag. A claim needs both, so the claims are identical; this was checked on the smoke set.

## Caveats

- Ten challenges. A tier's count can easily differ by one from its expectation.
- The slip refinement's halves check (`a2_refined`) is new here. It passed the one refinement-only true key it met (C05) and rejected every false flag, but it has no power figure of its own.
- The planter numbered T4 keys on keyed transcriptions of the period editions, not on the printed pages.
- Hosts were restricted to English running prose by the planter's judgment (1 host redrawn).

## Files

`beale/blind_challenge.py`; `data/derived/blind_challenge/` (`protocol_frozen.md`, `challenges.json`, `commit.txt`, `passes/`, `refine/`, `blue_report.json` and its `.sha256`, `score.json`, `sealed/` with the planter's answers, scripts and deviations); `results/blind_challenge.json` (the score).
