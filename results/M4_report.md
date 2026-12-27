# M4: Solving without the key

Status: **done** (2026-12-04). The solver is `beale/homophonic.py` (simulated annealing, compiled with numba). Calibration runs with `.venv/bin/python -m beale.m4_calibrate {B1,B2,B3}` and writes `results/M4_calibration_*.json`.

## Solver

Each distinct number is treated as a symbol. Annealing searches for the symbol→letter mapping that maximizes:
- the mean quadgram log-probability, from 23 million letters of 18th–19th-century prose (`beale/ngram.py`);
- minus λ·L1, a penalty on how far the letter frequencies drift from English (λ = 1);
- plus β times a book-cipher prior: symbols are word initials of some English key (β = 0.15).

Settings: 6 restarts of 3 million moves each, which takes about 10 seconds per solve.

Two checks on B2:
- **The objective is sound.** Without the frequency penalty, gibberish outscores the true B2 mapping (overfitting). With it, the true mapping outscores anything the search finds, so the remaining errors come from the search, not the objective.
- **Key-free decipherment of B2:** 59–72% of letters recovered. Example output: "…in thi county of tedfort aboun tout fires…". The real B2 scores **z = +14.8** above order-shuffled copies of itself.

## Unicity and power

Rough unicity distance: (distinct symbols) × H(initial letters) / English redundancy ≈ k × 4.1 / 2.5:

| | n | k | n/k | Unicity distance (approx.) |
|---|---|---|---|---|
| B2 | 763 | 180 | 4.2 | ~295 |
| B3 | 618 | 263 | 2.3 | ~430 |
| B1 | 520 | 298 | 1.7 | ~490 |

Empirical power: genuine ciphers simulated at each size (English plaintext, random period-prose key, homophones chosen at random, key length tuned so the symbol count matches), compared with order-shuffled controls:

| Size of | Letters recovered (genuine simulations) | Score above shuffled controls | Real cipher vs its shuffled copies | LR "no language : genuine" |
|---|---|---|---|---|
| B2 | 0.59 (0.11–0.83) | large | **+14.8σ** | ≪ 1 (language present) |
| B3 | 0.16 (0.05–0.26) | +0.037 ± 0.031 | −0.3σ | **3.2** |
| B1 | 0.12 (0.07–0.18), about chance | +0.012 ± 0.034 | +0.2σ | 1.4 |

## Conclusion: this is a wall

- **B1: none.** At 520 numbers and 298 symbols, key-free solving has no power: even genuine simulations are indistinguishable from noise. B1's null result carries no information, and better n-gram models will not change that much, since the problem sits barely above the unicity distance.
- **B3: weak.** B3 is just within reach; genuine simulations lift above noise by about 1.2σ. B3 shows none of that lift, which is weak evidence (about 3 : 1) that its plaintext is not English prose. One caveat: the plaintext is a list of names and residences, which carries less redundancy than prose, so the real power is lower still.
- **A stronger key-free attack needs extra structure.** Two possible sources are word-initial bigram constraints between adjacent key positions n and n+1, and B3's apparent forward-scan with skips. Neither is enough to lift B1 above its unicity distance.
