# M8.90 (H309) frozen plan: a recognizer for invented numbers near Cipher 3

Frozen 2026-12-28, before any full run. Smoke runs (5,000 draws, at most 60 pseudo-ciphers a model) checked only that the code runs; their numbers are not reported. Code: `beale/m890_recognizer.py` (sha256 prefix e80a6f40d8dbfe16), with the scratch setup of `reviews/2026-12/b3_letter_key.py`.

**Question.** Is there any statistic that tells the invented-numbers model's pseudo-Cipher-3s (F, Fx) from pair-avoiding genuine encoders' pseudo-Cipher-3s (WT, LT, LS)? M8.89 showed the project's model comparison cannot. Until something can, no invented-versus-genuine comparison of Cipher 3 is readable.

**Pseudo-ciphers.** The six models of M8.89, fitted to Cipher 3 the same way: 100,000 prior draws, an importance proposal on the 2,000 nearest, then 300,000 proposal draws, repeated up to 4 more times until 600 are accepted. A draw is a pseudo-Cipher-3 if it lies within distance 3.5 of Cipher 3 on the 12 statistics (the 10 FIT statistics, repeated pairs, coverage of 1 to 99). 600 per model are kept, chosen at random. Acceptance is unweighted, and the importance weights are saved and reported.

**Candidates (63).** These are the 33 project statistics, plus 30 new ones adapted from Angelike and Musch (2024, 2025). The new measures are taken on two sequences: drift-removed local deciles (each number's rank among its 50 neighbors) and last digits. For each they are the median repetition gap, the coupon score, the repeat rate at lags 1 to 6, zlib complexity, redundancy, adjacency and turning points. There are also block measures for blocks of 10 and 25: median reuse gap, same-block rate and first coupon. The transfer of these measures from 1–9 digit tasks to Beale numbers is an assumption.

**Selection (design half only).** Each model's 600 are split 300/300 at random (seed 890). On the design half the candidates are:
- every single statistic with one threshold and direction, chosen to maximize the lowest per-model accuracy;
- a logistic regression on all 63, scored by 5-fold cross-validation;
- a boosted tree on all 63, scored the same way.
The candidate with the highest lowest-per-model accuracy is chosen.

**Gate (test half, once).** The chosen candidate must classify at least 80% correctly for each of F, Fx (as invented) and WT, LT, LS (as genuine), with at least 100 test pseudo-ciphers per model. Otherwise the result is "too weak to decide": stop, no score on Cipher 3, and no label moves.

**Two stages.** Stage 1 runs here, with keys and plaintext from five NLTK novels, as in the PR 4 pilot. Stage 2 runs only if stage 1 passes. It reruns the same pipeline on the project's 31-book corpus, on the machine that holds it, with the chosen candidate fixed and not re-selected (only its threshold or weights refit on the stage-2 design half), and gates again on the stage-2 test half. Cipher 3 is scored only after a stage-2 pass.

**Scoring Cipher 3 (only after both gates).** Score Cipher 3's first 618 numbers.
- p_gen = share of genuine test pseudo-ciphers (WT, LT, LS, equal weight) scoring at least as "invented" as Cipher 3.
- p_inv = share of invented test pseudo-ciphers scoring at most as "invented".
- p_gen at or below 0.05: Cipher 3 looks invented to a validated recognizer. "B3 invented" may move from weak to moderate (Amendment 5), and H064 becomes evidence against.
- p_inv at or below 0.05: Cipher 3 looks genuine. "B3 invented" drops to cannot decide.
- Otherwise: no change.

**Limits stated in advance.** A pass shows that the recognizer tells our invention model from our genuine models, not that it recognizes real inventors. Only people inventing such numbers could show that (H196, excluded 2026-12-04). The genuine side is only the encoders we wrote.

## Amendment 1 (2026-12-28, after the stage-1 gate, before Cipher 3 is scored anywhere)
Stage 1 passed: a logistic regression on all 63 was chosen (cross-validated design minimum 0.93). On the test half it scored F 0.993, Fx 0.977, WT 1.000, LT 0.980 and LS 0.930 (`stage1_gate.json`). Stage 2 uses `stage2` (the same recipe refit on the 31-book design half, with no re-selection). Then `score`, which also reports two things. First, the 63 features on which Cipher 3 falls outside the central 99% of all test pseudo-ciphers. Second, the classifier's largest weights. If Cipher 3's score lies outside the range of every test score, the call is "out of range: no call". The C argument was dropped from LogisticRegression, a deprecation only, and the stage-1 numbers are unchanged.

## Amendment 2 (2026-12-28, before Cipher 3 is scored; suggested by the findings thread)
A pass on F and Fx shows the recognizer knows our invention model, not invention in general. So it is also tested on models it never saw. The held-out inventors are H_walk (numbers with no key) and H_doi (holarchic's hoaxer scanning the Declaration), both from `beale/m3_models.py`. The held-out genuine encoders are G_table and G_scan (M3, no pair avoidance) and LT0. Each gets 50,000 prior draws, and the 300 nearest to Cipher 3 on the 12 statistics are classified (stage `heldout`). It runs here on the NLTK keys with the stage-1 classifier, and on the Mac with the stage-2 one if stage 2 passes.

**Rule.** A stage-2 score on Cipher 3 may move a label only if every held-out model is also classified correctly at least 80% of the time. If any falls short, Cipher 3's score is reported but no label moves, and the write-up says the recognizer knows our model, not invention.

These held-out models may not reach Cipher 3's region (their nearest draws can be far). The distances are reported.
