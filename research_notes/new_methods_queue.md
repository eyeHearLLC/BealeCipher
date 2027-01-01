# New methods queue

Ranked by how much a result either way would teach. The weekly run takes the top open item, freezes a plan with controls before scoring, runs it, and re-ranks from fresh research. Updated 2026-12-31. Angelike and Musch's measures were tried in M8.90: one (median reuse gap of blocks of 10) carried some weight, and none separated the models alone.

| Rank | Method | Question it settles | Status |
|---|---|---|---|
| — | Same-hand pair test (M8.88) | Does Beale's hand avoid repeating pairs, the habit H064 needs? | done: no, in Cipher 2 (closed); Cipher 1 part 1 too weak |
| — | Preregistered rerun of the pair-avoiding encoder on a key numbered by letters, on the full 31-book corpus (post hoc pilot on five novels in PR 4 fits B3 as well as the inventor) | Decides whether "Cipher 3 is invented" drops to cannot decide | done (M8.89): too weak, gate failed; the comparison calls invented numbers genuine |
| — | H229 rerun on real solved ciphers (cyphersolver collection), frozen rule unchanged | Do real encoders show Cipher 3's pair deficit? | done (2026-12-28): intermediate; 0 of 13 matched real ciphers reach it (p 0.027 against 0.01) |
| — | A statistic that recognizes planted invented numbers near Cipher 3 (M8.90) | Without it no model comparison of B3 can be read | done: too weak. It separates the trained models (89–100%) but calls held-out inventors genuine about half the time |
| — | M8.90's lead: does the invented model under-produce favorite reuse? | Would weaken the model behind "B3 invented" | answered 2026-12-31 by the frozen held-out checks: no misfit (F p 0.13 top-10 share, 0.09 max uses); B3 sits between F and the ordinary genuine models (research_notes/weekly_2026-12-31.md) |
| 1 | Same-hand genuine-encoder model: fit Beale's homophone-choice habits on Cipher 2 by likelihood, conditional on its letters (favorites, locality, reuse), then predict B3's pair count and 1–99 coverage for a genuine B3 by that hand | Replaces encoder models "built to resemble B2" with one fitted to B2's real choices; limited if B3's method differed (its drift says it did) | next; also gives the outside-data favorite and coverage levels |
| — | Same-hand coverage test as M8.88 | | dropped 2026-12-31: coverage is unchanged under a within-letter permutation; folded into rank 1 |
| 4 | Learned anchor finder: a model trained on B3-shaped synthetic ciphers that names the 25+ symbol-letter pairs it is surest of; gate ≥ 90% precision, then clamp them in the M8.9 solver | `results/keyless_next_design.md` shows the solver reads B3-shaped ciphers once about 10% of symbols are exactly right; nothing supplies them yet | open, needs a GPU |
| 4 | Foxon's (2024) neural hoax classifier, adapted to number sequences | Screened: it scores letter texts, so it needs a decoding first; low value | screened |
| 5 | Attention-augmented LSTM decipherment (arXiv 2606.05078) | Screened: works only with a known shared key pool, which Beale's ciphers lack | screened |
| 6 | Language-model proposals of key texts for Cipher 1 and 3 (after the AI solve of Mauborgne's 1915 running-key cipher, Dec 2026) | Could suggest key books outside the 84,641 texts searched; any proposal must still pass the frozen key rules | screened, low until a candidate list exists |
| 7 | ALICE, interpretable neural solver (arXiv 2509.07282) | Monoalphabetic only | screened out |

Sources: Foxon 2024, https://dspace.ut.ee/items/5858fc1b-7f4b-45e4-833d-766cdbd7b4fe ; arXiv 2606.05078, https://arxiv.org/pdf/2606.05078 ; Wassmer 2024, https://eprint.iacr.org/2024/695 (already cited in the notes).
