Status: done (2026-12-06). Freeze ca64e9b (09:48) before the real pass.

# M8.39: Peter Pilgrim's claim, worked backwards (H256, H257)

## Where this landed

Nothing Peter Pilgrim has published shows a decipherment, and every checkable detail points the other way.

- **His opening phrase comes from no simple reading of the Declaration.** Under Beale's numbering or the plain text, by first, second, third, last or any letter of the word, counted backwards, or by letters, the first 20 numbers of B1 and B3 never give "noesoonersedthandone" better than chance (best: 13 of 20 under the loosest rule, "any letter of the word", B1, p = 0.07 against a family threshold of 0.0015). A planted crib is found 100% of the time (92% with Beale's own rate of miscounts). **Closed.**
- **It comes from none of 10,215 held books either**, read by first or last letters at any start (best 13 of 20, threshold 15; about one 13 is expected by chance). Closed for a cleanly counted key (power 1.00); evidence against for a key counted with Beale's slips (power 0.53 for B1, 0.60 for B3).
- **"Noe" and "sed" are not the spelling of the era.** In 56 million words of American imprints of 1776–1800, "noe" for "no" occurs twice in 45,765 uses, both in a 17th-century document quoted by a historian. Every "sed" there is "fed" set with a long s, a word split at a line end, or Latin, never "said". "Sed" for "said" appears only as dialect spelling in Southern writing after the Civil War. The idiom itself was current, always as "no sooner said than done", including in a Virginian periodical of the 1790s. Beale's pamphlet writes "no" 145 times and "said" 28 times and never "noe" or "sed". By the frozen counting rule: "noe" closed, "sed" evidence against (see Deviations).
- **His value figure tracks nothing in the ciphers.** The site said $30 million from January 2025 to at least July 2025 and says $100m now. Cipher 2's own inventory (2,921 lb of gold, 5,100 lb of silver) is worth about $100–130m at 2024–26 metal prices. The price of the location stayed at £2.4m throughout.
- **His site history.** The domain was registered on 27 Dec 2024 with a stock template. Early versions called Beale "a 19th-century cowboy", dated the cipher to 1911 (it was printed in 1885), and said "there are a lot of errors in the cipher, but the location is clear", next to a caveat emptor ("offered as-is"). The refund was added in July 2025, alongside the as-is caveat. The present page drops the cowboy, the 1911 date and the errors line.

**Verdict.** H256: closed for the Declaration and for clean keys in the held books; evidence against for slipped keys; status **evidence against**. H257: **evidence against** ("noe" closed, "sed" evidence against by the frozen rule). Read together: the phrase is an English idiom respelled in a way no writer of 1820 or 1885 would use, and nothing that can be checked holds up. The claim fits the pattern of the undisclosed commercial "solutions" in `research_notes/Prior Beale cipher research/claimed_solutions.md`. A decipherment cannot be ruled out in principle while the key is withheld. But the one proof that costs him nothing, naming the key text for the first 20 numbers, has never been offered.

## What would change the verdict

Pilgrim naming the key text and the edition: anyone can then check the 20 opening numbers in minutes, and the acceptance rule's conditions (`results/acceptance_rule.md` A1–A7) apply to the rest. A cipher's opening of 20 distinct numbers accepts any crib, so the phrase alone can never be evidence for him.


## Results

