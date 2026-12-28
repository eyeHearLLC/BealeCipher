Status: done (2026-12-28). M8.89, H308. Plan frozen and pushed before the run (`data/derived/letter_key_rerun/frozen_plan.md`, 5212f40).

# Does a letter-keyed pair-avoider explain Cipher 3? Rerun on the full corpus

**Too weak to decide. No label moves.** The comparison fails its own power gate: it favors "genuine" for every pseudo-cipher made by the invented-numbers model (F: 0 of 60 favor invented; Fx: 2 of 60). So its 38 : 1 for genuine on the real Cipher 3 says nothing either way. That also means the five-novel pilot's move of "Cipher 3 is invented" to "cannot decide" (PR 4) rests on a comparison that cannot tell invented numbers from genuine ones near B3.

## What was run
- The pilot script from PR 4 (`reviews/2026-12/b3_letter_key.py`, commit 8ecac889), unchanged, with the project's 31-book `corpus_streams.npz` in place of five NLTK novels (byte-identical copy, sha256 a31e12aa…). Run on the machine that holds the project's full corpus.
- Six models: F and Fx (invented numbers), WT (pair-avoider, word-initial key), LT and LS (pair-avoider, letter-numbered key, table and scanner), LT0 (LT without pair avoidance, a control). 100,000 first-stage and 300,000 importance draws each.

## Results

| Check | Result | Frozen rule |
|---|---|---|
| Gate: LT / LS pseudo-ciphers favor genuine | 100% / 100% | ≥ 50%: pass |
| Gate: F / Fx pseudo-ciphers favor invented | 0% / 3.3% | ≥ 50%: **fail** |
| log10 Bayes factor, genuine over invented, 12 statistics, tolerance 3.0 | 1.58 (about 38 : 1; LT best) | not readable, gate failed |
| Same, 10 FIT statistics only | 1.39 (about 24 : 1) | not readable |
| Held-out checks failed (of 23) | F 3, Fx 2, WT 3, LT 4, LS 2, LT0 5 | |
| LT0 control fails repeated pairs | p = 0.0 | as expected |

The gate holds at tolerance 3.5 and on the 10 FIT statistics alone (F 0%, Fx 0–1.7%). In the script's own calibration, 17% of F pseudo-ciphers score at or above the real B3's ratio. Effective sample sizes for F and Fx are small (50 and 37 at 3.0).

## Notes
- The plan left "best letter-keyed model" undefined: LT by evidence (4 failures against Fx's 2, "stays weak") or LS by fewest failures (2 against 2, "drops to cannot decide"). This doesn't matter, because the gate failed. It is recorded here, not settled after the fact.
- The pair-avoider's survival still rests on H064. The same-hand test (M8.88) adds that Beale didn't avoid pairs in Cipher 2.
- Numbers: `results/letter_key_rerun.json`.
