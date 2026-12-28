# Result: style cannot say who wrote Beale's letters

Run 2026-12-28 by the plan frozen in commit 3c67b59 (`frozen_plan.md`). The pamphlet was scored once, after the calibration was saved.

**The claim "the narrator wrote or rewrote the letters" drops from moderate to weak.** Neither method can tell a novelist's invented letters from real letters printed by an editor at this length, so by rule 4 the style evidence cannot carry a moderate rating. It is not evidence against the claim either.

| Method | Separates the two kinds of book (AUC; 0.5 is a coin toss, 0.75 needed) | Pamphlet's score | Highest of 25 one-writer books | Highest of 26 two-writer books |
|---|---|---|---|---|
| General Impostors | 0.60 | 0.85 | 0.52 | 0.49 |
| General Impostors, pronouns kept | 0.56 | 0.46 | 0.26 | 0.38 |
| LambdaG | 0.55 | 0.087 | 0.038 | 0.001 |
| LambdaG, pronouns kept | 0.39 | 0.006 | -0.052 | -0.046 |

## Why the earlier test looked stronger

It compared the pamphlet with pairs of passages of one kind of writing. There one author does look like one author. When the same person writes a story and then letters inside it, the resemblance mostly disappears, and the pamphlet has exactly that shift.

## What is still odd

The pamphlet's letters and narrative are more alike than those of any of the 51 books, on all four measures. That is a real feature, and I can't explain it. It doesn't point to one writer, because books known to have one writer score no higher than books with two. It also puts the pamphlet outside the range of the books, so its likelihood ratios (0.4 to 1.6) are extrapolations and are not used.

## Limits

- Novelists may take more trouble than a pamphlet hoaxer to give their letters a separate voice. If so, this test is too hard on the claim. Known hoaxes with long invented letters would settle that, and I have none.
- The plan's other limits stand: American reference authors, a word-list mask, letters by several hands in some books.
- Rewriting: swapping up to 75% of the real letters' sentences for the editor's own barely moved the scores' reading, which is the same weakness seen from the other side.
- Books after 1913: the plan promised the ratios without them; the script did not compute them. Added afterward from the per-book averages: without the six, the AUCs are 0.60, 0.57, 0.58 and 0.40, against 0.58, 0.54, 0.57 and 0.37 for all books computed the same way. No change.
- The run used 2 processes instead of 6 and cut only the listed books. Neither changes a score.

Per-book averages: `book_scores.tsv`. Pamphlet scores: `beale_score.json`. The books' texts are not included; `framed_letters.py` cuts them again from the Gutenberg copies listed as S03 in `data/SOURCES.md`.
