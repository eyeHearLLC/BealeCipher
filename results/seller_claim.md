# The location for sale: what can be told from what the page reveals

Follows `results/pilgrim_crib.md` (M8.39), `results/crib_anchor.md` (M8.56) and `results/crib_b1.md` (M8.59).

## Rules, frozen 2026-12-28 before `python -m beale.seller_claim` was run on the real ciphers

- **A. Placement.** The quote's 20 letters fit at a place in a cipher if no number there would need two letters. Controls: 5,000 random 20-letter stretches of the pamphlet's own prose, and 5,000 strings of random letters drawn at the same frequencies. If the quote fits nowhere in Cipher 1 or 3, that counts against the claim. If it fits and at least 95% of the prose controls also fit somewhere, the fit is **neutral**: it proves nothing. It supports the claim only if fewer than 5% of controls fit.
- **B. Repeats.** The page says the location is encoded "multiple times" in the cipher. Statistic: the largest number of equal numbers at any one distance of 20 or more. Threshold: the 99th percentile of 2,000 shuffles of the same cipher. Power: messages with a passage of 60 to 200 letters written out word for word two or three times, keyed to the Declaration with as many different numbers as the real cipher. Below the threshold counts against a word-for-word repeat only for lengths with power of at least 80%. A location put in different words each time is not covered.
- **C. Value.** The pamphlet's own weights (2,921 lb of gold, 5,100 lb of silver) at the metal price on the day the page was read. This can be neutral at best: page two has been public since 1885.

## What the site shows (read 2026-12-28, every page)

Home, "The Cipher", "The Solution" and "Enquire". It gives: "Books 1 and 3" decoded; the location "within metres"; "using information encoded multiple times within the cipher"; the cipher begins "noe sooner sed than done"; "an approximate value of $100m"; £2.4m; "A full refund is given if you don't find the gold." The Solution page also says "Although the cipher itself dates back to 1911" and "There are a lot of errors in the cipher, but the location is clear." No key, method or further plaintext. No post elsewhere under the same claim was found by search. <!-- us-english: ok (quotation) -->

**Correction to `results/pilgrim_crib.md`:** it says the present site drops the cowboy, the 1911 date and the errors line. They are gone from the home page only. All three stand on the Solution page, which had not been read.

## Results

| What the site gives | Finding | Weight |
|---|---|---|
| The opening words | They fit the opening of both ciphers, and so does every one of the 10,000 controls (5,000 scraps of the pamphlet, 5,000 random strings), because the first 20 numbers of each cipher are all different. "Peanut butter and jelly" fits too. | Neutral |
| "Noe" and "sed" | Not spellings of 1820 or 1885 print (`results/pilgrim_crib.md`, H257) | Against |
| "dates back to 1911" | The pamphlet with all three ciphers was printed in 1885 | Against |
| No key found | Not the Declaration, not a clean count of 10,215 books (H256) | Against, weak: the key may be something not searched |
| Location "multiple times" | No repeat at a fixed distance: Cipher 1 has 5 at best (shuffles reach 8 in 1 of 100; p = 0.87), Cipher 3 has 8 (11; p = 0.47). A 100-letter passage written three times word for word would show 93% of the time in Cipher 1 and 100% in Cipher 3; twice, 31% and 53%. | Against a long passage repeated word for word; nothing on short or reworded ones |
| $100m | The pamphlet's weights come to $130m (troy pounds) to $159m (avoirdupois) at $3,650.30 gold and $43.35 silver, December 25, 2026. Page two has been public since 1885. | Neutral |
| The alphabet run in Cipher 1 | Not mentioned | Unexplained; no weight by itself |
| Sale terms | Not stated: when payment is due, what is shown first, who judges the refund, any time limit | No weight on the decipherment |

Nothing on the site supports the claim. Nothing here proves it false: the key is withheld.

## Deviation

The power figures for B were first run against the real cipher's own threshold. A made-up cipher does not reuse numbers exactly as the real one does, which gave a 56% false alarm rate for Cipher 3. Each made-up cipher is now judged against 400 shuffles of itself (false alarms 1% and 2%). The rule for the real ciphers did not change, nor did their result.

## Ledger

Test B is row H310. Its power there is measured at family-wise α = 0.01 over the two ciphers, 0.005 each, the project's convention. This was run on 2026-12-29, after the result was known. The thresholds for the real ciphers stay 8 and 11, so no result moves.

| Passage | Cipher 1 | Cipher 3 |
|---|---|---|
| 60 letters, twice | 0.02 | 0.04 |
| 100 letters, twice | 0.21 | 0.43 |
| 150 letters, twice | 0.64 | 0.91 |
| 60 letters, three times | 0.41 | 0.80 |
| 100 letters, three times | 0.92 | 1.00 |
| 150 letters, three times | 1.00 | 1.00 |
| nothing repeated (false alarms) | 0.01 | 0.01 |

By `results/acceptance_rule.md` C, a passage of 100 letters or more written three times is closed, and 100 letters or fewer written twice is too weak to decide. The row takes its lowest part: too weak to decide. The opening words and the spellings are rows H256, H257 and H274.
