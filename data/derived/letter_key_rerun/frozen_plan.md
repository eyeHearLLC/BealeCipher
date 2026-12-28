# M8.89 (H308) frozen plan: letter-numbered pair-avoiding encoder on the full 31-book corpus

Frozen 2026-12-28, before any run on the full corpus. A post hoc pilot on five NLTK novels (PR 4, `reviews/2026-12/b3_letter_key.py`) found a letter-keyed pair-avoider (LT, LS) fitting Cipher 3 as well as the invented-numbers model (F, Fx). This rerun decides it on the corpus the original B3 analysis used.

**Code.** `reviews/2026-12/b3_letter_key.py` from PR 4 (commit on branch claude/project-thread-3vkw6q), unchanged except `setup`: copy the project's own `data/derived/corpus_streams.npz` (31-book period corpus, built by `beale/m3_models.corpus_streams`) in place of the NLTK download. Models F, Fx, WT, LT, LS, LT0; 100,000 draws each; seeds as in the script.

**Primary evidence.** The script's ABC Bayes factor at tolerance 3.0 (2.75 and 3.5 reported as sensitivity), best of {LT, LS} against best of {F, Fx}. Held-out checks: the 23 HELD statistics of `beale/b3_fabrication_model.py`, failed when the two-sided posterior-predictive p < 0.05 (the pilot's rule). Because repeated pairs and 1-99 coverage were chosen after seeing B3, the Bayes factor is also reported on the 10 FIT statistics alone; the call uses the 12-statistic version, as the pilot did, and the call is reported both ways.

**Gate (power).** On the script's calibration pseudo-ciphers, pseudo-B3s drawn from LT or LS must favor genuine over invented in at least 50% of draws, and pseudo-B3s from F must favor invented in at least 50%. If either fails, the result is "too weak to decide" and no label moves.

**Call on "Cipher 3 is invented" (Amendment 5 wording).**
- **Drops to cannot decide** if invented is not favored by a factor of 3 or more (log10 BF invented/genuine < 0.48) AND the best letter-keyed pair-avoider fails no more held-out checks than the best invented model.
- **Stays weak** if invented is favored by 3 or more OR the letter-keyed models fail at least 2 more held-out checks than the invented ones.
- **Otherwise unclear**: reported, no label change.
- LT0 (no pair avoidance) is a control: it should fail repeated pairs, as in the pilot.

**Limits stated in advance.** Still a model comparison within simulators the project wrote; the corpus is a proxy for whatever key a genuine encoder used; the pair statistic was a post hoc lead.
