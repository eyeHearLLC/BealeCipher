Status: done (2026-12-13). Label under Amendment 5: **very strong** stands.

# M8.87 (H305): B1 part 1's tie to Beale's numbering, at a p fine enough to resolve

## Where it landed

B1 part 1 was built with Beale's numbered Declaration in hand: **very strong** under Amendment 5. In 10,000 order shuffles, none of the 363 numbering and offset combinations ever reached the z that the real cipher reaches at Beale's printed numbering, offset 0. That holds for `B1[:206]`, for `B1[:207]`, and for whole B1. Whole B1 is the variant free of the post-selected split. All three give a family-wise p of at most 0.0001, and all three peak uniquely at Beale's numbering, offset 0.

| Target | z at Beale's numbering, offset 0 | Next best (where) | Null maximum of z: mean, largest in 10,000 | Family-wise p |
|---|---|---|---|---|
| `B1[:206]` | 10.01 | 3.15 (plain count, offset 0) | 3.06, 5.72 | ≤ 0.0001 (0 of 10,000) |
| `B1[:207]` | 10.24 | 3.38 (plain count, offset 0) | 3.06, 5.42 | ≤ 0.0001 (0 of 10,000) |
| B1 whole | 5.89 | 3.47 (plain count, offset 0) | 3.00, 5.17 | ≤ 0.0001 (0 of 10,000) |

## Why it was run

The label rested on z 9.5–10.7 against 30–100 shuffles (`results/M5_report.md` §2b; `results/methods_audit.md` §1.2). That many shuffles resolve an empirical p no finer than 0.03–0.01. Amendment 5 (`results/acceptance_rule.md`) asks for at least 10/α draws before a p can carry a label. This check was therefore run before the label was fixed (2026-12-13).

## Design (frozen before the run)

The plan was frozen in `data/derived/b1_numbering_tail/frozen.json` and committed in 9ad13d3 at 21:32:37 −05:00, before the statistic was computed. `run` refuses to start unless that file is committed and unchanged.

- **Statistic.** The alphabet-step rate of `beale/b1_two_part.py`: the share of adjacent decoded pairs that are both letters and step 0 or +1 in the alphabet. Number n is decoded as the first letter of word n + k under a numbering.
- **Family.** 3 numberings (`beale_printed`, `plain_count`, `plain_count_hyphen_split`) × offsets −60…+60, which is 363 combinations. Each combination is standardized as a z against its own null mean and standard deviation, as M5 §2b did.
- **Null.** 10,000 order shuffles of the target's numbers, keeping the multiset (seed 887). The family-wise p is (1 + the number of shuffles whose maximum z over all 363 combinations reaches the observed z at Beale's numbering, offset 0) / 10,001.
- **Label rule.** The weakest target governs:
  - p ≤ 0.001 with a unique peak at Beale's numbering, offset 0: very strong;
  - p ≤ 0.01: strong;
  - p ≤ 0.05: moderate.
- **Known case.** B2 decodes 759 of 763 under the same numbering at offset 0 (`results/M1_report.md` §3). It is cited, not recomputed.

## Limits

- A p of 0.0001 is the floor that 10,000 draws can resolve. The margins are large: the observed z exceeds the largest null maximum by 4.3, 4.8 and 0.7 for the three targets.
- The test says the numbers were chosen with Beale's numbered Declaration in hand. It does not say they came from B2's own table of homophones: that question stays "not shown" (`results/methods_audit.md` §1.2; `results/homophone_overlap.md`).
- It says nothing about whether the alphabet runs were deliberate. That question is not decidable (`results/lapse_models.md`).

## Reproduce

```bash
.venv/bin/python -m beale.m887_numbering_tail run     # about 7 s; needs the committed frozen plan
```

The numbers are in `results/b1_numbering_tail.json`.
