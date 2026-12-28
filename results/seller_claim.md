# The location for sale: what can be told from what the page reveals

Follows `results/pilgrim_crib.md` (M8.39), `results/crib_anchor.md` (M8.56) and `results/crib_b1.md` (M8.59).

## Rules, frozen 2026-12-28 before `python -m beale.seller_claim` was run on the real ciphers

- **A. Placement.** The quote's 20 letters fit at a place in a cipher if no number there would need two letters. Controls: 5,000 random 20-letter stretches of the pamphlet's own prose, and 5,000 strings of random letters drawn at the same frequencies. If the quote fits nowhere in Cipher 1 or 3, that counts against the claim. If it fits and at least 95% of the prose controls also fit somewhere, the fit is **neutral**: it proves nothing. It supports the claim only if fewer than 5% of controls fit.
- **B. Repeats.** The page says the location is encoded "multiple times" in the cipher. Statistic: the largest number of equal numbers at any one distance of 20 or more. Threshold: the 99th percentile of 2,000 shuffles of the same cipher. Power: messages with a passage of 60 to 200 letters written out word for word two or three times, keyed to the Declaration with as many different numbers as the real cipher. Below the threshold counts against a word-for-word repeat only for lengths with power of at least 80%. A location put in different words each time is not covered.
- **C. Value.** The pamphlet's own weights (2,921 lb of gold, 5,100 lb of silver) at the metal price on the day the page was read. This can be neutral at best: page two has been public since 1885.
