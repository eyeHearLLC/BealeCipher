Status: done (2026-12-28). M8.90, H309. The plan was frozen and pushed before any full run (`data/derived/recognizer/frozen_plan.md`: 557908d and 90456c2). Amendment 1 (3c25b3c) and Amendment 2 (d22733b) were both made before Cipher 3 was scored.

# Can anything tell made-up numbers from real cipher numbers near Cipher 3?

**Too weak to decide. No label moves.** A classifier on 63 measures tells our invented-numbers model's fake Cipher 3s from our genuine encoders' fake Cipher 3s 89–100% of the time, on fresh test ciphers and on both key corpora. But on inventors it never saw, it does little better than a coin: 48% and 57% correct. So it has learned our invention model, not invention. Cipher 3 scores in its genuine range, and that score carries no weight.

![Share classified correctly, trained against held-out models](recognizer.png)

## What was done
- **Fake Cipher 3s.** The six models of M8.89, each fitted to Cipher 3 and kept only when within distance 3.5 of it on 12 statistics. That gives 600 per model, split into design and test halves.
- **Measures (63).** These are the project's 33 statistics, plus 30 adapted from Angelike and Musch's measures of how people make up numbers: repetition gap, coupon score, repeats at lags 1–6, complexity, redundancy, adjacency and turning points. They were taken on drift-removed local deciles and on last digits, and there are block measures for blocks of 10 and 25.
- **Selection on design, one test.** The candidates were every single measure with a threshold, plus two learned classifiers scored by cross-validation. Logistic regression on all 63 was chosen.
- **Two stages.** Stage 1 used keys from five NLTK novels. Stage 2 used the project's 31-book corpus, with the choice fixed.
- **Held-out models (Amendment 2, suggested by the findings thread).** These are two inventors (H_walk, numbers with no key, and H_doi, holarchic's Declaration-scanning hoaxer) and three genuine encoders (G_table, G_scan, LT0). Under the amendment, no label moves unless each also reaches 80%.

## Results

| Model | Truth | Stage 1 (NLTK keys) | Stage 2 (31-book corpus) |
|---|---|---|---|
| F | invented, trained | 0.99 | 0.98 |
| Fx | invented, trained | 0.98 | 0.99 |
| WT | genuine, trained | 1.00 | 1.00 |
| LT | genuine, trained | 0.98 | 0.98 |
| LS | genuine, trained | 0.93 | 0.89 |
| H_walk | invented, held out | 0.67 | **0.48** |
| H_doi | invented, held out | 0.76 | **0.57** |
| LT0 | genuine, held out | 0.69 | **0.73** |
| G_table | genuine, held out | 0.94 | 0.95 |
| G_scan | genuine, held out | 0.89 | 0.96 |

The gate on the trained models passed. The held-out rule failed for H_walk, H_doi and LT0.

**Cipher 3 (reported, not used).** Its score is −0.48, inside the genuine models' range. None of the 600 invented test ciphers scores as low (p_inv 0.00), and 22% of genuine ones score at least as "invented" (p_gen 0.22). The script prints "looks genuine". Read that only beside the held-out failure: the held-out inventors are called genuine 43–52% of the time.

## What it means
- Every model comparison of Cipher 3 so far, M8.89's included, works within models we wrote. This shows the gap directly: a tool that is near perfect inside those models fails on a different way of making up numbers.
- The heaviest weights are on favorite reuse: the top-10 share and the most uses of one number. Cipher 3 has 0.142 and 13, where the genuine encoders sit. That is a **lead, not a finding**. Our invented-numbers model may make too little favorite reuse, which would weaken the model behind "Cipher 3 invented". It is now first in the methods queue as a frozen check.
- Angelike and Musch's measures added little. Only the reuse gap of blocks of 10 carried real weight.

## Limits
- The held-out models never came as close to Cipher 3 as the training ones did: median distances 4.1–9.1, against under 3.5. Some of the failure may be distance rather than kind.
- A pass on held-out models would still show only that it recognizes our models. Only people actually inventing such numbers could show more (H196, excluded).
- Runs: stage 1 in the cloud, stage 2 on the machine that holds the 31-book corpus (sha256 a31e12aa…), with scikit-learn 1.10.0 installed with the owner's approval. Numbers: `results/recognizer.json`.
