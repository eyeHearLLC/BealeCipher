Status: done (2026-12-09). Post hoc sensitivity check of the dating score (H202, H203, H206). No new data.

> Superseded 2026-12-28 as the headline. The two words were removed from the letters only; the same rule would remove 29 of 36 late words sampled from the 1879-89 passages. Use the five-word count, 5 of 797 and 31 : 1 model-free. See `reviews/claims_register.md`, Word dates.

# The dating score without *grizzlies* and *financially*

## Where we landed

With the two words that dated dictionaries put before 1822 left out, the letters' share of post-1822 word types
(3 of 797, 0.38%) is still higher than that of every genuine passage of 1816-31 (highest
0.30%; 0 of 51 score as high). The margin is
now narrow: the count of 3 equals the highest count in a genuine passage (3), and
one late word fewer would put the letters inside the genuine range. The odds for an 1880s origin fall from about
2,080 : 1 to about 14 : 1 under the fitted model, and the letters move from
the 41st to the 16th percentile of the 1879-89 passages. The model-free
ratio is 44 : 1 (it was 31 : 1). The verdict keeps its direction; the headline
ratio of 2,080 : 1 does not survive the dictionary check and should not be quoted without this one.

## Question

`results/anachronism.md` scores 5 of 798 word types as first in persistent use after 1822. M8.18 (H206,
`results/provenance_m818.md`) then found two of the five in earlier print: *grizzlies*, the noun for the bear is in Pike (1810); *financially*, in Burke (1795) and in Webster (1828).
What does the calibrated score say without them?

## Method

`beale/anachronism_sensitivity.py` reads the stored scores of the 51 genuine passages of
1816-31 and the 49 passages of 1879-89 from `results/anachronism.json` and calls the
calibration of `beale/anachronism.py` unchanged (primary rule, margin 0). It first reproduces the published figure
to nine decimals, then lowers the letters' count by two. Two readings are given: the two words stay among the 798
dated types but no longer count as late, or they leave the list. Remaining late words:
*stampeding*, *reliable*, *improvised*.

## Result

| Reading | Late types | Genuine passages scoring as high | Percentile among 1879-89 passages | Odds, fitted model | Odds, model-free |
|---|---|---|---|---|---|
| As published | 5 of 797 | 0 of 51 | 41 | 2,080 : 1 | 31 : 1 |
| Two words not counted as late | 3 of 797 | 0 of 51 | 16 | 14 : 1 | 44 : 1 |
| Two words removed from the list | 3 of 795 | 0 of 51 | 16 | 14 : 1 | 44 : 1 |

## Limits

- This check was made after the result was known. It is a sensitivity figure, not a pre-registered test.
- Only the letters were corrected. The late words of the control passages were not checked against dictionaries,
  so the comparison now favors the genuine passages slightly.
- The model-free ratio rises because fewer 1880s passages score below the letters' new value while still no
  genuine passage reaches it; with 51 genuine passages it cannot exceed about 52 : 1.
- *improvised* is late only in the sense the letters use (`results/provenance_m818.md`); the Ngram score cannot
  see senses. The phrase *objective point* (1863) is outside the score.

## Reproduce

```bash
.venv/bin/python -m beale.anachronism_sensitivity
```