**H256a, the Declaration** (`results/pilgrim_crib.json`, `doi`). Min-p over the 28 configurations: 0.069 (Beale's numbering, "any letter of the word", B1, 13 of 20 at offset +89), against the frozen threshold 0.0015. The next best: letter count on the plain text, B1, 7 of 20 (p = 0.29). First letters, Beale's rule: at most 5 of 20 (B3, p = 0.48). Null.

**H256b, held books** (`corpus`). Best start: 13 of 20 (last letters, B1, Gutenberg 79475); 12 of 20 in seven texts. Expected chance hits at 13 or more over the family: 0.88. Nothing reaches k* = 15. Null.

**H257, the spellings** (`spelling`; counts in context patterns, words by whitespace):

| Corpus, imprint years | Words | "noe" / "no" | "sed" / "said" | Idiom |
|---|---|---|---|---|
| Evans-TCP 1640–1699 | 8.4 M | 5 / 6,629 | 1 / 4,645 | 0 |
| Evans-TCP 1700–1749 | 22.0 M | 0 / 17,976 | 6 / 11,900 | 0 |
| Evans-TCP 1750–1775 | 18.2 M | 28 / 14,637 | 5 / 9,486 | 0 |
| Evans-TCP 1776–1800 | 56.1 M | 2 / 45,765 | 10 / 23,370 | 2 |
| ECCO-TCP 1776–1800 | 34.1 M | 8 / 26,418 | 5 / 12,471 | 5 |
| DocSouth (19th c.) | 34.9 M | 1 / 23,830 | 63 / 30,345 | 11 |

The positive control holds: the detector finds "noe more" in the Bay Psalm Book (1640). The 1750–1775 "noe" hits are reprinted 17th-century papers (Hutchinson's Massachusetts collections). The two 1776–1800 hits are one quotation, "noe sooner was that king …", in Belknap's *History of New-Hampshire*, from a 17th-century document. Every "sed" example in the TCP corpora is "ſed" for "fed", a line-end split ("increa sed", "excu ſed") or Latin. DocSouth's "sed" is dialect spelling ("he sed", "I sed").

**Other claims, by arithmetic** (`b2_inventory`, `site_versions`). The inventory is 3.64 t of gold and silver. At gold $2,300 and silver $28 an ounce it is $100m; at $3,000 and $33 it is $130m. "Within metres" and "encoded multiple times" have no content to test without the plaintext. <!-- us-english: ok (quotation of Pilgrim's site wording) -->

## Deviations

- **H257, "sed".** The frozen rule counts pattern matches. The raw 1776–1800 rate is 10 in 23,370 (1 in 2,337), which puts "sed" in "evidence against". Inspection of the logged contexts (up to 40 per bin, `data/derived/pilgrim_crib/spelling_examples.json`) found no "sed" meaning "said" before the DocSouth texts; a manual reading would close it. This is post-hoc and is reported as a reading, not a band change.
- **Not in the pre-registration:** the site's archived versions (Internet Archive, four captures, read 2026-12-06) and the domain's registration date (RDAP). They are descriptive and carry no threshold.
- Pilgrim's site gives an email address and a phone number. They are not copied into this report.

## Coverage

- Declaration: Beale's numbering (1312) and the plain text (1321), seven rules, offsets ±100 words and ±500 letters. Not covered: rules that change per number (which would accept almost any crib), other editions of the Declaration (M5 and `results/doi_printings.md` cover the variants for B1 and B3 as wholes).
- Books: the local Gutenberg mirror (about 10,000 texts), the n-gram and M6 key sets, and the 76 period targets of M8.36; first and last letters only (the letter-count reading was run on the Declaration only); a key counted with Beale's slips is found about half the time.
- "The cipher begins with": read as the first 20 numbers of B1 and of B3. The site does not say which cipher.

## Pre-registration (frozen 2026-12-06 09:47, before the real crib was scored)

**H256a, the Declaration.** 28 configurations: Beale's numbering (1312 words) and the plain sequential text (1321) × rules first, second, third, last letter, "any letter of the word", reversed count, letter count × B1, B3. Offsets ±100 words (±500 letters for the letter count). Statistic: the most crib letters matched at any offset. Null: 2,000 shuffles of the crib's own letters. Family-wise threshold at α = 0.01: min-p over the 28 configurations ≤ **0.0015**. Planted control (200 trials, crib written into the key stream under a random configuration): power **1.00** clean, **0.915** with Beale's Declaration slip rate (`drift_refine.slipped_numbering`, 5/81 per interval).

**H256b, held books.** 10,215 texts, 487,415,316 words: the local Gutenberg mirror, `data/corpus/` (n-gram set and M6 key set) and the 76 period targets of M8.36. First and last letters, every start (constant offset), B1 and B3. Threshold: the smallest match count k whose expected number of chance hits over every (text, start, rule, cipher) is ≤ 0.01, from each text's own letter frequencies (Poisson-binomial): **k\* = 15 of 20** (expected chance hits at k = 13, 14, 15: 0.88, 0.037, 0.0012). Decoy check (20 shuffled cribs × 300 texts): observed/expected counts 1.002–1.008 at k = 4–9, inflation factor 1.01 applied. Planted control (300 hosts each): clean **1.00** (B1, B3); with Beale's slip rate **0.53** (B1), **0.60** (B3), because a constant offset loses the numbers past the first slip.

**H257, the spellings.** Context patterns in `beale/m839_pilgrim.py` (`NOE_RE`, `SED_RE` and their standard twins `NO_RE`, `SAID_RE`) counted in Evans-TCP and ECCO-TCP by imprint date and in DocSouth. Rule: "consistent with the era" is refuted (closed) if, in Evans-TCP imprints of 1776–1800, the rates of `noe` for "no" and `sed` for "said" are each below 1 per 10,000 uses of the standard spelling in the same contexts, while the detector finds `noe` in imprints of 1640–1699 (positive control); evidence against if below 1 per 1,000; otherwise not refuted.
