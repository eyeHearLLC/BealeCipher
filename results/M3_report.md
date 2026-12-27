# M3: Are B1 and B3 genuine ciphers? Model comparison

Status: **done** (2026-12-04; regenerated 2026-12-09 with the photo-corrected numbering and all nine workers). To reproduce, run `./beale/m3_build.sh` (about 2 minutes on 9 processes), then `.venv/bin/python -m beale.m3_abc analyze`. Results are written to `results/M3_abc.json`.

**Changes (2026-12-09).** Every figure in this report was regenerated in a clean clone on 2026-12-09. Two things made the figures first published on 2026-12-04 differ from a fresh run:

1. **A stale input.** Beale's numbering of the Declaration (`data/derived/doi_beale.json`) was corrected from the photographs on 2026-12-05 (word 640, letter l to h; word 680, letter a to o), after M3 ran. The H_doi model and the DoI next-occurrence statistic read it.
2. **A bug.** Worker 3 of the 9 build workers had always exited with a division by zero in `beale/stats.py` `next_occurrence_rate`, on a simulated H_walk cipher of B1's length with no number inside the key. A worker runs its cells in order, so its share was lost for B1's H_walk and for every B2 and B3 model: 9 of the 12 cells held 17,784 simulations (G_scan 17,754 and 17,766) and not 20,007. The lost share was a random shard of replicates (the worker index only offsets the seed), not a slice of the prior. The function now returns a rate of 0 when nothing can be counted, the value the merge step already gave a missing statistic.

No conclusion changes. No posterior share of B1 or B3 moved by more than 0.03, about one binomial standard error at 200 accepted simulations:

| Figure | 2026-12-04 | 2026-12-09 |
|---|---|---|
| Simulations per model and length | 17,784 in 9 of 12 cells, 20,007 in 3 | 20,007 in all 12 (G_scan 19,976–19,997) |
| Accepted simulations, B1 / B2 / B3 | 194 / 177 / 177 | 200 / 199 / 200 |
| B2 validation, G_table posterior | 0.994 | 0.990 |
| Confusion matrices, true model recovered | 69–99% | 79–99% |
| B1 hoax to genuine, all stats / key-free | 0.67 / 0.75 | 0.72 / 0.82 |
| B3 hoax to genuine, all stats / key-free | 1.7 / 2.1 | 1.8 / 2.1 |
| B3, G_table posterior | 0.03 | 0.03 |
| B3, G_table misfit of serial correlation and up-steps, all stats (key-free) | 14.4σ and 10.6σ (13.9σ and 10.0σ) | 14.1σ and 10.8σ (13.8σ and 10.0σ) |
| Fatigue misfit, every model, B1 and B3 | z = 2.5 to 7.6 | z = 2.2 to 7.6 |

## Method

**Approximate Bayesian computation (ABC) model choice.** I simulated 20,007 sequences from each of four model families for each cipher length (a few fewer for G_scan: 19,997, 19,976 and 19,985 at the lengths of B1, B2 and B3, because a simulation that comes out more than 10% short of the target length is dropped), with every parameter drawn from a broad prior (code in `beale/m3_models.py`):

