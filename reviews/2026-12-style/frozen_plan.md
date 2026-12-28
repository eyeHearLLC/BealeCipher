# Frozen plan: did the narrator write Beale's letters?

Written 2026-12-28, before either method was run on any real book by the new code and before any new score of the pamphlet.

## Claim and rival

- **Claim:** the pamphlet's narrator wrote the letters, or rewrote them thoroughly. Rated moderate.
- **Strongest rival:** real letters by someone else, printed by the narrator.

## What I already knew

The published test (`results/stylometry.md`) gives the pamphlet 0.84 on General Impostors with pronouns left out, and ranks the narrator first in 97% of draws without pronouns and 18% with them. Its own table already hints at a problem: one author's real letters against that author's books reach 0.84 in 1 of 300 pairs, editors' books in 2 of 500. The claim's odds came from passages of one kind of writing, which is too easy a comparison.

## Data

- **One writer:** 25 novels and story books, 21 authors, with long letters the author made up (`books.tsv`, kind `invented`).
- **Two writers:** 26 biographies and histories, 23 groups, with someone else's real letters (kind `genuine`).
- All come from Gutenberg copies already held. One rule cuts out letters and narrative for both (`framed_letters.py`). Books were chosen from titles, metadata and samples of text, before any style score.
- Nine more editors' books are listed with `use` 0. Some of the letter writer's words leaked into their narrative, or the editor's into the letters, which would make two writers look like one.
- Books that share a narrator or letter writer form one group and count once.

## Methods

Four variants: General Impostors and LambdaG, each with personal pronouns masked and with them kept. Settings are fixed in `style_test.py`. Lengths are the pamphlet's, 5 draws a book.

## Rules

1. **Gate.** A variant counts only if it separates the two kinds of book with AUC 0.75 or more, on at least 20 groups of each kind.
2. **Reading.** The pamphlet's score becomes a likelihood ratio by logistic regression on the books, capped at the smaller number of groups. The figure used is the lower 5% bound over 1,000 resamples of whole groups.
3. **Rating.** By Amendment 5 of `results/acceptance_rule.md`, the weakest variant that passes the gate sets the label: 20 or more strong, 3 or more moderate, above 1 weak, otherwise not supported. This test can lower the published label or leave it, not raise it.
4. **If no variant passes the gate,** style cannot tell invented letters from edited ones at this length, and the claim drops to weak.
5. **Evidence against** is claimed only if a variant that passes has its upper 95% bound below 1/3.
6. The pamphlet is scored once, after the calibration file is saved. Nothing is changed afterward; anything added is reported as added.

## Reported, not used for the rating

- Editors who rewrite: the real letters with 25, 50 and 75% of their sentences swapped for the editor's own.
- How many books of each kind score as high as the pamphlet.
- The ratios without books published after 1913.

## Known limits

- Impostors and reference models come from 54 American authors; several of the books are British. This affects both kinds alike.
- LambdaG masks content words with a word list, not the paper's part-of-speech tagger.
- Several books hold letters by more than one hand. The pamphlet's letters claim one.
- A narrator who rewrote real letters and one who made them up cannot be told apart by any style test.
