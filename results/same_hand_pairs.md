Status: done (2026-12-28). M8.88, H306 and H307. Plan, controls and thresholds frozen and committed (0a949b6) before the real numbers were scored.

# Does Beale's own hand avoid repeating number pairs?

**No, not in Cipher 2.** His one known message repeats consecutive number pairs 47 times, against 38.5 ± 5.2 when his own numbers are reshuffled within each letter (lower-tail p 0.95, upper-tail p 0.068). A strict pair-avoider would land near 5, and the test catches one 200 times in 200. So strict pair avoidance in Cipher 2 is **closed** (H306). Cipher 1 part 1 cannot be tested this way (H307, **too weak to decide**, power 0).

![Cipher 2's repeated pairs against the letter-preserving null](same_hand_pairs_b2.png)

## Why this test

The case that Cipher 3 is invented rests mostly on its repeated pairs: B3 has 2, and genuine encoders with Cipher 2-like reuse predict 30–38 (`results/B3_fabrication_model.md`); a pair-avoiding encoder predicts 5–7 (H064). The one genuine rival left standing is an encoder who deliberately never repeats a pair (H064, not excluded). No earlier test asked whether the pamphlet's author has that habit. Two of his sequences carry a known letter under every number, because both were built on his numbered Declaration: Cipher 2 and Cipher 1 part 1 (the alphabet walk). This is the first real-data, same-hand benchmark for the pair argument (compare H229, which found no outside cipher with B3's homophony).

## Method

- Letters: each number decoded on Beale's numbering (`data/derived/doi_beale.json`). Numbers above 1312 keep their place.
- Null: shuffle the numbers among positions that carry the same letter. That keeps the letter sequence and every letter's exact numbers and use counts. It breaks only how neighboring choices go together. 20,000 shuffles.
- Statistic: R1, consecutive pairs that repeat an earlier pair (the definition of `repeated_pairs_R1` in `beale/b3_fabrication_model.py`).
- Call: lower-tail p ≤ 0.005 per target (two targets, family-wise 0.01).
- Controls, built on each target's own letters with reuse tuned to its distinct ratio, 200 plants per cell:

| Target | Encoder | False alarms (no habit) | Power, 50% avoidance | Power, strict avoidance |
|---|---|---|---|---|
| Cipher 2 | table | 0.005 | 0.96 | 1.00 |
| Cipher 2 | scanning | 0.00 | 0.00 | 1.00 |
| Cipher 1 part 1 | table | 0.00 | 0.00 | 0.00 |
| Cipher 1 part 1 | scanning | 0.00 | 0.00 | 0.00 |

Scanning without the habit pushes R1 far above the null (mean 222 against B2's null near 38), so a high R1 means local work, not avoidance, and half-hearted avoidance by a scanner would be missed. At Cipher 1 part 1's low reuse even encoders without the habit repeat 0.3–5 pairs, so avoidance cannot show.

## Result

| Target | R1 | Null mean ± sd | p lower | p upper | Band |
|---|---|---|---|---|---|
| Cipher 2 (763) | 47 | 38.5 ± 5.2 | 0.95 | 0.068 | strict avoidance closed |
| Cipher 1 part 1 (206) | 1 | 0.34 ± 0.58 | 0.96 | 0.29 | too weak to decide |

## What it means, and what it does not

- This speaks to Cipher 3 only if one person used one method throughout. Cipher 3's drift (serial correlation 0.62 against Cipher 2's 0.05) already says its method differed, so the result is weaker evidence than it first looks.
- For Cipher 3 to be a genuine cipher by the same hand, he would need a habit he did not use in his one known message. That narrows H064. It does not exclude it: he could have changed method, Cipher 3 could have a different encoder, and Cipher 2 has far fewer distinct numbers (0.24 per letter against B3's 0.43).
- A call would not have told deliberate pair avoidance from homophone rotation; the question is moot, since no call was made.
- Cipher 2's slight excess over chance (p 0.068) fits local work, such as reusing nearby numbers for repeated words. It was not a pre-registered claim.

## Reproduce

`python -I beale/m888_same_hand_pairs.py design`, `freeze`, commit, `real` (about 2 minutes, numpy only). Outputs: `data/derived/same_hand_pairs/{design,frozen_plan}.json`, `results/same_hand_pairs.json`.

The script's docstring keeps one British spelling ('neighbouring'), because changing it would break the hash recorded in its frozen plan. <!-- us-english: ok -->
