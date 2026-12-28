Status: done (2026-12-28). H229 rerun under Amendment 2 (`data/derived/h229_cyphersolver/amendment2.md`, committed in 9df4449 and 1aa5709 before any Z).

# Do real ciphers show Cipher 3's shortage of repeated pairs?

**No real cipher we could match does, but the frozen test stops one step short of a claim.** None of the 13 fully read historical ciphers with Cipher 3's homophony comes near its pair deficit. They score Z +5.5 to +34.9, against Cipher 3's −1.06. The pre-registered rule calls this **intermediate**, because "outside" also needs a prediction p below 0.01, and it is 0.027. "Within", which would have forced us to drop the pair argument, is clearly not the case: 0 of 13 reach Cipher 3, where "within" needed at least 10%.

![Pair excess of 13 real ciphers against Cipher 3](h229_cyphersolver.png)

## What was done
- **Source.** [cyphersolver](https://github.com/dbourdeau/cyphersolver) at commit f798bde (code MIT, text CC BY 4.0). It is a public collection of solved historical ciphers with transcriptions. Many transcriptions derive from DECODE images, and most readings are AI-made with human checks. The statistic needs only the numbers. Only ids, ratios and hashes are committed here.
- **Selection (metadata only).** Documents marked "read", with digit groups, of class homophonic or nomenclator, at least 300 tokens: 104 key groups. Parse checks and one specimen per key left 13 inside the frozen homophony band at L = 618 (distinct ratio 0.284–0.639). Exclusions and reasons are in `data/derived/h229_cyphersolver/specimens_checked.json`.
- **Statistic and rule.** These are unchanged from `results/genuine_benchmarks.md` §3. Z counts repeated consecutive pairs in the first 618 numbers against 2,000 shuffles of the same numbers. B3 = −1.06 (R1 = 2 against 4.1 ± 2.0).

## Result

| Set | N | At or below B3 | Rank p | Prediction p | Reference Z (mean ± sd) | Outcome |
|---|---|---|---|---|---|---|
| Primary: fully read | 13 | 0 | 0.071 | 0.027 | 15.3 ± 7.4 | intermediate |
| Secondary: read in part added (not all checked by eye) | 20 | 0 | 0.048 | 0.005 | 13.1 ± 4.8 | (would be outside; never decisive) |

## What it means, and what it does not
- Every real homophonic encoder in reach repeats pairs, because repeated plaintext bigrams draw on favorite homophones. Cipher 3 doesn't. That supports the pair argument with real data for the first time. The frozen bar for a claim is still not met, so no label moves.
- All 13 are table ciphers (nomenclators and homophonic tables), not book ciphers. A book cipher encoded by scanning a text could behave differently. No public book cipher at Cipher 3's homophony was found.
- A deliberate pair-avoider (H064) is a habit none of these 13 encoders shows, and Beale didn't show it in Cipher 2 either (M8.88). That narrows H064 but doesn't exclude it.
- The word-code subgroup is empty: all 13 spell by letter or syllable.
- The module's PREREG hash is now 665d530c2e56a5a0. It was ccb1e3c0bc513cfa when registered, because Amendment 1 was later appended to the same text. The statistic and the decision rule are unchanged.

## Reproduce
Clone cyphersolver at f798bde, then apply the selection, parse and grouping rules of Amendment 2 and 2b. The specimen ids and first-window hashes in `specimens_checked.json` pin the inputs. Scoring uses `beale.genuine_benchmarks.summarize` and `decide` at L = 618. Numbers: `results/h229_cyphersolver.json`.