| Model | Story |
|---|---|
| **G_table** | A genuine encoder like B2's. English plaintext, an unknown English key (a random passage of period prose), a short working table of early homophones per letter (rank weight e^(−γ·rank)), a weight on marker words, and no immediate repeats. |
| **G_scan** | A genuine encoder scanning an unknown English key. From the last number he skips ahead *s* words, takes the *k*-th next word with the right initial, sometimes loses his place (resets), and wraps at the end of the key. |
| **H_doi** | A hoaxer scanning the DoI (Beale's numbering) for made-up letters. This is holarchic's model, generalized with the same skip, *k*, reset and limit parameters. |
| **H_walk** | A hoaxer writing numbers with no key at all: a rising random walk with log-normal steps, resets, reuse of earlier numbers, and avoidance of round numbers. |

Each sequence is summarized by 12 statistics:
- distinct ratio
- serial correlation
- share of up-steps
- share of small up-steps
- run-step P(≤ 3)
- run-step P(≤ 10)
- run-step median
- share of multiples of 10
- fatigue (serial correlation in the last quarter minus the first)
- top-10 share
- DoI next-occurrence rate
- last-digit χ² over distinct numbers

The 0.25% of simulations closest to the real cipher are accepted (200 for B1 and B3, 199 for B2; Euclidean distance on MAD-scaled statistics). The share of each model among them estimates its posterior probability, with equal priors. I also ran the comparison without the DoI-dependent statistic ("key-free").

## Validation

- **B2** (known genuine, encoded from a table): G_table posterior **0.990** (197 of the 199 accepted simulations; one is G_scan and one H_doi). The method recognizes the real encoder.
- **Confusion matrices** (100 held-out simulations per model, scored against the rest of the table): the true model is recovered **79–99%** of the time. G_table is about 94–99%; G_scan and H_doi about 83–94%; H_walk about 79–82%.

## Results

| Posterior (all stats / key-free) | G_table | G_scan | H_doi | H_walk | Hoax : genuine |
|---|---|---|---|---|---|
| B1 | 0.23 / 0.22 | 0.35 / 0.33 | 0.205 / 0.26 | 0.215 / 0.19 | **0.72 : 1 / 0.82 : 1** |
| B3 | 0.03 / 0.03 | 0.33 / 0.29 | 0.18 / 0.255 | 0.46 / 0.425 | **1.8 : 1 / 2.1 : 1** |

Each share for B1 and B3 is a count out of 200 accepted simulations, so it is a multiple of 0.005; a share that falls exactly between two hundredths is shown to three decimals.

What the number statistics settle:
- **B3 is not a B2-style table encoding.** G_table misfits the serial correlation by 14σ and the share of up-steps by 10σ. Whoever produced B3 worked *sequentially*.
- **Beyond that, the number statistics cannot tell hoax from genuine** for either cipher. A genuine encoder scanning an unknown key with a skip rule (G_scan) reproduces B3's lack of tiny steps (M2 §3b), its serial correlation and its distinct ratio about as well as either hoax model does.
- **Nobody reproduces the fatigue.** Every model misfits the rise in serial correlation within the document (z = 2.2–7.6), because all of them are stationary. Getting sloppier over time is a human trait, but it is not specific to hoaxers.

**Comparison with holarchic/beale-ciphers.** Their Bayes factors (B1 ≈ 120, B3 ≈ 890) come mostly from a "scan fit, gibberish over English" term, computed with the DoI as the scanned key, and their fitted scan model fails the mechanism tests in M2 (next-occurrence z = −79 for B3). Once the genuine side is allowed an unknown key and a realistic scan habit, the number statistics alone are worth **about 1 : 1 for B1 and about 2 : 1 for B3**.

## Evidence outside the number statistics

| Evidence | B1 | B3 |
|---|---|---|
| **Gillogly run.** Probability under "genuine, key other than the DoI" that 520 decoded letters contain a 17-letter non-decreasing run with at least 15 distinct letters: ≤ 4 × 10⁻¹⁵ (exact dynamic programming over DoI initial frequencies) | **Decisive**: B1 was built with the DoI and Beale's numbering in hand | No such run (longest is 7; 6.6 ± 0.9 expected) |
| **Key-free solver (M4).** Likelihood ratio of "no language" to "genuine, English" from solve scores against shuffled controls | 1.4 (the solver has no power at B1's size) | **3.2** |
| **Length.** Holarchic's estimate, not recomputed here | — | 2.3–18 |

## Conclusion of the decision point

- **B1 is tied to the DoI** (about 10⁻¹⁴ against chance). It is either a hoax made from the DoI or a cipher that uses the DoI in a way B2 does not. **M5 tests the second option directly**, and searching other key texts for B1 (M6) is pointless unless M5 turns up a partial DoI reading.
- **B3 is weakly hoax-leaning.** Combining about 2 (number statistics) × 3 (no language detected) × the length argument gives a total in the low tens to hundreds. That is suggestive, not proof.
  - B3 shows no link to the DoI.
  - If it is genuine, its key is unknown, so a key-text search (M6) is the only remaining test.
  - Its sequential, skip-ahead structure is the strongest clue to how it was made.
