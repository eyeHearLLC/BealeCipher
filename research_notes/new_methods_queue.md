# New methods queue

Ranked by how much a result either way would teach. The weekly run takes the top open item, freezes a plan with controls before scoring, runs it, and re-ranks from fresh research. Updated 2026-12-28. Angelike and Musch's measures were tried in M8.90: one (median reuse gap of blocks of 10) carried some weight, and none separated the models alone.

| Rank | Method | Question it settles | Status |
|---|---|---|---|
| — | Same-hand pair test (M8.88) | Does Beale's hand avoid repeating pairs, the habit H064 needs? | done: no, in Cipher 2 (closed); Cipher 1 part 1 too weak |
| — | Preregistered rerun of the pair-avoiding encoder on a key numbered by letters, on the full 31-book corpus (post hoc pilot on five novels in PR 4 fits B3 as well as the inventor) | Decides whether "Cipher 3 is invented" drops to cannot decide | done (M8.89): too weak, gate failed; the comparison calls invented numbers genuine |
| — | H229 rerun on real solved ciphers (cyphersolver collection), frozen rule unchanged | Do real encoders show Cipher 3's pair deficit? | done (2026-12-28): intermediate; 0 of 13 matched real ciphers reach it (p 0.027 against 0.01) |
| — | A statistic that recognizes planted invented numbers near Cipher 3 (M8.90) | Without it no model comparison of B3 can be read | done: too weak. It separates the trained models (89–100%) but calls held-out inventors genuine about half the time |
| 1 | M8.90's lead: does the invented-numbers model under-produce the favorite reuse (top-10 share, max uses) that B3 and the genuine encoders show? Posterior-predictive check of F and Fx on those two, frozen first. The expected reuse level must come from outside data (Cipher 2, or people inventing numbers), never from refitting to Cipher 3's own top-10 share, or the measure stops counting as evidence | A misfit of F on favorites would weaken the main model behind "B3 invented" | open, cheap |
| 2 | Same-hand genuine-encoder model: fit Beale's homophone-choice habits on Cipher 2 by likelihood, conditional on its letters (favorites, locality, reuse), then predict B3's pair count and 1–99 coverage for a genuine B3 by that hand | Replaces encoder models "built to resemble B2" with one fitted to B2's real choices; limited if B3's method differed (its drift says it did) | open |
| 3 | Same-hand coverage test: B2's 1–99 coverage against the letter-preserving null, as M8.88 did for pairs | Is high small-number coverage a habit of his genuine work? It is the other leg of the B3 case | open, cheap |
| 4 | Learned anchor finder: a model trained on B3-shaped synthetic ciphers that names the 25+ symbol-letter pairs it is surest of; gate ≥ 90% precision, then clamp them in the M8.9 solver | `results/keyless_next_design.md` shows the solver reads B3-shaped ciphers once about 10% of symbols are exactly right; nothing supplies them yet | open, needs a GPU |
| 4 | Foxon's (2024) neural hoax classifier, adapted to number sequences | Screened: it scores letter texts, so it needs a decoding first; low value | screened |
| 5 | Attention-augmented LSTM decipherment (arXiv 2606.05078) | Screened: works only with a known shared key pool, which Beale's ciphers lack | screened |

Sources: Foxon 2024, https://dspace.ut.ee/items/5858fc1b-7f4b-45e4-833d-766cdbd7b4fe ; arXiv 2606.05078, https://arxiv.org/pdf/2606.05078 ; Wassmer 2024, https://eprint.iacr.org/2024/695 (already cited in the notes).
